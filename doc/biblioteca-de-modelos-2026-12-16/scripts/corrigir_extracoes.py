"""As correções que a verificação independente pediu, aplicadas às extrações — e só elas.

Uso:  python3 corrigir_extracoes.py

Cada extração foi feita por um leitor e conferida por outro, contra o PDF. O verificador não edita:
relata. Este roteiro aplica o que ele relatou e que é correção de fato (e não ressalva de
julgamento), e grava em `evidencias/verificacao/correcoes-aplicadas.json` o que mudou e por quê. É
idempotente: a segunda execução não muda nada.

A correção maior é de critério, e vale para dois editais: a entrevista de verificação da
autodeclaração dos candidatos pretos e pardos tem capítulo e linhas próprias no cronograma do 89 e
do 114, e a extração do 28 e do 154 a estruturou como Etapa. Para o mesmo procedimento ter a mesma
forma nos quatro arquivos, o 89 e o 114 ganham a Etapa — decisória, com o caráter `ausente`, que o
edital não declara —, com a origem que a pendência correspondente já citava.
"""

import json
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]
APLICADAS = []


def anotar(edital, item, antes, depois, motivo):
    APLICADAS.append({"edital": edital, "item": item, "antes": antes, "depois": depois, "motivo": motivo})


def etapa_de_verificacao(documento, edital, *, ordem, evento, pendencia_com):
    if any(e["ref"] == "et-verificacao-pp" for e in documento["etapas"]):
        return
    origem = next(p["origem"] for p in documento["pendencias"] if pendencia_com in p["texto"])
    documento["etapas"].append(
        {
            "ref": "et-verificacao-pp",
            "nome": "Entrevista de verificação da autodeclaração dos candidatos pretos e pardos",
            "ordem": ordem,
            "forma": "decisoria",
            "eliminatoria": {"estado": "ausente"},
            "classificatoria": {"estado": "ausente"},
            "rotulos": {"favoravel": "Deferido", "desfavoravel": "Indeferido"},
            "evento": evento,
            "origem": origem,
        }
    )
    anotar(
        edital,
        "etapas[et-verificacao-pp]",
        "(só em pendência fora do escopo)",
        "Etapa decisória ligada ao Evento das entrevistas",
        "Mesmo critério das extrações do 28/2026 e do 154/2025: o procedimento tem capítulo e "
        "linhas próprias no cronograma. O efeito do desfecho continua em pendência.",
    )


def corrigir_089(documento):
    edital = "89/2026"
    etapa_de_verificacao(
        documento, edital, ordem=3, evento="ev-09", pendencia_com="Heteroidentificação (item 4"
    )
    for perfil in documento["perfis"]:
        antes = list(perfil["requisitos"])
        perfil["requisitos"] = [r for r in antes if not r.startswith("Experiência mínima de mag")]
        if perfil["requisitos"] != antes:
            anotar(
                edital,
                f"perfis[{perfil['ref']}].requisitos",
                f"{len(antes)} requisitos",
                f"{len(perfil['requisitos'])} requisitos",
                "O magistério de um ano está no edital só como documento (item 3.7 c), e não no "
                "Anexo III nem no item 5.1.1.",
            )
        reserva = perfil["cadastro_de_reserva"]
        if reserva.get("tipo") == "ilimitado":
            perfil["cadastro_de_reserva"] = {"estado": "ausente"}
            anotar(
                edital,
                f"perfis[{perfil['ref']}].cadastro_de_reserva",
                "ilimitado",
                "ausente",
                "O item 7.1 diz «cadastro reserva» sem dizer se há limite: quem importa decide.",
            )


def corrigir_114(documento):
    edital = "114/2026"
    etapa_de_verificacao(
        documento,
        edital,
        ordem=4,
        evento="ev-14",
        pendencia_com="Verificação da autodeclaração de candidatos Pretos e Pardos",
    )
    quebrado = "cronograma de\n- atividades do curso"
    for perfil in documento["perfis"]:
        if quebrado in perfil.get("atribuicoes", ""):
            perfil["atribuicoes"] = perfil["atribuicoes"].replace(quebrado, "cronograma de atividades do curso")
            anotar(
                edital,
                f"perfis[{perfil['ref']}].atribuicoes",
                "um item partido em dois na quebra da página 8",
                "um item",
                "A frase atravessa a quebra de página; são 15 atribuições, e não 16.",
            )
    for pendencia in documento["pendencias"]:
        trecho = ", valendo para cada código de inscrição"
        if trecho in pendencia["texto"]:
            pendencia["texto"] = pendencia["texto"].replace(trecho, "")
            anotar(
                edital,
                "pendencias[quadro]",
                "«valendo para cada código de inscrição»",
                "(retirado)",
                "A tabela do item 12.2 não diz por código: era inferência do extrator.",
            )


def corrigir_154(documento):
    for perfil in documento["perfis"]:
        for modalidade in perfil["modalidades"]:
            if modalidade["ref"] == "nova-venecia-ac" and modalidade["origem"]["pagina"] == 4:
                modalidade["origem"]["pagina"] = 5
                anotar(
                    "154/2025",
                    "nova-venecia-ac.origem.pagina",
                    4,
                    5,
                    "A linha da ampla concorrência do Polo Nova Venécia está na página 5.",
                )


CORRECOES = {
    "edital-089-2026.json": corrigir_089,
    "edital-114-2026.json": corrigir_114,
    "edital-154-2025.json": corrigir_154,
}

if __name__ == "__main__":
    for nome, corrigir in CORRECOES.items():
        caminho = PASTA / "extracoes" / nome
        documento = json.loads(caminho.read_text(encoding="utf-8"))
        corrigir(documento)
        caminho.write_text(json.dumps(documento, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    destino = PASTA / "evidencias" / "verificacao" / "correcoes-aplicadas.json"
    if APLICADAS:
        anteriores = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else []
        destino.write_text(
            json.dumps(anteriores + APLICADAS, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    print(f"{len(APLICADAS)} correção(ões) aplicada(s)")
