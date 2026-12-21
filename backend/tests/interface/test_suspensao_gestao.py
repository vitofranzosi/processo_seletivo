"""As telas da suspensão e da retomada na gestão (194, US1, US2, FR-9656, FR-9680, SC-3407).

O cartão "Interromper o Edital" com a ação reversível primeiro; a página única de escrever, conferir
e publicar; e quem vê o quê — por papel, por escopo e pela chave.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import RetomadaDasInscricoes, SuspensaoDasInscricoes
from tests.fixtures.suspensao import AUTORIDADE, MOTIVO, suspender
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def do_gestor(client, seletor_ligado):
    identificar(client, "gustavo.gestor", ["gestor"])
    return client


def _campo(html, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', html).group(1)


def _centro(client, edital):
    return client.get(reverse("interface:detalhe", args=[edital.id])).content.decode()


def _outra_coisa(html):
    return html.split('id="outra-coisa"', 1)[1].split("</section>", 1)[0]


def test_o_cartao_oferece_suspender_como_reversivel(do_gestor, selecao):
    """Desde a `198` (FR-10016, FR-10023), em "Precisa fazer outra coisa?", e não em "Interromper o
    Edital": antes de encerrar e cancelar, e dizendo-se reversível."""
    cartao = _outra_coisa(_centro(do_gestor, selecao))

    assert "Suspender as inscrições" in cartao
    assert "reversível" in cartao
    assert cartao.index("Suspender as inscrições") < cartao.index(">Encerrar<")


def test_a_jornada_da_pagina_unica(do_gestor, selecao):
    """Ver a prévia, publicar, voltar ao Centro com "Retomar" no lugar (SC-3400)."""
    endereco = reverse("interface:suspender-inscricoes", args=[selecao.id])
    pagina = do_gestor.get(endereco).content.decode()
    assert "O que a suspensão faz" in pagina
    assert "Quem será avisado" in pagina

    previa = do_gestor.post(
        endereco,
        {
            "chave": _campo(pagina, "chave"),
            "motivo": MOTIVO,
            "autoridade": AUTORIDADE,
            "acao": "previa",
        },
    ).content.decode()
    assert "Suspensão das inscrições nº 1" in previa
    assert "Publicar a suspensão" in previa

    resposta = do_gestor.post(
        endereco,
        {
            "chave": _campo(previa, "chave"),
            "motivo": MOTIVO,
            "autoridade": AUTORIDADE,
            "assinatura": _campo(previa, "assinatura"),
            "acao": "publicar",
        },
    )

    assert resposta.status_code == 302
    assert SuspensaoDasInscricoes.objects.filter(edital=selecao).count() == 1
    assert "Retomar as inscrições" in _centro(do_gestor, selecao)


def test_a_retomada_pela_tela(do_gestor, selecao):
    suspender(selecao)
    endereco = reverse("interface:retomar-inscricoes", args=[selecao.id])
    pagina = do_gestor.get(endereco).content.decode()
    assert "O que a retomada faz" in pagina

    previa = do_gestor.post(
        endereco,
        {"chave": _campo(pagina, "chave"), "motivo": "Polo confirmado.", "autoridade": AUTORIDADE},
    ).content.decode()
    resposta = do_gestor.post(
        endereco,
        {
            "chave": _campo(previa, "chave"),
            "motivo": "Polo confirmado.",
            "autoridade": AUTORIDADE,
            "assinatura": _campo(previa, "assinatura"),
            "acao": "publicar",
        },
    )

    assert resposta.status_code == 302
    assert RetomadaDasInscricoes.objects.count() == 1


def test_o_pdf_da_previa_e_marcado(do_gestor, selecao):
    endereco = reverse("interface:inscricoes-previa-pdf", args=[selecao.id, "suspensao"])
    resposta = do_gestor.post(endereco, {"motivo": MOTIVO, "autoridade": AUTORIDADE})

    assert resposta.status_code == 200
    assert resposta["Content-Type"] == "application/pdf"
    # O motivo não vai no endereço: o GET é recusado, e a página não monta link com ele.
    assert do_gestor.get(endereco, {"motivo": MOTIVO}).status_code == 405
    pagina = do_gestor.post(
        reverse("interface:suspender-inscricoes", args=[selecao.id]),
        {"acao": "previa", "motivo": MOTIVO, "autoridade": AUTORIDADE, "chave": "c-pdf"},
    ).content.decode()
    assert "motivo=" not in pagina
    assert f'formaction="{endereco}"' in pagina
    assert "Prévia em PDF (abre em nova aba)" in pagina


