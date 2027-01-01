# Decisões da 275

## D-001 — A fila é da página, e não do htmx

A primeira versão trocava só o item do documento e usava a fila do htmx. Uma revisão independente a derrubou: o pedido na fila morre, sem aviso, com o formulário que a resposta anterior trocou, e a página esperava por ele para sempre. E a contagem podia dizer "2 de 3" com dois itens na lista.

Agora a resposta traz o bloco inteiro, como sempre trouxe. O arquivo escolhido fica guardado no script, sobe um por vez, e o que espera ou falhou é redesenhado depois de cada troca.

## D-005 — O pedido atrasado se reconhece pelo valor, e nada vai à sessão

Ao trocar de aplicativo, ou ao tocar em "Revisar", um pedido de guardar pode ainda estar em curso. A versão anterior comparava a hora do aparelho e a deixava na sessão. Uma segunda revisão independente a derrubou: a sessão é regravada inteira, e o pedido em curso devolvia à conta quem acabara de tocar em "Sair". E um relógio que volta fazia descartar a resposta certa.

Agora cada campo leva os valores que a tela sabe poderem estar guardados. Encontrado outro, sob a trava da inscrição, o campo fica como está, e a resposta diz qual é. Se foi outra aba, a tela manda de novo, e vale a última resposta da pessoa.

Resta um caso: a pessoa troca o número, volta ao de antes e toca em "Revisar" com o pedido do meio ainda no servidor. A revisão, que mostra o telefone, continua a ser a conferência.

## D-002 — Guardar não é avançar

Avançar confirma a tela: reconhece a Retificação, grava a modalidade e leva junto o descarte de documentos. Nada disso pode acontecer porque alguém saiu de um campo. Por isso há um comando próprio, que recusa qualquer outro campo.

## D-003 — Nada no navegador

Guardar o rascunho no aparelho resolveria a falta de internet, e deixaria telefone e escolha de cota num computador de laboratório. Sem conexão, a tela diz que ainda não guardou, e espera.

## D-004 — O que se responde na revisão

Os dados exigidos por alguns Editais só se congelam no envio, e não têm onde ficar antes dele. Guardá-los pede campo no banco ou na sessão. Fica registrado como o que falta.
