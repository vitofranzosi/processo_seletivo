"""As garantias da publicação própria que a jornada não exercita (185, FR-8707, FR-8708, FR-8709).

A jornada (`test_resultado_proprio_da_etapa.py`) percorre o caminho feliz. Aqui ficam as recusas
e as corridas que a análise do PR #598 apontou sem teste: quem não tem o papel ou é de outra
unidade, a correção da preliminar, que exige motivo e sucede o ato anterior, duas confirmações ao
mesmo tempo, e o comando que depende da definitiva — a relação do sorteio.
"""

import threading
from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.divulgacao.application import etapas
from processo_seletivo.divulgacao.models import PublicacaoDaEtapa
from processo_seletivo.editais.domain.marcos import POR_PONTUACAO
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional, encerrar_conexoes_da_thread
from tests.fixtures.agenda_da_etapa import configuracao, montar_completa, publicar_agenda
from tests.fixtures.alcance import MODALIDADE_PPI, montar_com_alcance
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.comissao import inscrever
from tests.integration.divulgacao.test_resultado_proprio_da_etapa import SEMENTE, _rascunho
from tests.integration.resultados.test_retirada_da_reserva import _ausencia

pytestmark = [pytest.mark.integration]

PUBLICADOR = ator_institucional("publicador", "resultado:publicar")


def montar(gestor, api_client, manager_headers, *, habilitacao=False, pontuacao=False):
    """O Edital da jornada até a Etapa PPI consolidada: convocada, avaliada e pronta a publicar.

    `habilitacao` faz da Prova a Etapa de habilitação do sorteio: o marco passa a ler a
    Heteroidentificação, e a relação dos recortes que ela condiciona espera a definitiva (FR-8708).
    `pontuacao` troca o sorteio pela ordem calculada sobre a Prova, que lê a mesma Etapa restrita
    anterior a ela (164, FR-7012).
    """
    agora = timezone.localtime().replace(hour=8, minute=0, second=0, microsecond=0)

    def completar(rascunho):
        _rascunho(rascunho, agora)
        if habilitacao or pontuacao:
            rascunho["stages"][-1]["weight"] = rascunho["stages"][-1].get("weight") or "1.0000"
            prova = rascunho["stages"][-1]["id"]
            for perfil in rascunho["profiles"]:
                for marco in perfil.get("classificationMilestones") or []:
                    marco["stages"] = [prova]
                    if pontuacao:
                        marco["orderProduction"] = POR_PONTUACAO
                        marco.pop("drawMethod", None)
                    else:
                        marco["drawMethod"]["qualifyingStageId"] = prova

    cenario = montar_com_alcance(
        gestor,
        api_client,
        manager_headers,
        seed=SEMENTE,
        codigo="185",
        completar_rascunho=completar,
    )
    edital, etapa_id = cenario["edital"], cenario["hetero"]
    (inscricao,) = inscrever(edital, 1, perfil=cenario["perfil"], modalidades={0: MODALIDADE_PPI})
    dia = (agora + timedelta(days=3)).date()
    montar_completa(
        gestor, edital, etapa_id, config=configuracao(dias=((dia, configuracao().dias[0][1]),))
    )
    publicar_agenda(gestor, edital, etapa_id)
    _ausencia(cenario, [inscricao], chave="garantias-ausencia")
    return {**cenario, "edital": edital, "etapa_id": etapa_id, "inscricao": inscricao}


def publicar(cenario, *, ator=PUBLICADOR, natureza=etapas.PRELIMINAR, chave, motivo="", agora=None):
    previa = etapas.preparar(
        cenario["edital"], cenario["etapa_id"], natureza, agora=agora or timezone.now()
    )
    return etapas.publicar(
        actor=ator,
        edital_id=cenario["edital"].pk,
        etapa_id=cenario["etapa_id"],
        natureza=natureza,
        autoridade=AUTORIDADE_DA_SUITE,
        assinatura=previa.assinatura,
        chave=chave,
        motivo=motivo,
    )


@pytest.mark.django_db
def test_quem_nao_tem_o_papel_de_publicar_e_recusado(gestor, api_client, manager_headers):
    """FR-8709: a publicação exige `resultado:publicar`, e a recusa é 403, sem gravar nada."""
    cenario = montar(gestor, api_client, manager_headers)

    with pytest.raises(DomainError) as recusa:
        publicar(cenario, ator=ator_institucional("maria", "comissao:gerir"), chave="sem-papel")

    assert recusa.value.status == 403
    assert not PublicacaoDaEtapa.objects.exists()


