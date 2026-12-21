# Revisão de domínio — modelo 1: Ingresso em curso por sorteio, sem reserva de vagas

> **Status: Aprovada pelo usuário em 21/12/2026.** As respostas foram **propostas pelo agente**, cada
> uma com a cláusula ou a evidência que a sustenta, e **aprovadas pelo usuário em bloco**, junto com as
> dos outros modelos da primeira leva, na resposta "Aprovar e fazer merge" ao PR #672 (comunicada pela
> sessão da spec 201). As **respostas recomendadas** abaixo são, desde então, as respostas desta
> revisão de domínio; o texto delas não foi reescrito.

| | |
|---|---|
| **Modelo** | `ingresso-por-sorteio-sem-reserva`, versão 1 (a lançar) |
| **Edital de referência** | Edital 58/2026 do Cefor/Ifes — Cursos de Formação Inicial e Continuada |
| **Família** | E1 · 21 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M1-1 a M1-7) |
| **Fontes** | [catálogo de 16/12, modelo 1](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [arquivo-modelo](../biblioteca-de-modelos-2026-12-16/modelos/ingresso-por-sorteio-sem-reserva.json) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-058-2026.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **O que foi reescrito** | [reescritas/ingresso-por-sorteio-sem-reserva.json](reescritas/ingresso-por-sorteio-sem-reserva.json) (cada troca, de → para) · [metadados/ingresso-por-sorteio-sem-reserva.json](metadados/ingresso-por-sorteio-sem-reserva.json) (trechos, anexos esperados, efeito esperado) |
| **Prévia do derivado** | [PDF](previas/previa-ingresso-por-sorteio-sem-reserva-v1.pdf) · [texto](previas/previa-ingresso-por-sorteio-sem-reserva-v1.txt) — aplicado pelo serviço da aplicação, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 — sem a designação de Q-MR-6 |
| **Quem aprovou** | o usuário, em 21/12/2026, em bloco com os outros modelos da leva |

## Como conduzir esta revisão com um agente

1. **Uma pergunta por vez, na ordem deste documento.** O agente lê a pergunta, mostra a cláusula do
   58/2026 citada (pela extração ou pelo PDF) e o exemplo, e espera a resposta.
2. **As três respostas possíveis** são as do roteiro: **aceito a proposta**, **outra resposta**
   (qual, e por quê) ou **fora** — quando a resposta muda quem é selecionado e o modelo não consegue
   representá-la, o modelo sai da leva com este registro (FR-10441).
3. **Neste registro, a resposta é a recomendada pelo agente**, e diz de onde vem: a cláusula, ou a
   evidência do estudo. Quem aprovava podia trocar qualquer uma, e a troca voltaria ao `v1.json` e à
   verificação da suíte antes do merge.
4. **Prioridade e desempate pedem atenção expressa** — as perguntas marcadas com **[expressa]**. São
   as respostas que mais mudam quem é selecionado; foram aprovadas junto com as outras, e por isso
   vêm com o exemplo de quem entra e quem sai.
5. **As respostas recomendadas já estão aplicadas** ao `v1.json` (T044): o arquivo do PR é o que o
   usuário aprovou, e a verificação da suíte roda com ele.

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

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro, 00h00 a 23h59.
> **Por quê:** o único horário que o 58/2026 escreve para um prazo é o das inscrições, "até as 23h59
> do horário de Brasília" (item 5.2), e o dia inteiro o reproduz; nenhuma cláusula fecha prazo em
> horário de expediente. O sorteio continua às 10h, que o Cronograma escreve (linha 5).
> **Se for outra:** cada Evento de prazo do `v1.json` ganha a hora nova, e o texto das seções que dizem
> "até as 23h59" precisa mudar junto.

### C-2 — A distância de cada Evento até a abertura das inscrições

- **Proposta:** as distâncias do 58/2026, como estão. Contadas do início das inscrições (D):

  | Evento (Anexo I) | Distância |
  |---|---|
  | Publicação do Edital | D (o mesmo dia) |
  | Inscrição com envio de documentos | de D a D+16, até 23h59 |
  | Situação da inscrição e habilitados para o sorteio | D+17 |
  | Endereço da transmissão do sorteio ("Link da gravação" no original) | D+17 |
  | Realização do sorteio, às 10h | D+19 → **D+21** (C-2, abaixo) |
  | Classificação preliminar (resultado do sorteio) | D+19 → **D+21** |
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

> **Resposta recomendada:** **outra resposta: as distâncias do 58/2026, menos o sorteio e a classificação preliminar, que
> passam de D+19 para D+21** (do terceiro para o quinto dia depois do fim das inscrições). **Já
> aplicada** ao `v1.json` (as duas trocas de data em [reescritas/](reescritas/ingresso-por-sorteio-sem-reserva.json)).
> **Por quê — exigência do GPS, e não do edital:** o GPS sorteia com a primeira extração da Loteria
> Federal (quarta ou sábado, à noite) posterior ao fim das inscrições (`102`; decisão de 16/12). A
> âncora muda o dia da semana em que as inscrições terminam, e no pior caso — término num sábado — a
> primeira extração válida é a da quarta seguinte, quatro dias depois. Com o sorteio no terceiro dia, o
> Cronograma do derivado anunciaria o sorteio **antes** da extração que lhe dá a semente; no quinto dia,
> às 10h, ele vem depois dela em qualquer dia da semana. O GPS não confere o Evento do sorteio contra a
> extração (só a extração contra o fim das inscrições), e por isso a correção tem de vir do modelo.
> **Se for outra (manter D+19):** quem compõe o derivado confere, a cada certame, se a data do sorteio
> vem depois da extração declarada, e a move à mão quando não vem.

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

| # | Onde está | Trecho do 58/2026 | Depois da reescrita | Resposta recomendada |
|---|---|---|---|---|
| C-3.1 | seção Apresentação | "Diretoria do Centro de Referência em Formação e em Educação a Distância (Cefor)", "Coordenadoria Geral de Ensino" | "A Direção-Geral desta Unidade do Instituto Federal do Espírito Santo (Ifes), por meio do setor responsável pelo ensino" | reescrito — não é mais trecho |
| C-3.2 | seção Apresentação, Informações gerais, nomes dos três Perfis e Eventos de início de turma | os três cursos do Cefor, a descrição e a matriz curricular deles, as turmas de 2026 | mantidos | **exemplo a substituir** (13 trechos na lista) |
| C-3.3 | seções Informações gerais, Inscrição, Classificação, Recursos, Prazo de validade | "página do Cefor ou página do Ifes", "sítios do Ifes e do Cefor", os dois endereços | "página deste processo seletivo" | reescrito — não é mais trecho |
| C-3.4 | seção Inscrição | "sa.cefor@ifes.edu.br" (Secretaria Acadêmica) | mantido | **exemplo a substituir** |
| C-3.5 | seção Classificação, item 6.2 | "O Software usado pelo Cefor…", com a semente local; a sala do sorteio "no prédio do Cefor"; a transmissão "no canal do Cefor no YouTube" | o método publicado no Edital, com a semente da Loteria Federal, que qualquer pessoa confere | reescrito — contradizia o método do GPS |
| C-3.6 | seção Disposições finais | autorização de uso de imagem e voz "pelo Cefor" | "autoriza o Ifes" | reescrito — a autorização é à instituição (interpretação) |
| C-3.7 | seção Convocação, itens 8.2 e 8.3 | "Setor de Seleção do Cefor" | "setor responsável pela seleção" | reescrito |
| C-3.8 | seção Matrícula | "Sistema Acadêmico do Cefor/Ifes"; "comparecimento no Cefor" | "Sistema Acadêmico do Ifes"; "à Unidade" | **vale para a instituição** — o sistema acadêmico é do Ifes |
| C-3.9 | seção Acesso ao curso | "coordenacaofic.cefor@ifes.edu.br"; "AVA Moodle" | mantidos | **exemplo a substituir** (o e-mail e o ambiente virtual da Unidade) |
| C-3.10 | seção Disposições finais | "Coordenadoria Geral de Ensino – CGE do Cefor-Ifes"; "Edital Nº 58/2026"; "selecaoextensao.cefor@ifes.edu.br" | "setor responsável pelo ensino da Unidade"; "este Edital"; e-mail mantido | reescritos; o e-mail, **exemplo a substituir** |
| C-3.11 | seção Disposições finais | "comissões especiais do Instituto Federal do Espírito Santo (Ifes)" | mantido | **vale para a instituição** |
| C-3.12 | dois Eventos do Cronograma | "canal do Ifes/Cefor no Youtube", "às 10h" | "Realização do sorteio das vagas." (a hora fica no Evento); "Divulgação do endereço em que o sorteio eletrônico será transmitido." | reescrito |
| C-3.13 | documento exigido | "Comprovante de votação das eleições de 2024" | "da última eleição" | reescrito — vale em qualquer ano |

A lista completa, com o elemento e o motivo de cada trecho, está em
[metadados/](metadados/ingresso-por-sorteio-sem-reserva.json) e no `v1.json`; a suíte confere que
cada trecho está onde diz (FR-10452).

> **Resposta recomendada:** **a espécie da tabela abaixo**, depois da reescrita — que tirou do texto tudo o que podia ser dito
> de forma genérica e deixou só o que a Unidade precisa trocar pelo dela.

### C-4 — Os anexos esperados

O 58/2026 cita três anexos, e o PDF publicado traz só o primeiro (pendência registrada em 16/12):

| # | Anexo | Onde é citado | Proposta | Resposta recomendada |
|---|---|---|---|---|
| C-4.1 | Anexo I – Cronograma | seções Informações gerais, Inscrição, Classificação e Convocação | **reescrever** a remissão para o Cronograma do documento do GPS, que o publica estruturado (FR-10457); não é anexo esperado | **reescrito**: as cinco remissões dizem "o Cronograma" |
| C-4.2 | Anexo II – Requerimento de Matrícula | **no nome do documento exigido** "Requerimento de Matrícula – Anexo II" (item 5.4, alínea h) | ver M1-4 e M1-7 abaixo: **o catálogo de 16/12 diz que o Anexo II não é citado no texto, e é** — no nome do documento | **anexo esperado** — formulário da Unidade, com os campos do sistema acadêmico dela |
| C-4.3 | Anexo III – Termo de Consentimento para Tratamento de Dados Pessoais | seção Inscrição, item 5.17 | **anexo esperado**: nomeia o controlador, que é da Unidade, e por isso não vem (D-004, Q-MR-5) | **anexo esperado** |

- **Cláusula:** itens 5.4 h e 5.17; Anexo I.
- **Exemplo:** a Unidade acrescenta, na etapa Anexos, "ANEXO III — Termo de Consentimento para
  Tratamento de Dados Pessoais", com o controlador dela.
- **Consequência de outra resposta:** "dispensável" tira a remissão do texto; "necessário" o lista
  no banner como anexo a acrescentar, e o texto o cita pelo rótulo. Desde 21/12 a suíte falha se o
  texto do modelo — seções **e** nomes de documentos, Perfis e Eventos — citar anexo que não é
  esperado.

> **Resposta recomendada:** **C-4.1 reescrita; C-4.2 e C-4.3 anexos esperados** (ver M1-4 e M1-7).

### C-5 — As limitações conferidas

A conferência técnica das limitações (T043) está em
[doc/conferencia-dos-modelos-de-referencia-2026-12.md](../conferencia-dos-modelos-de-referencia-2026-12.md).
As limitações de 16/12, com o estado que ela registrou:

| # | Limitação | Estado na conferência (T043) | Aceitável no modelo? |
|---|---|---|---|
| C-5.1 | O alistamento militar, só de candidatos do sexo masculino, não entra (M1-5) | confirmada | sim (recomendado) |
| C-5.2 | As turmas de um mesmo curso não têm representação; o Perfil guarda o total (M1-6) | confirmada | sim (recomendado) |
| C-5.3 | O Requerimento de Matrícula entra como documento comum, e não pelo nativo do GPS (M1-4) | confirmada | sim (recomendado) |

- **Proposta:** as três aceitáveis, como limitações declaradas no detalhe do modelo.
- **Consequência de outra resposta:** a limitação que muda quem é selecionado e não pode ficar no
  texto tira o modelo da leva (FR-10441).

> **Resposta recomendada:** **aceito a proposta** — as três são aceitáveis, como limitações declaradas no detalhe do modelo.
> **Por quê:** a [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md) confirmou as três
> na versão atual do GPS, e nenhuma muda quem é selecionado: a ordem é a do sorteio por curso, e o que
> elas afetam é que documento se exige (C-5.1, C-5.3) e em que turma o selecionado começa (C-5.2).
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441), com este registro.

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

