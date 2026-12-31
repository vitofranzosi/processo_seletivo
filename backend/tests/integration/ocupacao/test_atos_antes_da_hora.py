# ruff: noqa: F811
"""A vaga reservada não passa à ampla, e a lista não sai vazia, com gente por decidir (265).

Os três defeitos do estudo de 31/12/2026, pelo caminho em que aconteceram: a ocupação definida antes
de se saber quem avança, a classificação vazia de lista com inscrição à espera e o empate na última
vaga, que derrubava a página do Edital. E o que continua como era: a lista sem ninguém, a de quem
já foi decidido, o Edital sem Etapa seguinte e o que não declara reversão pelo saldo.
"""

import pytest
from django.urls import reverse

from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.interface import andamento, conducao_do_marco
from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao, MovimentoDeVaga
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.resultados.application import espera
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.convocacao import convocar
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.recursos import admitir, deferir_corrigindo, interpor
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401
    ETAPAS,
    FAVORAVEL,
    MARCO,
    PPI,
    _de_decisao,
    _de_nota,
    montar,
)

pytestmark = pytest.mark.django_db(transaction=True)

DESFAVORAVEL = "DESFAVORAVEL"


def _partes(c):
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    (perfil,) = conteudo["profiles"]
    (marco,) = perfil["classificationMilestones"]
    return c.edital, conteudo, perfil, marco


def _conferencia_da_ocupacao(c):
    return {i["lista_id"]: i for i in conducao_do_marco._alcance_da_apuracao(*_partes(c))}


def _conferencia_da_ordem(c):
    return {i["lista_id"]: i for i in conducao_do_marco._alcance_da_ordem(*_partes(c))}


def _recusa(ato):
    with pytest.raises(DomainError) as recusa:
        ato()
    return recusa.value


def _providencias_da_presidencia(c, natureza):
    (perfil,) = andamento.do_edital(c.edital, ator_institucional("maria")).perfis
    return [p for p in perfil.providencias if p.natureza == natureza and p.sua]


# --- 1. A vaga reservada ------------------------------------------------------------------------


def test_sem_definir_quem_avanca_a_vaga_reservada_nao_passa_a_ampla(montar):
    """O caso do estudo: listas classificadas, nenhum corte, e a reserva inteira ia embora."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)

    recusa = _recusa(lambda: c.apurar(PPI))

    assert recusa.code == nomes.CESSAO_COM_PENDENCIA
    assert "há 3 pessoas classificadas, e falta definir até onde se chama" in recusa.detail
    assert not MovimentoDeVaga.objects.exists() and not ApuracaoDeOcupacao.objects.exists()

    # A conferência do gesto diz o mesmo, na lista que recusaria, e deixa a outra praticar.
    itens = _conferencia_da_ocupacao(c)
    assert itens[PPI]["situacao"] == conducao_do_marco.IMPEDIDO
    assert itens[PPI]["razao"] == recusa.detail
    assert itens[None]["situacao"] == conducao_do_marco.PRATICAR


def test_a_espera_acaba_quando_a_etapa_decide_e_a_vaga_segue_a_regra_do_edital(montar):
    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)

    assert "2 inscrições desta lista ainda esperam resultado na Etapa G" in (
        _recusa(lambda: c.apurar(PPI)).detail
    )
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "10"})
    # Metade decidida ainda é gente que pode ocupar.
    assert "1 inscrição desta lista ainda espera resultado na Etapa G" in (
        _recusa(lambda: c.apurar(PPI)).detail
    )
    assert _conferencia_da_ocupacao(c)[PPI]["situacao"] == conducao_do_marco.IMPEDIDO
    assert not [p for p in _providencias_da_presidencia(c, andamento.APURACAO) if "PPI" in p.onde]

    c.avaliar("G", {c.ppi[1]: "20"})
    # Ninguém mais por decidir: a conferência diz quantas passam, antes do clique, e a emissão cede.
    item = _conferencia_da_ocupacao(c)[PPI]
    assert item["situacao"] == conducao_do_marco.PRATICAR
    assert "1 vaga passa para a ampla concorrência, e isso não se desfaz" in item["resumo"]
    assert (c.apurar(PPI).efetivas, MovimentoDeVaga.objects.get().quantidade) == (0, 1)


def test_quem_ocupa_a_vaga_reservada_nao_deixa_nada_a_passar(montar):
    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", dict.fromkeys([*c.ampla, *c.ppi[:2]], "90"))

    apuracao = c.apurar(PPI)

    assert (apuracao.efetivas, apuracao.ocupadas) == (1, 1)
    assert not MovimentoDeVaga.objects.exists()


def test_sem_etapa_seguinte_a_ocupacao_continua_como_era(montar):
    """O marco terminal: definido quem se chama, não há resultado posterior a esperar."""
    c = montar([_de_nota("P", 1)], alimenta=None, vagas_da_ppi=3)
    c.ordenar(None, PPI)
    c.cortar(None, PPI)

    apuracao = c.apurar(PPI)

    # Duas na faixa para três vagas. A terceira pessoa ficou fora dela, e o que fazer com isso é a
    # D-015 da `155`, em aberto: nada aqui a responde, e a cessão é a de antes.
    assert (apuracao.ocupadas, apuracao.efetivas) == (2, 2)


def test_sem_reversao_pelo_saldo_a_apuracao_nao_espera_ninguem(montar):
    """Só a cessão espera: onde a emissão não move vaga, a apuração cedo demais se corrige."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], reversao="ON_EXHAUSTION")
    c.ordenar(None, PPI)

    apuracao = c.apurar(PPI)

    assert (apuracao.efetivas, apuracao.ocupadas) == (1, 0)
    assert not MovimentoDeVaga.objects.exists()


