# Revisão de domínio — modelo 4: Ingresso em curso por análise de títulos, com reserva de vagas

> **Status: Aprovada pelo usuário em 21/12/2026.** As respostas foram **propostas pelo agente**, cada
> uma com a cláusula ou a evidência que a sustenta, e **aprovadas pelo usuário em bloco**, junto com as
> dos outros modelos da primeira leva, na resposta "Aprovar e fazer merge" ao PR #672 (comunicada pela
> sessão da spec 201). As **respostas recomendadas** abaixo são, desde então, as respostas desta
> revisão de domínio; o texto delas não foi reescrito.
> A M4-1 (a reserva da SECTI) foi decidida pelo usuário antes da aprovação, também em 21/12.

| | |
|---|---|
| **Modelo** | `ingresso-por-titulos-com-reserva`, versão 1 (a lançar) |
| **Edital de referência** | Edital 154/2025 do Cefor/Ifes — Especialização em Docência para Educação Profissional e Tecnológica (Programa UnAC), cinco polos |
| **Família** | E3 · 7 publicações no acervo inventariado em 16/12 |
| **Roteiro** | [specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md](../../specs/201-modelos-de-referencia-do-gps/revisao-de-dominio.md) (C-1 a C-5, M4-1 a M4-8) |
| **Fontes** | [catálogo de 16/12, modelo 4](../biblioteca-de-modelos-2026-12-16/catalogo.md) · [extração](../biblioteca-de-modelos-2026-12-16/extracoes/edital-154-2025.json) · [conferência das limitações](../conferencia-dos-modelos-de-referencia-2026-12.md) |
| **O que foi reescrito** | [reescritas/ingresso-por-titulos-com-reserva.json](reescritas/ingresso-por-titulos-com-reserva.json) (o texto e o quadro dos cinco polos) · [metadados/ingresso-por-titulos-com-reserva.json](metadados/ingresso-por-titulos-com-reserva.json) |
| **Prévia do derivado** | [PDF](previas/previa-ingresso-por-titulos-com-reserva-v1.pdf) · [texto](previas/previa-ingresso-por-titulos-com-reserva-v1.txt) — 17 páginas, com as inscrições abrindo em 01/06/2027 |
| **Quem propõe** | Claude (agente), a pedido do usuário, em 21/12/2026 |
| **Quem aprovou** | o usuário, em 21/12/2026, em bloco com os outros modelos da leva |

**O que o modelo é, em uma frase.** Cinco polos, cada um com 36 vagas: 25 de ampla concorrência, 2
para pessoas com deficiência e 9 para pretos, pardos e indígenas; a classificação é pela pontuação de
um barema de títulos e experiência, em cada lista; a análise documental alcança quem está no corte;
a verificação da autodeclaração e a da elegibilidade PcD tiram da reserva e mantêm na ampla; a vaga
reservada não preenchida vai à ampla.

**O que a revisão não faz.** Não confere se o GPS aceita o modelo — a suíte o aplica, submete,
confere o quadro de cada polo e classifica quatro candidatos fictícios com os dois critérios de
desempate (FR-10430). **Passar na suíte prova compatibilidade, e não adequação** (FR-10433).

---

## A pergunta decidida: M4-1 — A reserva para professores da SECTI

> **Resposta: fora — decidida pelo usuário em 21/12.** O quadro de cada polo é o do público geral do
> 154/2025: **25 de ampla, 2 PcD e 9 PPI**, 36 vagas. **Já aplicada** ao `v1.json` (as cinco trocas
> de quadro em [reescritas/](reescritas/ingresso-por-titulos-com-reserva.json)).

**Por quê.** O 154/2025 repartia cada polo em duas partes — "vagas reservadas aos professores de
educação profissional dos Centros Técnicos e do Programa Qualificar ES da SECTI" (2, 1 e 1) e "vagas
para o público geral" (25, 2 e 9). A reserva da SECTI é convênio do Cefor com a Secretaria, e não
regra que outra Unidade herde. A composição de 16/12 somava as duas partes (27, 3 e 10), o que
perdia a reserva da SECTI de qualquer modo e dava 3 PcD onde o percentual publicado (5%) dá 2. Com o
quadro do público geral, os cinco avisos de "quadro diferente do percentual" somem: 2 em 36 e 9 em 36
são os 5% e os 25% da Resolução CS nº 10/2017. O texto do modelo não falava da SECTI (a importação já
deixara de fora o documento dela).

