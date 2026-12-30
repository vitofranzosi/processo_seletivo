"""As conversas de experimento de um administrador (253).

**O motor é o da `071`, sem segunda versão** (FR-15700). O que há aqui é o que ele não tem por que
saber: de quem é a conversa, com que modelo e em que versão do Edital, o que se mediu, e quando
some.

**Toda função recebe o ator e começa por ele** (FR-15718, FR-15719). A conversa de outro
administrador, do piloto ou de um visitante é, daqui, inexistente.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone

from processo_seletivo.duvidas.application import compatibilidade
from processo_seletivo.duvidas.application.perguntar import perguntar, responder_sugestao
from processo_seletivo.duvidas.domain.estruturas_do_piloto import (
    EXPERIMENTO,
    RESPOSTA_DA_SUGESTAO,
)
from processo_seletivo.duvidas.infrastructure import inferencia
from processo_seletivo.duvidas.models import Experimento, TrocaDoExperimento, TrocaDoPiloto
from processo_seletivo.ia.application import experimento as conferidos
from processo_seletivo.ia.application.acesso import exigir
from processo_seletivo.shared.api.problems import DomainError

PRAZO = timedelta(days=30)

EDITAL_NAO_CABE = "edital_nao_cabe_no_modelo"
MODELO_INDISPONIVEL = "modelo_indisponivel"


# --- O que se pode escolher -----------------------------------------------------------------------


@dataclass(frozen=True)
class ModeloDisponivel:
    """Um modelo da lista. `chave` é o que o formulário leva; `em_uso`, o que atende agora."""

    chave: str
    servico: object
    em_uso: bool

    @property
    def nome(self):
        return self.servico.modelo

    @property
    def endereco(self):
        return self.servico.endereco

    @property
    def contexto(self):
        return self.servico.contexto


def modelos(ator) -> list[ModeloDisponivel]:
    """O que está em uso, se atende, e os outros já conferidos (FR-15707). Nenhuma chamada."""
    exigir(ator)
    disponiveis = []
    atual = inferencia.servico_atual()
    if inferencia.configuracao_do_servico()["completa"]:
        disponiveis.append(ModeloDisponivel("em-uso", atual, True))
    disponiveis += [
        ModeloDisponivel(str(item.conferencia.pk), inferencia.Institucional(item), False)
        for item in conferidos.conferidos()
    ]
    return disponiveis


def _modelo(ator, chave) -> ModeloDisponivel:
    achado = next((item for item in modelos(ator) if item.chave == chave), None)
    if achado is None:
        raise DomainError(
            MODELO_INDISPONIVEL,
            "Este modelo não está mais disponível. Confira-o de novo na página do assistente.",
            409,
        )
    return achado


def editais():
    """Os Editais publicados, do mais recente para o mais antigo (FR-15703)."""
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import publicados

    return publicados(Edital.objects.all()).order_by("-year", "-number", "id")


def _edital(edital_id):
    edital = editais().filter(pk=edital_id).first()
    if edital is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return edital


@dataclass(frozen=True)
class VersaoDoEdital:
    """Um período em que um conteúdo do Edital valeu. `instante` vazio é a vigente."""

    chave: str
    inicio: object
    fim: object
    instante: object


def versoes(edital_id) -> list[VersaoDoEdital]:
    """As versões que já vigoraram, da vigente para a original (FR-15703, FR-15704)."""
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    agora = timezone.now()
    inicios = list(
        VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__lte=agora)
        .order_by("valid_from")
        .values_list("valid_from", flat=True)
        .distinct()
    )
    achadas = []
    for posicao, inicio in enumerate(inicios):
        ultima = posicao == len(inicios) - 1
        fim = None if ultima else inicios[posicao + 1]
        achadas.append(
            VersaoDoEdital(
                chave="vigente" if ultima else inicio.isoformat(),
                inicio=inicio,
                fim=fim,
                # O último instante em que valeu: é quando todo ato daquele período já existia.
                instante=None if ultima else max(inicio, fim - timedelta(seconds=1)),
            )
        )
    return achadas[::-1]


def _versao(edital_id, chave) -> VersaoDoEdital:
    achada = next((item for item in versoes(edital_id) if item.chave == chave), None)
    if achada is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return achada


@dataclass(frozen=True)
class Escolha:
    """O que a página mostra antes de começar: se cabe, e em quem mais caberia (FR-15725)."""

    edital: object
    versao: VersaoDoEdital
    modelo: ModeloDisponivel
    cabimento: object
    alternativas: list


def escolher(ator, *, edital_id, versao, modelo) -> Escolha:
    exigir(ator)
    edital, escolhida, disponivel = (
        _edital(edital_id),
        _versao(edital_id, versao),
        _modelo(ator, modelo),
    )
    cabimento = compatibilidade.de_um(edital.id, escolhida.instante, disponivel.servico)
    alternativas = []
    if cabimento is not None and not cabimento.cabe:
        for outro in modelos(ator):
            if outro.chave == disponivel.chave:
                continue
            dele = compatibilidade.de_um(edital.id, escolhida.instante, outro.servico)
            if dele is not None and dele.cabe:
                alternativas.append(outro)
    return Escolha(edital, escolhida, disponivel, cabimento, alternativas)


# --- A conversa
# ------------------------------------------------------------------------------------


def _criar(ator, edital_id, instante, modelo, *, repeticao=False) -> Experimento:
    return Experimento.objects.create(
        autor=ator.subject,
        edital_id=edital_id,
        instante=instante,
        endereco=modelo.endereco,
        modelo=modelo.nome,
        contexto=modelo.contexto,
        repeticao=repeticao,
        criado_em=timezone.now(),
    )


def comecar(ator, *, edital_id, versao, modelo) -> Experimento:
    """A conversa nova, se o Edital cabe no modelo."""
    escolha = escolher(ator, edital_id=edital_id, versao=versao, modelo=modelo)
    if escolha.cabimento is None or not escolha.cabimento.cabe:
        raise DomainError(
            EDITAL_NAO_CABE, "Este Edital não cabe inteiro neste modelo. Escolha outro.", 409
        )
    return _criar(ator, escolha.edital.id, escolha.versao.instante, escolha.modelo)


def recomecar(ator, experimento) -> Experimento:
    """Outra conversa com o mesmo Edital, versão e modelo."""
    return _criar(
        ator, experimento.edital_id, experimento.instante, _exigir_modelo(ator, experimento)
    )


def ler(ator, experimento_id) -> Experimento:
    """O experimento do próprio ator, ou 404 — para o de outro e para o que não existe."""
    exigir(ator)
    achado = (
        Experimento.objects.select_related("edital")
        .filter(pk=experimento_id, autor=ator.subject, criado_em__gt=timezone.now() - PRAZO)
        .first()
    )
    if achado is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return achado


def modelo_do(ator, experimento) -> ModeloDisponivel | None:
    """O modelo da conversa, se ainda se pode conversar com ele (FR-15709, D-004)."""
    return next(
        (
            item
            for item in modelos(ator)
            if (item.endereco, item.nome) == (experimento.endereco, experimento.modelo)
        ),
        None,
    )


def _exigir_modelo(ator, experimento):
    modelo = modelo_do(ator, experimento)
    if modelo is None:
        raise DomainError(
            MODELO_INDISPONIVEL,
            f"O modelo {experimento.modelo} não está mais disponível. A conversa fica só para "
            "leitura.",
            409,
        )
    return modelo


def _guardar_medidas(experimento, troca, *, raiz=None):
    """As medidas da troca, se a conversa ainda existe.

    A resposta leva até quase dois minutos, e nesse tempo a conversa pode ter sido apagada, noutra
    aba ou pela limpeza. A troca gravada depois disso não teria dono nem prazo: sai aqui.
    """
    medidas = troca.medidas
    with transaction.atomic():
        # A mesma linha que `_apagar` trava: ou a exclusão já aconteceu, ou espera e leva a troca.
        existe = Experimento.objects.select_for_update().filter(pk=experimento.pk).first()
        if existe is None:
            TrocaDoPiloto.objects.filter(pk=troca.pk).delete()
        else:
            TrocaDoExperimento.objects.create(
                troca=troca,
                raiz=raiz or troca.pk,
                segundos=medidas.segundos,
                tokens_medidos=medidas.tokens_medidos,
                tokens_lidos=medidas.tokens_lidos,
                tokens_escritos=medidas.tokens_escritos,
                instalacao=medidas.instalacao,
            )
    if existe is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return troca


def fazer_pergunta(ator, experimento, pergunta) -> TrocaDoPiloto:
    modelo = _exigir_modelo(ator, experimento)
    return _guardar_medidas(
        experimento,
        perguntar(
            edital_id=experimento.edital_id,
            conversa=experimento.pk,
            pergunta=pergunta,
            instante=experimento.instante or timezone.now(),
            origem=EXPERIMENTO,
            servico=modelo.servico,
        ),
    )


def escolher_sugestao(ator, experimento, *, codigo, perfil) -> TrocaDoPiloto:
    """A pergunta sugerida, que responde sem o modelo, como na página pública."""
    modelo = _exigir_modelo(ator, experimento)
    return _guardar_medidas(
        experimento,
        responder_sugestao(
            edital_id=experimento.edital_id,
            conversa=experimento.pk,
            codigo=codigo,
            perfil=perfil,
            instante=experimento.instante or timezone.now(),
            origem=EXPERIMENTO,
            servico=modelo.servico,
        ),
    )


def _medidas_da(experimento):
    # Só as que têm medidas: um processo morto entre as duas gravações deixa a troca sem elas, e a
    # conversa inteira não pode deixar de abrir por isso. A limpeza a leva com as outras.
    return TrocaDoPiloto.objects.filter(
        conversa=experimento.pk, origem=EXPERIMENTO, experimento__isnull=False
    ).select_related("experimento")


def trocas(experimento) -> list[TrocaDoPiloto]:
    return list(_medidas_da(experimento).order_by("ordem"))


def troca_do(experimento, ordem) -> TrocaDoPiloto:
    achada = _medidas_da(experimento).filter(ordem=ordem).first()
    if achada is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return achada


# --- Repetir em outro modelo
# ------------------------------------------------------------------------


def repetir(ator, experimento, *, ordem, modelo) -> tuple[Experimento, TrocaDoPiloto]:
    """A mesma pergunta a outro modelo, com o mesmo Edital, instante e histórico (FR-15715, D-002).

    A conversa nova nasce com cópia do que veio antes; a de origem não muda. Uma chamada, a da
    pergunta.
    """
    original = troca_do(experimento, ordem)
    outro = _modelo(ator, modelo)
    if original.estado == RESPOSTA_DA_SUGESTAO:
        raise DomainError(
            MODELO_INDISPONIVEL,
            "Esta resposta é pronta, montada sem o modelo: seria igual em qualquer um.",
            409,
        )
    cabimento = compatibilidade.de_um(experimento.edital_id, original.instante, outro.servico)
    if cabimento is None or not cabimento.cabe:
        raise DomainError(
            EDITAL_NAO_CABE, f"Este Edital não cabe inteiro no {outro.nome}. Escolha outro.", 409
        )
    with transaction.atomic():
        novo = _criar(ator, experimento.edital_id, experimento.instante, outro, repeticao=True)
        for anterior in trocas(experimento):
            if anterior.ordem >= original.ordem:
                break
            medidas = anterior.experimento
            # Chave nova e conversa nova: grava-se outra linha, e a de origem não muda.
            anterior.pk, anterior.conversa = uuid.uuid4(), novo.pk
            anterior.save(force_insert=True)
            TrocaDoExperimento.objects.create(
                troca=anterior,
                copiada=True,
                raiz=medidas.raiz,
                segundos=medidas.segundos,
                tokens_medidos=medidas.tokens_medidos,
                tokens_lidos=medidas.tokens_lidos,
                tokens_escritos=medidas.tokens_escritos,
                instalacao=medidas.instalacao,
            )
    feita = perguntar(
        edital_id=experimento.edital_id,
        conversa=novo.pk,
        pergunta=original.pergunta,
        instante=original.instante,
        origem=EXPERIMENTO,
        servico=outro.servico,
    )
    return novo, _guardar_medidas(novo, feita, raiz=original.experimento.raiz)


def em_outros_modelos(ator, troca) -> list[tuple[Experimento, TrocaDoPiloto]]:
    """A mesma pergunta nas outras conversas do ator, da mais antiga para a mais nova (FR-15717)."""
    exigir(ator)
    feitas = (
        TrocaDoPiloto.objects.filter(
            origem=EXPERIMENTO, experimento__raiz=troca.experimento.raiz, experimento__copiada=False
        )
        .exclude(pk=troca.pk)
        .select_related("experimento")
        .order_by("criada_em")
    )
    donos = {
        item.pk: item
        for item in Experimento.objects.filter(
            pk__in=[feita.conversa for feita in feitas], autor=ator.subject
        )
    }
    return [(donos[feita.conversa], feita) for feita in feitas if feita.conversa in donos]


# --- O histórico e a guarda
# -------------------------------------------------------------------------


def historico(ator):
    """As conversas do próprio ator com ao menos uma pergunta, da mais nova para a mais antiga."""
    exigir(ator)
    das_trocas = TrocaDoPiloto.objects.filter(conversa=OuterRef("pk"), origem=EXPERIMENTO)
    quantas = das_trocas.order_by().values("conversa").annotate(total=Count("pk")).values("total")
    achados = (
        Experimento.objects.filter(autor=ator.subject, criado_em__gt=timezone.now() - PRAZO)
        .select_related("edital")
        .annotate(
            pergunta_inicial=Subquery(das_trocas.order_by("ordem").values("pergunta")[:1]),
            perguntas=Subquery(quantas),
        )
        .filter(perguntas__gt=0)
        .order_by("-criado_em")
    )
    for item in achados:
        item.apaga_em = item.criado_em + PRAZO
    return achados


def _apagar(experimentos) -> int:
    with transaction.atomic():
        # Travadas antes das trocas: a pergunta que ainda espera o modelo grava depois, e vê que a
        # conversa não existe mais (`_guardar_medidas`).
        chaves = list(experimentos.select_for_update().values_list("pk", flat=True))
        TrocaDoPiloto.objects.filter(conversa__in=chaves, origem=EXPERIMENTO).delete()
        Experimento.objects.filter(pk__in=chaves).delete()
    return len(chaves)


def apagar(ator, experimento):
    _apagar(Experimento.objects.filter(pk=ler(ator, experimento.pk).pk))


def apagar_vencidos(agora=None) -> int:
    """A limpeza diária: as começadas há mais de 30 dias, com tudo o que têm (FR-15720).

    E a troca de experimento sem conversa, que um processo morto no meio da exclusão deixaria: sem
    conversa não há dono nem prazo por onde achá-la.
    """
    agora = agora or timezone.now()
    apagadas = _apagar(Experimento.objects.filter(criado_em__lte=agora - PRAZO))
    TrocaDoPiloto.objects.filter(origem=EXPERIMENTO).exclude(
        conversa__in=Experimento.objects.values("pk")
    ).delete()
    return apagadas
