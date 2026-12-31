"""Dar um papel num Processo só, entre muitos, e trabalhar com ele (259).

Ações só no navegador. `NAVEGADOR_CAPTURAS=<pasta>` grava as telas que a spec mostra.
"""

from datetime import timedelta

import pytest

expect = pytest.importorskip("playwright.sync_api", reason="sem o grupo opcional navegador").expect

from django.utils import timezone  # noqa: E402

from processo_seletivo.comissoes.models import MembroComissao  # noqa: E402
from processo_seletivo.processos.models import Edital, ProcessoSeletivo  # noqa: E402
from processo_seletivo.seguranca import acessos as catalogo  # noqa: E402
from processo_seletivo.seguranca.models import Vinculo  # noqa: E402
from tests.fixtures.autoridades import registrar_unidade  # noqa: E402
from tests.seguranca.apoio import no_processo, pessoa, vincular  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)

CURSOS = (
    "Tutores a distância",
    "Pós-graduação em Educação Inclusiva",
    "Professor formador UAB",
    "Especialização em Informática na Educação",
)
DORA = {"nome": "Dora Acessos", "email": "dora.acessos@ifes.edu.br"}
JOAO = {"nome": "João Pereira", "email": "joao.pereira@ifes.edu.br"}


@pytest.fixture
def unidades():
    """Sessenta Processos no Cefor, e um em Serra com o código de um dos do Cefor."""
    registrar_unidade("serra", nome="Campus Serra", sigla="Serra")
    agora = timezone.now()
    processos = [
        ProcessoSeletivo.objects.create(
            institution_scope=unidade,
            institutional_code=f"PS-2027-{n:03d}",
            title=f"{CURSOS[n % 4]} {n}",
            status="ATIVO",
            created_at=agora + timedelta(minutes=n),
            created_by="fixture",
            last_changed_at=agora,
        )
        for unidade, numeros in (("cefor", range(1, 61)), ("serra", (17,)))
        for n in numeros
    ]
    alvo = processos[16]
    for n, processo in ((1, alvo), (2, processos[-1])):
        Edital.objects.create(
            processo=processo,
            institution_scope=processo.institution_scope,
            number=f"{n:02d}",
            year=2027,
            title=processo.title,
            status="EM_ELABORACAO",
            created_at=agora,
            created_by="fixture",
        )
    return alvo


