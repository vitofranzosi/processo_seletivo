"""A classificação que se explica, na tela (228): a lista, as duas conferências e o ato.

Os cenários são os que o usuário pediu em 27/12/2026: classificação intermediária e final, empates
sucessivos, avaliação pendente, várias listas e atos sucedidos. Os dados percorrem o caminho normal
(avaliação concluída, consolidada e emitida pelo comando), e as asserções são sobre o que se lê.
"""

import datetime
import html
import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.models import AtoDeOrdenacao, Corte, PosicaoNaOrdem
from processo_seletivo.divulgacao.models import PublicacaoResultado
from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures.barema import ficha, montar_marco_com_barema, pontuar_com_ficha
from tests.fixtures.corte import MARCO, montar_cenario_do_corte, regra
from tests.fixtures.corte import emitir as emitir_o_corte
from tests.fixtures.divulgacao import avaliar, emitir, montar_marco, pontuar, publicar_o_ato
from tests.fixtures.publicacao import retify
from tests.fixtures.recortes import (
    MODALIDADE_PPI,
    montar_cenario_7_1_2,
)
from tests.fixtures.recursos import deferir_corrigindo
from tests.integration.classificacao.test_previa_equivale_ao_oficial import (
    EXPERIENCIA,
    FATOS,
    NASCIMENTO,
    POR_EXPERIENCIA,
    POR_NASCIMENTO,
    persistir_cenario,
)
from tests.interface.conftest import identificar

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.integration,
    pytest.mark.usefixtures("seletor_ligado"),
]

SEED = 228
CRITERIOS = [
    {
        "id": POR_EXPERIENCIA,
        "order": 1,
        "type": "MAIOR_VALOR_DE_FATO",
        "parameters": {"factId": EXPERIENCIA},
        "whenMissing": "ULTIMO_NO_CRITERIO",
    },
    {
        "id": POR_NASCIMENTO,
        "order": 2,
        "type": "MENOR_VALOR_DE_FATO",
        "parameters": {"factId": NASCIMENTO},
        "whenMissing": "ULTIMO_NO_CRITERIO",
    },
]
#: Uma nota só dela no alto, o trio do achado A1 (46, 36 e 36 meses), um par que nada separa e quem
#: ninguém avaliou.
TRIO = [
    ("90.0000", 1, datetime.date(1971, 1, 11)),
    ("80.0000", 46, datetime.date(1981, 3, 4)),
    ("80.0000", 36, datetime.date(1979, 3, 14)),
    ("80.0000", 36, datetime.date(1984, 8, 2)),
    ("70.0000", 9, datetime.date(1990, 9, 9)),
    ("70.0000", 9, datetime.date(1990, 9, 9)),
    (None, 5, datetime.date(1995, 5, 5)),
]


def texto(resposta):
    corpo = resposta.content.decode() if hasattr(resposta, "content") else resposta
    corpo = re.sub(r"<(script|style).*?</\1>", " ", corpo, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corpo))).strip()


def sem_os_dados_tecnicos(resposta):
    return resposta.content.decode().split('<details class="dados-do-ato">')[0]


def razao_de(corpo, nome):
    """O que a coluna do porquê diz na linha desta pessoa."""
    linha = next(
        achado
        for achado in re.findall(r"<tr[^>]*>\s*<td>\d+º.*?</tr>", corpo, re.S)
        if f"<td>{nome}<" in achado
    )
    return texto(re.search(r'<td class="razao.*?</td>', linha, re.S).group(0))


def detalhe_de(corpo, inscricao):
    return re.search(
        rf'<tr class="detalhe-da-posicao" id="porque-{inscricao.id}">.*?</div></td></tr>',
        corpo,
        re.S,
    ).group(0)


def abrir(client, edital, marco, lista=None):
    url = reverse("interface:ordenacao", args=[edital.id, marco])
    return client.get(url + (f"?lista={lista}" if lista else ""))


def abrir_o_ato(client, ato):
    return client.get(
        reverse("interface:ato-de-ordenacao", args=[ato.edital_id, ato.marco_id, ato.id])
    )


@pytest.fixture
def presidencia(client):
    identificar(client, "maria", ["gestor"])
    return client


