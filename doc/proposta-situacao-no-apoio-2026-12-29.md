# A situação da pessoa no Apoio: proposta — 29/12/2026

Para a sua aprovação. **Nada disto está implementado.** As correções urgentes já saíram, no [PR 790](https://github.com/vitofranzosi/processo_seletivo/pull/790).

| Documento | O que traz |
|---|---|
| [Especificação](../specs/247-situacao-no-apoio/spec.md), [decisões](../specs/247-situacao-no-apoio/research.md) e [plano](../specs/247-situacao-no-apoio/plan.md) | Requisitos, impacto, riscos, desempenho e entregas |
| [Protótipo](proposta-situacao-no-apoio-2026-12-29/prototipo/index.html) | Doze pessoas, na tela de hoje e na proposta |
| [Matriz](proposta-situacao-no-apoio-2026-12-29/matriz.md) | As 50 ligações, antes e depois |
| [Segunda rodada da auditoria](auditoria-apoio-segunda-rodada-2026-12-29.md) | O diagnóstico que originou isto |

## 1. A ideia

**O atendente vê o mesmo bloco que a pessoa vê no portal.** Não uma tradução: o mesmo texto, a mesma etiqueta, da mesma leitura. Ao lado, o que ele precisa para responder.

![Bernardo, "falta um passo seu"](proposta-situacao-no-apoio-2026-12-29/capturas/bernardo-c18.png)

A sugestão melhorou a proposta. O protótipo anterior escrevia um texto próprio para cada situação, e seria uma segunda redação para divergir do portal. Este não escreve nenhum.

## 2. O resultado

| | Tela de 29/12 | Proposta |
|---|---|---|
| Resolvidas ou encaminhadas certo, só com o Apoio | 20 de 50 (40%) | **42 de 50 (84%)** |
| Avaliação, classificação e recursos | 1 de 11 | **9 de 11** |
| Convocação e formalização | 4 de 14 | **14 de 14** |
| Orientação incorreta | 1 | **0** |

A régua mudou, a pedido seu: encaminhar certo passou a contar, e por isso o "antes" é 40%, e não 36%. "Incorreta" é uma resposta que o atendente deu: ele mandou esperar para recorrer com o prazo já aberto.

**Leia com cuidado.** Quem atendeu foram agentes de IA, e a nota é minha. O teste que decide é com duas pessoas do Cefor. Depois desta medição ajustei o protótipo com as críticas dela, e essa última versão não foi medida.

O que ainda não se resolve: quem digitou o e-mail errado, inscrição de outra unidade, por que há gente à frente, e o que mudou desde a última vez.

## 3. Os P0

Os três saíram no PR 790. Você pediu que eu procurasse outras contradições: cruzei 97 combinações de situação, resultado e estado final, comparando com o portal. **Achei mais cinco do mesmo tipo, e corrigi no mesmo PR**: requerimento que "só abre quando for convocada" a quem já foi, "falta enviar" depois do prazo, convocação vencida que a resposta não citava,
Edital cancelado que não aparecia e recurso oferecido a inscrição sem efeito.

O cruzamento e o bloco fiel mostraram também **dois defeitos do portal**, que não corrigi:

- "Indeferido na convocação" aparece em **verde, com sinal de visto**. A cor diz só que o registro é definitivo, e é o candidato quem lê assim.
- O portal oferece recurso à inscrição sem efeito por CPF coincidente, e o sistema recusa.

## 4. Desempenho

O cálculo de 876 consultas com 12 inscrições é o que aconteceria sem cuidado; medido, deu 1.091, somando a página de hoje. A surpresa foi outra: **a página de hoje já faz 511**, e quase todas as leituras são as mesmas.

| Inscrições | Página de hoje | Com a situação, sem cuidado | Com a situação, lendo cada fato uma vez |
|---|---|---|---|
| 1 | 107 | 181 | **98** |
| 5 | 220 | 435 | **226** |
| 12 | 511 | 1.091 | **512** |
| 30 | 1.034 | 2.284 | **1.014** |

Lendo cada fato uma vez por abertura, a situação entra **praticamente de graça**. É prova de conceito, e não código pronto. A suíte cobrará o teto. O tempo acompanhou as consultas; com 12 inscrições, ficou entre 0,2 e 0,5 segundo, conforme a carga da máquina.

## 5. O que ajustei nas sugestões

| Sugestão | O que propus | Por quê |
|---|---|---|
| Sete etiquetas | Cinco naturezas e duas marcas que se somam | *Prazo próximo* e *recurso disponível* convivem com as outras: a convocação que vence amanhã é as duas coisas |
| "Encerrada", "sem pendências" com recurso | O recurso fica dentro do cartão, e não no título | No teste, "recurso disponível" num indeferido quase virou "pode recorrer" |
| "Não afirme" em todo cartão | Advertência em cinco situações | Você pediu só onde há risco |
| Roxo para o recurso | Contorno tracejado | A paleta do GPS não tem roxo |
| P2-1 a P2-3 e P3-1 antes da produção | Aceito, e somei a sugestão de e-mail parecido | A procura por *gmail* não acha quem digitou *gmial* |

## 6. As entregas

1. **Ler uma vez.** Prepara a leitura comum aos dois. Nada muda na tela, e o portal é conferido antes e depois.
2. **O cartão.** O bloco, a natureza, a ordem, o que responder, a quem encaminhar e a confirmação de identidade.
3. **Teste com duas pessoas do Cefor.**
4. **A história e as palavras.** Atos da instituição, repetições agrupadas, vocabulário e a procura por e-mail parecido.

Sem migration, sem permissão nova, sem chave. O maior risco é a primeira: ela mexe em como a página mais lida do portal busca os dados. O plano diz como reduzi-lo.

## 7. O que preciso de você

| # | Decisão | O que eu faria |
|---|---|---|
| 1 | Aprovar a especificação `247` e a ordem das entregas | Aprovar, e começar pela primeira |
| 2 | Corrigir no portal a cor do "Indeferido" e o recurso da inscrição sem efeito | Sim, num PR pequeno, antes da segunda entrega: o Apoio mostrará o mesmo bloco |

**Da instituição, sem travar a construção:**

- O procedimento para confirmar quem fala. A tela o traz como proposta, em três níveis: público, individual e sensível.
- A exposição da lista de cotas a quem atende. O protótipo só a mostra onde o portal a usa para explicar a situação, ou ao abrir os dados.
- Quem corrige nome e CPF errados depois do envio. Continua sem resposta, e nenhuma tela resolve.
