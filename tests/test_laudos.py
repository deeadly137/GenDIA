"""Laudos: o laboratório envia ao e-mail de uma clínica cadastrada; a clínica só lê os dela."""
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient  # noqa: E402

from src.api import auth  # noqa: E402
from src.api.app import app  # noqa: E402

SENHA = "gendia-demo-2026"
LAB = {"tipo": "laboratorio", "email": "laboratorio@gendia.demo", "senha": SENHA}
CLINICA = {"tipo": "clinica", "email": "clinica@gendia.demo", "senha": SENHA}


def _laudo(**extra):
    return {"exame_id": "EX-0001", "gene": "GCK", "mudanca": "p.Ala454Glu", "classe_ia": "vus_mantida",
            "decisao": "concordo", "classe_final": "vus_mantida", "conclusao": "GCK p.Ala454Glu: VUS.",
            "recomendacao": "Seguir acompanhamento.", "geneticista": "Geneticista (laboratorio@gendia.demo)",
            "clinica_email": "clinica@gendia.demo", **extra}


@pytest.fixture()
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("GENDIA_LAUDOS", str(tmp_path / "laudos.json"))
    auth._erros.clear()
    return TestClient(app)


def _entrar(cliente, conta):
    assert cliente.post("/api/login", json=conta).status_code == 200


def test_exige_sessao(cliente):
    assert cliente.get("/api/laudos").status_code == 401
    assert cliente.post("/api/laudos", json=_laudo()).status_code == 401
    assert cliente.get("/api/clinicas").status_code == 401


def test_clinica_nao_envia_laudo(cliente):
    _entrar(cliente, CLINICA)
    assert cliente.post("/api/laudos", json=_laudo()).status_code == 403
    assert cliente.get("/api/clinicas").status_code == 403


def test_lista_de_clinicas_para_o_laboratorio(cliente):
    _entrar(cliente, LAB)
    assert "clinica@gendia.demo" in cliente.get("/api/clinicas").json()["clinicas"]


def test_clinica_desconhecida_e_recusada(cliente):
    _entrar(cliente, LAB)
    r = cliente.post("/api/laudos", json=_laudo(clinica_email="outra@clinica.com.br"))
    assert r.status_code == 404
    assert cliente.get("/api/laudos").json()["laudos"] == []


def test_envio_chega_na_conta_da_clinica_e_marca_lido(cliente):
    _entrar(cliente, LAB)
    r = cliente.post("/api/laudos", json=_laudo(clinica_email=" Clinica@GenDIA.demo ", analise={"classe": "vus_mantida"}))
    assert r.status_code == 200
    laudo = r.json()
    assert laudo["clinica_email"] == "clinica@gendia.demo" and laudo["lido"] is False
    _entrar(cliente, CLINICA)
    lista = cliente.get("/api/laudos").json()["laudos"]
    assert [item["id"] for item in lista] == [laudo["id"]]
    assert cliente.post(f"/api/laudos/{laudo['id']}/lido").status_code == 200
    assert cliente.get("/api/laudos").json()["laudos"][0]["lido"] is True
    assert cliente.post("/api/laudos/LD-9999/lido").status_code == 404


def test_laudo_invalido_e_recusado(cliente):
    _entrar(cliente, LAB)
    assert cliente.post("/api/laudos", json=_laudo(decisao="talvez")).status_code == 422
    assert cliente.post("/api/laudos", json=_laudo(conclusao="")).status_code == 422


def test_laudos_na_vercel_usam_pasta_gravavel(monkeypatch):
    # na Vercel o código fica em pasta só de leitura: os laudos vão para /tmp
    import tempfile

    from src.api import laudos

    monkeypatch.delenv("GENDIA_LAUDOS", raising=False)
    monkeypatch.setenv("VERCEL", "1")
    assert laudos._arquivo().startswith(tempfile.gettempdir())
