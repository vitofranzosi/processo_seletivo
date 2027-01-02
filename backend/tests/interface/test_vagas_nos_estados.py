"""A ocupação que se explica, nos estados menos comuns (277): os achados da revisão independente.

Em cada um a tela dizia algo falso, calava o motivo ou mandava fazer o que o comando recusa.
"""

import pytest

from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from processo_seletivo.ocupacao.domain import nomes
from tests.fixtures import marco_intermediario as m900
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.convocacao import convocar
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.publicacao import retify
from tests.integration.convocacao.test_suplencia import responder
from tests.integration.ocupacao.test_atos_antes_da_hora import empatadas  # noqa: F401 — fixture
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401 — fixture
    MARCO,
    PPI,
    _de_nota,
    montar,
)
from tests.interface.conftest import identificar
from tests.interface.test_acrescimo import reserva  # noqa: F401 — fixture
from tests.interface.test_vagas_explicadas import COTISTAS_NA_FRENTE, abrir, texto

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db(transaction=True),
    pytest.mark.usefixtures("seletor_ligado"),
]


@pytest.fixture
def classificado(montar):  # noqa: F811
    def _classificado(*, cortar=True, **campos):
        certame = montar(
            [_de_nota("P", 1), _de_nota("G", 2)],
            alimenta="G",
            **{"reversao": nomes.REVERSAO_POR_ESGOTAMENTO, **campos},
        )
        certame.ordenar(None, PPI)
        if cortar:
            certame.cortar(None, PPI)
        return certame

    return _classificado


def definir(certame, *listas, motivo=""):
    for lista in listas:
        certame._ato(emitir_apuracao, **certame._recorte(lista), motivo=motivo)


def chamar(certame, inscricao, lista, chave, **campos):
    return convocar(
        certame.edital,
        certame.gestor,
        inscricao,
        lista_id=lista,
        idempotency_key=chave,
        **campos,
    )


def desfecho(certame, chamada, especie, chave):
    return responder({"processo": certame.processo}, certame.gestor, chamada["id"], especie, chave)


# --- A conta --------------------------------------------------------------------------------------


def _o_quadro_passa_a(api_client, edital, ampla, ppi):
    linhas = ((f"{PPI[:-4]}9001", ampla), (f"{PPI[:-4]}9002", ppi))
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/profiles/id={PROFILE_ID}/vacancyTable/id={linha}"
                "/immediateVacancies",
                "operation": "REPLACE",
                "newValue": quantas,
            }
            for linha, quantas in linhas
        ]
        + [
            {
                "targetPath": f"/profiles/id={PROFILE_ID}/immediateVacancies",
                "operation": "REPLACE",
                "newValue": ampla + ppi,
            }
        ],
        suffix=f"quadro-{ampla}-{ppi}",
    )


def test_a_vaga_remanejada_por_retificacao_fecha_nas_duas_listas(client, classificado, api_client):
    """Uma lista ganha e outra perde: o total dava zero, e a coluna sumia das duas."""
    certame = classificado(vagas_da_ppi=2, alvo=3)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi], "90"))
    definir(certame, None, PPI)
    _o_quadro_passa_a(api_client, certame.edital, 2, 1)

    resposta, vagas = abrir(client, certame.edital)

    assert [(linha["a_contar"], linha["a_menos"]) for linha in vagas["linhas"]] == [(1, 0), (0, 1)]
    lido = texto(resposta)
    assert "1 a menos" in lido and "1 A menos desde a definição" in lido and "-1" not in lido


# --- Quem ocupa a ampla ---------------------------------------------------------------------------


def test_a_cotista_eliminada_nao_ocupa_a_ampla(client, classificado):
    """Ela conta na ampla, por regra, e não a ocupa: a causa da vaga é o resultado dela."""
    certame = classificado(notas=COTISTAS_NA_FRENTE)
    certame.avaliar("G", {certame.ppi[2]: "40", certame.ppi[1]: "90"})
    definir(certame, None, PPI)

    _, vagas = abrir(client, certame.edital)

    ampla, da_reserva = vagas["linhas"]
    assert ampla["ocupadas"] == 0
    assert not any("já ocupa" in motivo for motivo in da_reserva["motivos"])


def test_sem_a_ampla_definida_ninguem_ja_ocupa_por_ela(client, classificado):
    """E a linha não fica muda quando toda a faixa da reserva conta na ampla."""
    certame = classificado(notas=COTISTAS_NA_FRENTE, vagas_da_ampla=2)
    certame.avaliar("G", dict.fromkeys(certame.ppi[1:], "90"))
    definir(certame, PPI)

    _, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][1]["a_ocupar"] == 1
    assert vagas["linhas"][1]["motivos"] == [
        "2 pessoas da lista contam na ampla concorrência, que não está definida em dia.",
        "Não há suplente habilitado na fila.",
    ]


