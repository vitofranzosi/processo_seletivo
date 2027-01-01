#!/bin/sh
# Roda a prova num banco que o pytest cria e apaga. Uso: DB_USER=<superusuário local> PROVA_SAIDA=<pasta> ./rodar.sh
set -eu
aqui=$(cd "$(dirname "$0")" && pwd)
cd "$aqui/../../../backend"
export LC_ALL="${LC_ALL:-pt_BR.UTF-8}" TEST_DB_ENGINE=postgresql DB_NAME="${DB_NAME:-ps_jornada_aud}"
export DB_RUNTIME_USER="${DB_RUNTIME_USER:-$DB_USER}" DB_HOST="${DB_HOST:-localhost}"
exec .venv/bin/python -m pytest -c pyproject.toml --rootdir=. "$aqui/${ARQUIVO:-prova_da_jornada.py}" -x -q "$@"
