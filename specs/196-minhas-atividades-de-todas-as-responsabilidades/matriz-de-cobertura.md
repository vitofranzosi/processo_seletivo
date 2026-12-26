# Matriz de cobertura operacional

> **Cópia, para a `196`, da matriz da auditoria de experiência operacional de 17/12/2026**
> (`doc/auditoria-experiencia-operacional-2026-12-17/matriz-de-cobertura-operacional.md`, que ainda
> não estava na `main` quando esta spec foi escrita). O conteúdo é o da auditoria, levantado no código
> em `bd81bfec`; mudaram só três citações de decisão de outra feature, escritas aqui pelo assunto,
> porque a varredura de citações lê `specs/`. **Os números de linha (`#`) são os da auditoria, e são
> eles que a spec e a [rastreabilidade](rastreabilidade.md) citam.** As propostas marcadas **?** são
> as perguntas `Q-MA-` da spec.


*17/12/2026 · parte do plano de evolução (`doc/auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md`). Uma linha por pendência que o GPS
já deriva, ou que deveria derivar, ao longo do ciclo de um Edital. Levantada no código
(`backend/processo_seletivo/`, `main` em `bd81bfec`) e conferida ao vivo onde marcado **[obs]**.
Linhas entre colchetes não têm emissão hoje.*

## Legenda

**Quem** — a base que dá o ato, e se ela é **D** (disponível a toda pessoa com o papel na unidade)
ou **A** (atribuída nominalmente):

| Sigla | Base | Tipo |
|---|---|---|
| CND | quem conduz: a presidência ativa do Processo (A) ou o `comissao:gerir` do Gestor (D) | A / D |
| CONF | CND, ou a alocação à conferência do Perfil | A |
| AVA | membro alocado à Etapa, com inscrição atribuída | A |
| SET | papel Formalização com designação vigente no Edital | A |
| PUB | Publicador (`resultado:publicar`) | D |
| JUL | Julgador de recursos (`recurso:julgar`) | D |
| ELA, SUBM, HOM, PEd | Elaborador e os atos do Edital (`edital:*`) | D |
| RET, RS, RH, RP | Elaborador, Homologador e Publicador da Retificação (`retificacao:*`) | D |
| ACS | quem designa acessos: a presidência (A) ou `acesso:gerir` (D) | A / D |
| AVS | quem avisa: Publicador ou Gestor (D), ou a presidência (A) | D / A |
| GES, EXP, CP | Gestor; Exportador de matrículas; quem publica comunicado | D |

**Classe** — P pendência; DEC decisão exigida pelo estado; IMP impedimento; ESP espera de data;
OUT pendente com outra pessoa; OPC ação opcional; AUT automático; INF informativo.

**Hoje** — MA Minhas atividades; MA-esp a seção "Em espera" dela (só nos Editais presididos); FX a
faixa da lista de Processos; CC o Centro de Controle; SUP a Supervisão; PROC a página do Processo;
NAV só navegando; NENHUM.

**Proposta** — em que grupo da Minhas atividades revista a linha entra, e para quem:
**AÇÃO** "Requerem sua ação", para quem tem a base · **IMP** "Impedidas", para quem conduz, com
quem resolve e o link da saída (e AÇÃO para quem resolve) · **ESP** "Em espera", para quem conduz,
com a data e a origem · **ACOMP** "Com outra pessoa" (MA-2), para quem conduz · **FORA** não entra,
com o motivo · **?** decisão da spec.

## A matriz

### Elaboração, aprovação e publicação do Edital

