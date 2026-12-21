"""Os guardiões do Guia (203, camada 3 da GOV-1): o que o tutorial cita existe, e produção o tem.

Cada função devolve a lista de reprovações, uma linha cada, no formato `‹id›, passo ‹n›: ‹o que
falta›` (FR-10717) — vazia quando o tutorial passa. Os testes do catálogo da release e os do
demonstrativo chamam as mesmas funções: o demonstrativo prova que elas reprovam.

**O que estes guardiões provam**: que a tela, o papel, o rótulo, o cenário e a configuração citados
existem, e que produção os tem. **O que não provam**: que a instrução ensina a tarefa certa, na
ordem certa. Isso é a leitura da equipe (FR-10742, FR-10743).
"""

import re
from html.parser import HTMLParser
from pathlib import Path

from django.urls import NoReverseMatch, get_resolver, reverse

from processo_seletivo.guia import catalogo
from processo_seletivo.treinamento import catalogo as cenarios
from tests.guia import producao
from tests.guia.atores import ATORES

REPOSITORIO = Path(__file__).resolve().parents[3]
DOCUMENTACAO = REPOSITORIO / "docs" / "visao-sistema" / "index.html"
SPECS = REPOSITORIO / "specs"
NAMESPACE = "interface"


def _linha(tutorial, mensagem, passo=None):
    return f"{tutorial.id}" + (f", passo {passo}" if passo else "") + f": {mensagem}"


def _parametros_da_rota(tela):
    """Os parâmetros da rota da gestão, ou None se ela não existe."""
    prefixo, _, nome = tela.partition(":")
    if prefixo != NAMESPACE or not nome:
        return None
    resolvedor = get_resolver().namespace_dict[NAMESPACE][1]
    possibilidades = resolvedor.reverse_dict.getlist(nome)
    if not possibilidades:
        return None
    return set(possibilidades[0][0][0][1])


# --- Sem banco
# ------------------------------------------------------------------------------------


def referencias(tutorial):
    """Rota, papel, cenário, âncora e spec (FR-10710, FR-10713)."""
    falhas = []
    for papel in tutorial.papeis:
        if not catalogo.papel_existe(papel):
            falhas.append(_linha(tutorial, f"o papel {papel!r} não existe no GPS"))
    if tutorial.cenario not in cenarios.POR_CODIGO:
        falhas.append(_linha(tutorial, f"o cenário {tutorial.cenario} não existe"))
    if tutorial.documentacao:
        ancoras = set(re.findall(r'\bid="([^"]+)"', DOCUMENTACAO.read_text(encoding="utf-8")))
        if tutorial.documentacao not in ancoras:
            falhas.append(
                _linha(tutorial, f"a âncora {tutorial.documentacao!r} não existe na Documentação")
            )
    for spec in tutorial.specs:
        if not any(SPECS.glob(f"{spec}-*/spec.md")):
            falhas.append(_linha(tutorial, f"a spec {spec} não existe"))
    for indice, passo in enumerate(tutorial.passos, start=1):
        da_rota = _parametros_da_rota(passo.tela)
        if da_rota is None:
            falhas.append(_linha(tutorial, f'a tela "{passo.tela}" não existe na gestão', indice))
            continue
        # Um parâmetro que a rota não tem deixaria o passo verde e o link sempre ausente: o
        # endereço o ignora, e a tela nunca casa (achado 1 da segunda revisão do #671).
        for nome in sorted(set(passo.parametros) - da_rota):
            falhas.append(
                _linha(tutorial, f'a tela "{passo.tela}" não tem o parâmetro {nome}', indice)
            )
    return falhas


def configuracao_de_producao(tutorial):
    """A configuração declarada está ligada em produção (FR-10715, `D-003`)."""
    return [
        _linha(tutorial, f"depende de {nome}, desligada em produção")
        for nome in tutorial.requer_configuracao
        if producao.desligada_em_producao(nome)
    ]


# --- Nos cenários
# ---------------------------------------------------------------------------------

#: O que não conta como a tela dizendo o rótulo: o que não se vê, e a própria linha do Guia, que
#: traz o título do tutorial (achado 1 do code review do #671: com ela, um tutorial se satisfazia
#: sozinho).
_PULAR_TAGS = {"script", "style", "svg", "template"}
_PULAR_CLASSES = {"oculto", "passo-a-passo"}
_VAZIAS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}


#: Entre estes, um espaço: são blocos, ou controles que a tela desenha separados. Entre elementos
#: inline, nenhum — `recursos</strong>s` é a palavra "recursoss", e não duas (nit 4 da segunda
#: revisão do #671).
_SEPARAM = {
    "address",
    "article",
    "aside",
    "blockquote",
    "br",
    "button",
    "dd",
    "details",
    "dialog",
    "div",
    "dl",
    "dt",
    "fieldset",
    "figcaption",
    "figure",
    "footer",
    "form",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "header",
    "hr",
    "label",
    "legend",
    "li",
    "main",
    "nav",
    "ol",
    "option",
    "p",
    "pre",
    "section",
    "select",
    "summary",
    "table",
    "td",
    "textarea",
    "th",
    "tr",
    "ul",
}


