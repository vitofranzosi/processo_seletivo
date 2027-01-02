"""A convocação de uma lista, pela tela: a situação, o que cabe a cada um, e as três telas (263).

**Nenhuma tela diz que não há ação quando outra a mostra** (FR-16707, SC-9702): `conferir` compara,
para a mesma pessoa e a mesma lista, as providências do Centro — que são as de Minhas atividades —
com as ações desta tela, nos dois sentidos, em cada cenário deste arquivo.
"""

import html
import re
from datetime import timedelta
from unittest import mock

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.comissoes.application.alocacao import alocar_a_conferencia
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.convocacao.application import fluxo
from processo_seletivo.convocacao.application.desfechar import desfechar
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.interface import andamento as a
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    FORMA_POR_MENSAGEM_INDIVIDUAL,
    FORMA_POR_PUBLICACAO,
)
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures import ocupacao_da_tela
from tests.fixtures.confirmar_vagas import Turma
from tests.fixtures.convocacao import convocar, montar_cenario_da_convocacao, montar_o_69
from tests.fixtures.corte import MARCO, regra
from tests.fixtures.duas_listas import montar_duas_listas
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.sorteio import LISTA_PPI
from tests.fixtures.sorteio import MARCO as MARCO_DO_SORTEIO
from tests.integration.convocacao.test_reclassificacao_integrada import chamar_e_responder
from tests.interface.conftest import identificar
from tests.interface.test_convocacao import proximo
from tests.interface.test_destinacao_na_ocupacao import prazo_encerrado
from tests.interface.test_pagina_da_pessoa_convocada import tres

__all__ = ["prazo_encerrado", "tres"]

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

RECORTE = {"perfil_id": PROFILE_ID, "marco_id": MARCO, "lista_id": None}

#: O começo do ato no Centro, e a chave da ação desta tela. O mais específico antes.
DO_CENTRO = (
    (a.PROXIMO_SUPLENTE, "vaga_sem_chamada"),
    (a.PROXIMA_DA_FILA, "vaga_sem_chamada"),
    (a.PROXIMA_FAIXA, "faixa"),
    ("Destinar à ampla", "ato_da_vaga"),
    ("Declarar a vaga", "ato_da_vaga"),
    (a.VAGA_COM_A_FILA_PARADA, "vaga_sem_chamada"),
    (a.RETIFICAR_A_REVERSAO, "retificar"),
    ("Convocar", "a_convocar"),
    ("Enviar", "sem_comunicacao"),
    ("Registrar a publicação", "sem_comunicacao"),
    ("Registrar a renúncia", "renuncias"),
    ("Rever", "a_rever"),
    ("Ver ", "avisos_que_nao_sairam"),
    ("Conferir os documentos", "a_conferir"),
    ("Confirmar", "prontas"),
    ("Decidir", "vencidas_a_decidir"),
    ("Registrar o não atendimento", "vencidas"),
    ("Emitir a apuração sucessora", "obsoleta"),
)


@pytest.fixture
def base(gestor, api_client, manager_headers, process_payload, seletor_ligado, raiz_de_arquivos):
    return gestor, api_client, manager_headers, process_payload


def _marco(edital):
    """O marco que convoca: o do sorteio, no curso das duas listas, ou o do corte."""
    from processo_seletivo.publicacoes.application.selectors import effective_version

    [perfil, *_] = effective_version(edital_id=edital.id).content["profiles"]
    marcos = {m["id"] for m in perfil["classificationMilestones"]}
    return MARCO_DO_SORTEIO if MARCO_DO_SORTEIO in marcos else MARCO


def endereco(edital, lista=None, abrir=None):
    consulta = "&".join(f"{k}={v}" for k, v in (("lista", lista), ("abrir", abrir)) if v)
    base = reverse("interface:convocacao", args=[edital.id, _marco(edital)])
    return f"{base}?{consulta}" if consulta else base


def tela(client, edital, lista=None, abrir=None):
    resposta = client.get(endereco(edital, lista, abrir))
    assert resposta.status_code == 200
    corpo = re.sub(r"<[^>]+>", " ", resposta.content.decode())
    resposta.lida = " ".join(html.unescape(corpo).split())
    return resposta


