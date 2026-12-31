import hashlib
from decimal import Decimal

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.editais.application import modelos_de_etapa
from processo_seletivo.editais.domain import alcance, secoes
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    blocking_findings,
    validate_for_publication,
)
from processo_seletivo.editais.models.anexos import ArtefatoAnexo
from processo_seletivo.editais.models.perfis import MarcoClassificatorio
from processo_seletivo.processos.domain.finalizacao import ensure_processo_accepts_changes
from processo_seletivo.processos.models import AtoAdministrativo, Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application.contexto_do_ato import contexto_do_ato
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import REDACAO_VIGENTE
from processo_seletivo.publicacoes.infrastructure.pdf import render_edital_pdf
from processo_seletivo.publicacoes.models import (
    DocumentoPublicado,
    Homologacao,
    Publicacao,
    RevisaoEdital,
)
from processo_seletivo.resultados.domain import deliberacao, efeito
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_bytes, canonical_sha256
from processo_seletivo.shared.concurrency import compare_and_swap
from processo_seletivo.shared.idempotency import finish as _finish_idempotency
from processo_seletivo.shared.idempotency import reserve
from processo_seletivo.sorteios.application import conferencia
from processo_seletivo.sorteios.domain import conferencia as dominio_da_conferencia
from processo_seletivo.verificacao.domain import admissao as admissao_do_video


def _decimal_canonico(valor):
    """A forma que o conteúdo publicado carrega: quatro casas, sempre, sem zero à esquerda.

    Não é `str(Decimal)`: um `Decimal("2")` viraria `"2"`, e duas gravações semanticamente iguais
    produziriam hashes diferentes. O padrão declarado em `COLECOES_PUBLICADAS` descreve exatamente
    esta forma, e é o que impede que uma Retificação escreva `"2"` ou `"002.0000"` no lugar.
    """
    return None if valor is None else f"{Decimal(valor):.4f}"


def _criteria(etapa) -> list[dict]:
    """O barema da Etapa, na ordem da ficha (146, FR-5208).

    **Sem campo de ordem**: a lista é a ordem, e a coluna `ordem` só a guarda entre gravações. Os
    decimais na forma canônica, como os da Etapa; a unidade vazia e o documento ausente viajam como
    `null`, que é como este conteúdo diz "não declarado" (`rotuloFavoravel`, `scheduleEventId`).
    """
    return [
        {
            "id": str(criterio.id),
            "name": criterio.nome,
            "description": criterio.descricao,
            "maximumScore": _decimal_canonico(criterio.maxima),
            "pointsPerUnit": _decimal_canonico(criterio.pontos_por_unidade),
            "unitLabel": criterio.unidade or None,
            "documentRequirementId": None
            if criterio.documento is None
            else str(criterio.documento),
        }
        for criterio in etapa.criterios.all()
    ]


def _stages(edital: Edital) -> list[dict]:
    itens = []
    # Os critérios numa consulta só, e não uma por Etapa: o conteúdo é montado em toda
    # submissão, prévia e conferência.
    for etapa in edital.etapas.prefetch_related("criterios"):
        item = {
            "id": str(etapa.id),
            "name": etapa.name,
            "order": etapa.order,
            "weight": _decimal_canonico(etapa.weight),
            "eliminatory": etapa.eliminatory,
            "classificatory": etapa.classificatory,
            "minimumScore": _decimal_canonico(etapa.minimum_score),
            # O incremento da `012`: quantas avaliações e qual a máxima (FR-007). `None` viaja
            # como `null`, e é assim que "não declarado" fica dito no conteúdo publicado.
            "evaluationsPerRegistration": etapa.evaluations_per_registration,
            "maximumScore": _decimal_canonico(etapa.maximum_score),
            # O incremento da revisão da `012`: a forma da conclusão e, na decisória, os rótulos
            # com que este Edital nomeia o sentido (D-008, FR-119). A forma viaja como string e
            # nunca como `null` — não há Etapa sem forma, e é a versão canônica 6 que fixa isso.
            # Os rótulos vazios viajam como `null`, que é como o conteúdo publicado diz "não se
            # aplica", pela mesma grafia de `weight` e `minimumScore`.
            "forma": etapa.forma,
            "rotuloFavoravel": etapa.rotulo_favoravel or None,
            "rotuloDesfavoravel": etapa.rotulo_desfavoravel or None,
            # A Etapa referencia o Evento; as datas são dele e não são copiadas (FR-021).
            "scheduleEventId": None if etapa.evento_id is None else str(etapa.evento_id),
            # O barema (146, degrau 21). Lista sempre presente, vazia na Etapa sem critério.
            "criteria": _criteria(etapa),
            # O alcance (163, degrau 22): `None` é "todas as inscrições"; a forma restrita sai
            # ordenada, para o resumo não depender da ordem em que alguém marcou (T-002).
            "modalityCodes": alcance.normalizar(etapa.alcance),
        }
        # **O efeito do desfecho** (164, degrau 23). Depende do alcance e do caráter que acabaram de
        # entrar no dicionário, e por isso vem depois: explícito só na Etapa restrita e
        # eliminatória, com o vazio do rascunho virando "retira da reserva" (FR-7001); `null` em
        # toda outra Etapa, que é a grafia do acervo (research T-002).
        item.update(efeito.publicar(item, etapa.efeito_desfavoravel, etapa.efeito_da_ausencia))
        # **A regra de deliberação** (165, degrau 24): explícita só na Etapa decisória com várias
        # avaliações, e `null` nas demais (research T-002). Sem padrão: o vazio continua `null`, e
        # é a conferência que recusa a Etapa colegiada sem regra (FR-7051).
        item.update(deliberacao.publicar(item, etapa.regra_de_deliberacao))
        # **A admissão do vídeo** (166, degrau 25): sempre presente, `true` ou `false`. Quem recusa
        # a admissão fora da Etapa colegiada, sem alcance ou sem período é a conferência (FR-7103).
        item.update(admissao_do_video.publicar(etapa.admite_video))
        # **A publicação própria** (185, degrau 28): sempre presente, `true` ou `false`. Os períodos
        # não moram aqui: são os Eventos marcados com esta Etapa (D-001).
        item["ownResultPublication"] = bool(etapa.publica_resultado_proprio)
        # **A comprovação do grupo de prioridade** (204, degrau 31): sempre presente.
        item["provesPriorityGroup"] = bool(etapa.comprova_o_grupo)
        itens.append(item)
    return itens


