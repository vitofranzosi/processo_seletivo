# Feature Specification: Reprogramar o Cronograma

**Feature Branch**: `claude/244-reprogramacao-do-cronograma`

**Created**: 2026-12-29

**Status**: entrega 1A autorizada e implementada em 29/12/2026, com o escopo reduzido abaixo; 1B postergada

**Input**: "Aprovo a proposta de tela única de Reprogramação do Cronograma apresentada na auditoria.", com os refinamentos de 29/12/2026

**Evidência**: [auditoria](../../doc/auditoria-reprogramacao-do-cronograma-2026-12-29.md), com protótipo, e [estudo da composição por duração](../../doc/estudo-composicao-por-duracao-2026-12-29.md)

> **Faixa de identificadores.** Abre em FR-14600, SC-7950 e UX-4150. Entre todas as branches e worktrees de 29/12, os maiores números em uso eram 14511, 7903 e 4103. As pastas 241 a 243 estão em uso por outras branches.

## Por que esta feature existe

Quem reaproveita um Edital recebe as datas da edição passada. No 154/2025, importado para 2027, são 17 datas para trocar, 27 pendências e um impedimento. Só o modelo do GPS recalcula; o arquivo extraído do PDF, o Edital anterior e o modelo da instituição, não.

Trocar data por data também erra. Três Editais publicados pelo Cefor trazem o ano errado na abertura das inscrições (28/2026, 35/2026 e 173/2025).

A `028` proibiu o sistema de mover datas **sozinho** e previu que um deslocamento em bloco teria spec própria. É esta. Aqui quem move é a pessoa, depois de ver cada data.

## Revisão de 29/12/2026: a menor intervenção

O usuário autorizou só a 1A, com um princípio: **quem não usa a reprogramação continua com o GPS de hoje**. O que mudou nesta spec por isso:

- Na importação, "manter" vem sempre marcado (FR-14603). Antes, "reprogramar" vinha marcado quando as inscrições já tinham terminado, e ignorar a pergunta mudaria o destino.
- Postergados: a escolha no registro da importação, o lembrete dela e a retomada por 24 horas (FR-14604, FR-14619 e FR-14620). A retomada pediria mudar o script que protege a composição.
- A frase do Cronograma fica, e ganha um link (UX-4154).
- Nenhuma rotina existente mudou: o cálculo e a gravação são chamados como estão (D-006, D-010 e D-012).
- A 1B e a Frente 2 esperam a experiência das primeiras comissões.

## Duas entregas

| Entrega | O que traz | Histórias |
|---|---|---|
| **1A** | A tela, a escolha na importação e o acesso pelo Cronograma | 1 a 4 |
| **1B** | A lista do que o texto ainda diz da edição passada | 5 |

A 1A vale sozinha. A 1B depende do registro que a 1A grava.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — A nova edição a partir do PDF (Priority: P1, entrega 1A)

Ana importa o 154/2025 num Edital de 2027. A conferência pergunta se é uma nova edição. Ela escolhe reprogramar, importa, informa que as inscrições abrem em 01/03/2027, confere as 13 linhas, muda o término dos recursos por causa do feriado de 21/04 e grava.

**Why this priority**: é o caso que originou o pedido.

**Independent Test**: importar a extração do 154/2025, reprogramar para 01/03/2027 e comparar o rascunho antes e depois.

1. **Given** um arquivo cujas inscrições já terminaram, **When** Ana confere a importação, **Then** a pergunta diz isso, com "manter" marcado.
2. **Given** "reprogramar" escolhido, **When** ela importa, **Then** o rascunho recebe o arquivo como hoje, e a tela de reprogramação se abre.
3. **Given** a nova data, **When** ela calcula, **Then** cada Evento mostra a data atual e a nova, e nada foi gravado.
4. **Given** a prévia, **When** ela muda uma data e grava, **Then** o rascunho fica com as datas da tela, inclusive a mudada, e as horas de antes.
5. **Given** "manter as datas", **When** ela importa, **Then** o resultado é o de hoje.

