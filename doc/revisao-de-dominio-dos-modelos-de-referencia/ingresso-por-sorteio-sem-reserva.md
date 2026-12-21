# Revisão de domínio — modelo 1: Ingresso em curso por sorteio, sem reserva de vagas

*Preparada em 21/12/2026 para a revisão guiada (spec 201, tarefa T049). **Nenhuma pergunta está
respondida.** Os campos "Resposta" ficam em branco até quem revisa responder; quem prepara o modelo
não preenche nenhum.*

| | |
|---|---|
| **Modelo** | `ingresso-por-sorteio-sem-reserva`, versão 1 (a lançar) |
| **Edital de referência** | Edital 58/2026 do Cefor/Ifes — Cursos de Formação Inicial e Continuada |
| **Família** | E1 · 21 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M1-1 a M1-7) |
| **Fontes** | [catálogo de 16/12, modelo 1](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [arquivo-modelo](../biblioteca-de-modelos-2026-12-16/modelos/ingresso-por-sorteio-sem-reserva.json) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-058-2026.json) · [prévia de 16/12](../biblioteca-de-modelos-2026-12-16/evidencias/validacao/previa-ingresso-por-sorteio-sem-reserva.pdf) |
| **Quem revisa** | _(nome)_ — _(papel)_ · **designação pendente (Q-MR-6, do usuário)** |
| **Data da revisão** | _(dd/mm/aaaa)_ |

## Como conduzir esta revisão com um agente

1. **Uma pergunta por vez, na ordem deste documento.** O agente lê a pergunta, mostra a cláusula do
   58/2026 citada (pela extração ou pelo PDF) e o exemplo, e espera a resposta.
2. **As três respostas possíveis** são as do roteiro: **aceito a proposta**, **outra resposta**
   (qual, e por quê) ou **fora** — quando a resposta muda quem é selecionado e o modelo não consegue
   representá-la, o modelo sai da leva com este registro (FR-10441).
3. **O agente escreve a resposta com as palavras de quem revisa**, e nunca a deduz, completa ou
   "aceita por omissão". Pergunta sem resposta fica em branco, e a revisão não se encerra.
4. **Prioridade e desempate exigem resposta expressa** — as perguntas marcadas com **[expressa]**.
   Nelas, "aceito a proposta" precisa estar escrito; "ok", silêncio ou "tanto faz" não valem, e o
   agente pergunta de novo. São as respostas que mais mudam quem é selecionado.
5. **O agente não altera o modelo durante a revisão.** As respostas se aplicam depois, ao `v1.json`,
   antes do lançamento (T044, T049), e cada mudança volta a passar pela verificação da suíte.

**O que esta revisão não faz.** Não confere se o GPS aceita o modelo: a suíte aplica, submete e
simula a Classificação de cada modelo a cada execução (FR-10430). **Passar na suíte prova
compatibilidade, e não adequação** (FR-10433): esta revisão é a parte que nenhuma ferramenta faz —
se o que o modelo decide é o que um certame desta família deve decidir.

**O que o modelo é, em uma frase.** Três cursos (Perfis) em lista única, sem reserva de vagas; a
ordem sai de um sorteio público por curso; a documentação é analisada só dos sorteados, até as vagas
mais 30 suplentes; quem é indeferido sai e o próximo entra; cadastro sem limite durante a validade.

---

## Perguntas comuns

### C-1 — A hora dos Eventos que o edital publica só com a data

- **Proposta:** o dia inteiro, de 00h00 a 23h59. É exigência do GPS (todo Evento tem hora) e a
  resposta que não encurta prazo nenhum.
- **Cláusula:** Anexo I – Cronograma, que dá só datas; o item 5.2 dá a hora de uma única linha: as
  inscrições vão "até as 23h59 do horário de Brasília". O sorteio tem hora no próprio Cronograma
  (linha 5: "às 10h").
- **Exemplo:** o período de recursos do resultado preliminar (linha 8, 23/07 a 26/07/2026) fecha em
  26/07 às 23h59, e não às 17h.
