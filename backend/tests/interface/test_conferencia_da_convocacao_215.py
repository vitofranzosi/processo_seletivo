"""A conferência da convocação com uma decisão e um botão (215), pela tela.

O que só o navegador prova — o que aparece conforme a opção marcada, a altura, o foco — está em
`tests/navegador/test_jornada_da_conferencia_215.py`.
"""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo, selectors
from processo_seletivo.convocacao.models import Convocacao, PublicacaoDeConvocados
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.publicacao import create_retification, publish_retification
from tests.interface.conftest import identificar
from tests.interface.test_convocacao_em_fluxo import campos_da_conferencia

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

NO_GPS = {"veiculo": "GPS", "declaracao_do_veiculo": "item 7.2"}


@pytest.fixture
def montar(
    db,
    client,
    settings,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

    def _montar(forma=FORMA_POR_PUBLICACAO, geral=2):
        edital, _, _ = montar_cenario_da_convocacao(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="tela-215",
            forma=forma,
            geral=geral,
            cut=regra(surplusCount=1),
        )
        identificar(client, "carlos", ["gestor"])
        return edital

    return _montar


def deixar_uma_autoridade(monkeypatch):
    """O banco não reescreve autoridade já usada (060): a leitura é que devolve uma só."""
    from processo_seletivo.unidades.application import selectors as unidades

    vigentes = unidades.autoridades_vigentes
    monkeypatch.setattr(
        unidades,
        "autoridades_vigentes",
        lambda codigo, data: [a for a in vigentes(codigo, data) if a.pk == AUTORIDADE_DO_RESULTADO],
    )


def daqui_a(**quanto):
    return (timezone.localtime() + timedelta(**quanto)).strftime("%Y-%m-%dT%H:%M")


def url(edital):
    return reverse("interface:convocar", args=[edital.id, MARCO])


def abrir(client, edital, chave="215", **extra):
    fila = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"]
    dados = {"inscricao": str(fila[0]), "vencimento": daqui_a(days=7), "chave": chave, **extra}
    return client.post(url(edital), dados)


def confirmar(client, edital, conferencia, **mudado):
    return client.post(
        url(edital),
        {
            **campos_da_conferencia(conferencia),
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
            **mudado,
            "etapa": "confirmar",
        },
    )


def texto(resposta):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", resposta.content.decode()))


def marcado(resposta):
    achado = re.search(r'name="veiculo" value="(\w+)"[^>]*checked', resposta.content.decode(), re.S)
    return achado.group(1) if achado else ""


# --- A página -------------------------------------------------------------------------------------


@pytest.mark.parametrize("forma", [FORMA_POR_PUBLICACAO, FORMA_POR_MENSAGEM_INDIVIDUAL])
def test_o_resumo_responde_e_ha_um_botao_que_convoca(client, montar, forma):
    """FR-11901, FR-11902, FR-11931, SC-5702."""
    resposta = abrir(client, montar(forma))

    corpo = texto(resposta)
    for resposta_da_pagina in (
        "Inscrição INS-",
        "Ampla concorrência · Edital nº",
        "Está entre as vagas",
        "É a próxima pessoa da fila.",
        "Calculado da classificação e da apuração de vagas de",
        "Vence em 7 dias.",
        "Informado por você",
    ):
        assert resposta_da_pagina in corpo
    # A frase é só de quem regulariza (214, FR-11892).
    assert "O prazo corre da publicação desta convocação." not in corpo
    assert resposta.content.decode().count('value="confirmar"') == 1


def test_a_pagina_nao_usa_as_palavras_de_quem_conduz(client, montar):
    """UX-3501."""
    pagina = abrir(client, montar()).content.decode()
    corpo = texto(type("R", (), {"content": pagina.split("<main", 1)[1].encode()})).lower()

    for interna in ("recorte", "linha geral", "espécie", "veículo", "sucedê", "apuração vigente"):
        assert interna not in corpo, interna


def test_por_mensagem_nao_se_pergunta_o_lugar(client, montar):
    """FR-11919."""
    pagina = abrir(client, montar(FORMA_POR_MENSAGEM_INDIVIDUAL)).content.decode()

    assert 'name="veiculo"' not in pagina
    assert "Ela é a convocação, e o prazo corre do envio" in pagina
    assert "como informação" in pagina


# --- O lugar --------------------------------------------------------------------------------------


def test_sem_resposta_nada_vem_marcado_e_confirmar_sem_marcar_e_recusado(client, montar):
    """FR-11910, FR-11916: a recusa fica na página, e nada é gravado."""
    edital = montar()
    conferencia = abrir(client, edital)
    assert marcado(conferencia) == ""

    recusada = confirmar(client, edital, conferencia)

    assert recusada.status_code == 422
    assert "Marque uma das duas opções" in texto(recusada)
    assert Convocacao.objects.count() == 0


def test_a_segunda_convocacao_ja_traz_a_resposta(client, montar, monkeypatch):
    """FR-11913, FR-11918, SC-5701: nada a digitar, e quem informou é dito."""
    edital = montar()
    deixar_uma_autoridade(monkeypatch)
    assert confirmar(client, edital, abrir(client, edital, "a"), **NO_GPS).status_code == 302

    segunda = abrir(client, edital, "b")

    corpo = texto(segunda)
    assert "«item 7.2», informado por carlos em" in corpo and "na 1ª publicação" in corpo
    assert "Única autoridade vigente da unidade" in corpo
    assert marcado(segunda) == "GPS"
    campos = campos_da_conferencia(segunda)
    assert client.post(url(edital), {**campos, "etapa": "confirmar"}).status_code == 302
    assert set(PublicacaoDeConvocados.objects.values_list("declaracao_do_veiculo", flat=True)) == {
        "item 7.2"
    }


def test_em_outro_lugar_tambem_se_reaproveita_e_nao_pede_autoridade(client, montar):
    """D-002, FR-11911, R-004: a autoridade enviada, oculta, não recusa um ato que não a usa."""
    edital = montar()
    conferencia = abrir(client, edital, "a")

    assert (
        confirmar(client, edital, conferencia, veiculo="EXTERNO", autoridade="").status_code == 302
    )

    segunda = abrir(client, edital, "b")
    assert marcado(segunda) == "EXTERNO"
    assert "Como na última convocação deste Edital" in texto(segunda)
    assert PublicacaoDeConvocados.objects.count() == 0


def test_alterar_prevalece_sobre_a_resposta_e_nao_perde_nada(client, montar):
    """FR-11913: a página recomposta mostra o que a pessoa marcou, com o resto."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital, "a"), **NO_GPS)
    segunda = abrir(client, edital, "b", complemento="Ofício 12/2026.")

    alterada = client.post(
        url(edital),
        {**campos_da_conferencia(segunda), "veiculo": "EXTERNO", "etapa": "conferir"},
    )

    assert marcado(alterada) == "EXTERNO"
    assert campos_da_conferencia(alterada)["complemento"] == "Ofício 12/2026."


def test_retificado_no_meio_a_conferencia_volta_e_pergunta(client, montar, api_client):
    """FR-11915, FR-11916, R-005: nada gravado, e a marca de antes não vale."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital, "a"), **NO_GPS)
    conferencia = abrir(client, edital, "b")
    publish_retification(
        api_client,
        create_retification(
            api_client,
            edital,
            suffix="tela-215",
            changes=[
                {
                    "targetPath": "/description",
                    "operation": "REPLACE",
                    "newValue": "Texto retificado.",
                }
            ],
        ),
        suffix="tela-215",
    )

    volta = confirmar(client, edital, conferencia)

    assert volta.status_code == 200 and Convocacao.objects.count() == 1
    assert marcado(volta) == ""
    assert "O Edital mudou desde a última convocação" in texto(volta)


# --- O prazo --------------------------------------------------------------------------------------


@pytest.mark.parametrize(("quanto", "avisa"), [({"minutes": 41}, True), ({"days": 3}, False)])
def test_o_prazo_curto_avisa_e_nao_impede(client, montar, quanto, avisa):
    """FR-11925.

    **O relógio para no meio de um minuto**: o campo do prazo não leva os segundos, e o minuto que
    virava entre calcular o prazo e abrir a página fazia a tela dizer 39, com razão.
    """
    from unittest import mock

    edital = montar()
    # O minuto seguinte, para o relógio parado não ficar antes do que o cenário acabou de gravar.
    parado = (timezone.now() + timedelta(minutes=1)).replace(second=30, microsecond=0)

    with mock.patch("django.utils.timezone.now", return_value=parado):
        conferencia = abrir(client, edital, vencimento=daqui_a(**quanto))

        assert ("Prazo de 40 minutos." in texto(conferencia)) is avisa
        assert confirmar(client, edital, conferencia, **NO_GPS).status_code == 302


def test_o_tempo_que_passa_nao_faz_a_conferencia_voltar(client, montar):
    """FR-11926: o resumo assina a data, e não quanto falta."""
    from unittest import mock

    edital = montar()
    conferencia = abrir(client, edital, vencimento=daqui_a(hours=5))

    with mock.patch(
        "django.utils.timezone.now", return_value=timezone.now() + timedelta(minutes=30)
    ):
        assert confirmar(client, edital, conferencia, **NO_GPS).status_code == 302


def test_o_prazo_se_altera_na_pagina_e_o_invalido_volta_no_campo(client, montar):
    """FR-11934, R-006."""
    edital = montar()
    conferencia = abrir(client, edital, complemento="Ofício 12/2026.")
    campos = {**campos_da_conferencia(conferencia), "etapa": "conferir"}
    novo, passado = daqui_a(days=9), daqui_a(days=-1)

    alterada = client.post(url(edital), {**campos, "vencimento": novo})
    invalida = client.post(url(edital), {**campos, "vencimento": passado})

    assert campos_da_conferencia(alterada)["vencimento"] == novo
    assert "Vence em 9 dias." in texto(alterada)
    assert invalida.status_code == 422
    assert "O vencimento informado já passou" in texto(invalida)
    volta = campos_da_conferencia(invalida)
    assert volta["vencimento"] == passado
    assert volta["vencimento_conferido"] == campos["vencimento"]
    assert volta["complemento"] == "Ofício 12/2026."
    assert "Vence em 7 dias." in texto(invalida), "o resto da página é o último conferido"


def test_confirmar_com_o_prazo_mudado_volta_com_o_novo(client, montar):
    edital = montar()
    volta = confirmar(client, edital, abrir(client, edital), vencimento=daqui_a(days=9), **NO_GPS)

    assert volta.status_code == 200 and Convocacao.objects.count() == 0
    assert "O texto mudou desde a prévia" in texto(volta) and marcado(volta) == "GPS"


# --- Depois do ato --------------------------------------------------------------------------------


def test_depois_no_gps_diz_onde_ate_quando_e_que_o_aviso_esta_na_fila(client, montar):
    """FR-11940, FR-11941; e o aviso da `214`, que nasce com a publicação."""
    edital = montar()
    ida = confirmar(client, edital, abrir(client, edital), **NO_GPS)["Location"]

    pagina = client.get(ida).content.decode()

    assert "convocação feita e publicada" in pagina
    assert "Prazo para atender: até" in pagina
    assert "1 aviso por e-mail na fila de envio." in pagina
    assert mail.outbox == []


def test_depois_fora_do_gps_leva_ao_registro(client, montar):
    edital = montar()
    ida = confirmar(client, edital, abrir(client, edital), veiculo="EXTERNO")["Location"]

    pagina = client.get(ida).content.decode()

    assert "Falta publicar." in pagina and 'href="#pendentes"' in pagina
    assert 'id="pendentes"' in pagina


# --- Os outros lugares ----------------------------------------------------------------------------


def _pagina_da_correcao(client):
    """Convocada, a correção mora na página da pessoa (216)."""
    return pagina_da_pessoa(client, Convocacao.objects.get())


def _correcao(client, edital, pagina, **extra):
    formulario = pagina.split("data-correcao", 1)[1].split("</form>")[0]
    campos = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', formulario))
    return client.post(
        url(edital),
        {**campos, "motivo": "O prazo saiu curto.", "vencimento": daqui_a(days=12), **extra},
    )


def test_a_correcao_traz_a_resposta_e_tem_um_botao(client, montar):
    """FR-11960."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital), **NO_GPS)
    pagina = _pagina_da_correcao(client)
    formulario = pagina.split("data-correcao", 1)[1].split("</form>")[0]

    assert "«item 7.2»" in formulario
    assert formulario.count('<button type="submit" class="botao"') == 1
    sem_lugar = _correcao(client, edital, pagina, autoridade=str(AUTORIDADE_DO_RESULTADO))
    recusado = client.get(sem_lugar["Location"]).content.decode()
    assert "Diga onde o Edital manda publicar a convocação." in recusado
    assert Convocacao.objects.count() == 1

    _correcao(client, edital, pagina, autoridade=str(AUTORIDADE_DO_RESULTADO), **NO_GPS)

    assert PublicacaoDeConvocados.objects.count() == 2


def test_a_correcao_recusada_devolve_o_lugar_o_item_e_a_autoridade(client, montar):
    """Sem o motivo, a recusa é do comando: o cartão volta com o que a pessoa preencheu."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital), **NO_GPS)
    pagina = _pagina_da_correcao(client)

    recusada = _correcao(
        client,
        edital,
        pagina,
        motivo="",
        veiculo="GPS",
        declaracao_do_veiculo="item 9.1",
        autoridade=str(AUTORIDADE_DO_RESULTADO),
    )

    formulario = client.get(recusada["Location"]).content.decode().split("data-correcao", 1)[1]
    assert 'value="item 9.1"' in formulario
    assert f'<option value="{AUTORIDADE_DO_RESULTADO}" selected>' in formulario


def test_retificado_com_o_cartao_aberto_a_correcao_pergunta_sem_marca(client, montar, api_client):
    """Revisão da 215: o cartão voltava pedindo o lugar de novo, com GPS e item 7.2 já marcados."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital), **NO_GPS)
    pagina = _pagina_da_correcao(client)
    publish_retification(
        api_client,
        create_retification(
            api_client,
            edital,
            suffix="correcao-215",
            changes=[
                {
                    "targetPath": "/description",
                    "operation": "REPLACE",
                    "newValue": "Texto retificado.",
                }
            ],
        ),
        suffix="correcao-215",
    )

    recusada = _correcao(client, edital, pagina, autoridade=str(AUTORIDADE_DO_RESULTADO), **NO_GPS)

    volta = client.get(recusada["Location"]).content.decode()
    formulario = volta.split("data-correcao", 1)[1].split("</form>")[0]
    assert "A prévia mudou desde que você abriu este formulário" in formulario
    assert "O Edital mudou desde a última convocação" in formulario
    assert not re.search(r'name="veiculo"[^>]*checked', formulario)
    assert 'value="item 7.2"' not in formulario
    assert "O prazo saiu curto." in formulario, "o motivo digitado não se perde"
    assert Convocacao.objects.count() == 1


def test_a_pagina_de_publicacao_traz_o_item(client, montar, gestor):
    """FR-11961: preenchido, e editável."""
    edital = montar()
    confirmar(client, edital, abrir(client, edital, "a"), veiculo="EXTERNO")
    endereco = reverse("interface:publicacao-de-convocados", args=[edital.id])
    assert 'name="declaracao_do_veiculo" value=""' in client.get(endereco).content.decode()

    confirmar(client, edital, abrir(client, edital, "b"), **NO_GPS)

    assert 'name="declaracao_do_veiculo" value="item 7.2"' in client.get(endereco).content.decode()


def test_a_conferencia_custa_o_mesmo_com_mais_titulares_e_mais_convocacoes(client, montar):
    """SC-5708: dois titulares e uma convocação, ou um titular e duas."""
    edital = montar(geral=3)
    endereco = reverse("interface:convocar-titulares", args=[edital.id, MARCO])

    def conferir():
        previa = fluxo.previa_dos_titulares(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
        dados = {"alcance": previa["assinatura"], "chave": "c", "vencimento": daqui_a(days=7)}
        with CaptureQueriesContext(connection) as consultas:
            assert client.post(endereco, dados).status_code == 200
        return len(previa["pessoas"]), len(consultas)

    # A primeira convocação liga leituras que só existem com alguma; dali em diante, nada cresce.
    confirmar(client, edital, abrir(client, edital, "c1"), **NO_GPS)
    dois, com_uma = conferir()
    confirmar(client, edital, abrir(client, edital, "c2"), **NO_GPS)
    um, com_duas = conferir()

    assert (dois, um) == (2, 1)
    assert com_uma == com_duas


def test_o_texto_antigo_nao_muda_e_a_correcao_usa_o_novo(client, montar, monkeypatch):
    """FR-11951, SC-5706: byte a byte, depois de a tela abrir e de a convocação ser corrigida."""
    from processo_seletivo.convocacao.domain import fundamento

    edital = montar()
    antigo = "Convocação para vaga inicial no Edital nº 1/2026, recorte de antes."
    with monkeypatch.context() as antes:
        antes.setattr(fundamento, "da_convocacao", lambda **_: antigo)
        confirmar(client, edital, abrir(client, edital), **NO_GPS)
    raiz = Convocacao.objects.get()
    assert raiz.fundamento == antigo

    pagina = _pagina_da_correcao(client)
    _correcao(client, edital, pagina, autoridade=str(AUTORIDADE_DO_RESULTADO), **NO_GPS)

    raiz.refresh_from_db()
    assert raiz.fundamento == antigo
    sucessora = Convocacao.objects.get(convocacao_anterior=raiz)
    assert sucessora.fundamento.startswith("Convocação para vaga inicial: ")
