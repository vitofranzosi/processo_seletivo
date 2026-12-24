"""O Edital diz como se atende, e a convocação obedece (217, US1, US2, US5, US8)."""

from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import documentos, fluxo
from processo_seletivo.convocacao.application import forma_de_atender as aplicacao
from processo_seletivo.convocacao.application.resposta import resposta_da
from processo_seletivo.convocacao.domain import forma_de_atender as dominio
from processo_seletivo.convocacao.domain import nomes, orientacao
from processo_seletivo.convocacao.domain import resposta as respostas
from processo_seletivo.convocacao.models import Convocacao, OrientacaoDeAtendimento
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures import jornada_do_convocado as j

pytestmark = pytest.mark.django_db(transaction=True)

COM_HORARIO = orientacao.Orientacao(tipo=orientacao.DO_EDITAL, horario="das 9h às 12h")


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def lido(cenario):
    return aplicacao.da_convocacao(
        cenario.convocacao, leitura=documentos.leitura_da_chamada(cenario.convocacao)
    )


# --- O ato herda, e só completa (US5) -------------------------------------------------------------


def test_pessoalmente_com_evento_nao_pede_nada_a_quem_convoca(fx):
    """SC-5802, FR-12032, FR-12033: local e período saem do Evento, e nada é gravado."""
    balcao = a.do_balcao()
    cenario = a.montar(fx, balcao, prefixo="217-p", documentos=d.documentos_do_aluno())
    assert cenario.convocacao.orientacao is None
    visto = lido(cenario)
    assert visto.orientacao.o_que_fazer == dominio.ENTREGAR
    assert (visto.orientacao.local, visto.orientacao.inicio) == (a.LOCAL, balcao.evento[0])
    assert visto.local_do_edital and visto.periodo_do_edital and not visto.recebe_arquivo


def test_o_suplente_chamado_depois_tem_o_local_e_nao_o_periodo(fx):
    """FR-12033, P-05: o Evento passou, e só o local continua certo."""
    balcao = a.do_balcao()
    cenario = a.montar(
        fx,
        balcao,
        prefixo="217-s",
        documentos=d.documentos_do_aluno(),
        vencimento=timezone.now() + timedelta(days=40),
    )
    visto = lido(cenario)
    assert visto.orientacao.local == a.LOCAL and visto.orientacao.inicio is None
    assert not visto.periodo_do_edital


def test_o_complemento_guarda_so_o_que_a_comissao_acrescentou(fx):
    """FR-12031: o local digitado por cima do Edital não se grava, e o do Edital é o que se lê."""
    dita = orientacao.Orientacao(
        tipo=orientacao.DO_EDITAL, horario="das 9h às 12h", local="Outro lugar"
    )
    cenario = a.montar(
        fx, a.do_balcao(), prefixo="217-c", documentos=d.documentos_do_aluno(), orientacao=dita
    )
    gravada = cenario.convocacao.orientacao
    assert (gravada.tipo, gravada.horario, gravada.local) == ("DO_EDITAL", "das 9h às 12h", "")
    assert lido(cenario).orientacao.local == a.LOCAL


@pytest.mark.parametrize(
    "forma, dita, codigo",
    [
        (a.PESSOALMENTE, orientacao.Orientacao(tipo="OUTRO_CANAL", o_que_fazer="x"), "definido"),
        (a.NADA, COM_HORARIO, "complemento"),
        (a.A_COMISSAO_DIZ, None, "dizer"),
        (a.A_COMISSAO_DIZ, orientacao.Orientacao(tipo="NADA_A_FAZER"), "dizer"),
        (a.A_COMISSAO_DIZ, orientacao.Orientacao(tipo="PRESENCIAL", local="Sala 1"), "dizer"),
    ],
)
def test_as_recusas_do_ato(fx, forma, dita, codigo):
    """FR-12030, FR-12031, FR-12034: a recusa desfaz a convocação inteira."""
    documentos_ = d.documentos_do_aluno() if forma == a.PESSOALMENTE else None
    c = a.certame(fx, a.Declaracao(forma), prefixo="217-r", documentos=documentos_)
    with pytest.raises(DomainError) as erro:
        a.convocar(c, fx, prefixo="217-r", orientacao=dita)
    assert (
        erro.value.code
        == {
            "definido": orientacao.DEFINIDO_NO_EDITAL,
            "complemento": orientacao.SEM_COMPLEMENTO,
            "dizer": orientacao.A_COMISSAO_NAO_DISSE,
        }[codigo]
    )
    assert not Convocacao.objects.exists() and not OrientacaoDeAtendimento.objects.exists()


def test_quem_e_chamado_a_regularizar_nao_herda_nada_a_fazer(fx):
    """FR-12035, P-15, E2E-6."""
    from tests.fixtures.convocacao import convocar

    c = a.certame(fx, a.Declaracao(a.NADA), prefixo="217-reg", indeferidas=(0,))
    edital, _, inscricoes = c
    pedido = {"especie": nomes.PARA_REGULARIZAR, "vencimento": timezone.now() + timedelta(days=5)}
    with pytest.raises(DomainError) as erro:
        convocar(edital, fx.gestor, inscricoes[0].id, **pedido)
    assert erro.value.code == orientacao.A_COMISSAO_NAO_DISSE
    assert "regularizar" in erro.value.detail
    convocar(
        edital,
        fx.gestor,
        inscricoes[0].id,
        idempotency_key="217-reg-2",
        orientacao=orientacao.Orientacao(tipo="OUTRO_CANAL", o_que_fazer="Enviar o laudo"),
        **pedido,
    )
    visto = aplicacao.da_convocacao(Convocacao.objects.get())
    assert visto.a_comissao_diz and visto.orientacao.o_que_fazer == "Enviar o laudo"


