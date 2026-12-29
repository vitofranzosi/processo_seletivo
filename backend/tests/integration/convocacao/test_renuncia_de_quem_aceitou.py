"""A renúncia de quem já aceitou, pelo portal, até os dados saírem para o setor (208, US6).

O aceite não prende a pessoa enquanto a decisão dela só envolve a comissão. Depois que os dados
saem do GPS, a página troca o botão pelo atendimento, e só a comissão registra.
"""

import re

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.domain import renuncia as dominio
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao, RenunciaAVaga
from processo_seletivo.divulgacao.models import Natureza
from processo_seletivo.formalizacao.application import conjunto, definir, exportar
from processo_seletivo.formalizacao.application.saida_da_pessoa import ultima_saida
from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.matriculas.application.exportar import compor, gerar
from processo_seletivo.matriculas.application.populacao import opcoes, repartir
from processo_seletivo.matriculas.domain import nomes as nomes_das_matriculas
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.candidato import identificar
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.formalizacao import (
    definir_documentos,
    designar_direto,
    montar_cenario_da_formalizacao,
)
from tests.fixtures.matriculas import declarar, montar_cenario_da_exportacao
from tests.fixtures.renuncia import (
    assinatura_de,
    identidade_de,
    registrar_a_renuncia,
    renuncia_de,
    renunciar,
    tornar_sem_efeito,
)
from tests.fixtures.sorteio import LISTA_PPI
from tests.integration.matriculas.test_populacao import divulgar
from tests.portal.test_renuncia_no_portal import CODIGO_NO_EMAIL, leitura_de

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

RUI = Actor("rui", "cefor", frozenset({nomes_da_formalizacao.CAPACIDADE}))


