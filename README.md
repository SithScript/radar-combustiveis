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

## 🛠️ Stack

- Python 3.14
- pandas 3.x e PyArrow
- DuckDB 2.x
- Git / GitHub

## 📁 Estrutura

```
radar-combustiveis/
├── sql/
│   └── analises/                  # consultas analíticas em SQL
├── src/
│   ├── ingestion/
│   │   ├── fontes.py              # catálogo de URLs da ANP
│   │   └── baixar_anp.py          # fonte → bronze
│   ├── exploration/
│   │   └── perfil_bronze.py       # perfil e validação da bronze
│   ├── transformation/
│   │   └── bronze_para_prata.py   # bronze → prata (parquet)
│   ├── quality/
│   │   └── verificar_prata.py     # portão de qualidade da prata
│   └── analysis/
│       └── executar_sql.py        # executa um .sql com DuckDB
├── requirements.txt
└── README.md
```

## ▶️ Como executar

```powershell
git clone https://github.com/SithScript/radar-combustiveis.git
cd radar-combustiveis
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.ingestion.baixar_anp
python -m src.exploration.perfil_bronze
python -m src.transformation.bronze_para_prata
python -m src.quality.verificar_prata
python -m src.analysis.executar_sql sql/analises/03_razao_etanol_gasolina_uf.sql
```

## 🗺️ Roadmap

- [x] Estrutura do projeto e ambiente
- [x] Ingestão da camada Bronze
- [x] Exploração e perfil dos dados
- [x] Camada Prata (limpeza e tipagem)
- [x] Validações de qualidade de dados
- [x] Consultas analíticas com DuckDB
- [ ] Camada Ouro (modelagem dimensional)
- [ ] Orquestração do pipeline (logging e CLI)
- [ ] Testes automatizados
- [ ] Carga incremental
- [ ] Relatório de análises

## 📊 Primeiros resultados (novembro/2026)

- **Etanol compensa em 10 UFs** (razão etanol/gasolina abaixo de 70%):
  MT, MS, SP, GO, PR, DF, AC, MG, BA e AM. Os estados com maior vantagem
  são grandes produtores de cana-de-açúcar. No Amapá, a razão chega a 87,5%.
- **Postos acima da média da própria cidade:** em São Paulo, a gasolina chega
  a custar R$ 2,50 acima da média municipal de R$ 6,27.
- Médias estaduais e municipais escondem variações locais: as análises
  completas, por município e por semana, estão na camada Ouro.

## 📚 Fonte dos dados

Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP) –
Série Histórica de Preços de Combustíveis (dados abertos).

## 👤 Autor

**Leofredo Junior**

- [LinkedIn](https://www.linkedin.com/in/leofredomrjunior/)
- [GitHub](https://github.com/SithScript)