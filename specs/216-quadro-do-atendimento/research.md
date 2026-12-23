# Research: O quadro do atendimento à convocação (216)

Lido na `main` em `c092aff5`, em 23/12/2026. As decisões de produto estão na [spec](spec.md); aqui, as de desenho.

## R-001 — O grupo é do domínio, e o lote usa a mesma condição

**Decisão**: `convocacao/domain/atendimento.py`, puro, com `classificar(linha)`, que devolve grupo e passo.
`alcance.vencidas`, que decide quem o lote alcança, passa a perguntar a ela.

**Por quê**: hoje a mesma pergunta é respondida em três lugares: `alcance.vencidas` (o comando),
`conducao_da_convocacao.indice` (a tela) e `andamento._documentos` (as providências). A FR-12102 exige que o grupo e o lote
sejam as mesmas pessoas, e a FR-12150, que a providência mostre quem ela conta.

**Alternativa recusada**: derivar o grupo na interface e conferir por teste. O teste pega a divergência depois que ela
nasce; a função única não a deixa nascer.

## R-002 — O passo do quadro não é o passo do cartão

`passo_da_chamada` devolve `VENCIDA` tanto para quem está no lote quanto para quem se decide uma a uma, e três passos
distintos para *a conferir*, *reenviado* e *refazer a conferência*. Na vista por passo do recorte inteiro (FR-12124), o
filtro *decidir* traria o lote junto.

**Decisão**: um vocabulário próprio e curto, derivado do passo do cartão e do grupo: `renuncia`, `conferir`, `pronta`,
`decidir`, `registrar` (o lote), `comunicar`, `refazer`, `pendencia`, `documentos`, `requerimento`, `resposta`, `decidida`. A frase mostrada continua a
do passo de hoje. A tabela está no [data-model](data-model.md).

**Cuidado**: a vencida só com documento sob condição tem a ação *conferir* no passo e conta como *decidir uma a uma* na
providência. Segue a providência: `decidir`.

**Refazer a conferência** (`FR-4470` da `131`) é trabalho da comissão que nenhuma providência conta hoje, com o prazo em curso: a
derivação a soma a quem espera documento. O quadro lhe dá passo próprio, `refazer`, e ela passa a aparecer. Dar-lhe
providência é achado registrado, e não escopo.

### O índice conta a mesma pessoa em duas linhas

*Com pendência* inclui quem também tem documento a conferir, e *aguardando o envio dos documentos* inclui quem ainda não foi
comunicado: no cenário dos 100, a pessoa sem mensagem está nas duas linhas. Com um passo por pessoa, o destino não mostraria
o número anunciado.

**Decisão**: a pendência é **filtro**, e não passo, porque convive com qualquer passo; a linha dela leva ao filtro e conta como
hoje. A de *aguardando o envio* passa a contar pelo passo, e quem não foi comunicado sai dela: está em *prazo não iniciado*, e
nada se espera dele. É a única contagem do índice que muda.

## R-003 — A página da pessoa reusa a leitura do recorte

**Decisão**: extrair da view `convocacao` a montagem da leitura anotada (documentos, desfechos cabíveis, passo, aviso e
correção) para uma função que as duas telas chamam. A página filtra a linha dela.

**Por quê**: tudo é lido por conjunto, em número fixo de consultas. Uma leitura só da pessoa seria mais barata em linhas e
mais uma derivação a divergir: a página dos documentos já montou a sua, e a `211` precisou corrigi-la.

**A porta** é a da condução, com o Perfil da alocação conferido, e não a da página dos documentos, que recusa a auditoria.
Convocação de outro recorte ou sucedida: a sucedida redireciona à vigente da mesma chamada; a de fora do alcance é 404.

## R-004 — A relação viaja no endereço, e a próxima é fixada ao abrir

**Decisão**: a página da pessoa recebe os mesmos parâmetros da relação de onde veio. Os formulários os levam num campo, que
o servidor **relê pelo mesmo analisador** e remonta. Nunca se redireciona para um endereço recebido.

A próxima pessoa vai junto, por identificador. Depois do ato, a tela confere que ela é do recorte e ainda cabe no filtro; se
não couber, segue adiante a partir dela.

**Por quê**: na ordem por vencimento e documentos, a pessoa decidida vai para o fim, e *a seguinte a ela* deixaria de
existir. Guardar a relação na sessão misturaria duas abas abertas.

**Efeito colateral aceito**: nome ou protocolo procurado aparece no endereço, como já acontece na lista de inscrições. CPF não
é procurável aqui.

## R-005 — A coluna é a chave do documento, e não o identificador

`ItemDaListaDaConvocacao` guarda `requisito_id`, que é da versão do Edital, e `chave`, que o Edital dá ao documento. Pessoas
convocadas antes e depois de uma Retificação têm versões diferentes.

