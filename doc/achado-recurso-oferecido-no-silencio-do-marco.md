# Achado — o marco que "não declara nada sobre recurso" oferece recurso sem prazo

Encontrado em 22/12/2026, a pedido do usuário, depois que um Edital por sorteio configurado com a
terceira opção de recurso ofereceu a interposição na área do candidato. Medido sobre a `main` em
`57434538`.

> **Não é defeito de código: é o comportamento que a `018` especifica** (D-004, FR-028), fixado por
> teste. O defeito é de produto — a opção é o padrão da tela, o rótulo sugere o contrário do efeito,
> e nada avisa quem publica.
>
> **Decisão do usuário, em 22/12/2026:** o sistema não está em produção — só existe o ambiente de
> homologação —, e portanto **não há acervo a preservar**. Ele pediu que o achado fosse registrado e
> que uma sessão própria simplifique a escolha e resolva o que este registro lista. A forma da
> correção é dessa sessão, por spec; este documento é a evidência.

## O que se observou

O cartão de cada marco, no passo Classificação do assistente, tem um bloco recolhido "Recurso contra
o resultado" (`interface/templates/interface/_marco.html`), com três rádios:

| Rótulo na tela | O que grava em `appealWindow` | O que o sistema faz |
|---|---|---|
| Admite recurso, no prazo abaixo | `{"admits": true, "durationDays": N, "unit": "DIAS_CORRIDOS"}` | calcula, exibe e aplica o prazo, contado da divulgação do resultado |
| Não admite recurso por esta via | `{"admits": false, …}` | não oferece a ação e recusa a interposição, nomeando a norma |
| Não declarar nada sobre recurso | `null` | não exibe prazo e **aceita** a interposição enquanto o resultado for o vigente |

**O padrão é a terceira.** O bloco nasce fechado, com o resumo "nada declarado": quem não o abre
publica em silêncio. A diferença entre calar e negar está escrita só em `span.oculto` — para leitor de
tela — e na ajuda recolhida "Como preencher estes campos", com a frase *"o silêncio devolve a
tempestividade ao juízo de admissibilidade motivado"*.

## De onde a terceira opção veio

Da `018`, D-004: *"não declarada → o sistema não inventa prazo; a interposição permanece possível e a
tempestividade é matéria de admissibilidade humana motivada"*. As razões eram três, e as três são
de leitura, e não de escolha:

- os Editais publicados antes do degrau 8 do conteúdo não tinham o campo, e a ausência precisava de
  um significado declarado (FR-029);
- sem norma publicada, o sistema não calcula nem aplica prazo — recusar por intempestividade
  restringe direito (FR-028, FR-034);
- a janela foi a última fatia da `018` (S8), e o silêncio era a degradação prevista sem ela.

O estado virou opção de formulário quando a caixa de marcação foi trocada por três rádios, para que
a negativa fosse alcançável (`interface/forms.py`, `_janela_recursal`).

## A reprodução

Um Edital com marco `POR_SORTEIO` (`tests/fixtures/sorteio.py`), publicado três vezes pelo caminho
real — uma por opção —, com relação congelada, sorteio constituído e resultado preliminar publicado.
O teste era descartável e foi apagado; a tabela é o que ele imprimiu.

| | Admite (2 dias) | Não admite | Não declarar |
|---|---|---|---|
| Aviso ao publicar o Edital | "Prazos de recurso a conferir" | o mesmo, com "não cabe recurso" | nenhum |
| Cronograma | nada é gerado; o prazo conta da divulgação | nada | nada |
| PDF do Edital | *"Como recorrer? Contra o resultado de “Sorteio público”: no prazo de 2 (dois) dias corridos, contados da divulgação desse resultado."* | *"Não caberá recurso contra o resultado de “Sorteio público”."* | nenhuma palavra; a seção nem aparece |
| Página pública, depois do resultado | "recurso até 24/12/2026 às 23h59" | nada | nada |
| Área do candidato | "pode recorrer até…" e "Recorrer de um resultado" | sem ação | "Recorrer de um resultado", sem prazo |
| Formulário de recurso | abre; depois do prazo, `appeal_window_closed` | redireciona; o envio direto recebe `appeal_not_provided` | abre sempre |
| Interposição 400 dias depois | recusada | recusada | **aceita** |
| Interposição contra o resultado definitivo | não reproduzida | recusada | **aceita** |
| Fila da comissão | "Dentro do prazo" | vazia | "Sem prazo computável" |
| Publicar o definitivo | impedido enquanto há recurso pendente | exige a declaração escrita de que "o prazo se encerrou" | exige a mesma declaração; impedido enquanto há recurso pendente |
| Encerrar o Edital | impedido por recurso pendente | livre | adverte: "recursos continuam podendo ser interpostos depois do encerramento" |

O julgamento e as publicações que decorrem dele não foram reproduzidos. Pelo código, o caminho é o
mesmo em "admite" e no silêncio; no silêncio, a tempestividade é decidida à mão, no ato de
admissibilidade.

## O que está errado

1. **O rótulo sugere neutralidade, e o efeito é o mais permissivo dos três.** Quem lê "não declarar
   nada" entende "não haverá recurso"; o sistema entende "cabe, sem prazo" — contra o preliminar,
   contra o definitivo e depois do encerramento.
