"""O que o candidato lerá, nas duas camadas em que o portal o mostra (156, FR-6404).

O portal deixou de mostrar o fundamento sozinho: primeiro vem uma frase simples, derivada do ato, e
o fundamento fica recolhido sob ela. A conferência que mostrasse só o fundamento esconderia de quem
registra a frase que a pessoa de fato lê primeiro.

**Com as funções do portal, e não com uma segunda redação** (FR-3993 da `125`, revista): o ato que
ainda não existe é composto sem gravar, e a frase é a que o portal derivará dele.

Cada função devolve pares `(rótulo, texto)`, na ordem do portal.
"""

from django.utils import timezone

from processo_seletivo.convocacao.application.mensagens_da_renuncia import curso_da
from processo_seletivo.convocacao.application.revisao import o_que_volta
from processo_seletivo.convocacao.domain.forma_de_atender import do_perfil
from processo_seletivo.convocacao.domain.nomes import ACEITE, NAO_ATENDIMENTO
from processo_seletivo.convocacao.models import (
    AtestadoDeFatoExterno,
    Convocacao,
    DesfechoDaConvocacao,
)
from processo_seletivo.portal import desfecho as frases
from processo_seletivo.portal.situacao import DESFECHOS, nome_da_lista_da_convocacao

LE_PRIMEIRO = "O que a pessoa lê primeiro"


def _recolhido(rotulo):
    return f"Recolhido em “{rotulo}”"


def _do_registro(desfecho):
    return _recolhido(frases.FUNDAMENTO_DO_REGISTRO), frases.fundamento_do_registro(desfecho)


def do_desfecho(edital, convocacao_id, especie, fundamento, atestado_id=None):
    """As do desfecho, ou `None` sem convocação ou espécie: a recusa é a do comando."""
    convocacao = Convocacao.objects.filter(id=convocacao_id, edital=edital).first()
    if convocacao is None or especie not in DESFECHOS:
        return None
    composto = DesfechoDaConvocacao(
        especie=especie,
        fundamento=fundamento,
        registrado_em=timezone.now(),
        atestado=AtestadoDeFatoExterno.objects.filter(id=atestado_id).first()
        if atestado_id
        else None,
    )
    frase = f"{DESFECHOS[especie]}. {frases.do_desfecho(composto, convocacao)}"
    return [(LE_PRIMEIRO, frase), _do_registro(composto)]


def do_nao_atendimento_em_lote(vencimento, fundamento):
    """As de cada pessoa do lote. `vencimento` é o de todas, ou `None` quando eles diferem."""
    composto = DesfechoDaConvocacao(
        especie=NAO_ATENDIMENTO, fundamento=fundamento, registrado_em=timezone.now()
    )
    frase = frases.frase_do_desfecho(
        NAO_ATENDIMENTO, registrado_em=composto.registrado_em, fim_do_prazo=vencimento
    )
    return [(LE_PRIMEIRO, f"{DESFECHOS[NAO_ATENDIMENTO]}. {frase}"), _do_registro(composto)]


def do_aceite_em_lote(fundamento):
    """As de quem tem a vaga confirmada pelo registro em lote (251)."""
    composto = DesfechoDaConvocacao(
        especie=ACEITE, fundamento=fundamento, registrado_em=timezone.now()
    )
    frase = frases.frase_do_desfecho(ACEITE, registrado_em=composto.registrado_em)
    return [(LE_PRIMEIRO, f"{DESFECHOS[ACEITE]}. {frase}"), _do_registro(composto)]


def da_renuncia(renuncia, fundamento):
    """As da renúncia registrada, com a palavra do portal: "renúncia", e não "desistência" (208)."""
    frase = (
        "Renúncia registrada. A comissão registrou a sua renúncia. Você não ocupa mais vaga em "
        f"{curso_da(renuncia)} neste Edital."
    )
    composto = DesfechoDaConvocacao(fundamento=fundamento, registrado_em=timezone.now())
    return [(LE_PRIMEIRO, frase), _do_registro(composto)]


def da_revisao(desfecho, motivo):
    """As da revisão do não atendimento, como a página da convocação as mostra (212, FR-11622)."""
    frase = frases.frase_da_revisao(
        registrado_em=desfecho.registrado_em,
        revisto_em=timezone.now(),
        reabriu=o_que_volta(desfecho) is None,
    )
    return [(LE_PRIMEIRO, frase), (_recolhido(frases.MOTIVO_DA_REVISAO), motivo)]


def da_convocacao(convocacao_id, conteudo, fundamento):
    """As da convocação corrigida: por que a pessoa foi chamada, e o fundamento (FR-6442)."""
    convocacao = Convocacao.objects.get(id=convocacao_id)
    lista = nome_da_lista_da_convocacao(convocacao, do_perfil(conteudo, convocacao.perfil_id), [])
    return [
        (LE_PRIMEIRO, frases.frase_da_convocacao(convocacao.especie, lista=lista)),
        (_recolhido(frases.FUNDAMENTO_DA_CONVOCACAO), fundamento),
    ]
