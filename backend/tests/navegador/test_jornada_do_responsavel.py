"""O menor de 18 anos, do Requerimento ao aceite, pelas telas (242, Entrega 2).

Quatro jornadas: pelo GPS, no balcão, emancipada, e no Edital que dispensa a assinatura. Cada uma
com as duas pontas, a pessoa e a comissão. `NAVEGADOR_CAPTURAS=<pasta>` grava os passos.
"""

import re

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.urls import reverse  # noqa: E402

from tests.fixtures import documentos_da_convocacao as d  # noqa: E402
from tests.fixtures import forma_de_atender as a  # noqa: E402
from tests.fixtures import responsavel as r  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.navegador.test_jornada_do_atendimento import LARGURAS, fx, tela  # noqa: E402, F401
from tests.navegador.test_jornada_do_requerimento import CAMPOS, percorrer, preencher  # noqa: E402
from tests.navegador.test_jornada_dos_documentos_da_convocacao import (  # noqa: E402
    abrir_e_conferir,
    enviar_os_escolhidos,
    pagina_dos_documentos,
    pdfs,
    sem_rolagem_horizontal,
)

__all__ = ["pdfs"]

pytestmark = pytest.mark.django_db(transaction=True)
HELENA = "Helena Prado Nunes"
FALTA_A_CERTIDAO = "Certidão de nascimento"


def endereco(tela, rota, *args):  # noqa: F811
    return tela.servidor.url + reverse(rota, args=args)


def da_pessoa(tela, cenario):  # noqa: F811
    return endereco(
        tela, "interface:convocacao-da-pessoa", cenario.edital.id, MARCO, cenario.convocacao.id
    )


def responder(pagina, idade, *, emancipada=False, na_parte=None):
    """O Requerimento preenchido pela pessoa, com o responsável quando ele é pedido."""

    def o_responsavel(parte):
        if parte != "Responsável legal":
            return
        emancipacao = pagina.get_by_label("Sou uma pessoa emancipada")
        if emancipada:
            emancipacao.check()
            expect(pagina.locator("#responsavel_nome")).to_be_hidden()
            expect(pagina.locator("#aviso-da-assinatura")).to_be_hidden()
        else:
            if emancipacao.is_visible():
                emancipacao.uncheck()
            pagina.locator("#responsavel_nome").fill(HELENA)
            pagina.locator("#responsavel_cpf").fill("390.533.447-05")
            pagina.locator("#responsavel_vinculo").select_option(label="Mãe")
            pagina.locator("#responsavel_telefone").fill("(27) 98888-0000")
        if na_parte:
            na_parte()

    nascimento = r.nascimento(idade).strftime("%d/%m/%Y")
    percorrer(pagina, {**CAMPOS, "data_de_nascimento": nascimento}, ao_responder=o_responsavel)
    pagina.locator("#aceite").check()


def enviar_o_requerimento(pagina):
    pagina.get_by_role("button", name="Enviar requerimento").click()
    expect(pagina.get_by_text("Requerimento de Matrícula enviado.").first).to_be_visible()


def tentar_o_aceite(tela, pagina, cenario):  # noqa: F811
    """O que o seletor do desfecho oferece: o aceite, só quando cabe."""
    pagina.goto(da_pessoa(tela, cenario))
    opcoes = pagina.locator("select[name=especie]").first.locator("option").all_inner_texts()
    return any("Aceite" in opcao for opcao in opcoes)


def conferir(tela, gestao, cenario, requisito):  # noqa: F811
    """Abre a versão e a registra conforme, pela página dos documentos."""
    pagina_dos_documentos(gestao, tela.servidor, cenario.edital, cenario.convocacao)
    identidade = d.item(cenario.convocacao, requisito).id
    abrir_e_conferir(gestao, identidade, "CONFORME")
    return gestao.locator(f"#item-{identidade}")


