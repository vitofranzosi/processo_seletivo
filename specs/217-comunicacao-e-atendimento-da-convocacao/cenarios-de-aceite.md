# Critérios de aceite e cenários de ponta a ponta

## A matriz do próximo passo

Cada linha é um caso de tela. **Em todas, o título do bloco é a ação da pessoa**, e o teste a lê sem abrir o trecho nem o
Edital (SC-5800). O mesmo texto se confere no acompanhamento, no e-mail e na relação (SC-5808).

| # | Declaração e situação | Título | Não pode aparecer |
|---|---|---|---|
| P-01 | `VIA_GPS`, documentos a enviar | *Enviar ‹n› documentos* | *pessoalmente* |
| P-02 | `VIA_GPS`, só Requerimento | *Preencher e enviar o Requerimento de Matrícula* | |
| P-03 | `VIA_GPS`, só condicionais | *Enviar ‹n› documento, se for o seu caso* | pendência sem ressalva |
| P-04 | `IN_PERSON`, prazo do Evento | *Entregar os documentos pessoalmente*, com local, período e o aviso do horário, quando ele falta | campo de arquivo, *enviar*, *Falta enviar* |
| P-05 | `IN_PERSON`, suplente com outro prazo | o mesmo, sem o período do Evento | data já passada |
| P-06 | `IN_PERSON`, sem local em lugar nenhum | o mesmo, com o contato no lugar do local | local vazio |
| P-07 | `IN_PERSON` e Requerimento | os dois, o Requerimento primeiro | |
| P-08 | `IN_PERSON`, recebido sem pendência | *Aguardar a análise da comissão* | *vaga*, *matrícula efetivada* |
| P-09 | `IN_PERSON`, recebido com pendência | *Levar o que falta* | |
| P-10 | `IN_PERSON`, prazo vencido sem registro | *Aguardar o resultado* | que a pessoa não atendeu |
| P-11 | `OTHER_CHANNEL`, com texto da comissão | o texto dela | campo de arquivo |
| P-12 | `OTHER_CHANNEL`, sem texto | *Atender por outro canal*, com o contato | |
| P-13 | **`NOTHING`** | ***Você não precisa fazer nada*** | botão principal, consequência, prazo em destaque |
| P-14 | `NOTHING`, prazo vencido | *Você não precisa fazer nada* | *o prazo terminou* |
| P-15 | `NOTHING`, regularização | o que a comissão escreveu | *nada a fazer* |
| P-16 | `STATED_IN_CALL`, com documento do GPS | os dois | |
| P-17 | sem declaração | o da `214` | mudança em relação a antes |
| P-18 | resultado registrado, em qualquer forma | o da `214` | convite a levar ou enviar |

## Critérios funcionais

| # | Critério | Requisitos |
|---|---|---|
| CA-1 | Os oito achados da conferência saem no caso certo, e só nele | FR-12010 a FR-12016 |
| CA-2 | Edital anterior: documento byte a byte igual e tela igual | FR-12022, FR-12024 |
| CA-3 | Envio por requisição direta, na entrega pessoal, é recusado e nada é gravado | FR-12051 |
| CA-4 | Aceite sem arquivo e sem registro passa; com pendência registrada, não | FR-12053 |
| CA-5 | Lote e não atendimento individual em cada forma, conforme a D-008 | FR-12054, FR-12055, FR-12066 |
| CA-6 | O banco recusa *conforme* sem arquivo e sem marca, e marca com arquivo | FR-12062 |
| CA-7 | Nada cobra o recebimento: providências, cores e contagens iguais com e sem ele | FR-12061 |
| CA-8 | O recebimento não muda prazo, ocupação nem desfecho | FR-12064, FR-12073 |
| CA-9 | A Retificação não alcança a chamada feita, e a tela avisa | FR-12023, FR-12037, FR-12038 |
| CA-10 | Convocar em Edital que declara não pergunta lugar nem forma | FR-12030, FR-12039 |
| CA-11 | Todo leitor da lista diz a forma certa no mesmo Edital presencial | FR-12057 |
| CA-13 | O motivo do que faltou só aparece para a pessoa e para quem confere | FR-12067 |
| CA-14 | Aproveitado da inscrição se confere e se espera como hoje, em qualquer forma | FR-12058 |
| CA-12 | Nenhuma tela trata atendida ou recebida como ocupada | FR-12073 |

## Ponta a ponta

| # | Percurso |
|---|---|
| E2E-1 | Derivar a chamada pública, publicar, convocar pela página do GPS, ler a página e o e-mail como candidata, registrar recebimento, aceitar |
| E2E-2 | O mesmo, sem registrar recebimento; vencer o prazo; o lote não a traz; aceitar |
| E2E-3 | Títulos com *nada a fazer*: publicar, convocar, ler, tentar não atendimento, aceitar |
| E2E-4 | Suplente chamado depois do período do Evento |
| E2E-5 | Edital publicado antes: convocar, ver que nada mudou, retificar para entrega pessoal, convocar outra pessoa |
| E2E-6 | Regularização em Edital *nada a fazer* |
| E2E-7 | Montar as três contradições e tentar publicar |

## A compreensão, com pessoas

Roteiro do [quickstart](quickstart.md#o-teste-com-pessoas). Cinco pessoas que não conhecem o GPS, três telas cada (P-04, P-01 ou
P-02, e P-13). Passa com cinco de cinco (SC-5801). **É do usuário**: a leitura por agente de IA acha defeito e não substitui.
