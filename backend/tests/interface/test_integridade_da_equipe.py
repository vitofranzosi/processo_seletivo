"""A equipe do Processo não fica quebrada em silêncio (248).

Sobre o certame P1 da `127`: `maria` preside e `joao` avalia a Prova didática, com duas inscrições
atribuídas. É o menor cenário em que sair da comissão deixa trabalho sem dono.
"""

import html
import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avaliacoes.application.distribuicao import propor_rodizio
from processo_seletivo.avaliacoes.application.selectors import avaliacoes_paradas, resumo_da_etapa
from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao
from processo_seletivo.comissoes.application.comissao import remover_membro
from processo_seletivo.comissoes.domain.etapas import etapa_vigente
from processo_seletivo.comissoes.models import (
    AlocacaoAConferencia,
    AlocacaoEtapa,
    Funcao,
    MembroComissao,
)
from processo_seletivo.interface import andamento as a
from processo_seletivo.processos.models import ProcessoSeletivo
from processo_seletivo.resultados.application.prontidao import panorama_da_etapa
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_DE_ACESSOS
from processo_seletivo.seguranca.models import SuspensaoNaUnidade
from tests.fixtures.andamento import certame_p1, certame_s1
from tests.fixtures.comissao import alocar_em, constituir
from tests.fixtures.deliberacao import distribuir_na_hetero
from tests.fixtures.mesa import concluir_como
from tests.interface.conftest import identificar
from tests.interface.test_pendencias_da_etapa_restrita import _montar
from tests.seguranca.apoio import pessoa, vincular

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def p1(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_p1(gestor, api_client, manager_headers, process_payload)


def url_da_comissao(processo):
    return reverse("interface:comissao", args=[processo.id])


def url_das_alocacoes(processo):
    return reverse("interface:comissao", args=[processo.id])


def tirar(gestor, p1, nome="joao", chave="saida-248-0000000001"):
    return remover_membro(
        actor=gestor,
        processo_id=p1["processo"].id,
        membro_id=p1["membros"][nome].id,
        idempotency_key=chave,
        correlation_id="248",
    )


def concluir(p1, inscricao, nome="joao"):
    return concluir_como(p1, nome, inscricao)


def texto(resposta):
    corpo = resposta.content.decode().split("<main", 1)[1]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", corpo)).split())


def campos(resposta):
    return re.findall(
        r'type="hidden" name="(?!csrf)([^"]+)" value="([^"]*)"',
        resposta.content.decode().split('class="confirmar"', 1)[1],
    )


def reenviar(client, destino, resposta):
    dados = {}
    for nome, valor in campos(resposta):
        dados.setdefault(nome, []).append(html.unescape(valor))
    return client.post(destino, dados)


def escolhidas(resposta):
    return [
        html.unescape(v)
        for v in re.findall(r'name="escolhida" value="([^"]*)"', resposta.content.decode())
    ]


def do_centro(client, edital, subject="maria", papeis=()):
    identificar(client, subject, list(papeis))
    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    assert resposta.status_code == 200
    return resposta


def providencias(resposta, natureza):
    return [
        i.p
        for fase in resposta.context["centro"].fases
        for i in fase.providencias
        if i.p.natureza == natureza
    ]


# --- a avaliação parada ----------------------------------------------------------------------


def test_a_saida_vira_pedido_de_redistribuir_e_nao_de_avaliar(client, gestor, p1):
    """SC-8200: o que estava com quem saiu é de quem conduz, e o Centro não o dá a mais ninguém."""
    outro = constituir(
        gestor, p1["processo"], [("rita", Funcao.MEMBRO)], prefixo="outra-pessoa-248"
    )["rita"]
    alocar_em(gestor, p1["processo"], outro, p1["edital"], p1["etapa"])
    tirar(gestor, p1)

    resposta = do_centro(client, p1["edital"])

    atos = [p.ato for p in providencias(resposta, a.DISTRIBUIR)]
    assert "Redistribuir 2 inscrições de quem saiu da Etapa" in atos
    assert providencias(resposta, a.AVALIAR) == []
    [redistribuir] = [
        p for p in providencias(resposta, a.DISTRIBUIR) if p.ato.startswith("Redistribuir")
    ]
    assert redistribuir.sua and redistribuir.url.endswith("#avaliacoes-paradas")


def test_a_presidencia_ve_o_pedido_em_minhas_atividades(client, gestor, p1):
    tirar(gestor, p1)
    identificar(client, "maria", [])

    assert "Redistribuir 2 inscrições de quem saiu da Etapa" in texto(
        client.get(reverse("interface:minhas-etapas"))
    )


def test_dois_atos_da_mesma_etapa_sao_duas_linhas(client, gestor, p1):
    """FR-15116: com um concluído e um sem avaliador, a presidência tem dois atos na Prova."""
    concluir(p1, p1["inscricoes"][0])
    identificar(client, "maria", [])
    tela = texto(client.get(reverse("interface:minhas-etapas")))
    assert "Consolidar 1 inscrição pronta" in tela
    assert "Distribuir 1 inscrição sem avaliador suficiente" in tela


def test_quem_so_tem_a_alocacao_nao_e_dito_de_avaliar(client, gestor, p1):
    """FR-15102: a linha de avaliar nomeia quem tem o que concluir."""
    outro = constituir(gestor, p1["processo"], [("rita", Funcao.MEMBRO)], prefixo="rita-248")[
        "rita"
    ]
    alocar_em(gestor, p1["processo"], outro, p1["edital"], p1["etapa"])

    bloco = do_centro(client, p1["edital"]).context["quem_faz_o_que"]

    nomes = [
        [q.nome for q in linha.quem]
        for frente in bloco.frentes
        for linha in frente.linhas
        if linha.item.p.natureza == a.AVALIAR
    ]
    assert nomes == [["joao"]]


def test_retiradas_as_paradas_a_proposta_as_inclui(client, gestor, p1):
    """O caminho que a tela indica termina: retirar, propor, distribuir (US1, cenário 3)."""
    outro = constituir(gestor, p1["processo"], [("rita", Funcao.MEMBRO)], prefixo="caminho-248")[
        "rita"
    ]
    alocar_em(gestor, p1["processo"], outro, p1["edital"], p1["etapa"])
    tirar(gestor, p1)
    identificar(client, "maria", [])
    destino = reverse("interface:distribuicao", args=[p1["edital"].id, p1["etapa"]])
    pagina = client.get(destino)
    assert "joao : 2 avaliações. Saiu da comissão." in texto(pagina)
    paradas = pagina.context["paradas"][0]["atribuicoes"]

    client.post(
        reverse("interface:distribuicao-remover", args=[p1["edital"].id, p1["etapa"]]),
        {
            "atribuicao_id": [str(x.id) for x in paradas],
            "confirmar": "1",
            "chave_idempotencia": "retirar-paradas-248-001",
        },
    )

    proposta = propor_rodizio(
        actor=gestor,
        processo=p1["processo"],
        edital_id=p1["edital"].id,
        etapa_id=p1["etapa"],
        membro_ids=[str(outro.id)],
    )
    assert proposta["inscricoes"] == 3
    assert avaliacoes_paradas(edital=p1["edital"], etapa_id=p1["etapa"]) == []


def test_a_concluida_nao_e_parada_e_nada_dela_muda(client, gestor, p1):
    """FR-15106: autoria, estado e Atribuição da concluída ficam como estavam."""
    avaliacao = concluir(p1, p1["inscricoes"][0])
    antes = Avaliacao.objects.filter(atribuicao__inscricao=p1["inscricoes"][0]).values().get()
    assert avaliacao is not None

    tirar(gestor, p1)

    [grupo] = avaliacoes_paradas(edital=p1["edital"], etapa_id=p1["etapa"])
    assert [x.inscricao_id for x in grupo["atribuicoes"]] == [p1["inscricoes"][1].id]
    assert Avaliacao.objects.filter(pk=antes["id"]).values().get() == antes
    assert Atribuicao.objects.filter(ativo=True).count() == 2


def test_so_quem_continua_na_comissao_recebe_o_conselho_de_alocar_de_novo(client, gestor, p1):
    AlocacaoEtapa.objects.filter(membro=p1["membros"]["joao"]).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    identificar(client, "maria", [])
    destino = reverse("interface:distribuicao", args=[p1["edital"].id, p1["etapa"]])
    assert "Continua na comissão: alocar de novo também devolve" in texto(client.get(destino))

    alocar_em(gestor, p1["processo"], p1["membros"]["joao"], p1["edital"], p1["etapa"], chave="v-2")
    assert avaliacoes_paradas(edital=p1["edital"], etapa_id=p1["etapa"]) == []

    tirar(gestor, p1)
    pagina = texto(client.get(destino))
    assert "Saiu da comissão." in pagina and "alocar de novo" not in pagina


# --- as conferências -------------------------------------------------------------------------


def test_remover_confere_antes_e_diz_o_que_fica_parado(client, gestor, p1):
    concluir(p1, p1["inscricoes"][0])
    identificar(client, "maria", [])
    destino = url_da_comissao(p1["processo"])

    resposta = client.post(destino, {"acao": "remover", "membro_id": str(p1["membros"]["joao"].id)})

    assert resposta.status_code == 200
    corpo = texto(resposta)
    assert "1 avaliação pendente vai ficar sem quem a conclua" in corpo
    assert "A avaliação que já concluiu continua valendo (1)." in corpo
    assert MembroComissao.objects.get(pk=p1["membros"]["joao"].id).ativo

    assert reenviar(client, destino, resposta).status_code == 302
    assert not MembroComissao.objects.get(pk=p1["membros"]["joao"].id).ativo


def test_desmarcar_na_matriz_quem_tem_pendencia_confere_antes(client, gestor, p1):
    identificar(client, "maria", [])
    destino = url_das_alocacoes(p1["processo"])
    envio = {
        "acao": "distribuir",
        "escopo_membro": [str(m.id) for m in p1["membros"].values()],
        "escopo_etapa": [f"{p1['edital'].id}:{p1['etapa']}"],
        "chave_idempotencia": "matriz-248-000000000001",
    }

    resposta = client.post(destino, envio)

    assert resposta.status_code == 200
    assert "2 avaliações pendentes vão ficar sem quem as conclua" in texto(resposta)
    assert AlocacaoEtapa.objects.filter(membro=p1["membros"]["joao"], ativo=True).exists()
    assert reenviar(client, destino, resposta).status_code == 302
    assert not AlocacaoEtapa.objects.filter(membro=p1["membros"]["joao"], ativo=True).exists()


def test_o_botao_nenhum_da_coluna_tambem_confere(client, gestor, p1):
    identificar(client, "maria", [])
    coluna = f"{p1['edital'].id}:{p1['etapa']}"
    joao = p1["membros"]["joao"].id
    resposta = client.post(
        url_das_alocacoes(p1["processo"]),
        {
            "acao": "distribuir",
            "escopo_membro": [str(joao)],
            "escopo_etapa": [coluna],
            "celula": [f"{coluna}:{joao}"],
            "coluna_nenhum": coluna,
            "chave_idempotencia": "coluna-248-000000000001",
        },
    )
    assert resposta.status_code == 200
    assert "Confira antes de salvar" in texto(resposta)


def test_sem_pendencia_a_matriz_grava_direto(client, gestor, p1):
    rita = constituir(gestor, p1["processo"], [("rita", Funcao.MEMBRO)], prefixo="direto-248")[
        "rita"
    ]
    alocar_em(gestor, p1["processo"], rita, p1["edital"], p1["etapa"])
    identificar(client, "maria", [])
    resposta = client.post(
        url_das_alocacoes(p1["processo"]),
        {
            "acao": "distribuir",
            "escopo_membro": [str(rita.id)],
            "escopo_etapa": [f"{p1['edital'].id}:{p1['etapa']}"],
            "chave_idempotencia": "direto-248-000000000001",
        },
    )
    assert resposta.status_code == 302


# --- quem sai, sai da conferência ------------------------------------------------------------


def test_sair_da_comissao_encerra_a_conferencia_com_trilha(gestor, p1):
    conferencia = AlocacaoAConferencia.objects.create(
        membro=p1["membros"]["joao"],
        edital=p1["edital"],
        criado_em=timezone.now(),
        criado_por="teste",
        unidade_de_atuacao="cefor",
    )
    tirar(gestor, p1)

    conferencia.refresh_from_db()
    assert not conferencia.ativo and conferencia.inativado_por == gestor.subject
    evento = RegistroAuditoria.objects.get(aggregate_id=conferencia.id)
    assert "causa: saída da comissão" in evento.reason


# --- só entra quem tem conta -----------------------------------------------------------------


@pytest.fixture
def sem_seletor(monkeypatch):
    """A porta da inclusão como em produção, sem encerrar a sessão de quem testa."""
    from processo_seletivo.interface import views_da_equipe as views

    class Porta:
        def __getattr__(self, nome):
            return getattr(real, nome)

        @staticmethod
        def seletor_disponivel():
            return False

    real = views.identidade
    # Depois de identificar: a página de acesso usa o mesmo módulo, e sem o seletor não abre.
    return lambda: monkeypatch.setattr(views, "identidade", Porta())


@pytest.mark.parametrize("passo", ["", "confirmar"], ids=["conferencia", "salto"])
def test_quem_ninguem_conhece_nao_entra(client, seletor_ligado, processo_a, sem_seletor, passo):
    """SC-8201: também quando o pedido salta a conferência."""
    identificar(client, "carlos", ["gestor"])
    sem_seletor()
    resposta = client.post(
        url_da_comissao(processo_a),
        {
            "acao": "adicionar",
            "escolhida": "André Paiva,",
            "preside": "André Paiva",
            "passo": passo,
        },
    )
    assert "ninguém que já entrou no GPS tem este e-mail" in texto(resposta)
    corpo = resposta.content.decode()
    assert 'value="André Paiva,"' in corpo
    assert not MembroComissao.objects.exists()


def test_na_lista_so_a_desconhecida_fica_de_fora(client, seletor_ligado, processo_a, sem_seletor):
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])
    sem_seletor()
    destino = url_da_comissao(processo_a)

    resposta = client.post(
        destino,
        {"acao": "adicionar", "passo": "colar", "colada": "ana.costa@ifes.edu.br\nninguem"},
    )

    assert "não entra" in texto(resposta) and "Adicionar 1 pessoa" in texto(resposta)
    entram = {"acao": "adicionar", "passo": "confirmar", "escolhida": escolhidas(resposta)}
    depois = client.post(destino, entram, follow=True)
    assert "Ficou de fora: ninguem não entra" in texto(depois)
    assert [m.identity_subject for m in MembroComissao.objects.all()] == [ana.username]


