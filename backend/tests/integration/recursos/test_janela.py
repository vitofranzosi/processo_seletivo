"""A janela aplicada — dentro do prazo interpõe, depois do prazo não, e sem prazo não se interpõe.

```text
declarada e aberta    interpõe, e a peça grava os dois instantes
declarada e fechada   recusa citando a norma, a abertura e o encerramento
sem resposta          lida como "não cabe": a ação não aparece e a interposição é recusada
dois marcos           basta que QUALQUER janela esteja aberta — e, sem nenhuma, não se interpõe
```

**A janela é gravada na peça, e não recalculada depois** (FR-024): recalcular na leitura responderia
com a norma de hoje sobre um ato de ontem.

**Sem prazo que o sistema saiba contar, não se interpõe** (209, FR-11320, FR-11321). Até a `209` o
marco que calava aceitava recurso sem prazo — quatrocentos dias depois, contra o definitivo, com o
documento sem uma palavra sobre recurso —, e era o que a `018` especificava (FR-028). A publicação
passou a recusar o marco que cala; o conteúdo sem resposta que estes testes gravam direto no banco
é o do acervo de homologação anterior à regra, e é lido como o do marco que nega.
"""

import json

import pytest

from processo_seletivo.recursos.models import Recurso
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.divulgacao import (
    emitir,
    envelhecer_a_publicacao,
    montar_marco,
    pontuar,
    publicar_o_ato,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

JANELA_DE_CINCO = {"admits": True, "durationDays": 5, "unit": "DIAS_CORRIDOS"}


# O conteúdo publicado fica como a fixture o publicou — "não cabe". `None`, passado de propósito,
# grava o marco **sem resposta**: o que a publicação recusa desde a `209`, e que só existe no acervo
# de homologação anterior a ela.
SEM_MEXER = object()
SEM_RESPOSTA = None


def montar(gestor, api_client, manager_headers, process_payload, *, seed, codigo, janela=SEM_MEXER):
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=seed,
        codigo=codigo,
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["55.0000", "90.0000"], primeiro=seed * 10 + 1, sufixo=str(seed)
    )
    if janela is not SEM_MEXER:
        _declarar_janela(cenario, cenario["marco"], janela)
    cenario["ato"] = emitir(cenario, gestor, chave=f"emitir-janela-{seed}")
    cenario["publicacao"] = publicar_o_ato(cenario, chave=f"publicar-janela-{seed}")
    return cenario


def _declarar_janela(cenario, marco_id, janela):
    """Declara a janela **no conteúdo publicado**, que é onde a norma mora.

    Pela via curta, e é deliberado: o que estes testes exercitam é a **aplicação** da janela, e o
    caminho de elaboração já é exercitado por `tests/contract/test_elevacao_degrau_8.py` e pelo
    formulário do marco. Montá-lo aqui de novo tornaria cada caso três vezes mais lento sem provar
    nada a mais.
    """
    versao = cenario["edital"].versoes_consolidadas.latest("materialized_at")
    conteudo = versao.content
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            if str(marco.get("id")) == str(marco_id):
                marco["appealWindow"] = janela
    _escrever_direto(
        "publicacoes_versaoconsolidada",
        "versao_consolidada_append_only",
        "UPDATE publicacoes_versaoconsolidada SET content = %s WHERE id = %s",
        [json.dumps(conteudo), versao.pk],
    )


def _enumerar_etapa(cenario, marco_id, etapa_id):
    """Faz o marco enumerar também aquela Etapa, no conteúdo publicado."""
    versao = cenario["edital"].versoes_consolidadas.latest("materialized_at")
    conteudo = versao.content
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            if str(marco.get("id")) == str(marco_id) and str(etapa_id) not in marco["stages"]:
                marco["stages"] = [str(etapa_id), *marco["stages"]]
    _escrever_direto(
        "publicacoes_versaoconsolidada",
        "versao_consolidada_append_only",
        "UPDATE publicacoes_versaoconsolidada SET content = %s WHERE id = %s",
        [json.dumps(conteudo), versao.pk],
    )


def _escrever_direto(tabela, gatilho, comando, parametros):
    """Escreve num agregado append-only, com o gatilho desligado pelo tempo da escrita.

    **Não é contorno da garantia**: é o único jeito de exercitar hoje o efeito de uma norma
    publicada há dez dias e de um Edital que declarou janela — sem esperar dez dias, e sem montar o
    caminho de Retificação inteiro, que já tem testes próprios. O que se prova aqui é a
    **aplicação** da janela, e ela lê o que o banco tem.
    """
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(f"ALTER TABLE {tabela} DISABLE TRIGGER {gatilho}")
        cursor.execute(comando, parametros)
        cursor.execute(f"ALTER TABLE {tabela} ENABLE TRIGGER {gatilho}")


