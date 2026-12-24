"""O histórico curto da página (223, FR-12557 a FR-12559).

Quatro espécies de fato: a verificação completa, a mudança de veredito da contínua, a mensagem de
teste e o recebimento informado. Uma linha por mudança, e não por execução.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from processo_seletivo.diagnostico.application import historico
from processo_seletivo.diagnostico.domain import degraus, limites, nomes
from tests.fixtures.diagnostico import administradora, gravar_execucao, gravar_mensagem

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

EM_FALHA = {"rotina-despacho-dos-avisos": nomes.FALHA}


def _ha(**intervalo):
    return timezone.now() - timedelta(**intervalo)


def test_sem_nada_o_historico_e_vazio():
    """UX-3813: é a tela que diz o que falta; aqui não há linha inventada."""
    assert historico.ler() == []


def test_a_verificacao_completa_diz_quem_a_originou():
    """FR-12558: o nome da pessoa, "comando" para quem implanta, "servidor" para a rotina."""
    ines = administradora()
    gravar_execucao(origem=nomes.DO_COMANDO, quando=_ha(hours=3))
    gravar_execucao(EM_FALHA, origem=nomes.DE_PESSOA, autor=ines, quando=_ha(hours=2))
    gravar_execucao(origem=nomes.DA_ROTINA, quando=_ha(hours=1))

    fatos = historico.ler()

    assert [(f.o_que, f.quem, f.resultado) for f in fatos] == [
        (historico.VERIFICACAO_COMPLETA, "servidor", "Pronto"),
        (historico.VERIFICACAO_COMPLETA, "Inês Institucional", "Comprometido"),
        (historico.VERIFICACAO_COMPLETA, "comando", "Pronto"),
    ]


def test_a_continua_so_entra_quando_o_veredito_muda():
    """FR-12557: horas de contínua com o mesmo veredito não dão linha; a mudança dá uma."""
    for minutos in range(300, 60, -5):
        gravar_execucao(
            conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=_ha(minutes=minutos)
        )
    mudou = _ha(minutes=60)
    gravar_execucao(EM_FALHA, conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=mudou)
    for minutos in range(55, 30, -5):
        gravar_execucao(
            EM_FALHA, conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=_ha(minutes=minutos)
        )
    voltou = _ha(minutes=30)
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=voltou)

    fatos = historico.ler()

    assert [(f.quando, f.o_que, f.quem, f.resultado) for f in fatos] == [
        (voltou, historico.MUDANCA_DA_CONTINUA, "servidor", "De “comprometido” para “pronto”"),
        (mudou, historico.MUDANCA_DA_CONTINUA, "servidor", "De “pronto” para “comprometido”"),
    ]


def test_o_envio_e_o_recebimento_sao_fatos_separados():
    ines = administradora()
    gravar_mensagem(
        ines,
        ha=timedelta(hours=5),
        recebimento=degraus.LIXO_ELETRONICO,
        recebimento_ha=timedelta(hours=4),
    )
    gravar_mensagem(ines, ha=timedelta(hours=1), envio=degraus.NAO_ACEITA, recusa=degraus.REMETENTE)

    fatos = historico.ler()

    assert [(f.o_que, f.quem, f.resultado) for f in fatos] == [
        (
            historico.MENSAGEM_DE_TESTE,
            "Inês Institucional",
            "Não aceita: o servidor recusou o remetente",
        ),
        (historico.RECEBIMENTO, "Inês Institucional", "Chegou ao lixo eletrônico"),
        (historico.MENSAGEM_DE_TESTE, "Inês Institucional", "Aceita pelo servidor"),
    ]


def test_sao_os_vinte_mais_recentes_e_nada_alem_de_noventa_dias():
    """FR-12557: o corte em vinte, e o limite da retenção."""
    ines = administradora()
    gravar_execucao(origem=nomes.DO_COMANDO, quando=_ha(days=91))
    gravar_mensagem(ines, ha=timedelta(days=95))
    for horas in range(1, 31):
        gravar_execucao(origem=nomes.DO_COMANDO, quando=_ha(hours=horas))

    fatos = historico.ler()

    assert len(fatos) == limites.FATOS_DO_HISTORICO == 20
    assert fatos == sorted(fatos, key=lambda f: f.quando, reverse=True)
    assert min(f.quando for f in fatos) > _ha(hours=21)


def test_as_quatro_especies_se_misturam_na_ordem_do_tempo():
    ines = administradora()
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=_ha(hours=6))
    gravar_execucao(EM_FALHA, conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA, quando=_ha(hours=4))
    gravar_execucao(origem=nomes.DE_PESSOA, autor=ines, quando=_ha(hours=3))
    gravar_mensagem(
        ines,
        ha=timedelta(hours=2),
        recebimento=degraus.CAIXA_DE_ENTRADA,
        recebimento_ha=timedelta(hours=1),
    )

    assert [f.o_que for f in historico.ler()] == [
        historico.RECEBIMENTO,
        historico.MENSAGEM_DE_TESTE,
        historico.VERIFICACAO_COMPLETA,
        historico.MUDANCA_DA_CONTINUA,
    ]


def test_o_historico_nao_le_os_resultados_das_execucoes(django_assert_max_num_queries):
    """Três consultas, uma por fonte, e nenhuma carrega o documento de resultados."""
    ines = administradora()
    gravar_execucao(origem=nomes.DE_PESSOA, autor=ines)
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)
    gravar_mensagem(ines)

    with django_assert_max_num_queries(3) as consultas:
        historico.ler()

    assert not any('"resultados"' in c["sql"] for c in consultas.captured_queries)
