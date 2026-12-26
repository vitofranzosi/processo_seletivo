"""Retificar a sequência de convocação publicada (184, FR-8631; a tela é da 225).

A regra que se prende aqui: a vaga já destinada fica na lista em que está, e a sequência nova vale
da próxima posição livre em diante. Quem retifica posição já consumida é avisado, na
conferência e na homologação.
"""

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.ocupacao.application import sequencia
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from tests.fixtures.bolsista import montar_bolsista
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import LINHA_PCD
from tests.fixtures.publicacao import create_retification, publish_retification
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, MARCO
from tests.integration.ocupacao.test_acrescimo_no_perfil import acrescentar, efetivas
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

DA_SEQUENCIA = f"/profiles/id={PROFILE_ID}/convocationSequence"
POSICOES = f"{DA_SEQUENCIA}/positions"
FIM = f"{DA_SEQUENCIA}/endRule"


def _publicar(gestor, api_client, manager_headers, process_payload, **extra):
    return montar_bolsista(
        gestor, api_client, manager_headers, process_payload, prefixo="225s", **extra
    )


@pytest.fixture
def publicado(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return _publicar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        sequencia={"positions": [None, LISTA_PCD, None, LISTA_PPI], "endRule": "RESTART"},
    )


def _vigente(certame):
    return VersaoConsolidada.objects.filter(edital=certame["edital"]).latest("materialized_at")


def _formulario(versao, **alteracoes):
    from processo_seletivo.interface.retificacao import campos_editaveis

    campos = [c for grupo in campos_editaveis(versao.content) for c in grupo["campos"]]
    enviados = {f"campo:{c['referencia']}": c["valor"] for c in campos}
    referencia = {c["caminho"]: c["referencia"] for c in campos}
    enviados |= {f"campo:{referencia[k]}": valor for k, valor in alteracoes.items()}
    return {"base": str(versao.id), "justificativa": "Correção da sequência", **enviados}


def _retificar(client, certame, extra=None, **alteracoes):
    resposta = client.post(
        reverse("interface:retificar", args=[certame["edital"].id]),
        {**_formulario(_vigente(certame), **alteracoes), **(extra or {})},
    )
    return resposta, " ".join(resposta.content.decode().split())


def _criar_e_publicar(client, api_client, certame, **alteracoes):
    resposta, corpo = _retificar(client, certame, {"confirmar": "1"}, **alteracoes)
    assert resposta.status_code == 302, corpo
    return publish_retification(api_client, Retificacao.objects.latest("created_at"))


def _perfil(certame):
    return next(p for p in _vigente(certame).content["profiles"] if p["id"] == PROFILE_ID)


def test_a_tela_mostra_os_codigos_e_nao_tocar_nao_altera(client, seletor_ligado, publicado):
    identificar(client, "ana.elaboradora", ["elaborador"])
    tela = client.get(reverse("interface:retificar", args=[publicado["edital"].id]))
    assert "AMPLA\nPCD\nAMPLA\nPPI</textarea>" in tela.content.decode()

    # O navegador devolve a caixa com CRLF: sem normalizar, abrir e enviar já seria uma alteração.
    _, corpo = _retificar(client, publicado, **{POSICOES: "AMPLA\r\nPCD\r\nAMPLA\r\nPPI"})
    assert "Nenhum campo foi alterado" in corpo


