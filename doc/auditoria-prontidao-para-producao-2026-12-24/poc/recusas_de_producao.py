"""Conta quantas rodadas de `check` são precisas até as settings de produção carregarem."""

import os, re, subprocess, sys

S = sys.argv[1]
valores = {
    "DJANGO_SECRET_KEY": "k9" * 40 + "abcdefghij",
    "DJANGO_ALLOWED_HOSTS": "gps.exemplo.test",
    "ARQUIVOS_CANDIDATOS_RAIZ": S + "/arquivos",
    "DJANGO_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
    "DEFAULT_FROM_EMAIL": "nao-responda@exemplo.test",
    "EMAIL_HOST": "smtp.exemplo.test",
    "PORTAL_ATRAS_DE_PROXY": "true",
    "PORTAL_ATENDIMENTO": "selecao@exemplo.test",
    "GESTAO_PROVEDOR_INSTITUCIONAL": "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes",
    "LDAP_IFES_CA_ARQUIVO": S + "/segredos/ca.pem",
    "LDAP_IFES_BIND_SENHA_ARQUIVO": S + "/segredos/bind.senha",
    "LDAP_IFES_URIS": "ldaps://ldap.exemplo.test:636",
    "LDAP_IFES_MODO_TLS": "ldaps",
    "LDAP_IFES_BASE_DN": "dc=exemplo,dc=test",
    "LDAP_IFES_BIND_DN": "cn=gps,dc=exemplo,dc=test",
    "LDAP_IFES_ATRIBUTO_NOME": "displayName",
    "LDAP_IFES_ATRIBUTO_EMAIL": "mail",
    "LDAP_IFES_FILTRO_CONTA": "(sAMAccountName=%s)",
    "LDAP_IFES_ATRIBUTO_IDENTIFICADOR": "objectGUID",
    "LDAP_IFES_LIMITE_LOGIN": "5",
    "LDAP_IFES_LIMITE_ORIGEM": "30",
    "LDAP_IFES_JANELA_SEGUNDOS": "900",
    "GESTAO_SESSAO_DURACAO_MAXIMA_MINUTOS": "480",
    "GESTAO_SESSAO_INATIVIDADE_MINUTOS": "30",
    "API_AUTHENTICATION_CLASSES": "rest_framework.authentication.RemoteUserAuthentication",
    "DB_RUNTIME_PASSWORD": "diag-runtime-local",
}
base = {
    k: v
    for k, v in os.environ.items()
    if not k.startswith(
        (
            "DJANGO_",
            "DB_",
            "LDAP_",
            "EMAIL",
            "PORTAL",
            "GESTAO",
            "API_",
            "ARQUIVOS",
            "INTERFACE",
            "DEFAULT_FROM",
        )
    )
}
base.update(
    DJANGO_SETTINGS_MODULE="config.settings.production",
    DB_NAME="ps_diag_1eda42",
    DB_RUNTIME_USER="ps_diag_runtime",
)
postos, rodada = {}, 0
while True:
    rodada += 1
    r = subprocess.run(
        ["uv", "run", "python", "manage.py", "check"],
        env={**base, **postos},
        capture_output=True,
        text=True,
    )
    saida = (r.stderr + r.stdout).strip().splitlines()
    ultima = saida[-1] if saida else ""
    m = re.search(r"ImproperlyConfigured: ([A-Z_/]+):", ultima)
    if not m:
        print(f"rodada {rodada}: {ultima[:160]}")
        break
    nomes = m.group(1).split("/")
    print(f"rodada {rodada}: recusa por {m.group(1)}")
    novos = [n for n in nomes if n in valores and n not in postos]
    if not novos:
        print("   sem valor a oferecer:", ultima[:300])
        break
    for n in novos:
        postos[n] = valores[n]
print("variáveis postas:", len(postos))
