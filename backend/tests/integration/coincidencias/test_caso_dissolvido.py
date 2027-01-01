"""O caso dissolvido pelo cancelamento: os registros ficam, e nada novo se faz nele (190, FR-9226).

Maria e João enviam com o mesmo CPF e o caso abre; João cancela, e o caso fica com uma identidade
só. Daí em diante a comissão não instrui nem decide — na tela e no servidor —, e Maria não é mais
cobrada por uma identificação. Se outro envio com o mesmo CPF chegar, o caso volta sozinho.
"""

import re

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import decisao, evidencias, instrucao
from processo_seletivo.coincidencias.application.selectors import (
    _carregar,
    estado_do_caso,
    fila,
    prazo_do_caso,
)
from processo_seletivo.coincidencias.domain.estados import EstadoDoCaso
from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    ConsultaCadastral,
    ManifestacaoDoCaso,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import acrescentar_inscricao, caso_com_solicitacao
from tests.conftest import ator_institucional
from tests.fixtures.arquivo_pdf import pdf_de
from tests.fixtures.cancelamento import cancelar
from tests.fixtures.candidato import JOAO, MARIA
from tests.fixtures.candidato import identificar as entrar_no_portal
from tests.interface.conftest import identificar as entrar_na_gestao

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

GESTOR = ator_institucional("bruno.gestor", "comissao:gerir")


@pytest.fixture
def cenario(selecao, candidatos_registrados):
    """O caso aberto com duas identidades, e já dissolvido pelo cancelamento de João."""
    cenario = caso_com_solicitacao(selecao, outra_identidade=None)
    da_de_joao = acrescentar_inscricao(cenario, subject=JOAO.subject)
    assert cancelar(da_de_joao, identidade=JOAO).cancelada
    return cenario


def _caso(cenario):
    (caso,) = _carregar(type(cenario.caso).objects.filter(pk=cenario.caso.pk))
    return caso


def _recusa(executar):
    with pytest.raises(DomainError) as recusa:
        executar()
    assert recusa.value.code == "case_dissolved"
    assert recusa.value.status == 409


# ---------------------------------------------------------------------------
# A comissão: nada novo no servidor
# ---------------------------------------------------------------------------


def test_nenhum_ato_de_instrucao_entra_no_caso_dissolvido(cenario):
    caso = _caso(cenario)
    assert estado_do_caso(caso) == EstadoDoCaso.DISSOLVIDO
    revisao = caso.revisao

    _recusa(
        lambda: instrucao.registrar_consulta(
            ator=GESTOR, caso=caso, resultado=ConsultaCadastral.Resultado.values[0]
        )
    )
    _recusa(
        lambda: instrucao.registrar_manifestacao(
            ator=GESTOR,
            caso=caso,
            identity_subject=MARIA.subject,
            natureza=ManifestacaoDoCaso.Natureza.values[0],
            resumo_do_contato="Contato por telefone.",
            recebida_em=timezone.now(),
        )
    )
    _recusa(
        lambda: instrucao.solicitar_complementacao(
            ator=GESTOR, caso=caso, identity_subject=MARIA.subject
        )
    )

    caso.refresh_from_db()
    assert caso.revisao == revisao
    assert not caso.consultas.exists() and not caso.manifestacoes.exists()


def test_nao_se_decide_um_caso_dissolvido(cenario):
    conclusoes = {
        MARIA.subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": (
                ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.COMPATIVEL
            ),
        }
    }

    _recusa(lambda: decisao.preparar(ator=GESTOR, caso=_caso(cenario), conclusoes=conclusoes))


def test_na_fila_o_dissolvido_nao_tem_prazo(cenario):
    caso = _caso(cenario)

    assert prazo_do_caso(caso) is None
    (linha,) = fila(
        ator=GESTOR, processo_id=caso.edital.processo_id, edital_id=caso.edital_id
    ).object_list
    assert linha.estado == EstadoDoCaso.DISSOLVIDO and linha.prazo is None


