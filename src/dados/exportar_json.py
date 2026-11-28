"""Exporta data/features.parquet para data/features.json.gz.

A cópia em JSON compactado deixa a API ler os dados sem o pyarrow, que sozinho
passa de 170 MB e não cabe no limite das funções Python da Vercel.
Uso: python -m src.dados.exportar_json
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ORIGEM = RAIZ / "data" / "features.parquet"
DESTINO = RAIZ / "data" / "features.json.gz"


def _limpo(valor):
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if hasattr(valor, "isoformat"):
        return valor.isoformat()
    return valor


def exportar() -> int:
    import pyarrow.parquet

    linhas = [{k: _limpo(v) for k, v in linha.items()}
              for linha in pyarrow.parquet.read_table(ORIGEM).to_pylist()]
    corpo = json.dumps(linhas, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.GzipFile(DESTINO, "wb", mtime=0) as fh:  # mtime fixo: arquivo reproduzível
        fh.write(corpo)
    return len(linhas)


if __name__ == "__main__":
    print(f"{exportar()} linhas -> {DESTINO.relative_to(RAIZ)}")
