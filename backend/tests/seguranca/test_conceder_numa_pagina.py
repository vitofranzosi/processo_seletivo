"""Quem, onde e o quê numa página, e o que falta no Processo recém-criado (260).

O que a concessão já garantia — motivo, trilha, corrida, unidade trocada em outra aba, papel que o
Processo não aceita — continua nos testes da 254 e da 259, pelos mesmos envios.
"""

import re
from urllib.parse import urlencode

import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils.html import strip_tags

from processo_seletivo.interface import equipe
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.seguranca import acessos as catalogo
from tests.interface.conftest import identificar
from tests.seguranca.apoio import entrar, no_processo, pessoa, vincular
from tests.seguranca.test_papel_em_tres_unidades import (
    _administrar,
    _ir_para,
    _muitos,
    ifes,  # noqa: F401  (fixture)
)

pytestmark = pytest.mark.django_db

CONCEDER = reverse("interface:acessos-conceder")


def _papeis(alvo):
    return reverse("interface:acessos-pessoa-papeis", args=[alvo.username])


def _marcados(corpo):
    return set(re.findall(r'name="papel" value="([\w-]+)" checked', corpo))


def _texto(corpo):
    return " ".join(strip_tags(corpo).split())


@pytest.fixture
def caio():
    return pessoa("caio", nome="Caio Reis", email="caio@ifes.edu.br")


# --- a página ------------------------------------------------------------------------------------


def test_os_papeis_so_aparecem_depois_de_quem_e_onde(ifes, provedor, caio):  # noqa: F811
    admin = _administrar("serra")
    for consulta in ({}, {"pessoa": caio.username}, {"processo": ifes.serra_a.processo_id}):
        corpo = admin.get(CONCEDER, consulta).content.decode()
        assert 'name="papel"' not in corpo, consulta
        assert "Aparece depois de escolher quem e onde" in corpo
    # Nenhum alcance vem escolhido: "toda a unidade" por omissão daria poder demais. E são links,
    # que levam à resposta também antes de o script carregar.
    aberta = admin.get(CONCEDER).content.decode()
    onde = aberta.split('aria-labelledby="onde-titulo"')[1].split("</section>")[0]
    for em in ("processo", "unidade"):
        assert f'href="{CONCEDER}?em={em}&amp;unidade=serra"' in onde
    assert "aria-current" not in onde
    assert "Campus Serra" in aberta

    for consulta, destino in (
        ({"em": "unidade"}, _papeis(caio)),
        (
            {"processo": ifes.serra_a.processo_id},
            f"{_papeis(caio)}?processo={ifes.serra_a.processo_id}",
        ),
    ):
        resposta = admin.get(CONCEDER, {"pessoa": caio.username, **consulta})
        assert resposta["Location"] == destino
        assert 'name="papel"' in admin.get(destino).content.decode()


def test_trocar_a_pessoa_ou_o_lugar_le_os_papeis_de_novo(ifes, provedor, caio):  # noqa: F811
    lia = pessoa("lia", nome="Lia Sá")
    vincular(caio, "serra", "publicador")
    no_processo(caio, ifes.serra_a.processo, "julgador")
    no_processo(caio, ifes.serra_b.processo, "elaborador")
    admin = _administrar("serra")

    def ler(quem, processo=None):
        endereco = _papeis(quem) + (f"?processo={processo.pk}" if processo else "")
        corpo = admin.get(endereco).content.decode()
        tinha = set(re.findall(r'name="tinha" value="([\w-]+)"', corpo))
        assert _marcados(corpo) == tinha
        return corpo, tinha

    na_unidade, tinha = ler(caio)
    assert tinha == {"publicador"}
    no_a, tinha = ler(caio, ifes.serra_a.processo)
    assert tinha == {"julgador"} and "já pode, pela unidade" in no_a
    assert ler(caio, ifes.serra_b.processo)[1] == {"elaborador"}
    assert ler(lia, ifes.serra_a.processo)[1] == set()
    # Os links de troca levam só a outra resposta, e papel nenhum.
    a = ifes.serra_a.processo_id
    assert f'href="{CONCEDER}?processo={a}&amp;unidade=serra"' in no_a
    assert f'href="{CONCEDER}?pessoa={caio.username}&amp;unidade=serra"' in no_a
    assert f'href="{CONCEDER}?em=unidade&amp;unidade=serra"' in na_unidade
    assert not re.search(r'(?:href|hx-get)="[^"]*papel=', no_a + na_unidade)


