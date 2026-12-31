"""A página do Centro de Controle do Edital: a porta, os dois links e os casos-limite (136).

**A porta é a do detalhe** (FR-4701, D-002): o mesmo 404 para o Edital de outra unidade, e o detalhe
para o Edital sem andamento. **Desde a `138` o Centro é a página do Edital** (FR-4860): estes casos
abrem a rota do Edital; o redirecionamento de `/centro/` e a página anterior estão em
`test_centro_como_pagina.py`.
"""

import pytest
from django.urls import reverse

from processo_seletivo.interface import conceitos as c
from tests.fixtures.andamento import certame_p1, certame_s1
from tests.fixtures.autoridades import registrar_unidade
from tests.fixtures.edital import mudanca_de_vagas
from tests.fixtures.publicacao import create_retification
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

OUTRA = "campus-136"


def mapa(texto):
    """O mapa só: a barra lateral também usa `aria-current`, para a seção em que se está."""
    return texto.split('<nav class="cc-mapa"', 1)[1].split("</nav>", 1)[0]


def centro(client, edital, fase=None):
    url = reverse("interface:detalhe", args=[edital.id])
    return client.get(url + (f"?fase={fase}" if fase else ""))


@pytest.fixture
def s1(gestor, api_client, manager_headers, process_payload, seletor_ligado):
    return certame_s1(gestor, api_client, manager_headers, process_payload)


def test_a_pagina_do_edital_publicado_e_o_centro_e_leva_a_pagina_anterior(client, s1):
    """138, FR-4860, FR-4867, FR-4874: o Centro na rota do Edital, sem faixa, e o link de volta."""
    edital = s1["edital"]
    identificar(client, "carlos", ["gestor"])

    resposta = centro(client, edital)
    assert resposta.status_code == 200
    texto = resposta.content.decode()
    anterior = reverse("interface:pagina-anterior", args=[edital.id])
    assert texto.count(f'href="{anterior}"') == 1
    assert "Em validação" not in texto and "Onde estamos" in texto
    # FR-4720: três estados separados, cada um com rótulo.
    for rotulo in ("Situação administrativa", "Inscrições", "Seu papel aqui"):
        assert f"<dt>{rotulo}</dt>" in texto
    # Aqui `maria` preside: a condução é dela, e o Gestor pode intervir (196, Q-MA-1).
    assert "Você acompanha a seleção e pode intervir na condução, que é da presidência." in texto
    # FR-4740: a administração depois da operação.
    administracao = texto.split('id="administracao"', 1)[1]
    for titulo in ("Documentos publicados", "Ações e consultas do Edital", "Quem atuou"):
        assert f">{titulo}</h3>" in administracao
    assert texto.index('id="agora-titulo"') < texto.index('id="administracao-titulo"')

    detalhe = client.get(anterior).content.decode()
    assert "Abrir o Centro de Controle" not in detalhe
    assert f'href="{reverse("interface:detalhe", args=[edital.id])}"' in detalhe


def test_a_frase_do_papel_e_a_lista_de_outros_papeis_nao_se_contradizem(client, s1):
    """196, Q-MA-1: quem lê "Você conduz" não lê o ato de quem conduz como de outro papel.

    O Gestor lia as duas coisas na mesma página, porque a frase perguntava pela porta e a lista,
    pela responsabilidade.
    """
    paginas = {}
    for subject, papeis in (("carlos", ["gestor"]), ("maria", [])):
        identificar(client, subject, papeis)
        paginas[subject] = centro(client, s1["edital"]).content.decode()

    assert "Você conduz a seleção." not in paginas["carlos"]
    assert "<strong>Quem conduz a seleção:</strong>" in paginas["carlos"]
    assert "Você conduz a seleção." in paginas["maria"]
    assert "<strong>Quem conduz a seleção:</strong>" not in paginas["maria"]


def test_sem_fase_escolhida_o_detalhe_nao_vem(client, s1):
    """262, FR-16602: nem sem pedido, nem com o de uma fase que não existe."""
    identificar(client, "carlos", ["gestor"])
    for fase in (None, "inexistente"):
        texto = centro(client, s1["edital"], fase=fase).content.decode()
        assert 'id="detalhe-da-fase"' not in texto
        assert "aria-current" not in mapa(texto) and "consultada" not in mapa(texto)


def test_o_mapa_tem_oito_fases_e_uma_so_consultada(client, s1):
    """FR-4708, FR-4731."""
    identificar(client, "carlos", ["gestor"])
    texto = centro(client, s1["edital"], fase="classificacao").content.decode()

    assert texto.count('<li class="cc-fase') == 8
    # FR-4748: o sinal do andamento sempre com a palavra.
    edital = mapa(texto).split('data-fase="publicacao"', 1)[1].split("</li>", 1)[0]
    assert "✓" in edital and "Concluída" in edital
    for rotulo in ("Abertura", "Seleção", "Ocupação"):
        assert f">{rotulo}</h3>" in texto
    assert mapa(texto).count('aria-current="true"') == 1
    assert texto.count('<span class="oculto">fase consultada: </span>') == 1


