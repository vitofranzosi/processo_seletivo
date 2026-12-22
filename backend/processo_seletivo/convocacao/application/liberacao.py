"""A chave da renúncia à vaga (208, FR-11280 a FR-11283).

**Uma pergunta, num lugar só.** O alcance da desistência, a desistência depois do aceite e a oferta
no portal dependem da mesma chave, porque dependem das mesmas validações institucionais. Produção a
herda desligada, e só a liga citando o registro das respostas (`config/settings/production.py`).

**A chave governa o que se grava daqui em diante, e nunca o que se lê.** O alcance já gravado
continua valendo e a renúncia já confirmada continua registrável: uma chave que os desfizesse
revogaria ato sem ato, que é a razão da `194` para a suspensão já publicada.
"""

from django.conf import settings

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao


def ligada():
    return bool(getattr(settings, "RENUNCIA_A_VAGA", False))


def alcance_do_desfecho(especie):
    """O alcance do efeito que este desfecho grava **agora** (FR-11200, FR-11206, FR-11282)."""
    if not ligada():
        return nomes_da_ocupacao.ALCANCE_RECORTE
    return nomes.ALCANCE_POR_DESFECHO.get(especie, nomes_da_ocupacao.ALCANCE_RECORTE)


__all__ = ["alcance_do_desfecho", "ligada"]
