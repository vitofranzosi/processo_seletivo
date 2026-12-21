# Revisão de domínio — modelo 3: Ingresso em curso por sorteio, com reserva de vagas e heteroidentificação

> **Status: Aprovada pelo usuário em 21/12/2026.** As respostas foram **propostas pelo agente**, cada
> uma com a cláusula ou a evidência que a sustenta, e **aprovadas pelo usuário em bloco**, junto com as
> dos outros modelos da primeira leva, na resposta "Aprovar e fazer merge" ao PR #672 (comunicada pela
> sessão da spec 201). As **respostas recomendadas** abaixo são, desde então, as respostas desta
> revisão de domínio; o texto delas não foi reescrito.

| | |
|---|---|
| **Modelo** | `ingresso-por-sorteio-com-reserva`, versão 1 (a lançar) |
| **Edital de referência** | Edital 28/2026 do Cefor/Ifes — Pós-graduação Lato Sensu em Informática na Educação, sete polos |
| **Família** | E2 · 25 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M3-1 a M3-9) |
| **Fontes** | [catálogo de 16/12, modelo 3](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-028-2026.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **O que foi reescrito** | [reescritas/ingresso-por-sorteio-com-reserva.json](reescritas/ingresso-por-sorteio-com-reserva.json) · [metadados/ingresso-por-sorteio-com-reserva.json](metadados/ingresso-por-sorteio-com-reserva.json) |
| **Prévia do derivado** | [PDF](previas/previa-ingresso-por-sorteio-com-reserva-v1.pdf) · [texto](previas/previa-ingresso-por-sorteio-com-reserva-v1.txt) — 19 páginas, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 — sem a designação de Q-MR-6 |
| **Quem aprovou** | o usuário, em 21/12/2026, em bloco com os outros modelos da leva |

**O que o modelo é, em uma frase.** Sete polos (Perfis), cada um com 40 vagas: 28 de ampla
concorrência, 2 para pessoas com deficiência e 10 para pretos, pardos e indígenas; um sorteio em cada
lista do polo (a ampla com todos); a análise documental dos sorteados até as vagas de cada lista mais
15 suplentes; a verificação da autodeclaração (PPI) e a da elegibilidade PcD, com efeito de tirar da
reserva e manter na ampla; a vaga reservada sem aprovado vai à ampla do mesmo polo.

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte o aplica, submete e
simula o sorteio de cada lista de cada polo a cada execução (FR-10430). **Passar na suíte prova
compatibilidade, e não adequação** (FR-10433).

---

## Perguntas comuns

### C-1 — A hora dos Eventos que o edital publica só com a data

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro, 00h00 a 23h59; o sorteio às 10h,
> como o Anexo I escreve.
> **Por quê:** item 5.2 ("até as 23h59 do horário de Brasília"); é a resposta que não encurta prazo.
> **Se for outra:** uma hora de expediente precisa estar no texto e em cada Evento de prazo.

### C-2 — A distância de cada Evento até a abertura das inscrições

> **Resposta recomendada:** **aceito a proposta** — as distâncias do 28/2026, como estão.
> **Por quê:** o sorteio já cai no quinto dia depois do fim das inscrições, às 10h, depois da primeira
> extração da Loteria Federal possível em qualquer dia da semana em que a âncora ponha o término (no
> pior caso, a quarta-feira, quatro dias depois). Os modelos 1 e 2 precisaram de ajuste; este, não
> (ver a [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md)). As duas datas que a fonte
> errou (o ano de 2025 num cronograma de 2026) já vinham corrigidas desde 16/12.
> **Se for outra:** encurtar a distância até o sorteio o põe antes da extração em certos dias da
> semana.

### C-3 — Cada trecho próprio do Cefor que fica no texto

> **Resposta recomendada:** a espécie da tabela, depois da reescrita.

| Trecho do 28/2026 | Depois da reescrita | Resposta recomendada |
|---|---|---|
| "A Diretora do Centro de Referência…"; a comissão "designada pela Diretora do Cefor – Ifes" | "A Direção-Geral desta Unidade…"; "designada pela Direção-Geral da Unidade" | reescritos |
| "O Software usado pelo Cefor…", a transmissão "no canal do Cefor no Youtube", "por dois servidores" | o método publicado no Edital, com a semente da Loteria Federal | reescrito — contradizia o método do GPS |
| "página do Cefor", "sítios do Ifes e do Cefor", "Página do CEFOR/IFES", os endereços eletrônicos do Cefor | "página deste processo seletivo" | reescritos |
| a equipe multiprofissional "do Cefor" e o "Napne do Centro de Referência… (Cefor)" | "da Unidade" | reescritos |
| "Sistema Acadêmico do Cefor/Ifes", "matrículas não aceitas pelo Cefor/Ifes", "Setor de Seleção do Cefor", "CGE do Cefor-Ifes" | "do Ifes", "setor responsável pela seleção", "setor responsável pelo ensino da Unidade" | reescritos; "Sistema Acadêmico do Ifes" **vale para a instituição** |
| "software Adobe Flash Player (disponível em https://get.adobe.com/…)", nos requisitos da entrevista por vídeo | retirado | reescrito — o programa foi descontinuado em 2020, e exigi-lo hoje recusaria quem cumpre o resto |
| "Comprovante de votação das eleições de 2024" | "da última eleição" | reescrito |
| os sete polos (nomes dos Perfis), o curso, a matriz e o semestre de 2026 | mantidos | **exemplo a substituir** |
| "selecaoextensao.cefor@ifes.edu.br", o WhatsApp "(27) 3198-0925", "napne.cefor@ifes.edu.br" | mantidos | **exemplo a substituir** |
| a Resolução CS nº 10/2017 (no fundamento das 14 Regras Normativas e no texto), a "Política de Ações Afirmativas da Pós-Graduação", as Resoluções CS 59/2011 e 32/2015 | mantidos | **vale para a instituição** — **e a revisão confere se a CS nº 10/2017 continua vigente** |

### C-4 — Os anexos esperados

> **Resposta recomendada:** **ANEXO II (Requerimento de Matrícula), ANEXO III (autodeclaração
> étnico-racial), ANEXO IV (autodeclaração para pessoa com deficiência) e ANEXO VI (termo de
> consentimento)**; o Anexo I reescrito para o Cronograma.
> **Por quê:** os quatro são citados no texto e nos nomes dos documentos, e são formulários da
> Unidade — nenhum é distribuído nesta entrega (Q-MR-5). **Uma correção da fonte**: o item 6.10.4 do
> 28/2026 mandava o candidato indígena preencher o "ANEXO IV", que é a autodeclaração PcD; o modelo
> diz "ANEXO III", a autodeclaração étnico-racial — a divergência foi registrada pela extração de
> 16/12 e conferida pelo segundo leitor.
> **Se for outra:** o anexo dispensado sai do texto e do nome do documento, numa versão nova.

### C-5 — As limitações conferidas

> **Resposta recomendada:** **aceito** — as quatro, confirmadas pela
> [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md), são aceitáveis.
> **Por quê:** nenhuma muda a ordem nem quem ocupa a vaga: os documentos condicionais (C-5.1) ficam
> no texto; a comissão sem número de avaliadores (M3-6) decide como o edital decide; a ampla sem nome
> (aviso do GPS) é o que o edital quer; a sequência de convocação ausente (M3-7) deixa a quem conduz a
> escolha de lista para a vaga que se abrir depois — como no 28/2026.
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441).

