# Auditoria — Validade do processo seletivo

*Auditoria técnico-funcional de 15/12/2026, feita sobre a `main` em `29278f4c`, depois da `186`. Não
havia PR aberto no repositório nessa data. Nada foi implementado nem migrado, nenhuma spec foi
alterada, e o Spec Kit não foi aberto. Os caminhos de código são relativos a
`backend/processo_seletivo/`, salvo quando começam por `backend/`, `specs/` ou `doc/`. As linhas
citadas são as do commit lido.*

**A pergunta.** O GPS consegue representar, interpretar, executar, comunicar e auditar o prazo de
validade de um processo seletivo — a declaração do Edital, o marco inicial, o término efetivo, a
prorrogação e o que pode ou não ser feito depois do término? Se não consegue, qual é a evolução mais
simples, coerente com a Constituição e com os mecanismos que já existem?

**Convenção.** Cada afirmação leva uma marca:

- **[V] Verificado**: lido no código, num artefato do repositório ou num Edital real nesta sessão,
  com a referência.
- **[E] Referência externa**: norma de fora do repositório, citada de memória. Precisa da confirmação
  da área jurídica antes de virar requisito.
- **[I] Inferência**: conclusão tirada do que foi verificado, sem execução que a confirme.
- **[R] Recomendação**: proposta desta auditoria. Não existe no sistema.
- **[Q] Decisão pendente**: cabe ao responsável pelo produto (§13).

Os identificadores `VAL-` (achados) e `Q-VAL-` (decisões) são desta auditoria. Não são requisitos de
spec, e nenhum usa os prefixos `FR-`, `SC-`, `UX-` ou `D-`, que `tests/test_citacoes_de_requisito.py`
cobra.

> **Não vira escopo por estar escrito aqui.** Governança é do usuário (`CLAUDE.md`). O que segue é
> diagnóstico e proposta. Decidir se a validade será construída, em que recorte e em que ordem cabe
> ao responsável pelo produto (§13).

## Decisões do usuário, de 15/12/2026

*Tomadas sobre esta auditoria. Onde divergem do que vem abaixo, prevalecem. A evolução foi
autorizada pelo fluxo SDD, na spec `187-validade-do-processo-seletivo`, com os gates do Spec Kit.*

| Questão | Decisão |
|---|---|
| Arquitetura | Aprovada: regra normativa no conteúdo do Edital, atos auditáveis do início e da prorrogação, condição derivada. Sem ampliar as máquinas de estados, sem módulo autônomo e sem agendador |
| Q-VAL-1 — expiração | **Recusa** de ato novo de provimento: convocação nova, chamada de suplente, substituição que é provimento novo e acréscimo de vagas. Seguem os atos de continuidade: documentos, desfecho, recurso, formalização, requerimento e exportação. A vaga não preenchida segue quando for destinação, e não provimento. Correção não pode disfarçar provimento novo. A revisão da decisão 005 da `097` fica registrada, com a justificativa histórica preservada. Edital sem regra estruturada mantém o comportamento de hoje, sem afirmar validade ilimitada |
| Q-VAL-2 — início | **C2**: registro explícito pela autoridade competente, com sugestão fundamentada. A data é a do fato, e não a do registro. Nunca se deriva da última definitiva nem da data planejada. **A omissão do registro não pode contornar a regra**: propor condição objetiva, pendência no Centro, indicação no fluxo de convocação e encaminhamento direto, sem impedir o que vem antes do resultado final. Preservar a distinção entre "resultado final" e "homologação do resultado final" na declaração e no documento. Avaliar ato comprobatório externo |
| Q-VAL-3 — prorrogação após expirar | **Não disponível** no fluxo ordinário, sem override genérico. Não é interpretação jurídica universal: hipótese excepcional exige confirmação institucional. Investigar a diferença entre a prorrogação extemporânea e o registro posterior de um ato externo praticado durante a validade |
| Q-VAL-4 — vezes não declaradas | **Preservar a indeterminação**: três formas (não prevista; uma única vez; vezes não declaradas). Na terceira, permitir a primeira prorrogação e não as seguintes sem definição institucional, com restrição transparente e sem alterar a redação. Nunca gerar "uma única vez" se o Edital não o disse |
| Q-VAL-5 — formas sem evidência | **Fora**: data fixa, a partir da publicação do Edital, período diferente, validade por Perfil, reuso em nova oferta |
| Q-VAL-6 — UI e legados | Alerta com **60 dias**, pelo Centro e pelo Andamento. Legados estruturáveis pelos mecanismos normativos existentes, sem inventar disposição nem alcançar fatos pretéritos. "Não estruturada" nunca é "ilimitada". Rótulos: "Validade do processo seletivo", "Início da validade", "Término da validade", "Registrar início da validade", "Registrar prorrogação" |
| Q-VAL-7 — Retificação | RC-121 só como referência. **Investigar caso a caso**: antes do início, durante, ampliar, reduzir, incluir ou retirar a prorrogação, após expirar, após prorrogação, correção do fato inicial. Retificação **não reativa** certame expirado e não invalida ato regular |
| Texto × regra | A regra estruturada é a **fonte primária** da redação. O texto livre é complemento, e não pode duplicar nem contradizer a regra. Sem LLM nem interpretação automática de texto |
| Encerrado × validade | Dimensões independentes, e a interface deve comunicar as combinações (encerrado com reserva vigente; expirado com pendências) sem coluna nova na lista de Processos |
| Importação e reaproveitamento | Copiar e importar só a regra, nunca os fatos de execução |

---

## 1. Sumário executivo

1. **A lacuna existe, é antiga, e foi adiada de propósito cinco vezes.** [V] A validade vive só como
   a seção textual "Prazo de validade" (`editais/domain/secoes.py:119`, `:157`). Nenhum código lê
   esse texto. A pendência tem nome desde 07/09 — **P-3**, "validade do Edital, prorrogação e suplente
   para turma futura" (`doc/achados-editais-externos.md:111-120`). Foi deixada fora de escopo nas
   specs `016` (`spec.md:541`), `019` (`:582`, `:815-816`, *"criá-lo é incremento próprio"*), `097`
   (`:376-385`), `130` (`:456`) e `184` (`:704`, `:718`). A matriz de 15/10 a registra como `ED-35` e
   `AV-30` (`doc/auditoria-de-consolidacao-2026-10-15/matriz-pendencias.md:708`, `:2160`).

