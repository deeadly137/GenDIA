"""Testes automáticos da API MODY (Gustavo).

Não exigem chave do Gemini: o resumo cai no texto pronto.
Não exigem src/modelo: quando o motor real existe, os testes de integração
forçam a fonte via monkeypatch; as asserções de comportamento são válidas
para o motor e para o fallback interno.
Rodar: .venv/bin/python -m pytest tests/ -q   (ou ./run.sh teste)
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Sem chave e com o desligamento explícito, o resumo usa texto pronto.
os.environ.pop("GEMINI_API_KEY", None)
os.environ["MODY_GEMINI_DESATIVADO"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from src.api.app import app  # noqa: E402

cliente = TestClient(app)

CLASSES = {"provavelmente_patogenica", "vus_mantida", "provavelmente_benigna"}
CAMPOS_RESPOSTA = {
    "classe", "criterios", "pontos", "escore", "escala", "sem_abraom",
    "com_abraom", "prioridade_reanalise", "mudou_com_abraom",
    "relatorio_geneticista", "relatorio_medico", "fonte_relatorio",
    # compatibilidade com a tela atual
    "prob_patogenica", "fatores", "resumo_medico", "conduta_segura", "fonte_resumo",
}
CAMPOS_FILA = {
    "fonte_modelo", "escopo", "n_variantes", "itens_retornados", "ordenacao",
    "tempo_total_ms", "tempo_medio_por_variante_ms", "fila",
}
CAMPOS_ITEM = {
    "posicao", "variante_id", "gene", "mudanca", "classe", "pontos", "escore",
    "am_score", "prioridade_reanalise", "mudou_com_abraom",
}


def _analisar(gene: str, mudanca: str, **extra):
    return cliente.post(
        "/api/analisar", json={"gene": gene, "mudanca": mudanca, **extra}
    )


def test_analisar_variante_conhecida():
    """GCK p.Ala454Glu: AlphaMissense 0,99, rara no gnomAD — segue VUS
    (computação + frequência não fecham patogenicidade)."""
    r = _analisar("GCK", "p.Ala454Glu")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert set(corpo) == CAMPOS_RESPOSTA
    assert corpo["classe"] == "vus_mantida"  # motor e fallback concordam
    assert corpo["prob_patogenica"] is None  # escore não é probabilidade
    assert 0.0 <= corpo["escore"] <= 1.0
    assert "não é probabilidade calibrada" in corpo["escala"]
    assert corpo["criterios"] and {"codigo", "forca", "motivo"} <= set(corpo["criterios"][0])
    assert corpo["pontos"] > 0  # PP3 e PM2 somam pontos
    assert 0 <= corpo["prioridade_reanalise"] <= 100
    assert corpo["prioridade_reanalise"] > 0  # VUS com suspeita alta de reanálise
    assert corpo["mudou_com_abraom"] is False  # sem registro no ABraOM
    assert corpo["sem_abraom"] == corpo["com_abraom"]
    assert corpo["fatores"] and {"nome", "efeito"} <= set(corpo["fatores"][0])
    assert corpo["relatorio_geneticista"] and "Critérios" in corpo["relatorio_geneticista"]
    assert corpo["relatorio_medico"] == corpo["resumo_medico"]
    assert corpo["fonte_relatorio"] == corpo["fonte_resumo"] == "texto_pronto"
    assert "não interrompa" in corpo["conduta_segura"].lower()
    # o escore não é apresentado como probabilidade: a frase antiga some e o
    # aviso de escala permanece
    assert "probabilidade estimada" not in corpo["relatorio_medico"]
    assert "não é probabilidade calibrada" in corpo["relatorio_medico"]


def test_analisar_variante_inexistente():
    # p.Arg43His existe de verdade na base; usamos uma variante que não existe.
    r = _analisar("GCK", "p.Ala999Gly")
    assert r.status_code == 404
    assert "não encontrada" in r.json()["detail"]
    # gene fora dos 7 genes de MODY também é 404, com mensagem explícita
    r2 = _analisar("BRCA1", "p.Arg43His")
    assert r2.status_code == 404
    assert "não faz parte" in r2.json()["detail"]
    # a mensagem não expõe pastas da máquina
    assert "/" not in r.json()["detail"].split("base local")[-1]
    # gene vazio é erro de entrada (422), não "não encontrado"
    r3 = _analisar("  ", "p.Arg43His")
    assert r3.status_code == 422


def test_escopo_rejeita_variantes_nao_missense_e_formato_invalido():
    for gene, mudanca in (
        ("ABCC8", "p.Arg1538Ter"),
        ("HNF1A", "p.Met1Val"),
        ("HNF1B", "p.Ter466Cys"),
        ("GCK", "R43H"),
    ):
        r = _analisar(gene, mudanca)
        assert r.status_code == 422, (mudanca, r.text)


def test_duplicata_exige_variante_id():
    pedido = {"gene": "GCK", "mudanca": "p.Val200Leu"}
    ambigua = cliente.post("/api/analisar", json=pedido)
    assert ambigua.status_code == 409
    assert "variante_id" in ambigua.json()["detail"]
    for variante_id in ("7-44149841-C-A", "7-44149841-C-G"):
        resolvida = cliente.post(
            "/api/analisar", json={**pedido, "variante_id": variante_id}
        )
        assert resolvida.status_code == 200, resolvida.text


def test_analisar_corpo_invalido():
    r = cliente.post("/api/analisar", json={"gene": "GCK"})  # falta "mudanca"
    assert r.status_code == 422


def test_conduta_segura_nunca_para_insulina():
    r = _analisar("GCK", "p.Ala454Glu")
    assert r.status_code == 200
    conduta = r.json()["conduta_segura"].lower()
    # nunca recomenda interromper/reduzir/parar insulina...
    for proibido in ("interrompa a insulina", "pare a insulina",
                     "suspenda a insulina", "reduza a insulina"):
        assert proibido not in conduta
    # ...e começa dizendo isso explicitamente
    assert "não interrompa" in conduta
    # sugere peptídeo C, autoanticorpos e teste dos pais, sem afirmar diagnóstico
    assert "peptídeo c" in conduta
    assert "autoanticorpos" in conduta
    assert "pais" in conduta
    assert "não define diagnóstico" in conduta


def test_hnf1b_ala531pro_muda_com_abraom():
    """Caso real do filtro brasileiro: sem ABraOM fica VUS; com ABraOM (BA1)
    vira provavelmente benigna. Motor e fallback concordam."""
    r = _analisar("HNF1B", "p.Ala531Pro")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["classe"] == "provavelmente_benigna"
    assert corpo["mudou_com_abraom"] is True
    assert corpo["com_abraom"] < corpo["sem_abraom"]
    assert corpo["prioridade_reanalise"] == 0  # benigna não entra na fila


def test_variante_muito_frequente_e_benigna():
    """ABCC8 p.Ala1369Ser: 64,7% no gnomAD -> BA1 -> provavelmente benigna."""
    r = _analisar("ABCC8", "p.Ala1369Ser")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["classe"] == "provavelmente_benigna"
    assert corpo["com_abraom"] <= 0.1
    assert corpo["prioridade_reanalise"] == 0
    ba1 = [c for c in corpo["criterios"] if c["codigo"] == "BA1"]
    assert ba1 and ba1[0]["forca"] == -8


def test_variante_frequente_com_abraom_confirma_benigna():
    """ABCC8 p.Val1572Ile: 5,75% no gnomAD -> benigna; ABraOM reforça."""
    r = _analisar("ABCC8", "p.Val1572Ile")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["classe"] == "provavelmente_benigna"
    # o filtro ABraOM só pode reduzir o escore (nunca aumentar)
    assert corpo["com_abraom"] <= corpo["sem_abraom"]


def test_exemplos():
    r = cliente.get("/api/exemplos")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["fonte"] in {"arquivo", "fallback_interno"}
    assert isinstance(corpo["casos"], list) and corpo["casos"]
    caso = corpo["casos"][0]
    # casos.json real usa o contrato de dados (mudanca_proteina); o fallback usa "mudanca"
    assert "gene" in caso
    assert "mudanca" in caso or "mudanca_proteina" in caso
    if corpo["fonte"] == "arquivo":  # caso principal da demo em 1º (#18)
        assert caso["gene"] == "HNF1B"
        assert caso.get("mudanca_proteina", caso.get("mudanca")) == "p.Ala531Pro"
    # sem o arquivo, o fallback interno também responde com casos reais e não falha
    from src.api import app as app_mod

    antigo = app_mod.ARQ_EXEMPLOS
    try:
        app_mod.ARQ_EXEMPLOS = antigo + ".inexistente"
        r2 = cliente.get("/api/exemplos")
        assert r2.status_code == 200
        corpo2 = r2.json()
        assert corpo2["fonte"] == "fallback_interno" and corpo2["casos"]
        assert {"gene", "mudanca"} <= set(corpo2["casos"][0])
    finally:
        app_mod.ARQ_EXEMPLOS = antigo


def test_integracao_modelo_real_contrato_antigo(monkeypatch):
    """Contrato antigo (só prob/classe/fatores) continua funcionando."""
    from src.api import adaptador

    def prever_fake(_linha):
        return {
            "prob": 0.8,
            "classe": "provavelmente_patogenica",
            "fatores": [{"nome": "SHAP", "efeito": 0.32}],
        }

    monkeypatch.setattr(adaptador, "_importar_prever", lambda: prever_fake)
    r = _analisar("GCK", "p.Ala454Glu")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["fatores"][0]["efeito"] == 0.32
    assert r.headers["X-Mody-Modelo"] == "src.modelo.prever"
    assert corpo["classe"] == "provavelmente_patogenica"
    # o que o contrato antigo não traz ganha padrão conservador
    assert corpo["criterios"] == []
    assert corpo["mudou_com_abraom"] is False
    assert 0 <= corpo["prioridade_reanalise"] <= 100


def test_integracao_modelo_real_contrato_novo(monkeypatch):
    """Contrato novo do motor (criterios, pontos, prioridade, mudou_com_abraom)."""
    from src.api import adaptador

    def prever_fake(_linha):
        return {
            "prob": 0.1,
            "sem_abraom": 0.5,
            "com_abraom": 0.1,
            "classe": "provavelmente_benigna",
            "fatores": [{"nome": "BA1_AbraOM", "efeito": "-8 pontos"}],
            "criterios": [
                {"codigo": "BA1_AbraOM", "forca": -8, "motivo": "frequente no Brasil"}
            ],
            "pontos": -8,
            "prioridade_reanalise": 0,
            "mudou_com_abraom": True,
            "classe_sem_abraom": "vus_mantida",
            "escala": "pontos ACMG normalizados (0,5 = neutro); não é probabilidade calibrada",
        }

    monkeypatch.setattr(adaptador, "_importar_prever", lambda: prever_fake)
    r = _analisar("HNF1B", "p.Ala531Pro")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["fonte_relatorio"] == "texto_pronto"
    assert corpo["classe"] == "provavelmente_benigna"
    assert corpo["pontos"] == -8
    assert corpo["escore"] == 0.1
    assert corpo["sem_abraom"] == 0.5 and corpo["com_abraom"] == 0.1
    assert corpo["prioridade_reanalise"] == 0
    assert corpo["mudou_com_abraom"] is True
    assert corpo["criterios"][0]["codigo"] == "BA1_AbraOM"
    assert "mudou a classe" in corpo["relatorio_geneticista"]
    assert r.headers["X-Mody-Modelo"] == "src.modelo.prever"


def test_todos_os_exemplos_sao_analisaveis():
    resposta = cliente.get("/api/exemplos")
    assert resposta.status_code == 200
    casos = resposta.json()["casos"]
    assert len(casos) >= 5
    for caso in casos:
        assert caso["mudanca"] == caso.get("mudanca_proteina", caso["mudanca"])
        analise = _analisar(caso["gene"], caso["mudanca"])
        assert analise.status_code == 200, (caso, analise.text)
        assert analise.json()["classe"] in CLASSES


def test_metricas_nunca_inventa_valores():
    r = cliente.get("/api/metricas")
    assert r.status_code == 200
    corpo = r.json()
    if not corpo["disponivel"]:
        # indisponibilidade explícita, sem número inventado
        assert "mensagem" in corpo and corpo["mensagem"]
        assert "metricas" not in corpo
    else:
        assert corpo["metricas"]  # só presente quando há arquivo real
        assert not os.path.isabs(corpo["fonte"])  # não expõe pastas da máquina


# ---------------------------- fila de VUS ----------------------------------


def test_fila_ordenada_por_prioridade_e_campos_do_contrato():
    r = cliente.get("/api/fila", params={"limite": 50})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert set(corpo) == CAMPOS_FILA
    assert corpo["itens_retornados"] == 50
    assert corpo["n_variantes"] >= 50
    fila = corpo["fila"]
    assert len(fila) == 50
    for item in fila:
        assert CAMPOS_ITEM <= set(item)
        assert item["classe"] in CLASSES
    # ordenação: prioridade decrescente; posições 1..N na ordem
    prioridades = [item["prioridade_reanalise"] for item in fila]
    assert prioridades == sorted(prioridades, reverse=True)
    assert [item["posicao"] for item in fila] == list(range(1, 51))
    # empates de prioridade: am_score decrescente, nulos por último
    for a, b in zip(fila, fila[1:]):
        if a["prioridade_reanalise"] == b["prioridade_reanalise"]:
            am_a, am_b = a["am_score"], b["am_score"]
            if am_a is None or am_b is None:
                assert am_a is not None or am_b is None
            else:
                assert am_a >= am_b


def test_fila_desempate_por_am_score_e_ordem_estavel():
    r1 = cliente.get("/api/fila").json()
    r2 = cliente.get("/api/fila").json()
    assert [i["variante_id"] for i in r1["fila"]] == [i["variante_id"] for i in r2["fila"]]
    fila = r1["fila"]
    assert "am_score" in r1["ordenacao"] or "am_score" in fila[0]
    chaves = [
        (-i["prioridade_reanalise"], i["am_score"] is None,
         -(i["am_score"] or 0.0), i["gene"], i["mudanca"], i["variante_id"])
        for i in fila
    ]
    assert chaves == sorted(chaves)
    # no bloco de maior prioridade, os am_score conhecidos não podem ficar atrás de nulos
    topo = fila[0]["prioridade_reanalise"]
    bloco = [i for i in fila if i["prioridade_reanalise"] == topo]
    nulos = [k for k, i in enumerate(bloco) if i["am_score"] is None]
    com_valor = [k for k, i in enumerate(bloco) if i["am_score"] is not None]
    if nulos and com_valor:
        assert max(com_valor) < min(nulos)
    # o topo é a maior prioridade da fila
    assert fila[0]["prioridade_reanalise"] >= fila[1]["prioridade_reanalise"]


def test_fila_medindo_tempo_real():
    r = cliente.get("/api/fila")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["tempo_total_ms"] > 0.0
    assert corpo["tempo_medio_por_variante_ms"] > 0.0
    if corpo["n_variantes"]:
        # média por variante multiplicada pelo total aproxima o total medido
        esperado = corpo["tempo_medio_por_variante_ms"] * corpo["n_variantes"]
        assert abs(corpo["tempo_total_ms"] - esperado) < 1.0


def test_fila_escopo_vus_da_base():
    from src.api.dados import localizar, tabela
    from src.api.fila import eh_vus

    corpo_cheio = cliente.get("/api/fila").json()
    # total bate com a recontagem direta da base carregada
    esperado = sum(
        len([linha for linha in candidatas if eh_vus(linha)])
        for candidatas in tabela().values()
    )
    assert corpo_cheio["n_variantes"] == esperado
    ids_fila = {item["variante_id"] for item in corpo_cheio["fila"]}
    assert len(ids_fila) == corpo_cheio["n_variantes"]
    # uma VUS conhecida da base aparece na fila
    linha_vus = next(
        linha
        for candidatas in tabela().values()
        for linha in candidatas
        if eh_vus(linha)
    )
    assert linha_vus["variante_id"] in ids_fila
    # variante já classificada (rotulo preenchido) não entra na fila
    linha_patogenica = localizar("GCK", "p.Ala454Glu")
    assert linha_patogenica["rotulo"]  # rotulo presente = fora do escopo
    assert linha_patogenica["variante_id"] not in ids_fila
    # todo item retornado atende à regra de escopo
    for item in corpo_cheio["fila"]:
        linha = next(
            (l for l in tabela().get((item["gene"], item["mudanca"]), [])
             if l["variante_id"] == item["variante_id"]),
            None,
        )
        assert linha is not None and eh_vus(linha)


def test_fila_benignas_ficam_de_fora_do_topo():
    """O topo da fila é urgência máxima: prioridade > 0 e nunca benigna."""
    corpo = cliente.get("/api/fila", params={"limite": 10}).json()
    for item in corpo["fila"]:
        if item["prioridade_reanalise"] == 0:
            assert item["classe"] == "provavelmente_benigna"
    topo = corpo["fila"][0]
    assert topo["prioridade_reanalise"] > 0


def test_fila_limite_invalido():
    for limite in (0, -3, "abc"):
        r = cliente.get("/api/fila", params={"limite": limite})
        assert r.status_code == 422, (limite, r.text)


def test_fila_identifica_fonte_e_usa_avaliar_lote_do_motor(monkeypatch):
    """Com o motor disponível, a fila usa avaliar_lote e identifica a fonte."""
    import pandas as pd

    from src.api import fila as fila_mod

    class MotorFake:
        @staticmethod
        def normalizar(pontos):
            return (pontos + 10) / 20

        @staticmethod
        def avaliar_lote(df):
            registros = [
                {
                    "classe_sugerida": "vus_mantida",
                    "pontos": 0,
                    "prioridade_reanalise": 50,
                    "mudou_com_abraom": False,
                }
                for _ in df.index
            ]
            return pd.DataFrame(registros, index=df.index), 7.5

    monkeypatch.setattr(fila_mod, "_importar_motor", lambda: MotorFake)
    r = cliente.get("/api/fila", params={"limite": 5})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["fonte_modelo"] == "src.modelo.motor"
    assert r.headers["X-Mody-Modelo"] == "src.modelo.motor"
    assert corpo["n_variantes"] > 0
    for item in corpo["fila"]:
        assert item["prioridade_reanalise"] == 50
        assert item["pontos"] == 0
        assert item["escore"] == 0.5  # normalizar(0)
    # prioridades iguais -> desempate por gene crescente
    genes = [item["gene"] for item in corpo["fila"]]
    assert genes == sorted(genes)


def test_fila_identifica_fallback_interno(monkeypatch):
    from src.api import fila as fila_mod

    monkeypatch.setattr(fila_mod, "_importar_motor", lambda: None)
    r = cliente.get("/api/fila", params={"limite": 5})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["fonte_modelo"] == "fallback_interno"
    assert r.headers["X-Mody-Modelo"] == "fallback_interno"
    assert corpo["n_variantes"] > 0


def test_fila_vazia_nao_falha(monkeypatch):
    from src.api import fila as fila_mod

    monkeypatch.setattr(fila_mod, "tabela", lambda: {})
    r = cliente.get("/api/fila")
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["n_variantes"] == 0
    assert corpo["fila"] == []
    assert corpo["tempo_medio_por_variante_ms"] == 0.0
    assert corpo["fonte_modelo"] in {"fallback_interno", "src.modelo.motor"}


def test_mudanca_aceita_minusculas():
    # achado do teste de uso clínico: p.ala531pro era rejeitada com 422
    for mudanca in ("p.ala531pro", "P.ALA531PRO", "ala531pro", " p.Ala531Pro "):
        r = _analisar("hnf1b", mudanca)
        assert r.status_code == 200, mudanca
        assert r.json()["classe"] == "provavelmente_benigna"
    assert _analisar("GCK", "p.arg43ter").status_code == 422  # stop-gain segue fora do escopo


def test_resumo_gemini_sem_markdown(monkeypatch):
    # a DIA não pode mostrar asteriscos crus na tela (*HNF1B*, **negrito**)
    from src.api import resumo

    monkeypatch.setattr(resumo, "_provedor", lambda: "gemini")
    monkeypatch.setattr(
        resumo, "_chamar_gemini",
        lambda *a, **k: "## Resumo\n- A variante p.Ala531Pro no gene *HNF1B* é **provavelmente benigna**.\n- Análises _in silico_ `indeterminadas`.",
    )
    texto, fonte = resumo.gerar_resumo("HNF1B", "p.Ala531Pro", 0.1, "escala", "provavelmente_benigna", [], 0.0017)
    assert fonte == resumo.FONTE_GEMINI
    assert not any(ch in texto for ch in "*`#_")
    assert texto == "Resumo A variante p.Ala531Pro no gene HNF1B é provavelmente benigna. Análises in silico indeterminadas."


def test_resumo_gemini_reaproveita_memoria(monkeypatch):
    # a mesma variante não chama o Gemini de novo: a demo responde na hora
    from src.api import resumo

    chamadas = []
    monkeypatch.setattr(resumo, "_provedor", lambda: "gemini")
    monkeypatch.setattr(resumo, "_MEMORIA", {})
    monkeypatch.setattr(resumo, "_chamar_gemini", lambda *a, **k: chamadas.append(1) or "Resumo claro.")
    args = ("HNF1B", "p.Ala531Pro", 0.1, "escala", "provavelmente_benigna", [{"codigo": "BA1"}], 0.0017)
    assert resumo.gerar_resumo(*args) == ("Resumo claro.", resumo.FONTE_GEMINI)
    assert resumo.gerar_resumo(*args) == ("Resumo claro.", resumo.FONTE_GEMINI)
    assert len(chamadas) == 1
    # falha do Gemini não é guardada: a próxima chamada tenta de novo
    monkeypatch.setattr(resumo, "_chamar_gemini", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("503")))
    texto, fonte = resumo.gerar_resumo("GCK", "p.Ala454Glu", 0.75, "escala", "vus_mantida", [], None)
    assert fonte == resumo.FONTE_TEXTO and ("GCK",) not in resumo._MEMORIA


def test_dia_escolhe_provedor(monkeypatch):
    from src.api import resumo

    for var in ("DEVIN_API_KEY", "GEMINI_API_KEY", "MODY_DIA_PROVEDOR", "MODY_GEMINI_DESATIVADO"):
        monkeypatch.delenv(var, raising=False)
    assert resumo._provedor() is None
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    assert resumo._provedor() == "gemini"  # só uma chave: usa ela
    monkeypatch.setenv("DEVIN_API_KEY", "y")
    assert resumo._provedor() == "devin"  # padrão "por enquanto"
    monkeypatch.setenv("MODY_DIA_PROVEDOR", "gemini")
    assert resumo._provedor() == "gemini"
    monkeypatch.setenv("MODY_GEMINI_DESATIVADO", "1")
    assert resumo._provedor() is None


def test_dia_devin_sem_markdown_e_com_memoria(monkeypatch):
    from src.api import resumo

    chamadas = []
    monkeypatch.setattr(resumo, "_provedor", lambda: "devin")
    monkeypatch.setattr(resumo, "_MEMORIA", {})
    monkeypatch.setattr(resumo, "_chamar_devin", lambda *a, **k: chamadas.append(1) or "Gene *HNF1B*: **benigna**.")
    args = ("HNF1B", "p.Ala531Pro", 0.1, "escala", "provavelmente_benigna", [], 0.0017)
    assert resumo.gerar_resumo(*args) == ("Gene HNF1B: benigna.", resumo.FONTE_DEVIN)
    assert resumo.gerar_resumo(*args) == ("Gene HNF1B: benigna.", resumo.FONTE_DEVIN)
    assert len(chamadas) == 1


def test_api_funciona_sem_pyarrow(monkeypatch):
    # Vercel: sem pyarrow, a API lê data/features.json.gz e dá o mesmo resultado
    import gzip
    import json
    import math

    import pyarrow.parquet
    from src.api import dados

    def limpo(v):
        if isinstance(v, float) and math.isnan(v):
            return None
        return v.isoformat() if hasattr(v, "isoformat") else v

    original = [{k: limpo(v) for k, v in linha.items()}
                for linha in pyarrow.parquet.read_table(dados.ARQ_PARQUET).to_pylist()]
    with gzip.open(dados.ARQ_JSON, "rt", encoding="utf-8") as fh:
        assert json.load(fh) == original, "rode: python -m src.dados.exportar_json"

    com_parquet = cliente.post("/api/analisar", json={"gene": "HNF1B", "mudanca": "p.Ala531Pro"}).json()

    def sem_pyarrow():
        raise ImportError("pyarrow ausente")

    monkeypatch.setattr(dados, "_carregar_parquet", sem_pyarrow)
    dados.tabela.cache_clear()
    try:
        sem = cliente.post("/api/analisar", json={"gene": "HNF1B", "mudanca": "p.Ala531Pro"}).json()
        assert (sem["classe"], sem["sem_abraom"], sem["com_abraom"]) == (
            com_parquet["classe"], com_parquet["sem_abraom"], com_parquet["com_abraom"])
        assert cliente.get("/api/fila?limite=1").json()["n_variantes"] == 2441
    finally:
        dados.tabela.cache_clear()
