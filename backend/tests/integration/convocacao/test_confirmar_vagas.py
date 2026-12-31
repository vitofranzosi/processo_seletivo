"""O registro em lote do aceite de quem já teve tudo conferido (251), pelos comandos reais.

A matriz é a da auditoria de 30/12/2026: cada situação diz se a pessoa entra, e o registro
individual, se a recusaria. As que dependem do Edital inteiro têm caso próprio, abaixo.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.db import transaction
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import confirmar_vagas as nucleo
from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.domain import atendimento as a
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.confirmar_vagas import (
    ARQUIVO,
    FACULTATIVO,
    IDENTIFICACAO,
    QUITACAO,
    RECORTE,
    Turma,
)

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


def depois_do_prazo(dias=6):
    return mock.patch(
        "django.utils.timezone.now", return_value=timezone.now() + timedelta(days=dias)
    )


def recusa(turma, *args, **extra):
    with pytest.raises(DomainError) as erro:
        turma.confirmar(*args, **extra)
    return erro.value


def o_individual_aceita(turma, n):
    """Se o comando de um só registraria agora, sem deixar rastro."""

    class Desfazer(Exception):
        pass

    leitura = next(x for x in turma.linhas() if x["convocacao"].id == turma.chamadas[n].id)
    documentos = leitura["resposta"].documentos
    try:
        with transaction.atomic():
            turma.aceitar(
                n,
                ciencia={
                    "marcada": True,
                    "assinatura": documentos.assinatura_das_inaplicabilidades,
                },
            )
            raise Desfazer
    except Desfazer:
        return True
    except DomainError:
        return False


# --- A matriz -------------------------------------------------------------------------------------


def _montar_a_matriz(fx):
    """Doze pessoas, uma por situação. Devolve a turma e quem o lote deve alcançar."""
    turma = Turma(fx, 12, com_condicional=True, prefixo="matriz-251")
    tudo = (ARQUIVO, IDENTIFICACAO, QUITACAO)

    def pronta(n, *extras, formulario=True):
        turma.enviar(n, *tudo, *extras, formulario=formulario)
        for item in tudo:
            turma.conferir(n, item)

    pronta(0)  # tudo conforme, e o facultativo não enviado
    pronta(1, formulario=False)  # falta o formulário do Requerimento
    turma.enviar(2, *tudo)  # um documento sem conferir
    turma.conferir(2, ARQUIVO)
    turma.conferir(2, IDENTIFICACAO)
    pronta(3)  # um documento devolvido
    turma.conferir(
        3, IDENTIFICACAO, "PENDENTE", motivo="Falta o verso.", motivo_da_substituicao="Reli."
    )
    turma.enviar(4, ARQUIVO, QUITACAO)  # um obrigatório não enviado
    turma.conferir(4, ARQUIVO)
    turma.conferir(4, QUITACAO)
    pronta(5, FACULTATIVO)  # o facultativo chegou, e ninguém viu
    pronta(6, FACULTATIVO)  # o facultativo devolvido
    turma.conferir(6, FACULTATIVO, "PENDENTE", motivo="Ilegível.")
    turma.enviar(7, ARQUIVO, IDENTIFICACAO)  # condicional que não se aplica
    turma.conferir(7, ARQUIVO)
    turma.conferir(7, IDENTIFICACAO)
    turma.conferir(7, QUITACAO, "NAO_SE_APLICA", motivo="Mulher.")
    turma.enviar(8, ARQUIVO, IDENTIFICACAO)  # condicional que ninguém analisou
    turma.conferir(8, ARQUIVO)
    turma.conferir(8, IDENTIFICACAO)
    pronta(9, FACULTATIVO)  # facultativo também conforme
    turma.conferir(9, FACULTATIVO)
    # A décima primeira nada enviou; a décima segunda já tem desfecho.
    pronta(11)
    turma.aceitar(11)
    return turma, {0, 7, 9}


def test_a_matriz_no_prazo_e_depois_dele(fx):
    """FR-15501, FR-15503, SC-8503: o grupo é o que o comando alcança, e nada que o individual
    recusaria entra."""
    turma, esperadas = _montar_a_matriz(fx)

    def conferir_a_matriz():
        do_grupo = {n for n in range(12) if turma.atendimento(n).grupo == a.PRONTAS}
        assert do_grupo == esperadas
        assert {c for c, _ in turma.escolhas()} == {turma.chamadas[n].id for n in esperadas}

    conferir_a_matriz()
    for n in esperadas:
        assert o_individual_aceita(turma, n), n
    with depois_do_prazo():
        conferir_a_matriz()


def test_o_que_o_recorte_impede_deixa_todas_de_fora_e_a_razao_aparece(fx, monkeypatch):
    """FR-15502: com mais pessoas do que vagas, escolher quem fica é decisão. Nem o pedido montado à
    mão, com o resumo de antes, passa."""
    turma = Turma(fx, 2, prefixo="amais-251").aprontar()
    antes = turma.escolhas()
    monkeypatch.setattr(selectors, "pessoas_a_mais", lambda contexto: 1)

    assert turma.atendimento(0).grupo == a.INDIVIDUAL
    assert a.impedimento_do_lote(turma.linhas()[0]) == a.SEM_VAGA_PARA_TODAS
    assert recusa(turma, antes).code == nomes.ALCANCE_MUDOU
    assert not DesfechoDaConvocacao.objects.exists()


def test_quem_ja_tem_aceite_por_outra_lista_fica_de_fora(
    gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
):
    """FR-15502 e a `223`: a leitura do recorte da reservada diz o impedimento."""
    from tests.fixtures.duas_listas import montar_duas_listas
    from tests.fixtures.sorteio import LISTA_PPI
    from tests.fixtures.sorteio import MARCO as MARCO_DO_SORTEIO

    curso = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    na_ampla, na_ppi = curso.chamar_nas_duas()
    curso.desfechar(na_ampla["id"], nomes.ACEITE, chave="251-aceite-ampla")

    leitura = selectors.leitura_do_recorte(
        edital=curso.edital,
        perfil_id=RECORTE["perfil_id"],
        marco_id=MARCO_DO_SORTEIO,
        lista_id=LISTA_PPI,
    )
    linha = next(x for x in leitura["linhas"] if str(x["convocacao"].id) == na_ppi["id"])
    assert linha["impedimentoDoRecorte"] == a.OUTRA_LISTA


def test_a_entrega_pessoal_registrada_entra_e_o_fundamento_a_diz(fx):
    """A comissão viu os documentos no balcão (217); sem o registro, o GPS não viu nada."""
    from processo_seletivo.convocacao.application.recebimento import registrar_recebimento
    from tests.fixtures import forma_de_atender as balcao
    from tests.fixtures.documentos_da_convocacao import documentos_do_bolsista

    cenario = balcao.montar(
        fx, balcao.do_balcao(), prefixo="balcao-251", documentos=documentos_do_bolsista()
    )

    def linhas():
        return nucleo.previa(edital=cenario.edital, **RECORTE)["linhas"]

    assert linhas() == []
    registrar_recebimento(
        actor=fx.gestor,
        convocacao_id=cenario.convocacao.id,
        idempotency_key="recebe-251",
        correlation_id="teste-251",
    )
    [linha] = linhas()
    assert "recebeu pessoalmente e conferiu os documentos exigidos" in linha["fundamento_do_aceite"]


# --- O registro -----------------------------------------------------------------------------------


def test_as_cinco_do_relato_num_ato_so(fx):
    """US1, SC-8502, FR-15522, FR-15523: um aceite por pessoa, uma apuração, uma correlação."""
    turma = Turma(fx, 5, prefixo="relato-251").aprontar()
    apuracoes = ApuracaoDeOcupacao.objects.count()

    declarado = turma.confirmar(chave="relato", complemento="Processo 23147.")

    assert len(declarado["desfechos"]) == 5
    assert ApuracaoDeOcupacao.objects.count() == apuracoes + 1
    for desfecho in DesfechoDaConvocacao.objects.all():
        assert desfecho.especie == nomes.ACEITE and desfecho.registrado_por == fx.gestor.subject
        assert "conferiu os documentos exigidos" in desfecho.fundamento
        assert "O Requerimento de Matrícula foi enviado." in desfecho.fundamento
        assert desfecho.fundamento.endswith("Complemento: Processo 23147.")
    trilha = RegistroAuditoria.objects.filter(correlation_id="convocacao-lote-relato")
    assert trilha.filter(aggregate_id__in=[d["id"] for d in declarado["desfechos"]]).count() == 5


def test_o_aceite_do_lote_e_o_individual(fx):
    """SC-8502: só identificadores e instantes diferem."""
    turma = Turma(fx, 2, prefixo="iguais-251").aprontar()
    [primeira, _] = nucleo.previa(edital=turma.edital, **RECORTE)["linhas"]
    texto = primeira["fundamento_do_aceite"]

    turma.aceitar(0, texto)
    turma.confirmar()

    individual, do_lote = (
        DesfechoDaConvocacao.objects.filter(convocacao=turma.chamadas[n]).values().get()
        for n in (0, 1)
    )
    assert {k for k in individual if individual[k] != do_lote[k]} == {
        "id",
        "convocacao_id",
        "efeito_id",
        "registrado_em",
    }
    efeitos = {
        (d.efeito.especie, d.efeito.alcance, d.efeito.rotulo_da_origem)
        for d in DesfechoDaConvocacao.objects.select_related("efeito")
    }
    assert len(efeitos) == 1


def test_o_fundamento_diz_o_nao_aplicavel_e_exige_a_ciencia_tambem_no_prazo(fx):
    """D-003, FR-15513, FR-15521, FR-15525: a combinação de não aplicável com prazo em curso."""
    turma = Turma(fx, 1, com_condicional=True, prefixo="na-251")
    turma.enviar(0, ARQUIVO, IDENTIFICACAO)
    turma.conferir(0, ARQUIVO)
    turma.conferir(0, IDENTIFICACAO)
    turma.conferir(0, QUITACAO, "NAO_SE_APLICA", motivo="Mulher.")

    assert recusa(turma).code == nomes.CIENCIA_DAS_INAPLICABILIDADES
    assert (
        recusa(turma, incluir_no_prazo=False, ciencia_das_inaplicabilidades=True).code
        == nomes.INCLUSAO_DE_QUEM_ESTA_NO_PRAZO
    )
    assert not DesfechoDaConvocacao.objects.exists()

    turma.confirmar(ciencia_das_inaplicabilidades=True)
    assert DesfechoDaConvocacao.objects.get().fundamento.endswith(
        "A comissão conferiu os documentos exigidos. A comissão considerou que não se aplica: "
        "Quitação militar. O Requerimento de Matrícula foi enviado."
    )


def test_com_o_prazo_encerrado_nenhuma_opcao_se_pede(fx):
    turma = Turma(fx, 2, prefixo="vencidas-251").aprontar()

    with depois_do_prazo():
        turma.confirmar(incluir_no_prazo=False)

    assert DesfechoDaConvocacao.objects.count() == 2


def test_a_escolha_vazia_e_recusada(fx):
    turma = Turma(fx, 1, prefixo="vazia-251").aprontar()

    assert recusa(turma, []).code == nomes.NENHUMA_VAGA_ESCOLHIDA


# --- O que muda entre a página e o clique ---------------------------------------------------------


def _muda_a_conferencia(turma):
    turma.conferir(
        1, IDENTIFICACAO, "PENDENTE", motivo="Falta o verso.", motivo_da_substituicao="Reli."
    )


def _confere_de_novo(turma):
    """Continua conforme, mas por outra conferência: a página citou quem conferiu antes."""
    turma.conferir(1, IDENTIFICACAO, motivo_da_substituicao="Reli.")


def _muda_o_formulario(turma):
    from processo_seletivo.requerimentos.application import preencher
    from tests.fixtures.documentos_da_convocacao import Titular
    from tests.fixtures.requerimento import campos_de_exemplo

    pessoa = turma.pessoas[1]
    vigente = preencher.vigente_de(pessoa)
    versao = preencher._conteudo(pessoa)
    preencher.enviar_atualizacao(
        identidade=Titular(pessoa),
        inscricao=pessoa,
        dados={**campos_de_exemplo(), "municipio_natal": "Serra"},
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
        anterior_exibido_id=vigente.id,
    )


def _outra_pessoa_decide(turma):
    turma.aceitar(1)


@pytest.mark.parametrize(
    "mudar", [_muda_a_conferencia, _confere_de_novo, _muda_o_formulario, _outra_pessoa_decide]
)
def test_o_que_mudou_recusa_tudo_e_diz_de_quem(fx, mudar):
    """US3, FR-15520."""
    turma = Turma(fx, 3, prefixo="corrida-251").aprontar()
    vistas = turma.escolhas()
    mudar(turma)
    antes = DesfechoDaConvocacao.objects.count()

    erro = recusa(turma, vistas)

    assert erro.code == nomes.ALCANCE_MUDOU
    assert turma.pessoas[1].nome in erro.detail and turma.pessoas[0].nome not in erro.detail
    assert DesfechoDaConvocacao.objects.count() == antes


def test_quem_fica_pronto_depois_nao_entra_nem_atrapalha(fx):
    """FR-15515, D-004."""
    turma = Turma(fx, 3, prefixo="depois-251").aprontar(0, 1)
    vistas = turma.escolhas()
    turma.aprontar(2)

    turma.confirmar(vistas)

    assert turma.atendimento(2).grupo == a.PRONTAS
    assert DesfechoDaConvocacao.objects.count() == 2


def test_quem_foi_retirada_continua_como_estava(fx):
    turma = Turma(fx, 2, prefixo="retirada-251").aprontar()

    turma.confirmar(turma.escolhas(0))

    assert turma.atendimento(0).grupo == a.DECIDIDA
    assert turma.atendimento(1).grupo == a.PRONTAS


def test_repetir_devolve_o_mesmo_e_outra_chave_e_recusada(fx):
    """FR-15524."""
    turma = Turma(fx, 2, prefixo="repete-251").aprontar()
    vistas = turma.escolhas()

    primeira = turma.confirmar(vistas, chave="uma")
    assert turma.confirmar(vistas, chave="uma") == primeira
    assert recusa(turma, vistas, chave="outra").code == nomes.ALCANCE_MUDOU
    assert DesfechoDaConvocacao.objects.count() == 2


def test_a_falha_de_uma_nao_grava_ninguem_e_diz_quem(fx, monkeypatch):
    """FR-15522: ou todos, ou nenhum."""
    turma = Turma(fx, 3, prefixo="falha-251").aprontar()
    de_verdade = nucleo.registrar

    def registrar(ctx, convocacao, **kwargs):
        if convocacao.id == turma.chamadas[2].id:
            raise DomainError("teste", "Recusada no meio.", 409)
        return de_verdade(ctx, convocacao, **kwargs)

    monkeypatch.setattr(nucleo, "registrar", registrar)
    apuracoes = ApuracaoDeOcupacao.objects.count()

    erro = recusa(turma)

    assert erro.detail == f"{turma.pessoas[2].nome}: Recusada no meio."
    assert not DesfechoDaConvocacao.objects.exists()
    assert ApuracaoDeOcupacao.objects.count() == apuracoes


def test_quem_nao_conduz_nao_confirma(fx):
    """FR-15504: conferir não dá o poder de registrar."""
    from tests.conftest import ator_institucional

    turma = Turma(fx, 1, prefixo="alheio-251").aprontar()

    with pytest.raises(DomainError):
        turma.confirmar(turma.escolhas(), actor=ator_institucional("joao"))
    assert not DesfechoDaConvocacao.objects.exists()


# --- O que o aceite dispara -----------------------------------------------------------------------


def test_a_formalizacao_o_ifes_ads_e_a_fila_leem_o_mesmo_de_sempre(fx):
    from processo_seletivo.integracao_ifes_ads.application.descoberta import _desfechos

    turma = Turma(fx, 2, prefixo="efeitos-251").aprontar()
    desde = timezone.now() - timedelta(days=1)
    fila = selectors.leitura_do_recorte(edital=turma.edital, **RECORTE)["fila"]

    turma.confirmar()

    assert all(x["desfecho"].especie in nomes.DESFECHOS_QUE_INCLUEM for x in turma.linhas())
    assert len(list(_desfechos(desde))) == 2
    depois = selectors.leitura_do_recorte(edital=turma.edital, **RECORTE)
    assert depois["fila"] == fila and depois["ocupacao"]["faltando"] == 0


def test_o_aviso_sai_so_quando_pedido_e_um_por_pessoa(fx, settings):
    """FR-15526."""
    from processo_seletivo.avisos.models import DestinatarioDoAviso

    settings.AVISOS_AOS_CANDIDATOS = settings.AVISOS_DE_DESFECHO = True
    turma = Turma(fx, 2, prefixo="avisos-251").aprontar()

    turma.confirmar(turma.escolhas(0))
    assert not DestinatarioDoAviso.objects.filter(desfecho__isnull=False).exists()
    declarado = turma.confirmar(
        turma.escolhas(1), avisar=True, endereco_do_portal="https://gps.exemplo/selecoes/"
    )

    assert declarado["avisos"]["solicitados"] == 1
    assert DestinatarioDoAviso.objects.filter(desfecho__isnull=False).count() == 1
