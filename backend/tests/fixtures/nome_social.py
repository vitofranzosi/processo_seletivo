"""Uma pessoa com nome social (243): a conta dela, e o ato que o informa."""

from django.utils import timezone

from processo_seletivo.identidade.application import nome_social
from processo_seletivo.identidade.models import CandidateIdentity

LIA = "Lia Prado"


def conta_de(inscricao):
    """A conta de quem se inscreveu. O cenário que grava a inscrição direto não a cria."""
    conta, _ = CandidateIdentity.objects.get_or_create(
        subject=inscricao.identity_subject,
        defaults={
            "nome_civil": inscricao.nome_civil,
            "cpf_normalizado": inscricao.cpf_normalizado,
            "created_at": timezone.now(),
        },
    )
    return conta


def informar(inscricao, nome=LIA, **kwargs):
    """O ato, e a inscrição relida."""
    nome_social.gravar(conta_de(inscricao), nome, **kwargs)
    inscricao.refresh_from_db()
    return inscricao
