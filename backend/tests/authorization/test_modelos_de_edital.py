"""Usar um modelo não abre a Unidade de origem, e curar não abre Edital nenhum (188, US6).

O encaminhamento de 15/12 pediu, em palavras, testes negativos de isolamento entre Unidades: a
autorização para usar um modelo institucional não pode conceder acesso aos processos, aos dados
operacionais nem aos recursos protegidos da Unidade de origem (FR-9026, FR-9040, FR-9042).
"""

import pytest
from django.urls import reverse

from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.application.reaproveitamento import reaproveitar_edital
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import aplicar, disponibilizar
from tests.fixtures.papel_de_producao import como_producao  # noqa: F401
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.authorization]


def test_curar_sem_a_permissao_e_recusado(base_rica):
    elaboradora = ator_institucional("elaboradora", "edital:elaborar")
    with pytest.raises(DomainError) as recusa:
        disponibilizar(elaboradora, base_rica)
    assert recusa.value.status == 403
    with pytest.raises(DomainError):
        servico.bases_elegiveis(elaboradora)
    with pytest.raises(DomainError):
        servico.fora_da_biblioteca(elaboradora)


def test_a_biblioteca_exige_elaborar_ou_curar():
    with pytest.raises(DomainError) as recusa:
        servico.biblioteca(ator_institucional("auditora", "auditoria:consultar"))
    assert recusa.value.status == 403
    assert servico.biblioteca(ator_institucional("e", "edital:elaborar")) == []
    assert servico.biblioteca(ator_institucional("c", "modelo:curar", escopo="institucional")) == []


def test_a_curadora_nao_compoe_nem_aplica_nem_reaproveita(curadora, base_rica, vazio_do_cefor):
    """FR-9042: dispor um Edital como modelo não dá poder de composição sobre Edital nenhum."""
    modelo = disponibilizar(curadora, base_rica)
    for tentativa in (
        lambda: replace_draft(
            actor=curadora,
            edital_id=vazio_do_cefor.id,
            expected_revision=vazio_do_cefor.revision,
            profiles=[],
            schedule=[],
            correlation_id="188",
        ),
        lambda: reaproveitar_edital(
            actor=curadora,
            edital_id=vazio_do_cefor.id,
            origem_id=base_rica.id,
            expected_revision=vazio_do_cefor.revision,
            idempotency_key="curadora-reapr-0001",
        ),
        lambda: servico.aplicar_modelo(
            actor=curadora,
            edital_id=vazio_do_cefor.id,
            modelo_id=modelo.id,
            expected_revision=vazio_do_cefor.revision,
            idempotency_key="curadora-aplic-0001",
        ),
    ):
        with pytest.raises(DomainError) as recusa:
            tentativa()
        assert recusa.value.status == 403


def test_aplicar_sobre_edital_de_outra_unidade_responde_404(curadora, base_rica, vazio_do_cefor):
    """O Edital é do Cefor, e quem tenta é do `campus-a`: o escopo é o do destino (FR-9026)."""
    modelo = disponibilizar(curadora, base_rica)
    de_fora = ator_institucional("de-fora", "edital:elaborar", escopo="campus-a")
    with pytest.raises(DomainError) as recusa:
        servico.aplicar_modelo(
            actor=de_fora,
            edital_id=vazio_do_cefor.id,
            modelo_id=modelo.id,
            expected_revision=vazio_do_cefor.revision,
            idempotency_key="de-fora-0001",
        )
    assert recusa.value.status == 404


def test_modelo_descontinuado_inexistente_e_malformado_respondem_igual(curadora, base_rica, campus):
    modelo = disponibilizar(curadora, base_rica)
    servico.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=1)
    alvo, ator = campus
    respostas = []
    for identificador in (modelo.id, "00000000-0000-0000-0000-000000000188", "nao-e-uuid"):
        with pytest.raises(DomainError) as recusa:
            servico.aplicar_modelo(
                actor=ator,
                edital_id=alvo.id,
                modelo_id=identificador,
                expected_revision=alvo.revision,
                idempotency_key=f"indistinto-{len(respostas):04d}",
            )
        respostas.append((recusa.value.code, recusa.value.status, recusa.value.detail))
    assert len(set(respostas)) == 1
    assert respostas[0][1] == 404


def test_aplicar_o_modelo_nao_abre_a_gestao_do_edital_base(
    client, seletor_ligado, curadora, base_rica, campus
):
    """FR-9040: antes e depois de aplicar, a gestão da base responde 404 a quem é do `campus-a`."""
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    identificar(client, "elaboradora-a", ["elaborador", "gestor"], escopo="campus-a")
    paginas = [
        reverse("interface:detalhe", args=[base_rica.id]),
        reverse("interface:compor-etapa", args=[base_rica.id, "perfis"]),
        reverse("interface:auditoria", args=[base_rica.id]),
    ]

    antes = [client.get(pagina).status_code for pagina in paginas]
    aplicar(modelo, alvo, ator)
    depois = [client.get(pagina).status_code for pagina in paginas]

    assert antes == depois == [404, 404, 404]


def test_editar_cabe_nos_privilegios_de_producao(curadora, base_rica, como_producao):  # noqa: F811
    """A trava do modelo é `of=self`: alcançar a versão append-only falharia em produção."""
    modelo = disponibilizar(curadora, base_rica)
    with como_producao():
        servico.editar(
            actor=curadora,
            modelo_id=modelo.id,
            expected_revision=1,
            nome="Nome sob produção",
            finalidade=modelo.finalidade,
            categoria=modelo.categoria,
        )
        servico.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=2)


def test_aplicar_cabe_nos_privilegios_de_producao(curadora, base_rica, campus, como_producao):  # noqa: F811
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    with como_producao():
        aplicado = aplicar(modelo, alvo, ator)
    assert aplicado.perfis.count() == 1
