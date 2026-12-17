"""O ato de suspensão: o que ele grava, o que ele recusa e o que ele não toca (194, US1).

Os casos chamam a aplicação diretamente, sem tela, e por isso provam a regra para qualquer caminho
que um dia chegue a ela (FR-9600 a FR-9605, FR-9620, FR-9673, FR-9679).
"""

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.application import suspensao_atos as atos
from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from processo_seletivo.inscricoes.domain.suspensao import SUSPENDER_INSCRICOES
from processo_seletivo.inscricoes.models import Inscricao, SuspensaoDasInscricoes
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.cancelamento import DECLARACOES, enviar, preencher
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_DOCENTE
from tests.fixtures.suspensao import AUTORIDADE, MOTIVO, gestor, retomar, suspender

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _recusa(funcao, **argumentos):
    with pytest.raises(DomainError) as recusa:
        funcao(**argumentos)
    return recusa.value


def test_o_ato_grava_o_que_o_modelo_de_dados_diz(selecao, candidatos_registrados):
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    enviar(abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE))

    declarado = suspender(selecao)

    ato = SuspensaoDasInscricoes.objects.get(pk=declarado["id"])
    assert ato.numero == 1
    assert ato.motivo == MOTIVO
    assert str(ato.signatario_id) == AUTORIDADE
    assert ato.rascunhos_alcancados == 1
    assert ato.inscricoes_alcancadas == 1
    assert bytes(ato.documento).startswith(b"%PDF")
    assert ato.termino_publicado is not None
    assert RegistroAuditoria.objects.filter(
        aggregate_id=ato.pk, operation=SUSPENDER_INSCRICOES
    ).exists()


def test_nenhuma_data_nem_inscricao_muda(selecao, candidatos_registrados):
    """SC-3404: o Cronograma da versão vigente e as inscrições são os mesmos antes e depois."""
    enviada = enviar(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    )
    antes = effective_version(edital_id=selecao.id).content["schedule"]

    suspender(selecao)

    assert effective_version(edital_id=selecao.id).content["schedule"] == antes
    assert Inscricao.objects.get(pk=enviada.pk).status == Inscricao.Status.SUBMETIDA
    selecao.refresh_from_db()
    assert selecao.status == "PUBLICADO"


def test_suspensas_o_recebimento_para(selecao, candidatos_registrados):
    """FR-9620: abrir, gravar e enviar recusam, com a frase da suspensão."""
    rascunho = preencher(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    )

    suspender(selecao)

    abrir = _recusa(
        abrir_inscricao, identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE
    )
    gravar = _recusa(gravar_dados, identidade=MARIA, inscricao=rascunho, dados={"nome": "Maria"})
    envio = _recusa(
        enviar_inscricao,
        identidade=MARIA,
        inscricao=rascunho,
        declaracoes=DECLARACOES,
        idempotency_key="envio-suspenso",
    )
    for recusa in (abrir, gravar, envio):
        assert recusa.code == "registration_closed"
        assert "suspensas desde" in recusa.detail
    assert Inscricao.objects.get(pk=rascunho.pk).status == Inscricao.Status.RASCUNHO


def test_retomadas_o_mesmo_rascunho_e_enviado(selecao, candidatos_registrados):
    """US2: o rascunho guardado volta inteiro, e o envio passa."""
    rascunho = preencher(
        abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    )
    suspender(selecao)
    retomar(selecao)

    enviada = enviar_inscricao(
        identidade=MARIA, inscricao=rascunho, declaracoes=DECLARACOES, idempotency_key="volta"
    )

    assert enviada.status == Inscricao.Status.SUBMETIDA


def test_a_segunda_suspensao_aberta_e_recusada(selecao):
    suspender(selecao)

    recusa = _recusa(
        atos.previa_da_suspensao,
        actor=gestor(),
        edital_id=selecao.id,
        motivo=MOTIVO,
        autoridade_id=AUTORIDADE,
    )

    assert recusa.code == "ja_suspensas"


def test_sem_periodo_designado_nao_ha_o_que_suspender(edital_publicado_sem_periodo):
    recusa = _recusa(
        atos.previa_da_suspensao,
        actor=gestor(),
        edital_id=edital_publicado_sem_periodo.id,
        motivo=MOTIVO,
        autoridade_id=AUTORIDADE,
    )

    assert recusa.code == "nada_a_suspender"
    assert "não recebe inscrições pelo GPS" in recusa.detail


