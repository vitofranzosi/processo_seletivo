"""As funções da comissão, e o invariante de governança que depende delas.

A V1 tem duas funções e nenhuma taxonomia aberta (FR-011). A presidência não é papel do sistema:
é vínculo, e vive na linha do membro (D-011).
"""

from django.contrib.auth import get_user_model
from django.db.models import Exists, OuterRef

from processo_seletivo.comissoes.models import Funcao, MembroComissao

PRESIDENTE = Funcao.PRESIDENTE
MEMBRO = Funcao.MEMBRO


def com_o_acesso(membros):
    """Cada membro diz se a pessoa está com o acesso suspenso (`acesso_suspenso`), na consulta dele.

    Suspenso pela instituição, que é o `is_active` falso, ou pela unidade do Processo (249,
    FR-15213): nos dois a pessoa fica sem ator ali. Quem não tem conta no GPS não está suspenso.
    """
    from processo_seletivo.seguranca.models import SuspensaoNaUnidade

    return membros.annotate(
        acesso_suspenso=Exists(
            get_user_model().objects.filter(username=OuterRef("identity_subject"), is_active=False)
        )
        | Exists(
            SuspensaoNaUnidade.objects.filter(
                pessoa__username=OuterRef("identity_subject"),
                escopo=OuterRef("processo__institution_scope"),
                reversao__isnull=True,
            )
        )
    )


def presidencias():
    """As presidências pelo vínculo, cada uma com `acesso_suspenso`, para quem precisa dizer por
    que ninguém conduz."""
    return com_o_acesso(MembroComissao.objects.filter(ativo=True, funcao=Funcao.PRESIDENTE))


def quem_conduz():
    """As presidências que podem praticar a condução: o dono único da pergunta (227, FR-12900).

    **Não é `tem_presidente`**, que é a composição da comissão e lê só o vínculo (FR-12901): com a
    única presidência suspensa, o Gestor responde pela condução e continua podendo alocar.
    """
    return presidencias().filter(acesso_suspenso=False)


def presidentes_ativos(processo, *, exceto=None):
    consulta = MembroComissao.objects.filter(
        processo=processo, ativo=True, funcao=Funcao.PRESIDENTE
    )
    return consulta.exclude(pk=exceto.pk) if exceto is not None else consulta


def tem_presidente(processo, *, exceto=None):
    return presidentes_ativos(processo, exceto=exceto).exists()


def tem_alocacao_ativa(processo, *, exceto=None):
    """Se a comissão distribuiu trabalho. É o que torna a presidência exigível (FR-030)."""
    from processo_seletivo.comissoes.models import AlocacaoEtapa

    consulta = AlocacaoEtapa.objects.filter(membro__processo=processo, ativo=True)
    if exceto is not None:
        consulta = consulta.exclude(membro=exceto)
    return consulta.exists()
