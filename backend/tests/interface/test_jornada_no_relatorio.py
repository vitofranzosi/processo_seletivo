"""A seção "Jornada de inscrição" do Relatório do Edital: as frases, as omissões e a porta (266)."""

import re
import uuid
from datetime import datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface.jornada_de_inscricao import duracao
from processo_seletivo.jornada_de_inscricao.leitura import arredondar
from processo_seletivo.jornada_de_inscricao.models import (
    Comeco,
    JornadaDeInscricao,
    PassoPerdido,
)
from tests.fixtures.relatorio import REFERENCIA, REFERENCIA_ABERTA, ZONA, montar_cenario
from tests.integration.relatorio.conftest import ler
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db


def medir(edital, *, paradas=(), so_as_primeiras=None):
    """Dá clique a cada inscrição do cenário, e acrescenta quem parou antes.

    `paradas` é `[(quantas, até onde, começo)]`, na primeira vaga do Edital.
    """
    inscricoes = list(Inscricao.objects.filter(edital=edital).order_by("created_at"))
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=edital,
            perfil_id=inscricao.profile_id,
            pessoa=inscricao.identity_subject,
            comeco=Comeco.PRIMEIRO_ACESSO,
            clicou_em=inscricao.created_at - timedelta(minutes=12),
            movimento_em=inscricao.created_at,
        )
        for inscricao in inscricoes[:so_as_primeiras]
    )
    passos = ("clicou_em", "email_em", "codigo_em", "cadastro_em")
    vaga = inscricoes[0].profile_id
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=edital,
            perfil_id=vaga,
            comeco=comeco,
            movimento_em=timezone.now(),
            **{passo: timezone.now() for passo in passos[: ate + 1]},
        )
        for quantas, ate, comeco in paradas
        for _ in range(quantas)
    )


PARADAS = [(4, 0, ""), (4, 1, ""), (9, 2, Comeco.PRIMEIRO_ACESSO), (3, 3, Comeco.COMPLETO)]


