"""O registro da renúncia pela tela da convocação, e a decisão que a torna sem efeito (208, US3)."""

import re

import pytest
from django.core import mail
from django.urls import reverse

from processo_seletivo.convocacao.models import (
    Convocacao,
    DesfechoDaConvocacao,
    RenunciaSemEfeito,
)
from tests.fixtures.atendimento import pagina_da_pessoa
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.jornada_do_convocado import encerrar_o_processo
from tests.fixtures.renuncia import renuncia_de
from tests.fixtures.sorteio import LISTA_PPI, MARCO
from tests.interface.conftest import identificar
from tests.interface.test_conferencia_do_texto import _bloco, _campos_da_conferencia, _seguir

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def cenario(gestor, api_client, manager_headers, process_payload):
    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.publicar(*montado.chamar_nas_duas())
    return montado


@pytest.fixture
def renuncia(cenario):
    return renuncia_de(cenario.pessoa)


@pytest.fixture
def carlos(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def abrir(client, cenario, lista=LISTA_PPI):
    destino = reverse("interface:convocacao", args=[cenario.edital.id, MARCO])
    return client.get(destino, {"lista": lista} if lista else {}).content.decode()


def cartao(client, cenario, lista=LISTA_PPI):
    """Os atos da convocação, na página da pessoa (216)."""
    convocacao = Convocacao.objects.get(inscricao_id=cenario.pessoa, lista_id=lista)
    return (
        pagina_da_pessoa(client, convocacao)
        .split(f'id="convocacao-{convocacao.id}"')[1]
        .split("</article>")[0]
    )


def formulario(trecho, rota):
    achado = re.search(rf'<form method="post" action="([^"]*{rota})"(.*?)</form>', trecho, re.S)
    assert achado, rota
    return achado.group(1), dict(re.findall(r'name="([^"]+)" value="([^"]*)"', achado.group(2)))


def rota(cenario, nome, renuncia):
    return reverse(f"interface:{nome}", args=[cenario.edital.id, MARCO, renuncia.id])


class TestOCartao:
    def test_a_renuncia_e_o_proximo_passo_e_o_unico_ato(self, carlos, cenario, renuncia):
        trecho = cartao(carlos, cenario)

        assert "Renúncia à espera de registro" in trecho
        assert renuncia.protocolo in trecho
        assert "A vaga só fica livre depois do registro." in trecho
        assert "Conferir e registrar a renúncia" in trecho
        pagina = abrir(carlos, cenario)
        assert "<strong>0</strong>Com o prazo em curso" in pagina
        assert "<strong>1</strong>Com renúncia a registrar" in pagina
        assert "Tornar a renúncia sem efeito" in trecho
        # O registro vem com o passo que o pede; a exceção, no fim do cartão.
        assert trecho.index("Conferir e registrar") < trecho.index("<dt>Espécie</dt>")
        assert trecho.index("<dt>Espécie</dt>") < trecho.index("Tornar a renúncia sem efeito")
        # Os outros atos seriam recusados pelo comando: o cartão não os oferece.
        for ausente in ("Registrar desfecho", "Atestar fato externo", "Corrigir"):
            assert ausente not in trecho

    def test_quem_so_consulta_le_e_nao_registra(self, client, cenario, renuncia, seletor_ligado):
        identificar(client, "alba", ["auditor"])

        trecho = cartao(client, cenario)

        assert renuncia.protocolo in trecho
        assert "<form" not in trecho
        resposta = client.post(rota(cenario, "registrar-renuncia", renuncia), {"chave": "x"})
        assert resposta.status_code in (403, 404)
        assert not DesfechoDaConvocacao.objects.filter(renuncia=renuncia).exists()

    def test_o_indice_e_o_centro_do_edital_a_cobram(self, carlos, cenario, renuncia):
        assert "com renúncia à vaga à espera de registro" in abrir(carlos, cenario)

        centro = carlos.get(reverse("interface:detalhe", args=[cenario.edital.id])).content.decode()
        assert "Registrar a renúncia à vaga" in centro


class TestORegistro:
    def test_da_conferencia_ao_historico(self, carlos, cenario, renuncia):
        acao, campos = formulario(cartao(carlos, cenario), "registrar")

        pagina = _seguir(carlos, carlos.post(acao, campos))

        assert "O que muda com a renúncia" in pagina
        assert "fica livre uma vaga" in pagina
        # Só as listas em que ela concorre: a de PcD não é dela.
        quadro = pagina.split("Sai destas listas")[1].split("Convocações que se encerram")[0]
        assert "PPI" in quadro
        assert "PCD" not in quadro
        assert "convocá-la é outro ato" in pagina
        assert "Ninguém é convocado por este registro." in pagina
        # O que não se desfaz vem antes do que se confere.
        assert pagina.index("não pode ser desfeita pelo GPS") < pagina.index("<dt>Pessoa</dt>")
        assert "Complemento do fundamento (opcional)" in pagina
        assert not DesfechoDaConvocacao.objects.filter(renuncia=renuncia).exists()

        # A palavra é a do portal, e não "Desistência registrada" (T061).
        lido = _bloco(pagina)
        do_portal = "Renúncia registrada. A comissão registrou a sua renúncia. Você não ocupa mais"
        assert f"O que a pessoa lê primeiro {do_portal}" in lido
        assert "Desistência registrada" not in lido

        acao, campos = _campos_da_conferencia(pagina)
        pagina = _seguir(carlos, carlos.post(acao, {**campos, "etapa": "confirmar"}))

        trecho = " ".join(re.sub(r"<[^>]+>", " ", cartao(carlos, cenario)).split())
        assert "Situação Renúncia registrada Situação Renúncia registrada em" in trecho
        assert "Desfecho Desistência expressa, registrado em" in trecho
        assert "Aguardando documentação" not in trecho
        assert f"Renúncia {renuncia.protocolo} registrada." in pagina
        assert "Ela encerrou também 1 convocação desta pessoa" in pagina
        assert DesfechoDaConvocacao.objects.filter(renuncia=renuncia).count() == 2
        historico = carlos.get(
            reverse("interface:convocacao-historico", args=[cenario.edital.id, MARCO]),
            {"lista": LISTA_PPI},
        ).content.decode()
        assert historico.index("renúncia confirmada pela pessoa") < historico.index(
            "registrada por"
        )

    def test_o_complemento_escrito_na_conferencia_pede_nova_leitura(
        self, carlos, cenario, renuncia
    ):
        acao, campos = formulario(cartao(carlos, cenario), "registrar")
        acao, campos = _campos_da_conferencia(_seguir(carlos, carlos.post(acao, campos)))

        com_texto = {**campos, "complemento": "Confirmado por telefone.", "etapa": "confirmar"}
        pagina = _seguir(carlos, carlos.post(acao, com_texto))

        assert "O texto mudou desde a prévia" in pagina
        assert not DesfechoDaConvocacao.objects.filter(renuncia=renuncia).exists()
        acao, campos = _campos_da_conferencia(pagina)
        carlos.post(acao, {**campos, "etapa": "confirmar"})
        registrado = DesfechoDaConvocacao.objects.filter(renuncia=renuncia).first()
        assert registrado.fundamento.endswith("Confirmado por telefone.")

    def test_registrada_por_outra_aba_a_tela_diz_o_que_aconteceu(self, carlos, cenario, renuncia):
        from tests.fixtures.renuncia import registrar_a_renuncia

        acao, campos = formulario(cartao(carlos, cenario), "registrar")
        registrar_a_renuncia(cenario.gestor, renuncia)

        pagina = _seguir(carlos, carlos.post(acao, campos))

        assert "já foi registrada" in pagina


class TestSemEfeito:
    def decidir(self, client, cenario, **mudado):
        acao, campos = formulario(cartao(client, cenario), "sem-efeito")
        campos = {
            **campos,
            "hipotese": "NAO_RECONHECIDA",
            "motivo": "Não reconhece o pedido.",
            **mudado,
        }
        acao, campos = _campos_da_conferencia(_seguir(client, client.post(acao, campos)))
        return client.post(acao, {**campos, "etapa": "confirmar"})

    def test_a_convocacao_volta_e_a_pessoa_e_avisada(
        self, carlos, cenario, renuncia, django_capture_on_commit_callbacks
    ):
        mail.outbox.clear()

        with django_capture_on_commit_callbacks(execute=True):
            resposta = self.decidir(carlos, cenario)
        _seguir(carlos, resposta)

        assert RenunciaSemEfeito.objects.get().renuncia == renuncia
        [aviso] = mail.outbox
        assert aviso.subject.startswith("A sua convocação voltou a valer")
        assert "Não reconhece o pedido." not in aviso.body
        trecho = cartao(carlos, cenario)
        assert "Registrar desfecho" in trecho

    def test_sem_hipotese_nada_se_decide(self, carlos, cenario, renuncia):
        pagina = _seguir(carlos, self.decidir(carlos, cenario, hipotese=""))

        assert "Escolha por que a renúncia não tem efeito." in pagina
        assert not RenunciaSemEfeito.objects.exists()


def test_o_processo_encerrado_deixa_a_renuncia_no_historico(carlos, cenario, renuncia):
    encerrar_o_processo(cenario.edital)

    historico = carlos.get(
        reverse("interface:convocacao-historico", args=[cenario.edital.id, MARCO]),
        {"lista": LISTA_PPI},
    ).content.decode()

    assert "Processo encerrado sem registro da renúncia." in historico


def test_a_trilha_do_edital_diz_os_atos_em_palavras(client, cenario, renuncia, seletor_ligado):
    """FR-11270: o código da operação não aparece para quem audita."""
    from tests.fixtures.renuncia import tornar_sem_efeito

    tornar_sem_efeito(cenario.gestor, renuncia)
    identificar(client, "alba", ["auditor"])

    pagina = client.get(reverse("interface:auditoria", args=[cenario.edital.id])).content.decode()

    assert "Renúncia à vaga confirmada pela pessoa convocada" in pagina
    assert "Renúncia à vaga tornada sem efeito" in pagina
    assert "CONVOCACAO_RENUNCIA" not in pagina
