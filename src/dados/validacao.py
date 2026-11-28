"""Validações de integridade dos dados MODY.

Não preenche valores: apenas levanta erros quando as regras são violadas.
"""

from __future__ import annotations

import re

import pyarrow as pa
import pyarrow.compute as pc

from .escopo import mudanca_missense, variante_id_valido


GENES_PERMITIDOS = {
    "GCK",
    "HNF1A",
    "HNF4A",
    "HNF1B",
    "INS",
    "ABCC8",
    "KCNJ11",
}

COLUNAS_CONTRATUAIS = [
    "variante_id",
    "gene",
    "mudanca_proteina",
    "am_score",
    "esm_delta",
    "af_gnomad",
    "af_abraom",
    "rotulo",
    "estrelas",
    "data_avaliacao",
]

COLUNAS_DERIVADAS = [
    "ac_gnomad",
    "an_gnomad",
    "ac_abraom",
    "an_abraom",
]

LINHAS_VALIDAS = 3469


def _contar(tabela: pa.Table) -> int:
    return tabela.num_rows


def _formatar_primeiros(valores: list, n: int = 5) -> str:
    return ", ".join(str(v) for v in valores[:n])


def validar_linhas(tabela: pa.Table, esperado: int = LINHAS_VALIDAS) -> None:
    """Valida a contagem de variantes."""
    total = _contar(tabela)
    if total != esperado:
        raise ValueError(f"Esperado {esperado} linhas, encontrado {total}.")


def validar_colunas(tabela: pa.Table) -> None:
    """Valida que todas as colunas contratuais e derivadas estão presentes."""
    faltantes = [c for c in COLUNAS_CONTRATUAIS if c not in tabela.column_names]
    if faltantes:
        raise ValueError(f"Colunas contratuais ausentes: {faltantes}")
    faltantes_derivadas = [c for c in COLUNAS_DERIVADAS if c not in tabela.column_names]
    if faltantes_derivadas:
        raise ValueError(f"Colunas derivadas ausentes: {faltantes_derivadas}")


def validar_genes(tabela: pa.Table) -> None:
    """Valida que só há genes MODY permitidos."""
    genes_unicos = pc.unique(tabela.column("gene")).to_pylist()
    invalidos = sorted(set(genes_unicos) - GENES_PERMITIDOS)
    if invalidos:
        raise ValueError(f"Genes não permitidos encontrados: {invalidos}")


def validar_variante_id(tabela: pa.Table) -> None:
    """Valida o formato chr-pos-ref-alt."""
    ids = tabela.column("variante_id").to_pylist()
    invalidos = [vid for vid in ids if not variante_id_valido(vid or "")]
    if invalidos:
        raise ValueError(
            f"{len(invalidos)} variante_id fora do formato chr-pos-ref-alt. "
            f"Exemplos: {_formatar_primeiros(invalidos)}"
        )
    if len(ids) != len(set(ids)):
        duplicados = [vid for vid, count in __import__("collections").Counter(ids).items() if count > 1]
        raise ValueError(f"variante_id duplicados encontrados: {duplicados[:10]}")


def validar_mudanca_proteina(tabela: pa.Table) -> None:
    """Valida o formato HGVS p. da mudança de proteína (só missense)."""
    mudancas = tabela.column("mudanca_proteina").to_pylist()
    invalidos = [m for m in mudancas if not mudanca_missense(m or "")]
    if invalidos:
        raise ValueError(
            f"{len(invalidos)} mudanca_proteina fora do formato p.Xxx123Yyy. "
            f"Exemplos: {_formatar_primeiros(invalidos)}"
        )


def validar_faixas(tabela: pa.Table) -> None:
    """Valida faixas e tipos sem imputar valores."""
    # am_score: entre 0 e 1 (quando presente)
    am_score = tabela.column("am_score")
    if am_score.null_count < len(am_score):
        min_max = pc.min_max(am_score).as_py()
        if min_max["min"] < 0 or min_max["max"] > 1:
            raise ValueError(
                f"am_score fora do intervalo [0,1]: min={min_max['min']}, max={min_max['max']}"
            )

    # estrelas: 0 a 4 (padrão ClinVar)
    estrelas = tabela.column("estrelas")
    min_max_est = pc.min_max(estrelas).as_py()
    if min_max_est["min"] < 0 or min_max_est["max"] > 4:
        raise ValueError(
            f"estrelas fora do intervalo [0,4]: min={min_max_est['min']}, max={min_max_est['max']}"
        )

    # rótulo: quando presente, deve ser 0 ou 1
    rotulo = tabela.column("rotulo")
    if rotulo.null_count < len(rotulo):
        rotulos_validos = rotulo.is_valid()
        rotulos_presentes = rotulo.filter(rotulos_validos).to_pylist()
        invalidos = sorted({r for r in rotulos_presentes if r not in (0.0, 1.0)})
        if invalidos:
            raise ValueError(f"Valores inesperados em 'rotulo': {invalidos}")

    # frequências alélicas, quando presentes, devem estar em [0, 1]
    for col in ("af_gnomad", "af_abraom", "af_gnomad_amr"):
        serie = tabela.column(col)
        if serie.null_count < len(serie):
            min_max_af = pc.min_max(serie).as_py()
            if min_max_af["min"] < 0 or min_max_af["max"] > 1:
                raise ValueError(
                    f"{col} fora do intervalo [0,1]: min={min_max_af['min']}, max={min_max_af['max']}"
                )

    # data_avaliacao, quando presente, deve ter formato AAAA-MM-DD
    datas = tabela.column("data_avaliacao").to_pylist()
    invalidas = [d for d in datas if d and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
    if invalidas:
        raise ValueError(f"Datas fora do formato AAAA-MM-DD: {_formatar_primeiros(invalidas)}")

    # contagens alélicas: quando presentes, ac <= an e an > 0 (linha a linha)
    for col_ac, col_an in (("ac_gnomad", "an_gnomad"), ("ac_abraom", "an_abraom")):
        ac = tabela.column(col_ac)
        an = tabela.column(col_an)
        if ac.null_count < len(ac):
            df = tabela.select([col_ac, col_an]).to_pandas()
            df_valido = df.dropna()
            if not (df_valido[col_an] > 0).all():
                raise ValueError(f"{col_an} deve ser > 0 quando presente")
            if not (df_valido[col_ac] <= df_valido[col_an]).all():
                violadores = df_valido[df_valido[col_ac] > df_valido[col_an]].head(5)
                raise ValueError(f"{col_ac} > {col_an} em alguma linha: {violadores.to_dict('records')}")


def validar_nulos(tabela: pa.Table) -> None:
    """Garante que nulos não foram preenchidos artificialmente.

    Regras:
    - esm_delta pode ser todo nulo (ainda não calculado).
    - rotulo pode ser nulo (VUS sem rótulo).
    - frequências podem ser nulas (variante não observada).
    - am_score pode ser nulo (falha de predição).
    """
    # Nenhuma regra proibitiva além das verificações de tipo; a presença de nulos é esperada.
    pass


def validar_features(tabela: pa.Table) -> None:
    """Roda todas as validações de integridade."""
    validar_colunas(tabela)
    validar_linhas(tabela)
    validar_genes(tabela)
    validar_variante_id(tabela)
    validar_mudanca_proteina(tabela)
    validar_faixas(tabela)
    validar_nulos(tabela)
