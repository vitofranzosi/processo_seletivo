"""A seção "Jornada de inscrição" do Relatório do Edital: as frases, as omissões e a porta (266)."""

import re
import uuid
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface.jornada_de_inscricao import _ate_o_envio, duracao
from processo_seletivo.jornada_de_inscricao.leitura import (
    FAIXAS,
    Grupo,
    Numeros,
    mediana,
    minutos_ate,
    numeros,
)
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
    assert "Não chegaram a se identificar 8 0 0%" in lida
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
        "Até agora, nenhuma jornada a mostrar." if aberto else None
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


def _levou(minutos=0, segundos=0, horas=0, dias=0):
    return timedelta(days=dias, hours=horas, minutes=minutos, seconds=segundos)


@pytest.mark.parametrize(
    "levou,guardado,texto",
    [
        (_levou(0, 0), 1, "até 1 minuto"),
        (_levou(1, 59), 2, "até 2 minutos"),
        (_levou(2, 0), 2, "até 2 minutos"),
        (_levou(2, 1), 3, "até 3 minutos"),
        (_levou(3, 0), 3, "até 3 minutos"),
        (_levou(3, 1), 4, "até 4 minutos"),
        (_levou(4, 59), 5, "até 5 minutos"),
        (_levou(5, 0), 5, "até 5 minutos"),
        (_levou(5, 1), 10, "até 10 minutos"),
        (_levou(5, 59), 10, "até 10 minutos"),
        (_levou(7, 59), 10, "até 10 minutos"),
        (_levou(10, 0), 10, "até 10 minutos"),
        (_levou(10, 1), 15, "até 15 minutos"),
        (_levou(15, 0), 15, "até 15 minutos"),
        (_levou(15, 1), 20, "até 20 minutos"),
        (_levou(30, 0), 30, "até 30 minutos"),
        (_levou(30, 1), 35, "até 35 minutos"),
        (_levou(60, 0), 60, "até 1 hora"),
        (_levou(60, 1), 120, "até 2 horas"),
        (_levou(horas=24), 1440, "até 24 horas"),
        (_levou(horas=24, segundos=1), 2880, "até 2 dias"),
        (_levou(dias=3), 4320, "até 3 dias"),
    ],
)
def test_o_tempo_se_guarda_para_cima_e_a_partir_dos_segundos(levou, guardado, texto):
    de = datetime(2026, 10, 1, 9, 0, 0, 123456, tzinfo=ZONA)
    assert minutos_ate(de, de + levou, um_a_um=True) == guardado
    assert duracao(guardado) == texto
    # O limite de cada faixa é exato: cabe nela quem levou até ali, e mais ninguém.
    for limite in FAIXAS:
        assert (guardado <= limite) == (levou <= timedelta(minutes=limite))


def test_ate_abrir_o_formulario_continua_de_cinco_em_cinco():
    """O minuto a minuto só vale para o total: nas duas durações, a linha fechada teria dono."""
    de = datetime(2026, 10, 1, 9, 0, tzinfo=ZONA)
    assert minutos_ate(de, de + timedelta(seconds=61)) == 5


def levar(edital, tempos, *, comecos):
    """Dá a cada enviada do cenário o clique que faz a jornada levar o tempo pedido."""
    enviadas = Inscricao.objects.filter(edital=edital, submitted_at__isnull=False)
    enviadas = list(enviadas.order_by("submitted_at"))
    assert len(tempos) == len(comecos) == len(enviadas)
    medir(edital)
    for inscricao, tempo, comeco in zip(enviadas, tempos, comecos, strict=True):
        JornadaDeInscricao.objects.filter(
            pessoa=inscricao.identity_subject, perfil_id=inscricao.profile_id
        ).update(comeco=comeco, clicou_em=inscricao.submitted_at - tempo)


NOVOS, ANTIGOS = [Comeco.PRIMEIRO_ACESSO] * 20, [Comeco.COMPLETO] * 18