def test_o_clique_duplo_em_publicar_volta_ao_ato_publicado(do_gestor, selecao):
    """FR-9671: o segundo POST com a mesma chave não vira "já estão suspensas"."""
    endereco = reverse("interface:suspender-inscricoes", args=[selecao.id])
    chave = _campo(do_gestor.get(endereco).content.decode(), "chave")
    dados = {"chave": chave, "motivo": MOTIVO, "autoridade": AUTORIDADE}
    previa = do_gestor.post(endereco, {**dados, "acao": "previa"}).content.decode()
    publicar = {**dados, "acao": "publicar", "assinatura": _campo(previa, "assinatura")}

    primeira = do_gestor.post(endereco, publicar)
    segunda = do_gestor.post(endereco, publicar)

    assert primeira.status_code == segunda.status_code == 302
    assert segunda["Location"] == primeira["Location"]
    assert SuspensaoDasInscricoes.objects.count() == 1


def test_outra_chave_com_as_inscricoes_ja_suspensas_mostra_o_impedimento(do_gestor, selecao):
    suspender(selecao)
    endereco = reverse("interface:suspender-inscricoes", args=[selecao.id])

    resposta = do_gestor.post(
        endereco,
        {"chave": "c-outra", "motivo": MOTIVO, "autoridade": AUTORIDADE, "acao": "publicar"},
    )

    html = resposta.content.decode()
    assert resposta.status_code == 409
    assert html.count("já estão suspensas") == 1
    assert SuspensaoDasInscricoes.objects.count() == 1


@pytest.mark.parametrize("papeis", [["elaborador"], ["publicador"], ["homologador"]])
def test_sem_a_capacidade_nao_ha_acao_e_a_rota_responde_403(
    client, seletor_ligado, selecao, papeis
):
    identificar(client, "outra.pessoa", papeis)

    assert "Suspender as inscrições" not in _centro(client, selecao)
    resposta = client.get(reverse("interface:suspender-inscricoes", args=[selecao.id]))
    assert resposta.status_code == 403


def test_com_a_chave_desligada_a_acao_some_e_a_rota_responde_404(do_gestor, selecao, settings):
    settings.SUSPENSAO_DAS_INSCRICOES = False

    assert "Suspender as inscrições" not in _centro(do_gestor, selecao)
    resposta = do_gestor.get(reverse("interface:suspender-inscricoes", args=[selecao.id]))
    assert resposta.status_code == 404


def test_sem_periodo_a_acao_aparece_sem_link_com_o_motivo(
    do_gestor, api_client, manager_headers, process_payload
):
    from tests.fixtures.publicacao import publish_original

    edital = publish_original(api_client, manager_headers, process_payload)
    html = _centro(do_gestor, edital)

    assert "Suspender as inscrições" in html
    assert "Não há inscrições a suspender" in html


def test_o_centro_da_o_retorno_e_guarda_o_historico(do_gestor, selecao):
    """FR-9658: o par suspensão–retomada, com autoria, motivo e documentos."""
    from tests.fixtures.suspensao import retomar

    suspender(selecao)
    retomar(selecao)
    html = _centro(do_gestor, selecao)

    assert "Suspensões das inscrições" in html
    assert "Suspensão nº 1" in html
    assert MOTIVO in html
    assert "Motivo da retomada" in html


@pytest.mark.parametrize(
    ("papeis", "com_link"), [(["gestor", "elaborador"], True), (["elaborador"], False)]
)
def test_a_orientacao_do_comunicado_aponta_a_suspensao(
    client, seletor_ligado, selecao, papeis, com_link
):
    """US7, FR-9690: link para quem suspende; para os demais, quem suspende."""
    identificar(client, "pessoa.que.elabora", papeis)
    centro = _centro(client, selecao)
    chave = _campo(centro.split("comunicados/novo")[1], "chave")
    resposta = client.post(
        reverse("interface:comunicado-novo", args=[selecao.id]), {"chave": chave}
    )
    html = client.get(resposta["Location"]).content.decode()

    assert "Um comunicado não interrompe as inscrições." in html
    link = reverse("interface:suspender-inscricoes", args=[selecao.id])
    assert (link in html) is com_link
    if not com_link:
        assert "Quem as suspende é o Gestor do Edital." in html


