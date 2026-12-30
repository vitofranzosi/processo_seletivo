# Auditoria: reaproveitar o cronograma de um Edital extraído de PDF (29/12/2026)

**Recomendação: implementar, mas num lugar só.** Uma tela "Reprogramar o Cronograma", dentro da composição do rascunho, atende a importação de PDF, o Edital anterior, o modelo da instituição e o adiamento. A conferência da importação ganha a escolha que você propôs (manter ou reprogramar) e leva a essa tela. Nada foi alterado no produto.

- Protótipo navegável: [prototipo/index.html](auditoria-reprogramacao-do-cronograma-2026-12-29/prototipo/index.html), com três cenários e as datas dos Editais reais. Abra no navegador.
- Capturas: [capturas/](auditoria-reprogramacao-do-cronograma-2026-12-29/capturas/)

## 1. O que acontece hoje

| Como o Edital começa | Recalcula as datas? | Onde se vê |
|---|---|---|
| Modelo do GPS | **Sim**, com prévia | `editais/domain/referencia.py:120` (`deslocar`) |
| Modelo da instituição | Não | `editais/application/modelos.py:535`, sem deslocamento |
| Edital anterior | Não | `reaproveitamento.py`; no banco da semente, o Edital 76/2027 nasceu com as datas do Edital de origem |
| Arquivo extraído do PDF | Não | `editais/importacao/traducao.py:418` |
| Rascunho já composto | Não | o Cronograma só tem edição data a data |

Não existe função equivalente escondida. O próprio Cronograma avisa que "o sistema não as altera nem as sugere".

**O GPS não lê PDF.** Um assistente externo lê o documento com as instruções oficiais do GPS e devolve um arquivo; o GPS importa o arquivo. Por isso não há nota de confiança: o que existe é o estado "incerto" ou "ausente", com a página e o trecho de origem.

### Como o recálculo dos modelos funciona

- **Referência**: a abertura das inscrições, declarada em cada modelo.
- **Cálculo**: não se guardam intervalos. O modelo guarda datas completas, e todas andam o mesmo número de dias corridos.
- **Horas**: ficam iguais. Início e término andam juntos, então a duração dos períodos se mantém, e Eventos simultâneos continuam simultâneos.
- **Sábado, domingo e data passada**: aparecem marcados na prévia, sem correção.
- **Feriados e dias úteis**: o GPS não tem calendário, por decisão registrada em várias specs.
- **O que não anda**: data de lei ou resolução.

### Quando as datas do PDF entram no Edital

Na conferência, o GPS mostra as datas e pergunta as horas que faltam. Elas só são gravadas no botão "Importar para o rascunho", e o rascunho precisa estar vazio.

## 2. O fluxo real, medido

Usei as oito extrações de Editais do Ifes feitas e conferidas em 16/12, sem refazer a leitura dos PDFs. Percorri no navegador a importação de quatro, para Editais de 2027, e um modelo do GPS para comparar.

| Edital | Eventos | Datas a redigitar hoje | Com a proposta |
|---|---|---|---|
| 154/2025 | 13 | 17 | 1 data, mais a conferência |
| 47/2025 | 5 | 6 | 1 data, mais a conferência |
| 28/2026 | 17 | 21 | 1 data e 2 correções de erro do próprio PDF |
| 114/2026 | 18 | 23 | 1 data, mais a conferência |
| **Os oito** | **101** | **127** | **8 datas, mais ajustes** |

No 154/2025, o Cronograma importado abre com 27 pendências: 13 datas passadas, 13 de outro ano e um impedimento, porque as inscrições já encerraram.

**Experimento.** Num banco descartável, apliquei a função dos modelos ao rascunho importado do 154/2025, com inscrições em 01/03/2027. As 27 pendências sumiram, a gravação levou 0,06 s, e Perfis, Etapas, seções e documentos ficaram idênticos.

**O que a proposta não economiza.** A importação do 154/2025 pede outras 29 decisões (16 horas, 5 cadastros de reserva, 8 de Etapas), e 22 impedimentos de outras etapas continuam. O ganho é no Cronograma, e não no Edital inteiro.

## 3. O que os Editais reais ensinaram

