"""A jornada do Edital com menos de cinco inscrições ativas (271): o que se diz e o que se cala.

A prova da subtração é a página inteira. Acrescentar quem se inscreveu e cancelou não pode mudar uma
vírgula dela: se mudasse, alguém leria a mudança.
"""

import re
import uuid
from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.domain.periodo import FUTURO, Periodo
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import relatorio_do_edital
from processo_seletivo.jornada_de_inscricao.fechamento import fechar_as_paradas
from processo_seletivo.jornada_de_inscricao.models import JornadaDeInscricao
from processo_seletivo.processos.models import Edital
from tests.fixtures.jornada_de_inscricao import DOC, TEC, Pessoa, relogio_que_anda
from tests.interface.conftest import identificar
from tests.interface.test_fluxo import texto_do_pdf

pytestmark = pytest.mark.django_db(transaction=True)

PASSOS = ("clicou_em", "email_em", "codigo_em", "cadastro_em")
#: Quantas pararam em cada etapa antes de abrir o formulário: cinquenta ao todo.
PARARAM = (15, 10, 13, 12)


@pytest.fixture
def edital(selecao, settings, seletor_ligado):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    with relogio_que_anda():
        yield selecao


def parar(edital, quantas, ate, perfil=DOC):
    agora = timezone.now()
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=edital,
            perfil_id=perfil,
            movimento_em=agora,
            **dict.fromkeys(PASSOS[: ate + 1], agora),
        )
        for _ in range(quantas)
    )


def abrir(edital, quantas, perfil=DOC):
    """Quem abriu o formulário e não enviou, com o clique medido."""
    agora = timezone.now()
    contas = [f"rascunho-{uuid.uuid4()}" for _ in range(quantas)]
    Inscricao.objects.bulk_create(
        Inscricao(edital=edital, profile_id=perfil, identity_subject=conta, created_at=agora)
        for conta in contas
    )
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=edital,
            perfil_id=perfil,
            pessoa=conta,
            clicou_em=agora - timedelta(minutes=5),
            movimento_em=agora,
        )
        for conta in contas
    )


def montar(edital, *, ativas, abertas=70, pararam=PARARAM):
    for ate, quantas in enumerate(pararam):
        parar(edital, quantas, ate)
    for _ in range(ativas):
        Pessoa(edital).ate_abrir().enviar()
    abrir(edital, abertas - ativas)


def cancelar_de_todo_jeito(edital):
    """Na vaga com movimento e na que não tem nenhum; com o clique medido e sem ele."""
    for perfil in (DOC, TEC):
        Pessoa(edital).ate_abrir(perfil).enviar(perfil).cancelar(perfil)
        sem_clique = Pessoa(edital).ate_abrir(perfil).enviar(perfil).cancelar(perfil)
        JornadaDeInscricao.objects.filter(pessoa=sem_clique.conta.subject).delete()


#: O que a página diz depende do estado do Edital, e a promessa vale em todos.
def publicado(edital):
    return None


def encerrado(edital):
    return timedelta(days=400)


def cancelado(edital):
    Edital.objects.filter(pk=edital.pk).update(status="CANCELADO")


def ler(client, edital, rota, metodo, adiante=None):
    """A resposta, pedida sempre no mesmo instante; a entrada também, ou a sessão teria vencido."""
    # O fim do último segundo: às 23h59 em ponto, quem rodasse a suíte naquele minuto leria a página
    # de antes de o Edital ser publicado.
    instante = timezone.localtime().replace(hour=23, minute=59, second=59, microsecond=999999)
    instante += adiante or timedelta()
    with mock.patch("django.utils.timezone.now", return_value=instante):
        identificar(client, "gustavo.gestor", ["gestor"])
        resposta = getattr(client, metodo)(reverse(f"interface:{rota}", args=[edital.id]))
    assert resposta.status_code == 200
    return resposta


def pagina(client, edital, adiante=None):
    """O texto da página inteira."""
    html = ler(client, edital, "relatorio-do-edital", "get", adiante).content.decode()
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def secao(client, edital):
    return pagina(client, edital).split("Jornada de inscrição ", 1)[1]