def test_a_pagina_sugere_os_cinco_mais_novos_e_so_eles_saem_do_banco(provedor, caio):
    _muitos(40)
    ProcessoSeletivo.objects.filter(institutional_code="PS-2028-039").update(status="ENCERRADO")
    admin = _administrar("cefor")

    def sugeridos(**consulta):
        with CaptureQueriesContext(connection) as consultas:
            corpo = admin.get(CONCEDER, {"em": "processo", **consulta}).content.decode()
        listas = [
            c["sql"]
            for c in consultas
            if '"institutional_code"' in c["sql"] and "ORDER BY" in c["sql"]
        ]
        assert listas and all("LIMIT 5" in sql for sql in listas)
        return corpo, re.findall(r"<strong>(PS-2028-\d+)</strong>", corpo)

    corpo, codigos = sugeridos()
    assert codigos == [f"PS-2028-0{n}" for n in (38, 37, 36, 35, 34)]
    assert "Os 5 mais novos de 39" in corpo
    assert sugeridos(q="2028-007")[1] == ["PS-2028-007"]
    corpo, codigos = sugeridos(q="tutores", pessoa=caio.username)
    assert len(codigos) == 5 and f"pessoa={caio.username}&amp;processo=" in corpo
    assert "Nenhum Processo em andamento com esse código" in sugeridos(q="nada disto")[0]


def test_so_a_unidade_ativa_e_so_codigo_e_titulo(ifes, provedor):  # noqa: F811
    """FR-16311: quem só administra acessos não aprende a situação do que não foi publicado."""
    admin = _administrar("serra")
    corpo = admin.get(CONCEDER, {"em": "processo"}).content.decode()
    assert "Seleção 31 de serra" in corpo and "cefor" not in corpo
    lista = admin.get(reverse("interface:acessos"), {"em": "processo"}).content.decode()
    for pagina in (corpo, lista):
        conteudo = _texto(pagina.split("<main")[1])
        assert "elaboração" not in conteudo.lower() and "Edital" not in conteudo.replace(
            "nos Editais dele", ""
        )
    # O mesmo código existe no Cefor, e o endereço dele não abre aqui.
    assert admin.get(CONCEDER, {"processo": ifes.cefor_a.processo_id}).status_code == 404


def test_trocar_a_unidade_em_outra_aba_para_as_escolhas(ifes, provedor, caio):  # noqa: F811
    """A página do Cefor não segue em Serra. A recusa ao htmx, `conceder.js` a abre."""
    admin = _administrar("cefor")
    vincular(pessoa("admin-cefor"), "serra", catalogo.ADMINISTRADOR_DE_ACESSOS)
    _ir_para(admin, "cefor")
    aberta = admin.get(CONCEDER).content.decode()
    assert f'hx-post="{CONCEDER}?unidade=cefor"' in aberta

    _ir_para(admin, "serra")
    for consulta in ({"em": "processo"}, {"pessoa": caio.username, "em": "unidade"}):
        endereco = f"{CONCEDER}?{urlencode({**consulta, 'unidade': 'cefor'})}"
        recusa = admin.get(endereco)
        assert recusa.status_code == 409 and "Campus Serra" in recusa.content.decode()
        pelo_htmx = admin.get(endereco, headers={"HX-Request": "true"})
        assert pelo_htmx.status_code == 409


def test_ninguem_chega_aos_proprios_papeis_pela_pagina(ifes, provedor):  # noqa: F811
    admin = _administrar("cefor")
    eu = pessoa("admin-cefor")
    resposta = admin.get(CONCEDER, {"pessoa": eu.username, "em": "unidade"}, follow=True)
    assert resposta.redirect_chain[-1][0] == reverse("interface:acessos-pessoa", args=[eu.username])


def test_quem_nao_concede_nao_abre_a_pagina(client, ifes, provedor):  # noqa: F811
    vincular(pessoa("gabi", nome="Gabi"), "cefor", "gestor")
    entrar(client, "gabi", nome="Gabi")
    for consulta in ({}, {"em": "processo"}, {"processo": ifes.cefor_a.processo_id}):
        assert client.get(CONCEDER, consulta).status_code == 403


# --- o Processo recém-criado ---------------------------------------------------------------------


@pytest.fixture
def gabi(client, provedor, ifes):  # noqa: F811
    dela = pessoa("gabi", nome="Gabi Gestora", email="gabi@ifes.edu.br")
    vincular(dela, "serra", "gestor")
    vincular(pessoa("dora", nome="Dora Acessos"), "serra", catalogo.ADMINISTRADOR_DE_ACESSOS)
    entrar(client, "gabi", nome="Gabi Gestora", email="gabi@ifes.edu.br")
    return dela