2. **A ausência tem consequência operacional concreta.** [V] Nada em `convocacao/` nem em `ocupacao/`
   lê o estado do Edital nem qualquer data limite do certame. Com o Processo ATIVO, o sistema convoca,
   acrescenta vaga e chama suplente a qualquer tempo. Isso vale depois do Edital encerrado e depois de
   vencida a validade escrita no texto. A única barreira é encerrar o **Processo**, que corta tudo de
   uma vez, inclusive o que ainda vale (`comissoes/application/__init__.py:76-91`). A spec `130`
   reconhece isso na tela: *"O GPS não sabe se ainda haverá convocação do cadastro de reserva: a
   validade dele está no texto do Edital"* (`interface/templates/interface/processo_confirmar.html:29`).

3. **Os Editais reais declaram validade em duas fórmulas, e só nelas.** [V] Seis Editais de seleção de
   bolsista declaram *"2 anos, a contar da publicação da homologação do resultado final, prorrogável
   uma única vez, por igual período"*. São eles o 140/2025, o 146/2025, o 14/2026, o 89/2026 e o
   90/2026, e o 173/2025 declara o mesmo prazo **sem** prorrogação. Seis Editais FIC repetem palavra
   por palavra *"6 meses, contado a partir da publicação do resultado final, prorrogável por igual
   período"*, sem dizer quantas vezes. Oito Editais **não declaram** validade, e dois deles limitam as
   chamadas pelo "calendário acadêmico do campus". Não há na amostra data fixa, contagem a partir da
   publicação do Edital, nem prorrogação por período diferente (§3.1).

4. **O marco inicial não é derivável com segurança, e isso decide a modelagem.** [V] O GPS não tem
   ato de "resultado final" nem de "homologação do resultado". O resultado sai em `PublicacaoResultado`
   DEFINITIVA, uma cadeia por Perfil × marco × lista, cada uma com o seu `publicado_em`
   (`divulgacao/models.py:48-56`, `:102-111`). Nada designa qual marco é o final
   (`classificacao/domain/marco_intermediario.py:1-15`), e a `017` recusou expressamente equiparar
   "definitiva" a "homologada" (`specs/017-…/spec.md:121-129`). [I] Um Edital com vários Perfis tem
   vários "resultados finais", publicados em dias diferentes e corrigíveis.

5. **A prorrogação de uma autorização já publicada não é Retificação.** [I] A hipótese do pedido se
   sustenta no código. O GPS já distingue a norma (snapshot, retificável) do ato que a executa (cadeia
   append-only com autoridade, documento e sucessão). São exemplos a publicação das inscrições (`148`),
   a de convocados (`149`), a do resultado da Etapa (`185`), o acréscimo de vagas (`097`, `184`) e a
   chamada externa (`184`). Exercer a prorrogação que o Edital já autoriza é ato desse segundo tipo.
   Retificar é mudar a regra.

6. **Recomendação** [R]: abrir uma spec própria, a **187**, com três peças.
   - Uma **regra de validade** estruturada na raiz do conteúdo do Edital. É o degrau 29, `null` no
     acervo, no molde de `appealWindow` (degrau 8) e de `coincidentCpfRule` (`182`).
   - Um **ato da validade** append-only, por Edital, com duas naturezas: o *termo inicial*, que a
     presidência registra com a origem à vista, e a *prorrogação*.
   - Uma **condição derivada**: vigente, expirada, sem termo inicial ou não estruturada. Ela é lida
     pelos atos de convocação e pelas telas, e nunca materializada.

   A máquina de estados do Edital e a do Processo não mudam.

7. **Sete decisões são do produto** (§13). As materiais são estas: se a expiração **recusa** ou só
   **adverte** nova convocação (Q-VAL-1, que reabre a `D-005` da `097`); como se fixa o termo inicial
   (Q-VAL-2); e o que fazer com "prorrogável por igual período" sem número de vezes (Q-VAL-4).

---

## 2. Diagnóstico da implementação atual

### 2.1 O que existe

| Peça | Onde | O que faz | Marca |
|---|---|---|---|
| Seção textual "Prazo de validade" | `editais/domain/secoes.py:119` (054), `:157` (069), `:311` | Texto livre, sem redação padrão (`:36-43`, FR-983 da `054`). Vazia, não sai no PDF | [V] |
| A mesma seção na importação | `editais/importacao/recursos/esquema.json:316-330`; `importacao/traducao.py:723-742` | Chave `prazo-de-validade` com texto de 1 a 60 000 caracteres | [V] |
| A mesma seção no reaproveitamento | `editais/domain/reaproveitamento.py:409-450` | Copia o texto palavra por palavra para o Edital novo | [V] |
| A mesma seção no assistente | `duvidas/domain/fontes.py:169-193` | Manda a seção inteira ao modelo na pergunta livre. Nenhuma das 12 perguntas fixas trata dela (`duvidas/domain/catalogo.py:42-66`) | [V] |
| Advertência no encerramento do Processo | `interface/templates/interface/processo_confirmar.html:29` (130, UX-277) | Diz que o GPS **não sabe** se ainda haverá convocação | [V] |
| "Prorrogação" do período de **inscrições** | `publicacoes/application/selectors.py:525-561` | Compara o `endAt` do Evento de inscrição entre a versão original e a vigente. Serve ao relatório e ao Kit. **Outro conceito**: é Retificação do Cronograma | [V] |
| `validade_dias` | `treinamento/catalogo.py:53-55` | Validade do estado inicial de um cenário de treinamento. **Outro conceito** | [V] |

### 2.2 O que não existe

| Peça ausente | Evidência | Marca |
|---|---|---|
| Campo, coluna ou chave de snapshot de validade | `processos/models.py:35-118` (`Edital`); `shared/canonical.py` até o degrau 28 (`SCHEMA_VERSION = 28`) | [V] |
| Ato de "resultado final" ou de "homologação do resultado" | `divulgacao/models.py:28-32` (só PRELIMINAR e DEFINITIVA); `specs/017-…/spec.md:121-129` | [V] |
| Evento de Cronograma tipado como resultado final | `editais/models/cronograma.py:26` (`type` livre); `specs/148-…/spec.md:490-496` recusa tipar | [V] |
| Guarda de estado do **Edital** antes de convocar | `ensure_edital_accepts_changes` só é chamada em `publicacoes/application/retificacoes.py:87` | [V] |
| Qualquer limite final de tempo para convocar, acrescentar ou registrar chamada externa | as únicas checagens temporais são o vencimento do convocado, a vigência da autoridade, `fato_no_futuro` (`ocupacao/application/acrescimo_do_perfil.py:311`), `ato_no_futuro` e `ato_antes_da_publicacao` (`convocacao/application/externa.py:37`) | [V] |
| Aviso disparado por tempo | todo aviso nasce de ato (`avisos/application/comando.py:47-63`), e o despacho só envia o que já foi gravado (`despacho.py:4-16`) | [V] |
| Aritmética de meses e anos | não há `relativedelta` nem soma de meses no código. A única regra de calendário é a janela recursal, em dias corridos (`recursos/domain/janela.py`) | [V] |

