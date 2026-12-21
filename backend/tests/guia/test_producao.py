"""Nenhum tutorial de funcionalidade desligada em produção (203, FR-10715, FR-10716, `D-003`).

"Desligada em produção" é o valor que produção dá com o ambiente mínimo — o mesmo com que a suíte
prova que produção não sobe insegura. Sem banco: a carga roda num subprocesso (R-005).
"""

import dataclasses

import pytest
from django.conf import settings

from tests.guia import conferencia, producao
from tests.guia.test_catalogo import DEMONSTRATIVOS, TODOS
from tests.test_configuracao_producao import AMBIENTE_MINIMO


@pytest.mark.parametrize("tutorial", TODOS, ids=lambda t: t.id)
def test_a_configuracao_declarada_esta_ligada_em_producao(tutorial):
    """FR-10715, SC-4501."""
    assert conferencia.configuracao_de_producao(tutorial) == []


def test_comunicados_e_suspensao_estao_ligados_em_producao_e_o_video_nao():
    """A liberação de 17/12 ligou os dois em produção; o vídeo continua só do desenvolvimento."""
    assert not producao.desligada_em_producao("COMUNICADOS_DO_EDITAL")
    assert not producao.desligada_em_producao("SUSPENSAO_DAS_INSCRICOES")
    assert producao.desligada_em_producao("VERIFICACAO_POR_VIDEO")
    assert producao.desligada_em_producao("ASSISTENTE_NA_PAGINA_DO_EDITAL")
    assert producao.desligada_em_producao("CONFIGURACAO_QUE_NAO_EXISTE")


def test_o_tutorial_que_depende_do_desligado_reprova():
    (demonstrativo,) = DEMONSTRATIVOS
    preso = dataclasses.replace(demonstrativo, requer_configuracao=("VERIFICACAO_POR_VIDEO",))
    assert conferencia.configuracao_de_producao(preso) == [
        "decidir-recurso-demonstrativo: depende de VERIFICACAO_POR_VIDEO, desligada em produção"
    ]


def test_toda_excecao_e_uma_configuracao_com_motivo():
    """R-005: a exceção é configuração que a conferência deixa de exercer; por isso, escrita."""
    valores = producao.valores_de_producao()
    for nome, motivo in producao.EXCECOES.items():
        assert nome in valores or hasattr(settings, nome), nome
        assert len(motivo) > 20, nome


#: O ambiente mínimo é do teste de boot (`tests/test_configuracao_producao.py`), e o "valor de
#: produção" do Guia depende dele: uma chave de funcionalidade posta lá ligaria em "produção" o que
#: produção não liga sozinha. Por isso as chaves dele se prendem à infraestrutura, pelo prefixo,
#: cada um com o motivo (achado 6 do code review do #671).
INFRAESTRUTURA = {
    "API_": "a autenticação da API",
    "ARQUIVOS_": "onde ficam os arquivos dos candidatos",
    "DB_": "a conexão com o banco",
    "DEFAULT_FROM_EMAIL": "o remetente do correio",
    "DJANGO_": "a chave, os hosts e o backend do correio",
    "EMAIL_": "o servidor do correio",
    "GESTAO_PROVEDOR_": "o provedor da entrada institucional",
    "GESTAO_SESSAO_": "os prazos da sessão da gestão",
    "LDAP_IFES_": "o diretório institucional",
    "PORTAL_ATENDIMENTO": "o contato de atendimento que duas telas citam",
    "PORTAL_ATRAS_DE_PROXY": "a topologia da rede",
}


def test_o_ambiente_minimo_so_tem_infraestrutura():
    fora = [
        chave
        for chave in AMBIENTE_MINIMO
        if not any(chave.startswith(prefixo) for prefixo in INFRAESTRUTURA)
    ]
    assert not fora, f"chave que não é infraestrutura no ambiente mínimo de produção: {fora}"


def test_a_marca_de_producao_entra_na_conferencia():
    """Achado C1: `AMBIENTE_DE_PRODUCAO` decide conteúdo da gestão, e não é exceção."""
    assert "AMBIENTE_DE_PRODUCAO" not in producao.EXCECOES
    assert producao.diferencas()["AMBIENTE_DE_PRODUCAO"] is True
