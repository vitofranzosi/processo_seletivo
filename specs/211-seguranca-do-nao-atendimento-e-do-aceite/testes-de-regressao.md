# Testes de regressão, caso a caso

A coluna **Hoje** é a de antes da `211`. Foi medida por execução em 23/12/2026 onde há "✔", e lida no código onde há "·". Cada
caso vira um teste, escrito antes do código. 

Salvo indicação, a convocação foi comunicada, pede quatro documentos obrigatórios e está vencida.

## 1. Quem entra no lote (História 1)

`tests/integration/convocacao/test_lote_pela_resposta.py`

| # | Caso | Hoje | Esperado | Requisito |
|---|---|---|---|---|
| RT-01 | Entrega completa, sem conferência | entra ✔ | fora: enviou | FR-11501, FR-11510 |
| RT-02 | Entrega completa, tudo conforme | entra ✔ | fora: enviou | FR-11510 |
| RT-03 | Entrega parcial: um de quatro | entra ✔ | fora: enviou | FR-11501 |
| RT-04 | Um documento pendente, não corrigido | entra ✔ | fora: enviou | FR-11501 |
| RT-05 | Pendente, já corrigido pela pessoa | entra ✔ | fora: enviou | FR-11501 |
| RT-06 | Nada enviado | entra ✔ | **entra** | FR-11503, FR-11510 |
| RT-07 | Só um facultativo enviado | entra · | fora: enviou | FR-11501 |
| RT-08 | Sem documentos; requerimento **enviado** | entra ✔ | fora: enviou | FR-11501 |
| RT-09 | Sem documentos; requerimento **em rascunho** | entra ✔ | **entra**, e a linha diz "começado e não enviado" | FR-11502, FR-11512 |
| RT-10 | Sem documentos; requerimento **ausente** | entra ✔ | **entra** | FR-11503 |
| RT-11 | Documentos pedidos e nenhum enviado; requerimento enviado | entra · | fora: enviou | FR-11501 |
| RT-12 | Nada pedido pelo sistema | entra ✔ | fora: nada exigido | FR-11508 |
| RT-13 | Único documento aproveitado da inscrição, não conferido | entra ✔ | fora: à espera da comissão | FR-11507 |
| RT-14 | Um aproveitado e conforme, outro obrigatório nunca enviado | entra · | **entra** | FR-11502, Q-5 |
| RT-15 | Só um condicional por enviar | entra · | fora: à espera da comissão | FR-11507 |
| RT-16 | Condicional conferido como pendente sobre arquivo aproveitado, nada próprio enviado | entra · | **entra** | FR-11503 |
| RT-17 | Lista de documentos incompleta, nada enviado | entra · | fora: não dá para saber | FR-11504 |
| RT-18 | Requerimento enviado numa chamada anterior da mesma inscrição; documentos desta não enviados | entra · | **entra** | FR-11501 |
| RT-19 | Convocação corrigida; o documento chegou antes da correção | entra · | fora: enviou | FR-11505 |
| RT-20 | Prazo em curso, não iniciado, sem vencimento e renúncia à espera | fora · | fora, com as razões de hoje | FR-11511 |

## 2. O gesto do lote (História 1)

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-21 | Num mesmo Edital, uma pessoa em cada situação de RT-01 a RT-07 e de RT-11 | um desfecho por pessoa alcançada; as outras em aberto e na contagem de ocupantes; uma apuração | FR-11510, SC-5300 |
| RT-22 | O prazo de uma pessoa é corrigido entre a prévia e o clique | `alcance_mudou`; nada gravado | FR-11514 |
| RT-23 | **Concorrência**: documento em gravação, iniciado antes do vencimento, com o lote confirmado em paralelo | o lote espera, relê e recusa por alcance mudado; o documento fica guardado | FR-11514 |
| RT-24 | Ninguém no alcance | seção sem botão; comando recusa com `nenhuma_convocacao_vencida` | FR-11513 |
| RT-25 | Chave repetida | o mesmo desfecho de antes, sem segundo registro | (já existe) |
| RT-66 | O Edital pede documento, e a pessoa pode tê-lo entregue em papel | a tela do lote manda conferir os outros canais, antes do botão | FR-11517 |
| RT-70 | Lote sem complemento, primeiro clique; confirmação sem o resumo ou com outro texto; duplo clique | só confere; volta à conferência; um desfecho por pessoa | FR-11518 |
| RT-71 | Uma das pessoas envia entre a conferência e a confirmação | nada é gravado, e a tela diz que o alcance mudou | FR-11514, FR-11518 |
| RT-26 | Fundamento e trilha | o texto diz que nada foi enviado; a trilha guarda a situação | FR-11515, FR-11516 |

