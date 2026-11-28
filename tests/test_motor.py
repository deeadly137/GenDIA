"""Testes do motor de evidências sem treino (src/modelo). Rápidos e sem rede."""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd  # noqa: E402

from src.modelo import motor  # noqa: E402
from src.modelo.prever import prever  # noqa: E402

CLASSES = {"provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"}
ARQ = os.path.join(os.path.dirname(__file__), "..", "data", "features.parquet")


def _linha(**kw):
    base = {"gene": "GCK", "mudanca_proteina": "p.Ala454Glu", "am_score": 0.5,
            "af_gnomad": None, "af_abraom": None}
    base.update(kw)
    return base


def test_contrato_prever():
    r = prever(_linha(am_score=0.995))
    assert 0.0 <= r["prob"] <= 1.0
    assert r["classe"] in CLASSES
    assert r["fatores"] and all(isinstance(f["nome"], str) and isinstance(f["efeito"], str) for f in r["fatores"])
    assert {"sem_abraom", "com_abraom", "criterios", "prioridade_reanalise", "mudou_com_abraom"} <= r.keys()
    # PP3_Strong (+4) + PM2 (+1) = +5: ainda VUS, nunca patogênica sozinha
    assert r["pontos"] == 5 and r["classe"] == "vus_mantida"
    assert 0 <= r["prioridade_reanalise"] <= 100


def test_modo_conservador_bp4_supporting_nao_vira_benigna():
    # BP4_Supporting (-1) + nenhuma evidência de frequência = -1 -> continua VUS no modo conservador
    r = motor.avaliar(_linha(am_score=0.15, af_gnomad=1e-5))
    assert r["pontos"] == -1 and r["classe_sugerida"] == "vus_mantida"
    # BP4_Moderate (-2) chega ao corte
    r = motor.avaliar(_linha(am_score=0.08, af_gnomad=1e-5))
    assert r["pontos"] == -2 and r["classe_sugerida"] == "provavelmente_benigna"


def test_ba1_sozinho_e_benigna():
    r = motor.avaliar(_linha(am_score=0.99, af_gnomad=0.01))
    assert any(c["codigo"] == "BA1" for c in r["criterios"])
    assert r["classe_sugerida"] == "provavelmente_benigna" and r["prioridade_reanalise"] == 0


def test_met1_fora_do_escopo():
    r = motor.avaliar(_linha(mudanca_proteina="p.Met1Val", am_score=None))
    assert r["fora_do_escopo"] and r["classe_sugerida"] == "vus_mantida" and r["pontos"] == 0


def test_hnf1b_ala531pro_muda_com_abraom():
    df = pd.read_parquet(ARQ)
    caso = df[(df.gene == "HNF1B") & (df.mudanca_proteina == "p.Ala531Pro")]
    if caso.empty:
        import pytest
        pytest.skip("caso HNF1B p.Ala531Pro não está na base")
    r = motor.avaliar(caso.iloc[0].to_dict())
    assert r["mudou_com_abraom"]
    assert r["classe_sem_abraom"] == "vus_mantida" and r["classe_sugerida"] == "provavelmente_benigna"
    assert any(c["codigo"] == "BA1" and "ABraOM" in c["motivo"] for c in r["criterios"])


def test_lote_completo_rapido():
    df = pd.read_parquet(ARQ)
    t0 = time.perf_counter()
    res, tempo_ms = motor.avaliar_lote(df)
    assert len(res) == len(df) and set(res.classe_sugerida) <= CLASSES
    assert time.perf_counter() - t0 < 5 and tempo_ms < 5000
