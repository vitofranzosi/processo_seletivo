"""A leitura da página "Diagnóstico do ambiente" (223, FR-12506 a FR-12524, FR-12532 a FR-12536).

O caso de uso `pagina.ler`, chamado sem tela: só lê, mostra o que a `222` consolidou sem refazer a
conta, traz o catálogo inteiro e diz o que pesa. Os estados são gravados como a `222` os gravaria
(`tests/fixtures/diagnostico.py`), e não executados.
"""

from datetime import timedelta

import pytest
from django.apps import apps
from django.core import mail
from django.utils import timezone

from processo_seletivo.diagnostico import catalogo
from processo_seletivo.diagnostico.application import leitura, pagina
from processo_seletivo.diagnostico.domain import degraus, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico
from tests.fixtures.diagnostico import (
    administradora,
    ator_de,
    gravar_execucao,
    gravar_mensagem,
)

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

FALHA_DO_DESPACHO = (nomes.FALHA, "O despacho dos avisos não roda há 42 minutos.")
SEM_RESTAURACAO = (nomes.NAO_VERIFICADO, "Não há registro de teste de restauração.")


@pytest.fixture
def ines():
    return administradora()


@pytest.fixture
def ator(ines):
    return ator_de(ines)


def _contagem_de_tudo():
    """Quantas linhas tem cada tabela do sistema — o certame, a trilha, o diagnóstico, tudo."""
    return {
        modelo._meta.label: modelo._default_manager.count()
        for modelo in apps.get_models()
        if not modelo._meta.proxy and modelo._meta.managed
    }


def _codigos_da_pagina(dados):
    dos_grupos = [linha["codigo"] for grupo in dados["grupos"] for linha in grupo["linhas"]]
    dos_degraus = [d["codigo"] for d in dados["degraus"]["lista"] if d.get("codigo")]
    da_infra = [linha["codigo"] for linha in dados["infraestrutura"]]
    return [*dos_grupos, *dos_degraus, *da_infra]


# --- A página só lê -------------------------------------------------------------------------------


