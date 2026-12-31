"""A renúncia à vaga, do lado da pessoa: a admissão, o código e o ato (208).

**O ato é da pessoa, e o efeito na vaga é da comissão** (FR-11232). Este módulo grava a decisão de
quem foi convocado; a vaga só se libera pelo desfecho que a registra, em `registro_da_renuncia.py`.
No intervalo, quem lê `a_espera` para o que correria contra a decisão dela: envio de documentos,
convocação nova, pacote da formalização.

**As três barreiras são as do cancelamento da inscrição** (190), e do mesmo mecanismo: consequências
que não alteram nada, código de finalidade própria, e a confirmação com código, declaração e botão.

**As travas são duas, e o Edital não está entre elas** (D-013): o Processo compartilhado, que
serializa com a comissão, e a Inscrição exclusiva, que serializa duas ações da própria pessoa.
Travar Processo e Edital juntos já produziu impasse no Requerimento.
"""

from dataclasses import dataclass, field

from django.db import connection
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.convocacao.application import liberacao, selectors
from processo_seletivo.convocacao.application.documentos import raiz_da_chamada
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import renuncia as dominio
from processo_seletivo.convocacao.models import Convocacao, RenunciaAVaga
from processo_seletivo.identidade.application import confirmacao
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato
from processo_seletivo.inscricoes.application.submissao import _travar_o_processo
from processo_seletivo.inscricoes.domain.titularidade import exigir_titularidade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.publicacoes.application.atendimento import contato_vigente
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import after_commit, command_context
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.idempotency import reserve
from processo_seletivo.shared.leitura_unica import uma_vez

RENUNCIAR = "CONVOCACAO_RENUNCIAR"
FINALIDADE = DesafioDeAcesso.Finalidade.RENUNCIAR_A_VAGA


# ---------------------------------------------------------------------------
# A leitura
# ---------------------------------------------------------------------------


@uma_vez
def validas_por_inscricao(inscricao_ids):
    """A renúncia válida de cada inscrição, registrada ou não: `{inscricao_id: RenunciaAVaga}`.

    Válida é a que a comissão não tornou sem efeito. **Por conjunto e em consulta fixa**: quem
    pergunta são listas inteiras — o recorte, o lote, o pacote.
    """
    if not inscricao_ids:
        return {}
    lidas = (
        RenunciaAVaga.objects.filter(inscricao_id__in=inscricao_ids, sem_efeito__isnull=True)
        .select_related("inscricao")
        .prefetch_related("desfechos")
        .order_by("confirmada_em", "id")
    )
    return {renuncia.inscricao_id: renuncia for renuncia in lidas}


def valida(inscricao_id):
    # Pelo único valor, e não pela chave: o identificador chega como `UUID` e como texto, e procurar
    # o texto num dicionário de `UUID` responderia "não há", em silêncio.
    return next(iter(validas_por_inscricao([inscricao_id]).values()), None)


def a_espera(inscricao_ids):
    """As que ninguém registrou nem tornou sem efeito, por inscrição (FR-11234)."""
    return {
        inscricao_id: renuncia
        for inscricao_id, renuncia in validas_por_inscricao(inscricao_ids).items()
        if not renuncia.desfechos.all()
    }


def travar_e_ler_a_espera(inscricao_ids):
    """`a_espera` com as Inscrições em `FOR SHARE`, para quem vai gravar em seguida (D-015).

    Em ordem de identificador, para que duas exportações não se cruzem. Fora do PostgreSQL não há
    trava compartilhada, e o SQLite serializa a escrita inteira.
    """
    ids = sorted({str(i) for i in inscricao_ids})
    if ids and connection.vendor == "postgresql":
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT id FROM {Inscricao._meta.db_table} WHERE id = ANY(%s::uuid[]) "
                "ORDER BY id FOR SHARE",
                [ids],
            )
    return a_espera(ids)


def a_espera_no_edital(edital):
    """As do Edital inteiro, da mais antiga à mais nova — para a contagem e o encerramento."""
    return list(
        RenunciaAVaga.objects.filter(
            inscricao__edital=edital, sem_efeito__isnull=True, desfechos__isnull=True
        )
        .select_related("inscricao", "chamada")
        .order_by("confirmada_em", "id")
    )


def situacao_de(renuncia, *, processo_final):
    return dominio.situacao(
        tornada_sem_efeito=hasattr(renuncia, "sem_efeito"),
        registrada=bool(renuncia.desfechos.all()),
        processo_final=processo_final,
    )


