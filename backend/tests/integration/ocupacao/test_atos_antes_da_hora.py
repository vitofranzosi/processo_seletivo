# ruff: noqa: F811
"""A vaga reservada não passa à ampla, e a lista não sai vazia, com gente por decidir (265).

Os três defeitos do estudo de 31/12/2026, pelo caminho em que aconteceram: a ocupação definida antes
de se saber quem avança, a classificação vazia de lista com inscrição à espera e o empate na última
vaga, que derrubava a página do Edital. E o que continua como era: a lista sem ninguém, a de quem
já foi decidido, o Edital sem Etapa seguinte e o que não declara reversão pelo saldo.
"""

import pytest
from django.urls import reverse

from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import calcular_corte, geracao_vigente
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.classificacao.models import AtoDeOrdenacao
from processo_seletivo.convocacao.application.selectors import leitura_do_recorte
from processo_seletivo.interface import andamento, conducao_do_marco
from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao, MovimentoDeVaga
from processo_seletivo.recursos.models import DecisaoRecurso, Recurso
from processo_seletivo.resultados.application import espera
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.convocacao import convocar
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.recursos import admitir, decidir, deferir_corrigindo, interpor, superar
from tests.fixtures.sorteio import METODO
from tests.integration.resultados.test_espera_pela_verificacao import (  # noqa: F401
    ETAPAS,
    FAVORAVEL,
    MARCO,
    MARCO_SEGUINTE,
    PCD,
    PPI,
    _de_decisao,
    _de_nota,
    _verificacao,
    montar,
)

pytestmark = pytest.mark.django_db(transaction=True)

DESFAVORAVEL = "DESFAVORAVEL"
MARCO_DO_MEIO = "00000000-0000-4000-8000-000000000464"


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
    assert "há 3 pessoas classificadas, e falta definir quem avança" in recusa.detail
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


def _recorre(c, inscricao, letra, protocolo="REC-2026-TESTE001"):
    versao = c.edital.versoes_consolidadas.latest("materialized_at")
    resultado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=ETAPAS[letra])
    return resultado, interpor(
        inscricao=inscricao, versao=versao, resultado=resultado, protocolo=protocolo
    )


def _tem_recurso(recusa):
    return "1 inscrição desta lista tem recurso ou reavaliação sem resposta" in recusa.detail


def test_o_recurso_sem_resposta_segura_a_vaga_e_o_de_outra_lista_nao(montar):
    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "10"), c.ppi[0]: "10", c.ppi[1]: "20"})

    _recorre(c, c.ampla[0], "G", "REC-2026-AMPLA001")
    assert _conferencia_da_ocupacao(c)[PPI]["situacao"] == conducao_do_marco.PRATICAR

    _, da_ppi = _recorre(c, c.ppi[0], "G", "REC-2026-PPI00001")
    assert _tem_recurso(_recusa(lambda: c.apurar(PPI)))

    # Inadmitido é resposta.
    admitir(da_ppi, admitido=False, motivo="Intempestivo.")
    assert Recurso.objects.count() == 2
    assert c.apurar(PPI).efetivas == 0


@pytest.mark.parametrize("reavaliar", [False, True], ids=["recurso", "reavaliacao-determinada"])
def test_o_recurso_contra_a_banca_que_verifica_depois_segura_a_vaga(montar, reavaliar):
    """A Etapa que o marco não lê nem o corte alimenta também tira a pessoa da vaga: é a
    heteroidentificação depois da classificação, e o recurso mais comum de cotista."""
    c = montar([_de_nota("P", 1), _de_nota("G", 2), _verificacao(3)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "90", c.ppi[1]: "10"})
    c.avaliar("V", {c.ppi[0]: DESFAVORAVEL})
    resultado, recurso = _recorre(c, c.ppi[0], "V")
    if reavaliar:
        admitir(recurso)
        decidir(
            recurso, especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA, protegido=resultado
        )

    assert _tem_recurso(_recusa(lambda: c.apurar(PPI)))
    assert not MovimentoDeVaga.objects.exists()


def test_o_habilitado_por_recurso_fora_do_sorteio_segura_a_vaga(montar):
    """O cotista ganhou o recurso: antes da relação nova, e antes do sorteio novo, a vaga é dele
    também."""
    from processo_seletivo.sorteios.application.relacao import publicar_relacao

    c = montar(
        [_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)],
        le="X",
        alimenta="G",
        sorteia_quem_passou_em="X",
        alvo=5,
    )
    c.avaliar("X", {**dict.fromkeys([*c.ampla, *c.ppi[:2]], "90"), c.ppi[2]: "10"})
    c.sortear(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "10", c.ppi[1]: "10"})
    assert _conferencia_da_ocupacao(c)[PPI]["situacao"] == conducao_do_marco.PRATICAR

    versao = c.edital.versoes_consolidadas.latest("materialized_at")
    resultado, recurso = _recorre(c, c.ppi[2], "X")
    admitir(recurso)
    decisao = decidir(
        recurso,
        protegido=resultado,
        consequencia="HABILITADA",
        forma="PONTUADA",
        pontuacao="88.0000",
        versao=versao,
    )
    superar(resultado, decisao, pontuacao="88.0000")
    assert "1 inscrição desta lista não está no sorteio, e ainda pode concorrer" in (
        _recusa(lambda: c.apurar(PPI)).detail
    )

    c._ato(publicar_relacao, **c._recorte(PPI), motivo="Recurso deferido")
    assert _recusa(lambda: c.apurar(PPI)).detail.startswith(
        "O sorteio desta lista está desatualizado"
    )
    assert not MovimentoDeVaga.objects.exists()


