import urllib
import pandas as pd
from sqlalchemy import create_engine

SERVER_NAME = "localhost"  # Ajuste para .\SQLEXPRESS se necessário
DATABASE_NAME = "SOP_Mabele_Biscoitos"

params = urllib.parse.quote_plus(
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

with engine.connect() as conn:
    Dim_Clientes = pd.read_sql("SELECT * FROM Dim_Clientes", conn)
    Dim_Produtos = pd.read_sql("SELECT * FROM Dim_Produtos", conn)
    Dim_Unidades = pd.read_sql("SELECT * FROM Dim_Unidades", conn)
    Dim_funcionarios = pd.read_sql("SELECT * FROM Dim_Funcionarios", conn)
    Dim_tabela_frete = pd.read_sql("SELECT * FROM Dim_tabela_frete", conn)
    Fato_Demanda_Vendas = pd.read_sql("SELECT * FROM Fato_Demanda_Vendas", conn)
    Fato_Producao_Capacidade = pd.read_sql("SELECT * FROM Fato_Producao_Capacidade", conn)
    Fato_Estoque_Diario = pd.read_sql("SELECT * FROM Fato_Estoque_Diario", conn)
    Fato_Controle_Ponto = pd.read_sql("SELECT * FROM Fato_Controle_Ponto", conn)
    Fato_Lancamentos_Financeiros = pd.read_sql("SELECT * FROM Fato_Lancamentos_Financeiros", conn)
    LTIFR = pd.read_sql("SELECT * FROM LTIFR", conn)