@pytest.mark.django_db
def test_quem_publica_em_outra_unidade_nao_encontra_o_edital(gestor, api_client, manager_headers):
    """FR-8709: o escopo é o da unidade, e o Edital alheio responde como inexistente."""
    cenario = montar(gestor, api_client, manager_headers)
    de_fora = ator_institucional("publicador", "resultado:publicar", escopo="outra")

    with pytest.raises(DomainError) as recusa:
        publicar(cenario, ator=de_fora, chave="outra-unidade")

    assert (recusa.value.code, recusa.value.status) == ("edital_nao_encontrado", 404)
    assert not PublicacaoDaEtapa.objects.exists()


@pytest.mark.django_db
def test_a_correcao_da_preliminar_exige_motivo_e_sucede_a_anterior(
    gestor, api_client, manager_headers
):
    """A correção é ato sucessor motivado, e a preliminar anterior continua no histórico."""
    cenario = montar(gestor, api_client, manager_headers)
    primeira = publicar(cenario, chave="primeira")

    with pytest.raises(DomainError) as sem_motivo:
        publicar(cenario, chave="correcao-sem-motivo")
    assert sem_motivo.value.code == "etapa_motivo_obrigatorio"

    correcao = publicar(cenario, chave="correcao", motivo="Protocolo transcrito com erro.")

    assert correcao.anterior == primeira
    assert correcao.motivo_da_sucessao == "Protocolo transcrito com erro."
    assert correcao.recurso_ate >= primeira.recurso_ate
    assert etapas.vigente(cenario["edital"], cenario["etapa_id"]) == correcao
    assert PublicacaoDaEtapa.objects.filter(pk=primeira.pk).exists()


@pytest.mark.django_db
def test_a_relacao_do_sorteio_que_le_a_verificacao_espera_a_definitiva(
    gestor, api_client, manager_headers
):
    """FR-8708: com a Prova como habilitação, o marco lê a verificação, e a relação PPI espera."""
    from processo_seletivo.sorteios.application.relacao import publicar_relacao

    cenario = montar(gestor, api_client, manager_headers, habilitacao=True)
    publicar(cenario, chave="preliminar-da-relacao")
    perfil = cenario["perfil"]
    conteudo = effective_version(edital_id=cenario["edital"].id).content
    marco = next(
        m["id"]
        for p in conteudo["profiles"]
        if str(p["id"]) == str(perfil)
        for m in p["classificationMilestones"]
    )

    with pytest.raises(DomainError) as recusa:
        publicar_relacao(
            actor=ator_institucional("maria"),
            processo_id=cenario["processo"].id,
            edital_id=cenario["edital"].id,
            perfil_id=perfil,
            marco_id=marco,
            lista_id=MODALIDADE_PPI,
            idempotency_key="relacao-ppi-sem-definitiva",
            correlation_id="garantias-185",
        )

    assert recusa.value.code == "definitiva_da_etapa_pendente"
    assert "Heteroidentificação" in recusa.value.detail


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="A serialização é do banco; em sqlite não há duas transações concorrentes.",
)
def test_duas_confirmacoes_ao_mesmo_tempo_produzem_um_ato_so(gestor, api_client, manager_headers):
    """FR-8709: a mesma prévia, confirmada duas vezes em paralelo, publica uma vez.

    A interleaving perigosa é forçada, como em `test_concorrencia.py`: a trava do Processo fica
    presa, as duas confirmações partem e esperam, e só então a trava é solta. Sem ela, as duas
    aferiam "sem preliminar" e uma morria na constraint, com erro cru; com ela, a segunda encontra a
    preliminar já publicada, a prévia que ela confirma deixou de valer, e a recusa diz isso.
    """
    from django.db import transaction

    from processo_seletivo.processos.models import ProcessoSeletivo

    cenario = montar(gestor, api_client, manager_headers)
    previa = etapas.preparar(
        cenario["edital"], cenario["etapa_id"], etapas.PRELIMINAR, agora=timezone.now()
    )
    desfechos = []
    soltar = threading.Event()

    def confirmar(chave):
        try:
            ato = etapas.publicar(
                actor=PUBLICADOR,
                edital_id=cenario["edital"].pk,
                etapa_id=cenario["etapa_id"],
                natureza=etapas.PRELIMINAR,
                autoridade=AUTORIDADE_DA_SUITE,
                assinatura=previa.assinatura,
                chave=chave,
            )
            desfechos.append(("publicou", ato.pk))
        except DomainError as recusa:
            desfechos.append(("recusou", recusa.code))
        finally:
            encerrar_conexoes_da_thread()

    def segurar():
        with transaction.atomic():
            ProcessoSeletivo.objects.select_for_update().get(pk=cenario["processo"].pk)
            soltar.wait(timeout=10)
        encerrar_conexoes_da_thread()

    trava = threading.Thread(target=segurar)
    trava.start()
    confirmacoes = [threading.Thread(target=confirmar, args=(f"simultanea-{n}",)) for n in (1, 2)]
    for thread in confirmacoes:
        thread.start()
    threading.Event().wait(0.5)
    soltar.set()
    for thread in (trava, *confirmacoes):
        thread.join(timeout=30)

    assert sorted(tipo for tipo, _ in desfechos) == ["publicou", "recusou"]
    assert ("recusou", "publication_preview_stale") in desfechos
    assert PublicacaoDaEtapa.objects.filter(edital=cenario["edital"]).count() == 1