def _sections(edital: Edital) -> list[dict]:
    """As seções do catálogo, na ordem declarada.

    A seção **gerada não carrega `content`** — declara a coleção que a origina, e o documento a
    compõe a partir dela. Persistir o texto gerado criaria dois endereços para o mesmo conteúdo e a
    possibilidade de retificar um deixando o outro desatualizado; não persistir resolve o problema e
    ainda dispensa regra nova na gramática, porque endereçar um campo que não existe já falha pelo
    erro de caminho inexistente da `004` (FR-040).
    """
    redigidas = {item.key: item.content for item in edital.secoes.all()}
    return [
        {
            "id": str(secoes.identidade(edital.id, secao.key)),
            "key": secao.key,
            "title": secao.title,
            "order": secao.order,
            "type": secao.type,
            **(
                {"source": secao.source}
                if secao.gerada
                # Ausência de linha significa **seção vazia** desde a `054` (FR-982, FR-983): o
                # catálogo não tem mais redação padrão. A chave `content` sai mesmo vazia — uma
                # forma só para o fato —, e é por ela que uma Retificação pode dar texto à seção
                # publicada vazia sem acrescentar seção, que a topologia recusa.
                else {"content": redigidas.get(secao.key, "")}
            ),
        }
        for secao in secoes.CATALOGO
    ]


def _metodo_publicado(marco):
    """O método do sorteio que este marco publica — `None` quando ele não ordena por sorteio.

    Um marco que foi de sorteio e passou a ser de pontuação **guarda** o método no rascunho, para
    que ele reapareça se a forma voltar a ser sorteio (030, FR-418), e **não o publica**. Vive numa
    função porque é decisão de uma linha que precisa ter um lugar só: repetida no serializer e no
    emissor, seriam duas respostas para a mesma pergunta.
    """
    if marco.forma_da_ordem == MarcoClassificatorio.FormaDaOrdem.POR_PONTUACAO:
        return None
    return marco.metodo_de_sorteio or None


def _sequencia_publicada(declarada):
    """A sequência como o conteúdo canônico a guarda: só as duas chaves, na forma declarada.

    Posição e regra de fim inválidas **viajam como estão**: a conferência de publicação as recusa
    nomeando o Perfil e a posição, e limpá-las aqui publicaria outra sequência sem que ninguém a
    tivesse escrito.
    """
    if not isinstance(declarada, dict):
        return None
    return {
        "positions": list(declarada.get("positions") or []),
        "endRule": declarada.get("endRule"),
    }


