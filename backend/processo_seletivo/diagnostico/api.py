"""O endereço de monitoramento: o veredito, e nada mais (222, FR-12461 a FR-12464, D-010).

É por aqui que o alerta de correio fora do ar chega à operação **sem depender do correio**: o
monitor externo, que o manual já exige, consulta este endereço e alerta pelo canal dele.

**Lê, e não executa.** Uma consulta custa a leitura de uma linha. Se a própria verificação
contínua parar, o resultado vence e a resposta passa a ser 503: o silêncio também alerta.

**Sem nome de componente.** A restrição é do proxy, como a do `/readiness`; se ela vazar, o que se
lê é uma palavra e uma idade.
"""

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from processo_seletivo.diagnostico.application import leitura
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.domain.erro import sem_mensagem
from processo_seletivo.shared.observability import logger

DE_PE = (nomes.PRONTO, nomes.PRONTO_COM_RESSALVAS)


class MonitoramentoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        try:
            veredito, idade = leitura.para_o_monitoramento()
        except Exception as erro:  # noqa: BLE001 — banco fora do ar: não há o que afirmar
            logger.error("diagnostico_monitoramento_indisponivel: %s", sem_mensagem(erro))
            veredito, idade = nomes.NAO_COMPROVADO, None
        return Response(
            {"veredito": veredito, "idade_segundos": idade},
            status=200 if veredito in DE_PE else 503,
        )
