"""API MODY — FastAPI (porta 8000).

Endpoints:
- POST /api/analisar  {"gene": "GCK", "mudanca": "p.Arg43His"}
- GET  /api/exemplos  (lê exemplos/casos.json; fallback seguro interno)
- GET  /api/metricas  (métricas reais quando existirem; nunca inventa valores)
- GET  /api/fila      (VUS ordenadas por prioridade_reanalise, com tempo medido)

Serve web/dist (documentado) ou frontend/dist como estático, sem duplicar
frontend: o primeiro que existir.
"""
from __future__ import annotations

import json
import os

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal, Optional

from .adaptador import analisar as analisar_modelo
from .dados import (
    GENES_MODY,
    RAIZ,
    VarianteAmbiguaError,
    localizar,
    normalizar_mudanca,
    para_float,
)
from .auth import exigir, router as router_auth
from .laudos import router as router_laudos
from .fila import montar_fila
from src.dados.escopo import mudanca_missense
from .resumo import CONDUCTA_SEGURA, gerar_resumo

ARQ_EXEMPLOS = os.path.join(RAIZ, "exemplos", "casos.json")
CAMINHOS_METRICAS = [
    os.path.join(RAIZ, "src", "modelo", "metricas.json"),
    os.path.join(RAIZ, "data", "metricas.json"),
    os.path.join(RAIZ, "metricas.json"),
]


def _relativo(caminho: str) -> str:
    """Caminho relativo à raiz do repositório, sem expor pastas da máquina."""
    return os.path.relpath(caminho, RAIZ).replace(os.sep, "/")

# Exemplos internos de emergência: variantes REAIS conferidas em data/features_mody.tsv.
EXEMPLOS_FALLBACK = [
    {
        "gene": "GCK",
        "mudanca": "p.Ala454Glu",
        "descricao": "AlphaMissense 0,99 (PP3 forte) e rara no gnomAD: pontuação alta de suspeita, mas segue VUS sem evidência clínica.",
    },
    {
        "gene": "ABCC8",
        "mudanca": "p.Ala1369Ser",
        "descricao": "Muito frequente no gnomAD (64,7%): BA1, provavelmente benigna.",
    },
    {
        "gene": "HNF1B",
        "mudanca": "p.Ala531Pro",
        "descricao": "Sem ABraOM fica VUS; com o filtro brasileiro (BA1 no ABraOM) vira provavelmente benigna.",
    },
]


class PedidoAnalisar(BaseModel):
    gene: str = Field(..., examples=["GCK"])
    mudanca: str = Field(..., examples=["p.Arg43His"])
    variante_id: Optional[str] = Field(default=None, examples=["7-44152077-C-T"])


class Fator(BaseModel):
    nome: str
    efeito: float | str


class Criterio(BaseModel):
    codigo: str
    forca: int
    motivo: str


class RespostaAnalisar(BaseModel):
    classe: Literal["provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"]
    criterios: list[Criterio]
    pontos: Optional[int]
    escore: float
    escala: str
    sem_abraom: float
    com_abraom: float
    prioridade_reanalise: int
    mudou_com_abraom: bool
    relatorio_geneticista: str
    relatorio_medico: str
    fonte_relatorio: Literal["gemini", "devin", "texto_pronto"]
    # Compatibilidade com a tela atual (Laura): campos antigos preservados.
    # prob_patogenica fica opcional (null) porque o escore do motor não é
    # probabilidade calibrada.
    prob_patogenica: Optional[float] = None
    fatores: list[Fator]
    resumo_medico: str
    conduta_segura: str
    fonte_resumo: str


class ItemFila(BaseModel):
    posicao: int
    variante_id: str
    gene: str
    mudanca: str
    classe: Literal["provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"]
    pontos: Optional[int]
    escore: float
    am_score: Optional[float]
    prioridade_reanalise: int
    mudou_com_abraom: bool


