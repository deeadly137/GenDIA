"""Módulo de dados do MODY: pipeline e validação de features."""

from .pipeline import executar_pipeline
from .validacao import validar_features

__all__ = ["executar_pipeline", "validar_features"]
