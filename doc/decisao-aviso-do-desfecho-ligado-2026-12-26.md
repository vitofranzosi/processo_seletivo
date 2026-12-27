# Decisão — O e-mail de que a comissão já decidiu, ligado por padrão (26/12/2026)

*Decisão do usuário em 26/12/2026 ("Liga"). É a decisão 18 da
[lista da força-tarefa](../specs/225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md).*

## O que mudou

`AVISOS_DE_DESFECHO` passa a vir **ligada por padrão em todo ambiente**, produção inclusive
(`backend/config/settings/base.py`). Quem registra a decisão sobre um convocado passa a ver, também em
produção, a opção *"Avisar a pessoa por e-mail"*, que continua vindo desmarcada.

**Não é o e-mail da convocação.** Esse, o da `214`, sai sozinho quando a convocação é publicada, e já
vinha ligado desde 15/11, com a chave geral.

## Por quê

Sem ele, a pessoa só descobre que há decisão se entrar no portal. A mensagem diz que há resultado
registrado, nunca qual, e leva à área do candidato.

## O que a decisão substitui

A FR-6437 e a FR-6440 da [`156`](../specs/156-comunicacao-do-desfecho/spec.md), que condicionavam a
ligação às pendências institucionais PI-1 a PI-6. O usuário a ligou **antes** da validação de LGPD, como
fez em 15/11 com os demais avisos
([registro](decisao-avisos-ligados-por-padrao-2026-11-15.md)).

## O que continua valendo

- As pendências PI-1 a PI-6 **continuam abertas e recomendadas**: ligar a chave não afirma que alguém
  validou o envio. Elas deixam de ser condição.
- A chave só vale com `AVISOS_AOS_CANDIDATOS` também ligada. `AVISOS_DE_DESFECHO=false` a desliga.
- Decisão registrada antes de ligar não gera aviso retroativo.
