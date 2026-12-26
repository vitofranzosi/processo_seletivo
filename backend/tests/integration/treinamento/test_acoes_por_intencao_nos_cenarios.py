"""O cartão "Precisa fazer outra coisa?" nos cenários de treinamento (198, US4, SC-3805, SC-3806).

Os cenários e os papéis são os do quickstart da `198`: C13 (quem elabora e a presidência sem papel
na unidade), C02 (Gestor e avaliador) e C14 (Gestor). Cada caso monta **um** cenário pelo comando
de carga (dois no mesmo banco colidem) e lê a página do Edital como cada pessoa a lê, no HTML: o que
o cartão promete é sobre o que chega ao navegador.
"""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from processo_seletivo.interface import acoes
from processo_seletivo.processos.models import Edital
from processo_seletivo.treinamento import construcao as k
from processo_seletivo.treinamento.models import CenarioDeTreinamento
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.treinamento import carregar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

PAPEIS = {
    "Elaborador": (k.ELABORACAO, ["elaborador"]),
    "presidência": (k.PRESIDENCIA, []),
    "Gestor": (k.GESTAO, ["gestor"]),
    "avaliação": (k.AVALIACAO_1, []),
}
CORRIGIR = "Corrigir o Edital ou mudar uma data"


@pytest.fixture
def cenario(treinamento):
    treinamento.INTERFACE_SELETOR_IDENTIDADE = True

    def montar(codigo):
        saida = carregar(codigo, autoridade=str(AUTORIDADE_DA_SUITE))
        assert f"{codigo}  CRIADO" in saida, saida
        manifesto = CenarioDeTreinamento.objects.get(codigo=codigo)
        return Edital.objects.get(processo=manifesto.processo)

    return montar


def abrir(client, edital, papel):
    identificar(client, *PAPEIS[papel])
    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    assert resposta.status_code == 200, (papel, resposta.status_code)
    return resposta


def cartao(resposta):
    """O cartão, ou `""` quando ele não chega ao HTML."""
    texto = resposta.content.decode()
    if 'id="outra-coisa"' not in texto:
        return ""
    return texto.split('id="outra-coisa"', 1)[1].split("</section>", 1)[0]


def administracao(resposta):
    return resposta.content.decode().split('id="administracao"', 1)[1]


def conferir_um_lugar_so(resposta):
    """FR-10023: todo link do cartão some de "Ações e consultas" e de "Interromper o Edital".

    "Documentos publicados" fica fora, de propósito: a lista dos comunicados dele é o documento
    publicado (192, FR-9466), e não a ação de informar.
    """
    intencoes = resposta.context["intencoes"]
    resto = administracao(resposta)
    resto = resto.split("<h3>Ações e consultas do Edital</h3>", 1)[1].split("<h3>Quem atuou</h3>")
    resto = resto[0] + resto[1].split('class="cc-pagina-anterior"', 1)[0]
    for intencao in intencoes.intencoes:
        for linha in intencao.linhas:
            if linha.url:
                assert f'href="{linha.url}"' not in resto, linha.rotulo


def test_c13_quem_elabora_acha_a_retificacao_pela_intencao(client, cenario):
    """User Story 4, cenário 1: o cartão tem a linha, com link para a Retificação."""
    edital = cenario("C13")

    resposta = abrir(client, edital, "Elaborador")

    retificar = reverse("interface:retificar", args=[edital.id])
    bloco = cartao(resposta)
    assert f'<a href="{retificar}">{CORRIGIR}</a>' in bloco
    assert "por Retificação: homologada e publicada antes de valer" in bloco
    # Depois do detalhe da fase, na coluna dele, e antes do resto da página (225, FR-12760).
    texto = resposta.content.decode()
    assert texto.index('id="agora-titulo"') < texto.index('id="detalhe-titulo"')
    assert texto.index('id="detalhe-titulo"') < texto.index('id="outra-coisa"')
    assert texto.index('id="outra-coisa"') < texto.index('id="administracao"')
    # Quem elabora não conduz: nenhuma linha em texto (Q-OP-1).
    assert "cc-intencao-texto" not in bloco
    conferir_um_lugar_so(resposta)


def presidir(edital):
    """A presidência no C13, que nasce sem comissão (a carga não a constitui: ninguém preside).

    O quickstart e a validação pedem "a presidência sem papel na unidade" no C13; o caso a dá pelo
    mesmo comando que a carga dos outros cenários usa, pelo Gestor.
    """
    from processo_seletivo.comissoes.application.comissao import adicionar_membro
    from processo_seletivo.comissoes.domain.funcoes import Funcao

    adicionar_membro(
        actor=k.ator(k.GESTAO, edital.institution_scope),
        processo_id=edital.processo_id,
        identity_subject=k.PRESIDENCIA,
        funcao=Funcao.PRESIDENTE,
        idempotency_key="198-presidencia-no-c13",
        correlation_id="198-presidencia-no-c13",
    )


