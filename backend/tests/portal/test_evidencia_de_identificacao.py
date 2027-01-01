from pathlib import Path

import pytest
from django.urls import reverse

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao
from tests.fixtures.candidato import MARIA, identificar, imagem, pdf

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _rota(cenario):
    return reverse("portal:identificacao", args=[cenario.inscricao.id])


def _enviar(client, cenario, arquivo):
    return client.post(
        _rota(cenario),
        {"tipo": EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO, "arquivo": arquivo},
        follow=True,
    )


def test_upload_pdf_mostra_comprovante_sem_alterar_a_inscricao(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    antes = (
        caso_de_cpf_da_maria.inscricao.status,
        caso_de_cpf_da_maria.inscricao.protocolo,
        caso_de_cpf_da_maria.inscricao.versao_aceita_id,
    )

    resposta = _enviar(client, caso_de_cpf_da_maria, pdf("identidade.pdf", b"primeira"))
    evidencia = EvidenciaDeIdentificacao.objects.get()
    caso_de_cpf_da_maria.inscricao.refresh_from_db()

    assert resposta.status_code == 200
    assert "Documento recebido" in resposta.content.decode()
    assert evidencia.sha256 in resposta.content.decode()
    assert evidencia.arquivo.name.startswith(f"coincidencias/{caso_de_cpf_da_maria.caso.id}/")
    assert (
        caso_de_cpf_da_maria.inscricao.status,
        caso_de_cpf_da_maria.inscricao.protocolo,
        caso_de_cpf_da_maria.inscricao.versao_aceita_id,
    ) == antes


def test_reenvio_identico_e_idempotente(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    _enviar(client, caso_de_cpf_da_maria, pdf("um.pdf", b"igual"))
    _enviar(client, caso_de_cpf_da_maria, pdf("dois.pdf", b"igual"))

    assert EvidenciaDeIdentificacao.objects.count() == 1


def test_substituicao_preserva_a_cadeia_e_os_bytes_anteriores(
    client, caso_de_cpf_da_maria, settings
):
    identificar(client, MARIA)
    _enviar(client, caso_de_cpf_da_maria, pdf("um.pdf", b"primeiro"))
    primeira = EvidenciaDeIdentificacao.objects.get()
    _enviar(client, caso_de_cpf_da_maria, pdf("dois.pdf", b"segundo"))
    segunda = EvidenciaDeIdentificacao.objects.get(antecessora=primeira)

    assert primeira.sucessora == segunda
    assert Path(settings.ARQUIVOS_CANDIDATOS_RAIZ, primeira.arquivo.name).exists()
    assert Path(settings.ARQUIVOS_CANDIDATOS_RAIZ, segunda.arquivo.name).exists()


def test_imagem_renomeada_de_pdf_e_recusada(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)

    resposta = _enviar(client, caso_de_cpf_da_maria, imagem("identidade.pdf"))

    assert "imagem" in resposta.content.decode()
    assert not EvidenciaDeIdentificacao.objects.exists()


def test_hash_divergente_impede_a_entrega(client, caso_de_cpf_da_maria, settings):
    identificar(client, MARIA)
    _enviar(client, caso_de_cpf_da_maria, pdf("identidade.pdf", b"original"))
    evidencia = EvidenciaDeIdentificacao.objects.get()
    caminho = Path(settings.ARQUIVOS_CANDIDATOS_RAIZ, evidencia.arquivo.name)
    caminho.write_bytes(b"%PDF-1.4\nadulterado")

    resposta = client.get(
        reverse(
            "portal:evidencia-de-identificacao",
            args=[caso_de_cpf_da_maria.inscricao.id, evidencia.id],
        )
    )

    assert resposta.status_code == 409
    assert resposta["Cache-Control"].startswith("no-store")


def test_minhas_inscricoes_oferece_a_acao_sem_expor_o_caso(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    # A primeira abertura do acesso leva à pendência (191, FR-9320); a lista é a segunda.
    assert client.get(reverse("portal:inscricoes")).status_code == 302

    corpo = client.get(reverse("portal:inscricoes")).content.decode()

    # O rótulo diz a ação, e não o assunto (191, FR-9304).
    assert "Confirme sua identidade" in corpo
    assert reverse("portal:identificacao", args=[caso_de_cpf_da_maria.inscricao.id]) in corpo
    assert str(caso_de_cpf_da_maria.caso.id) not in corpo


def test_comprovante_confirma_envio_antes_de_indicar_a_acao(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)

    corpo = client.get(
        reverse("portal:comprovante", args=[caso_de_cpf_da_maria.inscricao.id])
    ).content.decode()

    assert "Sua inscrição foi enviada" in corpo
    assert "Há uma ação de identificação" in corpo
    assert "Ela não cancela o envio" in corpo


def test_lista_muda_para_documento_recebido_depois_do_upload(client, caso_de_cpf_da_maria):
    identificar(client, MARIA)
    _enviar(client, caso_de_cpf_da_maria, pdf("identidade.pdf"))

    corpo = client.get(reverse("portal:inscricoes")).content.decode()

    assert "Documento recebido" in corpo
    assert "Ver identificação" in corpo
