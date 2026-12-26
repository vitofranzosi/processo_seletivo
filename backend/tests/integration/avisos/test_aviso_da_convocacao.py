"""O aviso da convocação publicada: um por pessoa, e relido antes de cada envio (214, US2)."""

from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.avisos.models import (
    Aviso,
    DestinatarioDoAviso,
    InterrupcaoDoAviso,
    ResultadoDaTentativa,
    TentativaDeEnvio,
)
from processo_seletivo.convocacao.application import avisar, fluxo, selectors
from processo_seletivo.convocacao.application.situacao_dos_avisos import dos_avisos, total
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain.orientacao import Orientacao
from processo_seletivo.convocacao.models import (
    ComunicacaoEmitida,
    Convocacao,
    PublicacaoDeConvocados,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PORTAL = "https://selecao.test/selecoes/inscricoes/"
FORA = "site do Cefor, 23/12/2026"
RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}


@pytest.fixture
def montar(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.PORTAL_ATENDIMENTO = "selecao@exemplo.test"
    mail.outbox.clear()

    def _montar(forma=FORMA_POR_PUBLICACAO, geral=2, **extras):
        edital, _, _ = montar_cenario_da_convocacao(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo="aviso-214",
            forma=forma,
            geral=geral,
            cut=regra(surplusCount=1),
            **extras,
        )
        return edital

    return _montar


def titulares(edital, gestor, *, chave="t1", veiculo=fluxo.VEICULO_GPS, **kwargs):
    argumentos = {
        "actor": gestor,
        "processo_id": edital.processo_id,
        "edital_id": edital.id,
        **RECORTE,
        "alcance_confirmado": fluxo.previa_dos_titulares(edital=edital, **RECORTE)["assinatura"],
        "idempotency_key": chave,
        "vencimento": timezone.now() + timedelta(days=5),
        "veiculo": veiculo,
        "endereco_do_portal": PORTAL,
    }
    if veiculo == fluxo.VEICULO_GPS:
        argumentos |= {
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
            "declaracao_do_veiculo": "item 7.2",
        }
    return fluxo.convocar_titulares(**{**argumentos, **kwargs})


def registrar(edital, gestor, *, chave="r1", referencia=FORA):
    previa = fluxo.previa_das_pendentes(edital=edital, **RECORTE)
    return fluxo.emitir_pendentes(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        **RECORTE,
        alcance_confirmado=previa["assinatura"],
        idempotency_key=chave,
        referencia_da_publicacao=referencia,
        endereco_do_portal=PORTAL,
    )


def corrigir(edital, gestor, raiz, *, chave="c1", vencimento=None, **extra):
    from tests.integration.convocacao.test_correcao_da_convocacao import previa_de

    declarado = fluxo.convocar_e_comunicar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        **RECORTE,
        inscricao_id=raiz.inscricao_id,
        correlation_id="teste-214",
        idempotency_key=chave,
        vencimento=vencimento or raiz.vencimento + timedelta(days=2),
        motivo="Prazo curto.",
        veiculo=fluxo.VEICULO_GPS,
        autoridade=str(AUTORIDADE_DO_RESULTADO),
        declaracao_do_veiculo="item 7.2",
        endereco_do_portal=PORTAL,
        correcao={
            "convocacao_id": str(raiz.id),
            "assinatura": previa_de(edital, raiz.id)["assinatura"],
        },
        **extra,
    )
    return Convocacao.objects.get(id=declarado["convocacao"]["id"])


def daconvocacao():
    return Aviso.objects.filter(origem=avisos.CONVOCACAO)


def situacoes():
    return sorted(ComunicacaoEmitida.objects.values_list("aviso_ao_candidato", flat=True))


# --- Nasce com a publicação ----------------------------------------------------------------------


def test_um_aviso_por_convocado_e_nada_sai_na_requisicao(montar, gestor):
    """CA-C1, SC-5601: o despacho envia, e a repetição não cria outro."""
    edital = montar()
    assinatura = fluxo.previa_dos_titulares(edital=edital, **RECORTE)["assinatura"]
    vencimento = timezone.now() + timedelta(days=5)
    comum = {"alcance_confirmado": assinatura, "vencimento": vencimento}
    resultado = titulares(edital, gestor, **comum)
    titulares(edital, gestor, **comum)

    assert daconvocacao().count() == 2 and mail.outbox == []
    assert resultado["avisos"] == {"criados": 2, "semEndereco": 0, "falhas": 0}
    assert situacoes() == [nomes.AVISO_CRIADO] * 2
    trilha = RegistroAuditoria.objects.get(operation="CONVOCACAO_PUBLICAR_CONVOCADOS").reason
    assert trilha.endswith("Avisos por e-mail: 2 na fila.")

    despachar()
    ato = PublicacaoDeConvocados.objects.get()
    for mensagem in mail.outbox:
        [destino] = mensagem.to
        pessoa = Inscricao.objects.get(email=destino)
        assert f"{PORTAL}{pessoa.id}/convocacao" in mensagem.body
        publicacao = reverse("portal:convocados", args=[ato.id])
        assert f"https://selecao.test{publicacao}" in mensagem.body
        # CA-C6: a caixa pode ser lida por outra pessoa.
        for dado in (pessoa.nome, pessoa.cpf, pessoa.protocolo, "Ampla concorrência"):
            assert dado not in mensagem.subject + mensagem.body
    assert len(mail.outbox) == 2


