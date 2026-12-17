# Auditoria: suspensão, retomada e cancelamento do processo seletivo (frente B)

*Auditoria de 16/12/2026 sobre a `main` em `572f3538`, com o #612 (Cronograma de Edital cancelado) e o
#613 (spec `192`) já incorporados. Segue o roteiro
[`prompt/auditoria-suspensao-retomada-e-cancelamento.md`](prompt/auditoria-suspensao-retomada-e-cancelamento.md).*

*Nesta auditoria nada foi implementado nem migrado, nenhuma spec foi alterada e o Spec Kit não foi aberto.
Os caminhos de código são relativos a `backend/processo_seletivo/`, salvo quando começam por `specs/`,
`doc/` ou `backend/`. As linhas citadas são as do commit lido e foram conferidas uma a uma ao final. As
capturas estão em [`auditoria-suspensao-2026-12-16/`](auditoria-suspensao-2026-12-16/).*

> **Frase que governa** (do roteiro): quando a instituição decide interromper um certame, o GPS deve
> **fazer** o que o documento público diz, e o documento público deve dizer o que o GPS faz.

**Convenção das marcas**, a mesma da [auditoria dos comunicados](auditoria-comunicados-2026-12-16.md):

| Marca | Significado |
|---|---|
| **[V]** | Lido no código ou num artefato do repositório nesta sessão, com a referência |
| **[X]** | Executado nesta sessão pela interface, no banco descartável `ps_suspensao_1216` (`createdb`, `migrate`, `semear_unidades`, `seed_demo`), servido na porta 8216 |
| **[E]** | Referência externa (norma ou doutrina). Precisa da confirmação da área jurídica antes de virar requisito |
| **[I]** | Inferência a partir do verificado, sem execução que a confirme |
| **[R]** | Recomendação desta auditoria. Não existe no sistema |
| **[Q]** | Decisão pendente do responsável pelo produto (§10) |

Os identificadores `SUS-` (achados) e `Q-SUS-` (decisões) são desta auditoria. `Q-SUS-1` a `Q-SUS-5`
continuam a numeração que a auditoria dos comunicados já reservou (§15 dela), com o mesmo sentido.
Nenhum identificador usa os prefixos de spec. Quando o texto cita um requisito ou uma decisão, é de uma
spec existente, e a pasta vem indicada.

> **Isto não vira escopo por estar escrito aqui.** Governança é do usuário (`CLAUDE.md`). Este documento
> não reabre as decisões de 16/12 da auditoria dos comunicados. Em especial, ele as toma como premissa:
> Comunicado, cancelamento e Retificação que simule o fim das inscrições **não são equivalentes** à
> suspensão (Q-COM-7).

---

## 1. Resumo executivo

1. **O GPS não tem suspensão.** [V][X] Não há estado, ato nem chave que interrompa o recebimento de
   inscrições, ou o certame, de modo reversível. Os estados do Edital continuam seis, e os finais
   (encerrado e cancelado) não voltam (`processos/models.py:36-42`; `processos/domain/finalizacao.py:10-26`).
   O Gestor vê só "Encerrar" e "Cancelar", ambos marcados como irreversíveis (captura `01`).

2. **Resposta à pergunta 10, que é a condição L-1 da liberação dos Comunicados: hoje não existe
   procedimento seguro para uma suspensão real.** [V][X] Há três caminhos, e nenhum atende à L-1
   (`specs/192-comunicados-do-edital/spec.md:815-819`):
   - **Cancelar** interrompe o recebimento de fato, mas é irreversível. Também não para recurso,
     avaliação, convocação nem publicação de resultado.
   - **Retificar o término** interrompe de forma reversível, mas exige o ciclo de três pessoas, diz
     "encerradas" e faz a retomada parecer prorrogação. Além disso, **fica bloqueado** quando já existe uma
     prorrogação publicada com vigência futura, como reproduzido nesta sessão (`SUS-11`).
   - **Comunicado** não interrompe nada.

   **A restrição de liberação fica, portanto, registrada: os Comunicados não vão a produção enquanto a
   L-1 não for cumprida** (§9).

3. **O cancelamento é final só para o Edital, e não para o certame.** [X] Com o Edital 51/2026 cancelado:
   - o candidato **interpôs recurso** (captura `08`);
   - o julgador o viu na faixa "Decidir recursos" e **o admitiu** (capturas `10` e `11`);
   - o acompanhamento do candidato **não mencionou o cancelamento** e continuou oferecendo recurso
     (captura `07`).

   Pelo código, convocação, sorteio, avaliação, publicação de resultado e agenda continuam operáveis
   enquanto o **Processo** estiver ativo. A guarda comum dessas operações lê o Processo, e não o Edital
   (`comissoes/application/__init__.py:91`). A `113` deixou isso pendente de decisão institucional
   (`specs/113-encerramento-seguro-do-edital/spec.md:75-76`). É a pergunta 8.

4. **O cancelamento continua mudo para fora.** [X]
   - Não gera documento: "Edital e documentos" do 51/2026 cancelado lista só o Edital e a Retificação
     (captura `09`).
   - O motivo fica só no ato e na trilha: a tela diz que ele "fica registrado na auditoria e no ato
     administrativo" (captura `02`).
   - Não avisa ninguém: depois de dois cancelamentos, o banco tinha zero `Aviso`, e o servidor só imprimiu
     os e-mails de código de acesso.

