"""O lembrete da convocação: quem recebe, uma vez só, e o que o para antes de sair (213, US1, US2).

**O relógio é adiantado, e o prazo fica onde a comissão o pôs**: a convocação nasce hoje, com o
vencimento a seis dias, e o despacho roda no dia do lembrete.
"""

import threading
from datetime import UTC, datetime, time, timedelta
from email import message_from_string
from types import SimpleNamespace
from unittest import mock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avisos.application import despacho, lembretes, pendencias
from processo_seletivo.avisos.application.confirmar import recusar_reenvio_da_pendencia
from processo_seletivo.avisos.application.despacho import despachar
from processo_seletivo.avisos.domain import nomes
from processo_seletivo.avisos.models import (
    Aviso,
    DestinatarioDoAviso,
    InterrupcaoDoAviso,
    TentativaDeEnvio,
)
from processo_seletivo.convocacao.application.selectors import contexto_do_recorte
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.diagnostico.domain.nomes import ATENCAO, FALHOU, SUCESSO
from processo_seletivo.diagnostico.models import ExecucaoDeRotina
from processo_seletivo.diagnostico.sondas.correio import fila_dos_avisos
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as f
from tests.fixtures import jornada_do_convocado as j
from tests.fixtures.convocacao import convocar
from tests.fixtures.correio_falso import correio_falso  # noqa: F401  (fixture)
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.edital import PROFILE_ID
from tests.integration.convocacao.test_correcao_da_convocacao import corrigir

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

BRASILIA = ZoneInfo("America/Sao_Paulo")
OS_QUATRO = (d.CERTIDAO, d.HISTORICO, d.CERTIFICADO_DO_MEDIO, d.RESIDENCIA)


# Lido uma vez: na suíte que atravessa a meia-noite, `HORA` ficava num dia e `dia()`, no outro.
HOJE = timezone.localtime(timezone.now(), BRASILIA).date()


def dia(dias, hora=17, minuto=0):
    """`dias` a partir de `HOJE`, no calendário de Brasília."""
    return datetime.combine(HOJE + timedelta(days=dias), time(hora, minuto), tzinfo=BRASILIA)


VENCIMENTO = dia(6)
HORA = dia(4, 9)


def em(instante):
    """O relógio do sistema em `instante`, em UTC, como `timezone.now` o devolve."""
    return mock.patch.object(timezone, "now", lambda: instante.astimezone(UTC))


def rodar(instante=HORA, **kwargs):
    with em(instante):
        return despachar(**kwargs)


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return SimpleNamespace(
        gestor=gestor,
        api_client=api_client,
        manager_headers=manager_headers,
        process_payload=process_payload,
    )


@pytest.fixture
def correio(correio_falso):  # noqa: F811
    """Um servidor SMTP de verdade, local: o que se conta é o que ele recebeu."""
    return correio_falso()


def montar(fx, *, vencimento=VENCIMENTO, requerimento=False, comunicar=True, documentos=None):
    cenario = j.certame(
        fx,
        prefixo="lembrete-213",
        documentos=d.documentos_do_aluno() if documentos is None else documentos,
        requerimento=requerimento,
    )
    pessoa, convocacao = j.convocar(
        cenario,
        fx.gestor,
        letra="l213",
        vencimento_em=None,
        comunicar=comunicar,
        vencimento=vencimento,
    )
    return SimpleNamespace(edital=cenario[0], pessoa=pessoa, convocacao=convocacao)


@pytest.fixture
def chamada(fx):
    return montar(fx)


def enviar(chamada, *requisitos):
    for n, requisito in enumerate(requisitos):
        d.apresentar(
            chamada.pessoa, chamada.convocacao, requisito, corpo=f"{requisito}{n}".encode()
        )


def do_lembrete():
    return Aviso.objects.filter(origem=nomes.LEMBRETE).order_by("solicitado_em")


# --- Quem recebe (FR-11700 a FR-11702, SC-5500) ---------------------------------------------------