### 2.3 Por que a lacuna persistiu

[V] A `097` levou a pergunta mais longe. Na `D-005` (`specs/097-…/spec.md:348-361`), o usuário escolheu
**nenhuma** entre quatro formas de prazo final das convocações: Evento do Cronograma, campo do Perfil,
data em cada acréscimo ou nenhuma. Ficou assim: *"o sistema não recusa acréscimo nem convocação por
prazo"*. O próprio registro antecipa esta auditoria: *"a validade dos Editais de bolsista é regra […]
e não data, de modo que escolher agora uma forma de data arriscaria a spec seguinte ter de
desfazê-la"*. [I] A `D-005` decidiu sobre **data**, na falta de regra, e não sobre a **regra** que os
Editais publicam. A pergunta volta aqui (Q-VAL-1), e a decisão anterior não é revogada por esta
auditoria.

[V] Na `130`, "estruturar a validade do certame" foi *"modelo novo, recusado pela revisão"*
(`specs/130-…/spec.md:456`). [I] A recusa foi de escopo, numa spec de advertência, e não uma recusa
de domínio: a mesma revisão lista a estruturação como alternativa (d) da sua `D-1`
(`doc/estudo-pagina-processos-seletivos-2026-11-06-revisao.md:510-517`).

---

## 3. Evidências

### 3.1 Normativas: o acervo de Editais reais

Fonte: os PDFs em `~/Downloads`, extraídos com `pdftotext -layout`. Vinte documentos
pertinentes. Os demais são de outra instituição, de servidores (licença e afastamento) ou prévias do
próprio GPS.

| Família | Editais | Cláusula | Marco inicial | Duração | Prorrogação |
|---|---|---|---|---|---|
| Bolsista UAB/Capes | 140/2025 (14.1), 146/2025 (21.1), 14/2026 (13.1), 89/2026 (14.1), 90/2026 (13.1) | *"Este edital terá validade de 2 (dois) anos, a contar da data de publicação da homologação do resultado final na página do certame, podendo ser prorrogado uma única vez, por igual período, conforme artigo 14 da Portaria Capes nº 309"* | publicação da homologação do resultado final | 2 anos | **uma única vez**, por igual período |
| Bolsista Fapes | 173/2025 (11.1) | *"…validade de 2 (dois) anos, a contar da data de publicação da homologação do resultado final…"* | idem | 2 anos | **não prevista** |
| FIC por sorteio | 158/2024 (6.9), 125/2024, 58/2026, 59/2026, 77/2026, 78/2026 (6.11) | *"A validade deste processo seletivo será de 06 (seis) meses, contado a partir da data de publicação do resultado final, prorrogável por igual período. Caso haja uma nova oferta para este curso dentro desse prazo, os candidatos suplentes poderão ser convocados para compor a nova turma."* | publicação do resultado final | 6 meses | por igual período, **número de vezes não declarado** |
| Técnico subsequente, chamada pública | 69/2026, 76/2026 (7.2) | sem cláusula. *"…respeitando o prazo máximo permitido no calendário acadêmico do campus"* | — | — | — |
| Pós-graduação e aperfeiçoamento | 28/2026, 35/2026, 57/2026 | sem cláusula | — | — | — |
| Integrado e outros | 46/2026, 72/2026, 73/2026 | sem cláusula | — | — | — |

Leituras [V]:

- **"Homologação do resultado final" e "resultado final" são o mesmo evento no Cronograma desses
  Editais.** Os de bolsista publicam a linha *"Resultado Final e homologação do processo seletivo"*
  (140, linha 13; 89, 90 e 14, linha 13; 146, linha 12). Os FIC publicam *"Resultado Final e
  homologação das matrículas"*. Na amostra, a homologação não é um ato separado no tempo.
- **A unidade é sempre mês ou ano, nunca dias.** [E] Pela Lei 9.784/1999, art. 66, § 3º, prazos em
  meses ou anos se contam *de data a data*. Quando o mês do vencimento não tem o dia equivalente, o
  prazo termina no último dia do mês.
- **O FIC acopla a validade a um efeito que o GPS não tem**: o suplente convocado para uma **nova
  oferta**, ou seja, outra turma. É a parte "cara" da P-3
  (`doc/auditoria-de-consolidacao-2026-09-26/anexo-1-fundacao-e-capacidade.md:941-952`).
- **A ausência é a forma mais frequente** (8 de 20). Nesses Editais, a convocação de suplentes é
  limitada por norma externa (o calendário acadêmico), e não por uma validade.

**Limites do acervo.** [V] Todos os Editais são do Cefor/Ifes. [I] Não há na amostra seleção de
professor substituto nem concurso, em que a validade é regra constitucional ([E] CF, art. 37, III:
*"até dois anos, prorrogável uma vez, por igual período"*). As formas "data fixa", "a partir da
publicação do Edital" e "prorrogação por período diferente" **não têm evidência**. O pedido as lista
como hipóteses, e esta auditoria não as generaliza.

### 3.2 De código (síntese; o detalhe está no §2)

- **Convocação e ocupação.** Toda operação da comissão passa por `comando_de_comissao`, que trava o
  Processo e chama `ensure_processo_accepts_changes` (`processos/domain/finalizacao.py:116-119`). É o
  único estado conferido. São elas: titulares (`convocacao/application/fluxo.py:727`), suplente e
  substituição (`:1040`, `convocar.py:41`), acréscimo da `097` (`ocupacao/application/acrescimo.py:180`)
  e da `184` (`acrescimo_do_perfil.py:399`), não preenchida (`destinacao.py:470`), chamada externa
  (`convocacao/application/externa.py:85`), correção (`fluxo.py:1081`) e publicação de convocados
  (`convocacao/application/publicar.py:315`).
- **Encerramento do Edital (113).** Impede encerrar com período aberto, janela recursal, recurso
  pendente ou Retificação homologada (`processos/application/pendencias_do_edital.py:95`, `:122`).
  Depois de encerrado, o Edital só deixa de receber inscrição e Retificação. A spec o diz: *"Nenhum ato
  passa a ser recusado por causa do encerramento"*. O teste
  `backend/tests/integration/convocacao/test_documentos_da_convocacao.py:629` prende isso: Edital
  encerrado continua recebendo documento.
