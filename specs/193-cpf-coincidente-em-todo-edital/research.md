# Research: CPF coincidente em todo Edital, sem configuração

As decisões de produto estão na spec (D-001 a D-006). Aqui ficam as técnicas, `T-001` em diante,
com o que o código da `main` em `6d9fcb3b` mostrou. Medições em 16/12/2026, contra o PostgreSQL do
compose, banco `ps_193`.

## T-001 — O snapshot continua no degrau 26, com a regra sempre nula

**Decisão**: a publicação passa a gravar `coincidentCpfRule: null` em toda versão nova. Não há
degrau 27. Os leitores deixam de consultar a chave; a elevação continua acrescentando `null` às
versões anteriores ao 26.

**Por quê**: `null` já é a forma "sem regra" do degrau 26 (`elevacao.py`, `26: {"coincidentCpfRule":
None}`), e a validação, a cobertura das dúvidas e a comparação de versões já a aceitam. Um degrau
novo só para retirar a chave obrigaria a reescrever a elevação e os contratos do 26, e a chave
continuaria nas versões antigas, que não se reescrevem.

**Alternativas**: retirar a chave num degrau 27 — mais trabalho, nenhum ganho de comportamento;
manter a regra no snapshot e ignorá-la — deixaria a composição gravando dado sem efeito.

## T-002 — A tabela `RegraDeCpfCoincidente` fica sem leitor

> **Emendada na revisão de código do #625.** A primeira redação removia o modelo (`DeleteModel`);
> a revisão apontou o "nada é excluído" do AGENTS.md. A tabela fica, sem leitor, e as duas chaves
> para `EventoCronograma` passam de `PROTECT` a `SET_NULL` — o que resolve o efeito ruim abaixo sem
> apagar as linhas.

**Decisão original**: `coincidencias/0003` remove o modelo (`DeleteModel`). Saem junto o comando
`regra.atualizar_regra`, a seção da composição, o formulário, a validação e a cópia no
reaproveitamento e na troca do rascunho (`draft.py`).

**Por quê**: a linha é configuração do rascunho, e não ato normativo — o que foi publicado está
no snapshot, que fica intacto. Mantê-la sem uso deixaria um efeito ruim vivo: as duas chaves
estrangeiras para `EventoCronograma` são `PROTECT`, e o Evento que um rascunho apontou como prazo
continuaria impossível de excluir do Cronograma, sem que a tela dissesse por quê. A tabela não é
append-only e não entra na contagem `N de M` do AGENTS.md.

**Alternativas**: manter a tabela e parar de lê-la — preserva o `PROTECT` sem razão; limpar só as
linhas de rascunho — o modelo continuaria sem nenhum leitor.

**O rótulo da trilha fica.** `views.py` traduz a operação `ALTERAR_REGRA_DE_CPF_COINCIDENTE` para
"Alteração da regra de CPF coincidente"; os eventos antigos continuam na trilha e continuam
precisando do rótulo. A constante vai para a própria tabela de rótulos.

## T-003 — Toda leitura condicionada à regra vira incondicional

**Decisão**: saem as quatro condições `coincidentCpfRule is not None` / `isinstance(..., dict)`:
detecção (`casos.atualizar_apos_submissao`), aferição (`participacao.aferir`), classificação
(`calculo.py`) e prontidão da Etapa (`prontidao.py`).

**Por quê**: é a FR-9500 e a FR-9510. A condição era a única coisa que deixava Editais fora do
fluxo.

**Custo a medir**: o comentário de `calculo.py` diz que o acervo sem regra não pagava a aferição, e
há orçamento de consultas verificado por teste. Medir os testes de orçamento da classificação, da
prontidão e do relatório antes de concluir. Se algum estourar, a aferição pode sair cedo quando o
Edital não tem caso nenhum — uma consulta só (`CasoDeCpfCoincidente.objects.filter(edital=...)`
já é feita), e o recorte inteiro é efetivo.

## T-004 — O teto por candidato volta a valer no envio em todo Edital

