"""As correções de interface que a auditoria exploratória de 13/09/2026 abriu.

Cada teste guarda um caminho que existia e não era alcançável, ou um estado que a tela conhecia e
não dizia. Não há regra de negócio nova aqui: o que muda é o que a interface oferece e o que ela
declara — e é exatamente por isso que os testes são de tela, e não de domínio.

O relatório está em `doc/auditoria-exploratoria-ux-2026-09-13.md`.
"""

import re

import pytest
from django.urls import reverse

from processo_seletivo.interface import views
from tests.fixtures.divulgacao import emitir, montar_ato_publicavel, publicar_o_ato
from tests.fixtures.publicacao import publish_original
from tests.interface.conftest import identificar


@pytest.fixture
def publicado(api_client, manager_headers, process_payload):
    return publish_original(api_client, manager_headers, process_payload)


@pytest.fixture
def rascunho(db, api_client, manager_headers):
    """Um Processo novo, com o primeiro Edital em elaboração — e só ele.

    Criado aqui, e não pela fixture `edital` do conftest: aquela devolve "o único Edital do banco",
    e o que este módulo precisa é de um Edital cujo estado o teste conheça.
    """
    from processo_seletivo.processos.models import Edital  # noqa: PLC0415

    resposta = api_client.post(
        "/api/v1/admin/processos",
        {
            "institutionalCode": "PS-HARDENING-2026",
            "title": "Processo do endurecimento",
            "firstEdital": {
                "number": "91",
                "year": 2026,
                "contactEmail": "selecao@exemplo.test",
                "title": "Edital 91/2026",
            },
        },
        format="json",
        # Chave própria: a do `manager_headers` é fixa, e reusá-la faz a segunda criação da mesma
        # sessão de testes voltar 409 em vez de criar.
        **{**manager_headers, "HTTP_IDEMPOTENCY_KEY": "hardening-pos-auditoria-0001"},
    )
    assert resposta.status_code in (200, 201), resposta.content
    return Edital.objects.get(number="91", year=2026)


# --- Roteamento da pendência -------------------------------------------------------------------
#
# `_destino` casava o **primeiro** segmento do caminho, e todo marco vive sob `/profiles/…`: a
# pendência do marco terminava em "Ir para Perfis de Vaga", que é a única etapa do assistente onde
# aquele conteúdo não se corrige.


PERFIL = "11111111-1111-1111-1111-111111111111"
MARCO = "22222222-2222-2222-2222-222222222222"
DENTRO_DO_MARCO = f"/profiles/id={PERFIL}/classificationMilestones/id={MARCO}"


def test_pendencia_do_marco_vai_para_a_classificacao():
    etapa, ancora, corrigivel = views._destino(
        f"{DENTRO_DO_MARCO}/operation", "milestone_sem_operacao"
    )

    assert etapa == "classificacao"
    assert ancora == "#titulo-classificacao"
    assert corrigivel


def test_peso_ausente_vai_para_as_etapas_e_nao_para_a_classificacao():
    """O campo a corrigir é o `weight` da Etapa, e ele não existe no cartão do marco."""
    etapa, ancora, _ = views._destino(f"{DENTRO_DO_MARCO}/stages", "milestone_stage_without_weight")

    assert (etapa, ancora) == ("etapas", "#etapas-titulo")


def test_pendencia_de_perfil_continua_nos_perfis():
    etapa, _, _ = views._destino(f"/profiles/id={PERFIL}/name", "x")
    assert etapa == "perfis"


def test_periodo_de_inscricoes_continua_vencendo_por_caminho_exato():
    """A chave exata `/schedule` vence a busca por segmento — era assim antes e continua sendo."""
    etapa, _, _ = views._destino("/schedule", "schedule_sem_periodo")
    assert etapa == "inscricao"


# --- Caminho normativo dito em português -------------------------------------------------------


def test_caminho_normativo_vira_entidade_e_campo():
    identificador = "1705f922-7fbe-4f03-abd4-d4df14cc3268"
    base = {"schedule": [{"id": identificador, "description": "Inscrições pelo portal"}]}

    onde, campo = views._onde_e_campo(base, f"/schedule/id={identificador}/endAt")

    assert "Evento do cronograma" in onde
    assert "Inscrições pelo portal" in onde
    assert campo == "Término"


def test_caminho_que_nao_resolve_nao_derruba_a_conferencia():
    """A tela onde o ato irreversível é assinado degrada para o nome da coleção."""
    onde, _ = views._onde_e_campo({}, "/profiles/id=nao-e-uuid/name")
    assert onde == "Perfil"


def test_instante_do_conteudo_sai_no_fuso_institucional():
    """Um término digitado como 10/10/2026 23:59 aparecia como 2026-10-11T02:59:00+00:00."""
    assert views._resumo_de_linha("2026-10-11T02:59:00+00:00") == "10/10/2026 23:59"


def test_texto_que_comeca_com_numero_nao_e_convertido():
    assert views._resumo_de_linha("2026 foi o ano da primeira turma") == (
        "2026 foi o ano da primeira turma"
    )


# --- Portas de entrada -------------------------------------------------------------------------


