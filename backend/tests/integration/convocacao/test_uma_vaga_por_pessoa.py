"""Uma vaga por pessoa no curso: a segunda chamada e o segundo aceite são recusados (223).

O cenário é o de `duas_listas`: `pessoa` é a titular da PPI e também está na fila da ampla, onde a
desistência da titular abriu uma vaga.
"""

import threading

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.convocacao.application import convocar, fluxo, noutra_lista
from processo_seletivo.convocacao.domain import alcance, nomes
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.duas_listas import antes_da_223, montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.sorteio import LISTA_PCD, LISTA_PPI, MARCO

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

AMPLA = None


@pytest.fixture
def curso(gestor, api_client, manager_headers, process_payload):
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.vagar_a_ampla()
    return montado


def chamar(curso, lista, pessoa=None, *, chave=None, **extra):
    extra.setdefault("justifica_precedencia", True)
    return curso.chamar(lista, pessoa or curso.pessoa, chave=chave or f"223-{lista}", **extra)


def aceitar(curso, ato, *, chave):
    return curso.desfechar(ato["id"], nomes.ACEITE, chave=chave)


def recusa(funcao, *args, **kwargs):
    with pytest.raises(DomainError) as erro:
        funcao(*args, **kwargs)
    return erro.value


def seguinte(curso, lista):
    """A primeira da fila que não é `pessoa`."""
    return next(i for i in curso.fila(lista) if i != curso.pessoa)


def par_legado(curso):
    """As duas chamadas em aberto, como o acervo de antes da regra."""
    na_ppi = chamar(curso, LISTA_PPI)
    with antes_da_223():
        na_ampla = chamar(curso, AMPLA)
    return na_ppi, na_ampla


def listas_ocupadas(curso):
    return [lista for lista in (AMPLA, LISTA_PPI) if curso.pessoa in curso.ocupando(lista)]


class TestASegundaChamada:
    def test_aceita_na_reserva_nao_e_chamada_pela_ampla(self, curso):
        aceitar(curso, chamar(curso, LISTA_PPI), chave="223-aceite")
        antes = Convocacao.objects.count()

        negada = recusa(chamar, curso, AMPLA)

        assert negada.code == nomes.CHAMADA_EM_OUTRO_RECORTE
        assert "já tem aceite pela lista Pretos, pardos e indígenas (PPI), de " in negada.detail
        assert Convocacao.objects.count() == antes
        assert listas_ocupadas(curso) == [LISTA_PPI]

    @pytest.mark.parametrize(
        ("primeira", "segunda", "nome"),
        [(LISTA_PPI, AMPLA, "Pretos, pardos"), (AMPLA, LISTA_PPI, "Ampla concorrência, de ")],
    )
    def test_com_a_outra_em_aberto_tambem_nao(self, curso, primeira, segunda, nome):
        chamar(curso, primeira)

        negada = recusa(chamar, curso, segunda)

        assert negada.code == nomes.CHAMADA_EM_OUTRO_RECORTE
        assert f"convocação em aberto pela lista {nome}" in negada.detail
        assert "Registre antes o desfecho daquela convocação." in negada.detail

    def test_a_chamada_para_regularizar_tambem_e_recusada(self, curso):
        """A regularização inclui do mesmo jeito, e a recusa vem antes da pergunta pela posição."""
        chamar(curso, LISTA_PPI)

        negada = recusa(chamar, curso, AMPLA, especie=nomes.PARA_REGULARIZAR)

        assert negada.code == nomes.CHAMADA_EM_OUTRO_RECORTE

    def test_aceita_na_ampla_a_reserva_segue_para_a_proxima(self, curso):
        """A ordem que já funcionava: ocupando pela ampla, ela deixa de contar na reservada."""
        proxima = seguinte(curso, LISTA_PPI)
        aceitar(curso, chamar(curso, AMPLA), chave="223-aceite")

        assert recusa(chamar, curso, LISTA_PPI).code == nomes.CHAMADA_EM_OUTRO_RECORTE
        chamar(curso, LISTA_PPI, proxima, chave="223-proxima", justifica_precedencia=False)
        assert listas_ocupadas(curso) == [AMPLA]

    @pytest.mark.parametrize("especie", [nomes.INDEFERIMENTO, nomes.RECLASSIFICACAO])
    def test_encerrada_a_outra_ela_volta_a_ser_chamada(self, curso, especie):
        ato = chamar(curso, LISTA_PPI)
        curso.desfechar(ato["id"], especie, chave="223-fora")

        assert chamar(curso, AMPLA)["inscricao"] == curso.pessoa

    def test_o_aceite_sucedido_deixa_de_impedir(self, curso):
        ato = chamar(curso, LISTA_PPI)
        aceitar(curso, ato, chave="223-aceite")
        curso.desfechar(
            ato["id"], nomes.INDEFERIMENTO, chave="223-depois", motivo="Documento recusado depois."
        )

        assert chamar(curso, AMPLA)["inscricao"] == curso.pessoa

    def test_a_correcao_do_par_antigo_continua_possivel(self, curso):
        _, na_ampla = par_legado(curso)

        corrigida = chamar(curso, AMPLA, chave="223-corrige", motivo="O fundamento estava errado.")

        assert corrigida["sucede"] == na_ampla["id"]

    def test_a_conferencia_recusa_antes_do_botao(self, curso):
        aceitar(curso, chamar(curso, LISTA_PPI), chave="223-aceite")

        lida = fluxo.conferencia_da_chamada(
            edital=curso.edital,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            lista_id=AMPLA,
            inscricao_id=curso.pessoa,
            justifica_precedencia=True,
        )

        assert lida["recusa"]["codigo"] == nomes.CHAMADA_EM_OUTRO_RECORTE


