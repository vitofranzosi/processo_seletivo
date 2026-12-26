"""O comprovante de que a entrega da convocação chegou inteira (213, FR-11720 a FR-11722).

**"Recebemos", e não "está tudo certo"** (UX-3302). O que chegou ainda vai ser conferido, e o texto
o diz antes da lista: quem ler só a lista não pode sair achando que a vaga está decidida.
"""

from dataclasses import dataclass

from processo_seletivo.avisos.domain.mensagem import linha_do_atendimento
from processo_seletivo.avisos.domain.pendencia import (
    DOCUMENTO_DE_MODALIDADE,
    NAO_E_A_CONVOCACAO,
    bloco_dos_documentos,
)
from processo_seletivo.avisos.domain.variaveis import escapar

AINDA_VAI_CONFERIR = (
    "A comissão ainda vai conferir. Se algo precisar de correção, isso aparece na página da sua "
    "convocação."
)


@dataclass(frozen=True)
class Recebido:
    nome: str
    #: *"20/12/2026, às 14h32"*.
    quando: str
    de_modalidade: bool = False


def compor(*, instituicao, assinatura, edital, recebidos, se_for_o_caso, link, atendimento):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`).

    `se_for_o_caso` é o que ninguém sabe se ela deve: calá-lo faria do comprovante uma promessa.
    """
    linhas = "\n".join(
        f"- {DOCUMENTO_DE_MODALIDADE if r.de_modalidade else r.nome}: recebido em {r.quando}"
        for r in recebidos
    )
    ressalva = (
        [
            "Se for o seu caso, ainda dá para enviar no prazo:",
            bloco_dos_documentos(se_for_o_caso),
        ]
        if se_for_o_caso
        else []
    )
    assunto = f"{instituicao} · {edital}: recebemos o que você enviou para a convocação"
    corpo = "\n\n".join(
        [
            f"Recebemos o que você enviou para a sua convocação no {edital}. {AINDA_VAI_CONFERIR}",
            linhas,
            *ressalva,
            f"Veja o que você enviou e o andamento: {link}",
            f"—\nEste é um comprovante de recebimento. {NAO_E_A_CONVOCACAO}\n"
            f"{linha_do_atendimento(atendimento)}"
            "\n"
            f"{assinatura} — Seleções\n"
            "Esta mensagem é automática; não responda.",
        ]
    )
    return escapar(assunto), escapar(corpo)


__all__ = ["AINDA_VAI_CONFERIR", "Recebido", "compor"]
