"""Os documentos da convocação de ponta a ponta, num navegador de verdade (115, SC-1081, SC-1089).

Como as jornadas da `107`, em três partes:

1. **Preparação** — o certame até a convocação, pelas *fixtures* da `019`; a pessoa convocada com a
   sessão do portal aberta, como depois do código de acesso;
2. **Ações** — só no navegador: o candidato a 375 px, a comissão em desktop;
3. **Verificações** — na tela, no banco e na trilha.

Nenhuma página pode ter violação da política de conteúdo no console, e a do candidato não pode
rolar na horizontal. `NAVEGADOR_CAPTURAS=<pasta>` grava as telas de cada passo marcado.
"""

import re
import time

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from processo_seletivo.convocacao.domain import nomes  # noqa: E402
from processo_seletivo.convocacao.models import (  # noqa: E402
    ConferenciaDeDocumento,
    Convocacao,
    DesfechoDaConvocacao,
)
from tests.fixtures import documentos_da_convocacao as cenarios  # noqa: E402
from tests.fixtures.arquivo_pdf import pdf_de  # noqa: E402
from tests.fixtures.atendimento import endereco_da_pessoa  # noqa: E402
from tests.fixtures.corte import MARCO  # noqa: E402
from tests.fixtures.documentos_da_convocacao import (  # noqa: E402
    CERTIDAO,
    CERTIFICADO,
    CERTIFICADO_DO_MEDIO,
    HISTORICO,
    IDENTIDADE,
    RESIDENCIA,
)

pytestmark = pytest.mark.django_db(transaction=True)

# A tela de cada pessoa saiu daqui para `tests/fixtures/tela_do_navegador.py` com a 146: a jornada
# do barema usa a mesma, e importá-la de outro módulo de teste acoplava as duas. Os três nomes
# continuam **reexportados** daqui porque as jornadas da 119, 120, 121 e 117 os importam deste
# módulo junto com os ajudantes que moram nele (`sem_rolagem_horizontal`, `enviar`…).
from tests.fixtures.tela_do_navegador import CELULAR, DESKTOP, Tela  # noqa: E402, F401


@pytest.fixture
def tela(navegador, live_server, settings, request, raiz_de_arquivos):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "violação da política de conteúdo no console"


@pytest.fixture
def pdfs(tmp_path):
    def criar(nome, corpo=None):
        caminho = tmp_path / f"{nome}.pdf"
        caminho.write_bytes(pdf_de(corpo or nome.encode()))
        return str(caminho)

    return criar


def sem_rolagem_horizontal(pagina):
    largura = pagina.evaluate("document.documentElement.scrollWidth")
    assert largura <= pagina.viewport_size["width"], f"a página rola na horizontal ({largura} px)"


def abrir_convocacao(pagina, servidor, pessoa):
    from django.urls import reverse

    from processo_seletivo.portal import obrigacoes

    pagina.goto(servidor.url + reverse("portal:convocacao", args=[pessoa.id]))
    # O heading de primeiro nível é o título por estado (121, FR-3858), e não mais "Convocação".
    titulo = pagina.locator("main h1")
    expect(titulo).to_be_visible()
    # Com a chamada aberta e nada a fazer, o título é o de acompanhar (154, FR-6202): o certificado
    # aproveitado da inscrição, por exemplo, não deixa tarefa.
    titulos = (*obrigacoes.TITULOS.values(), obrigacoes.TITULO_SEM_PROVIDENCIA)
    # Ou o do painel, até a pessoa começar a responder (231).
    lido = titulo.inner_text()
    assert lido in titulos or lido.endswith("! Você tem uma convocação."), lido


def enviar(pagina, item_id, arquivo):
    cartao = pagina.locator(f"#item-{item_id}")
    resumo = cartao.locator("details.envio-de-novo:not([open]) > summary")
    if resumo.count():
        resumo.click()
    cartao.locator("input[type=file]").set_input_files(arquivo)
    enviar_os_escolhidos(pagina, cartao)


def enviar_os_escolhidos(pagina, cartao=None):
    """O envio dos arquivos escolhidos: com script, o botão único do fim da lista (150, D-001
    revista em 12/11/2026), que envia pelo lote e recarrega a página com `?lote=`; sem script, o
    "Enviar" do próprio cartão, que é o único escolhido."""
    botao = pagina.locator("[data-enviar-os-escolhidos]")
    if botao.is_visible():
        # A espera é pela navegação, e não pelo endereço: o da volta anterior já tem `?lote=`.
        with pagina.expect_navigation():
            botao.click()
    else:
        (cartao or pagina).get_by_role("button", name=re.compile("^Enviar")).first.click()
    pagina.wait_for_load_state()


