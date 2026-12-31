"""O papel na unidade e o papel num Processo, com a mesma pessoa em três unidades (259).

Cefor, Serra e Vitória têm, cada uma, um Processo `PS-01`: o código se repete entre unidades, e o
que separa os acessos não pode ser ele.
"""

import re
from types import SimpleNamespace

import pytest
from django.db import DatabaseError, connection, transaction
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.models_retificacao import Retificacao
from processo_seletivo.seguranca import acessos as catalogo
from processo_seletivo.seguranca.application import acessos, suspensao_na_unidade
from processo_seletivo.seguranca.models import RevogacaoDeVinculo, Vinculo
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures.autoridades import registrar_autoridade, registrar_unidade
from tests.fixtures.edital import (
    actor_headers,
    com_o_recurso_respondido,
    complete_draft,
    de_antes_da_pergunta_do_atendimento,
)
from tests.fixtures.publicacao import levar_a_publicacao
from tests.seguranca.apoio import ator_do_cliente, entrar, no_processo, pessoa, vincular

pytestmark = pytest.mark.django_db

ACESSOS = "interface:acessos"
PAPEIS = "interface:acessos-pessoa-papeis"


def _criar(api_client, unidade, numero, codigo):
    resposta = api_client.post(
        "/api/v1/admin/processos",
        {
            "institutionalCode": codigo,
            "title": f"Seleção {numero} de {unidade}",
            "firstEdital": {
                "number": numero,
                "year": 2027,
                "contactEmail": "selecao@exemplo.test",
                "title": f"Edital {numero} de {unidade}",
            },
        },
        format="json",
        **actor_headers(
            "gestora",
            ["processo:criar", "edital:criar"],
            key=f"criar-processo-{unidade}-{numero}",
            escopo=unidade,
        ),
    )
    assert resposta.status_code == 201, resposta.content
    edital = Edital.objects.select_related("processo").get(institution_scope=unidade, number=numero)
    gravado = api_client.put(
        f"/api/v1/admin/editais/{edital.id}/rascunho",
        com_o_recurso_respondido(complete_draft(seed=Edital.objects.count())),
        format="json",
        **{
            **actor_headers(
                "preparador",
                ["edital:elaborar"],
                key=f"rascunho-do-{unidade}-{numero}",
                escopo=unidade,
            ),
            "HTTP_IF_MATCH": f'"{edital.revision}"',
        },
    )
    assert gravado.status_code == 200, gravado.content
    edital.refresh_from_db()
    return edital


@pytest.fixture
def ifes(api_client):
    registrar_unidade("serra", nome="Campus Serra", sigla="Serra")
    registrar_unidade("vitoria", nome="Campus Vitória", sigla="Vitória")
    return SimpleNamespace(
        cefor_a=_criar(api_client, "cefor", "31", "PS-01"),
        cefor_b=_criar(api_client, "cefor", "32", "PS-02"),
        serra_a=_criar(api_client, "serra", "31", "PS-01"),
        serra_b=_criar(api_client, "serra", "32", "PS-02"),
        vitoria_a=_criar(api_client, "vitoria", "31", "PS-01"),
        vitoria_b=_criar(api_client, "vitoria", "32", "PS-02"),
    )


@pytest.fixture
def ana(client, provedor, ifes):
    """Elaboradora e Publicadora em todo o Cefor; Elaboradora só num Processo em Serra e noutro em
    Vitória."""
    dela = pessoa("ana", nome="Ana Lima", email="ana.lima@ifes.edu.br")
    vincular(dela, "cefor", "elaborador")
    vincular(dela, "cefor", "publicador")
    no_processo(dela, ifes.serra_b.processo, "elaborador")
    no_processo(dela, ifes.vitoria_a.processo, "elaborador")
    entrar(client, "ana", nome="Ana Lima", email="ana.lima@ifes.edu.br")
    return dela


def _ir_para(client, unidade):
    resposta = client.post(reverse("interface:unidade-ativa"), {"unidade": unidade})
    assert resposta.status_code == 302, resposta.content


