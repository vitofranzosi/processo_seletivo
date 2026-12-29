"""O PDF do Requerimento de uma pessoa: o que o setor lê, e o que o responsável assina (221, 242).

Um lugar só para o que se escreve dele. O setor e o estudante recebem **o mesmo documento**
(FR-14453); o que muda é o campo de assinatura, que só existe onde o Edital a exige.
"""

from django.utils import timezone

from processo_seletivo.requerimentos.domain import rotulos
from processo_seletivo.requerimentos.infrastructure.documento import Assinatura, render_pdf


def _instante(valor):
    if valor is None:
        return ""
    return f"{timezone.localtime(valor):%d/%m/%Y, às %Hh%M}"


def codigo_do_envio(requerimento):
    """O que distingue este envio do anterior, no papel e na tela (242, FR-14454).

    O começo do identificador basta: a comparação é entre os envios de uma pessoa só.
    """
    return str(requerimento.id).split("-")[0].upper()


def montar(requerimento, inscricao, edital, perfil_nome, *, fora=(), assinatura=None):
    return render_pdf(
        requerimento,
        protocolo=inscricao.protocolo,
        identificacao=[
            ("Edital", f"{edital.number}/{edital.year}"),
            ("Perfil", perfil_nome),
            ("Nome", inscricao.nome),
            ("Inscrição", inscricao.protocolo),
            ("CPF", inscricao.cpf),
        ],
        envio=[
            ("Enviado em", _instante(requerimento.enviado_em)),
            (
                "Declaração de veracidade aceita em",
                _instante(requerimento.declaracao_aceita_em),
            ),
        ],
        fora=fora,
        assinatura=assinatura,
    )


def para_assinar(requerimento, inscricao, edital, perfil_nome):
    """O documento com o campo de assinatura do responsável legal (242, FR-14453)."""
    from processo_seletivo.formalizacao.domain.nomes import CAMPOS_FORA_DO_SETOR
    from processo_seletivo.requerimentos.application.preencher import declaracao_publicada

    return montar(
        requerimento,
        inscricao,
        edital,
        perfil_nome,
        fora=CAMPOS_FORA_DO_SETOR,
        assinatura=Assinatura(
            declaracao=declaracao_publicada(requerimento.versao_aceita.content),
            estudante=inscricao.nome,
            aceita_em=_instante(requerimento.declaracao_aceita_em),
            responsavel=requerimento.responsavel_nome,
            cpf=rotulos.legivel("responsavel_cpf", requerimento.responsavel_cpf),
            vinculo=rotulos.legivel("responsavel_vinculo", requerimento.responsavel_vinculo),
            codigo=codigo_do_envio(requerimento),
        ),
    )


__all__ = ["codigo_do_envio", "montar", "para_assinar"]
