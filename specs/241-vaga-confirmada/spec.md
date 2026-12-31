# Feature Specification: A vaga confirmada diz o que é e o que vem depois

**Feature Branch**: `claude/candidate-confirmation-message-3bd361`

**Created**: 2026-12-29

**Status**: aprovada pelo usuário em 29/12/2026, com ordem de implementar. A P-1 foi decidida no mesmo dia: a comissão escreve o próximo passo. Falta o SC-7702, que é humano.

**Input**: o retorno de que a última mensagem de quem foi convocado, cumpriu o que se pediu e teve a vaga confirmada pela comissão deixa dúvida sobre o próximo passo e na própria escrita.

> **Faixa de identificadores.** Abre em **FR-14300** e **SC-7700**, depois da `240`, que está em outra branch.

## Por que esta feature existe

Quem teve o aceite registrado lia *"Resultado registrado: Vaga aceita. A comissão registrou o resultado da sua convocação em ‹data›. Este registro não é matrícula, bolsa nem contrato."* e, sobre o que vem depois, *"O Edital explica o que vem depois em «Como será a matrícula?»."*

1. A frase não diz qual foi o resultado, e em seguida diz o que ele não é.
2. O link leva à página do Edital, e não à seção: a pessoa ainda precisa achá-la no documento.
3. O acompanhamento diz *"Nada por enquanto."*, e a etapa de atendimento, *"Sem registro aqui"*.

### O Edital diz qual é o próximo passo?

Lidos em 29/12/2026 os seis modelos do sistema e nove Editais reais.

| Tipo de Edital | O próximo passo está escrito? | Onde |
|---|---|---|
| Curso com sorteio ou títulos (28, 35 e 77/2026) | Sim, espalhado | A lista de matrículas homologadas, na seção da matrícula; login e prazo de acesso, em outra; as datas, no Cronograma |
| Libras (59/2026) | Em parte | A lista e a data de início; nada sobre como se acessa o curso |
| Tutor, mediador e orientador (14/2026, 140/2025, 89/2026) | Em parte | A ficha ou o termo de compromisso, *"no momento da convocação"* |
| Designer (173/2025) | Não | Só o valor da bolsa |
| Chamada pública de curso técnico (69 e 76/2026) | Não | A seção da matrícula fala da entrega que a pessoa já fez |

**Conclusão**: mostrar o Edital ajuda onde ele responde, e não basta onde ele cala. Nesses, quem sabe é a equipe de seleção.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Saber que a vaga é minha (Priority: P1)

Ana abre a convocação depois do aceite e lê que a comissão confirmou a sua vaga, e que não precisa enviar mais nada por ali.

**Independent Test**: registrar o aceite e abrir a convocação, o acompanhamento e "Minhas inscrições".

1. **Given** um aceite, **When** ela abre a convocação, **Then** o painel diz *"Parabéns, Ana! Sua vaga está confirmada."*, **and** a página não diz *"Vaga aceita"* nem *"Sem registro aqui"*.
2. **Given** um indeferimento, **When** a pessoa abre a convocação, **Then** a página é a de antes.

### User Story 2 — Saber o que vem depois (Priority: P1)

Ana lê, na mesma página, as próximas datas do Edital, o que ele diz sobre a matrícula e o acesso ao curso, e a quem perguntar se ele não disser.

**Independent Test**: o mesmo aceite num Edital com a seção da matrícula, num só com a da convocação e num sem nenhuma.

1. **Given** as seções do acesso ao curso e da matrícula publicadas, **Then** o acesso ao curso vem primeiro e aberto, **and** a matrícula, recolhida.
2. **Given** só a da convocação, **Then** aparece o dela.
3. **Given** nenhuma, **Then** a página leva ao Edital publicado e à equipe de seleção.
4. **Given** Eventos por vir no Cronograma, **Then** eles aparecem com a data; sem nenhum, o bloco não existe.

### User Story 3 — A comissão escreve o que o Edital não diz (Priority: P1)