def test_c13_sem_comissao_a_presidencia_nao_ve_o_cartao(client, cenario):
    """Sem vínculo, `treino.presidencia` não conduz este Edital nem pratica nada: o cartão some."""
    edital = cenario("C13")

    assert cartao(abrir(client, edital, "presidência")) == ""


def test_c13_a_presidencia_sem_papel_le_quem_pode_sem_link(client, cenario):
    """Q-OP-1, FR-10020: em texto, com o papel, sem nomear permissão; só o que o estado admite."""
    edital = cenario("C13")
    presidir(edital)

    resposta = abrir(client, edital, "presidência")

    bloco = cartao(resposta)
    retificar = reverse("interface:retificar", args=[edital.id])
    assert retificar not in bloco
    assert f'<span class="cc-intencao-texto">{CORRIGIR}</span>' in bloco
    assert acoes.QUEM_RETIFICA in bloco
    # As inscrições abertas: a suspensão cabe, e é do Gestor.
    assert '<span class="cc-intencao-texto">Suspender as inscrições</span>' in bloco
    assert acoes.QUEM_SUSPENDE in bloco
    assert acoes.QUEM_ENCERRA in bloco
    assert "permiss" not in bloco.lower()
    # A presidência escreve e publica comunicado pelo vínculo: é link. Avisar também é dela, mas
    # o C13 não tem resultado publicado nem chamada: nada a avisar, e a linha some (21/12).
    assert f'href="{reverse("interface:comunicados", args=[edital.id])}"' in bloco
    assert "Aviso aos candidatos" not in bloco
    conferir_um_lugar_so(resposta)


def test_c02_o_gestor_e_o_avaliador(client, cenario):
    """User Story 4, cenários 2 e 5; quickstart: inscrições (3), suspender, encerrar por último."""
    edital = cenario("C02")

    resposta = abrir(client, edital, "Gestor")

    bloco = cartao(resposta)
    inscricoes = reverse("interface:inscricoes", args=[edital.id])
    suspender = reverse("interface:suspender-inscricoes", args=[edital.id])
    assert f'<a href="{inscricoes}">Ver as inscrições recebidas (3)</a>' in bloco
    assert f'<a href="{suspender}">Suspender as inscrições</a>' in bloco
    assert "Retomar as inscrições" not in bloco
    # O Gestor não escreve comunicado: a linha diz quem escreve (Q-OP-1), e o canal continua
    # (FR-10016; revisão do #661).
    assert (
        '<span class="cc-intencao-texto">Comunicados na página do Edital</span> '
        '<span class="cc-intencao-detalhe">informação pública, para todos</span>'
    ) in bloco
    assert acoes.QUEM_COMUNICA in bloco
    # Inscrições abertas: nada a avisar, e o aviso sai do cartão (decisão de 21/12, FR-10018); a
    # consulta do histórico dos avisos continua em "Ações e consultas".
    avisos = f'href="{reverse("interface:avisos-do-edital", args=[edital.id])}"'
    assert "Aviso aos candidatos" not in bloco
    assert avisos in administracao(resposta)
    # Encerrar e cancelar por último, em peso fraco, levando à tela de cada ato (UX-1702, D-006).
    assert bloco.rindex('class="cc-intencao fraca"') > bloco.index("Suspender as inscrições")
    assert f'href="{reverse("interface:ato", args=[edital.id, "encerrar"])}"' in bloco
    assert "botao" not in bloco
    # Nada foi deixado em "Interromper o Edital", e nada se repete (FR-10023).
    assert '<details class="cc-terminais">' not in resposta.content.decode()
    conferir_um_lugar_so(resposta)

    avaliador = abrir(client, edital, "avaliação")
    assert cartao(avaliador) == ""
    assert not avaliador.context["intencoes"]


def test_c02_com_as_chaves_desligadas_as_linhas_somem(client, cenario, settings):
    """Quickstart, última linha; FR-10018: nada desabilitado no lugar, nem em texto."""
    edital = cenario("C02")
    settings.SUSPENSAO_DAS_INSCRICOES = False
    settings.COMUNICADOS_DO_EDITAL = False
    settings.AVISOS_AOS_CANDIDATOS = False

    bloco = cartao(abrir(client, edital, "Gestor"))

    assert "Suspender as inscrições" not in bloco
    assert "Informar os candidatos" not in bloco
    assert "Comunicado do Edital" not in bloco
    assert "Ver as inscrições recebidas (3)" in bloco