@pytest.mark.django_db
@pytest.mark.integration
def test_lista_abre_o_edital_pelo_numero_e_pelo_titulo(client, seletor_ligado, publicado):
    """Da página inicial, as únicas portas eram as ações — "Cancelar" entre elas.

    Desde a 129 a porta é o número, e só ele (FR-4318): o título só aparece quando difere do do
    Processo, e um segundo link para o mesmo destino seria uma parada de teclado a mais.
    """
    identificar(client, "bruno.homologador", ["homologador"])
    corpo = client.get(reverse("interface:lista")).content.decode()

    destino = reverse("interface:detalhe", args=[publicado.id])
    numero = f"{publicado.number}/{publicado.year}"
    assert f'<a class="codigo numero-do-edital" href="{destino}">{numero}</a>' in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_quem_julga_recurso_chega_a_tela_de_recursos(client, seletor_ligado, publicado):
    """A tela existia e nada apontava para ela: nem o Edital, nem o Processo, nem o cabeçalho."""
    identificar(client, "marta.julgadora", ["julgador"])
    corpo = client.get(reverse("interface:detalhe", args=[publicado.id])).content.decode()

    assert reverse("interface:recursos", args=[publicado.id]) in corpo
    assert "Recursos aguardando decisão" in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_quem_nao_julga_nao_recebe_o_caminho_dos_recursos(client, seletor_ligado, publicado):
    identificar(client, "bruno.homologador", ["homologador"])
    corpo = client.get(reverse("interface:detalhe", args=[publicado.id])).content.decode()

    assert reverse("interface:recursos", args=[publicado.id]) not in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_anexos_tem_a_navegacao_do_assistente(client, seletor_ligado, rascunho):
    """Era a única das nove etapas sem ‹ Voltar e Avançar ›: o avanço do assistente parava ali."""
    identificar(client, "ana.elaboradora", ["elaborador"])
    corpo = client.get(
        reverse("interface:compor-etapa", args=[rascunho.id, "anexos"])
    ).content.decode()

    assert reverse("interface:compor-etapa", args=[rascunho.id, "inscricao"]) in corpo
    assert reverse("interface:compor-etapa", args=[rascunho.id, "conteudo"]) in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_a_etapa_de_perfis_explica_as_quatro_decisoes_de_efeito_tardio(
    client, seletor_ligado, rascunho
):
    """Três `<select>` e uma caixa de número decidiam semanas depois, sem dica visível nenhuma.

    O controle é `<select>`, que não tem `placeholder` onde a versão visível pudesse morar — e por
    isso, em `.oculto`, a frase não chegava a quem enxerga. A explicação volta **na etapa**, e não
    no cartão: `test_medida_dos_campos` guarda que explicação que não muda de um Perfil para o
    outro não se imprime uma vez por Perfil.

    **Uma das quatro deixou de ser decisão de efeito tardio** (027). A caixa de número era o quadro,
    e a explicação dizia a diferença entre ela e "Vagas imediatas" — a mitigação possível enquanto
    os dois campos existiam lado a lado. Eles deixaram de existir lado a lado: sem lista reservada
    há um campo só, e a linha geral é a projeção dele. A entrada do glossário continua, porque a
    decisão continua existindo quando há repartição; o que mudou é o que ela ensina.

    A frase antiga mandaria quem lê procurar uma caixa que não está mais na tela, que é pior do que
    não explicar nada — e foi o percurso conduzido da `T039`, e não a suíte, que a encontrou: ela
    era coerente, estava no lugar certo, e só estava errada em relação ao mundo.
    """
    identificar(client, "ana.elaboradora", ["elaborador"])
    corpo = client.get(
        reverse("interface:compor-etapa", args=[rascunho.id, "perfis"])
    ).content.decode()

    assert "Quadro de vagas" in corpo
    assert "a quantidade da ampla concorrência" in corpo
    assert "o bloco do quadro aparece para repartir esse total" in corpo
    assert "A declarada não recebe linha própria no quadro" in corpo
    assert "Declarar a reversão exige quadro de vagas publicado" in corpo
    assert "o sistema recusa convocar" in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_processo_nomeia_quem_e_aguardado(client, seletor_ligado, rascunho):
    """Quem não elabora via só "Ativar" e "Cancelar", sem nada dizer que o certame espera alguém."""
    identificar(client, "gestor.unico", ["gestor"])
    corpo = client.get(
        reverse("interface:processo-detalhe", args=[rascunho.processo_id])
    ).content.decode()

    assert "Aguardando quem elabora" in corpo


@pytest.mark.django_db
@pytest.mark.integration
def test_ativar_processo_declara_que_a_publicacao_ja_ativa(client, seletor_ligado, rascunho):
    """O ato continua existindo; o que muda é ele deixar de parecer o passo que falta."""
    identificar(client, "gestor.unico", ["gestor"])
    corpo = client.get(
        reverse("interface:processo-detalhe", args=[rascunho.processo_id])
    ).content.decode()

    assert "Publicar o primeiro Edital deste Processo já o ativa" in corpo


# --- Emitir não é divulgar --------------------------------------------------------------------


