"""O requerimento assinado na recuperação de acesso (240)."""

import re
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.application import recuperacao
from processo_seletivo.identidade.models import RecuperacaoDeAcesso
from processo_seletivo.interface.identidade import PAPEIS
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.arquivo_pdf import pdf_de
from tests.fixtures.candidato import imagem, pdf
from tests.fixtures.formalizacao import servido
from tests.fixtures.recuperacao import (
    LUCIA,
    NOVO,
    PAULO,
    PROVA,
    aprovada,
    conta_com_inscricao,
    pedir,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CONTEUDO = b"requerimento assinado por Ana"
ABRIR = "RECUPERACAO_REQUERIMENTO_ABRIR"
FALHA = "RECUPERACAO_REQUERIMENTO_FALHA"


@pytest.fixture
def conta(selecao):
    return conta_com_inscricao(selecao)[0]


def com_senha():
    caminho = Path(__file__).resolve().parents[2] / "fixtures/pdfs_protegidos/r4-pede-senha.pdf"
    return SimpleUploadedFile("requerimento.pdf", caminho.read_bytes())


def no_disco(raiz):
    return [p for p in Path(raiz).rglob("*") if p.is_file()]


def pagina(conta):
    return reverse("interface:apoio-recuperar", args=[conta.pk])


def endereco(feito, conta=None):
    return reverse("interface:apoio-requerimento", args=[(conta or feito.conta).pk, feito.pk])


def formulario(**campos):
    return {
        "acao": "pedir",
        "email": NOVO,
        "prova": PROVA,
        "recebido_em": "2026-01-05T09:00",
        "motivo": "Assinatura conferida no validador.",
        **campos,
    }


def texto(resposta):
    return re.sub(r"\s+", " ", resposta.content.decode())


def abrir(navegador, feito, **parametros):
    """A resposta com o arquivo inteiro lido, e a cópia temporária fechada."""
    resposta = navegador.get(endereco(feito), parametros)
    resposta.recebido = servido(resposta)
    return resposta


def sem_arquivo(feito):
    """O pedido como nascia antes da `240`."""
    RecuperacaoDeAcesso.objects.filter(pk=feito.pk).update(
        arquivo="", tamanho=None, content_hash=""
    )


# --- Receber --------------------------------------------------------------------------------------


def test_lucia_anexa_e_paulo_recebe_o_original(equipe, conta):
    lucia = equipe("apoio", subject="lucia.apoio")
    envio = formulario(requerimento=pdf("ana-de-souza.pdf", CONTEUDO))
    assert lucia.post(pagina(conta), envio).status_code == 302
    feito = RecuperacaoDeAcesso.objects.get()
    assert "ana" not in feito.arquivo.name and feito.tamanho == len(pdf_de(CONTEUDO))

    paulo = equipe("gestor", subject="paulo.gestor")
    dele = texto(paulo.get(pagina(conta)))
    assert dele.index("abra o requerimento") < dele.index("Aprovar o e-mail novo")
    assert endereco(feito) + "?baixar=1" in dele
    resposta = abrir(paulo, feito, baixar="1")
    assert resposta.recebido == pdf_de(CONTEUDO)
    assert resposta["Content-Disposition"] == 'attachment; filename="requerimento.pdf"'
    assert "no-store" in resposta["Cache-Control"]
    assert abrir(paulo, feito)["Content-Disposition"].startswith("inline")


@pytest.mark.parametrize(
    ("arquivo", "frase"),
    [
        (None, "Anexe o requerimento assinado"),
        (imagem(), "Este arquivo é uma imagem. Peça à pessoa o PDF original"),
        (pdf("requerimento.p7s"), "não termina em .pdf"),
        # Nunca "imprima e salve": a assinatura, que é a prova, se perderia (285).
        (com_senha(), "Este arquivo pede senha para abrir. Peça à pessoa o PDF original"),
    ],
)
def test_o_que_nao_serve_e_recusado_na_pagina(equipe, conta, arquivo, frase, raiz_de_arquivos):
    envio = formulario(**({"requerimento": arquivo} if arquivo else {}))
    resposta = equipe("apoio").post(pagina(conta), envio)
    corpo = texto(resposta)
    assert resposta.status_code == 409 and frase in corpo
    assert "Escolha o arquivo de novo" in corpo and NOVO in corpo
    assert re.search(r'id="requerimento"[^>]*aria-invalid="true"', corpo)
    assert not RecuperacaoDeAcesso.objects.exists() and not no_disco(raiz_de_arquivos)


def test_o_limite_e_o_dos_documentos_do_candidato(conta, settings):
    settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES = 20
    with pytest.raises(DomainError) as erro:
        pedir(conta, requerimento=pdf(corpo=b"x" * 40))
    assert (erro.value.code, erro.value.campo) == ("file_too_large", "requerimento")
    assert "limite de 20 bytes" in erro.value.detail and "Não o reduza" in erro.value.detail


@pytest.mark.parametrize(
    "arquivo", [imagem(), pdf(corpo=b"x" * 40), SimpleUploadedFile("a.pdf", b"PK")]
)
def test_a_recusa_nunca_manda_regravar_o_arquivo(conta, settings, arquivo):
    """Converter ou reduzir regrava o PDF, e a assinatura eletrônica se perde (FR-14200)."""
    settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES = 45 if arquivo.name == "diploma.pdf" else 1024
    with pytest.raises(DomainError) as erro:
        pedir(conta, requerimento=arquivo)
    for conselho in ("Converta", "Reduza", "envie novamente"):
        assert conselho not in erro.value.detail


def test_na_prova_presencial_nada_se_anexa(equipe, conta, raiz_de_arquivos):
    envio = formulario(prova="PRESENCIAL", requerimento=pdf("rg.pdf"))
    assert "não recebe cópia de documento" in texto(equipe("apoio").post(pagina(conta), envio))
    assert not no_disco(raiz_de_arquivos)
    assert not pedir(conta, prova="PRESENCIAL").arquivo


def test_o_pedido_que_nao_se_grava_nao_deixa_arquivo(conta, monkeypatch, raiz_de_arquivos):
    def quebra(*args, **kwargs):
        raise RuntimeError("a trilha não gravou")

    monkeypatch.setattr(recuperacao, "record_event", quebra)
    with pytest.raises(RuntimeError):
        pedir(conta)
    assert not RecuperacaoDeAcesso.objects.exists() and not no_disco(raiz_de_arquivos)


def test_o_banco_recusa_o_que_o_comando_nao_faria(conta):
    feito = pedir(conta)
    linha = RecuperacaoDeAcesso.objects.filter(pk=feito.pk)
    for nome, campos in (
        ("ck_recuperacao_presencial_sem_arquivo", {"prova": "PRESENCIAL"}),
        ("ck_recuperacao_arquivo_com_resumo", {"content_hash": ""}),
        ("ck_recuperacao_arquivo_com_resumo", {"tamanho": None}),
    ):
        with pytest.raises(IntegrityError, match=nome), transaction.atomic():
            linha.update(**campos)


# --- Aprovar --------------------------------------------------------------------------------------


def test_o_pedido_de_antes_nao_se_aprova_e_diz_o_que_fazer(equipe, conta):
    feito = pedir(conta)
    sem_arquivo(feito)
    with pytest.raises(DomainError) as erro:
        recuperacao.aprovar(PAULO, feito.pk)
    assert erro.value.code == "sem_requerimento"
    paulo = equipe("gestor", subject="paulo.gestor")
    corpo = texto(paulo.get(pagina(conta)))
    assert "Encerre-o e peça que registrem outro" in corpo
    assert "Aprovar o e-mail novo" not in corpo and "Encerrar o pedido" in corpo
    assert paulo.get(endereco(feito)).status_code == 404


def test_o_presencial_se_aprova_como_antes(equipe, conta):
    pedir(conta, prova="PRESENCIAL")
    corpo = texto(equipe("gestor", subject="paulo.gestor").get(pagina(conta)))
    assert "Aprovar o e-mail novo" in corpo
    assert "abra o requerimento" not in corpo and "<dt>Requerimento</dt>" not in corpo


# --- Abrir ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("fim", ["encerrado", "concluido"])
def test_o_requerimento_continua_no_pedido_terminado(equipe, conta, fim):
    feito = aprovada(conta)
    if fim == "encerrado":
        recuperacao.encerrar(LUCIA, feito.pk, motivo="A titular não pediu.")
    else:
        assert recuperacao.efetivar(conta, email_canonico=NOVO, email_como_informado=NOVO)
    gestor = equipe("gestor")
    assert endereco(feito) in texto(gestor.get(pagina(conta)))
    assert abrir(gestor, feito).status_code == 200


@pytest.mark.parametrize("papel", sorted(set(PAPEIS) - {"gestor", "apoio"}))
def test_nenhum_outro_papel_abre(equipe, conta, papel):
    feito = pedir(conta)
    assert equipe(papel).get(endereco(feito)).status_code == 403
    assert not RegistroAuditoria.objects.filter(operation=ABRIR).exists()


def test_de_outra_unidade_ou_por_outra_conta_nao_existe(equipe, conta, selecao):
    from processo_seletivo.identidade.application import associacao
    from tests.fixtures.recuperacao import inscricao_enviada

    feito = pedir(conta)
    assert equipe("gestor", escopo="outra-unidade").get(endereco(feito)).status_code == 404
    outra = associacao.criar_identidade_com("joao@exemplo.test", "joao@exemplo.test")
    inscricao_enviada(selecao, subject=outra.subject, email="joao@exemplo.test")
    assert equipe("gestor").get(endereco(feito, outra)).status_code == 404
    # O pedido que outra unidade registrou sobre a mesma conta também não aparece.
    RecuperacaoDeAcesso.objects.filter(pk=feito.pk).update(institution_scope="outra-unidade")
    assert equipe("gestor").get(endereco(feito)).status_code == 404


def test_cada_abertura_vai_a_trilha_sem_dado_pessoal(equipe, conta):
    feito = pedir(conta, requerimento=pdf("ana-de-souza.pdf"))
    abrir(equipe("gestor", subject="paulo.gestor"), feito)
    (evento,) = RegistroAuditoria.objects.filter(operation=ABRIR)
    assert evento.actor_subject == "paulo.gestor" and evento.aggregate_id == feito.pk
    guardado = f"{evento.reason}{evento.detalhe}"
    assert not any(dado in guardado for dado in (NOVO, "ana-de-souza", "12345678909"))
    trilha = equipe("auditor").get(reverse("interface:trilha-da-unidade") + "?assunto=apoio")
    assert "Abertura do requerimento de recuperação de acesso" in texto(trilha)


@pytest.mark.parametrize("defeito", ["sumiu", "mudou"])
def test_o_arquivo_que_sumiu_ou_mudou_nao_e_entregue(equipe, conta, defeito):
    feito = pedir(conta)
    caminho = Path(feito.arquivo.path)
    if defeito == "sumiu":
        caminho.unlink()
    else:
        caminho.write_bytes(b"%PDF-1.4\noutra coisa")
    resposta = equipe("gestor").get(endereco(feito))
    assert resposta.status_code == 409 and "A falha foi registrada" in texto(resposta)
    assert RegistroAuditoria.objects.filter(operation=FALHA).count() == 1
    assert not RegistroAuditoria.objects.filter(operation=ABRIR).exists()


def test_o_diagnostico_e_o_inventario_alcancam_o_requerimento(conta, capsys):
    from django.core.management import call_command

    from processo_seletivo.diagnostico.sondas.documentos import _origens

    feito = pedir(conta)
    origens = {rotulo: list(linhas) for rotulo, linhas in _origens()}
    (linha,) = origens["requerimento de recuperação de acesso"]
    assert linha == (feito.arquivo.name, feito.content_hash, feito.pedido_em)
    Path(feito.arquivo.path).unlink()
    call_command("inventariar_arquivos")
    assert f"SEM ARQUIVO identidade.RecuperacaoDeAcesso: {feito.arquivo.name}" in (
        capsys.readouterr().out
    )


def test_quem_registra_e_quem_aprova_sabem_que_o_documento_pode_trazer_outro_nome(equipe, conta):
    """243: sem o aviso, comparar o nome recusaria a pessoa certa. O civil não aparece."""
    from processo_seletivo.identidade.application import nome_social

    civil = conta.nome_civil
    aviso = "nome diferente não é motivo para recusar"
    lucia = equipe("apoio", subject="lucia.apoio")
    assert aviso not in texto(lucia.get(pagina(conta)))
    nome_social.gravar(conta, "Lia Prado")
    # Quem registra compara primeiro, e no balcão nem há arquivo.
    dela = texto(lucia.get(pagina(conta)))
    lucia.post(pagina(conta), formulario(requerimento=pdf("a.pdf", CONTEUDO)))
    dele = texto(equipe("gestor", subject="paulo.gestor").get(pagina(conta)))
    for corpo in (dela, dele):
        assert aviso in corpo
        assert civil not in corpo
