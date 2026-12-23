# A planilha de matrícula e a convocação ainda sem decisão

*Estudo de 23/12/2026, pedido pelo usuário ao aprovar a `211`. **Nada foi alterado**: a regra espera
validação.*

## A pergunta

A planilha de matrícula é recusada enquanto houver convocação vencida, sem requerimento e sem decisão. Isso
é regra necessária ou efeito colateral?

## Resposta curta

São duas regras juntas, e a resposta é diferente para cada uma.

| Regra | Avaliação |
|---|---|
| Faltando o requerimento de **alguém que vai no arquivo**, recusar o arquivo inteiro (FR-435 da `031`) | **Necessária.** Protege contra uma lista que parece completa e não é |
| Contar entre "os convocados" quem **ainda não teve decisão** | **Efeito colateral.** Não está em requisito nenhum; é escolha de código, feita antes de existir a conferência de documentos |

A segunda tem outro efeito, mais grave que o bloqueio: **quem enviou o requerimento e ainda não foi aceito
vai no arquivo.** O GPS entrega ao Registro Acadêmico, como quem vai se matricular, alguém cujos documentos
ninguém conferiu.

## O que foi lido

- A `031` diz "os convocados de uma chamada" (FR-433) e não define se a chamada em aberto conta. Nenhuma
  decisão dela trata do caso.
- A definição está em `matriculas/application/populacao.py`, `_convocados`: entram todos, menos quem teve
  desfecho que exclui. A razão está no comentário: "é justamente sobre ela que a FR-435 fala: a recusa a
  nomeia, e quem conduz decide se espera ou se registra o desfecho".
- Essa escolha é de 18/09/2026 (`24aa3b48`). A conferência de documentos na convocação (`115`) é de 03/11, e o conjunto
  dos **aptos para formalização** (`117`), que só tem quem foi aceito, veio depois. A planilha ficou com a
  definição antiga. Hoje os dois destinos do mesmo certame recebem conjuntos diferentes.
- O cenário de teste da própria `031` prova o ponto: dois convocados, com requerimento enviado e **sem
  desfecho nenhum**, e o arquivo sai com os dois.

## O tamanho, no cenário dos 100

Depois do vencimento e do lote, com **uma** pessoa aceita:

| | Pessoas |
|---|---|
| População da planilha | 85 |
| Aceitas | 1 |
| Sem requerimento, que fazem a planilha ser recusada | 45, nenhuma delas aceita |
| Com requerimento e **sem aceite**, que iriam no arquivo assim que as 45 fossem decididas | 39 |

## Quando cada efeito aparece

| Situação da pessoa | Requerimento | Hoje | Problema? |
|---|---|---|---|
| Aceita | enviado | entra | não |
| Aceita | não enviado | recusa tudo | não: é a proteção. A `211` impede que o caso nasça |
| Excluída por desfecho | — | fica fora | não |
| Renúncia à espera de registro | — | fica fora, e a tela diz | não |
| **Em aberto**, prazo correndo | não enviado | recusa tudo | sim: a turma espera o prazo do último convocado |
| **Em aberto**, vencida | não enviado | recusa tudo | sim: a turma espera a decisão. A `211` deixa isso mais frequente, porque o lote não encerra mais essas pessoas |
| **Em aberto** | enviado | **entra no arquivo** | **sim, e é o pior**: a matrícula pode ser feita sem aceite |

## Alternativas

| | O que muda | A favor | Contra |
|---|---|---|---|
| **A. Manter** | nada | nenhuma regra mexida | a turma espera; quem não foi aceito segue no arquivo |
| **B. Só quem foi aceito** | a população passa a ser a dos aptos, a mesma da formalização; quem está em aberto aparece na tela como fora do arquivo, pelo protocolo e com a razão; a FR-435 continua para os aceitos | acaba com os dois efeitos; um conjunto só para os dois setores; a tela já sabe dizer quem ficou de fora (`208`) | quem hoje exporta sem registrar aceite no GPS passa a precisar registrá-lo |
| **C. Escolher na tela** | "só aceitos" ou "aceitos e em aberto" | serve aos dois modos | mantém a porta do erro mais grave; uma escolha a mais num ato raro |
| **D. Aceitos, e avisar dos em aberto** | como a B, com confirmação expressa quando houver gente em aberto | a parcialidade é um ato consciente | um passo a mais |

**Recomendação: B, com a frase da D na tela** ("3 convocações ainda sem decisão não vão neste arquivo"),
sem marca a confirmar. O registro da geração guardaria a contagem.

## O que precisa ser validado antes de mudar

1. **Alguém exporta hoje sem registrar o aceite no GPS?** Se sim, a B quebra esse caminho, e o aceite
   precisa entrar na rotina antes.
2. **O Registro Acadêmico aceita importação em mais de uma vez?** A B torna normal gerar um arquivo com os
   primeiros aceitos e outro depois. Se a importação repetida duplicar gente, é preciso um arquivo "só dos
   novos", que não existe.
3. A população do **resultado definitivo** não olha convocação. Fica como está?

Perguntas para quem opera a planilha e para o Registro Acadêmico. Com as respostas, a mudança é pequena:
uma função, a frase da tela, a emenda à FR-433 e os testes.

## O que a `211` faz enquanto isso

- Impede que nasça aceito sem requerimento, a causa sem saída.
- Mostra as convocações a decidir em "Minhas atividades", que é o caminho para destravar a planilha.
- **Não toca em `populacao.py`.**
