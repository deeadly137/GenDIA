"""Valida o motor (sem treino) nas variantes já classificadas no ClinVar e grava metricas.json.

O ClinVar NÃO entra na avaliação: só AlphaMissense + frequência. O rótulo do
ClinVar serve apenas de gabarito.

Uso: python -m src.modelo.validar
"""
from __future__ import annotations

import json
import os
import platform
from datetime import datetime

import pandas as pd

from src.modelo import motor

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ARQ = os.path.join(RAIZ, "data", "features.parquet")
SAIDA = os.path.join(os.path.dirname(__file__), "metricas.json")


def _pct(x: float) -> float:
    return round(100 * float(x), 1)


def metricas_rotuladas(df: pd.DataFrame) -> dict:
    res, tempo_ms = motor.avaliar_lote(df)
    d = df.join(res[["classe_sugerida", "pontos"]])
    P, B = d[d.rotulo == 1], d[d.rotulo == 0]
    ben = d.classe_sugerida == "provavelmente_benigna"
    tende = d.pontos >= 4
    direcao = ((d.rotulo == 1) & (d.pontos >= 1)) | ((d.rotulo == 0) & (d.pontos <= -1))
    erros = d[(d.rotulo == 1) & ben]
    return {
        "n": int(len(d)), "n_patogenicas": int(len(P)), "n_benignas": int(len(B)),
        "concordancia_direcao_pct": _pct(direcao.mean()),
        "sensibilidade_tende_patogenica_pct": _pct(tende[d.rotulo == 1].mean()),
        "benignas_com_tende_patogenica_pct": _pct(tende[d.rotulo == 0].mean()),
        "especificidade_benigna_pct": _pct(ben[d.rotulo == 0].mean()),
        "erros_graves_patogenica_como_benigna": int(len(erros)),
        "erros_graves_pct": _pct(ben[d.rotulo == 1].mean()),
        "erros_graves_exemplos": [f"{r.gene} {r.mudanca_proteina}" for r in erros.itertuples()][:10],
        "vus_mantida_n": int((d.classe_sugerida == "vus_mantida").sum()),
        "vus_mantida_pct": _pct((d.classe_sugerida == "vus_mantida").mean()),
        "tabela_clinvar_x_motor": {
            "patogenicas": res[d.rotulo == 1].classe_sugerida.value_counts().to_dict(),
            "benignas": res[d.rotulo == 0].classe_sugerida.value_counts().to_dict(),
        },
        "tempo_ms": round(tempo_ms, 1),
    }


def main() -> dict:
    df = pd.read_parquet(ARQ)
    rot = df[df.rotulo.notna()].copy()
    principal = metricas_rotuladas(rot)

    datas = pd.to_datetime(rot.data_avaliacao, errors="coerce")
    temporal = metricas_rotuladas(rot[datas >= "2025-01-01"])

    # sensibilidade da escolha de frequência: incluir AF latino-americana do gnomAD
    motor.USAR_AF_AMR = True
    com_amr = metricas_rotuladas(rot)
    motor.USAR_AF_AMR = False

    vus = df[df.classe_clinvar == "Uncertain significance"]
    rv, tempo_vus = motor.avaliar_lote(vus)
    mudou_classe = rv[rv.classe_sem_abraom != rv.classe_sugerida]
    caso = vus.join(rv)[(vus.gene == "HNF1B") & (vus.mudanca_proteina == "p.Ala531Pro")]

    out = {
        "modelo": "motor de evidências sem treino (ACMG/AMP + AlphaMissense calibrado ClinGen + gnomAD/ABraOM)",
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
        "base": "data/features.parquet (ClinVar como gabarito; não entra na avaliação)",
        "modo": f"conservador: benigna só com pontos <= {motor.CORTE_BENIGNA} ou BA1",
        "rotuladas": principal,
        "teste_temporal_2025_em_diante": temporal,
        "analise_sensibilidade_com_af_gnomad_latino": {
            k: com_amr[k] for k in ("especificidade_benigna_pct", "erros_graves_patogenica_como_benigna",
                                   "concordancia_direcao_pct", "vus_mantida_pct")},
        "vus_clinvar": {
            "n": int(len(vus)),
            "classes": rv.classe_sugerida.value_counts().to_dict(),
            "prioridade_70_ou_mais": int((rv.prioridade_reanalise >= 70).sum()),
            "mudou_com_abraom": int(rv.mudou_com_abraom.sum()),
            "mudou_classe_com_abraom": int(len(mudou_classe)),
            "mudou_classe_exemplos": [f"{r.gene} {r.mudanca_proteina}" for r in vus.loc[mudou_classe.index].itertuples()],
            "caso_hnf1b_ala531pro": None if caso.empty else {
                "classe_sem_abraom": caso.iloc[0].classe_sem_abraom, "classe_com_abraom": caso.iloc[0].classe_sugerida,
                "pontos_sem_abraom": int(caso.iloc[0].pontos_sem_abraom), "pontos_com_abraom": int(caso.iloc[0].pontos)},
            "tempo_lote_ms": round(tempo_vus, 1),
            "tempo_por_variante_ms": round(tempo_vus / max(len(vus), 1), 3),
        },
        "maquina": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}, CPU",
        "limitacoes": [
            "Base sem AC/AN: gnomAD usa AF no lugar da FAF (mais agressivo para benigna); ABraOM estima AC = AF x 2342.",
            "Limiares de frequência do painel de MODY (MDEP) cobrem GCK, HNF1A, HNF4A; demais genes usam os de HNF1A (hipótese).",
            "ABCC8/KCNJ11 têm doença recessiva: frequência alta não prova benignidade para MODY.",
            "PP3/BP4 do MDEP usa REVEL; aqui usamos AlphaMissense calibrado (Bergquist 2025) - escolha nossa.",
            "'prob' é pontuação ACMG normalizada (0,5 = neutro), não probabilidade calibrada.",
            "Só computação + frequência chega no máximo a +5 pontos (VUS): o motor nunca confirma patogênica.",
        ],
    }
    with open(SAIDA, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    return out


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
