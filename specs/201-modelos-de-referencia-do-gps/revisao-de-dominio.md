# Roteiro da revisão de domínio — 201

*21/12/2026. "Revisão de domínio", sozinha, é pendência vaga. Este roteiro a transforma em perguntas
fechadas, cada uma com um exemplo, a consequência de cada resposta e a **proposta** — o valor que o
trabalho de 16/12 adotou, com a cláusula que o sustenta. Quem revisa responde a cada pergunta; o
modelo entra no catálogo com as respostas aplicadas (tarefas T049 a T051).*

**Fontes.** As perguntas de cada modelo saem das linhas de natureza "interpretação" da tabela "O que
foi decidido além do arquivo" e das "Limitações conhecidas" do
[catálogo de 16/12](../../doc/biblioteca-de-modelos-2026-12-16/catalogo.md), e das advertências da
construção (`doc/biblioteca-de-modelos-2026-12-16/evidencias/construcao/`). As de "exigência do GPS"
não são perguntas: o GPS não admite outra resposta.

**Como responder.** Para cada pergunta: **aceito a proposta**, **outra resposta** (qual) ou **fora**
— quando a resposta muda quem é selecionado e o modelo não consegue representá-la, o modelo sai da
leva como registro (FR-10441).

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte faz isso a cada execução
(FR-10430). Confere se o que o modelo decide é o que um certame daquela família deve decidir.

---

## Perguntas comuns a todos os modelos

### C-1 — A hora dos Eventos que o edital publica só com a data

- **O que se decide:** o edital diz "inscrições de 10/03 a 20/03" sem hora; o GPS exige hora.
- **Proposta:** o dia inteiro, de 00h00 a 23h59 (exigência do GPS; a resposta que não encurta prazo).
- **Exemplo:** as inscrições fecham em 20/03 às 23h59, e não às 18h.
- **Consequência de outra resposta:** uma hora de expediente (por exemplo, 17h) fecha o prazo mais
  cedo e precisa estar escrita no texto; o modelo passa a trazê-la em cada Evento de prazo.

### C-2 — A distância de cada Evento até a abertura das inscrições

- **O que se decide:** com a âncora, cada data vem na mesma distância do edital de referência.
- **Proposta:** as distâncias do edital de referência, como estão.
- **Exemplo (modelo 1):** o sorteio cai 3 dias depois do fim das inscrições; o resultado preliminar,
  depois da análise documental.
- **Consequência:** distância curta demais para a extração da Loteria Federal impede o sorteio (o
  achado de 16/12 sobre o calendário histórico): a revisão confirma que a distância entre o fim das
  inscrições e o sorteio cabe numa extração de quarta ou sábado.

### C-3 — Cada trecho próprio do Cefor que ficou no texto

- **O que se decide:** para cada trecho que a reescrita manteve, se ele **vale para a instituição** ou
  é **exemplo a substituir** (FR-10450).
- **Exemplos:** a Resolução do Conselho Superior do Ifes que fundamenta a reserva de vagas — vale
  para a instituição; "cefor.ifes.edu.br" e "canal do Ifes/Cefor no YouTube" — exemplo a substituir;
  "eleições de 2024" no comprovante eleitoral — exemplo a substituir.
- **Consequência:** "vale para a instituição" diz à Unidade que não precisa trocar; se estiver
  errado, outra Unidade publica uma norma que não a alcança. "Exemplo a substituir" vai para a lista
  do banner; se não for trocado, sai publicado (D-008).

### C-4 — Os anexos esperados

- **O que se decide:** para cada formulário que o edital de referência anexava, se ele continua
  necessário e o que precisa conter (FR-10456).
- **Exemplo:** o termo de consentimento para tratamento de dados pessoais (58/2026, Anexo III).
- **Consequência:** "necessário" o lista no banner como anexo a acrescentar, e o texto o cita pelo
  rótulo; "dispensável" tira a remissão do texto.

### C-5 — As limitações conferidas

- **O que se decide:** se cada limitação, no estado que a conferência técnica registrou (confirmada,
  resolvida, mudou), é aceitável no modelo.
- **Consequência:** a limitação que muda quem é selecionado e não pode ficar no texto tira o modelo da
  leva (FR-10441).

---

