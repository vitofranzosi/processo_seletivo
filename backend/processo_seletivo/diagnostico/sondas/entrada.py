"""A entrada dos candidatos, pelos pedidos de código da última hora (222, FR-12428, D-012).

Quatro números, **separados**, porque um degrau não prova o seguinte: o servidor de correio aceitar
a mensagem não quer dizer que ela chegou, e o código ter chegado não quer dizer que a pessoa
entrou. Só o último número é a evidência de que candidatos estão conseguindo entrar.

A janela é de uma hora porque é o que a limpeza deixa: o pedido encerrado é apagado depois disso.
"""

from processo_seletivo.diagnostico.domain import tolerancias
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
