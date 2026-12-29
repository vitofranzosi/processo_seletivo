from rest_framework import serializers

from processo_seletivo.processos.models import Edital, ProcessoSeletivo


class CreateEditalSerializer(serializers.Serializer):
    number = serializers.CharField(min_length=1, max_length=50)
    year = serializers.IntegerField(min_value=2000, max_value=9999)
    title = serializers.CharField(min_length=1, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    # O contato (238). A forma do endereço e do número quem confere é o domínio, que recusa com a
    # mesma frase da tela; aqui só se exige que o e-mail venha.
    contactEmail = serializers.CharField(max_length=254)
    contactPhone = serializers.CharField(required=False, allow_blank=True, max_length=40)
    contactPhoneIsWhatsapp = serializers.BooleanField(required=False)
    contactHours = serializers.CharField(required=False, allow_blank=True, max_length=150)


class CreateProcessSerializer(serializers.Serializer):
    institutionalCode = serializers.CharField(min_length=1, max_length=100)
    title = serializers.CharField(min_length=1, max_length=255)
    firstEdital = CreateEditalSerializer()


class AdministrativeActSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=1)


class ProcessoResponseSerializer(serializers.ModelSerializer):
    institutionalCode = serializers.CharField(source="institutional_code")

    class Meta:
        model = ProcessoSeletivo
        fields = ["id", "institutionalCode", "status", "revision"]


class EditalResponseSerializer(serializers.ModelSerializer):
    processoId = serializers.UUIDField(source="processo_id")

    class Meta:
        model = Edital
        fields = ["id", "processoId", "status", "revision"]

    def to_representation(self, instance):
        """FR-019/FR-020: avisos e informações acompanham a resposta da submissão."""
        data = super().to_representation(instance)
        findings = getattr(instance, "validation_findings", None)
        if findings is not None:
            data["validationFindings"] = [
                {
                    "severity": str(item.severity),
                    "code": item.code,
                    "message": item.message,
                    **({"path": item.path} if item.path else {}),
                }
                for item in findings
            ]
        return data
