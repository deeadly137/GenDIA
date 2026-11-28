"""DIA, a IA que explica o resultado: resumo para o médico com fallback de texto pronto.

- Provedor escolhido em ``MODY_DIA_PROVEDOR``: ``devin`` (padrão, chave em
  ``DEVIN_API_KEY``, API v1 com chave ``apk_``) ou ``gemini`` (chave em ``GEMINI_API_KEY``,
  modelo ``gemini-3.6-flash`` ou ``MODY_GEMINI_MODELO``). Se só uma chave existir, usa ela.
- Sem chave, com erro/cota/tempo esgotado ou com ``MODY_GEMINI_DESATIVADO=1``,
  usa texto pronto determinístico — os testes nunca exigem chave.
- Segurança: nenhuma das duas fontes recomenda mudar/interromper insulina.
"""
from __future__ import annotations

import os
import re
import threading

FONTE_GEMINI = "gemini"
FONTE_DEVIN = "devin"
FONTE_TEXTO = "texto_pronto"

CONDUCTA_SEGURA = (
    "Não interrompa, reduza nem ajuste a insulina por causa deste resultado. "
    "Para esclarecer a suspeita de MODY, converse com o médico assistente sobre: "
    "dosagem de peptídeo C (para estimar a produção própria de insulina); "
    "autoanticorpos pancreáticos (como anti-GAD e IA-2), que ajudam a afastar o diabetes tipo 1; "
    "e, quando possível, teste genético dos pais (segregação familiar). "
    "Este resultado é uma triagem de apoio e não define diagnóstico por si só."
)

_CLASSE_TEXTO = {
    "provavelmente_patogenica": "provavelmente patogênica",
    "vus_mantida": "variante de significado incerto (VUS), mantida como VUS",
    "provavelmente_benigna": "provavelmente benigna",
}


# Nomes legíveis dos critérios: o texto para o médico não mostra códigos (BA1, PP3...).
_NOME_CRITERIO = {
    "BA1": "Muito comum na população",
    "BA1_AbraOM": "Muito comum em brasileiros",
    "BS1": "Mais frequente que o esperado na população",
    "BS1_AbraOM": "Mais frequente que o esperado em brasileiros",
    "PM2_Supporting": "Rara ou ausente nas populações",
    "PP3_Moderate": "Previsão de dano à proteína",
    "PP3_Supporting": "Previsão de dano à proteína",
    "BP4_Moderate": "Previsão de pouco dano à proteína",
    "PP3_BP4_indeterminado": "Previsão de proteína inconclusiva",
    "PP3_BP4_nao_avaliado": "Previsão de proteína não avaliada",
    "frequencia_intermediaria": "Frequência populacional intermediária",
    "frequencia_nao_avaliada": "Frequência populacional não avaliada",
}


def _nome_fator(f: dict) -> str:
    nome = str(f.get("nome", "?"))
    return _NOME_CRITERIO.get(nome, nome.replace("_", " "))


def _detalhe_fator(f: dict) -> str:
    """Efeito sem o prefixo de pontos e sem '(fallback)'; evita ponto final duplicado."""
    efeito = str(f.get("efeito", "?"))
    if ": " in efeito:
        efeito = efeito.split(": ", 1)[1]
    efeito = efeito.replace(" (fallback)", "")
    return re.sub(r"(\d)\.(\d)", r"\1,\2", efeito.rstrip(". "))


def _provedor() -> str | None:
    """Provedor da DIA: 'devin', 'gemini' ou None (texto pronto)."""
    if os.environ.get("MODY_GEMINI_DESATIVADO", "").strip() in {"1", "true", "True"}:
        return None
    tem = {
        "devin": bool(os.environ.get("DEVIN_API_KEY", "").strip()),
        "gemini": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
    }
    escolha = os.environ.get("MODY_DIA_PROVEDOR", "devin").strip().lower()
    if tem.get(escolha):
        return escolha
    return next((nome for nome, ok in tem.items() if ok), None)


def _gemini_ativo() -> bool:
    """Mantido por compatibilidade: diz se a DIA tem algum provedor de IA ativo."""
    return _provedor() is not None


