"""A validade em execução: o início, a prorrogação e a recusa de provimento (187, US2 a US4).

O cenário é o da convocação da `019` — Edital publicado com quadro, ordem, corte, Resultados e
apuração —, publicado **com a regra de validade** (2 anos, uma única vez) e, quando o teste pede,
com o resultado definitivo do recorte da ampla concorrência.

O relógio se adianta por `mock.patch` de `timezone.now`, como a jornada do convocado faz: a validade
de dois anos não cabe num teste de outro modo.
"""

from datetime import date, timedelta
from unittest import mock

import pytest
from django.utils import timezone

from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.divulgacao.application import validade
from processo_seletivo.divulgacao.domain import validade as conta
from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
from processo_seletivo.editais.domain import validade as r
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.autoridades import AUTORIDADE_DA_SUITE
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao
from tests.fixtures.corte import MARCO
from tests.fixtures.divulgacao import publicar_o_ato
from tests.fixtures.publicacao import publish_original

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

DOIS_ANOS_UMA_VEZ = r.montar(
    marco=r.HOMOLOGACAO_DO_RESULTADO_FINAL,
    quantidade=2,
    unidade=r.ANOS,
    prorrogacao=r.UMA_UNICA_VEZ,
)


def _publicar_com(regra):
    def publicar(api_client, manager_headers, process_payload, *, draft=None):
        return publish_original(
            api_client,
            manager_headers,
            process_payload,
            draft=draft,
            antes_de_submeter=lambda edital: Edital.objects.filter(pk=edital.pk).update(
                validade=regra
            ),
        )

    return publicar


def _montar(gestor, api_client, manager_headers, process_payload, *, regra, prefixo):
    edital, _pontuada, inscricoes = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo=prefixo,
        publicar=_publicar_com(regra),
    )
    return edital, inscricoes


def _definitiva(edital, chave="definitiva-187"):
    """Publica o resultado definitivo do recorte da ampla concorrência."""
    ato = ato_vigente(edital=edital, marco_id=MARCO, lista_id=None)
    publicar_o_ato({"edital": edital, "ato": ato}, natureza="DEFINITIVA", chave=chave)
    return validade.publicacoes_definitivas(edital)[0]


def _proxima(edital):
    from processo_seletivo.convocacao.application import selectors
    from tests.fixtures.edital import PROFILE_ID

    return selectors.contexto_do_recorte(
        edital=edital, perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )["fila"][0]


def _registrar(edital, gestor, publicacao, chave="inicio-187", **kwargs):
    return validade.registrar_inicio(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        fundamento=validade.PUBLICACAO,
        publicacao_id=publicacao.id,
        idempotency_key=chave,
        **kwargs,
    )


def _prorrogar(edital, gestor, chave="prorrogar-187", motivo="Demanda de tutores no semestre."):
    return validade.prorrogar(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        autoridade_id=str(AUTORIDADE_DA_SUITE),
        motivo=motivo,
        idempotency_key=chave,
    )


def _adiantado(dias):
    return mock.patch(
        "django.utils.timezone.now", return_value=timezone.now() + timedelta(days=dias)
    )


@pytest.fixture
def com_regra(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return _montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        regra=DOIS_ANOS_UMA_VEZ,
        prefixo="validade-187",
    )