def test_a_vaga_que_uma_lista_cede_no_lote_nao_faz_a_outra_ceder_sem_aviso(montar):
    """A PCD cede, a ampla ganha uma vaga, a cotista PPI passa a ocupar por lá, e a PPI cederia a
    dela: ninguém leu isso na conferência, e a segunda lista é recusada para conferir de novo."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("95", "70", "90", "65", "64"),
        pcd=(4,),
        alvo=3,
    )
    c.ordenar(None, PPI, PCD)
    c.cortar(None, PPI, PCD)
    c.avaliar(
        "G",
        {**dict.fromkeys([*c.ampla, c.ppi[0]], "90"), c.ppi[1]: "10", c.ppi[2]: "10"},
    )
    from processo_seletivo.interface.vagas_a_definir import da_lista

    edital, _, perfil, marco = _partes(c)
    itens = _conferencia_da_ocupacao(c)
    que_cedem = [lista for lista, item in itens.items() if "ampla" in (item["resumo"] or "")]

    desfecho = conducao_do_marco.praticar(
        ator=c.gestor,
        edital=edital,
        perfil=perfil,
        marco=marco,
        operacao="apurar",
        # A assinatura é a do que a conferência mostra de cada lista (277).
        itens=[
            (lista, item["rotulo"], da_lista(edital, item["conta"])["assinatura"])
            for lista, item in itens.items()
        ],
        chave="265-gesto-0001",
    )

    assert que_cedem == [PCD]
    assert [str(m.origem_lista_id) for m in MovimentoDeVaga.objects.all()] == [PCD]
    recusados = [item for item in desfecho if not item["feito"]]
    assert len(recusados) == 1 and "mudou" in recusados[0]["razao"]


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

    ampla, reserva = pagina.split('id="lista-2"')
    assert "Conferir e definir quem ocupa cada vaga desta lista</a>" in ampla
    assert "Ainda não é possível definir quem ocupa cada vaga desta lista." in reserva
    assert "Conferir e definir quem ocupa" not in reserva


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
    from processo_seletivo.classificacao.application import lista_vazia

    c = _com_etapa_no_meio(montar)
    c.avaliar("X", {**dict.fromkeys(c.ampla, FAVORAVEL), **dict.fromkeys(c.ppi, DESFAVORAVEL)})
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    item = _conferencia_da_ordem(c)[PPI]
    assert item["situacao"] == conducao_do_marco.PRATICAR
    assert lista_vazia.por_extenso(lista_vazia.da_proposta(item["proposta"])) == (
        "as 3 pessoas inscritas nesta lista foram eliminadas antes desta classificação"
    )
    celula = c.celula(andamento.ORDEM, PPI)
    assert celula.situacao == andamento.PENDENTE
    assert celula.nota == (
        "lista em que ninguém concorre: as 3 pessoas inscritas nesta lista foram eliminadas antes "
        "desta classificação"
    )

    c.ordenar(PPI)
    assert not AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.exists()


def test_a_reavaliacao_determinada_tambem_segura_a_lista_vazia(montar):
    c = _com_etapa_no_meio(montar)
    c.avaliar("X", {**dict.fromkeys(c.ampla, FAVORAVEL), **dict.fromkeys(c.ppi, DESFAVORAVEL)})
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    resultado, recurso = _recorre(c, c.ppi[0], "X")
    admitir(recurso)
    decidir(recurso, especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA, protegido=resultado)

    recusa = _recusa(lambda: c.ordenar(PPI))

    assert recusa.detail.startswith("1 inscrição desta lista ainda espera resultado na Etapa X")
    assert not AtoDeOrdenacao.objects.filter(lista_id=PPI).exists()


def _todas_eliminadas(montar, **campos):
    c = _com_etapa_no_meio(montar, **campos)
    c.avaliar("X", {**dict.fromkeys(c.ampla, FAVORAVEL), **dict.fromkeys(c.ppi, DESFAVORAVEL)})
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    return c


def _julgar_pelo_comando(recurso, resultado, especie, **campos):
    """Admite e julga pelos comandos: o que se prova é que nada do julgamento espera a lista."""
    from processo_seletivo.recursos.application.admitir import admitir as admitir_o_recurso
    from processo_seletivo.recursos.application.julgar import julgar
    from tests.fixtures.recursos_us4 import assinatura_de, julgador

    admitir_o_recurso(
        actor=julgador(),
        recurso_id=recurso.id,
        admitido=True,
        motivo="Tempestivo.",
        assinatura_do_estado=assinatura_de(recurso),
        idempotency_key=f"265-admitir-{recurso.id}",
    )
    julgar(
        actor=julgador(),
        recurso_id=recurso.id,
        especie=especie,
        motivacao="O parecer foi conferido.",
        etapa_id=resultado.etapa_id,
        assinatura_do_resultado=str(resultado.pk),
        idempotency_key=f"265-julgar-{recurso.id}",
        **campos,
    )


def test_o_recurso_sem_decisao_segura_a_lista_de_eliminados(montar):
    c = _todas_eliminadas(montar)
    _, recurso = _recorre(c, c.ppi[0], "X")

    recusa = _recusa(lambda: c.ordenar(PPI))

    assert recusa.code == "ordering_awaiting_participants"
    assert recusa.detail == (
        "1 inscrição desta lista ainda espera a decisão do recurso. Classificar agora registraria "
        "que ninguém concorre por esta lista, e esse registro não se desfaz. O recurso precisa ser "
        "julgado primeiro."
    )
    # A mesma resposta nos quatro lugares.
    item = _conferencia_da_ordem(c)[PPI]
    assert (item["situacao"], item["razao"]) == (conducao_do_marco.IMPEDIDO, recusa.detail)
    celula = c.celula(andamento.ORDEM, PPI)
    assert celula.situacao == andamento.DEPOIS
    assert "ainda espera a decisão do recurso" in celula.razao
    assert not any(
        PPI in str(p.url or "") for p in _providencias_da_presidencia(c, andamento.ORDEM)
    )
    # A ampla não espera a lista reservada.
    c.ordenar(None)

    # Inadmitido é resposta.
    admitir(recurso, admitido=False, motivo="Intempestivo.")
    c.ordenar(PPI)
    assert not AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.exists()


def test_o_lote_classifica_a_ampla_e_recusa_a_lista_com_recurso(montar):
    c = _todas_eliminadas(montar)
    assinaturas = _conferencia_da_ordem(c)
    _recorre(c, c.ppi[0], "X")
    edital, _, perfil, marco = _partes(c)

    desfecho = conducao_do_marco.praticar(
        ator=c.gestor,
        edital=edital,
        perfil=perfil,
        marco=marco,
        operacao="ordenar",
        itens=[(lista, i["rotulo"], i["assinatura"]) for lista, i in assinaturas.items()],
        chave="265-gesto-ordem",
    )

    assert [item["feito"] for item in desfecho] == [True, False]
    assert "decisão do recurso" in desfecho[1]["razao"]
    assert list(AtoDeOrdenacao.objects.values_list("lista_id", flat=True)) == [None]


def test_julgar_nao_depende_da_classificacao_que_espera(montar):
    """Sem dependência circular: com as listas por classificar, o recurso se admite e se julga."""
    c = _todas_eliminadas(montar)
    do_primeiro, primeiro = _recorre(c, c.ppi[0], "X")
    do_segundo, segundo = _recorre(c, c.ppi[1], "X", "REC-2026-TESTE002")
    assert "2 inscrições desta lista ainda esperam a decisão do recurso" in (
        _recusa(lambda: c.ordenar(PPI)).detail
    )

    _julgar_pelo_comando(primeiro, do_primeiro, "INDEFERIDO")
    assert _recusa(lambda: c.ordenar(PPI)).detail.startswith("1 inscrição")

    _julgar_pelo_comando(segundo, do_segundo, "CORRECAO_FIXADA", sentido=FAVORAVEL)
    # Deferido: a pessoa voltou, e agora falta a nota dela.
    assert "não tem resultado na Etapa G" in _recusa(lambda: c.ordenar(PPI)).detail
    c.avaliar("G", {c.ppi[1]: "80"})
    c.ordenar(PPI)
    assert AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.count() == 1


def test_o_recurso_que_nao_devolve_ninguem_a_lista_nao_a_segura(montar):
    c = _todas_eliminadas(montar)
    # De outra lista, e contra a nota de uma Etapa que não foi a que eliminou.
    _recorre(c, c.ampla[0], "X", "REC-2026-AMPLA001")
    _recorre(c, c.ppi[0], "P", "REC-2026-PPI00001")

    c.ordenar(PPI)

    assert not AtoDeOrdenacao.objects.get(lista_id=PPI).posicoes.exists()


def test_o_recurso_contra_a_publicacao_alcanca_as_etapas_do_marco(montar):
    """Contra o resultado divulgado, a decisão corrige as Etapas daquele marco, e só elas."""
    import uuid

    from django.utils import timezone

    from processo_seletivo.divulgacao.models import PublicacaoResultado

    c = montar([_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)], le="XG", alimenta=None)
    c.avaliar("X", {**dict.fromkeys(c.ampla, "90"), **dict.fromkeys(c.ppi, "10")})
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    c.ordenar(None)
    publicacao = PublicacaoResultado.objects.create(
        edital=c.edital,
        ato=AtoDeOrdenacao.objects.get(),
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        natureza="PRELIMINAR",
        conteudo_publico=b"{}",
        conteudo_publico_hash="0" * 64,
        publicado_por="cpf:publicadora",
        publicado_em=timezone.now(),
        signatario_id=uuid.uuid4(),
        signatario_nome="Diretora-Geral",
        signatario_cargo="Diretoria",
    )
    versao = c.edital.versoes_consolidadas.latest("materialized_at")
    interpor(inscricao=c.ppi[0], versao=versao, publicacao=publicacao)

    assert "ainda espera a decisão do recurso" in _recusa(lambda: c.ordenar(PPI)).detail


def _ordenar_o_seguinte(c, lista):
    recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO_SEGUINTE, "lista_id": lista}
    proposta = calcular_ordem(edital=c.edital, **recorte)
    c._ato(emitir_ordem, **recorte, confirmacao_do_calculo=assinatura_da_proposta(proposta))
    return AtoDeOrdenacao.objects.get(marco_id=MARCO_SEGUINTE, lista_id=lista)


def _eliminadas_antes_do_corte(montar):
    """As três da lista reprovadas na Prova; o corte da Prova manda à Etapa que o marco seguinte
    lê."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("95", "90", "10", "20", "30"),
        segundo_le="G",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    return c


