"""O texto do aviso de que há resultado na convocação (156, FR-6433 a FR-6435).

**Diz que há resultado, e nunca qual** (1ª decisão da spec): a espécie de um indeferimento pode
revelar dado sensível de quem concorre por reserva, e o e-mail vai a uma caixa que outra pessoa pode
ler. Por isso o texto é o mesmo para todas as espécies, e não leva nome, CPF, protocolo, modalidade,
posição nem fundamento.

**Função pura, e o texto sai congelado**, como o da pendência e o da convocação publicada.
"""

from processo_seletivo.avisos.domain.convocacao import COMO_ENTRAR
from processo_seletivo.avisos.domain.mensagem import linha_do_atendimento
from processo_seletivo.avisos.domain.variaveis import escapar

NAO_E_O_REGISTRO = (
    "Este aviso não é o registro oficial e não altera prazo nem resultado. O que vale é o que está "
    "na sua área do candidato e o que o Edital publica."
)


def compor(*, instituicao, assinatura, edital, link, atendimento):
    """O assunto e o corpo finais, com as chaves escapadas para o despacho (`066`)."""
    assunto = f"{instituicao} · {edital}: há resultado registrado na sua convocação"
    corpo = "\n\n".join(
        [
            f"Há resultado registrado da sua convocação no {edital}. Para ver o resultado e o que "
            "fazer depois, entre na sua área do candidato.",
            f"Ver o resultado: {link}",
            COMO_ENTRAR,
            f"—\n{NAO_E_O_REGISTRO}\n"
            f"{linha_do_atendimento(atendimento)}"
            "\n"
            f"{assinatura} — Seleções\n"
            "Esta mensagem é automática; não responda.",
        ]
    )
    return escapar(assunto), escapar(corpo)


__all__ = ["NAO_E_O_REGISTRO", "compor"]
