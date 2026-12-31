"""Quem lê o que ainda não foi publicado, por URL direta e em toda rota (112).

**Varredura, e não lista de rotas.** A spec planejava uma tabela que cada rota nova precisaria
entrar; aqui a rota nova entra sozinha: os casos percorrem as rotas da gestão que o Django resolve,
com o identificador de um Edital em elaboração no caminho, e cobram a mesma resposta de todas. A que
servir o não publicado a quem não sabe dele reprova sem ninguém lembrar de registrá-la (FR-3525).
"""

import ast
import re
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.http import Http404
from django.urls import NoReverseMatch, get_resolver, reverse
from django.utils import timezone

from processo_seletivo.interface.porta_do_nao_publicado import PortaDoNaoPublicadoMiddleware
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application import leitura_do_nao_publicado as regra
from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import Alcance
from processo_seletivo.publicacoes.models_retificacao import Retificacao
from processo_seletivo.seguranca.acessos import GERIR
from tests.conftest import ator_institucional
from tests.fixtures.anexos import criar_anexo
from tests.fixtures.comissao import constituir
from tests.fixtures.edital import actor_headers, caminho_perfil, complete_draft
from tests.fixtures.publicacao import create_retification, levar_a_publicacao
from tests.interface.conftest import identificar

pytestmark = pytest.mark.django_db

#: Número e título de Edital não publicado: nada disto sai a quem não sabe dele.
EXISTENCIA = ("Sigiloso Alfa", "7701/2026", "Sigiloso Beta", "7702/2026")
#: O que os atos não publicados dizem: nem a comissão nem o auditor o leem.
CONTEUDO = ("Perfil Sigiloso", "Motivo sigiloso da Retificação")

SEM_EXISTENCIA = {
    "integrante": [],
    "julgador": ["julgador"],
    "exportador": ["exportador"],
    "piloto": ["participante-piloto-assistente"],
    "comunicacao": ["comunicacao"],
    "formalizacao": ["formalizacao"],
}
COM_EXISTENCIA = {"auditora": ["auditor"], "presidente": [], "membro": []}
COM_CONTEUDO = {
    "elaborador": ["elaborador"],
    "homologador": ["homologador"],
    "publicador": ["publicador"],
    "gestor": ["gestor"],
}
#: As rotas de Edital abertas a quem só sabe que ele existe. **Literal, e não a do código**: abrir
#: mais uma é decisão, e tem de mudar aqui também.
BASTA_A_EXISTENCIA = {"detalhe", "centro-do-edital", "auditoria"}
INTERFACE = Path(__file__).resolve().parents[2] / "processo_seletivo/interface"
OS_TRES = ("edital_id", "retificacao_id", "processo_id")


class Cenario:
    """Alfa: Processo só com um Edital em elaboração. Beta: em elaboração, ao lado de um publicado
    que tem uma Retificação em curso."""

    alfa = beta = publicado = retificacao = anexo = None


def _criar(api_client, numero, titulo, processo=None):
    cabecalho = actor_headers(
        "gestora", ["processo:criar", "edital:criar"], key=f"criar-edital-{numero}-0001"
    )
    dados = {
        "number": numero,
        "year": 2026,
        "contactEmail": "selecao@exemplo.test",
        "title": titulo,
    }
    if processo is None:
        resposta = api_client.post(
            "/api/v1/admin/processos",
            {"institutionalCode": f"PS-{numero}", "title": titulo, "firstEdital": dados},
            format="json",
            **cabecalho,
        )
    else:
        resposta = api_client.post(
            f"/api/v1/admin/processos/{processo.id}/editais", dados, format="json", **cabecalho
        )
    assert resposta.status_code == 201, resposta.content
    return Edital.objects.select_related("processo").get(number=numero)