def _elabora(client, edital):
    """A pessoa elabora este Edital? Pela tela e pelo comando, que têm de responder o mesmo."""
    from processo_seletivo.editais.application.teto import atualizar_teto_de_inscricoes

    edital.refresh_from_db()
    abre = client.get(reverse("interface:compor", args=[edital.id]), follow=True).status_code == 200
    try:
        with transaction.atomic():
            atualizar_teto_de_inscricoes(
                actor=ator_do_cliente(client),
                edital_id=edital.id,
                teto=2,
                expected_revision=edital.revision,
                correlation_id="teste",
            )
        grava = True
    except DomainError as recusa:
        assert recusa.status in (403, 404)
        grava = False
    # Quem homologa ou publica também abre a composição, e só para ler.
    so_le = ator_do_cliente(client).no(edital.processo_id).can("rascunho:ler")
    assert abre == grava or (abre and so_le), (edital, abre, grava)
    return grava


def _corpo(cliente, rota, *args):
    resposta = cliente.get(reverse(rota, args=args))
    assert resposta.status_code == 200
    return resposta.content.decode()


def _onde_elabora(client, ifes):
    return {nome for nome, edital in vars(ifes).items() if _elabora(client, edital)}


def _administrar(unidade, cliente=None):
    """Um cliente com a sessão do administrador de acessos daquela unidade."""
    cliente = cliente or Client()
    quem = pessoa(f"admin-{unidade}", nome=f"Admin de {unidade}", email=f"{unidade}@ifes.edu.br")
    if not acessos.papeis_vigentes(quem.pk, unidade):
        vincular(quem, unidade, catalogo.ADMINISTRADOR_DE_ACESSOS)
    entrar(cliente, f"admin-{unidade}", nome=quem.first_name, email=quem.email)
    return cliente


def _alterar(cliente, alvo, *, unidade, processo=None, papeis=("elaborador",), tinha=(), **extra):
    endereco = reverse(PAPEIS, args=[alvo.username])
    if processo is not None:
        endereco += f"?processo={processo.pk}"
    return cliente.post(
        endereco,
        {
            "acao": "confirmar",
            "unidade": unidade,
            "papel": list(papeis),
            "tinha": list(tinha),
            "motivo": "Portaria nº 1/2027",
            **extra,
        },
    )


# --- o que cada papel alcança --------------------------------------------------------------------


def test_cada_unidade_so_da_o_que_foi_concedido_nela(client, ifes, ana):
    _ir_para(client, "cefor")
    assert _onde_elabora(client, ifes) == {"cefor_a", "cefor_b"}
    _ir_para(client, "serra")
    assert _onde_elabora(client, ifes) == {"serra_b"}
    assert not ator_do_cliente(client).em_algum("edital:publicar")
    _ir_para(client, "vitoria")
    assert _onde_elabora(client, ifes) == {"vitoria_a"}
    _ir_para(client, "cefor")
    assert ator_do_cliente(client).can("edital:publicar")
    assert ator_do_cliente(client).nos_processos == {}


def test_suspender_numa_unidade_nao_toca_as_outras(client, ifes, ana):
    admin = _administrar("serra")
    suspensao_na_unidade.suspender(
        ator_do_cliente(admin), pessoa=ana, motivo="Portaria 2", now=timezone.now()
    )

    assert acessos.acesso_da_pessoa(ana).escopos == ["cefor", "vitoria"]
    assert client.post(reverse("interface:unidade-ativa"), {"unidade": "serra"}).status_code == 403
    _ir_para(client, "vitoria")
    assert _onde_elabora(client, ifes) == {"vitoria_a"}
    # E a unidade que suspendeu também não dá papel num Processo dela.
    recusa = _alterar(admin, ana, unidade="serra", processo=ifes.serra_a.processo)
    assert recusa.status_code == 409


