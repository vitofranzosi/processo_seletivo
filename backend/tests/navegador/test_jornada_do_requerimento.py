"""O Requerimento de Matrícula dentro da jornada, num navegador de verdade (189, FR-9130).

**A definição de pronto desta feature é esta jornada.** Num Edital que pede o Requerimento no ato da
inscrição, a pessoa vai da vitrine ao comprovante usando só o que as páginas oferecem: nenhum
endereço digitado depois da vitrine, nenhum Voltar do navegador, nenhum atalho de estado nas etapas.
A auditoria de 15/12/2026 achou o contrário — depois de enviar o Requerimento, a página não tinha
saída, e a pessoa precisava do Voltar.

**A convocação também**, com a atualização em ato único: guardar volta à convocação, cancelar não
muda nada, e enviar a atualização não desfaz a obrigação cumprida (FR-9111, FR-9115, FR-9120).

A 375, 768 e 1280 px. O Firefox e o WebKit não estão no CI (só o Chromium é instalado); a limitação
está no relatório de validação da 189.
"""

import os
import re
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.core import mail  # noqa: E402

from tests.fixtures import jornada_do_convocado as jornada  # noqa: E402
from tests.fixtures.requerimento import publicar_com_requerimento  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

CONFERIR = "Conferir o Requerimento de Matrícula enviado"
INTERMEDIARIO = {"width": 768, "height": 1024}
LARGURAS = {"375": CELULAR, "768": INTERMEDIARIO, "1280": DESKTOP}
PDF = {"name": "documento.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4\nteste"}
CAMPOS = {
    "data_de_nascimento": "1990-03-14",
    "nacionalidade": "BRASIL",
    "uf_natal": "ES",
    "municipio_natal": "Vitória",
    "sexo": "F",
    "cor_raca": "PARDA",
    "estado_civil": "SOLTEIRO",
    "nome_da_mae": "Maria da Silva",
    "rg": "1234567",
    "rg_orgao_emissor": "SSP-ES",
    "rg_expedido_em": "2015-06-01",
    "telefone_celular": "(27) 99999-0000",
    "renda_por_pessoa_faixa": "DE_0_5_A_1",
    "cep": "29040860",
    "logradouro": "Rua Barão de Mauá",
    "numero": "30",
    "bairro": "Jucutuquara",
    "municipio": "Vitória",
    "uf": "ES",
}


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


def so_a_tela(tela, pagina, rotulo):
    """A captura da área visível, e não da página inteira: é a prova da UX-1142."""
    pasta = os.getenv("NAVEGADOR_CAPTURAS")
    if pasta:
        destino = Path(pasta) / f"{tela._caso}-{rotulo}.png"
        destino.parent.mkdir(parents=True, exist_ok=True)
        pagina.screenshot(path=str(destino))


CONFERENCIA = "Confira antes de enviar"


def preencher(pagina, campos, *, sem_script=False):
    """O que houver nesta página, na ordem dela. Desde a `246`, uma parte por vez."""
    for nome, valor in campos.items():
        alvo = pagina.locator(f"#{nome}")
        if not alvo.count():
            continue
        if nome in ("municipio", "uf") and "cep" in campos and not sem_script:
            # Quem os preenche é o CEP, e os dois ficam fechados (245).
            expect(alvo).to_have_value(valor)
            continue
        recolhido = alvo.locator("xpath=ancestor::details[not(@open)]/summary")
        if recolhido.count():
            recolhido.click()
        if nome == "municipio_natal":
            # O seletor chega com a lista das cidades, que vem depois do estado.
            expect(alvo).to_be_enabled()
        if alvo.get_attribute("type") == "radio":
            pagina.locator(f"[name={nome}][value={valor}]").check()
        elif alvo.evaluate("e => e.tagName") == "SELECT":
            alvo.select_option(valor)
        else:
            alvo.fill(valor)
        if nome == "cep":
            expect(pagina.locator("#logradouro")).to_be_visible()


def percorrer(pagina, campos, *, ao_responder=None, sem_script=False):
    """Responde e continua, parte por parte, até a conferência."""
    titulo = pagina.locator("#titulo-da-parte")
    while (atual := titulo.inner_text()) != CONFERENCIA:
        preencher(pagina, campos, sem_script=sem_script)
        if ao_responder:
            ao_responder(atual)
        # "Continuar", e na última parte "Conferir respostas": o botão diz para onde leva.
        pagina.locator("[name=continuar]").click()
        expect(titulo).not_to_have_text(atual)


