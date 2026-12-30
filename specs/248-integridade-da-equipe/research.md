# Research: Integridade da equipe

## D-001 — A avaliação parada é uma dimensão nova, e não uma mudança na cobertura

A cobertura (`atribuidas >= previstas`) conta a Atribuição de quem saiu. Havia dois caminhos:

| Caminho | O que acontece |
|---|---|
| Deixar de contá-la na cobertura | As paradas viram "sem avaliador" sozinhas. Mas a Atribuição antiga continua ativa: distribuída a inscrição e realocada a pessoa, haveria dois avaliadores onde o Edital pede um |
| **Contá-la à parte** | A cobertura não muda, e o excesso continua recusado. Quem conduz retira as paradas, com a conferência que já existe, e só então elas voltam a "sem avaliador" |

Escolhido o segundo. Retirar é ato de quem conduz, com autoria e trilha; o sistema não redistribui.

## D-002 — Retirar e distribuir continuam dois atos

Um gesto único de substituição ("Daniela no lugar de Rui") está no protótipo da página da equipe, e espera aprovação. Ele precisa tratar impedimento, exposição a parecer (165) e conflito de agenda (179) na mesma transação. Aqui, os dois comandos que já existem bastam para nada ficar preso.

## D-003 — A recusa de quem não tem conta mora na porta da tela, e olha o seletor

O estudo de identidade de 30/10 já propunha exigir o primeiro acesso, porque o texto livre "mantém o problema do fantasma". A `225` ficou no aviso. A auditoria mostrou que o aviso não basta: depois de incluído, o fantasma é igual ao verdadeiro.

- **Com o seletor ligado** (desenvolvimento e homologação), a identidade é texto livre por desenho, e recusá-la impediria os cenários de treinamento.
- **O comando não recusa.** O `seed_demo` e os cenários o chamam com identidades de demonstração. A porta da tela é a única que recebe texto de gente, e ela confere de novo na confirmação.

## D-004 — Sem comando de inventário

O pedido previa identificar os registros afetados. Como tudo aqui é derivado do que está gravado, os casos antigos aparecem nas telas no primeiro acesso depois da atualização. Um comando repetiria a leitura e pediria terminal.

## D-005 — A situação de acesso não muda quem conduz

`quem_conduz` (227) tira só a pessoa suspensa. Estendê-la a quem não tem vínculo com a unidade mudaria a condução de Processos em curso, e depende da política de acesso, que o usuário reservou para aprovação própria. Aqui, a falta de acesso só se mostra.
