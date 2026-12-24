from contextlib import contextmanager
from uuid import NAMESPACE_URL, uuid5

PROFILE_ID = "00000000-0000-0000-0000-000000000401"
EVENT_ID = "00000000-0000-0000-0000-000000000402"


def identificador(base, seed):
    """Ids distintos por Edital: Perfil e Evento são únicos globalmente."""
    return f"00000000-0000-0000-0000-{base + seed * 10:012d}"


#: O método do sorteio do marco mínimo, inteiro — porque método pela metade não publica (021,
#: FR-013). Os valores saem dos vocabulários fechados que este sistema executa: trocar qualquer um
#: por texto inventado faz a publicação recusar, e a recusa é a certa.
DRAW_METHOD = {
    "algorithm": "IFES-SORTEIO-SHA256-v1",
    "source": "Fonte de demonstração",
    "occurrence": "5900",
    "occurrenceAt": "2020-01-01T20:00:00-03:00",
    "derivation": "a extração de sábado imediatamente anterior à data publicada",
    "normalization": {
        "rule": "DIGITOS_EM_SEQUENCIA",
        "text": "os cinco números sorteados, na ordem dos prêmios",
    },
    "substitutionRule": {
        "rule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
        "text": "não havendo extração na data, vale a extração seguinte da mesma fonte",
    },
}


def identidade_do_marco(perfil_id):
    """A identidade do marco mínimo, derivada da do Perfil.

    **Derivada, e não literal**, pela mesma razão que a linha geral do quadro é (027, T-001): o
    marco é único globalmente, e um identificador literal colide assim que dois construtores o
    escolhem — foi o que aconteceu na primeira tentativa, com um número que já pertencia a outra
    coleção deslocada por `seed`. Derivar do Perfil torna a colisão impossível sem tirar do teste
    a capacidade de reproduzir a identidade sem ler o conteúdo publicado.
    """
    return str(uuid5(NAMESPACE_URL, f"marco:{perfil_id}"))


def corte_que_nao_governa(alvo=1):
    """A regra de corte que não governa Etapa alguma — a que não mexe em participação.

    **Por que as fixtures de marco a declaram** (046, `FR-752`): Perfil em que nenhum marco corta
    não é mais publicado, porque ninguém dele pode ser convocado. Esta é a declaração que torna o
    Perfil publicável **sem mudar quem participa de nada**: `faixa.etapa_governada` devolve `None`,
    e sem corte emitido o conjunto de participantes é o de antes (014, `FR-214`). É também a forma
    do 69/2026, o Edital mais simples da amostra.
    """
    return {
        "targetKind": "FIXED",
        "targetCount": alvo,
        "surplusCount": 0,
        "tieOutcome": "STRICT",
        "governedStage": "NONE",
        "continuation": "NONE",
    }


# As duas respostas que um marco pode publicar sobre o recurso (209, FR-11300). Não há terceira:
# o marco que cala deixou de ser publicável, e a fixture que o publicava quebrava em bloco.
NAO_CABE_RECURSO = {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}


def cabe_recurso(dias=5):
    return {"admits": True, "durationDays": dias, "unit": "DIAS_CORRIDOS"}


# O marco que não responde: o que a publicação recusa desde a `209`. Só existe para montar o Edital
# que o ambiente de homologação publicou antes dela — sempre dentro de `publicando_em_silencio`.
SEM_RESPOSTA = "sem resposta sobre o recurso"


# Quantos `publicando_em_silencio` estão abertos: o contexto se aninha — o corpus publica e
# retifica dentro dele.
_EM_SILENCIO = [0]


@contextmanager
def publicando_em_silencio():
    """Tira do caminho a recusa do marco que cala (209, FR-11310), como o acervo a encontrou.

    É a técnica de `tests/fixtures/legado.py`: a regra não existia quando aquele Edital foi
    publicado, e o que se quer provar é como o conteúdo dele é **lido** hoje (FR-11320). Aqui
    dentro, `com_o_recurso_respondido` também não responde por ninguém.
    """
    from unittest import mock

    validacao = "processo_seletivo.editais.domain.validation."
    _EM_SILENCIO[0] += 1
    try:
        with (
            mock.patch(f"{validacao}_coerencia_da_janela_recursal", return_value=[]),
            # As duas perguntas da `217` também não existiam: o acervo cala sobre onde publica e
            # sobre como se atende, e é assim que se lê (FR-12024).
            mock.patch(f"{validacao}_onde_a_convocacao_e_publicada", return_value=[]),
            mock.patch(f"{validacao}_como_a_pessoa_convocada_atende", return_value=[]),
        ):
            yield
    finally:
        _EM_SILENCIO[0] -= 1