## Modelo 1 — Ingresso em curso por sorteio, sem reserva de vagas (58/2026)

| # | O que se decide | Proposta (16/12) | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M1-1 | Tamanho do cadastro de reserva | **Ilimitado**. Itens 6.9 e 6.11: suplentes chamados pela ordem do sorteio, sem número máximo, inclusive em nova oferta dentro da validade | 40 inscritos para 20 vagas: os 20 de fora formam o cadastro | Limitado a N: o candidato N+1 do sorteio não é chamado nem em nova oferta |
| M1-2 | Recurso do resultado do sorteio e da análise documental | **Admite, 3 dias corridos** da divulgação. Item 7.1 e cronograma (linhas 7 e 8) | resultado em 10/04, recurso até 13/04 | Dias úteis ou outro prazo mudam a data do resultado final |
| M1-3 | Forma de convocação | **Por publicação**. Item 6.11; o e-mail do item 8.3 é só para regularização | a convocação sai na página do processo seletivo | Por e-mail individual muda quem tem de ser avisado e quando o prazo corre |
| M1-4 | Requerimento de Matrícula | **Documento exigido comum**, e não o Requerimento nativo do GPS (limitação) | o candidato anexa o requerimento preenchido | O nativo (`189`) gera o requerimento pelo GPS; muda a etapa Inscrição do modelo |
| M1-5 | Alistamento militar só de candidatos do sexo masculino | **Fica fora** (o GPS só admite condição em documento da convocação) | — | Obrigatório a todos exigiria de quem não deve; facultativo deixaria de exigir de quem deve |
| M1-6 | Turmas de um mesmo curso | **Só como Eventos de início**; o Perfil guarda o total | 1ª turma em março, 2ª em agosto, 20 vagas no total | Um Perfil por turma muda a concorrência: o candidato escolhe a turma ao se inscrever |
| M1-7 | Anexos esperados | Termo de consentimento para tratamento de dados pessoais (Anexo III); o Anexo I (cronograma) se reescreve; o Anexo II do edital não é citado no texto da construção | — | — |

## Modelo 2 — Chamada pública com cadastro por sorteio e documentos na convocação (69/2026)

| # | O que se decide | Proposta (16/12) | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M2-1 | Tamanho do cadastro de reserva | **Ilimitado**. Itens 7.1 e 7.2: convocados enquanto houver vaga e prazo no calendário acadêmico | 12 vagas remanescentes, 50 inscritos: 50 no cadastro | Limitado: chamada nova quando o cadastro se esgota |
| M2-2 | Recurso contra o resultado do sorteio | **Não admite** — é do edital (só a impugnação, item 8.2). Confirmar que a ausência é desejada no modelo | — | Admitir acrescenta Eventos de recurso e resultado ao Cronograma |
| M2-3 | Reclassificação de quem perde o prazo de entrega (item 6.3) | **Só no texto** (limitação) | o faltoso volta ao fim da lista depois de esgotada | Sem representação, quem conduz faz à mão; se for regra central, o modelo sai |
| M2-4 | Entrega presencial e por procurador | **Documentos da convocação**, com a procuração como anexo esperado | — | — |
| M2-5 | Anexos esperados | Documentos para matrícula (Anexo I) se reescrevem para os documentos da convocação; Procuração (Anexo II) é anexo esperado | — | — |

## Modelo 3 — Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação (28/2026)

