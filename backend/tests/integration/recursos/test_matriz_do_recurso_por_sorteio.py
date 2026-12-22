"""A matriz do achado de 22/12/2026, refeita com as duas respostas (209, SC-5101, SC-5102).

O achado publicou três vezes um Edital por sorteio — uma por opção da tela — e mediu, coluna a
coluna, o que o documento dizia e o que o sistema fazia. A terceira coluna, "Não declarar nada",
era a que divergia: o documento calava, e o portal oferecia recurso sem prazo, contra o preliminar,
contra o definitivo e 400 dias depois. O teste que produziu a tabela era descartável.

Este fica. São as duas colunas que restaram, pelo caminho real — rascunho, publicação, relação
congelada, sorteio constituído, resultado divulgado —, e cada linha da tabela é uma asserção:

```text
                              cabe, em 2 dias               não cabe
documento do Edital           o prazo, contado da divulg.   "Não caberá recurso…"
página pública do resultado   "Prazo de recurso aberto…"    nada
área do candidato             "pode recorrer até …"         sem ação
formulário de recurso         abre                          não abre
interposição                  aceita, com os dois instantes recusada — não previsto
400 dias depois               recusada — prazo encerrado    recusada — não previsto
contra o definitivo           (o recurso pendente o segura) recusada — não previsto
fila da comissão              "Dentro do prazo"             vazia
publicar o definitivo         espera o prazo e o recurso    livre, sem declaração
encerrar o Edital             impedido pelo prazo           sem nada a dizer do recurso
```

**A forma de seleção não decide a resposta**: o mesmo certame por sorteio passa pelas duas.
"""

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.application.selectors import ato_vigente
from processo_seletivo.divulgacao.application.selectors import vigente_do_marco
from processo_seletivo.divulgacao.domain.publicabilidade import (
    JANELA_ABERTA,
    RECURSO_PENDENTE,
    aferir,
)
from processo_seletivo.processos.application import pendencias_do_edital
from processo_seletivo.publicacoes.models import Publicacao
from processo_seletivo.recursos.application.selectors import recursos_do_edital
from processo_seletivo.recursos.models import Recurso
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
from processo_seletivo.sorteios.application.relacao import publicar_relacao
from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
from tests.fixtures.divulgacao import (
    entrar_como_titular,
    envelhecer_a_publicacao,
    publicar_o_ato,
)
from tests.fixtures.edital import NAO_CABE_RECURSO, PROFILE_ID, cabe_recurso
from tests.fixtures.sorteio import MARCO, METODO, marco_com_metodo, presidente
from tests.unit.publicacoes.test_pdf import texto_de

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def certame(gestor, api_client, manager_headers, process_payload, *, resposta):
    """`certame_de_sorteio`, com a resposta do recurso por parâmetro — e o Edital no PDF."""
    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from tests.fixtures.comissao import constituir, inscrever, rascunho_com_etapas
    from tests.fixtures.publicacao import publish_original

    rascunho = rascunho_com_etapas()
    marco_com_metodo(rascunho, perfil_id=PROFILE_ID, etapa_id=rascunho["stages"][1]["id"])
    rascunho["profiles"][0]["classificationMilestones"][0]["appealWindow"] = resposta
    edital = publish_original(api_client, manager_headers, process_payload, draft=rascunho)
    constituir(gestor, edital.processo, [("maria", Funcao.PRESIDENTE)], prefixo="matriz-209")
    return {
        "edital": edital,
        "processo": edital.processo,
        "inscricoes": inscrever(edital, 3, primeiro=901),
    }