- **Contagem de prazo a partir de ato.** `recursos/domain/janela.py:130-175` (`contar`, `ancora`,
  `janela_da_publicacao`) conta do `publicado_em` do ato, e não da data digitada no Cronograma. A
  contagem exclui o dia do começo, inclui o do vencimento e fecha no último instante do dia na zona
  institucional (`shared/tempo.py`, `America/Sao_Paulo`).
- **Qual versão governa um ato já divulgado.** `declaracao_aplicavel` (`janela.py:85-107`, RC-121,
  decisão do usuário de 28/09): a Retificação que **concede** alcança o ato já divulgado, e a que
  encurta não alcança.

---

## 4. Matriz de funcionalidades

| Capacidade | Estado | Evidência |
|---|---|---|
| Declarar a validade no Edital | **Parcial**: só texto livre | `secoes.py:119` |
| Publicar a declaração no PDF | **Parcial**: sai o texto, se houver | `secoes.py:311` |
| Marco inicial da contagem | **Ausente**; o ato mais próximo é a definitiva por lista | `divulgacao/models.py:48-111` |
| Término efetivo | **Ausente** | — |
| Prorrogação da validade | **Ausente** | — |
| Formalizar e publicar a prorrogação | **Ausente**. O mecanismo de ato publicado existe (`148`, `149`, `185`) | `divulgacao/models.py:267-381` |
| Restringir nova convocação após o término | **Ausente**. Por decisão (`D-005` da `097`), na falta da regra | `specs/097-…/spec.md:348` |
| Permitir continuidade de atos em curso | **Implementado por omissão**: nada é recusado | `test_documentos_da_convocacao.py:629` |
| Alertar a gestão da proximidade | **Ausente**. A infraestrutura de "prazo até" existe no Andamento e no Centro | `interface/andamento.py:1413-1430`; `centro.py:880-916` |
| Comunicar ao candidato | **Parcial**: o texto no PDF | `portal/templates/portal/selecao.html` não mostra seções |
| Reaproveitamento e importação | **Parcial**: o texto viaja | `reaproveitamento.py:409-450`; `esquema.json:325` |
| Auditoria do que acontecer com a validade | **Ausente**, por não haver ato | — |
| Suplente convocado para nova oferta (FIC 6.11) | **Ausente**, e fora do recorte recomendado | P-3 |

---

## 5. Distinções conceituais

| Conceito | No GPS hoje | Regra desta auditoria |
|---|---|---|
| **Vigência normativa** | `VersaoConsolidada.valid_from`; Retificação com `effective_at` (`publicacoes/models_retificacao.py:55`) | Diz **qual regra** de validade vale num instante. Não diz **até quando** o certame produz efeito |
| **Cronograma** | `EventoCronograma`, com o tipo livre | Planeja datas. **Não** é a âncora da validade: a validade conta de um ato, como a janela recursal (`janela.py:12-20`) |
| **Validade** | só texto | Período em que o certame **pode praticar atos novos de provimento**: convocar, chamar suplente, acrescentar vaga |
| **Prorrogação da validade** | — | Ato de execução que exerce autorização já publicada. Não é Retificação |
| **Prorrogação das inscrições** | Retificação do `endAt` do Evento (`selectors.py:547-561`) | Outro conceito, que **é** Retificação, porque muda o Cronograma publicado. O nome igual exige rótulos distintos nas telas e no PDF |
| **Expiração** | — | Condição derivada: agora > término. **Não é ato**, não encerra nada e não muda estado |
| **Encerramento do Edital** | `close_edital` (`processos/application/finalizacao.py:269`) | Ato independente. Pode vir antes da expiração (o Edital encerra e a reserva ainda vale) ou depois |
| **Encerramento do Processo** | corta toda operação | Ato independente. Com a validade estruturada, a advertência da `130` passa a ser **determinável** |
| **Cancelamento** | `cancel_edital` | Ato independente, com fundamento próprio. A validade não se aplica ao Edital cancelado |

[R] **Linguagem ubíqua** (Princípio I): "Validade do processo seletivo" no título e "validade" no
corpo. Nunca "vigência do Edital", que já nomeia a versão vigente. A prorrogação das inscrições
continua "prazo de inscrição prorrogado".

---

## 6. Análise de impacto arquitetural

### 6.1 Onde mora a regra

[R] **No Edital, e não no Processo nem no Perfil.**

- O texto diz *"este edital terá validade"* e *"a validade deste processo seletivo"*.
- [V] Editais do mesmo Processo têm cronogramas independentes (Constituição, Restrições).
- O Edital unificado FIC cobre vários cursos com uma cláusula só.
- Nenhum Edital da amostra reparte a validade por Perfil. Um Perfil com validade própria seria
  configuração sem caso, como a `029` recusou para o Requerimento (`processos/models.py:72-73`).

### 6.2 O caminho de um campo normativo novo, já percorrido

[V] A `184` acrescentou `convocationSequence` e tocou exatamente estes pontos: `shared/canonical.py`
(degrau), `publicacoes/domain/elevacao.py` (o acervo se lê `null`), `editais/domain/mutabilidade.py`
(o que é retificável), `editais/application/draft.py`, `editais/domain/validation.py`,
`editais/api/serializers.py`, `interface/forms.py`, a revisão, a Retificação
(`interface/retificacao.py`), `editais/domain/reaproveitamento.py`, `publicacoes/infrastructure/pdf.py`,
`publicacoes/application/publish_edital.py` e `duvidas/domain/cobertura.py`. [I] A regra de validade
segue o mesmo trilho, mais a importação da `183`. Não pede módulo novo.

### 6.3 O ato da validade

[V] O molde mais próximo é `PublicacaoDasInscricoes` (`divulgacao/models.py:267-381`, `148`):

- uma cadeia por Edital;
- o documento mora na própria linha;
- corrigir é suceder, com motivo;
- a autoridade é conferida por `contexto_do_ato` (`publicacoes/application/contexto_do_ato.py:83`).

[V] O `AtoAdministrativo` (`processos/models.py:130-148`), usado no encerramento e no cancelamento, é
fino demais: não tem autoridade signatária, documento nem publicação.

[R] Uma tabela append-only nova, no app em que moram os atos públicos do Edital (`divulgacao`), com
`natureza ∈ {TERMO_INICIAL, PRORROGACAO}`. Ela leva:

- o Edital;
- a versão citada;
- o instante do ato;
- a autoridade;
- o motivo;
- a referência às publicações de origem (só no termo inicial);
- o término resultante, gravado como **fato** daquele ato, que é o que a pessoa viu e assinou;
- a sucessora (para correção).