def secao(client, edital):
    identificar(client, "gustavo.gestor", ["gestor"])
    html = client.get(reverse("interface:relatorio-do-edital", args=[edital.id])).content.decode()
    achada = re.search(r'<section class="[^"]*jornada-de-inscricao.*?</section>', html, re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", achada.group()).split()) if achada else None


def test_encerradas_a_secao_diz_quanto_se_concluiu_e_onde_se_para(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    lida = secao(client, cenario.edital)

    assert "62 Jornadas iniciadas desde o primeiro clique em “Inscrever-se”" in lida
    assert "38 Jornadas concluídas chegaram ao envio da inscrição" in lida
    assert "61% Taxa de conclusão 38 de 62 jornadas" in lida
    assert (
        "Principal ponto de interrupção 9 jornadas confirmaram o código e não completaram "
        "o cadastro." in lida
    )
    assert "Não avançaram" in lida and "Ainda nesta etapa" not in lida
    assert "Completaram o cadastro 45 73% 3" in lida
    assert lida.count("já ter o cadastro completo") == 1, "a observação é uma só"
    assert "São jornadas, e não pessoas" in lida
    assert "Canceladas 0 de 38 (0%)" in lida
    assert "Com inscrição ativa ao fim das inscrições 38 de 62 jornadas iniciadas (61%)" in lida


def test_abertas_ninguem_parou(client, seletor_ligado, monkeypatch):
    cenario = montar_cenario(final="aberto")
    monkeypatch.setattr("django.utils.timezone.now", lambda: REFERENCIA_ABERTA)
    medir(cenario.edital, paradas=PARADAS)
    lida = secao(client, cenario.edital)

    assert "Taxa de conclusão até agora" in lida
    assert "Ainda nesta etapa" in lida and "Não avançaram" not in lida
    assert "interrupção" not in lida
    assert "quem ainda não enviou pode voltar e enviar" in lida


def test_a_barra_leva_a_largura_em_atributo_e_com_ponto(client, seletor_ligado):
    """`style` é recusado pela política de conteúdo, e "61,3" não é número para o SVG."""
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    identificar(client, "gustavo.gestor", ["gestor"])
    html = client.get(
        reverse("interface:relatorio-do-edital", args=[cenario.edital.id])
    ).content.decode()
    assert 'width="100.0"' in html and 'width="61.3"' in html
    assert "style=" not in html


def test_o_empate_diz_os_dois_pontos_e_tres_nenhum(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital, paradas=[(6, 0, ""), (6, 2, Comeco.PRIMEIRO_ACESSO)])
    lida = secao(client, cenario.edital)
    assert "Principais pontos de interrupção 6 jornadas clicaram" in lida
    assert "6 jornadas confirmaram o código" in lida

    JornadaDeInscricao.objects.filter(pessoa="").delete()
    medir_so = [(6, 0, ""), (6, 1, ""), (6, 2, Comeco.PRIMEIRO_ACESSO)]
    JornadaDeInscricao.objects.all().delete()
    medir(cenario.edital, paradas=medir_so)
    assert "interrupção" not in secao(client, cenario.edital)


def test_a_vaga_pequena_que_perdeu_muita_gente_aparece(client, seletor_ligado):
    cenario = montar_cenario(tecnicos=3)
    medir(cenario.edital, paradas=PARADAS)
    lida = secao(client, cenario.edital)
    assert "Com inscrição ativa Taxa Professor de Informática 28 26 93%" in lida
    assert "Técnico de Laboratório 25 3 12%" in lida, "as três já são públicas, e o resto parou"
    # E o Edital inteiro continua dito, como nas outras contagens do relatório.
    assert "Jornadas iniciadas" in lida


def test_o_edital_pequeno_so_diz_que_omite(client, seletor_ligado, monkeypatch):
    cenario = montar_cenario(final="aberto", maximo=3)
    monkeypatch.setattr("django.utils.timezone.now", lambda: REFERENCIA_ABERTA)
    medir(cenario.edital, paradas=[(1, 0, "")])
    assert secao(client, cenario.edital) == (
        "Jornada de inscrição Detalhe omitido: menos de 5 inscrições neste Edital."
    )


def test_o_grupo_pequeno_de_comeco_nao_aparece_nem_por_subtracao(client, seletor_ligado):
    """Quem não se identificou é clique menos código, e está na tabela de cima: o complemento é
    outro grupo. A observação das etapas dispensadas não diz quantos."""
    cenario = montar_cenario()
    medir(cenario.edital, paradas=[*PARADAS, (6, 2, Comeco.INCOMPLETO)])
    lida = secao(client, cenario.edital)
    assert "Já tinha o cadastro completo Detalhe omitido: menos de 5 jornadas neste grupo" in lida
    assert (
        "cadastro incompleto Detalhe omitido para que o do grupo pequeno não se deduza do total"
        in lida
    )
    assert "Não chegaram a se identificar 8 0 0% —" in lida
    assert "já ter o cadastro completo. " in lida


def test_os_tempos_dizem_o_que_sao_e_que_pausas_contam(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital)
    lida = secao(client, cenario.edital)
    ordem = ["Identificação e cadastro", "Preenchimento da inscrição", "Tempo total de inscrição"]
    onde = [lida.index(f"{rotulo} ") for rotulo in ordem]
    assert onde == sorted(onde)
    assert "inclui todas as pausas" in lida
    assert "não precisam somar o total" in lida
    assert "já estar conectado" not in lida, "ninguém foi dispensado de etapa nenhuma"


def test_o_perfil_retirado_entra_na_conta(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    JornadaDeInscricao.objects.filter(comeco=Comeco.COMPLETO).update(perfil_id=uuid.uuid4())
    lida = secao(client, cenario.edital)
    assert "Perfis retirados do Edital Detalhe omitido: poucas jornadas neste perfil" in lida
    assert "Detalhe omitido para que o de perfil com poucas jornadas" in lida


def test_no_edital_cancelado_quem_interrompeu_foi_o_edital(client, seletor_ligado, monkeypatch):
    cenario = montar_cenario(final="aberto")
    monkeypatch.setattr("django.utils.timezone.now", lambda: REFERENCIA_ABERTA)
    medir(cenario.edital, paradas=PARADAS)
    type(cenario.edital).objects.filter(pk=cenario.edital.pk).update(status="CANCELADO")
    lida = secao(client, cenario.edital)
    assert "O Edital foi cancelado, e cada jornada ficou onde estava." in lida
    assert "Não avançaram" in lida
    for falso in ("continuam", "até agora", "interrupção", "Ainda nesta etapa"):
        assert falso not in lida


def test_suspensas_a_frase_e_a_da_retomada():
    from types import SimpleNamespace

    from processo_seletivo.interface.jornada_de_inscricao import _notas

    lido = SimpleNamespace(
        abertas=1, medidas=1, dispensadas=(0,), perdas=SimpleNamespace(quantas=0)
    )
    notas = _notas(lido, SimpleNamespace(periodo_suspenso=True), True, False)
    assert notas[0].startswith("As inscrições estão suspensas. Com a retomada,")


def perder(edital, quantos, *dias):
    PassoPerdido.objects.bulk_create(
        PassoPerdido(
            edital=edital,
            passo="clicou",
            ocorrido_em=datetime(2026, 8, dias[n % len(dias)], 15).replace(tzinfo=ZONA),
        )
        for n in range(quantos)
    )


def test_poucos_passos_perdidos_se_dizem_ao_lado_dos_numeros(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    perder(cenario.edital, 3, 12, 14)
    lida = secao(client, cenario.edital)
    assert "61% Taxa de conclusão" in lida
    assert (
        "Por falha do GPS, 3 passos não foram gravados entre 12/08/2026 e 14/08/2026, e os números "
        "podem estar incompletos." in lida
    )


def test_muitos_passos_perdidos_tiram_a_taxa_ainda_com_cobertura_cheia(client, seletor_ligado):
    """Quem teve o clique perdido e nunca abriu a inscrição não aparece na cobertura."""
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    perder(cenario.edital, 4, 12)
    assert secao(client, cenario.edital) == (
        "Jornada de inscrição Por falha do GPS, 4 passos não foram gravados em 12/08/2026, e os "
        "números podem estar incompletos. A taxa não se calcula."
    )


@pytest.mark.parametrize("aberto", [True, False])
def test_com_todos_os_cliques_perdidos_nao_se_diz_que_ninguem_clicou(selecao, aberto):
    from types import SimpleNamespace

    from processo_seletivo.interface.jornada_de_inscricao import montar

    relatorio = SimpleNamespace(edital=selecao, periodo_aberto=aberto)
    ninguem = montar(relatorio)
    assert (ninguem.aviso if ninguem else None) == (
        "Ninguém clicou em “Inscrever-se” até agora." if aberto else None
    )
    perder(selecao, 3, 12)
    assert montar(relatorio).aviso.startswith(
        "Por falha do GPS, 3 passos não foram gravados em 12/08/2026"
    )


def test_sem_medicao_bastante_a_taxa_nao_se_calcula(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital, so_as_primeiras=20)
    lida = secao(client, cenario.edital)
    assert "A medição alcançou 20 das 42 inscrições abertas." in lida
    assert "%" not in lida


def test_edital_de_antes_da_medicao_o_diz(client, seletor_ligado):
    cenario = montar_cenario()
    assert "A jornada deste Edital não foi medida" in secao(client, cenario.edital)


def test_desligada_e_sem_medicao_nao_ha_secao(client, seletor_ligado, settings):
    settings.JORNADA_DE_INSCRICAO = False
    assert secao(client, montar_cenario().edital) is None


def test_desligada_o_que_ja_se_mediu_continua(client, seletor_ligado, settings):
    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    settings.JORNADA_DE_INSCRICAO = False
    assert "62 Jornadas iniciadas" in secao(client, cenario.edital)


def test_o_pdf_nao_le_nem_traz_a_jornada():
    from processo_seletivo.interface import relatorio_do_edital

    cenario = montar_cenario()
    medir(cenario.edital, paradas=PARADAS)
    assert ler(cenario).jornada is not None

    class Enderecos:
        def __getattr__(self, _):
            return lambda *_, **__: ""

    montado = relatorio_do_edital.montar(cenario.edital, agora=REFERENCIA, enderecos=Enderecos())
    assert montado.jornada is None


@pytest.mark.parametrize(
    "minutos,texto",
    [
        (0, "menos de 3 minutos"),
        (2, "menos de 3 minutos"),
        (3, "cerca de 5 minutos"),
        (59, "cerca de 1 hora"),
        (89, "cerca de 1 hora"),
        (150, "cerca de 3 horas"),
        (47 * 60, "cerca de 47 horas"),
        (48 * 60, "cerca de 2 dias"),
        (61 * 60, "cerca de 3 dias"),
    ],
)
def test_a_duracao_em_palavras(minutos, texto):
    assert duracao(arredondar(minutos)) == texto
