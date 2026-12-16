import time
import logging
import requests
from config import REST_URL, TIMEOUT_SEGUNDOS, MAX_TENTATIVAS
from regras import ErroSistemaException

logger = logging.getLogger(__name__)


def enviar_para_rest(payload: dict) -> tuple[int, dict]:
    """Envia o registro convertido para a API REST com retry em falhas transientes."""
    ultimo_erro = None

    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            resp = requests.post(REST_URL, json=payload, timeout=TIMEOUT_SEGUNDOS)
            if resp.status_code >= 500 or resp.status_code == 429:
                raise ErroSistemaException(f"HTTP {resp.status_code} na API REST")
            resp.raise_for_status()
            return tentativa, resp.json()
        except (requests.RequestException, ErroSistemaException) as exc:
            ultimo_erro = exc
            logger.warning(
                "Erro ao enviar %s para REST (tentativa %d/%d): %s",
                payload.get("codigo_iso"),
                tentativa,
                MAX_TENTATIVAS,
                exc,
            )
            if tentativa < MAX_TENTATIVAS:
                time.sleep(1.5 * tentativa)

    raise ErroSistemaException(str(ultimo_erro))
