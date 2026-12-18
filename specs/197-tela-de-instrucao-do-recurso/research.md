# Research: Tela própria de instrução do recurso

**Feature**: [spec.md](spec.md) · **Plano**: [plan.md](plan.md) · **Data**: 2026-12-18

As decisões de produto estão na spec (D-001 a D-005), e as duas perguntas ao usuário também
(`Q-INS-1`, `Q-INS-2`). Aqui ficam as escolhas técnicas, medidas no código da `main` em `13b96316` e
na branch do #643 (`claude/instruir-recurso-sem-julgar`, em `680c452f`). Nenhuma delas pede decisão do
usuário.

## O estado medido

| O que | Onde | Medido |
|---|---|---|
| A porta da peça | `interface/views.py`, `_peca_para_julgar` | lê a peça, compara o escopo (404) e exige `recursos_admitir.PERMISSAO` (403) |
| A porta da lista | `interface/views.py`, `recursos_do_edital` | `obter_edital` (escopo, 404) e a mesma permissão de julgar |
| O envio | `interface/views.py`, `instruir_recurso` | entra por `_peca_para_julgar`; o domínio confere a base de novo |
| A base no ato | `recursos/application/instruir.py`, `instruir` | `pode_gerir_comissao` e `require_authorization_base(…, bases=BASES_DA_GESTAO_DA_COMISSAO)`, dentro da transação |
| O documento no ato | o mesmo | exige `inscricao:consultar` (`SEM_ALCANCE_DO_DOCUMENTO`) |
| A presidência | `comissoes/domain/autorizacao.py` | é vínculo (`MembroComissao`, função PRESIDENTE), e não papel: não tem `inscricao:consultar` |
| O Gestor | `interface/identidade.py`, `PAPEIS` | tem `comissao:gerir` **e** `inscricao:consultar` |
| A providência | `interface/andamento.py`, `_providencias_da_instrucao` | recursos admitidos, sem decisão e sem instrução; link para a peça (1) ou a lista de quem julga (N) |
| O #643 | a mesma função | `abre = self.alcance.julga`; sem o papel de julgar, a linha é impedida, sem link, com `RAZAO_DA_INSTRUCAO_SEM_JULGAR` |

**A instrução já é possível antes da admissibilidade.** O ato não confere juízo; só o desfecho
(decisão, ou juízo negativo) o recusa. A providência é que conta só os admitidos.

## R-001 — As views moram em módulo próprio

**Decisão.** `interface/instrucao_do_recurso.py`, com a lista, a tela e o envio. A rota do envio
mantém a URL e o nome (`recursos/<id>/instruir`, `interface:recurso-instruir`), e a view sai de
`views.py` para o módulo novo.

**Por quê.** `views.py` tem mais de treze mil linhas, e o módulo próprio deixa a separação das duas
funções visível no próprio arquivo: nada ali importa a porta de quem julga. Manter a URL do envio
evita quebrar o que já aponta para ela.

**Custo conhecido.** `tests/test_gramatica_das_portas.py` tem lista literal de módulos de view
(`MODULOS_DE_VIEW`). O módulo novo entra nela, e cada negativa dele ganha linha no inventário da
`033` (`specs/033-*/inventario-das-negativas.md`).

**Alternativa descartada.** Acrescentar as views a `views.py`, junto das de quem julga: mais barato
de escrever, e é o lugar onde a próxima pessoa reaproveitaria `_peca_para_julgar` por engano.

## R-002 — A porta: escopo, depois base

**Decisão.** Uma função `_peca_para_instruir(request, recurso_id)`:

1. sem sessão → pedir identificação;
2. a peça lida com o `select_related` que a tela usa; inexistente ou de outro escopo → `Http404`,
   indistinguíveis (FR-9952);
3. `base = pode_gerir_comissao(ator, processo)`; sem base →
   `require_authorization_base(False, bases=BASES_DA_GESTAO_DA_COMISSAO)`, que levanta o 403 com a
   frase da `033`.

A lista faz o mesmo sobre o Edital: `obter_edital` (escopo) e a base sobre `edital.processo`.

**Por quê.** É a pergunta que o ato já faz, com as constantes que já existem. A permissão de julgar
não aparece em lugar nenhum do módulo (FR-9951).

**A base volta da porta**, porque a tela e a trilha a usam: a tela, para decidir nada além de "entra"
(a base é condição de entrada, e não muda o que se mostra); a trilha, para registrar qual base
autorizou a leitura (FR-9958).