> **Resposta recomendada:** **aceito a proposta** — um sorteio por curso, sem grupo nem prioridade.
> **Por quê:** item 6.3, "Será realizado sorteio a fim de determinar a ordem de classificação dos
> candidatos"; o 58/2026 não tem reserva de vagas nem critério de entrada.
> **Quem entra e quem sai:** num curso com 200 vagas e 300 inscritos, entram na análise documental os
> 230 primeiros do sorteio (vagas + 30), e mais ninguém tem como passar à frente deles.
> **Se for outra:** qualquer prioridade exige reserva de vagas ou um Perfil por grupo — é o modelo 3, e
> não este.

### PD-2 — Não há critério de desempate **[expressa]**

- **Proposta:** nenhum. O sorteio produz uma ordem sem empates: cada candidato tem uma posição só.
- **Cláusula:** item 6.3; o 58/2026 não traz critério de desempate.
- **Exemplo:** não existe "dois candidatos na posição 12".
- **Consequência de outra resposta:** um critério de desempate num sorteio não se aplica a ninguém;
  se a instituição exigir um (por exemplo, a idade, pelo Estatuto da Pessoa Idosa), a pergunta é de
  norma e vale para toda a família E1, e não só para este modelo.

> **Resposta recomendada:** **aceito a proposta** — nenhum critério de desempate.
> **Por quê:** o sorteio dá a cada candidato uma posição só; o 58/2026 não traz desempate (item 6.3).
> **Se for outra:** um critério de desempate não teria a quem se aplicar; se a instituição o exigir por
> norma (por exemplo, a idade, pelo Estatuto da Pessoa Idosa), a pergunta vale para toda a família E1,
> e não só para este modelo.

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

