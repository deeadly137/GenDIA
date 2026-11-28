"""Regras puras de escopo para variantes missense do projeto MODY."""
from __future__ import annotations

import re

REGEX_VARIANTE_ID = re.compile(r"^(\d+|X|Y|M)-\d+-[ACGT]+-[ACGT]+$", re.IGNORECASE)
REGEX_MISSENSE = re.compile(r"^p\.([A-Z][a-z]{2})([1-9]\d*)([A-Z][a-z]{2})$")


def mudanca_missense(mudanca: str) -> bool:
    """Aceita somente substituição de um aminoácido, sem truncamento/start-loss."""
    match = REGEX_MISSENSE.fullmatch((mudanca or "").strip())
    if not match:
        return False
    referencia, posicao, alternativo = match.groups()
    return (
        referencia != "Ter"
        and alternativo != "Ter"
        and not (referencia == "Met" and posicao == "1")
        and referencia != alternativo
    )


def variante_id_valido(variante_id: str) -> bool:
    return bool(REGEX_VARIANTE_ID.fullmatch((variante_id or "").strip()))