def test_o_detalhe_explica_e_nao_oferece_acao(cenario, client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    entrar_na_gestao(client, "bruno.gestor", ["gestor"])
    caso = cenario.caso
    url = reverse(
        "interface:coincidencias-detalhe", args=[caso.edital.processo_id, caso.edital_id, caso.id]
    )

    corpo = re.sub(r"\s+", " ", client.get(url).content.decode())

    assert "Caso dissolvido." in corpo
    assert "Cancelada pela titular:" in corpo
    assert "volta a ser analisado" in corpo
    for acao in ("Solicitar complementação", "Registrar consulta", "Registrar manifestação"):
        assert acao not in corpo
    assert "Gerar prévia" not in corpo and "Decisão institucional" not in corpo

    # Nem pelo formulário montado à mão: a recusa é do servidor.
    resposta = client.post(url, {"acao": "manifestacao", "identidade": MARIA.subject})
    assert resposta.status_code == 409
    assert not caso.manifestacoes.exists()


def test_sem_caso_em_aberto_o_edital_ainda_leva_a_fila(cenario, client, settings):
    """O dissolvido não é trabalho, mas continua consultável: o caminho até ele não some."""
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    entrar_na_gestao(client, "gustavo.gestor", ["gestor"])
    caso = cenario.caso

    corpo = client.get(reverse("interface:detalhe", args=[caso.edital_id])).content.decode()

    assert "Coincidências de CPF (nenhum em aberto)" in corpo
    assert (
        reverse("interface:coincidencias-fila", args=[caso.edital.processo_id, caso.edital_id])
        in corpo
    )


# ---------------------------------------------------------------------------
# A candidata: nada a enviar
# ---------------------------------------------------------------------------


def test_a_candidata_que_ficou_nao_e_mais_cobrada(cenario, client):
    inscricao = cenario.inscricao
    agora = timezone.now()

    assert (
        evidencias.acoes_por_inscricao([inscricao], identity_subject=MARIA.subject, agora=agora)
        == {}
    )

    entrar_no_portal(client, MARIA)
    corpo = client.get(reverse("portal:identificacao", args=[inscricao.id])).content.decode()
    assert "não precisa mais de identificação" in corpo
    assert "Enviar documento" not in corpo
    # Sem dizer por quê: o motivo é o cancelamento de outra conta com o mesmo CPF.
    assert "cancel" not in re.sub(r"<[^>]+>", " ", corpo).lower()


def test_o_envio_do_documento_e_recusado(cenario):
    _recusa(
        lambda: evidencias.enviar(
            solicitacao=cenario.solicitacao,
            identity_subject=MARIA.subject,
            tipo=evidencias.EvidenciaDeIdentificacao.Tipo.values[0],
            arquivo=SimpleUploadedFile("documento.pdf", pdf_de(), content_type="application/pdf"),
        )
    )
    assert not cenario.solicitacao.evidencias.exists()


# ---------------------------------------------------------------------------
# A volta: outro envio com o mesmo CPF
# ---------------------------------------------------------------------------


def test_outro_envio_com_o_mesmo_cpf_devolve_o_caso(cenario):
    acrescentar_inscricao(cenario, subject="cand:terceira-identidade", segundos=5)

    caso = _caso(cenario)

    assert estado_do_caso(caso) != EstadoDoCaso.DISSOLVIDO
    assert prazo_do_caso(caso) is not None
    assert (
        Inscricao.objects.filter(
            edital=caso.edital, cpf_normalizado=caso.cpf_normalizado, status="SUBMETIDA"
        ).count()
        == 2
    )
    # E a comissão volta a poder registrar.
    instrucao.registrar_consulta(
        ator=GESTOR, caso=caso, resultado=ConsultaCadastral.Resultado.values[0]
    )


def test_a_decisao_de_um_caso_que_se_dissolveu_nao_tira_o_efeito(selecao, candidatos_registrados):
    """Decidido e depois dissolvido: para o certame a inscrição voltou a valer, e o portal a dizia
    substituída, sem oferecer o recurso que o comando aceitaria."""
    from processo_seletivo.coincidencias.application import decisao
    from processo_seletivo.coincidencias.application.participacao import (
        aferir,
        efeitos_para_identidade,
        perdeu_o_efeito,
    )
    from processo_seletivo.coincidencias.models import ConclusaoDaIdentidade as Conclusao

    cenario = caso_com_solicitacao(selecao, outra_identidade=None)
    da_de_joao = acrescentar_inscricao(cenario, subject=JOAO.subject)
    conclusoes = {
        inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": Conclusao.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": (
                Conclusao.CompatibilidadeDaIdentificacao.COMPATIVEL
            ),
        }
        for inscricao in (cenario.inscricao, da_de_joao)
    }
    decisao.confirmar(
        ator=GESTOR,
        caso=cenario.caso,
        previa=decisao.preparar(ator=GESTOR, caso=cenario.caso, conclusoes=conclusoes),
        fundamentacao="Documentos conferidos.",
    )
    assert perdeu_o_efeito(cenario.inscricao)

    assert cancelar(da_de_joao, identidade=JOAO).cancelada

    afericao = aferir(edital_id=selecao.id, instante=timezone.now())
    assert cenario.inscricao.pk in afericao.inscricoes_efetivas
    assert not perdeu_o_efeito(cenario.inscricao)
    assert not efeitos_para_identidade(
        inscricoes=[cenario.inscricao], identity_subject=cenario.inscricao.identity_subject
    )
