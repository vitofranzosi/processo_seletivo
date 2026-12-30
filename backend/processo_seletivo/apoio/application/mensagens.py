"""As mensagens que o GPS enviou a uma pessoa, das duas fontes, num formato só (236, FR-13825).

A fila dos avisos guarda tudo e para sempre; as outras, o registro da `235`, com prazo. Quem atende
não precisa saber de qual das duas veio.

**"Saiu do GPS", e nunca "entregue"** (`UX-172` da 066; UX-4300). A exceção é o código de acesso: se
ele foi digitado, a mensagem foi recebida, e é a única prova disso que o GPS tem.
"""

import re
from dataclasses import dataclass, replace

from django.conf import settings
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.utils import timezone

from processo_seletivo.apoio.domain import exposicao, nomes
from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.avisos.application.selectors import quedas_dos_avisos, tentativas_de
from processo_seletivo.avisos.domain import estado as do_aviso
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.avisos.domain.detalhe import explicar, recusou_o_destinatario
from processo_seletivo.avisos.domain.mensagem import para_a_pessoa
from processo_seletivo.avisos.models import DestinatarioDoAviso, TentativaDeEnvio
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.models import Inscricao

BOM, RUIM, DUVIDA, NEUTRO = "bom", "ruim", "duvida", "neutro"
TETO = 60
#: O que o servidor respondeu, para quem precisa decidir por isso e não pela frase.
SAIU, RECUSADA, ADIADA = "saiu", "recusada", "adiada"
NAO_SAIU, INCERTA = "nao_saiu", "incerta"

_RESULTADO = {
    dos_avisos.ACEITA: ("Saiu do GPS", BOM),
    dos_avisos.FALHA_DEFINITIVA: ("Recusada pelo e-mail da pessoa", RUIM),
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
    dos_avisos.INTERROMPIDO_ANTES_DO_ENVIO: ("Não foi enviada", NEUTRO),
    dos_avisos.NAO_ELEGIVEL: ("Não se aplicava a esta pessoa", NEUTRO),
}
_SEM_SAIR = (dos_avisos.PENDENTE, dos_avisos.EXPIRADA_SEM_ENVIO)
_NUNCA_IRIA = (dos_avisos.NAO_ELEGIVEL, dos_avisos.SEM_ENDERECO)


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
    #: O texto que saiu, só dos avisos: das outras se diz o que levam (239, FR-14120, FR-14121).
    assunto: str = ""
    texto: str = ""
    o_que_leva: str = ""
    #: O código para entrar: são muitos, e ficam recolhidos (247).
    de_acesso: bool = False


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
    fila = DestinatarioDoAviso.objects.filter(inscricao__in=list(editais))
    juntas = _fora_da_fila(conta, enderecos, editais) + _da_fila(fila)
    recentes = sorted(juntas, key=lambda item: item.quando, reverse=True)[:TETO]
    return _sem_a_lista(recentes, inscricoes)


def _sem_a_lista(mensagens, inscricoes):
    """O assunto e o texto do aviso nomeiam a etapa da lista reservada (247, FR-14923)."""
    from processo_seletivo.publicacoes.application.selectors import aquecer_a_versao_vigente

    vigentes = aquecer_a_versao_vigente({i.edital_id for i in inscricoes})
    trocas = {
        i.pk: exposicao.nomes_reservados(vigentes[i.edital_id].content)
        for i in inscricoes
        if i.edital_id in vigentes
    }
    return [
        replace(
            mensagem,
            assunto=exposicao.sem_os_nomes(mensagem.assunto, trocas[mensagem.inscricao_id]),
            texto=exposicao.sem_os_nomes(mensagem.texto, trocas[mensagem.inscricao_id]),
        )
        if trocas.get(mensagem.inscricao_id)
        else mensagem
        for mensagem in mensagens
    ]


def da_equipe(ator, subject):
    """As que o GPS enviou a alguém da equipe, só de Edital desta unidade (239, FR-14124)."""
    escopo = ator.institution_scope
    diretas = EnvioDeMensagem.objects.filter(
        tipo=nomes.CPF_COINCIDENTE_A_EQUIPE,
        pessoa=subject,
        inscricao__in=Inscricao.objects.filter(edital__institution_scope=escopo),
    )
    editais = {
        i.pk: f"{i.edital.number}/{i.edital.year}"
        for i in Inscricao.objects.filter(
            pk__in=diretas.values_list("inscricao", flat=True)
        ).select_related("edital")
    }
    fila = DestinatarioDoAviso.objects.filter(
        membro__identity_subject=subject, aviso__institution_scope=escopo
    )
    juntas = _montar(diretas, editais) + _da_fila(fila)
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
    return _montar(
        EnvioDeMensagem.objects.filter(endereco=endereco, pessoa="").exclude(
            tipo__in=nomes.FORA_DO_CANDIDATO
        ),
        {},
    )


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
        .exclude(tipo__in=nomes.FORA_DO_CANDIDATO)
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
                o_que_leva=nomes.O_QUE_LEVA.get(envio.tipo, ""),
                de_acesso=envio.tipo == nomes.CODIGO_DE_ACESSO,
            )
        )
    return mensagens


