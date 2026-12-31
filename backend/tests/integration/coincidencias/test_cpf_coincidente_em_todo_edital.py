"""CPF coincidente em todo Edital, sem configuração (193).

O caso nasce em todo Edital; o documento só chega durante o período de inscrições, lido da versão
vigente; a porta espera o fim do período e o fim dos casos; a decisão vale na confirmação; e as
coincidências anteriores à `193` ganham caso pelo comando de abertura.
"""

import uuid
from copy import deepcopy
from datetime import date, timedelta
from io import StringIO

import pytest
from django.conf import settings
from django.core.management import call_command
from django.db.models import Max
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.models import Aviso
from processo_seletivo.coincidencias.application import decisao, evidencias, instrucao, participacao
from processo_seletivo.coincidencias.application.casos import atualizar_apos_submissao
from processo_seletivo.coincidencias.models import (
    CasoDeCpfCoincidente,
    ConclusaoDaIdentidade,
    EvidenciaDeIdentificacao,
    SolicitacaoDeEvidencia,
)
from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
from processo_seletivo.inscricoes.domain.periodo import (
    SUSPENSO,
    evento_designado,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.publicacoes.models import Publicacao, VersaoConsolidada
from processo_seletivo.shared.api.problems import DomainError
from tests.builders.coincidencias import conclusao_da_outra, encerrar_inscricoes, republicar
from tests.conftest import ator_institucional
from tests.fixtures.candidato import MARIA, identificar, pdf
from tests.fixtures.suspensao import suspender

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
Compatibilidade = ConclusaoDaIdentidade.CompatibilidadeDaIdentificacao
DOCUMENTO = EvidenciaDeIdentificacao.Tipo.DOCUMENTO_COM_FOTO


def _enviar(cenario, nome="rg.pdf"):
    return evidencias.enviar(
        solicitacao=cenario.solicitacao,
        identity_subject=cenario.inscricao.identity_subject,
        tipo=DOCUMENTO,
        arquivo=pdf(nome, corpo=nome.encode()),
    )


def _com_periodo(versao, **campos):
    conteudo = deepcopy(versao.content)
    for evento in conteudo["schedule"]:
        if evento.get("isRegistrationPeriod"):
            evento.update(campos)
    return republicar(versao, conteudo)


def _retificar(edital, conteudo):
    """Uma versão sucessora vigente desde agora, como a Retificação publicada a materializa."""
    agora = timezone.now()
    ordem = Publicacao.objects.filter(edital=edital).aggregate(Max("publication_order"))
    publicacao = Publicacao.objects.create(
        edital=edital,
        publication_order=(ordem["publication_order__max"] or 0) + 1,
        published_at=agora,
        effective_at=agora,
        content_hash="0" * 64,
        canonical_content=b"{}",
        published_by="teste",
        signatory_id=uuid.uuid4(),
        signatory_name="Autoridade de teste",
        signatory_role="Diretora-Geral",
    )
    return VersaoConsolidada.objects.create(
        edital=edital,
        valid_from=agora,
        materialized_at=agora,
        source_publication=publicacao,
        content=conteudo,
        canonical_content=b"{}",
        content_hash="0" * 64,
    )


def _conclusoes(cenario):
    return {
        **conclusao_da_outra(cenario),
        cenario.inscricao.identity_subject: {
            "grupo_de_pessoa": 1,
            "situacao_do_cpf": ConclusaoDaIdentidade.SituacaoDoCpf.CONFIRMADO,
            "compatibilidade_da_identificacao": Compatibilidade.COMPATIVEL,
        },
    }


def _decidir(cenario):
    ator = ator_institucional("presidente", "comissao:gerir")
    return decisao.confirmar(
        ator=ator,
        caso=cenario.caso,
        previa=decisao.preparar(ator=ator, caso=cenario.caso, conclusoes=_conclusoes(cenario)),
        fundamentacao="Documentos conferidos.",
    )


def _inscricao(edital, versao, *, subject, cpf, segundos):
    instante = timezone.now() - timedelta(minutes=10) + timedelta(seconds=segundos)
    return Inscricao.objects.create(
        identity_subject=subject,
        edital=edital,
        profile_id=_primeiro_perfil(versao),
        status=Inscricao.Status.SUBMETIDA,
        nome_civil=f"Pessoa {segundos}",
        cpf=cpf,
        cpf_normalizado=cpf,
        data_nascimento=date(1990, 5, 20),
        email=f"{subject.removeprefix('cand:')}@example.test",
        versao_reconhecida=versao,
        versao_aceita=versao,
        declaracoes_aceitas_em=instante,
        submitted_at=instante,
        protocolo=f"INS-{instante.year}-{uuid.uuid4().hex[:8].upper()}",
        created_at=instante,
    )


def _primeiro_perfil(versao):
    return versao.content["profiles"][0]["id"]


# ---------------------------------------------------------------------------
# US1 — todo Edital, sem configuração
# ---------------------------------------------------------------------------


def test_edital_sem_nada_configurado_abre_o_caso_na_detecao(selecao):
    """FR-9500, FR-9510: a versão publicada não traz regra, e a coincidência abre caso."""
    versao = selecao.versoes_consolidadas.latest("materialized_at")
    assert versao.content["coincidentCpfRule"] is None
    _inscricao(selecao, versao, subject="cand:primeira", cpf="98765432100", segundos=0)
    segunda = _inscricao(selecao, versao, subject="cand:segunda", cpf="98765432100", segundos=1)

    caso = atualizar_apos_submissao(inscricao=segunda, versao=versao, agora=timezone.now())

    assert caso is not None
    solicitacoes = SolicitacaoDeEvidencia.objects.filter(caso=caso)
    assert solicitacoes.count() == 2
    # A solicitação aponta o Evento das inscrições: é ele o prazo do envio (FR-9520).
    designado = evento_designado(versao.content)
    assert {str(item.evento_id_publicado) for item in solicitacoes} == {str(designado["id"])}


# ---------------------------------------------------------------------------
# US2 — o envio vai até o fim das inscrições
# ---------------------------------------------------------------------------


def test_o_envio_passa_no_periodo_e_e_recusado_depois(caso_de_cpf_da_maria):
    """FR-9520, FR-9522: a mesma régua do recebimento da inscrição."""
    cenario = caso_de_cpf_da_maria

    assert _enviar(cenario, "dentro.pdf").pk

    encerrar_inscricoes(cenario)
    with pytest.raises(DomainError) as recusa:
        _enviar(cenario, "depois.pdf")
    assert recusa.value.code == "evidence_period_closed"
    assert "terminou com o período de inscrições" in recusa.value.detail


def test_o_periodo_cancelado_encerra_o_envio(caso_de_cpf_da_maria):
    """FR-9522: o período cancelado está encerrado, quaisquer que sejam as datas (RC-119)."""
    cenario = caso_de_cpf_da_maria
    _com_periodo(cenario.inscricao.versao_aceita, status="CANCELADO")

    with pytest.raises(DomainError) as recusa:
        _enviar(cenario)
    assert recusa.value.code == "evidence_period_closed"


def test_a_retificacao_que_prorroga_as_inscricoes_move_o_prazo(caso_de_cpf_da_maria):
    """FR-9525: o prazo é lido da versão vigente, e não da versão em que a solicitação nasceu."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)
    with pytest.raises(DomainError):
        _enviar(cenario, "antes.pdf")

    prorrogado = deepcopy(cenario.inscricao.versao_aceita.content)
    for evento in prorrogado["schedule"]:
        if evento.get("isRegistrationPeriod"):
            evento["endAt"] = (timezone.now() + timedelta(days=2)).isoformat()
    _retificar(cenario.inscricao.edital, prorrogado)

    assert _enviar(cenario, "prorrogado.pdf").pk
    fim = evidencias.prazo_da_solicitacao(cenario.solicitacao)
    assert fim > timezone.now()


def test_a_tela_e_o_post_direto_respeitam_o_fim_do_periodo(client, caso_de_cpf_da_maria):
    """FR-9522, FR-9523, UX-1301: sem formulário depois do período; o POST direto não grava."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)
    identificar(client, MARIA)
    url = reverse("portal:identificacao", args=[cenario.inscricao.id])

    corpo = client.get(url).content.decode()
    resposta = client.post(url, {"tipo": DOCUMENTO, "arquivo": pdf("tardio.pdf")})

    assert 'name="arquivo"' not in corpo
    assert "terminou com o período de inscrições" in corpo
    assert resposta.status_code == 200
    assert not EvidenciaDeIdentificacao.objects.filter(solicitacao=cenario.solicitacao).exists()


def test_a_suspensao_das_inscricoes_nao_fecha_o_envio(client, caso_de_cpf_da_maria):
    """FR-9663 da `194` (`QE-6`): a janela do documento segue o período publicado.

    Pelo gesto do candidato, na tela e no POST: a suspensão para as inscrições novas, e quem já
    enviou a sua continua a identificar-se. O término publicado, esse, fecha a janela mesmo com a
    suspensão aberta.
    """
    cenario = caso_de_cpf_da_maria
    edital = cenario.inscricao.edital
    suspender(edital)
    vigente = _vigente(cenario).content
    aberta = suspensao_aberta(edital.id)
    assert periodo_de_inscricoes(vigente, timezone.now(), suspensao=aberta).estado == SUSPENSO
    identificar(client, MARIA)
    url = reverse("portal:identificacao", args=[cenario.inscricao.id])
    enviadas = EvidenciaDeIdentificacao.objects.filter(solicitacao=cenario.solicitacao)

    corpo = client.get(url).content.decode()
    client.post(url, {"tipo": DOCUMENTO, "arquivo": pdf("na-suspensao.pdf")})

    assert 'name="arquivo"' in corpo
    assert "terminou com o período de inscrições" not in corpo
    assert enviadas.get().nome_original == "na-suspensao.pdf"

    encerrar_inscricoes(cenario)
    with pytest.raises(DomainError) as recusa:
        _enviar(cenario, "depois.pdf")
    assert recusa.value.code == "evidence_period_closed"


def test_a_complementacao_e_recusada_depois_do_periodo(caso_de_cpf_da_maria):
    """FR-9524: pedir outro arquivo depois do período seria uma ação sem saída."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)

    with pytest.raises(DomainError) as recusa:
        instrucao.solicitar_complementacao(
            ator=ator_institucional("presidente", "comissao:gerir"),
            caso=cenario.caso,
            identity_subject=cenario.inscricao.identity_subject,
        )
    assert recusa.value.code == "evidence_period_closed"


# ---------------------------------------------------------------------------
# US3 — a porta espera o período e os casos; a decisão vale na hora
# ---------------------------------------------------------------------------


def _aferir(cenario):
    return participacao.aferir(edital_id=cenario.inscricao.edital_id, instante=timezone.now())


def test_com_o_periodo_aberto_a_porta_recusa_mesmo_sem_caso(caso_de_cpf_da_maria):
    """FR-9540, FR-9541: a recusa diz qual condição falta — aqui, o fim do período."""
    cenario = caso_de_cpf_da_maria
    _decidir(cenario)

    afericao = _aferir(cenario)

    assert afericao.casos_pendentes == ()
    assert afericao.periodo_encerrado is False
    with pytest.raises(DomainError) as recusa:
        participacao.exigir_estavel(afericao, operacao="sortear")
    assert recusa.value.code == participacao.PERIODO_ABERTO
    assert "aguarda o fim do período de inscrições" in recusa.value.detail


def test_com_o_periodo_encerrado_o_caso_pendente_recusa_e_a_decisao_libera_na_hora(
    caso_de_cpf_da_maria,
):
    """FR-9530, FR-9541: encerrado o período, falta só o caso; decidido, nada falta."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)

    with pytest.raises(DomainError) as recusa:
        participacao.exigir_estavel(_aferir(cenario), operacao="sortear")
    assert recusa.value.code == participacao.CASO_PENDENTE

    _decidir(cenario)

    afericao = _aferir(cenario)
    assert afericao.casos_pendentes == ()
    participacao.exigir_estavel(afericao, operacao="sortear")


# ---------------------------------------------------------------------------
# US4 — Editais já publicados
# ---------------------------------------------------------------------------


def test_edital_com_a_regra_antiga_nao_espera_o_fim_da_revisao(caso_de_cpf_da_maria):
    """FR-9504, FR-9530: a janela de revisão da `182`, mesmo sem término, não segura mais o caso."""
    cenario = caso_de_cpf_da_maria
    versao = cenario.inscricao.versao_aceita
    conteudo = deepcopy(versao.content)
    revisao = str(uuid.uuid4())
    conteudo["schedule"].append(
        {
            "id": revisao,
            "type": "CPF_REVIEW",
            "description": "Revisão da decisão sobre identidade",
            "startAt": timezone.now().isoformat(),
            "endAt": None,
        }
    )
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": revisao,
        "reviewEventId": revisao,
        "institutionalEmail": "selecao@example.test",
        "instructions": "Envie documento oficial.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    republicar(versao, conteudo)
    encerrar_inscricoes(cenario)
    _decidir(cenario)

    afericao = _aferir(cenario)

    assert afericao.casos_pendentes == ()
    participacao.exigir_estavel(afericao, operacao="sortear")


def _coincidencia_antiga(edital):
    versao = edital.versoes_consolidadas.latest("materialized_at")
    for segundos, subject in enumerate(("cand:antiga-1", "cand:antiga-2")):
        _inscricao(edital, versao, subject=subject, cpf="11144477735", segundos=segundos)
    return versao


def _abrir(**opcoes):
    saida = StringIO()
    call_command(
        "abrir_casos_de_cpf_coincidente",
        banco=settings.DATABASES["default"]["NAME"],
        stdout=saida,
        **opcoes,
    )
    return saida.getvalue()


def test_o_comando_abre_o_caso_antigo_e_e_idempotente(selecao):
    """FR-9511: a coincidência enviada antes da `193` ganha caso; a segunda rodada não cria nada."""
    _coincidencia_antiga(selecao)

    assert "1 a abrir, 0 já existiam" in _abrir(dry_run=True)
    assert not CasoDeCpfCoincidente.objects.filter(edital=selecao).exists()

    assert "1 abertos, 0 já existiam" in _abrir()
    assert CasoDeCpfCoincidente.objects.filter(
        edital=selecao, cpf_normalizado="11144477735"
    ).exists()
    assert "0 abertos, 1 já existiam" in _abrir()
    assert CasoDeCpfCoincidente.objects.filter(edital=selecao).count() == 1


def test_o_comando_nao_avisa_o_candidato_com_as_inscricoes_encerradas(selecao):
    """FR-9511: o aviso pediria um documento que já não se pode enviar."""
    versao = _coincidencia_antiga(selecao)
    _com_periodo(
        versao,
        startAt=(timezone.now() - timedelta(days=5)).isoformat(),
        endAt=(timezone.now() - timedelta(days=1)).isoformat(),
    )

    _abrir()

    caso = CasoDeCpfCoincidente.objects.get(edital=selecao)
    assert not Aviso.objects.filter(caso_de_cpf=caso).exists()


def test_o_comando_recusa_o_banco_que_nao_e_o_conectado():
    with pytest.raises(Exception, match="não é o conectado"):
        call_command("abrir_casos_de_cpf_coincidente", banco="outro_banco", stdout=StringIO())


# ---------------------------------------------------------------------------
# Revisão de código do #625
# ---------------------------------------------------------------------------


def _vigente(cenario):
    return VersaoConsolidada.objects.filter(edital_id=cenario.inscricao.edital_id).latest(
        "materialized_at"
    )


def _estado_na_fila(caso):
    from processo_seletivo.coincidencias.application import selectors

    (carregado,) = selectors._carregar(CasoDeCpfCoincidente.objects.filter(pk=caso.pk))
    return selectors.estado_do_caso(carregado)


def test_o_periodo_cancelado_nao_anuncia_prazo_futuro(caso_de_cpf_da_maria):
    """O cancelado encerra o envio com o término ainda no futuro: não há prazo a mostrar."""
    cenario = caso_de_cpf_da_maria
    _com_periodo(
        cenario.inscricao.versao_aceita,
        status="CANCELADO",
        endAt=(timezone.now() + timedelta(days=10)).isoformat(),
    )

    contexto = evidencias.contexto_do_titular(
        inscricao_id=cenario.inscricao.id,
        identity_subject=cenario.inscricao.identity_subject,
    )

    assert contexto.envio_aberto is False
    assert contexto.prazo is None
    assert evidencias.prazo_da_solicitacao(cenario.solicitacao) is None


def _com_regra_legada_e_revisao_ate(cenario, fim):
    versao = cenario.inscricao.versao_aceita
    conteudo = deepcopy(_vigente(cenario).content)
    revisao = str(uuid.uuid4())
    conteudo["schedule"].append(
        {
            "id": revisao,
            "type": "CPF_REVIEW",
            "description": "Revisão da decisão sobre identidade",
            "startAt": (fim - timedelta(days=3)).isoformat(),
            "endAt": fim.isoformat(),
        }
    )
    conteudo["coincidentCpfRule"] = {
        "evidenceEventId": revisao,
        "reviewEventId": revisao,
        "institutionalEmail": "selecao@example.test",
        "instructions": "Envie documento oficial.",
        "retentionDays": 90,
        "effectiveRegistrationRule": "LATEST_PER_PROFILE_THEN_TOTAL_LIMIT",
    }
    republicar(versao, conteudo)


def _pedido_de_revisao(cenario, recebida_em):
    from processo_seletivo.coincidencias.models import ManifestacaoDoCaso

    return ManifestacaoDoCaso.objects.create(
        caso=cenario.caso,
        identity_subject=cenario.inscricao.identity_subject,
        natureza=ManifestacaoDoCaso.Natureza.REVISAO,
        resumo="Peço revisão.",
        recebida_em=recebida_em,
        registrada_por="presidente",
        registrada_em=timezone.now(),
    )


def test_o_pedido_tardio_sob_a_regra_da_182_nao_reabre_o_caso(caso_de_cpf_da_maria):
    """O prazo de revisão que o Edital publicou vale para a decisão tomada sob ele.

    A `182` registrava o pedido tardio sem efeito suspensivo; contá-lo no deploy reabriria casos que
    já liberavam o Edital.
    """
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)
    fim_da_revisao = timezone.now() + timedelta(days=1)
    _com_regra_legada_e_revisao_ate(cenario, fim_da_revisao)
    _decidir(cenario)

    _pedido_de_revisao(cenario, fim_da_revisao + timedelta(days=1))

    assert _aferir(cenario).casos_pendentes == ()
    assert _estado_na_fila(cenario.caso).value == "DECIDIDO"

    _pedido_de_revisao(cenario, fim_da_revisao - timedelta(hours=1))

    assert _aferir(cenario).casos_pendentes == (cenario.caso.id,)
    assert _estado_na_fila(cenario.caso).value == "EM_REVISAO"