class TestAFila:
    @pytest.fixture
    def aceita_na_ppi(self, curso):
        aceitar(curso, chamar(curso, LISTA_PPI), chave="223-aceite")
        return curso

    def test_ela_continua_na_fila_e_a_seguinte_pede_precedencia(self, aceita_na_ppi):
        """O sorteio pode pôr a pessoa no fim da ampla, e por isso quem vem depois dela é montado.

        A reclassificada fica no fim da fila, e as outras são indeferidas: sobram as duas. De
        quebra, prova que a impedida não prende a vez de quem foi reclassificado.
        """
        curso = aceita_na_ppi
        reclassificada, *outras = [i for i in curso.fila(AMPLA) if i != curso.pessoa]
        for n, (inscricao, especie) in enumerate(
            [(reclassificada, nomes.RECLASSIFICACAO), *((i, nomes.INDEFERIMENTO) for i in outras)]
        ):
            ato = chamar(curso, AMPLA, inscricao, chave=f"223-fila-{n}")
            curso.desfechar(ato["id"], especie, chave=f"223-sai-{n}")
        assert curso.fila(AMPLA) == [curso.pessoa, reclassificada]

        negada = recusa(
            chamar, curso, AMPLA, reclassificada, chave="223-sem", justifica_precedencia=False
        )

        assert negada.code == nomes.PRECEDENCIA_NA_ORDEM
        assert "À frente está quem não pode ser chamado por esta lista: " in negada.detail
        assert "com aceite pela lista Pretos, pardos e indígenas (PPI)" in negada.detail

        ato = chamar(curso, AMPLA, reclassificada, chave="223-com")
        trilha = RegistroAuditoria.objects.get(
            aggregate_id=ato["id"], operation="CONVOCACAO_CONVOCAR"
        )
        assert "Convocada à frente" in trilha.reason

    def test_a_reabilitada_impedida_nao_segura_a_fila(self, aceita_na_ppi):
        contexto = aceita_na_ppi.contexto(AMPLA)
        outra = next(i for i in contexto["fila"] if str(i) != aceita_na_ppi.pessoa)
        impedida = next(i for i in contexto["fila"] if str(i) == aceita_na_ppi.pessoa)

        convocar._recusar_reabilitado_a_frente(
            {**contexto, "reabilitados": {impedida}}, inscricao=outra
        )
        negada = recusa(
            convocar._recusar_reabilitado_a_frente,
            {**contexto, "reabilitados": {impedida}, "noutraLista": {}},
            inscricao=outra,
        )
        assert negada.code == nomes.REABILITADO_A_FRENTE

    def test_o_gesto_dos_titulares_para_nela(self, curso):
        chamar(curso, AMPLA)

        previa = fluxo.previa_dos_titulares(
            edital=curso.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
        )

        assert previa["pessoas"] == []
        assert str(previa["parada"]["id"]) == curso.pessoa
        assert previa["parada"]["motivo"] == alcance.PARADA_OUTRA_LISTA
        assert "convocação em aberto pela lista Ampla concorrência" in previa["parada"]["detalhe"]
        assert previa["impedimento"] is None