def test_o_email_que_salta_a_conferencia_grava_a_pessoa(
    client, seletor_ligado, processo_a, sem_seletor
):
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana.costa@ifes.edu.br")
    identificar(client, "carlos", ["gestor"])
    sem_seletor()
    client.post(
        url_da_comissao(processo_a),
        {
            "acao": "adicionar",
            "escolhida": "ana.costa@ifes.edu.br",
            "passo": "confirmar",
        },
    )
    assert MembroComissao.objects.get().identity_subject == ana.username


# --- quem ainda não entra --------------------------------------------------------------------


def _membro(processo, subject, funcao=Funcao.MEMBRO, rotulo=""):
    return MembroComissao.objects.create(
        processo=processo,
        identity_subject=subject,
        display_label=rotulo,
        funcao=funcao,
        criado_em=timezone.now(),
        criado_por="teste",
    )


def _suspender(alguem, escopo):
    return SuspensaoNaUnidade.objects.create(
        pessoa=alguem,
        escopo=escopo,
        suspensa_em=timezone.now(),
        suspensa_por="teste",
        motivo="m",
    )


def test_as_telas_dizem_quem_nao_entra_e_quem_resolve(client, seletor_ligado, processo_a, edital_a):
    """SC-8202, e a palavra não depende da cor. Desde a `249`, integrar a comissão basta."""
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana@ifes.edu.br")
    bia = pessoa("prov-bia", nome="Bia Reis", email="bia@ifes.edu.br")
    celso = pessoa("prov-celso", nome="Celso Viana", email="celso@ifes.edu.br")
    vincular(celso, processo_a.institution_scope, ADMINISTRADOR_DE_ACESSOS)
    _membro(processo_a, ana.username, Funcao.PRESIDENTE)
    _membro(processo_a, bia.username)
    _suspender(ana, processo_a.institution_scope)
    identificar(client, "carlos", ["gestor"])

    tela = texto(client.get(url_da_comissao(processo_a)))

    assert "Ana Costa: com o acesso suspenso nesta unidade" in tela
    assert "Fale com Celso Viana." in tela
    assert "Com o acesso suspenso nesta unidade" in tela, "e também na linha da pessoa"
    assert "Bia Reis: " not in tela
    # Quem preside não consegue agir: a página diz quem responde enquanto isso (227).
    assert "A presidência está com o acesso suspenso" in tela


