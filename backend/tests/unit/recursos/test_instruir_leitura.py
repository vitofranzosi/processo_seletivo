"""O que a tela de instrução pergunta ao domínio, sem banco (197, R-004, R-005).

Duas perguntas: **há parecer a anexar?** — respondida com a mesma frase que o ato usa para recusar —
e **o que a trilha diz da leitura** — o escopo, e nunca o conteúdo.
"""

from types import SimpleNamespace

from processo_seletivo.recursos.application.instruir import (
    PARECER_INEXISTENTE,
    SEM_PARECER_A_INSTRUIR,
    motivo_da_leitura_para_instruir,
    razao_sem_parecer,
)

FUNDAMENTACAO = "A prova didática entregue não foi considerada no parecer."


def peca(resultado=None):
    return SimpleNamespace(protocolo="REC-0001", resultado_atacado=resultado)


def resultado(parecer):
    avaliacao = None if parecer is None else SimpleNamespace(parecer=parecer)
    return SimpleNamespace(origem="AVALIACAO", avaliacao=avaliacao)


def test_contra_a_publicacao_nao_ha_parecer_e_a_frase_diz_por_que():
    assert razao_sem_parecer(peca()) == SEM_PARECER_A_INSTRUIR


def test_resultado_sem_parecer_escrito_tem_frase_propria():
    assert razao_sem_parecer(peca(resultado(""))) == PARECER_INEXISTENTE
    assert razao_sem_parecer(peca(resultado("   "))) == PARECER_INEXISTENTE
    assert razao_sem_parecer(peca(resultado(None))) == PARECER_INEXISTENTE


def test_com_parecer_escrito_nao_ha_razao():
    assert razao_sem_parecer(peca(resultado("Não comprova os seis meses."))) == ""


def test_a_leitura_sem_a_fundamentacao_diz_so_isso():
    frase = motivo_da_leitura_para_instruir(peca(), fundamentacao="", documentos=0)

    assert frase == "Leitura do recurso REC-0001 para instruir: sem a fundamentação."


def test_a_leitura_com_a_fundamentacao_diz_o_escopo_e_nunca_o_texto():
    frase = motivo_da_leitura_para_instruir(peca(), fundamentacao=FUNDAMENTACAO, documentos=2)

    assert frase == (
        "Leitura do recurso REC-0001 para instruir: com a fundamentação; 2 documento(s) listado(s)."
    )
    assert FUNDAMENTACAO not in frase