def test_uma_mensagem_a_quem_ainda_precisa_agir_e_nenhuma_repetida(chamada, correio):
    assert rodar(HORA - timedelta(minutes=1)).lembretes == 0
    enviar(chamada, d.CERTIDAO)

    resumo = rodar()

    assert (resumo.lembretes, resumo.tentadas) == (1, 1)
    [mensagem] = correio.mensagens
    lida = message_from_string(mensagem["conteudo"])
    recebido = lida.get_payload()[0].get_payload()
    assert "Este é um lembrete da sua convocação" in recebido and "Falta enviar:" in recebido
    aviso = do_lembrete().get()
    destinatario = DestinatarioDoAviso.objects.get(aviso=aviso)
    assert mensagem["para"] == [destinatario.endereco]
    assert aviso.assunto.endswith(
        f"faltam documentos da sua convocação, prazo até {VENCIMENTO:%d/%m}"
    )
    assert "- Histórico escolar do ensino médio" in aviso.corpo
    assert "Certidão" not in aviso.corpo, "a certidão já chegou"
    assert (
        f"http://localhost:8000/selecoes/inscricoes/{chamada.pessoa.id}/convocacao" in aviso.corpo
    )
    for proibido in (chamada.pessoa.nome, chamada.pessoa.protocolo, "CPF"):
        assert proibido not in f"{aviso.assunto} {aviso.corpo}"
    # O autor é o sistema, com a regra por extenso (FR-11709).
    assert aviso.solicitado_por == nomes.SUJEITO_DO_DESPACHO
    assert "FR-11700" in aviso.justificativa
    trilha = RegistroAuditoria.objects.get(operation=nomes.OPERACAO_LEMBRETE)
    assert trilha.aggregate_id == aviso.id
    assert destinatario.endereco not in trilha.reason and chamada.pessoa.nome not in trilha.reason

    # SC-5502: as execuções seguintes, na janela inteira, não repetem ninguém.
    for depois in (1, 5, 60, 60 * 24, 60 * 40):
        assert rodar(HORA + timedelta(minutes=depois)).lembretes == 0
    assert len(correio.mensagens) == 1


def test_na_mesma_chamada_so_recebe_quem_deve(fx, correio):
    """SC-5500: nada enviado e com pendência recebem; tudo enviado, sem conferência, não."""
    edital, _, inscricoes = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="lembrete-tres",
        geral=3,
        cut=regra(surplusCount=1),
    )
    fila = contexto_do_recorte(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None)[
        "fila"
    ]
    pessoas = {i.id: i for i in inscricoes}
    convocadas = []
    for n, inscricao_id in enumerate(fila[:3]):
        feita = convocar(
            edital, fx.gestor, inscricao_id, vencimento=VENCIMENTO, idempotency_key=f"tres-{n}"
        )
        convocacao = Convocacao.objects.get(id=feita["id"])
        d.comunicar(edital, fx.gestor, convocacao, chave=f"tres-com-{n}")
        convocadas.append((pessoas[inscricao_id], convocacao))
    correio.mensagens.clear()
    (nada, _), (tudo, da_tudo), (pendente, da_pendente) = convocadas
    d.apresentar(tudo, da_tudo, d.FICHA, corpo=b"ficha")
    d.apresentar(pendente, da_pendente, d.FICHA, corpo=b"ficha cortada")
    d.conferir(
        fx.gestor, da_pendente, d.FICHA, "PENDENTE", chave="pend", motivo="Falta a assinatura."
    )

    rodar()

    corpos = {
        x.inscricao_id: x.aviso.corpo
        for x in DestinatarioDoAviso.objects.filter(aviso__origem=nomes.LEMBRETE).select_related(
            "aviso"
        )
    }
    assert set(corpos) == {nada.id, pendente.id}
    assert "Falta enviar:" in corpos[nada.id]
    assert "Falta corrigir:" in corpos[pendente.id]
    assert "assinatura" not in corpos[pendente.id].split("—")[0].lower(), "o motivo fica no portal"


@pytest.mark.parametrize("rascunho", [False, True])
def test_so_o_requerimento_falta(fx, correio, rascunho):
    chamada = montar(fx, requerimento=True, documentos=[])
    if rascunho:
        j.abrir_rascunho(chamada.pessoa)

    rodar()

    assert "falta o Requerimento de Matrícula" in do_lembrete().get().assunto


def test_so_o_condicional_falta_e_a_condicao_vai_junto(fx, correio):
    documentos = [
        *d.documentos_do_bolsista()[:1],
        {**d.documentos_do_bolsista()[1], "requiredWhen": "para candidatos do sexo masculino"},
    ]
    montar(fx, documentos=documentos)

    rodar()

    aviso = do_lembrete().get()
    assert "pode faltar documento" in aviso.assunto
    assert "Bolsista, para candidatos do sexo masculino" in aviso.corpo


