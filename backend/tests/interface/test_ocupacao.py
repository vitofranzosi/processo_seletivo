"""A tela da ocupação: os quatro números, os estados que não são zero, e o GET que não apura (016).

**O que só um teste de interface alcança** é o defeito que nasce no GET: um número regenerado ao
abrir a tela passaria a afirmar ocupação que ato nenhum sustenta. O domínio não o pega, porque lá
ninguém abre tela.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.ocupacao import MODALIDADE_PPI
from tests.integration.ocupacao.test_emissao import apurar
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def abrir(client, edital):
    return client.get(reverse("interface:ocupacao", args=[edital.id, MARCO]))


def test_a_rota_pende_do_marco_como_a_do_corte():
    """O recorte é o do marco, e a tela lista todas as listas dele juntas."""
    caminho = reverse(
        "interface:ocupacao",
        args=["00000000-0000-4000-8000-000000000001", "00000000-0000-4000-8000-000000000002"],
    )

    assert caminho.endswith("/ocupacao")
    assert "/marcos/" in caminho


def test_as_duas_rotas_da_ocupacao_sao_distintas():
    edital = "00000000-0000-4000-8000-000000000001"
    marco = "00000000-0000-4000-8000-000000000002"

    leitura = reverse("interface:ocupacao", args=[edital, marco])
    emissao = reverse("interface:emitir-apuracao", args=[edital, marco])

    assert leitura != emissao
    assert emissao.endswith("/ocupacao/apurar")


def test_a_tela_diz_os_numeros_juntos_depois_de_apurar(client, seletor_ligado, cenario, gestor):
    """Os três juntos, e **nunca um deles sozinho** (`UX-031`, revista pela 277)."""
    edital, _, _ = cenario
    apurar(edital, gestor)
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    cabecalho = pagina[pagina.index("<thead") : pagina.index("</thead>")]
    for coluna in ("Vagas", "Com ocupante", "A ocupar"):
        assert f">{coluna}</th>" in cabecalho


def test_sem_apuracao_a_tela_diz_que_nao_apurou_e_nao_mostra_zero(client, seletor_ligado, cenario):
    """**`UX-032a`**: a ausência é dita com palavras, e não desenhada como zero.

    O que aparece é a quantidade **publicada** — fato do Edital — e a ação de emitir. As três
    quantidades de apuração não são desenhadas de forma alguma: nem como `0`, nem como traço que
    pareça número.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert '<span class="sem-definicao">Sem definição</span>' in pagina
    # As vagas do Edital, que são fato dele; e nenhum número nas colunas que só o registro preenche.
    numeros = re.findall(
        r'data-coluna="(Vagas|Com ocupante|A ocupar)">(?:<strong>(\d+)</strong>)?', pagina
    )
    assert {coluna for coluna, numero in numeros if numero} == {"Vagas"}
    assert '<ul class="resumo"' not in pagina, "sem definição não há resumo de ocupantes"


