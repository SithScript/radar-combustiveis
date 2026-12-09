# ⛽ Radar de Combustíveis

Pipeline de dados que transforma a série histórica de preços de combustíveis
da ANP em respostas práticas para o consumidor e para a análise de concorrência.

## 🎯 Problema

A ANP publica semanalmente preços coletados em milhares de postos do Brasil,
mas os dados brutos são difíceis de usar: arquivos semestrais, encoding
latin-1, vírgula decimal e nomes inconsistentes. Este projeto responde:

1. Vale a pena abastecer com etanol em cada município? (razão etanol/gasolina < 70%)
2. Quais postos cobram sistematicamente acima da média local?
3. Postos de bandeira branca são mais baratos que os bandeirados?
4. Em quais cidades a dispersão de preços entre postos é maior?

## 🏗️ Arquitetura

Arquitetura Medalhão (Bronze → Prata → Ouro):

```
ANP (CSV) ──► Bronze ──► Prata ──► Ouro ──► Análises
              (cru)     (limpo)   (agregado)
```

| Camada | Conteúdo | Formato |
|--------|----------|---------|
| Bronze | Arquivos originais da ANP, sem alteração | CSV |
| Prata  | Dados tipados, padronizados e deduplicados | Parquet |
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
│   │   ├── fontes.py         # catálogo de URLs da ANP
│   │   └── baixar_anp.py     # fonte → bronze
│   └── transformation/       # bronze → prata → ouro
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
```

## 🗺️ Roadmap

- [x] Estrutura do projeto e ambiente
- [x] Ingestão da camada Bronze
- [ ] Exploração e perfil dos dados
- [ ] Camada Prata (limpeza e tipagem)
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