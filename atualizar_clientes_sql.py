import os
import random
import urllib.parse
from datetime import date
import pandas as pd
from sqlalchemy import create_engine, text

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==============================================================================
# CONFIGURAÇÃO DE CONEXÃO E GOVERNANÇA
# ==============================================================================
SERVER_NAME = os.getenv("SQL_SERVER", "localhost")
DATABASE_NAME = os.getenv("SQL_DATABASE", "SOP_Mabele_Biscoitos")
ODBC_DRIVER = os.getenv("ODBC_DRIVER", "ODBC Driver 17 for SQL Server")

# Base atual: 126 clientes (último ID: CLI-126)
# Mesmo padrão do RH (META_ATIVOS): o script converge suavemente até a meta
META_CLIENTES_ATIVOS = int(os.getenv("CLI_META_ATIVOS", "160"))
DRY_RUN = os.getenv("CLI_DRY_RUN", "true").lower() in ("1", "true", "yes", "sim")

CONN_STR = (
    f"DRIVER={{{ODBC_DRIVER}}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    "Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={urllib.parse.quote_plus(CONN_STR)}")

# ==============================================================================
# BASE GEOGRÁFICA E LOGÍSTICA (Alinhada com Dim_Unidades e Dim_Tabela_Frete)
# ==============================================================================
MUNICIPIOS_BASE = [
    {
        "uf": "BA", "municipio": "Salvador",
        "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador",
        "lat": -12.9714, "lon": -38.5014, "cd": "CD-SSA", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Lauro de Freitas",
        "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador",
        "lat": -12.8944, "lon": -38.3272, "cd": "CD-SSA", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Feira de Santana",
        "macrorregiao": "Leste / RMS", "territorio": "Portal do Sertão",
        "lat": -12.2664, "lon": -38.9663, "cd": "CD-SSA", "lead_time": 1, "multi_cd": "Sim",
    },
    {
        "uf": "BA", "municipio": "Camaçari",
        "macrorregiao": "Metropolitana", "territorio": "Metropolitano de Salvador",
        "lat": -12.6975, "lon": -38.3242, "cd": "CD-SSA", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Ilhéus",
        "macrorregiao": "Sul", "territorio": "Litoral Sul (Costa do Cacau)",
        "lat": -14.7889, "lon": -39.0494, "cd": "CD-ILH", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Itabuna",
        "macrorregiao": "Sul", "territorio": "Litoral Sul (Costa do Cacau)",
        "lat": -14.7856, "lon": -39.2803, "cd": "CD-ILH", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Vitória da Conquista",
        "macrorregiao": "Sudoeste", "territorio": "Sudoeste Baiano",
        "lat": -14.8619, "lon": -40.8442, "cd": "CD-VDC", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Jequié",
        "macrorregiao": "Sudoeste", "territorio": "Médio Rio de Contas",
        "lat": -13.8575, "lon": -40.0836, "cd": "CD-VDC", "lead_time": 2, "multi_cd": "Sim",
    },
    {
        "uf": "BA", "municipio": "Juazeiro",
        "macrorregiao": "Norte", "territorio": "Sertão do São Francisco",
        "lat": -9.4119, "lon": -40.4986, "cd": "CD-JUA", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "PE", "municipio": "Petrolina",
        "macrorregiao": "Norte", "territorio": "Sertão do São Francisco",
        "lat": -9.3891, "lon": -40.5030, "cd": "CD-JUA", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Barreiras",
        "macrorregiao": "Oeste", "territorio": "Bacia do Rio Grande",
        "lat": -12.1528, "lon": -44.9900, "cd": "CD-BAR", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "BA", "municipio": "Luís Eduardo Magalhães",
        "macrorregiao": "Oeste", "territorio": "Bacia do Rio Grande",
        "lat": -12.0947, "lon": -45.7872, "cd": "CD-BAR", "lead_time": 1, "multi_cd": "Nao",
    },
    {
        "uf": "SE", "municipio": "Aracaju",
        "macrorregiao": "Nordeste", "territorio": "Grande Aracaju",
        "lat": -10.9472, "lon": -37.0731, "cd": "CD-SSA", "lead_time": 2, "multi_cd": "Sim",
    },
    {
        "uf": "AL", "municipio": "Maceió",
        "macrorregiao": "Nordeste", "territorio": "Região Metropolitana Maceió",
        "lat": -9.6658, "lon": -35.7353, "cd": "CD-SSA", "lead_time": 3, "multi_cd": "Sim",
    },
]

CANAIS_PORTES = [
    ("Supermercado Regional", "Medio", (250, 900), 28, 3.8),
    ("Atacarejo / Cash & Carry", "Grande", (900, 3200), 35, 1.5),
    ("Distribuidor Autorizado", "Grande", (1200, 4500), 42, 1.2),
    ("Varejo de Vizinhanca", "Pequeno", (60, 260), 14, 4.2),
    ("Padaria / Confeitaria", "Pequeno", (40, 180), 14, 2.0),
    ("Rede de Supermercados", "Key Account", (2500, 8000), 45, 0.8),
]

PREFIXOS_NOME = [
    "Supermercado", "Mercadinho", "Atacadão", "Empório", "Distribuidora",
    "Comercial", "Central de Alimentos", "Hiper", "Armazém", "Ponto Certo",
]
COMPLEMENTOS_NOME = [
    "Bahia", "Sol Nascente", "Boa Vista", "Recôncavo", "São Francisco",
    "Cacau", "Oeste", "Litoral", "Progresso", "Estrela", "União",
    "Aliança", "Ouro Verde", "Sertão", "Vitória", "Horizonte", "Mais Você",
    "Econômico", "Familiar", "Real", "Novo Tempo", "Bela Vista",
]

# ==============================================================================
# GERADOR DE CNPJ VÁLIDO (MÓDULO 11)
# ==============================================================================
def gerar_cnpj_unico(cnpjs_existentes: set[str]) -> str:
    """Gera um CNPJ válido (Módulo 11) garantindo unicidade contra o banco."""
    while True:
        base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
        pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        r1 = sum(n * p for n, p in zip(base, pesos1)) % 11
        d1 = 0 if r1 < 2 else 11 - r1
        base.append(d1)
        pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        r2 = sum(n * p for n, p in zip(base, pesos2)) % 11
        d2 = 0 if r2 < 2 else 11 - r2
        base.append(d2)

        cnpj_fmt = (
            f"{''.join(map(str, base[:2]))}."
            f"{''.join(map(str, base[2:5]))}."
            f"{''.join(map(str, base[5:8]))}/"
            f"{''.join(map(str, base[8:12]))}-"
            f"{''.join(map(str, base[12:]))}"
        )
        if cnpj_fmt not in cnpjs_existentes:
            cnpjs_existentes.add(cnpj_fmt)
            return cnpj_fmt


def proximo_seq_cliente(conn) -> int:
    ultimo = conn.execute(
        text(
            """
            SELECT MAX(TRY_CAST(SUBSTRING(Cliente_ID, 5, 10) AS INT))
            FROM dbo.Dim_Clientes
            """
        )
    ).scalar()
    return (int(ultimo) + 1) if ultimo is not None else 1


def carregar_cnpjs_existentes(conn) -> set[str]:
    rows = conn.execute(
        text("SELECT CNPJ FROM dbo.Dim_Clientes WHERE CNPJ IS NOT NULL")
    ).fetchall()
    return {str(r[0]) for r in rows}


def calcular_entrada_clientes(ativos: int, meta: int = META_CLIENTES_ATIVOS) -> int:
    """Crescimento previsível com convergência suave até META_CLIENTES_ATIVOS."""
    gap = meta - ativos
    if gap <= 0:
        return 0
    if gap > 20:
        return min(gap, random.randint(5, 8))
    if gap > 5:
        return min(gap, random.randint(3, 6))
    return min(gap, random.randint(1, 3))


def gerar_cliente(seq: int, cnpjs_existentes: set[str]) -> dict:
    local = random.choice(MUNICIPIOS_BASE)
    pesos_canal = [c[4] for c in CANAIS_PORTES]
    canal, porte, (pot_min, pot_max), prazo_pgto, _ = random.choices(
        CANAIS_PORTES, weights=pesos_canal, k=1
    )[0]

    prefixo = random.choice(PREFIXOS_NOME)
    comp = random.choice(COMPLEMENTOS_NOME)
    fantasia = f"{prefixo} {comp} {local['municipio']}"
    razao = f"{fantasia} Comercio de Alimentos Ltda"

    lat = round(local["lat"] + random.uniform(-0.025, 0.025), 6)
    lon = round(local["lon"] + random.uniform(-0.025, 0.025), 6)

    potencial_cx = random.randint(pot_min, pot_max)
    limite_credito = round(potencial_cx * random.uniform(65.0, 105.0), 2)

    return {
        "Cliente_ID": f"CLI-{seq:03d}",
        "CNPJ": gerar_cnpj_unico(cnpjs_existentes),
        "Razao_Social": razao[:140],
        "Nome_Fantasia": fantasia[:120],
        "Canal_Venda": canal,
        "Porte_Cliente": porte,
        "UF": local["uf"],
        "Municipio": local["municipio"],
        "Macrorregiao": local["macrorregiao"],
        "Territorio_Identidade": local["territorio"],
        "Latitude": lat,
        "Longitude": lon,
        "CD_Principal_ID": local["cd"],
        "Atendimento_Multi_CD": local["multi_cd"],
        "Lead_Time_Dias": local["lead_time"],
        "Potencial_Mensal_Caixas": potencial_cx,
        "Limite_Credito_BRL": limite_credito,
        "Prazo_Medio_Pgto_Dias": prazo_pgto,
        "Status_Cliente": "Ativo",
        "Data_Cadastro": date.today(),
    }


def run(dry_run: bool = DRY_RUN) -> None:
    with engine.begin() as conn:
        ativos = int(
            conn.execute(
                text("SELECT COUNT(*) FROM dbo.Dim_Clientes WHERE Status_Cliente = 'Ativo'")
            ).scalar()
        )
        seq = proximo_seq_cliente(conn)
        cnpjs_existentes = carregar_cnpjs_existentes(conn)

        qtd_novos = calcular_entrada_clientes(ativos, META_CLIENTES_ATIVOS)

        if qtd_novos == 0:
            print(f"[OK] Clientes ativos: {ativos} | Meta: {META_CLIENTES_ATIVOS}. Nenhuma inclusão necessária.")
            return

        novos_registros = [gerar_cliente(seq + i, cnpjs_existentes) for i in range(qtd_novos)]
        novos_df = pd.DataFrame(novos_registros)

        if dry_run:
            print(
                f"[DRY-RUN] Ativos: {ativos} | Meta: {META_CLIENTES_ATIVOS} | "
                f"Próximo ID: CLI-{seq:03d} | Planejado: +{qtd_novos} clientes"
            )
            print(
                novos_df[
                    [
                        "Cliente_ID", "CNPJ", "Nome_Fantasia", "Canal_Venda",
                        "Porte_Cliente", "Municipio", "UF", "CD_Principal_ID",
                        "Potencial_Mensal_Caixas", "Limite_Credito_BRL",
                    ]
                ].to_string(index=False)
            )
            return

        novos_df.to_sql(
            name="Dim_Clientes",
            schema="dbo",
            con=conn,
            if_exists="append",
            index=False,
            chunksize=200,
        )
        print(
            f"Dim_Clientes atualizada: +{len(novos_registros)} clientes "
            f"(de CLI-{seq:03d} até CLI-{seq + qtd_novos - 1:03d}) | "
            f"Ativos agora: {ativos + qtd_novos} | Meta: {META_CLIENTES_ATIVOS}"
        )


if __name__ == "__main__":
    run()