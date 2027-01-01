"""O PDF que não abre é recusado em toda entrada, e o duvidoso fica com o aviso à vista (285)."""

from datetime import timedelta
from io import StringIO
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.coincidencias.application import instrucao
from processo_seletivo.coincidencias.models import ConsultaCadastral, EvidenciaDeIdentificacao
from processo_seletivo.convocacao.models import ApresentacaoDeDocumento
from processo_seletivo.editais.models.anexos import AnexoEdital
from processo_seletivo.inscricoes.models import DocumentoSubmetido
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.arquivos import resumo
from tests.fixtures import documentos_da_convocacao as cenarios
from tests.fixtures.arquivo_pdf import pdf_de
from tests.fixtures.candidato import MARIA, identificar, pdf
from tests.fixtures.publicacao import encerrar_inscricoes
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL
from tests.integration.inscricoes.test_submissao import _completar, _enviar
from tests.interface.test_compor_anexos import edital  # noqa: F401
from tests.interface.test_compor_anexos import identificar as entrar_na_gestao
from tests.interface.test_portal_documentos_da_convocacao import (  # noqa: F401
    aluno,
    entrar_como,
    tela,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

BOM = pdf_de(b"x" * 2000)
CORTADO = BOM[:1000]
DUVIDOSO = BOM.replace(b"startxref\n", b"startxref\n9")
COM_SENHA = (
    Path(__file__).resolve().parents[2] / "fixtures/pdfs_protegidos/r4-pede-senha.pdf"
).read_bytes()
INCOMPLETO, SENHA = "está incompleto e não abre", "pede senha para abrir"
AVISO = "O arquivo anexado pode estar com defeito."


def arquivo(conteudo, nome="documento.pdf"):
    return SimpleUploadedFile(nome, conteudo, content_type="application/pdf")


def anexar(client, inscricao, conteudo, requisito=DOCUMENTO_DE_TODOS):
    rota = reverse("portal:enviar-documento", args=[inscricao.id, requisito])
    return client.post(rota, {"arquivo": arquivo(conteudo)}).content.decode()


@pytest.mark.parametrize(
    ("conteudo", "frase", "codigo"),
    [(CORTADO, INCOMPLETO, "file_incomplete"), (COM_SENHA, SENHA, "file_needs_password")],
    ids=["cortado", "com senha"],
)
def test_na_inscricao_a_recusa_explica_e_o_anterior_continua(
    client, inscricao_de_maria, conteudo, frase, codigo
):
    identificar(client, MARIA)
    anexar(client, inscricao_de_maria, BOM)

    corpo = anexar(client, inscricao_de_maria, conteudo)

    assert frase in corpo and 'role="alert"' in corpo
    assert "documento.pdf</a>" in corpo, "o anterior continua na tela"
    documento = DocumentoSubmetido.objects.get()
    assert documento.tamanho == len(BOM) and AVISO not in corpo
    assert TentativaNaoConcluida.objects.latest("pk").motivo == codigo


def test_o_duvidoso_e_guardado_igual_e_o_aviso_fica_ate_ser_trocado(client, inscricao_de_maria):
    identificar(client, MARIA)

    assert AVISO in anexar(client, inscricao_de_maria, DUVIDOSO)

    with DocumentoSubmetido.objects.get().arquivo.open("rb") as guardado:
        assert guardado.read() == DUVIDOSO, "o GPS não conserta nem regrava"
    depois_de_outro = anexar(client, inscricao_de_maria, BOM, DOCUMENTO_DO_PERFIL)
    assert depois_de_outro.count(AVISO) == 1, "anexar outro não apaga o aviso"
    for rota in ("inscricao", "revisao"):
        pagina_ = client.get(reverse(f"portal:{rota}", args=[inscricao_de_maria.id]))
        assert pagina_.content.decode().count(AVISO) == 1, rota
    endereco = reverse(
        "portal:documento-do-candidato", args=[inscricao_de_maria.id, DOCUMENTO_DE_TODOS]
    )
    assert f'<a href="{endereco}"' in depois_de_outro
    assert AVISO not in anexar(client, inscricao_de_maria, BOM)


def trocar_o_guardado(raiz, conteudo):
    """O rascunho de antes da regra: recebido pelo GPS, com o resumo certo do que recebeu."""
    documento = DocumentoSubmetido.objects.get(requirement_id=DOCUMENTO_DE_TODOS)
    (raiz / documento.arquivo.name).write_bytes(conteudo)
    documento.tamanho, documento.content_hash = len(conteudo), resumo(arquivo(conteudo))
    documento.save()


def test_o_que_foi_recebido_antes_da_regra_e_dito_e_nao_vira_inscricao(
    client, inscricao_de_maria, raiz_de_arquivos
):
    completa = _completar(inscricao_de_maria)
    trocar_o_guardado(raiz_de_arquivos, CORTADO)
    identificar(client, MARIA)

    revisao = client.get(reverse("portal:revisao", args=[completa.id])).content.decode()
    with pytest.raises(DomainError) as recusa:
        _enviar(completa)

    assert "O arquivo anexado não abre" in revisao
    assert recusa.value.code == "file_incomplete" and "rg.pdf" in recusa.value.detail


def test_encerradas_as_inscricoes_o_aviso_some(client, api_client, selecao, inscricao_de_maria):
    """Ele manda trocar o arquivo, e já não há como (FR-19102)."""
    identificar(client, MARIA)
    anexar(client, inscricao_de_maria, DUVIDOSO)

    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(minutes=1))

    for rota in ("inscricao", "revisao"):
        corpo = client.get(reverse(f"portal:{rota}", args=[inscricao_de_maria.id])).content.decode()
        assert "documento.pdf</a>" in corpo and AVISO not in corpo, rota