def test_o_recurso_deferido_segura_ate_o_corte_anterior_ser_refeito(montar):
    """Deferido o recurso, a lista ficava livre com o corte de antes, que não leu quem voltou."""
    c = _eliminadas_antes_do_corte(montar)
    resultado, recurso = _recorre(c, c.ppi[0], "P")
    assert "a decisão do recurso" in _recusa(lambda: _ordenar_o_seguinte(c, PPI)).detail

    admitir(recurso)
    decisao = decidir(
        recurso,
        protegido=resultado,
        consequencia="HABILITADA",
        forma="PONTUADA",
        pontuacao="88.0000",
        versao=c.edital.versoes_consolidadas.latest("materialized_at"),
    )
    superar(resultado, decisao, pontuacao="88.0000")

    assert "ainda espera a definição de quem avança" in (
        _recusa(lambda: _ordenar_o_seguinte(c, PPI)).detail
    )


def _deferir(c, pessoa, letra, pontuacao="88.0000"):
    resultado, recurso = _recorre(c, pessoa, letra)
    _julgar_pelo_comando(recurso, resultado, "CORRECAO_FIXADA", pontuacao=pontuacao)


def test_a_lista_da_ampla_tambem_espera_quem_ganhou_o_recurso(montar):
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("30", "20", "10", "20", "30"),
        segundo_le="G",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    _deferir(c, c.ampla[0], "P")

    assert "ainda espera a definição de quem avança" in (
        _recusa(lambda: _ordenar_o_seguinte(c, None)).detail
    )


