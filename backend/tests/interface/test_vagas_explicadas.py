"""A ocupação que se explica (277): a conta que fecha, o motivo da vaga aberta e o próximo passo.

Os números são os que o registro já tinha; o que se prova aqui é que a tela os junta sem inventar
nenhum, diz de onde vêm e não confunde zero, falta de definição e espera.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.application.selectors import leitura_do_recorte
from processo_seletivo.ocupacao.domain import nomes
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.edital import PROFILE_ID
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401 — fixture
    ETAPAS,
    MARCO,
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar
from tests.interface.test_acrescimo import conferir as conferir_o_acrescimo
from tests.interface.test_acrescimo import confirmar as confirmar_o_acrescimo
from tests.interface.test_acrescimo import reserva  # noqa: F401 — fixture
from tests.interface.test_orientacao_p0 import cotas_com_pcd_vazia  # noqa: F401 — fixture

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("seletor_ligado"),
]

ETAPAS_DO_CASO = [_de_nota("P", 1), _de_nota("G", 2)]
#: As três cotistas com as maiores notas: as duas primeiras estão também na ampla.
COTISTAS_NA_FRENTE = ("75", "80", "85", "90", "95")
SOMAM = ("ocupadas", "a_ocupar", "nao_preenchidas", "a_contar", "indefinidas", "sem_concorrente")


def abrir(client, edital, marco=MARCO, papel="gestor"):
    identificar(client, {"gestor": "carlos", "auditor": "ana"}[papel], [papel])
    resposta = client.get(reverse("interface:ocupacao", args=[edital.id, marco]))
    assert resposta.status_code == 200
    vagas = resposta.context["vagas"]
    # **A conta fecha em toda tela que estes casos abrem** (FR-18201, SC-11200): no que se calcula
    # e no que se lê, porque a coluna que não aparece engana do mesmo jeito.
    for conta in [*vagas["linhas"], vagas["totais"]]:
        esperada = sum(conta[c] or 0 for c in SOMAM) - conta["a_menos"]
        assert conta["vagas"] is None or conta["vagas"] == esperada, conta
    for celulas in _a_tabela(resposta.content.decode()):
        if "Sem definição" in celulas.values() or "Não se aplica" in celulas.values():
            continue
        ditas = [_numero(dito) for nome, dito in celulas.items() if nome != "Vagas"]
        assert _numero(celulas["Vagas"]) == sum(ditas), celulas
    return resposta, vagas


def _a_tabela(corpo):
    """`[{coluna: o que está escrito}]`, sem a conta que vai embaixo do número."""
    corpo = re.sub(r'<span class="conta-das-vagas">.*?</span>', "", corpo, flags=re.S)
    for linha in re.findall(r'<tr role="row"[^>]*>\s*<th scope="row".*?</tr>', corpo, re.S):
        celulas = re.findall(r'data-coluna="([^"]+)">(.*?)</td>', linha, re.S)
        yield {nome: re.sub(r"<[^>]+>", "", dito).strip() for nome, dito in celulas}


def _numero(dito):
    return -int(dito.split()[0]) if dito.endswith("a menos") else int(dito)


def texto(resposta):
    corpo = re.sub(r"<(script|style).*?</\1>", " ", resposta.content.decode(), flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", corpo)).replace(" .", ".")


def _classificado(montar, **campos):  # noqa: F811
    certame = montar(
        [dict(etapa) for etapa in ETAPAS_DO_CASO],
        alimenta="G",
        **{"alvo": 2, "reversao": nomes.REVERSAO_POR_ESGOTAMENTO, **campos},
    )
    certame.ordenar(None, PPI)
    certame.cortar(None, PPI)
    return certame


# --- A espera -------------------------------------------------------------------------------------


def test_com_resultado_pendente_diz_quantas_pessoas_e_leva_a_avaliacao(client, montar):  # noqa: F811
    """FR-18206, FR-18208: duas pessoas, quatro participações, e nenhuma ocupação inventada."""
    certame = _classificado(montar, notas=COTISTAS_NA_FRENTE)

    resposta, vagas = abrir(client, certame.edital)

    lido = texto(resposta)
    assert vagas["frase"] == "Ainda não se sabe quem ocupa as 2 vagas."
    assert "2 pessoas que avançaram ainda não têm resultado em G." in lido
    assert "As listas somam mais porque quem concorre pela reserva está também na ampla" in lido
    assert [linha["espera"] for linha in vagas["linhas"]] == ["2 pessoas sem resultado"] * 2
    assert [linha["ocupadas"] for linha in vagas["linhas"]] == [None, None]
    assert vagas["acao"].rotulo == "Abrir a Etapa G"
    assert vagas["acao"].url == reverse(
        "interface:distribuicao", args=[certame.edital.id, ETAPAS["G"]]
    )
    assert "Definir mesmo assim" in lido, "o comando aceita, e a ação continua disponível"


def test_sem_repeticao_entre_as_listas_a_explicacao_nao_aparece(client, montar):  # noqa: F811
    certame = _classificado(montar)

    resposta, vagas = abrir(client, certame.edital)

    assert vagas["complemento"] == [
        "4 pessoas que avançaram ainda não têm resultado em G.",
    ]
    assert "As listas somam mais" not in texto(resposta)


def test_onde_o_comando_recusaria_definir_antes_nao_se_oferece(client, montar):  # noqa: F811
    """FR-18209: com a ampla já definida, resta a reserva, que cederia a vaga e é recusada."""
    certame = _classificado(montar, reversao=nomes.REVERSAO_POR_SALDO)
    certame.apurar(None)

    resposta, vagas = abrir(client, certame.edital)

    lido = texto(resposta)
    assert not vagas["mesmo_assim"] and "Definir mesmo assim" not in lido
    assert "Ainda não é possível definir quem ocupa cada vaga desta lista." in lido


# --- Os motivos -----------------------------------------------------------------------------------


def test_a_vaga_aberta_diz_quem_nao_foi_habilitado_e_quem_esta_na_fila(client, montar):  # noqa: F811
    """FR-18204, SC-11201: os suplentes são os da fila da convocação, e não uma conta à parte."""
    certame = _classificado(montar)
    primeira, segunda = certame.ampla
    certame.avaliar("G", {primeira: "40", segunda: "90", **dict.fromkeys(certame.ppi[:2], "90")})
    certame.apurar(None)
    certame.apurar(PPI)

    resposta, vagas = abrir(client, certame.edital)

    ampla, reserva_ = vagas["linhas"]
    assert (ampla["vagas"], ampla["ocupadas"], ampla["a_ocupar"]) == (1, 0, 1)
    assert ampla["motivos"] == [
        "1 pessoa não foi habilitada em G.",
        "Há 1 suplente habilitado na fila.",
    ]
    assert reserva_["motivos"] == ["Completa."]
    assert vagas["frase"] == "1 de 2 vagas tem ocupante. Falta 1."
    fila = leitura_do_recorte(
        edital=certame.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    # Ninguém ocupa na ampla: a fila inteira é de suplentes.
    assert len(fila["fila"]) == ampla["suplentes"] == 1
    assert "este Edital não admite chamar mais pessoas" not in texto(resposta)


def test_a_cotista_que_ocupa_pela_ampla_explica_a_vaga_da_reserva(client, montar):  # noqa: F811
    certame = _classificado(montar, notas=COTISTAS_NA_FRENTE)
    certame.avaliar("G", {certame.ppi[2]: "90", certame.ppi[1]: "40"})
    certame.apurar(None)
    certame.apurar(PPI)

    _, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][0]["motivos"] == ["Completa."]
    assert vagas["linhas"][1]["motivos"] == [
        "1 pessoa não foi habilitada em G.",
        "1 pessoa da lista já ocupa vaga da ampla concorrência.",
        "Não há suplente habilitado na fila.",
    ]


def test_no_sorteio_a_desistencia_registrada_e_dita(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """A causa vem do desfecho gravado; e a mesma tela serve à lista sorteada."""
    from tests.fixtures.sorteio import MARCO as MARCO_DO_SORTEIO

    certame = ocupacao_da_tela.pela_desistencia(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        "vagas-277",
        reversao=nomes.REVERSAO_POR_ESGOTAMENTO,
    )

    resposta, vagas = abrir(client, certame["edital"], MARCO_DO_SORTEIO)

    reserva_ = next(linha for linha in vagas["linhas"] if "PPI" in linha["rotulo"])
    assert "1 pessoa desistiu." in reserva_["motivos"]
    assert "Há 0" not in texto(resposta)


def test_recurso_sem_resposta_aparece_na_lista_de_quem_recorreu(client, montar, monkeypatch):  # noqa: F811
    """FR-18207: na reservada dela, e na ampla, onde todo mundo concorre."""
    from processo_seletivo.recursos.application import selectors

    certame = _classificado(montar)
    monkeypatch.setattr(selectors, "inscricoes_sem_resposta", lambda edital: {certame.ppi[0].id})

    _, vagas = abrir(client, certame.edital)

    frase = "1 inscrição tem recurso ou reavaliação sem resposta."
    assert [frase in linha["motivos"] for linha in vagas["linhas"]] == [True, True]


# --- A conta --------------------------------------------------------------------------------------


def test_a_vaga_que_passou_e_nao_foi_contada_tem_lugar_proprio(client, montar):  # noqa: F811
    """FR-18201, D-002: 2 vagas no Edital, uma já ocupada e outra à espera de atualização."""
    certame = _classificado(montar, reversao=nomes.REVERSAO_POR_SALDO)
    certame.avaliar(
        "G", {**dict.fromkeys(certame.ampla, "90"), **dict.fromkeys(certame.ppi[:2], "40")}
    )
    certame.apurar(None)
    certame.apurar(PPI)

    resposta, vagas = abrir(client, certame.edital)

    ampla, reserva_ = vagas["linhas"]
    assert vagas["totais"]["vagas"] == 2 and vagas["totais"]["a_contar"] == 1
    assert (ampla["vagas"], ampla["ocupadas"], ampla["a_contar"]) == (2, 1, 1)
    assert ampla["conta"] == "1 do Edital, mais 1 recebida"
    assert ampla["motivos"] == ["Recebeu 1 vaga de uma lista reservada depois da definição."]
    assert reserva_["conta"] == "1 do Edital, menos 1 passada à ampla concorrência"
    assert reserva_["motivos"] == ["Não há vaga nesta lista."]
    lido = texto(resposta)
    assert "A ocupação da ampla concorrência precisa ser atualizada." in lido
    assert "A ampla concorrência recebeu 1 vaga de uma lista reservada" in lido
    assert "Atualize a ocupação para saber quem pode preenchê-la." in lido
    assert "Aguardando atualização" in lido
    conferencia = reverse("interface:emitir-apuracao", args=[certame.edital.id, MARCO])
    assert vagas["acao"] == (
        "Atualizar quem ocupa cada vaga da ampla concorrência",
        conferencia,
        False,
        "",
    )
    assert '<div id="lista-1" class="acoes-da-lista">' in resposta.content.decode()


def test_definida_so_numa_lista_o_total_separa_as_outras(client, montar):  # noqa: F811
    certame = _classificado(montar)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    certame.apurar(None)

    resposta, vagas = abrir(client, certame.edital)

    assert vagas["totais"]["ocupadas"] == 1 and vagas["totais"]["indefinidas"] == 1
    assert vagas["frase"].startswith("Falta definir quem ocupa as vagas de: Pretos, pardos")
    assert vagas["linhas"][1]["motivos"] == ["Pronta para definir."]
    assert vagas["acao"].gesto and vagas["acao"].rotulo == "Conferir e definir quem ocupa cada vaga"
    lido = texto(resposta)
    assert "1 Sem definição" in lido and "1 Com ocupante" in lido


def test_a_conferencia_que_a_acao_abre_nao_grava(client, montar):  # noqa: F811
    from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao

    certame = _classificado(montar)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    resposta, vagas = abrir(client, certame.edital)
    destino = reverse("interface:gesto-do-marco", args=[certame.edital.id, MARCO, "apurar"])
    assert vagas["acao"].gesto and f'action="{destino}"' in resposta.content.decode()

    conferencia = client.post(destino, {})

    assert conferencia.status_code == 200 and "Serão definidas (2)" in texto(conferencia)
    assert not ApuracaoDeOcupacao.objects.exists()


def test_a_vaga_acrescida_entra_na_conta_e_a_lista_unica_dispensa_a_tabela(client, reserva):  # noqa: F811
    from tests.fixtures.corte import MARCO as MARCO_DO_CORTE

    edital, _ = reserva
    identificar(client, "carlos", ["gestor"])
    pagina = conferir_o_acrescimo(client, edital).content.decode()
    confirmar_o_acrescimo(client, edital, pagina)

    resposta, vagas = abrir(client, edital, MARCO_DO_CORTE)

    assert vagas["uma_so"] and "<table" not in resposta.content.decode()
    (linha,) = vagas["linhas"]
    assert linha["vagas"] == 1 and linha["conta"] == "0 do Edital, mais 1 acrescida depois"
    assert "0 do Edital, mais 1 acrescida depois" in texto(resposta)


def test_a_lista_em_que_ninguem_concorre_nao_tem_zero(client, cotas_com_pcd_vazia):  # noqa: F811
    certame = cotas_com_pcd_vazia

    resposta, vagas = abrir(client, certame["edital"], certame["marco"])

    vazia = next(linha for linha in vagas["linhas"] if linha["ninguem_concorre"])
    assert vazia["ocupadas"] is None and vazia["motivos"] == ["Ninguém concorre por esta lista."]
    assert '<span class="nenhuma">Não se aplica</span>' in resposta.content.decode()


# --- O próximo passo ------------------------------------------------------------------------------


def test_depois_de_definir_o_proximo_passo_e_o_da_classificacao(client, montar):  # noqa: F811
    """D-005: a mesma derivação do Centro e da condução, e não uma segunda opinião."""
    certame = _classificado(montar)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    certame.apurar(None)
    certame.apurar(PPI)

    _, vagas = abrir(client, certame.edital)
    agora = client.get(reverse("interface:marco", args=[certame.edital.id, MARCO])).context["agora"]

    assert vagas["frase"] == "Todas as vagas têm ocupante."
    esperada = agora.acao.titulo if agora.acao is not None else agora.proximo.nome
    assert (vagas["acao"].rotulo, vagas["acao"].antes) == (esperada, "Próximo passo:")


def test_quem_so_consulta_le_tudo_e_nao_recebe_acao(client, montar):  # noqa: F811
    certame = _classificado(montar)

    resposta, vagas = abrir(client, certame.edital, papel="auditor")

    lido = texto(resposta)
    assert vagas["acao"] is None and not vagas["mesmo_assim"]
    assert "4 pessoas que avançaram ainda não têm resultado em G." in lido
    assert "Peça a alguém com a permissão de gerir a comissão" in lido
    assert '<button type="submit"' not in resposta.content.decode().split("<main", 1)[1]


def test_sem_a_orientacao_a_tela_mostra_os_numeros_e_as_acoes(client, montar, monkeypatch):  # noqa: F811
    from processo_seletivo.interface import views

    monkeypatch.setattr(views, "_agora_na_classificacao", lambda *a, **k: None)
    certame = _classificado(montar)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    certame.apurar(None)

    resposta, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][0]["ocupadas"] == 1 and vagas["acao"] is None
    assert "Conferir e definir quem ocupa cada vaga desta lista</a>" in resposta.content.decode()


def test_cada_ato_e_lido_uma_vez_por_abertura(client, montar, django_assert_max_num_queries):  # noqa: F811
    """SC-11203: a orientação, as listas e a prévia perguntam o mesmo. Sem a memória da página,
    estas duas listas faziam perto de 400 consultas."""
    certame = _classificado(montar)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    certame.apurar(None)
    certame.apurar(PPI)
    identificar(client, "carlos", ["gestor"])

    with django_assert_max_num_queries(300):
        client.get(reverse("interface:ocupacao", args=[certame.edital.id, MARCO]))
