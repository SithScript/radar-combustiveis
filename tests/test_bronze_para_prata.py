"""Testes da transformação Bronze -> Prata."""

import pandas as pd
import pytest

from src.transformation import bronze_para_prata
from src.transformation.bronze_para_prata import (
    COLUNAS,
    carregar_controle,
    ler_bronze,
    limpar_texto,
    precisa_processar,
    salvar_controle,
    transformar,
    validar_bronze,
    validar_prata,
)


def linha_bronze(alteracoes: dict | None = None) -> dict:
    """Uma linha válida da Bronze. Cada teste altera só o que interessa."""
    linha = {
        "Regiao - Sigla": "SE",
        "Estado - Sigla": "SP",
        "Municipio": "SAO PAULO",
        "Revenda": "POSTO TESTE LTDA",
        "CNPJ da Revenda": "00.000.000/0001-00",
        "Nome da Rua": "RUA A",
        "Numero Rua": "10",
        "Complemento": None,
        "Bairro": "CENTRO",
        "Cep": "01000-000",
        "Produto": "ETANOL",
        "Data da Coleta": "02/01/2025",
        "Valor de Venda": "4,29",
        "Valor de Compra": None,
        "Unidade de Medida": "R$ / litro",
        "Bandeira": "BRANCA",
    }
    linha.update(alteracoes or {})
    return linha


def bronze(*linhas: dict) -> pd.DataFrame:
    """Monta um DataFrame no formato da Bronze, com tudo como texto."""
    return pd.DataFrame(list(linhas) or [linha_bronze()], dtype="str")


# --- limpar_texto -------------------------------------------------------------


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("  POSTO  ", "POSTO"),
        ("AUTO   POSTO   X", "AUTO POSTO X"),
        (" 08.775.979/0002-62", "08.775.979/0002-62"),
        ("SEM ESPACO EXTRA", "SEM ESPACO EXTRA"),
    ],
)
def test_limpar_texto(entrada, esperado):
    resultado = limpar_texto(pd.Series([entrada]))
    assert resultado.iloc[0] == esperado


def test_limpar_texto_mantem_vazios():
    resultado = limpar_texto(pd.Series(["A", None], dtype="str"))
    assert pd.isna(resultado.iloc[1])


# --- transformar ----------------------------------------------------------------


def test_transformar_renomeia_descarta_e_tipa():
    df = transformar(bronze())

    colunas_esperadas = [novo for novo in COLUNAS.values() if novo is not None]
    assert list(df.columns) == colunas_esperadas
    assert df.loc[0, "preco_venda"] == pytest.approx(4.29)
    assert df.loc[0, "data_coleta"] == pd.Timestamp("2025-01-02")


def test_transformar_falha_com_data_invalida():
    with pytest.raises(ValueError):
        transformar(bronze(linha_bronze({"Data da Coleta": "31/02/2025"})))


def test_transformar_falha_com_preco_nao_numerico():
    with pytest.raises(ValueError):
        transformar(bronze(linha_bronze({"Valor de Venda": "quatro reais"})))


# --- validar_prata --------------------------------------------------------------


def test_validar_prata_aceita_dado_valido():
    validar_prata(transformar(bronze()), "teste.csv", "2025-01")


def test_validar_prata_rejeita_data_fora_do_mes():
    with pytest.raises(ValueError, match="fora do mês"):
        validar_prata(transformar(bronze()), "teste.csv", "2025-02")


def test_validar_prata_rejeita_preco_zero():
    df = transformar(bronze(linha_bronze({"Valor de Venda": "0"})))
    with pytest.raises(ValueError, match="preço"):
        validar_prata(df, "teste.csv", "2025-01")


def test_validar_prata_rejeita_mesma_chave_com_precos_diferentes():
    df = transformar(bronze(linha_bronze(), linha_bronze({"Valor de Venda": "4,59"})))
    with pytest.raises(ValueError, match="mesma chave"):
        validar_prata(df, "teste.csv", "2025-01")


# --- ler_bronze e validar_bronze ------------------------------------------------


def test_ler_bronze_le_csv_com_bom_e_preserva_texto_na(tmp_path):
    arquivo = tmp_path / "2025-01.csv"
    valores = linha_bronze({"Bairro": "NA"}).values()
    linha = ";".join("" if valor is None else valor for valor in valores)
    arquivo.write_text(";".join(COLUNAS) + "\n" + linha + "\n", encoding="utf-8-sig")

    df = ler_bronze(arquivo)

    assert list(df.columns) == list(COLUNAS)
    assert df.loc[0, "Bairro"] == "NA"
    assert pd.isna(df.loc[0, "Complemento"])


def test_ler_bronze_rejeita_cabecalho_fora_do_contrato(tmp_path):
    arquivo = tmp_path / "2025-01.csv"
    arquivo.write_text("coluna_a;coluna_b\n1;2\n", encoding="utf-8-sig")
    with pytest.raises(ValueError, match="contrato"):
        ler_bronze(arquivo)


def test_validar_bronze_rejeita_outra_unidade_de_medida():
    df = bronze(linha_bronze({"Unidade de Medida": "R$ / m³"}))
    with pytest.raises(ValueError, match="unidade"):
        validar_bronze(df, "teste.csv")

# --- carga incremental --------------------------------------------------------

CONTROLE_EXEMPLO = {"2025-01": {"sha256_bronze": "abc", "linhas": 10, "processado_em": "x"}}


@pytest.mark.parametrize(
    ("ano_mes", "sha256", "particao_existe", "esperado"),
    [
        ("2025-01", "abc", True, False),   # nada mudou: pula
        ("2025-01", "xyz", True, True),    # arquivo da Bronze mudou
        ("2025-01", "abc", False, True),   # partição apagada
        ("2025-02", "abc", True, True),    # mês sem registro no controle
    ],
)
def test_precisa_processar(ano_mes, sha256, particao_existe, esperado):
    assert precisa_processar(ano_mes, sha256, CONTROLE_EXEMPLO, particao_existe) is esperado


def test_controle_vazio_quando_arquivo_nao_existe(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze_para_prata, "CONTROLE", tmp_path / "_controle.json")
    assert carregar_controle() == {}


def test_controle_salvo_e_lido_de_volta(tmp_path, monkeypatch):
    monkeypatch.setattr(bronze_para_prata, "CONTROLE", tmp_path / "_controle.json")

    salvar_controle(CONTROLE_EXEMPLO)

    assert carregar_controle() == CONTROLE_EXEMPLO
    assert not (tmp_path / "_controle.tmp").exists()