def test_por_mensagem_individual_ninguem_recebe_segundo_email(montar, gestor):
    """CA-C2, FR-11835: nem com a relação informativa publicada."""
    edital = montar(FORMA_POR_MENSAGEM_INDIVIDUAL)
    titulares(edital, gestor, veiculo="", autoridade=str(AUTORIDADE_DO_RESULTADO))
    assert PublicacaoDeConvocados.objects.count() == 1 and len(mail.outbox) == 2
    assert not daconvocacao().exists() and situacoes() == ["", ""]


def test_publicacao_recusada_nao_deixa_aviso(montar, gestor):
    """CA-C3."""
    with pytest.raises(DomainError):
        titulares(montar(), gestor, declaracao_do_veiculo="")
    assert not Aviso.objects.exists() and not Convocacao.objects.exists()


def test_o_registro_externo_avisa_e_so_ele(montar, gestor):
    """E2E-6, FR-11830: convocar sem publicar não avisa ninguém."""
    edital = montar()
    titulares(edital, gestor, veiculo=fluxo.VEICULO_EXTERNO)
    assert not Aviso.objects.exists()
    assert registrar(edital, gestor)["avisos"]["criados"] == 2
    corpo = daconvocacao().first().corpo
    assert f"A convocação oficial está publicada em {FORA}." in corpo


def test_o_texto_quebrado_nao_impede_a_publicacao(montar, gestor, monkeypatch):
    """CA-C4, FR-11833, FR-11848: a falha é visível, e o reenvio cria o que faltou."""
    edital = montar()
    compor = avisar.texto.compor
    monkeypatch.setattr(avisar.texto, "compor", lambda **k: 1 / 0)
    assert titulares(edital, gestor)["avisos"]["falhas"] == 2
    assert PublicacaoDeConvocados.objects.count() == 1 and not daconvocacao().exists()
    assert situacoes() == [nomes.AVISO_FALHOU] * 2

    monkeypatch.setattr(avisar.texto, "compor", compor)
    convocacao = Convocacao.objects.first()
    reenviar(edital, gestor, convocacao)
    assert "1ª publicação de convocados" in daconvocacao().get().corpo


def test_um_erro_de_banco_desfaz_so_os_avisos(montar, gestor, monkeypatch):
    from django.db import connection

    def quebrar(*args, **kwargs):
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM tabela_que_nao_existe")

    monkeypatch.setattr(avisar, "_a_avisar", quebrar)
    edital = montar()
    assert titulares(edital, gestor)["avisos"]["falhas"] == 2
    assert Convocacao.objects.count() == 2 and PublicacaoDeConvocados.objects.count() == 1


def test_desligados_nao_nascem_nem_depois_de_ligar(montar, gestor, settings):
    """FR-11845."""
    settings.AVISOS_AOS_CANDIDATOS = False
    edital = montar()
    titulares(edital, gestor)
    settings.AVISOS_AOS_CANDIDATOS = True
    despachar()
    assert situacoes() == [nomes.AVISO_DESLIGADO] * 2 and mail.outbox == []


def trocar_o_endereco(monkeypatch, inscricao_id, novo):
    """A inscrição enviada não muda no banco: o endereço muda na conta, e a leitura é que o diz."""
    from processo_seletivo.identidade.application import endereco

    ler = endereco.enderecos_das_inscricoes
    monkeypatch.setattr(
        endereco,
        "enderecos_das_inscricoes",
        lambda i: {**ler(list(i)), inscricao_id: novo},
    )
    monkeypatch.setattr(endereco, "endereco_da_inscricao", lambda i: novo)


