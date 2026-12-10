# Achados de domínio da importação estruturada

*Registro de 10/12/2026, a partir da [auditoria](auditoria-importacao-estruturada-2026-12-10.md) e
da [prova de conceito](poc-importacao-estruturada-2026-12-10.md). **Registro, não escopo**:
nenhum destes limites foi resolvido pela `183`, e nenhum está autorizado por estar escrito aqui.
Decidir é do responsável pelo produto.*

Cada achado diz o que o domínio não representa, a evidência, o que a importação faz hoje e o que
uma evolução precisaria decidir.

## A-1 — Evento sem hora declarada

**O limite.** Todo Evento tem instante com fuso: `validate_event` recusa instante sem offset
(`backend/processo_seletivo/editais/domain/cronograma.py:25`). O PDF imprime a hora, inclusive a
meia-noite, que sai "às 00h" por decisão documentada
(`backend/processo_seletivo/publicacoes/infrastructure/humano.py:67-70`).

**Evidência.** Nos seis arquivos extraídos na prova, 92 dos 98 instantes não têm hora no edital.
Nos cinco materializados, 68 instantes precisaram de hora completada.

**Onde a hora tem efeito.**
- **Operacional:**
  - o período de inscrições abre e fecha pelo instante (`inscricoes/domain/periodo.py`);
  - a mesa de avaliação, a agenda, a convocação e a evidência de CPF coincidente leem início e
    término (`avaliacoes/application/mesa.py:248`, `agendamento/application/leitura.py:105`,
    `convocacao/application/fluxo.py:191`, `coincidencias/application/participacao.py:65`).
- **Só informativo:** publicações e resultados, que o PDF e a página pública exibem.

**O que a `183` faz.** A hora que o edital não diz é decisão da pessoa na conferência (D-006 da
`183`), ou o Evento não é importado.

**O que uma evolução decidiria.** Um Evento "de data", sem hora, ao menos para os Eventos que não
abrem nem fecham prazo. Isso toca:
- o contrato do rascunho e o conteúdo canônico (nova versão de esquema, com degrau em `elevar`);
- o PDF e a página pública;
- a régua da fase do Evento (`editais/domain/fase_do_evento.py`);
- a Retificação.

É evolução estrutural do cronograma.

## A-2 — Condição de documento exigido na inscrição

**O limite.** Só o documento obrigatório pedido na convocação admite condição de exigência (D-004
da `131`; `editais/domain/documentos.py:137-180`).

**Evidência.** Na prova, 10 de 49 documentos ficaram fora por condição real na inscrição:
- alistamento militar "para candidatos do sexo masculino";
- "apenas para candidato autodeclarado indígena" dentro da Modalidade PPI;
- "para servidores do Ifes".

O estudo de esforço de 21/09 já tinha publicado nove documentos assim como "(facultativo)".

**O que a `183` faz.** O documento não é importado, e a condição fica listada (FR-8522).

**O que uma evolução decidiria.** Condição de exigência no documento da inscrição: quem confere, se
impede o envio, como o candidato declara que a condição se aplica a ele.

## A-3 — Data da norma obrigatória na Regra Normativa

**O limite.** A Regra Normativa exige a "versão" (data) do fundamento sempre que há fundamento
(`editais/domain/perfis.py:111-116`).

**Evidência.** No 173/2025, nem a Lei 15.142/2025 nem o Decreto 3.298 vêm com data no edital. No
28/2026, a data da Resolução estava só no Anexo III.

**O que a `183` faz.** A data é decisão da conferência; deixada em branco, a Regra Normativa não é
importada (FR-8531).

**O que uma evolução decidiria.** Aceitar fundamento sem data, ou um catálogo de normas com data
conhecida.

## A-4 — Critérios mutuamente exclusivos no barema

**O limite.** A pontuação máxima da Etapa precisa ser a soma das máximas dos critérios
(`editais/domain/etapas.py:478-505`).

**Evidência.** No 73/2026, só a maior titulação conta: os critérios somam 123 e a Etapa vale 100.
A importação foi recusada.

**O que a `183` faz.** Recusa a importação, sem remover a máxima nem somar diferente (encaminhamento
de 10/12, §10). A *skill* é instruída a não estruturar barema de critérios exclusivos, e a
registrá-lo como não representável.

**O que uma evolução decidiria.** Grupos de critérios com "vale o maior".

## A-5 — Reserva por ordem ordinal de chamada

**O limite.** O quadro de vagas é por quantidade, por lista.

**Evidência.** O 173/2025 e o 73/2026 aplicam a reserva por uma tabela de posições ("1ª AC, 2ª PcD,
3ª PPIQ…", com 30 e 50 posições).

**O que a `183` faz.** Importa as Modalidades sem quadro e registra a pendência.

## A-6 — Informação não declarada sem representação

**O limite.** O cadastro de reserva tem três tipos (`NONE`, `LIMITED`, `UNLIMITED`) e nenhum "não
declarado". O caráter eliminatório e o classificatório da Etapa são booleanos que valem "não" quando
ausentes.

**O que a `183` faz.** São decisões da conferência (D-007 da `183`). Depois da importação, o rascunho
guarda o que a pessoa decidiu, e não a ausência.

**O que uma evolução decidiria.** Se o rascunho deve poder guardar "ainda não decidido", com a
publicação cobrando a decisão.
