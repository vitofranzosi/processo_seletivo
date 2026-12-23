"""A tela da convocação depois do vencimento (211): o que a comissão lê, e o que pode fazer."""

import re
from datetime import timedelta
from html import unescape
from types import SimpleNamespace
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.interface import andamento
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db(transaction=True)

RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO}


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def vencida():
    return mock.patch("django.utils.timezone.now", return_value=timezone.now() + timedelta(days=9))


def abrir(client, edital):
    resposta = client.get(reverse("interface:convocacao", args=[edital.id, MARCO]))
    assert resposta.status_code == 200
    return re.sub(r"\s+", " ", unescape(resposta.content.decode()))


def texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def secao(pagina, ident):
    return pagina.split(f'aria-labelledby="{ident}"')[1].split("</section>")[0]


def cartao(pagina, convocacao):
    return pagina.split(f'id="convocacao-{convocacao.id}"')[1].split("</article>")[0]


@pytest.fixture
def dois(fx):
    cenario = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="211-tela",
        geral=2,
        cut=regra(surplusCount=1),
    )
    edital, _, inscricoes = cenario
    antes = fluxo.previa_dos_titulares(edital=edital, **RECORTE)
    fluxo.convocar_titulares(
        actor=fx.gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        alcance_confirmado=antes["assinatura"],
        idempotency_key="211-titulares",
        vencimento=timezone.now() + timedelta(days=5),
        **RECORTE,
    )
    por_id = {i.id: i for i in inscricoes}
    pares = [(por_id[c.inscricao_id], c) for c in Convocacao.objects.order_by("id")]
    return SimpleNamespace(edital=edital, pares=pares)


def test_a_secao_separa_quem_nada_enviou_de_quem_se_decide_um_a_um(
    client, seletor_ligado, dois, fx
):
    """FR-11511 a FR-11513, UX-3100, UX-3101; e o andamento conta cada uma uma vez (RT-39)."""
    (enviou, dela), (calou, dele) = dois.pares
    d.apresentar(enviou, dela, d.FICHA)
    identificar(client, "carlos", ["gestor"])

    with vencida():
        pagina = abrir(client, dois.edital)
        [celula] = [
            c
            for c in _celulas(dois.edital, fx.gestor)
            if c.ato.startswith("Registrar o não atendimento")
        ]
        atos = [c.ato for c in _celulas(dois.edital, fx.gestor)]

    lote = secao(pagina, "vencidos")
    assert "1 convocação venceu sem que a pessoa enviasse nada do que foi pedido." in texto(lote)
    alcancadas = lote.split('<ol class="consequencias numeradas">')[1].split("</ol>")[0]
    assert calou.protocolo in alcancadas and enviou.protocolo not in alcancadas
    assert "não chegou: Ficha de Cadastramento" in texto(alcancadas)
    assert f'href="#convocacao-{dela.id}"' in lote
    assert "1 documento a conferir" in lote
    assert "Conferir antes de registrar o não atendimento da 1" in texto(lote)
    # RT-66, FR-11517: quem entregou em papel está nesta lista, e só a comissão sabe.
    aviso = lote.index("O GPS só sabe do que foi enviado por ele.")
    assert aviso < lote.index("<button"), "o aviso vem antes do botão"
    assert celula.contagem == 1
    conferir = atos.index("Conferir os documentos de 1 convocação")
    assert conferir < atos.index(celula.ato)

    # O cartão de quem enviou: o passo é conferir, e o não atendimento está na nota, com a razão.
    dela_na_tela = cartao(pagina, dela)
    assert "Conferir 1 documento recebido. O prazo venceu em" in texto(dela_na_tela)
    assert '<option value="NAO_ATENDIMENTO">' not in dela_na_tela
    assert "Esta pessoa respondeu à convocação" in dela_na_tela
    assert '<option value="NAO_ATENDIMENTO">' in cartao(pagina, dele)


def _celulas(edital, ator):
    return andamento.do_edital(edital, ator).providencias


def test_sem_ninguem_no_alcance_a_secao_nao_tem_botao(client, seletor_ligado, dois):
    """RT-24, FR-11513."""
    for pessoa, chamada in dois.pares:
        d.apresentar(pessoa, chamada, d.FICHA)
    identificar(client, "carlos", ["gestor"])

    with vencida():
        lote = secao(abrir(client, dois.edital), "vencidos")

    assert "Nenhuma convocação vencida ficou sem envio." in lote
    assert "2 convocações vencidas ficam de fora" in lote
    assert "<button" not in lote
    assert "O GPS só sabe" not in lote, "sem botão, não há registro a prevenir"


