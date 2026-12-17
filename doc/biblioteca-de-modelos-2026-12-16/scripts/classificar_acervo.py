"""Do que o portal publica ao inventário de editais: natureza, número, documentos e duplicidades.

Uso:  python3 classificar_acervo.py <publicacoes-do-portal.json> <pasta-de-saida>

Lê a saída de `coletar_acervo.py` e escreve `acervo.json` e `acervo.csv`.

**Nada aqui é juízo de leitura.** As regras são de título e de rótulo de link, e por isso cada
linha leva `natureza_por`, que diz qual regra decidiu. O que só a leitura do PDF resolve — a forma
da seleção, as etapas, as cotas — fica para a matriz comparativa, que é escrita por quem leu.

**Uma publicação do portal é um processo inteiro, e não um documento**: a mesma página acumula o
edital, as retificações, as listas, os resultados e as convocações. Por isso a unidade do
inventário é a publicação, e os documentos entram classificados dentro dela.
"""

import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

NUMERO = re.compile(
    r"edital(?:\s+(?:unificado|de\s+chamada\s+p[úu]blica|interno|conjunto))?"
    r"(?:\s+(?:cefor|ifes|proex|prppg|proen|prodi|dg|uab))?"
    r"\s*(?:n[ºo°.]*\s*)?(\d{1,3})\s*[/._-]\s*(20\d{2})",
    re.I,
)
NUMERO_SOLTO = re.compile(r"\b(\d{1,3})\s*/\s*(20\d{2})\b")

# A ordem importa: a primeira regra que casa com o rótulo ou com o endereço decide.
DOCUMENTOS = [
    ("retificacao", r"retifica|errata"),
    (
        "resultado_de_recurso",
        r"resultado d[oe]s? recursos?|resposta.{0,20}recurso|an[áa]lise.{0,20}recurso",
    ),
    ("formulario_de_recurso", r"recurso"),
    (
        "resultado_final",
        r"resultado final|classifica[çc][ãa]o final|homologa[çc][ãa]o do resultado",
    ),
    (
        "resultado_preliminar",
        r"resultado preliminar|resultado parcial|classifica[çc][ãa]o preliminar",
    ),
    ("resultado_do_sorteio", r"sorteio"),
    # "Chamada" só com ordinal: "Chamada Pública" é o nome do edital, e não uma convocação.
    (
        "convocacao",
        r"convoca|\b\d+\s*[ªa]\.?\s*chamada|(primeira|segunda|terceira|quarta|nova)\s+chamada",
    ),
    (
        "lista_de_inscritos",
        r"inscritos|inscri[çc][õo]es (deferidas|homologadas)|homologa[çc][ãa]o das inscri",
    ),
    ("matricula", r"matr[íi]cula"),
    ("cronograma", r"cronograma"),
    ("anexo", r"anexo|formul[áa]rio|termo|declara[çc][ãa]o|modelo|barema|ficha"),
    ("comunicado", r"comunicado|aviso|nota|informe|suspens|cancel|prorroga"),
    ("resultado", r"resultado|classifica"),
    ("edital", r"edital|chamada (p[úu]blica|interna)"),
]
# A natureza do certame, pelo título. A ordem importa. Confirmada ou corrigida em `curadoria.json`.
TIPO_DE_PROCESSO = [
    ("eleicao", r"elei[çc][ãa]o|eleitoral"),
    ("selecao_de_propostas", r"propostas|prospec[çc]|parceria|patroc[íi]nio"),
    ("composicao_de_banca", r"composi[çc][ãa]o de banca"),
    ("auxilio_estudantil", r"assist[êe]ncia estudantil|aux[íi]lio|alunos conectados"),
    ("selecao_de_pessoas", r"."),
]
CATEGORIA_DO_PUBLICO = [
    ("tutores", r"tutor|mediador"),
    (
        "bolsistas",
        r"bolsista|professor|designer|orientador|coordenador|conteudista|revisor|"
        r"assistente|apoio|equipe multidisciplinar|formador|supervisor|pesquisador",
    ),
    ("estagiarios", r"est[áa]gi"),
    ("assistencia", r"assist[êe]ncia estudantil|aux[íi]lio|inclus[ãa]o digital|permanência"),
    (
        "alunos",
        r"curso|vagas|especializa|p[óo]s-gradua|fic\b|aperfei[çc]oamento|t[ée]cnico|"
        r"mestrado|aluno|estudante|matr[íi]cula",
    ),
]


