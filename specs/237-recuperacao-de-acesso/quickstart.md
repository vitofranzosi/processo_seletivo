# Quickstart: Recuperação de acesso (237)

Roteiro para conferir pelas telas, sem banco nem terminal além de subir o ambiente. Pessoas: Ana, candidata convocada; Lúcia, com o papel Apoio ao atendimento; Paulo, Gestor. Os e-mails saem em <http://localhost:8025> no compose, ou no terminal do `runserver`.

## 1. A Ana volta à conta

1. Como Lúcia: Apoio ao atendimento, procure a Ana, "Recuperar o acesso". Informe o e-mail novo, a prova, quando ela pediu e o motivo.
   **Espere**: "à espera de outra pessoa", sem botão de aprovar. Um aviso em cada e-mail da conta.
2. Como Ana, com o e-mail antigo ainda aberto noutro navegador. **Espere**: continua dentro.
3. Como Paulo: abra a mesma página, leia os fatos e aprove.
4. Como Ana, em janela anônima: entre com o e-mail novo, informe o código e o CPF.
   **Espere**: Minhas inscrições, com a convocação. No outro navegador, a página pede entrada.
5. Envie o documento da convocação. **Espere**: aceito, com o prazo de antes.
6. Como Paulo, na página da pessoa: só o e-mail novo na conta, e a recuperação com os quatro instantes.

## 2. O e-mail que saiu

1. Com o e-mail antigo da Ana, peça o código e informe-o. **Espere**: conta nova e vazia, sem convite.
2. Como Bruno, com dois e-mails: remova o antigo e repita. **Espere**: o mesmo; e a sessão dele continua.

## 3. Quando não dá certo

| Tente | Espere |
|---|---|
| Aprovar o próprio pedido, como Gestora | Recusa |
| Entrar com o e-mail novo antes da aprovação | Conta nova, sem convite |
| Encerrar a aprovação e entrar | Conta nova, sem convite |
| CPF errado cinco vezes | Conta própria; com outro código, o convite volta |
| Ana já tinha uma conta vazia com o e-mail novo | "Já participou antes?", código, CPF, e resta uma conta |
| E-mail novo que já tem inscrição em outra conta | "Este e-mail não pode ser usado, peça outro" |
| Conta só com inscrição começada | A página diz que não há o que recuperar |
| Procurar a Ana pelo e-mail novo, com a conta vazia e o CPF informado | A página leva à conta com a inscrição |

## Testes

```bash
cd backend && PYTEST_ADDOPTS="tests/integration/identidade tests/integration/apoio tests/integration/avisos tests/acceptance/portal" make test-pg DB_NAME=ps_237
```

A jornada inteira, no navegador: `tests/navegador/test_jornada_da_recuperacao.py`, com o grupo `navegador`.
