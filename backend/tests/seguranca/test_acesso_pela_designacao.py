"""A designação dá o acesso, e a unidade suspende (249).

Pela entrada institucional, com o provedor simulado: o seletor de demonstração não tem vínculo nem
suspensão, e por isso escondia o problema que esta feature resolve.
"""

import uuid

import pytest
from django.db import IntegrityError, connection, transaction
from django.test.utils import CaptureQueriesContext
from django.urls import NoReverseMatch, get_resolver, reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.comissoes.application.comissao import adicionar_membro, alterar_funcao
from processo_seletivo.comissoes.domain.funcoes import quem_conduz
from processo_seletivo.comissoes.models import Funcao, MembroComissao
from processo_seletivo.formalizacao.application.designar import pessoas_com_o_papel
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.seguranca.acessos import (
    ADMINISTRADOR_DE_ACESSOS,
    CONSULTAR,
    GERIR,
    INTEGRANTE,
)
from processo_seletivo.seguranca.application import acessos
from processo_seletivo.seguranca.application import suspensao_na_unidade as suspensao
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.seguranca.models import SuspensaoNaUnidade
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.andamento import certame_p1, certame_s1
from tests.interface.conftest import identificar
from tests.seguranca.apoio import ator_do_cliente, entrar, pessoa, vincular

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

GESTORA = Actor("pessoa-gestora", "cefor", frozenset({"comissao:gerir"}))
ACESSOS = Actor("pessoa-acessos", "cefor", frozenset({GERIR, CONSULTAR}))


def processo(codigo="PS-249", escopo="cefor", status="ATIVO"):
    agora = timezone.now()
    return ProcessoSeletivo.objects.create(
        institutional_code=codigo,
        title=f"Processo {codigo}",
        institution_scope=escopo,
        status=status,
        created_at=agora,
        created_by="fixture",
        last_changed_at=agora,
    )


def integrar(alguem, onde, funcao=Funcao.MEMBRO):
    return MembroComissao.objects.create(
        processo=onde,
        identity_subject=alguem.username,
        funcao=funcao,
        criado_em=timezone.now(),
        criado_por=GESTORA.subject,
    )


def suspender(alguem, ator=ACESSOS):
    return suspensao.suspender(ator, pessoa=alguem, motivo="Portaria 1", now=timezone.now())


def reverter(alguem, ator=ACESSOS):
    return suspensao.reverter(ator, pessoa=alguem, motivo="Portaria 2", now=timezone.now())


# --- a designação abre a porta ---------------------------------------------------------------


@pytest.mark.parametrize("status", ["EM_ELABORACAO", "ATIVO"])
def test_a_designada_entra_sem_papel_nenhum(client, provedor, status):
    """SC-8300, FR-15201: entra, e sem permissão alguma."""
    ana = pessoa("ana")
    integrar(ana, processo(status=status), Funcao.PRESIDENTE)

    entrar(client, "ana", nome="Ana")

    ator = ator_do_cliente(client)
    assert (ator.subject, ator.institution_scope) == (ana.username, "cefor")
    assert ator.permissions == frozenset() and ator.so_pela_comissao
    pagina = client.get(reverse("interface:minhas-etapas"))
    assert pagina.status_code == 200 and "Integrante de comissão" in pagina.content.decode()


def test_a_entrada_diz_por_que_a_pessoa_entrou(client, provedor):
    ana, bia = pessoa("ana"), pessoa("bia")
    integrar(ana, processo())
    vincular(bia, "cefor", INTEGRANTE)
    for quem in ("ana", "bia"):
        entrar(client, quem)
        client.post(reverse("interface:sair"))
    entradas = RegistroAuditoria.objects.filter(operation="ENTRADA")
    assert {e.actor_subject: e.detalhe["acesso"] for e in entradas} == {
        ana.username: "comissao",
        bia.username: "papel",
    }


@pytest.mark.parametrize("fim", ["saida", "ENCERRADO", "CANCELADO"])
def test_o_acesso_termina_na_acao_seguinte_com_a_sessao_aberta(client, provedor, fim):
    """SC-8303."""
    onde = processo()
    membro = integrar(pessoa("ana"), onde)
    entrar(client, "ana")
    assert client.get(reverse("interface:lista")).status_code == 200

    if fim == "saida":
        MembroComissao.objects.filter(pk=membro.pk).update(
            ativo=False, inativado_em=timezone.now(), inativado_por="x"
        )
    else:
        ProcessoSeletivo.objects.filter(pk=onde.pk).update(status=fim)

    resposta = client.get(reverse("interface:lista"))
    assert (resposta.status_code, resposta.url) == (302, reverse("interface:sem-acesso"))


