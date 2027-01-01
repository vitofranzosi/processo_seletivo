"""O protótipo da seção "Do clique ao envio" dentro da página real do Relatório do Edital.

A página é a do produto, com o cenário da suíte; só a seção é inventada, e os números de antes da
inscrição são fictícios. Grava HTML que abre sozinho e as capturas. Rode como a prova (`rodar.sh`).
"""

import os
import re
from pathlib import Path
from unittest import mock

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.application import selectors
from tests.fixtures.relatorio import REFERENCIA_ABERTA, montar_cenario
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ["PROVA_SAIDA"])

ESTILO = """
img{visibility:hidden}
.do-clique-ao-envio .resposta{font-size:1.15rem;line-height:1.5;margin:0 0 .25rem}
.do-clique-ao-envio .nota{margin:0 0 1rem}
.do-clique-ao-envio td.barra{width:34%;min-width:8rem}
.do-clique-ao-envio svg{display:block;width:100%;height:14px}
.do-clique-ao-envio rect{fill:var(--verde)}
.do-clique-ao-envio tr.maior-perda td.parou{font-weight:700}
.do-clique-ao-envio details{margin-top:1rem}
.do-clique-ao-envio summary{cursor:pointer;font-weight:600}
@media (max-width:40rem){.do-clique-ao-envio td.barra,.do-clique-ao-envio th.barra{display:none}}
"""
ETAPAS = ["Clicaram em “Inscrever-se”", "Informaram o e-mail", "Confirmaram o código",
          "Completaram “Seus dados”", "Abriram a inscrição", "Enviaram"]


def secao(numeros, *, aberto, perfis, detalhe, voltaram):
    total, enviou = numeros[0], numeros[-1]
    perdas = [a - b for a, b in zip(numeros, numeros[1:], strict=False)]
    pior = perdas.index(max(perdas))
    linhas = ""
    for i, (nome, n) in enumerate(zip(ETAPAS, numeros, strict=True)):
        parou = str(perdas[i]) if i < len(perdas) else "—"
        classe = ' class="maior-perda"' if i == pior and not aberto else ""
        linhas += (
            f'<tr{classe}><th scope="row">{nome}</th><td class="numero">{n}</td>'
            f'<td class="barra"><svg viewBox="0 0 100 14" preserveAspectRatio="none" '
            f'aria-hidden="true"><rect x="0" y="0" height="14" width="{100 * n / total:.1f}"/>'
            f'</svg></td><td class="numero">{round(100 * n / total)}</td>'
            f'<td class="numero parou">{parou}</td></tr>')
    if aberto:
        frase = (f"<strong>{enviou} das {total} pessoas que clicaram em “Inscrever-se” já "
                 "enviaram a inscrição.</strong>")
        nota = ("As inscrições vão até 30/08, e quem ainda não enviou pode voltar e enviar. "
                "Nenhuma destas pessoas conta como desistência antes disso.")
        coluna = "Estão aqui"
    else:
        frase = (f"<strong>{enviou} das {total} pessoas que clicaram em “Inscrever-se” "
                 f"enviaram a inscrição: {round(100 * enviou / total)} de cada 100.</strong>")
        nota = (f"A maior perda: {perdas[pior]} pessoas confirmaram o código e não completaram "
                "“Seus dados”.")
        coluna = "Pararam aqui"
    corpo = "".join(
        f'<tr><th scope="row">{n}</th><td class="numero">{c}</td><td class="numero">{e}</td>'
        f'<td class="numero">{round(100 * e / c)}</td></tr>' for n, c, e in perfis)
    itens = "".join(f"<li>{t}</li>" for t in detalhe)
    quem = "e ainda não enviou" if aberto else "e não enviou"
    dentro = (f"<details><summary>Quem abriu a inscrição {quem}</summary><ul>{itens}</ul></details>"
              if detalhe else "")
    return f"""<section class="secao-do-relatorio do-clique-ao-envio" aria-labelledby="titulo-clique">
<h2 id="titulo-clique">Do clique ao envio</h2>
<p class="resposta">{frase}</p>
<p class="nota">{nota}</p>
<div class="tabela-rolavel"><table class="tabela">
<caption class="oculto">Pessoas que chegaram a cada etapa da inscrição</caption>
<thead><tr><th scope="col">Etapa</th><th scope="col" class="numero">Pessoas</th>
<th scope="col" class="barra"><span class="oculto">Proporção</span></th>
<th scope="col" class="numero">De cada 100</th><th scope="col" class="numero">{coluna}</th></tr></thead>
<tbody>{linhas}</tbody></table></div>
{dentro}
<details><summary>Quem parou e voltou</summary><p>{voltaram}</p></details>
<details><summary>Por perfil de vaga</summary><div class="tabela-rolavel"><table class="tabela tabela-estreita">
<thead><tr><th scope="col">Perfil de vaga</th><th scope="col" class="numero">Clicaram</th>
<th scope="col" class="numero">Enviaram</th><th scope="col" class="numero">De cada 100</th></tr></thead>
<tbody>{corpo}</tbody></table></div>
<p class="nota">Quem escolhe dois perfis conta uma vez em cada um.</p></details>
</section>"""