def com_o_recurso_respondido(rascunho):
    """O rascunho com "não cabe" em todo marco que **não traz a chave** (209, FR-11310).

    **É a correção de uma causa só.** Dezenas de testes montam o marco à mão, sem `appealWindow`,
    porque o que exercitam é outra coisa — o corte, o desempate, o sorteio —, e todos quebraram no
    dia em que a publicação passou a recusar o marco que cala. Quem leva o rascunho à publicação
    (`levar_a_publicacao`) chama isto.

    **A chave presente não é tocada**, nem quando vale `None`: o teste que escreve o silêncio de
    propósito quer a recusa, e a recebe. Dentro de `publicando_em_silencio`, nada é respondido.
    """
    if _EM_SILENCIO[0]:
        return rascunho
    for perfil in rascunho.get("profiles") or []:
        for marco in (isinstance(perfil, dict) and perfil.get("classificationMilestones")) or []:
            if isinstance(marco, dict):
                marco.setdefault("appealWindow", dict(NAO_CABE_RECURSO))
    return rascunho


@contextmanager
def de_antes_da_pergunta_do_atendimento(rascunho=None):
    """Publica o Edital que **não traz a chave** como o de antes da `217` (FR-12010, FR-12011).

    A mesma razão de `com_o_recurso_respondido`, com outra saída: dezenas de testes publicam um
    Perfil que convoca para provar outra coisa, e nenhuma resposta serviria a todos — declarar *nada
    a fazer* ou *pelo GPS* mudaria a convocação que eles leem. O silêncio é o que o acervo diz, e o
    comportamento dele continua sendo o de sempre (FR-12022, FR-12024).

    **Só a falta é perdoada.** A contradição continua recusada, e a chave presente, ainda que com
    `None`, é do teste que quer a recusa.
    """
    from unittest import mock

    from processo_seletivo.editais.domain import validation

    declara = rascunho is not None and (
        "callVenue" in rascunho
        or any("callAttendance" in p for p in rascunho.get("profiles") or [] if isinstance(p, dict))
    )
    if declara or _EM_SILENCIO[0]:
        yield
        return
    faltas = {"profile_cuts_without_call_attendance", "call_venue_missing"}

    def sem_a_falta(original):
        return lambda *args, **kwargs: [
            achado for achado in original(*args, **kwargs) if achado.code not in faltas
        ]

    with (
        mock.patch.object(
            validation,
            "_onde_a_convocacao_e_publicada",
            sem_a_falta(validation._onde_a_convocacao_e_publicada),
        ),
        mock.patch.object(
            validation,
            "_como_a_pessoa_convocada_atende",
            sem_a_falta(validation._como_a_pessoa_convocada_atende),
        ),
    ):
        yield


def marco_minimo(identidade, *, codigo="M1", nome="Sorteio público"):
    """O marco que torna um Perfil **publicável**, e o mínimo que a `032` exige dele.

    Três decisões, e cada uma responde a um requisito:

    **Existe** — `FR-457` recusa a publicação de Edital em que algum Perfil não declare marco
    algum, porque sem marco ninguém é classificado por aquele Perfil. Era assim que a auditoria de
    16/09/2026 publicava um Edital inútil sem que nada acusasse.

    **Ordena por sorteio, e por isso não enumera Etapa** — marco que ordena pela pontuação precisa
    de Etapa, e exigi-la faria toda fixture mínima do repositório publicar um Cronograma de
    avaliação que ela não tem. A `030` fixou que sortear sem Etapa é legítimo (`FR-432`).

    **Publica o método inteiro** — `FR-467` recusa quem sorteia e não publica método, e a `021` já
    recusava o método pela metade. Os valores saem dos vocabulários fechados que este sistema
    executa; texto inventado faz a publicação recusar, e a recusa é a certa.

    **E declara que o corte não governa Etapa alguma** (`FR-224` da `014`) — que é a forma do
    69/2026, o Edital mais simples e mais comum da amostra: sorteia, publica, convoca e manda
    comparecer, sem análise documental entre a ordem e a chamada. A ausência da regra é estado
    legítimo e recebe aviso na publicação (`FR-461`); declará-la não silencia o aviso, apenas faz
    com que ele não tenha o que dizer sobre este marco.
    """
    return {
        "id": identidade,
        "code": codigo,
        "name": nome,
        "orderProduction": "POR_SORTEIO",
        "stages": [],
        "operation": "SOMA_PONDERADA",
        "normalization": "NENHUMA",
        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
        "tiebreakers": [],
        "drawMethod": dict(DRAW_METHOD),
        "cutRule": corte_que_nao_governa(),
        # **Responde que não cabe** (209, FR-11310): é a resposta que não muda mais nada — sem
        # prazo a esperar antes do definitivo, sem ação no portal. Quem testa o recurso declara
        # `cabe_recurso()` no próprio cenário.
        "appealWindow": dict(NAO_CABE_RECURSO),
    }