def edital_snapshot(edital: Edital) -> dict:
    profiles = []
    for profile in edital.perfis.prefetch_related(
        "modalidades__regra_normativa", "fatos", "marcos__criterios", "quadro_de_vagas"
    ).order_by("code"):
        modalities = []
        for modality in profile.modalidades.order_by("code"):
            rule = getattr(modality, "regra_normativa", None)
            modalities.append(
                {
                    "id": str(modality.id),
                    "code": modality.code,
                    "name": modality.name,
                    "description": modality.description,
                    "normativeRule": None
                    if rule is None
                    else {
                        "id": str(rule.id),
                        "foundation": rule.foundation,
                        "version": rule.version,
                        "percentage": None if rule.percentage is None else str(rule.percentage),
                        "calculation": rule.calculation,
                        "rounding": rule.rounding,
                        "distribution": rule.distribution,
                        "callRules": rule.call_rules,
                        "effectiveFrom": None
                        if rule.effective_from is None
                        else rule.effective_from.isoformat(),
                    },
                }
            )
        # Os fatos que este Perfil exige do candidato (D-2). Ordenados por `code` pela mesma razão
        # que as Modalidades: a ordem do snapshot não pode depender da ordem de inserção, ou dois
        # snapshots do mesmo conteúdo teriam bytes diferentes.
        declared_facts = [
            {"id": str(fato.id), "code": fato.code, "label": fato.label, "type": fato.tipo}
            for fato in sorted(profile.fatos.all(), key=lambda fato: fato.code)
        ]
        # Os marcos classificatórios deste Perfil (015, D-001). Ordenados por `code`, e os
        # critérios por `order` — que é campo publicado, e não a posição no array: a ordem **é** a
        # norma, e a Retificação a altera por identidade (FR-015).
        milestones = [
            {
                "id": str(marco.id),
                "code": marco.code,
                "name": marco.name,
                # A forma da ordem, **e a chave some quando ela não foi declarada** (030, FR-413,
                # FR-431). É a única chave do conteúdo publicado que se omite em vez de grafar a
                # ausência, e a razão é a que o degrau de elevação não resolveria: um degrau
                # escreveria `orderProduction: null` em todo Edital já publicado, mudando o
                # conteúdo e o resumo dele. A ausência da chave **é** o que o Edital anterior a
                # esta feature afirma, e os leitores derivam dela o comportamento de sempre —
                # sorteia se `drawMethod` está declarado (SC-142).
                **({"orderProduction": marco.forma_da_ordem} if marco.forma_da_ordem else {}),
                "stages": [str(etapa) for etapa in marco.etapas],
                "operation": marco.operacao,
                "normalization": marco.normalizacao,
                "rounding": marco.arredondamento,
                # `None` quando o marco não declara janela: é o que a versão 8 grafa para a
                # ausência, e é a mesma grafia que `elevar_marco` escreve em Edital anterior ao
                # degrau (018, FR-029).
                "appealWindow": marco.janela_recursal or None,
                # `None` quando o marco não declara método: é o que a versão 10 grafa para a
                # ausência, e a mesma grafia que `elevar_marco` escreve em Edital anterior ao
                # degrau (021, FR-066, D-013).
                #
                # **E `None` também quando o marco não ordena por sorteio** (030, FR-418). O
                # rascunho guarda o método que a revelação progressiva escondeu — é o que impede
                # que trocar a forma da ordem apague, em silêncio, o que já tinha sido declarado.
                # O que o rascunho guarda, porém, não se publica: publicá-lo faria o Edital
                # afirmar um sorteio que ele não faz. **A fronteira é aqui, e é só aqui**; fechar
                # só o lado do rascunho deixaria o defeito vivo, que é a lição que o assistente já
                # aprendeu uma vez.
                #
                # `""` não entra nesta recusa: é a ausência de declaração dos marcos anteriores à
                # feature, e sobre eles nada muda.
                "drawMethod": _metodo_publicado(marco),
                # `None` quando o marco não corta: é o que a versão 13 grafa para a ausência, e a
                # mesma grafia que `elevar_marco` escreve em Edital anterior ao degrau. Declarada,
                # ela sai **normalizada** — `surplusCount` sempre presente, `targetCount` nulo em
                # alvo derivado —, porque a obsolescência do corte compara esta regra congelada com
                # a da versão vigente, e duas grafias do mesmo significado acusariam diferença onde
                # não há (014, FR-193).
                "cutRule": faixa.normalizar(marco.regra_de_corte),
                # A prioridade por grupo (204, degrau 31): o grupo antes da nota. Fora do `cutRule`
                # porque governa a **ordem**, e o marco terminal, que não corta, também a declara.
                "groupPriority": bool(marco.prioridade_por_grupo),
                "tiebreakers": [
                    {
                        "id": str(criterio.id),
                        "order": criterio.ordem,
                        "type": criterio.tipo,
                        "parameters": criterio.parametros,
                        "whenMissing": criterio.quando_ausente,
                    }
                    for criterio in sorted(marco.criterios.all(), key=lambda item: item.ordem)
                ],
            }
            for marco in sorted(profile.marcos.all(), key=lambda item: item.code)
        ]
        # O quadro de vagas deste Perfil (025, D-002). Ordenado por `("ordem", "id")` pela mesma
        # razão das Modalidades e dos marcos: a ordem do snapshot não pode depender da ordem de
        # inserção, ou dois snapshots do mesmo conteúdo teriam bytes diferentes (FR-168).
        #
        # `ordem` **não** é publicada: a D-009 diz que a ordem do quadro é apresentação e não
        # norma, e publicá-la faria o quadro afirmar uma precedência entre listas que é de outra
        # feature. O que viaja é a posição no array.
        #
        # `modalityId` nulo **é** a linha geral, a da ampla concorrência — a mesma grafia que
        # `Inscricao.modality_id` e `AtoDeOrdenacao.lista_id` já praticam.
        vacancy_table = [
            {
                "id": str(linha.id),
                "modalityId": str(linha.modalidade_id) if linha.modalidade_id else None,
                "immediateVacancies": linha.vagas_imediatas,
            }
            for linha in sorted(
                profile.quadro_de_vagas.all(), key=lambda item: (item.ordem, str(item.id))
            )
        ]
        profiles.append(
            {
                "id": str(profile.id),
                "code": profile.code,
                "name": profile.name,
                "description": profile.description,
                "requirements": profile.requirements,
                "immediateVacancies": profile.immediate_vacancies,
                "reserveType": profile.reserve_type,
                # **Sempre `null`** (162, FR-6940, T-003). O número do limitado vem do corte, e o
                # rascunho salvo antes da `162` ainda pode guardar o digitado na coluna: publicá-lo
                # traria de volta a segunda fonte, e a Revisão leria o rascunho como legado. A
                # coluna fica — nada se exclui —, e a advertência da Revisão é quem a lê.
                "reserveLimit": None,
                "locality": profile.locality,
                # String sempre presente, `""` quando ausente — nunca `null`, nunca chave omitida
                # (FR-014). É a convenção do próprio objeto: `description` e `locality` acima são
                # strings, e `reserveLimit` é `null` por ser numérico. Uma terceira convenção para
                # texto faria a versão canônica admitir mais de uma forma.
                "duties": profile.duties,
                "workload": profile.workload,
                "compensation": profile.compensation,
                # Sempre vazias (227, FR-12925): ninguém as lia, e deixaram de ser gravadas. As
                # chaves ficam porque o conteúdo publicado as exige, e tirá-las pediria um degrau.
                "classificationInformation": {},
                "callInformation": {},
                "competitionModalities": modalities,
                # Qual das Modalidades acima é a ampla concorrência, e portanto corresponde à linha
                # geral do quadro em vez de exigir linha própria (014, D-014). `None` quando o
                # Perfil não declara nenhuma.
                "generalCompetitionModalityId": (
                    str(profile.modalidade_ampla_concorrencia)
                    if profile.modalidade_ampla_concorrencia
                    else None
                ),
                # A reversão declarada, ou `None` (016, D-007). Objeto, e não campo solto, pela
                # mesma razão do `cutRule`: é onde um campo novo da mesma decisão entra sem um
                # segundo degrau.
                "vacancyReversion": (
                    {"kind": profile.especie_de_reversao} if profile.especie_de_reversao else None
                ),
                # Como este Perfil comunica a convocação (019, R-007). `None` quando o Perfil não
                # declarou — e ausência **não** é padrão: a `019` recusa convocar sem declaração,
                # com `forma_de_comunicacao_nao_declarada`, em vez de escolher uma das duas.
                #
                # **Campo solto, e não objeto**, ao contrário de `vacancyReversion`: ali o objeto
                # existe porque a decisão da `016` previa parâmetros do gatilho. Aqui há um valor
                # entre dois, e um envelope com uma chave só seria forma sem conteúdo.
                "callForm": profile.forma_de_convocacao or None,
                # Como a pessoa convocada atende, e em que Evento (217, FR-12002, FR-12004). Campos
                # soltos, como a forma acima: sempre presentes, a Retificação os alcança sem ter de
                # criar objeto.
                "callAttendance": profile.atendimento_da_convocacao or None,
                "callAttendanceEventId": (
                    str(profile.evento_do_atendimento) if profile.evento_do_atendimento else None
                ),
                # A sequência de convocação (184, FR-8628), ou `None`. Objeto, pela razão de
                # `vacancyReversion`: é onde a regra de prevalência da D-007 entrará, se a decisão
                # institucional a puser no Edital, sem um segundo degrau.
                "convocationSequence": _sequencia_publicada(profile.sequencia_de_convocacao),
                "declaredFacts": declared_facts,
                "classificationMilestones": milestones,
                "vacancyTable": vacancy_table,
            }
        )
    schedule = []
    cronograma = getattr(edital, "cronograma", None)
    if cronograma:
        schedule = [
            {
                "id": str(event.id),
                "type": event.type,
                "description": event.description,
                "startAt": event.start_at.isoformat(),
                "endAt": None if event.end_at is None else event.end_at.isoformat(),
                "order": event.order,
                "status": event.status,
                # Onde o Evento acontece (021, D-008). String sempre presente, `""` quando não
                # declarado — nunca `null`, nunca chave omitida: é a convenção que `description` e
                # `locality` do Perfil já seguem, e uma segunda convenção para texto faria a versão
                # canônica admitir mais de uma forma.
                "location": event.location,
                # Qual Evento é o período de inscrições (FR-008 da 009). Booleano sempre presente,
                # dentro do Evento: o candidato precisa saber quando as inscrições abrem, e a
                # Retificação já alcança o campo por `/schedule/id=…/isRegistrationPeriod`, sem
                # nenhuma gramática nova.
                "isRegistrationPeriod": event.is_registration_period,
                # Se a linha do Evento sai na tabela do Cronograma do PDF (144, D-001). Booleano
                # sempre presente: o documento se compõe deste conteúdo, sem consultar o banco, e
                # a Retificação e o consolidado precisam reproduzi-lo. Ocultar não tira o Evento
                # daqui — ele continua no ato, e é só a tabela que deixa de imprimi-lo.
                "shownInPdf": event.shown_in_pdf,
                # O vínculo com a publicação própria de uma Etapa (185, degrau 28, D-001). Sempre
                # presente, `null` no Evento que não pertence a nenhuma: é o GPS que o estabelece,
                # e o documento e o prazo de recurso o leem daqui, sem consultar o banco.
                "stageResult": (
                    {"stageId": str(event.etapa_do_resultado_id), "role": event.papel_no_resultado}
                    if event.etapa_do_resultado_id
                    else None
                ),
            }
            for event in cronograma.eventos.all()
        ]
    return {
        "schemaVersion": SCHEMA_VERSION,
        "editalId": str(edital.id),
        "processoId": str(edital.processo_id),
        # A identificação institucional do Processo, para que o documento possa nomeá-lo sem expor
        # UUID a quem lê (FR-004). O efeito colateral é o que mais importa: com estes dois campos o
        # snapshot **basta** para compor o documento, sem consultar o banco — que é o que a
        # Constituição pede da cadeia "dados estruturados → versão homologada → PDF". O Processo já
        # vem por `select_related("processo")` em `_locked_edital`; não há consulta a mais.
        # O teto de Inscrições por candidato (D-3). Da raiz porque limita o **total** da pessoa no
        # certame; no Perfil seria redundante com `uq_inscricao_identidade_edital_perfil`.
        "maxInscricoesPorCandidato": edital.max_inscricoes_por_candidato,
        # A coincidência de CPF só produz efeitos quando o Edital a declara antes da publicação
        # (182, FR-8400 e FR-8401). `null` preserva integralmente o comportamento anterior.
        # **Sempre nula desde a `193`** (FR-9503, T-001): todo Edital segue o tratamento de CPF
        # coincidente, sem regra declarada. A chave fica porque é a forma do degrau 26, e as
        # versões anteriores que a têm continuam se reproduzindo como foram.
        "coincidentCpfRule": None,
        # A regra de validade do processo seletivo (187, FR-8902). **Sempre presente**, `null`
        # quando não estruturada — a forma da regra de CPF, e não a do `drawMethod`: com a chave
        # ausente, a Retificação não teria onde escrever, e o Edital legado não teria como
        # estruturá-la (FR-8940).
        "validity": edital.validade,
        # Se este certame exige Requerimento de Matrícula, e com que texto de veracidade (029,
        # `FR-368`). **A chave está sempre presente, e `null` significa que o Edital não exige** —
        # é a forma de `vacancyReversion` e `callForm` logo abaixo, e não a omissão: omitir faria o
        # mesmo fato ter duas formas conforme o Edital.
        #
        # **Objeto, e não dois campos soltos**, pela razão que a `016` registrou em
        # `vacancyReversion`: um campo novo da mesma decisão entra sem abrir um segundo degrau
        # canônico.
        "matriculationRequest": (
            {
                "moment": edital.requerimento_momento,
                "declarationText": edital.requerimento_declaracao,
            }
            if edital.requerimento_momento
            else None
        ),
        # Se este Edital pergunta o município e o estado do candidato (205, FR-10905). **Sempre
        # presente**, também com "não": a ausência só existe no que foi publicado antes, e é a
        # elevação que a lê como "não". Quem decide onde se pergunta é `editais/domain/residencia`.
        "requestsResidenceMunicipality": edital.solicita_municipio,
        # Onde a convocação é publicada (217, FR-12006). Sempre presentes; o endereço é `""` quando
        # o lugar é a página do GPS, ou quando nada foi declarado.
        "callVenue": edital.lugar_da_convocacao or None,
        "callVenueAddress": edital.endereco_da_convocacao,
        # O contato do Edital (238, FR-14020). Sempre presentes: `null` e `""` são "não declarado".
        "contactEmail": edital.contato_email or None,
        "contactPhone": edital.contato_telefone,
        "contactPhoneIsWhatsapp": edital.contato_whatsapp,
        "contactHours": edital.contato_horario,
        # Os grupos de prioridade (204, FR-10805), na ordem de prioridade. **Sempre presente**, e
        # vazia no Edital que não os declara: é o que dá à Retificação onde escrever.
        "priorityGroups": [
            {
                "id": str(grupo.id),
                "position": grupo.posicao,
                "name": grupo.nome,
                "definition": grupo.definicao,
            }
            for grupo in sorted(edital.grupos_de_prioridade.all(), key=lambda item: item.posicao)
        ],
        # O método do sorteio comum a este Edital (030, FR-429). **A chave some quando ele não é
        # declarado**, pela mesma razão de `orderProduction` no marco: acrescentá-la a snapshot
        # publicado mudaria o conteúdo e o resumo dele, e a ausência **é** o que todo Edital
        # anterior a esta feature afirma — cada marco dele carrega o método literal, e a resolução
        # só alcança marco sem método próprio (FR-431, SC-142).
        #
        # Da raiz, e não do Perfil: o sorteio é **um evento**, e a mesma extração semeia todas as
        # listas do certame. Sete Perfis de sorteio declaravam a mesma regra sete vezes.
        **(
            {"drawMethod": edital.metodo_de_sorteio_comum} if edital.metodo_de_sorteio_comum else {}
        ),
        "processoCode": edital.processo.institutional_code,
        "processoTitle": edital.processo.title,
        "number": edital.number,
        "year": edital.year,
        "title": edital.title,
        "description": edital.description,
        "profiles": profiles,
        "schedule": schedule,
        "documentRequirements": _document_requirements(edital),
        "stages": _stages(edital),
        "sections": _sections(edital),
        "attachments": _attachments(edital),
    }


