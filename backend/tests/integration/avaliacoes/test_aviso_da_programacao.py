"""Avisar quem avalia, e depois só quem teve mudança (179, US4 e US5, SC-2847, SC-2848).

Oito pessoas em duas bancas, das 08:00 às 08:45: a Ana avalia a Banca 01, e o Bruno, a Banca 02.
"""

from uuid import uuid4

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.utils import timezone

from processo_seletivo.agendamento.application import atos_individuais, leitura
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avaliacoes.application import aviso_da_programacao as app
from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.application.interromper import interromper
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso, InterrupcaoDoAviso
from processo_seletivo.comissoes.models import AlocacaoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.avaliacoes_com_agenda import agenda, atribuir, comissao, conta, por_sessao
from tests.fixtures.comissao import inscrever
from tests.fixtures.correio import recusa, usar
from tests.fixtures.correio_falso import correio_falso  # noqa: F401

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("relogio_da_agenda_179")]

LINK = "https://gps.exemplo.test/gestao/minhas-etapas/e/t"


def despachadas():
    """Despacha, e devolve as mensagens a quem avalia que saíram agora.

    A fila é uma só: os avisos da agenda, aos candidatos, saem na mesma execução.
    """
    antes = len(mail.outbox)
    despachar()
    return [m for m in mail.outbox[antes:] if "programação de entrevistas" in m.subject]


class Cena:
    def __init__(self, gestor, edital, etapa):
        self.gestor, self.edital, self.etapa = gestor, edital, etapa
        inscrever(edital, 8)
        agenda(gestor, edital, etapa, quantas_bancas=2)
        self.membros = comissao(gestor, edital, etapa, ["ana", "bruno", "carla"])
        self.banca1, self.banca2 = (v for _, v in sorted(por_sessao(edital, etapa).items()))
        atribuir(gestor, edital, etapa, [self.membros["ana"]], self.banca1, chave="ana")
        atribuir(gestor, edital, etapa, [self.membros["bruno"]], self.banca2, chave="bruno")

    def situacoes(self):
        return {p.subject: p.situacao for p in app.situacao(self.edital, self.etapa)}

    def pessoa(self, subject):
        return next(p for p in app.situacao(self.edital, self.etapa) if p.subject == subject)

    def avisar(self, *, assinatura=None, chave=None, actor=None):
        if assinatura is None:
            assinatura = app.assinatura_do_alcance(app.situacao(self.edital, self.etapa))
        return app.avisar(
            actor=actor or self.gestor,
            edital=self.edital,
            etapa_id=self.etapa,
            assinatura=assinatura,
            link=LINK,
            idempotency_key=chave or uuid4().hex,
        )

    def remarcar(self, inscricao, indice=0):
        agenda_ = leitura.agenda_da_etapa(self.edital, self.etapa)
        livre = leitura.montagem(self.edital, self.etapa, agenda_).livres[indice]
        atos_individuais.remarcar(
            actor=self.gestor,
            edital=self.edital,
            etapa_id=self.etapa,
            inscricao_id=inscricao.id,
            inicio=livre.inicio,
            banca_id=livre.banca_id,
            motivo="falha de conexão",
            idempotency_key=uuid4().hex,
        )

    def trocar(self, inscricao, de, para):
        Atribuicao.objects.filter(membro=self.membros[de], inscricao=inscricao).update(
            ativo=False, inativado_em=timezone.now(), inativado_por="teste"
        )
        atribuir(
            self.gestor,
            self.edital,
            self.etapa,
            [self.membros[para]],
            [inscricao],
            chave=uuid4().hex,
        )


@pytest.fixture
def cena(gestor, edital_a, etapa_a2):
    return Cena(gestor, edital_a, etapa_a2)


@pytest.fixture
def com_contas(cena):
    for subject in ("ana", "bruno", "carla"):
        conta(subject)
    return cena


# --- quem recebe ----------------------------------------------------------------------------------


def test_cada_pessoa_na_sua_situacao(cena, edital_a, etapa_a2):
    """A conta é a do identificador; sem ela, sem e-mail ou suspensa, a pessoa é nomeada."""
    assert cena.situacoes() == {"ana": app.SEM_EMAIL, "bruno": app.SEM_EMAIL}
    da_ana = conta("ana")
    conta("bruno", email="")
    assert cena.situacoes() == {"ana": app.A_AVISAR, "bruno": app.SEM_EMAIL}
    type(da_ana).objects.filter(pk=da_ana.pk).update(is_active=False)
    assert cena.situacoes()["ana"] == app.SUSPENSA
    assert "carla" not in cena.situacoes(), "alocada sem entrevista não tem programação"


