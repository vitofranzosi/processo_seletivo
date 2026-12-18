"""Os sinais baratos de "há trabalho possível aqui", por base (196, R-003, R-004, D-009).

Rodar a derivação do andamento em todo Edital da unidade, para quem tem um papel da unidade,
custaria de 0,7 a 4 mil consultas com 30 Editais (a matriz de cobertura da `196`). Cada função aqui
responde, em **consultas de número fixo**, em que Editais a derivação pode achar trabalho daquela
base; a página deriva só neles, e uma vez por Edital.

**Todo pré-filtro é superconjunto** (R-004): pode trazer Edital sem trabalho — paga a derivação à
toa —, e nunca pode deixar de trazer um com trabalho. Quem o prova é o teste de coerência sem
pré-filtro (`tests/interface/test_minhas_atividades_coerencia.py`), que deriva todos os Editais da
unidade e confere que as células SUA estão na página. Nenhuma regra de "sua" mora aqui.
"""

from django.db.models import Exists, OuterRef


def _editais_com_andamento(escopo):
    """Os Editais publicados ou encerrados de Processos não finais da unidade."""
    from processo_seletivo.interface.andamento import ESTADOS_COM_ANDAMENTO
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
    from processo_seletivo.processos.models import Edital

    return (
        Edital.objects.filter(processo__institution_scope=escopo, status__in=ESTADOS_COM_ANDAMENTO)
        .exclude(processo__status__in=PROCESSO_FINAL)
        .select_related("processo")
        .order_by("year", "number", "id")
    )


def resultados_a_publicar(escopo):
    """Os Editais com resultado que pode esperar publicação (linhas 38, 61, 62, 64 da matriz).

    Duas fontes, e cada uma superconjunto: um ato de ordenação sem publicação definitiva — o
    preliminar, o definitivo e o vigente depois de uma sucessora partem dele —; e uma Etapa com
    publicação própria, pelo vínculo do Evento, sem a publicação definitiva dela.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.divulgacao.models import (
        Natureza,
        PublicacaoDaEtapa,
        PublicacaoResultado,
    )
    from processo_seletivo.editais.models.cronograma import EventoCronograma

    ordem_sem_definitivo = AtoDeOrdenacao.objects.filter(edital=OuterRef("pk")).exclude(
        Exists(PublicacaoResultado.objects.filter(ato=OuterRef("pk"), natureza=Natureza.DEFINITIVA))
    )
    etapa_sem_definitivo = EventoCronograma.objects.filter(
        cronograma__edital=OuterRef("pk"), etapa_do_resultado__isnull=False
    ).exclude(
        Exists(
            PublicacaoDaEtapa.objects.filter(
                edital=OuterRef(OuterRef("pk")),
                etapa_id=OuterRef("etapa_do_resultado_id"),
                natureza=PublicacaoDaEtapa.Natureza.DEFINITIVA,
            )
        )
    )
    return list(
        _editais_com_andamento(escopo).filter(
            Exists(ordem_sem_definitivo) | Exists(etapa_sem_definitivo)
        )
    )


def editais_com_definicao(escopo):
    """Os Editais com os documentos da formalização definidos (linha 83): só neles falta designar.

    Sem definição, a causa é "definir", que é de quem conduz, e não de quem designa.
    """
    from processo_seletivo.formalizacao.models import DefinicaoDosDocumentosDaFormalizacao

    return list(
        _editais_com_andamento(escopo).filter(
            Exists(DefinicaoDosDocumentosDaFormalizacao.objects.filter(edital=OuterRef("pk")))
        )
    )


def editais_designados(ator):
    """Os Editais em que a pessoa tem designação vigente para a formalização (linha 84)."""
    from processo_seletivo.formalizacao.domain.autorizacao import designacoes_vigentes

    if ator is None or not getattr(ator, "subject", ""):
        return []
    ids = designacoes_vigentes(pessoa=ator.subject).values("edital_id")
    return list(_editais_com_andamento(ator.institution_scope).filter(id__in=ids))
