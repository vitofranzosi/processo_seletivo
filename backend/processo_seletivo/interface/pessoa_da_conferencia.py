"""De quem é o ato individual que se confere, e o que ele muda (125, FR-3994).

**Por que existe.** Até 23/12/2026 a conferência do desfecho dizia o texto e "será mostrado a 1
pessoa", sem dizer qual, no alto de uma tela com todas as convocações do recorte. O ato não se
desfaz, e a conferência não deixava ver o erro mais simples: estar registrando sobre outra pessoa.

**Só texto**, porque a sessão é o portador da conferência. O efeito é o da `EFEITO_POR_DESFECHO`, a
mesma tabela do comando: uma lista própria aqui poderia dizer que a vaga se abre num desfecho que a
mantém.
"""

from django.utils import timezone

from processo_seletivo.convocacao.application.desfechar import prazo_em_curso
from processo_seletivo.convocacao.application.selectors import estado_de, identidades_de
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.ocupacao.domain.nomes import EFEITO_EXCLUSAO, EFEITO_INCLUSAO

#: Sem "continua" nem "sai de quem ocupa": o titular já contava como ocupante antes de responder, e
#: quem foi chamado para a vaga que vagou, não. As frases valem para os dois.
_INCLUI = "Fica apta para formalização e ocupa uma vaga nesta lista."
_EXCLUI = "Esta chamada se encerra, e a vaga volta à fila."
_RECLASSIFICA = (
    "Esta chamada se encerra, e a vaga volta à fila. A pessoa continua habilitada e passa a ser a "
    "última a chamar."
)


def do_desfecho(edital, convocacao_id, especie, *, depois_do_aceite=False, com_alcance=False):
    """A pessoa, o prazo e o efeito do desfecho, ou `None` sem convocação — a recusa é do comando.

    `com_alcance` é a desistência expressa (208): o quadro dela já diz o que se encerra, lista a
    lista, e repetir aqui o efeito de uma lista só o diria pela metade.
    """
    convocacao = _convocacao(edital, convocacao_id)
    if convocacao is None or especie not in nomes.EFEITO_POR_DESFECHO:
        return None
    return {
        **_pessoa(convocacao, "Conferir a desistência" if depois_do_aceite else _TITULO[especie]),
        # Quem já aceitou respondeu no prazo: dizer que ele corre ou venceu não informa nada.
        "prazo": "" if depois_do_aceite else _prazo(convocacao),
        "efeito": "" if com_alcance else _efeito(especie),
    }


def aviso_do_resultado(inscricoes):
    """A oferta do e-mail do resultado, ou `None` com a chave desligada (156, FR-6430, FR-6438)."""
    from processo_seletivo.avisos.application.comando import envio_do_desfecho_habilitado
    from processo_seletivo.convocacao.application.avisar import previsao

    return previsao(inscricoes) if envio_do_desfecho_habilitado() else None


def da_renuncia(renuncia, titulo):
    """A pessoa da renúncia. O que ela encerra é dito pelo quadro do alcance (208, FR-11251)."""
    if renuncia is None:
        return None
    return {**_pessoa(renuncia, titulo), "prazo": "", "efeito": ""}


def da_correcao(edital, convocacao_id):
    """A pessoa da convocação que se corrige, com o prazo que ela tem hoje."""
    convocacao = _convocacao(edital, convocacao_id)
    if convocacao is None:
        return None
    return {
        **_pessoa(convocacao, "Conferir a correção da convocação"),
        "prazo": _prazo(convocacao),
        "efeito": "",
    }


def ciencia_do_prazo(convocacao, resposta):
    """O quadro e a marca do indeferimento com o prazo em curso, ou `None` (152, FR-5803, FR-5804).

    Aqui, e não no formulário, desde a implementação de 26/12/2026: todo desfecho passa por esta
    conferência, e a marca no formulário seria lida antes de o ato estar à vista.
    """
    em_curso = prazo_em_curso(
        convocacao, especie=nomes.INDEFERIMENTO, resposta=resposta, agora=timezone.now()
    )
    if em_curso is None:
        return None
    fazer = "enviar ou corrigir" if resposta.documentos.recebe_arquivo else "entregar ou corrigir"
    faltam = f"Falta: {', '.join(em_curso['pendentes'])}."
    if em_curso["enviado_em"] is None:
        quadro = "A pessoa ainda não foi comunicada desta convocação, e o prazo não começou."
        sei = "a pessoa ainda não foi comunicada desta convocação"
    elif em_curso["vencimento"] is None:
        quadro = (
            "Esta convocação não tem vencimento: a pessoa ainda pode "
            f"{fazer} enquanto não houver desfecho."
        )
        sei = f"a convocação não tem vencimento e que a pessoa ainda pode {fazer}"
    else:
        quando = f"{timezone.localtime(em_curso['vencimento']):%d/%m/%Y às %H:%M}"
        quadro = f"O prazo vence em {quando}, e até lá a pessoa ainda pode {fazer}."
        sei = f"o prazo vence em {quando} e que a pessoa ainda pode {fazer}"
    return {
        "campo": "ciencia_do_prazo",
        "quadro": f"{quadro} {faltam}",
        "frase": f"Sei que {sei}, e indefiro agora.",
        "falta": "Nada foi gravado. Confirme que sabe que a pessoa ainda pode atender.",
    }


_TITULO = {
    nomes.ACEITE: "Conferir o aceite",
    nomes.REGULARIZACAO: "Conferir a regularização",
    nomes.INDEFERIMENTO: "Conferir o indeferimento",
    nomes.DESISTENCIA_EXPRESSA: "Conferir a desistência",
    nomes.NAO_ATENDIMENTO: "Conferir o não atendimento",
    nomes.INERCIA: "Conferir o cancelamento por inércia",
    nomes.RECLASSIFICACAO: "Conferir a reclassificação",
}


def _convocacao(edital, convocacao_id):
    return (
        Convocacao.objects.filter(id=convocacao_id, edital=edital)
        .prefetch_related("comunicacoes", "desfechos")
        .first()
    )


def _pessoa(ato, titulo):
    [pessoa] = identidades_de([ato.inscricao_id]).values()
    return {
        "titulo": f"{titulo} de {pessoa['nome']}",
        "nome": pessoa["nome"],
        "protocolo": pessoa["protocolo"],
    }


def retira_a_vaga(especie):
    """O desfecho que exclui da ocupação, pela tabela do comando (225, FR-12766)."""
    return nomes.EFEITO_POR_DESFECHO.get(especie) == EFEITO_EXCLUSAO


def _efeito(especie):
    if especie == nomes.RECLASSIFICACAO:
        return _RECLASSIFICA
    return _INCLUI if nomes.EFEITO_POR_DESFECHO[especie] == EFEITO_INCLUSAO else _EXCLUI


def _prazo(convocacao):
    estado = estado_de(convocacao, agora=timezone.now())
    if estado == nomes.CONVOCADO_PRAZO_NAO_INICIADO:
        return "Ainda não começou: a convocação não chegou a ser enviada nem publicada."
    if convocacao.vencimento is None:
        return "Sem vencimento informado."
    quando = timezone.localtime(convocacao.vencimento).strftime("%d/%m/%Y às %H:%M")
    if estado == nomes.CONVOCADO_VENCIMENTO_DECORRIDO:
        return f"Venceu em {quando}."
    if estado == nomes.CONVOCADO_PRAZO_EM_CURSO:
        return f"Corre até {quando}: ela ainda está no prazo."
    return ""
