"""O incremento da `012` não pode tornar irretificável o que já estava publicado (D-002, T-001).

Oito cenários e três contraprovas. Os oito exigem que a Retificação atravesse; as três exigem que
ela seja recusada — e são elas que impedem a equivalência de grafias de virar buraco (T-017).

**Em todos**, o `content_hash` de tudo o que já estava publicado permanece idêntico: a elevação é
leitura, e o que ela produz vai para uma Versão Consolidada nova, que é artefato novo.
"""

import pytest

from processo_seletivo.publicacoes.domain.elevacao import elevar_etapa
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from tests.fixtures.edital import actor_headers
from tests.fixtures.legado import (
    hashes_publicados,
    publicar_na_versao_anterior,
    rebaixar,
)
from tests.fixtures.publicacao import (
    create_retification,
    publish_retification,
    try_publish_retification,
)
from tests.fixtures.snapshot import ETAPA, rascunho_com_etapas

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

TITULO = [{"targetPath": "/title", "operation": "REPLACE", "newValue": "Edital retificado"}]


@pytest.fixture
def legado(api_client, manager_headers, process_payload):
    return publicar_na_versao_anterior(
        api_client, manager_headers, process_payload, draft=rascunho_com_etapas()
    )


def vigente(edital):
    return VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")


def etapa_nova(identificador, **extra):
    return {
        "id": identificador,
        "name": "Entrevista",
        "order": 3,
        "weight": None,
        "eliminatory": False,
        "classificatory": True,
        "minimumScore": None,
        "scheduleEventId": None,
        **extra,
    }


def assert_publicado_permanece(antes):
    """Publicar acrescenta linha; o que já existia não pode mudar de hash."""
    depois = hashes_publicados()
    for grupo in ("publicacoes", "versoes"):
        for identificador, hash_anterior in antes[grupo].items():
            assert depois[grupo][identificador] == hash_anterior, (grupo, identificador)


def assert_versao_vigente_e_bem_formada(edital):
    conteudo = vigente(edital).content
    assert conteudo["schemaVersion"] == SCHEMA_VERSION
    for etapa in conteudo["stages"]:
        assert "evaluationsPerRegistration" in etapa, etapa["name"]
        assert "maximumScore" in etapa, etapa["name"]


# --------------------------------------------------------------------- histórico misto


def test_1_edital_sem_retificacao_e_retificado_pela_primeira_vez(api_client, legado):
    antes = hashes_publicados()

    publish_retification(api_client, create_retification(api_client, legado, TITULO), suffix="a")

    assert_versao_vigente_e_bem_formada(legado)
    assert_publicado_permanece(antes)


def test_2_ato_anterior_que_acrescentou_etapa_e_reaplicado_na_forma_nova(api_client, legado):
    """O caso que trava a materialização quando o ato não é elevado.

    `newValue` guarda a Etapa como ela era; reaplicá-la sem elevar reintroduz forma antiga, e a
    publicação inteira falha por campo obrigatório ausente.
    """
    acrescimo = [
        {
            "targetPath": "/stages/-",
            "operation": "ADD",
            "newValue": etapa_nova("00000000-0000-0000-0000-0000000005a1"),
        }
    ]
    publish_retification(
        api_client, create_retification(api_client, legado, acrescimo, suffix="a"), suffix="a"
    )

    publish_retification(
        api_client, create_retification(api_client, legado, TITULO, suffix="b"), suffix="b"
    )

    assert_versao_vigente_e_bem_formada(legado)
    assert len(vigente(legado).content["stages"]) == 3