def _agora(cliente, edital):
    resposta = cliente.get(reverse("interface:processo-detalhe", args=[edital.processo_id]))
    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    return corpo.split('aria-labelledby="acoes-processo"')[1].split("</section>")[0]


def test_sem_ninguem_para_elaborar_a_pagina_diz_e_diz_a_quem_pedir(client, gabi, ifes):  # noqa: F811
    cartao = _agora(client, ifes.serra_a)
    texto = _texto(cartao)
    assert "Falta definir quem vai elaborar o Edital 31/2027" in texto
    assert (
        "O papel é o de Elaborador. "
        "Peça o acesso a quem administra os acessos da unidade: Dora Acessos. "
        "Para publicar, faltam também Homologador e Publicador."
    ) in texto
    assert "Conceder acesso neste Processo" not in texto and "Aguardando quem elabora" not in texto
    assert "Ver quem tem cada papel" in texto
    # A presidência, que só fará falta para avaliar, é da Equipe até a publicação (261, FR-16505).
    assert "presid" not in texto
    # Só o que falta agora leva o traço.
    assert cartao.count('class="orientacao falta"') == 1


def test_com_quem_elabore_a_pagina_nomeia_e_diz_o_que_falta_depois(client, gabi, ifes):  # noqa: F811
    no_processo(pessoa("ana", nome="Ana Lima"), ifes.serra_a.processo, "elaborador")
    for nome in ("Bia", "Caio", "Davi", "Eva"):
        vincular(pessoa(nome.lower(), nome=nome), "serra", "elaborador")
    vincular(pessoa("hugo", nome="Hugo"), "serra", "homologador")
    texto = _texto(_agora(client, ifes.serra_a))
    assert "O Edital 31/2027 já pode ser elaborado Quem elabora: Ana Lima, Bia, Caio e mais 2." in (
        texto
    )
    assert "Para publicar, ainda falta Publicador." in texto and "orientacao falta" not in texto
    # No Processo ao lado, a Ana não aparece.
    assert "Ana Lima" not in _texto(_agora(client, ifes.serra_b))

    vincular(pessoa("pia", nome="Pia"), "serra", "publicador")
    texto = _texto(_agora(client, ifes.serra_a))
    assert "Para publicar" not in texto and "Peça" not in texto


def test_uma_pessoa_so_nos_tres_papeis_nao_leva_o_edital_a_publicacao(client, gabi, ifes):  # noqa: F811
    ana = pessoa("ana", nome="Ana Lima")
    no_processo(ana, ifes.serra_a.processo, "elaborador", "homologador", "publicador")
    texto = _texto(_agora(client, ifes.serra_a))
    assert "Quem elabora: Ana Lima. Para publicar, será preciso outra pessoa" in texto
    vincular(pessoa("pia", nome="Pia"), "serra", "publicador")
    assert "outra pessoa" not in _texto(_agora(client, ifes.serra_a))


def test_quem_conduz_e_concede_parte_do_processo(client, gabi, ifes, caio):  # noqa: F811
    vincular(gabi, "serra", catalogo.ADMINISTRADOR_DE_ACESSOS)
    destino = f"{CONCEDER}?processo={ifes.serra_a.processo_id}"
    assert f'href="{destino}"' in _agora(client, ifes.serra_a)
    equipe = client.get(reverse("interface:comissao", args=[ifes.serra_a.processo_id]))
    assert f'href="{destino}"' in equipe.content.decode()
    # Unidade e Processo já respondidos: só falta a pessoa.
    corpo = client.get(destino).content.decode()
    assert "Só no Processo" in corpo and "Onde pode atuar?" not in corpo


def test_a_suspensa_nao_conta_como_quem_pode(client, gabi, ifes):  # noqa: F811
    ana = pessoa("ana", nome="Ana Lima")
    no_processo(ana, ifes.serra_a.processo, "elaborador")
    type(ana).objects.filter(pk=ana.pk).update(is_active=False)
    assert "Falta definir quem vai elaborar" in _texto(_agora(client, ifes.serra_a))


