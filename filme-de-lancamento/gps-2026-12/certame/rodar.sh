#!/bin/sh
# Reconstrói o certame do filme do zero, fase a fase, e guarda uma cópia do banco em cada momento
# (out/bancos/certame-<fase>.dump). Uso, a partir desta pasta: sh rodar.sh
# O banco `ps_gps_certame` é DESTE filme: o roteiro o apaga e recria.
set -e
AQUI=$(cd "$(dirname "$0")" && pwd)
BANCOS="$AQUI/../out/bancos"; mkdir -p "$BANCOS" "$AQUI/../out/arquivos-certame"
export LC_ALL=pt_BR.UTF-8 DJANGO_SETTINGS_MODULE=config.settings.development DB_NAME=ps_gps_certame \
  DB_USER=$USER DB_RUNTIME_USER=$USER DB_RUNTIME_PASSWORD= AVISOS_AOS_CANDIDATOS=false \
  ARQUIVOS_CANDIDATOS_RAIZ="$AQUI/../out/arquivos-certame"
cd "$AQUI/../../../backend"
dropdb --if-exists ps_gps_certame && createdb ps_gps_certame
uv run python manage.py migrate -v0 && uv run python manage.py semear_unidades
for f in f0 f1 f2 f3 f4 f5 f5b f6 f7 f8 f9c f9a f9d f9b f9e; do
  uv run python "$AQUI/reproduzir.py" $f 2>&1 | tail -1
  pg_dump -Fc ps_gps_certame > "$BANCOS/certame-$f.dump"
done