def test_3_ato_anterior_que_substituiu_etapa_inteira(api_client, legado):
    substituicao = [
        {
            "targetPath": f"/stages/id={ETAPA['A']}",
            "operation": "REPLACE",
            # A ordem é a publicada: ela é estrutural, e desde a `225` o objeto inteiro não a troca
            # (FR-12732).
            "newValue": etapa_nova(ETAPA["A"], name="Prova didática revista", order=1),
        }
    ]
    publish_retification(
        api_client, create_retification(api_client, legado, substituicao, suffix="a"), suffix="a"
    )

    publish_retification(
        api_client, create_retification(api_client, legado, TITULO, suffix="b"), suffix="b"
    )

    assert_versao_vigente_e_bem_formada(legado)


def test_4_ato_anterior_que_substituiu_um_campo_nao_e_corrompido(api_client, legado):
    """A prova de que a elevação é path-aware: escalar atravessa intacto."""
    campo = [
        {
            "targetPath": f"/stages/id={ETAPA['A']}/minimumScore",
            "operation": "REPLACE",
            "newValue": "8.0000",
        }
    ]
    publish_retification(api_client, create_retification(api_client, legado, campo), suffix="a")

    assert_versao_vigente_e_bem_formada(legado)
    etapa = next(e for e in vigente(legado).content["stages"] if e["id"] == ETAPA["A"])
    assert etapa["minimumScore"] == "8.0000"


# --------------------------------------------------------- Retificação atravessando o deploy


def test_5_retificacao_em_elaboracao_atravessa_o_incremento(api_client, legado):
    """Elaborada antes, publicada depois: é o que o `ADD` sem precondição tornava perigoso."""
    acrescimo = [
        {
            "targetPath": "/stages/-",
            "operation": "ADD",
            "newValue": etapa_nova("00000000-0000-0000-0000-0000000005b1"),
        }
    ]
    retificacao = create_retification(api_client, legado, acrescimo)

    publish_retification(api_client, retificacao, suffix="a")

    assert_versao_vigente_e_bem_formada(legado)


def test_6_retificacao_homologada_atravessa_o_incremento(api_client, legado):
    """A que mais dói se falhar: homologada não se reelabora sem devolver."""
    acrescimo = [
        {
            "targetPath": "/stages/-",
            "operation": "ADD",
            "newValue": etapa_nova("00000000-0000-0000-0000-0000000005c1"),
        }
    ]
    resposta = try_publish_retification(
        api_client, create_retification(api_client, legado, acrescimo), suffix="a"
    )

    assert resposta.status_code == 201, resposta.content
    assert_versao_vigente_e_bem_formada(legado)


def test_7_retificacao_criada_depois_sobre_base_anterior(api_client, legado):
    publish_retification(api_client, create_retification(api_client, legado, TITULO), suffix="a")

    assert_versao_vigente_e_bem_formada(legado)


def test_8_o_hash_declarado_vale_nas_duas_grafias(api_client, legado):
    """`expectedPreviousHash` é o hash do conteúdo que o autor encontrou — e há dois lugares
    onde encontrá-lo: a projeção elevada, que a autoria compõe, e o literal, que a consulta
    pública serve. As duas denotam a mesma norma, e as duas passam (T-017)."""
    base = vigente(legado)
    etapa_literal = next(e for e in base.content["stages"] if e["id"] == ETAPA["A"])
    # A grafia elevada vem da própria elevação, e não de uma cópia literal das chaves que ela
    # escreve: com dois degraus a cópia já ficou desatualizada uma vez, e ficaria de novo no
    # terceiro. O que o teste afirma é que a projeção que a autoria compõe passa na conferência.
    etapa_elevada = elevar_etapa(etapa_literal)

    for indice, grafia in enumerate((etapa_literal, etapa_elevada)):
        atual = next(e for e in vigente(legado).content["stages"] if e["id"] == ETAPA["A"])
        declarada = {**grafia, "name": atual["name"]}
        alteracao = [
            {
                "targetPath": f"/stages/id={ETAPA['A']}",
                "operation": "REPLACE",
                "newValue": {**atual, "name": f"Prova didática {indice}"},
                "expectedPreviousHash": canonical_sha256(declarada),
            }
        ]
        retificacao = create_retification(
            api_client, legado, alteracao, suffix=f"h{indice}", base=vigente(legado)
        )
        publish_retification(api_client, retificacao, suffix=f"h{indice}")

    assert_versao_vigente_e_bem_formada(legado)


