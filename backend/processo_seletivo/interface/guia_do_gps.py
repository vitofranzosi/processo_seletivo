"""A página Guia do GPS (203, FR-10720 a FR-10726).

**Toda identidade da gestão vê todos os tutoriais** (`Q-GUIA-2`, alternativa A): ler um tutorial
não dá acesso a nada, e numa equipe pequena saber como o outro papel trabalha é saber a quem pedir.
O filtro pelo papel é escolha da pessoa, e a página não lê os papéis dela para escolher o que
mostrar (FR-10722). **Não há 404** nem gravação: é leitura de um arquivo da release, e filtro
inválido cai em "todos".
"""

from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.guia import catalogo
from processo_seletivo.interface import identidade, navegacao


def filtrar(tutoriais, busca="", papel=""):
    """Os tutoriais em que estão **todas** as palavras da busca, e que o papel pratica (R-009)."""
    palavras = catalogo.normalizar(busca).split()
    achados = []
    for tutorial in tutoriais:
        if papel and papel not in tutorial.papeis:
            continue
        onde = catalogo.normalizar(
            " ".join([tutorial.titulo, tutorial.resumo, *tutorial.palavras_de_busca])
        )
        if all(palavra in onde for palavra in palavras):
            achados.append(tutorial)
    return achados


def _passo(passo, ator):
    secao = navegacao.secao_da_rota(passo.tela)
    return {
        "texto": passo.texto,
        # Só tela que é seção da barra tem nome e link aqui; a de um Edital o texto diz onde,
        # porque o Guia não sabe de qual Edital se trata (FR-10724).
        "secao": secao.rotulo if secao else "",
        "abrir": reverse(secao.rota) if secao and secao.alcanca(ator) else "",
    }


def _tutorial(tutorial, ator, documentacao, cenarios, aberto):
    cenario = cenarios.get(tutorial.cenario)
    return {
        "t": tutorial,
        "quem": [catalogo.nome_do_papel(p) for p in tutorial.papeis],
        "passos": [_passo(passo, ator) for passo in tutorial.passos],
        "cenario": f"{tutorial.cenario} — {cenario.nome}" if cenario else tutorial.cenario,
        "para_entender": f"{documentacao}#{tutorial.documentacao}" if tutorial.documentacao else "",
        "aberto": tutorial.id == aberto,
    }


def endereco(tutorial_id):
    """O endereço de um tutorial: aberto, e a página rolada até ele (FR-10725)."""
    return f"{reverse('interface:guia')}?abrir={tutorial_id}#tutorial-{tutorial_id}"


@require_http_methods(["GET"])
def guia(request):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    from processo_seletivo.treinamento.catalogo import POR_CODIGO

    disponiveis = catalogo.disponiveis()
    papeis = list(dict.fromkeys(p for t in disponiveis for p in t.papeis))
    papel = request.GET.get("papel", "")
    if papel not in papeis:
        papel = ""
    busca = " ".join(request.GET.get("q", "").split())
    achados = filtrar(disponiveis, busca, papel)
    documentacao = reverse("interface:documentacao")
    return render(
        request,
        "interface/guia_do_gps.html",
        {
            "vazio": not disponiveis,
            "tutoriais": [
                _tutorial(t, ator, documentacao, POR_CODIGO, request.GET.get("abrir", ""))
                for t in achados
            ],
            "papeis": [
                {
                    "chave": chave,
                    "nome": catalogo.nome_do_papel(chave),
                    "quantidade": sum(1 for t in disponiveis if chave in t.papeis),
                }
                for chave in papeis
            ],
            "papel": papel,
            "busca": busca,
            "filtrado": bool(busca or papel),
        },
    )
