"""As mensagens que o GPS enviou a uma pessoa, das duas fontes, num formato só (236, FR-13825).

A fila dos avisos guarda tudo e para sempre; as outras, o registro da `235`, com prazo. Quem atende
não precisa saber de qual das duas veio.

**"Aceita pelo servidor", e nunca "entregue"** (`UX-172` da 066). A exceção é o código de acesso: se
ele foi digitado, a mensagem foi recebida, e é a única prova disso que o GPS tem.
"""

from dataclasses import dataclass

from django.conf import settings
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.avisos.application.selectors import tentativas_de
from processo_seletivo.avisos.domain import estado as do_aviso
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.avisos.domain.detalhe import explicar, recusou_o_destinatario
from processo_seletivo.avisos.models import DestinatarioDoAviso, TentativaDeEnvio
from processo_seletivo.identidade.models import DesafioDeAcesso

BOM, RUIM, DUVIDA, NEUTRO = "bom", "ruim", "duvida", "neutro"
TETO = 60
#: O que o servidor respondeu, para quem precisa decidir por isso e não pela frase.
SAIU, RECUSADA, ADIADA = "saiu", "recusada", "adiada"
NAO_SAIU, INCERTA = "nao_saiu", "incerta"

_RESULTADO = {
    dos_avisos.ACEITA: ("Aceita pelo servidor de correio", BOM),
    dos_avisos.FALHA_DEFINITIVA: ("Recusada pelo servidor de correio", RUIM),
    dos_avisos.FALHA_TEMPORARIA: ("Não saiu", RUIM),
    dos_avisos.INDETERMINADA: ("Não se sabe se saiu", DUVIDA),
}
_ESTADO = {
    dos_avisos.ESTADO_ACEITA: _RESULTADO[dos_avisos.ACEITA],
    dos_avisos.ESTADO_FALHA_DEFINITIVA: _RESULTADO[dos_avisos.FALHA_DEFINITIVA],
    dos_avisos.ESTADO_FALHA_TEMPORARIA: ("Não saiu; o GPS vai tentar de novo", DUVIDA),
    dos_avisos.ESTADO_INDETERMINADA: _RESULTADO[dos_avisos.INDETERMINADA],
    dos_avisos.PENDENTE: ("Na fila, ainda não enviada", NEUTRO),
    dos_avisos.EM_ENVIO: ("Sendo enviada", NEUTRO),
    dos_avisos.EXPIRADA_SEM_ENVIO: ("Não saiu no prazo de envio", RUIM),
    dos_avisos.SEM_ENDERECO: ("Não havia endereço", RUIM),
    dos_avisos.INTERROMPIDO_ANTES_DO_ENVIO: ("Interrompida antes de sair", NEUTRO),
    dos_avisos.NAO_ELEGIVEL: ("Não se aplicava a esta pessoa", NEUTRO),
}


@dataclass(frozen=True)
class Mensagem:
    quando: object
    nome: str
    resultado: str
    tom: str
    endereco: str
    tentativas: int = 1
    ultima_em: object = None
    motivo: str = ""
    identificador: str = ""
    inscricao_id: object = None
    edital: str = ""
    desfecho: str = ""


def _desfecho(envio):
    if envio.resultado == dos_avisos.ACEITA:
        return SAIU
    if envio.resultado == dos_avisos.INDETERMINADA:
        return INCERTA
    if not recusou_o_destinatario(envio.detalhe_tecnico):
        return NAO_SAIU
    # A resposta foi sobre o endereço. A temporária é o caso da caixa cheia: não é defeito do nosso
    # envio, e também não prova que o endereço não existe.
    return RECUSADA if envio.resultado == dos_avisos.FALHA_DEFINITIVA else ADIADA


def da_pessoa(conta, enderecos, inscricoes):
    """As mais recentes primeiro. `inscricoes` são só as da unidade de quem atende (EC-1)."""
    editais = {i.pk: f"{i.edital.number}/{i.edital.year}" for i in inscricoes}
    juntas = _fora_da_fila(conta, enderecos, editais) + _da_fila(editais)
    return sorted(juntas, key=lambda item: item.quando, reverse=True)[:TETO]


def confirmacao_em_duvida(inscricao):
    """A última confirmação desta inscrição caiu no meio: pode ter saído ou não."""
    ultimo = (
        EnvioDeMensagem.objects.filter(tipo=nomes.CONFIRMACAO_DA_INSCRICAO, inscricao=inscricao.pk)
        .order_by("-iniciado_em")
        .first()
    )
    return ultimo is not None and ultimo.resultado == dos_avisos.INDETERMINADA


