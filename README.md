# ⛽ Radar de Combustíveis

Pipeline de dados que transforma a série histórica de preços de combustíveis
da ANP em respostas práticas para o consumidor e para a análise de concorrência.

## 🎯 Problema

A ANP publica semanalmente A ANP publica semanalmente preços coletados em milhares de postos do Brasil,
mas os dados brutos são difíceis de usar: arquivos mensais com nomes
irregulares, UTF-8 com BOM, separador ponto e vírgula, vírgula decimal e datas em texto. Este projeto responde:

1. Vale a pena abastecer com etanol em cada município? (razão etanol/gasolina < 70%)
2. Quais postos cobram sistematicamente acima da média local?
3. Postos de bandeira branca são mais baratos que os bandeirados?
4. Em quais cidades a dispersão de preços entre postos é maior?

## 📏 Escopo e limitações

- **Período:** janeiro/2025 a novembro/2026, cerca de 1,1 milhão de coletas
  de gasolina comum, gasolina aditivada e etanol.
- **Amostra, não censo:** a pesquisa da ANP é semanal e cobre de 290 a 420
  municípios por mês, não todos os municípios do Brasil.
- **Cobertura variável:** o número de municípios pesquisados muda entre os
  meses (ex.: queda entre agosto e outubro de 2025). Comparações ao longo do
  tempo consideram os mesmos municípios para evitar distorções.

## 🏗️ Arquitetura

Arquitetura Medalhão (Bronze → Prata → Ouro):

```
ANP (CSV) ──► Bronze ──► Prata ──► Ouro ──► Análises
              (cru)     (limpo)   (agregado)
```

| Camada | Conteúdo | Formato |
|--------|----------|---------|
| Bronze | Arquivos originais da ANP, sem alteração | CSV |
| Prata  | Dados tipados, padronizados e deduplicados, particionados por mês | Parquet |
| Ouro   | Tabelas agregadas por pergunta de negócio | Parquet / DuckDB |

## ✅ Qualidade de dados

Entre a Prata e a Ouro existe um portão de qualidade com 20 regras em 6
dimensões: completude, unicidade, validade, consistência, exatidão e cobertura.

| Severidade | Efeito |
|------------|--------|
| FALHA  | Interrompe o pipeline (código de saída 1) |
| ALERTA | Registra para investigação |
| INFO   | Documenta uma característica do dado |

Principais achados:

- Nenhuma regra de FALHA violada em 1,1 milhão de linhas.
- Preços entre R$ 2,77 e R$ 9,99: sem erros grosseiros de digitação.
- Preços atípicos detectados pelo método IQR de Tukey (3,0 × IQR) dentro de
  cada produto, UF e mês. Variações regionais reais (ex.: Barueri/SP) são
  tratadas como análise de negócio na camada Ouro.
- Municípios homônimos em UFs diferentes (ex.: Valença/BA e Valença/RJ):
  município é sempre identificado por UF + nome.

  ## ⚡ Carga incremental

A camada Prata processa só os meses novos ou alterados. Um registro de estado
(`_controle.json`) guarda o hash SHA-256 de cada arquivo da Bronze já
processado. Um mês é reprocessado quando sua partição não existe, quando não
tem registro ou quando o hash do arquivo de origem mudou.

| Execução | Tempo da Prata |
|----------|----------------|
| Carga completa (23 meses) | ~40 s |
| Incremental, sem novidades | ~3,5 s |

- O controle é gravado a cada mês: uma falha no meio é retomada de onde parou.
- `python -m src.transformation.bronze_para_prata --completo` força o
  reprocessamento total (ex.: depois de mudar uma regra de limpeza).
- Para incluir um mês novo, acrescente sua URL em `src/ingestion/fontes.py`
  e rode `python -m src.pipeline`.

  ## ⭐ Modelo da camada Ouro

Esquema estrela no DuckDB (`data/gold/radar.duckdb`), construído por arquivos
SQL numerados dentro de uma única transação.

```
                  dim_data
                     │
     dim_posto ── fato_preco ── dim_produto
                     │
               dim_municipio
```

- **Grão do fato:** um preço de um produto, num posto, num dia.
- **Município** identificado por UF + nome (chave substituta `municipio_id`).
- **dim_posto** guarda o cadastro atual (SCD tipo 1); bandeira e município de
  cada coleta ficam no fato, como eram na data.
- **Tabelas de resposta**, uma por pergunta, comparam sempre dentro do mesmo
  município e semana.

