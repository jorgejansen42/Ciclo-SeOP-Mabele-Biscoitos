# Dashboard de S&OP: Acurácia de Previsão de Demanda

> Projeto pessoal de estudo que integra **SQL, Python, APIs e Power BI** para monitorar a qualidade da previsão de demanda em um processo de S&OP, com **WMAPE, Viés (Bias) e Tracking Signal**.

**Stack:** SQL · Python · Power BI (DAX/M) · APIs [Google AI Studio]
**Tipo:** projeto de portfólio, com **dados fictícios**
**Autor:** Jorge Jansen Muller Rodrigues · [LinkedIn](https://www.linkedin.com/in/jorgejansenpcd/)

---

## 1. Contexto e problema

No S&OP, a previsão de demanda orienta decisões de produção, estoque e abastecimento. Sem acompanhar a **qualidade da previsão**, erros sistemáticos passam despercebidos e geram ruptura ou excesso de estoque.

O projeto responde a três perguntas de um comitê de S&OP:

1. **Quão precisa** é a previsão? (WMAPE)
2. **Ela erra sempre para o mesmo lado?** (Viés)
3. **O erro acumulado está saindo de controle?** (Tracking Signal)

## 2. Arquitetura

```
┌─────────────┐   ┌──────────────┐   ┌────────────────────┐   ┌─────────────┐
│  Banco SQL  │──►│              │──►│                    │──►│  Power BI   │
│ (previsto x │   │   Python     │   │ Base tratada       │   │ (dashboard  │
│  realizado) │   │ (extração,   │   │ [CSV/Excel/Parquet]│   │  de S&OP)   │
├─────────────┤   │  cálculo e   │   └────────────────────┘   └─────────────┘
│  API(s)     │──►│  atualização)│
│ [citar]     │   └──────────────┘
└─────────────┘
```

**Decisão de arquitetura:** o Power BI **não se conecta diretamente ao banco SQL**. Um script Python lê o banco, consome a(s) API(s), trata os dados e atualiza a base usada pelo dashboard. A abordagem desacoplada permite:

- controlar quando e como os dados são atualizados;
- centralizar regras de cálculo e tratamento em código versionado;
- reduzir a exposição direta do banco à ferramenta de visualização.

## 3. Fontes de dados

| Fonte | Tipo | Uso no projeto |
|---|---|---|
| Banco SQL [SQL Server ou MySQL] | Banco de dados | Histórico de previsto e realizado |
| [Nome da API] | API [REST] | [o que a API fornece e como entra no dashboard] |

> Todos os dados são **fictícios**. Nenhuma informação de empresas reais é utilizada.

## 4. Indicadores

Convenção do erro: `e = Previsto − Realizado` (positivo indica **superestimativa**).

| Indicador | Fórmula | Como ler |
|---|---|---|
| **WMAPE** | `Σ \|Realizado − Previsto\| / Σ Realizado` | Quanto menor, mais precisa a previsão. Acurácia = `1 − WMAPE` |
| **Viés (Bias)** | `Σ (Previsto − Realizado) / Σ Realizado` | Positivo: previsão acima da demanda. Negativo: abaixo |
| **Tracking Signal** | `Σ e / MAD`, com `MAD = média de \|e\|` | Fora da faixa de controle (referência comum: ±4) indica erro sistemático |

**Por que WMAPE e não MAPE?** O WMAPE pondera o erro pelo volume, evitando que itens de baixo giro e grande variação percentual distorçam a leitura geral.

## 5. O dashboard

- Acompanha **WMAPE, Viés e Tracking Signal** ao longo do tempo.
- Permite análise por **família, SKU e período** [ajustar conforme seu modelo].
- Destaca itens com **Tracking Signal fora da faixa de controle**.

> [inserir prints do dashboard]
> `![Visão geral](docs/dashboard_visao_geral.png)`

## 6. Estrutura do repositório

> [ajustar para a estrutura real]

```
.
├── README.md
├── sql/            # consultas do banco
├── src/            # scripts Python (extração, API e atualização)
├── dashboard/      # arquivo .pbix ou prints
├── docs/           # imagens
└── requirements.txt
```

## 7. Como executar

**Pré-requisitos:** Python 3.10+, banco SQL com as tabelas de previsto e realizado, Power BI Desktop.

```bash
git clone https://github.com/jorgejansen42/dashboard-sop-acuracia-previsao.git
cd dashboard-sop-acuracia-previsao
pip install -r requirements.txt

# Configure as credenciais por variáveis de ambiente (nunca no código):
# DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD, [API_KEY]

python src/<nome_do_script>.py
```

Abra o `.pbix` no Power BI Desktop e atualize os dados.

## 8. Aprendizados

- Separar extração e cálculo (Python) da visualização (Power BI) deixa as regras versionadas e auditáveis.
- Só a acurácia esconde o erro sistemático: **Viés e Tracking Signal revelam se a previsão erra sempre para o mesmo lado**.
- Indicadores só geram valor quando alimentam uma decisão de S&OP: revisar premissas, ajustar o plano de produção ou rever a política de estoque.

## 9. Próximos passos

- [ ] Aplicar **IA** para gerar resumo executivo automático e alertas de Tracking Signal.
- [ ] Agendar a execução do script de forma recorrente.
- [ ] Testar modelos estatísticos de previsão e comparar a acurácia com a previsão base.

## 10. Contato

**Jorge Jansen Muller Rodrigues**
Especialista em Logística e Transformação Digital Industrial
[LinkedIn](https://www.linkedin.com/in/jorgejansenpcd/) · [GitHub](https://github.com/jorgejansen42)
