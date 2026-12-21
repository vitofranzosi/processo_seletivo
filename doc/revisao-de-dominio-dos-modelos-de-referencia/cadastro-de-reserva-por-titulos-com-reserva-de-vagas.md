# Revisão de domínio — modelo 6: Cadastro de reserva por títulos, com reserva de vagas por ordem de convocação

> **Status: Aprovada pelo usuário em 21/12/2026.** As respostas foram **propostas pelo agente**, cada
> uma com a cláusula ou a evidência que a sustenta, e **aprovadas pelo usuário em bloco**, junto com as
> dos outros modelos da primeira leva, na resposta "Aprovar e fazer merge" ao PR #672 (comunicada pela
> sessão da spec 201). As **respostas recomendadas** abaixo são, desde então, as respostas desta
> revisão de domínio; o texto delas não foi reescrito.
> A M6-1, a M6-2 e a M6-5 foram decididas pelo usuário antes da aprovação, também em 21/12.

| | |
|---|---|
| **Modelo** | `cadastro-de-reserva-por-titulos-com-reserva-de-vagas`, versão 1 (a lançar) |
| **Edital de referência** | Edital 89/2026 do Cefor/Ifes — cadastro de reserva de Mediadores Pedagógicos (UAB/CAPES) |
| **Família** | B2 · 86 publicações no acervo inventariado em 16/12 — a maior família do acervo |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M6-1 a M6-8) |
| **Fontes** | [catálogo de 16/12, modelo 6](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-089-2026.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) · spec `184`, a resposta institucional sobre a ordem de convocação (nona decisão) |
| **O que foi reescrito** | [reescritas/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json](reescritas/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json) · [metadados/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json](metadados/cadastro-de-reserva-por-titulos-com-reserva-de-vagas.json) |
| **Prévia do derivado** | [PDF](previas/previa-cadastro-de-reserva-por-titulos-com-reserva-de-vagas-v1.pdf) · [texto](previas/previa-cadastro-de-reserva-por-titulos-com-reserva-de-vagas-v1.txt) — 18 páginas, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 |
| **Quem aprovou** | o usuário, em 21/12/2026, em bloco com os outros modelos da leva |

**O que o modelo é, em uma frase.** Dois códigos de inscrição (Perfis), só de cadastro de reserva;
análise documental, Prova de Títulos por barema e entrevista de verificação dos candidatos pretos e
pardos; a convocação segue uma sequência de 50 posições entre ampla, PcD, PPIQ e PTT, que recomeça da
1ª depois da 50ª.

**Uma observação antes das perguntas.** O 89/2026 é edital UAB, como o 14/2026 e o 114/2026, que
saíram da leva pelos grupos de prioridade. **O 89 não os tem**: o art. 20 da Portaria CAPES nº
309/2024 fala de Professor Formador e de Professor Conteudista, e o Mediador Pedagógico não é nenhum
dos dois; o edital não cria grupo nenhum.

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte o aplica, submete,
confere o quadro, a sequência de 50 posições e a regra de fim, e classifica quatro fictícios com os
dois critérios de desempate (FR-10430). **Passar na suíte prova compatibilidade, e não adequação**
(FR-10433).

---

## As perguntas decididas

### M6-1 — As posições de indígenas e de quilombolas

