"""Todos os papéis de uma pessoa na unidade, numa operação (254).

O que a concessão já garantia — motivo, autoconcessão, papel de acesso, pessoa inativa, unidade do
formulário — continua em `test_telas_de_acesso.py`, pelo mesmo caminho.
"""

import threading

import pytest
from django.db import connection, connections
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.interface import acessos as telas
from processo_seletivo.seguranca import acessos as catalogo
from processo_seletivo.seguranca.application import acessos, suspensao_na_unidade
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.seguranca.models import RevogacaoDeVinculo, Vinculo
from processo_seletivo.shared.api.problems import DomainError
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = pytest.mark.django_db


@pytest.fixture
def bea():
    return pessoa("bea", nome="Beatriz Prado", email="beatriz.prado@ifes.edu.br")


@pytest.fixture
def admin(client, provedor):
    alguem = pessoa("admin", nome="Carlos Admin", email="carlos@ifes.edu.br")
    vincular(alguem, "cefor", catalogo.ADMINISTRADOR_DE_ACESSOS)
    entrar(client, "admin", nome="Carlos Admin", email="carlos@ifes.edu.br")
    return alguem


def _enviar(client, alvo, papeis, tinha=(), acao="confirmar", motivo="Portaria nº 123/2026"):
    return client.post(
        reverse("interface:acessos-pessoa-papeis", args=[alvo.username]),
        {
            "acao": acao,
            "unidade": "cefor",
            "papel": list(papeis),
            "tinha": list(tinha),
            "motivo": motivo,
        },
    )


def _tem(alguem):
    return acessos.papeis_vigentes(alguem.pk, "cefor")


def test_tres_papeis_numa_operacao_com_um_vinculo_e_um_evento_para_cada(client, admin, bea):
    papeis = ["elaborador", "homologador", "julgador"]
    corpo = _enviar(client, bea, papeis, acao="conferir").content.decode()
    assert "Confirmar as 3 alterações" in corpo
    assert not Vinculo.objects.filter(pessoa=bea).exists()

    assert _enviar(client, bea, papeis).status_code == 302

    assert _tem(bea) == papeis
    eventos = RegistroAuditoria.objects.filter(operation="ACESSO_CONCEDER")
    assert eventos.count() == 3
    assert {e.reason for e in eventos} == {"Portaria nº 123/2026"}
    assert len({e.correlation_id for e in eventos}) == 1


def test_inclui_e_retira_na_mesma_conferencia_e_nao_toca_o_que_fica(client, admin, bea):
    fica = vincular(bea, "cefor", "elaborador")
    sai = vincular(bea, "cefor", "julgador")
    tinha = ["elaborador", "julgador"]
    corpo = _enviar(client, bea, ["elaborador", "publicador"], tinha, "conferir").content.decode()
    passa, resto = corpo.split("Deixa de ter")
    deixa, continua = resto.split("Continua com")
    assert "Publicador" in passa and "Julgador de recursos" in deixa
    assert "Elaborador" in continua.split("</dd>")[0]

    _enviar(client, bea, ["elaborador", "publicador"], tinha)

    assert _tem(bea) == ["elaborador", "publicador"]
    assert not RevogacaoDeVinculo.objects.filter(vinculo=fica).exists()
    assert RevogacaoDeVinculo.objects.get(vinculo=sai).motivo == "Portaria nº 123/2026"


def test_se_um_papel_e_recusado_nenhum_e_gravado(client, admin, bea, monkeypatch):
    vincular(bea, "cefor", "julgador")
    original = acessos.conceder

    def falha_no_segundo(ator, *, papel, **resto):
        if papel == "homologador":
            raise DomainError("recusa_de_teste", "Recusado no meio.", 409)
        return original(ator, papel=papel, **resto)

    monkeypatch.setattr(acessos, "conceder", falha_no_segundo)
    resposta = _enviar(client, bea, ["elaborador", "homologador"], ["julgador"])

    assert resposta.status_code == 409
    assert _tem(bea) == ["julgador"]
    assert not RegistroAuditoria.objects.filter(operation="ACESSO_CONCEDER").exists()


def test_o_papel_que_outra_pessoa_concedeu_no_meio_tempo_nao_e_retirado(client, admin, bea):
    """A página foi aberta sem papel nenhum; outra pessoa concedeu Publicador antes do envio."""
    vincular(bea, "cefor", "publicador")

    for acao in ("conferir", "confirmar"):
        resposta = _enviar(client, bea, ["elaborador"], acao=acao)
        corpo = resposta.content.decode()
        assert resposta.status_code == 409
        assert "mudaram depois que você abriu" in corpo
        # Volta ao formulário com o que vale agora, e não com a marca que retiraria o Publicador.
        assert 'name="tinha" value="publicador"' in corpo
        assert 'id="papel-publicador" name="papel" value="publicador" checked' in corpo
    assert _tem(bea) == ["publicador"]


