"""A renúncia à vaga pela pessoa convocada, e o que a comissão faz com ela (208, US2 e US3).

**O que este arquivo protege acima de tudo**: a confirmação da pessoa não move vaga nenhuma, o
registro da comissão libera a vaga sem promover ninguém, e nenhum dos dois toca em quem não
renunciou.
"""

import pytest
from django.db import DatabaseError, connection, transaction

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import renuncia as dominio
from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RenunciaAVaga,
)
from processo_seletivo.divulgacao.models import PublicacaoResultado
from processo_seletivo.identidade.application import confirmacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.ocupacao.application.efeitos import efeitos_do_recorte
from processo_seletivo.ocupacao.domain.nomes import ALCANCE_PERFIL
from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.bolsista import RECORTES, apurar
from tests.fixtures.duas_listas import antes_da_223, montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.fixtures.renuncia import (
    assinatura_de,
    identidade_de,
    registrar_a_renuncia,
    renuncia_de,
    renunciar,
    tornar_sem_efeito,
)
from tests.fixtures.sorteio import LISTA_PPI, MARCO

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    return montar_duas_listas(gestor, api_client, manager_headers, process_payload)


@pytest.fixture
def chamada(cenario):
    """A pessoa com chamada em aberto na ampla e na PPI."""
    cenario.publicar(*cenario.chamar_nas_duas())
    return cenario


def recusa_de(ato):
    with pytest.raises(DomainError) as recusa:
        ato()
    return recusa.value


def nada_gravado():
    return RenunciaAVaga.objects.count() == 0


