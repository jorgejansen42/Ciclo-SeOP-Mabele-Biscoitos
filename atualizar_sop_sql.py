import random
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

try:
    from zoneinfo import ZoneInfo
    FUSO_BAHIA = ZoneInfo("America/Bahia")
except Exception:
    FUSO_BAHIA = None

# ==============================================================================
# 1. CONFIGURAÇÃO DE DIRETÓRIOS, CONEXÃO E PARÂMETROS DA REDE (5 CDs)
# ==============================================================================
PASTA_PROJETO = Path(__file__).resolve().parent
PASTA_EXPORT_CSV = PASTA_PROJETO / "dados_exportados_sop"
PASTA_EXPORT_CSV.mkdir(parents=True, exist_ok=True)

SERVER_NAME = "localhost"  # Ajuste para .\SQLEXPRESS se necessário
DATABASE_NAME = "SOP_Mabele_Biscoitos"

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# Ordem define prioridade de saída na fábrica: CD-SSA (anexo) primeiro
CDS_REGIONAIS = ["CD-SSA", "CD-ILH", "CD-JUA", "CD-VDC", "CD-BAR"]

PARAMETROS_CD = {
    # CD Salvador (anexo à Fábrica Simões Filho): maior giro, menor estoque de segurança e reposição ágil
    "CD-SSA": {
        "fator_demanda": 1.20,
        "estoque_seg": 500,
        "ponto_ressup": 1300,
        "estoque_alvo": 1700,
        "lote_min": 200,
        "limite_venc": 2500,
    },
    # CDs Regionais (interior e litoral sul): lote mínimo rodoviário de carreta fechada
    "CD-JUA": {
        "fator_demanda": 0.95,
        "estoque_seg": 650,
        "ponto_ressup": 1900,
        "estoque_alvo": 2200,
        "lote_min": 420,
        "limite_venc": 2900,
    },
    "CD-ILH": {
        "fator_demanda": 0.85,
        "estoque_seg": 650,
        "ponto_ressup": 1900,
        "estoque_alvo": 2200,
        "lote_min": 420,
        "limite_venc": 2900,
    },
    "CD-VDC": {
        "fator_demanda": 0.80,
        "estoque_seg": 650,
        "ponto_ressup": 1900,
        "estoque_alvo": 2200,
        "lote_min": 420,
        "limite_venc": 2900,
    },
    "CD-BAR": {
        "fator_demanda": 0.70,
        "estoque_seg": 650,
        "ponto_ressup": 1900,
        "estoque_alvo": 2200,
        "lote_min": 420,
        "limite_venc": 2900,
    },
}

MUNICIPIOS_CD_SALVADOR = (
    "Salvador", "Camaçari", "Lauro de Freitas",
    "Feira de Santana", "Alagoinhas", "Santo Antônio de Jesus",
    "Aracaju", "Nossa Senhora do Socorro", "São Cristóvão",
    "Estância", "Boquim", "Capela",
    "Maceió", "Rio Largo", "Marechal Deodoro",
    "Penedo", "São Miguel dos Campos", "Coruripe", "Porto Calvo",
)


def hoje_bahia():
    return datetime.now(FUSO_BAHIA).date() if FUSO_BAHIA else datetime.now().date()


def converter_para_date(valor):
    if valor is None:
        return None
    if isinstance(valor, str):
        return datetime.strptime(valor[:10], "%Y-%m-%d").date()
    if isinstance(valor, datetime):
        return valor.date()
    return valor