def test_o_lote_nao_grava_no_primeiro_clique(client, seletor_ligado, dois):
    """RT-70, FR-11518: sem complemento, o clique abre a conferência, e só ela registra.

    Na auditoria de 23/12/2026, um clique gravou 15 desfechos sem conferência nenhuma.
    """
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:nao-atendimento-dos-vencidos", args=[dois.edital.id, MARCO])

    with vencida():
        lote = secao(abrir(client, dois.edital), "vencidos")
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', lote))
        resposta = client.post(url, {**ocultos, "complemento": ""})
        assert not DesfechoDaConvocacao.objects.exists(), "o primeiro clique só confere"
        assert resposta["Location"].endswith("#conferir-o-texto")

        conferir = secao(abrir(client, dois.edital), "titulo-conferir-o-texto")
        lido = texto(conferir)
        assert "Nada foi gravado até aqui." in lido
        assert "Este texto será mostrado a 2 pessoas." in lido
        for pessoa, _ in dois.pares:
            assert f"{pessoa.protocolo} — {pessoa.nome}" in lido
        assert "Não há como desfazer pela tela." in lido
        botao = conferir.index("Registrar o não atendimento das 2")
        assert conferir.index("O GPS só sabe do que foi enviado por ele.") < botao
        assert "required" not in conferir.split("<textarea")[1].split(">")[0], "é opcional"

        # A confirmação sem o resumo, ou com o de outro texto, volta à conferência.
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', conferir))
        sem_resumo = {k: v for k, v in ocultos.items() if k != "texto_conferido"}
        client.post(url, {**sem_resumo, "complemento": "", "etapa": "confirmar"})
        client.post(url, {**ocultos, "complemento": "Outro texto.", "etapa": "confirmar"})
        assert not DesfechoDaConvocacao.objects.exists()

        confirmar = {**ocultos, "complemento": "", "etapa": "confirmar"}
        client.post(url, confirmar)
        client.post(url, confirmar)

    gravados = DesfechoDaConvocacao.objects.values_list("especie", flat=True)
    assert list(gravados) == [nomes.NAO_ATENDIMENTO] * 2, "o duplo clique não repete"


def test_a_conferencia_do_lote_recusa_o_alcance_que_mudou(client, seletor_ligado, dois):
    """RT-71, FR-11514, FR-11518: quem enviou depois da conferência não é alcançado."""
    (enviou, dela), _ = dois.pares
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:nao-atendimento-dos-vencidos", args=[dois.edital.id, MARCO])

    with vencida():
        lote = secao(abrir(client, dois.edital), "vencidos")
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', lote))
        client.post(url, ocultos)
        conferir = secao(abrir(client, dois.edital), "titulo-conferir-o-texto")
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', conferir))
    d.apresentar(enviou, dela, d.FICHA)
    with vencida():
        # Vale para a confirmação e para o primeiro clique de uma tela antiga: a recusa vem na hora,
        # sem conferência com um botão que falharia.
        for etapa in ({"etapa": "confirmar"}, {}):
            volta = client.post(url, {**ocultos, "complemento": "", **etapa})
            pagina = unescape(client.get(volta["Location"]).content.decode())
            assert "mudou desde que a tela foi aberta" in pagina
            assert 'id="conferir-o-texto"' not in pagina
            assert not DesfechoDaConvocacao.objects.exists()

        # A tela que voltou traz a relação de agora, e o caminho segue dela.
        lote = secao(abrir(client, dois.edital), "vencidos")
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', lote))
        client.post(url, ocultos)
        conferir = secao(abrir(client, dois.edital), "titulo-conferir-o-texto")
        assert enviou.protocolo not in conferir
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', conferir))
        client.post(url, {**ocultos, "complemento": "", "etapa": "confirmar"})
    assert DesfechoDaConvocacao.objects.count() == 1