def pagina_dos_documentos(gestao, servidor, edital, convocacao):
    from django.urls import reverse

    gestao.goto(servidor.url + reverse("interface:convocacao", args=[edital.id, MARCO]))
    gestao.locator(f"a[href*='/convocacao/{convocacao.id}/documentos']").first.click()
    expect(gestao.get_by_role("heading", name="Documentos da convocação")).to_be_visible()


def _recarregar_ate_a_marca(gestao, item_id, tentativas=10):
    """Recarrega a página até o cartão trazer "aberto por você", e devolve o cartão.

    **A abertura é gravada depois do último byte** (`entregar_e_registrar_ao_fim`, 157, FR-6544): o
    corpo inteiro chega ao teste antes de o servidor retomar o gerador e gravar a consulta.
    Recarregar logo em seguida mostrava, de vez em quando, o cartão sem a marca — a jornada falhava
    no CI e passava ao repetir. A espera é pelo registro, e não por tempo: cada volta recarrega e
    dá meio segundo para a marca aparecer, e a última deixa a falha subir com a mensagem do
    Playwright.
    """
    for tentativa in range(tentativas):
        gestao.reload()
        cartao = gestao.locator(f"#item-{item_id}")
        # Exato: desde a 157, a ajuda recolhida do formulário explica a marca com as mesmas
        # palavras (UX-652), e a busca por trecho a acharia escondida.
        marca = cartao.get_by_text("aberto por você", exact=True).last
        try:
            expect(marca).to_be_visible(timeout=500)
            return cartao
        except AssertionError:
            if tentativa == tentativas - 1:
                raise
    return cartao


def abrir_e_conferir(gestao, item_id, resultado, motivo=""):
    """Abre a versão vigente — a abertura que o "conforme" exige — e registra a conferência."""
    cartao = gestao.locator(f"#item-{item_id}")
    if resultado == "CONFORME":
        endereco = cartao.get_by_role("link", name="Abrir").last.get_attribute("href")
        resposta = gestao.context.request.get(gestao.url.split("/gestao/")[0] + endereco)
        assert resposta.ok and resposta.body().startswith(b"%PDF")
        cartao = _recarregar_ate_a_marca(gestao, item_id)
    fechado = cartao.locator("details.como-preencher:not([open]) > summary").filter(
        has_text=re.compile("Conferir a versão|Registrar outra conferência|Conferir este documento")
    )
    if fechado.count():
        fechado.click()
    cartao.locator(f"input[name=resultado][value={resultado}]").check()
    if motivo:
        cartao.locator("textarea[name=motivo]").fill(motivo)
    cartao.get_by_role("button", name="Registrar conferência").click()
    # Sem recarga desde a 157 (FR-6514): a confirmação vem no próprio cartão e nomeia o que foi
    # registrado (UX-642).
    expect(cartao.get_by_text(re.compile(r"Conferência registrada: .+"))).to_be_visible()


def _vigente(edital):
    return Convocacao.objects.get(edital=edital, sucessoras__isnull=True)


def registrar_aceite(gestao, servidor, edital):
    gestao.goto(servidor.url + endereco_da_pessoa(_vigente(edital)))
    # Pronta para o desfecho, o formulário já vem aberto no cartão (143, FR-5013): clicar no
    # resumo o fecharia. Nos outros passos, ele vem recolhido, como antes.
    desfecho = gestao.locator("details.desfecho-da-chamada").first
    if not desfecho.evaluate("elemento => elemento.open"):
        desfecho.locator("summary", has_text="Registrar desfecho").click()
    gestao.locator("select[name=especie]").first.select_option("ACEITE")
    gestao.locator("textarea[name=fundamento]").first.fill("Documentação conferida e conforme.")
    gestao.get_by_role("button", name="Registrar desfecho").first.click()
    gestao.wait_for_load_state()
    # O fundamento chega ao candidato, e o desfecho passa sempre pela conferência do texto (FR-3993
    # da `125`, D-004): o primeiro clique só mostra a prévia; o ato é o da confirmação.
    gestao.locator("#conferir-o-texto button[value=confirmar]").click()
    gestao.wait_for_load_state()