# ==============================================================================
# 2. CADASTRO AUTOMÁTICO DO CD SALVADOR (DIM_UNIDADES E DIM_CLIENTES)
# ==============================================================================
def garantir_cd_salvador_em_unidades(conn):
    existe = conn.execute(
        text("SELECT COUNT(*) FROM dbo.Dim_Unidades WHERE Unidade_ID = 'CD-SSA'")
    ).scalar()
    if existe and existe > 0:
        return

    meta_cols = conn.execute(text("""
        SELECT c.name, c.is_nullable, c.is_identity, dc.definition
        FROM sys.columns c
        LEFT JOIN sys.default_constraints dc ON c.default_object_id = dc.object_id
        WHERE c.object_id = OBJECT_ID('dbo.Dim_Unidades')
        ORDER BY c.column_id
    """)).fetchall()

    valores_cd_ssa = {
        "Unidade_ID": "CD-SSA",
        "Nome_Unidade": "CD Salvador",
        "Tipo_Unidade": "CD Regional",
        "Tipo": "CD Regional",
        "Cidade": "Salvador",
        "Municipio": "Salvador",
        "UF": "BA",
        "Estado": "Bahia",
        "Regiao_Bahia": "Metropolitana de Salvador",
        "Macrorregiao": "Metropolitana",
        "Territorio_Identidade": "Metropolitano de Salvador",
        "Eixo_Rodoviario": "BR-324 / BA-099",
        "Latitude": -12.9714,
        "Longitude": -38.5014,
    }

    colunas_insert = []
    params_insert = {}
    faltantes_obrigatorias = []

    for col_name, is_nullable, is_identity, default_def in meta_cols:
        if is_identity:
            continue
        if col_name in valores_cd_ssa:
            p_key = f"p{len(colunas_insert)}"
            colunas_insert.append(col_name)
            params_insert[p_key] = valores_cd_ssa[col_name]
        elif not is_nullable and default_def is None:
            faltantes_obrigatorias.append(col_name)

    if faltantes_obrigatorias:
        raise RuntimeError(
            f"Colunas NOT NULL sem mapeamento em Dim_Unidades: {faltantes_obrigatorias}. "
            "Cadastre CD-SSA manualmente no SSMS ou adicione essas colunas em valores_cd_ssa."
        )

    cols_sql = ", ".join(f"[{c}]" for c in colunas_insert)
    vals_sql = ", ".join(f":{p}" for p in params_insert.keys())
    conn.execute(text(f"INSERT INTO dbo.Dim_Unidades ({cols_sql}) VALUES ({vals_sql})"), params_insert)
    print("Unidade CD-SSA (CD Salvador) cadastrada automaticamente em Dim_Unidades.")


def atualizar_clientes_para_cd_salvador(conn):
    lista_sql = ", ".join(f"'{m}'" for m in MUNICIPIOS_CD_SALVADOR)
    resultado = conn.execute(text(f"""
        UPDATE dbo.Dim_Clientes
        SET CD_Principal_ID = 'CD-SSA',
            Lead_Time_Dias = CASE
                WHEN Municipio IN ('Salvador', 'Camaçari', 'Lauro de Freitas', 'Feira de Santana', 'Alagoinhas') THEN 1
                WHEN Municipio = 'Santo Antônio de Jesus' THEN 2
                WHEN UF = 'SE' THEN 2
                WHEN UF = 'AL' THEN 3
                ELSE Lead_Time_Dias
            END
        WHERE Municipio IN ({lista_sql})
          AND (
              CD_Principal_ID <> 'CD-SSA'
              OR Lead_Time_Dias <> CASE
                  WHEN Municipio IN ('Salvador', 'Camaçari', 'Lauro de Freitas', 'Feira de Santana', 'Alagoinhas') THEN 1
                  WHEN Municipio = 'Santo Antônio de Jesus' THEN 2
                  WHEN UF = 'SE' THEN 2
                  WHEN UF = 'AL' THEN 3
                  ELSE Lead_Time_Dias
              END
          )
    """))
    if resultado.rowcount and resultado.rowcount > 0:
        print(f"Dim_Clientes atualizada: {resultado.rowcount} clientes redirecionados para CD-SSA (CD Salvador).")


# ==============================================================================
# 3. CONTROLE INCREMENTAL (ÚLTIMA DATA GRAVADA -> ATÉ O DIA DE HOJE)
# ==============================================================================
def obter_intervalo_ate_hoje(conn, dias_carga_inicial: int = 30):
    hoje = hoje_bahia()
    ult_demanda = converter_para_date(
        conn.execute(text("SELECT MAX(Data_Referencia) FROM dbo.Fato_Demanda_Vendas")).scalar()
    )
    ult_producao = converter_para_date(
        conn.execute(text("SELECT MAX(Data_Producao) FROM dbo.Fato_Producao_Capacidade")).scalar()
    )
    ult_estoque = converter_para_date(
        conn.execute(text("SELECT MAX(Data_Posicao) FROM dbo.Fato_Estoque_Diario")).scalar()
    )

    print(f"Última data no SQL -> Demanda: {ult_demanda} | Produção: {ult_producao} | Estoque: {ult_estoque}")
    print(f"Data de referência (hoje - Bahia): {hoje}")

    if ult_demanda is None:
        return hoje - timedelta(days=dias_carga_inicial - 1), hoje

    return ult_demanda + timedelta(days=1), hoje


