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
    def fazer(prefixo, quantos=3, pcd=1):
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
            pcd=pcd,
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
    """Desfazer devolveria o 2º à PcD, com a vaga dela já dada ao 3º.

    **Só quando a vaga era mesmo do 2º**: a PcD tem sorteio próprio, e se o 3º vinha antes dele ali,
    a vaga já era do 3º e o desfazimento não tira a de ninguém. O caso afirma o que o sorteio der.
    """
    from tests.integration.convocacao.test_suplencia import chamar

    certame = montar("duas-e")
    era_do_segundo = ocupando(certame, LISTA_PCD) == {str(da_ampla(certame)[1].id)}
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-e-a2", motivo="Vaga recebida")
    apurar(certame, gestor, lista_id=LISTA_PCD, chave="duas-e-p2", motivo="Vaga destinada")
    assert previa_de_desfazer(certame)["recusa"] is None
    (terceiro,) = ocupando(certame, LISTA_PCD)
    chamar(certame, gestor, terceiro, lista_id=LISTA_PCD, chave="duas-e-chamar", especie=None)

    recusa = previa_de_desfazer(certame)["recusa"]

    esperada = nomes.DESTINACAO_COM_CHAMADA_DEPENDENTE if era_do_segundo else None
    assert (recusa[0] if recusa else None) == esperada


def test_a_chamada_de_antes_na_outra_cota_nao_impede_desfazer(montar, gestor):
    """O 3º chamado antes da destinação não deve a vaga a ela."""
    from tests.integration.convocacao.test_suplencia import chamar

    certame = montar("duas-f")
    (segundo,) = ocupando(certame, LISTA_PCD)
    chamar(certame, gestor, segundo, lista_id=LISTA_PCD, chave="duas-f-chamar", especie=None)
    destinar(certame, gestor)

    assert previa_de_desfazer(certame)["recusa"] is None


def chamar_a_frente(certame, gestor, inscricao, lista, chave):
    """Chama esta pessoa, com a precedência declarada quando não é a vez dela.

    Cada lista tem o seu sorteio: quem é a 2ª da ampla pode ser qualquer uma da PcD.
    """
    from processo_seletivo.convocacao.application.convocar import convocar

    return convocar(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=lista,
        inscricao_id=inscricao,
        especie=None,
        fundamento="No interesse da Administração.",
        justifica_precedencia=True,
        idempotency_key=chave,
        correlation_id="teste-155",
    )["id"]


def da_ampla(certame):
    from processo_seletivo.classificacao.application.selectors import ato_vigente

    ato = ato_vigente(edital=certame["edital"], marco_id=MARCO, lista_id=None)
    return [p.inscricao for p in sorted(ato.posicoes.all(), key=lambda p: p.posicao)]


def aceitar(certame, gestor, chamada, chave):
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
    from tests.integration.convocacao.test_suplencia import responder

    return responder(certame, gestor, chamada, nomes_da_convocacao.ACEITE, chave)


@pytest.mark.parametrize("aceita", [False, True], ids=["so-chamada", "com-aceite"])
def test_a_conferencia_avisa_de_quem_ja_foi_chamado_por_outra_cota(
    montar, gestor, client, settings, aceita
):
    """A 2ª da ampla foi chamada pela PcD, e com a vaga da PPI passa também a titular da ampla: a
    vaga recebida pode aparecer ocupada por ela. É aviso; em que lista ela fica, a instituição
    decide. Três vagas na PcD, para que a 2ª tenha a dela qualquer que seja o sorteio."""
    from django.urls import reverse

    from tests.interface.conftest import identificar

    settings.INTERFACE_SELETOR_IDENTIDADE = True
    certame = montar("duas-g", pcd=3)

    def conferencia():
        identificar(client, "carlos", ["gestor"])
        return client.post(
            reverse("interface:destinar-vaga", args=[certame["edital"].id, MARCO]),
            {"lista": LISTA_PPI, "chave": "duas-g-conferir"},
        ).content.decode()

    assert "por outra lista também" not in conferencia()
    segunda = da_ampla(certame)[1]
    chamada = chamar_a_frente(certame, gestor, segunda.id, LISTA_PCD, "duas-g-chamar")
    if aceita:
        aceitar(certame, gestor, chamada, "duas-g-aceite")

    pagina = conferencia()

    assert "1 pessoa já chamada por outra lista também contará" in pagina
    assert "Destinar 1 vaga à ampla concorrência" in pagina, "o ato continua"


# --- Desfazer: quem ocuparia depois, e não só quem foi chamado -----------------------------------


