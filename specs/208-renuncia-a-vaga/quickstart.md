# Quickstart: conferir a renúncia à vaga

Num banco descartável, com `INTERFACE_SELETOR_IDENTIDADE=true` e `CENARIOS_DE_TREINAMENTO=true`. No desenvolvimento nativo, o código e
os recibos saem no terminal do servidor.

## Preparar

1. Um Edital com um Perfil de duas listas (ampla e reservada), vagas nas duas, classificação emitida e ocupação apurada.
2. Três pessoas nas duas listas; uma delas, "Marina", com outra inscrição noutro Perfil.
3. Marina convocada na ampla, com prazo em curso e documento pedido.

## Conferir

| Passo | O que se espera |
|---|---|
| 1. Registrar pela gestão a desistência de outra pessoa cotista, na ampla | A tela nomeia as duas listas. Ela não aparece em nenhuma fila. Quem ocupava na reservada continua |
| 2. No portal, abrir as consequências e voltar | Nada muda |
| 3. Confirmar sem a declaração, depois com código errado | A recusa diz o que falta e que nada foi registrado |
| 4. Confirmar com o código certo | Protocolo `REN-`, comprovante e recibo. Nenhum botão de desfazer |
| 5. Reenviar a confirmação e tentar enviar um documento por aba antiga | A mesma renúncia; o envio é recusado |
| 6. Na gestão, tentar outro desfecho e a correção | Recusas que apontam os dois caminhos |
| 7. Tornar sem efeito com motivo | A convocação volta, com o mesmo prazo, e o aviso sai |
| 8. Renunciar de novo e registrar | A vaga fica livre, e ninguém é convocado. O portal diz "registrada" |
| 9. Convocar a próxima pessoa | É ato à parte. Marina não é oferecida nem aceita |
| 10. Abrir a outra inscrição de Marina | Igual a antes |
| 11. Com outra pessoa: aceite, e desistência pela gestão | O aceite fica no histórico; a pessoa sai da formalização |
| 12. Com outra: aceite e renúncia pelo portal; repetir depois de gerar um pacote | Antes, oferece; depois, orienta ao atendimento |

## Testes

```bash
cd backend && make lint check
cd backend && make test-pg DB_NAME=ps_208
```

Conferir também a 375 px e só pelo teclado, e com leitor de tela as páginas 2 a 4 do [contrato](contracts/telas.md).

## Na implantação

1. Rodar `inventariar_desistencias` e levar a lista à comissão.
2. Conferir o provisionamento: `91 de 91` tabelas protegidas.
3. Levar as perguntas PN-1 a PN-7 a quem responde, antes do primeiro Edital real.
