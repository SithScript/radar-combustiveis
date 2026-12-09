"""Ingestão: baixa os CSVs mensais de gasolina e etanol da ANP para a camada Bronze."""

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from src.ingestion.fontes import FONTES_GASOLINA_ETANOL

# Caminhos: tudo é calculado a partir da raiz do projeto
RAIZ_PROJETO = Path(__file__).resolve().parents[2]
PASTA_BRONZE = RAIZ_PROJETO / "data" / "bronze" / "anp" / "gasolina_etanol"
MANIFESTO = PASTA_BRONZE / "_manifesto.jsonl"

# Configurações de download
CABECALHOS = {"User-Agent": "radar-combustiveis/0.1 (projeto de estudo)"}
TIMEOUT_SEGUNDOS = 60
TAMANHO_BLOCO = 1024 * 1024  # 1 MB
PAUSA_ENTRE_DOWNLOADS = 1  # segundos, para não sobrecarregar o servidor


def calcular_sha256(caminho: Path) -> str:
    """Calcula a impressão digital (hash SHA-256) de um arquivo."""
    sha = hashlib.sha256()
    with caminho.open("rb") as arquivo:
        while bloco := arquivo.read(TAMANHO_BLOCO):
            sha.update(bloco)
    return sha.hexdigest()


def baixar_arquivo(url: str, destino: Path) -> None:
    """Baixa a URL para o destino usando escrita atômica (.tmp -> nome final)."""
    temporario = destino.with_suffix(".tmp")
    with requests.get(
        url, headers=CABECALHOS, timeout=TIMEOUT_SEGUNDOS, stream=True
    ) as resposta:
        resposta.raise_for_status()
        with temporario.open("wb") as arquivo:
            for bloco in resposta.iter_content(chunk_size=TAMANHO_BLOCO):
                arquivo.write(bloco)
    temporario.replace(destino)


def registrar_no_manifesto(periodo: str, url: str, destino: Path) -> None:
    """Acrescenta uma linha no manifesto com a linhagem do arquivo baixado."""
    registro = {
        "periodo": periodo,
        "url": url,
        "arquivo": destino.name,
        "bytes": destino.stat().st_size,
        "sha256": calcular_sha256(destino),
        "baixado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    with MANIFESTO.open("a", encoding="utf-8") as manifesto:
        manifesto.write(json.dumps(registro, ensure_ascii=False) + "\n")


def main() -> None:
    PASTA_BRONZE.mkdir(parents=True, exist_ok=True)
    baixados, pulados, falhas = 0, 0, []

    for periodo, url in FONTES_GASOLINA_ETANOL.items():
        destino = PASTA_BRONZE / f"{periodo}.csv"

        # Idempotência: se o arquivo já existe, não baixa de novo
        if destino.exists():
            print(f"[pula]   {periodo}: já está na Bronze")
            pulados += 1
            continue

        try:
            print(f"[baixa]  {periodo}: {url}")
            baixar_arquivo(url, destino)
            registrar_no_manifesto(periodo, url, destino)
            baixados += 1
            time.sleep(PAUSA_ENTRE_DOWNLOADS)
        except requests.RequestException as erro:
            print(f"[falha]  {periodo}: {erro}")
            destino.with_suffix(".tmp").unlink(missing_ok=True)
            falhas.append(periodo)

    print(f"\nResumo: {baixados} baixados, {pulados} pulados, {len(falhas)} falhas")
    if falhas:
        print("Falharam:", ", ".join(falhas))


if __name__ == "__main__":
    main()