## 🛠️ Stack

- Python 3.14
- pandas 3.x e PyArrow
- DuckDB 2.x
- pytest (testes automatizados)
- Git / GitHub


## 📁 Estrutura

```
radar-combustiveis/
├── sql/
│   ├── ouro/                      # modelo dimensional e tabelas de resposta
│   └── analises/                  # consultas analíticas
├── src/
│   ├── pipeline.py                # orquestrador: executa as etapas em ordem
│   ├── ingestion/
│   │   ├── fontes.py              # catálogo de URLs da ANP
│   │   └── baixar_anp.py          # fonte → bronze
│   ├── exploration/
│   │   └── perfil_bronze.py       # perfil e validação da bronze
│   ├── transformation/
│   │   ├── bronze_para_prata.py   # bronze → prata (parquet)
│   │   └── prata_para_ouro.py     # prata → ouro (duckdb)
│   ├── quality/
│   │   └── verificar_prata.py     # portão de qualidade da prata
│   └── analysis/
│       └── executar_sql.py        # executa um .sql com DuckDB
├── tests/                         # testes automatizados (pytest)
├── pyproject.toml                 # configuração do projeto e do pytest
├── requirements.txt               # dependências para executar
├── requirements-dev.txt           # dependências para desenvolver (inclui pytest)
└── README.md
```

## ▶️ Como executar

```powershell
git clone https://github.com/SithScript/radar-combustiveis.git
cd radar-combustiveis
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.pipeline
```

O pipeline executa as etapas em ordem (ingestão → prata → qualidade → ouro),
para na primeira falha e grava um log em `data/logs/`.

| Opção | Efeito |
|-------|--------|
| `--listar` | Mostra as etapas sem executar |
| `--desde ETAPA` | Começa na etapa informada |
| `--ate ETAPA` | Termina na etapa informada |

Análises e exploração:

```powershell
python -m src.analysis.executar_sql sql/analises/05_resposta_etanol.sql
python -m src.exploration.perfil_bronze
```
## 🧪 Testes

```powershell
pip install -r requirements-dev.txt
pytest
```

50 testes automatizados, executados em poucos segundos, sem acessar a
internet nem os dados reais:

- **Prata:** limpeza de texto, conversão de tipos, leitura de CSV com BOM e
  as travas (data fora do mês, preço inválido, chave duplicada).
- **Qualidade:** cada dimensão do portão detecta o problema plantado.
- **Orquestrador:** executa as etapas em ordem e para na primeira falha,
  usando etapas falsas no lugar das reais.
- **Ingestão:** catálogo de fontes sem lacunas e hash SHA-256 conferido com
  o vetor de teste oficial.

## 🗺️ Roadmap

- [x] Estrutura do projeto e ambiente
- [x] Ingestão da camada Bronze
- [x] Exploração e perfil dos dados
- [x] Camada Prata (limpeza e tipagem)
- [x] Validações de qualidade de dados
- [x] Consultas analíticas com DuckDB
- [x] Camada Ouro (modelagem dimensional)
- [x] Orquestração do pipeline (logging e CLI)
- [x] Testes automatizados
- [x] Carga incremental
- [ ] Relatório de análises

## 📊 Resultados (novembro/2026)

1. **Etanol:** compensa em praticamente todos os municípios pesquisados de DF,
   MT, GO, SP e PR; em nenhum de RJ, AM e do Nordeste (exceto BA, PE e PB, onde
   depende da cidade). A média estadual engana: no AM ela indica 69,9%, mas
   nenhum município ficou abaixo de 70%.
2. **Postos acima da média:** na cidade de São Paulo, postos de uma mesma rede
   cobram cerca de R$ 2,80 acima da mediana da cidade em quase todas as semanas.
3. **Bandeira branca:** é mais barata em 79% a 87% das comparações dentro da
   mesma cidade e semana, de R$ 0,13 (gasolina) a R$ 0,23 (aditivada) por litro.
4. **Dispersão:** em Barueri, Guarujá e Taboão da Serra (SP), a diferença entre
   postos chega a R$ 2,00 a R$ 2,90 por litro na mesma semana.

## 📚 Fonte dos dados

Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP) –
Série Histórica de Preços de Combustíveis (dados abertos).

## 👤 Autor

**Leofredo Junior**

- [LinkedIn](https://www.linkedin.com/in/leofredomrjunior/)
- [GitHub](https://github.com/SithScript)