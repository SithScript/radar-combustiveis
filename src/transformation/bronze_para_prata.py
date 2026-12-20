"""Transformação: camada Bronze (CSV bruto da ANP) -> camada Prata (Parquet limpo)."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from src.ingestion.baixar_anp import calcular_sha256

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_BRONZE = RAIZ_PROJETO / "data" / "bronze" / "anp" / "gasolina_etanol"
PASTA_PRATA = RAIZ_PROJETO / "data" / "silver" / "precos_combustiveis"
CONTROLE = PASTA_PRATA / "_controle.json"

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


def carregar_controle() -> dict:
    """Lê o registro dos meses já processados (vazio na primeira execução)."""
    if not CONTROLE.exists():
        return {}
    return json.loads(CONTROLE.read_text(encoding="utf-8"))


def salvar_controle(controle: dict) -> None:
    """Grava o registro dos meses processados com escrita atômica."""
    temporario = CONTROLE.with_suffix(".tmp")
    temporario.write_text(
        json.dumps(controle, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    temporario.replace(CONTROLE)


def precisa_processar(
    ano_mes: str, sha256_bronze: str, controle: dict, particao_existe: bool
) -> bool:
    """Decide se um mês precisa ser (re)processado."""
    if not particao_existe:
        return True
    registro = controle.get(ano_mes)
    return registro is None or registro["sha256_bronze"] != sha256_bronze


def main(completo: bool = False) -> None:
    processado_em = datetime.now(timezone.utc)
    arquivos = sorted(PASTA_BRONZE.glob("*.csv"))
    PASTA_PRATA.mkdir(parents=True, exist_ok=True)
    controle = {} if completo else carregar_controle()
    processados = pulados = 0

    print(f"{'mês':<8} {'situação':<12} {'bronze':>8} {'duplic.':>8} {'prata':>8}")
    for caminho in arquivos:
        ano_mes = caminho.stem
        sha256_bronze = calcular_sha256(caminho)
        particao = PASTA_PRATA / f"ano_mes={ano_mes}" / "dados.parquet"

        if not precisa_processar(ano_mes, sha256_bronze, controle, particao.exists()):
            print(f"{ano_mes:<8} {'sem mudança':<12}")
            pulados += 1
            continue

        bruto = ler_bronze(caminho)
        validar_bronze(bruto, caminho.name)

        df = transformar(bruto)
        limpo = df.drop_duplicates()
        removidas = len(df) - len(limpo)

        validar_prata(limpo, caminho.name, ano_mes)
        limpo = limpo.assign(_arquivo_origem=caminho.name, _processado_em=processado_em)
        gravar_parquet(limpo, ano_mes)

        controle[ano_mes] = {
            "sha256_bronze": sha256_bronze,
            "linhas": len(limpo),
            "processado_em": processado_em.isoformat(timespec="seconds"),
        }
        salvar_controle(controle)

        print(
            f"{ano_mes:<8} {'processado':<12} {len(bruto):>8} {removidas:>8} {len(limpo):>8}"
        )
        processados += 1

    print(f"\n{processados} mês(es) processado(s), {pulados} sem mudança")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gera a camada Prata a partir da Bronze.")
    parser.add_argument("--completo", action="store_true", help="reprocessa todos os meses")
    main(completo=parser.parse_args().completo)
