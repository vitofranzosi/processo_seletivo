from decimal import Decimal

from rest_framework import serializers

from processo_seletivo.avaliacoes.domain.formas import Forma
from processo_seletivo.editais.domain import fatos as tipos_de_dado
from processo_seletivo.editais.domain.cronograma import (
    RECUSA_DA_FASE_DECLARADA,
    STATUS_DECLARAVEIS,
    ScheduleValidationError,
    validate_event,
)
from processo_seletivo.editais.domain.perfis import ProfileValidationError, validate_profile


class NormativeRuleSerializer(serializers.Serializer):
    """`id` é **obrigatório**, como já é o de Perfil, Evento e Etapa.

    Opcional, ele reabriria pela API o defeito que esta feature veio fechar: um payload sem
    identificador é aceito, o servidor gera um, a resposta do rascunho devolve só o resumo do
    Edital — e a gravação seguinte, também sem identificador, troca a identidade de novo. O cliente
    não teria como preservar o que nunca recebeu.

    Quem cria a regra escolhe o identificador dela, e a recusa de identificador pertencente a
    outro contêiner é o que impede que essa escolha reparente conteúdo alheio.
    """

    id = serializers.UUIDField()
    foundation = serializers.CharField(min_length=1)
    version = serializers.CharField(min_length=1, max_length=50)
    percentage = serializers.DecimalField(max_digits=7, decimal_places=4, required=False)
    calculation = serializers.JSONField(required=False)
    rounding = serializers.JSONField(required=False)
    distribution = serializers.JSONField(required=False)
    callRules = serializers.JSONField(required=False)
    effectiveFrom = serializers.DateTimeField(required=False)


class CompetitionModalitySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    code = serializers.CharField(min_length=1, max_length=100)
    name = serializers.CharField(min_length=1, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    normativeRule = NormativeRuleSerializer(required=False)


class DeclaredFactSerializer(serializers.Serializer):
    """Um fato que o Edital exige do candidato (D-2).

    `type` é escolha entre os dois que os Editais lidos de fato usam — idade sai de data de
    nascimento, tempo de experiência sai de meses. Terceiro tipo entra quando aparecer o Edital que
    o exija, e não antes: cada tipo novo é uma forma nova de congelar e de comparar.
    """

    id = serializers.UUIDField()
    code = serializers.CharField(min_length=1, max_length=100)
    label = serializers.CharField(min_length=1, max_length=255)
    type = serializers.ChoiceField(choices=list(tipos_de_dado.TIPOS))


class TiebreakerSerializer(serializers.Serializer):
    """Um critério de desempate. `order` e `whenMissing` são exigidos, e não têm padrão.

    `order` porque a ordem **é** a norma, e inferi-la da posição no array faria a Retificação
    reordenar substituindo a lista inteira, perdendo as identidades que ela mesma endereça.
    `whenMissing` porque valor ausente é declarado, nunca inferido (015, FR-015, FR-018).
    """

    id = serializers.UUIDField()
    order = serializers.IntegerField(min_value=1)
    type = serializers.ChoiceField(
        choices=["MAIOR_PONTUACAO_NA_ETAPA", "MAIOR_VALOR_DE_FATO", "MENOR_VALOR_DE_FATO"]
    )
    parameters = serializers.JSONField(required=False)
    whenMissing = serializers.ChoiceField(choices=["ULTIMO_NO_CRITERIO", "CRITERIO_NAO_SE_APLICA"])


class ClassificationMilestoneSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    code = serializers.CharField(min_length=1, max_length=100)
    name = serializers.CharField(min_length=1, max_length=255)
    # Como a ordem deste marco é produzida (030, FR-413). `required=False` e `allow_blank`
    # porque **a ausência é o estado de todo marco composto antes desta feature** — e não um
    # padrão a inventar aqui: quem não declara continua sendo lido como sempre foi, pela
    # presença do método do sorteio.
    orderProduction = serializers.ChoiceField(
        choices=["POR_PONTUACAO", "POR_SORTEIO"], required=False, allow_blank=True
    )
    stages = serializers.ListField(child=serializers.UUIDField(), required=False)
    operation = serializers.ChoiceField(choices=["SOMA_PONDERADA", "MEDIA_PONDERADA"])
    normalization = serializers.ChoiceField(choices=["NENHUMA", "PELA_SOMA_DOS_PESOS"])
    rounding = serializers.JSONField(required=False)
    # A janela recursal do marco, como `rounding`: objeto declarado pela norma, e não enum de
    # código. `allow_null` porque o rascunho pode estar sem a resposta — ainda não respondido.
    # Deixou de ser uma das respostas: a publicação recusa o marco que cala (209, FR-11310).
    # Sem este campo o contrato de entrada não sabia dizer o prazo, e o Edital publicava
    # `appealWindow: null` mesmo quando a instituição o havia declarado (E2E18-005).
    appealWindow = serializers.JSONField(required=False, allow_null=True)
    # O método do sorteio, pela mesma razão e na mesma forma da janela: objeto declarado pela
    # norma, e `allow_null` porque não declarar é resposta legítima — a maioria dos marcos não
    # sorteia (021, FR-013, D-013).
    drawMethod = serializers.JSONField(required=False, allow_null=True)
    # A regra de corte, pela mesma razão e na mesma forma dos dois acima: objeto declarado pela
    # norma, e `allow_null` porque não declarar é resposta legítima — marco que não corta é a
    # maioria. Os campos que não têm padrão honesto são cobrados na **publicação**, e não aqui: o
    # rascunho pode estar pela metade (014, FR-178).
    cutRule = serializers.JSONField(required=False, allow_null=True)
    # A prioridade por grupo (204, FR-10811). Ausente é "ordena só pela nota", que é a leitura de
    # quem integrava antes do campo existir.
    groupPriority = serializers.BooleanField(required=False, default=False)
    tiebreakers = TiebreakerSerializer(many=True, required=False)


class VacancyTableRowSerializer(serializers.Serializer):
    """Uma linha do quadro de vagas do Perfil (025, D-002).

    `modalityId` **nulo ou ausente é a linha geral** — a da ampla concorrência —, e há no máximo
    uma por Perfil. Com `modalityId`, é linha reservada, e há no máximo uma por Modalidade. A
    unicidade e a referência cruzada vivem no domínio, e não aqui, porque a interface
    administrativa invoca o command diretamente e não atravessa este serializer.

    `id` é **obrigatório**, pela mesma razão que o de Modalidade já documenta acima: opcional, ele
    reabriria o defeito que a estabilidade veio fechar — o servidor geraria um identificador que a
    resposta não devolve, e a gravação seguinte trocaria a identidade de novo. E é por ele que a
    Retificação alcança a linha depois de publicada (FR-170).
    """

    id = serializers.UUIDField()
    modalityId = serializers.UUIDField(required=False, allow_null=True)
    immediateVacancies = serializers.IntegerField(min_value=0)


def _recusar_o_que_nao_se_grava(valor):
    """Vazio passa — é o que o conteúdo publicado traz —; valor, não (227, FR-12925).

    Aceitar e descartar em silêncio faria parecer que ele foi guardado (003, FR-028).
    """
    if valor:
        raise serializers.ValidationError(
            "Não é mais aceito: o sistema deixou de guardar este campo. Escreva o texto numa seção "
            "do Edital."
        )


class ProfileSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    code = serializers.CharField(min_length=1, max_length=100)
    name = serializers.CharField(min_length=1, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    # **Texto, sem quebra de linha dentro, e não vazio** (026). Era `JSONField`, e a borda aceitava
    # número, objeto e lista — a publicação barrava depois, e o rascunho ficava gravado inválido.
    # Alinhar aqui é o que faz a recusa chegar onde a pessoa ainda está escrevendo.
    #
    # O item em branco entra pela mesma porta e pela mesma razão que a quebra: `""` publicado
    # afirmaria que existe exigência sem texto, e a tela de Retificação — que oferece a lista uma
    # por linha — o descarta ao converter, de modo que ninguém consegue nem vê-lo nem corrigi-lo.
    # Lista vazia continua legítima: um Perfil pode não exigir nada.
    requirements = serializers.ListField(
        child=serializers.RegexField(r"^[^\r\n]*$"), required=False
    )
    immediateVacancies = serializers.IntegerField(min_value=0)
    reserveType = serializers.ChoiceField(choices=["NONE", "LIMITED", "UNLIMITED"])
    reserveLimit = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    locality = serializers.CharField(required=False, allow_blank=True)
    # Opcionais com padrão `""` (FR-012, FR-014): a ausência é legítima no rascunho.
    duties = serializers.CharField(required=False, allow_blank=True)
    workload = serializers.CharField(required=False, allow_blank=True)
    compensation = serializers.CharField(required=False, allow_blank=True)
    classificationInformation = serializers.JSONField(
        required=False, validators=[_recusar_o_que_nao_se_grava]
    )
    callInformation = serializers.JSONField(
        required=False, validators=[_recusar_o_que_nao_se_grava]
    )
    # Qual das Modalidades é a ampla concorrência (014, D-014). `allow_null` porque não declarar é
    # resposta legítima: há Edital em que a ampla concorrência existe só como a linha geral.
    generalCompetitionModalityId = serializers.UUIDField(required=False, allow_null=True)
    # A reversão declarada (016, D-007). Objeto anulável: `null` é "não declara", e objeto sem
    # `kind` é recusado pela conferência de publicação, não aqui — a recusa nomeia o Perfil.
    vacancyReversion = serializers.DictField(required=False, allow_null=True)
    # Como este Perfil comunica a convocação (019, D-009). `allow_null` e `allow_blank` porque não
    # declarar é resposta legítima — e a `019` recusa convocar nesse caso, em vez de escolher uma
    # das duas formas. A grafia desconhecida é recusada pela conferência de publicação, e não aqui:
    # é lá que a recusa nomeia o Perfil.
    callForm = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    # Como a pessoa convocada atende, e o Evento (217). A forma desconhecida é recusada na
    # publicação, com código próprio, como a forma de comunicar.
    callAttendance = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=32
    )
    callAttendanceEventId = serializers.UUIDField(required=False, allow_null=True)
    # A sequência de convocação (184, FR-8627). Objeto anulável, como a reversão: a forma é
    # conferida na publicação, que nomeia o Perfil e a posição.
    convocationSequence = serializers.DictField(required=False, allow_null=True)
    competitionModalities = CompetitionModalitySerializer(many=True)
    # Opcional no rascunho: um Edital que não classifica não declara marco nenhum.
    classificationMilestones = ClassificationMilestoneSerializer(many=True, required=False)
    # Opcional pelo mesmo motivo: um Edital que não declara fato nenhum continua sem campo nenhum.
    declaredFacts = DeclaredFactSerializer(many=True, required=False)
    # Opcional porque o rascunho legitimamente não traz quadro, e porque **todo** Edital publicado
    # até a `025` não tinha onde declará-lo: exigi-la aqui recusaria o acervo inteiro (FR-160).
    vacancyTable = VacancyTableRowSerializer(many=True, required=False)

    def validate(self, attrs):
        try:
            validate_profile(attrs)
        except ProfileValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return attrs


class StageResultSerializer(serializers.Serializer):
    """O vínculo do Evento com a publicação própria de uma Etapa (185, D-001)."""

    stageId = serializers.CharField()
    role = serializers.ChoiceField(choices=["CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA"])


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    type = serializers.CharField(min_length=1, max_length=100)
    description = serializers.CharField(min_length=1, max_length=500)
    startAt = serializers.DateTimeField()
    endAt = serializers.DateTimeField(required=False, allow_null=True)
    order = serializers.IntegerField(min_value=0, required=False, default=0)
    # **Só os dois valores que se declaram** (045, `FR-737`): a fase ordinária é derivada das
    # datas, e só o cancelamento é declaração. O contrato anuncia exatamente o que aceita — a
    # interface navegável e os clientes gerados não oferecem o que a API recusaria —, e a escolha
    # inválida responde com a **mesma** razão do domínio (`validate_event`), e não com o "não é uma
    # escolha válida" genérico, que não diria por quê.
    status = serializers.ChoiceField(
        choices=sorted(STATUS_DECLARAVEIS),
        required=False,
        error_messages={"invalid_choice": RECUSA_DA_FASE_DECLARADA},
    )
    # Ausente significa "não é o período de inscrições", que é a verdade para quase todo Evento.
    isRegistrationPeriod = serializers.BooleanField(required=False, default=False)
    # Onde o Evento acontece (021, D-008). `allow_blank` porque não declarar é resposta legítima —
    # e a mais comum —, e **sem** validação de URL: "Página da chamada pública" não é endereço
    # eletrônico, e recusá-lo obrigaria a instituição a mentir para publicar (FR-061).
    location = serializers.CharField(required=False, allow_blank=True, max_length=255)
    # Se a linha do Evento sai na tabela do Cronograma do PDF (144, FR-5104). Ausente é exibido:
    # o cliente que não conhece o campo não oculta nada sem ter pedido. O preço é o de todo campo
    # desta lista — quem lê o rascunho e o reenvia sem a chave volta a exibir.
    shownInPdf = serializers.BooleanField(required=False, default=True)
    # O vínculo com a publicação própria de uma Etapa (185, D-001): a Etapa e o papel. Ausente ou
    # nulo é "não pertence"; a coerência com as Etapas é de `validate_stages`, que as conhece.
    stageResult = StageResultSerializer(required=False, allow_null=True, default=None)

    def validate(self, attrs):
        try:
            validate_event(attrs)
        except ScheduleValidationError as exc:
            raise serializers.ValidationError(str(exc)) from exc
        return attrs


class CriterionSerializer(serializers.Serializer):
    """Um critério do barema da Etapa (146, FR-5201, FR-5213).

    A forma, só: nome, faixa e documento ligado são conferidos no domínio, porque a interface
    administrativa não atravessa este serializer. A ordem é a da lista — o conteúdo publicado não
    tem campo de ordem, e mover um critério é mudar a posição dele no envio.
    """

    id = serializers.UUIDField()
    name = serializers.CharField(max_length=200, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    maximumScore = serializers.DecimalField(max_digits=7, decimal_places=4)
    # Ausentes ou nulos, a comissão atribui os pontos diretamente (D-002, FR-5202).
    pointsPerUnit = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True, default=None
    )
    unitLabel = serializers.CharField(
        max_length=60, required=False, allow_blank=True, allow_null=True, default=""
    )
    documentRequirementId = serializers.UUIDField(required=False, allow_null=True, default=None)


class StageSerializer(serializers.Serializer):
    """Etapa de Avaliação no rascunho.

    A coerência — Evento existente no Cronograma da mesma gravação, faixa de peso e de nota
    mínima — é verificada no domínio, e não aqui: a interface administrativa invoca o command
    diretamente e não atravessa este serializer.
    """

    id = serializers.UUIDField()
    name = serializers.CharField(min_length=1, max_length=200)
    order = serializers.IntegerField(min_value=0, required=False, default=0)
    weight = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True
    )
    eliminatory = serializers.BooleanField(required=False, default=False)
    classificatory = serializers.BooleanField(required=False, default=False)
    minimumScore = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True
    )
    # As duas do incremento da `012`. Opcionais e anuláveis: rascunho que não as informa declara
    # ausência, e ausência é uma avaliação por inscrição e limite não declarado (FR-009, FR-066).
    evaluationsPerRegistration = serializers.IntegerField(
        min_value=1, required=False, allow_null=True
    )
    maximumScore = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True, min_value=Decimal("0.0001")
    )
    # As três do incremento da revisão da `012` (D-008, FR-119). `forma` é opcional e **não**
    # anulável, e a assimetria entre omitir e enviar `null` é a decisão: quem já integrava com esta
    # API não conhece o campo, e a omissão continua valendo — vale `PONTUADA`, que é o que a
    # ausência significa em todo o resto do sistema (FR-120). `null` explícito é outra coisa: é
    # afirmar que não há forma, e não há Etapa sem forma. Aceitá-lo devolveria ao rascunho o vazio
    # que o modelo deixou de admitir, contornando o default pela porta dos fundos.
    forma = serializers.ChoiceField(choices=Forma.choices, required=False, allow_null=False)
    # Os rótulos são anuláveis, porque neles o "não se aplica" é real. `null` e ausência chegam ao
    # rascunho como string vazia, que é como a coluna grava "não publicado".
    rotuloFavoravel = serializers.CharField(
        max_length=100, required=False, allow_null=True, allow_blank=True
    )
    rotuloDesfavoravel = serializers.CharField(
        max_length=100, required=False, allow_null=True, allow_blank=True
    )
    scheduleEventId = serializers.UUIDField(required=False, allow_null=True)
    # O alcance (163, FR-6960). `null` e ausência são "todas as inscrições" (D-002). A lista vazia
    # **passa** por aqui de propósito: quem a recusa, com a mensagem que diz como corrigir, é
    # `validate_stage` — a interface administrativa não atravessa este serializer (FR-6962).
    modalityCodes = serializers.ListField(
        child=serializers.CharField(max_length=100, allow_blank=True),
        required=False,
        allow_null=True,
        allow_empty=True,
        default=None,
    )
    # O efeito do desfecho (164, FR-7000, FR-7004). `null` e ausência são "não declarado". O valor
    # fora das escolhas **passa** por aqui, pela razão do alcance acima: quem o recusa, com a
    # mensagem do contrato, é `validate_stage`.
    unfavorableOutcomeEffect = serializers.CharField(
        max_length=20, required=False, allow_null=True, allow_blank=True, default=None
    )
    absenceEffect = serializers.CharField(
        max_length=20, required=False, allow_null=True, allow_blank=True, default=None
    )
    # A regra de deliberação (165, FR-7050), pela mesma razão: `null` e ausência são "não
    # declarada", e o valor fora das escolhas é recusado por `validate_stage`.
    deliberationRule = serializers.CharField(
        max_length=40, required=False, allow_null=True, allow_blank=True, default=None
    )
    # A admissão do vídeo (166, FR-7102). Ausência e `null` são "não admite", que é a leitura de
    # quem integrava antes do campo existir.
    videoOption = serializers.BooleanField(required=False, allow_null=True, default=False)
    # A publicação própria do resultado (185, FR-8700). Ausente é "não declara". Os períodos não
    # vêm aqui: são os Eventos com `stageResult` apontando esta Etapa (D-001).
    ownResultPublication = serializers.BooleanField(required=False, default=False)
    # É nesta Etapa que o grupo de prioridade se comprova (204, FR-10830). Ausente é "não".
    provesPriorityGroup = serializers.BooleanField(required=False, default=False)
    # O barema (146, FR-5213). **Ausente é sem critérios**, e o preço é o de todo campo deste
    # contrato: quem lê o rascunho e o reenvia sem a chave apaga a ficha. É a regra que a API já
    # tem para as outras coleções, e a única grafia que a FR-5213 admite.
    criteria = CriterionSerializer(many=True, required=False, default=list)


