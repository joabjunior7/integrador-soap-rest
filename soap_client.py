import time
import logging
import xml.etree.ElementTree as ET
import requests
from config import SOAP_URL, TIMEOUT_SEGUNDOS, MAX_TENTATIVAS
from regras import ErroSistemaException

logger = logging.getLogger(__name__)

# Namespace padrao retornado pelo servico CountryInfoService no envelope SOAP
SOAP_NS = {"m": "http://www.oorsprong.org/websamples.countryinfo"}

ENVELOPE_PAISES = """<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <FullCountryInfoAllCountries xmlns="http://www.oorsprong.org/websamples.countryinfo" />
  </soap:Body>
</soap:Envelope>"""


def buscar_paises_soap() -> list[dict]:
    headers = {"Content-Type": "text/xml; charset=utf-8", "SOAPAction": ""}
    ultimo_erro = None

    for tentativa in range(1, MAX_TENTATIVAS + 1):
        try:
            resp = requests.post(
                SOAP_URL,
                data=ENVELOPE_PAISES,
                headers=headers,
                timeout=TIMEOUT_SEGUNDOS,
            )
            if resp.status_code >= 500:
                raise ErroSistemaException(f"HTTP {resp.status_code} do servico SOAP")
            resp.raise_for_status()
            return _parse_xml_paises(resp.text)
        except (requests.RequestException, ErroSistemaException) as exc:
            ultimo_erro = exc
            logger.warning(
                "Falha na consulta SOAP (tentativa %d/%d): %s",
                tentativa,
                MAX_TENTATIVAS,
                exc,
            )
            if tentativa < MAX_TENTATIVAS:
                time.sleep(2 * tentativa)

    raise ErroSistemaException(f"Servico SOAP indisponivel apos {MAX_TENTATIVAS} tentativas: {ultimo_erro}")


def _parse_xml_paises(xml_str: str) -> list[dict]:
    try:
        root = ET.fromstring(xml_str)
    except ET.ParseError as exc:
        raise ErroSistemaException(f"XML invalido retornado pelo SOAP: {exc}") from exc

    paises = []
    for node in root.findall(".//m:tCountryInfo", SOAP_NS):
        paises.append(
            {
                "codigo_iso": node.findtext("m:sISOCode", default="", namespaces=SOAP_NS),
                "nome": node.findtext("m:sName", default="", namespaces=SOAP_NS),
                "capital": node.findtext("m:sCapitalCity", default="", namespaces=SOAP_NS),
                "moeda": node.findtext("m:sCurrencyISOCode", default="", namespaces=SOAP_NS),
            }
        )
    return paises
