"""Testes do catálogo de fontes da ANP."""

import re

from src.ingestion.fontes import FONTES_GASOLINA_ETANOL


def test_catalogo_comeca_em_janeiro_de_2025():
    primeiro_periodo = next(iter(FONTES_GASOLINA_ETANOL))
    assert primeiro_periodo == "2025-01"


def test_periodos_no_formato_ano_mes():
    for periodo in FONTES_GASOLINA_ETANOL:
        assert re.fullmatch(r"\d{4}-\d{2}", periodo), (
            f"período fora do formato: {periodo}"
        )


def test_periodos_em_ordem_e_sem_lacunas():
    periodos = list(FONTES_GASOLINA_ETANOL)
    assert periodos == sorted(periodos)

    meses = [int(p[:4]) * 12 + int(p[5:]) for p in periodos]
    for anterior, atual in zip(meses, meses[1:]):
        assert atual - anterior == 1, "há um mês faltando no catálogo"


def test_urls_sao_da_anp_e_nao_se_repetem():
    urls = list(FONTES_GASOLINA_ETANOL.values())
    assert len(set(urls)) == len(urls), "há URLs repetidas"
    for url in urls:
        assert url.startswith("https://www.gov.br/anp/"), url