def _tudo_enviado(c, fx):
    enviar(c, *OS_QUATRO)


def _com_desfecho(c, fx):
    d.desfechar(c.edital, fx.gestor, c.convocacao, da_convocacao.DESISTENCIA_EXPRESSA, "d")


def _com_renuncia(c, fx):
    from tests.fixtures.renuncia import renunciar

    renunciar(c.pessoa)


def _edital_cancelado(c, fx):
    """Pelo comando: o Processo continua ativo, e ninguém mais vai conferir nada (revisão)."""
    from processo_seletivo.processos.application.finalizacao import cancel_edital
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.seguranca.domain import Actor

    edital = Edital.objects.get(pk=c.edital.id)
    cancel_edital(
        actor=Actor("gabi", edital.institution_scope, frozenset({"edital:cancelar"})),
        edital_id=edital.id,
        expected_revision=edital.revision,
        reason="Cancelado.",
        idempotency_key="cancelar",
        correlation_id="teste-213",
    )


def _processo_encerrado(c, fx):
    j.encerrar_o_processo(c.edital)


@pytest.mark.parametrize(
    "parada", [_tudo_enviado, _com_desfecho, _com_renuncia, _processo_encerrado, _edital_cancelado]
)
def test_quem_nada_tem_a_fazer_nao_recebe(chamada, fx, correio, parada):
    """FR-11702."""
    parada(chamada, fx)

    assert rodar().lembretes == 0
    assert not do_lembrete().exists()


def test_sem_endereco_nada_se_grava(chamada, monkeypatch):
    from processo_seletivo.identidade.application import endereco

    monkeypatch.setattr(
        endereco, "enderecos_das_inscricoes", lambda inscricoes: {i.id: "" for i in inscricoes}
    )
    assert rodar().lembretes == 0
    assert not do_lembrete().exists()


@pytest.mark.parametrize(
    ("parada", "motivo"),
    [
        (_tudo_enviado, lembretes.NADA_FALTA),
        (_com_desfecho, "convocação com resultado"),
        (_com_renuncia, "renúncia à vaga à espera de registro"),
        (_processo_encerrado, "Processo encerrado ou cancelado"),
        (_edital_cancelado, "Edital cancelado"),
    ],
)
def test_o_que_muda_entre_a_fila_e_o_envio_o_interrompe(chamada, fx, parada, motivo):
    """FR-11706, cenários 4 e 5 da US1."""
    with em(HORA):
        assert lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho) == (1, 0)
    parada(chamada, fx)

    resumo = rodar(HORA + timedelta(minutes=1))

    assert (resumo.tentadas, resumo.interrompidos) in {(0, 1), (1, 1)}
    assert motivo in InterrupcaoDoAviso.objects.get(aviso__origem=nomes.LEMBRETE).motivo
    assert rodar(HORA + timedelta(minutes=2)).lembretes == 0


def test_o_que_se_entrega_no_balcao_nao_e_dito_por_enviar(fx, correio):
    """217: do balcão o sistema não sabe nada, até alguém registrar o que faltou."""
    from processo_seletivo.convocacao.application.recebimento import registrar_recebimento

    declaracao = f.do_balcao()
    cenario = f.montar(
        fx,
        declaracao,
        prefixo="lembrete-balcao",
        documentos=d.documentos_do_aluno(),
        vencimento=VENCIMENTO,
    )
    assert rodar().lembretes == 0

    registrar_recebimento(
        actor=fx.gestor,
        convocacao_id=cenario.convocacao.id,
        faltaram={d.item(cenario.convocacao, d.HISTORICO).id: "Só a primeira página."},
        idempotency_key="balcao",
        correlation_id="balcao",
    )
    rodar(HORA + timedelta(minutes=5))

    corpo = do_lembrete().get().corpo
    assert "Falta levar pessoalmente:\n\n- Histórico escolar" in corpo
    assert f"Onde: {f.LOCAL}." in corpo and "Falta enviar" not in corpo


def test_o_edital_encerrado_nao_para_o_lembrete(chamada, correio):
    """Encerrado, o Edital continua convocando pela validade (187): só o cancelado para."""
    from processo_seletivo.processos.models import Edital

    Edital.objects.filter(pk=chamada.edital.id).update(status=Edital.Status.ENCERRADO)
    assert rodar().lembretes == 1