**3.1. O ano errado no PDF desloca tudo errado.** O 28/2026 escreve a abertura das inscrições como 07/04/**2025**; o Edital saiu em 07/04/2026. Usada como referência, essa data joga 15 dos 17 Eventos para 2028. A tela precisa acusar isso antes de calcular e deixar a pessoa corrigir. O protótipo mostra o caso.

**3.2. O texto continua com a data antiga.** Depois do deslocamento do 154/2025, a página 1 do PDF ainda diz "ingresso em fevereiro de 2026", com o curso começando em 25/05/2027 ([captura](auditoria-reprogramacao-do-cronograma-2026-12-29/capturas/experimento-pdf-pagina-1-01.png)). Seis dos oito Editais têm trecho assim: "segundo semestre de 2026", "EDITAL 14/2026" no nome do arquivo a enviar, "período de atuação: 01/04/2025 a 31/03/2026". Hoje nada avisa.

**3.3. O dia da semana importa mais que os feriados.** Se a nova abertura cai no mesmo dia da semana da original, nenhum fim de semana novo aparece. Em outro dia, a média vai de 2 a 7 datas em sábado ou domingo por Edital. Feriados nacionais atingem em média até 0,5 data por Edital. Basta a tela dizer "escolha uma segunda-feira". A mesma frase ajudaria os modelos do GPS: com abertura numa segunda, o modelo que testei pôs três Eventos em sábado e um término em domingo.

**3.4. O intervalo pode embutir um recesso.** No 154/2025, as inscrições duraram 42 dias, atravessando o Natal. Em março, os 42 dias vêm junto. O GPS não tem como saber; a pessoa ajusta na prévia.

## 4. Quais datas acompanham

| Data | Comportamento | Por quê |
|---|---|---|
| Inscrições, etapas, avaliações, resultados, recursos, convocação, matrícula, início das aulas | Anda junto | São Eventos do Cronograma |
| Publicações próprias das Etapas | Anda junto | Também são Eventos, e o vínculo é por identidade |
| Prazo de recurso do marco e validade do processo | Não precisa andar | São durações ("2 dias", "2 anos"), e não datas |
| Data de lei ou resolução | **Não anda** | É da norma citada |
| Extração da loteria do sorteio | **Não anda**; avisar | É de um concurso real. A importação não a traz; no rascunho adiado, a submissão já recusa extração anterior ao fim das inscrições |
| Data escrita em texto, nome de Perfil ou documento | **Não anda**; revisão humana | Trocar texto por conta própria mudaria a regra |
| Evento com data incerta | Fica de fora, como hoje, e listado | Não há data para deslocar |
| Evento sem hora | Anda depois que a hora é decidida | A hora já é pergunta da conferência |

Virada de ano e ano bissexto não pedem regra: a conta é em dias corridos. "Mesma data no ano seguinte" criaria o problema do 29/02 e mudaria os dias da semana.

## 5. A proposta

1. **Na conferência da importação**, uma pergunta: "É uma nova edição: reprogramar" ou "Manter as datas do documento". Se as inscrições do documento já terminaram, a primeira vem marcada; senão, a segunda. ([captura](auditoria-reprogramacao-do-cronograma-2026-12-29/capturas/proposta-1-escolha.png))
2. **Em "Reprogramar o Cronograma"**, a pessoa informa quando abrem as inscrições e vê uma tabela com o Evento, a data atual, a nova data (editável ali) e o que conferir. Nada se grava antes do botão final. ([captura](auditoria-reprogramacao-do-cronograma-2026-12-29/capturas/proposta-2-previa.png))
3. **No Cronograma**, um botão leva à mesma tela. É por ele que entram o Edital anterior, o modelo da instituição e o adiamento.

**Diferença em relação à sua hipótese.** Você sugeriu recalcular durante a importação, com o mecanismo dos modelos. Proponho escolher na importação e recalcular logo depois, no rascunho:

| | Recalcular dentro da importação | Escolher na importação, recalcular no rascunho |
|---|---|---|
| Cenários atendidos | só o PDF | PDF, Edital anterior, modelo da instituição e adiamento |
| Telas de prévia novas | uma, e outra para o adiamento | uma |
| Corrigir data errada do PDF | pede edição dentro da conferência | acontece na prévia |
| Custo para a pessoa | nenhuma tela a mais | uma tela a mais |
| Risco | — | o rascunho guarda as datas antigas entre as duas telas; se ela parar ali, os avisos de hoje continuam |

**A alternativa sem construir nada** é seguir redigitando. Ela é tolerável para um Edital de 5 Eventos e ruim para um de 18.

## 6. Implementação

| Peça | Situação |
|---|---|
| Conta do deslocamento | Existe e é pura. Sai de `referencia.py` para um módulo do cronograma, sem mudar o resultado |
| Gravação com registro na trilha, numa transação | Existe: `gravar_aplicacao` (`editais/application/aplicacao.py:19`) |
| Marcas de fim de semana e data passada | Existem em `datas_calculadas` |
| Tela de prévia com datas editáveis | **Nova. É a parte grande** |
| Marca de "muito antes do Evento anterior" | Nova, pequena |
| Pergunta na conferência da importação | Nova, pequena |

Não pede migration, dependência nem permissão nova: usa a de elaborar Edital. O fluxo dos modelos do GPS fica como está, com a conta compartilhada.

**Entrega 1**: a tela, o botão no Cronograma e a pergunta na importação. Complexidade média-baixa.
**Entrega 2**, pequena e separada: listar os trechos de texto com o ano da edição anterior. Um filtro simples, que ignora citações de norma, achou os trechos dos seis Editais; ele foi ajustado nesta mesma amostra e precisa ser provado em outros.

**Fora, de propósito**: calendário de feriados, dias úteis, ajuste automático para dia útil, troca de texto, escolha livre do Evento de referência e qualquer Edital publicado.

**Decisões anteriores.** A spec 028 proibiu o sistema de mover datas sozinho e previu que um deslocamento em bloco, "se algum dia existir", seria decisão de quem opera, com spec própria. As specs 188 e 201 adiaram o mesmo ponto. Esta seria essa spec. A frase do Cronograma "o sistema não as altera nem as sugere" precisará mudar.

## 7. Riscos e critérios de aceitação

| Risco | Resposta |
|---|---|
| Data de referência errada no documento | Acusar antes de calcular; correção é da pessoa |
| Cronograma novo com texto antigo | Dizer na prévia que o texto não muda (entrega 1); listar os trechos (entrega 2) |
| Confiar na prévia e não conferir feriado | Frase explícita; as datas passam por homologação como hoje |
| Outra pessoa altera o rascunho no meio | Recusa por revisão obsoleta, como nas outras gravações |

A entrega está pronta quando:

1. Reprogramar o 154/2025 para 01/03/2027 zera as 27 pendências do Cronograma e não altera nenhuma outra coleção.
2. Horas, ordem, durações e vínculos com Etapas ficam iguais.
3. O que se grava é exatamente o que a prévia mostra, inclusive as datas mudadas à mão.
4. O 28/2026 é acusado antes do cálculo.
5. Manter as datas dá o mesmo resultado de hoje.
6. Edital submetido, homologado ou publicado não oferece nem aceita a operação.
7. A trilha registra quem reprogramou, a data de referência antiga e a nova.
8. Um modelo do GPS aplicado antes continua reconstruível, com o mesmo resumo.
9. Funciona a 375 px e sem JavaScript.

## 8. Decisões que são suas

1. **Aprova o lugar único, com a escolha na importação?** Recomendo sim, pelos quatro cenários com uma tela.
2. **Trechos de texto com data antiga: só listar, ou também avisar na Revisão?** Recomendo começar pela lista. Avisar na Revisão alcança todo Edital, inclusive os que citam o ano anterior de propósito.

## 9. Limites desta auditoria

- Os PDFs não foram extraídos de novo; valem as extrações conferidas em 16/12.
- Nenhuma pessoa da equipe testou o protótipo.
- O Edital anterior foi verificado pela semente de demonstração, e o modelo da instituição, só pelo código.
- Não verifiquei se a agenda das Etapas pode existir num rascunho. A spec precisa responder: se puder, ela não anda com o Cronograma.
- Na contagem de feriados entraram só os nacionais de 2027 e o Carnaval.
- As capturas mostram os campos em mês/dia por causa do navegador de teste; o formato segue o sistema de quem usa.

**Achado à parte.** O detalhe do modelo do GPS mostra nomes internos em inglês: "no locality do Perfil", "no compensation do Perfil". A tradução em `referencia.py:316` não cobre esses campos.

Os números saem de `scripts/medir_deslocamento.py` e `scripts/experimento_no_rascunho.py`, na pasta desta auditoria.

**Complemento de 29/12, mesmo dia.** O [estudo da composição por duração](estudo-composicao-por-duracao-2026-12-29.md) mediu pares reais de Editais e corrige a tabela do item 2: os intervalos também costumam mudar entre edições, e "1 data, mais a conferência" vale só para quem os mantém. A agenda das Etapas, em aberto no item 9, foi verificada: ela só existe sobre a versão publicada, nunca num rascunho.