class _Leitor(HTMLParser):
    """O texto do conteúdo da tela, e só dele: dentro de `<main id="conteudo">`, fora da barra, do
    título da página, do cabeçalho de contexto, do que está `hidden` e da linha do Guia."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha, self.dentro_do_main, self.pulando, self.partes = [], None, None, []

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        classes = set((atributos.get("class") or "").split())
        if tag in _SEPARAM and self._lendo():
            self.partes.append(" ")
        if tag == "input":
            # O botão escondido não diz nada à pessoa (nit 5 da segunda revisão do #671).
            visivel = "hidden" not in atributos and not classes & _PULAR_CLASSES
            if self._lendo() and visivel and atributos.get("type") in ("submit", "button"):
                self.partes.append(f" {atributos.get('value') or ''} ")
            return
        if tag in _VAZIAS:
            return
        self.pilha.append(tag)
        if tag == "main" and atributos.get("id") == "conteudo" and self.dentro_do_main is None:
            self.dentro_do_main = len(self.pilha)
        if self.pulando is None and (
            tag in _PULAR_TAGS or "hidden" in atributos or classes & _PULAR_CLASSES
        ):
            self.pulando = len(self.pilha)

    def handle_endtag(self, tag):
        if tag in _VAZIAS or tag not in self.pilha:
            return
        while self.pilha:
            if self.pilha[-1] in _SEPARAM and self._lendo():
                self.partes.append(" ")
            fechada = self.pilha.pop()
            profundidade = len(self.pilha) + 1
            if self.pulando == profundidade:
                self.pulando = None
            if self.dentro_do_main == profundidade:
                self.dentro_do_main = -1
            if fechada == tag:
                break

    def handle_data(self, data):
        if self._lendo():
            self.partes.append(data)

    def _lendo(self):
        return bool(self.dentro_do_main and self.dentro_do_main > 0) and self.pulando is None


def texto_visivel(conteudo):
    """O que a pessoa lê no conteúdo da tela, com o valor dos botões (R-007)."""
    leitor = _Leitor()
    leitor.feed(conteudo)
    leitor.close()
    return " ".join("".join(leitor.partes).split())


def _endereco(tutorial, indice, passo, edital):
    parametros = _parametros_da_rota(passo.tela)
    # O Edital e o Processo vêm do cenário; o que distingue a tela numa rota de várias (a etapa da
    # composição), do passo (achado 2 do code review do #671).
    conhecidos = {"edital_id": edital.id, "processo_id": edital.processo_id, **passo.parametros}
    faltam = sorted(parametros - set(conhecidos))
    if faltam:
        # R-006: a GUIA-1 resolve o Edital e o Processo do cenário; a primeira leva acrescenta o
        # resto.
        return None, _linha(
            tutorial,
            f'a tela "{passo.tela}" pede {", ".join(faltam)}, '
            "que o Guia ainda não resolve no cenário",
            indice,
        )
    try:
        return reverse(passo.tela, kwargs={p: conhecidos[p] for p in parametros}), None
    except NoReverseMatch:
        # Um valor que o conversor da rota recusa (`etapa = "cron grama"`) é reprovação, e não
        # erro do teste (nit 6 da segunda revisão do #671).
        valores = ", ".join(f"{nome}={valor!r}" for nome, valor in passo.parametros.items())
        return None, _linha(
            tutorial, f'a tela "{passo.tela}" não aceita {valores or "o Edital do cenário"}', indice
        )


def nas_telas(client, tutorial, edital, identificar):
    """Cada papel de cada passo alcança a tela e lê cada rótulo (FR-10711, FR-10712).

    Chame-a já com a configuração de produção posta (`producao.como_em_producao`), e com o cenário
    do tutorial montado: `edital` é o Edital dele.
    """
    falhas = []
    for indice, passo in enumerate(tutorial.passos, start=1):
        url, falha = _endereco(tutorial, indice, passo, edital)
        if falha:
            falhas.append(falha)
            continue
        for papel in tutorial.papeis_do(passo):
            nome = catalogo.nome_do_papel(papel)
            if papel not in ATORES:
                falhas.append(
                    _linha(tutorial, f"o Guia não sabe quem exerce {nome} nos cenários", indice)
                )
                continue
            identificar(client, *ATORES[papel])
            resposta = client.get(url)
            if resposta.status_code != 200:
                falhas.append(
                    _linha(
                        tutorial,
                        f'{nome} não alcança "{passo.tela}" no {tutorial.cenario} '
                        f"(resposta {resposta.status_code})",
                        indice,
                    )
                )
                continue
            texto = texto_visivel(resposta.content.decode())
            for rotulo in passo.rotulos:
                if rotulo not in texto:
                    falhas.append(
                        _linha(
                            tutorial,
                            f"«{rotulo}» não está na tela para {nome} no {tutorial.cenario}",
                            indice,
                        )
                    )
    return falhas
