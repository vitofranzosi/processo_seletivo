"""O prazo recursal publicado se corrige pela tela (026, US3, FR-307, FR-311).

Governa um **direito com prazo**, e é objeto composto: dois escalares e um valor de lista fechada.
É o canário que obriga o desenho a tratar objeto aninhado e valor fechado — as duas formas que a
justificativa técnica vencida usava como motivo de exclusão.
"""

import pytest
from django.urls import reverse

from processo_seletivo.interface.retificacao import (
    CABE_RECURSO,
    NAO_CABE_RECURSO,
    campos_editaveis,
    diferencas,
)
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from tests.fixtures.edital import publicando_em_silencio
from tests.fixtures.publicacao import publish_original
from tests.fixtures.snapshot import MARCO, rascunho_completo
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def edital(api_client, manager_headers, process_payload):
    return publish_original(
        api_client, manager_headers, process_payload, draft=rascunho_completo(), anexos=1
    )


@pytest.fixture
def vigente(edital):
    return VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")


def _base_do_marco(conteudo):
    perfil = next(p for p in conteudo["profiles"] if p.get("classificationMilestones"))
    return f"/profiles/id={perfil['id']}/classificationMilestones/id={MARCO}"


def campos(vigente, **alteracoes):
    grupos = campos_editaveis(vigente.content)
    do_formulario = [campo for grupo in grupos for campo in grupo["campos"]]
    enviados = {"base": str(vigente.id)}
    enviados |= {f"campo:{campo['referencia']}": campo["valor"] for campo in do_formulario}
    referencia = {campo["caminho"]: campo["referencia"] for campo in do_formulario}
    enviados.update({f"campo:{referencia[c]}": valor for c, valor in alteracoes.items()})
    return enviados


def test_a_tela_oferece_os_tres_campos_da_janela(client, seletor_ligado, edital, vigente):
    identificar(client, "ana.elaboradora", ["elaborador"])
    corpo = client.get(reverse("interface:retificar", args=[edital.id])).content.decode()

    assert "Admite recurso" in corpo
    assert "Prazo em dias" in corpo
    assert "Contagem do prazo" in corpo
    assert "appealWindow" not in corpo, "o caminho normativo não chega ao HTML (FR-019)"


def test_a_unidade_e_escolha_conferida_e_nunca_texto_livre(client, seletor_ligado, edital, vigente):
    """FR-311. Caixa de texto publicaria contagem que o cálculo não interpreta — e o candidato
    leria um prazo que ninguém sabe contar."""
    identificar(client, "ana.elaboradora", ["elaborador"])
    client.get(reverse("interface:retificar", args=[edital.id]))

    grupos = campos_editaveis(vigente.content)
    do_marco = next(g for g in grupos if g["tipo"] == "Marco")
    unidade = next(c for c in do_marco["campos"] if c["caminho"].endswith("/appealWindow/unit"))

    assert unidade["tipo"] == "referencia"
    assert [identificador for identificador, _ in unidade["opcoes"]] == ["DIAS_CORRIDOS"]
    assert unidade["valor"] == "DIAS_CORRIDOS"


def test_corrigir_o_prazo_pela_tela_vira_replace_por_identidade(
    client, seletor_ligado, edital, vigente
):
    """SC-099 — o Edital publicou três dias e a norma institucional exige cinco."""
    identificar(client, "ana.elaboradora", ["elaborador"])
    caminho = f"{_base_do_marco(vigente.content)}/appealWindow/durationDays"

    resposta = client.post(
        reverse("interface:retificar", args=[edital.id]),
        {
            **campos(vigente, **{caminho: "10"}),
            "justificativa": "A norma institucional exige dez dias.",
            "confirmar": "1",
            "chave_idempotencia": "retificar-janela-000001",
        },
    )
    assert resposta.status_code in (200, 302), resposta.content

    alteracao = Retificacao.objects.get().alteracoes.get(target_path=caminho)
    assert alteracao.new_value == 10


