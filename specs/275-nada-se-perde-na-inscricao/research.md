# Decisões da 275

## D-001 — A fila é da página, e não do htmx

A primeira versão trocava só o item do documento e usava a fila do htmx. Uma revisão independente a derrubou: o pedido na fila morre, sem aviso, com o formulário que a resposta anterior trocou, e a página esperava por ele para sempre. E a contagem podia dizer "2 de 3" com dois itens na lista.

Agora a resposta traz o bloco inteiro, como sempre trouxe. O arquivo escolhido fica guardado no script, sobe um por vez, e o que espera ou falhou é redesenhado depois de cada troca.

## D-005 — A hora do aparelho só se compara com ela mesma

Ao trocar de aplicativo sai um pedido sem esperar o anterior. Cada um leva a hora em que a pessoa respondeu, e o servidor guarda na sessão a última de cada campo. Relógio errado não atrapalha: só se compara a mesma sessão, a mesma inscrição e o mesmo campo.

## D-002 — Guardar não é avançar

Avançar confirma a tela: reconhece a Retificação, grava a modalidade e leva junto o descarte de documentos. Nada disso pode acontecer porque alguém saiu de um campo. Por isso há um comando próprio, que recusa qualquer outro campo.

## D-003 — Nada no navegador

Guardar o rascunho no aparelho resolveria a falta de internet, e deixaria telefone e escolha de cota num computador de laboratório. Sem conexão, a tela diz que ainda não guardou, e espera.

## D-004 — O que se responde na revisão

Os dados exigidos por alguns Editais só se congelam no envio, e não têm onde ficar antes dele. Guardá-los pede campo no banco ou na sessão. Fica registrado como o que falta.
