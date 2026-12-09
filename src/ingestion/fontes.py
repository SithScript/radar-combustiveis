"""Catálogo das fontes de dados da ANP usadas pelo projeto.

Os nomes dos arquivos publicados pela ANP não seguem um padrão único,
por isso cada URL irregular é registrada explicitamente.
"""

BASE_URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/"
    "dados-abertos/arquivos/shpc/dsan"
)

# 2025: os nomes seguem um padrão regular, então as URLs são geradas.
FONTES_2025 = {
    f"2025-{mes:02d}": f"{BASE_URL}/2025/precos-gasolina-etanol-{mes:02d}.csv"
    for mes in range(1, 13)
}

# 2026: nomes irregulares, copiados exatamente como estão na página da ANP.
FONTES_2026 = {
    "2026-01": f"{BASE_URL}/2026/01-dados-abertos-precos-gasolina-etanol.csv",
    "2026-02": f"{BASE_URL}/2026/02-cados-abertos-preco-gasolina-etanol.csv",
    "2026-03": f"{BASE_URL}/2026/03-dados-abertos-precos-gasolina-etanol.csv",
    "2026-04": f"{BASE_URL}/2026/04-dados-abertos-precos-gasolina-etanol",
    "2026-05": f"{BASE_URL}/2026/05-dados-abertos-precos-gasolina-etanol.csv",
    "2026-06": f"{BASE_URL}/2026/06-dados-abertos-precos-2026-06-gasolina-etanol.csv",
    "2026-07": f"{BASE_URL}/2026/07-dados-abertos-precos-gasolina-etanol.csv",
    "2026-08": f"{BASE_URL}/2026/08-dados-abertos-precos-2026-08-gasolina-etanol.csv",
    "2026-09": f"{BASE_URL}/2026/09-dados-abertos-precos-2026-09-gasolina-etanol.csv",
    "2026-10": f"{BASE_URL}/2026/10-gasolina-etanol.csv",
    "2026-11": f"{BASE_URL}/2026/11-gasolina-etanol.csv",
}

# Catálogo final: período (AAAA-MM) -> URL
FONTES_GASOLINA_ETANOL = {**FONTES_2025, **FONTES_2026}