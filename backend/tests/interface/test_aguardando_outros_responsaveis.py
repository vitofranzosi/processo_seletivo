""" "Aguardando outros responsáveis" na página (200, T013, T014, T017).

Quem recebe o grupo (a condução, pela regra da `196`), o que o resumo e os filtros fazem com ele, o
que a página diz quando só ele tem linha, e que abri-la não grava nada. Cada caso monta **um**
certame (a idempotência da publicação faz dois colidirem).
"""

import uuid
from types import SimpleNamespace

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.interface import andamento as a
from processo_seletivo.interface import atividades as at
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as pr
from processo_seletivo.interface import responsaveis as r
from tests.fixtures.andamento import certame_s1
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def base(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return gestor, api_client, manager_headers, process_payload


@pytest.fixture
def leituras(monkeypatch):
    """Os Editais em que a página leu o resolvedor da `161`."""
    chamadas = []
    original = r.ler

    def espiao(edital, **kwargs):
        chamadas.append(edital.id)
        return original(edital, **kwargs)

    monkeypatch.setattr(r, "ler", espiao)
    return chamadas


def abrir(client, **filtros):
    resposta = client.get(reverse("interface:minhas-etapas"), filtros)
    assert resposta.status_code == 200
    return resposta.context, resposta.content.decode()


def linhas(grupos):
    return [linha for grupo in grupos for linha in grupo.linhas]


# --- US1: a presidência, e o resumo e os filtros (FR-10316) -------------------------------------


def test_a_presidencia_tem_o_grupo_e_o_resumo_e_os_filtros_valem_para_ele(client, base, leituras):
    certame = certame_s1(*base)
    edital = certame["edital"]
    identificar(client, "maria", [])
    contexto, html = abrir(client)
    atividades = contexto["atividades"]

    assert atividades.com_outros, "o certame tem ato de outro papel"
    assert leituras == [edital.id], "o resolvedor uma vez, no Edital com linha (R-003)"
    assert contexto["resumo"].com_outros == atividades.quantas_com_outros
    assert all(linha.bases == (at.PRESIDENCIA,) for linha in linhas(atividades.com_outros))
    assert "Aguardando outros responsáveis" in html
    assert not atividades.para_fazer or 'id="com_outros" open' not in html, (
        "recolhido quando há o que fazer (UX-1500 da `196`)"
    )

    so_ele, html = abrir(client, situacao=at.COM_OUTROS)
    assert so_ele["atividades"].com_outros and not so_ele["atividades"].requerem
    assert 'id="com_outros" open' in html, "o filtro abre o grupo"
    assert so_ele["resumo"].requerem == contexto["resumo"].requerem, "o resumo é o de antes"

    do_edital, _ = abrir(client, edital=str(edital.id))
    assert linhas(do_edital["atividades"].com_outros) == linhas(atividades.com_outros)
    da_conducao, _ = abrir(client, papel=at.PRESIDENCIA.chave)
    assert linhas(da_conducao["atividades"].com_outros) == linhas(atividades.com_outros)


# --- US4: o Gestor, onde ninguém preside (SC-4104) ----------------------------------------------


def test_o_gestor_tem_o_grupo_so_onde_ninguem_preside(client, base):
    from processo_seletivo.comissoes.models import MembroComissao

    certame = certame_s1(*base)
    identificar(client, "carlos", ["gestor"])
    contexto, html = abrir(client)
    assert not contexto["atividades"].com_outros
    assert 'id="com_outros"' not in html

    MembroComissao.objects.filter(processo=certame["edital"].processo).update(
        ativo=False, inativado_em=timezone.now()
    )
    contexto, html = abrir(client)
    grupo = linhas(contexto["atividades"].com_outros)
    assert grupo, "sem presidência ativa, o Gestor conduz, e vê o que está com outro papel"
    assert all(linha.bases == (at.GESTAO,) for linha in grupo)
    assert 'id="com_outros"' in html


# --- US5: quem não conduz (SC-4104, FR-10301, FR-10322) -----------------------------------------


@pytest.mark.parametrize(
    "subject, papeis",
    [("joao", []), ("pessoa.publicadora", ["publicador"]), ("pessoa.julgadora", ["julgador"])],
    ids=["membro", "publicador", "julgador"],
)
def test_quem_nao_conduz_nao_tem_o_grupo_nem_paga_o_resolvedor(
    client, base, leituras, subject, papeis
):
    certame_s1(*base)
    identificar(client, subject, papeis)
    contexto, html = abrir(client)
    assert not contexto["atividades"].com_outros
    assert contexto["resumo"].com_outros == 0
    assert 'id="com_outros"' not in html and "com outros responsáveis" not in html
    assert leituras == []


# --- FR-10319, SC-4107: nada se grava ------------------------------------------------------------


def test_abrir_a_pagina_com_o_grupo_nao_grava_nada(client, base):
    certame_s1(*base)
    identificar(client, "maria", [])
    abrir(client)  # aquece a sessão
    with CaptureQueriesContext(connection) as capturadas:
        contexto, _ = abrir(client)
    assert contexto["atividades"].com_outros
    for consulta in capturadas:
        sql = consulta["sql"].lstrip().upper()
        assert sql.startswith(("SELECT", "SAVEPOINT", "RELEASE SAVEPOINT")), consulta["sql"]


# --- FR-10317: o grupo não é trabalho da pessoa --------------------------------------------------


def test_so_com_linhas_do_grupo_a_pagina_diz_que_nada_depende_de_voce_e_o_mostra_aberto(
    client, seletor_ligado, monkeypatch
):
    """A leitura substituída por uma página só com o grupo: o que o modelo faz com ela."""
    edital = SimpleNamespace(id=uuid.uuid4(), number="SIM08", year=2026)
    item = pr.Providencia(
        natureza=a.RECURSO,
        chave=(a.RECURSO, "1"),
        onde="Recursos",
        lugar="Recursos",
        ato="Decidir 1 recurso",
        situacao=a.PENDENTE,
        responsavel=a.JULGA,
    )
    linha = at.Linha(
        item,
        edital,
        (at.PRESIDENCIA,),
        c.NOMES[c.RESULTADO],
        0,
        quem=[],
        falta="nenhum vínculo de Julgador de recursos registrado na unidade",
        ver_no_centro=f"/gestao/editais/{edital.id}/?quem=1#qf-{c.RESULTADO}",
    )
    monkeypatch.setattr(
        at,
        "ler",
        lambda *args, **kwargs: at.Atividades(com_outros=[at.Grupo([linha])], preside=True),
    )
    identificar(client, "maria", [])
    contexto, html = abrir(client)

    assert at.NADA_PARA_FAZER in html
    assert 'id="com_outros" open' in html
    assert "Decidir 1 recurso" in html
    assert not contexto["atividades"].para_fazer


def test_o_seletor_de_edital_conta_as_linhas_do_grupo_depois_da_espera(
    client, seletor_ligado, monkeypatch
):
    """FR-10316 (code review do #664): o Edital com espera própria e linhas no grupo diz as duas
    coisas; o Edital só com linhas no grupo diz só elas — nunca "só em espera" sem o grupo."""
    a_espera = SimpleNamespace(id=uuid.uuid4(), number="SIM04", year=2026)
    so_grupo = SimpleNamespace(id=uuid.uuid4(), number="SIM08", year=2026)

    def providencia(ato, situacao, responsavel, n):
        return pr.Providencia(
            natureza=a.RESULTADO,
            chave=(a.RESULTADO, str(n)),
            onde="Cefor",
            lugar="Cefor",
            ato=ato,
            situacao=situacao,
            responsavel=responsavel,
        )

    esperas = [
        at.Grupo(
            [
                at.Linha(
                    providencia(f"Aguardar o prazo {n}", a.AGUARDA, a.CONDUZ, n),
                    a_espera,
                    (at.PRESIDENCIA,),
                    c.NOMES[c.RESULTADO],
                    n,
                )
            ]
        )
        for n in range(6)
    ]
    grupo = [
        at.Grupo(
            [
                at.Linha(
                    providencia("Decidir 1 recurso", a.PENDENTE, a.JULGA, 10 + n),
                    edital,
                    (at.PRESIDENCIA,),
                    c.NOMES[c.RESULTADO],
                    0,
                    quem=[],
                    ver_no_centro=f"/gestao/editais/{edital.id}/?quem=1#qf-{c.RESULTADO}",
                )
            ]
        )
        for n, edital in enumerate((a_espera, so_grupo))
    ]
    monkeypatch.setattr(
        at,
        "ler",
        lambda *args, **kwargs: at.Atividades(
            aguardando_prazo=esperas, com_outros=grupo, preside=True
        ),
    )
    identificar(client, "maria", [])
    _, html = abrir(client)
    assert "Edital SIM04/2026 · só em espera · 1 com outros responsáveis</option>" in html
    assert "Edital SIM08/2026 · 1 com outros responsáveis</option>" in html


# --- A memória da requisição não mistura comissões nem unidades (code review do #664) -----------


def test_a_memoria_do_resolvedor_e_por_processo_e_por_unidade():
    """Dois Editais lidos na mesma visita, de Processos e unidades diferentes, com uma providência
    de condução e uma de julgar cada: o `quem` de cada linha só traz a comissão do próprio Processo
    e os vínculos da própria unidade. Uma chave sem o Processo, ou sem a unidade, serviria ao
    segundo Edital os nomes do primeiro."""
    from django.contrib.auth import get_user_model

    from processo_seletivo.comissoes.domain.funcoes import Funcao
    from processo_seletivo.comissoes.models import MembroComissao
    from processo_seletivo.processos.models import Edital, ProcessoSeletivo
    from processo_seletivo.seguranca.models import Vinculo
    from tests.fixtures.autoridades import registrar_unidade
    from tests.performance.test_visao_institucional import publicar_direto

    registrar_unidade("outra")
    publicar_direto(1, ano=2026, primeiro=0)
    agora = timezone.now()
    # O escopo do Processo é imutável (gatilho): o da outra unidade nasce nela. O resolvedor não lê
    # a publicação, e o Edital basta.
    processo_b = ProcessoSeletivo.objects.create(
        institution_scope="outra",
        institutional_code="PS-CARGA-2026-1",
        title="Processo da outra unidade",
        status=ProcessoSeletivo.Status.ATIVO,
        created_at=agora,
        created_by="teste-200",
        last_changed_at=agora,
    )
    Edital.objects.create(
        processo=processo_b,
        institution_scope="outra",
        number="001",
        year=2026,
        title="Edital da outra unidade",
        status=Edital.Status.PUBLICADO,
        created_at=agora,
        created_by="teste-200",
        last_edited_by="teste-200",
    )
    for codigo, escopo, presidente, julgador in (
        ("PS-CARGA-2026-0", "cefor", "ana.preside", "Julia Cefor"),
        ("PS-CARGA-2026-1", "outra", "bia.preside", "Julia Outra"),
    ):
        MembroComissao.objects.create(
            processo=ProcessoSeletivo.objects.get(institutional_code=codigo),
            identity_subject=presidente,
            funcao=Funcao.PRESIDENTE,
            criado_em=agora,
            criado_por="teste-200",
        )
        pessoa = get_user_model().objects.create(
            username=f"julga-{escopo}", first_name=julgador, is_active=True
        )
        Vinculo.objects.create(
            pessoa=pessoa,
            escopo=escopo,
            papel="julgador",
            concedido_em=agora,
            concedido_por="teste-200",
            motivo="a memória não mistura unidades",
        )

    def quem(edital, memoria, responsavel):
        bases = r.ler(edital, memoria=memoria)
        item = pr.Providencia(
            natureza=a.RECURSO,
            chave=(a.RECURSO, "1"),
            onde="Recursos",
            ato="Decidir 1 recurso",
            situacao=a.PENDENTE,
            responsavel=responsavel,
        )
        pessoas, _ = at.com_quem(item, bases)
        return [q.nome for q in pessoas]

    memoria = {}
    edital_a = Edital.objects.select_related("processo").get(
        processo__institutional_code="PS-CARGA-2026-0"
    )
    edital_b = Edital.objects.select_related("processo").get(
        processo__institutional_code="PS-CARGA-2026-1"
    )
    assert quem(edital_a, memoria, a.CONDUZ) == ["ana.preside"]
    assert quem(edital_a, memoria, a.JULGA) == ["Julia Cefor"]
    assert quem(edital_b, memoria, a.CONDUZ) == ["bia.preside"]
    assert quem(edital_b, memoria, a.JULGA) == ["Julia Outra"]
    assert {chave[0] for chave in memoria} == {"comissao", "unidade"} and len(memoria) == 4


def test_duas_linhas_proprias_e_quatro_no_grupo_mostram_o_resumo(
    client, seletor_ligado, monkeypatch
):
    """T033, decidida pelo usuário em 21/12 ("Sim, como está"): as linhas do grupo contam para o
    limiar do resumo, como a FR-9850 da `196` diz — "até 5 linhas somados todos os grupos". Com 2
    linhas próprias e 4 no grupo, são 6: o resumo aparece, com "4 com outros responsáveis"."""
    edital = SimpleNamespace(id=uuid.uuid4(), number="SIM04", year=2026)

    def linha(ato, n, situacao, responsavel, **campos):
        item = pr.Providencia(
            natureza=a.RESULTADO,
            chave=(a.RESULTADO, str(n)),
            onde="Cefor",
            lugar="Cefor",
            ato=ato,
            situacao=situacao,
            responsavel=responsavel,
            sua=responsavel == a.CONDUZ,
            url="/gestao/destino" if responsavel == a.CONDUZ else "",
        )
        return at.Grupo(
            [at.Linha(item, edital, (at.PRESIDENCIA,), c.NOMES[c.RESULTADO], n, **campos)]
        )

    proprias = [linha(f"Emitir o ato {n}", n, a.PENDENTE, a.CONDUZ) for n in range(2)]
    no_grupo = [
        linha(
            f"Publicar o resultado {n}",
            10 + n,
            a.PENDENTE,
            a.PUBLICA,
            quem=[],
            ver_no_centro=f"/gestao/editais/{edital.id}/?quem=1#qf-{c.RESULTADO}",
        )
        for n in range(4)
    ]
    leitura = at.Atividades(requerem=proprias, com_outros=no_grupo, preside=True)
    assert leitura.total == 6 and leitura.bases == [at.PRESIDENCIA]
    assert leitura.mostra_resumo, "as 4 do grupo contam: 6 linhas, acima do limiar"

    monkeypatch.setattr(at, "ler", lambda *args, **kwargs: leitura)
    identificar(client, "maria", [])
    contexto, html = abrir(client)
    assert contexto["resumo"].com_outros == 4
    assert '<nav class="resumo-de-situacoes"' in html
    assert "<strong>4</strong> com outros responsáveis</a>" in html
