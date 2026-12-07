"""Formulários estreitos da instrução; o domínio repete todas as garantias (182)."""

from django import forms

from processo_seletivo.coincidencias.models import (
    ConclusaoDaIdentidade,
    ConsultaCadastral,
    ManifestacaoDoCaso,
)


def rotulo_da_identidade(inscricao):
    """O protocolo distingue homônimos sem expor a chave interna da identidade."""
    nome = (inscricao.nome or "Candidato").strip()
    return f"{nome} — {inscricao.protocolo}"


class ConsultaCadastralForm(forms.Form):
    resultado = forms.ChoiceField(
        label="Situação cadastral", choices=ConsultaCadastral.Resultado.choices
    )
    referencia_de_autenticidade = forms.CharField(
        label="Referência de autenticidade", max_length=255, required=False
    )
    comprovante = forms.FileField(label="Comprovante em PDF", required=False)


class ManifestacaoForm(forms.Form):
    identidade = forms.ChoiceField(label="Identidade atribuída")
    natureza = forms.ChoiceField(label="Natureza", choices=ManifestacaoDoCaso.Natureza.choices)
    recebida_em = forms.DateTimeField(
        label="Recebida em",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
    )
    resumo = forms.CharField(label="Resumo institucional", widget=forms.Textarea)

    def __init__(self, *args, identidades=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["identidade"].choices = [
            (item.identity_subject, rotulo_da_identidade(item)) for item in identidades
        ]


class ReenvioForm(forms.Form):
    aviso = forms.UUIDField(widget=forms.HiddenInput)
    chave_idempotencia = forms.CharField(max_length=128, widget=forms.HiddenInput)
    justificativa = forms.CharField(
        label="Justificativa do reenvio",
        widget=forms.Textarea(attrs={"rows": 3}),
    )


class DecisaoForm(forms.Form):
    fundamentacao = forms.CharField(label="Fundamentação", widget=forms.Textarea)
    revisao_do_caso = forms.IntegerField(widget=forms.HiddenInput, required=False)
    assinatura = forms.CharField(widget=forms.HiddenInput, required=False)
    versao_id = forms.UUIDField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, identidades=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.identidades = tuple(identidades)
        for indice, inscricao in enumerate(self.identidades):
            rotulo = rotulo_da_identidade(inscricao)
            self.fields[f"grupo_{indice}"] = forms.IntegerField(
                label=f"Grupo de pessoa — {rotulo}", min_value=1
            )
            self.fields[f"situacao_{indice}"] = forms.ChoiceField(
                label=f"Situação do CPF — {rotulo}",
                choices=ConclusaoDaIdentidade.SituacaoDoCpf.choices,
            )
            self.fields[f"compatibilidade_{indice}"] = forms.ChoiceField(
                label=f"Compatibilidade da identificação com o CPF — {rotulo}",
                choices=ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao.choices,
            )
            self.fields[f"observacao_{indice}"] = forms.CharField(
                label=f"Observação — {rotulo}",
                required=False,
            )

    def conclusoes(self):
        return {
            inscricao.identity_subject: {
                "grupo_de_pessoa": self.cleaned_data[f"grupo_{indice}"],
                "situacao_do_cpf": self.cleaned_data[f"situacao_{indice}"],
                "compatibilidade_da_identificacao": self.cleaned_data[f"compatibilidade_{indice}"],
                "observacao": self.cleaned_data[f"observacao_{indice}"],
            }
            for indice, inscricao in enumerate(self.identidades)
        }