def _sem_a_sala(corpo):
    """O aviso do horário sem o endereço da sala: quem atende não entra na entrevista (D-004)."""
    corpo = re.sub(r"(?m)^Sala virtual: .*$", "Sala virtual: só a pessoa vê o endereço.", corpo)
    portal = settings.ENDERECO_DO_PORTAL
    return re.sub(
        r"https?://\S+",
        # Sem endereço de portal configurado, nenhum se reconhece, e todos saem.
        lambda achado: achado[0]
        if portal and achado[0].startswith(portal)
        else "[endereço omitido]",
        corpo,
    )


def _o_texto(destinatario):
    """`(assunto, texto)` como a pessoa recebeu, pela função que o despacho usa."""
    aviso = destinatario.aviso
    assunto, corpo = para_a_pessoa(
        assunto=aviso.assunto,
        corpo=aviso.corpo,
        nome_do_candidato=destinatario.inscricao.nome if destinatario.inscricao_id else "",
    )
    return assunto, _sem_a_sala(corpo) if aviso.origem == dos_avisos.AGENDA else corpo


def _porque_parou(interrupcao):
    """O motivo de quem parou o aviso; do despacho, só a causa, sem o nome da rotina."""
    motivo = interrupcao.motivo.removeprefix("Interrompido pelo despacho antes do envio: ")
    return f"{motivo[:1].upper()}{motivo[1:]}"


def _faltou_conexao(estado, queda):
    if queda is None or estado not in _SEM_SAIR:
        return ""
    return f"O servidor de correio não respondeu em {timezone.localtime(queda):%d/%m/%Y às %Hh%M}."


def _da_fila(consulta):
    from processo_seletivo.avisos.application.selectors import _tem_interrupcao

    agora = timezone.now()
    mensagens = []
    destinatarios = list(
        consulta.select_related("aviso__edital", "aviso__interrupcao", "inscricao")
        .prefetch_related(
            Prefetch(
                "tentativas",
                queryset=TentativaDeEnvio.objects.select_related("resultado").order_by("numero"),
            )
        )
        .order_by("-aviso__solicitado_em")[:TETO]
    )
    sem_tentativa = [d.aviso_id for d in destinatarios if not d.tentativas.all()]
    quedas = quedas_dos_avisos(sem_tentativa) if sem_tentativa else {}
    for destinatario in destinatarios:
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
        parado = getattr(destinatario.aviso, "interrupcao", None)
        if estado == dos_avisos.INTERROMPIDO_ANTES_DO_ENVIO and parado is not None:
            # O despacho para o aviso que chegaria tarde; quando foi alguém, vale o motivo que deu.
            pelo_gps = parado.interrompido_por == dos_avisos.SUJEITO_DO_DESPACHO
            resultado += ": deixou de ser necessária" if pelo_gps else ""
        origem = dos_avisos.ORIGEM_POR_EXTENSO.get(destinatario.aviso.origem, "")
        edital = destinatario.aviso.edital
        # A quem não se aplicava ou não tinha endereço, nada foi nem iria.
        assunto, texto = ("", "") if estado in _NUNCA_IRIA else _o_texto(destinatario)
        mensagens.append(
            Mensagem(
                quando=destinatario.aviso.solicitado_em,
                nome=f"Aviso: {origem}" if origem else "Aviso",
                resultado=resultado,
                tom=tom,
                endereco=destinatario.para_onde_foi,
                tentativas=len(tentativas),
                ultima_em=ultima.iniciada_em if ultima else None,
                motivo=explicar(registro.detalhe_tecnico)
                if registro
                else _porque_parou(parado)
                if estado == dos_avisos.INTERROMPIDO_ANTES_DO_ENVIO and parado is not None
                else _faltou_conexao(estado, quedas.get(destinatario.aviso_id)),
                identificador=registro.identificador_da_mensagem if registro else "",
                inscricao_id=destinatario.inscricao_id,
                edital=f"{edital.number}/{edital.year}",
                assunto=assunto,
                texto=texto,
            )
        )
    return mensagens


__all__ = ["Mensagem", "confirmacao_em_duvida", "da_equipe", "da_pessoa", "do_endereco"]