São o gatilho e o privilégio ausente de sempre. O `M` do `make preparar` sobe para **84**.

### 6.4 O que **não** muda

- `Edital.Status` e `ProcessoSeletivo.Status`. [R] Expirada é condição derivada, e não estado: ela
  não tem transição, só passa o tempo. O Princípio IV pede estado explícito para **ciclo de vida com
  transições**, e a expiração não é uma.
- O Cronograma e a sua tipagem (`148`, `D-002`).
- O agendador. Os avisos continuam nascendo de ato.

---

## 7. Alternativas de modelagem

### 7.1 A declaração (a regra)

| Alternativa | Prós | Contras | Veredito |
|---|---|---|---|
| **A1. Objeto `validity` na raiz do snapshot e coluna JSON no Edital** (como `metodo_de_sorteio_comum`) | Retificável pela gramática que já existe; sai no PDF; viaja na importação e no reaproveitamento; acervo `null` | Degrau novo (29) | **[R] recomendada** |
| A2. Texto estruturado extraído da seção | Nada a migrar | Interpretar prosa é inventar norma (`054`, FR-983) | Recusada |
| A3. Evento de Cronograma "fim da validade" | Reaproveita a agenda | A validade é regra, e não data (`D-005` da `097`); o término depende de um ato futuro | Recusada |
| A4. Campo no Processo | Uma declaração por certame | Contradiz o texto ("este edital") e os cronogramas independentes | Recusada |

[R] Forma do objeto (A1). Só o que a amostra evidencia:

```text
validity: null
  → o Edital não estrutura a validade (todo o acervo; e o Edital que, de fato, não a declara)

validity: {
  "anchor":    "FINAL_RESULT_PUBLICATION",         # único marco evidenciado
  "duration":  {"amount": 2, "unit": "YEARS"},      # YEARS | MONTHS
  "extension": null                                 # sem prorrogação (173)
             | {"times": 1, "duration": "SAME"}     # uma única vez, por igual período (140…)
             | {"times": null, "duration": "SAME"}  # por igual período, vezes não declaradas (FIC) → Q-VAL-4
}
```

- [R] **`null` é silêncio, e não "sem validade".** É a leitura que a janela recursal faz
  (`janela.py:1-6`): ausência não é prazo infinito; é prazo não computável. O sistema não recusa nada
  por validade e não afirma que o certame vale para sempre. A tela diz *"A validade deste Edital não
  está estruturada no GPS; consulte o item Prazo de validade do Edital"*.
- [R] **Sem a opção "Não declarada" separada de `null`.** O que a distinguiria seria advertir a
  Revisão sobre a ausência, e a `D-005` da `097` já recusou essa advertência por ruído (`:360-361`).
  Se o produto quiser a distinção, é Q-VAL-6.
- [R] **"Publicação do resultado final" e "da homologação do resultado final" são o mesmo `anchor`.**
  É o que o Cronograma dos Editais mostra (§3.1). A redação do Edital continua na seção textual, ao
  lado da frase gerada.
- [R] **`UNTIL_DATE`, `EDITAL_PUBLICATION` e prorrogação por período diferente ficam fora**, por falta
  de evidência (Q-VAL-5). O objeto admite acrescentá-los depois sem degrau novo de significado.

### 7.2 A validade efetiva (o término)

[R] **Derivada na leitura, a partir de dois fatos gravados**: o termo inicial e as prorrogações. Nunca
materializada como estado. A função pura recebe a regra citada, o termo inicial e as prorrogações, e
devolve `(início, término, prorrogações usadas, prorrogações restantes)`.

| Situação | Condição derivada | Leitura |
|---|---|---|
| `validity` nula | **não estruturada** | Nada se recusa; a tela remete ao texto |
| Regra, sem termo inicial | **aguardando o termo inicial** | Nada se recusa por validade: o prazo não começou |
| Termo inicial e agora ≤ término | **vigente** | Mostra o término e os dias restantes |
| Agora > término | **expirada** | Q-VAL-1 diz o que se recusa |
| Prorrogação registrada | vigente, até o término novo | Histórico: término original → prorrogado em dd/mm, ato nº |

[R] **Aritmética** ([E] Lei 9.784, art. 66, § 3º):

- **Início**: a data, na zona institucional, do instante fixado pelo termo inicial.
- **Término**: o mesmo dia do mês, N meses ou anos depois. Sem esse dia, o último dia do mês. O
  término fecha ao último instante do dia (`janela.py`, `contar`).
- **Exemplos**:
  - 15/03/2027 + 12 meses → 15/03/2028;
  - 31/08/2026 + 6 meses → 28/02/2027;
  - 29/02/2028 + 1 ano → 28/02/2029.
- **Prorrogação "por igual período"** conta do término anterior, e não do dia do ato de prorrogação:
  15/03/2028 + 12 meses → 15/03/2029.
- **Sem adiamento para dia útil**, pela mesma razão da janela recursal (`janela.py:7-10`): o Edital não
  publica calendário de feriados.
- **Doze meses não são 365 dias.** O teste de 29/02 é obrigatório.

### 7.3 O termo inicial

| Alternativa | Como | Problema |
|---|---|---|
| C1. Derivar da última `PublicacaoResultado` DEFINITIVA do Edital | Automático | Não há "marco final" (`marco_intermediario.py`). A "última" muda com a definitiva de outra lista, com a correção (sucessão) e com o resultado do Perfil que ainda não saiu. Atribuiria ao sistema a escolha de qual publicação é "o resultado final" |
| **C2. Ato "termo inicial da validade", registrado pela presidência com a origem à vista** | O sistema **propõe** a data: a publicação definitiva mais recente de cada Perfil e o instante de cada uma. A pessoa confirma ou escolhe, e o ato grava as publicações citadas | Um gesto a mais. É exatamente o Princípio IV: valor derivado, com resultado e origem visíveis antes do ato |
| C3. Criar o ato "homologação do resultado final" | Ato próprio, que a `017` deixou como possibilidade | Ato novo com efeitos além da validade (recurso, portal, documento), para resolver uma data |
| C4. Ligar a regra a um Evento do Cronograma | `anchorEventId`, como `coincidentCpfRule.evidenceEventId` | Âncora em data planejada, que a janela recursal recusou (`janela.py:17-20`): a publicação atrasada produziria validade começando antes do resultado |

[R] **C2.** Duas consequências:

- **Correção ou republicação do resultado (cenário 22)** não move o termo inicial sozinha. Se a
  presidência entender que move, corrige o termo por sucessão, com motivo. O término muda, e o
  anterior fica legível.