def test_sem_endereco_o_aviso_nasce_e_a_pessoa_aparece(montar, gestor, monkeypatch):
    edital = montar()
    alvo = fluxo.previa_dos_titulares(edital=edital, **RECORTE)["pessoas"][0]["id"]
    trocar_o_endereco(monkeypatch, alvo, "")
    previsao = avisar.previsao([alvo])
    assert previsao["com_endereco"] == 0 and len(previsao["sem_endereco"]) == 1
    assert titulares(edital, gestor)["avisos"] == {"criados": 2, "semEndereco": 1, "falhas": 0}


# --- O que o e-mail manda fazer ------------------------------------------------------------------


@pytest.mark.parametrize(
    "orientacao, esperado, ausente",
    [
        (None, "Seu próximo passo: Perguntar à equipe de seleção como atender.", "Onde:"),
        (
            Orientacao(tipo="PRESENCIAL", local="Sala 12", o_que_levar="RG"),
            "Onde: Sala 12",
            "RG",
        ),
        (Orientacao(tipo="NADA_A_FAZER"), "Você não precisa fazer nada.", "razo"),
    ],
)
def test_o_passo_e_o_da_pagina(montar, gestor, orientacao, esperado, ausente):
    titulares(montar(), gestor, orientacao=orientacao)
    aviso = daconvocacao().first()
    assert esperado in aviso.corpo and ausente not in aviso.assunto + aviso.corpo


def test_com_documentos_o_passo_nao_conta_quantos(montar, gestor):
    from tests.fixtures.documentos_da_convocacao import documentos_do_aluno

    titulares(montar(documentos=documentos_do_aluno()), gestor)
    corpo = daconvocacao().first().corpo
    assert "Seu próximo passo: Enviar documentos." in corpo and "4 documentos" not in corpo


# --- A correção ----------------------------------------------------------------------------------


def test_a_correcao_diz_o_que_caiu_e_o_aviso_antigo_nao_sai(montar, gestor):
    """FR-11840, FR-11836, CA-C8."""
    edital = montar()
    titulares(edital, gestor)
    raiz = Convocacao.objects.first()
    sucessora = corrigir(edital, gestor, raiz)
    novo = daconvocacao().get(destinatarios__convocacao=sucessora)
    assert "foi corrigida. Vale o que está nesta mensagem." in novo.corpo
    assert "1ª publicação de convocados não vale mais." in novo.corpo
    assert "O prazo anterior era até" in novo.corpo and "Prazo curto" not in novo.corpo

    despachar()
    antigo = InterrupcaoDoAviso.objects.get()
    assert antigo.aviso.destinatarios.get().convocacao_id == raiz.id
    assert avisar.CORRIGIDA in antigo.motivo and len(mail.outbox) == 2


def test_a_correcao_nunca_comunicada_sai_como_a_primeira(montar, gestor):
    edital = montar()
    titulares(edital, gestor, veiculo=fluxo.VEICULO_EXTERNO)
    sucessora = corrigir(edital, gestor, Convocacao.objects.first())
    corpo = daconvocacao().get(destinatarios__convocacao=sucessora).corpo
    assert corpo.startswith("Você tem uma convocação") and "não vale mais" not in corpo


# --- Relido antes de cada tentativa --------------------------------------------------------------


def _desfechar(edital, gestor, convocacao):
    from tests.fixtures.documentos_da_convocacao import desfechar

    desfechar(edital, gestor, convocacao, nomes.ACEITE, "d1")


def _encerrar(edital, gestor, convocacao):
    from tests.fixtures.jornada_do_convocado import encerrar_o_processo

    encerrar_o_processo(edital)


def _renunciar(edital, gestor, convocacao):
    from tests.fixtures.renuncia import renuncia_de

    renuncia_de(convocacao.inscricao)
    mail.outbox.clear()


@pytest.mark.parametrize(
    "mudar, motivo, saem",
    [
        (_desfechar, avisar.COM_RESULTADO, 1),
        (_encerrar, avisar.PROCESSO_ENCERRADO, 0),
        (_renunciar, avisar.RENUNCIOU, 1),
    ],
)
def test_o_que_mudou_entre_publicar_e_enviar_impede_o_envio(montar, gestor, mudar, motivo, saem):
    """CA-C8, E2E-9."""
    edital = montar()
    titulares(edital, gestor)
    convocacao = Convocacao.objects.first()
    mudar(edital, gestor, convocacao)
    mail.outbox.clear()
    despachar()
    assert len(mail.outbox) == saem
    interrupcao = InterrupcaoDoAviso.objects.filter(
        aviso__destinatarios__convocacao=convocacao
    ).get()
    assert motivo in interrupcao.motivo
    lida = dos_avisos([convocacao], agora=timezone.now())[convocacao.id]
    assert lida.frase == f"não precisou sair: {motivo}." and not lida.reenviavel