@pytest.mark.parametrize("ativas,taxa", [(0, "0%"), (1, "1%"), (4, "3%")])
def test_as_perdas_aparecem_e_os_cancelamentos_nao_mudam_a_pagina(client, edital, ativas, taxa):
    montar(edital, ativas=ativas)
    antes = pagina(client, edital)
    lida = antes.split("Jornada de inscrição ", 1)[1]
    for trecho in (
        "Este Edital tem menos de 5 inscrições ativas.",
        "120 Jornadas iniciadas",
        f"{ativas} Com inscrição ativa",
        f"{taxa} Proporção com inscrição ativa {ativas} de 120 jornadas",
        "Informaram o e-mail 105 88% 10",
        "Confirmaram o código 95 79% 13",
        "Completaram o cadastro 82 68% 12",
        f"Abriram o formulário de inscrição 70 58% {70 - ativas}",
        f"Têm inscrição ativa {ativas} {taxa} —",
    ):
        assert trecho in lida
    for calado in ("Canceladas", "Quanto tempo", "Quem é novo", "Retomadas", "concluídas"):
        assert calado not in lida
    assert "Com menos de 5 inscrições, o relatório não diz se houve cancelamento." in antes

    cancelar_de_todo_jeito(edital)
    assert pagina(client, edital) == antes


@pytest.mark.parametrize("estado", [publicado, encerrado, cancelado])
@pytest.mark.parametrize(
    "montagem",
    [
        {"ativas": 4},
        # Sem ativa nem rascunho: a inscrição sem clique só poderia ser a cancelada.
        {"ativas": 0, "abertas": 0},
        {"ativas": 0, "abertas": 0, "pararam": (0, 0, 0, 0)},
        {"ativas": 1, "abertas": 2, "pararam": (1, 0, 0, 0)},
    ],
)
def test_em_nenhum_estado_a_pagina_denuncia_quem_cancelou(client, edital, montagem, estado):
    montar(edital, **montagem)
    adiante = estado(edital)
    antes = pagina(client, edital, adiante)
    Edital.objects.filter(pk=edital.pk).update(status="PUBLICADO")
    cancelar_de_todo_jeito(edital)
    estado(edital)
    assert pagina(client, edital, adiante) == antes


def test_fechadas_as_jornadas_a_pagina_tambem_nao_denuncia(client, edital):
    montar(edital, ativas=4)
    depois = timedelta(days=400)
    antes = pagina(client, edital, depois)
    cancelar_de_todo_jeito(edital)
    assert fechar_as_paradas(timezone.now() + depois)
    assert not JornadaDeInscricao.objects.filter(fechada=False).exists()
    assert pagina(client, edital, depois) == antes


def test_encerradas_a_interrupcao_aparece_tambem_no_edital_pequeno(client, edital):
    montar(edital, ativas=4)
    lida = pagina(client, edital, timedelta(days=400))
    assert "Principal ponto de interrupção 66 jornadas abriram o formulário e não" in lida
    assert "Não avançaram" in lida


def test_sem_cobertura_as_perdidas_de_quem_vale_ainda_contam(client, edital):
    """A cancelada, com o clique medido, não cobre a falta do rascunho que não teve."""
    montar(edital, ativas=2, abertas=40, pararam=(0, 0, 0, 0))
    JornadaDeInscricao.objects.filter(pessoa__startswith="rascunho-").first().delete()
    lida = pagina(client, edital)
    assert "Parte das inscrições não teve o clique medido" in lida
    assert "1 inscrição não teve" not in lida
    cancelar_de_todo_jeito(edital)
    assert pagina(client, edital) == lida


def test_antes_de_abrir_o_periodo_nao_se_fala_de_cancelamento(client, edital, monkeypatch):
    assert "houve cancelamento" in pagina(client, edital)
    monkeypatch.setattr(
        relatorio_do_edital, "periodo_de_inscricoes", lambda *_, **__: Periodo(FUTURO)
    )
    assert "houve cancelamento" not in pagina(client, edital)


def test_o_pdf_tambem_nao_denuncia(client, edital):
    def texto():
        resposta = ler(client, edital, "relatorio-do-edital-pdf", "post")
        # Cada emissão tem número próprio.
        return re.sub(r"missão nº \d+", "", " ".join(texto_do_pdf(resposta).split()))

    montar(edital, ativas=4)
    antes = texto()
    assert "não diz se houve cancelamento" in antes
    cancelar_de_todo_jeito(edital)
    assert texto() == antes