def test_o_inventario_conta_os_rascunhos_e_nao_diz_de_quem(
    client, inscricao_de_maria, raiz_de_arquivos
):
    identificar(client, MARIA)
    anexar(client, inscricao_de_maria, DUVIDOSO, DOCUMENTO_DO_PERFIL)
    anexar(client, inscricao_de_maria, BOM)
    trocar_o_guardado(raiz_de_arquivos, CORTADO)
    saida = StringIO()

    call_command("inventariar_pdfs_que_nao_abrem", stdout=saida)

    dito = saida.getvalue()
    assert f"{inscricao_de_maria.id}: incompleto" in dito
    assert "2 arquivos em rascunhos: 1 incompleto, 0 pede senha, 1 talvez com defeito" in dito
    assert MARIA.nome not in dito and "documento.pdf" not in dito


def test_a_enviada_nao_se_mexe_nem_recebe_aviso(client, inscricao_de_maria):
    completa = _completar(inscricao_de_maria)
    identificar(client, MARIA)
    anexar(client, completa, DUVIDOSO)
    completa.refresh_from_db()

    _enviar(completa)

    for rota in ("inscricao", "comprovante"):
        corpo = client.get(reverse(f"portal:{rota}", args=[completa.id])).content.decode()
        assert AVISO not in corpo


def test_o_arquivo_que_sumiu_nao_derruba_a_pagina(client, inscricao_de_maria, raiz_de_arquivos):
    identificar(client, MARIA)
    outro = pdf_de(b"so neste teste")
    anexar(client, inscricao_de_maria, BOM)
    trocar_o_guardado(raiz_de_arquivos, outro)
    (raiz_de_arquivos / DocumentoSubmetido.objects.get().arquivo.name).unlink()

    pagina_ = client.get(reverse("portal:inscricao", args=[inscricao_de_maria.id]))

    assert pagina_.status_code == 200 and AVISO not in pagina_.content.decode()


def test_na_convocacao_recusa_no_cartao_e_avisa_na_duvida(aluno, gestor, client):  # noqa: F811
    pessoa, convocacao = cenarios.convocar_primeira(aluno, gestor)
    entrar_como(client, pessoa)
    alvo = cenarios.item(convocacao, cenarios.CERTIDAO)
    rota = reverse("portal:apresentar-documento-da-convocacao", args=[pessoa.id, alvo.id])

    client.post(rota, {"arquivo": arquivo(COM_SENHA)})
    assert SENHA in tela(client, pessoa) and not ApresentacaoDeDocumento.objects.exists()

    client.post(rota, {"arquivo": arquivo(DUVIDOSO)})
    assert AVISO in tela(client, pessoa)


def test_na_identificacao_e_recusado(client, caso_de_cpf_da_maria):
    from tests.portal.test_evidencia_de_identificacao import _enviar as enviar_evidencia

    identificar(client, MARIA)

    corpo = enviar_evidencia(client, caso_de_cpf_da_maria, arquivo(CORTADO)).content.decode()

    assert INCOMPLETO in corpo and not EvidenciaDeIdentificacao.objects.exists()


def test_na_consulta_cadastral_e_recusado(caso_de_cpf_da_maria):
    from tests.conftest import ator_institucional

    with pytest.raises(DomainError, match=SENHA):
        instrucao.registrar_consulta(
            ator=ator_institucional("presidente", "comissao:gerir"),
            caso=caso_de_cpf_da_maria.caso,
            resultado=ConsultaCadastral.Resultado.values[0],
            comprovante=arquivo(COM_SENHA),
        )
    assert not ConsultaCadastral.objects.exists()


def test_no_anexo_do_edital_e_recusado(client, seletor_ligado, edital):  # noqa: F811
    entrar_na_gestao(client, "ana.elaboradora", ["elaborador"])

    resposta = client.post(
        reverse("interface:anexos", args=[edital.id]),
        {"acao": "anexar", "rotulo": "ANEXO I", "arquivo": arquivo(COM_SENHA)},
        follow=True,
    )

    corpo = resposta.content.decode()
    assert SENHA in corpo and "comissão não tem a senha" not in corpo
    assert not AnexoEdital.objects.filter(edital=edital).exists()


def test_o_bom_passa_sem_uma_palavra(client, inscricao_de_maria):
    """Nunca "documento válido": o GPS não sabe se está legível, certo ou autêntico."""
    identificar(client, MARIA)

    corpo = client.post(
        reverse("portal:enviar-documento", args=[inscricao_de_maria.id, DOCUMENTO_DE_TODOS]),
        {"arquivo": pdf()},
    ).content.decode()

    assert AVISO not in corpo and "válido" not in corpo
