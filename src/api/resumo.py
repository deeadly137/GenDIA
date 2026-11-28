"""Resumo médico: Gemini (google-genai) com fallback de texto pronto.

- Execução real: modelo ``gemini-3.6-flash`` (env ``MODY_GEMINI_MODELO``).
- Sem chave (``GEMINI_API_KEY``), com erro/cota ou com ``MODY_GEMINI_DESATIVADO=1``,
  usa texto pronto determinístico — os testes nunca exigem chave.
- Segurança: nenhuma das duas fontes recomenda mudar/interromper insulina.
"""
from __future__ import annotations

import os

FONTE_GEMINI = "gemini"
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


def _gemini_ativo() -> bool:
    if os.environ.get("MODY_GEMINI_DESATIVADO", "").strip() in {"1", "true", "True"}:
        return False
    return bool(os.environ.get("GEMINI_API_KEY", "").strip())


def _texto_pronto(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                  fatores: list[dict], af_abraom) -> str:
    partes = [
        f"Variante {gene} {mudanca}: escore de evidências {escore:.2f} ({escala}), "
        f"classificada como {_CLASSE_TEXTO.get(classe, classe)}."
    ]
    if fatores:
        partes.append("Evidências consideradas: " + "; ".join(
            f"{f.get('nome', '?')} — {f.get('efeito', '?')}" for f in fatores[:5]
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


def _chamar_gemini(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                   fatores: list[dict], af_abraom) -> str | None:
    from google import genai  # import tardio: dependência opcional em execução

    timeout_ms = int(os.environ.get("MODY_GEMINI_TIMEOUT_MS", "45000"))
    cliente = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"timeout": timeout_ms},
    )
    lista_fatores = "\n".join(
        f"- {f.get('nome', '?')}: {f.get('efeito', '?')}" for f in fatores
    ) or "- (sem fatores)"
    pedido = (
        "Você é um assistente educacional de triagem genética para diabetes MODY. "
        "Resuma, em português clínico claro e em no máximo 4 frases, para um profissional "
        "de saúde, o que os dados abaixo sugerem sobre a variante. Regras obrigatórias: "
        "nunca afirme um diagnóstico; nunca recomende iniciar, mudar, reduzir ou "
        "interromper qualquer medicação, inclusive insulina; deixe explícita a "
        "incerteza quando a classe for VUS; não trate ausência de registro em um "
        "banco populacional como evidência de patogenicidade: isso é dado ausente.\n\n"
        f"Gene: {gene}\n"
        f"Mudança proteica: {mudanca}\n"
        f"Classe calculada: {_CLASSE_TEXTO.get(classe, classe)}\n"
        f"Escore de evidências (0 a 1; 0,5 = neutro): {escore:.2f} — {escala}\n"
        f"Frequência no ABraOM (brasileiros): {af_abraom if af_abraom else 'sem registro na base brasileira; dado ausente, não evidência de patogenicidade'}\n"
        f"Fatores:\n{lista_fatores}"
    )
    modelo = os.environ.get("MODY_GEMINI_MODELO", "gemini-3.6-flash").strip()
    resposta = cliente.models.generate_content(model=modelo, contents=pedido)
    texto = (resposta.text or "").strip()
    return texto or None


def gerar_resumo(gene: str, mudanca: str, escore: float, escala: str, classe: str,
                 fatores: list[dict], af_abraom) -> tuple[str, str]:
    """Devolve (relatorio_medico, fonte_relatorio). Falha silenciosa -> texto pronto."""
    if _gemini_ativo():
        try:
            texto = _chamar_gemini(gene, mudanca, escore, escala, classe, fatores, af_abraom)
            if texto:
                return texto, FONTE_GEMINI
        except Exception as exc:  # cota, chave inválida, rede etc.
            print(f"[resumo] Gemini indisponível ({exc!r}); usando texto pronto")
    return _texto_pronto(gene, mudanca, escore, escala, classe, fatores, af_abraom), FONTE_TEXTO
