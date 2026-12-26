"""O estado de partida dos testes da página do diagnóstico (224).

**As execuções são gravadas, e não executadas.** A página lê o que a `222` gravou, e o que se quer
provar nela é como cada estado é dito — "comprometido" com uma crítica em falha, "pronto com
ressalvas", o resultado vencido. Montar cada estado rodando as sondas pediria um servidor de
correio, um diretório e um disco em cada situação; aqui o registro nasce pronto, **consolidado pela
função da `222`**, de modo que o veredito e as capacidades gravados são os que ela daria.

**A pessoa é a da entrada institucional**, criada pelo provedor simulado da `106`, com o papel
Administrador institucional — o único que alcança a página.
"""

from datetime import timedelta

from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import acesso, executar
from processo_seletivo.diagnostico.domain import degraus, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico, MensagemDeTeste
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_INSTITUCIONAL, ESCOPO_INSTITUCIONAL
from processo_seletivo.seguranca.domain import Actor
from tests.seguranca.apoio import pessoa, vincular

EVIDENCIA = "Conferido pelo teste."


def administradora(identificador="ines", *, nome="Inês Institucional", email="ines@exemplo.test"):
    """A pessoa com o papel Administrador institucional, sem sessão: só o registro e o vínculo."""
    alguem = pessoa(identificador, nome=nome, email=email)
    vincular(alguem, ESCOPO_INSTITUCIONAL, ADMINISTRADOR_INSTITUCIONAL)
    return alguem


def ator_de(alguem, *permissoes):
    """O ator que a gestão resolveria para esta pessoa, no escopo institucional."""
    return Actor(alguem.username, ESCOPO_INSTITUCIONAL, frozenset(permissoes or {acesso.PERMISSAO}))


def resultados(situacoes=None, *, conjunto=nomes.COMPLETA, quando=None, padrao=nomes.OPERACIONAL):
    """Um resultado por verificação do conjunto; `situacoes` troca a de cada código citado.

    O valor de `situacoes` é a situação, ou o par `(situação, evidência)`.
    """
    quando = quando or timezone.now()
    situacoes = situacoes or {}
    lista = []
    for verificacao in catalogo.do_conjunto(conjunto):
        valor = situacoes.get(verificacao.codigo, padrao)
        situacao, evidencia = valor if isinstance(valor, tuple) else (valor, EVIDENCIA)
        lista.append(
            executar._resultado(
                verificacao, situacao, evidencia, verificado_em=quando, duracao_ms=1
            )
        )
    return lista


def gravar_execucao(
    situacoes=None,
    *,
    conjunto=nomes.COMPLETA,
    origem=nomes.DO_COMANDO,
    autor=None,
    quando=None,
    padrao=nomes.OPERACIONAL,
    ambiente=nomes.PRODUCAO,
    versao="1a2b3c4d5e6f",
):
    """Uma `ExecucaoDoDiagnostico` como a `222` a gravaria, com o veredito dela."""
    quando = quando or timezone.now()
    lista = resultados(situacoes, conjunto=conjunto, quando=quando, padrao=padrao)
    conclusao, capacidades = executar.consolidar(lista)
    return ExecucaoDoDiagnostico.objects.create(
        conjunto=conjunto,
        origem=origem,
        autor=autor,
        iniciada_em=quando,
        duracao_ms=1200,
        ambiente=ambiente,
        versao=versao,
        veredito=conclusao.veredito,
        capacidades=capacidades,
        resultados=lista,
    )


def gravar_mensagem(
    autor,
    *,
    ha=timedelta(0),
    envio=degraus.ACEITA,
    recusa="",
    recebimento="",
    recebimento_ha=None,
):
    """Uma `MensagemDeTeste` já com o desfecho, pedida `ha` tempo atrás."""
    agora = timezone.now()
    if envio == degraus.NAO_ACEITA and not recusa:
        recusa = degraus.OUTRA
    return MensagemDeTeste.objects.create(
        autor=autor,
        pedida_em=agora - ha,
        envio=envio,
        recusa=recusa,
        recebimento=recebimento,
        recebimento_em=(
            agora - (recebimento_ha if recebimento_ha is not None else timedelta(0))
            if recebimento
            else None
        ),
    )