**O aviso que fica.** A primeira limitação do modelo, mostrada no detalhe antes de aplicar, diz que
reservar vagas de um polo a um público específico pede um Perfil para cada público; e o nome de cada
polo é trecho a substituir. **O banner do derivado não mostra texto livre** — o motivo de um trecho é
anotação fora do documento e da lista (FR-10451) —, e por isso o aviso mora no detalhe, e não num item
próprio da lista de revisão.

**Quem entra e quem sai.** No Polo Alegre, o 26º da ampla, que entrava no quadro somado (27 vagas),
fica fora do corte; o 3º da lista PcD também. Nada muda para quem a Unidade não reserva vaga.

---

## Perguntas comuns

### C-1 — Hora

> **Resposta recomendada:** **aceito a proposta** — o dia inteiro, 00h00 a 23h59.
> **Por quê:** o 154/2025 dá às inscrições "até as 23h59 do horário de Brasília".
> **Se for outra:** uma hora de expediente precisa estar no texto e em cada Evento.

### C-2 — Distâncias

> **Resposta recomendada:** **aceito a proposta** — as do 154/2025; não há sorteio.
> **Por quê:** nenhuma distância depende de extração. O GPS avisa que onze Eventos caem em ano
> diferente do ano do Edital — o cronograma de referência atravessa a virada do ano, e a âncora pode
> fazê-lo também; é aviso, e não erro.
> **Se for outra:** encurtar a análise dos títulos aperta a banca.

### C-3 — Trechos próprios do Cefor

> **Resposta recomendada:** a espécie da tabela, depois da reescrita.

| Trecho do 154/2025 | Depois da reescrita | Resposta recomendada |
|---|---|---|
| "A Diretora do Centro de Referência…"; a comissão "designada pela Diretora do Cefor – Ifes"; a equipe multiprofissional "do Cefor"; "CGE do Cefor-Ifes" | "A Direção-Geral desta Unidade…"; "da Unidade"; "o setor responsável pelo ensino da Unidade" | reescritos |
| as páginas do Cefor e do Ifes, a página do curso no portal do Cefor | "página deste processo seletivo"; "a página do curso, na Unidade" | reescritos |
| "Sistema Acadêmico do Cefor/Ifes", "Secretaria Acadêmica do Cefor" | "Sistema Acadêmico do Ifes" (**vale para a instituição**); "Secretaria Acadêmica" | reescritos |
| o Adobe Flash Player nos requisitos da entrevista por vídeo | retirado | reescrito — descontinuado em 2020 |
| "eleições de 2024" no comprovante eleitoral | "da última eleição" | reescrito |
| os cinco polos, o curso, o "Programa Universidade Aberta Capixaba (UnAC-Ifes), do Sistema UniversidadES", o ingresso em fevereiro de 2026, os e-mails e o WhatsApp | mantidos | **exemplo a substituir** |
| o requisito "Residir obrigatoriamente no estado do Espírito Santo", o comprovante de residência no estado e o critério do barema "Residir no Município do Polo… (Abrangência do Programa UnAC)" | mantidos | **exemplo a substituir** — são do programa estadual que financia a oferta, e não do Ifes |
| a Resolução CS nº 10/2017, no fundamento das dez Regras Normativas | mantida | **vale para a instituição** — a revisão confere se continua vigente |

### C-4 — Anexos esperados

> **Resposta recomendada:** **ANEXOS II, III, V, VI, VII, VIII, IX e X** como anexos esperados; o
> Anexo I reescrito para o Cronograma.
> **Por quê:** os oito são citados no texto ou nos nomes dos documentos, e são formulários da Unidade
> (o requerimento de matrícula, as duas autodeclarações, a ficha de avaliação dos títulos, a
> declaração de residência de terceiro, o termo de consentimento, a declaração de ciência das
> atividades presenciais) ou dados dela (os polos de apoio, Anexo X). Nenhum é distribuído (Q-MR-5).
> **Se for outra:** o anexo dispensado sai do texto e do nome do documento, numa versão nova.

