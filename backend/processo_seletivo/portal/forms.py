from django import forms

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao


class EvidenciaDeIdentificacaoForm(forms.Form):
    tipo = forms.ChoiceField(
        label="Tipo do documento",
        choices=EvidenciaDeIdentificacao.Tipo.choices,
    )
    arquivo = forms.FileField(
        label="Arquivo em PDF",
        widget=forms.ClearableFileInput(attrs={"accept": "application/pdf,.pdf"}),
    )