def test_quem_a_unidade_suspendeu_tambem_nao_recebe(cena):
    """249, FR-15218: a suspensão só na unidade do Edital, com a conta ativa."""
    from processo_seletivo.seguranca.models import SuspensaoNaUnidade

    ana = conta("ana")
    comum = {"pessoa": ana, "suspensa_em": timezone.now(), "suspensa_por": "t", "motivo": "m"}
    SuspensaoNaUnidade.objects.create(escopo="outra-unidade", **comum)
    assert cena.situacoes()["ana"] != app.SUSPENSA
    SuspensaoNaUnidade.objects.create(escopo=cena.edital.institution_scope, **comum)
    assert cena.situacoes()["ana"] == app.SUSPENSA


def test_quem_saiu_da_etapa_com_entrevistas_distribuidas_e_nomeado(com_contas, etapa_a2):
    AlocacaoEtapa.objects.filter(membro=com_contas.membros["ana"]).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    assert com_contas.situacoes()["ana"] == app.FORA_DA_ETAPA


def test_quem_esta_em_conflito_fica_fora_ate_resolver(com_contas):
    # Gravada por fora: o lote recusaria a segunda entrevista no mesmo horário.
    Atribuicao.objects.create(
        membro=com_contas.membros["ana"],
        edital=com_contas.edital,
        etapa_id=com_contas.etapa,
        inscricao=com_contas.banca2[0],
        criado_em=timezone.now(),
        criado_por="teste",
    )
    assert com_contas.situacoes() == {"ana": app.COM_CONFLITO, "bruno": app.A_AVISAR}
    assert com_contas.avisar() == 1
    assert com_contas.pessoa("ana").ultimo is None


def test_a_agenda_em_montagem_nao_e_programacao_de_ninguem(gestor, edital_a, etapa_a2):
    inscrever(edital_a, 2)
    agenda(gestor, edital_a, etapa_a2, publicar=False)
    membros = comissao(gestor, edital_a, etapa_a2, ["ana"])
    (pessoas,) = por_sessao(edital_a, etapa_a2).values()
    atribuir(gestor, edital_a, etapa_a2, [membros["ana"]], pessoas, chave="antes")
    assert app.situacao(edital_a, etapa_a2) == []


def test_depois_da_ultima_entrevista_nao_ha_o_que_avisar(com_contas):
    depois = timezone.now() + timezone.timedelta(days=5)
    situacoes = {
        p.situacao for p in app.situacao(com_contas.edital, com_contas.etapa, agora=depois)
    }
    assert situacoes == {app.JA_ACONTECEU}


# --- o gesto --------------------------------------------------------------------------------------


def test_uma_mensagem_a_cada_pessoa_e_nenhum_dado_de_candidato(com_contas):
    assert com_contas.avisar() == 2
    assert not mail.outbox, "o gesto põe na fila; quem envia é o despacho"
    assert com_contas.situacoes() == {"ana": app.AVISO_NA_FILA, "bruno": app.AVISO_NA_FILA}

    mensagens = despachadas()

    assert sorted(m.to[0] for m in mensagens) == ["ana@exemplo.test", "bruno@exemplo.test"]
    da_ana = next(m for m in mensagens if m.to == ["ana@exemplo.test"])
    assert da_ana.body.startswith("Olá, Ana Lima.")
    assert "4 entrevistas, em 23/11/2026 (Banca 01)" in da_ana.body
    assert LINK in da_ana.body
    for mensagem in mensagens:
        tudo = mensagem.subject + mensagem.body + mensagem.alternatives[0][0]
        assert "sala.exemplo" not in tudo
        for inscricao in com_contas.banca1 + com_contas.banca2:
            for dado in (inscricao.nome, inscricao.protocolo, inscricao.cpf, inscricao.email):
                assert not dado or dado not in tudo
    assert com_contas.situacoes() == {"ana": app.AVISADA, "bruno": app.AVISADA}


