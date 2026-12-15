"""Transformação: camada Prata (Parquet) -> camada Ouro (modelo dimensional no DuckDB)."""

import time
from pathlib import Path

import duckdb

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PARQUETS_PRATA = (
    RAIZ_PROJETO / "data" / "silver" / "precos_combustiveis" / "*" / "*.parquet"
)
PASTA_SQL_OURO = RAIZ_PROJETO / "sql" / "ouro"
BANCO_OURO = RAIZ_PROJETO / "data" / "gold" / "radar.duckdb"


def main() -> None:
    arquivos_sql = sorted(PASTA_SQL_OURO.glob("*.sql"))
    if not arquivos_sql:
        raise FileNotFoundError(f"Nenhum arquivo .sql em {PASTA_SQL_OURO}")

    BANCO_OURO.parent.mkdir(parents=True, exist_ok=True)

    with duckdb.connect(str(BANCO_OURO)) as con:
        con.execute(f"""
            CREATE OR REPLACE TEMP VIEW prata AS
            SELECT * FROM read_parquet('{PARQUETS_PRATA.as_posix()}', hive_partitioning = true)
        """)

        con.execute("BEGIN TRANSACTION")
        try:
            for arquivo in arquivos_sql:
                inicio = time.perf_counter()
                con.execute(arquivo.read_text(encoding="utf-8"))

                tabela = arquivo.stem.split("_", 1)[1]
                linhas = con.sql(f"SELECT COUNT(*) FROM {tabela}").fetchall()[0][0]
                segundos = time.perf_counter() - inicio
                print(f"{tabela:<32} {linhas:>10,} linhas {segundos:6.2f} s")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise

    print(f"\nOuro gravada em {BANCO_OURO.relative_to(RAIZ_PROJETO)}")


if __name__ == "__main__":
    main()
