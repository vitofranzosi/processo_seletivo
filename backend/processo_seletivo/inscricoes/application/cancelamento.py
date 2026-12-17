"""O cancelamento da inscrição pela titular, dentro do período de inscrições (190).

**O que é cancelar aqui.** A titular desiste de uma inscrição enviada enquanto o Edital ainda recebe
inscrições — porque errou o Perfil, a modalidade, ou desistiu. A inscrição continua existindo, com
protocolo, comprovante e documentos; deixa de valer (FR-9204). O remédio para quem se arrependeu é
nova inscrição dentro do prazo, e não desfazer (FR-9204).

**Três barreiras antes do efeito, e todas do servidor** (FR-9211 a FR-9213). A tela de consequências
não altera nada; o código vem de um desafio de finalidade própria, vinculado a esta inscrição e
enviado à credencial principal; e a confirmação exige o código, a declaração de ciência e o botão.
A sessão sozinha nunca basta (D-002): uma sessão esquecida aberta num computador compartilhado não
pode custar a inscrição de ninguém.

**O código é conferido dentro da transação do ato, e a recusa dele não a desfaz.** A tentativa
precisa contar mesmo quando o código está errado — é o teto de tentativas que impede adivinhar —, e
uma exceção desfaria a reserva da tentativa junto com a transação. Por isso o código errado é um
**resultado** (`Desfecho.recusa`), devolvido com a transação confirmada, e não uma exceção. As
recusas que não gastam tentativa (fora do prazo, sem a declaração) vêm antes do código.

**A reserva de idempotência vem primeiro**, e é ela que serializa o duplo clique: a segunda
requisição espera a primeira terminar e devolve o mesmo resultado, em vez de ler "código já usado"
de um cancelamento que deu certo (FR-9214).
"""

from dataclasses import dataclass
from datetime import datetime

from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.identidade.application import desafio
from processo_seletivo.identidade.models import DesafioDeAcesso
from processo_seletivo.inscricoes.application.rascunho import _versao_vigente, ator_do_candidato
from processo_seletivo.inscricoes.application.submissao import (
    _travar_o_edital,
    _travar_o_par,
    _travar_o_processo,
)
from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
from processo_seletivo.inscricoes.domain.periodo import admite_cancelamento, periodo_de_inscricoes
from processo_seletivo.inscricoes.models import CancelamentoDaInscricao, Inscricao
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import after_commit, command_context
from processo_seletivo.shared.concurrency import compare_and_swap
from processo_seletivo.shared.idempotency import reserve

CANCELAR = "inscricao:cancelar"
FINALIDADE = DesafioDeAcesso.Finalidade.CANCELAR_INSCRICAO
Motivo = CancelamentoDaInscricao.Motivo

# Por que o cancelamento não é admitido agora. Os nomes são os da tela e os dos testes.
NAO_ENVIADA = "nao_enviada"
JA_CANCELADA = "ja_cancelada"
FORA_DO_PRAZO = "fora_do_prazo"
ATO_POSTERIOR = "ato_posterior"

# Por que a confirmação não teve efeito, sem ser erro do servidor.
SEM_CODIGO = "sem_codigo"
SEM_CIENCIA = "sem_ciencia"
CODIGO_RECUSADO = "codigo_recusado"

#: Os atos que fecham o universo de inscritos e apontam para a inscrição (FR-9202, D-014). Pela
#: relação reversa, para não importar seis apps: o nome é o `related_name` de cada chave.
ATOS_QUE_FECHAM_O_UNIVERSO = (
    "participacoes_em_sorteio",
    "publicacoes_das_inscricoes",
    "atribuicoes",
    "situacoes_divulgadas",
    "posicoes_na_ordem",
    "resultados",
    "convocacoes",
    "recursos",
)


@dataclass(frozen=True)
class Admissao:
    """Se a titular pode cancelar agora, e, se não, por quê e até quando poderia."""

    admitido: bool
    motivo: str = ""
    # O fim do período de inscrições: a tela diz até quando cancelar e se inscrever de novo.
    fim: datetime | None = None


@dataclass(frozen=True)
class Desfecho:
    """O que a confirmação produziu: a inscrição cancelada, ou a recusa que não é erro."""

    inscricao: Inscricao
    recusa: str = ""

    @property
    def cancelada(self) -> bool:
        return not self.recusa