@pytest.mark.parametrize("largura", [375, 1280])
def test_pelo_gps_a_mae_assina_e_a_comissao_confere(tela, fx, pdfs, largura):  # noqa: F811
    """US3, FR-14480: Caio sabe antes de começar, assina, envia, e só então é aceito."""
    cenario = r.montar(fx, f"nav-gps-{largura}")
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[largura])
    convocacao = endereco(tela, "portal:convocacao", cenario.pessoa.id)
    pagina.goto(convocacao)
    assinatura = pagina.locator(".cartao-do-documento", has_text=r.NOME)
    expect(assinatura).to_contain_text("seu responsável legal assina")
    expect(assinatura.locator("input[type=file]")).to_have_count(0)
    tela.capturar(pagina, f"242-gps-1-antes-{largura}")

    assinatura.get_by_role("link", name="envie o Requerimento de Matrícula").click()

    def anunciada():
        expect(pagina.locator("#aviso-da-assinatura")).to_contain_text("no prazo dela")
        sem_rolagem_horizontal(pagina)
        tela.capturar(pagina, f"242-gps-2-requerimento-{largura}")

    responder(pagina, 17, na_parte=anunciada)
    enviar_o_requerimento(pagina)

    pagina.goto(convocacao)
    expect(assinatura).to_contain_text(f"Peça a assinatura de {HELENA}")
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, f"242-gps-3-assinar-{largura}")
    with pagina.expect_download() as baixado:
        assinatura.get_by_role("link", name="Baixar o Requerimento para assinar").click()
    assert baixado.value.path().read_bytes().startswith(b"%PDF")

    gestao = tela.gestao("carlos", ["gestor"])
    assert not tentar_o_aceite(tela, gestao, cenario)
    expect(gestao.locator("body")).to_contain_text(r.NOME)
    tela.capturar(gestao, f"242-gps-4-comissao-aguarda-{largura}")

    for cartao, arquivo in (
        (assinatura, pdfs("assinado", b"assinado pela helena")),
        (
            pagina.locator(".cartao-do-documento", has_text=FALTA_A_CERTIDAO).first,
            pdfs("certidao", b"certidao"),
        ),
    ):
        cartao.locator("input[type=file]").set_input_files(arquivo)
    enviar_os_escolhidos(pagina)
    tela.capturar(pagina, f"242-gps-5-enviado-{largura}")

    cartao = conferir(tela, gestao, cenario, r.ASSINATURA)
    expect(cartao).to_contain_text(HELENA)
    expect(cartao).to_contain_text("390.533.447-05")
    expect(cartao).to_contain_text("O sistema não valida a assinatura.")
    expect(cartao).not_to_contain_text("Não se aplica")
    tela.capturar(gestao, f"242-gps-6-conferencia-{largura}")
    assert not tentar_o_aceite(tela, gestao, cenario)
    conferir(tela, gestao, cenario, d.CERTIDAO)
    assert tentar_o_aceite(tela, gestao, cenario)
    tela.capturar(gestao, f"242-gps-7-pode-aceitar-{largura}")


@pytest.mark.parametrize("largura", [375, 1280])
def test_no_balcao_a_assinatura_se_registra_a_parte(tela, fx, largura):  # noqa: F811
    """US4, FR-14462: Duda lê quem assina e onde; o "tudo recebido" não inclui a assinatura."""
    cenario = r.montar(fx, f"nav-balcao-{largura}", forma=a.PESSOALMENTE)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[largura])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    aviso = pagina.locator("#aviso-da-assinatura")
    no_local = "assina o documento no local"
    responder(pagina, 17, na_parte=lambda: expect(aviso).to_contain_text(no_local))
    enviar_o_requerimento(pagina)
    pagina.goto(endereco(tela, "portal:convocacao", cenario.pessoa.id))
    levar = pagina.locator("#o-que-levar")
    expect(levar).to_contain_text(f"{HELENA} precisa assinar o Requerimento")
    assert pagina.locator("input[type=file]").count() == 0
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, f"242-balcao-1-pessoa-{largura}")

    gestao = tela.gestao("carlos", ["gestor"])
    assert not tentar_o_aceite(tela, gestao, cenario)
    atos = gestao.locator(f"#convocacao-{cenario.convocacao.id}")
    expect(atos).to_contain_text("A assinatura do responsável precisa ser registrada")
    atos.locator("summary", has_text="Registrar recebimento").click()
    marca = atos.get_by_label("O responsável assinou, e eu conferi")
    expect(marca).not_to_be_checked()
    expect(atos).to_contain_text(HELENA)
    tela.capturar(gestao, f"242-balcao-2-registrar-{largura}")
    atos.get_by_role("button", name="Registrar recebimento").click()
    assert not tentar_o_aceite(tela, gestao, cenario)
    tela.capturar(gestao, f"242-balcao-3-falta-a-assinatura-{largura}")

    atos.locator("summary", has_text="Mudar o recebimento").click()
    marca.check()
    atos.get_by_role("button", name="Registrar recebimento").click()
    expect(gestao.get_by_text("Nada ficou pendente.")).to_be_visible()
    assert tentar_o_aceite(tela, gestao, cenario)
    tela.capturar(gestao, f"242-balcao-4-pode-aceitar-{largura}")
    pagina.reload()
    expect(pagina.locator("body")).to_contain_text("Recebido no local")


def test_a_emancipada_apresenta_a_prova(tela, fx, pdfs):  # noqa: F811
    """US6: a declaração troca o que se pede, e não libera nada."""
    cenario = r.montar(fx, "nav-emancipada")
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[375])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 17, emancipada=True)
    tela.capturar(pagina, "242-emancipada-1-requerimento")
    enviar_o_requerimento(pagina)
    pagina.goto(endereco(tela, "portal:convocacao", cenario.pessoa.id))
    prova = pagina.locator(".cartao-do-documento", has_text="Prova da emancipação")
    expect(prova).to_contain_text("certidão de casamento")
    tela.capturar(pagina, "242-emancipada-2-prova")
    prova.locator("input[type=file]").set_input_files(pdfs("prova", b"certidao de casamento"))
    enviar_os_escolhidos(pagina, prova)

    gestao = tela.gestao("carlos", ["gestor"])
    assert not tentar_o_aceite(tela, gestao, cenario)
    cartao = conferir(tela, gestao, cenario, r.ASSINATURA)
    expect(cartao).to_contain_text("A declaração não basta")
    tela.capturar(gestao, "242-emancipada-3-conferencia")