class SectionSerializer(serializers.Serializer):
    """Só as seções **textuais** que tiveram o conteúdo editado.

    A entrada não carrega o UUID: ele é determinístico sobre `(editalId, key)` e o snapshot o
    deriva. Enviar um identificador aqui abriria a porta para declarar um que não corresponde à
    chave, e não haveria como dizer qual dos dois vale.

    Seção gerada não é enviada, e **seção textual ausente é seção vazia** desde a `054` (FR-982,
    FR-983): o catálogo não tem mais redação padrão, e a seção vazia não sai no documento. A
    recusa de chave fora do catálogo é do domínio, que o command atravessa.
    """

    key = serializers.CharField(min_length=1, max_length=60)
    content = serializers.CharField(allow_blank=False)


class DocumentRequirementSerializer(serializers.Serializer):
    """O que o Edital exige do candidato.

    `profileId`, `modalityId` e `modalityCode` ausentes ou nulos significam "não restringe" — é a
    ausência que produz as cinco formas de aplicabilidade (044), e por isso os três são anuláveis em
    vez de obrigatórios com valor especial.
    """

    id = serializers.UUIDField()
    key = serializers.CharField(min_length=1, max_length=100)
    name = serializers.CharField(min_length=1, max_length=255)
    instructions = serializers.CharField(required=False, allow_blank=True, default="")
    required = serializers.BooleanField(required=False, default=True)
    order = serializers.IntegerField(min_value=0, required=False, default=0)
    profileId = serializers.UUIDField(required=False, allow_null=True)
    modalityId = serializers.UUIDField(required=False, allow_null=True)
    # O Anexo que serve de modelo. Ausente e nulo significam a mesma coisa — "não fornece modelo" —
    # como em `profileId` e `modalityId`.
    attachmentId = serializers.UUIDField(required=False, allow_null=True)
    # O recorte transversal (044): a Modalidade deste código em todos os Perfis que a têm. Ausente e
    # nulo significam "não recorta por código", como nos dois identificadores acima.
    modalityCode = serializers.CharField(
        required=False, allow_null=True, allow_blank=False, max_length=100
    )
    # Quando é pedido (115, FR-3563): ausente é a inscrição, como em todo documento anterior.
    moment = serializers.ChoiceField(
        choices=("AT_ENROLLMENT", "AT_CALL"), required=False, default="AT_ENROLLMENT"
    )
    # O documento da inscrição que atende este, da convocação (115, FR-3566). Ausente e nulo
    # significam "não aproveita".
    reusesRequirementId = serializers.UUIDField(required=False, allow_null=True)
    # A condição de exigência (131, FR-4451): o caso em que o obrigatório da convocação é
    # exigido. Ausente, nulo e vazio significam "incondicional". A coerência com a obrigatoriedade
    # e o momento é do domínio (FR-4453), porque a Retificação chega ao documento sem passar aqui.
    requiredWhen = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=300, trim_whitespace=True
    )
    identityEvidenceKind = serializers.ChoiceField(
        choices=("PHOTO_ID", "PHOTO_ID_WITH_CPF", "CPF_PROOF", "GUARDIAN_SIGNED_REQUEST"),
        required=False,
        allow_null=True,
    )