### User Story 2 — O rascunho de qualquer origem (Priority: P1, entrega 1A)

A direção adia a publicação em duas semanas. Com o Edital pronto, Ana abre o Cronograma, escolhe "Reprogramar o Cronograma" e leva a abertura de 01/03 para 15/03. O mesmo botão serve a quem partiu de um Edital anterior ou de um modelo.

**Independent Test**: reprogramar um rascunho composto à mão, um reaproveitado e um derivado de modelo da instituição.

1. **Given** um Cronograma com Eventos, **When** Ana o abre, **Then** a ação está lá.
2. **Given** Eventos com data passada, **When** ela abre o Cronograma, **Then** o aviso de hoje também oferece reprogramar.
3. **Given** um Edital em revisão, homologado, publicado, encerrado ou cancelado, **When** alguém tenta, **Then** a ação não aparece, e o endereço responde como inexistente.

### User Story 3 — A data de partida está errada (Priority: P1, entrega 1A)

Ana importa o 28/2026. O documento diz que as inscrições abrem em 07/04/2025, um ano antes da publicação. A tela mostra o problema antes de calcular. Ana corrige para 07/04/2026 e segue.

**Why this priority**: sem isso, 15 dos 17 Eventos iriam para 2028.

**Independent Test**: importar as extrações do 28/2026 e do 154/2025 e ver que só a primeira pede confirmação.

1. **Given** uma data de partida suspeita, **When** ela tenta calcular sem responder, **Then** é recusado, e a tela diz o que falta.
2. **Given** a mesma data, **When** ela informa a correta, **Then** o cálculo parte da corrigida, e a prévia mostra as duas.
3. **Given** a mesma data, **When** ela confirma que está certa, **Then** o cálculo segue com ela.

### User Story 4 — Nada se perde pelo caminho (Priority: P2, entrega 1A)

Ana ajustou quatro datas e percebe que a abertura é outra. Recalcula, e os ajustes dela continuam. Por fim desiste, e o rascunho está como antes.

**Independent Test**: ajustar, recalcular e cancelar, comparando o rascunho a cada passo.

1. **Given** datas mudadas à mão, **When** ela recalcula, **Then** elas ficam como ela deixou, marcadas, e há uma ação para recalculá-las também.
2. **Given** a prévia aberta, **When** ela cancela, **Then** nada é gravado.
3. **Given** que outra pessoa gravou o rascunho nesse meio-tempo, **When** Ana grava, **Then** é recusado, e a prévia volta sobre o rascunho atual, com os ajustes dela.

### User Story 5 — O texto ainda fala da edição passada (Priority: P2, entrega 1B)

Depois de reprogramar, a Revisão avisa que a Apresentação diz "ingresso em fevereiro de 2026". Ana segue o link, corrige, e o aviso some. Outro trecho cita um curso de 2026 de propósito: ela marca "Já conferi".

**Independent Test**: reprogramar as oito extrações de 16/12 e comparar os trechos listados com os da auditoria.

1. **Given** um Edital reprogramado com texto antigo, **When** Ana abre a Revisão, **Then** vê o trecho, onde ele está e o link para corrigir.
2. **Given** a ocorrência marcada, **When** qualquer pessoa abre a Revisão, **Then** ela aparece como conferida, por quem e quando.
3. **Given** o texto daquele trecho mudado depois, **When** a Revisão se abre, **Then** a marca não vale para o texto novo.
4. **Given** ocorrências em aberto, **When** Ana submete, **Then** a submissão segue.
5. **Given** um Edital que nunca foi reprogramado, **When** a Revisão se abre, **Then** nada disso aparece.

### Edge Cases

