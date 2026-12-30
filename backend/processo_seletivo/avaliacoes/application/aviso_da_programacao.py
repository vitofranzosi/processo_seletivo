"""Avisar quem avalia da programação que tem, e depois só quem teve mudança (179, Incremento 2).

```text
a agenda publicada × as Atribuições       # a programação de cada pessoa, como na Mesa
  ↓  o resumo dela, e o do último aviso
a situação de cada uma                    # derivada: nada disto é coluna
  ↓  o gesto da comissão, conferido sob a trava
Aviso + DestinatarioDoAviso (membro)      # quem envia é o despacho da 066
```

**O gesto é a decisão humana que a `FR-084` da `010` exige** (FR-8220). Publicar, distribuir e
remarcar não avisam ninguém daqui: a comissão termina os ajustes e avisa uma vez (`D-009`).

**O estado, e não o histórico, decide quem recebe** (FR-8224). Compara-se o resumo de hoje com o que
o último aviso levou: três remarcações dão uma mensagem, e a mudança desfeita não dá nenhuma.

**A conta é a do identificador do membro, exato** (FR-8226, research T-016). É ele que a entrada
confere, e avisar outra pessoa de uma Mesa que ela não abre seria pior do que dizer que falta
e-mail. Nenhuma tela pergunta o endereço de ninguém.

**Quem foi avisado e ficou sem entrevista por acontecer também recebe** (227, FR-12920): sem isso,
iria a uma entrevista que passou a outra pessoa. Quem saiu da Etapa ou da comissão entra aqui: já
não abre a Mesa. O aviso guarda o resumo do que sobrou, e é por isso que vai uma vez só.
"""

import hashlib
from dataclasses import dataclass
from uuid import UUID

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Exists, OuterRef, Prefetch
from django.utils import timezone

from processo_seletivo.agendamento.application import leitura
from processo_seletivo.agendamento.application.avisos_da_agenda import ACEITOS, NA_FILA, REENVIAVEIS
from processo_seletivo.agendamento.application.conferir import rotulo_do_edital
from processo_seletivo.agendamento.domain.horarios import zona
from processo_seletivo.agendamento.domain.recusas import aviso_nao_reenviavel
from processo_seletivo.agendamento.models import HorarioPublicado
from processo_seletivo.auditoria.application import record_event
from processo_seletivo.avaliacoes.application.programacao import (
    _atribuicoes_ativas,
    conflitos_da_etapa,
    rotulos,
)
from processo_seletivo.avaliacoes.domain import mensagem_da_programacao as mensagem
from processo_seletivo.avaliacoes.domain.previsao import etapa_do_conteudo
from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.avisos.application.comando import recusar_se_desabilitado
from processo_seletivo.avisos.application.selectors import tentativas_de
from processo_seletivo.avisos.domain import estado as estado_
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.avisos.domain.variaveis import escapar
from processo_seletivo.avisos.models import (
    Aviso,
    DestinatarioDoAviso,
    InterrupcaoDoAviso,
    TentativaDeEnvio,
)
from processo_seletivo.comissoes.application import comando_de_comissao, nao_encontrado
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
from processo_seletivo.comissoes.models import AlocacaoEtapa
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.acessos import nome_legivel, suspensas_na_unidade
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.unidades.application import identificacao

AVISAR = "programacao:avisar"
REENVIAR = "programacao:reenviar"
#: Na trilha, como `agenda.reenvio`. O rótulo é o que a tela da trilha mostra.
OPERACAO_AVISAR = "programacao.aviso"
OPERACAO_REENVIAR = "programacao.reenvio"
ROTULOS_DA_TRILHA = {
    OPERACAO_AVISAR: "Aviso da programação a quem avalia",
    OPERACAO_REENVIAR: "Reenvio do aviso da programação a quem avalia",
}
ALCANCE_MUDOU = "alcance_mudou"

