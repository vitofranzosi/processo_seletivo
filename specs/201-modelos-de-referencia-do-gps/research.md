# Research: Modelos de referência do GPS

*21/12/2026. As decisões de produto estão na spec (D-001 a D-009) e na clarificação (Q-MR-1 a
Q-MR-4). Aqui ficam as questões técnicas, numeradas `T-NNN`, cada uma com a decisão, a razão e o que
foi descartado. As referências de código são da `main` em `2ba04624`.*

## T-001 — Onde o catálogo mora, e em que forma

**Decisão.** Um pacote de dados dentro do app `editais`:

```text
backend/processo_seletivo/editais/referencia/
├── __init__.py
├── catalogo.py          # os modelos, a versão atual de cada um e o registro de resumos
└── modelos/
    └── <chave>/
        ├── v1.json      # a versão 1, imutável depois de lançada
        └── v2.json      # (quando houver)
```

`catalogo.py` é Python, como o catálogo dos modelos de etapa da `199`
(`editais/domain/modelos_de_etapa.py`): uma tupla de entradas, cada uma com chave, nome, finalidade,
categoria, edital de referência, limitações, a versão atual e, por versão, o resumo do conteúdo, o
resumo do arquivo, a data de lançamento, a conferência das limitações e o registro da revisão de
domínio. Os arquivos `vN.json` são dados, lidos com `importlib.resources`, como a semente das
Unidades lê `unidades/unidades.json`.

**Razão.** O registro de resumos precisa estar onde a revisão do PR o vê junto do arquivo que ele
prende. Python dá ao registro a mesma revisão de código que tem o catálogo da `199`; JSON dá ao
conteúdo a forma em que ele é aplicado (T-003).

**Descartado.** Uma tabela semeada por comando (D-001 da spec). Um TOML único com tudo: o conteúdo
canônico tem dezenas de kilobytes por versão e não se lê como configuração.

## T-002 — O arquivo de uma versão

**Decisão.** Cada `vN.json` tem cinco membros:

| Membro | O que é | Entra no resumo do conteúdo? |
|---|---|---|
| `conteudo` | o conteúdo canônico, com `schemaVersion`, na forma de `edital_snapshot` | **sim** — é o que se aplica |
| `origem_das_secoes` | por chave de seção, de que edital e item foi adaptada (FR-10449) | não |
| `trechos` | cada trecho próprio do Cefor: o elemento onde está (caminho no conteúdo), o texto, a espécie — `instituicao` ou `substituir` — e o motivo (FR-10450) | não |
| `anexos_esperados` | rótulo, o que precisa conter e por que não vem (FR-10456) | não |
| `verificacao` | os impedimentos esperados da submissão e, por Perfil, o efeito esperado da Classificação, com o item do edital que o sustenta (FR-10459) | não |

Dois resumos, cada um com uma função:

- **resumo do conteúdo** — `canonical_sha256(conteudo)` (`shared/canonical.py:228`). É o que o
  evento de aplicação grava (FR-10424) e o que a tela não mostra (UX-2100). Identifica o que foi
  aplicado.
- **resumo do arquivo** — SHA-256 dos bytes do `vN.json`. É o que o guardião confere (FR-10403):
  prende também a origem, os trechos e a verificação, para que nenhum deles mude em silêncio numa
  versão já lançada.

**Razão.** O pedido fala em resumo "do conteúdo aplicado", e o conteúdo aplicado é só o
`conteudo`. Mas a imutabilidade tem de valer para o arquivo inteiro, ou os trechos de uma versão
lançada poderiam ser corrigidos sem versão nova. Um resumo para cada pergunta.

**Descartado.** Um resumo só, do arquivo inteiro, no evento: ele mudaria quando só a verificação
muda, e o evento afirmaria uma diferença de conteúdo que não existe.

## T-003 — Formato: conteúdo canônico (D-002 da spec)

**Decisão.** O `conteudo` é o que `edital_snapshot` produz (`publicacoes/application/publish_edital.py:183`),
na `SCHEMA_VERSION` vigente quando a versão é gerada (hoje 29, `shared/canonical.py:208`). Lido,
passa por `elevar` (`publicacoes/domain/elevacao.py`), como a versão publicada.

**Razão.** O comparativo está na spec (D-002). O que o código acrescenta: os leitores da `188` —
`caracteristicas`, `resumo_do_conteudo`, `itens_a_revisar`, `sintese_das_etapas`, `declara_sorteio`
(`editais/domain/modelos.py`) — já leem esta forma, e servem sem mudança.

