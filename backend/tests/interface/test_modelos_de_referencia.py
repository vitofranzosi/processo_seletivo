"""As telas dos modelos de referência do GPS (201, contracts/telas.md).

**O critério central (SC-4200) é o primeiro caso**, e roda pelo cliente de teste, tela a tela, para
cada modelo do catálogo e para o sintético: numa base sem Edital publicado, quem elabora abre a
biblioteca, o detalhe, calcula as datas, aplica, declara a extração do sorteio na Classificação,
acrescenta o anexo esperado na etapa Anexos e submete. Sem jornada no navegador (research T-009):
estas telas não têm script, e o clique que ela provaria a mais o cliente de teste já cobre.

Os demais casos percorrem o que só a tela prova: as duas seções, o detalhe com e sem destino, as
datas calculadas sem gravar, o banner do derivado, a trilha, o que nunca vai ao documento e a
convivência com os modelos da instituição.
"""

import re
from datetime import timedelta
from html.parser import HTMLParser

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_INSTITUCIONAL, ESCOPO_INSTITUCIONAL
from processo_seletivo.shared.idempotency import IdempotencyRecord
from tests import referencia_sintetica as sintetico
from tests.conftest import ator_institucional
from tests.fixtures import provedor_simulado
from tests.fixtures.anexos import pdf_de_teste
from tests.fixtures.modelos_de_edital import (
    ELABORADORA,
    aplicar,
    aplicar_referencia,
    disponibilizar,
    extracao_ficticia,
)
from tests.interface.conftest import identificar
from tests.interface.test_fluxo import texto_de_pdf_bytes
from tests.seguranca.apoio import entrar as entrar_pelo_provedor
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

BIBLIOTECA = reverse("interface:modelos-de-edital")
MODELOS = [*sorted(catalogo.do_pacote().ofertas), sintetico.CHAVE]


@pytest.fixture
def curadoria(client, settings):
    """A Administradora institucional, pela entrada do provedor simulado, como na `188`."""
    provedor_simulado.limpar()
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = provedor_simulado.CAMINHO
    vincular(
        pessoa("ines", nome="Inês Institucional"), ESCOPO_INSTITUCIONAL, ADMINISTRADOR_INSTITUCIONAL
    )
    assert entrar_pelo_provedor(client, "ines", nome="Inês Institucional").status_code == 302
    yield client
    provedor_simulado.limpar()


def detalhe(chave=sintetico.CHAVE, edital=None, **parametros):
    endereco = reverse("interface:modelo-de-referencia", args=[chave])
    if edital is not None:
        parametros["edital"] = edital.id
    if not parametros:
        return endereco
    return endereco + "?" + "&".join(f"{chave}={valor}" for chave, valor in parametros.items())


def entrar(client):
    identificar(client, "elaboradora", ["elaborador"])


def compor(edital, etapa="identificacao"):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


def daqui_a(dias):
    return (timezone.localdate() + timedelta(days=dias)).isoformat()


class _Formulario(HTMLParser):
    """Os campos de um formulário como o navegador os enviaria: os marcados, os escolhidos."""

    def __init__(self, ident):
        super().__init__()
        self.ident, self.dentro, self.campos = ident, False, []
        self._select = self._textarea = None
        self._opcoes = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form":
            self.dentro = attrs.get("id") == self.ident or attrs.get("action") == self.ident
        if not self.dentro or not attrs.get("name") and tag not in ("option",):
            return
        if tag == "input":
            tipo = attrs.get("type", "text")
            if tipo in ("submit", "button", "file", "image", "reset"):
                return
            if tipo in ("checkbox", "radio") and "checked" not in attrs:
                return
            self.campos.append((attrs["name"], attrs.get("value", "on")))
        elif tag == "select":
            self._select, self._opcoes = attrs["name"], []
        elif tag == "option" and self._select:
            self._opcoes.append((attrs.get("value", ""), "selected" in attrs))
        elif tag == "textarea":
            self._textarea, self._texto = attrs["name"], ""

    def handle_data(self, dados):
        if self._textarea:
            self._texto += dados

    def handle_endtag(self, tag):
        if tag == "form":
            self.dentro = False
        elif tag == "select" and self._select:
            escolhida = next((v for v, sel in self._opcoes if sel), None)
            if escolhida is None and self._opcoes:
                escolhida = self._opcoes[0][0]
            if escolhida is not None:
                self.campos.append((self._select, escolhida))
            self._select = None
        elif tag == "textarea" and self._textarea:
            self.campos.append((self._textarea, self._texto))
            self._textarea = None