def test_quem_foi_orientado_ao_balcao_le_a_lista_com_ressalva(fx, correio):
    """214, FR-11879: o que não chegou pelo portal pode ter chegado na Secretaria.

    Nem se afirma que falta, nem se cala: calar deixaria só a pendência na lista, e a pessoa a leria
    como a lista inteira. O Requerimento só existe no GPS: esse falta de fato.
    """
    cenario = j.certame(
        fx, prefixo="lembrete-orientada", documentos=d.documentos_do_aluno(), requerimento=True
    )
    pessoa, convocacao = j.convocar(
        cenario,
        fx.gestor,
        letra="o213",
        vencimento_em=None,
        vencimento=VENCIMENTO,
        orientacao=j.PRESENCIAL,
    )
    _pendente(SimpleNamespace(pessoa=pessoa, convocacao=convocacao), fx)

    rodar()

    corpo = do_lembrete().get().corpo
    certo, talvez = corpo.split("Pelo portal ainda não recebemos:")
    assert "- Requerimento de Matrícula" in certo and "Histórico" not in certo
    assert "Falta corrigir:\n\n- Comprovante de residência" in certo
    assert "- Histórico escolar do ensino médio" in talvez and "residência" not in talvez
    assert "Se você já entregou como a comissão indicou, desconsidere esta parte." in talvez


def test_o_erro_na_releitura_de_um_nao_para_os_outros(chamada, fx, correio, caplog):
    """Uma pessoa com dado inesperado calava a fila inteira, minuto após minuto."""
    with em(HORA):
        lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho)
    primeiro = do_lembrete().get()
    destinatario = DestinatarioDoAviso.objects.get(aviso=primeiro)
    outro = Aviso.objects.create(
        edital=primeiro.edital,
        institution_scope=primeiro.institution_scope,
        origem=nomes.RECEBIMENTO,
        motivo=nomes.PRIMEIRO_AVISO,
        perfil_id=primeiro.perfil_id,
        marco_id=primeiro.marco_id,
        assunto="outro",
        corpo="outro",
        solicitado_por="x",
        solicitado_em=HORA + timedelta(seconds=5),
        idempotency_key="outro",
    )
    DestinatarioDoAviso.objects.create(
        aviso=outro,
        inscricao=destinatario.inscricao,
        convocacao=destinatario.convocacao,
        elegibilidade=nomes.ELEGIVEL,
        endereco=destinatario.endereco,
    )
    correio.mensagens.clear()

    with (
        mock.patch.object(lembretes, "faltas_da", side_effect=KeyError(chamada.pessoa.nome)),
        em(HORA + timedelta(minutes=1)),
    ):
        call_command("despachar_avisos")

    assert len(correio.mensagens) == 1, "o outro aviso saiu"
    execucao = ExecucaoDeRotina.objects.latest("iniciada_em")
    assert execucao.desfecho == SUCESSO and "1 aviso(s) com erro" in execucao.resumo
    assert chamada.pessoa.nome not in caplog.text
    # O aviso com erro aparece por si, na fila do diagnóstico, e não esconde a falha da rotina.
    lida = fila_dos_avisos(SimpleNamespace(agora=HORA + timedelta(minutes=30)))
    assert lida.situacao == ATENCAO and lida.evidencia.startswith("1 avisos pendentes")


def test_a_geracao_que_falha_para_todos_e_falha_da_rotina(tres, monkeypatch):
    """Nenhum aviso nascia, a fila ficava vazia, e a rotina dizia "sucesso"."""

    def quebrar(_):
        raise ValueError("dado inesperado")

    monkeypatch.setattr(lembretes, "faltas_da", quebrar)

    resumo = rodar()

    assert (resumo.lembretes, resumo.com_erro, resumo.falha_nos_lembretes) == (0, 3, True)