def no_centro(client, edital, lista=None):
    """`{chave: nome}` das ações desta lista que o Centro oferece a quem está na sessão."""
    andamento = client.get(reverse("interface:detalhe", args=[edital.id])).context["andamento"]
    base = reverse("interface:convocacao", args=[edital.id, _marco(edital)])
    achadas = {}
    for perfil in andamento.perfis:
        # O nome que o Centro dá à lista, que é o curto.
        curtos = a._rotulos_curtos(perfil.perfil)
        esta = next(
            curtos.get(a._chave(alvo), rotulo)
            for alvo, rotulo in perfil.listas
            if (alvo or "") == (lista or "")
        )
        for p in perfil.providencias:
            de_vaga = p.natureza == a.APURACAO and p.ato not in ("Apurar a ocupação",)
            da_tela = p.natureza in (a.CONVOCACAO, a.CONFERIR) and str(p.url).startswith(base)
            if p.situacao not in a.A_PRATICAR or not p.url or not (de_vaga or da_tela):
                continue
            if da_tela and (f"lista={lista}" in p.url) != bool(lista):
                continue
            # O endereço da ocupação não diz a lista, e a ampla destes cenários ora tem suplente na
            # fila, ora não, conforme o sorteio: sem isto, a ação dela contava como desta lista.
            if de_vaga and esta not in p.listas:
                continue
            achadas[next(chave for ato, chave in DO_CENTRO if p.ato.startswith(ato))] = p.nome
    return achadas


def conferir(client, edital, lista=None):
    """As duas telas, para a mesma pessoa: as mesmas ações, com o mesmo nome (UX-5201)."""
    lida = tela(client, edital, lista)
    # O aviso de pendência é gesto só desta tela, e o Centro não o cobra (134).
    aqui = {x.chave: x.titulo for x in lida.context["agora"].acoes if x.chave != "pendencia"}
    assert aqui == no_centro(client, edital, lista), lida.lida[:900]
    if aqui:
        assert "Nenhuma ação" not in lida.lida and "Nada depende de você" not in lida.lida
    return lida


def sair(gestor, edital, feita, especie=nomes.DESISTENCIA_EXPRESSA, **mais):
    desfechar(
        actor=gestor,
        processo_id=edital.processo_id,
        convocacao_id=feita["id"],
        especie=especie,
        fundamento="Registrado em processo.",
        idempotency_key=f"263-{especie}",
        correlation_id="teste-263",
        **mais,
    )


# --- Os momentos de uma lista ------------------------------------------------------------------


def test_da_primeira_chamada_a_vaga_confirmada(client, base):
    """US1: as três contagens em cada momento, e o formulário no lugar da lista de ações."""
    edital = montar_cenario_da_convocacao(*base, geral=1)[0]
    identificar(client, "carlos", ["gestor"])

    antes = conferir(client, edital)
    assert "1 vaga disponível. Nenhuma pessoa foi convocada até o momento." in antes.lida
    assert antes.context["agora"].principal == "titulares"

    feita = convocar(edital, base[0], proximo(edital), idempotency_key="263-c")
    sem_mensagem = conferir(client, edital)
    assert sem_mensagem.context["agora"].principal == "pendentes"
    assert "Enviar agora 1 mensagem de convocação" in sem_mensagem.lida

    sair(base[0], edital, feita)
    vagou = conferir(client, edital)
    assert "Há 1 vaga disponível após desistência. Há suplente na fila." in vagou.lida
    assert vagou.context["agora"].principal == "fila"
    assert "Convocar o próximo suplente" in vagou.lida
    assert "vaga que vagou" not in vagou.lida


def test_outro_desfecho_nao_vira_desistencia(client, base):
    edital = montar_cenario_da_convocacao(*base, geral=1)[0]
    feita = convocar(edital, base[0], proximo(edital), idempotency_key="263-c")
    sair(base[0], edital, feita, nomes.INDEFERIMENTO)
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, edital).lida
    assert "Há 1 vaga disponível para nova convocação." in lida
    assert "após desistência" not in lida