def test_revogar_num_processo_deixa_os_outros_vinculos(client, ifes, ana):
    admin = _administrar("serra")
    no_processo(ana, ifes.serra_a.processo, "elaborador")
    resposta = _alterar(
        admin,
        ana,
        unidade="serra",
        processo=ifes.serra_b.processo,
        papeis=(),
        tinha=("elaborador",),
    )
    assert resposta.status_code == 302 and RevogacaoDeVinculo.objects.count() == 1

    _ir_para(client, "serra")
    assert _onde_elabora(client, ifes) == {"serra_a"}
    _ir_para(client, "cefor")
    assert _onde_elabora(client, ifes) == {"cefor_a", "cefor_b"}


def test_o_fim_de_um_processo_nao_para_os_outros(client, ifes, ana):
    no_processo(ana, ifes.serra_a.processo, "elaborador")
    ProcessoSeletivo.objects.filter(pk=ifes.serra_b.processo_id).update(status="ENCERRADO")

    _ir_para(client, "serra")
    assert set(ator_do_cliente(client).nos_processos) == {str(ifes.serra_a.processo_id)}
    ProcessoSeletivo.objects.filter(pk=ifes.serra_a.processo_id).update(status="CANCELADO")
    # Sem mais nada em Serra, a unidade deixa de ser dela.
    assert ator_do_cliente(client) is None
    assert acessos.acesso_da_pessoa(ana).escopos == ["cefor", "vitoria"]


def test_quem_so_tem_papel_num_processo_entra_e_trabalha(client, provedor, ifes, api_client):
    """Sem comissão e sem outro papel: entra, acha o Edital, grava, submete e retifica (US3)."""
    rui = pessoa("rui", nome="Rui Melo")
    no_processo(rui, ifes.serra_b.processo, "elaborador")
    entrar(client, "rui", nome="Rui Melo")
    ator = ator_do_cliente(client)
    assert ator.institution_scope == "serra" and ator.permissions == frozenset()

    lista = client.get(reverse("interface:lista")).content.decode()
    assert "Seleção 32 de serra" in lista and "Seleção 31 de serra" not in lista
    assert "32/2027" in client.get(reverse("interface:minhas-etapas")).content.decode()
    assert "Elaborador em 1 Processo" in lista
    assert _elabora(client, ifes.serra_b)

    ifes.serra_b.refresh_from_db()
    with de_antes_da_pergunta_do_atendimento():
        pagina = client.get(reverse("interface:ato", args=[ifes.serra_b.id, "submeter"]))
        enviado = client.post(
            reverse("interface:ato", args=[ifes.serra_b.id, "submeter"]), _campos(pagina)
        )
    ifes.serra_b.refresh_from_db()
    assert enviado.status_code == 302 and ifes.serra_b.status == "EM_REVISAO"
    # O papel é só o dela: homologar o que enviou é de outra pessoa.
    client.post(reverse("interface:ato", args=[ifes.serra_b.id, "homologar"]), _campos(pagina))
    ifes.serra_b.refresh_from_db()
    assert ifes.serra_b.status == "EM_REVISAO"


def _campos(pagina):
    return dict(
        re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', pagina.content.decode())
    )


def test_o_edital_futuro_do_processo_tambem_e_dela(client, provedor, ifes, api_client):
    rui = pessoa("rui", nome="Rui Melo")
    no_processo(rui, ifes.serra_b.processo, "elaborador")
    entrar(client, "rui", nome="Rui Melo")
    novo = api_client.post(
        f"/api/v1/admin/processos/{ifes.serra_b.processo_id}/editais",
        {
            "number": "77",
            "year": 2027,
            "contactEmail": "selecao@exemplo.test",
            "title": "Edital criado depois",
        },
        format="json",
        **actor_headers("gestora", ["edital:criar"], key="edital-futuro-0001", escopo="serra"),
    )
    assert novo.status_code == 201, novo.content

    assert _elabora(client, Edital.objects.get(institution_scope="serra", number="77"))


def test_retifica_so_no_processo_dela(client, provedor, ifes, api_client):
    rui = pessoa("rui", nome="Rui Melo")
    no_processo(rui, ifes.cefor_a.processo, "elaborador")
    entrar(client, "rui", nome="Rui Melo")
    dele = levar_a_publicacao(
        api_client, ifes.cefor_a, chave="publica-dele-0001", regravar_rascunho=False
    )
    outro = levar_a_publicacao(
        api_client, ifes.cefor_b, chave="publica-outro-0001", regravar_rascunho=False
    )

    assert client.get(reverse("interface:retificar", args=[dele.id])).status_code == 200
    assert client.get(reverse("interface:retificar", args=[outro.id])).status_code == 404
    assert not Retificacao.objects.exists()