def test_a_retificacao_do_teto_tira_o_caso_de_decidido_na_fila(caso_de_cpf_da_maria):
    """A fila e a porta conferem o mesmo: universo e teto da norma."""
    cenario = caso_de_cpf_da_maria
    encerrar_inscricoes(cenario)
    _decidir(cenario)
    assert _estado_na_fila(cenario.caso).value == "DECIDIDO"

    conteudo = deepcopy(_vigente(cenario).content)
    conteudo["maxInscricoesPorCandidato"] = (conteudo.get("maxInscricoesPorCandidato") or 1) + 1
    _retificar(cenario.inscricao.edital, conteudo)

    assert _aferir(cenario).casos_pendentes == (cenario.caso.id,)
    assert _estado_na_fila(cenario.caso).value == "EM_ANALISE"


def test_a_agenda_le_a_participacao_com_as_inscricoes_abertas(caso_de_cpf_da_maria):
    """A agenda não é ato da FR-8451: as telas dela não esperam o fim do período."""
    from processo_seletivo.agendamento.application import leitura
    from processo_seletivo.resultados.application import prontidao

    cenario = caso_de_cpf_da_maria
    _decidir(cenario)
    edital = cenario.inscricao.edital
    # A porta corre antes de olhar a Etapa: a seleção sintética não tem nenhuma.
    etapa_id = uuid.uuid4()

    assert leitura.participacao(edital, etapa_id) is not None
    with pytest.raises(DomainError) as recusa:
        prontidao.participacao_detalhada(edital=edital, etapa_id=etapa_id)
    assert recusa.value.code == participacao.PERIODO_ABERTO


def test_o_recurso_nao_espera_o_fim_do_periodo(caso_de_cpf_da_maria):
    """O recurso parte de Resultado publicado e tem prazo correndo; o caso pendente ainda recusa."""
    cenario = caso_de_cpf_da_maria

    with pytest.raises(DomainError) as recusa:
        participacao.exigir_inscricao_efetiva(
            inscricao=cenario.inscricao,
            instante=timezone.now(),
            operacao="interpor recurso",
            exigir_periodo=False,
        )
    assert recusa.value.code == participacao.CASO_PENDENTE

    _decidir(cenario)

    participacao.exigir_inscricao_efetiva(
        inscricao=cenario.inscricao,
        instante=timezone.now(),
        operacao="interpor recurso",
        exigir_periodo=False,
    )
    with pytest.raises(DomainError) as recusa:
        participacao.exigir_inscricao_efetiva(
            inscricao=cenario.inscricao, instante=timezone.now(), operacao="sortear"
        )
    assert recusa.value.code == participacao.PERIODO_ABERTO
