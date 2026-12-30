# Plano — A situação da pessoa no Apoio

## Três entregas

| Entrega | O que traz | O que se vê | Tamanho |
|---|---|---|---|
| **E1 — Ler uma vez** | A leitura da situação sai da página do portal para uma função que os dois usam. O objeto de leituras da D-006. O bloco vira modelo de tela próprio | Nada muda, em tela nenhuma | M |
| **E2 — O cartão** | O bloco do portal, a natureza, a ordem, o que responder, a advertência, a quem encaminhar, os dados e a confirmação de identidade | A página nova. Cobre P1-1 a P1-6 e P2-3 | M |
| **E3 — A história e as palavras** | Atos da instituição, repetições agrupadas, vocabulário e a sugestão de e-mail parecido na procura. Cobre P2-1, P2-2 e P3-1 | História e mensagens | P a M |

Cada uma num PR, empilhados na ordem. **O teste com duas pessoas do Cefor não trava as entregas** (usuário, 30/12/2026): o roteiro fica pronto, e a homologação repete as 50 ligações no sistema em execução.

## Impacto

| Onde | O que muda |
|---|---|
| `portal/views.py`, `acompanhamento` | A leitura passa a ser chamada, em vez de escrita ali. São cerca de 130 linhas |
| `portal/templates/portal/acompanhamento.html` | O bloco vira inclusão |
| `apoio/application/` | `pessoa.py` passa a usar a situação; `possibilidades.py` recebe as leituras |
| `interface/templates/interface/apoio/` e `telas/apoio.css` | O cartão novo |
| Banco, permissões, rotas, portal do candidato | **Nada** |

## Riscos

| Risco | Como se reduz |
|---|---|
| Mexer na página mais lida do portal | A E1 não muda tela: a suíte compara o HTML antes e depois, em todas as situações, e o orçamento de consultas do portal já é medido |
| O Apoio mostrar o que a pessoa não vê | O bloco é o do portal. Teste: tudo o que o cartão diz existe em leitura pública a ela |
| A leitura única devolver fato velho | Vive só durante uma abertura. Teste: duas aberturas seguidas veem a mudança |
| Etiqueta errada numa situação nova | Tabela completa, cobrada pela suíte (FR-14915) |
| Expor raça ou deficiência | FR-14923 e FR-14924, e a orientação de não dizer por telefone |
| Quem atende tomar a tela como garantia | As cinco advertências da D-005 |

## Verificação

- O cruzamento das 97 combinações de estado, feito para o PR 790, vira teste: portal e Apoio lado a lado.
- As 50 ligações, repetidas na tela real depois da E2.
- Consultas com 1, 5, 12 e 30 inscrições, com teto na suíte.
- 1366 × 768 e 375 px, teclado, e contraste das etiquetas.

## Constituição

Negar por padrão: nenhuma permissão nova. Nada se exclui e nada se grava. Uma regra só: a do portal. Nenhuma exceção pedida.