def test_sair_de_uma_comissao_nao_mexe_na_outra(client, provedor):
    ana = pessoa("ana")
    primeira = integrar(ana, processo("PS-A"))
    integrar(ana, processo("PS-B"))
    entrar(client, "ana")
    MembroComissao.objects.filter(pk=primeira.pk).update(
        ativo=False, inativado_em=timezone.now(), inativado_por="x"
    )
    corpo = client.get(reverse("interface:lista")).content.decode()
    assert "PS-B" in corpo and "PS-A" not in corpo


def test_duas_unidades_sem_misturar(client, provedor, campus_a):
    """FR-15204: papel numa, comissão noutra, e cada uma com o que é dela."""
    ana = pessoa("ana")
    vincular(ana, "cefor", "gestor")
    integrar(ana, processo("PS-CAMPUS", "campus-a"))
    entrar(client, "ana")
    client.post(reverse("interface:unidade-ativa"), {"unidade": "campus-a"})
    ator = ator_do_cliente(client)
    assert (ator.institution_scope, ator.permissions) == ("campus-a", frozenset())
    client.post(reverse("interface:unidade-ativa"), {"unidade": "cefor"})
    assert ator_do_cliente(client).can("comissao:gerir")


# --- só os Processos dela --------------------------------------------------------------------


@pytest.fixture
def publicado(gestor, api_client, manager_headers, process_payload):
    return certame_s1(gestor, api_client, manager_headers, process_payload, quantos=0)["edital"]


def _rotas(padroes, prefixo=""):
    for padrao in padroes:
        if hasattr(padrao, "url_patterns"):
            if getattr(padrao, "namespace", "") in ("interface", None):
                yield from _rotas(padrao.url_patterns, prefixo)
        elif padrao.name and set(padrao.pattern.converters) & {"edital_id", "processo_id"}:
            yield padrao


def test_nenhuma_rota_abre_o_processo_alheio(client, provedor, publicado):
    """SC-8301: publicado, na mesma unidade, e fora da comissão dela: 404 em toda rota."""
    integrar(pessoa("ana"), processo())
    entrar(client, "ana")
    vistas = 0
    for padrao in _rotas(get_resolver().url_patterns):
        argumentos = {
            nome: {
                "edital_id": publicado.id,
                "processo_id": publicado.processo_id,
            }.get(nome, uuid.uuid4() if conversor.regex.startswith("[0-9a-f]") else "x")
            for nome, conversor in padrao.pattern.converters.items()
        }
        try:
            endereco = reverse(f"interface:{padrao.name}", kwargs=argumentos)
        except NoReverseMatch:
            continue
        resposta = client.get(endereco)
        assert resposta.status_code == 404, (padrao.name, resposta.status_code)
        vistas += 1
    assert vistas > 100


def test_a_lista_e_a_agenda_mostram_so_os_dela(client, provedor, publicado):
    onde = processo()
    ana = pessoa("ana")
    integrar(ana, onde)
    entrar(client, "ana")
    lista = client.get(reverse("interface:lista")).content.decode()
    assert "PS-249" in lista and publicado.title not in lista
    assert publicado.title not in client.get(reverse("interface:agenda")).content.decode()
    # Com papel na unidade, a leitura é a de quem tem papel (EC-1).
    vincular(ana, "cefor", INTEGRANTE)
    assert publicado.title in client.get(reverse("interface:lista")).content.decode()


def test_quem_avalia_chega_a_mesa_sem_papel(
    client, provedor, gestor, api_client, manager_headers, process_payload
):
    p1 = certame_p1(gestor, api_client, manager_headers, process_payload)
    ana = pessoa("ana")
    MembroComissao.objects.filter(pk=p1["membros"]["joao"].pk).update(identity_subject=ana.username)
    entrar(client, "ana")
    corpo = client.get(reverse("interface:minhas-etapas")).content.decode()
    assert "Avaliar 2 inscrições" in corpo
    mesa = reverse("interface:minha-etapa", args=[p1["edital"].id, p1["etapa"]])
    assert client.get(mesa).status_code == 200


def test_a_resolucao_continua_em_duas_consultas(client, provedor):
    """SC-8304."""
    integrar(pessoa("ana"), processo())
    entrar(client, "ana")
    with CaptureQueriesContext(connection) as consultas:
        ator_do_cliente(client)
    do_acesso = [q for q in consultas if "seguranca_vinculo" in q["sql"]]
    assert len(do_acesso) == 1 and "comissoes_membrocomissao" in do_acesso[0]["sql"]


# --- a suspensão na unidade ------------------------------------------------------------------


