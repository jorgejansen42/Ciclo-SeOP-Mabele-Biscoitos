import random
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

try:
    from zoneinfo import ZoneInfo
    FUSO_BAHIA = ZoneInfo("America/Bahia")
except Exception:
    FUSO_BAHIA = None

# ==============================================================================
# 1. CONFIGURAÇÃO DE DIRETÓRIOS E CONEXÃO SQL SERVER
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


def hoje_bahia():
    return datetime.now(FUSO_BAHIA).date() if FUSO_BAHIA else datetime.now().date()


# ==============================================================================
# 2. MALHA TERRITORIAL (BAHIA, SERGIPE E ALAGOAS)
# ==============================================================================
POLOS_BA = [
    {"municipio": "Salvador", "uf": "BA", "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador", "lat": -12.9714, "lon": -38.5014, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Camaçari", "uf": "BA", "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador", "lat": -12.6996, "lon": -38.3263, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Lauro de Freitas", "uf": "BA", "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador", "lat": -12.8978, "lon": -38.3219, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Feira de Santana", "uf": "BA", "macrorregiao": "Centro-Norte", "territorio": "Portal do Sertão", "lat": -12.2664, "lon": -38.9663, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Alagoinhas", "uf": "BA", "macrorregiao": "Nordeste", "territorio": "Litoral Norte e Agreste Baiano", "lat": -12.1336, "lon": -38.4192, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Serrinha", "uf": "BA", "macrorregiao": "Nordeste", "territorio": "Território do Sisal", "lat": -11.6642, "lon": -39.0075, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Paulo Afonso", "uf": "BA", "macrorregiao": "Nordeste", "territorio": "Itaparica", "lat": -9.4061, "lon": -38.2219, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Juazeiro", "uf": "BA", "macrorregiao": "Norte", "territorio": "Sertão do São Francisco", "lat": -9.4167, "lon": -40.5033, "cd_principal": "CD-JUA", "lead_time": 1},
    {"municipio": "Senhor do Bonfim", "uf": "BA", "macrorregiao": "Norte", "territorio": "Piemonte Norte do Itapicuru", "lat": -10.4614, "lon": -40.1894, "cd_principal": "CD-JUA", "lead_time": 1},
    {"municipio": "Jacobina", "uf": "BA", "macrorregiao": "Centro-Norte", "territorio": "Piemonte da Diamantina", "lat": -11.1806, "lon": -40.5183, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Irecê", "uf": "BA", "macrorregiao": "Centro-Norte", "territorio": "Irecê", "lat": -11.3042, "lon": -41.8558, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Seabra", "uf": "BA", "macrorregiao": "Centro-Sul", "territorio": "Chapada Diamantina", "lat": -12.4186, "lon": -41.7719, "cd_principal": "CD-VDC", "lead_time": 2},
    {"municipio": "Barreiras", "uf": "BA", "macrorregiao": "Oeste", "territorio": "Bacia do Rio Grande", "lat": -12.1439, "lon": -44.9969, "cd_principal": "CD-BAR", "lead_time": 1},
    {"municipio": "Luís Eduardo Magalhães", "uf": "BA", "macrorregiao": "Oeste", "territorio": "Bacia do Rio Grande", "lat": -12.0967, "lon": -45.7867, "cd_principal": "CD-BAR", "lead_time": 1},
    {"municipio": "Bom Jesus da Lapa", "uf": "BA", "macrorregiao": "Oeste", "territorio": "Velho Chico", "lat": -13.2550, "lon": -43.4181, "cd_principal": "CD-BAR", "lead_time": 2},
    {"municipio": "Guanambi", "uf": "BA", "macrorregiao": "Centro-Sul", "territorio": "Sertão Produtivo", "lat": -14.2233, "lon": -42.7814, "cd_principal": "CD-VDC", "lead_time": 2},
    {"municipio": "Brumado", "uf": "BA", "macrorregiao": "Centro-Sul", "territorio": "Sertão Produtivo", "lat": -14.2036, "lon": -41.6653, "cd_principal": "CD-VDC", "lead_time": 1},
    {"municipio": "Vitória da Conquista", "uf": "BA", "macrorregiao": "Centro-Sul", "territorio": "Sudoeste Baiano", "lat": -14.8619, "lon": -40.8442, "cd_principal": "CD-VDC", "lead_time": 1},
    {"municipio": "Jequié", "uf": "BA", "macrorregiao": "Centro-Sul", "territorio": "Médio Rio de Contas", "lat": -13.8578, "lon": -40.0836, "cd_principal": "CD-VDC", "lead_time": 1},
    {"municipio": "Santo Antônio de Jesus", "uf": "BA", "macrorregiao": "Recôncavo", "territorio": "Recôncavo", "lat": -12.9689, "lon": -39.2614, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Valença", "uf": "BA", "macrorregiao": "Sul", "territorio": "Costa do Dendê", "lat": -13.3703, "lon": -39.0731, "cd_principal": "CD-ILH", "lead_time": 1},
    {"municipio": "Ilhéus", "uf": "BA", "macrorregiao": "Sul", "territorio": "Litoral Sul (Costa do Cacau)", "lat": -14.7935, "lon": -39.0464, "cd_principal": "CD-ILH", "lead_time": 1},
    {"municipio": "Itabuna", "uf": "BA", "macrorregiao": "Sul", "territorio": "Litoral Sul (Costa do Cacau)", "lat": -14.7876, "lon": -39.2781, "cd_principal": "CD-ILH", "lead_time": 1},
    {"municipio": "Porto Seguro", "uf": "BA", "macrorregiao": "Extremo Sul", "territorio": "Costa do Descobrimento", "lat": -16.4435, "lon": -39.0643, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Eunápolis", "uf": "BA", "macrorregiao": "Extremo Sul", "territorio": "Costa do Descobrimento", "lat": -16.3716, "lon": -39.5821, "cd_principal": "CD-ILH", "lead_time": 2},
    {"municipio": "Teixeira de Freitas", "uf": "BA", "macrorregiao": "Extremo Sul", "territorio": "Extremo Sul", "lat": -17.5399, "lon": -39.7419, "cd_principal": "CD-ILH", "lead_time": 2},
]

POLOS_SE = [
    {"municipio": "Aracaju", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Grande Aracaju", "lat": -10.9472, "lon": -37.0731, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "Nossa Senhora do Socorro", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Grande Aracaju", "lat": -10.8547, "lon": -37.1261, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "São Cristóvão", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Grande Aracaju", "lat": -11.0147, "lon": -37.2064, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "Itabaiana", "uf": "SE", "macrorregiao": "Agreste Sergipano", "territorio": "Agreste Central Sergipano", "lat": -10.6844, "lon": -37.4258, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Lagarto", "uf": "SE", "macrorregiao": "Agreste Sergipano", "territorio": "Centro-Sul Sergipano", "lat": -10.9169, "lon": -37.6689, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Estância", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Sul Sergipano", "lat": -11.2683, "lon": -37.4383, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "Tobias Barreto", "uf": "SE", "macrorregiao": "Agreste Sergipano", "territorio": "Centro-Sul Sergipano", "lat": -11.1839, "lon": -37.9978, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Simão Dias", "uf": "SE", "macrorregiao": "Agreste Sergipano", "territorio": "Centro-Sul Sergipano", "lat": -10.7383, "lon": -37.8117, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Propriá", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Baixo São Francisco Sergipano", "lat": -10.2111, "lon": -36.8403, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Nossa Senhora da Glória", "uf": "SE", "macrorregiao": "Sertão Sergipano", "territorio": "Alto Sertão Sergipano", "lat": -10.2183, "lon": -37.4203, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Boquim", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Sul Sergipano", "lat": -11.1467, "lon": -37.6203, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "Capela", "uf": "SE", "macrorregiao": "Leste Sergipano", "territorio": "Leste Sergipano", "lat": -10.5033, "lon": -37.0528, "cd_principal": "CD-ILH", "lead_time": 3},
]

POLOS_AL = [
    {"municipio": "Maceió", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Metropolitana de Maceió", "lat": -9.6658, "lon": -35.7353, "cd_principal": "CD-ILH", "lead_time": 4},
    {"municipio": "Rio Largo", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Metropolitana de Maceió", "lat": -9.4783, "lon": -35.8533, "cd_principal": "CD-ILH", "lead_time": 4},
    {"municipio": "Marechal Deodoro", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Metropolitana de Maceió", "lat": -9.7103, "lon": -35.8950, "cd_principal": "CD-ILH", "lead_time": 4},
    {"municipio": "Arapiraca", "uf": "AL", "macrorregiao": "Agreste Alagoano", "territorio": "Agreste Alagoano", "lat": -9.7525, "lon": -36.6611, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Palmeira dos Índios", "uf": "AL", "macrorregiao": "Agreste Alagoano", "territorio": "Agreste Alagoano", "lat": -9.4072, "lon": -36.6275, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "União dos Palmares", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Zona da Mata Alagoana", "lat": -9.1628, "lon": -36.0319, "cd_principal": "CD-JUA", "lead_time": 4},
    {"municipio": "Penedo", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Baixo São Francisco Alagoano", "lat": -10.2903, "lon": -36.5864, "cd_principal": "CD-ILH", "lead_time": 3},
    {"municipio": "São Miguel dos Campos", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Leste Alagoano", "lat": -9.7811, "lon": -36.0936, "cd_principal": "CD-ILH", "lead_time": 4},
    {"municipio": "Coruripe", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Leste Alagoano", "lat": -10.1256, "lon": -36.1756, "cd_principal": "CD-ILH", "lead_time": 4},
    {"municipio": "Delmiro Gouveia", "uf": "AL", "macrorregiao": "Sertão Alagoano", "territorio": "Sertão Alagoano", "lat": -9.3886, "lon": -37.9992, "cd_principal": "CD-JUA", "lead_time": 2},
    {"municipio": "Santana do Ipanema", "uf": "AL", "macrorregiao": "Sertão Alagoano", "territorio": "Sertão Alagoano", "lat": -9.3783, "lon": -37.2453, "cd_principal": "CD-JUA", "lead_time": 3},
    {"municipio": "Porto Calvo", "uf": "AL", "macrorregiao": "Leste Alagoano", "territorio": "Litoral Norte Alagoano", "lat": -9.0450, "lon": -35.3983, "cd_principal": "CD-ILH", "lead_time": 4},
]

PREFIXOS_CANAL = {
    "Atacado_Distribuidor": [
        "Distribuidora Regional", "Atacadão Alimentos", "Central de Distribuição",
        "Comercial Atacadista", "Mega Atacado", "Borges Distribuidora"
    ],
    "Key_Account": [
        "Rede Supermercados", "Grupo Hiper", "Hipermercado Horizonte",
        "Rede Aliança Varejo", "Grupo Nordeste Foods", "Super Center"
    ],
    "Varejo_Alimentar": [
        "Supermercado Bom Dia", "Mercadinho Central", "Empório Popular",
        "Mercado Família", "Armazém do Bairro", "Supermercado Sol"
    ],
}


def gerar_cnpj_ficticio(indice: int) -> str:
    """Gera CNPJ fictício (prefixo 90) com dígitos verificadores matematicamente válidos."""
    raiz = 100000 + ((indice * 7331) % 899999)
    base = f"90{raiz:06d}0001"
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]

    soma1 = sum(int(d) * p for d, p in zip(base, pesos1))
    r1 = soma1 % 11
    d1 = 0 if r1 < 2 else 11 - r1

    base2 = base + str(d1)
    soma2 = sum(int(d) * p for d, p in zip(base2, pesos2))
    r2 = soma2 % 11
    d2 = 0 if r2 < 2 else 11 - r2

    return f"{base[0:2]}.{base[2:5]}.{base[5:8]}/{base[8:12]}-{d1}{d2}"


def montar_dataframe_clientes() -> pd.DataFrame:
    """Constrói 126 clientes fictícios (78 BA, 24 SE, 24 AL) equilibrados entre os 3 canais."""
    rng = random.Random(42)
    canais = ["Atacado_Distribuidor", "Key_Account", "Varejo_Alimentar"]
    clientes = []
    idx = 1

    def criar_cliente(polo: dict, canal: str):
        nonlocal idx
        prefixo = rng.choice(PREFIXOS_CANAL[canal])
        sufixo = "S.A." if canal == "Key_Account" else "Ltda."
        cidade_curta = polo["municipio"].split(" ")[0]

        if canal == "Key_Account":
            porte = "Estrategico"
            potencial_cx = rng.randint(4800, 12500)
            prazo_pgto = rng.choice([60, 75, 90])
        elif canal == "Atacado_Distribuidor":
            porte = "Grande"
            potencial_cx = rng.randint(3200, 8800)
            prazo_pgto = rng.choice([45, 60])
        else:
            porte = rng.choice(["Medio", "Medio_Grande"])
            potencial_cx = rng.randint(1400, 3900)
            prazo_pgto = rng.choice([28, 30, 45])

        limite_credito = round(potencial_cx * 72.0 * rng.uniform(1.3, 1.8), 2)
        data_cadastro = hoje_bahia() - timedelta(days=rng.randint(120, 1450))
        status = "Ativo" if rng.random() > 0.04 else "Em Monitoramento"

        clientes.append({
            "Cliente_ID": f"CLI-{idx:04d}",
            "CNPJ": gerar_cnpj_ficticio(idx),
            "Razao_Social": f"{prefixo} {polo['municipio']} {sufixo}",
            "Nome_Fantasia": f"{prefixo} {cidade_curta} #{idx:03d}",
            "Canal_Venda": canal,
            "Porte_Cliente": porte,
            "UF": polo["uf"],
            "Municipio": polo["municipio"],
            "Macrorregiao": polo["macrorregiao"],
            "Territorio_Identidade": polo["territorio"],
            "Latitude": polo["lat"],
            "Longitude": polo["lon"],
            "CD_Principal_ID": polo["cd_principal"],
            "Atendimento_Multi_CD": "Sim",
            "Lead_Time_Dias": polo["lead_time"],
            "Potencial_Mensal_Caixas": potencial_cx,
            "Limite_Credito_BRL": limite_credito,
            "Prazo_Medio_Pgto_Dias": prazo_pgto,
            "Status_Cliente": status,
            "Data_Cadastro": data_cadastro,
        })
        idx += 1

    # Bahia: 26 polos x 3 canais = 78 clientes
    for polo in POLOS_BA:
        for canal in canais:
            criar_cliente(polo, canal)

    # Sergipe: 12 polos x 2 clientes = 24 clientes (8 por canal)
    for i, polo in enumerate(POLOS_SE):
        criar_cliente(polo, canais[(i * 2) % 3])
        criar_cliente(polo, canais[(i * 2 + 1) % 3])

    # Alagoas: 12 polos x 2 clientes = 24 clientes (8 por canal)
    for i, polo in enumerate(POLOS_AL):
        criar_cliente(polo, canais[(i * 2) % 3])
        criar_cliente(polo, canais[(i * 2 + 1) % 3])

    return pd.DataFrame(clientes)


# ==============================================================================
# 3. CRIAÇÃO DA TABELA DIM_CLIENTES E EVOLUÇÃO DA FATO_DEMANDA_VENDAS
# ==============================================================================
def garantir_dim_clientes(conn) -> pd.DataFrame:
    conn.execute(text("""
        IF OBJECT_ID('dbo.Dim_Clientes', 'U') IS NULL
        BEGIN
            CREATE TABLE dbo.Dim_Clientes (
                Cliente_ID VARCHAR(15) NOT NULL PRIMARY KEY,
                CNPJ VARCHAR(20) NOT NULL,
                Razao_Social VARCHAR(140) NOT NULL,
                Nome_Fantasia VARCHAR(120) NOT NULL,
                Canal_Venda VARCHAR(40) NOT NULL,
                Porte_Cliente VARCHAR(30) NOT NULL,
                UF CHAR(2) NOT NULL,
                Municipio VARCHAR(80) NOT NULL,
                Macrorregiao VARCHAR(60) NOT NULL,
                Territorio_Identidade VARCHAR(80) NOT NULL,
                Latitude DECIMAL(9,6) NOT NULL,
                Longitude DECIMAL(9,6) NOT NULL,
                CD_Principal_ID VARCHAR(10) NOT NULL,
                Atendimento_Multi_CD VARCHAR(5) NOT NULL,
                Lead_Time_Dias INT NOT NULL,
                Potencial_Mensal_Caixas INT NOT NULL,
                Limite_Credito_BRL DECIMAL(14,2) NOT NULL,
                Prazo_Medio_Pgto_Dias INT NOT NULL,
                Status_Cliente VARCHAR(30) NOT NULL,
                Data_Cadastro DATE NOT NULL
            );
        END
    """))

    qtd_existente = conn.execute(text("SELECT COUNT(*) FROM dbo.Dim_Clientes")).scalar()
    if qtd_existente == 0:
        df_cli = montar_dataframe_clientes()
        df_cli.to_sql("Dim_Clientes", conn, if_exists="append", index=False, chunksize=250)
        print(f"Dim_Clientes populada com {len(df_cli)} clientes (BA: 78 | SE: 24 | AL: 24).")
    else:
        print(f"Dim_Clientes já existe com {qtd_existente} clientes (nenhuma duplicidade criada).")

    return pd.read_sql("SELECT * FROM dbo.Dim_Clientes", conn)


def garantir_colunas_vendas_demanda(conn):
    colunas_novas = {
        "Cliente_ID": "VARCHAR(15) NULL",
        "UF_Cliente": "CHAR(2) NULL",
        "Numero_Pedido": "VARCHAR(30) NULL",
        "Valor_Bruto_BRL": "DECIMAL(14,2) NULL",
        "Valor_Faturado_BRL": "DECIMAL(14,2) NULL",
        "Valor_Corte_Ruptura_BRL": "DECIMAL(14,2) NULL",
        "Status_Pedido": "VARCHAR(25) NULL",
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
            print(f"Coluna adicionada em Fato_Demanda_Vendas: {col}")


def vincular_historico_existente(conn, df_clientes: pd.DataFrame):
    """Preenche Cliente_ID e valores financeiros nas linhas antigas sem apagar histórico."""
    pk_col = conn.execute(text("""
        SELECT TOP 1 c.name FROM sys.columns c
        WHERE c.object_id = OBJECT_ID('dbo.Fato_Demanda_Vendas') AND c.is_identity = 1
    """)).scalar()

    if not pk_col:
        conn.execute(text("ALTER TABLE dbo.Fato_Demanda_Vendas ADD Venda_ID INT IDENTITY(1,1);"))
        pk_col = "Venda_ID"

    df_pendentes = pd.read_sql(text(f"""
        SELECT [{pk_col}], Data_Referencia, Unidade_ID, Canal_Venda, SKU_ID,
               Qtd_Pedidos_Carteira_Caixas, Qtd_Faturada_Real_Caixas, Qtd_Corte_Ruptura_Caixas
        FROM dbo.Fato_Demanda_Vendas
        WHERE Cliente_ID IS NULL
    """), conn)

    if df_pendentes.empty:
        print("Todo o histórico da Fato_Demanda_Vendas já está vinculado a clientes.")
        return

    df_prod = pd.read_sql("SELECT * FROM dbo.Dim_Produtos", conn)
    preco_col = "Preco_Venda_BRL" if "Preco_Venda_BRL" in df_prod.columns else "Preco_Venda_Caixa"
    mapa_preco = dict(zip(df_prod["SKU_ID"], df_prod[preco_col].astype(float)))

    # Pré-organiza clientes por canal e CD principal (75% CD principal / 25% cross-CD)
    rng = random.Random(2026)
    por_canal = {}
    for canal, grp in df_clientes.groupby("Canal_Venda"):
        por_canal[canal] = {
            "todos": grp.to_dict("records"),
            "pesos_todos": grp["Potencial_Mensal_Caixas"].tolist(),
            "por_cd": {
                cd: (sub.to_dict("records"), sub["Potencial_Mensal_Caixas"].tolist())
                for cd, sub in grp.groupby("CD_Principal_ID")
            },
        }

    seq_por_data = {}
    registros_upd = []
    for _, row in df_pendentes.iterrows():
        canal = row["Canal_Venda"]
        cd = row["Unidade_ID"]
        pool_info = por_canal[canal]

        if cd in pool_info["por_cd"] and rng.random() < 0.75:
            cli_list, pesos = pool_info["por_cd"][cd]
        else:
            cli_list, pesos = pool_info["todos"], pool_info["pesos_todos"]

        cli = rng.choices(cli_list, weights=pesos, k=1)[0]
        dt = pd.to_datetime(row["Data_Referencia"]).date()
        seq_por_data[dt] = seq_por_data.get(dt, 0) + 1

        preco = mapa_preco.get(row["SKU_ID"], 65.0)
        qtd_ped = int(row["Qtd_Pedidos_Carteira_Caixas"])
        qtd_fat = int(row["Qtd_Faturada_Real_Caixas"])
        qtd_cor = int(row["Qtd_Corte_Ruptura_Caixas"])

        status = "Faturado Integral" if qtd_cor == 0 else ("Corte Parcial" if qtd_fat > 0 else "Ruptura Total")

        registros_upd.append({
            pk_col: int(row[pk_col]),
            "Cliente_ID": cli["Cliente_ID"],
            "UF_Cliente": cli["UF"],
            "Numero_Pedido": f"PED-{dt.strftime('%Y%m%d')}-{seq_por_data[dt]:04d}",
            "Valor_Bruto_BRL": round(qtd_ped * preco, 2),
            "Valor_Faturado_BRL": round(qtd_fat * preco, 2),
            "Valor_Corte_Ruptura_BRL": round(qtd_cor * preco, 2),
            "Status_Pedido": status,
        })

    df_upd = pd.DataFrame(registros_upd)
    conn.execute(text("DROP TABLE IF EXISTS dbo._stg_vinculo_clientes;"))
    df_upd.to_sql("_stg_vinculo_clientes", conn, if_exists="replace", index=False, chunksize=250)

    conn.execute(text(f"""
        UPDATE f
        SET f.Cliente_ID = s.Cliente_ID,
            f.UF_Cliente = s.UF_Cliente,
            f.Numero_Pedido = s.Numero_Pedido,
            f.Valor_Bruto_BRL = s.Valor_Bruto_BRL,
            f.Valor_Faturado_BRL = s.Valor_Faturado_BRL,
            f.Valor_Corte_Ruptura_BRL = s.Valor_Corte_Ruptura_BRL,
            f.Status_Pedido = s.Status_Pedido
        FROM dbo.Fato_Demanda_Vendas f
        INNER JOIN dbo._stg_vinculo_clientes s ON f.[{pk_col}] = s.[{pk_col}];
    """))
    conn.execute(text("DROP TABLE IF EXISTS dbo._stg_vinculo_clientes;"))

    # Cria Foreign Key se ainda não existir
    conn.execute(text("""
        IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Fato_Demanda_Clientes')
        BEGIN
            ALTER TABLE dbo.Fato_Demanda_Vendas
            ADD CONSTRAINT FK_Fato_Demanda_Clientes
            FOREIGN KEY (Cliente_ID) REFERENCES dbo.Dim_Clientes(Cliente_ID);
        END
    """))
    print(f"Histórico enriquecido: {len(df_upd)} linhas vinculadas a clientes (BA/SE/AL) com valores em R$.")


def exportar_csvs_atualizados():
    with engine.connect() as conn:
        for tabela in ["Dim_Clientes", "Fato_Demanda_Vendas"]:
            df = pd.read_sql(f"SELECT * FROM dbo.{tabela}", conn)
            caminho = PASTA_EXPORT_CSV / f"{tabela}.csv"
            df.to_csv(caminho, index=False, sep=";", encoding="utf-8-sig")
            print(f"CSV atualizado: {caminho.name} ({len(df)} linhas)")


if __name__ == "__main__":
    with engine.begin() as conn:
        df_cli = garantir_dim_clientes(conn)
        garantir_colunas_vendas_demanda(conn)
        vincular_historico_existente(conn, df_cli)
    exportar_csvs_atualizados()