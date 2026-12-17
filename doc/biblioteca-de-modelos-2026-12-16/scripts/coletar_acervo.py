"""Coleta o acervo de publicações de processos seletivos do portal do Cefor.

Uso:  python3 coletar_acervo.py <pasta-de-cache> <saida.json>

**O que faz.** Percorre as seis áreas do portal, página a página (o Joomla pagina de 10 em 10, por
`?start=N`), e abre cada publicação uma vez. De cada uma guarda o título, as datas de publicação e
de atualização, e todo link do corpo com o rótulo — é dali que sai o inventário.

**Por que com cache.** Cada endereço é baixado uma vez e fica na pasta de cache; rodar de novo não
toca o portal. São ~30 listagens e ~290 publicações, com uma pausa entre as requisições: o portal é
de produção e a coleta não tem pressa.

**O que não faz.** Não baixa os PDFs (isso é da leitura, edital a edital) e não classifica: a
classificação é `classificar_acervo.py`, que lê a saída deste.
"""

import hashlib
import html
import json
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

BASE = "https://cefor.ifes.edu.br"
AREAS = {
    "alunos": "/index.php/processo-seletivo/alunos",
    "bolsistas-e-estagiarios": "/index.php/processo-seletivo/bolsistas-e-estagiarios",
    "tutores": "/index.php/processo-seletivo/tutores",
    "assistencia-estudantil": ("/index.php/aluno/assitencia-estudantil/editais-de-assisencia-estudantil"),
    "oportunidades-e-acoes-externas": (
        "/index.php/coordenadorias/coordenadoria-geral-de-pesquisa-e-extensao/oportunidades-e-acoes-externas"
    ),
    "editais-e-oportunidades-uab": (
        "/index.php/prog-federais/universidade-aberta-do-brasil/editais-e-oportunidades-uab"
    ),
}
AGENTE = "Mozilla/5.0 (inventario-do-acervo; pesquisa institucional)"
PAUSA = 0.8
LIMITE_DE_PAGINAS = 40


def baixar(url: str, cache: Path) -> str:
    chave = hashlib.sha256(url.encode()).hexdigest()[:24]
    arquivo = cache / f"{chave}.html"
    if arquivo.exists():
        return arquivo.read_text(encoding="utf-8", errors="replace")
    # Pelo `curl`, e não pelo `urllib`: o Python do sistema no macOS liga com LibreSSL, e o portal
    # recusa o aperto de mão dele (SSLV3_ALERT_HANDSHAKE_FAILURE). O `curl` negocia sem isso.
    for tentativa in range(3):
        resultado = subprocess.run(["curl", "-sS", "-L", "-m", "60", "-A", AGENTE, url], capture_output=True)
        if resultado.returncode == 0 and resultado.stdout:
            corpo = resultado.stdout.decode("utf-8", errors="replace")
            break
        if tentativa == 2:
            raise RuntimeError(f"{url}: {resultado.stderr.decode(errors='replace')}")
        print(f"  nova tentativa em {url}", file=sys.stderr)
        time.sleep(5 * (tentativa + 1))
    arquivo.write_text(corpo, encoding="utf-8")
    time.sleep(PAUSA)
    return corpo


def texto(fragmento: str) -> str:
    sem_marcas = re.sub(r"<[^>]+>", " ", fragmento)
    return re.sub(r"\s+", " ", html.unescape(sem_marcas)).strip()


def publicacoes_da_listagem(pagina: str, caminho: str):
    """Os links de publicação da listagem: `<caminho>/<id>-<slug>`."""
    padrao = re.compile(r'href="(' + re.escape(caminho) + r'/(\d+)-[^"?#]+)"[^>]*>(.*?)</a>', re.S)
    vistos = {}
    for href, ident, rotulo in padrao.findall(pagina):
        vistos.setdefault(href, (ident, texto(rotulo)))
    return vistos


def corpo_da_publicacao(pagina: str) -> str:
    inicio = pagina.find('<div class="item-page">')
    if inicio < 0:
        return ""
    fim = pagina.find('<div class="below-content">', inicio)
    if fim < 0:
        fim = pagina.find("twitter-share-button", inicio)
        # o corpo continua depois do botão: corta no rodapé do portal
        fim = pagina.find('id="footer"', inicio)
    return pagina[inicio : fim if fim > 0 else len(pagina)]


def ler_publicacao(pagina: str) -> dict:
    corpo = corpo_da_publicacao(pagina)
    corpo = re.sub(r"<script.*?</script>", " ", corpo, flags=re.S)
    titulo = re.search(r"<h1[^>]*>(.*?)</h1>", corpo, re.S)
    plano = texto(corpo)
    publicado = re.search(r"Publicado:\s*([^|]+?)(?:\||Última|$)", plano)
    atualizado = re.search(r"Última atualização em\s*(.+?\d{2}h\d{2})", plano)
    links, vistos = [], set()
    for href, rotulo in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', corpo, re.S):
        href = html.unescape(href).strip()
        if href.startswith(("#", "javascript:", "mailto:")) or "twitter.com/share" in href:
            continue
        absoluto = urllib.parse.urljoin(BASE, href)
        if (absoluto, texto(rotulo)) in vistos:
            continue
        vistos.add((absoluto, texto(rotulo)))
        links.append({"url": absoluto, "rotulo": texto(rotulo)})
    return {
        "titulo": texto(titulo.group(1)) if titulo else "",
        "publicado_em": publicado.group(1).strip() if publicado else "",
        "atualizado_em": atualizado.group(1).strip() if atualizado else "",
        "texto": plano[:600],
        "links": links,
    }


def coletar(cache: Path) -> list:
    acervo = []
    for area, caminho in AREAS.items():
        vistos_na_area = {}
        for pagina in range(LIMITE_DE_PAGINAS):
            url = f"{BASE}{caminho}" + (f"?start={pagina * 10}" if pagina else "")
            encontrados = publicacoes_da_listagem(baixar(url, cache), caminho)
            novos = {h: v for h, v in encontrados.items() if h not in vistos_na_area}
            if not novos:
                break
            vistos_na_area.update(novos)
        print(f"{area}: {len(vistos_na_area)} publicações", file=sys.stderr)
        for href, (ident, rotulo) in vistos_na_area.items():
            url = BASE + href
            registro = ler_publicacao(baixar(url, cache))
            registro.update(
                {"area": area, "id_no_portal": int(ident), "url": url, "titulo_na_listagem": rotulo}
            )
            acervo.append(registro)
    return acervo


if __name__ == "__main__":
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    pasta.mkdir(parents=True, exist_ok=True)
    acervo = coletar(pasta)
    saida.write_text(json.dumps(acervo, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(acervo)} publicações em {saida}", file=sys.stderr)