@pytest.mark.parametrize("base", ["papel", "comissao"])
def test_a_suspensao_corta_so_a_unidade(client, provedor, campus_a, base):
    """SC-8302, com a sessão aberta."""
    ana = pessoa("ana")
    for escopo, codigo in (("cefor", "PS-A"), ("campus-a", "PS-B")):
        if base == "papel":
            vincular(ana, escopo, "gestor")
        else:
            integrar(ana, processo(codigo, escopo), Funcao.PRESIDENTE)
    entrar(client, "ana")
    client.post(reverse("interface:unidade-ativa"), {"unidade": "cefor"})
    assert ator_do_cliente(client) is not None

    suspender(ana)

    assert ator_do_cliente(client) is None
    sem_acesso = client.get(reverse("interface:lista"), follow=True).content.decode()
    assert 'value="campus-a"' in sem_acesso and 'value="cefor"' not in sem_acesso
    assert client.post(reverse("interface:unidade-ativa"), {"unidade": "cefor"}).status_code == 403
    client.post(reverse("interface:unidade-ativa"), {"unidade": "campus-a"})
    assert ator_do_cliente(client).institution_scope == "campus-a"


def test_a_reversao_devolve_so_o_que_continua_vigente():
    ana = pessoa("ana")
    papel = vincular(ana, "cefor", "auditor")
    integrar(ana, processo())
    suspender(ana)
    acessos.revogar(ACESSOS, vinculo=papel, motivo="Fim", now=timezone.now())
    reverter(ana)
    acesso = acessos.acesso_da_pessoa(ana)
    assert acesso.escopos == ["cefor"] and acesso.so_pela_comissao("cefor")


def test_suspensa_nao_recebe_papel_nem_funcao(gestor):
    """FR-15210, em cada porta."""
    ana, bia = pessoa("ana", nome="Ana"), pessoa("bia")
    onde = processo()
    vincular(ana, "cefor", "formalizacao")
    membro = integrar(ana, onde)
    integrar(bia, onde, Funcao.PRESIDENTE)
    suspender(ana)

    with pytest.raises(DomainError) as recusa:
        acessos.conceder(
            ACESSOS, pessoa=ana, escopo="cefor", papel="auditor", motivo="m", now=timezone.now()
        )
    assert recusa.value.code == acessos.SUSPENSA_NA_UNIDADE
    comum = {"actor": gestor, "correlation_id": "249"}
    with pytest.raises(DomainError) as recusa:
        alterar_funcao(
            **comum,
            processo_id=onde.id,
            membro_id=membro.id,
            funcao=Funcao.PRESIDENTE,
            idempotency_key="presidir-suspensa-249",
        )
    assert recusa.value.code == acessos.SUSPENSA_NA_UNIDADE
    with pytest.raises(DomainError) as recusa:
        adicionar_membro(
            **comum,
            processo_id=processo("PS-OUTRO").id,
            identity_subject=ana.username,
            funcao=Funcao.MEMBRO,
            idempotency_key="incluir-suspensa-249",
        )
    assert recusa.value.code == acessos.SUSPENSA_NA_UNIDADE
    assert not pessoas_com_o_papel(ACESSOS).exists()


def test_quem_pode_suspender():
    """FR-15207: nunca a si mesmo, nem quem também administra; e só na unidade dele."""
    ana, outra = pessoa("ana"), pessoa("outra")
    vincular(ana, "cefor", "auditor")
    vincular(outra, "cefor", ADMINISTRADOR_DE_ACESSOS)
    propria = Actor(ana.username, "cefor", ACESSOS.permissions)
    for ator, alvo, codigo in (
        (propria, ana, suspensao.PROPRIA_SUSPENSAO),
        (ACESSOS, outra, suspensao.SO_PELO_NIVEL_INSTITUCIONAL),
        (GESTORA, ana, "forbidden"),
    ):
        with pytest.raises(DomainError) as recusa:
            suspender(alvo, ator)
        assert recusa.value.code == codigo
    with pytest.raises(DomainError):
        suspensao.suspender(ACESSOS, pessoa=ana, motivo=" ", now=timezone.now())
    suspender(ana)
    with pytest.raises(DomainError) as recusa:
        suspender(ana)
    assert recusa.value.code == suspensao.JA_SUSPENSA
    assert not acessos.acesso_da_pessoa(ana).escopos


def test_o_registro_nao_se_altera_e_vai_a_trilha():
    ana = pessoa("ana")
    vincular(ana, "cefor", "auditor")
    registro = suspender(ana)
    reverter(ana)
    for sql in ("UPDATE {} SET motivo = 'x'", "DELETE FROM {}"):
        for tabela in (
            "seguranca_reversaodesuspensaonaunidade",
            "seguranca_suspensaonaunidade",
        ):
            with pytest.raises(Exception, match="append|imut|não se|alter"), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(sql.format(tabela))
    operacoes = RegistroAuditoria.objects.filter(aggregate_id=registro.id)
    assert {(o.operation, o.reason) for o in operacoes} == {
        ("ACESSO_SUSPENDER", "Portaria 1"),
        ("ACESSO_REVERTER_SUSPENSAO", "Portaria 2"),
    }
    with pytest.raises(IntegrityError), transaction.atomic():
        type(registro.reversao).objects.create(
            suspensao=registro, revertida_em=timezone.now(), revertida_por="x", motivo="x"
        )


