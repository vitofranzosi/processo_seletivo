"""A repartição do cartão "Precisa fazer outra coisa?" (198, OP-2, FR-10016 a FR-10023).

**Sem banco.** A função recebe o conjunto da `104` pronto e só reparte; o que ela pergunta ao banco
(as leituras da suspensão para quem conduz e não suspende) fica fora destes casos, de propósito, e
é conferido nos cenários (`tests/integration/treinamento/test_acoes_por_intencao_nos_cenarios.py`).
"""

from types import SimpleNamespace
from uuid import uuid4

from processo_seletivo.interface import acoes
from processo_seletivo.interface.acoes import Acao

ORDEM = ["corrigir", "informar", "inscricoes", "suspensao", "encerrar"]


def _edital(status="PUBLICADO"):
    return SimpleNamespace(id=uuid4(), status=status)


def _conjunto(*chaves, motivo=None):
    motivo = motivo or {}
    rotulos = {
        "retificar": "Retificar",
        "inscricoes": "Inscrições recebidas (3)",
        "suspender": "Suspender as inscrições",
        "retomar": "Retomar as inscrições",
        "encerrar": "Encerrar",
        "cancelar": "Cancelar",
        "relatorio": "Relatório do Edital",
        "auditoria": "Ver trilha de auditoria",
    }
    return [
        Acao(
            chave,
            rotulos[chave],
            f"/gestao/{chave}",
            reversivel=chave == "suspender",
            motivo=motivo.get(chave, ""),
            quantidade=3 if chave == "inscricoes" else None,
        )
        for chave in chaves
    ]


def _repartir(conjunto, *, edital=None, comunicado=None, aviso=False, conduz=False):
    return acoes.por_intencao(
        edital or _edital(), conjunto, comunicado=comunicado, aviso=aviso, conduz=conduz
    )


def _linhas(cartao):
    return {i.chave: i.linhas for i in cartao.intencoes}


def test_quem_pratica_tudo_le_as_cinco_intencoes_na_ordem():
    """FR-10016: a ordem é a da spec, e encerrar e cancelar vêm por último, em peso fraco."""
    conjunto = _conjunto("retificar", "inscricoes", "suspender", "encerrar", "cancelar")
    cartao = _repartir(conjunto, comunicado=True, aviso=True, conduz=True)

    assert [i.chave for i in cartao.intencoes] == ORDEM
    por_chave = {i.chave: i for i in cartao.intencoes}
    assert por_chave["corrigir"].rotulo == "Corrigir o Edital ou mudar uma data"
    assert por_chave["corrigir"].linhas[0].url == "/gestao/retificar"
    # O nome do GPS ao lado, em tom menor (FR-10021).
    assert por_chave["corrigir"].linhas[0].detalhe.startswith("por Retificação")
    assert [linha.rotulo for linha in por_chave["informar"].linhas] == [
        "Comunicados na página do Edital",
        "Avisos por e-mail aos candidatos",
    ]
    assert [linha.detalhe for linha in por_chave["informar"].linhas] == [
        "informação pública, para todos",
        "sobre um resultado ou chamada",
    ]
    assert por_chave["inscricoes"].rotulo == "Ver as inscrições recebidas (3)"
    assert por_chave["suspensao"].linhas[0].detalhe.startswith("reversível")
    assert [linha.rotulo for linha in por_chave["encerrar"].linhas] == ["Encerrar", "Cancelar"]
    assert por_chave["encerrar"].fraca and not por_chave["suspensao"].fraca


def test_com_a_suspensao_aberta_a_intencao_e_retomar():
    """User Story 4, cenário 3: "Retomar as inscrições", e não "Suspender"."""
    cartao = _repartir(_conjunto("retomar"))

    (linha,) = _linhas(cartao)["suspensao"]
    assert linha.rotulo == "Retomar as inscrições" and linha.url == "/gestao/retomar"
    assert linha.detalhe == ""


