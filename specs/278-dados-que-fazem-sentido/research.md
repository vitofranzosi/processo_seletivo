# Decisões da 278

## D-001 — Limite do tipo, e não do Edital

O Edital declara só o nome e o tipo do dado: data ou número inteiro. Não há como saber que um campo é "nascimento" sem ler o nome, e um nome não é regra. Por isso os limites são os que valem para qualquer dado daquele tipo: não existe quantidade negativa, a coluna tem um teto, e nenhuma data de gente viva é anterior a 1900.

Recusar data futura só em "nascimento" pediria que o Edital dissesse que o dado é esse. Fica para a proposta que liga o dado ao cadastro.

## D-002 — A conferência mostra; o comprovante, ainda não

O comprovante é documento: o resumo dele é mostrado à pessoa, e mudar o conteúdo muda o resumo. A página de conferência não tem essa amarra, e é ela que a `010` manda mostrar os dados informados.

## D-003 — Avisar da perda, enquanto ela existe

Guardar no navegador foi recusado na `275`: o computador pode ser de todos. Guardar no servidor pede decisão. Até lá, a tela diz a verdade e sugere preencher por último.
