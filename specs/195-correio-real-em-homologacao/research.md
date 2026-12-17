# Research: Envio real de e-mail na homologação, com cópia no coletor

As decisões do usuário e da revisão estão na spec (D-001 a D-005). Aqui ficam as questões técnicas.
O diagnóstico completo do correio, com os achados A-1 a A-8, está no
[estudo](../../doc/estudo-envio-real-de-email-2026-12-17.md).

## T-001 — Onde a falha do servidor real precisa aparecer

O despacho da `066` abre a conexão uma vez (`get_connection().open()`) e trata a exceção dali como
`ConexaoNaoAbriu`: nenhuma tentativa é registrada, e o comando sai com código diferente de zero. A
exceção levantada **dentro** de `send_messages` é classificada por `avisos/domain/resposta.py`:
`ConnectionRefusedError`, `gaierror` e timeout viram "indeterminada", que não se reenvia sozinha; as
falhas de abertura do `smtplib` (`SMTPAuthenticationError` e afins) viram "temporária", e gastam uma
tentativa. Para a homologação se comportar como a produção, a falha de abrir o servidor real tem de
subir no `open()` (FR-9720).

**Decisão**: abrir o real no `open()` quando há lista. Confirmado por teste que falha sem a mudança
(`test_no_correio_de_homologacao_o_real_que_nao_abre_tambem_nao_registra_tentativa`).

## T-002 — Por que o coletor recebe usuário e senha vazios explicitamente

O backend SMTP do Django usa `EMAIL_HOST_USER` e `EMAIL_HOST_PASSWORD` quando o argumento vem
`None`, e autentica sempre que há usuário. O Mailpit, sem configuração de autenticação, não anuncia
`AUTH`, e o `smtplib` recusaria o login: com a conta institucional no `.env`, **todo** envio ao
coletor falharia. Passar `username=""` e `password=""` desliga a autenticação só no coletor
(FR-9723).

Consequência para a atualização da homologação: com o compose antigo, que forçava só servidor, porta
e TLS, preencher a conta no `.env` derrubaria o envio ao Mailpit. Por isso a ordem segura do
quickstart é atualizar o código **antes** de preencher a conta.

## T-003 — Conferir a configuração na subida e no backend

A conferência no backend só acontece no primeiro envio, e derruba todo envio, inclusive o que iria
só ao coletor (D-005). A conferência na carga das settings recusa a subida com o nome da variável.
O backend mantém a sua, porque testes e chamadores podem sobrepor as settings depois da carga.

## T-004 — Por que não um relay do Mailpit

O Mailpit repassa mensagens por `MP_SMTP_RELAY_*`, com `MP_SMTP_RELAY_MATCHING` para uma lista. É a
forma sem código (Caminho 1 do estudo), e foi descartada pela D-001: a aplicação veria a aceitação
do Mailpit, e não a do servidor institucional.