def test_a_lista_em_que_todos_foram_eliminados_cede_a_vaga(montar):
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], notas=("95", "90", "10", "20", "30"))
    c.ordenar(None, PPI)

    assert c.apurar(PPI).efetivas == 0


def test_o_recurso_sem_resposta_segura_a_vaga_e_o_de_outra_lista_nao(montar):
    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "10"), c.ppi[0]: "10", c.ppi[1]: "20"})
    versao = c.edital.versoes_consolidadas.latest("materialized_at")

    def recorre(inscricao, protocolo):
        resultado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=ETAPAS["G"])
        return interpor(
            inscricao=inscricao, versao=versao, resultado=resultado, protocolo=protocolo
        )

    recorre(c.ampla[0], "REC-2026-AMPLA001")
    assert _conferencia_da_ocupacao(c)[PPI]["situacao"] == conducao_do_marco.PRATICAR

    da_ppi = recorre(c.ppi[0], "REC-2026-PPI00001")
    assert "1 inscrição desta lista tem recurso ou reavaliação sem resposta" in (
        _recusa(lambda: c.apurar(PPI)).detail
    )

    # Inadmitido é resposta.
    admitir(da_ppi, admitido=False, motivo="Intempestivo.")
    assert Recurso.objects.count() == 2
    assert c.apurar(PPI).efetivas == 0