> **Resposta recomendada:** **aceito a proposta** — corte com alvo = vagas do curso, excedente de 30, governando a análise
> documental, com continuação.
> **Por quê:** itens 6.3 (analisa-se até o número de vagas), 6.7 (a vaga do indeferido vai ao próximo
> habilitado), 6.10 ("até 30 (trinta) suplentes para chamada imediata") e 6.11 (nova oferta na
> validade). A verificação da suíte confere o efeito: as 230, 230 e 150 primeiras posições sorteadas
> ficam dentro do corte dos cursos 010, 011 e 012.
> **Quem entra e quem sai:** no curso 012 (120 vagas), o 150º sorteado tem a documentação analisada
> logo; o 151º, só se depois deles ainda houver vaga.
> **Se for outra:** outro excedente muda quantos têm a documentação analisada de imediato; sem
> continuação, a chamada para no 150º mesmo com vaga aberta.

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

> **Resposta recomendada:** **aceito a proposta** — ilimitado.
> **Por quê:** itens 6.9 e 6.11: suplentes chamados pela ordem do sorteio, sem número máximo,
> inclusive em nova oferta dentro da validade. É interpretação (o edital não diz "cadastro de reserva"),
> e a que não deixa de fora quem o edital chamaria.
> **Se for outra:** limitado a N, o candidato N+1 do sorteio não é chamado nem em nova oferta.