# ------------------------------------------------------------------------- contraprovas


@pytest.mark.parametrize(
    ("declarado", "caso"),
    [
        ({"maximumScore": "100.0000"}, "maxima declarada"),
        ({"evaluationsPerRegistration": 2}, "quantidade declarada"),
    ],
)
def test_9_e_10_a_grafia_literal_deixa_de_valer_quando_a_norma_muda(
    api_client, legado, declarado, caso
):
    """A condição de T-017, e a razão dela.

    Remover os campos novos e comparar devolveria a grafia antiga **mesmo depois** de uma
    Retificação ter declarado a máxima — o hash velho passaria, e a precondição teria aprovado um
    ato escrito contra conteúdo que já não existe.
    """
    base = vigente(legado)
    etapa_literal = next(e for e in base.content["stages"] if e["id"] == ETAPA["A"])
    declaracao = [
        {
            "targetPath": f"/stages/id={ETAPA['A']}",
            "operation": "REPLACE",
            "newValue": {**etapa_literal, **declarado},
        }
    ]
    publish_retification(
        api_client, create_retification(api_client, legado, declaracao), suffix="a"
    )

    resposta = api_client.post(
        f"/api/v1/admin/editais/{legado.id}/retificacoes",
        {
            "baseSnapshotId": str(vigente(legado).id),
            "justification": "Sobre conteúdo que já não existe",
            "changes": [
                {
                    "targetPath": f"/stages/id={ETAPA['A']}",
                    "operation": "REPLACE",
                    "newValue": {**etapa_literal, "name": "Outro nome"},
                    "expectedPreviousHash": canonical_sha256(etapa_literal),
                }
            ],
        },
        format="json",
        **_retificador(),
    )

    assert resposta.status_code == 409, resposta.content
    assert resposta.json()["code"] == "expected_hash_mismatch"


def test_11_alteracao_de_campo_que_ja_existia_continua_recusada(api_client, legado):
    """A regra de sempre, inteira: hash de conteúdo realmente diferente não passa."""
    resposta = api_client.post(
        f"/api/v1/admin/editais/{legado.id}/retificacoes",
        {
            "baseSnapshotId": str(vigente(legado).id),
            "justification": "Precondição obsoleta",
            "changes": [
                {
                    "targetPath": f"/stages/id={ETAPA['A']}/minimumScore",
                    "operation": "REPLACE",
                    "newValue": "9.0000",
                    "expectedPreviousHash": canonical_sha256("outro valor"),
                }
            ],
        },
        format="json",
        **_retificador(),
    )

    assert resposta.status_code == 409, resposta.content
    assert resposta.json()["code"] == "expected_hash_mismatch"


def _retificador():
    from tests.fixtures.edital import actor_headers

    return actor_headers("retificador", ["retificacao:elaborar"], key="retificacao-z-0001")


def test_a_publicacao_original_permanece_byte_a_byte(api_client, legado):
    """A promessa central de D-002: elevar é leitura, e não reescreve o que foi publicado."""
    antes = hashes_publicados()
    original = legado.publicacoes.get()

    publish_retification(
        api_client, create_retification(api_client, legado, TITULO, suffix="a"), suffix="a"
    )

    assert_publicado_permanece(antes)
    original.refresh_from_db()
    assert original.canonical_schema_version == 4
    assert original.content_hash == antes["publicacoes"][original.id]
    assert rebaixar(original.revisao.content)["schemaVersion"] == 4


# ------------------------- o segundo degrau, e o que ele não pode quebrar (D-008, TR-001)


