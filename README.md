# Radar de Combustíveis

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-2.0-FFF000?logo=duckdb&logoColor=black)
![pandas](https://img.shields.io/badge/pandas-3.1-150458?logo=pandas&logoColor=white)
![pytest](https://img.shields.io/badge/testes-50%20passando-2EA44F?logo=pytest&logoColor=white)

Pipeline de dados em **arquitetura medalhão** (Bronze → Prata → Ouro) sobre a
pesquisa semanal de preços da **ANP**: mais de **1,1 milhão de preços** coletados
em **10 mil postos** de **419 municípios**, de janeiro/2025 a novembro/2026.

## O problema

Todo motorista de carro flex faz a mesma conta na bomba: *vale mais abastecer com
etanol ou com gasolina?* A regra prática diz que o etanol compensa quando custa
até **70% do preço da gasolina**, porque rende cerca de 70% da energia por litro.

A ANP publica os preços que coleta nos postos, mas em arquivos CSV mensais, sem
padrão de nome e com um registro por posto, produto e dia. Este projeto
transforma esses arquivos em tabelas analíticas que respondem quatro perguntas:

1. Onde e quando o etanol compensa?
2. Em quais estados ele compensa na maior parte dos municípios?
3. Posto sem bandeira (bandeira branca) é mesmo mais barato?
4. Em quais cidades vale mais a pena pesquisar o preço antes de abastecer?

## Resultados

### 1. A vantagem do etanol muda ao longo do ano

![Evolução da razão etanol/gasolina](docs/img/01_evolucao_razao_etanol.png)

Entre fevereiro e abril de 2026, o etanol deixou de compensar até em Goiás e
São Paulo, estados onde ele costuma ser vantajoso. A partir de maio, a razão
despencou e chegou perto de 57% em São Paulo.

### 2. Em novembro/2026, o etanol compensa no Centro-Sul

![Parcela de municípios e semanas em que o etanol compensa, por UF](docs/img/02_etanol_compensa_por_uf.png)

Em DF, GO, MT, SP, PR, MG e MS, o etanol compensou na maior parte das
combinações município × semana. Em 9 estados, não compensou em nenhuma.

A análise é feita **por município e semana**, e não pela média do estado: a
média estadual esconde diferenças internas e, em alguns estados, leva à
conclusão oposta da observada nos municípios.

### 3. Bandeira branca é mais barata, mas pouco

![Diferença de preço entre postos de bandeira branca e com bandeira](docs/img/03_bandeira_branca.png)

Comparando postos **da mesma cidade, na mesma semana**, o posto de bandeira
branca foi mais barato em 79% a 87% das comparações, com diferença média de
R$ 0,13 a R$ 0,22 por litro.

### 4. Em São Paulo, pesquisar vale até R$ 3 por litro

![Diferença entre o posto mais caro e o mais barato por cidade](docs/img/04_dispersao_gasolina.png)

Na capital paulista, a diferença média, na mesma semana, entre o posto mais caro
e o mais barato chega a R$ 3,32 por litro de gasolina. Nove das dez cidades com
maior diferença ficam em São Paulo.

## Arquitetura

```
ANP (CSV mensais)
      │  ingestão idempotente + manifesto de linhagem (SHA-256)
      ▼
┌──────────┐   limpeza, tipagem,     ┌──────────┐   modelo dimensional   ┌──────────┐
│  BRONZE  │ ─ padronização ───────▶ │  PRATA   │ ─ + tabelas-resposta ▶ │   OURO   │
│ CSV bruto│   carga incremental     │ Parquet  │   (SQL no DuckDB)      │ DuckDB   │
└──────────┘                         └──────────┘                        └──────────┘
                                          │
                                 verificação de qualidade
                               (FALHA interrompe o pipeline)
```

| Camada | Formato | Conteúdo |
|---|---|---|
| **Bronze** | CSV original | Cópia fiel dos 23 arquivos da ANP, nunca alterada |
| **Prata** | Parquet particionado por `ano_mes` | Dados limpos, tipados e sem duplicatas (1.100.616 linhas, cerca de 10× menor que a Bronze) |
| **Ouro** | Banco DuckDB | Modelo dimensional e tabelas que respondem às perguntas |

## Decisões técnicas

| Decisão | Motivo |
|---|---|
| **ELT com DuckDB** em vez de um banco servidor | Banco analítico embutido: roda SQL sobre Parquet sem instalar servidor, o que cabe num notebook comum |
| **Parquet particionado** (`ano_mes=AAAA-MM`) | Formato colunar e comprimido; consultas por período leem só as partições necessárias |
| **Ingestão idempotente** com gravação atômica (`.tmp` + renomear) | Rodar de novo não baixa o que já existe, e uma queda no meio não deixa arquivo corrompido |
| **Manifesto de linhagem** (SHA-256, JSONL, UTC) | Registra o que foi baixado, quando e com qual conteúdo |
| **Carga incremental** por hash da Bronze | A Prata só reprocessa o mês cujo arquivo mudou: de 39,8 s para 3,5 s |
| **Verificação de qualidade com severidades** | `FALHA` interrompe o pipeline antes da Ouro; `ALERTA` e `INFO` vão para relatório |
| **Outliers por IQR com fator 3,0** | O fator 1,5 marcava 29 mil preços, a maioria legítima (diferenças reais entre cidades) |
| **Comparações controladas** (mesma cidade e semana) | Evita confundir diferença entre postos com diferença entre regiões ou épocas |
| **Transação na camada Ouro** | Se um SQL falha, nada é gravado pela metade |

## Qualidade de dados

A Prata passa por verificações de **completude, unicidade, validade, consistência
e cobertura**, além da detecção de outliers. Cada verificação tem uma severidade:

| Severidade | Efeito |
|---|---|
| `FALHA` | Interrompe o pipeline (código de saída 1); a Ouro não é atualizada |
| `ALERTA` | Registrado em relatório; o pipeline continua |
| `INFO` | Informativo |

Achados reais: 4 registros duplicados em fevereiro/2026 e cobertura baixa em
agosto/2025 (292 municípios, contra cerca de 400 nos demais meses).

## Modelo da camada Ouro

Esquema estrela com granularidade de **um preço por posto, produto e data de coleta**:

| Tabela | Linhas | Papel |
|---|---:|---|
| `fato_preco` | 1.100.616 | Preço de revenda, com a bandeira do posto na data da coleta |
| `dim_posto` | 10.089 | Postos (SCD tipo 1) |
| `dim_municipio` | 419 | Municípios e UF |
| `dim_data` | 699 | Calendário das datas de coleta |
| `dim_produto` | 3 | Gasolina, gasolina aditivada e etanol |

Sobre o modelo, quatro tabelas-resposta (`resp_*`) alimentam as análises e os gráficos.

## Stack

Python 3.14 · DuckDB · pandas · PyArrow · requests · matplotlib · pytest · Git

## Estrutura

```
radar-combustiveis/
├── docs/img/               gráficos usados neste README
├── sql/
│   ├── analises/           consultas exploratórias
│   └── ouro/               modelo dimensional e tabelas-resposta
├── src/
│   ├── ingestion/          fontes.py, baixar_anp.py
│   ├── exploration/        perfil_bronze.py
│   ├── transformation/     bronze_para_prata.py, prata_para_ouro.py
│   ├── quality/            verificar_prata.py
│   ├── analysis/           executar_sql.py, gerar_graficos.py
│   └── pipeline.py         orquestrador
├── tests/                  50 testes automatizados
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Como executar

Pré-requisitos: Python 3.14 e Git.

```powershell
git clone https://github.com/SithScript/radar-combustiveis.git
cd radar-combustiveis
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

Pipeline completo (ingestão → Prata → qualidade → Ouro):

```powershell
python -m src.pipeline
```

| Opção | Efeito |
|---|---|
| `--listar` | Mostra as etapas disponíveis |
| `--desde ETAPA` | Começa a partir de uma etapa |
| `--ate ETAPA` | Para depois de uma etapa |

Gráficos:

```powershell
python -m src.analysis.gerar_graficos
```

Os dados baixados e gerados ficam em `data/`, que não é versionada.

## Testes

```powershell
pytest
```

50 testes cobrem as fontes, a transformação Bronze → Prata (incluindo a carga
incremental), as verificações de qualidade, a ingestão e o orquestrador.

## Escopo e limitações

- A ANP pesquisa uma **amostra** de postos e municípios, não todos.
- A regra dos 70% é uma referência média; o rendimento real varia com o carro.
- Dezembro/2026 ainda não havia sido publicado na data da última execução.

## Próximos passos

- Agendar a execução mensal com um orquestrador (Airflow).
- Incluir diesel e GNV.
- Mapa por município da vantagem do etanol.

## Fonte

[ANP – Série Histórica de Preços de Combustíveis](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis)

## Autor

**Leofredo Junior**
[LinkedIn](https://www.linkedin.com/in/leofredomrjunior) · [GitHub](https://github.com/SithScript)