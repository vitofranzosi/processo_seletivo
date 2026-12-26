"""De que versão é o «antes» que a tela da Retificação mostra (123, M3).

A Retificação se compõe sobre a última versão publicada, mesmo que ela só passe a valer depois, e é
o certo: é a base que a publicação confere. O defeito estava no nome — a coluna dizia "vigente hoje"
sobre conteúdo que ainda não vigorava. Aqui a base se descreve pelo que ela **incorpora** e por
**quando vale**; nada aqui a escolhe nem a muda (FR-3936).
"""

from django.utils import timezone

from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada


def descrever(versao):
    """O que a versão incorpora, com a data de cada publicação, e a situação de vigência agora.

    O que ela incorpora sai de `applied_publications`, como na consolidação do documento (054), e
    não da publicação que a materializou: publicar fora da ordem de vigência rematerializa versões,
    e aquela deixa de ser "a Retificação da base" (D-006). O número é o que o detalhe do Edital
    mostra: a Publicação original é a nº 1, e a primeira Retificação, a nº 2.
    """
    publicacoes = Publicacao.objects.filter(edital_id=versao.edital_id).order_by(
        "publication_order"
    )
    do_edital = (
        VersaoConsolidada.objects.filter(edital_id=versao.edital_id)
        .order_by("-valid_from", "-materialized_at")
        .values_list("pk", flat=True)
    )
    agora = timezone.now()
    # A rematerializada com o mesmo início também foi sucedida, ainda que ele seja futuro: dizer que
    # ela "passa a vigorar em" prometeria o que não vai acontecer.
    ultima_do_inicio = do_edital.filter(valid_from=versao.valid_from).first()
    return {
        "original_em": publicacoes.filter(revisao__isnull=False)
        .values_list("published_at", flat=True)
        .first(),
        "retificacoes": publicacoes.filter(
            pk__in=versao.applied_publications or [], revisao__isnull=True
        ).values("publication_order", "published_at"),
        "inicio": versao.valid_from,
        "vigora": do_edital.filter(valid_from__lte=agora).first() == versao.pk,
        "futura": versao.valid_from > agora and ultima_do_inicio == versao.pk,
    }
