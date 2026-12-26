"""O texto que chega ao candidato, conferido antes do ato (125, US2, FR-3991 a FR-3997).

**O texto livre continua chegando ao candidato**, por decisão do usuário de 06/11/2026: o
complemento do fundamento e o fundamento do desfecho. O que estes casos prendem é o que veio no
lugar de tirá-lo: o aviso ao lado de cada campo, e a prévia, com o número de pessoas, antes do
botão que pratica o ato. A prévia é do servidor, e por isso o cliente de teste, que não roda
script, a vê como quem não tem script (FR-3995).
"""

import html
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.interface.conftest import identificar
from tests.interface.test_convocacao_em_fluxo import (
    VENCIMENTO,
    abrir,
    campos_da_conferencia,
    conferir_titulares,
    postar_titulares,
    previa,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def cenario_da_tela(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """O recorte do teste da `050`: duas vagas, dois titulares e uma suplente."""
    return montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="interface-125",
        geral=2,
        cut=regra(surplusCount=1),
    )


AVISO = "Este texto será mostrado ao candidato."
COMPLEMENTO = "Item 8.2 do Edital: apresentar-se na secretaria."


def _seguir(client, resposta):
    assert resposta.status_code == 302
    return client.get(resposta["Location"]).content.decode()


def _campos_da_conferencia(pagina):
    """Os campos do formulário da conferência, como o navegador os enviaria."""
    bloco = pagina.split('id="conferir-o-texto"', 1)[1].split("</section>", 1)[0]
    campos = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', bloco))
    texto = re.search(r"<textarea[^>]*name=\"([^\"]+)\"[^>]*>(.*?)</textarea>", bloco, re.S)
    campos[texto.group(1)] = texto.group(2)
    acao = re.search(r'<form method="post" action="([^"]+)"', bloco).group(1)
    return acao, {chave: valor.replace("&amp;", "&") for chave, valor in campos.items()}


def test_cada_campo_diz_que_o_texto_chega_ao_candidato(client, seletor_ligado, cenario_da_tela):
    """FR-3991, FR-3992, SC-1205: visível, ligado ao campo, e fora de bloco de ajuda escondido."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital)

    for campo in ("complemento-titulares", "complemento-individual"):
        descricao = re.search(rf'id="{campo}"[^>]*aria-describedby="([^"]+)"', pagina).group(1)
        assert re.search(rf'id="{descricao}"[^>]*><strong>{AVISO}</strong>', pagina), campo
    assert "O candidato lerá este fundamento" in pagina


def test_sem_complemento_o_gesto_passa_pela_conferencia_da_140(
    client, seletor_ligado, cenario_da_tela
):
    """D-004 da `125` revista pela `140` no gesto dos titulares: sem texto digitado, a
    conferência continua, e nada é praticado antes dela (FR-4800 da `140`)."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])

    resposta = conferir_titulares(client, edital, previa(edital)["assinatura"])

    assert resposta.status_code == 200
    assert "Confira e confirme. Nada foi gravado" in resposta.content.decode()
    assert Convocacao.objects.count() == 0


def test_com_complemento_a_previa_vem_antes_e_nao_pratica_nada(
    client, seletor_ligado, cenario_da_tela
):
    """FR-3993, FR-3994, FR-3996: o texto composto e quantas pessoas, sem ato nenhum.

    Nos titulares, desde a `140`, pela conferência dela: a página diz as pessoas uma a uma, e o
    botão repete o número.
    """
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    p = previa(edital)

    pagina = conferir_titulares(
        client, edital, p["assinatura"], complemento=COMPLEMENTO
    ).content.decode()

    assert Convocacao.objects.count() == 0
    assert "Confira e confirme. Nada foi gravado" in pagina
    assert f"{p['fundamento']} Complemento: {COMPLEMENTO}" in pagina
    assert "Serão convocadas (2)" in pagina
    assert "Convocar 2 pessoas" in pagina


def test_confirmada_a_previa_o_candidato_le_o_mesmo_texto(client, seletor_ligado, cenario_da_tela):
    """SC-1206, SC-1207: o texto gravado é o da prévia, e são tantos atos quanto ela disse."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    p = previa(edital)

    postar_titulares(client, edital, p["assinatura"], complemento=COMPLEMENTO)

    gravados = list(Convocacao.objects.values_list("fundamento", flat=True))
    assert len(gravados) == 2
    assert set(gravados) == {f"{p['fundamento']} Complemento: {COMPLEMENTO}"}


def test_texto_editado_na_previa_volta_a_previa(client, seletor_ligado, cenario_da_tela):
    """R-006: a prévia assina o texto; o editado e confirmado direto volta, sem ato."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    conferencia = conferir_titulares(
        client, edital, previa(edital)["assinatura"], complemento=COMPLEMENTO
    )
    campos = campos_da_conferencia(conferencia)

    pagina = client.post(
        reverse("interface:convocar-titulares", args=[edital.id, MARCO]),
        {**campos, "complemento": "Outro texto.", "etapa": "confirmar"},
    ).content.decode()

    assert Convocacao.objects.count() == 0
    assert "O texto mudou desde a prévia" in pagina
    assert "Complemento: Outro texto." in pagina