# --- quem administra os acessos ------------------------------------------------------------------


def test_conceder_num_processo_pela_tela(client, provedor, ifes):
    alvo = pessoa("caio", nome="Caio Reis", email="caio@ifes.edu.br")
    admin = _administrar("serra")
    processo = ifes.serra_a.processo

    escolha = admin.get(reverse(ACESSOS), {"em": "processo"}).content.decode()
    assert "Seleção 31 de serra" in escolha and "cefor" not in escolha
    formulario = admin.get(
        reverse(PAPEIS, args=[alvo.username]), {"processo": processo.pk}
    ).content.decode()
    assert "Campus Serra" in formulario and "PS-01" in formulario
    assert 'value="elaborador"' in formulario and 'value="gestor"' not in formulario
    conferencia = _alterar(admin, alvo, unidade="serra", processo=processo, acao="conferir")
    corpo = conferencia.content.decode()
    assert "Campus Serra" in corpo and "Só no Processo" in corpo and "PS-01" in corpo
    assert not Vinculo.objects.filter(pessoa=alvo).exists()

    assert _alterar(admin, alvo, unidade="serra", processo=processo).status_code == 302

    [vinculo] = Vinculo.objects.filter(pessoa=alvo)
    assert (vinculo.escopo, vinculo.processo_id) == ("serra", processo.pk)
    evento = RegistroAuditoria.objects.get(operation="ACESSO_CONCEDER")
    assert evento.detalhe["processo"] == str(processo.pk)
    assert acessos.papeis_vigentes(alvo.pk, "serra") == []
    entrar(client, "caio", nome="Caio Reis")
    assert _onde_elabora(client, ifes) == {"serra_a"}
    pagina = admin.get(reverse(ACESSOS), {"processo": processo.pk}).content.decode()
    assert "Caio Reis" in pagina and "Portaria nº 1/2027" in pagina
    dele = admin.get(reverse("interface:acessos-pessoa", args=[alvo.username])).content.decode()
    assert "Papéis só em um Processo" in dele and "Seleção 31 de serra" in dele


def test_tirar_da_unidade_avisa_o_que_fica_nos_processos(ifes, ana):
    """O administrador que tira o último papel da unidade não pode ler que nada resta."""
    for edital in (ifes.cefor_a, ifes.cefor_b):
        no_processo(ana, edital.processo, "elaborador")
    conferencia = _alterar(
        _administrar("cefor"),
        ana,
        unidade="cefor",
        papeis=(),
        tinha=("elaborador", "publicador"),
        acao="conferir",
    ).content.decode()

    assert "papel só em 2 Processos" in conferencia and "Nada além disso" not in conferencia


def test_quem_administra_uma_unidade_nao_ve_nem_altera_a_outra(client, ifes, ana):
    admin = _administrar("cefor")
    de_serra = ifes.serra_b.processo
    [vinculo] = Vinculo.objects.filter(processo=de_serra)

    assert admin.get(reverse(ACESSOS), {"processo": de_serra.pk}).status_code == 404
    assert (
        admin.get(reverse(PAPEIS, args=[ana.username]), {"processo": de_serra.pk}).status_code
        == 404
    )
    for papeis, tinha in ((("elaborador",), ()), ((), ("elaborador",))):
        pedido = {"processo": de_serra, "papeis": papeis, "tinha": tinha}
        recusa = _alterar(admin, ana, unidade="cefor", **pedido)
        assert recusa.status_code == 404
    with pytest.raises(DomainError) as recusa:
        acessos.revogar(ator_do_cliente(admin), vinculo=vinculo, motivo="x", now=timezone.now())
    assert recusa.value.status == 404
    # A página da pessoa, vista do Cefor, não conta o que ela faz nas outras unidades.
    dela = admin.get(reverse("interface:acessos-pessoa", args=[ana.username])).content.decode()
    assert "serra" not in dela.lower() and "vitoria" not in dela
    assert not RevogacaoDeVinculo.objects.exists()


