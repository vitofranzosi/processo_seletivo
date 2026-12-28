"""Os e-mails do estudo da carta da convocação, compostos com o `shared/correio.py` real.

Rode de `backend/`, sem banco e sem enviar nada:

    uv run python ../doc/estudo-carta-da-convocacao-2026-12-27/reproducao/emails.py

O "hoje" sai do código de produção (`avisos/domain/convocacao.py` e `html_do_aviso`). O "proposto" usa a
mesma `estilizar`, com as classes de `NOVAS` acrescidas ao mapa: nenhuma imagem, fonte externa ou script.
"""

import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2] / "backend"
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.test")

import django  # noqa: E402

django.setup()

from django.utils.html import escape  # noqa: E402

from processo_seletivo.avisos.domain import convocacao as aviso  # noqa: E402
from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar  # noqa: E402
from processo_seletivo.shared import correio  # noqa: E402

FUSO = ZoneInfo("America/Sao_Paulo")
AGORA = datetime(2027, 1, 12, 10, 0, tzinfo=FUSO)
PRAZO = apresentar(datetime(2027, 1, 19, 17, 0, tzinfo=FUSO), AGORA, FUSO)
NOVO_PRAZO = apresentar(datetime(2027, 1, 22, 17, 0, tzinfo=FUSO), AGORA, FUSO)
PORTAL = "https://selecoes.exemplo.test/selecoes/"
LINK = PORTAL + "inscricoes/7f3c0e2a-1b2c-4d5e-8f90-123456789abc/convocacao"
CANAL = "selecao@exemplo.test"
OFICIAL = f"A convocação oficial é a 1ª publicação de convocados, de 12/01/2027: {PORTAL}convocados/1f0c7a52-3b1e-4c7e-9d3b-0f7f6d9f0a11"

SANS = "font-family:'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;"
SERIFA = "font-family:Georgia,'Times New Roman',serif;"
NOVAS = {
    "carta-topo": "background-color:#0b5a2a;padding:18px 28px 18px 28px;border-radius:5px 5px 0 0;",
    "carta-marca": SANS + "margin:0;font-size:15px;line-height:20px;font-weight:700;color:#ffffff;",
    "carta-unidade": SANS + "margin:2px 0 0 0;font-size:13px;line-height:18px;color:#cfe8d8;",
    "carta-titulo": SERIFA + "margin:18px 0 18px 0;font-size:30px;line-height:35px;font-weight:400;color:#ffffff;",
    "caminho": "width:100%;border-collapse:collapse;table-layout:fixed;",
    "trilho": "width:100%;border-collapse:collapse;",
    "risco": "padding:0;width:50%;vertical-align:middle;",
    "risco-feito": "height:3px;line-height:3px;font-size:0;background-color:#57ca73;",
    "risco-adiante": "height:3px;line-height:3px;font-size:0;background-color:#3f7d57;",
    "risco-nada": "height:3px;line-height:3px;font-size:0;",
    "ponto": "padding:0;width:14px;",
    "ponto-feito": "width:14px;height:14px;line-height:14px;font-size:0;border-radius:7px;background-color:#57ca73;",
    "ponto-aqui": "width:14px;height:14px;line-height:14px;font-size:0;border-radius:7px;background-color:#ffffff;",
    "ponto-adiante": "width:10px;height:10px;line-height:10px;font-size:0;border-radius:7px;border:2px solid #8fbea1;",
    "parada": SANS + "margin:6px 0 0 0;font-size:12px;line-height:16px;text-align:center;color:#cfe8d8;",
    "parada-aqui": SANS + "margin:6px 0 0 0;font-size:12px;line-height:16px;text-align:center;color:#ffffff;font-weight:700;",
    "carta-texto": SERIFA + "margin:0 0 12px 0;font-size:17px;line-height:26px;color:#1c1c1c;",
    "carta-vaga": SERIFA + "margin:0 0 4px 0;font-size:21px;line-height:27px;font-weight:700;color:#0b5a2a;",
    "carta-processo": SANS + "margin:0 0 12px 0;font-size:14px;line-height:21px;color:#555555;",
    "passo": "background-color:#f1f5f2;padding:14px 18px;",
    "passo-prazo": "background-color:#fdf5e5;border-top:3px solid #ffffff;padding:14px 18px;",
    "passo-titulo": SANS + "margin:0 0 6px 0;font-size:19px;line-height:26px;font-weight:700;color:#1c1c1c;",
    "assinatura-da-carta": SERIFA + "margin:0 0 20px 0;font-size:17px;line-height:25px;color:#1c1c1c;",
    "quebra": "overflow-wrap:anywhere;word-break:break-word;",
    "papel-topo": "background-color:#0b5a2a;padding:20px 28px;border-radius:5px 5px 0 0;",
    "papel-titulo": SERIFA + "margin:0 0 14px 0;font-size:30px;line-height:36px;font-weight:400;color:#0b5a2a;",
    "quem-assina": SERIFA + "margin:4px 0 0 0;font-size:19px;line-height:26px;color:#1c1c1c;",
    "cargo": SANS + "margin:0;font-size:14px;line-height:21px;color:#555555;",
    "depois-da-carta": "margin:0;padding:18px 0 0 0;border-top:1px solid #d4d4d4;",
    "lema": SERIFA + "margin:0 0 12px 0;font-size:15px;line-height:22px;font-style:italic;color:#0b5a2a;",
}
correio.ESTILOS.update(NOVAS)

