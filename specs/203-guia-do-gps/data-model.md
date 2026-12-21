# Modelo de dados: Guia do GPS

**Nada vai ao banco.** Nenhuma tabela, nenhuma migration, nenhum modelo (FR-10700, FR-10726, R-001). As
entidades abaixo são as que `guia/catalogo.py` lê do arquivo versionado, em memória, como
`novidades/catalogo.py` lê as notas.

## Tutorial

| Campo | Obrigatório | Regra | Requisito |
|---|---|---|---|
| `id` | sim | minúsculo com hífens; único no arquivo; **nunca reaproveitado** depois de retirado | FR-10701, FR-10725 |
| `titulo` | sim | a tarefa, pelo verbo de quem a pratica; até 80 caracteres | FR-10701, FR-10741 |
| `resumo` | sim | quando a tarefa se faz; até 300 caracteres | FR-10701, FR-10741 |
| `papeis` | sim | um ou mais, do vocabulário (R-003) | FR-10702 |
| `cenario` | sim | código do catálogo de treinamento (`C01`…) | FR-10703 |
| `passo` | sim | de um a dez passos, na ordem | FR-10704 |
| `specs` | sim | as specs que entregaram as telas citadas; não aparecem na página | FR-10701 |
| `antes` | não | Antes de começar | FR-10705 |
| `depois` | não | Depois, e quem age em seguida | FR-10705 |
| `palavras_de_busca` | não | até cinco, cada uma até 40 caracteres | FR-10705, FR-10721 |
| `documentacao` | não | âncora da Documentação do Sistema, sem `#` | FR-10705, FR-10713 |
| `requer_configuracao` | não | uma ou mais configurações; basta uma desligada para o tutorial sumir no ambiente | FR-10714, FR-10715 |

Campo fora desta tabela é recusado na leitura (FR-10707) — e é por isso que não há campo de imagem
(FR-10709). **Quem redigiu não é campo**: o nome de uma pessoa da equipe não precisa morar no arquivo
da release; a descrição do PR o diz (FR-10742).

**Disponível no ambiente**: nenhuma configuração de `requer_configuracao` desligada (falsa ou vazia).
Só o tutorial disponível aparece na página, na busca, no filtro, na contagem do filtro, na ajuda
contextual e no predicado da entrada da barra (FR-10714, FR-10720).

## Passo

| Campo | Obrigatório | Regra | Requisito |
|---|---|---|---|
| `texto` | sim | o que fazer, até 400 caracteres; os rótulos entre « » | FR-10704, FR-10706 |
| `tela` | sim | nome de rota da gestão (`interface:…`) | FR-10704, FR-10710 |
| `papeis` | não | subconjunto dos papéis do tutorial; ausente = todos | FR-10704 |
| `parametros` | não | tabela de textos com o que distingue a tela numa rota de várias (`etapa = "cronograma"`); a ajuda contextual e a conferência os usam | FR-10704, FR-10730 |

**Rótulo citado**: cada trecho entre « » do `texto`. Não é campo: é extraído (`D-002`, R-002). Rótulo
vazio, « » sem fechamento, ou rótulo com algarismo (FR-10706, *Edge Cases*: número não entra na marca)
são recusados na leitura.

## Papel (existente)

Chave de `acessos.catalogo()` ou de uma das quatro bases de `responsaveis` (R-003). O nome mostrado vem
da fonte. Nenhum papel é criado pelo Guia.

## Cenário de treinamento (existente, `134`)

Lido de `treinamento.catalogo` pelo código. Na página, "Pratique no cenário ‹código› — ‹nome›", sem link
(FR-10723).

## Relações

```text
Tutorial 1 ── n Passo
Tutorial n ── n Papel          (papeis)
Passo    n ── n Papel          (papeis do passo ⊆ papeis do tutorial)
Tutorial n ── 1 Cenário        (cenario)
Passo    n ── 1 Rota da gestão (tela)
Rota     1 ── 0..3 Tutorial    (a linha da ajuda contextual, na ordem do arquivo)
```