class RespostaFila(BaseModel):
    fonte_modelo: str
    escopo: str
    n_variantes: int
    itens_retornados: int
    ordenacao: str
    tempo_total_ms: float
    tempo_medio_por_variante_ms: float
    fila: list[ItemFila]


app = FastAPI(
    title="API MODY",
    description="Triagem de variantes em genes de MODY com filtro populacional brasileiro (ABraOM).",
    version="0.2.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # MVP local: o frontend da Laura roda em outra porta no dev
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router_auth)
app.include_router(router_laudos)


def _relatorio_geneticista(gene: str, mudanca: str, resultado: dict) -> str:
    """Relatório técnico (para o geneticista), auditável pelos critérios."""
    criterios_txt = "; ".join(
        f"{c['codigo']} ({c['forca']:+d}): {c['motivo']}" for c in resultado["criterios"]
    ) or "nenhum critério aplicado"
    pontos = resultado.get("pontos")
    pontos_txt = f"{pontos:+d}" if isinstance(pontos, int) else "n/d"
    classe_sem = resultado.get("classe_sem_abraom")
    if resultado["mudou_com_abraom"]:
        efeito = (
            "mudou a classe sugerida"
            if classe_sem and classe_sem != resultado["classe"]
            else "mudou os pontos (classe mantida)"
        )
    else:
        efeito = "não mudou a conclusão"
    comparacao = f"escore {resultado['sem_abraom']:.2f}"
    if classe_sem:
        comparacao += f" (classe {classe_sem})"
    return (
        f"Triagem ACMG/AMP de apoio (não é laudo) — {gene} {mudanca}. "
        f"Fonte do motor: {resultado['fonte_modelo']}. "
        f"Classe sugerida: {resultado['classe']}. "
        f"Pontos: {pontos_txt}; escore {resultado['escore']:.2f} "
        f"({resultado['escala']}). "
        f"Sem ABraOM: {comparacao}; com ABraOM: escore {resultado['com_abraom']:.2f} "
        f"— o filtro brasileiro {efeito}. "
        f"Prioridade de reanálise: {resultado['prioridade_reanalise']}/100. "
        f"Critérios: {criterios_txt}."
    )


