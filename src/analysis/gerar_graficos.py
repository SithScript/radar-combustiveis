"""Gera os gráficos do relatório final a partir da camada Ouro."""

from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")  # gera arquivos de imagem sem abrir janelas
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, PercentFormatter

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
BANCO_OURO = RAIZ_PROJETO / "data" / "gold" / "radar.duckdb"
PASTA_GRAFICOS = RAIZ_PROJETO / "docs" / "img"

FONTE = "Fonte: ANP, Série Histórica de Preços de Combustíveis (jan/2025 a nov/2026)"
COR_PRINCIPAL = "#2563EB"
COR_REFERENCIA = "#DC2626"
CORES_UFS = {
    "GO": "#2563EB",
    "SP": "#16A34A",
    "MG": "#9333EA",
    "BA": "#EA580C",
    "PE": "#0891B2",
}
DESLOCAMENTO_ROTULO = {
    "GO": 5,
    "SP": -5,
    "BA": 6,
    "MG": -6,
    "PE": 0,
}  # em pontos, evita sobreposição


def reais(valor: float) -> str:
    """Formata um número como valor em reais com vírgula decimal: R$ 6,29."""
    return f"R$ {valor:.2f}".replace(".", ",")


def novo_grafico(titulo: str, altura: float = 5):
    """Cria uma figura com o título à esquerda, a fonte no rodapé e sem bordas extras."""
    fig, ax = plt.subplots(figsize=(10, altura))
    ax.set_title(titulo, loc="left", fontsize=14, fontweight="bold", pad=14)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, FONTE, fontsize=8, color="#6B7280")
    return fig, ax


def salvar(fig, nome: str) -> None:
    """Ajusta as margens, grava o PNG e libera a memória da figura."""
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    destino = PASTA_GRAFICOS / nome
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    print(f"Gráfico salvo: {destino.relative_to(RAIZ_PROJETO)}")


def grafico_evolucao_razao(con: duckdb.DuckDBPyConnection) -> None:
    df = con.sql("""
        SELECT semana, uf, AVG(razao) AS razao
        FROM resp_etanol_municipio_semana
        WHERE uf IN ('GO', 'SP', 'MG', 'BA', 'PE')
        GROUP BY semana, uf
        ORDER BY semana
    """).df()

    fig, ax = novo_grafico("Fev–abr/2026: o etanol deixou de compensar até em GO e SP")
    for uf, cor in CORES_UFS.items():
        serie = df[df["uf"] == uf]
        ax.plot(serie["semana"], serie["razao"], color=cor, linewidth=2)
        ax.annotate(
            uf,
            xy=(serie["semana"].iloc[-1], serie["razao"].iloc[-1]),
            xytext=(6, DESLOCAMENTO_ROTULO[uf]),
            textcoords="offset points",
            color=cor,
            fontweight="bold",
            va="center",
        )

    ax.axhline(0.70, color=COR_REFERENCIA, linestyle="--", linewidth=1)
    ax.text(
        df["semana"].min(),
        0.58,
        "Linha tracejada: 70%. Abaixo dela, o etanol compensa.",
        color=COR_REFERENCIA,
        fontsize=9,
    )
    ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))
    ax.set_ylabel("Preço do etanol ÷ preço da gasolina")
    salvar(fig, "01_evolucao_razao_etanol.png")


def grafico_compensa_por_uf(con: duckdb.DuckDBPyConnection) -> None:
    df = con.sql("""
        SELECT uf, AVG(compensa_etanol::INTEGER) AS parcela
        FROM resp_etanol_municipio_semana
        WHERE STRFTIME(semana, '%Y-%m') = '2026-11'
        GROUP BY uf
        ORDER BY parcela, uf DESC
    """).df()

    fig, ax = novo_grafico(
        "Nov/2026: o etanol compensa no Centro-Sul; em 9 UFs, nunca", altura=8
    )
    barras = ax.barh(df["uf"], df["parcela"], color=COR_PRINCIPAL)
    ax.bar_label(
        barras, labels=[f"{p:.0%}" for p in df["parcela"]], padding=3, fontsize=9
    )
    ax.xaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_xlim(0, 1.1)
    ax.set_xlabel(
        "Parcela das combinações município × semana em que o etanol compensou"
    )
    salvar(fig, "02_etanol_compensa_por_uf.png")


def grafico_bandeira_branca(con: duckdb.DuckDBPyConnection) -> None:
    df = con.sql("""
        SELECT
            produto,
            -SUM(diferenca_media * comparacoes) / SUM(comparacoes)       AS economia,
            SUM(pct_branca_mais_barata * comparacoes) / SUM(comparacoes)  AS parcela
        FROM resp_bandeira_branca
        GROUP BY produto
        ORDER BY economia
    """).df()

    fig, ax = novo_grafico(
        "Posto de bandeira branca é mais barato na mesma cidade e semana", altura=3.5
    )
    barras = ax.barh(df["produto"], df["economia"], color=COR_PRINCIPAL)
    rotulos = [
        f"{reais(e)} por litro · mais barato em {p:.0%} das comparações"
        for e, p in zip(df["economia"], df["parcela"])
    ]
    ax.bar_label(barras, labels=rotulos, padding=4, fontsize=9)
    ax.set_xlim(0, df["economia"].max() * 2.4)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    salvar(fig, "03_bandeira_branca.png")


def grafico_dispersao(con: duckdb.DuckDBPyConnection) -> None:
    df = (
        con.sql("""
        SELECT municipio || ' (' || uf || ')' AS cidade, amplitude_media
        FROM resp_dispersao_municipio
        WHERE produto = 'GASOLINA'
        AND semanas >= 20
        ORDER BY amplitude_media DESC
        LIMIT 10
    """)
        .df()
        .iloc[::-1]
    )

    fig, ax = novo_grafico(
        "Onde pesquisar mais compensa: diferença entre postos (gasolina)", altura=5.5
    )
    barras = ax.barh(df["cidade"], df["amplitude_media"], color=COR_PRINCIPAL)
    ax.bar_label(
        barras, labels=[reais(v) for v in df["amplitude_media"]], padding=3, fontsize=9
    )
    ax.set_xlim(0, df["amplitude_media"].max() * 1.15)
    ax.xaxis.set_major_formatter(
        FuncFormatter(lambda valor, _: f"{valor:.1f}".replace(".", ","))
    )
    ax.set_xlabel(
        "Diferença média, na mesma semana, entre o posto mais caro e o mais barato (R$/litro)"
    )
    salvar(fig, "04_dispersao_gasolina.png")


def main() -> None:
    if not BANCO_OURO.exists():
        raise FileNotFoundError(
            "Camada Ouro não encontrada: rode 'python -m src.pipeline' antes."
        )

    PASTA_GRAFICOS.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(BANCO_OURO), read_only=True) as con:
        grafico_evolucao_razao(con)
        grafico_compensa_por_uf(con)
        grafico_bandeira_branca(con)
        grafico_dispersao(con)


if __name__ == "__main__":
    main()
