"""O que a tela diz sobre o sorteio enquanto se compõe (207).

Sem banco: a leitura recebe o sorteio, os Eventos e o fim das inscrições. O texto do documento é
comparado com o da função do documento, e nunca com uma cópia dele.
"""

import copy
from datetime import datetime

import pytest

from processo_seletivo.editais.domain import nomes_do_sorteio, validation
from processo_seletivo.interface import forms, leitura_do_sorteio
from processo_seletivo.publicacoes.infrastructure import pdf
from tests.fixtures.edital import DRAW_METHOD

EVENTO = "2027-02-14T10:00:00-03:00"
EVENTOS = [{"instante": EVENTO, "descricao": "Realização do sorteio", "rotulo": "…"}]
FIM = datetime.fromisoformat("2027-01-27T23:59:00-03:00")


def _metodo(ocorre_em="2027-01-30T19:00:00-03:00", concurso="6139", **campos):
    metodo = copy.deepcopy(DRAW_METHOD)
    metodo.update(
        {"source": "Loteria Federal", "occurrence": concurso, "occurrenceAt": ocorre_em, **campos}
    )
    return metodo


def _base(fim=FIM, comum=None):
    base = leitura_do_sorteio.Base(None, eventos=EVENTOS, comum=comum)
    base.fim = fim
    return base


def _ler(metodo, base=None, **opcoes):
    return leitura_do_sorteio.ler(metodo, base=base or _base(), **opcoes)


# --- A data que vale (US1) --------------------------------------------------------------------


def test_so_o_evento_escolhido_diz_o_dia_da_semana_e_de_onde_veio():
    """SC-4900, primeiro engano: o domingo aparece antes de salvar (FR-11100, FR-11101)."""
    data = _ler(_metodo(EVENTO), escolhido=EVENTO, informado="")["data"]

    assert data["texto"] == "domingo, 14/02/2027, às 10h"
    assert data["evento"] == "Realização do sorteio"
    assert not data["ignorado"]


def test_a_data_informada_vale_e_o_evento_escolhido_e_dito_ignorado():
    """SC-4900, segundo engano: a precedência é a de sempre, e agora a tela a diz (FR-11102)."""
    data = _ler(
        _metodo("2027-02-10T19:00:00-03:00"), escolhido=EVENTO, informado="2027-02-10T19:00"
    )["data"]

    assert data["texto"] == "quarta-feira, 10/02/2027, às 19h"
    assert not data["evento"]
    assert data["ignorado"] == "Realização do sorteio"
    assert data["ignorado_em"] == "domingo, 14/02/2027, às 10h"


def test_informada_igual_a_do_evento_escolhido_nao_ignora_ninguem():
    data = _ler(_metodo(EVENTO), escolhido=EVENTO, informado="2027-02-14T10:00")["data"]

    assert data["evento"] and not data["ignorado"]


def test_data_da_lista_sem_evento_no_cronograma_nao_e_dita_informada():
    """O Evento mudou noutra aba, e a lista desta ainda o oferece."""
    data = _ler(_metodo("2027-02-02T10:00:00-03:00"), escolhido="2027-02-02T10:00:00-03:00")["data"]

    assert data["da_lista"] and not data["evento"]
    assert not _ler(_metodo(), escolhido="", informado="2027-01-30T19:00")["data"]["da_lista"]


@pytest.mark.parametrize(
    "ocorre_em", ["9999-12-31T23:59:00-03:00", "0001-01-01T00:00:00+14:00", "abc"]
)
def test_data_que_nao_existe_no_fuso_da_casa_nao_derruba_a_leitura(ocorre_em):
    """Digitar o ano passa por datas extremas; a leitura é pedida a cada uma."""
    leitura = _ler(_metodo(ocorre_em))

    assert leitura["data"]["texto"] == ""
    assert leitura["caminho"]["sem_janela"]


def test_sem_data_a_leitura_nao_inventa_uma():
    assert _ler(_metodo(""))["data"]["texto"] == ""


