# Decisões da 275

## D-001 — Cada documento volta sozinho

A resposta do servidor continua a ser o bloco inteiro. O htmx tira dela só o item do documento e a contagem, e por isso o arquivo escolhido noutro item fica onde está. Os envios vão numa fila só: dois ao mesmo tempo poderiam chegar fora de ordem e deixar a contagem antiga na tela.

## D-002 — Guardar não é avançar

Avançar confirma a tela: reconhece a Retificação, grava a modalidade e leva junto o descarte de documentos. Nada disso pode acontecer porque alguém saiu de um campo. Por isso há um comando próprio, que recusa qualquer outro campo.

## D-003 — Nada no navegador

Guardar o rascunho no aparelho resolveria a falta de internet, e deixaria telefone e escolha de cota num computador de laboratório. Sem conexão, a tela diz que ainda não guardou, e espera.

## D-004 — O que se responde na revisão

Os dados exigidos por alguns Editais só se congelam no envio, e não têm onde ficar antes dele. Guardá-los pede campo no banco ou na sessão. Fica registrado como o que falta.