def _marco(cenario):
    conteudo = effective_version(edital_id=cenario["edital"].id).content
    perfil = next(p for p in conteudo["profiles"] if str(p["id"]) == str(cenario["perfil"]))
    return perfil["classificationMilestones"][0]["id"]


def _emitir_a_ordem_ppi(cenario, *, chave):
    from processo_seletivo.classificacao.application.calculo import calcular_ordem
    from processo_seletivo.classificacao.application.emissao import (
        assinatura_da_proposta,
        emitir_ordem,
    )

    marco = _marco(cenario)
    proposta = calcular_ordem(
        edital=cenario["edital"],
        perfil_id=cenario["perfil"],
        marco_id=marco,
        lista_id=MODALIDADE_PPI,
    )
    return emitir_ordem(
        actor=ator_institucional("maria"),
        processo_id=cenario["processo"].id,
        edital_id=cenario["edital"].id,
        perfil_id=cenario["perfil"],
        marco_id=marco,
        lista_id=MODALIDADE_PPI,
        idempotency_key=chave,
        correlation_id="garantias-185",
        confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=None),
    )


@pytest.mark.django_db
def test_a_ordem_que_le_a_verificacao_nao_se_emite_sem_a_definitiva(
    gestor, api_client, manager_headers
):
    """FR-8708: a emissão da ordem PPI, com a preliminar publicada, espera a definitiva.

    A recusa vem de dentro do cálculo, que a emissão chama sob a trava: nenhuma ordem é gravada, e
    a tela que calcula a prévia recebe a mesma frase.
    """
    from processo_seletivo.classificacao.application.emissao import emitir_ordem
    from processo_seletivo.classificacao.models import AtoDeOrdenacao

    cenario = montar(gestor, api_client, manager_headers, pontuacao=True)
    publicar(cenario, chave="preliminar-da-ordem")

    with pytest.raises(DomainError) as recusa:
        emitir_ordem(
            actor=ator_institucional("maria"),
            processo_id=cenario["processo"].id,
            edital_id=cenario["edital"].id,
            perfil_id=cenario["perfil"],
            marco_id=_marco(cenario),
            lista_id=MODALIDADE_PPI,
            idempotency_key="ordem-sem-definitiva",
            correlation_id="garantias-185",
            confirmacao_do_calculo="qualquer",
        )

    assert recusa.value.code == "definitiva_da_etapa_pendente"
    assert "Heteroidentificação" in recusa.value.detail
    assert not AtoDeOrdenacao.objects.filter(edital=cenario["edital"]).exists()