def plano(texto):
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def numero_e_ano(titulo):
    achado = NUMERO.search(titulo)
    if achado:
        return int(achado.group(1)), int(achado.group(2)), "título: «edital nº N/AAAA»"
    solto = NUMERO_SOLTO.search(titulo)
    if solto and re.search(r"edital|chamada|sele[çc][ãa]o", titulo, re.I):
        return int(solto.group(1)), int(solto.group(2)), "título: «N/AAAA» solto"
    return None, None, ""


def _especie(texto):
    for especie, padrao in DOCUMENTOS:
        if re.search(padrao, texto, re.I):
            return especie
    return None


def especie_do_documento(link):
    """Pelo rótulo; só quando o rótulo não diz nada, pelo nome do arquivo.

    O nome do arquivo engana na direção que importa: o edital consolidado se chama
    `EDITAL-58-2026-RETIFICADO-EM-06-07.pdf` e é o edital, e não a retificação. O rótulo do portal
    ("Edital (formato .pdf…)") é o que diz o que o documento é.
    """
    arquivo = link["url"].rsplit("/", 1)[-1].replace("%20", " ").replace("-", " ").replace("_", " ")
    # "Edital retificado" e "Chamada Pública - Retificada em…" são o edital consolidado; a
    # retificação avulsa começa por "Retificação".
    if re.match(r"\s*(edital|chamada (p[úu]blica|interna))\b", link["rotulo"], re.I):
        return "edital"
    return _especie(link["rotulo"]) or _especie(arquivo) or "outro"


def edital_consolidado(link):
    arquivo = link["url"].rsplit("/", 1)[-1]
    return bool(re.search(r"retific", f"{link['rotulo']} {arquivo}", re.I))


def e_documento(url):
    return bool(
        re.search(r"\.(pdf|docx?|odt|xlsx?|ods|zip)(\?|$)", url, re.I)
        or "publicacoes.ifes.edu.br" in url
        or "drive.google.com" in url
        or "/images/" in url
        or "docs.google.com/document" in url
    )


def natureza(publicacao, numero, documentos):
    """`edital_de_abertura`, `publicacao_decorrente` ou `noticia`.

    A área do portal não decide: a de "oportunidades e ações externas" publica, na prática, as
    seleções de bolsistas de pesquisa e extensão do próprio Cefor (visto na primeira classificação,
    que as tinha dado todas por divulgação de terceiros).
    """
    titulo = publicacao["titulo"] or publicacao["titulo_na_listagem"]
    tem_edital = any(d["especie"] == "edital" for d in documentos)
    if re.match(r"\s*(resultado|convoca|retifica|comunicado|homologa|lista)", titulo, re.I):
        return "publicacao_decorrente", "título começa por resultado/convocação/retificação"
    if numero and tem_edital:
        return "edital_de_abertura", "título com número e link de edital"
    if numero:
        return "edital_de_abertura", "título com número, sem link rotulado de edital"
    if tem_edital:
        return "edital_de_abertura", "sem número no título, com link de edital"
    return "noticia", "sem número e sem link de edital"


def tipo_de_processo(titulo):
    for tipo, padrao in TIPO_DE_PROCESSO:
        if re.search(padrao, titulo, re.I):
            return tipo
    return "selecao_de_pessoas"


def publico(titulo):
    for categoria, padrao in CATEGORIA_DO_PUBLICO:
        if re.search(padrao, titulo, re.I):
            return categoria
    return "indefinido"