def test_a_ampla_declarada_como_modalidade_nao_espera_um_corte_que_nao_existe(montar):
    """A Modalidade que o Perfil aponta como a ampla não tem lista nem corte próprios: esperar por
    eles seguraria a classificação para sempre."""
    c = montar(
        [_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)],
        alvo=1,
        segundo_le="G",
        ampla_declarada=True,
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("X", {**dict.fromkeys(c.inscricoes, "70"), c.ampla[0]: "10", c.ppi[0]: "10"})

    assert not _ordenar_o_seguinte(c, None).posicoes.exists()


def _ate_o_corte_do_seguinte(c, *listas):
    for lista in listas:
        _ordenar_o_seguinte(c, lista)
        recorte = {"perfil_id": PROFILE_ID, "marco_id": MARCO_SEGUINTE, "lista_id": lista}
        corte = calcular_corte(edital=c.edital, **recorte)
        c._ato(emitir_corte, **recorte, confirmacao_do_calculo=assinatura_do_corte(corte))


def _refazer(c, marco, *listas):
    for lista in listas:
        recorte = {**c._recorte(lista), "marco_id": marco}
        vigente = ato_vigente(edital=c.edital, marco_id=marco, lista_id=lista)
        proposta = calcular_ordem(edital=c.edital, **recorte)
        c._ato(
            emitir_ordem,
            **recorte,
            confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=vigente),
            motivo="Nota registrada",
        )
    for lista in listas:
        recorte = {**c._recorte(lista), "marco_id": marco}
        geracao = geracao_vigente(edital=c.edital, **recorte)
        corte = calcular_corte(edital=c.edital, **recorte)
        c._ato(
            emitir_corte,
            **recorte,
            confirmacao_do_calculo=assinatura_do_corte(corte, geracao=geracao),
            motivo="Nota registrada",
        )


def _ocupar_o_seguinte(c, **campos):
    return c._ato(
        emitir_apuracao,
        perfil_id=PROFILE_ID,
        marco_id=MARCO_SEGUINTE,
        lista_id=PPI,
        **campos,
    )


def _com_sorteio_antes(montar, **campos):
    return montar(
        [_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)],
        le="X",
        alimenta="G",
        sorteia_quem_passou_em="X",
        segundo_le="G",
        **campos,
    )


def _que_avancaram(c):
    from processo_seletivo.classificacao.models import ItemDoCorte

    avancou = ItemDoCorte.objects.filter(consequencia=ItemDoCorte.Consequencia.PROGREDIU)
    dentro = set(avancou.values_list("inscricao_id", flat=True))
    return [i for i in c.inscricoes if i.id in dentro]


def test_o_habilitado_por_recurso_fora_do_sorteio_anterior_segura_a_vaga(montar):
    """O corte de sorteio não fica desatualizado quando alguém volta: a vaga reservada passava à
    ampla com a pessoa habilitada e fora do sorteio."""
    c = _com_sorteio_antes(montar, alvo=5)
    sorteada, reabilitada, eliminada = c.ppi
    c.avaliar(
        "X", {**dict.fromkeys([*c.ampla, sorteada], "90"), reabilitada: "10", eliminada: "10"}
    )
    c.sortear(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), sorteada: "10"})
    _ate_o_corte_do_seguinte(c, None, PPI)
    _deferir(c, reabilitada, "X")

    recusa = _recusa(lambda: _ocupar_o_seguinte(c))

    assert "1 inscrição desta lista ainda espera a definição de quem avança" in recusa.detail
    assert "Refaça primeiro o sorteio do marco anterior" in recusa.detail
    assert not MovimentoDeVaga.objects.exists()


def test_o_sorteio_anterior_que_ficou_para_tras_segura_a_vaga(montar):
    """Ninguém novo: quem ficou além do corte pode entrar por ele no sorteio que falta refazer."""
    from processo_seletivo.sorteios.application.relacao import publicar_relacao

    c = _com_sorteio_antes(montar, alvo=1)
    c.avaliar("X", dict.fromkeys(c.inscricoes, "90"))
    c.sortear(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {i: "10" if i in c.ppi else "90" for i in _que_avancaram(c)})
    _ate_o_corte_do_seguinte(c, None, PPI)
    c._ato(publicar_relacao, **c._recorte(PPI), motivo="Extração retificada")

    assert "Refaça primeiro o sorteio" in _recusa(lambda: _ocupar_o_seguinte(c)).detail


