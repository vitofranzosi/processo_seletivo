# Homologação — 184, incrementos A e B

Roteiro para conferir a entrega pela interface, num banco de demonstração descartável, e as
perguntas que destravam as duas decisões institucionais pendentes. Nada aqui toca dado real, publica
ato ou envia comunicação.

## 1. Preparação

1. Banco próprio (`DB_NAME=ps184_demo`), `make preparar` com a variável passada ao `make`, e o
   `runserver` com `INTERFACE_SELETOR_IDENTIDADE=true`.
2. Um Edital publicado de cadastro de reserva com quadro **ampla + PcD + PPI**, zero vagas em todas
   as linhas, inscrições (algumas PPI, uma PcD), ordem e corte emitidos em cada recorte, todos
   habilitados e uma apuração de zero vagas por recorte. O cenário dos testes é
   `tests/fixtures/bolsista.py::montar_bolsista`; num shell, com os helpers dos testes, como o
   `levar_a_publicacao`.
3. Entrar como gestor da comissão do Processo.

## 2. Percurso

| Passo | Onde | O que conferir |
|---|---|---|
| 1 | Ocupação do marco | O bloco "Sequência de convocação" diz que falta a sequência; nenhum formulário de acréscimo por recorte aparece no Perfil com modalidades. |
| 2 | *Transcrever a sequência do Edital* | Escrever `AC`, `PCD`, `AC`, `PPI`, `AC`; regra *recomeça*; item *"10.5"*. A conferência lista as cinco posições por extenso. Um código que o quadro não tem (`PPIQ (Indígenas)`) volta com a linha e sem botão. |
| 3 | Registrar | A ocupação mostra as posições, a próxima destacada. |
| 4 | *Acrescentar vagas ao Perfil*, 1 vaga | A conferência diz *"1ª posição → Ampla concorrência: <nome>"*. Confirmar. A ampla passa a 1 efetiva. |
| 5 | Acrescentar 4 vagas | Posições 2 a 5: PcD, ampla, PPI, ampla. Efetivas: ampla 3, PcD 1, PPI 1 — o mesmo que 5 de uma vez. |
| 6 | Convocação de cada lista | O titular de cada lista é convocável pelo gesto de sempre. |
| 7 | Desfecho de desistência na PPI | A vaga volta a faltar **na PPI**; a sequência continua com 5 consumidas. |
| 8 | Desfazer 1 vaga do primeiro acréscimo (de 1) | Volta a posição 1; a ampla perde uma vaga; as convocações do segundo acréscimo ficam. Acrescentar 1 de novo consome a posição 1. |
| 9 | Cotista na ampla | Com uma cotista PPI convocada na PPI, acrescentar vagas até a posição dela na ampla: a conferência diz *"Este ato não pode ser confirmado"*, o nome, *"chamada pendente"*, e não tem botão. |
| 10 | PcD sem candidato | Sequência com duas posições PcD e uma pessoa PcD: a 2ª vaga diz que a ordem não alcança ninguém e cita a decisão pendente. |
| 11 | Chamada externa | Numa sequência com *"já convocou fora do sistema"*: o acréscimo novo é recusado; acrescentar com a data em que a vaga surgiu; *Registrar uma chamada feita fora do sistema* com data, documento e fundamento — a conferência repete os três, com a data em dd/mm/aaaa, e diz que nada será enviado; nada é enviado; dar a história por registrada. |
| 12 | Perfil só com a linha geral | O acréscimo da `097` aparece e funciona como antes. |
| 13 | Revisão de um rascunho de reserva com PPI | A advertência diz que as vagas futuras dependem da sequência transcrita, e não diz "fora do sistema". |

### Incremento B — a sequência publicada

| Passo | Onde | O que conferir |
|---|---|---|
| 14 | Etapa Perfis de um Edital em elaboração, Perfil com cadastro de reserva e linhas PcD e PPI | O cartão tem a caixa "Sequência de convocação…" e a regra de fim. Escrever `AMPLA`, `PCD`, `AMPLA`, `PPI`, *recomeça*; gravar; reabrir a etapa: a caixa volta com os códigos. |
| 15 | Revisão | A sequência aparece por extenso. Um código que o quadro não tem (`PPIQ`) recusa a publicação nomeando a posição; sem regra de fim, idem. |
| 16 | Publicar e abrir o documento | A frase "As vagas que surgirem depois da publicação deste Edital serão destinadas … nesta sequência: 1ª, ampla concorrência; 2ª, …; depois da 4ª, a sequência recomeça da 1ª." |
| 17 | Ocupação do Edital publicado | O bloco diz que a sequência é a publicada; não há "Transcrever" nem "Substituir"; o acréscimo a consome como a transcrita. |

