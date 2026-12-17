# Liberação dos comunicados do Edital em produção — estado das condições

*16/12/2026, com a implementação da [spec 192](../specs/192-comunicados-do-edital/spec.md). Este é o
registro que a FR-9480 pede: enquanto ele não disser que L-1 e L-2 estão cumpridas, a chave
`COMUNICADOS_DO_EDITAL` **continua desligada em produção**.*

***Liberados em 17/12/2026.** L-1 cumprida pela spec 194 (PR #629, mergeado em 17/12), por decisão do
usuário sobre a Q-SUS-10; L-2 cumprida pelo aceite escrito do risco, estendido no mesmo dia ao motivo
da suspensão das inscrições. As chaves `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` passaram a
nascer ligadas em produção. A G-2 continua sem decisão (§ L-2).*

*Antes, em 17/12: L-2 cumprida e L-1 não cumprida, com a 194 ainda em implementação; a chave desligada.*

## Onde a condição mora no código

- `backend/config/settings/base.py`: `COMUNICADOS_DO_EDITAL` nasce **ligada** (`true`) fora de produção.
- `backend/config/settings/production.py`: nasce **ligada** desde a liberação
  (`_booleano("COMUNICADOS_DO_EDITAL", "true")`), e com ela a `SUSPENSAO_DAS_INSCRICOES` da 194. Até a
  liberação nasciam desligadas, e ligá-las era variável de ambiente (FR-9481); desligar continua sendo.
- `backend/tests/test_configuracao_producao.py::test_os_comunicados_e_a_suspensao_vem_ligados_em_producao`
  prende o padrão.

Desligada, a gestão não mostra nenhuma ação de comunicado, as rotas da gestão respondem 404 e o comando
recusa; os comunicados já publicados continuam na página pública.

## L-1 — procedimento seguro para uma suspensão real (Q-COM-7)

**Cumprida em 17/12/2026, pela spec 194.** O usuário decidiu a Q-SUS-10 ao liberar ("Liberar os
dois", na sessão da 194, em 17/12): a L-1 se cumpre só com a suspensão e a retomada das inscrições, sem
a suspensão do Edital inteiro nem o documento do cancelamento, que seguem como incremento 2 da auditoria.
A 194 dá o ato que para de fato o recebimento, com documento publicado e aviso, e o ato que o devolve;
a orientação do rascunho do comunicado diz que ele não interrompe as inscrições e leva ao ato (FR-9690).

Antes da 194, esta seção dizia **"Não cumprida"**: a auditoria de suspensão, retomada e cancelamento (frente B, 16/12/2026, branch
`claude/auditoria-suspensao-retomada-f1d37a`, `doc/auditoria-suspensao-retomada-e-cancelamento-2026-12-16.md`)
concluiu que o GPS **não tem** hoje procedimento seguro para interromper de fato o recebimento das
inscrições: o comunicado não interrompe nada, o cancelamento não volta, e uma Retificação que simule o
fim das inscrições diz "encerradas" onde se quis "suspensas". As decisões Q-SUS-1 a Q-SUS-11 estão
pendentes, e a spec da frente B ainda não existia.

**O risco que a chave evita**: com a funcionalidade em produção e sem a L-1, a saída mais rápida para
"suspender as inscrições" seria escrever um comunicado — e o sistema continuaria recebendo.

## L-2 — a G-2 decidida, ou o risco aceito por escrito (Q-COM-11)

**Cumprida em 17/12/2026, pelo aceite escrito do risco**, e não pela decisão da G-2. O responsável pelo
produto escreveu, na sessão de desenvolvimento de 17/12/2026: *"aceito o risco da G-2 por escrito."*

**O risco aceito.** Um comunicado publicado com dado pessoal que não seja CPF — nome ligado a uma
condição, endereço, telefone, condição de saúde, lista de pessoas — fica na página pública **para
sempre**: não há, no GPS, caminho para restringir a disponibilidade pública de um documento publicado, e
o ato de restrição continua só desenhado (spec, § *Decisões de governança*, G-2). O que reduz o risco, e
continua valendo:

- a detecção de CPF válido (FR-9461), que **recusa** a publicação com CPF;
- a frase, na tela do rascunho, de que a detecção é só de CPF e de que os outros dados pessoais são
  responsabilidade de quem escreve e de quem publica;
- a prévia assinada: quem publica lê o documento exato antes de publicar, e qualquer mudança exige
  prévia nova;
- o tornar sem efeito, com substituto, que corrige o texto vigente — e não tira o anterior do ar.

**O aceite vale também para a suspensão das inscrições** (decisão do usuário ao liberar, 17/12/2026).
O motivo da suspensão é texto livre num documento publicado que não se apaga, e a 194 o deixou
indisponível em produção até a G-2 decidida ou o risco aceito por escrito (`QE-4` da 194). O que reduz
o risco ali é o mesmo: a detecção de CPF válido, a orientação ao lado do campo e a prévia que quem
publica lê antes de publicar.

**O que o aceite não faz.** Não decide a G-2: as cinco perguntas à área jurídica e ao encarregado de
dados continuam abertas, e o ato de restrição continua por especificar. Se um dia forem respondidas, a
restrição entra como feature própria, e este aceite deixa de ser a base da L-2.

Antes do aceite, esta seção dizia **"Não cumprida"**: a G-2 pendente e a alternativa do aceite escrito.

## A liberação (17/12/2026)

1. Este registro diz que L-1 e L-2 estão cumpridas, com a data e a decisão de cada uma.
2. `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` nascem ligadas em `production.py`. Um ambiente que
   precise desligá-las põe a variável em `false`.
3. Na mesma entrega, as notas das Novidades do GPS em
   `backend/processo_seletivo/novidades/novidades.toml`, segundo
   [curadoria-das-novidades.md](curadoria-das-novidades.md) (FR-9478): uma para os comunicados e uma para
   a suspensão.
4. A Visão do Sistema descreve as duas como implementadas e ligadas.
