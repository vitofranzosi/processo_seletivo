import hashlib
import json
import unicodedata
from decimal import Decimal
from uuid import UUID

# 1 → 2 na `006`, uma única vez, cobrindo as duas coleções novas do conteúdo publicado: `stages` e
# `sections`. As duas entram juntas de propósito — subir a versão com uma e acrescentar a outra
# depois produziria snapshots de versão 2 com e sem a propriedade, e a versão canônica deixaria de
# identificar uma forma.
#
# 2 → 3 na `007`, também uma única vez, cobrindo **três** mudanças de forma que viajam juntas pelo
# mesmo motivo (FR-017, FR-018):
#   1. as três seções institucionais novas do catálogo — `sections` passa de sete para dez itens;
#   2. `duties`, `workload` e `compensation` em cada item de `profiles`;
#   3. `processoCode` e `processoTitle` na raiz, sem os quais o documento não teria como nomear o
#      Processo sem expor UUID a quem lê.
#
# 3 → 4 na `009`, uma vez, cobrindo o contrato operacional de inscrição (FR-008):
#   1. `isRegistrationPeriod` em cada item de `schedule` — qual Evento é o período de inscrições;
#   2. `documentRequirements` na raiz — o que o candidato precisa apresentar;
#   3. a seção gerada `documentos-exigidos` no catálogo — `sections` passa de dez para onze itens.
#
# 4 → 5 na `012`, uma vez, cobrindo o contrato normativo da avaliação (FR-007, FR-008):
#   1. `evaluationsPerRegistration` em cada item de `stages` — quantas avaliações a inscrição
#      recebe naquela Etapa, que decide se uma nota isolada elimina ou se há segunda leitura;
#   2. `maximumScore` no mesmo item — o limite contra o qual a pontuação é validada.
#
# 5 → 6 na revisão da `012`, uma vez, cobrindo a forma da conclusão (D-008, FR-119):
#   1. `forma` em cada item de `stages` — `PONTUADA` ou `DECISORIA`, qual conclusão a Etapa exige;
#   2. `rotuloFavoravel` e `rotuloDesfavoravel` no mesmo item — o vocabulário com que aquele Edital
#      nomeia o sentido, publicado como dado porque `Deferido/Indeferido`, `Apto/Inapto` e
#      `Elegível/Não elegível` são o mesmo juízo e um enum com todos cresceria a cada Edital.
#
# Ele **não** corrige omissão do incremento anterior: nasce de mudança de requisito posterior, a
# análise de três Editais reais em que a Etapa central não pontua. Concluir deixa de significar
# pontuar, e a D-001 continua verdadeira sobre o primeiro incremento — a história dele não é
# reencenada como se os cinco campos tivessem nascido juntos.
#
# `forma` é o único campo não anulável que a Etapa publicada ganhou, e por um motivo de forma
# canônica: `null` e `"PONTUADA"` descreveriam a mesma Etapa com bytes diferentes, e a versão existe
# para identificar **uma** grafia. Os rótulos são anuláveis porque neles o "não se aplica" é real.
#
# As duas entram juntas pela razão de sempre, e esta é a primeira vez que o incremento **não**
# torna irretificável o que já estava publicado. Ele é aditivo sobre uma coleção existente, e a
# `012` declara o que a ausência significa — uma avaliação, limite não declarado. Existe, portanto,
# conversão sem invenção, e ela vive em `publicacoes/domain/elevacao.py`: função pura aplicada na
# **leitura**, dentro do fluxo de Retificação, que não escreve linha nenhuma (012, D-002, T-001).
# O segundo incremento tem a mesma propriedade pelo mesmo motivo — a spec declara que a ausência de
# `forma` significa pontuada (FR-120) —, e por isso a elevação passou a ser uma **cadeia**:
# 4 → 5 → 6, um degrau por incremento, cada um sabendo só a sua origem.
#
# Conteúdo publicado na versão 2 torna-se irretificável, por versão **e** por topologia de seções.
# É a integridade funcionando, e é o que a precondição de implantação da `007` admite: a feature
# precede o primeiro Edital de produção, e os dados de demonstração são recriados. A `009` repete
# a mesma precondição pela mesma razão, e ela vale igual para o conteúdo da versão 3.
#
# **6 → 7, a leva da `015`.** Três mudanças de forma, e elas sobem juntas pela razão do topo deste
# bloco: o marco classificatório com seus critérios de desempate, os fatos que o Edital declara
# exigir do candidato (D-2) e o teto de inscrições por candidato (D-3). Feitas em incrementos
# separados seriam três versões, três degraus e três caminhos de leitura, e existiriam snapshots de
# uma mesma versão com e sem cada propriedade.
#
# As três são aditivas e a ausência de cada uma tem significado declarado e verdadeiro: Edital
# publicado antes desta feature não declarou marco nenhum — e Edital sem marco não classifica —,
# não exigiu fato nenhum, e não limitou o total de inscrições. Há, portanto, conversão sem
# invenção, e o degrau 7 entra na mesma cadeia dos anteriores.
#
# **O que este incremento tem de diferente dos dois primeiros:** é o primeiro que não é só de
# Etapa. `maxInscricoesPorCandidato` é campo da **raiz**, porque limita o total do candidato no
# certame; marco e fatos são coleções **dentro do Perfil**. A elevação, que até aqui só sabia
# reescrever `/stages`, passou a descer um nível (015, T-008).
# **8 com a 018**: a janela recursal declarada por marco classificatório (`appealWindow`). A
# ausência dela significava **janela não declarada** — e não janela de zero dias —, com a
# tempestividade no juízo de admissibilidade (FR-028, FR-029). **Desde a `209` a ausência é lida
# como "não cabe recurso pelo sistema"**, e nenhum ato a publica; a forma do conteúdo é a mesma, e
# por isso não houve degrau novo (209, FR-11320, FR-11326).
# **9 com a 020**: os Anexos do Edital. Dois níveis de uma vez — `attachments` na raiz e
# `attachmentId` em cada Documento Exigido —, e a conversão é legítima pelo critério que este
# módulo declara: a ausência tem significado declarado e **verdadeiro**. Lista vazia diz "este
# Edital não declarou anexo nenhum" e `attachmentId` nulo diz "este requisito não fornece modelo",
# e as duas frases são verdadeiras sobre todo Edital publicado antes deste degrau. Não elevar
# tornaria o acervo inteiro irretificável, que é o preço que o degrau 3→4 aceitou pagar quando
# converter teria inventado norma — não é o caso aqui (020, R-004).
# **10 com a 021**: o método do sorteio declarado pelo marco de classificação (`drawMethod`). A
# ausência dele significa **método não declarado** — e não um método padrão que o sistema
# escolhesse —, e isso é verdadeiro sobre todo Edital publicado antes deste degrau: a capacidade
# não existia, e nenhum deles declarou fonte, ocorrência, derivação ou regra de normalização.
# Conversão sem invenção, portanto, e o degrau entra na mesma cadeia dos anteriores.
#
# **Por que este é o degrau menor da leva, e o local do Evento é o 11.** A `021` traz duas mudanças
# de forma que não têm nada em comum além do calendário: o método, que é P1 e sem o qual a relação
# não tem o que citar ao congelar, e o local do Evento do Cronograma, que é P3 e declaradamente
# independente das demais histórias. Numerar o método antes é o que mantém a árvore de degraus
# contígua em qualquer estado entregável do incremento — o contrário deixaria um 11 publicado com o
# 10 por escrever (021, D-013).
# **11 com a 021**, e o segundo degrau da mesma leva: o local do Evento do Cronograma
# (`schedule[].location`). Vazio significa **não declarado** — e não "acontece em lugar nenhum" —,
# e é verdade sobre todo Edital publicado antes dele: nenhum publicou o local em campo estruturado,
# ainda que muitos o dissessem em prosa. Conversão sem invenção, portanto.
#
# Os dois degraus da 021 não sobem juntos, e a razão é a prioridade: o método é P1 e sem ele a
# relação não tem o que citar ao congelar; o local é P3 e declaradamente independente das demais
# histórias. Numerando o método antes, qualquer estado entregável do incremento tem a árvore de
# degraus contígua (021, D-008, D-013).
# **12 com a 025**: o quadro de vagas do Perfil (`vacancyTable`) — quantas vagas cabem em cada
# lista de concorrência, em números absolutos. Coleção **vazia** significa "este Edital não publicou
# quadro", e é verdade sobre todo Edital publicado antes deste degrau, porque a capacidade não
# existia: não havia onde escrever o número, e é por isso que Editais reais que o sistema conduz
# até a ordem do sorteio não eram publicáveis por ele.
#
# **Escrever a lista vazia não inventa nada, e é isso que a distingue do 3→4.** Lista vazia é a
# grafia da ausência que este módulo já usa desde o degrau 7, e ela não afirma zero vaga em lugar
# nenhum — quem quiser dizer zero declara uma linha com `0`. Não converter é que seria a decisão
# cara: deixaria o acervo inteiro com uma coleção inendereçável, e endereço de retificação não se
# conserta depois (025, D-005, FR-167).
# **13 com a `014`**: a regra de corte declarada por marco classificatório (`cutRule`). A ausência
# dela significa **marco que não corta** — e não corte com alvo zero —, que é o que todo Edital
# publicado antes deste degrau afirma: a capacidade não existia, e a Etapa que o marco alimentaria
# continua recebendo o conjunto que a progressão da `013` já entrega (014, FR-186, FR-214).
#
# **Quatro dos seis campos do objeto existem porque o sistema não pode concluí-los** — o desfecho do
# empate na fronteira, a Etapa governada ou a declaração explícita de que não há uma, e se aquele
# Edital admite continuação. A ausência de qualquer um impede a publicação em vez de virar padrão,
# e é por isso que a conversão escreve `null` no objeto inteiro, e nunca um objeto pela metade.
# **14 com a `016`**: a declaração da reversão de vaga reservada (`vacancyReversion`), objeto no
# Perfil. `null` significa **este Edital não declara reversão** — e não "reverte do jeito comum" —,
# que é o que todo Edital publicado antes deste degrau afirma: a capacidade não existia, e ninguém
# poderia tê-la declarado.
#
# **A ausência não vira padrão de comportamento, e o 57/2026 prova por que.** O item 4.5 dele proíbe
# por escrito o remanejamento entre cursos; um sistema que revertesse por conta própria produziria
# ali exatamente o que o Edital veda. Ausência de declaração é "não move" (016, D-002, FR-245).
#
# **O objeto entra inteiro ou nulo, nunca pela metade**, pela mesma razão do degrau 13: declarar
# reversão sem a espécie do gatilho impede a publicação em vez de virar padrão, porque os dois
# Editais da amostra escrevem o gatilho de modo diferente e escolher por eles seria decidir norma
# (016, D-007, FR-251).
#
# **O degrau 15 é a forma de comunicar a convocação** (019, D-009, R-007). `None` diz "este Edital
# não declarou forma", e é verdade sobre todos os anteriores — a capacidade não existia. Conversão
# sem invenção, como os degraus 12, 13 e 14.
#
# **E a ausência não vira padrão, pela mesma razão que a do degrau 14 não vira.** A amostra tem duas
# formas incompatíveis e as duas são normais: o 69/2026 (7.2) convoca por publicação; o 77, o 58 e o
# 59 (8.3) por mensagem individual, com o prazo contado do recebimento. Escolher uma por omissão
# decidiria norma no lugar do Edital — e a `019` recusa convocar sem declaração.
#
# **O degrau 17 é o recorte transversal do Documento Exigido** (044, R-002). `modalityCode` nulo diz
# "não recorta por código", e é verdade sobre todo documento publicado antes: a capacidade não
# existia. Conversão sem invenção, no molde do degrau 9 — aditiva, dentro de uma coleção que já
# existe, com a ausência de significado declarado.
#
# **O degrau 18 é o momento do Documento Exigido** (115, FR-3563): `moment` e `reusesRequirementId`.
# Todo documento publicado antes era da inscrição e não aproveitava outro — a convocação não pedia
# documento. Conversão sem invenção, no molde do degrau 17.
#
# **O degrau 19 é a condição de exigência do Documento Exigido** (131, FR-4455): `requiredWhen`
# nulo diz "incondicional", e é verdade sobre todo documento publicado antes — a condição não
# existia. Conversão sem invenção, no molde dos degraus 17 e 18, e nenhuma condição se infere das
# instruções (131, D-012).
#
# **O degrau 20 é a visibilidade do Evento no PDF** (144, D-001, FR-5105): `shownInPdf` em cada
# item de `schedule`, booleano sempre presente. `true` é verdade sobre todo Edital publicado antes
# dele — a tabela do Cronograma imprimia todos os Eventos, porque a capacidade não existia.
# Conversão sem invenção, no molde do degrau 11, o outro que mora no Evento.
#
# **O degrau 21 é o barema da Etapa** (146, D-001, FR-5208): `criteria` em cada item de `stages`,
# lista sempre presente, na ordem da ficha. A lista vazia é verdade sobre todo Edital publicado
# antes dele — a comissão somava o barema fora do sistema, e a Etapa não publicava parcela nenhuma.
# Conversão sem invenção, no molde do degrau 7, que trouxe as coleções do Perfil: nenhuma Etapa
# antiga ganha critério por elevação.
#
# **O degrau 22 é o alcance da Etapa** (163, D-002, FR-6966): `modalityCodes` em cada item de
# `stages`, `null` ou a lista ordenada dos códigos de Modalidade que a Etapa alcança. `null` diz
# "todas as inscrições", e é verdade sobre todo Edital publicado antes dele — a capacidade não
# existia. Conversão sem invenção, no molde dos degraus 17 e 21.
#
# **O degrau 23 é o efeito do desfecho** (164, D-002, FR-7005): `unfavorableOutcomeEffect` e
# `absenceEffect` em cada item de `stages`, `null` ou `"RESERVE_REMOVAL"`/`"ELIMINATION"`. A
# publicação grava o explícito só na Etapa restrita e eliminatória; o `null` nela é o acervo, e se
# lê "elimina", que é o que ela produzia. Conversão sem invenção, no molde do degrau 22.
#
# **O degrau 24 é a regra de deliberação** (165, FR-7054): `deliberationRule` em cada item de
# `stages`, `null` ou `"MAJORITY"`/`"UNANIMOUS_FOR_FAVORABLE"`/`"UNANIMOUS_FOR_UNFAVORABLE"`. A
# publicação a grava só na Etapa decisória com mais de uma avaliação; o `null` nela é o acervo, e se
# lê "sem regra" — a Etapa continua impedida na consolidação, como era (D-002).
#
# **O degrau 25 é a admissão do vídeo** (166, FR-7102): `videoOption` em cada item de `stages`,
# `true` ou `false`, sempre presente. O acervo se lê `false`: a capacidade não existia, e nenhum
# Edital anterior deu ao candidato o vídeo como meio (D-001).
# O degrau 26 traz a regra de CPF coincidente e a finalidade probatória dos documentos (180).
# Nulo preserva o acervo: nada é ativado ou reinterpretado por evolução técnica.
#
# **O degrau 27 é a sequência de convocação** (184, FR-8628): `convocationSequence` em cada Perfil,
# `null` ou `{"positions": [...], "endRule": "RESTART"|"END"}`. O acervo se lê `null` — nenhum
# Edital anterior a publicou —, e o Perfil que reparte vagas entre modalidades continua atendido
# pela sequência que a comissão transcreve na ocupação.
#
# **O degrau 28 é a publicação própria da Etapa** (185, FR-8714, D-001): `ownResultPublication` em
# cada item de `stages`, `true` ou `false`, e `stageResult` em cada item de `schedule`, `null` ou
# `{"stageId": ..., "role": ...}`. O acervo se lê `false` e `null`: nenhum Edital anterior publicou
# o resultado de uma Etapa em ato próprio, e nenhum Evento dele pertencia a essa publicação.
#
# **O degrau 29 é a regra de validade do processo seletivo** (187, FR-8900, FR-8903): `validity` na
# raiz, `null` ou `{"anchor", "duration": {"amount", "unit"}, "extension"}`. O acervo se lê `null` —
# "não estruturada", e nunca "ilimitada": a validade dele continua no texto da seção, e o sistema
# não recusa nada por ela.
#
# **O degrau 30 é a pergunta sobre o município do candidato** (205, FR-10905):
# `requestsResidenceMunicipality` na raiz, `true` ou `false`, sempre presente. O acervo se lê
# `false`: a pergunta não existia, e nenhum Edital anterior a fez.
#
# **O degrau 31 são os grupos de prioridade** (204, FR-10805): `priorityGroups` na raiz, lista
# ordenada de `{"id", "position", "name", "definition"}`; `groupPriority` em cada marco e
# `provesPriorityGroup` em cada item de `stages`, `true` ou `false`, sempre presentes. O acervo se
# lê `[]`, `false` e `false`: nenhum Edital anterior declarou grupos, e todo marco dele ordena só
# pela nota.
#
# **O degrau 32 são o lugar da publicação e a forma de atender a convocação** (217, FR-12000):
# `callVenue` (`null`, `GPS` ou `OTHER`) e `callVenueAddress` na raiz; `callAttendance` (`null` ou
# uma das cinco respostas) e `callAttendanceEventId` em cada Perfil. O acervo se lê `null`, que é
# "não declarado": os documentos dele continuam indo pela área do candidato, como o documento
# oficial dele diz.
#
# **O degrau 33 é o contato do Edital** (238, FR-14020): `contactEmail` (`null` ou o endereço),
# `contactPhone` (`""` ou o número formatado) e `contactPhoneIsWhatsapp` na raiz. O acervo se lê
# "não declarado": o contato dele está, quando está, no texto, e nada se infere de lá.
#
# **O degrau 34 é o horário de atendimento desse contato** (238, FR-14009): `contactHours` na raiz,
# texto livre ou `""`, que é "não informado".
SCHEMA_VERSION = 34


def _default(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, UUID):
        return str(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise TypeError(f"Tipo não canonicalizável: {type(value)!r}")


def canonical_bytes(value) -> bytes:
    text = json.dumps(
        value, default=_default, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return unicodedata.normalize("NFC", text).encode("utf-8")


def canonical_sha256(value) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()