| # | O que se decide | Proposta (16/12) | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M3-1 | Tamanho do cadastro de reserva | **Ilimitado**. Item 8.11 | — | Como M1-1 |
| M3-2 | Caráter dos três procedimentos (análise documental, verificação da autodeclaração, verificação PcD) | **Três Etapas decisórias, eliminatórias e não classificatórias**. Itens 6, 7 e 8.3; o edital não usa as palavras | indeferido na análise documental sai do certame | Classificatória muda a ordem; não eliminatória mantém quem foi indeferido |
| M3-3 | Efeito do "não elegível" na verificação PcD | **Sai da reserva e segue na ampla**. Itens 7.2, 7.3 e 4.3.1; o edital não escreve o efeito | candidata sorteada em 3º na lista PcD, não elegível, segue na posição dela na ampla | "Eliminado do certame" tira a candidata também da ampla |
| M3-4 | Recurso do sorteio e da análise documental | **2 dias corridos**. Item 9.1 e cronograma (linhas 8 e 9) | — | Como M1-2 |
| M3-5 | Forma de convocação | **Por publicação**; o edital não declara com estas palavras | — | Como M1-3 |
| M3-6 | Unanimidade da comissão de verificação | **Não configurada**: o edital não diz quantos avaliam (limitação) | — | Configurar N pareceres e unanimidade muda quem é deferido quando um avaliador diverge |
| M3-7 | Sequência de convocação das vagas que surgirem depois | **Não declarada** (limitação; o GPS advertiu 7 vezes) | vaga aberta por desistência: chamar da ampla ou da reservada? | Sem sequência, quem conduz decide caso a caso; com ela, o GPS decide |
| M3-8 | Documentos só de candidatos indígenas, e o alistamento militar | **Fora** (condição em documento da inscrição) | — | Como M1-5 |
| M3-9 | Anexos esperados | Requerimento de matrícula (Anexo II; ver M1-4), autodeclaração e documentos da verificação (Anexos III e IV), termo de dados pessoais (Anexo VI); o Anexo I se reescreve | — | — |

## Modelo 5 — Seleção de bolsistas por títulos e entrevista, com vagas por código (14/2026)

| # | O que se decide | Proposta (16/12) | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M5-1 | Caráter da Prova de Títulos | **Classificatória, não eliminatória**: o edital a chama de "classificatória e eliminatória" sem nota mínima; elimina-se pelo corte para a Entrevista | 30 inscritos num código: os 10 melhores nos títulos vão à Entrevista | Eliminatória exige nota mínima, que o edital não tem: a publicação recusa |
| M5-2 | Caráter da Entrevista | **Classificatória, não eliminatória**; a falta desclassifica (item 6.3) | — | Com nota mínima, quem tira abaixo sai mesmo dentro das vagas |
| M5-3 | Marco da classificação final | **Média dos títulos e da entrevista com pesos iguais; alvo: as vagas do código; excedente 9; sem continuação**. Itens 9.1 e 9.3 | 1 vaga: 10 entrevistados, lista final de 10 | Outro excedente muda quantos são entrevistados |
| M5-4 | Cadastro de reserva | **Limitado aos 9 do corte** | o 11º nos títulos nunca é chamado, mesmo com desistências | Ilimitado exigiria entrevistar mais gente depois |
| M5-5 | Recursos | **Títulos: 3 dias; classificação final: 2 dias** (cronograma) | — | Como M1-2 |
| M5-6 | Grupos de prioridade (docente do campus, de outros campi, externo) | **Fora**: o corte não distingue grupo (limitação) | um externo com mais pontos passa à frente de um docente do campus | **Este é o candidato mais provável a tirar o modelo da leva**: se a prioridade por grupo decide quem é entrevistado, ela muda quem é selecionado (FR-10441). Alternativa: um Perfil por grupo, que muda o modelo |
| M5-7 | Terceiro critério de desempate (ter feito o curso no Moodle) | **Fora**: o fato declarado do GPS é data ou número | — | Sem ele, o empate que chega ao terceiro critério vai ao critério seguinte do GPS |
| M5-8 | A ficha de avaliação que o candidato preenche (Anexo IV) | O quadro de perfil (Anexo III) se reescreve para os Perfis, e as fichas dos títulos (IV) e da entrevista (V) para o barema das Etapas. **Pergunta:** o candidato continua preenchendo a ficha com a pontuação que reivindica (capítulo 5 do edital), como formulário? | o candidato marca 12 pontos de experiência e anexa os comprovantes | Sim: a ficha vira anexo esperado. Não: a remissão sai do texto, e a banca pontua só pelo barema |

## Modelo 8 — Seleção de bolsista de pesquisa ou extensão por carta e entrevista (47/2025)