## 3. O que ainda não se homologa

- **A Retificação da sequência publicada** (FR-8631): ficou fora desta entrega e chegou com a `225`,
  em 26/12/2026. Na tela "Retificar", o cartão do Perfil que a publicou traz os códigos; esvaziar os
  dois campos a retira.
- **A regra de prevalência e o reenquadramento** (FR-8615, FR-8633): dependem da D-007.
- **O avanço à posição seguinte por falta de candidato**: depende da D-009, item 3.

## 4. Perguntas para decidir a D-007

O caso: uma cotista foi chamada (ou já ocupa) pela reserva, e uma vaga nova da ampla a coloca entre
os titulares da ampla. Hoje o sistema recusa o acréscimo e mostra quem e onde.

**Pergunta 1.** Com a **chamada ainda pendente** na PPI, o que prevalece?

| Alternativa | O que acontece | Exemplo de consequência |
|---|---|---|
| A. Mantém a vinculação da primeira chamada | Ela segue na PPI; a vaga da ampla vai ao seguinte da ampla. | Ana (1ª PPI, 3ª da ampla) foi chamada na PPI. Surge a 3ª vaga da ampla: vai a Bruno, 4º da ampla. A PPI continua com Ana. |
| B. Reenquadra na ampla, por ato | A comissão encerra a chamada da PPI com desfecho de reenquadramento e chama Ana pela ampla; a vaga da PPI vai à próxima autodeclarada. | Ana passa à ampla; Carla, 2ª PPI, é chamada para a PPI — uma chamada a mais. |
| C. Escolha da pessoa | Pergunta-se a Ana por qual lista quer seguir. | Exige ato de manifestação, com prazo, e o sistema espera a resposta. |

**Pergunta 2.** Com a **ocupação já confirmada** na PPI (aceite, vínculo assinado), a resposta é a
mesma? Se a resposta da pergunta 1 for B, reenquadrar quem já assinou mexe num vínculo existente.

**Pergunta 3.** A regra vale para todos os Editais da família, ou cada Edital a declara? Se cada um
declara, ela entra pela mesma via da sequência: transcrita com o item, ou publicada (incremento B).

## 5. Perguntas para decidir a D-009

O caso: a posição da vez nomeia uma lista sem candidato. A resposta institucional diz *"segue o
próximo da tabela"*, e é diferente da reversão do 140 (10.5.1: às demais submodalidades, depois à
ampla) e do 89 (7.6: à ampla). Hoje o sistema não avança: a vaga fica na lista, faltando.

**Pergunta 1.** A sequência *AC, PcD, PPIQ, AC, AC*, sem ninguém na PcD. Surge a 2ª vaga, que vai à
PPIQ. A vaga seguinte vai a qual posição?

| Alternativa | 3ª vaga vai a | Consequência |
|---|---|---|
| A. A posição saltada fica consumida | 4ª posição (AC) | A PcD perde a vez definitivamente nesta volta; se aparecer candidato PcD depois, ele espera a próxima PcD da sequência (12ª). |
| B. A posição saltada volta a ser a próxima livre | 2ª posição (PcD) de novo | Se ainda não houver PcD, salta-se de novo, e a PPIQ (3ª) já foi usada — vai à 4ª. A PcD fica "na frente" até ter candidato. |
| C. A vaga não salta; fica faltando na lista | — | É o que o sistema faz hoje. A vaga só sai por reversão declarada, ou quando alguém da lista habilitar. |

**Pergunta 2.** O salto e a reversão convivem? No 140, primeiro a reversão entre submodalidades e
depois a ampla; na resposta institucional, a próxima posição da tabela. Qual das duas vale quando o
Edital escreve as duas?

**Pergunta 3.** Os subgrupos de PPIQ da tabela (Pretos/Pardos, Indígenas, Quilombolas) existem como
linhas no quadro do 98/2026? Se não, a sequência daquele Edital não se transcreve como está, e a
saída é Retificação do quadro ou decisão de ler a tabela pela PPIQ inteira.
