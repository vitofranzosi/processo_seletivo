"""Os guardiões do Guia (203, camada 3 da GOV-1): o que o tutorial cita existe, e produção o tem.

Cada função devolve a lista de reprovações, uma linha cada, no formato `‹id›, passo ‹n›: ‹o que
falta›` (FR-10717) — vazia quando o tutorial passa. Os testes do catálogo da release e os do
demonstrativo chamam as mesmas funções: o demonstrativo prova que elas reprovam.

**O que estes guardiões provam**: que a tela, o papel, o rótulo, o cenário e a configuração citados
existem, e que produção os tem. **O que não provam**: que a instrução ensina a tarefa certa, na
ordem certa. Isso é a leitura da equipe (FR-10742, FR-10743).
"""

import html
import re
from pathlib import Path

from django.urls import get_resolver, reverse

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
        if _parametros_da_rota(passo.tela) is None:
            falhas.append(_linha(tutorial, f'a tela "{passo.tela}" não existe na gestão', indice))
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

_INVISIVEL = re.compile(r"<(script|style|svg)\b.*?</\1>|<!--.*?-->", re.S | re.I)
_BOTAO = re.compile(r"<input\b[^>]*\btype=\"(?:submit|button)\"[^>]*>", re.I)
_VALOR = re.compile(r'\bvalue="([^"]*)"', re.I)


def texto_visivel(conteudo):
    """O texto que a pessoa lê: sem script, estilo, ícone e comentário, mais o valor dos botões
    (R-007)."""
    limpo = _INVISIVEL.sub(" ", conteudo)
    valores = [v for botao in _BOTAO.findall(limpo) for v in _VALOR.findall(botao)]
    texto = re.sub(r"<[^>]+>", " ", limpo)
    return " ".join(html.unescape(" ".join([texto, *valores])).split())


def _endereco(tutorial, indice, passo, edital):
    parametros = _parametros_da_rota(passo.tela)
    conhecidos = {"edital_id": edital.id, "processo_id": edital.processo_id}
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
    return reverse(passo.tela, kwargs={p: conhecidos[p] for p in parametros}), None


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
