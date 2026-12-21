"""Versão nova, retirada e reconstrução de um modelo de referência do GPS (201, US2).

A regra constitucional — instâncias incorporadas preservam independência e versão — aplicada a uma
origem que muda a cada entrega. Com um catálogo de teste em que o modelo sintético ganha uma
versão 2 (SC-4203, SC-4204, SC-4210).
"""

import shutil
from dataclasses import replace
from datetime import date

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import modelos_de_referencia as servico
from processo_seletivo.editais.referencia import catalogo
from processo_seletivo.editais.referencia.catalogo import Catalogo
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.domain import elevacao
from processo_seletivo.publicacoes.domain.elevacao import VERSAO_DE_ORIGEM, elevar
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_sha256
from tests import referencia_sintetica as sintetico
from tests.conftest import ator_institucional
from tests.fixtures.modelos_de_edital import ELABORADORA, _criar_edital, aplicar_referencia

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

NOME_NOVO = "Seleção sintética de teste, revista"


@pytest.fixture
def ator():
    return ator_institucional(*ELABORADORA)


@pytest.fixture
def com_duas_versoes(tmp_path):
    """A versão 1 de sempre e uma 2 que muda o texto da seção — as duas no registro e no disco."""
    raiz = tmp_path / "modelos"
    shutil.copytree(sintetico.RAIZ, raiz)

    def texto_novo(dados):
        secao = next(s for s in dados["conteudo"]["sections"] if s["key"] == "inscricao")
        secao["content"] = secao["content"].replace("no período", "durante o período")

    com_a_2 = sintetico.catalogo_alterado(raiz, texto_novo, numero=2)
    v2 = com_a_2.modelo(sintetico.CHAVE).versao(2)
    modelo = replace(sintetico.MODELO, nome=NOME_NOVO, atual=2, versoes=(sintetico.VERSAO, v2))
    return Catalogo((modelo,), raiz)


def evento_de(edital):
    return RegistroAuditoria.objects.get(operation=servico.OPERACAO, aggregate_id=edital.id)


def test_a_versao_nova_nao_muda_o_derivado_da_anterior_e_a_seguinte_a_entrega(
    catalogo_sintetico, vazio_sem_publicado, api_client, ator, com_duas_versoes, monkeypatch
):
    derivado = aplicar_referencia(vazio_sem_publicado, ator)
    conteudo_antes = edital_snapshot(derivado)
    evento_antes = evento_de(derivado)

    monkeypatch.setattr(catalogo, "atual", lambda: com_duas_versoes)
    assert com_duas_versoes.problemas() == []

    derivado.refresh_from_db()
    assert edital_snapshot(derivado) == conteudo_antes
    evento = evento_de(derivado)
    assert (evento.detalhe, evento.reason) == (evento_antes.detalhe, evento_antes.reason)
    assert evento.detalhe["versao_do_modelo"] == 1
    assert evento.detalhe["nome"] == sintetico.MODELO.nome

    outro = _criar_edital(api_client, "cefor", "PS-2027-203", "203", "outro-vazio-0001")
    aplicar_referencia(outro, ator, idem="ref-v2")
    assert evento_de(outro).detalhe["versao_do_modelo"] == 2
    assert evento_de(outro).detalhe["nome"] == NOME_NOVO
    assert servico.aplicacoes_do_modelo_de_referencia(sintetico.CHAVE, versao=1).count() == 1
    assert servico.aplicacoes_do_modelo_de_referencia(sintetico.CHAVE, versao=2).count() == 1


def test_o_modelo_retirado_deixa_de_ser_oferecido_e_o_derivado_continua_explicavel(
    catalogo_sintetico, vazio_sem_publicado, ator, monkeypatch
):
    derivado = aplicar_referencia(vazio_sem_publicado, ator)
    retirado = sintetico.catalogo_sintetico(replace(sintetico.MODELO, atual=None))
    monkeypatch.setattr(catalogo, "atual", lambda: retirado)

    assert servico.oferecidos() == []
    evento = evento_de(derivado)
    _, resumo = servico.reconstruir(evento)
    assert resumo == evento.detalhe["resumo_aplicado"]


