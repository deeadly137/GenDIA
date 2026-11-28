"""Testes automáticos da API MODY (Gustavo).

Não exigem chave do Gemini: o resumo cai no texto pronto.
Rodar: .venv/bin/python -m pytest tests/ -q   (ou ./run.sh teste)
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Sem chave e com o desligamento explícito, o resumo usa texto pronto.
os.environ.pop("GEMINI_API_KEY", None)
os.environ["MODY_GEMINI_DESATIVADO"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from src.api.app import app  # noqa: E402

cliente = TestClient(app)

CAMPOS_RESPOSTA = {
    "prob_patogenica", "classe", "sem_abraom", "com_abraom", "fatores",
    "resumo_medico", "conduta_segura", "fonte_resumo",
}
CLASSES = {"provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"}


def test_analisar_variante_conhecida():
    """GCK p.Ala454Glu existe no TSV com AlphaMissense 0,99 -> provável patogênica."""
    r = cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala454Glu"})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert set(corpo) == CAMPOS_RESPOSTA
    assert corpo["classe"] in CLASSES
    assert corpo["classe"] == "provavelmente_patogenica"
    assert 0.0 <= corpo["prob_patogenica"] <= 1.0
    assert corpo["sem_abraom"] >= corpo["com_abraom"]  # filtro ABraOM só reduz
    assert corpo["fonte_resumo"] == "texto_pronto"  # sem chave nos testes
    assert corpo["fatores"] and {"nome", "efeito"} <= set(corpo["fatores"][0])


def test_analisar_variante_inexistente():
    # p.Arg43His existe de verdade na base; usamos uma variante que não existe.
    r = cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala999Gly"})
    assert r.status_code == 404
    assert "não encontrada" in r.json()["detail"]
    # gene fora dos 7 genes de MODY também é 404, com mensagem explícita
    r2 = cliente.post("/api/analisar", json={"gene": "BRCA1", "mudanca": "p.Arg43His"})
    assert r2.status_code == 404
    assert "não faz parte" in r2.json()["detail"]


def test_escopo_rejeita_variantes_nao_missense_e_formato_invalido():
    for gene, mudanca in (
        ("ABCC8", "p.Arg1538Ter"),
        ("HNF1A", "p.Met1Val"),
        ("HNF1B", "p.Ter466Cys"),
        ("GCK", "R43H"),
    ):
        r = cliente.post("/api/analisar", json={"gene": gene, "mudanca": mudanca})
        assert r.status_code == 422, (mudanca, r.text)


def test_duplicata_exige_variante_id():
    pedido = {"gene": "GCK", "mudanca": "p.Val200Leu"}
    ambigua = cliente.post("/api/analisar", json=pedido)
    assert ambigua.status_code == 409
    assert "variante_id" in ambigua.json()["detail"]
    for variante_id in ("7-44149841-C-A", "7-44149841-C-G"):
        resolvida = cliente.post(
            "/api/analisar", json={**pedido, "variante_id": variante_id}
        )
        assert resolvida.status_code == 200, resolvida.text


def test_analisar_corpo_invalido():
    r = cliente.post("/api/analisar", json={"gene": "GCK"})  # falta "mudanca"
    assert r.status_code == 422


def test_conduta_segura_nunca_para_insulina():
    r = cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala454Glu"})
    assert r.status_code == 200
    conduta = r.json()["conduta_segura"].lower()
    # nunca recomenda interromper/reduzir/parar insulina...
    for proibido in ("interrompa a insulina", "pare a insulina",
                     "suspenda a insulina", "reduza a insulina"):
        assert proibido not in conduta
    # ...e começa dizendo isso explicitamente
    assert "não interrompa" in conduta
    # sugere peptídeo C, autoanticorpos e teste dos pais, sem afirmar diagnóstico
    assert "peptídeo c" in conduta
    assert "autoanticorpos" in conduta
    assert "pais" in conduta
    assert "não define diagnóstico" in conduta


def test_filtro_brasileiro_abraom_reduz_suspeita():
    """ABCC8 p.Val1572Ile tem ~4,5% no ABraOM: com ABraOM deve ficar <= sem ABraOM."""
    r = cliente.post("/api/analisar", json={"gene": "ABCC8", "mudanca": "p.Val1572Ile"})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["com_abraom"] < corpo["sem_abraom"]
    assert corpo["classe"] in CLASSES


def test_variante_muito_frequente_e_benigna():
    """ABCC8 p.Ala1369Ser: 64,7% no gnomAD -> provavelmente benigna."""
    r = cliente.post("/api/analisar", json={"gene": "ABCC8", "mudanca": "p.Ala1369Ser"})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["classe"] == "provavelmente_benigna"
    assert corpo["prob_patogenica"] <= 0.05


def test_exemplos():
    r = cliente.get("/api/exemplos")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["fonte"] in {"arquivo", "fallback_interno"}
    assert isinstance(corpo["casos"], list) and corpo["casos"]
    caso = corpo["casos"][0]
    # casos.json real usa o contrato de dados (mudanca_proteina); o fallback usa "mudanca"
    assert "gene" in caso
    assert "mudanca" in caso or "mudanca_proteina" in caso
    # sem o arquivo, o fallback interno também responde com casos reais e não falha
    from src.api import app as app_mod

    antigo = app_mod.ARQ_EXEMPLOS
    try:
        app_mod.ARQ_EXEMPLOS = antigo + ".inexistente"
        r2 = cliente.get("/api/exemplos")
        assert r2.status_code == 200
        corpo2 = r2.json()
        assert corpo2["fonte"] == "fallback_interno" and corpo2["casos"]
        assert {"gene", "mudanca"} <= set(corpo2["casos"][0])
    finally:
        app_mod.ARQ_EXEMPLOS = antigo


def test_integracao_modelo_real_aceita_efeito_numerico(monkeypatch):
    from src.api import adaptador

    def prever_fake(_linha):
        return {
            "prob": 0.8,
            "classe": "provavelmente_patogenica",
            "fatores": [{"nome": "SHAP", "efeito": 0.32}],
        }

    monkeypatch.setattr(adaptador, "_importar_prever", lambda: prever_fake)
    r = cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala454Glu"})
    assert r.status_code == 200, r.text
    assert r.json()["fatores"][0]["efeito"] == 0.32
    assert r.headers["X-Mody-Modelo"] == "src.modelo.prever"


def test_todos_os_exemplos_sao_analisaveis():
    resposta = cliente.get("/api/exemplos")
    assert resposta.status_code == 200
    casos = resposta.json()["casos"]
    assert len(casos) >= 5
    for caso in casos:
        assert caso["mudanca"] == caso.get("mudanca_proteina", caso["mudanca"])
        analise = cliente.post(
            "/api/analisar",
            json={"gene": caso["gene"], "mudanca": caso["mudanca"]},
        )
        assert analise.status_code == 200, (caso, analise.text)
        assert analise.json()["classe"] in CLASSES


def test_metricas_nunca_inventa_valores():
    r = cliente.get("/api/metricas")
    assert r.status_code == 200
    corpo = r.json()
    if not corpo["disponivel"]:
        # indisponibilidade explícita, sem número inventado
        assert "mensagem" in corpo and corpo["mensagem"]
        assert "metricas" not in corpo
    else:
        assert corpo["metricas"]  # só presente quando há arquivo real