def _attachments(edital: Edital) -> list[dict]:
    """Os Anexos do Edital, na ordem editorial declarada (020, FR-001, FR-029).

    Cada versão carrega **identidade e resumo** do artefato, e os dois têm papéis distintos:
    `artifactId` endereça os bytes, `artifactHash` prova que são os mesmos. Guardar só o resumo
    faria a resolução ficar ambígua, porque dois artefatos de conteúdo idêntico são legítimos e o
    resumo não os distingue (FR-011).

    A ordenação vem do `Meta.ordering` do modelo — `(order, id)` —, determinística por construção:
    ordem de inserção quebraria a igualdade de bytes entre dois snapshots do mesmo conteúdo.
    """
    return [
        {
            "id": str(anexo.id),
            "label": anexo.rotulo,
            "order": anexo.order,
            "artifactId": str(anexo.artefato_id),
            "artifactHash": anexo.artefato.document_hash,
        }
        for anexo in edital.anexos.select_related("artefato")
    ]


def _document_requirements(edital: Edital) -> list[dict]:
    """Os documentos que o Edital exige do candidato, na ordem declarada (FR-008 da 009).

    `profileId` e `modalityId` são anuláveis por semântica, e não por conveniência: `null` significa
    "não restringe", e é a ausência dos dois que faz o requisito valer para todo mundo. As quatro
    combinações de aplicabilidade se leem daqui, sem operador e sem expressão.
    """
    return [
        {
            "id": str(documento.id),
            "key": documento.key,
            "name": documento.name,
            "instructions": documento.instructions,
            "required": documento.required,
            "order": documento.order,
            "profileId": None if documento.perfil_id is None else str(documento.perfil_id),
            "modalityId": (
                None if documento.modalidade_id is None else str(documento.modalidade_id)
            ),
            # O Anexo que serve de modelo, ou `null` para "não fornece modelo" (020, FR-020).
            "attachmentId": None if documento.anexo_id is None else str(documento.anexo_id),
            # O recorte transversal, ou `null` para "não recorta por código" (044, FR-700).
            "modalityCode": documento.modalidade_codigo or None,
            # Quando é pedido, e o documento da inscrição que o atende (115, FR-3563, FR-3566).
            "moment": documento.momento,
            "reusesRequirementId": None
            if documento.aproveita is None
            else str(documento.aproveita),
            # A condição de exigência, ou `null` para "incondicional" (131, FR-4451, FR-4455).
            "requiredWhen": documento.condicao or None,
            # A finalidade de identificação é estruturada para permitir reaproveitamento sem
            # reinterpretar bytes depois da publicação (182, FR-8404).
            "identityEvidenceKind": documento.finalidade_de_identificacao or None,
        }
        for documento in edital.documentos_exigidos.all()
    ]