def test_a_suspensao_noutra_unidade_nao_aparece(client, seletor_ligado, processo_a):
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana@ifes.edu.br")
    _suspender(ana, "outra-unidade")
    _membro(processo_a, ana.username)
    identificar(client, "carlos", ["gestor"])
    assert "acesso suspenso" not in texto(client.get(url_da_comissao(processo_a)))


def test_o_membro_antigo_sem_conta_aparece_como_tal(
    client, seletor_ligado, processo_a, sem_seletor
):
    """FR-15114: o caso anterior aparece na tela, sem comando."""
    _membro(processo_a, "André Paiva")
    identificar(client, "carlos", ["gestor"])
    sem_seletor()
    tela = texto(client.get(url_da_comissao(processo_a)))
    assert "André Paiva: sem conta institucional O que foi digitado não é de ninguém" in tela


def test_a_identidade_de_demonstracao_nao_e_dita_sem_acesso(
    client, seletor_ligado, processo_a, comissao_de_a
):
    identificar(client, "carlos", ["gestor"])
    tela = texto(client.get(url_da_comissao(processo_a)))
    assert "Sem conta institucional" in tela and "não é de ninguém" not in tela


def test_quem_faz_o_que_marca_quem_esta_suspenso(client, gestor, p1):
    """A presidência suspensa deixa de conduzir (249, FR-15213); o avaliador suspenso é marcado."""
    ana = pessoa("prov-ana", nome="Ana Costa", email="ana@ifes.edu.br")
    MembroComissao.objects.filter(pk=p1["membros"]["joao"].pk).update(identity_subject=ana.username)
    assert "acesso suspenso" not in texto(do_centro(client, p1["edital"]))
    _suspender(ana, p1["processo"].institution_scope)
    assert "Ana Costa (com o acesso suspenso)" in texto(do_centro(client, p1["edital"]))