def test_o_titular_que_ficou_para_tras_tambem_ocupa(montar, gestor):
    """A 2ª foi chamada à frente da 1ª, com a vaga destinada. Desfeita, a ampla tem uma vaga, e a 1ª
    ainda seria chamada para ela: duas pessoas."""
    certame = montar("duas-h")
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-h-a2", motivo="Vaga recebida")
    chamar_a_frente(certame, gestor, da_ampla(certame)[1].id, None, "duas-h-chamar")

    assert previa_de_desfazer(certame)["recusa"][0] == nomes.DESTINACAO_COM_CHAMADA_DEPENDENTE


def test_quem_aceitou_e_foi_eliminado_noutra_etapa_nao_prende_a_vaga(montar, gestor):
    from uuid import uuid4

    from tests.integration.ocupacao.test_condicao_do_esgotamento import eliminar

    certame = montar("duas-i")
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-i-a2", motivo="Vaga recebida")
    primeira, segunda, _ = da_ampla(certame)
    for n, inscricao in enumerate((primeira, segunda)):
        chamada = chamar_a_frente(certame, gestor, inscricao.id, None, f"duas-i-ch-{n}")
        aceitar(certame, gestor, chamada, f"duas-i-ac-{n}")
    assert previa_de_desfazer(certame)["recusa"][0] == nomes.DESTINACAO_COM_CHAMADA_DEPENDENTE

    eliminar({**certame, "etapa_governada": uuid4()}, [segunda])

    assert previa_de_desfazer(certame)["recusa"] is None


def test_na_outra_cota_com_vaga_para_quem_volta_o_desfazimento_cabe(montar, gestor):
    """A 2ª da ampla volta à PcD, que tem três vagas e uma pessoa chamada depois da destinação."""
    certame = montar("duas-j", pcd=3)
    destinar(certame, gestor)
    apurar(certame, gestor, chave="duas-j-a2", motivo="Vaga recebida")
    apurar(certame, gestor, lista_id=LISTA_PCD, chave="duas-j-p2", motivo="Vaga destinada")
    chamar_a_frente(certame, gestor, da_ampla(certame)[2].id, LISTA_PCD, "duas-j-chamar")

    assert previa_de_desfazer(certame)["recusa"] is None


def test_o_aceite_na_ampla_nao_tira_a_vaga_da_ultima_habilitada_da_cota(
    com_o_primeiro_eliminado, gestor
):
    """O desfecho reapura as outras listas com a identidade do conteúdo, que é texto: a vaga
    destinada saía da janela, e a habilitada, atrás da eliminada, deixava de ser titular."""
    certame, habilitada = com_o_primeiro_eliminado(
        "duas-aceite", reversao=nomes.REVERSAO_POR_ESGOTAMENTO
    )
    destinar(certame, gestor, LISTA_PPI, DEFINITIVO)
    apurar(certame, gestor, chave="duas-aceite-a2", motivo="Vaga recebida")
    antes = selectors.apuracao_vigente(**recorte(certame, LISTA_PPI))

    # Outra pessoa: aceitando pela ampla, a própria habilitada sairia da cota, com razão.
    alvo = next(
        i
        for i in contexto_do_recorte(**recorte(certame, None))["fila"]
        if str(i) != str(habilitada.id)
    )
    chamada = chamar_a_frente(certame, gestor, alvo, None, "duas-aceite-chamar")
    aceitar(certame, gestor, chamada, "duas-aceite-aceite")

    ppi = selectors.apuracao_vigente(**recorte(certame, LISTA_PPI))
    assert ppi.id != antes.id, "o desfecho emitiu a seguinte da cota"
    assert (ppi.efetivas, ppi.ocupadas, ppi.janela) == (1, 1, 2)
    assert ocupando(certame, LISTA_PPI) == {str(habilitada.id)}


# --- A janela, o saldo e o quadro (segunda revisão, 26/12/2026) ----------------------------------


