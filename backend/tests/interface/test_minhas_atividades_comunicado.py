"""O comunicado em rascunho em "Minhas atividades" (196, FR-9824, linha 87; T054).

Autorizado pelo usuário em 18/12/2026: a atividade aparece a quem pode **continuar** o rascunho —
quem elabora comunicado na unidade, ou a presidência da comissão do Processo, pelo vínculo —, no
escopo da unidade, e só onde a chave `COMUNICADOS_DO_EDITAL` está ligada. A leitura é de
apresentação: a FR-9402 da `192` passou a admitir esta página entre os leitores do comunicado.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.comunicados.models import RascunhoDeComunicado
from processo_seletivo.interface import atividades as at
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.publicacao import publish_original
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ATO = "Continuar o comunicado em rascunho"


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


def _rascunho(edital, titulo="Aula inaugural", **campos):
    agora = timezone.now()
    return RascunhoDeComunicado.objects.create(
        edital=edital,
        titulo=titulo,
        texto="Será no dia 03/09/2026.",
        autoridade_id=str(AUTORIDADE_DA_SUITE),
        criado_por="ana.elaboradora",
        criado_em=agora,
        alterado_por="ana.elaboradora",
        alterado_em=agora,
        **campos,
    )


@pytest.fixture
def rascunho(publicado):
    return _rascunho(publicado)


def _abrir(client):
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return resposta.context["atividades"], resposta.content.decode()


def _do_comunicado(atividades):
    return [
        linha
        for grupo in atividades.para_fazer
        for linha in grupo.linhas
        if linha.providencia.natureza == "comunicado"
    ]


def test_quem_elabora_ve_o_rascunho_com_o_link_e_a_base(client, seletor_ligado, rascunho):
    identificar(client, "ana.elaboradora", ["elaborador"])
    atividades, html = _abrir(client)

    [linha] = _do_comunicado(atividades)
    assert linha.providencia.ato == ATO
    assert linha.bases == (at.ELABORADOR,)
    url = reverse("interface:comunicado-rascunho", args=[rascunho.edital_id, rascunho.pk])
    assert linha.providencia.url == url
    assert f'href="{url}"' in html
    assert "“Aula inaugural” · alterado por ana.elaboradora" in html
    # Ato de "Requerem sua ação": a pessoa pode praticá-lo agora.
    assert not linha.providencia.condicional


def test_a_presidencia_ve_o_rascunho_do_processo_dela_pelo_vinculo(
    client, seletor_ligado, rascunho
):
    MembroComissao.objects.create(
        processo_id=rascunho.edital.processo_id,
        identity_subject="bruno.presidente",
        funcao=Funcao.PRESIDENTE,
        criado_em=timezone.now(),
        criado_por="carlos",
    )
    identificar(client, "bruno.presidente", ["homologador"])
    atividades, _ = _abrir(client)

    [linha] = _do_comunicado(atividades)
    assert linha.bases == (at.PRESIDENCIA,)


def test_quem_so_publica_nao_ve_o_rascunho(client, seletor_ligado, rascunho):
    """Publicar sem escrever não é continuar (decisão de 18/12): fica na página dos comunicados."""
    identificar(client, "paulo.publicador", ["publicador"])
    atividades, _ = _abrir(client)
    assert _do_comunicado(atividades) == []


def test_o_gestor_e_o_membro_sem_presidencia_nao_veem_o_rascunho(client, seletor_ligado, rascunho):
    MembroComissao.objects.create(
        processo_id=rascunho.edital.processo_id,
        identity_subject="joao.membro",
        funcao=Funcao.MEMBRO,
        criado_em=timezone.now(),
        criado_por="carlos",
    )
    for pessoa, papeis in (("gil.gestor", ["gestor"]), ("joao.membro", [])):
        identificar(client, pessoa, papeis)
        atividades, _ = _abrir(client)
        assert _do_comunicado(atividades) == [], pessoa


def test_fora_do_escopo_o_rascunho_nao_aparece(client, seletor_ligado, rascunho):
    identificar(client, "outra.unidade", ["elaborador"], escopo="serra")
    atividades, _ = _abrir(client)
    assert _do_comunicado(atividades) == []


def test_com_a_chave_desligada_nada_de_comunicado_aparece_nem_se_le(
    client, seletor_ligado, settings, rascunho
):
    """FR-9481 da `192`: desligada, a gestão não oferece nada — nem a linha, nem a leitura."""
    settings.COMUNICADOS_DO_EDITAL = False
    identificar(client, "ana.elaboradora", ["elaborador"])
    with CaptureQueriesContext(connection) as capturadas:
        atividades, html = _abrir(client)

    assert _do_comunicado(atividades) == []
    assert ATO not in html
    assert not any(
        "comunicados_rascunhodecomunicado" in consulta["sql"]
        for consulta in capturadas.captured_queries
    )


def test_descartado_e_publicado_nao_sao_atividade(client, seletor_ligado, publicado):
    _rascunho(
        publicado,
        titulo="Descartado",
        situacao=RascunhoDeComunicado.Situacao.DESCARTADO,
        descartado_por="ana.elaboradora",
        descartado_em=timezone.now(),
    )
    aberto = _rascunho(publicado, titulo="")
    identificar(client, "ana.elaboradora", ["elaborador"])
    atividades, html = _abrir(client)

    [linha] = _do_comunicado(atividades)
    assert linha.providencia.chave == ("comunicado", str(aberto.pk))
    assert "sem título · alterado por ana.elaboradora" in html


def test_os_rascunhos_da_unidade_custam_uma_consulta_qualquer_que_seja_o_numero(
    seletor_ligado, publicado
):
    """O termo constante do orçamento ("os rascunhos da unidade, em lote"): não cresce com eles."""
    from processo_seletivo.seguranca.domain import Actor

    ana = Actor(
        "ana.elaboradora",
        publicado.processo.institution_scope,
        frozenset({"comunicado:elaborar"}),
    )

    def medir():
        with CaptureQueriesContext(connection) as capturadas:
            linhas = at.linhas_de_comunicado(ana, ana.institution_scope, [])
        return len(capturadas), len(linhas)

    _rascunho(publicado, titulo="Um")
    com_um = medir()
    for n in range(5):
        _rascunho(publicado, titulo=f"Outro {n}")
    com_seis = medir()
    assert com_um == (1, 1)
    assert com_seis == (1, 6)


def test_a_presidencia_sem_rascunho_nao_paga_a_leitura(seletor_ligado, publicado):
    """A presidência paga o teto da `160` por Edital, e o do sorteio está no limite: a existência do
    rascunho vem com os Editais presididos, e sem rascunho não há consulta aos rascunhos."""
    MembroComissao.objects.create(
        processo_id=publicado.processo_id,
        identity_subject="bruno.presidente",
        funcao=Funcao.PRESIDENTE,
        criado_em=timezone.now(),
        criado_por="carlos",
    )
    vinculos = list(MembroComissao.objects.filter(identity_subject="bruno.presidente"))
    [presidido] = at.editais_presididos(vinculos)
    assert presidido.com_rascunho is False
    from processo_seletivo.seguranca.domain import Actor

    bruno = Actor("bruno.presidente", publicado.processo.institution_scope, frozenset())
    with CaptureQueriesContext(connection) as capturadas:
        assert at.linhas_de_comunicado(bruno, bruno.institution_scope, [presidido]) == []
    assert len(capturadas) == 0

    _rascunho(publicado)
    [presidido] = at.editais_presididos(vinculos)
    assert presidido.com_rascunho is True
    [linha] = at.linhas_de_comunicado(bruno, bruno.institution_scope, [presidido])
    assert linha.bases == (at.PRESIDENCIA,)
