"""De que Processo é o objeto que uma rota ou um comando nomeia (259).

O papel que vale só num Processo se confere contra o Processo **do objeto**, e não contra o da tela
em que a pessoa está.
"""

from django.apps import apps

#: O parâmetro com que rotas e comandos nomeiam o objeto, o modelo dele e o caminho até o Processo.
PROCESSO_DE = {
    "edital_id": ("processos.Edital", "processo_id"),
    "retificacao_id": ("publicacoes.Retificacao", "edital__processo_id"),
    "recurso_id": ("recursos.Recurso", "inscricao__edital__processo_id"),
    "aviso_id": ("avisos.Aviso", "edital__processo_id"),
}


def processo_de(parametro, valor):
    modelo, caminho = PROCESSO_DE[parametro]
    objetos = apps.get_model(modelo).objects.filter(pk=valor)
    return objetos.values_list(caminho, flat=True).first()


def processo_da_rota(kwargs):
    """O Processo do que o endereço nomeia, ou `None` na página que não é de objeto nenhum."""
    for parametro in PROCESSO_DE:
        if valor := kwargs.get(parametro):
            return processo_de(parametro, valor)
    return kwargs.get("processo_id")