RESSALVA = (
    "Esta convocação é o chamado para a vaga, e ainda não é o resultado: a comissão o registra depois, e "
    "ele aparece na sua área do candidato."
)
RESSALVA_DA_MATRICULA = (
    "Esta convocação é o chamado para a vaga, e ainda não é a matrícula: a comissão confere o que você "
    "enviar e registra o resultado."
)
NADA = "Você não precisa fazer nada"

CURSO = "Especialização em Docência para a Educação Profissional"
CASOS = {
    "primeira": dict(
        titulo="Parabéns! Você tem uma convocação.",
        abre="É com alegria que o Ifes chama você para uma vaga do Edital 57/2026:",
        fecha="Você chegou até aqui. Este momento é seu.",
        vaga=CURSO, processo="Processo Seletivo 2027/1", edital="Edital 57/2026",
        passo="Entregar os documentos pessoalmente",
        linhas=("Atendimento: das 9h às 12h.",
                "Onde: Secretaria Acadêmica, Rua Exemplo, 30, Vitória",
                "O que levar está na sua convocação."),
        ressalva=RESSALVA, prazo=PRAZO,
    ),
    "seguinte": dict(
        titulo="Chegou a sua vez!",
        abre="Uma vaga ficou livre no Edital 57/2026, e o Ifes tem a alegria de chamar você para ela:",
        fecha="Esperar também faz parte do caminho. Este momento é seu.",
        vaga=CURSO, processo="Processo Seletivo 2027/1", edital="Edital 57/2026",
        passo="Enviar documentos e preencher o Requerimento de Matrícula",
        linhas=("Você envia tudo pela sua área do candidato.",),
        ressalva=RESSALVA_DA_MATRICULA, prazo=PRAZO,
    ),
    "nada": dict(
        titulo="Parabéns! Você tem uma convocação.",
        abre="É com alegria que o Ifes chama você para uma vaga do Edital 61/2026:",
        fecha="Você chegou até aqui. Este momento é seu.",
        vaga="Curso de extensão em Produção de Videoaulas", edital="Edital 61/2026",
        processo="Cursos de extensão 2027/1",
        passo=NADA, linhas=("Sua matrícula usa os documentos que você enviou na inscrição.",),
        ressalva=RESSALVA, prazo=None,
    ),
    "professor": dict(
        titulo="Parabéns! Você tem uma convocação.",
        abre="É com alegria que o Ifes chama você para uma vaga do Edital 64/2026:",
        fecha="Você chegou até aqui. Este momento é seu.",
        vaga="Professor substituto — Informática", edital="Edital 64/2026",
        processo="Seleção de professor substituto",
        passo="Entregar a documentação da contratação na Gestão de Pessoas",
        linhas=("Onde: Coordenadoria de Gestão de Pessoas, sala 12",
                "O que levar está na sua convocação."),
        ressalva=RESSALVA, prazo=PRAZO,
    ),
}


def paragrafo(classe, texto):
    return f'<p class="{classe}">{escape(texto)}</p>\n'