def test_a_nota_que_chega_depois_do_corte_segura_a_vaga_ate_o_marco_anterior_ser_refeito(montar):
    """Sem recurso nenhum: o corte não fica desatualizado pela nota nova, e a classificação fica. O
    aviso mandava registrar o resultado, e registrá-lo soltava a vaga."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("95", "90", "85", None, "20"),
        alvo=1,
        segundo_le="G",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    chamada, atrasada, _ = c.ppi
    c.avaliar("G", {c.ampla[0]: "90", chamada: "10"})
    _ate_o_corte_do_seguinte(c, None, PPI)
    assert "ainda espera resultado na Etapa P" in _recusa(lambda: _ocupar_o_seguinte(c)).detail

    c.avaliar("P", {atrasada: "88"})
    assert "ainda espera a definição de quem avança" in (
        _recusa(lambda: _ocupar_o_seguinte(c)).detail
    )

    # A saída: refazer o marco anterior, avaliar quem ele passa a chamar e refazer o seguinte.
    _refazer(c, MARCO, None, PPI)
    assert _recusa(lambda: _ocupar_o_seguinte(c)).code == nomes.CESSAO_COM_PENDENCIA
    c.avaliar("G", {atrasada: "80"})
    _refazer(c, MARCO_SEGUINTE, None, PPI)
    ocupada = _ocupar_o_seguinte(c)
    assert (ocupada["efetivas"], ocupada["ocupadas"]) == (1, 1)
    assert not MovimentoDeVaga.objects.exists()


def test_quem_perdeu_a_reserva_nao_prende_a_ampla(montar):
    """Só concorre pela ampla, e a relação da reserva a exclui: esperar que entre nela não teria
    fim."""
    c = montar(
        [_de_nota("P", 1), _verificacao(2), _de_nota("X", 3), _de_nota("Y", 4), _de_nota("G", 5)],
        le="X",
        alimenta="G",
        sorteia_quem_passou_em="X",
        segundo_le="G",
        alvo=1,
    )
    c.avaliar("V", dict.fromkeys(c.ppi, DESFAVORAVEL))
    c.avaliar("X", dict.fromkeys(c.inscricoes, "90"))
    c.sortear(None)
    c.cortar(None)
    avancaram = _que_avancaram(c)
    c.avaliar("Y", {i: "10" if i in avancaram else "90" for i in c.inscricoes})

    assert not _ordenar_o_seguinte(c, None).posicoes.exists()


def test_a_lista_de_zero_vaga_nao_espera_o_sorteio_dela(montar):
    c = montar(
        [
            _de_nota("P", 1),
            _de_nota("X", 2),
            _de_nota("Y", 3),
            _de_nota("G", 4),
        ],
        le="X",
        alimenta="G",
        sorteia_quem_passou_em="X",
        segundo_le="G",
        vagas_da_ppi=0,
        muda=_pelo_quadro,
    )
    c.avaliar("X", dict.fromkeys(c.inscricoes, "90"))
    c.sortear(None)
    c.cortar(None)
    avancaram = _que_avancaram(c)
    c.avaliar("Y", {i: "10" if i in avancaram else "90" for i in c.inscricoes})

    assert not _ordenar_o_seguinte(c, PPI).posicoes.exists()


def test_quem_falta_avaliar_no_marco_anterior_segura_mesmo_com_a_etapa_do_meio_parada(montar):
    """A Etapa do meio sem resultado nenhum escondia quem ainda devia a nota da anterior."""
    c = montar(
        [
            _de_nota("P", 1),
            _de_nota("X", 2),
            _de_nota("Y", 3),
            _de_nota("G", 4),
        ],
        le="PX",
        alvo=5,
        segundo_le="G",
    )
    chamada, _, eliminada = c.ppi
    c.avaliar("X", {**dict.fromkeys([*c.ampla, chamada], "90"), eliminada: "10"})
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), chamada: "10"})
    _ate_o_corte_do_seguinte(c, None, PPI)

    assert "1 inscrição desta lista ainda espera resultado na Etapa X" in (
        _recusa(lambda: _ocupar_o_seguinte(c)).detail
    )


@pytest.mark.parametrize("com_recurso", [False, True])
def test_quem_o_corte_deixou_fora_nao_deve_as_etapas_seguintes(montar, com_recurso):
    """O corte leva à Etapa X, e a classificação final lê a G. Quem ficou além dele nunca terá nota
    em X nem em G: cobrá-la seguraria a vaga para sempre."""
    c = montar(
        [_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)],
        notas=("95", "90", "85", "80", "10"),
        alvo=1,
        alimenta="X",
        segundo_le="G",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("X", dict.fromkeys([c.ampla[0], c.ppi[0]], "90"))
    c.avaliar("G", {c.ampla[0]: "90", c.ppi[0]: "10"})
    _ate_o_corte_do_seguinte(c, None, PPI)
    if com_recurso:
        _deferir(c, c.ppi[2], "P", "99.0000")
        assert "a definição de quem avança" in _recusa(lambda: _ocupar_o_seguinte(c)).detail
        assert not MovimentoDeVaga.objects.exists()
    else:
        assert _ocupar_o_seguinte(c)["efetivas"] == 0


def _pelo_quadro(perfil):
    for marco in perfil["classificationMilestones"]:
        marco["cutRule"].update(targetKind="FROM_VACANCY_TABLE", targetCount=None)


def test_a_cotista_que_ainda_pode_avancar_pela_ampla_segura_a_vaga(montar):
    """A lista dela já foi cortada, e a ampla, por onde ela também concorre, ainda não."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("95", "10", "99", "98", "20"),
        vagas_da_ampla=3,
        segundo_le="G",
        muda=_pelo_quadro,
    )
    c.ordenar(None, PPI)
    c.cortar(PPI)
    chamada, alem_do_corte, _ = c.ppi
    c.avaliar("G", {chamada: "10"})
    _ate_o_corte_do_seguinte(c, PPI)

    assert "a definição de quem avança" in _recusa(lambda: _ocupar_o_seguinte(c)).detail

    # A saída: definido quem avança pela ampla, ela passa a ter uma avaliação a fazer.
    c.cortar(None)
    assert alem_do_corte in c.quem_participa("G")


