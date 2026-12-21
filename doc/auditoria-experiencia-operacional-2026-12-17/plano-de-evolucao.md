# Plano de evolução da experiência operacional do GPS

*17/12/2026 · parte da [auditoria de experiência operacional](../auditoria-experiencia-operacional-2026-12-17.md)
· nada implementado, nenhuma spec aberta. A matriz que sustenta o primeiro incremento está em
[`matriz-de-cobertura-operacional.md`](matriz-de-cobertura-operacional.md).*

> **Estado em 18/12/2026.** Este documento é de 17/12, e o que segue descreve o GPS daquele dia. Desde então entraram na
> `main` a U1, as correções comprovadas (#637), a spec 196, Minhas atividades de todas as responsabilidades (#638 a #641),
> que é a MA-1 deste plano, e a Visão do Sistema e as Novidades com as duas (#642). A correção da instrução do recurso
> impedida (#643) está aberta. Os cenários de treinamento que faltam (CEN-1) estão em curso, numa sessão própria. O que
> mudou está descrito na [Visão do Sistema](../../docs/visao-sistema/index.html), em *Minhas atividades*.

O objetivo, nas palavras da decisão de 17/12: o GPS deixar de ser um sistema que **permite**
gerenciar processos seletivos e passar a ser um sistema que **conduz** a execução deles.

## 1. Decisões do usuário (17/12/2026)

Registradas como foram tomadas, depois da leitura do relatório.

| # | Assunto | Decisão |
|---|---|---|
| 1 | Cobertura de Minhas atividades | **Aprovada a revisão da D-004 da `160`.** Minhas atividades é o ponto de entrada unificado das pendências operacionais da pessoa, qualquer que seja a origem da responsabilidade: papel na unidade, comissão, presidência, alocação, designação. Derivada do estado real, sem tarefa persistida nem motor de workflow, e sem virar catálogo de ações possíveis. A relação com a `161` deve ser avaliada para não sobrepor. |
| 2 | Correções de coerência e textos | **Aprovadas**, agrupadas num incremento de UX operacional. O contador da Retificação é tratado como possível defeito funcional. |
| 3 | Operação do Edital publicado | **Aprovada** a descoberta por intenção e a continuidade dos fluxos: onde estou, o que acabei de fazer, qual o próximo passo, quem é o próximo responsável, como volto. **Nenhuma ação inexistente, desabilitada ou incompatível com o estado é oferecida.** |
| 4 | Receitas de Etapa e mapa do certame | **Prototipar primeiro**, com quem elabora Editais. A receita aproxima a linguagem do GPS da de quem elabora, e não é só atalho de formulário. Nenhuma taxonomia rígida de Etapas sem necessidade demonstrada. Exemplos: entrevista, heteroidentificação, análise documental, análise curricular por barema, prova de desempenho didático. |
| 5 | Guia do GPS | **Spec própria aprovada** (a D-014 da `168`), especificada agora; tutoriais produzidos depois das interfaces estabilizadas. Separação entre documentação conceitual, tutoriais e ajuda contextual. Catálogo versionado, vínculo com rotas e cenários, verificação automática. **Nenhum tutorial de funcionalidade inexistente ou desligada em produção.** |
| 6 | Governança | **Aprovado** o critério "Operação e ajuda" em toda spec nova, com verificação proporcional e sem burocracia. |
| 7 | Validação com pessoas | Antes de consolidar decisões de interface que dependem de hipótese de comportamento; **não bloqueia** a correção de defeito comprovado. |
| 8 | Sequência | Correções → Minhas atividades → operação → composição → Guia → governança contínua. **Um incremento validado de cada vez**, sem implementação ampla e simultânea. |

## 2. O que o complemento da auditoria acrescentou

Percorridos em 17/12, depois das decisões (seção 11 do relatório):

- **Homologação** funciona pela faixa da lista, com "desde". A mesma faixa da Publicadora mostra
  "Conferir e publicar o Edital" e **não** mostra "Publicar o resultado" pendente noutro Edital.
- **Recurso**: o Julgador decide sem poder abrir a avaliação contestada, e **a instrução, que só a
  presidência ou o Gestor podem fazer, não aparece como atividade de ninguém**. A decisão gravada
  não tem confirmação nem diz quem age depois.
- **Convocação** é o percurso mais bem conduzido do GPS: serve de padrão para os outros.
- **Formalização**: designar quem recebe é "Sua" no Centro e não está em Minhas atividades.
- **Encerramento**: a tela diz "Nenhuma pendência" com ações abertas; o Centro diz ao Gestor
  "2 ações são suas" e Minhas atividades dele está vazia.
- **Contador da Retificação**: é defeito de formulário — duas opções com o mesmo valor vazio,
  e uma delas ("Sem restrição") promete o que o valor não diz.
- **Publicação própria de resultado de Etapa** não tem cenário de treinamento.

## 3. Specs: aproveitar, revisar, criar

| Spec | Situação hoje | No plano |
|---|---|---|
| `160` Minhas atividades | implementada | **revisada pela MA-1**: caem a D-004 (só bases de vínculo), a 2ª decisão do estudo (o Gestor sem a condução) e a exclusão dos "atos que são só acesso"; a 7ª (formalização fora) é revista; ficam a D-005 (a linha é a célula), a D-006 (agrupar o mesmo ato), a D-007 (data é fim de espera, com origem) e a D-008 (sem contador na barra) |
| `161` Quem faz o quê | especificada, sem código | **aproveitada como está**: é a lente do Edital. O resolvedor de responsáveis que ela define (FR-6907: papéis da unidade pelas pessoas com vínculo vigente) passa a ser peça comum, usada também pela MA-2 |
| `104` Ações disponíveis · faixa da lista (`trabalho.py`) | implementada | **absorvida pela MA-1**: a faixa deixa de ser uma segunda lista pessoal |
| `127` Andamento · `136`/`138` Centro | implementadas | **fonte única** das linhas de Minhas atividades (D-005 da `160`); a MA-1 acrescenta naturezas, e não frases |
| `139` Chegada ao ato e volta | implementada, uma tarefa aberta | **base da OP-1**, que estende o retorno às telas que ficaram de fora |
| `148` Publicação das inscrições | implementada | ganha **derivação** na MA-1 (hoje nenhuma lista a cobra) |
| `185` Resultado da Etapa | implementada | a tela crua entra na **OP-1** |
| `018`/`036` Recursos | implementadas | "Instruir o recurso" ganha derivação na MA-1; o que o Julgador vê do contestado é **decisão do usuário** (seção 6) |
| `134` Cenários de treinamento | implementada | **revisada pela CEN-1**: os cenários que faltam |
| `168` Novidades (D-014) | implementada | origem da **spec do Guia** |
| spec de suspensão (Q-SUS-1 a 11) | pendente do usuário | fora deste plano; o Guia e a OP-2 só falam de suspensão quando ela existir |
| `.specify/templates/` | de fábrica | **revisados pela GOV-1** |

Specs novas: **MA-1**, **MA-2**, **U1** (pode ir sem spec própria, como correção — decisão do
usuário), **OP-1**, **OP-2**, **COMP-1** (estudo), **COMP-2**, **Guia** e **CEN-1**. A numeração
sai do `--number` no momento de cada uma.

## 4. Os incrementos

Cada um fecha sozinho, com critério de aceite verificável. **Dep.** = o que precisa estar
mergeado antes.

### Onda 1 — Correções comprovadas

**U1 · Defeitos e incoerências comprovados.** Sem decisão de produto pendente; cada item tem
evidência no relatório.

| Item | Critério de aceite |
|---|---|
| Retificação: opção vazia duplicada | Todo `select` do formulário da Retificação tem **uma** opção por valor; o contador abre em "Nenhum campo alterado ainda"; o rótulo do vazio diz o que o vazio grava. Um teste varre os selects da Retificação de um Edital com Etapa restrita e reprova valor repetido |
| Ajuda desatualizada da Etapa ("Avaliações por inscrição") | O texto reflete a `165`: a Etapa com decisão e regra de deliberação tem resultado |
| Encerrar o Edital | A tela lista as providências abertas, pela mesma derivação do Centro, em vez de "Nenhuma pendência registrada"; "o que aparece acima" só existe quando há lista |
| Decisão de recurso | Retorno com o que foi gravado e quem age em seguida, no padrão da `139` |
| Lista de Processos | A frase "Nenhum ato… aguarda você" deixa de negar o que Minhas atividades mostra |
| "Em espera" em Minhas atividades | O impedido sai do grupo das esperas e ganha o link da saída |
| Processo com todos os Editais finais | A página do Processo diz ao Gestor que o Processo pode ser encerrado |

Dep.: nenhuma. **Pode começar já**, em paralelo com a spec da MA-1, porque não toca os mesmos
arquivos e a decisão 7 diz que defeito comprovado não espera validação.

**U2 · Um nome para cada ato.** O Centro diz "Classificar a lista" e "Definir até onde se chama";
Minhas atividades e as telas de destino dizem "Emitir a ordem" e "Emitir o corte". Critério: uma
tabela de nomes canônicos (o nome simples e o nome do GPS de cada ato), aplicada na fonte — a
derivação e os títulos das telas —, e um teste que prende a tabela. Dep.: **a escolha dos nomes é
do usuário**, de preferência validada com a equipe; a implementação vem antes ou junto da MA-1,
porque as duas mexem na mesma derivação.

### Onda 2 — Minhas atividades

**MA-1 · Minhas atividades de todas as responsabilidades** — *o primeiro a especificar.*

Escopo:
- **Todas as bases**: vínculo (presidência, alocação à Etapa, alocação à conferência, designação
  para a formalização) e papel da unidade (Elaborador, Homologador, Publicador, Julgador de
  recursos, Gestor, Exportador de matrículas), dentro da unidade da pessoa.
- **Três grupos**, na linguagem que o usuário propôs: *Requerem sua ação* (pendência e decisão),
  *Impedidas* (com quem resolve e o link da saída) e *Em espera* (com a data e de onde ela vem).
  O que está com outra pessoa é a MA-2.
- **Disponível ao papel × atribuída a você**: a linha diz a base — "como Publicador" (qualquer
  pessoa com o papel na unidade pode fazer) ou "designada a você" (vínculo nominal).
- **Sem duplicidade**: um ato sobre um objeto é uma linha, mesmo que a pessoa tenha duas bases;
  as bases aparecem juntas na linha.
- **Novas derivações**, onde hoje nenhuma lista cobra: publicar a relação e a homologação das
  inscrições (`148`), instruir o recurso, definir e designar para a formalização, exportar para o
  setor designado. A lista completa sai da matriz.
- **A faixa da lista de Processos** é absorvida: some, ou vira um resumo que aponta Minhas
  atividades (decisão da spec).
- **Fora**, de propósito: as ações opcionais (retificar por iniciativa, comunicado, acrescentar
  vaga, encerrar sem pendência) — são a OP-2; prazo inventado; contador na barra; tarefa gravada.

Critérios de aceite:
1. Para cada linha da matriz classificada como pendência ou decisão, com responsável, existe um
   cenário em que **a pessoa responsável a vê** e **quem não tem a base não a vê**.
2. A Publicadora do SIM04 vê "Publicar o resultado"; a presidência do SIM17 vê "Designar quem
   recebe os documentos"; o Gestor de um Processo sem presidência vê a condução.
3. Uma pessoa com papel de unidade e presidência no mesmo Edital vê o ato uma vez.
4. "Nada depende de você agora" aparece só quando nenhuma base tem pendência.
5. Toda linha leva ao contexto de execução (Edital, Etapa, marco, lista, âncora).
6. Toda data diz a origem; nenhuma linha diz "atrasado".
7. O custo de consulta por base é medido e preso em teste (a `160` mediu ~80 consultas por Edital
   presidido; papel da unidade alcança todos os Editais da unidade — a spec decide o teto).

Dep.: a matriz (este documento); **CEN-1** para os critérios 1 e 2; U2 recomendável.
Validação com pessoas: o wireframe W1, revisto com os três grupos, antes do plano de implementação.

**161 · Quem faz o quê** — implementar a spec como está, depois da MA-1, com o resolvedor de
responsáveis como peça comum. Dep.: MA-1.

**MA-2 · O que eu conduzo e está com outra pessoa.** É o "Aguardando outros papéis" do esboço do
usuário. Para quem conduz o Edital (presidência; o Gestor, quando não há presidência), uma linha
por ato parado noutra mão, com o papel e, quando o resolvedor da `161` encontra, o nome — e o link
para o bloco "Quem faz o quê" do Centro. **Divisão de trabalho com a `161`:** a `161` responde, num
Edital, "quem responde por cada frente"; a MA-2 responde, entre Editais, "o que eu coordeno está
parado onde". As duas leem o mesmo resolvedor, e nenhuma grava nada. Critério: nos cenários C08 e
SIM04, a presidência vê "Decidir 1 recurso — com quem julga recursos" e "Publicar o resultado — com
quem publica", e nenhuma linha da MA-2 repete uma da MA-1. Dep.: MA-1 e 161.

### Onda 3 — Operação do Edital

**OP-1 · Continuidade dos fluxos.** Todo ato confirmado na gestão volta à gestão com quatro
coisas: o que foi gravado, o próximo passo, quem age nele e a volta ao Edital — o padrão que a
convocação já tem. Alcança: Distribuição e consolidação (a trilha passa a incluir o Edital),
publicação do resultado da Etapa (hoje sem trilha e redirecionando ao portal), homologação,
Retificação e decisão de recurso, se não tiverem saído na U1. Critério: um teste percorre as rotas
de ato da gestão e reprova a que redireciona para fora dela ou volta sem o bloco. Dep.: nenhuma
técnica; depois da MA-1 para que "quem age" use o mesmo nome.

**OP-2 · Ações por intenção.** No alto do Centro, "Precisa fazer outra coisa?": corrigir o Edital
ou mudar uma data (Retificação), informar os candidatos (comunicado, só onde a chave está ligada),
ver as inscrições, encerrar ou cancelar — cada uma dizendo **quem pode**. Critério: nenhuma entrada
para ação inexistente, desligada ou incompatível com o estado; a entrada que a pessoa não pode
praticar nomeia o papel, e não a permissão. Dep.: OP-1. Validação com pessoas: W2.

### Onda 4 — Composição do Edital

**COMP-1 · Protótipos: receitas e mapa do certame** (estudo, sem implementação).
- **Receitas**: para cada exemplo — entrevista, heteroidentificação, análise documental, análise
  curricular por barema, prova de desempenho didático —, como quem elabora a descreve no Edital, e
  em que configuração existente do GPS isso se traduz, com as variantes (eliminatória ou
  classificatória, com ou sem agenda, com ou sem publicação própria, com ou sem barema). Os Editais
  da amostra (`~/Downloads`) dão a linguagem real.
- **Mapa do certame**: protótipo navegável do W6 sobre dois Editais reais, mostrando Etapa → marco
  → corte → resultado → convocação, o que o candidato vê em cada ponto e onde a configuração está
  incompleta.

Critério: cada exemplo se resolve sem campo novo, **ou** o estudo demonstra o campo que falta; a
decisão sobre tipo de Etapa sai daqui, com evidência. Validação: duas ou três pessoas que elaboram,
com os protótipos. Dep.: nenhuma — pode começar em paralelo com a onda 2, por ser estudo.

*18/12, revisto em 20/12 (v3): os protótipos estão em [`prototipos-composicao.html`](prototipos-composicao.html),
com "receitas" renomeadas para **modelos de etapa**. O bloco de 15 minutos da validação está em
[`roteiro-validacao-composicao.md`](roteiro-validacao-composicao.md), e os achados da construção,
separados, em [`achados-da-composicao.md`](achados-da-composicao.md).*

**COMP-1 encerrada em 20/12/2026: a v3 foi aprovada pelo usuário**, e não haverá outra rodada de
protótipo. A COMP-2 especifica os modelos de etapa e o mapa do certame, com os direcionamentos dados
nas revisões e mais três:
- **o pré-preenchimento é requisito**: o modelo sugere todo valor inicial razoável, e o elaborador o
  muda;
- **a confirmação acompanha a configuração**: se uma mudança revela um campo que elimina o candidato
  ou o tira da reserva, ele também pede confirmação (achado C-17);
- **a validação com os elaboradores continua planejada** (o bloco de 15 minutos), e o que ela
  mostrar entra na COMP-2.

**COMP-2 · Implementação** do que a COMP-1 validar, mais a ajuda da composição que a auditoria
apontou (Caráter, Peso, alcance e efeito sem explicação; Cronograma sem bloco de ajuda; o documento
do barema que vem de passo posterior). Dep.: COMP-1 e decisão do usuário.

### Onda 5 — Guia do GPS

**GUIA-1 · Spec do Guia** — *pode ser especificada já.* Catálogo versionado no molde das Novidades,
com telas por nome de rota, papéis, rótulos citados e cenário de conferência; entrada "Guia do GPS"
na barra, com busca e filtro pelo papel; ajuda contextual pelos blocos recolhidos que já existem;
guardiões de rota, papel, rótulo e cenário. A Documentação do Sistema continua como a lente
conceitual.

**GUIA-2 · Primeira leva de tutoriais**, só sobre telas estáveis. Em ordem: os que nenhuma onda
anterior vai mudar (convocar e conferir documentos, homologar e publicar o Edital, montar a agenda);
depois os da operação, quando a OP-1 e a OP-2 fecharem (publicar resultado, retificar e mudar data,
decidir recurso); por último os da composição, depois da COMP-2. Fica de fora o que não existe ou
está desligado em produção: suspensão das inscrições e comunicados, enquanto não liberados. Dep.:
GUIA-1; cada tutorial, a onda que mexe na sua tela.

### Onda 6 — Governança contínua

**GOV-1 · Critério "Operação e ajuda".** Três camadas, da mais leve à que bloqueia:
1. **No modelo de spec** (`.specify/templates/spec-template.md`): uma seção com as cinco perguntas —
   cria responsabilidade operacional? gera pendência para Minhas atividades? altera um fluxo
   existente? muda tutorial ou ajuda contextual? pede procedimento novo? Declarativa; custo de
   minutos por spec.
2. **A matriz como artefato conferido**: toda natureza que a derivação emite tem linha na matriz,
   com a classe e a decisão (entra em Minhas atividades, fica fora e por quê), no molde da
   `curadoria.toml` das Novidades. Natureza nova sem linha reprova a suíte. É a única que bloqueia,
   e é a que impede a lacuna desta auditoria de voltar.
3. **Tutoriais conferidos**: nascem com o Guia (rota, papel, rótulo e cenário existem).

Dep.: a camada 1 pode entrar já; a 2, com a MA-1; a 3, com o GUIA-1.

### Transversais

**CEN-1 · Cenários de treinamento que faltam** (revisão da `134`). Publicação própria de resultado
de Etapa; ordem emitida e resultado não publicado em mais de um Edital (a Publicadora pendente);
Processo sem presidência ativa; recurso a instruir; agenda publicada com avaliador; Edital
cancelado; convocação com prazo vencido. Critério: cada um carrega, verifica e restaura pelos
comandos existentes, e os critérios de aceite da MA-1 apontam para eles. Dep.: nenhuma; pode
começar já, em paralelo — toca só o app de treinamento.

**VAL · Validação com pessoas.** O protocolo e os cartões já existem
(`doc/teste-com-a-equipe-2026-11-13/`). Três sessões: o W1 revisto, antes do plano da MA-1; os
protótipos da COMP-1; os primeiros tutoriais.

## 5. Ordem e dependências

```
agora ──┬─ U1 (correções) ─────────────────────────────┐
        ├─ CEN-1 (cenários) ──────────┐                 │
        ├─ GOV-1, camada 1 (modelo)    │                 │
        └─ spec MA-1 ── VAL(W1) ── MA-1 ── 161 ── MA-2 ──┼─ OP-1 ── OP-2 ──┐
           U2 (nomes, decisão) ──────┘                    │                  │
           COMP-1 (estudo, em paralelo) ── VAL ── COMP-2 ─┴──────────────────┤
           GUIA-1 (spec) ─────────────────────────────────── GUIA-2 (leva a leva)
```

Proposta para agora, respeitando "um incremento validado de cada vez" na implementação: **a spec
da MA-1** numa sessão própria (uma spec por sessão), e, em paralelo, **a U1** — que é correção de
defeito comprovado e não espera validação. A CEN-1 e a camada 1 da GOV-1 são pequenas e
independentes, e podem ir quando o usuário quiser.

## 6. Decisões que ainda ficam com o usuário

1. **Os nomes dos atos** (U2): o nome simples do Centro, o termo do GPS, ou os dois na mesma linha?
2. **A faixa da lista de Processos** depois da MA-1: some, ou vira um resumo que aponta a página?
3. **O Gestor**: recebe a condução em Minhas atividades sempre, ou só onde não há presidência
   ativa? (A matriz e o Centro hoje discordam.)
4. **O julgamento cego**: o Julgador passa a ver a avaliação contestada, ou a instrução fica
   obrigatória antes do julgamento? É questão de norma (a decisão 018 trata do escopo institucional
   do recurso), e não de interface; a MA-1 só torna a instrução visível como atividade.
5. **U1 com ou sem spec**: as correções são pequenas e comprovadas; podem ir como PR de correção,
   com a rastreabilidade por achado, ou como spec curta.
