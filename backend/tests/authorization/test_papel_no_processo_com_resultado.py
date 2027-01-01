"""Os papéis num Processo só, sobre certames que chegaram ao resultado (259).

Dois Processos da mesma unidade, cada um com a sua ordem emitida, sempre pelos comandos: o que a
pessoa conclui num é o que lhe é recusado no outro.
"""

import pytest
from django.test import Client
from django.urls import reverse

from processo_seletivo.divulgacao.models import PublicacaoResultado
from processo_seletivo.seguranca.acessos import PAPEIS_NO_PROCESSO
from processo_seletivo.shared.api.problems import DomainError
from tests.authorization.test_leitura_do_nao_publicado import _com, _endereco
from tests.authorization.test_papel_no_processo import _o_que_oferece
from tests.fixtures.divulgacao import montar_ato_publicavel, publicar_o_ato
from tests.seguranca.apoio import ator_do_cliente, entrar, no_processo, pessoa, vincular
from tests.seguranca.conftest import provedor  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def dois(gestor, api_client, manager_headers, process_payload):
    montar = (gestor, api_client, manager_headers, process_payload)
    return (
        montar_ato_publicavel(*montar, seed=21, codigo="0921", primeiro=721),
        montar_ato_publicavel(*montar, seed=22, codigo="0922", primeiro=731),
    )


def _cliente(identificador, *vinculos):
    """A pessoa com os vínculos pedidos: `papel` na unidade, ou `(papel, processo)`."""
    alguem = pessoa(identificador, nome=identificador.title())
    for vinculo in vinculos:
        if isinstance(vinculo, str):
            vincular(alguem, "cefor", vinculo)
        else:
            no_processo(alguem, vinculo[1], vinculo[0])
    cliente = Client()
    entrar(cliente, identificador, nome=identificador.title())
    return cliente


def test_o_publicador_de_um_processo_publica_o_resultado_dele(dois, provedor):  # noqa: F811
    dele, outro = dois
    rui = _cliente("rui", ("publicador", dele["processo"]))
    ator = ator_do_cliente(rui)

    minhas = rui.get(reverse("interface:minhas-etapas")).content.decode()
    # O número inteiro: "922" sozinho aparece, por acaso, no identificador sorteado de outro Edital.
    assert "Edital 0921/" in minhas and "Edital 0922/" not in minhas
    with pytest.raises(DomainError) as recusa:
        publicar_o_ato(outro, ator=ator.no(dele["processo"].pk), chave="publicar-outro-259")
    assert recusa.value.status == 403 and not PublicacaoResultado.objects.exists()

    publicar_o_ato(dele, ator=ator, chave="publicar-dele-259")

    assert [p.edital_id for p in PublicacaoResultado.objects.all()] == [dele["edital"].pk]


@pytest.mark.parametrize("papel", PAPEIS_NO_PROCESSO)
def test_com_resultado_o_papel_oferece_o_mesmo_nos_dois_alcances(dois, provedor, papel):  # noqa: F811
    """A paridade de `test_papel_no_processo`, com marco, ato e publicação de verdade nas rotas."""
    dele, outro = dois
    publicacao = publicar_o_ato(dele, chave="publicar-paridade-259")
    publicacao = publicacao[0] if isinstance(publicacao, tuple) else publicacao
    na_unidade = _cliente("uni", papel)
    so_ali = _cliente("pro", (papel, dele["processo"]))
    ids = {
        "edital_id": dele["edital"].id,
        "processo_id": dele["processo"].id,
        "marco_id": dele["marco"],
        "ato_id": dele["ato"].id,
        "etapa_id": dele["etapa"],
        "perfil_id": dele["perfil"],
        "publicacao_id": publicacao.id,
        "inscricao_id": dele["inscricoes"][0].id,
    }
    diferem, iguais = [], 0
    for nome in dict.fromkeys([*_com("edital_id"), *_com("processo_id")]):
        endereco = _endereco(nome, **ids)
        uma, outra = na_unidade.get(endereco), so_ali.get(endereco)
        falta = _o_que_oferece(uma) ^ _o_que_oferece(outra)
        if uma.status_code != outra.status_code or falta:
            diferem.append((nome, uma.status_code, outra.status_code, sorted(falta)[:4]))
        else:
            iguais += uma.status_code == 200
        # E no outro Processo, nada.
        fora = _endereco(
            nome, **{**ids, "edital_id": outro["edital"].id, "processo_id": outro["processo"].id}
        )
        assert so_ali.get(fora).status_code == 404, nome
    assert diferem == [] and iguais >= 5
