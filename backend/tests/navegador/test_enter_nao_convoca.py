"""O Enter num campo da conferência não convoca nem publica (auditoria de 23/12/2026, defeito D1).

Só um navegador prova: quem escolhe o botão que o Enter aciona é ele, e era o vermelho — o primeiro
do formulário. Com a autoridade escolhida e qualquer texto no campo do item, a tecla convocava e
publicava, e o ato não se desfaz.
"""

from datetime import timedelta

import pytest

pytest.importorskip("playwright.sync_api")
from django.urls import reverse  # noqa: E402
from django.utils import timezone  # noqa: E402

from processo_seletivo.convocacao.models import (  # noqa: E402
    Convocacao,
    PublicacaoDeConvocados,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (  # noqa: E402
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO  # noqa: E402
from tests.fixtures.convocacao import montar_cenario_da_convocacao  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.navegador.test_jornada_da_convocacao_121 import tela  # noqa: E402, F401

pytestmark = pytest.mark.django_db(transaction=True)


def test_o_enter_no_item_do_edital_nao_convoca_e_o_botao_convoca(
    tela,  # noqa: F811
    gestor,
    api_client,
    manager_headers,
    process_payload,
):
    edital, _, _ = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="nav-enter",
        forma=FORMA_POR_PUBLICACAO,
    )
    pagina = tela.gestao("carlos", ["gestor"])
    pagina.goto(tela.servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO]))
    pagina.locator("summary", has_text="Chamar uma pessoa da fila").click()
    formulario = pagina.locator("form", has=pagina.locator("select[name=inscricao]")).first
    formulario.locator("select[name=inscricao]").select_option(index=0)
    formulario.locator("input[name=vencimento]").fill(
        (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    )
    formulario.locator("button[type=submit]").click()
    pagina.get_by_label("Na página desta seleção").check()
    pagina.locator("select[name=autoridade]").select_option(value=str(AUTORIDADE_DO_RESULTADO))
    item = pagina.locator("input[name=declaracao_do_veiculo]")

    item.press("Enter")
    item.fill("item 7.2 do Edital")
    item.press("Enter")
    pagina.wait_for_timeout(500)

    assert item.input_value() == "item 7.2 do Edital", "a página não saiu do lugar"
    assert Convocacao.objects.count() == PublicacaoDeConvocados.objects.count() == 0

    pagina.locator("button[value=confirmar]").click()
    pagina.get_by_text("convocação feita e publicada").wait_for()

    assert PublicacaoDeConvocados.objects.get().declaracao_do_veiculo == "item 7.2 do Edital"
