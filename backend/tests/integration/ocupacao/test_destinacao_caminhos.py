"""A cota vazia pelos caminhos em que ela esvazia, e quem volta a ela depois (155).

Os três primeiros casos percorrem o esvaziamento com pessoas inscritas — todas já na ampla, todas
indeferidas na análise, todas indeferidas pela banca de outra Etapa —, com os fatos externos lidos
de verdade e o Centro levando ao ato. A desistência está em `test_destinacao.py`, e a cota em que
ninguém se inscreveu, em `test_destinacao_no_sorteio.py`.

Os seguintes são a trava de `recusar_cota_alem_das_vagas` (terceira revisão, 26/12/2026): quem volta
à cota sem vaga para ele para a apuração **dela**, e as outras listas seguem.
"""

from uuid import uuid4

import pytest
from django.utils import timezone

from processo_seletivo.convocacao.application.fluxo import previa_dos_titulares
from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
from processo_seletivo.interface import andamento
from processo_seletivo.interface.destinacao_da_vaga import DESTINAR
from processo_seletivo.ocupacao.application import selectors
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao_da_tela import chamar_na_ampla, encerrar_o_prazo
from tests.fixtures.ocupacao_sorteada import LISTA_PCD, LISTA_PPI, certame_sorteado_com_quadro
from tests.fixtures.recursos import deferir_corrigindo
from tests.fixtures.sorteio import MARCO
from tests.integration.convocacao.test_suplencia import chamar, responder
from tests.integration.ocupacao.test_concomitancia import apurar, emitir_cortes, habilitar
from tests.integration.ocupacao.test_condicao_do_esgotamento import (
    DEFINITIVO,
    eliminar,
    fora_da_ampla,
    ler,
    publicar_definitivo,
    sem_concomitancia,
)
from tests.integration.ocupacao.test_destinacao_com_duas_cotas import (
    com_o_primeiro_eliminado,
    desfazer,
    destinar,
    recorte,
)

__all__ = ["com_o_primeiro_eliminado"]

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def montar(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, monkeypatch, settings
):
    settings.INTERFACE_SELETOR_IDENTIDADE = True

    def fazer(prefixo, **quadro):
        encerrar_o_prazo(monkeypatch)
        certame = certame_sorteado_com_quadro(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            prefixo=prefixo,
            com_corte=True,
            reversao=nomes.REVERSAO_POR_ESGOTAMENTO,
            **quadro,
        )
        emitir_cortes(certame, gestor)
        return certame

    return fazer


def do_centro(certame, lista=LISTA_PPI):
    """Os atos que o Centro do Edital pede na convocação da lista."""
    (perfil,) = [
        p
        for p in andamento.do_edital(certame["edital"], ator_institucional("maria")).perfis
        if any(ponto.tipo == andamento.CONVOCACAO for ponto in p.pontos)
    ]
    (ponto,) = [p for p in perfil.pontos if p.tipo == andamento.CONVOCACAO]
    return ponto.celula(lista)


def vagas(certame, lista):
    vigente = selectors.apuracao_vigente(**recorte(certame, lista))
    return vigente.efetivas, vigente.ocupadas, vigente.faltando


def leva_a_vaga_a_ampla(certame, gestor, prefixo):
    """O Centro oferece o ato; praticado, a vaga sai da cota, chega à ampla, e volta se desfeito."""
    antes = vagas(certame, None)[0]
    assert do_centro(certame).ato == DESTINAR

    destinar(certame, gestor, chave=f"{prefixo}-destinar")

    assert vagas(certame, LISTA_PPI) == (0, 0, 0)
    assert do_centro(certame).ato != DESTINAR
    apurar(certame, gestor, chave=f"{prefixo}-recebe", motivo="Vaga recebida")
    assert vagas(certame, None)[0] == antes + 1

    desfazer(certame, gestor)

    assert vagas(certame, LISTA_PPI) == (1, 0, 1)
    assert do_centro(certame).ato == DESTINAR


# --- Os caminhos em que a cota esvazia -----------------------------------------------------------


def aceito_na_ampla(certame, gestor, prefixo):
    """O único cotista é titular da ampla, foi chamado por ela e aceitou."""
    habilitar(certame, certame["inscricoes"])
    apurar(certame, gestor, chave=f"{prefixo}-ampla")
    cotista = certame["cotista_ppi"]
    assert not fora_da_ampla(certame, cotista)
    # Na ordem da fila: quem vem antes da cotista é chamado antes, e fica com a chamada em aberto.
    fila = contexto_do_recorte(**recorte(certame, None))["fila"]
    for n, inscricao in enumerate(fila[: fila.index(cotista.id) + 1]):
        chamada = chamar(
            certame, gestor, inscricao, lista_id=None, chave=f"{prefixo}-ch-{n}", especie=None
        )["id"]
    responder(certame, gestor, chamada, nomes_da_convocacao.ACEITE, f"{prefixo}-aceite")
    apurar(certame, gestor, lista_id=LISTA_PPI, chave=f"{prefixo}-ppi")
    return chamada