## R-003 — O envio troca de porta, e o domínio não muda

**Decisão.** `instruir_recurso` passa a entrar por `_peca_para_instruir`. O sucesso redireciona para a
tela de instrução, com `?instruido=1`; a recusa do domínio volta renderizada na tela de instrução,
com o que foi marcado e a razão digitada (UX-1651). A chave de idempotência continua a mesma.

**Por quê.** Quem julgava sem a base já era recusado pelo ato; quem tem a base e não julga passa a
alcançá-lo. O domínio (`recursos/application/instruir.py`) já está certo, e não muda, salvo o
predicado do R-004.

**A mensagem de sucesso não guarda estado.** `?instruido=1` só pede que a tela anuncie, no topo,
*"Instrução registrada"*, com o link para a lista do que foi anexado, logo abaixo. Essa lista vem do
banco, como sempre. É o padrão de retorno da `139`.

## R-004 — "Há parecer a anexar?" sai do ato, sem levantar

**Decisão.** `_exigir_parecer_instruivel` vira duas funções no mesmo módulo: `razao_sem_parecer(peca)`,
que devolve `""` ou a frase (`SEM_PARECER_A_INSTRUIR`, `PARECER_INEXISTENTE`), e a que levanta,
que passa a chamar a primeira.

**Por quê.** A tela precisa dizer *por que* não há parecer (FR-9953, caso de borda), com a mesma frase
que o ato usaria. Duas cópias das frases divergiriam.

**A tela não lê o texto do parecer.** Ela só pergunta se existe (FR-9954). O predicado já lê
`avaliacao.parecer` para isso; na deliberação, lê os textos para saber se há algum. Nenhum deles vai
para o contexto da tela.

## R-005 — A leitura na trilha é operação própria

**Decisão.** Operação nova, `RECURSO_INSTRUCAO_LER`, com rótulo em `interface/views.py::OPERACOES`
(*"Leitura do recurso para instruir"*). Um registro por abertura da tela de recurso **em curso**, com:

- `permission` = a base que autorizou (`comissao:gerir` ou `comissao:presidir`), como o ato já grava;
- `aggregate` = a peça; `new_state=""` e `new_revision=None`, porque é leitura (o padrão da `031`);
- `reason` = escopo, sem conteúdo: *"Leitura do recurso {protocolo} para instruir: com a
  fundamentação; N documento(s) listado(s)."* ou *"…: sem a fundamentação."*

A função da frase mora em `recursos/application/instruir.py`, junto de `motivo_do_acesso_a_peca`.

**Por quê uma operação nova, e não `RECURSO_INSTRUCAO_ACESSAR`.** Aquela responde *"quem viu a prova
anexada"*, e é de quem julga. Esta responde *"quem leu a peça para instruir"*. Juntar as duas faria a
trilha responder pior às duas perguntas.

**Recurso com desfecho não registra.** A tela não mostra a fundamentação nem oferece o ato (FR-9957);
o que sobra é a lista do que já foi anexado, que é registro do próprio ato.

**A lista não registra** (D-005).

## R-006 — A tela de julgamento perde o formulário

**Decisão.** Em `recurso.html`, o bloco `{% if pode_instruir %}…<form…>` vira um link
*"Instruir este recurso"* para a tela de instrução. Em `_instrucao_da_peca`, saem
`parecer_instruivel` e `documentos_instruiveis`; `pode_instruir` fica, e decide o link. A leitura dos
três estados, o registro de `RECURSO_INSTRUCAO_ACESSAR` e a rota do documento instruído não mudam.

**Efeito no orçamento de consultas.** A tela da peça deixa de ler os documentos da inscrição para
quem tem a base e a permissão de consultar. O teste de orçamento dela
(`test_a_tela_instruida_custa_uma_leitura_a_mais_e_ela_nao_cresce`, em
`tests/interface/test_instrucao_na_peca.py`) é conferido, e o número só pode cair.

**Testes que migram.** Os casos de `test_instrucao_na_peca.py` que exercitam o formulário (o que ele
oferece, o que não oferece de novo, o fim depois da decisão, as duas instruções sucessivas, o envio
repetido, a não duplicação de arquivo) passam a mirar a tela de instrução, num arquivo novo. Os que
falam do que quem julga vê ficam onde estão.

## R-007 — A providência leva à tela nova, e volta a ser pendente