def caminho():
    paradas = ("Inscrição", "Seleção", "Convocação", "Resultado")
    celulas = []
    for i, nome in enumerate(paradas):
        antes = "risco-nada" if i == 0 else ("risco-feito" if i < 3 else "risco-adiante")
        depois = "risco-nada" if i == 3 else ("risco-feito" if i < 2 else "risco-adiante")
        ponto = "ponto-aqui" if i == 2 else ("ponto-feito" if i < 2 else "ponto-adiante")
        cor = lambda c: {"risco-feito": ' bgcolor="#57ca73"', "risco-adiante": ' bgcolor="#3f7d57"'}.get(c, "")  # noqa: E731
        risco = lambda c: (  # noqa: E731
            f'<td class="risco"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'border="0"><tr><td class="{c}"{cor(c)}>&nbsp;</td></tr></table></td>'
        )
        celulas.append(
            f'<td width="{(22, 22, 32, 24)[i]}%" valign="top"><table role="presentation" cellpadding="0" cellspacing="0" border="0" '
            f'class="trilho"><tr>{risco(antes)}<td class="ponto"><div class="{ponto}">&nbsp;</div></td>'
            f'{risco(depois)}</tr></table><p class="{"parada-aqui" if i == 2 else "parada"}">{nome}</p></td>'
        )
    return ('<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="caminho"><tr>'
            + "".join(celulas) + "</tr></table>")


def proposto(c, nome=""):
    nada = c["passo"] == NADA
    base = (RAIZ / "processo_seletivo/shared/templates/correio/base.html").read_text()
    base = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", base, flags=re.S)
    botao = (RAIZ / "processo_seletivo/shared/templates/correio/_botao.html").read_text()
    botao = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", botao, flags=re.S)
    botao = botao.replace("{{ endereco }}", LINK).replace("{{ rotulo }}", "Abrir minha convocação")
    corpo = ""
    if nome:
        corpo += paragrafo("carta-texto", f"{nome},")
    corpo += paragrafo("carta-texto", c["abre"]) + paragrafo("carta-vaga", c["vaga"])
    corpo += paragrafo("carta-processo", c["processo"]) + paragrafo("carta-texto", c["fecha"])
    corpo += '<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="quadro"><tr>'
    corpo += '<td class="passo" bgcolor="#f1f5f2">' + paragrafo("rotulo", "Seu próximo passo")
    corpo += paragrafo("passo-titulo", c["passo"])
    corpo += "".join(paragrafo("texto fim", linha) for linha in c["linhas"]) + "</td></tr>"
    if c["prazo"] is not None and not nada:
        corpo += '<tr><td class="passo-prazo" bgcolor="#fdf5e5">' + paragrafo("rotulo", aviso.PRAZO)
        corpo += f'<p class="prazo"><strong>até {c["prazo"].por_extenso}.</strong></p></td></tr>'
    corpo += "</table>\n"
    corpo += botao + paragrafo("texto", aviso.COMO_ENTRAR) + paragrafo("fraco", c["ressalva"])
    nota = [OFICIAL, aviso.NAO_A_SUBSTITUI_SEM_PRAZO if nada else aviso.NAO_A_SUBSTITUI,
            f"Em caso de dúvida, fale com {CANAL}."]
    corpo += '<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="quadro"><tr>'
    corpo += '<td class="destaque-informacao" bgcolor="#f1f5f2">'
    corpo += "".join(paragrafo("fraco quebra" + (" fim" if i == 2 else ""), n) for i, n in enumerate(nota))
    corpo += "</td></tr></table>\n"
    topo = ('<tr><td class="carta-topo" bgcolor="#0b5a2a">' + paragrafo("carta-marca", "Instituto Federal do Espírito Santo")
            + paragrafo("carta-unidade", "Cefor · Seleções") + f'<h1 class="carta-titulo">{escape(c["titulo"])}</h1>'
            + caminho() + "</td></tr>")
    rodape = (paragrafo("lema", "O caminho até a sua vaga.") + paragrafo("assinatura", "Cefor/Ifes — Seleções")
              + paragrafo("nota", "Esta mensagem é automática; não responda."))
    html = re.sub(r'<tr><td class="faixa".*?<tr><td class="conteudo">', lambda _: topo + '<tr><td class="conteudo">', base, flags=re.S)
    html = re.sub(r"\{% block rodape %\}.*?\{% endblock %\}\{% endblock %\}", lambda _: rodape, html, flags=re.S)
    html = html.replace("{% block conteudo %}{% endblock %}", corpo)
    html = html.replace("{% block titulo_do_documento %}{% endblock %}", "Convocação")
    html = html.replace("{% block preheader %}{% endblock %}", escape(f'{c["titulo"]} {c["passo"]}.'))
    assert "{%" not in html and "{{" not in html
    linhas_do_passo = "\n".join(c["linhas"])
    prazo = f'\n\n{aviso.PRAZO} até {c["prazo"].por_extenso}.' if c["prazo"] is not None and not nada else ""
    assunto = f'Ifes · Convocação no {c["edital"]}' + (f': prazo até {c["prazo"].data_curta}' if prazo else "")
    texto = (f'Assunto: {assunto}\n\n{c["titulo"]}\n\nOnde você está: Inscrição > Seleção > Convocação (aqui) > Resultado\n\n'
             + (f"{nome},\n\n" if nome else "")
             + f'{c["abre"]}\n{c["vaga"]}\n{c["processo"]}\n\n{c["fecha"]}\n\nSeu próximo passo: {c["passo"]}.\n'
             f'{linhas_do_passo}{prazo}\n\nAbrir minha convocação: {LINK}\n\n{aviso.COMO_ENTRAR}\n\n{c["ressalva"]}\n\n—\n'
             + "\n".join(nota) + "\n\nO caminho até a sua vaga.\nCefor/Ifes — Seleções\nEsta mensagem é automática; não responda.\n")
    return assunto, correio.estilizar(html), texto