## 3. O aceite e a regularização (História 2)

`tests/integration/convocacao/test_aceite_com_requerimento.py`

| # | Caso | Hoje | Esperado | Requisito |
|---|---|---|---|---|
| RT-27 | Documentos conformes, requerimento ausente | aceito · | `requerimento_nao_enviado`; nenhum desfecho, efeito nem apuração | FR-11530 |
| RT-28 | Sem documentos pedidos; requerimento ausente e em rascunho | aceito ✔ | recusado nos dois | FR-11530 |
| RT-29 | Requerimento enviado | aceito ✔ | aceito | FR-11530 |
| RT-30 | Edital que não pede requerimento | aceito · | aceito | FR-11534 |
| RT-31 | Regularização sem requerimento | aceita · | recusada; o resultado indeferido continua vigente | FR-11530 |
| RT-32 | Aceite sucedendo um não atendimento, sem e com requerimento | aceito ✔ (com documentos conformes, Edital sem requerimento) | recusado sem; aceito com | FR-11532 |
| RT-33 | Requerimento coletado na inscrição, vigente em rascunho legado | aceito · | recusado, como a exportação já recusa | FR-11531 |

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-34 | **Concorrência**: envio do requerimento e aceite ao mesmo tempo | um espera o outro; nunca aceite sem requerimento enviado | FR-11535 |
| RT-35 | Aceito pela regra nova, planilha gerada | gerada; nenhuma recusa por declaração faltando | FR-11531, SC-5302 |
| RT-36 | Vencido o prazo: corrigir, enviar, aceitar | o caminho inteiro fecha | FR-11538 |
| RT-62 | Requerimento ausente, com toda ciência e confirmação que o formulário admite | recusado do mesmo jeito | FR-11533 |
| RT-63 | O cartão e a página de documentos nos três estados do requerimento, e em Edital que não o pede | a linha com o estado; nenhuma linha no último | FR-11536 |

De RT-34 em diante não há coluna "Hoje": são jornadas e telas novas.

## 4. Minhas atividades, passo e índice (História 3)

`tests/unit/interface/test_andamento_situacoes.py`, `test_conducao_da_convocacao.py` e
`tests/interface/test_convocacao_em_fluxo.py`

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-37 | Só vencidas para decidir uma a uma, sem mais nada | a providência aparece, e a vaga não é oferecida como "não preenchida" | FR-11552 |
| RT-38 | A conferir, prontas, a decidir e sem envio, juntas | a ordem da FR-11550 | FR-11550 |
| RT-39 | O cenário de 97 vencidas | a soma das contagens é 97, sem repetição; o não atendimento conta 14 e diz que nada foi enviado | FR-11551, FR-11553, SC-5303 |
| RT-40 | Vencidas e em curso juntas | a espera conta só as em curso | FR-11554 |
| RT-41 | Passo da chamada vencida, nas cinco situações | as frases de `contracts/telas.md` | FR-11555 |
| RT-42 | Índice com vencidas de dois tipos e pendência de vencida | duas linhas; nenhuma "aguardando o candidato" | FR-11556 |
| RT-43 | Pessoa que conduz e não confere | vê a conferência como de outro papel, antes do não atendimento | FR-11557 |
| RT-44 | Consultas com uma e duas chamadas, no teste; com 3 e com 100, no cenário da auditoria | o mesmo número | FR-11558, SC-5305 |
| RT-45 | Só requerimento pedido, enviado | "pronta para o desfecho", contada nas prontas | FR-11537 |
| RT-68 | Só requerimento pedido, enviado em chamada anterior | não é pronta: espera a resposta | FR-11537 |

## 5. O não atendimento individual e o indeferimento (História 4)