def entrar(pagina, email):
    """O acesso pelo código, como a pessoa faz: e-mail, código recebido, Entrar."""
    mail.outbox.clear()
    pagina.get_by_label("Seu e-mail").fill(email)
    pagina.get_by_role("button", name="Receber código de acesso").click()
    codigo = re.search(r"\b(\d{6})\b", mail.outbox[-1].body).group(1)
    pagina.get_by_label("Código de seis dígitos").fill(codigo)
    pagina.get_by_role("button", name="Entrar", exact=True).click()


def anexar_os_documentos(pagina):
    """Um arquivo por documento, esperando cada troca do bloco antes do próximo envio."""
    entradas = pagina.locator("#documentos input[type=file]")
    identificadores = [entradas.nth(i).get_attribute("id") for i in range(entradas.count())]
    for enviados, identificador in enumerate(identificadores, start=1):
        campo = pagina.locator(f"#{identificador}")
        campo.set_input_files(PDF)
        campo.locator("xpath=ancestor::form").get_by_role("button", name="Anexar").click()
        expect(pagina.locator("#documentos li.requisito.completo")).to_have_count(enviados)
    # Tudo anexado, e a inscrição ainda por enviar (211, FR-11560, FR-11561): o verde de concluído
    # saiu daqui de propósito.
    resumo = pagina.locator("#resumo-documentos")
    expect(resumo).to_contain_text("documentos obrigatórios estão anexados.")
    expect(resumo).to_contain_text("A inscrição ainda não foi enviada.")


@pytest.mark.parametrize("largura", list(LARGURAS))
def test_da_vitrine_ao_comprovante_sem_o_voltar(
    tela, api_client, manager_headers, process_payload, candidatos_registrados, largura
):
    """FR-9130, SC-3151 — e, no caminho, FR-9102, FR-9103, FR-9106, FR-9109, UX-1142, UX-1143."""
    edital = publicar_com_requerimento(
        api_client, manager_headers, process_payload, "AT_ENROLLMENT"
    )
    pagina = tela._nova(LARGURAS[largura])

    # A entrada normal: a vitrine. É o único endereço digitado da jornada.
    pagina.goto(tela.servidor.url + "/selecoes/")
    pagina.locator(f"main a[href='/selecoes/{edital.id}/']").first.click()
    pagina.get_by_role("button", name="Inscrever-se nesta vaga").first.click()
    entrar(pagina, "m@ex.br")
    pagina.get_by_role("button", name="Inscrever-se nesta vaga").first.click()
    expect(pagina.get_by_role("heading", name="Sua inscrição", exact=True)).to_be_visible()
    tela.capturar(pagina, "inscricao")

    # O título visível não diz que a página está pronta: quem guarda a escolha na hora é o
    # `modalidade.js`, carregado com `defer`, e escolher antes de ele rodar não dispara nada — a
    # opção fica marcada e a página não recarrega. No CI de 18/12 isso derrubou três PRs que não
    # tocavam o portal. Os scripts com `defer` rodam antes do DOMContentLoaded: é esse o sinal.
    pagina.wait_for_load_state("domcontentloaded")
    modalidade = pagina.locator("select#modalidade")
    if modalidade.count() and modalidade.input_value() == "":
        modalidade.select_option(index=1)
        expect(pagina.get_by_text("Escolha guardada.")).to_be_visible()
    anexar_os_documentos(pagina)

    # O telefone é exigido para seguir desde a `206`: sem ele o navegador segura a pessoa nesta
    # tela, e a revisão que este caso quer ver não chega. Digitado como se digita, só os dígitos.
    pagina.locator("#telefone").fill("27999990000")
    expect(pagina.locator("#telefone")).to_have_value("(27) 99999-0000")

    # A revisão antes do Requerimento: diz o que falta e leva até ele (FR-9109).
    pagina.get_by_role("button", name="Revisar inscrição").click()
    expect(pagina.get_by_text("Falta enviar: Requerimento de Matrícula.")).to_be_visible()
    expect(pagina.get_by_role("button", name="Enviar inscrição")).to_have_count(0)
    tela.capturar(pagina, "revisao-com-o-requerimento-pendente")
    pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula").click()

    # O Requerimento, dentro da etapa 1 e com o caminho de volta (FR-9105, FR-9106).
    expect(pagina.get_by_text("Etapa 1 de 3")).to_be_visible()
    expect(pagina.get_by_role("link", name="← Voltar à sua inscrição")).to_be_visible()
    tela.capturar(pagina, "requerimento-a-preencher")
    pagina.locator("#nome_da_mae").fill("Maria da Silva")
    pagina.get_by_role("button", name="Salvar e sair").click()

    # Salvar e sair volta à inscrição, ao cartão, dizendo que não enviou (FR-9103).
    expect(pagina).to_have_url(re.compile(r"/inscricoes/[^/]+/#requerimento$"))
    expect(pagina.get_by_text("Ele ainda não foi enviado.")).to_be_in_viewport()
    tela.capturar(pagina, "inscricao-depois-de-guardar")
    pagina.get_by_role("link", name="Continuar o requerimento").click()

    percorrer(pagina, CAMPOS, ao_responder=lambda parte: tela.capturar(pagina, parte))
    tela.capturar(pagina, "conferencia")
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar requerimento").click()

    # Enviar volta à inscrição; a mensagem e o próximo passo juntos na tela (FR-9102, UX-1142).
    expect(pagina).to_have_url(re.compile(r"/inscricoes/[^/]+/#requerimento$"))
    mensagem = pagina.get_by_text("Requerimento de Matrícula enviado. Agora revise e envie")
    expect(mensagem).to_be_in_viewport()
    revisar = pagina.get_by_role("button", name="Revisar inscrição")
    expect(revisar).to_be_in_viewport()
    so_a_tela(tela, pagina, "inscricao-depois-de-enviar-so-a-tela")
    tela.capturar(pagina, "inscricao-depois-de-enviar")
    expect(pagina.get_by_text("✓ Inscrição enviada")).to_have_count(0)  # sem falsa conclusão
    revisar.click()

    # A revisão com o Requerimento entregue, e o envio da inscrição.
    expect(pagina.locator("section[aria-labelledby=requerimento-revisao]")).to_contain_text(
        "Enviado."
    )
    for campo in pagina.locator("input[name^=fato-]").all():
        campo.fill("1990-03-14" if campo.get_attribute("type") == "date" else "12")
    pagina.locator("#veracidade").check()
    pagina.locator("#ciencia").check()
    pagina.get_by_role("button", name="Enviar inscrição").click()

    expect(pagina.get_by_role("heading", name="Comprovante de inscrição")).to_be_visible()
    expect(pagina.get_by_text("✓ Inscrição enviada")).to_be_visible()
    tela.capturar(pagina, "comprovante")
    assert pagina.evaluate("document.documentElement.scrollWidth") <= LARGURAS[largura]["width"]


