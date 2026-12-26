# Contrato: as recusas

A regra (`D-002`) devolve um de três alcances; a porta (`D-009`) traduz cada um, nesta ordem, antes
da view e, portanto, de qualquer conferência de estado (FR-3515, EC-4).

| Alcance do ator sobre o ato | A rota pede existência | A rota pede conteúdo |
|---|---|---|
| `NENHUM` | **404** — página "não encontrado" da gestão, idêntica à do inexistente e à de outra unidade (FR-3517, FR-3520) | **404**, idem |
| `EXISTENCIA` | a tela, reduzida onde a spec manda (FR-3509) | **403**, recusa explicada pelo ponto único (FR-3518) |
| `CONTEUDO` | a tela inteira | a tela inteira |

## A recusa explicada

Produzida por `require_authorization_base(False, bases=[base_de_permissao("ler o Edital antes da
publicação")])`. A frase sai do ponto único da `033`. Na Retificação não há recusa explicada: a
existência dela só é de quem lê o conteúdo (P-4), e os demais recebem o 404.

Ela **não** repete número, título nem situação do ato: quem a recebe já os conhece pela tela de
onde veio, e a página de recusa é a mesma para todos os atos.

## O 404 e o inventário da `033`

As duas funções que levantam `Http404` por alcance `NENHUM` — `exigir_a_leitura` e `process_view`, em
`interface/porta_do_nao_publicado.py` — têm linha em
`specs/033-navegacao-por-capacidade/inventario-das-negativas.md`, classe **recusa de autorização —
existência de ato não publicado**, com a justificativa da `D-004`.

## Respostas htmx

Os fragmentos respondem 404 a `NENHUM` e a recusa explicada, 403, a `EXISTENCIA`, como as demais
rotas. O tratamento por `HX-Retarget`, planejado em 01/11, não foi feito: quem só sabe que o Edital
existe não abre a tela da composição, e o fragmento só lhe chega por URL colada, sem htmx.