@uma_vez
def ultima(inscricao):
    """A renúncia mais recente da inscrição, em qualquer situação, ou `None` — para o portal."""
    return (
        RenunciaAVaga.objects.filter(inscricao=inscricao)
        .select_related("sem_efeito", "versao_vigente", "chamada")
        .prefetch_related("desfechos")
        .order_by("-confirmada_em", "-id")
        .first()
    )


def historico(inscricao_ids, *, processo):
    """`[(renúncia, situação)]`, da mais antiga à mais nova, em número fixo de consultas."""
    lidas = (
        RenunciaAVaga.objects.filter(inscricao_id__in=list(inscricao_ids))
        .select_related("sem_efeito")
        .prefetch_related("desfechos")
        .order_by("confirmada_em", "id")
    )
    final = processo.status in PROCESSO_FINAL
    return [(renuncia, situacao_de(renuncia, processo_final=final)) for renuncia in lidas]


def recusar_a_espera(inscricao_ids, *, fazer="praticar este ato"):
    """Com renúncia à espera, só o registro dela ou a decisão que a torna sem efeito (FR-11234).

    Nomeia a pessoa, porque quem lê a recusa precisa saber que cartão abrir.
    """
    pendentes = a_espera(inscricao_ids)
    if not pendentes:
        return
    inscricao_id, renuncia = next(iter(pendentes.items()))
    pessoa = selectors.identidades_de([inscricao_id]).get(inscricao_id) or {}
    raise DomainError(
        nomes.RENUNCIA_AGUARDANDO_REGISTRO,
        f"{pessoa.get('nome') or 'Esta pessoa'} renunciou à vaga pelo portal em "
        f"{timezone.localtime(renuncia.confirmada_em):%d/%m/%Y}. Registre a renúncia, ou torne-a "
        f"sem efeito, antes de {fazer}.",
        409,
    )


def recusar_envio(inscricao_id):
    """Depois da renúncia confirmada, nada mais se recebe desta convocação (FR-11233)."""
    if valida(inscricao_id) is None:
        return
    raise DomainError(
        nomes.RENUNCIA_CONFIRMADA,
        "Você renunciou a esta vaga, e o envio desta convocação se encerrou. "
        "Nada foi enviado agora.",
        409,
    )


# ---------------------------------------------------------------------------
# A admissão
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Alcancada:
    """Uma convocação que a renúncia encerra, como a página a mostra."""

    convocacao: Convocacao
    desfecho: object = None

    @property
    def estado(self):
        return dominio.EM_ABERTO if self.desfecho is None else dominio.COM_INCLUSAO


@dataclass(frozen=True)
class Admissao:
    """Se a pessoa pode renunciar agora, por que não, e o que a renúncia alcançaria."""

    motivo: str = ""
    alcancadas: tuple = field(default_factory=tuple)

    @property
    def admitida(self):
        return not self.motivo

    @property
    def com_aceite(self):
        return any(a.estado == dominio.COM_INCLUSAO for a in self.alcancadas)

    @property
    def orienta(self):
        """A página troca o botão pelo atendimento (FR-11213, FR-11214)."""
        return self.motivo in dominio.ORIENTAM_AO_ATENDIMENTO

    @property
    def assinatura(self):
        """O que a pessoa viu, para o comando conferir que ainda é o que vale (FR-11226).

        O identificador basta para o prazo: a correção do vencimento é outra convocação.
        """
        return canonical_sha256(
            [
                [str(a.convocacao.id), a.estado, str(a.desfecho.id) if a.desfecho else ""]
                for a in self.alcancadas
            ]
        )


def alcancadas_visiveis(inscricao):
    """As convocações que a renúncia alcança **e que a pessoa conhece**.

    A chamada por publicação que ninguém publicou não existe para ela (125), e nomeá-la aqui a
    anunciaria antes do ato oficial. O registro da comissão a encerra do mesmo jeito.
    """
    from processo_seletivo.convocacao.application.desfechar import alcancadas_no_perfil

    todas = alcancadas_no_perfil(
        edital=inscricao.edital, perfil_id=inscricao.profile_id, inscricao_id=inscricao.pk
    )
    visiveis = selectors.visiveis_ao_candidato([convocacao for convocacao, _ in todas])
    return tuple(Alcancada(c, d) for c, d in todas if c.id in visiveis)


