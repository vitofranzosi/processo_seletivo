import inspect

from processo_seletivo.classificacao.application import calculo
from processo_seletivo.recursos.application import interpor


def test_classificacao_e_recurso_nao_reinterpretam_cpf():
    fonte_do_calculo = inspect.getsource(calculo.calcular_ordem)
    fonte_do_recurso = inspect.getsource(interpor.interpor)

    assert "aferir_e_exigir" in fonte_do_calculo
    assert "exigir_inscricao_efetiva" in fonte_do_recurso
    assert "cpf_normalizado" not in fonte_do_calculo + fonte_do_recurso
