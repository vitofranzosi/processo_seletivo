"""Conectar, usar, trocar a chave e mudar os limites (252, FR-15611 a FR-15621).

**Nada em uso muda antes de a novidade ser provada** (FR-15618). A chave nova é testada antes de ser
gravada; o modelo só passa a valer com a conferência aprovada; e a chave anterior só se apaga na
mesma transação em que a nova entra.

**Toda chamada ao serviço acontece fora da transação**, e o ato se confere de novo dentro dela, sob
a trava.
"""

import hashlib
from datetime import timedelta

from django.db import connection
from django.utils import timezone
from django.views.decorators.debug import sensitive_variables

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.ia.application import servico
from processo_seletivo.ia.application.acesso import exigir, motivo_de
from processo_seletivo.ia.domain import destino, falhas, nomes
from processo_seletivo.ia.domain.falhas import FalhaDoServico
from processo_seletivo.ia.domain.segredo import Segredo
from processo_seletivo.ia.infrastructure import cofre, litellm
from processo_seletivo.ia.models import (
    ChaveDoServico,
    ConferenciaDoServico,
    ConfiguracaoDoServico,
    EstadoDoServico,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context

#: Listar os modelos não usa a GPU: ou responde logo, ou não está lá.
ESPERA_DA_LISTA = 10
#: Uma conferência aprovada vale para usar no mesmo dia; depois, o serviço pode ter mudado.
VALIDADE_DA_CONFERENCIA = timedelta(hours=24)

# O que a pessoa lê quando o serviço recusa, com o que fazer (US1, cenário 2).
FRASES = {
    falhas.CHAVE_RECUSADA: (
        "O serviço recusou a chave. O endereço está certo e ele respondeu. Confira se a chave foi "
        "copiada inteira. Se foi, ela pode ter vencido: peça outra à equipe do serviço de IA."
    ),
    falhas.MODELO_NAO_LIBERADO: (
        "A chave foi aceita, mas não dá acesso ao que o GPS pediu. Peça à equipe do serviço de IA "
        "que libere o modelo para ela."
    ),
    falhas.TEMPO_ESGOTADO: (
        "O serviço não respondeu a tempo. Ele pode estar parado ou muito ocupado. Tente de novo em "
        "alguns minutos."
    ),
    falhas.INDISPONIVEL: (
        "O serviço não respondeu. Confira o endereço. Se estiver certo, o serviço pode estar "
        "parado, ou a rede não deixa este servidor chegar até ele."
    ),
    falhas.REDIRECIONAMENTO: (
        "O serviço mandou o pedido para outro endereço, e o GPS não o seguiu, para não entregar a "
        "chave. Peça à equipe do serviço de IA o endereço definitivo."
    ),
    falhas.RESPOSTA_MALFORMADA: (
        "Este endereço respondeu, mas não como o serviço de IA. Confira se é o endereço do "
        "serviço, e não o de uma página dele."
    ),
    falhas.LIMITE_DO_SERVICO: (
        "O serviço recusou por limite de uso da chave. Espere um minuto e tente de novo."
    ),
    falhas.ORCAMENTO_ESGOTADO: (
        "A chave chegou ao limite de gasto. Peça à equipe do serviço de IA que o renove."
    ),
    falhas.PEDIDO_NAO_ACEITO: "O serviço não aceitou o pedido do GPS.",
    falhas.CHAVE_ILEGIVEL: ("A chave gravada não se lê mais nesta instalação. Cadastre-a de novo."),
}


def recusa_do_servico(falha: FalhaDoServico) -> DomainError:
    return DomainError(
        nomes.SERVICO_RECUSOU,
        FRASES.get(falha.codigo, FRASES[falhas.INDISPONIVEL]),
        409,
        identidade=falha.codigo,
    )


def _travar():
    # Uma configuração de cada vez. Fora do PostgreSQL é no-op, como as outras travas do sistema.
    if connection.vendor != "postgresql":
        return
    chave = hashlib.blake2b(b"ia:configuracao", digest_size=8).digest()
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_xact_lock(%s)", [int.from_bytes(chave, "big", signed=True)]
        )


