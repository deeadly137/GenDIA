"""Fila de VUS para revisão humana.

Escopo: variantes da base ainda sem classificação definitiva — ``rotulo``
vazio (sem rótulo de treino) e classe ClinVar indicando incerteza
("Uncertain significance*" ou "Conflicting*"). Variantes benignas/patogênicas
já classificadas e "risk allele" isolados ficam fora.

Motor: usa ``src.modelo.motor.avaliar_lote`` (lote em DataFrame, contrato da
Alane) quando disponível — migração automática, sem reiniciar a aplicação.
Sem o motor, pontua com o fallback interno, sempre identificado.

Ordenação: ``prioridade_reanalise`` decrescente (0 = benigna, sem urgência;
100 = máxima urgência de reanálise). Empates por ``am_score`` (AlphaMissense)
decrescente, com nulos por último; depois por gene, mudança e variante_id
(ordem determinística).

Tempo: ``tempo_total_ms`` mede a avaliação do lote + a ordenação de cada
chamada; a carga da tabela em memória acontece uma única vez (cache do módulo
``dados``).
"""
from __future__ import annotations

import importlib
import time

from .adaptador import FONTE_FALLBACK
from .dados import tabela
from .modelo_fallback import prever_fallback

FONTE_MOTOR = "src.modelo.motor"

ESCOPO_DESCRICAO = (
    "VUS/conflitantes sem rótulo: rotulo vazio e classe ClinVar "
    "'Uncertain significance*' ou 'Conflicting*'"
)
ORDENACAO_DESCRICAO = (
    "prioridade_reanalise decrescente; empates por am_score decrescente "
    "(nulos por último); depois gene, mudanca e variante_id "
    "(ordem determinística)"
)


def _am_score(linha: dict) -> float | None:
    """AlphaMissense da linha; None quando ausente ou não numérico."""
    valor = linha.get("am_score")
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return None
    return None if numero != numero else numero  # descarta NaN


def eh_vus(linha: dict) -> bool:
    rotulo = str(linha.get("rotulo") or "").strip()
    clinvar = str(linha.get("classe_clinvar") or "").strip().lower()
    return (
        rotulo == ""
        and ("uncertain significance" in clinvar or "conflicting" in clinvar)
    )


def _linhas_vus() -> list[dict]:
    return [
        linha
        for candidatas in tabela().values()
        for linha in candidatas
        if eh_vus(linha)
    ]


def _importar_motor():
    """Devolve o módulo src.modelo.motor quando disponível."""
    try:
        return importlib.import_module("src.modelo.motor")
    except Exception:
        return None


def _avaliar_com_motor(modulo, linhas: list[dict]) -> list[dict]:
    """Roda avaliar_lote (DataFrame) e devolve registros alinhados às linhas."""
    import pandas as pd

    df = pd.DataFrame(linhas)
    resultados_df, _tempo_interno = modulo.avaliar_lote(df)
    registros = resultados_df.to_dict("records")
    if len(registros) != len(linhas):
        raise RuntimeError(
            f"avaliar_lote devolveu {len(registros)} resultados para "
            f"{len(linhas)} variantes"
        )
    return registros


def _item(linha: dict, classe: str, pontos, escore: float,
          prioridade: int, mudou: bool) -> dict:
    return {
        "variante_id": str(linha.get("variante_id") or ""),
        "gene": str(linha.get("gene") or "").strip().upper(),
        "mudanca": str(linha.get("mudanca_proteina") or "").strip(),
        "classe": classe,
        "pontos": pontos,
        "escore": escore,
        "am_score": _am_score(linha),
        "prioridade_reanalise": prioridade,
        "mudou_com_abraom": mudou,
    }


def montar_fila(limite: int | None = None) -> dict:
    """Avalia todas as VUS, mede o tempo e devolve a fila ordenada."""
    linhas = _linhas_vus()

    inicio = time.perf_counter()
    modulo = _importar_motor()
    if modulo is not None:
        registros = _avaliar_com_motor(modulo, linhas)
        fonte_modelo = FONTE_MOTOR
        itens = [
            _item(
                linha,
                classe=str(registro.get("classe_sugerida") or "vus_mantida"),
                pontos=registro.get("pontos"),
                escore=modulo.normalizar(registro.get("pontos") or 0),
                prioridade=int(registro.get("prioridade_reanalise") or 0),
                mudou=bool(registro.get("mudou_com_abraom")),
            )
            for linha, registro in zip(linhas, registros)
        ]
    else:
        itens = []
        for linha in linhas:
            resultado = prever_fallback(linha)
            itens.append(
                _item(
                    linha,
                    classe=resultado["classe"],
                    pontos=resultado["pontos"],
                    escore=resultado["escore"],
                    prioridade=resultado["prioridade_reanalise"],
                    mudou=resultado["mudou_com_abraom"],
                )
            )
        fonte_modelo = FONTE_FALLBACK
    itens.sort(
        key=lambda item: (
            -item["prioridade_reanalise"],
            item["am_score"] is None,
            -(item["am_score"] or 0.0),
            item["gene"],
            item["mudanca"],
            item["variante_id"],
        )
    )
    duracao_ms = (time.perf_counter() - inicio) * 1000.0

    n_variantes = len(itens)
    for posicao, item in enumerate(itens, start=1):
        item["posicao"] = posicao
    if limite is not None:
        itens = itens[:limite]

    return {
        "fonte_modelo": fonte_modelo,
        "escopo": ESCOPO_DESCRICAO,
        "n_variantes": n_variantes,
        "itens_retornados": len(itens),
        "ordenacao": ORDENACAO_DESCRICAO,
        "tempo_total_ms": round(duracao_ms, 3),
        "tempo_medio_por_variante_ms": round(duracao_ms / n_variantes, 6) if n_variantes else 0.0,
        "fila": itens,
    }
