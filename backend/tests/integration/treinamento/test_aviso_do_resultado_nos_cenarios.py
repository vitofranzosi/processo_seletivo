"""O aviso do resultado preliminar com publicação, prazo e recurso de verdade (291).

Os testes de tela trocam a leitura por um aviso pronto; aqui é a leitura que se prova: o C15 tem o
preliminar no ar com o prazo correndo e titulares a chamar, e o C08, um recurso sem decisão.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.divulgacao.models import PublicacaoResultado
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import resultado_preliminar as rp
from processo_seletivo.interface.conducao_do_marco import marco_publicado
from tests.fixtures.divulgacao import envelhecer_a_publicacao
from tests.integration.treinamento.test_centro_nos_cenarios import (  # noqa: F401
    abrir,
    cenario,
    html,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PRAZO = re.compile(r"O prazo para recursos termina em \d\d/\d\d/\d{4}, às 23h59")


def preliminares(edital):
    return PublicacaoResultado.objects.filter(
        edital=edital, natureza="PRELIMINAR", sucessoras__isnull=True
    )


def das_publicadas(edital):
    """`[(marco publicado, lista, publicação)]` de cada preliminar no ar."""
    return [(marco_publicado(edital, p.marco_id)[2], p.lista_id, p) for p in preliminares(edital)]


def test_com_o_prazo_correndo_avisa_em_toda_parte_e_convocar_e_aceito(client, cenario):  # noqa: F811
    """FR-19700 a FR-19703 e FR-19705, do Centro ao ato gravado."""
    edital = cenario("C15")
    centro = abrir(client, edital, "presidência")
    convocar = [i for i in centro.context["centro"].suas if i.p.natureza == a.CONVOCACAO]
    assert convocar and all(i.p.url and i.p.avisos for i in convocar)
    assert PRAZO.search(html(centro))
    minhas = client.get(reverse("interface:minhas-etapas"), {"edital": edital.id})
    assert PRAZO.search(minhas.content.decode())

    tela = client.get(convocar[0].p.url.split("#")[0]).content.decode()
    assert PRAZO.search(tela)
    marco = preliminares(edital).first().marco_id
    url = reverse("interface:convocar-titulares", args=[edital.id, marco])
    formulario = tela.split(f'action="{url}"', 1)[1].split("</form>", 1)[0]
    campos = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', formulario))
    conferir = client.post(url, campos).content.decode()
    assert PRAZO.search(conferir) and "Voltar sem convocar" in conferir
    confirmados = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', conferir))
    autoridade = re.search(r'name="autoridade".*?value="([0-9a-f-]{36})"', conferir, re.S)
    antes = Convocacao.objects.filter(edital=edital).count()
    client.post(url, {**confirmados, "autoridade": autoridade.group(1), "etapa": "confirmar"})
    assert Convocacao.objects.filter(edital=edital).count() > antes


def test_so_diz_que_o_prazo_terminou_quando_terminou(client, cenario):  # noqa: F811
    edital = cenario("C15")
    for publicacao in preliminares(edital):
        envelhecer_a_publicacao(publicacao, 30)
    [aviso] = {rp.da_lista(edital, marco, lista) for marco, lista, _ in das_publicadas(edital)}
    assert "O prazo para recursos terminou" in aviso.frase and not aviso.aguardar


def test_com_recurso_sem_decisao_diz_os_dois_fatos(client, cenario):  # noqa: F811
    edital = cenario("C08")
    avisos = {rp.da_lista(edital, marco, lista) for marco, lista, _ in das_publicadas(edital)}
    assert avisos and all(x.aguardar for x in avisos)
    assert any(PRAZO.search(x.frase) and "há recurso sem conclusão" in x.frase for x in avisos)


@pytest.mark.parametrize("codigo", ["C08", "C15"])
def test_o_centro_e_a_tela_dizem_a_mesma_coisa_da_mesma_lista(client, cenario, codigo):  # noqa: F811
    """FR-19704: a derivação aproveita a aferição que já leu, e a tela lê de novo."""
    edital = cenario(codigo)
    abrir(client, edital, "presidência")
    for marco, lista, publicacao in das_publicadas(edital):
        lida = a.leitura_da_definitiva(
            edital=edital,
            marco=marco,
            ato=publicacao.ato,
            lista_id=lista,
            at=None,
            preliminar=True,
        )
        leitor = type("L", (), {"edital": edital, "agora": None})()
        celula = a.Celula(a.PENDENTE)
        no_centro = a._Leitor._com_a_ressalva(
            leitor, celula, marco, lista, {"natureza": "PRELIMINAR"}, lida
        )
        assert no_centro.ressalva == rp.da_lista(edital, marco, lista)