def obter_ultimo_estoque(conn) -> dict:
    query = text("""
        SELECT e.Unidade_ID, e.SKU_ID, e.Saldo_Estoque_Caixas
        FROM dbo.Fato_Estoque_Diario e
        INNER JOIN (
            SELECT Unidade_ID, SKU_ID, MAX(Data_Posicao) AS MaxData
            FROM dbo.Fato_Estoque_Diario
            GROUP BY Unidade_ID, SKU_ID
        ) ult ON e.Unidade_ID = ult.Unidade_ID
             AND e.SKU_ID = ult.SKU_ID
             AND e.Data_Posicao = ult.MaxData
    """)
    df_est = pd.read_sql(query, conn)
    return {(r["Unidade_ID"], r["SKU_ID"]): int(r["Saldo_Estoque_Caixas"]) for _, r in df_est.iterrows()}


def garantir_colunas_vendas(conn):
    colunas_novas = {
        "Cliente_ID": "VARCHAR(15) NULL",
        "UF_Cliente": "CHAR(2) NULL",
        "Numero_Pedido": "VARCHAR(30) NULL",
        "Valor_Bruto_BRL": "DECIMAL(14,2) NULL",
        "Valor_Faturado_BRL": "DECIMAL(14,2) NULL",
        "Valor_Corte_Ruptura_BRL": "DECIMAL(14,2) NULL",
        "Status_Pedido": "VARCHAR(25) NULL",
        "Data_Prometida_Entrega": "DATE NULL",
        "Data_Entrega_Real": "DATE NULL",
        "Transit_Time_Real_Dias": "INT NULL",
        "Atraso_Dias": "INT NULL",
        "Flag_On_Time": "INT NULL",
        "Flag_In_Full": "INT NULL",
        "Flag_OTIF": "INT NULL",
        "Motivo_Falha_OTIF": "VARCHAR(40) NULL",
    }
    existentes = {
        r[0] for r in conn.execute(text("""
            SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_NAME = 'Fato_Demanda_Vendas'
        """)).fetchall()
    }
    for col, tipo in colunas_novas.items():
        if col not in existentes:
            conn.execute(text(f"ALTER TABLE dbo.Fato_Demanda_Vendas ADD {col} {tipo};"))


def montar_pool_clientes(df_clientes: pd.DataFrame) -> dict:
    pool = {}
    for canal, grp in df_clientes.groupby("Canal_Venda"):
        pool[canal] = {
            "todos": grp.to_dict("records"),
            "pesos_todos": grp["Potencial_Mensal_Caixas"].tolist(),
            "por_cd": {
                cd: (sub.to_dict("records"), sub["Potencial_Mensal_Caixas"].tolist())
                for cd, sub in grp.groupby("CD_Principal_ID")
            },
        }
    return pool


