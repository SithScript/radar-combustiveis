"""Executa um arquivo .sql sobre a camada Prata usando DuckDB."""

import sys
import time
from pathlib import Path

import duckdb

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PARQUETS_PRATA = RAIZ_PROJETO / "data" / "silver" / "precos_combustiveis" / "*" / "*.parquet"
BANCO_OURO = RAIZ_PROJETO / "data" / "gold" / "radar.duckdb"


def criar_conexao() -> duckdb.DuckDBPyConnection:
    """Abre um banco DuckDB em memória com a view 'prata' apontando para os Parquets."""
    con = duckdb.connect()
    con.execute(f"""
        CREATE VIEW prata AS
        SELECT * FROM read_parquet('{PARQUETS_PRATA.as_posix()}', hive_partitioning = true)
    """)
    if BANCO_OURO.exists():
        con.execute(f"ATTACH '{BANCO_OURO.as_posix()}' AS ouro (READ_ONLY)")
    return con


def main() -> None:
    if len(sys.argv) != 2:
        print("Uso: python -m src.analysis.executar_sql <arquivo.sql>")
        sys.exit(2)

    arquivo = Path(sys.argv[1])
    consulta = arquivo.read_text(encoding="utf-8")

    con = criar_conexao()
    inicio = time.perf_counter()
    resultado = con.sql(consulta).df()
    segundos = time.perf_counter() - inicio

    print(f"-- {arquivo.name}\n")
    print(resultado.to_string(index=False))
    print(f"\n{len(resultado)} linha(s) em {segundos:.2f} s")


if __name__ == "__main__":
    main()