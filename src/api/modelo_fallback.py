"""Fallback interno (heurístico) de pontuação — usado enquanto ``src/modelo/prever.py``
(contrato da Alane) não existir. NÃO é modelo treinado; é uma ponte transparente
para o MVP e fica claramente identificada na resposta (cabeçalho ``X-Mody-Modelo``).

Regras simples e legíveis:
- base: AlphaMissense (``am_score``, 0–1); ``esm_delta`` ainda está vazio na tabela,
  então é ignorado até o modelo real usá-lo;
- penalidade por frequência populacional (gnomAD total e latino-americana):
  AF >= 1%  -> evidência forte de benignidade (praticamente zera a suspeita);
  AF >= 0,1% -> penalidade forte;
  AF >= 0,01% -> penalidade leve;
- ``sem_abraom``: pontuação sem considerar frequência brasileira;
- ``com_abraom``: aplica o "filtro brasileiro" (ABraOM) por cima da anterior.
"""
from __future__ import annotations

from typing import Optional

from .dados import para_float

LIMIAR_PATOGENICA = 0.70
LIMIAR_BENIGNA = 0.30


def _penalidade_frequencia(af: Optional[float]) -> tuple[float, Optional[str]]:
    if af is None:
        return 0.0, None
    if af >= 0.01:
        return 0.95, "frequência populacional alta — evidência forte de benignidade"
    if af >= 0.001:
        return 0.70, "frequência populacional intermediária (>= 0,1%) — reduz a suspeita"
    if af >= 0.0001:
        return 0.35, "frequência populacional baixa (>= 0,01%) — leve redução da suspeita"
    return 0.0, "frequência populacional muito baixa — não reduz a suspeita"


def _fmt_af(af: float) -> str:
    if af == 0:
        return "0 (ausente na base de frequência)"
    if af < 0.001:
        return f"{af:.2e}"
    return f"{af * 100:.2f}%"


def prever_fallback(linha: dict) -> dict:
    """Devolve {sem_abraom, com_abraom, prob_patogenica, classe, fatores}."""
    fatores: list[dict] = []

    am = para_float(linha.get("am_score"))
    base = am if am is not None else 0.5
    if am is None:
        fatores.append({"nome": "AlphaMissense", "efeito": "indisponível — base neutra (0,5) usada"})
    elif am >= 0.8:
        fatores.append({"nome": "AlphaMissense", "efeito": f"{am:.2f} — alta probabilidade de dano na proteína (aumenta a suspeita)"})
    elif am >= 0.5:
        fatores.append({"nome": "AlphaMissense", "efeito": f"{am:.2f} — efeito incerto na proteína (neutro)"})
    else:
        fatores.append({"nome": "AlphaMissense", "efeito": f"{am:.2f} — baixa probabilidade de dano (reduz a suspeita)"})

    af_gnomad = para_float(linha.get("af_gnomad"))
    af_amr = para_float(linha.get("af_gnomad_amr"))
    af_pop = max([af for af in (af_gnomad, af_amr) if af is not None], default=None)
    penal, texto_af = _penalidade_frequencia(af_pop)
    if af_pop is not None:
        rotulo = "gnomAD (total/latino)" if af_amr is not None else "gnomAD"
        fat = f"Frequência {rotulo}"
        fatores.append({"nome": fat, "efeito": f"{_fmt_af(af_pop)} — {texto_af}"})

    sem_abraom = base * (1.0 - penal)

    af_abraom = para_float(linha.get("af_abraom"))
    com_abraom = sem_abraom
    if af_abraom is not None:
        if af_abraom >= 0.001:
            com_abraom = sem_abraom * 0.30
            fatores.append({"nome": "ABraOM (Brasil)", "efeito": f"{_fmt_af(af_abraom)} — observada no genoma brasileiro com frequência relevante (reduz a suspeita)"})
        elif af_abraom >= 0.0001:
            com_abraom = sem_abraom * 0.60
            fatores.append({"nome": "ABraOM (Brasil)", "efeito": f"{_fmt_af(af_abraom)} — presente no ABraOM em baixa frequência (redução leve da suspeita)"})
        else:
            fatores.append({"nome": "ABraOM (Brasil)", "efeito": f"{_fmt_af(af_abraom)} — rara no genoma brasileiro (não reduz a suspeita)"})

    prob = com_abraom
    classe = classificar(prob)
    return {
        "sem_abraom": round(sem_abraom, 4),
        "com_abraom": round(com_abraom, 4),
        "prob_patogenica": round(prob, 4),
        "classe": classe,
        "fatores": fatores,
    }


def classificar(prob: float) -> str:
    if prob >= LIMIAR_PATOGENICA:
        return "provavelmente_patogenica"
    if prob <= LIMIAR_BENIGNA:
        return "provavelmente_benigna"
    return "vus_mantida"
