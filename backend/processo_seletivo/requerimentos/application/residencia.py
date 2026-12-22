"""O que a pessoa já disse sobre onde mora, em qualquer inscrição ou requerimento dela (205, D-003).

**A pergunta tem dois lugares e uma resposta.** O município é pedido na inscrição ou no endereço do
Requerimento de Matrícula, conforme o Edital, e a pessoa atravessa os dois — no mesmo certame e
entre anos. Quem já respondeu num deles encontra a resposta no outro, para conferir (FR-10921,
FR-10922). Vence a declaração **mais recente**: a inscrição vale pelo envio, ou pela abertura quando
ainda é rascunho; o requerimento, pelo envio.

**Ponto de partida, e nunca verdade imposta.** Quem chama é a criação do rascunho — da inscrição e
do requerimento —, e nenhuma das duas reescreve o que já existe.

A lista de imports é curta de propósito, como a de `exigencia`: `inscricoes` chama este módulo, e
alcançar `preencher` daqui fecharia o ciclo que aquele módulo descreve.
"""

from django.db.models.functions import Coalesce

from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from processo_seletivo.shared import municipios


def _ultima_resposta_em_inscricao(identity_subject):
    """A inscrição em que a pessoa respondeu por último — a cancelada também, que ela respondeu."""
    return (
        Inscricao.objects.filter(identity_subject=identity_subject)
        .exclude(residencia_especie=residencia.SEM_RESPOSTA)
        .annotate(dita_em=Coalesce("submitted_at", "created_at"))
        .order_by("-dita_em", "-id")
        .first()
    )


def ultimo_requerimento_enviado(identity_subject, *, exceto_da_inscricao=None):
    """O último requerimento **enviado** desta pessoa, em qualquer certame (`FR-377` da 029)."""
    enviados = RequerimentoDeMatricula.objects.filter(
        inscricao__identity_subject=identity_subject, status=nomes.ENVIADO
    )
    if exceto_da_inscricao is not None:
        enviados = enviados.exclude(inscricao=exceto_da_inscricao)
    return enviados.order_by("-enviado_em").first()


def declaracao_mais_recente(identity_subject) -> residencia.Resposta:
    """A resposta com que uma inscrição nova nasce — vazia, se a pessoa nunca disse onde mora.

    O município do requerimento pode ter sido escrito à mão, e a inscrição só guarda município da
    lista: o que não casa conta como não dito, e vale o que ela respondeu antes em outra inscrição.
    """
    inscricao = _ultima_resposta_em_inscricao(identity_subject)
    requerimento = ultimo_requerimento_enviado(identity_subject)
    if requerimento is not None and (
        inscricao is None or requerimento.enviado_em > inscricao.dita_em
    ):
        lugar = municipios.encontrar(requerimento.uf, requerimento.municipio)
        if lugar is not None:
            return residencia.Resposta(residencia.MUNICIPIO, lugar)
    return residencia.da_inscricao(inscricao) if inscricao else residencia.Resposta()


def municipio_dito_na_inscricao(identity_subject, *, depois_de=None):
    """O município da última resposta em inscrição, se for mais novo que `depois_de` — ou `None`.

    É a leitura do requerimento novo, que compara com o anterior **como ele foi escrito**, na lista
    ou fora dela. "Moro fora do Brasil" e "Prefiro não informar" devolvem `None`: a pessoa não disse
    um município, e o preenchimento segue como antes (FR-10924).
    """
    inscricao = _ultima_resposta_em_inscricao(identity_subject)
    if inscricao is None or (depois_de is not None and inscricao.dita_em <= depois_de):
        return None
    return residencia.da_inscricao(inscricao).municipio


def mesmo_lugar(municipio, *, uf, nome) -> bool:
    return (municipio.uf, municipios.normalizado(municipio.nome)) == (
        uf,
        municipios.normalizado(nome),
    )
