"""A mesma pessoa com quatro papéis em três unidades, e recursos de verdade (259).

Ana elabora e publica em todo o Cefor, homologa só um Processo de Serra, elabora só outro de Serra
e julga recursos só de um Processo de Vitória. Os recursos são interpostos pelo comando do
candidato, em Vitória e no Cefor.
"""

from decimal import Decimal

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application.publish_edital import (
    homologate_edital,
    submit_edital,
)
from processo_seletivo.recursos.application.admitir import admitir
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.seguranca.application import acessos, suspensao_na_unidade
from processo_seletivo.shared.api.problems import DomainError
from tests.authorization.test_leitura_do_nao_publicado import _com, _endereco
from tests.authorization.test_papel_no_processo import _o_que_oferece
from tests.fixtures.edital import actor_headers, de_antes_da_pergunta_do_atendimento
from tests.fixtures.recursos_us4 import assinatura_de, cenario_julgavel
from tests.seguranca.apoio import ator_do_cliente, entrar, no_processo, pessoa, vincular
from tests.seguranca.test_papel_em_tres_unidades import (  # noqa: F401
    _administrar,
    _alterar,
    _ato,
    _ir_para,
    _onde_elabora,
    ifes,
)

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.skipif(
        connection.vendor != "postgresql", reason="a mudança de unidade do cenário é do PostgreSQL"
    ),
]


def _levar_para(unidade, cenario):
    """O certame pronto, noutra unidade. As fixtures de resultado são do Cefor, e o escopo é
    imutável por gatilho: só este cenário o contorna, para ter recurso real em Vitória."""
    with connection.cursor() as cursor:
        cursor.execute("SET session_replication_role = replica")
        try:
            ProcessoSeletivo.objects.filter(pk=cenario["processo"].pk).update(
                institution_scope=unidade
            )
            Edital.objects.filter(pk=cenario["edital"].pk).update(institution_scope=unidade)
        finally:
            cursor.execute("SET session_replication_role = DEFAULT")
    for chave in ("processo", "edital"):
        cenario[chave].refresh_from_db()


@pytest.fixture
def pecas(gestor, api_client, manager_headers, process_payload, ifes):  # noqa: F811
    """Três recursos por julgar: dois em Vitória, em Processos diferentes, e um no Cefor."""
    montar = (gestor, api_client, manager_headers, process_payload)
    prontas = {
        nome: cenario_julgavel(*montar, seed=seed, codigo=f"09{seed}")
        for nome, seed in (("vitoria_c", 41), ("vitoria_d", 42), ("cefor", 43))
    }
    for nome in ("vitoria_c", "vitoria_d"):
        _levar_para("vitoria", prontas[nome]["cenario"])
    return prontas


@pytest.fixture
def ana(client, provedor, ifes, pecas):  # noqa: F811
    dela = pessoa("ana", nome="Ana Lima", email="ana.lima@ifes.edu.br")
    vincular(dela, "cefor", "elaborador")
    vincular(dela, "cefor", "publicador")
    no_processo(dela, ifes.serra_a.processo, "homologador")
    no_processo(dela, ifes.serra_b.processo, "elaborador")
    no_processo(dela, pecas["vitoria_c"]["cenario"]["processo"], "julgador")
    entrar(client, "ana", nome="Ana Lima", email="ana.lima@ifes.edu.br")
    return dela


def _julgar(ator, peca):
    return julgar(
        actor=ator,
        recurso_id=peca["recurso"].id,
        especie=DecisaoRecurso.Especie.CORRECAO_FIXADA,
        motivacao="O parecer não enfrentou o documento juntado na inscrição.",
        etapa_id=peca["cenario"]["etapa"],
        pontuacao=Decimal("82.0000"),
        assinatura_do_resultado=str(peca["superado"].id),
        idempotency_key=f"julgar-259-{peca['recurso'].id}",
    )


def _submeter_serra_a(api_client, ifes):  # noqa: F811
    resposta = api_client.post(
        f"/api/v1/admin/editais/{ifes.serra_a.id}/submissoes",
        format="json",
        **actor_headers(
            "preparador",
            ["edital:submeter"],
            key="submeter-serra-a-259",
            escopo="serra",
            if_match=ifes.serra_a.revision,
        ),
    )
    assert resposta.status_code < 400, resposta.content


