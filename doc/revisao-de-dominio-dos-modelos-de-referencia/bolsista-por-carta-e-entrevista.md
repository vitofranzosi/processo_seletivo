# Revisão de domínio — modelo 8: Seleção de bolsista de pesquisa ou extensão por carta e entrevista

> **Status: Proposta do agente — aguarda aprovação do usuário.** Cada pergunta traz a **resposta
> recomendada**, com a cláusula do 47/2025 ou a evidência do estudo de 16/12 que a sustenta e o que
> muda se a resposta for outra. Nada aqui foi aprovado. **Fazer o merge do PR que traz este registro
> equivale a aprovar as respostas recomendadas**, que passam a ser a revisão de domínio do modelo
> (T050); recusar uma delas é pedir a mudança no PR, antes do merge. **A M8-3, o desempate, é a que
> mais pede a leitura de quem aprova.**

| | |
|---|---|
| **Modelo** | `bolsista-por-carta-e-entrevista`, versão 1 (a lançar) |
| **Edital de referência** | Edital 47/2025 do Cefor/Ifes — bolsista de iniciação à extensão no PROEXT-PG |
| **Família** | B4 · 9 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M8-1 a M8-8) |
| **Fontes** | [catálogo de 16/12, modelo 8](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-047-2025.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **O que foi reescrito** | [reescritas/bolsista-por-carta-e-entrevista.json](reescritas/bolsista-por-carta-e-entrevista.json) · [metadados/bolsista-por-carta-e-entrevista.json](metadados/bolsista-por-carta-e-entrevista.json) |
| **Prévia do derivado** | [PDF](previas/previa-bolsista-por-carta-e-entrevista-v1.pdf) · [texto](previas/previa-bolsista-por-carta-e-entrevista-v1.txt) — 7 páginas, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 — sem a designação de Q-MR-6 |
| **Quem aprova** | o usuário, pelo merge do PR |

**O que o modelo é, em uma frase.** Uma bolsa; a inscrição pede a carta de apresentação e os
comprovantes dos requisitos; a ordem é a da nota da Entrevista, por quatro critérios; no empate, 1º a
experiência no projeto, 2º a experiência em programação, 3º o mais idoso; a convocação segue a ordem
dentro da validade de um ano, sem fase de recurso.

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte o aplica, submete e
classifica cinco candidatos fictícios a cada execução, conferindo os três critérios de desempate na
ordem da cláusula (FR-10430). **Passar na suíte prova compatibilidade, e não adequação** (FR-10433).

---

## A pergunta de norma: M8-3 — Desempate **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — a ordem do 47/2025: **1º a maior experiência no
> projeto, 2º a maior experiência em programação, 3º o mais idoso.**

**A cláusula.** Item 4.2: "a) Candidato com maior experiência no Projeto Corte de Lovelace; b)
Candidato com maior experiência em Programação; c) Candidato mais idoso, conforme Art. 27 do Estatuto
do Idoso (Lei Federal nº 10.741/2003)."

**A pergunta.** O Estatuto da Pessoa Idosa, art. 27, parágrafo único, diz que, em **concurso
público**, o primeiro critério de desempate é a idade, com preferência à mais elevada. Se a
instituição entender que ele alcança esta seleção, "o mais idoso" sobe para primeiro.

**Por que a recomendação é manter a ordem do edital:**

1. **É o que o edital escreve, citando o próprio artigo.** O 47/2025 conhecia o art. 27 — cita-o na
   alínea c — e mesmo assim pôs a idade em terceiro. A mesma Unidade, no 14/2026 (bolsistas UAB), pôs
   a idade em primeiro: a leitura do Cefor muda de edital para edital, e o modelo reproduz a do seu.