### M1-2 — Recurso do resultado do sorteio e da análise documental

- **Proposta:** **admite, por 3 dias corridos** contados da divulgação.
- **Cláusula:** item 7.1 ("Caberá recurso somente quanto ao resultado preliminar") e Anexo I, linhas
  7 e 8: o resultado sai em 23/07 e o período vai até 26/07. O edital não escreve o prazo em dias; o
  número sai do Cronograma (interpretação de 16/12).
- **Exemplo:** resultado em 10/04, recurso até 13/04.
- **Consequência de outra resposta:** dias úteis ou outro prazo mudam a data do resultado final.
  Note que o item 7.1 admite recurso **só** do resultado preliminar: o resultado do sorteio em si
  (classificação preliminar, D+19) não tem recurso no 58/2026.

> **Resposta recomendada:** **aceito a proposta** — admite, por 3 dias corridos da divulgação.
> **Por quê:** item 7.1 ("Caberá recurso somente quanto ao resultado preliminar") e o Cronograma, que
> põe o resultado preliminar num dia e o fim do período de recursos três dias depois. O número sai do
> Cronograma (interpretação de 16/12); a verificação da suíte confere a janela de 3 dias no derivado.
> **Se for outra:** dias úteis, ou outro número, mudam a data do resultado dos recursos e a do
> resultado final.