2. **É o padrão, dentro de um bloco fechado, e a publicação não avisa.** A conferência de recurso
   (`editais/domain/validation.py`, `_conferencia_do_recurso`) só fala quando algum marco declara.
3. **O Edital publicado e o sistema divergem.** O documento não diz uma palavra sobre recurso, e o
   portal oferece o botão.
4. **Não há volta para a negativa.** Publicado em silêncio, a Retificação só concede prazo; "não
   admite" é recusado (`publicacoes/domain/changes.py`, `RAZAO_DA_JANELA_QUE_NASCE`; `048`, D-003).
5. **Um modelo de referência já caiu nisso.** `bolsista-por-carta-e-entrevista` v1 é descrito no
   registro da revisão como "sem fase de recurso" e traz o marco com `appealWindow: null`: todo
   Edital derivado dele oferece recurso sem prazo. A conferir contra o Edital de origem (047/2025).
6. **Menor:** em "não admite", publicar o definitivo exige declarar que "o prazo se encerrou" — sobre
   um prazo que o Edital negou (`divulgacao/domain/publicabilidade.py`, `DECLARACAO_EXIGIDA`).

**A forma da seleção não decide a resposta.** Dos três modelos de referência por sorteio, dois
admitem recurso (2 e 3 dias) e um, a chamada pública, não admite. É por isso que a escolha precisa
ser explícita, e não presumida pelo sorteio.

## O que a correção teria de decidir

Não foi encontrado caso de uso legítimo para a terceira opção em Edital novo. A recomendação da
auditoria é **duas opções, obrigatórias e sem padrão** — cabe, em N dias; ou não cabe pelo sistema —,
com a publicação recusando o marco que cala, como já recusa o empate do corte sem declaração.

Com a decisão de 22/12 (sem acervo a preservar), a spec ainda tem de responder:

- se o estado `null` sai também da leitura (interposição, portal, definitiva, encerramento,
  Retificação), ou fica só como defesa contra conteúdo malformado;
- o que fazer com os Editais de homologação e de demonstração publicados em silêncio (`seed_demo`,
  cenários de treinamento, bancos da validação);
- o modelo do bolsista: versão lançada não se edita — é `v2`;
- a declaração do item 6, que deixa de fazer sentido quando o marco nega o recurso;
- as fixtures da suíte que publicam marco sem `appealWindow`, que quebram em bloco no dia em que a
  publicação passar a recusá-lo;
- os requisitos da `018` (FR-028, FR-029, FR-034) e da `048` (a janela que nasce por Retificação)
  que a regra nova supera, e os testes que os fixam (`tests/integration/recursos/test_janela.py`,
  `tests/interface/test_janela_no_assistente.py`).

## O que a `209` fez deste achado

Resolvido pela spec [`209`](../specs/209-recurso-do-marco-em-duas-respostas/spec.md), em 22/12/2026. Item a
item, na ordem de *O que está errado*:

| Item | O que passou a valer |
|---|---|
| 1 — o rótulo neutro com o efeito mais permissivo | a terceira opção saiu; as duas que ficaram dizem a consequência no próprio rótulo |
| 2 — o padrão, num bloco fechado, sem aviso | a pergunta fica à vista, sem resposta marcada, e o Edital não publica sem ela; o impeditivo nomeia o marco |
| 3 — o documento e o sistema divergem | o marco sem resposta é lido como "não cabe pelo sistema": o Edital que não fala de recurso não oferece o botão |
| 4 — não há volta para a negativa | a Retificação declara qualquer das duas respostas onde o Edital calava |
| 5 — o modelo do bolsista | versão 2, com "não cabe"; a aprovação é do usuário, no merge |
| 6 — a declaração de que "o prazo se encerrou" | deixou de existir, para todo marco |

A matriz deste documento virou teste permanente, com as duas colunas que restaram:
`backend/tests/integration/recursos/test_matriz_do_recurso_por_sorteio.py`.

**O que não foi feito, e por quê.** Os Editais de homologação publicados em silêncio não foram migrados:
publicação não se reescreve. Eles deixam de receber recurso novo, e a próxima Retificação de cada um tem de
declarar a resposta.

**Uma pergunta que ficou, fora do escopo da `209`.** A página pública do resultado diz o prazo quando cabe
recurso, e não diz nada quando o Edital declara que não cabe — a frase "não cabe recurso" só está no
documento do Edital. Quando o comentário daquele template foi escrito, calar era o certo: o Edital podia
nunca ter dito nada. Hoje todo Edital diz. Dizer também na página do resultado é decisão de produto, e não
foi tomada.

## Onde ler

- `backend/processo_seletivo/recursos/domain/janela.py` — os três estados e o que cada um responde
- `backend/processo_seletivo/recursos/application/interpor.py` — `_janela`, `_no_prazo`,
  `objetos_recorriveis`, `situacao_do_prazo`
- `backend/processo_seletivo/publicacoes/infrastructure/pdf.py` — `frase_do_recurso`
- `backend/processo_seletivo/processos/application/pendencias_do_edital.py` —
  `PRAZO_RECURSAL_NAO_DECLARADO`
- `specs/018-recursos-e-superacao-de-resultados/spec.md` — D-004 e FR-020 a FR-034, FR-113