2. **A seleção de bolsista de extensão não provê cargo.** O parágrafo único fala de concurso público;
   a bolsa do PROEXT-PG não cria vínculo (capítulo 1 do edital: "não originará qualquer vínculo
   empregatício").
3. **A alternativa iria além da norma no GPS.** O Estatuto protege a pessoa idosa (60 anos ou mais);
   o GPS não tem critério condicional à idade, e "o mais idoso primeiro" valeria para todos — entre um
   candidato de 24 e um de 22 anos também.

**Quem entra e quem sai — exemplo.** Uma vaga; dois candidatos empatados com 85 pontos na Entrevista.
Ana tem 25 anos e 12 meses no projeto; Bruno tem 62 anos e nenhum mês no projeto.

| | Ordem do 47/2025 (recomendada) | Idade em primeiro |
|---|---|---|
| Fica com a bolsa | **Ana** (mais experiência no projeto) | **Bruno** (mais idoso) |
| Entre dois de 24 e 22 anos, empatados, o de 22 com mais tempo no projeto | o de 22 | o de 24 — a idade decide mesmo sem pessoa idosa no empate |

**Se for outra resposta.** O marco do Perfil muda a ordem dos critérios (a idade sobe para primeiro),
e o efeito esperado da verificação muda junto (`verificacao.perfis.P01.ordem_esperada`), antes do
merge — é uma linha no arquivo e outra nos metadados. Se a instituição entender que o art. 27 alcança
toda seleção de bolsista, a pergunta vale também para os modelos que vierem da família B1.

---

## Perguntas comuns

### C-1 — Hora

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro, 00h00 a 23h59.
> **Por quê:** o 47/2025 escreve "até as 23h59 do horário de Brasília" para as inscrições; o
> "até as 18h" do resultado final fica no texto como horário de divulgação.
> **Se for outra:** uma hora de expediente precisa estar no texto e em cada Evento.

### C-2 — Distâncias

> **Resposta recomendada:** **aceito a proposta** — as do 47/2025; não há sorteio.
> **Se for outra:** encurtar o intervalo até as entrevistas aperta a convocação.

### C-3 — Trechos próprios do Cefor

> **Resposta recomendada:** a espécie da tabela, depois da reescrita.

| Trecho do 47/2025 | Depois da reescrita | Resposta recomendada |
|---|---|---|
| "A Coordenadoria Geral de Pesquisa e Extensão do Cefor (CGPE)… abrem" | "O setor responsável pela pesquisa e extensão desta Unidade do Instituto Federal do Espírito Santo (Ifes)… abre" | reescrito |
| **"coordenado pela professora Dra. Márcia Gonçalves de Oliveira (Siape: 1018213), professora do Cefor"** | "coordenado por docente da Unidade" | reescrito — **nome e matrícula de uma servidora são dado pessoal**, e o modelo não os carrega para outra Unidade |
| as páginas do Cefor e do Ifes, a CGPE nas disposições finais | "página deste processo seletivo", "setor responsável pela pesquisa e extensão da Unidade" | reescritos |
| o nome do arquivo "EDITAL 47/2025" exigido na inscrição | retirado | reescrito — no GPS, cada documento vai no campo dele, e o número é do Edital derivado |
| "Somente serão admitidas inscrições via e-mail", contra o formulário eletrônico do mesmo capítulo 3 | "Somente serão admitidas inscrições solicitadas no período previsto no Cronograma" | reescrito — a contradição do edital (16/12: "o canal de inscrição: formulário num item e e-mail em outro") resolvida pelo formulário, que é o canal do GPS |
| o projeto "Oficinas de formação Tecnológica 4.0…", o "Programa Corte de Lovelace" (no Perfil, nas seções e no 1º critério de desempate), o período 01/04/2025 a 31/03/2026, os municípios, o valor de R$ 700,00, "selecaoextensao.cefor@ifes.edu.br" | mantidos | **exemplo a substituir** |
| a Portaria CAPES nº 76/2024 e a Portaria Conjunta CAPES/SESu nº 1/2023 | mantidas | **vale para a instituição** — regem a bolsa do PROEXT-PG em qualquer Unidade que receba o programa |

### C-4 — Anexos esperados

> **Resposta recomendada:** **ANEXO III (declaração de anuência da chefia imediata)** como anexo
> esperado; o Anexo I reescrito para o Cronograma; **o Anexo II (critérios da Entrevista) reescrito
> para o barema da Etapa**, que o GPS publica com os quatro critérios e as pontuações.
> **Por quê:** a declaração é formulário da Unidade, assinado pela chefia do servidor; nenhum
> formulário é distribuído nesta entrega (Q-MR-5).
> **Se for outra:** dispensar a declaração tira a remissão do capítulo 1, e com ela a anuência exigida
> do servidor.

### C-5 — Limitações conferidas

> **Resposta recomendada:** **aceito** — as quatro, confirmadas pela
> [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md), são aceitáveis.
> **Por quê:** nenhuma muda a ordem: a carta não é pontuada no edital; a declaração da chefia e o
> documento genérico dos requisitos afetam só o que se entrega; as faixas qualitativas ficam como
> orientação de quem avalia.
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441).

