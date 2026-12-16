"""Transformação: camada Bronze (CSV bruto da ANP) -> camada Prata (Parquet limpo)."""

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_BRONZE = RAIZ_PROJETO / "data" / "bronze" / "anp" / "gasolina_etanol"
PASTA_PRATA = RAIZ_PROJETO / "data" / "silver" / "precos_combustiveis"

ENCODING_BRONZE = "utf-8-sig"  # medido no perfil: 23 de 23 arquivos
UNIDADE_ESPERADA = "R$ / litro"

# Contrato da Bronze -> nome na Prata (snake_case). None = coluna descartada.
COLUNAS = {
    "Regiao - Sigla": "regiao",
    "Estado - Sigla": "uf",
    "Municipio": "municipio",
    "Revenda": "revenda",
    "CNPJ da Revenda": "cnpj",
    "Nome da Rua": "rua",
    "Numero Rua": "numero",
    "Complemento": "complemento",
    "Bairro": "bairro",
    "Cep": "cep",
    "Produto": "produto",
    "Data da Coleta": "data_coleta",
    "Valor de Venda": "preco_venda",
    "Valor de Compra": None,
    "Unidade de Medida": None,
    "Bandeira": "bandeira",
}

# Granularidade: uma linha por posto + produto + dia
CHAVE = ["cnpj", "produto", "data_coleta"]
assert set(CHAVE) <= set(COLUNAS.values()), "CHAVE tem coluna que não existe na Prata"


def ler_bronze(caminho: Path) -> pd.DataFrame:
    """Lê um CSV da Bronze com todas as colunas como texto e confere o contrato."""
    df = pd.read_csv(
        caminho,
        sep=";",
        encoding=ENCODING_BRONZE,
        dtype=str,
        keep_default_na=False,
        na_values=[""],
    )
    if list(df.columns) != list(COLUNAS):
        raise ValueError(
            f"{caminho.name}: cabeçalho fora do contrato: {list(df.columns)}"
        )
    return df


def validar_bronze(df: pd.DataFrame, nome: str) -> None:
    """Confere as suposições antes de descartar colunas."""
    unidades = set(df["Unidade de Medida"].dropna().unique())
    if unidades != {UNIDADE_ESPERADA}:
        raise ValueError(f"{nome}: unidade de medida inesperada: {unidades}")
    if df["Valor de Compra"].notna().any():
        raise ValueError(f"{nome}: 'Valor de Compra' tem dados e seria descartada")


def limpar_texto(serie: pd.Series) -> pd.Series:
    """Remove espaços nas pontas e troca espaços repetidos por um só."""
    return serie.str.strip().str.replace(r"\s+", " ", regex=True)


def transformar(df: pd.DataFrame) -> pd.DataFrame:
    """Renomeia, descarta, limpa e tipa as colunas."""
    descartar = [original for original, novo in COLUNAS.items() if novo is None]
    renomear = {
        original: novo for original, novo in COLUNAS.items() if novo is not None
    }
    df = df.drop(columns=descartar).rename(columns=renomear)

    for coluna in df.columns:
        df[coluna] = limpar_texto(df[coluna])

    df["data_coleta"] = pd.to_datetime(df["data_coleta"], format="%d/%m/%Y")
    df["preco_venda"] = pd.to_numeric(
        df["preco_venda"].str.replace(",", ".", regex=False)
    )
    return df


def validar_prata(df: pd.DataFrame, nome: str, ano_mes: str) -> None:
    """Confere as regras que todo dado da Prata precisa cumprir."""
    if df["preco_venda"].isna().any() or (df["preco_venda"] <= 0).any():
        raise ValueError(f"{nome}: há preço vazio, zero ou negativo")

    fora_do_mes = df["data_coleta"].dt.strftime("%Y-%m") != ano_mes
    if fora_do_mes.any():
        raise ValueError(f"{nome}: {fora_do_mes.sum()} datas fora do mês {ano_mes}")

    duplicadas = df.duplicated(subset=CHAVE).sum()
    if duplicadas:
        raise ValueError(
            f"{nome}: {duplicadas} linhas com a mesma chave e valores diferentes"
        )


def gravar_parquet(df: pd.DataFrame, ano_mes: str) -> Path:
    """Grava a partição do mês com escrita atômica e devolve o caminho."""
    pasta = PASTA_PRATA / f"ano_mes={ano_mes}"
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / "dados.parquet"
    temporario = destino.with_suffix(".tmp")
    df.to_parquet(temporario, index=False)
    temporario.replace(destino)
    return destino


def main() -> None:
    processado_em = datetime.now(timezone.utc)
    arquivos = sorted(PASTA_BRONZE.glob("*.csv"))
    total_bronze = total_removidas = total_prata = 0

    print(f"{'mês':<8} {'bronze':>8} {'duplic.':>8} {'prata':>8} {'MB':>6}")
    for caminho in arquivos:
        ano_mes = caminho.stem

        bruto = ler_bronze(caminho)
        validar_bronze(bruto, caminho.name)

        df = transformar(bruto)
        limpo = df.drop_duplicates()
        removidas = len(df) - len(limpo)

        validar_prata(limpo, caminho.name, ano_mes)
        limpo = limpo.assign(_arquivo_origem=caminho.name, _processado_em=processado_em)

        destino = gravar_parquet(limpo, ano_mes)
        mb = destino.stat().st_size / 1024**2
        print(f"{ano_mes:<8} {len(bruto):>8} {removidas:>8} {len(limpo):>8} {mb:>6.1f}")

        total_bronze += len(bruto)
        total_removidas += removidas
        total_prata += len(limpo)

    print(f"{'TOTAL':<8} {total_bronze:>8} {total_removidas:>8} {total_prata:>8}")


if __name__ == "__main__":
    main()