def test_ana_conclui_em_cada_lugar_o_que_lhe_cabe_ali_e_nada_mais(
    client,
    ifes,  # noqa: F811
    pecas,
    ana,
    api_client,
):
    with de_antes_da_pergunta_do_atendimento():
        _submeter_serra_a(api_client, ifes)

        # No Cefor, elabora qualquer Processo; não homologa nem julga.
        _ir_para(client, "cefor")
        assert {"cefor_a", "cefor_b"} == _onde_elabora(client, ifes)
        with pytest.raises(DomainError) as recusa:
            _julgar(ator_do_cliente(client), pecas["cefor"])
        assert recusa.value.status == 403

        # Em Serra, homologa o A e submete o B. Trocar um pelo outro é recusado.
        _ir_para(client, "serra")
        assert _onde_elabora(client, ifes) == {"serra_b"}
        with pytest.raises(DomainError) as recusa:
            _ato(submit_edital, client, ifes.cefor_a)
        assert recusa.value.status in (403, 404)
        assert _ato(submit_edital, client, ifes.serra_b) == "EM_REVISAO"
        with pytest.raises(DomainError) as recusa:
            _ato(homologate_edital, client, ifes.serra_b, reason="x")
        assert recusa.value.status == 403
        assert _ato(homologate_edital, client, ifes.serra_a, reason="Conferido") == "HOMOLOGADO"

    # Em Vitória, julga o recurso do C. O do D e o do Cefor não são dela.
    _ir_para(client, "vitoria")
    ator = ator_do_cliente(client).no(pecas["vitoria_c"]["cenario"]["processo"].pk)
    minhas = client.get(reverse("interface:minhas-etapas")).content.decode()
    assert "941/" in minhas and "942/" not in minhas
    for alheia in ("vitoria_d", "cefor"):
        recurso = pecas[alheia]["recurso"]
        assert client.get(reverse("interface:recurso", args=[recurso.id])).status_code in (403, 404)
        for ato in (lambda r=recurso: _admitir(ator, r), lambda a=alheia: _julgar(ator, pecas[a])):
            with pytest.raises(DomainError) as recusa:
                ato()
            assert recusa.value.status == 403
    assert not DecisaoRecurso.objects.exists()
    dela = pecas["vitoria_c"]
    pagina = client.get(reverse("interface:recurso", args=[dela["recurso"].id]))
    assert pagina.status_code == 200
    _julgar(ator_do_cliente(client), dela)
    assert [d.recurso_id for d in DecisaoRecurso.objects.all()] == [dela["recurso"].id]


def _admitir(ator, recurso):
    return admitir(
        actor=ator,
        recurso_id=recurso.id,
        admitido=True,
        motivo="Tempestivo.",
        assinatura_do_estado=assinatura_de(recurso),
        idempotency_key=f"admitir-259-{recurso.id}",
    )


def test_suspender_em_serra_nao_para_o_julgamento_em_vitoria(client, ifes, pecas, ana):  # noqa: F811
    admin = _administrar("serra")
    suspensao_na_unidade.suspender(
        ator_do_cliente(admin), pessoa=ana, motivo="Portaria 2", now=timezone.now()
    )

    _ir_para(client, "vitoria")
    _julgar(ator_do_cliente(client), pecas["vitoria_c"])
    assert DecisaoRecurso.objects.count() == 1
    assert acessos.acesso_da_pessoa(ana).escopos == ["cefor", "vitoria"]


def test_o_administrador_de_vitoria_concede_o_julgamento_pela_tela(client, ifes, pecas, ana):  # noqa: F811
    """Um papel a mais no Processo D, e o recurso dele passa a ser dela; nada muda no resto."""
    admin = _administrar("vitoria")
    processo = pecas["vitoria_d"]["cenario"]["processo"]
    assert (
        _alterar(admin, ana, unidade="vitoria", processo=processo, papeis=("julgador",)).status_code
        == 302
    )
    _ir_para(client, "vitoria")
    _julgar(ator_do_cliente(client), pecas["vitoria_d"])
    assert not ator_do_cliente(client).em_algum("edital:elaborar")


def test_quem_julga_num_processo_ve_o_mesmo_que_quem_julga_na_unidade(provedor, pecas):
    """Também antes da publicação: o Julgador não sabe do rascunho, nem no Processo dele."""
    from django.test import Client

    dela = pecas["cefor"]
    na_unidade, so_ali = Client(), Client()
    vincular(pessoa("uni", nome="Uni"), "cefor", "julgador")
    entrar(na_unidade, "uni", nome="Uni")
    no_processo(pessoa("pro", nome="Pro"), dela["cenario"]["processo"], "julgador")
    entrar(so_ali, "pro", nome="Pro")
    ids = {
        "edital_id": dela["cenario"]["edital"].id,
        "processo_id": dela["cenario"]["processo"].id,
        "recurso_id": dela["recurso"].id,
        "inscricao_id": dela["recurso"].inscricao_id,
        "marco_id": dela["cenario"]["marco"],
        "etapa_id": dela["cenario"]["etapa"],
    }
    diferem, iguais = [], 0
    for nome in dict.fromkeys(
        [*_com("recurso_id"), *_com("inscricao_id"), *_com("edital_id"), *_com("processo_id")]
    ):
        endereco = _endereco(nome, **ids)
        uma, outra = na_unidade.get(endereco), so_ali.get(endereco)
        falta = _o_que_oferece(uma) ^ _o_que_oferece(outra)
        if uma.status_code != outra.status_code or falta:
            diferem.append((nome, uma.status_code, outra.status_code, sorted(falta)[:4]))
        else:
            iguais += uma.status_code == 200
    assert diferem == [] and iguais >= 4
