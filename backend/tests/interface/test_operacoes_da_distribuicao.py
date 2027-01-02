"""As operações e as conferências da distribuição (293, PR 2).

O que se prova: a marca de quem recebe diz a verdade sobre de quem as inscrições saíram; a seleção
entre páginas lê os mesmos filtros da lista e não grava; e cada conferência mostra quem, o que muda
e só então o botão — com todo mundo na página, e não só quem coube à vista.
"""

import re
from types import SimpleNamespace

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avaliacoes.application.impedimento import (
    alcance_do_impedimento,
    registrar_impedimento,
)
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao
from processo_seletivo.interface import a_distribuir
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.conftest import ator_institucional
from tests.fixtures.agenda_da_etapa import eliminar_na_primeira
from tests.fixtures.captacao import cancelar
from tests.fixtures.comissao import inscrever
from tests.fixtures.deliberacao import PARECERISTAS, distribuir_na_hetero, montar_colegiada
from tests.fixtures.mesa import concluir_como, distribuir_para, montar_banca
from tests.fixtures.resultado import (
    montar_etapa_de_leitura_unica,
    montar_tres_etapas,
    semear_prontas,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def etapa(gestor, api_client, manager_headers, seletor_ligado):
    """Uma avaliação por inscrição, com o joao e a ana alocados; maria preside."""
    cenario = montar_etapa_de_leitura_unica(
        gestor,
        api_client,
        manager_headers,
        seed=2940,
        codigo="2940",
        avaliadores=("joao", "ana"),
    )
    return {**cenario, "etapa": cenario["primeira"]}


@pytest.fixture
def presidente(client, seletor_ligado):
    identificar(client, "maria", [])
    return client


def rota(nome, cenario):
    return reverse(f"interface:{nome}", args=[cenario["edital"].id, cenario["etapa"]])


def marcados(resposta):
    return {
        linha["membro"].identity_subject: linha["marcado"] for linha in resposta.context["por_nome"]
    }


def retirar(client, cenario, **dados):
    return client.post(rota("distribuicao-remover", cenario), dados)


def confirmar_a_retirada(client, cenario, conferencia, chave="retira"):
    return retirar(
        client,
        cenario,
        confirmar="1",
        chave_idempotencia=chave,
        atribuicao_id=re.findall(
            r'name="atribuicao_id" value="([^"]+)"', conferencia.content.decode()
        ),
    )


def ativas(cenario):
    return set(
        Atribuicao.objects.filter(
            edital=cenario["edital"], etapa_id=cenario["etapa"], ativo=True
        ).values_list("membro__identity_subject", "inscricao_id")
    )


# --- quem vem marcado (FR-20020, FR-20021) -------------------------------------------------------


def test_na_primeira_distribuicao_todos_vem_marcados(presidente, etapa):
    inscrever(etapa["edital"], 3)

    resposta = presidente.get(rota("distribuicao", etapa))

    assert marcados(resposta) == {"joao": True, "ana": True}
    assert resposta.context["avisos_de_volta"] == []
    corpo = resposta.content.decode()
    assert len(re.findall(r'id="rodizio-[^"]+" name="membro_id" value="[^"]+" checked', corpo)) == 2


def test_quando_tudo_o_que_falta_saiu_de_uma_pessoa_ela_vem_sem_marca(presidente, gestor, etapa):
    inscricoes = inscrever(etapa["edital"], 4)
    distribuir_para(etapa, gestor, ["joao"], inscricoes)
    conferencia = retirar(presidente, etapa, inscricao_id=[str(i.id) for i in inscricoes[:2]])
    confirmar_a_retirada(presidente, etapa, conferencia)

    resposta = presidente.get(rota("distribuicao", etapa))

    assert marcados(resposta) == {"joao": False, "ana": True}
    assert resposta.context["avisos_de_volta"] == [
        "joao vem sem marca: as 2 inscrições que faltam estavam com essa pessoa. Marque, se ela "
        "deve recebê-las de novo."
    ]


def test_com_inscricoes_novas_no_meio_ela_vem_marcada_e_a_tela_avisa(presidente, gestor, etapa):
    """Desmarcar excluiria a pessoa das novas em silêncio: quem decide é a presidência (D-005)."""
    inscricoes = inscrever(etapa["edital"], 2)
    distribuir_para(etapa, gestor, ["joao"], inscricoes)
    confirmar_a_retirada(
        presidente, etapa, retirar(presidente, etapa, inscricao_id=[str(i.id) for i in inscricoes])
    )
    inscrever(etapa["edital"], 3, primeiro=50)

    resposta = presidente.get(rota("distribuicao", etapa))

    assert marcados(resposta) == {"joao": True, "ana": True}
    assert resposta.context["avisos_de_volta"] == [
        "Das 5 inscrições que faltam, joao tinha 2: o que era de alguém pode voltar a essa "
        "pessoa. Quem você desmarcar não recebe nenhuma das 5, nem as que nunca teve."
    ]


def test_sem_mais_ninguem_para_receber_ela_vem_marcada_com_o_aviso():
    linha = {"membro": SimpleNamespace(identity_subject="joao"), "nome": "João"}
    falta = a_distribuir.Faltantes({"i1": 1}, {"i1": ["joao"]}, frozenset())

    linhas, avisos = a_distribuir.marcar([linha], falta)

    assert linhas[0]["marcado"] is True
    assert avisos == ["A inscrição que falta estava com João, e pode voltar a quem a tinha."]


def test_quem_esta_impedido_nao_as_recebe_de_volta(presidente, gestor, etapa):
    """Perdida por impedimento, a inscrição não pode voltar: dizer que pode seria falso."""
    [inscricao] = inscrever(etapa["edital"], 1)
    distribuir_para(etapa, gestor, ["joao"], [inscricao])
    alcance = alcance_do_impedimento(
        processo=etapa["edital"].processo,
        identity_subject="joao",
        inscricao_id=str(inscricao.id),
    )
    registrar_impedimento(
        actor=ator_institucional("maria"),
        processo_id=etapa["edital"].processo_id,
        identity_subject="joao",
        inscricao_id=str(inscricao.id),
        motivo="Parente em segundo grau.",
        idempotency_key="impede",
        correlation_id="teste",
        alcance_confirmado=alcance["assinatura"],
    )

    resposta = presidente.get(rota("distribuicao", etapa))

    assert marcados(resposta) == {"joao": True, "ana": True}
    assert resposta.context["avisos_de_volta"] == []


def test_so_a_ultima_retirada_conta(presidente, gestor, etapa):
    """Quem avaliou duas distribuições atrás não é quem acabou de perder a inscrição."""
    inscricoes = inscrever(etapa["edital"], 2)
    ids = [str(i.id) for i in inscricoes]
    for volta, quem in enumerate(["joao", "ana"]):
        distribuir_para(etapa, gestor, [quem], inscricoes, chave=f"volta-{volta}")
        confirmar_a_retirada(
            presidente, etapa, retirar(presidente, etapa, inscricao_id=ids), chave=f"r{volta}"
        )

    assert marcados(presidente.get(rota("distribuicao", etapa))) == {"joao": True, "ana": False}


# --- com duas avaliações por inscrição -----------------------------------------------------------


@pytest.fixture
def trio(gestor, api_client, manager_headers, seletor_ligado):
    """Duas avaliações por inscrição e três avaliadores; joao e ana receberam as duas inscrições."""
    cenario = montar_banca(
        gestor,
        api_client,
        manager_headers,
        seed=2943,
        codigo="2943",
        avaliadores=("joao", "ana", "rui"),
    )
    cenario["inscricoes"] = inscrever(cenario["edital"], 2, primeiro=4300)
    distribuir_para(cenario, gestor, ["joao", "ana"], cenario["inscricoes"])
    return cenario


def retirar_de(client, cenario, quem, chave):
    conferencia = retirar(
        client, cenario, inscricao_id=[str(i.id) for i in cenario["inscricoes"]], retirar_de=quem
    )
    confirmar_a_retirada(client, cenario, conferencia, chave=chave)


def propor_os_marcados(client, cenario):
    resposta = client.get(rota("distribuicao", cenario))
    ids = [str(x["membro"].id) for x in resposta.context["por_nome"] if x["marcado"]]
    return client.post(rota("distribuicao", cenario), {"acao": "propor", "membro_id": ids})


def test_quem_ja_a_tem_de_volta_nao_e_quem_perdeu(presidente, gestor, trio):
    """Retiradas da ana e do joao, e devolvidas ao joao: a que falta é a da ana."""
    retirar_de(presidente, trio, "ana", "r1")
    retirar_de(presidente, trio, "joao", "r2")
    distribuir_para(trio, gestor, ["joao"], trio["inscricoes"], chave="de-volta")

    resposta = presidente.get(rota("distribuicao", trio))

    assert marcados(resposta) == {"joao": True, "ana": False, "rui": True}
    assert resposta.context["avisos_de_volta"][0].startswith("ana vem sem marca")


def test_so_se_desmarca_quando_os_outros_preenchem_as_vagas(presidente, trio):
    """Com as duas vagas abertas e só o rui de fora, desmarcar os dois deixaria tudo incompleto."""
    retirar_de(presidente, trio, "", "r1")

    resposta = presidente.get(rota("distribuicao", trio))
    assert marcados(resposta) == {"joao": True, "ana": True, "rui": True}
    assert "ana tinha 2 e joao tinha 2" in resposta.context["avisos_de_volta"][0]

    proposta = propor_os_marcados(presidente, trio).context["proposta"]
    assert proposta["total"] == 4 and not proposta["fora"]


def test_a_marca_que_vem_pronta_nunca_leva_a_uma_proposta_vazia(presidente, dupla):
    """O joao já está em todas: só a ana pode receber as que eram dela."""
    conferencia = retirar(
        presidente, dupla, inscricao_id=[str(i.id) for i in dupla["inscricoes"]], retirar_de="ana"
    )
    confirmar_a_retirada(presidente, dupla, conferencia)

    resposta = propor_os_marcados(presidente, dupla)

    assert resposta.context["proposta"]["total"] == resposta.context["proposta"]["voltam"] == 2


def test_a_proposta_vazia_nao_oferece_confirmar(presidente, dupla):
    conferencia = retirar(
        presidente, dupla, inscricao_id=[str(i.id) for i in dupla["inscricoes"]], retirar_de="ana"
    )
    confirmar_a_retirada(presidente, dupla, conferencia)
    joao = next(
        x["membro"]
        for x in presidente.get(rota("distribuicao", dupla)).context["por_nome"]
        if x["membro"].identity_subject == "joao"
    )

    corpo = presidente.post(
        rota("distribuicao", dupla), {"acao": "propor", "membro_id": [str(joao.id)]}
    ).content.decode()

    assert "Ninguém do grupo escolhido pode receber as inscrições que faltam." in corpo
    assert "Confirmar esta distribuição" not in corpo
    assert "Voltar e escolher outras pessoas" in corpo


def test_quem_conheceu_o_parecer_alheio_nao_conta_como_quem_recebe_de_volta(
    gestor, api_client, manager_headers, seletor_ligado
):
    """Na Etapa colegiada, a exposta não volta à pessoa, e dizer que volta seria falso (165)."""
    from processo_seletivo.avaliacoes.application import cegas
    from processo_seletivo.comissoes.domain.etapas import etapa_vigente
    from processo_seletivo.resultados.application.prontidao import panorama_da_etapa

    cenario = montar_colegiada(gestor, api_client, manager_headers, seed=2944, quantas=2)
    edital, etapa_id = cenario["edital"], cenario["hetero"]
    distribuir_na_hetero(cenario, gestor, cenario["inscricoes"], chave="tres")
    etapa = etapa_vigente(edital, etapa_id)
    quem = PARECERISTAS[0]
    retiradas = Atribuicao.objects.filter(etapa_id=etapa_id, membro__identity_subject=quem)
    retiradas.update(ativo=False, inativado_em=timezone.now(), inativado_por="maria")
    exposta, livre = retiradas.values_list("inscricao_id", flat=True)
    cegas.registrar_exposicao(quem, edital, etapa_id, [exposta])

    falta = a_distribuir.faltantes(
        edital,
        etapa,
        etapa_id,
        panorama=panorama_da_etapa(edital=edital, etapa=etapa),
        pessoas=list(PARECERISTAS),
    )

    assert falta.origem == {exposta: [], livre: [quem]}
    assert (quem, exposta) in falta.vedados


# --- a conferência da distribuição (FR-20022, FR-20023) ------------------------------------------


def test_a_proposta_diz_quantas_voltam_antes_do_botao(presidente, gestor, etapa):
    inscricoes = inscrever(etapa["edital"], 2)
    distribuir_para(etapa, gestor, ["joao"], inscricoes)
    confirmar_a_retirada(
        presidente, etapa, retirar(presidente, etapa, inscricao_id=[str(i.id) for i in inscricoes])
    )
    joao = presidente.get(rota("distribuicao", etapa)).context["por_nome"][1]["membro"]
    assert joao.identity_subject == "joao"

    resposta = presidente.post(
        rota("distribuicao", etapa), {"acao": "propor", "membro_id": [str(joao.id)]}
    )
    corpo = resposta.content.decode()

    assert resposta.context["proposta"]["voltam"] == 2
    assert "2 inscrições voltam a quem as tinha." in corpo
    ordem = ["<table", "A divisão é pelo total", "voltam a quem", "Confirmar esta distribuição"]
    assert sorted(ordem, key=corpo.index) == ordem


def test_a_proposta_diz_quantas_ja_tem_resultado(presidente, gestor, etapa):
    """O comando distribui também a ausente, e o número da conferência não batia com o do botão."""
    inscricoes = inscrever(etapa["edital"], 3)
    eliminar_na_primeira(gestor, etapa["edital"], etapa["etapa"], inscricoes[:1])

    tela = presidente.get(rota("distribuicao", etapa))
    resposta = propor_os_marcados(presidente, etapa)

    assert tela.context["situacao"].acao.rotulo == "Conferir a distribuição das 2"
    assert resposta.context["proposta"]["inscricoes"] == 3
    corpo = re.sub(r"\s+", " ", resposta.content.decode())
    assert "1 delas já tem resultado sem avaliação, como uma ausência registrada." in corpo


def test_quem_fica_sem_avaliador_aparece_inteiro_e_por_motivo():
    fora = [{"inscricao": f"INS-{n}", "faltam": 1, "motivo": "impedida"} for n in range(12)]
    fora.append({"inscricao": "INS-X", "faltam": 2, "motivo": "sem gente"})

    grupos = a_distribuir.agrupar_os_de_fora(fora)

    assert [(g["motivo"], g["quantas"]) for g in grupos] == [("impedida", 12), ("sem gente", 1)]
    assert len(grupos[0]["todas"]) == 12


# --- a retirada pela seleção (FR-20023, FR-20024, FR-20028) --------------------------------------


@pytest.fixture
def dupla(gestor, api_client, manager_headers, seletor_ligado):
    """Duas avaliações por inscrição, joao e ana em todas; a ana concluiu a primeira."""
    cenario = montar_banca(gestor, api_client, manager_headers, seed=2941, codigo="2941")
    cenario["inscricoes"] = inscrever(cenario["edital"], 3, primeiro=4100)
    distribuir_para(cenario, gestor, ["joao", "ana"], cenario["inscricoes"])
    concluir_como(cenario, "ana", cenario["inscricoes"][0])
    return cenario


def test_retirar_de_uma_pessoa_so_alcanca_as_dela(presidente, dupla):
    ids = [str(i.id) for i in dupla["inscricoes"]]

    conferencia = retirar(presidente, dupla, inscricao_id=ids, retirar_de="ana")
    corpo = conferencia.content.decode()

    assert ativas(dupla) >= {("joao", i.id) for i in dupla["inscricoes"]}
    assert "ana deixa de avaliar 2 inscrições" in corpo and "joao deixa" not in corpo
    assert "O que não será retirado — 1 avaliação" in corpo
    confirmar_a_retirada(presidente, dupla, conferencia)
    assert ativas(dupla) == {("joao", i.id) for i in dupla["inscricoes"]} | {
        ("ana", dupla["inscricoes"][0].id)
    }


def test_a_conferencia_avisa_o_que_recomeca_e_o_que_nao_muda(presidente, gestor, etapa):
    com_joao, sem_ninguem = inscrever(etapa["edital"], 2)
    [atribuicao] = [
        Atribuicao.objects.get(inscricao=com_joao)
        for _ in [distribuir_para(etapa, gestor, ["joao"], [com_joao])]
    ]
    Avaliacao.objects.create(
        atribuicao=atribuicao,
        identity_subject="joao",
        etapa_id=atribuicao.etapa_id,
        inscricao_id=com_joao.id,
        versao=etapa["edital"].versoes_consolidadas.latest("materialized_at"),
    )

    corpo = retirar(
        presidente, etapa, inscricao_id=[str(com_joao.id), str(sem_ninguem.id)]
    ).content.decode()

    assert "1 avaliação já foi começada, e recomeça</strong> com quem a receber" in corpo
    assert "1 inscrição selecionada não está com nenhum avaliador, e nada muda nela." in corpo
    ordem = ['id="alcance"', 'id="depois"', "Retirar 1 avaliação</button>"]
    assert sorted(ordem, key=corpo.index) == ordem
    assert ativas(etapa) == {("joao", com_joao.id)}, "conferir não retira nada"


def test_todas_as_pessoas_estao_na_conferencia_mesmo_as_que_nao_couberam(presidente, gestor, etapa):
    inscricoes = inscrever(etapa["edital"], 12)
    distribuir_para(etapa, gestor, ["joao"], inscricoes)

    corpo = retirar(
        presidente, etapa, inscricao_id=[str(i.id) for i in inscricoes]
    ).content.decode()

    assert "Ver as outras 4</summary>" in corpo
    assert all(i.protocolo in corpo for i in inscricoes)


def test_sem_nada_a_retirar_a_tela_diz_por_que(presidente, etapa):
    [inscricao] = inscrever(etapa["edital"], 1)

    for dados, frase in (
        ({"inscricao_id": [str(inscricao.id)]}, "Nenhuma das inscrições selecionadas está"),
        ({"inscricao_id": ["não-é-uuid"]}, "Selecione ao menos uma inscrição para retirar."),
        ({}, "Selecione ao menos uma inscrição para retirar."),
    ):
        retirar(presidente, etapa, **dados)
        assert frase in presidente.get(rota("distribuicao", etapa)).content.decode()


def test_concluida_entre_a_conferencia_e_o_ato_a_avaliacao_fica(presidente, gestor, etapa):
    """A palavra final é do comando, que relê sob a trava (012, FR-092)."""
    inscricoes = inscrever(etapa["edital"], 2)
    distribuir_para(etapa, gestor, ["joao"], inscricoes)
    conferencia = retirar(presidente, etapa, inscricao_id=[str(i.id) for i in inscricoes])
    concluir_como(etapa, "joao", inscricoes[0])

    confirmar_a_retirada(presidente, etapa, conferencia)

    assert ativas(etapa) == {("joao", inscricoes[0].id)}
    assert inscricoes[0].protocolo in presidente.get(rota("distribuicao", etapa)).content.decode()


# --- a seleção entre páginas (FR-20024, FR-20025) ------------------------------------------------


def test_as_primeiras_n_seguem_o_filtro_e_a_ordem_da_lista(presidente, gestor, etapa):
    inscricoes = inscrever(etapa["edital"], 30)
    distribuir_para(etapa, gestor, ["joao"], inscricoes[:28])
    em_ordem = sorted(inscricoes[:28], key=lambda i: i.protocolo)

    def primeiras(consulta):
        return presidente.get(rota("distribuicao-selecao", etapa) + consulta).json()["inscricoes"]

    assert primeiras("?primeiras=27&avaliador=joao") == [str(i.id) for i in em_ordem[:27]]
    assert len(primeiras("?primeiras=999&avaliador=joao")) == 28
    assert len(primeiras("?primeiras=5&mostrar=cobertura:carente")) == 2
    for invalido in ("0", "-3", "abc", "", "1.5"):
        assert primeiras(f"?primeiras={invalido}") == []


def test_ver_selecionadas_nomeia_e_diz_quem_saiu_da_etapa(
    presidente, gestor, api_client, manager_headers
):
    """A que deixou de participar faz o envio inteiro ser recusado: a relação diz qual é."""
    cenario = montar_tres_etapas(gestor, api_client, manager_headers, seed=2942, codigo="2942")
    cenario = {**cenario, "etapa": cenario["terceira"]}
    dentro, fora = sorted(inscrever(cenario["edital"], 2), key=lambda i: i.protocolo)
    eliminar_na_primeira(gestor, cenario["edital"], cenario["primeira"], [fora])

    resposta = presidente.post(
        rota("distribuicao-selecao", cenario),
        {"inscricao_id": [str(dentro.id), str(fora.id), "x"]},
    )

    lidas = resposta.json()["inscricoes"]
    assert [(i["id"], i["protocolo"], i["nome"], i["fora"]) for i in lidas] == [
        (str(dentro.id), dentro.protocolo, dentro.nome, False),
        (str(fora.id), fora.protocolo, fora.nome, True),
    ]
    assert "no-store" in resposta["Cache-Control"]


def test_a_cancelada_aparece_para_ser_tirada(presidente, etapa):
    """Cancelada depois de selecionada, ela faz o envio ser recusado e não podia ser achada."""
    [inscricao] = inscrever(etapa["edital"], 1)
    cancelar([inscricao])

    lidas = presidente.post(
        rota("distribuicao-selecao", etapa), {"inscricao_id": [str(inscricao.id)]}
    ).json()["inscricoes"]

    assert [(i["id"], i["fora"]) for i in lidas] == [(str(inscricao.id), True)]


def test_so_o_ato_sobre_a_selecao_a_encerra(presidente, gestor, etapa):
    """Confirmar o rodízio apagava uma seleção que não tinha nada com ele."""
    inscricoes = inscrever(etapa["edital"], 4)
    proposta = propor_os_marcados(presidente, etapa).context["proposta"]
    presidente.post(
        rota("distribuicao", etapa),
        {
            "acao": "confirmar_rodizio",
            "assinatura": proposta["assinatura"],
            "membro_id": proposta["membro_ids"],
            "chave_idempotencia": "rodizio",
        },
    )
    assert "data-selecao-feita" not in presidente.get(rota("distribuicao", etapa)).content.decode()

    conferencia = retirar(presidente, etapa, inscricao_id=[str(inscricoes[0].id)])
    assert 'name="da_selecao" value="1"' in conferencia.content.decode()
    retirar(
        presidente,
        etapa,
        confirmar="1",
        da_selecao="1",
        chave_idempotencia="uma",
        atribuicao_id=[str(Atribuicao.objects.get(inscricao=inscricoes[0]).id)],
    )
    assert "data-selecao-feita" in presidente.get(rota("distribuicao", etapa)).content.decode()


def test_a_selecao_tem_a_mesma_porta_da_tela(client, seletor_ligado, etapa):
    [inscricao] = inscrever(etapa["edital"], 1)
    selecao = rota("distribuicao-selecao", etapa)
    assert client.get(selecao).status_code == client.get(rota("distribuicao", etapa)).status_code
    identificar(client, "joao", [])

    da_tela = client.get(rota("distribuicao", etapa)).status_code
    assert da_tela == 403
    assert client.get(selecao + "?primeiras=1").status_code == da_tela
    assert client.post(selecao, {"inscricao_id": [str(inscricao.id)]}).status_code == da_tela


def test_na_lista_vazia_a_selecao_continua_a_vista(presidente, gestor, etapa):
    distribuir_para(etapa, gestor, ["joao"], inscrever(etapa["edital"], 2))

    corpo = presidente.get(rota("distribuicao", etapa) + "?q=ninguem").content.decode()

    assert 'id="da-selecao"' in corpo and 'id="barra-da-selecao"' in corpo
    assert "Nenhuma inscrição corresponde a este filtro." in corpo
    assert 'id="primeiras-da-lista"' not in corpo


# --- a conferência da consolidação (FR-20027) ----------------------------------------------------


@pytest.fixture
def prontas(etapa):
    """Doze prontas, três abaixo da nota mínima, que é 60."""
    notas = iter(["75.0000"] * 9 + ["40.0000"] * 3)
    semear_prontas(etapa, 12, primeiro=1, pontuacao=lambda inscricao: next(notas))
    return etapa


def test_as_eliminadas_vem_primeiro_e_todas_estao_na_pagina(presidente, prontas):
    from processo_seletivo.inscricoes.models import Inscricao

    resposta = presidente.post(rota("consolidar-resultados", prontas), {"alcance": "prontas"})
    corpo = resposta.content.decode()

    primeiro, demais = resposta.context["quadros"]
    assert {c.efeito for c in primeiro.a_vista} == {"ELIMINADA"} and len(primeiro.a_vista) == 3
    assert (len(demais.a_vista), len(demais.outras)) == (0, 9)
    for inscricao in Inscricao.objects.filter(edital=prontas["edital"]):
        assert inscricao.protocolo in corpo
    ordem = ["Confira primeiro", "Quem segue no processo", "Não há desfazer", "Consolidar 12"]
    assert sorted(ordem, key=corpo.index) == ordem
    assert not ResultadoEtapa.objects.exists()


def test_o_que_foi_recusado_sai_com_o_nome(presidente, gestor, prontas):
    """A mensagem lia um campo que não existia, e dizia o motivo sem dizer de quem."""
    [pendente] = inscrever(prontas["edital"], 1, primeiro=500)
    distribuir_para(prontas, gestor, ["ana"], [pendente])
    marcadas = [str(pendente.id)] + [
        str(i)
        for i in Atribuicao.objects.filter(membro__identity_subject="joao").values_list(
            "inscricao_id", flat=True
        )[:2]
    ]
    presidente.post(
        rota("consolidar-resultados", prontas),
        {
            "inscricoes": " ".join(marcadas),
            "confirmar": "1",
            "da_selecao": "1",
            "chave_idempotencia": "mista",
        },
    )

    corpo = presidente.get(rota("distribuicao", prontas)).content.decode()

    assert "<strong>2</strong> consolidadas, <strong>1</strong> recusada." in corpo
    assert f"— inscrição {pendente.protocolo}</li>" in corpo
    assert "data-selecao-feita" in corpo, "o ato feito limpa a seleção"


# --- quem saiu, e o Processo que acabou ----------------------------------------------------------


def test_de_quem_saiu_da_etapa_tambem_se_retira_pela_selecao(presidente, gestor, dupla):
    from processo_seletivo.comissoes.application.alocacao import remover_alocacao
    from processo_seletivo.comissoes.models import AlocacaoEtapa

    alocacao = AlocacaoEtapa.objects.get(
        edital=dupla["edital"], etapa_id=dupla["etapa"], membro__identity_subject="ana"
    )
    remover_alocacao(
        actor=gestor,
        processo_id=dupla["edital"].processo_id,
        alocacao_id=alocacao.id,
        idempotency_key="ana-saiu",
        correlation_id="teste",
    )
    corpo = presidente.get(rota("distribuicao", dupla)).content.decode()
    retirar_de = corpo.split('id="retirar_de"')[1].split("</select>")[0]
    assert '<option value="ana">ana (saiu da Etapa)</option>' in retirar_de

    conferencia = retirar(
        presidente, dupla, inscricao_id=[str(i.id) for i in dupla["inscricoes"]], retirar_de="ana"
    )
    confirmar_a_retirada(presidente, dupla, conferencia)
    resposta = presidente.get(rota("distribuicao", dupla))

    # O joao já está em todas: as que faltam saíram de quem não está mais, e ninguém as perdeu aqui.
    assert marcados(resposta) == {"joao": True}
    assert resposta.context["avisos_de_volta"] == []


def test_com_o_processo_encerrado_nao_ha_o_que_selecionar(presidente, gestor, etapa):
    distribuir_para(etapa, gestor, ["joao"], inscrever(etapa["edital"], 2))
    processo = etapa["edital"].processo
    type(processo).objects.filter(pk=processo.pk).update(status="ENCERRADO")

    corpo = presidente.get(rota("distribuicao", etapa)).content.decode()

    for o_que in ('id="da-selecao"', "barra-da-selecao", 'class="impedir"', "Retirar as"):
        assert o_que not in corpo


# --- o impedimento pela linha (FR-20026) ---------------------------------------------------------


def test_o_impedimento_comeca_na_linha_com_a_pessoa_e_a_inscricao(presidente, gestor, etapa):
    [inscricao] = inscrever(etapa["edital"], 1)
    distribuir_para(etapa, gestor, ["joao"], [inscricao])
    corpo = presidente.get(rota("distribuicao", etapa)).content.decode()
    destino = f"{rota('impedimentos', etapa)}?inscricao={inscricao.id}&amp;avaliador=joao"
    assert f'href="{destino}"' in corpo

    pagina = presidente.get(destino.replace("&amp;", "&")).content.decode()

    assert '<option value="joao" selected>' in pagina
    assert f'name="inscricao_id" value="{inscricao.protocolo}"' in pagina
    assert ativas(etapa) == {("joao", inscricao.id)}, "abrir não impede ninguém"


def test_com_duas_pessoas_quem_impede_escolhe_qual(presidente, dupla):
    corpo = presidente.get(rota("distribuicao", dupla)).content.decode()

    assert f"?inscricao={dupla['inscricoes'][0].id}" in corpo
    assert "&amp;avaliador=joao" not in corpo.split('id="inscricoes"')[1]