def test_9_o_edital_v5_retificado_nasce_na_6_com_a_forma_escrita(api_client, legado):
    """Jornada 5: nenhum Edital fica irretificável por evolução de esquema (D-002, FR-098)."""
    publish_retification(api_client, create_retification(api_client, legado, TITULO), suffix="v6")

    consolidada = vigente(legado)
    assert consolidada.content["schemaVersion"] == SCHEMA_VERSION
    assert {etapa["forma"] for etapa in consolidada.content["stages"]} == {"PONTUADA"}
    assert all(etapa["rotuloFavoravel"] is None for etapa in consolidada.content["stages"])


def test_10_a_publicacao_original_continua_intacta_depois_do_salto(api_client, legado):
    """Elevar é leitura: a Publicação original permanece byte a byte o que foi publicado."""
    from processo_seletivo.publicacoes.models import Publicacao

    original = Publicacao.objects.filter(edital=legado).earliest("published_at")
    antes = original.content_hash
    publish_retification(api_client, create_retification(api_client, legado, TITULO), suffix="v6b")

    original.refresh_from_db()
    assert original.content_hash == antes


def test_11_retificar_a_forma_para_decisoria_exige_os_rotulos(api_client, legado):
    """Jornada 6: trocar a forma é Retificação como as demais, e a coerência é cobrada."""
    atual = next(e for e in vigente(legado).content["stages"] if e["id"] == ETAPA["A"])
    sem_rotulo = [
        {
            "targetPath": f"/stages/id={ETAPA['A']}",
            "operation": "REPLACE",
            "newValue": {**elevar_etapa(atual), "forma": "DECISORIA"},
            "expectedPreviousHash": canonical_sha256(elevar_etapa(atual)),
        }
    ]
    # A recusa vem já na **elaboração**: o ato é projetado sobre o conteúdo vigente e a coerência
    # entre campos é verificada ali, antes de existir Retificação alguma para publicar.
    base = vigente(legado)
    recusada = api_client.post(
        f"/api/v1/admin/editais/{legado.id}/retificacoes",
        {
            "baseSnapshotId": str(base.id),
            "justification": "Retificação d1",
            "changes": sem_rotulo,
        },
        format="json",
        **actor_headers("retificador", ["retificacao:elaborar"], key="retificacao-d1-0001"),
    )

    assert recusada.status_code == 422, recusada.content
    assert b"decis" in recusada.content.lower()


def test_12_a_publicacao_original_continua_servindo_o_conteudo_literal(legado):
    """Elevar no caminho público faria a tela mostrar o que o `content_hash` não cobre (T-002).

    A elevação existe para que o Edital antigo continue **retificável**, e mora no fluxo de
    Retificação. Aqui está a recíproca: o que a Publicação guarda é o literal, sem as chaves que a
    revisão acrescentou, e é ele que o hash prova. Sem esta guarda, a compatibilidade vazaria para
    a leitura e a verificação de integridade da 005 passaria a comparar coisas diferentes.
    """
    import hashlib
    import json

    from processo_seletivo.publicacoes.models import Publicacao

    original = Publicacao.objects.filter(edital=legado).earliest("published_at")
    literal = json.loads(bytes(original.canonical_content).decode("utf-8"))

    assert original.canonical_schema_version == 4
    assert literal["schemaVersion"] == 4
    for etapa in literal["stages"]:
        assert "forma" not in etapa and "evaluationsPerRegistration" not in etapa
    # E os bytes continuam sendo o que o hash prova: elevar não passou por aqui.
    assert original.content_hash == hashlib.sha256(bytes(original.canonical_content)).hexdigest()


# ----------------------------------------------------------------- o degrau da `015` (6 → 7)


@pytest.fixture
def legado_v6(api_client, manager_headers, process_payload):
    """Um Edital publicado na versão 6: com a forma da Etapa completa, e sem nada da `015`."""
    return publicar_na_versao_anterior(
        api_client, manager_headers, process_payload, draft=rascunho_com_etapas(), versao=6
    )