def test_a_acao_com_motivo_nao_entra_e_fica_onde_estava():
    """FR-10018: desabilitada com motivo não aparece no cartão, nem em texto — nem a quem conduz."""
    conjunto = _conjunto("suspender", "encerrar", motivo={"suspender": "Não há o que suspender."})
    cartao = _repartir(conjunto, conduz=True)

    assert "suspensao" not in cartao.chaves
    assert [a.chave for a in cartao.restantes(conjunto)] == ["suspender"]


def test_cada_acao_num_lugar_so():
    """FR-10023: o que foi para o cartão sai do resto, e o resto fica inteiro."""
    conjunto = _conjunto(
        "retificar", "inscricoes", "suspender", "encerrar", "cancelar", "relatorio", "auditoria"
    )
    cartao = _repartir(conjunto, comunicado=True, aviso=True)

    restantes = cartao.restantes(conjunto)
    assert [a.chave for a in restantes] == ["relatorio", "auditoria"]
    no_cartao = {linha.url for i in cartao.intencoes for linha in i.linhas}
    assert not no_cartao & {a.url for a in restantes}
    assert cartao.links == {"comunicado", "aviso"}
    grupo = acoes.hierarquia(restantes)
    assert grupo.principal is None and not grupo.terminais


def test_o_que_nao_existe_nao_aparece_nem_a_quem_conduz():
    """FR-10018: a chave desligada (`None`) e o Edital que não admite o ato apagam a linha."""
    encerrado = _repartir([], edital=_edital("ENCERRADO"), comunicado=None, conduz=True)

    # Encerrado: não se retifica, não se encerra de novo; as inscrições existem.
    assert encerrado.chaves == {"inscricoes"}


def test_a_quem_conduz_e_nao_pratica_a_linha_e_texto_com_o_papel():
    """Q-OP-1, FR-10020: sem link, com o papel, e sem nomear permissão."""
    conjunto = _conjunto("suspender", motivo={"suspender": "Nada a suspender."})
    cartao = _repartir(conjunto, comunicado=False, conduz=True)

    linhas = [linha for i in cartao.intencoes for linha in i.linhas]
    assert [i.chave for i in cartao.intencoes] == ["corrigir", "informar", "inscricoes", "encerrar"]
    assert all(linha.url == "" and linha.quem_pode for linha in linhas)
    assert _linhas(cartao)["corrigir"][0].quem_pode == acoes.QUEM_RETIFICA
    assert _linhas(cartao)["informar"][0].quem_pode == acoes.QUEM_COMUNICA
    # Sem o número, que custaria uma consulta para dizer o que a pessoa não abre.
    assert _linhas(cartao)["inscricoes"][0].rotulo == "Ver as inscrições recebidas"
    assert not any("permiss" in linha.quem_pode.lower() for linha in linhas)


def test_a_quem_nao_conduz_so_o_que_pratica():
    """Q-OP-1: avaliador, Publicador e Julgador veem só o que podem; sem nada, o cartão some."""
    assert not _repartir([], comunicado=False, conduz=False)
    assert not _repartir(_conjunto("relatorio", "auditoria"), comunicado=None)

    cartao = _repartir([], comunicado=True, aviso=True)
    assert cartao.chaves == {"informar"}


def test_a_suspensao_aberta_sai_do_historico_ja_lido():
    """SC-3806 (revisão do #661): a presidência sem o papel não paga consulta para a linha dela.

    Sem retomada, o acesso à relação reversa levanta `AttributeError` — é o que o Django faz com o
    `OneToOne` ausente —, e a suspensão é a aberta.
    """
    from processo_seletivo.inscricoes.application.suspensao_atos import aberta_no_historico

    class SemRetomada:
        numero = 2

        @property
        def retomada(self):
            raise AttributeError("sem retomada")

    aberta, retomada = SemRetomada(), SimpleNamespace(numero=1, retomada=object())

    assert aberta_no_historico([aberta, retomada]) is aberta
    assert aberta_no_historico([retomada]) is None
    assert aberta_no_historico([]) is None