| # | O que se decide | Proposta (16/12) | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M8-1 | Caráter da Entrevista | **Classificatória, não eliminatória**. Item 4.1; não há nota mínima | — | Como M5-2 |
| M8-2 | Ordem e corte | **Pontuação da Entrevista; alvo: as vagas; admite continuação**. Itens 4.1, 5.1 e 7.4 | — | Sem continuação, as convocações posteriores dentro da validade não acontecem |
| M8-3 | Desempate | **1º maior experiência no projeto; 2º maior experiência na área; 3º o mais idoso**. Item 4.2 | dois candidatos com 8,5: vence quem tem mais meses no projeto | **Pergunta de norma:** o Estatuto da Pessoa Idosa manda que, em concurso público, o primeiro critério de desempate seja a idade mais elevada. Se a instituição entender que ele alcança esta seleção, "o mais idoso" sobe para primeiro para quem tem 60 anos ou mais, e muda quem é selecionado |
| M8-4 | Unidade da "maior experiência" | **Número inteiro, com a unidade escrita no rótulo** (meses?) | — | Anos e meses dão ordens diferentes entre 11 e 12 meses |
| M8-5 | Cadastro de reserva | **Ilimitado**. Itens 6.1 e 7.4 | — | Como M1-1 |
| M8-6 | Declaração da chefia imediata, só de servidor do Ifes | **Fora como documento**; anexo esperado (Anexo III) | — | Como M1-5 |
| M8-7 | Comprovantes dos requisitos | **Um documento genérico, a desdobrar** (o edital não os lista) | — | A Unidade desdobra; a revisão diz se o genérico serve de exemplo |
| M8-8 | Anexos | Os critérios da entrevista (Anexo II) se reescrevem para o barema; a declaração da chefia (Anexo III) é anexo esperado (M8-6); o Anexo I se reescreve | — | — |

---

## Decisões do usuário de 21/12 que mudam a leva

*Tomadas depois da preparação dos registros dos modelos 1, 2, 3, 5 e 8 (spec, Clarifications,
sessão de 21/12). Elas respondem às perguntas marcadas **decidida** abaixo; as outras perguntas dos
modelos 4 e 6 seguem como as dos outros: resposta recomendada pelo agente. **As respostas dos seis
modelos da leva foram aprovadas pelo usuário em bloco em 21/12/2026**, e cada registro diz isso.*

- **Os modelos 5 e 7 saem.** O 14/2026 e o 114/2026 seguem o art. 20 da Portaria CAPES nº 309/2024,
  que põe os docentes efetivos do campus à frente na convocação para a Etapa, e o GPS não representa
  grupos de prioridade. A M5-6 está respondida: **fora** (FR-10441). Os dois esperam uma spec dos grupos
  de prioridade.
- **O modelo 4 entra sem a reserva da SECTI** (M4-1).
- **O modelo 6 entra com a PPIQ única e a tabela que recomeça da 1ª** (M6-1 e M6-2), **e declara a
  reversão da vaga reservada à ampla**, como o item 7.6 do 89/2026 escreve (M6-5).

A leva fica com os modelos **1, 2, 3, 4, 6 e 8**.

## Modelo 4 — Ingresso em curso por análise de títulos, com reserva de vagas (154/2025)

| # | O que se decide | Proposta | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M4-1 | A reserva para professores da SECTI dentro de cada polo | **Decidida (21/12): fora.** É convênio do Cefor; o quadro é o do público geral (25 de ampla, 2 PcD e 9 PPI por polo), e o detalhe diz que reserva a um público específico pede Perfis separados | o Polo Alegre tem 36 vagas, e não 40 | Somar as duas partes, como em 16/12, dava 3 PcD onde o percentual dá 2, e perdia a reserva da SECTI de qualquer jeito |
| M4-2 | Desempate | **1º maior experiência profissional no perfil, em meses; 2º o mais idoso** (item 6.4, do edital) | dois candidatos com 72 pontos: vence quem tem mais meses de experiência | A idade em primeiro inverte a ordem entre o mais experiente e o mais velho |
| M4-3 | Ordem e corte | **Pontuação da Prova de Títulos; alvo: a linha do quadro; governa a análise documental; admite continuação; sem excedente** (itens 6.1 a 6.3 e 11.2) | — | Um excedente analisaria documentos de suplentes de imediato |
| M4-4 | Reversão | **Por saldo**: a vaga reservada não preenchida vai à ampla (item 4.3, do edital) | — | Por esgotamento, a vaga só reverte quando a lista não tem aprovado |
| M4-5 | Efeito das verificações PPI e PcD | **Sai da reserva e segue na ampla**, também na ausência (item 7.9.16; a ausência e a verificação PcD são interpretação) | — | Eliminar tira o candidato também da ampla |
| M4-6 | Caráter das Etapas | **Títulos classificatória; as três verificações eliminatórias** (interpretação: o edital não declara) | — | — |
| M4-7 | Cadastro, recurso e convocação | **Ilimitado; 2 dias corridos; por publicação** (item 11.2 e o Cronograma) | — | Como M1-1, M1-2 e M1-3 |
| M4-8 | Anexos esperados | **II, III, V, VI, VII, VIII, IX e X**; o Anexo I reescrito para o Cronograma | — | — |