@pytest.mark.parametrize("largura", ["375", "1280"])
def test_na_convocacao_guardar_enviar_cancelar_e_atualizar(
    tela, gestor, api_client, manager_headers, process_payload, largura
):
    """FR-9111, FR-9115, FR-9116, FR-9117, FR-9120 e SC-3152, pela convocação."""
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    cenario = jornada.montar("B", fx)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[largura])
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{cenario.pessoa.id}/acompanhamento")

    pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula").first.click()
    expect(pagina.get_by_role("link", name="← Voltar à convocação")).to_be_visible()
    pagina.locator("#nome_da_mae").fill("Maria da Silva")
    pagina.get_by_role("button", name="Salvar e sair").click()

    expect(pagina).to_have_url(re.compile(r"/convocacao$"))
    expect(pagina.get_by_text("Ele ainda não foi enviado.")).to_be_visible()
    pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula").first.click()
    percorrer(pagina, CAMPOS)
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar requerimento").click()
    # De volta à convocação, que diz o próximo passo (246, FR-14814).
    expect(pagina).to_have_url(re.compile(r"/convocacao$"))
    expect(pagina.get_by_text("Requerimento de Matrícula enviado.").first).to_be_visible()

    # Conferir, mudar e cancelar: nada muda (FR-9116).
    pagina.get_by_role("link", name=CONFERIR).click()
    pagina.get_by_role("link", name="Conferir e atualizar").click()
    pagina.get_by_role("button", name="Editar contato e endereço").click()
    pagina.locator("#bairro").fill("Mudei e desisti")
    pagina.get_by_role("link", name="Cancelar").click()
    pagina.get_by_role("link", name="Voltar à convocação", exact=True).click()
    expect(
        pagina.get_by_role("link", name="Conferir o Requerimento de Matrícula enviado")
    ).to_be_visible()
    expect(pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula")).to_have_count(
        0
    )

    # Enviar a atualização, com o aceite, num ato só (FR-9117), e a obrigação continua cumprida.
    pagina.get_by_role("link", name=CONFERIR).click()
    pagina.get_by_role("link", name="Conferir e atualizar").click()
    pagina.get_by_role("button", name="Editar contato e endereço").click()
    pagina.locator("#bairro").fill("Praia do Canto")
    pagina.get_by_role("button", name="Concluir a mudança").click()
    expect(pagina.locator(".mudou")).to_contain_text(
        re.compile("Alterado. Antes: .*, Jucutuquara, Vitória – ES")
    )
    pagina.locator("#aceite").check()
    tela.capturar(pagina, "conferir-e-atualizar")
    pagina.get_by_role("button", name="Enviar atualização").click()
    expect(pagina.get_by_text("Atualização do Requerimento de Matrícula enviada.")).to_be_visible()
    tela.capturar(pagina, "depois-de-atualizar")
    expect(pagina).to_have_url(re.compile(r"/convocacao$"))
    expect(
        pagina.get_by_role("link", name="Conferir o Requerimento de Matrícula enviado")
    ).to_be_visible()
    expect(pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula")).to_have_count(
        0
    )