> **Resposta: PPIQ única — decidida pelo usuário em 21/12.** As posições que o 89/2026 dava a
> indígenas (9ª e 39ª) e a quilombolas (26ª) são posições PPIQ, como no sistema, que tem uma lista só.
> **Já aplicada**: o texto do item 12.2 diz "PPIQ" em todas as posições da lista — também nas que o
> edital marcava "(Pretos/Pardos)", porque o sistema chama ali qualquer candidato PPIQ, e o texto que
> dissesse outra coisa voltaria a divergir dele —, e acrescenta que "as posições PPIQ alcançam pretos,
> pardos, indígenas e quilombolas, numa lista só". O parágrafo da reversão entre submodalidades passou
> a falar da PPIQ como um todo ("na hipótese de inexistência de candidatos habilitados na modalidade
> PPIQ, as vagas serão revertidas à Ampla Concorrência"), e o número do decreto, que a extração tinha
> cortado na quebra de linha, voltou ("Decreto nº 12.536/2025").

**O aviso que fica.** A primeira limitação do modelo, no detalhe, diz que uma Unidade obrigada por
norma a separar os subgrupos não pode usar o modelo assim — a separação depende da `158`, ainda em
rascunho. Como no modelo 4, o banner do derivado não mostra texto livre (FR-10451), e o aviso mora no
detalhe.

**Quem entra e quem sai.** Na 9ª posição, o 89/2026 chamaria o primeiro indígena da lista; o modelo
chama o primeiro da lista PPIQ, que pode ser preto, pardo, indígena ou quilombola. Se a lista PPIQ
tiver um candidato pardo com 85 pontos e um indígena com 70, a 9ª convocação é do pardo.

### M6-2 — O que acontece depois da 50ª posição

> **Resposta: a tabela recomeça da 1ª — decidida pelo usuário em 21/12.** É a resposta institucional
> que a spec `184` registrou (nona decisão, item 4: "Depois da última posição, a tabela recomeça da
> 1ª"). **Já aplicada**: o texto diz "Depois da 50ª posição, a ordem recomeça da 1ª", e o Perfil
> declara a regra de fim "recomeça do início". Deixa de ser interpretação. A suíte confere a
> sequência inteira e a regra no derivado.

---

## Perguntas comuns

### C-1 — Hora

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro; "após as 16 h" do resultado final
> fica no texto.

### C-2 — Distâncias

> **Resposta recomendada:** **aceito a proposta** — as do 89/2026; não há sorteio.

### C-3 — Trechos próprios do Cefor

> **Resposta recomendada:** a espécie da tabela, depois da reescrita.

| Trecho do 89/2026 | Depois da reescrita | Resposta recomendada |
|---|---|---|
| "A diretora do Centro de Referência… (Cefor)"; "cursos… do Cefor/Ifes"; "atuar no Cefor/ Ifes"; "a Coordenação da UAB" do Cefor | "A Direção-Geral desta Unidade…"; "da Unidade"; "a coordenação da UAB na Unidade" | reescritos |
| as páginas do Cefor e do Ifes, onde o texto as cita | "página deste processo seletivo" | reescritos |
| "ANEXO III – QUADRO DE PERFIL", em cinco lugares | "o quadro de Perfis deste Edital" | reescrito — é o quadro que o GPS publica |
| o Adobe Flash Player | retirado | reescrito — descontinuado em 2020 |
| os dois códigos (TADS, Ciência da Computação e Educação), o Campus de Alegre, a bolsa de R$ 1.100,00 | mantidos | **exemplo a substituir** |
| os cursos do Cefor exigidos ou pontuados ("Formação de Mediadores Pedagógicos em EaD", o MOOC e o endereço dele, "Moodle 4 para Educadores") | mantidos | **exemplo a substituir** |
| a Portaria CAPES nº 309/2024 e as que a alteram; a Lei nº 15.142/2025 e o Decreto nº 12.536/2025 (PPIQ); o Decreto nº 9.508/2018 (PcD) | mantidos | **vale para a instituição** — normas federais; a revisão confere as versões vigentes |

### C-4 — Anexos esperados

> **Resposta recomendada:** **ANEXOS II, IV, VI, VII, X e XI** como anexos esperados; o Anexo I
> reescrito para o Cronograma e o Anexo III para o quadro de Perfis.
> **Por quê:** os seis são formulários da Unidade (ficha de inscrição, ficha de avaliação dos
> títulos, declaração de atuação e disponibilidade, e as três autodeclarações); nenhum é distribuído
> (Q-MR-5).

### C-5 — Limitações conferidas

> **Resposta recomendada:** **aceito** — as que ficam são aceitáveis.
> **Por quê:** a [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md) registra que a das
> submodalidades **mudou** (decisão de 21/12) e que a do fim da sequência **foi resolvida** pela
> resposta institucional da `184`; as outras três (PTT sem Regra Normativa, seis documentos com
> condição, o limite de três para a entrevista só no texto) estão confirmadas e não mudam a ordem.
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441).

---

## Perguntas do modelo 6

### M6-3 — Entrevista de verificação

> **Resposta recomendada:** **aceito a proposta** — restrita à PPIQ; o indeferido sai da reserva e
> segue na ampla; o ausente é eliminado.
> **Por quê:** itens 4.11 (o indeferido concorre só à ampla) e 4.13 (o não comparecimento
> desclassifica), do edital. A suíte confere os dois efeitos no derivado.

### M6-4 — Desempate **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — 1º o mais idoso; 2º a maior experiência em
> mediação pedagógica em EaD, em meses.
> **Por quê:** item 6.2.5, alíneas a e b. O item 10.2 escreve a alínea b como "docência em EaD": a
> divergência é do edital de origem, e o modelo segue o 6.2.5, que é o capítulo da classificação. A
> alínea c (os cursos do Cefor) fica no texto: o fato do GPS é data ou número.
> **Quem entra e quem sai:** Bia e Caio empatam com 70 pontos e a mesma idade; Caio tem 20 meses de
> mediação, Bia 5, e Caio fica à frente. Ana, mais nova que os dois, fica atrás deles.
> **Se for outra (a alínea b do 10.2):** o segundo critério contaria a docência, e não a mediação.

### M6-5 — Cadastro, corte e a vaga reservada sem candidato

> **Resposta recomendada (cadastro e corte):** **aceito a proposta** — ilimitado, sem vaga imediata;
> alvo: o quadro (zero em cada lista); admite continuação.
> **Por quê:** itens 7.1 ("cadastro reserva", sem número), 10.1 e 10.3. Sem vaga imediata, ninguém
> fica dentro do corte na classificação; a convocação acontece pela sequência, conforme as vagas
> surgem.

> **Resposta (a vaga reservada sem candidato): o Perfil declara a reversão por esgotamento —
> decidida pelo usuário em 21/12.** **Já aplicada** aos dois Perfis do `v1.json`.

**Por quê.** O item 7.6 do 89/2026 escreve: "Na falta de candidatos PcD, PPIQ e PTT serão convocados
os candidatos de Ampla Concorrência, conforme classificação." O Perfil de 16/12 não declarava
reversão, e pela regra da `184` (FR-8611), sem reversão declarada, a vaga destinada a uma lista sem
quem a ocupe fica parada no recorte: o Edital publicado prometeria o que o sistema não faz. **A
espécie é a que a redação descreve**: "na falta de candidatos" é a lista que não tem mais ninguém a
ocupar — **por esgotamento** —, e não a quantidade não preenchida com gente na lista, que seria por
saldo (016, D-007; FR-251: a espécie é declarada, e nunca padrão).

**Conferido contra a `184`.** A sequência destina cada vaga a um recorte pela posição livre de menor
número e consome a posição; se o recorte não tem quem ocupar, a reversão publicada cede a vaga à ampla
na apuração (`ocupacao/application/emissao.py`). **A reversão não devolve nem consome posição**: o
caso novo de `tests/integration/ocupacao/test_acrescimo_no_perfil.py`
(`test_com_reversao_publicada_por_esgotamento_a_vaga_sai_pela_apuracao`) o prova com a reversão
publicada por esgotamento — a suíte já provava com a transcrita, por saldo. A verificação do modelo
confere a espécie declarada nos dois Perfis do derivado.

**Quem entra e quem sai.** A 2ª posição é PcD, e a lista PcD do código não tem ninguém habilitado: a
vaga vai ao próximo da ampla, na ordem dos títulos. Sem a reversão, ela ficaria sem ninguém até uma
Retificação. A posição seguinte da sequência (a 3ª, PPIQ) continua sendo a próxima — a reversão não
a toma.

### M6-6 — Caráter das Etapas

> **Resposta recomendada:** **aceito a proposta** — análise documental eliminatória; Prova de Títulos
> classificatória (itens 6.1.2 e 6.2; o edital não dá nota mínima).

### M6-7 — PTT, o limite para a entrevista e o recurso

> **Resposta recomendada:** **aceito a proposta** — a lista PTT sem Regra Normativa (o edital só dá
> percentual para o conjunto das reservas); o limite de três convocados por código para a entrevista
> (item 4.12) no texto; recurso de 3 dias corridos (o Cronograma).

### M6-8 — Anexos esperados

> **Resposta recomendada:** ver C-4.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida**: a M6-1, a M6-2 e a M6-5 pela decisão do
  usuário, as outras pela resposta recomendada. **Aprovado pelo usuário em 21/12/2026.**
- [x] **As respostas aplicadas** ao `v1.json`: a reescrita, a tabela com a PPIQ e o recomeço, a
  reversão por esgotamento nos dois Perfis, os trechos, os seis anexos esperados e o efeito esperado de cada código e de cada Etapa.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro. Apresentada ao usuário com este registro, aprovado em 21/12/2026.
- [x] **A entrada no catálogo** com `revisao_de_dominio` apontando este registro, e a verificação da
  suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 6.