| # | Atividade | Quem | Cl | Prazo (origem) | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 1 | "Continuar a elaboração" | ELA D | P | — | FX, PROC | AÇÃO **?** todo Elaborador da unidade ou só o autor | `trabalho.py:102` |
| 2 | [Submeter para revisão] | SUBM D | P | — | NAV (absorvido pelo 1) | dentro do 1 | `atos.py:51` |
| 3 | "Homologar o Edital" **[obs]** | HOM D | DEC | "desde" = submissão | FX, PROC | AÇÃO | `trabalho.py:115` |
| 4 | "Conferir e publicar o Edital" **[obs]** | PEd D | P | "desde" = homologação | FX, PROC | AÇÃO (sem quem submeteu e homologou: segregação) | `trabalho.py:127` |
| 5 | [Publicar exige outra pessoa] | outro PEd | OUT | — | NAV | ACOMP para quem homologou | `acoes.py:285` |
| 6 | [Ativar o Processo] | GES | P | — | PROC | AÇÃO | `atos_processo.py:31` |
| 7 | [Criar o Edital do Processo] | GES / ELA | P | — | PROC | dentro do 1 | `pagina_do_processo.py:185` |
| 8 | [Constituir a comissão; designar a presidência] | GES | P | — | **NENHUM** | AÇÃO — **derivação nova** | rota `comissao`; FR-6912 da `161` |
| 9 | [Alocar membros à Etapa] | CND | P | — | **NENHUM** | AÇÃO — **derivação nova** (entrou em 18/12, natureza `alocar`) | rota `alocacoes`; FR-6913 da `161` |

### Retificação

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 10 | "Concluir e submeter a Retificação" | RS D | P | — | FX, PROC, CC | AÇÃO **?** autor ou todo Elaborador | `atos_retificacao.py:394` |
| 11 | "Corrigir a Retificação devolvida" | RS D | P | — | FX, PROC, CC | AÇÃO, com o motivo da devolução | `atos_retificacao.py:392` |
| 12 | "Analisar a Retificação" | RH D | DEC | "desde" | FX, PROC, CC | AÇÃO | `atos_retificacao.py:395` |
| 13 | "Publicar a Retificação" | RP D | P | "desde" | FX, PROC, CC | AÇÃO | `atos_retificacao.py:396` |

### Inscrições

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 14 | "Distribuir ‹Etapa›" (aguarda) | — | ESP | fim das inscrições | MA-esp, CC | ESP | `andamento.py:389` |
| 15 | "Congelar a relação" (aguarda) | — | ESP | fim das inscrições | MA-esp, CC | ESP | `andamento.py:827` |
| 16 | "Determinar quem participa" (aguarda inscrições) | — | ESP | fim das inscrições | MA-esp, CC | ESP | `andamento.py:414` |
| 17 | "Analisar N casos de CPF coincidente" | presidência A; Gestor só sem presidência; conferente de todos os Perfis A | P / DEC | envio do documento = fim das inscrições | MA (+ e-mail), CC | AÇÃO, **incluindo o conferente** | `atividades.py:362`; `coincidencias/application/selectors.py:201` |
| 18 | "Determinar quem participa" (aguarda o CPF) | quem analisa | IMP | — | MA-esp, CC | IMP | `andamento.py:424` |
| 19 | "Determinar quem participa" (impedido) | não dito | IMP | — | MA-esp, CC | IMP, **dizendo quem resolve** | `andamento.py:435` |
| 20 | [Publicar a relação de inscrições recebidas] | PUB D | P | — | **NAV** | AÇÃO — **derivação nova** (entrou em 18/12, natureza `publicar_inscricoes`) | `divulgacao/application/inscricoes.py:383`; `acoes.py:131` |
| 21 | [Publicar o preliminar da análise das inscrições] | PUB D | P | o ato abre o prazo recursal | **NAV** | AÇÃO — **derivação nova**; desde 18/12, só com análise antes da classificação | idem |
| 22 | [Publicar a homologação das inscrições] | PUB D | P (antes: ESP) | fim do recurso do preliminar | **NAV** | AÇÃO / ESP — **derivação nova**; desde 18/12, direta sem análise, e não cobrada com a análise só depois da classificação | idem:368 |