def congelar_artefatos(conteudo, *, now):
    """Torna públicos e imutáveis os artefatos que esta versão publica (020, FR-010, FR-025).

    **Na mesma transação em que a `Publicacao` nasce**, e é essa a razão de os bytes morarem em
    coluna binária: a publicação é atômica, e um `rollback` leva tudo embora junto. Com arquivo em
    disco, o congelamento aconteceria fora da transação, e conteúdo publicado poderia apontar para
    bytes que não existem — o defeito que a feature veio corrigir (R-001).

    Congelar o que já está congelado é no-op, e não erro: a mesma identidade atravessa versões, e
    uma Retificação que reverte outra republica artefato que já é público. O filtro por
    `congelado_em__isnull=True` torna a operação idempotente — e é também o que impede a trigger de
    recusar a escrita.

    **Antes de congelar, confere** (FR-026). A primeira redação só executava o `UPDATE`, e com isso
    um artefato ausente passaria em silêncio — a versão publicada citando bytes que ninguém tem — e
    um artefato alterado entre a homologação e a publicação seria publicado com o resumo antigo,
    fazendo o `ETag` mentir sobre o conteúdo entregue. As duas conferências custam uma consulta e
    um `sha256` por anexo, e é o que sustenta a cadeia `versão → identidade → resumo → bytes`
    (FR-053).
    """
    anexos = [
        anexo
        for anexo in conteudo.get("attachments") or []
        if isinstance(anexo, dict) and anexo.get("artifactId")
    ]
    if not anexos:
        return 0
    artefatos = {
        str(artefato.id): artefato
        for artefato in ArtefatoAnexo.objects.filter(
            pk__in=[anexo["artifactId"] for anexo in anexos]
        )
    }
    for anexo in anexos:
        artefato = artefatos.get(str(anexo["artifactId"]))
        if artefato is None:
            raise DomainError(
                "attachment_artifact_missing",
                f"O artefato do Anexo '{anexo.get('label', '')}' não existe.",
                422,
            )
        if hashlib.sha256(bytes(artefato.bytes)).hexdigest() != anexo.get("artifactHash"):
            raise DomainError(
                "attachment_artifact_missing",
                f"Os bytes do Anexo '{anexo.get('label', '')}' não correspondem ao resumo "
                "registrado na versão homologada.",
                422,
            )
    return ArtefatoAnexo.objects.filter(
        pk__in=[anexo["artifactId"] for anexo in anexos], congelado_em__isnull=True
    ).update(congelado_em=now)