---

## Perguntas do modelo 3

### M3-1 — Tamanho do cadastro de reserva **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — ilimitado.
> **Por quê:** item 8.11: os suplentes são chamados pela ordem do sorteio, sem número máximo.
> **Se for outra:** limitado a N, o suplente N+1 de cada lista não é chamado.

### M3-2 — Caráter dos três procedimentos **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — três Etapas decisórias, eliminatórias e não
> classificatórias.
> **Por quê:** itens 6, 7 e 8.3: o indeferido na análise documental sai e a vaga vai ao próximo; as
> verificações deferem ou indeferem, sem nota. A verificação da suíte confere o caráter das três no
> derivado.
> **Se for outra:** classificatória mudaria a ordem por uma nota que o edital não dá; não eliminatória
> manteria o indeferido.

### M3-3 — Efeito do "não elegível" na verificação PcD **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — sai da reserva e segue na ampla.
> **Por quê:** itens 7.2 e 7.3 (a equipe verifica a elegibilidade) e 4.3.1 (quem concorre à reserva
> concorre também à ampla). É interpretação: o edital não escreve o efeito, e a resposta que não tira
> da ampla quem nela concorreu é a de menor dano. A verificação da suíte confere o efeito no derivado.
> **Quem entra e quem sai:** a candidata sorteada em 2º na lista PcD do Polo Iúna, não elegível,
> deixa a vaga PcD para a 3ª da lista e continua na posição que o sorteio da ampla lhe deu.
> **Se for outra ("eliminado do certame"):** ela sai também da ampla, mesmo que lá estivesse dentro
> das vagas.