### C-5 — Limitações conferidas

> **Resposta recomendada:** **aceito** — as que ficam são aceitáveis.
> **Por quê:** a [conferência](../conferencia-dos-modelos-de-referencia-2026-12.md) registra que a da
> SECTI **mudou** (decisão de 21/12) e que a do quadro PcD acima do percentual **foi resolvida** pela
> mesma decisão; as outras duas — os cinco documentos com condição e o comprovante de colação de grau
> só no texto — estão confirmadas e não mudam a ordem.
> **Se for outra:** a limitação recusada tira o modelo da leva (FR-10441).

---

## Perguntas do modelo 4

### M4-2 — Desempate **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — 1º a maior experiência profissional no perfil, em
> meses; 2º o mais idoso.
> **Por quê:** item 6.4, do edital. É seleção para ingresso em curso, e não concurso público, e o
> edital escreve a ordem; o GPS a confere com quatro fictícios na suíte.
> **Quem entra e quem sai:** Caio e Bia empatam com 80 pontos e 30 meses de experiência; Caio é mais
> velho e fica à frente. Ana, com 80 pontos e 24 meses, fica atrás dos dois mesmo sendo mais velha
> que Bia.
> **Se for outra (idade primeiro):** Ana passaria à frente de Bia.

### M4-3 — Ordem e corte

> **Resposta recomendada:** **aceito a proposta** — pontuação da Prova de Títulos; alvo: a linha do
> quadro; governa a análise documental; admite continuação; sem excedente.
> **Por quê:** itens 6.1 a 6.3 (classificação de 0 a 100) e 11.2 ("próximo suplente"); o edital não
> diz quantos suplentes analisar de imediato.
> **Se for outra:** um excedente analisaria documentos de suplentes antes de haver vaga.

### M4-4 — Reversão

> **Resposta recomendada:** **aceito a proposta** — por saldo.
> **Por quê:** item 4.3: "Na hipótese do não preenchimento total das vagas destinadas às ações
> afirmativas (PPI e PcD), o quantitativo de vagas será destinado para a respectiva ampla
> concorrência."
> **Se for outra:** por esgotamento, a vaga reverte só quando a lista não tem aprovado.

### M4-5 — Efeito das verificações PPI e PcD **[expressa]**

> **Resposta recomendada:** **aceito a proposta** — o indeferido e o ausente saem da reserva e seguem
> na ampla, nas duas.
> **Por quê:** item 7.9.16 (o indeferido é mantido na ampla); a ausência e o efeito da verificação PcD
> não estão escritos, e a resposta que não tira da ampla quem nela concorreu é a de menor dano.
> **Se for outra:** "eliminado" tira o candidato também da ampla.

### M4-6 — Caráter das Etapas

> **Resposta recomendada:** **aceito a proposta** — títulos classificatória; as três verificações
> eliminatórias (interpretação: o edital não declara o caráter).
> **Se for outra:** títulos eliminatória exigiria nota mínima, que o edital não tem.

### M4-7 — Cadastro, recurso e convocação

> **Resposta recomendada:** **aceito a proposta** — cadastro ilimitado (item 11.2); recurso de 2 dias
> corridos (o Cronograma); convocação por publicação.

### M4-8 — Anexos esperados

> **Resposta recomendada:** ver C-4.

---

## O que encerra esta revisão (evidência)

- [x] **Este registro, com cada pergunta respondida**: a M4-1 pela decisão do usuário, as outras pela
  resposta recomendada. **Aprovado pelo usuário em 21/12/2026.**
- [x] **As respostas aplicadas** ao `v1.json`: a reescrita, o quadro do público geral nos cinco polos,
  os trechos, os oito anexos esperados e o efeito esperado de cada polo e de cada Etapa.
- [x] **A prévia do documento** de um derivado, guardada junto deste registro. Apresentada ao usuário com este registro, aprovado em 21/12/2026.
- [x] **A entrada no catálogo** com `revisao_de_dominio` apontando este registro, e a verificação da
  suíte verde com o arquivo final (T051).

Uma resposta **"fora"** encerra a revisão com este registro e sem a entrada no catálogo (FR-10441):
neste PR, seria tirar o commit do modelo 4.