@pytest.mark.parametrize(
    ("ocorre_em", "evento"),
    [(EVENTO, "Realização do sorteio"), ("2027-02-13T10:00:00-03:00", "")],
)
def test_reaberta_a_data_gravada_e_do_evento_so_quando_coincide(ocorre_em, evento):
    """FR-11103: Evento removido ou alterado depois não é citado."""
    assert _ler(_metodo(ocorre_em))["data"]["evento"] == evento


def test_a_leitura_e_a_gravacao_concordam_em_toda_combinacao():
    """SC-4901: a data dita é a do método que a gravação leria."""
    from django.http import QueryDict

    for escolhido in ("", EVENTO):
        for informado in ("", "2027-02-10T19:00"):
            dados = QueryDict(mutable=True)
            dados.update(
                {
                    "edital-draw-occurrenceEvent": escolhido,
                    "edital-draw-occurrenceAt": informado,
                    "edital-draw-occurrence": "6139",
                }
            )
            metodo, *caminhos = leitura_do_sorteio.do_formulario(dados, "edital-draw")
            assert metodo == forms.metodo_comum_do_formulario(dados)
            texto = _ler(metodo, escolhido=caminhos[0], informado=caminhos[1])["data"]["texto"]
            esperado = informado or escolhido
            assert bool(texto) == bool(esperado)
            if esperado:
                assert datetime.fromisoformat(esperado).strftime("%d/%m/%Y") in texto


# --- Os estados (US2) -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("metodo", "estado", "texto"),
    [
        (None, "nao-declarado", "não declarado"),
        (_metodo("", ""), "falta-a-extracao", "falta a extração"),
        (_metodo(concurso=""), "falta-a-extracao", "falta a extração"),
        (_metodo(derivation=""), "faltam-as-regras", "faltam as regras do sorteio"),
        (
            _metodo("2027-01-27T19:00:00-03:00", derivation=""),
            "faltam-as-regras",
            "faltam as regras do sorteio",
        ),
        (
            _metodo("2027-01-27T19:00:00-03:00"),
            "cedo-demais",
            "extração cedo demais: 27/01/2027",
        ),
        (_metodo(), "declarada", "extração de 30/01/2027, concurso 6139"),
    ],
)
def test_o_estado_diz_o_que_falta_e_nunca_so_declarado(metodo, estado, texto):
    """FR-11110, FR-11111."""
    leitura = _ler(metodo)

    assert (leitura["estado"], leitura["estado_texto"]) == (estado, texto)


def test_cedo_demais_e_a_regra_da_102_e_nenhuma_outra():
    for dia in range(26, 32):
        metodo = _metodo(f"2027-01-{dia}T19:00:00-03:00")
        assert (_ler(metodo)["estado"] == "cedo-demais") == bool(
            validation.limite_inviavel(metodo, FIM)
        )


# --- O texto do documento (US3) ----------------------------------------------------------------


def _do_documento(metodo, comum=None):
    marco = {"id": "m", "orderProduction": "POR_SORTEIO"}
    if comum is not None:
        marco["drawMethod"] = metodo
    perfil = {"id": "p", "classificationMilestones": [marco]}
    snapshot = {"drawMethod": metodo if comum is None else comum, "profiles": [perfil]}
    return pdf.dados_do_sorteio(snapshot, perfil, marco)


def test_como_saira_no_edital_e_o_texto_do_documento():
    """FR-11126, e o concurso sem os zeros que a gravação tira."""
    abertura, pares = _do_documento(_metodo())

    documento = _ler(_metodo(concurso="06139"))["documento"]

    assert documento == {"abertura": abertura, "pares": pares}


def test_o_sorteio_proprio_se_diz_proprio_e_diferente_do_comum():
    proprio, comum = _metodo(concurso="6140"), _metodo()
    abertura, pares = _do_documento(proprio, comum)

    documento = _ler(proprio, _base(comum=comum), marco={})["documento"]

    assert documento == {"abertura": abertura, "pares": pares}
    assert "próprio deste sorteio, diferente do comum" in dict(pares)["Método"]


