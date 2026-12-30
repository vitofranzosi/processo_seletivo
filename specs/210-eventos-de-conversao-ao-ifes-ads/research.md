# Research: Envio dos eventos de conversão ao ifes-ads

**Feature**: [spec.md](spec.md) | **Date**: 2026-12-23

As decisões que a spec já fixou (envio fora do ato, chaves, funil, sem histórico, todos os editais, opção A da
transparência) estão em "Clarifications" e não se repetem aqui. Estas são as decisões de **como**.

---

## D-001 O padrão é o despacho de avisos da `066`, com uma diferença deliberada

**Decision**: copiar a forma do despacho de avisos:
- um comando periódico, e não um worker;
- uma trava global com `pg_try_advisory_lock`;
- a tentativa gravada e **confirmada antes** da chamada, e o resultado depois;
- o estado derivado das tabelas append-only, e não guardado em coluna;
- `OnFailure=ps-alerta@%n.service` no timer.

A diferença está na tentativa sem resultado. **Aqui ela é falha temporária** e o evento volta à fila (FR-11417).

**Rationale**:
- No aviso, a tentativa órfã é indeterminada e nunca se repete, porque a mensagem pode ter saído e repetir
  mandaria um e-mail duplicado ao candidato.
- Aqui, o ifes-ads ignora o `id_evento` repetido (contrato v1). Repetir é seguro, e não repetir perderia o
  evento.
- O resto do padrão já foi provado em produção e tem runbook (§16.4 e §21.4 do guia de implantação).

**Alternatives considered**:
- Celery ou worker: o projeto não tem broker, e um worker seria infraestrutura nova para algumas dezenas de
  milhares de eventos por ano.
- Chamar o ifes-ads depois do commit do ato, num `on_commit`: coloca a rede no caminho da requisição do
  candidato e viola FR-11400.

## D-002 Sem outbox na transação do ato: o despacho descobre os atos e registra o evento

**Decision**: o próprio processo agendado **descobre** os atos elegíveis:
- lendo, sem trava, as tabelas de origem;
- usando como antijunção o registro de eventos desta feature.

Para cada ato novo, ele grava uma linha append-only em `EventoDeConversao`, com o `id_evento` determinístico,
o tipo, a origem e `ocorrido_em`. As tentativas penduram nessa linha.

**Rationale**:
- Escrever o outbox dentro de `enviar_inscricao`, do cancelamento, da convocação e do desfecho tocaria seis
  transações críticas, que FR-11400 proíbe alterar.
- Todas as origens já são append-only ou imutáveis depois do ato, e têm identidade e instante estáveis.
  Descobrir depois é tão confiável quanto escrever junto.
- A leitura não trava nada:
  - nenhum `SELECT ... FOR UPDATE/SHARE`;
  - o guardião de travas da suíte (`tests/guardiao_de_travas.py`) confere isso, porque as origens estão em
    `TABELAS_APPEND_ONLY` e a role de runtime não tem `UPDATE` nelas.

**Alternatives considered**:
- Varredura sem registro, derivando "pendente" só pelas tentativas: cada execução refaria seis antijunções
  completas, e o `id_evento` não teria onde morar antes da primeira tentativa.
- Sinal do Django (`post_save`): roda dentro da transação do ato. É o mesmo problema do outbox, com menos
  visibilidade.

## D-003 As fontes de cada evento, e o instante e a identidade de cada um

