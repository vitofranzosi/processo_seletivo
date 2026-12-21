# Revisão de domínio — modelo 2: Chamada pública com cadastro por sorteio e documentos na convocação

> **Status: Aprovada pelo usuário em 21/12/2026.** As respostas foram **propostas pelo agente**, cada
> uma com a cláusula ou a evidência que a sustenta, e **aprovadas pelo usuário em bloco**, junto com as
> dos outros modelos da primeira leva, na resposta "Aprovar e fazer merge" ao PR #672 (comunicada pela
> sessão da spec 201). As **respostas recomendadas** abaixo são, desde então, as respostas desta
> revisão de domínio; o texto delas não foi reescrito.

| | |
|---|---|
| **Modelo** | `chamada-publica-por-sorteio`, versão 1 (a lançar) |
| **Edital de referência** | Edital 69/2026 do Cefor/Ifes — chamada pública para vagas remanescentes do Técnico Subsequente em Multimeios Didáticos |
| **Família** | E1b · 8 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M2-1 a M2-5) |
| **Fontes** | [catálogo de 16/12, modelo 2](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-069-2026.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **O que foi reescrito** | [reescritas/chamada-publica-por-sorteio.json](reescritas/chamada-publica-por-sorteio.json) · [metadados/chamada-publica-por-sorteio.json](metadados/chamada-publica-por-sorteio.json) |
| **Prévia do derivado** | [PDF](previas/previa-chamada-publica-por-sorteio-v1.pdf) · [texto](previas/previa-chamada-publica-por-sorteio-v1.txt) — 8 páginas, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 — sem a designação de Q-MR-6 |
| **Quem aprovou** | o usuário, em 21/12/2026, em bloco com os outros modelos da leva |

**O que o modelo é, em uma frase.** Um curso com vagas remanescentes; a inscrição não pede
documento; a ordem sai de um sorteio público; quem é convocado entrega os documentos da matrícula, na
ordem sorteada, até as vagas se completarem; sem Etapa e sem recurso contra o sorteio.

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte o aplica, submete e
simula a cada execução (FR-10430). **Passar na suíte prova compatibilidade, e não adequação**
(FR-10433).

---

## Perguntas comuns

### C-1 — A hora dos Eventos que o edital publica só com a data

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro, 00h00 a 23h59, menos onde o
> 69/2026 escreve a hora: o sorteio às 10h e a entrega de documentos das 7h às 18h, que o modelo
> conserva.
> **Por quê:** é exigência do GPS (todo Evento tem hora) e a resposta que não encurta prazo.
> **Se for outra:** uma hora de expediente fecha os prazos mais cedo e precisa estar no texto.

### C-2 — A distância de cada Evento até a abertura das inscrições

> **Resposta recomendada:** **outra resposta: as distâncias do 69/2026, menos o sorteio, o
> resultado dele e a convocação para a entrega**, que vão três dias adiante — o sorteio do segundo
> para o quinto dia depois do fim das inscrições, e o resultado e a convocação do terceiro para o
> sexto. **Já aplicada** ao `v1.json` ([reescritas/](reescritas/chamada-publica-por-sorteio.json)).
> **Por quê — exigência do GPS:** o sorteio usa a primeira extração da Loteria Federal (quarta ou
> sábado, à noite) posterior ao fim das inscrições (`102`). Com o término num sábado, ela só sai na
> quarta seguinte; no segundo dia, o Cronograma anunciaria o sorteio antes da semente. A entrega de
> documentos (sétimo dia) continua depois da convocação. Ver a
> [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md), § "o sorteio antes da extração".
> **Se for outra (manter o segundo dia):** quem compõe o derivado confere, a cada certame, se o
> sorteio vem depois da extração declarada.

### C-3 — Cada trecho próprio do Cefor que fica no texto

> **Resposta recomendada:** a espécie da tabela, depois da reescrita.

| Trecho do 69/2026 | Depois da reescrita | Resposta recomendada |
|---|---|---|
| "A Diretoria do Centro de Referência em Formação e em Educação a Distância (Cefor)" | "A Direção-Geral desta Unidade do Instituto Federal do Espírito Santo (Ifes)" | reescrito |
| "O Software usado pelo CEFOR…", com a semente local | o método publicado no Edital, com a semente da Loteria Federal | reescrito — contradizia o método do GPS |
| "site do Cefor" (convocação, avisos), "O Cefor reserva-se…", "campi do Cefor", "Setor de Seleção do Cefor", "edital 69/2026 para o 2º semestre/2026" | "página deste processo seletivo", "A Unidade", "o setor responsável pela seleção" | reescritos |
| "comparecer pessoalmente ao CEFOR" | "ao local indicado no Cronograma" | reescrito |
| Locais de três Eventos: "www.cefor.ifes.edu.br", "Canal do Ifes/Cefor no Youtube" | "Página deste processo seletivo." | reescritos |
| O curso, as 6 vagas, o semestre de 2026 e o "Edital Multicampi Nº 20/2026", na Apresentação e no Perfil; o local "Cefor, Vitória/ES"; a descrição do curso e o "Moodle" | mantidos | **exemplo a substituir** |
| Endereço e telefone da Secretaria Acadêmica do Cefor, no local da entrega | mantido | **exemplo a substituir** |
| "Portaria Normativa nº 18, de 11 de outubro de 2012 - MEC" e "Resolução CS 59/2011" | mantidos | **vale para a instituição** |

### C-4 — Os anexos esperados

> **Resposta recomendada:** **o Anexo I (documentos de matrícula) se reescreve** para os documentos
> exigidos na convocação, que o modelo já traz (onze, `AT_CALL`); a remissão "cronograma (ANEXO I)"
> do item 6.3, que o próprio estudo leu como erro do edital, vira "o Cronograma"; **o Anexo II
> (procuração simples) é anexo esperado**.
> **Por quê:** a procuração é formulário da Unidade; nenhum formulário é distribuído nesta entrega
> (Q-MR-5). O requerimento de matrícula e o termo de consentimento são documentos da convocação sem
> rótulo de anexo no texto, e por isso não entram na lista.
> **Se for outra:** dispensar a procuração tira a remissão do item 6.2, e com ela a entrega por
> terceiro.

### C-5 — As limitações conferidas

> **Resposta recomendada:** **aceito** — a única que restou (a entrega presencial, inclusive por
> procurador, pelos documentos da convocação) é aceitável.
> **Por quê:** a [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md) achou a outra —
> a reclassificação de quem perde o prazo — **resolvida pela `019`**, antes de 16/12: é o ato
> "Reclassificar" da convocação, que a `019` desenhou citando o próprio item 6.3 do 69/2026. Ela sai
> das limitações do modelo.
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441).