def test_repetir_sem_mudanca_nao_cria_aviso(com_contas):
    assinatura = app.assinatura_do_alcance(app.situacao(com_contas.edital, com_contas.etapa))
    com_contas.avisar(assinatura=assinatura, chave="um")
    assert com_contas.avisar(assinatura=assinatura, chave="um") == 2, "a mesma chave, o mesmo ato"
    with pytest.raises(DomainError) as recusa:
        com_contas.avisar(assinatura=assinatura, chave="outra")
    assert recusa.value.code == app.ALCANCE_MUDOU
    assert Aviso.objects.filter(origem=nomes.PROGRAMACAO).count() == 2


def test_o_alcance_que_mudou_desde_a_tela_e_recusado(com_contas):
    assinatura = app.assinatura_do_alcance(app.situacao(com_contas.edital, com_contas.etapa))
    com_contas.remarcar(com_contas.banca1[0])
    with pytest.raises(DomainError) as recusa:
        com_contas.avisar(assinatura=assinatura)
    assert (recusa.value.code, recusa.value.status) == (app.ALCANCE_MUDOU, 409)
    assert not Aviso.objects.filter(origem=nomes.PROGRAMACAO).exists()


def test_desligado_ou_sem_gerir_a_comissao_nao_avisa(com_contas, settings):
    with pytest.raises(DomainError) as recusa:
        com_contas.avisar(actor=ator_institucional("estranho", "aviso:enviar"))
    assert recusa.value.status == 404
    settings.AVISOS_AOS_CANDIDATOS = False
    with pytest.raises(DomainError) as recusa:
        com_contas.avisar()
    assert recusa.value.code == nomes.AVISO_ENVIO_DESABILITADO


def test_a_trilha_diz_quem_e_nunca_o_endereco(com_contas):
    com_contas.avisar()
    evento = RegistroAuditoria.objects.get(operation=app.OPERACAO_AVISAR)
    assert evento.detalhe == {"quantos": 2, "pessoas": ["ana", "bruno"]}
    assert "@" not in f"{evento.reason}{evento.detalhe}"


# --- só quem teve mudança -------------------------------------------------------------------------


def test_a_remarcacao_e_a_troca_marcam_so_quem_mudou_e_uma_mensagem_basta(com_contas):
    com_contas.avisar()
    despachar()
    for _ in range(3):
        com_contas.remarcar(com_contas.banca1[0])
    assert com_contas.situacoes() == {"ana": app.MUDOU, "bruno": app.AVISADA}

    assert com_contas.avisar() == 1
    (mensagem,) = despachadas()
    assert mensagem.to == ["ana@exemplo.test"]
    assert mensagem.subject.startswith("Sua programação de entrevistas mudou")
    assert com_contas.situacoes() == {"ana": app.AVISADA, "bruno": app.AVISADA}

    com_contas.trocar(com_contas.banca2[0], "bruno", "carla")
    assert com_contas.situacoes() == {
        "ana": app.AVISADA,
        "bruno": app.MUDOU,
        "carla": app.A_AVISAR,
    }


def test_a_mudanca_desfeita_desfaz_a_marca(com_contas):
    com_contas.avisar()
    despachar()
    com_contas.trocar(com_contas.banca1[0], "ana", "carla")
    assert com_contas.situacoes()["ana"] == app.MUDOU
    com_contas.trocar(com_contas.banca1[0], "carla", "ana")
    assert com_contas.situacoes() == {"ana": app.AVISADA, "bruno": app.AVISADA}


# --- quem foi avisado e ficou sem entrevista (227, FR-12920) --------------------------------------


@pytest.fixture
def ana_avisada(com_contas):
    com_contas.avisar()
    despachar()
    return com_contas


def _tirar_tudo(cena, inscricoes=None):
    for inscricao in inscricoes or cena.banca1:
        cena.trocar(inscricao, "ana", "carla")


def _para_a_ana():
    antes = len(mail.outbox)
    despachar()
    return [m for m in mail.outbox[antes:] if m.to == ["ana@exemplo.test"]]


def _retirar(modelo, **quem):
    modelo.objects.filter(**quem).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )


