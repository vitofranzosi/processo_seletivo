# Critérios de aceite e cenários de ponta a ponta: Atendimento da convocação

A referência visual é a [comparação dos protótipos](../../doc/auditoria-atendimento-da-convocacao-2026-12-23/prototipos/index.html).

## Matriz da página

Cada célula é um caso de teste de tela. As quatro perguntas valem para todas.

| Pedido na convocação | Aberta | Parte feita | Vencida | Resultado |
|---|---|---|---|---|
| Nada, sem orientação | M-01: trecho do Edital, *Ver o Edital publicado* | não existe: o GPS não sabe | M-02: *E agora?*, sem falar de envio | M-03: próximo passo |
| Nada, com orientação | M-04: orientação | não existe | M-05 | M-06 |
| Só Requerimento | M-07: *Preencher o Requerimento* | M-08: *Nada a fazer agora* | M-09 | M-10 |
| Documentos | M-11: tarefas contadas | M-12: *Nada a fazer agora*, com o que está com a comissão, conferido ou só opcional | M-13 | M-14 |
| *Nada a fazer* *(emenda)* | M-24: *Você não precisa fazer nada*, sem ação nem consequência | não existe | M-25: o mesmo título, sem dizer que o prazo terminou | M-26 |
| Documentos só condicionais *(emenda)* | M-27: *se for o seu caso* | M-28 | M-29 | M-30 |
| Documentos e orientação | M-15: tarefa e orientação | M-16: só a orientação; *Sua parte* em curso | M-17 | M-18 |

E mais: M-19, prazo não iniciado, sem e com orientação; M-20, sem vencimento; M-21, convocação corrigida; M-22, Processo encerrado; M-23,
renúncia à espera.

*(Emenda de 23/12/2026)* Em toda célula, o título do bloco é a ação da pessoa, e o segundo passo tem o mesmo nome (SC-5610).

## Critérios funcionais

| # | Critério | Requisitos |
|---|---|---|
| CA-F1 | A mesma situação é dita na página, no acompanhamento e na lista | FR-11812 |
| CA-F2 | Nenhuma tabela, coluna ou ato guarda que a pessoa atendeu | FR-11806 |
| CA-F3 | Convocar sem tocar na orientação grava o mesmo que hoje, mais os avisos | FR-11871 |
| CA-F4 | O local e o início do Evento aparecem sem digitação | FR-11872 |
| CA-F5 | Início depois do prazo é recusado no campo, com o digitado preservado | FR-11875 |
| CA-F6 | A orientação de uma convocação gravada não muda por nenhum caminho, nem no banco | FR-11874 |
| CA-F7 | Quem tem orientação e nada enviou fica fora do lote do não atendimento | FR-11879 |
| CA-F9 | *Nada a fazer* é recusado com pedido pelo GPS e na regularização; com ele, o não atendimento é recusado | FR-11881, FR-11882 |
| CA-F10 | O ato não dispensa o envio que o Edital pede | FR-11883 |
| CA-F8 | Prazo, vencimento, ocupação e desfecho não mudam por nada desta feature | FR-11890 |

## Critérios de comunicação

| # | Critério | Requisitos |
|---|---|---|
| CA-C1 | N convocados por publicação, N avisos, um por pessoa | FR-11830, FR-11834 |
| CA-C2 | Mensagem individual: uma mensagem, zero aviso, com ou sem relação publicada | FR-11835 |
| CA-C3 | Publicação recusada: zero aviso | FR-11832 |
| CA-C4 | Montagem do texto quebrada: publicação válida e falha visível | FR-11833 |
| CA-C5 | A conferência diz o número certo, inclusive de quem não tem endereço | FR-11831 |
| CA-C6 | O texto do sistema, em nenhuma mensagem, traz modalidade, lista, posição, nome, CPF, protocolo ou nome de documento | FR-11838 |
| CA-C7 | O aviso diz que não é a convocação e não diz de onde o prazo se conta | FR-11839 |
| CA-C8 | O que mudou entre a publicação e o envio impede o envio, com a razão | FR-11836 |
| CA-C9 | O texto puro contém tudo o que o HTML diz | FR-11837 |
| CA-C10 | Aviso que não saiu aparece no cartão, na tela e em "Minhas atividades", e pode ser reenviado; a ausência legítima não conta | FR-11842 a FR-11844, FR-11848 |
| CA-C11 | Quem só tem a permissão geral de avisos não interrompe nem reenvia este aviso | FR-11843 |

