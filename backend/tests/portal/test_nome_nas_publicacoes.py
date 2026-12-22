"""O nome em maiúsculas nas publicações, e intacto em tudo o que já existia (22/12).

Três afirmações, sobre as inscrições (148), o resultado (017), os convocados (149) e a agenda (167):

- a página e o PDF do ato novo dizem o nome do mesmo jeito, e a inscrição continua como foi escrita;
- o ato publicado **antes** da mudança continua, na página e no PDF, com a grafia com que saiu;
- a relação de habilitados do sorteio (021) o mostra na grafia em que o resumo dela o cobre.

O ato anterior é montado com o código de antes — a composição sem a função — e lido com o de hoje.
"""

import json

import pytest
from django.urls import reverse

from processo_seletivo.agendamento.domain import conteudo as conteudo_da_agenda
from processo_seletivo.agendamento.models import DocumentoDoAtoDaAgenda
from processo_seletivo.convocacao.domain import publicacao as conteudo_dos_convocados
from processo_seletivo.convocacao.models import PublicacaoDeConvocados
from processo_seletivo.divulgacao.domain import conteudo as conteudo_do_resultado
from processo_seletivo.divulgacao.domain import inscricoes as conteudo_das_inscricoes
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.agenda_da_etapa import montar_completa, publicar_agenda
from tests.fixtures.comissao import inscrever
from tests.fixtures.divulgacao import montar_ato_publicavel, publicar_o_ato
from tests.fixtures.inscricoes_publicadas import inscrever_no, montar, publicar
from tests.interface.test_fluxo import texto_de_pdf_bytes

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

COMPOSICOES = (
    conteudo_das_inscricoes,
    conteudo_do_resultado,
    conteudo_dos_convocados,
    conteudo_da_agenda,
)


@pytest.fixture
def como_antes(monkeypatch):
    """Dentro do bloco, a composição é a de antes de 22/12: o nome como foi inscrito."""
    from contextlib import contextmanager

    @contextmanager
    def bloco():
        with monkeypatch.context() as antes:
            for modulo in COMPOSICOES:
                antes.setattr(modulo, "nome_na_publicacao", lambda nome: nome or "")
            antes.setattr(conteudo_da_agenda, "VERSAO", 1)
            yield

    return bloco


def _das_inscricoes(gestor, api_client, manager_headers, process_payload):
    cenario = montar(gestor, api_client, manager_headers, seed=2040, codigo="2040")
    inscrever_no(cenario, 2, primeiro=1)
    return lambda: publicar(cenario, "RECEBIDAS", chave="nomes-recebidas")


def _do_resultado(gestor, api_client, manager_headers, process_payload):
    cenario = montar_ato_publicavel(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=2041,
        codigo="2041",
        pontuacoes=("90.0000", "80.0000"),
        primeiro=1,
    )
    return lambda: publicar_o_ato(cenario, chave="nomes-resultado")


CASOS = {
    "inscricoes": (
        _das_inscricoes,
        "portal:publicacao-das-inscricoes",
        "portal:publicacao-das-inscricoes-documento",
    ),
    "resultado": (_do_resultado, "portal:resultado", "portal:resultado-documento"),
}


def _pagina_e_pdf(client, ato, pagina, documento):
    corpo = client.get(reverse(pagina, args=[ato.id])).content.decode()
    pdf = client.get(reverse(documento, args=[ato.id]))
    assert pdf.status_code == 200
    return corpo, texto_de_pdf_bytes(pdf.content)


@pytest.mark.parametrize("caso", CASOS)
def test_o_ato_novo_diz_o_nome_em_maiusculas_na_pagina_e_no_pdf(
    caso, client, gestor, api_client, manager_headers, process_payload
):
    preparar, pagina, documento = CASOS[caso]
    ato = preparar(gestor, api_client, manager_headers, process_payload)()

    for texto in _pagina_e_pdf(client, ato, pagina, documento):
        assert "CANDIDATA 1" in texto and "CANDIDATA 2" in texto
        assert "Candidata 1" not in texto and "Candidata 2" not in texto
    # A transformação é só do ato: o que a pessoa escreveu continua na inscrição.
    nomes = Inscricao.objects.filter(edital=ato.edital).values_list("nome", flat=True)
    assert {"Candidata 1", "Candidata 2"} <= set(nomes)