class TestAConfirmacao:
    def test_grava_o_ato_com_as_convocacoes_alcancadas_e_nao_move_vaga(self, chamada):
        antes, desfechos = chamada.retrato(), DesfechoDaConvocacao.objects.count()

        renuncia = renuncia_de(chamada.pessoa)

        assert renuncia.protocolo.startswith("REN-")
        assert {a["lista"] for a in renuncia.alcancadas} == {None, str(LISTA_PPI)}
        assert {a["estado"] for a in renuncia.alcancadas} == {dominio.EM_ABERTO}
        assert "todas as listas desta inscrição" in renuncia.declaracao
        # A vaga só se libera no registro (FR-11232): nem ocupação, nem desfecho, nem situação.
        assert chamada.retrato() == antes
        assert DesfechoDaConvocacao.objects.count() == desfechos
        assert Inscricao.objects.get(pk=chamada.pessoa).status == Inscricao.Status.SUBMETIDA

    def test_a_trilha_diz_quem_e_o_que_sem_dado_pessoal(self, chamada):
        renuncia = renuncia_de(chamada.pessoa)

        evento = RegistroAuditoria.objects.get(operation=nucleo.RENUNCIAR)
        pessoa = identidade_de(chamada.pessoa)
        assert evento.actor_subject == renuncia.identity_subject
        assert renuncia.protocolo in evento.reason
        assert pessoa.nome not in evento.reason
        assert pessoa.cpf not in evento.reason

    @pytest.mark.parametrize(
        ("mudado", "recusa"),
        [
            ({"codigo": "000000"}, confirmacao.CODIGO_RECUSADO),
            ({"codigo": ""}, confirmacao.SEM_CODIGO),
            ({"ciente": False}, confirmacao.SEM_CIENCIA),
        ],
    )
    def test_sem_codigo_ou_sem_declaracao_nada_se_grava(self, chamada, mudado, recusa):
        desfecho = renunciar(chamada.pessoa, **mudado)

        assert desfecho.recusa == recusa
        assert nada_gravado()

    def test_outra_pessoa_nao_renuncia_por_ela(self, chamada):
        outra = identidade_de(chamada.titular)

        recusa = recusa_de(lambda: renunciar(chamada.pessoa, identidade=outra))

        assert recusa.status == 404
        assert nada_gravado()

    def test_o_duplo_clique_e_a_segunda_aba_devolvem_a_mesma(self, chamada):
        primeira = renuncia_de(chamada.pessoa)

        assert renuncia_de(chamada.pessoa) == primeira
        assert renuncia_de(chamada.pessoa, chave="outra-aba", codigo="x", assinatura="") == primeira
        assert RenunciaAVaga.objects.count() == 1

    def test_o_que_mudou_desde_a_leitura_pede_nova_leitura(self, cenario):
        """A pessoa leu uma convocação; quando confirma, são duas (FR-11226)."""
        cenario.vagar_a_ampla()
        cenario.publicar(
            cenario.chamar(None, cenario.pessoa, chave="so-a-ampla", justifica_precedencia=True)
        )
        lida = assinatura_de(cenario.pessoa)
        with antes_da_223():
            cenario.publicar(cenario.chamar(LISTA_PPI, cenario.pessoa, chave="depois-a-ppi"))

        recusa = recusa_de(lambda: renunciar(cenario.pessoa, assinatura=lida))

        assert recusa.code == nomes.RENUNCIA_SITUACAO_MUDOU
        assert "Nada foi registrado" in recusa.detail
        assert nada_gravado()

    def test_quem_nao_foi_convocada_nao_tem_a_que_renunciar(self, cenario):
        recusa = recusa_de(lambda: renunciar(cenario.pessoa))

        assert recusa.code == nomes.RENUNCIA_NAO_ADMITIDA
        assert nada_gravado()

    def test_a_chamada_ainda_nao_publicada_nao_se_anuncia_pela_renuncia(self, cenario):
        """A convocação por publicação não existe para a pessoa antes de publicada (125)."""
        cenario.chamar_nas_duas()

        recusa = recusa_de(lambda: renunciar(cenario.pessoa))

        assert recusa.code == nomes.RENUNCIA_NAO_ADMITIDA

    def test_a_que_ela_ainda_nao_ve_tambem_se_encerra_no_registro(self, cenario, gestor):
        """Publicada a da ampla e não a da PPI: a declaração é "todas as listas" (FR-11200)."""
        na_ampla, _na_ppi = cenario.chamar_nas_duas()
        cenario.publicar(na_ampla)

        renuncia = renuncia_de(cenario.pessoa)
        registrar_a_renuncia(gestor, renuncia)

        assert [a["lista"] for a in renuncia.alcancadas] == [None]
        assert DesfechoDaConvocacao.objects.filter(renuncia=renuncia).count() == 2

    def test_com_a_chave_desligada_nada_se_confirma(self, chamada, settings):
        settings.RENUNCIA_A_VAGA = False

        recusa = recusa_de(lambda: renunciar(chamada.pessoa))

        assert recusa.code == nomes.RENUNCIA_NAO_ADMITIDA
        assert nada_gravado()

    def test_com_o_processo_encerrado_nada_se_confirma(self, chamada):
        encerrar_o_processo(chamada.edital)

        recusa_de(lambda: renunciar(chamada.pessoa))

        assert nada_gravado()

    def test_a_linha_nao_se_altera_nem_se_exclui(self, chamada):
        renuncia = renuncia_de(chamada.pessoa)

        with pytest.raises(Exception, match="."):
            renuncia.delete()
        if connection.vendor == "postgresql":
            with pytest.raises(DatabaseError), transaction.atomic():
                RenunciaAVaga.objects.filter(pk=renuncia.pk).update(declaracao="outra")


