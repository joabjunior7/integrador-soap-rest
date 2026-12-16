class ErroNegocioException(Exception):
    """Erro de dados ou regra comercial: nao deve tentar de novo no mesmo ciclo."""


class ErroSistemaException(Exception):
    """Erro tecnico (rede, timeout ou 5xx): passivel de retry."""


def validar_e_transformar(item: dict) -> dict:
    codigo_iso = (item.get("codigo_iso") or "").strip().upper()
    nome = (item.get("nome") or "").strip()
    capital = (item.get("capital") or "").strip()
    moeda = (item.get("moeda") or "").strip().upper()

    if len(codigo_iso) != 2 or not codigo_iso.isalpha():
        raise ErroNegocioException(f"Codigo ISO invalido: '{codigo_iso}'")

    if not nome:
        raise ErroNegocioException(f"Nome do pais vazio para codigo {codigo_iso}")

    # Territorios sem moeda oficial definida nao devem seguir para integracao financeira
    if not moeda or len(moeda) != 3:
        raise ErroNegocioException(f"Moeda ausente ou invalida para {codigo_iso}: '{moeda}'")

    return {
        "codigo_iso": codigo_iso,
        "pais": nome,
        "capital": capital or "Nao informada",
        "moeda_iso": moeda,
        "origem": "ERP_SOAP_IMPORT",
    }