**Decisão**: agrupar por `chave`; o nome da coluna é o da versão mais nova entre as pessoas do grupo; a ordem, a do Edital
nessa versão. Item sem chave gravada usa o identificador, e vira coluna própria.

**Conferido**: a chave é única por Edital, por restrição do banco (`uq_documento_edital_key`), e está preenchida em todos os
documentos dos modelos de referência. *Item sem chave* é só defesa contra dado antigo.

## R-006 — Os sinais, sem a palavra depender do espaço

**Decisão**: um parcial, `_sinal_do_item.html`, com marca e palavra sempre no HTML. Na matriz de até sete colunas, a palavra
aparece. Não há matriz sem palavra: acima de sete, a relação é outra.

A situação do item sai de `ItemLido` sem consulta nova: `estado`, `obrigatorio`, `condicional`, `aproveitada`. *Não exigido* é
a ausência do item na lista da pessoa, ou `NAO_SE_APLICA` na lista gravada; *não se aplica* é conferência.

## R-007 — A tabela no estreito é a mesma, com CSS

**Decisão**: uma marcação. Abaixo de 48rem, a linha vira bloco, as células de quem não falta somem e um resumo *"4 de 5
enviados"*, que existe no HTML, aparece. Em tela larga, a moldura não é contêiner de rolagem, para o cabeçalho fixo valer
contra a janela: é o desenho da matriz da distribuição.

**Alternativa recusada**: duas marcações, uma por largura. Dobra o HTML de 25 linhas e lê tudo duas vezes para quem usa
leitor de tela, se uma delas não for bem escondida.

## R-008 — A conferência do lote responde no próprio endereço

**Decisão**: `convocacao/vencidos` passa a aceitar leitura, que mostra a conferência, e envio, que confere de novo o texto ou
registra. É o desenho da publicação de convocados. A resposta sai do pedido, sem sessão.

**Por quê**: a conferência de hoje grava na sessão os nomes de todo o lote, e quem fecha a página os deixa lá. E ela é
recomposta no alto da tela da convocação, longe da lista.

**Ordem no envio**: chave já concluída devolve o resultado; Processo que não aceita mudança recusa; alcance diferente recusa e
mostra o de agora; texto diferente mostra o novo; e só então o comando. `conferencia_do_texto` perde o ramo do lote.

## R-009 — A frase da vaga distingue prazo em curso de prazo vencido

`destinacao.impedimentos` recebe as pessoas chamadas e escreve *"com prazo em curso"* para todas, com todos os nomes.
`_chamadas_em_curso` já traz o vencimento, e não se ele corre.

**Decisão**: o fato passa a trazer a situação do prazo, pela função da `019`; a frase conta as duas situações e só nomeia até
três. O código do impedimento e a condição não mudam. A data *"até"* passa a ser a do menor vencimento **que ainda corre**:
hoje ela anuncia como limite uma data passada.

O link ao quadro é da tela, pelo código do impedimento, e não do domínio.

## R-010 — A classificação e os destinos vêm antes do quadro

A spec propõe a página da pessoa como primeira entrega. As providências, sem cartões, precisam levar a uma relação filtrada, e
o filtro precisa da classificação. O PR 1 leva as três coisas, com uma relação simples; a matriz troca o miolo no PR 2.

## R-011 — Duas listas juntadas numa providência

`providencias._juntar` reúne, numa linha de "Minhas atividades", o mesmo ato em listas diferentes: *"Conferir os documentos de
3 convocações — Ampla e PPI"* são três em cada uma. Hoje o endereço perde a lista e cai na ampla concorrência. A tela mostra
uma lista por vez, e a FR-12150 pede *exatamente as pessoas que ela conta*.

**Decisão**: a linha juntada leva à **primeira** das listas dela, com o filtro, e a navegação entre listas mantém grupo e
passo. A outra lista está a um acionamento, com a mesma vista. A spec ganha essa precisão na FR-12150.

**Alternativa recusada**: não juntar mais as da convocação. Desfaz o que a `127` fez de propósito para a lista ficar curta.

## R-012 — As âncoras antigas

Fragmento não chega ao servidor, então não há redirecionamento. **Decisão**: `chamadas`, `vencidos` e `vencidas-uma-a-uma`
continuam como identificadores dentro do quadro; `chamada-N` e `convocacao-<id>` deixam de existir, e o endereço antigo abre a
tela no alto. Nenhum link do sistema os usa depois do PR 1 (FR-12153), e um teste varre templates e módulos.

## R-013 — O que se confirma na tela, e não aqui

- Se o painel da conferência cabe em 1280 × 800 com o complemento aberto. No protótipo coube fechado, com 639 px. Se não
  couber, o texto do fundamento recolhe, e não o botão.
- Se sete colunas cabem a 1280 px com os nomes dos modelos de referência. O limite é decisão da spec: não cabendo, o nome
  quebra em mais linhas.