class EditalDraftSerializer(serializers.Serializer):
    """Rascunho normativo do Edital: Perfis e Cronograma.

    `editorialContent` era aceito aqui e no contrato, e descartado em silêncio — nenhum comando o
    persistia, nenhum snapshot o carregava, nenhum PDF o renderizava. Foi removido em vez de
    implementado: conteúdo editorial livre num Edital é conteúdo normativo, e a Constituição exige
    que ele tenha fonte autoritativa única, validação, vigência e presença no documento publicado.
    Nada disso existe, e inventá-lo por baixo de um campo já aceito seria decidir por omissão.

    Campo desconhecido é recusado em vez de ignorado. Ignorar é o que fazia o problema passar
    despercebido: quem enviava `editorialContent` recebia 200 e acreditava que o conteúdo estava
    guardado.
    """

    profiles = ProfileSerializer(many=True, allow_empty=False)
    schedule = EventSerializer(many=True)
    # O método do sorteio comum a este Edital (030, FR-429). `allow_null` porque não declarar é a
    # resposta da imensa maioria — Edital sem sorteio nunca o preenche —, e **a ausência da chave
    # não é a mesma coisa que `{}`**: ausente significa "este envio não fala do método comum", e o
    # comando preserva o que já estava; `{}` apaga. A distinção existe porque as demais etapas do
    # assistente gravam o rascunho sem desenhar este campo.
    drawMethod = serializers.JSONField(required=False, allow_null=True)
    # Onde a convocação é publicada (217, FR-12006). Grafia desconhecida é recusada na publicação.
    callVenue = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=16
    )
    callVenueAddress = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=500
    )
    # O contato do Edital (238). Quem o envia, envia o e-mail: conferido no domínio.
    contactEmail = serializers.CharField(required=False, allow_blank=True, max_length=254)
    contactPhone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    contactPhoneIsWhatsapp = serializers.BooleanField(required=False)
    contactHours = serializers.CharField(required=False, allow_blank=True, max_length=150)
    stages = StageSerializer(many=True, required=False)
    sections = SectionSerializer(many=True, required=False)
    documentRequirements = DocumentRequirementSerializer(many=True, required=False)

    def validate(self, attrs):
        desconhecidos = sorted(set(self.initial_data) - set(self.fields))
        if desconhecidos:
            raise serializers.ValidationError(
                "Campos não reconhecidos no rascunho do Edital: "
                + ", ".join(desconhecidos)
                + ". Aceitar e descartar em silêncio faria parecer que o conteúdo foi guardado."
            )
        return attrs