- **Consequência de outra resposta:** uma hora de expediente (por exemplo, 17h) fecha os prazos mais
  cedo, precisa estar escrita no texto, e o modelo passa a trazê-la em cada Evento de prazo.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### C-2 — A distância de cada Evento até a abertura das inscrições

- **Proposta:** as distâncias do 58/2026, como estão. Contadas do início das inscrições (D):

  | Evento (Anexo I) | Distância |
  |---|---|
  | Publicação do Edital | D (o mesmo dia) |
  | Inscrição com envio de documentos | de D a D+16, até 23h59 |
  | Situação da inscrição e habilitados para o sorteio | D+17 |
  | Link da gravação do sorteio | D+17 |
  | Realização do sorteio, às 10h | D+19 |
  | Classificação preliminar (resultado do sorteio) | D+19 |
  | Resultado preliminar (após a análise documental) | D+41 |
  | Recursos do resultado preliminar | de D+41 a D+44 |
  | Resultado dos recursos e Resultado final | D+47 |
  | Início das turmas | D+60 (1ª turma) e D+116 (2ª turma e Acessibilização) |

- **Cláusula:** Anexo I – Cronograma do 58/2026.
- **Exemplo:** com as inscrições abrindo numa sexta-feira, como em 12/06/2026, o sorteio cai numa
  quarta (D+19), dia de extração da Loteria Federal.
- **Ponto de atenção, antes de responder:** o GPS sorteia com a extração da Loteria Federal, de
  quarta ou sábado, a primeira depois do fim das inscrições (decisão de 16/12, "exigência do GPS"). A
  distância D+19 só cai numa quarta quando D é sexta-feira. **Com as inscrições abrindo em outro dia
  da semana, a data do Evento "Realização do sorteio" não coincide com uma extração**, e quem compõe
  precisa ajustá-la no Cronograma. A conferência das datas do GPS marca sábado e domingo, mas não
  marca "não é dia de extração".
- **Consequência de outra resposta:** encurtar a distância entre o fim das inscrições (D+16) e o
  sorteio pode deixá-lo antes de qualquer extração possível; alongar a análise documental (D+19 a
  D+41) atrasa o resultado final e o início das turmas.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### C-3 — Cada trecho próprio do Cefor que fica no texto

Para cada trecho abaixo, a pergunta é a mesma: **vale para a instituição** (a Unidade não troca)
ou **exemplo a substituir** (vai à lista do banner, e sai publicado se não for trocado — D-008)?
Os trechos são os que a varredura de 16/12 achou no arquivo-modelo; a reescrita do texto (T044) pode
eliminar alguns, e os que ficarem entram na lista do modelo com a espécie que esta revisão der.

- **Proposta:** a espécie da coluna "Proposta". **Cláusula:** a indicada em cada linha.
- **Exemplo:** "a Resolução do Conselho Superior do Ifes que fundamenta a reserva" valeria para
  qualquer Unidade do Ifes; "cefor.ifes.edu.br" é da Unidade de origem.
- **Consequência de outra resposta:** "vale para a instituição" diz à Unidade que não precisa trocar
  — se estiver errado, outra Unidade publica algo que não é dela. "Exemplo a substituir" vai para o
  banner.

