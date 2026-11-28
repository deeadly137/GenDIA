"""Adaptador do modelo: usa ``src/modelo/prever.py`` (contrato da Alane) quando
disponível; caso contrário, o fallback interno heurístico.

Contrato consumido (sem tocar em ``src/modelo``):
    prever(linha_features: dict) -> {
        "prob"/"com_abraom": float,   # escore 0–1 (0,5 = neutro). NÃO é
                                      # probabilidade calibrada.
        "classe": str,                # provavelmente_patogenica|vus_mantida|provavelmente_benigna
        "fatores": [{"nome": str, "efeito": str|float}],
        "sem_abraom": float, "com_abraom": float,
        "criterios": [{"codigo": str, "forca": int, "motivo": str}],
        "pontos": int, "prioridade_reanalise": int, "mudou_com_abraom": bool,
    }
Campos do contrato antigo (só prob/classe/fatores) continuam aceitos: o
adaptador preenche padrões conservadores para o que faltar.

Saída unificada (mesma forma para motor e fallback):
    {classe, criterios, pontos, escore, escala, sem_abraom, com_abraom,
     classe_sem_abraom, prioridade_reanalise, mudou_com_abraom, fatores,
     fonte_modelo}

A migração para o modelo real é automática: cada requisição resolve
``_importar_prever()`` de novo, sem reiniciar a aplicação.
"""
from __future__ import annotations

import importlib

CLASSES_VALIDAS = {"provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"}
FONTE_FALLBACK = "fallback_interno"
FONTE_REAL = "src.modelo.prever"

ESCALA_MOTOR = (
    "pontos ACMG normalizados (0,5 = neutro); não é probabilidade calibrada"
)


def _importar_prever():
    try:
        modulo = importlib.import_module("src.modelo.prever")
        return modulo.prever
    except Exception:
        return None


def _prioridade_padrao(classe: str, escore: float) -> int:
    """Prioridade conservadora quando o contrato antigo não a traz."""
    if classe == "provavelmente_benigna":
        return 0
    return int(max(0, min(100, round(escore * 100))))


def _com_fallback(linha: dict) -> dict:
    from .modelo_fallback import prever_fallback

    resultado = prever_fallback(linha)
    resultado["fonte_modelo"] = FONTE_FALLBACK
    return resultado


def _com_prever(prever, linha: dict) -> dict:
    resultado = prever(dict(linha))
    com = float(resultado.get("com_abraom", resultado.get("prob", 0.5)))
    if "sem_abraom" in resultado:
        sem = float(resultado["sem_abraom"])
    else:
        linha_sem = {k: v for k, v in linha.items() if k != "af_abraom"}
        sem = float(prever(linha_sem).get("prob", com))

    classe = resultado.get("classe")
    if classe not in CLASSES_VALIDAS:
        classe = "vus_mantida"  # conservador diante de contrato inesperado

    prioridade = resultado.get("prioridade_reanalise")
    if prioridade is None:
        prioridade = _prioridade_padrao(classe, com)

    return {
        "classe": classe,
        "criterios": list(resultado.get("criterios", [])),
        "pontos": resultado.get("pontos"),
        "escore": round(com, 4),
        "escala": str(resultado.get("escala", ESCALA_MOTOR)),
        "sem_abraom": round(sem, 4),
        "com_abraom": round(com, 4),
        "classe_sem_abraom": resultado.get("classe_sem_abraom"),
        "prioridade_reanalise": int(prioridade),
        "mudou_com_abraom": bool(
            resultado.get("mudou_com_abraom", sem != com)
        ),
        "fatores": list(resultado.get("fatores", [])),
        "escore_am": resultado.get("escore_am"),
        "fonte_modelo": FONTE_REAL,
    }


def analisar(linha: dict) -> dict:
    """Forma unificada (ver docstring do módulo) para uma variante."""
    prever = _importar_prever()
    if prever is None:
        return _com_fallback(linha)
    return _com_prever(prever, linha)


def analisar_muitas(linhas: list[dict]) -> tuple[list[dict], str]:
    """Pontua várias linhas resolvendo o modelo uma única vez.

    Devolve (resultados, fonte_modelo); a fonte é explícita mesmo com lista
    vazia. Observação: a rota /api/fila usa o caminho ainda mais direto
    ``src.modelo.motor.avaliar_lote`` quando disponível.
    """
    prever = _importar_prever()
    if prever is None:
        return [_com_fallback(linha) for linha in linhas], FONTE_FALLBACK
    return [_com_prever(prever, linha) for linha in linhas], FONTE_REAL
