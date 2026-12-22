"""A desistência de quem já tinha aceitado, registrada pela comissão (208, US5).

O aceite continua legível, a vaga fica livre, a pessoa sai de tudo o que ainda leva dado dela ao
setor, e quem registra sabe se alguma coisa já saiu do GPS.
"""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import DesfechoDaConvocacao
from processo_seletivo.divulgacao.models import Natureza
from processo_seletivo.formalizacao.application import conjunto, definir
from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida
from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
from processo_seletivo.matriculas.application import populacao
from processo_seletivo.matriculas.domain import nomes as nomes_das_matriculas
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.divulgacao import publicar_o_ato
from tests.fixtures.formalizacao import (
    definir_documentos,
    designar_direto,
    montar_cenario_da_formalizacao,
    servido,
)
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.fixtures.matriculas import declarar, montar_cenario_da_exportacao
from tests.integration.formalizacao.apoio import exportar_pessoa
from tests.integration.matriculas.test_geracao import gerar_do_cenario
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_do_texto import _campos_da_conferencia, _seguir
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

CARTA = "Carta entregue pela pessoa em 10/01/2027."


@pytest.fixture
def cenario(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Duas pessoas com aceite e documentos conferidos, e a definição do que vai ao setor."""
    montado = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=2
    )
    definir_documentos(montado.edital, gestor)
    return montado


def registrar(gestor, edital, convocacao, *, chave="208-apos", **extra):
    extra.setdefault("depois_do_aceite", True)
    return desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=convocacao.id,
        especie=nomes.DESISTENCIA_EXPRESSA,
        fundamento=CARTA,
        idempotency_key=chave,
        correlation_id="teste-208",
        **extra,
    )


def recusa_de(ato):
    with pytest.raises(DomainError) as recusa:
        ato()
    return recusa.value


def enviar_ao_setor(client, edital, inscricao):
    rui = pessoa("rui", nome="Rui Registro", email="rui@ifes.edu.br")
    vincular(rui, "cefor", nomes_da_formalizacao.PAPEL)
    designar_direto(edital, rui.username)
    identificar(client, rui.username, ["formalizacao"])
    resposta = exportar_pessoa(client, edital, inscricao)
    assert resposta.status_code == 200, resposta.content[:3000]
    servido(resposta)


def aptas(edital):
    pessoas = conjunto.aptos(edital, definicao=definir.vigente(edital))
    return {pessoa.inscricao_id for pessoa in pessoas}


class TestORegistro:
    def test_ele_sucede_o_aceite_que_continua_legivel(self, cenario, gestor):
        """Cenário 1 da US5: o motivo sai do fato, e a pessoa deixa de estar apta."""
        [(inscricao, convocacao), (outra, _)] = cenario.aptas
        aceite = DesfechoDaConvocacao.objects.get(convocacao=convocacao)

        registrar(gestor, cenario.edital, convocacao)

        sucessor = DesfechoDaConvocacao.objects.get(desfecho_anterior=aceite)
        assert sucessor.especie == nomes.DESISTENCIA_EXPRESSA
        assert sucessor.motivo_da_sucessao.startswith("Desistência posterior ao registro de aceite")
        aceite.refresh_from_db()
        assert aceite.especie == nomes.ACEITE
        assert aptas(cenario.edital) == {str(outra.id)}

    def test_sem_o_gesto_proprio_o_aceite_nao_se_sucede(self, cenario, gestor):
        """Um formulário antigo do desfecho, reenviado, não pode desfazer um aceite."""
        [(_, convocacao), _] = cenario.aptas

        recusa = recusa_de(
            lambda: registrar(gestor, cenario.edital, convocacao, depois_do_aceite=False)
        )

        assert recusa.code == nomes.DESFECHO_JA_REGISTRADO

    def test_o_gesto_repetido_noutra_tela_nao_registra_de_novo(self, cenario, gestor):
        [(_, convocacao), _] = cenario.aptas
        registrar(gestor, cenario.edital, convocacao)

        recusa = recusa_de(lambda: registrar(gestor, cenario.edital, convocacao, chave="208-2"))

        assert recusa.code == nomes.DESFECHO_JA_REGISTRADO
        assert DesfechoDaConvocacao.objects.filter(convocacao=convocacao).count() == 2

    def test_com_o_processo_encerrado_nada_se_registra(self, cenario, gestor):
        """FR-11264."""
        [(_, convocacao), _] = cenario.aptas
        encerrar_o_processo(cenario.edital)

        recusa_de(lambda: registrar(gestor, cenario.edital, convocacao))

        assert DesfechoDaConvocacao.objects.filter(convocacao=convocacao).count() == 1

    def test_com_a_chave_desligada_o_aceite_segue_como_era(self, cenario, gestor, settings):
        settings.RENUNCIA_A_VAGA = False
        [(_, convocacao), _] = cenario.aptas

        recusa = recusa_de(lambda: registrar(gestor, cenario.edital, convocacao))

        assert recusa.code == nomes.DESFECHO_JA_REGISTRADO


class TestOsDadosJaSairam:
    def test_o_pacote_pede_a_ciencia_e_o_pacote_antigo_nao_muda(
        self, cenario, gestor, client, seletor_ligado
    ):
        """Cenário 2 da US5 e FR-11262."""
        [(inscricao, convocacao), (outra, _)] = cenario.aptas
        enviar_ao_setor(client, cenario.edital, inscricao)
        saida = ultima_saida(edital=cenario.edital, inscricao_id=inscricao.id)
        assert saida is not None
        assert ultima_saida(edital=cenario.edital, inscricao_id=outra.id) is None

        recusa = recusa_de(lambda: registrar(gestor, cenario.edital, convocacao))
        assert recusa.code == nomes.CIENCIA_DA_PASSAGEM_OBRIGATORIA
        assert f"{timezone.localtime(saida):%d/%m/%Y}" in recusa.detail

        registrar(gestor, cenario.edital, convocacao, ciencia_da_saida=True, chave="208-b")

        assert conjunto.exportacoes_do_edital(cenario.edital)[0].exportado_em == saida
        assert str(inscricao.id) not in aptas(cenario.edital)

    def test_as_duas_perguntas_da_saida(self, cenario, client, seletor_ligado):
        """D-014: qualquer saída, ou só a que veio depois de um instante."""
        [(inscricao, _), _] = cenario.aptas
        antes = timezone.now()
        enviar_ao_setor(client, cenario.edital, inscricao)
        saida = ultima_saida(edital=cenario.edital, inscricao_id=inscricao.id)

        def depois_de(instante):
            return ultima_saida(
                edital=cenario.edital, inscricao_id=inscricao.id, depois_de=instante
            )

        assert depois_de(antes) == saida
        assert depois_de(saida + timedelta(seconds=1)) is None


class TestATela:
    def abrir(self, client, edital, convocacao):
        identificar(client, "carlos", ["gestor"])
        url = reverse("interface:convocacao", args=[edital.id, convocacao.marco_id])
        return client.get(url).content.decode()

    def formulario(self, pagina, convocacao):
        """O formulário próprio, no cartão desta convocação."""
        cartao = pagina.split(f'id="convocacao-{convocacao.id}"')[1].split("</article>")[0]
        achado = re.search(
            r'Registrar desistência depois do aceite</summary>\s*<form method="post" '
            r'action="([^"]+)"(.*?)</form>',
            cartao,
            re.S,
        )
        return achado and (
            achado.group(1),
            dict(re.findall(r'name="([^"]+)" value="([^"]*)"', achado.group(2))),
        )

    def test_do_cartao_ao_historico(self, cenario, client, seletor_ligado):
        [(inscricao, convocacao), _] = cenario.aptas
        enviar_ao_setor(client, cenario.edital, inscricao)
        acao, campos = self.formulario(self.abrir(client, cenario.edital, convocacao), convocacao)

        pagina = _seguir(client, client.post(acao, {**campos, "fundamento": CARTA}))
        assert "O que muda com a desistência" in pagina
        assert "que deixa de valer" in pagina
        assert "e que o setor precisa ser avisado." in pagina
        assert "Registrar a desistência" in pagina
        acao, campos = _campos_da_conferencia(pagina)
        campos.pop("ciencia_da_saida", None)
        sem_ciencia = _seguir(client, client.post(acao, {**campos, "etapa": "confirmar"}))
        assert "o que saiu não volta" in sem_ciencia

        client.post(acao, {**campos, "etapa": "confirmar", "ciencia_da_saida": "1", "chave": "z"})

        historico = client.get(
            reverse("interface:convocacao-historico", args=[cenario.edital.id, convocacao.marco_id])
        ).content.decode()
        assert "Aceite" in historico
        assert "Desistência expressa" in historico
        depois = self.abrir(client, cenario.edital, convocacao)
        assert self.formulario(depois, convocacao) is None

    def test_a_chave_desligada_nao_oferece_o_gesto(self, cenario, client, seletor_ligado, settings):
        settings.RENUNCIA_A_VAGA = False
        [(_, convocacao), _] = cenario.aptas

        pagina = self.abrir(client, cenario.edital, convocacao)

        assert "Registrar desistência depois do aceite" not in pagina


class TestOArquivoDeMatricula:
    """FR-11263: as duas populações, e a geração como a outra porta de saída."""

    @pytest.fixture
    def convocadas(
        self, db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        return montar_cenario_da_exportacao(gestor, api_client, manager_headers, process_payload)

    def desistir(self, gestor, edital, inscricao, **extra):
        return registrar(
            gestor, edital, inscricao.convocacoes.get(), depois_do_aceite=False, **extra
        )

    def test_a_geracao_conta_como_saida_e_a_pessoa_sai_da_seguinte(self, convocadas, gestor):
        edital, [desistente, _] = convocadas
        quem_exporta = ator_institucional("exportadora", nomes_das_matriculas.EXPORTAR)
        gerar_do_cenario(quem_exporta, edital)
        assert ultima_saida(edital=edital, inscricao_id=desistente.id) is not None
        recusa = recusa_de(lambda: self.desistir(gestor, edital, desistente))
        assert recusa.code == nomes.CIENCIA_DA_PASSAGEM_OBRIGATORIA

        self.desistir(gestor, edital, desistente, ciencia_da_saida=True, chave="208-c")

        [marco] = [o for o in populacao.opcoes(edital) if o.especie == "CONVOCACAO"]
        alcancadas = {a.inscricao.id for a in populacao.alcancados_de(edital, marco)}
        assert desistente.id not in alcancadas

    def test_do_resultado_definitivo_ela_sai_e_a_tela_diz_quem_saiu(
        self, convocadas, gestor, client, seletor_ligado
    ):
        from processo_seletivo.classificacao.models import AtoDeOrdenacao

        edital, [desistente, _] = convocadas
        ato = AtoDeOrdenacao.objects.filter(edital=edital).latest("emitido_em")
        publicada = publicar_o_ato(
            {"edital": edital, "ato": ato}, natureza=Natureza.DEFINITIVA, chave="208-definitivo"
        )
        [resultado] = [
            o for o in populacao.opcoes(edital) if o.especie == nomes_das_matriculas.RESULTADO
        ]
        antes = {a.inscricao.id for a in populacao.alcancados_de(edital, resultado)}
        assert desistente.id in antes

        self.desistir(gestor, edital, desistente)

        alcancados = populacao.alcancados_de(edital, resultado)
        assert {a.inscricao.id for a in alcancados} == antes - {desistente.id}
        for alcancado in alcancados:
            if not alcancado.inscricao.requerimentos.exists():
                declarar(edital, alcancado.inscricao)
        identificar(client, "carla", ["exportador"])
        pagina = client.get(
            reverse("interface:exportar-matriculas", args=[edital.id]),
            {"populacao": f"{resultado.especie}:{resultado.referencia}"},
        ).content.decode()
        assert f"{desistente.protocolo}: desistiu da vaga neste curso." in pagina
        publicada.refresh_from_db()
        assert publicada.situacoes.filter(inscricao=desistente).exists(), "o publicado não muda"
