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

from django.db.models import Exists, OuterRef, Subquery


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

    **E, desde 18/12, a publicação das inscrições** (linhas 20 a 22, FR-9815): Edital com inscrição
    enviada e sem homologação vigente. Na mesma consulta, e não numa à parte: a base do Publicador
    continua com o termo constante de antes. O período encerrado não se pergunta aqui — está no
    conteúdo publicado —, e o Edital com inscrições abertas paga a derivação à toa (R-004).

    **O Edital que já publicou a relação e cuja análise vem só depois da classificação sai** (code
    review do #648): ali nada mais é devido (opção A), e sem esta saída ele ficaria candidato para
    sempre, pagando a derivação inteira a cada abertura da página. A pergunta é do conteúdo; as
    versões vigentes se leem em lote, e só quando há candidato nesse estado.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.divulgacao.models import (
        Natureza,
        PublicacaoDaEtapa,
        PublicacaoDasInscricoes,
        PublicacaoResultado,
    )
    from processo_seletivo.editais.models.cronograma import EventoCronograma
    from processo_seletivo.inscricoes.models import Inscricao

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
    inscricoes_sem_homologacao = Exists(
        Inscricao.objects.filter(edital=OuterRef("pk"), status=Inscricao.Status.SUBMETIDA)
    ) & ~Exists(
        PublicacaoDasInscricoes.objects.filter(
            edital=OuterRef("pk"), sucessoras__isnull=True, natureza="HOMOLOGACAO"
        )
    )
    candidatos = list(
        _editais_com_andamento(escopo)
        .filter(
            Exists(ordem_sem_definitivo) | Exists(etapa_sem_definitivo) | inscricoes_sem_homologacao
        )
        .annotate(
            _resultado=Exists(ordem_sem_definitivo),
            _etapa=Exists(etapa_sem_definitivo),
            _inscricoes=Subquery(
                PublicacaoDasInscricoes.objects.filter(
                    edital=OuterRef("pk"), sucessoras__isnull=True
                ).values("natureza")[:1]
            ),
        )
    )
    return _sem_a_relacao_ja_cumprida(candidatos)


def _sem_a_relacao_ja_cumprida(candidatos):
    """Tira o candidato só pelas inscrições que já publicou a relação e tem a análise só depois da
    classificação: nada mais lhe é devido (196, FR-9815, opção A de 18/12)."""
    from processo_seletivo.interface.andamento import ANALISE_DEPOIS, analise_das_inscricoes
    from processo_seletivo.publicacoes.application.selectors import versoes_vigentes

    so_a_relacao = [
        e.id for e in candidatos if not (e._resultado or e._etapa) and e._inscricoes == "RECEBIDAS"
    ]
    if not so_a_relacao:
        return candidatos
    cumpridos = {
        edital_id
        for edital_id, versao in versoes_vigentes(edital_ids=so_a_relacao).items()
        if analise_das_inscricoes(versao.content)[0] == ANALISE_DEPOIS
    }
    return [e for e in candidatos if e.id not in cumpridos]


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


def editais_sem_presidencia(escopo):
    """Os Editais de Processos sem presidência ativa: onde a condução é do Gestor (Q-MA-1)."""
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.comissoes.models import MembroComissao

    presidencia = MembroComissao.objects.filter(
        processo=OuterRef("processo"), ativo=True, funcao=Funcao.PRESIDENTE
    )
    return list(_editais_com_andamento(escopo).exclude(Exists(presidencia)))


def editais_do_documento(escopo):
    """Os Editais da unidade em que um ato do documento pode estar pendente: os de antes da
    publicação, e os publicados, pela Retificação em curso e pelos recursos (R-006). É a leitura da
    `104` na Lista, que não cresce com o número de Editais (a FR-2806 da `104`).

    **O Processo encerrado fica**, e só o cancelado sai: o recurso que espera decisão continua
    julgável depois do encerramento, e o Edital encerrado continua retificável (A-09). Sem isto, a
    página esconderia um ato que o domínio aceita — o defeito que a `196` existe para corrigir.
    """
    from processo_seletivo.processos.models import Edital

    return list(
        Edital.objects.filter(
            processo__institution_scope=escopo,
            status__in=("EM_ELABORACAO", "EM_REVISAO", "HOMOLOGADO", "PUBLICADO", "ENCERRADO"),
        )
        .exclude(processo__status="CANCELADO")
        .select_related("processo")
        .order_by("year", "number", "id")
    )
