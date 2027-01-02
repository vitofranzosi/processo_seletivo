"""A tela da distribuição: o que falta antes do detalhe, e o lote que cabe numa submissão.

Mil inscrições não cabem numa tela, e a pergunta operacional quase nunca é "todas" — é "quais ainda
não têm ninguém". Daí paginação e filtro serem requisito, e não conforto (FR-049).
"""

import re
from math import ceil

import pytest
from django.urls import reverse

from processo_seletivo.avaliacoes.application.selectors import POR_PAGINA
from processo_seletivo.avaliacoes.models import Atribuicao
from tests.fixtures.comissao import alocar_em, inscrever
from tests.interface.conftest import identificar, protocolos_listados

pytestmark = [pytest.mark.django_db]


@pytest.fixture
def tela(edital_a, etapa_a1):
    return reverse("interface:distribuicao", args=[edital_a.id, etapa_a1])


@pytest.fixture
def banca(gestor, processo_a, edital_a, comissao_de_a, etapa_a1):
    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    return comissao_de_a["joao"]


def distribuir_e_concluir(gestor, edital, etapa, membro, inscricoes):
    from processo_seletivo.avaliacoes.application.distribuicao import distribuir
    from tests.fixtures.mesa import concluir_como

    distribuir(
        actor=gestor,
        processo_id=edital.processo_id,
        edital_id=edital.id,
        etapa_id=etapa,
        membro_ids=[membro.id],
        inscricao_ids=[i.id for i in inscricoes],
        idempotency_key="distribuir-e-concluir",
        correlation_id="teste",
    )
    for inscricao in inscricoes:
        concluir_como({"edital": edital, "etapa": etapa}, membro.identity_subject, inscricao)


