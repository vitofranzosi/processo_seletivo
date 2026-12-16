# Research: Ajustes na Área do Candidato (191)

As decisões de produto são do usuário e estão na spec ("Decisões do usuário em 16/12/2026"). As
decisões abaixo são de desenho, tomadas no plano.

## D-001 A pendência é a ação que "Minhas inscrições" já calcula

**Decisão**: pendência de identificação é a ação de `acoes_por_inscricao`
(`coincidencias/application/evidencias.py`) com `pode_enviar` verdadeiro: há solicitação, não há
documento recebido nem documento reaproveitável (FR-8421 da `182`), o prazo não venceu e o caso não
está dissolvido. A pergunta mora em `pede_documento`, que a lista e a tela da pendência chamam: na
primeira versão, a tela descontava o reaproveitado e a lista não (revisão do PR #610). Uma função nova,
`pendencias_de_identificacao`, ordena essas ações pela FR-9322 (prazo mais próximo; sem prazo, depois
das que têm; no empate, a inscrição mais recente).

**Por quê**: é a mesma leitura que já decide o selo e a ação do cartão. Duas definições de
"pendente" — uma para o selo, outra para o redirecionamento — divergiriam no primeiro ajuste, e a
pessoa seria levada a uma tela que a lista não marca como pendente.

**Alternativas**: ler `SolicitacaoDeEvidencia` direto na view. Descartada: repetiria o universo
vigente e o caso dissolvido da `190`, que `acoes_por_inscricao` já trata.

## D-002 O "uma vez por acesso" é uma marca na sessão, zerada ao entrar e ao sair

**Decisão**: a chave de sessão `portal_identificacao_mostrada` é gravada quando "Minhas inscrições"
redireciona, quando a pessoa abre a tela de uma pendência por qualquer caminho e quando escolhe "Ver
todas as minhas inscrições" (`?todas=1`). Abrir a tela de um caso sem pendência não grava: ver um caso
já resolvido não pode apagar o desvio para outro que pende (revisão do PR #610). `abrir_sessao` e `encerrar` (`portal/identidade.py`) a removem.

**Por quê**: `abrir_sessao` usa `cycle_key`, que preserva o conteúdo da sessão. Sem a remoção ali,
quem saísse por expiração e entrasse de novo herdaria a marca do acesso anterior, e a US2-3 falharia.
Abrir a tela da pendência também conta porque o objetivo do redirecionamento (a pessoa viu a
pendência) já foi atingido: sem isso, quem chegasse pela ação do cartão seria levado de volta à mesma
tela ao abrir a lista. Isso não contraria a FR-9323, que fala de **outros** destinos.

**Alternativas**: gravar o instante do redirecionamento no banco. Descartada: navegação não é dado
normativo, e a spec diz que o redirecionamento não entra na trilha.

## D-003 O redirecionamento mora na view de "Minhas inscrições", e só no GET dela

**Decisão**: a view `inscricoes` lê as ações que já monta, e, havendo pendência e sem a marca da
D-002, grava a marca e responde 302 para `portal:identificacao` da pendência escolhida pela D-001. O
`?todas=1` grava a marca e não redireciona.

**Por quê**: a FR-9323 restringe o desvio a essa abertura. Um middleware alcançaria todos os destinos
e exigiria lista de exceções. Na view, as ações já estão calculadas, e o redirecionamento não custa
consulta a mais.

## D-004 O motivo é texto do template, e o vocabulário é cobrado por teste

**Decisão**: o motivo (FR-9300) é uma frase fixa no template da tela da pendência e no bloco do topo
da lista. Um teste novo varre os textos que o candidato lê no caso — tela da pendência, lista,
comprovante e acompanhamento — e recusa "coincid", "duplic", "outra pessoa", "fraude" e
"irregular" (UX-1161), além de Perfil, protocolo e e-mail da outra identidade (FR-9301, SC-3172).

**Por quê**: a frase não varia por Edital. A instrução do Edital continua dizendo só qual documento
enviar (FR-9306), e por isso desce para dentro do bloco, abaixo do motivo.

## D-005 O destaque reusa a moldura de "pede ação" que o portal já tem

**Decisão**: o bloco de ação da tela da pendência e o bloco do topo da lista usam uma classe nova,
`acao-da-pessoa`, com o fundo e a borda de atenção (`--amarelo-fundo`, `--amarelo`), os mesmos do
selo `atencao` e do `cartao-do-documento.destaque` da convocação. O título do bloco começa com a
marca `➜`, como o selo, para que o estado não dependa só de cor (UX-1160). Os estados sem pendência
usam `situacao-da-identificacao`, com borda neutra.

**Por quê**: a convenção do portal já está escrita no CSS ("o registrado é verde; o que pede a
pessoa, de atenção; o resto, neutro"). Inventar outra cor criaria um quarto estado sem nome.

**Alternativas**: reusar `.aviso`. Descartada: hoje `.aviso` marca também o caso dissolvido e o
documento reaproveitado, que não pedem nada, e é justamente essa mistura que a FR-9311 corrige.

## D-006 O cancelamento é um link para a tela de consequências da 190, com a mesma admissão

**Decisão**: a view da pendência chama `_oferta_de_cancelamento` (a mesma da conferência, sobre
`cancelamento.admissao`), sem versão: a admissão lê a vigente, como o comando. A versão aceita no
envio não vê a Retificação que muda o período (revisão do PR #610) e, quando `pode`, mostra a seção "Se você não quer esta inscrição" com o
link `portal:cancelar-inscricao`, na classe `acao-de-cancelar` da `190`. Quando não pode, a seção
não existe (FR-9332).

**Por quê**: a FR-9333 exige o fluxo da `190` sem passo a mais. O link leva à tela de consequências,
e o comando confere a janela de novo, sob trava.

## D-007 Máscara e calendário num arquivo só, `data.js`, ativados por atributo

**Decisão**: `portal/static/portal/data.js` age sobre `input[data-data]`. A máscara roda em todo
campo com o atributo; o calendário, só quando ele também tem `data-calendario`. Os limites vêm do
servidor em `data-minima` e `data-maxima` (ISO), calculados na data de Brasília pela mesma regra de
`ler_data_de_nascimento`. O script cria o botão e o `<dialog>`; sem script, nada disso existe e o
campo é o de hoje (FR-9348).

**Por quê**:
- **Limites do servidor**: o relógio do aparelho pode estar errado, e "hoje" em UTC erraria entre
  21h e meia-noite (o mesmo motivo do `hoje` em `ler_data_de_nascimento`).
- **`<dialog>` com `showModal`**: dá foco preso, `Esc` e fundo inerte sem código próprio, e a CSP
  não o recusa. O estilo vai para `portal.css`; o script não escreve `style`.
- **O calendário começa pela década**: com 121 anos possíveis, a grade de anos inteira não cabe em
  375 px. Década, ano, mês e dia são quatro escolhas, dentro do teto de seis da SC-3174.
- **A máscara recalcula a partir dos dígitos**, como `telefone.js`, mas mantém o cursor depois do
  mesmo número de dígitos (UX-1163). Apagar uma barra apaga o dígito anterior: sem isso, a barra
  voltaria e o cursor ficaria preso.
- **Valor colado ou preenchido**: `aaaa-mm-dd` e `d/m/aaaa` viram `dd/mm/aaaa` antes da máscara
  (FR-9342). O servidor aceita os dois formatos de qualquer jeito.

**Alternativas**: `type="date"`. Descartada pela UX-1000 da `180`. Uma biblioteca de calendário.
Descartada: o portal não tem dependência de front-end além do htmx, e nenhuma das conhecidas começa
pelo ano sem configuração equivalente ao componente inteiro.

## D-008 Sem conferência da data no navegador além dos limites do calendário

**Decisão**: o script não valida a data digitada. A recusa continua sendo a do servidor (FR-9347).

**Por quê**: a recusa do servidor já diz o que conferir e mantém o resto do formulário (FR-8307 da
`180`). Uma segunda conferência no navegador teria de repetir as cinco mensagens e o teto de idade, e
divergiria na primeira mudança.
