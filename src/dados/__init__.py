"""Módulo de dados do MODY: pipeline e validação de features.

Importação sob demanda: a API usa só ``src.dados.escopo`` e não deve carregar o
pipeline (que depende do pyarrow, ausente na Vercel).
"""

__all__ = ["executar_pipeline", "validar_features"]


def __getattr__(nome):
    if nome == "executar_pipeline":
        from .pipeline import executar_pipeline
        return executar_pipeline
    if nome == "validar_features":
        from .validacao import validar_features
        return validar_features
    raise AttributeError(nome)
