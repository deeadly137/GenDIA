"""Testes de integridade do módulo de dados MODY.

Foco: pipeline TSV -> Parquet e validação das regras contratuais.
"""

from __future__ import annotations

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pa_csv
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pytest

from src.dados.pipeline import (
    PARQUET_PATH,
    QUARENTENA_PATH,
    TSV_PATH,
    executar_pipeline,
)
from src.dados.validacao import (
    GENES_PERMITIDOS,
    validar_features,
)
from src.dados.escopo import mudanca_missense, variante_id_valido
from src.dados.enriquecimento import (
    ABRAOM_PATH,
    GNOMAD_PATH,
    enriquecer_contagens,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def tabela_features() -> pa.Table:
    """Lê o Parquet versionado sem regravar artefatos durante os testes."""
    return pq.read_table(PARQUET_PATH)


class TestPipeline:
    def test_arquivo_tsv_existe(self):
        assert TSV_PATH.exists(), "TSV de entrada não encontrado"

    @pytest.mark.skipif(
        not (GNOMAD_PATH.exists() and ABRAOM_PATH.exists()),
        reason="bases brutas opcionais não estão disponíveis",
    )
    def test_pipeline_gera_parquet(self, tmp_path):
        saida = tmp_path / "features.parquet"
        gerado = executar_pipeline(entrada=TSV_PATH, saida=saida)
        assert gerado.exists()
        tabela = pq.read_table(gerado)
        assert tabela.num_rows == 3469

    def test_enriquecimento_opcional_preserva_dados_sem_fontes(self, tmp_path):
        tabela = pa.table({
            "variante_id": ["7-44145064-G-A"],
            "ac_gnomad": pa.array([2], pa.int64()),
            "an_gnomad": pa.array([152124], pa.int64()),
        })
        with pytest.warns(UserWarning):
            resultado = enriquecer_contagens(
                tabela,
                gnomad_path=tmp_path / "ausente-gnomad.tsv",
                abraom_path=tmp_path / "ausente-abraom.tsv",
            )
        assert resultado["ac_gnomad"].to_pylist() == [2]
        assert resultado["an_gnomad"].to_pylist() == [152124]
        assert resultado["ac_abraom"].null_count == 1
        assert resultado["an_abraom"].null_count == 1

    def test_quarentena_preserva_registros_excluidos(self, tabela_features):
        quarentena = pa_csv.read_csv(
            QUARENTENA_PATH, parse_options=pa_csv.ParseOptions(delimiter="\t")
        )
        assert quarentena.num_rows == 360
        motivos = quarentena.column("motivo").to_pylist()
        assert motivos.count("fora_do_escopo_nao_missense") == 340
        assert motivos.count("start_loss_p.Met1") == 19
        assert motivos.count("variante_id_invalido") == 1

    def test_metadados_rastreabilidade(self, tabela_features):
        raw = tabela_features.schema.metadata.get(b"mody")
        assert raw is not None
        meta = json.loads(raw.decode("utf-8"))
        assert meta["origem"] == "data/features_mody.tsv"
        assert "\\" not in meta["origem"], "origem deve usar forward slashes para portabilidade Windows"
        assert meta["linhas_origem"] == 3829
        assert meta["linhas_missense"] == 3470
        assert meta["linhas_esperadas"] == 3469
        assert meta["linhas_quarentena"] == 360
        assert set(meta["genes_permitidos"]) == GENES_PERMITIDOS
        assert meta.get("colunas_derivadas_status") == "populado_por_join"
        assert "fontes_contagens" in meta


class TestContratos:
    def test_contagem_de_linhas(self, tabela_features):
        assert tabela_features.num_rows == 3469

    def test_colunas_contratuais_presentes(self, tabela_features):
        colunas = tabela_features.column_names
        contratuais = [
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
        for col in contratuais:
            assert col in colunas, f"Coluna contratual ausente: {col}"

    def test_colunas_auxiliares_presentes(self, tabela_features):
        for col in ("classe_clinvar", "af_gnomad_amr", "clinvar_variation_id"):
            assert col in tabela_features.column_names

    def test_colunas_derivadas_presentes(self, tabela_features):
        for col in ("ac_gnomad", "an_gnomad", "ac_abraom", "an_abraom"):
            assert col in tabela_features.column_names

    def test_contagens_alelicas_consistentes(self, tabela_features):
        import pyarrow.compute as pc
        for col_ac, col_an in (("ac_gnomad", "an_gnomad"), ("ac_abraom", "an_abraom")):
            ac = tabela_features.column(col_ac)
            an = tabela_features.column(col_an)
            # ao menos algum valor preenchido
            assert ac.null_count < len(ac), f"{col_ac} totalmente nulo"
            assert an.null_count < len(an), f"{col_an} totalmente nulo"
            # ac <= an linha a linha (ignorando nulos)
            df = tabela_features.select([col_ac, col_an]).to_pandas()
            df_valido = df.dropna()
            assert (df_valido[col_ac] <= df_valido[col_an]).all(), f"{col_ac} > {col_an} em alguma linha"

    def test_genes_apenas_permitidos(self, tabela_features):
        genes = set(pc.unique(tabela_features.column("gene")).to_pylist())
        assert genes == GENES_PERMITIDOS, f"Genes inesperados: {genes - GENES_PERMITIDOS}"

    def test_variante_id_sem_duplicatas(self, tabela_features):
        ids = tabela_features.column("variante_id").to_pylist()
        assert len(ids) == len(set(ids)), "variante_id possui duplicatas"

    def test_variante_id_formato(self, tabela_features):
        for vid in tabela_features.column("variante_id").to_pylist():
            assert variante_id_valido(vid), f"variante_id inválido: {vid}"

    def test_mudanca_proteina_formato(self, tabela_features):
        for m in tabela_features.column("mudanca_proteina").to_pylist():
            assert mudanca_missense(m), f"mudanca_proteina fora do escopo: {m}"
        assert mudanca_missense("p.Met1513Ile")
        assert not mudanca_missense("p.Met1Val")
        assert not mudanca_missense("p.Arg1538Ter")
        assert not mudanca_missense("p.Ter466Cys")

    def test_am_score_dentro_da_faixa(self, tabela_features):
        col = tabela_features.column("am_score")
        if col.null_count < len(col):
            mm = pc.min_max(col).as_py()
            assert 0 <= mm["min"] <= mm["max"] <= 1

    def test_estrelas_dentro_da_faixa(self, tabela_features):
        mm = pc.min_max(tabela_features.column("estrelas")).as_py()
        assert 0 <= mm["min"] <= mm["max"] <= 4

    def test_rotulos_validos(self, tabela_features):
        rotulos = tabela_features.column("rotulo").filter(
            tabela_features.column("rotulo").is_valid()
        ).to_pylist()
        assert all(r in (0.0, 1.0) for r in rotulos)
        assert rotulos.count(1.0) == 901
        assert rotulos.count(0.0) == 75
        assert tabela_features.column("rotulo").null_count == 2493

    def test_frequencias_dentro_da_faixa(self, tabela_features):
        for nome in ("af_gnomad", "af_abraom", "af_gnomad_amr"):
            col = tabela_features.column(nome)
            if col.null_count < len(col):
                mm = pc.min_max(col).as_py()
                assert 0 <= mm["min"] <= mm["max"] <= 1, f"{nome} fora de [0,1]"

    def test_nulos_nao_preenchidos(self, tabela_features):
        # esm_delta ainda não calculado: deve estar todo nulo
        assert tabela_features.column("esm_delta").null_count == tabela_features.num_rows
        # am_score, af e rotulo devem preservar nulos do TSV (não imputar para zero)
        assert tabela_features.column("am_score").null_count == 3
        assert tabela_features.column("rotulo").null_count == 2493
        assert tabela_features.column("af_gnomad").null_count == 1711
        assert tabela_features.column("af_abraom").null_count == 3393


class TestCasosExemplo:
    def test_casos_json_existe_e_valido(self):
        path = REPO_ROOT / "exemplos" / "casos.json"
        assert path.exists()
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        assert 5 <= len(data["casos"]) <= 11
        primeiro = data["casos"][0]  # caso principal da demo (#18)
        assert (primeiro["gene"], primeiro["mudanca_proteina"]) == ("HNF1B", "p.Ala531Pro")
        for caso in data["casos"]:
            assert caso["variante_id"]
            assert caso["gene"] in GENES_PERMITIDOS
            assert caso["mudanca_proteina"]
            if caso.get("tipo") == "contraste":  # já classificado no ClinVar, só para comparação
                assert caso["rotulo"] in (0, 1)
                continue
            assert caso["classe_clinvar"] in (
                "Uncertain significance",
                "Conflicting classifications of pathogenicity",
                "Uncertain significance/Uncertain risk allele",
            )
            assert caso["af_abraom"] is not None

    def test_casos_json_bate_com_parquet(self, tabela_features):
        path = REPO_ROOT / "exemplos" / "casos.json"
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        ids = [c["variante_id"] for c in data["casos"]]
        df = tabela_features.to_pandas()
        encontrados = df[df["variante_id"].isin(ids)]
        assert len(encontrados) == len(ids), "Algum caso do JSON não foi encontrado no Parquet"


class TestValidacaoAPI:
    def test_validar_features_nao_levanta(self, tabela_features):
        validar_features(tabela_features)

    def test_validar_features_rejeita_linhas_erradas(self):
        tabela = pa.table({
            "variante_id": ["1-123-A-T"],
            "gene": ["GENE_ERRADO"],
            "mudanca_proteina": ["p.Arg123Pro"],
            "am_score": [0.5],
            "esm_delta": [None],
            "af_gnomad": [0.01],
            "af_abraom": [None],
            "rotulo": [1.0],
            "estrelas": [2],
            "data_avaliacao": ["2024-01-01"],
            "classe_clinvar": ["Pathogenic"],
            "af_gnomad_amr": [0.02],
            "clinvar_variation_id": [12345],
        })
        with pytest.raises(ValueError):
            validar_features(tabela)