def test_as_faixas_dizem_quantas_chegaram_ao_envio(client, seletor_ligado):
    cenario = montar_cenario()
    minuto = timedelta(minutes=1)
    novos = [8 * minuto] * 15 + [timedelta(minutes=5, seconds=59)] * 4 + [3 * 24 * 60 * minuto]
    antigos = [timedelta(seconds=90)] * 9 + [3 * minuto] * 6 + [5 * minuto] * 3
    levar(cenario.edital, novos + antigos, comecos=NOVOS + ANTIGOS)
    lida = secao(client, cenario.edital)
    for trecho in (
        "47% das jornadas concluídas chegaram ao envio em até 5 minutos, e 97%, em até 15.",
        "Metade levou até 10 minutos.",
        "Primeiro acesso (20) Cadastro completo (18)",
        "Até 2 minutos 9 24% 0% 50%",
        "Até 3 minutos 15 39% 0% 83%",
        "Até 5 minutos 18 47% 0% 100%",
        "Até 10 minutos 37 97% 95% 100%",
        "Até 24 horas 37 97% 95% 100%",
        "1 jornada levou mais de 24 horas.",
        "com todas as pausas",
    ):
        assert trecho in lida


@pytest.mark.parametrize("comeco", list(Comeco))
@pytest.mark.parametrize("concluidas", [0, 3])
def test_o_comeco_pequeno_cala_o_tempo_de_todos(client, seletor_ligado, comeco, concluidas):
    """O total menos os outros daria o dele, pelas colunas ou pelas medianas da tabela de baixo."""
    cenario = montar_cenario()
    outros = [c for c in Comeco if c != comeco]
    comecos = [comeco] * concluidas + [outros[n % 2] for n in range(38 - concluidas)]
    levar(cenario.edital, [timedelta(minutes=4)] * 38, comecos=comecos)
    # Sete começaram assim: o bastante para a linha aparecer, e poucas concluíram.
    agora = timezone.now()
    JornadaDeInscricao.objects.bulk_create(
        JornadaDeInscricao(
            edital=cenario.edital,
            perfil_id=Inscricao.objects.filter(edital=cenario.edital).first().profile_id,
            comeco=comeco,
            clicou_em=agora,
            email_em=agora,
            codigo_em=agora,
            movimento_em=agora,
        )
        for _ in range(7 - concluidas)
    )
    lida = secao(client, cenario.edital)
    assert "100% das jornadas concluídas chegaram ao envio em até 5 minutos" in lida
    for calado in ("Primeiro acesso (", "Cadastro completo (", "Tempo total, com as pausas"):
        assert calado not in lida
    assert lida.count("até 4 minutos") == 2, "a metade de todas, na frase e em Tempo total"


def test_poucas_medidas_nao_viram_faixa(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital)
    assert "Quanto tempo leva para se inscrever" in secao(client, cenario.edital)
    lido = numeros(cenario.edital.pk)
    assert _ate_o_envio(replace(lido, minutos_ate_enviar=(2, 2, 2, 2)), False) is None


#: Uma leitura vazia, para montar só o que o caso quer.
NADA = Numeros(
    chegaram=(0,) * 6,
    chegaram_vigentes=(0,) * 6,
    dispensadas=(0,) * 6,
    por_comeco={comeco: Grupo(0, 0) for comeco in ("", *Comeco.values)},
)


def test_as_concluidas_sem_tempo_ficam_fora_e_se_dizem(client, seletor_ligado):
    cenario = montar_cenario()
    medir(cenario.edital)
    lido = numeros(cenario.edital.pk)
    # A cobertura de 95% admite faltarem algumas: trinta e seis medidas de trinta e oito.
    tempo = _ate_o_envio(replace(lido, minutos_ate_enviar=(4,) * 36), False)
    assert tempo.faixas[2].jornadas == 36 and tempo.faixas[2].das_concluidas == "100%"
    assert tempo.frase.startswith("100% das"), "sobre as medidas, e não sobre todas as enviadas"
    assert "2 jornadas concluídas não tiveram o tempo medido" in tempo.notas[-1]


def test_a_frase_comeca_com_maiuscula():
    lido = replace(NADA, chegaram=(300,) * 6, minutos_ate_enviar=(2, *(9,) * 299))
    assert _ate_o_envio(lido, False).frase.startswith("Menos de 1% das jornadas concluídas")


def test_a_metade_e_um_valor_medido():
    """Entre 5 e 60, a média seria 32, e ninguém levou isso."""
    assert mediana((5, 60)) == 5
    assert mediana((2, 3, 10)) == 3


def test_abertas_a_frase_diz_ate_agora(client, seletor_ligado, monkeypatch):
    cenario = montar_cenario(final="aberto")
    monkeypatch.setattr("django.utils.timezone.now", lambda: REFERENCIA_ABERTA)
    medir(cenario.edital)
    assert "das jornadas concluídas até agora chegaram ao envio" in secao(client, cenario.edital)
