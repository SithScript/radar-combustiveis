"""Qualidade de dados: verifica a camada Prata e gera relatório de regras e outliers."""

import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_PRATA = RAIZ_PROJETO / "data" / "silver" / "precos_combustiveis"
PASTA_QUALIDADE = RAIZ_PROJETO / "data" / "qualidade"

PRODUTOS = {"GASOLINA", "GASOLINA ADITIVADA", "ETANOL"}
REGIOES = {"N", "NE", "CO", "SE", "S"}
UFS = {
    "AC",
    "AL",
    "AM",
    "AP",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MG",
    "MS",
    "MT",
    "PA",
    "PB",
    "PE",
    "PI",
    "PR",
    "RJ",
    "RN",
    "RO",
    "RR",
    "RS",
    "SC",
    "SE",
    "SP",
    "TO",
}
COLUNAS_OBRIGATORIAS = [
    "regiao",
    "uf",
    "municipio",
    "revenda",
    "cnpj",
    "produto",
    "data_coleta",
    "preco_venda",
    "bandeira",
]
CHAVE = ["cnpj", "produto", "data_coleta"]

REGEX_CNPJ = r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}"
REGEX_CEP = r"\d{5}-\d{3}"

FATOR_IQR = 3.0          # "far out" de Tukey: com 1,5 eram 29.554 alertas, metade a até R$ 0,16 do limite
MINIMO_POR_GRUPO = 20  # grupos pequenos não têm quartis confiáveis
COBERTURA_MINIMA = 0.8  # mês com menos de 80% da cobertura mediana gera alerta


@dataclass
class Resultado:
    """Resultado de uma regra de qualidade."""

    dimensao: str
    regra: str
    severidade: str  # FALHA bloqueia o pipeline; ALERTA e INFO só informam
    ocorrencias: int

    @property
    def status(self) -> str:
        return "OK" if self.ocorrencias == 0 else self.severidade


def verificar_completude(df: pd.DataFrame) -> list[Resultado]:
    return [
        Resultado(
            "Completude", f"{coluna} sem vazios", "FALHA", int(df[coluna].isna().sum())
        )
        for coluna in COLUNAS_OBRIGATORIAS
    ]


def verificar_unicidade(df: pd.DataFrame) -> list[Resultado]:
    duplicadas = int(df.duplicated(subset=CHAVE).sum())
    return [
        Resultado("Unicidade", "chave posto + produto + dia única", "FALHA", duplicadas)
    ]


def verificar_validade(df: pd.DataFrame) -> list[Resultado]:
    cnpj_invalido = ~df["cnpj"].str.fullmatch(REGEX_CNPJ, na=False)
    cep_invalido = df["cep"].notna() & ~df["cep"].str.fullmatch(REGEX_CEP, na=False)
    return [
        Resultado(
            "Validade",
            "produto no domínio conhecido",
            "FALHA",
            int((~df["produto"].isin(PRODUTOS)).sum()),
        ),
        Resultado(
            "Validade",
            "UF é uma das 27 siglas",
            "FALHA",
            int((~df["uf"].isin(UFS)).sum()),
        ),
        Resultado(
            "Validade",
            "região é N, NE, CO, SE ou S",
            "FALHA",
            int((~df["regiao"].isin(REGIOES)).sum()),
        ),
        Resultado(
            "Validade",
            "CNPJ no formato 00.000.000/0000-00",
            "ALERTA",
            int(cnpj_invalido.sum()),
        ),
        Resultado(
            "Validade", "CEP no formato 00000-000", "ALERTA", int(cep_invalido.sum())
        ),
    ]


def verificar_consistencia(df: pd.DataFrame) -> list[Resultado]:
    ufs = df[["uf", "regiao"]].drop_duplicates()
    uf_em_varias_regioes = int((ufs.groupby("uf").size() > 1).sum())

    locais = df[["cnpj", "uf", "municipio"]].drop_duplicates()
    postos_em_varios_locais = int((locais.groupby("cnpj").size() > 1).sum())

    municipios = df[["uf", "municipio"]].drop_duplicates()
    nomes_repetidos = int((municipios.groupby("municipio").size() > 1).sum())

    precos = df.pivot_table(
        index=["cnpj", "data_coleta"], columns="produto", values="preco_venda"
    )
    ambos = precos[["GASOLINA", "GASOLINA ADITIVADA"]].dropna()
    aditivada_mais_barata = int((ambos["GASOLINA ADITIVADA"] < ambos["GASOLINA"]).sum())

    return [
        Resultado(
            "Consistência",
            "cada UF pertence a uma só região",
            "FALHA",
            uf_em_varias_regioes,
        ),
        Resultado(
            "Consistência",
            "cada posto em um só município",
            "ALERTA",
            postos_em_varios_locais,
        ),
        Resultado(
            "Consistência",
            "aditivada não é mais barata que a comum",
            "ALERTA",
            aditivada_mais_barata,
        ),
        Resultado(
            "Consistência", "nome de município único entre UFs", "INFO", nomes_repetidos
        ),
    ]


