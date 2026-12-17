"""Confere um arquivo de configuração com o leitor e o tradutor oficiais do GPS, sem banco.

Uso, a partir de `backend/`:

    uv run python ../doc/biblioteca-de-modelos-2026-12-16/scripts/validar_arquivo.py <arquivo.json>…

**O validador é o do produto, e não um esquema à parte**: `leitura.ler` (forma, limites, referências)
e `traducao.traduzir` em modo provisório (o que entra, o que não entra, o que a pessoa decide). É a
mesma conferência que a tela faz antes de gravar, menos o domínio — que só o banco responde, e que
`construir_biblioteca.py` exercita.

Sai com código 1 se algum arquivo for recusado na leitura ou tiver bloqueio na tradução.
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[3] / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from processo_seletivo.editais.importacao import leitura  # noqa: E402
from processo_seletivo.editais.importacao.leitura import Recusa  # noqa: E402
from processo_seletivo.editais.importacao.traducao import traduzir  # noqa: E402

LIMITE_BYTES = 1024 * 1024
PROFUNDIDADE = 32


def conferir(caminho: Path) -> dict:
    conteudo = caminho.read_bytes()
    try:
        documento = leitura.ler(conteudo, limite_bytes=LIMITE_BYTES, profundidade=PROFUNDIDADE)
    except Recusa as recusa:
        return {
            "arquivo": caminho.name,
            "aceito": False,
            "camada": recusa.camada,
            "problemas": [f"{p.onde}: {p.mensagem}" for p in recusa.problemas],
        }
    traducao = traduzir(documento, {}, provisorio=True)
    por_tipo = {}
    for pedida in traducao.pedidas:
        por_tipo[pedida.tipo] = por_tipo.get(pedida.tipo, 0) + 1
    return {
        "arquivo": caminho.name,
        "aceito": not traducao.bloqueios,
        "bytes": len(conteudo),
        "resumo": traducao.resumo,
        "bloqueios": traducao.bloqueios,
        "decisoes_pedidas": por_tipo,
        "decisoes_obrigatorias_pendentes": len(traducao.pendentes),
        "nao_importados": [
            {"tipo": n["tipo"], "ref": n["ref"], "motivo": n["motivo"]} for n in traducao.nao_importados
        ],
        "derivados": len(traducao.derivados),
        "avisos": [a["texto"] for a in traducao.avisos],
        "pendencias_da_extracao": len(documento.get("pendencias") or []),
        "validade": traducao.validade,
    }


if __name__ == "__main__":
    falhou = False
    for nome in sys.argv[1:]:
        resultado = conferir(Path(nome))
        falhou = falhou or not resultado["aceito"]
        print(json.dumps(resultado, ensure_ascii=False, indent=1, default=str))
    sys.exit(1 if falhou else 0)
