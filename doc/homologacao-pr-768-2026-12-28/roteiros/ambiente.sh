set -a
. "$RAIZ/backend/.env"   # os papéis do PostgreSQL local
export LC_ALL=pt_BR.UTF-8 DJANGO_SETTINGS_MODULE=homolog_settings
DB_NAME=ps_homolog_768 POSTGRES_DB=ps_homolog_768 DB_HOST=localhost
INTERFACE_SELETOR_IDENTIDADE=true CENARIOS_DE_TREINAMENTO=true
ARQUIVOS_CANDIDATOS_RAIZ=$PASTA/arquivos
DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend EMAIL_HOST=127.0.0.1 EMAIL_PORT=8768 EMAIL_USE_TLS=false EMAIL_TIMEOUT=5
EMAIL_HOST_USER= EMAIL_HOST_PASSWORD=
DEFAULT_FROM_EMAIL="GPS <gps@homolog.test>"
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,testserver
PYTHONPATH=$RAIZ/backend:$PASTA/roteiros
set +a
cd $RAIZ/backend