@pytest.fixture
def trio(gestor, api_client, manager_headers, process_payload):
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=SEED,
        codigo="0228",
        criterios=CRITERIOS,
        fatos=FATOS,
        regra_de_corte={
            "targetKind": "FIXED",
            "targetCount": 3,
            "surplusCount": 0,
            "tieOutcome": "STRICT",
            "governedStage": "NONE",
            "continuation": "ALLOWED",
        },
    )
    cenario["inscricoes"] = persistir_cenario(cenario, gestor, TRIO, primeiro=2281)
    return cenario


# --- empates sucessivos (FR-13000 a FR-13002, SC-6600) --------------------------------------------


def test_a_lista_diz_o_criterio_entre_as_duas_vizinhas(presidencia, trio):
    corpo = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()

    assert razao_de(corpo, "Candidata 2281") == "Pela nota"
    assert "Mesma nota de outras 2 pessoas; está à frente por" in razao_de(corpo, "Candidata 2282")
    # O defeito A1: a marca gravada desta pessoa é a data de nascimento, e quem está à frente dela a
    # venceu pela experiência.
    do_meio = razao_de(corpo, "Candidata 2283")
    assert "Mesma nota de Candidata 2282, que tem maior número de meses de experiência" in do_meio
    assert "46, contra 36" in do_meio
    ultima = razao_de(corpo, "Candidata 2284")
    assert "Mesma nota de Candidata 2283, que tem data de nascimento mais antiga" in ultima
    assert "Não separou os dois: maior número de meses de experiência" in ultima


def test_o_ato_diz_o_mesmo_motivo_que_a_lista_dizia(presidencia, trio, gestor):
    """Uma redação só: a pessoa lê, depois do ato, o que a comissão leu antes dele."""
    antes = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()
    ato = emitir(trio, gestor, chave="emitir-228")

    depois = sem_os_dados_tecnicos(abrir_o_ato(presidencia, ato))

    for numero in range(2281, 2287):
        nome = f"Candidata {numero}"
        assert razao_de(depois, nome) == razao_de(antes, nome)
    gravado = PosicaoNaOrdem.objects.get(ato=ato, inscricao=trio["inscricoes"][2]).desempate
    assert next(c for c in gravado if c["separated"])["criterionId"] == POR_NASCIMENTO


def test_o_empate_que_fica_diz_com_quem_divide(presidencia, trio):
    corpo = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()

    assert razao_de(corpo, "Candidata 2285") == (
        "Mesma nota de Candidata 2286: dividem a posição , e nenhum critério do Edital os separou"
    )


# --- dados pessoais (FR-13008) --------------------------------------------------------------------


def test_a_data_que_nao_desempatou_ninguem_nao_aparece(presidencia, trio, gestor):
    corpo = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()

    # Decidiu entre a terceira e a quarta, e foi comparada, sem separar, entre as duas últimas.
    assert "14/03/1979" in corpo and "02/08/1984" in corpo
    # A primeira do trio foi separada antes, e a do alto não empatou com ninguém.
    assert "04/03/1981" not in corpo and "1981-03-04" not in corpo
    assert "11/01/1971" not in corpo and "1971-01-11" not in corpo
    # Na linha da tabela não há data nenhuma: ela só aparece no detalhe.
    assert not re.search(r"\d\d/\d\d/\d{4}", razao_de(corpo, "Candidata 2284"))


def test_a_explicacao_do_ato_tambem_nao_a_expoe_e_o_registro_continua_inteiro(
    presidencia, trio, gestor
):
    """A proveniência que a `015` exige continua, recolhida e à parte (FR-13043)."""
    resposta = abrir_o_ato(presidencia, emitir(trio, gestor, chave="emitir-228"))

    assert "04/03/1981" not in sem_os_dados_tecnicos(resposta)
    corpo = resposta.content.decode()
    assert "1981-03-04" in corpo.split('<details class="dados-do-ato">')[1]
    assert str(trio["edital"].id) in corpo


# --- a faixa e o que ela não é (FR-13011 a FR-13013) ----------------------------------------------