**Consequência a vigiar.** A `SCHEMA_VERSION` mudou 12 vezes desde 01/11. Cada degrau novo precisa
elevar o conteúdo antigo; o guardião de elevação que já existe cobre a forma, e o teste de cada
modelo (T-009) cobre a regra. Um arquivo **não** se reescreve no esquema novo: reescrever é lançar
versão nova, revista.

## T-004 — O núcleo da cópia, com outra fonte (D-003 da spec)

**Decisão.** Partir `copiar_versao` (`editais/application/reaproveitamento.py:282`) em dois, sem
mudar o comportamento:

- `copiar_conteudo(*, actor, edital, conteudo, expected_revision, correlation_id, area, now)`: tudo
  o que hoje vem depois de `elevar(versao.content)` — teto, Requerimento, validade, mapa de
  identidades, anexos, remapeamento e `replace_draft`;
- `copiar_versao(...)`: `elevar(versao.content)` e a chamada a `copiar_conteudo`. O
  reaproveitamento e o modelo da instituição continuam chamando esta.

O modelo de referência chama `copiar_conteudo` com o conteúdo já elevado **e deslocado** (T-006).

**Razão.** A âncora precisa agir entre a elevação e a cópia: o deslocamento lê o Cronograma na forma
vigente. Passar um objeto com `.content` falso a `copiar_versao` funcionaria, mas esconderia a
segunda fonte atrás de um disfarce de `VersaoConsolidada`.

**Descartado.** Deslocar as datas depois do `replace_draft`, nas tabelas: seria uma segunda gravação
e um segundo salto de revisão (FR-10417, FR-10418).

## T-005 — As dependências em volta do núcleo

| Dependência | Onde está | Como se resolve |
|---|---|---|
| Anexos por `artifactId` | `_copiar_anexos`, `reaproveitamento.py:238` | O conteúdo de referência tem `attachments: []`; o laço não roda. O guardião recusa versão com anexo ou com `documentRequirements[].attachmentId` (FR-10406, D-004 da spec). Os formulários que o edital de referência anexava viram `anexos_esperados`, e o guardião confere que todo rótulo de anexo citado no texto é esperado (FR-10457), pela mesma leitura que a advertência `attachment_cited_without_label` da composição já faz |
| Identificação da versão no evento | `modelos.py:536-560` grava `reason=versao.pk` | Operação própria (T-007); `reason` é o resumo do conteúdo, que identifica a versão como o `pk` identifica a versão publicada |
| Origem no banner | `views.py:5880-5990`, `_origem_por_modelo` | Um terceiro ramo, `_origem_por_modelo_de_referencia`, lido só do `detalhe` do evento |
| Rótulo da trilha | `_motivo_legivel`, `views.py` | Um ramo para a operação nova: "a partir do modelo do GPS «nome», versão N" |
| Aplicações por modelo | `aplicacoes_do_modelo`, `modelos.py:200` | Função irmã que filtra a operação nova por `detalhe__chave` e, opcionalmente, `detalhe__versao_do_modelo` (FR-10427) |
| Elegibilidade | `oferecido`, `modelos.py:83` | Estar no catálogo, com o arquivo íntegro (T-010) |

## T-006 — O deslocamento pela data-âncora (D-007 da spec)

**Decisão.** Uma função pura em `editais/domain/referencia.py`:
`deslocar(conteudo, *, ancora_id, data) -> conteudo`.

1. Lê o Evento `ancora_id` em `schedule.events`; a data local dele (fuso `America/Sao_Paulo`) é a
   data nominal da âncora.
2. `dias = data - data_nominal`.
3. Para cada Evento, `startAt` e `endAt` são convertidos à hora local, somados de `dias` dias como
   **hora de parede** (data + `timedelta(days=dias)`, mesma hora e minuto) e reconvertidos com o
   fuso. Preserva a hora local mesmo se um dia voltar a haver horário de verão.
4. Nada mais muda: `normativeRule.effectiveFrom` fica (FR-10445); `validity` é duração; a extração
   do sorteio é descartada pelo núcleo.

**Razão.** Uma função pura se testa sem banco, com os casos que importam: âncora no meio do
cronograma, Evento sem término, virada de ano, data no passado.

**A conferência antes de aplicar (FR-10454) é a mesma função.** O detalhe com `ancora=` chama
`deslocar` sobre o conteúdo elevado e mostra `schedule.events` deslocados — nome, início, término,
dia da semana e as marcas "antes de hoje" e "sábado"/"domingo" —, sem transação. A aplicação chama a
mesma função com a mesma data, e por isso aplica exatamente o que foi mostrado. Nada guarda as datas
entre os dois pedidos: a data viaja no formulário.