def _texto_pronto(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                  fatores: list[dict], af_abraom) -> str:
    partes = [
        f"Variante {gene} {mudanca}: escore de evidências {f'{escore:.2f}'.replace('.', ',')} ({escala}). "
        f"Sugestão do motor (regras ACMG + IA de proteína): {_CLASSE_TEXTO.get(classe, classe)}."
    ]
    if fatores:
        partes.append("Evidências consideradas: " + "; ".join(
            f"{_nome_fator(f)} ({_detalhe_fator(f)})" for f in fatores[:5]
        ) + ".")
    if af_abraom:
        partes.append(
            "A frequência no ABraOM (genoma de brasileiros) entrou no cálculo como filtro populacional local."
        )
    partes.append(
        "Resumo automático de apoio à triagem, sem valor de laudo; a classificação final "
        "depende de avaliação clínica e, quando indicado, de teste genômico confirmatório."
    )
    return " ".join(partes)


def _montar_pedido(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                   fatores: list[dict], af_abraom) -> str:
    lista_fatores = "\n".join(
        f"- {_nome_fator(f)}: {_detalhe_fator(f)}" for f in fatores
    ) or "- (sem fatores)"
    pedido = (
        "Você é um assistente educacional de triagem genética para diabetes MODY. "
        "Resuma, em português clínico claro e em no máximo 4 frases, para um profissional "
        "de saúde, o que os dados abaixo sugerem sobre a variante. Regras obrigatórias: "
        "nunca afirme um diagnóstico; nunca recomende iniciar, mudar, reduzir ou "
        "interromper qualquer medicação, inclusive insulina; deixe explícita a "
        "incerteza quando a classe for VUS; chame a classe de \"sugestão do motor\" (nunca \"a IA classificou\"); não use siglas de critérios como BA1, BS1, PM2, PP3 ou BP4; não trate ausência de registro em um "
        "banco populacional como evidência de patogenicidade: isso é dado ausente; "
        "responda em texto corrido simples, sem Markdown (sem asteriscos, negrito, "
        "itálico, títulos ou listas).\n\n"
        f"Gene: {gene}\n"
        f"Mudança proteica: {mudanca}\n"
        f"Classe calculada: {_CLASSE_TEXTO.get(classe, classe)}\n"
        f"Escore de evidências (0 a 1; 0,5 = neutro): {escore:.2f} — {escala}\n"
        f"Frequência no ABraOM (brasileiros): {af_abraom if af_abraom else 'sem registro na base brasileira; dado ausente, não evidência de patogenicidade'}\n"
        f"Fatores:\n{lista_fatores}"
    )
    return pedido


def _chamar_gemini(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                   fatores: list[dict], af_abraom) -> str | None:
    from google import genai  # import tardio: dependência opcional em execução

    timeout_ms = int(os.environ.get("MODY_GEMINI_TIMEOUT_MS", "20000"))
    cliente = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"timeout": timeout_ms},
    )
    pedido = _montar_pedido(gene, mudanca, escore, escala, classe, fatores, af_abraom)
    modelo = os.environ.get("MODY_GEMINI_MODELO", "gemini-3.6-flash").strip()
    nivel = os.environ.get("MODY_GEMINI_RACIOCINIO", "minimal").strip().upper()
    config = None
    if nivel:
        from google.genai import types

        config = types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level=nivel)
        )
    try:
        resposta = cliente.models.generate_content(model=modelo, contents=pedido, config=config)
    except Exception as exc:
        if config is None or "INVALID_ARGUMENT" not in str(exc):
            raise
        # modelo sem suporte ao nível de raciocínio: tenta uma vez sem a configuração
        resposta = cliente.models.generate_content(model=modelo, contents=pedido)
    texto = (resposta.text or "").strip()
    return texto or None


def _limpar_markdown(texto: str) -> str:
    """Tira a formatação Markdown que o Gemini às vezes manda (*gene*, **negrito**, listas)."""
    texto = re.sub(r"[*`]+", "", texto)
    texto = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"\1", texto)
    texto = re.sub(r"^[ \t]{0,3}#{1,6}[ \t]*", "", texto, flags=re.M)
    texto = re.sub(r"^[ \t]*[-•][ \t]+", "", texto, flags=re.M)
    return re.sub(r"[ \t]*\n+[ \t]*", " ", texto).strip()