### M1-3 — Forma de convocação

- **Proposta:** **por publicação**.
- **Cláusula:** item 6.11 — "Essa convocação, se houver, será publicada no sítio do processo
  seletivo". O e-mail do item 8.3 é só para a regularização do indeferido.
- **Exemplo:** a convocação sai na página do processo seletivo, e cabe ao candidato acompanhá-la.
- **Consequência de outra resposta:** por e-mail individual muda quem tem de ser avisado e quando o
  prazo começa a correr.

> **Resposta recomendada:** **aceito a proposta** — por publicação.
> **Por quê:** item 6.11, "Essa convocação, se houver, será publicada no sítio do processo seletivo";
> o e-mail do item 8.3 é só para a regularização do indeferido, e continua no texto.
> **Se for outra:** por e-mail individual, muda quem tem de ser avisado e quando o prazo começa a
> correr.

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

> **Resposta recomendada:** **aceito a proposta** — documento exigido comum, com o formulário como **anexo esperado** (o
> ANEXO II, que a Unidade acrescenta).
> **Por quê:** item 5.4, alínea h; e Q-MR-5, decidida em 21/12: nenhum formulário é distribuído nesta
> entrega, e o anexo esperado fica visível no detalhe e no banner.
> **Se for outra (o Requerimento nativo do GPS, `189`):** a etapa Inscrição do modelo muda, o nome do
> documento deixa de citar o Anexo II e o anexo esperado sai — é versão nova, revista.

### M1-5 — Alistamento militar, só de candidatos do sexo masculino

- **Proposta:** **fica fora** — o GPS só admite condição em documento da convocação, e este é
  exigido na inscrição (limitação de 16/12; achado A-2).
- **Cláusula:** item 5.4, alínea do Certificado de Alistamento Militar.
- **Exemplo:** —
- **Consequência de outra resposta:** obrigatório a todos exigiria de quem não deve; facultativo
  deixaria de exigir de quem deve.

