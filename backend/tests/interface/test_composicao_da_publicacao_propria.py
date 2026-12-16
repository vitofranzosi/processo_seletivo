"""A composição da publicação própria pela tela (185, revisões de 11/12 e de 16/12/2026).

A opção só aparece na Etapa decisória restrita (FR-8700). Desde 16/12, **quem escolhe o Evento de
cada papel é quem elabora** (FR-8711, D-009): adota um Evento do Cronograma, ou cria um pela própria
Etapa; declarar Não, trocar o Evento ou remover a Etapa desvincula e nunca exclui (FR-8712, D-010).
A divisão do trabalho é a do alcance da `163`: **a folha esconde, o servidor descarta e confere**.
"""

import re
from pathlib import Path

import pytest
from django.urls import reverse

from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.editais.models.etapas import EtapaAvaliacao
from tests.interface.conftest import compor_rascunho, identificar
from tests.interface.test_compor import etapa, etapas_form, perfis

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

FOLHA = (
    Path(__file__).resolve().parents[2]
    / "processo_seletivo/interface/static/interface/gestao/telas.css"
)
PAPEIS = ("CONVOCACAO", "PRELIMINAR", "RECURSO", "DEFINITIVA")

# O caso das capturas (auditoria de 16/12/2026): sete Eventos cadastrados no passo Cronograma, que
# vem antes das Etapas. Os índices dão nome aos que a Etapa de verificação adota.
EVENTO = "bbbbbbbb-0000-4000-8000-0000001850{:02d}"
SETE = [
    ("INSCRICAO", "Período de inscrições", "2026-12-01T09:00", "2026-12-10T23:59"),
    ("Convocação", "Convocação para a verificação", "2026-12-15T08:00", ""),
    ("Procedimento", "Procedimento de verificação", "2026-12-16T13:40", "2026-12-16T17:00"),
    ("Resultado", "Resultado preliminar da verificação", "2026-12-17T14:00", ""),
    (
        "Recurso",
        "Prazo de recurso contra o resultado preliminar",
        "2026-12-18T08:00",
        "2026-12-19T17:00",
    ),
    ("Análise", "Análise de recurso", "2026-12-20T15:00", ""),
    ("Resultado", "Resultado definitivo da verificação", "2026-12-21T17:00", ""),
]
INSCRICOES, CONVOCACAO, PROCEDIMENTO, PRELIMINAR, RECURSO, ANALISE, DEFINITIVA = (
    EVENTO.format(i) for i in range(7)
)
ADOTADOS = {
    "CONVOCACAO": CONVOCACAO,
    "PRELIMINAR": PRELIMINAR,
    "RECURSO": RECURSO,
    "DEFINITIVA": DEFINITIVA,
}
ETAPA = "aaaaaaaa-0000-4000-8000-00000000e021"


def sete_eventos(sem=()):
    dados = {}
    indice = 0
    for numero, (tipo, descricao, inicio, fim) in enumerate(SETE):
        if numero in sem:
            continue
        dados.update(
            {
                f"evento-{indice}-id": EVENTO.format(numero),
                f"evento-{indice}-type": tipo,
                f"evento-{indice}-description": descricao,
                f"evento-{indice}-startAt": inicio,
                f"evento-{indice}-endAt": fim,
                f"evento-{indice}-order": str(indice + 1),
            }
        )
        indice += 1
    return dados


@pytest.fixture
def elaborando(client, seletor_ligado, edital):
    identificar(client, "ana.elaboradora", ["elaborador"])
    compor_rascunho(client, edital, perfis(), sete_eventos())
    edital.refresh_from_db()
    return edital


def verificacao(publica="1", escolhas=None, indice=0, **extras):
    """A Etapa `indice` como verificação PcD: decisória, restrita, com a escolha de cada papel.

    `escolhas` é `{papel: identidade | "novo" | ""}` ou `{papel: ("novo", início, fim)}`; por
    padrão, os quatro Eventos que o Cronograma já tem.
    """
    base = f"etapa-{indice}"
    dados = {
        f"{base}-name": "Verificação PcD",
        f"{base}-forma": "DECISORIA",
        f"{base}-rotuloFavoravel": "Confirmada",
        f"{base}-rotuloDesfavoravel": "Não confirmada",
        f"{base}-minimumScore": "",
        f"{base}-weight": "",
        f"{base}-classificatory": "",
        f"{base}-alcance": "RESTRITA",
        f"{base}-modalityCodes": ["PCD"],
        f"{base}-scheduleEventId": PROCEDIMENTO,
        f"{base}-publicaResultadoProprio": publica,
    }
    for papel, escolha in (ADOTADOS if escolhas is None else escolhas).items():
        if isinstance(escolha, tuple):
            escolha, inicio, fim = escolha
            dados[f"{base}-resultado-{papel}-inicio"] = inicio
            dados[f"{base}-resultado-{papel}-fim"] = fim
        dados[f"{base}-resultado-{papel}-evento"] = escolha
    return etapas_form(**{**dados, **extras})


