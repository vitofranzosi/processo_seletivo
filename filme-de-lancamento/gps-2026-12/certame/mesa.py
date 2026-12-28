"""O momento da Mesa: a Análise do currículo distribuída, seis fichas concluídas e a de Helena em
andamento, com o barema preenchido e ainda não concluído.

Depois da consolidação a Mesa esvazia; para o filme mostrar a avaliação acontecendo, este roteiro
para o certame no meio da Etapa. Roda sobre a cópia do banco tirada depois de `f2`.

    DB_NAME=ps_gps_m_mesa uv run python ../filme-de-lancamento/gps-2026-12/certame/mesa.py
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, os.getcwd())

import reproduzir as r  # noqa: E402
from reproduzir import AVALIADORA, CORRELACAO, CUR, ELENCO, GESTOR, dia, em  # noqa: E402


def main():
    from datetime import timedelta

    from processo_seletivo.avaliacoes.application.avaliacao import concluir, gravar
    from processo_seletivo.avaliacoes.application.distribuicao import distribuir
    from processo_seletivo.publicacoes.application.selectors import effective_version

    ed = r.edital()
    alvo = [p[0] for p in ELENCO if p[4] == "D"]
    inscricoes = {c: r.inscricao(c) for c in alvo}
    instante = dia(2, 12, 9)
    with em(instante):
        versao = effective_version(edital_id=ed.id)
        distribuir(
            actor=GESTOR, processo_id=ed.processo_id, edital_id=ed.id, etapa_id=CUR,
            membro_ids=[r.membro(AVALIADORA.subject).id], inscricao_ids=[i.id for i in inscricoes.values()],
            idempotency_key="filme-mesa-lote", correlation_id=CORRELACAO,
        )
    for k, cod in enumerate(alvo[1:7]):
        with em(instante + timedelta(minutes=30 + 12 * k)):
            concluir(
                ator=AVALIADORA, edital=ed, etapa_id=CUR, inscricao_id=inscricoes[cod].id, pontuacao=None,
                criterios=r._ficha_do_curriculo(r.pessoa(cod)[5]),
                parecer="Currículo conferido contra os comprovantes; pontuação lançada item a item.",
                expected_revision=1, versao_reconhecida=versao.id, correlation_id=CORRELACAO,
            )
    with em(instante + timedelta(hours=4)):
        gravar(
            ator=AVALIADORA, edital=ed, etapa_id=CUR, inscricao_id=inscricoes["C01"].id, pontuacao=None,
            criterios=r._ficha_do_curriculo(90),
            parecer="Titulação e experiência comprovadas no currículo e no diploma anexados.",
            expected_revision=1, correlation_id=CORRELACAO,
        )
    print("mesa: 6 fichas concluídas; a de Helena em andamento")


main()