**Achado a registrar, não a resolver.** As datas citadas **no texto** das seções ("as inscrições vão
de 10 a 20 de março") não se deslocam. Elas entram na lista de trechos próprios da seção
(FR-10450), com o motivo "data do edital de referência".

## T-007 — O evento de trilha

**Decisão.** Operação própria, `APLICAR_MODELO_DE_REFERENCIA`, com:

```text
reason  = <resumo do conteúdo>
detalhe = {
  "versao": 1,                       # do formato do detalhe
  "origem": "referencia",
  "chave": "...", "nome": "...", "versao_do_modelo": N, "lancada_em": "AAAA-MM-DD",
  "resumo": "<sha256 do conteúdo do arquivo>",
  "esquema": 29,                     # SCHEMA_VERSION no instante
  "resumo_aplicado": "<sha256 do conteúdo elevado e deslocado, antes das identidades novas>",
  "edital_de_referencia": "Edital 58/2026 do Cefor/Ifes",
  "ancora": {"evento": "<nome>", "data": "AAAA-MM-DD"},
  "revisar": [... itens, inclusive os trechos ...]
}
```

**Razão.** Uma operação nova deixa intocados os leitores da `188`, que leem campos que esta origem
não tem (`edital_base`, `versao_base_desde`): o comportamento observável dela não muda (FR-10437). A
busca da origem mais recente passa de duas a três operações (`views.py`, `operation__in`), e o mais
recente continua descrevendo o rascunho de agora, como a `188` já decidiu.

**Descartado.** A mesma `APLICAR_MODELO_DE_EDITAL` com `detalhe.origem`: obrigaria cada leitor da
`188` a ramificar, e `aplicacoes_do_modelo` a excluir a outra origem.

## T-008 — Itens a revisar e a categoria nova

**Decisão.** `itens_a_revisar(conteudo)` continua como está. Para a referência, uma função irmã
acrescenta a categoria `trechos` ("Trechos do edital de referência") a partir de `trechos` do
arquivo, e põe os `anexos_esperados` na categoria `anexos`. `CATEGORIAS_A_REVISAR` ganha a sétima
entrada, que nunca aparece num modelo da instituição.

**A etapa do trecho é a do elemento, e não a da categoria.** As outras categorias se corrigem numa
etapa só; o trecho, onde ele estiver: `sections` na Conteúdo, `profiles` (nome, Modalidade, Regra
Normativa) na Perfis, `schedule` na Cronograma, `stages` na Etapas, `documentRequirements` na
Inscrição. Cada item de trecho leva a sua etapa, derivada do primeiro segmento do `elemento`, e o
banner agrupa os trechos por etapa dentro da categoria.

**Razão.** O banner já agrupa por categoria e leva à etapa (`itens_por_categoria`); uma categoria a
mais entra no mesmo molde (UX-2106).

## T-009 — A verificação na suíte (FR-10430 a FR-10433)

**Decisão.** Um módulo de teste parametrizado por modelo do catálogo, em
`tests/integration/editais/test_modelos_de_referencia.py`, que, para cada modelo:

1. **Integridade**: o resumo do arquivo bate com o registro; o resumo do conteúdo também; toda
   versão do registro tem arquivo; nenhuma chave se repete; nenhum anexo; toda seção tem origem e
   lista de trechos; toda versão tem o registro da revisão de domínio (FR-10432).
2. **Aplicação**: banco com as Unidades e **nenhum** Edital publicado (a fixture `autouse` registra
   só o Cefor); Gestor cria Processo e Edital; aplica-se o modelo com uma data-âncora futura; a
   aplicação não é recusada.
3. **Regras vigentes**: os achados da submissão, pela mesma conferência que `submit_edital` faz
   (`publish_edital.py:607`, que chama `validate_for_publication` com o ato de publicação e as
   situações conferidas); os impedimentos devem ser exatamente os declarados em `verificacao` (a
   extração do sorteio, nos modelos de sorteio). Advertência não reprova. Depois de declarada uma
   extração fictícia, `submit_edital` precisa aceitar.
4. **Estrutura**: contagens das coleções e as ligações Etapa → Evento, marco → Etapa, corte → Etapa
   governada, documento → Perfil, quadro → Modalidade, entre o conteúdo e o derivado; nenhuma
   identidade do conteúdo no derivado.
5. **Comportamento**: para cada marco, a simulação com dados fictícios —
   `sorteios.application.simulacao.simular_sorteio` nos de sorteio, com um material fixo;
   `classificacao.application.previa.simular` nos de pontuação, com notas dadas — e a conferência
   do efeito declarado em `verificacao`. **O efeito se escreve a partir da cláusula, com o item, antes
   de a simulação rodar** (FR-10459): copiar o que a simulação devolve faria o teste confirmar a si
   mesmo. O que cada modelo da primeira leva verifica:

   | Modelo | Comportamentos verificados | Cláusula |
   |---|---|---|
   | 1 | ordem pelo sorteio por curso; corte = vagas + 30 de excedente; a análise documental alcança só quem está no corte; o indeferido sai e o próximo entra; cadastro sem limite | itens 6.3, 6.7, 6.10, 6.11 |
   | 2 | ordem pelo sorteio; alvo = vagas, sem excedente; nenhuma Etapa; cadastro sem limite | itens 4.1, 7.1 a 7.3 |
   | 3 | sorteio em cada lista de cada polo; a verificação da autodeclaração alcança só a lista PPI e a PcD só a lista PcD; o não elegível PcD segue na ampla; a vaga reservada sem candidato tem o destino que a Regra Normativa declara | itens 4.3.1, 6, 7.2, 7.3, 8.3 e a Resolução citada no fundamento |
   | 5 | média com pesos iguais; corte para a Entrevista = vagas + 9; o 11º não entra no cadastro; desempate pelos dois critérios declarados | itens 5.1, 9.1, 9.3 |
   | 8 | ordem pela Entrevista; desempate 1º experiência no projeto, 2º na área, 3º o mais idoso; continuação admitida | itens 4.1, 4.2, 7.4 |

   Se a revisão de domínio mudar uma resposta (por exemplo, M8-3 em
   [revisao-de-dominio.md](revisao-de-dominio.md)), o efeito esperado muda junto, antes do lançamento.
6. **Deslocamento**: a âncora cai na data dada, e as distâncias entre Eventos são as do arquivo.

7. **Fora do documento** (FR-10458): a prévia do documento do derivado não contém a origem das
   seções, as limitações nem os motivos dos trechos; e cada trecho declarado está no elemento que
   diz (FR-10452).
8. **Reconstrução** (FR-10426, T-014): a partir do evento gravado, o conteúdo reconstruído tem o
   resumo aplicado.

A mensagem de falha nomeia chave, versão e a recusa ou a divergência (FR-10431). O docstring do
módulo diz, com estas palavras, que **o teste prova compatibilidade e não adequação** (FR-10433).

**Custo.** Cinco modelos × uma aplicação transacional e as simulações. A aplicação custou de 70 ms a
~2 s na `183` e na prova da `188`; o módulo deve caber em poucos segundos por modelo. Os casos que
precisam de gatilho ou de `select_for_update` são transacionais; os de integridade e de
deslocamento são puros.

**O teste do critério central (SC-4200)** é outro, de interface: `tests/interface/test_modelos_de_referencia.py`
dirige pelo cliente de teste a biblioteca, o detalhe, a aplicação com a âncora, as telas da
composição que o derivado pede (a extração do sorteio na Classificação, nos de sorteio) e a
submissão, e confere que o Edital foi submetido e que o banco não tem Edital publicado nem
`VersaoConsolidada`. **Sem jornada no navegador**: ela acrescentaria um pulado a toda configuração
sem o grupo `navegador`, e o que ela provaria a mais — o clique — o cliente de teste já cobre para
estas telas, que não têm script.

## T-010 — O catálogo em execução

**Decisão.** O catálogo é carregado uma vez por processo (`functools.cache`). Na carga, cada versão
atual é conferida contra o resumo do arquivo; a que não confere **não é oferecida**, e o motivo vai
para o log de erro. Em produção isso não deveria acontecer — o guardião da suíte barra antes —, mas
um arquivo corrompido no deploy não pode virar aplicação de conteúdo que ninguém revisou.

**Descartado.** Conferir a cada requisição: a carga é imutável dentro do processo.

## T-011 — Rotas e telas

**Decisão.** As rotas da `188` ganham irmãs com a chave textual, sem colidir com o `<uuid:modelo_id>`:

| Rota | Nome | O quê |
|---|---|---|
| `modelos-de-edital` | `modelos-de-edital` | a biblioteca, agora com as duas seções |
| `modelos-de-edital/gps/<slug:chave>` | `modelo-de-referencia` | o detalhe |
| `modelos-de-edital/gps/<slug:chave>/aplicar` | `modelo-de-referencia-aplicar` | a aplicação, com a âncora |

Contrato em [contracts/telas.md](contracts/telas.md). Três armadilhas do repositório que tocam aqui,
cada uma com tarefa: o `raise Http404` de view nova reprova o `test-pg` até ter linha no inventário
de negativas da `033`; a varredura de vocabulário tem lista literal de telas, e template novo escapa
dela em silêncio; toda classe citada no template precisa de regra na folha.

## T-012 — Como os oito modelos de 16/12 viram conteúdo canônico

**Decisão.** Um roteiro de desenvolvimento, `backend/scripts/gerar_modelo_de_referencia.py`, que
recusa produção e exige `REFERENCIA_BANCO` igual ao banco conectado, como os roteiros de 16/12:

1. num banco descartável, cria Processo e Edital da Unidade de teste;
2. importa o arquivo-modelo pela importação oficial, com as respostas do catálogo de 16/12, e
   completa a Classificação pelo `replace_draft` — os passos 2 e 3 de
   `doc/biblioteca-de-modelos-2026-12-16/scripts/construir_biblioteca.py`, **sem** submeter nem
   publicar;
3. para a revisão do texto, a pessoa edita as seções **pela tela Conteúdo** desse rascunho — o
   editor que já existe —, e o roteiro, chamado de novo com `--exportar`, grava `vN.json` com
   `edital_snapshot(rascunho)`, os esqueletos de `origem_das_secoes`, `trechos`, `anexos_esperados` e
   `verificacao` a preencher, e imprime
   os dois resumos para o registro.

**Razão.** Nenhum Edital é publicado em ambiente nenhum (FR-10439), e o texto se revisa no editor
que o GPS já tem, e não em JSON.

**O que não é automático.** A reescrita do texto, a lista de trechos e o efeito esperado da
simulação são trabalho de leitura, conferido pela revisão de domínio (FR-10401, FR-10433).

## T-013 — A conferência das limitações (FR-10440, FR-10441)

**Decisão.** Para cada um dos cinco modelos, uma tabela no próprio catálogo (e reproduzida na nota
de conferência em `doc/`): cada limitação de 16/12 com o estado na versão do GPS da entrega —
*confirmada*, *resolvida* (com a feature que a resolveu) ou *mudou* (com o que mudou). Duas
mudanças desde 16/12 já se sabem e precisam entrar: a `193` retirou o e-mail institucional da regra
de CPF coincidente (a categoria "contatos" não gera item novo), e a `199` acrescentou a advertência
da Etapa classificatória que nenhum marco usa (FR-10148 da `199`), que pode aparecer nos modelos de
pontuação.

**Razão.** A condição de inclusão é do usuário (Q-MR-3); registrá-la junto do modelo é o que a
torna verificável depois.

## T-014 — A reconstrução da aplicação (D-010 da spec)

**Decisão.** `elevar(conteudo, *, ate=SCHEMA_VERSION)` — o limite é novo e o padrão mantém o
comportamento de hoje — e uma função `reconstruir(evento)` em `modelos_de_referencia.py`: lê chave e
versão do `detalhe`, carrega o arquivo, confere o resumo do arquivo, eleva até `esquema`, desloca
pela âncora registrada e devolve o conteúdo com o resumo; quem chama compara com `resumo_aplicado`.

**O guardião que a sustenta.** A reconstrução depende de a elevação só acrescentar chaves. Um teste
parametrizado pelos degraus confere que nenhum degrau reescreve chave existente e que
`elevar(x, ate=N)` seguido de `elevar` dá o mesmo que `elevar(x)`. Se ele já existir em
`tests/unit/publicacoes/`, a tarefa só o aponta; se não, o cria.

**Caso de prova (SC-4210).** Um degrau fictício acrescentado por `monkeypatch` depois da aplicação:
`reconstruir` com `ate=esquema` registrado continua conferindo.

## T-015 — O modelo sintético de teste

**Decisão.** Um modelo de referência sintético, montado pelos helpers de teste (um Perfil com
sorteio, um com pontuação, Cronograma com a âncora, uma seção com um trecho, um anexo esperado),
substitui o catálogo por fixture nos testes do código. O catálogo real pode estar vazio enquanto
nenhum modelo passou pela revisão de domínio.

**Razão.** Sem ele, todo o código esperaria o portão humano do primeiro modelo — que é o que a
primeira versão das tarefas fazia (a aplicação esperava a revisão do primeiro modelo). Com ele, a implementação inteira avança e
se integra com o catálogo vazio, que é um estado legítimo: a seção "Modelos do GPS" diz que não há
modelo nesta versão.
