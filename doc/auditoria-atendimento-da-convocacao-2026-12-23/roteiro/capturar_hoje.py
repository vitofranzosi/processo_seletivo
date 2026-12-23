"""Captura as telas de hoje, em navegador, nos cenários desta auditoria.

Copie para backend/tests/navegador/ (depende das fixtures da suíte), rode com AUDITORIA_SAIDA=<pasta> e apague.
"""
import os
from datetime import timedelta
from pathlib import Path
from unittest import mock

import pytest

pytest.importorskip("playwright.sync_api")
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import ComunicacaoEmitida, Convocacao, PublicacaoDeConvocados
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.navegador.test_jornada_da_convocacao_121 import CELULAR, DESKTOP, fx, tela  # noqa: F401

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ.get("AUDITORIA_SAIDA", "/tmp/aud"))


def fotografar(tela, inscricao, caso, telas=("convocacao", "acompanhamento", "lista")):
    base = tela.servidor.url + "/selecoes/inscricoes/"
    url = {
        "convocacao": f"{base}{inscricao.id}/convocacao",
        "acompanhamento": f"{base}{inscricao.id}/acompanhamento",
        "lista": base,
    }
    for rotulo, viewport in (("1280", DESKTOP), ("375", CELULAR)):
        pagina = tela.candidato(inscricao, viewport)
        for qual in telas:
            resposta = pagina.goto(url[qual])
            assert resposta.status == 200, (qual, resposta.status)
            pagina.screenshot(path=str(SAIDA / f"{caso}-{qual}-{rotulo}.png"), full_page=True)
            if rotulo == "1280":
                (SAIDA / f"{caso}-{qual}.txt").write_text(pagina.locator("main").inner_text())
            if qual == "convocacao" and rotulo == "1280":
                (SAIDA / f"{caso}-{qual}.html").write_text(pagina.content())


def por(forma, gestor, api_client, manager_headers, process_payload, prefixo, **kw):
    edital, _, _ = montar_cenario_da_convocacao(
        gestor, api_client, manager_headers, process_payload,
        prefixo=prefixo, forma=forma, geral=2, cut=regra(surplusCount=1),
    )
    previa = fluxo.previa_dos_titulares(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)
    r = fluxo.convocar_titulares(
        actor=gestor, processo_id=edital.processo_id, edital_id=edital.id, perfil_id=PROFILE_ID,
        marco_id=MARCO, alcance_confirmado=previa["assinatura"], idempotency_key=prefixo,
        vencimento=timezone.now() + timedelta(days=5), autoridade=str(AUTORIDADE_DO_RESULTADO), **kw,
    )
    return edital, r, Convocacao.objects.filter(edital=edital).select_related("inscricao").first()


@pytest.mark.parametrize("caso", ["pub-aberta", "pub-vencida", "pub-aceite", "msg-aberta"])
def test_sem_documento(tela, gestor, api_client, manager_headers, process_payload, caso):
    SAIDA.mkdir(parents=True, exist_ok=True)
    publicacao = caso.startswith("pub")
    kw = (
        {"veiculo": fluxo.VEICULO_GPS, "declaracao_do_veiculo": "item 7.2 do Edital"}
        if publicacao
        else {"endereco_do_portal": "https://gps.exemplo.test"}
    )
    edital, r, conv = por(
        FORMA_POR_PUBLICACAO if publicacao else FORMA_POR_MENSAGEM_INDIVIDUAL,
        gestor, api_client, manager_headers, process_payload, "aud-" + caso, **kw,
    )
    linhas = [f"resultado do gesto: {r}", f"mensagens na caixa de saída: {len(mail.outbox)}"]
    linhas += [f"--- {m.to} | {m.subject}\n{m.body}" for m in mail.outbox]
    linhas += [str(list(ComunicacaoEmitida.objects.values("forma", "resultado", "referencia_da_publicacao", "destinatario")))]
    (SAIDA / f"{caso}-correio.txt").write_text("\n".join(linhas))
    if caso == "pub-aceite":
        cenarios.desfechar(edital, gestor, conv, nomes.ACEITE, chave="aud-aceite", fundamento="Compareceu e entregou a documentação.")
    relogio = (
        mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=7))
        if caso == "pub-vencida" else jornada._sem_efeito()
    )
    with relogio:
        fotografar(tela, conv.inscricao, caso)
    if caso == "pub-aberta":
        ato = PublicacaoDeConvocados.objects.get(edital=edital)
        p = tela._nova(DESKTOP)
        p.goto(tela.servidor.url + reverse("portal:convocados", args=[ato.id]))
        p.screenshot(path=str(SAIDA / "pub-aberta-relacao-publica-1280.png"), full_page=True)
        (SAIDA / "pub-aberta-relacao-publica.txt").write_text(p.locator("main").inner_text())
        g = tela.gestao("carlos", ["gestor"])
        com = ComunicacaoEmitida.objects.filter(convocacao=conv).first()
        g.goto(tela.servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO]) if False else tela.servidor.url + reverse("interface:aviso-da-chamada", args=[edital.id, MARCO]) + f"?comunicacao={com.id}")
        g.screenshot(path=str(SAIDA / "pub-aberta-gestao-aviso-1280.png"), full_page=True)
        (SAIDA / "pub-aberta-gestao-aviso.txt").write_text(g.locator("body").inner_text())


@pytest.mark.parametrize("letra", ["B", "B2", "C1", "E", "F"])
def test_com_pedido(tela, fx, letra):
    SAIDA.mkdir(parents=True, exist_ok=True)
    c = jornada.montar(letra, fx)
    (SAIDA / f"{letra}-correio.txt").write_text("\n".join(f"--- {m.subject}\n{m.body}" for m in mail.outbox))
    fotografar(tela, c.pessoa, letra, telas=("convocacao", "acompanhamento"))


def test_texto_do_aviso(tela, gestor, api_client, manager_headers, process_payload):
    from processo_seletivo.avisos.application import destinatarios, previa
    from processo_seletivo.avisos.domain.mensagem import para_a_pessoa
    from processo_seletivo.avisos.domain.modelos_iniciais import MODELOS_INICIAIS

    edital, r, conv = por(FORMA_POR_PUBLICACAO, gestor, api_client, manager_headers, process_payload,
        "aud-aviso", veiculo=fluxo.VEICULO_GPS, declaracao_do_veiculo="item 7.2 do Edital")
    com = ComunicacaoEmitida.objects.filter(convocacao=conv).first()
    u = destinatarios.universo_da_chamada(edital=edital, marco_id=MARCO, lista_id=conv.lista_id, comunicacao_id=com.id, agora=timezone.now())
    _, assunto, corpo = MODELOS_INICIAIS[2]
    a, c = previa.congelar(u, assunto=assunto, corpo=corpo, enderecos={"pagina": "https://gps.exemplo.test/selecoes/x/", "area": "https://gps.exemplo.test/selecoes/inscricoes/"})
    (SAIDA / "aviso-manual.txt").write_text("\n".join(para_a_pessoa(assunto=a, corpo=c, nome_do_candidato="Candidata 601")))