def do_endereco(endereco):
    return _montar(EnvioDeMensagem.objects.filter(endereco=endereco, pessoa=""), {})


def codigo_de_outra_unidade(inscricoes):
    """O código de cancelar ou de renunciar numa inscrição que não é desta unidade (EC-1)."""
    return Exists(
        DesafioDeAcesso.objects.filter(pk=OuterRef("pedido_id"), alvo_id__isnull=False).exclude(
            alvo_id__in=inscricoes
        )
    )


def _fora_da_fila(conta, enderecos, editais):
    da_conta = Q(pessoa=conta.subject) | Q(pessoa="", endereco__in=enderecos)
    # A mensagem de inscrição noutra unidade existe, e não se mostra nem se menciona.
    return _montar(
        EnvioDeMensagem.objects.filter(da_conta)
        .filter(Q(inscricao__isnull=True) | Q(inscricao__in=list(editais)))
        .exclude(codigo_de_outra_unidade(list(editais))),
        editais,
    )


def _montar(consulta, editais):
    envios = list(consulta.order_by("-iniciado_em")[:TETO])
    usados = dict(
        DesafioDeAcesso.objects.filter(
            pk__in=[e.pedido_id for e in envios if e.pedido_id], consumido_em__isnull=False
        ).values_list("pk", "consumido_em")
    )
    mensagens = []
    for envio in envios:
        resultado, tom = _RESULTADO[envio.resultado]
        if usado := usados.get(envio.pedido_id):
            resultado = (
                f"Código usado às {timezone.localtime(usado):%Hh%M}: a mensagem foi recebida"
            )
            tom = BOM
        mensagens.append(
            Mensagem(
                quando=envio.iniciado_em,
                nome=nomes.MENSAGENS.get(envio.tipo, envio.tipo),
                resultado=resultado,
                tom=tom,
                endereco=envio.endereco,
                ultima_em=envio.iniciado_em,
                motivo=explicar(envio.detalhe_tecnico),
                identificador=envio.identificador,
                inscricao_id=envio.inscricao_id,
                edital=editais.get(envio.inscricao_id, ""),
                desfecho=_desfecho(envio),
            )
        )
    return mensagens


def _da_fila(editais):
    from processo_seletivo.avisos.application.selectors import _tem_interrupcao

    agora = timezone.now()
    mensagens = []
    for destinatario in (
        DestinatarioDoAviso.objects.filter(inscricao__in=list(editais))
        .select_related("aviso", "aviso__interrupcao")
        .prefetch_related(
            Prefetch(
                "tentativas",
                queryset=TentativaDeEnvio.objects.select_related("resultado").order_by("numero"),
            )
        )
        .order_by("-aviso__solicitado_em")[:TETO]
    ):
        tentativas = tentativas_de(destinatario)
        estado = do_aviso.estado_do_destinatario(
            elegibilidade=destinatario.elegibilidade,
            endereco=destinatario.endereco,
            tentativas=tentativas,
            interrompido=_tem_interrupcao(destinatario.aviso),
            solicitado_em=destinatario.aviso.solicitado_em,
            agora=agora,
            max_tentativas=settings.AVISOS_MAX_TENTATIVAS,
            janela_horas=settings.AVISOS_JANELA_DE_DESPACHO_HORAS,
        )
        resultado, tom = _ESTADO[estado]
        ultima = list(destinatario.tentativas.all())[-1] if tentativas else None
        registro = getattr(ultima, "resultado", None)
        if (
            estado == dos_avisos.ESTADO_FALHA_DEFINITIVA
            and registro is not None
            and registro.resultado != dos_avisos.FALHA_DEFINITIVA
        ):
            # A fila desistiu depois das tentativas; o servidor não chegou a recusar.
            resultado = "Não saiu, e o GPS parou de tentar"
        origem = dos_avisos.ORIGEM_POR_EXTENSO.get(destinatario.aviso.origem, "")
        mensagens.append(
            Mensagem(
                quando=destinatario.aviso.solicitado_em,
                nome=f"Aviso: {origem}" if origem else "Aviso",
                resultado=resultado,
                tom=tom,
                endereco=destinatario.para_onde_foi,
                tentativas=len(tentativas),
                ultima_em=ultima.iniciada_em if ultima else None,
                motivo=explicar(registro.detalhe_tecnico) if registro else "",
                identificador=registro.identificador_da_mensagem if registro else "",
                inscricao_id=destinatario.inscricao_id,
                edital=editais.get(destinatario.inscricao_id, ""),
            )
        )
    return mensagens


__all__ = ["Mensagem", "confirmacao_em_duvida", "da_pessoa", "do_endereco"]