def test_antes_da_publicacao_a_pagina_do_edital_e_o_detalhe(
    client, api_client, manager_headers, process_payload, seletor_ligado
):
    """D-002, FR-4702; 138, FR-4860: sem andamento, a rota do Edital desenha o detalhe."""
    from processo_seletivo.processos.models import Edital

    criado = api_client.post(
        "/api/v1/admin/processos", process_payload, format="json", **manager_headers
    )
    assert criado.status_code == 201, criado.content
    edital = Edital.objects.get(processo_id=criado.json()["id"])
    identificar(client, "carlos", ["gestor"])
    resposta = centro(client, edital)

    assert resposta.status_code == 200
    assert [t.name for t in resposta.templates][0] == "interface/detalhe.html"
    assert reverse("interface:pagina-anterior", args=[edital.id]) not in resposta.content.decode()


def test_o_edital_de_outra_unidade_e_inexistente(client, s1):
    """FR-4701: o mesmo 404 do detalhe."""
    registrar_unidade(OUTRA)
    identificar(client, "carlos", ["gestor"], escopo=OUTRA)

    assert centro(client, s1["edital"]).status_code == 404
    anterior = reverse("interface:pagina-anterior", args=[s1["edital"].id])
    assert client.get(anterior).status_code == 404


def test_sem_identidade_pede_identificacao(client, s1):
    resposta = centro(client, s1["edital"])
    assert resposta.status_code == 302
    assert reverse("interface:identificar") in resposta.url


