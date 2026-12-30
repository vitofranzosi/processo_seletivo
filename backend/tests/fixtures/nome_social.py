"""Uma pessoa com nome social (243): a conta dela, e o ato que o informa."""

from django.apps import apps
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


class NaEpoca:
    """Os modelos com a coluna que havia: a `243` separou `nome_civil`, e a migration é antiga."""

    def get_model(self, app, nome):
        modelo = apps.get_model(app, nome)
        if nome != "CandidateIdentity":
            return modelo

        class Contas:
            def __getattr__(self, atributo):
                return getattr(modelo.objects, atributo)

            def create(self, *, nome, **campos):
                return modelo.objects.create(nome_civil=nome, **campos)

        return type("CandidateIdentity", (), {"objects": Contas()})