# Quem assina é quem assina a publicação dos convocados: nome e cargo já ficam gravados nela.
ASSINA, CARGO = "Helena Duarte Prado", "Diretora-Geral do Cefor"
INSTITUICAO = "O Ifes é uma instituição pública de educação, e é por momentos como este que trabalhamos."


def carta(c, nome="", *, seguinte=False):
    """A forma das referências: saudação, texto corrido, o próximo passo com a data, assinatura."""
    nada = c["passo"] == NADA
    base = (RAIZ / "processo_seletivo/shared/templates/correio/base.html").read_text()
    base = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", base, flags=re.S)
    botao = (RAIZ / "processo_seletivo/shared/templates/correio/_botao.html").read_text()
    botao = re.sub(r"\{% comment %\}.*?\{% endcomment %\}", "", botao, flags=re.S)
    botao = botao.replace("{{ endereco }}", LINK).replace("{{ rotulo }}", "Abrir minha convocação")
    titulo = "Chegou a sua vez!" if seguinte else "Parabéns!"
    historia = ("Você se inscreveu, acompanhou a seleção e esperou a sua chamada. " if seguinte
                else "Você se inscreveu, acompanhou a seleção e chegou até aqui. ") + INSTITUICAO
    fim = "Parabéns por este momento." if seguinte else "Mais uma vez, parabéns."
    corpo = (paragrafo("carta-texto", f"{nome},") if nome else "") + f'<h1 class="papel-titulo">{titulo}</h1>\n'
    corpo += paragrafo("carta-texto", c["abre"]) + paragrafo("carta-vaga", c["vaga"])
    corpo += paragrafo("carta-processo", c["processo"]) + paragrafo("carta-texto", historia)
    corpo += '<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="quadro"><tr>'
    corpo += '<td class="passo" bgcolor="#f1f5f2">' + paragrafo("rotulo", "Seu próximo passo")
    corpo += paragrafo("passo-titulo", c["passo"])
    if c["prazo"] is not None and not nada:
        corpo += f'<p class="texto fim">{aviso.PRAZO} <strong>até {c["prazo"].por_extenso}.</strong></p>'
    corpo += "".join(paragrafo("texto fim", linha) for linha in c["linhas"]) + "</td></tr></table>\n"
    corpo += botao + paragrafo("carta-texto", c["ressalva"]) + paragrafo("carta-texto", fim) + paragrafo("quem-assina", ASSINA)
    corpo += paragrafo("cargo", CARGO) + paragrafo("carta-processo", "Instituto Federal do Espírito Santo")
    nota = [aviso.COMO_ENTRAR, OFICIAL,
            aviso.NAO_A_SUBSTITUI_SEM_PRAZO if nada else aviso.NAO_A_SUBSTITUI, f"Em caso de dúvida, fale com {CANAL}."]
    corpo += '<div class="depois-da-carta">' + "".join(paragrafo("fraco quebra", n) for n in nota) + "</div>"
    topo = ('<tr><td class="papel-topo" bgcolor="#0b5a2a">' + paragrafo("carta-marca", "Instituto Federal do Espírito Santo")
            + paragrafo("carta-unidade", "Cefor · Seleções") + "</td></tr>")
    rodape = (paragrafo("lema", "O caminho até a sua vaga.") + paragrafo("assinatura", "Cefor/Ifes — Seleções")
              + paragrafo("nota", "Esta mensagem é automática; não responda."))
    html = re.sub(r'<tr><td class="faixa".*?<tr><td class="conteudo">', lambda _: topo + '<tr><td class="conteudo">', base, flags=re.S)
    html = re.sub(r"\{% block rodape %\}.*?\{% endblock %\}\{% endblock %\}", lambda _: rodape, html, flags=re.S)
    html = html.replace("{% block conteudo %}{% endblock %}", corpo)
    html = html.replace("{% block titulo_do_documento %}{% endblock %}", "Convocação")
    html = html.replace("{% block preheader %}{% endblock %}", escape(f'{titulo} {c["abre"]} {c["vaga"]}'))
    assert "{%" not in html and "{{" not in html
    prazo = f'\n{aviso.PRAZO} até {c["prazo"].por_extenso}.' if c["prazo"] is not None and not nada else ""
    assunto = f'Ifes · Convocação no {c["edital"]}' + (f': prazo até {c["prazo"].data_curta}' if prazo else "")
    linhas = "\n".join(c["linhas"])
    texto = (f"Assunto: {assunto}\n\n" + (f"{nome},\n\n" if nome else "") + f'{titulo}\n\n{c["abre"]}\n{c["vaga"]}\n'
             f'{c["processo"]}\n\n{historia}\n\nSeu próximo passo: {c["passo"]}.{prazo}\n{linhas}\n\n'
             f"Abrir minha convocação: {LINK}\n\n{c['ressalva']}\n\n{fim}\n\n{ASSINA}\n{CARGO}\nInstituto Federal do Espírito Santo\n\n—\n"
             + "\n".join(nota) + "\n\nO caminho até a sua vaga.\nCefor/Ifes — Seleções\nEsta mensagem é automática; não responda.\n")
    return assunto, correio.estilizar(html), texto


