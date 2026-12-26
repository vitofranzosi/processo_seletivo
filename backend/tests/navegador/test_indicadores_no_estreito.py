"""Os indicadores ficam dois por linha dentro de um cartão no celular (P-1 da `175`; 225).

Medidos no navegador porque a conta é de largura: num celular de 375 px sobram 290 dentro do cartão,
e com o mínimo de 9rem a grade pedia 300 e empilhava um por linha.
"""

import pytest
from django.urls import reverse

pytest.importorskip("playwright")

from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402

INDICADORES = """largura => {
  const lista = document.createElement('ul');
  lista.className = 'resumo';
  lista.style.setProperty('width', largura);
  for (const rotulo of ['ofertadas', 'ocupadas', 'remanescentes', 'candidatos']) {
    const item = document.createElement('li');
    item.innerHTML = '<strong>12</strong> ' + rotulo;
    lista.append(item);
  }
  document.querySelector('main').append(lista);
  const itens = [...lista.children];
  return {
    linhas: new Set(itens.map(i => i.offsetTop)).size,
    vaza: itens.some(i => i.scrollWidth > i.clientWidth),
  };
}"""


@pytest.mark.django_db(transaction=True)
def test_dois_por_linha_no_cartao_do_celular_e_um_quando_nao_cabem(
    navegador, live_server, settings, request
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    tela = Tela(navegador, live_server, request.node.name)
    try:
        pagina = tela.gestao("gestora", ["gestor"], viewport=CELULAR)
        pagina.goto(live_server.url + reverse("interface:lista"))
        assert pagina.evaluate(INDICADORES, "290px") == {"linhas": 2, "vaza": False}
        assert pagina.evaluate(INDICADORES, "240px") == {"linhas": 4, "vaza": False}
    finally:
        tela.fechar()