# --- A situação e o reenvio ----------------------------------------------------------------------


def reenviar(edital, gestor, convocacao, *, chave="reenvio-1", **kwargs):
    return avisar.reenviar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocacao.id,
        endereco_do_portal=PORTAL,
        idempotency_key=chave,
        correlation_id="teste-214",
        **kwargs,
    )


def responder(convocacao, resultado):
    """O que o servidor de correio respondeu ao aviso desta convocação."""
    tentativa = TentativaDeEnvio.objects.create(
        destinatario=DestinatarioDoAviso.objects.get(convocacao=convocacao),
        numero=1,
        iniciada_em=timezone.now(),
    )
    ResultadoDaTentativa.objects.create(
        tentativa=tentativa, resultado=resultado, registrado_em=timezone.now()
    )


def test_o_que_falhou_se_reenvia_com_o_mesmo_texto_no_endereco_de_agora(
    montar, gestor, monkeypatch
):
    """FR-11843."""
    edital = montar()
    titulares(edital, gestor)
    convocacao = Convocacao.objects.first()
    responder(convocacao, avisos.FALHA_DEFINITIVA)
    trocar_o_endereco(monkeypatch, convocacao.inscricao_id, "novo@exemplo.test")
    primeiro = daconvocacao().get(destinatarios__convocacao=convocacao)

    declarado = reenviar(edital, gestor, convocacao)
    assert reenviar(edital, gestor, convocacao) == declarado, "o segundo clique não cria outro"

    novo = Aviso.objects.get(id=declarado["aviso"])
    assert (novo.corpo, novo.aviso_anterior_id) == (primeiro.corpo, primeiro.id)
    assert novo.destinatarios.get().endereco == "novo@exemplo.test"


def test_o_incerto_pede_justificativa_e_o_aceito_nao_se_reenvia(montar, gestor):
    edital = montar()
    titulares(edital, gestor)
    incerta, aceita = Convocacao.objects.all()
    responder(incerta, avisos.INDETERMINADA)
    responder(aceita, avisos.ACEITA)
    with pytest.raises(DomainError) as erro:
        reenviar(edital, gestor, incerta)
    assert (erro.value.status, erro.value.campo) == (422, "justificativa")
    reenviar(edital, gestor, incerta, chave="r2", justificativa="A pessoa diz que não recebeu.")
    with pytest.raises(DomainError) as erro:
        reenviar(edital, gestor, aceita, chave="r3")
    assert erro.value.code == avisar.NAO_REENVIAVEL


def test_a_permissao_geral_de_avisos_nao_reenvia_nem_interrompe(montar, gestor):
    """CA-C11, FR-11843."""
    from processo_seletivo.avisos.application.interromper import interromper
    from tests.conftest import ator_institucional

    edital = montar()
    titulares(edital, gestor)
    convocacao = Convocacao.objects.first()
    responder(convocacao, avisos.FALHA_DEFINITIVA)
    publicador = ator_institucional("paula", avisos.PERMISSAO)
    with pytest.raises(DomainError) as erro:
        reenviar(edital, publicador, convocacao)
    assert erro.value.status == 404
    with pytest.raises(DomainError) as erro:
        interromper(
            actor=publicador,
            aviso_id=daconvocacao().first().id,
            motivo="Engano.",
            idempotency_key="i1",
            correlation_id="teste-214",
        )
    assert erro.value.status == 404


def test_o_total_diz_o_que_o_servidor_aceitou(montar, gestor):
    edital = montar()
    titulares(edital, gestor)
    primeira, segunda = Convocacao.objects.all()
    responder(primeira, avisos.ACEITA)
    responder(segunda, avisos.FALHA_DEFINITIVA)
    lidas = dos_avisos([primeira, segunda], agora=timezone.now())
    assert total(lidas.values()) == "1 aceito pelo servidor de correio, 1 não saiu"


# --- Nada do certame depende do correio ----------------------------------------------------------


@pytest.mark.parametrize("resultado", [avisos.ACEITA, avisos.FALHA_DEFINITIVA])
def test_prazo_e_situacao_sao_os_mesmos_com_o_correio_aceito_ou_recusado(montar, gestor, resultado):
    """FR-11833, SC-5602, CA-F8."""
    edital = montar()
    titulares(edital, gestor)
    for convocacao in Convocacao.objects.all():
        responder(convocacao, resultado)
    leitura = selectors.leitura_do_recorte(
        edital=edital, **RECORTE, lista_id=None, at=timezone.now()
    )
    assert leitura["porEstado"]["CONVOCADO_PRAZO_EM_CURSO"] == 2
    assert leitura["ocupacao"]["faltando"] == 0
