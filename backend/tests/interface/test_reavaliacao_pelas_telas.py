"""A reavaliação determinada se cumpre pelas telas — julgar, distribuir, avaliar e consolidar.

**Por que pelas telas, se o domínio já tem teste.** O percurso de 07/09 (E2E18-001) concluiu que a
reavaliação era inexequível: tentou reabrir a avaliação original, recebeu a recusa — correta por
regra — e não achou outro caminho. O caminho existia (`test_reavaliacao.py` o prova pelas funções
de aplicação), mas nenhum teste o percorria pelas views, e foi justamente aí que ele se perdeu. A
auditoria de consolidação de 26/09 o manteve como "implementado, mas não validado" (RC-63), e este
arquivo é a validação que ficou.

Cada passo usa a view que a pessoa usa, com o papel dela: quem julga, quem organiza a Etapa, a
avaliadora e, de novo, quem organiza. O que se afirma é o desfecho da FR-067 e da FR-068 — a
pendência nomeada, a distribuição a avaliador diverso aceita, e o Resultado sucessor citando a
decisão.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.avaliacoes.models import Atribuicao
from processo_seletivo.recursos.application.julgar import julgar
from processo_seletivo.recursos.models import DecisaoRecurso
from processo_seletivo.resultados.models import ResultadoEtapa
from tests.fixtures.divulgacao import entrar_como_titular
from tests.fixtures.mesa import concluir_como, distribuir_para
from tests.fixtures.recursos_us4 import JULGADORA, cenario_julgavel, julgador
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _avaliadora_diversa(cenario):
    """Quem concluiu a original não reavalia (FR-068); a Etapa precisa de outra pessoa alocada."""
    from processo_seletivo.comissoes.models import Funcao
    from tests.conftest import ator_institucional
    from tests.fixtures.comissao import alocar_em, constituir

    gestor = ator_institucional("carlos", "comissao:gerir")
    membros = constituir(
        gestor, cenario["processo"], [("ana", Funcao.MEMBRO)], prefixo="reav-telas"
    )
    alocar_em(
        gestor,
        cenario["processo"],
        membros["ana"],
        cenario["edital"],
        cenario["etapa"],
        chave="aloc-reav-telas",
    )
    return membros["ana"]


def _campo(corpo, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', corpo).group(1)


def test_a_reavaliacao_determinada_se_cumpre_pelas_telas(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=164, codigo="0864"
    )
    cenario = peca["cenario"]
    edital, etapa, inscricao = cenario["edital"], cenario["etapa"], peca["inscricao"]
    organizacao = reverse("interface:distribuicao", args=[edital.id, etapa])

    # 1. Quem julga determina a reavaliação pela tela do recurso.
    identificar(client, JULGADORA, ["julgador"])
    julgado = client.post(
        reverse("interface:recurso-julgar", args=[peca["recurso"].id]),
        {
            "especie": "REAVALIACAO_DETERMINADA",
            "motivacao": "Reavalie-se a prova didática por avaliador diverso.",
            "etapa": f"{etapa}|{peca['superado'].id}",
        },
    )
    assert julgado.status_code == 302
    decisao = DecisaoRecurso.objects.get(recurso=peca["recurso"])

    # 2. A organização da Etapa nomeia a pendência, e não a dá por consolidada (FR-067).
    identificar(client, "carlos", ["gestor"])
    corpo = client.get(organizacao).content.decode()
    assert "reavaliação determinada por recurso, ainda não cumprida" in corpo

    # 3. A distribuição aceita avaliadora diversa, apesar de o teto da Etapa já estar ocupado.
    ana = _avaliadora_diversa(cenario)
    distribuido = client.post(
        organizacao,
        {
            "acao": "distribuir",
            "membro_id": [str(ana.id)],
            "inscricao_id": [str(inscricao.id)],
            "chave_idempotencia": "reav-telas-distribuir",
        },
    )
    assert distribuido.status_code == 302
    assert Atribuicao.objects.filter(inscricao=inscricao, etapa_id=etapa, membro=ana).exists()

    # 4. A avaliadora conclui pela Mesa.
    identificar(client, "ana", [])
    mesa = client.get(reverse("interface:mesa-inscricao", args=[edital.id, etapa, inscricao.id]))
    assert mesa.status_code == 200
    pagina = mesa.content.decode()
    concluido = client.post(
        reverse("interface:mesa-avaliacao-concluir", args=[edital.id, etapa, inscricao.id]),
        {
            "pontuacao": "88",
            "parecer": "Reavaliada a prova didática: atende.",
            "expected_revision": _campo(pagina, "expected_revision"),
            "versao_reconhecida": _campo(pagina, "versao_reconhecida"),
        },
    )
    assert concluido.status_code == 302

    # 5. Quem organiza consolida — pela seleção, com a conferência de dois passos.
    identificar(client, "carlos", ["gestor"])
    consolidar = reverse("interface:consolidar-resultados", args=[edital.id, etapa])
    conferencia = client.post(consolidar, {"inscricao_id": [str(inscricao.id)]})
    assert conferencia.status_code == 200
    previa = conferencia.content.decode()
    assert "em cumprimento de decisão" in previa
    confirmado = client.post(
        consolidar,
        {
            "confirmar": "1",
            "chave_idempotencia": _campo(previa, "chave_idempotencia"),
            "inscricoes": _campo(previa, "inscricoes"),
        },
    )
    assert confirmado.status_code == 302

    # O desfecho da FR-068: o sucessor cita a decisão e supera o Resultado atacado.
    vigente = ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=etapa)
    assert vigente.resultado_anterior_id == peca["superado"].id
    assert vigente.decisao_id == decisao.id
    assert vigente.consequencia == ResultadoEtapa.Consequencia.HABILITADA


def test_a_reavaliacao_pior_termina_com_o_resultado_mantido(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """A comissão lê, antes e depois, que o resultado foi mantido; e quem recorreu também."""
    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=165, codigo="0865"
    )
    cenario, inscricao = peca["cenario"], peca["inscricao"]
    edital, etapa = cenario["edital"], cenario["etapa"]
    julgar(
        actor=julgador(),
        recurso_id=peca["recurso"].id,
        especie=DecisaoRecurso.Especie.REAVALIACAO_DETERMINADA,
        motivacao="Reavalie-se a prova didática por avaliador diverso.",
        etapa_id=etapa,
        assinatura_do_resultado=str(peca["superado"].id),
        idempotency_key="reav-telas-pior",
    )
    cenario["membros"]["ana"] = _avaliadora_diversa(cenario)
    distribuir_para(cenario, gestor, ["ana"], [inscricao], chave="reav-telas-pior")
    concluir_como(cenario, "ana", inscricao, pontuacao="40.0000")

    identificar(client, "carlos", ["gestor"])
    consolidar = reverse("interface:consolidar-resultados", args=[edital.id, etapa])
    previa = client.post(consolidar, {"inscricao_id": [str(inscricao.id)]}).content.decode()
    assert "resultado mantido: a reavaliação saiu pior" in previa
    assert "1 reavaliação encerrada com o resultado mantido" in previa
    assert "1 eliminada" not in previa, "o ato não elimina ninguém"
    assert "40" not in previa[previa.index("<tbody>") : previa.index("</tbody>")]
    client.post(
        consolidar,
        {
            "confirmar": "1",
            "chave_idempotencia": _campo(previa, "chave_idempotencia"),
            "inscricoes": _campo(previa, "inscricoes"),
        },
    )
    organizacao = client.get(reverse("interface:distribuicao", args=[edital.id, etapa]))
    assert "ainda não cumprida" not in organizacao.content.decode()
    assert "terminou com o resultado mantido" in " ".join(organizacao.content.decode().split())
    assert ResultadoEtapa.vigentes.get(inscricao=inscricao, etapa_id=etapa) == peca["superado"]

    identificar(client, JULGADORA, ["julgador"])
    peca_julgada = client.get(reverse("interface:recurso", args=[peca["recurso"].id]))
    decisao = peca_julgada.content.decode()
    decisao = decisao[decisao.index("<h2>Decisão</h2>") : decisao.index("Efeito sobre o resultado")]
    assert "a nova avaliação saiu pior, e o resultado foi mantido" in decisao
    assert "será reavaliada" not in decisao

    entrar_como_titular(client, inscricao)
    do_titular = client.get(reverse("portal:recurso", args=[peca["recurso"].id])).content.decode()
    assert "A reavaliação foi concluída em" in do_titular
    assert "o seu resultado foi mantido" in do_titular
    assert "será reavaliada" not in do_titular
    assert "pior" not in do_titular


def test_o_julgamento_volta_com_o_gravado_o_que_vem_depois_e_a_volta(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """Auditoria de 17/12/2026, C08: a decisão recarregava a peça sem dizer o que fez nem a quem.

    O retorno segue o padrão da `139`: o que foi gravado, o que vem depois pela derivação do
    Centro — aqui, a reavaliação, que é de quem conduz a seleção e não de quem julga —, e a volta
    ao Centro.
    Abrir a peça sem ter acabado de julgar não repete o bloco.
    """
    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=171, codigo="1712"
    )
    edital, etapa = peca["cenario"]["edital"], peca["cenario"]["etapa"]
    identificar(client, JULGADORA, ["julgador"])

    julgado = client.post(
        reverse("interface:recurso-julgar", args=[peca["recurso"].id]),
        {
            "especie": "REAVALIACAO_DETERMINADA",
            "motivacao": "Reavalie-se a prova didática por avaliador diverso.",
            "etapa": f"{etapa}|{peca['superado'].id}",
        },
    )
    assert julgado.status_code == 302
    assert julgado.url.endswith("?julgado=1")

    corpo = " ".join(client.get(julgado.url).content.decode().split())
    assert (
        "<strong>Decisão registrada:</strong> Recurso deferido — a etapa será reavaliada." in corpo
    )
    assert "a decisão determina que a Etapa seja reavaliada" in corpo
    em_seguida = corpo[corpo.index("Em seguida, neste Edital:") :]
    em_seguida = em_seguida[: em_seguida.index("</p>")]
    assert "reavaliação" in em_seguida
    assert "(quem conduz a seleção)" in em_seguida, "o papel de quem age, e não um link"
    assert "<a " not in em_seguida, "a reavaliação não é de quem julga"
    assert f'href="{reverse("interface:detalhe", args=[edital.id])}"' in corpo
    assert "Voltar ao Centro de Controle do Edital" in corpo

    sem_retorno = client.get(reverse("interface:recurso", args=[peca["recurso"].id]))
    assert "Decisão registrada" not in sem_retorno.content.decode()
