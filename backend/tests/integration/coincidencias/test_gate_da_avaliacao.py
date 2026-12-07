import inspect

from processo_seletivo.avaliacoes.application import avaliacao, distribuicao
from processo_seletivo.resultados.application import consolidacao, ocorrencia, prontidao


def test_distribuicao_avaliacao_e_resultado_usam_a_mesma_porta():
    fontes = (
        inspect.getsource(distribuicao.distribuir),
        inspect.getsource(distribuicao._carentes),
        inspect.getsource(avaliacao.gravar),
        inspect.getsource(avaliacao.concluir),
        inspect.getsource(prontidao.participacao_detalhada),
        inspect.getsource(ocorrencia.registrar_ocorrencia),
        inspect.getsource(consolidacao.consolidar),
    )

    assert all("exigir" in fonte and "coincidencias" in fonte for fonte in fontes)