def test_edital_publicado_na_versao_6_continua_retificavel(api_client, legado_v6):
    """O que a elevação da `015` existe para impedir, e o maior risco da feature.

    O degrau 7 é o primeiro que precisa descer abaixo de `/stages`: marco e fatos declarados são
    coleções **dentro do Perfil**, e o teto é campo da **raiz**. Enquanto `elevar()` só soubesse
    reescrever as Etapas, todo conteúdo v6 publicado ficaria travado em
    `_assert_versao_canonica` — e deixar de ser retificável por evolução de esquema é consequência
    de produto, não detalhe de implantação (015, T-008).
    """
    antes = hashes_publicados()

    publish_retification(
        api_client, create_retification(api_client, legado_v6, TITULO), suffix="v7"
    )

    conteudo = vigente(legado_v6).content
    assert conteudo["schemaVersion"] == SCHEMA_VERSION
    assert_publicado_permanece(antes)


def test_a_versao_nova_nasce_com_as_tres_formas_da_leva(api_client, legado_v6):
    """As três mudanças sobem juntas: sem isso, existiriam snapshots v7 com e sem cada uma."""
    publish_retification(
        api_client, create_retification(api_client, legado_v6, TITULO), suffix="v7"
    )

    conteudo = vigente(legado_v6).content
    assert conteudo["maxInscricoesPorCandidato"] is None
    assert conteudo["profiles"], "o Edital de teste precisa ter Perfil para a asserção valer"
    for perfil in conteudo["profiles"]:
        assert perfil["classificationMilestones"] == [], perfil["code"]
        assert perfil["declaredFacts"] == [], perfil["code"]


def test_a_publicacao_na_versao_6_continua_servindo_o_conteudo_literal(legado_v6):
    """A elevação é leitura. O que foi publicado permanece como foi, e o hash prova."""
    publicacao = legado_v6.publicacoes.latest("published_at")
    literal = canonical_sha256(
        VersaoConsolidada.objects.filter(edital=legado_v6).earliest("materialized_at").content
    )

    assert publicacao.canonical_schema_version == 6
    assert publicacao.content_hash == literal


# --- A `032` não acrescenta degrau, e o acervo não se mexe (FR-469, SC-161) --------------------
#
# **O risco que `FR-469` cobre não é o renderizador.** Documento publicado não se regenera: ele é
# composto no ato da publicação e guardado, e mudar `pdf._marcos` não alcança documento algum que
# já exista. O risco real é outro, e é o que este bloco trava: **um degrau de elevação
# acrescentado por engano** reescreveria o conteúdo do acervo — e aí sim conteúdo e resumo mudam,
# em toda versão consolidada, de uma vez.
#
# A `030` passou por esta mesma porta e não acrescentou degrau nenhum. A `032` também não deve: ela
# **lê** `orderProduction` e `drawMethod`, que já estão publicados, e não escreve chave alguma.