@pytest.mark.parametrize("caso", CASOS)
def test_o_ato_publicado_antes_continua_como_saiu(
    caso, client, gestor, api_client, manager_headers, process_payload, como_antes
):
    preparar, pagina, documento = CASOS[caso]
    praticar = preparar(gestor, api_client, manager_headers, process_payload)
    with como_antes():
        ato = praticar()

    for texto in _pagina_e_pdf(client, ato, pagina, documento):
        assert "Candidata 1" in texto and "CANDIDATA 1" not in texto


# --- Os convocados (149) ------------------------------------------------------------------------


@pytest.fixture
def convocada(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from datetime import timedelta

    from django.utils import timezone

    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMA_POR_PUBLICACAO
    from tests.fixtures import documentos_da_convocacao as cenarios
    from tests.fixtures.convocacao import montar_cenario_da_convocacao

    cenario = montar_cenario_da_convocacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="nomes",
        forma=FORMA_POR_PUBLICACAO,
    )
    pessoa, _convocacao = cenarios.convocar_primeira(
        cenario, gestor, chave="nomes-c", vencimento=timezone.now() + timedelta(days=5)
    )
    return cenario[0], Inscricao.objects.get(id=pessoa.id)


def test_os_convocados_de_antes_continuam_como_sairam(client, gestor, convocada, como_antes):
    """O ato novo está em `test_publicacao_de_convocados.py`, nos três lugares em que se lê."""
    from tests.interface.test_publicacao_de_convocados import publicar as publicar_convocados

    edital, pessoa = convocada
    with como_antes():
        declarado = publicar_convocados(edital, gestor, "nomes-pub")
    ato = PublicacaoDeConvocados.objects.get(id=declarado["id"])

    for texto in _pagina_e_pdf(client, ato, "portal:convocados", "portal:convocados-documento"):
        assert pessoa.nome in texto and pessoa.nome.upper() not in texto


# --- A agenda (167) -----------------------------------------------------------------------------


def _pagina_da_agenda(client, ato):
    endereco = reverse("portal:agenda-da-etapa", args=[ato.agenda_id])
    return client.get(endereco).content.decode()


def _pdf_da_agenda(ato):
    return texto_de_pdf_bytes(bytes(DocumentoDoAtoDaAgenda.objects.get(ato=ato).bytes))


def test_a_agenda_nova_diz_o_nome_em_maiusculas_na_pagina_e_no_pdf(
    client, gestor, edital_a, etapa_a2
):
    inscricoes = inscrever(edital_a, 2)
    montar_completa(gestor, edital_a, etapa_a2)
    ato = publicar_agenda(gestor, edital_a, etapa_a2)

    for texto in (_pagina_da_agenda(client, ato), _pdf_da_agenda(ato)):
        assert "CANDIDATA 1" in texto and "Candidata 1" not in texto
    inscricoes[0].refresh_from_db()
    assert inscricoes[0].nome == "Candidata 1"


def test_a_agenda_de_antes_continua_como_saiu_inclusive_depois_de_remarcada(
    client, gestor, edital_a, etapa_a2, como_antes
):
    """A página lê o nome da inscrição, e não dos bytes: é a versão do ato que diz a grafia."""
    from processo_seletivo.agendamento.application import atos_individuais, leitura

    inscricoes = inscrever(edital_a, 2)
    montar_completa(gestor, edital_a, etapa_a2)
    with como_antes():
        ato = publicar_agenda(gestor, edital_a, etapa_a2)
    gravado = _pdf_da_agenda(ato)

    assert "Candidata 1" in gravado and "CANDIDATA" not in gravado
    pagina = _pagina_da_agenda(client, ato)
    assert "Candidata 1" in pagina and "CANDIDATA" not in pagina

    livre = leitura.montagem(
        edital_a, etapa_a2, leitura.agenda_da_etapa(edital_a, etapa_a2)
    ).livres[0]
    atos_individuais.remarcar(
        actor=gestor,
        edital=edital_a,
        etapa_id=etapa_a2,
        inscricao_id=inscricoes[0].id,
        banca_id=livre.banca_id,
        inicio=livre.inicio,
        motivo="falha de conexão comprovada",
        idempotency_key="nomes-remarcar",
    )
    pagina = _pagina_da_agenda(client, ato)
    assert "remarcado em" in pagina
    assert "Candidata 1" in pagina and "CANDIDATA" not in pagina
    assert _pdf_da_agenda(ato) == gravado


