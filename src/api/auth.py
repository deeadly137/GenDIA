"""Login por conta (clínica e laboratório geneticista) com e-mail e senha.

- Contas: arquivo JSON (``GENDIA_CONTAS``; padrão ``data/contas_demo.json``) com a senha só como
  hash PBKDF2-HMAC-SHA256 (salt por conta). Nenhuma senha em texto puro no repositório.
- Sessão: um cookie assinado (HMAC-SHA256) por tipo de conta (``gendia_sessao_clinica`` e
  ``gendia_sessao_laboratorio``), ``HttpOnly`` e ``SameSite=Lax``, válidos por 8 horas. Assim clínica e
  laboratório podem estar logados ao mesmo tempo no mesmo navegador (como na demo).
  O segredo vem de ``GENDIA_SEGREDO``; sem ele, é aleatório a cada partida (sessões caem ao reiniciar).
- Proteção contra tentativas em massa: 5 erros por IP+e-mail em 5 minutos bloqueiam por 5 minutos.
- ``GENDIA_AUTH=1`` (definido pelo ``run.sh``) exige sessão do laboratório em /api/analisar, /api/fila
  e /api/exemplos. Sem a variável (testes e desenvolvimento), esses endpoints seguem abertos.

Contas novas: ``python -m src.api.auth adicionar clinica nome@exemplo.gov.br`` (pede a senha sem eco).
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import hmac
import json
import os
import secrets
import sys
import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from .dados import RAIZ

TIPOS = ("clinica", "laboratorio")
COOKIE_PREFIXO = "gendia_sessao_"
SESSAO_SEGUNDOS = 8 * 3600
ITERACOES = 600_000
MAX_ERROS = 5
JANELA_SEGUNDOS = 300
MSG_CREDENCIAIS = "E-mail, senha ou tipo de conta incorretos."

ARQ_CONTAS = os.environ.get("GENDIA_CONTAS") or os.path.join(RAIZ, "data", "contas_demo.json")
_SEGREDO = (os.environ.get("GENDIA_SEGREDO") or "").encode() or secrets.token_bytes(32)

router = APIRouter(prefix="/api", tags=["auth"])


# ---------------------------------------------------------------- senhas
def hash_senha(senha: str, salt: bytes | None = None, iteracoes: int = ITERACOES) -> str:
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, iteracoes)
    return f"pbkdf2_sha256${iteracoes}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verificar_senha(senha: str, armazenado: str) -> bool:
    try:
        algoritmo, iteracoes, salt, esperado = armazenado.split("$")
        if algoritmo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", senha.encode(), base64.b64decode(salt), int(iteracoes))
        return hmac.compare_digest(dk, base64.b64decode(esperado))
    except (ValueError, TypeError):
        return False


_HASH_FALSO = hash_senha("sem-conta")  # gasta o mesmo tempo quando o e-mail não existe


def _carregar_contas() -> list[dict]:
    try:
        with open(ARQ_CONTAS, encoding="utf-8") as fh:
            dados = json.load(fh)
        return dados if isinstance(dados, list) else []
    except (OSError, json.JSONDecodeError):
        return []


# ---------------------------------------------------------------- sessão
def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).decode().rstrip("=")


def _desb64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def criar_token(tipo: str, email: str, agora: float | None = None) -> str:
    corpo = _b64(json.dumps({"t": tipo, "e": email, "x": int((agora or time.time()) + SESSAO_SEGUNDOS)}).encode())
    return f"{corpo}.{_b64(hmac.new(_SEGREDO, corpo.encode(), hashlib.sha256).digest())}"


def ler_token(token: str | None) -> dict | None:
    if not token or "." not in token:
        return None
    corpo, assinatura = token.rsplit(".", 1)
    esperada = _b64(hmac.new(_SEGREDO, corpo.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(assinatura, esperada):
        return None
    try:
        dados = json.loads(_desb64(corpo))
    except (ValueError, TypeError):
        return None
    if dados.get("x", 0) < time.time() or dados.get("t") not in TIPOS:
        return None
    return {"tipo": dados["t"], "email": dados["e"]}


def _cookie(tipo: str) -> str:
    return COOKIE_PREFIXO + tipo


def sessao_atual(request: Request, tipo: str | None = None) -> dict | None:
    """Sessão do tipo pedido; sem tipo, a primeira válida (laboratório, depois clínica)."""
    for t in ([tipo] if tipo else list(TIPOS[::-1])):
        dados = ler_token(request.cookies.get(_cookie(t)))
        if dados and dados["tipo"] == t:
            return dados
    return None


def exigir(*tipos: str):
    """Dependência do FastAPI: com GENDIA_AUTH=1 exige sessão de um dos tipos informados."""
    def dependencia(request: Request) -> dict | None:
        if os.environ.get("GENDIA_AUTH", "0") != "1":
            return None
        for t in tipos:
            dados = sessao_atual(request, t)
            if dados:
                return dados
        if sessao_atual(request):  # logado, mas com outro tipo de conta
            raise HTTPException(status_code=403, detail="Sua conta não tem acesso a este recurso.")
        raise HTTPException(status_code=401, detail="Faça login para continuar.")
    return dependencia


# ---------------------------------------------------------------- limite de tentativas
_erros: dict[tuple[str, str], list[float]] = {}


def _bloqueado(chave: tuple[str, str]) -> bool:
    agora = time.time()
    recentes = [t for t in _erros.get(chave, []) if agora - t < JANELA_SEGUNDOS]
    _erros[chave] = recentes
    return len(recentes) >= MAX_ERROS


# ---------------------------------------------------------------- rotas
class PedidoLogin(BaseModel):
    tipo: str = Field(..., examples=["laboratorio"])
    email: str = Field(..., max_length=200)
    senha: str = Field(..., max_length=200)


@router.post("/login")
def login(pedido: PedidoLogin, request: Request, response: Response) -> dict:
    email = pedido.email.strip().lower()
    chave = (request.client.host if request.client else "?", email)
    if _bloqueado(chave):
        raise HTTPException(status_code=429, detail="Muitas tentativas. Aguarde alguns minutos e tente de novo.",
                            headers={"Retry-After": str(JANELA_SEGUNDOS)})
    conta = next((c for c in _carregar_contas() if c.get("email", "").lower() == email and c.get("tipo") == pedido.tipo), None)
    ok = verificar_senha(pedido.senha, conta["hash"] if conta else _HASH_FALSO)
    if not (conta and ok and pedido.tipo in TIPOS):
        _erros.setdefault(chave, []).append(time.time())
        raise HTTPException(status_code=401, detail=MSG_CREDENCIAIS)
    _erros.pop(chave, None)
    response.set_cookie(_cookie(pedido.tipo), criar_token(pedido.tipo, email), max_age=SESSAO_SEGUNDOS, httponly=True,
                        samesite="lax", secure=request.url.scheme == "https", path="/")
    return {"tipo": pedido.tipo, "email": email}


@router.post("/logout")
def logout(response: Response, tipo: str | None = None) -> dict:
    """Encerra a sessão do tipo informado (?tipo=clinica); sem tipo, encerra as duas."""
    for t in ([tipo] if tipo in TIPOS else TIPOS):
        response.delete_cookie(_cookie(t), path="/")
    return {"ok": True}


@router.get("/sessao")
def sessao(request: Request, tipo: str | None = None) -> dict:
    s = sessao_atual(request, tipo if tipo in TIPOS else None)
    if not s:
        raise HTTPException(status_code=401, detail="Sem sessão ativa.")
    return s


# ---------------------------------------------------------------- linha de comando
def _adicionar(tipo: str, email: str) -> None:
    if tipo not in TIPOS:
        sys.exit(f"Tipo inválido. Use: {', '.join(TIPOS)}.")
    senha = getpass.getpass("Senha: ")
    if len(senha) < 8 or senha != getpass.getpass("Repita a senha: "):
        sys.exit("As senhas não conferem ou têm menos de 8 caracteres.")
    contas = [c for c in _carregar_contas() if c.get("email", "").lower() != email.lower()]
    contas.append({"tipo": tipo, "email": email.lower(), "hash": hash_senha(senha)})
    with open(ARQ_CONTAS, "w", encoding="utf-8") as fh:
        json.dump(contas, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print(f"Conta {email} ({tipo}) salva em {ARQ_CONTAS}.")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "adicionar":
        _adicionar(sys.argv[2], sys.argv[3])
    else:
        sys.exit("Uso: python -m src.api.auth adicionar <clinica|laboratorio> <email>")
