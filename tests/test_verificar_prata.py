"""Testes do portão de qualidade da camada Prata."""

import pandas as pd
import pytest

from src.quality.verificar_prata import (
    Resultado,
    detectar_outliers,
    verificar_completude,
    verificar_consistencia,
    verificar_cobertura,
    verificar_unicidade,
    verificar_validade,
)


def linha_prata(**alteracoes) -> dict:
    """Uma linha válida da Prata. Cada teste altera só o que interessa."""
    linha = {
        "regiao": "SE",
        "uf": "SP",
        "municipio": "SAO PAULO",
        "revenda": "POSTO A",
        "cnpj": "00.000.000/0001-00",
        "cep": "01000-000",
        "produto": "GASOLINA",
        "data_coleta": pd.Timestamp("2025-01-06"),
        "preco_venda": 6.29,
        "bandeira": "BRANCA",
        "ano_mes": "2025-01",
    }
    linha.update(alteracoes)
    return linha


def buscar(resultados: list[Resultado], regra: str) -> Resultado:
    """Encontra o resultado de uma regra pelo texto da regra."""
    return next(r for r in resultados if r.regra == regra)


# --- Resultado ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("severidade", "ocorrencias", "status_esperado"),
    [
        ("FALHA", 0, "OK"),
        ("FALHA", 3, "FALHA"),
        ("ALERTA", 1, "ALERTA"),
        ("INFO", 0, "OK"),
    ],
)
def test_status_do_resultado(severidade, ocorrencias, status_esperado):
    resultado = Resultado("Dimensão", "regra", severidade, ocorrencias)
    assert resultado.status == status_esperado


# --- Completude e unicidade ---------------------------------------------------


def test_completude_conta_preco_vazio():
    df = pd.DataFrame(
        [linha_prata(), linha_prata(cnpj="11.111.111/0001-11", preco_venda=None)]
    )
    resultado = buscar(verificar_completude(df), "preco_venda sem vazios")
    assert resultado.ocorrencias == 1
    assert resultado.status == "FALHA"


def test_unicidade_detecta_chave_repetida():
    df = pd.DataFrame([linha_prata(), linha_prata(preco_venda=6.59)])
    resultado = verificar_unicidade(df)[0]
    assert resultado.ocorrencias == 1


# --- Validade -----------------------------------------------------------------


def test_validade_detecta_uf_inexistente():
    df = pd.DataFrame([linha_prata(), linha_prata(cnpj="11.111.111/0001-11", uf="XX")])
    resultado = buscar(verificar_validade(df), "UF é uma das 27 siglas")
    assert resultado.ocorrencias == 1


def test_validade_alerta_cnpj_fora_do_formato():
    df = pd.DataFrame([linha_prata(cnpj="123")])
    resultado = buscar(verificar_validade(df), "CNPJ no formato 00.000.000/0000-00")
    assert resultado.ocorrencias == 1
    assert resultado.status == "ALERTA"


def test_validade_nao_considera_cep_vazio_como_invalido():
    df = pd.DataFrame([linha_prata(cep=None)])
    resultado = buscar(verificar_validade(df), "CEP no formato 00000-000")
    assert resultado.ocorrencias == 0


# --- Consistência -------------------------------------------------------------


def test_consistencia_detecta_aditivada_mais_barata():
    df = pd.DataFrame(
        [
            linha_prata(produto="GASOLINA", preco_venda=6.29),
            linha_prata(produto="GASOLINA ADITIVADA", preco_venda=5.99),
        ]
    )
    resultado = buscar(
        verificar_consistencia(df), "aditivada não é mais barata que a comum"
    )
    assert resultado.ocorrencias == 1


def test_consistencia_detecta_uf_em_duas_regioes():
    df = pd.DataFrame(
        [
            linha_prata(produto="GASOLINA"),
            linha_prata(produto="GASOLINA ADITIVADA", preco_venda=6.49),
            linha_prata(cnpj="11.111.111/0001-11", regiao="S"),
        ]
    )
    resultado = buscar(verificar_consistencia(df), "cada UF pertence a uma só região")
    assert resultado.ocorrencias == 1
    assert resultado.status == "FALHA"


# --- Cobertura ----------------------------------------------------------------


def test_cobertura_aponta_mes_com_poucos_municipios():
    linhas = [
        linha_prata(ano_mes=mes, municipio=f"CIDADE {i}")
        for mes, quantidade in [("2025-01", 5), ("2025-02", 5), ("2025-03", 1)]
        for i in range(quantidade)
    ]
    resultado, meses_baixos = verificar_cobertura(pd.DataFrame(linhas))
    assert resultado.ocorrencias == 1
    assert list(meses_baixos.index) == ["2025-03"]


# --- Outliers -----------------------------------------------------------------


def grupo_de_precos(precos: list[float]) -> pd.DataFrame:
    """Um grupo (mesmo produto, UF e mês) com um posto diferente para cada preço."""
    return pd.DataFrame(
        [
            linha_prata(cnpj=f"00.000.000/{i:04d}-00", preco_venda=preco)
            for i, preco in enumerate(precos)
        ]
    )


def test_outlier_detecta_preco_muito_acima_do_grupo():
    precos = [6.00 + i * 0.01 for i in range(19)] + [15.00]
    resultado, outliers = detectar_outliers(grupo_de_precos(precos))
    assert resultado.ocorrencias == 1
    assert outliers["preco_venda"].tolist() == [15.00]


def test_outlier_ignora_grupo_pequeno():
    precos = [6.00, 6.01, 6.02, 6.03, 15.00]
    resultado, _ = detectar_outliers(grupo_de_precos(precos))
    assert resultado.ocorrencias == 0
