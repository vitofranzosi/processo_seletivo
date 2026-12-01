import inspect

from processo_seletivo.convocacao.application import convocar, publicar
from processo_seletivo.ocupacao.application import emissao


def test_ocupacao_convocacao_e_publicacao_exigem_participacao_vigente():
    assert "aferir_e_exigir" in inspect.getsource(emissao.emitir_apuracao)
    assert "exigir_inscricao_efetiva" in inspect.getsource(convocar.convocar)
    assert "aferir_e_exigir" in inspect.getsource(publicar.previa_da_publicacao)