- **EC-1 Nenhum Evento é o período de inscrições.** A data de partida é a do Evento que começa primeiro, e a tela o nomeia.
- **EC-2 O Cronograma está vazio.** A ação não aparece.
- **EC-3 A nova data é a atual.** A prévia diz que nada muda; ainda se pode ajustar linha a linha.
- **EC-4 Término antes do início.** Recusado na gravação, na linha. A prévia já o marca.
- **EC-5 Data fora de 2000 a 2100.** Recusada, como nos modelos do GPS.
- **EC-5a Um Evento do rascunho está fora do calendário.** O Cronograma aceita 31/12/9999. A tela nomeia o Evento e manda corrigi-lo antes.
- **EC-6 A publicação e a abertura têm o mesmo ano errado.** Não há como perceber pela distância. A pessoa vê as datas atuais na prévia.
- **EC-7 O rascunho declara a extração do sorteio.** Ela não anda. A prévia mostra a data dela e diz para conferir.
- **EC-8 Outra pessoa acrescentou ou removeu Evento.** A gravação é recusada, e a prévia volta com os Eventos de agora.
- **EC-9 Clique duplo em gravar.** A segunda gravação encontra a revisão mudada e nada altera.
- **EC-10 O Edital é reprogramado de novo.** Cada vez deixa o seu registro. A 1B considera todos.
- **EC-11 A nova edição cai no mesmo ano da antiga.** O ano sozinho deixa de ser indício; as datas antigas por extenso continuam sendo (FR-14632).

## Requirements *(mandatory)*

### Entrega 1A — quem, quando e por onde

- **FR-14600**: O GPS MUST oferecer uma única tela de reprogramação para o Cronograma do rascunho, a mesma para toda origem: arquivo importado, Edital anterior, modelo da instituição, modelo do GPS ou composição à mão.
- **FR-14601**: Ver e gravar MUST exigir a permissão de elaborar Edital, a unidade dele, o Edital em elaboração e um Processo que aceite mudança. Fora disso, a resposta MUST ser a de recurso inexistente.
- **FR-14602**: O Cronograma com Eventos MUST oferecer a ação. O aviso de Eventos passados MUST oferecê-la também.
- **FR-14603**: A conferência da importação MUST perguntar se as datas se mantêm ou se reprogramam, dizendo a primeira e a última data do arquivo. "Manter" MUST vir marcado, e a pergunta MUST dizer quando as inscrições do arquivo já terminaram.
- **FR-14604**: A importação MUST gravar o mesmo rascunho nas duas escolhas. *Postergado: levar a escolha ao registro da importação.*

### Entrega 1A — a data de partida

- **FR-14605**: A data de partida MUST ser o início do período de inscrições ou, sem ele, o do Evento que começa primeiro (EC-1).
- **FR-14606**: A tela MUST dizer a data atual, o dia da semana dela e que uma nova data no mesmo dia da semana mantém os dias da semana dos outros Eventos.
- **FR-14607**: A data de partida MUST ser tratada como suspeita quando o início dela está a mais de 180 dias do início dos dois Eventos vizinhos na ordem do Cronograma: o anterior e o seguinte ou, na ponta, os dois mais próximos.
- **FR-14608**: Com data suspeita, o cálculo MUST ser recusado até a pessoa confirmá-la ou informar a correta. O GPS MUST NOT corrigi-la por conta própria.
- **FR-14609**: A correção MUST valer só para o cálculo: quem recebe data nova é o Evento, na gravação, como os outros.

### Entrega 1A — o cálculo e a prévia