| # | Onde está | Trecho | Proposta | Resposta |
|---|---|---|---|---|
| C-3.1 | seção Apresentação | "Centro de Referência em Formação e em Educação a Distância (Cefor)" | exemplo a substituir | |
| C-3.2 | seção Informações gerais | a descrição e a matriz curricular dos três cursos (Quadros 1 e 2) | exemplo a substituir | |
| C-3.3 | seção Inscrição, item 5.2 | "página do Cefor ou página do Ifes" | exemplo a substituir | |
| C-3.4 | seção Inscrição | "sa.cefor@ifes.edu.br" (Secretaria Acadêmica do Cefor) | exemplo a substituir | |
| C-3.5 | seção Classificação, item 6.2 | "O Software usado pelo Cefor…", com a semente local | **reescrever**: contradiz o método do GPS, que sorteia com a Loteria Federal; não é trecho a manter | |
| C-3.6 | seção Disposições finais | autorização de uso de imagem e voz "pelo Cefor" | exemplo a substituir | |
| C-3.7 | seção Prazo de validade, item 6.11 | "sites do Ifes e do Cefor" | exemplo a substituir | |
| C-3.8 | seção Recursos, item 7.2 | "páginas do Cefor e na página do Ifes" | exemplo a substituir | |
| C-3.9 | seção Matrícula | "Sistema Acadêmico do Cefor/Ifes" | exemplo a substituir | |
| C-3.10 | seção Convocação, itens 8.2 e 8.3 | "Setor de Seleção do Cefor" | exemplo a substituir | |
| C-3.11 | seção Acesso ao curso, item 9.1 | "AVA do Ifes" | vale para a instituição | |
| C-3.12 | seção Disposições finais, item 11.6 | "Coordenadoria Geral de Ensino – CGE do Cefor-Ifes" | exemplo a substituir | |
| C-3.13 | dois Eventos do Cronograma | "canal do Ifes/Cefor no Youtube" | exemplo a substituir | |
| C-3.14 | nomes dos três Perfis e dos Eventos de início de turma | os cursos do Cefor e as turmas de 2026 | exemplo a substituir | |
| C-3.15 | documento exigido | "Comprovante de votação das eleições de 2024" | exemplo a substituir | |

> **Resposta (geral, se houver):**
>
> **Motivo das respostas que não são a proposta:**

### C-4 — Os anexos esperados

O 58/2026 cita três anexos, e o PDF publicado traz só o primeiro (pendência registrada em 16/12):

| # | Anexo | Onde é citado | Proposta | Resposta |
|---|---|---|---|---|
| C-4.1 | Anexo I – Cronograma | seções Informações gerais, Inscrição, Classificação e Convocação | **reescrever** a remissão para o Cronograma do documento do GPS, que o publica estruturado (FR-10457); não é anexo esperado | |
| C-4.2 | Anexo II – Requerimento de Matrícula | **no nome do documento exigido** "Requerimento de Matrícula – Anexo II" (item 5.4, alínea h) | ver M1-4 e M1-7 abaixo: **o catálogo de 16/12 diz que o Anexo II não é citado no texto, e é** — no nome do documento | |
| C-4.3 | Anexo III – Termo de Consentimento para Tratamento de Dados Pessoais | seção Inscrição, item 5.17 | **anexo esperado**: nomeia o controlador, que é da Unidade, e por isso não vem (D-004, Q-MR-5) | |

- **Cláusula:** itens 5.4 h e 5.17; Anexo I.
- **Exemplo:** a Unidade acrescenta, na etapa Anexos, "ANEXO III — Termo de Consentimento para
  Tratamento de Dados Pessoais", com o controlador dela.
- **Consequência de outra resposta:** "dispensável" tira a remissão do texto; "necessário" o lista
  no banner como anexo a acrescentar, e o texto o cita pelo rótulo. Desde 21/12 a suíte falha se o
  texto do modelo — seções **e** nomes de documentos, Perfis e Eventos — citar anexo que não é
  esperado.

> **Resposta (geral, se houver):**
>
> **Motivo das respostas que não são a proposta:**

### C-5 — As limitações conferidas

A conferência técnica das limitações (T043) ainda não foi feita; esta pergunta se responde depois
dela, sobre o estado que ela registrar. As limitações de 16/12:

| # | Limitação | Estado na conferência (T043) | Aceitável no modelo? |
|---|---|---|---|
| C-5.1 | O alistamento militar, só de candidatos do sexo masculino, não entra (M1-5) | _(a conferir)_ | |
| C-5.2 | As turmas de um mesmo curso não têm representação; o Perfil guarda o total (M1-6) | _(a conferir)_ | |
| C-5.3 | O Requerimento de Matrícula entra como documento comum, e não pelo nativo do GPS (M1-4) | _(a conferir)_ | |

- **Proposta:** as três aceitáveis, como limitações declaradas no detalhe do modelo.
- **Consequência de outra resposta:** a limitação que muda quem é selecionado e não pode ficar no
  texto tira o modelo da leva (FR-10441).

> **Resposta:**
>
> **Motivo (se não for a proposta):**

---

## Prioridade e desempate — [expressa]

