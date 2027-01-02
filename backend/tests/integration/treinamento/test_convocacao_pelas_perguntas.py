"""A convocação e os documentos, pelas perguntas de quem conduz, nos cenários da `134` (143).

**Os cenários são os do estudo de continuidade** (jornadas D e E): o C10, antes de convocar, com a
ampla apurada e a PPP ainda sem ordem — duas listas em estados diferentes —; o C11, com uma pessoa
em cada estado documental; e o C12, com três convocações e nada conferido. Um cenário por caso: a
carga custa perto de um minuto, e dois no mesmo banco colidem.

A distância na dobra se mede no navegador, e está em
`specs/143-convocacao-e-documentos/verificacao.md`.
As regras sem banco estão em `tests/unit/interface/test_conducao_da_convocacao.py`.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.application import documentos as servico
from processo_seletivo.ocupacao.application.selectors import apuracao_vigente
from processo_seletivo.processos.models import Edital
from processo_seletivo.treinamento import construcao as k
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures import documentos_da_convocacao as docs
from tests.fixtures.atendimento import endereco_da_pessoa, pagina_da_pessoa
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.treinamento import carregar, retomar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

PALAVRAS_DE_COMUNICACAO = re.compile(r"candidato (foi )?(avisad|comunicad|notificad)", re.I)


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
        assert f"{codigo}  CRIADO" in saida, saida
        manifesto = CenarioDeTreinamento.objects.get(codigo=codigo)
        return Edital.objects.get(processo=manifesto.processo), manifesto

    return montar


def _marco_da_convocacao(edital):
    from processo_seletivo.convocacao.models import Convocacao

    convocacao = Convocacao.objects.filter(edital=edital).first()
    return convocacao.marco_id


def _abrir(client, edital, marco_id, lista=None):
    caminho = reverse("interface:convocacao", args=[edital.id, marco_id])
    resposta = client.get(caminho + (f"?lista={lista}" if lista else ""))
    assert resposta.status_code == 200
    return resposta


def _linha(resposta, nome):
    return next(
        linha
        for linha in resposta.context["leitura"]["linhas"]
        if nome in linha["inscricao"]["nome"]
    )


def _cartao(client, convocacao):
    """Os atos da convocação, na página da pessoa (216)."""
    corpo, convocacao_id = pagina_da_pessoa(client, convocacao), convocacao.id
    inicio = corpo.index(f'id="convocacao-{convocacao_id}"')
    return corpo[inicio : corpo.index("</article>", inicio)]


def _acoes(resposta):
    """`{chave: Acao}` de "O que fazer agora" (263)."""
    return {acao.chave: acao for acao in resposta.context["agora"].acoes}


# ---------------------------------------------------------------------------------------------
# C10 — antes de convocar, com duas listas em estados diferentes
# ---------------------------------------------------------------------------------------------


def test_c10(client, cenario):
    edital, _ = cenario("C10")
    identificar(client, k.PRESIDENCIA, [])
    marco_id, ppp = _marco_e_ppp(edital)

    ampla = _abrir(client, edital, marco_id)
    corpo = ampla.content.decode()
    # FR-5000: o lugar do recorte, fora da migalha.
    assert f"Edital {edital.number}/{edital.year}" in corpo
    assert "Lista <strong>Ampla concorrência" in corpo
    # 263, FR-16700, FR-16704: a situação em uma frase, e o formulário da única ação no lugar dela.
    assert "3 vagas disponíveis." in corpo
    assert "Nenhuma pessoa foi convocada até o momento." in corpo
    assert ampla.context["agora"].principal == "titulares"
    assert "O que fazer agora" not in corpo and "Convocar os titulares num ato só" in corpo
    assert 'id="titulares"' in corpo
    # FR-5005 a FR-5007: os números da apuração, com os mesmos valores, e os das chamadas à parte.
    vigente = apuracao_vigente(
        edital=edital, perfil_id=_perfil(edital), marco_id=marco_id, lista_id=None
    )
    assert f"<li><strong>{vigente.ocupadas}</strong>Consideradas ocupadas na apuração</li>" in corpo
    assert f"<li><strong>{vigente.faltando}</strong>A ocupar na apuração</li>" in corpo
    assert "<li><strong>0</strong>Pessoas convocadas</li>" in corpo
    assert "não quer dizer convocada" in corpo
    # A conta vem sob demanda, e a fila também: há titulares a convocar (263, FR-16703, FR-16705).
    for secao in ("fila", "numeros"):
        assert re.search(rf'<details class="[^"]*" id="{secao}">', corpo), secao
    assert corpo.index('id="titulares"') < corpo.index('id="fila"') < corpo.index('id="numeros"')
    pedida = client.get(
        reverse("interface:convocacao", args=[edital.id, marco_id]) + "?abrir=fila"
    ).content.decode()
    assert re.search(r'<details class="[^"]*" id="fila" open>', pedida), "o servidor já a abre"

    # A outra lista, noutro estado: a PPP ainda não tem apuração, e não há quem convocar nela.
    reservada = _abrir(client, edital, marco_id, lista=ppp).content.decode()
    assert "Lista <strong>Pessoas pretas, pardas e indígenas" in reservada
    assert "Ainda não foi definido quem ocupa as vagas." in reservada
    assert "A convocação começa depois de definir quem ocupa as vagas." in reservada
    assert "não quer dizer convocada" not in reservada
    assert 'id="fila"' not in reservada, "a fila nasce da apuração"

    # Quem não convoca lê que há titulares esperando, por outro papel, e não "nenhum ato" (revisão
    # do #453, achado 3).
    identificar(client, "auditora-143", ["auditor"])
    leitura = _abrir(client, edital, marco_id).content.decode()
    assert "Nada depende de você nesta lista agora." in leitura
    assert "Com quem conduz a convocação: convocar 3 titulares." in leitura
    assert "Nenhuma ação pendente" not in leitura and "Conferir antes" not in leitura


def _marco_e_ppp(edital):
    from processo_seletivo.interface import conducao_do_marco
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=edital.id).content
    [perfil] = conteudo["profiles"]
    marco = perfil["classificationMilestones"][-1]
    recortes = conducao_do_marco.recortes_do_marco(conteudo, perfil)
    ppp = next(lista for lista, rotulo in recortes if lista and "PPP" in rotulo)
    return marco["id"], ppp


def _perfil(edital):
    from processo_seletivo.publicacoes.application.selectors import effective_version

    return effective_version(edital_id=edital.id).content["profiles"][0]["id"]


# ---------------------------------------------------------------------------------------------
# C11 — cada pessoa num estado documental; o aviso nos três momentos
# ---------------------------------------------------------------------------------------------


def test_c11(client, cenario, settings):
    edital, manifesto = cenario("C11")
    identificar(client, k.PRESIDENCIA, [])
    marco_id = _marco_da_convocacao(edital)

    resposta = _abrir(client, edital, marco_id)
    corpo = resposta.content.decode()
    alice, bernardo, cecilia = (
        _linha(resposta, nome)["convocacao"] for nome in ("C11-01", "C11-02", "C11-03")
    )

    # Quem é uma só abre a página dela (143, D-003; 216, FR-12151), e o aviso, que age no clique, o
    # diz no botão (263, UX-5202).
    acoes = _acoes(resposta)
    assert list(acoes) == ["a_conferir", "pendencia"]
    assert acoes["a_conferir"].url.startswith(endereco_da_pessoa(cecilia))
    assert acoes["a_conferir"].titulo == "Conferir os documentos de 1 convocação"
    assert acoes["pendencia"].imediata and acoes["pendencia"].verbo == "Enviar aviso agora"
    assert "3 pessoas convocadas para 3 vagas." in corpo
    assert "Todas estão no prazo de resposta; o primeiro prazo termina em" in corpo

    # O passo de cada chamada (FR-5011).
    assert "Aguardando o candidato enviar 2 documentos." in _cartao(client, alice)
    assert "Conferir os documentos</a>" in _cartao(client, cecilia)

    # Com o envio de avisos desligado — o padrão de produção —, nada oferece o gesto (revisão do
    # #453, achado 1): nem o cartão, nem o índice.
    settings.AVISOS_AOS_CANDIDATOS = False
    desligado = _abrir(client, edital, marco_id).content.decode()
    assert "O envio de avisos está desabilitado" in _cartao(client, bernardo)
    assert "envio de avisos desabilitado nesta instalação" in desligado
    assert "Enviar aviso agora" not in desligado
    settings.AVISOS_AOS_CANDIDATOS = True

    # Momento 1: a pendência registrada, sem aviso (FR-5017, FR-5018).
    cartao = _cartao(client, bernardo)
    assert "Pendência registrada em" in cartao
    assert "Nenhum aviso desde esta pendência" in cartao
    assert "O aviso pode ser pedido agora." in cartao
    assert '#avisar-pendencias">' in cartao
    assert not PALAVRAS_DE_COMUNICACAO.search(corpo)

    # Momento 2: o gesto da `134` grava, e não envia.
    chave = re.search(r'name="chave" value="([^"]+)-avisar-pendencias"', corpo).group(1)
    client.post(
        reverse("interface:avisar-pendencias", args=[edital.id, marco_id]),
        {"lista": "", "chave": f"{chave}-avisar-pendencias"},
    )
    cartao = _cartao(client, bernardo)
    # Os três grupos da situação do aviso (157, FR-6543): solicitado, ainda sem envio.
    assert "Aviso solicitado em" in cartao
    assert "aguardando envio" in cartao
    assert "pode ser pedido agora" not in cartao

    # Momento 3: o envio. **As tentativas gravadas fora da ordem do número** (revisão do #453,
    # achado 5): a segunda, aceita, antes da primeira, que falhou. O estado da `066` lê a última
    # pelo número; lida na ordem em que o banco a devolvesse, a tela diria "falha temporária".
    _tentativas_fora_de_ordem(bernardo)
    cartao = _cartao(client, bernardo)
    assert "Aviso enviado em" in cartao and "aceito pelo servidor de correio" in cartao
    assert "entregue" not in cartao

    # A página dos documentos da mesma pessoa: o lugar, a situação e as vizinhas (FR-5019 a
    # FR-5024).
    pagina = client.get(
        reverse("interface:documentos-da-convocacao", args=[edital.id, marco_id, bernardo.id])
    ).content.decode()
    assert "<dt>Perfil</dt>" in pagina and "<dt>Lista</dt>" in pagina
    assert "Situação desta convocação" in pagina
    assert "aceito pelo servidor de correio" in pagina
    assert "Pessoa 2 de 3" in pagina
    assert f"/convocacao/{alice.id}/documentos" in pagina
    assert f"/convocacao/{cecilia.id}/documentos" in pagina
    assert "Próxima com documento a conferir: Cecília" in pagina
    assert endereco_da_pessoa(bernardo) in pagina

    # O candidato reenvia: nova conferência, e o aviso não é oferecido.
    inscricao = bernardo.inscricao
    pendente = next(
        lido for lido in servico.leitura_da_chamada(bernardo).pedidos if lido.estado == "PENDENTE"
    )
    docs.apresentar(inscricao, bernardo, pendente.item.requisito_id, corpo=b"nova versao legivel")
    cartao = _cartao(client, bernardo)
    # Um nome só para o reenviado, no passo, na contagem do cartão e na página de documentos
    # (154, FR-6212, SC-2004; achado 23 do estudo da jornada final).
    assert "Conferir de novo: 1 documento reenviado — aguardando nova conferência." in cartao
    assert "· 1 reenviado — aguardando nova conferência" in cartao
    assert "O candidato reenviou o documento pendente em" in cartao
    assert "complementad" not in cartao.lower()
    assert "pode ser pedido agora" not in cartao
    pagina = client.get(
        reverse("interface:documentos-da-convocacao", args=[edital.id, marco_id, bernardo.id])
    ).content.decode()
    assert "<strong>1</strong>Reenviado — aguardando nova conferência</li>" in pagina
    assert pagina.count("Reenviado — aguardando nova conferência") == 2, "o item e a contagem"
    assert "complementad" not in pagina.lower()

    # Quem só consulta lê tudo, e nenhuma ação lhe é oferecida (FR-5012).
    identificar(client, "auditora-143", ["auditor"])
    leitura = _abrir(client, edital, marco_id).content.decode()
    assert "Com quem confere os documentos: conferir os documentos de 2 convocações" in leitura
    assert 'class="cc-providencia sua' not in leitura
    leitura += pagina_da_pessoa(client, cecilia)
    assert "Conferir os documentos</a>" not in leitura
    # O link dos documentos, que a página recusaria à auditoria, só aparece a quem confere
    # (revisão do #453, achado 4); o rótulo e as contagens continuam.
    assert "Documentos da convocação</a>" not in leitura
    assert "Documentos para conferir" in leitura
    assert '<form method="post"' not in leitura.split('id="chamadas"', 1)[1].split("</main>")[0]


def _tentativas_fora_de_ordem(convocacao):
    from django.utils import timezone

    from processo_seletivo.avisos.domain import nomes as avisos
    from processo_seletivo.avisos.models import (
        DestinatarioDoAviso,
        ResultadoDaTentativa,
        TentativaDeEnvio,
    )

    destinatario = DestinatarioDoAviso.objects.get(
        convocacao=convocacao, aviso__origem=avisos.PENDENCIA
    )
    agora = timezone.now()
    for numero, resultado in ((2, avisos.ACEITA), (1, avisos.FALHA_TEMPORARIA)):
        tentativa = TentativaDeEnvio.objects.create(
            destinatario=destinatario, numero=numero, iniciada_em=agora
        )
        ResultadoDaTentativa.objects.create(
            tentativa=tentativa, resultado=resultado, registrado_em=agora
        )


# ---------------------------------------------------------------------------------------------
# C12 — conferir tudo, e o desfecho a um clique
# ---------------------------------------------------------------------------------------------


def test_c12(client, cenario):
    edital, manifesto = cenario("C12")
    identificar(client, k.PRESIDENCIA, [])
    marco_id = _marco_da_convocacao(edital)
    resposta = _abrir(client, edital, marco_id)
    corpo = resposta.content.decode()
    assert _acoes(resposta)["a_conferir"].titulo == "Conferir os documentos de 3 convocações"
    # Os fragmentos da `139` continuam (FR-5009).
    assert 'id="chamadas"' in corpo

    primeira = resposta.context["leitura"]["linhas"][0]["convocacao"]
    ator = retomar(manifesto, autoridade=str(AUTORIDADE_DA_SUITE)).ator(k.PRESIDENCIA)
    for n, lido in enumerate(servico.leitura_da_chamada(primeira).pedidos):
        docs.conferir(ator, primeira, lido.item.requisito_id, "CONFORME", chave=f"c12-143-{n}")

    pagina = client.get(
        reverse("interface:documentos-da-convocacao", args=[edital.id, marco_id, primeira.id])
    ).content.decode()
    assert "Pronta para o desfecho" in pagina
    destino = re.search(
        r'<a class="acao acao-do-passo" href="([^"]+)">Registrar o desfecho desta convocação</a>',
        pagina,
    )
    assert destino and destino.group(1).startswith(endereco_da_pessoa(primeira)), pagina[:3000]

    assert client.get(destino.group(1)).status_code == 200
    acoes = _acoes(_abrir(client, edital, marco_id))
    cartao = _cartao(client, primeira)
    assert "Pronta para o desfecho" in cartao
    assert re.search(
        r'<details class="como-preencher desfecho-da-chamada acao-do-passo" open>', cartao
    )
    # A ação leva à conferência do lote, que alcança todas as prontas (251; 263).
    assert acoes["prontas"].titulo == "Confirmar 1 vaga"
    assert acoes["prontas"].url == reverse(
        "interface:confirmar-vagas-em-lote", args=[edital.id, marco_id]
    )
    # As outras duas, ainda a conferir, têm o desfecho recolhido, como antes.
    outra = _linha(resposta, "C12-02")["convocacao"]
    assert 'desfecho-da-chamada" >' not in _cartao(client, outra)
    assert " open>" not in _cartao(client, outra).split("Registrar desfecho", 1)[0][-200:]