| Evento | Origem | `ocorrido_em` | Elegível quando | Identidade do ato |
|---|---|---|---|---|
| `edital_atualizado` (publicação e retificação) | `publicacoes.VersaoConsolidada` | `valid_from` | `valid_from` ≥ marco e ≤ agora | id da versão |
| `edital_atualizado` (encerramento e cancelamento) | `processos.AtoAdministrativo` com `aggregate_type="Edital"` e `operation` ∈ {`ENCERRAR`, `CANCELAR`} | `occurred_at` | `occurred_at` ≥ marco | id do ato |
| `inscricao_enviada` | `inscricoes.Inscricao` com `submitted_at` preenchido | `submitted_at` | `submitted_at` ≥ marco | id da inscrição |
| `inscricao_cancelada` | `inscricoes.CancelamentoDaInscricao` (`190`) | `cancelada_em` | `cancelada_em` ≥ marco | id do ato de cancelamento |
| `convocada` | `convocacao.Convocacao` com `convocacao_anterior` nula e `especie` ∈ {`VAGA_INICIAL`, `SUPLENCIA`} | `criado_em` | `criado_em` ≥ marco | id da convocação |
| `desfecho_da_convocacao` | `convocacao.DesfechoDaConvocacao` (raiz e sucessores) | `registrado_em` | `registrado_em` ≥ marco | id do desfecho |

Observações sobre a leitura:
- O encerramento e o cancelamento do edital mudam `Edital.status`, uma coluna mutável. O fato, porém, fica
  num registro append-only: `_finalize_edital`, em `processos/application/finalizacao.py`, grava um
  `AtoAdministrativo` (tabela `processos_atoadministrativo`, em `TABELAS_APPEND_ONLY`) com `operation` e
  `occurred_at`. Por isso **não é preciso guardar um resumo do retrato** para detectar mudança: toda mudança
  de situação que interessa tem um ato com identidade.
- Uma retificação com vigência futura fica fora até `valid_from` chegar. O retrato vale quando vale, e não
  quando foi assinado.
- **A versão rematerializada não gera evento** (achado da implementação, 23/12/2026). Uma retificação
  publicada refaz as versões de cada vigência futura já marcada (`retificacoes.py`, as `boundaries`): a
  versão nova tem o mesmo `valid_from` da antiga e `materialized_at` maior, e é ela a vigente. Como o
  ifes-ads só aplica o retrato com `ocorrido_em` mais novo, a antiga e a nova empatariam, e a que chegasse
  primeiro venceria. A descoberta ignora a versão que outra do mesmo Edital supera com o mesmo `valid_from`.
  Ela é sempre futura quando é superada (a vigência não é retroativa, `invalid_effective_at`), e por isso
  nunca foi enviada.
- O encerramento ou o cancelamento de um Edital que nunca teve versão publicada não gera evento: não há
  retrato a enviar, e o ifes-ads nunca soube dele.
