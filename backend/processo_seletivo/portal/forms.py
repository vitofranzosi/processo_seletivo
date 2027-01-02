from django import forms

from processo_seletivo.coincidencias.models import EvidenciaDeIdentificacao


class EvidenciaDeIdentificacaoForm(forms.Form):
    tipo = forms.ChoiceField(
        label="Tipo do documento",
        choices=EvidenciaDeIdentificacao.Tipo.choices,
    )
    arquivo = forms.FileField(
        label="Arquivo em PDF",
        # As duas marcas são de `foto.js`: o campo que aceita foto, e o nome do PDF montado (287).
        widget=forms.ClearableFileInput(
            attrs={
                "accept": "application/pdf,.pdf",
                "data-arquivo": True,
                "data-documento": "Documento de identificação",
            }
        ),
    )
