"""Um `select` da Retificação tem uma opção por valor (auditoria de 17/12/2026, B10).

A linha da Retificação acrescentava sempre a sua opção vazia, rotulada "Sem restrição", e as listas
do efeito do desfecho, do efeito da ausência e da regra de deliberação já traziam a delas. Saíam
duas opções de valor `""`, as duas marcadas: `retificacao.js`, que compara opção a opção com o que o
servidor declarou, abria a tela dizendo "9 campos alterados" num Edital de três Etapas, e o servidor
respondia "Nenhum campo foi alterado". Pior que o contador: "Sem restrição" prometia, na Etapa
restrita e eliminatória, o contrário do que o vazio grava.

A varredura é sobre **todo** `select` da tela, e não sobre os três campos que a auditoria achou: a
próxima lista que nascer com a sua opção vazia repete o defeito em outro campo.
"""

from collections import Counter
from html.parser import HTMLParser

import pytest
from django.urls import reverse

from processo_seletivo.interface.retificacao import campos_editaveis
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from tests.fixtures.alcance import rascunho_com_alcance
from tests.fixtures.publicacao import publish_original
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

SEED = 1717


class _Selects(HTMLParser):
    """Cada `select` do formulário, com as suas opções: valor, rótulo e se veio marcada."""

    def __init__(self):
        super().__init__()
        self.selects = {}
        self._atual = None
        self._opcao = None

    def handle_starttag(self, tag, attrs):
        atributos = dict(attrs)
        if tag == "select":
            self._atual = atributos.get("name") or atributos.get("id")
            self.selects[self._atual] = []
        elif tag == "option" and self._atual is not None:
            self._opcao = [atributos.get("value", ""), "", "selected" in atributos]
            self.selects[self._atual].append(self._opcao)

    def handle_data(self, data):
        if self._opcao is not None:
            self._opcao[1] += data

    def handle_endtag(self, tag):
        if tag == "option":
            self._opcao = None
        elif tag == "select":
            self._atual = None


@pytest.fixture
def edital(api_client, manager_headers):
    """O Edital da 163: a Heteroidentificação restrita a PPI, eliminatória, efeito não declarado."""
    return publish_original(
        api_client,
        {**manager_headers, "HTTP_IDEMPOTENCY_KEY": f"opcao-vazia-{SEED}"},
        {
            "institutionalCode": f"PS-2026-{SEED}",
            "title": f"Processo {SEED}",
            "firstEdital": {
                "number": str(SEED),
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {SEED}",
            },
        },
        draft=rascunho_com_alcance(SEED),
    )


def _selects(client, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    resposta = client.get(reverse("interface:retificar", args=[edital.id]))
    assert resposta.status_code == 200
    leitor = _Selects()
    leitor.feed(resposta.content.decode())
    assert leitor.selects, "a tela da Retificação não desenhou nenhum select"
    return leitor.selects


def test_nenhum_select_repete_valor_nem_marca_duas_opcoes(client, seletor_ligado, edital):
    """Valor repetido é o defeito; duas marcadas é o que o contador lia como alteração."""
    repetidos = {}
    marcadas_demais = {}
    for nome, opcoes in _selects(client, edital).items():
        contagem = Counter(valor for valor, _, _ in opcoes)
        duplicados = [valor for valor, vezes in contagem.items() if vezes > 1]
        if duplicados:
            repetidos[nome] = duplicados
        if sum(1 for _, _, marcada in opcoes if marcada) > 1:
            marcadas_demais[nome] = [rotulo.strip() for _, rotulo, marcada in opcoes if marcada]

    assert not repetidos, f"select com valor repetido: {repetidos}"
    assert not marcadas_demais, f"select com mais de uma opção marcada: {marcadas_demais}"


def test_o_vazio_do_efeito_diz_o_que_grava(client, seletor_ligado, edital):
    """ "Sem restrição" não é rótulo de nenhum campo da Etapa: o vazio ali tem nome próprio."""
    vigente = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
    referencias = {
        campo["chave"]: f"campo:{campo['referencia']}"
        for grupo in campos_editaveis(vigente.content)
        if grupo["nome"].endswith("Heteroidentificação")
        for campo in grupo["campos"]
    }
    selects = _selects(client, edital)

    def vazio(chave):
        return [rotulo.strip() for valor, rotulo, _ in selects[referencias[chave]] if valor == ""]

    assert vazio("unfavorableOutcomeEffect") == [
        "Não declarado (na Etapa restrita e eliminatória, lido como eliminação)"
    ]
    assert vazio("absenceEffect") == ["O mesmo efeito do desfecho desfavorável"]
    assert vazio("deliberationRule") == ["Não declarada"]


def test_o_resumo_diz_do_vazio_o_mesmo_que_o_campo():
    """A conferência não volta a prometer "sem restrição" onde a opção já não promete."""
    from processo_seletivo.interface.retificacao import ROTULOS_DO_VAZIO_DA_ETAPA, _exibir

    campo = {
        "chave": "unfavorableOutcomeEffect",
        "tipo": "referencia",
        "opcoes": (("ELIMINATION", "É eliminado do processo seletivo"),),
        "rotulo_do_vazio": ROTULOS_DO_VAZIO_DA_ETAPA["unfavorableOutcomeEffect"],
    }

    assert _exibir(None, campo) == ROTULOS_DO_VAZIO_DA_ETAPA["unfavorableOutcomeEffect"]
    assert _exibir(None, {**campo, "rotulo_do_vazio": ""}) == "sem restrição"
