# Plan: Ocupar a vaga reservada e passá-la à ampla são dois atos

Rascunho de 31/12/2026. Nada foi implementado.

## Entrega A

| Peça | O que muda |
|---|---|
| `ocupacao/application/emissao.py` | Sai o último ramo que cede vaga ao apurar |
| `ocupacao/domain/destinacao.py` e `application/destinacao.py` | O saldo deixa de ser recusado pelo ato próprio e ganha a condição |
| `ocupacao/application/pendencias.py` | As pendências da `265` passam a alimentar os impedimentos da destinação, nas duas formas |
| `interface/destinacao_da_vaga.py`, Centro e convocação | O texto próprio do saldo sai; a situação da vaga é a mesma das duas formas |
| `interface/conducao_do_marco.py` | Sai o aviso de quantas vagas passam |
| As duas prévias do rascunho | "A destinar" também no saldo |

Sem tabela, migration, permissão ou rota nova. O registro da passagem já guarda o gatilho, a frase do Edital e a versão.

## Entrega B

Pede mais: a declaração no conteúdo do Edital, com degrau de esquema e Retificação, um registro append-only do encerramento e a autoridade. Por isso espera as respostas 3 a 6, e deve virar PR próprio.

## O que pode dar errado

| Risco | Como se evita |
|---|---|
| A vaga ficar presa sem saída | Cada impedimento nomeia o que o encerra; o C8 não se implementa sem a resposta 2 |
| Contar duas vezes a vaga que já passou | Testes com movimento gravado pela regra antiga, lido pela nova |
| Testes que fixam a passagem automática | Listar antes quais mudam por causa da regra, e separar dos que acusam regressão |
| Divergência entre tela e comando | Uma conta só, como na `265` |

## Ordem

1. Respostas às perguntas 1 e 2.
2. Provar a lacuna do ato da `155` com o recurso de uma classificação anterior, e testar os cenários C1 a C12, falhando onde o comportamento é novo.
3. A apuração e a destinação.
4. As telas, o Centro e as prévias.
5. Revisão independente, e só então o PR de código.