def test_unidade_que_o_calculo_nao_interpreta_e_recusada_com_a_razao(
    client, seletor_ligado, edital, vigente
):
    """Um POST fabricado não passa pelo `select`: a tela não é fronteira.

    A conferência acontece na conversão do campo de referência, que já recusa opção fora da lista
    — e a recusa nomeia o campo, em vez de gravar prazo incontável.
    """
    identificar(client, "ana.elaboradora", ["elaborador"])
    caminho = f"{_base_do_marco(vigente.content)}/appealWindow/unit"

    corpo = client.post(
        reverse("interface:retificar", args=[edital.id]),
        {
            **campos(vigente, **{caminho: "DIAS_UTEIS"}),
            "justificativa": "Tentativa de contar em dias úteis.",
            "confirmar": "1",
            "chave_idempotencia": "retificar-janela-000002",
        },
    ).content.decode()

    assert not Retificacao.objects.exists(), "a unidade inválida foi gravada"
    assert "Contagem do prazo" in corpo


# --------------------------------------------------------------------------------------------
# A declaração que nasce (048, US3, FR-786; 209, FR-11312 a FR-11314)
#
# Até a `209` a tela oferecia só o prazo: a janela que nascia tinha de conceder, e "não admite" era
# recusado. O marco que cala passou a ser lido como o que nega, nenhum ato o publica, e a tela
# pergunta a resposta — com as duas.
# --------------------------------------------------------------------------------------------


@pytest.fixture
def sem_resposta(api_client, manager_headers, process_payload):
    """O Edital que a homologação publicou antes da `209`: o marco principal não responde."""
    rascunho = rascunho_completo()
    for perfil in rascunho["profiles"]:
        for marco in perfil.get("classificationMilestones") or []:
            if marco["id"] == MARCO:
                marco["appealWindow"] = None
    with publicando_em_silencio():
        edital = publish_original(
            api_client, manager_headers, process_payload, draft=rascunho, anexos=1
        )
    return edital, VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")


def _do_marco(vigente):
    return next(
        g
        for g in campos_editaveis(vigente.content)
        if g["tipo"] == "Marco" and g["caminho"].endswith(MARCO)
    )


def _da_declaracao(vigente):
    return [c for c in _do_marco(vigente)["campos"] if "/appealWindow/" in c["caminho"]]


def test_sem_resposta_a_tela_oferece_a_resposta_e_o_prazo(sem_resposta):
    """FR-11313: as duas respostas, em lista com vazio — e não o booleano que nasce em "Não"."""
    _, vigente = sem_resposta
    resposta, prazo = _da_declaracao(vigente)

    assert resposta["caminho"].endswith("/appealWindow/admits")
    assert resposta["tipo"] == "referencia"
    assert resposta["rotulo"] == "Cabe recurso contra o resultado deste marco"
    assert [rotulo for _, rotulo in resposta["opcoes"]] == [
        "Cabe recurso, no prazo informado",
        "Não cabe recurso pelo sistema",
    ]
    assert resposta["valor"] == ""
    assert prazo["caminho"].endswith("/appealWindow/durationDays")
    assert prazo["valor"] == ""


def test_o_rotulo_do_vazio_diz_que_o_marco_sem_resposta_impede_o_ato(sem_resposta):
    """FR-11314: o vazio dizia "este marco continua sem prever recurso", como estado admitido."""
    _, vigente = sem_resposta
    resposta, prazo = _da_declaracao(vigente)

    assert resposta["rotulo_do_vazio"] == "Sem resposta — a Retificação será recusada"
    assert prazo["rotulo_do_vazio"] == "Em branco — preencha quando couber recurso"


def test_o_prazo_informado_faz_nascer_a_declaracao_de_que_cabe(sem_resposta):
    """Quem informou prazo concedeu: era o único campo da tela até a `209`."""
    _, vigente = sem_resposta
    base = _base_do_marco(vigente.content)

    alteracoes, resumo = diferencas(
        vigente.content, campos(vigente, **{f"{base}/appealWindow/durationDays": "3"})
    )

    assert alteracoes == [
        {
            "targetPath": f"{base}/appealWindow",
            "operation": "REPLACE",
            "newValue": {"admits": True, "unit": "DIAS_CORRIDOS", "durationDays": 3},
        }
    ]
    # FR-800: antes não havia prazo nenhum.
    assert [(linha["antes"], linha["depois"]) for linha in resumo] == [("—", "3")]