- **A versão que passaria a valer depois do encerramento ou do cancelamento não gera evento** (revisão do PR
  #709). A retificação com vigência futura continua materializada quando o Edital é encerrado ou cancelado
  antes dela. Enviada, chegaria como `PUBLICADO` com `ocorrido_em` posterior ao `CANCELADO`, e o ifes-ads
  mostraria o Edital reaberto.

**Rationale**: em todos os casos a origem é imutável, e uma mesma linha produz sempre o mesmo evento.

**Alternatives considered**: comparar o `Edital.status` atual com o último retrato enviado. Perde a ordem (um
edital encerrado e depois cancelado entre duas execuções viraria um evento só) e exige guardar o retrato.

## D-004 O retrato do edital sai do conteúdo publicado, e não da coluna mutável

**Decision**: os campos do retrato vêm destas fontes:
- **número, ano e título:** do `content` da versão consolidada vigente no instante do ato (`number`, `year`,
  `title`, gravados por `publish_edital`);
- **unidade:** `unidade_nome` da `Publicacao` de origem dessa versão (`source_publication`), copiado no dia
  do ato (`060`);
- **situação:**
  - nos eventos de versão, `PUBLICADO`;
  - nos de ato administrativo, `ENCERRADO` ou `CANCELADO`, conforme a `operation`.

O nome do Perfil da inscrição vem de `content["profiles"]` da versão vigente em `submitted_at`, que é o mesmo
idioma já usado em `divulgacao/application/etapas.py`.

**Rationale**:
- `Edital.title` pode estar em elaboração numa revisão posterior.
- O que o candidato viu, e o que o ifes-ads deve mostrar ao gestor de campanha, é o texto publicado.
- A unidade publicada não muda se a unidade for renomeada depois.

**Alternatives considered**: ler `Edital.title` e `institution_scope`. O primeiro pode não ser o publicado, e
o segundo é um código de escopo, não o nome da unidade.

## D-005 `id_evento` é UUIDv5 de um namespace fixo da feature

**Decision**:
- Namespace: `NAMESPACE_CONVERSOES = uuid5(NAMESPACE_URL, "https://gps.ifes.edu.br/conversoes/v1")`,
  constante no código e citada no data-model.
- `id_evento = uuid5(NAMESPACE_CONVERSOES, f"{tipo}:{identidade_do_ato}")`, por exemplo:
  - `inscricao_enviada:<inscricao.id>`;
  - `edital_atualizado:versao:<versao.id>`;
  - `edital_atualizado:ato:<ato.id>`.

**Rationale**:
- O contrato pede `id_evento` estável para o mesmo fato (FR-11412).
- O UUIDv5 é determinístico: uma descoberta repetida, ou duas execuções concorrentes, colidem na chave
  primária de `EventoDeConversao` em vez de criar dois eventos.
- O prefixo do tipo impede que a inscrição e o desfecho com o mesmo UUID de origem (impossível, mas barato
  de garantir) gerem o mesmo `id_evento`.

**Alternatives considered**:
- Usar o id do ato direto como `id_evento`: a inscrição gera um evento só hoje, mas o contrato não promete
  que será sempre assim.
- UUIDv4 aleatório gravado na descoberta: funcionaria, mas uma descoberta duplicada geraria dois eventos.

## D-006 O prazo de 7 dias conta da primeira tentativa, e não do ato

**Decision**:
- O prazo de entrega (FR-11416) conta a partir da **primeira tentativa** do evento, ou da última liberação
  (FR-11425).
- O intervalo entre tentativas segue a escada da spec (1, 5, 15, 30, 60, 120 e 360 minutos, e depois a cada
  360) e é configurável.

A spec recebeu uma emenda datada na FR-11416.

**Rationale**: a FR-11421 garante que, com a integração desligada, "nenhum é perdido". Se o prazo contasse do
ato, uma semana de integração desligada expiraria tudo no religamento, contra a FR-11421. Contado da primeira
tentativa, "pendente há mais de 7 dias" passa a significar "7 dias tentando sem conseguir", que é o sinal que a
operação precisa.

**Alternatives considered**: manter o prazo contado do ato e tratar o desligamento como exceção. São duas
regras para o mesmo prazo, e o comando de situação teria de explicar as duas.

## D-007 Classificação da resposta e o que se grava

**Decision**: um único vocabulário de resultado, gravado em `ResultadoDaEntrega.resultado`:

| `resultado` | Quando | Classe |
|---|---|---|
| `aceito` | 202 | entregue |
| `ja_recebido` | 200 | entregue |
| `fora_da_janela` | 401 com `horario_fora_da_janela` | temporária, **com alerta** |
| `indisponivel` | 503, outro 5xx, tempo esgotado, sem conexão, TLS | temporária |
| `interrompida` | tentativa órfã, achada com a trava global | temporária |
| `recusado` | 400, 401 `assinatura_invalida`, 413, ou qualquer resposta fora do contrato | definitiva, com alerta |
| `nao_montado` | o próprio GPS não conseguiu montar o conteúdo (por exemplo, a versão do edital não tem o Perfil), ou uma exceção não prevista ao montar ou enviar, com `codigo_erro` `erro_inesperado:<classe>` (revisão do PR #709) | definitiva, com alerta |
| `expirado` | a próxima tentativa cairia depois do prazo de D-006 | definitiva, com alerta |

O resultado guarda também:
- `codigo_http`, que pode ficar nulo;
- `codigo_erro`, que é o `erro` do contrato ou a classe da exceção local, nunca a mensagem;
- `proxima_em`, preenchido só nas temporárias.

**Rationale**:
- Os códigos do contrato já dizem qual é a classe, e a tabela os segue literalmente.
- O corpo da resposta não é gravado. Para `400`, o contrato só traz nomes de campos, mas mesmo isso pode
  crescer em versões futuras. O código basta para diagnosticar.

**Alternatives considered**: gravar o corpo da resposta para depuração. É o caminho pelo qual um registro
técnico passa a guardar dado de outro sistema.

## D-008 HTTP com `urllib.request`, como os outros dois clientes do projeto

**Decision**: `urllib.request.Request` + `urlopen(timeout=5)`, sem dependência nova. A forma é a de
`sorteios/infrastructure/fontes/loteria_federal.py` e de `duvidas/infrastructure/inferencia`.

Detalhes:
- O corpo é `json.dumps(..., ensure_ascii=False, separators=(",", ":"))` em UTF-8, assinado byte a byte:
  `hex(hmac_sha256(segredo, f"{ts}.".encode() + corpo))`.
- `HTTPError` é lido só pelo código e pelo campo `erro` do JSON; o resto do corpo é ignorado.
- `URLError` e `TimeoutError` dão `indisponivel`.

**Rationale**: dois clientes HTTP já funcionam assim, com testes contra servidor local. O tempo limite curto
garante que 200 tentativas falhas caibam em menos de um minuto, porque a execução para pelo teto de tempo
(D-009).

**Alternatives considered**: `requests` ou `httpx`. Dependência nova para uma chamada POST.

## D-009 Teto por execução: por quantidade e por tempo

**Decision**: cada execução envia no máximo `INTEGRACAO_IFES_ADS_LIMITE_POR_EXECUCAO` eventos (padrão 200).
Ela para de iniciar tentativas quando passa de 45 segundos.

Os elegíveis seguem a ordem de `ocorrido_em` e depois a do tipo (edital, inscrição, cancelamento, convocação,
desfecho), sem bloqueio entre eventos (FR-11418).

**Rationale**:
- Com o ifes-ads fora do ar, cada tentativa pode gastar 5 s. Sem o teto de tempo, uma execução invadiria a
  seguinte. A trava global impediria a sobreposição, mas o atraso cresceria.
- 200 por minuto dá 12 mil por hora, folga ampla para o fim do período de inscrições (SC-5202).

## D-010 O alerta de pendência antiga é registrado, para não alertar a cada minuto

**Decision**: uma tabela append-only pequena, `SinalDeAlerta`, com `motivo` e `emitido_em`.

- A execução que encontra um evento pendente há mais de 24 horas só sinaliza falha se não houver
  `SinalDeAlerta` desse motivo nas últimas 24 horas. Ao sinalizar, grava um.
- Falhas definitivas e `fora_da_janela` sinalizam sempre, na execução em que ocorrem (FR-11423).

**Rationale**:
- O `ps-verificar` alerta a cada 5 minutos de propósito, porque o problema dele é local e urgente.
- Pendência antiga é situação de dias, e um e-mail por minuto ensinaria a ignorar o alerta. O estado de
  "já alertei hoje" precisa morar em algum lugar, e coluna mutável é o que as tabelas desta feature evitam.

**Alternatives considered**: calcular pela idade (alertar quando a idade passa de um múltiplo de 24 h). Uma
execução pulada pela trava perderia o alerta.

## D-011 Configuração: uma chave, um endereço, um arquivo e um marco

**Decision**: em `backend/config/settings/base.py`, entram as variáveis abaixo. `production.py`, **só quando
a chave estiver ligada**, exige URL `https://`, arquivo regular não vazio e marco válido, no mesmo molde de
`_arquivo_ldap`. Desligada, nada é exigido.

| Variável | Padrão | Uso |
|---|---|---|
| `INTEGRACAO_IFES_ADS` | `false` | liga o envio (FR-11421) |
| `INTEGRACAO_IFES_ADS_URL` | vazio | endereço completo do endpoint do contrato |
| `INTEGRACAO_IFES_ADS_SEGREDO_ARQUIVO` | vazio | arquivo com o segredo, fora do repositório (FR-11414) |
| `INTEGRACAO_IFES_ADS_DESDE` | vazio | marco de início, ISO 8601 com fuso (FR-11406) |
| `INTEGRACAO_IFES_ADS_LIMITE_POR_EXECUCAO` | 200 | D-009 |
| `INTEGRACAO_IFES_ADS_TEMPO_LIMITE_SEGUNDOS` | 5 | tempo limite de cada tentativa (FR-11403) |
| `INTEGRACAO_IFES_ADS_INTERVALOS` | `1,5,15,30,60,120,360` | minutos entre tentativas; o último se repete (D-006) |
| `INTEGRACAO_IFES_ADS_PRAZO_HORAS` | 168 | prazo de entrega (D-006) |

- O segredo é lido do arquivo **a cada execução** e nunca guardado em settings. Assim a troca do segredo não
  exige reinício.
- Ligada e com item faltando, o comando recusa nomeando o item (FR-11422). O `ps-alerta` avisa.

**Rationale**: segue o padrão `*_ARQUIVO` do LDAP e a chave liga/desliga dos avisos. Em produção, a
configuração errada aparece no boot, e não na primeira tentativa.

**Nomes** (decisão do usuário, 23/12/2026, antes de qualquer uso): as variáveis nasceram `IFES_ADS_CONVERSOES_*`
e passaram a `INTEGRACAO_IFES_ADS_*`; o arquivo do segredo, de `ifes-ads-conversoes.segredo` a
`integracao-ifes-ads.segredo`. O prefixo é o nome do app (D-013), e "conversão" é vocabulário do ifes-ads, que
no GPS já tem outro sentido. Do outro lado, as variáveis são `INTEGRACAO_PROCESSO_SELETIVO_*`: cada sistema
nomeia a integração pelo outro.

## D-012 O marco de início em produção é anterior à primeira publicação real

> **Emenda de 30/12/2026 (decisão do usuário):** o marco é a **data do dia em que se liga a integração**. Ainda não
> há processo seletivo em produção, e nada fica de fora. O preço é o descrito abaixo: se houver edital publicado antes
> de ligar, ele só chega ao ifes-ads com a primeira retificação ou inscrição posterior. Por isso o guia recomenda ligar
> antes da primeira publicação. O texto abaixo é o da decisão original.

**Decision**: o quickstart orienta configurar `INTEGRACAO_IFES_ADS_DESDE` com um instante **anterior à primeira
publicação de edital em produção**. A integração pode continuar desligada até o encarregado aprovar. Ligada
depois, ela envia desde o marco, porque nada se perde (FR-11421 e D-006).

**Rationale**:
- Se o marco fosse o dia do religamento, os editais publicados antes dele nunca entrariam no cadastro do
  ifes-ads. Pela FR-11406, eles não geram evento.
- A H17 cria o edital a partir do retrato que vai em cada inscrição, mas a campanha precisa do edital antes
  das inscrições.
- Como o GPS ainda não está em produção, o marco certo existe e custa nada: é o dia da implantação.

**Alternatives considered**: enviar os retratos dos editais vigentes no religamento, como exceção ao marco.
Contradiz a FR-11406 e cria uma regra a mais. Fica para uma spec futura, se a integração for desligada por
muito tempo depois da produção.

## D-013 A app `integracao_ifes_ads` e três comandos

**Decision**: app nova `processo_seletivo.integracao_ifes_ads`, no molde de `avisos`: `domain/`,
`application/`, `infrastructure/` e `management/commands/`. **Ponta da leitura**: ela lê `processos`,
`publicacoes`, `inscricoes`, `convocacao` e `identidade`, e nenhum app a importa, como `matriculas`. Um
guardião da suíte prende essa direção. Comandos:

- `enviar_eventos_ao_ifes_ads`: a execução do timer.
- `situacao_dos_eventos_ao_ifes_ads`: FR-11424. Imprime totais por tipo e por classe, o pendente mais antigo
  e as últimas falhas definitivas, com `id_evento`, tipo e código. Nenhum dado pessoal.
- `liberar_eventos_ao_ifes_ads --motivo "…" (--tipo T | --evento UUID …) --por "<quem>"`: FR-11425. Grava
  a liberação e os eventos liberados.

Os modelos guardam o termo do contrato (`EventoDeConversao`), porque ali "evento de conversão" é o nome do
que se envia.

**Rationale** (decisão do usuário, 23/12/2026):
- **App própria, e não módulo de outra.** Nenhuma app existente a hospeda sem mudar de sentido: `avisos` é a
  mensagem ao candidato decidida por uma pessoa, e `divulgacao` já é o resultado, a validade e o kit. Os
  clientes HTTP que já existem moram no domínio a que servem (a loteria em `sorteios`, a inferência em
  `duvidas`); este não serve a domínio nenhum do GPS, só ao sistema de destino. Com seis tabelas, gatilho e
  migration próprios, ela sai inteira se a integração acabar.
- **O nome diz o que ela é.** "Conversão" é vocabulário do ifes-ads, e no GPS já aparece em outro sentido
  (fuso, tipo, valores do reaproveitamento). O prefixo `integracao_` impede que o app seja lido como parte
  do próprio ifes-ads.

**Alternatives considered**:
- `conversoes`: o nome do plano original, ambíguo no GPS.
- `ifes_ads`: lido como o outro sistema, que tem repositório próprio.
- `integra_ifes_ads`: abreviação, e "integra" sem acento se lê "íntegra", termo de publicação neste domínio.
- `integracoes`: genérico, e convida a virar depósito.

## D-014 A volta do ifes-ads acaba com a espera, e uma sonda a percebe

Achado na implementação, em 23/12/2026: a escada da FR-11416 sozinha não cumpre o SC-5202. Depois de 3 dias
fora do ar, cada evento já tentado está no degrau de 6 horas, e o acúmulo levaria até 6 horas para escoar, e
não 1.

**Decision**: duas regras derivadas, sem coluna nova, em `application/consultas.py`.

- **O retorno abre a fila.** Um evento cuja última resposta foi temporária fica elegível, antes do degrau,
  quando ela foi registrada **com o destino fora** (nenhuma entrega de nenhum evento nos 15 minutos antes
  dela) e há alguma entrega (`aceito` ou `ja_recebido`) registrada depois dela. O destino respondeu; esperar
  o degrau não protege mais nada.
- **A falha só deste evento segue a escada** (revisão do PR #709). Um corpo que o ifes-ads recusa sempre com
  5xx falha entre entregas dos outros, e sem a condição "com o destino fora" voltaria a cada minuto por 7
  dias. Com ela, ele ganha no máximo uma tentativa extra depois de um período sem entregas.
- **A sonda percebe o retorno.** Se a execução não tem nenhum elegível e nenhum resultado foi registrado nos
  últimos `SONDA_DO_RETORNO_MINUTOS` (15), o evento à espera mais antigo é tentado. Com o destino fora, é
  uma requisição a cada 15 minutos. Na primeira entrega, a regra anterior libera os outros na execução
  seguinte, a 200 por minuto (D-009).

Com as duas, o retorno é percebido em até 15 minutos mesmo sem ato novo, e 3 dias de acúmulo escoam dentro
da hora do SC-5202. O prazo de 7 dias (D-006) e a expiração não mudam: a tentativa da sonda conta como as
outras.

**Rationale**:
- A escada existe para não martelar um destino fora do ar. Ela continua valendo enquanto ele está fora; o que
  muda é que a volta dele, provada por uma entrega, encerra a espera.
- Um índice em `registrado_em` mantém as duas perguntas baratas com a tabela crescendo.

**Alternatives considered**:
- Encurtar a escada (último degrau de 30 minutos): contraria a FR-11416 e martela o destino por 7 dias.
- Uma marca "destino voltou" gravada: estado em coluna, que as tabelas append-only desta feature evitam.
- Só a regra do retorno, sem sonda: depende de ato novo. Fora do período de inscrições, ou de madrugada, o
  acúmulo esperaria o degrau de 6 horas.
