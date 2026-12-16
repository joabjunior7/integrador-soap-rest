import argparse
import logging
from datetime import datetime

from config import LOG_PATH, MAX_TENTATIVAS
import banco
from soap_client import buscar_paises_soap
from rest_client import enviar_para_rest
from regras import validar_e_transformar, ErroNegocioException, ErroSistemaException


def configurar_logs():
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )


def executar(limite: int | None = None):
    logger = logging.getLogger("robo_integrador")
    inicio = datetime.now().isoformat(timespec="seconds")

    logger.info("Iniciando execucao do integrador SOAP -> REST")
    banco.iniciar_banco()

    try:
        registros = buscar_paises_soap()
    except ErroSistemaException as exc:
        logger.error("Abortando ciclo por falha critica na origem SOAP: %s", exc)
        return 1

    if limite is not None and limite > 0:
        registros = registros[:limite]

    total_lidos = len(registros)
    sucessos = 0
    erros_negocio = 0
    erros_sistema = 0
    ignorados = 0

    for item in registros:
        codigo = (item.get("codigo_iso") or "").strip().upper() or "SEM_ISO"
        nome = (item.get("nome") or "").strip()
        moeda = (item.get("moeda") or "").strip().upper()

        if banco.ja_processado_com_sucesso(codigo):
            ignorados += 1
            continue

        try:
            payload = validar_e_transformar(item)
            tentativas, _ = enviar_para_rest(payload)
            banco.salvar_registro(codigo, nome, moeda, "SUCESSO", tentativas, "Integrado na API REST")
            sucessos += 1
            logger.info("Registro %s (%s) integrado com sucesso.", codigo, nome)

        except ErroNegocioException as exc:
            erros_negocio += 1
            banco.salvar_registro(codigo, nome, moeda, "ERRO_NEGOCIO", 1, str(exc))
            logger.warning("Excecao de negocio no item %s: %s", codigo, exc)

        except ErroSistemaException as exc:
            erros_sistema += 1
            banco.salvar_registro(codigo, nome, moeda, "ERRO_SISTEMA", MAX_TENTATIVAS, str(exc))
            logger.error("Excecao de sistema no item %s: %s", codigo, exc)

    fim = datetime.now().isoformat(timespec="seconds")
    banco.registrar_execucao(inicio, fim, total_lidos, sucessos, erros_negocio, erros_sistema, ignorados)

    logger.info(
        "Ciclo finalizado | Lidos: %d | Sucesso: %d | Duplicados ignorados: %d | Erro negocio: %d | Erro sistema: %d",
        total_lidos,
        sucessos,
        ignorados,
        erros_negocio,
        erros_sistema,
    )
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Integrador RPA SOAP (XML) para REST (JSON)")
    parser.add_argument("--limite", type=int, default=15, help="Quantidade maxima de registros no ciclo (0 = todos)")
    args = parser.parse_args()

    configurar_logs()
    limite_real = None if args.limite == 0 else args.limite
    raise SystemExit(executar(limite=limite_real))