def test_trocar_o_cep_troca_o_endereco_que_veio_dele(
    tela, gestor, api_client, manager_headers, process_payload
):
    """A rua do CEP anterior ficava com o município do novo — na digitação e no que já se guardou.

    O caso é de navegador porque o defeito morava entre os dois: o script não sabia o que a página
    já trazia do CEP, e a página não dizia.
    """
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    pessoa = jornada.montar("B", fx).pessoa
    pagina = tela.candidato(pessoa, viewport=DESKTOP)
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{pessoa.id}/acompanhamento")

    def informar(cep, rua, bairro, municipio):
        pagina.locator("#cep").fill(cep)
        pagina.locator("#numero").focus()
        expect(pagina.locator("#municipio")).to_have_value(municipio)
        expect(pagina.locator("#logradouro")).to_have_value(rua)
        expect(pagina.locator("#bairro")).to_have_value(bairro)
        expect(pagina.locator("#uf")).to_be_disabled()

    pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula").first.click()
    pagina.goto(pagina.url + "?parte=contato")
    pagina.wait_for_load_state("domcontentloaded")
    vitoria = ("29040-860", "Rua Barão de Mauá", "Jucutuquara", "Vitória")
    vila_velha = ("29100-010", "Avenida Champagnat", "Centro de Vila Velha", "Vila Velha")
    informar(*vila_velha)
    informar(*vitoria)
    pagina.get_by_role("button", name="Salvar e sair").click()

    # Guardado e reaberto, o endereço continua sendo do CEP — e sai com ele.
    pagina.get_by_role("link", name="Preencher o Requerimento de Matrícula").first.click()
    pagina.goto(pagina.url + "?parte=contato")
    pagina.wait_for_load_state("domcontentloaded")
    expect(pagina.locator("#logradouro")).to_have_value("Rua Barão de Mauá")
    informar(*vila_velha)
    expect(pagina.locator("#aviso-do-cep")).to_have_text(
        "Endereço encontrado. Confira a rua e o bairro."
    )
    # O que o CEP decide é texto, e não um campo que não se pode mudar (UX-4175).
    lido = pagina.locator("#municipio-do-cep")
    expect(lido).to_contain_text("Vila Velha – ES")
    expect(pagina.locator("#municipio")).to_be_hidden()
    expect(pagina.locator("#uf")).to_be_hidden()
    pagina.locator("#cep").fill("99999-999")
    expect(pagina.locator("#municipio")).to_be_editable()
    expect(pagina.locator("#uf")).to_be_enabled()
    expect(lido).to_be_hidden()
    informar(*vila_velha)
    tela.capturar(pagina, "endereco-depois-da-troca")


def test_a_nacionalidade_diz_o_que_se_pergunta(
    tela, gestor, api_client, manager_headers, process_payload
):
    """242, FR-14421, FR-14422: a UF é de quem nasceu aqui, e o país, do estrangeiro.

    E o caso inteiro: quem nasceu em Lisboa, sem RG, envia sem declarar nada falso (SC-7802).
    """
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    cenario = jornada.montar("B", fx)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS["1280"])
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{cenario.pessoa.id}/requerimento")
    uf, pais = pagina.locator("#uf_natal"), pagina.locator("#pais_da_nacionalidade")

    expect(uf).to_be_visible()
    expect(pais).to_be_hidden()
    pagina.locator("#nacionalidade").select_option("BRASILEIRA_DO_EXTERIOR")
    expect(uf).to_be_hidden()
    expect(pais).to_be_hidden()
    pagina.locator("#nacionalidade").select_option("ESTRANGEIRA")
    expect(uf).to_be_hidden()
    expect(pais).to_be_visible()
    tela.capturar(pagina, "242-estrangeiro")

    fora = ("uf_natal", "nacionalidade", "rg", "rg_orgao_emissor", "rg_expedido_em")
    pais.select_option(label="Portugal")
    respostas = {c: v for c, v in CAMPOS.items() if c not in fora}
    percorrer(pagina, {**respostas, "municipio_natal": "Lisboa"})
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar requerimento").click()

    expect(pagina.get_by_text("Requerimento de Matrícula enviado.").first).to_be_visible()
    pagina.get_by_role("link", name=CONFERIR).click()
    expect(pagina.get_by_text("Estrangeira: Portugal")).to_be_visible()
    expect(pagina.get_by_text("UF onde nasceu")).to_have_count(0)
    tela.capturar(pagina, "242-estrangeiro-enviado")