def test_a_presidencia_suspensa_na_unidade_nao_conduz():
    ana = pessoa("ana")
    onde = processo()
    integrar(ana, onde, Funcao.PRESIDENTE)
    assert quem_conduz().filter(processo=onde).exists()
    suspender(ana)
    assert not quem_conduz().filter(processo=onde).exists()
    reverter(ana)
    assert quem_conduz().filter(processo=onde).exists()


# --- a tela ----------------------------------------------------------------------------------


def _administradora(client):
    celso = pessoa("celso", nome="Celso", email="celso@ifes.edu.br")
    vincular(celso, "cefor", ADMINISTRADOR_DE_ACESSOS)
    entrar(client, "celso", nome="Celso", email="celso@ifes.edu.br")


def test_a_tela_diz_por_que_cada_pessoa_entra(client, provedor):
    ana = pessoa("ana", nome="Ana Costa", email="ana@ifes.edu.br")
    fora = pessoa("fora", nome="De Fora")
    integrar(ana, processo(), Funcao.PRESIDENTE)
    _administradora(client)

    lista = client.get(reverse("interface:acessos")).content.decode()
    assert "Quem entra pela comissão" in lista and "PS-249, presidente" in lista
    dela = client.get(reverse("interface:acessos-pessoa", args=[ana.username])).content.decode()
    assert "Entra só por aqui: vê apenas esse Processo" in dela
    assert client.get(reverse("interface:acessos-pessoa", args=[fora.username])).status_code == 404
    assert client.get(reverse("interface:acessos-pessoa", args=["admin"])).status_code == 404


def test_suspender_e_reverter_pela_tela(
    client, provedor, gestor, api_client, manager_headers, process_payload
):
    p1 = certame_p1(gestor, api_client, manager_headers, process_payload)
    ana = pessoa("ana", nome="Ana Costa")
    MembroComissao.objects.filter(pk=p1["membros"]["joao"].pk).update(identity_subject=ana.username)
    _administradora(client)
    destino = reverse("interface:acessos-pessoa-suspender", args=[ana.username])

    conferencia = client.post(destino, {"unidade": "cefor", "acao": "conferir"}).content.decode()
    assert "2 avaliações pendentes" in conferencia and not SuspensaoNaUnidade.objects.exists()
    sem_motivo = client.post(destino, {"unidade": "cefor", "acao": "confirmar", "motivo": ""})
    assert sem_motivo.status_code == 422 and not SuspensaoNaUnidade.objects.exists()
    client.post(destino, {"unidade": "cefor", "acao": "confirmar", "motivo": "Apuração em curso"})
    dela = client.get(reverse("interface:acessos-pessoa", args=[ana.username])).content.decode()
    assert "Suspensa nesta unidade desde" in dela and "Apuração em curso" in dela
    lista = client.get(reverse("interface:acessos")).content.decode()
    assert "Suspensas nesta unidade" in lista and "suspendeu na unidade" in lista

    client.post(
        reverse("interface:acessos-pessoa-reverter", args=[ana.username]),
        {"unidade": "cefor", "acao": "confirmar", "motivo": "Apuração concluída"},
    )
    assert "reverteu a suspensão de" in client.get(reverse("interface:acessos")).content.decode()


def test_quem_nao_gere_acessos_nao_suspende(client, seletor_ligado):
    ana = pessoa("ana")
    vincular(ana, "cefor", "auditor")
    identificar(client, "carlos", ["gestor"])
    for rota in ("acessos-pessoa-suspender", "acessos-pessoa-reverter"):
        resposta = client.post(
            reverse(f"interface:{rota}", args=[ana.username]),
            {"unidade": "cefor", "acao": "confirmar", "motivo": "x"},
        )
        assert resposta.status_code == 403
    assert not SuspensaoNaUnidade.objects.exists()


def test_a_comissao_nao_abre_o_que_nao_foi_publicado(
    client, provedor, gestor, api_client, manager_headers, process_payload
):
    """EC-3: antes da publicação, ela sabe que existe e não lê o conteúdo (112)."""
    api_client.post("/api/v1/admin/processos", process_payload, format="json", **manager_headers)
    edital = Edital.objects.get()
    integrar(pessoa("ana"), edital.processo, Funcao.PRESIDENTE)
    entrar(client, "ana")
    assert client.get(reverse("interface:compor", args=[edital.id])).status_code == 403