### Avaliação

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 23 | "Avaliar N inscrições" **[obs]** | AVA A | P | fim do período da Etapa (Cronograma) | MA, FX, PROC, CC | AÇÃO (uma vez só; hoje aparece em linha e em cartão) | `atividades.py:322` |
| 24 | "Avaliar … distribuídas; faltam N pareceres: Fulano" | AVA de outros | OUT | fim do período | CC | ACOMP, com os nomes | `andamento.py:526` |
| 25 | "Distribuir N inscrições sem avaliador suficiente" **[obs]** | CND | P | — | MA, CC, SUP | AÇÃO | `andamento.py:481` |
| 26 | "Consolidar N inscrições prontas" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:542` |
| 27 | "Conferir as inscrições não consolidáveis" | CND | DEC | — | MA, CC | AÇÃO | `andamento.py:562` |
| 28 | "Cumprir N reavaliações determinadas" **[obs]** | CND | P (obsoleto) | — | MA, CC | AÇÃO, no topo | `andamento.py:462` |
| 29 | "Consolidar ‹Etapa›" (impedido; resolve RET) | RET resolve | IMP | — | MA-esp ("Quem resolve…"), CC | IMP para CND; **AÇÃO "Retificar" para RET** | `andamento.py:375` |
| 30 | "Avisar N inscrições sobre ‹Etapa›" **[obs]** | CND | P | fim do período da Etapa | MA, CC | AÇÃO | `andamento.py:633` |
| 31 | "Registrar a ausência ou os pareceres de N inscrições" | CND | P | período terminado | MA, CC | AÇÃO | `andamento.py:647` |
| 32 | "Encaminhar N inscrições à entrevista ao vivo" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:661` |
| 33 | [Avaliação distribuída parada] | CND | INF | — | SUP | FORA (repete o 24) | `supervisao.py:661` |
| 34 | "Montar a agenda" | CND | P | — | MA, CC | AÇÃO | `andamento.py:748` |
| 35 | "Publicar a agenda" | CND | P | — | MA, CC | AÇÃO | `andamento.py:757` |
| 36 | [Configurar a agenda] **[obs: ausente no C20]** | CND | DEC | — | **NENHUM** | **?** nada no Edital diz que a Etapa exige horário (a decisão de horário da `167`); só com um sinal declarado | `andamento.py:713` |
| 37 | [Incluir na agenda publicada quem passou a participar] | CND | P | — | **NENHUM** | AÇÃO — **derivação nova** | `andamento.py:724` |
| 38 | "Publicar o resultado preliminar/definitivo de ‹Etapa›" | PUB D | P | — | CC | AÇÃO para PUB; ACOMP para CND | `andamento.py:582-605` |
| 39 | idem (aguarda) | — | ESP | recurso da preliminar | MA-esp, CC | ESP | `andamento.py:609` |

### Classificação e sorteio

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 40 | "Congelar a relação" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:849` |
| 41 | "Congelar a relação" (impedido pela data da extração) | resolve RET | IMP | data da extração | MA-esp, CC | IMP; AÇÃO para RET | `andamento.py:837` |
| 42 | "Congelar a relação sucessora" | CND; resolve RET | P / IMP | — | MA, CC | AÇÃO / IMP | `andamento.py:799` |
| 43 | "Observar a extração" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:906` |
| 44 | idem (aguarda) | — | ESP | data da extração | MA-esp, CC | ESP | `andamento.py:898` |
| 45 | "Observar a extração" / "Realizar o sorteio" (impedido) | resolve RET | IMP | — | MA-esp, CC | IMP; AÇÃO para RET | `andamento.py:872, 887` |
| 46 | "Realizar o sorteio" | CND | P | — | MA, CC | AÇÃO | `andamento.py:966` |
| 47 | "Anular e sortear de novo" | CND / RET | P / IMP | — | MA, CC | AÇÃO / IMP | `andamento.py:928, 940` |
| 48 | "Emitir a ordem" / "…que declara que ninguém concorreu" **[obs]** | CND | P | — | MA, CC | AÇÃO (listas vazias agrupadas) | `andamento.py:1032, 1041` |
| 49 | "Emitir a ordem sucessora" | CND | P (obsoleto) | — | MA, CC, SUP | AÇÃO | `andamento.py:1011` |
| 50 | "Conduzir o marco" (impedido) | — | IMP | — | MA-esp, CC | IMP, **dizendo quem resolve** | `andamento.py:2583` |