Num Edital de designer, que só publica o valor da bolsa, a presidente escreve *"Até 10/01 você recebe por e-mail o termo de compromisso para assinar."*. Quem teve a vaga confirmada, antes ou depois disso, lê o texto na página da convocação.

**Independent Test**: registrar o aceite, escrever o texto e abrir a convocação; atualizar, retirar, e abrir de novo.

1. **Given** um aceite já registrado, **When** a comissão escreve o texto, **Then** ele aparece na página, com a data, antes das datas e do trecho do Edital.
2. **Given** um texto publicado, **When** ele é atualizado, **Then** a página mostra só o novo, **and** o anterior continua gravado.
3. **Given** um texto publicado, **When** ele é apagado, **Then** a página volta a ser a de quem não tem texto.
4. **Given** um Edital com vários Perfis, **When** a comissão marca a opção, **Then** o mesmo texto vale em todos.
5. **Given** quem não gere a comissão, **When** tenta escrever, **Then** é recusado.

### Edge Cases

- **Duas pessoas escrevendo ao mesmo tempo**: a segunda é avisada de que o texto mudou, e nada se grava por cima do que ela não viu.
- **Processo encerrado**: o texto não muda mais, e continua na página. **Edital cancelado**: o texto não aparece.
- **Perfil que uma Retificação retirou**: nenhum texto novo; o de antes continua para quem já o lia.

- **Edital encerrado ou cancelado**: nenhuma data é anunciada, como no Cronograma.
- **Vaga confirmada e depois perdida** (desistência, cancelamento): o resultado que sucede o aceite é o que a página mostra.
- **Sem canal de atendimento**: a frase do contato não aparece.

## Requirements *(mandatory)*

- **FR-14300**: Com aceite ou regularização vigente, o título da página da convocação MUST ser *"Sua vaga está confirmada"*. O rótulo do aceite MUST ser *"Vaga confirmada"* na convocação, no acompanhamento e em "Minhas inscrições". Revê a FR-1172 da `063`, a FR-3750 da `118` e a FR-6405 da `156`. O da regularização não muda.
- **FR-14301**: A página MUST abrir com o painel verde da `231`, com o título *"Parabéns, ‹primeiro nome›! Sua vaga está confirmada."* e a frase *"A comissão confirmou a sua vaga em ‹data›."* ou, na regularização, *"A comissão registrou a sua regularização e confirmou a sua vaga em ‹data›."*. O motivo da chamada desce para os dados da convocação. Revê a FR-13311 da `231`, em que o painel sumia com qualquer resultado, e a FR-6406 da `156`.
- **FR-14302**: A página MUST mostrar, sem edição, o texto publicado das seções do acesso ao curso, da homologação e da matrícula, nesta ordem e cada uma por si, com a primeira aberta e as outras recolhidas; sem nenhuma, o da convocação. Revê a FR-6411 da `156`, que só apontava a seção.
- **FR-14303**: A ressalva *"A confirmação da vaga não substitui a matrícula, a concessão da bolsa nem a contratação."* MUST ficar no fim da página, com os dados do ato, fora do bloco dos próximos passos e do fundamento, que é o texto gravado. Nenhuma frase MUST dizer *"matriculado"*, *"contratado"* ou *"matrícula confirmada"*, nem que a participação da pessoa terminou.
- **FR-14304**: O bloco *"Próximos passos"* MUST dizer *"Você não precisa enviar mais nada por aqui."* e, em destaque, de onde vem a orientação: *"Siga a orientação da comissão."*, com texto dela; *"Leia as orientações do Edital e anote os prazos."*, com a seção do acesso ao curso; *"Leia as orientações do Edital."*, com outra; *"Veja no Edital se há outras providências."*, sem nenhuma. Com canal, diz a quem perguntar e o protocolo a informar. MUST NOT dizer que nenhuma ação é necessária: a falta de texto não prova a falta de obrigação.
- **FR-14305**: A página MUST listar os Eventos do Cronograma que ainda não aconteceram, com a data publicada, e nenhum quando o Edital está encerrado ou cancelado.
- **FR-14306**: O acompanhamento MUST trocar *"Nada por enquanto."* pela primeira frase da FR-14304 e pelo link *"Ver os próximos passos"*, que leva à convocação. O Requerimento enviado continua a um clique.
- **FR-14307**: No passo do atendimento, com a vaga confirmada, *"Sem registro aqui"* e *"Envio encerrado"* MUST dar lugar a *"Nada pendente"*.
- **FR-14308**: O sistema MUST NOT dizer o próximo passo por conta própria: nem que alguém entrará em contato, nem data ou setor que o Edital não publique. É a 4ª decisão da `156`, que fica: o texto da FR-14309 é da comissão, e a página o diz.
- **FR-14309**: Quem gere a comissão MUST poder escrever, por Edital e Perfil, o que acontece depois da vaga confirmada, em até 2.000 caracteres, e atualizá-lo ou retirá-lo enquanto o Processo recebe atos e o Edital não está cancelado. O texto é opcional: a falta dele MUST NOT impedir ato nenhum.
- **FR-14310**: Cada gravação MUST ser um registro novo, que não se altera nem se exclui, com autor, instante e trilha. Vale o último. Texto vazio retira o anterior. Gravar o mesmo texto, ou sobre um que mudou desde que a tela abriu, MUST ser recusado. A recusa por mudança mostra o texto que está publicado. Quando o ato vale para todos os Perfis, a conferência é dos textos de todos.
- **FR-14311**: O ato MUST poder valer de uma vez para todos os Perfis do Edital, dizendo antes em quantos deles substitui texto.
- **FR-14312**: Com texto vigente, a página da vaga confirmada MUST mostrá-lo inteiro, como orientação da comissão e com a data, antes das datas e do trecho do Edital, que passa a vir recolhido. Vale para todas as vagas confirmadas, inclusive as anteriores ao texto.
- **FR-14313**: O texto MUST aparecer só a quem tem a vaga confirmada, e MUST NOT gerar e-mail. A tela da comissão MUST dizer as duas coisas.
- **FR-14314**: A tela MUST mostrar o que o Edital publicado já diz, no trecho da FR-14302, e avisar que o texto não muda o Edital e não leva dado de candidato.
- **FR-14315**: A tela da convocação MUST dizer se há texto, desde quando, e levar a ele. Onde nenhum ato cabe mais, ela não oferece escrever, e o texto publicado só se lê.

