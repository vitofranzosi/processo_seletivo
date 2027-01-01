"""O olho no cartão do Evento, o caminho do campo até o PDF, e o que a etapa serve à ordenação e à
prévia (144).

**O que se prende aqui são as travessias** (FR-5104). `replace_draft` apaga e recria o Cronograma a
cada gravação, e campo que falte num dos caminhos volta ao padrão sem aviso — foi assim que a
designação do período de inscrições morria no passo seguinte (E2E17-001). A visibilidade tem cinco
caminhos: a própria etapa, as etapas seguintes, a recusa, a linha nova e a API.

O rascunho de partida é o da fixture `com_etapas`: o Evento de inscrições vinculado à Etapa "Prova
didática". Ele é o que se oculta — o caso em que ocultar mais "parece" desativar.
"""

import re

import pytest
from django.template.loader import render_to_string
from django.urls import reverse

from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.etapas import EtapaAvaliacao
from tests.interface.conftest import ETAPA_CLASSIFICATORIA, identificar
from tests.interface.test_compor import EVENTO
from tests.interface.test_fluxo import texto_do_pdf

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("em_dezembro_de_2026"),
]

VISIVEL = "aaaaaaaa-0000-4000-8000-000000014410"


def formulario(*, oculto=True, **extra):
    """O Cronograma inteiro: o Evento vinculado à Etapa, e um segundo, exibido."""
    return {
        "evento-0-id": EVENTO,
        "evento-0-type": "INSCRICAO",
        "evento-0-description": "Período de inscrições",
        "evento-0-startAt": "2026-10-01T09:00",
        "evento-0-endAt": "2026-10-20T23:59",
        "evento-0-order": "1",
        "evento-0-shownInPdf": "false" if oculto else "true",
        "evento-1-id": VISIVEL,
        "evento-1-type": "RESULTADO",
        "evento-1-description": "ResultadoFinalDoEdital",
        "evento-1-startAt": "2027-01-10T14:00",
        "evento-1-order": "2",
        "evento-1-shownInPdf": "true",
        **extra,
    }


def gravar(client, edital, dados):
    return client.post(reverse("interface:compor-etapa", args=[edital.id, "cronograma"]), dados)


def visibilidade(edital):
    return dict(
        EventoCronograma.objects.filter(cronograma__edital=edital).values_list("id", "shown_in_pdf")
    )


def esperado(oculto=False):
    from uuid import UUID

    return {UUID(EVENTO): not oculto, UUID(VISIVEL): True}


@pytest.fixture
def oculto(client, com_etapas):
    resposta = gravar(client, com_etapas, formulario())
    assert resposta.status_code == 302, resposta.content
    com_etapas.refresh_from_db()
    return com_etapas


# --- a gravação e as travessias (FR-5102, FR-5104, SC-1584) -------------------------------------


def test_ocultar_e_gravar_persiste(oculto):
    assert visibilidade(oculto) == esperado(oculto=True)


def test_recarregar_a_etapa_mostra_o_oculto(client, oculto):
    corpo = client.get(reverse("interface:compor-etapa", args=[oculto.id, "cronograma"]))
    html = corpo.content.decode()

    assert 'name="evento-0-shownInPdf" value="false"' in html
    assert 'name="evento-1-shownInPdf" value="true"' in html
    assert 'class="linha evento oculto-do-pdf"' in html
    assert html.count('aria-pressed="true"') == 1


@pytest.mark.parametrize(
    ("etapa", "dados"),
    [
        (
            "identificacao",
            {
                "title": "Outro título",
                "description": "Qualquer.",
                "contato_email": "selecao@exemplo.test",
            },
        ),
        ("inscricao", {"periodo-inscricoes": EVENTO}),
    ],
)
def test_gravar_outra_etapa_preserva_o_oculto(client, oculto, etapa, dados):
    """O quarto campo de `eventos_persistidos` (E2E17-001): sem ele, o oculto voltava a sair."""
    resposta = client.post(reverse("interface:compor-etapa", args=[oculto.id, etapa]), dados)

    assert resposta.status_code in (200, 302), resposta.content
    assert visibilidade(oculto) == esperado(oculto=True)


def test_recusa_reexibe_o_oculto(client, com_etapas):
    """Caso-limite: a recusa devolve o digitado, e a visibilidade é digitado."""
    antes = visibilidade(com_etapas)
    resposta = gravar(
        client,
        com_etapas,
        formulario(**{"evento-0-endAt": "2026-09-01T09:00"}),  # término antes do início
    )

    assert resposta.status_code == 200
    html = resposta.content.decode()
    assert 'name="evento-0-shownInPdf" value="false"' in html
    assert visibilidade(com_etapas) == antes, "nada gravado na recusa"