def complete_draft(seed=0):
    """O Edital mínimo **publicável**, e a palavra que carrega peso aqui é a segunda.

    **Ele ganhou um marco na `032`, e o marco não é enfeite de fixture.** A `FR-457` passou a
    recusar a publicação de Edital em que algum Perfil não declare marco classificatório algum —
    porque sem marco ninguém é classificado por aquele Perfil, e foi assim que a auditoria de
    16/09/2026 publicou um Edital inútil sem que nada acusasse. Um rascunho sem marco continua
    sendo gravado; o que deixou de existir é o Edital **publicado** sem marco.

    **Por sorteio, e não por pontuação**, e a escolha é a que mantém este rascunho mínimo. Marco
    que ordena pela pontuação precisa enumerar Etapa — sem Etapa não há pontuação a combinar —, e
    exigi-la aqui obrigaria o rascunho mais simples do repositório a publicar um Cronograma de
    avaliação que ele não tem. A `030` fixou que um marco pode sortear sem enumerar Etapa alguma
    (`FR-432`), e a `032` exige apenas que quem sorteia publique o método (`FR-467`) — que é o que
    `DRAW_METHOD` declara, inteiro.
    """
    return {
        "profiles": [
            {
                "id": identificador(401, seed),
                "code": "P1",
                "name": "Perfil",
                "immediateVacancies": 1,
                "reserveType": "NONE",
                "competitionModalities": [],
                "classificationMilestones": [
                    marco_minimo(identidade_do_marco(identificador(401, seed)))
                ],
                # **O marco corta, e quem corta declara como convoca** (051, FR-943): sem a forma,
                # a convocação deste Perfil seria recusada depois de publicado, e desde a `051` a
                # publicação recusa antes. Por publicação porque é a forma que não pede endereço de
                # ninguém — a fixture mínima não tem candidato a quem mandar mensagem.
                "callForm": "PUBLICATION",
            }
        ],
        "schedule": [
            {
                "id": identificador(402, seed),
                "type": "INSCRICAO",
                "description": "Inscrições",
                "startAt": "2026-09-01T09:00:00-03:00",
                "order": 1,
            }
        ],
    }


def actor_headers(
    subject, permissions, *, if_match=None, key="publication-key-0001", escopo="cefor"
):
    headers = {
        "HTTP_AUTHORIZATION": f"Bearer {subject}|{escopo}|{','.join(permissions)}",
        "HTTP_IDEMPOTENCY_KEY": key,
        "HTTP_X_CORRELATION_ID": f"correlation-{subject}",
    }
    if if_match is not None:
        headers["HTTP_IF_MATCH"] = f'"{if_match}"'
    return headers


def caminho_perfil(campo="", seed=0):
    """Caminho por chave do Perfil de `complete_draft`, na forma que a gramática admite.

    Os testes conheciam `/profiles/0`. O índice deixou de ser forma admitida onde há chave, e
    concentrar a construção aqui evita que cada arquivo repita a montagem do seletor.
    """
    caminho = f"/profiles/id={identificador(401, seed)}"
    return f"{caminho}/{campo}" if campo else caminho


def caminho_linha_geral(campo="", seed=0):
    """Caminho da linha geral do quadro do Perfil de `complete_draft`.

    A identidade é reproduzível sem ler o conteúdo publicado porque a linha derivada nasce de um
    `uuid5` sobre a identidade do Perfil (027, T-001) — que é o mesmo recurso que torna a gravação
    idempotente para quem grava por API.
    """
    from processo_seletivo.editais.domain.perfis import identidade_da_linha_geral

    linha = identidade_da_linha_geral(identificador(401, seed))
    caminho = f"{caminho_perfil(seed=seed)}/vacancyTable/id={linha}"
    return f"{caminho}/{campo}" if campo else caminho


def mudanca_de_vagas(novo_total, *, seed=0):
    """As **duas** operações que alterar as vagas imediatas exige (027, FR-335).

    Num Perfil sem lista reservada o total e a linha da ampla concorrência são o mesmo número, e
    mover um sem o outro publicaria um quadro que não fecha — a conferência recusa dizendo os dois.
    Os testes que usam "mudar as vagas" como retificação genérica passam por aqui em vez de repetir
    o par, e quem lê vê de uma vez que é um ato só.
    """
    return [
        {
            "targetPath": caminho_perfil("immediateVacancies", seed),
            "operation": "REPLACE",
            "newValue": novo_total,
        },
        {
            "targetPath": caminho_linha_geral("immediateVacancies", seed),
            "operation": "REPLACE",
            "newValue": novo_total,
        },
    ]


def caminho_evento(campo="", seed=0):
    caminho = f"/schedule/id={identificador(402, seed)}"
    return f"{caminho}/{campo}" if campo else caminho