def test_a_faixa_prevista_e_a_distincao(presidencia, trio):
    resposta = abrir(presidencia, trio["edital"], trio["marco"])
    corpo, lido = resposta.content.decode(), texto(resposta)

    marca = corpo.index("Faixa prevista: até aqui, por 3 pessoas, número fixo do Edital")
    assert corpo.index("<td>Candidata 2283<") < marca < corpo.index("<td>Candidata 2284<")
    assert "Estar na faixa não é ter vaga." in lido
    assert "É previsão: quem a define é outro ato, depois deste." in lido
    assert "Quem ocupa cada vaga e quem é convocado se definem depois, cada um no seu ato" in lido
    assert not Corte.objects.exists() and not AtoDeOrdenacao.objects.exists()


def test_com_o_corte_emitido_a_marca_e_a_do_ato(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    edital, _, _ = montar_cenario_do_corte(gestor, api_client, manager_headers, process_payload)
    emitir_o_corte(edital, gestor)

    lido = texto(abrir(presidencia, edital, MARCO))
    do_ato = texto(abrir_o_ato(presidencia, AtoDeOrdenacao.objects.get()))

    hoje = timezone.localtime().strftime("%d/%m/%Y")
    for pagina in (lido, do_ato):
        assert f"Faixa definida em {hoje}: até aqui. Estar na faixa não é ter vaga." in pagina
        assert "é poder seguir para a Etapa Entrevista, e não ter vaga" in pagina
    assert "Faixa prevista" not in lido + do_ato


def test_a_faixa_definida_continua_definida_com_o_corte_desatualizado(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    """FR-13011: a Retificação muda a regra do corte, e não a ordem; a faixa continua valendo."""
    edital, _, _ = montar_cenario_do_corte(gestor, api_client, manager_headers, process_payload)
    emitir_o_corte(edital, gestor)
    perfil = edital.versoes_consolidadas.latest("materialized_at").content["profiles"][0]["id"]
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": (
                    f"/profiles/id={perfil}/classificationMilestones/id={MARCO}/cutRule/targetCount"
                ),
                "operation": "REPLACE",
                "newValue": 3,
            }
        ],
        suffix="corte-228",
    )

    resposta = abrir(presidencia, edital, MARCO)

    assert resposta.context["corte_obsoleto"] and not resposta.context["obsoleto"], "a premissa"
    lido = texto(resposta)
    assert "Faixa definida em" in lido and "definida até o 2º lugar" in lido
    assert "Faixa prevista" not in lido and "É previsão" not in lido


def test_o_ato_sem_corte_nao_preve_faixa(presidencia, trio, gestor):
    """A previsão é de quem ainda vai classificar; o ato só diz o que se fez sobre ele."""
    lido = texto(abrir_o_ato(presidencia, emitir(trio, gestor, chave="emitir-228")))

    assert "Faixa" not in lido.split("Dados técnicos")[0]


def test_a_chave_esconde_a_explicacao_e_nao_os_avisos(presidencia, trio, gestor):
    """FR-13014: fora da tabela que a chave governa ficam os alertas, as regras e quem falta."""
    corpo = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()
    governado = corpo.index('<div class="ordem-explicada">')

    chave = re.search(r"<input[^>]*data-explicar-a-ordem[^>]*>", corpo)
    assert chave.start() > governado and 'role="switch"' in chave.group(0)
    assert "checked" not in chave.group(0), "começa desligada"
    assert corpo.index("Antes de classificar, olhe") < governado
    assert corpo.index("Como esta ordem se forma") < governado
    assert 'class="marca-da-faixa"' in corpo, "a marca não leva a classe que a chave esconde"

    do_ato = abrir_o_ato(presidencia, emitir(trio, gestor, chave="emitir-228")).content.decode()
    assert "data-explicar-a-ordem" not in do_ato and "Por que nesta posição" in do_ato


# --- antes de classificar, olhe (FR-13020 a FR-13023) ---------------------------------------------


def test_os_alertas_nomeiam_quem_falta_e_onde_a_faixa_se_decide(presidencia, trio):
    lido = texto(abrir(presidencia, trio["edital"], trio["marco"]))

    assert "Antes de classificar, olhe" in lido
    assert "Candidata 2287 ainda não tem resultado na Etapa" in lido
    assert (
        "O último lugar da faixa prevista se decide no desempate. Candidata 2283 (3º) e "
        "Candidata 2284 (4º) têm a mesma nota. Fica dentro quem tem data de nascimento mais antiga."
    ) in lido