@pytest.fixture
def cenario(api_client, seletor_ligado, raiz_de_arquivos):
    c = Cenario()
    c.alfa = _criar(api_client, "7701", "Sigiloso Alfa")
    rascunho = complete_draft(seed=7)
    rascunho["profiles"][0]["name"] = "Perfil Sigiloso"
    gravado = api_client.put(
        f"/api/v1/admin/editais/{c.alfa.id}/rascunho",
        rascunho,
        format="json",
        **{
            **actor_headers("preparador", ["edital:elaborar"], key="rascunho-do-alfa-0001"),
            "HTTP_IF_MATCH": f'"{c.alfa.revision}"',
        },
    )
    assert gravado.status_code == 200, gravado.content
    c.anexo = criar_anexo(c.alfa)
    c.publicado = levar_a_publicacao(api_client, _criar(api_client, "10", "Edital Aberto"))
    c.beta = _criar(api_client, "7702", "Sigiloso Beta", processo=c.publicado.processo)
    c.retificacao = create_retification(
        api_client,
        c.publicado,
        [
            {
                "targetPath": caminho_perfil("name"),
                "operation": "REPLACE",
                "newValue": "Perfil Sigiloso",
            }
        ],
    )
    Retificacao.objects.filter(pk=c.retificacao.pk).update(
        justification="Motivo sigiloso da Retificação"
    )
    constituir(
        ator_institucional("carlos", "comissao:gerir"),
        c.alfa.processo,
        [("presidente", "PRESIDENTE"), ("membro", "MEMBRO")],
    )
    c.alfa.refresh_from_db()
    return c