def alcancada_por_ato_posterior(inscricao) -> bool:
    """A inscrição já consta de ato que fecha o universo de inscritos (FR-9202).

    No período normal, nenhum desses atos existe — todos recusam com as inscrições abertas. Só uma
    Retificação que reabra o período depois deles torna isto verdadeiro, e cancelar ali deixaria
    uma relação congelada ou uma atribuição apontando para inscrição que não vale.
    """
    return any(getattr(inscricao, nome).exists() for nome in ATOS_QUE_FECHAM_O_UNIVERSO)


def admissao(inscricao, *, agora, conteudo=None) -> Admissao:
    """A pergunta inteira, para a tela e para o comando — a mesma regra nos dois (FR-9200).

    A tela pergunta para decidir se oferece o caminho; o comando pergunta de novo sob trava, porque
    entre uma e outra pode ter acabado o prazo (FR-9201).
    """
    if conteudo is None:
        conteudo = _versao_vigente(inscricao.edital_id).content
    periodo = periodo_de_inscricoes(
        conteudo, agora, suspensao=suspensao_aberta(inscricao.edital_id)
    )
    fim = periodo.fim
    if inscricao.status == Inscricao.Status.RASCUNHO:
        return Admissao(False, NAO_ENVIADA, fim)
    if inscricao.status == Inscricao.Status.CANCELADA:
        return Admissao(False, JA_CANCELADA, fim)
    # **Não é mais a régua do envio** (194, `Q-SUS-6`, FR-9634): com as inscrições suspensas a
    # titular ainda pode desistir. Fora disso, a janela é a de sempre.
    if not admite_cancelamento(status=inscricao.edital.status, periodo=periodo):
        return Admissao(False, FORA_DO_PRAZO, fim)
    if alcancada_por_ato_posterior(inscricao):
        return Admissao(False, ATO_POSTERIOR, fim)
    return Admissao(True, "", fim)


def recusar(admitida: Admissao):
    """A recusa legível do que `admissao` negou — com o prazo, quando é o prazo (UX-1152)."""
    if admitida.motivo == FORA_DO_PRAZO:
        quando = (
            f" O prazo terminou em {timezone.localtime(admitida.fim):%d/%m/%Y às %Hh%M}."
            if admitida.fim
            else ""
        )
        raise DomainError(
            "registration_closed",
            "O cancelamento só é possível enquanto as inscrições estão abertas." + quando,
            409,
        )
    if admitida.motivo == ATO_POSTERIOR:
        raise DomainError(
            "cancellation_after_closing_act",
            "Esta inscrição já consta de um ato da seleção e não pode mais ser cancelada.",
            409,
        )
    if admitida.motivo == NAO_ENVIADA:
        raise DomainError("not_submitted", "Só uma inscrição enviada pode ser cancelada.", 409)
    raise DomainError("already_cancelled", "Esta inscrição já foi cancelada.", 409)


def principal_da_conta(registro):
    """A credencial principal: é para ela que o código vai (D-010)."""
    return registro.credenciais.filter(principal=True).first()


def pedir_codigo(*, registro, inscricao, origem="") -> desafio.Recibo:
    """Gera e envia o código de cancelamento desta inscrição para a credencial principal.

    A admissão é conferida antes: não se manda código para cancelar o que não pode ser cancelado.
    Os limites são os do desafio de acesso — espera entre envios, teto por endereço e por origem —,
    e o recibo diz qual vale quando nenhum código saiu (FR-9212).
    """
    from processo_seletivo.identidade.application.mensagem import enviar_codigo

    admitida = admissao(inscricao, agora=timezone.now())
    if not admitida.admitido:
        recusar(admitida)
    principal = principal_da_conta(registro)
    if principal is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    recibo, codigo = desafio.solicitar(
        email_canonico=principal.email_canonico,
        finalidade=FINALIDADE,
        origem=origem,
        alvo=inscricao.pk,
    )
    enviar_codigo(para=principal.email_como_informado, codigo=codigo, finalidade=FINALIDADE)
    return recibo


def _travada(inscricao):
    """A Inscrição relida sob trava exclusiva, como o envio faz com o rascunho (FR-9215)."""
    return (
        Inscricao.objects.select_for_update(of=("self",))
        .select_related("edital")
        .get(pk=inscricao.pk)
    )


