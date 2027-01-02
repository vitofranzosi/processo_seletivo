"""A situação da Etapa em palavras, sem banco (293): o que o comando aceita continua ao alcance.

Cada caso aqui saiu da revisão independente ou de um momento difícil de montar com dados: a Etapa
que espera o corte de um Perfil e já recebe as inscrições do outro, o ato que é de outro papel, o
vídeo que não confirmou.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import etapa_explicada as x
from processo_seletivo.interface.providencias import Providencia

EDITAL, ETAPA = SimpleNamespace(id=uuid4()), uuid4()
AQUI = f"/gestao/editais/{EDITAL.id}/distribuicao/{ETAPA}"


def resumo(**mudancas):
    base = {
        "previstas": 1,
        "inscricoes": 3,
        "sem_nenhum": 0,
        "completas": 3,
        "carentes": 0,
        "carentes_abertas": 0,
        "sem_conclusao": 3,
        "avaliadas": 0,
        "sem_avaliacao": 0,
        "conclusoes": 0,
        "prontas": 0,
        "consolidadas": 0,
    }
    return {**base, **mudancas}


def providencia(natureza, ato, **campos):
    return Providencia(
        **{
            "natureza": natureza,
            "chave": (natureza, ato),
            "onde": "Prova",
            "ato": ato,
            "situacao": a.PENDENTE,
            "responsavel": a.CONDUZ,
            "sua": True,
            "url": AQUI,
            **campos,
        }
    )


def explicar(providencias=(), *, celula=None, sem_efeito=False, carga=(1,), **mais):
    numeros = mais.pop("resumo", resumo())
    return x.explicar(
        EDITAL,
        ETAPA,
        resumo=numeros,
        lida=(celula, list(providencias), sem_efeito),
        carga=carga,
        **mais,
    )


def test_a_etapa_que_espera_o_corte_de_um_perfil_distribui_as_do_outro():
    """O Centro diz "Depois", e o comando aceita as que já participam: a tela antiga oferecia."""
    celula = a.Celula(a.DEPOIS, razao="só participa a faixa do corte, e ele não foi emitido")

    dita = explicar(
        celula=celula, resumo=resumo(inscricoes=2, carentes=2, carentes_abertas=2, sem_nenhum=2)
    )

    assert dita.distribui and dita.acao.forma == x.DISTRIBUIR
    assert dita.frase == "Falta distribuir as 2 inscrições."
    assert dita.complemento == (
        "Outras esperam: só participa a faixa do corte, e ele não foi emitido.",
    )


def test_com_as_inscricoes_abertas_o_comando_recusa_e_a_tela_nao_oferece():
    dita = explicar(em_curso=True, resumo=resumo(carentes=3, carentes_abertas=3, sem_nenhum=3))

    assert not dita.distribui and dita.acao is None


def test_o_ato_de_outro_papel_e_dito_e_nao_vira_botao_sem_destino():
    """Publicar o resultado próprio é de quem publica: o botão saía com o endereço vazio."""
    publicar = providencia(
        a.PUBLICAR_ETAPA,
        "Publicar o resultado preliminar de Prova",
        responsavel=a.PUBLICA,
        sua=False,
        url="",
    )

    dita = explicar([publicar], resumo=resumo(avaliadas=3, consolidadas=3, sem_conclusao=0))

    assert dita.concluida and dita.acao is None and dita.tambem == ()
    assert dita.frase == "Etapa concluída: 3 de 3 com resultado."
    assert dita.complemento == (
        "Publicar o resultado preliminar de Prova: com quem publica resultado.",
    )


def test_a_que_o_video_nao_confirmou_nao_se_consolida():
    """Pronta, e a consolidação a recusa: a conferência abria com zero inscrições."""
    encaminhar = providencia(
        a.CONSOLIDAR,
        "Encaminhar 1 inscrição à entrevista ao vivo",
        contagem=1,
        url="/gestao/encaminhar",
    )

    so_ela = explicar([encaminhar], resumo=resumo(prontas=1, avaliadas=1))
    assert so_ela.acao.url == "/gestao/encaminhar"
    assert not so_ela.consolida and so_ela.tambem == ()

    consolidar = providencia(a.CONSOLIDAR, "Consolidar 2 inscrições prontas", contagem=2)
    com_outras = explicar([consolidar, encaminhar], resumo=resumo(prontas=3, avaliadas=3))
    assert com_outras.acao.rotulo == "Conferir e consolidar as 2"
    assert com_outras.frase == "2 inscrições já podem ser consolidadas."


def test_impedida_de_consolidar_ainda_se_distribui_e_a_razao_sai_uma_vez():
    impedida = providencia(
        a.ETAPA,
        "Consolidar Prova",
        situacao=a.IMPEDIDO,
        url="",
        razao="o Edital não diz como combinar as notas",
    )

    dita = explicar(
        [impedida],
        bloqueio=("regra", "…"),
        resumo=resumo(previstas=2, carentes=3, carentes_abertas=3, sem_nenhum=3, prontas=1),
    )

    assert dita.acao.forma == x.DISTRIBUIR and not dita.consolida
    assert dita.complemento == (
        "Cada inscrição recebe 2 avaliações.",
        "Esta Etapa não pode ser consolidada: o Edital não diz como combinar as notas.",
    )


def test_a_reavaliacao_diz_o_que_vale_em_todo_momento_dela():
    """ "Espera outro avaliador" continuava depois de distribuída, e depois de concluída."""
    dita = explicar(
        [providencia(a.REAVALIAR, "Cumprir 1 reavaliação determinada", contagem=1)],
        resumo=resumo(consolidadas=2, avaliadas=3, reavaliacoes=1),
    )

    assert dita.frase == "1 reavaliação determinada por recurso a cumprir."
    assert dita.acao.url == f"{AQUI}?prontidao=reavaliacao-determinada#inscricoes"


@pytest.mark.parametrize(
    ("mudancas", "contagem", "frase"),
    [
        ({"inscricoes": 1, "sem_nenhum": 1, "carentes": 1}, 1, "Falta distribuir a inscrição."),
        ({"sem_nenhum": 1, "carentes": 1}, 1, "Falta distribuir 1 das 3 inscrições."),
        ({"previstas": 2, "carentes": 3}, 3, "Falta avaliador nas 3 inscrições."),
        ({"previstas": 2, "carentes": 2}, 2, "Falta avaliador em 2 das 3 inscrições."),
        ({"previstas": 2, "carentes": 1, "inscricoes": 1}, 1, "Falta avaliador na inscrição."),
    ],
)
def test_com_parte_dos_avaliadores_a_frase_nao_diz_que_nada_foi_distribuido(
    mudancas, contagem, frase
):
    dita = explicar(
        [providencia(a.DISTRIBUIR, f"Distribuir {contagem} inscrições", contagem=contagem)],
        resumo=resumo(carentes_abertas=contagem, **mudancas),
    )

    assert dita.frase == frase


@pytest.mark.parametrize("final", ["encerrado", "cancelado"])
def test_o_processo_final_diz_qual_e_e_nada_oferece(final):
    dita = explicar(
        [providencia(a.DISTRIBUIR, "Distribuir 3 inscrições", contagem=3)],
        final=final,
        resumo=resumo(carentes_abertas=3, prontas=1),
    )

    assert dita.frase == f"Processo {final}. Esta tela é só para consulta."
    assert dita.complemento == ("3 inscrições ficaram sem avaliação.",)
    assert dita.acao is None and not dita.tambem and not dita.distribui and not dita.consolida