def test_o_gesto_alcanca_quem_vem_antes_e_para_na_impedida():
    """FR-12506, no domínio: a cauda não entra, ainda que seja titular."""
    lido = alcance.titulares_do_comeco_da_fila(
        ["a", "b", "c"], ocupando={"a", "b", "c"}, noutra_lista={"b": object()}
    )

    assert lido.pessoas == ("a",)
    assert (lido.parada, lido.motivo_da_parada) == ("b", alcance.PARADA_OUTRA_LISTA)


def test_a_leitura_faz_as_mesmas_consultas_com_uma_ou_varias_pessoas(curso):
    """SC-6102: o custo da tela não cresce com quem foi chamado pelas outras listas."""

    def consultas():
        with CaptureQueriesContext(connection) as lidas:
            achadas = noutra_lista.do_recorte(
                edital=curso.edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=AMPLA
            )
        return len(achadas), len(lidas)

    chamar(curso, LISTA_PPI)
    uma = consultas()
    [da_pcd] = curso.ocupando(LISTA_PCD)
    chamar(curso, LISTA_PCD, da_pcd)
    duas = consultas()

    assert (uma[0], duas[0]) == (1, 2)
    assert uma[1] == duas[1]


class TestOSegundoAceite:
    @pytest.mark.parametrize("primeiro", ["ppi", "ampla"])
    def test_do_par_antigo_so_um_aceite_se_registra(self, curso, primeiro):
        na_ppi, na_ampla = par_legado(curso)
        um, outro = (na_ppi, na_ampla) if primeiro == "ppi" else (na_ampla, na_ppi)
        aceitar(curso, um, chave="223-um")

        negada = recusa(aceitar, curso, outro, chave="223-outro")

        assert negada.code == nomes.ACEITE_EM_OUTRA_LISTA
        assert "enquanto aquele valer" in negada.detail
        assert listas_ocupadas(curso) == [LISTA_PPI if primeiro == "ppi" else AMPLA]

    def test_nem_sucedendo_outro_desfecho(self, curso):
        na_ppi, na_ampla = par_legado(curso)
        curso.desfechar(na_ampla["id"], nomes.INDEFERIMENTO, chave="223-indefere")
        aceitar(curso, na_ppi, chave="223-um")

        negada = recusa(
            curso.desfechar, na_ampla["id"], nomes.ACEITE, chave="223-volta", motivo="Revisto."
        )

        assert negada.code == nomes.ACEITE_EM_OUTRA_LISTA

    def test_os_outros_desfechos_continuam(self, curso):
        na_ppi, na_ampla = par_legado(curso)
        aceitar(curso, na_ppi, chave="223-um")

        curso.desfechar(na_ampla["id"], nomes.INDEFERIMENTO, chave="223-indefere")

        assert listas_ocupadas(curso) == [LISTA_PPI]


@pytest.mark.django_db(transaction=True)
class TestAoMesmoTempo:
    """SC-6100: a trava é a do Processo, e o segundo ato já lê o primeiro."""

    def _juntos(self, *atos):
        barreira, saidas = threading.Barrier(len(atos)), []

        def praticar(ato):
            try:
                barreira.wait(timeout=10)
                ato()
                saidas.append("gravado")
            except DomainError as negada:
                saidas.append(negada.code)
            finally:
                connection.close()

        linhas = [threading.Thread(target=praticar, args=(ato,)) for ato in atos]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join(timeout=30)
        return sorted(saidas)

    @pytest.fixture(autouse=True)
    def _so_no_postgresql(self):
        if connection.vendor != "postgresql":
            pytest.skip("o SQLite não tranca por linha")

    def test_duas_chamadas(self, curso):
        antes = Convocacao.objects.count()

        saidas = self._juntos(lambda: chamar(curso, AMPLA), lambda: chamar(curso, LISTA_PPI))

        assert saidas == [nomes.CHAMADA_EM_OUTRO_RECORTE, "gravado"]
        assert Convocacao.objects.count() == antes + 1

    def test_dois_aceites(self, curso):
        na_ppi, na_ampla = par_legado(curso)

        saidas = self._juntos(
            lambda: aceitar(curso, na_ppi, chave="223-a"),
            lambda: aceitar(curso, na_ampla, chave="223-b"),
        )

        assert saidas == [nomes.ACEITE_EM_OUTRA_LISTA, "gravado"]
        assert DesfechoDaConvocacao.objects.filter(especie=nomes.ACEITE).count() == 1
        assert len(listas_ocupadas(curso)) == 1