# A situação de cada pessoa, na ordem em que se decide (data-model §4).
SEM_ENTREVISTA = "SEM_ENTREVISTA"
FORA_DA_ETAPA = "FORA_DA_ETAPA"
SUSPENSA = "SUSPENSA"
SEM_EMAIL = "SEM_EMAIL"
COM_CONFLITO = "COM_CONFLITO"
JA_ACONTECEU = "JA_ACONTECEU"
A_AVISAR = "A_AVISAR"
MUDOU = "MUDOU"
AVISO_NA_FILA = "NA_FILA"
AVISADA = "AVISADA"
NAO_SAIU = "NAO_SAIU"

#: O aviso que a pessoa tem em mãos: o aceito, e o de resultado indeterminado, que pode ter saído.
CHEGOU = ACEITOS | {avisos.ESTADO_INDETERMINADA}


@dataclass
class Programada:
    """Uma pessoa que avalia nesta Etapa: as entrevistas, o último aviso e a situação."""

    subject: str
    membro: object
    rotulo: str
    entrevistas: list
    resumo: str
    conta: object = None
    # O `DestinatarioDoAviso` de que a situação fala: o que chegou, se ele diz a programação de
    # hoje; senão, o mais recente. E o estado dele, da 066.
    ultimo: object = None
    entrega: str = ""
    # O último que chegou: é dele que se mede a mudança (FR-8224), e não do que falhou depois.
    chegou: object = None
    aceito_em: object = None
    conflito: object = None
    situacao: str = ""
    # Saiu da Etapa com entrevistas ainda distribuídas a ela: alguém precisa ficar com elas.
    a_redistribuir: bool = False
    # O aviso que chegou falava de entrevista ainda por acontecer, e ela não tem mais nenhuma.
    a_desdizer: bool = False

    @property
    def recebe(self):
        return self.situacao in (A_AVISAR, MUDOU, SEM_ENTREVISTA)

    @property
    def fora(self):
        """Quem não recebe por algo que a comissão pode resolver (FR-8221)."""
        return self.situacao in (FORA_DA_ETAPA, SUSPENSA, SEM_EMAIL, COM_CONFLITO)

    @property
    def reenviavel(self):
        return self.situacao == NAO_SAIU and self.entrega in REENVIAVEIS

    @property
    def frase(self):
        frase = _frase(self)
        if self.a_redistribuir and self.situacao != FORA_DA_ETAPA:
            frase += " Distribua as entrevistas a outra pessoa."
        return frase


def _quando(instante, formato="%d/%m às %H:%M"):
    return instante.astimezone(zona()).strftime(formato)


def _frase(p):
    # Quem saiu da Etapa pode ainda ter entrevistas no nome dela: dizer que não tem confundiria.
    perdeu = "Saiu da Etapa" if p.a_redistribuir else "Não tem mais entrevista nesta Etapa"
    sem_entrevista = ""
    if p.a_desdizer:
        sem_entrevista = (
            f"{perdeu}, e o aviso de {_quando(p.chegou.aviso.solicitado_em, '%d/%m')} "
            f"dizia que tinha{' entrevista' if p.a_redistribuir else ''}."
        )
    if p.situacao == SEM_ENTREVISTA:
        return sem_entrevista
    if sem_entrevista and p.situacao in (SUSPENSA, SEM_EMAIL):
        motivo = "Acesso ao GPS suspenso" if p.situacao == SUSPENSA else "Sem e-mail no GPS"
        return f"{sem_entrevista} {motivo}: fale com a pessoa por outro meio."
    if p.situacao == FORA_DA_ETAPA:
        return (
            "Não está mais alocada a esta Etapa, e por isso não abre a programação. Distribua as "
            "entrevistas a outra pessoa."
        )
    if p.situacao == SUSPENSA:
        return "Acesso ao GPS suspenso. Distribua as entrevistas a outra pessoa."
    if p.situacao == SEM_EMAIL:
        return (
            "Sem e-mail no GPS: o identificador na comissão não corresponde a uma conta com "
            "e-mail. Fale com a pessoa por outro meio."
        )
    if p.situacao == COM_CONFLITO:
        return (
            f"Duas entrevistas às {_quando(p.conflito.segundo.inicio, '%H:%M de %d/%m')}: fica "
            "fora do aviso até isso ser resolvido na Distribuição."
        )
    if p.situacao == JA_ACONTECEU:
        return "As entrevistas já aconteceram."
    if p.situacao == A_AVISAR:
        return "Ainda sem aviso."
    if p.situacao == MUDOU:
        dia = _quando(p.chegou.aviso.solicitado_em, "%d/%m")
        return f"A programação mudou depois do aviso de {dia}."
    if p.situacao == AVISO_NA_FILA:
        return "Aviso na fila."
    if p.situacao == AVISADA:
        feito = f"Aviso enviado em {_quando(p.aceito_em)}"
        return f"{feito}." if p.entrevistas else f"{feito}: {perdeu[0].lower()}{perdeu[1:]}."
    return (
        f"O aviso de {_quando(p.ultimo.aviso.solicitado_em)} não saiu: "
        f"{avisos.ROTULO_DO_ESTADO[p.entrega]}."
    )


