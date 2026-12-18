# Data model: Minhas atividades de todas as responsabilidades

**Nenhuma tabela, nenhuma migration, nenhum campo persistido.** O `M` do `provisionar` não muda. Tudo
abaixo é estrutura em memória, montada a cada requisição a partir do que já está gravado (D-002). Os
caminhos são relativos a `backend/processo_seletivo/`.

## O que muda em estruturas que existem

### `Celula` e `Providencia` (`interface/andamento.py`, `interface/providencias.py`)

| Campo | Novo? | O que é |
|---|---|---|
| `origem` | novo | De onde vem `ate`: `FIM_DAS_INSCRICOES`, `PERIODO_DA_ETAPA`, `PUBLICACAO_PROPRIA`, `EXTRACAO`, `PRAZO_RECURSAL`, `PRAZO_DO_CANDIDATO`, `VALIDADE` ou vazio. Toda emissão com `ate` diz a sua (R-008). |
| `pode` | novo, só em `Providencia` | A pessoa pode praticar o ato agora (o domínio aceitaria). Decide o `url`. Difere de `sua` só para o Gestor num Processo com presidência ativa (R-002). |
| `sua` | muda o cálculo | É da pessoa: passa a ler `Alcance.responde_pela_conducao` para `CONDUZ`. |
| `condicional` | existe | Lido agora para pôr a linha em "Se for preciso". |
| `quem_resolve`, `pode_resolver`, `url_da_saida` | existem | Lidos para a linha de saída do Elaborador (R-012) e para "Impedidas". |

**Regra de validação** (teste unitário da derivação): `ate` não vazio implica `origem` não vazia.

### `Alcance` (`interface/andamento.py`)

| Campo | Novo? | O que é |
|---|---|---|
| `conduz` | existe | `pode_gerir_comissao(...) is not None` — o domínio aceita. Decide o link. |
| `responde_pela_conducao` | novo | Preside o Processo; ou tem `comissao:gerir` e o Processo não tem presidência ativa (Q-MA-1). Decide a marca SUA de `CONDUZ`. |
| `acessos`, `setor` | novos | Designa para a formalização; tem designação vigente que alcança o Perfil. `pratica` passa a cobri-los. |

### `ObjetoDeTrabalho` (`interface/trabalho.py`)

| Campo | Novo? | O que é |
|---|---|---|
| `iniciado_por` | novo | Quem criou o rascunho ou a Retificação, lido de `participantes_em_lote` (Q-MA-3, FR-9822). Vazio quando não há registro. |

## As estruturas da página (`interface/atividades.py`)

### `Base`

Uma das onze origens de responsabilidade (FR-9800).

| Campo | O que é |
|---|---|
| `chave` | `presidencia`, `gestao`, `alocacao_etapa`, `alocacao_conferencia`, `designacao`, `elaborador`, `homologador`, `publicador`, `julgador`, `acessos`, `comunicado` |
| `atribuida` | `True` para vínculo nominal (presidência, alocações, designação); `False` para papel da unidade e para o Gestor (D-006) |
| `rotulo` | o texto da pílula: "Presidência", "Alocada à Etapa", "Designada", "Publicadora"… — o nome do papel como a tela de acessos o escreve (UX-1501) |
| `no_titulo` | a frase do título quando ela é a única base ("pela presidência", "como Publicadora") |

### `Linha`

Um ato sobre um objeto, para a pessoa. Estende a `Linha` da `160`.

| Campo | O que é |
|---|---|
| `providencia` | a `Providencia` (da derivação, da `104` ou de Processo) |
| `edital` | o Edital, ou `None` para a providência de Processo (constituir a comissão, encerrar o Processo) |
| `processo` | o Processo |
| `bases` | tupla de `Base`, atribuídas antes das disponíveis (R-007) |
| `fase` | o nome da fase do Centro |
| `indice` | a posição de emissão |
| `vencida` | derivado: `origem` estrutural, data passada, situação a praticar (FR-9849) |
| `prazo` | derivado: a data quando a `origem` é estrutural, senão `None` |

**Chave de fusão**: `(edital.id ou processo.id, providencia.chave)`.

### `Grupo`

O mesmo ato entre Editais (a decisão 006 da `160`). Chave: `(situação, natureza, ato, conjunto de
bases, lista_vazia)`, e o ato sem número. Ganha `bases_por_edital`, para a lista aberta dizer a base de
cada Edital quando elas diferem (FR-9834).

### `Atividades`

| Campo | O que é |
|---|---|
| `requerem` | grupos *Pendente* e *Obsoleto* não condicionais, na ordem da FR-9833 |
| `se_preciso` | grupos condicionais (FR-9825) |
| `impedidas` | grupos *Impedido* (FR-9830) |
| `aguardando_prazo` | grupos *Aguarda* dos Editais conduzidos e as atividades da pessoa com data futura (FR-9832) |
| `outros_responsaveis` | vazio nesta spec; reservado à MA-2 |
| `nao_lidos` | Editais cuja derivação falhou (FR-9839) |
| `bases` | o conjunto de bases que a pessoa tem na página (decide o filtro de papel, FR-9851) |
| `resumo` | `Resumo` |

### `Resumo`

| Campo | O que é |
|---|---|
| `requerem` | linhas em `requerem` (não conta `se_preciso`) |
| `vencidas` | quantas delas são vencidas |
| `impedidas`, `aguardando_prazo` | linhas em cada grupo |
| `outros_responsaveis` | zero nesta spec |
| `mostra` | falso quando tudo cabe sem resumo nem filtros (FR-9850; o limiar fica numa constante) |

### `Filtro`

Lido de `request.GET`; nada é guardado (R-010).

| Parâmetro | Valores | Inválido |
|---|---|---|
| `edital` | id de um Edital da página | mostra tudo |
| `papel` | `chave` de uma `Base` da página | mostra tudo |
| `situacao` | `requerem`, `impedidas`, `aguardando` | mostra tudo |
| `mostrar` | nome do grupo aberto além de `LINHAS_POR_GRUPO` | ignora |
| `agrupar` | `edital` | o padrão (o ato entre Editais) |

## O registro de cobertura (`interface/cobertura.py`)

| Campo | O que é |
|---|---|
| `natureza` | a constante da derivação, ou a natureza da `104` / de Processo |
| `linhas` | as linhas da matriz que ela cobre (`"61"`, `"67a"`) |
| `decisao` | o grupo em que entra, por base, ou `fora` com o motivo |

Guardião: R-013, SC-3610.

## Estados e transições

Nenhum estado novo. Uma linha existe enquanto o estado gravado a produz, e some na leitura seguinte
ao ato (D-002). A única "transição" visível é de grupo, pela data: uma atividade da própria pessoa em
"Aguardando prazo" passa a "Requerem sua ação" quando a data chega, porque a derivação muda a situação
de *Aguarda* para *Pendente*; e uma linha com prazo estrutural passa a vencida quando a data passa.