def sortear_e_divulgar(cenario):
    """Relação congelada, sorteio constituído e resultado preliminar publicado."""
    comum = {"actor": presidente(), "processo_id": cenario["processo"].id}
    relacao = publicar_relacao(
        **comum,
        edital_id=cenario["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        idempotency_key="matriz-209-relacao",
        correlation_id="matriz-209",
    )
    ocorrencia = observar_ocorrencia(
        **comum,
        fonte=METODO["source"],
        referencia=METODO["occurrence"],
        idempotency_key="matriz-209-ocorrencia",
        correlation_id="matriz-209",
    )
    constituir_sorteio(
        **comum,
        edital_id=cenario["edital"].id,
        relacao_id=str(relacao["relacao"]),
        ocorrencia_id=ocorrencia["ocorrencia"],
        idempotency_key="matriz-209-sorteio",
        correlation_id="matriz-209",
    )
    cenario["ato"] = ato_vigente(edital=cenario["edital"], marco_id=MARCO, lista_id=None)
    cenario["preliminar"] = publicar_o_ato(cenario, chave="matriz-209-preliminar")
    return cenario


def texto_do_edital(edital):
    documento = Publicacao.objects.get(edital=edital, publication_order=1).documento
    return " ".join(texto_de(bytes(documento.bytes)).split())


def principal(client, rota, *args):
    resposta = client.get(reverse(rota, args=args))
    corpo = resposta.content.decode()
    achado = re.search(r"<main[^>]*>(.*)</main>", corpo, re.DOTALL)
    return resposta, (achado.group(1) if achado else corpo)


def interpor_contra(cenario, inscricao, publicacao, *, chave):
    from processo_seletivo.portal.identidade import IdentidadeDoCandidato
    from processo_seletivo.recursos.application.interpor import interpor

    return interpor(
        identidade=IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf_normalizado, "c@ex.br"
        ),
        inscricao=inscricao,
        publicacao=publicacao,
        fundamentacao="A ordem divulgada não corresponde ao sorteio realizado.",
        assinatura_do_objeto=str(publicacao.pk),
        idempotency_key=chave,
    )


def situacoes_do_encerramento(edital):
    return pendencias_do_edital.situacoes(
        edital, agora=timezone.now(), ato="encerrar", com_advertencias=True
    )


# ---------------------------------------------------------------------------
# A coluna "cabe, em 2 dias"
# ---------------------------------------------------------------------------


def test_o_sorteio_que_admite_recurso_do_documento_ao_definitivo(
    client, gestor, api_client, manager_headers, process_payload
):
    cenario = certame(
        gestor, api_client, manager_headers, process_payload, resposta=cabe_recurso(2)
    )
    edital, (primeira, segunda, _) = cenario["edital"], cenario["inscricoes"]

    # O documento do Edital diz o prazo, e de quando ele conta.
    recorrer = texto_do_edital(edital).split("Como recorrer?")[-1]
    assert "no prazo de 2 (dois) dias corridos, contados da divulgação desse resultado" in recorrer

    sortear_e_divulgar(cenario)
    preliminar = cenario["preliminar"]

    # A página pública do resultado e a área do candidato dizem até quando.
    _, pagina = principal(client, "portal:resultado", preliminar.id)
    assert "Prazo de recurso aberto" in pagina
    _, do_edital = principal(client, "portal:selecao", edital.id)
    assert "recurso até" in do_edital
    entrar_como_titular(client, primeira)
    _, area = principal(client, "portal:acompanhamento", primeira.id)
    assert "pode recorrer até" in area
    assert "Recorrer de um resultado" in area

    # O formulário abre, e a interposição grava os dois instantes do prazo.
    formulario, _ = principal(client, "portal:recorrer", primeira.id)
    assert formulario.status_code == 200
    peca = interpor_contra(cenario, primeira, preliminar, chave="matriz-209-cabe")
    assert peca.janela_abriu_em <= peca.interposto_em <= peca.janela_fecha_em

    # A fila da comissão a recebe dentro do prazo.
    [linha] = recursos_do_edital(edital)
    assert linha["tempestividade_rotulo"] == "Dentro do prazo"

    # O definitivo espera o recurso e o prazo, e o encerramento também.
    aferida = aferir(edital=edital, marco_id=MARCO, ato=cenario["ato"], natureza="DEFINITIVA")
    assert aferida.codigo in (RECURSO_PENDENTE, JANELA_ABERTA)
    tipos = {situacao.tipo for situacao in situacoes_do_encerramento(edital)}
    assert pendencias_do_edital.PRAZO_RECURSAL_EM_CURSO in tipos
    assert pendencias_do_edital.RECURSO_AGUARDANDO in tipos

    # Quatrocentos dias depois, a interposição é recusada — pelo prazo, e não por falta de norma.
    envelhecer_a_publicacao(preliminar, dias=400)
    with pytest.raises(DomainError) as recusa:
        interpor_contra(cenario, segunda, preliminar, chave="matriz-209-cabe-tarde")
    assert recusa.value.code == "appeal_window_closed"
    assert "2 dias corridos" in recusa.value.detail
    entrar_como_titular(client, segunda)
    _, area_tardia = principal(client, "portal:acompanhamento", segunda.id)
    assert "Recorrer de um resultado" not in area_tardia
    assert Recurso.objects.count() == 1