## Critérios de tela

| # | Critério | Requisitos |
|---|---|---|
| CA-U1 | Uma ação principal por página, ou nenhuma quando não há o que fazer | FR-11801, UX-3402 |
| CA-U2 | A 375 × 812, a ação principal ou a orientação está na primeira tela | UX-3401 |
| CA-U3 | Sem rolagem horizontal a 320, 375, 768 e 1280 px, nem com zoom de 200% | UX-3404 |
| CA-U4 | Tudo funciona sem script e só com teclado; o foco é visível | UX-3404 |
| CA-U5 | Os passos dizem o estado em palavra, e o atual é anunciado como atual | FR-11805, UX-3404 |
| CA-U6 | Prazo encerrado e atendimento externo nunca aparecem com a marca de feito | UX-3403 |
| CA-U7 | Desistir está no fim, recolhido, com contorno vermelho, e nunca é a única ação da página | FR-11811 |
| CA-U8 | A conferência não ganha campo obrigatório nem confirmação | SC-5604 |
| CA-U9 | Nenhuma violação da política de conteúdo no console | FR-11880 |

## Cenários de ponta a ponta

Num navegador, contra PostgreSQL, com o correio de teste e o despacho rodado pelo cenário.

- **E2E-1 — Externo, sem orientação.** A comissão convoca dois titulares por publicação no GPS. Lê que duas pessoas
  serão avisadas e confirma. O despacho roda. A candidata abre o link do e-mail, entra com o código, lê o que fazer e
  abre o Edital. Vence o prazo; a página muda. A comissão registra o aceite; a página diz o próximo passo.
- **E2E-2 — Externo, com orientação do Cronograma.** O prazo vem de um Evento com local. A comissão só acrescenta o que
  levar. Página, relação, PDF e e-mail dizem o mesmo. Vencido o prazo, a pessoa não está no lote do não atendimento.
- **E2E-3 — Só o Requerimento.** Do e-mail ao envio, sem digitar endereço nem usar o Voltar. A página diz *"Nada a
  fazer agora"*.
- **E2E-4 — Documentos e algo presencial.** A pessoa envia os documentos; a página mantém a orientação presencial e não
  diz que a parte dela terminou.
- **E2E-5 — Mensagem individual.** Uma mensagem por pessoa, a relação informativa publicada e nenhum aviso.
- **E2E-6 — Publicação externa.** Convocar sem publicar não avisa ninguém; registrar a publicação avisa todos.
- **E2E-7 — Falha e reenvio.** Um endereço recusado e um ausente. A comissão os acha por "Minhas atividades", reenvia um
  e trata o outro por fora. Prazo e publicação intactos.
- **E2E-8 — Correção do local.** Aviso antigo ainda na fila: não sai. Sai o da correção, e a relação nova corrige a
  anterior.
- **E2E-9 — Renúncia antes do envio.** A pessoa renuncia entre a publicação e o despacho: nenhum aviso sai.
- **E2E-10 — O modelo com entrega presencial.** O roteiro de
  [23/12/2026](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23/reproduzir_modelo_presencial.py), com a
  orientação: ninguém que entregou em papel é alcançado pelo lote.

## Com pessoas

Cinco pessoas que não conhecem o GPS leem as páginas M-01 e M-07 e respondem: até quando, o que você faria agora, e o
que acontece depois (SC-5607). É do usuário.