def test_a_faixa_esgotada_pede_a_proxima_e_nao_diz_que_nao_ha_nada(client, base):
    """FR-16707: o índice dizia "Nenhum ato a praticar", e o fim da página mandava pedir a faixa."""
    edital = montar_o_69(*base)
    chamar_e_responder(edital, base[0], proximo(edital), nomes.RECLASSIFICACAO, "263-69")
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, edital)
    [acao] = lida.context["agora"].acoes
    assert (acao.titulo, acao.verbo) == (a.PROXIMA_FAIXA, "Abrir ocupação")
    ocupacao = client.get(acao.url)
    assert ocupacao.context["vagas"]["linhas"][0]["aberta"], "o pedido fica à vista"
    assert "Pedir mais pessoas da lista para estas vagas</button>" in ocupacao.content.decode()


def test_a_apuracao_obsoleta_fica_a_vista_com_a_causa_e_a_saida(client, base):
    from processo_seletivo.shared.api.problems import DomainError

    edital = montar_cenario_da_convocacao(*base, geral=1)[0]
    feita = convocar(edital, base[0], proximo(edital), idempotency_key="263-c")
    with mock.patch(
        "processo_seletivo.ocupacao.application.emissao.emitir_sucessora_por_efeito",
        side_effect=DomainError("empate_na_fronteira_do_alvo", "Empate não julgado.", 409),
    ):
        sair(base[0], edital, feita)
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, edital)
    assert "A definição das vagas precisa ser atualizada." in lida.lida
    assert "O que mudou depois da definição das vagas:" in lida.lida
    assert "o GPS não aceita convocar por esta lista." in lida.lida
    assert 'class="confirmar"' not in lida.content.decode().split('id="fila"')[0]


def test_por_publicacao_o_registro_e_a_acao_e_diz_agora(client, base):
    edital = montar_cenario_da_convocacao(*base, forma=FORMA_POR_PUBLICACAO)[0]
    convocar(edital, base[0], proximo(edital), idempotency_key="263-pub")
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, edital)
    acoes = {x.chave: x for x in lida.context["agora"].acoes}
    assert acoes["sem_comunicacao"].titulo == "Registrar a publicação de 1 convocação"
    assert "Registrar agora a publicação da 1 e divulgar no GPS" in lida.lida
    assert "Publicar no GPS" in lida.lida, "o caminho principal continua (149, FR-5731)"


def test_o_ato_que_a_vaga_pede_e_o_da_ocupacao(client, base, prazo_encerrado):
    certame = ocupacao_da_tela.reversao_por_esgotamento(*base)
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, certame["edital"], LISTA_PPI)
    [acao] = lida.context["agora"].acoes
    assert acao.titulo == "Destinar à ampla concorrência" and "/ocupacao" in acao.url


def test_no_edital_silente_os_dois_caminhos_da_vaga(client, base, prazo_encerrado):
    certame = ocupacao_da_tela.silente(*base)
    identificar(client, "carlos", ["gestor", "elaborador"])
    lida = conferir(client, certame["edital"], LISTA_PPI)
    assert [x.titulo for x in lida.context["agora"].acoes] == [
        "Declarar a vaga não preenchida",
        a.RETIFICAR_A_REVERSAO,
    ]


@pytest.mark.parametrize("continuacao", ["ALLOWED", "NONE"])
def test_com_indeferido_no_limite_nao_diz_que_todos_foram_chamados(client, base, continuacao):
    """A fila acaba com uma vaga livre, e há quem nunca foi chamado: o indeferido. A tela dizia
    "todos até o limite definido já foram chamados" ao lado de "1 inscrição indeferida"."""
    corte = regra(targetCount=3, continuation=continuacao)
    edital = montar_cenario_da_convocacao(*base, geral=3, indeferidas=(0,), cut=corte)[0]
    for n in range(2):
        chamar_e_responder(edital, base[0], proximo(edital), nomes.ACEITE, f"290-ind-{n}")
    identificar(client, "carlos", ["gestor"])

    lida = tela(client, edital)
    leitura = lida.context["leitura"]
    assert leitura["esgotou"] and len(leitura["regularizaveis"]) == 1
    for falsa in ("já foram chamados", "todos já chamados", "podiam ser chamadas"):
        assert falsa not in lida.lida
    assert "1 inscrição indeferida dentro do limite definido." in lida.lida
    assert "ão há mais quem convocar até o limite definido" in lida.lida
    if continuacao == "ALLOWED":
        assert "ou convocar para regularizar quem foi indeferido." in lida.lida


