# Rastreabilidade: o MVP de UX da Retificação (123)

Escrita com a implementação, em 26/12/2026. Caminhos relativos a `backend/tests/`:

- `rc` = `interface/test_retificar_conferencia.py`
- `vf` = `interface/test_retificar_vigencia_futura.py`
- `js` = `javascript/retificacao.test.js`
- `nv` = `navegador/test_jornada_da_retificacao.py`

O código mora em `interface/static/interface/retificacao.js` (busca, foco e contagem),
`interface/retificacao.py` (`ancora_do_caminho`, `marcar_na_proposta`), `interface/versao_base.py` e
`publicacoes/application/retificacoes.py` (`conferir_alteracoes`). O que foi cumprido de um jeito menor
está nas *Emendas na implementação* da `spec.md`.

## Requisitos funcionais

| Requisito | Prova |
|---|---|
| FR-3917 (campo ou cartão; caixa, acento, palavras) | `js`, cinco casos de `buscar` |
| FR-3918 (valor só do campo curto e nominal) | `nv` (acha «4.000» na Remuneração); número, data e texto longo, conferidos no navegador em 26/12 |
| FR-3919, FR-3920 (a partir de 2 caracteres; até 25, com contagem) | `nv` (lista, contagem, mínimo e teto) |
| FR-3921, FR-3922 (filtra, desesconde, foca, sem mouse) | `nv`, percurso só com o teclado |
| FR-3923 (Enter vai ao primeiro resultado) | `nv` |
| FR-3924 (não altera nem envia; o escondido vai) | `nv`, no celular: a Remuneração sobrevive à conferência |
| FR-3925 (sem termos equivalentes) | nenhuma lista existe no script |
| FR-3926 (respeita «Só o que eu alterei») | `nv`: com a marca, «vagas» deixa de fora os cartões não alterados |
| FR-3927 (dois estados, com palavra) | `rc`; `nv` |
| FR-3928 (a proposta é o ato que se gravaria) | `rc`, criação e edição: as mesmas Alterações vão à marca, à conferência e à gravação |
| FR-3929 (só o cartão da entidade) | `rc`: a linha do quadro acrescentada não marca o Perfil |
| FR-3930 (duas frases) | `rc`; `js`; `nv` |
| FR-3931 (filtro nos dois estados) | `nv` |
| FR-3932 (a linha do resumo leva ao campo) | `rc`; `nv` |
| FR-3933 (sem caminho normativo no HTML) | `rc` |
| FR-3934 (recusada não marca) | `rc` |
| FR-3935 (o que incorpora e quando vale) | `rc`; `vf` |
| FR-3936 (a base não muda) | as suítes da `103` e de `integration/publicacoes/`, sem mudança |
| FR-3937 (Retificar e somente leitura) | `vf`; `interface/test_acoes.py` |
| FR-3938 (detalhe e confirmações) | `rc`, quatro telas |
| FR-3939 (sem o "antes" de hoje, sem reapontar) | nada foi acrescentado além da frase |
| FR-3940 (as mesmas funções e parâmetros) | `conferir_alteracoes` é a função dos três; `rc`; `vf`; `integration/divulgacao/test_regime_da_publicacao_propria.py` e `test_validade_em_execucao.py` |
| FR-3941 (a frase da criação) | `rc`, com a recusa de guarda sozinha |
| FR-3942 (ao cartão, à coleção, ao bloco das novas, ou nada) | `rc::test_a_ancora_de_um_caminho` |
| FR-3943 (não grava) | `rc`: nenhuma Retificação nem Alteração |
| FR-3944 (criar confere de novo) | `rc::test_criar_confere_de_novo_o_que_a_conferencia_nao_viu` |
| FR-3945 (advertência fica fora) | a seção só lê a recusa, que não traz advertência |
| FR-3946 (preservação) | as suítes existentes da Retificação |
| FR-3947 (política de conteúdo; classe com regra) | `nv` (sem violação no console); guardiões de estáticos e de acessibilidade |
| FR-3948 (375 px; nomes acessíveis) | `nv` |
| FR-3949 (jornada, com percurso pelo teclado) | `nv` |
| FR-3950 (medição da segunda etapa) | `spec.md`, *A medição da segunda etapa* |

## Critérios de sucesso

| Critério | Verificação |
|---|---|
| SC-1173 (até 2 ações) | `nv`: digitar e ativar o resultado |
| SC-1174 (os quatro termos; até 25) | conferido no navegador em 26/12, no demo, no C13 e no ampliado: «vagas» deu 20 itens no maior |
| SC-1175 (três marcados, uma ação por linha) | `rc` e `nv`, com dois cartões |
| SC-1176 (duas frases) | `nv`; `js` |
| SC-1177 (a edição abre marcada) | `rc` |
| SC-1178 (nenhum "Vigente hoje"; a data) | `rc`; `vf` |
| SC-1179 (a mesma frase, zero criadas) | `rc` |
| SC-1180 (recusa o que surge no intervalo) | `rc` |
| SC-1181 (regressão, política de conteúdo, 375 px) | suítes da área; `nv` |
| SC-1182 (medição) | `spec.md`, *A medição da segunda etapa* |