def cancelar(
    *,
    identidade,
    registro,
    inscricao,
    codigo,
    ciente,
    motivo="",
    idempotency_key,
    correlation_id="",
    ao_concluir=None,
) -> Desfecho:
    """Confere tudo de novo, sob trava, e cancela — ou devolve a recusa que não é erro.

    `identidade` é o contrato da sessão (o `subject` decide a titularidade); `registro`, a
    identidade persistida, de onde sai a credencial principal que recebeu o código. `ao_concluir`
    recebe a inscrição cancelada **depois do commit** — é onde o portal põe o aviso por e-mail, que
    não pode desfazer o ato se falhar (FR-9218).
    """
    if inscricao.identity_subject != identidade.subject:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    motivo = motivo or Motivo.NAO_INFORMADO
    if motivo not in Motivo.values:
        raise DomainError("invalid_reason", "Motivo inválido.", 422)
    ator = ator_do_candidato(identidade, inscricao.edital)
    with command_context() as agora:
        idem = reserve(
            actor=ator,
            operation=f"{CANCELAR}:{inscricao.pk}",
            key=idempotency_key,
            payload={},
        )
        if idem.result_id:
            return Desfecho(Inscricao.objects.select_related("edital").get(pk=idem.result_id))
        # As travas do envio, na mesma ordem (FR-9215): o Processo compartilhado, o par
        # candidato–Edital, que serializa com o envio de outra inscrição no limite do teto, e o
        # Edital, que impede uma Retificação de mudar a versão entre a leitura e o ato.
        _travar_o_processo(inscricao)
        _travar_o_par(inscricao)
        _travar_o_edital(inscricao)
        versao = _versao_vigente(inscricao.edital_id)
        travada = _travada(inscricao)
        if travada.status == Inscricao.Status.CANCELADA:
            # Outra requisição, com outra chave, chegou antes: o que a titular queria já aconteceu,
            # e a resposta é a confirmação registrada (FR-9229), sem ato novo.
            return Desfecho(travada)
        admitida = admissao(travada, agora=agora, conteudo=versao.content)
        if not admitida.admitido:
            recusar(admitida)
        # As faltas que não gastam tentativa vêm antes do código: quem esqueceu a caixa não perde
        # uma das cinco chances.
        if not ciente:
            return Desfecho(travada, recusa=SEM_CIENCIA)
        if not (codigo or "").strip():
            return Desfecho(travada, recusa=SEM_CODIGO)
        principal = principal_da_conta(registro)
        autorizado = (
            desafio.validar(
                email_canonico=principal.email_canonico,
                finalidade=FINALIDADE,
                codigo=codigo,
                alvo=travada.pk,
            )
            if principal is not None
            else None
        )
        if autorizado is None:
            # A transação continua e confirma: a tentativa reservada por `validar` precisa ficar.
            return Desfecho(travada, recusa=CODIGO_RECUSADO)
        # O ato antes da transição: o gatilho da Inscrição só a admite se o ato existir.
        CancelamentoDaInscricao.objects.create(
            inscricao=travada,
            identity_subject=travada.identity_subject,
            cancelada_em=agora,
            versao_vigente=versao,
            motivo=motivo,
            desafio_id=autorizado.pk,
        )
        compare_and_swap(
            Inscricao.objects,
            pk=travada.pk,
            expected_revision=travada.revision,
            status=Inscricao.Status.CANCELADA,
        )
        travada.refresh_from_db()
        record_event(
            actor=ator,
            permission=CANCELAR,
            operation="CANCELAR",
            aggregate=travada,
            now=agora,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
            previous_state=Inscricao.Status.SUBMETIDA,
            # Edital, versão, Perfil e motivo; sem CPF e sem nome (FR-9207; 010, FR-078).
            reason=(
                f"edital {travada.edital_id} versao {versao.pk} perfil {travada.profile_id} "
                f"motivo {motivo}"
            ),
        )
        # O caso de CPF coincidente que a inscrição integrava muda de universo (FR-9226).
        from processo_seletivo.coincidencias.application.casos import atualizar_apos_cancelamento

        atualizar_apos_cancelamento(inscricao=travada, agora=agora)
        idem.result_id = travada.pk
        idem.result_type = "Inscricao"
        idem.response_status = 200
        idem.save()
        if ao_concluir is not None:
            cancelada = travada
            after_commit(lambda: ao_concluir(cancelada))
        return Desfecho(travada)
