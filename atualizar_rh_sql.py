import random, urllib.parse
from datetime import date
import pandas as pd
from sqlalchemy import create_engine, text

SERVER_NAME, DATABASE_NAME, META_ATIVOS = "localhost", "SOP_Mabele_Biscoitos", 420
params = urllib.parse.quote_plus(f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={SERVER_NAME};DATABASE={DATABASE_NAME};Trusted_Connection=yes;")
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

CDS = {"CD-SSA": "Salvador - BA", "CD-ILH": "Ilhéus - BA", "CD-JUA": "Juazeiro - BA", "CD-VDC": "Vitória da Conquista - BA", "CD-BAR": "Barreiras - BA"}
UNIDADES = {"FAB-SF": "Simões Filho - BA", **CDS}

def gerar_func(seq: int) -> dict:
    area_tipo = random.choice(["Comercial", "Producao", "ESG", "Corp"])
    if area_tipo == "Comercial":
        uid = random.choice(list(CDS.keys()))
        cargo, sal, cbo, area, id_area, turno = random.choice([
            ("Analista Comercial", 3800.0, "2531-15"), ("Assistente Comercial", 2650.0, "4110-10"),
            ("Executivo de Vendas", 5200.0, "3541-25"), ("Vendedor", 3100.0, "3541-45"),
        ]) + ("Comercial", "AR-07", "ADM")
    elif area_tipo == "Producao":
        uid = "FAB-SF"
        cargo, sal, cbo, area, id_area, turno = random.choice([
            ("Operador de Producao 1", 1980.0, "8414-08"), ("Operador de Producao 2", 2450.0, "8414-12"), ("Operador de Producao 3", 2950.0, "8414-20"),
        ]) + ("Producao", "AR-08", random.choice(["Turno 1", "Turno 2"]))
    elif area_tipo == "ESG":
        uid = random.choice(list(UNIDADES.keys()))
        cargo, sal, cbo, area, id_area, turno = "Tecnico em Seguranca do Trabalho", 4200.0, "3516-05", "ESG", "AR-09", random.choice(["Turno 1", "Turno 2"])
    else:
        id_area, area = random.choice([("AR-01","Adm Financeiro"),("AR-02","RH"),("AR-03","Logistica"),("AR-04","Compras"),("AR-05","Fiscal"),("AR-06","Juridico")])
        uid = random.choice(list(UNIDADES.keys()))
        cargo, sal, cbo = (f"Analista {area} JR", 3600.0, "2522-10") if uid != "FAB-SF" else random.choice([(f"Analista {area} SR", 6400.0, "2522-10"), (f"Analista {area} PL", 4900.0, "2522-10"), (f"Assistente {area}", 2650.0, "4110-10")])
        turno = random.choice(["Turno 1", "Turno 2"]) if area == "Logistica" else "ADM"
    p, u = random.choice(["Lucas","Mariana","Rafael","Camila","Gabriel","Beatriz"]), random.choice(["Silva","Santos","Souza","Oliveira","Lima","Rocha"])
    return {
        "ID_Funcionario": f"FUNC-{seq:04d}", "Nome_Completo": f"{p} Henrique {u}", "Email_Corporativo": f"{p.lower()}.{u.lower()}@mabelebiscoitos.com.br",
        "Endereco": f"Rua {random.randint(1,50)}, {random.randint(20,2400)} - Centro - {UNIDADES[uid]}",
        "Estado_Civil": "Casado(a)", "Numero_Dependentes": random.randint(0,3),
        "CPF": f"{random.randint(100,999)}.{random.randint(100,999)}.{random.randint(100,999)}-{random.randint(10,99)}",
        "RG": f"{random.randint(10,99)}.{random.randint(100,999)}.{random.randint(100,999)}-1", "CBO": cbo,
        "Carteira_de_Trabalho": f"{random.randint(1000000,9999999)}/0001-BA", "Unidade_ID": uid, "ID_Area": id_area, "Area": area,
        "Centro_de_Custo": f"CC-{id_area[-2:]}-{'100' if uid=='FAB-SF' else '200'}", "Cargo": cargo, "Turno": turno,
        "Data_Admissao": date.today(), "Data_Desligamento": None, "Data_Afastamento": None, "Salario": sal, "Carga_Horaria_Semanal": 44, 
    } 
    # dado vai para Lost Time Injury Frequency Rate LTIFR ou Taxa de Frequência de Lesões com Afastamento um indicador de segurança do trabalho que mede quantos acidentes com afastamento ocorrem a cada 1 milhão de horas trabalhadas

def run():
    hoje = date.today()
    with engine.begin() as conn:
        ativos = conn.execute(text("SELECT COUNT(*) FROM dbo.Dim_Funcionarios WHERE Data_Desligamento IS NULL")).scalar()
        adm = random.randint(2, 5) if ativos < META_ATIVOS else random.randint(0, 2)
        dem = random.randint(2, 5) if ativos > META_ATIVOS else random.randint(0, 2)
        last_id = conn.execute(text("SELECT ISNULL(MAX(TRY_CAST(REPLACE(ID_Funcionario,'FUNC-','') AS INT)),0) FROM dbo.Dim_Funcionarios")).scalar()
        novos = [gerar_func(last_id + i + 1) for i in range(adm)]
        if novos:
            pd.DataFrame(novos).to_sql("Dim_Funcionarios", conn, if_exists="append", index=False)
        elegiveis = [r[0] for r in conn.execute(text("""
            SELECT ID_Funcionario FROM dbo.Dim_Funcionarios
            WHERE Data_Desligamento IS NULL AND ID_Funcionario NOT IN ('FUNC-0001','FUNC-0002')
              AND Cargo NOT IN ('Presidente','Gerente Comercial') AND Cargo NOT LIKE 'Diretor%'
        """)).fetchall()]
        desl = random.sample(elegiveis, k=min(dem, len(elegiveis)))
        for fid in desl:
            conn.execute(text("UPDATE dbo.Dim_Funcionarios SET Data_Desligamento=:dt WHERE ID_Funcionario=:id"), {"dt": hoje, "id": fid})
        print(f"RH atualizado: +{len(novos)} adm | -{len(desl)} desl.")

if __name__ == "__main__":
    run()