# Verificação: A conferência da convocação com uma decisão

Executada em 23/12/2026, na branch da implementação, contra PostgreSQL.

## Antes e depois

| O que se mediu | Antes | Agora |
|---|---|---|
| Botões que convocam, por publicação | 2, ambos irreversíveis | **1**, que diz a consequência do lugar marcado |
| Altura da página de uma pessoa, a 1280 px | 1894 px | **900 px** na primeira vez; 970 px com a resposta vigente |
| O botão cabe em 1280 × 900 sem rolar | não | **sim**, com a resposta vigente e por mensagem |
| Altura da mesma página, a 375 px | 2750 px | **1918 px** |
| Campos a preencher na segunda convocação do Edital | 2, o item e a autoridade | **0**, com uma autoridade vigente |

As alturas são da página inteira, com o cenário de teste: uma pessoa, uma vaga e nenhum grupo de prioridade. Nome
longo ou caso próprio, como a precedência, aumentam a página.

Capturas: [antes, uma pessoa](capturas/antes-uma-pessoa.png) · [antes, celular](capturas/antes-celular.png) ·
[primeira vez](capturas/01-primeira-vez.png) · [segunda convocação](capturas/02-segunda-convocacao.png) ·
[titulares, por mensagem](capturas/03-titulares.png) · [prazo curto](capturas/04-prazo-curto.png) ·
[uma pessoa, por mensagem](capturas/05-por-mensagem.png) · [celular](capturas/06-celular.png) ·
[depois do ato](capturas/07-depois-do-ato.png).

## O que não cresce

A conferência dos titulares custa 81 consultas sem convocação nenhuma no Edital, e 89 com uma. Com duas, continua
em 89. As oito são leituras que só existem quando já houve alguma. O teste mede com uma e com duas, e com dois
titulares e um; os 40 titulares e as 20 convocações da SC-5708 não foram montados.

## Os testes

A suíte inteira rodou em duas fatias paralelas: 27.035 passaram, 30 foram pulados, 1 falhou como esperado (`xfail`)
e 2 falharam. Os dois eram o mesmo caso de `test_vocabulario_do_desfecho.py`, que montava o fundamento com o
argumento antigo; corrigida a montagem, passam. A suíte não foi repetida inteira depois dessa correção, que só
toca aquele arquivo de teste.

## A revisão do código

Feita depois da suíte, achou três defeitos que ela não pegava, corrigidos no mesmo dia, cada um com um teste que
falha no código de antes:

- por mensagem, com mais de uma autoridade, «Atualizar o prazo» e «Atualizar a explicação» não enviavam até se
  escolher quem assina;
- alterado o lugar e recolhido o bloco, a página voltava a dizer o lugar e o item antigos, e o ato gravava os novos;
- retificado o Edital com o cartão da correção aberto, a pergunta voltava com a resposta antiga já marcada.

Depois da correção rodaram as pastas de interface e do navegador e as da convocação: 9.172 passaram e nenhum falhou.

## O que falta

- **SC-5709 (T044):** a leitura por cinco pessoas da comissão, depois do merge.
- **FR-11914:** depende da entrega que puser o lugar no Edital.
- **FR-11922:** depende da `214`, que não está nesta branch.
- **FR-11942** e **UX-3502:** conferidas por leitura, sem teste próprio.