def test_c14_o_gestor_encerra_e_nao_suspende(client, cenario):
    """Quickstart: o período acabou, e suspender não existe para este Edital agora."""
    edital = cenario("C14")

    resposta = abrir(client, edital, "Gestor")

    bloco = cartao(resposta)
    assert "Encerrar ou cancelar o Edital" in bloco
    assert "A tela de cada um mostra antes o que ainda está em aberto." in bloco
    # O resultado definitivo está publicado: há o que avisar, e o aviso é do Gestor (21/12).
    avisos = reverse("interface:avisos-do-edital", args=[edital.id])
    assert f'<a href="{avisos}">Avisos por e-mail aos candidatos</a>' in bloco
    assert "Suspender as inscrições" not in bloco
    assert "Retomar as inscrições" not in bloco
    # A suspensão sem o que suspender continua onde estava, desabilitada com o motivo (FR-10018),
    # e a lista se anuncia pelo que contém, e não por encerrar e interromper (revisão do #661).
    texto = resposta.content.decode()
    assert [a.chave for a in resposta.context["grupo"].terminais] == ["suspender"]
    recolhido = texto.split('<details class="cc-terminais">', 1)[1].split("</details>", 1)[0]
    assert 'aria-label="O que não cabe agora"' in recolhido
    assert 'aria-disabled="true"' in recolhido and "Encerrar" not in recolhido
    conferir_um_lugar_so(resposta)


def _consultas_com_e_sem_o_cartao(client, edital, papel, monkeypatch):
    from processo_seletivo.interface import centro_do_edital

    identificar(client, *PAPEIS[papel])
    url = reverse("interface:detalhe", args=[edital.id])
    client.get(url)  # a primeira leitura aquece o que é de processo, e não da página

    with CaptureQueriesContext(connection) as com_o_cartao:
        client.get(url)
    vazio = acoes.PorIntencao((), frozenset(), frozenset())
    with monkeypatch.context() as m:
        m.setattr(centro_do_edital, "_por_intencao", lambda leitura: vazio)
        with CaptureQueriesContext(connection) as sem_o_cartao:
            client.get(url)
    return com_o_cartao, sem_o_cartao


#: A única consulta que o cartão acrescenta: "há o que avisar?" (FR-10017, SC-3806, 21/12).
TABELAS_DO_AVISO = ("divulgacao_publicacaoresultado", "convocacao_comunicacaoemitida")


def _do_aviso(consultas):
    """As consultas de "há o que avisar?": `EXISTS` (o `SELECT 1 AS "a" … LIMIT 1` do Django) às
    tabelas que ela lê. Pela forma e pela tabela, e não pelo SQL inteiro, que muda de literal a cada
    requisição; e não pela posição, porque a página lê as mesmas tabelas por outros caminhos
    (`resumo_dos_marcos`, a convocação), com outra forma (revisão do #661)."""
    return [
        q["sql"]
        for q in consultas.captured_queries
        if q["sql"].startswith('SELECT 1 AS "a"')
        and any(f'"{tabela}"' in q["sql"] for tabela in TABELAS_DO_AVISO)
    ]


def _a_mais(com, sem):
    """O que o cartão acrescentou: sem ele não há pergunta do aviso, e o que sobra é só ela."""
    assert _do_aviso(sem) == [], _do_aviso(sem)
    do_aviso = _do_aviso(com)
    assert len(com) - len(sem) == len(do_aviso), do_aviso
    return do_aviso


def test_o_cartao_so_acrescenta_a_pergunta_do_aviso(client, cenario, monkeypatch):
    """SC-3806: para quem pratica o que o cartão mostra, o Centro custa o mesmo com e sem ele,
    salvo "há o que avisar?" — no C02, sem resultado nem chamada, as duas consultas `EXISTS`."""
    com, sem = _consultas_com_e_sem_o_cartao(client, cenario("C02"), "Gestor", monkeypatch)

    assert len(_a_mais(com, sem)) == 2


def test_com_resultado_publicado_a_pergunta_do_aviso_e_uma(client, cenario, monkeypatch):
    """SC-3806: achado o resultado, a pergunta da chamada nem é feita."""
    com, sem = _consultas_com_e_sem_o_cartao(client, cenario("C14"), "Gestor", monkeypatch)

    (consulta,) = _a_mais(com, sem)
    assert '"divulgacao_publicacaoresultado"' in consulta


def test_nem_para_a_presidencia_que_nao_suspende(client, cenario, monkeypatch):
    """SC-3806, para quem conduz sem suspender: a linha "O Gestor da unidade suspende" pergunta
    se a suspensão cabe, e a resposta sai do que a página já leu — a suspensão aberta, do
    histórico; a versão vigente, da memória da requisição (revisão do #661). O que sobra é só a
    pergunta do aviso, que é dela também."""
    edital = cenario("C13")
    presidir(edital)

    com, sem = _consultas_com_e_sem_o_cartao(client, edital, "presidência", monkeypatch)

    assert len(_a_mais(com, sem)) == 2