def test_unidade_e_processo_que_nao_combinam_sao_impossiveis(ifes, provedor):
    alvo = pessoa("caio", nome="Caio Reis")
    admin = ator_do_cliente(_administrar("cefor"))
    pedido = {
        "pessoa": alvo,
        "escopo": "cefor",
        "papel": "elaborador",
        "processo": ifes.serra_a.processo,
    }
    with pytest.raises(DomainError) as recusa:
        acessos.conceder(admin, **pedido, motivo="x", now=timezone.now())
    assert recusa.value.status == 404
    if connection.vendor == "postgresql":
        # Nem por fora da aplicação: o gatilho recusa a linha.
        with pytest.raises(DatabaseError, match="outra unidade"), transaction.atomic():
            Vinculo.objects.create(
                **pedido, concedido_em=timezone.now(), concedido_por="x", motivo="x"
            )
    assert not Vinculo.objects.filter(pessoa=alvo).exists()


@pytest.mark.parametrize("no_processo_a", [True, False])
def test_trocar_de_unidade_em_outra_aba_nao_grava_na_errada(ifes, provedor, no_processo_a):
    """A página aberta no Cefor, a troca para Serra noutra aba, e o envio da primeira."""
    alvo = pessoa("caio", nome="Caio Reis")
    quem = Client()
    _administrar("cefor", quem)
    vincular(pessoa("admin-cefor"), "serra", catalogo.ADMINISTRADOR_DE_ACESSOS)
    _ir_para(quem, "cefor")
    processo = ifes.cefor_a.processo if no_processo_a else None
    pagina = _alterar(quem, alvo, unidade="cefor", processo=processo, acao="conferir")
    assert pagina.status_code == 200 and 'name="unidade" value="cefor"' in pagina.content.decode()

    _ir_para(quem, "serra")
    recusa = _alterar(quem, alvo, unidade="cefor", processo=processo)

    assert recusa.status_code == 409
    assert "Campus Serra" in recusa.content.decode()
    assert not Vinculo.objects.filter(pessoa=alvo).exists()


def test_o_que_o_processo_nao_aceita(ifes, provedor):
    alvo = pessoa("caio", nome="Caio Reis")
    admin = _administrar("cefor")
    processo = ifes.cefor_a.processo

    assert (
        _alterar(admin, alvo, unidade="cefor", processo=processo, papeis=("gestor",)).status_code
        == 422
    )
    with pytest.raises(DomainError) as recusa:
        acessos.conceder(
            ator_do_cliente(admin),
            pessoa=alvo,
            escopo="cefor",
            papel="gestor",
            processo=processo,
            motivo="x",
            now=timezone.now(),
        )
    assert recusa.value.code == acessos.PAPEL_SO_DA_UNIDADE
    vincular(alvo, "cefor", "elaborador")
    repetido = _alterar(admin, alvo, unidade="cefor", processo=processo)
    assert repetido.status_code == 409 and "em todos os Processos" in repetido.content.decode()
    ProcessoSeletivo.objects.filter(pk=processo.pk).update(status="ENCERRADO")
    outro = pessoa("lia", nome="Lia Sá")
    assert _alterar(admin, outro, unidade="cefor", processo=processo).status_code == 409


def test_administrar_o_acesso_nao_abre_o_edital(ifes, provedor):
    """Conhece o código e o título, e não ganha a leitura do rascunho (112)."""
    admin = _administrar("cefor")
    assert "Seleção 31 de cefor" in admin.get(reverse(ACESSOS), {"em": "processo"}).content.decode()
    assert admin.get(reverse("interface:detalhe", args=[ifes.cefor_a.id])).status_code == 404
    processo = reverse("interface:processo-detalhe", args=[ifes.cefor_a.processo_id])
    assert admin.get(processo).status_code == 404