def test_com_a_etapa_governada_em_aberto_nao_se_pede_outra_faixa(client, base):
    """O beco `J-06`: a faixa já trouxe gente, que a Etapa ainda não ouviu."""
    from processo_seletivo.ocupacao.application.causar_faixa import causar_faixa_seguinte
    from tests.fixtures.convocacao import apurar, habilitar_na_etapa_governada
    from tests.fixtures.corte import regra
    from tests.fixtures.ocupacao import montar_cenario_da_ocupacao

    regra_do_corte = regra(targetCount=1, surplusCount=0, continuation="ALLOWED")
    edital, _, inscricoes = montar_cenario_da_ocupacao(
        *base, geral=1, cut=regra_do_corte, forma=FORMA_POR_MENSAGEM_INDIVIDUAL
    )
    habilitar_na_etapa_governada(edital, inscricoes[:1])
    apurar(edital, base[0])
    feita = convocar(edital, base[0], proximo(edital), idempotency_key="263-c")
    sair(base[0], edital, feita)
    identificar(client, "carlos", ["gestor"])
    [antes] = conferir(client, edital).context["agora"].acoes
    assert antes.titulo == a.PROXIMA_FAIXA

    causar_faixa_seguinte(
        actor=base[0],
        processo_id=edital.processo_id,
        edital=edital,
        idempotency_key="263-faixa",
        correlation_id="teste-263",
        **RECORTE,
    )
    depois = conferir(client, edital)
    assert depois.context["agora"].acoes == []
    assert "Quem é chamado é quem habilitou em Entrevista, que ainda não está feita." in depois.lida


# --- As três telas dizem o mesmo ---------------------------------------------------------------


@pytest.mark.parametrize("venceu", [False, True], ids=["no prazo", "vencida"])
def test_documentos_e_prazos(client, tres, gestor, seletor_ligado, venceu):
    """Uma com documento a conferir, uma pronta e uma que nada enviou, antes e depois do prazo."""
    for n in (0, 1):
        d.apresentar(tres.pessoas[n], tres.chamadas[n], d.FICHA)
    d.conferir(gestor, tres.chamadas[1], d.FICHA, "CONFORME", chave="263-ok")
    identificar(client, "carlos", ["gestor"])
    agora = timezone.now() + timedelta(days=9 if venceu else 0)
    with mock.patch("django.utils.timezone.now", return_value=agora):
        lida = conferir(client, tres.edital)
    chaves = [x.chave for x in lida.context["agora"].acoes]
    assert "1 vaga pronta para confirmação." in lida.lida
    assert {"a_conferir", "prontas"} <= set(chaves) and ("vencidas" in chaves) == venceu


def test_multiplas_listas_cada_uma_com_a_sua_situacao(client, base):
    """A mesma pessoa em duas listas do curso: a que segura a vez não some, e nada a oferece."""
    curso = montar_duas_listas(*base)
    identificar(client, "carlos", ["gestor"])
    for lista in (None, LISTA_PPI):
        lida = conferir(client, curso.edital, lista)
        assert "1 vaga disponível." in lida.lida

    curso.vagar_a_ampla()
    curso.chamar(None, curso.pessoa, chave="263-ampla", justifica_precedencia=True)
    reservada = conferir(client, curso.edital, LISTA_PPI)
    assert "Registre antes o desfecho daquela convocação." in reservada.lida
    assert re.search(r'<details class="[^"]*" id="fila" open>', reservada.content.decode())


# --- Quem lê -----------------------------------------------------------------------------------


