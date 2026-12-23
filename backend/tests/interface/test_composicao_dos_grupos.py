"""Os grupos de prioridade na composição: a lista, a caixa do marco e a da Etapa (204, T027)."""

import re
from html import unescape
from pathlib import Path

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.models import EtapaAvaliacao, GrupoDePrioridade
from processo_seletivo.editais.models.perfis import MarcoClassificatorio
from tests.interface.conftest import ETAPA_CLASSIFICATORIA, ETAPA_SO_ELIMINATORIA
from tests.interface.test_compor import PERFIL
from tests.interface.test_compor_classificacao import marco_form

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

A = "aaaaaaaa-0000-4000-8000-00000000f001"
B = "aaaaaaaa-0000-4000-8000-00000000f002"
CAIXA_DO_MARCO = f"marco-{PERFIL}-0-groupPriority"


def grupos_form(*grupos):
    """`(id, ordem, nome, definição)` por grupo, no índice em que chega ao formulário."""
    dados = {"grupos-na-tela": "1"}
    for n, (ident, ordem, nome, definicao) in enumerate(grupos, start=1):
        dados.update(
            {
                f"grupo-{n}-id": ident,
                f"grupo-{n}-order": str(ordem),
                f"grupo-{n}-nome": nome,
                f"grupo-{n}-definicao": definicao,
            }
        )
    return dados


DOIS = (
    (A, 1, "Servidores do Ifes", "Servidores ativos do Ifes."),
    (B, 2, "Demais candidatos", "Quem não é do outro grupo."),
)


def url(edital, etapa="classificacao"):
    return reverse("interface:compor-etapa", args=[edital.id, etapa])


def gravar(client, edital, *grupos, **marco):
    return client.post(url(edital), {**marco_form(**marco), **grupos_form(*grupos)})


def nomes(edital):
    return list(edital.grupos_de_prioridade.values_list("nome", flat=True))


def test_edital_sem_grupos_nasce_com_a_lista_vazia(client, com_etapas):
    corpo = client.get(url(com_etapas)).content.decode()
    assert 'id="lista-dos-grupos"' in corpo
    assert 'fieldset class="linha grupo"' not in corpo
    assert "Acrescentar grupo" in corpo


def test_grava_a_lista_na_ordem_e_a_devolve(client, com_etapas):
    assert gravar(client, com_etapas, *DOIS).status_code == 302
    assert nomes(com_etapas) == ["Servidores do Ifes", "Demais candidatos"]

    corpo = client.get(url(com_etapas)).content.decode()
    assert corpo.index("Servidores do Ifes") < corpo.index("Demais candidatos")
    assert corpo.count("maior prioridade</span>") == 2, "a folha mostra só a da primeira linha"


def test_a_ordem_e_a_do_campo_e_a_identidade_acompanha_o_grupo(client, com_etapas):
    gravar(client, com_etapas, *DOIS)
    trocados = ((A, 2, *DOIS[0][2:]), (B, 1, *DOIS[1][2:]))
    assert gravar(client, com_etapas, *trocados).status_code == 302
    assert [str(g.id) for g in com_etapas.grupos_de_prioridade.all()] == [B, A]


def test_a_mesma_lista_nao_enche_a_trilha(client, com_etapas):
    gravar(client, com_etapas, *DOIS)
    gravar(client, com_etapas, *DOIS)
    atos = RegistroAuditoria.objects.filter(operation="ALTERAR_GRUPOS_DE_PRIORIDADE")
    assert atos.count() == 1


@pytest.mark.parametrize(
    ("grupos", "ancora", "trecho"),
    [
        (((A, 1, "", "x"), DOIS[1]), "grupo-1-nome", "Informe o nome do 1º grupo"),
        ((DOIS[0], (B, 2, "Demais", "")), "grupo-2-definicao", "Informe a definição"),
        ((DOIS[0], (B, 2, "SERVIDORES DO IFES", "x")), "grupo-2-nome", "repete o nome"),
        ((DOIS[0],), "grupos-de-prioridade", "Com um grupo só"),
    ],
)
def test_a_recusa_nomeia_o_campo_e_devolve_o_digitado(client, com_etapas, grupos, ancora, trecho):
    resposta = gravar(client, com_etapas, *grupos)
    corpo = unescape(resposta.content.decode())
    assert resposta.status_code == 200
    assert trecho in corpo
    assert f'href="#{ancora}"' in corpo and f'id="{ancora}"' in corpo
    assert DOIS[0][3] in corpo or grupos[0][0] == A
    assert not GrupoDePrioridade.objects.filter(edital=com_etapas).exists()
    assert not MarcoClassificatorio.objects.filter(perfil__edital=com_etapas).exists()


