"""O relatório do diagnóstico, do pedido ao arquivo (223, FR-12551 a FR-12556).

Gerar lê e não executa; o arquivo sai em PDF/A, com o identificador da emissão no pé; e a trilha
guarda o resumo criptográfico dos bytes que foram entregues. O arquivo não fica no servidor.
"""

import hashlib
import re
import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import acesso, pagina, relatorio
from processo_seletivo.diagnostico.domain import degraus, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico, MensagemDeTeste
from processo_seletivo.interface import diagnostico_do_ambiente_pdf as pdf
from tests.fixtures.diagnostico import administradora, ator_de, gravar_execucao, gravar_mensagem
from tests.interface.test_fluxo import texto_de_pdf_bytes

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ENDERECO = "selecao.exemplo.test"
FALHA_DO_DESPACHO = (nomes.FALHA, "O despacho dos avisos não roda há 42 minutos.")


@pytest.fixture
def ines():
    return administradora()


@pytest.fixture
def ator(ines):
    return ator_de(ines)


def _texto(conteudo):
    return " ".join(texto_de_pdf_bytes(conteudo).split())


def _emitir(ator):
    return relatorio.emitir(ator, pdf.compor, endereco_publico=ENDERECO, correlation_id="rel-1")


def test_gerar_nao_executa_e_o_arquivo_e_pdfa_com_a_emissao_no_pe(ator, ines):
    """FR-12551, FR-12554, FR-12555, SC-6106."""
    gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})

    emitido = _emitir(ator)

    assert ExecucaoDoDiagnostico.objects.count() == 1, "gerar o relatório não executa verificação"
    assert not MensagemDeTeste.objects.exists()
    assert emitido.conteudo.startswith(b"%PDF-1.")
    assert b"pdfaid:part" in emitido.conteudo, "o arquivo declara a conformidade de PDF/A"
    texto = _texto(emitido.conteudo)
    assert f"Emissão {emitido.emissao}" in texto
    assert "Relatório técnico. Não é ato do certame." in texto
    assert "Ambiente comprometido" in texto
    assert "por Inês Institucional" in texto
    quando = timezone.localtime(emitido.gerado_em)
    assert emitido.nome_do_arquivo == f"diagnostico-do-ambiente-{quando:%Y%m%d-%H%M}.pdf"
    assert re.fullmatch(r"diagnostico-do-ambiente-\d{8}-\d{4}\.pdf", emitido.nome_do_arquivo)


def test_a_trilha_guarda_o_resumo_dos_bytes_entregues_e_o_arquivo_nao_e_guardado(
    ator, ines, raiz_de_arquivos
):
    """FR-12555, SC-6109: um evento, com o resumo do arquivo e o identificador do pé."""
    gravar_execucao()

    emitido = _emitir(ator)

    evento = RegistroAuditoria.objects.get()
    assert (evento.operation, evento.permission) == (relatorio.OPERACAO, acesso.PERMISSAO)
    assert (evento.aggregate_type, evento.aggregate_id) == ("EmissaoDoRelatorio", emitido.emissao)
    assert evento.actor_subject == ines.username
    assert evento.occurred_at == emitido.gerado_em
    assert evento.detalhe == {
        "resumo_sha256": hashlib.sha256(emitido.conteudo).hexdigest(),
        "veredito": nomes.PRONTO,
    }
    assert emitido.resumo == evento.detalhe["resumo_sha256"]
    assert list(raiz_de_arquivos.rglob("*")) == [], "nenhum arquivo fica no servidor"


def test_pedir_de_novo_e_outra_emissao(ator):
    gravar_execucao()

    primeira, segunda = _emitir(ator), _emitir(ator)

    assert primeira.emissao != segunda.emissao
    assert RegistroAuditoria.objects.count() == 2