def test_o_resumo_do_evento_corresponde_a_exatamente_uma_versao_do_catalogo(
    catalogo_sintetico, vazio_sem_publicado, api_client, ator, com_duas_versoes, monkeypatch
):
    """SC-4204."""
    aplicar_referencia(vazio_sem_publicado, ator)
    monkeypatch.setattr(catalogo, "atual", lambda: com_duas_versoes)
    outro = _criar_edital(api_client, "cefor", "PS-2027-203", "203", "outro-vazio-0001")
    aplicar_referencia(outro, ator, idem="ref-v2")

    resumos = {
        (modelo.chave, versao.numero): versao.resumo_do_conteudo
        for modelo in com_duas_versoes.modelos
        for versao in modelo.versoes
    }
    for evento in RegistroAuditoria.objects.filter(operation=servico.OPERACAO):
        achadas = [par for par, resumo in resumos.items() if resumo == evento.detalhe["resumo"]]
        assert achadas == [(evento.detalhe["chave"], evento.detalhe["versao_do_modelo"])]
        _, resumo = servico.reconstruir(evento)
        assert resumo == evento.detalhe["resumo_aplicado"]


def test_a_reconstrucao_confere_mesmo_depois_de_um_degrau_novo_de_esquema(
    catalogo_sintetico, vazio_sem_publicado, ator, monkeypatch
):
    """SC-4210: uma entrega com um degrau novo não muda o que a aplicação antiga reconstrói."""
    derivado = aplicar_referencia(vazio_sem_publicado, ator, ancora=date(2027, 6, 1))
    evento = evento_de(derivado)

    monkeypatch.setitem(elevacao.DEGRAUS_DE_EVENTO, SCHEMA_VERSION + 1, {"degrauFicticio": None})
    monkeypatch.setattr(
        elevacao, "VERSOES_ELEVAVEIS", frozenset(range(VERSAO_DE_ORIGEM, SCHEMA_VERSION + 2))
    )

    _, resumo = servico.reconstruir(evento)
    assert resumo == evento.detalhe["resumo_aplicado"]
    # A contraprova: elevar até o degrau novo daria outro conteúdo — o limite é o que reconstrói.
    _, sem_o_limite = servico.reconstruir(evento, ate=SCHEMA_VERSION + 1)
    assert sem_o_limite != evento.detalhe["resumo_aplicado"]


def test_a_reconstrucao_recusa_o_arquivo_que_nao_e_o_lancado(
    catalogo_sintetico, vazio_sem_publicado, ator, tmp_path, monkeypatch
):
    derivado = aplicar_referencia(vazio_sem_publicado, ator)
    raiz = tmp_path / "modelos"
    shutil.copytree(sintetico.RAIZ, raiz)
    caminho = raiz / sintetico.CHAVE / "v1.json"
    caminho.write_bytes(caminho.read_bytes() + b" ")
    monkeypatch.setattr(catalogo, "atual", lambda: sintetico.catalogo_sintetico(raiz=raiz))

    with pytest.raises(servico.ReconstrucaoImpossivel):
        servico.reconstruir(evento_de(derivado))


def test_o_conteudo_aplicado_e_o_arquivo_elevado_e_deslocado(
    catalogo_sintetico, vazio_sem_publicado, ator
):
    from processo_seletivo.editais.domain import referencia

    derivado = aplicar_referencia(vazio_sem_publicado, ator, ancora=date(2027, 6, 1))
    conteudo, resumo = servico.reconstruir(evento_de(derivado))
    esperado = referencia.deslocar(
        elevar(sintetico.arquivo()["conteudo"]), ancora_id=sintetico.ANCORA, data=date(2027, 6, 1)
    )
    assert conteudo == esperado
    assert resumo == canonical_sha256(esperado)
