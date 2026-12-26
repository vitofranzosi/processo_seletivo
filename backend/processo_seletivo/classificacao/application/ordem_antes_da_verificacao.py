"""A ordem que sairia sem os cotistas à espera da verificação não se emite (225, FR-12768).

Quem a verificação da reserva ainda retém não participa da Etapa que a ordem lê, e por isso não
apareceria nela nem como "sem posição": a lista reservada sairia dizendo que ninguém concorreu, e as
vagas dela seriam contadas sobre uma ordem sem os donos. A recusa vale para todas as listas do
Perfil, porque o cotista concorre também à ampla.

Duas portas a leem: o comando, e a conferência do gesto da condução.
"""

from processo_seletivo.resultados.application.prontidao import esperam_fora_da_ordem
from processo_seletivo.shared.api.problems import DomainError

CODIGO = "ordem_antes_da_verificacao"


def recusar(*, edital, conteudo, perfil_id, marco):
    """Levanta a recusa quando alguém do Perfil ainda espera; sem ninguém, não faz nada."""
    esperam = len(
        esperam_fora_da_ordem(edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco)
    )
    if not esperam:
        return
    quem = (
        "1 inscrição deste Perfil ainda espera"
        if esperam == 1
        else f"{esperam} inscrições deste Perfil ainda esperam"
    )
    raise DomainError(
        CODIGO,
        f"{quem} a verificação, e ficaria fora da ordem. Registre primeiro o resultado, ou a "
        "ausência, na Etapa de verificação."
        if esperam == 1
        else f"{quem} a verificação, e ficariam fora da ordem. Registre primeiro o resultado, ou "
        "a ausência, na Etapa de verificação.",
        409,
        campo="marco",
    )
