"""O Cronograma no navegador: prévia, olho, ordenação e foco (144, T026 e T029).

O que só existe com o DOM de verdade — os cartões que mudam de lugar, a tabela que acompanha cada
gesto antes de gravar, e o foco **depois** de os observadores da lista responderem. As regras puras
estão em `tests/javascript/cronograma.test.js`; as travessias do servidor, em
`tests/interface/test_cronograma_visibilidade.py`.
"""

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from processo_seletivo.editais.models.cronograma import EventoCronograma  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402
from tests.interface.conftest import (  # noqa: E402, F401
    com_etapas,
    edital,
    seletor_ligado,
)
from tests.interface.test_fluxo import texto_do_pdf  # noqa: E402
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    sem_rolagem_horizontal,
)

pytestmark = pytest.mark.django_db(transaction=True)

INSCRICOES = "Período de inscrições"
PROVA = "Aplicação da prova"
RESULTADO = "Divulgação do resultado"
MESA = {"width": 1440, "height": 900}


@pytest.fixture
def tela(navegador, live_server, seletor_ligado, request):  # noqa: F811
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


def abrir(tela, edital, etapa="cronograma", viewport=MESA):  # noqa: F811
    pagina = tela.gestao("ana.elaboradora", ["elaborador"], viewport=viewport)
    pagina.goto(tela.servidor.url + reverse("interface:compor-etapa", args=[edital.id, etapa]))
    return pagina


def acrescentar(pagina, tipo, descricao, inicio):
    cartoes = pagina.locator("fieldset.evento")
    quantos = cartoes.count()
    pagina.get_by_role("button", name="Acrescentar Evento").click()
    expect(cartoes).to_have_count(quantos + 1)
    novo = cartoes.nth(quantos)
    # Linha nova continua recebendo o foco: a D-010 separa mover de acrescentar, e não o apaga.
    expect(novo.get_by_label("Tipo")).to_be_focused()
    novo.get_by_label("Tipo").fill(tipo)
    novo.get_by_label("Descrição").fill(descricao)
    novo.get_by_label("Início").fill(inicio)
    return novo


def previa(pagina):
    return pagina.get_by_role("region", name="O Cronograma em uma olhada")


def linhas(pagina):
    """O nome de cada linha da prévia, na ordem, conferido contra os cartões."""
    nomes = previa(pagina).locator("tbody th").all_inner_texts()
    cartoes = pagina.locator("fieldset.evento").get_by_label("Descrição")
    assert nomes == [campo.input_value() for campo in cartoes.all()]
    return nomes


def cartao(pagina, posicao):
    return pagina.locator("fieldset.evento").nth(posicao)


@pytest.mark.parametrize("viewport", [MESA, CELULAR], ids=["1440", "375"])
def test_a_jornada_do_cronograma(tela, client, com_etapas, viewport):  # noqa: F811
    """SC-1590, SC-1585: três Eventos, um oculto, uma data mudada, ordenar, gravar, e o PDF."""
    pagina = abrir(tela, com_etapas, viewport=viewport)
    contagem = previa(pagina).locator("[data-contagem]")
    expect(contagem).to_have_text("1 evento · 1 no PDF")
    ordenar = pagina.get_by_role("button", name="Ordenar por data de início")
    expect(ordenar).to_be_disabled()

    pedidos = []
    acrescentar(pagina, "Prova objetiva", PROVA, "2026-11-12T08:00")
    acrescentar(pagina, "Resultado final", RESULTADO, "2026-11-20T14:00")
    expect(contagem).to_have_text("3 eventos · 3 no PDF")
    pagina.on("request", lambda pedido: pedidos.append(pedido.url))

    # O Evento vinculado à Etapa é o que se oculta: ocultar não é desativar.
    cartao(pagina, 0).get_by_role("button", name="Ocultar do PDF").click()
    expect(contagem).to_have_text("3 eventos · 2 no PDF · 1 oculto")
    expect(previa(pagina).locator("tbody tr").first).to_contain_text("Oculto")
    tela.capturar(pagina, "um-oculto")

    # Mudar a data não move nada sozinho (FR-5124); a prévia já mostra a data nova.
    cartao(pagina, 2).get_by_label("Início").fill("2026-09-01T10:00")
    assert linhas(pagina) == [INSCRICOES, PROVA, RESULTADO]
    expect(previa(pagina)).to_contain_text("01/09/2026 10:00")

    ordenar.click()
    expect(pagina.get_by_text("3 Eventos mudaram de posição.")).to_be_visible()
    assert linhas(pagina) == [RESULTADO, INSCRICOES, PROVA]
    assert pagina.locator('[name$="-order"]').evaluate_all("c => c.map(x => x.value)") == [
        "1",
        "2",
        "3",
    ]
    ordenar.click()
    expect(pagina.get_by_text("Os Eventos já estão em ordem de início.")).to_be_visible()
    assert pedidos == [], "nada disto vai ao servidor"
    tela.capturar(pagina, "ordenado")
    sem_rolagem_horizontal(pagina)

    pagina.get_by_role("button", name="Salvar", exact=False).first.click()
    pagina.wait_for_load_state()
    gravados = EventoCronograma.objects.filter(cronograma__edital=com_etapas).order_by("order")
    assert list(gravados.values_list("description", "shown_in_pdf")) == [
        (RESULTADO, True),
        (INSCRICOES, False),
        (PROVA, True),
    ]
    pagina.goto(
        tela.servidor.url + reverse("interface:compor-etapa", args=[com_etapas.id, "cronograma"])
    )
    assert linhas(pagina) == [RESULTADO, INSCRICOES, PROVA]
    expect(previa(pagina).locator("[data-contagem]")).to_have_text(
        "3 eventos · 2 no PDF · 1 oculto"
    )

    documento = texto_do_pdf(
        client.get(reverse("interface:previa-documento", args=[com_etapas.id]))
    ).splitlines()
    assert RESULTADO in documento and PROVA in documento
    assert INSCRICOES not in documento


