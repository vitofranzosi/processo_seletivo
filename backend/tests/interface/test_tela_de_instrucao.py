"""A tela própria de instrução do recurso: quem entra, o que vê e o que fica na trilha (197).

```text
quem entra        a base da gestão da comissão — gerir a comissão, ou presidir o Processo
                  julgar não é exigido, e não basta (FR-9951)
o que vê          a peça pelo protocolo, objeto e situação; o que já foi anexado; se há parecer
                  a fundamentação e os documentos, só a quem pode anexar documento (FR-9953)
o que nunca vê    quem recorreu, o protocolo da inscrição, o texto do parecer, a admissibilidade
                  e a decisão além da situação (FR-9954, FR-9955)
a trilha          uma leitura por abertura de recurso em curso, sem conteúdo (FR-9958)
```

O cenário é o da `036`: a peça admitida contra um Resultado eliminado com parecer, e um documento
na inscrição. A presidência do Processo é `maria`, sem papel nenhum na unidade.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.interface.identidade import CHAVE_SESSAO
from processo_seletivo.recursos.application.instruir import (
    JA_ENCERRADO,
    NADA_A_INSTRUIR,
    OPERACAO,
    OPERACAO_DE_LEITURA,
    SEM_ALCANCE_DO_DOCUMENTO,
    SEM_ALCANCE_DO_DOCUMENTO_SO,
)
from processo_seletivo.recursos.models import AtoDeInstrucao
from tests.fixtures.instrucao import (
    INSTRUTORA,
    JULGADORA,
    PARECER,
    cenario_instruivel,
    decidir_a_peca,
    inadmitir_a_peca,
    outra_peca,
)
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

PRESIDENCIA = "maria"
FUNDAMENTACAO = "A prova didática entregue não foi considerada no parecer."
#: Toda palavra de admissibilidade e de decisão que a tela não pode oferecer (FR-9955, SC-3752).
#: A situação ("Admitido, aguardando julgamento") é a única exceção, e sai do corpo antes da busca.
DO_JULGAMENTO = ("Admitir", "admissibilidade", "Julgar", "julgamento", "Decidir", "motivação")


@pytest.fixture
def instruivel(raiz_de_arquivos, gestor, api_client, manager_headers, process_payload):
    return cenario_instruivel(
        gestor, api_client, manager_headers, process_payload, seed=171, codigo="1971"
    )


def tela(instruivel):
    return reverse("interface:recurso-instrucao", args=[instruivel["recurso"].id])


def lista(instruivel):
    return reverse("interface:recursos-a-instruir", args=[instruivel["inscricao"].edital_id])


def envio(instruivel):
    return reverse("interface:recurso-instruir", args=[instruivel["recurso"].id])


def principal(resposta):
    corpo = resposta.content.decode()
    achado = re.search(r"<main[^>]*>(.*)</main>", corpo, re.DOTALL)
    return achado.group(1) if achado else corpo


def abrir(client, instruivel, *, quem=PRESIDENCIA, papeis=()):
    identificar(client, quem, list(papeis))
    resposta = client.get(tela(instruivel))
    assert resposta.status_code == 200, resposta.content.decode()[:600]
    return principal(resposta)


def leituras(instruivel):
    return list(
        RegistroAuditoria.objects.filter(
            operation=OPERACAO_DE_LEITURA, aggregate_id=instruivel["recurso"].pk
        ).order_by("occurred_at")
    )


# --- US1: a presidência instrui sem julgar ------------------------------------------------------


def test_a_presidencia_sem_papel_anexa_o_parecer_e_le_o_retorno(client, seletor_ligado, instruivel):
    """SC-3750: pela interface, sem nenhum papel na unidade, e sem que as capacidades mudem."""
    corpo = abrir(client, instruivel)
    assert "Anexar o parecer atacado" in corpo
    resposta = client.post(envio(instruivel), {"parecer": "sim", "razao": "O que se contesta."})

    assert resposta.status_code == 302
    assert resposta["Location"] == f"{tela(instruivel)}?instruido=1"
    [ato] = AtoDeInstrucao.objects.filter(recurso=instruivel["recurso"])
    assert ato.especie == AtoDeInstrucao.Especie.PARECER and ato.instruido_por == PRESIDENCIA
    corpo = principal(client.get(resposta["Location"]))
    assert "Instrução registrada." in corpo
    # O que vem depois de instruir, e as voltas (198, FR-10002, FR-10005).
    assert "Voltar ao Centro de Controle do Edital" in corpo
    assert "Voltar aos recursos a instruir" in corpo
    assert "O parecer atacado, em" in corpo and "O que se contesta." in corpo
    # O que já foi anexado não é oferecido de novo, e a tela diz por quê.
    assert "Anexar o parecer atacado" not in corpo
    assert "O parecer atacado já foi anexado." in corpo
    # Nenhum papel foi concedido pelo caminho: quem instruiu continua sem papel na unidade.
    assert client.session[CHAVE_SESSAO]["papeis"] == []


def test_a_lista_leva_a_tela_e_mostra_so_os_recursos_em_curso(client, seletor_ligado, instruivel):
    segunda = outra_peca(instruivel)
    identificar(client, PRESIDENCIA, [])

    corpo = principal(client.get(lista(instruivel)))

    assert tela(instruivel) in corpo
    assert reverse("interface:recurso-instrucao", args=[segunda.id]) in corpo
    assert "Admitido, aguardando julgamento" in corpo
    # FR-9963: nem quem recorreu, nem o protocolo da inscrição, nem a fundamentação.
    for inscricao in (instruivel["inscricao"], instruivel["outra_inscricao"]):
        assert inscricao.nome not in corpo
        assert inscricao.protocolo not in corpo
    assert FUNDAMENTACAO not in corpo
    # Nem link para a lista de quem julga (UX-1652).
    assert reverse("interface:recursos", args=[instruivel["inscricao"].edital_id]) not in corpo

    decidir_a_peca(instruivel)
    corpo = principal(client.get(lista(instruivel)))
    assert tela(instruivel) not in corpo


def test_duas_instrucoes_sucessivas_e_o_envio_repetido(client, seletor_ligado, instruivel):
    """Instruir de novo acrescenta; o duplo clique continua sendo um ato só (036)."""
    identificar(client, INSTRUTORA, ["gestor"])
    pedido = {"parecer": "sim", "razao": "O parecer é o que se contesta."}

    client.post(envio(instruivel), pedido)
    client.post(envio(instruivel), pedido)
    client.post(envio(instruivel), {"documento": [str(instruivel["documento"].id)]})

    especies = sorted(
        AtoDeInstrucao.objects.filter(recurso=instruivel["recurso"]).values_list(
            "especie", flat=True
        )
    )
    assert especies == ["DOCUMENTO", "PARECER"]
    corpo = abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"])
    assert "Anexar o" not in corpo
    assert "Não há mais o que anexar a este recurso." in corpo


def test_a_recusa_volta_na_propria_tela_com_o_que_foi_digitado(client, seletor_ligado, instruivel):
    identificar(client, PRESIDENCIA, [])

    resposta = client.post(envio(instruivel), {"razao": "Faltou marcar."})

    assert resposta.status_code == 422
    corpo = principal(resposta)
    assert NADA_A_INSTRUIR in corpo
    assert "Faltou marcar." in corpo
    assert "Anexar o parecer atacado" in corpo


def test_o_desfecho_entre_abrir_e_enviar_e_dito_na_tela(client, seletor_ligado, instruivel):
    abrir(client, instruivel)
    decidir_a_peca(instruivel)

    resposta = client.post(envio(instruivel), {"parecer": "sim"})

    assert resposta.status_code == 409
    assert JA_ENCERRADO.split(" — ")[0] in principal(resposta)
    assert not AtoDeInstrucao.objects.filter(recurso=instruivel["recurso"]).exists()


def test_quem_perde_a_base_entre_abrir_e_enviar_e_recusado(client, seletor_ligado, instruivel):
    """A tela não guarda autorização de uma leitura para o envio: a porta pergunta de novo."""
    from django.utils import timezone

    from processo_seletivo.comissoes.models import MembroComissao

    abrir(client, instruivel)
    MembroComissao.objects.filter(identity_subject=PRESIDENCIA).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="carlos"
    )

    resposta = client.post(envio(instruivel), {"parecer": "sim"})

    assert resposta.status_code == 403
    assert "gerir a comissão" in resposta.content.decode()
    assert not AtoDeInstrucao.objects.filter(recurso=instruivel["recurso"]).exists()


# --- US2: só o que se precisa para instruir -----------------------------------------------------


def test_a_presidencia_nao_ve_a_fundamentacao_nem_os_documentos(client, seletor_ligado, instruivel):
    """Q-INS-1 e Q-INS-2: sem a permissão de consultar inscrições, anexa só o parecer."""
    corpo = abrir(client, instruivel)

    assert instruivel["recurso"].protocolo in corpo
    assert "Admitido, aguardando julgamento" in corpo
    assert FUNDAMENTACAO not in corpo
    assert instruivel["documento"].nome_original not in corpo
    assert SEM_ALCANCE_DO_DOCUMENTO in corpo


def test_depois_do_parecer_a_presidencia_continua_lendo_o_que_falta(
    client, seletor_ligado, instruivel
):
    """Contrato, bloco 4: "Não há mais o que anexar" seria falso para quem não anexa documento."""
    identificar(client, PRESIDENCIA, [])
    client.post(envio(instruivel), {"parecer": "sim"})

    corpo = abrir(client, instruivel)

    assert SEM_ALCANCE_DO_DOCUMENTO_SO in corpo
    # "O parecer atacado continua instruível" seria falso: ele acabou de ser anexado.
    assert SEM_ALCANCE_DO_DOCUMENTO not in corpo
    assert "Não há mais o que anexar" not in corpo


def test_quem_pode_anexar_documento_ve_a_fundamentacao_e_os_documentos(
    client, seletor_ligado, instruivel
):
    corpo = abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"])

    assert FUNDAMENTACAO in corpo
    assert "Anexar o parecer atacado" in corpo
    assert f"Anexar o documento — {instruivel['documento'].nome_original}" in corpo
    assert SEM_ALCANCE_DO_DOCUMENTO not in corpo


def test_decidido_a_tela_diz_e_nao_oferece_nem_mostra_a_peca(client, seletor_ligado, instruivel):
    """FR-9957: com desfecho, não se instrui mais, e a fundamentação sai."""
    identificar(client, INSTRUTORA, ["gestor"])
    client.post(envio(instruivel), {"parecer": "sim"})
    decidir_a_peca(instruivel)

    corpo = abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"])

    assert "Este recurso já teve desfecho (com a decisão). Não se instrui mais." in corpo
    assert "O parecer atacado, em" in corpo
    assert envio(instruivel) not in corpo
    assert FUNDAMENTACAO not in corpo


def test_inadmitido_tambem_encerra(
    client, seletor_ligado, raiz_de_arquivos, gestor, api_client, manager_headers, process_payload
):
    """A inadmissão é o outro desfecho, e a `036` a esqueceu uma vez (FR-529)."""
    montado = cenario_instruivel(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=172,
        codigo="1972",
        admitir_a_peca=False,
    )
    corpo = abrir(client, montado, quem=INSTRUTORA, papeis=["gestor"])
    assert "Aguardando análise de admissibilidade" in corpo
    assert "Anexar o parecer atacado" in corpo

    inadmitir_a_peca(montado)
    corpo = abrir(client, montado, quem=INSTRUTORA, papeis=["gestor"])

    assert "Este recurso já teve desfecho (com a inadmissão). Não se instrui mais." in corpo
    assert FUNDAMENTACAO not in corpo


def test_nenhum_estado_mostra_quem_recorreu_o_parecer_ou_o_julgamento(
    client, seletor_ligado, instruivel
):
    """FR-9954, FR-9955, SC-3752: em curso, instruído e com desfecho."""
    estados = []
    estados.append(abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"]))
    client.post(envio(instruivel), {"parecer": "sim"})
    estados.append(abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"]))
    decidir_a_peca(instruivel)
    estados.append(abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"]))

    for corpo in estados:
        assert instruivel["inscricao"].nome not in corpo
        assert instruivel["inscricao"].protocolo not in corpo
        assert PARECER not in corpo
        sem_a_situacao = re.sub(r'<p class="sub">.*?</p>', "", corpo, flags=re.DOTALL)
        for palavra in DO_JULGAMENTO:
            assert palavra not in sem_a_situacao, palavra
        for rota in ("interface:recurso", "interface:recurso-admitir", "interface:recurso-julgar"):
            assert reverse(rota, args=[instruivel["recurso"].id]) + '"' not in corpo


def test_as_duas_respostas_nao_ficam_no_cache(client, seletor_ligado, instruivel):
    identificar(client, INSTRUTORA, ["gestor"])

    for caminho in (tela(instruivel), lista(instruivel)):
        assert "no-store" in client.get(caminho)["Cache-Control"]


# --- US3: instruir e julgar continuam separados -------------------------------------------------


@pytest.mark.parametrize(
    "quem,papeis",
    [(JULGADORA, ["julgador"]), ("ninguem.aqui", [])],
    ids=["so-julga", "sem-base"],
)
def test_sem_a_base_as_tres_rotas_recusam_com_a_frase_das_bases(
    client, seletor_ligado, instruivel, quem, papeis
):
    """FR-9951, FR-9952, SC-3751: julgar não basta, e a recusa diz o que bastaria."""
    identificar(client, quem, papeis)

    for resposta in (
        client.get(tela(instruivel)),
        client.get(lista(instruivel)),
        client.post(envio(instruivel), {"parecer": "sim"}),
    ):
        assert resposta.status_code == 403
        corpo = resposta.content.decode()
        assert "gerir a comissão" in corpo and "preside este Processo" in corpo
    assert not AtoDeInstrucao.objects.exists()


@pytest.mark.parametrize(
    "quem,papeis",
    [(PRESIDENCIA, []), (PRESIDENCIA, ["julgador"]), (INSTRUTORA, ["gestor"])],
    ids=["presidencia", "preside-e-julga", "gestor"],
)
def test_com_a_base_as_tres_rotas_abrem(client, seletor_ligado, instruivel, quem, papeis):
    identificar(client, quem, papeis)

    assert client.get(tela(instruivel)).status_code == 200
    assert client.get(lista(instruivel)).status_code == 200
    assert client.post(envio(instruivel), {"parecer": "sim"}).status_code == 302


def test_outra_unidade_recebe_recurso_nao_encontrado(client, seletor_ligado, instruivel):
    identificar(client, INSTRUTORA, ["gestor"], escopo="outra-unidade")

    assert client.get(tela(instruivel)).status_code == 404
    assert client.get(lista(instruivel)).status_code == 404
    assert client.post(envio(instruivel), {"parecer": "sim"}).status_code == 404


def test_a_peca_de_quem_julga_tem_o_link_e_nao_o_formulario(client, seletor_ligado, instruivel):
    """FR-9960: quem preside e julga encontra o caminho; o formulário mora na tela de instrução."""
    identificar(client, PRESIDENCIA, ["julgador"])
    corpo = principal(client.get(reverse("interface:recurso", args=[instruivel["recurso"].id])))

    assert tela(instruivel) in corpo and "Instruir este recurso" in corpo
    assert envio(instruivel) not in corpo
    assert "Anexar o parecer" not in corpo

    decidir_a_peca(instruivel)
    corpo = principal(client.get(reverse("interface:recurso", args=[instruivel["recurso"].id])))
    assert tela(instruivel) not in corpo


# --- US4: a trilha diz quem leu para instruir ---------------------------------------------------


def test_cada_abertura_em_curso_registra_a_leitura_com_a_base_e_o_escopo(
    client, seletor_ligado, instruivel
):
    """FR-9958, SC-3753: autor, base e escopo; nunca o texto da peça, do parecer ou do arquivo."""
    abrir(client, instruivel)
    abrir(client, instruivel, quem=INSTRUTORA, papeis=["gestor"])
    identificar(client, PRESIDENCIA, [])
    client.get(lista(instruivel))

    presidencia, gestora = leituras(instruivel)
    assert (presidencia.actor_subject, presidencia.permission) == (PRESIDENCIA, "comissao:presidir")
    assert presidencia.reason.endswith("para instruir: sem a fundamentação.")
    assert (gestora.actor_subject, gestora.permission) == (INSTRUTORA, "comissao:gerir")
    assert "com a fundamentação; 1 documento(s) listado(s)." in gestora.reason
    for registro in (presidencia, gestora):
        assert FUNDAMENTACAO not in registro.reason
        assert PARECER not in registro.reason
        assert instruivel["documento"].nome_original not in registro.reason


def test_com_desfecho_a_abertura_nao_registra_e_o_ato_continua_registrado(
    client, seletor_ligado, instruivel
):
    """FR-9957 e FR-9959: sem peça exibida, não há leitura; o ato grava a trilha como na `036`."""
    identificar(client, PRESIDENCIA, [])
    client.post(envio(instruivel), {"parecer": "sim", "razao": "Uma razão que não vai à trilha."})
    decidir_a_peca(instruivel)

    abrir(client, instruivel)

    assert leituras(instruivel) == []
    [ato] = RegistroAuditoria.objects.filter(operation=OPERACAO)
    assert ato.permission == "comissao:presidir"
    assert "Uma razão" not in ato.reason


def test_o_orcamento_da_tela_nao_cresce_com_os_atos(
    client, seletor_ligado, instruivel, django_assert_max_num_queries, django_assert_num_queries
):
    """R-011: o número de consultas é o mesmo com um ato e com dois."""
    identificar(client, INSTRUTORA, ["gestor"])
    client.post(envio(instruivel), {"parecer": "sim"})
    client.get(tela(instruivel))
    with django_assert_max_num_queries(30) as contexto:
        client.get(tela(instruivel))
    com_um = len(contexto)

    client.post(envio(instruivel), {"documento": [str(instruivel["documento"].id)]})
    client.get(tela(instruivel))
    with django_assert_num_queries(com_um):
        client.get(tela(instruivel))


def test_a_pagina_do_edital_oferece_a_lista_a_quem_instrui_e_so_a_ele(
    client, seletor_ligado, instruivel
):
    """A porta da iniciativa (197, FR-9964): sem depender da pendência de Minhas atividades.

    Minhas atividades só cobra o parecer a anexar; anexar documento por iniciativa precisa de um
    caminho que exista mesmo sem linha nenhuma, e ele é a ação do Edital.
    """
    centro = reverse("interface:detalhe", args=[instruivel["inscricao"].edital_id])
    anterior = reverse("interface:pagina-anterior", args=[instruivel["inscricao"].edital_id])

    identificar(client, PRESIDENCIA, [])
    assert "recursos-a-instruir" in {a.chave for a in client.get(anterior).context["acoes"]}
    assert lista(instruivel) in principal(client.get(centro))

    identificar(client, JULGADORA, ["julgador"])
    assert "recursos-a-instruir" not in {a.chave for a in client.get(anterior).context["acoes"]}
    assert lista(instruivel) not in principal(client.get(centro))
