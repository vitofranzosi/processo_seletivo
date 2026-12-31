"""A tela do sorteio como a jornada de quem o conduz (142), contra PostgreSQL.

Um certame com três listas — a ampla com seis pessoas, a PPI com uma e a PcD com nenhuma —
percorrido pela tela, na ordem das regras: nada fixado, a ampla fixada, todas fixadas, a semente
obtida, uma lista sorteada, as duas sorteadas. Em cada estado, o que a tela diz dos quatro passos,
o que ela oferece, e se diz o mesmo que o Centro. E os casos à parte: a operação recusada e quem
só lê.
"""

import re
from datetime import timedelta

import pytest
from django.db import connection
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
from processo_seletivo.sorteios.application.relacao import publicar_relacao
from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
from tests.fixtures.sorteio import (
    LISTA_PCD,
    LISTA_PPI,
    MARCO_DA_SEGUNDA,
    METODO,
    certame_com_cotas,
    certame_de_duas_vagas,
    presidente,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def certame(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    # A PcD sem inscrito: o Polo Vitória do Edital 35 numa lista só (126). É a lista que não se
    # aplica (cenário 9).
    return certame_com_cotas(
        gestor, api_client, manager_headers, process_payload, modalidades={0: LISTA_PPI}
    )


def _url(certame, nome="interface:sorteio"):
    return reverse(nome, args=[certame["edital"].id, certame["marco"]])


def _abrir(client, certame, subject="maria", papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(_url(certame))
    assert resposta.status_code == 200
    return resposta.content.decode()


def _fixar(client, certame, lista):
    identificar(client, "maria", [])
    return client.post(
        _url(certame, "interface:publicar-relacao-do-sorteio"),
        {"lista_id": lista, "chave_idempotencia": f"jornada-142-{lista or 'ampla'}"},
        follow=True,
    )


def _observar(certame):
    observar_ocorrencia(
        actor=presidente(),
        processo_id=certame["processo"].id,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key="jornada-142-semente",
        correlation_id="teste-142",
        fonte_externa=FonteDeTeste(),
    )


def _sortear(client, certame, lista):
    from processo_seletivo.sorteios.models import OcorrenciaDaFonte, RelacaoDeHabilitados

    identificar(client, "maria", [])
    return client.post(
        _url(certame, "interface:realizar-sorteio"),
        {
            "chave_idempotencia": f"jornada-142-sorteio-{lista or 'ampla'}",
            "relacao_id": RelacaoDeHabilitados.objects.get(lista_id=lista or None).id,
            "ocorrencia_id": OcorrenciaDaFonte.objects.get().id,
        },
        follow=True,
    )


def _cartoes(corpo):
    """`[(classes, HTML)]` de cada passo da linha dos passos."""
    linha = corpo.split('<ol class="passos-em-linha"', 1)[1].split("</ol>", 1)[0]
    return re.findall(r'<li class="(passo[^"]*)"[^>]*>(.*?)</li>', linha, re.S)


def _texto(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def _passos(corpo):
    """`[(classes, texto)]`."""
    return [(classes, _texto(html)) for classes, html in _cartoes(corpo)]


def _agora(corpo):
    """O lugar principal: a ação da vez, ou por que não há."""
    return corpo.split('aria-labelledby="titulo-agora"', 1)[1].split("</section>", 1)[0]


def _situacao(corpo):
    return _texto(corpo.split('class="situacao-do-sorteio">', 1)[1].split("</div>", 1)[0])


def _bloco(corpo, ident):
    """O elemento de id `ident`, até a lista seguinte ou o fim da seção."""
    resto = corpo[corpo.index(f'id="{ident}"') :]
    fim = min(
        (
            i
            for marca in ("<article", '<div class="lista-da-vez', "</section>")
            if (i := resto.find(marca, 1)) > 0
        ),
        default=len(resto),
    )
    return resto[:fim]


def _formularios(corpo):
    return re.findall(r'<form method="post" action="[^"]*/sorteio/(\w+)"', corpo)


# --- 1 · nada preparado ---------------------------------------------------------------------------


def test_nada_preparado_a_vez_e_congelar_e_o_formulario_esta_no_alto(certame, client):
    """264, US1 (FR-16801 a FR-16803); FR-4900 e FR-4910 da `142`."""
    corpo = _abrir(client, certame)
    passos = _passos(corpo)

    assert _situacao(corpo) == "Falta congelar a relação das 2 listas."
    assert [re.sub(r" [●·◷✓].*", "", texto) for _, texto in passos] == [
        "1 Congelar a relação",
        "2 Obter a semente pública",
        "3 Realizar o sorteio",
        "4 Divulgar o resultado",
    ]
    assert ["passo-agora" in classes for classes, _ in passos] == [True, False, False, False]
    assert passos[0][1].endswith("● Pendente, 0 de 2")

    agora = _agora(corpo)
    assert agora.count("/sorteio/relacao") == 2 and "/sorteio/ocorrencia" not in agora
    # Observar continua disponível, a pedido, e sem o peso de ação (FR-4909; FR-16805).
    fonte = corpo.split("<summary>Consultar a fonte agora</summary>", 1)[1].split("</details>")[0]
    assert "/sorteio/ocorrencia" in fonte and 'class="acao">Obter a semente' in fonte
    assert "Nenhum corte emitido" not in corpo


def test_a_conferencia_inteira_vem_antes_do_botao(certame, client):
    """FR-4908 da `142`: quem participa, com que número e a consequência, antes do ato."""
    corpo = _abrir(client, certame)
    ampla = _bloco(corpo, "recorte-ampla")

    assert "todos os inscritos" in ampla
    assert re.findall(r"<tr><td>(\d+)</td>", ampla) == [str(n) for n in range(1, 7)]
    assert ampla.index("INS-") < ampla.index("Congelar a relação desta lista, com 6 participantes")
    agora = _agora(corpo)
    assert agora.index("a relação não muda") < agora.index("<table>")
    # A lista inteira no lugar da ação não se repete num cartão; a que ninguém escolheu tem o dela.
    assert corpo.count('id="recorte-ampla"') == 1
    assert "nenhuma inscrição submetida declarou esta lista" in _bloco(
        corpo, f"recorte-{LISTA_PCD}"
    )


# --- 2 · a ampla fixada, a PPI por fixar ----------------------------------------------------------


def test_a_ampla_fixada_e_a_ppi_pendente(certame, client):
    retorno = _fixar(client, certame, "").content.decode()
    # A mensagem do ato vem antes da situação, com a volta ao Centro (FR-4916).
    assert retorno.index("Relação publicada e congelada") < retorno.index("situacao-do-sorteio")
    assert '<p class="retorno-ao-centro">' in retorno

    corpo = _abrir(client, certame)
    passos = _passos(corpo)
    assert _situacao(corpo) == "Falta congelar a relação da lista Pretos, pardos e indígenas (PPI)."
    assert passos[0][1].endswith("1 de 2") and "passo-agora" in passos[0][0]
    # A semente vem depois, e continua disponível, sem bloqueio (FR-4909).
    assert "· Depois" in passos[1][1]
    assert _formularios(corpo).count("ocorrencia") == 1

    ampla = _bloco(corpo, "recorte-ampla")
    assert "Congelada em" in ampla and "Ver no canal público" in ampla
    assert "Ver os 6 participantes fixados" in ampla
    # O resumo e quem congelou continuam na tela, no registro para conferência.
    registro = ampla.split("Registro para conferência", 1)[1]
    assert "Resumo <code>" in registro and "Congelada por" in registro
    pcd = _bloco(corpo, f"recorte-{LISTA_PCD}")
    assert "Não se aplica" in pcd and "<form" not in pcd


def _suas(certame):
    andamento = a.do_edital(certame["edital"], presidente())
    return [p.ato for p in andamento.nivel_1.itens if p.sua]


def test_com_uma_lista_por_congelar_nenhuma_tela_manda_obter_a_semente(certame, client):
    """O Centro oferecia a semente ao lado da relação que faltava, "em qualquer ordem". Seguida, a
    ordem condenava a segunda lista: o sorteio dela era recusado, e a saída, uma Retificação."""
    corpo = _fixar(client, certame, "").content.decode()
    assert "Congelar a relação" in _agora(corpo) and "ocorrencia" not in _agora(corpo)
    assert "Congelar a relação" in _suas(certame) and "Observar a extração" not in _suas(certame)
    desta, outras, _ = a.da_lista(
        a.do_edital(certame["edital"], presidente()), certame["marco"], ""
    )
    assert desta.razao == "falta congelar a relação de 1 lista"
    assert [c.ato for _, c in outras] == ["Congelar a relação"]

    centro = client.get(reverse("interface:detalhe", args=[certame["edital"].id])).content.decode()
    assert "Todas já podem ser feitas, em qualquer ordem" not in centro

    # Congelada a última, a semente é a vez, nas duas telas.
    corpo = _fixar(client, certame, LISTA_PPI).content.decode()
    assert "/sorteio/ocorrencia" in _agora(corpo)
    assert "Observar a extração" in _suas(certame)


@pytest.fixture
def duas_vagas(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    primeira = certame_de_duas_vagas(gestor, api_client, manager_headers, process_payload)
    return primeira, {**primeira, "marco": MARCO_DA_SEGUNDA}


def test_a_semente_espera_a_outra_vaga_que_usa_a_mesma_extracao(duas_vagas, client):
    """Uma extração semeia todas as vagas que a declaram: obtida por uma, condenava a relação da
    outra. A tela diz qual falta, com o caminho (FR-16808)."""
    primeira, segunda = duas_vagas
    corpo = _fixar(client, primeira, "").content.decode()
    assert _situacao(corpo).startswith("A relação está congelada.")
    assert "outra vaga que usa a mesma extração" in _situacao(corpo)
    agora = _agora(corpo)
    assert "Vaga B" in agora and MARCO_DA_SEGUNDA in agora and "<form" not in agora
    assert "Nada depende de você" not in agora, "há o que fazer, na outra vaga"
    assert "Congelar a relação" in _suas(primeira) and "Observar a extração" not in _suas(primeira)

    identificar(client, "maria", [])
    client.post(
        _url(segunda, "interface:publicar-relacao-do-sorteio"),
        {"lista_id": "", "chave_idempotencia": "264-segunda"},
    )
    corpo = _abrir(client, primeira)
    assert "/sorteio/ocorrencia" in _agora(corpo)
    assert "Valem para as 2 vagas deste Edital que usam a mesma extração" in _texto(_agora(corpo))
    assert _suas(primeira).count("Observar a extração") == 1, "uma só para as duas vagas"

    # Obtida por uma, a semente está obtida nas duas, e cada uma tem o seu sorteio.
    _observar(primeira)
    for vaga in duas_vagas:
        corpo = _abrir(client, vaga)
        assert _agora(corpo).count("/sorteio/realizar") == 1
        assert _formularios(corpo).count("ocorrencia") == 0


@pytest.mark.parametrize("mais", [0, 6])
def test_a_tela_nao_custa_mais_consultas_por_vaga_da_mesma_extracao(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado, mais
):
    """Com 50 vagas, a tela fazia 700 consultas para ouvir que nenhuma faltava congelar."""
    certame = certame_de_duas_vagas(
        gestor, api_client, manager_headers, process_payload, quantos=1, mais=mais
    )
    for n, (perfil, marco) in enumerate(certame["vagas"].items()):
        publicar_relacao(
            actor=presidente(),
            processo_id=certame["processo"].id,
            edital_id=certame["edital"].id,
            perfil_id=perfil,
            marco_id=marco,
            lista_id=None,
            idempotency_key=f"custo-{n}",
            correlation_id="teste",
        )
    _abrir(client, certame)
    consultas = []

    def contar(executar, sql, params, many, contexto):
        consultas.append(sql)
        return executar(sql, params, many, contexto)

    with connection.execute_wrapper(contar):
        _abrir(client, certame)
    assert len(consultas) < 90, len(consultas)


# --- 3 e 4 · todas fixadas, semente por obter -----------------------------------------------------


def test_enquanto_a_data_nao_chega_a_tela_diz_que_vaga_ainda_falta_congelar(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """Com a Loteria Federal, no dia da extração já não dá tempo: o aviso vale durante a espera."""
    metodo = {
        **METODO,
        "source": "Loteria Federal",
        "occurrence": "6113",
        "occurrenceAt": (timezone.now() + timedelta(days=5)).isoformat(),
    }
    certame = certame_de_duas_vagas(
        gestor, api_client, manager_headers, process_payload, metodo=metodo
    )
    _fixar(client, certame, "")
    corpo = _abrir(client, certame)
    assert "A extração está prevista para" in _situacao(corpo)
    assert "Vaga B" in _agora(corpo) and MARCO_DA_SEGUNDA in _agora(corpo)
    assert "Nada depende de você" not in _agora(corpo)
    # Quem só lê fica sabendo, sem receber a ordem de um ato que não pratica.
    lida = _texto(_agora(_abrir(client, certame, "auditoria-264", ["auditor"])))
    assert "outra vaga ainda sem a relação congelada:" in lida and "Congele" not in lida


def test_todas_fixadas_a_semente_e_a_vez(certame, client):
    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)

    corpo = _abrir(client, certame)
    passos = _passos(corpo)

    assert _situacao(corpo) == "As relações estão congeladas. Falta obter a semente pública."
    assert "✓ Feito, 2 de 2" in passos[0][1]
    assert ["passo-agora" in classes for classes, _ in passos] == [False, True, False, False]
    assert 'class="botao">Obter a semente pública: extração' in _agora(corpo)
    assert "Consultar a fonte agora" not in corpo, "é a ação da vez, e não uma exceção"
    assert "/sorteio/realizar" not in corpo


def test_a_espera_da_extracao_nao_mostra_acao_como_se_fosse_a_vez(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """264: "nada a fazer até lá" ao lado de um botão verde dizia as duas coisas. O botão continua,
    a pedido (FR-16805)."""
    metodo = {
        **METODO,
        "source": "Loteria Federal",
        "occurrence": "6113",
        "occurrenceAt": (timezone.now() + timedelta(days=5)).isoformat(),
    }
    certame = certame_com_cotas(
        gestor, api_client, manager_headers, process_payload, metodo=metodo, modalidades={}
    )
    _fixar(client, certame, "")
    corpo = _abrir(client, certame)
    dia = timezone.localtime(timezone.now() + timedelta(days=5)).strftime("%d/%m/%Y")
    assert f"A extração está prevista para {dia}." in _situacao(corpo)
    assert "Depois da extração, obtenha aqui a semente pública." in _texto(_agora(corpo))
    assert "<form" not in _agora(corpo) and 'class="botao"' not in corpo
    assert _formularios(corpo).count("ocorrencia") == 1


# --- 5 · semente observada --------------------------------------------------------------------


def test_com_a_semente_o_sorteio_e_a_vez_e_os_numeros_vem_antes_do_ato(certame, client):
    """FR-4906 e FR-4911; os números à vista antes do ato, que é o que a transmissão mostra."""
    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)
    _observar(certame)

    corpo = _abrir(client, certame)
    passos = _passos(corpo)
    agora = _agora(corpo)

    assert _situacao(corpo) == "Falta sortear as 2 listas."
    assert "✓ Feito" in passos[1][1] and "passo-agora" in passos[2][0]
    numeros = "12345 67890 11223 44556 77889"
    assert agora.index(numeros) < agora.index("/sorteio/realizar")
    assert agora.index("não se refaz") < agora.index("/sorteio/realizar")
    assert corpo.count(numeros) == 1, "uma vez, e não na ação e na extração"
    assert _formularios(corpo).count("realizar") == 2
    for lista in ("ampla", LISTA_PPI):
        assert "/sorteio/realizar" in _bloco(corpo, f"sorteio-{lista}")
    assert "<form" not in _bloco(corpo, f"recorte-{LISTA_PCD}")


# --- 6 e 7 · uma sorteada e outra não; as duas ------------------------------------------------


def test_uma_sorteada_e_a_outra_nao(certame, client):
    """US3, cenário 1; US4 (FR-4911 a FR-4914, SC-1543, SC-1544)."""
    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)
    _observar(certame)

    retorno = _sortear(client, certame, "").content.decode()
    # A ordem da lista que acabou de ser sorteada aparece aberta, com as seis posições, na ordem.
    ordem = _bloco(retorno, "ordem-ampla").split("</details>", 1)[0]
    assert ordem.split(">", 1)[0].endswith(" open")
    assert "Ver a ordem sorteada — 6 posições" in ordem
    assert re.findall(r"<td>(\d+)º</td>", ordem) == [str(n) for n in range(1, 7)]

    corpo = _abrir(client, certame)
    passos = _passos(corpo)
    assert _situacao(corpo) == "Falta sortear a lista Pretos, pardos e indígenas (PPI)."
    assert passos[2][1].endswith("1 de 2") and "passo-agora" in passos[2][0]
    assert _formularios(corpo).count("realizar") == 1
    assert "/sorteio/realizar" in _bloco(corpo, f"sorteio-{LISTA_PPI}")
    ampla = _bloco(corpo, "recorte-ampla")
    assert "<summary>Anular este sorteio</summary>" in ampla
    # O manifesto e quem sorteou, no registro; a verificação pública, à vista.
    assert "manifesto <code>" in ampla and "Verificar no canal público" in ampla

    # Não divulgada, e a tela não sugere o contrário (FR-4913, SC-1544).
    assert "Ainda não divulgado." in ampla
    assert "Divulgado como" not in corpo
    assert "Nenhum corte emitido" not in corpo


def test_o_sorteio_concluido_diz_com_quem_esta_o_proximo_passo(certame, client):
    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)
    _observar(certame)
    _sortear(client, certame, "")
    _sortear(client, certame, LISTA_PPI)

    corpo = _abrir(client, certame)
    passos = _passos(corpo)

    assert _situacao(corpo) == "As 2 listas foram sorteadas. O resultado ainda não foi divulgado."
    assert "✓ Feito, 2 de 2" in passos[2][1]
    assert not any("passo-agora" in classes for classes, _ in passos)
    agora = _texto(_agora(corpo))
    assert "Nada depende de você neste sorteio agora." in agora
    assert "Aguardando a publicação do resultado pelo Publicador." in agora
    assert "avaliadores" not in corpo, "a Etapa paralela é assunto do Centro"
    assert "Ver a ordem sorteada — 6 posições" in corpo
    assert "Ver a ordem sorteada — 1 posição" in corpo
    assert "/sorteio/realizar" not in corpo and 'class="botao"' not in corpo

    # Quem lê esta tela e publica resultado tem a ação no alto, uma por lista.
    agora = _agora(_abrir(client, certame, "pedro", ["auditor", "publicador"]))
    assert agora.count("Publicar o resultado</a>") == 2


def test_com_o_resultado_ja_divulgado_a_tela_diz_o_que_o_publico_le(certame, client):
    """264, validação: a tela depois da divulgação, o preliminar e o definitivo."""
    from processo_seletivo.sorteios.models import Sorteio
    from tests.interface.test_publicar_sorteio_por_lista import _publicar_pela_tela

    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)
    _observar(certame)
    _sortear(client, certame, "")
    _sortear(client, certame, LISTA_PPI)
    _publicar_pela_tela(client, certame, Sorteio.objects.get(relacao__lista_id=None))
    corpo = _abrir(client, certame)
    assert "O resultado foi divulgado em 1 das 2 listas." in _situacao(corpo)
    assert _passos(corpo)[3][1].endswith("1 de 2")
    assert "Divulgado como <strong>resultado" in _bloco(corpo, "recorte-ampla")
    assert "Ainda não divulgado." in _bloco(corpo, f"recorte-{LISTA_PPI}")
    _publicar_pela_tela(client, certame, Sorteio.objects.get(relacao__lista_id=LISTA_PPI))
    corpo = _abrir(client, certame)
    assert "está divulgado." in _situacao(corpo)
    assert 'class="botao"' not in corpo
    assert corpo.count("prazo recursal") <= 1, "o prazo é do marco, e se diz uma vez"
    assert re.fullmatch(
        r"4 Resultado (preliminar|definitivo) divulgado ✓ Feito", _passos(corpo)[3][1]
    )


# --- 8 · a operação recusada --------------------------------------------------------------------


def test_fixar_a_lista_vazia_por_formulario_forjado_e_recusado_como_antes(certame, client):
    """Cenário 8: a tela não oferece fixar a PcD, que não tem ninguém; o formulário forjado é
    recusado pelo serviço, e a tela diz por quê. A jornada não autoriza nada (FR-4903)."""
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados

    corpo = _fixar(client, certame, LISTA_PCD).content.decode()

    assert "Não foi possível publicar a relação" in corpo
    assert not RelacaoDeHabilitados.objects.exists()
    assert "<form" not in _bloco(corpo, f"recorte-{LISTA_PCD}")
    assert "passo-agora" in _cartoes(corpo)[0][0], "nada mudou: congelar continua a vez"


# --- 10 · quem só lê ----------------------------------------------------------------------------


def test_a_auditoria_le_a_situacao_e_com_quem_esta_sem_controle(certame, client):
    """US5 da `142` (FR-4917)."""
    _fixar(client, certame, "")
    corpo = _abrir(client, certame, "auditoria-142", ["auditor"])
    passos = _passos(corpo)

    assert passos[0][1].endswith("1 de 2")
    assert not any("passo-agora" in classes for classes, _ in passos)
    assert _formularios(corpo) == []
    agora = _agora(corpo)
    assert "Aguardando o congelamento da relação por quem conduz a seleção." in _texto(agora)
    # A origem da permissão, a um clique (045, FR-740; 264, FR-16806).
    assert "<summary>Quem pode conduzir este sorteio</summary>" in agora
    assert "Conduzir o sorteio deste marco" in agora
    # Os elementos da auditoria continuam: o resumo, a relação pública e a regra inteira.
    assert "Resumo <code>" in corpo and "Ver no canal público" in corpo
    assert "Resumo do método" in corpo


# --- a coerência com o Centro --------------------------------------------------------------------


@pytest.mark.parametrize("ate", range(5))
def test_a_acao_da_vez_e_a_mesma_no_centro_em_cada_estado(certame, client, ate):
    """264, SC-9802: em cada estado do sorteio, a ação da tela é a providência do Centro, que é a de
    Minhas atividades; e nenhuma diz que não há ação quando a outra a mostra."""
    percurso = [
        lambda: _fixar(client, certame, ""),
        lambda: _fixar(client, certame, LISTA_PPI),
        lambda: _observar(certame),
        lambda: (_sortear(client, certame, ""), _sortear(client, certame, LISTA_PPI)),
    ]
    for passo in percurso[:ate]:
        passo()
    da_tela = {
        "relacao": "Congelar a relação",
        "ocorrencia": "Observar a extração",
        "realizar": "Realizar o sorteio",
    }
    agora = _agora(_abrir(client, certame))
    acoes = {da_tela[f] for f in re.findall(r"/sorteio/(\w+)\"", agora)}
    assert acoes == {ato for ato in _suas(certame) if ato in da_tela.values()}
    assert ("Nada depende de você" in agora) == (not acoes)


def test_a_providencia_chega_ao_lugar_do_ato(certame, client):
    """FR-4915, FR-4762: o endereço de cada providência existe na tela, uma vez."""
    _fixar(client, certame, "")
    _observar(certame)
    corpo = _abrir(client, certame)
    [perfil] = a.do_edital(certame["edital"], presidente()).perfis
    pontos = {
        p.tipo: p for p in perfil.pontos if p.marco and p.tipo in (a.RELACAO, a.SEMENTE, a.SORTEIO)
    }
    destinos = [
        pontos[a.SORTEIO].celula(None).url,
        pontos[a.RELACAO].celula(LISTA_PPI).url,
        pontos[a.SEMENTE].celula(None).url,
    ]
    for destino in destinos:
        ident = destino.rsplit("#", 1)[1]
        assert corpo.count(f'id="{ident}"') == 1, ident
    for ident in ("titulo-recortes", "titulo-ocorrencia", "titulo-execucao", "titulo-resultado"):
        assert corpo.count(f'id="{ident}"') == 1, ident


# --- regressões da revisão do PR #452 ----------------------------------------------------------


def test_depois_de_sortear_a_cota_a_mensagem_e_a_abertura_sao_da_cota(certame, client):
    """Achado 1: o desfecho do sorteio não trazia a lista, e a tela lia a ampla — "Ver a ordem
    sorteada" apontava para a ordem da ampla, e era ela que abria."""
    from processo_seletivo.interface.views import _com_a_lista_da_relacao
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados

    _fixar(client, certame, "")
    _fixar(client, certame, LISTA_PPI)
    _observar(certame)
    _sortear(client, certame, "")

    retorno = _sortear(client, certame, LISTA_PPI).content.decode()
    ancora = a.ancora_da_ordem(LISTA_PPI)

    mensagem = retorno.split('<p class="sucesso"', 1)[1].split("</p>", 1)[0]
    assert f'href="#{ancora}"' in mensagem
    assert _bloco(retorno, ancora).split(">", 1)[0].endswith(" open")
    assert not _bloco(retorno, a.ancora_da_ordem("")).split(">", 1)[0].endswith(" open")

    # A anulação usa o mesmo caminho: a lista vem da relação que o comando gravou.
    ppi = RelacaoDeHabilitados.objects.get(lista_id=LISTA_PPI)
    assert _com_a_lista_da_relacao({"relacao": str(ppi.id)})["listaId"] == LISTA_PPI
    ampla = RelacaoDeHabilitados.objects.get(lista_id=None)
    assert _com_a_lista_da_relacao({"relacao": str(ampla.id)})["listaId"] == ""


def test_com_congelar_como_a_vez_sortear_a_outra_continua_no_cartao_dela(certame, client):
    """Achados 4 e 5: a ampla congelada e a semente obtida, a PPI por congelar. O botão de sortear a
    ampla existe, como antes, sem o peso da ação da vez."""
    _fixar(client, certame, "")
    _observar(certame)

    corpo = _abrir(client, certame)
    assert "passo-agora" in _cartoes(corpo)[0][0], "a PPI por congelar"
    assert "/sorteio/realizar" not in _agora(corpo)
    assert 'class="acao" aria-label="Realizar o sorteio' in _bloco(corpo, "sorteio-ampla")
