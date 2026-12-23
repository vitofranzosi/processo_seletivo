# Data Model: Envio dos eventos de conversão ao ifes-ads

**Feature**: [spec.md](spec.md) | **Decisões**: [research.md](research.md)

## Princípios

- **Seis tabelas, todas append-only.** Ficam em `seguranca/papeis.py::TABELAS_APPEND_ONLY` (a role de runtime
  sem `UPDATE` e `DELETE`), têm gatilho `BEFORE UPDATE OR DELETE` instalado pela migration 0001 da app e
  herdam de `_AppendOnly` no ORM. São três camadas, como nos avisos da `066`.
- **O estado não é coluna** (D-001). Pendente, entregue, em falha e liberado são derivados das tentativas, dos
  resultados e das liberações, com a mesma regra de `avisos/domain/estado.py`.
- **Nenhuma tabela guarda o conteúdo enviado nem dado pessoal** (FR-11413, FR-11419, FR-11420). O que liga o
  evento ao ato é o UUID do ato de origem, que não é dado pessoal por si.
- **Nenhuma FK para as tabelas de origem.** A origem é dita por `tipo_origem` + `origem_id`. Uma FK com
  `PROTECT` daria às tabelas desta feature voz sobre as tabelas dos atos, e a leitura cruzada já é feita pelo
  UUID.

## `integracao_ifes_ads_eventodeconversao` — `EventoDeConversao`

Um fato do GPS que deve chegar ao ifes-ads, registrado pelo despacho na **descoberta** (D-002).

| Campo | Tipo | Regra |
|---|---|---|
| `id_evento` | UUID, pk | `uuid5(NAMESPACE_CONVERSOES, f"{tipo}:{identidade}")` (D-005) |
| `tipo` | texto | `edital_atualizado`, `inscricao_enviada`, `inscricao_cancelada`, `convocada`, `desfecho_da_convocacao` |
| `tipo_origem` | texto | `versao_consolidada`, `ato_administrativo`, `inscricao`, `cancelamento`, `convocacao`, `desfecho` |
| `origem_id` | UUID | o id do ato de origem (D-003) |
| `edital_id` | UUID | para o comando de situação e para o filtro de liberação; não é dado pessoal |
| `ocorrido_em` | datetime | o instante do ato (D-003) |
| `descoberto_em` | datetime | quando o despacho o registrou |

Restrições:
- `uq_evento_de_conversao_origem`: única em (`tipo`, `tipo_origem`, `origem_id`). É a última porta contra o
  evento duplicado na descoberta concorrente, junto com a chave primária determinística.
- `ck_evento_de_conversao_tipo` e `ck_evento_de_conversao_origem`: listas fechadas.
- Índice em (`ocorrido_em`) para a ordem de envio (FR-11418).

## `integracao_ifes_ads_tentativadeentrega` — `TentativaDeEntrega`

O início de uma tentativa, gravado e confirmado **antes** da chamada HTTP.

| Campo | Tipo | Regra |
|---|---|---|
| `id` | bigint, pk | |
| `evento` | FK `EventoDeConversao`, `PROTECT` | |
| `numero` | smallint | 1, 2, 3… por evento |
| `iniciada_em` | datetime | |

Restrição `uq_tentativa_de_entrega`: única em (`evento`, `numero`). Duas execuções que escapassem da trava
colidiriam aqui.

## `integracao_ifes_ads_resultadodaentrega` — `ResultadoDaEntrega`

O que a tentativa produziu. No máximo um por tentativa.

| Campo | Tipo | Regra |
|---|---|---|
| `tentativa` | OneToOne `TentativaDeEntrega`, `PROTECT` | |
| `resultado` | texto | `aceito`, `ja_recebido`, `fora_da_janela`, `indisponivel`, `interrompida`, `recusado`, `nao_montado`, `expirado` (D-007) |
| `codigo_http` | smallint, nulo | |
| `codigo_erro` | texto curto | o `erro` do contrato ou a classe da exceção local; **nunca** mensagem, corpo nem URL com credencial |
| `proxima_em` | datetime, nulo | só nas temporárias: o instante mínimo da próxima tentativa (D-006) |
| `registrado_em` | datetime | |

Restrições:
- `ck_resultado_da_entrega`: lista fechada.
- `ck_resultado_da_entrega_proxima`: `proxima_em` preenchido **se e somente se** `resultado` ∈ {`fora_da_janela`,
  `indisponivel`, `interrompida`}.
- Índice em (`registrado_em`) para o retorno do destino e a sonda (D-014), que perguntam a cada minuto o que
  foi registrado depois de um instante.

## `integracao_ifes_ads_liberacaodeeventos` — `LiberacaoDeEventos`