def interpor_como_titular(cenario, inscricao, *, chave="interpor-janela"):
    from processo_seletivo.portal.identidade import IdentidadeDoCandidato
    from processo_seletivo.recursos.application.interpor import interpor

    alvo = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["etapa"])
    return interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        resultado=alvo,
        fundamentacao="A prova didática entregue não foi considerada.",
        assinatura_do_objeto=str(alvo.pk),
        idempotency_key=chave,
    )


def _envelhecer(publicacao, dias):
    """Empurra a publicação para o passado, para que a janela feche sem esperar o relógio."""
    envelhecer_a_publicacao(publicacao, dias)


# ---------------------------------------------------------------------------
# T115 — dentro e fora do prazo
# ---------------------------------------------------------------------------


def test_dentro_do_prazo_a_peca_nasce_e_grava_os_dois_instantes(
    gestor, api_client, manager_headers, process_payload
):
    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=133,
        codigo="0833",
        janela=JANELA_DE_CINCO,
    )

    peca = interpor_como_titular(cenario, cenario["inscricoes"][0])

    assert peca.janela_abriu_em is not None
    assert peca.janela_fecha_em is not None
    assert peca.janela_abriu_em <= peca.interposto_em <= peca.janela_fecha_em


def test_depois_do_prazo_a_interposicao_e_recusada_citando_a_norma(
    gestor, api_client, manager_headers, process_payload
):
    """A recusa nomeia o prazo, a abertura e o encerramento — e não só "fora do prazo".

    Quem recebe "não é possível" sem saber qual era o prazo não tem como conferir se o sistema
    acertou, e é justamente a contagem que a pessoa tem direito de auditar.
    """
    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=134,
        codigo="0834",
        janela=JANELA_DE_CINCO,
    )
    _envelhecer(cenario["publicacao"], dias=10)

    with pytest.raises(DomainError) as recusa:
        interpor_como_titular(cenario, cenario["inscricoes"][0], chave="fora-do-prazo")

    assert recusa.value.code == "appeal_window_closed"
    assert recusa.value.status == 422
    assert "5 dias corridos" in recusa.value.detail
    assert not Recurso.objects.exists()


def test_fora_do_prazo_a_acao_nao_e_oferecida_na_tela(
    client, gestor, api_client, manager_headers, process_payload
):
    """A recusa existe para quem chega por outro caminho, e não como o normal da tela (FR-013)."""
    import re

    from django.urls import reverse

    from tests.fixtures.divulgacao import entrar_como_titular

    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=135,
        codigo="0835",
        janela=JANELA_DE_CINCO,
    )
    inscricao = cenario["inscricoes"][0]

    entrar_como_titular(client, inscricao)
    aberta = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()
    assert "Recorrer de um resultado" in aberta

    _envelhecer(cenario["publicacao"], dias=10)
    fechada = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()

    assert "Recorrer de um resultado" not in re.search(
        r"<main[^>]*>(.*)</main>", fechada, re.DOTALL
    ).group(1)


# ---------------------------------------------------------------------------
# T116 — vários marcos
# ---------------------------------------------------------------------------


def test_com_dois_marcos_basta_uma_janela_aberta(
    gestor, api_client, manager_headers, process_payload
):
    """Prazo que restringe direito interpreta-se a favor de quem recorre (FR-027).

    Dois marcos enumeram a mesma Etapa, e o prazo de um já venceu. Recusar aqui aplicaria contra o
    candidato o prazo mais curto entre dois que a instituição publicou — quando o mais longo também
    é norma dela.
    """
    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=136,
        codigo="0836",
        com_intermediario=True,
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
    )
    cenario["inscricoes"] = pontuar(
        cenario,
        gestor,
        ["55.0000", "90.0000"],
        primeiro=1361,
        sufixo="136",
        etapa=cenario["primeira"],
    )
    # **Os dois marcos enumeram a mesma Etapa** — é a hipótese da FR-027. Sem isso o cenário não
    # exercita nada: só um marco teria janela pertinente, e a regra do "qualquer uma" sumiria.
    _enumerar_etapa(cenario, cenario["marco"], cenario["primeira"])
    _declarar_janela(
        cenario, cenario["marco_intermediario"], {**JANELA_DE_CINCO, "durationDays": 1}
    )
    _declarar_janela(cenario, cenario["marco"], {**JANELA_DE_CINCO, "durationDays": 30})

    curto = emitir(cenario, gestor, marco=cenario["marco_intermediario"], chave="emitir-curto")
    publicacao_curta = publicar_o_ato(cenario, chave="publicar-curto", ato=curto)
    _envelhecer(publicacao_curta, dias=5)
    longo = emitir(cenario, gestor, marco=cenario["marco"], chave="emitir-longo")
    publicar_o_ato(cenario, chave="publicar-longo", ato=longo)

    inscricao = cenario["inscricoes"][0]
    contexto = {**cenario, "etapa": cenario["primeira"]}
    peca = interpor_como_titular(contexto, inscricao, chave="dois-marcos")

    assert peca.janela_fecha_em is not None
    assert peca.janela_fecha_em >= peca.interposto_em