@pytest.fixture
def cenario(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """Duas pessoas com aceite e documentos conferidos, prontas para o pacote do setor."""
    montado = montar_cenario_da_formalizacao(
        gestor, api_client, manager_headers, process_payload, aptas=2
    )
    definir_documentos(montado.edital, gestor)
    designar_direto(montado.edital, "rui")
    return montado


def gerar_o_pacote(edital, inscricao):
    gerado = exportar.exportar_pessoa(RUI, edital_id=edital.id, inscricao_id=inscricao.id)
    gerado.arquivo.close()


def aptas(edital):
    return {p.inscricao_id for p in conjunto.aptos(edital, definicao=definir.vigente(edital))}


def admissao(inscricao):
    return nucleo.admissao(Inscricao.objects.get(pk=inscricao), agora=timezone.now())


class TestPeloPortal:
    def ler(self, client, nome, inscricao):
        resposta = client.get(reverse(f"portal:{nome}", args=[inscricao.id]))
        assert resposta.status_code == 200, resposta
        return resposta.content.decode()

    def test_o_caminho_inteiro_diz_que_a_vaga_ja_foi_aceita(self, cenario, client, gestor):
        """Cenário 1 da US6, até o registro pela comissão."""
        [(inscricao, convocacao), (outra, _)] = cenario.aptas
        identificar(client, identidade_de(inscricao))
        assert "Você já aceitou esta vaga e ainda pode desistir dela." in self.ler(
            client, "convocacao", inscricao
        )

        consequencias = self.ler(client, "renunciar-a-vaga", inscricao)
        hoje = f"{timezone.localdate():%d/%m/%Y}"
        assert "A vaga que você já aceitou em <strong>Ampla concorrência</strong>" in consequencias
        assert f"com aceite registrado em {hoje}, deixa de ser sua." in consequencias
        # Uma convocação só: nada a nomear além dela, nem outra a que a renúncia se estenda.
        assert "Convocações que se encerram" not in consequencias
        assert "A renúncia vale também" not in consequencias

        mail.outbox.clear()
        client.post(
            reverse("portal:renunciar-a-vaga", args=[inscricao.id]),
            {"leitura": leitura_de(consequencias)},
        )
        client.post(
            reverse("portal:confirmar-renuncia", args=[inscricao.id]),
            {"codigo": CODIGO_NO_EMAIL.search(mail.outbox[-1].body).group(1), "ciente": "sim"},
        )

        renuncia = RenunciaAVaga.objects.get(inscricao=inscricao)
        assert renuncia.alcancadas[0]["estado"] == dominio.COM_INCLUSAO
        # O aceite continua valendo até a comissão registrar; o que para é a saída dos dados.
        assert DesfechoDaConvocacao.objects.filter(convocacao=convocacao).count() == 1
        registrar_a_renuncia(gestor, renuncia)
        ultimo = DesfechoDaConvocacao.objects.filter(convocacao=convocacao).latest("registrado_em")
        assert ultimo.especie == nomes.DESISTENCIA_EXPRESSA
        assert ultimo.motivo_da_sucessao.startswith("Renúncia à vaga posterior ao registro de")
        assert aptas(cenario.edital) == {str(outra.id)}

    def test_com_a_renuncia_a_espera_a_situacao_nao_e_vaga_aceita(self, cenario, client):
        [(inscricao, _), _] = cenario.aptas
        identificar(client, identidade_de(inscricao))
        renuncia_de(inscricao)

        lista = client.get(reverse("portal:inscricoes")).content.decode()

        assert "Vaga confirmada" not in lista
        assert re.search(r"[Rr]enúncia", lista)

    def test_depois_do_pacote_a_pagina_diz_com_quem_falar(self, cenario, client):
        """Cenário 3 da US6 e FR-11213: sem botão, e sem dizer o que o setor recebeu."""
        [(inscricao, _), (outra, _)] = cenario.aptas
        gerar_o_pacote(cenario.edital, inscricao)
        identificar(client, identidade_de(inscricao))

        pagina = self.ler(client, "convocacao", inscricao)

        assert "a desistência é tratada diretamente com" in pagina
        assert "Desistir desta vaga" not in pagina
        for afirmacao in ("encaminhad", "setor"):
            secao = pagina.split("Não vou ocupar esta vaga")[1].split("</details>")[0]
            assert afirmacao not in secao
        resposta = client.get(reverse("portal:renunciar-a-vaga", args=[inscricao.id]))
        assert resposta["Location"] == reverse("portal:convocacao", args=[inscricao.id])
        assert admissao(outra.id).admitida, "o pacote de uma pessoa não fecha a oferta das outras"


class TestALimiteDaPassagem:
    def test_o_pacote_gerado_entre_a_leitura_e_a_confirmacao_recusa(self, cenario):
        [(inscricao, _), _] = cenario.aptas
        lida = assinatura_de(inscricao)
        gerar_o_pacote(cenario.edital, inscricao)

        with pytest.raises(DomainError) as recusa:
            renunciar(inscricao, assinatura=lida)

        assert recusa.value.code == nomes.RENUNCIA_NAO_ADMITIDA
        assert not RenunciaAVaga.objects.exists()

    def test_com_a_renuncia_a_espera_o_pacote_nao_a_leva(self, cenario):
        """Cenário 2 da US6 e FR-11236."""
        [(inscricao, _), (outra, _)] = cenario.aptas
        renuncia_de(inscricao)

        assert aptas(cenario.edital) == {str(outra.id)}
        with pytest.raises(DomainError):
            gerar_o_pacote(cenario.edital, inscricao)

    def test_tornada_sem_efeito_ela_volta_a_seguir_ao_setor(self, cenario, gestor):
        [(inscricao, convocacao), _] = cenario.aptas

        tornar_sem_efeito(gestor, renuncia_de(inscricao))

        assert str(inscricao.id) in aptas(cenario.edital)
        assert DesfechoDaConvocacao.objects.get(convocacao=convocacao).especie == nomes.ACEITE

    def test_o_arquivo_gerado_antes_do_aceite_nao_fecha_a_oferta(
        self, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos
    ):
        """D-014: o arquivo do resultado definitivo pode levar quem ainda nem foi convocado."""
        # A planilha dos convocados só leva quem foi aceito (219): antes do aceite, a porta que
        # sobra é a do resultado definitivo, que não olha convocação.
        edital, [pessoa, _] = montar_cenario_da_exportacao(
            gestor, api_client, manager_headers, process_payload, aceitar=False
        )
        divulgar(edital, natureza=Natureza.DEFINITIVA, chave="208-definitivo")
        [resultado] = [o for o in opcoes(edital) if o.especie == nomes_das_matriculas.RESULTADO]
        for alcancado in repartir(edital, resultado).alcancados:
            if not alcancado.inscricao.requerimentos.exists():
                declarar(edital, alcancado.inscricao)
        pedido = {
            "ator": ator_institucional("exportadora", nomes_das_matriculas.EXPORTAR),
            "edital": edital,
            "especie": resultado.especie,
            "referencia": resultado.referencia,
        }
        gerar(**pedido, confirmacao_do_resumo=compor(**pedido).assinatura)
        assert ultima_saida(edital=edital, inscricao_id=pessoa.id) is not None
        convocacao = Convocacao.objects.get(inscricao=pessoa)
        assert admissao(pessoa.id).admitida, "em aberto, arquivo nenhum fecha"

        from processo_seletivo.convocacao.application.desfechar import desfechar

        desfechar(
            actor=gestor,
            processo_id=edital.processo_id,
            convocacao_id=convocacao.id,
            especie=nomes.ACEITE,
            fundamento="Aceitou.",
            idempotency_key="208-aceite-depois",
            correlation_id="teste-208",
        )

        assert admissao(pessoa.id).admitida


class TestAceiteNumaListaEConvocacaoEmOutra:
    @pytest.fixture
    def duas(self, gestor, api_client, manager_headers, process_payload):
        montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
        na_ampla, na_ppi = montado.chamar_nas_duas()
        montado.publicar(na_ampla, na_ppi)
        montado.desfechar(na_ppi["id"], nomes.ACEITE, chave="208-aceite-ppi")
        return montado

    def test_a_pagina_nomeia_as_duas_e_avisa_quem_quer_ficar_com_a_aceita(self, duas, client):
        """FR-11221."""
        identificar(client, identidade_de(duas.pessoa))

        pagina = client.get(reverse("portal:renunciar-a-vaga", args=[duas.pessoa])).content.decode()

        convocacoes = re.search(r"Convocações que se encerram</dt><dd>(.*?)</dd>", pagina).group(1)
        assert convocacoes.count("ª chamada") == 2
        assert "Ampla concorrência" in convocacoes
        assert "a vaga aceita e a convocação em Ampla concorrência." in pagina
        # O aviso vem antes do quadro (208): era a última frase do terceiro item.
        aviso = pagina.index("Quer continuar com a vaga já aceita em Pretos, pardos e indígenas")
        assert aviso < pagina.index("O que acontece se você renunciar")

    def test_o_registro_encerra_as_duas_e_ninguem_entra_no_lugar(self, duas, gestor):
        antes = duas.retrato()
        renuncia = renuncia_de(duas.pessoa)
        assert {a["estado"] for a in renuncia.alcancadas} == {
            dominio.EM_ABERTO,
            dominio.COM_INCLUSAO,
        }
        assert duas.retrato() == antes

        registrar_a_renuncia(gestor, renuncia, ciencia_do_aceite=True)

        depois = duas.retrato()
        for lista, ocupantes in antes.items():
            assert depois[lista] == ocupantes - {duas.pessoa}
        assert duas.pessoa not in duas.fila(None) + duas.fila(LISTA_PPI)
