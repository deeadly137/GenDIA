"""Fallback interno — pontuação heurística em pontos, espelho simplificado do
motor de evidências (``src/modelo/motor.py`` da Alane). Usado enquanto o motor
real não existir; NÃO é modelo treinado e fica identificado como
``fallback_interno`` (cabeçalho ``X-Mody-Modelo`` e corpo ``fonte_modelo``).

Mesma arquitetura do motor (para a API ter uma escala única):
- critérios com força em pontos (Tavtigian 2020): +1 Supporting, +2 Moderate;
- AlphaMissense com bandas do ClinGen (Bergquist 2025), subconjunto do motor;
- frequência gnomAD total (a AF latino-americana fica fora, como no motor:
  com AN pequeno ela piora os erros graves);
- ABraOM entra só no "com ABraOM";
- classe conservadora: benigna só com pontos <= -2 ou BA1; patogênica >= 6
  (aqui o máximo é +3, então o fallback nunca sugere patogênica sozinho);
- ``escore`` = pontos normalizados 0–1 (0,5 = neutro). **Não é probabilidade
  calibrada.**
"""
from __future__ import annotations

from typing import Optional

from .dados import para_float

PONTOS_MAX_NORMALIZACAO = 10
CORTE_BENIGNA = -2
CORTE_PATOGENICA = 6

# Bandas AlphaMissense (subconjunto das bandas ClinGen usadas pelo motor)
AM_PP3 = [  # (mínimo, pontos, código)
    (0.906, 2, "PP3_Moderate"),
    (0.792, 1, "PP3_Supporting"),
]
AM_BP4 = [  # (máximo, pontos, código)
    (0.099, -2, "BP4_Moderate"),
    (0.169, -1, "BP4_Supporting"),
]

# Frequência (espelha os limiares do ClinGen Monogenic Diabetes VCEP)
BA1 = 1e-4
BS1 = 3.3e-5
BS1_GCK = 4e-5
PM2 = 3e-6

# ABraOM (heurística do fallback; o motor calcula a FAF95 de verdade)
ABRAOM_BA1 = 1e-3
ABRAOM_BS1 = 1e-4

ESCALA_FALLBACK = (
    "pontos heurísticos do fallback interno normalizados (0,5 = neutro); "
    "não é probabilidade calibrada"
)


def normalizar(pontos: int) -> float:
    """Pontos -> 0..1 (0,5 = neutro). NÃO é probabilidade calibrada."""
    p = max(-PONTOS_MAX_NORMALIZACAO, min(PONTOS_MAX_NORMALIZACAO, pontos))
    return round((p + PONTOS_MAX_NORMALIZACAO) / (2 * PONTOS_MAX_NORMALIZACAO), 4)


def classificar(pontos: int, ba1: bool = False) -> str:
    """Modo conservador: benigna só com pontos <= -2 ou BA1."""
    if ba1 or pontos <= CORTE_BENIGNA:
        return "provavelmente_benigna"
    if pontos >= CORTE_PATOGENICA:
        return "provavelmente_patogenica"
    return "vus_mantida"


def prioridade(classe: str, pontos: int, am: Optional[float]) -> int:
    """Mesma fórmula do motor: 0 para benigna; cresce com pontos e AlphaMissense."""
    if classe == "provavelmente_benigna":
        return 0
    return int(max(0, min(100, round(15 * pontos + 25 * (am or 0.0) + 10))))


def _criterio_am(am: Optional[float]) -> dict:
    if am is None:
        return {"codigo": "PP3_BP4_nao_avaliado", "forca": 0,
                "motivo": "Sem nota do AlphaMissense: evidência computacional não avaliada (fallback)."}
    for lim, pts, cod in AM_PP3:
        if am >= lim:
            return {"codigo": cod, "forca": pts,
                    "motivo": f"AlphaMissense {am:.3f} (>= {lim}): prevê dano à proteína (banda ClinGen, fallback)."}
    for lim, pts, cod in AM_BP4:
        if am <= lim:
            return {"codigo": cod, "forca": pts,
                    "motivo": f"AlphaMissense {am:.3f} (<= {lim}): prevê pouco dano (banda ClinGen, fallback)."}
    return {"codigo": "PP3_BP4_indeterminado", "forca": 0,
            "motivo": f"AlphaMissense {am:.3f}: faixa sem força de evidência (fallback)."}