def test_sem_nada_a_olhar_nao_ha_bloco(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    cenario = montar_marco(
        gestor, api_client, manager_headers, process_payload, seed=229, codigo="0229"
    )
    pontuar(cenario, gestor, ["90.0000", "80.0000"], primeiro=2291, sufixo="229")

    lido = texto(abrir(presidencia, cenario["edital"], cenario["marco"]))

    assert "Antes de classificar, olhe" not in lido
    assert "Como esta ordem se forma" in lido


def test_com_a_lista_classificada_e_em_dia_nao_ha_o_que_olhar(presidencia, trio, gestor):
    emitir(trio, gestor, chave="emitir-228")

    assert "Antes de classificar, olhe" not in texto(
        abrir(presidencia, trio["edital"], trio["marco"])
    )


@pytest.mark.parametrize(
    ("desfecho", "frase"),
    [
        ("STRICT", "Um empate sem solução cai na última posição da faixa. 2 pessoas dividem o 2º"),
        ("ADMITS_SURPLUS", "A faixa passaria do previsto por causa de um empate."),
    ],
)
def test_o_empate_sem_solucao_na_ultima_posicao_da_faixa(
    presidencia, gestor, api_client, manager_headers, process_payload, desfecho, frase
):
    edital, _, _ = montar_cenario_do_corte(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        cut=regra(tieOutcome=desfecho),
        pontuacoes=("90.0000", "80.0000", "80.0000", "70.0000"),
        emitir_a_ordem=False,
    )

    lido = texto(abrir(presidencia, edital, MARCO))

    assert frase in lido
    if desfecho == "STRICT":
        assert "não dá para prever: um empate sem solução cai na última posição dela" in lido
    else:
        assert "1 pessoa entra a mais pelo empate na última posição" in lido


# --- as duas conferências (FR-13030 a FR-13033) ---------------------------------------------------


@pytest.fixture
def tres_listas(gestor, api_client, manager_headers, process_payload):
    """Três listas com faixa de duas pessoas cada: a cotista PcD cabe também na da ampla."""
    return montar_cenario_7_1_2(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        emitir_a_ordem=False,
    )


def _campo(corpo, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', corpo).group(1)


def test_o_gesto_de_todas_as_listas_nomeia_quem_falta(presidencia, tres_listas):
    """O achado A2: a conferência que grava mais era a que avisava menos."""
    edital, _, inscricoes = tres_listas

    lido = texto(
        presidencia.post(
            reverse("interface:gesto-do-marco", args=[edital.id, MARCO, "ordenar"]), {}
        )
    )

    assert "Antes de classificar, olhe" in lido
    assert f"{inscricoes[-1].nome} ainda não tem resultado" in lido
    assert lido.count("2 pessoas na faixa prevista") == 2
    assert "estar nela não é ter vaga" in lido
    assert "4 pessoas diferentes nas faixas previstas, e 1 aparece em mais de uma" in lido
    assert "ocupa no máximo uma vaga" in lido
    assert not AtoDeOrdenacao.objects.exists()


def test_a_conferencia_de_uma_lista_e_o_mesmo_numero_de_passos(presidencia, trio):
    """SC-6602: abrir, conferir e classificar — três telas antes, três telas depois."""
    pagina = abrir(presidencia, trio["edital"], trio["marco"]).content.decode()
    url = reverse("interface:emitir-ordenacao", args=[trio["edital"].id, trio["marco"]])
    campos = {
        "lista": "",
        "chave_idempotencia": _campo(pagina, "chave_idempotencia"),
        "confirmacao_do_calculo": _campo(pagina, "confirmacao_do_calculo"),
    }

    conferencia = presidencia.post(url, campos)
    lido = texto(conferencia)
    assert "Quem falta na Etapa" in lido and "Candidata 2287." in lido
    assert "Último na faixa prevista Candidata 2283, 3º, com 80" in lido
    assert "O último lugar da faixa prevista se decide no desempate" in lido
    corpo = conferencia.content.decode()
    presidencia.post(
        url,
        {
            **campos,
            "confirmar": "1",
            "confirmacao_do_calculo": _campo(corpo, "confirmacao_do_calculo"),
        },
    )

    assert AtoDeOrdenacao.objects.count() == 1


# --- várias listas (EC-5, FR-13012) ---------------------------------------------------------------


def test_cada_lista_diz_as_suas_regras_e_lembra_que_a_vaga_e_uma(presidencia, tres_listas):
    edital, _, inscricoes = tres_listas

    ampla = texto(abrir(presidencia, edital, MARCO))
    ppi = texto(abrir(presidencia, edital, MARCO, MODALIDADE_PPI))

    assert "6 inscrições, inclusive as de quem concorre pela reserva." in ampla
    assert "2 inscrições de quem concorre por Pretos, pardos e indígenas." in ppi
    assert "Cada uma está também na ampla concorrência." in ppi
    assert "por 2 pessoas, número fixo do Edital, sem suplentes" in ppi
    for pagina in (ampla, ppi):
        assert "pode aparecer na faixa das duas listas e ocupa no máximo uma vaga" in pagina


def test_sem_reserva_a_pagina_nao_fala_de_duas_listas(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    edital, _, _ = montar_cenario_7_1_2(
        gestor, api_client, manager_headers, process_payload, sem_reserva=True, emitir_a_ordem=False
    )

    lido = texto(abrir(presidencia, edital, MARCO))

    assert "Estar na faixa não é ter vaga." in lido
    assert "duas listas" not in lido


# --- a conta da nota (FR-13006, FR-13007) ---------------------------------------------------------


@pytest.fixture
def com_ficha(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    cenario = montar_marco_com_barema(
        gestor, api_client, manager_headers, process_payload, seed=230, codigo="0230"
    )
    cenario["inscricoes"] = pontuar_com_ficha(
        cenario,
        gestor,
        [ficha(230, 1, 0, 3, 0, 52), ficha(230, 0, 1, 1, 0, 10)],
        primeiro=2301,
        sufixo="230",
    )
    return cenario


def test_a_ficha_do_barema_soma_a_nota(presidencia, com_ficha):
    corpo = abrir(presidencia, com_ficha["edital"], com_ficha["marco"]).content.decode()

    primeira = texto(detalhe_de(corpo, com_ficha["inscricoes"][0]))
    # 1 doutorado (20), 3 especializações no teto (10) e 52 meses no teto (40).
    assert "Como a nota chegou a 70" in primeira
    assert "Diploma de Doutorado 1, por diploma 20 de 20" in primeira
    assert "Especialização 3, por certificado 10 de 10" in primeira
    assert "Exercício de docência em EaD 52, por mês 40 de 40" in primeira


def test_a_nota_que_o_recurso_fixou_nao_mostra_a_ficha_antiga(presidencia, com_ficha):
    superado = ResultadoEtapa.vigentes.get(inscricao=com_ficha["inscricoes"][1])
    versao = VersaoConsolidada.objects.filter(edital=com_ficha["edital"]).latest("materialized_at")
    deferir_corrigindo(superado, versao=versao, pontuacao="65.0000", consequencia="HABILITADA")

    corpo = abrir(presidencia, com_ficha["edital"], com_ficha["marco"]).content.decode()

    corrigida = texto(detalhe_de(corpo, com_ficha["inscricoes"][1]))
    assert "Como a nota chegou a 65" in corrigida
    assert "Nota corrigida em recurso" in corrigida
    assert "Diploma" not in corrigida


# --- atos sucedidos e normas retificadas (FR-13040 a FR-13042) ------------------------------------


def test_o_ato_antigo_se_explica_com_a_regra_e_a_nota_de_entao(
    presidencia, trio, gestor, api_client
):
    antigo = emitir(trio, gestor, chave="emitir-228")
    antes = sem_os_dados_tecnicos(abrir_o_ato(presidencia, antigo))
    versao = VersaoConsolidada.objects.filter(edital=trio["edital"]).latest("materialized_at")
    # A segunda do trio recorre e passa de 80 para 85; e o Edital renomeia o fato do desempate.
    superado = ResultadoEtapa.vigentes.get(inscricao=trio["inscricoes"][2])
    deferir_corrigindo(superado, versao=versao, pontuacao="85.0000", consequencia="HABILITADA")
    retify(
        api_client,
        trio["edital"],
        [
            {
                "targetPath": (
                    f"/profiles/id={trio['perfil']}/declaredFacts/id={EXPERIENCIA}/label"
                ),
                "operation": "REPLACE",
                "newValue": "Tempo de casa",
            }
        ],
        suffix="fato-228",
    )
    novo = emitir(trio, gestor, chave="emitir-228-b", motivo="Recurso REC-1: de 80 para 85.")

    depois = sem_os_dados_tecnicos(abrir_o_ato(presidencia, antigo))
    for numero in range(2281, 2287):
        assert razao_de(depois, f"Candidata {numero}") == razao_de(antes, f"Candidata {numero}")
    assert "Tempo de casa" not in depois and "meses de experiência" in depois
    assert "Este ato foi sucedido" in depois

    do_novo = sem_os_dados_tecnicos(abrir_o_ato(presidencia, novo))
    lido = texto(do_novo)
    assert "tempo de casa" in lido
    assert razao_de(do_novo, "Candidata 2283") == "Pela nota"
    assert "O que mudou em relação à classificação anterior" in lido
    assert "Motivo declarado: Recurso REC-1: de 80 para 85." in lido
    assert re.search(r"Candidata 2283 \S+ 3º, com 80 2º, com 85", lido)
    assert "Outra 1 pessoa mudou só de posição, com a mesma nota." in lido
    assert "O que mudou em relação" not in texto(depois), "o primeiro ato não sucede nenhum"


def test_o_ato_que_nao_se_refaz_mostra_o_gravado_e_avisa(presidencia, trio, gestor, monkeypatch):
    """FR-13005: a explicação falsa é pior do que nenhuma."""
    from processo_seletivo.classificacao.application import explicacao

    ato = emitir(trio, gestor, chave="emitir-228")
    monkeypatch.setattr(explicacao, "divergencias_da_reproducao", lambda *a, **k: [{"x": 1}])

    resposta = abrir_o_ato(presidencia, ato)
    lido = texto(resposta)

    assert "Não foi possível explicar esta ordem." in lido
    assert "As posições abaixo são as gravadas" in lido
    assert "Por que nesta posição" not in lido
    assert "Candidata 2281" in lido


def test_o_ato_do_sorteio_diz_de_onde_a_ordem_veio(presidencia, trio, gestor, monkeypatch):
    """FR-13044: sem nota, sem desempate e sem motivo inventado."""
    from processo_seletivo.classificacao.models import AtoDeOrdenacao as Ato

    ato = emitir(trio, gestor, chave="emitir-228")
    original = Ato.from_db.__func__

    def sorteado(cls, *args, **kwargs):
        lido = original(cls, *args, **kwargs)
        lido.universo = {**lido.universo, "origem": "SORTEIO"}
        return lido

    monkeypatch.setattr(Ato, "from_db", classmethod(sorteado))
    lido = texto(sem_os_dados_tecnicos(abrir_o_ato(presidencia, ato)))

    assert "Esta ordem veio do sorteio." in lido
    assert "Por que nesta posição" not in lido and "Não foi possível explicar" not in lido


# --- classificação intermediária, e quem não chegou (FR-13050, FR-13051) --------------------------


@pytest.fixture
def intermediaria(gestor, api_client, manager_headers, process_payload):
    """Dois marcos: o primeiro ordena pela primeira Etapa; o final, pela segunda.

    Quem a primeira elimina não chega ao final, e é de quem a página não falava.
    """
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=231,
        codigo="0231",
        com_intermediario=True,
        ajustar=lambda rascunho: rascunho["stages"][0].update(
            eliminatory=True, minimumScore="60.0000"
        ),
    )
    todas = pontuar(
        cenario,
        gestor,
        ["90.0000", "80.0000", "50.0000"],
        primeiro=2311,
        etapa=cenario["primeira"],
        sufixo="231a",
    )
    avaliar(
        cenario,
        gestor,
        [(todas[0], "70.0000"), (todas[1], "75.0000")],
        etapa=cenario["segunda"],
        sufixo="231b",
    )
    cenario["inscricoes"] = todas
    return cenario


def test_a_classificacao_intermediaria_e_a_final_se_explicam_cada_uma_pela_sua_etapa(
    presidencia, intermediaria
):
    edital = intermediaria["edital"]
    primeira = texto(abrir(presidencia, edital, intermediaria["marco_intermediario"]))
    final = texto(abrir(presidencia, edital, intermediaria["marco"]))

    nomes = {
        str(e["id"]): e["name"]
        for e in edital.versoes_consolidadas.latest("materialized_at").content["stages"]
    }
    assert f"pontuação obtida na Etapa “{nomes[str(intermediaria['primeira'])]}”" in primeira
    assert f"pontuação obtida na Etapa “{nomes[str(intermediaria['segunda'])]}”" in final
    # Na intermediária, a eliminada foi considerada e está sem posição; à final, ela não chegou.
    assert "Quem não chegou a esta classificação" not in primeira
    assert "Eliminada" in primeira
    assert (
        f"Eliminação na Etapa {nomes[str(intermediaria['primeira'])]}: 1 pessoa Candidata 2313"
    ) in final
    assert "1 inscrição não chegou até aqui" in final


def test_o_motivo_de_quem_nao_chegou_e_o_da_data_do_ato(presidencia, intermediaria, gestor):
    """FR-13051: o recurso deferido depois não muda por que alguém ficou de fora antes."""
    ato = emitir(intermediaria, gestor, chave="emitir-231")
    fora = intermediaria["inscricoes"][2]
    superado = ResultadoEtapa.vigentes.get(inscricao=fora)
    versao = VersaoConsolidada.objects.filter(edital=ato.edital).latest("materialized_at")
    deferido = deferir_corrigindo(
        superado, versao=versao, pontuacao="66.0000", consequencia="HABILITADA"
    )[2]
    assert deferido.consolidado_em > ato.emitido_em

    do_ato = texto(abrir_o_ato(presidencia, ato))
    de_agora = texto(abrir(presidencia, ato.edital, ato.marco_id))

    assert "Os motivos abaixo vêm dos registros até a data dele." in do_ato
    assert re.search(r"Eliminação na Etapa .+?: 1 pessoa Candidata 2313", do_ato)
    # Agora ela concorre: está na lista, sem posição por falta da segunda Etapa.
    assert "Quem não chegou" not in de_agora
    assert "Candidata 2313 ainda não tem resultado" in de_agora


def test_quem_a_faixa_nao_alcancou_nao_aparece_como_eliminado(
    presidencia, gestor, api_client, manager_headers, process_payload
):
    from processo_seletivo.classificacao.application.explicacao import quem_nao_chegou
    from tests.fixtures.corte import ENTREVISTA
    from tests.fixtures.edital import PROFILE_ID

    edital, _, inscricoes = montar_cenario_do_corte(
        gestor, api_client, manager_headers, process_payload
    )
    emitir_o_corte(edital, gestor)
    conteudo = edital.versoes_consolidadas.latest("materialized_at").content

    # A classificação final que leria a Entrevista: quem o corte não alcançou não chega a ela.
    lido = quem_nao_chegou(
        edital=edital,
        conteudo=conteudo,
        perfil_id=PROFILE_ID,
        marco={"stages": [ENTREVISTA]},
        lista_id=None,
        participantes={str(i.id) for i in inscricoes[:2]},
    )

    assert [(motivo, [p["nome"] for p in quem]) for motivo, quem in lido] == [
        ("Fora da faixa que leva à Etapa Entrevista", [i.nome for i in inscricoes[2:]])
    ]


# --- quem lê, e o que não muda (FR-13061, FR-13062) -----------------------------------------------


def test_a_auditoria_le_a_explicacao_e_nao_ganha_o_ato(client, trio):
    identificar(client, "iris", ["auditor"])
    lido = texto(abrir(client, trio["edital"], trio["marco"]))

    assert "Por que nesta posição" in lido
    assert "Conferir antes de classificar" not in lido
    assert "Abrir a distribuição da Etapa" not in lido, "o link levaria a uma recusa"


def test_o_resultado_publico_nao_ganha_o_porque(client, trio, gestor):
    trio["ato"] = emitir(trio, gestor, chave="emitir-228")
    publicar_o_ato(trio)

    conteudo = bytes(PublicacaoResultado.objects.get().conteudo_publico).decode()
    for termo in ("Mesma nota", "meses de experiência", "1979"):
        assert termo not in conteudo
