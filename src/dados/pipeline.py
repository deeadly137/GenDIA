"""Pipeline de conversão TSV -> Parquet para features MODY.

Responsabilidades:
- Ler data/features_mody.tsv (GRCh38, separado por tabulação).
- Preservar as colunas contratuais e auxiliares sem inventar valores.
- Escrever data/features.parquet tipado e reproduzível.
- Registrar metadados de rastreabilidade no schema do Parquet.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.csv as pa_csv
import pyarrow.parquet as pq

from .enriquecimento import enriquecer_contagens
from .escopo import motivo_exclusao, mudanca_missense, variante_id_valido


# Diretórios relativos à raiz do repositório
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
TSV_PATH = DATA_DIR / "features_mody.tsv"
PARQUET_PATH = DATA_DIR / "features.parquet"
QUARENTENA_PATH = DATA_DIR / "quarentena.tsv"

# Colunas contratuais obrigatórias (não podem ser removidas/renomeadas)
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

# Colunas auxiliares presentes no TSV
COLUNAS_AUXILIARES = [
    "classe_clinvar",
    "af_gnomad_amr",
    "clinvar_variation_id",
]

# Colunas derivadas de bases externas (quando disponíveis)
COLUNAS_DERIVADAS = [
    "ac_gnomad",
    "an_gnomad",
    "ac_abraom",
    "an_abraom",
]

COLUNAS_ESPERADAS = COLUNAS_CONTRATUAIS + COLUNAS_AUXILIARES
COLUNAS_PARQUET = COLUNAS_CONTRATUAIS + COLUNAS_AUXILIARES + COLUNAS_DERIVADAS

GENES_PERMITIDOS = {
    "GCK",
    "HNF1A",
    "HNF4A",
    "HNF1B",
    "INS",
    "ABCC8",
    "KCNJ11",
}

# Tipos do Parquet preservam nulos de forma explícita
PARQUET_SCHEMA = pa.schema(
    [
        pa.field("variante_id", pa.string(), nullable=False),
        pa.field("gene", pa.string(), nullable=False),
        pa.field("mudanca_proteina", pa.string(), nullable=False),
        pa.field("am_score", pa.float64(), nullable=True),
        pa.field("esm_delta", pa.float64(), nullable=True),
        pa.field("af_gnomad", pa.float64(), nullable=True),
        pa.field("af_abraom", pa.float64(), nullable=True),
        pa.field("rotulo", pa.float64(), nullable=True),
        pa.field("estrelas", pa.int64(), nullable=False),
        pa.field("data_avaliacao", pa.string(), nullable=True),
        pa.field("classe_clinvar", pa.string(), nullable=False),
        pa.field("af_gnomad_amr", pa.float64(), nullable=True),
        pa.field("clinvar_variation_id", pa.int64(), nullable=False),
        pa.field("ac_gnomad", pa.int64(), nullable=True),
        pa.field("an_gnomad", pa.int64(), nullable=True),
        pa.field("ac_abraom", pa.int64(), nullable=True),
        pa.field("an_abraom", pa.int64(), nullable=True),
    ]
)


LINHAS_ORIGEM = 3829
LINHAS_MISSENSE = 3470
LINHAS_VALIDAS = 3469


def ler_tsv(caminho: Path) -> pa.Table:
    """Lê o TSV usando pyarrow, forçando o schema esperado."""
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo de entrada não encontrado: {caminho}")

    # read_csv do pyarrow trata strings de forma previsível e mantém nulos vazios
    tabela = pa_csv.read_csv(
        caminho,
        read_options=pa_csv.ReadOptions(
            use_threads=True,
            autogenerate_column_names=False,
        ),
        parse_options=pa_csv.ParseOptions(
            delimiter="\t",
            quote_char=False,
            ignore_empty_lines=True,
        ),
        convert_options=pa_csv.ConvertOptions(
            include_columns=COLUNAS_ESPERADAS,
            strings_can_be_null=True,
            auto_dict_encode=False,
        ),
    )
    return tabela


def _normalizar_colunas(tabela: pa.Table) -> pa.Table:
    """Garante ordem e schema final sem transformar valores."""
    colunas_atuais = set(tabela.column_names)
    faltantes = set(COLUNAS_ESPERADAS) - colunas_atuais
    if faltantes:
        raise ValueError(f"Colunas ausentes no TSV: {sorted(faltantes)}")

    extras = colunas_atuais - set(COLUNAS_ESPERADAS)
    if extras:
        tabela = tabela.drop(list(extras))

    # Reordenar colunas conhecidas do TSV
    tabela = tabela.select(COLUNAS_ESPERADAS)
    # Casting seguro para o schema parcial (sem colunas derivadas)
    schema_parcial = pa.schema([
        PARQUET_SCHEMA.field(c) for c in COLUNAS_ESPERADAS
    ])
    tabela = tabela.cast(schema_parcial)
    return tabela


def _filtrar_escopo(tabela: pa.Table, caminho_quarentena: Path) -> pa.Table:
    """Mantém missense com ID válido e preserva os demais registros em quarentena."""
    manter, remover, motivos = [], [], []
    for indice, linha in enumerate(tabela.to_pylist()):
        if not mudanca_missense(linha["mudanca_proteina"]):
            remover.append(indice)
            motivos.append(motivo_exclusao(linha["mudanca_proteina"], linha["variante_id"]))
        elif not variante_id_valido(linha["variante_id"]):
            remover.append(indice)
            motivos.append("variante_id_invalido")
        else:
            manter.append(indice)

    quarentena = tabela.take(remover).append_column("motivo", pa.array(motivos, pa.string()))
    caminho_quarentena.parent.mkdir(parents=True, exist_ok=True)
    pa_csv.write_csv(
        quarentena,
        caminho_quarentena,
        write_options=pa_csv.WriteOptions(delimiter="\t"),
    )
    return tabela.take(manter)


def _metadados_rastreabilidade() -> dict[str, Any]:
    return {
        "origem": TSV_PATH.relative_to(REPO_ROOT).as_posix(),
        "data_geracao": datetime.now(timezone.utc).isoformat(),
        "linhas_origem": LINHAS_ORIGEM,
        "linhas_missense": LINHAS_MISSENSE,
        "linhas_esperadas": LINHAS_VALIDAS,
        "linhas_quarentena": LINHAS_ORIGEM - LINHAS_VALIDAS,
        "quarentena": "data/quarentena.tsv",
        "genes_permitidos": sorted(GENES_PERMITIDOS),
        "colunas_contratuais": COLUNAS_CONTRATUAIS,
        "colunas_auxiliares": COLUNAS_AUXILIARES,
        "colunas_derivadas": COLUNAS_DERIVADAS,
        "colunas_derivadas_status": "populado_por_join",
        "fontes_contagens": {
            "gnomad": "/home/deadly/OpenBot/Downloads/gnomad_genes.tsv",
            "abraom": "/home/deadly/OpenBot/Downloads/abraom_genes.tsv",
        },
    }


def executar_pipeline(
    entrada: Path | None = None,
    saida: Path | None = None,
    validar: bool = True,
) -> Path:
    """Executa o pipeline TSV -> Parquet.

    Args:
        entrada: caminho do TSV (padrão: data/features_mody.tsv).
        saida: caminho do Parquet (padrão: data/features.parquet).
        validar: se True, roda validações de integridade antes de escrever.

    Returns:
        Caminho do Parquet gerado.
    """
    entrada = entrada or TSV_PATH
    saida = saida or PARQUET_PATH

    tabela = ler_tsv(entrada)
    tabela = _normalizar_colunas(tabela)
    tabela = _filtrar_escopo(tabela, saida.parent / "quarentena.tsv")
    tabela = enriquecer_contagens(tabela)

    # Garantir ordem final e schema completo
    tabela = tabela.select(COLUNAS_PARQUET).cast(PARQUET_SCHEMA)

    if validar:
        from src.dados.validacao import validar_features

        validar_features(tabela)

    metadata = tabela.schema.metadata or {}
    metadata.update({
        b"mody": json.dumps(_metadados_rastreabilidade()).encode("utf-8"),
    })
    tabela = tabela.replace_schema_metadata(metadata)

    saida.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(
        tabela,
        saida,
        compression="zstd",
        write_statistics=True,
        use_dictionary=["variante_id", "gene", "mudanca_proteina", "classe_clinvar"],
    )
    return saida


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(REPO_ROOT))
    gerado = executar_pipeline()
    print(f"Parquet gerado: {gerado}")
