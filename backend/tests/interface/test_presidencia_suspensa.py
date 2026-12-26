"""Com a presidência suspensa, a condução é do Gestor, e a tela diz por quê (227, FR-12900).

O `is_active` falso é o efeito da suspensão da `107`: a pessoa fica sem ator, e o vínculo dela com a
comissão continua. Todas as superfícies leem de `funcoes.quem_conduz`; cada caso daqui prova uma.
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.coincidencias.application import notificacoes, selectors
from processo_seletivo.comissoes.application.alocacao import alocar
from processo_seletivo.comissoes.application.comissao import remover_membro
from processo_seletivo.comissoes.models import AlocacaoEtapa, Funcao, MembroComissao
from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import quem_faz_o_que as qf
from processo_seletivo.seguranca.models import Vinculo
from processo_seletivo.shared.api.problems import DomainError
from tests.conftest import ator_institucional
from tests.fixtures.andamento import certame_p1, certame_s1
from tests.interface.conftest import identificar
from tests.interface.test_andamento_coerencia import conferir_coerencia

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

FALTA = "presidência da comissão está com o acesso suspenso"


@pytest.fixture
def base(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return gestor, api_client, manager_headers, process_payload


def _conta(username, *, ativa=True):
    conta, _ = get_user_model().objects.get_or_create(
        username=username, defaults={"email": f"{username}@exemplo.test"}
    )
    get_user_model().objects.filter(pk=conta.pk).update(is_active=ativa)
    return conta


def _presidir(processo, username):
    return MembroComissao.objects.create(
        processo=processo,
        identity_subject=username,
        funcao=Funcao.PRESIDENTE,
        criado_em=timezone.now(),
        criado_por="teste",
    )


def _da_gestao(client):
    """As linhas de condução que Minhas atividades dá ao Gestor `carlos`, e a página."""
    identificar(client, "carlos", ["gestor"])
    resposta = client.get(reverse("interface:minhas-etapas"))
    assert resposta.status_code == 200
    return [g for g in resposta.context["atividades"].para_fazer if at.GESTAO in g.bases]


def _bloco(client, edital):
    identificar(client, "carlos", ["gestor"])
    resposta = client.get(reverse("interface:detalhe", args=[edital.id]))
    return resposta.context["quem_faz_o_que"], resposta.content.decode()


@pytest.mark.parametrize("certame", [certame_s1, certame_p1])
def test_com_o_unico_presidente_suspenso_a_conducao_e_do_gestor(client, base, certame):
    """SC-6500, no Centro e em Minhas atividades. `conferir_coerencia` abre a tela de cada ato dito
    do Gestor e confere que ela o oferece: nada lhe é dado que ele não possa praticar."""
    edital = certame(*base)["edital"]
    _conta("maria")
    assert _da_gestao(client) == []

    _conta("maria", ativa=False)
    conducao = _da_gestao(client)
    assert conducao
    assert not any(g.providencia.natureza == "processo_comissao" for g in conducao), (
        "a suspensão não desfaz a comissão: não se pede que se constitua outra"
    )
    nivel = conferir_coerencia(client, edital)
    assert any(item.sua and item.responsavel == a.CONDUZ for item in nivel.itens)

    _conta("maria")
    assert _da_gestao(client) == [], "retirada a suspensão, volta sozinho"


def test_minhas_atividades_diz_quando_a_conducao_passa_ao_gestor(client, base):
    certame_s1(*base)
    identificar(client, "carlos", ["gestor"])
    html = client.get(reverse("interface:minhas-etapas")).content.decode()
    assert "passa a você se o acesso dela for suspenso" in html


def test_quem_faz_o_que_diz_por_que_ninguem_conduz(client, base):
    edital = certame_s1(*base)["edital"]
    _conta("maria", ativa=False)
    bloco, html = _bloco(client, edital)
    assert bloco.sem_presidencia and bloco.presidencia_suspensa
    assert f"A {FALTA}.</strong> {qf.NOTA_DA_SUSPENSAO}" in html
    assert "omissão sem presidência" not in html
    faltas = {
        linha.falta
        for frente in bloco.frentes
        for linha in frente.linhas
        if linha.item.p.responsavel == a.CONDUZ and linha.sem_ninguem
    }
    assert faltas == {f"a {FALTA}"}


def test_a_tela_da_comissao_diz_a_suspensao_e_nao_que_falta_presidente(client, base):
    processo = certame_s1(*base)["edital"].processo
    _conta("maria", ativa=False)
    identificar(client, "carlos", ["gestor"])
    html = client.get(reverse("interface:comissao", args=[processo.id])).content.decode()
    assert "A presidência desta comissão está com o acesso suspenso." in html
    assert "ainda não tem presidente" not in html


@pytest.mark.parametrize("suspenso", ["pedro", "joao"])
def test_com_outra_presidencia_ou_so_um_membro_suspenso_nada_muda(client, base, suspenso):
    """Dois presidentes com um suspenso, e o membro suspenso: a condução continua da presidência."""
    edital = certame_p1(*base)["edital"]
    _presidir(edital.processo, "pedro")
    _conta(suspenso, ativa=False)
    assert _da_gestao(client) == []
    bloco, html = _bloco(client, edital)
    assert not bloco.sem_presidencia and "acesso suspenso" not in html
    identificar(client, "carlos", ["gestor"])
    tela = client.get(reverse("interface:comissao", args=[edital.processo_id])).content.decode()
    assert "acesso suspenso" not in tela


def test_a_composicao_continua_lendo_o_vinculo(client, base, gestor):
    """FR-12901: o Gestor aloca com a presidência suspensa, e ela continua sendo a única
    presidência que a remoção não pode levar."""
    certame = certame_p1(*base)
    edital = certame["edital"]
    _conta("maria", ativa=False)
    AlocacaoEtapa.objects.filter(edital=edital).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="teste"
    )
    joao = MembroComissao.objects.get(processo=edital.processo, identity_subject="joao")
    maria = MembroComissao.objects.get(processo=edital.processo, identity_subject="maria")

    identificar(client, "carlos", ["gestor"])
    nivel = client.get(reverse("interface:pagina-anterior", args=[edital.id])).context["nivel_1"]
    alocacoes = [item for item in nivel.itens if item.natureza == a.ALOCAR]
    assert alocacoes and all(item.situacao == a.PENDENTE for item in alocacoes)

    alocar(
        actor=gestor,
        processo_id=edital.processo_id,
        membro_id=joao.id,
        edital_id=edital.id,
        etapa_id=alocacoes[0].chave[1],
        idempotency_key="227-alocar",
        correlation_id="227",
    )
    with pytest.raises(DomainError) as recusa:
        remover_membro(
            actor=gestor,
            processo_id=edital.processo_id,
            membro_id=maria.id,
            idempotency_key="227-remover",
            correlation_id="227",
        )
    assert recusa.value.code == "comissao_ficaria_sem_presidente"


def test_o_caso_de_cpf_e_o_aviso_dele_passam_ao_gestor(caso_de_cpf_da_maria):
    caso = caso_de_cpf_da_maria.caso
    processo = caso.edital.processo
    _presidir(processo, "paulo.presidente")
    _conta("paulo.presidente")
    Vinculo.objects.create(
        pessoa=_conta("gustavo.gestor"),
        escopo=processo.institution_scope,
        papel="gestor",
        concedido_em=timezone.now(),
        concedido_por="teste",
        motivo="teste",
    )
    gestor = ator_institucional("gustavo.gestor", "comissao:gerir")

    def do_gestor():
        return selectors.resumos_para_atividades(ator=gestor, editais_presididos=[])

    assert do_gestor() == []
    assert notificacoes.destinatarios(caso=caso) == ("paulo.presidente@exemplo.test",)

    _conta("paulo.presidente", ativa=False)
    [resumo] = do_gestor()
    assert resumo.por_gestao
    assert notificacoes.destinatarios(caso=caso) == ("gustavo.gestor@exemplo.test",)
