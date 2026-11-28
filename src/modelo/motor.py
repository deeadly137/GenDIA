"""Motor de evidências SEM treino para variantes missense de MODY.

Aplica critérios no estilo ACMG/AMP que o geneticista já usa e soma pontos
(Tavtigian et al., Hum Mutat 2020: Supporting 1, Moderate 2, Strong 4,
Very Strong 8; benignos negativos).

- PP3/BP4 pelo AlphaMissense com os intervalos calibrados pelo ClinGen
  (Bergquist et al., Genet Med 2025;27:101402, Tabela 1).
- BA1/BS1/PM2_Supporting com os limiares do ClinGen Monogenic Diabetes VCEP
  (CSpec GN017 HNF1A, GN085 HNF4A, GN086 GCK), que usam a FAF (filtering allele
  frequency) do grupo de maior frequência no gnomAD.
- O que já existe no ClinVar NÃO soma pontos (fica fora da avaliação).

Limitações (documentadas no README do modelo):
- A base do repositório não tem AC/AN. Para o gnomAD usamos a AF (total e,
  opcionalmente, a latino-americana) no lugar da FAF; a AF é maior que a FAF,
  então o critério de frequência fica mais agressivo para "benigna". Por isso o
  modo CONSERVADOR exige pontos <= -2 (ou BA1) para sugerir benigna.
- Para o ABraOM estimamos AC = round(AF x 2.342 alelos) e calculamos a FAF95.
- O MDEP só cobre GCK, HNF1A e HNF4A; para HNF1B, INS, ABCC8 e KCNJ11 usamos
  os limiares do HNF1A (hipótese). ABCC8/KCNJ11 também têm doença recessiva:
  frequência alta não prova benignidade para MODY.
- Só com computação + frequência o máximo é +5 pontos (ainda VUS): o motor
  nunca sugere "patogênica" sozinho.
"""
from __future__ import annotations

import math
import time
from typing import Optional

from src.dados.escopo import mudanca_missense

# --- AlphaMissense: intervalos ClinGen (Bergquist 2025, Tabela 1) ----------
AM_PP3 = [  # (score mínimo, pontos, código)
    (0.990, 4, "PP3_Strong"),
    (0.972, 3, "PP3_+3"),
    (0.906, 2, "PP3_Moderate"),
    (0.792, 1, "PP3_Supporting"),
]
AM_BP4 = [  # (score máximo, pontos, código)
    (0.070, -3, "BP4_-3"),
    (0.099, -2, "BP4_Moderate"),
    (0.169, -1, "BP4_Supporting"),
]

# --- Frequência: ClinGen Monogenic Diabetes VCEP ----------------------------
BA1 = 1e-4                    # FAF >= 1:10.000
BS1_GENE = {"GCK": 4e-5}      # GCK 1:25.000; HNF1A/HNF4A 1:30.000
BS1_PADRAO = 3.3e-5
PM2 = 3e-6                    # FAF <= 1:333.000 -> PM2_Supporting
GENES_MDEP = {"GCK", "HNF1A", "HNF4A"}
AN_ABRAOM = 2342              # 1.171 indivíduos (Naslavsky et al. 2022)
USAR_AF_AMR = False           # ver validar.py: a AF latino-americana tem AN pequeno

# --- Classes ----------------------------------------------------------------
CORTE_BENIGNA = -2            # modo CONSERVADOR (Tavtigian usaria -1)
PONTOS_MAX_NORMALIZACAO = 10


def _num(valor) -> Optional[float]:
    try:
        if valor is None:
            return None
        x = float(valor)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _poisson_cauda(ac: int, lam: float) -> float:
    """P(X >= ac) para X ~ Poisson(lam)."""
    termo, soma = math.exp(-lam), 0.0
    for k in range(ac):
        soma += termo
        termo *= lam / (k + 1)
    return 1.0 - soma


def faf95(ac: Optional[float], an: Optional[float]) -> float:
    """Maior AF com a qual o AC observado ainda é plausível (95%), como no gnomAD."""
    if not ac or not an or ac <= 0 or an <= 0:
        return 0.0
    ac = int(round(ac))
    lo, hi = 0.0, float(ac)
    for _ in range(60):  # bisseção: P(X >= ac | lam) = 0,05
        meio = (lo + hi) / 2
        if _poisson_cauda(ac, meio) < 0.05:
            lo = meio
        else:
            hi = meio
    return (lo + hi) / 2 / an


def _fmt(x: float) -> str:
    return f"{100 * x:.4g}%".replace(".", ",")


def _computacional(am: Optional[float]) -> list[dict]:
    if am is None:
        return [{"codigo": "PP3_BP4_nao_avaliado", "forca": 0,
                 "motivo": "Sem nota do AlphaMissense para esta troca: evidência computacional não avaliada."}]
    for lim, pts, cod in AM_PP3:
        if am >= lim:
            return [{"codigo": cod, "forca": pts,
                     "motivo": f"AlphaMissense {am:.3f} (≥ {lim}): a IA de proteína prevê dano; "
                               f"nível calibrado pelo ClinGen."}]
    for lim, pts, cod in AM_BP4:
        if am <= lim:
            return [{"codigo": cod, "forca": pts,
                     "motivo": f"AlphaMissense {am:.3f} (≤ {lim}): a IA de proteína prevê pouco dano; "
                               f"nível calibrado pelo ClinGen."}]
    return [{"codigo": "PP3_BP4_indeterminado", "forca": 0,
             "motivo": f"AlphaMissense {am:.3f}: faixa sem força de evidência (0,170–0,791)."}]