def _marcados():
    return {
        evento.papel_no_resultado: evento
        for evento in EventoCronograma.objects.filter(etapa_do_resultado__isnull=False)
    }


def _verificacao():
    return EtapaAvaliacao.objects.get(name="Verificação PcD")


def _ordem():
    return list(EventoCronograma.objects.order_by("order").values_list("description", flat=True))


def _gravar(client, edital, dados):
    edital.refresh_from_db()
    return client.post(etapa(edital, "etapas"), dados)


# ---- a tela -------------------------------------------------------------------------------------


def test_a_opcao_mora_no_bloco_da_etapa_decisoria_restrita(client, elaborando):
    """FR-8700, D-004: a opção e os seletores ficam no bloco que a folha esconde fora do recorte."""
    _gravar(client, elaborando, verificacao(publica="0"))
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    bloco = corpo.split('<div class="campos dependentes so-decisoria so-restrita">')[1]

    assert "Publicações próprias da etapa" in bloco
    assert 'name="etapa-0-publicaResultadoProprio"' in bloco
    assert "so-resultado-proprio" in bloco
    for papel in PAPEIS:
        assert f'name="etapa-0-resultado-{papel}-evento"' in bloco
    folha = FOLHA.read_text(encoding="utf-8")
    assert (
        'fieldset.etapa:has(select[name$="-publicaResultadoProprio"] option[value="0"]:checked)'
        " .so-resultado-proprio" in folha
    )
    assert (
        '.papel-da-publicacao:has(select option[value="novo"]:not(:checked)) .so-novo-evento'
        in (folha)
    )


def test_o_cartao_segue_a_sequencia_dos_atos_com_o_recurso_em_grupo_proprio(client, elaborando):
    """FR-8718, D-011: convocação, preliminar, "Recursos administrativos" e definitiva, nessa ordem.

    A orientação sobre o fluxo de recursos fica dentro do grupo, e não se repete na revisão.
    """
    _gravar(client, elaborando, verificacao())
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()

    posicoes = [
        corpo.index(f'name="etapa-0-resultado-{papel}-evento"')
        for papel in ("CONVOCACAO", "PRELIMINAR")
    ]
    grupo = corpo.index("<legend>Recursos administrativos</legend>")
    recurso = corpo.index('name="etapa-0-resultado-RECURSO-evento"')
    definitiva = corpo.index('name="etapa-0-resultado-DEFINITIVA-evento"')
    assert posicoes[0] < posicoes[1] < grupo < recurso < definitiva
    orientacao = "são recebidos e julgados pelo fluxo de recursos do GPS"
    grupos = re.findall(r'<fieldset class="recursos-administrativos">.*?</fieldset>', corpo, re.S)
    # Uma por cartão, dentro do grupo do recurso — e só ali.
    assert corpo.count(orientacao) == len(grupos) == corpo.count('class="linha etapa"')
    assert all(orientacao in grupo for grupo in grupos)
    assert orientacao not in client.get(etapa(elaborando, "revisao")).content.decode()


def test_as_opcoes_vem_em_ordem_cronologica_sem_os_eventos_de_outra_funcao(client, elaborando):
    """FR-8711, D-016: sem o período de inscrições, a execução e o Evento cancelado."""
    EventoCronograma.objects.filter(pk=INSCRICOES).update(is_registration_period=True)
    EventoCronograma.objects.filter(pk=ANALISE).update(status=EventoCronograma.Status.CANCELADO)
    # A ordem manual põe a definitiva antes da preliminar; o seletor continua cronológico.
    EventoCronograma.objects.filter(pk=DEFINITIVA).update(order=99)
    _gravar(client, elaborando, verificacao(escolhas={}))
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()

    seletor = re.search(
        r'<select id="etapa-0-stageResult/PRELIMINAR".*?</select>', corpo, re.S
    ).group(0)
    oferecidos = re.findall(r'<option value="([^"]*)"', seletor)
    assert oferecidos == ["", CONVOCACAO, PRELIMINAR, RECURSO, DEFINITIVA, "novo"]
    assert "Recurso · 18/12/2026 08:00 a 19/12/2026 17:00 — Prazo de recurso" in seletor