@pytest.fixture
def com_o_primeiro_eliminado(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """A PPI com duas vagas e duas pessoas: a 1ª da ordem eliminada, e a 2ª habilitada.

    As cotistas saem da ampla por efeito, onde quer que o sorteio as ponha: o que se mede é a
    reserva.
    """

    def fazer(prefixo, *, reversao, pcd=0):
        from processo_seletivo.classificacao.application.selectors import ato_vigente
        from tests.fixtures.bolsista import emitir_cortes
        from tests.integration.ocupacao.test_condicao_do_esgotamento import efeito, eliminar

        certame = certame_sorteado_com_quadro(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo=prefixo,
            com_corte=True,
            alvo=9,
            quantos=8,
            cotistas_ppi=2,
            cotistas_pcd=pcd,
            geral=1,
            ppi=2,
            pcd=1,
            reversao=reversao,
        )
        listas = (None, LISTA_PPI, *((LISTA_PCD,) if pcd else ()))
        emitir_cortes(certame, gestor, prefixo, listas=listas)
        ato = ato_vigente(edital=certame["edital"], marco_id=MARCO, lista_id=LISTA_PPI)
        primeira, segunda = [
            p.inscricao for p in sorted(ato.posicoes.all(), key=lambda p: p.posicao)
        ]
        fora = [primeira, *([certame["cotista_pcd"]] if pcd else ())]
        eliminar(certame, fora)
        habilitar(certame, [i for i in certame["inscricoes"] if i not in fora])
        for cotista in {primeira, segunda, *fora}:
            efeito(certame, cotista, nomes.EFEITO_EXCLUSAO, lista_id=None)
        apurar(certame, gestor, chave=f"{prefixo}-ampla")
        for lista in listas[1:]:
            apurar(certame, gestor, lista_id=lista, chave=f"{prefixo}-{lista}")
        return certame, segunda

    return fazer


def test_por_saldo_a_cessao_da_apuracao_nao_torna_a_outra_cota_obsoleta(
    com_o_primeiro_eliminado, gestor
):
    """R-010: por saldo nada muda. Obrigar a PPI a reapurar tirava a vaga da habilitada."""
    certame, _ = com_o_primeiro_eliminado("duas-saldo", reversao=nomes.REVERSAO_POR_SALDO, pcd=1)
    assert MovimentoDeVaga.objects.count() == 2, "a PPI e a PcD cederam, cada uma, uma vaga"

    assert causas(certame, LISTA_PPI) == causas(certame, LISTA_PCD) == []
    ppi = selectors.apuracao_vigente(**recorte(certame, LISTA_PPI))
    assert (ppi.efetivas, ppi.ocupadas) == (1, 1)


def test_destinada_a_vaga_da_eliminada_a_habilitada_continua_titular(
    com_o_primeiro_eliminado, gestor
):
    certame, habilitada = com_o_primeiro_eliminado(
        "duas-janela", reversao=nomes.REVERSAO_POR_ESGOTAMENTO
    )
    assert ocupando(certame, LISTA_PPI) == {str(habilitada.id)}

    destinar(certame, gestor, LISTA_PPI, DEFINITIVO)

    ppi = selectors.apuracao_vigente(**recorte(certame, LISTA_PPI))
    assert (ppi.efetivas, ppi.ocupadas, ppi.faltando) == (1, 1, 0)
    assert ocupando(certame, LISTA_PPI) == {str(habilitada.id)}


def test_com_o_quadro_menor_que_quem_ocupa_nada_se_apura_no_marco(
    com_o_primeiro_eliminado, gestor, api_client
):
    """PPI de 2 para 1 e ampla de 1 para 2, depois da destinação: a vaga contaria duas vezes, e a
    habilitada perderia a dela."""
    from tests.fixtures.ocupacao_sorteada import LINHA_GERAL, LINHA_PPI
    from tests.fixtures.publicacao import retify

    certame, _ = com_o_primeiro_eliminado(
        "duas-quadro", reversao=nomes.REVERSAO_POR_ESGOTAMENTO, pcd=1
    )
    destinar(certame, gestor, LISTA_PPI, DEFINITIVO)
    quadro = f"/profiles/id={PROFILE_ID}/vacancyTable"
    retify(
        api_client,
        certame["edital"],
        [
            {
                "targetPath": f"{quadro}/id={linha}/immediateVacancies",
                "operation": "REPLACE",
                "newValue": quantidade,
            }
            for linha, quantidade in ((LINHA_PPI, 1), (LINHA_GERAL, 2))
        ],
        suffix="duasquadro",
    )

    for lista in (None, LISTA_PPI, LISTA_PCD):
        with pytest.raises(DomainError) as erro:
            apurar(certame, gestor, lista_id=lista, chave=f"duas-q-{lista}", motivo="Quadro")
        assert erro.value.code == nomes.CEDIDAS_ALEM_DAS_VAGAS

    desfazer(certame, gestor)
    apurado = apurar(certame, gestor, chave="duas-q-depois", motivo="Destinação desfeita")
    assert apurado["efetivas"] == 2