def admissao(inscricao, *, agora) -> Admissao:
    """A pergunta inteira, para a tela e para o comando — a mesma regra nos dois."""
    alcancadas = alcancadas_visiveis(inscricao)
    processo = ProcessoSeletivo.objects.only("status").get(editais=inscricao.edital_id)
    # O import é local: a `formalizacao` lê este módulo para deixar de fora quem renunciou.
    from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida

    # **A primeira inclusão, e não a última**: com aceite em duas listas, os dados que saíram depois
    # de qualquer um deles já estão com o setor (D-014).
    aceites = [a.desfecho.registrado_em for a in alcancadas if a.desfecho is not None]
    saiu = bool(aceites) and (
        ultima_saida(edital=inscricao.edital, inscricao_id=inscricao.pk, depois_de=min(aceites))
        is not None
    )
    return Admissao(
        motivo=dominio.motivo_da_recusa(
            ligada=liberacao.ligada(),
            estados=[a.estado for a in alcancadas],
            ha_renuncia_valida=valida(inscricao.pk) is not None,
            processo_final=processo.status in PROCESSO_FINAL,
            nascimento=inscricao.data_nascimento,
            hoje=timezone.localdate(agora),
            saiu_depois_do_aceite=saiu,
        ),
        alcancadas=alcancadas,
    )


COM_O_ATENDIMENTO = "Neste caso, a desistência é tratada diretamente com o atendimento."

#: A frase de cada recusa, sempre com o que a pessoa pode fazer (FR-11228).
FRASES = {
    dominio.DESLIGADA: "A renúncia pelo portal não está disponível. Fale com o atendimento.",
    dominio.SEM_CONVOCACAO: "Você não tem convocação a que possa renunciar nesta inscrição.",
    dominio.RENUNCIA_EXISTENTE: "Você já renunciou a esta vaga.",
    dominio.PROCESSO_ENCERRADO: "Este processo seletivo foi encerrado e não recebe mais renúncia. "
    "Em caso de dúvida, fale com o atendimento.",
    dominio.DEPOIS_DA_PASSAGEM: COM_O_ATENDIMENTO,
    dominio.MENOR_DE_IDADE: COM_O_ATENDIMENTO,
}


def recusar(admitida: Admissao):
    raise DomainError(
        nomes.RENUNCIA_NAO_ADMITIDA, f"{FRASES[admitida.motivo]} Nada foi registrado.", 409
    )


# ---------------------------------------------------------------------------
# O ato
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Desfecho:
    """O que a confirmação produziu: a renúncia, ou a recusa que não é erro."""

    renuncia: RenunciaAVaga | None = None
    recusa: str = ""


def pedir_codigo(*, conta, inscricao, origem=""):
    """O código desta renúncia, para a credencial principal. Só quando a renúncia é admitida."""
    admitida = admissao(inscricao, agora=timezone.now())
    if not admitida.admitida:
        recusar(admitida)
    return confirmacao.pedir_codigo(
        conta=conta,
        finalidade=FINALIDADE,
        alvo=inscricao.pk,
        origem=origem,
        contato=contato_vigente(inscricao.edital_id).email,
    )


def declaracao_de(inscricao, conteudo):
    """A declaração desta inscrição, pelo conteúdo publicado: a tela a mostra e o ato a grava."""
    perfil = next(
        (
            p
            for p in conteudo.get("profiles") or []
            if str(p.get("id")) == str(inscricao.profile_id)
        ),
        {},
    )
    return dominio.declaracao(
        curso=perfil.get("name") or "este curso",
        edital=f"{inscricao.edital.number}/{inscricao.edital.year}",
    )


def _rotulos_das_listas(inscricao, conteudo):
    """`[(lista, rótulo)]` do curso, na ordem do quadro e na palavra de quem concorre."""
    from processo_seletivo.editais.domain.recortes import ROTULO_DA_AMPLA, recortes_do_perfil

    # "(linha geral do quadro)" é de quem monta o Edital; quem concorre lê só o nome da lista.
    return [
        (str(lista or ""), "Ampla concorrência" if rotulo == ROTULO_DA_AMPLA else rotulo)
        for lista, rotulo in recortes_do_perfil(conteudo, perfil_id=inscricao.profile_id)
    ]


def convocacoes_para_a_leitura(inscricao, admitida, conteudo):
    """As convocações que a renúncia encerra, como a página das consequências as nomeia (FR-11221).

    `aceita_em` é a data em que a comissão registrou o aceite, e a tela diz isso: o GPS não sabe
    quando a pessoa respondeu.
    """
    rotulos = dict(_rotulos_das_listas(inscricao, conteudo))
    return [
        {
            "lista": rotulos.get(str(a.convocacao.lista_id or ""), "lista desta inscrição"),
            "chamada": a.convocacao.chamada,
            "aceita_em": a.desfecho.registrado_em if a.desfecho else None,
        }
        for a in admitida.alcancadas
    ]


