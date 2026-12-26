"""Grava a versão seguinte de um modelo de referência a partir da versão lançada (217, FR-12080).

`gerar_modelo_de_referencia.py` compõe o modelo desde o arquivo de 16/12, e gera identidades novas a
cada banco. Numa versão que só responde uma pergunta, isso mudaria o arquivo inteiro, e quem revisa
não veria o que mudou. Este roteiro parte do arquivo lançado, **sem banco**: eleva o conteúdo ao
esquema de hoje, aplica a lista de mudanças e preserva todo o resto, inclusive as identidades.

Uso, a partir de `backend/`:

    uv run python scripts/versao_seguinte_do_modelo_de_referencia.py <chave> --versao N

As mudanças moram em `<chave>-v<N>.json`, em
`doc/revisao-de-dominio-dos-modelos-de-referencia/reescritas/`, uma lista de:

- `{"elemento", "de", "para"}`: troca um trecho que aparece **uma vez** no texto do elemento;
- `{"elemento", "de", "valor"}`: troca um valor que não é texto, quando o atual é `de`;
- `{"remover": "documentRequirements/key=…"}`: tira o item da lista;
- `{"acrescentar": "documentRequirements", "valor": {…}}`: põe um item na lista.

O caminho é o do conteúdo canônico; `profiles/*/campo` alcança todos os Perfis. Cada mudança pode
trazer `"motivo"`. Os metadados vêm da versão anterior, e `metadados_do_modelo_de_referencia.py` os
regrava quando mudam. Recusa a versão que já está na `main`.
"""

import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
RAIZ = BACKEND.parent
REESCRITAS = RAIZ / "doc" / "revisao-de-dominio-dos-modelos-de-referencia" / "reescritas"
DESTINO = BACKEND / "processo_seletivo" / "editais" / "referencia" / "modelos"


def _elementos(conteudo, elemento):
    """O próprio caminho, ou um por Perfil quando ele diz `profiles/*`."""
    if not elemento.startswith("profiles/*/"):
        return [elemento]
    resto = elemento.removeprefix("profiles/*/")
    return [f"profiles/id={perfil['id']}/{resto}" for perfil in conteudo["profiles"]]


def _aplicar(conteudo, mudanca):
    from processo_seletivo.editais.domain.referencia import resolver

    if "remover" in mudanca:
        lista, _, _ = mudanca["remover"].rpartition("/")
        resolver(conteudo, lista).remove(resolver(conteudo, mudanca["remover"]))
        return
    if "acrescentar" in mudanca:
        resolver(conteudo, mudanca["acrescentar"]).append(copy.deepcopy(mudanca["valor"]))
        return
    for elemento in _elementos(conteudo, mudanca["elemento"]):
        caminho, _, campo = elemento.rpartition("/")
        dono = resolver(conteudo, caminho) if caminho else conteudo
        if campo not in dono:
            raise SystemExit(f"O conteúdo não tem {elemento}")
        if "valor" in mudanca:
            if dono[campo] != mudanca.get("de"):
                raise SystemExit(f"{elemento} é {dono[campo]!r}, e não {mudanca.get('de')!r}")
            dono[campo] = mudanca["valor"]
            continue
        vezes = str(dono[campo] or "").count(mudanca["de"])
        if vezes != 1:
            raise SystemExit(f"«{mudanca['de'][:60]}» aparece {vezes} vez(es) em {elemento}")
        dono[campo] = dono[campo].replace(mudanca["de"], mudanca["para"])


def main():
    import django

    django.setup()
    from processo_seletivo.editais.domain.referencia import conferir_arquivo
    from processo_seletivo.editais.referencia import catalogo
    from processo_seletivo.publicacoes.domain.elevacao import elevar
    from processo_seletivo.shared.canonical import canonical_sha256

    partes = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    partes.add_argument("chave")
    partes.add_argument("--versao", type=int, required=True)
    opcoes = partes.parse_args()
    caminho = DESTINO / opcoes.chave / f"v{opcoes.versao}.json"
    na_main = subprocess.run(
        ["git", "-C", str(RAIZ), "cat-file", "-e", f"origin/main:{caminho.relative_to(RAIZ)}"],
        capture_output=True,
    )
    if na_main.returncode == 0:
        raise SystemExit(f"Recusado: {opcoes.chave}, versão {opcoes.versao}, já foi lançada.")
    anterior = caminho.with_name(f"v{opcoes.versao - 1}.json")
    arquivo = json.loads(anterior.read_text(encoding="utf-8"))
    arquivo["conteudo"] = conteudo = copy.deepcopy(elevar(arquivo["conteudo"]))
    mudancas = json.loads(
        (REESCRITAS / f"{opcoes.chave}-v{opcoes.versao}.json").read_text(encoding="utf-8")
    )
    for mudanca in mudancas:
        _aplicar(conteudo, mudanca)
    for colecao in ("documentRequirements", "schedule", "stages"):
        if colecao in conteudo:
            conteudo[colecao].sort(key=lambda item: item["order"])
    texto = json.dumps(arquivo, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    caminho.write_text(texto, encoding="utf-8")
    ancora = catalogo.do_pacote().modelo(opcoes.chave).ancora
    problemas = conferir_arquivo(arquivo, ancora_id=ancora).problemas
    for problema in problemas:
        print(f"! {problema}")
    print(f"{opcoes.chave} v{opcoes.versao}: {len(mudancas)} mudança(s)")
    print(f"resumo_do_conteudo={canonical_sha256(conteudo)}")
    print(f"resumo_do_arquivo={hashlib.sha256(caminho.read_bytes()).hexdigest()}")
    if problemas:
        raise SystemExit(1)


if __name__ == "__main__":
    sys.path.insert(0, str(BACKEND))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")
    main()