def de_hoje(c, *, correcao=None, prazo=PRAZO):
    nada = c["passo"] == NADA
    assunto, corpo = aviso.compor(
        instituicao="Ifes", assinatura="Cefor/Ifes", edital=c["edital"], curso=c["vaga"],
        processo=c["processo"],
        passo=aviso.Passo(c["passo"], ("\n".join(c["linhas"]),), nada=nada),
        prazo=None if nada else prazo, link=LINK, oficial=OFICIAL, atendimento=CANAL, correcao=correcao,
    )
    return assunto, correio.html_do_aviso(assunto=assunto, corpo=corpo), f"Assunto: {assunto}\n\n{corpo}"


def main():
    saidas = {}
    for chave, caso in CASOS.items():
        saidas[chave] = proposto(caso)
        saidas[chave + "-nome"] = proposto(caso, "Ana")
        saidas["carta-" + chave] = carta(caso, seguinte=chave == "seguinte")
        saidas["carta-" + chave + "-nome"] = carta(caso, "Ana", seguinte=chave == "seguinte")
    saidas["hoje"] = de_hoje(CASOS["primeira"])
    saidas["hoje-nada"] = de_hoje(CASOS["nada"])
    saidas["regularizar"] = de_hoje(CASOS["primeira"] | {
        "passo": "Enviar documentos", "linhas": ("Ela pede documentos, que você envia pela sua área do candidato.",)})
    saidas["correcao"] = de_hoje(CASOS["primeira"], prazo=NOVO_PRAZO, correcao=aviso.Correcao(
        "A informação publicada na 1ª publicação de convocados, de 12/01/2027,", prazo_anterior=PRAZO))
    for chave, (_, html, texto) in saidas.items():
        (AQUI.parent / "emails" / f"{chave}.html").write_text(html)
        (AQUI.parent / "emails" / f"{chave}.txt").write_text(texto)
        print(f"{chave:18} {len(html.encode()) / 1024:5.1f} KB")
    (AQUI / "emails.json").write_text(json.dumps(
        {k: {"assunto": a, "html": h, "texto": t} for k, (a, h, t) in saidas.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