- **Termo inicial depois de uma prorrogação** não se corrige (recusa). A prorrogação já citou o
  término que a pessoa viu.

### 7.4 Escopo do Edital × Perfis em datas diferentes

[I] O Edital com Perfis cujos resultados saíram em dias diferentes tem **um** termo inicial, porque a
cláusula é do Edital. C2 deixa à presidência dizer qual publicação o fixa, e o ato grava a escolha. Se
o produto quiser a validade por Perfil, é outra regra, e nenhum Edital da amostra a publica.

---

## 8. Alternativas para a prorrogação

| Alternativa | Natureza | Avaliação |
|---|---|---|
| **P1. Ato de execução próprio**: natureza PRORROGACAO do ato da validade | Exerce a autorização publicada na regra; não muda a norma | **[R] recomendada** |
| P2. Retificação de `validity/duration` | Muda a regra | Confunde exercer com alterar. A versão consolidada passaria a dizer "4 anos" quando o Edital diz "2, prorrogável". Some a contagem das prorrogações |
| P3. Retificação do texto da seção, sem estrutura | — | Nenhum efeito operacional |
| P4. `AtoAdministrativo` genérico | Registro interno | Não tem autoridade nem documento, e não é público |

[R] **O ato de prorrogação**:

- **Pré-condições** (recusas):
  - regra com `extension` não nula;
  - termo inicial registrado;
  - prorrogações usadas < `times` (`segunda_prorrogacao` no cenário 8);
  - instante do ato ≤ término vigente (cenário 9; Q-VAL-3);
  - Edital não cancelado.
- **O que leva**:
  - autoridade signatária vigente (`contexto_do_ato`);
  - motivo obrigatório;
  - documento PDF/A composto pelo GPS (`178`), com o término anterior e o novo;
  - publicação na lista datada de documentos do Edital no portal (`portal/templates/portal/_documentos_do_edital.html`).
- **Concorrência**: trava o Edital com `select_for_update`, chave de idempotência e unicidade
  `(edital, ordem)` na cadeia. Duas prorrogações simultâneas dão uma gravada e uma `conflito`
  (cenário 21).
- **Retificação da própria regra.** [R] `validity` é retificável enquanto não houver termo inicial.
  Depois dele, vale a regra de `declaracao_aplicavel` (RC-121): a Retificação que **concede** (prazo
  maior, prorrogação que não havia) alcança o certame em curso, e a que encurta ou retira não alcança.
  [Q] É decisão do produto, porque estende ao certame uma regra decidida para o recurso (Q-VAL-7).
- **Edital sem cláusula de prorrogação que precisa prorrogar.** [I] Só por Retificação que acrescente
  `extension`, e depois o ato. [E] A admissibilidade jurídica de criar a autorização depois do
  resultado é duvidosa. O GPS não deve decidir isso, e a Retificação já exige autoridade e motivo.

---

## 9. Proposta de UI/UX

[R] Wireframes de estrutura, e não de pixel. Usam os componentes que existem: cartão de etapa da
composição, a lista "rótulo: valor", o bloco de conferência do ato irreversível (`152`) e a página do
Edital do Centro (`138`).

### 9.1 Composição: na etapa em que estão as seções textuais, ao lado de "Prazo de validade"

Ela vem junto do texto, porque é a mesma matéria. A frase gerada **antecede** o texto de quem redige,
no molde de `FORMA_DE_CONVOCACAO` e `RECURSO_DOS_MARCOS` (`secoes.py:295-305`).

```text
┌ Validade do processo seletivo ─────────────────────────────────────────────┐
│ O Edital declara prazo de validade?                                         │
│  ( ) Não, ou está só no texto  (•) Sim, contado do resultado final          │
│                                                                             │
│  Prazo   [ 2 ] [ anos ▾ ]                                                   │
│  Prorrogação  ( ) não prevista  (•) uma única vez  ( ) vezes não declaradas │
│               por igual período                                             │
│                                                                             │
│  Como sai no Edital                                                         │
│  ▏O processo seletivo tem validade de 2 (dois) anos, contados da           │
│  ▏publicação do resultado final, prorrogável uma única vez por igual        │
│  ▏período.                                                                  │
│                                                                             │
│  Texto complementar (opcional)  [ … conforme art. 14 da Portaria Capes … ] │
└─────────────────────────────────────────────────────────────────────────────┘
```

- **Divulgação progressiva**: com "Não", só o texto livre aparece.
- **A prévia é a frase do PDF**, gerada pela mesma função (a cadeia dados → documento do Princípio
  II).
- **Revisão**: uma linha em "O que este Edital declara". Na Retificação, os campos retificáveis.

### 9.2 Operação: página do Edital (Centro), bloco compacto

```text
Validade do processo seletivo
  Situação     Vigente · faltam 45 dias
  Período      15/03/2027 a 15/03/2028
  Prorrogação  Disponível — uma vez, por igual período       [Registrar prorrogação]
  Origem       Termo inicial registrado em 16/03/2027 · ver ato · histórico
```

- **Estados do bloco**:
  - *não estruturada*: uma linha, que remete ao item do Edital;
  - *aguardando o termo inicial*: com o botão "Registrar termo inicial" depois da primeira definitiva;
  - *vigente*;
  - *expirada*: "Expirou em 15/03/2028. Atos de convocação novos estão impedidos; o que já foi
    convocado segue o prazo de cada chamada" (texto conforme Q-VAL-1).
- **Alerta antecipado.** [R] Sem agendador: a condição é lida na hora. O Centro (`centro.py:880-916`,
  `onde_estamos`) e o Andamento (`andamento.py`, `Celula.ate`) ganham a célula "validade expira em
  dd/mm" quando faltam 60 dias ou menos (limiar: Q-VAL-6). "Minhas atividades" (`160`) não muda: a data
  não ordena a lista (`atividades.py:453-468`).
- **Conferência do termo inicial**: a tabela das definitivas por Perfil, com a data de cada uma; a
  escolha; o término que resulta. É a conferência do Princípio IV.
- **Conferência da prorrogação**: término atual → término novo; quantas restam depois; autoridade;
  motivo; "Este ato é publicado e não se desfaz" (`152`).
- **Lista de Processos**: **nenhuma coluna nova**. Só a faixa de ações ganha "validade expira em dd/mm"
  quando faltam ≤ 60 dias (`129`, sem alargar a tabela).

### 9.3 Portal público

