"""Laudos enviados pelo laboratório às clínicas.

- O laboratório assina o laudo e informa o e-mail da clínica (``POST /api/laudos``). O e-mail precisa ser
  de uma conta de clínica cadastrada (``data/contas_demo.json``); senão a API recusa com 404.
- A clínica só lê os laudos enviados ao e-mail da própria conta (``GET /api/laudos``) e marca como lido
  (``POST /api/laudos/{id}/lido``). O laboratório vê todos os que enviou.
- Armazenamento em arquivo JSON (``GENDIA_LAUDOS``; padrão ``data/laudos.json``, fora do git), com
  gravação atômica e trava, suficiente para a demonstração. Dados de saúde: o arquivo não vai ao repositório.
- Estes endpoints sempre exigem sessão (clínica ou laboratório), com ou sem ``GENDIA_AUTH``.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .auth import _carregar_contas, sessao_atual
from .dados import RAIZ

router = APIRouter(prefix="/api", tags=["laudos"])
_trava = threading.Lock()
LIMITE_ANALISE_BYTES = 40_000


def _arquivo() -> str:
    if os.environ.get("GENDIA_LAUDOS"):
        return os.environ["GENDIA_LAUDOS"]
    if os.environ.get("VERCEL"):
        # Na Vercel só /tmp é gravável; o arquivo dura enquanto a instância da função viver.
        return os.path.join(tempfile.gettempdir(), "gendia-laudos.json")
    return os.path.join(RAIZ, "data", "laudos.json")


def _ler() -> list[dict]:
    try:
        with open(_arquivo(), encoding="utf-8") as fh:
            dados = json.load(fh)
        return dados if isinstance(dados, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _gravar(laudos: list[dict]) -> None:
    caminho = _arquivo()
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(laudos, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def _clinicas() -> list[str]:
    return sorted(c["email"].lower() for c in _carregar_contas() if c.get("tipo") == "clinica" and c.get("email"))


def _exigir_sessao(request: Request, *tipos: str) -> dict:
    for t in tipos:
        s = sessao_atual(request, t)
        if s:
            return s
    if sessao_atual(request):
        raise HTTPException(status_code=403, detail="Sua conta não tem acesso a este recurso.")
    raise HTTPException(status_code=401, detail="Faça login para continuar.")


class PedidoLaudo(BaseModel):
    exame_id: str = Field(..., max_length=40)
    doenca: str = Field("mody", max_length=40)
    gene: str = Field(..., max_length=40)
    mudanca: str = Field(..., max_length=60)
    classe_ia: str = Field("", max_length=60)
    decisao: Literal["concordo", "discordo", "inconclusivo"]
    classe_final: str = Field("", max_length=60)
    conclusao: str = Field(..., min_length=1, max_length=4000)
    recomendacao: str = Field(..., min_length=1, max_length=4000)
    geneticista: str = Field(..., max_length=200)
    clinica_email: str = Field(..., max_length=200)
    analise: dict[str, Any] | None = None


@router.get("/clinicas")
def clinicas(request: Request) -> dict:
    """E-mails das clínicas cadastradas (para o laboratório escolher o destino do laudo)."""
    _exigir_sessao(request, "laboratorio")
    return {"clinicas": _clinicas()}


@router.post("/laudos")
def enviar_laudo(pedido: PedidoLaudo, request: Request) -> dict:
    s = _exigir_sessao(request, "laboratorio")
    destino = pedido.clinica_email.strip().lower()
    if destino not in _clinicas():
        raise HTTPException(status_code=404, detail="Nenhuma clínica cadastrada com esse e-mail.")
    if pedido.analise is not None and len(json.dumps(pedido.analise)) > LIMITE_ANALISE_BYTES:
        raise HTTPException(status_code=413, detail="Análise grande demais para anexar ao laudo.")
    with _trava:
        laudos = _ler()
        laudo = {
            "id": f"LD-{len(laudos) + 1:04d}",
            "exame_id": pedido.exame_id, "doenca": pedido.doenca, "gene": pedido.gene, "mudanca": pedido.mudanca,
            "classe_ia": pedido.classe_ia, "decisao": pedido.decisao, "classe_final": pedido.classe_final,
            "conclusao": pedido.conclusao.strip(), "recomendacao": pedido.recomendacao.strip(),
            "geneticista": pedido.geneticista, "enviado_por": s["email"], "clinica_email": destino,
            "liberado": date.today().isoformat(), "lido": False, "analise": pedido.analise,
        }
        laudos.append(laudo)
        _gravar(laudos)
    return laudo


@router.get("/laudos")
def listar_laudos(request: Request) -> dict:
    s = _exigir_sessao(request, "clinica", "laboratorio")
    laudos = _ler()
    if s["tipo"] == "clinica":
        laudos = [item for item in laudos if item["clinica_email"] == s["email"]]
    return {"laudos": sorted(laudos, key=lambda item: item["id"], reverse=True)}


@router.post("/laudos/{laudo_id}/lido")
def marcar_lido(laudo_id: str, request: Request) -> dict:
    s = _exigir_sessao(request, "clinica")
    with _trava:
        laudos = _ler()
        laudo = next((item for item in laudos if item["id"] == laudo_id and item["clinica_email"] == s["email"]), None)
        if not laudo:
            raise HTTPException(status_code=404, detail="Laudo não encontrado.")
        laudo["lido"] = True
        _gravar(laudos)
    return {"ok": True}