def _resumo(entrevistas):
    """O estado da programação em 64 caracteres (research T-017): igual a hoje ⇔ nada mudou."""
    linhas = sorted(
        f"{h.inscricao_id}|{h.inicio.astimezone(zona()).isoformat()}|"
        f"{h.fim.astimezone(zona()).isoformat()}|{h.banca_id}"
        for h in entrevistas
    )
    return hashlib.sha256("\n".join(linhas).encode()).hexdigest()


def _avisos_por_pessoa(edital, etapa_id):
    """`{subject: [destinatário]}`, do mais antigo ao mais novo: a pessoa é o identificador."""
    consulta = (
        DestinatarioDoAviso.objects.filter(
            aviso__edital=edital, aviso__etapa_id=etapa_id, aviso__origem=avisos.PROGRAMACAO
        )
        .select_related("aviso", "membro")
        .prefetch_related(
            Prefetch(
                "tentativas",
                queryset=TentativaDeEnvio.objects.select_related("resultado").order_by("numero"),
            )
        )
        .order_by("aviso__solicitado_em", "id")
    )
    por_pessoa = {}
    for destinatario in consulta:
        por_pessoa.setdefault(destinatario.membro.identity_subject, []).append(destinatario)
    return por_pessoa


def _entrega(destinatario, *, interrompidos, agora):
    return estado_.estado_do_destinatario(
        elegibilidade=destinatario.elegibilidade,
        endereco=destinatario.endereco,
        tentativas=tentativas_de(destinatario),
        interrompido=destinatario.aviso_id in interrompidos,
        solicitado_em=destinatario.aviso.solicitado_em,
        agora=agora,
        max_tentativas=settings.AVISOS_MAX_TENTATIVAS,
        janela_horas=settings.AVISOS_JANELA_DE_DESPACHO_HORAS,
    )