@pytest.mark.parametrize(
    ("papeis", "com_link"), [(["gestor", "elaborador"], True), (["gestor"], False)]
)
def test_com_o_termino_passado_a_tela_manda_retificar(
    client, seletor_ligado, api_client, selecao, papeis, com_link
):
    """FR-9612: a recusa diz o caminho, e o link para retificar só a quem elabora."""
    from datetime import timedelta

    from django.utils import timezone

    from tests.fixtures.publicacao import encerrar_inscricoes

    suspender(selecao)
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))
    identificar(client, "gustavo.gestor", papeis)

    html = client.get(reverse("interface:retomar-inscricoes", args=[selecao.id])).content.decode()

    assert "publique antes uma Retificação" in html
    link = reverse("interface:retificar", args=[selecao.id])
    assert (link in html) is com_link


def test_o_motivo_com_problema_fica_marcado_para_o_leitor_de_tela(do_gestor, selecao):
    """O campo aponta a lista dos problemas, e o botão de publicar fica desabilitado (FR-9684)."""
    url = reverse("interface:suspender-inscricoes", args=[selecao.id])
    pagina = do_gestor.get(url).content.decode()
    html = do_gestor.post(
        url,
        {
            "acao": "previa",
            "motivo": "Pedido da candidata de CPF 529.982.247-25 sobre o polo.",
            "autoridade": str(AUTORIDADE),
            "chave": _campo(pagina, "chave"),
        },
    ).content.decode()

    assert 'aria-describedby="ajuda-motivo problemas" aria-invalid="true"' in html
    assert re.search(r'value="publicar"[^>]*disabled', html)


def test_com_as_inscricoes_suspensas_retomar_fica_a_vista_e_fora_do_cartao(do_gestor, selecao):
    """FR-9656, revista em 17/12: retomar à vista, e não dentro de "Interromper o Edital". Desde a
    `198`, à vista em "Precisa fazer outra coisa?", no lugar de suspender (FR-10016) — **e** ao lado
    de "Inscrições suspensas desde…": a exceção à regra de um lugar só, decidida pelo usuário em
    21/12 (FR-10023). Os dois `href` de retomar, e só esses dois."""
    suspender(selecao)

    html = _centro(do_gestor, selecao)

    retomar = reverse("interface:retomar-inscricoes", args=[selecao.id])
    cartao = _outra_coisa(html)
    linha = html.split("<dt>Inscrições</dt>", 1)[1].split("</dd>", 1)[0]
    assert '<details class="cc-terminais">' not in html
    assert f'<a href="{retomar}">Retomar as inscrições</a>' in cartao
    assert "Suspender as inscrições" not in cartao
    assert f'<a class="acao" href="{retomar}">Retomar as inscrições</a>' in linha
    assert html.count(f'href="{retomar}"') == 2
    # Sem a marca "reversível", que só contrasta suspender com encerrar e cancelar.
    acao = cartao.split(f'href="{retomar}">Retomar as inscrições</a>')[-1].split("</li>", 1)[0]
    assert "reversível" not in acao


def test_quem_sera_avisado_diz_o_total_e_quem_tem_os_dois(
    do_gestor, selecao, candidatos_registrados
):
    """Quem tem rascunho e inscrição enviada recebe um e-mail só, e a frase o conta uma vez."""
    from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
    from tests.fixtures.cancelamento import enviar
    from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE, PERFIL_TECNICO

    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))
    abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)

    html = do_gestor.get(reverse("interface:suspender-inscricoes", args=[selecao.id]))
    texto = html.content.decode()

    assert "1 pessoa receberá um e-mail: 1 com rascunho e 1 com inscrição enviada." in texto
    assert "Quem tem os dois recebe um só, o da inscrição enviada." in texto
