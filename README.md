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

## 🛠️ Stack

- Python 3.14
- pandas 3.x e PyArrow
- DuckDB 2.x
- Git / GitHub

## 📁 Estrutura

```
radar-combustiveis/
├── src/
│   ├── ingestion/
│   │   ├── fontes.py           # catálogo de URLs da ANP
│   │   └── baixar_anp.py       # fonte → bronze
│   ├── exploration/
│   │   └── perfil_bronze.py    # perfil e validação da bronze
│   └── transformation/
│       └── bronze_para_prata.py  # bronze → prata (parquet)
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
```

## 🗺️ Roadmap

- [x] Estrutura do projeto e ambiente
- [x] Ingestão da camada Bronze
- [x] Exploração e perfil dos dados
- [x] Camada Prata (limpeza e tipagem)
- [ ] Validações de qualidade de dados
- [ ] Consultas analíticas com DuckDB
- [ ] Camada Ouro (modelagem dimensional)
- [ ] Orquestração do pipeline (logging e CLI)
- [ ] Testes automatizados
- [ ] Carga incremental
- [ ] Relatório de análises

## 📚 Fonte dos dados

Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP) –
Série Histórica de Preços de Combustíveis (dados abertos).

## 👤 Autor

**Leofredo Junior**

- [LinkedIn](https://www.linkedin.com/in/leofredomrjunior/)
- [GitHub](https://github.com/SithScript)