def test_corrigir_a_sequencia_vale_da_proxima_posicao_livre(
    client, api_client, seletor_ligado, publicado, gestor
):
    """Uma vaga já saiu pela ampla. A sequência nova põe PPI na 1ª e na 2ª: a vaga dada fica."""
    acrescentar(publicado, gestor, 1, chave="225s-uma")
    assert [efetivas(publicado, lista) for lista in (None, LISTA_PPI)] == [1, 0]
    identificar(client, "ana.elaboradora", ["elaborador", "homologador"])

    nova = {POSICOES: "PPI\nPPI\nPCD\nAMPLA", FIM: "END"}
    _, conferencia = _retificar(client, publicado, **nova)
    assert "1ª AMPLA; 2ª PCD; 3ª AMPLA; 4ª PPI" in conferencia
    assert "1ª PPI; 2ª PPI; 3ª PCD; 4ª AMPLA" in conferencia
    assert "muda posição que já destinou vaga (1ª)" in conferencia

    resposta, _ = _retificar(client, publicado, {"confirmar": "1"}, **nova)
    assert resposta.status_code == 302
    retificacao = Retificacao.objects.latest("created_at")
    # Quem homologa e quem assina leem códigos, e o mesmo aviso.
    detalhe = client.get(reverse("interface:retificacao-detalhe", args=[retificacao.id]))
    assert "1ª PPI; 2ª PPI; 3ª PCD; 4ª AMPLA" in detalhe.content.decode()
    assert LISTA_PPI not in detalhe.content.decode()
    from processo_seletivo.publicacoes.application.retificacoes import advertencias_do_ato

    assert "convocation_sequence_already_consumed" in {
        item.code for item in advertencias_do_ato(retificacao)
    }

    publish_retification(api_client, retificacao)
    assert _perfil(publicado)["convocationSequence"] == {
        "positions": [LISTA_PPI, LISTA_PPI, LISTA_PCD, None],
        "endRule": "END",
    }
    assert [efetivas(publicado, lista) for lista in (None, LISTA_PPI)] == [1, 0]
    # A ocupação mostra a 1ª posição na lista em que a vaga está, e não na que a sequência diria.
    leitura = sequencia.leitura_da_sequencia(
        edital=publicado["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, at=timezone.now()
    )
    assert [p["recorte"] for p in leitura["posicoes"]] == ["", LISTA_PPI, LISTA_PCD, ""]
    assert leitura["proxima"] == 2

    assert acrescentar(publicado, gestor, 1, chave="225s-duas")["posicoes"] == [2]
    assert [efetivas(publicado, lista) for lista in (None, LISTA_PPI)] == [1, 1]


def test_mudar_so_posicao_livre_nao_avisa(client, seletor_ligado, publicado, gestor):
    acrescentar(publicado, gestor, 1, chave="225s-livre")
    identificar(client, "ana.elaboradora", ["elaborador"])
    _, corpo = _retificar(client, publicado, **{POSICOES: "AMPLA\nPPI\nAMPLA\nPCD"})
    assert "O que vai mudar (1)" in corpo
    assert "já destinou vaga" not in corpo


def test_esvaziar_os_dois_campos_retira_a_sequencia_do_edital(
    client, api_client, seletor_ligado, publicado, gestor
):
    acrescentar(publicado, gestor, 1, chave="225s-retirada")
    identificar(client, "ana.elaboradora", ["elaborador"])
    _, conferencia = _retificar(client, publicado, **{POSICOES: "", FIM: ""})
    assert "O que vai mudar (1)" in conferencia
    assert "retirada do Edital" in conferencia
    assert "sai do Edital, e 1 posição(ões)" in conferencia

    _criar_e_publicar(client, api_client, publicado, **{POSICOES: "", FIM: ""})

    assert _perfil(publicado)["convocationSequence"] is None
    assert sequencia.sequencia_vigente(edital=publicado["edital"], perfil_id=PROFILE_ID) is None
    assert efetivas(publicado, None) == 1


@pytest.mark.parametrize(
    ("posicoes", "fim", "dito"),
    [
        ("AMPLA\nPPIQ", "END", "A 2ª posição da sequência de convocação"),
        ("", "END", "não tem posição nenhuma"),
        ("AMPLA", "", "não diz o que acontece depois da última posição"),
    ],
)
def test_a_sequencia_que_a_publicacao_recusaria_e_recusada(
    client, seletor_ligado, publicado, posicoes, fim, dito
):
    identificar(client, "ana.elaboradora", ["elaborador"])
    resposta, corpo = _retificar(
        client, publicado, {"confirmar": "1"}, **{POSICOES: posicoes, FIM: fim}
    )
    assert resposta.status_code == 200
    assert dito in corpo
    assert not Retificacao.objects.exists()


def test_tirar_do_quadro_a_linha_que_a_sequencia_nomeia_pede_a_sequencia_no_mesmo_ato(
    client, seletor_ligado, publicado
):
    identificar(client, "ana.elaboradora", ["elaborador"])
    from processo_seletivo.interface.retificacao import campos_editaveis

    linha = next(
        grupo["referencia"]
        for grupo in campos_editaveis(_vigente(publicado).content)
        if grupo["caminho"].endswith(f"/vacancyTable/id={LINHA_PCD}")
    )
    remover = {f"remover:{linha}": "1", "confirmar": "1"}

    _, corpo = _retificar(client, publicado, remover)
    assert "A 2ª posição da sequência de convocação" in corpo
    assert "«PCD»" in corpo
    assert not Retificacao.objects.exists()

    resposta, corpo = _retificar(client, publicado, remover, **{POSICOES: "AMPLA\nPPI"})
    assert resposta.status_code == 302, corpo


def test_a_modalidade_acrescentada_no_mesmo_ato_ja_se_nomeia_na_sequencia(
    client, seletor_ligado, publicado
):
    identificar(client, "ana.elaboradora", ["elaborador"])
    nova = "7f6a1c1e-2a57-4c57-9b0f-0d6a5a4b1c22"
    modalidade = {
        "id": nova,
        "profileId": PROFILE_ID,
        "code": "PTT",
        "name": "Pessoas trans e travestis",
        "immediateVacancies": "0",
    }
    resposta, corpo = _retificar(
        client,
        publicado,
        {f"novo-modalidade-1-{k}": v for k, v in modalidade.items()} | {"confirmar": "1"},
        **{POSICOES: "AMPLA\nPTT"},
    )
    assert resposta.status_code == 302, corpo
    retificacao = Retificacao.objects.latest("created_at")
    alteracao = retificacao.alteracoes.get(target_path=POSICOES)
    assert alteracao.new_value == [None, nova]
    detalhe = client.get(reverse("interface:retificacao-detalhe", args=[retificacao.id]))
    assert "1ª AMPLA; 2ª PTT" in detalhe.content.decode()


def test_a_sequencia_nao_nasce_por_retificacao(
    client,
    seletor_ligado,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    """Quem não a publicou é atendido pela transcrição, na ocupação; a tela não oferece o campo."""
    certame = _publicar(gestor, api_client, manager_headers, process_payload)
    identificar(client, "ana.elaboradora", ["elaborador"])
    tela = client.get(reverse("interface:retificar", args=[certame["edital"].id]))
    assert "Uma posição por linha" not in tela.content.decode()

    recusa = create_retification(
        api_client,
        certame["edital"],
        [
            {
                "targetPath": DA_SEQUENCIA,
                "operation": "REPLACE",
                "newValue": {"positions": [None], "endRule": "END"},
            }
        ],
        esperar=422,
    )
    assert "transcreve na ocupação" in recusa["detail"]


def test_a_retirada_do_rascunho_se_desfaz_na_edicao(client, seletor_ligado, publicado, gestor):
    """Os campos continuam no cartão, vazios: sem eles, restava cancelar a Retificação inteira."""
    from processo_seletivo.interface.retificacao import campos_editaveis

    acrescentar(publicado, gestor, 1, chave="225s-desfaz")
    identificar(client, "ana.elaboradora", ["elaborador"])
    retirar = {POSICOES: "", FIM: "", "/title": "Título corrigido"}
    assert _retificar(client, publicado, {"confirmar": "1"}, **retirar)[0].status_code == 302
    retificacao = Retificacao.objects.get()
    base = retificacao.base_snapshot
    referencia = {
        campo["caminho"]: campo["referencia"]
        for grupo in campos_editaveis(base.content)
        for campo in grupo["campos"]
    }
    endereco = reverse("interface:retificacao-editar", args=[retificacao.id])

    def editar(confirmar="1", **alteracoes):
        retificacao.refresh_from_db()
        return client.post(
            endereco,
            {
                "base": str(base.id),
                "revisao": str(retificacao.revision),
                "justificativa": "Correção",
                "confirmar": confirmar,
                **{f"campo:{referencia[k]}": valor for k, valor in alteracoes.items()},
            },
        )

    def gravadas():
        return {a.target_path: a.new_value for a in retificacao.alteracoes.all()}

    tela = client.get(endereco).content.decode()
    assert f'name="campo:{referencia[POSICOES]}"' in tela
    assert f'name="campo:{referencia[FIM]}"' in tela

    # Deixados como a tela os trouxe, vazios, a retirada continua — e gravada como nula.
    assert editar(**{POSICOES: "", FIM: ""}).status_code == 302
    assert gravadas() == {"/title": "Título corrigido", DA_SEQUENCIA: None}

    # Preenchidos com outra sequência, ela substitui a do Edital. A 1ª posição já destinou vaga.
    conferencia = editar(confirmar="", **{POSICOES: "PPI\nAMPLA", FIM: "END"})
    assert "1ª PPI; 2ª AMPLA" in conferencia.content.decode()
    assert editar(**{POSICOES: "PPI\nAMPLA", FIM: "END"}).status_code == 302
    assert gravadas()[DA_SEQUENCIA] == {"positions": [LISTA_PPI, None], "endRule": "END"}

    # Retirada de novo, e devolvida ao valor da versão-base: deixa de ser alterada.
    assert editar(**{POSICOES: "", FIM: ""}).status_code == 302
    assert gravadas()[DA_SEQUENCIA] is None
    assert editar(**{POSICOES: "AMPLA\nPCD\nAMPLA\nPPI", FIM: "RESTART"}).status_code == 302
    assert gravadas() == {"/title": "Título corrigido"}