#: O censo dos degraus no dia em que a `032` começou — 18/09/2026. Literal, e não derivado: uma
#: contagem lida do próprio módulo acompanharia em silêncio o degrau que ela existe para acusar,
#: que é o mesmo defeito que `CHAVES_DO_MARCO_ANTES_DA_FEATURE` registra em
#: `tests/unit/editais/test_forma_da_ordem.py`.
#:
#: **Muda com a `044`, de propósito**, e a spec dela diz o que o acervo passa a afirmar (R-002): o
#: degrau 17 escreve `modalityCode: null` em todo Documento Exigido — "não recorta pelo código da
#: Modalidade" —, que é verdade sobre todo documento publicado antes, porque a capacidade não
#: existia. A elevação só roda no fluxo de Retificação; o literal publicado não muda (FR-725).
#:
#: **E muda com a `115`, também de propósito**: o degrau 18 escreve `moment: "AT_ENROLLMENT"` e
#: `reusesRequirementId: null` em todo Documento Exigido — "pedido na inscrição, sem aproveitar
#: outro" —, que é verdade sobre todo documento publicado antes: a convocação não pedia documento.
#:
#: **E muda com a `131`, também de propósito**: o degrau 19 escreve `requiredWhen: null` em todo
#: Documento Exigido — "incondicional" —, que é verdade sobre todo documento publicado antes: a
#: condição de exigência não existia (131, FR-4455, FR-4477).
#:
#: **E muda com a `144`, também de propósito**: o degrau 20 escreve `shownInPdf: true` em todo
#: Evento do Cronograma — "sai na tabela do PDF" —, que é verdade sobre todo Edital publicado antes:
#: a tabela imprimia todos os Eventos (144, D-001, FR-5105).
#:
#: **E muda com a `146`, também de propósito**: o degrau 21 escreve `criteria: []` em toda Etapa —
#: "nenhum critério publicado" —, que é verdade sobre todo Edital publicado antes: a comissão somava
#: o barema fora do sistema, e nenhuma Etapa ganha critério por elevação (146, D-001, FR-5208).
#:
#: **E muda com a `163`, também de propósito**: o degrau 22 escreve `modalityCodes: null` em toda
#: Etapa — "todas as inscrições" —, que é verdade sobre todo Edital publicado antes: toda Etapa
#: alcançava todas, e nenhuma ganha alcance restrito por elevação (163, D-002, FR-6966).
#:
#: **E muda com a `164`, também de propósito**: o degrau 23 escreve `unfavorableOutcomeEffect: null`
#: e `absenceEffect: null` em toda Etapa — "sem efeito declarado" —, que é verdade sobre todo Edital
#: publicado antes; e o nulo na Etapa restrita e eliminatória se lê "elimina", que é o que ela
#: produzia (164, D-002, FR-7005).
#:
#: **E muda com a `166`, pela mesma razão**: o degrau 25 escreve `videoOption: false` em toda Etapa,
#: que é verdade sobre todo Edital publicado antes — nenhum admitia o vídeo (166, D-001, FR-7102).
#:
#: **E muda com a `165`, também de propósito**: o degrau 24 escreve `deliberationRule: null` em toda
#: Etapa — "sem regra" —, que é verdade sobre todo Edital publicado antes; e a Etapa colegiada dele
#: continua impedida na consolidação, como era (165, D-002, FR-7054).
#:
#: **E muda com a `182`, também de propósito**: o degrau 26 declara a ausência da regra de CPF
#: coincidente na raiz e da finalidade de evidência nos Documentos Exigidos. Isso preserva a
#: semântica do acervo, que não tinha essa capacidade publicada.
#:
#: **E muda com a `184`, também de propósito**: o degrau 27 declara a ausência da sequência de
#: convocação em cada Perfil, que é verdade sobre todo Edital publicado antes dela.
#:
#: **E muda com a `185`, também de propósito**: o degrau 28 escreve `ownResultPublication: false` em
#: toda Etapa e `stageResult: null` em todo Evento — o resultado da Etapa saía pelo marco, e nenhum
#: Evento pertencia à publicação própria —, que é verdade sobre todo Edital publicado antes dela
#: (185, FR-8714, D-005).
#:
#: **E muda com a `187`, também de propósito**: o degrau 29 escreve `validity: null` na raiz — "não
#: estruturada" —, que é verdade sobre todo Edital publicado antes dela: a validade dele está,
#: quando está, no texto da seção (187, FR-8903).
#:
#: **E muda com a `205`, também de propósito**: o degrau 30 escreve a ausência da pergunta sobre o
#: município na raiz, que é verdade sobre todo Edital publicado antes dela: nenhum a fazia (205,
#: FR-10905).
#:
#  **E muda com a `204`, também de propósito**: o degrau 31 escreve a lista de grupos vazia na raiz
# e
#: os dois `false`, no marco e na Etapa. É verdade sobre todo Edital publicado antes dela: a ordem
#: nunca observou grupo nenhum (204, FR-10805).
#:
#: **E muda com a `217`, também de propósito**: o degrau 32 escreve a ausência do lugar da
#: publicação na raiz e da forma de atender em cada Perfil. É verdade sobre todo Edital publicado
#: antes dela: nenhum tinha onde declará-los (217, FR-12024).
CENSO_DOS_DEGRAUS_ANTES_DA_032 = {
    "SCHEMA_VERSION": 34,
    "DEGRAUS": (5, 6, 21, 22, 23, 24, 25, 28, 31),
    "DEGRAUS_DE_PERFIL": (7, 12, 13, 14, 15, 27, 32),
    "DEGRAUS_DA_RAIZ": (7, 9, 16, 26, 29, 30, 31, 32, 33, 34),
    "DEGRAUS_DE_MARCO": (8, 10, 13, 31),
    "DEGRAUS_DE_EVENTO": (11, 20, 28),
    "DEGRAUS_DE_DOCUMENTO": (9, 17, 18, 19, 26),
}