def test_quem_ficou_sem_entrevista_recebe_uma_vez_e_volta_a_receber_se_voltar_a_ter(ana_avisada):
    cena = ana_avisada
    _tirar_tudo(cena)
    pessoa = cena.pessoa("ana")
    assert (pessoa.situacao, pessoa.recebe, pessoa.fora) == (app.SEM_ENTREVISTA, True, False)
    assert "dizia que tinha" in pessoa.frase

    assert cena.avisar() == 2, "a Ana, e a Carla, que ficou com as entrevistas"
    (mensagem,) = _para_a_ana()
    assert mensagem.subject.startswith("Você não tem mais entrevistas: ")
    assert "Desconsidere a programação do aviso de 22/11/2026." in mensagem.body
    assert LINK not in mensagem.body, "quem saiu da Etapa não abriria a programação"

    pessoa = cena.pessoa("ana")
    assert (pessoa.situacao, pessoa.recebe) == (app.AVISADA, False)
    assert "não tem mais entrevista nesta Etapa" in pessoa.frase

    cena.trocar(cena.banca1[0], "carla", "ana")
    assert cena.situacoes()["ana"] == app.MUDOU
    cena.avisar()
    (mensagem,) = _para_a_ana()
    assert "Agora: 1 entrevista" in mensagem.body


def _as(hora, minuto):
    return timezone.datetime(2026, 11, 23, hora, minuto, tzinfo=leitura.zona())


def _da_ana(cena, agora):
    pessoas = app.situacao(cena.edital, cena.etapa, agora=agora)
    return next(p.situacao for p in pessoas if p.subject == "ana")


def test_as_entrevistas_do_aviso_que_ja_aconteceram_nao_se_desdizem(ana_avisada):
    """O que vale é o horário que o aviso dizia, e não o de uma remarcação posterior a ele."""
    ana_avisada.remarcar(ana_avisada.banca1[0])
    _tirar_tudo(ana_avisada)
    assert _da_ana(ana_avisada, _as(8, 40)) == app.SEM_ENTREVISTA
    assert _da_ana(ana_avisada, _as(8, 58)) == app.JA_ACONTECEU


def test_quem_ja_fez_uma_e_perdeu_as_seguintes_tambem_recebe(ana_avisada):
    """FR-12920: sem nenhuma **ainda por acontecer**, e não sem nenhuma."""
    _tirar_tudo(ana_avisada, ana_avisada.banca1[1:])
    assert _da_ana(ana_avisada, _as(8, 5)) == app.MUDOU
    assert _da_ana(ana_avisada, _as(8, 12)) == app.SEM_ENTREVISTA


def test_quem_ja_leu_que_nao_tem_mais_nao_recebe_de_novo_ao_voltar_so_com_a_feita(ana_avisada):
    """Saiu da Etapa, foi avisada, e voltou só com a entrevista que já aconteceu."""
    alocacao = AlocacaoEtapa.objects.get(membro=ana_avisada.membros["ana"], ativo=True)
    _retirar(AlocacaoEtapa, pk=alocacao.pk)
    ana_avisada.avisar()
    (mensagem,) = _para_a_ana()
    assert mensagem.subject.startswith("Você não tem mais entrevistas")

    _tirar_tudo(ana_avisada, ana_avisada.banca1[1:])
    AlocacaoEtapa.objects.filter(pk=alocacao.pk).update(
        ativo=True, inativado_em=None, inativado_por=""
    )
    assert _da_ana(ana_avisada, _as(8, 12)) == app.JA_ACONTECEU


@pytest.mark.parametrize("saiu_de", ["Etapa", "comissão"])
def test_quem_saiu_da_etapa_ou_da_comissao_tambem_recebe(ana_avisada, saiu_de):
    ana = ana_avisada.membros["ana"]
    if saiu_de == "Etapa":
        _retirar(AlocacaoEtapa, membro=ana)
    else:
        _retirar(type(ana), pk=ana.pk)
    pessoa = ana_avisada.pessoa("ana")
    assert pessoa.situacao == app.SEM_ENTREVISTA
    da_etapa = "Saiu da Etapa, e o aviso de 22/11 dizia que tinha entrevista. Distribua as"
    assert (da_etapa in pessoa.frase) == (saiu_de == "Etapa")
    ana_avisada.avisar()
    (mensagem,) = _para_a_ana()
    assert mensagem.subject.startswith("Você não tem mais entrevistas")
    assert ana_avisada.situacoes()["ana"] == app.AVISADA