### Resultado e recurso

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 61 | "Publicar o resultado" **[obs: CC sim, MA e FX não]** | PUB D | P | — | CC, SUP | **AÇÃO para PUB** — o caso que motivou a revisão; ACOMP para CND | `andamento.py:1383` |
| 62 | "Publicar o resultado vigente" | PUB | P (obsoleto) | — | CC | AÇÃO para PUB | `andamento.py:1336` |
| 63 | "Publicar o resultado" (impedido; resolve CND) | CND resolve | IMP | — | MA-esp, CC | AÇÃO para CND; IMP para PUB | `andamento.py:1326` |
| 64 | "Publicar o resultado definitivo" | PUB | P | — | CC | AÇÃO para PUB | `andamento.py:1349` |
| 65 | idem (aguarda) **[obs]** | — | ESP / IMP | fim do prazo recursal do marco | MA-esp, CC | ESP | `andamento.py:1369` |
| 66 | [Avisar os candidatos de um resultado] | AVS | OPC | — | NAV | FORA, por padrão (sem obrigação normativa) **?** | `avisos.py:472` |
| 67 | "Decidir recursos (N)" **[obs]** | JUL D | DEC | — | FX, PROC, CC | AÇÃO para JUL; ACOMP para CND | `trabalho.py:173`; `andamento.py:3098` |
| 67a | [Instruir o recurso] **[obs: ausente]** | CND | DEC | — | **NENHUM** (a peça diz "Nada foi instruído") | AÇÃO — **derivação nova** | rota do recurso |
| 68 | [Recurso com todos os membros impedidos] | GES / CND | IMP | — | SUP | IMP | `supervisao.py:1209` |
| 69 | [Recurso aguardando, com membro desimpedido] | JUL | INF | — | SUP | FORA (repete o 67) | `supervisao.py:1225` |

