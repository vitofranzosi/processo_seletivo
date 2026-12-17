"""Baixa o PDF de cada edital do inventário e traça o perfil dele: disponibilidade, qualidade, termos.

Uso:  python3 perfilar_editais.py <acervo.json> <pasta-dos-pdfs> <perfil-dos-editais.json>

**Para que serve.** A leitura aprofundada é por amostra; este perfil é do acervo inteiro. Ele conta,
em cada edital, as ocorrências dos termos que distinguem uma forma de seleção de outra — sorteio,
barema, entrevista, heteroidentificação, cadastro de reserva. Serve para escolher a amostra e para
dizer, depois, quantos editais do acervo têm a forma de cada família.

**O que ele não é.** Contagem de palavra não é leitura: "não haverá entrevista" conta como
entrevista. O perfil agrupa e aponta; quem afirma é a matriz comparativa, escrita de quem leu.

**Os PDFs ficam fora do repositório** (segundo argumento). O inventário guarda o endereço, o resumo
SHA-256 e o tamanho: quem quiser reproduzir baixa de novo, e confere que leu o mesmo arquivo.

Requer `curl`, `pdfinfo` e `pdftotext` (poppler).
"""

import hashlib
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

AGENTE = "Mozilla/5.0 (inventario-do-acervo; pesquisa institucional)"
PAUSA = 0.6

TERMOS = {
    "sorteio": r"sorteio|sortead",
    "loteria_federal": r"loteria federal",
    "ordem_de_inscricao": r"ordem (cronologica )?(de|da) inscri|ordem de chegada",
    "analise_de_titulos": r"analise (curricular|de titulos|de curriculo|do curriculo)|prova de titulos|"
    r"avaliacao (curricular|de titulos)",
    "barema": r"barema|tabela de pontuacao|quadro de pontuacao|pontuacao maxima|ficha de pontuacao",
    "entrevista": r"entrevista",
    "prova_didatica": r"desempenho didatico|prova didatica|aula (publica|didatica|expositiva)|"
    r"prova pratica|videoaula|video ?aula",
    "prova_escrita": r"prova (objetiva|escrita|de conhecimentos|discursiva)|redacao",
    "carta_ou_projeto": r"carta de inten|memorial|pre-?projeto|plano de trabalho|proposta de (curso|trabalho)",
    "heteroidentificacao": r"heteroidentifica",
    "pcd": r"pessoas? com deficiencia|\bpcd\b",
    "ppi": r"pret[oa]s?,? (e |ou )?pard[oa]s|\bppi\b|\bppiq\b|negr[oa]s",
    "indigena_quilombola": r"indigena|quilombola",
    "escola_publica_renda": r"escola publica|per capita",
    "cadastro_de_reserva": r"cadastro de reserva",
    "recurso": r"\brecursos?\b",
    "matricula": r"matricula",
    "polo": r"\bpolos?\b",
    "bolsa": r"\bbolsas?\b|bolsista",
    "socioeconomico": r"socioeconomic|vulnerabilidade",
    "desempate_por_idade": r"maior idade|mais idoso|estatuto (do|da pessoa) idos",
    "analise_documental": r"analise (da |de )?document|homologacao das? inscric",
    "validade": r"validade (do|deste|da) (processo|edital|selec)|prazo de validade",
}


def plano(texto):
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", sem_acento.lower())


def endereco_de_download(url):
    drive = re.search(r"drive\.google\.com/file/d/([^/]+)", url) or re.search(
        r"drive\.google\.com/open\?id=([^&]+)", url
    )
    if drive:
        return f"https://drive.google.com/uc?export=download&id={drive.group(1)}"
    return url.replace(" ", "%20")


def baixar(url, destino):
    if destino.exists() and destino.stat().st_size > 0:
        return
    subprocess.run(
        [
            "curl",
            "-sS",
            "-L",
            "-m",
            "120",
            "-A",
            AGENTE,
            "-o",
            str(destino),
            endereco_de_download(url),
        ],
        capture_output=True,
    )
    time.sleep(PAUSA)


def perfil_do_arquivo(arquivo):
    if not arquivo.exists() or arquivo.stat().st_size == 0:
        return {"disponibilidade": "indisponivel"}
    dados = arquivo.read_bytes()
    base = {"bytes": len(dados), "sha256": hashlib.sha256(dados).hexdigest()}
    if not dados.lstrip()[:5].startswith(b"%PDF"):
        return {**base, "disponibilidade": "nao_e_pdf"}
    info = subprocess.run(["pdfinfo", str(arquivo)], capture_output=True, text=True).stdout
    paginas = re.search(r"Pages:\s+(\d+)", info)
    texto = subprocess.run(["pdftotext", "-layout", str(arquivo), "-"], capture_output=True, text=True).stdout
    paginas = int(paginas.group(1)) if paginas else 0
    por_pagina = len(texto.strip()) / paginas if paginas else 0
    normal = plano(texto)
    return {
        **base,
        "disponibilidade": "disponivel",
        "paginas": paginas,
        "caracteres": len(texto.strip()),
        # Menos de 200 caracteres por página é PDF de imagem: o texto só sai por OCR ou leitura visual.
        "qualidade": "texto" if por_pagina >= 200 else "digitalizado",
        "termos": {nome: len(re.findall(padrao, normal)) for nome, padrao in TERMOS.items()},
    }


if __name__ == "__main__":
    acervo = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    pasta, saida = Path(sys.argv[2]), Path(sys.argv[3])
    pasta.mkdir(parents=True, exist_ok=True)
    perfis = {}
    for linha in acervo:
        if not linha["url_do_edital"]:
            perfis[str(linha["id_no_portal"])] = {"disponibilidade": "sem_link_de_edital"}
            continue
        arquivo = pasta / f"{linha['id_no_portal']}.pdf"
        baixar(linha["url_do_edital"], arquivo)
        perfis[str(linha["id_no_portal"])] = {
            "url": linha["url_do_edital"],
            **perfil_do_arquivo(arquivo),
        }
    saida.write_text(json.dumps(perfis, ensure_ascii=False, indent=1), encoding="utf-8")
    resumo = {}
    for perfil in perfis.values():
        chave = perfil.get("qualidade") or perfil["disponibilidade"]
        resumo[chave] = resumo.get(chave, 0) + 1
    print(resumo, file=sys.stderr)