def test_os_que_dao_erro_nao_tomam_o_lugar_dos_outros(tres, correio):
    """Sessenta avisos quebrados ocupavam o limite do minuto, e nenhum outro saía por um dia."""
    with em(HORA):
        lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho)
    real = lembretes.motivo_para_nao_enviar
    # Os três nasceram no mesmo instante: a ordem do despacho é a do identificador.
    ultima = max(do_lembrete(), key=lambda aviso: aviso.id)

    def reler(destinatario, *, agora):
        if destinatario.aviso_id != ultima.id:
            raise KeyError("dado inesperado")
        return real(destinatario, agora=agora)

    with mock.patch.object(lembretes, "motivo_para_nao_enviar", reler):
        resumo = rodar(HORA + timedelta(minutes=1), limite=1)

    assert (resumo.tentadas, resumo.com_erro) == (1, 2)
    assert len(correio.mensagens) == 1


@pytest.fixture
def tres(fx, correio):
    """Três convocadas da mesma chamada, todas devendo a ficha."""
    edital, _, inscricoes = d.montar(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        documentos=d.documentos_do_bolsista(),
        prefixo="lembrete-isola",
        geral=3,
        cut=regra(surplusCount=1),
    )
    fila = contexto_do_recorte(edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None)[
        "fila"
    ][:3]
    for n, inscricao_id in enumerate(fila):
        feita = convocar(
            edital, fx.gestor, inscricao_id, vencimento=VENCIMENTO, idempotency_key=f"isola-{n}"
        )
        d.comunicar(
            edital, fx.gestor, Convocacao.objects.get(id=feita["id"]), chave=f"isola-com-{n}"
        )
    correio.mensagens.clear()
    return SimpleNamespace(edital=edital, fila=fila)


@pytest.mark.parametrize("onde", ["leitura", "texto"])
def test_o_erro_de_uma_pessoa_nao_tira_o_lembrete_das_outras(tres, correio, monkeypatch, onde):
    """E a dela se conta no resumo da rotina, sem que a rotina deixe de ter rodado."""
    from processo_seletivo.convocacao.application import resposta

    azarada = Convocacao.objects.get(inscricao_id=tres.fila[0]).id
    if onde == "leitura":
        real = resposta.respostas_das

        def ler(convocacoes, **kwargs):
            convocacoes = list(convocacoes)
            if azarada in {c.id for c in convocacoes}:
                raise KeyError("dado inesperado")
            return real(convocacoes, **kwargs)

        monkeypatch.setattr(resposta, "respostas_das", ler)
    else:
        original = lembretes._Contexto.compor

        def compor(contexto, convocacao, *args, **kwargs):
            if convocacao.id == azarada:
                raise KeyError("dado inesperado")
            return original(contexto, convocacao, *args, **kwargs)

        monkeypatch.setattr(lembretes._Contexto, "compor", compor)

    with em(HORA):
        call_command("despachar_avisos")

    assert len(correio.mensagens) == 2
    execucao = ExecucaoDeRotina.objects.latest("iniciada_em")
    assert execucao.desfecho == SUCESSO and "1 aviso(s) com erro" in execucao.resumo


# --- O prazo (US2, FR-11703 a FR-11706) -----------------------------------------------------------


def _corrigida(chamada, fx, vencimento, *, quando=None, chave="corrigir"):
    with em(quando or timezone.now()):
        feita = corrigir(
            chamada.edital, fx.gestor, chamada.convocacao, vencimento=vencimento, chave=chave
        )
    return (
        Convocacao.objects.filter(inscricao=chamada.pessoa, sucessoras__isnull=True).get()
        if feita
        else None
    )


def test_corrigido_antes_o_lembrete_e_so_o_da_data_nova(chamada, fx, correio):
    novo = dia(9)
    _corrigida(chamada, fx, novo)

    assert rodar().lembretes == 0, "a data antiga não lembra mais ninguém"
    assert rodar(dia(7, 9)).lembretes == 1
    assert f"prazo até {novo:%d/%m}" in do_lembrete().get().assunto


def test_corrigido_depois_sai_outro_com_a_data_nova(chamada, fx, correio):
    rodar()
    novo = dia(9)
    _corrigida(chamada, fx, novo, quando=HORA + timedelta(hours=1))

    assert rodar(HORA + timedelta(hours=2)).lembretes == 0
    assert rodar(dia(7, 9)).lembretes == 1
    assert [a.assunto[-5:] for a in do_lembrete()] == [f"{VENCIMENTO:%d/%m}", f"{novo:%d/%m}"]


