# Decisões — O registro do que hoje se perde

## D-001 — Observar na borda, e não dentro do comando

A recusa desfaz a transação do comando, e um registro feito lá dentro some junto. O portal envolve a chamada (`with tentativas.observar(...)`): a exceção passa por ele já com a transação encerrada, o registro nasce numa transação própria, e
a exceção segue o caminho dela. Recusado: gravar dentro do comando com conexão à parte, que traz segunda conexão por requisição.

## D-002 — Tabela com prazo, e não a trilha

A trilha é append-only e sem prazo, e guarda ato consumado. A tentativa não é ato, e tem prazo. Misturar obrigaria a excluir da trilha, o que a Constituição proíbe.

## D-003 — Referência sem trava

`edital` e `inscricao` são chaves sem restrição no banco. Com restrição, inserir a tentativa esperaria a trava de quem estivesse com a inscrição, e a resposta da pessoa atrasaria por causa do registro.

## D-004 — O código de referência sai da correlação

É o resumo do identificador da requisição, no alfabeto do protocolo da inscrição. Assim ele existe com o banco fora do ar, e a mesma requisição dá sempre o mesmo código. O log de erro leva os dois.

## D-005 — A falha interna só se grava com conexão em uso

O tratador da página não abre conexão: usa a que a requisição já tinha, se ela responde. Banco fora do ar não atrasa a página; a linha do log basta.

## D-006 — Uma função que envia e registra

`envios.enviar(mensagem, tipo=...)` recebe a mensagem pronta de cada remetente, põe o identificador, grava, envia, classifica pela regra dos avisos e grava o resultado. Quem compõe e quem responde pela situação da `FR-084` continua sendo cada
módulo. Os avisos da fila não passam por ela: já têm registro.

## D-007 — O pedido de código continua na tabela dele

Dura mais e perde os resumos. O pedido barrado por limite vira tentativa não concluída, e não linha de pedido: na mesma tabela, contaria para o limite que o barrou.

## D-008 — O endereço que nunca concluiu

É o que não está ligado a nenhuma conta e não tem pedido com código usado. Quem removeu o endereço da conta continua contando como quem concluiu, enquanto houver pedido usado.

## D-009 — O código de quem foi convidado a acompanhar fica fora

A finalidade de acompanhar (`233`) é da equipe e de convidados, e não de candidato: não gera registro de envio nem tentativa. *Revisto em 29/12/2026 pela `239`: gera registro de envio, que não aparece na página de candidato; tentativa, continua sem gerar.*