# ==============================================================================
# 4. BACKFILL ÚNICO DO CD SALVADOR (PREENCHE APENAS DATAS HISTÓRICAS AUSENTES)
# ==============================================================================
def backfill_cd_salvador_se_ausente(conn, df_produtos, preco_col, pool_clientes, rng):
    datas_geral = {
        converter_para_date(r[0])
        for r in conn.execute(text("SELECT DISTINCT Data_Referencia FROM dbo.Fato_Demanda_Vendas")).fetchall()
        if r[0] is not None
    }
    if not datas_geral:
        return

    datas_demanda_ssa = {
        converter_para_date(r[0])
        for r in conn.execute(
            text("SELECT DISTINCT Data_Referencia FROM dbo.Fato_Demanda_Vendas WHERE Unidade_ID = 'CD-SSA'")
        ).fetchall()
        if r[0] is not None
    }
    datas_estoque_ssa = {
        converter_para_date(r[0])
        for r in conn.execute(
            text("SELECT DISTINCT Data_Posicao FROM dbo.Fato_Estoque_Diario WHERE Unidade_ID = 'CD-SSA'")
        ).fetchall()
        if r[0] is not None
    }

    datas_faltantes = sorted(datas_geral - datas_demanda_ssa)
    if not datas_faltantes:
        return

    print(f"Backfill CD-SSA: gerando {len(datas_faltantes)} dia(s) histórico(s) ausente(s) sem alterar demais CDs...")
    cfg = PARAMETROS_CD["CD-SSA"]
    canais = ["Atacado_Distribuidor", "Varejo_Alimentar", "Key_Account"]
    estoque_ssa = {sku: int(np.random.randint(1400, 2200)) for sku in df_produtos["SKU_ID"]}

    novos_demanda, novos_estoque = [], []

    for data_corrente in datas_faltantes:
        dia_semana = data_corrente.weekday()
        fator_dia = 1.25 if dia_semana in [3, 4] else (0.35 if dia_semana == 6 else 1.0)
        fator_fechamento = 1.12 if data_corrente.day >= 25 else 1.0
        seq_ssa = 0

        for _, prod in df_produtos.iterrows():
            sku = prod["SKU_ID"]
            preco_caixa = float(prod[preco_col])

            # Fluxo anexo à fábrica: reposição ágil sem alterar histórico já gravado da FAB-SF
            if estoque_ssa[sku] < cfg["ponto_ressup"]:
                lote_transf = max(cfg["lote_min"], cfg["estoque_alvo"] - estoque_ssa[sku])
            else:
                lote_transf = 0
            estoque_disp_cd = estoque_ssa[sku] + lote_transf

            for canal in canais:
                base_canal = 140 if canal == "Atacado_Distribuidor" else (120 if canal == "Key_Account" else 90)
                forecast = int(base_canal * cfg["fator_demanda"] * fator_dia * fator_fechamento * np.random.uniform(0.92, 1.12))

                if canal == "Atacado_Distribuidor":
                    pedidos = int(forecast * np.random.uniform(0.78, 1.02))
                elif canal == "Varejo_Alimentar":
                    pedidos = int(forecast * np.random.uniform(0.98, 1.28))
                else:
                    pedidos = int(forecast * np.random.uniform(0.88, 1.15))

                if estoque_disp_cd >= pedidos:
                    faturado, corte_ruptura = pedidos, 0
                else:
                    faturado = max(0, estoque_disp_cd)
                    corte_ruptura = pedidos - faturado

                estoque_disp_cd -= faturado

                info_pool = pool_clientes[canal]
                if "CD-SSA" in info_pool["por_cd"] and rng.random() < 0.75:
                    cli_list, pesos = info_pool["por_cd"]["CD-SSA"]
                else:
                    cli_list, pesos = info_pool["todos"], info_pool["pesos_todos"]

                cliente = rng.choices(cli_list, weights=pesos, k=1)[0]
                seq_ssa += 1
                status_pedido = (
                    "Faturado Integral" if corte_ruptura == 0
                    else ("Corte Parcial" if faturado > 0 else "Ruptura Total")
                )

                # Cálculo OTD / OTIF (CD-SSA fixo nesta função de backfill)
                lead_time_sla = int(cliente["Lead_Time_Dias"])
                data_prometida = data_corrente + timedelta(days=lead_time_sla)
                eh_cross_cd = ("CD-SSA" != cliente["CD_Principal_ID"])
                prob_atraso = 0.38 if eh_cross_cd else 0.05
                if dia_semana in [3, 4] or data_corrente.day >= 25:
                    prob_atraso = min(0.60, prob_atraso + 0.05)

                if faturado == 0:
                    data_entrega_real = None
                    transit_time_real = None
                    atraso_dias = None
                    flag_on_time = None
                else:
                    if rng.random() < prob_atraso:
                        dias_atraso = rng.randint(1, 3) if eh_cross_cd else rng.randint(1, 2)
                        data_entrega_real = data_prometida + timedelta(days=dias_atraso)
                    elif lead_time_sla >= 2 and rng.random() < 0.15:
                        data_entrega_real = data_prometida - timedelta(days=1)
                    else:
                        data_entrega_real = data_prometida

                    transit_time_real = (data_entrega_real - data_corrente).days
                    atraso_dias = max(0, (data_entrega_real - data_prometida).days)
                    flag_on_time = 1 if data_entrega_real <= data_prometida else 0

                flag_in_full = 1 if corte_ruptura == 0 else 0
                flag_otif = 1 if (flag_on_time == 1 and flag_in_full == 1) else 0

                if faturado == 0:
                    motivo_otif = "Ruptura Total"
                elif flag_otif == 1:
                    motivo_otif = "OTIF OK"
                elif flag_on_time == 0 and flag_in_full == 1:
                    motivo_otif = "Falha Prazo (Atraso)"
                elif flag_on_time == 1 and flag_in_full == 0:
                    motivo_otif = "Falha Volume (Corte)"
                else:
                    motivo_otif = "Falha Dupla (Atraso + Corte)"

                novos_demanda.append({
                    "Data_Referencia": data_corrente,
                    "Unidade_ID": "CD-SSA",
                    "Canal_Venda": canal,
                    "SKU_ID": sku,
                    "Cliente_ID": cliente["Cliente_ID"],
                    "UF_Cliente": cliente["UF"],
                    "Numero_Pedido": f"PED-{data_corrente.strftime('%Y%m%d')}-SSA-{seq_ssa:04d}",
                    "Qtd_Forecast_Caixas": forecast,
                    "Qtd_Pedidos_Carteira_Caixas": pedidos,
                    "Qtd_Faturada_Real_Caixas": faturado,
                    "Qtd_Corte_Ruptura_Caixas": corte_ruptura,
                    "Valor_Bruto_BRL": round(pedidos * preco_caixa, 2),
                    "Valor_Faturado_BRL": round(faturado * preco_caixa, 2),
                    "Valor_Corte_Ruptura_BRL": round(corte_ruptura * preco_caixa, 2),
                    "Status_Pedido": status_pedido,
                    "Data_Prometida_Entrega": data_prometida,
                    "Data_Entrega_Real": data_entrega_real,
                    "Transit_Time_Real_Dias": transit_time_real,
                    "Atraso_Dias": atraso_dias,
                    "Flag_On_Time": flag_on_time,
                    "Flag_In_Full": flag_in_full,
                    "Flag_OTIF": flag_otif,
                    "Motivo_Falha_OTIF": motivo_otif,
                })

            estoque_ssa[sku] = estoque_disp_cd
            if data_corrente not in datas_estoque_ssa:
                novos_estoque.append({
                    "Data_Posicao": data_corrente,
                    "Unidade_ID": "CD-SSA",
                    "SKU_ID": sku,
                    "Saldo_Estoque_Caixas": estoque_disp_cd,
                    "Estoque_Seguranca_Caixas": cfg["estoque_seg"],
                    "Estoque_Risco_Vencimento_Caixas": int(estoque_disp_cd * 0.07) if estoque_disp_cd > cfg["limite_venc"] else 0,
                })

    pd.DataFrame(novos_demanda).to_sql("Fato_Demanda_Vendas", conn, if_exists="append", index=False, chunksize=250)
    if novos_estoque:
        pd.DataFrame(novos_estoque).to_sql("Fato_Estoque_Diario", conn, if_exists="append", index=False, chunksize=250)
    print(f"Backfill CD-SSA concluído: {len(novos_demanda)} pedidos históricos anexados.")