def _criterio_freq(af: Optional[float], gene: str) -> dict:
    if af is None:
        return {"codigo": "frequencia_nao_avaliada", "forca": 0,
                "motivo": "Sem frequência populacional na base (fallback)."}
    bs1 = BS1_GCK if gene == "GCK" else BS1
    if af >= BA1:
        return {"codigo": "BA1", "forca": -8,
                "motivo": f"Frequente demais no gnomAD ({af:.2%}) para causa rara de MODY (fallback)."}
    if af >= bs1:
        return {"codigo": "BS1", "forca": -4,
                "motivo": f"Mais frequente que o esperado no gnomAD ({af:.2%}; limite {bs1:.2%}) (fallback)."}
    if af <= PM2:
        return {"codigo": "PM2_Supporting", "forca": 1,
                "motivo": f"Ausente ou raríssima no gnomAD ({af:.2%}) (fallback)."}
    return {"codigo": "frequencia_intermediaria", "forca": 0,
            "motivo": f"Vista no gnomAD ({af:.2%}): rara, mas não ausente; sem força (fallback)."}


def _criterio_abraom(af: Optional[float]) -> Optional[dict]:
    if af is None:
        return None
    if af >= ABRAOM_BA1:
        return {"codigo": "BA1_AbraOM", "forca": -8,
                "motivo": f"Frequente no genoma brasileiro ({af:.2%}): evidência forte de benignidade (fallback)."}
    if af >= ABRAOM_BS1:
        return {"codigo": "BS1_AbraOM", "forca": -4,
                "motivo": f"Mais frequente que o esperado no ABraOM ({af:.2%}) (fallback)."}
    return None


def _fatores(criterios: list[dict]) -> list[dict]:
    def efeito(c: dict) -> str:
        forca = c["forca"]
        if forca > 0:
            sinal = f"+{forca} ponto{'s' if forca > 1 else ''} (aumenta a suspeita)"
        elif forca < 0:
            sinal = f"{forca} ponto{'s' if forca < -1 else ''} (diminui a suspeita)"
        else:
            sinal = "0 ponto (não muda)"
        return f"{sinal}: {c['motivo']}"

    return [{"nome": c["codigo"], "efeito": efeito(c)} for c in criterios]


def prever_fallback(linha: dict) -> dict:
    """Mesma forma do contrato ``src/modelo/prever.py``, com valores heurísticos."""
    gene = str(linha.get("gene") or "").strip().upper()
    am = para_float(linha.get("am_score"))

    criterios_sem = [_criterio_am(am), _criterio_freq(para_float(linha.get("af_gnomad")), gene)]
    pontos_sem = int(sum(c["forca"] for c in criterios_sem))
    ba1_sem = any(c["codigo"] == "BA1" for c in criterios_sem)
    classe_sem = classificar(pontos_sem, ba1_sem)

    criterios_com = list(criterios_sem)
    extra = _criterio_abraom(para_float(linha.get("af_abraom")))
    if extra is not None:
        criterios_com.append(extra)
    pontos_com = int(sum(c["forca"] for c in criterios_com))
    ba1_com = any(c["codigo"].startswith("BA1") for c in criterios_com)
    classe_com = classificar(pontos_com, ba1_com)

    return {
        "classe": classe_com,
        "criterios": criterios_com,
        "pontos": pontos_com,
        "escore": normalizar(pontos_com),
        "escala": ESCALA_FALLBACK,
        "sem_abraom": normalizar(pontos_sem),
        "com_abraom": normalizar(pontos_com),
        "classe_sem_abraom": classe_sem,
        "prioridade_reanalise": prioridade(classe_com, pontos_com, am),
        "mudou_com_abraom": (pontos_sem != pontos_com) or (classe_sem != classe_com),
        "fatores": _fatores(criterios_com),
        "escore_am": am,
    }