@app.post("/api/analisar", response_model=RespostaAnalisar, dependencies=[Depends(exigir("laboratorio"))])
def analisar(pedido: PedidoAnalisar, response: Response) -> RespostaAnalisar:
    gene = pedido.gene.strip().upper()
    if not gene:
        raise HTTPException(status_code=422, detail="Informe o gene (ex.: GCK).")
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
        mudanca_pedida = pedido.mudanca.strip()
        raise HTTPException(
            status_code=404,
            detail=f"Variante {gene} {mudanca_pedida} não encontrada na base local de variantes MODY.",
        )

    resultado = analisar_modelo(linha)
    response.headers["X-Mody-Modelo"] = resultado["fonte_modelo"]

    mudanca_linha = str(linha.get("mudanca_proteina") or mudanca).strip()
    af_abraom = para_float(linha.get("af_abraom"))
    relatorio_medico, fonte_relatorio = gerar_resumo(
        gene=gene,
        mudanca=mudanca_linha,
        escore=resultado["escore"],
        escala=resultado["escala"],
        classe=resultado["classe"],
        fatores=resultado["fatores"],
        af_abraom=af_abraom,
    )
    return RespostaAnalisar(
        classe=resultado["classe"],
        criterios=resultado["criterios"],
        pontos=resultado.get("pontos"),
        escore=resultado["escore"],
        escala=resultado["escala"],
        sem_abraom=resultado["sem_abraom"],
        com_abraom=resultado["com_abraom"],
        prioridade_reanalise=resultado["prioridade_reanalise"],
        mudou_com_abraom=resultado["mudou_com_abraom"],
        relatorio_geneticista=_relatorio_geneticista(gene, mudanca_linha, resultado),
        relatorio_medico=relatorio_medico,
        fonte_relatorio=fonte_relatorio,
        prob_patogenica=None,  # escore não é probabilidade; campo opcional preservado
        fatores=resultado["fatores"],
        resumo_medico=relatorio_medico,
        conduta_segura=CONDUCTA_SEGURA,
        fonte_resumo=fonte_relatorio,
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


def _aquecer_dia() -> None:
    """Prepara o resumo da DIA dos primeiros casos de exemplo, para a demo responder na hora."""
    limite = int(os.environ.get("MODY_DIA_AQUECER_CASOS", "3"))  # cada caso custa uma chamada
    for caso in exemplos().get("casos", [])[:limite]:
        try:
            analisar(
                PedidoAnalisar(
                    gene=caso.get("gene", ""),
                    mudanca=caso.get("mudanca") or caso.get("mudanca_proteina", ""),
                    variante_id=caso.get("variante_id"),
                ),
                Response(),
            )
        except Exception as exc:  # um caso com problema não impede os demais
            print(f"[dia] aquecimento ignorou {caso.get('gene')} {caso.get('mudanca')}: {exc!r}")


@app.on_event("startup")
def _iniciar_aquecimento_dia() -> None:
    from .resumo import _gemini_ativo

    if _gemini_ativo() and os.environ.get("MODY_GEMINI_AQUECER", "1") != "0":
        import threading

        threading.Thread(target=_aquecer_dia, name="aquecer-dia", daemon=True).start()


@app.get("/api/exemplos", dependencies=[Depends(exigir("laboratorio"))])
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
                return {"disponivel": True, "fonte": _relativo(caminho), "metricas": dados}
            except (OSError, json.JSONDecodeError) as exc:
                return {
                    "disponivel": False,
                    "mensagem": f"Arquivo de métricas '{_relativo(caminho)}' existe mas está ilegível: {exc!r}.",
                }
    return {
        "disponivel": False,
        "mensagem": (
            "Métricas do modelo ainda não disponíveis: nenhum arquivo metricas.json "
            "encontrado (procurado em " + ", ".join(_relativo(c) for c in CAMINHOS_METRICAS) + ")."
        ),
    }


@app.get("/api/fila", response_model=RespostaFila, dependencies=[Depends(exigir("laboratorio"))])
def fila(
    response: Response,
    limite: int | None = Query(
        default=None, ge=1,
        description="Máximo de itens retornados; sem limite, devolve a fila inteira.",
    ),
) -> RespostaFila:
    """Fila de VUS/conflitantes ordenada por prioridade_reanalise.

    Usa ``avaliar_lote`` do motor real (``src.modelo.motor``) quando
    disponível; sem o motor, o fallback interno pontua a fila. A origem vem
    no corpo (``fonte_modelo``) e no cabeçalho ``X-Mody-Modelo``; a migração
    para o motor é automática, sem reiniciar a aplicação.
    """
    resultado = montar_fila(limite)
    response.headers["X-Mody-Modelo"] = resultado["fonte_modelo"]
    return RespostaFila(**resultado)


# Frontend (Laura): serve o primeiro que existir, sem duplicar arquivos.
# web/dist é o caminho documentado e tem prioridade; frontend/dist é a
# convenção Vite da interface em desenvolvimento. A detecção vem antes da
# rota "/" para que o index.html do SPA não seja sombreado pelo JSON de
# status; as rotas /api/* são registradas antes e sempre vencem o mount.
_PASTAS_FRONTEND = [
    os.path.join(RAIZ, "web", "dist"),
    os.path.join(RAIZ, "frontend", "dist"),
]
_DIST = next((pasta for pasta in _PASTAS_FRONTEND if os.path.isdir(pasta)), None)

if _DIST is not None:
    # Com interface construída, "/" entrega o index.html do SPA.
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
else:
    @app.get("/")
    def raiz() -> dict:
        return {"servico": "API MODY", "status": "ok", "docs": "/docs"}