def _com_sorteio_no_fim(montar, habilita, etapas, **campos):
    """O primeiro marco, por nota, manda à Etapa X; o último sorteia quem passou em `habilita`."""

    def no_fim(perfil):
        primeiro, ultimo = perfil["classificationMilestones"]
        primeiro["cutRule"]["governedStage"] = ETAPAS["X"]
        ultimo.update(
            stages=[ETAPAS[habilita]],
            orderProduction="POR_SORTEIO",
            drawMethod={**METODO, "qualifyingStageId": ETAPAS[habilita]},
        )

    c = montar(
        etapas,
        alimenta="X",
        segundo_le=habilita,
        alvo=1,
        vagas_da_ppi=2,
        notas=("95", "90", "85", "80", "10"),
        muda=no_fim,
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    for letra in dict.fromkeys(["X", habilita]):
        c.avaliar(letra, {c.ampla[0]: "90", c.ppi[0]: "90"})
    c.sortear(None, PPI, marco=MARCO_SEGUINTE)
    for lista in (None, PPI):
        recorte = c._recorte(lista, MARCO_SEGUINTE)
        corte = calcular_corte(edital=c.edital, **recorte)
        c._ato(emitir_corte, **recorte, confirmacao_do_calculo=assinatura_do_corte(corte))
    return c


def test_com_o_marco_final_por_sorteio_o_recurso_da_classificacao_anterior_segura_a_vaga(montar):
    c = _com_sorteio_no_fim(montar, "X", [_de_nota("P", 1), _de_nota("X", 2)])
    assert _conferencia_do_seguinte(c)[PPI]["situacao"] == conducao_do_marco.PRATICAR

    _deferir(c, c.ppi[2], "P", "99.0000")

    assert _recusa(lambda: _ocupar_o_seguinte(c)).code == nomes.CESSAO_COM_PENDENCIA
    assert not MovimentoDeVaga.objects.exists()
    assert _conferencia_do_seguinte(c)[PPI]["situacao"] == conducao_do_marco.IMPEDIDO


def test_com_o_marco_final_por_sorteio_quem_foi_cortado_antes_nao_prende_a_vaga(montar):
    """Quem ficou além do corte nunca terá resultado na Etapa que habilita ao sorteio."""
    c = _com_sorteio_no_fim(montar, "Y", [_de_nota("P", 1), _de_nota("X", 2), _de_nota("Y", 3)])

    ocupada = _ocupar_o_seguinte(c)

    # O sorteio decide se a cotista ocupa pela ampla ou pela reserva: cede 2 vagas ou 1.
    assert ocupada["efetivas"] == ocupada["ocupadas"]
    assert MovimentoDeVaga.objects.get().quantidade == 2 - ocupada["ocupadas"]


def _conferencia_do_seguinte(c):
    conteudo = c.edital.versoes_consolidadas.latest("materialized_at").content
    (perfil,) = conteudo["profiles"]
    marco = perfil["classificationMilestones"][-1]
    itens = conducao_do_marco._alcance_da_apuracao(c.edital, conteudo, perfil, marco)
    return {item["lista_id"]: item for item in itens}


def test_a_definitiva_que_deixou_de_conferir_nao_apaga_a_orientacao_do_edital(montar, monkeypatch):
    """O marco anterior não se recalcula, e a leitura da lista vazia derrubava o Centro."""
    from processo_seletivo.classificacao.application import calculo
    from processo_seletivo.divulgacao.application.definitivas_da_etapa import (
        CODIGOS_DA_DEFINITIVA_DA_ETAPA,
    )

    c = montar([_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)], segundo_le="G", alvo=1)
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("X", {**dict.fromkeys(c.inscricoes, "70"), c.ppi[0]: "10"})
    c.avaliar("G", {c.ampla[0]: "90"})
    original = calculo.definitivas_do_recorte

    def quebrada(edital, conteudo, perfil_id, marco_id, *resto):
        if str(marco_id) == MARCO:
            raise DomainError(min(CODIGOS_DA_DEFINITIVA_DA_ETAPA), "Deixou de conferir.", 409)
        return original(edital, conteudo, perfil_id, marco_id, *resto)

    monkeypatch.setattr(calculo, "definitivas_do_recorte", quebrada)

    assert andamento.do_edital(c.edital, ator_institucional("maria")) is not None


@pytest.mark.parametrize("com_recurso", [False, True])
def test_tres_marcos_encadeados(montar, com_recurso):
    """Quem o primeiro corte deixou de fora não deve resultado ao segundo marco, e não prende a
    lista do terceiro. Quem volta ao primeiro por recurso a segura."""

    def no_meio(perfil):
        primeiro, ultimo = perfil["classificationMilestones"]
        perfil["classificationMilestones"] = [
            {**primeiro, "cutRule": {**primeiro["cutRule"], "governedStage": ETAPAS["X"]}},
            {
                **primeiro,
                "id": MARCO_DO_MEIO,
                "code": "MEIO",
                "name": "Do meio",
                "stages": [ETAPAS["X"]],
            },
            ultimo,
        ]

    c = montar(
        [_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)],
        notas=("95", "90", "85", "80", "10"),
        alvo=1,
        segundo_le="G",
        muda=no_meio,
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("X", {c.ampla[0]: "95", c.ppi[0]: "90"})
    for lista in (None, PPI):
        recorte = {**c._recorte(lista), "marco_id": MARCO_DO_MEIO}
        proposta = calcular_ordem(edital=c.edital, **recorte)
        c._ato(emitir_ordem, **recorte, confirmacao_do_calculo=assinatura_da_proposta(proposta))
        corte = calcular_corte(edital=c.edital, **recorte)
        c._ato(emitir_corte, **recorte, confirmacao_do_calculo=assinatura_do_corte(corte))
    c.avaliar("G", {c.ampla[0]: "90", c.ppi[0]: "10"})
    _ate_o_corte_do_seguinte(c, None, PPI)
    if com_recurso:
        _deferir(c, c.ppi[2], "P", "99.0000")
        assert "ainda espera" in _recusa(lambda: _ocupar_o_seguinte(c)).detail
        assert not MovimentoDeVaga.objects.exists()
    else:
        assert _ocupar_o_seguinte(c)["efetivas"] == 0