# ---------------------------------------------------------------------------
# A coluna "não cabe"
# ---------------------------------------------------------------------------


def test_o_sorteio_que_nao_admite_recurso_do_documento_ao_definitivo(
    client, gestor, api_client, manager_headers, process_payload
):
    cenario = certame(
        gestor, api_client, manager_headers, process_payload, resposta=dict(NAO_CABE_RECURSO)
    )
    edital, (primeira, *_) = cenario["edital"], cenario["inscricoes"]

    # O documento do Edital diz que não cabe.
    recorrer = texto_do_edital(edital).split("Como recorrer?")[-1]
    assert "Não caberá recurso contra o resultado de “Sorteio público”" in recorrer

    sortear_e_divulgar(cenario)
    preliminar = cenario["preliminar"]

    # Nem a página pública nem a área do candidato falam de prazo ou oferecem a ação.
    _, pagina = principal(client, "portal:resultado", preliminar.id)
    assert "Prazo de recurso" not in pagina
    _, do_edital = principal(client, "portal:selecao", edital.id)
    assert "recurso até" not in do_edital
    entrar_como_titular(client, primeira)
    _, area = principal(client, "portal:acompanhamento", primeira.id)
    assert "Recorrer de um resultado" not in area
    assert "pode recorrer" not in area

    # O formulário não abre, e o envio direto é recusado por recurso não previsto.
    formulario, _ = principal(client, "portal:recorrer", primeira.id)
    assert formulario.status_code == 302
    with pytest.raises(DomainError) as recusa:
        interpor_contra(cenario, primeira, preliminar, chave="matriz-209-nega")
    assert recusa.value.code == "appeal_not_provided"
    assert "procure a comissão do certame" in recusa.value.detail

    # A fila da comissão fica vazia, e o encerramento não tem nada a dizer sobre recurso.
    assert recursos_do_edital(edital) == []
    assert all(
        "recurso" not in pendencias_do_edital.frase(situacao).lower()
        for situacao in situacoes_do_encerramento(edital)
    )

    # O definitivo sai sem esperar prazo e sem declaração de encerramento nenhuma.
    definitiva = publicar_o_ato(cenario, natureza="DEFINITIVA", chave="matriz-209-definitiva")
    assert definitiva.prazo_encerrado_fundamento == ""
    assert vigente_do_marco(edital=edital, marco_id=MARCO).pk == definitiva.pk

    # Contra o definitivo, e 400 dias depois: recusada do mesmo jeito. Era aqui que o marco
    # calado aceitava.
    envelhecer_a_publicacao(definitiva, dias=400)
    with pytest.raises(DomainError) as recusa:
        interpor_contra(cenario, primeira, definitiva, chave="matriz-209-nega-definitiva")
    assert recusa.value.code == "appeal_not_provided"
    assert not Recurso.objects.exists()
