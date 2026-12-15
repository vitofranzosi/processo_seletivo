# Research: Cancelamento da inscrição pela titular

**Entrada:** `doc/estudo-cancelamento-da-inscricao-pelo-candidato-2026-12-15.md` (auditoria completa
dos consumidores, base normativa e Editais reais). Este arquivo registra as decisões da feature e as
escolhas técnicas que o plano assume.

## Decisões do usuário (15/12/2026)

### D-001 — A regra vale para todos os Editais

Sem campo normativo no conteúdo do Edital: todo Edital com período aberto admite o cancelamento,
inclusive os já publicados. **Contrária à recomendação do estudo**, que propunha declarar o direito
no Edital. O risco residual fica aceito e registrado: um Edital publicado cujo texto proíba alterar a
inscrição depois do envio passa a ter, no sistema, uma regra que o texto não diz. A comissão confere
os Editais em curso quando a feature entrar em produção.

**Consequência técnica**: nada no contrato do Edital, no assistente de criação, na importação
estruturada nem no PDF do Edital. A ajuda do portal explica a regra (FR-9230).

### D-002 — Código por e-mail, além das duas confirmações

O portal não tem reautenticação nem limite de idade de sessão. Sem o código, uma sessão esquecida
aberta bastaria para cancelar — e a perda, no último dia, é irreversível. O código tem finalidade
própria e vale só para a Inscrição-alvo.

### D-003 — Documentos não são reaproveitados

A nova inscrição anexa os documentos de novo. Reaproveitar exige regra de validade por versão do
Edital e por requisito de cada Perfil, como a `documentos_reaproveitaveis` da `182`, e fica para
incremento próprio se a operação pedir.

### D-004 — Canceladas visíveis só na gestão

A relação pública de inscrições não as menciona (expor que alguém se inscreveu e desistiu não serve à
publicidade do certame). A gestão as vê em seção própria e nos números.

### D-005 — Motivo opcional, de lista fechada

Minimização (Constituição, LGPD): sem texto livre, que atrairia dado pessoal sem necessidade. A lista
serve à comissão para entender o movimento, não decide nada.

### D-006 — Comprovante de cancelamento em PDF/A

É a prova que a titular leva de que cancelou — e, para quem não cancelou, o aviso por e-mail com
instante e protocolo é a pista. Décimo tipo do lote PDF/A da `178`.

### D-007 — Sem limite de cancelamentos

Cada ciclo custa código novo e documentos de novo. Medir antes de limitar.

### D-008 — A comissão não cancela nesta feature

Cancelamento institucional é outro ato, com outra autorização e outro fundamento.

## Decisões técnicas

### D-009 — Estado `CANCELADA` + ato append-only (alternativa A do estudo)

**Escolha**: terceiro valor em `Inscricao.Status`, transição `SUBMETIDA → CANCELADA` aceita pelo
gatilho só na forma exata (status e `revision + 1`, o resto igual, ato existente), e o ato
`CancelamentoDaInscricao` append-only.

**Por quê**: os ~31 arquivos que filtram `status=SUBMETIDA`, inclusive a porta `aferir` da `182`,
passam a excluir a cancelada sem mudança; o estado é explícito (Constituição, estados e transições);
e a unicidade pode ser parcial sobre a própria linha.

**Alternativas rejeitadas**:

- *Manter `SUBMETIDA` e anotar o cancelamento em outra tabela*: todo consumidor contaria a
  cancelada; unicidade parcial impossível (índice não lê outra tabela).
- *Substituição implícita pelo reenvio (I5 literal)*: não cobre desistência; esbarra na unicidade no
  mesmo Perfil; efeito implícito confundível com a "substituída" da `182`.
- *Devolver a `RASCUNHO`*: desfaz o ato que o comprovante prova — exatamente o que o A-03 fechou.

**Molde**: a reabertura da Avaliação concluída (`avaliacoes/0004`), em que o gatilho exige a forma
exata da única transição admitida.

### D-010 — O código vai para a credencial principal

O `Inscricao.email` é o endereço copiado da principal no rascunho; a credencial principal é o
endereço verificado que a conta usa hoje. A principal é quem recebe o aviso de mudança de credencial
(FR-018b da `010`) e é a escolha coerente para um ato sobre a conta. O aviso de cancelamento vai a
**todas** as credenciais, para que a dona de qualquer uma perceba um cancelamento que não fez.

### D-011 — O código é validado dentro da transação, e a recusa é resultado, não exceção

*Revisada na implementação, 15/12/2026.* A primeira redação validava o código **fora** da transação,
para que uma recusa posterior não desfizesse a tentativa reservada. Ela deixava duas confirmações
simultâneas validarem o mesmo código antes de qualquer trava, e consumia o código mesmo quando a
revalidação recusava.

**O que ficou:** a ordem é a do envio, e o código entra por último.

1. Reserva de idempotência, com a mesma chave em toda tentativa daquela inscrição. O duplo clique
   espera a primeira transação e, se ela cancelou, recebe a mesma resposta (FR-9214, SC-3166).
2. As travas do envio — Processo, par identidade–Edital, Edital — e a inscrição `FOR UPDATE`
   (FR-9215).
3. A admissão de novo, sob trava: prazo, estado, atos que fecham o universo (FR-9200 a FR-9202).
4. Ciência e código vazio, que **não gastam tentativa**.
5. `desafio.validar`, filtrado pela inscrição. Código recusado **não levanta exceção**: o comando
   devolve `Desfecho(recusa=...)` e a transação confirma, para que a tentativa conte. A reserva de
   idempotência fica sem resultado, e a próxima tentativa com a mesma chave segue normalmente.
6. O ato, a transição, o evento, o caso de CPF e o resultado da reserva. O aviso por e-mail vai
   depois do commit.

### D-012 — Caso de CPF coincidente dissolvido é derivado, não gravado

A `182` deriva o estado do caso dos atos, sem flag persistida (FR-8422). O caso com menos de duas
identidades no universo vigente é lido como dissolvido pela aferição e pela fila da comissão. O
cancelamento só atualiza `revisao` e `alterado_em` do caso — o que já invalida prévia ainda não
confirmada, pela mesma via da nova inscrição.

### D-013 — Desafio vinculado à Inscrição por referência simples

`DesafioDeAcesso` ganha `alvo_id` (UUID anulável, sem chave estrangeira). O desafio é descartável
por rotina (FR-033 da `010`) e não pode prender a Inscrição; e a validação filtra pelo alvo, de modo
que o código de uma inscrição não vale para outra.

### D-014 — O ato que fecha o universo é verificado na transação

A trava defensiva da FR-9202 consulta as tabelas dos atos que fecham o universo: a relação congelada
do sorteio, a publicação das inscrições, a atribuição a avaliador e a avaliação. A janela normal já
exclui todas (elas recusam com o período aberto); a consulta só pesa quando uma Retificação reabriu o
período.
