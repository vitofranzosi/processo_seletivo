# Revisão de domínio — modelo 5: Seleção de bolsistas por títulos e entrevista, com vagas por código

> **Status: fora da leva, por decisão do usuário de 21/12** (FR-10441). A M5-6 — os grupos de
> prioridade — está respondida: o 14/2026 segue o art. 20 da Portaria CAPES nº 309/2024, que põe os
> docentes efetivos do campus à frente na Entrevista, e o GPS não representa grupos de prioridade; um
> modelo sem eles levaria a um Edital UAB em desacordo com a portaria. O modelo não tem versão no
> catálogo, e espera uma spec dos grupos de prioridade (a lacuna "grupos de prioridade na convocação
> para a Etapa" do estudo de 16/12). **O modelo 7 (114/2026) sai pelo mesmo motivo.** As outras
> perguntas ficam respondidas como proposta, para servir à versão que vier depois daquela spec.

| | |
|---|---|
| **Modelo** | `bolsistas-por-titulos-e-entrevista` — **sem versão no catálogo** |
| **Edital de referência** | Edital 14/2026 do Cefor/Ifes — Professor Formador/Conteudista para orientação de TFC (UAB/CAPES) |
| **Família** | B1 · 32 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M5-1 a M5-8) |
| **Fontes** | [catálogo de 16/12, modelo 5](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-014-2026.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **Prévia** | não há: o modelo não chegou ao arquivo final, e a prévia é evidência de quem entra |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 |
| **Quem aprova** | o usuário, pelo merge do PR |

---

## A pergunta que decide: M5-6 — grupos de prioridade **[expressa]**

> **Resposta: fora — decidida pelo usuário em 21/12.** O modelo sai da leva com este registro.

**O que o 14/2026 manda.** "O processo seletivo atenderá a Portaria nº 309, de 27 de setembro de
2024, conforme artigo 20: [...] os processos seletivos deverão priorizar a participação dos docentes
efetivos do quadro da instituição, sendo admitida a ocupação de vagas não preenchidas por professores
externos" (item 4). Daí os três grupos — Grupo 1, docentes do Ifes lotados no campus ofertante; Grupo
2, docentes do Ifes de outros campi; Grupo 3, externos —, que o candidato escolhe na inscrição, e a
regra do capítulo 6: "serão convocados para Entrevista os 10 (dez) Professores Concursados do Ifes do
Grupo 1 mais bem classificados na Prova de Títulos, por código de inscrição e, [...] caso o número de
classificados deste grupo seja menor que 10 (dez) candidatos por código de inscrição, serão
convocados Professores Concursados do Grupo 2 e Professores Externos do Grupo 3, conforme
classificação". A classificação final é apresentada "de acordo com os grupos definidos no item 4".

**O que o modelo de 16/12 faz.** O marco da Prova de Títulos corta os 10 melhores nos títulos, por
código, **sem olhar o grupo** — o GPS não tem prioridade por grupo, e a
[conferência](../conferencia-dos-modelos-de-referencia-2026-12.md) a confirmou: o corte escolhe pela
ordem da nota, e a ordem só desempata por fato ou Etapa.

**Quem entra e quem sai — exemplo.** Código TFC 01, 1 vaga. Inscrevem-se 3 docentes do Grupo 1 (65,
60 e 55 pontos nos títulos), 2 do Grupo 2 (80 e 75) e 10 externos do Grupo 3 (de 90 a 70).

| | Pela regra do 14/2026 | Pelo modelo, no GPS |
|---|---|---|
| Vão à Entrevista | os 3 do Grupo 1, e completam os 10 os mais bem classificados do Grupo 2 e do Grupo 3 juntos: os 2 do Grupo 2 e 5 externos | os 10 melhores nos títulos: 2 do Grupo 2 e 8 externos — **nenhum docente do Grupo 1** |
| Fica com a vaga | o docente do Grupo 1 com a maior média, se ele fizer a Entrevista | o externo ou o docente de outro campus com a maior média |

O docente do campus, que a Portaria manda priorizar, nem é entrevistado. **A limitação muda quem é
selecionado e não pode ficar no texto**: quem conduz não tem como desfazer o corte do marco, que é
publicado pelo sistema.

**Por que não "um Perfil por grupo", a alternativa do roteiro.** A vaga do código é uma só, e os
grupos a disputam em ordem: o Grupo 1 primeiro, e os Grupos 2 e 3 juntos, pela nota, só com o que
sobrar. Três Perfis dividiriam a vaga em três, ou dariam a vaga ao Grupo 1 sem como passá-la adiante
— o GPS não reverte vaga entre Perfis. A outra modelagem que o domínio sugere — o Grupo 1 como lista
reservada com toda a vaga do código e a reversão para a ampla por esgotamento — chega perto da regra,
mas é uma interpretação que nenhum edital do acervo escreve, e muda o corte da Entrevista de um jeito
que precisaria ser conferido caso a caso; é trabalho de modelo novo, e não desta revisão.

**O que faria o modelo entrar.** Uma forma de o GPS ordenar por grupo antes da nota — prioridade
declarada no Perfil, com a regra de quem ocupa a vaga não preenchida. **Fica registrado como achado de
produto, sem escopo**: a Portaria CAPES nº 309/2024 vale para toda seleção de bolsista UAB de
Professor Formador e Conteudista, e a família B1 tem 32 publicações no acervo.

---

## As outras perguntas, para o registro

Respondidas para que a revisão fique completa, e para servir a uma versão futura. Nenhuma delas tira
o modelo da leva sozinha.

### C-1 — Hora

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro; "após as 16 h" do resultado final
> (capítulo 9) fica no texto.

### C-2 — Distâncias

> **Resposta recomendada:** **aceito a proposta** — as do 14/2026; não há sorteio, e nenhuma distância
> depende de extração.

### C-3 — Trechos próprios do Cefor

> **Resposta recomendada:** reescrever a abertura e as páginas como nos outros modelos; **exemplo a
> substituir**: o curso (GEPT), o campus ofertante (Cariacica), os sete códigos, o e-mail
> "selecaouabcefor@gmail.com", o endereço do Cefor para a entrega dos formulários e o curso
> "Formação para Orientação de Trabalhos Acadêmicos Finais na EaD" ofertado pelo Cefor; **vale para a
> instituição**: as Portarias CAPES nº 33/2023, nº 309/2024 e nº 506/2025 e o Decreto nº 12.456/2025,
> que regem a bolsa UAB em qualquer Unidade. **Uma divergência da fonte para quem retomar o modelo**:
> o capítulo 1 cita a "Portaria nº 309/2025", e as outras remissões, a de 2024.

### C-4 — Anexos esperados

> **Resposta recomendada:** o Anexo I (Cronograma) se reescreve; o Anexo III (quadro de perfil) se
> reescreve para os Perfis; os Anexos IV e V (fichas de avaliação) se reescrevem para o barema das
> Etapas — ver M5-8; o Anexo II (ficha de inscrição) fica como **anexo esperado**.

### C-5 — Limitações conferidas

> **Resposta recomendada:** **a primeira não é aceitável** (M5-6, acima); as outras quatro, confirmadas
> pela conferência, seriam.

### M5-1 — Caráter da Prova de Títulos

> **Resposta recomendada:** **aceito a proposta** — classificatória, não eliminatória; elimina-se pelo
> corte para a Entrevista (capítulo 6: "Os candidatos não convocados para a Entrevista, não serão
> classificados"). Eliminatória exigiria nota mínima, que o edital não tem, e a publicação recusa.

### M5-2 — Caráter da Entrevista

> **Resposta recomendada:** **aceito a proposta** — classificatória; a falta desclassifica (item 6.3),
> e não há nota mínima.

### M5-3 — Marco da classificação final

> **Resposta recomendada:** **aceito a proposta** — média aritmética dos títulos e da Entrevista (item
> 9.1), alvo = vagas do código, excedente 9, sem continuação: a lista final não passa dos 10
> entrevistados.

### M5-4 — Cadastro de reserva **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — limitado aos 9 do corte: o 11º nos títulos nunca é
> chamado, porque não foi entrevistado (capítulo 6).

### M5-5 — Recursos

> **Resposta recomendada:** **aceito a proposta** — títulos, 3 dias; classificação final, 2 dias (o
> Cronograma).

### M5-7 — Terceiro critério de desempate (o curso Moodle) **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — fora: o fato declarado do GPS é data ou número
> inteiro (conferido). O empate que chegasse ao terceiro critério ficaria com o resultado do GPS para
> o empate residual. A ordem dos dois primeiros — 1º o mais idoso, "conforme Art. 27 do Estatuto do
> Idoso", 2º a experiência em EaD — é do edital (item 9.2).

### M5-8 — A ficha que o candidato preenche (Anexo IV)

> **Resposta recomendada:** a remissão sai do texto, e a banca pontua pelo barema das Etapas, que o
> GPS publica: a "expectativa de pontuação" do candidato não muda nota nenhuma.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida**, e a resposta **"fora"** na M5-6, **decidida
  pelo usuário em 21/12**.
- [ ] As respostas aplicadas ao `v1.json` — **não se aplica**: o modelo sai da leva.
- [ ] A prévia do documento — **não se aplica**.
- [ ] A entrada no catálogo — **não se aplica**.

Uma resposta "fora" encerra a revisão com este registro e sem a entrada no catálogo (FR-10441).