### Vagas

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 51 | "Emitir o corte" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:1227` |
| 52 | idem (aguarda os recursos) **[obs]** | — | ESP | fim do prazo recursal | MA-esp, CC | ESP | `andamento.py:1218` |
| 53 | "Emitir a geração sucessora do corte" | CND | P | — | MA, CC | AÇÃO | `andamento.py:1200` |
| 54 | "Apurar a ocupação" | CND | P | — | MA, CC, SUP | AÇÃO | `andamento.py:1290` |
| 55 | "Emitir a apuração sucessora" | CND | P | — | MA, CC | AÇÃO | `andamento.py:1255` |
| 56 | "Pedir a faixa seguinte" | CND | DEC (condicional) | — | MA, CC | AÇÃO, com destaque menor | `andamento.py:1545` |
| 57 | "Declarar a vaga não preenchida" | CND | DEC | — | MA, CC | AÇÃO | `andamento.py:1592` |
| 58 | "Retificar o Edital para declarar a reversão" | RET D | DEC | — | CC | **AÇÃO para RET**; IMP para CND | `andamento.py:1607` |
| 59 | "Ocupar a vaga" (impedido) | CND | IMP | do impedimento | MA-esp, CC | IMP | `andamento.py:1621-1649` |
| 60 | [Acervo sem quadro] | RET | DEC | — | SUP | AÇÃO para RET | `supervisao.py:697` |

### Convocação e validade

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 70 | "Convocar N titulares" **[obs]** | CND | P | — | MA, CC | AÇÃO | `andamento.py:1505` |
| 71 | "Emitir N comunicações" / "Registrar a publicação de N convocações" | CND | P | — | MA, CC | AÇÃO | `andamento.py:1441` |
| 72 | "Registrar o não atendimento de N convocações vencidas sem nenhum envio" *(texto e alcance da `211`: só quem devia algo e nada enviou; depois da conferência)* | CND | P | — | MA, CC | AÇÃO | `andamento.py`, `situacoes_da_convocacao` |
| 72a | "Decidir, uma a uma, N convocações vencidas" *(da `211`: as vencidas fora da 72 que não estão na 73 nem na 74)* | CND | DEC | — | MA, CC | AÇÃO | `andamento.py`, `situacoes_da_convocacao` |
| 73 | "Registrar o desfecho de N convocações prontas" | CND | DEC | — | MA, CC | AÇÃO | `andamento.py:1475` |
| 74 | "Conferir os documentos de N convocações" **[obs]** | CONF | P | — | MA, CC | AÇÃO (a presidência que também confere: uma linha) | `andamento.py:1493` |
| 75 | "Chamar a próxima da fila" | CND | DEC (condicional) | — | MA, CC | AÇÃO, com destaque menor | `andamento.py:1520` |
| 76 | "Resposta de N convocações" (aguarda) **[obs]** | — | ESP | prazo do candidato | MA-esp, CC | ESP | `andamento.py:1559` |
| 77 | "Convocar" (impedido; forma de comunicação não declarada) | resolve RET | IMP | — | MA-esp, CC | IMP; AÇÃO para RET | `andamento.py:1428` |
| 78 | [Avisar convocados / pendências] | CND / CONF | OPC | — | NAV | FORA | `avisos.py:732` |
| 79 | "Registrar início da validade" | CND | P (trava a convocação) | — | MA, CC | AÇÃO | `andamento.py:3151` |
| 80 | "A validade termina em ‹data›. Prorrogue, se…" | CND | DEC | término da validade | MA, CC | AÇÃO, com a data e a origem | `andamento.py:3168` |
| 80a | "Registrar a renúncia à vaga" / "Registrar N renúncias à vaga" (208, FR-11253; acrescida em 22/12/2026) | CND | P | — | MA, CC | AÇÃO | `andamento.py` |
| 80b | "Ver o aviso de convocação que não saiu" / "Ver N avisos de convocação que não saíram" (214, FR-11844; acrescida em 23/12/2026) | CND | P | — | MA, CC | AÇÃO | `andamento.py` |
| 80c | "Rever 1 não atendimento de quem enviou algo" / "Rever N não atendimentos de quem enviou algo" (212, FR-11620; acrescida em 26/12/2026) | CND | DEC | — | MA, CC | AÇÃO | `andamento.py` |

### Formalização e conclusão

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 81 | [Exportar para matrícula] | EXP D | P? | — | NAV | **?** só se a unidade a trata como rotina | `acoes.py:158` |
| 82 | "Definir os documentos que vão ao setor" | CND | P | — | CC | **AÇÃO** (cai a 7ª decisão da `160`) | `andamento.py:3211` |
| 83 | "Designar quem recebe os documentos" **[obs: CC sim, MA não]** | ACS | P | — | CC | **AÇÃO** | `andamento.py:3217` |
| 84 | "Exportar os documentos das pessoas aptas" **[obs]** | SET A | P | — | CC; página do setor sem contagem | **AÇÃO para SET** | `andamento.py:3225` |
| 85 | [Encerrar o Edital] **[obs]** | GES | DEC | — | CC (frase sem ação) | AÇÃO quando todas as listas concluíram | `centro.py:573` |
| 86 | [Encerrar o Processo] **[obs: não sugerido]** | GES | DEC | — | PROC | AÇÃO quando todos os Editais são finais | `atos_processo.py:43` |

### Transversais

| # | Atividade | Quem | Cl | Prazo | Hoje | Proposta | Fonte |
|---|---|---|---|---|---|---|---|
| 87 | [Publicar comunicado em rascunho] | CP D | P | — | CC (contagem) | AÇÃO **só onde a chave está ligada**; desde 18/12, "Continuar o comunicado em rascunho", de quem elabora comunicado ou preside (FR-9824 revista) | `comunicados.py:521` |
| 88 | Kit, relatório, conferir identidade, impedimentos, reabrir, ocorrência, acrescentar vagas, sequência e chamada externa, revogar homologação, cancelar | vários | OPC | — | NAV | FORA — é a OP-2 (ações por intenção) | `urls.py` |
| 89 | [Despacho de avisos parado] | técnico | AUT / IMP | — | NENHUM | FORA desta página; alerta técnico **?** | `avisos/selectors` |

Não há e-mail para quem trabalha, salvo o de CPF coincidente.

## O que a matriz diz

**Lacunas reais** — pendências ou decisões com responsável, gatilho e consequência que hoje não
chegam a nenhuma lista pessoal:
1. **Publicar resultados** (38, 61–64) e **publicar as inscrições** (20–22): só no Centro, ou em
   lugar nenhum. É o caso que motivou a revisão da decisão de cobertura da `160`.
2. **Retificar como saída de impedimento** (29, 41, 42, 45, 47, 58, 60, 77): a presidência lê
   "Quem resolve: quem elabora Retificações", sem link; o Elaborador não recebe nada.
3. **Formalização** (82–84), inclusive para o setor designado.
4. **Instruir o recurso** (67a): nenhuma derivação, e o Julgador decide sem ver o contestado.
5. **Pré-requisitos** (8, 9, 37): nunca derivados.
6. **Fim de ciclo** (85, 86).
7. **Atos antes da publicação** (1–4, 10–13): só na faixa, nunca em Minhas atividades, que hoje lê
   só Editais publicados ou encerrados.

**Duplicidades a resolver** quando a pessoa acumula bases: presidência + Publicador (38, 61);
presidência + Julgador (67); presidência + conferência (74); presidência + acessos (83); presidência
+ avaliação (23, hoje resolvido). Regra proposta: uma linha por ato sobre um objeto, com as bases
juntas.

**"Disponível ao papel" e "atribuída a você"**: as linhas D (1, 3, 4, 10–13, 20–22, 38, 61–64, 67)
vão a toda pessoa com o papel na unidade — numa equipe de duas ou três pessoas, é o desejado; numa
unidade maior, vira ruído. A spec decide se o 1, o 10 e o 11 vão só ao autor.

**O Gestor**: `pode_gerir_comissao` o põe como quem conduz em todo Edital da unidade, e o Centro o
trata assim ("2 ações são suas", **[obs]**); Minhas atividades não (2ª decisão da `160`). A spec
decide: sempre, ou só onde não há presidência ativa.

**Ruído que fica fora**: as ações opcionais (66, 78, 88), os informativos da Supervisão que repetem
providências (33, 69), e as esperas sem ator, que nunca vão para "Requerem sua ação".

## Requisitos que a matriz impõe à spec

- **Escopo**: unidade do Processo, Processo não final, Edital pelo estado em que o ato existe — o
  andamento só lê Editais publicados ou encerrados (`ESTADOS_COM_ANDAMENTO`); os atos de antes da
  publicação vêm da leitura por estado que a faixa já faz (`trabalho.py`).
- **Reaproveitar, sem regra nova**: `Alcance.de` e `e_sua` (`andamento.py:1957, 3285`),
  `trabalho.do_ator`, `pode_designar`, `base_do_aviso`, `pode_analisar` e a aferição das inscrições.
  As linhas continuam sendo as células da derivação (a decisão "a linha é a célula" da `160`).
- **Nomes de pessoas** só pela leitura de bases da `161` (presidência, alocações, designações,
  vínculos de papel), que a MA-2 consome. Hoje só os pareceres faltantes têm nome.
- **Custo**: a `160` presa em 23, 33 e 141 consultas por Edital presidido
  (`tests/performance/test_minhas_atividades_em_escala.py`). Rodar a derivação em todo Edital da
  unidade para quem tem papel custaria de 0,7 a 4 mil consultas com 30 Editais. O caminho é
  pré-filtrar por papel em lote (ato vigente sem publicação, recursos por Edital, Retificações e
  atos do Edital, cadeia das inscrições, designações) e derivar só onde há candidato a trabalho,
  com teto por Edital parametrizado por papel e um teste de orçamento "papel × N Editais".