def test_toda_a_faixa_da_reserva_na_ampla_e_o_motivo(client, classificado):
    certame = classificado(notas=COTISTAS_NA_FRENTE, vagas_da_ampla=2)
    certame.avaliar("G", dict.fromkeys(certame.ppi[1:], "90"))
    definir(certame, None, PPI)

    _, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][1]["motivos"] == [
        "2 pessoas da lista já ocupam vaga da ampla concorrência.",
        "Não há suplente habilitado na fila.",
    ]


# --- Sem vaga, e sem quem concorra ----------------------------------------------------------------


@pytest.mark.parametrize("definida", [False, True])
def test_o_cadastro_de_reserva_nao_diz_que_ninguem_concorre(client, reserva, gestor, definida):  # noqa: F811
    from tests.fixtures.convocacao import apurar
    from tests.fixtures.corte import MARCO as MARCO_DO_CORTE

    edital, _ = reserva
    if definida:
        apurar(edital, gestor)

    _, vagas = abrir(client, edital, MARCO_DO_CORTE)

    assert vagas["frase"] == "Esta classificação não tem vagas."
    assert vagas["complemento"][0] == "Quem for classificado fica no cadastro de reserva."


def test_a_vaga_declarada_nao_preenchida_nao_completa_a_lista(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, monkeypatch
):
    from tests.fixtures.sorteio import MARCO as MARCO_DO_SORTEIO
    from tests.interface.test_destinacao_na_ocupacao import TestODesfazimentoPelaTela as Declara

    ocupacao_da_tela.encerrar_o_prazo(monkeypatch)
    certame = ocupacao_da_tela.silente(gestor, api_client, manager_headers, process_payload)
    identificar(client, "carlos", ["gestor"])
    Declara().declarar(client, certame)

    resposta, vagas = abrir(client, certame["edital"], MARCO_DO_SORTEIO)

    da_reserva = next(linha for linha in vagas["linhas"] if "PPI" in linha["rotulo"])
    assert (da_reserva["ocupadas"], da_reserva["nao_preenchidas"]) == (0, 1)
    assert da_reserva["motivos"] == ["1 vaga declarada não preenchida."]
    assert "1 Declaradas não preenchidas" in texto(resposta)


# --- Definida cedo demais -------------------------------------------------------------------------


def test_definida_antes_dos_resultados_a_acao_continua_a_ser_avaliar(client, classificado):
    certame = classificado()
    definir(certame, None, PPI)

    _, vagas = abrir(client, certame.edital)

    assert vagas["frase"] == "0 de 2 vagas têm ocupante. Faltam 2."
    assert vagas["complemento"][0] == "4 pessoas que avançaram ainda não têm resultado em G."
    assert vagas["acao"].rotulo == "Abrir a Etapa G"
    assert "1 pessoa sem resultado em G." in vagas["linhas"][0]["motivos"]


def test_os_resultados_que_saem_depois_pedem_atualizacao(client, classificado):
    """Eles não desatualizam a definição, e a tela dizia "0 de 2" com os dois habilitados."""
    certame = classificado()
    definir(certame, None, PPI)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))

    resposta, vagas = abrir(client, certame.edital)

    assert vagas["frase"].startswith("A ocupação precisa ser atualizada em: Ampla concorrência")
    for linha in vagas["linhas"]:
        assert linha["atualizar"] and linha["suplentes"] == 0
        assert linha["motivos"] == [
            "A conta mudou depois da definição, por um resultado ou por outra lista."
        ]
    assert vagas["acao"].url.endswith("/ocupacao/apurar")
    assert resposta.content.decode().count("Conferir e atualizar quem ocupa cada vaga</a>") == 2
    definir(certame, None, PPI, motivo="Resultados novos")
    assert abrir(client, certame.edital)[1]["frase"] == "Todas as vagas têm ocupante."


