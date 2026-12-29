"""O Edital com CPF coincidente sem decisão não derruba o relatório (099, FR-2531; 100, FR-2569).

Saber se a apuração ainda vale recalcula a ordem, e o cálculo recusa enquanto a comissão não decide
o caso (182). A recusa é das operações: lida pelo relatório, ela vira a espera dita no lugar do
número. Em 29/12/2026, dois Editais da homologação impediam o consolidado dos 51.
"""

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.coincidencias.application.divergencias import CADEIA_SEM_SUCESSOR
from processo_seletivo.coincidencias.application.participacao import CASO_PENDENTE, PERIODO_ABERTO
from processo_seletivo.coincidencias.models import CasoDeCpfCoincidente
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import encerramento
from processo_seletivo.interface import relatorio_do_edital as rel
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.relatorio import REFERENCIA, montar_cenario
from tests.integration.relatorio.conftest import ler as ler_do_edital
from tests.integration.relatorio_consolidado.conftest import conjunto, ler, texto_do_documento

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

ESPERA = "aguarda decisão sobre CPF coincidente"
PENDENCIA = "apuração das vagas aguardando decisão sobre CPF coincidente"
DE_2026 = "criterio=numero&ano=2026"


def _abrir_caso(edital):
    """Um caso sem decisão no Perfil apurado: duas inscrições enviadas com o mesmo CPF.

    Duas que estão na ordem: a porta só olha quem o cálculo alcança, e o caso entre eliminadas não
    a fecharia.
    """
    apuracao = ApuracaoDeOcupacao.objects.filter(edital=edital, lista_id=None).first()
    perfil = apuracao.perfil_id
    na_ordem = apuracao.ato.posicoes.filter(posicao__isnull=False).order_by("posicao")
    a, b = [posicao.inscricao for posicao in na_ordem.select_related("inscricao")[:2]]
    # A inscrição enviada é imutável por gatilho; o cenário só a tem com CPF distinto.
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL session_replication_role = replica")
        cursor.execute(
            f"UPDATE {Inscricao._meta.db_table} SET cpf_normalizado = %s WHERE id = %s",
            [a.cpf_normalizado, b.id],
        )
        cursor.execute("SET LOCAL session_replication_role = origin")
    agora = timezone.now()
    CasoDeCpfCoincidente.objects.create(
        edital=edital, cpf_normalizado=a.cpf_normalizado, detectado_em=agora, alterado_em=agora
    )
    return str(perfil)


def _recusar(monkeypatch, codigo, numero=None):
    """A leitura dos recortes recusa com `codigo`, em todo Edital ou só no de `numero`."""
    original = rel.recortes_do_marco

    def recortes(**kwargs):
        if numero is None or kwargs["edital"].number == numero:
            raise DomainError(codigo, "A operação foi recusada.", 409)
        return original(**kwargs)

    monkeypatch.setattr(rel, "recortes_do_marco", recortes)


def _perfil(fatos, perfil_id):
    return next(p for p in fatos.perfis if p.id == perfil_id)


def test_o_consolidado_sai_com_todos_e_diz_qual_edital_espera(tres_editais):
    antes = ler(conjunto(DE_2026))
    edital = tres_editais["61"].edital
    _abrir_caso(edital)

    c = ler(conjunto(DE_2026))

    assert c.editais == antes.editais == 3
    assert c.inscricoes.valor == antes.inscricoes.valor
    assert (PENDENCIA, 1, 1) in c.pendencias_por_tipo
    esperam = [p.edital.number for p in c.providencias_por_edital if PENDENCIA in _itens(p)]
    assert esperam == ["61"]
    # A vaga muda de linha, e não some nem vira "ainda não apurada".
    assert c.vagas_sem_conferencia > 0
    assert c.vagas_apuradas + c.vagas_sem_conferencia == antes.vagas_apuradas
    assert c.vagas_nao_apuradas == antes.vagas_nao_apuradas
    assert c.vagas_desatualizadas == 0
    texto = texto_do_documento(c)
    assert "Com apuração à espera de conferência" in texto
    assert PENDENCIA in texto


def _itens(providencia):
    from processo_seletivo.interface.relatorio_consolidado import texto_do_item

    return [texto_do_item(tipo, n) for tipo, n in providencia.itens]