def test_a_previa_desatualizada_recusa(selecao):
    """FR-9679: o motivo mudou depois da prévia."""
    previa = atos.previa_da_suspensao(
        actor=gestor(), edital_id=selecao.id, motivo=MOTIVO, autoridade_id=AUTORIDADE
    )

    recusa = _recusa(
        atos.suspender,
        actor=gestor(),
        edital_id=selecao.id,
        motivo=MOTIVO + " Outro.",
        autoridade_id=AUTORIDADE,
        assinatura=previa.assinatura,
        idempotency_key="desatualizada",
    )

    assert recusa.code == "previa_desatualizada"
    assert not SuspensaoDasInscricoes.objects.exists()


@pytest.mark.parametrize(
    ("motivo", "codigo"),
    [
        ("curto", "motivo_invalido"),
        ("x" * 1001, "motivo_invalido"),
        ("Pedido da candidata de CPF 529.982.247-25 em análise.", "motivo_com_cpf"),
    ],
)
def test_o_motivo_e_conferido(selecao, motivo, codigo):
    """FR-9603, FR-9684: tamanho e CPF, na publicação."""
    previa = atos.previa_da_suspensao(
        actor=gestor(), edital_id=selecao.id, motivo=motivo, autoridade_id=AUTORIDADE
    )
    assert previa.problemas

    recusa = _recusa(
        atos.suspender,
        actor=gestor(),
        edital_id=selecao.id,
        motivo=motivo,
        autoridade_id=AUTORIDADE,
        assinatura=previa.assinatura,
        idempotency_key=f"motivo-{codigo}-{len(motivo)}",
    )

    assert recusa.code == codigo


def test_a_repeticao_do_pedido_devolve_o_mesmo_ato(selecao):
    """FR-9671: o duplo clique — a mesma prévia e a mesma chave — não faz segundo ato."""
    previa = atos.previa_da_suspensao(
        actor=gestor(), edital_id=selecao.id, motivo=MOTIVO, autoridade_id=AUTORIDADE
    )
    pedido = {
        "actor": gestor(),
        "edital_id": selecao.id,
        "motivo": MOTIVO,
        "autoridade_id": AUTORIDADE,
        "assinatura": previa.assinatura,
        "idempotency_key": "duplo",
    }
    primeiro = atos.suspender(**pedido)
    segundo = atos.suspender(**pedido)

    assert primeiro == segundo
    assert SuspensaoDasInscricoes.objects.count() == 1


def test_sem_a_capacidade_no_escopo_e_403_e_fora_dele_404(selecao):
    """FR-9680, FR-9681."""
    sem_capacidade = ator_institucional("ana.elaboradora", "comunicado:elaborar")
    de_outra_unidade = ator_institucional("gustavo.gestor", "inscricoes:suspender", escopo="outra")

    sem = _recusa(
        atos.previa_da_suspensao,
        actor=sem_capacidade,
        edital_id=selecao.id,
        motivo=MOTIVO,
        autoridade_id=AUTORIDADE,
    )
    fora = _recusa(
        atos.previa_da_suspensao,
        actor=de_outra_unidade,
        edital_id=selecao.id,
        motivo=MOTIVO,
        autoridade_id=AUTORIDADE,
    )

    assert sem.status == 403
    assert fora.status == 404


def test_com_a_chave_desligada_as_acoes_somem_e_a_suspensao_continua(selecao, settings):
    """FR-9692, FR-9693: desligar não retoma."""
    suspender(selecao)
    settings.SUSPENSAO_DAS_INSCRICOES = False

    recusa = _recusa(
        atos.previa_da_retomada,
        actor=gestor(),
        edital_id=selecao.id,
        motivo=MOTIVO,
        autoridade_id=AUTORIDADE,
    )

    assert recusa.status == 404
    assert atos.suspensao_aberta(selecao.id) is not None


def test_rascunho_aberto_depois_da_previa_recusa_a_publicacao(selecao, candidatos_registrados):
    """FR-9679: a prévia disse quantos seriam avisados; mudou, a pessoa confere de novo."""
    ator = gestor()
    previa = atos.previa_da_suspensao(
        actor=ator, edital_id=selecao.id, motivo=MOTIVO, autoridade_id=AUTORIDADE
    )
    abrir_inscricao(identidade=JOAO, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)

    with pytest.raises(DomainError) as recusa:
        atos.suspender(
            actor=ator,
            edital_id=selecao.id,
            motivo=MOTIVO,
            autoridade_id=AUTORIDADE,
            assinatura=previa.assinatura,
            idempotency_key="s-depois-da-previa",
        )

    assert recusa.value.code == "previa_desatualizada"
    assert not SuspensaoDasInscricoes.objects.exists()