def test_com_cinco_ativas_o_relatorio_volta_a_dizer_tudo(client, edital):
    montar(edital, ativas=5)
    Pessoa(edital).ate_abrir().enviar().cancelar()
    inteira = pagina(client, edital)
    lida = inteira.split("Jornada de inscrição ", 1)[1]
    assert "121 Jornadas iniciadas" in lida
    assert (
        "6 Jornadas concluídas chegaram ao envio da inscrição, ainda que 1 cancelada depois" in lida
    )
    assert "Canceladas 1 de 6 (17%)" in lida
    assert "5 de 121 jornadas iniciadas" in lida
    assert "Tempo total de inscrição" in lida
    assert "1 inscrição foi cancelada pela titular" in inteira


def test_quatro_ativas_e_mais_de_cinco_concluidas_nao_viram_menos_de_cinco(client, edital):
    """Nove enviaram e cinco cancelaram: dizer "menos de 5 concluídas" seria falso, e dizer 9 ao
    lado de 4 contaria os cancelamentos."""
    montar(edital, ativas=4)
    for _ in range(5):
        Pessoa(edital).ate_abrir().enviar().cancelar()
    lida = secao(client, edital)
    assert "4 Com inscrição ativa o mesmo número do alto do relatório" in lida
    assert "concluída" not in lida and "menos de 5 jornadas" not in lida


def test_quem_cancelou_e_refaz_conta_como_quem_so_abriu(client, edital):
    """A página que o mostra com o rascunho novo é a mesma que mostraria um rascunho qualquer."""
    montar(edital, ativas=2)
    Pessoa(edital).ate_abrir().enviar().cancelar().clicar()
    refazendo = pagina(client, edital)
    assert "71 59% 69" in refazendo
    assert "Outras 69 iniciadas e não enviadas" in refazendo

    Pessoa(edital).ate_abrir().enviar().cancelar().clicar().enviar()
    assert "3 Com inscrição ativa" in pagina(client, edital), "a reinscrição é uma jornada ativa"


@pytest.mark.parametrize("com_canceladas", [False, True])
def test_com_pouca_gente_a_secao_so_diz_que_omite(client, edital, com_canceladas):
    montar(edital, ativas=4, abertas=6, pararam=(2, 0, 0, 0))
    if com_canceladas:
        Pessoa(edital).ate_abrir().enviar().cancelar()
    assert secao(client, edital).startswith("Detalhe omitido: menos de 5 inscrições neste Edital. ")


def test_a_cobertura_ruim_do_edital_pequeno_nao_diz_quantas(client, edital):
    montar(edital, ativas=1)
    JornadaDeInscricao.objects.exclude(pessoa="").delete()
    lida = secao(client, edital)
    assert lida.startswith("A medição não alcançou inscrições suficientes.")
    assert "70" not in lida.split("Datas principais")[0]


def test_a_vaga_de_poucas_inscricoes_e_muita_desistencia_aparece(client, edital):
    """A omissão por vaga olhava só para as enviadas, e calava justamente a vaga com mais perdas."""
    montar(edital, ativas=6, abertas=20, pararam=(0, 0, 0, 0))
    parar(edital, 30, 0, TEC)
    Pessoa(edital).ate_abrir(TEC).enviar(TEC)
    antes = secao(client, edital)
    assert "31 1 3%" in antes and "20 6 30%" in antes
    assert "Quem cancelou e não se inscreveu de novo não entra nesta tabela." in antes

    Pessoa(edital).ate_abrir(TEC).enviar(TEC).cancelar(TEC)
    depois = secao(client, edital)
    assert "31 1 3%" in depois, "de que vaga foi o cancelamento, a tabela não diz"
    assert "Canceladas 1 de 8" in depois


def test_a_vaga_de_pouco_movimento_leva_outra_junto(client, edital):
    montar(edital, ativas=6, abertas=20, pararam=(0, 0, 0, 0))
    Pessoa(edital).ate_abrir(TEC).enviar(TEC)
    lida = secao(client, edital)
    assert "Por perfil de vaga" not in lida, "com duas vagas, a omissão de uma entregaria a outra"