def listas_da_inscricao(inscricao, conteudo, *, chamadas=None):
    """As listas do curso em que esta inscrição concorre, pelo rótulo publicado.

    A ampla e a Modalidade declarada — e a de alguma convocação, que prova a concorrência mesmo
    quando uma Retificação mexeu nas Modalidades. Dizer todas as do Perfil atribuiria à pessoa uma
    reserva que ela não pediu.

    `chamadas` são as listas das convocações, quando quem pergunta já as tem — o comprovante, que lê
    as que o ato gravou e não pode mudar com uma convocação posterior (D-017).
    """
    if chamadas is None:
        chamadas = Convocacao.objects.filter(
            inscricao=inscricao, perfil_id=inscricao.profile_id
        ).values_list("lista_id", flat=True)
    dela = {"", str(inscricao.modality_id or ""), *(str(lista or "") for lista in chamadas)}
    return [rotulo for lista, rotulo in _rotulos_das_listas(inscricao, conteudo) if lista in dela]


def renunciar(
    *,
    identidade,
    conta,
    inscricao,
    codigo,
    ciente,
    assinatura,
    idempotency_key,
    correlation_id="",
    ao_concluir=None,
) -> Desfecho:
    """Confere tudo de novo, sob trava, e grava a renúncia — ou devolve a recusa que não é erro.

    `ao_concluir` recebe a renúncia **depois do commit**: é onde o portal põe o recibo por e-mail,
    que não pode desfazer o ato se falhar (FR-11244).
    """
    exigir_titularidade(inscricao, identidade)
    ator = ator_do_candidato(identidade, inscricao.edital)
    with command_context() as agora:
        reserva = reserve(
            actor=ator,
            operation=f"{RENUNCIAR}:{inscricao.pk}",
            key=idempotency_key,
            payload={},
        )
        if reserva.result_id:
            return Desfecho(RenunciaAVaga.objects.get(pk=reserva.result_id))
        _travar_o_processo(inscricao)
        travada = (
            Inscricao.objects.select_for_update(of=("self",))
            .select_related("edital")
            .get(pk=inscricao.pk)
        )
        existente = valida(travada.pk)
        if existente is not None:
            # Outra aba, com outra chave, chegou antes: o que a pessoa queria já aconteceu.
            return Desfecho(existente)
        admitida = admissao(travada, agora=agora)
        if not admitida.admitida:
            recusar(admitida)
        if assinatura != admitida.assinatura:
            # Antes do código: não se gasta tentativa com o que a pessoa ainda não leu (FR-11226).
            raise DomainError(
                nomes.RENUNCIA_SITUACAO_MUDOU,
                "A sua situação mudou desde que você abriu esta página. Leia de novo o que "
                "acontece antes de confirmar. Nada foi registrado.",
                409,
            )
        conferencia = confirmacao.conferir(
            conta=conta, finalidade=FINALIDADE, alvo=travada.pk, codigo=codigo, ciente=ciente
        )
        if conferencia.recusa:
            # A transação continua e confirma: a tentativa reservada precisa ficar.
            return Desfecho(recusa=conferencia.recusa)
        versao = effective_version(edital_id=travada.edital_id, at=agora)
        # A que a página mostrou, se ela é uma das que se encerram; senão, a mais nova delas.
        mostrada = selectors.vigentes_por_inscricao([travada.pk]).get(travada.pk)
        if mostrada is None or mostrada.id not in {a.convocacao.id for a in admitida.alcancadas}:
            mostrada = admitida.alcancadas[-1].convocacao
        renuncia = RenunciaAVaga(
            inscricao=travada,
            chamada=raiz_da_chamada(mostrada),
            alcancadas=[
                {
                    "convocacao": str(a.convocacao.id),
                    "lista": str(a.convocacao.lista_id) if a.convocacao.lista_id else None,
                    "estado": a.estado,
                }
                for a in admitida.alcancadas
            ],
            identity_subject=travada.identity_subject,
            confirmada_em=agora,
            versao_vigente=versao,
            declaracao=declaracao_de(travada, versao.content),
            desafio_id=conferencia.autorizado.pk,
        )
        renuncia.save()
        record_event(
            actor=ator,
            # O ator do candidato não tem permissão nenhuma: a trilha diz a operação.
            permission="",
            operation=RENUNCIAR,
            aggregate=renuncia,
            now=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            reason=(
                f"Renúncia {renuncia.protocolo} da inscrição {travada.pk}, na chamada "
                f"{renuncia.chamada_id}."
            ),
            new_state="",
            new_revision=None,
        )
        reserva.result_id = renuncia.pk
        reserva.result_type = "RenunciaAVaga"
        reserva.response_status = 201
        reserva.save()
        if ao_concluir is not None:
            after_commit(lambda: ao_concluir(renuncia))
        return Desfecho(renuncia)
