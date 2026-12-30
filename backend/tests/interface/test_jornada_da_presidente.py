"""A jornada de quem preside sem papel sistêmico — o ator central da 011.

Estes testes nasceram de um percurso manual: a presidente conseguia fazer tudo, e o sistema lhe
dizia que ela não podia nada. As telas herdadas decidiam por `ator.permissions`, e a base
contextual que a 011 criou não existia para elas.
"""

import pytest
from django.urls import reverse

from tests.fixtures.comissao import alocar_em
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


@pytest.fixture
def presidente(client, seletor_ligado, comissao_de_a):
    identificar(client, "maria", [])
    return client


def test_a_lista_nao_diz_que_a_presidente_nao_tem_papel(presidente, processo_a):
    """L1: "Sua conta não possui nenhum papel de responsabilidade" era falso para ela."""
    corpo = presidente.get(reverse("interface:lista")).content.decode()

    assert "Sem permissões" not in corpo
    assert "Você preside a comissão" in corpo


def test_a_lista_oferece_a_comissao_a_quem_a_integra(presidente, processo_a):
    corpo = presidente.get(reverse("interface:lista")).content.decode()

    assert reverse("interface:comissao", args=[processo_a.id]) in corpo


def test_quem_nao_tem_vinculo_continua_recebendo_a_orientacao(client, seletor_ligado, processo_a):
    """A garantia da 002 permanece para quem de fato não tem nada."""
    identificar(client, "servidor.novo", [])

    corpo = client.get(reverse("interface:lista")).content.decode()

    assert "Sem permissões" in corpo


def test_a_presidente_sem_alocacao_nao_e_mandada_pedir_acesso(presidente):
    """L2: ela já integra a comissão — mandá-la pedir para ser registrada é dizer o oposto."""
    corpo = presidente.get(reverse("interface:minhas-etapas")).content.decode()

    assert "não possui papel de responsabilidade nem atribuição" not in corpo
    assert "Comissões que você integra" in corpo


def test_minhas_etapas_leva_a_presidente_ate_a_comissao_dela(presidente, processo_a):
    """L3: o acesso existia; a rota não."""
    corpo = presidente.get(reverse("interface:minhas-etapas")).content.decode()

    assert reverse("interface:comissao", args=[processo_a.id]) in corpo
    assert reverse("interface:comissao", args=[processo_a.id]) in corpo


def test_minhas_etapas_leva_a_presidente_ao_processo_e_aos_editais(presidente, processo_a):
    """O trabalho da presidência está nos Editais — classificar, cortar, convocar, conferir —, e a
    entrada recomendada só levava à comissão e à alocação (achado 24 do estudo de 11/11/2026).
    O link precisa abrir, e não só existir: a presidência lê a página do Processo."""
    corpo = presidente.get(reverse("interface:minhas-etapas")).content.decode()
    destino = reverse("interface:processo-detalhe", args=[processo_a.id])

    assert f'href="{destino}">Abrir o Processo e os Editais</a>' in corpo
    assert presidente.get(destino).status_code == 200


def test_quem_nao_tem_nada_continua_recebendo_a_orientacao_em_minhas_etapas(client, seletor_ligado):
    identificar(client, "servidor.novo", [])

    corpo = client.get(reverse("interface:minhas-etapas")).content.decode()

    assert "não possui papel de responsabilidade nem atribuição" in corpo


def test_quem_ja_esta_alocado_aparece_marcado(
    presidente, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """Na matriz não há o que "oferecer": o estado atual é o que a caixa mostra."""
    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)

    corpo = presidente.get(reverse("interface:comissao", args=[processo_a.id])).content.decode()

    marcada = f'value="{edital_a.id}:{etapa_a1}:{comissao_de_a["joao"].id}"'
    assert "checked" in corpo.split(marcada)[1].split(">")[0]


