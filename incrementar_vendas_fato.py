import random
import urllib.parse
from datetime import date, timedelta
import pandas as pd
from sqlalchemy import create_engine, text

SERVER_NAME = "localhost"  # Ajuste para .\SQLEXPRESS se necessário
DATABASE_NAME = "SOP_Mabele_Biscoitos"

CONN_STR = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={urllib.parse.quote_plus(CONN_STR)}")

# ID_Registro é IDENTITY no SQL Server, por isso fica fora do INSERT
COLUNAS_INSERT = [
    "Data_Referencia",
    "Unidade_ID",
    "Canal_Venda",
    "SKU_ID",
    "Qtd_Forecast_Caixas",
    "Qtd_Pedidos_Carteira_Caixas",
    "Qtd_Faturada_Real_Caixas",
    "Qtd_Corte_Ruptura_Caixas",
    "Cliente_ID",
    "UF_Cliente",
    "Numero_Pedido",
    "Valor_Bruto_BRL",
    "Valor_Faturado_BRL",
    "Valor_Corte_Ruptura_BRL",
    "Status_Pedido",
    "Data_Prometida_Entrega",
    "Data_Entrega_Real",
    "Transit_Time_Real_Dias",
    "Atraso_Dias",
    "Flag_On_Time",
    "Flag_In_Full",
    "Flag_OTIF",
    "Motivo_Falha_OTIF",
]