def test_campo_ausente_no_formulario_vale_exibido(client, com_etapas):
    """O rascunho local guardado antes do campo existir não oculta nada."""
    dados = formulario()
    del dados["evento-0-shownInPdf"], dados["evento-1-shownInPdf"]

    assert gravar(client, com_etapas, dados).status_code == 302
    assert visibilidade(com_etapas) == esperado(oculto=False)


def test_evento_acrescentado_nasce_exibido(client, seletor_ligado):
    identificar(client, "ana.elaboradora", ["elaborador"])
    html = client.get(reverse("interface:fragmento-evento"), {"indice": "7"}).content.decode()

    assert 'name="evento-7-shownInPdf" value="true"' in html
    assert 'aria-pressed="false"' in html
    assert "data-marca-pdf hidden" in html


# --- o cartão (FR-5101, UX-390, UX-391) ---------------------------------------------------------


def test_o_olho_sai_escondido_e_so_no_cartao_do_evento(client, oculto):
    """Sem o script, o botão não faria nada: sai com `hidden`, e o `cronograma.js` o revela."""
    cronograma = client.get(reverse("interface:compor-etapa", args=[oculto.id, "cronograma"]))
    perfis = client.get(reverse("interface:compor-etapa", args=[oculto.id, "perfis"]))

    html = cronograma.content.decode()
    assert html.count("data-visibilidade-no-pdf hidden") == 2
    assert html.count('aria-label="Ocultar do PDF"') == 2
    assert 'title="Oculto do PDF — exibir"' in html
    assert 'title="Exibido no PDF — ocultar"' in html
    assert "interface/cronograma.js" in html
    assert "data-visibilidade-no-pdf" not in perfis.content.decode()


def test_somente_leitura_mostra_a_marca_sem_o_olho():
    html = render_to_string(
        "interface/_evento.html",
        {"evento": {"id": EVENTO, "type": "INSCRICAO", "shownInPdf": False}, "indice": 0,
         "somente_leitura": True},
    )  # fmt: skip

    assert "data-visibilidade-no-pdf" not in html
    assert '<span class="marca-pdf" data-marca-pdf>Oculto do PDF</span>' in html


# --- a ordenação e a prévia (FR-5120, FR-5126, FR-5135, FR-5136) ---------------------------------


def test_previa_e_ordenar_saem_escondidos_e_so_quem_edita_ordena(client, oculto):
    """Sem o script nada disso funciona: os dois saem com `hidden`, e é ele que os revela."""
    endereco = reverse("interface:compor-etapa", args=[oculto.id, "cronograma"])
    html = client.get(endereco).content.decode()

    assert "data-previa-do-cronograma hidden>" in html
    assert "data-ordenar-por-inicio hidden>" in html
    assert html.index("data-previa-do-cronograma") < html.index('id="eventos"')
    previa = html[html.index('<section class="previa-do-cronograma') :].split("</section>")[0]
    assert "aria-live" not in previa and "role=" not in previa, "anunciaria a cada tecla (UX-394)"

    identificar(client, "hugo.homologador", ["homologador"])
    leitura = client.get(endereco).content.decode()
    assert "data-previa-do-cronograma hidden>" in leitura
    assert "data-ordenar-por-inicio" not in leitura
    assert "data-visibilidade-no-pdf" not in leitura


def test_a_sequencia_ordenada_grava_com_tudo_o_que_cada_evento_tinha(client, oculto):
    """FR-5121, SC-1583, SC-1584: ordenar só troca o `order`, e o resto chega como estava."""
    from processo_seletivo.interface.forms import eventos_do_edital

    client.post(
        reverse("interface:compor-etapa", args=[oculto.id, "inscricao"]),
        {"periodo-inscricoes": EVENTO},
    )
    antes = {evento["id"]: evento for evento in eventos_do_edital(oculto)}
    assert antes[EVENTO]["isRegistrationPeriod"] is True

    # O Evento 1 passou a vir primeiro no formulário; o índice do campo continua o de antes.
    dados = formulario(**{"evento-0-order": "2", "evento-1-order": "1"})
    assert gravar(client, oculto, dados).status_code == 302
    oculto.refresh_from_db()

    depois = eventos_do_edital(oculto)
    assert [evento["id"] for evento in depois] == [VISIVEL, EVENTO]
    for evento in depois:
        assert {**evento, "order": None} == {**antes[evento["id"]], "order": None}
    assert str(EtapaAvaliacao.objects.get(id=ETAPA_CLASSIFICATORIA).evento_id) == EVENTO


# --- as sugestões para o tipo (225, FR-12725) ---------------------------------------------------