def test_sem_quadro_publicado_a_tela_o_diz_e_nao_mostra_zero(
    client,
    seletor_ligado,
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    """**`UX-032`**: mostrar `0` aqui afirmaria que o Edital publicou nenhuma vaga."""
    from tests.fixtures.corte import montar_cenario_do_corte
    from tests.fixtures.legado import antes_do_quadro

    # **Publicado antes de o quadro existir** (027). Desde que a linha geral é materializada na
    # gravação, a composição não produz mais Edital sem quadro: esse estado só existe onde sempre
    # existiu, no acervo — e é dele que este guarda precisa para continuar guardando.
    edital, _, _ = montar_cenario_do_corte(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="ocupacao-016-tela",
        publicar=antes_do_quadro,
    )
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "Este Edital não publicou vagas para esta classificação." in pagina
    assert not re.search(r"<strong>\d+</strong>", pagina.split('class="cada-lista"')[0])


def test_abrir_a_tela_nao_apura(client, seletor_ligado, cenario):
    """**Ler não ocupa** (`FR-261`), como ler não corta. É o defeito que nasce no GET."""
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    for _ in range(3):
        assert abrir(client, edital).status_code == 200

    assert ApuracaoDeOcupacao.objects.count() == 0


def test_a_tela_lista_um_bloco_por_recorte(client, seletor_ligado, cenario, gestor):
    """Um marco com cota tem dois recortes, e listá-los juntos evita esquecer um (`SC-078`).

    **O rótulo do recorte sem lista diz o que ele é.** A `021` pagou o preço de não dizer: num
    Edital que declara uma Modalidade chamada "Ampla concorrência", a tela mostrava dois blocos
    homônimos, e quem conduz o certame não sabia em qual agir.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert '<a href="#lista-1">Ampla concorrência</a>' in pagina
    assert '<a href="#lista-2">Pretos, pardos e indígenas (PPI)</a>' in pagina


def test_a_emissao_pela_tela_grava_e_volta_para_a_leitura(client, seletor_ligado, cenario, gestor):
    """POST-redirect-GET, como o corte: a emissão não deixa a tela num estado de formulário."""
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    resposta = client.post(
        reverse("interface:emitir-apuracao", args=[edital.id, MARCO]),
        {"lista": "", "chave": "tela-016-apurar"},
    )

    assert resposta.status_code == 302
    assert ApuracaoDeOcupacao.objects.count() == 1
    apuracao = ApuracaoDeOcupacao.objects.get()
    assert apuracao.perfil_id == PROFILE_ID or str(apuracao.perfil_id) == PROFILE_ID


def test_no_celular_a_tabela_vira_cartao_e_continua_anunciada(
    client, seletor_ligado, cenario, gestor
):
    """A 375 px nada rola na horizontal (UX-6701): cada linha vira um cartão, e o nome da coluna
    vai antes do número. Os papéis ficam ditos, porque a folha troca o desenho da tabela."""
    edital, _, _ = cenario
    apurar(edital, gestor)
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    tabela = pagina[pagina.index("<table") : pagina.index("</table>")]
    assert 'role="table"' in tabela and 'role="rowheader"' in tabela
    for celula in re.findall(r"<td[^>]*>", tabela):
        assert 'role="cell"' in celula
        assert "data-coluna=" in celula or 'class="por-que"' in celula


@pytest.fixture
def com_continuacao(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """O Edital que admite continuação (agora em `tests/fixtures/ocupacao_da_tela.py`)."""
    return ocupacao_da_tela.com_continuacao(gestor, api_client, manager_headers, process_payload)


def test_a_acao_da_faixa_seguinte_aparece_so_onde_ha_deficit(
    client, seletor_ligado, com_continuacao, gestor
):
    """Sem apuração não há déficit, e sem déficit a ação não é oferecida (`FR-256`).

    Oferecer o botão e recusar no clique seria descobrir a recusa com o cronograma correndo — a
    tela mostra o que ela consegue conferir enquanto a pessoa lê.
    """
    edital, _, _ = com_continuacao
    identificar(client, "carlos", ["gestor"])

    antes = abrir(client, edital).content.decode()
    assert "Pedir mais pessoas da lista para estas vagas" not in antes

    apurar(edital, gestor)
    depois = abrir(client, edital).content.decode()

    assert "Pedir mais pessoas da lista para estas vagas" in depois
    assert "3 vagas a ocupar. Quem já avançava continua avançando" in depois


def test_as_tres_rotas_da_ocupacao_sao_distintas():
    """Ler, apurar e causar a faixa são três coisas, e cada uma tem a sua rota."""
    edital = "00000000-0000-4000-8000-000000000001"
    marco = "00000000-0000-4000-8000-000000000002"

    rotas = {
        reverse("interface:ocupacao", args=[edital, marco]),
        reverse("interface:emitir-apuracao", args=[edital, marco]),
        reverse("interface:causar-faixa", args=[edital, marco]),
    }

    assert len(rotas) == 3


def test_a_tela_nomeia_a_reversao_e_explica_a_divergencia(
    client,
    seletor_ligado,
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    """**`UX-033`**: o movimento aparece nomeado, com origem, destino e quantidade.

    **Há uma espécie só na tela, e a ausência da segunda é deliberada.** A concorrência
    concomitante não move quantidade nenhuma — ela aparece como ocupação menor na lista reservada,
    e não como movimento, porque nada se moveu. Desenhá-la como movimento foi o defeito que a
    revisão da US4 derrubou.

    O certame é de **sorteio**, porque é o único em que a reversão é alcançável.
    """
    from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
    from processo_seletivo.ocupacao.domain import nomes
    from tests.fixtures.edital import PROFILE_ID as PERFIL
    from tests.fixtures.ocupacao_sorteada import LISTA_PPI, certame_sorteado_com_quadro
    from tests.fixtures.sorteio import MARCO as MARCO_SORT
    from tests.integration.ocupacao.test_concomitancia import emitir_cortes

    certame = certame_sorteado_com_quadro(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="tela-mov-016",
        com_corte=True,
        quantos=4,
        geral=4,
        reversao=nomes.REVERSAO_POR_SALDO,
    )
    # O único cotista ocupa pela ampla, e a vaga reservada fica sem ninguém que a dispute (265).
    emitir_cortes(certame, gestor)
    emitir_apuracao(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PERFIL,
        marco_id=MARCO_SORT,
        lista_id=LISTA_PPI,
        idempotency_key="tela-mov-016-ppi",
        correlation_id="teste-ocupacao-016",
    )
    emitir_apuracao(
        actor=gestor,
        processo_id=certame["processo"].id,
        edital_id=certame["edital"].id,
        perfil_id=PERFIL,
        marco_id=MARCO_SORT,
        idempotency_key="tela-mov-016-ampla",
        correlation_id="teste-ocupacao-016",
    )
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:ocupacao", args=[certame["edital"].id, MARCO_SORT])
    ).content.decode()

    assert "Reversão de cota" in pagina
    assert "da lista reservada para a ampla concorrência" in pagina
    # E a divergência entre publicada e efetiva é explicada, em vez de o número mudar calado.
    assert "menos 1 passada à ampla concorrência" in pagina


def test_o_historico_do_recorte_e_alcancavel_e_lista_as_apuracoes(
    client, seletor_ligado, cenario, gestor
):
    """**`T058`**: a série de um recorte, lida como ela foi emitida.

    A tela existe porque correção é sucessão: a apuração anterior continua dizendo o que apurou, e
    quem audita precisa ver as duas. A rota pende do marco e o recorte vem em `?lista=`, como a da
    leitura — o que se lista é a série de um recorte.
    """
    edital, _, _ = cenario
    apurar(edital, gestor)
    apurar(edital, gestor, chave="hist-016-2", motivo="Reanálise documental")
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:ocupacao-historico", args=[edital.id, MARCO])
    ).content.decode()

    assert "Apuração 1 de 2" in pagina
    assert "Apuração 2 de 2" in pagina
    assert "sucedida" in pagina and "vigente" in pagina
    assert "Reanálise documental" in pagina
    # A proveniência de cada uma: versão lida, linha do quadro, ordem e corte.
    assert "Versão do conteúdo lida" in pagina
    assert "Linha do quadro" in pagina
    # **Pela data, e o UUID só no `title`** (problema novo N-05 da reavaliação de 12/11/2026).
    from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao

    apuracao = ApuracaoDeOcupacao.objects.filter(edital=edital).latest("emitida_em")
    assert "a que vigorava desde" in pagina
    assert "emitida em" in pagina
    for identificador in (apuracao.versao_id, apuracao.ato_id):
        assert f'title="{identificador}"' in pagina
        assert f">{identificador}<" not in pagina


def test_o_historico_de_recorte_sem_apuracao_diz_que_nada_foi_afirmado(
    client, seletor_ligado, cenario
):
    """Sem apuração não há histórico — e a tela **não** inventa linha vazia."""
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:ocupacao-historico", args=[edital.id, MARCO])
    ).content.decode()

    assert "ainda não tem apuração emitida" in pagina
    assert "nenhum número foi afirmado" in pagina


def test_o_link_do_historico_so_aparece_onde_ha_apuracao(client, seletor_ligado, cenario, gestor):
    """Oferecer o histórico de um recorte sem apuração levaria a uma tela que diz "não há nada"."""
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    antes = abrir(client, edital).content.decode()
    assert "Ver o registro e o histórico desta lista" not in antes

    apurar(edital, gestor)
    depois = abrir(client, edital).content.decode()

    assert "Ver o registro e o histórico desta lista" in depois


def test_a_convocacao_do_recorte_so_e_oferecida_onde_ha_apuracao(
    client, seletor_ligado, cenario, gestor
):
    """RC-137: quem termina de apurar vai à convocação daquele recorte sem voltar ao Edital.

    Só onde há apuração, pela razão do histórico acima: sem ela a convocação recusa. E o destino é
    a convocação **do recorte**, e não a do marco — a ampla sem `lista`, e a reservada com ela.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    antes = abrir(client, edital).content.decode()
    assert "Abrir a convocação desta lista" not in antes

    apurar(edital, gestor)
    depois = abrir(client, edital).content.decode()

    destino = reverse("interface:convocacao", args=[edital.id, MARCO])
    assert f'<a href="{destino}">Abrir a convocação desta lista</a>' in depois
    # A mesma porta: quem vê a ocupação abre a convocação, e o link não leva a uma negativa.
    assert client.get(destino).status_code == 200


def test_o_historico_sobrevive_a_retificacao_que_remove_o_marco(
    client, seletor_ligado, cenario, gestor, api_client
):
    """**`T058` em letras, e a primeira versão desta tela a contrariava.**

    A tarefa pedia o histórico acessível depois de o marco sair da norma, e o precedente é o
    `corte-historico`. Minha primeira view resolvia o Perfil por `_perfil_do_marco`, que lê a versão
    **vigente** e levanta 404 quando o marco não está nela — de modo que uma Retificação que
    removesse o marco faria desaparecer justamente o histórico antigo, o que mais importa.

    As apurações guardam Perfil e marco como **identidades publicadas**. É por elas que a série é
    encontrada, e é isso que este teste prende.
    """
    from tests.fixtures.edital import PROFILE_ID as PERFIL
    from tests.fixtures.publicacao import retify

    edital, _, _ = cenario
    apurar(edital, gestor)
    identificar(client, "carlos", ["gestor"])
    url = reverse("interface:ocupacao-historico", args=[edital.id, MARCO])
    assert "Apuração 1 de 1" in client.get(url).content.decode()

    retify(
        api_client,
        edital,
        [
            {
                "targetPath": f"/profiles/id={PERFIL}/classificationMilestones/id={MARCO}",
                "operation": "REMOVE",
            }
        ],
        suffix="remove-marco-016",
    )

    # **A prova de que o teste não é vácuo**: o marco saiu da versão vigente, e a tela da ocupação
    # — que resolve o marco no snapshot, e deve — passa a dar 404. O histórico, não.
    assert client.get(reverse("interface:ocupacao", args=[edital.id, MARCO])).status_code == 404

    resposta = client.get(url)

    assert resposta.status_code == 200, "o histórico do marco removido continua acessível"
    assert "Apuração 1 de 1" in resposta.content.decode()


def test_as_duas_acoes_da_tela_confirmam_coisas_diferentes(
    client,
    seletor_ligado,
    db,
    gestor,
    api_client,
    manager_headers,
    process_payload,
    raiz_de_arquivos,
):
    """**O aviso diz qual ato aconteceu, e não só que algo deu certo.**

    As duas ações voltam para esta tela, e um aviso único dizia "Apuração emitida" depois de causar
    a faixa seguinte: frase falsa — apuração nenhuma foi emitida ali —, e quem acabara de pedir a
    faixa ficava sem confirmação de que ela saiu, diante de uma ação que não se desfaz. Encontrado
    no percurso conduzido, onde a única pista de que a faixa existia era a tela do corte dizer
    "2 faixas".
    """
    from tests.fixtures.corte import regra
    from tests.fixtures.ocupacao import montar_cenario_da_ocupacao

    # **Um Edital que admite continuação**, senão a segunda ação é recusada pela `014` e o teste
    # mediria a recusa em vez da confirmação.
    edital, _, _ = montar_cenario_da_ocupacao(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="tela-016-duas",
        geral=3,
        cut=regra(continuation="ALLOWED"),
    )
    identificar(client, "carlos", ["gestor"])
    apurar(edital, gestor, chave="tela-016-duas-primeira")

    depois_de_apurar = client.post(
        reverse("interface:emitir-apuracao", args=[edital.id, MARCO]),
        {"lista": "", "chave": "tela-016-duas-acoes", "motivo": "Reanálise documental"},
        follow=True,
    ).content.decode()

    assert "Definido quem ocupa cada vaga" in depois_de_apurar
    assert "Mais pessoas da lista foram alcançadas" not in depois_de_apurar

    depois_da_faixa = client.post(
        reverse("interface:causar-faixa", args=[edital.id, MARCO]),
        {"lista": "", "chave": "tela-016-faixa"},
        follow=True,
    ).content.decode()

    assert "Mais pessoas da lista foram alcançadas" in depois_da_faixa
    assert "Definido quem ocupa cada vaga" not in depois_da_faixa, (
        "nenhuma apuração foi emitida nesta ação"
    )


# --- A ação que sempre falha deixa de ser oferecida (032, FR-463, SC-163) ----------------------
#
# **A auditoria de 16/09/2026 encontrou três botões idênticos, e dois deles sempre falhavam.** Este
# bloco trata do primeiro: "Solicitar a próxima faixa" num marco que **não declara
# regra de corte**. Sem corte não há geração; sem geração não há faixa; e não há faixa seguinte a
# pedir. A ação existe na tela, o clique alcança o servidor, e a recusa chega quando o cronograma
# já está correndo.
#
# **A razão ocupa o lugar do botão — e não um `disabled`.** É o padrão que o produto adotou em três
# telas no PR #120, e que a auditoria registrou como padrão a preservar: o bloqueio anunciado antes
# da tentativa. Botão desabilitado não diz por quê.


@pytest.fixture
def sem_regra_de_corte(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    """O marco sem regra de corte (agora em `tests/fixtures/ocupacao_da_tela.py`)."""
    return ocupacao_da_tela.sem_regra_de_corte(gestor, api_client, manager_headers, process_payload)


def test_sem_regra_de_corte_a_faixa_seguinte_nao_e_oferecida(
    client, seletor_ligado, sem_regra_de_corte, gestor
):
    """`FR-463`: o déficit existe, e mesmo assim a ação não aparece — porque ela não executaria."""
    edital, _, _ = sem_regra_de_corte
    apurar(edital, gestor, chave="ocupacao-032-sem-corte-apurar")
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "A ocupar" in pagina, "a premissa: o recorte foi apurado e tem déficit"
    assert "Pedir mais pessoas da lista para estas vagas" not in pagina


def test_no_lugar_da_faixa_a_tela_diz_por_que_a_acao_nao_existe_ali(
    client, seletor_ligado, sem_regra_de_corte, gestor
):
    """`SC-163`: a ação some **e** a razão aparece. Sumir calado seria a metade do conserto."""
    edital, _, _ = sem_regra_de_corte
    apurar(edital, gestor, chave="ocupacao-032-sem-corte-razao")
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "O Edital não diz até quem pode ser chamado" in pagina, "a causa, e não o sintoma"
    assert "é ato de Retificação do Edital" in pagina


def test_com_regra_de_corte_e_continuacao_a_faixa_continua_sendo_oferecida(
    client, seletor_ligado, com_continuacao, gestor
):
    """A contraprova. Uma condição escrita larga demais apagaria o botão do caso normal."""
    edital, _, _ = com_continuacao
    apurar(edital, gestor, chave="ocupacao-032-com-corte")
    identificar(client, "carlos", ["gestor"])

    assert "Pedir mais pessoas da lista para estas vagas" in abrir(client, edital).content.decode()


def test_sem_continuacao_publicada_a_faixa_seguinte_da_lugar_a_razao(
    client, seletor_ligado, cenario, gestor
):
    """O Edital com regra de corte e sem continuação (o 14/2026): o comando recusaria a faixa
    seguinte (`continuacao_nao_publicada`), e a tela a oferecia — até na vaga da cota sem
    concorrente, onde ela era a única providência sugerida (achado 02 do estudo de 11/11/2026).
    A razão ocupa o lugar do botão, como na `FR-463`.
    """
    edital, _, _ = cenario
    apurar(edital, gestor, chave="ocupacao-sem-continuacao")
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "A ocupar" in pagina, "a premissa: o recorte foi apurado e tem déficit"
    assert "Pedir mais pessoas da lista para estas vagas" not in pagina
    assert "Edital não admite chamar mais pessoas da lista" in pagina


# --- A apuração volta a ser oferecida no recorte reservado (034, FR-502, SC-170) ---------------
#
# **A segunda das duas ações que sempre falhavam, e ela deixou de falhar.** A auditoria de
# 16/09/2026 encontrou, na tela de Ocupação de um Perfil com cotas, três botões "Apurar a ocupação
# deste recorte" idênticos: o da ampla funcionava, e os dois reservados recusavam. A `032` tirou os
# dois botões e pôs a razão no lugar deles — *"a apuração deste recorte acontece fora do
# sistema"* —, que era verdade enquanto um ato computado emitia uma lista só.
#
# A `034` fez a ordem por recorte existir. **A razão deixou de ser verdadeira, e saiu**: frase
# verdadeira que virou falsa é pior do que frase ausente, porque quem a lê acredita nela e vai
# apurar em planilha um recorte que o sistema apura.
#
# Os dois casos abaixo são os mesmos de antes, com o sentido invertido — e o terceiro, o da ampla,
# continua sendo a não-regressão que uma condição larga demais quebraria.


def test_recorte_reservado_com_ordem_emitida_oferece_apuracao_e_ela_conclui(
    client, seletor_ligado, cenario, gestor
):
    """`FR-502` e `SC-170`: a ação é oferecida onde executa — **e o teste a executa**.

    **Contar botões não basta, e esta é a lição que custou um defeito.** A primeira versão deste
    caso afirmava `count(...) == 2` e passava enquanto a tela oferecia, no recorte reservado **sem
    ordem emitida**, um botão que o comando recusava com `ordem_nao_vigente` — a ação que sempre
    falha que a `SC-170` proíbe, reintroduzida pela feature que existe para eliminá-la. A asserção
    era verdadeira e não provava nada, porque nunca clicava.

    Agora o caso emite a ordem do recorte, conta os botões **e pratica a apuração**: o desfecho é o
    que prova a promessa.
    """
    from tests.fixtures.recortes import emitir_recorte

    edital, _, _ = cenario
    emitir_recorte(edital, gestor, lista_id=MODALIDADE_PPI, chave="ocupacao-034-ordem-ppi")
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()
    assert "Pretos, pardos e indígenas" in pagina, "a premissa: o recorte reservado está na tela"
    assert pagina.count("Definir quem ocupa cada vaga desta lista") == 2, (
        "a ampla e a cota — as duas, porque as duas têm ordem emitida"
    )

    resposta = client.post(
        reverse("interface:emitir-apuracao", args=[edital.id, MARCO]),
        {"lista": MODALIDADE_PPI, "chave": "ocupacao-034-apura-ppi"},
    )

    assert resposta.status_code == 302
    depois = abrir(client, edital).content.decode()
    assert "Não foi possível definir quem ocupa cada vaga" not in depois, (
        "a ação oferecida concluiu"
    )
    assert ApuracaoDeOcupacao.objects.filter(edital=edital, lista_id=MODALIDADE_PPI).exists(), (
        "e o ato do recorte existe"
    )


def test_recorte_sem_ordem_nao_oferece_apuracao_e_diz_onde_emiti_la(
    client, seletor_ligado, cenario, gestor
):
    """`SC-170` pela outra metade: onde a ação não conclui, aparece a razão — e o caminho.

    O cenário da interface emite só a ordem da ampla. O recorte reservado, portanto, **não tem
    ordem vigente**, e apurar ali seria recusado. O botão não pode estar lá.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert pagina.count("Definir quem ocupa cada vaga desta lista") == 1, (
        "só a ampla, que tem ordem"
    )
    assert "Esta lista ainda não foi classificada" in pagina
    destino = reverse("interface:ordenacao", args=[edital.id, MARCO])
    assert f'href="{destino}?lista={MODALIDADE_PPI}"' in pagina, "o caminho para emiti-la"


def test_a_acao_oferecida_no_recorte_sem_ordem_seria_recusada(
    client, seletor_ligado, cenario, gestor
):
    """A contraprova que sustenta as duas anteriores: o comando **de fato** recusa.

    Sem ela, esconder o botão poderia estar escondendo uma ação que funcionava — e a tela estaria
    calando em vez de explicar. O que se afirma aqui é que a razão dita na tela é a razão real.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    client.post(
        reverse("interface:emitir-apuracao", args=[edital.id, MARCO]),
        {"lista": MODALIDADE_PPI, "chave": "ocupacao-034-recusa-ppi"},
    )

    assert "Não foi possível definir quem ocupa cada vaga" in abrir(client, edital).content.decode()
    assert not ApuracaoDeOcupacao.objects.filter(edital=edital, lista_id=MODALIDADE_PPI).exists()


def test_a_frase_do_fora_do_sistema_saiu_da_tela(client, seletor_ligado, cenario, gestor):
    """`FR-502`: ela deixou de ser verdade, e por isso não pode ficar.

    As duas metades importam. A frase sai **e** a ação aparece: retirar só a frase deixaria o
    recorte mudo, e oferecer só a ação deixaria a tela afirmando, ao lado do botão, que a apuração
    acontece fora do sistema.
    """
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])

    pagina = abrir(client, edital).content.decode()

    assert "fora do sistema" not in pagina
    assert "lista única" not in pagina
    assert "não recebe ordem própria" not in pagina