def test_cem_aberturas_nao_executam_nao_enviam_e_nao_gravam(ator, ines):
    """FR-12506, SC-6101: nem execução, nem mensagem, nem trilha, nem tabela do certame."""
    gravar_execucao({"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO})
    gravar_mensagem(ines)
    antes = _contagem_de_tudo()

    for _ in range(100):
        pagina.ler(ator, endereco_publico="selecao.exemplo.test")
        pagina.resposta_do_gesto(ator, "verificado")

    assert _contagem_de_tudo() == antes
    assert mail.outbox == []


# --- O que a 222 consolidou, sem refazer a conta --------------------------------------------------

CASOS_DE_CONSOLIDACAO = {
    "tudo operacional": {},
    "uma crítica em falha": {"rotina-despacho-dos-avisos": FALHA_DO_DESPACHO},
    "crítica sem evidência": {"evidencia-restauracao": SEM_RESTAURACAO},
    "só ressalvas": {"fila-dos-avisos": nomes.ATENCAO, "fonte-do-sorteio": nomes.NAO_VERIFICADO},
    "falha e sem evidência": {
        "correio-conexao": nomes.FALHA,
        "evidencia-backup": nomes.NAO_VERIFICADO,
        "diretorio-institucional": nomes.NAO_CONFIGURADO,
    },
    "o que não se aplica": {"rotina-eventos-de-conversao": nomes.NAO_SE_APLICA},
    "importante em falha": {"base-de-cep": nomes.FALHA},
}


@pytest.mark.parametrize("caso", sorted(CASOS_DE_CONSOLIDACAO))
def test_o_veredito_e_as_capacidades_da_pagina_sao_os_do_registro(ator, caso):
    """FR-12507, SC-6102: a página e a saída do comando dizem a mesma coisa, caso a caso."""
    execucao = gravar_execucao(CASOS_DE_CONSOLIDACAO[caso])

    dados = pagina.ler(ator)

    assert dados["veredito"]["codigo"] == execucao.veredito
    assert [c["codigo"] for c in dados["capacidades"]] == [c for c, _, _ in catalogo.CAPACIDADES]
    do_registro = {c["codigo"]: c["situacao"] for c in execucao.capacidades}
    da_pagina = {
        c["codigo"]: pagina._CLASSE_DA_CAPACIDADE[do_registro[c["codigo"]]]
        for c in dados["capacidades"]
    }
    assert {c["codigo"]: c["situacao"] for c in dados["capacidades"]} == da_pagina
    # O que determina cada capacidade é a lista da consolidação, com a âncora de cada linha.
    pesam = {c["codigo"]: c["pesam"] for c in execucao.capacidades}
    for capacidade in dados["capacidades"]:
        assert [v["codigo"] for v in capacidade["determinam"]] == pesam[capacidade["codigo"]]


def test_o_comprometido_nomeia_as_falhas_e_depois_as_criticas_sem_evidencia(ator):
    """FR-12512, FR-12513: o que pesa é nomeado, e o que está bom não muda o resultado."""
    gravar_execucao(
        {
            "evidencia-restauracao": SEM_RESTAURACAO,
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "fila-dos-avisos": nomes.ATENCAO,
        }
    )

    veredito = pagina.ler(ator)["veredito"]

    assert (veredito["codigo"], veredito["titulo"]) == (nomes.COMPROMETIDO, "Ambiente comprometido")
    assert [(v["codigo"], v["especie"]) for v in veredito["pesam"]] == [
        ("rotina-despacho-dos-avisos", pagina.EM_FALHA),
        ("evidencia-restauracao", pagina.SEM_EVIDENCIA),
    ]
    assert veredito["pesam"][0]["evidencia"] == FALHA_DO_DESPACHO[1]
    assert veredito["operacionais"] == 23


def test_cada_veredito_tem_o_titulo_dele_e_o_que_pesa(ator):
    gravar_execucao({"fila-dos-avisos": nomes.ATENCAO})
    ressalvas = pagina.ler(ator)["veredito"]
    assert ressalvas["titulo"] == "Ambiente pronto, com ressalvas"
    assert [(v["codigo"], v["especie"]) for v in ressalvas["pesam"]] == [
        ("fila-dos-avisos", pagina.RESSALVA)
    ]
    # Sem falha crítica, a frase das operacionais não aparece: ela só existe para esse caso.
    assert ressalvas["operacionais"] == 0

    gravar_execucao({"evidencia-restauracao": SEM_RESTAURACAO})
    sem_evidencia = pagina.ler(ator)["veredito"]
    assert sem_evidencia["titulo"] == "Prontidão não comprovada"
    assert [v["especie"] for v in sem_evidencia["pesam"]] == [pagina.SEM_EVIDENCIA]

    gravar_execucao()
    pronto = pagina.ler(ator)["veredito"]
    assert (pronto["titulo"], pronto["pesam"]) == ("Ambiente pronto", [])


def test_sem_execucao_o_veredito_e_nao_comprovado_e_as_oito_capacidades_aparecem(ator):
    """FR-12514, FR-12515, UX-3813: nada foi verificado, e a página diz qual é o primeiro passo."""
    dados = pagina.ler(ator)

    assert dados["veredito"]["codigo"] == nomes.NAO_COMPROVADO
    assert dados["veredito"]["sem_execucao"] is True
    assert len(dados["capacidades"]) == 8
    assert {c["rotulo"] for c in dados["capacidades"]} == {"Não comprovada"}
    assert dados["contagem"] == ""
    assert dados["infraestrutura"] == []
    # Os degraus continuam lá: a mensagem de teste não depende de execução nenhuma.
    assert [g["nome"] for g in dados["grupos"]] == [catalogo.G_CORREIO]
    assert [d["numero"] for d in dados["degraus"]["lista"]] == [1, 2, 3, 4, 5]


# --- O catálogo inteiro, na ordem do comando ------------------------------------------------------


def test_nenhuma_verificacao_do_catalogo_e_omitida(ator):
    """FR-12518: as 26, nem a que "não se aplica" fica de fora, e cada uma aparece uma vez só."""
    gravar_execucao({"rotina-eventos-de-conversao": nomes.NAO_SE_APLICA})

    dados = pagina.ler(ator)

    codigos = _codigos_da_pagina(dados)
    assert sorted(codigos) == sorted(v.codigo for v in catalogo.VERIFICACOES)
    assert len(codigos) == len(set(codigos)) == 26
    assert [g["nome"] for g in dados["grupos"]] == [
        g for g in catalogo.GRUPOS if g != catalogo.G_INFRA
    ]
    assert dados["contagem"] == "26 verificações: 25 operacionais e 1 que não se aplica."


def test_antes_da_primeira_completa_o_que_nunca_rodou_e_nao_verificado_e_pesa(ator):
    """FR-12518, e a mudança que a 223 pediu à leitura da 222: a contínua não roda as três
    verificações pesadas, e sem resultado elas não pesavam — a leitura dizia "pronto" de um
    ambiente em que a integridade dos documentos, que é crítica, nunca tinha sido conferida."""
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)

    dados = pagina.ler(ator)

    por_codigo = {linha["codigo"]: linha for grupo in dados["grupos"] for linha in grupo["linhas"]}
    assert len(_codigos_da_pagina(dados)) == 26
    integridade = por_codigo["documentos-integridade"]
    assert integridade["situacao"] == nomes.NAO_VERIFICADO
    assert integridade["evidencia"] == leitura.NUNCA_EXECUTADA
    assert integridade["quando"] is None and integridade["vencido"] is False
    assert dados["veredito"]["codigo"] == nomes.NAO_COMPROVADO
    assert "documentos-integridade" in [v["codigo"] for v in dados["veredito"]["pesam"]]
    # O registro da execução contínua não foi tocado: o veredito dela é o do conjunto dela.
    assert ExecucaoDoDiagnostico.objects.get().veredito == nomes.PRONTO


def test_dentro_do_grupo_a_ordem_e_a_do_comando(ator):
    """FR-12518: primeiro o que pede ação, depois o que não tem evidência, depois o resto."""
    gravar_execucao(
        {
            "rotina-limpeza": nomes.ATENCAO,
            "rotina-despacho-dos-avisos": FALHA_DO_DESPACHO,
            "base-de-cep": nomes.NAO_VERIFICADO,
            "rotina-eventos-de-conversao": nomes.NAO_SE_APLICA,
        }
    )

    rotinas = next(g for g in pagina.ler(ator)["grupos"] if g["nome"] == catalogo.G_ROTINAS)

    assert [linha["situacao"] for linha in rotinas["linhas"]] == [
        nomes.FALHA,
        nomes.NAO_VERIFICADO,
        nomes.ATENCAO,
        nomes.OPERACIONAL,
        nomes.OPERACIONAL,
        nomes.NAO_SE_APLICA,
    ]


def test_o_que_depende_o_que_fazer_e_quem_responde_so_onde_ha_o_que_fazer(ator):
    """FR-12519, FR-12520: os textos do catálogo da 222, e a criticidade só quando crítica."""
    gravar_execucao({"data-e-hora": nomes.ATENCAO, "base-de-cep": nomes.NAO_SE_APLICA})

    por_codigo = {
        linha["codigo"]: linha for grupo in pagina.ler(ator)["grupos"] for linha in grupo["linhas"]
    }

    relogio = por_codigo["data-e-hora"]
    do_catalogo = catalogo.POR_CODIGO["data-e-hora"]
    assert relogio["pede_acao"] is True and relogio["critica"] is False
    assert (relogio["depende"], relogio["o_que_fazer"]) == (
        do_catalogo.depende,
        do_catalogo.o_que_fazer,
    )
    assert relogio["responsavel"] == "infraestrutura"
    assert por_codigo["banco"]["critica"] is True and por_codigo["banco"]["pede_acao"] is False
    assert por_codigo["base-de-cep"]["pede_acao"] is False
    # O nível de evidência só é dito onde a verificação chegou a uma conclusão.
    assert por_codigo["banco"]["nivel"] == "testado"
    assert relogio["nivel"] == "disponível"
    assert por_codigo["base-de-cep"]["nivel"] == ""


def test_o_resultado_vencido_e_nao_verificado_com_a_data_do_ultimo(ator):
    """FR-12521: o que venceu não é verde, e a coluna diz de quando é o último resultado."""
    ha_dois_dias = timezone.now() - timedelta(days=2)
    gravar_execucao(quando=ha_dois_dias)

    dados = pagina.ler(ator)

    banco = next(
        linha
        for grupo in dados["grupos"]
        for linha in grupo["linhas"]
        if linha["codigo"] == "banco"
    )
    assert banco["situacao"] == nomes.NAO_VERIFICADO and banco["vencido"] is True
    assert "venceu" in banco["evidencia"]
    assert banco["quando"] == timezone.localtime(ha_dois_dias)
    assert dados["veredito"]["codigo"] == nomes.NAO_COMPROVADO


# --- A identificação ------------------------------------------------------------------------------


def test_a_identificacao_diz_o_ambiente_a_versao_e_quem_originou_a_completa(ator, ines):
    """FR-12509, UX-3812: o nome quando foi uma pessoa; "servidor" e "comando" nos outros casos."""
    gravar_execucao(conjunto=nomes.CONTINUA, origem=nomes.DA_ROTINA)
    gravar_execucao(
        {"versao": (nomes.OPERACIONAL, "Versão 1a2b3c4d5e6f, construída em 2026-12-22T14:10.")},
        origem=nomes.DE_PESSOA,
        autor=ines,
    )

    identificacao = pagina.ler(ator, endereco_publico="selecao.exemplo.test")["identificacao"]

    assert identificacao["ambiente"] == "Produção — selecao.exemplo.test"
    assert identificacao["versao_verificada"] is True
    assert "1a2b3c4d5e6f" in identificacao["versao"]
    assert identificacao["origem_da_completa"] == "Inês Institucional"
    assert identificacao["idade_da_continua"].startswith("há ")

    ExecucaoDoDiagnostico.objects.filter(conjunto=nomes.COMPLETA).delete()
    gravar_execucao(origem=nomes.DO_COMANDO)
    assert pagina.ler(ator)["identificacao"]["origem_da_completa"] == "comando"


def test_a_versao_nao_verificada_e_dita_e_nao_deduzida(ator):
    """FR-12511: o registro tem um commit, e a página não o usa no lugar da verificação."""
    motivo = "O arquivo de versão da release não foi encontrado."
    gravar_execucao({"versao": (nomes.NAO_VERIFICADO, motivo)}, versao="deadbeef0000")

    identificacao = pagina.ler(ator)["identificacao"]

    assert identificacao["versao_verificada"] is False
    assert identificacao["versao"] == motivo
    assert "deadbeef0000" not in str(identificacao)


def test_fora_de_producao_o_veredito_nao_vale_como_prontidao(ator):
    """FR-12510."""
    gravar_execucao(ambiente=nomes.DESENVOLVIMENTO)
    dados = pagina.ler(ator)
    assert dados["fora_de_producao"] is True
    assert dados["identificacao"]["ambiente"] == "Desenvolvimento"

    gravar_execucao(ambiente=nomes.PRODUCAO)
    assert pagina.ler(ator)["fora_de_producao"] is False


# --- Os cinco degraus -----------------------------------------------------------------------------


def test_os_degraus_um_dois_e_cinco_sao_os_resultados_da_222_e_nao_se_repetem(ator):
    """FR-12532, FR-12534: os três não aparecem de novo na tabela do grupo; a fila é linha."""
    gravar_execucao(
        {
            "correio-conexao": (nomes.FALHA, "Não conectou a smtp.exemplo.test:587."),
            "entrada-dos-candidatos": (nomes.OPERACIONAL, "Na última hora, 4 códigos pedidos."),
        }
    )

    dados = pagina.ler(ator)

    lista = dados["degraus"]["lista"]
    assert [d["nome"] for d in lista] == [
        "Configurado",
        "Conexão e autenticação",
        "Mensagem aceita pelo servidor",
        "Recebimento confirmado",
        "Entrada do candidato concluída",
    ]
    assert [d.get("codigo") for d in lista if not d["de_pessoa"]] == list(pagina.DOS_DEGRAUS)
    assert (lista[1]["situacao"], lista[1]["pede_acao"]) == (nomes.FALHA, True)
    assert lista[4]["evidencia"] == "Na última hora, 4 códigos pedidos."
    correio = next(g for g in dados["grupos"] if g["do_correio"])
    assert [linha["codigo"] for linha in correio["linhas"]] == ["fila-dos-avisos"]


def test_os_degraus_tres_e_quatro_nao_mudam_o_veredito_e_a_falha_e_dita_junto_dele(
    ator, ines, settings
):
    """FR-12536: a mensagem recusada não entra na conta da 222, e a página o diz como ressalva."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    gravar_execucao()
    gravar_mensagem(ines, envio=degraus.NAO_ACEITA, recusa=degraus.AUTENTICACAO)

    dados = pagina.ler(ator)

    assert dados["veredito"]["codigo"] == nomes.PRONTO
    assert dados["degraus"]["lista"][2]["situacao"] == nomes.FALHA
    assert dados["veredito"]["fora_do_veredito"] == [
        "Mensagem aceita pelo servidor: Não aceita: o servidor recusou a conta do sistema."
    ]
    assert {c["rotulo"] for c in dados["capacidades"]} == {"Operacional"}


def test_as_respostas_do_recebimento_sao_so_de_quem_pediu(ator, ines, settings):
    """FR-12547: quem não pediu a mensagem vê que ela aguarda quem pediu."""
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    gravar_mensagem(ines)
    outra = ator_de(administradora("bia", nome="Bia Institucional", email="bia@exemplo.test"))

    de_quem_pediu = pagina.ler(ator)["degraus"]
    de_outra = pagina.ler(outra)["degraus"]

    assert de_quem_pediu["pode_informar"] is True
    assert (de_outra["pode_informar"], de_outra["aguarda_quem_pediu"]) == (False, True)
    assert de_outra["quem_pediu"] == "Inês Institucional"
    assert de_quem_pediu["lista"][2]["limite"] == degraus.LIMITE_DO_TERCEIRO
    assert de_quem_pediu["lista"][3]["limite"] == degraus.LIMITE_DO_QUARTO


def test_onde_o_correio_nao_entrega_o_teste_nao_e_oferecido(ator):
    """FR-12539: o correio da suíte guarda a mensagem na memória e não a entrega a ninguém."""
    degraus_da_pagina = pagina.ler(ator)["degraus"]

    assert degraus_da_pagina["oferece_o_teste"] is False
    assert degraus_da_pagina["lista"][2]["situacao"] == nomes.NAO_CONFIGURADO


# --- A infraestrutura -----------------------------------------------------------------------------


def test_as_evidencias_da_infraestrutura_ficam_a_parte_com_quem_responde(ator):
    """FR-12523, FR-12524: em seção própria, e "não verificado" com quem deve fornecê-la."""
    gravar_execucao({"evidencia-restauracao": SEM_RESTAURACAO})

    dados = pagina.ler(ator)

    assert [linha["codigo"] for linha in dados["infraestrutura"]][0] == "evidencia-restauracao"
    assert len(dados["infraestrutura"]) == 4
    assert all(linha["responsavel"] for linha in dados["infraestrutura"])
    dos_grupos = {linha["codigo"] for g in dados["grupos"] for linha in g["linhas"]}
    assert not {linha["codigo"] for linha in dados["infraestrutura"]} & dos_grupos
    assert len(dados["nao_verifica"]) == 4
