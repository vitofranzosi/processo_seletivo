"""O lembrete da convocação nas telas da comissão, por SMTP de verdade (213, FR-11710, UX-3303).

`NAVEGADOR_CAPTURAS=<pasta>` grava as telas.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.avisos.domain import nomes  # noqa: E402
from processo_seletivo.avisos.models import Aviso  # noqa: E402
from tests.fixtures import documentos_da_convocacao as d  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.integration.avisos.test_lembrete_da_convocacao import (  # noqa: E402
    HORA,
    em,
    montar,
    rodar,
)
from tests.navegador.test_jornada_do_atendimento import fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)


def test_a_comissao_le_antes_o_que_sai_e_depois_o_que_saiu(tela, fx, correio_falso):  # noqa: F811
    servidor = correio_falso()
    chamada = montar(fx)
    d.apresentar(chamada.pessoa, chamada.convocacao, d.CERTIDAO)
    servidor.mensagens.clear()
    marco = [chamada.edital.id, MARCO]
    pagina = tela.gestao("carlos", ["gestor"], viewport={"width": 1280, "height": 900})

    def abrir(rota, *partes, rotulo):
        pagina.goto(tela.servidor.url + reverse(f"interface:{rota}", args=partes))
        for largura in (1280, 375):
            pagina.set_viewport_size({"width": largura, "height": 900})
            sem_rolagem_horizontal(pagina)
            tela.capturar(pagina, f"{rotulo}-{largura}")

    abrir("convocacao", *marco, rotulo="convocacao")
    expect(pagina.get_by_text("Lembrete automático por e-mail em")).to_be_visible()
    abrir("convocacao-da-pessoa", *marco, chamada.convocacao.id, rotulo="pessoa-antes")
    expect(pagina.get_by_text("se ainda faltar algo da pessoa")).to_be_visible()

    rodar()

    assert len(servidor.mensagens) == 1
    with em(HORA):
        abrir("convocacao-da-pessoa", *marco, chamada.convocacao.id, rotulo="pessoa-depois")
        expect(pagina.get_by_text("Lembrete automático:")).to_contain_text("Lembrete automático")
        expect(pagina.get_by_text("aceito pelo servidor de correio em")).to_be_visible()
        abrir("aviso", Aviso.objects.get(origem=nomes.LEMBRETE).id, rotulo="aviso")
        expect(pagina.get_by_text("gerado pelo sistema")).to_be_visible()
        abrir("avisos-do-edital", chamada.edital.id, rotulo="avisos-do-edital")
        expect(pagina.get_by_text("Lembrete da convocação")).to_be_visible()
