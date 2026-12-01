import urllib
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

# 1. CONFIGURAÇÃO DE DIRETÓRIOS E CONEXÃO SQL SERVER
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


# 2. CONTROLE INCREMENTAL (ÚLTIMA DATA E ÚLTIMO SALDO DE ESTOQUE)
def obter_proxima_data_inicial(conn) -> datetime.date:
    ultima_data = conn.execute(text("SELECT MAX(Data_Referencia) FROM Fato_Demanda_Vendas")).scalar()
    if ultima_data is None:
        return (datetime.now() - timedelta(days=30)).date()
    return ultima_data + timedelta(days=1)


def obter_ultimo_estoque(conn) -> dict:
    query = text("""
        SELECT e.Unidade_ID, e.SKU_ID, e.Saldo_Estoque_Caixas
        FROM Fato_Estoque_Diario e
        INNER JOIN (
            SELECT Unidade_ID, SKU_ID, MAX(Data_Posicao) AS MaxData
            FROM Fato_Estoque_Diario
            GROUP BY Unidade_ID, SKU_ID
        ) ult ON e.Unidade_ID = ult.Unidade_ID 
             AND e.SKU_ID = ult.SKU_ID 
             AND e.Data_Posicao = ult.MaxData
    """)
    df_est = pd.read_sql(query, conn)
    return {(r["Unidade_ID"], r["SKU_ID"]): int(r["Saldo_Estoque_Caixas"]) for _, r in df_est.iterrows()}


# 3. SIMULAÇÃO S&OP (+7 DIAS INCREMENTAIS)
def gerar_incrementos_sop(dias_para_incrementar: int = 7):
    np.random.seed(int(datetime.now().timestamp()) % 10000)

    with engine.begin() as conn:
        df_produtos = pd.read_sql("SELECT * FROM Dim_Produtos", conn)
        data_inicio = obter_proxima_data_inicial(conn)
        estoque_atual = obter_ultimo_estoque(conn)

        total_dias = 30 if not estoque_atual else dias_para_incrementar
        cds_regionais = ["CD-ILH", "CD-JUA", "CD-VDC", "CD-BAR"]
        canais = ["Atacado_Distribuidor", "Varejo_Alimentar", "Key_Account"]

        novos_producao, novos_demanda, novos_estoque = [], [], []
        print(f"Iniciando incremento de +{total_dias} dias a partir de {data_inicio}...")

        for d in range(total_dias):
            data_corrente = data_inicio + timedelta(days=d)
            dia_semana = data_corrente.weekday()
            fator_dia = 1.25 if dia_semana in [3, 4] else (0.35 if dia_semana == 6 else 1.0)

            for _, prod in df_produtos.iterrows():
                sku = prod["SKU_ID"]
                linha = prod["Linha_Producao"]
                categoria = prod["Categoria"]

                if ("FAB-SF", sku) not in estoque_atual:
                    estoque_atual[("FAB-SF", sku)] = int(np.random.randint(4500, 7500))
                for cd in cds_regionais:
                    if (cd, sku) not in estoque_atual:
                        estoque_atual[(cd, sku)] = int(np.random.randint(1300, 2500))

                # A. Produção Fábrica Simões Filho (FAB-SF)
                capacidade_fab = 2200 if categoria in ["Salgados", "Doces Secos"] else 1800
                if dia_semana == 6:
                    mps, prod_real, parada_h = 0, 0, 0.0
                else:
                    mps = int(capacidade_fab * np.random.uniform(0.82, 0.98))
                    eficiencia = np.random.uniform(0.84, 1.02)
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
                    "Horas_Parada_Nao_Programada": parada_h
                })

                saldo_fab = estoque_atual[("FAB-SF", sku)] + prod_real

                # B. Abastecimento e Demanda nos 4 CDs
                for cd in cds_regionais:
                    lote_transf = 420 if (estoque_atual[(cd, sku)] < 1700 and saldo_fab >= 420) else 0
                    saldo_fab -= lote_transf
                    estoque_disp_cd = estoque_atual[(cd, sku)] + lote_transf

                    for canal in canais:
                        base_canal = 115 if canal == "Atacado_Distribuidor" else (85 if canal == "Varejo_Alimentar" else 65)
                        forecast = int(base_canal * fator_dia * np.random.uniform(0.92, 1.12))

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

                        novos_demanda.append({
                            "Data_Referencia": data_corrente,
                            "Unidade_ID": cd,
                            "Canal_Venda": canal,
                            "SKU_ID": sku,
                            "Qtd_Forecast_Caixas": forecast,
                            "Qtd_Pedidos_Carteira_Caixas": pedidos,
                            "Qtd_Faturada_Real_Caixas": faturado,
                            "Qtd_Corte_Ruptura_Caixas": corte_ruptura
                        })

                    estoque_atual[(cd, sku)] = estoque_disp_cd
                    novos_estoque.append({
                        "Data_Posicao": data_corrente,
                        "Unidade_ID": cd,
                        "SKU_ID": sku,
                        "Saldo_Estoque_Caixas": estoque_disp_cd,
                        "Estoque_Seguranca_Caixas": 650,
                        "Estoque_Risco_Vencimento_Caixas": int(estoque_disp_cd * 0.07) if estoque_disp_cd > 2900 else 0
                    })

                estoque_atual[("FAB-SF", sku)] = saldo_fab
                novos_estoque.append({
                    "Data_Posicao": data_corrente,
                    "Unidade_ID": "FAB-SF",
                    "SKU_ID": sku,
                    "Saldo_Estoque_Caixas": saldo_fab,
                    "Estoque_Seguranca_Caixas": 2400,
                    "Estoque_Risco_Vencimento_Caixas": int(saldo_fab * 0.05) if saldo_fab > 8200 else 0
                })

        pd.DataFrame(novos_producao).to_sql("Fato_Producao_Capacidade", conn, if_exists="append", index=False)
        pd.DataFrame(novos_demanda).to_sql("Fato_Demanda_Vendas", conn, if_exists="append", index=False)
        pd.DataFrame(novos_estoque).to_sql("Fato_Estoque_Diario", conn, if_exists="append", index=False)
        print(f"Sucesso! +{total_dias} dias anexados ao SQL Server.")


# 4. EXPORTAÇÃO DOS CSVs CONSOLIDADOS PARA O POWER BI
def exportar_csvs_para_bi():
    tabelas = [
        "Dim_Produtos",
        "Dim_Unidades",
        "Fato_Demanda_Vendas",
        "Fato_Producao_Capacidade",
        "Fato_Estoque_Diario"
    ]
    with engine.connect() as conn:
        for tabela in tabelas:
            df = pd.read_sql(f"SELECT * FROM {tabela}", conn)
            caminho_csv = PASTA_EXPORT_CSV / f"{tabela}.csv"
            df.to_csv(caminho_csv, index=False, sep=";", encoding="utf-8-sig")
            print(f"CSV atualizado: {caminho_csv.name} ({len(df)} linhas)")


if __name__ == "__main__":
    gerar_incrementos_sop(dias_para_incrementar=7)
    exportar_csvs_para_bi()