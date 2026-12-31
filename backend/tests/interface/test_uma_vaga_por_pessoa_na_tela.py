"""O que a tela da convocação diz de quem outra lista do curso já chamou (223, US2 e US3)."""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.duas_listas import antes_da_223, montar_duas_listas
from tests.fixtures.sorteio import LISTA_PPI, MARCO
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

SITUACAO = "com aceite pela lista Pretos, pardos e indígenas (PPI)"


@pytest.fixture
def curso(gestor, api_client, manager_headers, process_payload):
    """Aceita na PPI, com uma vaga aberta na ampla."""
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.vagar_a_ampla()
    ato = montado.chamar(LISTA_PPI, montado.pessoa, chave="223-ppi")
    montado.publicar(ato)
    montado.desfechar(ato["id"], nomes.ACEITE, chave="223-aceite")
    return montado


@pytest.fixture
def carlos(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def abrir(client, curso, lista=None):
    destino = reverse("interface:convocacao", args=[curso.edital.id, MARCO])
    return client.get(destino, {"lista": lista} if lista else {}).content.decode()


def secao_da_fila(pagina):
    """Do título da fila ao fim dela, no lugar principal ou na seção sob demanda (263)."""
    return re.split(r"</section>|</form>\s*</details>", pagina.split('id="fila"')[1])[0]


def protocolo(curso):
    return Inscricao.objects.get(pk=curso.pessoa).protocolo


def test_a_fila_diz_a_situacao_e_o_seletor_nao_a_oferece(carlos, curso):
    secao = secao_da_fila(abrir(carlos, curso))

    [linha] = [li for li in re.findall(r"<li>(.*?)</li>", secao) if protocolo(curso) in li]
    assert SITUACAO in linha
    assert "próxima da fila" not in linha
    seletor = secao.split('<select id="inscricao"')[1].split("</select>")[0]
    assert protocolo(curso) not in seletor
    assert seletor.count("<option") == len(curso.fila(None)) - 1


def test_quem_so_consulta_tambem_le_a_situacao(client, curso, seletor_ligado):
    identificar(client, "alba", ["auditor"])

    secao = secao_da_fila(abrir(client, curso))

    assert SITUACAO in secao
    assert "<select" not in secao


def test_a_frente_a_secao_ensina_a_chamar_a_seguinte(carlos, curso):
    """O sorteio decide a posição dela: indeferidas as que vêm antes, ela fica à frente."""
    fila = curso.fila(None)
    for n, inscricao in enumerate(fila[: fila.index(curso.pessoa)]):
        ato = curso.chamar(None, inscricao, chave=f"223-antes-{n}")
        curso.desfechar(ato["id"], nomes.INDEFERIMENTO, chave=f"223-fora-{n}")
    sobrou_alguem = len(curso.fila(None)) > 1

    pagina = abrir(carlos, curso)
    secao = secao_da_fila(pagina)

    assert "cada pessoa ocupa uma vaga só no curso" in secao
    if sobrou_alguem:
        assert "marque “Convocar à frente de quem ainda não foi chamado”" in secao
        # O complemento chega a quem for convocado, e o nome de outra pessoa não pode ir nele.
        assert "sem citar outra pessoa" in secao
        assert "(próxima da fila)" not in secao
    else:
        assert "Não há outra pessoa a chamar nesta fila." in secao
        assert "<select" not in secao
    # O índice não manda chamar quem não pode ser chamado (UX-3803).
    assert "Preencher a vaga disponível" in pagina
    assert "Convocar o próximo suplente" not in pagina
    assert f"a próxima da fila é {protocolo(curso)}" not in pagina


def test_o_gesto_dos_titulares_nao_a_oferece(
    carlos, gestor, api_client, manager_headers, process_payload
):
    curso = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    curso.vagar_a_ampla()
    curso.chamar(None, curso.pessoa, chave="223-ampla", justifica_precedencia=True)

    pagina = abrir(carlos, curso, LISTA_PPI)

    assert "Convocar os titulares" not in pagina and "Convocar o titular" not in pagina
    assert "Nenhum titular a convocar num ato só." in pagina
    assert "tem convocação em aberto pela lista Ampla concorrência" in secao_da_fila(pagina)


def test_do_par_antigo_o_segundo_aceite_nao_e_oferecido(carlos, curso):
    with antes_da_223():
        ato = curso.chamar(None, curso.pessoa, chave="223-ampla", justifica_precedencia=True)
    curso.publicar(ato)

    pagina = pagina_da_pessoa(carlos, Convocacao.objects.get(pk=ato["id"]))

    seletor = pagina.split('name="especie"')[1].split("</select>")[0]
    assert 'value="ACEITE"' not in seletor
    assert 'value="INDEFERIMENTO"' in seletor
    assert "Esta pessoa já tem aceite pela lista Pretos, pardos e indígenas (PPI)" in pagina
