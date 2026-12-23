# Quickstart: verificar o atendimento da convocação

Num banco descartável, com `INTERFACE_SELETOR_IDENTIDADE=true`. O e-mail sai no terminal de quem roda o comando do despacho.

## Entrega A

1. Convocar num Edital sem documento nem Requerimento na convocação e abrir a página como a pessoa, a 375 e a 1280 px.
   **Esperado:** motivo, prazo, *"Esta convocação não pede documento nem formulário pelo GPS"*, o trecho aberto, *Ver o Edital
   publicado* na primeira tela, *Sua parte* em curso, desistência recolhida no fim.
2. Repetir com só o Requerimento, antes e depois de enviá-lo. **Esperado:** o botão do formulário; depois, *Nada a fazer
   agora*.
3. Adiantar o relógio além do prazo. **Esperado:** *E agora?*, sem mandar atender.

## Entrega B

1. Conferir a publicação de titulares, um deles sem endereço. **Esperado:** a frase com os dois números e o nome.
2. Confirmar e abrir a caixa. **Esperado:** nada saiu ainda; a tela diz quantos estão na fila.
3. `uv run python manage.py despachar_avisos`. **Esperado:** uma mensagem por pessoa, com prazo e link; o link sem sessão leva
   ao acesso e, depois do código, à convocação.
4. Rodar de novo. **Esperado:** nada.
5. Fazer o correio recusar um endereço. **Esperado:** a linha em "Minhas atividades", o cartão com a razão e o reenvio.
6. Repetir num Edital por mensagem individual. **Esperado:** uma mensagem por pessoa, e nenhum aviso.

## Entrega C

1. Convocar com o prazo vindo de um Evento com local. **Esperado:** local e início preenchidos, com a origem.
2. Comparar página, relação, PDF e e-mail.
3. Corrigir só o local. **Esperado:** relação nova que corrige a anterior, e e-mail que diz o que vale.
4. Vencer o prazo e abrir o lote do não atendimento. **Esperado:** quem tem orientação não está nele.
5. Rodar o roteiro do modelo com entrega presencial
   ([reproduzir_modelo_presencial.py](../../doc/modelos-e-o-atendimento-da-convocacao-2026-12-23/reproduzir_modelo_presencial.py)).

## Na implantação

- Depois das migrations da C, `provisionar_papeis` de novo: o total protegido sobe um.
- Conferir que o temporizador dos avisos está ativo e que `AVISOS_AOS_CANDIDATOS` está como se quer. Parado, a tela da
  convocação mostra os avisos na fila.