def test_a_classificacao_desatualizada_segura_a_vaga(montar):
    """O recurso que devolve alguém à lista: a ordem ainda não o traz, e a vaga é disputável."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], notas=("95", "90", "85", "80", "10"), alvo=3)
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "10", c.ppi[1]: "20"})
    versao = c.edital.versoes_consolidadas.latest("materialized_at")
    eliminado = ResultadoEtapa.vigentes.get(inscricao=c.ppi[2], etapa_id=ETAPAS["P"])
    deferir_corrigindo(eliminado, versao=versao, pontuacao="88.0000", consequencia="HABILITADA")

    recusa = _recusa(lambda: c.apurar(PPI))

    assert recusa.code == nomes.CESSAO_COM_PENDENCIA
    assert "A classificação desta lista está desatualizada" in recusa.detail


def test_a_tela_da_ocupacao_troca_o_botao_pela_razao(montar, client, seletor_ligado):
    from tests.interface.conftest import identificar

    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(reverse("interface:ocupacao", args=[c.edital.id, MARCO])).content.decode()

    ampla, reserva = pagina.split('id="recorte-2"')
    assert "Definir quem ocupa cada vaga desta lista" in ampla
    assert "Ainda não é possível definir quem ocupa cada vaga desta lista." in reserva
    assert "Definir quem ocupa cada vaga desta lista</button>" not in reserva


# --- 2. A classificação vazia -------------------------------------------------------------------


def _com_etapa_no_meio(montar, **campos):
    """A ordem lê a última Etapa, e a do meio decide quem chega a ela."""
    return montar(
        [_de_nota("P", 1), _de_decisao("X", 2), _de_nota("G", 3)], le="G", alimenta=None, **campos
    )


def test_a_lista_com_gente_a_espera_nao_sai_vazia(montar):
    """A P-1 da `128`: o ato gravava "ninguém concorreu" com três inscrições na lista."""
    c = _com_etapa_no_meio(montar)
    c.avaliar("X", dict.fromkeys(c.ampla, FAVORAVEL))
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    recusa = _recusa(lambda: c.ordenar(PPI))

    assert recusa.code == "ordering_awaiting_participants"
    assert recusa.detail.startswith(
        "3 inscrições desta lista ainda esperam resultado na Etapa X. Classificar agora "
        "registraria que ninguém concorre"
    )
    assert not AtoDeOrdenacao.objects.filter(lista_id=PPI).exists()
    item = _conferencia_da_ordem(c)[PPI]
    assert (item["situacao"], item["razao"]) == (conducao_do_marco.IMPEDIDO, recusa.detail)
    assert c.celula(andamento.ORDEM, PPI).situacao == andamento.DEPOIS
    # A ampla tem quem classificar, e a ordem parcial dela é a de sempre.
    c.ordenar(None)


def test_quem_ja_tem_resultado_entra_na_classificacao_parcial(montar):
    c = _com_etapa_no_meio(montar)
    c.avaliar("X", {**dict.fromkeys(c.ampla, FAVORAVEL), c.ppi[0]: FAVORAVEL})
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "80"})

    c.ordenar(PPI)

    assert AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.count() == 1


def test_a_lista_de_eliminados_sai_vazia_e_diz_por_que(montar):
    c = _com_etapa_no_meio(montar)
    c.avaliar("X", {**dict.fromkeys(c.ampla, FAVORAVEL), **dict.fromkeys(c.ppi, DESFAVORAVEL)})
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    item = _conferencia_da_ordem(c)[PPI]
    assert item["situacao"] == conducao_do_marco.PRATICAR
    assert item["resumo"].startswith(
        "as 3 pessoas inscritas nesta lista foram eliminadas antes desta classificação"
    )
    celula = c.celula(andamento.ORDEM, PPI)
    assert celula.situacao == andamento.PENDENTE
    assert celula.nota == (
        "as 3 pessoas inscritas nesta lista foram eliminadas antes desta classificação"
    )

    c.ordenar(PPI)
    assert not AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.exists()


def test_a_tela_da_lista_diz_quem_falta_e_nao_oferece_classificar(
    montar,
    client,
    seletor_ligado,
):
    from tests.interface.conftest import identificar

    c = _com_etapa_no_meio(montar)
    c.avaliar("X", dict.fromkeys(c.ampla, FAVORAVEL))
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:ordenacao", args=[c.edital.id, MARCO]) + f"?lista={PPI}"
    ).content.decode()

    assert "3 inscrições desta lista ainda esperam resultado na Etapa X" in pagina
    assert "Distribuir X" in pagina
    assert "Ninguém concorre por esta lista" not in pagina
    assert "Conferir antes de classificar" not in pagina


def test_o_corte_da_ampla_nao_responde_pela_lista_reservada(montar):
    """Um marco seguinte, que lê a Etapa que este alimenta: fora da faixa da ampla, o cotista ainda
    pode entrar pela da lista dele. Definida a dela, quem ficou fora já tem resposta."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2)], alvo=1)
    c.ordenar(None, PPI)
    c.cortar(None)
    _, conteudo, _, _ = _partes(c)

    def esperam():
        return espera.antes_da_ordem(
            edital=c.edital,
            conteudo=conteudo,
            perfil_id=PROFILE_ID,
            marco={"stages": [ETAPAS["G"]]},
            lista_id=PPI,
        )

    lida = esperam()
    assert lida.inscricoes == {i.id for i in c.ppi}
    assert (lida.etapas, lida.corte) == ((), True)
    assert espera.por_extenso(lida) == (
        "3 inscrições desta lista ainda esperam a definição de quem avança"
    )
    c.cortar(PPI)
    assert esperam() == espera.NINGUEM


# --- 3. O empate na última vaga -----------------------------------------------------------------


