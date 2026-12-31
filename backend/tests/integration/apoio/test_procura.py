"""Do que veio no e-mail até a pessoa (236, FR-13810 a FR-13814)."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import procura
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem, TentativaNaoConcluida
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.identidade.models import CandidateIdentity, DesafioDeAcesso
from tests.fixtures.cancelamento import enviar
from tests.fixtures.candidato import CPF_MARIA, JOAO, MARIA

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def pedir_codigo(
    endereco,
    *,
    ha=timedelta(minutes=5),
    envio=DesafioDeAcesso.Envio.ACEITO,
    usado=False,
    finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
):
    """Um pedido de código como o portal o grava, no passado que o caso pedir."""
    quando = timezone.now() - ha
    return DesafioDeAcesso.objects.create(
        email_canonico=endereco,
        finalidade=finalidade,
        criado_em=quando,
        expira_em=quando + timedelta(minutes=10),
        consumido_em=quando + timedelta(minutes=1) if usado else None,
        envio=envio,
        codigo_hash="h",
    )


def _nomes(ator, termo):
    return [achado.conta.nome for achado in procura.procurar(ator, termo).pessoas]


@pytest.fixture
def ator(equipe):
    return equipe("apoio").ator


@pytest.fixture
def enviada(pronta):
    enviar(pronta)
    pronta.refresh_from_db()
    return pronta


@pytest.mark.parametrize(
    "termo", ["maria", "SILVA", "m@ex", MARIA.email.upper(), CPF_MARIA, "12345678909"]
)
def test_acha_por_nome_email_e_cpf(ator, inscricao_de_maria, termo):
    assert _nomes(ator, termo) == ["Maria Silva"]


@pytest.mark.parametrize(
    "termo, acha",
    [
        ("Nadia Quintela", True),
        ("Nádia Barros", True),
        ("barros nadia", True),
        ("Na\u0301dia", True),
        ("CONCEICAO", True),
        ("Nadia Souza", False),
    ],
)
def test_o_nome_se_acha_sem_acento_e_por_palavras(ator, inscricao_de_maria, termo, acha):
    type(inscricao_de_maria).objects.update(nome_civil="Nádia Quintela da Conceição Barros")
    assert bool(_nomes(ator, termo)) is acha


def _segunda_conta(cpf):
    from processo_seletivo.identidade.models import CandidateEmail

    conta = CandidateIdentity.objects.create(
        subject="cand:segunda",
        nome_civil="Maria Silva",
        cpf_normalizado=cpf,
        created_at=timezone.now(),
    )
    CandidateEmail.objects.create(
        identidade=conta,
        email_como_informado="maria.outra@exemplo.test",
        email_canonico="maria.outra@exemplo.test",
        principal=True,
        verified_at=timezone.now(),
        created_at=timezone.now(),
    )
    return conta


def _corpo_da_pessoa(equipe, conta, **ator):
    navegador = equipe("apoio", **ator)
    return navegador.get(reverse("interface:apoio-pessoa", args=[conta.pk]))


def test_duas_contas_com_o_mesmo_cpf_levam_uma_a_outra(equipe, ator, inscricao_de_maria):
    """EC-3: a conta nova dizia "não começou nenhuma inscrição", e a inscrição estava na outra."""
    nova = _segunda_conta(inscricao_de_maria.cpf_normalizado)
    antiga = CandidateIdentity.objects.get(subject=MARIA.subject)
    assert {a.conta.pk for a in procura.procurar(ator, CPF_MARIA).pessoas} == {nova.pk, antiga.pk}
    for daqui, para in ((nova, antiga), (antiga, nova)):
        corpo = _corpo_da_pessoa(equipe, daqui).content.decode()
        assert "Há outra conta com o mesmo CPF" in corpo
        assert reverse("interface:apoio-pessoa", args=[para.pk]) in corpo


def test_a_outra_conta_so_se_diz_a_unidade_que_tem_a_inscricao(equipe, inscricao_de_maria):
    """EC-1: a unidade que não tem a inscrição não fica sabendo dela por este caminho."""
    nova = _segunda_conta(inscricao_de_maria.cpf_normalizado)
    resposta = _corpo_da_pessoa(equipe, nova, escopo="outra-unidade")
    assert resposta.status_code == 200
    assert "outra conta" not in resposta.content.decode()


def test_cpf_diferente_nao_liga_conta_nenhuma(equipe, inscricao_de_maria):
    nova = _segunda_conta("98765432100")
    assert "outra conta" not in _corpo_da_pessoa(equipe, nova).content.decode()


def test_acha_pelo_protocolo_inteiro_e_nao_por_parte(ator, enviada):
    assert _nomes(ator, enviada.protocolo.lower()) == ["Maria Silva"]
    assert _nomes(ator, enviada.protocolo[:-2]) == []


def test_o_cpf_incompleto_nao_traz_ninguem(ator, inscricao_de_maria):
    assert _nomes(ator, "123.456.789") == []


def test_o_nome_de_hoje_acha_quem_se_inscreveu_com_outro(ator, inscricao_de_maria):
    CandidateIdentity.objects.filter(subject=MARIA.subject).update(nome_civil="Maria Prado")
    assert _nomes(ator, "Prado") == ["Maria Prado"]


def test_a_conta_sem_inscricao_so_se_acha_pelo_email_inteiro(ator, inscricao_de_maria):
    assert _nomes(ator, "João") == []
    assert _nomes(ator, "j@ex") == []
    assert _nomes(ator, JOAO.email) == ["João Souza"]


def test_termo_curto_nao_procura(ator, inscricao_de_maria):
    assert procura.procurar(ator, "ma").curto


def test_o_termo_nao_vai_ao_endereco_e_o_cpf_sai_mascarado(equipe, inscricao_de_maria):
    navegador = equipe("apoio")
    resposta = navegador.post(reverse("interface:apoio"), {"termo": CPF_MARIA})
    assert resposta.status_code == 302
    assert resposta["Location"] == reverse("interface:apoio")
    corpo = navegador.get(resposta["Location"]).content.decode()
    assert "***.456.789-**" in corpo
    # O completo só aparece no campo em que quem procurou o digitou.
    assert corpo.count(CPF_MARIA) == 1


def test_mais_de_vinte_sao_vinte_e_o_aviso(ator, inscricao_de_maria):
    from tests.fixtures.candidato import enviada_em_outra_vaga

    for n in range(22):
        subject = f"cand:{n + 100:032d}"
        CandidateIdentity.objects.create(
            subject=subject, nome_civil=f"Maria {n:02d}", created_at=timezone.now()
        )
        enviada_em_outra_vaga(inscricao_de_maria.edital, telefone="", subject=subject)
    achados = procura.procurar(ator, "Maria")
    assert len(achados.pessoas) == procura.TETO
    assert achados.ha_mais


# --- Endereços sem conta -------------------------------------------------------------------------


def test_o_endereco_que_nunca_entrou_aparece_com_a_hipotese(ator, db):
    pedir_codigo("joana@gmial.com", ha=timedelta(hours=1))
    ultimo = pedir_codigo("joana@gmial.com")
    (achado,) = procura.procurar(ator, "joana").enderecos
    assert (achado.endereco, achado.pedidos) == ("joana@gmial.com", 2)
    assert achado.ultimo_em == ultimo.criado_em
    assert achado.dominio_provavel == "gmail.com"


def test_o_endereco_que_ja_entrou_nao_e_sem_conta(ator, db):
    pedir_codigo("paulo@gmail.com", usado=True, ha=timedelta(days=2))
    pedido = pedir_codigo("paulo@gmail.com")
    assert procura.procurar(ator, "paulo").enderecos == []
    with pytest.raises(procura.DomainError):
        procura.endereco_do_pedido(pedido.pk)


@pytest.mark.parametrize(
    ("endereco", "esperado"),
    [
        ("a@gmial.com", "gmail.com"),
        ("a@gmail.com.br", "gmail.com"),
        ("a@hotmal.com", "hotmail.com"),
        ("a@gmail.com", ""),
        ("a@ymail.com", ""),
        ("a@empresa.com.br", ""),
        ("a@ufes.br", ""),
        # Endereços certos de quem também se inscreve: outro instituto federal, e o `.com.br`.
        ("a@ifsp.edu.br", ""),
        ("a@ifce.edu.br", ""),
        ("a@iff.edu.br", ""),
        ("a@outlook.com.br", ""),
        ("a@hotmail.com.br", ""),
    ],
)
def test_o_dominio_provavel_e_so_o_que_difere_por_pouco(endereco, esperado):
    assert procura.dominio_provavel(endereco) == esperado


def test_quem_so_foi_barrado_no_limite_da_rede_tambem_se_acha(equipe, db):
    """O polo com 30 pedidos na hora: a pessoa é barrada no primeiro, e nenhum código nasce."""
    from processo_seletivo.apoio.application import tentativas

    tentativas.registrar(
        nomes.PEDIR_CODIGO,
        motivo="limite_por_origem",
        endereco="bruna@exemplo.test",
        detalhe={"finalidade": DesafioDeAcesso.Finalidade.ENTRAR},
    )
    navegador = equipe("apoio")
    (achado,) = procura.procurar(navegador.ator, "bruna").enderecos
    assert (achado.pedidos, achado.aceitos) == (1, 0)
    corpo = navegador.get(reverse("interface:apoio-endereco", args=[achado.chave]))
    assert corpo.status_code == 200
    assert "A rede de onde pediu já tinha feito 30 pedidos" in corpo.content.decode()


def _pagina_do_endereco(equipe, chave):
    corpo = equipe("apoio").get(reverse("interface:apoio-endereco", args=[chave])).content.decode()
    return corpo.split("O que pode ter acontecido")[1].split("Mensagens que o GPS enviou")[0]


def _mensagem(endereco, resultado, detalhe=""):
    EnvioDeMensagem.objects.create(
        tipo=nomes.CODIGO_DE_ACESSO,
        endereco=endereco,
        iniciado_em=timezone.now(),
        resultado=resultado,
        detalhe_tecnico=detalhe,
    )


@pytest.mark.parametrize(
    "resultado, detalhe, na_caixa, na_resposta, spam",
    [
        (
            dos_avisos.FALHA_DEFINITIVA,
            "SMTPRecipientsRefused 550: recusa definitiva",
            "recusou este endereço",
            "recusou o e-mail informado",
            False,
        ),
        (
            dos_avisos.FALHA_TEMPORARIA,
            "SMTPRecipientsRefused 452: recusa temporária",
            "Pode ser caixa cheia",
            "Veja se a caixa está cheia",
            False,
        ),
        (
            dos_avisos.FALHA_TEMPORARIA,
            "SMTPSenderRefused 451: recusa temporária",
            "Não foi erro da pessoa",
            "problema no nosso envio",
            False,
        ),
        (
            dos_avisos.FALHA_TEMPORARIA,
            "",
            "Não foi erro da pessoa",
            "problema no nosso envio",
            False,
        ),
        (
            dos_avisos.INDETERMINADA,
            "",
            "Não se sabe se o código saiu",
            "Não sabemos se o código",
            True,
        ),
        (dos_avisos.ACEITA, "", "aceitou o código, e ele não foi usado", "pasta de spam", True),
    ],
)
def test_a_caixa_e_a_resposta_dizem_a_causa_registrada(
    equipe, db, resultado, detalhe, na_caixa, na_resposta, spam
):
    """Um texto por causa: mandar olhar o spam não ajuda quem nunca recebeu mensagem nenhuma."""
    aceito = resultado == dos_avisos.ACEITA
    envio = DesafioDeAcesso.Envio
    pedido = pedir_codigo("rui@exemplo.test", envio=envio.ACEITO if aceito else envio.NAO_ENVIADO)
    _mensagem("rui@exemplo.test", resultado, detalhe)
    corpo = _pagina_do_endereco(equipe, pedido.pk)
    assert na_caixa in corpo and na_resposta in corpo
    assert ("pasta de spam" in corpo) is spam


@pytest.mark.parametrize(
    "motivo, na_caixa, na_resposta",
    [
        ("limite_por_origem", "30 pedidos em uma hora", "dados móveis do celular"),
        ("limite_por_endereco", "5 pedidos em uma hora", "Use o código mais recente"),
    ],
)
def test_quem_foi_barrado_no_limite_le_o_que_fazer(equipe, db, motivo, na_caixa, na_resposta):
    """A caixa saía vazia, e a resposta mandava olhar o spam de uma mensagem que não existiu."""
    from processo_seletivo.apoio.application import tentativas

    pedir_codigo("bruna@exemplo.test", ha=timedelta(minutes=30))
    tentativas.registrar(
        nomes.PEDIR_CODIGO,
        motivo=motivo,
        endereco="bruna@exemplo.test",
        detalhe={"finalidade": DesafioDeAcesso.Finalidade.ENTRAR},
    )
    chave = TentativaNaoConcluida.objects.get().pk
    corpo = _pagina_do_endereco(equipe, chave)
    assert na_caixa in corpo and na_resposta in corpo


def test_o_codigo_errado_e_dito_na_resposta(equipe, db):
    pedido = pedir_codigo("vera@exemplo.test")
    DesafioDeAcesso.objects.filter(pk=pedido.pk).update(tentativas_codigo=5)
    _mensagem("vera@exemplo.test", dos_avisos.ACEITA)
    corpo = _pagina_do_endereco(equipe, pedido.pk)
    assert "foi digitado errado" in corpo and "use o mais recente" in corpo


def test_o_codigo_para_acrescentar_um_email_se_acha_pelo_endereco_novo(equipe, db):
    """Estava no banco, e a procura dizia que o pedido podia não ter chegado ao GPS."""
    pedir_codigo(
        "nadia.nova@exemplo.test",
        envio=DesafioDeAcesso.Envio.NAO_ENVIADO,
        finalidade=DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL,
    )
    (achado,) = procura.procurar(equipe("apoio").ator, "nadia.nova").enderecos
    corpo = _pagina_do_endereco(equipe, achado.chave)
    assert "acrescentar este e-mail a uma conta que já existe" in corpo


def test_o_pedido_de_entrar_nao_fala_de_outra_conta(equipe, db):
    pedido = pedir_codigo("rui@exemplo.test")
    assert "uma conta que já existe" not in _pagina_do_endereco(equipe, pedido.pk)


def test_a_pagina_do_endereco_diz_possivel_e_nao_certeza(equipe, db):
    pedido = pedir_codigo("joana@gmial.com")
    corpo = (
        equipe("apoio").get(reverse("interface:apoio-endereco", args=[pedido.pk])).content.decode()
    )
    assert "Possível erro de digitação" in corpo
    assert "não se sabe de quem ele é" in corpo


# --- Código de referência e falha geral ----------------------------------------------------------


def test_o_codigo_de_referencia_e_reconhecido_e_o_nome_de_oito_letras_nao(ator, db):
    assert procura.procurar(ator, "7kq2 m4xd").referencia == "7KQ2-M4XD"
    assert procura.procurar(ator, "Fernanda").referencia == ""
    TentativaNaoConcluida.objects.create(
        ocorrida_em=timezone.now(),
        ato=nomes.PAGINA,
        natureza=nomes.FALHA,
        motivo=nomes.MOTIVO_DA_FALHA,
        referencia="FERN-ANDA",
    )
    assert procura.procurar(ator, "Fernanda").referencia == "FERN-ANDA"


def _envios(aceitos, recusados, ha=timedelta(minutes=10)):
    for resultado, quantos in (
        (dos_avisos.ACEITA, aceitos),
        (dos_avisos.FALHA_TEMPORARIA, recusados),
    ):
        for _ in range(quantos):
            EnvioDeMensagem.objects.create(
                tipo=nomes.CODIGO_DE_ACESSO,
                endereco="a@b.c",
                iniciado_em=timezone.now() - ha,
                resultado=resultado,
            )


@pytest.mark.parametrize(
    ("aceitos", "recusados", "avisa"), [(0, 3, True), (9, 3, True), (10, 3, False), (0, 2, False)]
)
def test_a_falha_geral_pede_quantidade_e_proporcao(db, aceitos, recusados, avisa):
    _envios(aceitos, recusados)
    assert (procura.falha_geral_no_envio() is not None) is avisa


def test_a_falha_de_ontem_nao_e_falha_de_agora(db):
    _envios(0, 5, ha=timedelta(hours=2))
    assert procura.falha_geral_no_envio() is None