**Decisão**: `submissao._conferir_o_teto` e `teto_atingido` deixam de pular o teto quando havia
regra. O teto continua contado por identidade de acesso, como em todo Edital sem a regra.

**Por quê**: a `182` desligava o teto no envio dos Editais com a regra e o aplicava só como efeito
da decisão de mesma pessoa (FR-8443). Universalizar esse atalho desligaria o teto no envio de
**todo** Edital: uma identidade sozinha, sem coincidência nenhuma, passaria do teto e nenhum caso a
corrigiria. O teto por identidade nunca recusa por causa de CPF alheio, então a FR-8412 continua
inteira; e a FR-8443 continua valendo sobre o conjunto reconhecido como mesma pessoa.

**Efeito em Edital antigo com a regra**: passa a recusar, no envio, a inscrição acima do teto da
mesma identidade — o comportamento de todos os outros Editais.

## T-005 — O prazo do envio é o período de inscrições vigente

**Decisão**: `evidencias.prazo_da_solicitacao` lê o fim do período de
`inscricoes.domain.periodo.periodo_de_inscricoes` sobre a versão **vigente** do Edital, e não o
Evento gravado na solicitação. O envio é aceito só com o período `ABERTO`; `ENCERRADO`, inclusive
por cancelamento do Evento (RC-119), recusa com `evidence_period_closed`. A solicitação nova grava
em `evento_id_publicado` o `id` do Evento designado das inscrições; a coluna não muda.

**Por quê**: FR-9520 a FR-9525. Ler a vigente é o que faz a Retificação mover o prazo sem ato no
caso. A régua é a mesma do recebimento da inscrição, de modo que "período aberto" significa a
mesma coisa no portal, no envio e na trava.

**Solicitações antigas** guardam o Evento de evidência da regra antiga; ele deixa de ser lido.

## T-006 — A decisão vale na confirmação; revisão registrada reabre

**Decisão**:

- `participacao._decisao_vigente_e_completa` perde o `_fim_da_revisao`: a decisão que cobre o
  universo vale na hora. Pende o caso com manifestação de natureza `REVISAO` recebida depois da
  decisão vigente, qualquer que seja a data.
- `_regra_que_afeta_efeitos` compara só o teto. `effectiveRegistrationRule` sai da comparação:
  ela vinha da regra, que agora é nula nas versões novas, e a decisão tomada sob a versão antiga
  seria lida como obsoleta para sempre.
- O estado derivado perde o `DEFINITIVO`: decisão que cobre o universo e sem revisão pendente é
  `DECIDIDO`, que passa a ser encerrado (`ENCERRADOS = {DECIDIDO, DISSOLVIDO}`). Sai o sinal
  `revisao_encerrada`.
- A fila e "Minhas atividades" perdem o "Em espera" das coincidências: `ResumoDeAtividade.em_espera`
  e o ramo "Aguardar revisão" de `linhas_de_coincidencia` saem.
- `revisao.confirmar` perde `tempestiva` e `admitir_tardia`: todo pedido registrado depois da
  decisão é processado.
- O portal (`acompanhamento.html`) deixa de mostrar prazo e canal de revisão.

**Por quê**: D-001; FR-9530 a FR-9533. O `DEFINITIVO` só existia para separar "decidido, mas no
prazo de revisão" de "decidido de vez"; sem prazo, os dois são o mesmo estado, e manter dois nomes
para ele faria a fila filtrar por uma diferença que não existe mais.

**Filtro antigo**: `?estado=DEFINITIVO` na fila passa a ser estado desconhecido, tratado como o
filtro vazio — conferir o que a fila faz hoje com valor fora da lista.

## T-007 — A trava exige o período encerrado

**Decisão**: `AfericaoDaParticipacao` ganha `periodo_encerrado`, lido do mesmo conteúdo que a
aferição já tem. `exigir_estavel` recusa primeiro o período aberto, com código próprio
(`PERIODO_ABERTO = "periodo_de_inscricoes_aberto"`), e depois os casos pendentes. Edital sem período
designado não recebe inscrição e não é recusado por isso.

