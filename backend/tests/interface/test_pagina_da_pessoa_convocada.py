"""A página da pessoa convocada: porta, vizinhas, volta dos atos e relação (216, US3)."""

import re
from datetime import timedelta
from html import unescape
from types import SimpleNamespace
from unittest import mock
from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)

RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}


@pytest.fixture
def tres(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Três convocadas por mensagem, na ordem da fila; o Edital pede a Ficha pelo GPS."""
    edital, _, inscricoes = d.montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="216-pessoa",
        geral=3,
        cut=regra(surplusCount=1),
    )
    previa = fluxo.previa_dos_titulares(edital=edital, **RECORTE)
    fluxo.convocar_titulares(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        alcance_confirmado=previa["assinatura"],
        idempotency_key="216-titulares",
        vencimento=timezone.now() + timedelta(days=5),
        **RECORTE,
    )
    por_id = {i.id: i for i in inscricoes}
    chamadas = [
        linha["convocacao"]
        for linha in fluxo.selectors.leitura_do_recorte(edital=edital, **RECORTE)["linhas"]
    ]
    return SimpleNamespace(
        edital=edital, chamadas=chamadas, pessoas=[por_id[c.inscricao_id] for c in chamadas]
    )


def vencida():
    return mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9))


def url_da_pessoa(cenario, n, consulta=""):
    base = reverse(
        "interface:convocacao-da-pessoa", args=[cenario.edital.id, MARCO, cenario.chamadas[n].id]
    )
    return base + consulta


def ler(client, url, status=200):
    resposta = client.get(url)
    assert resposta.status_code == status, resposta.status_code
    return re.sub(r"\s+", " ", unescape(resposta.content.decode()))


def formulario(pagina, rota):
    achado = re.search(rf'<form method="post" action="([^"]*{rota}[^"]*)"(.*?)</form>', pagina)
    assert achado, rota
    return achado[1], dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', achado[2]))


def desfechar(client, pagina, especie, fundamento):
    """O desfecho pela página, com a conferência do texto (125)."""
    acao, campos = formulario(pagina, "/desfecho")
    volta = client.post(acao, {**campos, "especie": especie, "fundamento": fundamento})
    conferir = ler(client, volta["Location"])
    trecho = conferir.split('id="conferir-o-texto"')[1].split("</section>")[0]
    _, campos = formulario(trecho, "/desfecho")
    marca = {"ciencia_do_prazo": "1"} if especie == nomes.INDEFERIMENTO else {}
    return client.post(acao, {**campos, **marca, "fundamento": fundamento, "etapa": "confirmar"})


def test_a_pagina_diz_o_que_foi_pedido_e_a_situacao(client, seletor_ligado, tres):
    """FR-12130, FR-12131."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "carlos", ["gestor"])

    pagina = ler(client, url_da_pessoa(tres, 0))

    assert f"<h1>{tres.pessoas[0].nome}</h1>" in pagina
    itens = pagina.split('id="itens-pedidos"')[1].split("</section>")[0]
    assert "Ficha de Cadastramento" in itens
    assert "sinal-enviado" in itens and "sinal-conforme" not in itens


def test_as_vizinhas_e_a_volta_sao_as_da_relacao(client, seletor_ligado, tres):
    """FR-12132: só a primeira e a terceira têm documento a conferir."""
    for n in (0, 2):
        d.apresentar(tres.pessoas[n], tres.chamadas[n], d.FICHA)
    identificar(client, "carlos", ["gestor"])

    pagina = ler(client, url_da_pessoa(tres, 0, "?passo=conferir&pagina=2"))

    assert "Pessoa 1 de 2" in pagina
    assert f"Próxima: {tres.pessoas[2].nome}" in pagina
    assert tres.pessoas[1].nome not in pagina
    assert "Voltar a “Conferir documentos”" in pagina
    volta = re.search(r'href="([^"]+)">← Voltar', pagina)[1]
    assert volta.endswith("?passo=conferir&pagina=2#chamadas")


def test_depois_do_ato_a_pessoa_fica_na_pagina_e_a_proxima_e_a_que_estava(
    client, seletor_ligado, tres
):
    """FR-12133: a decidida saiu da relação, e a próxima é a seguinte, e não a primeira."""
    identificar(client, "carlos", ["gestor"])
    consulta = "?grupo=em_curso&ordem=documentos"

    pagina = ler(client, url_da_pessoa(tres, 1, consulta))
    seguinte = re.search(r'name="proxima" value="([^"]+)"', pagina)[1]
    volta = desfechar(client, pagina, nomes.INDEFERIMENTO, "Desistiu por telefone.")
    depois = ler(client, volta["Location"])

    assert DesfechoDaConvocacao.objects.count() == 1
    assert str(tres.chamadas[1].id) in volta["Location"]
    assert "Desfecho registrado." in depois
    assert "Indeferimento" in depois
    assert f"/{seguinte}?" in re.search(r'href="([^"]+)">Próxima:', depois)[1]
    assert "grupo=em_curso" in volta["Location"]


def test_o_atestado_tambem_fica_na_pagina_com_a_relacao(client, seletor_ligado, tres):
    """FR-12133: ele volta pelo próprio endereço da página, e não pelos campos da relação."""
    identificar(client, "carlos", ["gestor"])
    acao, campos = formulario(ler(client, url_da_pessoa(tres, 1, "?grupo=em_curso")), "/atestado")

    volta = client.post(
        acao,
        {
            **campos,
            "especie": nomes.ATESTADO_AUSENCIA_NA_PRIMEIRA_SEMANA,
            "conclusao": "Não compareceu à primeira aula.",
            "referencia_do_prazo": "Primeira semana letiva.",
        },
    )

    assert volta["Location"] == url_da_pessoa(tres, 1, "?grupo=em_curso")
    pagina = ler(client, volta["Location"])
    assert "Atestado de fato externo registrado." in pagina
    assert "Pessoa 2 de 3" in pagina


def test_na_ultima_a_pagina_diz_que_nao_ha_outra(client, seletor_ligado, tres):
    identificar(client, "carlos", ["gestor"])

    pagina = ler(client, url_da_pessoa(tres, 2, "?grupo=em_curso"))

    assert "Não há outra pessoa adiante nesta relação." in pagina
    assert "Voltar a “Prazo em curso”" in pagina


def test_a_volta_do_ato_e_remontada_e_nunca_seguida(client, seletor_ligado, tres):
    """R-004: relação forjada não vira destino, e filtro desconhecido some."""
    identificar(client, "carlos", ["gestor"])
    acao, campos = formulario(ler(client, url_da_pessoa(tres, 0)), "/comunicar")

    volta = client.post(
        acao, {**campos, "relacao": "grupo=em_curso&next=https://fora.example&passo=x"}
    )

    assert volta["Location"] == url_da_pessoa(tres, 0, "?grupo=em_curso") + (
        f"&proxima={campos['proxima']}"
    )
    assert client.post(acao, {**campos, "pessoa": "https://fora.example"}).status_code == 404


def test_a_corrigida_leva_a_vigente(client, seletor_ligado, tres, gestor):
    """FR-12130; e corrigir pela página volta para a convocação nova."""
    identificar(client, "carlos", ["gestor"])
    antiga = tres.chamadas[0]
    Convocacao.objects.create(
        **{
            campo.attname: getattr(antiga, campo.attname)
            for campo in Convocacao._meta.concrete_fields
            if campo.attname not in ("id", "convocacao_anterior_id", "motivo_da_sucessao")
        },
        convocacao_anterior=antiga,
        motivo_da_sucessao="Prazo maior.",
    )
    vigente = Convocacao.objects.get(convocacao_anterior=antiga)

    resposta = client.get(url_da_pessoa(tres, 0, "?grupo=em_curso"))

    assert resposta.status_code == 302
    assert f"/{vigente.id}?grupo=em_curso" in resposta["Location"]


def test_fora_do_alcance_e_404(client, seletor_ligado, tres):
    """FR-12135."""
    identificar(client, "carlos", ["gestor"])
    inexistente = reverse("interface:convocacao-da-pessoa", args=[tres.edital.id, MARCO, uuid4()])
    outro_marco = reverse(
        "interface:convocacao-da-pessoa", args=[tres.edital.id, uuid4(), tres.chamadas[0].id]
    )

    ler(client, inexistente, 404)
    ler(client, outro_marco, 404)
    identificar(client, "carlos", ["gestor"], escopo="outra-unidade")
    ler(client, url_da_pessoa(tres, 0), 404)
    identificar(client, "zeca", [])
    ler(client, url_da_pessoa(tres, 0), 403)


def test_a_pagina_dos_documentos_segue_a_relacao(client, seletor_ligado, tres):
    """FR-12134: da relação aos documentos, à próxima dela, e de volta."""
    for n in (0, 2):
        d.apresentar(tres.pessoas[n], tres.chamadas[n], d.FICHA)
    identificar(client, "carlos", ["gestor"])
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[tres.edital.id, MARCO, tres.chamadas[0].id]
    )

    pagina = ler(client, documentos + "?passo=conferir")

    seguinte = re.search(r'href="([^"]+)">Seguinte:', pagina)[1]
    assert str(tres.chamadas[2].id) in seguinte and "passo=conferir" in seguinte
    assert url_da_pessoa(tres, 0, "?passo=conferir") in pagina
    assert 'name="relacao" value="passo=conferir"' in pagina
    assert "#convocacao-" not in pagina


