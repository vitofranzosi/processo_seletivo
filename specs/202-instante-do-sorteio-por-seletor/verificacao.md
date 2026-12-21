# Verificação: O instante do sorteio por data e hora

Feita em 21/12/2026, na worktree `sorteio-data-ux-d4face`, com um banco próprio (`ps_202_demo`:
`migrate`, `semear_unidades` e `seed_demo`) e o `runserver` na porta 8202, no painel do navegador do
app. Ator: `ana.elaboradora` (Elaborador), no Edital 76/2027, em elaboração.

## Roteiro do quickstart

| Passo | O que se viu |
|---|---|
| 1. A etapa Classificação, "Método do sorteio comum" | "Quando a ocorrência acontece" é um seletor de data e hora nativo ("dd/mm/aaaa, --:--"), sem exemplo RFC 3339; a ajuda acessível diz "A data e a hora da extração, no horário de Brasília". Acima dele, a escolha do Evento. |
| 2. Preencher o método e informar 06/02/2027 19:00 | Nenhum caractere de formato digitado. |
| 3. "Conferir na Caixa" antes de gravar | "Concurso 6200: ainda não realizado […] e a data declarada, 06/02/2027, 49 dia(s) depois." A data do campo chegou à conferência, que antes a descartaria por estar sem fuso. |
| 4. Salvar rascunho e reabrir | O rascunho grava `2027-02-06T19:00:00-03:00` (lido no banco). O campo volta com 06/02/2027 19:00 e o oculto com o texto gravado. |
| 5. Apagar o instante e salvar | Recusa: "O método do sorteio não declara o instante publicado em que a ocorrência acontece. Em «Quando a ocorrência acontece», informe a data e a hora da extração ou escolha o Evento do Cronograma que a marca. […]" O digitado foi preservado. |
| 6. A 375 px | Sem rolagem horizontal (`scrollWidth` 375); escolha do Evento e campo com a mesma largura, um sobre o outro. |

## Achados durante a verificação, corrigidos

**O texto da opção.** A primeira opção da escolha do Evento, "Outro instante, informado no campo de data e hora", saía
cortada em 1280 px e em 375 px ("…informado no camp"). Passou a "Outro instante, informado abaixo",
que cabe nas duas larguras — o campo fica logo abaixo da escolha em toda largura. A UX-2201 foi reescrita para pedir que o
texto caiba.

**O `{% with %}` nos templates.** A primeira versão calculava "o instante é de um Evento?" uma vez,
num `{% with %}`. Sete guardiões que desenham `_marco.html` sem `eventos_do_sorteio` no contexto
(`test_acessibilidade_da_classificacao.py`, `test_hardening_pos_auditoria.py`,
`test_campos_que_a_escolha_governa.py`) falharam: o `{% with %}` avalia o argumento do filtro e
lança `VariableDoesNotExist`, e o `{% if %}` de antes engolia a falta. Voltou a ser `{% if %}`,
repetido no valor do campo e no oculto.

## Suíte

`make test-pg` contra PostgreSQL, 4 workers, sobre `tests/interface`, `tests/unit/editais`,
`tests/unit/interface`, `tests/integration/editais`, `tests/integration/sorteios` e os guardiões
de citação e do README — o resultado final está no fim deste arquivo.

## Não verificado no navegador

- O método próprio do marco: o Edital 76/2027 do `seed_demo` não tem marco por sorteio. É o mesmo
  trecho de template e a mesma leitura do formulário, e os testes de interface cobrem o marco
  (`test_o_metodo_do_marco_grava_…`, `test_o_metodo_do_marco_tambem_mostra_e_preserva`,
  `test_o_botao_envia_o_evento_escolhido`).
- A escolha por Evento na conferência: coberta por `test_conferir_considera_o_evento_…`.

**Resultado final**: 9602 passando, 3 pulados, nenhuma falha (221s). Antes da correção do
`{% with %}`, a mesma rodada dera 7 falhas, todas da causa descrita acima. `ruff check` e
`ruff format --check` limpos. A suíte inteira não foi rodada localmente: o CI a roda em três fatias.
