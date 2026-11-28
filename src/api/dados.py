"""Localização determinística de variantes missense na base MODY."""
from __future__ import annotations

import csv
import os
import re
from functools import lru_cache
from typing import Optional

from src.dados.escopo import mudanca_missense, variante_id_valido

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ARQ_PARQUET = os.path.join(RAIZ, "data", "features.parquet")
ARQ_TSV = os.path.join(RAIZ, "data", "features_mody.tsv")
# Cópia do Parquet em JSON compactado (src/dados/exportar_json.py): lida sem pyarrow (Vercel).
ARQ_JSON = os.path.join(RAIZ, "data", "features.json.gz")

GENES_MODY = {"GCK", "HNF1A", "HNF4A", "HNF1B", "INS", "ABCC8", "KCNJ11"}


class VarianteAmbiguaError(ValueError):
    def __init__(self, gene: str, mudanca: str, ids: list[str]):
        super().__init__(
            f"Variante {gene} {mudanca} tem {len(ids)} registros nucleotídicos; "
            f"informe variante_id: {', '.join(ids)}."
        )
        self.ids = ids


_TRES_LETRAS = re.compile(r"([A-Za-z]{3})(\d+)([A-Za-z]{3})")


def normalizar_mudanca(mudanca: str) -> str:
    """Aceita 'p.Arg43His', 'Arg43His' ou 'p.arg43his' e devolve a forma indexada."""
    m = "".join((mudanca or "").split())
    if m[:2].lower() == "p.":
        m = m[2:]
    if not m:
        return ""
    tres = _TRES_LETRAS.fullmatch(m)
    if tres:
        ref, pos, alt = tres.groups()
        return f"p.{ref.capitalize()}{pos}{alt.capitalize()}"
    return "p." + m


def _adicionar(indice: dict, linha: dict) -> None:
    gene = str(linha.get("gene") or "").strip().upper()
    mudanca = normalizar_mudanca(str(linha.get("mudanca_proteina") or ""))
    variante_id = str(linha.get("variante_id") or "").strip()
    if gene and mudanca_missense(mudanca) and variante_id_valido(variante_id):
        indice.setdefault((gene, mudanca), []).append(linha)


def _carregar_parquet() -> dict[tuple[str, str], list[dict]]:
    import pyarrow.parquet

    indice: dict[tuple[str, str], list[dict]] = {}
    for linha in pyarrow.parquet.read_table(ARQ_PARQUET).to_pylist():
        _adicionar(indice, linha)
    return indice


def _carregar_json() -> dict[tuple[str, str], list[dict]]:
    import gzip
    import json

    indice: dict[tuple[str, str], list[dict]] = {}
    with gzip.open(ARQ_JSON, "rt", encoding="utf-8") as fh:
        for linha in json.load(fh):
            _adicionar(indice, linha)
    return indice


def _carregar_tsv() -> dict[tuple[str, str], list[dict]]:
    indice: dict[tuple[str, str], list[dict]] = {}
    with open(ARQ_TSV, newline="", encoding="utf-8") as fh:
        for linha in csv.DictReader(fh, delimiter="\t"):
            _adicionar(indice, {
                k: (v.strip() if isinstance(v, str) else v) for k, v in linha.items()
            })
    return indice


@lru_cache(maxsize=1)
def tabela() -> dict[tuple[str, str], list[dict]]:
    if os.path.isfile(ARQ_PARQUET):
        try:
            return _carregar_parquet()
        except ImportError:
            pass  # sem pyarrow (ex.: Vercel): usa a cópia em JSON
        except Exception as exc:
            print(f"[dados] falha ao ler {ARQ_PARQUET}: {exc!r}; tentando JSON")
    if os.path.isfile(ARQ_JSON):
        try:
            return _carregar_json()
        except Exception as exc:
            print(f"[dados] falha ao ler {ARQ_JSON}: {exc!r}; usando TSV")
    return _carregar_tsv()


def localizar(gene: str, mudanca: str, variante_id: str | None = None) -> Optional[dict]:
    """Resolve a variante sem escolher duplicatas nucleotídicas ao acaso."""
    chave = ((gene or "").strip().upper(), normalizar_mudanca(mudanca))
    candidatas = tabela().get(chave, [])
    if variante_id:
        variante_id = variante_id.strip()
        return next((linha for linha in candidatas if linha.get("variante_id") == variante_id), None)
    if len(candidatas) > 1:
        raise VarianteAmbiguaError(chave[0], chave[1], [linha["variante_id"] for linha in candidatas])
    return candidatas[0] if candidatas else None


def para_float(valor) -> Optional[float]:
    try:
        texto = str(valor).strip()
        return float(texto) if texto else None
    except (TypeError, ValueError):
        return None