def _locked_edital(actor, edital_id):
    try:
        edital = (
            Edital.objects.select_for_update()
            .select_related("processo")
            .get(pk=edital_id, institution_scope=actor.institution_scope)
        )
    except Edital.DoesNotExist as exc:
        raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
    ensure_processo_accepts_changes(edital.processo)
    return edital


def _consultar_antes_do_ato(actor, edital_id, *, estado, operation, idempotency_key):
    """A conferência do concurso declarado, **antes** de `command_context()` (116, FR-3632).

    A consulta é de rede, e dentro da transação seria a trava do Edital segurada enquanto a Caixa
    demora. A leitura daqui é sem trava, e por isso só serve para saber **o que consultar**: o que
    vale é o conteúdo que a transação relê sob trava, e a referência dele que não estiver aqui é
    inconclusiva (`conferencia.conferidas`). Edital alheio, em outro estado ou ato já concluído com
    esta chave não consultam nada: a transação vai recusar ou repetir, e a consulta seria carga
    sobre a Caixa sem efeito nenhum.
    """
    if conferencia.ja_concluido(actor=actor, operation=operation, key=idempotency_key):
        return {}
    edital = Edital.objects.filter(
        pk=edital_id, institution_scope=actor.institution_scope, status=estado
    ).first()
    if edital is None:
        return {}
    referencias = conferencia.referencias_a_conferir(edital_snapshot(edital))
    return conferencia.conferir(referencias) if referencias else {}


def submit_edital(*, actor, edital_id, expected_revision, idempotency_key, correlation_id):
    require_permission(actor, "edital:submeter", edital_id=edital_id)
    situacoes = _consultar_antes_do_ato(
        actor,
        edital_id,
        estado=Edital.Status.EM_ELABORACAO,
        operation=f"edital:submeter:{edital_id}",
        idempotency_key=idempotency_key,
    )
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"edital:submeter:{edital_id}",
            key=idempotency_key,
            payload={},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), [], idem.response_status
        edital = _locked_edital(actor, edital_id)
        if edital.status != Edital.Status.EM_ELABORACAO:
            raise DomainError("invalid_state", "Edital não está em elaboração.", 409)
        snapshot = edital_snapshot(edital)
        # O `now` desta transação, e não um relógio lido de novo (`028`, FR-341). É o que faz o
        # achado de cronograma vencido e o registro da revisão falarem do mesmo instante, como o
        # Princípio II exige de operações relacionadas.
        conferidas = conferencia.conferidas(
            conferencia.referencias_a_conferir(snapshot), situacoes, agora=now
        )
        findings = validate_for_publication(
            snapshot, ato=ATO_DE_PUBLICACAO, agora=now, situacoes=conferidas
        )
        # **A única regra nova da 199** (FR-10143, FR-10119): a decisão crítica que veio de um
        # modelo sem resposta impede a submissão, e não a gravação do rascunho (`Q-COMP-1`). Fora de
        # `validate_for_publication`: o contexto que ela lê é do rascunho e não do conteúdo, e a
        # conferência da publicação continua a mesma.
        findings = findings + modelos_de_etapa.achados(edital, snapshot.get("stages") or [])
        errors = blocking_findings(findings)
        if errors:
            # O ato recusado não grava trilha; o log estruturado guarda a conferência (FR-3649).
            conferencia.registrar_no_log(
                conferidas,
                dominio_da_conferencia.SUBMISSAO,
                correlation_id=correlation_id,
                desfecho="RECUSADO",
            )
            raise DomainError("blocking_findings", "; ".join(item.message for item in errors), 422)
        canonical = canonical_bytes(snapshot)
        RevisaoEdital.objects.create(
            edital=edital,
            edital_revision=edital.revision,
            content=snapshot,
            canonical_content=canonical,
            canonical_schema_version=SCHEMA_VERSION,
            content_hash=canonical_sha256(snapshot),
            prepared_by=actor.subject,
            submitted_at=now,
        )
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            status=Edital.Status.EM_REVISAO,
        )
        edital.refresh_from_db()
        edital.validation_findings = findings
        record_event(
            actor=actor,
            permission="edital:submeter",
            operation="SUBMETER",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            previous_state=Edital.Status.EM_ELABORACAO,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
            detalhe=conferencia.detalhe(conferidas, dominio_da_conferencia.SUBMISSAO),
        )
        conferencia.registrar_no_log(
            conferidas,
            dominio_da_conferencia.SUBMISSAO,
            correlation_id=correlation_id,
            desfecho="CONCLUIDO",
        )
        _finish_idempotency(idem, edital, 200)
        return edital, findings, 200


def homologate_edital(
    *, actor, edital_id, expected_revision, reason, idempotency_key, correlation_id
):
    require_permission(actor, "edital:homologar", edital_id=edital_id)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"edital:homologar:{edital_id}",
            key=idempotency_key,
            payload={"reason": reason},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), idem.response_status
        edital = _locked_edital(actor, edital_id)
        if edital.status != Edital.Status.EM_REVISAO:
            raise DomainError("invalid_state", "Edital não está em revisão.", 409)
        revisao = edital.revisoes.order_by("-submitted_at").first()
        Homologacao.objects.create(
            revisao=revisao,
            homologated_by=actor.subject,
            reason=reason,
            homologated_at=now,
        )
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            status=Edital.Status.HOMOLOGADO,
        )
        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission="edital:homologar",
            operation="HOMOLOGAR",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=Edital.Status.EM_REVISAO,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, edital, 200)
        return edital, 200


