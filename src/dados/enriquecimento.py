"""Enriquecimento de features MODY com contagens alélicas de fontes externas.

Fontes:
- gnomAD v4: ac_total, an_total (coluna variant_id no formato chr-pos-ref-alt).
- ABraOM: Allele_ALT_count (ac_abraom), Allele_number (an_abraom);
  variant_id construído a partir de Chr-Start-Ref-Alt.

Os arquivos brutos ficam em data/raw/ ou nos caminhos definidos por
MODY_GNOMAD_TSV e MODY_ABRAOM_TSV. Nunca são versionados.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
import warnings

import pandas as pd
import pyarrow as pa
import pyarrow.csv as pa_csv


REPO_ROOT = Path(__file__).resolve().parents[2]
GNOMAD_PATH = Path(
    os.environ.get("MODY_GNOMAD_TSV", REPO_ROOT / "data" / "raw" / "gnomad_genes.tsv")
)
ABRAOM_PATH = Path(
    os.environ.get("MODY_ABRAOM_TSV", REPO_ROOT / "data" / "raw" / "abraom_genes.tsv")
)


def _ler_gnomad(caminho: Path) -> pa.Table:
    """Lê contagens alélicas do gnomAD a partir do TSV da equipe."""
    tabela = pa_csv.read_csv(
        caminho,
        parse_options=pa_csv.ParseOptions(delimiter="\t"),
        convert_options=pa_csv.ConvertOptions(
            include_columns=["variant_id", "ac_total", "an_total"],
            strings_can_be_null=True,
        ),
    )
    return tabela.rename_columns(["variante_id", "ac_gnomad", "an_gnomad"])


def _ler_abraom(caminho: Path) -> pa.Table:
    """Lê contagens alélicas do ABraOM e constrói variante_id."""
    df = pd.read_csv(
        caminho,
        sep="\t",
        usecols=["Chr", "Start", "Ref", "Alt", "Allele_ALT_count", "Allele_number"],
        dtype={"Chr": str, "Start": str, "Ref": str, "Alt": str},
    )
    df["variante_id"] = df["Chr"] + "-" + df["Start"] + "-" + df["Ref"] + "-" + df["Alt"]
    df = df[["variante_id", "Allele_ALT_count", "Allele_number"]].rename(
        columns={"Allele_ALT_count": "ac_abraom", "Allele_number": "an_abraom"}
    )
    return pa.Table.from_pandas(df, preserve_index=False)


def enriquecer_contagens(
    tabela: pa.Table,
    gnomad_path: Path | None = None,
    abraom_path: Path | None = None,
) -> pa.Table:
    """Adiciona ac/an do gnomAD e ABraOM via left join por variante_id.

    Args:
        tabela: tabela de features (deve conter coluna 'variante_id').
        gnomad_path: caminho para o TSV do gnomAD.
        abraom_path: caminho para o TSV do ABraOM.

    Returns:
        Tabela com colunas ac_gnomad, an_gnomad, ac_abraom, an_abraom preenchidas
        quando houver correspondência; nulas caso contrário.
    """
    gnomad_path = gnomad_path or GNOMAD_PATH
    abraom_path = abraom_path or ABRAOM_PATH

    if gnomad_path.exists():
        gnomad = _agregar_contagens(_ler_gnomad(gnomad_path), "ac_gnomad", "an_gnomad")
        tabela = _left_join(tabela, gnomad, ["variante_id"], ["ac_gnomad", "an_gnomad"])
    else:
        warnings.warn(
            f"gnomAD não encontrado ({gnomad_path}); contagens existentes serão preservadas.",
            stacklevel=2,
        )
        tabela = _garantir_nulos(tabela, ["ac_gnomad", "an_gnomad"])

    if abraom_path.exists():
        abraom = _agregar_contagens(_ler_abraom(abraom_path), "ac_abraom", "an_abraom")
        tabela = _left_join(tabela, abraom, ["variante_id"], ["ac_abraom", "an_abraom"])
    else:
        warnings.warn(
            f"ABraOM não encontrado ({abraom_path}); contagens existentes serão preservadas.",
            stacklevel=2,
        )
        tabela = _garantir_nulos(tabela, ["ac_abraom", "an_abraom"])
    return tabela


def _garantir_nulos(tabela: pa.Table, colunas: list[str]) -> pa.Table:
    """Mantém colunas já existentes e cria colunas int64 nulas quando faltarem."""
    for coluna in colunas:
        if coluna not in tabela.column_names:
            tabela = tabela.append_column(
                coluna, pa.nulls(tabela.num_rows, type=pa.int64())
            )
    return tabela


def _agregar_contagens(tabela: pa.Table, col_ac: str, col_an: str) -> pa.Table:
    """Soma AC e pega o máximo de AN quando há variant_id duplicado."""
    df = tabela.to_pandas()
    agregado = df.groupby("variante_id", as_index=False).agg({
        col_ac: "sum",
        col_an: "max",
    })
    return pa.Table.from_pandas(agregado, preserve_index=False)


def _left_join(
    esquerda: pa.Table,
    direita: pa.Table,
    chaves: list[str],
    colunas: list[str],
) -> pa.Table:
    """Left join simples mantendo a ordem da tabela da esquerda."""
    # Construir índice da direita
    direita_dict: dict[str, dict[str, Any]] = {}
    for linha in direita.to_pylist():
        chave = tuple(linha[k] for k in chaves)
        direita_dict[chave] = {c: linha[c] for c in colunas}

    resultado = {c: [] for c in colunas}
    for linha in esquerda.select(chaves).to_pylist():
        chave = tuple(linha[k] for k in chaves)
        match = direita_dict.get(chave)
        for c in colunas:
            resultado[c].append(match[c] if match else None)

    for c in colunas:
        esquerda = esquerda.append_column(c, pa.array(resultado[c], pa.int64()))
    return esquerda
