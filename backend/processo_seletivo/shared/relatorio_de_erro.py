"""O relatório de erro esconde o que a view declarou sensível, também com a depuração ligada (252).

O Django só aplica `sensitive_post_parameters` e `sensitive_variables` com `DEBUG` desligado. A
homologação roda com ele ligado e recebe credencial de verdade: a página de erro mostraria a chave
do serviço de IA, ou a senha da entrada institucional, a quem a visse na tela.
"""

from django.views.debug import SafeExceptionReporterFilter


class FiltroSempreAtivo(SafeExceptionReporterFilter):
    def is_active(self, request):
        return True
