"""Conectar, usar, trocar a chave e mudar limites (252, FR-15611 a FR-15621)."""

from datetime import timedelta

import pytest
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.ia.application import conferencia, configuracao, servico
from processo_seletivo.ia.domain import falhas, nomes
from processo_seletivo.ia.infrastructure import cofre
from processo_seletivo.ia.models import (
    ChaveDoServico,
    ConferenciaDoServico,
    ConfiguracaoDoServico,
)
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.ia_configurada import conferir, configurar
from tests.fixtures.servico_de_ia import CHAVE

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.usefixtures("cofre_do_caso"),
]
OUTRA = "sk-OUTRA-CHAVE-FICTICIA-252"


def _vivas():
    return ChaveDoServico.objects.filter(apagada_em__isnull=True)


def test_nada_configurado_nada_vigente():
    assert servico.vigente() is None


def test_o_percurso_grava_a_configuracao_a_trilha_e_nenhuma_chave_em_claro(litellm, ator):
    nova = configurar(ator, litellm)
    vigente = servico.vigente()
    assert vigente.configuracao == nova
    assert (nova.modelo, nova.contexto, nova.espera, nova.simultaneas) == (
        "conversa-27b",
        32768,
        90,
        2,
    )
    assert servico.abrir_chave(nova.chave) == CHAVE

    operacoes = list(
        RegistroAuditoria.objects.order_by("occurred_at").values_list("operation", flat=True)
    )
    assert operacoes == [nomes.OPERACAO_CONECTAR, nomes.OPERACAO_CONFIGURAR]
    # A chave não está em claro em coluna nenhuma do banco.
    with connection.cursor() as cursor:
        for tabela in (
            "ia_chavedoservico",
            "ia_configuracaodoservico",
            "ia_conferenciadoservico",
            "ia_estadodoservico",
            RegistroAuditoria._meta.db_table,
        ):
            cursor.execute(f"SELECT * FROM {tabela}")
            assert CHAVE not in str(cursor.fetchall())


def test_a_que_esta_em_uso_continua_ate_a_nova_ser_aprovada_e_confirmada(litellm, ator):
    em_uso = configurar(ator, litellm)
    litellm.modelos["conversa-8b"] = {"mode": "chat", "max_input_tokens": 32768, "id": "inst-8"}
    litellm.corta_em = 16_000
    assert conferir(ator, litellm, modelo="conversa-8b").estado == nomes.REPROVADA
    assert servico.ultima() == em_uso
    # A chave da tentativa e a que está em uso estão as duas guardadas; desistir apaga só a primeira.  # noqa: E501
    assert _vivas().count() == 2
    configuracao.abandonar(ator)
    assert list(_vivas()) == [em_uso.chave]
    assert servico.abrir_chave(servico.ultima().chave) == CHAVE


def test_so_a_conferencia_aprovada_e_recente_passa_a_valer(litellm, ator):
    conferida = conferir(ator, litellm)
    ConferenciaDoServico.objects.filter(pk=conferida.pk).update(estado=nomes.REPROVADA)
    with pytest.raises(DomainError):
        configuracao.usar(ator, conferencia_id=conferida.id, motivo="x")
    ConferenciaDoServico.objects.filter(pk=conferida.pk).update(
        estado=nomes.APROVADA, concluida_em=timezone.now() - timedelta(hours=25)
    )
    with pytest.raises(DomainError):
        configuracao.usar(ator, conferencia_id=conferida.id, motivo="x")
    assert servico.ultima() is None


def test_sem_motivo_nada_se_grava(litellm, ator):
    conferida = conferir(ator, litellm)
    with pytest.raises(DomainError) as recusa:
        configuracao.usar(ator, conferencia_id=conferida.id, motivo="  ")
    assert recusa.value.code == nomes.MOTIVO_OBRIGATORIO
    assert not ConfiguracaoDoServico.objects.exists()


@pytest.mark.parametrize(
    ("endereco", "chave", "codigo"),
    [
        ("https://ia.exemplo.com", CHAVE, nomes.DESTINO_RECUSADO),
        ("http://ia.ifes.edu.br", CHAVE, nomes.DESTINO_RECUSADO),
        (None, "", nomes.CHAVE_OBRIGATORIA),
        (None, "com espaço", nomes.CHAVE_OBRIGATORIA),
        (None, "quebra\r\nX-Outro: 1", nomes.CHAVE_OBRIGATORIA),
        (None, "sk-errada", nomes.SERVICO_RECUSOU),
    ],
)
def test_o_que_nao_passa_nao_guarda_nada(litellm, ator, endereco, chave, codigo):
    with pytest.raises(DomainError) as recusa:
        configuracao.conectar(ator, endereco=endereco or litellm.endereco, chave=chave)
    assert recusa.value.code == codigo
    if chave.strip():
        assert chave not in recusa.value.detail
    assert not ChaveDoServico.objects.exists()
    if codigo != nomes.SERVICO_RECUSOU:
        assert litellm.pedidos == []