**Decisão.** Em `_providencias_da_instrucao`:

- `url` = `interface:recurso-instrucao` (1 recurso) ou `interface:recursos-a-instruir` (N);
- `situacao` = `PENDENTE`; o link vale para `sua or self.alcance.pode(CONDUZ)`, como antes do #643;
- saem `abre`, `impedida` e `RAZAO_DA_INSTRUCAO_SEM_JULGAR`, com o comentário que as explica.

**Se o #643 não tiver entrado** quando a implementação começar, a mudança é só a do `url`, na versão
anterior, e o resto do #643 deixa de ser necessário. O plano não depende da ordem.

**Testes que mudam.** `test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador`
(`tests/interface/test_minhas_atividades_papeis.py`): a presidência sem o papel de julgar volta a ter
a linha pendente, e o link abre com 200. `c08_destaca_classificar_a_lista`
(`tests/integration/treinamento/test_centro_nos_cenarios.py`): o Centro volta a ter as duas ações da
presidência, sem destaque, e o link de "Instruir" abre a tela de instrução (SC-3755).

## R-008 — A lista é um seletor novo, de uma consulta

**Decisão.** `recursos_a_instruir(edital)` em `recursos/application/selectors.py`: os recursos do
Edital sem decisão e sem juízo negativo, por `Exists`, com a contagem de atos de instrução anotada,
ordenados por `interposto_em`. Cada linha reaproveita `_objeto` e `_situacao`; **não** reaproveita
`_linha`, que traz o nome do candidato e o protocolo da inscrição (FR-9963).

**Por quê.** A lista de quem julga existe para escolher o que julgar, e mostra quem recorreu; esta
existe para escolher o que instruir, e não precisa disso.

## R-009 — O que decide a fundamentação mora num lugar só

**Decisão.** A tela calcula `pode_anexar_documento = ator.can(CONSULTAR) and em_curso`, e a
fundamentação e a lista de documentos pendem dessa variável. É a resposta A da `Q-INS-1` e da
`Q-INS-2`, que o usuário escolheu em 18/12.

**Se um dia a decisão for revista** (as respostas de 18/12 foram as recomendadas):

| Resposta | O que muda |
|---|---|
| `Q-INS-1` B | a fundamentação pende só de `em_curso` |
| `Q-INS-1` C | a fundamentação sai do template e da trilha |
| `Q-INS-2` B | muda o domínio (`SEM_ALCANCE_DO_DOCUMENTO`, a rota de leitura do documento para quem instrui) e pede revisão da `036`: é spec, e não ajuste deste plano |

## R-010 — Resposta não armazenável

**Decisão.** A tela de instrução responde com `marcar_como_privada`, como a peça (FR-105 da `018`):
ela traz a fundamentação. A lista também, pelo protocolo e pelo objeto: o custo é nenhum, e a regra
fica uma só para as duas.

## R-011 — Orçamento de consultas prendido por teste

**Decisão.** A tela e a lista ganham teste de orçamento, que confere que o número de consultas não
cresce com o número de atos de instrução nem de documentos, nem de recursos na lista. A tela lê:
sessão, peça (com `select_related` e o `Exists` da `036`), base (uma consulta para a presidência),
atos (só se houver), documentos (só para quem pode anexar) e o registro da trilha.

## R-012 — Template, folha e varreduras

**Decisão.** Dois templates, `interface/instrucao_do_recurso.html` e
`interface/recursos_a_instruir.html`, com as classes que a peça e a lista já usam (`ficha`,
`acoes-do-painel`, `campo escolha`, `ajuda`, `sucesso`). Sem estilo nem script no template, por causa
da política de conteúdo. Classe nova, se houver, ganha regra na folha comum da gestão.

**Varreduras a conferir na implementação:** a de vocabulário (`test_vocabulario_da_composicao.py`, de
lista literal: só entra se a tela usar termos que ela vigia), a de acessibilidade (classe sem regra) e
a de estáticos.

## R-013 — Documentação no mesmo PR da implementação

**Decisão.** O PR que implementar atualiza:

- a Visão do Sistema, em *Instrução: como a prova chega a quem julga* (`docs/visao-sistema/index.html`):
  o aviso "Na tela, instruir pede também o papel de julgador" sai, e entra a tela de instrução;
- o achado de 18/12, com o desfecho;
- uma nota das Novidades, pela curadoria (`doc/curadoria-das-novidades.md`), se o usuário quiser
  anunciar.
