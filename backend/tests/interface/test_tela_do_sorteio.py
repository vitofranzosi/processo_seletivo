"""A tela que a transmissão mostra: sem semente, sem simular, sem refazer (FR-030, FR-052).

**As três ausências são a feature.** Um campo de semente permitiria escolhê-la; um botão de simular
permitiria ensaiar depois de conhecê-la; um botão de refazer permitiria repetir até o resultado
agradar. Nenhum dos três existe — e o teste afirma sobre os controles, não sobre a prosa, porque a
página fala dessas coisas justamente para explicar por que não as oferece.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
from tests.fixtures.sorteio import METODO, certame_de_sorteio, presidente
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def certame(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_de_sorteio(gestor, api_client, manager_headers, process_payload)


def _abrir(client, certame):
    identificar(client, "maria", [])
    return client.get(
        reverse("interface:sorteio", args=[certame["edital"].id, certame["marco"]])
    ).content.decode()


def test_a_tela_mostra_o_universo_o_metodo_e_o_estado_da_ocorrencia(certame, client):
    corpo = _abrir(client, certame)

    assert "Método declarado no Edital" in corpo
    assert "Ocorrência da fonte" in corpo
    assert "ainda não foi observada" in corpo
    # **O botão nomeia a referência**, e não a fonte genérica: quem observa precisa saber qual
    # extração vai buscar, e é a regra publicada — não a pessoa — que diz qual é (FR-015).
    assert f"Obter a semente pública: ocorrência {METODO['occurrence']} na fonte" in corpo
    assert METODO["occurrence"] in corpo


def test_a_semente_fica_a_vista_antes_do_ato(certame, client):
    """É o que a transmissão precisa mostrar: o material observado, antes de sortear."""
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key="tela-ocorrencia",
        correlation_id="teste-021",
        fonte_externa=FonteDeTeste(),
    )

    corpo = _abrir(client, certame)

    assert "Material bruto observado" in corpo
    assert "12345 67890 11223 44556 77889" in corpo


def test_nao_ha_campo_de_semente_nem_botao_de_simular_ou_refazer(certame, client):
    corpo = _abrir(client, certame)

    campos = re.findall(r'<(?:input|select|textarea)[^>]*name="([^"]+)"', corpo)
    for campo in campos:
        assert not re.search(r"semente|seed", campo, re.I), campo
    for rotulo in (">Simular", ">Pré-visualizar", ">Refazer", ">Sortear de novo", ">Recalcular"):
        assert rotulo not in corpo


def test_os_destinos_de_post_desta_tela_sao_declarados_e_finitos(certame, client):
    """Uma rota nova de simulação ou reexecução apareceria aqui como `action` a mais."""
    corpo = _abrir(client, certame)

    acoes = {
        acao
        for acao in re.findall(r'<form method="post" action="([^"]+)"', corpo)
        if "sorteio" in acao
    }
    esperadas = {
        reverse(nome, args=[certame["edital"].id, certame["marco"]])
        for nome in (
            "interface:publicar-relacao-do-sorteio",
            "interface:observar-ocorrencia-do-sorteio",
        )
    }
    assert acoes == esperadas


def test_o_botao_de_sortear_so_aparece_com_relacao_congelada_e_ocorrencia_observada(
    certame, client
):
    """A ordem dos fatos é a feature: universo comprometido, **depois** semente, depois ato."""
    # **O controle, e não a prosa** (142): "Realizar o sorteio" é também o nome do passo 3, que a
    # tela mostra sempre. O que não pode existir antes da hora é o formulário.
    sortear = reverse("interface:realizar-sorteio", args=[certame["edital"].id, certame["marco"]])
    antes = _abrir(client, certame)
    assert sortear not in antes

    identificar(client, "maria", [])
    client.post(
        reverse(
            "interface:publicar-relacao-do-sorteio", args=[certame["edital"].id, certame["marco"]]
        ),
        {"lista_id": "", "chave_idempotencia": "tela-sorteio-relacao"},
    )
    assert sortear not in _abrir(client, certame), "sem semente não há o que sortear"

    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key="tela-sorteio-ocorrencia",
        correlation_id="teste-021",
        fonte_externa=FonteDeTeste(),
    )

    assert sortear in _abrir(client, certame)


def test_a_anulacao_e_percorrivel_pela_tela(certame, client):
    """**A anulação estava corrigida no domínio e inalcançável pelo ator** (Constituição §VI).

    A tela pedia dois UUIDs colados à mão, e escondia o formulário de publicar relação assim que
    existia sorteio: depois da Retificação não havia caminho visível para criar os insumos nem para
    escolhê-los. Este teste percorre os quatro passos pela tela, na ordem, e afirma que cada um
    aparece quando é a vez dele.
    """
    from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
    from processo_seletivo.sorteios.models import OcorrenciaDaFonte, RelacaoDeHabilitados

    identificar(client, "maria", [])
    # 1 · relação congelada e sorteio realizado
    client.post(
        reverse(
            "interface:publicar-relacao-do-sorteio", args=[certame["edital"].id, certame["marco"]]
        ),
        {"lista_id": "", "chave_idempotencia": "jornada-relacao"},
    )
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key="jornada-ocorrencia",
        correlation_id="teste-021",
        fonte_externa=FonteDeTeste(),
    )
    constituir_sorteio(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        relacao_id=RelacaoDeHabilitados.objects.get().id,
        ocorrencia_id=OcorrenciaDaFonte.objects.get().id,
        idempotency_key="jornada-sorteio",
        correlation_id="teste-021",
    )

    # 2 · com sorteio, a tela ensina a ordem e diz o que falta — sem pedir UUID
    corpo = _abrir(client, certame)
    assert "Retificar o Edital para declarar a ocorrência nova" in corpo
    assert "Faltam os insumos do sucessor" in corpo
    assert 'name="relacao_id" required' not in corpo, "não se digita UUID de relação"
    assert "Publicar relação nova, sucedendo a atual" in corpo, "o passo 2 continua alcançável"

    # 3 · publicada a relação nova e observada outra ocorrência, os seletores aparecem
    client.post(
        reverse(
            "interface:publicar-relacao-do-sorteio", args=[certame["edital"].id, certame["marco"]]
        ),
        {
            "lista_id": "",
            "motivo": "Vício reconhecido na condução do ato.",
            "chave_idempotencia": "jornada-relacao-nova",
        },
    )
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=METODO["source"],
        referencia="5901",
        idempotency_key="jornada-ocorrencia-nova",
        correlation_id="teste-021",
        fonte_externa=FonteDeTeste(),
    )

    corpo = _abrir(client, certame)
    assert "Faltam os insumos do sucessor" not in corpo
    assert '<select id="relacao-nova-1" name="relacao_id"' in corpo
    assert '<select id="ocorrencia-nova-1" name="ocorrencia_id"' in corpo
    assert "Anular e constituir o sucessor" in corpo


# ------------------------------------------------ o que a fonte publica do instante (124)


def _observada(certame, fonte_externa, fonte):
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=fonte,
        referencia=METODO["occurrence"],
        idempotency_key="tela-instante",
        correlation_id="teste-124",
        fonte_externa=fonte_externa,
    )


def _limite(corpo):
    return " ".join(
        corpo.split("<dt>Aconteceu não antes de</dt><dd>", 1)[1].split("</dd>", 1)[0].split()
    )


def test_a_fonte_que_publica_so_o_dia_nao_parece_ter_dado_a_hora(
    gestor, api_client, manager_headers, process_payload, seletor_ligado, client
):
    """`FR-3964` — "04/11/2026 00:00 — é o que a fonte publica" afirmava uma hora que não existe.

    A Loteria Federal publica o dia, e a meia-noite é o limite que o sistema deduz (102, FR-2649).
    O falso que publica só a data responde como a Caixa, sem rede.
    """
    from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import (
        FonteDeTesteSoData,
    )

    fonte = "Fonte de demonstração (só a data)"
    certame = certame_de_sorteio(
        gestor, api_client, manager_headers, process_payload, metodo={**METODO, "source": fonte}
    )
    _observada(certame, FonteDeTesteSoData(), fonte)

    limite = _limite(_abrir(client, certame))

    assert "a fonte publica só a data da extração, sem o horário" in limite
    assert "00h00" in limite and "não a hora em que a extração aconteceu" in limite
    assert not re.search(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}", limite), (
        "a data sem a hora: 00:00 ao lado do dia volta a parecer a hora da extração"
    )


def test_a_fonte_que_publica_a_hora_continua_dizendo_que_a_publica(certame, client):
    """`FR-3965` — a frase não pode errar no sentido inverso: aqui o instante é da fonte."""
    _observada(certame, FonteDeTeste(), METODO["source"])

    limite = _limite(_abrir(client, certame))

    assert re.search(r"\d{2}/\d{2}/\d{4} \d{2}:\d{2}", limite), limite
    assert "é o instante que a fonte publica para a extração" in limite
    assert "só a data" not in limite


def test_a_fonte_fora_do_vocabulario_nao_ganha_afirmacao(certame, client, settings):
    """`FR-3965`, a outra metade — o ambiente que tirou a fonte do vocabulário depois do Edital.

    A tela não sabe o que ela publica, e então não diz nem "só o dia" nem "o instante que a fonte
    publica": diz só que é o limite inferior.
    """
    _observada(certame, FonteDeTeste(), METODO["source"])
    settings.SORTEIO_FONTE_DE_DEMONSTRACAO = False

    limite = _limite(_abrir(client, certame))

    assert "é o limite inferior que se compara com o congelamento" in limite
    assert "só a data" not in limite and "que a fonte publica" not in limite