def _listar(endereco, valor):
    try:
        return litellm.listar(endereco, valor, tempo_limite=ESPERA_DA_LISTA)
    except FalhaDoServico as falha:
        raise recusa_do_servico(falha) from None


def _sem_chave_de_cifra():
    return DomainError(
        nomes.SEM_CHAVE_DE_CIFRA,
        "Esta instalação ainda não tem a chave de cifra, e o GPS não guarda a chave de "
        "acesso sem ela. Quem cuida do servidor a cria ao ativar a versão.",
        409,
    )


@sensitive_variables("valor")
def _validar(endereco, valor):
    """`(endereço normal, chave aparada)`, sem tocar a rede."""
    try:
        endereco = destino.normalizar(endereco)
    except destino.DestinoRecusado as recusa:
        raise DomainError(
            nomes.DESTINO_RECUSADO, f"{recusa} A chave não foi enviada.", 422, campo="endereco"
        ) from None
    valor = Segredo((valor or "").strip())
    # O cabeçalho HTTP não leva quebra de linha nem acento; e a mensagem não repete o que se
    # digitou.
    if not valor or not valor.isascii() or any(c.isspace() for c in valor) or len(valor) > 500:
        raise DomainError(
            nomes.CHAVE_OBRIGATORIA,
            "Informe a chave de acesso, sem espaços nem quebras de linha.",
            422,
            campo="chave",
        )
    if not cofre.disponivel():
        raise _sem_chave_de_cifra()
    return endereco, valor


def _gravar_chave(ator, endereco, valor, agora):
    try:
        cifrada = cofre.cifrar(valor, origem=destino.origem_de(endereco))
    except cofre.SemChaveDeCifra:
        # Estava lá na validação, e sumiu enquanto o serviço respondia.
        raise _sem_chave_de_cifra() from None
    return ChaveDoServico.objects.create(
        endereco=endereco,
        cifrada=cifrada,
        autor=ator.subject,
        criada_em=agora,
    )


def _apagar_as_outras(chave_que_fica, agora, *, tambem_a_nova=None):
    """Apaga toda chave que não é a que está em uso nem a que acabou de entrar (FR-15616)."""
    fica = [item.pk for item in (chave_que_fica, tambem_a_nova) if item is not None]
    ChaveDoServico.objects.filter(apagada_em__isnull=True).exclude(pk__in=fica).update(
        cifrada="", apagada_em=agora
    )


def _evento(ator, *, operacao, agregado, agora, correlation_id, motivo="", detalhe=None):
    record_event(
        actor=ator,
        permission=nomes.ADMINISTRAR,
        operation=operacao,
        aggregate=agregado,
        now=agora,
        correlation_id=correlation_id,
        reason=motivo,
        new_state="",
        new_revision=None,
        detalhe=detalhe,
    )


def conectar(ator, *, endereco, chave, correlation_id=""):
    """O primeiro passo: prova o endereço e a chave, e a guarda cifrada. O que está em uso fica."""
    exigir(ator)
    endereco, valor = _validar(endereco, chave)
    _listar(endereco, valor)
    with command_context() as agora:
        _travar()
        nova = _gravar_chave(ator, endereco, valor, agora)
        em_uso = servico.ultima()
        _apagar_as_outras(em_uso.chave if em_uso else None, agora, tambem_a_nova=nova)
        _evento(
            ator,
            operacao=nomes.OPERACAO_CONECTAR,
            agregado=nova,
            agora=agora,
            correlation_id=correlation_id,
            detalhe={"endereco": endereco},
        )
    return nova


def chave_utilizavel(ator, chave_id):
    exigir(ator)
    chave = ChaveDoServico.objects.filter(pk=chave_id, apagada_em__isnull=True).first()
    if chave is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return chave


def modelos(ator, chave):
    """O segundo passo: os modelos que a chave alcança agora."""
    exigir(ator)
    try:
        valor = servico.abrir_chave(chave)
    except FalhaDoServico as falha:
        raise recusa_do_servico(falha) from None
    return _listar(chave.endereco, valor)