def aceite_ainda_nao_cabe(gestao, servidor, edital):
    """Com obrigatório por conferir, o aceite sai do seletor e a nota diz por quê (152, FR-5835).

    Antes da `152`, a jornada escolhia o aceite e lia a recusa do comando. A frase é a mesma: a nota
    e a recusa são o mesmo predicado (FR-5838).
    """
    gestao.goto(servidor.url + endereco_da_pessoa(_vigente(edital)))
    desfecho = gestao.locator("details.desfecho-da-chamada").first
    if not desfecho.evaluate("elemento => elemento.open"):
        desfecho.locator("summary", has_text="Registrar desfecho").click()
    expect(desfecho.locator("select[name=especie] option[value=ACEITE]")).to_have_count(0)
    expect(desfecho.get_by_text("Ainda não cabem nesta chamada")).to_be_visible()


def _item(convocacao, requisito):
    return cenarios.item(convocacao, requisito).id


# --- US1: o aluno, no molde do 72/2026 ----------------------------------------------------------


def test_aluno_envia_corrige_a_pendencia_e_fica_apto(
    tela, pdfs, gestor, api_client, manager_headers, process_payload
):
    from django.utils import timezone

    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_aluno(),
        prefixo="nav-aluno-115",
    )
    edital, _, _ = cenario
    pessoa, convocacao = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timezone.timedelta(days=5)
    )
    cenarios.comunicar(edital, gestor, convocacao)
    candidata = tela.candidato(pessoa)
    comissao = tela.gestao("carlos", ["gestor"])

    # O candidato vê o que apresentar, e envia três dos quatro, com o histórico incompleto.
    abrir_convocacao(candidata, tela.servidor, pessoa)
    # Os blocos da `118` (FR-3735) no lugar da lista única; "Falta enviar." continua.
    # A chamada da 121 no lugar de "O que fazer agora" (FR-3735 da 118, revista).
    expect(
        candidata.get_by_role("heading", name=re.compile("Você tem uma convocação"), level=1)
    ).to_be_visible()
    expect(candidata.get_by_text("Falta enviar")).to_have_count(4)
    sem_rolagem_horizontal(candidata)
    tela.capturar(candidata, "candidato-lista")
    for requisito, nome in (
        (CERTIDAO, "certidao"),
        (HISTORICO, "historico-incompleto"),
        (CERTIFICADO_DO_MEDIO, "certificado"),
    ):
        enviar(candidata, _item(convocacao, requisito), pdfs(nome))
        # A volta é a confirmação da 121, no topo da chamada (FR-3870).
        expect(candidata.locator("#confirmacao")).to_contain_text(
            "O arquivo aguarda a conferência da comissão."
        )
    tela.capturar(candidata, "candidato-enviados")

    # A comissão confere: dois conformes, o histórico pendente, e o aceite recusado.
    pagina_dos_documentos(comissao, tela.servidor, edital, convocacao)
    tela.capturar(comissao, "comissao-documentos")
    abrir_e_conferir(comissao, _item(convocacao, CERTIDAO), "CONFORME")
    abrir_e_conferir(comissao, _item(convocacao, CERTIFICADO_DO_MEDIO), "CONFORME")
    abrir_e_conferir(comissao, _item(convocacao, HISTORICO), "PENDENTE", "Falta a página 2.")
    tela.capturar(comissao, "comissao-pendencia")
    aceite_ainda_nao_cabe(comissao, tela.servidor, edital)
    expect(
        comissao.get_by_text("todo documento obrigatório da convocação precisa estar")
    ).to_be_visible()
    assert not DesfechoDaConvocacao.objects.filter(convocacao=convocacao).exists()

    # O candidato lê a pendência e complementa; envia o que faltava.
    abrir_convocacao(candidata, tela.servidor, pessoa)
    expect(candidata.get_by_text("Precisa de correção: Falta a página 2.")).to_be_visible()
    tela.capturar(candidata, "candidato-pendencia")
    enviar(candidata, _item(convocacao, HISTORICO), pdfs("historico-completo"))
    enviar(candidata, _item(convocacao, RESIDENCIA), pdfs("residencia"))
    sem_rolagem_horizontal(candidata)

    # A comissão confere o resto e registra o aceite.
    pagina_dos_documentos(comissao, tela.servidor, edital, convocacao)
    # O item e a contagem dizem o mesmo nome (154, FR-6212).
    expect(comissao.get_by_text("Reenviado — aguardando nova conferência").first).to_be_visible()
    abrir_e_conferir(comissao, _item(convocacao, HISTORICO), "CONFORME")
    abrir_e_conferir(comissao, _item(convocacao, RESIDENCIA), "CONFORME")
    registrar_aceite(comissao, tela.servidor, edital)
    expect(comissao.get_by_text("Apto para formalização").first).to_be_visible()
    tela.capturar(comissao, "comissao-apto")

    desfecho = DesfechoDaConvocacao.objects.get(convocacao=convocacao)
    assert desfecho.especie == nomes.ACEITE
    assert ConferenciaDeDocumento.objects.filter(item__chamada=convocacao).count() == 5