- **FR-14610**: Todos os Eventos MUST andar o mesmo número de dias corridos, com a hora local de início e de término preservada.
- **FR-14611**: O cálculo MUST ser o mesmo dos modelos do GPS, num lugar só. O que os modelos já aplicaram MUST continuar reconstruível com o mesmo resumo (FR-10426).
- **FR-14612**: A prévia MUST mostrar, de cada Evento, a data atual, a nova e o dia da semana, sem gravar nada.
- **FR-14613**: A pessoa MUST poder mudar na prévia o início e o término de qualquer Evento. A hora, a ordem, o tipo, a descrição, o local e os vínculos MUST NOT mudar por esta tela.
- **FR-14614**: A prévia MUST marcar, em palavras, a data anterior a hoje, o sábado ou domingo, o ano diferente do ano do Edital, o término antes do início e o Evento a mais de 180 dias dos dois vizinhos, pela regra do FR-14607.
- **FR-14615**: Só o término antes do início e a data fora de 2000 a 2100 MUST impedir a gravação. As outras marcas MUST NOT impedir.
- **FR-14616**: A prévia MUST dizer o que não anda: feriados e recessos não são conhecidos, datas de norma e datas escritas em texto ficam como estão.
- **FR-14617**: Quando o rascunho declara a extração do sorteio, a prévia MUST mostrar a data dela e dizer que ela não anda.

### Entrega 1A — não perder trabalho

- **FR-14618**: Ao recalcular, as datas mudadas à mão MUST ficar como estão e marcadas. A tela MUST oferecer, em ação separada, recalcular também essas.
- **FR-14619**: *Postergado.* O que foi digitado e não enviado MUST poder ser retomado no mesmo navegador por até 24 horas, com escolha da pessoa, pelo mecanismo da composição.
- **FR-14620**: *Postergado.* Quando a importação registrou "reprogramar" e nenhuma reprogramação veio depois, o Cronograma MUST dizer isso e oferecer a ação.
- **FR-14621**: Cancelar MUST voltar ao Cronograma sem gravar.
- **FR-14622**: Reprogramado o Cronograma, o preenchimento antigo dele guardado no navegador MUST NOT ser oferecido de volta: traria as datas antigas.

### Entrega 1A — a gravação

- **FR-14623**: A gravação MUST levar a data final de cada Evento, e o que se grava MUST ser o que a prévia mostrava.
- **FR-14624**: A gravação MUST ser recusada quando a revisão do Edital não é a da prévia. A tela MUST voltar com o rascunho atual e manter os ajustes dos Eventos que ainda existem.
- **FR-14625**: A gravação e o registro MUST acontecer juntos ou não acontecer. Perfis, Etapas, seções, documentos, anexos e os demais dados do Edital MUST ficar idênticos.
- **FR-14626**: O registro MUST trazer quem, quando, a data de partida antiga, a corrigida se houve, a nova, e de cada Evento a data de antes, a de depois e se foi mudada à mão.
- **FR-14627**: Depois de gravadas, as datas MUST ser Eventos comuns, editáveis como sempre. Nada MUST ficar preso à data de partida.

### Entrega 1B — a conferência do texto

- **FR-14630**: A Revisão de um Edital em elaboração que foi reprogramado MUST listar os trechos que podem falar da edição passada. A lista MUST NOT aparecer nos demais.
- **FR-14631**: A busca MUST alcançar o título e a descrição do Edital, as seções, e os textos de Perfis, Eventos, Etapas, critérios, documentos exigidos, da declaração do Requerimento e dos rótulos de anexo. A tela MUST dizer que o conteúdo dos arquivos anexos não é lido.
- **FR-14632**: Um trecho MUST ser listado quando traz a data de um Evento de antes da reprogramação que não é mais a de nenhum, ou um ano que estava no Cronograma de antes e não está no de agora.
- **FR-14633**: O ano que faz parte da citação de uma norma (lei, decreto, portaria, resolução, instrução normativa) MUST NOT ser listado. O número de um Edital com o ano antigo MUST ser.
- **FR-14634**: Cada trecho MUST vir com o texto em volta, o lugar onde está e o link para a etapa que o corrige.
- **FR-14635**: O aviso MUST NOT impedir a submissão, a homologação nem a publicação, e MUST NOT entrar na conferência que as decide.
- **FR-14636**: Quem elabora MUST poder marcar um trecho como conferido. A marca MUST guardar quem e quando, valer para aquele texto naquele lugar, e deixar de valer se ele mudar. O trecho conferido MUST continuar visível, à parte.
- **FR-14637**: O GPS MUST NOT alterar texto, nem propor texto pronto.

