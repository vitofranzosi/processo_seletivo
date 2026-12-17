# Liberação dos comunicados do Edital em produção — estado das condições

*16/12/2026, com a implementação da [spec 192](../specs/192-comunicados-do-edital/spec.md). Este é o
registro que a FR-9480 pede: enquanto ele não disser que L-1 e L-2 estão cumpridas, a chave
`COMUNICADOS_DO_EDITAL` **continua desligada em produção**.*

*Estado em 17/12/2026: **L-2 cumprida** pelo aceite escrito do risco; **L-1 não cumprida** — a suspensão
e a retomada das inscrições estão na spec 194, em implementação no PR #629, ainda sem merge. A chave
continua desligada.*

## Onde a condição mora no código

- `backend/config/settings/base.py`: `COMUNICADOS_DO_EDITAL` nasce **ligada** (`true`) fora de produção.
- `backend/config/settings/production.py`: nasce **desligada** (`_booleano("COMUNICADOS_DO_EDITAL",
  "false")`). Ligá-la é variável de ambiente, e não mudança de código (FR-9481).
- `backend/tests/test_configuracao_producao.py::test_os_comunicados_do_edital_vem_desligados_em_producao`
  prende o padrão.

Desligada, a gestão não mostra nenhuma ação de comunicado, as rotas da gestão respondem 404 e o comando
recusa; os comunicados já publicados continuam na página pública.

## L-1 — procedimento seguro para uma suspensão real (Q-COM-7)

**Não cumprida.** A auditoria de suspensão, retomada e cancelamento (frente B, 16/12/2026, branch
`claude/auditoria-suspensao-retomada-f1d37a`, `doc/auditoria-suspensao-retomada-e-cancelamento-2026-12-16.md`)
concluiu que o GPS **não tem** hoje procedimento seguro para interromper de fato o recebimento das
inscrições: o comunicado não interrompe nada, o cancelamento não volta, e uma Retificação que simule o
fim das inscrições diz "encerradas" onde se quis "suspensas". As decisões Q-SUS-1 a Q-SUS-11 estão
pendentes, e a spec da frente B ainda não existe.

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

**O que o aceite não faz.** Não decide a G-2: as cinco perguntas à área jurídica e ao encarregado de
dados continuam abertas, e o ato de restrição continua por especificar. Se um dia forem respondidas, a
restrição entra como feature própria, e este aceite deixa de ser a base da L-2.

Antes do aceite, esta seção dizia **"Não cumprida"**: a G-2 pendente e a alternativa do aceite escrito.

## Para liberar

1. Registrar aqui, com data e referência, que L-1 e L-2 estão cumpridas (ou o aceite escrito da L-2).
2. Ligar `COMUNICADOS_DO_EDITAL=true` no ambiente de produção.
3. Na mesma entrega, a nota das Novidades do GPS em
   `backend/processo_seletivo/novidades/novidades.toml`, segundo
   [curadoria-das-novidades.md](curadoria-das-novidades.md) (FR-9478) — **e só então**: com a chave
   desligada, a nota anunciaria o que não existe em produção.
4. Atualizar a Visão do Sistema, que hoje diz que a funcionalidade está desligada em produção.