def classificar(publicacoes):
    linhas = []
    for publicacao in publicacoes:
        titulo = publicacao["titulo"] or publicacao["titulo_na_listagem"]
        numero, ano, como = numero_e_ano(titulo)
        documentos = [
            {**link, "especie": especie_do_documento(link)}
            for link in publicacao["links"]
            if e_documento(link["url"])
        ]
        tipo, por = natureza(publicacao, numero, documentos)
        editais = [d for d in documentos if d["especie"] == "edital"]
        # O texto consolidado depois das retificações, quando o portal o publica, é o que se lê.
        editais.sort(key=lambda d: not edital_consolidado(d))
        contagem = defaultdict(int)
        for documento in documentos:
            contagem[documento["especie"]] += 1
        linhas.append(
            {
                "numero": numero,
                "ano": ano,
                "numero_por": como,
                "titulo": titulo,
                "area_do_portal": publicacao["area"],
                "url_da_publicacao": publicacao["url"],
                "id_no_portal": publicacao["id_no_portal"],
                "publicado_em": publicacao["publicado_em"],
                "atualizado_em": publicacao["atualizado_em"],
                "natureza": tipo,
                "natureza_por": por,
                "tipo_de_processo": tipo_de_processo(titulo),
                "publico_pelo_titulo": publico(titulo),
                "url_do_edital": editais[0]["url"] if editais else "",
                "outros_pdfs_de_edital": [d["url"] for d in editais[1:]],
                "documentos": documentos,
                "contagem_de_documentos": dict(sorted(contagem.items())),
                "outras_areas": [],
            }
        )
    return eliminar_duplicidades(linhas)


def eliminar_duplicidades(linhas):
    """A mesma publicação em duas áreas é uma linha só, com `outras_areas`.

    A chave é o identificador do artigo no portal, quando repete, e senão número, ano e título
    comparável: a área da UAB republica os editais de bolsistas e de tutores com o mesmo título.
    """
    por_chave, saida = {}, []
    for linha in linhas:
        chave_do_titulo = re.sub(r"[^a-z0-9]+", " ", plano(linha["titulo"])).strip()
        chave = (
            (linha["numero"], linha["ano"], chave_do_titulo[:60])
            if linha["numero"]
            else ("sem-numero", chave_do_titulo)
        )
        if chave in por_chave:
            primeira = por_chave[chave]
            if linha["area_do_portal"] not in (
                primeira["area_do_portal"],
                *primeira["outras_areas"],
            ):
                primeira["outras_areas"].append(linha["area_do_portal"])
            primeira.setdefault("urls_duplicadas", []).append(linha["url_da_publicacao"])
            continue
        por_chave[chave] = linha
        saida.append(linha)
    return saida


def escrever(linhas, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "acervo.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=1), encoding="utf-8")
    colunas = [
        "ano",
        "numero",
        "titulo",
        "natureza",
        "tipo_de_processo",
        "publico_pelo_titulo",
        "area_do_portal",
        "outras_areas",
        "publicado_em",
        "url_da_publicacao",
        "url_do_edital",
        "documentos",
    ]
    with (pasta / "acervo.csv").open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(colunas)
        for linha in sorted(linhas, key=lambda l: (-(l["ano"] or 0), -(l["numero"] or 0))):
            escritor.writerow(
                [
                    linha["ano"] or "",
                    linha["numero"] or "",
                    linha["titulo"],
                    linha["natureza"],
                    linha["tipo_de_processo"],
                    linha["publico_pelo_titulo"],
                    linha["area_do_portal"],
                    "; ".join(linha["outras_areas"]),
                    linha["publicado_em"],
                    linha["url_da_publicacao"],
                    linha["url_do_edital"],
                    "; ".join(f"{k}={v}" for k, v in linha["contagem_de_documentos"].items()),
                ]
            )


if __name__ == "__main__":
    publicacoes = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    linhas = classificar(publicacoes)
    escrever(linhas, Path(sys.argv[2]))
    resumo = defaultdict(int)
    for linha in linhas:
        resumo[(linha["area_do_portal"], linha["natureza"])] += 1
    print(f"{len(publicacoes)} publicações, {len(linhas)} depois das duplicidades")
    for (area, tipo), quantas in sorted(resumo.items()):
        print(f"  {area:34s} {tipo:24s} {quantas}")