def test_a_declaracao_dos_outros_canais_e_dada_na_conferencia(client, seletor_ligado, fx):
    """RT-49, RT-51: sem a marca nada se grava; a trazida como campo oculto não vale."""
    cenario = j.certame(fx, prefixo="211-tcanais", documentos=d.documentos_do_aluno()[:1])
    edital = cenario[0]
    _, convocacao = j.convocar(cenario, fx.gestor, letra="tcanais")
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:desfechar", args=[edital.id, MARCO, convocacao.id])
    dados = {
        "especie": nomes.NAO_ATENDIMENTO,
        "fundamento": "Não compareceu.",
        "chave": "211-tela",
        "outros_canais": "1",
    }

    with vencida():
        client.post(url, dados)
        pagina = abrir(client, edital)
        conferir = secao(pagina, "titulo-conferir-o-texto")
        assert "Verifiquei os outros canais" in conferir
        ocultos = dict(re.findall(r'type="hidden" name="([^"]+)" value="([^"]*)"', conferir))
        assert "outros_canais" not in ocultos
        confirmar = {**ocultos, "fundamento": dados["fundamento"], "etapa": "confirmar"}

        volta = client.post(url, confirmar)
        assert not DesfechoDaConvocacao.objects.exists()
        assert "Confirme que verificou os outros canais" in unescape(
            client.get(volta["Location"]).content.decode()
        )
        client.post(url, {**confirmar, "outros_canais": "1"})

    assert DesfechoDaConvocacao.objects.get().especie == nomes.NAO_ATENDIMENTO


def test_o_indeferimento_cita_o_requerimento_que_nao_veio(client, seletor_ligado, fx):
    """RT-47, RT-52, FR-11524, FR-11525: documentos conformes e requerimento não enviado."""
    cenario = j.certame(
        fx, prefixo="211-ireq", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="ireq")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, nomes.CONFORME, chave="ireq-c")
    j.abrir_rascunho(pessoa)
    identificar(client, "carlos", ["gestor"])

    with vencida():
        dela = cartao(abrir(client, cenario[0]), convocacao)

    assert "com a entrega incompleta" in dela
    assert "Requerimento de Matrícula</strong> — começado e não enviado" in dela
    assert "Indeferir pelas pendências de documento" in dela
    assert "Requerimento de Matrícula: não enviado no prazo." in dela


def test_o_indeferimento_de_quem_so_enviou_o_requerimento(client, seletor_ligado, fx):
    """RT-53: houve resposta, e o que falta são os documentos."""
    cenario = j.certame(
        fx, prefixo="211-idoc", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="idoc")
    j.enviar_requerimento(pessoa)
    identificar(client, "carlos", ["gestor"])

    with vencida():
        dela = cartao(abrir(client, cenario[0]), convocacao)

    assert "Termo de Compromisso do Bolsista: não apresentado no prazo." in dela
    assert '<option value="NAO_ATENDIMENTO">' not in dela


def test_o_cartao_diz_a_situacao_do_requerimento_nos_tres_estados(client, seletor_ligado, fx):
    """RT-45, RT-63, FR-11536, FR-11537: e só com ele enviado a chamada é "pronta"."""
    cenario = j.certame(
        fx, prefixo="211-linha", documentos=d.documentos_do_bolsista(), requerimento=True
    )
    edital = cenario[0]
    pessoa, convocacao = j.convocar(cenario, fx.gestor, letra="linha")
    d.apresentar(pessoa, convocacao, d.FICHA)
    d.conferir(fx.gestor, convocacao, d.FICHA, nomes.CONFORME, chave="linha-c")
    identificar(client, "carlos", ["gestor"])
    documentos = reverse(
        "interface:documentos-da-convocacao", args=[edital.id, MARCO, convocacao.id]
    )

    def ler():
        return texto(cartao(abrir(client, edital), convocacao)), texto(
            unescape(client.get(documentos).content.decode())
        )

    for situacao, avancar in (
        ("não começado", lambda: j.abrir_rascunho(pessoa)),
        ("começado e não enviado", lambda: j.enviar_requerimento(pessoa)),
    ):
        dela, pagina = ler()
        for lido in (dela, pagina):
            assert f"Requerimento de Matrícula — {situacao}" in lido
            assert "Aguardando o candidato enviar o Requerimento de Matrícula" in lido
            assert "Pronta para o desfecho" not in lido
        assert (
            "Para registrar este desfecho, o Requerimento de Matrícula precisa estar enviado"
            in dela
        )
        avancar()

    dela, pagina = ler()
    for lido in (dela, pagina):
        assert "Requerimento de Matrícula — enviado em" in lido
        assert "Pronta para o desfecho: os documentos obrigatórios estão conferidos, e o " in lido
    assert "Registrar o desfecho de 1 convocação pronta" in [
        c.ato for c in _celulas(edital, fx.gestor)
    ]


def test_sem_requerimento_no_edital_nao_ha_linha_dele(client, seletor_ligado, dois):
    identificar(client, "carlos", ["gestor"])
    assert "Requerimento de Matrícula" not in cartao(abrir(client, dois.edital), dois.pares[0][1])