# --- A relação de habilitados do sorteio (021, R-015) --------------------------------------------


def test_a_relacao_do_sorteio_mostra_o_nome_que_o_resumo_cobre(
    client, gestor, api_client, manager_headers, process_payload
):
    """Recalculado **das células da página**: outra grafia de um dos lados, e a conta não fecharia.

    A leitura por máquina e a tela que vai ao ar na transmissão saem da mesma relação, e dizem o
    mesmo nome.
    """
    import re

    from processo_seletivo.shared.canonical import canonical_sha256
    from processo_seletivo.sorteios.application.previa import recortes_do_marco
    from processo_seletivo.sorteios.application.relacao import publicar_relacao
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados
    from tests.fixtures.sorteio import certame_de_sorteio, presidente

    certame = certame_de_sorteio(gestor, api_client, manager_headers, process_payload)
    onde = {
        "edital": certame["edital"],
        "perfil_id": certame["perfil"],
        "marco_id": certame["marco"],
    }
    projetados = recortes_do_marco(**onde)["recortes"][0]["participantes"]
    declarado = publicar_relacao(
        actor=presidente(),
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=certame["perfil"],
        marco_id=certame["marco"],
        idempotency_key="nomes-relacao",
        correlation_id="teste-nomes",
    )
    relacao = RelacaoDeHabilitados.objects.get(pk=declarado["relacao"])
    corpo = client.get(reverse("portal:relacao-de-habilitados", args=[relacao.id])).content.decode()
    linhas = re.findall(r"<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>", corpo)

    recalculado = canonical_sha256(
        {
            "relationId": str(relacao.id),
            "editalId": str(relacao.edital_id),
            "versionId": str(relacao.versao_id),
            "profileId": str(relacao.perfil_id),
            "milestoneId": str(relacao.marco_id),
            "listId": None,
            "methodHash": relacao.metodo_hash,
            "criterion": relacao.criterio_de_projecao,
            "participants": [
                {"publicNumber": int(numero), "name": nome, "protocol": protocolo}
                for numero, nome, protocolo in linhas
            ],
        }
    )
    nomes = [nome for _numero, nome, _protocolo in linhas]
    inscritos = [inscricao.nome for inscricao in certame["inscricoes"]]

    assert len(linhas) == relacao.quantidade > 0
    assert recalculado == relacao.resumo
    assert sorted(nomes) == sorted(nome.upper() for nome in inscritos)
    assert not set(nomes) & set(inscritos)

    por_maquina = client.get(reverse("public-relacao-de-habilitados", args=[relacao.id])).json()
    congelados = recortes_do_marco(**onde)["recortes"][0]["participantes"]
    assert [item["name"] for item in por_maquina["participants"]] == nomes
    assert [item["nome"] for item in projetados] == nomes
    assert [item["nome"] for item in congelados] == nomes


def test_o_conteudo_gravado_leva_o_nome_que_a_pagina_mostra(
    gestor, api_client, manager_headers, process_payload
):
    """O nome entra nos bytes, e com eles no resumo: nada se transforma na leitura."""
    ato = _das_inscricoes(gestor, api_client, manager_headers, process_payload)()
    conteudo = json.loads(bytes(ato.conteudo_publico))

    ampla = conteudo["perfis"][0]["listas"][0]["constam"]
    assert [linha["candidato"] for linha in ampla] == ["CANDIDATA 1", "CANDIDATA 2"]
