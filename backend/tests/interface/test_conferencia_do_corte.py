"""Definir quem avança na própria página, e chamar mais pessoas com conferência (152; 273).

A `152` pôs uma conferência separada antes do único ato da cadeia gravado no primeiro clique. Desde
a `273` a página é a conferência: mostra o número explicado, o limite, as pessoas e as
consequências, e o botão confirma. O que estes casos prendem é a emissão uma vez só, a volta à
página quando a conta muda no meio, a separação entre chamar mais e refazer, e a autorização.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import IdempotencyRecord, RegistroAuditoria
from processo_seletivo.classificacao.models import Corte
from tests.interface.conftest import identificar
from tests.interface.test_corte import cliente_no_corte  # noqa: F401

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _campo(pagina, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', pagina).group(1)


def _tela(client, edital, marco):
    return client.get(reverse("interface:corte", args=[edital.id, marco])).content.decode()


def _formulario(pagina, rota):
    """Os campos do formulário que vai a `rota`, lidos da página."""
    acao = pagina.index(f"/corte/{rota}")
    formulario = pagina[acao : pagina.index("</form>", acao)]
    campos = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', formulario))
    motivo = re.search(r'<textarea[^>]*name="motivo"[^>]*>(.*?)</textarea>', formulario, re.S)
    return {**campos, **({"motivo": motivo.group(1)} if motivo else {})}


def _confirmar(client, url, pagina, **mudado):
    """O envio do botão da página lida: `emitir` ou `continuar`, pelo endereço."""
    return client.post(url, {**_formulario(pagina, url.rsplit("/", 1)[1]), **mudado})


def _fotografia(client):
    """Tudo o que a conferência não pode tocar (FR-5830)."""
    return {
        "cortes": Corte.objects.count(),
        "trilha": RegistroAuditoria.objects.count(),
        "chaves": IdempotencyRecord.objects.count(),
        "sessao": dict(client.session.items()),
    }


def _url(edital, marco):
    return reverse("interface:emitir-corte", args=[edital.id, marco])


def _emitir(client, edital, marco):
    return _confirmar(client, _url(edital, marco), _tela(client, edital, marco))


def _texto(pagina):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", pagina)).replace(" .", ".")


# --- A página é a conferência (FR-17720 a FR-17723) -----------------------------------------------


def test_ler_a_pagina_e_enviar_sem_confirmar_nao_gravam(cliente_no_corte):  # noqa: F811
    client, edital, marco = cliente_no_corte
    campos = _formulario(_tela(client, edital, marco), "emitir")
    del campos["confirmar"]
    antes = _fotografia(client)

    resposta = client.post(_url(edital, marco), campos)

    assert resposta.status_code == 302, "a página aberta antes da 273 volta a ela"
    assert _fotografia(client) == antes and antes["cortes"] == 0


def test_a_pagina_explica_o_numero_mostra_o_limite_e_confirma(cliente_no_corte):  # noqa: F811
    client, edital, marco = cliente_no_corte

    pagina = _tela(client, edital, marco)
    lido = _texto(pagina)

    assert "Avançam 2 pessoas: 2 pelo número fixo do Edital." in lido
    assert "Quem está no limite" in lido and "A nota separou as duas: 80, contra 70." in lido
    assert "Essas pessoas seguem para a Etapa Entrevista." in lido
    assert "Avançar não é ter vaga" in lido
    botao = pagina.index('<button type="submit" class="botao">Definir quem avança</button>')
    assert pagina.index("Quem está no limite") < pagina.index("Todas as pessoas") < botao
    for antiga in ("faixa", "alvo", "geração", "progri", "corte "):
        assert antiga not in lido.lower(), antiga


def test_sem_etapa_seguinte_fala_de_quem_pode_ser_convocado(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """FR-5827, FR-17731: no certame só de sorteio não há Etapa seguinte para onde ir."""
    from tests.fixtures.corte import MARCO, montar_cenario_do_corte, regra

    edital, _, _ = montar_cenario_do_corte(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        cut=regra(governedStage="NONE", continuation="ALLOWED"),
        prefixo="corte-sem-etapa",
    )
    identificar(client, "carlos", ["gestor"])

    lido = _texto(_tela(client, edital, MARCO))

    assert "Definir até quem pode ser convocado" in lido
    assert "Podem ser convocadas 2 pessoas:" in lido
    assert "Essas pessoas podem ser convocadas, na ordem." in lido
    assert "Etapa seguinte" not in lido and "vança" not in lido


def test_o_que_se_grava_e_o_que_a_pagina_mostrou_e_uma_vez_so(cliente_no_corte):  # noqa: F811
    """FR-5831, FR-5832, SC-10700 — e o duplo clique não emite duas."""
    client, edital, marco = cliente_no_corte
    url, resposta = _url(edital, marco), None
    pagina = client.get(reverse("interface:corte", args=[edital.id, marco]))
    mostradas = {
        linha["inscricao_id"] for linha in pagina.context["lista"]["posicoes"] if linha["dentro"]
    }

    resposta = _confirmar(client, url, pagina.content.decode())
    segunda = _confirmar(client, url, pagina.content.decode())

    assert resposta.status_code == segunda.status_code == 302
    gravadas = Corte.objects.get().itens.filter(consequencia="PROGREDIU")
    assert {str(item.inscricao_id) for item in gravadas} == mostradas
    feito = _texto(client.get(resposta["Location"]).content.decode())
    assert "Definido quem avança" in feito and "2 pessoas, até o 2º lugar." in feito
    assert "Próximo nesta lista" in feito


def test_o_que_outra_pessoa_definiu_no_meio_nao_se_refaz(cliente_no_corte, gestor):  # noqa: F811
    """FR-17702, FR-17723: a definição de agora está em dia; confirmar de novo a refaria igual."""
    from tests.fixtures.corte import emitir

    client, edital, marco = cliente_no_corte
    pagina = _tela(client, edital, marco)
    emitir(edital, gestor, chave="outra-pessoa-152")

    resposta = _confirmar(client, _url(edital, marco), pagina)

    assert resposta.status_code == 409
    assert Corte.objects.count() == 1, "só o da outra pessoa"
    lido = _texto(resposta.content.decode())
    assert "Nada foi gravado: isto já está definido nesta lista" in lido
    assert "Você não precisa fazer nada aqui." in lido


def test_refazer_e_recolhido_pede_motivo_e_diz_o_que_acontece(cliente_no_corte):  # noqa: F811
    client, edital, marco = cliente_no_corte
    _emitir(client, edital, marco)

    pagina = _tela(client, edital, marco)
    assert '<details class="sucessao"><summary>Refazer, com motivo</summary>' in pagina
    lido = _texto(pagina)
    assert "Passa a valer a regra do Edital: Avançam 2 pessoas" in lido
    assert "deixa de valer, e continua no registro." in lido
    assert "fica registrada em seu nome e não se apaga" in lido

    _confirmar(client, _url(edital, marco), pagina, motivo="Recurso deferido.")

    sucessora = Corte.objects.exclude(corte_anterior=None).get()
    assert sucessora.motivo == "Recurso deferido."


# --- Chamar mais pessoas (FR-17724) ---------------------------------------------------------------


def _pedir_mais(client, edital, marco, **dados):
    campos = _formulario(_tela(client, edital, marco), "continuar")
    campos.pop("motivo", None)
    url = reverse("interface:continuar-corte", args=[edital.id, marco])
    return url, client.post(url, {**campos, **dados})


def test_chamar_mais_pessoas_passa_pela_conferencia(cliente_no_corte):  # noqa: F811
    """FR-5829, SC-1903, SC-1904: a quantidade só se sabe depois de pedida."""
    client, edital, marco = cliente_no_corte
    _emitir(client, edital, marco)
    _tela(client, edital, marco)  # consome o resultado da emissão, que a sessão levava
    antes = _fotografia(client)

    url, conferencia = _pedir_mais(
        client, edital, marco, quantidade="1", motivo="Um indeferimento."
    )

    pagina = conferencia.content.decode()
    lido = _texto(pagina)
    assert conferencia.status_code == 200
    assert "1 pessoa a mais, no 3º lugar." in lido
    assert "quem já avança continua avançando" in lido and "Um indeferimento." in lido
    assert '<button type="submit" class="botao">Chamar mais pessoas</button>' in pagina
    assert _fotografia(client) == antes

    _confirmar(client, url, pagina)
    _confirmar(client, url, pagina)

    assert Corte.objects.count() == 2
    depois = _texto(_tela(client, edital, marco))
    assert "1 pessoa chamada a mais" in depois
    assert (
        "Avançam 3 pessoas, até o 3º lugar: 2 na definição (2 pelo número fixo do Edital) e 1 "
        "chamada depois." in depois
    )
    assert "e as chamadas depois dela deixam de valer" in depois, "refazer diz o que apaga"


def test_pedir_mais_do_que_resta_e_dito_sem_recusa(cliente_no_corte):  # noqa: F811
    """O comando aceita e alcança só quem resta (FR-5846); a conferência diz as duas quantias."""
    client, edital, marco = cliente_no_corte
    _emitir(client, edital, marco)

    _, conferencia = _pedir_mais(
        client, edital, marco, quantidade="99", motivo="Muitas desistências."
    )

    lido = _texto(conferencia.content.decode())
    assert "Não é possível chamar agora" not in lido
    assert "Você pediu 99, e a lista acaba antes." in lido


def test_chamar_mais_sem_a_assinatura_nao_grava(cliente_no_corte):  # noqa: F811
    """FR-5831: a confirmação forjada, sem a conferência, é recusada como conta divergente."""
    client, edital, marco = cliente_no_corte
    _emitir(client, edital, marco)

    _, resposta = _pedir_mais(client, edital, marco, quantidade="1", motivo="x", confirmar="1")

    assert resposta.status_code == 302 and Corte.objects.count() == 1
    assert (
        "Quem entra mudou desde a sua leitura" in client.get(resposta["Location"]).content.decode()
    )


def test_o_que_o_comando_recusaria_e_recusado_antes_do_botao(cliente_no_corte):  # noqa: F811
    client, edital, marco = cliente_no_corte
    _emitir(client, edital, marco)

    _, conferencia = _pedir_mais(client, edital, marco, quantidade="1")

    pagina = conferencia.content.decode()
    assert "Não é possível chamar agora" in pagina
    assert "Escreva por que é preciso chamar mais pessoas." in pagina
    assert "Chamar mais pessoas</button>" not in pagina


@pytest.mark.parametrize(("subject", "papeis"), [("auditora", ["auditor"]), ("x", ["elaborador"])])
def test_quem_nao_pode_emitir_continua_recusado(cliente_no_corte, subject, papeis):  # noqa: F811
    """FR-5833: a mesma porta de hoje, na conferência e na confirmação."""
    client, edital, marco = cliente_no_corte
    tela = _tela(client, edital, marco)
    identificar(client, subject, papeis)
    url = reverse("interface:emitir-corte", args=[edital.id, marco])
    dados = {
        "chave_idempotencia": _campo(tela, "chave_idempotencia"),
        "confirmacao_do_calculo": _campo(tela, "confirmacao_do_calculo"),
    }

    conferencia = client.post(url, dados)
    confirmacao = client.post(url, {**dados, "confirmar": "1"})

    assert conferencia.status_code == confirmacao.status_code == 403
    assert Corte.objects.count() == 0


# --- O sorteio ------------------------------------------------------------------------------------


def test_no_sorteio_nao_ha_nota_e_quem_separa_e_ele(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """FR-17726: a mesma página, sem coluna de nota nem frase de desempate."""
    from tests.fixtures.ocupacao_sorteada import certame_sorteado_com_quadro
    from tests.fixtures.sorteio import MARCO

    certame = certame_sorteado_com_quadro(
        gestor, api_client, manager_headers, process_payload, com_corte=True
    )
    identificar(client, "carlos", ["gestor"])

    pagina = _tela(client, certame["edital"], MARCO)
    lido = _texto(pagina)

    assert "Avançam 2 pessoas: 2 pelo número fixo do Edital." in lido
    assert "A ordem entre as duas é a do sorteio." in lido
    for so_da_nota in (
        "Nota",
        "Pontuação combinada",
        "Não foi possível explicar",
        "Mostrar por que",
    ):
        assert so_da_nota not in lido, so_da_nota
    assert _confirmar(client, _url(certame["edital"], MARCO), pagina).status_code == 302
    assert Corte.objects.get().itens.filter(consequencia="PROGREDIU").count() == 2