### A tela

- **UX-4150**: A tela MUST funcionar sem JavaScript e caber a 375 px sem rolagem horizontal.
- **UX-4151**: O resumo acima da tabela MUST dizer quantos dias o Cronograma anda, se são semanas exatas e quantos Eventos pedem conferência.
- **UX-4152**: O dia da semana MUST estar escrito ao lado de cada data nova.
- **UX-4153**: O estado e as marcas MUST estar em texto, e não só em cor.
- **UX-4154**: A frase do Cronograma "o sistema não as altera nem as sugere" continua verdadeira e MUST ficar, seguida do link para a tela.

### Key Entities

- **Evento do Cronograma**: só o início e o término mudam. Nenhum campo novo.
- **Registro da reprogramação**: uma linha da trilha do Edital ([contrato](contracts/registro.md)). A 1B lê dele as datas de antes.
- **Marca de conferido** (1B): outra linha da trilha, por trecho.

Nenhuma tabela, coluna ou degrau de esquema novo.

## Success Criteria *(mandatory)*

- **SC-7950**: Reprogramar a extração do 154/2025 para 01/03/2027 leva as 27 pendências de data do Cronograma a zero, com uma data informada, e nenhum outro dado do rascunho muda.
- **SC-7951**: Nas oito extrações de 16/12, depois de reprogramar, a duração de cada período, a distância entre os Eventos, as horas e os vínculos são os de antes.
- **SC-7952**: Entre as extrações, só a do 28/2026 pede confirmação da data de partida, e nela só as duas linhas com o ano errado são acusadas.
- **SC-7953**: Nenhum ajuste manual se perde ao recalcular ou quando a gravação é recusada por revisão.
- **SC-7954**: Um Edital fora da elaboração não tem data alterada por esta tela, por nenhum papel.
- **SC-7955**: A 1B lista os trechos que a medição da auditoria encontrou nos seis Editais que os têm e nenhuma citação de norma nos oito.
- **SC-7956**: Uma pessoa da equipe reprograma um Edital real sem ajuda e diz, ao fim, o que o GPS não moveu.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Quem elabora já revia as datas; passa a fazê-lo numa tela.
2. **Gera pendência para Minhas atividades?** Não. O rascunho já aparece lá, e o aviso da 1B não impede nada.
3. **Altera um fluxo existente?** Sim. A conferência da importação ganha uma pergunta, o Cronograma ganha um botão, e a Revisão ganha uma lista nos Editais reprogramados.
4. **Muda tutorial ou ajuda contextual?** Sim. O aviso e a ajuda recolhida do Cronograma. Conferir se algum tutorial do Guia cita os textos trocados.
5. **Pede procedimento novo?** Não. Sem migration, chave, dependência nem rotina agendada.

## Assumptions

- O limite de 180 dias vem dos cronogramas reais: em 15 Editais, o Evento mais distante do vizinho fica a menos de 60 dias. Os três anos errados ficam a mais de 350.
- O 173/2025 nem chega aqui: o término antes do início já é recusado na importação.

## O que muda em outras specs

| Onde | O quê |
|---|---|
| `028`, FR-351 | Continua valendo: a conferência não move nem sugere. A reprogramação é ato da pessoa, em tela própria. O texto do aviso muda |
| `183` | A conferência ganha a pergunta das datas, que não é decisão normativa e não entra na assinatura das decisões |
| `201`, fora de escopo | O deslocamento do reaproveitamento e dos modelos da instituição passa a existir, aqui |

## O que fica de fora

- **Mover só os Eventos seguintes, por data ou duração.** É a Frente 2, ainda sem decisão. Nada aqui a antecipa.
- Calendário de feriados, dias úteis e ajuste automático para dia útil.
- Escolher outro Evento como partida.
- Trocar texto, ler o conteúdo dos anexos e avisar sobre o texto em Edital nunca reprogramado.
- Edital submetido ou publicado: data publicada muda por Retificação.
