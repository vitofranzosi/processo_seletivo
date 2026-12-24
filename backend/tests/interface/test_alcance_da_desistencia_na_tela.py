"""O alcance da desistência na tela da convocação, antes de registrar (208, FR-11209, FR-11207)."""

import re

import pytest
from django.urls import reverse
from django.utils.html import escape

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from tests.fixtures.duas_listas import antes_da_223, montar_duas_listas
from tests.fixtures.sorteio import LISTA_PPI, MARCO
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_do_texto import _campos_da_conferencia, _seguir

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def curso(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_duas_listas(gestor, api_client, manager_headers, process_payload)


def pedir_desistencia(client, curso, convocacao, especie=nomes.DESISTENCIA_EXPRESSA):
    return _seguir(
        client,
        client.post(
            reverse("interface:desfechar", args=[curso.edital.id, MARCO, convocacao["id"]]),
            {"especie": especie, "fundamento": "Carta de 10/01.", "chave": "208-tela"},
        ),
    )


def test_a_conferencia_nomeia_as_listas_e_as_convocacoes(client, seletor_ligado, curso):
    na_ampla, _ = curso.chamar_nas_duas()
    identificar(client, "carlos", ["gestor"])

    pagina = pedir_desistencia(client, curso, na_ampla)

    assert "O que muda com a desistência" in pagina
    for lista in ("Ampla concorrência", "Pretos, pardos e indígenas", "Pessoas com deficiência"):
        assert escape(lista) in pagina
    assert len(re.findall(r": convocação em aberto</li>", pagina)) == 2
    assert "Ninguém é convocado por este registro." in pagina
    assert 'name="ciencia_do_aceite"' not in pagina, "sem aceite em outra lista, nada a marcar"
    acao, campos = _campos_da_conferencia(pagina)
    depois = _seguir(client, client.post(acao, {**campos, "etapa": "confirmar"}))
    assert "A desistência encerrou também 1 convocação desta pessoa neste curso." in depois


def test_com_aceite_em_outra_lista_a_ciencia_e_pedida_e_conferida(client, seletor_ligado, curso):
    na_ampla, na_ppi = curso.chamar_nas_duas()
    curso.desfechar(na_ppi["id"], nomes.ACEITE, chave="208-aceite")
    identificar(client, "carlos", ["gestor"])

    pagina = pedir_desistencia(client, curso, na_ampla)
    assert "Sei que a vaga já aceita em" in pagina
    assert "que deixa de valer" in pagina
    acao, campos = _campos_da_conferencia(pagina)
    campos.pop("ciencia_do_aceite", None)
    recusada = _seguir(client, client.post(acao, {**campos, "etapa": "confirmar"}))
    assert "Confirme que sabe que ele também deixa de valer." in recusada
    desistencias = DesfechoDaConvocacao.objects.filter(
        convocacao__inscricao_id=curso.pessoa, especie=nomes.DESISTENCIA_EXPRESSA
    )
    assert not desistencias.exists()

    client.post(acao, {**campos, "etapa": "confirmar", "ciencia_do_aceite": "1", "chave": "208-b"})

    assert desistencias.count() == 2


def test_convocacao_nova_entre_a_previa_e_o_clique_volta_a_conferir(client, seletor_ligado, curso):
    """O quadro entra no resumo assinado: o que a pessoa leu precisa ser o que o ato encerra."""
    curso.vagar_a_ampla()
    na_ppi = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    identificar(client, "carlos", ["gestor"])
    acao, campos = _campos_da_conferencia(pedir_desistencia(client, curso, na_ppi))
    with antes_da_223():
        curso.chamar(None, curso.pessoa, chave="208-entre", justifica_precedencia=True)

    pagina = _seguir(client, client.post(acao, {**campos, "etapa": "confirmar"}))

    assert "O texto mudou desde a prévia" in pagina
    assert not DesfechoDaConvocacao.objects.filter(convocacao__inscricao_id=curso.pessoa).exists()


def test_o_indeferimento_nao_fala_em_outras_listas(client, seletor_ligado, curso):
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    identificar(client, "carlos", ["gestor"])

    pagina = pedir_desistencia(client, curso, chamada, especie=nomes.INDEFERIMENTO)

    assert "O que muda com a desistência" not in pagina


def test_a_chave_desligada_nao_promete_o_curso_inteiro(client, seletor_ligado, curso, settings):
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    settings.RENUNCIA_A_VAGA = False
    identificar(client, "carlos", ["gestor"])

    pagina = pedir_desistencia(client, curso, chamada)

    assert "O que muda com a desistência" not in pagina
    assert "vale para todas as listas deste curso" not in pagina


def test_a_conferencia_da_chamada_avisa_da_desistencia_antiga(
    client, seletor_ligado, curso, settings
):
    curso.vagar_a_ampla()
    settings.RENUNCIA_A_VAGA = False
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-antiga")
    settings.RENUNCIA_A_VAGA = True
    identificar(client, "carlos", ["gestor"])

    pagina = client.post(
        reverse("interface:convocar", args=[curso.edital.id, MARCO]),
        {"inscricao": curso.pessoa, "justifica_precedencia": "1", "chave": "208-c"},
    ).content.decode()

    assert "Já houve desistência neste curso" in pagina
    assert "Confirme com a pessoa antes de convocar." in pagina


def test_a_chamada_externa_nao_oferece_quem_desistiu(client, seletor_ligado, curso):
    chamada = curso.chamar(LISTA_PPI, curso.pessoa, chave="208-ppi")
    url = reverse("interface:chamada-externa", args=[curso.edital.id, MARCO])
    curso.desfechar(chamada["id"], nomes.DESISTENCIA_EXPRESSA, chave="208-d")
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(url).content.decode()

    assert f'value="{curso.pessoa}"' not in pagina
    assert f'value="{curso.titular}"' in pagina
