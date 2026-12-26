"""O comprovante de recebimento da convocação: quando sai, o que diz, e o que não o para (213, US3).

Fictício: as pessoas saem das fixtures, e as mensagens vão à caixa de memória da suíte.
"""

import re
import threading
from types import SimpleNamespace

import pytest
from django.core import mail
from django.db import connection

from processo_seletivo.avisos.application import recebimentos
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.models import ApresentacaoDeDocumento
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as f
from tests.fixtures import jornada_do_convocado as j

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

APROVACAO = re.compile(r"aprovad|aceit|conforme|deferid|regular", re.I)
OS_QUATRO = (d.CERTIDAO, d.HISTORICO, d.CERTIFICADO_DO_MEDIO, d.RESIDENCIA)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def montar(fx, *, documentos=None, requerimento=False, **convocacao):
    cenario = j.certame(
        fx,
        prefixo="recebimento-213",
        documentos=documentos or d.documentos_do_aluno(),
        requerimento=requerimento,
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="r213", **convocacao)
    mail.outbox.clear()
    return SimpleNamespace(edital=cenario[0], pessoa=pessoa, convocacao=convocacao)


def enviar(chamada, *requisitos, versao=1):
    for requisito in requisitos:
        d.apresentar(
            chamada.pessoa, chamada.convocacao, requisito, corpo=f"{requisito}-{versao}".encode()
        )


def comprovantes():
    return Aviso.objects.filter(origem=nomes.RECEBIMENTO).order_by("solicitado_em")


def test_sai_so_no_ultimo_documento_e_diz_o_que_chegou(fx):
    chamada = montar(fx)
    enviar(chamada, *OS_QUATRO[:3])
    assert not comprovantes().exists()

    enviar(chamada, OS_QUATRO[3])
    despachar()

    [mensagem] = mail.outbox
    assert mensagem.subject.endswith("recebemos o que você enviou para a convocação")
    assert mensagem.body.count(": recebido em ") == 4
    assert "A comissão ainda vai conferir." in mensagem.body
    assert f"/selecoes/inscricoes/{chamada.pessoa.id}/convocacao" in mensagem.body
    tudo = f"{mensagem.subject} {mensagem.body} {mensagem.alternatives[0][0]}"
    assert not APROVACAO.search(f"{mensagem.subject} {mensagem.body}")
    for proibido in (chamada.pessoa.nome, chamada.pessoa.protocolo):
        assert proibido not in tudo
    aviso = comprovantes().get()
    assert aviso.solicitado_por == nomes.SUJEITO_DO_DESPACHO and "FR-11720" in aviso.justificativa
    # Substituir o que já chegou não completa de novo.
    enviar(chamada, d.CERTIDAO, versao=2)
    assert comprovantes().count() == 1


@pytest.mark.parametrize("requerimento_por_ultimo", [True, False])
def test_com_o_requerimento_so_quando_os_dois_chegam(fx, requerimento_por_ultimo):
    chamada = montar(fx, requerimento=True)
    atos = [lambda: enviar(chamada, *OS_QUATRO), lambda: j.enviar_requerimento(chamada.pessoa)]
    if not requerimento_por_ultimo:
        atos.reverse()

    atos[0]()
    assert not comprovantes().exists()
    atos[1]()

    corpo = comprovantes().get().corpo
    assert corpo.count(": recebido em ") == 5
    assert "- Requerimento de Matrícula: recebido em " in corpo


def test_corrigida_a_pendencia_sai_outro(fx):
    """Q-LN-6, FR-11721."""
    chamada = montar(fx)
    enviar(chamada, *OS_QUATRO)
    d.conferir(
        fx.gestor, chamada.convocacao, d.HISTORICO, "PENDENTE", chave="p", motivo="Falta página."
    )
    enviar(chamada, d.HISTORICO, versao=2)

    assert comprovantes().count() == 2


@pytest.mark.parametrize("orientacao", [None, j.PRESENCIAL])
def test_o_condicional_por_enviar_e_dito_e_enviado_depois_nao_repete(fx, orientacao):
    documentos = d.documentos_do_aluno()
    documentos[4] = {**documentos[4], "requiredWhen": "para quem mudou de endereço"}
    chamada = montar(fx, documentos=documentos, orientacao=orientacao)

    enviar(chamada, *OS_QUATRO[:3])

    corpo = comprovantes().get().corpo
    assert "Se for o seu caso, ainda dá para enviar no prazo:" in corpo
    assert "- Comprovante de residência, para quem mudou de endereço" in corpo
    enviar(chamada, d.RESIDENCIA)
    assert comprovantes().count() == 1


def test_o_requerimento_nao_completa_a_entrega_que_e_no_balcao(fx):
    """SC-5503: do que se leva o sistema não sabe, e não diz que chegou tudo."""
    cenario = f.montar(
        fx,
        f.do_balcao(),
        prefixo="recebimento-balcao",
        documentos=d.documentos_do_aluno(),
        requerimento=True,
    )
    j.enviar_requerimento(cenario.pessoa)
    assert not comprovantes().exists()


def test_a_falha_do_comprovante_nao_desfaz_o_envio(fx, monkeypatch):
    """FR-11723."""
    chamada = montar(fx, documentos=d.documentos_do_bolsista())

    def quebra(*_, **__):
        raise RuntimeError("quebrou")

    monkeypatch.setattr(recebimentos.texto, "compor", quebra)

    enviar(chamada, d.FICHA)

    assert ApresentacaoDeDocumento.objects.filter(item__requisito_id=d.FICHA).count() == 1
    assert not comprovantes().exists()


def test_no_edital_cancelado_ninguem_vai_conferir_e_nada_sai(fx):
    """ "A comissão ainda vai conferir" seria falso, no ato e na fila."""
    from processo_seletivo.processos.models import Edital

    chamada = montar(fx, documentos=d.documentos_do_bolsista())
    enviar(chamada, d.FICHA)
    Edital.objects.filter(pk=chamada.edital.id).update(status=Edital.Status.CANCELADO)
    assert despachar().interrompidos == 1
    assert mail.outbox == []

    d.conferir(fx.gestor, chamada.convocacao, d.FICHA, "PENDENTE", chave="p", motivo="Cortada.")
    enviar(chamada, d.FICHA, versao=2)
    assert comprovantes().count() == 1


def test_com_os_avisos_desligados_nada_se_grava_nem_depois(fx, settings):
    """FR-11753."""
    chamada = montar(fx, documentos=d.documentos_do_bolsista())
    settings.AVISOS_AOS_CANDIDATOS = False
    enviar(chamada, d.FICHA)
    settings.AVISOS_AOS_CANDIDATOS = True

    assert despachar().tentadas == 0
    assert not comprovantes().exists()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a corrida é do PostgreSQL")
def test_os_dois_ultimos_ao_mesmo_tempo_dao_um_comprovante(fx):
    chamada = montar(fx)
    enviar(chamada, *OS_QUATRO[:2])
    largada, erros = threading.Barrier(2), []

    def mandar(requisito):
        try:
            largada.wait()
            enviar(chamada, requisito)
        except Exception as erro:  # noqa: BLE001 — o caso conta o que a corrida produziu
            erros.append(erro)
        finally:
            connection.close()

    linhas = [threading.Thread(target=mandar, args=(r,)) for r in OS_QUATRO[2:]]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join()

    assert erros == []
    assert comprovantes().count() == 1
