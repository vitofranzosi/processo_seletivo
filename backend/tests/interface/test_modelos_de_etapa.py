"""Os modelos de etapa e a confirmação pela tela (199, US1, US2, US5).

O que se afirma é o caminho de quem elabora: o painel, o cartão que abre preenchido, a gravação
que aceita o rascunho incompleto, a pendência que impede a submissão, e a confirmação que se renova
quando o contexto muda. O domínio (o catálogo, o contexto) está em
`tests/unit/editais/test_modelos_de_etapa.py`.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.editais.application import modelos_de_etapa as contexto_dos_modelos
from processo_seletivo.editais.domain import modelos_de_etapa as dominio
from processo_seletivo.editais.models import ContextoDosModelosDeEtapa, EtapaAvaliacao
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.shared.canonical import canonical_bytes
from tests.interface.conftest import compor_rascunho, identificar
from tests.interface.test_compor import etapa, eventos, perfis

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ETAPA = "aaaaaaaa-0000-4000-8000-0000001990{:02d}"


@pytest.fixture
def elaborando(client, seletor_ligado, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(client, edital, perfis(), eventos())
    edital.refresh_from_db()
    return edital


def _gravar(client, edital, dados):
    edital.refresh_from_db()
    return client.post(etapa(edital, "etapas"), dados)


def didatica(**extras):
    """A prova didática do modelo, como o cartão a envia; sem resposta ao "Elimina?"."""
    dados = {
        "etapa-0-id": ETAPA.format(1),
        "etapa-0-order": "1",
        "etapa-0-modelo": "prova_didatica",
        "etapa-0-name": "Prova didática",
        "etapa-0-forma": "PONTUADA",
        "etapa-0-maximumScore": "100",
        "etapa-0-weight": "1",
        "etapa-0-minimumScore": "",
        "etapa-0-classificatory": "on",
        "etapa-0-caraterPorForma": "1",
        "etapa-0-alcance": "TODAS",
        "etapa-0-scheduleEventId": "",
        "etapa-0-contexto-eliminatory": "",
    }
    return {**dados, **extras}


def verificacao(codigos=("PCD",), **extras):
    """A verificação do modelo de heteroidentificação; sem resposta aos efeitos."""
    dados = {
        "etapa-0-id": ETAPA.format(2),
        "etapa-0-order": "1",
        "etapa-0-modelo": "heteroidentificacao",
        "etapa-0-name": "Verificação da autodeclaração",
        "etapa-0-forma": "DECISORIA",
        "etapa-0-rotuloFavoravel": "Deferido",
        "etapa-0-rotuloDesfavoravel": "Indeferido",
        "etapa-0-eliminatoryDecisoria": "on",
        "etapa-0-caraterPorForma": "1",
        "etapa-0-evaluationsPerRegistration": "3",
        "etapa-0-regraDeDeliberacao": "UNANIMOUS_FOR_FAVORABLE",
        "etapa-0-alcance": "RESTRITA",
        "etapa-0-modalityCodes": list(codigos),
        "etapa-0-scheduleEventId": "",
        "etapa-0-publicaResultadoProprio": "0",
        "etapa-0-contexto-unfavorableOutcomeEffect": "",
        "etapa-0-contexto-absenceEffect": "",
    }
    return {**dados, **extras}


def _registro(edital):
    return contexto_dos_modelos.ler(edital)


def _pendentes(edital):
    etapas = edital_snapshot(edital)["stages"]
    return [achado.path for achado in contexto_dos_modelos.achados(edital, etapas)]


# --- o painel e o fragmento --------------------------------------------------------------------


def test_o_painel_oferece_os_sete_comecos_fora_do_cartao(client, elaborando):
    """FR-10100, FR-10109: seis modelos e "Em branco", cada um o fragmento de sempre."""
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    painel = corpo[corpo.index("data-acrescentar-etapa") :]
    painel = painel[: painel.index("</details>")]
    for chave in dominio.MODELOS:
        assert f"?modelo={chave}" in painel
    nomes = re.findall(r"<strong>([^<]+)</strong> <span class=\"descricao-do-modelo\">", painel)
    assert nomes == [
        "Entrevista",
        "Heteroidentificação",
        "Análise documental",
        "Análise de títulos",
        "Prova objetiva ou escrita",
        "Prova de desempenho didático",
        "Em branco",
    ]


@pytest.mark.parametrize("chave", list(dominio.MODELOS))
def test_o_fragmento_de_cada_modelo_abre_preenchido_e_nada_grava(client, elaborando, chave):
    """FR-10103, FR-10105, FR-10108: os valores do modelo, o aviso e o marcador; nada no banco."""
    resposta = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id]) + f"?modelo={chave}&indice=0"
    )
    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    modelo = dominio.MODELOS[chave]
    assert f'data-modelo="{chave}"' in corpo
    assert 'name="etapa-0-modelo"' in corpo
    assert f'value="{modelo.valores["name"]}"' in corpo
    assert f"«{modelo.nome}» aplicada" in corpo
    assert "sugerido-pelo-modelo" in corpo
    assert not EtapaAvaliacao.objects.filter(edital=elaborando).exists()
    assert not ContextoDosModelosDeEtapa.objects.exists()


def test_a_pontuada_de_modelo_pergunta_se_elimina_sem_resposta(client, elaborando):
    """FR-10111, FR-10112: a pergunta no lugar da caixa, sem opção marcada."""
    corpo = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id]) + "?modelo=entrevista&indice=0"
    ).content.decode()
    assert "Elimina quem ficar abaixo da nota mínima?" in corpo
    assert 'name="etapa-0-eliminatory"' not in corpo
    sim = re.search(r'<input type="radio" id="etapa-0-eliminaResposta-sim"[^>]*>', corpo).group(0)
    nao = re.search(r'<input type="radio" id="etapa-0-eliminaResposta-nao"[^>]*>', corpo).group(0)
    assert "checked" not in sim and "checked" not in nao


def test_a_verificacao_nasce_com_os_efeitos_sem_resposta(client, elaborando):
    """FR-10111, FR-10107: o nome da Etapa não é o do modelo, e os efeitos não têm padrão."""
    corpo = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id])
        + "?modelo=heteroidentificacao&indice=0"
    ).content.decode()
    assert 'value="Verificação da autodeclaração"' in corpo
    for nome in ("efeitoDesfavoravel", "efeitoDaAusencia"):
        radios = re.findall(rf'<input type="radio" id="etapa-0-{nome}-[^"]+"[^>]*>', corpo)
        assert radios and not any("checked" in radio for radio in radios), nome


def test_em_branco_e_o_cartao_de_hoje(client, elaborando):
    """FR-10106: sem modelo, sem estados, com a caixa de sempre."""
    corpo = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id]) + "?indice=0"
    ).content.decode()
    assert "data-modelo" not in corpo
    assert "aviso-do-modelo" not in corpo
    assert 'name="etapa-0-eliminatory"' in corpo


def test_modelo_desconhecido_e_rota_que_nao_existe(client, elaborando):
    resposta = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id]) + "?modelo=prova_oral"
    )
    assert resposta.status_code == 404


# --- a gravação e a pendência ------------------------------------------------------------------


def test_o_rascunho_grava_sem_resposta_e_a_pendencia_aparece_na_revisao(client, elaborando):
    """FR-10117, FR-10143, SC-3902: grava; "O que falta para submeter" aponta o campo."""
    resposta = _gravar(client, elaborando, didatica())
    assert resposta.status_code == 302, resposta.content.decode()[:2000]
    assert _registro(elaborando) == {
        ETAPA.format(1): {"modelo": "prova_didatica", "confirmadas": {}}
    }
    assert _pendentes(elaborando) == [f"/stages/id={ETAPA.format(1)}/eliminatory"]
    revisao = client.get(etapa(elaborando, "revisao")).content.decode()
    assert "Confirme, na Etapa «Prova didática»" in revisao


def test_responder_confirma_e_tira_a_pendencia(client, elaborando):
    """FR-10113: a resposta dada no cartão desenhado pendente confirma no contexto atual."""
    _gravar(client, elaborando, didatica())
    _gravar(
        client,
        elaborando,
        didatica(**{"etapa-0-eliminaResposta": "SIM", "etapa-0-minimumScore": "70"}),
    )
    assert _registro(elaborando)[ETAPA.format(1)]["confirmadas"] == {"eliminatory": "PONTUADA"}
    assert _pendentes(elaborando) == []
    gravada = EtapaAvaliacao.objects.get(pk=ETAPA.format(1))
    assert gravada.eliminatory is True


def test_sim_sem_nota_minima_continua_pendente(client, elaborando):
    _gravar(client, elaborando, didatica(**{"etapa-0-eliminaResposta": "SIM"}))
    assert _pendentes(elaborando) == [f"/stages/id={ETAPA.format(1)}/eliminatory"]


def test_nao_e_resposta_e_grava_nao_eliminatoria(client, elaborando):
    """FR-10112: "Não" é diferente de "sem resposta"."""
    _gravar(client, elaborando, didatica(**{"etapa-0-eliminaResposta": "NAO"}))
    assert _pendentes(elaborando) == []
    assert EtapaAvaliacao.objects.get(pk=ETAPA.format(1)).eliminatory is False


def test_recarregar_e_mudar_campo_nao_relevante_nao_invalidam(client, elaborando):
    """FR-10114, D-005: o contexto não muda com o nome nem com o peso."""
    _gravar(client, elaborando, verificacao())
    respostas = {
        "etapa-0-efeitoDesfavoravel": "RESERVE_REMOVAL",
        "etapa-0-efeitoDaAusencia": "ELIMINATION",
    }
    _gravar(client, elaborando, verificacao(**respostas))
    assert _pendentes(elaborando) == []
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    contexto = dominio.contexto(
        {"forma": "DECISORIA", "modalityCodes": ["PCD"]}, "unfavorableOutcomeEffect"
    )
    assert f'name="etapa-0-contexto-unfavorableOutcomeEffect" value="{contexto}"' in corpo
    # O cartão volta com as respostas marcadas e os ocultos preenchidos: regravá-lo como veio, com
    # outro nome, mantém a confirmação.
    _gravar(
        client,
        elaborando,
        verificacao(
            **respostas,
            **{
                "etapa-0-name": "Verificação complementar",
                "etapa-0-contexto-unfavorableOutcomeEffect": contexto,
                "etapa-0-contexto-absenceEffect": contexto,
            },
        ),
    )
    assert _pendentes(elaborando) == []


def test_mudar_as_modalidades_renova_a_confirmacao(client, elaborando):
    """FR-10114, R-005: a opção que ficou marcada de outro contexto não confirma."""
    respostas = {
        "etapa-0-efeitoDesfavoravel": "RESERVE_REMOVAL",
        "etapa-0-efeitoDaAusencia": "ELIMINATION",
    }
    _gravar(client, elaborando, verificacao(**respostas))
    antigo = dominio.contexto(
        {"forma": "DECISORIA", "modalityCodes": ["PCD"]}, "unfavorableOutcomeEffect"
    )
    _gravar(
        client,
        elaborando,
        verificacao(
            codigos=("PCD", "AC"),
            **respostas,
            **{
                "etapa-0-contexto-unfavorableOutcomeEffect": antigo,
                "etapa-0-contexto-absenceEffect": antigo,
            },
        ),
    )
    assert sorted(_pendentes(elaborando)) == [
        f"/stages/id={ETAPA.format(2)}/absenceEffect",
        f"/stages/id={ETAPA.format(2)}/unfavorableOutcomeEffect",
    ]
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    radios = re.findall(r'<input type="radio" id="etapa-0-efeitoDesfavoravel-[^"]+"[^>]*>', corpo)
    assert not any("checked" in radio for radio in radios)


def test_a_decisoria_de_modelo_que_alcanca_todas_nao_pede_confirmacao(client, elaborando):
    """FR-10116: a análise documental elimina sem alternativa a confirmar."""
    _gravar(
        client,
        elaborando,
        {
            "etapa-0-id": ETAPA.format(3),
            "etapa-0-order": "1",
            "etapa-0-modelo": "analise_documental",
            "etapa-0-name": "Análise documental",
            "etapa-0-forma": "DECISORIA",
            "etapa-0-rotuloFavoravel": "Deferido",
            "etapa-0-rotuloDesfavoravel": "Indeferido",
            "etapa-0-eliminatoryDecisoria": "on",
            "etapa-0-caraterPorForma": "1",
            "etapa-0-alcance": "TODAS",
            "etapa-0-scheduleEventId": "",
        },
    )
    assert _pendentes(elaborando) == []
    assert EtapaAvaliacao.objects.get(pk=ETAPA.format(3)).eliminatory is True


def test_o_contexto_nao_entra_no_conteudo(client, elaborando):
    """FR-10102, FR-10141, SC-3900: o snapshot e o resumo canônico são os mesmos sem o contexto."""
    _gravar(
        client,
        elaborando,
        didatica(**{"etapa-0-eliminaResposta": "SIM", "etapa-0-minimumScore": "70"}),
    )
    com = canonical_bytes(edital_snapshot(elaborando))
    ContextoDosModelosDeEtapa.objects.filter(edital=elaborando).delete()
    sem = canonical_bytes(edital_snapshot(elaborando))
    assert com == sem
    assert b"prova_didatica" not in com


def test_a_etapa_de_modelo_e_igual_a_etapa_em_branco(client, elaborando):
    """SC-3900: os mesmos valores, pelo cartão em branco, gravam a mesma Etapa."""
    _gravar(
        client,
        elaborando,
        didatica(**{"etapa-0-eliminaResposta": "SIM", "etapa-0-minimumScore": "70"}),
    )
    de_modelo = edital_snapshot(elaborando)["stages"][0]
    em_branco = {
        **didatica(**{"etapa-0-eliminatory": "on", "etapa-0-minimumScore": "70"}),
    }
    for chave in ("etapa-0-modelo", "etapa-0-contexto-eliminatory"):
        em_branco.pop(chave)
    _gravar(client, elaborando, em_branco)
    sem_modelo = edital_snapshot(elaborando)["stages"][0]
    assert de_modelo == sem_modelo
    assert _registro(elaborando) == {}


def test_remover_a_etapa_a_tira_do_contexto(client, elaborando):
    _gravar(client, elaborando, didatica())
    _gravar(
        client,
        elaborando,
        {
            "etapa-0-id": ETAPA.format(4),
            "etapa-0-order": "1",
            "etapa-0-name": "Outra",
            "etapa-0-forma": "PONTUADA",
            "etapa-0-alcance": "TODAS",
            "etapa-0-caraterPorForma": "1",
            "etapa-0-scheduleEventId": "",
        },
    )
    assert _registro(elaborando) == {}


def test_gravar_outro_passo_preserva_o_contexto(client, elaborando):
    """R-003: `replace_draft` recria as Etapas em todo passo, e o contexto sobrevive."""
    _gravar(client, elaborando, didatica())
    antes = _registro(elaborando)
    edital = elaborando
    edital.refresh_from_db()
    resposta = client.post(etapa(edital, "cronograma"), eventos())
    assert resposta.status_code == 302
    assert _registro(edital) == antes
    assert _pendentes(edital) == [f"/stages/id={ETAPA.format(1)}/eliminatory"]


# --- a ajuda -----------------------------------------------------------------------------------


def test_as_entradas_novas_do_como_preencher(client, elaborando):
    """FR-10137, FR-10147: as entradas no bloco recolhido das Etapas e o bloco do Cronograma."""
    etapas = client.get(etapa(elaborando, "etapas")).content.decode()
    bloco = etapas[etapas.index('class="como-preencher"') :]
    bloco = bloco[: bloco.index("</details>")]
    for termo in (
        "Modelos de etapa",
        "Caráter",
        "Peso",
        "A quem a Etapa se aplica",
        "Efeito na reserva",
    ):
        assert f"<dt>{termo}</dt>" in bloco, termo
    assert "passo Inscrição, que vem depois deste" in bloco
    cronograma = client.get(etapa(elaborando, "cronograma")).content.decode()
    assert 'class="como-preencher"' in cronograma
    assert "<dt>Eventos criados pelas Etapas</dt>" in cronograma


# --- a decisão escondida não pode aparecer respondida (code review do #657) ---------------------


def _radios(corpo, nome):
    return re.findall(rf'<input type="radio" id="etapa-0-{nome}-[^"]+"[^>]*>', corpo)


def entrevista(**extras):
    dados = {
        **didatica(),
        "etapa-0-id": ETAPA.format(5),
        "etapa-0-modelo": "entrevista",
        "etapa-0-name": "Entrevista",
        "etapa-0-contexto-unfavorableOutcomeEffect": "",
        "etapa-0-contexto-absenceEffect": "",
    }
    return {**dados, **extras}


def test_a_decisao_escondida_se_desenha_sem_resposta(client, elaborando):
    """FR-10113, C-17: com "Sim" confirmado e todas as inscrições, os efeitos estão escondidos; o
    cartão os desenha sem opção marcada, e não pelo padrão "deixa de concorrer pela reserva" — senão
    a troca do alcance na tela os mostraria respondidos, e a gravação os confirmaria sem escolha."""
    _gravar(
        client,
        elaborando,
        entrevista(**{"etapa-0-eliminaResposta": "SIM", "etapa-0-minimumScore": "60"}),
    )
    assert _pendentes(elaborando) == []
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    for nome in ("efeitoDesfavoravel", "efeitoDaAusencia"):
        radios = _radios(corpo, nome)
        assert radios and not any("checked" in radio for radio in radios), nome


def test_trocar_o_alcance_faz_os_efeitos_aparecerem_pendentes(client, elaborando):
    """O caminho do code review: "Sim" e depois "Só as inscrições destas Modalidades". O formulário
    como o cartão o desenha não traz resposta aos efeitos, e a gravação os deixa pendentes."""
    respondida = {"etapa-0-eliminaResposta": "SIM", "etapa-0-minimumScore": "60"}
    _gravar(client, elaborando, entrevista(**respondida))
    _gravar(
        client,
        elaborando,
        entrevista(
            **respondida,
            **{
                "etapa-0-contexto-eliminatory": "PONTUADA",
                "etapa-0-alcance": "RESTRITA",
                "etapa-0-modalityCodes": ["PCD"],
            },
        ),
    )
    assert sorted(_pendentes(elaborando)) == [
        f"/stages/id={ETAPA.format(5)}/absenceEffect",
        f"/stages/id={ETAPA.format(5)}/unfavorableOutcomeEffect",
    ]


def test_a_decisoria_de_modelo_traz_o_elimina_sem_resposta_para_a_troca_de_forma(
    client, elaborando
):
    """O caminho do code review: a análise documental é eliminatória, e o "Sim" escondido viria
    marcado; trocada para "Com pontuação", a pergunta apareceria respondida."""
    corpo = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id])
        + "?modelo=analise_documental&indice=0"
    ).content.decode()
    radios = _radios(corpo, "eliminaResposta")
    assert radios and not any("checked" in radio for radio in radios)


def test_o_cartao_em_branco_nao_muda(client, elaborando):
    """A correção vale só para o cartão de modelo: o em branco desenha o padrão da 164."""
    _gravar(
        client,
        elaborando,
        {
            "etapa-0-id": ETAPA.format(6),
            "etapa-0-order": "1",
            "etapa-0-name": "Verificação",
            "etapa-0-forma": "DECISORIA",
            "etapa-0-rotuloFavoravel": "Deferido",
            "etapa-0-rotuloDesfavoravel": "Indeferido",
            "etapa-0-eliminatoryDecisoria": "on",
            "etapa-0-caraterPorForma": "1",
            "etapa-0-alcance": "RESTRITA",
            "etapa-0-modalityCodes": ["PCD"],
            "etapa-0-scheduleEventId": "",
        },
    )
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    retira = re.search(r'<input type="radio" id="etapa-0-efeitoDesfavoravel-retira"[^>]*>', corpo)
    assert "checked" in retira.group(0)
    assert "data-modelo" not in corpo


# --- as oportunidades de UI/UX do teste visual (oportunidades-de-ux.md) ------------------------


def test_a_caixa_desmarcada_pelo_modelo_nao_leva_a_marca_de_sugestao(client, elaborando):
    """Oportunidade 4: "Classificatória" vem desmarcada, e a marca dizia o contrário."""
    corpo = client.get(
        reverse("interface:fragmento-etapa", args=[elaborando.id])
        + "?modelo=heteroidentificacao&indice=0"
    ).content.decode()
    rotulo = re.search(r'<label for="etapa-0-classificatory"[^>]*>.*?</label>', corpo, re.S)
    assert "sugerido-pelo-modelo" not in rotulo.group(0)
    assert "marca-do-modelo" not in rotulo.group(0)


def test_a_restricao_tira_a_sugestao_e_pede_o_ajuste(client, elaborando):
    """Oportunidade 3: a Entrevista restrita não classifica nem tem peso, e o aviso o diz já."""
    _gravar(
        client,
        elaborando,
        entrevista(
            **{
                "etapa-0-eliminaResposta": "NAO",
                "etapa-0-alcance": "RESTRITA",
                "etapa-0-modalityCodes": ["PCD"],
            }
        ),
    )
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    ajuste = corpo[corpo.index('data-grupo="ajustar"') :]
    ajuste = ajuste[: ajuste.index("</div>")]
    assert "hidden" not in ajuste.split(">", 1)[0]
    assert 'data-item="classificatory">' in ajuste
    assert 'data-item="weight">' in ajuste
    rotulo = re.search(r'<label for="etapa-0-classificatory"[^>]*>', corpo).group(0)
    assert "sugerido-pelo-modelo" not in rotulo
    campo_do_peso = re.search(r'<p class="([^"]*)">(?:(?!</p>).)*?id="etapa-0-weight"', corpo, re.S)
    assert "sugerido-pelo-modelo" not in campo_do_peso.group(1)


def test_sim_sem_nota_minima_leva_o_caminho_a_nota(client, elaborando):
    """Oportunidade 5: respondido "Sim", o que falta é a nota, e o "Ir ao campo" leva a ela."""
    _gravar(client, elaborando, didatica(**{"etapa-0-eliminaResposta": "SIM"}))
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    item = re.search(r'<li data-item="eliminatory">.*?</li>', corpo, re.S).group(0)
    assert 'href="#etapa-0-minimumScore"' in item


def test_a_decisao_pendente_nao_se_repete_no_alto_do_passo(client, elaborando):
    """Oportunidade 8: no passo Etapas, ela fica só no aviso do cartão; a Revisão a mantém."""
    _gravar(client, elaborando, didatica())
    passo = client.get(etapa(elaborando, "etapas")).content.decode()
    assert "Confirme, na Etapa «Prova didática»" not in passo
    assert 'data-item="eliminatory">' in passo
    revisao = client.get(etapa(elaborando, "revisao")).content.decode()
    pendencias = revisao[revisao.index('id="revisao-titulo"') :]
    assert "Confirme, na Etapa «Prova didática»" in pendencias