def test_quem_nao_administra_acessos_nao_chega_a_escolha(client, ifes, ana):
    _ir_para(client, "serra")
    for consulta in ({"em": "processo"}, {"processo": ifes.serra_b.processo_id}):
        assert client.get(reverse(ACESSOS), consulta).status_code == 403


def test_o_processo_do_endereco_que_nao_e_uuid_responde_404(ifes, provedor):
    assert _administrar("cefor").get(reverse(ACESSOS), {"processo": "x"}).status_code == 404


# --- muitos Processos ----------------------------------------------------------------------------


def _muitos(quantos, *, a_partir=0):
    return ProcessoSeletivo.objects.bulk_create(
        ProcessoSeletivo(
            institution_scope="cefor",
            institutional_code=f"PS-2028-{n:03d}",
            title=f"{'Tutores' if n % 2 else 'Bolsistas'} {n}",
            status="ATIVO",
            created_at=timezone.now(),
            created_by="fixture",
            last_changed_at=timezone.now(),
        )
        for n in range(a_partir, a_partir + quantos)
    )


def test_com_muitos_processos_a_escolha_e_por_busca_e_pagina(provedor):
    """Duas opções fixas, vinte Processos por vez, do mais novo para o mais antigo (260)."""
    processos = _muitos(120)
    ProcessoSeletivo.objects.filter(institutional_code="PS-2028-119").update(status="ENCERRADO")
    no_processo(pessoa("caio", nome="Caio Reis"), processos[3], "elaborador")
    admin = _administrar("cefor")

    corpo = admin.get(reverse(ACESSOS), {"em": "processo"}).content.decode()
    linhas = re.findall(r"<strong>(PS-2028-\d+)</strong>", corpo)
    assert len(linhas) == 20 and linhas[0] == "PS-2028-118"
    assert "Mostrando 1 a 20 de 119" in corpo and "PS-2028-119" not in corpo
    # Nenhuma página ganha uma aba por Processo.
    toda = admin.get(reverse(ACESSOS)).content.decode()
    assert (
        len(re.findall(r"<a ", toda.split('class="alcance-do-papel"')[1].split("</nav>")[0])) == 2
    )

    achados = admin.get(reverse(ACESSOS), {"em": "processo", "q": "tutores", "pagina": 2})
    assert "Página 2 de 3" in achados.content.decode() and "q=tutores" in achados.content.decode()
    um = admin.get(reverse(ACESSOS), {"em": "processo", "q": "2028-077"}).content.decode()
    assert re.findall(r"<strong>(PS-2028-\d+)</strong>", um) == ["PS-2028-077"]


def test_o_custo_nao_cresce_com_os_processos(client, provedor):
    from django.test.utils import CaptureQueriesContext

    rui = pessoa("rui", nome="Rui Melo")
    for processo in _muitos(3):
        no_processo(rui, processo, "elaborador")
    admin = _administrar("cefor")
    entrar(client, "rui", nome="Rui Melo")
    paginas = [
        (admin, reverse(ACESSOS)),
        (admin, f"{reverse(ACESSOS)}?em=processo"),
        (admin, reverse("interface:acessos-pessoa", args=[rui.username])),
        (client, reverse("interface:lista")),
        (client, reverse("interface:minhas-etapas")),
    ]

    def medir():
        contas = []
        for quem, endereco in paginas:
            with CaptureQueriesContext(connection) as consultas:
                assert quem.get(endereco).status_code == 200
            contas.append(len(consultas))
        return contas

    medir()  # a primeira aquece os caches do processo
    com_poucos = medir()
    for processo in _muitos(60, a_partir=3):
        no_processo(rui, processo, "elaborador")
    assert medir() == com_poucos


# --- a cadeia do Edital, com cada papel só no Processo --------------------------------------------


def _ato(comando, cliente, edital, **extra):
    """O ato pelo comando, com o ator que a sessão daquela pessoa resolve."""
    edital.refresh_from_db()
    comando(
        actor=ator_do_cliente(cliente),
        edital_id=edital.id,
        expected_revision=edital.revision,
        idempotency_key=f"{comando.__name__}-{edital.id}",
        correlation_id="259",
        **extra,
    )
    edital.refresh_from_db()
    return edital.status