def test_o_relatorio_diz_o_mesmo_que_a_pagina_verificacao_por_verificacao(ator, ines, settings):
    """FR-12552, FR-12554, SC-6106: a mesma leitura, e nenhuma verificação a menos."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    gravar_execucao(
        {
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "evidencia-restauracao": (nomes.NAO_VERIFICADO, "Não há registro de restauração."),
            "fila-dos-avisos": (nomes.ATENCAO, "3 avisos pendentes há mais de 30 minutos."),
            "rotina-eventos-de-conversao": (nomes.NAO_SE_APLICA, "A integração está desligada."),
        }
    )
    gravar_mensagem(ines, recebimento=degraus.LIXO_ELETRONICO)
    agora = timezone.now()
    dados = pagina.ler(ator, endereco_publico=ENDERECO, agora=agora)

    texto = _texto(
        pdf.compor(
            dados,
            emissao=uuid.uuid4(),
            gerado_em=agora,
            gerado_por="Inês Institucional",
            endereco_publico=ENDERECO,
        )
    )

    for verificacao in catalogo.VERIFICACOES:
        if verificacao.codigo in pagina.DOS_DEGRAUS:
            continue
        assert verificacao.nome in texto, verificacao.codigo
    for capacidade in dados["capacidades"]:
        assert capacidade["nome"] in texto
    assert catalogo.DECLARACAO_DAS_CAPACIDADES in texto
    assert (
        "Crítica em falha — Despacho dos avisos: O despacho dos avisos não roda há 42 minutos."
        in texto
    )
    assert "Crítica sem evidência — Último teste de restauração" in texto
    for degrau in dados["degraus"]["lista"]:
        assert degrau["nome"] in texto
    assert "Um degrau não prova o seguinte." in texto
    assert "Fornecido pela infraestrutura." in texto
    assert "O que o diagnóstico não verifica" in texto
    assert "Nível de evidência" in texto and "confirmado por pessoa" not in texto
    assert "O que depende disso:" in texto and "Quem responde:" in texto
    assert dados["contagem"] in texto


def test_o_resultado_vencido_consta_como_nao_verificado(ator):
    """FR-12554: o relatório é do instante em que é gerado, e não do instante da verificação."""
    gravar_execucao(quando=timezone.now() - timedelta(days=3))

    texto = _texto(_emitir(ator).conteudo)

    assert "Prontidão não comprovada" in texto
    assert "último resultado em" in texto
    assert "venceu" in texto


def test_no_primeiro_dia_o_relatorio_sai_e_diz_que_nada_foi_verificado(ator):
    """O caso-limite "o relatório no primeiro dia": sem execução, ele não quebra nem inventa."""
    texto = _texto(_emitir(ator).conteudo)

    assert "Prontidão não comprovada" in texto
    assert pagina.SEM_EXECUCAO in texto
    assert "nenhuma registrada" in texto
    assert RegistroAuditoria.objects.get().detalhe["veredito"] == nomes.NAO_COMPROVADO


def test_quem_pediu_a_verificacao_consta_como_pessoa_e_so_quem_gerou_e_nomeado(ator, ines):
    """FR-12553, Q-PAG-4: o único nome de integrante da equipe é o de quem gerou."""
    bia = administradora("bia", nome="Bia Institucional", email="bia@exemplo.test")
    gravar_execucao(origem=nomes.DE_PESSOA, autor=bia)
    gravar_mensagem(bia)

    texto = _texto(_emitir(ator).conteudo)

    assert "Bia" not in texto and "bia@exemplo.test" not in texto
    assert "ines@exemplo.test" not in texto
    assert ", por pessoa" in texto
    assert texto.count("Inês Institucional") == 1


def test_quem_nao_tem_nome_nao_aparece_pelo_email():
    """FR-12553, e o achado da revisão de código de 24/12/2026: na tela, quem não tem nome aparece
    pelo e-mail; o relatório sai do sistema, e não leva endereço de e-mail de pessoa nenhuma."""
    sem_nome = administradora("caio", nome="", email="caio@exemplo.test")
    gravar_execucao()

    emitido = _emitir(ator_de(sem_nome))

    texto = _texto(emitido.conteudo)
    assert "caio@exemplo.test" not in texto
    assert f"por {relatorio.SEM_NOME}" in texto
    # Quem gerou continua identificado onde deve: na trilha, pela emissão.
    evento = RegistroAuditoria.objects.get(aggregate_id=emitido.emissao)
    assert evento.actor_subject == sem_nome.username