# --- Exigir não é receber arquivo (US1) -----------------------------------------------------------


def test_o_envio_pelo_portal_e_recusado_e_o_aceite_passa_sem_arquivo(fx):
    """CA-3, CA-4, SC-5805, E2E-2: a lista é gravada igual, e nada é pedido como arquivo."""
    cenario = a.montar(fx, a.do_balcao(), prefixo="217-e", documentos=d.documentos_do_aluno())
    assert len(documentos.leitura_da_chamada(cenario.convocacao).pedidos) == 4
    with pytest.raises(DomainError) as erro:
        d.apresentar(cenario.pessoa, cenario.convocacao, d.HISTORICO)
    assert erro.value.code == nomes.DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL
    assert not d.item(cenario.convocacao, d.HISTORICO).apresentacoes.exists()
    with pytest.raises(DomainError) as erro:
        d.conferir(fx.gestor, cenario.convocacao, d.HISTORICO, "PENDENTE", chave="x", motivo="Fal")
    assert erro.value.code == nomes.DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL
    d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="217-aceite")


@pytest.mark.parametrize("requerimento", [False, True], ids=["documentos", "e requerimento"])
def test_quem_entrega_no_balcao_fica_fora_do_lote(fx, requerimento):
    """FR-12054, CA-5: nem com o Requerimento por enviar, porque a pessoa pode ter ido."""
    cenario = a.vencido(
        a.montar(
            fx,
            a.do_balcao(),
            prefixo="217-l",
            documentos=d.documentos_do_aluno(),
            requerimento=requerimento,
        )
    )
    resposta = resposta_da(cenario.convocacao)
    assert resposta.situacao == respostas.INDETERMINADA and resposta.atende_por_outro_meio
    with cenario.relogio():
        previa = fluxo.previa_dos_vencidos(
            edital=cenario.edital, perfil_id=a_perfil(cenario), marco_id=a_marco(cenario)
        )
    assert not previa["linhas"] and previa["fora"]["outroMeio"] == 1


def a_perfil(cenario):
    return cenario.convocacao.perfil_id


def a_marco(cenario):
    return cenario.convocacao.marco_id


def test_o_requerimento_continua_impedindo_o_aceite(fx):
    """FR-12005, contrato dos comandos."""
    cenario = a.montar(
        fx,
        a.do_balcao(),
        prefixo="217-q",
        documentos=d.documentos_do_aluno(),
        requerimento=True,
    )
    with pytest.raises(DomainError) as erro:
        d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="217-q")
    assert erro.value.code == nomes.REQUERIMENTO_NAO_ENVIADO
    j.enviar_requerimento(cenario.pessoa)
    d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="217-q2")


def test_o_aproveitado_da_inscricao_se_confere_como_sempre(fx):
    """FR-12058, CA-14: ele tem arquivo, e espera a comissão em qualquer forma."""
    c = a.certame(
        fx,
        a.do_balcao(),
        prefixo="217-ap",
        documentos=d.documentos_do_certificado(),
        documentos_da_inscricao=(d.IDENTIDADE, d.CERTIFICADO),
    )
    cenario = a.convocar(c, fx, prefixo="217-ap")
    assert resposta_da(cenario.convocacao).situacao == respostas.NA_COMISSAO
    d.conferir(
        fx.gestor, cenario.convocacao, d.CERTIFICADO_NA_CONVOCACAO, "CONFORME", chave="217-ap-c"
    )
    assert resposta_da(cenario.convocacao).situacao != respostas.NA_COMISSAO


# --- Nada a fazer (US2) ---------------------------------------------------------------------------


def test_nada_a_fazer_recusa_o_nao_atendimento_e_admite_o_aceite(fx):
    """FR-12055, E2E-3."""
    cenario = a.vencido(a.montar(fx, a.Declaracao(a.NADA), prefixo="217-n"))
    assert resposta_da(cenario.convocacao).situacao == respostas.NADA_A_ATENDER
    with cenario.relogio():
        with pytest.raises(DomainError) as erro:
            d.desfechar(
                cenario.edital, fx.gestor, cenario.convocacao, nomes.NAO_ATENDIMENTO, chave="217-n1"
            )
        assert erro.value.code == nomes.NAO_ATENDIMENTO_COM_RESPOSTA
        d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="217-n2")


# --- As outras respostas e o acervo ---------------------------------------------------------------


@pytest.mark.parametrize("declaracao", [a.Declaracao(a.PELO_PORTAL), None], ids=["GPS", "acervo"])
def test_pelo_gps_e_sem_declaracao_tudo_e_como_antes(fx, declaracao):
    """FR-12056, FR-12024, P-17: envio, conferência e lote."""
    cenario = a.montar(fx, declaracao, prefixo="217-g", documentos=d.documentos_do_aluno())
    visto = lido(cenario)
    assert visto.recebe_arquivo and visto.orientacao is None
    assert resposta_da(cenario.convocacao).situacao == respostas.SEM_RESPOSTA
    d.apresentar(cenario.pessoa, cenario.convocacao, d.HISTORICO)
    with pytest.raises(DomainError) as erro:
        d.desfechar(cenario.edital, fx.gestor, cenario.convocacao, nomes.ACEITE, chave="217-g")
    assert erro.value.code == nomes.DOCUMENTOS_NAO_CONFERIDOS


def test_a_trilha_diz_que_a_forma_e_do_edital(fx):
    cenario = a.montar(
        fx,
        a.do_balcao(),
        prefixo="217-t",
        documentos=d.documentos_do_aluno(),
        orientacao=COM_HORARIO,
    )
    razao = RegistroAuditoria.objects.get(aggregate_id=cenario.convocacao.id).reason
    assert "Orientação de atendimento: Como o Edital define" in razao