_DEVIN_URL = "https://api.devin.ai/v1"


def _devin(metodo: str, caminho: str, corpo: dict | None = None):
    import json
    import urllib.request

    pedido = urllib.request.Request(
        f"{_DEVIN_URL}{caminho}", method=metodo,
        data=json.dumps(corpo).encode() if corpo is not None else None,
        headers={"Authorization": f"Bearer {os.environ['DEVIN_API_KEY'].strip()}",
                 "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(pedido, timeout=15) as resposta:
        return json.loads(resposta.read() or b"null")


def _chamar_devin(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                  fatores: list[dict], af_abraom) -> str | None:
    """Abre uma sessão curta do Devin, lê a saída estruturada e encerra a sessão."""
    import time

    limite = int(os.environ.get("MODY_DEVIN_TIMEOUT_MS", "30000")) / 1000
    pedido = (
        "Responda SOMENTE preenchendo a saída estruturada (campo resumo), sem abrir "
        "repositório, sem rodar código e sem pesquisar.\n\n"
        + _montar_pedido(gene, mudanca, escore, escala, classe, fatores, af_abraom)
    )
    sessao = _devin("POST", "/sessions", {
        "prompt": pedido,
        "title": f"GenDIA DIA - {gene} {mudanca}",
        "max_acu_limit": 1,
        "structured_output_schema": {
            "type": "object",
            "properties": {"resumo": {"type": "string"}},
            "required": ["resumo"],
        },
    })
    sid = sessao["session_id"]
    inicio = time.monotonic()
    try:
        while time.monotonic() - inicio < limite:
            time.sleep(2)
            dados = _devin("GET", f"/sessions/{sid}")
            texto = ((dados or {}).get("structured_output") or {}).get("resumo")
            if texto:
                return str(texto).strip() or None
            if (dados or {}).get("status_enum") in {"finished", "expired"}:
                return None
        raise TimeoutError(f"Devin não respondeu em {limite:.0f} s")
    finally:
        try:
            _devin("DELETE", f"/sessions/{sid}")  # não deixa a sessão consumindo ACUs
        except Exception:
            pass


_CHAMADAS = {"gemini": "_chamar_gemini", "devin": "_chamar_devin"}
_FONTES = {"gemini": FONTE_GEMINI, "devin": FONTE_DEVIN}

_MEMORIA: dict[tuple, str] = {}
_MEMORIA_TRAVA = threading.Lock()


def _chave(gene, mudanca, escore, classe, fatores, af_abraom) -> tuple:
    codigos = tuple(sorted(str(f.get("codigo") or f.get("nome") or f) for f in fatores))
    return (gene, mudanca, classe, round(float(escore), 3), af_abraom, codigos)


def gerar_resumo(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                 fatores: list[dict], af_abraom) -> tuple[str, str]:
    """Devolve (relatorio_medico, fonte_relatorio). Falha silenciosa -> texto pronto."""
    provedor = _provedor()
    if provedor:
        chave = (provedor,) + _chave(gene, mudanca, escore, classe, fatores, af_abraom)
        with _MEMORIA_TRAVA:
            guardado = _MEMORIA.get(chave)
        if guardado:
            return guardado, _FONTES[provedor]
        try:
            chamar = globals()[_CHAMADAS[provedor]]
            texto = chamar(gene, mudanca, escore, escala, classe, fatores, af_abraom)
            texto = _limpar_markdown(texto or "")
            if texto:
                with _MEMORIA_TRAVA:
                    _MEMORIA[chave] = texto
                return texto, _FONTES[provedor]
        except Exception as exc:  # cota, chave inválida, rede, tempo esgotado etc.
            print(f"[resumo] DIA ({provedor}) indisponível ({exc!r}); usando texto pronto")
    return _texto_pronto(gene, mudanca, escore, escala, classe, fatores, af_abraom), FONTE_TEXTO