def test_a_prioridade_do_marco_grava_e_sobrevive_a_outra_etapa(client, com_etapas):
    gravar(client, com_etapas, *DOIS, **{CAIXA_DO_MARCO: "1"})
    marco = MarcoClassificatorio.objects.get(perfil__edital=com_etapas)
    assert marco.prioridade_por_grupo
    assert re.search(
        rf'id="{CAIXA_DO_MARCO}"[^>]* checked', client.get(url(com_etapas)).content.decode()
    )

    client.post(
        url(com_etapas, "etapas"),
        {
            "etapa-0-id": ETAPA_CLASSIFICATORIA,
            "etapa-0-name": "Prova didática",
            "etapa-0-order": "1",
            "etapa-0-weight": "2",
            "etapa-0-classificatory": "on",
            "etapa-0-provesPriorityGroup": "1",
        },
    )
    marco = MarcoClassificatorio.objects.get(perfil__edital=com_etapas)
    assert marco.prioridade_por_grupo, "gravar as Etapas não apaga a prioridade do marco"
    assert nomes(com_etapas) == [DOIS[0][2], DOIS[1][2]]
    assert EtapaAvaliacao.objects.get(edital=com_etapas).comprova_o_grupo


def test_tirar_os_grupos_tira_a_prioridade_e_a_comprovacao(client, com_etapas):
    """A caixa some da tela com o último grupo: gravada marcada, ninguém mais a corrigiria."""
    gravar(client, com_etapas, *DOIS, **{CAIXA_DO_MARCO: "1"})
    EtapaAvaliacao.objects.filter(pk=ETAPA_SO_ELIMINATORIA).update(comprova_o_grupo=True)

    assert gravar(client, com_etapas, **{CAIXA_DO_MARCO: "1"}).status_code == 302
    assert nomes(com_etapas) == []
    assert not MarcoClassificatorio.objects.get(perfil__edital=com_etapas).prioridade_por_grupo
    assert not EtapaAvaliacao.objects.filter(edital=com_etapas, comprova_o_grupo=True).exists()


def test_envio_que_nao_desenhou_os_grupos_nao_os_apaga(client, com_etapas):
    gravar(client, com_etapas, *DOIS)
    client.post(url(com_etapas), marco_form())
    assert nomes(com_etapas) == [DOIS[0][2], DOIS[1][2]]


def test_a_etapa_so_pergunta_da_comprovacao_com_grupos(client, com_etapas):
    pergunta = "É nesta Etapa que o grupo se comprova"
    novo = reverse("interface:fragmento-etapa", args=[com_etapas.id])
    assert pergunta not in client.get(url(com_etapas, "etapas")).content.decode()
    assert pergunta not in client.get(novo).content.decode()

    gravar(client, com_etapas, *DOIS)
    assert pergunta in client.get(url(com_etapas, "etapas")).content.decode()
    assert pergunta in client.get(novo).content.decode()


def test_a_caixa_do_marco_depende_dos_grupos_na_folha(client, com_etapas):
    """Sem grupo, a folha a esconde; com o primeiro acrescentado, ela aparece sem recarregar."""
    gravar(client, com_etapas, *DOIS)
    corpo = client.get(url(com_etapas)).content.decode()
    assert '<p class="opcao so-com-grupos">' in corpo
    assert "Obrigatória no marco que decide" in corpo
    folha = Path(finders.find("interface/telas/compor-classificacao.css")).read_text()
    assert "#formulario:not(:has(fieldset.grupo)) .so-com-grupos{display:none}" in folha


def test_o_marco_por_sorteio_nao_pergunta_a_prioridade(client, com_etapas):
    dados = {
        f"marco-{PERFIL}-0-id": A,
        f"marco-{PERFIL}-0-orderProduction": "POR_SORTEIO",
        CAIXA_DO_MARCO: "1",
    }
    recompor = reverse("interface:fragmento-marco-recomposto", args=[PERFIL, 0])
    corpo = client.get(recompor, {**dados, "edital": str(com_etapas.id)}).content.decode()
    assert "groupPriority" not in corpo


def test_o_grupo_novo_nasce_com_identidade(client, com_etapas):
    corpo = client.get(reverse("interface:fragmento-grupo"), {"indice": "7"}).content.decode()
    assert re.search(r'name="grupo-\d+-id" value="[0-9a-f-]{36}"', corpo)


def test_a_previa_mostra_o_grupo_de_cada_um(client, com_etapas):
    """FR-10817: o grupo na linha, e como cada um entrou na faixa."""
    corte = {
        f"marco-{PERFIL}-0-orderProduction": "POR_PONTUACAO",
        f"marco-{PERFIL}-0-cutTargetKind": "FIXED",
        f"marco-{PERFIL}-0-cutTargetCount": "10",
        f"marco-{PERFIL}-0-cutSurplusCount": "2",
        f"marco-{PERFIL}-0-cutTieOutcome": "ADMITS_SURPLUS",
        f"marco-{PERFIL}-0-cutGovernedStage": "NONE",
        f"marco-{PERFIL}-0-cutContinuation": "NONE",
    }
    gravar(client, com_etapas, *DOIS)
    previa = reverse("interface:fragmento-previa-da-classificacao", args=[PERFIL, 0])
    pedido = {**marco_form(**corte), "edital": str(com_etapas.id), "vista": "detalhe"}

    sem = client.get(previa, pedido).content.decode()
    com = client.get(previa, {**pedido, CAIXA_DO_MARCO: "1"}).content.decode()
    assert "etiqueta-grupo" not in sem and "Classificação completa" in sem
    assert "Servidores do Ifes: pela prioridade" in com
    assert "Demais candidatos: para completar" in com
    assert '<th scope="col">Grupo</th>' in com
