"""Dois Editais em elaboração, nascidos de modelos que vêm com o GPS — para o filme mostrar, na
composição, o que o certame principal não tem: sorteio com reserva de vagas e heteroidentificação,
e seleção com carta e entrevista. Nenhum dos dois é publicado.

    DB_NAME=ps_gps_m_rascunho uv run python ../filme-de-lancamento/gps-2026-12/certame/modelos.py
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, os.getcwd())

import reproduzir as r  # noqa: E402
from reproduzir import dia, em  # noqa: E402

MODELOS = (
    ("ingresso-por-sorteio-com-reserva", "PS-FIC-2027", "Processo Seletivo 2027 — Cursos de Formação Inicial e Continuada", "901",
     "Ingresso em cursos FIC por sorteio, com reserva de vagas"),
    ("bolsista-por-carta-e-entrevista", "PS-BOLSAS-2027", "Processo Seletivo 2027 — Bolsistas de extensão", "902",
     "Seleção de bolsistas de extensão"),
)


def main():
    from processo_seletivo.editais.application.modelos_de_referencia import aplicar_modelo_de_referencia
    from processo_seletivo.processos.application.commands import create_process_with_first_edital
    from processo_seletivo.processos.models import Edital

    elaborador = r.ator("ana.elaboradora", "processo:criar", "edital:elaborar", "edital:submeter")
    saida = {}
    with em(dia(9, 11, 11)):
        for chave, codigo, titulo, numero, titulo_do_edital in MODELOS:
            processo, _ = create_process_with_first_edital(
                actor=elaborador,
                data={"institutionalCode": codigo, "title": titulo,
                      "firstEdital": {"number": numero, "year": 2026, "title": titulo_do_edital, "description": ""}},
                idempotency_key=f"filme-{chave}", correlation_id="filme",
            )
            ed = Edital.objects.get(processo=processo)
            aplicar_modelo_de_referencia(
                actor=elaborador, edital_id=ed.id, chave=chave, data_ancora="2027-02-01",
                expected_revision=ed.revision, idempotency_key=f"filme-aplicar-{chave}", correlation_id="filme",
            )
            saida[chave] = str(ed.id)
    print(json.dumps(saida))


main()