- **Página da seleção** (`portal/templates/portal/selecao.html`): uma linha perto do cronograma.
  - Vigente: *"Validade: até 15/03/2028 (prorrogada em 10/03/2028)"*.
  - Antes do termo: *"2 anos a partir do resultado final"*.
  - Expirada: *"Validade encerrada em 15/03/2028"*.
- **O ato de prorrogação** entra em "Documentos do Edital", com data. **Nada some** depois da
  expiração: os resultados, os atos e o PDF continuam onde estão.
- **Vitrine** (`vitrine.html:71-72`): o agrupamento "Em andamento / Encerradas" **não** passa a
  depender da validade, porque é o estado do Edital. [I] O Edital encerrado com validade vigente
  continua em "Encerradas", e a página dele diz a validade.

### 9.4 Diretrizes

- Nada de cartão novo no Centro: uma seção no bloco que já existe.
- Rótulo: valor na linha.
- Acessibilidade: a situação em texto, e não só em cor; a contagem com `aria-live` desnecessária
  (estática).
- Estilo em arquivo, por causa da CSP (`091`, `092`).
- Vocabulário: "validade", "prorrogação da validade", "termo inicial". [Q] "Termo inicial" pode ser
  jargão. A alternativa é "início da contagem", a validar com a equipe.

---

## 10. Editais legados

| Opção | Efeito | Avaliação |
|---|---|---|
| **L1. Nada muda**: `validity` nula, o bloco remete ao texto | Comportamento de hoje, e honesto | **[R] recomendada como padrão** |
| L2. Retificação que acrescente `validity` a Edital publicado | Ato público, com autoridade, fiel ao texto | [R] permitida pela gramática (`048`, Retificação que acrescenta). Útil para os de bolsista de 2025/2026, ainda em validade. Exige a tela da Retificação para o objeto. Q-VAL-6 |
| L3. Preencher por migração a partir do texto | Interpretaria prosa e criaria norma retroativa | **Recusada** (Princípio II; decisão de 25/09, `doc/decisao-sem-carga-retroativa.md`) |
| L4. Registrar prorrogação em Edital sem regra | Ato sem autorização estruturada para conferir | Recusada: passa por L2 primeiro |

---

## 11. Riscos e casos de borda

| ID | Risco | Tratamento proposto |
|---|---|---|
| VAL-01 | 31/01 + 1 mês; 29/02 + 1 ano | Regra de data a data, com teste |
| VAL-02 | O dia do término muda pelo fuso do servidor | Data civil na zona institucional, e não `timedelta` sobre instante |
| VAL-03 | Convocação emitida às 23h59 do término e gravada às 00h00 | O instante do **ato** (`command_context`) decide, na mesma transação, com o Edital travado |
| VAL-04 | Prorrogação e convocação concorrentes no último dia | Ambas travam o Edital, e a ordem é serial. A convocação lê o término depois do lock |
| VAL-05 | O termo inicial corrigido depois de convocações | O término novo não invalida convocação já feita. A recusa vale só para ato novo |
| VAL-06 | A chamada externa (`184`) registrada depois da expiração, com data do ato anterior | Confere a **data do ato externo** contra o término, e não o instante do registro: é história |
| VAL-07 | A frase "prorrogado" confunde com a prorrogação das inscrições (Kit, relatório) | Rótulos distintos; o Kit (`kit_textos.py:63`) continua só com as inscrições |
| VAL-08 | O FIC "por igual período" sem número de vezes | Q-VAL-4 |
| VAL-09 | O encerramento do Processo com validade vigente | A advertência da `130` passa a dizer a data. Impedir continua decisão em aberto da revisão de 06/11 |
| VAL-10 | O Edital cancelado com validade vigente | O cancelamento prevalece; o bloco some da operação e o portal mostra o cancelamento |
| VAL-11 | O assistente responde sobre validade pelo texto, e não pela regra | `duvidas/domain/cobertura.py`: a regra entra como fonte da seção. Sem pergunta fixa nova |
| VAL-12 | O reaproveitamento copia a regra de um Edital de 2 anos para um FIC | É conteúdo normativo da origem, como a sequência da `184`. A Revisão mostra a regra |

---

## 12. Matriz de cenários

A coluna "esperado" é proposta [R], salvo onde marca [Q]. Os cenários são hipóteses até a spec.

| # | Cenário | Hoje [V] | Esperado |
|---|---|---|---|
| 1 | Sem declaração | Nada | `null`; nada se recusa; a tela remete ao texto |
| 2 | Data fixa | Nada | Fora do recorte, sem evidência [Q-VAL-5] |
| 3 | Evento inicial não ocorrido | Nada | "Aguardando termo inicial"; nada se recusa por validade |
| 4 | Ocorre o evento | Nada | Proposta de termo inicial com as definitivas; ato da presidência; término calculado |
| 5 | Vigente, sem prorrogação (173) | Nada | Bloco sem o botão; "não prevista" |
| 6 | Vigente, uma prorrogação | Nada | Botão "Registrar prorrogação"; "resta 1" |
| 7 | Prorrogação publicada | Nada | Ato PDF/A; término novo; portal lista o ato; trilha |
| 8 | Segunda prorrogação, só uma permitida | Nada | Recusa `prorrogacao_esgotada` |
| 9 | Prorrogação após expirar | Nada | Recusa `validade_expirada` [Q-VAL-3] |
| 10 | Nova convocação na validade | Aceita | Aceita |
| 11 | Nova convocação após expirar | **Aceita** | Recusa ou advertência [Q-VAL-1] |
| 12 | Convocada na validade; prazo de documentos depois | Aceita | Aceita: apresentar, conferir, desfechar, recorrer e formalizar seguem |
| 13 | Vaga acrescida na validade (`097`, `184`) | Aceita | Aceita |
| 14 | Vaga acrescida após expirar | **Aceita** | Como o 11 [Q-VAL-1] |
| 15 | Expirada com atividade pendente | Nada | Pendências seguem; o Centro mostra "expirada" e as providências |
| 16 | Encerramento do Edital antes de expirar | Permitido | Permitido, e o bloco segue na página do Edital encerrado. A recusa da convocação, se houver, só depois do término |
| 17 | Consulta histórica antes e depois da prorrogação | Nada | O bloco e o portal mostram o término original, o ato e o término novo; o ato anterior fica legível |
| 18 | Reaproveitamento com regra | Copia o texto | Copia o texto e `validity`. O ato da validade não viaja |
| 19 | Importação estruturada | Só o texto | Objeto `validade` opcional no esquema da `183` |
| 20 | Legado sem estrutura | Nada | L1; L2 se o produto quiser |
| 21 | Prorrogações concorrentes | — | Uma grava; a outra recebe `conflito` (409); idempotência pela chave |
| 22 | Correção do resultado que fundou o termo | — | O termo não se move sozinho. A presidência corrige por sucessão, com motivo; recusado se já houver prorrogação |