@pytest.fixture
def presidente(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def test_a_tela_diz_o_que_falta_antes_do_detalhe(presidente, tela, edital_a, banca):
    """FR-014, como a 293 a escreve: a situação e a ação, e o detalhe depois, no filtro da lista."""
    inscrever(edital_a, 3)

    corpo = presidente.get(tela).content.decode()

    assert corpo.index("Falta distribuir as 3 inscrições.") < corpo.index('id="inscricoes"')
    # O número leva ao conjunto que ele conta — inclusive quem não tem avaliador nenhum (045).
    assert '<option value="cobertura:carente">Sem avaliador suficiente (3)</option>' in corpo


@pytest.mark.performance
def test_mil_inscricoes_paginam_e_filtram(presidente, tela, edital_a, banca):
    """A escala que a spec declara, e não uma amostra dela (FR-049, P-004).

    Mil é o número da spec, e é onde uma listagem que parecia boa deixa de ser: sem paginação a
    tela carregaria mil linhas, e sem agregação o resumo faria mil consultas.
    """
    inscrever(edital_a, 1000)

    resposta = presidente.get(tela)
    corpo = resposta.content.decode()

    assert resposta.status_code == 200
    assert f"Página 1 de {ceil(1000 / POR_PAGINA)}" in corpo
    assert corpo.count('name="inscricao_id"') == POR_PAGINA
    assert "<strong>1000 inscrições</strong>" in corpo
    filtrada = presidente.get(f"{tela}?cobertura=sem_nenhum").content.decode()
    assert filtrada.count('name="inscricao_id"') == POR_PAGINA


def test_a_lista_e_paginada(presidente, tela, edital_a, banca):
    inscrever(edital_a, POR_PAGINA + 5)

    corpo = presidente.get(tela).content.decode()

    assert "Próxima" in corpo
    assert "Página 1 de 2" in corpo


def test_o_filtro_por_cobertura_encontra_as_carentes(
    presidente, tela, edital_a, banca, gestor, etapa_a1
):
    from processo_seletivo.avaliacoes.application.distribuicao import distribuir

    inscricoes = inscrever(edital_a, 3)
    distribuir(
        actor=gestor,
        processo_id=edital_a.processo_id,
        edital_id=edital_a.id,
        etapa_id=etapa_a1,
        membro_ids=[banca.id],
        inscricao_ids=[inscricoes[0].id],
        idempotency_key="filtro",
        correlation_id="teste",
    )

    listados = protocolos_listados(presidente.get(f"{tela}?cobertura=sem_nenhum").content.decode())

    assert inscricoes[0].protocolo not in listados
    assert inscricoes[1].protocolo in listados


def test_o_filtro_por_avaliador_mostra_so_o_dele(
    presidente, tela, edital_a, banca, gestor, etapa_a1
):
    from processo_seletivo.avaliacoes.application.distribuicao import distribuir

    inscricoes = inscrever(edital_a, 2)
    distribuir(
        actor=gestor,
        processo_id=edital_a.processo_id,
        edital_id=edital_a.id,
        etapa_id=etapa_a1,
        membro_ids=[banca.id],
        inscricao_ids=[inscricoes[0].id],
        idempotency_key="filtro-2",
        correlation_id="teste",
    )

    listados = protocolos_listados(presidente.get(f"{tela}?avaliador=joao").content.decode())

    assert inscricoes[0].protocolo in listados
    assert inscricoes[1].protocolo not in listados


def test_o_lote_cabe_numa_submissao_e_declara_o_resultado(presidente, tela, edital_a, banca):
    """FR-097: quantas foram, quantas não, e por quê — sem conferir mil linhas."""
    inscricoes = inscrever(edital_a, 3)

    presidente.post(
        tela,
        {
            "acao": "distribuir",
            "chave_idempotencia": "tela-1",
            "membro_id": [str(banca.id)],
            "inscricao_id": [str(i.id) for i in inscricoes],
        },
    )
    corpo = presidente.get(tela).content.decode()

    assert Atribuicao.objects.filter(ativo=True).count() == 3
    assert "3</strong> atribuídas" in corpo


def test_o_resultado_nomeia_a_linha_recusada(presidente, tela, edital_a, banca):
    inscricoes = inscrever(edital_a, 2)
    envio = {
        "acao": "distribuir",
        "membro_id": [str(banca.id)],
        "inscricao_id": [str(i.id) for i in inscricoes],
    }
    presidente.post(tela, {**envio, "chave_idempotencia": "a"})

    presidente.post(tela, {**envio, "chave_idempotencia": "b"})
    corpo = presidente.get(tela).content.decode()

    assert "2</strong> recusada" in corpo
    assert "já estava atribuída" in corpo


def test_a_resposta_nao_e_armazenavel_pelo_navegador(presidente, tela, edital_a, banca):
    """A tela lista protocolo de candidato: é dado pessoal, e não fica no cache (FR-056)."""
    inscrever(edital_a, 1)

    resposta = presidente.get(tela)

    assert "no-store" in resposta["Cache-Control"]


def test_a_remocao_tem_rota_e_formulario_proprios(presidente, tela, edital_a, banca):
    """Rota própria, e não um ramo do formulário de distribuir (FR-085, contrato §1).

    `acao` decidindo entre criar e remover no mesmo envio foi como a 011 descobriu que ramo irmão
    decide sozinho — e aqui o custo do engano seria retirar trabalho de alguém.
    """
    from processo_seletivo.avaliacoes.models import Atribuicao

    inscricoes = inscrever(edital_a, 2)
    presidente.post(
        tela,
        {
            "acao": "distribuir",
            "chave_idempotencia": "para-remover",
            "membro_id": [str(banca.id)],
            "inscricao_id": [str(i.id) for i in inscricoes],
        },
    )
    corpo = presidente.get(tela).content.decode()
    assert "Retirar as selecionadas" in corpo

    atribuicao = Atribuicao.objects.filter(ativo=True).first()
    remocao = reverse("interface:distribuicao-remover", args=[edital_a.id, atribuicao.etapa_id])
    # O primeiro envio apenas confere: retirar trabalho de alguém não sai de um clique.
    conferencia = presidente.post(
        remocao, {"chave_idempotencia": "r1", "atribuicao_id": [str(atribuicao.id)]}
    )
    assert "Confira antes de retirar" in conferencia.content.decode()
    assert Atribuicao.objects.filter(ativo=True).count() == 2, "conferir não retira nada"

    presidente.post(
        remocao,
        {"confirmar": "1", "chave_idempotencia": "r1", "atribuicao_id": [str(atribuicao.id)]},
    )
    depois = presidente.get(tela).content.decode()

    assert Atribuicao.objects.filter(ativo=True).count() == 1
    assert "1</strong> removida" in depois


def test_a_proposta_de_rodizio_mostra_o_plano_e_nao_grava(presidente, tela, edital_a, banca):
    """FR-107: propor é leitura, e o que a tela mostra é o que a confirmação vai executar."""
    inscrever(edital_a, 6, primeiro=700)

    corpo = presidente.post(tela, {"acao": "propor", "membro_id": [str(banca.id)]}).content.decode()

    assert "Confira antes de confirmar" in corpo
    assert "nada foi gravado ainda" in corpo
    assert "Confirmar esta distribuição" in corpo
    assert not Atribuicao.objects.filter(edital=edital_a).exists()


def test_a_confirmacao_do_rodizio_distribui_em_um_ato(presidente, tela, edital_a, banca):
    """Seiscentas marcações em 24 telas viram uma proposta e uma confirmação."""
    inscricoes = inscrever(edital_a, 6, primeiro=710)
    import re

    proposta = presidente.post(tela, {"acao": "propor", "membro_id": [str(banca.id)]})
    assinatura = re.search(r'name="assinatura" value="([^"]+)"', proposta.content.decode()).group(1)

    resposta = presidente.post(
        tela,
        {
            "acao": "confirmar_rodizio",
            "membro_id": [str(banca.id)],
            "assinatura": assinatura,
            "chave_idempotencia": "rodizio-tela",
        },
        follow=True,
    )

    assert Atribuicao.objects.filter(edital=edital_a, ativo=True).count() == len(inscricoes)
    assert "atribuídas" in resposta.content.decode()


def test_confirmar_sem_assinatura_nao_grava_o_que_ninguem_confirmou(
    presidente, tela, edital_a, banca
):
    """A conferência não pode ser desligável por quem monta o formulário (o mesmo de FR-106)."""
    inscrever(edital_a, 3, primeiro=720)

    presidente.post(
        tela,
        {
            "acao": "confirmar_rodizio",
            "membro_id": [str(banca.id)],
            "chave_idempotencia": "sem-assinatura",
        },
    )

    assert not Atribuicao.objects.filter(edital=edital_a, ativo=True).exists()


def test_o_lote_inteiramente_recusado_nao_e_anunciado_como_sucesso(
    presidente, tela, edital_a, banca, comissao_de_a, processo_a, etapa_a1
):
    """Anunciar em verde “0 atribuídas, 75 recusadas” diz o contrário do que aconteceu.

    E os motivos vêm agrupados: um envio de 25 inscrições para 3 pessoas repetia a mesma frase 75
    vezes, uma por par, o que enterra a informação em vez de dá-la.
    """
    # `maria` preside e também avalia: o que este teste precisa é de **duas** pessoas alocadas
    # para uma Etapa que declara uma avaliação por inscrição.
    alocar_em(gestor_de(processo_a), processo_a, comissao_de_a["maria"], edital_a, etapa_a1)
    inscricoes = inscrever(edital_a, 4, primeiro=730)
    ambos = [str(banca.id), str(comissao_de_a["maria"].id)]

    corpo = presidente.post(
        tela,
        {
            "acao": "distribuir",
            "membro_id": ambos,
            "inscricao_id": [str(i.id) for i in inscricoes],
            "chave_idempotencia": "excesso-1",
        },
        follow=True,
    ).content.decode()

    assert '<div class="erro"' in corpo
    assert '<div class="sucesso"' not in corpo
    # Uma linha por motivo, e não uma por par: quatro inscrições × duas pessoas dariam oito.
    assert corpo.count("o sistema não escolhe por você") == 1
    assert "<strong>4</strong> —" in corpo


def gestor_de(processo):
    from tests.conftest import ator_institucional

    return ator_institucional("carlos", "comissao:gerir")


def test_o_filtro_de_avaliacao_pendente_responde_o_que_falta_avaliar(
    presidente, tela, edital_a, banca
):
    """Cobertura fala de atribuição; ter avaliador não é ter avaliação (FR-049)."""
    from tests.fixtures.mesa import concluir_como

    inscricoes = inscrever(edital_a, 2, primeiro=740)
    presidente.post(
        tela,
        {
            "acao": "distribuir",
            "membro_id": [str(banca.id)],
            "inscricao_id": [str(i.id) for i in inscricoes],
            "chave_idempotencia": "pendentes-1",
        },
    )
    concluir_como({"edital": edital_a, "etapa": etapa_do(tela)}, "joao", inscricoes[0])

    resposta = presidente.get(tela + "?cobertura=avaliacao_pendente")
    listados = protocolos_listados(resposta.content.decode())

    assert inscricoes[1].protocolo in listados
    assert inscricoes[0].protocolo not in listados


def etapa_do(tela):
    return tela.rstrip("/").split("/")[-1]


# --- O que a consolidação produz, dito antes da ação (030, FR-422) ---------------------------


def test_a_tela_declara_o_que_a_consolidacao_produz_antes_da_acao(
    presidente, tela, edital_a, banca, gestor, etapa_a1
):
    """FR-422 — o botão é irreversível, e o que sai dele não estava escrito em lugar nenhum.

    A auditoria encontrou aqui o mesmo padrão do marco classificatório: a prosa é precisa e
    abundante, e ainda assim quem chega pela primeira vez lê "Consolidar as selecionadas" sem
    saber o que a ação produz.

    **Antes** é ordem de leitura, e não só presença: quem rolou até a tabela não volta ao topo da
    página para descobrir o que vai acontecer.
    """
    distribuir_e_concluir(gestor, edital_a, etapa_a1, banca, inscrever(edital_a, 3)[:1])

    corpo = presidente.get(tela).content.decode()

    declaracao = corpo.index("<dfn>Consolidar</dfn> é transformar")
    acao = corpo.index("Consolidar as selecionadas")

    assert declaracao < acao, "a declaração vem antes da ação, e não depois dela"
    # **"Resultado da Etapa", e não "Resultado oficial"** (FR-425): o conceito já tem nome neste
    # domínio — é o do modelo, o da consolidação e o da apuração —, e batizá-lo de novo na tela
    # faria a mesma coisa ter duas palavras conforme onde se lê.
    assert "Resultado da Etapa" in corpo[declaracao:acao]
    assert "imutável" in corpo[declaracao:acao]


def test_o_numero_sem_avaliador_suficiente_abre_uma_lista_do_mesmo_tamanho(
    presidente, tela, edital_a, banca, gestor, etapa_a1
):
    """`045`, `FR-742`: o número e a lista para onde ele leva contam o **mesmo** conjunto.

    O número conta toda inscrição com menos avaliadores que o previsto — inclusive quem não tem
    nenhum —, e o link levava a um filtro que excluía quem não tem nenhum: a lista aberta pelo
    número era menor que o número. Aqui, duas das três ficam sem avaliador, e a lista tem duas.
    """
    from processo_seletivo.avaliacoes.application.distribuicao import distribuir

    inscricoes = inscrever(edital_a, 3)
    distribuir(
        actor=gestor,
        processo_id=edital_a.processo_id,
        edital_id=edital_a.id,
        etapa_id=etapa_a1,
        membro_ids=[banca.id],
        inscricao_ids=[inscricoes[0].id],
        idempotency_key="carente",
        correlation_id="teste",
    )

    corpo = presidente.get(tela).content.decode()
    numero = re.search(r'value="cobertura:carente">Sem avaliador suficiente \((\d+)\)<', corpo)
    assert numero, "o número não leva ao filtro que ele conta"
    # Só os protocolos: o ajudante recolhe também o nome de quem já avalia a linha.
    listados = [
        item
        for item in protocolos_listados(
            presidente.get(f"{tela}?mostrar=cobertura:carente").content.decode()
        )
        if item.startswith("INS-")
    ]

    assert len(listados) == int(numero.group(1)) == 2
    assert inscricoes[0].protocolo not in listados