## Success Criteria *(mandatory)*

- **SC-7700**: Nos seis modelos do sistema, a página da vaga confirmada mostra um trecho do Edital, sem mandar a pessoa abrir o documento.
- **SC-7701**: Os outros cinco desfechos têm as frases, os títulos e os passos de antes.
- **SC-7703**: Escrito o texto, toda pessoa com a vaga confirmada naquele Perfil o lê na próxima vez que abre a convocação, sem outro ato da comissão.
- **SC-7702**: De cinco pessoas que não conhecem o sistema, ao menos quatro dizem, só por esta página, que a vaga é delas e o que fazer agora. É a medida do SC-2121 da `156`, nunca feita.

## Decisão do usuário

**P-1 — Quem escreve o próximo passo onde o Edital cala?** *(respondida em 29/12/2026: "Criar o campo")* A comissão, num texto por Edital e Perfil. É a User Story 3.

**P-2 — O tom da página** *(29/12/2026, pelo usuário, sobre imagens da proposta: "Implementar")* A redação anterior dizia, sob "O que vem depois", que a confirmação *"ainda não é a matrícula, a bolsa nem o contrato"*. Punha dúvida na vaga, falava ao aluno de bolsa e contrato, e não dizia o que fazer. Trocá-la conforme o tipo de Edital não serve: o sistema não o conhece, e nenhum dos seis modelos exige o Requerimento de Matrícula. A frase passa a depender só da origem da orientação.

## Fora do escopo

- Avisar por e-mail quem já teve a vaga confirmada de que há texto novo.
- Um texto por pessoa, ou por lista.
- O e-mail do resultado, que continua sem dizer qual foi (1ª decisão da `156`).
- Os modelos do GPS: acrescentar o que falta neles é revisão de domínio.
