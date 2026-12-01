import inspect

from processo_seletivo.coincidencias.domain.efeitos import (
    EfeitoDaInscricao,
    InscricaoParaEfeito,
    calcular_efeitos,
)
from processo_seletivo.sorteios.application import previa, relacao


def test_habilitacao_e_sorteio_dependem_da_porta_unica():
    assert "aferir_e_exigir" in inspect.getsource(previa.recortes_do_marco)
    assert "aferir_e_exigir" in inspect.getsource(relacao._projetar)


def test_teto_e_perfil_sao_resolvidos_antes_do_sorteio():
    from datetime import UTC, datetime, timedelta
    from uuid import uuid4

    agora = datetime.now(UTC)
    perfis = [uuid4(), uuid4(), uuid4()]
    inscricoes = [
        InscricaoParaEfeito(uuid4(), "cand:uma", perfil, agora + timedelta(seconds=i), str(i))
        for i, perfil in enumerate(perfis)
    ]

    efeitos = calcular_efeitos(
        inscricoes,
        {"cand:uma": 1},
        {"cand:uma": "COMPATIVEL"},
        limite=2,
    )

    assert sum(item.efeito == EfeitoDaInscricao.Efeito.EFETIVA for item in efeitos) == 2
    assert sum(item.razao == EfeitoDaInscricao.Razao.LIMITE_DO_EDITAL for item in efeitos) == 1