def test_dar_o_papel_num_processo_entre_muitos(jornada, unidades):
    # Preparação.
    alvo = unidades
    dora = pessoa("dora", **DORA)
    for unidade in ("cefor", "serra"):
        vincular(dora, unidade, catalogo.ADMINISTRADOR_DE_ACESSOS)
    joao = pessoa("joao", **JOAO)
    ana = pessoa("ana", nome="Ana Lima", email="ana.lima@ifes.edu.br")
    vincular(ana, "cefor", "elaborador")
    vincular(ana, "cefor", "publicador")
    vincular(pessoa("gabi", nome="Gabi Gestora"), "cefor", "gestor")
    no_processo(pessoa("rui", nome="Rui Melo", email="rui.melo@ifes.edu.br"), alvo, "julgador")
    MembroComissao.objects.create(
        processo=alvo,
        identity_subject=pessoa("lia", nome="Lia Sá").username,
        funcao="PRESIDENTE",
        criado_por="fixture",
        criado_em=timezone.now(),
    )
    administradora, elaborador, gestora = (jornada.pessoa() for _ in range(3))

    # Ações: achar o Processo pela busca e dar dois papéis.
    jornada.entrar(administradora, "dora", **DORA)
    administradora.get_by_role("link", name="Acessos da unidade").first.click()
    jornada.capturar(administradora, "toda-a-unidade")
    alcance = administradora.get_by_role("navigation", name="Onde o papel vale")
    expect(alcance.get_by_role("link")).to_have_count(2)
    alcance.get_by_role("link", name="Processo seletivo específico").click()
    expect(administradora.get_by_text("Mostrando 1 a 20 de 60")).to_be_visible()
    jornada.capturar(administradora, "escolher-o-processo")
    administradora.get_by_label("Código ou título do Processo").fill("2027-017")
    administradora.get_by_role("button", name="Buscar").click()
    administradora.get_by_role("link", name="PS-2027-017").click()
    jornada.capturar(administradora, "o-processo")
    administradora.get_by_role("link", name="Conceder neste Processo").click()
    administradora.get_by_label("Nome ou e-mail da pessoa").fill("pereira")
    administradora.get_by_role("button", name="Buscar").click()
    administradora.get_by_role("link", name="Escolher João Pereira").click()
    administradora.get_by_label("Elaborador").check()
    administradora.get_by_label("Julgador de recursos").check()
    jornada.capturar(administradora, "os-papeis")
    administradora.get_by_role("button", name="Conferir alterações").click()
    expect(administradora.locator(".dados-do-ato")).to_contain_text("Só no Processo PS-2027-017")
    expect(administradora.locator(".dados-do-ato")).to_contain_text("Educação a Distância")
    jornada.capturar(administradora, "a-conferencia")

    # Noutra aba, ela troca para Serra; a página do Cefor não grava mais.
    outra_aba = administradora.context.new_page()
    outra_aba.goto(administradora.url.split("/acessos")[0] + "/")
    outra_aba.get_by_label("Atuando em").select_option(label="Campus Serra")
    outra_aba.get_by_role("button", name="Trocar").click()
    administradora.get_by_label("Motivo").fill("Portaria nº 12/2027")
    administradora.get_by_role("button", name="Confirmar as 2 alterações").click()
    expect(administradora.get_by_text("Nada foi gravado")).to_be_visible()
    jornada.capturar(administradora, "a-troca-recusada")
    assert not Vinculo.objects.filter(pessoa=joao).exists()

    # De volta ao Cefor, pela página que ela já tinha.
    outra_aba.get_by_label("Atuando em").select_option(
        label="Centro de Referência em Formação e em Educação a Distância"
    )
    outra_aba.get_by_role("button", name="Trocar").click()
    administradora.go_back()
    administradora.get_by_label("Motivo").fill("Portaria nº 12/2027")
    administradora.get_by_role("button", name="Confirmar as 2 alterações").click()
    expect(administradora.get_by_text("Papéis alterados")).to_be_visible()
    jornada.capturar(administradora, "gravado")
    administradora.get_by_role("link", name="João Pereira", exact=True).click()
    jornada.capturar(administradora, "a-pessoa")

    # João entra e acha o trabalho; a gestora vê os papéis ao lado da comissão.
    jornada.entrar(elaborador, "joao", **JOAO)
    expect(elaborador.locator(".nome-da-pessoa")).to_contain_text("Elaborador em 1 Processo")
    elaborador.get_by_role("link", name="Minhas atividades").first.click()
    expect(elaborador.get_by_text("Continuar a elaboração")).to_be_visible()
    jornada.capturar(elaborador, "o-trabalho-dele")
    elaborador.get_by_role("link", name="Processos Seletivos").first.click()
    expect(elaborador.get_by_text("PS-2027-017")).to_be_visible()
    expect(elaborador.get_by_text("PS-2027-016")).to_have_count(0)
    jornada.entrar(gestora, "gabi", nome="Gabi Gestora")
    gestora.goto(gestora.url.split("/gestao")[0] + f"/gestao/processos/{alvo.pk}/equipe")
    papeis = gestora.get_by_role("region", name="Papéis no Processo")
    expect(papeis).to_contain_text("João Pereira")
    expect(papeis).to_contain_text("Dora Acessos")
    jornada.capturar(gestora, "a-equipe")

    # Verificações.
    assert {(v.escopo, v.processo_id, v.papel) for v in Vinculo.objects.filter(pessoa=joao)} == {
        ("cefor", alvo.pk, "elaborador"),
        ("cefor", alvo.pk, "julgador"),
    }
