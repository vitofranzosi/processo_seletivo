"""A distribuição geográfica na página e no PDF do relatório (205, FR-10926 a FR-10933, UX-2604)."""

import re

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.interface import distribuicao_geografica, relatorio_pdf
from tests.fixtures.relatorio import TEC, montar_cenario
from tests.integration.relatorio.conftest import executiva_e_anexo, ler, texto_do_documento
from tests.interface.conftest import identificar
from tests.interface.test_fluxo import texto_de_pdf_bytes

pytestmark = pytest.mark.django_db

TITULO = "Distribuição geográfica dos inscritos"
NOTA = (
    "O que cada pessoa informou, sem conferência. Conta inscrições. “Outras localidades” reúne as "
    "que têm menos de 5. Não diz como a pessoa soube do Edital."
)


def onde(ordem, perfil):
    """O Técnico é quase todo de Serra; o Professor, de Vitória. Uma pessoa prefere não dizer."""
    if ordem == 0:
        return {"estado": "NAO_INFORMADA", "municipio": ""}
    if ordem % 9 == 0:
        return {"estado": "MG", "municipio": "Aimorés"}
    return {"estado": "ES", "municipio": "Serra" if perfil == TEC else "Vitória"}


@pytest.fixture
def cenario(db):
    return montar_cenario(final="cancelado", onde_mora=onde)


@pytest.fixture
def gestor(client, seletor_ligado):
    identificar(client, "gustavo.gestor", ["gestor"])
    return client


def _pagina(client, edital, **filtro):
    return client.get(reverse("interface:relatorio-do-edital", args=[edital.id]), filtro)


def _secao(corpo):
    return re.search(
        r'<section[^>]*aria-labelledby="titulo-distribuicao">.*?</section>', corpo, re.S
    ).group(0)


def _linhas(secao):
    return re.findall(
        r'<th scope="row">([^<]+)</th><td class="numero">(\d+)</td><td class="numero">([^<]+)</td>',
        secao,
    )


def test_a_tabela_geral_soma_as_inscricoes_e_diz_o_que_e(gestor, cenario):
    corpo = _pagina(gestor, cenario.edital).content.decode()
    secao = _secao(corpo)

    assert corpo.index('id="titulo-procura"') < corpo.index('id="titulo-distribuicao"')
    linhas = _linhas(secao)
    assert sum(int(n) for _, n, _ in linhas) == 38
    assert [nome for nome, _, _ in linhas][-1] == "Prefere não informar"
    assert "Aimorés" not in secao, "com menos de 5, a localidade não é nomeada"
    assert "Outras localidades" in secao
    assert NOTA in secao


def test_o_curso_escolhido_muda_so_a_secao(gestor, cenario):
    geral = _pagina(gestor, cenario.edital).content.decode()
    do_tecnico = _pagina(gestor, cenario.edital, oferta=TEC).content.decode()
    secao = _secao(do_tecnico)

    assert do_tecnico.replace(secao, "") == geral.replace(_secao(geral), "") or (
        # O token do formulário de emissão muda a cada resposta, e só ele.
        _sem_token(do_tecnico).replace(_sem_token(secao), "")
        == _sem_token(geral).replace(_sem_token(_secao(geral)), "")
    )
    assert re.search(rf'<option value="{TEC}" selected>', secao)
    assert "Local da oferta: " in secao
    assert _linhas(secao)[0][0] == "Serra/ES"
    assert sum(int(n) for _, n, _ in _linhas(secao)) == 12


def _sem_token(corpo):
    return re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", corpo)


@pytest.mark.parametrize("valor", ["", "nao-e-um-curso", "00000000-0000-0000-0000-000000000000"])
def test_curso_desconhecido_mostra_o_edital_inteiro(gestor, cenario, valor):
    resposta = _pagina(gestor, cenario.edital, oferta=valor)

    assert resposta.status_code == 200
    assert sum(int(n) for _, n, _ in _linhas(_secao(resposta.content.decode()))) == 38


def test_o_curso_pequeno_traz_o_motivo_no_lugar_da_tabela(gestor):
    cenario = montar_cenario(final="cancelado", tecnicos=3, onde_mora=onde)
    secao = _secao(_pagina(gestor, cenario.edital, oferta=TEC).content.decode())

    assert "Detalhe omitido: menos de 5 inscrições neste perfil." in secao
    assert "<table" not in secao and NOTA not in secao


def test_o_edital_que_nao_pergunta_nao_tem_a_secao_nem_consulta_a_mais(gestor, cenario):
    sem = montar_cenario(final="cancelado", numero="62")

    corpo = _pagina(gestor, sem.edital).content.decode()
    assert TITULO not in corpo and "filtro-da-distribuicao" not in corpo
    assert TITULO not in texto_do_documento(ler(sem))

    def consultas(edital):
        with CaptureQueriesContext(connection) as lidas:
            ler(edital)
        return len(lidas.captured_queries)

    assert consultas(cenario) == consultas(sem) + 1


def test_o_pdf_traz_a_geral_no_corpo_e_todos_os_cursos_no_anexo(gestor, cenario):
    """O filtro da página não chega ao documento: a emissão nem o recebe (FR-10929)."""
    url = reverse("interface:relatorio-do-edital-pdf", args=[cenario.edital.id])
    emitido = gestor.post(f"{url}?oferta={TEC}", {"oferta": TEC})
    assert emitido.status_code == 200
    texto = " ".join(texto_de_pdf_bytes(emitido.content).split())
    executiva, anexo = executiva_e_anexo(texto)

    assert TITULO in executiva and NOTA in executiva
    assert "por curso ou oferta" not in executiva
    por_oferta = anexo[anexo.index("I. Distribuição geográfica por curso ou oferta") :]
    assert "Professor de Informática" in por_oferta
    assert "Serra/ES" in por_oferta and "Vitória/ES" in por_oferta
    assert "Local da oferta:" in por_oferta


def test_o_pdf_nomeia_dez_e_a_soma_continua():
    contagem = {f"Município {i:02d}/ES": 50 - i for i in range(14)}
    linhas = distribuicao_geografica._em_linhas(
        {**contagem, "Outras localidades": 3, "Prefere não informar": 2}
    )
    distribuicao = distribuicao_geografica.Distribuicao("", "", "", linhas)

    cortadas, cortou = distribuicao.maiores(relatorio_pdf.MAIORES_LOCALIDADES)

    assert cortou and len(cortadas) == 12
    assert [linha.localidade for linha in cortadas[-2:]] == [
        "Outras localidades",
        "Prefere não informar",
    ]
    assert cortadas[-2].inscricoes == 3 + 40 + 39 + 38 + 37
    assert sum(linha.inscricoes for linha in cortadas) == sum(linha.inscricoes for linha in linhas)
    assert "e as de fora das 10 maiores" in relatorio_pdf.nota_da_distribuicao(cortou)
    assert distribuicao.maiores(14) == (linhas, False)


@pytest.mark.parametrize(
    ("n", "total", "dito"), [(1, 2, "50%"), (1, 8, "13%"), (1, 400, "menos de 1%"), (4, 4, "100%")]
)
def test_o_percentual_e_inteiro(n, total, dito):
    assert distribuicao_geografica._percentual(n, total) == dito


def test_a_porta_e_a_do_relatorio(client, seletor_ligado, cenario):
    identificar(client, "ana.elaboradora", ["elaborador"])
    assert _pagina(client, cenario.edital, oferta=TEC).status_code == 403