def test_a_volta_preserva_o_que_foi_preenchido(client, seletor_ligado, cenario_da_tela):
    """FR-3995: o texto volta editável, e o vencimento e o alcance viajam nos campos."""
    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    p = previa(edital)

    campos = campos_da_conferencia(
        conferir_titulares(client, edital, p["assinatura"], complemento=COMPLEMENTO)
    )

    assert campos["complemento"] == COMPLEMENTO
    assert campos["vencimento"] == VENCIMENTO
    assert campos["alcance"] == p["assinatura"]
    assert campos["chave"] == "tela-titulares"


def test_o_desfecho_passa_sempre_pela_previa(client, seletor_ligado, cenario_da_tela, gestor):
    """O fundamento do desfecho é obrigatório e chega ao candidato: a conferência é sempre."""
    from tests.fixtures.convocacao import convocar

    edital, _, _ = cenario_da_tela
    convocada = convocar(edital, gestor, previa(edital)["pessoas"][0]["id"], idempotency_key="d")
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:desfechar", args=[edital.id, MARCO, convocada["id"]])

    pagina = _seguir(
        client,
        client.post(
            url,
            {
                "especie": "DESISTENCIA_EXPRESSA",
                "fundamento": "Desistiu por escrito.",
                "chave": "k",
            },
        ),
    )

    assert not DesfechoDaConvocacao.objects.exists()
    # As duas camadas do portal (156, FR-6404): a frase simples, e o fundamento recolhido sob ela.
    hoje = f"{timezone.localtime():%d/%m/%Y}"
    lido = _bloco(pagina)
    assert (
        "O que a pessoa lê primeiro Desistência registrada. A comissão registrou a sua desistência "
        f"desta convocação em {hoje}. Esta convocação está encerrada para você." in lido
    )
    assert f"Recolhido em “Fundamento do registro” Registrado em {hoje}: Desistiu por" in lido
    assert "Este texto será mostrado a 1 pessoa." in pagina
    acao, campos = _campos_da_conferencia(pagina)
    client.post(acao, {**campos, "etapa": "confirmar"})
    assert DesfechoDaConvocacao.objects.get().fundamento == "Desistiu por escrito."


def _conferir_o_desfecho(client, edital, convocada, especie, **extra):
    return _seguir(
        client,
        client.post(
            reverse("interface:desfechar", args=[edital.id, MARCO, convocada]),
            {"especie": especie, "fundamento": "Fundamento digitado.", "chave": "q", **extra},
        ),
    )


def _bloco(pagina):
    bloco = pagina.split('id="conferir-o-texto"', 1)[1].split("</section>", 1)[0]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", bloco)).split())


@pytest.mark.parametrize(
    ("especie", "titulo", "efeito"),
    [
        ("ACEITE", "Conferir o aceite de ", "Fica apta para formalização"),
        ("INDEFERIMENTO", "Conferir o indeferimento de ", "a vaga volta à fila."),
        ("RECLASSIFICACAO", "Conferir a reclassificação de ", "passa a ser a última a chamar."),
    ],
)
def test_a_conferencia_do_desfecho_diz_de_quem_e(
    client, seletor_ligado, cenario_da_tela, gestor, especie, titulo, efeito
):
    """FR-3994, acrescida em 23/12/2026: nome, protocolo, prazo e efeito, no próprio bloco.

    Dizia "será mostrado a 1 pessoa", sem dizer qual, no alto de uma tela com todas elas.
    """
    from tests.fixtures.convocacao import convocar
    from tests.interface.test_portal_caminho_da_convocacao import comunicar

    edital, _, _ = cenario_da_tela
    pessoa, outra = previa(edital)["pessoas"][:2]
    convocada = convocar(
        edital,
        gestor,
        pessoa["id"],
        idempotency_key="q1",
        vencimento=timezone.now() + timezone.timedelta(days=5),
    )
    convocar(edital, gestor, outra["id"], idempotency_key="q2")
    identificar(client, "carlos", ["gestor"])

    pagina = _conferir_o_desfecho(client, edital, convocada["id"], especie)
    lido = _bloco(pagina)

    # O vermelho diz que o ato retira a vaga; o aceite confirma na cor comum (225, FR-12766).
    assert ('value="confirmar" class="botao perigoso"' in pagina) == (especie != "ACEITE")
    assert f"{titulo}{pessoa['nome']}" in lido
    assert f"{pessoa['nome']} · {pessoa['protocolo']}" in lido
    assert outra["nome"] not in lido
    assert "Ainda não começou" in lido
    assert efeito in lido
    assert "Nada foi gravado até aqui." in lido
    comunicar(edital, gestor, convocada["id"], "q-com")
    assert "ela ainda está no prazo." in _bloco(
        _conferir_o_desfecho(client, edital, convocada["id"], especie)
    )