def _marcar_o_que_desdizer(pessoas, *, edital, etapa_id, agora):
    """Marca quem foi avisado de entrevista ainda por acontecer e não tem mais nenhuma (FR-12920).

    O que o aviso dizia se refaz do histórico: as Atribuições dela naquele instante, e o horário que
    estava publicado então. Se todos já passaram, não há o que desdizer. Duas consultas, e só quando
    há alguém nesse caso.
    """
    candidatas = {
        p.subject: p
        for p in pessoas
        if p.chegou is not None
        and p.chegou.resumo_da_programacao != p.resumo
        # O último já dizia que não tem mais nenhuma: não se repete.
        and p.chegou.resumo_da_programacao != _resumo([])
        and not any(h.fim > agora for h in p.entrevistas)
    }
    if not candidatas:
        return
    avisadas_de = []
    for subject, inscricao_id, criado_em, inativado_em in Atribuicao.objects.filter(
        edital=edital, etapa_id=etapa_id, membro__identity_subject__in=candidatas
    ).values_list("membro__identity_subject", "inscricao_id", "criado_em", "inativado_em"):
        quando = candidatas[subject].chegou.aviso.solicitado_em
        if criado_em <= quando and (inativado_em is None or inativado_em >= quando):
            avisadas_de.append((candidatas[subject], quando, inscricao_id))
    publicados = {}
    for inscricao_id, desde, fim in (
        HorarioPublicado.objects.filter(
            ato__agenda__edital=edital,
            ato__agenda__etapa_id=etapa_id,
            inscricao_id__in={inscricao_id for _, _, inscricao_id in avisadas_de},
        )
        .order_by("ato__praticado_em", "id")
        .values_list("inscricao_id", "ato__praticado_em", "fim")
    ):
        publicados.setdefault(inscricao_id, []).append((desde, fim))
    for pessoa, quando, inscricao_id in avisadas_de:
        ate_o_aviso = [fim for desde, fim in publicados.get(inscricao_id, ()) if desde <= quando]
        # O cancelado não tem horário: `fim` é nulo.
        if ate_o_aviso and ate_o_aviso[-1] is not None and ate_o_aviso[-1] > agora:
            pessoa.a_desdizer = True


def _decidir(p, *, agora):
    igual = p.ultimo is not None and p.ultimo.resumo_da_programacao == p.resumo
    if not p.entrevistas:
        if p.chegou is not None and p.chegou.resumo_da_programacao == p.resumo:
            return AVISADA if p.entrega in ACEITOS else NAO_SAIU
        if not p.a_desdizer:
            return FORA_DA_ETAPA if p.a_redistribuir else JA_ACONTECEU
    if p.conta is not None and (not p.conta.is_active or p.conta.suspensa):
        return SUSPENSA
    if p.conta is None or not p.conta.email.strip():
        return SEM_EMAIL
    if p.entrevistas and p.conflito is not None:
        return COM_CONFLITO
    # O interrompido, e o que ficou na fila ou falhou dizendo a programação de antes, não informam
    # ninguém: o gesto volta a alcançar a pessoa, e o texto se mede do que chegou a ela.
    if not igual or p.entrega == avisos.INTERROMPIDO_ANTES_DO_ENVIO:
        if p.a_desdizer:
            return SEM_ENTREVISTA
        if max(h.fim for h in p.entrevistas) <= agora:
            return JA_ACONTECEU
        return MUDOU if p.chegou is not None else A_AVISAR
    if p.entrega in ACEITOS:
        return AVISADA
    return AVISO_NA_FILA if p.entrega in NA_FILA else NAO_SAIU


