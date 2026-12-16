# Quickstart: validar a 191

## Testes da feature

Só os arquivos da feature, contra PostgreSQL, pelo container:

```bash
docker compose up -d db correio
docker compose run --rm --no-deps -T app sh -c 'cd /app/backend && \
  TEST_DB_ENGINE=postgresql DB_RUNTIME_USER="$POSTGRES_USER" DB_RUNTIME_PASSWORD="$POSTGRES_PASSWORD" \
  DB_NAME=ps_191 uv run --no-sync pytest -q -n 4 --dist worksteal \
  tests/portal/test_pendencia_de_identificacao.py tests/portal/test_evidencia_de_identificacao.py \
  tests/integration/identidade/test_campo_da_data.py tests/integration/identidade/test_nascimento_no_nucleo.py \
  tests/acceptance/portal/test_minhas_inscricoes.py tests/portal/test_cancelamento_no_portal.py \
  tests/test_citacoes_de_requisito.py'
```

O calendário e a máscara pedem o grupo `navegador` (`tests/navegador/test_campo_da_data.py`). Sem
ele, o módulo pula.

## Roteiro manual

### Pendência de identificação

1. Monte um caso de CPF coincidente: duas contas, com e-mails diferentes, inscritas no mesmo Edital
   com o mesmo CPF.
2. Entre com uma delas e abra "Minhas inscrições". **Esperado**: você cai em "Identificação da
   inscrição", com o bloco "➜ Confirme sua identidade" no topo, o motivo, o prazo e o envio.
3. Leia a tela. **Esperado**: nenhuma menção a Perfil, protocolo ou e-mail da outra conta, nem às
   palavras "coincidência", "duplicidade", "outra pessoa", "fraude" ou "irregular".
4. Escolha "Ver todas as minhas inscrições". **Esperado**: a lista abre, com o bloco da pendência no
   topo. Abra "Minhas inscrições" de novo pelo menu: a lista abre, sem desvio.
5. Saia e entre de novo. **Esperado**: "Minhas inscrições" leva à pendência outra vez.
6. Com as inscrições abertas, veja a seção "Se você não quer esta inscrição" e siga "Cancelar esta
   inscrição". **Esperado**: a tela de consequências da `190`. Conclua o cancelamento. **Esperado**:
   a pendência desaparece da lista e não há mais redirecionamento.
7. Com outra conta, envie o documento. **Esperado**: a tela fica neutra ("Documento recebido") e a
   lista deixa de redirecionar.

### Data de nascimento

1. Entre com uma conta nova e vá se inscrever, até "Seus dados".
2. Digite `07031998`. **Esperado**: `07/03/1998`.
3. Apague tudo e cole `1998-03-07`. **Esperado**: `07/03/1998`.
4. Toque no ícone de calendário dentro do campo: década, ano, mês e dia. **Esperado**: a data no campo, o
   diálogo fechado e o foco no campo, em no máximo quatro escolhas.
5. Repita só com teclado (Tab, setas, Enter, Esc) e a 375 px.
6. Desligue o JavaScript. **Esperado**: o campo de texto da `180`, sem botão.
