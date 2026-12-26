"""A ordem que sairia sem os cotistas à espera da verificação não se emite (225, FR-12768).

Quem a verificação da reserva ainda retém não participa da Etapa que a ordem lê, e por isso não
apareceria nela nem como "sem posição": a lista reservada sairia dizendo que ninguém concorreu, e as
vagas dela seriam contadas sobre uma ordem sem os donos. A recusa vale para todas as listas do
Perfil, porque o cotista concorre também à ampla.

Três portas a leem: o comando da ordem, a conferência do gesto da condução e a relação do sorteio
que tem Etapa de habilitação — congelada sem eles, ela os deixaria fora do sorteio.
"""

from processo_seletivo.classificacao.domain.universo import por_identidade
from processo_seletivo.resultados.application.prontidao import esperam_fora_da_ordem
from processo_seletivo.shared.api.problems import DomainError

CODIGO = "ordem_antes_da_verificacao"


def recusar(*, edital, conteudo, perfil_id, marco_id):
    """Levanta a recusa quando alguém do Perfil ainda espera; sem ninguém, não faz nada."""
    perfil = por_identidade(conteudo.get("profiles"), perfil_id) or {}
    marco = por_identidade(perfil.get("classificationMilestones"), marco_id) or {}
    esperam = len(
        esperam_fora_da_ordem(edital=edital, conteudo=conteudo, perfil_id=perfil_id, marco=marco)
    )
    if not esperam:
        return
    quem = (
        "1 inscrição deste Perfil ainda espera a verificação, e ficaria"
        if esperam == 1
        else f"{esperam} inscrições deste Perfil ainda esperam a verificação, e ficariam"
    )
    raise DomainError(
        CODIGO,
        # "Ou antes dela": quem falta na Prova nem chega à verificação, e a ausência é de lá.
        f"{quem} fora da classificação. Registre primeiro o resultado que falta, ou a ausência, na "
        "Etapa de verificação ou antes dela.",
        409,
        campo="marco",
    )