def test_sem_recurso_a_lista_do_marco_seguinte_sai_vazia_como_antes(montar):
    c = _eliminadas_antes_do_corte(montar)
    assert not _ordenar_o_seguinte(c, PPI).posicoes.exists()


@pytest.mark.parametrize(("letra", "segura"), [("X", False), ("P", True)])
def test_quem_ficou_alem_do_corte_so_segura_pela_nota_que_o_corte_leu(montar, letra, segura):
    c = montar([_de_nota("P", 1), _de_nota("X", 2), _de_nota("G", 3)], alvo=1, segundo_le="G")
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("X", {**dict.fromkeys(c.inscricoes, "70"), c.ppi[0]: "10"})
    c.avaliar("G", {c.ampla[0]: "90"})
    _recorre(c, c.ppi[1], letra)

    if segura:
        assert "a decisão do recurso" in _recusa(lambda: _ordenar_o_seguinte(c, PPI)).detail
    else:
        assert not _ordenar_o_seguinte(c, PPI).posicoes.exists()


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
    assert espera.o_que_fazer(lida) == "Defina primeiro quem avança no marco anterior."
    c.cortar(PPI)
    assert esperam() == espera.NINGUEM


# --- 3. O empate na última vaga -----------------------------------------------------------------


@pytest.fixture
def empatadas(montar):
    """Uma vaga na ampla, e uma pessoa sem reserva empatada com uma cotista. As listas foram
    apuradas antes de a Etapa habilitar alguém, e o empate só passou a decidir depois."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("90", "80", "90", "75", "70"),
        reversao="ON_EXHAUSTION",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.apurar(None)
    c.apurar(PPI)
    c.avaliar("G", dict.fromkeys([c.ampla[0], c.ppi[0], c.ppi[1]], "90"))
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


def test_com_o_empate_nenhuma_chamada_nova_sai_e_a_recusa_tem_nome(empatadas):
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
                emitir_apuracao, **c._recorte(lista), motivo="Etapa concluída"
            )
        )
        assert apurada.code == nomes.EMPATE_NA_FRONTEIRA_DO_ALVO
        assert leitura_do_recorte(edital=c.edital, **c._recorte(lista))["empate"]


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


def test_a_ocupacao_explica_o_empate_uma_vez_e_diz_a_causa_em_cada_lista(
    empatadas, client, seletor_ligado
):
    """277: a saída se lê no alto; a linha diz só a causa, e o detalhe da lista, tudo."""
    from tests.interface.conftest import identificar

    c = empatadas
    identificar(client, "carlos", ["gestor"])

    vagas = client.get(reverse("interface:ocupacao", args=[c.edital.id, MARCO])).context["vagas"]

    (explicacao,) = vagas["complemento"]
    assert explicacao.startswith("Ampla concorrência: 2 pessoas estão empatadas no 1º lugar")
    assert "A comissão precisa resolver o empate" in explicacao
    for linha, onde in zip(vagas["linhas"], ("desta lista", "da ampla concorrência"), strict=True):
        causa = f"2 pessoas estão empatadas no 1º lugar, e não há vaga {onde} para todas."
        assert linha["motivos"] == [causa]


@pytest.fixture
def empate_sem_cotista(montar):
    """Duas vagas na ampla: a cotista em primeiro é titular certa, e o empate é de duas pessoas sem
    reserva pela segunda. A outra cotista ocupa a vaga reservada e já foi chamada."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("90", "90", "95", "85", "75"),
        vagas_da_ampla=2,
        alvo=3,
        reversao="ON_EXHAUSTION",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", dict.fromkeys(c.ppi, "90"))
    c.apurar(None)
    c.apurar(PPI)
    convocar(c.edital, c.gestor, c.ppi[0], idempotency_key="265-primeira")
    convocar(c.edital, c.gestor, c.ppi[1], lista_id=PPI, idempotency_key="265-reservada")
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    return c


def test_o_empate_de_quem_nao_concorre_pela_reserva_nao_trava_a_reserva(empate_sem_cotista):
    c = empate_sem_cotista
    _, reservada, seguinte = c.ppi

    lida = leitura_do_recorte(edital=c.edital, **c._recorte(PPI))

    # A leitura é a de antes do empate: quem ocupa a ampla com certeza não volta à fila da reserva,
    # quem ocupa a reserva continua ocupando, e ninguém fica "a mais".
    assert lida["empate"] == ""
    assert lida["ocupando"] == {str(reservada.id)}
    assert lida["aMais"] == 0
    assert [pessoa["id"] for pessoa in lida["fila"]] == [seguinte.id]
    assert c.celula(andamento.CONVOCACAO, PPI).situacao != andamento.IMPEDIDO
    # E a ocupação dela se define de novo, com o empate da ampla ainda por resolver.
    refeita = c._ato(emitir_apuracao, **c._recorte(PPI), motivo="Etapa concluída")
    assert (refeita["efetivas"], refeita["ocupadas"]) == (1, 1)


def test_a_faixa_vazia_se_le_com_o_empate_so_na_ampla(montar):
    """Com a fila esgotada e uma chamada em aberto, o Centro pergunta se a próxima faixa alcança
    alguém. O empate de quem não concorre por esta lista não chega à leitura dela, e estourava."""
    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("90", "90", "85", "80", "75"),
        reversao="ON_EXHAUSTION",
        vagas_da_ppi=2,
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {c.ppi[0]: "90", c.ppi[1]: "10"})
    c.apurar(None)
    c.apurar(PPI)
    convocar(c.edital, c.gestor, c.ppi[0], lista_id=PPI, idempotency_key="265-faixa")
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))

    assert andamento.do_edital(c.edital, ator_institucional("maria")) is not None
    assert c.celula(andamento.CONVOCACAO, PPI).situacao != andamento.IMPEDIDO