@pytest.fixture
def seletor_ligado(settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True


def _entrar(client, quem):
    papeis = {**SEM_EXISTENCIA, **COM_EXISTENCIA, **COM_CONTEUDO}[quem]
    identificar(client, quem, papeis)


def _rotas():
    """`(nome, parâmetros)` de toda rota da gestão, as incluídas de outros apps também."""

    def anda(resolver):
        for item in resolver.url_patterns:
            if hasattr(item, "url_patterns"):
                yield from anda(item)
            else:
                yield item.name

    gestao = next(
        r for r in get_resolver().url_patterns if getattr(r, "namespace", None) == "interface"
    )
    for nome in dict.fromkeys(anda(gestao)):
        [(_, parametros)] = gestao.reverse_dict.getlist(nome)[0][0]
        yield nome, parametros


ROTAS = dict(_rotas())
SO_POR_GET = {"sair"}  # sairia da identidade no meio da varredura


def _endereco(nome, **ids):
    """O endereço da rota, com um valor plausível para cada parâmetro que o caso não fixa."""
    valores = {
        parametro: ids.get(
            parametro,
            {
                "indice": "0",
                "sub": "0",
                "acao": "encerrar",
                "ato": "suspender",
                "numero": 1,
                "ordem": 1,
            }.get(parametro, uuid4()),
        )
        for parametro in ROTAS[nome]
    }
    try:
        return reverse(f"interface:{nome}", kwargs=valores)
    except NoReverseMatch:
        return reverse(
            f"interface:{nome}",
            kwargs={k: ("x" if k not in OS_TRES else v) for k, v in valores.items()},
        )


def _com(parametro):
    return [nome for nome, parametros in ROTAS.items() if parametro in parametros]


def _sem_nenhum():
    return [
        nome
        for nome, parametros in ROTAS.items()
        if not set(OS_TRES) & set(parametros) and nome not in SO_POR_GET
    ]


def _texto(resposta):
    if getattr(resposta, "streaming", False):
        return ""
    return resposta.content.decode("utf-8", "ignore")


def _corpo(resposta):
    """O corpo sem o que muda a cada pedido: identificador, token do formulário e hora."""
    texto = re.sub(r"[0-9a-f]{8}-?([0-9a-f]{4}-?){3}[0-9a-f]{12}", "ID", _texto(resposta))
    texto = re.sub(r'name="csrfmiddlewaretoken" value="[^"]+"', "", texto)
    return re.sub(r"\d\d:\d\d(:\d\d(\.\d+)?)?", "HORA", texto)


def test_a_varredura_enxerga_as_rotas():
    """Quem verifica que o detector ainda enxerga: vazio, ele passaria para sempre."""
    assert len(_com("edital_id")) > 100
    assert {"compor-etapa", "coincidencias-fila", "relatorio-do-edital"} <= set(_com("edital_id"))
    assert set(_com("retificacao_id")) == {
        "retificacao-detalhe",
        "retificacao-editar",
        "retificacao-ato",
    }
    assert "processo-detalhe" in _com("processo_id")


# ---------------------------------------------------------------------------
# Quem não sabe que o ato existe (FR-3508, FR-3510 a FR-3513, FR-3517, FR-3520, FR-3527)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("quem", SEM_EXISTENCIA)
def test_toda_rota_do_nao_publicado_responde_como_a_do_inexistente(client, cenario, quem):
    _entrar(client, quem)
    alvos = {
        "edital_id": cenario.alfa.id,
        "processo_id": cenario.alfa.processo_id,
        "retificacao_id": cenario.retificacao.id,
    }
    fora = []
    for parametro in OS_TRES:
        for nome in _com(parametro):
            endereco = _endereco(nome, **alvos)
            lido, gravado = client.get(endereco), client.post(endereco)
            inexistente = client.get(_endereco(nome))
            if (lido.status_code, gravado.status_code) != (404, 404):
                fora.append((nome, lido.status_code, gravado.status_code))
            elif _corpo(lido) != _corpo(inexistente):
                fora.append((nome, "o corpo difere do inexistente"))

    assert fora == []


@pytest.mark.parametrize("quem", SEM_EXISTENCIA)
def test_nenhuma_pagina_sem_identificador_conta_que_ele_existe(client, cenario, quem):
    """A lista, a busca, a agenda, Minhas atividades e as que vierem depois (SC-1063)."""
    _entrar(client, quem)
    consultas = ({}, {"edital": cenario.alfa.id}, {"situacao": "todos"}, {"busca": "PS-7701"})
    vazou = [
        (nome, consulta, dito)
        for nome in _sem_nenhum()
        for consulta in consultas
        for dito in (*EXISTENCIA, *CONTEUDO)
        if dito in _texto(client.get(_endereco(nome), consulta))
    ]

    assert vazou == []


@pytest.mark.parametrize("quem", SEM_EXISTENCIA)
def test_o_identificador_pela_query_responde_como_o_do_inexistente(client, cenario, quem):
    """A porta das rotas só lê o caminho: o Edital que chega por `?edital=` ou pelo formulário tem
    de dar a mesma resposta, em status e corpo, que um identificador inventado."""
    _entrar(client, quem)
    # O índice da linha, informado: sem ele cada fragmento sorteia o seu, e nenhum corpo se repete.
    companhias = (
        {"indice": "0"},
        {"indice": "0", "marco": uuid4()},
        {"indice": "0", "prefixo": "marco-0-0"},
    )
    fora = []
    for nome in _sem_nenhum():
        endereco = _endereco(nome)
        for companhia in companhias:
            real, inventado = (
                client.get(endereco, {"edital": edital_id, "edital_id": edital_id, **companhia})
                for edital_id in (cenario.alfa.id, uuid4())
            )
            if (real.status_code, _corpo(real)) != (inventado.status_code, _corpo(inventado)):
                fora.append((nome, companhia, real.status_code, inventado.status_code))
        real, inventado = (
            client.post(f"{endereco}?indice=0", {"edital": edital_id, "edital_id": edital_id})
            for edital_id in (cenario.alfa.id, uuid4())
        )
        if (real.status_code, _corpo(real)) != (inventado.status_code, _corpo(inventado)):
            fora.append((nome, "POST", real.status_code, inventado.status_code))

    assert fora == []


#: Quem lê um Edital da query ou do formulário, e o que o confere. **Literal**: a leitura nova tem
#: de perguntar à regra e entrar aqui, porque a varredura acima só conhece os parâmetros de hoje.
LEEM_DA_QUERY = {
    "views.py:_edital_do_fragmento": "exigir_a_leitura",
    "views.py:fragmento_perfil_duplicado": "só pergunta se veio; lê por _edital_do_fragmento",
    "views.py:fragmento_conferir_referencia": "exigir_a_leitura, e _edital_do_fragmento",
    # A Equipe do Processo (250), sempre depois de _processo_para_gerir.
    "views_da_equipe.py:_desenhar": "escolha entre os Editais publicados do próprio Processo",
    "views_da_equipe.py:_alocar_conferencia": "o comando, que confere o Edital no Processo",
    "views_da_equipe.py:_conferir_saida": "só devolve ao endereço da página",
    "views_da_equipe.py:_feito": "só devolve ao endereço da página",
    "views_da_equipe.py:_com_o_edital": "só devolve ao endereço da página",
    "views.py:minhas_etapas": "filtro sobre as atividades da própria pessoa",
    "modelos_de_edital.py:biblioteca": "_destino, que exige edital:elaborar",
    "modelos_de_edital.py:detalhe": "_destino",
    "modelos_de_edital.py:aplicar": "_destino",
    "modelos_de_edital.py:detalhe_de_referencia": "_destino",
    "modelos_de_edital.py:aplicar_referencia": "_destino",
    "modelos_de_edital.py:_valores_do_formulario": "a curadoria, só entre os publicados",
    "modelos_de_edital.py:disponibilizar": "a curadoria, só entre os publicados",
    "experimentar.py:inicio": "escolha entre os Editais publicados, e o comando, que confere",
    "acessos.py:formalizacao": "escolha entre os Editais designáveis, já publicados",
}


def _quem_le_edital_da_query():
    achados = set()
    for modulo in sorted(INTERFACE.glob("*.py")):
        for funcao in ast.walk(ast.parse(modulo.read_text())):
            if not isinstance(funcao, ast.FunctionDef):
                continue
            corpo = ast.unparse(funcao)
            if re.search(r"request\.(GET|POST)(\.get(list)?\(|\[)'edital(_id)?'", corpo):
                achados.add(f"{modulo.name}:{funcao.name}")
    return achados


def test_todo_edital_lido_da_query_tem_quem_o_confira():
    assert _quem_le_edital_da_query() == set(LEEM_DA_QUERY)


def test_a_rota_com_os_dois_identificadores_confere_os_dois(cenario, rf):
    """Hoje nenhuma rota os recebe juntos; a que vier não pode conferir só o primeiro."""
    pedido = rf.get("/gestao/")
    pedido.session = {
        "interface_identidade": {
            "subject": "integrante",
            "escopo": "cefor",
            "papeis": [],
            "origem": "demonstracao",
        }
    }
    pedido.resolver_match = SimpleNamespace(namespaces=["interface"], url_name="nova")
    porta = PortaDoNaoPublicadoMiddleware(lambda _: None)
    ids = {"edital_id": cenario.publicado.id, "retificacao_id": cenario.retificacao.id}

    with pytest.raises(Http404):
        porta.process_view(pedido, None, (), ids)
    assert porta.process_view(pedido, None, (), {"edital_id": cenario.publicado.id}) is None


def test_a_busca_e_as_abas_nao_contam_o_que_a_lista_omite(client, cenario):
    _entrar(client, "integrante")
    endereco = reverse("interface:lista")

    lista = client.get(endereco, {"situacao": "todos"})
    assert [p.id for p in lista.context["processos"]] == [cenario.publicado.processo_id]
    assert lista.context["contagem"].todos == 1
    # A marca da Retificação em curso também não sai (FR-3508).
    [edital] = lista.context["processos"][0].editais_da_linha
    assert edital.retificacoes_em_curso == []
    for termo in ("7701/2026", "7702", "Sigiloso Beta", "Alfa"):
        busca = client.get(endereco, {"busca": termo})
        assert busca.context["contagem"].encontrados_no_total == 0, termo


def test_o_publicado_ao_lado_do_nao_publicado_nao_o_entrega(client, cenario):
    """O Processo e o Edital publicados seguem abertos, sem o Edital irmão nem a Retificação."""
    _entrar(client, "integrante")
    for endereco in (
        reverse("interface:detalhe", args=[cenario.publicado.id]),
        reverse("interface:pagina-anterior", args=[cenario.publicado.id]),
        reverse("interface:retificar", args=[cenario.publicado.id]),
        reverse("interface:processo-detalhe", args=[cenario.publicado.processo_id]),
        reverse("interface:processo-ato", args=[cenario.publicado.processo_id, "cancelar"]),
        reverse("interface:ato", args=[cenario.publicado.id, "encerrar"]),
    ):
        resposta = client.get(endereco)
        assert resposta.status_code == 200, endereco
        corpo = _texto(resposta)
        assert not [dito for dito in (*EXISTENCIA, *CONTEUDO) if dito in corpo], endereco
        assert str(cenario.retificacao.id) not in corpo, endereco
        # "Nenhuma" seria mentira: há uma, e esta pessoa não a pode saber (FR-3510).
        assert "etificações em curso" not in corpo, endereco
        assert "Nenhuma Retificação em curso" not in corpo, endereco


def test_de_outra_unidade_ninguem_alcanca(client, cenario):
    identificar(client, "ana", ["elaborador", "gestor"], escopo="serra")
    for endereco in (
        reverse("interface:detalhe", args=[cenario.alfa.id]),
        reverse("interface:previa", args=[cenario.alfa.id]),
        reverse("interface:retificacao-detalhe", args=[cenario.retificacao.id]),
        reverse("interface:processo-detalhe", args=[cenario.alfa.processo_id]),
    ):
        assert client.get(endereco).status_code == 404, endereco


# ---------------------------------------------------------------------------
# Quem sabe que ele existe e não o lê (FR-3504, FR-3505, FR-3509, FR-3518)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("quem", COM_EXISTENCIA)
def test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem(client, cenario, quem):
    _entrar(client, quem)
    fora = []
    for nome in _com("edital_id"):
        endereco = _endereco(nome, edital_id=cenario.alfa.id, processo_id=cenario.alfa.processo_id)
        resposta = client.get(endereco)
        if nome in BASTA_A_EXISTENCIA:
            assert not [dito for dito in CONTEUDO if dito in _texto(resposta)], nome
            continue
        if resposta.status_code != 403 or "ler o Edital antes da publicação" not in _texto(
            resposta
        ):
            fora.append((nome, resposta.status_code))
    assert fora == []

    detalhe = client.get(reverse("interface:detalhe", args=[cenario.alfa.id]))
    assert detalhe.status_code == 200
    corpo = _texto(detalhe)
    assert "7701/2026" in corpo and "Sigiloso Alfa" in corpo and "Em elaboração" in corpo
    assert "Quem atuou" not in corpo and "Validação do conteúdo" not in corpo
    assert reverse("interface:previa", args=[cenario.alfa.id]) not in corpo

    # A Retificação em curso não é deles (P-4), nem pelo endereço.
    for nome in _com("retificacao_id"):
        endereco = _endereco(nome, retificacao_id=cenario.retificacao.id)
        assert client.get(endereco).status_code == 404, nome


@pytest.mark.parametrize("quem", COM_EXISTENCIA)
def test_nenhuma_pagina_mostra_o_conteudo_a_quem_so_sabe_que_existe(client, cenario, quem):
    _entrar(client, quem)
    vazou = [
        (nome, dito)
        for nome in _sem_nenhum()
        for consulta in ({}, {"edital": cenario.alfa.id})
        for dito in CONTEUDO
        if dito in _texto(client.get(_endereco(nome), consulta))
    ]

    assert vazou == []


def test_o_vinculo_vale_so_no_proprio_processo(client, cenario):
    _entrar(client, "presidente")
    lista = _texto(client.get(reverse("interface:lista"), {"situacao": "todos"}))

    assert "Sigiloso Alfa" in lista and "Sigiloso Beta" not in lista
    assert client.get(reverse("interface:detalhe", args=[cenario.beta.id])).status_code == 404


@pytest.mark.parametrize("quem", [*COM_EXISTENCIA, *COM_CONTEUDO])
def test_o_cancelado_antes_de_publicar_so_oferece_o_que_abre(client, cenario, quem):
    """A situação "Cancelado" não diz se houve publicação, e as ações do publicado apareciam."""
    Edital.objects.filter(pk=cenario.alfa.pk).update(status=Edital.Status.CANCELADO)
    _entrar(client, quem)
    corpo = _texto(client.get(reverse("interface:detalhe", args=[cenario.alfa.id])))
    destinos = set(re.findall(rf'href="(/gestao/editais/{cenario.alfa.id}/[^"#]*)', corpo))

    assert [(d, r) for d in destinos if (r := client.get(d).status_code) != 200] == []
    assert "Relatório do Edital" not in corpo


def test_quem_le_continua_a_saber_que_nao_ha_retificacao_em_curso(client, cenario):
    Retificacao.objects.filter(pk=cenario.retificacao.pk).update(
        status=Retificacao.Status.CANCELADA
    )
    _entrar(client, "homologador")
    for nome in ("detalhe", "pagina-anterior"):
        corpo = _texto(client.get(reverse(f"interface:{nome}", args=[cenario.publicado.id])))
        assert "Nenhuma Retificação em curso" in corpo, nome


def test_a_presidencia_continua_a_constituir_e_a_alocar_antes_da_publicacao(client, cenario):
    _entrar(client, "presidente")
    detalhe = _texto(client.get(reverse("interface:detalhe", args=[cenario.alfa.id])))
    endereco = reverse("interface:comissao", args=[cenario.alfa.processo_id])
    assert endereco in detalhe
    assert client.get(endereco).status_code == 200
    for nome in ("processo-detalhe", "supervisao"):
        endereco = reverse(f"interface:{nome}", args=[cenario.alfa.processo_id])
        assert client.get(endereco).status_code == 200, nome


def test_o_auditor_chega_a_trilha_do_edital_nao_publicado(client, cenario):
    _entrar(client, "auditora")
    endereco = reverse("interface:auditoria", args=[cenario.alfa.id])

    assert endereco in _texto(client.get(reverse("interface:detalhe", args=[cenario.alfa.id])))
    assert client.get(endereco).status_code == 200


# ---------------------------------------------------------------------------
# Quem prepara, revisa, publica ou conduz (FR-3503, FR-3507)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("quem", COM_CONTEUDO)
def test_quem_trabalha_no_edital_le_tudo_inclusive_o_anexo(client, cenario, quem):
    _entrar(client, quem)
    for nome, args in (
        ("detalhe", [cenario.alfa.id]),
        ("compor-etapa", [cenario.alfa.id, "perfis"]),
        ("previa", [cenario.alfa.id]),
        ("previa-documento", [cenario.alfa.id]),
        ("anexo-arquivo", [cenario.alfa.id, cenario.anexo.id]),
        ("ato", [cenario.alfa.id, "cancelar"]),
        ("retificacao-detalhe", [cenario.retificacao.id]),
        ("processo-detalhe", [cenario.alfa.processo_id]),
    ):
        assert client.get(reverse(f"interface:{nome}", args=args)).status_code == 200, nome
    lista = _texto(client.get(reverse("interface:lista"), {"situacao": "todos"}))
    assert "Sigiloso Alfa" in lista and "Sigiloso Beta" in lista


# ---------------------------------------------------------------------------
# O custo, e a regra sem requisição (FR-3501, FR-3526, SC-1065; EC-1 a EC-3, EC-8)
# ---------------------------------------------------------------------------


def test_a_lista_nao_paga_por_edital_que_omite(client, cenario, api_client):
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    def consultas(quem):
        _entrar(client, quem)
        with CaptureQueriesContext(
            connection,
        ) as lidas:
            client.get(reverse("interface:lista"), {"situacao": "todos"})
        return len(lidas)

    antes = {quem: consultas(quem) for quem in ("integrante", "elaborador")}
    for numero in range(7710, 7714):
        _criar(api_client, str(numero), f"Sigiloso {numero}")
    depois = {quem: consultas(quem) for quem in ("integrante", "elaborador")}

    assert antes == depois
    assert antes["integrante"] <= antes["elaborador"]


def test_a_porta_custa_uma_consulta_a_quem_nao_le_e_nenhuma_a_quem_le(
    cenario, django_assert_num_queries
):
    with django_assert_num_queries(0):
        regra.alcance_do_edital(ator_institucional("ana", regra.LER), cenario.alfa.id)
    with django_assert_num_queries(1):
        regra.alcance_do_edital(ator_institucional("joao"), cenario.alfa.id)


def test_o_que_conta_e_a_publicacao_e_nao_a_situacao(cenario):
    """O cancelado sem publicação continua não publicado, e o publicado e encerrado, publicado."""
    joao = ator_institucional("joao")
    Edital.objects.filter(pk=cenario.alfa.pk).update(status=Edital.Status.CANCELADO)
    Edital.objects.filter(pk=cenario.publicado.pk).update(status=Edital.Status.CANCELADO)
    Retificacao.objects.filter(pk=cenario.retificacao.pk).update(
        status=Retificacao.Status.CANCELADA
    )

    assert regra.alcance_do_edital(joao, cenario.alfa.id) is Alcance.NENHUM
    assert regra.alcance_do_edital(joao, cenario.publicado.id) is Alcance.CONTEUDO
    assert regra.alcance_da_retificacao(joao, cenario.retificacao.id) is Alcance.NENHUM


def test_quem_administra_acessos_nao_le_e_a_leitura_vale_so_no_proprio_escopo(cenario):
    acessos = ator_institucional("rita", GERIR)

    assert regra.alcance_do_edital(acessos, cenario.alfa.id) is Alcance.NENHUM
    assert not regra.conhece_o_processo(acessos, cenario.alfa.processo_id)
    assert regra.conhece_o_processo(acessos, cenario.publicado.processo_id)


def test_a_visao_institucional_nao_concede_a_leitura(cenario):
    """Hoje só o gestor tem as duas; um papel só com a visão não vê o não publicado (EC-11)."""
    from processo_seletivo.interface import relatorio_consolidado, visao_geral

    diretoria = ator_institucional("diretora", visao_geral.CONSULTAR)
    _, linhas, _ = visao_geral.ler(diretoria, {"ano": visao_geral.TODOS})
    conjunto = relatorio_consolidado.conjunto_de(diretoria, {"criterio": "manual"})

    assert [linha.edital.id for linha in linhas] == [cenario.publicado.id]
    assert [edital.id for edital in conjunto.alcancados] == [cenario.publicado.id]


def test_o_vinculo_encerrado_deixa_de_valer(cenario):
    from processo_seletivo.comissoes.models import MembroComissao

    membro = ator_institucional("membro")
    assert regra.alcance_do_edital(membro, cenario.alfa.id) is Alcance.EXISTENCIA
    MembroComissao.objects.filter(identity_subject="membro").update(
        ativo=False, inativado_em=timezone.now(), inativado_por="carlos"
    )
    assert regra.alcance_do_edital(membro, cenario.alfa.id) is Alcance.NENHUM