---

## Perguntas do modelo 8

### M8-1 — Caráter da Entrevista

> **Resposta recomendada:** **aceito a proposta** — classificatória, não eliminatória.
> **Por quê:** item 4.1, a ordem decrescente dos pontos; não há nota mínima. A suíte confere o caráter
> no derivado.
> **Se for outra:** com nota mínima, quem tirasse abaixo sairia mesmo dentro da vaga.

### M8-2 — Ordem e corte

> **Resposta recomendada:** **aceito a proposta** — pontuação da Entrevista (peso 1); alvo: a vaga;
> admite continuação.
> **Por quê:** itens 4.1, 5.1 e 7.4: a convocação segue a classificação, conforme a necessidade e a
> existência de bolsa, dentro da validade de um ano. A suíte confere: dos cinco fictícios, só o
> primeiro fica dentro do corte.
> **Se for outra:** sem continuação, as convocações posteriores dentro da validade não acontecem.

### M8-4 — Unidade da "maior experiência"

> **Resposta recomendada:** **meses, escritos no rótulo dos dois fatos** — "Experiência no projeto, em
> meses" e "Experiência em programação, em meses". **Já aplicada** ao `v1.json`.
> **Por quê:** o edital não diz a unidade; o fato do GPS é número inteiro, e o mês é a menor unidade
> que o edital usa em outras experiências da Unidade (o 14/2026 conta a docência em EaD "em mês"). O
> rótulo do segundo fato também passou a dizer "programação", que é a palavra da alínea b — em 16/12
> ele dizia "área de atuação".
> **Se for outra (anos):** 11 e 12 meses empatam em zero e um ano, e a ordem entre eles muda.

### M8-5 — Cadastro de reserva **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — ilimitado.
> **Por quê:** itens 6.1 e 7.4 supõem convocação posterior, sem número.
> **Se for outra:** limitado a N, o N+1 não é chamado mesmo com bolsa disponível.

### M8-6 — Declaração da chefia imediata, só de servidor do Ifes

> **Resposta recomendada:** **aceito a proposta** — fora como documento; anexo esperado (Anexo III).
> **Por quê:** a conferência confirmou que o GPS só admite condição em documento obrigatório da
> convocação.
> **Se for outra:** obrigatória a todos a exigiria de quem não é servidor.

### M8-7 — Comprovantes dos requisitos

> **Resposta recomendada:** **aceito a proposta** — o documento genérico, a desdobrar pela Unidade.
> **Por quê:** o 47/2025 não os lista; listar seria inventar a exigência.
> **Se for outra:** a Unidade desdobra no derivado, um documento por requisito.

### M8-8 — Anexos

> **Resposta recomendada:** ver C-4 — ANEXO III esperado; os Anexos I e II reescritos.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida** pela resposta recomendada. **Falta a aprovação
  do usuário**, que é o merge do PR — sobretudo a da M8-3.
- [x] **As respostas aplicadas** ao `v1.json`: a reescrita, os rótulos da M8-4, os trechos, o anexo
  esperado e o efeito esperado do Perfil, com os três critérios de desempate.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro. **Falta a leitura de
  quem aprova.**
- [x] **A entrada no catálogo** com `revisao_de_dominio` apontando este registro, e a verificação da
  suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 8.