# ---- adotar -------------------------------------------------------------------------------------


def test_adotar_os_quatro_nao_cria_evento_nenhum(client, elaborando):
    """SC-3026, o caso de referência: sete Eventos antes, sete depois, e as marcas nos adotados."""
    resposta = _gravar(client, elaborando, verificacao())

    assert resposta.status_code == 302, resposta.content
    assert EventoCronograma.objects.count() == 7
    assert {papel: str(evento.pk) for papel, evento in _marcados().items()} == ADOTADOS
    assert {evento.etapa_do_resultado_id for evento in _marcados().values()} == {_verificacao().id}
    # Nada do Evento adotado muda: a descrição é de quem o cadastrou.
    assert _marcados()["RECURSO"].description == "Prazo de recurso contra o resultado preliminar"


def test_a_data_mudada_no_cronograma_aparece_no_seletor(client, elaborando):
    """FR-8717: a data é a do Evento, e o cartão a lê de lá."""
    _gravar(client, elaborando, verificacao())
    edital = elaborando
    edital.refresh_from_db()
    client.post(
        etapa(edital, "cronograma"),
        {**sete_eventos(), "evento-3-startAt": "2026-12-17T16:30"},
    )

    corpo = client.get(etapa(edital, "etapas")).content.decode()
    seletor = re.search(
        r'<select id="etapa-0-stageResult/PRELIMINAR".*?</select>', corpo, re.S
    ).group(0)
    escolhida = re.search(r'<option value="[^"]+" selected>([^<]+)', seletor).group(1)
    assert escolhida.startswith("Resultado · 17/12/2026 16:30")
    assert _marcados()["PRELIMINAR"].pk == EventoCronograma.objects.get(pk=PRELIMINAR).pk


def test_gravar_outra_etapa_do_assistente_preserva_a_marca(client, elaborando):
    """D-002: `eventos_persistidos` reenvia a marca, e gravar os Perfis não a apaga."""
    _gravar(client, elaborando, verificacao())

    compor_rascunho(client, elaborando, perfis())

    assert set(_marcados()) == set(PAPEIS)
    assert _verificacao().publica_resultado_proprio is True


# ---- criar --------------------------------------------------------------------------------------


def test_novo_evento_nasce_marcado_e_na_posicao_da_data(client, elaborando):
    """FR-8719, D-014: o criado entra antes do primeiro que começa depois; os outros ficam."""
    compor_rascunho(client, elaborando, eventos=sete_eventos(sem=(6,)))
    escolhas = {**ADOTADOS, "DEFINITIVA": ("novo", "2026-12-19T18:00", "")}

    resposta = _gravar(client, elaborando, verificacao(escolhas=escolhas))

    assert resposta.status_code == 302, resposta.content
    assert EventoCronograma.objects.count() == 7
    criado = _marcados()["DEFINITIVA"]
    assert criado.description == "Resultado definitivo — Verificação PcD"
    assert criado.type == "Resultado definitivo"
    assert _ordem() == [
        "Período de inscrições",
        "Convocação para a verificação",
        "Procedimento de verificação",
        "Resultado preliminar da verificação",
        "Prazo de recurso contra o resultado preliminar",
        "Resultado definitivo — Verificação PcD",
        "Análise de recurso",
    ]


def test_criar_os_quatro_pelo_cartao(client, elaborando):
    """FR-8711: quem esqueceu os Eventos no Cronograma os cria pela Etapa."""
    compor_rascunho(client, elaborando, eventos=sete_eventos(sem=(1, 3, 4, 6)))
    escolhas = {
        "CONVOCACAO": ("novo", "2026-12-15T08:00", ""),
        "PRELIMINAR": ("novo", "2026-12-17T14:00", ""),
        "RECURSO": ("novo", "2026-12-18T08:00", "2026-12-19T17:00"),
        "DEFINITIVA": ("novo", "2026-12-21T17:00", ""),
    }

    resposta = _gravar(client, elaborando, verificacao(escolhas=escolhas))

    assert resposta.status_code == 302, resposta.content
    assert set(_marcados()) == set(PAPEIS)
    assert EventoCronograma.objects.count() == 7
    assert _ordem().index("Convocação para a verificação — Verificação PcD") < _ordem().index(
        "Procedimento de verificação"
    )
    assert sorted(EventoCronograma.objects.values_list("order", flat=True)) == list(range(1, 8))