def test_a_destinacao_conta_quem_ocupa_a_ampla_com_certeza(montar):
    """A cotista em primeiro ocupa a ampla, e a reserva tem uma vaga ocupada de duas. Com o empate
    dado por ampla vazia, a prévia via duas, e mandava apurar de novo sem que isso resolvesse."""
    from processo_seletivo.ocupacao.application.destinacao import previa_da_destinacao
    from tests.integration.ocupacao.test_condicao_do_esgotamento import DEFINITIVO

    c = montar(
        [_de_nota("P", 1), _de_nota("G", 2)],
        notas=("90", "90", "95", "85", "75"),
        vagas_da_ampla=2,
        vagas_da_ppi=2,
        alvo=3,
        reversao="ON_EXHAUSTION",
    )
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys([*c.ampla, *c.ppi[:2]], "90"), c.ppi[2]: "10"})
    assert c.apurar(PPI).ocupadas == 1

    previa = previa_da_destinacao(edital=c.edital, **c._recorte(PPI), fatos_externos=DEFINITIVO)

    # A razão verdadeira, e não "a apuração está obsoleta".
    codigos = [impedimento.codigo for impedimento in previa["situacao"]["impedimentos"]]
    assert codigos == ["ocupacao_pela_ampla_pode_mudar"]


@pytest.mark.parametrize("reversao", ["ON_EXHAUSTION", "ON_BALANCE"])
def test_o_caso_de_cpf_pendente_impede_a_ocupacao_tambem_no_centro(montar, reversao):
    from django.utils import timezone

    from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente

    c = montar([_de_nota("P", 1)], alimenta=None, reversao=reversao)
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.create(
        edital=c.edital,
        cpf_normalizado=c.ppi[0].cpf_normalizado,
        detectado_em=agora,
        alterado_em=agora,
    )

    conferencia = _conferencia_da_ocupacao(c)
    for lista in (None, PPI):
        assert _recusa(lambda lista=lista: c.apurar(lista)).code == "coincidencia_de_cpf_pendente"
        assert conferencia[lista]["situacao"] == conducao_do_marco.IMPEDIDO
        assert c.celula(andamento.APURACAO, lista).situacao == andamento.IMPEDIDO


def test_a_chamada_ja_feita_se_corrige_com_o_empate_por_resolver(empate_sem_cotista):
    c = empate_sem_cotista
    assert leitura_do_recorte(edital=c.edital, **c._recorte(None))["empate"]

    assert convocar(
        c.edital, c.gestor, c.ppi[0], idempotency_key="265-corrigida", motivo="Prazo errado"
    )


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
    assert "1 vaga(s) · 3 na classificação, sem definição de até quem podia ser convocado" in saida
    assert "Pretos, pardos e indígenas" in saida
    assert (MovimentoDeVaga.objects.count(), ApuracaoDeOcupacao.objects.count()) == (
        antes_do_inventario
    )
    assert "Não procura" in saida
    # Nem nome, nem protocolo: a saída fica no registro do servidor.
    for inscricao in c.inscricoes:
        assert inscricao.nome not in saida and inscricao.protocolo not in saida


def test_o_inventario_ve_o_recurso_que_estava_sem_resposta(montar, monkeypatch):
    from processo_seletivo.ocupacao.application import pendencias
    from processo_seletivo.ocupacao.management.commands import inventariar_atos_antes_da_hora

    c = montar([_de_nota("P", 1), _de_nota("G", 2)])
    c.ordenar(None, PPI)
    c.cortar(None, PPI)
    c.avaliar("G", {**dict.fromkeys(c.ampla, "90"), c.ppi[0]: "10", c.ppi[1]: "20"})
    _recorre(c, c.ppi[0], "G")
    with monkeypatch.context() as antes:
        antes.setattr(pendencias, "recusar_cessao", lambda **_: None)
        c.apurar(PPI)

    [(_, por_que)] = inventariar_atos_antes_da_hora.cessoes_antes_da_hora()
    assert por_que == "1 com recurso sem resposta"


def test_o_inventario_ve_a_lista_vazia_com_recurso_sem_resposta(montar, monkeypatch):
    from processo_seletivo.classificacao.application import lista_vazia
    from processo_seletivo.ocupacao.management.commands import inventariar_atos_antes_da_hora

    c = _todas_eliminadas(montar)
    _recorre(c, c.ppi[0], "X")
    with monkeypatch.context() as antes:
        antes.setattr(lista_vazia, "recusar", lambda _: None)
        c.ordenar(PPI)

    [(_, por_que)] = inventariar_atos_antes_da_hora.classificacoes_vazias_antes_da_hora()
    assert por_que == "1 com recurso sem resposta"


def test_o_inventario_ve_quem_ja_tinha_ganhado_o_recurso(montar, monkeypatch):
    """Eliminada um dia e reabilitada antes do ato: esperava a Etapa seguinte, e não estava fora."""
    from processo_seletivo.classificacao.application import lista_vazia
    from processo_seletivo.ocupacao.management.commands import inventariar_atos_antes_da_hora

    c = _com_etapa_no_meio(montar, notas=("95", "90", "10", "20", "30"))
    c.avaliar("X", dict.fromkeys(c.ampla, FAVORAVEL))
    c.avaliar("G", dict.fromkeys(c.ampla, "90"))
    resultado, recurso = _recorre(c, c.ppi[0], "P")
    _julgar_pelo_comando(recurso, resultado, "CORRECAO_FIXADA", pontuacao="88.0000")
    with monkeypatch.context() as antes:
        antes.setattr(lista_vazia, "recusar", lambda _: None)
        c.ordenar(PPI)

    achados = inventariar_atos_antes_da_hora.classificacoes_vazias_antes_da_hora()
    assert [por_que for _, por_que in achados] == ["1 inscrição(ões) sem eliminação na data"]