def test_com_todos_ja_na_ampla_a_vaga_da_cota_se_destina(montar, gestor):
    certame = montar("cam-ampla", quantos=4, geral=4)
    aceito_na_ampla(certame, gestor, "cam-ampla")
    publicar_definitivo(certame)

    leva_a_vaga_a_ampla(certame, gestor, "cam-ampla")


@pytest.mark.parametrize("banca", [False, True], ids=["na-analise", "na-banca-de-outra-etapa"])
def test_com_todos_indeferidos_a_vaga_da_cota_se_destina(montar, gestor, banca):
    certame = montar("cam-indef", quantos=8, geral=2)
    cotista = certame["cotista_ppi"]
    if banca:
        habilitar(certame, certame["inscricoes"])
        retirar_da_reserva(certame, cotista, uuid4())
    else:
        habilitar(certame, [i for i in certame["inscricoes"] if i != cotista])
        eliminar(certame, [cotista])
    apurar(certame, gestor, chave="cam-indef-ampla")
    sem_concomitancia(certame, cotista)
    apurar(certame, gestor, chave="cam-indef-ampla-2", motivo="Saída da ampla registrada")
    apurar(certame, gestor, lista_id=LISTA_PPI, chave="cam-indef-ppi")
    publicar_definitivo(certame)

    leva_a_vaga_a_ampla(certame, gestor, "cam-indef")


def test_a_eliminada_que_seria_titular_da_ampla_nao_segura_a_vaga(montar, gestor):
    """Ninguém a tira da ampla à mão: a conta de lá continua a tê-la como titular, e a vaga da cota
    esperava para sempre a confirmação de quem não vem."""
    certame = montar("cam-elim", quantos=4, geral=4)
    cotista = certame["cotista_ppi"]
    habilitar(certame, [i for i in certame["inscricoes"] if i != cotista])
    eliminar(certame, [cotista])
    for lista in (None, LISTA_PPI):
        apurar(certame, gestor, lista_id=lista, chave=f"cam-elim-{lista}")
    publicar_definitivo(certame)
    assert not fora_da_ampla(certame, cotista)

    assert ler(certame)["situacao"]["impedimentos"] == []
    leva_a_vaga_a_ampla(certame, gestor, "cam-elim")


def retirar_da_reserva(certame, inscricao, etapa):
    ResultadoEtapa.objects.create(
        inscricao=inscricao,
        edital=certame["edital"],
        versao=effective_version(edital_id=certame["edital"].id),
        etapa_id=etapa,
        origem=ResultadoEtapa.Origem.OCORRENCIA,
        consequencia=ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
        motivo="Autodeclaração não confirmada",
        consolidado_em=timezone.now(),
        consolidado_por="teste",
    )


def test_o_prazo_contra_a_banca_de_outra_etapa_tambem_e_perguntado(montar, gestor):
    """A banca que verifica depois da classificação não é a Etapa que o corte governa, e o prazo
    contra ela pode devolver a pessoa à reserva do mesmo jeito."""
    certame = montar("cam-prazo", quantos=8, geral=2)
    cotista, etapa = certame["cotista_ppi"], uuid4()
    habilitar(certame, certame["inscricoes"])
    retirar_da_reserva(certame, cotista, etapa)
    apurar(certame, gestor, chave="cam-prazo-ampla")
    sem_concomitancia(certame, cotista)
    apurar(certame, gestor, lista_id=LISTA_PPI, chave="cam-prazo-ppi")
    publicar_definitivo(certame)
    perguntas = []

    from processo_seletivo.ocupacao.application.destinacao import leitura_da_vaga

    leitura_da_vaga(
        **recorte(certame, LISTA_PPI),
        fatos_externos=lambda **p: perguntas.append(p) or DEFINITIVO(),
    )

    assert perguntas[0]["eliminados"] == {etapa: {str(cotista.id)}}
    assert ler(certame)["situacao"]["quantidade"] == 1


# --- Quem volta à cota depois de a vaga ir à ampla -----------------------------------------------


@pytest.mark.parametrize("cheia", [False, True], ids=["ainda-livre", "ja-preenchida"])
def test_a_destinacao_so_nao_se_desfaz_quando_falta_vaga(montar, gestor, cheia):
    """Chamar a primeira titular da ampla prendia a destinação, com a vaga destinada sem ninguém."""
    from processo_seletivo.interface.destinacao_da_vaga import chamadas_dependentes
    from processo_seletivo.ocupacao.application.destinacao import (
        previa_do_desfazimento_da_destinacao,
    )
    from processo_seletivo.ocupacao.models import MovimentoDeVaga

    certame = montar("cam-livre", quantos=8, geral=2, alvo=8)
    cotista = certame["cotista_ppi"]
    habilitar(certame, [i for i in certame["inscricoes"] if i != cotista])
    eliminar(certame, [cotista])
    for lista in (None, LISTA_PPI):
        apurar(certame, gestor, lista_id=lista, chave=f"cam-livre-{lista}")
    publicar_definitivo(certame)
    destinar(certame, gestor, chave="cam-livre-d")
    chamar_na_ampla(certame, gestor, "cam-livre", quantas=3 if cheia else 2)

    recusa = previa_do_desfazimento_da_destinacao(
        edital=certame["edital"],
        movimento_id=MovimentoDeVaga.objects.get().id,
        chamadas_dependentes=chamadas_dependentes,
    )["recusa"]

    if not cheia:
        assert recusa is None
        return
    assert recusa[0] == nomes.DESTINACAO_COM_CHAMADA_DEPENDENTE
    assert "corrija o quadro de vagas por Retificação" in recusa[1]


