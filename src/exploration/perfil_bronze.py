"""Perfil da camada Bronze: mede a estrutura e o conteudo de cada arquivo da ANP"""

from pathlib import Path

import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_BRONZE = RAIZ_PROJETO / "data" / "bronze" / "anp" / "gasolina_etanol"
SAIDA = RAIZ_PROJETO / "data" / "perfil" / "perfil_bronze_gasolina_etanol.csv"

BOM_UTF8 = b"\xef\xbb\xbf"

COLUNAS_ESPERADAS = [
    "Regiao - Sigla",
    "Estado - Sigla",
    "Municipio",
    "Revenda",
    "CNPJ da Revenda",
    "Nome da Rua",
    "Numero Rua",
    "Complemento",
    "Bairro",
    "Cep",
    "Produto",
    "Data da Coleta",
    "Valor de Venda",
    "Valor de Compra",
    "Unidade de Medida",
    "Bandeira",
]

# Chave: O que identifica uma linha de forma única (posto + produto + dia)
CHAVE = ["CNPJ da Revenda", "Produto", "Data da Coleta"]
# Proteção: toda coluna da chave precisa existir no cabeçalho esperado
assert set(CHAVE) <= set(COLUNAS_ESPERADAS), "CHAVE tem coluna fora de COLUNAS_ESPERADAS"


def detectar_encoding(dados: bytes) -> str:
    """Descobre o encoding testando o arquivo inteiro como UTF-8."""

    try:
        dados.decode("utf-8")
    except UnicodeDecodeError:
        return "latin-1"
    return "utf-8-sig" if dados.startswith(BOM_UTF8) else "utf-8"


def formatar_data(valor) -> str | None:
    """Converte uma data para texto AAAA-MM--DD, ou None se ela for inválida."""
    return valor.strftime("%Y-%m-%d") if pd.notna(valor) else None


def perfilar_arquivo(caminho: Path) -> dict:
    """Lê um arquivo da Bronze e devolve um dicionário com suas medidas."""
    dados = caminho.read_bytes()
    encoding = detectar_encoding(dados)
    df = pd.read_csv(caminho, sep=";", decimal=",", encoding=encoding)

    colunas_ok = list(df.columns) == COLUNAS_ESPERADAS
    perfil = {
        "arquivo": caminho.name,
        "mb": round(len(dados) / 1024**2, 1),
        "encoding": encoding,
        "linhas": len(df),
        "colunas_ok": colunas_ok,
    }

    # Se o cabeçalho mudou, registra o que veio e não mede o resto
    if not colunas_ok:
        perfil["colunas_encontradas"] = " | ".join(df.columns)
        return perfil

    datas = pd.to_datetime(df["Data da Coleta"], format="%d/%m/%Y", errors="coerce")

    perfil.update(
        {
            "data_min": formatar_data(datas.min()),
            "data_max": formatar_data(datas.max()),
            "datas_invalidas": int(datas.isna().sum()),
            "dias_com_coleta": datas.nunique(),
            "produtos": ", ".join(sorted(df["Produto"].dropna().unique())),
            "postos": df["CNPJ da Revenda"].nunique(),
            "municipios": df["Municipio"].nunique(),
            "ufs": df["Estado - Sigla"].nunique(),
            "preco_numerico": pd.api.types.is_numeric_dtype(df["Valor de Venda"]),
            "preco_min": df["Valor de Venda"].min(),
            "preco_max": df["Valor de Venda"].max(),
            "precos_vazios": int(df["Valor de Venda"].isna().sum()),
            "compra_toda_vazia": bool(df["Valor de Compra"].isna().all()),
            "unidades": ", ".join(df["Unidade de Medida"].dropna().unique()),
            "duplicatas_exatas": int(df.duplicated().sum()),
            "duplicatas_chave": int(df.duplicated(subset=CHAVE).sum()),
        }
    )
    return perfil


def main() -> None:
    arquivos = sorted(PASTA_BRONZE.glob("*.csv"))
    perfis = []
    for caminho in arquivos:
        print(f"Perfilando {caminho.name}...")
        perfis.append(perfilar_arquivo(caminho))

    relatorio = pd.DataFrame(perfis)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    relatorio.to_csv(SAIDA, index=False, sep=";", decimal=",", encoding="utf-8-sig")

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 250)

    if "colunas_encontradas" in relatorio:
        print("\n=== ATENÇÃO: arquivos com cabeçalho diferente ===")
        print(
            relatorio.loc[
                ~relatorio["colunas_ok"], ["arquivo", "colunas_encontradas"]
            ].to_string(index=False)
        )

        if not relatorio["colunas_ok"].any():
            print(
                "\nNenhum arquivo bateu com COLUNAS_ESPERADAS: confira a lista no código."
            )
            return

    print("\n=== Estrutura ===")

    print(
        relatorio[
            [
                "arquivo",
                "mb",
                "encoding",
                "linhas",
                "colunas_ok",
                "data_min",
                "data_max",
                "datas_invalidas",
            ]
        ].to_string(index=False)
    )

    print("\n=== Conteúdo ===")
    print(
        relatorio[
            [
                "arquivo",
                "postos",
                "municipios",
                "ufs",
                "preco_min",
                "preco_max",
                "duplicatas_exatas",
                "duplicatas_chave",
            ]
        ].to_string(index=False)
    )

    print("\n=== Consistência ===")
    print(
        relatorio[
            ["arquivo", "produtos", "unidades", "preco_numerico", "compra_toda_vazia"]
        ].to_string(index=False)
    )

    print(f"\nRelatório salvo em {SAIDA.relative_to(RAIZ_PROJETO)}")


if __name__ == "__main__":
    main()
