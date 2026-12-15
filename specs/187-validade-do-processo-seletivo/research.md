# Research — Validade do processo seletivo

As decisões técnicas do plano. Cada uma diz o que foi escolhido, por quê e o que se descartou. Os
caminhos são relativos a `backend/processo_seletivo/`. As decisões de domínio são as da spec
(`D-001` a `D-011`); as daqui são `T-NNN` e não se citam como requisito.

## T-001 — A regra mora numa coluna do Edital e sai na raiz do conteúdo publicado

**Decisão.**

- **Coluna**: `Edital.validade`, JSON anulável. `None` é "não estruturada".
- **Gravação**: um comando próprio, `editais/application/validade.py::atualizar_validade`, com
  `compare_and_swap` e trilha. É o molde do teto de inscrições (`editais/application/teto.py`), que já
  é coluna de raiz gravada fora do `replace_draft`.
- **Conteúdo publicado**: `edital_snapshot` (`publicacoes/application/publish_edital.py:419`) grava
  `"validity"` sempre presente, `null` ou o objeto. É o degrau 29 da raiz
  (`publicacoes/domain/elevacao.py`, `DEGRAUS_DA_RAIZ`), e `SCHEMA_VERSION` sobe para 29.

**Por quê.** A regra é uma para o Edital e não referencia Evento nenhum. A regra de CPF da `182`
precisou de modelo próprio só porque aponta para dois Eventos com `PROTECT`. A chave sempre presente
segue a regra de CPF, e não o `drawMethod` da raiz: com a chave ausente, a Retificação não teria onde
escrever e a elevação não diria nada sobre o acervo.

**Descartado.**

- Modelo próprio OneToOne: uma tabela a mais, sem ganho.
- Chave ausente quando nula: a mesma limitação do `drawMethod` da raiz, que só se retifica quando
  existe.

## T-002 — A forma do objeto

```json
{
  "anchor": "FINAL_RESULT" | "FINAL_RESULT_HOMOLOGATION",
  "duration": {"amount": 2, "unit": "MONTHS" | "YEARS"},
  "extension": "NONE" | "ONCE" | "UNSPECIFIED_TIMES"
}
```

**Validação na composição** (recusa ao gravar) **e na publicação** (impeditivo, para o que chegar por
outro canal):

- os dois marcos admitidos;
- `amount` inteiro, de 1 a 120 se a unidade for `MONTHS`, de 1 a 10 se for `YEARS`;
- as duas unidades;
- as três formas de prorrogação.

O teto de 10 anos não é norma: é guarda contra erro de digitação, e nenhum Edital da amostra passa de
dois anos.

**Por que `extension` é texto, e não objeto.** "Por igual período" é o único período evidenciado
(Q-VAL-5 da auditoria). O objeto admite mais chaves depois, sem degrau novo de significado.

## T-003 — Uma função de redação, três leitores

`publicacoes/infrastructure/pdf.py::clausula_da_validade(regra)` devolve a frase, ou `None`. A mesma
função alimenta:

- **o PDF na apresentação por perguntas**: lugar `VALIDADE` (T-004);
- **o PDF na apresentação plana**: `_norma_da_secao` (`pdf.py:5406`), quando `key == "prazo-de-validade"`;
- **a prévia na composição**: a tela Conteúdo já mostra `norma_acrescentada` (`pdf.py:5425`) ao lado
  da caixa de texto de cada seção (`compor_conteudo.html`, bloco `{% if secao.norma %}`). A prévia sai
  daí, e é por construção a frase do documento (SC-3100).