def test_onde_atualizar_passaria_vaga_a_tela_informa_e_nao_empurra(client, classificado):
    """Com a vaga recebida, a ampla alcança mais uma cotista, e a reserva dela teria outra conta.

    Enquanto a ampla não é atualizada, vale o registro da reserva. Depois, a linha diz o que mudou e
    o que atualizar faria: a passagem não se desfaz, e a tela não pode mandar fazê-la.
    """
    certame = classificado(
        notas=("95", "70", "90", "85", "80"),
        reversao=nomes.REVERSAO_POR_SALDO,
        vagas_da_ppi=3,
        alvo=4,
    )
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], *certame.ppi[:2]], "90"))
    certame.avaliar("G", {certame.ppi[2]: "40"})
    definir(certame, None, PPI)

    _, antes = abrir(client, certame.edital)
    assert antes["frase"] == "A ocupação da ampla concorrência precisa ser atualizada."
    assert antes["linhas"][1]["motivos"] == ["Completa."]

    definir(certame, None, motivo="Vaga recebida")
    _, depois = abrir(client, certame.edital)
    da_reserva = depois["linhas"][1]
    assert da_reserva["motivos"] == [
        "A conta mudou depois da definição, por um resultado ou por outra lista.",
        "Ao atualizar, 1 vaga passaria à ampla concorrência, e isso não se desfaz.",
    ]
    assert not da_reserva["atualizar"] and not da_reserva["aberta"]
    assert depois["acao"] is None or "/ocupacao/apurar" not in depois["acao"].url


def test_a_desatualizada_que_cederia_vaga_diz_isso_junto_da_acao(client, classificado):
    """A desistência deixa a lista por atualizar de propósito, para a vaga não passar sozinha."""
    certame = classificado(reversao=nomes.REVERSAO_POR_SALDO, alvo=1)
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], certame.ppi[0]], "90"))
    definir(certame, None, PPI)
    chamada = chamar(certame, certame.ppi[0], PPI, "277-cotista")
    desfecho(certame, chamada, da_convocacao.DESISTENCIA_EXPRESSA, "277-cotista-sai")

    for papel in ("gestor", "auditor"):
        _, vagas = abrir(client, certame.edital, papel=papel)
        assert vagas["frase"].startswith("A ocupação da lista Pretos, pardos")
        assert vagas["complemento"][-1] == (
            "Ao atualizar, 1 vaga passaria à ampla concorrência, e isso não se desfaz."
        )


def test_a_vaga_que_a_reserva_ganhou_e_cederia_nao_promete_quem_a_preencha(
    client, classificado, api_client
):
    certame = classificado(reversao=nomes.REVERSAO_POR_SALDO, alvo=1)
    certame.avaliar("G", dict.fromkeys([certame.ampla[0], certame.ppi[0]], "90"))
    definir(certame, None, PPI)
    _o_quadro_passa_a(api_client, certame.edital, 1, 3)

    _, vagas = abrir(client, certame.edital)

    dito = " ".join(vagas["complemento"])
    assert "à ampla concorrência, e isso não se desfaz." in dito
    assert "Atualize a ocupação para saber" not in dito


def test_o_reclassificado_volta_a_fila_e_conta_nela(client, classificado):
    """Com a faixa inteira lida, ele é o último dela, e a fila da convocação o traz."""
    certame = classificado(alvo=5)
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi], "90"))
    definir(certame, None, PPI)
    chamada = chamar(certame, certame.ampla[0], None, "277-reclassifica")
    desfecho(certame, chamada, da_convocacao.RECLASSIFICACAO, "277-reclassificada")

    _, vagas = abrir(client, certame.edital)

    recorte = {"edital": certame.edital, "perfil_id": PROFILE_ID, "marco_id": MARCO}
    ampla = vagas["linhas"][0]
    contexto = contexto_do_recorte(**recorte, lista_id=None)
    assert certame.ampla[0].id in contexto["fila"]
    assert ampla["suplentes"] == len(contexto["fila"]) > 1
    assert ampla["motivos"][0] == "1 pessoa foi para o fim da fila."


def test_antes_de_dizer_quem_avanca_a_culpa_nao_e_do_edital(client, classificado):
    certame = classificado(cortar=False)
    definir(certame, None)

    _, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][0]["motivos"] == ["Falta definir quem avança."]


# --- A fila e as saídas ---------------------------------------------------------------------------


def test_o_suplente_ja_chamado_nao_esta_na_fila(client, classificado):
    certame = classificado()
    primeira, segunda = certame.ampla
    certame.avaliar("G", {primeira: "40", segunda: "90", **dict.fromkeys(certame.ppi[:2], "90")})
    definir(certame, None, PPI)
    chamar(certame, segunda, None, "277-suplente", especie=da_convocacao.SUPLENCIA)

    _, vagas = abrir(client, certame.edital)

    recorte = {"edital": certame.edital, "perfil_id": PROFILE_ID, "marco_id": MARCO}
    assert contexto_do_recorte(**recorte, lista_id=None)["fila"] == []
    assert vagas["linhas"][0]["suplentes"] == 0
    assert vagas["linhas"][0]["motivos"] == [
        "1 pessoa não foi habilitada em G.",
        "1 suplente já chamado, sem desfecho.",
    ]