# ==============================================================================
# 5. MOTOR PRINCIPAL S&OP (PRODUÇÃO + ESTOQUE + VENDAS POR CLIENTE NOS 5 CDs)
# ==============================================================================
def gerar_incrementos_ate_hoje(dias_carga_inicial: int = 30):
    agora_seed = int(datetime.now().timestamp()) % 100000
    np.random.seed(agora_seed)
    rng = random.Random(agora_seed)

    with engine.begin() as conn:
        # 1. Garante CD-SSA cadastrado na Dim_Unidades antes de qualquer FK
        garantir_cd_salvador_em_unidades(conn)

        existe_clientes = conn.execute(text("SELECT OBJECT_ID('dbo.Dim_Clientes', 'U')")).scalar()
        if not existe_clientes:
            raise RuntimeError(
                "Tabela Dim_Clientes não encontrada! Execute primeiro: python gerar_carteira_clientes.py"
            )

        df_clientes = pd.read_sql("SELECT * FROM dbo.Dim_Clientes", conn)
        if df_clientes.empty:
            raise RuntimeError(
                "Tabela Dim_Clientes está vazia! Execute primeiro: python gerar_carteira_clientes.py"
            )

        # 2. Atualiza clientes de RMS/Portal/Recôncavo/Litoral SE-AL para CD-SSA e recarrega o pool
        atualizar_clientes_para_cd_salvador(conn)
        df_clientes = pd.read_sql("SELECT * FROM dbo.Dim_Clientes", conn)
        pool_clientes = montar_pool_clientes(df_clientes)

        # 3. Garante colunas financeiras/clientes na tabela de vendas
        garantir_colunas_vendas(conn)

        df_produtos = pd.read_sql("SELECT * FROM dbo.Dim_Produtos", conn)
        preco_col = "Preco_Venda_BRL" if "Preco_Venda_BRL" in df_produtos.columns else "Preco_Venda_Caixa"

        # 4. Backfill único para o CD-SSA nas datas históricas já gravadas
        backfill_cd_salvador_se_ausente(conn, df_produtos, preco_col, pool_clientes, rng)

        # 5. Verifica dias em aberto até hoje
        data_inicio, data_fim = obter_intervalo_ate_hoje(conn, dias_carga_inicial=dias_carga_inicial)
        if data_inicio > data_fim:
            print(f"Banco já está 100% atualizado até {data_fim.strftime('%d/%m/%Y')} (incluindo CD-SSA).")
            return

        total_dias = (data_fim - data_inicio).days + 1
        estoque_atual = obter_ultimo_estoque(conn)
        canais = ["Atacado_Distribuidor", "Varejo_Alimentar", "Key_Account"]

        novos_producao, novos_demanda, novos_estoque = [], [], []
        print(f"Gerando incremento de +{total_dias} dia(s) para os 5 CDs: {data_inicio} até {data_fim}...")

        for d in range(total_dias):
            data_corrente = data_inicio + timedelta(days=d)
            dia_semana = data_corrente.weekday()
            fator_dia = 1.25 if dia_semana in [3, 4] else (0.35 if dia_semana == 6 else 1.0)
            fator_fechamento = 1.12 if data_corrente.day >= 25 else 1.0
            seq_pedido_dia = 0

            for _, prod in df_produtos.iterrows():
                sku = prod["SKU_ID"]
                linha = prod["Linha_Producao"]
                categoria = prod["Categoria"]
                preco_caixa = float(prod[preco_col])

                if ("FAB-SF", sku) not in estoque_atual:
                    estoque_atual[("FAB-SF", sku)] = int(np.random.randint(5500, 8800))
                for cd in CDS_REGIONAIS:
                    if (cd, sku) not in estoque_atual:
                        estoque_atual[(cd, sku)] = int(np.random.randint(1400, 2400))

                # --- A. PRODUÇÃO NA FÁBRICA SIMÕES FILHO (FAB-SF) ---
                capacidade_fab = 2600 if categoria in ["Salgados", "Doces Secos"] else 2150
                if dia_semana == 6:
                    mps, prod_real, parada_h = 0, 0, 0.0
                else:
                    mps = int(capacidade_fab * np.random.uniform(0.84, 0.99))
                    eficiencia = np.random.uniform(0.82, 1.02)
                    prod_real = int(mps * eficiencia)
                    parada_h = round(max(0.0, (1.0 - eficiencia) * 8.0), 2)

                novos_producao.append({
                    "Data_Producao": data_corrente,
                    "Unidade_ID": "FAB-SF",
                    "Linha_Producao": linha,
                    "SKU_ID": sku,
                    "Capacidade_Nominal_Caixas": capacidade_fab,
                    "Plano_Mestre_MPS_Caixas": mps,
                    "Producao_Realizada_Caixas": prod_real,
                    "Horas_Parada_Nao_Programada": parada_h,
                })

                saldo_fab = estoque_atual[("FAB-SF", sku)] + prod_real

                # --- B. ABASTECIMENTO E VENDAS POR CLIENTE NOS 5 CDs ---
                for cd in CDS_REGIONAIS:
                    cfg = PARAMETROS_CD[cd]
                    if estoque_atual[(cd, sku)] < cfg["ponto_ressup"] and saldo_fab > 0:
                        lote_desejado = max(cfg["lote_min"], cfg["estoque_alvo"] - estoque_atual[(cd, sku)])
                        lote_transf = min(saldo_fab, lote_desejado)
                    else:
                        lote_transf = 0

                    saldo_fab -= lote_transf
                    estoque_disp_cd = estoque_atual[(cd, sku)] + lote_transf

                    for canal in canais:
                        base_canal = 140 if canal == "Atacado_Distribuidor" else (120 if canal == "Key_Account" else 90)
                        forecast = int(base_canal * cfg["fator_demanda"] * fator_dia * fator_fechamento * np.random.uniform(0.92, 1.12))

                        if canal == "Atacado_Distribuidor":
                            pedidos = int(forecast * np.random.uniform(0.78, 1.02))
                        elif canal == "Varejo_Alimentar":
                            pedidos = int(forecast * np.random.uniform(0.98, 1.28))
                        else:
                            pedidos = int(forecast * np.random.uniform(0.88, 1.15))

                        if estoque_disp_cd >= pedidos:
                            faturado, corte_ruptura = pedidos, 0
                        else:
                            faturado = max(0, estoque_disp_cd)
                            corte_ruptura = pedidos - faturado

                        estoque_disp_cd -= faturado

                        info_pool = pool_clientes[canal]
                        if cd in info_pool["por_cd"] and rng.random() < 0.75:
                            cli_list, pesos = info_pool["por_cd"][cd]
                        else:
                            cli_list, pesos = info_pool["todos"], info_pool["pesos_todos"]

                        cliente = rng.choices(cli_list, weights=pesos, k=1)[0]
                        seq_pedido_dia += 1
                        status_pedido = (
                            "Faturado Integral" if corte_ruptura == 0
                            else ("Corte Parcial" if faturado > 0 else "Ruptura Total")
                        )

                        # Cálculo OTD / OTIF (multi-CD)
                        lead_time_sla = int(cliente["Lead_Time_Dias"])
                        data_prometida = data_corrente + timedelta(days=lead_time_sla)
                        eh_cross_cd = (cd != cliente["CD_Principal_ID"])
                        prob_atraso = 0.38 if eh_cross_cd else (0.05 if cd == "CD-SSA" else 0.10)
                        if dia_semana in [3, 4] or data_corrente.day >= 25:
                            prob_atraso = min(0.60, prob_atraso + 0.05)

                        if faturado == 0:
                            data_entrega_real = None
                            transit_time_real = None
                            atraso_dias = None
                            flag_on_time = None
                        else:
                            if rng.random() < prob_atraso:
                                dias_atraso = rng.randint(1, 3) if eh_cross_cd else rng.randint(1, 2)
                                data_entrega_real = data_prometida + timedelta(days=dias_atraso)
                            elif lead_time_sla >= 2 and rng.random() < 0.15:
                                data_entrega_real = data_prometida - timedelta(days=1)
                            else:
                                data_entrega_real = data_prometida

                            transit_time_real = (data_entrega_real - data_corrente).days
                            atraso_dias = max(0, (data_entrega_real - data_prometida).days)
                            flag_on_time = 1 if data_entrega_real <= data_prometida else 0

                        flag_in_full = 1 if corte_ruptura == 0 else 0
                        flag_otif = 1 if (flag_on_time == 1 and flag_in_full == 1) else 0

                        if faturado == 0:
                            motivo_otif = "Ruptura Total"
                        elif flag_otif == 1:
                            motivo_otif = "OTIF OK"
                        elif flag_on_time == 0 and flag_in_full == 1:
                            motivo_otif = "Falha Prazo (Atraso)"
                        elif flag_on_time == 1 and flag_in_full == 0:
                            motivo_otif = "Falha Volume (Corte)"
                        else:
                            motivo_otif = "Falha Dupla (Atraso + Corte)"

                        novos_demanda.append({
                            "Data_Referencia": data_corrente,
                            "Unidade_ID": cd,
                            "Canal_Venda": canal,
                            "SKU_ID": sku,
                            "Cliente_ID": cliente["Cliente_ID"],
                            "UF_Cliente": cliente["UF"],
                            "Numero_Pedido": f"PED-{data_corrente.strftime('%Y%m%d')}-{seq_pedido_dia:04d}",
                            "Qtd_Forecast_Caixas": forecast,
                            "Qtd_Pedidos_Carteira_Caixas": pedidos,
                            "Qtd_Faturada_Real_Caixas": faturado,
                            "Qtd_Corte_Ruptura_Caixas": corte_ruptura,
                            "Valor_Bruto_BRL": round(pedidos * preco_caixa, 2),
                            "Valor_Faturado_BRL": round(faturado * preco_caixa, 2),
                            "Valor_Corte_Ruptura_BRL": round(corte_ruptura * preco_caixa, 2),
                            "Status_Pedido": status_pedido,
                            "Data_Prometida_Entrega": data_prometida,
                            "Data_Entrega_Real": data_entrega_real,
                            "Transit_Time_Real_Dias": transit_time_real,
                            "Atraso_Dias": atraso_dias,
                            "Flag_On_Time": flag_on_time,
                            "Flag_In_Full": flag_in_full,
                            "Flag_OTIF": flag_otif,
                            "Motivo_Falha_OTIF": motivo_otif,
                        })

                    estoque_atual[(cd, sku)] = estoque_disp_cd
                    novos_estoque.append({
                        "Data_Posicao": data_corrente,
                        "Unidade_ID": cd,
                        "SKU_ID": sku,
                        "Saldo_Estoque_Caixas": estoque_disp_cd,
                        "Estoque_Seguranca_Caixas": cfg["estoque_seg"],
                        "Estoque_Risco_Vencimento_Caixas": int(estoque_disp_cd * 0.07) if estoque_disp_cd > cfg["limite_venc"] else 0,
                    })
                estoque_atual[("FAB-SF", sku)] = saldo_fab
                novos_estoque.append({
                    "Data_Posicao": data_corrente,
                    "Unidade_ID": "FAB-SF",
                    "SKU_ID": sku,
                    "Saldo_Estoque_Caixas": saldo_fab,
                    "Estoque_Seguranca_Caixas": 2400,
                    "Estoque_Risco_Vencimento_Caixas": int(saldo_fab * 0.05) if saldo_fab > 8800 else 0,
                })

        pd.DataFrame(novos_producao).to_sql("Fato_Producao_Capacidade", conn, if_exists="append", index=False, chunksize=250)
        pd.DataFrame(novos_demanda).to_sql("Fato_Demanda_Vendas", conn, if_exists="append", index=False, chunksize=250)
        pd.DataFrame(novos_estoque).to_sql("Fato_Estoque_Diario", conn, if_exists="append", index=False, chunksize=250)

        faturamento_inc = sum(r["Valor_Faturado_BRL"] for r in novos_demanda)
        print(
            f"Sucesso! +{total_dias} dia(s) anexados ({data_inicio} a {data_fim}) | "
            f"{len(novos_demanda)} pedidos nos 5 CDs | Faturamento adicionado: R$ {faturamento_inc:,.2f}"
        )


# ==============================================================================
# 6. EXPORTAÇÃO COMPLETA DOS 6 CSVs (BACKUP / POWER BI)
# ==============================================================================
def exportar_csvs_para_bi():
    tabelas = [
        "Dim_Produtos",
        "Dim_Unidades",
        "Dim_Clientes",
        "Fato_Demanda_Vendas",
        "Fato_Producao_Capacidade",
        "Fato_Estoque_Diario",
    ]
    with engine.connect() as conn:
        for tabela in tabelas:
            df = pd.read_sql(f"SELECT * FROM dbo.{tabela}", conn)
            caminho_csv = PASTA_EXPORT_CSV / f"{tabela}.csv"
            df.to_csv(caminho_csv, index=False, sep=";", encoding="utf-8-sig")
            print(f"CSV atualizado: {caminho_csv.name} ({len(df)} linhas)")


if __name__ == "__main__":
    gerar_incrementos_ate_hoje(dias_carga_inicial=30)
    exportar_csvs_para_bi()