> **Resposta recomendada:** **aceito a proposta** — fica fora.
> **Por quê:** a conferência confirmou que o GPS só admite condição em documento obrigatório da
> convocação (`editais/importacao/traducao.py`), e o alistamento é exigido na inscrição, só de homens.
> **Se for outra:** obrigatório a todos exigiria de quem não deve; facultativo deixaria de exigir de
> quem deve. A Unidade que o exigir o descreve no texto e confere na análise documental.

### M1-6 — Turmas de um mesmo curso

- **Proposta:** **só como Eventos de início**; o Perfil guarda o total do curso.
- **Cláusula:** Anexo I, linhas 11 a 15 — por exemplo, Mediadores Pedagógicos: 1ª turma com 80 vagas
  (11/08/2026) e 2ª turma com 120 vagas (06/10/2026), num Perfil de 200 vagas.
- **Exemplo:** 1ª turma em março, 2ª em agosto, 20 vagas no total.
- **Consequência de outra resposta:** um Perfil por turma muda a concorrência — o candidato escolhe a
  turma ao se inscrever, e cada turma tem o seu sorteio.

> **Resposta recomendada:** **aceito a proposta** — as turmas só como Eventos de início; o Perfil guarda o total do curso.
> **Por quê:** o 58/2026 sorteia por curso, e não por turma (item 6.3): a turma é da matrícula, depois
> da seleção. Os Eventos de início levam o nome do curso e as vagas da turma, como trechos a substituir.
> **Se for outra (um Perfil por turma):** o candidato escolheria a turma ao se inscrever, e cada turma
> teria o seu sorteio — muda a concorrência, e é outro modelo.

### M1-7 — Anexos esperados

- **Proposta do roteiro:** Termo de consentimento para tratamento de dados pessoais (Anexo III) como
  anexo esperado; o Anexo I (cronograma) se reescreve; "o Anexo II do edital não é citado no texto
  da construção".
- **Correção a considerar:** o Anexo II **é citado** — no nome do documento exigido "Requerimento de
  Matrícula – Anexo II". A resposta a esta pergunta fecha com a de C-4.2 e a de M1-4.
- **Cláusula:** itens 5.4 h e 5.17.
- **Consequência de outra resposta:** cada anexo esperado aparece no detalhe e no banner como "a
  acrescentar"; o que não for esperado não pode ser citado no texto do modelo.

> **Resposta recomendada:** **anexos esperados: ANEXO II (Requerimento de Matrícula) e ANEXO III (Termo de consentimento para
> tratamento de dados pessoais)**; o Anexo I (Cronograma) reescrito.
> **Por quê:** o Anexo II **é citado**, no nome do documento exigido (a correção que o roteiro
> pedia), e a suíte reprova o modelo que cita anexo não esperado (regra 9); o Anexo III nomeia o
> controlador, que é a Unidade. As cinco remissões ao Anexo I foram reescritas para o Cronograma.
> **Se for outra:** o anexo dispensado sai do texto e do nome do documento, numa versão nova.

---

## O que encerra esta revisão (evidência)

A revisão do modelo 1 se encerra quando existem os quatro (roteiro, §"O que encerra"). O estado, na
proposta:

- [x] **Este registro, com cada pergunta respondida** pela resposta recomendada e a cláusula dela.
  **Aprovado pelo usuário em 21/12/2026.**
- [x] **As respostas aplicadas** ao `v1.json` do modelo: a reescrita do texto, as duas datas da C-2,
  os trechos, os anexos esperados e o efeito esperado de cada Perfil.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro
  ([PDF](previas/previa-ingresso-por-sorteio-sem-reserva-v1.pdf),
  [texto](previas/previa-ingresso-por-sorteio-sem-reserva-v1.txt)). Apresentada ao usuário com este registro, aprovado em 21/12/2026.
- [x] **A entrada no catálogo** (`editais/referencia/catalogo.py`) com `revisao_de_dominio` apontando
  este registro, e a verificação da suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 1.
