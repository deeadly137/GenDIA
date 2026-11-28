"""Adapta o motor de evidências ao contrato que a API consome (src/api/adaptador.py).

prever(linha_features) -> {
    "prob": float 0-1,      # pontos ACMG normalizados (0,5 = neutro). NÃO é probabilidade calibrada.
    "classe": "provavelmente_patogenica" | "vus_mantida" | "provavelmente_benigna",
    "fatores": [{"nome": str, "efeito": str}],   # um item por critério, em português simples
    "sem_abraom": float, "com_abraom": float,    # mesma escala de "prob"
    # extras (a API pode expor depois):
    "criterios": [...], "pontos": int, "prioridade_reanalise": int, "mudou_com_abraom": bool,
}
"""
from __future__ import annotations

from src.modelo.motor import avaliar, normalizar

NOMES = {
    "PP3": "AlphaMissense (IA de proteína)",
    "BP4": "AlphaMissense (IA de proteína)",
    "BA1": "Frequência na população",
    "BS1": "Frequência na população",
    "PM2": "Frequência na população",
    "frequencia": "Frequência na população",
    "fora": "Escopo",
}


def _nome(codigo: str) -> str:
    for prefixo, nome in NOMES.items():
        if codigo.startswith(prefixo):
            return f"{nome} — {codigo}"
    return codigo


def _efeito(criterio: dict) -> str:
    forca = criterio["forca"]
    if forca > 0:
        sinal = f"+{forca} ponto{'s' if forca > 1 else ''} (aumenta a suspeita)"
    elif forca < 0:
        sinal = f"{forca} ponto{'s' if forca < -1 else ''} (diminui a suspeita)"
    else:
        sinal = "0 ponto (não muda)"
    return f"{sinal}: {criterio['motivo']}"


def prever(linha_features: dict) -> dict:
    r = avaliar(dict(linha_features))
    com = normalizar(r["pontos"])
    sem = normalizar(r["pontos_sem_abraom"])
    return {
        "prob": com,
        "classe": r["classe_sugerida"],
        "fatores": [{"nome": _nome(c["codigo"]), "efeito": _efeito(c)} for c in r["criterios"]],
        "sem_abraom": sem,
        "com_abraom": com,
        "criterios": r["criterios"],
        "pontos": r["pontos"],
        "prioridade_reanalise": r["prioridade_reanalise"],
        "mudou_com_abraom": r["mudou_com_abraom"],
        "classe_sem_abraom": r["classe_sem_abraom"],
        "escala": "pontos ACMG normalizados (0,5 = neutro); não é probabilidade calibrada",
    }