@pytest.mark.parametrize(
    "especie,dito",
    [
        (da_convocacao.INDEFERIMENTO, "1 pessoa chamada foi indeferida."),
        (da_convocacao.DESISTENCIA_EXPRESSA, "1 pessoa desistiu."),
    ],
)
def test_a_saida_e_dita_pelo_desfecho(client, classificado, especie, dito):
    certame = classificado()
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    definir(certame, None, PPI)
    chamada = chamar(certame, certame.ampla[0], None, "277-titular")
    desfecho(certame, chamada, especie, "277-desfecho")

    _, vagas = abrir(client, certame.edital)

    assert vagas["linhas"][0]["motivos"] == [dito, "Há 1 suplente habilitado na fila."]


# --- A ação e os papéis ---------------------------------------------------------------------------


def test_sem_mais_ninguem_o_alto_leva_a_pedir_mais_pessoas(client, classificado):
    """A ação existia, dentro de um bloco fechado, e o alto se calava."""
    certame = classificado(alvo=1)
    certame.avaliar("G", {certame.ampla[0]: "40", certame.ppi[0]: "90"})
    definir(certame, None, PPI)

    resposta, vagas = abrir(client, certame.edital)

    ampla, da_reserva = vagas["linhas"]
    assert ampla["pede_mais"] and ampla["aberta"] and not da_reserva["aberta"]
    if vagas["acao"].url.startswith("#"):
        assert vagas["acao"].rotulo == "Pedir mais pessoas da ampla concorrência"
    assert "Pedir mais pessoas da lista para estas vagas</button>" in resposta.content.decode()


def test_quem_consulta_le_o_mesmo_impedimento_de_quem_pratica(client, classificado):
    """O auditor lia "Pronta para definir." onde o comando recusa."""
    certame = classificado(reversao=nomes.REVERSAO_POR_SALDO)
    certame.avaliar("G", {certame.ampla[0]: "90"})

    _, do_gestor = abrir(client, certame.edital)
    _, da_auditoria = abrir(client, certame.edital, papel="auditor")

    assert [linha["motivos"] for linha in da_auditoria["linhas"]] == [
        linha["motivos"] for linha in do_gestor["linhas"]
    ]
    assert da_auditoria["acao"] is None


def test_o_empate_e_dito_a_quem_consulta(client, empatadas):  # noqa: F811
    _, vagas = abrir(client, empatadas.edital, papel="auditor")

    for linha in vagas["linhas"]:
        assert linha["motivos"][0].startswith("2 pessoas estão empatadas no 1º lugar")
        assert linha["suplentes"] == 0


def test_com_o_processo_encerrado_nada_se_manda_fazer(client, classificado):
    """O comando recusa todo ato, e a condução já dizia isso."""
    certame = classificado()
    certame.avaliar("G", dict.fromkeys([*certame.ampla, *certame.ppi[:2]], "90"))
    type(certame.processo).objects.filter(pk=certame.processo.pk).update(status="ENCERRADO")

    _, vagas = abrir(client, certame.edital)

    assert vagas["acao"] is None and not vagas["mesmo_assim"]
    assert vagas["complemento"][0] == "O Processo está encerrado."
    assert {m for linha in vagas["linhas"] for m in linha["motivos"]} == {
        "A ocupação não foi definida."
    }


@pytest.mark.parametrize("papel", ["gestor", "auditor"])
def test_a_classificacao_intermediaria_diz_onde_as_vagas_se_definem(
    client, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, papel
):
    cenario = m900.montar(gestor, api_client, manager_headers, process_payload)

    resposta, vagas = abrir(client, cenario["edital"], m900.MARCO_1, papel)

    assert vagas["linhas"] and "Pronta para definir." not in texto(resposta)
    assert all(
        motivo.startswith("As vagas se definem em ")
        for linha in vagas["linhas"]
        for motivo in linha["motivos"]
    )


def test_a_desatualizada_com_empate_nao_manda_atualizar(client, empatadas, api_client):  # noqa: F811
    _o_quadro_passa_a(api_client, empatadas.edital, 1, 2)

    _, vagas = abrir(client, empatadas.edital)

    dito = " ".join(vagas["complemento"])
    assert "2 pessoas estão empatadas no 1º lugar" in dito
    assert "Atualize a ocupação" not in dito
    assert vagas["acao"] is None or "/ocupacao/apurar" not in vagas["acao"].url
