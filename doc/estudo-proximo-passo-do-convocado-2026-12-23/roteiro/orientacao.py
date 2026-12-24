"""A prova de que o próximo passo se monta sem interpretar texto (estudo de 23/12/2026).

Lê o conteúdo publicado de um modelo de Edital e **uma** informação que ele ainda não tem: como o convocado
atende, e em qual Evento do Cronograma. Devolve o próximo passo com a origem de cada campo. Não é código de
produção, não usa IA e não procura palavra no texto.

Uso: python3 orientacao.py    — imprime a derivação dos seis modelos
"""

import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MODELOS = (
    Path(__file__).resolve().parents[3] / "backend/processo_seletivo/editais/referencia/modelos"
)
TZ = ZoneInfo("America/Sao_Paulo")

PELO_GPS, PRESENCIAL, NADA, NO_ATO = "pelo GPS", "pessoalmente", "nada a fazer", "a comissão diz"
#: O que a unidade responderia em cada modelo, lido por uma pessoa: (forma, o Evento é o de tipo…).
DECLARADO = {
    "bolsista-por-carta-e-entrevista": (NO_ATO, None),
    "cadastro-de-reserva-por-titulos-com-reserva-de-vagas": (NO_ATO, None),
    "chamada-publica-por-sorteio": (PRESENCIAL, "MATRICULA"),
    "ingresso-por-sorteio-com-reserva": (NADA, None),
    "ingresso-por-sorteio-sem-reserva": (NADA, None),
    "ingresso-por-titulos-com-reserva": (NADA, None),
}


def conteudo(modelo):
    arquivo = sorted((MODELOS / modelo).glob("v*.json"))[-1]
    return json.loads(arquivo.read_text())["conteudo"]


def secao(c, chave):
    return next((s for s in c["sections"] if s["key"] == chave), {})


def da_convocacao(c):
    return [d for d in c["documentRequirements"] if d.get("moment") == "AT_CALL"]


def instante(texto):
    return datetime.fromisoformat(texto).astimezone(TZ) if texto else None


#: Os formulários que o Edital diz serem "fornecidos no ato da matrícula presencial": o mapa da 217 os tira da lista.
DO_BALCAO = ("requerimento-de-matricula", "termo-de-consentimento-de-tratamento-de-dados")


def derivar(c, forma, tipo_do_evento=None):
    """O próximo passo: título, quando, onde e o que levar, cada um só do que está publicado."""
    evento = next((e for e in c["schedule"] if e["type"] == tipo_do_evento), {})
    documentos = da_convocacao(c)
    return {
        "forma": forma,
        "inicio": instante(evento.get("startAt")),
        "fim": instante(evento.get("endAt")),
        "onde": evento.get("location", ""),
        "sempre": [d for d in documentos if not d.get("requiredWhen")],
        "se_for_o_caso": [d for d in documentos if d.get("requiredWhen")],
    }


def fala_em_comparecer(c):
    """O que uma busca de palavra concluiria: serve para mostrar por que ela não serve."""
    textos = " ".join(str(secao(c, k).get("content") or "") for k in ("convocacao", "matricula"))
    return re.findall(r"[^.;\n]{0,45}comparec\w+", textos, re.I)


if __name__ == "__main__":
    for modelo, (forma, tipo) in DECLARADO.items():
        c = conteudo(modelo)
        d = derivar(c, forma, tipo)
        print(f"\n{modelo}\n  o convocado atende: {forma}")
        print(f"  documentos pedidos na convocação: {len(d['sempre'])} sempre, {len(d['se_for_o_caso'])} se for o caso")
        print(f"  de {d['inicio']} a {d['fim']}\n  onde: {d['onde'] or '—'}")
        print(f"  busca por 'comparec': {fala_em_comparecer(c) or 'nada'}")
        print(f"  Eventos com local: {sum(bool(e.get('location')) for e in c['schedule'])} de {len(c['schedule'])}")