@pytest.mark.parametrize(
    ("conta_dela", "situacao", "motivo"),
    [
        ({"is_active": False}, app.SUSPENSA, "Acesso ao GPS suspenso"),
        ({"email": ""}, app.SEM_EMAIL, "Sem e-mail no GPS"),
    ],
)
def test_sem_email_ou_suspensa_fica_fora_com_o_motivo(ana_avisada, conta_dela, situacao, motivo):
    _tirar_tudo(ana_avisada)
    get_user_model().objects.filter(username="ana").update(**conta_dela)
    pessoa = ana_avisada.pessoa("ana")
    assert (pessoa.situacao, pessoa.recebe, pessoa.fora) == (situacao, False, True)
    assert "dizia que tinha" in pessoa.frase and motivo in pessoa.frase
    assert "istribua" not in pessoa.frase, "não há entrevista a distribuir"


def test_o_aviso_antigo_nao_chega_depois_do_que_o_desdiz(so_a_ana, settings):
    """O primeiro chegou; o da mudança ficou para retentativa; ela perdeu todas."""
    settings.AVISOS_INTERVALOS_DE_RETENTATIVA = [0]
    so_a_ana.avisar()
    despachar()
    so_a_ana.remarcar(so_a_ana.banca1[0])
    so_a_ana.avisar()
    _com_o_correio(settings, *[recusa(451)] * 9)
    _retirar(Atribuicao, membro=so_a_ana.membros["ana"])
    so_a_ana.avisar()
    usar(settings)

    (mensagem,) = _para_a_ana()

    assert mensagem.subject.startswith("Você não tem mais entrevistas")
    assert not _para_a_ana()
    assert "há um aviso mais novo" in InterrupcaoDoAviso.objects.get().motivo


def test_a_entrevista_que_voltou_interrompe_o_aviso_na_fila(ana_avisada):
    _tirar_tudo(ana_avisada)
    ana_avisada.avisar()
    ana_avisada.trocar(ana_avisada.banca1[0], "carla", "ana")
    assert not _para_a_ana()
    assert ana_avisada.situacoes()["ana"] == app.MUDOU


# --- o que não saiu -------------------------------------------------------------------------------


def _reenviar(cena, pessoa):
    return app.reenviar(
        actor=cena.gestor,
        edital=cena.edital,
        etapa_id=cena.etapa,
        aviso_id=pessoa.ultimo.aviso_id,
        idempotency_key=uuid4().hex,
    )


def test_o_correio_recusa_e_o_reenvio_entrega(com_contas, correio_falso):  # noqa: F811
    """De ponta a ponta, por um servidor SMTP de verdade."""
    correio_falso(aceita_o_destinatario=False)
    com_contas.avisar()
    despachar()
    da_ana = com_contas.pessoa("ana")
    assert (da_ana.situacao, da_ana.reenviavel) == (app.NAO_SAIU, True)
    assert not da_ana.recebe, "o que falhou tem o reenvio, e não um aviso novo"

    servidor = correio_falso()
    assert _reenviar(com_contas, da_ana) == "ana"
    despachar()
    (mensagem,) = servidor.mensagens
    assert mensagem["para"] == ["ana@exemplo.test"]
    assert com_contas.situacoes() == {"ana": app.AVISADA, "bruno": app.NAO_SAIU}
    filho = com_contas.pessoa("ana").ultimo.aviso
    assert filho.aviso_anterior_id == da_ana.ultimo.aviso_id
    assert filho.motivo == nomes.REENVIO_DE_FALHAS

    with pytest.raises(DomainError) as recusa:
        _reenviar(com_contas, com_contas.pessoa("ana"))
    assert recusa.value.status == 409


def test_o_aviso_interrompido_volta_ao_gesto(com_contas):
    com_contas.avisar()
    interromper(
        actor=com_contas.gestor,
        aviso_id=com_contas.pessoa("ana").ultimo.aviso_id,
        motivo="engano",
        idempotency_key="parar",
        correlation_id="teste",
    )
    assert [m.to for m in despachadas()] == [["bruno@exemplo.test"]]
    assert com_contas.situacoes() == {"ana": app.A_AVISAR, "bruno": app.AVISADA}


def test_a_situacao_nao_consulta_por_pessoa(com_contas, django_assert_max_num_queries):
    com_contas.avisar()
    despachar()
    assert DestinatarioDoAviso.objects.filter(membro__isnull=False).count() == 2
    with django_assert_max_num_queries(16):
        app.situacao(com_contas.edital, com_contas.etapa)


# --- a releitura antes de sair, e o que já tinha chegado ------------------------------------------