def _suceder(anterior, *, agora, operacao, ator, motivo, **mudancas):
    """A configuração seguinte, com o que mudou, e o estado da anterior junto.

    Trocar a chave ou um limite não prova o modelo: a suspensão continua. Só a conferência a tira.
    """
    copiados = {
        campo.attname: getattr(anterior, campo.attname)
        for campo in ConfiguracaoDoServico._meta.concrete_fields
        if campo.name not in ("id", "ordem", "operacao", "motivo", "autor", "criado_em")
    }
    copiados.update(mudancas)
    nova = ConfiguracaoDoServico.objects.create(
        ordem=anterior.ordem + 1,
        operacao=operacao,
        motivo=motivo,
        autor=ator.subject,
        criado_em=agora,
        **copiados,
    )
    EstadoDoServico.objects.create(
        configuracao=nova,
        suspenso_em=anterior.estado.suspenso_em,
        instalacao_estranha=anterior.estado.instalacao_estranha,
    )
    return nova


def usar(ator, *, conferencia_id, motivo, confirmacao="", correlation_id=""):
    """O terceiro passo: o modelo aprovado passa a valer, na próxima pergunta (FR-15618)."""
    exigir(ator)
    motivo = motivo_de(motivo)
    with command_context() as agora:
        _travar()
        conferencia = (
            ConferenciaDoServico.objects.select_related("chave").filter(pk=conferencia_id).first()
        )
        if (
            conferencia is None
            or conferencia.estado != nomes.APROVADA
            or conferencia.chave.apagada_em is not None
            or conferencia.concluida_em < agora - VALIDADE_DA_CONFERENCIA
        ):
            raise DomainError(
                nomes.CONFERENCIA_NAO_APROVADA,
                "Esta conferência não vale mais, ou não foi aprovada. Confira o modelo de novo.",
                409,
            )
        anterior = servico.ultima()
        apurado = conferencia.andamento
        instalacoes = set(apurado["instalacoes"])
        mesmo = anterior is not None and (anterior.endereco, anterior.modelo) == (
            conferencia.chave.endereco,
            conferencia.modelo,
        )
        suspenso_em = anterior.estado.suspenso_em if mesmo else None
        if suspenso_em is not None and conferencia.criada_em <= suspenso_em:
            # A prova é de antes da mudança: aceitá-la tiraria a suspensão sem conferir (FR-15634).
            raise DomainError(
                nomes.CONFERENCIA_NAO_APROVADA,
                "O modelo mudou no servidor depois desta conferência. Confira-o de novo.",
                409,
            )
        # As que uma conferência anterior já viu, no mesmo serviço e no mesmo nome, continuam
        # conhecidas: com duas máquinas atrás do nome, cada conferência pode cair numa.
        if mesmo and instalacoes:
            instalacoes |= set(anterior.instalacoes)
        nova = ConfiguracaoDoServico.objects.create(
            ordem=anterior.ordem + 1 if anterior else 1,
            operacao=nomes.OPERACAO_CONFIGURAR,
            chave=conferencia.chave,
            endereco=conferencia.chave.endereco,
            modelo=conferencia.modelo,
            instalacoes=sorted(instalacoes),
            respondeu_como=sorted({conferencia.modelo, *apurado["nomes"]}),
            contexto=apurado["contexto"],
            raciocinio=apurado["raciocinio"],
            tokenizer=apurado["tokenizer"],
            proporcao=apurado["proporcao"],
            por_chamada=apurado["por_chamada"],
            espera=anterior.espera if anterior else nomes.ESPERA_PADRAO,
            simultaneas=anterior.simultaneas if anterior else nomes.SIMULTANEAS_PADRAO,
            itens=conferencia.itens,
            conferida_em=conferencia.concluida_em,
            conferida_por=conferencia.autor,
            confirmacao=(confirmacao or "").strip()[:500],
            motivo=motivo,
            autor=ator.subject,
            criado_em=agora,
        )
        EstadoDoServico.objects.create(configuracao=nova)
        _apagar_as_outras(nova.chave, agora)
        _evento(
            ator,
            operacao=nomes.OPERACAO_CONFIGURAR,
            agregado=nova,
            agora=agora,
            correlation_id=correlation_id,
            motivo=motivo,
            detalhe={"endereco": nova.endereco, "modelo": nova.modelo},
        )
    return nova


def _em_uso():
    atual = servico.ultima()
    if atual is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return atual


