"""Testes do orquestrador do pipeline, com etapas falsas no lugar das reais."""

import sys

import pytest

from src import pipeline


def etapa_falsa(nome: str, executadas: list, codigo_saida: int = 0):
    """Cria uma etapa que só registra que foi chamada e termina com o código informado."""

    def executar():
        executadas.append(nome)
        if codigo_saida:
            sys.exit(codigo_saida)

    return executar


@pytest.fixture
def ambiente_isolado(monkeypatch, tmp_path):
    """Impede o teste de gravar logs na pasta real e de ler a linha de comando real."""
    monkeypatch.setattr(pipeline, "RAIZ_PROJETO", tmp_path)
    monkeypatch.setattr(pipeline, "configurar_log", lambda: tmp_path / "teste.log")
    monkeypatch.setattr(sys, "argv", ["pipeline"])


# --- selecionar_etapas --------------------------------------------------------


@pytest.mark.parametrize(
    ("desde", "ate", "esperado"),
    [
        (None, None, ["ingestao", "prata", "qualidade", "ouro"]),
        ("prata", None, ["prata", "qualidade", "ouro"]),
        (None, "prata", ["ingestao", "prata"]),
        ("qualidade", "qualidade", ["qualidade"]),
    ],
)
def test_selecionar_etapas(desde, ate, esperado):
    assert pipeline.selecionar_etapas(desde, ate) == esperado


# --- executar_etapa -----------------------------------------------------------


def test_executar_etapa_com_sucesso(monkeypatch):
    executadas = []
    monkeypatch.setitem(pipeline.ETAPAS, "teste", etapa_falsa("teste", executadas))
    assert pipeline.executar_etapa("teste") is True
    assert executadas == ["teste"]


def test_executar_etapa_com_codigo_de_saida_1(monkeypatch):
    monkeypatch.setitem(
        pipeline.ETAPAS, "teste", etapa_falsa("teste", [], codigo_saida=1)
    )
    assert pipeline.executar_etapa("teste") is False


def test_executar_etapa_com_erro_inesperado(monkeypatch):
    def etapa_com_bug():
        raise KeyError("coluna_que_nao_existe")

    monkeypatch.setitem(pipeline.ETAPAS, "teste", etapa_com_bug)
    assert pipeline.executar_etapa("teste") is False


# --- main ---------------------------------------------------------------------


def test_main_executa_todas_as_etapas_em_ordem(monkeypatch, ambiente_isolado):
    executadas = []
    monkeypatch.setattr(
        pipeline,
        "ETAPAS",
        {
            "a": etapa_falsa("a", executadas),
            "b": etapa_falsa("b", executadas),
            "c": etapa_falsa("c", executadas),
        },
    )

    pipeline.main()

    assert executadas == ["a", "b", "c"]


def test_main_para_na_primeira_falha(monkeypatch, ambiente_isolado):
    executadas = []
    monkeypatch.setattr(
        pipeline,
        "ETAPAS",
        {
            "a": etapa_falsa("a", executadas),
            "b": etapa_falsa("b", executadas, codigo_saida=1),
            "c": etapa_falsa("c", executadas),
        },
    )

    with pytest.raises(SystemExit) as saida:
        pipeline.main()

    assert saida.value.code == 1
    assert executadas == ["a", "b"]