**Redação.** O número sai em algarismo seguido do extenso, como os Editais do Cefor escrevem (*"2
(dois) anos"*), pela função de extenso que o documento já usa.

| Prorrogação | Frase |
|---|---|
| `NONE` | *"O prazo de validade deste processo seletivo é de 2 (dois) anos, contado a partir da data da publicação da homologação do resultado final."* |
| `ONCE` | … *"…do resultado final, podendo ser prorrogado uma única vez, por igual período."* |
| `UNSPECIFIED_TIMES` | … *"…do resultado final, prorrogável por igual período."* |

`NONE` não escreve "improrrogável". O 173 não o diz, e afirmar a negativa seria norma que o Edital
não publicou.

## T-004 — O lugar no catálogo por perguntas

- **Catálogo**: a constante `VALIDADE` em `editais/domain/secoes.py`, ao lado de `TETO` e
  `FORMA_DE_CONVOCACAO`, e `SecaoApresentada("Prazo de validade", "prazo-de-validade",
  partes=(VALIDADE, "prazo-de-validade"))`.
- **Resolução**: em `publicacoes/infrastructure/apresentacao.py`, `_lugar_presente`,
  `COMPOSICAO_DO_LUGAR` e, sem título de subseção, `_SUBSECAO_DO_LUGAR`.
- **Guardião**: `tests/unit/editais/test_catalogo_apresentado.py` fixa os lugares, e ganha `VALIDADE`.

**Por quê.** É o caminho da forma de convocação, que também antecede o texto de quem redige. Com a
regra, a seção sai mesmo com o texto vazio.

## T-005 — A advertência do complemento é uma busca literal, e não leitura de norma

**Código**: `COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO`, `Severity.WARNING`, só no ato de publicação. É o
molde de `_secao_universal_vazia` (`editais/domain/validation.py:3851`).

**Quando sai**: a regra está estruturada **e** o texto da seção `prazo-de-validade` contém um número,
com ou sem extenso entre parênteses, seguido de `mês`, `meses`, `ano` ou `anos`.

**O que não faz.** Nada é extraído nem comparado. A decisão é humana, e a Revisão põe os dois lado a
lado (FR-8908, D-006).

## T-006 — Dois registros append-only no app `divulgacao`

| Tabela | Linha | Sucessão |
|---|---|---|
| `divulgacao_iniciodavalidade` | uma por registro | a correção aponta a anterior; no máximo uma sucessora |
| `divulgacao_prorrogacaodavalidade` | uma por prorrogação, `numero` 1, 2…, único por Edital | — |

**Proteção.** Ambas têm as três camadas: `save`/`delete` recusados, gatilho e privilégio ausente.
`TABELAS_APPEND_ONLY` vai de 83 a **85**.

**Por que em `divulgacao`.** É onde moram os atos públicos que citam publicações de resultado
(`PublicacaoResultado`, `PublicacaoDasInscricoes`, `PublicacaoDaEtapa`), e o início cita uma delas.

**Por que duas tabelas, e não uma com natureza.**

- O início não tem autoridade nem documento.
- A prorrogação não tem fundamento nem sucessão.

Com uma tabela, metade das colunas seria nula conforme a natureza, e as constraints viveriam em
`CHECK` condicionais.

**O documento da prorrogação mora na linha**, como na `148`: o ato nasce com ele, e não há estado "sem
documento".

## T-007 — O ato externo do início não tem upload

O fundamento externo grava a **identificação do ato** (texto), a **data** e a **referência ao
documento** (texto: número SEI, endereço). É o precedente da chamada externa da `184`
(`convocacao/application/externa.py`), que grava o documento comprobatório como referência textual.

Upload traria armazenamento, tipo, tamanho e LGPD a uma tabela append-only, por um caso que a amostra
não mostra no GPS. **Correção na spec**: a FR-8911 dizia "documento PDF"; passa a "referência ao
documento", e o cenário 4 da História 2 acompanha.

## T-008 — Onde a conferência de provimento entra

**A função.** `divulgacao/application/validade.py::exigir_validade_para_provimento(edital, *, instante,
marco_id=None, lista_id=None, perfil_id=None)` levanta `DomainError` 409 e não faz nada quando não há
regra.

**Onde é chamada.** Em quatro funções, depois da trava do Processo e com o recorte em mãos:

| Ato | Função | Quando |
|---|---|---|
| chamada individual, suplente, substituição e chamada externa | `convocacao/application/convocar.py::convocar` | só quando `verificada.anterior` é `None`. A correção é sucessão e passa |
| titulares | `convocar.py::convocar_em_sequencia` | antes do laço |
| acréscimo da `097` | `ocupacao/application/acrescimo.py::acrescentar_vagas` | depois de ler `marco` e `lista` |
| acréscimo da `184` | `ocupacao/application/acrescimo_do_perfil.py::acrescentar_vagas_no_perfil` | pelo Perfil |

**O instante.** É `ctx.now`, salvo na chamada externa, em que `registrar_chamada_externa` passa a data
do ato externo (`instante_do_provimento`, argumento novo de `convocar`).

**A trava é a do Processo.** `comando_de_comissao` faz `select_for_update` do Processo, e a prorrogação
passa pelo mesmo comando. Por isso convocação e prorrogação do mesmo Edital nunca correm em paralelo.
**Correção na spec**: a FR-8926 dizia "com o Edital travado"; passa a "sob a trava do Processo", que é
a que serializa todos os atos da comissão.

**O recorte com definitiva** (D-004):

- convocação e acréscimo da `097`: existe `PublicacaoResultado` DEFINITIVA para `(edital, marco_id,
  lista_id)`;
- acréscimo da `184`: existe alguma para o Perfil.

Uma consulta indexada por ato. A definitiva não regride a preliminar (`publicabilidade.py:238`), então
"existe definitiva na cadeia" é o mesmo que "a vigente é definitiva".

## T-009 — A Retificação da regra se confere onde a da `185` se confere

**A função.** `_recusar_mudanca_da_validade(edital, base, content)` entra na cadeia de
`_recusar_o_que_o_ato_acrescenta` (`publicacoes/application/retificacoes.py:246`). Ela roda na
elaboração, na edição e, de novo, na publicação, com o Edital travado. A conferência "Ver o que vai
mudar" a antecipa, como faz com a FR-8713 da `185`.

**A regra** (D-009). Ela compara `base.validity` com `content.validity`, olhando os registros:

| Situação | Retificação |
|---|---|
| sem início registrado | aceita |
| validade expirada | recusada: `validade_expirada` |
| com início, mudança que **concede** | aceita |
| com início, qualquer outra mudança | recusada: `validade_ja_iniciada` |
| com prorrogação, `duration` diferente | recusada: `validade_ja_prorrogada` |

"Concede" é mesmo marco, mesma unidade e quantidade maior ou igual, e prorrogação maior ou igual, na
ordem `NONE` < `ONCE` < `UNSPECIFIED_TIMES`.

**A ordem é uma decisão.** `UNSPECIFIED_TIMES` concede mais que `ONCE` porque deixa a segunda
prorrogação à definição institucional, em vez de proibi-la.

**Unidade diferente** (24 meses × 2 anos) é recusada depois do início. A comparação exigiria converter
unidades, e a Retificação que só troca a unidade não tem caso.

## T-010 — A prorrogação é um ato da comissão, assinado pela autoridade

**O caminho.** O comando de comissão, o `contexto_do_ato` (unidade e Autoridade Signatária vigente) e
`render_documento` com `Composicao(metrica=METRICA_DO_EDITAL)`, em PDF/A. É o molde da publicação de
convocados da `149` (`convocacao/application/publicar.py:497`).

**O documento** é curto. Ele traz:

- o cabeçalho da unidade;
- a identificação do Edital;
- o texto do ato: a regra citada, o término anterior, o novo e o fundamento;
- o motivo;
- a autoridade;
- a integridade (hash).

**No portal**, a lista "Documentos do Edital" (`portal/templates/portal/_documentos_do_edital.html`)
ganha os atos de prorrogação, com data e link próprio (`portal:prorrogacao-da-validade`). Eles entram
também na condição que decide se a lista aparece (`portal/views.py:767`).

## T-011 — As telas leem uma função só

`divulgacao/application/validade.py::situacao_da_validade(edital, agora=None)` devolve um objeto
imutável. Ele traz:

- a regra vigente;
- a condição;
- o início e o seu registro;
- o término;
- as prorrogações;
- as restantes: `None` quando indeterminável;
- o limite potencial;
- os dias restantes;
- a frase.

Ela é lida por:

- o bloco do Centro (`interface/centro_do_edital.py`, depois de "Situação administrativa");
- a providência do Andamento (`interface/andamento.py`, uma `Providencia` do Edital, no molde de
  `_providencias_da_formalizacao`);
- a advertência do encerramento do Processo (`interface/encerramento.py::do_processo`);
- o portal (`portal/views.py::selecao` e `_periodo.html`);
- a faixa da lista de Processos (`interface/trabalho.py`), só se couber no orçamento de consultas (T-012).

O custo é de três consultas por Edital: a regra vem do conteúdo vigente, que já é lido; depois, o
início vigente, as prorrogações e a existência de definitiva.

## T-012 — A lista de Processos só ganha o sinal se couber no orçamento

A lista de Processos tem guardião de orçamento de consultas, e uma leitura por Edital o reprovaria. O
sinal "Validade termina em dd/mm" e a pendência do início entram na faixa (`trabalho.py`) **somente**
se forem lidos num lote único para todos os Editais da página: uma consulta para os inícios, outra
para as prorrogações e outra para as definitivas.

Se o lote não couber, a FR-8943 se cumpre no Centro e no Andamento, e a faixa fica registrada como
pendência da spec. É a regra da `129`: a faixa não ganha leitura por Edital.

## T-013 — A aritmética de calendário é nossa

**A função.** `somar_meses(data, meses)` usa `calendar.monthrange` para o último dia do mês. O ano é
12 meses.

**Sem dependência nova.** Não há `dateutil` no projeto, e a regra é uma linha que precisa estar escrita
de qualquer modo, porque o erro de um dia tira a vaga de alguém.

**O término.** `termino(inicio, regra, prorrogacoes) = somar_meses(inicio, meses × (1 + prorrogacoes))`.
O fim é o último instante desse dia na `ZONA` institucional (`shared/tempo.py`), pelo molde de
`recursos/domain/janela.py::contar`.

## T-014 — O reaproveitamento, a importação e o assistente

- **Reaproveitamento** (`editais/application/reaproveitamento.py:364`): a coluna `validade` entra no
  `.update()` das colunas copiadas, como o teto. `rascunho_vazio` a considera. Os registros não viajam
  (FR-8947).
- **Importação** (`editais/importacao/recursos/esquema.json`): a chave `validade` é opcional, com os
  três campos em português, e o tradutor os converte ao objeto da T-002. `NUCLEO.md` a lista. Nunca
  cria registro (FR-8948).
- **Assistente** (`duvidas/domain/cobertura.py`): `"/validity"` e `"/validity/**"` são classificados.
  A cláusula gerada entra no texto da seção "Prazo de validade" que `duvidas/domain/fontes.py` manda ao
  modelo (FR-8949).

## T-015 — Os guardiões que mudam de propósito

| Guardião | Mudança |
|---|---|
| `tests/integration/publicacoes/test_elevacao_de_versao.py` (censo) | `SCHEMA_VERSION` 29; degraus da raiz `(7, 9, 16, 26, 29)` |
| `tests/unit/duvidas/test_cobertura.py` | `VERSAO_DO_ESQUEMA = 29` |
| `tests/interface/test_campos_vem_do_contrato.py` | a contagem dos retificáveis sobe com os quatro campos da regra |
| `tests/migrations/test_migrations.py` | `processos` 5 → 6; `divulgacao` +1 |
| `tests/contract/test_mutabilidade.py` | o Edital máximo declara a regra |
| `CLAUDE.md`/`AGENTS.md` | `M` = 85 |

## T-016 — O nascimento da regra por Retificação (História 6)

**O mecanismo.** `NASCIMENTOS` (`interface/retificacao.py:618`) registra objetos de **coleção**. A raiz
tem `CAMPOS_RAIZ`, sem nascimento: hoje só o `drawMethod` da raiz é "oferecido quando existe".

**Para a História 6**, a raiz passa a ter um nascimento, e só um: a validade.

- Os quatro campos são oferecidos quando `validity` é `null`.
- A alteração gerada é `ADD /validity` com o objeto inteiro.
- `PODE_PASSAR_A_EXISTIR[(RAIZ, "validity")] = (True, …)`.

Com o objeto presente, os quatro campos são alterados um a um e passam pela T-009.

**Prioridade.** É a P3, a última do incremento A. Se o nascimento na raiz exigir reescrever o
mecanismo da coleção, ela vira pendência registrada da spec, e não atalho.

## T-017 — A leitura em lote (FR-8952, FR-8960, D-015)

**Quatro consultas, fixas.** (1) A regra vigente de cada Edital: `VersaoConsolidada` com
`valid_from <= instante`, na ordem de desempate de `versoes_vigentes`, lendo só
`content__validity` — a versão inteira de duzentos Editais seria megabytes por página. (2) Os registros
de início com `registrado_em <= instante`. (3) As prorrogações com `publicado_em <= instante`. (4) Os
Editais com definitiva publicada até o instante. As três últimas só para os Editais com regra; sem
nenhum, a leitura é uma consulta.

**O registro vigente num instante** é o que existia e não tinha sucessora existente naquele instante.
Em lote, decide-se em memória sobre os registros lidos; por Edital, numa consulta com
`exclude(sucessoras__registrado_em__lte=instante)`.

**A regra de desempate mora num lugar só.** A consulta (1) fica em `publicacoes/application/selectors.py`,
ao lado de `versoes_vigentes`, como `validades_vigentes`, para que as duas não divirjam.

## T-018 — O filtro da Lista (FR-8951, D-013)

O recorte ganha `validade`, no endereço como `?validade=`. A view lê os Editais da unidade uma vez
(já lia, para a faixa), lê a validade deles em lote, e reduz a um conjunto de Processos; o conjunto
entra como `id__in` em `listar_processos` e em `contar_por_situacao`, que continuam uma consulta cada.
A paginação e as abas não mudam de forma. O valor desconhecido cai no padrão, como a aba.

## T-019 — O Histórico e os registros posteriores (FR-8953)

`_atos_da_conducao` (`auditoria/selectors.py`) reúne os identificadores dos atos auditados sob o próprio
registro. Entram os de `InicioDaValidade` e `ProrrogacaoDaValidade`. `relatorio_trilha` ganha os
rótulos das três operações.

## T-020 — O relatório do Edital (FR-8954 a FR-8956)

`fatos_do_edital` ganha a `Leitura` da validade no instante de referência, e `montar` a seção. O PDF lê
o mesmo `Relatorio`. Os documentos de prorrogação entram em `_documentos`, com o endereço público da
`187`. O início pendente entra nas pendências do relatório, com a frase do Andamento. O `fatos` que o
consolidado soma passa a trazer a condição.

## T-021 — O consolidado (FR-8958, D-016)

A distribuição soma a condição que `fatos_do_edital` já traz, sobre o universo da `100` (os não
cancelados). Sem consulta nova: o consolidado lê os fatos de cada Edital, e a validade vem neles.

## T-022 — A Agenda (FR-8959, FR-8960, D-017)

`ler` já tem os Editais da Agenda (publicados e encerrados). Lê-se a validade deles em lote, e cada
término determinável vira um `Marco` pontual de espécie nova, `validade`, com o rótulo da natureza e o
endereço da página da validade do Edital. Os filtros por espécie e por Edital valem para ele como para
os demais.

## T-023 — A vitrine (FR-8961, D-018)

A vitrine já lê os Editais da página num número fixo de consultas. A leitura em lote soma até quatro,
e o cartão do Edital encerrado recebe `frase_publica`. Sem filtro.

