# Decisões técnicas da 269

## D-001 — A vaga viaja no formulário

O destino na sessão é um só, e outra aba o troca. Abrir o da sessão abriria uma vaga que a tela não nomeou, com um botão que dizia outra. O formulário leva a vaga mostrada, e o servidor a confere de novo. Ela não autoriza nada: quem autoriza é a sessão da pessoa, e a proteção contra envio de outro site é a de todo formulário.

## D-005 — O formulário só vale para a conta que o abriu

O token contra envio de outro site continua o mesmo quando alguém sai e outra pessoa entra no mesmo navegador. A gravação cruzada já era possível; com o botão que também abre, ela viraria uma inscrição em nome da pessoa errada. Uma marca da conta, resumida com a chave do servidor, viaja no formulário e é conferida antes de qualquer gravação.

## D-002 — Guardar vem antes, e não depende de abrir

São dois atos, nesta ordem. Uma transação só perderia os dados de quem encontrou o prazo encerrado, justamente quem vai precisar deles na próxima vaga.

## D-003 — Com o cadastro completo, o botão só guarda

O destino de uma vaga pode ficar esquecido na sessão. Quem volta a "Seus dados" para corrigir o nome não pode sair dali com uma inscrição aberta. O reenvio do mesmo formulário é a exceção, e leva à mesma inscrição.

## D-004 — Um caminho só para abrir

A página da vaga e "Seus dados" chamam a mesma função, com o mesmo registro de recusa. A regra de quem pode abrir continua no comando: o prazo encerrado com a tela aberta é recusado por ele, e não por uma conferência antes dele, para que a tentativa fique registrada.
