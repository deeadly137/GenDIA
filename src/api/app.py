"""API MODY — FastAPI (porta 8000).

Endpoints:
- POST /api/analisar  {"gene": "GCK", "mudanca": "p.Arg43His"}
- GET  /api/exemplos  (lê exemplos/casos.json; fallback seguro interno)
- GET  /api/metricas  (métricas reais quando existirem; nunca inventa valores)

Serve web/dist como estático quando existir (frontend da Laura).
"""
from __future__ import annotations

import json
import os

from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal, Optional

from .adaptador import analisar as analisar_modelo
from .dados import (
    ARQ_TSV,
    GENES_MODY,
    RAIZ,
    VarianteAmbiguaError,
    localizar,
    normalizar_mudanca,
    para_float,
)
from src.dados.escopo import mudanca_missense
from .resumo import CONDUCTA_SEGURA, gerar_resumo

ARQ_EXEMPLOS = os.path.join(RAIZ, "exemplos", "casos.json")
CAMINHOS_METRICAS = [
    os.path.join(RAIZ, "src", "modelo", "metricas.json"),
    os.path.join(RAIZ, "data", "metricas.json"),
    os.path.join(RAIZ, "metricas.json"),
]

# Exemplos internos de emergência: variantes REAIS conferidas em data/features_mody.tsv.
EXEMPLOS_FALLBACK = [
    {
        "gene": "GCK",
        "mudanca": "p.Ala454Glu",
        "descricao": "GCK com AlphaMissense 0,99 — caminho 'provavelmente patogênica'.",
    },
    {
        "gene": "ABCC8",
        "mudanca": "p.Ala1369Ser",
        "descricao": "Muito frequente no gnomAD (64,7%) — caminho 'provavelmente benigna'.",
    },
    {
        "gene": "ABCC8",
        "mudanca": "p.Val1572Ile",
        "descricao": "Presente no ABraOM (4,5% dos brasileiros) — mostra o efeito do filtro brasileiro.",
    },
]


class PedidoAnalisar(BaseModel):
    gene: str = Field(..., examples=["GCK"])
    mudanca: str = Field(..., examples=["p.Arg43His"])
    variante_id: Optional[str] = Field(default=None, examples=["7-44152077-C-T"])


class Fator(BaseModel):
    nome: str
    efeito: float | str


class RespostaAnalisar(BaseModel):
    prob_patogenica: float
    classe: Literal["provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"]
    sem_abraom: float
    com_abraom: float
    fatores: list[Fator]
    resumo_medico: str
    conduta_segura: str
    fonte_resumo: Literal["gemini", "texto_pronto"]


app = FastAPI(
    title="API MODY",
    description="Triagem de variantes em genes de MODY com filtro populacional brasileiro (ABraOM).",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # MVP local: o frontend da Laura roda em outra porta no dev
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/analisar", response_model=RespostaAnalisar)
def analisar(pedido: PedidoAnalisar, response: Response) -> RespostaAnalisar:
    gene = pedido.gene.strip().upper()
    if gene not in GENES_MODY:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Gene '{gene}' não faz parte da base local "
                f"({', '.join(sorted(GENES_MODY))})."
            ),
        )
    mudanca = normalizar_mudanca(pedido.mudanca)
    if not mudanca_missense(mudanca):
        raise HTTPException(
            status_code=422,
            detail="Informe uma substituição missense no formato p.Arg43His; stop-gain, start-loss e stop-loss estão fora do escopo.",
        )
    try:
        linha = localizar(gene, mudanca, pedido.variante_id)
    except VarianteAmbiguaError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if linha is None:
        mudanca = pedido.mudanca.strip()
        raise HTTPException(
            status_code=404,
            detail=f"Variante {gene} {mudanca} não encontrada na base local ({ARQ_TSV}).",
        )

    resultado = analisar_modelo(linha)
    response.headers["X-Mody-Modelo"] = resultado["fonte_modelo"]

    af_abraom = para_float(linha.get("af_abraom"))
    resumo, fonte_resumo = gerar_resumo(
        gene=gene,
        mudanca=linha.get("mudanca_proteina", pedido.mudanca.strip()),
        prob=resultado["prob_patogenica"],
        classe=resultado["classe"],
        fatores=resultado["fatores"],
        af_abraom=af_abraom,
    )
    return RespostaAnalisar(
        prob_patogenica=resultado["prob_patogenica"],
        classe=resultado["classe"],
        sem_abraom=resultado["sem_abraom"],
        com_abraom=resultado["com_abraom"],
        fatores=resultado["fatores"],
        resumo_medico=resumo,
        conduta_segura=CONDUCTA_SEGURA,
        fonte_resumo=fonte_resumo,
    )


def _normalizar_exemplos(casos: list) -> list:
    """Expõe o campo `mudanca` do contrato sem perder os metadados do arquivo."""
    normalizados = []
    for caso in casos:
        if isinstance(caso, dict):
            caso = dict(caso)
            if "mudanca" not in caso and "mudanca_proteina" in caso:
                caso["mudanca"] = caso["mudanca_proteina"]
        normalizados.append(caso)
    return normalizados


@app.get("/api/exemplos")
def exemplos() -> dict:
    """Lê exemplos/casos.json quando existir; fallback seguro interno caso contrário."""
    if os.path.isfile(ARQ_EXEMPLOS):
        try:
            with open(ARQ_EXEMPLOS, encoding="utf-8") as fh:
                dados = json.load(fh)
            if isinstance(dados, list):
                return {"fonte": "arquivo", "casos": _normalizar_exemplos(dados)}
            if isinstance(dados, dict):
                casos = dados.get("casos", dados)
                resposta = {k: v for k, v in dados.items() if k != "casos"}
                if isinstance(casos, list):
                    casos = _normalizar_exemplos(casos)
                resposta.update({"fonte": "arquivo", "casos": casos})
                return resposta
            return {
                "fonte": "fallback_interno",
                "casos": EXEMPLOS_FALLBACK,
                "mensagem": "exemplos/casos.json com formato inesperado; usando exemplos internos.",
            }
        except (OSError, json.JSONDecodeError) as exc:
            return {
                "fonte": "fallback_interno",
                "casos": EXEMPLOS_FALLBACK,
                "mensagem": f"Falha ao ler exemplos/casos.json ({exc!r}); usando exemplos internos.",
            }
    return {
        "fonte": "fallback_interno",
        "casos": EXEMPLOS_FALLBACK,
        "mensagem": "exemplos/casos.json ainda não existe; exemplos internos reais da base.",
    }


@app.get("/api/metricas")
def metricas() -> dict:
    """Métricas reais do modelo quando existirem; sem inventar valores."""
    for caminho in CAMINHOS_METRICAS:
        if os.path.isfile(caminho):
            try:
                with open(caminho, encoding="utf-8") as fh:
                    dados = json.load(fh)
                return {"disponivel": True, "fonte": caminho, "metricas": dados}
            except (OSError, json.JSONDecodeError) as exc:
                return {
                    "disponivel": False,
                    "mensagem": f"Arquivo de métricas '{caminho}' existe mas está ilegível: {exc!r}.",
                }
    return {
        "disponivel": False,
        "mensagem": (
            "Métricas do modelo ainda não disponíveis: nenhum arquivo metricas.json "
            "encontrado (procurado em " + ", ".join(CAMINHOS_METRICAS) + ")."
        ),
    }


@app.get("/")
def raiz() -> dict:
    return {"servico": "API MODY", "status": "ok", "docs": "/docs"}


_DIST = os.path.join(RAIZ, "web", "dist")
if os.path.isdir(_DIST):
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