def test_novo_evento_sem_inicio_e_recusado_ao_lado_do_papel(client, elaborando):
    """FR-8721: "Novo Evento" pede o início; a recusa volta com a escolha."""
    escolhas = {**ADOTADOS, "DEFINITIVA": ("novo", "", "")}

    resposta = _gravar(client, elaborando, verificacao(escolhas=escolhas))

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "Informe o início do novo Evento de «Resultado definitivo»" in corpo
    assert 'id="etapa-0-stageResult/DEFINITIVA-nota"' in corpo
    assert '<option value="novo" selected>' in corpo
    assert _marcados() == {}


# ---- desvincular, nunca excluir ----------------------------------------------------------------


def test_nao_desvincula_e_mantem_os_eventos(client, elaborando):
    """FR-8712, D-010, SC-3029: o Não retira as marcas; nenhum Evento sai do Cronograma."""
    _gravar(client, elaborando, verificacao())
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    assert "Ao gravar com Não, os 4 Eventos associados continuam no Cronograma" in corpo

    resposta = _gravar(client, elaborando, verificacao(publica="0"))

    assert resposta.status_code == 302, resposta.content
    assert _verificacao().publica_resultado_proprio is False
    assert _marcados() == {}
    assert EventoCronograma.objects.count() == 7
    aviso = client.get(resposta["Location"]).content.decode()
    assert "Estes Eventos deixaram de ser associados a uma Etapa e continuam" in aviso
    assert "Prazo de recurso contra o resultado preliminar" in aviso


def test_trocar_o_evento_de_um_papel_preserva_o_anterior(client, elaborando):
    """FR-8712, FR-8720: o anterior perde a marca, continua no Cronograma, e a tela o nomeia.

    É também a regularização de um rascunho duplicado: o Evento que o GPS criou antes da revisão
    sai do papel, e o cadastrado à mão entra.
    """
    escolhas = {**ADOTADOS, "DEFINITIVA": ("novo", "2026-12-21T17:00", "")}
    _gravar(client, elaborando, verificacao(escolhas=escolhas))
    duplicado = _marcados()["DEFINITIVA"]

    resposta = _gravar(client, elaborando, verificacao())

    assert resposta.status_code == 302, resposta.content
    assert str(_marcados()["DEFINITIVA"].pk) == DEFINITIVA
    duplicado.refresh_from_db()
    assert duplicado.etapa_do_resultado_id is None
    assert EventoCronograma.objects.count() == 8
    assert (
        "Resultado definitivo — Verificação PcD"
        in client.get(resposta["Location"]).content.decode()
    )


def test_remover_a_etapa_desvincula_e_mantem_os_eventos(client, elaborando):
    """FR-8712, SC-3029: a Etapa sai; os Eventos ficam, sem marca."""
    _gravar(client, elaborando, verificacao())

    resposta = _gravar(
        client, elaborando, {k: v for k, v in etapas_form().items() if "-0-" not in k}
    )

    assert resposta.status_code == 302, resposta.content
    assert _marcados() == {}
    assert EventoCronograma.objects.count() == 7


def test_o_sim_fora_do_recorte_e_descartado_e_desvincula(client, elaborando):
    """D-004: a Etapa que alcança todas as inscrições não grava Sim nem guarda marca."""
    _gravar(client, elaborando, verificacao())

    resposta = _gravar(client, elaborando, verificacao(**{"etapa-0-alcance": "TODAS"}))

    assert resposta.status_code == 302, resposta.content
    assert _verificacao().publica_resultado_proprio is False
    assert _marcados() == {}
    assert EventoCronograma.objects.count() == 7


def test_o_cronograma_nao_remove_o_evento_associado(client, elaborando):
    """FR-8712, D-010: sem lixeira no cartão, e o POST que o omite é recusado com o caminho."""
    _gravar(client, elaborando, verificacao())
    corpo = client.get(etapa(elaborando, "cronograma")).content.decode()
    cartoes = re.findall(r'<fieldset class="linha evento.*?</fieldset>', corpo, flags=re.S)
    associados = [cartao for cartao in cartoes if "da Etapa Verificação PcD" in cartao]
    assert len(associados) == 4
    assert all("Remover este Evento" not in cartao for cartao in associados)

    elaborando.refresh_from_db()
    resposta = client.post(etapa(elaborando, "cronograma"), sete_eventos(sem=(4,)))

    assert resposta.status_code == 200
    assert "é o período de recurso de uma Etapa" in resposta.content.decode()
    assert "não pode ser removido daqui" in resposta.content.decode()
    assert EventoCronograma.objects.count() == 7
    assert set(_marcados()) == set(PAPEIS)


