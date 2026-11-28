"""Adaptador do modelo: usa ``src/modelo/prever.py`` (contrato da Alane) quando
disponível; caso contrário, o fallback interno heurístico.

Contrato consumido (sem tocar em ``src/modelo``):
    prever(linha_features: dict) -> {
        "prob": float,                 # 0–1, com ABraOM quando houver
        "classe": str,                 # provavelmente_patogenica|vus_mantida|provavelmente_benigna
        "fatores": [{"nome": str, "efeito": str}],
        # opcional: "sem_abraom": float, "com_abraom": float
    }

Para obter o par (sem ABraOM, com ABraOM) chamamos ``prever`` duas vezes:
uma com a linha completa e outra sem a coluna ``af_abraom``. Se a função
já devolver ``sem_abraom``/``com_abraom``, usamos direto.
"""
from __future__ import annotations

import importlib

CLASSES_VALIDAS = {"provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"}
FONTE_FALLBACK = "fallback_interno"
FONTE_REAL = "src.modelo.prever"


def _importar_prever():
    try:
        modulo = importlib.import_module("src.modelo.prever")
        return modulo.prever
    except Exception:
        return None


def analisar(linha: dict) -> dict:
    """Devolve {sem_abraom, com_abraom, prob_patogenica, classe, fatores, fonte_modelo}."""
    prever = _importar_prever()

    if prever is None:
        from .modelo_fallback import prever_fallback

        resultado = prever_fallback(linha)
        resultado["fonte_modelo"] = FONTE_FALLBACK
        return resultado

    from .modelo_fallback import classificar

    linha_sem_abraom = {k: v for k, v in linha.items() if k != "af_abraom"}
    resultado = prever(dict(linha))
    resultado_sem = resultado if "sem_abraom" in resultado else prever(dict(linha_sem_abraom))

    com_abraom = float(resultado.get("com_abraom", resultado.get("prob", 0.0)))
    sem_abraom = float(resultado_sem.get("sem_abraom", resultado_sem.get("prob", com_abraom)))

    classe = resultado.get("classe")
    if classe not in CLASSES_VALIDAS:
        classe = classificar(com_abraom)

    return {
        "sem_abraom": round(sem_abraom, 4),
        "com_abraom": round(com_abraom, 4),
        "prob_patogenica": round(com_abraom, 4),
        "classe": classe,
        "fatores": list(resultado.get("fatores", [])),
        "fonte_modelo": FONTE_REAL,
    }
