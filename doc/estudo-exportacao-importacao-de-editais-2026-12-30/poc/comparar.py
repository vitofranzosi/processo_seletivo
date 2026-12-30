"""Compara o que a origem publicou com o que o destino publicou depois de importar.

Uso, a partir de `backend/` (não grava em banco nenhum; o banco só é pedido pelo `django.setup`):

    POC_BANCO=ps_poc_exp_prd DB_NAME=ps_poc_exp_prd DB_USER=$USER DB_RUNTIME_USER=$USER \\
      uv run python ../doc/estudo-exportacao-importacao-de-editais-2026-12-30/poc/comparar.py <chave>

Duas perguntas diferentes, e o relatório não as mistura:

**Estrutural.** Os dois conteúdos são percorridos juntos. Onde os dois têm um identificador, o par
entra num mapa origem → destino, que tem de ser uma bijeção: a mesma identidade da origem sempre no
mesmo par, em toda referência. O resto tem de ser igual, e cada diferença é classificada — esperada
(o que a cópia não leva, por regra escrita) ou inesperada.

**Funcional.** O cenário que o próprio modelo declara (`verificacao`, da `201`) é corrido sobre os
dois conteúdos pelos simuladores do GPS: a prévia da classificação e a simulação do sorteio. No
sorteio, a ordem **não** pode ser igual — a chave leva a identidade do Perfil e da lista —, e o
controle é refazê-lo no destino com as identidades da origem: aí tem de ser igual.
"""

import copy
import json
import re
import sys

import comum

from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.publicacoes.domain.elevacao import elevar

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

# O que a cópia não leva, e a regra que o diz. Tudo o mais que diferir é achado.
ESPERADAS = {
    "editalId": "identificação do Edital de destino (023, FR-007)",
    "processoId": "identificação do Processo de destino (023, FR-007)",
    "processoCode": "identificação do Processo de destino (023, FR-007)",
    "processoTitle": "identificação do Processo de destino (023, FR-007)",
    "number": "identificação do Edital de destino (023, FR-007)",
    "year": "identificação do Edital de destino (023, FR-007)",
    "title": "identificação do Edital de destino (023, FR-007)",
    "description": "identificação do Edital de destino (023, FR-007)",
    "contactEmail": "o contato é do destino, e não viaja (238, FR-14007)",
    "contactPhone": "o contato é do destino, e não viaja (238, FR-14007)",
    "contactPhoneIsWhatsapp": "o contato é do destino, e não viaja (238, FR-14007)",
    "contactHours": "o contato é do destino, e não viaja (238, FR-14007)",
    "occurrence": "a extração do sorteio é de cada certame (116, FR-3715)",
    "occurrenceAt": "a extração do sorteio é de cada certame (116, FR-3715)",
    "artifactId": "o artefato do anexo é outro registro; o resumo dos bytes é o mesmo",
}


def comparar(a, b):
    """`(mapa, diferenças)`: o mapa de identidades e a lista `(caminho, a, b)` do que difere."""
    mapa, inverso, diferencas = {}, {}, []

    def andar(x, y, caminho):
        if isinstance(x, dict) and isinstance(y, dict):
            for chave in sorted(set(x) | set(y)):
                if chave not in x or chave not in y:
                    diferencas.append((f"{caminho}/{chave}", x.get(chave), y.get(chave)))
                else:
                    andar(x[chave], y[chave], f"{caminho}/{chave}")
        elif isinstance(x, list) and isinstance(y, list):
            if len(x) != len(y):
                diferencas.append((caminho, f"{len(x)} itens", f"{len(y)} itens"))
            for indice, (i, j) in enumerate(zip(x, y, strict=False)):
                andar(i, j, f"{caminho}[{indice}]")
        elif isinstance(x, str) and isinstance(y, str) and UUID.match(x) and UUID.match(y):
            if mapa.setdefault(x, y) != y or inverso.setdefault(y, x) != x:
                diferencas.append((caminho, x, f"{y} — a identidade não é a mesma em toda parte"))
        elif x != y:
            diferencas.append((caminho, x, y))

    andar(a, b, "")
    return mapa, diferencas


def classificar(diferencas):
    esperadas, inesperadas = [], []
    for caminho, x, y in diferencas:
        ultima = caminho.rsplit("/", 1)[-1].split("[")[0]
        (esperadas if ultima in ESPERADAS else inesperadas).append((caminho, x, y, ultima))
    return esperadas, inesperadas


# ---- funcional ----------------------------------------------------------------------------------


def _cenario(oferta, conteudo, *, retificado):
    """O efeito esperado que o modelo declara, com a Retificação do ensaio em cima (P01, +2)."""
    esperado = copy.deepcopy(oferta.arquivo["verificacao"]["perfis"])
    if retificado and "P01" in esperado:
        if "quadro" in esperado["P01"]:
            esperado["P01"]["quadro"]["AMPLA"] += 2
        if esperado["P01"].get("forma") == "SORTEIO":
            esperado["P01"]["alvo"] += 2
    return esperado


