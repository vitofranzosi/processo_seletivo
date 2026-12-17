# Quickstart: Envio real de e-mail na homologação, com cópia no coletor

## Testes da entrega

Contra o PostgreSQL do compose, num banco próprio (`DB_NAME=ps_195`):

```bash
docker compose exec app sh -c 'TEST_DB_ENGINE=postgresql DB_NAME=ps_195 \
  DB_RUNTIME_USER=$POSTGRES_USER DB_RUNTIME_PASSWORD=$POSTGRES_PASSWORD \
  python -m pytest tests/unit/test_correio_de_homologacao.py tests/test_configuracao_producao.py \
  tests/integration/avisos/test_despacho_falhas.py tests/unit/test_configuracao_de_correio.py'
```

`tests/test_compose_do_correio.py` lê o `compose.yaml` da raiz, que o container não monta. Ele
roda no CI, ou no container com o arquivo montado:

```bash
docker compose run --rm --no-deps -v "$PWD/compose.yaml:/app/compose.yaml:ro" app \
  python -m pytest tests/test_compose_do_correio.py
```

A suíte inteira fica para o CI.

## Jornada demonstrável, no compose local

1. No `backend/.env`: `EMAIL_HOST`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=true`, a conta, um
   `DEFAULT_FROM_EMAIL` autorizado e `CORREIO_REAL_PERMITIDOS=<sua caixa>`.
2. `docker compose up -d app`, para recriar o container com o `.env`.
3. Conexão, STARTTLS e conta, sem enviar:

   ```bash
   docker compose exec app python manage.py shell -c "from processo_seletivo.shared.correio_de_homologacao import EmailBackend as B; c = B(); c.real.open(); c.real.close(); print('ok')"
   ```

4. `docker compose exec app python manage.py sendtestemail <sua caixa>`: chega na caixa (confira o
   spam) **e** em <http://localhost:8025>.
5. Peça o código de acesso no portal com a sua caixa e com um endereço fora da lista: o primeiro nas
   duas caixas, o segundo só no Mailpit (SC-3500).

## Atualização da homologação (CEF-GPS) — a ordem importa

1. Merge desta entrega na `main`.
2. No servidor, editar o `backend/.env`: os `EMAIL_*` do SMTP institucional, o remetente autorizado
   e `CORREIO_REAL_PERMITIDOS`. A linha `DJANGO_EMAIL_BACKEND` pode ficar como está: no compose,
   quem a define é o `compose.yaml`.
3. `/root/cef-gps-update.sh --update`.

**Não preencha a conta antes do código novo.** O compose antigo forçava só servidor, porta e TLS; com
a conta no `.env`, o Django tentaria autenticar no Mailpit, e todo envio falharia (T-002 da
[pesquisa](research.md)).

O cron do despacho dos avisos não muda: ele roda dentro do container `app` e herda o correio de
homologação.

## Desligar o envio real

Esvazie `CORREIO_REAL_PERMITIDOS` e rode o script de novo. Tudo volta a ir só ao Mailpit.