def test_quem_so_confere_documentos_tem_so_a_conferencia(client, tres, gestor, seletor_ligado):
    """US3: o membro alocado confere, e lê com quem está o resto."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    membro = MembroComissao.objects.get(processo=tres.edital.processo, identity_subject="joao")
    alocar_a_conferencia(
        actor=gestor,
        processo_id=tres.edital.processo_id,
        membro_id=membro.id,
        edital_id=tres.edital.id,
        idempotency_key="263-alocar",
        correlation_id="teste-263",
    )
    identificar(client, "joao", [])
    lida = tela(client, tres.edital)

    [acao] = lida.context["agora"].acoes
    assert acao.titulo == "Conferir os documentos de 1 convocação"
    assert client.get(acao.url).status_code == 200
    corpo = lida.content.decode()
    for alheio in ("/convocacao/titulares", "/convocacao/convocar", "/depois-da-vaga"):
        assert alheio not in corpo, alheio


def test_a_auditoria_le_e_nada_lhe_e_oferecido(client, base):
    edital = montar_cenario_da_convocacao(*base)[0]
    identificar(client, "alba", ["auditor"])
    lida = tela(client, edital)
    assert "Nada depende de você nesta lista agora." in lida.lida
    assert "Com quem conduz a convocação: convocar 2 titulares." in lida.lida
    assert "<form" not in lida.content.decode().split("<main", 1)[1]


def test_a_apuracao_obsoleta_e_dita_a_quem_so_le(client, base):
    edital = montar_cenario_da_convocacao(*base, geral=1)[0]
    feita = convocar(edital, base[0], proximo(edital), idempotency_key="263-c")
    from processo_seletivo.shared.api.problems import DomainError

    with mock.patch(
        "processo_seletivo.ocupacao.application.emissao.emitir_sucessora_por_efeito",
        side_effect=DomainError("empate_na_fronteira_do_alvo", "Empate não julgado.", 409),
    ):
        sair(base[0], edital, feita)
    identificar(client, "alba", ["auditor"])
    assert (
        "Com quem conduz a convocação: atualizar quem ocupa cada vaga." in tela(client, edital).lida
    )


def test_o_aviso_de_pendencia_volta_no_dia_seguinte(client, tres, gestor, seletor_ligado, settings):
    """134, FR-4605: um por dia. A tela dizia que ninguém podia ser avisado."""
    settings.AVISOS_AOS_CANDIDATOS = True
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    d.conferir(gestor, tres.chamadas[0], d.FICHA, "PENDENTE", chave="263-p", motivo="Ilegível.")
    identificar(client, "carlos", ["gestor"])
    assert "Enviar aviso agora" in tela(client, tres.edital).lida
    client.post(
        reverse("interface:avisar-pendencias", args=[tres.edital.id, MARCO]),
        {"lista": "", "chave": "263-avisa"},
    )
    hoje = tela(client, tres.edital).lida
    assert "Enviar aviso agora" not in hoje
    assert "Ninguém com documento pendente pode ser avisado agora. Ficam de fora:" in hoje
    amanha = timezone.now() + timedelta(days=1)
    with mock.patch("django.utils.timezone.now", return_value=amanha):
        assert "Enviar aviso agora" in tela(client, tres.edital).lida


def test_a_pendencia_de_quem_ja_saiu_nao_tira_o_formulario_do_lugar(client, base):
    """Indeferida com documento pendente: a vaga é da suplente, e não há aviso a explicar."""
    from tests.fixtures.corte import regra

    gestor = base[0]
    edital, _, inscricoes = d.montar(
        *base,
        documentos=d.documentos_do_bolsista(),
        prefixo="263-saiu",
        geral=1,
        cut=regra(surplusCount=2),
    )
    titular = next(i for i in inscricoes if i.id == proximo(edital))
    convocar(edital, gestor, titular.id, idempotency_key="263-saiu-c")
    chamada = fluxo.selectors.leitura_do_recorte(edital=edital, **RECORTE)["linhas"][0][
        "convocacao"
    ]
    d.apresentar(titular, chamada, d.FICHA)
    d.conferir(gestor, chamada, d.FICHA, "PENDENTE", chave="263-p", motivo="Ilegível.")
    d.desfechar(
        gestor=gestor,
        edital=edital,
        convocacao=chamada,
        especie=nomes.INDEFERIMENTO,
        chave="263-ind",
    )
    identificar(client, "carlos", ["gestor"])
    lida = conferir(client, edital)
    assert lida.context["agora"].principal == "fila"
    assert "pode ser avisado agora" not in lida.lida


def test_o_filtro_por_passo_tem_volta(client, tres, seletor_ligado):
    """Com um grupo só, os cartões somem; filtrada por passo, a relação precisa de saída."""
    d.apresentar(tres.pessoas[0], tres.chamadas[0], d.FICHA)
    identificar(client, "carlos", ["gestor"])
    filtrada = client.get(endereco(tres.edital) + "?passo=conferir").content.decode()
    assert re.search(r'<a href="[^"]*grupo=em_curso[^"]*"[^>]*><strong>3</strong>', filtrada)


# --- A convocação individual, os links diretos e o volume --------------------------------------


def test_a_convocacao_individual_fora_da_ordem_continua_a_mao(client, base):
    """A exceção à ordem: sob demanda, com o link que a abre, e a conferência antes do ato."""
    edital = montar_cenario_da_convocacao(*base)[0]
    identificar(client, "carlos", ["gestor"])
    fechada = tela(client, edital).content.decode()
    assert re.search(r'<details class="[^"]*" id="fila">', fechada)
    [link] = re.findall(r'<a href="([^"]+)">Convocação individual</a>', fechada)
    assert link.endswith("?abrir=fila#fila")

    aberta = client.get(link.split("#")[0]).content.decode()
    assert re.search(r'<details class="[^"]*" id="fila" open>', aberta)
    formulario = aberta.split('id="fila"')[1].split("</form>")[0]
    assert "Esta convocação é irreversível." in formulario
    assert "a anterior permanece no histórico." in formulario
    assert "Convocar à frente de quem ainda não foi chamado" in formulario

    leitura = fluxo.selectors.leitura_do_recorte(edital=edital, **RECORTE)
    ultima = leitura["fila"][-1]
    conferencia = client.post(
        reverse("interface:convocar", args=[edital.id, MARCO]),
        {
            "lista": "",
            "inscricao": ultima["id"],
            "chave": "263-excecao",
            "complemento": "Fundamento da exceção.",
            "justifica_precedencia": "1",
        },
    )
    assert conferencia.status_code == 200 and ultima["nome"] in conferencia.content.decode()
    assert not leitura["linhas"], "abrir a conferência não convoca ninguém"


def test_a_secao_pedida_no_endereco_vem_aberta(client, base):
    edital = montar_cenario_da_convocacao(*base, indeferidas=(0,))[0]
    identificar(client, "carlos", ["gestor"])
    for secao in ("fila", "regularizar", "numeros"):
        corpo = tela(client, edital, abrir=secao).content.decode()
        abertas = re.findall(r'<details class="[^"]*" id="(\w+)" open>', corpo)
        assert abertas == [secao]


def test_sessenta_convocadas_para_sessenta_vagas(
    client, gestor, api_client, manager_headers, process_payload, seletor_ligado, raiz_de_arquivos
):
    """O volume com a conta que fecha: a página diz os grupos, e não sessenta nomes no topo."""
    fx = jornada.Montagem(gestor, api_client, manager_headers, process_payload)
    turma = Turma(fx, 60, prefixo="vol-263").aprontar(*range(8))
    identificar(client, "carlos", ["gestor"])

    lida = conferir(client, turma.edital)
    assert "60 pessoas convocadas para 60 vagas. 8 vagas prontas para confirmação." in lida.lida
    assert "Outras 52 pessoas estão no prazo de resposta" in lida.lida
    assert "a mais do que as vagas" not in lida.lida
    assert [x.titulo for x in lida.context["agora"].acoes] == ["Confirmar 8 vagas"]
    quadro = lida.context["quadro"]
    assert [(g["titulo"], g["quantas"]) for g in quadro.grupos_a_mostrar] == [
        ("Prontas para confirmação", 8),
        ("Prazo em curso", 52),
    ]
    todas = tela(client, turma.edital).content.decode()
    assert "Filtrar a relação" not in todas, "as prontas não se filtram"
    no_prazo = client.get(endereco(turma.edital) + "?grupo=em_curso").content.decode()
    assert re.search(r"<details [^>]*open><summary>Filtrar a relação", no_prazo)
