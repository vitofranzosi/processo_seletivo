# Decisões de como (239)

## D-001 Uma porta só para o que sai fora da fila

`apoio/application/envios.enviar` já registra, separa a falha de conexão da falha no meio e classifica a resposta. Os três envios que faltam passam por ela, com tipos novos no vocabulário. **Descartado:** tabela própria para a equipe, ou uma tabela única para tudo, que copiaria a fila.

A `235` decidiu que o código de quem acompanha não era registrado, por não ser mensagem a candidato. A regra do usuário, de 29/12/2026, revê isso; o que fica da decisão é que ele não aparece na página de candidato.

## D-002 A falta de conexão vai à trilha, uma vez por queda

A `066` decidiu não gravar tentativa quando a conexão não abre, e com razão: três minutos de servidor fora esgotariam as três tentativas. O evento vai à trilha do aviso, que já guarda a interrupção e o resultado da pendência, e a Trilha da unidade o mostra sozinha.

**Uma vez por queda**: só se grava se o último evento do aviso for anterior à última tentativa dele, ou não houver evento. **Descartado:** um evento por minuto, e gravar por destinatário.

## D-003 A confirmação da inscrição nasce antes da transação

O registro é criado e confirmado antes de a transação da `181` abrir, e o envio o recebe pronto. Se o processo cai, a transação se desfaz e ele fica como "não se sabe". Se nada havia a enviar, porque outra tentativa está em curso ou a mensagem já saiu, ele é apagado: não houve envio.

A trava, a ordem e o intervalo da `181` não mudam. **Descartado:** soltar a trava antes de enviar, que reabriria a mensagem dupla.

## D-004 O texto só dos avisos, e o da agenda sem a sala

O aviso guarda o texto, e `para_a_pessoa` é a mesma função que o despacho usa. No aviso da agenda, a linha "Sala virtual" e qualquer endereço que não seja do portal saem: o Apoio não precisa entrar na entrevista de ninguém.

## D-005 A guarda lê o código, e não só os nomes

`tests/test_situacoes_de_mensagem.py` já recusava módulo novo que envia, mas um módulo já declarado podia enviar sem registro: foi assim que L-1 e L-2 nasceram. A guarda passa a separar **compor** de **entregar ao servidor**: só três módulos entregam, e os atalhos do Django ficam proibidos em todos.