def test_a_recusa_do_envio_abre_a_parte_que_se_fechou(tela, fx):  # noqa: F811
    """246, FR-14806: a regra só roda no envio, e a frase ficava dentro da parte fechada."""
    cenario = r.montar(fx, "nav-recusa")
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[375])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 17)
    enviar_o_requerimento(pagina)
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id) + "?atualizando=1")
    pagina.get_by_role("button", name="Editar responsável legal").click()
    pagina.locator("#responsavel_cpf").fill(cenario.pessoa.cpf)
    pagina.get_by_role("button", name="Concluir a mudança").click()
    expect(pagina.locator("#responsavel_cpf")).to_be_hidden()
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar atualização").click()
    expect(pagina.get_by_text("O CPF do responsável legal é igual ao seu.")).to_be_visible()
    expect(pagina.locator("#responsavel_cpf")).to_be_focused()


def test_onde_se_dispensa_nada_disto_aparece(tela, fx):  # noqa: F811
    """US5: o responsável é informado, e ninguém fala em assinatura."""
    cenario = r.montar(fx, "nav-dispensa", exige=False)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    aviso = pagina.locator("#aviso-da-assinatura")
    responder(pagina, 17, na_parte=lambda: expect(aviso).to_have_count(0))
    expect(pagina.locator("main")).to_contain_text(HELENA)
    enviar_o_requerimento(pagina)
    pagina.goto(endereco(tela, "portal:convocacao", cenario.pessoa.id))
    # O que se vê: a janela da foto, fechada, fala da assinatura digital de qualquer documento (286).
    expect(pagina.locator("main")).not_to_contain_text(
        re.compile("assin", re.I), use_inner_text=True
    )


@pytest.mark.parametrize(("idade", "pode"), [(17, True), (15, False)])
def test_a_data_diz_se_a_parte_aparece(tela, fx, idade, pode):  # noqa: F811
    """FR-14450, FR-14451, FR-14470: a parte existe pela data, sem perguntar nada."""
    cenario = r.montar(fx, f"nav-data-{idade}", idade=None)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    expect(pagina.get_by_text("Etapa 1 de 4").first).to_be_visible()
    preencher(pagina, {**CAMPOS, "data_de_nascimento": r.nascimento(idade).strftime("%d/%m/%Y")})
    pagina.get_by_role("button", name="Continuar").click()
    expect(pagina.locator("#titulo-da-parte")).to_have_text("Responsável legal")
    expect(pagina.get_by_text("Etapa 2 de 5").first).to_be_visible()
    emancipada = pagina.get_by_label("Sou uma pessoa emancipada")
    expect(emancipada).to_be_visible() if pode else expect(emancipada).to_be_hidden()
    if pode:
        pagina.get_by_role("button", name="Continuar").click()
        faltam = pagina.get_by_text("Faltam 4 respostas.")
        expect(faltam).to_be_visible()
        emancipada.check()
        expect(faltam).to_be_hidden()
        emancipada.uncheck()
        expect(faltam).to_be_visible()


def test_quem_corrige_a_data_para_menos_de_dezesseis_nao_fica_preso(tela, fx):  # noqa: F811
    """FR-14470: a emancipação guardada saía da tela e ficava no rascunho, e o envio a recusava."""
    cenario = r.montar(fx, "nav-corrige", idade=None)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 17, emancipada=True)
    pagina.get_by_role("link", name="Editar dados pessoais").click()
    responder_de_novo = r.nascimento(15).strftime("%d/%m/%Y")
    pagina.locator("#data_de_nascimento").fill(responder_de_novo)
    pagina.get_by_role("button", name="Salvar e conferir").click()
    pagina.locator("#aceite").check()
    pagina.get_by_role("button", name="Enviar requerimento").click()
    # O envio não aceita emancipação antes dos 16 anos, e a página abre onde se resolve.
    expect(pagina.locator("#titulo-da-parte")).to_have_text("Responsável legal")
    pagina.locator("#responsavel_nome").fill(HELENA)
    pagina.locator("#responsavel_cpf").fill("390.533.447-05")
    pagina.locator("#responsavel_vinculo").select_option(label="Mãe")
    pagina.locator("#responsavel_telefone").fill("(27) 98888-0000")
    pagina.get_by_role("button", name="Salvar e conferir").click()
    expect(pagina.locator("main")).to_contain_text(HELENA)
    pagina.locator("#aceite").check()
    enviar_o_requerimento(pagina)