O andamento do Edital (`interface/andamento.py`, `_ler_participacao`) trata o novo código como
espera, igual ao `CASO_PENDENTE`, com a frase "aguarda o fim do período de inscrições" e sem o link
para a fila.

**Medição (patch experimental, 16/12)**: com a recusa do período ligada em toda a porta, os testes
de integração de avaliações, classificação, convocação, divulgação, ocupação, recursos, resultados e
sorteios deram **1673 passando e 1 falha**. A falha é de ordem, e não de regra:
`test_relacao_espera_o_periodo.py::test_a_tela_recebe_a_mesma_recusa_antes_do_clique` espera a
recusa própria da relação do sorteio, e a porta respondeu antes. A relação do sorteio confere o
período antes de chamar a porta, para manter a mensagem dela.

**Por quê**: FR-9540 a FR-9542. Na operação real, quase todos os consumidores já vêm depois da
distribuição ou da relação, que esperam o fim do período; a trava nova formaliza o que a área de
negócio descreveu e fecha o caminho de quem pulasse etapas.

## T-008 — Sem e-mail institucional e com orientação fixa

**Decisão**: `notificacoes.destinatarios` deixa de receber `email_institucional`; o aviso de abertura
vai só à presidência ou aos Gestores. Os textos de `avisos.py` trocam "canal institucional
publicado" por "atendimento informado no Edital". A tela de identificação usa sempre o texto fixo
que hoje é o substituto (`"Envie um documento oficial de identificação com foto em PDF."`).

## T-009 — Guarda: sai o descarte próprio

**Decisão**: sai o comando `eliminar_evidencias_de_cpf_coincidente` e o teste dele. O modelo
`EliminacaoDeEvidencia` e a tabela ficam — são append-only e guardam as eliminações já feitas.

**Por quê**: D-003. Os documentos da inscrição não têm descarte automático; "mesma guarda" é não ter
descarte próprio.

## T-010 — Coincidências antigas viram caso por comando idempotente

**Decisão**: comando `abrir_casos_de_cpf_coincidente --banco <nome>` (com `--dry-run`). Agrupa as
inscrições enviadas por `(Edital, CPF normalizado)` com duas ou mais identidades e sem caso, e chama
a mesma `casos.atualizar_apos_submissao` sobre a inscrição mais recente do grupo. Quando o período
de inscrições do Edital já terminou, não prepara aviso ao candidato (FR-9511); o aviso operacional à
presidência ou aos Gestores sai normalmente. Rodar duas vezes não cria nada na segunda.

**Por quê**: FR-9511. Migration de dados que chamasse a aplicação quebraria na primeira mudança de
modelo futura; reescrever a detecção com modelos históricos duplicaria regra. O comando é explícito,
confere o banco como os outros comandos de manutenção e entra no roteiro de atualização da
homologação.

**Alternativas**: tratar coincidência sem caso como pendência na aferição — travaria as etapas sem
caso na fila para decidir.

## T-011 — Retificação e versões antigas

**Decisão**: a Retificação trabalha por Alterações sobre o conteúdo publicado; num Edital antigo com
a regra, ela continua no conteúdo, ignorada. O contrato de mutabilidade (`mutabilidade.py`) fica
como está para esses caminhos — descreve conteúdo que existe —, mas a tela de Retificação deixa de
oferecer os campos da regra (`retificacao.py`), a revisão do rascunho deixa de mostrar a conferência
da regra (`revisao.py`) e a biblioteca de modelos deixa de listar o "E-mail da regra" entre os
contatos (`modelos.py`). O PDF continua compondo a seção quando o snapshot a tem: só as versões
antigas a têm, e elas se reproduzem como foram (FR-9504).

## T-012 — Importação e reaproveitamento

**Decisão**: `editais/domain/reaproveitamento.py` deixa de remapear a regra e
`editais/application/reaproveitamento.py` deixa de recriá-la. A importação de configuração (`183`)
não lê a regra hoje (só `identityEvidenceKind`) — conferir se o leitor aceita a chave e, se ela
vier, a ignora com a observação da FR-9505.