O ato da operação que devolve eventos em falha definitiva à fila (FR-11425).

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID, pk | |
| `motivo` | texto | não vazio (`ck_liberacao_com_motivo`) |
| `liberado_por` | texto | quem operou (argumento obrigatório do comando) |
| `liberado_em` | datetime | |
| `criterio` | texto | o filtro usado, por extenso, para o comando de situação ("tipo=inscricao_enviada", "3 eventos") |

## `integracao_ifes_ads_eventoliberado` — `EventoLiberado`

| Campo | Tipo | Regra |
|---|---|---|
| `liberacao` | FK `LiberacaoDeEventos`, `PROTECT` | |
| `evento` | FK `EventoDeConversao`, `PROTECT` | |

Restrição `uq_evento_liberado`: única em (`liberacao`, `evento`).

## `integracao_ifes_ads_sinaldealerta` — `SinalDeAlerta`

| Campo | Tipo | Regra |
|---|---|---|
| `id` | bigint, pk | |
| `motivo` | texto | `pendencia_antiga` (D-010); lista fechada, que pode crescer |
| `emitido_em` | datetime | |

## Estado derivado de um evento

Sejam *T* a última tentativa do evento, *R* o resultado dela e *L* a última liberação que o inclui.

| Estado | Condição |
|---|---|
| **novo** | nenhuma tentativa |
| **entregue** | *R* ∈ {`aceito`, `ja_recebido`}. É final: nenhuma liberação o reabre |
| **em tentativa** | *T* sem *R*. Com a trava global, só existe durante a execução que a criou; fora dela, é órfã (vira `interrompida`) |
| **aguardando nova tentativa** | *R* temporária, com `proxima_em` > agora |
| **elegível** | **novo**, ou *R* temporária com `proxima_em` ≤ agora, ou *R* temporária registrada sem entrega nos 15 minutos antes dela e com alguma entrega depois (D-014), ou *R* definitiva com *L* posterior a *R* |
| **em falha definitiva** | *R* definitiva e nenhuma *L* posterior |

O prazo de D-006 conta da primeira tentativa, ou de *L* quando existe. Ao gravar uma temporária, se o próximo
intervalo da escada passar do prazo, o despacho grava `expirado` no lugar dela.

## A execução, passo a passo

1. **Chave e configuração** (FR-11421, FR-11422).
   - Desligada: termina com código 0 e "integração desligada".
   - Item faltando: `CommandError`, nomeando o item.
2. **Trava global** com `pg_try_advisory_lock(TRAVA_DO_ENVIO)` (FR-11402). Não obtida: termina com
   código 0.
3. **Órfãs**: grava `interrompida` com `proxima_em = agora` para cada tentativa sem resultado (FR-11417).
4. **Descoberta**: para cada linha da tabela de D-003 com instante ≥ marco e sem `EventoDeConversao`,
   `bulk_create(ignore_conflicts=True)`.
   - É uma antijunção por (`tipo_origem`, `origem_id`), só com `SELECT` simples nas origens (FR-11401).
5. **Seleção**: os elegíveis, por `ocorrido_em` e pela ordem dos tipos, até o teto (D-009). Sem nenhum
   elegível e sem resultado registrado nos últimos 15 minutos, a sonda: o evento à espera mais antigo (D-014).
6. **Para cada evento**, enquanto estiver dentro do teto de tempo:
   1. grava a tentativa e confirma;
   2. monta o conteúdo lendo as origens, sem guardá-lo (FR-11413);
   3. assina e envia;
   4. grava o resultado e confirma.
7. **Alertas**: termina com `CommandError` se a execução gravou `recusado`, `nao_montado`, `expirado` ou
   `fora_da_janela`, ou se há pendência com mais de 24 h sem `SinalDeAlerta` no dia (FR-11423). A mensagem
   traz quantidades e tipos, nunca dados.

## Leitura das origens para montar o conteúdo

| Campo do contrato | De onde vem |
|---|---|
| `edital.numero`, `ano`, `titulo` | `content` da versão consolidada vigente no instante do ato (D-004) |
| `edital.unidade` | `Publicacao.unidade_nome` da `source_publication` dessa versão |
| `edital.situacao` | `PUBLICADO` (versão) ou `ENCERRADO`/`CANCELADO` (ato administrativo) |
| `inscricao.perfil.nome` | `content["profiles"]` da versão vigente em `submitted_at`, pelo `profile_id` |
| `candidato.cpf` | `Inscricao.cpf_normalizado` |
| `candidato.emails` | o principal da identidade primeiro (`CandidateEmail.principal`, com `CandidateIdentity.subject = Inscricao.identity_subject`), depois `Inscricao.email` e os demais `email_canonico` confirmados; minúsculas, sem repetição, até 10. Sem credencial, só `Inscricao.email`, se houver |
| `convocacao.id` | `Convocacao.id` |
| `desfecho.*` | `DesfechoDaConvocacao`: `id`, `convocacao_id`, `desfecho_anterior_id`, e a tabela de resultado e motivo do contrato por `especie` |

Nenhum desses valores é gravado em tabela desta feature nem escrito em log.