def test_marco_sem_ato_nao_fala_de_divulgacao():
    """Sem ato emitido não há o que divulgar, e a tela não inventa um estado."""
    assert views._divulgacao_do_marco(None, None, None) == {"divulgacao": None}


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_marco_diz_pela_tela_que_a_divulgacao_ficou_para_tras(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """O estado que a auditoria encontrou depois de um recurso deferido: ato B, divulgação A.

    A tela dizia "Ordem emitida. O ato é imutável" e não mencionava publicação em lugar nenhum,
    enquanto a página do candidato seguia afirmando "Este é o resultado vigente" com a ordem
    anterior. Pela tela, e não pela função: era a renderização que não dizia.

    **Estado, e não ação**: a `017`, SC-002, mantém a publicação na tela do ato, e
    `test_publicar_resultado` guarda isso. O aviso aponta para lá, e não oferece o botão.
    """
    cenario = montar_ato_publicavel(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=61,
        codigo="0761",
        pontuacoes=("90.0000", "70.0000"),
        primeiro=901,
    )
    publicar_o_ato(cenario, chave="publicar-hardening-1")
    # O sucessor, como o julgamento de um recurso o provoca: o ato muda, a divulgação não.
    emitir(cenario, gestor, chave="emitir-hardening-2", motivo="Correção determinada em recurso.")

    identificar(client, "paula.publicadora", ["publicador", "gestor"])
    corpo = client.get(
        reverse("interface:ordenacao", args=[cenario["edital"].id, cenario["marco"]])
    ).content.decode()

    assert "O público ainda lê o resultado preliminar de" in corpo
    assert "de uma classificação anterior" in corpo
    # SC-002 continua valendo: o aviso não vira porta para publicar.
    assert "/publicar" not in corpo


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_marco_silencia_quando_a_divulgacao_corresponde_ao_ato(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """Nada a dizer quando o público lê o que o ato vigente diz — o aviso não é ruído de fundo."""
    cenario = montar_ato_publicavel(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=62,
        codigo="0762",
        pontuacoes=("90.0000", "70.0000"),
        primeiro=921,
    )
    publicar_o_ato(cenario, chave="publicar-hardening-3")

    identificar(client, "paula.publicadora", ["publicador", "gestor"])
    corpo = client.get(
        reverse("interface:ordenacao", args=[cenario["edital"].id, cenario["marco"]])
    ).content.decode()

    assert "O público ainda lê" not in corpo
    assert "ainda não foi divulgado" not in corpo


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_marco_diz_quando_o_ato_nunca_foi_divulgado(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    cenario = montar_ato_publicavel(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=63,
        codigo="0763",
        pontuacoes=("90.0000", "70.0000"),
        primeiro=941,
    )

    identificar(client, "paula.publicadora", ["publicador", "gestor"])
    corpo = client.get(
        reverse("interface:ordenacao", args=[cenario["edital"].id, cenario["marco"]])
    ).content.decode()

    assert "O resultado ainda não foi divulgado." in corpo
    assert "/publicar" not in corpo


# --- O caminho normativo dito em português, sem colisão de rótulo -------------------------------
#
# `name` existe em cinco listas de campos, `order` em três, `label` e `modalityId` em duas. Um
# dicionário achatado pelo último segmento fazia a última vencer, e a tela que confere o ato
# irreversível chamava a Denominação do Perfil de "Nome" e a Ordem de aplicação do critério de
# desempate de "Ordem". A chave é o par (coleção, campo).

PERFIL_ID = "11111111-1111-1111-1111-111111111111"
FILHO_ID = "22222222-2222-2222-2222-222222222222"

BASE_COMPLETA = {
    "title": "Edital 90/2026",
    "profiles": [
        {
            "id": PERFIL_ID,
            "code": "MON",
            "name": "Monitor de Laboratório",
            "classificationMilestones": [
                {
                    "id": FILHO_ID,
                    "code": "FINAL",
                    "name": "Classificação final",
                    "tiebreakers": [{"id": FILHO_ID, "order": 1}],
                }
            ],
            "vacancyTable": [{"id": FILHO_ID, "immediateVacancies": 2}],
            "competitionModalities": [{"id": FILHO_ID, "code": "PPP", "name": "Pessoas pretas"}],
            "declaredFacts": [{"id": FILHO_ID, "label": "Meses de experiência"}],
        }
    ],
    "stages": [{"id": FILHO_ID, "name": "Prova didática"}],
    "attachments": [{"id": FILHO_ID, "label": "ANEXO I", "order": 1}],
    "documentRequirements": [{"id": FILHO_ID, "name": "Diploma", "order": 1}],
}

DENTRO_DO_PERFIL = f"/profiles/id={PERFIL_ID}"


@pytest.mark.parametrize(
    ("caminho", "campo", "onde"),
    [
        (f"{DENTRO_DO_PERFIL}/name", "Denominação", "Perfil"),
        (f"/stages/id={FILHO_ID}/name", "Nome da Etapa", "Etapa de avaliação"),
        (
            f"{DENTRO_DO_PERFIL}/competitionModalities/id={FILHO_ID}/name",
            "Denominação",
            "Modalidade",
        ),
        (
            f"{DENTRO_DO_PERFIL}/classificationMilestones/id={FILHO_ID}/name",
            "Denominação do marco",
            "Marco classificatório",
        ),
        (f"/documentRequirements/id={FILHO_ID}/name", "Nome", "Documento exigido"),
        (
            f"{DENTRO_DO_PERFIL}/classificationMilestones/id={FILHO_ID}"
            f"/tiebreakers/id={FILHO_ID}/order",
            "Ordem de aplicação",
            "Critério de desempate",
        ),
        (f"/attachments/id={FILHO_ID}/order", "Ordem editorial", "Anexo"),
        (f"/documentRequirements/id={FILHO_ID}/order", "Ordem", "Documento exigido"),
        (
            f"{DENTRO_DO_PERFIL}/vacancyTable/id={FILHO_ID}/modalityId",
            "Lista de concorrência",
            "Linha do quadro de vagas",
        ),
        (
            f"/documentRequirements/id={FILHO_ID}/modalityId",
            "Exigido apenas da modalidade",
            "Documento exigido",
        ),
        (
            f"{DENTRO_DO_PERFIL}/declaredFacts/id={FILHO_ID}/label",
            "Rótulo exibido ao candidato",
            "Fato declarado",
        ),
        (f"/attachments/id={FILHO_ID}/label", "Rótulo", "Anexo"),
        (
            f"{DENTRO_DO_PERFIL}/classificationMilestones/id={FILHO_ID}/cutRule/targetCount",
            "Quantos progridem",
            "Marco classificatório",
        ),
        (
            f"{DENTRO_DO_PERFIL}/vacancyReversion/kind",
            "Gatilho da reversão de vaga reservada",
            "Perfil",
        ),
        ("/title", "Título do Edital", "Identificação do Edital"),
    ],
)
def test_cada_campo_recebe_o_rotulo_da_propria_colecao(caminho, campo, onde):
    encontrado_onde, encontrado_campo = views._onde_e_campo(BASE_COMPLETA, caminho)

    assert encontrado_campo == campo
    assert encontrado_onde.startswith(onde)


# --- O marco classificatório: vinte e nove controles numa tela ---------------------------------
#
# O cartão punha o método do sorteio e a regra de corte no mesmo nível dos pesos, e quem compõe um
# marco comum — que não sorteia nem corta — percorria dezesseis campos que não lhe dizem respeito
# para chegar aos sete que dizem. A organização passa a ser por como a ordem é produzida.


def marco_renderizado(**declarado):
    """O cartão do marco fora do assistente: o que se afirma aqui é do próprio template."""
    from django.template.loader import render_to_string

    return render_to_string(
        "interface/_marco.html",
        {
            "marco": {"id": "11111111-1111-1111-1111-111111111111", **declarado},
            "indice": "p0",
            "sub": 0,
            "etapas_classificatorias": [],
            "etapas_governaveis": [],
            "fatos_declarados": [],
        },
    )


def blocos(marcacao):
    """`{rótulo: aberto?}` de cada bloco que abre no cartão."""
    achados = re.findall(
        r'<details class="bloco-do-marco"( open)?(?: id="[^"]*")?>\s*<summary>\s*([^<]+?)\s*<',
        marcacao,
    )
    return {rotulo: bool(aberto) for aberto, rotulo in achados}


def test_o_marco_comum_nasce_com_os_blocos_fechados():
    """Quem não sorteia nem corta — a maioria — vê os campos que toda ordem exige.

    **Eram três blocos, e são dois** (030, FR-414). O do método do sorteio deixou de existir para
    quem não sorteia: fechá-lo era melhor do que espalhá-lo, e não perguntá-lo é melhor ainda —
    um bloco fechado ainda ocupa a tela, ainda pede leitura, e ainda é decisão adiada.

    **E são um, desde a `209`** (FR-11302). O recurso deixou de ser bloco que fecha: a pergunta é
    obrigatória, e campo obrigatório não mora onde pode estar escondido — era por nascer fechado,
    com "nada declarado" no resumo, que o marco calava sem que ninguém escolhesse calar.
    """
    marcacao = marco_renderizado()

    assert blocos(marcacao) == {"Regra de corte": False}
    assert "Cabe recurso contra o resultado deste marco?" in marcacao
    assert "nada declarado" not in marcacao


def test_o_bloco_do_sorteio_so_existe_para_quem_sorteia():
    """FR-414: os dez campos do método aparecem quando a resposta de entrada os pede."""
    assert "Sorteio próprio deste marco" not in blocos(marco_renderizado())
    assert "Sorteio próprio deste marco" in blocos(marco_renderizado(orderProduction="POR_SORTEIO"))


@pytest.mark.parametrize(
    ("declarado", "bloco"),
    [
        # **Sem `orderProduction`**, de propósito: é o marco de Edital publicado antes da `030`, e
        # a inferência de sempre continua valendo sobre ele — sorteia quem declara método.
        ({"drawAlgorithm": "IFES-SORTEIO-SHA256-v1"}, "Sorteio próprio deste marco"),
        (
            {"drawQualifyingStageId": "22222222-2222-2222-2222-222222222222"},
            "Sorteio próprio deste marco",
        ),
        ({"cutTargetKind": "FIXED", "cutTargetCount": 30}, "Regra de corte"),
        ({"cutContinuation": "ALLOWED"}, "Regra de corte"),
    ],
)
def test_o_bloco_declarado_abre_sozinho(declarado, bloco):
    """Bloco fechado sobre conteúdo declarado é armadilha: quem reabre o Edital não veria o corte.

    O recurso saiu desta lista com a `209`: a pergunta fica sempre à vista, e a resposta dada volta
    marcada (`tests/interface/test_janela_no_assistente.py`).
    """
    assert blocos(marco_renderizado(**declarado))[bloco] is True


@pytest.mark.parametrize(
    ("declarado", "dizeres"),
    [
        ({"orderProduction": "POR_SORTEIO"}, "não tem: usa o deste Edital"),
        ({"cutTargetKind": "FIXED", "cutTargetCount": 30}, "quantidade fixa de 30"),
        ({"cutTargetKind": "FROM_VACANCY_TABLE"}, "o que o quadro de vagas publicar"),
        ({"cutTieOutcome": "STRICT"}, "começada, e sem dizer quantos progridem"),
    ],
)
def test_o_bloco_fechado_diz_o_que_ha_dentro(declarado, dizeres):
    """É o que separa divulgação progressiva de esconder: o resumo responde sem pedir o clique."""
    assert dizeres in marco_renderizado(**declarado)


def test_nenhum_campo_obrigatorio_mora_num_bloco_que_fecha():
    """`required` invisível é submissão que o navegador recusa sem conseguir mostrar o que falta.

    A mensagem é "An invalid form control is not focusable", no console, e a tela não se move: a
    pessoa clica em Salvar e nada acontece.
    """
    marcacao = marco_renderizado()
    dentro = re.findall(r"<details class=\"bloco-do-marco\".*?</details>", marcacao, re.S)

    assert dentro, "o cartão não tem bloco que fecha"
    for bloco in dentro:
        assert "required" not in bloco, bloco[:200]


def test_nenhuma_descricao_do_marco_divide_identificador_com_outra():
    """`ajuda-normalizacao-<i>-<s>` nomeava duas: a do sorteio e a dos pesos.

    Dois elementos com o mesmo `id` não quebram nada em execução — o leitor de tela simplesmente
    lê o primeiro nos dois campos, e quem chegava à combinação de pontuações ouvia a regra da
    semente do sorteio.
    """
    identificadores = re.findall(r' id="([^"]+)"', marco_renderizado())

    repetidos = {alvo for alvo in identificadores if identificadores.count(alvo) > 1}
    assert repetidos == set(), repetidos


def test_o_cartao_do_marco_nao_cita_edital_de_fora():
    """A microcópia invisível citava "o 77/2026 admite; o 14/2026 não".

    Dois Editais que este Edital não cita, que quem preenche não tem como consultar daqui, e num
    `span.oculto` que ninguém que enxerga jamais leu. O que as leituras ensinaram continua — na
    ajuda da lista, uma vez e para todo mundo.
    """
    marcacao = marco_renderizado()
    sem_prosa = re.sub(r"{%\s*comment\s*%}.*?{%\s*endcomment\s*%}", "", marcacao, flags=re.S)

    for citado in ("77/2026", "14/2026", "Editais de sorteio lidos"):
        assert citado not in sem_prosa, citado


@pytest.mark.django_db
@pytest.mark.integration
def test_a_ajuda_da_lista_recebeu_o_sorteio_e_o_corte(client, seletor_ligado, rascunho):
    """O conceito não some do produto: ele passa a viver onde a lista inteira o alcança.

    **Sobre a tela que já tem marco**, desde a `030`: o bloco não é apresentado enquanto não há
    item a que ele se refira (FR-426), e cobrá-lo num passo vazio cobraria o defeito que a feature
    veio fechar — ajuda sobre campos que ninguém tem à frente.
    """
    identificar(client, "ana.elaboradora", ["elaborador"])
    corpo = client.get(
        reverse("interface:fragmento-marco", args=[PERFIL]),
        {"edital": str(rascunho.id), "indice": "0"},
    ).content.decode()

    bloco = re.search(r'<details class="como-preencher">(.*?)</details>', corpo, re.S).group(1)
    assert ">Sorteio deste Edital</a></dt>" in bloco
    assert ">Regra de corte</a></dt>" in bloco
    assert "entram todas as inscrições enviadas do\n      <dfn>recorte</dfn>" in bloco
    assert "fecham a faixa no que o ato publicou" in bloco


@pytest.mark.django_db
@pytest.mark.integration
def test_a_recusa_nao_apaga_o_corte_declarado(client, seletor_ligado, rascunho):
    """A recusa existe para corrigir o que se errou, não para apagar o que se acertou.

    `_reexibir_marco` montava o marco digitado sem a janela recursal, sem o método do sorteio e
    sem a regra de corte. Quem declarava um corte, errava outro campo e recebia a recusa via os
    três sumirem da tela — e o salvamento seguinte gravava o Edital sem eles, em silêncio. É a
    mesma classe de perda que `_marco_persistido` já nomeia três vezes, num quarto caminho.
    """
    from processo_seletivo.editais.models.perfis import PerfilVaga

    identificar(client, "ana.elaboradora", ["elaborador"])
    perfil = PerfilVaga.objects.create(edital=rascunho, code="MON", name="Monitor")
    marco = "33333333-3333-3333-3333-333333333333"
    base = f"marco-{perfil.id}-0"

    resposta = client.post(
        reverse("interface:compor-etapa", args=[rascunho.id, "classificacao"]),
        {
            "perfil_id": str(perfil.id),
            f"{base}-id": marco,
            # Código vazio: é ele que provoca a recusa, e é o único que a pessoa errou.
            f"{base}-code": "",
            f"{base}-name": "Classificação final",
            f"{base}-scale": "2",
            f"{base}-mode": "MEIO_PARA_CIMA",
            f"{base}-operation": "SOMA_PONDERADA",
            f"{base}-normalization": "NENHUMA",
            f"{base}-appealDeclaration": "admite",
            f"{base}-appealDurationDays": "5",
            f"{base}-appealUnit": "DIAS_CORRIDOS",
            f"{base}-draw-algorithm": "IFES-SORTEIO-SHA256-v1",
            f"{base}-cutTargetKind": "FIXED",
            f"{base}-cutTargetCount": "30",
            f"{base}-cutTieOutcome": "STRICT",
        },
    )
    assert resposta.status_code in (200, 422), resposta.status_code
    corpo = resposta.content.decode()

    devolvido = next(
        item for item in resposta.context["perfis"] if str(item["id"]) == str(perfil.id)
    )["marcos"][0]
    assert devolvido["appealDeclaration"] == "admite"
    assert devolvido["appealDurationDays"] == 5
    assert devolvido["drawAlgorithm"] == "IFES-SORTEIO-SHA256-v1"
    assert devolvido["cutTargetKind"] == "FIXED"
    assert devolvido["cutTargetCount"] == 30

    # E os blocos voltam abertos: fechados, eles diriam "não declarado" sobre o que a pessoa
    # acabou de digitar — que é a armadilha que a divulgação progressiva tinha de não criar.
    #
    # O quarto é o do **Edital**, e não do marco: a `030` trouxe para esta etapa o método do
    # sorteio comum, com a mesma espécie de bloco e a mesma regra de abrir quando declarado. Este
    # Edital não o declara, e por isso ele está fechado — que é o que "não declarado" deve dizer.
    #
    # O recurso não é mais bloco que fecha (209, FR-11302): a resposta digitada volta marcada.
    assert blocos(corpo) == {
        "Sorteio próprio deste marco": True,
        "Regra de corte": True,
        "Sorteio deste Edital": False,
    }
    assert re.search(r'value="admite" data-resumo="cabe"\s+checked', corpo)


# --- A Revisão recusa o Edital que não vai funcionar (032, FR-457, FR-458, FR-461) -------------
#
# **A Revisão respondia `IMPEDE: []` sobre um Edital que não classificava ninguém** (`ACH-49`), e
# calava sobre o marco que classifica e não convoca (`ACH-46`). Os dois achados são da mesma
# família, e o que este bloco prende é o que a `FR-458` exige dos dois: **a entidade, o que falta e
# em que etapa se corrige** — e a etapa é `classificacao`, nunca `perfis`, que é a única tela do
# assistente onde o conteúdo do marco não se corrige.
#
# **E os dois juntos, não o primeiro.** É o caso de borda "mais de um achado no mesmo Edital", e a
# auditoria montou quatro Editais que disparam achados diferentes: a Revisão os apresenta todos.

PERFIL_MUDO = "aaaaaaaa-0000-4000-8000-00000003201a"
PERFIL_SEM_CONVOCACAO = "aaaaaaaa-0000-4000-8000-00000003202a"
MARCO_SEM_CORTE_032 = "aaaaaaaa-0000-4000-8000-00000003203a"
ETAPA_032 = "aaaaaaaa-0000-4000-8000-00000003204a"
EVENTO_032 = "aaaaaaaa-0000-4000-8000-00000003205a"
LINHA_MUDO = "aaaaaaaa-0000-4000-8000-00000003206a"
LINHA_SEM_CONVOCACAO = "aaaaaaaa-0000-4000-8000-00000003207a"


def _rascunho_inexecutavel_032():
    """Um Edital com as duas faltas de US1: um Perfil sem marco e um marco sem regra de corte."""
    return {
        "profiles": [
            {
                "id": PERFIL_MUDO,
                "code": "DOC-INFO",
                "name": "Professor de Informática",
                "immediateVacancies": 3,
                "reserveType": "NONE",
                "reserveLimit": None,
                "competitionModalities": [],
                "vacancyTable": [{"id": LINHA_MUDO, "modalityId": None, "immediateVacancies": 3}],
                "classificationMilestones": [],
            },
            {
                "id": PERFIL_SEM_CONVOCACAO,
                "code": "DOC-MAT",
                "name": "Professor de Matemática",
                "immediateVacancies": 2,
                "reserveType": "NONE",
                "reserveLimit": None,
                "competitionModalities": [],
                "vacancyTable": [
                    {"id": LINHA_SEM_CONVOCACAO, "modalityId": None, "immediateVacancies": 2}
                ],
                "classificationMilestones": [
                    {
                        "id": MARCO_SEM_CORTE_032,
                        "code": "CLASS-TUT",
                        "name": "Classificação final",
                        "orderProduction": "POR_PONTUACAO",
                        "stages": [ETAPA_032],
                        "operation": "SOMA_PONDERADA",
                        "normalization": "NENHUMA",
                        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                        "tiebreakers": [],
                    }
                ],
            },
        ],
        "stages": [
            {
                "id": ETAPA_032,
                "name": "Análise curricular",
                "order": 1,
                "weight": "1.0000",
                "eliminatory": False,
                "classificatory": True,
                "minimumScore": None,
                "scheduleEventId": None,
            }
        ],
        "schedule": [
            {
                "id": EVENTO_032,
                "type": "INSCRICAO",
                "description": "Inscrições",
                "startAt": "2026-09-01T09:00:00-03:00",
                "order": 1,
            }
        ],
    }


@pytest.fixture
def inexecutavel(rascunho, api_client):
    """O rascunho do endurecimento, gravado com as duas faltas — e **aceito**, como manda FR-459."""
    from tests.fixtures.edital import actor_headers

    resposta = api_client.put(
        f"/api/v1/admin/editais/{rascunho.id}/rascunho",
        _rascunho_inexecutavel_032(),
        format="json",
        **{
            **actor_headers("preparador", ["edital:elaborar"], key="hardening-032-inexecutavel-01"),
            "HTTP_IF_MATCH": '"1"',
        },
    )
    assert resposta.status_code == 200, resposta.content
    rascunho.refresh_from_db()
    return rascunho


def _revisao(client, edital):
    return client.get(
        reverse("interface:compor-etapa", args=[edital.id, "revisao"])
    ).content.decode()


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_revisao_mostra_as_duas_pendencias_e_nao_a_primeira(client, seletor_ligado, inexecutavel):
    """O caso de borda "mais de um achado no mesmo Edital", e `SC-157` para os dois de US1."""
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = _revisao(client, inexecutavel)

    assert "Nada pendente" not in corpo
    assert "Professor de Informática" in corpo, "o Perfil que não classifica ninguém"
    # **Desde a `046`, o Perfil, e não o marco** (`FR-752`, `FR-753`): o único marco dele não
    # corta, e a recusa nomeia o Perfil que não convoca ninguém — um relato só para uma causa.
    assert "DOC-MAT" in corpo, "e o Perfil que classifica e não convoca"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_as_duas_pendencias_levam_a_classificacao_e_nao_a_perfis(
    client, seletor_ligado, inexecutavel
):
    """`FR-458`: o caminho de volta é a etapa onde o conteúdo se corrige.

    O marco vive **dentro** do Perfil, e a busca por coleção mandava toda pendência de marco para
    `perfis` — a única tela do assistente onde o conteúdo do marco não se corrige. Os dois achados
    novos endereçam `classificationMilestones`, e é o `_destino` existente que os roteia; nenhuma
    entrada nova em `DESTINO_POR_CODIGO` é criada, e este teste é o que prova que nenhuma faz falta.
    """
    from processo_seletivo.editais.domain.validation import validate_for_publication
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    conteudo = edital_snapshot(inexecutavel)
    achados = {
        item.code: item
        for item in validate_for_publication(conteudo)
        if item.code in ("profile_without_milestone", "profile_without_cut_rule")
    }
    # O marco sem corte é o único do Perfil: desde a `046` é a recusa do Perfil (`FR-752`), e não
    # mais o aviso por marco, que não se soma a ela (`FR-753`).
    assert set(achados) == {"profile_without_milestone", "profile_without_cut_rule"}

    for codigo, achado in achados.items():
        etapa, ancora, corrigivel = views._destino(achado.path, codigo)
        assert (etapa, ancora, corrigivel) == ("classificacao", "#titulo-classificacao", True), (
            codigo
        )

    identificar(client, "ana.elaboradora", ["elaborador"])
    destino = reverse("interface:compor-etapa", args=[inexecutavel.id, "classificacao"])
    assert _revisao(client, inexecutavel).count(f'href="{destino}#titulo-classificacao"') >= 2


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_submissao_e_recusada_com_a_mesma_frase_da_revisao(client, seletor_ligado, inexecutavel):
    """`FR-457`, cenário 2: a recusa da submissão repete o que a Revisão já tinha dito.

    Duas frases para o mesmo defeito fariam quem lê a segunda achar que encontrou outro problema.
    A confirmação do ato é o último momento em que corrigir ainda é barato — depois dela o Edital
    é ato imutável, e a saída passa a ser Retificar.
    """
    from processo_seletivo.processos.models import Edital

    identificar(client, "ana.elaboradora", ["elaborador"])
    da_revisao = _revisao(client, inexecutavel)
    assert "sem marco ninguém é classificado por ele" in da_revisao

    confirmacao = client.get(
        reverse("interface:ato", args=[inexecutavel.id, "submeter"])
    ).content.decode()
    assert "sem marco ninguém é classificado por ele" in confirmacao, "a mesma frase, e não outra"

    client.post(reverse("interface:ato", args=[inexecutavel.id, "submeter"]), {})

    assert Edital.objects.get(pk=inexecutavel.pk).status == Edital.Status.EM_ELABORACAO, (
        "o Edital que não classifica ninguém não atravessa a submissão"
    )


# --- Os achados da família, no mesmo Edital (032, SC-159, SC-157; 034, FR-501) -----------------
#
# **Mora aqui, e não dentro de uma história.** Ele só existe depois das três — pô-lo em US1 criaria
# dependência entre histórias que deveriam ser entregáveis isoladas.
#
# O que ele fecha é `SC-159`: **100% dos achados novos citam a etapa do assistente em que a
# correção é feita**. Três deles endereçam o marco e caem na Classificação; o quarto endereça o
# quadro e cai nos Perfis de Vaga. Nenhum precisa de entrada nova em `DESTINO_POR_CODIGO`, e é este
# teste que prova que nenhuma faz falta.

PERFIL_DA_RESERVA = "aaaaaaaa-0000-4000-8000-00000003208a"
PERFIL_DO_SORTEIO = "aaaaaaaa-0000-4000-8000-00000003209a"
MARCO_DA_RESERVA = "aaaaaaaa-0000-4000-8000-0000000320aa"
MARCO_DO_SORTEIO = "aaaaaaaa-0000-4000-8000-0000000320ba"
PCD_032 = "aaaaaaaa-0000-4000-8000-0000000320ca"
LINHA_GERAL_DA_RESERVA = "aaaaaaaa-0000-4000-8000-0000000320da"
LINHA_PCD_DA_RESERVA = "aaaaaaaa-0000-4000-8000-0000000320ea"
LINHA_DO_SORTEIO = "aaaaaaaa-0000-4000-8000-0000000320fa"

#: Cada achado da família, com a etapa em que a correção é feita e o que a mensagem precisa nomear.
#: Literal, e não derivado: uma lista lida do próprio módulo passaria a ignorar o achado que
#: deixasse de ser emitido, que é exatamente o que `SC-159` existe para acusar.
#:
#: **Eram quatro, e são três** (034, `FR-501`). `reserved_row_without_ordering` avisava que a
#: reserva não tinha via de apuração, e a `034` construiu a via: o marco computado passou a emitir
#: uma ordem por recorte, e não sobrou caso que o aviso pudesse nomear. Ele foi **aposentado**, e
#: não estreitado — retirar a entrada daqui é o que faz esta lista literal continuar sendo o guarda
#: que ela é, em vez de exigir para sempre um achado que ninguém mais produz.
#:
#: *A remoção alcança quatro casos deste arquivo, e não um.* A contagem de `research.md` `R-5`
#: previa só `test_os_dois_avisos_da_familia_nao_impedem_a_publicacao`, porque contou por linha e
#: não pelo dicionário — os outros três leem `A_FAMILIA` e mudam com ela.
A_FAMILIA = {
    "profile_without_milestone": ("classificacao", "SEM-MARCO"),
    # O corte em branco do único marco do Perfil: era aviso por marco, e desde a `046` é recusa do
    # Perfil, que nomeia o Perfil (`FR-752`, `D-002`). O aviso por marco continua existindo para o
    # marco sem corte num Perfil que corta — e aqui não há um.
    "profile_without_cut_rule": ("classificacao", "COM-COTA"),
    "drawn_milestone_without_method": ("classificacao", "SORT-X"),
}


def _rascunho_dos_tres_achados():
    """Os Editais da auditoria, condensados num só.

    **Três Perfis, e cada um carrega um defeito diferente** — o que não classifica ninguém, o que
    classifica e não convoca e reparte cotas que ninguém apura, e o que sorteia sem dizer como. A
    Revisão precisa apresentá-los todos, e não o primeiro.

    **O Perfil `COM-COTA` continua aqui depois da `034`**, e não é resíduo: ele carrega também o
    marco sem regra de corte, que é um dos achados que restaram. Retirá-lo tiraria da Revisão o
    caso de um Perfil com dois defeitos ao mesmo tempo.
    """
    return {
        "profiles": [
            {
                "id": PERFIL_MUDO,
                "code": "SEM-MARCO",
                "name": "Professor de Informática",
                "immediateVacancies": 3,
                "reserveType": "NONE",
                "reserveLimit": None,
                "competitionModalities": [],
                "vacancyTable": [{"id": LINHA_MUDO, "modalityId": None, "immediateVacancies": 3}],
                "classificationMilestones": [],
            },
            {
                "id": PERFIL_DA_RESERVA,
                "code": "COM-COTA",
                "name": "Professor de Matemática",
                "immediateVacancies": 3,
                "reserveType": "NONE",
                "reserveLimit": None,
                "competitionModalities": [
                    {"id": PCD_032, "code": "PCD", "name": "Pessoas com deficiência"}
                ],
                "vacancyTable": [
                    {
                        "id": LINHA_GERAL_DA_RESERVA,
                        "modalityId": None,
                        "immediateVacancies": 2,
                    },
                    {
                        "id": LINHA_PCD_DA_RESERVA,
                        "modalityId": PCD_032,
                        "immediateVacancies": 1,
                    },
                ],
                # Ordena pela pontuação e **não declara corte**: os dois achados de uma vez, e é a
                # forma dos três Editais da amostra real que a spec nomeia.
                "classificationMilestones": [
                    {
                        "id": MARCO_DA_RESERVA,
                        "code": "CLASS-TUT",
                        "name": "Classificação final",
                        "orderProduction": "POR_PONTUACAO",
                        "stages": [ETAPA_032],
                        "operation": "SOMA_PONDERADA",
                        "normalization": "NENHUMA",
                        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                        "tiebreakers": [],
                    }
                ],
            },
            {
                "id": PERFIL_DO_SORTEIO,
                "code": "SORTEIA",
                "name": "Técnico de Laboratório",
                "immediateVacancies": 1,
                "reserveType": "NONE",
                "reserveLimit": None,
                "competitionModalities": [],
                "vacancyTable": [
                    {"id": LINHA_DO_SORTEIO, "modalityId": None, "immediateVacancies": 1}
                ],
                "classificationMilestones": [
                    {
                        "id": MARCO_DO_SORTEIO,
                        "code": "SORT-X",
                        "name": "Sorteio público",
                        "orderProduction": "POR_SORTEIO",
                        "stages": [],
                        "operation": "SOMA_PONDERADA",
                        "normalization": "NENHUMA",
                        "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                        "tiebreakers": [],
                        "cutRule": {
                            "targetKind": "FIXED",
                            "targetCount": 1,
                            "surplusCount": 0,
                            "tieOutcome": "STRICT",
                            "governedStage": "NONE",
                            "continuation": "NONE",
                        },
                    }
                ],
            },
        ],
        "stages": [
            {
                "id": ETAPA_032,
                "name": "Análise curricular",
                "order": 1,
                "weight": "1.0000",
                "eliminatory": False,
                "classificatory": True,
                "minimumScore": None,
                "scheduleEventId": None,
            }
        ],
        "schedule": [
            {
                "id": EVENTO_032,
                "type": "INSCRICAO",
                "description": "Inscrições",
                "startAt": "2026-09-01T09:00:00-03:00",
                "order": 1,
            }
        ],
    }


@pytest.fixture
def com_os_tres_achados(rascunho, api_client):
    from tests.fixtures.edital import actor_headers

    resposta = api_client.put(
        f"/api/v1/admin/editais/{rascunho.id}/rascunho",
        _rascunho_dos_tres_achados(),
        format="json",
        **{
            **actor_headers("preparador", ["edital:elaborar"], key="hardening-032-quatro-0001"),
            "HTTP_IF_MATCH": '"1"',
        },
    )
    assert resposta.status_code == 200, resposta.content
    rascunho.refresh_from_db()
    return rascunho


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_familia_inteira_dispara_no_mesmo_edital(com_os_tres_achados):
    """A premissa de `SC-159`: sem todos eles emitidos, o roteamento não prova nada.

    A igualdade com `A_FAMILIA` é o que faz este caso acusar tanto o achado que deixa de ser
    emitido quanto o que passa a ser — e foi ela que acusou a aposentadoria da `034`, em vez de
    deixá-la passar como silêncio.
    """
    from processo_seletivo.editais.domain.validation import validate_for_publication
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    emitidos = {
        item.code
        for item in validate_for_publication(edital_snapshot(com_os_tres_achados))
        if item.code in A_FAMILIA
    }

    assert emitidos == set(A_FAMILIA)


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_cada_achado_da_familia_leva_a_etapa_em_que_a_correcao_e_feita(com_os_tres_achados):
    """`SC-159`: 100% dos achados novos citam a etapa do assistente em que se corrige.

    Três caem na Classificação — que é a única tela onde o conteúdo do marco se edita — e o do
    quadro cai nos Perfis de Vaga. Nenhum precisa de exceção por código: o `path` **é** o endereço,
    e o `_destino` existente o lê de trás para frente.
    """
    from processo_seletivo.editais.domain.validation import validate_for_publication
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    achados = {
        item.code: item
        for item in validate_for_publication(edital_snapshot(com_os_tres_achados))
        if item.code in A_FAMILIA
    }

    for codigo, (etapa_esperada, entidade) in A_FAMILIA.items():
        achado = achados[codigo]
        etapa, _, corrigivel = views._destino(achado.path, codigo)
        assert (etapa, corrigivel) == (etapa_esperada, True), codigo
        assert entidade in achado.message, f"{codigo} precisa nomear a entidade de que fala"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_revisao_apresenta_os_tres_e_nao_o_primeiro(client, seletor_ligado, com_os_tres_achados):
    """O caso de borda "mais de um achado no mesmo Edital", com a família inteira.

    *Este caso não falhou quando a `034` aposentou o quarto achado, e o silêncio é o ponto:*
    `COM-COTA` continuava aparecendo no corpo por causa de **outro** achado do mesmo Perfil. A
    asserção passou a valer por acidente, e por isso o nome foi corrigido junto — um teste que diz
    "os quatro" e confere três é um teste que ninguém relê.
    """
    identificar(client, "ana.elaboradora", ["elaborador"])

    corpo = _revisao(client, com_os_tres_achados)

    assert "Nada pendente" not in corpo
    for _, entidade in A_FAMILIA.values():
        assert entidade in corpo, entidade
    para_classificacao = reverse(
        "interface:compor-etapa", args=[com_os_tres_achados.id, "classificacao"]
    )
    para_perfis = reverse("interface:compor-etapa", args=[com_os_tres_achados.id, "perfis"])
    assert corpo.count(f'href="{para_classificacao}#titulo-classificacao"') >= 3
    assert f'href="{para_perfis}' in corpo


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_o_corte_em_branco_passou_a_impedir_pelo_perfil(com_os_tres_achados):
    """O aviso que restava na família virou recusa do Perfil (046, `FR-752`, `D-002`).

    **Eram dois avisos, depois um, e agora nenhum neste Edital.** A `034` aposentou o da reserva
    sem via de apuração; a `046` levou o corte em branco para o Perfil. A razão que o mantinha como
    aviso — *"se virasse impedimento, Editais reais perderiam a parte da jornada que funciona para
    eles"* — continua valendo para o marco sem corte num Perfil que corta, e por isso o aviso
    continua existindo ali. Aqui o marco sem corte é o único do Perfil: ninguém dele é convocado, e
    é isso que a publicação passou a recusar.
    """
    from processo_seletivo.editais.domain.validation import (
        Severity,
        validate_for_publication,
    )
    from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot

    achados = {
        item.code: item.severity
        for item in validate_for_publication(edital_snapshot(com_os_tres_achados))
        if item.code in A_FAMILIA or item.code == "milestone_without_cut_rule"
    }

    assert achados["profile_without_cut_rule"] == Severity.BLOCKING_ERROR
    assert "milestone_without_cut_rule" not in achados, "um relato só para a mesma causa"
    assert "reserved_row_without_ordering" not in achados, (
        "aposentado pela `034`: a reserva em marco computado ganhou via de apuração"
    )
    assert achados["profile_without_milestone"] == Severity.BLOCKING_ERROR
    assert achados["drawn_milestone_without_method"] == Severity.BLOCKING_ERROR


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_a_acao_de_recursos_conta_so_as_pecas_que_aguardam_decisao(
    client, seletor_ligado, gestor, api_client, manager_headers, process_payload
):
    """`045`, `FR-734`: o número da ação é de trabalho, e não de histórico.

    Ele contava toda peça recebida — decididas inclusive —, e nenhum teste conferia o número: só a
    palavra. O caso percorre as quatro situações de uma peça, porque o filtro que conta é SQL
    escrito à parte da situação que a tela dos recursos mostra, e cada ramo dele pode sair sozinho:
    a recém-interposta e a admitida contam; a não admitida e a julgada, não. Conferir só o estado
    final deixava de fora justamente os dois ramos que a `045` acrescentou e corrigiu.
    """
    from processo_seletivo.recursos.models import DecisaoRecurso
    from processo_seletivo.resultados.models import ResultadoEtapa
    from tests.fixtures.recursos import admitir, decidir, interpor
    from tests.fixtures.recursos_us4 import cenario_julgavel

    peca = cenario_julgavel(
        gestor, api_client, manager_headers, process_payload, seed=151, codigo="0511"
    )
    cenario = peca["cenario"]
    outra = cenario["inscricoes"][1]
    recem_chegada = interpor(
        inscricao=outra,
        versao=peca["recurso"].versao,
        resultado=ResultadoEtapa.vigentes.get(inscricao=outra, etapa_id=cenario["etapa"]),
        protocolo="REC-2026-INADMIT1",
    )

    identificar(client, "marta.julgadora", ["julgador"])

    def rotulos():
        # O número da pessoa está em Minhas atividades desde a `196` (FR-9819): a faixa saiu.
        lista = client.get(reverse("interface:minhas-etapas")).content.decode()
        cartao = client.get(
            reverse("interface:detalhe", args=[cenario["edital"].id])
        ).content.decode()
        return lista, cartao

    # A recém-interposta, sem juízo, já espera — e a admitida do cenário também. Na lista o número
    # é o da faixa: o contador da linha saiu com a coluna (129, FR-4319).
    lista, cartao = rotulos()
    assert "Decidir recursos (2)" in lista
    assert "Recursos aguardando decisão (2)" in cartao

    admitir(recem_chegada, admitido=False, motivo="Intempestivo.")

    lista, cartao = rotulos()
    assert "Decidir recursos (1)" in lista
    assert "Recursos aguardando decisão (1)" in cartao
    assert "Recursos recebidos" not in cartao

    # Julgada a admitida, a fila esvazia; o rótulo continua, porque a tela continua listando.
    decidir(peca["recurso"], especie=DecisaoRecurso.Especie.INDEFERIDO)

    lista, cartao = rotulos()
    assert "Decidir recursos" not in lista
    assert "Recursos aguardando decisão (0)" in cartao
