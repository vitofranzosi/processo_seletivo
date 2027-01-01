"""As jornadas de um Edital, contadas (266).

**A inscrição é a fonte de quem abriu e de quem enviou.** Ela é permanente, e conta mesmo que a
medição tenha falhado. A tabela da medição responde só pelo que veio antes: quem clicou e não abriu.
Daí as duas metades de `numeros`, e daí o total não mudar quando as linhas se fecham.

**A mesma pessoa, na mesma vaga, conta uma vez** quando dá para saber que é a mesma: pela conta, ou
pelo e-mail em que pediu o código. Quem clicou e fechou antes do e-mail, e recomeçou noutro
aparelho, conta duas. É a imprecisão que se aceita para não identificar aparelhos.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from math import ceil
from statistics import median_low

from django.db.models import Count, F, Max, Min, Window
from django.db.models.functions import Lag

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateEmail, DesafioDeAcesso
from processo_seletivo.inscricoes.models import ENVIADAS, Inscricao
from processo_seletivo.jornada_de_inscricao.models import (
    Comeco,
    Etapa,
    JornadaDeInscricao,
    PassoPerdido,
)

#: Quanto tempo sem ato nenhum na inscrição faz da volta uma retomada.
PAUSA = timedelta(hours=12)
UM_DIA = 24 * 60
#: Em até quanto tempo se pergunta quantas chegaram ao envio. Abaixo de cinco minutos porque quem já
#: tem cadastro pode terminar em um ou dois, e uma faixa só misturaria os dois públicos.
FAIXAS = (2, 3, 5, 10, 15, 30, 60, UM_DIA)
#: Com menos do que isto medido, a taxa não se calcula: faltariam começos. Vale para as duas
#: provas: as inscrições abertas que têm o clique, e os passos que se conseguiu gravar.
COBERTURA_MINIMA = 0.95
ATOS_DO_PREENCHIMENTO = ("CRIAR", "GRAVAR", "ANEXAR", "REMOVER", "SUBMETER")


@dataclass
class DaPessoa:
    """O que uma pessoa fez numa vaga, lido das inscrições dela ali."""

    aberta_em: datetime
    enviada_em: datetime | None = None
    canceladas: int = 0
    envios: int = 0
    ativa: bool = False
    ultima: datetime | None = None
    em_rascunho: bool = False

    @property
    def vigente(self):
        """Tem inscrição ativa ou em rascunho. Fica de fora quem cancelou e não refez."""
        return self.ativa or self.em_rascunho


@dataclass(frozen=True)
class Jornada:
    """Uma jornada já juntada, com as linhas de onde ela veio."""

    perfil_id: str
    etapa: int
    comeco: str
    ja_identificada: bool
    minutos_ate_abrir: int | None = None
    minutos_ate_enviar: int | None = None
    linhas: tuple = ()
    ultimo_movimento: datetime | None = None
    em_rascunho: bool = False
    #: Falso só quando se sabe que cancelou e não refez. Da fechada não se sabe.
    vigente: bool = True

    @property
    def abriu(self):
        return self.etapa >= Etapa.INSCRICAO


def minutos_ate(de, ate, *, um_a_um=False):
    """Em até quantos minutos, **sempre para cima** e a partir dos segundos (272).

    De cinco em cinco minutos até uma hora, de hora em hora até um dia, e depois em dias. Com
    `um_a_um`, de minuto em minuto até o quinto. Para cima porque o número responde "em até quanto":
    o mais próximo guardava 7min59s como 5, e jogar fora os segundos antes fazia 5min59s caber em
    cinco. Todo limite de `FAIXAS` é um destes valores, e por isso a contagem de cada uma é exata.

    É assim que a fechada guarda, e por isso a aberta se lê do mesmo jeito.
    """
    # Divisão inteira de durações: teto exato, sem passar por ponto flutuante.
    minutos = max(1, -((de - ate) // timedelta(minutes=1)))
    if um_a_um and minutos <= 5:
        return minutos
    passo = 5 if minutos <= 60 else 60 if minutos <= UM_DIA else UM_DIA
    return ceil(minutos / passo) * passo


def das_inscricoes(edital_ids):
    """`{(edital, conta, perfil): DaPessoa}`, numa consulta."""
    pares = {}
    linhas = (
        Inscricao.objects.filter(edital_id__in=edital_ids)
        .order_by("created_at", "pk")
        .values_list(
            "edital_id",
            "identity_subject",
            "profile_id",
            "status",
            "created_at",
            "submitted_at",
            "cancelamento__cancelada_em",
        )
    )
    for edital, conta, perfil, status, criada, enviada, cancelada in linhas:
        par = pares.setdefault((edital, conta, str(perfil)), DaPessoa(aberta_em=criada))
        if status in ENVIADAS:
            par.envios += 1
            par.enviada_em = par.enviada_em or enviada
        par.canceladas += status == Inscricao.Status.CANCELADA
        par.ativa = par.ativa or status == Inscricao.Status.SUBMETIDA
        par.em_rascunho = status == Inscricao.Status.RASCUNHO
        par.ultima = max(filter(None, (par.ultima, criada, enviada, cancelada)))
    return pares


def juntar(edital_ids, inscricoes):
    """As jornadas abertas de cada Edital, uma por pessoa e vaga: `{edital: [Jornada]}`.

    O clique de quem **já tinha** inscrição na vaga não começa jornada: é a volta de quem cancelou e
    refaz, ou de quem já estava preenchendo e clicou antes de entrar.
    """
    linhas = list(
        JornadaDeInscricao.objects.filter(edital_id__in=edital_ids, fechada=False).order_by(
            "clicou_em", "pk"
        )
    )
    emails = dict(
        DesafioDeAcesso.objects.filter(
            pk__in={linha.pedido_id for linha in linhas if linha.pedido_id and not linha.pessoa}
        ).values_list("pk", "email_canonico")
    )
    contas = dict(
        CandidateEmail.objects.filter(email_canonico__in=set(emails.values())).values_list(
            "email_canonico", "identidade__subject"
        )
    )
    grupos = defaultdict(list)
    for linha in linhas:
        email = emails.get(linha.pedido_id, "")
        quem = linha.pessoa or contas.get(email) or email or f"sessao:{linha.pk}"
        grupos[linha.edital_id, quem, str(linha.perfil_id)].append(linha)
    juntadas = defaultdict(list)
    for (edital, quem, perfil), do_grupo in grupos.items():
        feita = _juntada(perfil, do_grupo, inscricoes.get((edital, quem, perfil)))
        juntadas[edital].append(feita)
    return juntadas


def _juntada(perfil, linhas, dela):
    primeira = linhas[0]
    ids = tuple(linha.pk for linha in linhas)
    movimento = max(linha.movimento_em for linha in linhas)
    # Quem confirmou o código num dos aparelhos fez a etapa, ainda que noutro já estivesse dentro.
    dispensada = any(linha.ja_identificada for linha in linhas) and not any(
        linha.codigo_em for linha in linhas
    )
    comeco = next((linha.comeco for linha in linhas if linha.comeco), "")
    if dela is None:
        etapa = max(_ate_onde(linha) for linha in linhas)
        return Jornada(perfil, etapa, comeco, dispensada, linhas=ids, ultimo_movimento=movimento)
    if dela.aberta_em < primeira.clicou_em:
        return Jornada(perfil, VOLTA, "", True, linhas=ids, ultimo_movimento=movimento)
    return Jornada(
        perfil,
        Etapa.ENVIO if dela.enviada_em else Etapa.INSCRICAO,
        comeco,
        dispensada,
        minutos_ate(primeira.clicou_em, dela.aberta_em),
        minutos_ate(primeira.clicou_em, dela.enviada_em, um_a_um=True) if dela.enviada_em else None,
        ids,
        max(movimento, dela.ultima),
        dela.em_rascunho,
        dela.vigente,
    )


#: Não é etapa: é o clique que não começou jornada nenhuma.
VOLTA = -1


def _ate_onde(linha):
    identificada = linha.ja_identificada or linha.codigo_em
    if identificada and (linha.cadastro_em or linha.comeco == Comeco.COMPLETO):
        return Etapa.CADASTRO
    if identificada:
        return Etapa.CODIGO
    return Etapa.EMAIL if linha.email_em else Etapa.CLIQUE


@dataclass(frozen=True)
class Grupo:
    """As jornadas de um recorte — uma vaga, ou quem começou de um jeito.

    Na vaga, `enviadas` são as inscrições ativas, e quem cancelou e não refez não entra (271).
    """

    iniciadas: int
    enviadas: int
    minutos_ate_enviar: tuple = ()


@dataclass(frozen=True)
class Perdas:
    """Os passos que não se gravaram, e entre quando."""

    quantas: int = 0
    de: datetime | None = None
    ate: datetime | None = None


@dataclass(frozen=True)
class Numeros:
    #: Quantas chegaram a cada etapa, ou passaram dela, na ordem de `Etapa`.
    chegaram: tuple
    #: O mesmo, sem quem cancelou e não refez: a última etapa são as inscrições ativas, e a
    #: anterior, ativas mais rascunhos. O alto do relatório já diz as duas (271).
    chegaram_vigentes: tuple
    #: Entre as que chegaram a cada etapa, quantas não precisaram dela.
    dispensadas: tuple
    por_perfil: dict = field(default_factory=dict)
    por_comeco: dict = field(default_factory=dict)
    canceladas: int = 0
    refeitas: int = 0
    ativas: int = 0
    #: As inscrições abertas cujo clique foi medido.
    medidas: int = 0
    medidas_vigentes: int = 0
    minutos_ate_abrir: tuple = ()
    minutos_de_preenchimento: tuple = ()
    minutos_ate_enviar: tuple = ()
    perdas: Perdas = Perdas()

    @property
    def iniciadas(self):
        return self.chegaram[Etapa.CLIQUE]

    @property
    def abertas(self):
        return self.chegaram[Etapa.INSCRICAO]

    @property
    def enviadas(self):
        return self.chegaram[Etapa.ENVIO]

    @property
    def houve_medicao(self):
        return bool(self.medidas or self.iniciadas > self.abertas or self.perdas.quantas)

    @property
    def cobertura_basta(self):
        return self.medidas >= COBERTURA_MINIMA * self.abertas

    @property
    def perdas_demais(self):
        """Os passos perdidos, contra as jornadas que se viu começar e as que podem ter faltado.

        A cobertura não os vê: quem teve o clique perdido e nunca abriu a inscrição não deixa outro
        sinal. Cada passo perdido conta como se fosse uma jornada, que é o pior caso.
        """
        perdidos = self.perdas.quantas
        return perdidos > (1 - COBERTURA_MINIMA) * (self.iniciadas + perdidos)

    def so_as_vigentes(self):
        """Os mesmos números, como se quem cancelou e não refez não tivesse passado por aqui."""
        return replace(self, chegaram=self.chegaram_vigentes, medidas=self.medidas_vigentes)

    @property
    def nao_avancaram(self):
        return tuple(a - b for a, b in zip(self.chegaram, self.chegaram[1:], strict=False))


def numeros(edital_id) -> Numeros:
    """Tudo de um Edital, no mesmo número de consultas qualquer que seja o volume."""
    inscricoes = das_inscricoes([edital_id])
    jornadas = [j for j in juntar([edital_id], inscricoes)[edital_id] if j.etapa != VOLTA]
    jornadas += [
        Jornada(str(perfil), etapa, comeco, dispensada, abrir, enviar)
        for perfil, etapa, comeco, dispensada, abrir, enviar in JornadaDeInscricao.objects.filter(
            edital_id=edital_id, fechada=True
        ).values_list(
            "perfil_id",
            "etapa",
            "comeco",
            "ja_identificada",
            "minutos_ate_abrir",
            "minutos_ate_enviar",
        )
    ]
    pararam = [jornada for jornada in jornadas if not jornada.abriu]
    medidas = [jornada for jornada in jornadas if jornada.abriu]
    com_envio = [jornada for jornada in medidas if jornada.minutos_ate_enviar is not None]
    pares = list(inscricoes.values())
    enviados = [par for par in pares if par.enviada_em]

    ativas = sum(par.ativa for par in pares)
    vigentes = sum(par.vigente for par in pares)
    antes_de_abrir = Counter(jornada.etapa for jornada in pararam)

    por_perfil = defaultdict(lambda: [0, 0])
    for jornada in pararam:
        por_perfil[jornada.perfil_id][0] += 1
    for (_, _, perfil), par in inscricoes.items():
        # Nem com zero: a linha de uma vaga em que só houve cancelada diria que houve.
        if par.vigente:
            por_perfil[perfil][0] += 1
            por_perfil[perfil][1] += par.ativa

    por_comeco = {}
    for comeco in ("", *Comeco.values):
        delas = [jornada for jornada in jornadas if jornada.comeco == comeco]
        por_comeco[comeco] = Grupo(
            len(delas),
            sum(jornada.etapa == Etapa.ENVIO for jornada in delas),
            tuple(j.minutos_ate_enviar for j in delas if j.minutos_ate_enviar is not None),
        )
    return Numeros(
        chegaram=_ate_cada_etapa(antes_de_abrir, len(pares), len(enviados)),
        chegaram_vigentes=_ate_cada_etapa(antes_de_abrir, vigentes, ativas),
        dispensadas=tuple(sum(_dispensou(j, etapa) for j in jornadas) for etapa in Etapa),
        por_perfil={perfil: Grupo(*dela) for perfil, dela in por_perfil.items()},
        por_comeco=por_comeco,
        perdas=_perdas(edital_id),
        canceladas=sum(par.canceladas > 0 for par in pares),
        # Cancelar e enviar de novo: mais envios do que cancelamentos, tendo havido um.
        refeitas=sum(par.canceladas > 0 and par.envios > 1 for par in pares),
        ativas=ativas,
        medidas=len(medidas),
        medidas_vigentes=min(vigentes, sum(jornada.vigente for jornada in medidas)),
        minutos_ate_abrir=tuple(j.minutos_ate_abrir for j in com_envio),
        minutos_de_preenchimento=tuple(
            minutos_ate(par.aberta_em, par.enviada_em, um_a_um=True) for par in enviados
        ),
        minutos_ate_enviar=tuple(j.minutos_ate_enviar for j in com_envio),
    )


def _ate_cada_etapa(antes_de_abrir, abriram, enviaram):
    ficaram = {
        **antes_de_abrir,
        Etapa.INSCRICAO: abriram - enviaram,
        Etapa.ENVIO: enviaram,
    }
    return tuple(sum(ficaram.get(e, 0) for e in Etapa if e >= etapa) for etapa in Etapa)


def _perdas(edital_id):
    return Perdas(
        **PassoPerdido.objects.filter(edital_id=edital_id).aggregate(
            quantas=Count("pk"), de=Min("ocorrido_em"), ate=Max("ocorrido_em")
        )
    )


def _dispensou(jornada, etapa):
    if etapa in (Etapa.EMAIL, Etapa.CODIGO):
        return jornada.ja_identificada
    return etapa == Etapa.CADASTRO and jornada.comeco == Comeco.COMPLETO


def retomadas(edital_id):
    """`(pararam e voltaram, dessas as que enviaram)`, pela trilha e só somadas (266, D-004).

    Conta a inscrição em que se passou `PAUSA` sem ato nenhum e depois houve outro. Quem parou e não
    voltou não tem o segundo ato, e está entre as que não enviaram.
    """
    do_edital = Inscricao.objects.filter(edital_id=edital_id)
    atos = (
        RegistroAuditoria.objects.filter(
            aggregate_type="Inscricao",
            aggregate_id__in=do_edital.values("pk"),
            operation__in=ATOS_DO_PREENCHIMENTO,
        )
        .annotate(
            anterior=Window(
                Lag("occurred_at"),
                partition_by=F("aggregate_id"),
                order_by=[F("occurred_at").asc(), F("event_id").asc()],
            )
        )
        .filter(occurred_at__gte=F("anterior") + PAUSA)
    )
    voltaram = set(atos.values_list("aggregate_id", flat=True))
    if not voltaram:
        return 0, 0
    return len(voltaram), do_edital.filter(pk__in=voltaram, status__in=ENVIADAS).count()


def houve_medicao(edital_id) -> bool:
    """Houve jornada gravada, ou tentativa de gravar: as duas dizem que a medição estava ligada."""
    return (
        JornadaDeInscricao.objects.filter(edital_id=edital_id).exists()
        or PassoPerdido.objects.filter(edital_id=edital_id).exists()
    )


def mediana(minutos):
    """O menor tempo em que pelo menos metade coube, e por isso sempre um valor que se mediu."""
    return median_low(minutos) if minutos else None


def em_ate(minutos):
    """Quantas couberam em cada uma das `FAIXAS`, cada uma somando as anteriores."""
    return tuple(sum(m <= limite for m in minutos) for limite in FAIXAS)


__all__ = [
    "Numeros",
    "das_inscricoes",
    "em_ate",
    "houve_medicao",
    "juntar",
    "mediana",
    "minutos_ate",
    "numeros",
    "retomadas",
]
