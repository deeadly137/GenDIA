#!/usr/bin/env bash
# MODY — um comando sobe a aplicação (instala ambiente local isolado se preciso).
# Uso:
#   ./run.sh            # cria/usa .venv local, instala dependências e sobe a API em :8000
#   ./run.sh teste      # roda os testes automáticos (tests/)
set -euo pipefail
cd "$(dirname "$0")"

# Python 3.13 foi o ambiente testado; cai para o python3 padrão se necessário.
if command -v python3.13 >/dev/null 2>&1; then
    PY=python3.13
else
    PY=python3
fi

if [ ! -d .venv ]; then
    echo "[run] criando ambiente virtual local .venv..."
    "$PY" -m venv .venv
fi

if [ "${1:-}" = "teste" ]; then
    .venv/bin/pip install -q -r requirements-dev.txt
    exec .venv/bin/python -m pytest tests/ -q
fi

.venv/bin/pip install -q -r requirements-dev.txt
GENDIA_AUTH="${GENDIA_AUTH:-1}" exec .venv/bin/uvicorn src.api.app:app --host 0.0.0.0 --port 8000
