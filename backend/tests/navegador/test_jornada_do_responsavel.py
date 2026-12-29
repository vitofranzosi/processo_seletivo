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
from tests.navegador.test_jornada_do_requerimento import CAMPOS, preencher  # noqa: E402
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


def responder(pagina, idade, *, emancipada=False):
    """O Requerimento preenchido pela pessoa, com o responsável quando ele é pedido."""
    preencher(pagina, {**CAMPOS, "data_de_nascimento": r.nascimento(idade).isoformat()})
    if emancipada:
        pagina.get_by_label("Sou uma pessoa emancipada.").check()
        expect(pagina.locator("#responsavel_nome")).to_be_hidden()
        expect(pagina.locator("#aviso-da-assinatura")).to_be_hidden()
    elif idade < 18:
        pagina.locator("#responsavel_nome").fill(HELENA)
        pagina.locator("#responsavel_cpf").fill("390.533.447-05")
        pagina.locator("#responsavel_vinculo").select_option(label="Mãe")
        pagina.locator("#responsavel_telefone").fill("(27) 98888-0000")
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
    responder(pagina, 17)
    expect(pagina.locator("#aviso-da-assinatura")).to_contain_text("no prazo dela")
    sem_rolagem_horizontal(pagina)
    tela.capturar(pagina, f"242-gps-2-requerimento-{largura}")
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
    responder(pagina, 17)
    expect(pagina.locator("#aviso-da-assinatura")).to_contain_text("assina o documento no local")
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


def test_onde_se_dispensa_nada_disto_aparece(tela, fx):  # noqa: F811
    """US5: o responsável é informado, e ninguém fala em assinatura."""
    cenario = r.montar(fx, "nav-dispensa", exige=False)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 17)
    expect(pagina.locator("#aviso-da-assinatura")).to_have_count(0)
    enviar_o_requerimento(pagina)
    expect(pagina.locator("main")).to_contain_text(HELENA)
    pagina.goto(endereco(tela, "portal:convocacao", cenario.pessoa.id))
    expect(pagina.locator("main")).not_to_contain_text(re.compile("assin", re.I))


def test_a_data_diz_se_o_grupo_aparece(tela, fx):  # noqa: F811
    """FR-14450, FR-14451, FR-14470: 15, 17 e 18 anos, sem perguntar nada."""
    cenario = r.montar(fx, "nav-data", idade=None)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    data, grupo = pagina.locator("#data_de_nascimento"), pagina.locator("#responsavel-legal")
    emancipada = pagina.get_by_label("Sou uma pessoa emancipada.")
    expect(grupo).to_be_hidden()
    data.fill(r.nascimento(17).isoformat())
    data.dispatch_event("change")
    expect(grupo).to_be_visible()
    expect(emancipada).to_be_visible()
    data.fill(r.nascimento(15).isoformat())
    data.dispatch_event("change")
    expect(emancipada).to_be_hidden()
    data.fill(r.nascimento(18).isoformat())
    data.dispatch_event("change")
    expect(grupo).to_be_hidden()


def test_quem_corrige_a_data_para_menos_de_dezesseis_nao_fica_preso(tela, fx):  # noqa: F811
    """FR-14470: a emancipação guardada saía da tela e ficava no rascunho, e o envio a recusava."""
    cenario = r.montar(fx, "nav-corrige", idade=None)
    pagina = tela.candidato(cenario.pessoa, viewport=LARGURAS[1280])
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 17, emancipada=True)
    pagina.get_by_role("button", name="Guardar e voltar à convocação").click()
    pagina.goto(endereco(tela, "portal:requerimento", cenario.pessoa.id))
    responder(pagina, 15)
    enviar_o_requerimento(pagina)
    expect(pagina.locator("main")).to_contain_text(HELENA)