def versao(cenario):
    return selectors.selecao_publica(edital_id=cenario.edital.id).content


@pytest.mark.parametrize("final", ["pendente", "aberto"])
def test_o_prototipo(client, settings, navegador, final):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    cenario = montar_cenario(final=final)
    identificar(client, "gustavo.gestor", ["gestor"])
    url = reverse("interface:relatorio-do-edital", args=[cenario.edital.id])
    if final == "aberto":
        with mock.patch("django.utils.timezone.now", return_value=REFERENCIA_ABERTA):
            html = client.get(url).content.decode()
    else:
        html = client.get(url).content.decode()
    das_vagas = Inscricao.objects.filter(edital=cenario.edital)
    enviadas = das_vagas.exclude(status=Inscricao.Status.RASCUNHO).count()
    abertas = das_vagas.filter(status=Inscricao.Status.RASCUNHO).count()
    dentro = enviadas + abertas
    numeros = [dentro + 16, dentro + 12, dentro + 8, dentro + 3, dentro, enviadas]
    por_perfil = [das_vagas.exclude(status=Inscricao.Status.RASCUNHO).filter(profile_id=p["id"])
                  .count() for p in versao(cenario)["profiles"]]
    clicaram = round(numeros[0] * por_perfil[0] / enviadas) + 2
    novo = secao(
        numeros, aberto=final == "aberto",
        perfis=[("Professor de Informática", clicaram, por_perfil[0]),
                ("Técnico de Laboratório", numeros[0] - clicaram, por_perfil[1])],
        detalhe=[f"{abertas - 1} com documento por anexar", "1 pronta, sem o envio"]
        if abertas else [],
        voltaram="Das que abriram a inscrição, 9 ficaram mais de 12 horas paradas e voltaram; "
        "7 enviaram.")
    alvo = '<section class="secao-do-relatorio" aria-labelledby="titulo-datas">'
    assert alvo in html
    # Antes de "Datas principais", logo depois da Procura.
    html = html.replace(alvo, novo + alvo, 1)
    folhas = []
    for href in re.findall(r'<link rel="stylesheet" href="([^"]+)"', html):
        caminho = finders.find(href.split("?")[0].removeprefix(settings.STATIC_URL))
        folhas.append(Path(caminho).read_text(encoding="utf-8"))
    html = re.sub(r'<link rel="(stylesheet|icon|preload)"[^>]*>', "", html)
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r'<input type="hidden" name="csrfmiddlewaretoken"[^>]*>', "", html)
    html = re.sub(r'(href|action)="/[^"]*"', r'\1="#"', html)
    html = html.replace("</head>", f"<style>{chr(10).join(folhas)}{ESTILO}</style></head>")
    html = html.replace("<main", '<p class="nota" role="note">Protótipo de 31/12/2026. A página é a '
                        "do GPS; os números da seção “Do clique ao envio” são fictícios.</p><main", 1)
    SAIDA.mkdir(parents=True, exist_ok=True)
    nome = "inscricoes-encerradas" if final == "pendente" else "inscricoes-abertas"
    (SAIDA / f"{nome}.html").write_text(html, encoding="utf-8")
    for largura in (1280, 390):
        pagina = navegador.new_page(viewport={"width": largura, "height": 900})
        pagina.set_content(html)
        if final == "pendente" and largura == 1280:
            for d in pagina.locator(".do-clique-ao-envio details").all():
                d.evaluate("e => e.open = true")
        assert pagina.evaluate(
            "document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        pagina.locator(".do-clique-ao-envio").screenshot(path=str(SAIDA / f"{nome}-{largura}.png"))
        if largura == 1280:
            pagina.screenshot(path=str(SAIDA / f"{nome}-pagina.png"), full_page=True)