# --- por onde começar ------------------------------------------------------------------------


def test_o_processo_sem_presidencia_pede_a_comissao(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    edital = certame_s1(gestor, api_client, manager_headers, process_payload)["edital"]
    pagina = reverse("interface:processo-detalhe", args=[edital.processo_id])
    identificar(client, "carlos", ["gestor"])
    assert "Constituir a comissão" not in texto(client.get(pagina))

    MembroComissao.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    tela = texto(client.get(pagina))
    assert "Constituir a comissão" in tela and "Nenhuma ação sua no nível do Processo" not in tela
    # Quem não pode constituir não recebe o convite, e o Processo encerrado não pede nada (EC-5).
    identificar(client, "elisa", ["elaborador"])
    assert "Constituir a comissão" not in texto(client.get(pagina))
    ProcessoSeletivo.objects.filter(pk=edital.processo_id).update(status="ENCERRADO")
    identificar(client, "carlos", ["gestor"])
    assert "Constituir a comissão" not in texto(client.get(pagina))


def test_a_etapa_impedida_leva_a_comissao(client, gestor, p1):
    AlocacaoEtapa.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    MembroComissao.objects.update(ativo=False, inativado_em=timezone.now(), inativado_por="teste")
    corpo = do_centro(client, p1["edital"], "carlos", ["gestor"]).content.decode()
    destino = url_da_comissao(p1["processo"])
    assert f'<a href="{destino}">Designar a presidência</a>' in corpo


def test_incluir_em_lote_confirma_o_que_fez(client, seletor_ligado, processo_a):
    identificar(client, "carlos", ["gestor"])
    destino = url_da_comissao(processo_a)
    envio = {"acao": "adicionar", "escolhida": ["ana", "bia"], "passo": "confirmar"}
    resposta = client.post(destino, envio)
    assert "2 pessoas na equipe: ana, bia." in texto(client.get(resposta.url))


def test_duas_avaliacoes_uma_parada_e_outra_em_curso(
    client, gestor, api_client, manager_headers, seletor_ligado
):
    """EC-1: a mesma inscrição é de redistribuir para quem conduz e de avaliar para quem ficou."""
    agora = timezone.now()
    cenario = _montar(
        gestor,
        api_client,
        manager_headers,
        seed=6848,
        inicio=agora - timedelta(days=1),
        fim=agora + timedelta(days=3),
    )
    distribuir_na_hetero(cenario, gestor, cenario["inscricoes"], chave="hetero-248-lote-0001")
    tirar(gestor, cenario, nome="ana")

    etapa = etapa_vigente(cenario["edital"], cenario["hetero"])
    resumo = resumo_da_etapa(
        edital=cenario["edital"],
        etapa=etapa,
        panorama=panorama_da_etapa(edital=cenario["edital"], etapa=etapa),
    )
    assert (resumo["paradas"], resumo["sem_quem_conclua"], resumo["carentes"]) == (2, 0, 0)

    resposta = do_centro(client, cenario["edital"])
    assert "Redistribuir 2 inscrições de quem saiu da Etapa" in [
        p.ato for p in providencias(resposta, a.DISTRIBUIR)
    ]
    [avaliar] = [
        p for p in providencias(resposta, a.AVALIAR) if p.chave[1] == str(cenario["hetero"])
    ]
    assert "bruno 2" in avaliar.ato and "ana" not in avaliar.ato
