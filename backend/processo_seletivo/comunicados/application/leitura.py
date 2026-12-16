"""As leituras dos comunicados: o seletor público único e as da gestão (contracts/atos.md, T-019).

**Uma leitura pública só** (T-019): a lista da página da seleção, a página do comunicado e a rota do
PDF passam por `publicos_do_edital`. Se a G-2 aprovar a restrição da disponibilidade pública, o ato
novo entra aqui, num lugar só, e as três superfícies seguem — sem isto, a restrição teria de ser
lembrada em três views.

**A situação vem na mesma consulta**, pela junção à esquerda com o ato que torna o comunicado sem
efeito (a FK reversa é única): nenhuma consulta por item, e o orçamento da página fica constante.
"""

import json
from dataclasses import dataclass

from django.db.models import Count, F, Window

from processo_seletivo.comunicados.domain import situacao as dominio_da_situacao
from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado

_SEM_EFEITO = "atos_que_o_tornam_sem_efeito"
COLUNAS = (
    "id",
    "edital_id",
    "numero",
    "titulo",
    "publicado_em",
    "signatario_nome",
    "signatario_cargo",
    "so_sem_efeito",
    "processo_encerrado",
    "torna_sem_efeito_id",
    "documento_hash",
)


@dataclass(frozen=True)
class ComunicadoPublico:
    """O que a lista e a página leem — sem os bytes do documento, e sem quem publicou (FR-9465)."""

    id: object
    edital_id: object
    numero: int
    titulo: str
    publicado_em: object
    signatario_nome: str
    signatario_cargo: str
    so_sem_efeito: bool
    processo_encerrado: bool
    torna_sem_efeito_numero: int | None
    documento_hash: str
    situacao: dominio_da_situacao.Situacao

    @property
    def autoridade(self):
        """ "Fulana de Tal, Diretora-Geral do Cefor" — o cargo sozinho quando não há nome."""
        if self.signatario_nome:
            return f"{self.signatario_nome}, {self.signatario_cargo}"
        return self.signatario_cargo

    @property
    def sem_efeito(self):
        return self.situacao.sem_efeito

    @property
    def pode_ser_alvo(self):
        """Pode ser tornado sem efeito: ainda vale, e não é só de sem efeito (FR-9446)."""
        return not self.sem_efeito and not self.so_sem_efeito


def _consulta(edital_id):
    return (
        Comunicado.objects.filter(edital_id=edital_id)
        .annotate(
            _se_numero=F(f"{_SEM_EFEITO}__numero"),
            _se_em=F(f"{_SEM_EFEITO}__publicado_em"),
            _se_motivo=F(f"{_SEM_EFEITO}__motivo_do_sem_efeito"),
            _alvo_numero=F("torna_sem_efeito__numero"),
        )
        .order_by("-numero")
    )


def _linha(valores):
    return ComunicadoPublico(
        id=valores["id"],
        edital_id=valores["edital_id"],
        numero=valores["numero"],
        titulo=valores["titulo"],
        publicado_em=valores["publicado_em"],
        signatario_nome=valores["signatario_nome"],
        signatario_cargo=valores["signatario_cargo"],
        so_sem_efeito=valores["so_sem_efeito"],
        processo_encerrado=valores["processo_encerrado"],
        torna_sem_efeito_numero=valores["_alvo_numero"],
        documento_hash=valores["documento_hash"],
        situacao=dominio_da_situacao.da_linha(
            valores["_se_numero"], valores["_se_em"], valores["_se_motivo"]
        ),
    )


def _valores(consulta, *extras):
    return consulta.values(*COLUNAS, "_se_numero", "_se_em", "_se_motivo", "_alvo_numero", *extras)


def publicos_do_edital(edital_id):
    """**A** leitura pública: todos os publicados do Edital, do mais novo ao mais antigo.

    Uma consulta, constante no número de comunicados. Os sem efeito continuam na lista, no mesmo
    lugar e com o mesmo endereço (FR-9447).
    """
    return [_linha(valores) for valores in _valores(_consulta(edital_id))]


def publico(edital_id, numero):
    """Um comunicado publicado, pelo número, com o conteúdo público — ou `None`.

    Pelo mesmo seletor: o identificador de rascunho não é número, e nunca chega aqui (FR-9416).
    """
    try:
        numero = int(numero)
    except (TypeError, ValueError):
        return None
    valores = _valores(_consulta(edital_id).filter(numero=numero)).first()
    if valores is None:
        return None
    conteudo = (
        Comunicado.objects.filter(pk=valores["id"])
        .values_list("conteudo_publico", flat=True)
        .first()
    )
    return _linha(valores), json.loads(bytes(conteudo))


def documento_publico(edital_id, numero):
    """`(bytes, resumo, número)` do documento gravado, ou `None` — nunca recomposto (FR-9471)."""
    try:
        numero = int(numero)
    except (TypeError, ValueError):
        return None
    # Pelo mesmo seletor da lista e da página (T-019): uma restrição futura da disponibilidade
    # pública (G-2) entra em `_consulta`, e o PDF a segue sem que alguém precise lembrá-lo.
    linha = (
        _consulta(edital_id)
        .filter(numero=numero)
        .values_list("documento", "documento_hash", "numero")
        .first()
    )
    if linha is None:
        return None
    return bytes(linha[0]), linha[1], linha[2]


def rascunhos_abertos(edital_id):
    """Os rascunhos em escrita do Edital, o mais recente primeiro (FR-9467).

    Com o alvo junto: a lista diz o número do comunicado que cada substituto torna sem efeito, e
    sem a junção seria uma consulta por rascunho.
    """
    return list(
        RascunhoDeComunicado.objects.select_related("alvo")
        .filter(
            edital_id=edital_id,
            situacao=RascunhoDeComunicado.Situacao.RASCUNHO,
            publicado_como__isnull=True,
        )
        .order_by("-alterado_em", "-id")
    )


@dataclass(frozen=True)
class NoCentro:
    """O bloco do cartão "Documentos publicados" (FR-9466): três, o total e os rascunhos."""

    recentes: list
    total: int
    rascunhos: int | None


def do_centro(edital_id, *, ve_rascunhos):
    """Os três mais recentes e o total numa consulta; a contagem dos rascunhos em outra (T-023).

    O cartão não cresce com o número de comunicados: sempre três, e o total no link.
    """
    linhas = list(_valores(_consulta(edital_id).annotate(_total=Window(Count("id"))), "_total")[:3])
    total = linhas[0]["_total"] if linhas else 0
    rascunhos = (
        RascunhoDeComunicado.objects.filter(
            edital_id=edital_id,
            situacao=RascunhoDeComunicado.Situacao.RASCUNHO,
            publicado_como__isnull=True,
        ).count()
        if ve_rascunhos
        else None
    )
    return NoCentro(recentes=[_linha(v) for v in linhas], total=total, rascunhos=rascunhos)


def detalhe(edital_id, numero):
    """O ato inteiro para a gestão (FR-9468), sem os bytes do documento — ou `None`."""
    achado = publico(edital_id, numero)
    if achado is None:
        return None
    linha, conteudo = achado
    ato = (
        Comunicado.objects.filter(pk=linha.id)
        .only(
            "id",
            "numero",
            "publicado_por",
            "publicado_em",
            "declaracao",
            "documento_hash",
            "conteudo_publico_hash",
            "motivo_do_sem_efeito",
        )
        .first()
    )
    return linha, conteudo, ato