def test_cada_papel_conclui_a_sua_parte_no_processo_e_so_nele(provedor, ifes):
    """Três pessoas sem papel na unidade levam o Edital à publicação; no vizinho, nenhuma age."""
    from processo_seletivo.publicacoes.application.publish_edital import (
        homologate_edital,
        publish_edital,
        submit_edital,
    )

    autoridade = registrar_autoridade(registrar_unidade("serra")).id
    quem = {}
    for papel in ("elaborador", "homologador", "publicador"):
        no_processo(pessoa(papel, nome=papel.title()), ifes.serra_b.processo, papel)
        quem[papel] = Client()
        entrar(quem[papel], papel, nome=papel.title())
    passos = (
        ("elaborador", submit_edital, {}, "EM_REVISAO"),
        ("homologador", homologate_edital, {"reason": "Conferido"}, "HOMOLOGADO"),
        ("publicador", publish_edital, {"autoridade_id": autoridade, "reason": ""}, "PUBLICADO"),
    )
    with de_antes_da_pergunta_do_atendimento():
        for papel, comando, extra, fica in passos:
            with pytest.raises(DomainError) as recusa:
                _ato(comando, quem[papel], ifes.serra_a, **extra)
            assert recusa.value.status == 403
            # Os outros dois também não fazem o que é deste, nem no Processo deles.
            for outro in set(quem) - {papel}:
                with pytest.raises(DomainError) as recusa:
                    _ato(comando, quem[outro], ifes.serra_b, **extra)
                assert recusa.value.status == 403
            minhas = quem[papel].get(reverse("interface:minhas-etapas")).content.decode()
            assert "32/2027" in minhas and "31/2027" not in minhas
            assert _ato(comando, quem[papel], ifes.serra_b, **extra) == fica
    ifes.serra_a.refresh_from_db()
    assert ifes.serra_a.status == "EM_ELABORACAO"


def test_a_segregacao_continua_comparando_a_pessoa(provedor, ifes):
    """Os três papéis no Processo não deixam uma pessoa concluir sozinha o mesmo Edital."""
    from processo_seletivo.publicacoes.application.publish_edital import (
        homologate_edital,
        publish_edital,
        submit_edital,
    )

    rui = pessoa("rui", nome="Rui Melo")
    no_processo(rui, ifes.serra_b.processo, "elaborador", "homologador", "publicador")
    cliente = Client()
    entrar(cliente, "rui", nome="Rui Melo")
    autoridade = registrar_autoridade(registrar_unidade("serra")).id
    with de_antes_da_pergunta_do_atendimento():
        _ato(submit_edital, cliente, ifes.serra_b)
        _ato(homologate_edital, cliente, ifes.serra_b, reason="Conferido")
        with pytest.raises(DomainError):
            _ato(publish_edital, cliente, ifes.serra_b, autoridade_id=autoridade, reason="")
    ifes.serra_b.refresh_from_db()
    assert ifes.serra_b.status == "HOMOLOGADO"


def test_o_modelo_de_aviso_da_unidade_nao_muda_por_quem_publica_num_processo(provedor, ifes):
    """O modelo serve a todos os Processos: só o papel da unidade o altera."""
    from processo_seletivo.avisos.application.modelos import salvar_como_novo_modelo
    from processo_seletivo.avisos.models import ModeloDeAviso

    no_processo(pessoa("rui", nome="Rui Melo"), ifes.serra_b.processo, "publicador")
    cliente = Client()
    entrar(cliente, "rui", nome="Rui Melo")
    ator = ator_do_cliente(cliente).no(ifes.serra_b.processo_id)
    with pytest.raises(DomainError) as recusa:
        salvar_como_novo_modelo(actor=ator, nome="Novo", assunto="Assunto", corpo="Corpo")
    assert recusa.value.status == 404
    assert not ModeloDeAviso.objects.filter(institution_scope="serra").exists()
    detalhe = _corpo(cliente, "interface:detalhe", ifes.serra_b.id)
    assert "Modelos de aviso" not in detalhe