@pytest.mark.parametrize(
    ("situacao", "papel", "verbo", "espera", "faz"),
    [
        ("EM_REVISAO", "homologador", "homologar", "aguarda homologação", "homologa"),
        ("HOMOLOGADO", "publicador", "publicar", "aguarda publicação", "publica"),
    ],
)
def test_a_orientacao_acompanha_o_edital_ate_a_publicacao(
    client,
    gabi,
    ifes,  # noqa: F811
    situacao,
    papel,
    verbo,
    espera,
    faz,
):
    """261, FR-16505: enviado o Edital, a página dizia "compor e publicar", e calava a falta."""
    Edital.objects.filter(pk=ifes.serra_a.pk).update(status=situacao)
    texto = _texto(_agora(client, ifes.serra_a))
    assert f"Falta definir quem vai {verbo} o Edital 31/2027" in texto
    assert f"O papel é o de {papel.capitalize()}. Peça o acesso a quem administra" in texto
    # Quem já fez a sua parte sai da conta.
    assert "Elaborador" not in texto

    vincular(pessoa("hugo", nome="Hugo"), "serra", papel)
    texto = _texto(_agora(client, ifes.serra_a))
    assert f"O Edital 31/2027 {espera} Quem {faz}: Hugo." in texto and "Falta definir" not in texto


def test_quem_enviou_e_homologou_nao_e_quem_publica(client, gabi, ifes, monkeypatch):  # noqa: F811
    ana = pessoa("ana", nome="Ana Lima")
    no_processo(ana, ifes.serra_a.processo, "homologador", "publicador")
    Edital.objects.filter(pk=ifes.serra_a.pk).update(status="HOMOLOGADO")
    monkeypatch.setattr(
        equipe,
        "participantes_em_lote",
        lambda editais: {
            e.id: {"elaborou": ana.username, "homologou": ana.username} for e in editais
        },
    )
    texto = _texto(_agora(client, ifes.serra_a))
    assert "Falta definir quem vai publicar" in texto
    assert "Ana Lima enviou e homologou, e por isso não publica. O papel é o de Publicador." in (
        texto
    )
    vincular(pessoa("pia", nome="Pia"), "serra", "publicador")
    texto = _texto(_agora(client, ifes.serra_a))
    assert "Quem publica: Pia." in texto and "Falta definir" not in texto


def _mais_um(processo, numero, situacao):
    return Edital.objects.create(
        processo=processo,
        institution_scope=processo.institution_scope,
        number=str(numero),
        year=2027,
        title="Outro",
        status=situacao,
        created_at=processo.created_at,
        created_by="fixture",
    )


def test_varios_editais_na_mesma_etapa_pedem_uma_frase_so(client, gabi, ifes):  # noqa: F811
    """O papel é do Processo: a frase do primeiro calava os outros. E a falta vem na frente."""
    vincular(pessoa("ana", nome="Ana Lima"), "serra", "elaborador")
    for numero in (901, 902):
        _mais_um(ifes.serra_a.processo, numero, "EM_ELABORACAO")
    _mais_um(ifes.serra_a.processo, 903, "EM_REVISAO")
    cartao = _agora(client, ifes.serra_a)
    texto = _texto(cartao)
    assert cartao.count("orientacao-frase") == 2
    assert "3 Editais já podem ser elaborados Quem elabora: Ana Lima." in texto
    assert texto.index("quem vai homologar o Edital 903/2027") < texto.index("3 Editais")
    # O que falta depois é dito uma vez, e sem repetir quem falta agora.
    assert texto.count("Para publicar") == 1 and "falta também Publicador" in texto


def test_quem_conduz_e_tem_o_ato_nao_le_a_propria_espera(client, gabi, ifes):  # noqa: F811
    """O botão já é o próximo passo: ao lado dele, só o que ainda falta para publicar."""
    vincular(gabi, "serra", "elaborador")
    cartao = _agora(client, ifes.serra_a)
    texto = _texto(cartao)
    assert "Elaborar o Edital 31/2027" in texto and "orientacao-frase" not in cartao
    assert "Para publicar, ainda faltam Homologador e Publicador." in texto
    for papel in ("homologador", "publicador"):
        vincular(pessoa(papel, nome=papel), "serra", papel)
    assert 'class="orientacao' not in _agora(client, ifes.serra_a)


def test_quem_nao_conduz_nao_le_o_preparo(ifes, provedor):  # noqa: F811
    cliente = Client()
    vincular(pessoa("pia", nome="Pia"), "serra", "publicador")
    entrar(cliente, "pia", nome="Pia")
    assert 'class="orientacao' not in _agora(cliente, ifes.serra_a)


def test_na_demonstracao_continua_a_frase_de_antes(client, seletor_ligado, ifes):  # noqa: F811
    """Ali não há vínculo, e "ninguém pode" seria falso."""
    identificar(client, "gustavo.gestor", ["gestor"])
    texto = _texto(_agora(client, ifes.cefor_a))
    assert "Aguardando quem elabora" in texto and "Falta definir" not in texto