def test_aberto_o_arquivo_o_cartao_novo_continua_na_relacao(client, seletor_ligado, tres):
    """FR-12134: o cartão se recarrega pelo endereço dele, e marcar conforme exige abrir."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "carlos", ["gestor"])
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[tres.edital.id, MARCO, tres.chamadas[0].id]
    )

    pagina = ler(client, documentos + "?passo=conferir&ordem=documentos")
    enderecos = set(re.findall(r'data-cartao="([^"]+)"', pagina))

    assert enderecos
    for endereco in enderecos:
        assert 'name="relacao" value="passo=conferir&ordem=documentos"' in ler(client, endereco)


def test_o_fim_da_relacao_nao_e_o_fim_do_recorte(client, seletor_ligado, tres):
    for n in (0, 2):
        d.apresentar(tres.pessoas[n], tres.chamadas[n], d.FICHA)
    identificar(client, "carlos", ["gestor"])
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[tres.edital.id, MARCO, tres.chamadas[0].id]
    )
    requisito = tres.chamadas[0].itens_da_lista.get().id
    pagina = ler(client, documentos + f"?grupo=em_curso&q={tres.pessoas[0].protocolo}")
    acao = reverse(
        "interface:conferir-documento",
        args=[tres.edital.id, MARCO, tres.chamadas[0].id, requisito],
    )
    campos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', pagina))

    resposta = client.post(
        acao,
        {**campos, "resultado": "PENDENTE", "motivo": "Ilegível."},
        headers={"HX-Request": "true"},
    )

    corpo = re.sub(r"\s+", " ", unescape(resposta.content.decode()))
    assert "Não há outro documento a conferir nesta relação, e há no recorte" in corpo
    assert "a conferir neste recorte" not in corpo


def test_a_correcao_recusada_da_aba_antiga_diz_que_falhou(client, seletor_ligado, tres):
    """O formulário de antes da 216 não leva a pessoa, e a recusa mora na página dela."""
    identificar(client, "carlos", ["gestor"])
    pagina = ler(client, url_da_pessoa(tres, 0))
    correcao = pagina.split("data-correcao", 1)[1].split("</form>")[0]
    campos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', correcao))
    for campo in ("pessoa", "relacao", "proxima"):
        campos.pop(campo)

    volta = client.post(
        reverse("interface:convocar", args=[tres.edital.id, MARCO]), {**campos, "motivo": ""}
    )

    assert "A correção não foi feita" in ler(client, volta["Location"])


def test_a_decidida_lista_os_mesmos_itens_de_antes(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-12131: o Requerimento pedido não some da lista com o desfecho."""
    from tests.fixtures import jornada_do_convocado as j
    from tests.fixtures.atendimento import pagina_da_pessoa

    fx = j.Montagem(gestor, api_client, manager_headers, process_payload)
    certame = j.certame(
        fx, prefixo="216-req", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    pessoa, convocacao = j.convocar(certame, gestor, letra="216req")
    identificar(client, "carlos", ["gestor"])

    def itens():
        pagina = pagina_da_pessoa(client, convocacao)
        tabela = pagina.split('id="itens-pedidos"')[1].split("</section>")[0]
        return re.findall(r'<th scope="row">([^<]+)</th>', tabela)

    antes = itens()
    d.desfechar(certame[0], gestor, convocacao, nomes.INDEFERIMENTO, chave="216-req-desfecho")

    assert "Requerimento de Matrícula (formulário do GPS)" in antes
    assert itens() == antes