def test_sem_espera_o_consolidado_nao_ganha_linha(tres_editais):
    c = ler(conjunto(DE_2026))
    assert c.vagas_sem_conferencia == 0
    assert "à espera de conferência" not in texto_do_documento(c)


def test_o_relatorio_do_edital_diz_a_espera_no_lugar_do_numero(tres_editais):
    cenario = tres_editais["62"]
    perfil_id = _abrir_caso(cenario.edital)

    with rel.leitura_consistente():
        fatos = rel.fatos_do_edital(cenario.edital, agora=REFERENCIA)

    linha = _perfil(fatos, perfil_id)
    assert linha.habilitadas_nas_vagas.ausencia.motivo == ESPERA
    assert linha.situacao_das_vagas == f"Vagas: {ESPERA}"
    # Encerrado com a decisão por tomar não é relatório de encerramento (FR-2523).
    assert fatos.especie == rel.ACOMPANHAMENTO
    relatorio = ler_do_edital(cenario)
    assert _das_vagas(relatorio).numero.ausencia.motivo == ESPERA


def test_so_com_a_apuracao_em_espera_o_consolidado_nao_diz_que_nada_foi_apurado(tres_editais):
    edital = tres_editais["61"].edital
    _abrir_caso(edital)
    c = ler(conjunto(f"criterio=manual&edital={edital.pk}"))
    assert c.vagas_apuradas == 0
    assert _das_vagas(c).numero.ausencia.motivo == "apuração à espera de conferência"


def _das_vagas(relatorio):
    return next(
        i
        for i in relatorio.indicadores
        if i.rotulo == "vagas com inscrição classificada e habilitada"
    )


def test_a_vaga_em_espera_nao_se_le_como_vaga_vazia(tres_editais, monkeypatch):
    """Um Perfil apurado e outro à espera: "2 de 4" leva a ressalva das outras duas."""
    cenario = montar_cenario(final="sem-pendencia", numero="64", vagas_tec=2)
    original = rel._ocupacao
    monkeypatch.setattr(
        rel,
        "_ocupacao",
        lambda edital, perfil: (
            (0, False, False, CASO_PENDENTE)
            if str(perfil["id"]) == cenario.TEC
            else original(edital, perfil)
        ),
    )
    relatorio = ler_do_edital(cenario)
    ressalva = "2 vagas ainda sem apuração conferida"
    assert _das_vagas(relatorio).numero.valor == 2
    assert ressalva in _das_vagas(relatorio).base
    assert any("2 das 4 vagas" in f and ressalva in f for f in relatorio.frases)


def test_a_confirmacao_de_encerrar_adverte_com_a_frase_do_relatorio(tres_editais):
    edital = tres_editais["61"].edital
    _abrir_caso(edital)
    mensagens = [i.mensagem.lower() for i in encerramento._providencias_da_099(edital, REFERENCIA)]
    assert f"{PENDENCIA}.".lower() in mensagens


def test_decidido_o_caso_o_ato_sem_sucessor_e_apuracao_desatualizada(tres_editais, monkeypatch):
    _recusar(monkeypatch, CADEIA_SEM_SUCESSOR)
    c = ler(conjunto(DE_2026))
    assert c.vagas_desatualizadas > 0 and c.vagas_sem_conferencia == 0
    assert "apuração das vagas desatualizada" in {r for r, _, _ in c.pendencias_por_tipo}


def test_o_periodo_aberto_e_espera_e_nao_providencia(tres_editais, monkeypatch):
    _recusar(monkeypatch, PERIODO_ABERTO)
    c = ler(conjunto(DE_2026))
    assert c.vagas_sem_conferencia > 0
    assert not {r for r, _, _ in c.pendencias_por_tipo if r.startswith("apuraç")}


def test_a_recusa_que_restar_diz_de_qual_edital_e(tres_editais, monkeypatch):
    """Recusa que não é espera continua subindo, agora com o número (o defeito relatado)."""
    _recusar(monkeypatch, "resultado_sem_norma", numero="62")
    with pytest.raises(DomainError) as erro:
        ler(conjunto(DE_2026))
    assert erro.value.code == "resultado_sem_norma"
    assert erro.value.status == 409
    assert erro.value.detail == "Edital 62/2026: A operação foi recusada."