@pytest.mark.django_db(transaction=True)
def test_duas_alteracoes_simultaneas_gravam_uma(provedor, bea):
    if connection.vendor != "postgresql":
        pytest.skip("a trava da pessoa só existe no PostgreSQL")
    ator = Actor("pessoa-admin", "cefor", frozenset({catalogo.GERIR}))
    largada, desfechos = threading.Barrier(2, timeout=5), []

    def alterar(papel):
        try:
            largada.wait()
            acessos.alterar_papeis(
                ator,
                pessoa=bea,
                escopo="cefor",
                papeis={papel},
                tinha=set(),
                motivo="corrida",
                now=timezone.now(),
            )
            desfechos.append("gravou")
        except DomainError as recusa:
            desfechos.append(recusa.code)
        finally:
            connections.close_all()

    linhas = [threading.Thread(target=alterar, args=(p,)) for p in ("elaborador", "publicador")]
    for linha in linhas:
        linha.start()
    for linha in linhas:
        linha.join(timeout=10)

    assert sorted(desfechos) == ["acesso_mudou", "gravou"]
    assert len(_tem(bea)) == 1


def test_sem_mudanca_nada_e_gravado(client, admin, bea):
    vincular(bea, "cefor", "elaborador")
    resposta = _enviar(client, bea, ["elaborador"], ["elaborador"])
    assert resposta.status_code == 422
    assert "Nada mudou" in resposta.content.decode()


def test_quem_esta_suspenso_na_unidade_nao_ganha_papel_mas_pode_perder(client, admin, bea):
    vincular(bea, "cefor", "elaborador")
    suspensao_na_unidade.suspender(
        Actor(admin.username, "cefor", frozenset({catalogo.GERIR})),
        pessoa=bea,
        motivo="apuração",
        now=timezone.now(),
    )
    assert _enviar(client, bea, ["elaborador", "gestor"], ["elaborador"]).status_code == 409
    assert _enviar(client, bea, [], ["elaborador"]).status_code == 302
    assert _tem(bea) == []


def test_voltar_e_corrigir_conserva_as_marcas(client, admin, bea):
    corpo = _enviar(client, bea, ["elaborador", "gestor"], acao="corrigir").content.decode()
    assert corpo.count(" checked") == 2
    assert not Vinculo.objects.filter(pessoa=bea).exists()


def test_a_conferencia_avisa_quando_a_pessoa_fecha_a_cadeia_do_edital(client, admin, bea):
    frase = "outra pessoa participa"
    dois = _enviar(client, bea, ["elaborador", "homologador"], acao="conferir").content.decode()
    tres = _enviar(
        client, bea, ["elaborador", "homologador", "publicador"], acao="conferir"
    ).content.decode()
    assert frase not in dois
    assert frase in tres


def test_quem_nao_gere_acessos_nao_abre_nem_envia(client, provedor, bea):
    gestora = pessoa("gestora", nome="Gina")
    vincular(gestora, "cefor", "gestor")
    entrar(client, "gestora", nome="Gina")
    rota = reverse("interface:acessos-pessoa-papeis", args=[bea.username])
    assert client.get(rota).status_code == 403
    assert _enviar(client, bea, ["gestor"]).status_code == 403


def test_a_propria_pessoa_nao_tem_como_alterar_o_acesso(client, admin):
    rota = reverse("interface:acessos-pessoa-papeis", args=[admin.username])
    assert client.get(rota)["Location"] == reverse(
        "interface:acessos-pessoa", args=[admin.username]
    )
    assert rota not in client.get(reverse("interface:acessos")).content.decode()


def test_a_lista_tem_uma_linha_por_pessoa_e_se_le_por_papel(client, admin, bea):
    for papel in ("elaborador", "homologador", "julgador"):
        vincular(bea, "cefor", papel)
    por_pessoa = client.get(reverse("interface:acessos")).content.decode()
    tabela = por_pessoa.split('id="quem-tem-papel"')[1].split("</section>")[0]
    assert tabela.count("Beatriz Prado</a>") == 1
    assert "Elaborador, Homologador, Julgador de recursos" in tabela

    por_papel = client.get(reverse("interface:acessos"), {"ver": "papel"}).content.decode()
    tabela = por_papel.split('id="quem-tem-papel"')[1].split("</section>")[0]
    assert tabela.count("Beatriz Prado</a>") == 3
    assert "Ninguém" in tabela.split("Publicador")[1].split("</tr>")[0]
    assert "Administrador de acessos da unidade" in tabela


def test_todo_papel_concedivel_esta_em_um_grupo_e_em_um_so():
    agrupados = [chave for _, chaves in telas.GRUPOS_DE_PAPEIS for chave in chaves]
    assert sorted(agrupados) == sorted(papel["chave"] for papel in telas.UNIDADE.papeis())
