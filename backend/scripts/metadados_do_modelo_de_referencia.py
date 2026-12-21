"""Grava os metadados escritos à mão no arquivo de uma versão ainda não lançada (201, T044–T048).

Os metadados — `origem_das_secoes`, `trechos`, `anexos_esperados` e `verificacao` — são trabalho de
leitura, e não saem do rascunho (research T-012). Moram em
`doc/revisao-de-dominio-dos-modelos-de-referencia/metadados/<chave>.json`, ao lado do registro da
revisão, para que quem revisa leia e altere um arquivo só; este roteiro os junta ao conteúdo que
`gerar_modelo_de_referencia.py --exportar` gravou e imprime os dois resumos.

A origem de cada seção é composta da extração de 16/12, que diz de que itens do edital de
referência veio cada seção: o arquivo de metadados só a escreve quando quer dizer outra coisa.

Uso, a partir de `backend/`:

    uv run python scripts/metadados_do_modelo_de_referencia.py <chave> [--versao N]

Recusa a versão já lançada — a que está na `main` —, pela mesma regra do roteiro de geração.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
RAIZ = BACKEND.parent
ESTUDO = RAIZ / "doc" / "biblioteca-de-modelos-2026-12-16"
METADADOS = RAIZ / "doc" / "revisao-de-dominio-dos-modelos-de-referencia" / "metadados"
DESTINO = BACKEND / "processo_seletivo" / "editais" / "referencia" / "modelos"

# O edital de referência de cada modelo, e a extração dele.
REFERENCIAS = {
    "ingresso-por-sorteio-sem-reserva": ("58/2026", "edital-058-2026.json"),
    "chamada-publica-por-sorteio": ("69/2026", "edital-069-2026.json"),
    "ingresso-por-sorteio-com-reserva": ("28/2026", "edital-028-2026.json"),
    "bolsistas-por-titulos-e-entrevista": ("14/2026", "edital-014-2026.json"),
    "bolsista-por-carta-e-entrevista": ("47/2025", "edital-047-2025.json"),
    "ingresso-por-titulos-com-reserva": ("154/2025", "edital-154-2025.json"),
    "cadastro-de-reserva-por-titulos-com-reserva-de-vagas": ("89/2026", "edital-089-2026.json"),
}


def _itens(lista):
    if len(lista) == 1:
        return lista[0]
    return ", ".join(lista[:-1]) + " e " + lista[-1]


def origem_da_extracao(chave):
    referencia, arquivo = REFERENCIAS[chave]
    extracao = json.loads((ESTUDO / "extracoes" / arquivo).read_text(encoding="utf-8"))
    por_secao = {}
    for secao in extracao["secoes"]:
        item = (secao.get("origem") or {}).get("item")
        if item:
            por_secao.setdefault(secao["chave"], []).append(str(item))
    origem = {}
    for secao, itens in por_secao.items():
        rotulo = "preâmbulo" if itens == ["preâmbulo"] else f"itens {_itens(itens)}"
        origem[secao] = f"Adaptado do Edital {referencia} do Cefor/Ifes, {rotulo}"
    return origem


def main():
    import django

    django.setup()
    from processo_seletivo.editais.domain import referencia
    from processo_seletivo.shared.canonical import canonical_sha256

    partes = argparse.ArgumentParser()
    partes.add_argument("chave")
    partes.add_argument("--versao", type=int, default=1)
    opcoes = partes.parse_args()
    caminho_na_raiz = (DESTINO / opcoes.chave / f"v{opcoes.versao}.json").relative_to(RAIZ)
    na_main = subprocess.run(
        ["git", "-C", str(RAIZ), "cat-file", "-e", f"origin/main:{caminho_na_raiz}"],
        capture_output=True,
    )
    if na_main.returncode == 0:
        raise SystemExit(
            f"Recusado: {opcoes.chave}, versão {opcoes.versao}, já foi lançada (está na main). "
            f"Mudar uma versão lançada é lançar v{opcoes.versao + 1}.json."
        )
    caminho = DESTINO / opcoes.chave / f"v{opcoes.versao}.json"
    arquivo = json.loads(caminho.read_text(encoding="utf-8"))
    escritos = json.loads((METADADOS / f"{opcoes.chave}.json").read_text(encoding="utf-8"))
    origem = origem_da_extracao(opcoes.chave)
    origem.update(escritos.get("origem_das_secoes") or {})
    redigidas = {s["key"] for s in referencia.secoes_redigidas(arquivo["conteudo"])}
    arquivo["origem_das_secoes"] = {k: v for k, v in origem.items() if k in redigidas}
    for membro in ("trechos", "anexos_esperados", "verificacao"):
        arquivo[membro] = escritos[membro]
    texto = json.dumps(arquivo, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    caminho.write_text(texto, encoding="utf-8")
    problemas = referencia.conferir_arquivo(arquivo, ancora_id=escritos["ancora"]).problemas
    for problema in problemas:
        print(f"! {problema}")
    print(f"resumo_do_conteudo={canonical_sha256(arquivo['conteudo'])}")
    print(f"resumo_do_arquivo={hashlib.sha256(caminho.read_bytes()).hexdigest()}")
    if problemas:
        raise SystemExit(1)


if __name__ == "__main__":
    import os
    import sys

    sys.path.insert(0, str(BACKEND))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    main()