# --- US2 e US5: o bolsista, no molde do 146/2025, e a alocação à conferência --------------------


def test_bolsista_devolve_a_ficha_o_alocado_confere_e_a_presidencia_aceita(
    tela, pdfs, gestor, api_client, manager_headers, process_payload
):
    from django.urls import reverse

    from processo_seletivo.editais.models.documentos import DocumentoExigido
    from tests.fixtures.anexos import criar_anexo
    from tests.fixtures.publicacao import publish_original

    def ligar_o_modelo(edital):
        anexo = criar_anexo(edital, rotulo="ANEXO I — FICHA E TERMO DO BOLSISTA")
        DocumentoExigido.objects.filter(edital=edital, key="ficha-termo").update(anexo=anexo)

    def com_o_modelo(api_client, manager_headers, process_payload, *, draft=None):
        return publish_original(
            api_client,
            manager_headers,
            process_payload,
            draft=draft,
            antes_de_submeter=ligar_o_modelo,
        )

    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_bolsista(),
        prefixo="nav-bolsista-115",
        publicar=com_o_modelo,
    )
    edital, _, _ = cenario
    pessoa, convocacao = cenarios.convocar_primeira(cenario, gestor)
    candidato = tela.candidato(pessoa)
    gestora = tela.gestao("carlos", ["gestor"])
    membro = tela.gestao("joao")
    presidencia = tela.gestao("maria")

    # A gestão aloca o membro à conferência, pela Equipe do Processo.
    equipe = reverse("interface:comissao", args=[edital.processo_id])
    gestora.goto(f"{tela.servidor.url}{equipe}?ver=responsabilidades&edital={edital.id}")
    secao = gestora.locator("section[aria-labelledby=conferencia-titulo]")
    from processo_seletivo.comissoes.models import MembroComissao

    joao = MembroComissao.objects.get(processo=edital.processo, identity_subject="joao")
    secao.locator("select[name=membro_id]").select_option(str(joao.id))
    secao.get_by_role("button", name="Designar para a conferência").click()
    gestora.wait_for_load_state()
    tela.capturar(gestora, "gestao-alocacao")

    # O bolsista baixa o modelo e devolve a ficha assinada.
    abrir_convocacao(candidato, tela.servidor, pessoa)
    expect(candidato.get_by_role("link", name=re.compile("Baixar o modelo"))).to_be_visible()
    expect(candidato.get_by_text("Requerimento de Matrícula")).to_have_count(0)
    tela.capturar(candidato, "bolsista-lista")
    enviar(candidato, _item(convocacao, cenarios.FICHA), pdfs("ficha-assinada"))
    sem_rolagem_horizontal(candidato)

    # O membro alocado confere, e não vê o formulário de desfecho.
    pagina_dos_documentos(membro, tela.servidor, edital, convocacao)
    abrir_e_conferir(membro, _item(convocacao, cenarios.FICHA), "CONFORME")
    tela.capturar(membro, "membro-conferiu")
    membro.goto(tela.servidor.url + endereco_da_pessoa(convocacao))
    expect(membro.locator("summary", has_text="Registrar desfecho")).to_have_count(0)

    # A presidência registra o aceite.
    registrar_aceite(presidencia, tela.servidor, edital)
    expect(presidencia.get_by_text("Apto para formalização").first).to_be_visible()
    corpo = presidencia.content().lower()
    assert "bolsa concedida" not in corpo and "vinculad" not in corpo

    assert DesfechoDaConvocacao.objects.get(convocacao=convocacao).registrado_por == "maria"
    assert ConferenciaDeDocumento.objects.get(item__chamada=convocacao).conferido_por == "joao"