def test_corrigido_na_fila_o_antigo_nao_sai(chamada, fx, correio):
    """SC-5501: ninguém recebe um vencimento que deixou de valer."""
    with em(HORA):
        lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho)
    _corrigida(chamada, fx, dia(9), quando=HORA + timedelta(seconds=10))

    resumo = rodar(HORA + timedelta(minutes=1))

    assert resumo.interrompidos == 1
    assert not TentativaDeEnvio.objects.filter(destinatario__aviso__origem=nomes.LEMBRETE).exists()


def test_corrigido_com_o_mesmo_prazo_nao_repete(chamada, fx, correio):
    """A unidade é o vencimento, e não a convocação: outro texto na mesma data é o mesmo prazo."""
    rodar()
    _corrigida(chamada, fx, VENCIMENTO, quando=HORA + timedelta(hours=1))

    assert rodar(HORA + timedelta(hours=2)).lembretes == 0
    assert do_lembrete().count() == 1


@pytest.mark.parametrize("vencimento", [None, dia(1, 23, 59)])
def test_sem_vencimento_ou_com_prazo_curto_nao_ha_lembrete(fx, correio, vencimento):
    chamada = montar(fx, vencimento=vencimento)
    fim = vencimento or dia(6)

    for horas in range(0, 72, 6):
        instante = timezone.now() + timedelta(hours=horas)
        if instante < fim:
            assert rodar(instante).lembretes == 0
    assert chamada.convocacao.vencimento == vencimento


@pytest.mark.parametrize(
    ("quando", "sai"),
    [(dia(4, 0, 1), 0), (dia(4, 8, 57), 0), (dia(3, 23, 59), 1), (dia(3, 14), 1)],
)
def test_no_dia_em_que_a_convocacao_chega_ninguem_e_lembrado(fx, correio, quando, sai):
    """FR-11704: a comunicação do prazo é de dia anterior ao do lembrete.

    A de três dias, comunicada à tarde, tem lembrete: com 24 horas corridas ela não tinha.
    """
    cenario = j.certame(fx, prefixo="lembrete-perto", documentos=d.documentos_do_aluno())
    with em(quando):
        j.convocar(cenario, fx.gestor, letra="p213", vencimento_em=None, vencimento=dia(6, 23, 59))
    assert rodar().lembretes == sai


@pytest.mark.parametrize(("vencimento", "sai"), [(VENCIMENTO, 1), (dia(6, 20), 0)])
def test_corrigir_so_o_texto_nao_e_comunicar_o_prazo_de_novo(
    chamada, fx, correio, na_gestao, vencimento, sai
):
    """Corrigida no dia do lembrete: com o mesmo vencimento, a pessoa já o conhecia."""
    _corrigida(chamada, fx, vencimento, quando=dia(4, 7))
    previsto = f"previsto para {HORA:%d/%m/%Y} às 09:00, se ainda faltar algo da pessoa."
    assert (_na_pagina(na_gestao, chamada, dia(4, 8)) == previsto) is bool(sai)
    with em(dia(4, 8)):
        corpo = na_gestao.get(
            reverse("interface:convocacao", args=[chamada.edital.id, MARCO])
        ).content.decode()
    assert ("Lembrete automático por e-mail em" in corpo) is bool(sai)

    assert rodar().lembretes == sai


def test_sem_comunicacao_o_prazo_nao_corre_e_ninguem_e_lembrado(fx, correio):
    montar(fx, comunicar=False)
    assert rodar().lembretes == 0


def test_atrasado_vale_ate_doze_horas_antes(chamada, correio):
    """O despacho parado, ou a chave ligada tarde: sai enquanto ajuda, e não depois."""
    limite = VENCIMENTO - timedelta(hours=12)
    assert rodar(limite + timedelta(minutes=1)).lembretes == 0
    assert rodar(VENCIMENTO + timedelta(days=30)).lembretes == 0
    assert rodar(limite - timedelta(minutes=1)).lembretes == 1


def test_vencimento_de_madrugada_lembra_pelo_dia(fx, correio):
    montar(fx, vencimento=dia(6, 0, 30))
    assert rodar(HORA - timedelta(minutes=1)).lembretes == 0
    assert rodar(HORA).lembretes == 1