class TestSemRegra:
    def test_o_edital_sem_regra_convoca_como_antes_e_nao_e_ilimitado(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        edital, _ = _montar(
            gestor, api_client, manager_headers, process_payload, regra=None, prefixo="sem-187"
        )
        _definitiva(edital)

        with _adiantado(365 * 5):
            convocar(edital, gestor, _proxima(edital), idempotency_key="sem-regra")
            leitura = validade.situacao_da_validade(edital)

        assert leitura.condicao == conta.NAO_ESTRUTURADA
        assert leitura.situacao.termino is None
        assert validade.frase_publica(leitura) == ""


class TestOInicio:
    def test_sem_definitiva_aguarda_e_nao_recusa_convocacao(self, com_regra, gestor):
        edital, _ = com_regra

        assert validade.situacao_da_validade(edital).condicao == conta.AGUARDANDO_RESULTADO
        with pytest.raises(DomainError) as recusa:
            validade.registrar_inicio(
                actor=gestor,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                fundamento=validade.PUBLICACAO,
                idempotency_key="cedo",
            )
        assert recusa.value.code == "sem_resultado_definitivo"
        # Recorte sem definitiva: a convocação intermediária segue (D-004, FR-8924).
        convocar(edital, gestor, _proxima(edital), idempotency_key="intermediaria")

    def test_com_definitiva_e_sem_inicio_a_convocacao_e_recusada_com_caminho(
        self, com_regra, gestor
    ):
        edital, _ = com_regra
        _definitiva(edital)

        assert validade.situacao_da_validade(edital).condicao == conta.INICIO_PENDENTE
        with pytest.raises(DomainError) as recusa:
            convocar(edital, gestor, _proxima(edital), idempotency_key="sem-inicio")
        assert recusa.value.code == validade.INICIO_NAO_REGISTRADO

    def test_o_inicio_e_a_data_da_publicacao_e_o_termino_conta_de_data_a_data(
        self, com_regra, gestor
    ):
        edital, _ = com_regra
        publicacao = _definitiva(edital)

        declarado = _registrar(edital, gestor, publicacao)

        inicio = conta.data_institucional(publicacao.publicado_em)
        assert declarado["inicio"] == inicio.isoformat()
        assert declarado["termino"] == conta.somar_meses(inicio, 24).isoformat()
        registro = InicioDaValidade.objects.get(edital=edital)
        assert registro.publicacao_id == publicacao.id
        assert registro.versao.content["validity"] == DOIS_ANOS_UMA_VEZ
        assert validade.situacao_da_validade(edital).condicao == conta.VIGENTE
        # Com o início, a convocação segue.
        convocar(edital, gestor, _proxima(edital), idempotency_key="com-inicio")

    def test_a_mesma_chave_devolve_o_mesmo_registro_e_o_segundo_e_recusado(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)

        primeiro = _registrar(edital, gestor, publicacao, chave="mesma")
        assert _registrar(edital, gestor, publicacao, chave="mesma") == primeiro
        with pytest.raises(DomainError) as recusa:
            _registrar(edital, gestor, publicacao, chave="outra")
        assert recusa.value.code == "inicio_ja_registrado"
        assert InicioDaValidade.objects.filter(edital=edital).count() == 1

    def test_o_ato_externo_nao_aceita_data_futura_nem_anterior_ao_resultado(
        self, com_regra, gestor
    ):
        edital, _ = com_regra
        _definitiva(edital)
        hoje = timezone.localdate()

        for data in (hoje + timedelta(days=1), hoje - timedelta(days=30)):
            with pytest.raises(DomainError) as recusa:
                validade.registrar_inicio(
                    actor=gestor,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    fundamento=validade.ATO_EXTERNO,
                    ato_externo={
                        "identificacao": "Portaria 1/2027 — homologação",
                        "referencia": "SEI 1/2027",
                        "data": data,
                    },
                    idempotency_key=f"externo-{data}",
                )
            assert recusa.value.code == "data_do_fundamento_fora_do_intervalo"

    def test_corrigir_exige_motivo_e_cria_a_sucessora(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)

        with pytest.raises(DomainError) as recusa:
            _registrar(edital, gestor, publicacao, chave="corrige-sem", corrigir=True)
        assert recusa.value.code == "motivo_obrigatorio"

        _registrar(
            edital,
            gestor,
            publicacao,
            chave="corrige",
            corrigir=True,
            motivo="Conferência do fato.",
        )
        assert InicioDaValidade.objects.filter(edital=edital).count() == 2
        assert validade.inicio_vigente(edital).anterior is not None

    def test_o_registro_e_append_only(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        registro = InicioDaValidade.objects.get(edital=edital)

        with pytest.raises(TypeError):
            registro.save()
        with pytest.raises(TypeError):
            registro.delete()


class TestAExpiracao:
    def test_depois_do_termino_a_convocacao_nova_e_recusada(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))

        with _adiantado(365 * 2 + 2), pytest.raises(DomainError) as recusa:
            convocar(edital, gestor, _proxima(edital), idempotency_key="expirada")

        assert recusa.value.code == validade.VALIDADE_EXPIRADA
        assert "terminou em" in recusa.value.detail

    def test_no_ultimo_instante_do_termino_ainda_convoca(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)
        inicio = conta.data_institucional(publicacao.publicado_em)
        fim = conta.fim_do_dia(conta.somar_meses(inicio, 24))

        with mock.patch("django.utils.timezone.now", return_value=fim):
            convocar(edital, gestor, _proxima(edital), idempotency_key="no-limite")

    def test_a_correcao_depois_de_expirada_e_recusada(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)

        with _adiantado(365 * 2 + 2), pytest.raises(DomainError) as recusa:
            _registrar(
                edital, gestor, publicacao, chave="tarde", corrigir=True, motivo="Tarde demais."
            )
        assert recusa.value.code == validade.VALIDADE_EXPIRADA


class TestAProrrogacao:
    def test_prorroga_uma_vez_pela_regra_e_publica_o_documento(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)
        inicio = conta.data_institucional(publicacao.publicado_em)

        declarado = _prorrogar(edital, gestor)

        ato = ProrrogacaoDaValidade.objects.get(edital=edital)
        assert declarado["numero"] == 1 and ato.numero == 1
        assert ato.termino_anterior == conta.somar_meses(inicio, 24)
        assert ato.termino_novo == conta.somar_meses(inicio, 48)
        assert bytes(ato.documento).startswith(b"%PDF")
        assert validade.situacao_da_validade(edital).situacao.termino == ato.termino_novo
        # Prorrogada, a convocação de depois do término original segue.
        with _adiantado(365 * 2 + 30):
            convocar(edital, gestor, _proxima(edital), idempotency_key="prorrogada")

    def test_a_segunda_prorrogacao_e_recusada_quando_o_edital_diz_uma_unica_vez(
        self, com_regra, gestor
    ):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        _prorrogar(edital, gestor)

        with pytest.raises(DomainError) as recusa:
            _prorrogar(edital, gestor, chave="segunda")
        assert recusa.value.code == "prorrogacao_esgotada"

    def test_sem_inicio_e_depois_de_expirada_nao_prorroga(self, com_regra, gestor):
        edital, _ = com_regra
        _definitiva(edital)
        with pytest.raises(DomainError) as sem_inicio:
            _prorrogar(edital, gestor, chave="sem-inicio")
        assert sem_inicio.value.code == validade.INICIO_NAO_REGISTRADO

        _registrar(edital, gestor, validade.publicacoes_definitivas(edital)[0])
        with _adiantado(365 * 2 + 2), pytest.raises(DomainError) as tarde:
            _prorrogar(edital, gestor, chave="tarde")
        assert tarde.value.code == validade.VALIDADE_EXPIRADA

    def test_motivo_e_obrigatorio_e_a_mesma_chave_e_idempotente(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        with pytest.raises(DomainError) as recusa:
            _prorrogar(edital, gestor, chave="sem-motivo", motivo="  ")
        assert recusa.value.code == "motivo_obrigatorio"

        primeiro = _prorrogar(edital, gestor, chave="uma")
        assert _prorrogar(edital, gestor, chave="uma") == primeiro
        assert ProrrogacaoDaValidade.objects.filter(edital=edital).count() == 1

    def test_vezes_nao_declaradas_admite_a_primeira_e_recusa_a_segunda(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        regra = r.montar(
            marco=r.RESULTADO_FINAL,
            quantidade=6,
            unidade=r.MESES,
            prorrogacao=r.VEZES_NAO_DECLARADAS,
        )
        edital, _ = _montar(
            gestor, api_client, manager_headers, process_payload, regra=regra, prefixo="fic-187"
        )
        _registrar(edital, gestor, _definitiva(edital))
        _prorrogar(edital, gestor)

        with pytest.raises(DomainError) as recusa:
            _prorrogar(edital, gestor, chave="segunda")
        assert recusa.value.code == "prorrogacao_sem_definicao_institucional"
        assert validade.situacao_da_validade(edital).situacao.restantes is None


class TestARetificacao:
    """A tabela da D-009, pela conferência que a Retificação chama (T-009)."""

    def _recusar(self, edital, antes, depois):
        from processo_seletivo.publicacoes.application.retificacoes import (
            _recusar_mudanca_da_validade,
        )

        _recusar_mudanca_da_validade(edital, {"validity": antes}, {"validity": depois})

    def test_antes_do_inicio_tudo_se_retifica(self, com_regra, gestor):
        edital, _ = com_regra
        self._recusar(edital, DOIS_ANOS_UMA_VEZ, {**DOIS_ANOS_UMA_VEZ, "extension": r.NAO_PREVISTA})

    def test_depois_do_inicio_so_o_que_concede(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))

        self._recusar(
            edital,
            DOIS_ANOS_UMA_VEZ,
            {**DOIS_ANOS_UMA_VEZ, "duration": {"amount": 3, "unit": "YEARS"}},
        )
        with pytest.raises(DomainError) as recusa:
            self._recusar(
                edital, DOIS_ANOS_UMA_VEZ, {**DOIS_ANOS_UMA_VEZ, "extension": r.NAO_PREVISTA}
            )
        assert recusa.value.code == "validade_ja_iniciada"

    def test_ver_o_que_vai_mudar_antecipa_a_recusa(self, com_regra, gestor):
        """T058: a conferência da tela recusa antes de a pessoa escrever a justificativa."""
        from processo_seletivo.interface.views import _recusar_mudanca_de_regime
        from processo_seletivo.publicacoes.application.selectors import effective_version

        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        projecao = effective_version(edital_id=edital.id).content
        retira = [
            {
                "targetPath": "/validity/extension",
                "operation": "REPLACE",
                "newValue": r.NAO_PREVISTA,
            }
        ]
        with pytest.raises(DomainError) as recusa:
            _recusar_mudanca_de_regime(edital, projecao, retira)
        assert recusa.value.code == "validade_ja_iniciada"
        concede = [
            {"targetPath": "/validity/duration/amount", "operation": "REPLACE", "newValue": 3}
        ]
        _recusar_mudanca_de_regime(edital, projecao, concede)

    def test_depois_da_prorrogacao_o_prazo_nao_se_retifica(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))
        _prorrogar(edital, gestor)

        with pytest.raises(DomainError) as recusa:
            self._recusar(
                edital,
                DOIS_ANOS_UMA_VEZ,
                {**DOIS_ANOS_UMA_VEZ, "duration": {"amount": 3, "unit": "YEARS"}},
            )
        assert recusa.value.code == "validade_ja_prorrogada"

    def test_expirada_nada_se_retifica(self, com_regra, gestor):
        edital, _ = com_regra
        _registrar(edital, gestor, _definitiva(edital))

        with _adiantado(365 * 2 + 2), pytest.raises(DomainError) as recusa:
            self._recusar(
                edital,
                DOIS_ANOS_UMA_VEZ,
                {**DOIS_ANOS_UMA_VEZ, "duration": {"amount": 5, "unit": "YEARS"}},
            )
        assert recusa.value.code == "validade_expirada"

    def test_fazer_nascer_a_regra_no_legado_nao_e_recusado(self, com_regra):
        edital, _ = com_regra
        self._recusar(edital, None, DOIS_ANOS_UMA_VEZ)


def test_o_termino_do_exemplo_do_encaminhamento():
    """Homologação em 15/03/2027, 2 anos, uma prorrogação: 15/03/2029 e 15/03/2031."""
    assert conta.termino(date(2027, 3, 15), DOIS_ANOS_UMA_VEZ, 0) == date(2029, 3, 15)
    assert conta.termino(date(2027, 3, 15), DOIS_ANOS_UMA_VEZ, 1) == date(2031, 3, 15)


def test_depois_do_termino_o_acrescimo_de_vaga_tambem_e_recusado(com_regra, gestor):
    """Acrescentar vaga é provimento (FR-8921): a recusa vem antes de qualquer conta da prévia."""
    from tests.integration.ocupacao.test_acrescimo import acrescentar

    edital, _ = com_regra
    _registrar(edital, gestor, _definitiva(edital))

    with _adiantado(365 * 2 + 2), pytest.raises(DomainError) as recusa:
        acrescentar(edital, gestor, chave="acrescimo-expirado", leitura="qualquer")

    assert recusa.value.code == validade.VALIDADE_EXPIRADA


class TestARevisaoDeCodigo:
    """As três correções da revisão de código de 15/12/2026."""

    def test_a_retificacao_com_vigencia_depois_do_termino_e_recusada(self, com_regra, gestor):
        from processo_seletivo.publicacoes.application.retificacoes import (
            _recusar_mudanca_da_validade,
        )

        edital, _ = com_regra
        publicacao = _definitiva(edital)
        _registrar(edital, gestor, publicacao)
        inicio = conta.data_institucional(publicacao.publicado_em)
        fim = conta.fim_do_dia(conta.somar_meses(inicio, 24))
        amplia = {**DOIS_ANOS_UMA_VEZ, "duration": {"amount": 3, "unit": "YEARS"}}

        # Vigente antes do término, a ampliação alcança o certame.
        _recusar_mudanca_da_validade(
            edital,
            {"validity": DOIS_ANOS_UMA_VEZ},
            {"validity": amplia},
            vigencia=fim - timedelta(days=1),
        )
        # Vigente depois dele, reviveria o certame expirado no intervalo.
        with pytest.raises(DomainError) as recusa:
            _recusar_mudanca_da_validade(
                edital,
                {"validity": DOIS_ANOS_UMA_VEZ},
                {"validity": amplia},
                vigencia=fim + timedelta(days=1),
            )
        assert recusa.value.code == "validade_expirada"
        assert "antes de esta Retificação passar a valer" in recusa.value.detail

    def test_a_chamada_externa_anterior_a_definitiva_nao_exige_o_inicio(self, com_regra, gestor):
        edital, _ = com_regra
        publicacao = _definitiva(edital)
        antes = publicacao.publicado_em - timedelta(days=1)

        # No instante do ato externo não havia definitiva: nada a exigir.
        validade.exigir_validade_para_provimento(
            edital, instante=antes, marco_id=MARCO, lista_id=None
        )
        # Para um ato de agora, o início é exigido.
        with pytest.raises(DomainError) as recusa:
            validade.exigir_validade_para_provimento(
                edital, instante=timezone.now(), marco_id=MARCO, lista_id=None
            )
        assert recusa.value.code == validade.INICIO_NAO_REGISTRADO


@pytest.mark.parametrize(
    ("prazo", "unidade", "importada"),
    [(2, "anos", True), (24, "meses", True), (24, "anos", False), (121, "meses", False)],
)
def test_a_importacao_confere_o_prazo_pela_regra_da_composicao(prazo, unidade, importada):
    from processo_seletivo.editais.importacao.traducao import _Tradutor

    tradutor = _Tradutor(
        {
            "validade": {
                "marco": "homologacao_do_resultado_final",
                "prazo": prazo,
                "unidade": unidade,
                "prorrogacao": "uma_unica_vez",
                "origem": {"pagina": 1},
            }
        },
        None,
        provisorio=False,
        nova=lambda: "x",
        destino=None,
    )

    regra = tradutor.validade()

    assert (regra is not None) is importada
    motivos = [item["motivo"] for item in tradutor.nao_importados]
    assert motivos == ([] if importada else ["validade_invalida"])


class TestAContinuidade:
    """FR-8925 e SC-3102: o que foi convocado durante a validade segue depois do término.

    A convocada é chamada dois dias antes do término, com prazo de dez dias; o relógio passa do
    término, e ela envia documento, a comissão confere e desfecha. A correção e a vaga não
    preenchida não são recusadas por validade — elas param na conferência própria de cada uma.
    """

    @pytest.fixture
    def com_documentos(
        self, db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        from tests.fixtures import documentos_da_convocacao as cenarios

        cenario = cenarios.montar(
            gestor,
            api_client,
            manager_headers,
            process_payload,
            documentos=cenarios.documentos_do_aluno(),
            prefixo="continua-187",
            publicar=_publicar_com(DOIS_ANOS_UMA_VEZ),
        )
        publicacao = _definitiva(cenario[0])
        _registrar(cenario[0], gestor, publicacao)
        inicio = conta.data_institucional(publicacao.publicado_em)
        return cenario, conta.fim_do_dia(conta.somar_meses(inicio, 24))

    def test_documento_conferencia_e_desfecho_seguem_depois_do_termino(
        self, com_documentos, gestor
    ):
        from processo_seletivo.convocacao.domain import nomes
        from tests.fixtures import documentos_da_convocacao as cenarios

        cenario, fim = com_documentos
        edital = cenario[0]
        antes = fim - timedelta(days=2)
        with mock.patch("django.utils.timezone.now", return_value=antes):
            pessoa, convocacao = cenarios.convocar_primeira(
                cenario, gestor, chave="continua", vencimento=fim + timedelta(days=10)
            )

        depois = fim + timedelta(days=3)
        with mock.patch("django.utils.timezone.now", return_value=depois):
            cenarios.apresentar(pessoa, convocacao, cenarios.CERTIDAO)
            conferencia = cenarios.conferir(
                gestor, convocacao, cenarios.CERTIDAO, "CONFORME", chave="continua-conf"
            )
            cenarios.desfechar(
                edital, gestor, convocacao, nomes.DESISTENCIA_EXPRESSA, "continua-desfecho"
            )
            # Uma chamada nova, no mesmo instante, é recusada: a diferença é ser provimento.
            with pytest.raises(DomainError) as recusa:
                convocar(edital, gestor, _proxima(edital), idempotency_key="continua-nova")

        assert conferencia.resultado == "CONFORME"
        assert recusa.value.code == validade.VALIDADE_EXPIRADA

    def test_a_correcao_e_a_vaga_nao_preenchida_nao_param_na_validade(self, com_documentos, gestor):
        from processo_seletivo.ocupacao.application.destinacao import declarar_nao_preenchida
        from tests.fixtures import documentos_da_convocacao as cenarios
        from tests.fixtures.edital import PROFILE_ID

        cenario, fim = com_documentos
        edital = cenario[0]
        with mock.patch("django.utils.timezone.now", return_value=fim - timedelta(days=2)):
            _pessoa, convocacao = cenarios.convocar_primeira(
                cenario, gestor, chave="corrige", vencimento=fim + timedelta(days=10)
            )

        with mock.patch("django.utils.timezone.now", return_value=fim + timedelta(days=3)):
            with pytest.raises(DomainError) as correcao:
                convocar(
                    edital,
                    gestor,
                    convocacao.inscricao_id,
                    idempotency_key="corrige-depois",
                    correcao={"convocacao_id": convocacao.id, "assinatura": "outra"},
                    motivo="Prazo informado com erro.",
                    vencimento=fim + timedelta(days=20),
                )
            with pytest.raises(DomainError) as nao_preenchida:
                declarar_nao_preenchida(
                    actor=gestor,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    perfil_id=PROFILE_ID,
                    marco_id=MARCO,
                    lista_id=None,
                    fundamento="Sem candidato habilitado.",
                    assinatura="outra",
                    fatos_externos=lambda *_, **__: {},
                    idempotency_key="nao-preenchida-depois",
                    correlation_id="teste-187",
                )

        assert correcao.value.code != validade.VALIDADE_EXPIRADA
        assert nao_preenchida.value.code != validade.VALIDADE_EXPIRADA


def test_o_acrescimo_com_data_do_fato_e_julgado_por_ela(com_regra, gestor):
    """O acréscimo da 184 que registra um fato passado segue a data do fato (FR-8922)."""
    from processo_seletivo.ocupacao.application.acrescimo_do_perfil import (
        acrescentar_vagas_no_perfil,
    )
    from tests.fixtures.edital import PROFILE_ID

    edital, _ = com_regra
    publicacao = _definitiva(edital)
    _registrar(edital, gestor, publicacao)
    inicio = conta.data_institucional(publicacao.publicado_em)
    termino = conta.somar_meses(inicio, 24)

    def acrescentar(chave, **extra):
        return acrescentar_vagas_no_perfil(
            actor=gestor,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=PROFILE_ID,
            marco_id=MARCO,
            quantidade=1,
            origem="Demanda da Administração",
            fundamento="Bolsa autorizada.",
            chamadas_do_perfil=lambda **_: [],
            leitura_confirmada="qualquer",
            idempotency_key=chave,
            correlation_id="teste-187",
            **extra,
        )

    with _adiantado(365 * 2 + 10):
        with pytest.raises(DomainError) as sem_data:
            acrescentar("sem-data")
        with pytest.raises(DomainError) as com_data:
            acrescentar("com-data", fato_em=termino - timedelta(days=5))

    assert sem_data.value.code == validade.VALIDADE_EXPIRADA
    # Com a data do fato dentro da validade, a recusa, se houver, é de outra natureza.
    assert com_data.value.code != validade.VALIDADE_EXPIRADA


@pytest.mark.parametrize(
    ("dias", "frase"),
    [(0, "termina hoje"), (1, "falta 1 dia"), (2, "faltam 2 dias")],
)
def test_a_linha_do_centro_concorda_com_os_dias(dias, frase):
    from datetime import datetime

    from processo_seletivo.shared.tempo import ZONA

    inicio = date(2027, 3, 15)
    termino = conta.somar_meses(inicio, 24)
    agora = datetime.combine(termino - timedelta(days=dias), datetime.min.time(), tzinfo=ZONA)
    leitura = validade.Leitura(
        situacao=conta.condicao(
            regra=DOIS_ANOS_UMA_VEZ, inicio=inicio, usadas=0, ha_definitiva=True, agora=agora
        ),
        registro_do_inicio=None,
        prorrogacoes=(),
    )

    assert validade.frase_da_gestao(leitura).endswith(frase)