def campos_do_formulario(html, ident):
    leitor = _Formulario(ident)
    leitor.feed(html)
    dados = {}
    for nome, valor in leitor.campos:
        dados.setdefault(nome, []).append(valor)
    return {nome: valores if len(valores) > 1 else valores[0] for nome, valores in dados.items()}


def valor_oculto(html, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', html).group(1)


# ---- SC-4200, o critério central ----------------------------------------------------------------


@pytest.fixture(params=MODELOS)
def chave(request, monkeypatch):
    if request.param == sintetico.CHAVE:
        monkeypatch.setattr(catalogo, "atual", sintetico.catalogo_sintetico)
    if "callVenue" not in catalogo.atual().oferta(request.param).conteudo:
        # A versão lançada antes da `217` não diz onde se publica nem como se atende: quem a usa
        # responde às duas no derivado, e aqui a falta delas é perdoada.
        request.getfixturevalue("de_antes_da_217")
    return request.param


def test_numa_base_sem_publicacao_um_modelo_do_gps_chega_a_submissao_pelas_telas(
    client, seletor_ligado, raiz_de_arquivos, chave, vazio_sem_publicado
):
    """SC-4200: biblioteca, detalhe, datas, aplicação, Classificação, Anexos e submissão."""
    edital = vazio_sem_publicado
    oferta = catalogo.atual().oferta(chave)
    entrar(client)

    partida = client.get(compor(edital)).content.decode()
    assert "Partir de um modelo" in partida
    assert f"{BIBLIOTECA}?edital={edital.id}" in partida

    biblioteca = client.get(BIBLIOTECA, {"edital": edital.id}).content.decode()
    assert "Modelos do GPS" in biblioteca
    assert oferta.modelo.nome in biblioteca
    endereco = detalhe(chave, edital)
    assert endereco.replace("&", "&amp;") in biblioteca

    pagina = client.get(endereco).content.decode()
    assert "Pode ser usado neste Edital" in pagina
    assert oferta.modelo.pergunta_da_ancora in pagina

    ancora = daqui_a(60)
    calculado = client.get(detalhe(chave, edital, ancora=ancora)).content.decode()
    assert "Usar este modelo com estas datas" in calculado
    aplicada = client.post(
        reverse("interface:modelo-de-referencia-aplicar", args=[chave]),
        {
            "edital": edital.id,
            "ancora": valor_oculto(calculado, "ancora"),
            "revisao": valor_oculto(calculado, "revisao"),
            "chave_idempotencia": valor_oculto(calculado, "chave_idempotencia"),
        },
    )
    assert aplicada.status_code == 302, aplicada.content
    assert aplicada["Location"] == f"{compor(edital)}?salvo=modelo"
    banner = client.get(aplicada["Location"]).content.decode()
    assert f"partiu do modelo do GPS “{oferta.modelo.nome}”" in banner

    edital.refresh_from_db()
    if edital.metodo_de_sorteio_comum:
        tela = client.get(compor(edital, "classificacao")).content.decode()
        campos = campos_do_formulario(tela, "formulario")
        extracao = extracao_ficticia(edital)
        campos["edital-draw-occurrence"] = extracao["occurrence"]
        campos["edital-draw-occurrenceAt"] = extracao["occurrenceAt"]
        gravada = client.post(compor(edital, "classificacao"), campos)
        assert gravada.status_code == 302, gravada.content.decode()[:2000]

    for numero, anexo in enumerate(oferta.arquivo.get("anexos_esperados") or [], start=1):
        acrescentado = client.post(
            reverse("interface:anexos", args=[edital.id]),
            {
                "acao": "anexar",
                "rotulo": f"{anexo['rotulo']} — {anexo['conteudo']}",
                "arquivo": SimpleUploadedFile(
                    f"anexo-{numero}.pdf", pdf_de_teste(chr(64 + numero)), "application/pdf"
                ),
            },
        )
        assert acrescentado.status_code == 302, acrescentado.content.decode()[:2000]

    edital.refresh_from_db()
    submetida = client.post(reverse("interface:ato", args=[edital.id, "submeter"]), {})
    assert submetida.status_code == 302, submetida.content.decode()[:3000]

    edital.refresh_from_db()
    assert edital.status == Edital.Status.EM_REVISAO, f"{chave}: o Edital não foi submetido"
    assert not Edital.objects.filter(
        status__in=(Edital.Status.PUBLICADO, Edital.Status.ENCERRADO)
    ).exists()
    assert not VersaoConsolidada.objects.exists()


# ---- a biblioteca -------------------------------------------------------------------------------


def test_sem_modelo_da_instituicao_a_biblioteca_mostra_o_do_gps_e_nenhum_vazio(
    client, seletor_ligado, catalogo_sintetico
):
    """SC-4201, FR-10415, UX-2107."""
    entrar(client)
    pagina = client.get(BIBLIOTECA).content.decode()

    assert pagina.index("Modelos da instituição") < pagina.index("Modelos do GPS")
    assert "A instituição ainda não disponibilizou modelos de Edital." in pagina
    assert sintetico.MODELO.nome in pagina
    assert '<li class="etiqueta-origem">Modelo do GPS</li>' in pagina
    assert "Adaptado do Edital 1/2027 sintético · versão 1, de 21/12/2026" in pagina
    assert "Você pode compor do zero" not in pagina
    for termo in ("hash", "sha256", "schema", sintetico.CHAVE.replace("-", " ")):
        assert termo not in pagina.lower()


def test_com_o_catalogo_vazio_a_secao_do_gps_diz_que_nao_ha_modelo(
    client, seletor_ligado, catalogo_vazio
):
    """T041: a seção do GPS sem modelo — o estado antes da primeira leva, que o catálogo vazio
    reproduz."""
    entrar(client)
    pagina = client.get(BIBLIOTECA).content.decode()
    assert "Esta versão do GPS ainda não traz modelos." in pagina
    assert "Você pode compor do zero" in pagina


def test_o_filtro_que_esvazia_uma_secao_nao_esconde_a_outra(
    client, seletor_ligado, catalogo_sintetico, curadora, base_rica, campus
):
    """FR-10411, US5: as duas seções, a busca alcançando as duas."""
    disponibilizar(curadora, base_rica)
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")

    as_duas = client.get(BIBLIOTECA).content.decode()
    assert "Ingresso por sorteio" in as_duas and sintetico.MODELO.nome in as_duas

    so_gps = client.get(BIBLIOTECA, {"busca": "sintética"}).content.decode()
    instituicao, gps = so_gps.split('id="do-gps-titulo"')
    assert "Nada desta seção corresponde ao que você procurou." in instituicao
    assert sintetico.MODELO.nome in gps

    so_instituicao = client.get(BIBLIOTECA, {"categoria": "ESTUDANTES"}).content.decode()
    instituicao, gps = so_instituicao.split('id="do-gps-titulo"')
    assert "Ingresso por sorteio" in instituicao
    assert "Nada desta seção corresponde ao que você procurou." in gps


def test_nome_igual_nas_duas_origens_aparece_com_etiquetas_distintas(
    client, seletor_ligado, catalogo_sintetico, curadora, base_rica, campus
):
    disponibilizar(curadora, base_rica, nome=sintetico.MODELO.nome)
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")
    pagina = client.get(BIBLIOTECA).content.decode()
    assert pagina.count(sintetico.MODELO.nome) == 2
    assert "Modelo da instituição" in pagina and "Modelo do GPS" in pagina


# ---- o detalhe ----------------------------------------------------------------------------------


def test_o_detalhe_sem_destino_diz_como_usar_sem_campo_nem_botao(
    client, seletor_ligado, catalogo_sintetico
):
    entrar(client)
    pagina = client.get(detalhe()).content.decode()

    assert "Quando usar" in pagina
    assert "Partir de um modelo" in pagina
    assert 'name="ancora"' not in pagina
    assert "Usar este modelo" not in pagina
    assert "O que você revisa" in pagina
    assert "Trechos do edital de referência" in pagina
    assert "ANEXO II — Requerimento de atendimento especializado (a acrescentar)" in pagina
    assert "sem a extração" in pagina
    assert "Leia o modelo inteiro" in pagina
    assert "7 dias antes do início das inscrições" in pagina
    assert sintetico.LIMITACAO in pagina
    assert "Adaptado do Edital 1/2027 sintético · versão 1, de 21/12/2026" in pagina
    # O curador não tem ação sobre o modelo do GPS (FR-10436).
    for acao in ("Editar", "Atualizar a versão", "Descontinuar", "Reativar"):
        assert acao not in pagina


def test_as_datas_calculadas_nao_gravam_nada_e_marcam_o_que_ficou_para_tras(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado
):
    """FR-10454, UX-2108: com a âncora a dois dias, a publicação do Edital cai antes de hoje."""
    entrar(client)
    vazio_sem_publicado.refresh_from_db()
    revisao = vazio_sem_publicado.revision
    antes = (RegistroAuditoria.objects.count(), IdempotencyRecord.objects.count())

    pagina = client.get(detalhe(edital=vazio_sem_publicado, ancora=daqui_a(2))).content.decode()

    assert '<table class="datas-calculadas">' in pagina
    assert '<span class="marca-da-data">antes de hoje</span>' in pagina
    assert "Usar este modelo com estas datas" in pagina
    assert (RegistroAuditoria.objects.count(), IdempotencyRecord.objects.count()) == antes
    vazio_sem_publicado.refresh_from_db()
    assert vazio_sem_publicado.revision == revisao


@pytest.mark.parametrize("ancora", ["31-02-2027", "9999-12-31", "0001-01-01"])
def test_a_data_invalida_volta_junto_do_campo(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado, ancora
):
    """A data fora da janela não derruba a página: antes, o ano 9999 levava um Evento além do que
    `datetime` representa, e a gestão respondia 500."""
    entrar(client)
    resposta = client.get(detalhe(edital=vazio_sem_publicado, ancora=ancora))
    assert resposta.status_code == 200
    pagina = resposta.content.decode()
    assert 'id="erro-ancora"' in pagina
    assert "datas-calculadas" not in pagina


def test_aplicar_com_data_fora_da_janela_volta_com_a_recusa_no_campo(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado
):
    entrar(client)
    resposta = client.post(
        reverse("interface:modelo-de-referencia-aplicar", args=[sintetico.CHAVE]),
        {"edital": vazio_sem_publicado.id, "ancora": "9999-12-31", "chave_idempotencia": "ui-9999"},
    )
    assert resposta.status_code == 422
    assert 'id="erro-ancora"' in resposta.content.decode()
    assert not vazio_sem_publicado.perfis.exists()


def test_aplicar_sem_data_volta_ao_detalhe_com_a_recusa_no_campo(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado
):
    entrar(client)
    resposta = client.post(
        reverse("interface:modelo-de-referencia-aplicar", args=[sintetico.CHAVE]),
        {"edital": vazio_sem_publicado.id, "chave_idempotencia": "ui-sem-data"},
    )
    assert resposta.status_code == 422
    corpo = resposta.content.decode()
    assert 'id="erro-ancora"' in corpo
    assert not vazio_sem_publicado.perfis.exists()


def test_rascunho_cheio_pede_confirmacao_e_a_ancora_atravessa(
    client, seletor_ligado, catalogo_sintetico, vazio_sem_publicado
):
    ator = ator_institucional(*ELABORADORA)
    aplicar_referencia(vazio_sem_publicado, ator, ancora="2027-06-01")
    entrar(client)
    vazio_sem_publicado.refresh_from_db()
    url = reverse("interface:modelo-de-referencia-aplicar", args=[sintetico.CHAVE])

    confirmacao = client.post(
        url,
        {
            "edital": vazio_sem_publicado.id,
            "ancora": "2027-09-01",
            "revisao": vazio_sem_publicado.revision,
            "chave_idempotencia": "ui-troca",
        },
    ).content.decode()
    assert "Substituir o que está no Edital?" in confirmacao
    assert 'name="ancora" value="2027-09-01"' in confirmacao
    assert f'action="{url}"' in confirmacao

    confirmada = client.post(url, campos_do_formulario(confirmacao, url))
    assert confirmada.status_code == 302
    evento = servico.origem_por_modelo_de_referencia(vazio_sem_publicado)
    assert evento.detalhe["ancora"]["data"] == "2027-09-01"


# ---- o derivado ---------------------------------------------------------------------------------


@pytest.fixture
def derivado(catalogo_sintetico, vazio_sem_publicado):
    return aplicar_referencia(
        vazio_sem_publicado, ator_institucional(*ELABORADORA), ancora="2027-06-01"
    )


def test_o_banner_nomeia_o_modelo_a_versao_e_os_trechos_pela_etapa(
    client, seletor_ligado, derivado
):
    """FR-10429, UX-2106: os trechos onde estão, o anexo esperado, nenhum link de gestão."""
    entrar(client)
    conteudo = client.get(compor(derivado, "conteudo")).content.decode()

    assert f"partiu do modelo do GPS “{sintetico.MODELO.nome}”, versão 1" in conteudo
    assert "adaptado do Edital 1/2027 sintético" in conteudo
    assert "calculadas a partir de 01/06/2027" in conteudo
    nesta_etapa = conteudo.split("Nesta etapa:")[1].split("</ul>\n")[0]
    assert "Trechos do edital de referência, na etapa Conteúdo" in nesta_etapa
    assert sintetico.PAGINA_DA_UNIDADE in nesta_etapa
    outras = conteudo.split("O que revisar nas outras etapas")[1]
    assert "Trechos do edital de referência, na etapa Perfis de Vaga" in outras
    assert f"«{sintetico.NOME_DO_CURSO}», no nome do Perfil" in outras
    assert "ANEXO II — Requerimento de atendimento especializado (a acrescentar)" in outras
    assert compor(derivado, "perfis") in outras
    assert compor(derivado, "anexos") in outras
    assert "/gestao/modelos-de-edital/gps/" not in conteudo
    assert "A extração do sorteio não veio do modelo." in conteudo


def test_o_banner_nao_depende_do_catalogo_de_agora(client, seletor_ligado, derivado, monkeypatch):
    """FR-10425: com o modelo retirado, o derivado diz o mesmo de si."""
    from dataclasses import replace

    retirado = sintetico.catalogo_sintetico(replace(sintetico.MODELO, atual=None))
    monkeypatch.setattr(catalogo, "atual", lambda: retirado)
    entrar(client)
    pagina = client.get(compor(derivado)).content.decode()
    assert f"partiu do modelo do GPS “{sintetico.MODELO.nome}”, versão 1" in pagina


def test_a_data_alterada_no_cronograma_grava_como_em_qualquer_edital(
    client, seletor_ligado, derivado
):
    """FR-10455: nada prende a data à âncora."""
    entrar(client)
    tela = client.get(compor(derivado, "cronograma")).content.decode()
    campos = campos_do_formulario(tela, "formulario")
    inicio = next(nome for nome, valor in campos.items() if nome.endswith("-startAt") and valor)
    campos[inicio] = "2027-05-20T10:00"

    resposta = client.post(compor(derivado, "cronograma"), campos)

    assert resposta.status_code == 302, resposta.content.decode()[:2000]
    inicios = {
        evento.start_at.astimezone(timezone.get_current_timezone()).strftime("%Y-%m-%dT%H:%M")
        for evento in derivado.cronograma.eventos.all()
    }
    assert "2027-05-20T10:00" in inicios


def test_a_trilha_diz_o_modelo_do_gps_em_palavras(client, seletor_ligado, derivado):
    identificar(client, "auditora", ["auditor"])
    pagina = client.get(reverse("interface:auditoria", args=[derivado.id])).content.decode()
    assert "Criação a partir de modelo do GPS" in pagina
    assert (
        f"a partir do modelo do GPS “{sintetico.MODELO.nome}”, versão 1, com as inscrições em "
        "01/06/2027"
    ) in pagina
    assert sintetico.VERSAO.resumo_do_conteudo not in pagina


def test_o_banner_some_depois_da_publicacao(client, seletor_ligado, derivado):
    Edital.objects.filter(pk=derivado.pk).update(status=Edital.Status.PUBLICADO)
    entrar(client)
    pagina = client.get(compor(derivado)).content.decode()
    assert "partiu do modelo do GPS" not in pagina


def test_a_previa_do_documento_nao_leva_origem_limitacoes_nem_motivos(
    client, seletor_ligado, derivado
):
    """FR-10451, FR-10458, SC-4211: o trecho está no texto; a anotação dele, nunca."""
    entrar(client)
    resposta = client.get(reverse("interface:previa-documento", args=[derivado.id]))
    assert resposta.status_code == 200
    texto = re.sub(r"\s+", " ", texto_de_pdf_bytes(resposta.content))

    # A contraprova de que a leitura do PDF funciona: o trecho a substituir está lá, de propósito.
    assert sintetico.PAGINA_DA_UNIDADE in texto
    for anotacao in sintetico.textos_fora_do_documento():
        assert anotacao not in texto, anotacao


# ---- convivência com a 188 ----------------------------------------------------------------------


def test_o_banner_e_a_trilha_do_modelo_da_instituicao_nao_mudam(
    client, seletor_ligado, catalogo_sintetico, curadora, base_rica, campus
):
    """FR-10437: o derivado de modelo da instituição diz o que dizia."""
    modelo = disponibilizar(curadora, base_rica)
    alvo, ator = campus
    aplicar(modelo, alvo, ator)
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")

    pagina = client.get(compor(alvo)).content.decode()
    assert "iniciado a partir do modelo “Ingresso por sorteio”" in pagina
    assert "modelo do GPS" not in pagina
    assert "Trechos do edital de referência" not in pagina


def test_fora_da_biblioteca_so_lista_os_da_instituicao(
    curadoria, catalogo_sintetico, curadora, base_rica
):
    modelo = disponibilizar(curadora, base_rica)
    from processo_seletivo.editais.application import modelos

    modelos.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=modelo.revision)
    pagina = curadoria.get(BIBLIOTECA).content.decode()
    fora = pagina.split('id="fora-titulo"')[1]
    assert "Ingresso por sorteio" in fora
    assert sintetico.MODELO.nome not in fora