def test_sem_a_chave_de_cifra_nada_se_cadastra(litellm, ator, settings):
    settings.IA_CHAVE_DE_CIFRA_ARQUIVO = ""
    with pytest.raises(DomainError) as recusa:
        configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    assert recusa.value.code == nomes.SEM_CHAVE_DE_CIFRA
    assert litellm.pedidos == []


def test_a_chave_nova_entra_e_a_anterior_some(litellm, ator):
    antiga = configurar(ator, litellm)
    litellm.chaves.add(OUTRA)
    nova = configuracao.trocar_a_chave(ator, chave=OUTRA, motivo="A anterior venceu")
    assert servico.abrir_chave(nova.chave) == OUTRA
    assert (nova.modelo, nova.contexto, nova.instalacoes) == (
        antiga.modelo,
        antiga.contexto,
        antiga.instalacoes,
    )
    antiga.chave.refresh_from_db()
    assert antiga.chave.cifrada == "" and antiga.chave.apagada_em is not None


@pytest.mark.parametrize("sem_o_modelo", [False, True])
def test_a_chave_nova_recusada_deixa_a_atual(litellm, ator, sem_o_modelo):
    em_uso = configurar(ator, litellm)
    if sem_o_modelo:
        litellm.chaves.add(OUTRA)
        litellm.modelos = {"outro": {"mode": "chat", "id": "x"}}
    with pytest.raises(DomainError) as recusa:
        configuracao.trocar_a_chave(ator, chave=OUTRA, motivo="Teste")
    assert OUTRA not in recusa.value.detail
    assert servico.ultima() == em_uso
    assert servico.abrir_chave(em_uso.chave) == CHAVE


def test_trocar_a_chave_ou_o_limite_nao_tira_a_suspensao(litellm, ator):
    em_uso = configurar(ator, litellm)
    em_uso.estado.suspenso_em = timezone.now()
    em_uso.estado.save()
    configuracao.trocar_a_chave(ator, chave=CHAVE, motivo="Teste")
    configuracao.mudar_limites(ator, espera="60", simultaneas="1", motivo="Teste")
    assert servico.vigente().suspenso
    configurar(ator, litellm)
    assert not servico.vigente().suspenso
    # E a configuração nova guarda os limites que alguém escolheu.
    assert servico.ultima().espera == 60


@pytest.mark.parametrize(
    ("espera", "simultaneas"), [("9", "2"), ("111", "2"), ("90", "4"), ("", "2"), ("x", "1")]
)
def test_limite_fora_da_faixa_e_recusado(litellm, ator, espera, simultaneas):
    configurar(ator, litellm)
    with pytest.raises(DomainError) as recusa:
        configuracao.mudar_limites(ator, espera=espera, simultaneas=simultaneas, motivo="x")
    assert recusa.value.code == nomes.LIMITE_INVALIDO
    assert ConfiguracaoDoServico.objects.count() == 1


def test_a_chave_presa_a_um_endereco_nao_abre_para_outro(litellm, ator):
    em_uso = configurar(ator, litellm)
    ChaveDoServico.objects.filter(pk=em_uso.chave_id).update(endereco="https://outra.ifes.edu.br")
    em_uso.chave.refresh_from_db()
    with pytest.raises(falhas.FalhaDoServico) as recusa:
        servico.abrir_chave(em_uso.chave)
    assert recusa.value.codigo == falhas.CHAVE_ILEGIVEL


def test_a_chave_de_cifra_se_troca_por_uma_linha_a_mais(litellm, ator, cofre_do_caso):
    from cryptography.fernet import Fernet

    configurar(ator, litellm)
    antiga = cofre_do_caso.read_text()
    cofre_do_caso.chmod(0o600)
    cofre_do_caso.write_text(Fernet.generate_key().decode() + "\n" + antiga)
    assert servico.chave_legivel(servico.ultima())
    cofre_do_caso.write_text(Fernet.generate_key().decode())
    assert not servico.chave_legivel(servico.ultima())


def test_o_arquivo_nasce_so_do_dono_e_nunca_e_sobrescrito(cofre_do_caso):
    assert cofre_do_caso.stat().st_mode & 0o777 == 0o400
    antes = cofre_do_caso.read_bytes()
    assert cofre.criar_arquivo() is False
    assert cofre_do_caso.read_bytes() == antes


def test_a_escrita_que_falha_nao_deixa_arquivo_e_a_proxima_cria(settings, tmp_path, monkeypatch):
    destino_ = tmp_path / "novo" / "ia.chave"
    settings.IA_CHAVE_DE_CIFRA_ARQUIVO = str(destino_)

    def disco_cheio(*args):
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as cheio:
        cheio.setattr(cofre.os, "fchmod", disco_cheio)
        with pytest.raises(OSError, match="space"):
            cofre.criar_arquivo()
    assert list(destino_.parent.iterdir()) == []
    assert cofre.criar_arquivo() is True
    assert cofre.disponivel()
    assert [item.name for item in destino_.parent.iterdir()] == ["ia.chave"]