def test_o_edital_sem_inscricao_nao_tem_nada_em_aberto(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """Caso-limite: o porquê de "Nada em aberto" é o da `127`."""
    vazio = certame_s1(gestor, api_client, manager_headers, process_payload, quantos=0)
    identificar(client, "carlos", ["gestor"])
    resposta = centro(client, vazio["edital"])
    texto = resposta.content.decode()

    assert resposta.context["centro"].total == 0
    assert "<strong>Nada em aberto:</strong> nenhum Perfil com marco recebeu inscrição." in texto
    assert '<article class="cc-destaque"' not in texto


def test_a_retificacao_em_curso_aparece_e_poe_o_edital_em_curso(client, s1, api_client):
    """Caso-limite: a Retificação pode mudar qualquer fase, e a página o diz."""
    create_retification(api_client, s1["edital"], mudanca_de_vagas(5), suffix="cc136")
    identificar(client, "carlos", ["gestor"])
    resposta = centro(client, s1["edital"], fase="publicacao")
    texto = resposta.content.decode()

    [edital] = [f for f in resposta.context["centro"].fases if f.chave == c.PUBLICACAO]
    assert edital.andamento == c.EM_CURSO
    assert c.RETIFICACAO_EM_CURSO in texto
    assert "Retificação em curso</strong>" in texto


def test_a_retificacao_em_homologacao_e_a_acao_de_quem_homologa(client, s1, api_client):
    """Item 1 da revisão do PR #443: a regra da `104` (FR-2819, FR-2820) vale no Centro.

    Quem homologa não tem providência sua no S1 — a relação é de quem conduz —, e a Retificação
    submetida espera por ele. O Centro dizia "Nenhuma ação é sua agora" e "nada a fazer agora" na
    fase Edital, e mais abaixo "aguarda você"; o detalhe, pela `104`, já nomeava a Retificação como
    o ato da pessoa.
    """
    from tests.fixtures.edital import actor_headers

    retificacao = create_retification(
        api_client, s1["edital"], mudanca_de_vagas(5), suffix="cc136h"
    )
    submissao = api_client.post(
        f"/api/v1/admin/retificacoes/{retificacao.id}/submissoes",
        format="json",
        **{
            **actor_headers("retificador", ["retificacao:submeter"], key="retificacao-cc136h-2"),
            "HTTP_IF_MATCH": '"1"',
        },
    )
    assert submissao.status_code == 200, submissao.content
    identificar(client, "bruno.homologador", ["homologador"])

    detalhe = client.get(reverse("interface:pagina-anterior", args=[s1["edital"].id]))
    assert detalhe.context["retificacao_aguarda_voce"]

    resposta = centro(client, s1["edital"])
    texto = resposta.content.decode()
    composto = resposta.context["centro"]
    [edital] = [f for f in composto.fases if f.chave == c.PUBLICACAO]

    assert composto.suas == [] and composto.tem_sua
    assert "Nada em aberto" not in texto and "Nada depende de você" not in texto
    assert "Uma Retificação deste Edital aguarda você:</strong>" in texto
    assert f'href="{reverse("interface:retificacao-detalhe", args=[retificacao.id])}"' in texto
    cartao = mapa(texto).split('data-fase="publicacao"', 1)[1].split("</li>", 1)[0]
    assert not edital.parada and "nada a fazer agora" not in cartao
    assert '<span class="cc-marca sua">1 sua</span>' in cartao
    # As inscrições, desde 18/12: a relação de recebidas e a homologação devidas (196, FR-9815).
    assert composto.onde == "Há algo em aberto em Edital, inscrições e classificação."
    assert composto.onde_detalhe.startswith("1 ação é sua e ")
    # O atalho e o subtítulo contam a Retificação com as ações dela (262, UX-5101).
    assert composto.quantas_suas == 1
    assert ">Ir para a sua ação <" in texto and ">Sua ação</h3>" in texto


def test_o_sorteio_s1_mostra_a_relacao_como_acao_de_quem_conduz(client, s1):
    """S1 da `127`: a presidência (`maria`) tem a relação; quem só acompanha, não."""
    identificar(client, "maria", [])
    resposta = centro(client, s1["edital"])
    nomes = [i.titulo for i in resposta.context["centro"].suas]
    assert "Congelar a relação" in nomes

    identificar(client, "auditora", ["auditor"])
    resposta = centro(client, s1["edital"])
    assert resposta.status_code == 200
    assert not resposta.context["centro"].suas


def test_as_acoes_ficam_ao_lado_da_outra_coisa_e_os_documentos_a_vista(client, s1):
    """262, FR-16600, FR-16606 e a FR-10016 da `198`: a grade é das ações e das outras operações."""
    identificar(client, "maria", [])
    texto = centro(client, s1["edital"]).content.decode()
    grade = texto.split('class="cc-grade cc-grade-das-acoes', 1)[1].split('id="quem-faz-o-que"')[0]
    assert grade.index('id="agora-titulo"') < grade.index('id="outra-coisa"')

    # Um toque do topo, e fora de qualquer recolhido.
    assert '<a href="#documentos-publicados">1 documento publicado</a>' in texto
    antes = texto.split('id="documentos-publicados"', 1)[0]
    assert antes.count("<details") == antes.count("</details>")
    historico = texto.split('class="cartao cc-recolhido cc-historico"', 1)[1]
    assert "<h3>Quem atuou</h3>" in historico and "<h3>Contato do Edital</h3>" in historico


def test_quem_nao_tem_ato_le_que_nada_depende_dele_e_o_resto_sob_demanda(client, s1):
    """262, FR-16605."""
    identificar(client, "auditora", ["auditor"])
    texto = centro(client, s1["edital"]).content.decode()
    agora = texto.split('id="agora-titulo"', 1)[1].split("</section>", 1)[0]
    assert "<strong>Nada depende de você neste Edital agora.</strong>" in agora
    assert "<summary>Com outras pessoas · " in agora and "quem conduz a seleção" in agora
    assert "cc-atalho" not in texto


def test_as_fases_do_edital_tem_detalhe_proprio(client, s1):
    """FR-4735: documentos na fase Edital, a linha das inscrições, o que o encerramento pede."""
    identificar(client, "carlos", ["gestor"])
    texto = centro(client, s1["edital"], fase="publicacao").content.decode()
    detalhe = texto.split('id="detalhe-da-fase"', 1)[1].split("</section>", 1)[0]
    assert "Publicação original nº 1" in detalhe and "corrige-se por Retificação" in detalhe

    texto = centro(client, s1["edital"], fase="inscricoes").content.decode()
    detalhe = texto.split('id="detalhe-da-fase"', 1)[1].split("</section>", 1)[0]
    assert "Inscrições" in detalhe and "enviadas" in detalhe

    texto = centro(client, s1["edital"], fase="conclusao").content.decode()
    detalhe = texto.split('id="detalhe-da-fase"', 1)[1].split("</section>", 1)[0]
    assert "O encerramento é do Gestor" in detalhe


def test_a_fase_por_lista_traz_o_roteiro_e_o_porque_recolhido(client, s1):
    """FR-4733, FR-4736: o roteiro à vista, o porquê de cada passo num bloco recolhido só."""
    identificar(client, "carlos", ["gestor"])
    texto = centro(client, s1["edital"], fase="classificacao").content.decode()
    detalhe = texto.split('id="detalhe-da-fase"', 1)[1].split("</section>", 1)[0]
    assert '<ol class="cc-roteiro"' in detalhe
    assert "Congelar a relação" in detalhe and "no GPS: congelar a relação" not in detalhe
    assert detalhe.count("<summary>Entenda os passos desta fase</summary>") == 1


def test_o_perfil_sem_inscricao_diz_o_mesmo_no_mapa_e_na_tabela(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado
):
    """FR-4102 da `127`: nada a fazer, e nenhuma célula pede ato.

    O mapa lia as providências, que já saíam do Perfil vazio, e a tabela lia as células, que
    ficavam: "nada a fazer agora" ao lado de "ação: Classificar a lista" (auditoria de 31/12/2026).
    """
    vazio = certame_p1(
        gestor, api_client, manager_headers, process_payload, quantos=0, distribuidas=0
    )
    identificar(client, "maria", [])
    texto = centro(client, vazio["edital"], fase="classificacao").content.decode()

    assert "Classificar a lista</" not in texto.split('id="listas-titulo"', 1)[1]
    assert "acao-da-lista" not in texto
    detalhe = texto.split('id="detalhe-da-fase"', 1)[1].split("</section>", 1)[0]
    assert "há ação agora" not in detalhe
    assert "Não se aplica" in detalhe