def _com_o_correio(settings, *respostas):
    """Despacha com o servidor respondendo isto, em ordem; devolve o resumo do despacho."""
    usar(settings, *respostas)
    return despachar()


@pytest.fixture
def so_a_ana(com_contas):
    """Os avisos aos candidatos já saíram: daqui em diante, a fila é a de quem avalia."""
    despachar()
    Atribuicao.objects.filter(membro=com_contas.membros["bruno"]).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    return com_contas


def test_a_retentativa_nao_entrega_o_aviso_antigo_depois_do_novo(so_a_ana, settings):
    """O caso da revisão: 451 no primeiro; a programação muda; o segundo sai; o primeiro, não."""
    settings.AVISOS_INTERVALOS_DE_RETENTATIVA = [0]
    so_a_ana.avisar()
    _com_o_correio(settings, recusa(451))
    for inscricao in so_a_ana.banca1[1:]:
        so_a_ana.trocar(inscricao, "ana", "bruno")
    Atribuicao.objects.filter(membro=so_a_ana.membros["bruno"]).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    so_a_ana.avisar()

    (mensagem,) = despachadas()

    assert "1 entrevista," in mensagem.body
    assert not despachadas()
    interrupcao = InterrupcaoDoAviso.objects.get()
    assert "há um aviso mais novo" in interrupcao.motivo
    assert so_a_ana.situacoes() == {"ana": app.AVISADA}


@pytest.mark.parametrize(
    ("mudar", "motivo"),
    [
        ("remarcar", "a programação mudou depois do aviso"),
        ("suspender", "o acesso da pessoa está suspenso"),
        ("retirar da Etapa", "a pessoa não está mais alocada"),
        ("tirar as entrevistas", "a pessoa não tem mais entrevista"),
    ],
)
def test_o_que_deixou_de_valer_na_fila_nao_sai(so_a_ana, mudar, motivo):
    so_a_ana.avisar()
    ana = so_a_ana.membros["ana"]
    fim = {"ativo": False, "inativado_em": timezone.now(), "inativado_por": "teste"}
    if mudar == "remarcar":
        so_a_ana.remarcar(so_a_ana.banca1[0])
    elif mudar == "suspender":
        get_user_model().objects.filter(username="ana").update(is_active=False)
    elif mudar == "retirar da Etapa":
        AlocacaoEtapa.objects.filter(membro=ana).update(**fim)
    else:
        Atribuicao.objects.filter(membro=ana).update(**fim)

    assert not despachadas()
    assert motivo in InterrupcaoDoAviso.objects.get().motivo


@pytest.fixture
def entregue_e_depois_recusado(so_a_ana, settings):
    """O aviso 1 chegou; a primeira entrevista passou à Carla; o aviso 2, à Ana, deu 550."""
    so_a_ana.avisar()
    despachar()
    so_a_ana.trocar(so_a_ana.banca1[0], "ana", "carla")
    so_a_ana.avisar()
    _com_o_correio(settings, recusa(550), recusa(550))
    assert so_a_ana.situacoes()["ana"] == app.NAO_SAIU
    usar(settings)
    return so_a_ana


def test_quem_recebeu_antes_e_ficou_sem_entrevista_recebe_o_aviso_disso(entregue_e_depois_recusado):
    cena = entregue_e_depois_recusado
    Atribuicao.objects.filter(membro=cena.membros["ana"]).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    assert cena.situacoes()["ana"] == app.SEM_ENTREVISTA


def test_a_mudanca_seguinte_se_mede_do_aviso_que_chegou(entregue_e_depois_recusado):
    cena = entregue_e_depois_recusado
    cena.trocar(cena.banca1[1], "ana", "carla")
    pessoa = cena.pessoa("ana")
    assert pessoa.situacao == app.MUDOU
    assert "mudou depois do aviso de 22/11" in pessoa.frase
    cena.avisar()
    (assunto,) = [m.subject for m in despachadas() if m.to == ["ana@exemplo.test"]]
    assert assunto.startswith("Sua programação de entrevistas mudou")


def test_desfeita_a_mudanca_vale_o_aviso_que_chegou(entregue_e_depois_recusado):
    cena = entregue_e_depois_recusado
    cena.trocar(cena.banca1[0], "carla", "ana")
    pessoa = cena.pessoa("ana")
    assert (pessoa.situacao, pessoa.recebe) == (app.AVISADA, False)
    assert pessoa.frase.startswith("Aviso enviado em 22/11")