def test_o_prazo_que_vence_entre_a_previa_e_o_clique_volta_a_previa(
    client, seletor_ligado, cenario_da_tela, gestor
):
    """FR-3994: o que a conferência disse da pessoa também é assinado."""
    from unittest import mock

    from tests.fixtures.convocacao import convocar
    from tests.interface.test_portal_caminho_da_convocacao import comunicar

    edital, _, _ = cenario_da_tela
    convocada = convocar(
        edital,
        gestor,
        previa(edital)["pessoas"][0]["id"],
        idempotency_key="v1",
        vencimento=timezone.now() + timezone.timedelta(minutes=5),
    )
    comunicar(edital, gestor, convocada["id"], "v-com")
    identificar(client, "carlos", ["gestor"])
    acao, campos = _campos_da_conferencia(
        _conferir_o_desfecho(client, edital, convocada["id"], "INDEFERIMENTO")
    )
    depois = timezone.now() + timezone.timedelta(minutes=10)

    with mock.patch("django.utils.timezone.now", return_value=depois):
        pagina = _seguir(client, client.post(acao, {**campos, "etapa": "confirmar"}))

    assert not DesfechoDaConvocacao.objects.exists()
    assert "Venceu em " in _bloco(pagina)


def test_os_documentos_seguem_a_ordem_dos_cartoes(
    client, seletor_ligado, cenario_da_tela, monkeypatch
):
    """FR-5024 da 143: o protocolo não desempata antes da classificação, em nenhuma das duas telas.

    Os protocolos vão invertidos de propósito: na ordem natural, as duas contas coincidiam.
    """
    from processo_seletivo.convocacao.application import selectors
    from processo_seletivo.interface import conducao_da_convocacao

    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    p = previa(edital)
    na_fila = [str(pessoa["id"]) for pessoa in p["pessoas"]]
    postar_titulares(client, edital, p["assinatura"])
    originais = selectors.identidades_de

    def invertidos(inscricoes):
        lidas = originais(inscricoes)
        return {
            chave: {**dados, "protocolo": f"INS-{99 - na_fila.index(str(chave)):02d}"}
            if str(chave) in na_fila
            else dados
            for chave, dados in lidas.items()
        }

    monkeypatch.setattr(selectors, "identidades_de", invertidos)
    leitura = selectors.leitura_do_recorte(edital=edital, perfil_id=_perfil(), marco_id=MARCO)
    cartoes = [linha["convocacao"] for linha in leitura["linhas"]]
    assert [str(c.inscricao_id) for c in cartoes] == na_fila

    posicoes = [
        conducao_da_convocacao.pessoas_do_recorte(edital=edital, vigente=c)["posicao"]
        for c in cartoes
    ]
    assert posicoes == [1, 2]


def test_a_chamada_individual_com_complemento_confere_na_conferencia_da_chamada(
    client, seletor_ligado, cenario_da_tela
):
    """Uma conferência só (152, FR-5821): a da chamada, que mostra o fundamento com o complemento.

    Até a 152 a chamada com complemento abria a conferência de texto da `125`; agora toda chamada
    individual passa pela conferência da chamada, e ela substitui a de texto nestes gestos.
    """
    from processo_seletivo.convocacao.application import fluxo
    from tests.interface.test_convocacao_em_fluxo import campos_da_conferencia

    edital, _, _ = cenario_da_tela
    identificar(client, "carlos", ["gestor"])
    pessoa = previa(edital)["pessoas"][0]["id"]
    leitura = fluxo.selectors.leitura_do_recorte(edital=edital, perfil_id=_perfil(), marco_id=MARCO)
    derivado = fluxo.fundamentos_por_especie(
        edital=edital, perfil_id=_perfil(), lista_id=None, apuracao=leitura["apuracao"]
    )["VAGA_INICIAL"]
    url = reverse("interface:convocar", args=[edital.id, MARCO])

    resposta = client.post(
        url,
        {
            "inscricao": pessoa,
            "vencimento": VENCIMENTO,
            "chave": "individual-125",
            "complemento": COMPLEMENTO,
        },
    )

    pagina = resposta.content.decode()
    assert resposta.status_code == 200
    assert Convocacao.objects.count() == 0
    assert "Confira e confirme. Nada foi gravado" in pagina
    assert html.unescape(f"{derivado} Complemento: {COMPLEMENTO}") in html.unescape(pagina)
    assert 'id="conferir-o-texto"' not in pagina
    client.post(url, {**campos_da_conferencia(resposta), "etapa": "confirmar"})
    assert Convocacao.objects.get().fundamento == f"{derivado} Complemento: {COMPLEMENTO}"


def _perfil():
    from tests.fixtures.edital import PROFILE_ID

    return PROFILE_ID