def verificar_cobertura(df: pd.DataFrame) -> tuple[Resultado, pd.Series]:
    por_mes = (
        df[["ano_mes", "uf", "municipio"]]
        .drop_duplicates()
        .groupby("ano_mes", observed=True)
        .size()
    )
    limite = COBERTURA_MINIMA * por_mes.median()
    baixos = por_mes[por_mes < limite]
    resultado = Resultado(
        "Cobertura",
        f"municípios no mês >= {COBERTURA_MINIMA:.0%} da mediana",
        "ALERTA",
        len(baixos),
    )
    return resultado, baixos


def detectar_outliers(df: pd.DataFrame) -> tuple[Resultado, pd.DataFrame]:
    grupos = df.groupby(["produto", "uf", "ano_mes"], observed=True)["preco_venda"]
    q1 = grupos.transform(lambda precos: precos.quantile(0.25))
    q3 = grupos.transform(lambda precos: precos.quantile(0.75))
    tamanho = grupos.transform("size")

    iqr = q3 - q1
    limite_inf = q1 - FATOR_IQR * iqr
    limite_sup = q3 + FATOR_IQR * iqr

    fora_dos_limites = (df["preco_venda"] < limite_inf) | (
        df["preco_venda"] > limite_sup
    )
    atipico = (tamanho >= MINIMO_POR_GRUPO) & fora_dos_limites

    colunas = [
        "ano_mes",
        "uf",
        "municipio",
        "revenda",
        "cnpj",
        "produto",
        "data_coleta",
        "preco_venda",
    ]
    outliers = df.loc[atipico, colunas].assign(
        limite_inf=limite_inf[atipico].round(2),
        limite_sup=limite_sup[atipico].round(2),
    )
    resultado = Resultado(
        "Exatidão",
        "preço dentro dos limites IQR (produto, UF, mês)",
        "ALERTA",
        len(outliers),
    )
    return resultado, outliers.sort_values(["produto", "preco_venda"])


def main() -> None:
    df = pd.read_parquet(PASTA_PRATA)
    print(f"Prata carregada: {len(df):,} linhas\n")

    resultados = []
    resultados += verificar_completude(df)
    resultados += verificar_unicidade(df)
    resultados += verificar_validade(df)
    resultados += verificar_consistencia(df)
    cobertura, meses_baixos = verificar_cobertura(df)
    exatidao, outliers = detectar_outliers(df)
    resultados += [cobertura, exatidao]

    relatorio = pd.DataFrame([asdict(r) | {"status": r.status} for r in resultados])

    PASTA_QUALIDADE.mkdir(parents=True, exist_ok=True)
    relatorio.to_csv(
        PASTA_QUALIDADE / "relatorio_qualidade.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig",
    )
    outliers.to_csv(
        PASTA_QUALIDADE / "outliers_preco.csv",
        index=False,
        sep=";",
        decimal=",",
        encoding="utf-8-sig",
    )

    pd.set_option("display.width", 250)
    print(relatorio.to_string(index=False))

    if not meses_baixos.empty:
        print("\nMeses com cobertura baixa (municípios pesquisados):")
        print(meses_baixos.to_string())

    print("\nPreços atípicos por produto:")
    print(outliers["produto"].value_counts().to_string())
    print(f"\nArquivos salvos em {PASTA_QUALIDADE.relative_to(RAIZ_PROJETO)}")

    falhas = int(relatorio["status"].eq("FALHA").sum())
    if falhas:
        print(f"\n{falhas} regra(s) com FALHA: a Prata não deve seguir para a Ouro.")
        sys.exit(1)
    print("\nNenhuma FALHA: a Prata está liberada para a Ouro.")


if __name__ == "__main__":
    main()
