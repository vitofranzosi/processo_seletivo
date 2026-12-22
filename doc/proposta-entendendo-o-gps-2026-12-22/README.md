# Proposta: "Entendendo o GPS", a porta de entrada da Documentação

*22/12/2026, sobre a `main` em `97c7b486`. Fase 1: proposta visual e pedagógica, para validação. Nada
aqui muda regra do GPS, tela, rota, permissão nem a Documentação publicada.*

**Para ver:** abra [`entendendo-o-gps-autocontido.html`](entendendo-o-gps-autocontido.html) no navegador.
É um arquivo só, e pode ser mandado a quem vai validar. A fonte é
[`prototipo/index.html`](prototipo/index.html), que usa a folha e o roteador de verdade da Documentação.
A conferência de cada afirmação contra o código está em [`validacao.md`](validacao.md).

## O pedido

Uma seção introdutória que venha **antes** de qualquer manual de funcionalidade e responda, para um
servidor que nunca usou o GPS: o que fazer, quando, quem faz e por quê. Três partes — quem faz o quê, a
jornada completa em raias, os conceitos encadeados —, mais o que varia de um Edital para outro.

## O que a investigação achou

### 1. O conteúdo já existe; o que falta é a ordem e o cruzamento

A Documentação do Sistema (`docs/visao-sistema/`, servida na gestão desde a `105`) tem 27 páginas em
quatro grupos, e o que o pedido descreve está nela, em pedaços:

| O que o pedido quer | Onde está hoje | O que falta |
|---|---|---|
| Papéis e responsabilidades | Uma tabela em *Início* ("Quem usa o GPS, e para quê") e a página *Quem pode fazer o quê*, a 19ª do índice, no grupo Consultar | A página é escrita por permissão (`edital:elaborar`, 403 ou 404). Não diz, por papel, quando ele atua, de quem recebe e para quem entrega |
| Jornada de ponta a ponta | "O ciclo de vida de um Edital", em *Início*: quatro fases, com as caixas de cada uma | Quem age é só uma legenda no título da fase. **Nenhum diagrama cruza papel e momento** |
| Conceitos encadeados | *Comece por aqui* (quatro passos), "Conceitos fundamentais" (14 cartões), *Antes de começar*, *Como as peças se encaixam*, Glossário | O encadeamento existe por estrutura (o que é do Edital, o que é do Perfil), e não por tempo: o que cada passo recebe e entrega |
| Configurações diferentes | *Exemplos de configuração*: nove receitas, no grupo Aprender a operar | São receitas de configurar. Falta a leitura de quem só quer saber o que muda no trabalho de cada um |

A organização é por assunto. Quem chega sem contexto encontra a resposta, mas precisa saber o que
procurar.

### 2. A resposta "quem faz o quê" já existe dentro do GPS, para um Edital em curso

O Centro de Controle tem oito fases, com nome e pergunta (`interface/conceitos.py`), e o bloco "Quem faz
o quê neste Edital" (`161`). Minhas atividades cobra cada pessoa pelas suas responsabilidades (`196`,
`200`). A Revisão desenha "Como este Edital vai andar" (`199`). O que não existe é a versão geral, de
aprendizagem, que prepara a pessoa para ler essas telas.