def situacao(edital, etapa_id, *, horarios=None, conflitos=None, agora=None):
    """`[Programada]` da Etapa, em ordem de nome: quem avalia, e quem já foi avisado (FR-8228).

    Consultas em número fixo: as Atribuições, as alocações, as contas e os avisos com as tentativas.
    `horarios` e `conflitos`, quando quem chama já os leu, não são lidos de novo.
    """
    agora = agora or timezone.now()
    horarios = horarios if horarios is not None else leitura.horarios_do_edital(edital)
    if conflitos is None:
        conflitos = conflitos_da_etapa(edital, etapa_id, horarios=horarios, agora=agora)
    feitos = _avisos_por_pessoa(edital, etapa_id)
    entrevistas, membros = {}, {s: lista[-1].membro for s, lista in feitos.items()}
    for atribuicao in _atribuicoes_ativas(edital, etapa_id=etapa_id):
        horario = horarios.get((str(etapa_id), atribuicao.inscricao_id))
        # Só o publicado: o horário da montagem ainda não é compromisso de ninguém (FR-8201).
        if horario is None or horario.fonte != leitura.PUBLICADO:
            continue
        entrevistas.setdefault(atribuicao.membro.identity_subject, []).append(horario)
        membros[atribuicao.membro.identity_subject] = atribuicao.membro
    if not membros:
        return []
    alocadas = set(
        AlocacaoEtapa.objects.filter(
            edital=edital, etapa_id=etapa_id, ativo=True, membro__ativo=True
        ).values_list("membro__identity_subject", flat=True)
    )
    # A suspensão da unidade vale aqui como a institucional: o aviso não vai (249, FR-15218).
    contas = {
        c.username: c
        for c in get_user_model()
        .objects.filter(username__in=membros)
        .annotate(suspensa=Exists(suspensas_na_unidade(OuterRef("pk"), edital.institution_scope)))
    }
    em_conflito = {c.pessoa: c for c in reversed(conflitos) if not c.passado}
    interrompidos = set(
        InterrupcaoDoAviso.objects.filter(
            aviso_id__in=[d.aviso_id for lista in feitos.values() for d in lista]
        ).values_list("aviso_id", flat=True)
    )
    nomes_na_tela = rotulos(membros.values())
    pessoas = []
    for subject, membro in membros.items():
        # Fora da Etapa, ela não abre a programação: para ela, é como não ter entrevista.
        distribuidas = entrevistas.get(subject, [])
        dela = distribuidas if subject in alocadas else []
        pessoa = Programada(
            subject=subject,
            membro=membro,
            rotulo=nomes_na_tela[subject],
            entrevistas=dela,
            resumo=_resumo(dela),
            conta=contas.get(subject),
            conflito=em_conflito.get(subject),
            a_redistribuir=subject not in alocadas and any(h.fim > agora for h in distribuidas),
        )
        for destinatario in feitos.get(subject, []):
            pessoa.ultimo = destinatario
            pessoa.entrega = _entrega(destinatario, interrompidos=interrompidos, agora=agora)
            if pessoa.entrega in CHEGOU:
                pessoa.chegou, entrega_do_que_chegou = destinatario, pessoa.entrega
        if pessoa.chegou is not None and pessoa.chegou.resumo_da_programacao == pessoa.resumo:
            pessoa.ultimo, pessoa.entrega = pessoa.chegou, entrega_do_que_chegou
        if pessoa.entrega in ACEITOS:
            pessoa.aceito_em = tentativas_de(pessoa.ultimo)[-1].registrado_em
        if not distribuidas and pessoa.chegou is None:
            continue  # nada chegou a ela, e nada há a desdizer
        pessoas.append(pessoa)
    _marcar_o_que_desdizer(pessoas, edital=edital, etapa_id=etapa_id, agora=agora)
    for pessoa in pessoas:
        pessoa.situacao = _decidir(pessoa, agora=agora)
    pessoas.sort(key=lambda p: (p.rotulo.casefold(), p.subject))
    return pessoas


def motivo_para_nao_enviar(destinatario, *, agora):
    """Por que o aviso não deve sair agora, ou `""`: o que ele diz deixou de valer (FR-8224).

    É a releitura do despacho, antes de cada tentativa. Sem ela, a retentativa de um aviso antigo
    chegaria depois do novo, e a pessoa ficaria com a conta de antes.
    """
    aviso, subject = destinatario.aviso, destinatario.membro.identity_subject
    if DestinatarioDoAviso.objects.filter(
        aviso__edital_id=aviso.edital_id,
        aviso__etapa_id=aviso.etapa_id,
        aviso__origem=avisos.PROGRAMACAO,
        aviso__solicitado_em__gt=aviso.solicitado_em,
        membro__identity_subject=subject,
    ).exists():
        return "há um aviso mais novo para a pessoa"
    pessoa = next(
        (p for p in situacao(aviso.edital, aviso.etapa_id, agora=agora) if p.subject == subject),
        None,
    )
    if pessoa is None or pessoa.situacao == SEM_ENTREVISTA:
        return "a pessoa não tem mais entrevista nesta Etapa"
    if pessoa.situacao == FORA_DA_ETAPA:
        return "a pessoa não está mais alocada a esta Etapa"
    if pessoa.situacao == SUSPENSA:
        return "o acesso da pessoa está suspenso"
    if pessoa.resumo != destinatario.resumo_da_programacao:
        return "a programação mudou depois do aviso"
    return ""