# --- US3: o certificado da inscrição, no molde do 89/2026 ---------------------------------------


def test_o_certificado_da_inscricao_atende_sem_reenvio(
    tela, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_certificado(),
        documentos_da_inscricao=(IDENTIDADE, CERTIFICADO),
        prefixo="nav-certificado-115",
    )
    edital, _, _ = cenario
    pessoa, convocacao = cenarios.convocar_primeira(cenario, gestor)
    arquivos = cenarios.arquivos_no_armazenamento(raiz_de_arquivos)
    candidata = tela.candidato(pessoa)
    comissao = tela.gestao("carlos", ["gestor"])

    abrir_convocacao(candidata, tela.servidor, pessoa)
    # "Atendido" antes da conferência saiu (FR-3746 da `118`): ela já o enviou, e a comissão vai
    # conferir.
    expect(
        candidata.get_by_text(re.compile("Você já enviou este documento na inscrição"))
    ).to_be_visible()
    tela.capturar(candidata, "candidata-aproveitado")

    pagina_dos_documentos(comissao, tela.servidor, edital, convocacao)
    expect(comissao.get_by_text(re.compile("documento enviado na inscrição em"))).to_be_visible()
    abrir_e_conferir(comissao, _item(convocacao, cenarios.CERTIFICADO_NA_CONVOCACAO), "CONFORME")
    tela.capturar(comissao, "comissao-aproveitado")
    registrar_aceite(comissao, tela.servidor, edital)
    expect(comissao.get_by_text("Apto para formalização").first).to_be_visible()

    assert cenarios.arquivos_no_armazenamento(raiz_de_arquivos) == arquivos, "sem cópia (SC-1083)"


# --- US8: a chamada nova aproveita o que a anterior recebeu -------------------------------------


def test_a_chamada_nova_aproveita_e_confere_de_novo(
    tela, gestor, api_client, manager_headers, process_payload
):
    from processo_seletivo.convocacao.models import Convocacao
    from tests.fixtures.convocacao import apurar, convocar
    from tests.fixtures.corte import regra
    from tests.integration.convocacao.test_aproveitamento_entre_chamadas import (
        _chamada_nova_da_reclassificada,
    )

    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_aluno(),
        prefixo="nav-chamada-115",
        geral=2,
        cut=regra(surplusCount=1),
    )
    edital, _, _ = cenario

    def na_primeira(pessoa, primeira):
        cenarios.apresentar(pessoa, primeira, CERTIDAO, corpo=b"certidao")
        cenarios.conferir(gestor, primeira, CERTIDAO, "CONFORME", chave="nav-c1")

    pessoa, _, segunda = _chamada_nova_da_reclassificada(cenario, gestor, na_primeira)
    assert Convocacao.objects.filter(inscricao=pessoa).count() == 2
    assert apurar and convocar  # o percurso é o da integração, pelo caminho real
    candidata = tela.candidato(pessoa)
    comissao = tela.gestao("carlos", ["gestor"])

    abrir_convocacao(candidata, tela.servidor, pessoa)
    expect(candidata.get_by_text(re.compile("Aproveitado da chamada anterior"))).to_be_visible()
    tela.capturar(candidata, "candidata-chamada-nova")

    pagina_dos_documentos(comissao, tela.servidor, edital, segunda)
    cartao = comissao.locator(f"#item-{_item(segunda, CERTIDAO)}")
    expect(cartao.get_by_text("Recebido, aguardando conferência")).to_be_visible()
    cartao.locator("input[name=resultado][value=CONFORME]").check()
    cartao.get_by_role("button", name="Registrar conferência").click()
    # A recusa diz o que falta e como prosseguir, no cartão (157, UX-651).
    expect(
        cartao.get_by_text(re.compile(r"Você ainda não abriu a versão \d+\. Abra a versão \d+"))
    ).to_be_visible()
    abrir_e_conferir(comissao, _item(segunda, CERTIDAO), "CONFORME")
    tela.capturar(comissao, "comissao-chamada-nova")


# --- US4: o prazo, e nada automático -----------------------------------------------------------