def test_a_confirmacao_de_atribuicao_nao_usa_estilo_de_alerta(
    client, seletor_ligado, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """L8: a frase que confirma a atribuição parecia um problema a resolver.

    Ela deixou de ser faixa de sucesso também: estar alocado é **fato**, e uma faixa verde dizia
    "deu certo" toda vez que a pessoa abria a própria Etapa. Agora é uma linha da ficha, ao lado do
    período e do caráter. O que continua valendo é o que este teste sempre protegeu — a frase não
    pode parecer um problema.
    """
    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    identificar(client, "joao", [])

    corpo = client.get(
        reverse("interface:minha-etapa", args=[edital_a.id, etapa_a1])
    ).content.decode()

    trecho = corpo.split("Alocado nesta Etapa")[0][-260:]
    # `ficha curta` desde a 057 (FR-1057): a mesma ficha, na largura do que diz.
    assert 'class="ficha' in trecho
    assert 'class="aviso"' not in trecho
    assert 'class="erro"' not in trecho


def test_alocar_a_comissao_inteira_numa_submissao(
    presidente, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """A distribuição inteira num envio — agora pela matriz."""
    from processo_seletivo.comissoes.models import AlocacaoEtapa

    resposta = presidente.post(
        reverse("interface:comissao", args=[processo_a.id]),
        {
            "acao": "distribuir",
            "escopo_membro": [str(m.id) for m in comissao_de_a.values()],
            "escopo_etapa": [f"{edital_a.id}:{etapa_a1}"],
            "celula": [f"{edital_a.id}:{etapa_a1}:{m.id}" for m in comissao_de_a.values()],
            "chave_idempotencia": "interface-lote-0001",
        },
        follow=True,
    )

    assert resposta.status_code == 200
    assert AlocacaoEtapa.objects.filter(ativo=True).count() == 2


def test_a_trilha_filtra_por_pessoa_e_por_operacao(
    client, seletor_ligado, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """19 páginas de vinte não respondem “quem perdeu acesso a esta Etapa”."""
    alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)
    identificar(client, "auditora", ["auditor"])
    url = reverse("interface:auditoria-comissao", args=[processo_a.id])

    def atos(corpo):
        # Só a lista: o seletor de filtro contém todos os rótulos, e procurá-los na página
        # inteira testaria o formulário em vez do filtro.
        return corpo.split('aria-label="Atos registrados"')[1]

    por_operacao = atos(client.get(url + "?operacao=ALOCACAO_INCLUIR").content.decode())
    por_pessoa = atos(client.get(url + "?pessoa=maria").content.decode())

    assert "Alocação em Etapa" in por_operacao
    assert "Inclusão na comissão" not in por_operacao
    assert "maria" in por_pessoa
    assert "joao" not in por_pessoa


def test_a_comissao_e_ordenada_pelo_que_se_le(presidente, gestor, processo_a):
    """Mostrar "Maria Silva" e ordenar por "maria.presidente" embaralha uma lista de quarenta."""
    from processo_seletivo.comissoes.application.comissao import adicionar_varios
    from processo_seletivo.comissoes.application.selectors import membros

    adicionar_varios(
        actor=gestor,
        processo_id=processo_a.id,
        entradas=[
            ("zeca", "Ana Primeira"),
            ("ana", "Zulmira Última"),
            ("bea", "Bruno Meio"),
            # Acentuada no meio: por codepoint ela cairia depois de Zulmira.
            ("iri", "Íris Melo"),
        ],
        funcao="MEMBRO",
        idempotency_key="ordem-de-leitura-0001",
        correlation_id="c",
    )

    lidos = [m.display_label for m in membros(processo_a) if m.display_label]

    assert lidos == ["Ana Primeira", "Bruno Meio", "Íris Melo", "Zulmira Última"]


def test_o_filtro_de_pessoa_da_trilha_e_escolha_e_nao_digitacao(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """Exatidão num campo livre vira "nenhum ato encontrado" para quem digitou meio nome.

    O filtro compara identificador exato; oferecer um campo de texto seria pedir ao auditor que
    adivinhasse a grafia — e o silêncio dele seria lido como ausência de atos.
    """
    identificar(client, "auditora", ["auditor"])

    corpo = client.get(
        reverse("interface:auditoria-comissao", args=[processo_a.id])
    ).content.decode()

    assert '<select id="pessoa" name="pessoa">' in corpo
    assert 'id="pessoa" name="pessoa" type="search"' not in corpo
    for membro in comissao_de_a.values():
        assert f'value="{membro.identity_subject}"' in corpo


def test_quem_saiu_da_comissao_continua_no_filtro_da_trilha(
    client, seletor_ligado, gestor, processo_a, comissao_de_a
):
    """Excluir quem saiu esconderia justamente o caso que se investiga."""
    from processo_seletivo.comissoes.application.comissao import remover_membro

    remover_membro(
        actor=gestor,
        processo_id=processo_a.id,
        membro_id=comissao_de_a["joao"].id,
        idempotency_key="saiu-da-comissao-0001",
        correlation_id="c",
    )
    identificar(client, "auditora", ["auditor"])

    corpo = client.get(
        reverse("interface:auditoria-comissao", args=[processo_a.id])
    ).content.decode()

    assert 'value="joao"' in corpo


def test_selecao_desatualizada_nao_derruba_a_tela(
    presidente, gestor, processo_a, edital_a, comissao_de_a, etapa_a1
):
    """Concorrência não é recurso inexistente: a recusa aparece na página, e não no lugar dela."""
    import uuid

    alocacao = alocar_em(gestor, processo_a, comissao_de_a["joao"], edital_a, etapa_a1)

    resposta = presidente.post(
        reverse("interface:comissao", args=[processo_a.id]),
        {
            "acao": "remover_alocacao",
            "alocacao_id": [str(alocacao.id), str(uuid.uuid4())],
            "chave_idempotencia": "interface-selecao-velha-0001",
        },
    )

    assert resposta.status_code == 200
    assert "Recarregue a página" in resposta.content.decode()
    alocacao.refresh_from_db()
    assert alocacao.ativo is True
