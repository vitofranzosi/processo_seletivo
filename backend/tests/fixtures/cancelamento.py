"""A inscrição enviada de Maria, pronta para cancelar, e o código que a titular recebe (190).

Compartilhado pelos testes do banco, do comando, dos efeitos e do portal: os quatro partem do mesmo
estado — uma inscrição **enviada**, dentro do período —, e montá-lo de quatro jeitos faria cada
arquivo testar uma variação da fixture em vez do cancelamento.
"""

from processo_seletivo.identidade.application import desafio
from processo_seletivo.inscricoes.application import cancelamento
from processo_seletivo.inscricoes.application.rascunho import anexar_documento, gravar_dados
from processo_seletivo.inscricoes.application.submissao import enviar_inscricao
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, PERFIL_DOCENTE, TELEFONE, pdf, registrar
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

DECLARACOES = {"veracidade": True, "ciencia": True}


def preencher(inscricao, identidade=MARIA, documentos=None):
    """O rascunho com dados e documentos, pronto para o envio.

    O documento do Perfil só se aplica ao docente: anexá-lo ao técnico é 404.
    """
    if documentos is None:
        documentos = (DOCUMENTO_DE_TODOS,)
        if str(inscricao.profile_id) == str(PERFIL_DOCENTE):
            documentos += (DOCUMENTO_DO_PERFIL,)
    inscricao = gravar_dados(
        identidade=identidade,
        inscricao=inscricao,
        dados={
            "nome_civil": identidade.nome,
            "cpf": identidade.cpf,
            "email": identidade.email,
            "modality_id": MODALIDADE_AC,
            "telefone": TELEFONE,
        },
    )
    for requisito in documentos:
        anexar_documento(
            identidade=identidade, inscricao=inscricao, requirement_id=requisito, arquivo=pdf()
        )
    inscricao.refresh_from_db()
    return inscricao


def enviar(inscricao, identidade=MARIA, chave="envio-190"):
    """Preenche e envia: a inscrição que o cancelamento pressupõe."""
    return enviar_inscricao(
        identidade=identidade,
        inscricao=preencher(inscricao, identidade),
        declaracoes=DECLARACOES,
        idempotency_key=chave,
    )


def codigo_para(inscricao, identidade=MARIA):
    """O código de cancelamento **desta** inscrição, como a titular o receberia por e-mail."""
    registro = registrar(identidade)
    principal = cancelamento.principal_da_conta(registro)
    _recibo, codigo = desafio.solicitar(
        email_canonico=principal.email_canonico,
        finalidade=cancelamento.FINALIDADE,
        alvo=inscricao.pk,
    )
    return codigo


def cancelar(inscricao, *, codigo=None, ciente=True, motivo="", chave=None, identidade=MARIA):
    """O comando inteiro, com o código certo quando nenhum é dado."""
    if codigo is None:
        codigo = codigo_para(inscricao, identidade)
    return cancelamento.cancelar(
        identidade=identidade,
        registro=registrar(identidade),
        inscricao=inscricao,
        codigo=codigo,
        ciente=ciente,
        motivo=motivo,
        idempotency_key=chave or f"cancelamento-{inscricao.pk}",
    )


def fechar_o_prazo(monkeypatch):
    """O período de inscrições encerrado, só para o cancelamento.

    O relógio do domínio é o conteúdo publicado, e publicar o fim no passado é outra feature; aqui
    basta a pergunta que o cancelamento faz responder "não". Desde a 194 a pergunta não é mais a
    do envio, `recebe_inscricoes`, e sim `admite_cancelamento`, que também admite as inscrições
    suspensas (`Q-SUS-6` da 194).
    """
    monkeypatch.setattr(
        "processo_seletivo.inscricoes.application.cancelamento.admite_cancelamento",
        lambda **_: False,
    )