def test_a_resposta_nao_cabe_faz_nascer_a_negativa_sem_prazo(sem_resposta):
    """FR-11313: a resposta que a guarda da `048` recusava — e o prazo digitado não a acompanha."""
    _, vigente = sem_resposta
    base = _base_do_marco(vigente.content)

    alteracoes, resumo = diferencas(
        vigente.content,
        campos(
            vigente,
            **{
                f"{base}/appealWindow/admits": NAO_CABE_RECURSO,
                f"{base}/appealWindow/durationDays": "3",
            },
        ),
    )

    assert alteracoes == [
        {
            "targetPath": f"{base}/appealWindow",
            "operation": "REPLACE",
            "newValue": {"admits": False, "unit": "DIAS_CORRIDOS", "durationDays": None},
        }
    ]
    assert ("—", "Não cabe recurso pelo sistema") in [
        (linha["antes"], linha["depois"]) for linha in resumo
    ]


def test_em_branco_nenhuma_declaracao_nasce(sem_resposta):
    _, vigente = sem_resposta

    assert diferencas(vigente.content, campos(vigente)) == ([], [])


def test_a_retificacao_que_deixa_o_marco_calado_e_recusada_e_diz_por_que(
    client, seletor_ligado, sem_resposta
):
    """FR-11312, UX-3003: nenhum ato publica marco que cala — nem o que mexe em outro campo."""
    edital, vigente = sem_resposta
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = client.post(
        reverse("interface:retificar", args=[edital.id]),
        {
            **campos(vigente, **{"/title": "Título corrigido"}),
            "justificativa": "Só o título.",
            "confirmar": "1",
            "chave_idempotencia": "retificar-janela-000005",
        },
    ).content.decode()

    assert not Retificacao.objects.exists()
    assert "não diz se cabe recurso contra o resultado" in corpo


def test_zero_dias_e_recusado_pela_regra_que_ja_existe(client, seletor_ligado, sem_resposta):
    edital, vigente = sem_resposta
    identificar(client, "ana.elaboradora", ["elaborador"])
    caminho = f"{_base_do_marco(vigente.content)}/appealWindow/durationDays"

    client.post(
        reverse("interface:retificar", args=[edital.id]),
        {
            **campos(vigente, **{caminho: "0"}),
            "justificativa": "Prazo zero.",
            "confirmar": "1",
            "chave_idempotencia": "retificar-janela-000003",
        },
    )

    assert not Retificacao.objects.exists()


@pytest.mark.parametrize(
    "enviado, gravado",
    [
        (
            {"admits": CABE_RECURSO, "durationDays": "3"},
            {"admits": True, "unit": "DIAS_CORRIDOS", "durationDays": 3},
        ),
        (
            {"admits": NAO_CABE_RECURSO},
            {"admits": False, "unit": "DIAS_CORRIDOS", "durationDays": None},
        ),
    ],
    ids=["cabe", "nao-cabe"],
)
def test_a_declaracao_nascida_pela_tela_e_gravada_com_qualquer_das_duas_respostas(
    client, seletor_ligado, sem_resposta, enviado, gravado
):
    edital, vigente = sem_resposta
    identificar(client, "ana.elaboradora", ["elaborador"])
    base = _base_do_marco(vigente.content)

    resposta = client.post(
        reverse("interface:retificar", args=[edital.id]),
        {
            **campos(
                vigente, **{f"{base}/appealWindow/{campo}": v for campo, v in enviado.items()}
            ),
            "justificativa": "O Edital não dizia se cabia recurso da classificação.",
            "confirmar": "1",
            "chave_idempotencia": "retificar-janela-000004",
        },
    )

    assert resposta.status_code == 302, resposta.content.decode()
    alteracao = Retificacao.objects.get().alteracoes.get(target_path=f"{base}/appealWindow")
    assert alteracao.new_value == gravado


def test_com_a_declaracao_os_tres_campos_continuam(vigente):
    """Cenário 4 da US3: alterar a declaração que existe segue a regra de hoje."""
    assert [c["caminho"].rsplit("/", 1)[-1] for c in _da_declaracao(vigente)] == [
        "admits",
        "durationDays",
        "unit",
    ]
