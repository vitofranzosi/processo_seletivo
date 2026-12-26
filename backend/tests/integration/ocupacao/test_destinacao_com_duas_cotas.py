"""A destinação de uma cota muda quem ocupa a outra (155, achados da revisão de 26/12/2026).

O cenário: uma vaga na ampla, uma na PPI e uma na PcD; ninguém se declarou PPI, e todos os inscritos
são PcD. O 1º da ordem é titular da ampla, e o 2º, da PcD. Destinada a vaga da PPI, a ampla passa a
ter duas, e o 2º é titular dela também: a vaga da PcD é do 3º.
"""

import pytest

from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.interface.destinacao_da_vaga import Composicao
from processo_seletivo.ocupacao.application import destinacao, selectors
from processo_seletivo.ocupacao.domain import destinacao as conta
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import MovimentoDeVaga
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_sorteada import LISTA_PCD, LISTA_PPI, certame_sorteado_com_quadro
from tests.fixtures.sorteio import MARCO
from tests.integration.ocupacao.test_concomitancia import apurar, habilitar
from tests.integration.ocupacao.test_condicao_do_esgotamento import DEFINITIVO

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def montar(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    def fazer(prefixo, quantos=3):
        from tests.fixtures.bolsista import emitir_cortes

        certame = certame_sorteado_com_quadro(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo=prefixo,
            com_corte=True,
            alvo=5,
            quantos=quantos,
            cotistas_ppi=0,
            cotistas_pcd=quantos,
            geral=1,
            ppi=1,
            pcd=1,
            reversao=nomes.REVERSAO_POR_ESGOTAMENTO,
        )
        emitir_cortes(certame, gestor, prefixo, listas=(None, LISTA_PCD))
        habilitar(certame, certame["inscricoes"])
        apurar(certame, gestor, chave=f"{prefixo}-ampla")
        apurar(certame, gestor, lista_id=LISTA_PCD, chave=f"{prefixo}-pcd")
        return certame

    return fazer


def recorte(certame, lista):
    return {
        "edital": certame["edital"],
        "perfil_id": PROFILE_ID,
        "marco_id": MARCO,
        "lista_id": lista,
    }


def destinar(certame, gestor, lista=LISTA_PPI, fatos=None, chave="duas-cotas-d"):
    fatos = fatos or Composicao()
    previa = destinacao.previa_da_destinacao(**recorte(certame, lista), fatos_externos=fatos)
    return destinacao.destinar_vaga(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        **{k: v for k, v in recorte(certame, lista).items() if k != "edital"},
        assinatura=previa["assinatura"],
        fatos_externos=fatos,
        idempotency_key=chave,
        correlation_id="teste-155",
    )


def previa_de_desfazer(certame):
    from processo_seletivo.convocacao.application.dependentes import chamadas_dependentes

    return destinacao.previa_do_desfazimento_da_destinacao(
        edital=certame["edital"],
        movimento_id=MovimentoDeVaga.objects.get(especie=nomes.MOVIMENTO_REVERSAO).id,
        chamadas_dependentes=chamadas_dependentes,
    )


def desfazer(certame, gestor):
    from processo_seletivo.convocacao.application.dependentes import chamadas_dependentes

    previa = previa_de_desfazer(certame)
    return destinacao.desfazer_destinacao(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        movimento_id=previa["movimento"].id,
        motivo="Engano",
        assinatura=previa["assinatura"],
        chamadas_dependentes=chamadas_dependentes,
        idempotency_key="duas-cotas-u",
        correlation_id="teste-155",
    )


def causas(certame, lista):
    vigente = selectors.apuracao_vigente(**recorte(certame, lista))
    return [c["causa"] for c in selectors.causas_de_obsolescencia(vigente)]


def ocupando(certame, lista):
    return {str(i) for i in contexto_do_recorte(**recorte(certame, lista))["ocupando"]}


def test_destinar_uma_cota_torna_a_outra_obsoleta(montar, gestor):
    certame = montar("duas-a")
    assert causas(certame, LISTA_PCD) == []

    destinar(certame, gestor)

    assert causas(certame, LISTA_PCD) == [nomes.CAUSA_MOVIMENTO_POSTERIOR]


@pytest.mark.parametrize("ordem", [(None, LISTA_PCD), (LISTA_PCD, None)], ids=["ampla", "pcd"])
def test_reapuradas_em_qualquer_ordem_ninguem_ocupa_duas_listas(montar, gestor, ordem):
    certame = montar("duas-b")
    destinar(certame, gestor)

    for n, lista in enumerate(ordem):
        apurar(certame, gestor, lista_id=lista, chave=f"duas-b-{n}", motivo="Vaga destinada")

    ampla, pcd = ocupando(certame, None), ocupando(certame, LISTA_PCD)
    assert (len(ampla), len(pcd)) == (2, 1)
    assert not ampla & pcd, "o terceiro ocupa a PcD"
    assert causas(certame, None) == causas(certame, LISTA_PCD) == []


def test_desfeita_a_destinacao_o_ato_nao_decide_sobre_o_saldo_velho(montar, gestor):
    """Só dois inscritos: com a vaga destinada, a PcD fica sem ninguém. Desfeita, ela volta ao 2º —
    e destiná-la sobre a apuração anterior tiraria a vaga dele."""
    certame = montar("duas-c", quantos=2)
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-c-a2", motivo="Vaga recebida")
    apurar(certame, gestor, lista_id=LISTA_PCD, chave="duas-c-p2", motivo="Vaga destinada")
    desfazer(certame, gestor)
    apurar(certame, gestor, chave="duas-c-a3", motivo="Destinação desfeita")

    assert causas(certame, LISTA_PCD) == [nomes.CAUSA_MOVIMENTO_POSTERIOR]
    with pytest.raises(DomainError) as erro:
        destinar(certame, gestor, LISTA_PCD, DEFINITIVO, chave="duas-c-roubo")
    assert erro.value.code == nomes.DESTINACAO_IMPEDIDA


def test_a_conta_de_agora_impede_o_ato_mesmo_sem_causa_nomeada(montar, gestor, monkeypatch):
    """A segunda trava: quem ocupa pela ampla muda também com a ordem, o corte e o quadro dela."""
    certame = montar("duas-d", quantos=2)
    destinar(certame, gestor)
    apurar(certame, gestor, lista_id=LISTA_PCD, chave="duas-d-p2", motivo="Vaga destinada")
    desfazer(certame, gestor)
    monkeypatch.setattr(selectors, "causas_de_obsolescencia", lambda *_, **__: [])

    lida = destinacao.leitura_da_vaga(**recorte(certame, LISTA_PCD), fatos_externos=DEFINITIVO)

    assert lida["saldo"] == 1
    assert conta.APURACAO_OBSOLETA in [i.codigo for i in lida["situacao"]["impedimentos"]]


def test_quem_foi_chamado_na_cota_que_a_vaga_abriu_impede_desfazer(montar, gestor):
    """Desfazer devolveria o 2º à PcD, com a vaga dela já dada ao 3º."""
    from tests.integration.convocacao.test_suplencia import chamar

    certame = montar("duas-e")
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-e-a2", motivo="Vaga recebida")
    apurar(certame, gestor, lista_id=LISTA_PCD, chave="duas-e-p2", motivo="Vaga destinada")
    assert previa_de_desfazer(certame)["recusa"] is None
    (terceiro,) = ocupando(certame, LISTA_PCD)
    chamar(certame, gestor, terceiro, lista_id=LISTA_PCD, chave="duas-e-chamar", especie=None)

    recusa = previa_de_desfazer(certame)["recusa"]

    assert recusa[0] == nomes.DESTINACAO_COM_CHAMADA_DEPENDENTE


def test_a_chamada_de_antes_na_outra_cota_nao_impede_desfazer(montar, gestor):
    """O 3º chamado antes da destinação não deve a vaga a ela."""
    from tests.integration.convocacao.test_suplencia import chamar

    certame = montar("duas-f")
    (segundo,) = ocupando(certame, LISTA_PCD)
    chamar(certame, gestor, segundo, lista_id=LISTA_PCD, chave="duas-f-chamar", especie=None)
    destinar(certame, gestor)

    assert previa_de_desfazer(certame)["recusa"] is None
