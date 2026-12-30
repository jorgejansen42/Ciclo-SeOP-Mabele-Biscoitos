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

# Base atual após carga de Fiscal, Contabilidade, SST e Meio Ambiente: 461 registros (até FUNC-0461)
META_ATIVOS = int(os.getenv("RH_META_ATIVOS", "461"))
DRY_RUN = os.getenv("RH_DRY_RUN", "true").lower() in ("1", "true", "yes", "sim")

# Se True, também gera registros iniciais de ponto para novos admitidos (se tabela existir)
GERAR_PONTO_NOVOS = os.getenv("RH_GERAR_PONTO", "false").lower() in ("1", "true", "yes", "sim")

# Ajuste para True apenas se o seu banco armazenar salário em centavos (ex.: 360000)
MULTIPLICAR_SALARIO_100 = os.getenv("RH_SALARIO_X100", "false").lower() in ("1", "true", "yes", "sim")

CONN_STR = (
    f"DRIVER={{{ODBC_DRIVER}}};"
    f"SERVER={SERVER_NAME};"
    f"DATABASE={DATABASE_NAME};"
    f"Trusted_Connection=yes;"
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={urllib.parse.quote_plus(CONN_STR)}")

UNIDADES = {
    "FAB-SF": {"codigo_cc": "100", "bairro": "Distrito Industrial"},
    "CD-SSA": {"codigo_cc": "200", "bairro": "São Cristóvão"},
    "CD-ILH": {"codigo_cc": "200", "bairro": "Centro"},
    "CD-JUA": {"codigo_cc": "200", "bairro": "Centro"},
    "CD-VDC": {"codigo_cc": "200", "bairro": "Centro"},
    "CD-BAR": {"codigo_cc": "200", "bairro": "Centro"},
}

LOGRADOUROS_POR_UNIDADE = {
    "FAB-SF": [
        ("Rua da Matriz", "Centro", "Simões Filho/BA"),
        ("Rua Marechal Deodoro", "CIA I", "Simões Filho/BA"),
        ("Rua Bela Vista", "Ponto Parada", "Simões Filho/BA"),
        ("Rua Tiradentes", "Vida Nova", "Simões Filho/BA"),
        ("Rua das Hortênsias", "Pituba", "Salvador/BA"),
        ("Rua Waldemar Falcão", "Brotas", "Salvador/BA"),
        ("Av. Luís Tarquínio Pontes", "Centro", "Lauro de Freitas/BA"),
        ("Rua do Rosário", "Centro", "Camaçari/BA"),
    ],
    "CD-SSA": [
        ("Rua São Cristóvão", "São Cristóvão", "Salvador/BA"),
        ("Rua Cônego Pereira", "Sete Portas", "Salvador/BA"),
        ("Rua Professor Magalhães Neto", "Itaigara", "Salvador/BA"),
        ("Av. Oceânica", "Ondina", "Salvador/BA"),
    ],
    "CD-ILH": [
        ("Av. Soares Lopes", "Centro", "Ilhéus/BA"),
        ("Rua Coronel Pessoa", "Cidade Nova", "Ilhéus/BA"),
        ("Av. Lomanto Júnior", "Pontal", "Ilhéus/BA"),
    ],
    "CD-JUA": [
        ("Av. Adolfo Viana", "Centro", "Juazeiro/BA"),
        ("Rua Aprígio Duarte", "Santo Antônio", "Juazeiro/BA"),
        ("Rua do Paraíso", "Alagadiço", "Juazeiro/BA"),
    ],
    "CD-VDC": [
        ("Av. Olívia Flores", "Candeias", "Vitória da Conquista/BA"),
        ("Av. Presidente Dutra", "Jardim Guanabara", "Vitória da Conquista/BA"),
        ("Rua Maximiliano Fernandes", "Centro", "Vitória da Conquista/BA"),
    ],
    "CD-BAR": [
        ("Av. Clériston Andrade", "Centro", "Barreiras/BA"),
        ("Rua Alberto Coimbra", "Renato Gonçalves", "Barreiras/BA"),
        ("Av. Antônio Carlos Magalhães", "Sandra Regina", "Barreiras/BA"),
    ],
}

ESTRUTURA_AREAS = {
    "Adm Financeiro": {
        "uid": "FAB-SF",
        "id_area": "AR-01",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.9,
        "cargos": [
            ("Assistente Adm Financeiro", 2650.0, "4110-10", 3.0),
            ("Analista Adm Financeiro JR", 3600.0, "2522-10", 2.0),
            ("Analista Adm Financeiro PL", 4900.0, "2522-10", 1.2),
            ("Analista Adm Financeiro SR", 6400.0, "2522-10", 0.7),
            ("Coordenador Adm Financeiro", 11200.0, "1231-05", 0.2),
            ("Gerente Adm Financeiro", 16500.0, "1231-05", 0.1),
        ],
    },
    "RH": {
        "uid": "FAB-SF",
        "id_area": "AR-02",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.9,
        "cargos": [
            ("Assistente de RH", 2650.0, "4110-10", 3.0),
            ("Analista de RH JR", 3600.0, "2524-05", 2.0),
            ("Analista de RH PL", 4900.0, "2524-05", 1.2),
            ("Analista de RH SR", 6400.0, "2524-05", 0.7),
            ("Coordenador de RH", 11200.0, "1232-10", 0.2),
            ("Gerente de RH", 16500.0, "1232-10", 0.1),
        ],
    },
    "Logistica": {
        "uid": "CD-ILH",
        "id_area": "AR-03",
        "turno_padrao": "Turno 1",
        "permite_turnos_fabrica": True,
        "peso": 1.8,
        "cargos": [
            ("Auxiliar de Logistica", 1780.0, "5142-25", 4.0),
            ("Assistente de Logistica", 2650.0, "4110-10", 3.0),
            ("Analista de Logistica JR", 3600.0, "2522-10", 2.0),
            ("Analista de Logistica PL", 4900.0, "2522-10", 1.0),
            ("Coordenador de Logistica", 11200.0, "1226-05", 0.2),
        ],
    },
    "Compras": {
        "uid": "FAB-SF",
        "id_area": "AR-04",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.8,
        "cargos": [
            ("Assistente de Compras", 2650.0, "4110-10", 3.0),
            ("Analista de Compras JR", 3600.0, "2522-10", 2.0),
            ("Analista de Compras PL", 4900.0, "2522-10", 1.0),
            ("Coordenador de Compras", 11200.0, "1226-10", 0.2),
        ],
    },
    "Juridico": {
        "uid": "FAB-SF",
        "id_area": "AR-06",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.5,
        "cargos": [
            ("Assistente Juridico", 2650.0, "4110-10", 3.0),
            ("Analista Juridico PL", 4900.0, "2410-05", 1.5),
        ],
    },
    "Comercial": {
        "uid": "CD-VDC",
        "id_area": "AR-07",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 1.2,
        "cargos": [
            ("Assistente Comercial", 2650.0, "4110-10", 3.0),
            ("Analista Comercial JR", 3600.0, "2522-10", 2.0),
            ("Analista Comercial PL", 4900.0, "2522-10", 1.2),
            ("Gerente Comercial", 16500.0, "1223-05", 0.15),
        ],
    },
    "Producao": {
        "uid": "FAB-SF",
        "id_area": "AR-08",
        "turno_padrao": "Turno 1",
        "permite_turnos_fabrica": True,
        "peso": 2.1,
        "cargos": [
            ("Assistente de Producao", 2650.0, "4110-10", 3.5),
            ("Analista de Producao JR", 3600.0, "2522-10", 2.5),
            ("Analista de Producao PL", 4900.0, "2522-10", 1.5),
            ("Analista de Producao SR", 6400.0, "2522-10", 0.8),
            ("Coordenador de Producao", 11200.0, "1222-05", 0.2),
        ],
    },
    "TI": {
        "uid": "FAB-SF",
        "id_area": "AR-10",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 1.3,
        "cargos": [
            ("Assistente de TI", 2650.0, "2124-20", 3.0),
            ("Analista de TI JR", 3600.0, "2124-20", 2.5),
            ("Analista de TI PL", 4900.0, "2124-05", 1.5),
            ("Analista de TI SR", 6400.0, "2124-05", 0.9),
            ("Coordenador de TI", 11200.0, "2124-05", 0.25),
            ("Gerente de TI", 16500.0, "1425-15", 0.1),
            ("Diretor de TI", 24500.0, "1425-10", 0.05),
        ],
    },
    "Qualidade": {
        "uid": "FAB-SF",
        "id_area": "AR-11",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 1.3,
        "cargos": [
            ("Assistente de Qualidade", 2650.0, "3911-15", 3.0),
            ("Analista de Qualidade JR", 3600.0, "3911-15", 2.5),
            ("Analista de Qualidade PL", 4900.0, "2522-10", 1.5),
            ("Analista de Qualidade SR", 6400.0, "2522-10", 0.9),
            ("Coordenador de Qualidade", 11200.0, "2522-10", 0.25),
            ("Gerente de Qualidade", 16500.0, "1225-10", 0.1),
            ("Diretor de Qualidade", 24500.0, "1225-05", 0.05),
        ],
    },
    "Fiscal": {
        "uid": "FAB-SF",
        "id_area": "AR-12",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 1.0,
        "cargos": [
            ("Assistente Fiscal", 2650.0, "4131-10", 3.0),
            ("Analista Fiscal JR", 3600.0, "2522-10", 2.5),
            ("Analista Fiscal PL", 4900.0, "2522-10", 1.5),
            ("Analista Fiscal SR", 6400.0, "2522-10", 0.9),
            ("Coordenador Fiscal", 11200.0, "2522-10", 0.25),
            ("Gerente Fiscal", 16500.0, "1421-05", 0.1),
            ("Diretor Fiscal", 24500.0, "1231-05", 0.05),
        ],
    },
    "Contabilidade": {
        "uid": "FAB-SF",
        "id_area": "AR-13",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 1.0,
        "cargos": [
            ("Assistente Contábil", 2650.0, "4131-10", 3.0),
            ("Analista Contábil JR", 3600.0, "2522-10", 2.5),
            ("Analista Contábil PL", 4900.0, "2522-10", 1.5),
            ("Analista Contábil SR", 6400.0, "2522-10", 0.9),
            ("Coordenador Contábil", 11200.0, "2522-10", 0.25),
            ("Gerente de Contabilidade", 16500.0, "1421-05", 0.1),
        ],
    },
    "Saude e Seguranca": {
        "uid": "FAB-SF",
        "id_area": "AR-14",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.9,
        "cargos": [
            ("Tecnico de Seguranca JR", 2950.0, "3516-05", 3.0),
            ("Tecnico de Seguranca PL", 3800.0, "3516-05", 2.5),
            ("Tecnico de Seguranca SR", 4800.0, "3516-05", 1.5),
            ("Enfermeiro do Trabalho", 6200.0, "2235-30", 0.8),
            ("Engenheiro de Seguranca do Trabalho", 9800.0, "2149-15", 0.4),
            ("Coordenador de Saude e Seguranca", 12800.0, "2251-40", 0.2),
        ],
    },
    "Meio Ambiente": {
        "uid": "FAB-SF",
        "id_area": "AR-15",
        "turno_padrao": "ADM",
        "permite_turnos_fabrica": False,
        "peso": 0.8,
        "cargos": [
            ("Tecnico Ambiental", 2800.0, "3112-05", 3.0),
            ("Analista Ambiental JR", 3600.0, "2140-05", 2.5),
            ("Analista Ambiental PL", 4900.0, "2140-05", 1.5),
            ("Engenheiro Ambiental", 8900.0, "2140-05", 0.5),
            ("Coordenador de Meio Ambiente", 11200.0, "2140-05", 0.2),
        ],
    },
}

NOMES = [
    "Lucas", "Mariana", "Rafael", "Camila", "Gabriel", "Beatriz",
    "Pedro", "Juliana", "Jorge", "Gustavo", "Larissa", "Bruno",
    "Fernanda", "Eduardo", "Patricia", "Raquel", "Vinicius", "Carla",
    "Felipe", "Amanda", "Thiago", "Isabela", "Helena", "Rodrigo",
    "Tiane", "Diego", "Carolina", "Isis",
]

SOBRENOMES = [
    "Silva", "Santos", "Souza", "Oliveira", "Lima", "Rocha",
    "Jansen", "Ferreira", "Gomes", "Martins", "Barbosa", "Almeida",
    "Pereira", "Costa", "Melo", "Ribeiro", "Carvalho", "Müller",
    "Dias", "Nunes", "Cardoso", "Teixeira", "Azevedo", "Campos",
    "Freitas", "Moura", "Pinto", "Soledade", "Farias", "Cavalcante",
    "Borges", "Macedo", "Ramos", "Vieira", "Barros", "Andrade",
    "Cunha", "Rezende", "Figueiredo",
]

ESTADOS_CIVIS = ["Casado(a)", "Solteiro(a)", "Divorciado(a)", "União Estável"]


def gerar_cpf_unico(cpfs_existentes: set[str]) -> str:
    """Gera um CPF válido (Módulo 11) garantindo unicidade contra o banco."""
    while True:
        nums = [random.randint(0, 9) for _ in range(9)]
        if len(set(nums)) == 1:
            continue
        # 1º dígito verificador
        s1 = sum(n * p for n, p in zip(nums, range(10, 1, -1)))
        d1 = (s1 * 10 % 11) % 10
        nums.append(d1)
        # 2º dígito verificador
        s2 = sum(n * p for n, p in zip(nums, range(11, 1, -1)))
        d2 = (s2 * 10 % 11) % 10
        nums.append(d2)
        cpf_fmt = (
            f"{''.join(map(str, nums[:3]))}."
            f"{''.join(map(str, nums[3:6]))}."
            f"{''.join(map(str, nums[6:9]))}-"
            f"{''.join(map(str, nums[9:]))}"
        )
        if cpf_fmt not in cpfs_existentes:
            cpfs_existentes.add(cpf_fmt)
            return cpf_fmt


def gerar_endereco(uid: str) -> str:
    opcoes = LOGRADOUROS_POR_UNIDADE.get(uid, LOGRADOUROS_POR_UNIDADE["FAB-SF"])
    rua, bairro, cidade = random.choice(opcoes)
    numero = random.randint(15, 2450)
    return f"{rua}, {numero} - {bairro} - {cidade}"

DDD_POR_UNIDADE = {
    "FAB-SF": "71",
    "CD-SSA": "71",
    "CD-ILH": "73",
    "CD-JUA": "74",
    "CD-VDC": "77",
    "CD-BAR": "77",
}

def montar_centro_custo(id_area: str, uid: str) -> str:
    sufixo_area = id_area[-2:]
    codigo_unidade = UNIDADES[uid]["codigo_cc"]
    return f"CC-{sufixo_area}-{codigo_unidade}"


def proximo_seq_funcionario(conn) -> int:
    ultimo = conn.execute(
        text(
            """
            SELECT MAX(TRY_CAST(SUBSTRING(ID_Funcionario, 6, 10) AS INT))
            FROM dbo.Dim_Funcionarios
            """
        )
    ).scalar()
    return (int(ultimo) + 1) if ultimo is not None else 1


def carregar_cpfs_existentes(conn) -> set[str]:
    rows = conn.execute(
        text("SELECT CPF FROM dbo.Dim_Funcionarios WHERE CPF IS NOT NULL")
    ).fetchall()
    return {str(r[0]) for r in rows}


def gerar_func(seq: int, cpfs_existentes: set[str], area_forcada: str | None = None) -> dict:
    areas = list(ESTRUTURA_AREAS.keys())
    pesos_area = [ESTRUTURA_AREAS[a]["peso"] for a in areas]
    area = area_forcada or random.choices(areas, weights=pesos_area, k=1)[0]
    cfg = ESTRUTURA_AREAS[area]

    pesos_cargo = [c[3] for c in cfg["cargos"]]
    idx_cargo = random.choices(range(len(cfg["cargos"])), weights=pesos_cargo, k=1)[0]
    cargo, sal_base, cbo, _ = cfg["cargos"][idx_cargo]

    uid = cfg["uid"]
    cc = montar_centro_custo(cfg["id_area"], uid)

    if cfg["permite_turnos_fabrica"]:
        turno = random.choice(["Turno 1", "Turno 2"])
    else:
        turno = cfg["turno_padrao"]

    nome = random.choice(NOMES)
    sobrenome = random.choice(SOBRENOMES)
    salario = sal_base * 100 if MULTIPLICAR_SALARIO_100 else sal_base

    return {
        "ID_Funcionario": f"FUNC-{seq:04d}",
        "Nome_Completo": f"{nome} {sobrenome}",
        "Email_Corporativo": f"{nome.lower()}.{sobrenome.lower()}.{seq}@mabelebiscoitos.com.br",
        "Endereco": gerar_endereco(uid),
        "Telefone": f"({DDD_POR_UNIDADE.get(uid, '71')}) 9{random.randint(8000, 9999)}-{random.randint(1000, 9999)}",
        "Estado_Civil": random.choice(ESTADOS_CIVIS),
        "Numero_Dependentes": random.randint(0, 3),
        "CPF": gerar_cpf_unico(cpfs_existentes),
        "RG": f"{random.randint(10, 19)}.{random.randint(100, 999)}.{random.randint(100, 999)}-{random.randint(0, 9)}",
        "Carteira_de_Trabalho": f"{random.randint(1000000, 9999999)}/0001-BA",
        "CBO": cbo,
        "Unidade_ID": uid,
        "ID_Area": cfg["id_area"],
        "Area": area,
        "Centro_de_Custo": cc,
        "Cargo": cargo,
        "Turno": turno,
        "Data_Admissao": date.today(),
        "Data_Desligamento": None,
        "Data_Afastamento": None,
        "Salario": salario,
        "Carga_Horaria_Semanal": 44,
    }


def calcular_movimentos(ativos: int, meta: int = META_ATIVOS) -> tuple[int, int]:
    """Crescimento previsível com convergência suave até META_ATIVOS."""
    gap = meta - ativos
    if gap > 20:
        adm = random.randint(5, 8)
        desl = random.randint(0, 1)
    elif gap > 5:
        adm = random.randint(3, 6)
        desl = random.randint(0, 2)
    elif gap > 0:
        adm = random.randint(2, 4)
        desl = random.randint(0, 1)
    else:
        adm = random.randint(0, 2)
        desl = random.randint(1, 3)
    return adm, desl


def inserir_ponto_inicial(conn, novos_df: pd.DataFrame, data_ref: date) -> int:
    existe_tabela = conn.execute(
        text(
            """
            SELECT CASE WHEN OBJECT_ID('dbo.Fato_Controle_Ponto', 'U') IS NOT NULL THEN 1 ELSE 0 END
            """
        )
    ).scalar()
    if not existe_tabela or novos_df.empty:
        return 0

    colunas_ponto = {
        r[0]
        for r in conn.execute(
            text("SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'Fato_Controle_Ponto'")
        ).fetchall()
    }
    if not {"ID_Funcionario", "Data_Referencia"}.issubset(colunas_ponto):
        return 0

    linhas = []
    for _, row in novos_df.iterrows():
        item = {
            "ID_Funcionario": row["ID_Funcionario"],
            "Data_Referencia": data_ref,
        }
        if "Unidade_ID" in colunas_ponto:
            item["Unidade_ID"] = row["Unidade_ID"]
        if "Status_Presenca" in colunas_ponto:
            item["Status_Presenca"] = "Presente"
        if "Horas_Trabalhadas" in colunas_ponto:
            item["Horas_Trabalhadas"] = 8.0
        linhas.append(item)

    pd.DataFrame(linhas).to_sql(
        name="Fato_Controle_Ponto",
        schema="dbo",
        con=conn,
        if_exists="append",
        index=False,
        chunksize=200,
    )
    return len(linhas)


def run(dry_run: bool = DRY_RUN) -> None:
    hoje = date.today()

    with engine.begin() as conn:
        ativos = int(
            conn.execute(
                text("SELECT COUNT(*) FROM dbo.Dim_Funcionarios WHERE Data_Desligamento IS NULL")
            ).scalar()
        )
        seq = proximo_seq_funcionario(conn)
        cpfs_existentes = carregar_cpfs_existentes(conn)
        adm_qtd, desl_qtd = calcular_movimentos(ativos, META_ATIVOS)

        novos_registros = [gerar_func(seq + i, cpfs_existentes) for i in range(adm_qtd)]
        novos_df = pd.DataFrame(novos_registros) if novos_registros else pd.DataFrame()

        candidatos_desl = []
        if desl_qtd > 0:
            rows = conn.execute(
                text(
                    """
                    SELECT TOP (:qtd) ID_Funcionario
                    FROM dbo.Dim_Funcionarios
                    WHERE Data_Desligamento IS NULL
                      AND ID_Funcionario NOT IN ('FUNC-0001', 'FUNC-0002')
                    ORDER BY NEWID()
                    """
                ),
                {"qtd": desl_qtd},
            ).fetchall()
            candidatos_desl = [r[0] for r in rows]

        if dry_run:
            print(f"[DRY-RUN] Ativos: {ativos} | Meta: {META_ATIVOS} | Próximo ID: FUNC-{seq:04d}")
            print(f"[DRY-RUN] Planejado: +{len(novos_registros)} adm | -{len(candidatos_desl)} desl")
            if not novos_df.empty:
                print(
                    novos_df[
                        ["ID_Funcionario", "Nome_Completo", "CPF", "Unidade_ID", "ID_Area", "Area", "Centro_de_Custo", "Cargo", "Salario"]
                    ].to_string(index=False)
                )
            return

        if not novos_df.empty:
            novos_df.to_sql(
                name="Dim_Funcionarios",
                schema="dbo",
                con=conn,
                if_exists="append",
                index=False,
                chunksize=200,
            )

        for func_id in candidatos_desl:
            conn.execute(
                text(
                    """
                    UPDATE dbo.Dim_Funcionarios
                    SET Data_Desligamento = :dt
                    WHERE ID_Funcionario = :id
                    """
                ),
                {"dt": hoje, "id": func_id},
            )

        pontos_inseridos = inserir_ponto_inicial(conn, novos_df, hoje) if GERAR_PONTO_NOVOS else 0
        print(
            f"RH atualizado: +{len(novos_registros)} adm | -{len(candidatos_desl)} desl "
            f"| ponto: {pontos_inseridos} | meta: {META_ATIVOS}"
        )


if __name__ == "__main__":
    run()