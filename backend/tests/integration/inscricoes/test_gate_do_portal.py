"""A tela de revisão só oferece o envio quando a versão reconhecida já é a vigente (015, FR-059).

**Por que o gate existe.** Os campos exigidos vêm da versão que vai governar o envio. Mostrá-los
antes de a pessoa reconhecer a Retificação faria com que ela preenchesse dados que perderia ao
clicar no formulário separado de reconhecimento — e, pior, veria campos de uma norma enquanto o
congelamento aconteceria sob outra.

O ciclo é: reconhecer → redirect → GET novo, onde reconhecida e vigente coincidem.
"""

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import (
    MARIA,
    MODALIDADE_AC,
    PERFIL_DOCENTE,
    TELEFONE,
    identificar,
    informar,
    pdf,
)
from tests.fixtures.publicacao import retify
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

FATO = "00000000-0000-0000-0000-0000000005b1"


def pronta_pelo_portal(client, selecao):
    identificar(client, MARIA)
    from processo_seletivo.inscricoes.application.rascunho import (
        abrir_inscricao,
        anexar_documento,
        gravar_dados,
    )

    inscricao = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_DOCENTE)
    inscricao = gravar_dados(
        identidade=MARIA,
        inscricao=inscricao,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    for requisito, nome in ((DOCUMENTO_DE_TODOS, "rg.pdf"), (DOCUMENTO_DO_PERFIL, "dip.pdf")):
        anexar_documento(
            identidade=MARIA, inscricao=inscricao, requirement_id=requisito, arquivo=pdf(nome)
        )
    inscricao.refresh_from_db()
    return inscricao


def test_edital_sem_fato_declarado_nao_acrescenta_campo(client, selecao, candidatos_registrados):
    """Um Edital que não declara fato nenhum continua sem campo nenhum (FR-061)."""
    inscricao = pronta_pelo_portal(client, selecao)

    for rota in ("portal:inscricao", "portal:revisao"):
        pagina = client.get(reverse(rota, args=[inscricao.id])).content.decode()

        assert "Dados que o Edital pede" not in pagina
        assert 'name="fato-' not in pagina


def test_o_gate_esconde_o_envio_ate_o_reconhecimento(
    client, api_client, selecao, candidatos_registrados
):
    """As três fases do ciclo, na mesma ordem em que a pessoa as vive."""
    inscricao = pronta_pelo_portal(client, selecao)
    retify(
        api_client,
        selecao,
        [
            {
                "targetPath": f"/profiles/id={PERFIL_DOCENTE}/declaredFacts/-",
                "operation": "ADD",
                "newValue": {
                    "id": FATO,
                    "code": "NASCIMENTO",
                    "label": "Data de nascimento",
                    "type": "DATA",
                },
            }
        ],
        suffix="fato",
    )

    # 1. Antes de reconhecer: nada de envio — só a ação de reconhecer, e o que passou a faltar.
    antes = client.get(reverse("portal:revisao", args=[inscricao.id])).content.decode()
    assert "O Edital foi atualizado" in antes
    assert 'name="reconhecer_versao"' in antes
    assert "Enviar inscrição</button>" not in antes
    assert "Informe Data de nascimento." in antes

    # 2. Reconhecer redireciona para um GET novo, em vez de renderizar na mesma resposta.
    reconhecimento = client.post(
        reverse("portal:revisao", args=[inscricao.id]), {"reconhecer_versao": "1"}
    )
    assert reconhecimento.status_code == 302
    assert reconhecimento["Location"] == reverse("portal:revisao", args=[inscricao.id])

    # 3. Reconhecida a vigente, falta o dado novo, com o caminho até o campo (280).
    depois = client.get(reverse("portal:revisao", args=[inscricao.id])).content.decode()
    assert "O Edital foi atualizado" not in depois
    assert "Enviar inscrição</button>" not in depois
    campos = reverse("portal:inscricao", args=[inscricao.id])
    assert f'href="{campos}#dados-do-edital"' in depois
    assert f'name="fato-{FATO}"' in client.get(campos).content.decode()

    # 4. Respondido, o envio aparece.
    informar(inscricao, {FATO: "1990-05-20"}, identidade=MARIA)
    pronta = client.get(reverse("portal:revisao", args=[inscricao.id])).content.decode()
    assert "20/05/1990" in pronta
    assert "Enviar inscrição</button>" in pronta


def test_o_valor_digitado_volta_apos_uma_recusa(
    client, api_client, selecao, candidatos_registrados
):
    """Uma recusa não pode custar o que já estava certo (SC-UX-007)."""
    inscricao = pronta_pelo_portal(client, selecao)
    retify(
        api_client,
        selecao,
        [
            {
                "targetPath": f"/profiles/id={PERFIL_DOCENTE}/declaredFacts/-",
                "operation": "ADD",
                "newValue": {
                    "id": FATO,
                    "code": "NASCIMENTO",
                    "label": "Data de nascimento",
                    "type": "DATA",
                },
            }
        ],
        suffix="fato",
    )
    client.post(reverse("portal:revisao", args=[inscricao.id]), {"reconhecer_versao": "1"})

    informar(inscricao, {FATO: "1990-05-20"}, identidade=MARIA)

    # Sem as declarações: a recusa acontece, e o dado continua lá, porque está no rascunho.
    recusada = client.post(reverse("portal:revisao", args=[inscricao.id]), {})

    assert Inscricao.objects.get(pk=inscricao.pk).status == Inscricao.Status.RASCUNHO
    assert "20/05/1990" in recusada.content.decode()
