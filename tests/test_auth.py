"""Login por conta: senhas com hash, sessão em cookie assinado, bloqueio e proteção da API."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient  # noqa: E402

from src.api import auth  # noqa: E402
from src.api.app import app  # noqa: E402

SENHA = "gendia-demo-2026"  # conta de demonstração de data/contas_demo.json
LAB = {"tipo": "laboratorio", "email": "laboratorio@gendia.demo", "senha": SENHA}
CLINICA = {"tipo": "clinica", "email": "clinica@gendia.demo", "senha": SENHA}


@pytest.fixture()
def cliente():
    auth._erros.clear()
    return TestClient(app)


def test_hash_e_verificacao():
    h = auth.hash_senha("segredo-123", iteracoes=1000)
    assert "segredo-123" not in h
    assert auth.verificar_senha("segredo-123", h)
    assert not auth.verificar_senha("outra", h)
    assert not auth.verificar_senha("x", "lixo")


def test_hash_usa_salt_diferente():
    assert auth.hash_senha("a", iteracoes=1000) != auth.hash_senha("a", iteracoes=1000)


def test_login_ok_cria_sessao(cliente):
    r = cliente.post("/api/login", json=LAB)
    assert r.status_code == 200 and r.json() == {"tipo": "laboratorio", "email": "laboratorio@gendia.demo"}
    assert "httponly" in r.headers["set-cookie"].lower()
    assert cliente.get("/api/sessao").json()["tipo"] == "laboratorio"


@pytest.mark.parametrize("corpo", [
    {**LAB, "senha": "errada"},
    {**LAB, "tipo": "clinica"},
    {**LAB, "email": "ninguem@gendia.demo"},
    {**LAB, "tipo": "admin"},
])
def test_login_invalido_tem_mesma_mensagem(cliente, corpo):
    r = cliente.post("/api/login", json=corpo)
    assert r.status_code == 401
    assert r.json()["detail"] == auth.MSG_CREDENCIAIS
    assert cliente.get("/api/sessao").status_code == 401


def test_bloqueia_depois_de_muitas_tentativas(cliente):
    for _ in range(auth.MAX_ERROS):
        assert cliente.post("/api/login", json={**LAB, "senha": "errada"}).status_code == 401
    r = cliente.post("/api/login", json=LAB)  # até a senha certa fica bloqueada
    assert r.status_code == 429 and "Retry-After" in r.headers


def test_logout_encerra_sessao(cliente):
    cliente.post("/api/login", json=CLINICA)
    assert cliente.get("/api/sessao").status_code == 200
    cliente.post("/api/logout")
    assert cliente.get("/api/sessao").status_code == 401


def test_token_adulterado_ou_expirado():
    token = auth.criar_token("clinica", "a@b.c")
    assert auth.ler_token(token)["tipo"] == "clinica"
    corpo, assinatura = token.rsplit(".", 1)
    assert auth.ler_token(corpo + ".x" + assinatura[1:]) is None
    assert auth.ler_token(auth.criar_token("clinica", "a@b.c", agora=time.time() - auth.SESSAO_SEGUNDOS - 10)) is None
    assert auth.ler_token(None) is None


def test_api_aberta_sem_gendia_auth(cliente, monkeypatch):
    monkeypatch.delenv("GENDIA_AUTH", raising=False)
    assert cliente.get("/api/exemplos").status_code == 200


def test_api_protegida_com_gendia_auth(cliente, monkeypatch):
    monkeypatch.setenv("GENDIA_AUTH", "1")
    assert cliente.get("/api/exemplos").status_code == 401
    assert cliente.get("/api/fila").status_code == 401
    assert cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala454Glu"}).status_code == 401

    cliente.post("/api/login", json=CLINICA)
    assert cliente.get("/api/exemplos").status_code == 403  # clínica não acessa a análise

    cliente.post("/api/logout")
    cliente.post("/api/login", json=LAB)
    assert cliente.get("/api/exemplos").status_code == 200
    assert cliente.post("/api/analisar", json={"gene": "GCK", "mudanca": "p.Ala454Glu"}).status_code == 200


def test_clinica_e_laboratorio_logados_ao_mesmo_tempo(cliente, monkeypatch):
    monkeypatch.setenv("GENDIA_AUTH", "1")
    cliente.post("/api/login", json=LAB)
    cliente.post("/api/login", json=CLINICA)  # entrar como clínica não derruba o laboratório
    assert cliente.get("/api/sessao?tipo=laboratorio").json()["tipo"] == "laboratorio"
    assert cliente.get("/api/sessao?tipo=clinica").json()["tipo"] == "clinica"
    assert cliente.get("/api/exemplos").status_code == 200
    cliente.post("/api/logout?tipo=laboratorio")  # sair de uma conta mantém a outra
    assert cliente.get("/api/sessao?tipo=laboratorio").status_code == 401
    assert cliente.get("/api/sessao?tipo=clinica").status_code == 200
    assert cliente.get("/api/exemplos").status_code == 403
