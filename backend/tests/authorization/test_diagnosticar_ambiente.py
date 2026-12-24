"""Quem alcança o diagnóstico do ambiente: o Administrador institucional, e só ele (223).

A matriz de quem **não** pode, em cada caso de uso, chamado sem tela (FR-12502, SC-6105): a recusa
é da aplicação, e a tela é a segunda barreira. E a permissão não abre nada além disto (FR-12500).
"""

import uuid

import pytest
from django.core import mail

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico.application import (
    acesso,
    mensagem_de_teste,
    pagina,
    relatorio,
    verificacao_pedida,
)
from processo_seletivo.diagnostico.domain import degraus
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico, MensagemDeTeste
from processo_seletivo.interface import identidade
from processo_seletivo.seguranca.acessos import (
    ADMINISTRADOR_INSTITUCIONAL,
    ESCOPO_INSTITUCIONAL,
    PAPEIS_DE_ACESSO,
    PAPEIS_INSTITUCIONAIS,
)
from processo_seletivo.seguranca.application.acessos import catalogo
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.api.problems import DomainError

pytestmark = [pytest.mark.django_db, pytest.mark.authorization]


def _atores_sem_a_base():
    """Todo papel do sistema que não é o institucional, no escopo onde ele age; mais os dois casos
    do institucional fora do lugar: a permissão em escopo de unidade, e o escopo sem ela."""
    atores = {}
    for papel, (_, permissoes) in identidade.PAPEIS.items():
        atores[papel] = Actor(f"pessoa-{papel}", "cefor", frozenset(permissoes))
    for papel, (_, permissoes) in PAPEIS_DE_ACESSO.items():
        atores[papel] = Actor(f"pessoa-{papel}", "cefor", frozenset(permissoes))
    atores["institucional-em-unidade"] = Actor(
        "pessoa-institucional", "cefor", frozenset({acesso.PERMISSAO})
    )
    atores["institucional-sem-a-permissao"] = Actor(
        "pessoa-unidades",
        ESCOPO_INSTITUCIONAL,
        frozenset({"unidade:administrar", "assistente:habilitar", "modelo:curar"}),
    )
    return atores


ATORES = _atores_sem_a_base()


def _nao_compor(*args, **kwargs):
    raise AssertionError("a recusa vem antes de compor o relatório")


CASOS = {
    "ler": lambda ator: pagina.ler(ator),
    "resposta_do_gesto": lambda ator: pagina.resposta_do_gesto(ator, "verificado"),
    "pedir_a_verificacao": lambda ator: verificacao_pedida.pedir(ator),
    "conferir_a_mensagem": lambda ator: mensagem_de_teste.conferir(ator),
    "enviar_a_mensagem": lambda ator: mensagem_de_teste.enviar(ator),
    "informar_o_recebimento": lambda ator: mensagem_de_teste.informar_recebimento(
        ator, uuid.uuid4(), degraus.CAIXA_DE_ENTRADA
    ),
    "emitir_o_relatorio": lambda ator: relatorio.emitir(ator, _nao_compor),
}


@pytest.mark.parametrize("papel", sorted(ATORES))
@pytest.mark.parametrize("caso", sorted(CASOS))
def test_cada_caso_de_uso_recusa_sem_a_permissao(papel, caso):
    """FR-12502, SC-6105: recusa explicada (403), antes de ler, executar, enviar ou gravar."""
    with pytest.raises(DomainError) as recusa:
        CASOS[caso](ATORES[papel])

    assert (recusa.value.code, recusa.value.status) == ("forbidden", 403)
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not MensagemDeTeste.objects.exists()
    assert not RegistroAuditoria.objects.exists()
    assert mail.outbox == []


GESTOS = sorted(set(CASOS) - {"ler", "resposta_do_gesto"})


@pytest.mark.parametrize("caso", GESTOS)
def test_o_ator_sem_pessoa_nao_pratica_gesto_nenhum(caso):
    """FR-12503: a permissão e o escopo não bastam — os gestos são de uma pessoa da entrada
    institucional. O ator da demonstração, que não é ninguém no registro, é recusado no caso de
    uso, com a explicação, e não só na view."""
    de_demonstracao = Actor("ana.gestora", ESCOPO_INSTITUCIONAL, frozenset({acesso.PERMISSAO}))
    sem_registro = Actor(
        f"pessoa-{uuid.uuid4()}", ESCOPO_INSTITUCIONAL, frozenset({acesso.PERMISSAO})
    )
    for ator in (de_demonstracao, sem_registro):
        with pytest.raises(DomainError) as recusa:
            CASOS[caso](ator)

        assert recusa.value.code == acesso.SO_ENTRADA_INSTITUCIONAL
        assert recusa.value.status == 403
        assert "entrada institucional" in recusa.value.detail
    assert not ExecucaoDoDiagnostico.objects.exists()
    assert not MensagemDeTeste.objects.exists()
    assert not RegistroAuditoria.objects.exists()


def test_a_grafia_da_permissao_e_a_mesma():
    """`seguranca/acessos.py` a escreve por extenso, como o `PAPEIS` escreve as dele."""
    assert acesso.PERMISSAO == "ambiente:diagnosticar"
    assert acesso.PERMISSAO in PAPEIS_INSTITUCIONAIS[ADMINISTRADOR_INSTITUCIONAL][1]


def test_nenhum_outro_papel_tem_a_permissao():
    """FR-12500: nem papel de unidade, nem papel do seletor de demonstração, e nenhum papel novo."""
    com_a_permissao = [
        papel for papel, (_, permissoes) in catalogo().items() if acesso.PERMISSAO in permissoes
    ]
    assert com_a_permissao == [ADMINISTRADOR_INSTITUCIONAL]
    assert list(PAPEIS_INSTITUCIONAIS) == [ADMINISTRADOR_INSTITUCIONAL]


def test_a_permissao_nao_conduz_certame():
    """FR-12562: diagnosticar não é operar — nada de Processo, Edital, inscrição ou resultado."""
    assert acesso.PERMISSAO.split(":")[0] == "ambiente"
    operacionais = {"processo", "edital", "resultado", "inscricao", "convocacao", "publicacao"}
    permissoes = PAPEIS_INSTITUCIONAIS[ADMINISTRADOR_INSTITUCIONAL][1]
    assert not {p for p in permissoes if p.split(":")[0] in operacionais}
