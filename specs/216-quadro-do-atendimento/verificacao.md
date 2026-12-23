# Verificação: O quadro do atendimento à convocação

Feita em 23/12/2026, no navegador, sobre uma cópia do cenário dos 100 da `211`: 100 convocados, cinco documentos e o
Requerimento, com o relógio um dia depois do vencimento. As larguras e os tamanhos de lote que o cenário não tem estão em
`backend/tests/navegador/test_jornada_do_quadro.py`.

## As medidas

| Medida | Antes | Agora | Critério |
|---|---|---|---|
| Altura da tela com 100 convocadas, a 1440 px | cerca de 65 mil px | **4.269 px** | SC-5902 |
| A mesma, depois do lote | cerca de 65 mil px | **3.905 px** com a relação das decididas; 4.266 px ao abrir | SC-5902 |
| Altura da relação do lote com 15 pessoas | 1.461 px até o botão | **528 px**, com o botão ao lado | SC-5903 |
| Botão do lote à vista no começo, no meio e no fim da lista | não | **sim**, a 1440 × 900 e a 1280 × 800 | SC-5903 |
| Rolagem lateral a 1440, 1280, 768, 375 e 320 px | — | **nenhuma**: quadro, página da pessoa e lote | SC-5904 |
| Consultas com 3 e com 100 | — | **as mesmas** nas três páginas | SC-5907 |

## O percurso

1. **Os grupos.** 83, 15, 0, 1 e 1, que somam 100. O quickstart dizia 84, 15, 0, 1 e 0: a cópia já traz um aceite.
2. **"Minhas atividades".** *Conferir os documentos de 81 convocações* abre uma relação de 81; *Decidir, uma a uma, 2*, uma
   de 2; *Registrar o não atendimento de 15*, o grupo dos 15.
3. **O cabeçalho.** *11 pendentes*, no diploma, leva a 11 de 83 pessoas.
4. **Da relação à pessoa.** *Pessoa 3 de 81*, com a anterior, a próxima e a volta à mesma relação.
5. **O lote.** A frase acrescentada aparece no texto antes de confirmar. Confirmado: 15 desfechos e uma apuração seguinte.
   Outra aba, aberta antes, é recusada com a razão.
6. **A razão da vaga.** Na convocação e na ocupação: *"há 84 pessoas chamadas para esta vaga: 83 com prazo vencido e sem
   desfecho e 1 ainda não comunicada"*, sem nome nenhum e com o caminho para o quadro. No Centro ela não apareceu neste
   cenário, porque há providência antes dela; o texto sai da mesma função.
7. **A auditoria.** Os mesmos grupos, nenhum formulário, e o lote responde 403.

## O que a verificação corrigiu

- No resumo do lote, o rótulo *O que foi pedido* saía ao lado do valor, e não em cima.
- *Limpar* o filtro desfazia também o próximo passo escolhido.
- Na razão da vaga com prazos misturados, a data ficava junto de quem já tinha o prazo vencido.
- A linha não dizia *sem vencimento*, nem que a emissão da mensagem ficou em estado indeterminado.

## O que o code review corrigiu

- A conferência do lote não dizia por que cada vencida fica de fora, nem a linha, por que se decide.
- Abrir um arquivo fazia o cartão do documento perder a relação de onde se veio.
- O fim da relação filtrada era dito como fim do recorte.
- Quem renunciou aparecia com documentos *não exigidos*, e a página da decidida deixava de listar o Requerimento.
- Filtrar devolvia ao topo da página, e a correção recusada de uma aba antiga não dizia que falhou.

## Capturas

- [O quadro com 100 pessoas](capturas/quadro-100-pessoas.png) e [a 375 px](capturas/quadro-375.png)
- [Com onze documentos](capturas/onze-documentos.png)
- [A página da pessoa](capturas/pagina-da-pessoa.png)
- [A conferência do lote](capturas/conferencia-do-lote.png)

## O que falta

A SC-5909 e a SC-5910, com pessoas da comissão e com leitor de tela.