def test_o_que_falta_mudou_na_fila_e_o_seguinte_sai_certo(chamada, correio):
    """FR-11706, D-003: recomposto, sem contar como outro lembrete."""
    correio.mensagens.clear()
    with em(HORA):
        lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho)
    enviar(chamada, d.CERTIDAO)

    primeira = rodar(HORA + timedelta(minutes=1))
    segunda = rodar(HORA + timedelta(minutes=2))

    assert (primeira.tentadas, primeira.interrompidos) == (0, 1)
    assert (segunda.lembretes, segunda.tentadas) == (1, 1)
    assert len(correio.mensagens) == 1
    assert "Certidão" not in do_lembrete().last().corpo
    assert rodar(HORA + timedelta(minutes=3)).lembretes == 0


def test_o_que_uma_pessoa_interrompeu_continua_interrompido(chamada, fx, correio):
    from processo_seletivo.avisos.application.interromper import interromper

    with em(HORA):
        lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho)
        interromper(
            actor=fx.gestor,
            aviso_id=do_lembrete().get().id,
            motivo="A comissão vai prorrogar.",
            idempotency_key="parar",
            correlation_id="parar",
        )

    resumo = rodar(HORA + timedelta(minutes=1))

    assert (resumo.lembretes, resumo.tentadas) == (0, 0)


# --- Uma vez só, no banco (FR-11703) --------------------------------------------------------------


def test_o_banco_recusa_o_segundo_lembrete_do_mesmo_vencimento(chamada, correio):
    rodar()
    copia = do_lembrete().get()
    copia.pk, copia._state.adding = None, True
    copia.id = uuid4()

    with pytest.raises(IntegrityError, match=lembretes.UNICO), transaction.atomic():
        copia.save()


@pytest.mark.skipif(connection.vendor != "postgresql", reason="a corrida é do PostgreSQL")
def test_duas_execucoes_simultaneas_entregam_uma_mensagem(chamada, correio):
    """Sem a trava global, para que só o índice único as separe: a geração corre nas duas."""
    correio.mensagens.clear()
    largada, gerados, erros = threading.Barrier(2), [], []

    def gerar_e_enviar():
        try:
            largada.wait()
            gerados.append(lembretes.gerar(agora=timezone.now(), autor=despacho._Despacho))
            despachar()
        except Exception as erro:  # noqa: BLE001 — o caso conta o que a corrida produziu
            erros.append(erro)
        finally:
            connection.close()

    with em(HORA):
        linhas = [threading.Thread(target=gerar_e_enviar) for _ in range(2)]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join()
        despachar()

    assert erros == []
    assert sorted(gerados) == [(0, 0), (1, 0)]
    assert len(correio.mensagens) == 1


# --- A chave, a rotina e o limite do dia ----------------------------------------------------------


def test_desligada_nada_se_grava_e_ligada_depois_nao_alcanca_o_passado(chamada, correio, settings):
    """FR-11753."""
    settings.AVISOS_AOS_CANDIDATOS = False
    assert rodar().desabilitado
    assert not do_lembrete().exists()

    settings.AVISOS_AOS_CANDIDATOS = True
    assert rodar(VENCIMENTO - timedelta(hours=11)).lembretes == 0


def test_a_falha_ao_gerar_nao_cala_os_outros_e_vai_ao_registro_da_rotina(monkeypatch, db):
    def quebra(**_):
        raise RuntimeError("quebrou")

    monkeypatch.setattr(lembretes, "gerar", quebra)

    call_command("despachar_avisos")

    execucao = ExecucaoDeRotina.objects.latest("iniciada_em")
    assert execucao.desfecho == FALHOU and "a geração dos lembretes falhou" in execucao.resumo


def _pendente(chamada, fx):
    d.apresentar(chamada.pessoa, chamada.convocacao, d.RESIDENCIA, corpo=b"cortado")
    d.conferir(
        fx.gestor, chamada.convocacao, d.RESIDENCIA, "PENDENTE", chave="pend", motivo="Cortado."
    )


def _avisar_pendencia(chamada, fx, chave="avisar"):
    return pendencias.avisar_pendencias(
        actor=fx.gestor,
        edital_id=chamada.edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        endereco_do_portal="http://testserver/",
        idempotency_key=chave,
        correlation_id="teste-213",
    )


