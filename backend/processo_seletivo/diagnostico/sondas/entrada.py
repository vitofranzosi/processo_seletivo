"""O correio que o candidato espera: o código de acesso e a confirmação da inscrição.

A entrada dos candidatos, pelos pedidos de código da última hora (222, FR-12428, D-012).

Quatro números, **separados**, porque um degrau não prova o seguinte: o servidor de correio aceitar
a mensagem não quer dizer que ela chegou, e o código ter chegado não quer dizer que a pessoa
entrou. Só o último número é a evidência de que candidatos estão conseguindo entrar.

A janela é de uma hora porque é o que a limpeza deixa: o pedido encerrado é apagado depois disso.
"""

from django.db.models import Count, OuterRef, Subquery
from django.db.models.fields.json import KeyTextTransform

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura


def entrada_dos_candidatos(contexto) -> Leitura:
    from processo_seletivo.identidade.models import DesafioDeAcesso

    pedidos = DesafioDeAcesso.objects.filter(
        criado_em__gt=contexto.agora - tolerancias.JANELA_DA_ENTRADA,
        finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
    ).exclude(envio=DesafioDeAcesso.Envio.DESCONHECIDO)
    total = pedidos.count()
    aceitos = pedidos.filter(envio=DesafioDeAcesso.Envio.ACEITO).count()
    nao_enviados = pedidos.filter(envio=DesafioDeAcesso.Envio.NAO_ENVIADO).count()
    concluidas = pedidos.filter(
        envio=DesafioDeAcesso.Envio.ACEITO, consumido_em__isnull=False
    ).count()
    situacao = tolerancias.da_entrada(pedidos=total, aceitos=aceitos, nao_enviados=nao_enviados)
    if total == 0:
        return Leitura(
            situacao,
            "Nenhum código de acesso pedido na última hora: ausência de tráfego não é evidência.",
        )
    return Leitura(
        situacao,
        f"Na última hora, {total} códigos pedidos: {aceitos} aceitos pelo servidor de correio, "
        f"{nao_enviados} não enviados. {concluidas} entradas concluídas. Aceito pelo servidor não "
        "é entregue, e código entregue não é entrada concluída.",
    )


def confirmacao_da_inscricao(contexto) -> Leitura:
    """As inscrições das últimas 24 horas cuja última confirmação falhou (225, FR-12706).

    A tentativa mora na trilha (181), e a tela só a mostra à própria pessoa: uma falha repetida não
    chegava a ninguém da operação. Conta a **última** tentativa de cada inscrição, porque a pessoa
    pode pedir de novo, e o que saiu na segunda não é pendência. Parte-se das inscrições, e não da
    trilha, que só tem índice por agregado.
    """
    from processo_seletivo.auditoria.models import RegistroAuditoria
    from processo_seletivo.inscricoes.application.confirmacao import ENVIADA, NAO_ENVIADA, OPERACAO
    from processo_seletivo.inscricoes.models import Inscricao

    ultima = (
        RegistroAuditoria.objects.filter(
            aggregate_type=Inscricao.__name__, aggregate_id=OuterRef("pk"), operation=OPERACAO
        )
        .order_by("-occurred_at")
        .annotate(resultado=KeyTextTransform("resultado", "detalhe"))
        .values("resultado")[:1]
    )
    por_resultado = dict(
        Inscricao.objects.filter(
            submitted_at__gt=contexto.agora - tolerancias.JANELA_DA_CONFIRMACAO
        )
        .annotate(ultimo_resultado=Subquery(ultima))
        .values("ultimo_resultado")
        .order_by()
        .annotate(total=Count("pk"))
        .values_list("ultimo_resultado", "total")
    )
    aceitas, nao_enviadas = por_resultado.get(ENVIADA, 0), por_resultado.get(NAO_ENVIADA, 0)
    total = aceitas + nao_enviadas
    if total == 0:
        return Leitura(
            nomes.NAO_SE_APLICA, "Nenhuma confirmação de inscrição tentada nas últimas 24 horas."
        )
    return Leitura(
        tolerancias.da_entrada(pedidos=total, aceitos=aceitas, nao_enviados=nao_enviadas),
        f"Nas últimas 24 horas, {total} inscrições com confirmação por e-mail: {aceitas} aceitas "
        f"pelo servidor de correio, {nao_enviadas} sem confirmação enviada. Aceita pelo servidor "
        "não é entregue.",
    )