def return_edital_to_drafting(
    *, actor, edital_id, expected_revision, reason, idempotency_key, correlation_id
):
    """FR-006: antes da Publicação, a revisão devolve o Edital a Em elaboração.

    A metade da FR-006 que faltava. Sem ela, quem revisa e discorda tinha duas saídas e nenhuma
    era a certa: cancelar — que é interrupção administrativa, estado final, e queima o número no
    escopo — ou homologar o que recusa para retificar depois, publicando o defeito de propósito.

    É ato de quem homologa, como a revogação de homologação e como a devolução da Retificação,
    que exige `retificacao:homologar` pela mesma razão: devolver desfaz a revisão que alguém
    submeteu, e quem desfaz é quem recusa.

    A `RevisaoEdital` submetida **permanece** — ela é o que foi submetido, e continua verdadeira
    depois de devolvida. A próxima submissão cria outra, com o número de revisão que esta
    transição acabou de incrementar; a única unicidade em jogo, `(edital, edital_revision)`,
    nunca colide por isso.
    """
    require_permission(actor, "edital:homologar", edital_id=edital_id)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"edital:devolver:{edital_id}",
            key=idempotency_key,
            payload={"reason": reason},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), idem.response_status
        edital = _locked_edital(actor, edital_id)
        if edital.status != Edital.Status.EM_REVISAO:
            raise DomainError("invalid_state", "Edital não está em revisão.", 409)
        if not (reason or "").strip():
            raise DomainError("reason_required", "A devolução exige motivo.", 422)
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            status=Edital.Status.EM_ELABORACAO,
        )
        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission="edital:homologar",
            operation="DEVOLVER",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=Edital.Status.EM_REVISAO,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, edital, 200)
        return edital, 200


def revoke_homologation(
    *, actor, edital_id, expected_revision, reason, idempotency_key, correlation_id
):
    require_permission(actor, "edital:homologar", edital_id=edital_id)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"edital:revogar-homologacao:{edital_id}",
            key=idempotency_key,
            payload={"reason": reason},
        )
        if idem.result_id:
            return Edital.objects.get(pk=idem.result_id), idem.response_status
        edital = _locked_edital(actor, edital_id)
        if edital.status != Edital.Status.HOMOLOGADO:
            raise DomainError("invalid_state", "Edital não está homologado.", 409)
        # O contrato (`MotivoRequest`) e a tela (`exige_motivo`) já exigiam; o comando não
        # conferia, e o gatilho da `publicacoes/0012` recusaria com erro de banco (A-03).
        if not (reason or "").strip():
            raise DomainError("reason_required", "A revogação exige motivo.", 422)
        homologacao = Homologacao.objects.filter(
            revisao__edital=edital, revoked_at__isnull=True
        ).latest("homologated_at")
        homologacao.revoked_at = now
        homologacao.revoked_by = actor.subject
        homologacao.revocation_reason = reason
        homologacao.save(update_fields=["revoked_at", "revoked_by", "revocation_reason"])
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            status=Edital.Status.EM_REVISAO,
        )
        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission="edital:homologar",
            operation="REVOGAR_HOMOLOGACAO",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=Edital.Status.HOMOLOGADO,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
        )
        _finish_idempotency(idem, edital, 200)
        return edital, 200


