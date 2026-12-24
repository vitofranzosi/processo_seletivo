# Research: Comunicação e atendimento da convocação

As decisões do usuário estão na [spec](spec.md#o-que-o-usuário-decidiu-23122026). As daqui são de desenho.

## O que se verificou

| Fato | Onde |
|---|---|
| Documento pedido na convocação sempre vira envio pelo portal | `convocacao/application/documentos.py`, `gravar_lista_da_chamada` e `apresentar` |
| **O PDF oficial afirma isso**: *"são apresentados na área do candidato dentro do prazo dela"* | `publicacoes/infrastructure/pdf.py`, seção dos documentos da convocação |
| *Conforme* exige arquivo, no comando e no banco | `conferir`; restrição `ck_conferencia_conforme_com_apresentacao` |
| Aceite exige todo obrigatório conferido | `desfechar.py`, `_recusar_inclusao_sem_documentos` |
| A leitura da resposta é uma só, pura, e já tem *não dá para saber* | `convocacao/domain/resposta.py` (`211`) |
| A lista da chamada cita a versão do Edital | `ItemDaListaDaConvocacao.versao`; `Convocacao.versao` |
| A alocação à conferência já existe, por Perfil | `comissoes/domain/autorizacao.py`, `pode_conferir_documentos` |
| `callForm` é do Perfil, retificável e aplicável a todos de uma vez | `editais/domain/mutabilidade.py`; `publicacoes/domain/aplicacao.py` |
| O Perfil que corta sem forma de comunicar já é impedido, só na publicação | `editais/domain/validation.py`, `_perfil_que_corta_sem_forma_de_convocacao` |
| O lugar da publicação é lido dos atos anteriores, e a `215` reservou a leitura do Edital | `convocacao/application/lugar.py`; FR-11914 |
| Quem lê a lista da chamada | `portal/{obrigacoes,situacao,views}`, `interface/{conducao_da_convocacao,views}`, `avisos/application/pendencias.py`, `formalizacao/application/conjunto.py`, `convocacao/application/{comunicar,desfechar,resposta}.py` |
| A importação de arquivo não traz a convocação, por decisão dela | `editais/importacao/recursos/NUCLEO.md` |
| O local do Evento pode vir abreviado (*"SA"*) | Edital 72/2026 |

## D-001 — Três dados, cada um onde já mora o assunto dele

**Decisão.** `callForm` continua no Perfil. `callAttendance` entra no Perfil, ao lado. `callVenue` entra na raiz do Edital.

**Por quê.** Comunicar e atender variam por Perfil: um Edital unificado pode ter um curso presencial. O lugar da publicação
é do Edital inteiro: ele tem uma página. Um campo único *"publicação com entrega pessoal"* multiplicaria as combinações e
fundiria o que o usuário mandou separar.

**Alternativa descartada.** *Usar `callInformation`*, que existe: é objeto opaco, sem tela e não retificável.

## D-002 — A forma é do Perfil, e não do documento

**Decisão.** Uma resposta por Perfil vale para toda a lista da convocação. O Requerimento do GPS fica fora dela: é
sempre pelo portal.

**Por quê.** Nenhum dos 21 Editais divide a lista. Por documento, seriam 11 respostas iguais no modelo presencial, e
nasceria o par contraditório *"este pelo portal, aquele no balcão"* sem ninguém que o peça.

**O que combina assim mesmo.** Requerimento pelo GPS com entrega pessoal; documento pelo GPS com orientação da comissão.

**Porta aberta.** Aparecendo um Edital misto, o atributo entra no documento e prevalece sobre o do Perfil, sem desfazer isto.

## D-003 — Cinco respostas, tiradas dos Editais

**Decisão.** *Pelo GPS*, *Pessoalmente*, *Por outro canal*, *Nada a fazer* e *A comissão diz em cada convocação*.

| Evidência | Editais |
|---|---|
| *Nada a fazer*: *"não sendo necessário o comparecimento"* | 125/2024, 149/2024, 28, 35, 57, 58, 59, 77 e 78/2026 |
| *A comissão diz*: ficha ou termo *"disponibilizada no momento da convocação"* ou *"no momento oportuno"* | 140 e 146/2025, 14, 89 e 90/2026 |
| *Pessoalmente*: *"deverão comparecer pessoalmente"* | 69/2026 e 72/2026, este produzido no GPS |
| *Por outro canal*: matrícula no Balcão Digital do gov.br | 33/2026, do IFFluminense |
| Não dizem, ou remetem ao campus | 158/2024, 173/2025, 46 e 76/2026 |

Três PDFs da amostra são imagem e não foram lidos (62, 73 e 165/2026).

**Por que *Por outro canal*, e não *Em outro sistema*.** O mesmo efeito vale para e-mail, e nada no GPS dependeria da
diferença. Nenhum Edital do Ifes lido o usa, mas o usuário o pediu e há caso em instituto vizinho.

**Por que *A comissão diz* não é *não declarado*.** Um é norma publicada, e obriga o ato a dizer. O outro é silêncio.

## D-004 — O Evento é apontado, e não copiado

**Decisão.** `callAttendance.eventId` aponta o Evento. Local e período se leem dele, na mesma versão.

**Por quê.** Princípio II: uma fonte só. Cópia divergiria na primeira Retificação do Cronograma.

**O período só vale quando o prazo veio do Evento.** *"Na data indicada no ato da convocação"*, diz o 69/2026: os
suplentes são chamados depois de 31/07. Para eles, o local continua certo, e o período estaria vencido. A regra compara o
vencimento com o fim do Evento; não precisa de campo novo.

## D-005 — Sem declaração, continua pelo GPS, e o ato não muda isso

**Decisão.** Em conteúdo anterior, `callAttendance` se lê `null`, e tudo se comporta como hoje. A comissão não pode dizer, no
ato, que aqueles documentos são de entrega pessoal.

**Por quê.** O documento oficial desses Editais diz que os documentos vão pela área do candidato. O ato que dissesse outra
coisa contrariaria o publicado, que é o que o usuário proibiu. O caminho é a Retificação, que a FR-12023 permite.

**Alternativa descartada.** *Deixar o ato escolher, com aviso*: resolveria o acervo de homologação sem Retificação, ao
preço de a comissão mudar norma num clique.

## D-006 — A forma efetiva é lida por uma função, e não gravada

**Decisão.** `convocacao/domain/forma_de_atender.py`, puro: recebe o conteúdo da versão citada, o Perfil, a espécie da chamada, o
vencimento e a orientação do ato; devolve a forma, o local, o período, a origem de cada um e se o portal recebe arquivo.
Página, e-mail, relação, conferência, resposta, aceite e avisos a chamam.

**Por quê.** Uma coluna seria segunda fonte do que a versão já diz. A versão é imutável, e a chamada a cita.

**De qual versão.** A forma e a lista, da **raiz** da chamada, como já é com os documentos. O local e o período, da
convocação **vigente**: corrigir a convocação é o gesto que atualiza o endereço.

## D-007 — O recebimento é uma conferência sem arquivo

**Decisão.** `ConferenciaDeDocumento` ganha `recebido_pessoalmente`. Um gesto grava uma conferência por item: *conforme* para
o recebido, *pendente* com motivo para o que faltou.

| Alternativa | Prós | Contras |
|---|---|---|
| **Conferência sem arquivo** | reusa estados, portal, pendências, correção com motivo, autorização e trilha | afrouxa uma restrição do banco, só com a marca |
| Tabela nova de recebimento | separa receber de conferir | outra tabela append-only, outra leitura em cada tela, e pendência em dois lugares |
| Só texto no fundamento do aceite | nada a construir | a pessoa não tem confirmação, e o que faltou não aparece |

**Receber e conferir juntos.** No balcão, quem recebe olha o documento. Quem só carimba não deve registrar, e o registro é
opcional.

**A restrição.** *Conforme* continua exigindo arquivo, salvo com a marca; e a marca proíbe arquivo. O banco sustenta as duas
metades.

**Os condicionais.** Item condicional que a secretaria não marca fica como está, sem registro: ela não sabe se era devido.

## D-008 — Resposta e desfecho quando o GPS não vê

| Forma | Sem registro | Recebido, tudo | Recebido, com pendência | Aceite |
|---|---|---|---|---|
| Pelo GPS, a comissão diz, não declarado | como hoje | — | — | como hoje |
| Pessoalmente | *não dá para saber* | *exigências já atendidas* | *enviou algo* | livre; pendência registrada impede |
| Por outro canal | *não dá para saber* | — | — | livre |
| Nada a fazer | *nada a atender*, situação nova | — | — | livre |

Com Requerimento pedido na convocação, a regra da `211` sobre ele vem primeiro: quem não o enviou *devia* algo pelo GPS.

**Por que uma situação nova.** *Nada exigido pelo sistema* admite não atendimento com declaração, porque o GPS não sabe.
Aqui ele sabe: o Edital diz que nada se pede. Reusar a situação deixaria a porta aberta.

**O que isso não decide.** Se a pessoa some, há inércia e desistência, com as regras delas.

## D-009 — A ausência impede publicar, e não retificar

**Decisão.** A falta das respostas é impeditiva só na publicação. A contradição entre respostas é impeditiva nos dois.

**Por quê.** É a regra da forma de comunicar. O acervo precisa continuar retificável, e quem declara numa Retificação não
pode criar contradição.

## D-010 — Um degrau de esquema, o 32

**Decisão.** `SCHEMA_VERSION` 32: `callVenue` na raiz e `callAttendance` em cada Perfil, `null` no acervo.

**Por quê.** Um degrau para as três pontas, em vez de dois seguidos sobre os mesmos arquivos e os mesmos seis modelos.

## D-011 — As frases novas só existem com a resposta

**Decisão.** Nenhuma redação nova do documento. Sem resposta, a frase de hoje sai igual; com ela, sai a da resposta. O texto
mora no vocabulário do publicado, ao lado do de `callForm`.

**Por quê.** Redação nova mudaria documento de quem não declarou nada.

## D-012 — O lugar lido do Edital cala a pergunta, e a coluna continua escrita

**Decisão.** `convocacao/application/lugar.py` passa a responder pelo Edital antes de olhar os atos. O ato grava em
`declaracao_do_veiculo` a seção, o título e a versão, escritos pelo sistema.

**Por quê.** A trilha fica melhor que a digitada, e nenhuma tabela muda. Com *outro endereço oficial*, o ato segue o caminho
de hoje: convoca sem publicar e espera o registro.

## D-013 — Os modelos passam por gente

**Decisão.** Versão nova dos seis, com o [mapa](contracts/modelos.md) proposto aqui e a revisão de domínio registrada antes
de a versão ser oferecida. Os arquivos entram no último PR, sozinhos.

**Por quê.** É regra da `201`. O texto deles é norma, e três precisam mudar de redação.

## D-014 — Três entregas, e a primeira não se parte

**Decisão.** (1) declarar, publicar, convocar e fechar o envio; (2) o recebimento opcional; (3) modelos, treinamento e guias.

**Por quê.** Se o Edital pudesse dizer *"pessoalmente"* antes de o envio fechar, a contradição passaria a ter norma do
lado dela. A 2 é opcional até no produto. A 3 espera a revisão de uma pessoa.

## Riscos

| Risco | O que o contém |
|---|---|
| Impeditivo novo derruba a suíte em bloco | os construtores de `tests/fixtures/` passam a declarar, com um modo *em silêncio* para o acervo, como na `209` |
| Um leitor da lista esquece a forma e diz *"falta enviar"* | teste que percorre todos os leitores com o mesmo Edital presencial (FR-12057) |
| *"Nada a fazer"* marcado por engano | sem valor inicial, prévia do que a pessoa lerá e contradição impeditiva |
| Restrição do banco afrouxada demais | teste da restrição pelo banco, nas quatro combinações |
| Documento antigo muda de bytes | comparação dos exemplares publicados antes e depois (SC-5804) |
| Conflito com a `214` | esta só começa com B e C na `main` |