# ---- o rascunho incompleto, e o que se recusa ---------------------------------------------------


def test_o_papel_sem_evento_grava_e_avisa_ao_lado_do_seletor(client, elaborando):
    """FR-8717, D-015: o rascunho grava; o cartão avisa; "Salvar e editar o cronograma" leva lá."""
    escolhas = {**ADOTADOS, "RECURSO": ""}

    resposta = _gravar(
        client, elaborando, {**verificacao(escolhas=escolhas), "destino": "cronograma"}
    )

    assert resposta.status_code == 302, resposta.content
    assert "/compor/cronograma" in resposta["Location"]
    assert _verificacao().publica_resultado_proprio is True
    assert set(_marcados()) == {"CONVOCACAO", "PRELIMINAR", "DEFINITIVA"}
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    nota = re.search(r'id="etapa-0-stageResult/RECURSO-nota">([^<]+)', corpo).group(1)
    assert "Escolha o Evento de «Período de recurso» da Etapa Verificação PcD" in nota
    assert 'aria-describedby="etapa-0-stageResult/RECURSO-nota"' in corpo


def test_a_ordem_fora_do_lugar_e_aviso_que_nomeia_o_par(client, elaborando):
    """FR-8717: o rascunho grava; o aviso diz qual período está fora de ordem."""
    escolhas = {**ADOTADOS, "PRELIMINAR": CONVOCACAO, "CONVOCACAO": PRELIMINAR}

    resposta = _gravar(client, elaborando, verificacao(escolhas=escolhas))

    assert resposta.status_code == 302, resposta.content
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    nota = re.search(r'id="nota-resultado-proprio-0">([^<]+)', corpo).group(1)
    assert "precisam seguir esta ordem" in nota
    assert "A execução da Etapa (16/12/2026 13:40) está antes da convocação (17/12/2026 14:00)" in (
        nota
    )


def test_o_mesmo_evento_em_dois_papeis_e_recusado(client, elaborando):
    """FR-8721, edge case: um Evento cumpre um papel só."""
    escolhas = {**ADOTADOS, "DEFINITIVA": PRELIMINAR}

    resposta = _gravar(client, elaborando, verificacao(escolhas=escolhas))

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "já foi escolhido para «Resultado preliminar»" in corpo
    assert 'id="etapa-0-stageResult/DEFINITIVA-nota"' in corpo
    assert _marcados() == {}


@pytest.mark.parametrize(
    ("escolha", "trecho"),
    [
        ("cccccccc-0000-4000-8000-000000000000", "não está no Cronograma deste Edital"),
        (INSCRICOES, "O período de inscrições não pode ser"),
        (PROCEDIMENTO, "é a execução da Etapa Verificação PcD"),
    ],
)
def test_o_post_forjado_e_recusado_no_servidor(client, elaborando, escolha, trecho):
    """FR-8711, FR-8721, D-016: o seletor não é fronteira — o servidor confere a escolha."""
    EventoCronograma.objects.filter(pk=INSCRICOES).update(is_registration_period=True)

    resposta = _gravar(
        client, elaborando, verificacao(escolhas={**ADOTADOS, "CONVOCACAO": escolha})
    )

    assert resposta.status_code == 200
    assert trecho in resposta.content.decode()
    assert _marcados() == {}


# ---- renomear, acrescentar, duas Etapas ---------------------------------------------------------


def test_renomear_a_etapa_renomeia_so_a_descricao_composta_pelo_gps(client, elaborando):
    """A descrição do Evento criado acompanha o nome; a do adotado é de quem o cadastrou."""
    escolhas = {**ADOTADOS, "DEFINITIVA": ("novo", "2026-12-21T17:00", "")}
    _gravar(client, elaborando, verificacao(escolhas=escolhas))
    criado = _marcados()["DEFINITIVA"]

    _gravar(
        client,
        elaborando,
        verificacao(
            escolhas={**ADOTADOS, "DEFINITIVA": str(criado.pk)},
            **{"etapa-0-name": "Banca PcD"},
        ),
    )

    marcados = _marcados()
    assert marcados["DEFINITIVA"].description == "Resultado definitivo — Banca PcD"
    assert marcados["RECURSO"].description == "Prazo de recurso contra o resultado preliminar"