# ---------------------------------------------------------------------------
# T117 — a ausência, que deixou de ser resposta (209)
# ---------------------------------------------------------------------------


def _acompanhamento(client, inscricao):
    import re

    from django.urls import reverse

    from tests.fixtures.divulgacao import entrar_como_titular

    entrar_como_titular(client, inscricao)
    pagina = client.get(reverse("portal:acompanhamento", args=[inscricao.id])).content.decode()
    return re.search(r"<main[^>]*>(.*)</main>", pagina, re.DOTALL).group(1)


@pytest.mark.parametrize("dias", [0, 400])
def test_sem_resposta_a_interposicao_e_recusada_e_nenhuma_peca_nasce(
    gestor, api_client, manager_headers, process_payload, dias
):
    """O marco que cala é lido como o que nega — no primeiro dia e quatrocentos dias depois.

    Era aqui que o achado de 22/12/2026 se media: a peça nascia sem prazo, "400 dias depois, e ainda
    cabe". A recusa é a do recurso não previsto (FR-11320), e nada é gravado (FR-11321, SC-5101).
    """
    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=137 + dias,
        codigo=f"08{37 + dias % 60}",
        janela=SEM_RESPOSTA,
    )
    if dias:
        _envelhecer(cenario["publicacao"], dias=dias)

    with pytest.raises(DomainError) as recusa:
        interpor_como_titular(cenario, cenario["inscricoes"][0], chave=f"sem-resposta-{dias}")

    assert recusa.value.code == "appeal_not_provided"
    assert recusa.value.status == 422
    assert "não prevê recurso" in recusa.value.detail
    assert not Recurso.objects.exists()


def test_sem_resposta_a_acao_nao_e_oferecida_na_tela(
    client, gestor, api_client, manager_headers, process_payload
):
    """O Edital que não diz uma palavra sobre recurso não oferece o botão (FR-11320, SC-5102)."""
    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=139,
        codigo="0839",
        janela=SEM_RESPOSTA,
    )

    assert "Recorrer de um resultado" not in _acompanhamento(client, cenario["inscricoes"][0])


def test_sem_resposta_o_parecer_le_recurso_nao_admitido(
    gestor, api_client, manager_headers, process_payload
):
    """FR-11323: a leitura do parecer (036) respondia "aberto" para o marco calado.

    Era a mesma regra que aceitava a interposição sem prazo, vista do outro lado: o parecer
    ficava à mostra "enquanto recorrer for possível", e recorrer era possível para sempre.
    """
    from processo_seletivo.recursos.application.interpor import (
        PRAZO_ABERTO,
        PRAZO_NAO_ADMITIDO,
        situacao_do_prazo,
    )

    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=143,
        codigo="0843",
        janela=SEM_RESPOSTA,
    )
    inscricao = cenario["inscricoes"][0]
    alvo = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["etapa"])

    assert situacao_do_prazo(inscricao, resultado=alvo) == PRAZO_NAO_ADMITIDO

    _declarar_janela(cenario, cenario["marco"], JANELA_DE_CINCO)
    assert situacao_do_prazo(inscricao, resultado=alvo) == PRAZO_ABERTO


def test_o_marco_que_nega_nao_oferece_a_acao_nem_aceita_a_interposicao(
    client, gestor, api_client, manager_headers, process_payload
):
    """A resposta "não cabe", publicada pelo caminho real — a outra metade das duas (FR-113)."""
    cenario = montar(gestor, api_client, manager_headers, process_payload, seed=140, codigo="0840")

    assert "Recorrer de um resultado" not in _acompanhamento(client, cenario["inscricoes"][0])
    with pytest.raises(DomainError) as recusa:
        interpor_como_titular(cenario, cenario["inscricoes"][0], chave="nega")
    assert recusa.value.code == "appeal_not_provided"
    assert not Recurso.objects.exists()


