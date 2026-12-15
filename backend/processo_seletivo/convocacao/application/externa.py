"""A chamada feita fora do sistema antes da `184`, levada a ele depois (184, FR-8624, T-010).

**Pela mesma `convocar`, e nenhuma verificação desligada.** Ordem vigente, apuração emitida e não
obsoleta, déficit, espécie derivada da posição, a mesma pessoa sem chamada aberta no recorte, a
idempotência pela chave: a chamada de dois meses atrás passa pelas mesmas recusas que a de hoje. O
que muda vem **depois** de ela passar, na mesma transação, pelo gancho que a `159` criou:

- o **registro complementar** guarda a data do ato ou da publicação original e o documento que a
  prova, separados do instante do registro (`Convocacao.criado_em`) e do responsável (o ator);
- a **comunicação** é gravada com `enviado_em` igual à data original — é de lá que o prazo correu —
  e com o documento como referência. **Nada é enviado a ninguém**: o candidato já foi chamado, fora;
- e a pessoa com chamada pendente ou atendida **noutro** recorte do Perfil é recusada. A convocação
  comum não confere isso, e a história é justamente onde a mesma pessoa pode ter sido chamada por
  duas listas sem que ninguém notasse (CA-06).
"""

from django.utils import timezone

from processo_seletivo.convocacao.application.comunicar import (
    FORMA_POR_PUBLICACAO,
    forma_declarada,
)
from processo_seletivo.convocacao.application.convocar import convocar
from processo_seletivo.convocacao.application.selectors import chamadas_do_perfil
from processo_seletivo.convocacao.models import ComunicacaoEmitida, RegistroDeChamadaExterna
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError

DOCUMENTO_OBRIGATORIO = "documento_obrigatorio"
DATA_DO_ATO_OBRIGATORIA = "data_do_ato_obrigatoria"
ATO_NO_FUTURO = "ato_no_futuro"
ATO_ANTES_DA_PUBLICACAO = "ato_antes_da_publicacao"
VENCIMENTO_ANTERIOR_AO_ATO = "vencimento_anterior_ao_ato"
CHAMADA_EM_OUTRO_RECORTE = "chamada_em_outro_recorte"


def conferir_campos(*, ato_em, documento, vencimento, edital, agora=None):
    """As recusas dos três dados que só a chamada externa tem, antes de abrir a transação."""
    agora = agora or timezone.now()
    if ato_em is None:
        raise DomainError(
            DATA_DO_ATO_OBRIGATORIA,
            "Diga em que data a chamada foi feita ou publicada fora do sistema.",
            422,
            campo="ato_em",
        )
    if not (documento or "").strip():
        raise DomainError(
            DOCUMENTO_OBRIGATORIO,
            "Diga onde a chamada foi publicada ou qual documento a registra: o endereço, o número "
            "do processo, a página.",
            422,
            campo="documento",
        )
    if ato_em > agora:
        raise DomainError(
            ATO_NO_FUTURO,
            "A data do ato original não pode ser depois do registro: a chamada externa é fato "
            "passado.",
            422,
            campo="ato_em",
        )
    primeira = (
        VersaoConsolidada.objects.filter(edital=edital).order_by("valid_from").first()
        if edital is not None
        else None
    )
    if primeira is not None and ato_em < primeira.valid_from:
        raise DomainError(
            ATO_ANTES_DA_PUBLICACAO,
            "A data do ato é anterior à publicação do Edital: nenhuma chamada dele pode ter "
            "acontecido antes.",
            422,
            campo="ato_em",
        )
    if vencimento is not None and vencimento < ato_em:
        raise DomainError(
            VENCIMENTO_ANTERIOR_AO_ATO,
            "O vencimento não pode ser anterior à data do ato.",
            422,
            campo="vencimento",
        )


def registrar_chamada_externa(
    *,
    actor,
    processo_id,
    edital_id,
    perfil_id,
    marco_id,
    inscricao_id,
    fundamento,
    ato_em,
    documento,
    idempotency_key,
    correlation_id,
    lista_id=None,
    vencimento=None,
):
    """Registra a chamada externa: convocação, registro complementar e comunicação, num ato só.

    **Autorizar antes de conferir** (Princípio III): a conferência lê a data de publicação do
    Edital, e respondê-la a quem não tem base na comissão revelaria que o Edital existe e quando foi
    publicado. A mesma regra de `comunicar`. E o Edital é procurado **dentro do Processo** pedido.
    """
    from processo_seletivo.comissoes.application import exigir_base_de_comissao
    from processo_seletivo.processos.models import Edital

    exigir_base_de_comissao(actor=actor, processo_id=processo_id)
    documento = (documento or "").strip()
    conferir_campos(
        ato_em=ato_em,
        documento=documento,
        vencimento=vencimento,
        edital=Edital.objects.filter(id=edital_id, processo_id=processo_id).first(),
    )

    def ao_gravar(ctx, convocacao):
        recorte = str(convocacao.lista_id or "")
        outras = [
            (outro, estado)
            for outro, estado in chamadas_do_perfil(
                edital=convocacao.edital,
                perfil_id=convocacao.perfil_id,
                marco_id=convocacao.marco_id,
            ).get(str(convocacao.inscricao_id), [])
            if outro != recorte
        ]
        if outras:
            # Recusar desfaz a convocação: o gancho roda na transação dela (159, D-004).
            raise DomainError(
                CHAMADA_EM_OUTRO_RECORTE,
                "Esta pessoa já tem chamada "
                + ("pendente" if outras[0][1] == "pendente" else "atendida")
                + " noutro recorte deste Perfil. Uma pessoa não é chamada duas vezes pela mesma "
                "vaga; registre antes o desfecho da outra chamada, se for o caso.",
                409,
            )
        registro = RegistroDeChamadaExterna.objects.create(
            convocacao=convocacao,
            ato_em=ato_em,
            documento=documento,
            registrado_por=str(getattr(actor, "subject", actor)),
            registrado_em=ctx.now,
        )
        forma = forma_declarada(convocacao) or FORMA_POR_PUBLICACAO
        ComunicacaoEmitida.objects.create(
            convocacao=convocacao,
            forma=forma,
            destinatario="",
            # Só na publicação, como em `comunicar`: fora dela o documento mora no registro
            # complementar, e a comunicação não afirma uma publicação que a forma não tem.
            referencia_da_publicacao=documento if forma == FORMA_POR_PUBLICACAO else "",
            enviado_em=ato_em,
            resultado="ENVIADA",
        )
        return {
            "registro": str(registro.id),
            "atoEm": ato_em.isoformat(),
            "documento": documento,
            "registradoEm": ctx.now.isoformat(),
        }

    declarado = convocar(
        actor=actor,
        processo_id=processo_id,
        edital_id=edital_id,
        perfil_id=perfil_id,
        marco_id=marco_id,
        inscricao_id=inscricao_id,
        fundamento=fundamento,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
        lista_id=lista_id,
        vencimento=vencimento,
        # A validade confere a data do ato externo, e não a do registro (187, FR-8922): a chamada
        # praticada durante a validade é história, e entra mesmo registrada depois.
        instante_do_provimento=ato_em,
        razao_adicional=(
            f"Chamada feita fora do sistema em {ato_em:%d/%m/%Y}, registrada depois. "
            f"Documento: {documento}."
        ),
        ao_gravar=ao_gravar,
        marca_do_pedido={"externa": ato_em.isoformat(), "documento": documento},
    )
    declarado = dict(declarado)
    declarado["externa"] = declarado.pop("publicacao", None)
    return declarado


__all__ = ["conferir_campos", "registrar_chamada_externa"]