@pytest.mark.django_db
def test_a_convocacao_em_lote_recusa_a_ordem_de_uma_definitiva_corrigida(
    gestor, api_client, manager_headers, monkeypatch
):
    """FR-8708: a ordem guarda a definitiva que leu, e o lote recusa a que ficou para trás.

    A ordem PPI sai depois da definitiva e a cita. Corrigida a definitiva, convocar por aquela
    ordem seria chamar segundo o resultado de ontem: a recusa sobe antes da apuração, e nenhuma
    convocação é gravada.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.comissoes.application import comando_de_comissao
    from processo_seletivo.convocacao.application.convocar import convocar_em_sequencia
    from processo_seletivo.convocacao.models import Convocacao

    cenario = montar(gestor, api_client, manager_headers, pontuacao=True)
    preliminar = publicar(cenario, chave="preliminar-do-lote")
    depois = preliminar.recurso_ate + timedelta(seconds=1)
    monkeypatch.setattr(timezone, "now", lambda: depois)
    definitiva = publicar(cenario, natureza=etapas.DEFINITIVA, chave="definitiva-do-lote")
    _emitir_a_ordem_ppi(cenario, chave="ordem-do-lote")
    ato = AtoDeOrdenacao.objects.get(edital=cenario["edital"], lista_id=MODALIDADE_PPI)
    assert ato.universo["publicacoesDefinitivasDasEtapas"] == {
        str(cenario["etapa_id"]): str(definitiva.pk)
    }
    publicar(
        cenario,
        natureza=etapas.DEFINITIVA,
        chave="definitiva-corrigida",
        motivo="Protocolo transcrito com erro.",
    )

    maria = ator_institucional("maria")
    with pytest.raises(DomainError) as recusa:
        with comando_de_comissao(
            actor=maria,
            processo_id=cenario["processo"].id,
            operation="convocar-em-lote-185",
            payload={},
            idempotency_key="lote-com-definitiva-corrigida",
        ) as ctx:
            convocar_em_sequencia(
                ctx,
                actor=maria,
                edital=cenario["edital"],
                perfil_id=cenario["perfil"],
                marco_id=_marco(cenario),
                lista_id=MODALIDADE_PPI,
                inscricoes=[cenario["inscricao"].pk],
                fundamento="Convocação dos titulares.",
                vencimento=depois + timedelta(days=5),
                correlation_id="garantias-185",
            )

    assert recusa.value.code == "definitiva_da_etapa_superada"
    assert not Convocacao.objects.filter(edital=cenario["edital"]).exists()


@pytest.mark.django_db
def test_a_correcao_da_preliminar_abre_prazo_so_para_o_resultado_que_ela_publica_primeiro(
    gestor, api_client, manager_headers, monkeypatch, client
):
    """FR-8716, D-008: a correção depois do prazo não reabre o recurso de quem nada mudou.

    A inscrição acrescentada pela correção tem o prazo dela; a que a correção só republica guarda o
    prazo da primeira preliminar, já encerrado. O documento e a página da correção dizem a quem o
    prazo se aplica; os da preliminar original, não.
    """
    from django.urls import reverse

    from processo_seletivo.recursos.application.interpor import _janelas_pertinentes
    from processo_seletivo.resultados.models import ResultadoEtapa
    from tests.interface.test_fluxo import texto_de_pdf_bytes

    cenario = montar(gestor, api_client, manager_headers)
    edital, etapa_id = cenario["edital"], cenario["etapa_id"]
    original = publicar(cenario, chave="preliminar-original")
    (acrescentada,) = inscrever(
        edital, 1, primeiro=9, perfil=cenario["perfil"], modalidades=MODALIDADE_PPI
    )
    _ausencia(cenario, [acrescentada], chave="garantias-ausencia-acrescentada")
    agenda_vigente = etapas.vigentes_da_agenda
    monkeypatch.setattr(
        etapas,
        "vigentes_da_agenda",
        lambda agenda: [*agenda_vigente(agenda), SimpleNamespace(inscricao=acrescentada)],
    )
    depois = original.recurso_ate + timedelta(hours=1)
    monkeypatch.setattr(timezone, "now", lambda: depois)
    correcao = publicar(cenario, chave="preliminar-corrigida", motivo="Inscrição esquecida.")
    assert correcao.recurso_ate > depois

    def prazo(inscricao):
        resultado = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=etapa_id)
        janelas, _ = _janelas_pertinentes(inscricao, None, resultado, depois)
        return [fim for _, fim in janelas]

    assert prazo(cenario["inscricao"]) == [original.recurso_ate]
    assert prazo(acrescentada) == [correcao.recurso_ate]

    def pagina(ato):
        return client.get(reverse("portal:resultado-da-etapa", args=[ato.pk])).content.decode()

    assert etapas.PRAZO_DA_CORRECAO in pagina(correcao)
    assert etapas.PRAZO_DA_CORRECAO not in pagina(original)
    assert "ALCANCE DO PRAZO" in texto_de_pdf_bytes(bytes(correcao.documento))
    assert "ALCANCE DO PRAZO" not in texto_de_pdf_bytes(bytes(original.documento))
