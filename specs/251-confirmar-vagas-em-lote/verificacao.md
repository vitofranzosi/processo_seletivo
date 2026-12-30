# Verificação: Confirmar vagas em lote (251)

Feita em 30/12/2026, com pessoas fictícias, em bancos de teste descartáveis.

## O cenário do relato

Cinco pessoas, tudo conferido, prazo em curso, e o Requerimento pedido como arquivo e pelo formulário. Do quadro à confirmação: três cliques e nenhum texto. Antes, eram trinta cliques e cinco textos.

- [O quadro](capturas/quadro.png): as cinco em *Prontas para confirmação*, e nenhuma em *Prazo em curso*
- [A página](capturas/conferencia-relato.png): todas no prazo, com a ciência exigida
- [Depois](capturas/depois.png)
- [Prazos misturados](capturas/prazos-misturados.png): três encerrados entram; dois, só com a opção
- [No celular](capturas/conferencia-375.png), a 375 px

## Medidas

| Medida | Resultado |
|---|---|
| Abrir a página com 1.000 pessoas | 0,75 s, 646 KB |
| Registrar 1.000 aceites, com 1.000 avisos pedidos | 7,9 s; o limite de uma requisição em produção é 120 s |
| Consultas da página, com 5 e com 65 pessoas | as mesmas |
| Consultas do registro por pessoa, com 5 e com 50 | não crescem |
| Rolagem lateral a 1280, 768, 375 e 320 px | nenhuma, no quadro e na página |

O tempo é da máquina local, com dois documentos por pessoa e sem o formulário do Requerimento. O Processo fica travado enquanto o registro corre: outro ato da comissão espera.

## O que a verificação corrigiu

- *"Aguardando resposta: 5"*, no quadro das chamadas, contradizia o índice, que já não conta a pronta como quem espera. Passou a *"Com o prazo em curso"*, que é o que o número sempre contou.
- A lista de documentos incompleta passava por *pronta* quando a pessoa tinha enviado algo, e o registro a recusaria: uma só derrubaria o lote inteiro. Agora fica fora, com a razão.
- No celular, as datas da conferência e do formulário perdiam o rótulo.

## O que falta

O operador do relato usar; leitor de tela com uma pessoa; e o tempo no servidor.
