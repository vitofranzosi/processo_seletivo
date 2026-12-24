"""A conferência única e a confirmação única, pela tela (159, FR-6801 a FR-6804, FR-6808).

O caminho do botão: o POST sem `etapa` responde a conferência, e o POST de confirmação, com o resumo
do texto conferido, pratica — convocar, comunicar e publicar.
"""

import re
import uuid
from datetime import timedelta
from pathlib import Path

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.models import (
    Convocacao,
    ConvocacaoPublicada,
    PublicacaoDeConvocados,
)
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.autoridades import AUTORIDADE_DO_RESULTADO
from tests.fixtures.convocacao import montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture(autouse=True)
def correio(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "nao-responda@exemplo.test"


def montar(gestor, api_client, manager_headers, process_payload, *, forma, prefixo):
    edital, _, _ = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        forma=forma,
        geral=2,
        cut=regra(surplusCount=1),
    )
    return edital


def campos(edital, chave):
    return {
        "lista": "",
        "chave": chave,
        "alcance": fluxo.previa_dos_titulares(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO)[
            "assinatura"
        ],
        "vencimento": (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"),
        "evento": "",
    }


def texto(resposta):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", resposta.content.decode()))


def test_por_mensagem_a_conferencia_mostra_o_publico_e_a_confirmacao_publica(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    edital = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        forma=FORMA_POR_MENSAGEM_INDIVIDUAL,
        prefixo="t159-msg",
    )
    identificar(client, "carlos", ["gestor"])
    endereco = reverse("interface:convocar-titulares", args=[edital.id, MARCO])
    dados = campos(edital, "t159-msg-chave")

    conferencia = client.post(endereco, dados)

    corpo = texto(conferencia)
    assert "Na página desta seleção, como informação" in corpo
    assert "Nada além disso: CPF, contato, explicação e documentos não aparecem" in corpo
    assert "Convocar 2 pessoas e enviar 2 mensagens" in corpo
    assert 'name="autoridade"' in conferencia.content.decode()
    assert PublicacaoDeConvocados.objects.count() == 0, "a conferência não publica nada"
    resumo = re.search(r'name="texto_conferido" value="([^"]*)"', conferencia.content.decode())

    confirmada = client.post(
        endereco,
        {
            **dados,
            "etapa": "confirmar",
            "texto_conferido": resumo.group(1),
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
        },
    )

    assert confirmada.status_code == 302
    [ato] = PublicacaoDeConvocados.objects.filter(edital=edital)
    assert ConvocacaoPublicada.objects.filter(publicacao=ato, efeito="DIVULGA").count() == 2
    recorte = texto(client.get(confirmada["Location"]))
    assert "A relação foi publicada na página pública" in recorte
    publica = client.get(reverse("portal:selecao", args=[edital.id])).content.decode()
    assert 'id="convocacoes-titulo"' in publica, "SC-2251: a relação está na página pública"


def test_por_publicacao_o_lugar_marcado_publica_como_ato_oficial(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    edital = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        forma=FORMA_POR_PUBLICACAO,
        prefixo="t159-gps",
    )
    identificar(client, "carlos", ["gestor"])
    endereco = reverse("interface:convocar-titulares", args=[edital.id, MARCO])
    dados = campos(edital, "t159-gps-chave")

    conferencia = client.post(endereco, dados).content.decode()

    assert 'name="veiculo" value="GPS"' in conferencia
    assert 'name="veiculo" value="EXTERNO"' in conferencia
    assert conferencia.count('value="confirmar"') == 1
    assert 'name="declaracao_do_veiculo"' in conferencia
    resumo = re.search(r'name="texto_conferido" value="([^"]*)"', conferencia).group(1)

    confirmada = client.post(
        endereco,
        {
            **dados,
            "etapa": "confirmar",
            "veiculo": "GPS",
            "versao": re.search(r'name="versao" value="([^"]*)"', conferencia).group(1),
            "texto_conferido": resumo,
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
            "declaracao_do_veiculo": "item 7.2 do Edital",
        },
    )

    assert confirmada.status_code == 302
    [ato] = PublicacaoDeConvocados.objects.filter(edital=edital)
    assert ato.declaracao_do_veiculo == "item 7.2 do Edital"
    assert ConvocacaoPublicada.objects.filter(publicacao=ato, efeito="CONVOCA").count() == 2
    assert "2 convocações feitas e publicadas" in texto(client.get(confirmada["Location"]))


def test_o_registro_externo_explica_a_divulgacao_e_nao_a_mensagem():
    """A frase das pendentes por publicação é a do registro, e não a do envio (revisão do #504)."""
    from django.template.loader import render_to_string

    html = render_to_string(
        "interface/_publicacao_no_gesto.html",
        {"escolha": {"opcoes": [], "unidade": "Cefor"}, "registro": True, "sufixo": "x"},
    )

    assert "citando onde foi publicada" in html and "O prazo corre do registro" in html
    assert "Se a mensagem sair" not in html


def test_a_chamada_de_uma_pessoa_confere_e_publica_no_gps_na_mesma_confirmacao(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """D-009: com a conferência da `152`, a chamada individual escolhe o veículo no botão dela."""
    from processo_seletivo.convocacao.application import selectors

    edital, _, _ = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="t159-chamada",
        forma=FORMA_POR_PUBLICACAO,
    )
    fila = selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"]
    identificar(client, "carlos", ["gestor"])
    endereco = reverse("interface:convocar", args=[edital.id, MARCO])
    dados = {
        "lista": "",
        "chave": "t159-chamada-chave",
        "inscricao": str(fila[0]),
        "vencimento": (timezone.localtime() + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M"),
    }

    conferencia = client.post(endereco, dados).content.decode()

    assert 'name="veiculo" value="GPS"' in conferencia and 'name="autoridade"' in conferencia
    assert PublicacaoDeConvocados.objects.count() == 0, "a conferência não publica nada"
    especie = re.search(r'name="especie" value="([^"]*)"', conferencia).group(1)
    resumo = re.search(r'name="texto_conferido" value="([^"]*)"', conferencia).group(1)

    confirmada = client.post(
        endereco,
        {
            **dados,
            "especie": especie,
            "etapa": "confirmar",
            "veiculo": "GPS",
            "versao": re.search(r'name="versao" value="([^"]*)"', conferencia).group(1),
            "texto_conferido": resumo,
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
            "declaracao_do_veiculo": "item 7.2 do Edital",
        },
    )

    assert confirmada.status_code == 302
    [ato] = PublicacaoDeConvocados.objects.filter(edital=edital)
    [vinculo] = ConvocacaoPublicada.objects.filter(publicacao=ato)
    assert vinculo.efeito == "CONVOCA" and str(vinculo.convocacao.inscricao_id) == str(fila[0])


# --- A recusa não tira a pessoa da conferência (auditoria de 23/12/2026, defeito D2) --------------


def confirmar_no_gps(client, endereco, dados, **campos_da_confirmacao):
    """A conferência e, com o resumo dela, a confirmação no GPS com os campos dados."""
    conferencia = client.post(endereco, dados).content.decode()
    resumo = re.search(r'name="texto_conferido" value="([^"]*)"', conferencia).group(1)
    especie = re.search(r'name="especie" value="([^"]*)"', conferencia)
    return client.post(
        endereco,
        {
            **dados,
            **({"especie": especie.group(1)} if especie else {}),
            "etapa": "confirmar",
            "veiculo": "GPS",
            "versao": re.search(r'name="versao" value="([^"]*)"', conferencia).group(1),
            "texto_conferido": resumo,
            "autoridade": str(AUTORIDADE_DO_RESULTADO),
            **campos_da_confirmacao,
        },
    )


@pytest.mark.parametrize("gesto", ["titulares", "uma-pessoa"])
@pytest.mark.parametrize(
    ("campos_errados", "campo"),
    [
        ({"declaracao_do_veiculo": "  "}, "declaracao_do_veiculo"),
        (
            {"declaracao_do_veiculo": "item 7.2 do Edital", "autoridade": str(uuid.uuid4())},
            "autoridade",
        ),
    ],
    ids=["sem-o-item", "autoridade-indisponivel"],
)
def test_a_recusa_fica_na_conferencia_com_o_preenchido_e_a_mesma_chave_conclui(
    client,
    seletor_ligado,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
    gesto,
    campos_errados,
    campo,
):
    """Antes, a pessoa voltava ao começo da tela da convocação, sem nada do que tinha digitado."""
    from processo_seletivo.convocacao.application import selectors
    from processo_seletivo.convocacao.models import Convocacao

    edital = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        forma=FORMA_POR_PUBLICACAO,
        prefixo=f"d2-{gesto[:3]}",
    )
    identificar(client, "carlos", ["gestor"])
    dados = {**campos(edital, f"d2-{gesto}-chave"), "complemento": "Ofício 12/2026."}
    endereco = reverse("interface:convocar-titulares", args=[edital.id, MARCO])
    if gesto == "uma-pessoa":
        fila = selectors.contexto_do_recorte(
            edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
        )["fila"]
        dados["inscricao"] = str(fila[0])
        endereco = reverse("interface:convocar", args=[edital.id, MARCO])

    recusada = confirmar_no_gps(client, endereco, dados, **campos_errados)

    corpo = recusada.content.decode()
    assert recusada.status_code >= 400 and "Confira e confirme. Nada foi gravado" in corpo
    assert Convocacao.objects.count() == PublicacaoDeConvocados.objects.count() == 0
    assert f'value="{dados["vencimento"]}"' in corpo and ">Ofício 12/2026.</textarea>" in corpo
    assert re.search(rf'name="{campo}"[^>]*aria-invalid="true"', corpo), "a recusa está no campo"
    assert "Fora do GPS»" not in corpo, "a frase não cita um botão que a tela não tem"

    concluida = confirmar_no_gps(
        client, endereco, dados, declaracao_do_veiculo="item 7.2 do Edital"
    )

    assert concluida.status_code == 302
    assert PublicacaoDeConvocados.objects.count() == 1, "a recusa não consumiu a chave"


def test_a_publicacao_oficial_do_gps_nao_oferece_registrar_outra(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """Registrar outra trocava, no portal, a publicação oficial por um texto digitado (D3)."""
    edital = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        forma=FORMA_POR_PUBLICACAO,
        prefixo="d3-tela",
    )
    identificar(client, "carlos", ["gestor"])
    endereco = reverse("interface:convocar-titulares", args=[edital.id, MARCO])

    confirmada = confirmar_no_gps(
        client, endereco, campos(edital, "d3-chave"), declaracao_do_veiculo="item 7.2 do Edital"
    )

    recorte = client.get(confirmada["Location"]).content.decode()
    assert "1ª publicação de convocados" in recorte
    pessoa = pagina_da_pessoa(client, Convocacao.objects.filter(edital=edital).first())
    assert "Corrigir esta convocação" in pessoa
    assert "Registrar outra publicação" not in recorte + pessoa


@pytest.mark.parametrize(
    "tela",
    [
        "convocacao_conferir.html",
        "_correcao_da_convocacao.html",
        "publicacao_de_convocados.html",
        "agenda_conferir.html",
    ],
)
def test_o_enter_nao_pratica_o_ato_que_nao_se_desfaz(tela):
    """O primeiro botão do formulário é o que o Enter aciona: ali, um desabilitado (D1).

    O comportamento é provado num navegador, em `tests/navegador/test_enter_nao_convoca.py`; aqui se
    prende a ordem, que uma edição do modelo desfaria sem aviso.
    """
    fonte = (
        Path(__file__).resolve().parents[2]
        / "processo_seletivo/interface/templates/interface"
        / tela
    ).read_text()
    [inicio] = [m.end() for m in re.finditer(r'<form method="post"[^>]*>', fonte)]

    assert '{% include "interface/_enter_nao_pratica.html" %}' in fonte
    assert fonte.index("_enter_nao_pratica.html", inicio) < fonte.index('type="submit"', inicio)