### M3-4 — Recurso do sorteio e da análise documental

> **Resposta recomendada:** **aceito a proposta** — 2 dias corridos da divulgação.
> **Por quê:** item 9.1 e o Cronograma (o resultado num dia, o recurso até dois dias depois).
> **Se for outra:** muda a data do resultado dos recursos e a do resultado final.

### M3-5 — Forma de convocação

> **Resposta recomendada:** **aceito a proposta** — por publicação.
> **Por quê:** o 28/2026 publica resultados e convocações na página do processo seletivo; o e-mail do
> item 10.3 é só para a regularização do indeferido.
> **Se for outra:** e-mail individual muda quem tem de ser avisado e quando o prazo corre.

### M3-6 — Unanimidade da comissão de verificação

> **Resposta recomendada:** **aceito a proposta** — não configurada.
> **Por quê:** o 28/2026 não diz quantos membros avaliam cada candidato; configurar N pareceres seria
> regra que o edital não tem. A Unidade que tiver a regra a configura no derivado (`165`).
> **Se for outra:** N pareceres e unanimidade mudam quem é deferido quando um avaliador diverge.

### M3-7 — Sequência de convocação das vagas que surgirem depois

> **Resposta recomendada:** **aceito a proposta** — não declarada; o GPS adverte, sete vezes, e quem
> conduz decide.
> **Por quê:** o 28/2026 não a declara. Uma sequência (por exemplo, AC–PcD–PPI) seria regra inventada.
> **Se for outra:** com sequência, o GPS decide de que lista sai a vaga aberta por desistência.

### M3-8 — Documentos só de indígenas, e o alistamento militar

> **Resposta recomendada:** **aceito a proposta** — fora.
> **Por quê:** a conferência confirmou que o GPS só admite condição em documento obrigatório da
> convocação; os três são exigidos na inscrição, só de alguns.
> **Se for outra:** obrigatórios a todos exigiriam de quem não deve; a comissão os confere na
> verificação, pelo texto do item 5.4 i.

### M3-9 — Anexos esperados

> **Resposta recomendada:** **ANEXOS II, III, IV e VI**, com a correção da remissão do item 6.10.4;
> o Anexo I reescrito.
> **Por quê:** ver C-4.
> **Se for outra:** como em C-4.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida** pela resposta recomendada. **Aprovado pelo usuário em 21/12/2026.**
- [x] **As respostas aplicadas** ao `v1.json`: a reescrita (com a correção do Anexo III), os trechos,
  os quatro anexos esperados e o efeito esperado de cada polo e de cada Etapa.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro. Apresentada ao usuário com este registro, aprovado em 21/12/2026.
- [x] **A entrada no catálogo** com `revisao_de_dominio` apontando este registro, e a verificação da
  suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 3.