*Não são perguntas novas do roteiro: tornam expresso o que o corte do sorteio e a M1-1 decidem sobre
**quem vem antes de quem**. É a parte que mais muda quem é selecionado, e por isso não se aceita por
omissão.*

### PD-1 — A ordem é só a do sorteio, por curso, sem grupo de prioridade **[expressa]**

- **Proposta:** um sorteio por curso (um marco por Perfil); nenhum candidato tem prioridade sobre
  outro antes do sorteio — não há reserva de vagas, nem grupo, nem critério de entrada.
- **Cláusula:** item 6.3 — "Será realizado sorteio a fim de determinar a ordem de classificação dos
  candidatos."
- **Exemplo:** 300 inscritos no curso 010, com 200 vagas: a posição de cada um é a do sorteio, e só
  ela.
- **Consequência de outra resposta:** qualquer prioridade (por exemplo, servidor do Ifes antes de
  público externo) exige reserva de vagas ou um Perfil por grupo — é o modelo 3, e não este.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### PD-2 — Não há critério de desempate **[expressa]**

- **Proposta:** nenhum. O sorteio produz uma ordem sem empates: cada candidato tem uma posição só.
- **Cláusula:** item 6.3; o 58/2026 não traz critério de desempate.
- **Exemplo:** não existe "dois candidatos na posição 12".
- **Consequência de outra resposta:** um critério de desempate num sorteio não se aplica a ninguém;
  se a instituição exigir um (por exemplo, a idade, pelo Estatuto da Pessoa Idosa), a pergunta é de
  norma e vale para toda a família E1, e não só para este modelo.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### PD-3 — Quem é chamado depois dos primeiros **[expressa]**

- **Proposta:** analisa-se a documentação dos sorteados até as vagas do curso **mais 30 suplentes**
  (corte: alvo = vagas, excedente = 30, governa a análise documental); a cada indeferimento ou
  desistência, chama-se o próximo **na ordem do sorteio**; esgotados os 30, a chamada continua pela
  mesma ordem (o corte admite continuação), durante a validade de 6 meses, inclusive para nova oferta
  do curso (M1-1).
- **Cláusula:** itens 6.3 ("analisadas as documentações dos primeiros candidatos sorteados até o
  número limite de vagas"), 6.7 ("ficando a vaga disponível para o próximo candidato habilitado"),
  6.9, 6.10 ("até 30 (trinta) suplentes para chamada imediata") e 6.11.
- **Exemplo:** curso 012, 120 vagas: analisam-se os 150 primeiros sorteados; o 151º só é analisado
  se, depois deles, ainda houver vaga.
- **Consequência de outra resposta:** um excedente diferente de 30 muda quantos têm a documentação
  analisada logo; sem continuação, a chamada para no 150º mesmo com vaga aberta; regularização em
  2 dias úteis por e-mail (item 8.3) não muda a ordem, só o prazo de quem foi indeferido.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

---

## Perguntas do modelo 1

### M1-1 — Tamanho do cadastro de reserva **[expressa]**

- **Proposta:** **ilimitado**.
- **Cláusula:** itens 6.9 e 6.11 — os suplentes são chamados pela ordem do sorteio, sem número
  máximo, inclusive em nova oferta dentro da validade. O edital não usa a expressão "cadastro de
  reserva" (interpretação de 16/12).
- **Exemplo:** 40 inscritos para 20 vagas: os 20 de fora formam o cadastro.
- **Consequência de outra resposta:** limitado a N, o candidato N+1 do sorteio não é chamado nem em
  nova oferta.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-2 — Recurso do resultado do sorteio e da análise documental

- **Proposta:** **admite, por 3 dias corridos** contados da divulgação.
- **Cláusula:** item 7.1 ("Caberá recurso somente quanto ao resultado preliminar") e Anexo I, linhas
  7 e 8: o resultado sai em 23/07 e o período vai até 26/07. O edital não escreve o prazo em dias; o
  número sai do Cronograma (interpretação de 16/12).
- **Exemplo:** resultado em 10/04, recurso até 13/04.
- **Consequência de outra resposta:** dias úteis ou outro prazo mudam a data do resultado final.
  Note que o item 7.1 admite recurso **só** do resultado preliminar: o resultado do sorteio em si
  (classificação preliminar, D+19) não tem recurso no 58/2026.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-3 — Forma de convocação

- **Proposta:** **por publicação**.
- **Cláusula:** item 6.11 — "Essa convocação, se houver, será publicada no sítio do processo
  seletivo". O e-mail do item 8.3 é só para a regularização do indeferido.
- **Exemplo:** a convocação sai na página do processo seletivo, e cabe ao candidato acompanhá-la.
- **Consequência de outra resposta:** por e-mail individual muda quem tem de ser avisado e quando o
  prazo começa a correr.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-4 — Requerimento de Matrícula

- **Proposta:** **documento exigido comum** ("Requerimento de Matrícula – Anexo II"), e não o
  Requerimento nativo do GPS (limitação de 16/12).
- **Cláusula:** item 5.4, alínea h — "Requerimento de Matrícula – Anexo II (devidamente
  preenchido), incluindo a marcação do termo de veracidade".