def recusada(certame, gestor, lista, chave):
    with pytest.raises(DomainError) as erro:
        apurar(certame, gestor, lista_id=lista, chave=chave, motivo="De novo")
    return erro.value


def test_o_indeferimento_na_ampla_nao_para_as_outras_listas(montar, gestor):
    """O cotista que aceitou pela ampla é indeferido depois, e volta à reserva dele, cuja vaga já
    foi destinada. A ampla ficava sem apuração, e com ela o certame inteiro."""
    certame = montar("volta-ampla", quantos=4, geral=4)
    chamada = aceito_na_ampla(certame, gestor, "volta-ampla")
    destinar(certame, gestor, fatos=DEFINITIVO, chave="volta-ampla-d")
    apurar(certame, gestor, chave="volta-ampla-recebe", motivo="Vaga recebida")

    declarado = responder_de_novo(certame, gestor, chamada)

    assert declarado["apuracaoSeguinte"] is not None, declarado["apuracaoPendente"]
    assert vagas(certame, None) == (5, 3, 2)
    erro = recusada(certame, gestor, LISTA_PPI, "volta-ampla-ppi-2")
    assert erro.code == nomes.VOLTA_SEM_VAGA_NA_COTA
    assert "1 pessoa para 0 vagas" in erro.detail
    assert "Desfaça a destinação" in erro.detail

    desfazer(certame, gestor)
    apurar(certame, gestor, lista_id=LISTA_PPI, chave="volta-ampla-ppi-3", motivo="Vaga de volta")
    assert vagas(certame, LISTA_PPI) == (1, 1, 0)


def responder_de_novo(certame, gestor, chamada):
    from processo_seletivo.convocacao.application.desfechar import desfechar

    return desfechar(
        actor=gestor,
        processo_id=certame["processo"].id,
        convocacao_id=chamada,
        especie=nomes_da_convocacao.INDEFERIMENTO,
        fundamento="Documentação indeferida",
        motivo="Documento falso",
        ciencia_do_prazo=True,
        idempotency_key="volta-ampla-indeferida",
        correlation_id="teste-155",
    )


def test_quem_volta_por_recurso_para_so_a_cota_dele(com_o_primeiro_eliminado, gestor):
    certame, _ = com_o_primeiro_eliminado(
        "volta-rec", reversao=nomes.REVERSAO_POR_ESGOTAMENTO, pcd=1
    )
    destinar(certame, gestor, LISTA_PPI, DEFINITIVO)
    assert vagas(certame, LISTA_PPI) == (1, 1, 0)

    superado = ResultadoEtapa.vigentes.get(
        edital=certame["edital"],
        inscricao__modality_id=LISTA_PPI,
        consequencia=ResultadoEtapa.Consequencia.ELIMINADA,
    )
    deferir_corrigindo(
        superado,
        versao=effective_version(edital_id=certame["edital"].id),
        pontuacao="90.0000",
        consequencia=ResultadoEtapa.Consequencia.HABILITADA,
        forma="PONTUADA",
    )

    for lista in (None, LISTA_PCD):
        apurar(certame, gestor, lista_id=lista, chave=f"volta-rec-2-{lista}", motivo="De novo")
    erro = recusada(certame, gestor, LISTA_PPI, "volta-rec-3")
    assert erro.code == nomes.VOLTA_SEM_VAGA_NA_COTA
    assert "2 pessoas para 1 vaga:" in erro.detail

    # **E ninguém mais é chamado por ela**: a janela não encolheu com a vaga destinada, e os dois
    # eram titulares para uma vaga só.
    for n, inscricao in enumerate(contexto_do_recorte(**recorte(certame, LISTA_PPI))["fila"]):
        with pytest.raises(DomainError) as da_chamada:
            chamar(
                certame, gestor, inscricao, lista_id=LISTA_PPI, chave=f"volta-c-{n}", especie=None
            )
        if n == 0:
            assert da_chamada.value.code == nomes.VOLTA_SEM_VAGA_NA_COTA
    assert (
        previa_dos_titulares(
            edital=certame["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )["impedimento"]["codigo"]
        == nomes.VOLTA_SEM_VAGA_NA_COTA
    )

    desfazer(certame, gestor)
    assert vagas(certame, LISTA_PPI) == (2, 2, 0)