def trocar_a_chave(ator, *, chave, motivo, correlation_id=""):
    """A nova é provada no mesmo endereço antes; aceita, a anterior é apagada (US2)."""
    exigir(ator)
    motivo = motivo_de(motivo)
    atual = _em_uso()
    endereco, valor = _validar(atual.endereco, chave)
    if atual.modelo not in {modelo.nome for modelo in _listar(endereco, valor)}:
        raise DomainError(
            nomes.SERVICO_RECUSOU,
            f"O serviço aceitou a chave, mas ela não dá acesso ao modelo em uso ({atual.modelo}). "
            "A chave atual continua valendo.",
            409,
        )
    with command_context() as agora:
        _travar()
        atual = _em_uso()
        if atual.endereco != endereco:
            raise DomainError(
                nomes.CONFERENCIA_EM_CURSO,
                "O serviço foi configurado de novo enquanto você trocava a chave. Volte à página.",
                409,
            )
        nova = _suceder(
            atual,
            agora=agora,
            operacao=nomes.OPERACAO_TROCAR_A_CHAVE,
            ator=ator,
            motivo=motivo,
            chave_id=_gravar_chave(ator, endereco, valor, agora).pk,
        )
        _apagar_as_outras(nova.chave, agora)
        _evento(
            ator,
            operacao=nomes.OPERACAO_TROCAR_A_CHAVE,
            agregado=nova,
            agora=agora,
            correlation_id=correlation_id,
            motivo=motivo,
        )
    return nova


def _dentro(valor, minimo, maximo, campo, rotulo):
    try:
        numero = int(str(valor).strip())
    except ValueError:
        numero = None
    if numero is None or not minimo <= numero <= maximo:
        raise DomainError(
            nomes.LIMITE_INVALIDO, f"{rotulo}: informe de {minimo} a {maximo}.", 422, campo=campo
        )
    return numero


def mudar_limites(ator, *, espera, simultaneas, motivo, correlation_id=""):
    exigir(ator)
    motivo = motivo_de(motivo)
    espera = _dentro(
        espera, nomes.ESPERA_MINIMA, nomes.ESPERA_MAXIMA, "espera", "Espera máxima por resposta"
    )
    simultaneas = _dentro(
        simultaneas,
        nomes.SIMULTANEAS_MINIMAS,
        nomes.SIMULTANEAS_MAXIMAS,
        "simultaneas",
        "Perguntas ao mesmo tempo",
    )
    with command_context() as agora:
        _travar()
        atual = _em_uso()
        if (atual.espera, atual.simultaneas) == (espera, simultaneas):
            raise DomainError(nomes.LIMITE_INVALIDO, "Nenhum dos dois limites mudou.", 409)
        nova = _suceder(
            atual,
            agora=agora,
            operacao=nomes.OPERACAO_LIMITES,
            ator=ator,
            motivo=motivo,
            espera=espera,
            simultaneas=simultaneas,
        )
        _evento(
            ator,
            operacao=nomes.OPERACAO_LIMITES,
            agregado=nova,
            agora=agora,
            correlation_id=correlation_id,
            motivo=motivo,
            detalhe={"espera": espera, "simultaneas": simultaneas},
        )
    return nova


def abandonar(ator):
    """Quem desiste no meio não deixa a chave guardada (FR-15616)."""
    exigir(ator)
    with command_context() as agora:
        _travar()
        em_uso = servico.ultima()
        _apagar_as_outras(em_uso.chave if em_uso else None, agora)


def limpar(agora=None) -> int:
    """Apaga as conferências de mais de 90 dias, e as chaves que ninguém terminou de usar em um dia
    (FR-15642, FR-15616). Diz quantas conferências saíram."""
    agora = agora or timezone.now()
    em_uso = servico.ultima()
    ChaveDoServico.objects.filter(
        apagada_em__isnull=True, criada_em__lt=agora - VALIDADE_DA_CONFERENCIA
    ).exclude(pk=em_uso.chave_id if em_uso else None).update(cifrada="", apagada_em=agora)
    quantas, _ = ConferenciaDoServico.objects.filter(
        criada_em__lt=agora - timedelta(days=90)
    ).delete()
    return quantas