def funcional(oferta, conteudo):
    """Corre as verificações da `201` sobre `conteudo`. Devolve `{perfil: resultado}`."""
    from tests.integration.editais import test_modelos_de_referencia as suite

    esperado = _cenario(oferta, conteudo, retificado=True)
    resultados = {}
    for perfil in conteudo["profiles"]:
        declarado = esperado.get(perfil["code"])
        if declarado is None:
            continue
        for marco in perfil.get("classificationMilestones") or []:
            passos = {}
            for nome_do_passo, verificar in (
                ("configuracao", suite.verificar_configuracao),
                (
                    "ordem e corte",
                    suite.verificar_sorteio
                    if declarado.get("forma") == "SORTEIO"
                    else suite.verificar_pontuacao,
                ),
            ):
                try:
                    verificar(oferta, perfil, marco, conteudo, declarado)
                    passos[nome_do_passo] = "confere"
                except AssertionError as erro:
                    passos[nome_do_passo] = f"NÃO CONFERE: {erro}"
            resultados[f"{perfil['code']}/{marco.get('code')}"] = passos
    return resultados


def sorteio_lado_a_lado(oferta, a, b, mapa):
    """A ordem sorteada de cada recorte, nos dois conteúdos, com os mesmos candidatos e material."""
    from tests.integration.editais import test_modelos_de_referencia as suite

    esperado = _cenario(oferta, a, retificado=True)
    linhas = []
    com_ids_da_origem = json.loads(
        re.sub(
            "|".join(re.escape(destino) for destino in mapa.values()) or "$^",
            lambda achado: {d: o for o, d in mapa.items()}[achado.group(0)],
            json.dumps(b),
        )
    )
    for perfil_a, perfil_b, perfil_c in zip(
        a["profiles"], b["profiles"], com_ids_da_origem["profiles"], strict=True
    ):
        declarado = esperado.get(perfil_a["code"])
        if not declarado or declarado.get("forma") != "SORTEIO":
            continue
        for marco_a, marco_b, marco_c in zip(
            perfil_a["classificationMilestones"],
            perfil_b["classificationMilestones"],
            perfil_c["classificationMilestones"],
            strict=True,
        ):
            previas = [
                suite._simular_sorteio(oferta, perfil, marco, conteudo, declarado, suite.MATERIAL)
                for perfil, marco, conteudo in (
                    (perfil_a, marco_a, a),
                    (perfil_b, marco_b, b),
                    (perfil_c, marco_c, com_ids_da_origem),
                )
            ]
            for indice, recortes in enumerate(zip(*(p["recortes"] for p in previas), strict=True)):
                ordens = [[i["inscricao_id"] for i in r["ordem"]] for r in recortes]
                linhas.append(
                    {
                        "perfil": perfil_a["code"],
                        "recorte": "ampla" if indice == 0 else f"reservada {indice}",
                        "candidatos": len(ordens[0]),
                        "alvo": [r["alvo"] for r in recortes],
                        "dentro_do_corte": [len(r["corte"]["progrediram"]) for r in recortes],
                        "primeiros_na_origem": ordens[0][:5],
                        "primeiros_no_destino": ordens[1][:5],
                        "mesma_ordem_origem_e_destino": ordens[0] == ordens[1],
                        "mesma_ordem_com_as_identidades_da_origem": ordens[0] == ordens[2],
                    }
                )
    return linhas


def main(chave):
    origem = json.loads((comum.SAIDA / f"{chave}.origem.json").read_text(encoding="utf-8"))
    destino = json.loads((comum.SAIDA / f"{chave}.destino.json").read_text(encoding="utf-8"))
    a, b = elevar(origem["conteudo_vigente"]), elevar(destino["conteudo_vigente"])
    oferta = catalogo.atual().oferta(chave)

    mapa, diferencas = comparar(a, b)
    esperadas, inesperadas = classificar(diferencas)
    comuns = set(mapa) & set(mapa.values())
    por_regra = {}
    for _, _, _, ultima in esperadas:
        por_regra[ESPERADAS[ultima]] = por_regra.get(ESPERADAS[ultima], 0) + 1

    relatorio = {
        "modelo": chave,
        "origem": {k: origem[k] for k in ("banco", "unidade", "edital", "vagas_do_P01")},
        "destino": {k: destino[k] for k in ("banco", "unidade", "edital")},
        "estrutural": {
            "esquema": [a.get("schemaVersion"), b.get("schemaVersion")],
            "contagens": {
                colecao: [len(a.get(colecao) or []), len(b.get(colecao) or [])]
                for colecao in (
                    "profiles",
                    "schedule",
                    "stages",
                    "sections",
                    "documentRequirements",
                    "attachments",
                    "priorityGroups",
                )
            },
            "identidades_mapeadas": len(mapa),
            "identidades_da_origem_que_chegaram_ao_destino": len(comuns),
            "vagas_do_P01_no_destino": next(
                p["immediateVacancies"] for p in b["profiles"] if p["code"] == "P01"
            ),
            "diferencas_esperadas_por_regra": por_regra,
            "diferencas_inesperadas": [
                {"onde": caminho, "origem": x, "destino": y} for caminho, x, y, _ in inesperadas
            ],
        },
        "funcional": {
            "origem": funcional(oferta, a),
            "destino": funcional(oferta, b),
            "sorteio_lado_a_lado": sorteio_lado_a_lado(oferta, a, b, mapa),
        },
        "do_rascunho": {
            "impeditivos": destino["do_rascunho"]["impeditivos"],
            "origem": destino["do_rascunho"]["origem"],
            "vagas_do_P01": next(
                p["immediateVacancies"]
                for p in destino["do_rascunho"]["conteudo"]["profiles"]
                if p["code"] == "P01"
            ),
        },
        "recusas": destino["recusas"],
        "impeditivos_depois_de_importar": destino["impeditivos_depois_de_importar"],
        "segundos_da_importacao": destino["segundos_da_importacao"],
        "anexos_no_destino": destino["anexos_no_destino"],
    }
    (comum.SAIDA / f"{chave}.comparacao.json").write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(relatorio, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