def test_a_etapa_acrescentada_ja_traz_os_seletores(client, elaborando):
    """D-009: o cartão novo, vindo do fragmento, tem o seletor de cada papel."""
    corpo = client.get(reverse("interface:fragmento-etapa", args=[elaborando.id])).content.decode()

    for papel in PAPEIS:
        assert re.search(rf'name="etapa-[^"]+-resultado-{papel}-evento"', corpo), papel
    assert CONVOCACAO in corpo


def test_o_evento_da_etapa_nao_oferece_os_eventos_associados(client, elaborando):
    """D-016: o Evento associado a um papel não é oferecido como execução de Etapa."""
    _gravar(client, elaborando, verificacao())
    associados = {str(evento.pk) for evento in _marcados().values()}

    for corpo in (
        client.get(etapa(elaborando, "etapas")).content.decode(),
        client.get(reverse("interface:fragmento-etapa", args=[elaborando.id])).content.decode(),
    ):
        seletor = re.search(r'<select id="etapa-[^"]+-scheduleEventId".*?</select>', corpo, re.S)
        oferecidos = set(re.findall(r'<option value="([^"]+)"', seletor.group(0)))
        assert PROCEDIMENTO in oferecidos
        assert not oferecidos & associados


def test_duas_etapas_restritas_na_mesma_modalidade_associam_os_proprios(client, elaborando):
    """D-012: análise documental seguida de entrevista é legítima; um Evento, uma Etapa."""
    segunda = {
        "CONVOCACAO": ("novo", "2026-12-22T08:00", ""),
        "PRELIMINAR": ("novo", "2026-12-23T08:00", ""),
        "RECURSO": ("novo", "2026-12-24T08:00", "2026-12-26T17:00"),
        "DEFINITIVA": ("novo", "2026-12-28T08:00", ""),
    }
    dados = {
        **verificacao(),
        **verificacao(
            indice=1,
            escolhas=segunda,
            **{
                "etapa-1-name": "Entrevista PcD",
                "etapa-1-order": "2",
                "etapa-1-scheduleEventId": ANALISE,
            },
        ),
    }
    dados = {**dados, **{k: v for k, v in verificacao().items() if k.startswith("etapa-0-")}}

    resposta = _gravar(client, elaborando, dados)

    assert resposta.status_code == 302, resposta.content
    assert EventoCronograma.objects.filter(etapa_do_resultado__isnull=False).count() == 8
    corpo = client.get(etapa(elaborando, "etapas")).content.decode()
    seletor = re.search(
        r'<select id="etapa-1-stageResult/CONVOCACAO".*?</select>', corpo, re.S
    ).group(0)
    assert CONVOCACAO not in seletor
    assert "são recebidos e julgados pelo fluxo de recursos" in corpo


def test_o_evento_cancelado_e_recusado_no_servidor(client, elaborando):
    """D-016: o cancelado sai das opções, e o POST que o traz é recusado ao lado do seletor."""
    EventoCronograma.objects.filter(pk=ANALISE).update(status=EventoCronograma.Status.CANCELADO)

    resposta = _gravar(
        client, elaborando, verificacao(escolhas={**ADOTADOS, "DEFINITIVA": ANALISE})
    )

    corpo = resposta.content.decode()
    assert resposta.status_code == 200
    assert "está cancelado e não pode ser o resultado definitivo" in corpo
    assert 'id="etapa-0-stageResult/DEFINITIVA-nota"' in corpo
    assert _marcados() == {}


def test_a_recusa_reexibida_nao_traz_o_aviso_do_gravado(client, elaborando):
    """O aviso é do conteúdo gravado; sobre o formulário recusado, ele contradiria a escolha."""
    _gravar(client, elaborando, verificacao(escolhas={**ADOTADOS, "DEFINITIVA": ""}))
    assert "Escolha o Evento de «Resultado definitivo»" in (
        client.get(etapa(elaborando, "etapas")).content.decode()
    )

    resposta = _gravar(
        client,
        elaborando,
        verificacao(escolhas={**ADOTADOS, "DEFINITIVA": ("novo", "", "")}),
    )

    corpo = resposta.content.decode()
    assert "Informe o início do novo Evento de «Resultado definitivo»" in corpo
    assert "Escolha o Evento de «Resultado definitivo»" not in corpo