---

## Perguntas do modelo 2

### M2-1 — Tamanho do cadastro de reserva **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — ilimitado.
> **Por quê:** itens 7.1 e 7.2: o sorteio classifica o cadastro, e os suplentes são convocados
> enquanto houver vaga e prazo no calendário acadêmico, sem número.
> **Quem entra e quem sai:** 6 vagas e 50 inscritos — os 50 ficam no cadastro, na ordem do sorteio; o
> 7º é chamado na primeira desistência.
> **Se for outra:** limitado a N, a chamada para no N-ésimo, e uma vaga aberta depois pede chamada
> nova.

### M2-2 — Recurso contra o resultado do sorteio

> **Resposta recomendada:** **aceito a proposta** — não admite.
> **Por quê:** o 69/2026 não prevê recurso; só a impugnação do próprio edital (item 8.2). A
> verificação da suíte confere a janela fechada no derivado.
> **Se for outra:** admitir acrescenta ao Cronograma o período de recurso e o resultado dele, e o
> marco passa a ter a janela declarada.

### M2-3 — Reclassificação de quem perde o prazo de entrega (item 6.3)

> **Resposta recomendada:** **pelo ato "Reclassificar" da convocação (`019`)**, e não só no texto,
> como dizia a proposta de 16/12.
> **Por quê:** a conferência achou o ato no GPS: o convocado que não entrega vai para depois do
> último suplente do recorte e só volta a ser chamável quando a fila se esgota — exatamente o item
> 6.3. O texto do item continua no modelo.
> **Quem entra e quem sai:** o 3º sorteado falta à entrega; o 7º é chamado no lugar dele; o 3º só
> volta a ser chamado depois do último suplente.
> **Se for outra:** quem conduz faria à mão o que o ato já faz.

### M2-4 — Entrega presencial e por procurador

> **Resposta recomendada:** **aceito a proposta** — documentos da convocação, com a procuração como
> anexo esperado.
> **Por quê:** itens 6.1 e 6.2; os onze documentos do modelo são da convocação (`AT_CALL`).
> **Se for outra:** entregar pelo portal tiraria o comparecimento presencial do item 6.1, que o
> edital exige.

### M2-5 — Anexos esperados

> **Resposta recomendada:** **ANEXO II (procuração simples)**; o Anexo I reescrito para os documentos
> da convocação.
> **Por quê:** ver C-4.
> **Se for outra:** como em C-4.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida** pela resposta recomendada. **Aprovado pelo usuário em 21/12/2026.**
- [x] **As respostas aplicadas** ao `v1.json`: a reescrita, as três datas da C-2, os trechos, o anexo
  esperado e o efeito esperado do Perfil.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro. Apresentada ao usuário com este registro, aprovado em 21/12/2026.
- [x] **A entrada no catálogo** com `revisao_de_dominio` apontando este registro, e a verificação da
  suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 2.