# --- a Equipe e a lista --------------------------------------------------------------------------


def test_a_equipe_diz_o_que_falta_e_quando(client, gabi, ifes):  # noqa: F811
    from processo_seletivo.comissoes.models import MembroComissao
    from tests.seguranca.apoio import AGORA

    MembroComissao.objects.create(
        processo=ifes.serra_a.processo,
        identity_subject=pessoa("lia", nome="Lia Sá").username,
        funcao="PRESIDENTE",
        criado_por="fixture",
        criado_em=AGORA,
    )
    endereco = reverse("interface:comissao", args=[ifes.serra_a.processo_id])
    sem_elaborador = client.get(endereco).content.decode()
    assert sem_elaborador.count('class="equipe-falta">Ninguém') == 1
    vincular(pessoa("ana", nome="Ana Lima"), "serra", "elaborador")
    corpo = client.get(endereco).content.decode()
    assert "sem Homologador, Publicador" in _texto(corpo) and "pronta" not in _texto(corpo)
    linhas = {
        papel: [_texto(c) for c in re.findall(r"<td>(.*?)</td>", resto, re.S)]
        for papel, resto in re.findall(r'<th scope="row">([^<]+)</th>(.*?)</tr>', corpo, re.S)
    }
    assert linhas["Elaborador"] == ["Ana Lima pela unidade", "Agora"]
    assert linhas["Homologador"] == ["Ninguém", "Para publicar o Edital"]
    assert linhas["Julgador de recursos"] == ["Ninguém", "Se houver recurso"]
    # O que só fará falta depois não leva cor; o que para o trabalho agora leva.
    assert 'class="equipe-falta">Ninguém' not in corpo

    Edital.objects.filter(pk=ifes.serra_a.pk).update(status="PUBLICADO")
    depois = client.get(endereco).content.decode()
    assert "sem Homologador" not in _texto(depois) and "Para retificar o Edital" in depois


@pytest.mark.parametrize(
    ("situacoes", "agora", "faltam"),
    [
        (("EM_ELABORACAO",), {"Elaborador"}, "Elaborador, Homologador, Publicador"),
        (("EM_REVISAO",), {"Homologador"}, "Homologador, Publicador"),
        (("HOMOLOGADO",), {"Publicador"}, "Publicador"),
        (("PUBLICADO",), set(), ""),
        (
            ("EM_ELABORACAO", "HOMOLOGADO"),
            {"Elaborador", "Publicador"},
            "Elaborador, Homologador, Publicador",
        ),
        (("PUBLICADO", "EM_REVISAO"), {"Homologador"}, "Homologador, Publicador"),
    ],
)
def test_o_que_falta_agora_acompanha_o_edital(ifes, situacoes, agora, faltam):  # noqa: F811
    """Enviado à homologação, quem falta agora é quem homologa; homologado, quem publica."""
    processo = ifes.serra_a.processo
    Edital.objects.filter(pk=ifes.serra_a.pk).update(status=situacoes[0])
    for numero, situacao in enumerate(situacoes[1:], start=900):
        Edital.objects.create(
            processo=processo,
            institution_scope="serra",
            number=str(numero),
            year=2027,
            title="Outro",
            status=situacao,
            created_at=processo.created_at,
            created_by="fixture",
        )
    linhas = equipe.papeis(processo)
    assert {linha["papel"] for linha in linhas if linha["falta_agora"]} == agora
    assert {linha["papel"] for linha in linhas if linha["quando"] == "Agora"} == agora
    assert ", ".join(linha["papel"] for linha in linhas if linha["falta"]) == faltam


def test_a_lista_vazia_nao_diz_que_a_unidade_nao_tem_processo(client, provedor, ifes):  # noqa: F811
    julia = pessoa("julia", nome="Júlia")
    no_processo(julia, ifes.vitoria_a.processo, "julgador")
    vincular(julia, "serra", "gestor")
    entrar(client, "julia", nome="Júlia")
    _ir_para(client, "vitoria")
    texto = _texto(client.get(reverse("interface:lista")).content.decode())
    assert "Você ainda não possui Processos disponíveis para atuação nesta unidade." in texto
    assert "Nenhum Processo Seletivo no seu escopo" not in texto
    # Quem conhece todos lê que não há nenhum, porque não há.
    ProcessoSeletivo.objects.filter(institution_scope="serra").update(status="ATIVO")
    _ir_para(client, "serra")
    assert "Você ainda não possui" not in _texto(
        client.get(reverse("interface:lista")).content.decode()
    )