def test_removido_o_marco_o_prazo_que_a_divulgacao_citou_continua_valendo(
    gestor, api_client, manager_headers, process_payload
):
    """O marco que uma Retificação remove depois de divulgar não leva o prazo com ele.

    O Resultado da Etapa continua visível ao titular, pela versão que a divulgação citou, e o prazo
    daquele ato continua correndo. Sem marco nenhum lendo a Etapa no conteúdo vigente não havia
    janela — e a recusa do recurso sem prazo (FR-11321) passaria a negar a interposição no meio
    do prazo que o Edital deu. Achado da revisão do PR da `209`.
    """
    from tests.fixtures.publicacao import retify

    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=143,
        codigo="0843",
        janela=JANELA_DE_CINCO,
    )
    retify(
        api_client,
        cenario["edital"],
        [
            {
                "targetPath": (
                    f"/profiles/id={cenario['perfil']}"
                    f"/classificationMilestones/id={cenario['marco']}"
                ),
                "operation": "REMOVE",
            }
        ],
        suffix="remove-marco-209",
    )

    peca = interpor_como_titular(cenario, cenario["inscricoes"][0], chave="marco-removido")

    assert peca.janela_fecha_em is not None
    assert peca.janela_abriu_em <= peca.interposto_em <= peca.janela_fecha_em


def test_sem_prazo_correndo_a_recusa_nao_diz_que_o_edital_nega(
    gestor, api_client, manager_headers, process_payload
):
    """Dois marcos leem a Etapa: o que divulgou nega, e o que admite ainda não divulgou (FR-11322).

    Nenhum prazo corre, e até a `209` a interposição seguia, sem prazo. Hoje é recusada — com a
    frase de que não há prazo aberto, porque "o Edital não prevê" seria falso: quando o marco que
    admite divulgar, o prazo abre, e a mesma interposição é aceita.
    """
    from processo_seletivo.recursos.application.interpor import SEM_PRAZO_ABERTO

    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=141,
        codigo="0841",
        com_intermediario=True,
        regra_da_etapa={"minimumScore": "60.0000", "eliminatory": True},
    )
    cenario["inscricoes"] = pontuar(
        cenario,
        gestor,
        ["55.0000", "90.0000"],
        primeiro=1411,
        sufixo="141",
        etapa=cenario["primeira"],
    )
    _enumerar_etapa(cenario, cenario["marco"], cenario["primeira"])
    _declarar_janela(cenario, cenario["marco"], JANELA_DE_CINCO)

    nega = emitir(cenario, gestor, marco=cenario["marco_intermediario"], chave="emitir-nega")
    publicar_o_ato(cenario, chave="publicar-nega", ato=nega)
    inscricao = cenario["inscricoes"][0]
    contexto = {**cenario, "etapa": cenario["primeira"]}

    with pytest.raises(DomainError) as recusa:
        interpor_como_titular(contexto, inscricao, chave="sem-prazo-aberto")
    assert recusa.value.code == "appeal_not_provided"
    assert recusa.value.detail == SEM_PRAZO_ABERTO
    assert not Recurso.objects.exists()

    admite = emitir(cenario, gestor, marco=cenario["marco"], chave="emitir-admite")
    publicar_o_ato(cenario, chave="publicar-admite", ato=admite)
    peca = interpor_como_titular(contexto, inscricao, chave="com-prazo-aberto")
    assert peca.janela_fecha_em is not None


def test_a_peca_anterior_sem_prazo_continua_na_fila_como_foi_gravada(
    gestor, api_client, manager_headers, process_payload
):
    """As peças interpostas antes da `209` não são reescritas nem relidas (FR-11325, D-010).

    A peça grava o prazo no ato; a que nasceu sem ele continua dizendo "Sem prazo computável", com a
    tempestividade no juízo de admissibilidade. O que a `209` fecha é o nascimento de outras.
    """
    from processo_seletivo.recursos.application.selectors import SEM_JANELA, recursos_do_edital
    from tests.fixtures.recursos import interpor as gravar_peca

    cenario = montar(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=142,
        codigo="0842",
        janela=SEM_RESPOSTA,
    )
    inscricao = cenario["inscricoes"][0]
    alvo = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=cenario["etapa"])
    gravar_peca(
        inscricao=inscricao,
        versao=cenario["edital"].versoes_consolidadas.latest("materialized_at"),
        resultado=alvo,
    )

    linha = recursos_do_edital(cenario["edital"])[0]
    assert linha["tempestividade"] == SEM_JANELA
    assert linha["tempestividade_rotulo"] == "Sem prazo computável"