5. **A correção do Cronograma (#612) está na `main` e funciona.** [X] No 01/2026 cancelado, o Cronograma
   diz "Edital cancelado em 16/12/2026. As datas abaixo são as publicadas; o que estava em curso ou por vir
   não se realiza." (captura `13`). A suspensão **muda** essa correção: o Cronograma de um Edital suspenso
   não pode dizer "não se realiza" (§6). O defeito de "Sua situação" está no #616, ainda aberto, e é citado
   aqui, não refeito.

6. **Recomendação de recorte** [R] (§11): uma spec B com **ato de suspensão e ato de retomada das
   inscrições**, no molde dos atos publicados (`187`) e da suspensão reversível de pessoa (`107`). Cada um
   gera documento em "Edital e documentos", com marca "Inscrições suspensas" na página e aviso a quem tem
   inscrição ou rascunho. A suspensão do **Edital inteiro**, a revogação e a anulação ficam para depois da
   validação jurídica (`Q-SUS-5`). O documento do cancelamento e a decisão sobre o que o cancelamento
   recusa (pergunta 8) entram como segundo incremento, ou junto, a critério do produto (`Q-SUS-9`).

---

## 2. Inventário com evidência

### 2.1 O ponto de partida do roteiro, medido de novo

O roteiro foi lido contra `c10ce4bb`. Entre aquele commit e `572f3538` entraram o #612, o #613 e a revisão
da `185`.

| Item do roteiro (§1) | Hoje (`572f3538`) | Mudou? |
|---|---|---|
| Estados do Processo e do Edital (`processos/models.py:7-11, 36-42`) | [V] Iguais, nas mesmas linhas | Não |
| Sem suspensão; nenhum estado final volta (`processos/domain/finalizacao.py`) | [V] `PROCESSO_FINAL` e `EDITAL_FINAL` (`:10-11`); os conjuntos de origem do encerramento e do cancelamento só incluem estados não finais (`:14-26`). Nenhum estado chamado suspensão no código de domínio de Edital, Processo ou período: a busca por `suspen` fora de `tests/` só encontra a suspensão de pessoa (`107`), a da formalização e um texto dos recursos da `182` | Não |
| `recebe_inscricoes` (`inscricoes/domain/periodo.py:88-101`) | [V] Mesma regra, linhas deslocadas: `ESTADOS_QUE_RECEBEM` em `:86`, `edital_recebe_inscricoes` em `:89-90`, `recebe_inscricoes` em `:93-100`. O período declarado cancelado é tratado como encerrado (`:73-74`) | Só as linhas |
| Prorrogar ou reabrir só por Retificação (`editais/domain/mutabilidade.py:469-473`) | [V] `startAt` e `endAt` retificáveis (`:470-471`); `status` do Evento `derivado()` (`:473`). Uma Alteração que o endereçasse seria recusada (`publicacoes/domain/colecoes.py:178-199`). `isRegistrationPeriod` é retificável (`:484`) | Não |
| Cancelar: só o Gestor, irreversível, `AtoAdministrativo` com motivo (`processos/application/finalizacao.py:301`) | [V] `cancel_edital` em `:301-312`. A permissão `edital:cancelar` é só do Gestor (`interface/identidade.py:68-71`). O `AtoAdministrativo` não tem documento nem campo público (`processos/models.py:141-159`) | Não |
| Não gera documento, não publica o motivo, não avisa | [X] Confirmado nos dois cancelamentos desta sessão (capturas `02`, `06`, `09`; zero `Aviso` no banco) | Não |
| Recurso, convocação, avaliação e sorteio operáveis depois do cancelamento | [V] + [X] Recurso interposto e admitido depois do cancelamento (capturas `08`, `11`). Mapa das guardas em §2.2 | Não |
| Prazo recursal adicional: só a Retificação da janela (`recursos/domain/janela.py:85-107`) | [V] `declaracao_aplicavel` nas mesmas linhas | Não |
| Cronograma de Edital cancelado diz "Acontecendo agora" | [V][X] **Corrigido no #612**, mergeado em 16/12. `portal/leitura.py:58-65` troca "em curso" e "futuro" por "interrompido" quando o desfecho é do Edital (captura `13`) | **Sim** |

### 2.2 Que operações consultam o estado do Edital

A guarda comum dos comandos de comissão é `comando_de_comissao` (`comissoes/application/__init__.py:76-91`).
Ela confere só o **Processo**: chama `ensure_processo_accepts_changes` na linha 91, que lê `PROCESSO_FINAL`
(`processos/domain/finalizacao.py:116-119`). `ensure_edital_accepts_changes` (`:122-124`) tem um único
chamador: os atos da Retificação (`publicacoes/application/retificacoes.py:87`). A tabela vale para um
**Edital** cancelado dentro de um **Processo** ainda ativo, que é o caso normal. O Processo só pode ser
cancelado depois de todos os seus Editais (`processos/domain/finalizacao.py:61-72`).

| Operação | Guarda de estado | Com o Edital cancelado | Evidência |
|---|---|---|---|
| Abrir rascunho, gravar, anexar, enviar inscrição | Edital `PUBLICADO` **e** período aberto | Recusa | [V] `inscricoes/application/rascunho.py:460-461`; [X] captura `14` |
| Cancelamento da inscrição pela titular (`190`) | A mesma regra do envio | Recusa | [V] `inscricoes/application/cancelamento.py:120-121`; `specs/190-cancelamento-da-inscricao/spec.md:190-192` |
| Retificação: criar, transicionar, publicar | Processo e Edital | Recusa | [V] `publicacoes/application/retificacoes.py:79, 87, 878-880` |
| Resultado da Etapa (`185`) | Edital `PUBLICADO` | Recusa | [V] `divulgacao/application/etapas.py:151-152` |
| Início e prorrogação da validade (`187`) | Edital não cancelado | Recusa | [V] `divulgacao/application/validade.py:364-365, 504-505` |
| Interpor recurso | Nenhuma de estado; só a janela | **Aceita** | [X] captura `08` (REC-2026-P47Z94M3, depois do cancelamento) |
| Admitir e julgar recurso | Nenhuma de estado | **Aceita** | [X] captura `11` (admitido depois do cancelamento) |
| Publicar resultado (`017`) | Nenhuma, nem a do Processo | **Aceita** | [V] `divulgacao/application/publicar.py:98`, sem guarda de estado até o fim da função |
| Publicação das inscrições (`148`) | Nenhuma de estado | **Aceita** | [V] `divulgacao/application/inscricoes.py:509` |
| Convocar, comunicar, desfechar; publicação de convocados (`149`) | Só o Processo | **Aceita** | [V] `convocacao/application/convocar.py:98` (`comando_de_comissao`) |
| Sorteio: relação, ocorrência, constituição | Só o Processo | **Aceita** | [V] `sorteios/application/sorteio.py:64` |
| Agenda da Etapa (`167`): publicar, remarcar, cancelar horário | Só o Processo | **Aceita** | [V] `agendamento/application/publicar.py:156` |
| Avisos (`066`): confirmar | Só o Processo | **Aceita** | [V] `avisos/application/comando.py:99-101` |
| Gravar e concluir avaliação na Mesa | Nenhuma de estado | **Aceita** | [V] `avaliacoes/application/avaliacao.py:173` |
| Requerimento de Matrícula na convocação | Só o Processo | **Aceita** | [V] `requerimentos/application/preencher.py:210-226` |
| Entrega documental (`117`) | Só o Processo | **Aceita** | [V] `convocacao/application/documentos.py:657` |
| Designar a formalização | Edital `PUBLICADO` ou `ENCERRADO` | Recusa | [V] `formalizacao/application/designar.py:181, 190` |

O parecer A-11 já trazia uma tabela equivalente (`doc/parecer-a11-encerramento-do-edital-2026-11-01.md:56-76`).
Esta a confirma e a estende a `148`, `185`, `187` e `190`, que vieram depois dele.

### 2.3 Superfícies que dizem a situação do período ou do Edital

| Superfície | O que lê | Evidência |
|---|---|---|
| Frase do período (cabeçalho e cartão da vitrine) | Desfecho do Edital primeiro; depois o estado do período (aberto, futuro, cancelado, encerrado) | [V] `portal/templates/portal/_periodo.html:16-37` |
| "Faltam N dias" | Só com o período aberto e sem desfecho do Edital | [V] `portal/views.py:561-565, 580-588` |
| Rascunho fechado | "Esta seleção não está recebendo inscrições. Esta inscrição não foi enviada e **não pode mais ser**." | [V] `portal/templates/portal/_rascunho_fechado.html:8-21`; [X] captura `14` |
| Requerimento no rascunho fechado | "As inscrições terminaram", também com o Edital cancelado | [V] `requerimentos/application/selectors.py:105`; [X] captura `14` |
| Cronograma | Datas, status do Evento e, desde o #612, o desfecho do Edital | [V] `portal/leitura.py:58-65` |
| "Sua situação" | Não recebe o desfecho do Edital. O #616, aberto, trata disso | [V] `portal/situacao.py:260`; [X] captura `07` |
| Vitrine | Exclui o Edital cancelado; a página continua acessível pelo endereço | [V] `publicacoes/application/selectors.py:465` |
| Agenda dos Editais (`101`) | Só publicados e encerrados; o cancelado sai inteiro | [V] `interface/agenda.py:91-92` |
| Kit de Divulgação | Desfecho do Edital, depois do Processo, depois o período. Abre também no cancelado, para dizer que o material sai de circulação | [V] `portal/ficha.py:298-320`; `interface/kit_de_divulgacao.py:61-65` |
| "Prazo prorrogado por Retificação" | Compara o término original com o vigente | [V] `interface/kit_textos.py:63-69`; `publicacoes/application/selectors.py:565-579` |
| Confirmação do cancelamento | Lista o que "será atingido": período, recursos, convocações, rascunhos, Retificação homologada. **Não diz o que acontece com cada um** | [V] `interface/encerramento.py:55-58`; `processos/application/pendencias_do_edital.py:110-119, 286-294`; [X] capturas `06`, `12` |
| Avisos (`066`) | Seis origens, nenhuma de Retificação, cancelamento ou suspensão | [V] `avisos/domain/nomes.py:10-24` |

---

## 3. As dez perguntas

### Pergunta 1. Suspensão das inscrições

**Hoje.** [V] Não existe. O recebimento depende de duas condições independentes, o estado do Edital e o
período pelas datas (`inscricoes/domain/periodo.py:93-100`). Nenhuma delas tem um terceiro valor que
signifique "parado por ora". O período `CANCELADO` existe, mas só se declara na elaboração. Depois da
publicação, o `status` do Evento é derivado e não se retifica (`editais/domain/mutabilidade.py:473`;
`editais/domain/validation.py:3724`).

**Estado do Edital, estado do período ou ato sobre o período?** [R] **Ato sobre o período**, com o estado
"suspenso" derivado dos atos (aberto enquanto não houver retomada). É o molde da suspensão de pessoa, que
é a única suspensão reversível do GPS: `SuspensaoDePessoa` fica aberta enquanto não houver
`ReativacaoDePessoa`, uma por suspensão, com quem, quando e por quê (`seguranca/models.py:98-134`). As
razões estão em §5. Decisão: `Q-SUS-1`.

**Efeitos esperados** (cenário de aceitação, porque nada disso existe):

| Superfície | Hoje, se se usar Retificação que antecipa o término | Esperado com o ato de suspensão [R] |
|---|---|---|
| Recebimento | Para, pela data ([V] `periodo.py:77-78`; [X] o 26/2026 do `seed_demo`, cujo término foi antecipado por Retificação, diz "Inscrições encerradas em 06/12/2026.") | Para, pelo ato, sem tocar as datas publicadas |
| Rascunhos | "não foi enviada e **não pode mais ser**" (`_rascunho_fechado.html:19`). Falso se o prazo voltar: o rascunho é relido a cada requisição (`rascunho.py:460`) e volta a ser editável [I] | Preservados, editáveis só na leitura: "As inscrições estão suspensas desde dd/mm. Seu rascunho fica guardado; se forem retomadas, você poderá continuar." `Q-SUS-2` |
| Cancelamento pela titular (`190`) | Recusado, porque segue a regra do envio (`cancelamento.py:120-121`; `specs/190-cancelamento-da-inscricao/spec.md:190-192`) | **Decisão**: permitir que a titular desista durante a suspensão? A FR-9200 da `190` amarra o cancelamento ao recebimento; uma suspensão que o bloqueie prende a pessoa a uma inscrição num certame parado. `Q-SUS-6` |
| Frase e marca do período | "Inscrições encerradas em …" e marca "Encerrada" | "Inscrições suspensas desde dd/mm/aaaa." e marca "Suspensa" (§6) |
| "Faltam N dias" | Desaparece, porque o período não está aberto (`portal/views.py:561-565`) | Desaparece. A contagem não pode ser mostrada sobre um término que não se sabe se valerá |
| Agenda (`101`) | O período aparece encerrado | O Edital continua na Agenda, e o período ganha a marca de suspenso; os marcos seguintes, "a confirmar" |
| Kit | `SEM_MATERIAL`: "Inscrições encerradas em …" (`portal/ficha.py:317-320`) | `SEM_MATERIAL`, com frase própria, e a faixa de que o material exportado deve sair de circulação |

### Pergunta 2. Retomada das inscrições

**Hoje.** [V] Não existe. A "retomada" é uma nova Retificação de `endAt`, que o Kit e o relatório leem como
"Prazo prorrogado por Retificação" (`interface/kit_textos.py:63-69`). No caso real 116/2025, a reabertura
veio **sem datas novas**.

**O término volta a ser o publicado?** [R] Sim, **se ainda não passou**. A suspensão não altera o
Cronograma, e a retomada devolve o período como publicado. Nenhuma data muda sem Retificação. Isso honra a
restrição da Constituição: "Alterações após Publicação DEVEM ocorrer por Retificação"
(`.specify/memory/constitution.md`, *Restrições e Invariantes do Domínio*).

**E se o término já passou, ou se o tempo suspenso precisa ser devolvido?** Duas opções [Q], em `Q-SUS-3`:

- **(a) A retomada exige Retificação.** Ela só se publica junto com, ou depois de, uma Retificação que fixe
  o novo término. É fiel à Constituição, mas tem o custo do ciclo de três pessoas e o bloqueio do `SUS-11`.
- **(b) O próprio ato de retomada fixa o novo término.** Isso tornaria o ato uma segunda fonte do
  Cronograma, o que o Princípio II recusa: "Cada informação normativa estruturada DEVE possuir uma única
  fonte autoritativa". A não ser que a data do ato seja tratada como **fato de execução**, e não norma, o
  que é decisão jurídica [E].

[R] A recomendação é **(a)**: retomada sem data nova devolve o período publicado. Retomada com data nova é
uma Retificação, que o ato de retomada **cita**. A tela da retomada recusa, com a frase do motivo, se o
término publicado já passou e nenhuma Retificação o estendeu.

### Pergunta 3. Suspensão do Edital inteiro (e do Processo)

**Hoje.** [V] Não existe. O caso 116/2025 de 29/08 ("suspende o Edital e as bolsas", porque a oferta "não
será viável") é, na substância, a interrupção definitiva de um certame, e o GPS só oferece o cancelamento.

**Que atos deveriam ficar recusados durante a suspensão.** [R] Todos os que **produzem efeito novo sobre
candidatos**:

- avaliação, consolidação;
- publicação de resultado, das inscrições, de convocados, da agenda;
- convocação e chamada;
- sorteio;
- início e prorrogação da validade.

Continuam a consulta, os relatórios, a trilha e o **aviso** sobre a própria suspensão. Recurso **já
interposto** pode ser instruído, mas não julgado. Já a **interposição** levanta uma questão de prazo (ver
"devolver prazo" abaixo). Hoje, nenhum desses atos consulta o Edital (§2.2). Uma suspensão do Edital
exigiria uma guarda nova em cada comando, ou uma guarda única no `comando_de_comissao`, e é este o
principal custo técnico de B.

**Validade (`187`).** [V] O término da validade é uma função pura do início, do prazo e das prorrogações
(`divulgacao/domain/validade.py:42-44`). Não há como descontar um intervalo suspenso. [E] No direito
brasileiro, a suspensão da contagem do prazo de validade de concurso já veio **por lei**, e não por ato
administrativo: a Lei Complementar nº 173/2020, art. 10, suspendeu os prazos de validade dos concursos
homologados durante a calamidade da covid-19. Se e como isso se aplica a processo seletivo simplificado e
a seleção de alunos é pergunta para a procuradoria. [R] Por isso, a suspensão do Edital **não suspende a
validade** no GPS sem decisão jurídica: `Q-SUS-7`.

**Processo.** [R] Não suspender o Processo. A regra do GPS é que o desfecho de cada Edital é ato próprio
(`processos/domain/finalizacao.py:36-41`). Suspender o Processo seria suspender cada Edital dele.

### Pergunta 4. Retomada do Edital

[R] Voltam todos os atos que a suspensão recusou. **Os prazos que correram durante a suspensão** são o
ponto crítico. Prazo recursal, prazo de entrega documental e prazo da convocação estão gravados nos atos e
não se estendem sozinhos (D6 da auditoria dos comunicados: `recurso_ate` é gravado). Opções [Q], em
`Q-SUS-8`:

- **(a)** o ato de retomada lista os prazos em curso e os devolve, num único gesto com alcance explícito,
  como manda o Princípio IV para ações em lote;
- **(b)** a retomada não devolve nada, e cada prazo se corrige por seu ato próprio.

Não há precedente no GPS para (a). A suspensão do Edital inteiro, por isso, é maior que a das inscrições e
deve vir depois (§11).

### Pergunta 5. Distinções

| Figura | Existe no GPS? | Direito administrativo aplicável [E] | Prática do Cefor (casos lidos) |
|---|---|---|---|
| **Encerramento** | Sim: conclusão regular, ato final, recusado com pendências (`processos/domain/finalizacao.py:75-93`; `113`) | Exaurimento do objeto | Implícito (não há comunicado de encerramento) |
| **Cancelamento** | Sim: interrupção, ato final, sem documento (`processos/application/finalizacao.py:301-312`) | Não é figura técnica. Na prática, cobre **revogação** (conveniência e oportunidade) e **anulação** (ilegalidade), que têm efeitos distintos | "Comunicado URGENTE" do 116/2025 (29/08): "suspende" o Edital, mas encerra o certame |
| **Suspensão** | **Não** | Paralisação temporária dos efeitos, que exige motivação (Lei nº 9.784/1999, art. 50, VIII: motivam-se os atos que "importem anulação, revogação, suspensão ou convalidação") | 116/2025, 23/08 (inscrições, sem data de retomada) |
| **Revogação** | **Não** como figura; o cancelamento a absorve | Lei nº 9.784/1999, art. 53, e Súmula 473 do STF: revoga-se por conveniência e oportunidade, respeitados os direitos adquiridos. Efeito para a frente | 116/2025, 29/08, na substância |
| **Anulação** | **Não** | Lei nº 9.784/1999, arts. 53 e 54: anula-se por ilegalidade, com efeito retroativo e prazo decadencial de cinco anos para atos favoráveis | Nenhum caso lido |
| Suspensão de **pessoa** (`107`) | Sim, e não é desta frente | — | — |
| Cancelamento da **inscrição** (`190`) | Sim, ato da titular | — | — |

[I] O GPS **não presume** equivalência, e não deve passar a presumir. Hoje, porém, ele obriga a
instituição a registrar como "cancelamento" tanto uma revogação quanto uma anulação, e não guarda qual
das duas foi. Decisão: `Q-SUS-5`.

### Pergunta 6. Documento formal

**Hoje.** [V][X] Suspensão e retomada não existem. O cancelamento não gera documento: "Edital e
documentos" do Edital cancelado lista só as publicações anteriores (captura `09`). O motivo vive no
`AtoAdministrativo`, que não tem forma pública (`processos/models.py:141-159`).

[R] Os três atos geram **documento publicado**, no molde da Prorrogação da validade:

- composto pelo GPS, em PDF/A, com Autoridade Signatária e unidade congelada;
- numerado por Edital, append-only;
- listado em "Edital e documentos" (`divulgacao/models.py:619-634`, `ProrrogacaoDaValidade` e `numero`).

O título pode ser "Comunicado de suspensão das inscrições" sem que o ato seja um Comunicado livre. A
decisão de 16/12 já o admite: a natureza do documento pode diferir da do evento, desde que o ato tenha
modelo e efeito próprios. A Lei nº 9.784/1999, art. 50, VIII, exige motivação para a suspensão e a
revogação [E]. Por isso o motivo, que hoje é interno, **vai ao documento**, sob a mesma orientação contra
dados pessoais da `192`. Decisão: `Q-SUS-4`.

### Pergunta 7. Notificação

**Hoje.** [V] Nenhuma origem de aviso da `066` cobre Retificação, cancelamento ou suspensão
(`avisos/domain/nomes.py:10-24`). Nenhuma alcança quem tem só rascunho. [X] Os dois cancelamentos desta
sessão não produziram aviso nem e-mail.

[R] Pela regra da casa ("e-mail quando o candidato precisa agir"):

- **Suspensão das inscrições:** avisar quem tem **rascunho**, porque precisa saber que não adianta
  continuar agora. Para quem tem **inscrição enviada**, o aviso é opcional, a não ser que a `Q-SUS-6`
  abra a desistência durante a suspensão.
- **Retomada:** avisar quem tem rascunho, porque ele precisa agir até o término.
- **Cancelamento:** avisar todos os inscritos e quem tem rascunho, porque o certame acabou e há direitos
  em jogo (recurso contra o cancelamento, devolução de documentos) [E].

Hoje é possível avisar **por pessoa** pela trilha da `066`, com origem própria ("origem `INTERRUPCAO`",
nome a decidir) e com a mesma regra de efeito nulo da FR-1242 da `066`
(`specs/066-avisos-complementares/spec.md:486-488`): **o aviso não suspende; o ato suspende**. A Lei nº
9.784/1999, art. 28, manda intimar os interessados dos atos de seu interesse [E].

### Pergunta 8. Atividades depois do cancelamento (pendente desde a `113`)

**Hoje.** [V][X] Tudo o que lê só o Processo continua (§2.2). O candidato do Edital cancelado recorreu e
teve o recurso admitido, sem que nenhuma tela dissesse que o Edital estava cancelado: nem o acompanhamento,
nem a fila do julgador, nem a peça do recurso (capturas `07`, `10`, `11`).

[R] A proposta padrão, a ser decidida pela instituição (`Q-SUS-9`):

| Atividade | Depois do cancelamento | Por quê |
|---|---|---|
| Consulta, relatórios, trilha, exportações já feitas | Continua | Preservação e transparência |
| Recurso **contra o cancelamento** | Fora do GPS por ora (processo administrativo) | Não há ato recorrível no GPS [E] |
| Recurso **já interposto** contra resultado | Encerrado por ato da comissão como **prejudicado** (perda do objeto), com fundamento. Novo julgamento de mérito, não | Um resultado de certame extinto não produz efeito [E] |
| **Interpor** recurso novo | Recusar | Idem |
| Avaliação, consolidação, ordem, corte, apuração, sorteio | Recusar | Não há certame |
| Publicar resultado, inscrições, convocados, agenda | Recusar | Idem |
| Convocação e chamada **sem desfecho** | Recusar novos atos; o desfecho registrável é "sem efeito por cancelamento" | Quem já foi convocado precisa de uma resposta formal |
| Requerimento de matrícula e entrega documental | Recusar envio novo; os já enviados ficam | Idem |
| Avisos | Só o do próprio cancelamento | Pergunta 7 |
| Retificação homologada presa | Hoje fica sem saída (`specs/113-…`; [X] captura `12`). Deve poder ser cancelada | Higiene da trilha |

### Pergunta 9. Prazo recursal adicional e sorteio não realizado

- **Prazo recursal adicional** (147/2025): [V] não há ato; só a Retificação da janela, que alcança atos já
  divulgados quando concede (`recursos/domain/janela.py:85-107`). Na `185`, o prazo é gravado no ato.
  [R] **Backlog, fora de B.** É ato dirigido a um subconjunto (os afetados por um incidente), sem relação
  com a interrupção do certame. Entraria em B só se a `Q-SUS-8` escolher a devolução de prazos (a). Aí o
  mecanismo seria o mesmo, e as duas coisas deveriam nascer juntas.
- **Sorteio não realizado** (128/2024, 59/2026): [V] para a lista **reservada**, a `155` decidiu a dispensa
  com ausência comprovada (`specs/155-destinacao-da-vaga-sem-concorrente/spec.md:718`, D-011). Para a
  lista **ampla**, a busca por "dispensa", "sem disputa" e "sem concorrente" em `sorteios/` e nas specs do
  sorteio não encontrou nada. [I] O GPS não registra a não realização por falta de disputa na ampla.
  [R] **Backlog, fora de B**, no fluxo do sorteio.

### Pergunta 10. Procedimento seguro enquanto nada disso existe

Respondida em §9, com a conclusão explícita: **não existe**.

---

## 4. Matriz caso real × GPS

| Caso | O que aconteceu | O que o GPS permite hoje | Reproduzido | Lacuna |
|---|---|---|---|---|
| 116/2025, 23/08 | Suspensão das inscrições "temporariamente", sem data de retomada | Nada que suspenda. Cancelar (final) ou Retificar o término (diz "encerradas") | [X] A Retificação que antecipa o término foi **recusada na publicação** por causa de uma prorrogação de vigência futura (captura `05`, `SUS-11`). O caminho análogo, já publicado pelo `seed_demo` no 26/2026, faz a página dizer "Inscrições encerradas em 06/12/2026." | `SUS-1`, `SUS-11` |
| 116/2025, 23/08 (rascunhos) | Quem estava preenchendo | O rascunho vira "não pode mais ser" (encerrar ou cancelar) | [X] captura `14` | `SUS-3` |
| 116/2025, 25/08 | Reabre, **sem datas novas** | Só nova Retificação de `endAt`, lida como "Prazo prorrogado por Retificação" | [V] `kit_textos.py:63-69` | `SUS-2` |
| 116/2025, 29/08 | "Comunicado URGENTE": suspende o Edital e as bolsas; oferta inviável | Cancelar: final, sem documento, sem aviso, recurso e convocação seguem | [X] 01/2026 e 51/2026 cancelados (capturas `02`, `06`–`14`) | `SUS-4` a `SUS-8` |
| 116/2025, 29/08 (inscrições enviadas) | O que acontece com elas? | Ficam `SUBMETIDA`. A situação diz "Aguardando resultado definitivo" | [X] captura `07` | `SUS-6`; #616 |
| 147/2025, 11/01/2026 | Prazo adicional de recurso só para os afetados | Retificação da janela (alcança todos); a `185` grava o prazo no ato | [V] | Backlog (pergunta 9) |
| 128/2024 e 59/2026 | "Não haverá sorteio": inscritos < vagas | Lista reservada: dispensa (`155`, D-011). Ampla: nada encontrado | [V] busca | Backlog (pergunta 9) |

---

## 5. Alternativas de modelagem

Constituição, Princípio IV: *"Entidades com ciclo de vida relevante DEVEM possuir estados e transições
explícitos. Flags booleanas dispersas NÃO DEVEM representar workflows complexos quando uma máquina de
estados for adequada."*

| Alternativa | Como seria | A favor | Contra |
|---|---|---|---|
| **A — Estado `SUSPENSO` do Edital** | `PUBLICADO ⇄ SUSPENSO`; `ESTADOS_QUE_RECEBEM` continua `{PUBLICADO}` | Máquina de estados explícita, que o Princípio IV prefere. Uma guarda única (o estado) | Suspende o **Edital** quando o caso mais comum é suspender só as **inscrições** (116/2025, 23/08). O motivo e o documento continuam precisando de um ato. Toca toda leitura do `status` do Edital |
| **B — Ato sobre o período, estado derivado** | `SuspensaoDasInscricoes` e `RetomadaDasInscricoes` append-only, uma retomada por suspensão (o banco recusa a segunda). O período ganha o estado derivado "suspenso" em `periodo_de_inscricoes` | Mesmo molde da `107` (`seguranca/models.py:98-134`) e da `187`. O documento e o motivo nascem com o ato. Uma só função muda o recebimento (`periodo.py:51-79`), e as superfícies de §2.3 já a leem | O "estado" não é coluna. Precisa ser derivado sempre pela mesma função, para não virar uma segunda fonte |
| **C — Flag `inscricoes_suspensas`** | Booleano no Edital | Barato | **Recusado pelo Princípio IV**: sem motivo, sem autor, sem histórico, sem documento |
| **D — Derivar de Retificação** | Suspender = Retificação de `endAt`; retomar = outra | Já existe | **Recusado por decisão** (Q-COM-7). Diz "encerradas", faz a retomada parecer prorrogação e pode ficar bloqueado (`SUS-11`) |

[R] **B para as inscrições.** Para o Edital inteiro, B também, com um conjunto de atos recusados
explicitamente durante a suspensão, ou A, se a validação jurídica disser que a suspensão do Edital é
estado do certame e não ato sobre um prazo (`Q-SUS-1`, `Q-SUS-5`).

---

## 6. UI e copy

[R] São propostas para a spec, e não implementadas.

- **Centro do Edital.** O cartão "Encerrar ou cancelar o Edital" passa a "Interromper o Edital", com três
  portas: "Suspender as inscrições" (reversível), "Encerrar" e "Cancelar" (irreversíveis). A suspensão
  mostra antes do ato quantos rascunhos e inscrições serão avisados e o que acontece com cada um (Princípio
  IV, alcance explícito). Hoje a confirmação do cancelamento diz **o que** será atingido, mas não **o que
  acontece com cada um**: "1 recurso aguarda decisão" não diz que o recurso continuará julgável (capturas
  `06`, `12`). Isso vale corrigir junto (`SUS-7`).
- **Página pública, cabeçalho.** A marca "Suspensa", e a frase "Inscrições suspensas desde dd/mm/aaaa.
  Veja o comunicado." O "Faltam N dias" some.
- **Cronograma (efeito sobre o #612).** O desfecho "interrompido" vale para o Edital **cancelado**, e a
  frase "o que estava em curso ou por vir não se realiza" está certa para ele. Para o Edital **suspenso**,
  ela seria falsa. O período em curso ganha "suspenso" e os Eventos futuros ficam com a data publicada e a
  marca "a confirmar". O #612 **não precisa ser refeito**: a suspensão acrescenta um terceiro ramo a
  `portal/leitura.py:58-65`, e não muda os dois que existem.
- **Rascunho.** Trocar "não pode mais ser" por uma frase verdadeira para os três casos: suspensa ("fica
  guardado"), cancelada ("o Edital foi cancelado") e encerrada (a frase de hoje). Hoje a mesma frase vale
  para o Edital cancelado e para o período que uma Retificação pode reabrir (`SUS-3`).
- **Requerimento no rascunho.** "As inscrições terminaram" também aparece para o Edital cancelado
  (`requerimentos/application/selectors.py:105`; captura `14`): `SUS-3`.
- **Acompanhamento e fila do julgador.** Dizer que o Edital foi cancelado. "Sua situação" está no #616.
  A fila e a peça do recurso, não (`SUS-6`).

## 7. Documento e notificação

Ver as respostas às perguntas 6 e 7. Resumo [R]:

| Ato | Documento | Título sugerido | Aviso |
|---|---|---|---|
| Suspensão das inscrições | Sim | "Comunicado de suspensão das inscrições" | Rascunhos (obrigatório); inscritos (`Q-SUS-6`) |
| Retomada das inscrições | Sim | "Comunicado de retomada das inscrições" | Rascunhos |
| Cancelamento do Edital | Sim, **inclusive retroativamente** para os já cancelados? (`Q-SUS-4`) | "Cancelamento do Edital nº …" (ou "Revogação", conforme `Q-SUS-5`) | Inscritos e rascunhos |

Cada documento entra no lote PDF/A do CI. É mais um tipo, como os Comunicados da `192` (§14, risco
"contagens"). Não fixamos o número de tipos aqui: mede-se na hora.

## 8. Riscos

| Risco | Probabilidade | Efeito | Mitigação |
|---|---|---|---|
| Comunicados em produção antes de B | Alta, se a L-1 for ignorada | O gestor "suspende" por texto, e o GPS continua recebendo | A chave desligada em produção (`specs/192-comunicados-do-edital/spec.md:558-563`) e esta auditoria (§9) |
| Cancelamento usado como suspensão | Média | Irreversível; recurso e convocação seguem sem aviso | Documentar no procedimento (§9) que **não** se usa |
| Retificação de término usada como suspensão | Alta (é o único caminho reversível) | Diz "encerradas", e a retomada vira "prorrogação". Pode ficar bloqueada (`SUS-11`) | Idem |
| Recurso e convocação operáveis depois do cancelamento | Certa, hoje ([X]) | Ato sem efeito praticado em nome da instituição | `Q-SUS-9` |
| Suspensão do Edital sem devolver prazos | Média | Candidato perde prazo recursal ou documental durante a suspensão | `Q-SUS-8` |
| Validade correndo durante a suspensão | Baixa no curto prazo | Lista expira sem ter sido usada | `Q-SUS-7` [E] |
| Guarda nova espalhada pelos comandos (48 usos de `with comando_de_comissao(` em 28 arquivos fora de `tests/`, contados em `572f3538`) | Alta, se a suspensão do Edital vier junto | Regressões, ou esquecer algum comando | Começar pelas inscrições (uma função); suspensão do Edital por guarda única em `comando_de_comissao` |

## 9. O procedimento seguro: não existe

**Pergunta.** Existe hoje um caminho seguro para uma suspensão real? A condição L-1 da `192` pede um
procedimento "que interrompa de fato o recebimento", e diz que Comunicado, cancelamento irreversível e
Retificação que apenas simule o fim **não são equivalentes** (`specs/192-comunicados-do-edital/spec.md:815-819`).

**Resposta: não existe.** [V][X] Cada caminho que o GPS oferece, conferido:

| Caminho | Interrompe o recebimento? | Reversível? | Diz a verdade ao público? | Disponível a qualquer momento? | Atende à L-1? |
|---|---|---|---|---|---|
| Comunicado livre (`192`, ainda não implementado) | **Não**: efeito nulo por desenho | — | Diz "suspenso" enquanto o GPS recebe | — | **Não** |
| Cancelar o Edital | Sim, imediato | **Não** (`processos/domain/finalizacao.py:96-100`) | Diz "cancelado", e não "suspenso"; não publica documento | Sim, só para o Gestor | **Não** |
| Retificar o término para agora | Sim, depois de publicada | Sim, por outra Retificação | Diz "encerradas"; a retomada aparece como "prorrogação" | **Não**: três pessoas (elaborar, homologar, publicar), Autoridade Signatária, e **recusada** quando há prorrogação de vigência futura no mesmo campo ([X] captura `05`, `SUS-11`) | **Não** (decisão Q-COM-7) |
| Retificar para tirar a designação do período (`isRegistrationPeriod`, retificável: `editais/domain/mutabilidade.py:484`) | Sim, por consequência: período "não designado" não recebe (`periodo.py:69-70`) | Sim, por outra Retificação | **Pior**: a página deixa de falar de prazo, sem dizer por quê (`periodo.py:54-55`) | Mesmo ciclo | **Não**. [I] Não executado |
| Retificar o `status` do Evento para cancelado | — | — | — | **Não existe**: o campo é derivado e a Retificação o recusa (`mutabilidade.py:473`; `colecoes.py:178-199`) | — |
| Encerrar o Edital | — | — | — | **Recusado** com o período aberto (`113`; [V] `processos/application/pendencias_do_edital.py:158`) | — |

**Conclusão, para o registro da liberação.** Em 16/12/2026, na `main` em `572f3538`, **não há
procedimento institucional e operacional seguro para uma suspensão real** das inscrições ou do Edital no
GPS. A condição **L-1** da `192` **não está cumprida**, e os Comunicados do Edital **não devem ser
liberados em produção**. A chave `COMUNICADOS_DO_EDITAL` continua desligada lá (FR-9481 da `192`). Esta
auditoria não propõe procedimento provisório. A decisão de 16/12 já recusou os três candidatos, e a
análise acima confirma a recusa com evidência.

[R] **O que cumpriria a L-1, no mínimo:** o **ato de suspensão e o ato de retomada das inscrições** do
recorte de §11, incremento 1. Eles interrompem e devolvem o recebimento, publicam documento, avisam os
rascunhos e não tocam o Cronograma. A suspensão do Edital inteiro não é necessária para a L-1, se o
produto aceitar que a interrupção definitiva siga pelo cancelamento (`Q-SUS-10`).

## 10. Decisões pendentes

| # | Questão | Proposta padrão desta auditoria |
|---|---|---|
| **Q-SUS-1** | A suspensão das inscrições é estado do Edital ou ato sobre o período? | Ato sobre o período, com estado derivado (alternativa B) |
| **Q-SUS-2** | O que acontece com os rascunhos durante a suspensão? | Ficam guardados, só para leitura, e voltam editáveis na retomada |
| **Q-SUS-3** | A retomada redefine datas pelo próprio ato ou por Retificação? | Por Retificação, citada pelo ato. Sem data nova, devolve o período publicado. Recusa se o término já passou |
| **Q-SUS-4** | Documento e aviso obrigatórios? E o documento do cancelamento, também para Editais já cancelados? | Sim nos três atos. Para os já cancelados, um documento posterior, só a pedido, sem reescrever o ato |
| **Q-SUS-5** | Suspensão do Edital × cancelamento × revogação × anulação: o GPS distingue? | Levar à procuradoria. Até lá, o cancelamento passa a declarar a espécie (revogação ou anulação) no documento, sem estado novo |
| **Q-SUS-6** | A titular pode cancelar a inscrição (`190`) durante a suspensão? | Sim. A FR-9200 da `190` passaria a dizer "enquanto o Edital recebe inscrições **ou as tem suspensas**" |
| **Q-SUS-7** | A suspensão do Edital suspende a contagem da validade (`187`)? | Não, sem decisão jurídica (LC nº 173/2020, art. 10, é precedente por lei) [E] |
| **Q-SUS-8** | A retomada do Edital devolve os prazos que corriam? | Decidir junto com a suspensão do Edital, que fica para depois |
| **Q-SUS-9** | O que o cancelamento recusa (pendente desde a `113`)? | A tabela da pergunta 8 |
| **Q-SUS-10** | A L-1 se cumpre só com a suspensão das inscrições? | Sim. A interrupção definitiva continua pelo cancelamento, que ganha documento e aviso |
| **Q-SUS-11** | Qual é a base para compor uma Retificação quando há outra de vigência futura? | Registrada no [achado](achado-retificacao-imediata-sobre-vigencia-futura.md), para decisão de governança |

## 11. Recomendação de recorte para o SDD

[R] **Spec B, em dois incrementos**, depois das decisões `Q-SUS-1` a `Q-SUS-4`, `Q-SUS-6` e `Q-SUS-10`:

1. **Incremento 1: suspensão e retomada das inscrições.** Cumpre a L-1.
   - Atos append-only, com documento em PDF/A, Autoridade Signatária, numeração por Edital e listagem em
     "Edital e documentos".
   - Estado derivado em `periodo_de_inscricoes`.
   - Marca e frase na página, na vitrine, no Cronograma, na Agenda e no Kit.
   - Rascunhos preservados.
   - Aviso aos rascunhos pela `066`.
   - Capacidade própria (a quem: Gestor? Presidência? decisão junto da `Q-SUS-4`).
2. **Incremento 2: cancelamento com documento, espécie e aviso, e o que ele recusa** (`Q-SUS-5`,
   `Q-SUS-9`). Fecha o `SUS-4` ao `SUS-8`.

**Depois, e só com a validação jurídica:** a suspensão do Edital inteiro (`Q-SUS-7`, `Q-SUS-8`).
**Backlog, fora de B:** prazo recursal adicional e sorteio não realizado na lista ampla (pergunta 9).

### Nota para a spec dos Comunicados (`192`)

- A L-1 continua aberta (§9). Nada nesta auditoria pede mudança na `192`.
- Quando B existir, a orientação da tela de Comunicado (`specs/192-comunicados-do-edital/spec.md:377`,
  "o GPS não tem ato de suspensão") precisará apontar para o ato. Fica anotado para quem especificar B.
- O documento da suspensão é **outro tipo**, e não um Comunicado com outro título (decisão de 16/12).

---

## 12. Achados

| # | Achado | Marca | Encaminhamento |
|---|---|---|---|
| `SUS-1` | Não há suspensão das inscrições | [V][X] | Spec B, incremento 1 |
| `SUS-2` | A retomada por Retificação aparece como "prorrogação" | [V] | Spec B |
| `SUS-3` | O rascunho diz "não pode mais ser" e "As inscrições terminaram" em casos em que pode voltar, ou em que o Edital foi cancelado | [V][X] | Spec B (copy) |
| `SUS-4` | O cancelamento não gera documento e não publica o motivo | [V][X] | Spec B, incremento 2 |
| `SUS-5` | O cancelamento não avisa ninguém | [V][X] | Spec B, incremento 2 |
| `SUS-6` | Depois do cancelamento, a fila do julgador e a peça do recurso não dizem que o Edital foi cancelado; "Sua situação" está no #616 | [X] | Spec B, incremento 2; #616 |
| `SUS-7` | A confirmação do cancelamento diz o que será atingido, mas não o que acontece com cada coisa | [V][X] | Spec B, incremento 2 |
| `SUS-8` | Recurso, convocação, avaliação, sorteio, agenda e publicação de resultado seguem operáveis depois do cancelamento | [V][X] | `Q-SUS-9` |
| `SUS-9` | A Retificação homologada fica presa depois do cancelamento | [X] captura `12` | Já descrito no parecer A-11; `Q-SUS-9` |
| `SUS-10` | Nenhuma origem de aviso alcança quem tem só rascunho | [V] | Spec B |
| `SUS-11` | Com uma Retificação de vigência futura publicada, a tela não compõe Retificação imediata do mesmo campo; a publicação é recusada com 409 | [X] captura `05` | **Fora do escopo:** [`achado-retificacao-imediata-sobre-vigencia-futura.md`](achado-retificacao-imediata-sobre-vigencia-futura.md) |

## 13. Cenários

### 13.1 Executados nesta sessão ([X], banco `ps_suspensao_1216`)

| # | Cenário do roteiro | Como | Resultado | Captura |
|---|---|---|---|---|
| 1 | Ações do Gestor com período vigente | `gustavo.gestor`, Edital 01/2026 | Só "Encerrar" e "Cancelar", irreversíveis | `01` |
| 2 | Suspender com período vigente (pelo único caminho reversível) | Retificação que antecipa o término, com `ana.elaboradora` → `bruno.homologador` → `carla.publicadora` | **Recusada na publicação (409)** por causa da prorrogação de vigência futura do `seed_demo` | `04`, `05` |
| 3 | Prorrogar ou reabrir por Retificação | Não executado como ato novo (o cenário 2 o bloqueou). O `seed_demo` já publicou: o 26/2026 com o término antecipado ("Inscrições encerradas em 06/12/2026.") e o 01/2026 com a prorrogação futura | Observado na página pública | — |
| 4 | Cancelar com recurso pendente | Bruno recorre; Gestor cancela o 51/2026 | A tela lista "1 recurso aguarda decisão" sem dizer o que acontece com ele | `06` |
| 5 | Atividade depois do cancelamento | Bruno recorre de novo; o julgador admite | **Aceitos** | `07`, `08`, `10`, `11` |
| 6 | Página pública do cancelado | — | "Edital cancelado em 16/12/2026. Não recebe inscrições."; resultado com "recurso até 21/12/2026"; nenhum documento do cancelamento | `09` |
| 7 | Cancelar com rascunho | Rita abre o rascunho; Gestor cancela o 01/2026 | A tela adverte o rascunho e a Retificação presa. O rascunho fica "não pode mais ser"; o Requerimento, "As inscrições terminaram" | `03`, `12`, `14` |
| 8 | Cronograma do cancelado depois do #612 | — | Frase do desfecho; nenhum "Acontecendo agora" | `13` |
| 9 | Aviso | Contagem no banco e no servidor | Zero `Aviso`; só os e-mails de código de acesso | — |

O cenário "cancelar com inscrições enviadas" coincide com o 4 e o 5: o 51/2026 tinha cinco inscrições
`SUBMETIDA`. Elas continuam `SUBMETIDA`.

O banco `ps_suspensao_1216` pode ser descartado (`dropdb ps_suspensao_1216`). A entrada
`auditoria-suspensao` do `.claude/launch.json` serviu à sessão e **não** foi versionada.

### 13.2 Cenários de aceitação esperados (para a spec; não executados, porque não existem)

1. **Suspender com período vigente.** O Gestor suspende com motivo e Autoridade.
   - O recebimento para.
   - A página diz "Inscrições suspensas desde …" e a marca é "Suspensa".
   - "Edital e documentos" lista o documento da suspensão.
   - Os rascunhos recebem aviso e continuam guardados.
   - O Cronograma marca o período como suspenso, sem "não se realiza".
2. **Retomar antes do término.** O período volta como publicado, e "Faltam N dias" volta. Documento e
   aviso aos rascunhos. **Nenhuma** frase de "prorrogação".
3. **Retomar depois do término publicado, sem Retificação.** Recusado, com a frase que manda retificar o
   término primeiro.
4. **Duas suspensões abertas.** A segunda é recusada pelo banco.
5. **Suspensão concorrente com envio.** O envio que chega depois do ato é recusado; o que chegou antes
   vale. Mesma trava do recebimento.
6. **Cancelar com recurso pendente.** O cancelamento declara o que acontece com o recurso. Depois dele,
   interpor é recusado, e o recurso pendente só pode ser declarado prejudicado (conforme `Q-SUS-9`).
7. **Cancelar com convocação sem desfecho.** Conforme `Q-SUS-9`.
8. **Documento do cancelamento.** Listado em "Edital e documentos", com a espécie e o motivo.

## 14. Método e conferência

- **Leitura:**
  - o código citado;
  - as specs `113`, `187`, `190`, `066`, `155` e `192`;
  - o parecer A-11 e a auditoria dos comunicados;
  - os dois mapas de guardas desta sessão, feitos por subagentes de leitura e conferidos linha a linha
    antes de entrar no texto.
- **Interface:** banco próprio, porta 8216, identidades de demonstração. O código de acesso do portal foi
  lido no terminal do servidor (backend de e-mail de console).
- **Conferência das citações:** cada `arquivo:linha` deste documento foi relido em `572f3538` depois da
  redação.