def publish_edital(
    *, actor, edital_id, expected_revision, autoridade_id, reason, idempotency_key, correlation_id
):
    require_permission(actor, "edital:publicar", edital_id=edital_id)
    # O identificador, e não o dicionário de antes: nome, cargo e ato de nomeação saem do registro
    # de autoridades, e não de quem publica (060, FR-1125).
    payload = {"autoridade": str(autoridade_id or ""), "reason": reason}
    # **Confere de novo**, porque é outro ato, em outro instante: o concurso que estava por realizar
    # na submissão pode ter sido realizado antes da publicação (116, FR-3634).
    situacoes = _consultar_antes_do_ato(
        actor,
        edital_id,
        estado=Edital.Status.HOMOLOGADO,
        operation=f"edital:publicar:{edital_id}",
        idempotency_key=idempotency_key,
    )
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"edital:publicar:{edital_id}",
            key=idempotency_key,
            payload=payload,
        )
        if idem.result_id:
            return Publicacao.objects.get(pk=idem.result_id), idem.response_status
        edital = _locked_edital(actor, edital_id)
        if edital.status != Edital.Status.HOMOLOGADO:
            raise DomainError("invalid_state", "Edital não está homologado.", 409)
        revisao = edital.revisoes.order_by("-submitted_at").first()
        homologacao = Homologacao.objects.filter(revisao=revisao, revoked_at__isnull=True).latest(
            "homologated_at"
        )
        if revisao.prepared_by == homologacao.homologated_by == actor.subject:
            raise DomainError(
                "segregation_of_duties",
                "Uma única pessoa não pode elaborar, homologar e publicar.",
                403,
            )
        current_snapshot = edital_snapshot(edital)
        if canonical_sha256(current_snapshot) != revisao.content_hash:
            raise DomainError(
                "homologated_revision_changed", "O rascunho diverge da revisão homologada.", 409
            )
        # Conferido de novo, e contra o instante **desta** publicação: submissão e publicação são
        # atos distintos, em instantes distintos, e um período de inscrições que estava aberto na
        # submissão pode ter encerrado aqui (`028`, FR-358). É por isso que a segunda conferência
        # não é redundante com a primeira.
        conferidas = conferencia.conferidas(
            conferencia.referencias_a_conferir(current_snapshot), situacoes, agora=now
        )
        findings = validate_for_publication(
            current_snapshot, ato=ATO_DE_PUBLICACAO, agora=now, situacoes=conferidas
        )
        # **A mensagem do achado vem junto, como já vem na submissão.** Dizer apenas "o Edital
        # possui erros impeditivos" devolve a quem publica a informação de que algo está errado e
        # nenhuma de qual — e há achado cuja mensagem é a única coisa acionável que existe: o
        # período de inscrições encerrado diz **quando** encerrou, o que acontece se publicar assim
        # e em que etapa a data se corrige (`028`, UX-048). Quem publica pode não ser quem compôs,
        # e pode nunca ter aberto a Revisão.
        impeditivos = blocking_findings(findings)
        if impeditivos:
            conferencia.registrar_no_log(
                conferidas,
                dominio_da_conferencia.PUBLICACAO,
                correlation_id=correlation_id,
                desfecho="RECUSADO",
            )
            raise DomainError(
                "blocking_findings", "; ".join(item.message for item in impeditivos), 422
            )
        # A autoridade e a unidade são contexto do ato, não conteúdo publicado: chegam por
        # parâmetro porque o documento é composto **antes** de a `Publicacao` existir (`008`,
        # FR-034). A autoridade é conferida aqui, sob trava, contra a unidade do Edital e a data do
        # ato — o `now` desta transação, no fuso institucional (`054`, FR-989; `060`, FR-1126).
        ato = contexto_do_ato(edital, autoridade_id, now)
        pdf = render_edital_pdf(
            revisao.content,
            revisao.content_hash,
            unidade=ato.para_o_compositor,
            autoridade=ato.assinante,
            data_do_ato=ato.data_do_ato,
        )
        document_hash = hashlib.sha256(pdf).hexdigest()
        publication = Publicacao.objects.create(
            edital=edital,
            revisao=revisao,
            publication_order=edital.next_publication_order,
            published_at=now,
            effective_at=now,
            content_hash=revisao.content_hash,
            canonical_content=revisao.canonical_content,
            canonical_schema_version=revisao.canonical_schema_version,
            published_by=actor.subject,
            # A redação com que o documento acima foi composto (069, FR-1397): a página do ato
            # de ordenação a lê para dizer a frase que esta Publicação publicou.
            redacao_do_documento=REDACAO_VIGENTE,
            **ato.colunas,
        )
        document = DocumentoPublicado.objects.create(
            publicacao=publication,
            bytes=pdf,
            document_hash=document_hash,
        )
        congelar_artefatos(revisao.content, now=now)
        publication.document_hash = document.document_hash
        from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

        VersaoConsolidada.objects.create(
            edital=edital,
            valid_from=now,
            materialized_at=now,
            source_publication=publication,
            content=revisao.content,
            canonical_content=revisao.canonical_content,
            content_hash=revisao.content_hash,
            applied_publications=[str(publication.id)],
        )
        compare_and_swap(
            Edital.objects,
            pk=edital.pk,
            expected_revision=expected_revision,
            status=Edital.Status.PUBLICADO,
            next_publication_order=edital.next_publication_order + 1,
        )
        edital.refresh_from_db()
        record_event(
            actor=actor,
            permission="edital:publicar",
            operation="PUBLICAR",
            aggregate=edital,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=Edital.Status.HOMOLOGADO,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
            detalhe=conferencia.detalhe(conferidas, dominio_da_conferencia.PUBLICACAO),
        )
        conferencia.registrar_no_log(
            conferidas,
            dominio_da_conferencia.PUBLICACAO,
            correlation_id=correlation_id,
            desfecho="CONCLUIDO",
        )
        _ativar_o_processo_na_primeira_publicacao(
            edital.processo, actor=actor, now=now, correlation_id=correlation_id
        )
        _finish_idempotency(idem, publication, 201)
        return publication, 201


def _ativar_o_processo_na_primeira_publicacao(processo, *, actor, now, correlation_id):
    """Publicar o primeiro Edital **é** a abertura formal do certame (E2E-005).

    O estado tinha uma consequência só — ser precondição de encerrar —, e nada obrigava a abertura.
    O certame rodava inteiro em "Em elaboração", com Edital publicado e inscrições correndo, e no
    fim não podia ser encerrado sem uma ativação retroativa sobre fato consumado. O crachá mentia
    todo esse tempo.

    **O ato explícito continua existindo**, para quem abre o certame antes de publicar. O que muda
    é que ele deixa de ser a única porta: publicar o primeiro Edital passa a produzir a ativação
    como consequência, e não como ato à parte.

    **Por que não exige `processo:ativar`.** Isto não é um segundo ato praticado pela mesma pessoa,
    e sim efeito do ato que ela já estava autorizada a praticar — como a Versão Consolidada e o
    documento publicado, que nascem daqui sem permissão própria. Exigir a permissão faria quem
    publica precisar também poder ativar, o que inverteria a segregação em vez de reforçá-la.

    **Silencioso não é.** O `AtoAdministrativo` nasce com a autoria de quem publicou e com o
    motivo dizendo de onde a ativação veio, de modo que a trilha distinga a abertura declarada da
    derivada.
    """
    if processo.status != ProcessoSeletivo.Status.EM_ELABORACAO:
        return
    motivo = "Ativação derivada da publicação do primeiro Edital do Processo."
    anterior = processo.revision
    compare_and_swap(
        ProcessoSeletivo.objects,
        pk=processo.pk,
        expected_revision=anterior,
        status=ProcessoSeletivo.Status.ATIVO,
        last_changed_at=now,
    )
    processo.refresh_from_db()
    AtoAdministrativo.objects.create(
        aggregate_type="ProcessoSeletivo",
        aggregate_id=processo.pk,
        operation="ATIVAR",
        actor_subject=actor.subject,
        reason=motivo,
        occurred_at=now,
    )
    record_event(
        actor=actor,
        permission="edital:publicar",
        operation="ATIVAR",
        aggregate=processo,
        now=now,
        correlation_id=correlation_id,
        reason=motivo,
        previous_state=ProcessoSeletivo.Status.EM_ELABORACAO,
        previous_revision=anterior,
    )
