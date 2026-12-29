from rest_framework.response import Response
from rest_framework.views import APIView

from processo_seletivo.editais.api.serializers import EditalDraftSerializer
from processo_seletivo.editais.application.draft import replace_draft
from processo_seletivo.editais.domain import contato
from processo_seletivo.processos.api.serializers import EditalResponseSerializer
from processo_seletivo.shared.concurrency import etag, parse_if_match


class EditalDraftView(APIView):
    def put(self, request, edital_id):
        serializer = EditalDraftSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        edital = replace_draft(
            actor=request.user,
            edital_id=edital_id,
            expected_revision=parse_if_match(request.headers.get("If-Match")),
            profiles=serializer.validated_data["profiles"],
            schedule=serializer.validated_data["schedule"],
            stages=serializer.validated_data.get("stages", []),
            sections=serializer.validated_data.get("sections", []),
            document_requirements=serializer.validated_data.get("documentRequirements", []),
            # `None` quando a chave não veio, e é o que preserva o que já estava: a ausência
            # significa "este envio não fala do método comum", e não "apague-o" (030, FR-429).
            draw_method=serializer.validated_data.get("drawMethod"),
            # Pela mesma distinção: sem a chave, o lugar da publicação fica como estava (217).
            call_venue=(
                {
                    "callVenue": serializer.validated_data["callVenue"],
                    "callVenueAddress": serializer.validated_data.get("callVenueAddress"),
                }
                if "callVenue" in serializer.validated_data
                else None
            ),
            # Pela mesma distinção, o contato (238): quem fala dele, fala dele inteiro.
            contato=(
                {chave: serializer.validated_data.get(chave) for chave in contato.CHAVES}
                if any(chave in serializer.validated_data for chave in contato.CHAVES)
                else None
            ),
            correlation_id=request.correlation_id,
        )
        response = Response(EditalResponseSerializer(edital).data)
        response["ETag"] = etag(edital.revision)
        return response
