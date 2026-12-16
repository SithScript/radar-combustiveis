"""Orquestrador do pipeline: executa as etapas em ordem, registra em log e para na primeira falha."""

import argparse
import logging
import sys
import time
from datetime import datetime
from pathlib import Path

from src.ingestion import baixar_anp
from src.quality import verificar_prata
from src.transformation import bronze_para_prata, prata_para_ouro

RAIZ_PROJETO = Path(__file__).resolve().parents[1]
PASTA_LOGS = RAIZ_PROJETO / "data" / "logs"

# Etapas na ordem de execução: nome -> função principal do módulo
ETAPAS = {
    "ingestao": baixar_anp.main,
    "prata": bronze_para_prata.main,
    "qualidade": verificar_prata.main,
    "ouro": prata_para_ouro.main,
}

log = logging.getLogger("pipeline")


def configurar_log() -> Path:
    """Envia o log para a tela e para um arquivo novo a cada execução."""
    PASTA_LOGS.mkdir(parents=True, exist_ok=True)
    arquivo = PASTA_LOGS / f"pipeline_{datetime.now():%Y%m%d_%H%M%S}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(arquivo, encoding="utf-8"),
        ],
    )
    return arquivo


def ler_argumentos() -> argparse.Namespace:
    """Define e valida as opções da linha de comando."""
    parser = argparse.ArgumentParser(
        prog="python -m src.pipeline",
        description="Executa o pipeline do Radar de Combustíveis.",
    )
    parser.add_argument("--desde", choices=ETAPAS, help="começa nesta etapa")
    parser.add_argument("--ate", choices=ETAPAS, help="termina nesta etapa")
    parser.add_argument(
        "--listar", action="store_true", help="só mostra as etapas, sem executar"
    )
    args = parser.parse_args()

    nomes = list(ETAPAS)
    if args.desde and args.ate and nomes.index(args.desde) > nomes.index(args.ate):
        parser.error("--desde precisa ser uma etapa anterior ou igual a --ate")
    return args


def selecionar_etapas(desde: str | None, ate: str | None) -> list[str]:
    """Devolve a fatia de etapas entre --desde e --ate."""
    nomes = list(ETAPAS)
    inicio = nomes.index(desde) if desde else 0
    fim = nomes.index(ate) + 1 if ate else len(nomes)
    return nomes[inicio:fim]


def executar_etapa(nome: str) -> bool:
    """Executa uma etapa e devolve True se ela terminou com sucesso."""
    log.info("Iniciando etapa '%s'", nome)
    inicio = time.perf_counter()
    try:
        ETAPAS[nome]()
    except SystemExit as saida:
        if saida.code not in (None, 0):
            log.error("Etapa '%s' terminou com código de saída %s", nome, saida.code)
            return False
    except Exception:
        log.exception("Etapa '%s' falhou com um erro inesperado", nome)
        return False
    log.info("Etapa '%s' concluída em %.1f s", nome, time.perf_counter() - inicio)
    return True


def main() -> None:
    args = ler_argumentos()
    etapas = selecionar_etapas(args.desde, args.ate)

    if args.listar:
        for numero, nome in enumerate(ETAPAS, start=1):
            marcador = "*" if nome in etapas else " "
            print(f"{marcador} {numero}. {nome}")
        return

    arquivo_log = configurar_log()
    log.info("Pipeline iniciado: %s", " -> ".join(etapas))
    inicio = time.perf_counter()

    for nome in etapas:
        if not executar_etapa(nome):
            log.error("Pipeline interrompido na etapa '%s'", nome)
            log.info("Log salvo em %s", arquivo_log.relative_to(RAIZ_PROJETO))
            sys.exit(1)

    log.info("Pipeline concluído em %.1f s", time.perf_counter() - inicio)
    log.info("Log salvo em %s", arquivo_log.relative_to(RAIZ_PROJETO))


if __name__ == "__main__":
    main()