## Modelo 6 — Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação (89/2026)

| # | O que se decide | Proposta | Exemplo | Consequência de outra resposta |
|---|---|---|---|---|
| M6-1 | As posições de indígenas (9ª e 39ª) e de quilombolas (26ª) | **Decidida (21/12): PPIQ única**, e o texto diz PPIQ nessas posições. Uma Unidade obrigada por norma a separar os subgrupos não pode usar o modelo assim (a separação depende da `158`) | na 9ª posição é chamado o primeiro da lista PPIQ, seja preto, pardo, indígena ou quilombola | Separar exige uma linha por subgrupo no quadro, que a `158` ainda não traz |
| M6-2 | O que acontece depois da 50ª posição | **Decidida (21/12): recomeça da 1ª**, a resposta institucional que a spec `184` registrou (nona decisão, item 4); o texto o diz | a 51ª convocação é de ampla concorrência, como a 1ª | — |
| M6-3 | Entrevista de verificação (pretos e pardos) | **Restrita à PPIQ; indeferido sai da reserva e segue na ampla; ausente é eliminado** (itens 4.11 e 4.13, do edital) | — | — |
| M6-4 | Desempate | **1º o mais idoso; 2º maior experiência em mediação pedagógica em EaD, em meses** (item 6.2.5; o 10.2 escreve "docência em EaD", divergência do próprio edital) | — | A ordem do 10.2 mudaria o fato do segundo critério |
| M6-5 | Cadastro, corte e a vaga reservada sem candidato | **Ilimitado, sem vaga imediata; alvo: o quadro (zero); admite continuação** (itens 7.1, 10.1 e 10.3). **Decidida (21/12): o Perfil declara a reversão por esgotamento**, que o item 7.6 escreve ("Na falta de candidatos PcD, PPIQ e PTT serão convocados os candidatos de Ampla Concorrência"); a reversão não devolve nem consome posição da sequência (FR-8611) | a posição PcD sem ninguém na lista PcD: a vaga vai ao próximo da ampla | Sem reversão declarada, a vaga fica parada no recorte, e o Edital publicado prometeria o que o sistema não faz |
| M6-6 | Caráter das Etapas | **Análise documental eliminatória; títulos classificatória** (itens 6.1.2 e 6.2, do edital) | — | — |
| M6-7 | PTT, limite de três para a entrevista e recurso | **PTT sem Regra Normativa; o limite fica no texto; 3 dias corridos** | — | — |
| M6-8 | Anexos esperados | **II, IV, VI, VII, X e XI**; o Anexo I reescrito para o Cronograma e o Anexo III (quadro de perfil) para o quadro de Perfis | — | — |

## O que encerra a revisão de cada modelo (evidência)

A revisão de um modelo está encerrada quando existem os quatro, e só então ele entra no catálogo:

1. **O registro respondido** em `doc/revisao-de-dominio-dos-modelos-de-referencia/<chave>.md`: cada
   pergunta comum (C-1 a C-5) e do modelo, com a resposta e, quando não é a proposta, o motivo; o nome
   e o papel de quem revisou (Q-MR-6) e a data.
2. **As respostas aplicadas** no `v1.json` do modelo, antes do lançamento — enquanto a versão não
   foi registrada, o arquivo ainda se edita.
3. **A prévia do documento** de um derivado do modelo, lida por quem revisou, guardada junto do
   registro.
4. **A entrada no catálogo** com `revisao_de_dominio` apontando o registro, e a verificação da suíte
   (FR-10430) verde com o arquivo final.

Uma resposta "fora" encerra a revisão do modelo com o registro e sem a entrada no catálogo (FR-10441).
