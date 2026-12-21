# Conferência das limitações dos modelos de referência — dezembro de 2026

*21/12/2026, sobre a `main` em `a67a5b34` (depois da `201` implementada, #665). Spec 201, tarefa T043
(FR-10440, research T-013). **Trabalho técnico, contra o código**: diz se cada limitação que o estudo
de 16/12 registrou continua de pé na versão atual do GPS — *confirmada*, *resolvida* (com a feature
que a resolveu) ou *mudou* (com o que mudou). Se a limitação é aceitável no modelo é a pergunta C-5 da
revisão de domínio, e não desta nota.*

## Como foi feita

1. **O que mudou no GPS desde 16/12.** O estudo foi feito sobre `6d9fcb3b`. Entraram depois, na
   `main`: a `192` (comunicados), a `193` (CPF coincidente em todo Edital), a `194` (suspensão das
   inscrições), a `195`, a `196` (publicação das inscrições e Minhas atividades), a `197`, a `198`
   (continuidade), a `199` (modelos de etapa e a advertência da Etapa classificatória fora dos marcos),
   a `200`, a `201` (este catálogo) e a `202` (o instante do sorteio por data e hora). Das regras que a
   publicação confere (`editais/domain/validation.py`), mudaram três: a da `193` saiu (a regra de CPF
   coincidente deixou de ser configuração do Edital), a da `199` entrou (advertência), e a régua do
   período ganhou o parâmetro da suspensão da `194`, que não muda as datas que ela confere. A `202`
   mexe só na tela: "o que a validação aceita não muda".
2. **Cada modelo reconstruído com o GPS de hoje.** Pelo roteiro `backend/scripts/gerar_modelo_de_referencia.py`
   (T042), num banco descartável: a importação oficial do arquivo-modelo de 16/12, com as respostas do
   catálogo de 16/12, e a composição da Classificação pelo `replace_draft`. **Os sete (os cinco da primeira proposta e o 4 e o 6, que entraram por decisão de 21/12) se compuseram
   sem recusa.**
3. **Os achados da submissão, comparados com os de 16/12.** Os de hoje (`validate_for_publication`
   sobre o rascunho) contra os que a construção de 16/12 gravou
   (`doc/biblioteca-de-modelos-2026-12-16/evidencias/construcao/`):

   | Modelo | Achados iguais a 16/12 | O que mudou |
   |---|---|---|
   | 1 — sorteio sem reserva (58/2026) | as 28 advertências, código a código | + o impeditivo da extração do sorteio |
   | 2 — chamada pública por sorteio (69/2026) | as 4 advertências | + o impeditivo da extração do sorteio |
   | 3 — sorteio com reserva (28/2026) | as 41 advertências | + o impeditivo da extração do sorteio |
   | 5 — títulos e entrevista (14/2026) | as 28 advertências | nada |
   | 8 — carta e entrevista (47/2025) | as 9 advertências | nada |
   | 4 — títulos com reserva (154/2025) | 37 das 49 advertências | **saem os 5 avisos de quadro diferente do percentual** (a decisão da SECTI, abaixo); os anexos citados caem de 7 para 4 avisos com a reescrita |
   | 6 — cadastro de reserva por títulos (89/2026) | 12 das 23 advertências | os anexos citados caem de 11 para 3 avisos com a reescrita; a reversão declarada (M6-5) não acrescenta achado |

   **O impeditivo novo não é regra nova**: em 16/12 a base de cada modelo de sorteio era composta com
   uma extração estimada, para poder ser publicada; o modelo de referência não traz extração nenhuma
   (FR-10407), e a submissão do derivado a pede — é o impedimento que cada modelo declara em
   `verificacao.impedimentos_esperados`. **A advertência da `199` não aparece em nenhum deles**:
   nos modelos de pontuação, toda Etapa classificatória é enumerada por um marco. **A `193` não gera item
   novo**: o conteúdo canônico de todos tem `coincidentCpfRule` nulo — a regra de CPF coincidente
   deixou de ser configuração do Edital, e nenhum modelo a carrega.
4. **Cada limitação, contra o código que a produz.** A tabela abaixo diz onde se conferiu.

## As limitações, uma a uma

### Modelo 1 — Ingresso em curso por sorteio, sem reserva de vagas (58/2026)

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| O alistamento militar, exigido só de homens, não entra: o GPS só admite condição em documento da convocação | **confirmada** | `editais/importacao/traducao.py`: condição só em documento `AT_CALL` obrigatório; a importação de hoje deixou o documento de fora com `condicao_nao_representavel` |
| As turmas de um mesmo curso não têm representação; o Perfil guarda o total | **confirmada** | nenhum conceito de turma no domínio; as turmas continuam como Eventos de início |
| O Requerimento de Matrícula entra como documento exigido, e não pelo nativo do GPS | **confirmada** | escolha do modelo: o Requerimento nativo (`189`) existe e o conteúdo tem `matriculationRequest` nulo |

### Modelo 2 — Chamada pública com cadastro por sorteio (69/2026)

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| A reclassificação de quem perde o prazo de entrega (item 6.3) não tem representação: fica só no texto | **resolvida pela `019` — antes de 16/12** | a `019` tem a US4, "Reclassificar quem não compareceu", que cita o próprio 69/2026, item 6.3: o convocado vai para depois do último suplente do recorte e só volta a ser chamável quando a fila se esgota (`convocacao/models.py`, o desfecho de reclassificação; o histórico da convocação mostra a posição nova). É ato de quem conduz a convocação, e não configuração do Edital — por isso o estudo não o viu na composição. **O catálogo de 16/12 a registrou por engano**, e ela sai das limitações do modelo |
| A entrega presencial de documentos, inclusive por procurador, se conduz pelos documentos da convocação | **confirmada** | os documentos do modelo são `AT_CALL`; a procuração é formulário da Unidade (anexo esperado) |

### Modelo 3 — Ingresso em curso por sorteio, com reserva de vagas (28/2026)

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| O alistamento militar e os dois documentos só de indígenas não entram | **confirmada** | como no modelo 1: a importação de hoje deixou os três de fora com `condicao_nao_representavel` |
| A unanimidade da comissão de verificação não foi configurada | **confirmada** | o domínio admite `evaluationsPerRegistration` e `deliberationRule` (`165`); o modelo os deixa nulos porque o 28/2026 não diz quantos avaliam |
| A ampla concorrência não é lista com nome; o GPS avisa | **confirmada** | as 7 advertências `general_competition_modality_undeclared` continuam |
| A sequência de convocação das vagas que surgirem depois não é declarada | **confirmada** | as 7 advertências `convocation_sequence_absent` continuam; a sequência existe no domínio desde a `184`, e o 28/2026 não a declara |

### Modelo 5 — Seleção de bolsistas por títulos e entrevista (14/2026)

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| Os três grupos de prioridade (docente do campus, de outros campi, externo) não têm representação | **confirmada** | nenhum conceito de prioridade por grupo no domínio; o corte do marco (`classificacao/domain/faixa.py`) escolhe pela ordem da nota, e a ordem só desempata por fato ou Etapa |
| O terceiro critério de desempate (ter feito o curso Moodle) não entra: o fato é data ou número inteiro | **confirmada** | `editais/domain/perfis.py`: o tipo do fato declarado é `DATA` ou `INTEIRO` |
| Dois documentos com condição não entram | **confirmada** | como no modelo 1 |
| As faixas qualitativas da Entrevista ficam na descrição; a nota do barema fica como orientação | **confirmada** | o critério do barema não tem faixa |
| A mobilidade entre perfis (item 10) fica só no texto | **confirmada** | nenhum conceito de mobilidade entre Perfis |

**A primeira limitação muda quem é selecionado, e não pode ficar no texto** — por isso o modelo 5 fica
fora desta leva, por decisão do usuário de 21/12. O motivo, com o exemplo, está no registro da revisão
([bolsistas-por-titulos-e-entrevista.md](revisao-de-dominio-dos-modelos-de-referencia/bolsistas-por-titulos-e-entrevista.md)).

### Modelo 4 — Ingresso em curso por análise de títulos, com reserva de vagas (154/2025)

*Entrou na leva por decisão do usuário de 21/12, depois da primeira versão desta nota.*

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| A reserva para professores da SECTI dentro de cada polo não tem representação: o modelo soma as duas partes do quadro | **mudou — decisão do usuário de 21/12** | é convênio do Cefor, e não regra que outra Unidade herde: o quadro passa a ser o do público geral (25, 2 e 9), e o detalhe avisa que reserva a um público específico pede Perfis separados |
| O GPS avisa que o quadro dá 3 vagas PcD onde o percentual publicado daria 2 | **resolvida pela mesma decisão** | 2 em 36 são os 5%, e 9 em 36 os 25%: os cinco avisos `vacancy_row_percentage_divergence` somem |
| Cinco documentos com condição não entram | **confirmada** | como no modelo 1 |
| O comprovante de colação de grau, entregue depois do início do curso, fica só no texto | **confirmada** | nenhum documento com prazo depois do início do curso |

### Modelo 6 — Cadastro de reserva por títulos, com reserva por ordem de convocação (89/2026)

*Entrou na leva por decisão do usuário de 21/12, depois da primeira versão desta nota.*

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| As submodalidades da PPIQ (pretos e pardos, indígenas, quilombolas) viram uma lista só | **mudou — decisão do usuário de 21/12** | PPIQ única, e o texto do modelo passa a dizer PPIQ nas posições da tabela; separar depende da `158`, em rascunho |
| O que acontece depois da 50ª posição não está no edital | **resolvida** | a resposta institucional registrada pela `184` (nona decisão, item 4): a tabela recomeça da 1ª; o Perfil declara a regra de fim `RESTART`, e o texto o diz |
| A vaga reservada sem candidato: o texto (item 7.6) a manda à ampla, e o Perfil de 16/12 não declara reversão | **mudou — decisão do usuário de 21/12 (M6-5)** | sem reversão declarada, a vaga fica parada no recorte (FR-8611 da `184`); os dois Perfis passam a declarar a reversão **por esgotamento**, a espécie que a redação "na falta de candidatos" descreve (016, D-007 e FR-251). O caso novo de `tests/integration/ocupacao/test_acrescimo_no_perfil.py` prova, com a reversão publicada por esgotamento, que a vaga sem candidato sai pela apuração e que a posição da sequência continua consumida — nem devolvida, nem outra tomada |
| A lista PTT entra sem Regra Normativa | **confirmada** | a importação de hoje deixou de fora as duas Regras sem percentual (`percentual_nao_declarado`) |
| Seis documentos com condição não entram | **confirmada** | como no modelo 1 |
| O limite de até três convocados por código para a entrevista fica só no texto | **confirmada** | nenhum limite de convocados por Etapa restrita |

**O 89/2026 não tem grupos de prioridade**, embora seja edital UAB: o art. 20 da Portaria CAPES nº
309/2024 fala de Professor Formador e de Professor Conteudista, e o Mediador Pedagógico não é nenhum
dos dois. O modelo 7 (114/2026, professores) sai pelo mesmo motivo do 5.

### Modelo 8 — Seleção de bolsista por carta e entrevista (47/2025)

| Limitação de 16/12 | Estado | Onde se conferiu |
|---|---|---|
| A carta de apresentação entra como documento, e não é pontuada | **confirmada** | o edital também não a pontua |
| A declaração da chefia imediata, só de servidor, não entra | **confirmada** | como no modelo 1 |
| O edital não lista os comprovantes dos requisitos: um documento genérico, a desdobrar | **confirmada** | o documento genérico continua |
| As faixas qualitativas ficam na descrição do critério | **confirmada** | como no modelo 5 |

## Um achado que a conferência não procurava: o sorteio antes da extração

Reconstruídos com a âncora, **os modelos 1 e 2 põem o Evento do sorteio antes da extração da Loteria
Federal que lhe dá a semente**, para certos dias da semana. O GPS sorteia com a primeira extração de
quarta ou sábado (à noite) posterior ao fim das inscrições (`102`), e confere a extração só contra o
fim das inscrições (`_extracao_inviavel`), e não contra o Evento do sorteio. O 58/2026 punha o sorteio
três dias depois do fim das inscrições, e o 69/2026, dois; com o término num sábado, a primeira
extração válida é a da quarta seguinte, quatro dias depois. O modelo 3 já põe o sorteio no quinto dia.

**Não é limitação do edital de referência** — o software do Cefor não dependia de extração nenhuma —,
e sim exigência do GPS. A resposta recomendada à pergunta C-2 dos dois modelos move o sorteio, e o que
vem com ele no mesmo dia, para o quinto dia depois do fim das inscrições; está aplicada aos dois
`v1.json`. **Fica registrado como achado de produto, sem escopo**: a tela de datas da aplicação
(`datas_calculadas`) marca sábado e domingo, mas não marca o sorteio que cai antes de qualquer
extração possível. Se isso vira conferência, é decisão do usuário.