def assinatura_do_alcance(pessoas):
    """Quem recebe, e de qual programação: o que a confirmação mostrou (research T-019)."""
    pares = sorted(f"{p.subject}:{p.resumo}:{p.situacao}" for p in pessoas if p.recebe)
    return hashlib.sha256("|".join(pares).encode()).hexdigest()[:16]


def texto(pessoa, *, edital, etapa, link):
    """O assunto e o corpo desta pessoa: os mesmos na confirmação e no aviso gravado."""
    assinatura = identificacao.da_unidade(edital.institution_scope).rotulo
    avisada_em = (
        pessoa.chegou.aviso.solicitado_em.astimezone(zona()).date() if pessoa.chegou else None
    )
    if pessoa.situacao == SEM_ENTREVISTA:
        return mensagem.compor_sem_entrevista(
            nome=nome_legivel(pessoa.conta),
            etapa=etapa,
            edital=rotulo_do_edital(edital),
            assinatura=assinatura,
            avisada_em=avisada_em,
        )
    dias = sorted(h.inicio.astimezone(zona()).date() for h in pessoa.entrevistas)
    return mensagem.compor(
        nome=nome_legivel(pessoa.conta),
        etapa=etapa,
        edital=rotulo_do_edital(edital),
        entrevistas=len(dias),
        primeiro_dia=dias[0],
        ultimo_dia=dias[-1],
        bancas=sorted({h.banca_nome for h in pessoa.entrevistas}),
        link=link,
        assinatura=assinatura,
        avisada_em=avisada_em if pessoa.situacao == MUDOU else None,
    )


def _edital_e_agenda(ctx, edital, etapa_id):
    """O Edital relido sob a trava do Processo, e a agenda dele, já publicada."""
    edital = Edital.objects.filter(pk=edital.id, processo=ctx.processo).first()
    agenda = leitura.agenda_da_etapa(edital, etapa_id, travar=True) if edital else None
    if agenda is None or leitura.publicacao(agenda) is None:
        raise nao_encontrado()
    return edital, agenda


def _registrar(*, ctx, actor, operacao, agenda, motivo, detalhe, idempotency_key, correlation_id):
    # Quem foi avisado, e nunca o endereço (FR-8232).
    record_event(
        actor=actor,
        permission=ctx.base.permissao,
        operation=operacao,
        aggregate=agenda,
        now=ctx.now,
        correlation_id=correlation_id or f"agenda-{agenda.id}",
        reason=motivo,
        previous_state="PUBLICADA",
        new_state="PUBLICADA",
        previous_revision=agenda.revision,
        new_revision=agenda.revision,
        idempotency_key=idempotency_key or "",
        detalhe=detalhe,
    )


def _gravar(pessoas_e_textos, *, edital, etapa_id, actor, agora, idempotency_key, correlation_id):
    """Um aviso por pessoa: o corpo é dela, como no aviso da agenda e no da pendência."""
    pares = [
        (
            Aviso(
                edital=edital,
                institution_scope=edital.institution_scope,
                origem=avisos.PROGRAMACAO,
                motivo=avisos.REENVIO_DE_FALHAS if anterior else avisos.PRIMEIRO_AVISO,
                aviso_anterior=anterior,
                etapa_id=UUID(str(etapa_id)),
                assunto=assunto,
                corpo=corpo,
                solicitado_por=actor.subject,
                solicitado_em=agora,
                idempotency_key=idempotency_key or "",
                correlation_id=correlation_id or "",
            ),
            pessoa,
        )
        for pessoa, assunto, corpo, anterior in pessoas_e_textos
    ]
    Aviso.objects.bulk_create(aviso for aviso, _ in pares)
    DestinatarioDoAviso.objects.bulk_create(
        DestinatarioDoAviso(
            aviso=aviso,
            membro=pessoa.membro,
            resumo_da_programacao=pessoa.resumo,
            elegibilidade=avisos.ELEGIVEL,
            endereco=pessoa.conta.email.strip(),
        )
        for aviso, pessoa in pares
    )
    return [aviso for aviso, _ in pares]