- **Exemplo:** o candidato anexa o requerimento preenchido na inscrição.
- **Consequência de outra resposta:** o nativo do GPS gera o requerimento pelo próprio sistema e
  muda a etapa Inscrição do modelo; nesse caso a remissão ao Anexo II sai do nome do documento.
  Mantido como documento comum, o formulário do Anexo II precisa vir de algum lugar: ou vira anexo
  esperado (C-4.2), ou o nome do documento deixa de citar o anexo.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-5 — Alistamento militar, só de candidatos do sexo masculino

- **Proposta:** **fica fora** — o GPS só admite condição em documento da convocação, e este é
  exigido na inscrição (limitação de 16/12; achado A-2).
- **Cláusula:** item 5.4, alínea do Certificado de Alistamento Militar.
- **Exemplo:** —
- **Consequência de outra resposta:** obrigatório a todos exigiria de quem não deve; facultativo
  deixaria de exigir de quem deve.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-6 — Turmas de um mesmo curso

- **Proposta:** **só como Eventos de início**; o Perfil guarda o total do curso.
- **Cláusula:** Anexo I, linhas 11 a 15 — por exemplo, Mediadores Pedagógicos: 1ª turma com 80 vagas
  (11/08/2026) e 2ª turma com 120 vagas (06/10/2026), num Perfil de 200 vagas.
- **Exemplo:** 1ª turma em março, 2ª em agosto, 20 vagas no total.
- **Consequência de outra resposta:** um Perfil por turma muda a concorrência — o candidato escolhe a
  turma ao se inscrever, e cada turma tem o seu sorteio.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

### M1-7 — Anexos esperados

- **Proposta do roteiro:** Termo de consentimento para tratamento de dados pessoais (Anexo III) como
  anexo esperado; o Anexo I (cronograma) se reescreve; "o Anexo II do edital não é citado no texto
  da construção".
- **Correção a considerar:** o Anexo II **é citado** — no nome do documento exigido "Requerimento de
  Matrícula – Anexo II". A resposta a esta pergunta fecha com a de C-4.2 e a de M1-4.
- **Cláusula:** itens 5.4 h e 5.17.
- **Consequência de outra resposta:** cada anexo esperado aparece no detalhe e no banner como "a
  acrescentar"; o que não for esperado não pode ser citado no texto do modelo.

> **Resposta:**
>
> **Motivo (se não for a proposta):**

---

## O que encerra esta revisão (evidência)

A revisão do modelo 1 se encerra quando existem os quatro (roteiro, §"O que encerra"):

- [ ] **Este registro respondido**: todas as perguntas acima, com a resposta e, quando não é a
  proposta, o motivo; as marcadas **[expressa]** com resposta escrita; o nome e o papel de quem
  revisou e a data, no cabeçalho.
- [ ] **As respostas aplicadas** ao `v1.json` do modelo, antes do lançamento (T044).
- [ ] **A prévia do documento** de um derivado do modelo, lida por quem revisou e guardada junto
  deste registro.
- [ ] **A entrada no catálogo** (`editais/referencia/catalogo.py`) com `revisao_de_dominio` apontando
  este registro, e a verificação da suíte verde com o arquivo final (T051, num PR próprio).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441).
