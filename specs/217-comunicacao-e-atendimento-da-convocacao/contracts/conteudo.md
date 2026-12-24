# Contrato: conferência do Edital e documento publicado

## Impeditivos e avisos

| Código | Gravidade | Onde vale | Mensagem |
|---|---|---|---|
| `profile_cuts_without_call_attendance` | impeditivo | publicação | *O Perfil ‹P› convoca e não diz como a pessoa convocada atende. Responda na etapa Perfis de Vaga — uma vez para todos, no controle do Edital.* |
| `call_venue_missing` | impeditivo | publicação | *Este Edital convoca por publicação e não diz onde. Responda na etapa Perfis de Vaga.* |
| `call_venue_address_missing` | impeditivo | publicação e Retificação | *Informe o endereço oficial em que a convocação é publicada.* |
| `call_attendance_unknown` | impeditivo | publicação e Retificação | *A forma de atender «‹x›» não é uma das declaráveis.* |
| `call_via_gps_without_request` | impeditivo | publicação e Retificação | *O Perfil ‹P› diz que a pessoa atende pelo GPS, e nada é pedido na convocação. Peça um documento ou o Requerimento na convocação, ou mude a resposta.* |
| `call_nothing_with_request` | impeditivo | publicação e Retificação | *O Perfil ‹P› diz que não há nada a fazer, e a convocação pede: ‹nomes›. Tire o pedido, ou mude a resposta.* |
| `call_event_missing` | impeditivo | publicação e Retificação | *O Evento em que se atende, no Perfil ‹P›, não está no Cronograma ou foi cancelado.* |
| `call_in_person_without_place` | aviso | publicação e Retificação | *O Perfil ‹P› manda atender pessoalmente e não aponta Evento com local. A comissão terá de informá-lo em cada convocação.* |

Documento *aplicável ao Perfil* é o da regra de aplicabilidade que existe, em qualquer Modalidade dele.

## As frases do documento oficial

Na seção da convocação, depois da forma de comunicar, uma por Perfil quando variar.

| Dado | Frase |
|---|---|
| publicação + GPS | *A convocação das pessoas classificadas será feita por publicação, na página deste processo seletivo.* |
| publicação + outro | *A convocação das pessoas classificadas será feita por publicação em ‹endereço›.* |
| `VIA_GPS` | *A pessoa convocada atende pela área do candidato, dentro do prazo da convocação.* |
| `IN_PERSON` + Evento | *A pessoa convocada atende pessoalmente, no local indicado no Cronograma para «‹Evento›», dentro do prazo da convocação.* |
| `IN_PERSON` sem Evento | *A pessoa convocada atende pessoalmente, no local e no prazo indicados na convocação.* |
| `OTHER_CHANNEL` | *A pessoa convocada atende pelo canal indicado ‹no Cronograma para «‹Evento›» / na convocação›, dentro do prazo dela.* |
| `NOTHING` | *A pessoa convocada não precisa tomar nenhuma providência: valem os documentos apresentados na inscrição.* |
| `STATED_IN_CALL` | *O que a pessoa convocada deve fazer será dito em cada convocação.* |

A frase que apresenta os documentos pedidos na convocação:

| Resposta | Frase |
|---|---|
| nenhuma, `VIA_GPS` ou `STATED_IN_CALL` | a de hoje, sem mudar um byte |
| `IN_PERSON` | *Estes documentos são pedidos só na convocação, e são entregues pessoalmente dentro do prazo dela.* |
| `OTHER_CHANNEL` | *Estes documentos são pedidos só na convocação, e são apresentados pelo canal indicado, dentro do prazo dela.* |

Na entrega pessoal, a frase do aproveitamento diz *"não precisa apresentá-lo de novo"* no lugar de *"enviá-lo"*. Com Perfis de
respostas diferentes, a frase sai uma vez por grupo.