def test_depois_do_prazo_nada_se_envia_e_nada_se_decide_sozinho(
    tela, gestor, api_client, manager_headers, process_payload
):
    from django.utils import timezone

    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_aluno(),
        prefixo="nav-prazo-115",
    )
    edital, _, _ = cenario
    pessoa, convocacao = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timezone.timedelta(seconds=2)
    )
    cenarios.comunicar(edital, gestor, convocacao)
    time.sleep(3)
    candidata = tela.candidato(pessoa)

    abrir_convocacao(candidata, tela.servidor, pessoa)
    # O núcleo único do vencido (FR-3748 da `118`).
    expect(
        candidata.get_by_text(
            re.compile("O prazo terminou em .* quem registra o resultado é a comissão.")
        )
    ).to_be_visible()
    expect(candidata.get_by_text("Escolher arquivo PDF")).to_have_count(0)
    tela.capturar(candidata, "candidata-prazo-vencido")

    assert not DesfechoDaConvocacao.objects.filter(convocacao=convocacao).exists()


@pytest.mark.parametrize("largura", [CELULAR, DESKTOP], ids=["375", "desktop"])
def test_quatro_escolhidos_um_recusado_e_o_arquivo_repetido(
    tela, pdfs, tmp_path, gestor, api_client, manager_headers, process_payload, largura
):
    """150, T035: "Recebemos 3 de 4" num navegador de verdade (SC-1801, SC-1802, SC-1804, SC-1806).

    O recusado é uma imagem com nome de PDF: o navegador deixa escolher, e quem recusa é o servidor.
    """
    from django.utils import timezone

    cenario = cenarios.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=cenarios.documentos_do_aluno(),
        prefixo="nav-lote-150",
    )
    pessoa, convocacao = cenarios.convocar_primeira(
        cenario, gestor, vencimento=timezone.now() + timezone.timedelta(days=5)
    )
    cenarios.comunicar(cenario[0], gestor, convocacao)
    candidata = tela.candidato(pessoa, viewport=largura)
    abrir_convocacao(candidata, tela.servidor, pessoa)
    itens = {
        requisito: _item(convocacao, requisito)
        for requisito in (CERTIDAO, HISTORICO, CERTIFICADO_DO_MEDIO, RESIDENCIA)
    }

    def escolher(requisito, arquivo):
        campo = candidata.locator(f"#item-{itens[requisito]} input[type=file]")
        campo.set_input_files(arquivo)
        sem_rolagem_horizontal(candidata)

    # O mesmo PDF, com outro nome, em dois cartões: os dois avisam, antes do envio.
    escolher(CERTIDAO, pdfs("certidao", b"o mesmo arquivo"))
    escolher(RESIDENCIA, pdfs("residencia", b"o mesmo arquivo"))
    for requisito, outro in (
        (CERTIDAO, "Comprovante de residência"),
        (RESIDENCIA, "Certidão de nascimento ou casamento"),
    ):
        expect(candidata.locator(f"#repetido-{itens[requisito]}")).to_contain_text(
            f"este arquivo é o mesmo que você escolheu para {outro}"
        )
    sem_rolagem_horizontal(candidata)
    # Trocado um deles, o aviso sai dos dois.
    escolher(RESIDENCIA, pdfs("residencia-certa"))
    for requisito in (CERTIDAO, RESIDENCIA):
        expect(candidata.locator(f"#repetido-{itens[requisito]}")).to_be_hidden()

    imagem = tmp_path / "historico.pdf"
    imagem.write_bytes(b"\xff\xd8\xff\xe0" + b"foto do historico")
    escolher(HISTORICO, str(imagem))
    escolher(CERTIFICADO_DO_MEDIO, pdfs("certificado-medio"))

    enviar_os_escolhidos(candidata)

    confirmacao = candidata.locator("#confirmacao")
    expect(confirmacao).to_contain_text("Recebemos 3 de 4 documentos.")
    expect(confirmacao).to_contain_text("1 documento não foi recebido:")
    # Qual não foi, sem abrir outra tela: o link leva ao cartão, com a recusa nele.
    confirmacao.get_by_role("link", name="Histórico escolar do ensino médio").first.click()
    recusa = candidata.locator(f"#item-{itens[HISTORICO]} [data-recusa]")
    expect(recusa).to_be_visible()
    expect(recusa).to_be_in_viewport()
    sem_rolagem_horizontal(candidata)
    tela.capturar(candidata, "candidato-tres-de-quatro")

    recebidos = {
        requisito: cenarios.item(convocacao, requisito).apresentacoes.count() for requisito in itens
    }
    assert recebidos == {CERTIDAO: 1, HISTORICO: 0, CERTIFICADO_DO_MEDIO: 1, RESIDENCIA: 1}
