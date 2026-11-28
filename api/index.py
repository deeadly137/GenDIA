"""Entrada da Vercel: expõe o app FastAPI do GenDIA (API + telas em web/dist)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.api.app import app  # noqa: E402,F401
