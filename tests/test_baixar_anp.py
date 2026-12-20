"""Testes das funções auxiliares da ingestão."""

import hashlib

from src.ingestion import baixar_anp

# Vetor de teste oficial do SHA-256 (NIST) para o texto "abc"
SHA256_DE_ABC = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_sha256_de_valor_conhecido(tmp_path):
    arquivo = tmp_path / "abc.txt"
    arquivo.write_bytes(b"abc")
    assert baixar_anp.calcular_sha256(arquivo) == SHA256_DE_ABC


def test_sha256_nao_depende_do_tamanho_do_bloco(tmp_path, monkeypatch):
    conteudo = b"dados da ANP " * 1000
    arquivo = tmp_path / "grande.csv"
    arquivo.write_bytes(conteudo)

    monkeypatch.setattr(baixar_anp, "TAMANHO_BLOCO", 7)

    assert baixar_anp.calcular_sha256(arquivo) == hashlib.sha256(conteudo).hexdigest()