@pytest.fixture
def empatadas(montar):
    """Uma vaga na ampla e duas pessoas com a mesma nota. As listas foram apuradas antes de a Etapa
    habilitar alguém, e o empate só passou a decidir depois."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("90", "90", "85", "80", "75"),
        reversao="ON_EXHAUSTION",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.apurar(None)
    c.apurar(PPI)
    c.avaliar("G", dict.fromkeys([*c.ampla, *c.ppi[:2]], "90"))
    return c


def test_o_empate_na_ultima_vaga_nao_apaga_a_orientacao_do_edital(empatadas):
    """A exceção subia crua, `do_edital` devolvia nada, e a página perdia "O que fazer agora"."""
    c = empatadas

    dados = andamento.do_edital(c.edital, ator_institucional("maria"))

    assert dados is not None
    for lista, trecho in ((None, "vaga desta lista"), (PPI, "vaga da ampla concorrência")):
        celula = c.celula(andamento.CONVOCACAO, lista)
        assert celula.situacao == andamento.IMPEDIDO
        assert celula.razao.startswith("2 pessoas estão empatadas no 1º lugar")
        assert trecho in celula.razao
        assert "A comissão precisa resolver o empate" in celula.razao


def test_com_o_empate_nenhuma_chamada_sai_e_a_recusa_tem_nome(empatadas):
    c = empatadas
    for lista, pessoa in ((None, c.ampla[0]), (PPI, c.ppi[0])):
        recusa = _recusa(
            lambda lista=lista, pessoa=pessoa: convocar(
                c.edital, c.gestor, pessoa, lista_id=lista, idempotency_key=f"265-{lista}"
            )
        )
        assert recusa.code == nomes.EMPATE_NA_FRONTEIRA_DO_ALVO
        # Apurar de novo é recusado pelo mesmo motivo, também na reservada, que respondia `500`.
        apurada = _recusa(
            lambda lista=lista: c._ato(
                emitir_apuracao,
                **c._recorte(lista),
                motivo="Etapa concluída",
            )
        )
        assert apurada.code == nomes.EMPATE_NA_FRONTEIRA_DO_ALVO
        assert contexto_do_recorte(edital=c.edital, **c._recorte(lista))["empate"]


def test_as_telas_continuam_abrindo_com_o_empate(empatadas, client, seletor_ligado):
    from tests.interface.conftest import identificar

    c = empatadas
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(reverse("interface:detalhe", args=[c.edital.id])).content.decode()
    assert "O que fazer agora" in pagina
    assert "2 pessoas estão empatadas no 1º lugar" in pagina

    for rota in ("interface:convocacao", "interface:ocupacao"):
        for lista in ("", f"?lista={PPI}"):
            resposta = client.get(reverse(rota, args=[c.edital.id, MARCO]) + lista)
            assert resposta.status_code == 200
            assert "2 pessoas estão empatadas no 1º lugar" in resposta.content.decode()


# --- O inventário dos registros anteriores ------------------------------------------------------


def test_o_inventario_lista_o_que_ja_foi_gravado_e_nao_altera_nada(
    montar,
    monkeypatch,
    capsys,
):
    from django.core.management import call_command

    from processo_seletivo.classificacao.application import lista_vazia
    from processo_seletivo.ocupacao.application import pendencias

    call_command("inventariar_atos_antes_da_hora")
    assert capsys.readouterr().out.count("Total: 0.") == 2

    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    with monkeypatch.context() as antes:
        antes.setattr(pendencias, "recusar_cessao", lambda **_: None)
        antes.setattr(lista_vazia, "recusar", lambda _: None)
        c.apurar(PPI)
    antes_do_inventario = (MovimentoDeVaga.objects.count(), ApuracaoDeOcupacao.objects.count())

    call_command("inventariar_atos_antes_da_hora")

    saida = capsys.readouterr().out
    assert "1 vaga(s) · 3 na classificação, sem definição de até onde se chamava" in saida
    assert "Pretos, pardos e indígenas" in saida
    assert (MovimentoDeVaga.objects.count(), ApuracaoDeOcupacao.objects.count()) == (
        antes_do_inventario
    )
    # Nem nome, nem protocolo: a saída fica no registro do servidor.
    for inscricao in c.inscricoes:
        assert inscricao.nome not in saida and inscricao.protocolo not in saida