def _frequencias(linha: dict, usar_abraom: bool) -> dict[str, float]:
    fontes = {"gnomAD": _num(linha.get("af_gnomad")) or 0.0}
    if USAR_AF_AMR:
        fontes["gnomAD latino"] = _num(linha.get("af_gnomad_amr")) or 0.0
    if usar_abraom:
        af_b = _num(linha.get("af_abraom")) or 0.0
        ac_b = _num(linha.get("ac_abraom"))
        an_b = _num(linha.get("an_abraom")) or AN_ABRAOM
        if ac_b is None:
            ac_b = round(af_b * an_b)
        fontes["ABraOM"] = faf95(ac_b, an_b)
    return fontes


def _populacional(gene: str, fontes: dict[str, float]) -> list[dict]:
    banco, freq = max(fontes.items(), key=lambda kv: kv[1])
    aviso = "" if gene in GENES_MDEP else " (limiar do painel de MODY estendido a este gene: hipótese)"
    bs1 = BS1_GENE.get(gene, BS1_PADRAO)
    if freq >= BA1:
        return [{"codigo": "BA1", "forca": -8,
                 "motivo": f"Frequente demais no {banco} ({_fmt(freq)} ≥ {_fmt(BA1)}) para causar MODY rara{aviso}."}]
    if freq >= bs1:
        return [{"codigo": "BS1", "forca": -4,
                 "motivo": f"Mais frequente que o esperado no {banco} ({_fmt(freq)} ≥ {_fmt(bs1)}){aviso}."}]
    if all(v <= PM2 for v in fontes.values()):
        return [{"codigo": "PM2_Supporting", "forca": 1,
                 "motivo": f"Ausente ou raríssima em {' e '.join(fontes)} (≤ {_fmt(PM2)})."}]
    return [{"codigo": "frequencia_intermediaria", "forca": 0,
             "motivo": f"Vista no {banco} ({_fmt(freq)}): rara, mas não ausente; sem força de evidência."}]


def _classe(pontos: int, ba1: bool) -> str:
    if ba1 or pontos <= CORTE_BENIGNA:
        return "provavelmente_benigna"
    if pontos >= 6:
        return "provavelmente_patogenica"
    return "vus_mantida"


def _regras(linha: dict, usar_abraom: bool) -> tuple[int, str, list[dict]]:
    gene = str(linha.get("gene") or "").strip().upper()
    criterios = _computacional(_num(linha.get("am_score")))
    criterios += _populacional(gene, _frequencias(linha, usar_abraom))
    pontos = int(sum(c["forca"] for c in criterios))
    ba1 = any(c["codigo"] == "BA1" for c in criterios)
    return pontos, _classe(pontos, ba1), criterios


def avaliar(linha: dict) -> dict:
    """Avalia uma variante. Devolve classe sugerida, critérios, pontos e prioridade."""
    mudanca = str(linha.get("mudanca_proteina") or "").strip()
    am = _num(linha.get("am_score"))
    if not mudanca_missense(mudanca):
        return {
            "classe_sugerida": "vus_mantida", "fora_do_escopo": True,
            "criterios": [{"codigo": "fora_do_escopo", "forca": 0,
                           "motivo": f"{mudanca or 'mudança vazia'} não é missense "
                                     "(ex.: p.Met1 = perda do códon inicial); o motor não avalia."}],
            "pontos": 0, "escore_am": am, "prioridade_reanalise": 0, "mudou_com_abraom": False,
            "pontos_sem_abraom": 0, "classe_sem_abraom": "vus_mantida",
        }
    p0, c0, _ = _regras(linha, usar_abraom=False)
    pontos, classe, criterios = _regras(linha, usar_abraom=True)
    if classe == "provavelmente_benigna":
        prioridade = 0
    else:
        prioridade = int(max(0, min(100, round(15 * pontos + 25 * (am or 0) + 10))))
    return {
        "classe_sugerida": classe, "fora_do_escopo": False,
        "criterios": criterios, "pontos": pontos, "escore_am": am,
        "prioridade_reanalise": prioridade,
        "mudou_com_abraom": (c0 != classe) or (p0 != pontos),
        "pontos_sem_abraom": p0, "classe_sem_abraom": c0,
    }


def normalizar(pontos: int) -> float:
    """Pontos ACMG -> 0..1 (0,5 = neutro). NÃO é probabilidade calibrada."""
    p = max(-PONTOS_MAX_NORMALIZACAO, min(PONTOS_MAX_NORMALIZACAO, pontos))
    return round((p + PONTOS_MAX_NORMALIZACAO) / (2 * PONTOS_MAX_NORMALIZACAO), 4)


def avaliar_lote(df):
    """Avalia um DataFrame. Devolve (DataFrame de resultados com o mesmo índice, tempo_ms)."""
    import pandas as pd

    t0 = time.perf_counter()
    linhas = df.to_dict("records")
    resultados = [avaliar(linha) for linha in linhas]
    tempo_ms = (time.perf_counter() - t0) * 1000
    return pd.DataFrame(resultados, index=df.index), tempo_ms
