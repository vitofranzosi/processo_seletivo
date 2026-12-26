"""A sequência de convocação publicada no Edital (184, incremento B): o formulário, a conferência
de publicação e a frase do documento — puros, sem banco."""

from processo_seletivo.editais.domain.validation import ATO_DE_PUBLICACAO, _sequencia_de_convocacao
from processo_seletivo.interface import forms
from processo_seletivo.publicacoes.infrastructure.pdf import frase_da_sequencia_de_convocacao

PCD, PPI, AC = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222", "a"
MODALIDADES = [
    {"id": PCD, "code": "PCD", "name": "Pessoas com deficiência"},
    {"id": PPI, "code": "PPI", "name": "Pretos, pardos e indígenas"},
]


def perfil(sequencia, *, reserva="UNLIMITED", linhas=(PCD, PPI), vagas=0):
    return {
        "code": "TUT",
        "reserveType": reserva,
        "immediateVacancies": vagas,
        "competitionModalities": MODALIDADES,
        "vacancyTable": [{"modalityId": None, "immediateVacancies": vagas}]
        + [{"modalityId": m, "immediateVacancies": 0} for m in linhas],
        "convocationSequence": sequencia,
    }


def codigos(perfil_):
    return {a.code for a in _sequencia_de_convocacao(perfil_, base="/p", ato=ATO_DE_PUBLICACAO)}


class TestOFormulario:
    def test_codigos_viram_identidades_e_ampla_vira_linha_geral(self):
        lida = forms.sequencia_do_formulario(
            "1ª AC\n2ª PCD\nAMPLA\nppi", "RESTART", MODALIDADES, ""
        )

        assert lida == {"positions": [None, PCD, None, PPI], "endRule": "RESTART"}

    def test_codigo_desconhecido_viaja_para_a_publicacao_recusar(self):
        lida = forms.sequencia_do_formulario("AC\nPPIQ (INDÍGENAS)", "END", MODALIDADES, "")

        assert lida["positions"][1] == "PPIQ (INDÍGENAS)"

    def test_vazio_e_nenhuma_sequencia(self):
        assert forms.sequencia_do_formulario("", "", MODALIDADES, "") is None

    def test_volta_em_codigos_para_o_cartao(self):
        texto = forms.texto_da_sequencia({"positions": [None, PCD], "endRule": "END"}, MODALIDADES)

        assert texto == "AMPLA\nPCD"


class TestAConferenciaDePublicacao:
    def test_sequencia_bem_formada_publica(self):
        assert codigos(perfil({"positions": [None, PCD, PPI], "endRule": "RESTART"})) == set()

    def test_posicao_fora_do_quadro_e_impeditiva(self):
        achados = codigos(perfil({"positions": [None, "PPIQ"], "endRule": "END"}))

        assert "convocation_sequence_position_outside_table" in achados

    def test_sem_regra_de_fim_e_impeditiva(self):
        achados = codigos(perfil({"positions": [None], "endRule": None}))

        assert "convocation_sequence_end_rule_required" in achados

    def test_sem_reserva_e_impeditiva(self):
        achados = codigos(perfil({"positions": [None], "endRule": "END"}, reserva="NONE"))

        assert "convocation_sequence_without_modalities" in achados

    def test_reserva_com_vagas_sem_sequencia_e_advertida(self):
        assert codigos(perfil(None, vagas=2)) == {"convocation_sequence_absent"}


def test_o_documento_escreve_a_sequencia_por_extenso():
    frase = frase_da_sequencia_de_convocacao(
        perfil({"positions": [None, PCD, PPI], "endRule": "RESTART"})
    )

    assert "1ª, ampla concorrência; 2ª, Pessoas com deficiência" in frase
    assert "depois da 3ª, a sequência recomeça da 1ª" in frase


def test_na_retificacao_a_posicao_fora_do_quadro_tambem_impede():
    """Era advertência enquanto a sequência não se retificava: recusar travaria o quadro para
    sempre. Desde a `225` ela se corrige no mesmo ato (FR-8631)."""
    from processo_seletivo.editais.domain.validation import ATO_DE_RETIFICACAO, Severity

    achados = _sequencia_de_convocacao(
        perfil({"positions": [None, PCD], "endRule": "END"}, linhas=(PPI,)),
        base="/p",
        ato=ATO_DE_RETIFICACAO,
    )

    assert {a.code for a in achados} == {"convocation_sequence_position_outside_table"}
    assert {a.severity for a in achados} == {Severity.BLOCKING_ERROR}
