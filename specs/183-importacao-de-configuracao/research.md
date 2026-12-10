# Research — 183 Importação da configuração do Edital por arquivo

Decisões técnicas do planejamento, no formato T-NNN. As de produto estão na spec (`D-001` a
`D-012`). As evidências medidas vêm da [prova de conceito](../../doc/poc-importacao-estruturada-2026-12-10.md);
as de código, da `main` em `7dafe92f`, que não andou até o início desta feature.

## T-001 — Horas ausentes: o que a hora faz hoje no GPS

**Investigação** (encaminhamento de 10/12, §8).

| Pergunta | Resposta, com a referência |
|---|---|
| Como o Evento guarda o tempo? | Instante com fuso, obrigatório no início e opcional no término. Sem fuso, `validate_event` recusa (`editais/domain/cronograma.py:21-41`) |
| Data normativa e instante operacional são coisas distintas? | Não no modelo: há um instante só, que serve às duas |
| Onde a hora decide direito? | No período de inscrições, que abre e fecha pelo instante (`inscricoes/domain/periodo.py`, `periodo_de_inscricoes`). Também na janela da mesa de avaliação (`avaliacoes/application/mesa.py:248`), na agenda da Etapa (`agendamento/application/leitura.py:103-106`), na convocação (`convocacao/application/fluxo.py:191`) e na evidência de CPF coincidente (`coincidencias/application/participacao.py:65`) |
| Onde só informa? | Publicações e resultados: o PDF (`publicacoes/infrastructure/pdf.py:4385`, `_periodo_do_evento`), a página pública (`portal/leitura.py`) e a fase do Evento (`editais/domain/fase_do_evento.py`) |
| O PDF esconde a meia-noite? | Não, por decisão: `humano.instante` escreve "às 00h" (`publicacoes/infrastructure/humano.py:67-70`) |
| Validações | Evento no passado e ano divergente são Avisos; período encerrado é Impede (`editais/domain/validation.py`, §2 da auditoria) |
| Retificação | Altera o instante do Evento como qualquer campo (`interface/retificacao.py`, `CAMPOS_EVENTO`) |
| Acervo | Todo Edital publicado tem instantes completos; uma mudança de forma pediria degrau novo em `elevar` |

**Medição** (prova). 92 de 98 instantes não têm hora no edital, contando os seis arquivos extraídos
com o 73/2026. Nos cinco materializados, 68 instantes precisaram de hora, e sem hora 56 dos 59
Eventos ficariam de fora.

**Conciliação das contagens da prova.** O "92 de 98" conta os seis arquivos extraídos, incluindo o
digitalizado 73/2026, que tem 24 instantes, todos sem hora. O "68 completados" e o "3 de 59" contam
só os cinco materializados, porque o 73 foi recusado pelo barema. 98 − 24 = 74 instantes nos cinco,
dos quais 68 sem hora e 6 com hora. As duas contagens estão corretas, cada uma no seu universo.

**Alternativas avaliadas.**