@pytest.mark.parametrize("trocar", [False, True])
def test_a_chave_de_cifra_que_some_no_meio_e_recusa_e_nao_mostra_a_chave(
    litellm, ator, rf, settings, monkeypatch, trocar
):
    """O relatório de erro mostra as variáveis de cada função: nenhuma pode ser a chave em claro."""
    import sys

    from django.views.debug import ExceptionReporter

    if trocar:
        configurar(ator, litellm)
    litellm.chaves.add(OUTRA)
    listar = configuracao._listar

    def e_some(*args):
        ofertas = listar(*args)
        settings.IA_CHAVE_DE_CIFRA_ARQUIVO = ""
        return ofertas

    monkeypatch.setattr(configuracao, "_listar", e_some)
    with pytest.raises(DomainError) as recusa:
        if trocar:
            configuracao.trocar_a_chave(ator, chave=OUTRA, motivo="x")
        else:
            configuracao.conectar(ator, endereco=litellm.endereco, chave=OUTRA)
    assert recusa.value.code == nomes.SEM_CHAVE_DE_CIFRA

    settings.DEBUG = True
    try:
        cofre.cifrar(OUTRA, origem="https://ia.ifes.edu.br")
    except cofre.SemChaveDeCifra:
        quadros = ExceptionReporter(rf.get("/"), *sys.exc_info()).get_traceback_frames()
    # O quadro do próprio teste tem a constante; interessam os do cofre.
    vistas = [quadro["vars"] for quadro in quadros if quadro["function"] == "cifrar"]
    assert vistas and vistas[0]
    assert OUTRA not in str(vistas)


def test_a_conferencia_de_antes_nao_tira_a_suspensao(litellm, ator):
    """Só uma conferência nova retoma (FR-15634): a de antes provou o modelo que já não responde."""
    antiga = conferir(ator, litellm)
    configuracao.usar(ator, conferencia_id=antiga.id, motivo="primeira")
    estado = servico.ultima().estado
    estado.suspenso_em = timezone.now()
    estado.save()
    with pytest.raises(DomainError) as recusa:
        configuracao.usar(ator, conferencia_id=antiga.id, motivo="de novo")
    assert recusa.value.code == nomes.CONFERENCIA_NAO_APROVADA
    assert servico.vigente().suspenso
    nova = conferir(ator, litellm, chave=servico.ultima().chave)
    configuracao.usar(ator, conferencia_id=nova.id, motivo="conferida")
    assert not servico.vigente().suspenso


def test_a_configuracao_nao_se_altera_nem_se_apaga(litellm, ator):
    if connection.vendor != "postgresql":
        pytest.skip("o gatilho é do PostgreSQL")
    nova = configurar(ator, litellm)
    for ato in (
        lambda: ConfiguracaoDoServico.objects.filter(pk=nova.pk).update(modelo="outro"),
        lambda: ConfiguracaoDoServico.objects.filter(pk=nova.pk)._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError, match="append-only"), transaction.atomic():
            ato()


def test_quem_nao_administra_nao_faz_nada(litellm):
    from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL

    de_unidade = Actor("pessoa-x", "cefor", frozenset({"ia:administrar"}))
    sem = Actor("pessoa-x", ESCOPO_INSTITUCIONAL, frozenset({"assistente:habilitar"}))
    da_demonstracao = Actor("joana", ESCOPO_INSTITUCIONAL, frozenset({"ia:administrar"}))
    atos = (
        lambda a: configuracao.conectar(a, endereco=litellm.endereco, chave=CHAVE),
        lambda a: configuracao.trocar_a_chave(a, chave=CHAVE, motivo="x"),
        lambda a: configuracao.mudar_limites(a, espera=60, simultaneas=1, motivo="x"),
        lambda a: configuracao.abandonar(a),
        lambda a: configuracao.usar(a, conferencia_id=None, motivo="x"),
        lambda a: conferencia.avancar(a, None),
        lambda a: conferencia.ler(a, None),
    )
    for ator_ in (de_unidade, sem, da_demonstracao, None):
        for ato in atos:
            with pytest.raises(DomainError) as recusa:
                ato(ator_)
            assert recusa.value.status == 403
    assert litellm.pedidos == []


def test_a_limpeza_apaga_as_conferencias_velhas_e_a_chave_esquecida(litellm, ator):
    em_uso = configurar(ator, litellm)
    esquecida = configuracao.conectar(ator, endereco=litellm.endereco, chave=CHAVE)
    agora = timezone.now()
    assert configuracao.limpar(agora) == 0
    assert _vivas().count() == 2
    assert configuracao.limpar(agora + timedelta(days=91)) == 1
    assert list(_vivas()) == [em_uso.chave]
    esquecida.refresh_from_db()
    assert esquecida.cifrada == ""