def test_incompleto_o_texto_nomeia_o_que_falta_pelos_nomes_da_tela():
    """FR-11128."""
    leitura = _ler(_metodo("", "", derivation=""))

    assert leitura["faltas"] == [
        nomes_do_sorteio.nome("occurrenceAt"),
        nomes_do_sorteio.nome("occurrence"),
        nomes_do_sorteio.nome("derivation"),
    ]
    assert "2027" not in leitura["documento"]["abertura"]


def test_a_frase_das_regras_so_existe_completa_e_abre_os_campos_quando_desconhecida():
    """FR-11130, FR-11131."""
    assert _ler(_metodo())["regras"]["semente"] == DRAW_METHOD["normalization"]["text"]
    assert not _ler(_metodo())["abrir_as_regras"]
    assert _ler(_metodo(derivation=""))["regras"] is None
    assert _ler(_metodo(derivation=""))["abrir_as_regras"]
    assert _ler(_metodo(algorithm="OUTRO"))["abrir_as_regras"]


def test_a_sugestao_so_existe_sem_regra_nenhuma_e_nunca_no_sorteio_proprio():
    """FR-11150, FR-11151: com a extração já informada ela continua; com uma regra, some."""
    so_a_extracao = {"occurrence": "6139", "occurrenceAt": "2027-01-30T19:00:00-03:00"}

    for metodo in (None, so_a_extracao):
        leitura = _ler(metodo)
        assert leitura["usuais"]["regras"]["fonte"] == "Loteria Federal"
        assert not leitura["abrir_as_regras"]
    assert _ler({**so_a_extracao, "source": "Loteria Federal"})["usuais"] is None
    proprio = _ler(None, marco={})
    assert proprio["usuais"] is None
    assert proprio["abrir_as_regras"]


def test_cedo_demais_e_dito_junto_da_data_antes_de_o_resto_estar_pronto():
    """FR-11147: a regra é a da `102`, e sem a fonte não há como saber."""
    cedo = {"occurrenceAt": "2027-01-27T19:00:00-03:00", "source": "Loteria Federal"}

    assert _ler(cedo)["data"]["cedo"]
    assert not _ler({**cedo, "source": ""})["data"]["cedo"]
    assert not _ler({**cedo, "occurrenceAt": "2027-01-30T19:00:00-03:00"})["data"]["cedo"]


# --- O caminho e a janela (US6) ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ocorre_em", "janela"),
    [
        ("2027-01-30T19:00:00-03:00", "de 27/01/2027, às 23h59, até o fim de 29/01/2027"),
        ("2027-01-28T19:00:00-03:00", "em 27/01/2027, das 23h59 até a meia-noite: 1 minuto"),
    ],
)
def test_a_janela_tem_comeco_e_fim_e_um_minuto_se_le_um_minuto(ocorre_em, janela):
    """FR-11122."""
    assert leitura_do_sorteio.janela(_metodo(ocorre_em), FIM) == (janela, "")


def test_fonte_com_horario_abre_a_janela_ate_a_hora_da_extracao():
    metodo = _metodo(source="Fonte de demonstração")

    texto, _ = leitura_do_sorteio.janela(metodo, FIM)

    assert texto == "de 27/01/2027, às 23h59, até 30/01/2027, às 19h"


def test_sem_dado_ou_inviavel_a_janela_diz_por_que():
    """FR-11125."""
    assert "período de inscrições" in leitura_do_sorteio.janela(_metodo(), None)[1]
    assert "«Quando a extração acontece»" in leitura_do_sorteio.janela(_metodo(""), FIM)[1]
    cedo = _metodo("2027-01-27T19:00:00-03:00")
    assert leitura_do_sorteio.janela(cedo, FIM)[1].startswith("Não há janela")


def test_o_caminho_separa_a_extracao_do_sorteio_e_nao_data_o_sorteio():
    """FR-11121, FR-11124: nenhum Evento é apontado como o do sorteio."""
    caminho = _ler(_metodo())["caminho"]

    assert caminho["extracao"] == "sábado, 30/01/2027"
    assert "14/02/2027" not in str(caminho)
    assert _ler(_metodo(), marco={})["caminho"] is None