def avisar(*, actor, edital, etapa_id, assinatura, link, idempotency_key, correlation_id="") -> int:
    """Um aviso a cada pessoa que ainda não foi avisada ou teve mudança. Devolve quantos."""
    recusar_se_desabilitado()
    with comando_de_comissao(
        actor=actor,
        processo_id=edital.processo_id,
        operation=AVISAR,
        payload={"edital": str(edital.id), "etapa": str(etapa_id), "assinatura": assinatura},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior["quantos"]
        edital, agenda = _edital_e_agenda(ctx, edital, etapa_id)
        pessoas = [p for p in situacao(edital, etapa_id, agora=ctx.now) if p.recebe]
        if not pessoas or assinatura_do_alcance(pessoas) != assinatura:
            raise DomainError(
                ALCANCE_MUDOU,
                "Quem recebe o aviso mudou desde que você abriu esta tela. Confira de novo antes "
                "de confirmar.",
                409,
            )
        etapa = (etapa_do_conteudo(conteudo_vigente(edital), etapa_id) or {}).get("name") or "Etapa"
        textos = []
        for pessoa in pessoas:
            assunto, corpo = texto(pessoa, edital=edital, etapa=etapa, link=link)
            # Escapado, porque o despacho resolve chaves no envio.
            textos.append((pessoa, escapar(assunto), escapar(corpo), None))
        _gravar(
            textos,
            edital=edital,
            etapa_id=etapa_id,
            actor=actor,
            agora=ctx.now,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        _registrar(
            ctx=ctx,
            actor=actor,
            operacao=OPERACAO_AVISAR,
            agenda=agenda,
            motivo="Aviso da programação a quem avalia nesta Etapa",
            detalhe={"quantos": len(pessoas), "pessoas": [p.subject for p in pessoas]},
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        ctx.concluir_sem_resultado(201, {"quantos": len(pessoas)})
        return len(pessoas)


def reenviar(*, actor, edital, etapa_id, aviso_id, idempotency_key, correlation_id="") -> str:
    """Põe de novo na fila o aviso que não saiu, com o mesmo texto. Devolve o nome da pessoa.

    O endereço é relido, porque o provedor pode tê-lo corrigido desde a falha.
    """
    recusar_se_desabilitado()
    with comando_de_comissao(
        actor=actor,
        processo_id=edital.processo_id,
        operation=REENVIAR,
        payload={"edital": str(edital.id), "etapa": str(etapa_id), "aviso": str(aviso_id)},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior["nome"]
        edital, agenda = _edital_e_agenda(ctx, edital, etapa_id)
        pessoa = next(
            (
                p
                for p in situacao(edital, etapa_id, agora=ctx.now)
                if p.ultimo is not None and str(p.ultimo.aviso_id) == str(aviso_id)
            ),
            None,
        )
        if pessoa is None:
            raise nao_encontrado()
        if not pessoa.reenviavel:
            raise aviso_nao_reenviavel(pessoa.rotulo)
        anterior = pessoa.ultimo.aviso
        (filho,) = _gravar(
            [(pessoa, anterior.assunto, anterior.corpo, anterior)],
            edital=edital,
            etapa_id=etapa_id,
            actor=actor,
            agora=ctx.now,
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        _registrar(
            ctx=ctx,
            actor=actor,
            operacao=OPERACAO_REENVIAR,
            agenda=agenda,
            motivo="Reenvio do aviso da programação que não saiu",
            detalhe={"aviso": str(filho.id), "anterior": str(anterior.id)},
            idempotency_key=idempotency_key,
            correlation_id=correlation_id,
        )
        ctx.concluir_sem_resultado(201, {"nome": pessoa.rotulo})
        return pessoa.rotulo