def test_o_recorte_da_ampla_continua_apuravel(client, seletor_ligado, cenario, gestor):
    """A contraprova, e a que uma condição larga demais quebraria: a ampla é o que o marco emite."""
    edital, _, _ = cenario
    identificar(client, "carlos", ["gestor"])
    apurar(edital, gestor, chave="ocupacao-032-ampla-apura")

    pagina = abrir(client, edital).content.decode()

    assert '<a href="#lista-1">Ampla concorrência</a>' in pagina
    assert "A ocupar" in pagina, "e ela foi definida, com os números"


def test_quem_le_e_nao_apura_sabe_a_quem_pedir(client, seletor_ligado, cenario):
    """`045`, `FR-740` — o teste 8 da proposta, na tela a que o `UX-065` leva a auditoria.

    A auditoria abre a ocupação para consultar, e encontrava só *"Ocupação ainda não apurada"* —
    sem botão, e sem dizer de quem é o ato. A gestão, que apura, recebe o botão e **não** a frase:
    "peça a alguém" a quem tem o formulário à frente é falso (037, `FR-544`).
    """
    edital, _, _ = cenario

    identificar(client, "aud", ["auditor"])
    da_auditoria = abrir(client, edital).content.decode()
    identificar(client, "carlos", ["gestor"])
    da_gestao = abrir(client, edital).content.decode()

    assert "Definir quem ocupa cada vaga deste marco depende" in da_auditoria
    assert "Peça a alguém com a permissão de gerir a comissão" in da_auditoria
    assert "Definir quem ocupa cada vaga deste marco depende" not in da_gestao