def incrementar_vendas(pct_carteira: float = 0.25, max_skus_por_pedido: int = 3) -> None:
    hoje = date.today()

    with engine.begin() as conn:
        ultima_data = conn.execute(
            text("SELECT MAX(Data_Referencia) FROM dbo.Fato_Demanda_Vendas")
        ).scalar()

        inicio = (ultima_data + timedelta(days=1)) if ultima_data else hoje
        if inicio > hoje:
            print(f"Fato_Demanda_Vendas já está atualizada até {ultima_data}.")
            return

        clientes = pd.read_sql(
            "SELECT Cliente_ID, Unidade_ID, Canal_Venda, COALESCE(UF, 'BA') AS UF FROM dbo.Dim_Clientes",
            conn,
        )
        produtos = pd.read_sql(
            """
            SELECT SKU_ID, CAST(Preco_Venda_BRL AS FLOAT) AS Preco_Venda_BRL
            FROM dbo.Dim_Produtos
            WHERE Preco_Venda_BRL IS NOT NULL
            """,
            conn,
        )

        if clientes.empty or produtos.empty:
            print("Dim_Clientes ou Dim_Produtos sem dados válidos. Operação cancelada.")
            return

        seq = int(
            conn.execute(
                text("SELECT ISNULL(MAX(ID_Registro), 0) FROM dbo.Fato_Demanda_Vendas")
            ).scalar()
        )

        pedidos_existentes = {
            r[0]
            for r in conn.execute(
                text("SELECT Numero_Pedido FROM dbo.Fato_Demanda_Vendas WHERE Numero_Pedido IS NOT NULL")
            ).fetchall()
        }

        registros = []
        data_cursor = inicio

        while data_cursor <= hoje:
            if data_cursor.weekday() < 6:
                qtd_clientes = max(1, int(len(clientes) * pct_carteira))
                amostra_clientes = clientes.sample(n=min(qtd_clientes, len(clientes)))

                for _, cli in amostra_clientes.iterrows():
                    n_skus = random.randint(1, min(max_skus_por_pedido, len(produtos)))
                    amostra_produtos = produtos.sample(n=n_skus)

                    for _, prod in amostra_produtos.iterrows():
                        seq += 1
                        num_pedido = f"PED-{data_cursor.strftime('%Y%m%d')}-{seq:06d}"
                        while num_pedido in pedidos_existentes:
                            seq += 1
                            num_pedido = f"PED-{data_cursor.strftime('%Y%m%d')}-{seq:06d}"
                        pedidos_existentes.add(num_pedido)

                        forecast_cx = random.randint(25, 160)
                        pedido_cx = max(10, int(round(forecast_cx * random.uniform(0.8, 1.2))))

                        sorteio = random.random()
                        if sorteio < 0.02:
                            corte_cx = pedido_cx
                        elif sorteio < 0.12:
                            corte_cx = random.randint(1, max(1, int(pedido_cx * 0.4)))
                        else:
                            corte_cx = 0

                        faturado_cx = max(0, pedido_cx - corte_cx)
                        preco = float(prod["Preco_Venda_BRL"])

                        lead_prometido = random.randint(2, 5)
                        data_prometida = data_cursor + timedelta(days=lead_prometido)

                        if faturado_cx == 0:
                            data_entrega = None
                            transit_time = None
                            atraso_dias = None
                            flag_on_time = None
                        else:
                            atraso_dias = random.choice([0, 0, 0, 0, 0, 1, 2, 3])
                            data_entrega = data_prometida + timedelta(days=atraso_dias)
                            transit_time = (data_entrega - data_cursor).days
                            flag_on_time = 1 if atraso_dias == 0 else 0

                        flag_in_full = 1 if corte_cx == 0 else 0
                        flag_otif = 1 if (flag_in_full == 1 and flag_on_time == 1) else 0

                        if flag_otif == 1:
                            motivo = "OTIF OK"
                            status = "Faturado Integral"
                        elif faturado_cx == 0:
                            motivo = "Ruptura Total"
                            status = "Cancelado/Ruptura"
                        elif corte_cx > 0 and flag_on_time == 0:
                            motivo = "Corte + Atraso"
                            status = "Corte Parcial"
                        elif corte_cx > 0:
                            motivo = "Falha Volume (Corte)"
                            status = "Corte Parcial"
                        else:
                            motivo = "Atraso Transporte"
                            status = "Entregue com Atraso"

                        registros.append({
                            "Data_Referencia": data_cursor,
                            "Unidade_ID": cli["Unidade_ID"],
                            "Canal_Venda": cli["Canal_Venda"],
                            "SKU_ID": prod["SKU_ID"],
                            "Qtd_Forecast_Caixas": forecast_cx,
                            "Qtd_Pedidos_Carteira_Caixas": pedido_cx,
                            "Qtd_Faturada_Real_Caixas": faturado_cx,
                            "Qtd_Corte_Ruptura_Caixas": corte_cx,
                            "Cliente_ID": cli["Cliente_ID"],
                            "UF_Cliente": cli["UF"],
                            "Numero_Pedido": num_pedido,
                            "Valor_Bruto_BRL": round(pedido_cx * preco, 2),
                            "Valor_Faturado_BRL": round(faturado_cx * preco, 2),
                            "Valor_Corte_Ruptura_BRL": round(corte_cx * preco, 2),
                            "Status_Pedido": status,
                            "Data_Prometida_Entrega": data_prometida,
                            "Data_Entrega_Real": data_entrega,
                            "Transit_Time_Real_Dias": transit_time,
                            "Atraso_Dias": atraso_dias,
                            "Flag_On_Time": flag_on_time,
                            "Flag_In_Full": flag_in_full,
                            "Flag_OTIF": flag_otif,
                            "Motivo_Falha_OTIF": motivo,
                        })

            data_cursor += timedelta(days=1)

        if not registros:
            print(f"Nenhum registro gerado entre {inicio} e {hoje}.")
            return

        df_insert = pd.DataFrame(registros)[COLUNAS_INSERT]
        print(df_insert.columns.tolist())
        # df_insert.to_sql(
        #     name="Fato_Demanda_Vendas",
        #     schema="dbo",
        #     con=conn,
        #     if_exists="append",
        #     index=False,
        #     chunksize=500,
        # )
        print(f"[DRY-RUN] {len(df_insert)} linhas prontas ({inicio} até {hoje}); banco não alterado.")


if __name__ == "__main__":
    incrementar_vendas()