def test_o_tipo_oferece_sugestoes_e_continua_texto_livre(client, oculto):
    from processo_seletivo.interface.forms import TIPO_DO_EVENTO_DA_ETAPA
    from processo_seletivo.interface.relatorio_do_edital import _natureza_do_evento

    endereco = reverse("interface:compor-etapa", args=[oculto.id, "cronograma"])
    html = client.get(endereco).content.decode()
    linha_nova = client.get(reverse("interface:fragmento-evento"), {"indice": "7"}).content.decode()

    lista = html[html.index('<datalist id="tipos-de-evento">') :].split("</datalist>")[0]
    sugeridos = re.findall(r'<option value="([^"]+)">', lista)
    assert html.count('list="tipos-de-evento"') == 2
    assert linha_nova.count('list="tipos-de-evento"') == 1, "a linha acrescentada também sugere"
    assert TIPO_DO_EVENTO_DA_ETAPA in sugeridos
    # O relatório do Edital reconhece a natureza do resultado pelo nome sugerido.
    resultados = [tipo for tipo in sugeridos if "Resultado" in tipo]
    assert resultados and all(_natureza_do_evento({"type": tipo}) for tipo in resultados)

    livre = formulario(**{"evento-1-type": "Aula inaugural"})
    assert gravar(client, oculto, livre).status_code == 302
    assert EventoCronograma.objects.get(id=VISIVEL).type == "Aula inaugural"


# --- o oculto continua Evento (FR-5103, SC-1582, SC-1589) ---------------------------------------


def test_a_etapa_continua_vinculada_ao_oculto(oculto):
    etapa = EtapaAvaliacao.objects.get(id=ETAPA_CLASSIFICATORIA)

    assert str(etapa.evento_id) == EVENTO


def test_a_etapa_etapas_oferece_o_oculto(client, oculto):
    etapas = reverse("interface:compor-etapa", args=[oculto.id, "etapas"])
    html = client.get(etapas).content.decode()

    assert f'<option value="{EVENTO}"' in html


def test_o_oculto_conta_entre_os_vencidos(client, oculto):
    """O Evento de 2026-10 já passou, oculto ou não, e a etapa fica pendente por ele."""
    resposta = client.get(reverse("interface:compor-etapa", args=[oculto.id, "cronograma"]))

    assert [str(evento.id) for evento in resposta.context["cronograma_vencidos"]] == [EVENTO]


def test_o_oculto_continua_conferido_pela_validacao_de_datas(client, oculto):
    resposta = gravar(client, oculto, formulario(**{"evento-0-endAt": "2026-09-01T09:00"}))

    assert resposta.status_code == 200
    assert "O início do Evento não pode ser posterior ao término." in resposta.content.decode()


# --- a Revisão e a prévia do PDF (FR-5110, FR-5106, FR-5108, SC-1588) --------------------------


def test_revisao_diz_que_nao_sai_no_pdf(client, oculto):
    html = client.get(reverse("interface:compor-etapa", args=[oculto.id, "revisao"])).content
    texto = html.decode()

    assert "Não sai na tabela do Cronograma do PDF" in texto
    assert "a seção Cronograma não será impressa" not in texto


def test_revisao_com_todos_ocultos_diz_que_a_secao_nao_sai(client, com_etapas):
    gravar(client, com_etapas, formulario(**{"evento-1-shownInPdf": "false"}))

    texto = client.get(
        reverse("interface:compor-etapa", args=[com_etapas.id, "revisao"])
    ).content.decode()

    assert "a seção Cronograma não será impressa" in texto


def test_a_previa_do_pdf_nao_imprime_o_oculto_e_a_etapa_diz_quando(client, oculto):
    linhas = texto_do_pdf(
        client.get(reverse("interface:previa-documento", args=[oculto.id]))
    ).splitlines()

    assert "Período de inscrições" not in linhas
    posicao = linhas.index("ResultadoFinalDoEdital")
    assert linhas[posicao - 1] == "1"
    corrido = " ".join(" ".join(linhas).split())
    assert "01/10/2026" in corrido, "a Etapa vinculada ao oculto continua com as datas dele"


def test_o_evento_acrescentado_por_retificacao_nasce_exibido():
    """FR-5100, FR-5113: a forma publicada exige a chave, e a tela não a oferece no acréscimo."""
    from processo_seletivo.interface.retificacao import CAMPOS_EVENTO, _evento_completo

    assert _evento_completo({"type": "Prova", "description": "Prova"}, 3)["shownInPdf"] is True
    assert ("shownInPdf", "Sai na tabela do Cronograma do PDF") in [c[:2] for c in CAMPOS_EVENTO]