def test_a_032_nao_acrescenta_degrau_de_elevacao():
    """`FR-469`: o que reescreveria o acervo é um degrau novo, e nenhum entra nesta feature.

    Falha alta e cedo. Um degrau acrescentado sem querer — por cópia de um degrau vizinho, que é
    como quase todos nascem — mudaria `content_hash` de **toda** versão consolidada do acervo, e o
    sintoma apareceria longe da causa: num teste de consulta pública, ou num resumo criptográfico
    que a verificação do sorteio não reconhece mais.

    Quem acrescentar um degrau de propósito atualiza esta constante **e** diz, na spec daquela
    feature, o que o acervo passa a afirmar que não afirmava.
    """
    from processo_seletivo.publicacoes.domain import elevacao

    censo = {
        "SCHEMA_VERSION": SCHEMA_VERSION,
        "DEGRAUS": tuple(sorted(elevacao.DEGRAUS)),
        "DEGRAUS_DE_PERFIL": tuple(sorted(elevacao.DEGRAUS_DE_PERFIL)),
        "DEGRAUS_DA_RAIZ": tuple(sorted(elevacao.DEGRAUS_DA_RAIZ)),
        "DEGRAUS_DE_MARCO": tuple(sorted(elevacao.DEGRAUS_DE_MARCO)),
        "DEGRAUS_DE_EVENTO": tuple(sorted(elevacao.DEGRAUS_DE_EVENTO)),
        "DEGRAUS_DE_DOCUMENTO": tuple(sorted(elevacao.DEGRAUS_DE_DOCUMENTO)),
    }

    assert censo == CENSO_DOS_DEGRAUS_ANTES_DA_032


def test_o_acervo_atravessa_a_032_sem_mudar_conteudo_nem_resumo(api_client, legado):
    """`SC-161`, no caminho que mais poderia mexer no acervo: uma Retificação sobre ele.

    Três afirmações, e as três precisam valer juntas: o resumo de tudo o que já estava publicado
    permanece, a `Publicacao` original continua carimbada na versão canônica em que **foi**
    publicada, e o conteúdo dela continua sendo servido literalmente — a elevação é leitura, e o
    que ela produz vai para uma Versão Consolidada nova, que é artefato novo.
    """
    antes = hashes_publicados()
    publicacao = legado.publicacoes.latest("published_at")
    literal = canonical_sha256(
        VersaoConsolidada.objects.filter(edital=legado).earliest("materialized_at").content
    )

    publish_retification(api_client, create_retification(api_client, legado, TITULO), suffix="032")

    assert_publicado_permanece(antes)
    publicacao.refresh_from_db()
    assert publicacao.canonical_schema_version == 4, "o carimbo da publicação original não muda"
    assert publicacao.content_hash == literal, "e o conteúdo dela continua sendo o literal"