`tests/integration/convocacao/test_nao_atendimento_individual.py` e `tests/interface/test_desfecho_cabivel.py`

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-46 | Entrega parcial; não atendimento, com e sem toda marca que o formulário admite | `nao_atendimento_com_resposta`; nada gravado | FR-11520, SC-5307 |
| RT-47 | Entrega parcial e documentação desconforme: o cartão | o nome do caso, um ou os dois, e o não atendimento na nota, com a razão | FR-11521, FR-11525 |
| RT-48 | Nada enviado, e devia | cabe, e nenhuma marca é pedida | FR-11520 |
| RT-49 | Nada exigido pelo sistema, sem e com a marca | recusado sem; gravado com, e a trilha a guarda | FR-11522, FR-11523 |
| RT-50 | Documento chega entre a conferência do texto e a confirmação | recusado: agora ela respondeu | FR-11522 |
| RT-51 | Marca vinda como campo oculto do formulário anterior | não vale: é dada na conferência | FR-11522 |
| RT-67 | Requerimento enviado nesta chamada, com rascunho legado por cima | fora do lote; não atendimento recusado | FR-11501 |
| RT-64 | Tudo satisfeito por aproveitamento e conforme | fora do lote; não atendimento individual recusado | FR-11508, FR-11520 |
| RT-65 | Não atendimento sucedendo outro desfecho de quem enviou | recusado | FR-11520 |
| RT-52 | Indeferimento: documentos conformes, requerimento não enviado, vencida | o atalho aparece e o fundamento cita o Requerimento | FR-11524 |
| RT-53 | Indeferimento: requerimento enviado, documentos não enviados, vencida | houve resposta: o atalho aparece pelos documentos | FR-11524 |

## 6. O rascunho (História 5)

`tests/interface/test_rascunho_anexado.py`

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-54 | Zero, alguns e todos anexados | "anexado", nunca "enviado", e "a inscrição ainda não foi enviada" nos três | FR-11560, FR-11561 |
| RT-55 | A resposta do htmx depois de anexar | os mesmos textos no resumo e na ajuda da ação | FR-11560 |
| RT-56 | Encerrado, suspenso e Edital cancelado | sem marca de conclusão; a frase do motivo de hoje | FR-11562 |
| RT-57 | Revisão com obrigatório e facultativo faltando | "Ainda não anexado", "Não anexado"; o Requerimento continua "Ainda não enviado" | FR-11560, FR-11563 |
| RT-58 | Inscrição enviada e documentos da convocação | "enviado" continua | FR-11563 |

## 7. O inventário (História 6)

`tests/integration/convocacao/test_inventariar_desfechos_sem_lastro.py`

| # | Caso | Esperado | Requisito |
|---|---|---|---|
| RT-59 | Um aceite sem requerimento e um não atendimento com entrega | uma linha em cada grupo, sem nome, CPF nem e-mail | FR-11540, FR-11541 |
| RT-60 | Desfecho sucedido e Processo encerrado | não aparecem | FR-11540 |
| RT-61 | Contagem de linhas de todas as tabelas antes e depois | igual | FR-11541, FR-11542 |
| RT-69 | Não atendimento registrado, e requerimento enviado depois, em outra chamada | não aparece | FR-11540 |

O caso de RT-59 não se monta pelos comandos, que passam a recusar o aceite: a fixture grava o desfecho
direto, como `tests/fixtures/legado.py` já faz com o acervo.

## 8. Testes existentes que mudam

Os que registram não atendimento num Edital que nada pede pelo sistema passam a levar a declaração dos
outros canais (`convocacao/test_recusas.py`, `test_reenvio_nao_reinicia_prazo.py`, `ocupacao/
test_acrescimo_no_perfil.py`, `interface/test_portal_convocacao.py` e outros).

| Arquivo | Por quê | O que fazer |
|---|---|---|
| `tests/integration/convocacao/test_nao_atendimento_em_lote.py` | convoca num Edital que nada pede pelo sistema | dar documentos ao cenário; as afirmações continuam |
| `tests/unit/convocacao/test_alcance.py` | as linhas não trazem a situação | acrescentar; os casos de razão ganham as novas |
| `tests/interface/test_convocacao_em_fluxo.py`, `test_continuidade_dos_atos.py` | o mesmo cenário sem documentos | idem |
| `tests/performance/test_convocacao.py` | orçamento da prévia | medir de novo, e fixar o número novo |
| `tests/unit/interface/test_andamento_situacoes.py`, `test_chegada_ao_ato.py` | texto e ordem | atualizar o texto; acrescentar a providência nova |
| `tests/unit/interface/test_conducao_da_convocacao.py` | passo e índice | idem |
| `tests/unit/convocacao/test_desfechos_cabiveis.py` | predicado novo | acrescentar as combinações |
| `tests/interface/test_polish_da_057.py`, `tests/navegador/test_jornada_do_municipio.py`, `test_jornada_do_requerimento.py` | citam "Enviar" e "obrigatórios enviados" no rascunho | trocar pela palavra nova |

**Cuidado de leitura.** Um teste do lote que passe com zero alcançados não prova nada. Todo caso de
exclusão tem, no mesmo recorte, uma pessoa que entra.