def test_ordenar_e_as_setas_deixam_o_foco_no_botao(tela, com_etapas):  # noqa: F811
    """FR-5125, FR-5127: só com o teclado, e lido depois de os observadores responderem."""
    pagina = abrir(tela, com_etapas)
    acrescentar(pagina, "Resultado final", RESULTADO, "2026-09-20T14:00")
    acrescentar(pagina, "Prova objetiva", PROVA, "2026-09-12T08:00")
    ordenar = pagina.get_by_role("button", name="Ordenar por data de início")
    # Uma volta do laço de eventos: as entregas dos observadores são microtarefas e já aconteceram.
    respirar = "() => new Promise(pronto => setTimeout(pronto, 0))"

    ordenar.focus()
    pagina.keyboard.press("Enter")
    pagina.evaluate(respirar)
    expect(ordenar).to_be_focused()
    assert linhas(pagina) == [PROVA, RESULTADO, INSCRICOES]

    # Duas posições com a mesma seta, sem voltar a ela entre um passo e outro.
    subir = cartao(pagina, 2).get_by_role("button", name="Subir")
    subir.focus()
    pagina.keyboard.press("Enter")
    pagina.evaluate(respirar)
    expect(cartao(pagina, 1).get_by_role("button", name="Subir")).to_be_focused()
    pagina.keyboard.press("Enter")
    pagina.evaluate(respirar)
    assert linhas(pagina) == [INSCRICOES, PROVA, RESULTADO]
    # Na ponta, "Subir" se desabilita e o foco fica no par dela, no mesmo cartão.
    expect(cartao(pagina, 0).get_by_role("button", name="Descer")).to_be_focused()

    descer = cartao(pagina, 0).get_by_role("button", name="Descer")
    descer.focus()
    pagina.keyboard.press("Enter")
    pagina.evaluate(respirar)
    expect(cartao(pagina, 1).get_by_role("button", name="Descer")).to_be_focused()


def test_remover_ocultar_todos_e_data_incompleta(tela, com_etapas):  # noqa: F811
    """SC-1587: os casos-limite da prévia, e o foco que a remoção já devolvia."""
    pagina = abrir(tela, com_etapas)
    novo = acrescentar(pagina, "Resultado final", RESULTADO, "2026-09-20T14:00")
    novo.get_by_label("Início").fill("")
    expect(previa(pagina)).to_contain_text("sem data de início")
    # Vazio, o Evento vai ao fim, e o campo dele continua vazio.
    novo.get_by_role("button", name="Subir").click()
    pagina.get_by_role("button", name="Ordenar por data de início").click()
    expect(pagina.get_by_text("1 Evento sem data de início ficou no fim.")).to_be_visible()
    assert linhas(pagina) == [INSCRICOES, RESULTADO]
    expect(cartao(pagina, 1).get_by_label("Início")).to_have_value("")

    for posicao in (0, 1):
        cartao(pagina, posicao).get_by_role("button", name="Ocultar do PDF").click()
    ressalva = previa(pagina).locator("[data-ressalva]")
    expect(ressalva).to_have_text("Nenhum Evento sai no PDF: a seção Cronograma não será impressa.")

    pagina.on("dialog", lambda dialogo: dialogo.accept())
    for restantes in (1, 0):
        cartao(pagina, restantes).get_by_role("button", name="Remover este Evento").click()
        expect(pagina.locator("fieldset.evento")).to_have_count(restantes)
    expect(ressalva).to_have_text("Nenhum Evento no Cronograma ainda.")
    expect(previa(pagina).locator("table")).to_be_hidden()
    expect(pagina.get_by_role("button", name="Acrescentar Evento")).to_be_focused()


def test_em_somente_leitura_a_previa_aparece_sem_controles(tela, com_etapas):  # noqa: F811
    """FR-5135: quem homologa lê a mesma prévia, e não vê o que não pode acionar."""
    pagina = tela.gestao("hugo.homologador", ["homologador"], viewport=MESA)
    pagina.goto(
        tela.servidor.url + reverse("interface:compor-etapa", args=[com_etapas.id, "cronograma"])
    )
    expect(previa(pagina)).to_contain_text("1 evento · 1 no PDF")
    expect(previa(pagina)).to_contain_text(INSCRICOES)
    expect(pagina.get_by_role("button", name="Ordenar por data de início")).to_have_count(0)