**Quais atos a expiração alcança** [R], se Q-VAL-1 for recusa:

| Alcançado (ato novo de provimento) | Não alcançado (continuidade ou correção de ato regular) |
|---|---|
| Convocar titulares (`fluxo.py:727`) | Apresentar e conferir documento (`documentos.py:619`, `:790`) |
| Chamar suplente / substituir (`fluxo.py:1040`, sem `correcao`) | Desfechar convocação (`desfechar.py:45`) |
| Acrescentar vaga (`acrescimo.py:180`; `acrescimo_do_perfil.py:399`) | Corrigir convocação (`120`), mantendo o vencimento |
| Registrar chamada externa **com data do ato** depois do término | Publicar convocados de chamada feita na validade (`149`) |
| | Formalização, requerimento, recurso, exportação |
| | Declarar vaga não preenchida (`155`). [I] É destinação, e não provimento. [Q] Confirmar |

---

## 13. Decisões do responsável pelo produto

| ID | Pergunta | Opções | Recomendação |
|---|---|---|---|
| **Q-VAL-1** | A expiração **recusa** ato novo de provimento, ou só **adverte**? Isso reabre a `D-005` da `097` | (a) recusa, na lista do §12; (b) advertência com confirmação; (c) nada | **(a)**. A `D-005` recusou a **data** porque a regra não existia; com a regra publicada, convocar depois dela é agir contra o Edital |
| **Q-VAL-2** | Como se fixa o termo inicial? | C1 derivado; **C2 ato com proposta**; C3 ato de homologação; C4 Evento | **C2** (§7.3) |
| **Q-VAL-3** | A prorrogação depois da expiração é admissível? | recusar; aceitar com motivo | **Recusar**, a confirmar com a área jurídica [E] |
| **Q-VAL-4** | O FIC "prorrogável por igual período", sem número de vezes: quantas? | 1; ilimitadas; declarar `null` e exigir que a comissão diga no ato | **Gravar `times: null`** e tratar como **uma** até decisão institucional. A pergunta vai ao Cefor com a P-3 |
| **Q-VAL-5** | Formas sem evidência (data fixa, a partir da publicação do Edital, período diferente) | implementar já; deixar fora | **Fora**, até um Edital real as trazer |
| **Q-VAL-6** | Detalhes de produto | limiar do alerta (60 dias?); L2 para os de bolsista em curso; "Não declara" distinto de `null`; "termo inicial" × "início da contagem" | 60 dias; L2 sim; sem distinção; validar o termo com a equipe |
| **Q-VAL-7** | A Retificação da regra depois do termo inicial alcança o certame em curso? | regra RC-121 (concede alcança, encurta não); sempre alcança; nunca | **RC-121** |

**Fora do recorte, como decisão e não como esquecimento**: o suplente convocado para **nova oferta**
(FIC 6.11). É a outra metade da P-3, a "cara". Depende de ligar a classificação de um Edital a uma
oferta que ainda não existia.

---

## 14. Recomendação

[R] **Construir, numa spec própria e enxuta, a regra, o ato e a condição derivada.**

- A recomendação **não** inclui ampliar máquina de estados, agendador, campo no Processo, tipagem do
  Cronograma, nem reuso da classificação em outra oferta.
- **Por que agora.** A família de bolsista (140, 89, 90, 146, 14) foi a razão da `184`, e a validade de
  2 anos é a terceira peça que a `097` disse faltar a ela (`specs/097-…/spec.md:380-385`). Hoje a
  validade só se cumpre mantendo o Processo ativo, e encerrá-lo corta a cauda
  (`doc/reavaliacao-pos-consolidacao-2026-09-27/anexo-C-completude.md:98-103`).
- **Por que spec própria, e não absorção.** Não há spec em andamento que cubra a matéria: a `184` e a
  `185` estão mergeadas, e não havia PR aberto em 15/12. A validade cruza composição, publicação,
  ocupação, convocação, encerramento, portal e assistente. Enxertá-la numa spec de convocação repetiria
  o padrão que a adiou cinco vezes.

---

## 15. Escopo proposto para o SDD

**Número.** [V] O próximo livre é **187**. As specs vão até `186-autenticacao-ldap-institucional`,
nenhuma worktree local tem `specs/187-*`, e nenhuma branch remota usa 187. A numeração vem de
`--number 187`, e não da pasta.

**Título sugerido.** `187-validade-do-processo-seletivo`.

**Incrementos** (cada um demonstrável, Princípio VI):

- **A — A regra publicada.**
  - Objeto `validity` no degrau 29, com a elevação do acervo para `null`.
  - Composição com divulgação progressiva e prévia.
  - Frase gerada no PDF, antes do texto da seção.
  - Revisão; mutabilidade e Retificação do objeto; reaproveitamento; importação (`183`); cobertura do
    assistente.
  - O bloco "Validade" no Centro e a linha no portal, nos estados *não estruturada* e *aguardando o
    termo inicial*.
  - *Demonstração*: compor um Edital de bolsista, publicar e ver a regra no PDF, no Centro e no portal.
- **B — O ato e o efeito.**
  - O ato da validade (termo inicial e prorrogação), append-only, com PDF/A e publicação.
  - A condição derivada; a recusa ou advertência nos atos do §12 (conforme Q-VAL-1).
  - O alerta no Centro e no Andamento; a advertência da `130` com a data.
  - *Demonstração*: registrar o termo, prorrogar, ver a convocação recusada depois do término e o
    documento continuando a ser recebido.

**Gates antes de `/speckit-plan`.** As respostas a Q-VAL-1, Q-VAL-2 e Q-VAL-4. As demais podem ir ao
`/speckit-clarify` com a recomendação como padrão.

**Testes de regra crítica** (Princípio V):

- aritmética de data a data, com 29/02 e fim de mês;
- fuso;
- recusa no limite (23h59 e 00h00);
- concorrência de duas prorrogações e de prorrogação × convocação;
- idempotência;
- append-only (gatilho e privilégio; o `M` vai a 84);
- elevação do acervo para `null`;
- a Retificação que concede e a que encurta (Q-VAL-7);
- a continuidade da entrega documental depois da expiração;
- a varredura de vocabulário nos templates novos.

**O que continua com a equipe**: os prazos do calendário acadêmico do 69 e do 76, que não são
validade; e a convocação para nova oferta (P-3, segunda metade).
