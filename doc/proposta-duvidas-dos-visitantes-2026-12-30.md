# Proposta: a retenção e a página "Dúvidas dos visitantes"

*30/12/2026. Para o usuário decidir. Nada daqui foi implementado. A origem própria e a avaliação do candidato já têm spec e PRs (`256`).*
*Protótipo: [gestão](estudo-indicadores-do-assistente-2026-12-30/gestao.html) e [painel](estudo-indicadores-do-assistente-2026-12-30/painel.html).
De onde veio: [estudo](estudo-indicadores-do-assistente-2026-12-30.md).*

## O resumo

- **Retenção: a opção C cabe com simplicidade, e é a recomendada.** O estudo recomendava a B; a prova abaixo mudou a recomendação.
- **Página: uma lista e duas tabelas**, para o Gestor da unidade e a presidência da comissão, pela regra que já existe.
- **Duas entregas pequenas**, a retenção antes da página, numa spec própria. Nenhuma abre o assistente em produção.

## 1. A retenção

Cada interação fica inteira por 90 dias, a contar dela. Depois, a limpeza diária que já existe a apaga e soma no total do Edital, por mês. **Os 90 dias são proposta ao
encarregado, e não prazo aprovado.**

| | B. Esvaziar o texto e manter a linha | **C. Somar e apagar a linha** |
|---|---|---|
| O que fica depois do prazo | Uma linha por pergunta, com a chave da conversa e o instante exato | Só totais por Edital e mês |
| Dá para religar as perguntas de uma conversa | Sim, para sempre | Não |
| Indicadores da página | Todos | Todos, inclusive conversas e perguntas por conversa |
| O que se cria | Nenhuma tabela; quatro campos esvaziados | Duas tabelas de contagem |
| A página lê | Um lugar | Dois, somados |
| Defesa diante do encarregado | Precisa justificar a linha | A minimização é o próprio desenho |

**A C não conta em dobro, e a razão é simples:**

- **Entre execuções**: apagar e somar são o mesmo ato no banco. Ou os dois acontecem, ou nenhum. Rodar de novo não encontra o que já saiu.
- **Entre dias**: a conversa se conta pela primeira pergunta dela, que é uma só. Uma conversa que atravessa dois dias, ou o próprio corte, conta uma vez, e cada pergunta
  sai no seu prazo.

**Provado num banco descartável** ([roteiro](estudo-indicadores-do-assistente-2026-12-30/prova/opcao-c.sql)): 20.000 conversas e 69.998 perguntas em 120 dias. Os totais
ficaram idênticos depois da primeira limpeza, da mesma limpeza repetida, de dez dias seguidos e de uma execução desfeita no meio. As cerca de 17 mil perguntas que saíram
viraram 94 linhas de contagem. É uma prova do cálculo em SQL, e não do código do GPS, que ainda não existe.

**O que se perde:** depois de 90 dias não há como criar um indicador novo sobre o passado, nem reler uma pergunta. Quem quer aprender com o texto lê durante o processo.

**Uma célula pequena continua pequena.** Num Edital com pouca procura, "1 pergunta sobre reserva de vagas em março" fica guardada. Não há texto nem conversa para ligá-la
a alguém, mas o encarregado deve saber.

## 2. A página

Abre pela linha "Assistente na página pública" que o Edital já mostra na gestão.

1. **Resumo**: conversas, perguntas escritas e sugeridas, respostas mostradas, falhas, e "231 de 312 avaliações dizem que esclareceu".
2. **Perguntas que merecem atenção**: uma lista só, com três filtros — todas, informação não encontrada, não esclareceu. Cada pergunta abre a resposta e os trechos que o
   assistente apontou. É onde aparecem as 39 respondidas com o Edital que não esclareceram.
3. **Como o assistente respondeu**: por tipo, com esclareceu, não esclareceu e sem avaliação.
4. **Partes do Edital mais citadas.**

**Saiu do protótipo anterior**: a tabela por semana, que não estava entre as prioridades, e a lista separada do que o Edital não informa.

**Uma resposta barrada pelo GPS não aparece com o texto**, porque ninguém a leu: conta entre as falhas.

### As palavras

| Onde | Hoje | Proposta |
|---|---|---|
| Gestão, tipo da resposta | — | **Informação não encontrada pelo assistente**, com o aviso de conferir o Edital antes de concluir que falta |
| Painel do candidato | "O Edital não traz esta informação." | **"Não encontrei esta informação no Edital."** A frase atual afirma ao candidato o que o GPS não sabe |
| Painel, privacidade | nada | "Não é preciso se identificar. A equipe da seleção pode ler as perguntas, guardadas por até 90 dias. Não escreva nome, CPF nem outros dados pessoais." |

A frase de privacidade não promete anonimato: diz quem lê, por quanto tempo, e o que não escrever. O número acompanha o prazo aprovado.

### Quem vê

A regra que já governa a gestão da comissão (`pode_gerir_comissao`): **o Gestor da unidade, ou a presidência ativa daquele Processo.** Não nasce permissão nem papel.
Três consequências, para você confirmar:

- quem só avalia na comissão **não** lê as perguntas; o publicador também não;
- o Administrador institucional não ganha acesso por ser administrador. Se precisar, recebe o papel de Gestor, com a trilha de sempre. É mais restrito do que você escreveu;
- abrir a página fica fora da trilha, como nas outras consultas do Edital, a não ser que o encarregado peça.

## 3. As entregas

| | O que traz | Tamanho | Depende de |
|---|---|---|---|
| **1. Retenção** | Duas tabelas, a soma e a exclusão na limpeza diária, o prazo num lugar só | Pequena | PRs da `256` na `main` |
| **2. Página** | A página, a frase "Não encontrei" e a de privacidade | Média | Entrega 1, porque os totais somam as duas fontes |

**Impacto nas vizinhas.** A `252` não é tocada. A `253` divide com a página pública o corpo do painel, e a frase "Não encontrei" muda também no Experimentar, que é o que se
quer. Nenhum serviço, fila, variável ou permissão novos.

**Fora:** painel institucional, exportação, assunto por IA, gráfico, e-mail.

## 4. O que continua pendente antes de abrir em produção

- **`RA-3`**: o encarregado se manifesta sobre o texto livre, o prazo e quem lê.
- **`RA-12`**: a retenção implementada com o prazo aprovado. Até lá, nada exclui as perguntas da página pública, e ela continua fechada.
- **O que o LiteLLM do Ifes guarda** das perguntas: o GPS não consegue verificar (FR-15628 da `252`). Se ele guardar por mais tempo que o GPS, a frase de privacidade fica
  incompleta. A confirmação é de quem administra o serviço, por escrito.
- Os demais requisitos da `170`, que nada aqui resolve.

## 5. O que decidir

1. A retenção pela opção C, com 90 dias como proposta ao encarregado.
2. A regra de acesso: Gestor e presidência, sem o Administrador institucional.
3. As duas frases do painel do candidato.