Consequência para o desenho: **a introdução usa as mesmas oito fases e os mesmos nomes de
responsabilidade** que o GPS já mostra ("Quem conduz a seleção", "Os avaliadores alocados", "Quem
publica resultado"). Quem lê a Documentação e abre o Centro reconhece o mapa.

### 3. A Documentação e a interface divergem em três pontos

- **As fases.** A Documentação conta quatro ("Preparar e publicar a norma", "Receber as inscrições",
  "Avaliar e decidir", "Convocar e concluir"). O Centro mostra oito, em três grupos. O protótipo adota
  as oito.
- **Os nomes dos atos, só na entrada.** Desde a decisão de hoje
  (`doc/decisao-um-nome-para-cada-ato-2026-12-22.md`, #679), a gestão diz "Classificar a lista",
  "Definir até onde se chama" e "Definir quem ocupa cada vaga", e o #686 já levou esses nomes às
  páginas de referência da Documentação. Ficaram para trás justamente os dois trechos de *Início* que
  esta proposta absorve: o ciclo ainda diz "Ordenar", "Cortar" e "Apurar vagas", e os cartões, "Ato de
  ordenação". O protótipo usa o nome da tela e mostra o termo do GPS como "no GPS: …".
- **Dois trechos defasados em *Quem pode fazer o quê*.** A tabela de papéis não traz as permissões dos
  comunicados (`192`) nem a de suspender inscrições (`194`); e o texto diz que instruir recurso "exige
  dois papéis", o que deixou de valer com a tela da `197`. São registros: corrigi-los é da fase 2.

### 4. Três coisas que o pedido presume e o GPS faz diferente

- **"Homologador" não homologa inscrições nem resultado.** Homologa o Edital e a Retificação. A
  "Homologação das inscrições" é uma publicação, do Publicador. Não há ato de homologar o resultado
  final.
- **Presidente e avaliador não são papéis.** São vínculos com a comissão de um Processo. A página de
  papéis abre com essa distinção, porque é ela que explica quase todo "por que não consigo abrir?".
- **A jornada não é uma reta depois da classificação.** A divulgação do resultado e a definição das
  vagas correm em paralelo; o definitivo não é pré-requisito da convocação. E não há "tipo de processo":
  sorteio, títulos e várias Etapas saem da mesma estrutura.

## A reorganização proposta

O grupo **Entender** passa a se chamar **Entendendo o GPS** e ganha a ordem do pedido: primeiro o
certame, depois a responsabilidade de cada um, e só então as ferramentas.

| # | Página | Situação | De onde vem |
|---|---|---|---|
| 1 | Comece por aqui | Reescrita, curta | A porta: três perguntas e a tabela "onde procurar cada tipo de ajuda" |
| 2 | **Quem faz o quê** | Nova | Absorve "Quem usa o GPS" de *Início*. A página de permissões continua em Consultar, como referência |
| 3 | **A jornada de um processo seletivo** | Nova | Absorve "O ciclo de vida de um Edital" de *Início* |
| 4 | Os conceitos, na ordem em que aparecem | Reescrita | Funde os quatro passos de *Comece por aqui* com os 14 cartões de *Início* |
| 5 | **O que muda de um Edital para outro** | Nova, curta | Porta para *Exemplos de configuração*, que fica onde está |
| 6 | Antes de começar | Sem mudança | — |
| 7 | Como as peças se encaixam | Sem mudança | Passa a ser o aprofundamento |

Os grupos **Aprender a operar**, **Consultar** e **Estado do produto** não mudam. *Início* continua
existindo, mais curta: a visão do produto, os princípios e o estado.

**O que liga a introdução ao resto.** Cada página nova termina em "Agora, a sua parte", com três
saídas: a página seguinte, a tela do GPS em que aquilo acontece (Minhas atividades, o Centro de
Controle, a Revisão) e o Guia do GPS, quando houver tutorial. É a separação que a decisão 5 de 17/12 já
fixou — documentação conceitual, tutorial e ajuda da tela —, com a introdução no primeiro lugar.

### O que a implementação precisa respeitar

- **Nenhuma âncora some.** As Novidades e o Guia citam âncoras da Documentação, e a suíte as confere
  (`tests/novidades/test_catalogo.py`, `tests/guia/conferencia.py`). As seções movidas mantêm o `id`.
- **Sem `style=""` nem `<style>`.** A Documentação é servida sob a política de conteúdo da gestão. O
  protótipo já foi escrito assim: a folha nova é `prototipo/entendendo.css`, que vira um bloco de
  `assets/style.css`, e os diagramas são SVG com classes.
- **Os diagramas são gerados** (`prototipo/raias.py`), e não desenhados à mão: cada passo é uma linha,
  com o arquivo do código que confirma quem o pratica.
- **As frases dos atos são lidas do código** (`prototipo/atos.py`), pela árvore sintática de
  `interface/conceitos.py`, sem importar o Django.
- **O CHANGELOG da Documentação** e a linha de proveniência de *Início*.

## O que o protótipo mostra

| Página | O que traz |
|---|---|
| Comece por aqui | As três perguntas, a ideia dos atos e a tabela dos lugares de ajuda |
| Quem faz o quê | Papel × vínculo × tarefa; permissão × responsabilidade; 11 fichas (responsabilidade, quando atua nas oito fases, o que faz, recebe de, entrega para); os papéis de apoio; as duas regras que olham para a pessoa |
| A jornada | A matriz quem × fase; três diagramas de raias (Abertura, Seleção, Ocupação), cada um com o mesmo fluxo em texto; o que ficou de fora, com link |
| Os conceitos | Onze elos, cada um com "precisa de", "quem pratica", "entrega" e um exemplo que atravessa a página; os onze atos, um a um, com as frases do GPS; seis palavras que enganam |
| O que muda | O que é igual em todo Edital × o que o Edital decide; quatro desenhos (sorteio, títulos, várias Etapas com nota, eliminatórias e classificatórias), cada um com o modelo do GPS correspondente |

Conferido no navegador em tela larga, a 375 px e no tema escuro, sem erro no console e sem rolagem
lateral da página (as tabelas largas e os diagramas rolam dentro da própria moldura).

**A explicação de cada ato** (acrescentada em 22/12, a pedido do usuário). A primeira versão do
protótipo usava os nomes do #679, mas trazia pouco do que aquele PR explica. Entraram:

| Do #679 | No protótipo, agora |
|---|---|
| O que cada ato faz, por que existe e o que acontece ao confirmar | A seção "Os atos, um a um", na página de conceitos: onze atos, em seis grupos. As três frases de cada um são **lidas de `interface/conceitos.py`** por `prototipo/atos.py`, e não redigidas de novo |
| Os três atos do sorteio | Além das fichas, entraram na corrente: o elo da classificação mostra os dois caminhos, pelas notas e por sorteio |
| A recomendação de esperar o prazo de recurso antes de definir até onde se chama | No elo das vagas, na ficha do ato e no destaque da jornada |
| A mensagem de convocação | Em "Seis palavras que enganam": é dela que o prazo se conta, quando o Edital manda convocar por mensagem |

Ficaram de fora, de propósito, os atos que só alguns Editais têm: o aviso do passo, a agenda da Etapa,
a vaga não preenchida. Eles estão em `CONCEITOS` e entram com uma linha em `atos.py`.

**O que o protótipo não é.** Não é a redação final: o tom precisa da leitura da equipe, como no Guia.
E os três diagramas mostram o caminho comum, de propósito; as exceções estão numa tabela, com link.

## Decisões que são do usuário

1. **Onde a introdução mora.** Proposta: dentro da Documentação do Sistema, como primeiro grupo.
   Alternativa: uma página própria da gestão, o que pediria spec, rota e item na barra.
2. **Raias por responsabilidade ou por papel concedido.** O protótipo usa a responsabilidade ("Quem
   conduz a seleção: presidência da comissão ou Gestor"), como Minhas atividades. Por papel, a raia do
   Gestor cobriria quase toda a seleção, e a da presidência não existiria.
3. **Fundir ou manter *Comece por aqui*.** O protótipo funde os quatro passos na página de conceitos.
   Manter as duas é possível, com mais sobreposição.
4. **As frases dos atos: copiadas do código, ou geradas dele a cada mudança.** O protótipo as lê de
   `interface/conceitos.py`. Na Documentação publicada, isso pede uma escolha: gerar a seção por
   roteiro, como aqui, ou copiá-la e ter um teste que acuse a divergência. Sem uma das duas, a
   Documentação volta a dizer um nome que a tela deixou de dizer.
5. **O exemplo.** O protótipo reusa o Edital 12/2026 da Documentação. Os cenários de treinamento (C01 a
   C23) seriam a alternativa, com a vantagem de a pessoa poder praticar no mesmo certame.
6. **Quem lê o tom.** A curadoria do Guia tem a regra (quem redige é da equipe; outra pessoa lê). A
   Documentação não tem regra escrita.

## O que seria a fase 2

Levar as quatro páginas para `docs/visao-sistema/index.html`, mover as seções absorvidas mantendo os
ids, acrescentar a folha a `style.css`, corrigir os dois trechos defasados da seção 3 e registrar no
CHANGELOG. Não toca `backend/` além do que a suíte da Documentação já confere.