class TestEnquantoEspera:
    def test_nenhum_outro_ato_corre_por_cima_dela(self, cenario):
        """Nem desfecho por outra via, nem convocação nova da mesma pessoa (FR-11234)."""
        cenario.vagar_a_ampla()
        na_ampla = cenario.chamar(
            None, cenario.pessoa, chave="208-na-ampla", justifica_precedencia=True
        )
        cenario.publicar(na_ampla)
        renuncia_de(cenario.pessoa)

        for ato in (
            lambda: cenario.desfechar(na_ampla["id"], nomes.ACEITE, chave="x1"),
            lambda: cenario.desfechar(na_ampla["id"], nomes.DESISTENCIA_EXPRESSA, chave="x2"),
            lambda: cenario.chamar(LISTA_PPI, cenario.pessoa, chave="x3"),
        ):
            assert recusa_de(ato).code == nomes.RENUNCIA_AGUARDANDO_REGISTRO

    def test_a_espera_nao_impede_o_ato_sobre_outra_pessoa(self, chamada):
        renuncia_de(chamada.pessoa)
        outra = next(i for i in chamada.fila(LISTA_PPI) if i != chamada.pessoa)

        # Quem impede é a vaga, que ela ainda ocupa, e nunca a renúncia de outra pessoa.
        try:
            chamada.chamar(LISTA_PPI, outra, chave="outra", justifica_precedencia=True)
        except DomainError as recusa:
            assert recusa.code != nomes.RENUNCIA_AGUARDANDO_REGISTRO


class TestORegistro:
    def test_encerra_todas_as_chamadas_e_cita_a_renuncia(self, chamada, gestor):
        renuncia = renuncia_de(chamada.pessoa)

        resposta = registrar_a_renuncia(gestor, renuncia, complemento="Conferido na secretaria.")

        desfechos = list(DesfechoDaConvocacao.objects.filter(renuncia=renuncia))
        assert len(desfechos) == 2
        assert resposta["renuncia"] == renuncia.protocolo
        for desfecho in desfechos:
            assert desfecho.especie == nomes.DESISTENCIA_EXPRESSA
            assert renuncia.protocolo in desfecho.fundamento
            assert desfecho.fundamento.endswith("Conferido na secretaria.")

    def test_libera_a_vaga_sem_promover_ninguem_nem_tirar_vaga_de_terceiros(self, chamada, gestor):
        """O pedido do produto: nem promoção silenciosa, nem vaga retirada de quem não renunciou."""
        antes = chamada.retrato()
        convocadas = Convocacao.objects.count()

        registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))

        for lista in RECORTES:
            assert chamada.ocupando(lista) == antes[lista] - {chamada.pessoa}, lista
        assert Convocacao.objects.count() == convocadas

    def test_ela_sai_das_tres_listas_e_continua_fora_na_apuracao_seguinte(self, chamada, gestor):
        registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))

        for indice, lista in enumerate(RECORTES):
            apurar(chamada.certame, gestor, lista, chave=f"seguinte-{indice}", motivo="Renúncia.")
            assert chamada.pessoa not in chamada.ocupando(lista)
            assert chamada.pessoa not in chamada.fila(lista)

    def test_a_proxima_e_convocada_por_outro_ato(self, chamada, gestor):
        registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))
        apurar(chamada.certame, gestor, LISTA_PPI, chave="depois-da-renuncia", motivo="Renúncia.")
        proxima = chamada.fila(LISTA_PPI)[0]
        assert proxima not in chamada.ocupando(LISTA_PPI)

        ato = chamada.chamar(LISTA_PPI, proxima, chave="proxima", justifica_precedencia=True)

        assert Convocacao.objects.get(pk=ato["id"]).inscricao_id is not None

    def test_o_mesmo_pedido_repetido_nao_registra_de_novo(self, chamada, gestor):
        renuncia = renuncia_de(chamada.pessoa)
        registrar_a_renuncia(gestor, renuncia)
        quantos = DesfechoDaConvocacao.objects.count()

        registrar_a_renuncia(gestor, renuncia)
        recusa = recusa_de(lambda: registrar_a_renuncia(gestor, renuncia, chave="outra"))

        assert recusa.code == nomes.RENUNCIA_JA_REGISTRADA
        assert DesfechoDaConvocacao.objects.count() == quantos

    def test_registra_mesmo_com_a_chave_desligada_e_com_o_mesmo_alcance(
        self, chamada, gestor, settings
    ):
        """A pessoa declarou "todas as listas"; desligar a chave não encolhe a palavra dela."""
        renuncia = renuncia_de(chamada.pessoa)
        settings.RENUNCIA_A_VAGA = False

        registrar_a_renuncia(gestor, renuncia)

        gravados = DesfechoDaConvocacao.objects.filter(renuncia=renuncia)
        assert {d.efeito.alcance for d in gravados} == {ALCANCE_PERFIL}
        for lista in RECORTES:
            assert chamada.pessoa not in chamada.ocupando(lista)

    def test_nenhuma_publicacao_muda(self, chamada, gestor):
        """O que foi publicado continua publicado, byte a byte (FR-11273)."""

        def atos():
            return (
                list(PublicacaoResultado.objects.order_by("id").values()),
                list(Publicacao.objects.order_by("id").values()),
            )

        antes = atos()

        registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))

        assert atos() == antes

    def test_as_apuracoes_anteriores_continuam_como_foram_gravadas(self, chamada, gestor):
        antes = list(ApuracaoDeOcupacao.objects.order_by("id").values())

        registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))

        das_antigas = ApuracaoDeOcupacao.objects.filter(pk__in=[a["id"] for a in antes])
        assert list(das_antigas.order_by("id").values()) == antes


