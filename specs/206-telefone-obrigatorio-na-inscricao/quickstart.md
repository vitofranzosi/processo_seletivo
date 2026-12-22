# Roteiro de verificação: Telefone obrigatório no envio da inscrição

## Preparação

Banco próprio da worktree (ver o CLAUDE.md: `DB_NAME` como variável do `make`):

```bash
cd backend && make preparar DB_NAME=ps_206
```

Um Edital com inscrições abertas (o `seed_demo` serve) e o portal no navegador. O código de acesso
sai no terminal do `runserver`.

## Testes automatizados

```bash
cd backend && make lint check
cd backend && make test-pg DB_NAME=ps_206 PYTEST_ADDOPTS="tests/unit/inscricoes tests/integration/inscricoes tests/integration/portal"
```

Depois, a suíte inteira uma vez: a regra nova alcança todo teste que envia inscrição pelo comando.

```bash
cd backend && make test-pg DB_NAME=ps_206
```

## Percurso manual

1. **Sem telefone** (história 1): abrir uma vaga, deixar o telefone em branco e acionar "Revisar
   inscrição": o navegador segura na tela, com o foco no campo. O rótulo não diz "opcional", e a frase
   de finalidade está logo abaixo.
2. **Guardar sem telefone** (história 2): com o telefone em branco, trocar a modalidade: a escolha é
   guardada e a lista de documentos muda, sem recusa.
3. **Número inventado**: digitar `(00) 99999-0000` e `(27) 99999-9999`: os dois são recusados, e o
   que foi digitado continua no campo.
4. **Enviar**: informar `(27) 99999-0000`, anexar os documentos, revisar e enviar: o comprovante traz
   o telefone.
5. **Não digitar de novo** (história 3): com a mesma pessoa, abrir uma vaga em outro Edital: o campo
   vem preenchido. Trocar o número e enviar: a inscrição anterior continua com o antigo.
6. **Rascunho de antes**: no shell, apagar o telefone de um rascunho e abrir a revisão pelo endereço:
   a linha "Telefone — Falta informar", com o link, e nenhum botão de envio.
7. **Gestão** (história 4): abrir o detalhe de uma inscrição enviada pelo `seed_demo` de antes, sem
   telefone: "Não informado". Abrir o da enviada no passo 4: o número.

## Fora do GPS

A finalidade do telefone — contato da comissão com o candidato sobre a seleção — entra em onde a
instituição registra o tratamento de dados pessoais. É a resposta 5 de "Operação e ajuda" da spec, e
quem faz é a pessoa responsável pelos dados na instituição.