def test_um_e_mail_por_dia_entre_o_aviso_da_comissao_e_o_lembrete(chamada, fx, correio):
    """FR-11732, nos dois sentidos."""
    _pendente(chamada, fx)
    with em(HORA - timedelta(hours=1)):
        _avisar_pendencia(chamada, fx)

    assert rodar().lembretes == 0
    assert rodar(HORA + timedelta(hours=15, minutes=1)).lembretes == 0, "nem de madrugada"
    assert rodar(HORA + timedelta(days=1)).lembretes == 1

    with em(HORA + timedelta(days=1, hours=1)), pytest.raises(DomainError) as recusa:
        _avisar_pendencia(chamada, fx, chave="de-novo")
    assert pendencias.JA_AVISADA_HOJE in recusa.value.detail


def test_nem_se_reenvia_nem_se_confirma(chamada, correio):
    rodar()
    with pytest.raises(DomainError) as recusa:
        recusar_reenvio_da_pendencia(do_lembrete().get())
    assert recusa.value.code == nomes.AVISO_AUTOMATICO_SEM_REENVIO


# --- O que a comissão lê (FR-11710, UX-3303) ------------------------------------------------------


@pytest.fixture
def na_gestao(client, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    client.post(reverse("interface:identificar"), {"subject": "carlos", "papeis": ["gestor"]})
    return client


def _na_pagina(cliente, chamada, instante):
    vigente = Convocacao.objects.get(inscricao=chamada.pessoa, sucessoras__isnull=True)
    with em(instante):
        corpo = cliente.get(
            reverse("interface:convocacao-da-pessoa", args=[chamada.edital.id, MARCO, vigente.id])
        ).content.decode()
    if "Lembrete automático:" not in corpo:
        return ""
    return corpo.split("Lembrete automático:</strong> ")[1].split("</p>")[0]


def test_a_pagina_da_pessoa_diz_antes_e_depois(chamada, na_gestao, correio):
    agora = timezone.now()
    previsto = f"{HORA:%d/%m/%Y} às 09:00"
    assert _na_pagina(na_gestao, chamada, agora) == (
        f"previsto para {previsto}, se ainda faltar algo da pessoa."
    )
    assert _na_pagina(na_gestao, chamada, HORA) == "sai nos próximos minutos."
    assert "não sai mais" in _na_pagina(na_gestao, chamada, VENCIMENTO - timedelta(hours=1))

    rodar()

    assert "aceito pelo servidor de correio em" in _na_pagina(na_gestao, chamada, HORA)


def test_a_pagina_diz_por_que_nao_ha_lembrete(chamada, na_gestao, correio, settings, fx):
    enviar(chamada, *OS_QUATRO)
    assert _na_pagina(na_gestao, chamada, HORA) == "não saiu: não falta nada da parte da pessoa."
    settings.AVISOS_AOS_CANDIDATOS = False
    assert _na_pagina(na_gestao, chamada, HORA) == lembretes.DESLIGADO
    settings.AVISOS_AOS_CANDIDATOS = True
    _corrigida(chamada, fx, dia(1, 23, 0))
    assert _na_pagina(na_gestao, chamada, timezone.now()) == (
        "nenhum: o prazo é menor que dois dias."
    )


def test_a_pagina_nao_promete_lembrete_de_edital_cancelado_nem_de_balcao(
    chamada, na_gestao, correio, fx
):
    _edital_cancelado(chamada, fx)
    assert _na_pagina(na_gestao, chamada, timezone.now()) == "nenhum: Edital cancelado."


def test_a_convocacao_diz_quantas_pessoas_o_sistema_vai_lembrar(chamada, na_gestao, correio):
    endereco = reverse("interface:convocacao", args=[chamada.edital.id, MARCO])
    frase = f"Lembrete automático por e-mail em {HORA:%d/%m/%Y} às 09:00: hoje, 1 pessoa receberia."
    assert frase in na_gestao.get(endereco).content.decode()

    enviar(chamada, *OS_QUATRO)

    assert "Lembrete automático" not in na_gestao.get(endereco).content.decode()


def test_o_historico_nomeia_o_lembrete_e_diz_que_e_do_sistema(chamada, na_gestao, correio):
    rodar()
    lista = na_gestao.get(reverse("interface:avisos-do-edital", args=[chamada.edital.id]))
    detalhe = na_gestao.get(reverse("interface:aviso", args=[do_lembrete().get().id]))

    assert "Lembrete da convocação" in lista.content.decode()
    corpo = detalhe.content.decode()
    assert "gerado pelo sistema" in corpo and "sistema:despacho" not in corpo
    assert "/reenviar" not in corpo