class TestSemEfeito:
    def test_a_convocacao_volta_como_estava(self, chamada, gestor):
        antes = chamada.retrato()
        renuncia = renuncia_de(chamada.pessoa)

        tornar_sem_efeito(gestor, renuncia)

        assert nucleo.valida(chamada.pessoa) is None
        assert chamada.retrato() == antes
        ato = Convocacao.objects.filter(inscricao_id=chamada.pessoa, lista_id=LISTA_PPI).get()
        chamada.desfechar(ato.id, nomes.ACEITE, chave="aceita-depois")

    def test_depois_dela_a_pessoa_pode_renunciar_de_novo(self, chamada, gestor):
        primeira = renuncia_de(chamada.pessoa)
        tornar_sem_efeito(gestor, primeira)

        segunda = renuncia_de(chamada.pessoa, chave="segunda-renuncia")

        assert segunda.protocolo != primeira.protocolo
        assert nucleo.valida(chamada.pessoa) == segunda

    def test_registrada_nao_se_torna_sem_efeito_e_o_contrario_tambem_nao(self, chamada, gestor):
        """A vaga já se liberou, e outra pessoa pode ter sido chamada (FR-11255)."""
        renuncia = renuncia_de(chamada.pessoa)
        registrar_a_renuncia(gestor, renuncia)
        assert (
            recusa_de(lambda: tornar_sem_efeito(gestor, renuncia)).code
            == nomes.RENUNCIA_JA_REGISTRADA
        )

    def test_sem_efeito_nao_se_registra(self, chamada, gestor):
        renuncia = renuncia_de(chamada.pessoa)
        tornar_sem_efeito(gestor, renuncia)

        assert (
            recusa_de(lambda: registrar_a_renuncia(gestor, renuncia)).code
            == nomes.RENUNCIA_SEM_EFEITO
        )

    @pytest.mark.parametrize(
        ("mudado", "campo"), [({"hipotese": "QUALQUER"}, "hipotese"), ({"motivo": " "}, "motivo")]
    )
    def test_a_decisao_diz_a_hipotese_e_o_motivo(self, chamada, gestor, mudado, campo):
        renuncia = renuncia_de(chamada.pessoa)

        recusa = recusa_de(lambda: tornar_sem_efeito(gestor, renuncia, **mudado))

        assert recusa.status == 422
        assert nucleo.valida(chamada.pessoa) == renuncia


def test_a_renuncia_vale_so_nesta_inscricao(chamada, gestor):
    """As outras pessoas do mesmo curso continuam com os efeitos que tinham (FR-11207)."""

    def das_outras():
        return {
            lista: [
                efeito.pk
                for efeito in efeitos_do_recorte(
                    edital=chamada.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=lista
                )
                if str(efeito.inscricao_id) != chamada.pessoa
            ]
            for lista in RECORTES
        }

    antes = das_outras()

    registrar_a_renuncia(gestor, renuncia_de(chamada.pessoa))

    assert das_outras() == antes