1. **Reaproveitar mecanismo existente.** Não há: o domínio não tem Evento sem hora.
2. **Convenção explícita** (00h00/23h59). Publicaria como norma uma hora que ninguém afirmou. Para
   o período de inscrições, mudaria quando o direito de se inscrever começa. Recusada pelo
   encaminhamento (§8: *"não publicar como informação normativa um horário que foi introduzido
   apenas como convenção operacional"*).
3. **Hora operacional separada da hora declarada.** Exige duas colunas, mudança do canônico, do PDF
   e da Retificação: é estrutural.
4. **Evento com precisão de data.** O certo a longo prazo, mas estrutural e não autorizado (achado A-1).
5. **Decisão humana na conferência.** A pessoa informa a hora, com atalho para muitos Eventos, ou
   decide não importar o Evento. A hora passa a ser norma por decisão de quem compõe, que é o que a
   etapa Cronograma já faz quando alguém digita uma hora.

**Decision:** a alternativa 5 (D-006 da spec), com a proposta estrutural registrada como achado A-1
em `doc/achados-importacao-estruturada-2026-12-10.md`. Nenhuma parte da importação fica bloqueada.

**Rationale:** é a única que cumpre as três regras do encaminhamento: a *skill* não inventa, o GPS
não publica hora convencional, e a decisão é humana e explícita onde há consequência normativa.

## T-002 — O vínculo entre conferência e confirmação

**Decision:** `django.core.signing.dumps` com sal próprio e validade de 2 horas, sobre
`{sha256 do conteúdo, sha256 das decisões canônicas, Edital, revisão, sujeito, escopo, versão do
contrato}`. O conteúdo volta com a confirmação em base64, num campo oculto, e as decisões nos campos
do formulário. Na confirmação, o servidor recalcula os dois resumos e confere a assinatura e cada
componente antes de chamar o comando, que revalida tudo de novo.

**Rationale:** a prova mostrou que o conteúdo adulterado é recusado e a assinatura forjada também
(`experimentos/importacao-poc/resultados/garantias.json`, caso 11). Nada fica guardado entre os dois
passos. Base64, e não o texto, porque a codificação do formulário normaliza quebra de linha para
CRLF (HTML, *constructing the entry list*), o que mudaria o resumo.

**Alternatives considered:**
- guardar o arquivo na sessão: estado no servidor sem dono e sem expiração clara;
- tabela intermediária: vetada (`D-004`, encaminhamento §5.13);
- pedir o arquivo de novo na confirmação: UX ruim, e o resumo continua sendo o vínculo.

## T-003 — Conferência por savepoint revertido

**Decision:** `transaction.atomic()` externo em volta da importação real (comando inteiro, com chave
de idempotência descartável), da leitura de `_pendencias` e do resumo, terminado por uma exceção
própria que desfaz tudo.

**Rationale:** medido na prova:
- de 70 a 170 ms;
- nenhuma linha, registro de trilha nem reserva residual;
- revisão inalterada e nenhuma trava sobrando (`garantias.json`, caso 12).

`replace_draft` registra só `transaction.on_commit(lambda: None)` (`editais/application/draft.py:650`),
que não dispara num rollback. Nenhum comando chamado envia aviso: os avisos aos candidatos nascem de
ato publicado (`066`).

**Riscos e controles:**
- a trava `select_for_update` do Edital dura o tempo da conferência, que é de milissegundos;
- os testes de "sem resíduo" contam todas as tabelas tocadas antes e depois;
- o evento de trilha da conferência existe só dentro do *savepoint*.

**Alternatives considered:** montar o snapshot em memória, que exigiria reimplementar
`edital_snapshot` sobre dicionários (segundo caminho das mesmas regras, vetado).

## T-004 — Leitura do arquivo (camada 1)

**Decision:** nesta ordem:
1. tamanho, contra `EDITAL_IMPORTACAO_LIMITE_BYTES` (1 MiB);
2. decodificação UTF-8 estrita, recusando BOM;
3. medição da profundidade por varredura dos colchetes fora de strings, contra
   `EDITAL_IMPORTACAO_PROFUNDIDADE` (32), **antes** do *parser*;
4. `json.loads` com `object_pairs_hook` que recusa chave repetida, e `parse_constant` que recusa
   `NaN` e `Infinity`;
5. JSON Schema 2020-12 (`jsonschema.Draft202012Validator`);
6. referências locais: unicidade e alvo existente, com tipo certo.

**Rationale:**
- o `json` da biblioteca padrão aceita chave repetida (vale a última) e `NaN`, dois comportamentos
  ambíguos que o encaminhamento pediu para avaliar (§14);
- a profundidade medida antes do *parser* evita `RecursionError` com aninhamento hostil (a prova
  aceitou 5000 níveis no *parser* e só o esquema recusou);
- o JSON Schema não expressa a integridade referencial entre coleções, que é código.

**Alternatives considered:** `simdjson`/`orjson`, dependências novas sem ganho na escala de 1 MiB.

## T-005 — `jsonschema` em produção

**Decision:** mover `jsonschema>=4.23,<5` dos extras de desenvolvimento para as dependências de
execução (`backend/pyproject.toml`), sem mudar a versão travada.

**Rationale:** Q-IMP-6, decidida pelo usuário. A biblioteca é Python puro, já está no `uv.lock` e é
usada pelo teste de contrato da `001`.

## T-006 — Onde mora o quê

| Peça | Lugar | Por quê |
|---|---|---|
| Esquema, núcleo da *skill*, exemplos | `editais/importacao/recursos/` | uma fonte só para o GPS validar e para o pacote baixável (FR-8553) |
| Leitura (camada 1), tradução e decisões (camada 2) | `editais/importacao/leitura.py`, `traducao.py` | puro, sem ORM; testável sem banco |
| Pacote da *skill* (zip em memória) | `editais/importacao/pacote.py` | gerado dos recursos, nunca mantido à parte (`D-012`) |
| Comandos (conferir, importar, marcar) e leitura da trilha | `editais/application/importacao.py` | molde de `editais/application/reaproveitamento.py` |
| Telas | `interface/importacao.py`, templates `importar*.html`, `_painel_da_importacao.html`, `arquivo_de_configuracao.html`; folha `interface/telas/importacao.css` | `views.py` já tem 11 mil linhas; as telas novas seguem o padrão de `interface/unidades.py` |

## T-007 — Tradução: o que muda em relação à prova

| Tema | Prova (0.1) | Esta feature (1) |
|---|---|---|
| Ausente em campo exigido | completado e listado | **decisão da conferência** (`D-007`) |
| Hora ausente | convenção ou não importar | **decisão**, ou não importar por escolha |
| Ampla concorrência | Modalidade nunca é a ampla | marca `ampla_concorrencia`, que aponta `generalCompetitionModalityId` |
| Linha geral do quadro | declarada | declarada com reserva; derivada pelo próprio `replace_draft` sem reserva |
| Etapa decisória | sem rótulos | `rotulos` no contrato |
| Percentual ausente | regra importada sem percentual | regra não importada (`FR-8516`); `nao_se_aplica` importa sem percentual |
| Barema com critério incerto | bloqueio | barema da Etapa não importado e listado |
| Obrigatoriedade incerta | — | documento não importado |
| Identificação | criava o Edital | só compara |
| Ref inexistente | bloqueio na tradução | recusa na camada 1 |

## T-008 — Marca de conferência

**Decision:** `record_event(operation="CONFERIR_IMPORTACAO", aggregate=edital, detalhe={"importacao":
<event_id>, "item": "<tipo>:<índice>"})`, com a permissão de elaborar e sem tocar a revisão.

**Rationale:** a trilha é *append-only* e já é lida por identificador de Edital
(`auditoria/models.py:29`, índice). A marca não altera o evento da importação (`FR-8550`).

## T-009 — Rotas e permissões

Todas sob a composição (`gestao/editais/<id>/importar…`). Com o Edital fora do escopo, fora da
elaboração, Processo encerrado ou sem `edital:elaborar`, a rota responde 404, como a de reaproveitar.
Cada `Http404` nova entra no inventário de negativas da `033`. A orientação e os downloads ficam em
`gestao/arquivo-de-configuracao/…`, abertos a toda identidade da gestão, como a Documentação
(`interface/documentacao.py`, D-001 da `105`).

## T-010 — Os arquivos da prova como regressão

Os cinco arquivos extraídos, convertidos para o contrato 1 (só as mudanças de forma da T-007, sem
mexer em valor), entram em `backend/tests/importacao/arquivos/`. A conversão é um script único da
própria tarefa, e não uma regra do GPS. As decisões que a conferência pediria são fixadas em cada
teste. Os PDFs continuam fora do repositório.
