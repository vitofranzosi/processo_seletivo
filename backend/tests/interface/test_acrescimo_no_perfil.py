"""A tela da sequência de convocação, do acréscimo do Perfil e da chamada externa (184).

**O que só a tela prova é o que aparece antes do ato** (FR-8616, UX-1080 a UX-1083): a sequência
lida por extenso, cada vaga com a lista e a pessoa, o botão com o número — e, no conflito da D-007,
a ausência do botão.
"""

import pytest
from django.urls import reverse

from processo_seletivo.convocacao.application import selectors as convocacao
from processo_seletivo.convocacao.application.convocar import convocar
from processo_seletivo.ocupacao.application import selectors
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.ocupacao.models import AcrescimoDeVagas, SequenciaDeConvocacao
from tests.fixtures.bolsista import montar_bolsista
from tests.fixtures.edital import PROFILE_ID
from tests.fixtures.sorteio import LISTA_PPI, MARCO
from tests.interface.conftest import identificar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


@pytest.fixture
def bolsista(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return montar_bolsista(gestor, api_client, manager_headers, process_payload, prefixo="184t")


def url(nome, certame):
    return reverse(f"interface:{nome}", args=[certame["edital"].id, MARCO])


def leitura_de(pagina):
    marcador = 'name="leitura" value="'
    inicio = pagina.index(marcador) + len(marcador)
    return pagina[inicio : pagina.index('"', inicio)]


def transcrever(client, certame, texto, regra="RECOMECA"):
    dados = {"texto": texto, "regra_de_fim": regra, "fundamento": "Item 10.5", "chave": "t-seq"}
    pagina = client.post(url("sequencia-de-convocacao", certame), dados).content.decode()
    return client.post(
        url("sequencia-de-convocacao", certame),
        {**dados, "confirmar": "1", "leitura": leitura_de(pagina)},
    )


def conferir_acrescimo(client, certame, quantidade, chave="t-acr"):
    return client.post(
        url("acrescimo-no-perfil", certame),
        {
            "quantidade": quantidade,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": chave,
        },
    ).content.decode()


def test_sem_sequencia_a_ocupacao_diz_o_que_falta(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(reverse("interface:ocupacao", args=[bolsista["edital"].id, MARCO]))

    texto = pagina.content.decode()
    assert "Sequência de convocação" in texto
    assert "Transcrever a sequência do Edital" in texto


def test_a_sequencia_so_vem_antes_das_listas_depois_de_registrada(client, seletor_ligado, bolsista):
    """225, FR-12761: antes de haver o que repartir, a tela abre pelas vagas de cada lista."""
    identificar(client, "carlos", ["gestor"])
    ocupacao = reverse("interface:ocupacao", args=[bolsista["edital"].id, MARCO])

    antes = client.get(ocupacao).content.decode()
    assert antes.count('id="sequencia"') == 1
    assert antes.index("Precisa fazer outra coisa?") < antes.index('id="sequencia"')

    transcrever(client, bolsista, "AC\nPPI")
    depois = client.get(ocupacao).content.decode()
    assert depois.count('id="sequencia"') == 1
    assert depois.index('id="sequencia"') < depois.index('id="lista-1"')


def test_a_transcricao_mostra_a_sequencia_lida_e_registra(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])
    dados = {"texto": "1ª AC\n2ª PCD\nPPI", "regra_de_fim": "ENCERRA", "fundamento": "Item 10.5"}

    conferencia = client.post(url("sequencia-de-convocacao", bolsista), dados).content.decode()

    assert "Registrar a sequência de 3 posições" in conferencia
    assert "Pessoas com deficiência" in conferencia
    assert SequenciaDeConvocacao.objects.count() == 0
    resposta = client.post(
        url("sequencia-de-convocacao", bolsista),
        {**dados, "confirmar": "1", "leitura": leitura_de(conferencia)},
    )
    assert resposta.status_code == 302
    assert SequenciaDeConvocacao.objects.count() == 1


def test_codigo_fora_do_quadro_volta_com_a_linha(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])

    pagina = client.post(
        url("sequencia-de-convocacao", bolsista),
        {"texto": "AC\nPPIQ (Indígenas)", "regra_de_fim": "ENCERRA", "fundamento": "Item 10.5"},
    ).content.decode()

    assert "A linha 2" in pagina
    assert 'name="confirmar"' not in pagina


def test_o_acrescimo_mostra_cada_vaga_e_o_botao_com_o_numero(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])
    transcrever(client, bolsista, "AC\nPCD\nAC\nPPI")

    conferencia = conferir_acrescimo(client, bolsista, 2)

    assert "1ª posição da sequência → Ampla concorrência" in conferencia
    assert "2ª posição da sequência → Pessoas com deficiência" in conferencia
    assert "Acrescentar 2 vagas" in conferencia
    assert AcrescimoDeVagas.objects.count() == 0
    client.post(
        url("acrescimo-no-perfil", bolsista),
        {
            "quantidade": 2,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": "t-acr",
            "confirmar": "1",
            "leitura": leitura_de(conferencia),
        },
    )
    assert AcrescimoDeVagas.objects.count() == 2
    ocupacao = client.get(reverse("interface:ocupacao", args=[bolsista["edital"].id, MARCO]))
    assert "posições 1, 2" in ocupacao.content.decode()


def test_o_conflito_da_d007_nao_tem_botao(client, seletor_ligado, bolsista, gestor):
    identificar(client, "carlos", ["gestor"])
    transcrever(client, bolsista, "PPI\n" + "\n".join(["AC"] * 6), regra="ENCERRA")
    conferencia = conferir_acrescimo(client, bolsista, 1, chave="t-ppi")
    client.post(
        url("acrescimo-no-perfil", bolsista),
        {
            "quantidade": 1,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": "t-ppi",
            "confirmar": "1",
            "leitura": leitura_de(conferencia),
        },
    )
    progrediram, _, _ = selectors.progrediram_em_ordem(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=LISTA_PPI
    )
    cotista = chave_da_inscricao(progrediram[0])
    convocar(
        actor=gestor,
        processo_id=bolsista["processo"].id,
        edital_id=bolsista["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=LISTA_PPI,
        inscricao_id=cotista,
        fundamento="Item 10.5",
        idempotency_key="t-chama",
        correlation_id="teste-184",
    )
    na_ampla, _, _ = selectors.progrediram_em_ordem(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    posicao = [chave_da_inscricao(i) for i in na_ampla].index(cotista) + 1

    pagina = conferir_acrescimo(client, bolsista, posicao, chave="t-ampla")

    assert "Este ato não pode ser confirmado" in pagina
    assert "chamada pendente" in pagina
    assert 'name="confirmar"' not in pagina
    assert convocacao.chamadas_do_perfil(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
    )


def test_a_chamada_externa_abre_e_recusa_data_futura(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])

    formulario = client.get(url("chamada-externa", bolsista)).content.decode()
    assert "Documento que comprova a chamada" in formulario

    pagina = client.post(
        url("chamada-externa", bolsista),
        {
            "lista": "",
            "inscricao": "x",
            "ato_em": "2999-01-01T10:00",
            "documento": "Site do Cefor",
            "fundamento": "Item 10.5",
        },
    ).content.decode()
    assert "não pode ser depois do registro" in pagina


def test_quem_nao_gere_nao_transcreve(client, seletor_ligado, bolsista):
    identificar(client, "ana", ["auditor"])

    resposta = client.post(
        url("sequencia-de-convocacao", bolsista),
        {"texto": "AC", "regra_de_fim": "ENCERRA", "fundamento": "Item 10.5", "confirmar": "1"},
    )

    assert resposta.status_code in (403, 404)
    assert SequenciaDeConvocacao.objects.count() == 0


def test_a_transcricao_sem_fundamento_volta_ao_formulario(client, seletor_ligado, bolsista):
    """Achado da revisão: a conferência escondia o campo recusado."""
    identificar(client, "carlos", ["gestor"])

    pagina = client.post(
        url("sequencia-de-convocacao", bolsista),
        {"texto": "AC\nPPI", "regra_de_fim": "ENCERRA", "fundamento": ""},
    ).content.decode()

    assert 'name="fundamento"' in pagina and 'type="text"' in pagina
    assert "Registrar a sequência de" not in pagina


def test_desfazer_com_quantidade_invalida_volta_com_a_recusa(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])
    transcrever(client, bolsista, "AC\nPPI")
    conferencia = conferir_acrescimo(client, bolsista, 1)
    client.post(
        url("acrescimo-no-perfil", bolsista),
        {
            "quantidade": 1,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": "t-acr",
            "confirmar": "1",
            "leitura": leitura_de(conferencia),
        },
    )
    lote = AcrescimoDeVagas.objects.get().lote

    resposta = client.post(url("desfazer-lote", bolsista), {"lote": str(lote), "quantidade": "x"})

    assert resposta.status_code == 302


def test_a_chamada_externa_diz_data_invalida_e_falta_de_pessoa(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])

    invalida = client.post(
        url("chamada-externa", bolsista),
        {"lista": "", "inscricao": "x", "ato_em": "10/11/2026 14:00", "documento": "Site"},
    ).content.decode()
    sem_pessoa = client.post(
        url("chamada-externa", bolsista),
        {"lista": "", "inscricao": "", "ato_em": "2026-01-01T10:00", "documento": "Site"},
    ).content.decode()

    assert "não foi entendida" in invalida
    assert "Escolha quem foi chamado" in sem_pessoa


# --- Achados do percurso no navegador (homologação, passos 1 a 17) ------------------------------


def test_o_codigo_fora_do_quadro_nao_vira_conferencia_nem_repete_a_recusa(
    client, seletor_ligado, bolsista
):
    """O título dizia «Conferir a sequência de 2 posições», e a recusa aparecia duas vezes."""
    identificar(client, "carlos", ["gestor"])

    pagina = client.post(
        url("sequencia-de-convocacao", bolsista),
        {"texto": "AC\nPPIQ (Indígenas)", "regra_de_fim": "ENCERRA", "fundamento": "Item 10.5"},
    ).content.decode()

    assert "Conferir a sequência de" not in pagina
    assert "Transcrever a sequência de convocação</h1>" in pagina
    assert pagina.count("não nomeia nenhuma linha do quadro") == 1
    assert "Os códigos aceitos são" in pagina


def test_o_ato_volta_a_ocupacao_sem_ancora_que_esconda_a_mensagem(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])

    resposta = transcrever(client, bolsista, "AC\nPPI")

    assert resposta.status_code == 302
    assert resposta["Location"] == reverse(
        "interface:ocupacao", args=[bolsista["edital"].id, MARCO]
    )


def test_a_ocupacao_com_o_bloco_nao_repete_a_frase_da_097_em_cada_lista(
    client, seletor_ligado, bolsista
):
    identificar(client, "carlos", ["gestor"])

    pagina = client.get(
        reverse("interface:ocupacao", args=[bolsista["edital"].id, MARCO])
    ).content.decode()

    assert "Sequência de convocação" in pagina
    assert "a vaga acrescida é registrada no Perfil" not in pagina


def test_desfazer_uma_posicao_concorda_no_singular(client, seletor_ligado, bolsista):
    identificar(client, "carlos", ["gestor"])
    transcrever(client, bolsista, "AC\nPPI")
    conferencia = conferir_acrescimo(client, bolsista, 1)
    client.post(
        url("acrescimo-no-perfil", bolsista),
        {
            "quantidade": 1,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": "t-acr",
            "confirmar": "1",
            "leitura": leitura_de(conferencia),
        },
    )
    lote = AcrescimoDeVagas.objects.get().lote

    pagina = client.post(
        url("desfazer-lote", bolsista), {"lote": str(lote), "quantidade": "1", "chave": "t-d"}
    ).content.decode()

    assert "O acréscimo seguinte a consome" in pagina


def test_a_conferencia_da_chamada_externa_le_a_data_e_o_fundamento(
    client, seletor_ligado, bolsista
):
    """A data chegava crua («2026-12-10T16:22»), e o fundamento não aparecia (contrato da tela)."""
    from django.utils import timezone

    identificar(client, "carlos", ["gestor"])
    na_ampla, _, _ = selectors.progrediram_em_ordem(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    # O instante inteiro, com microssegundos: truncado ao segundo, ele caía antes da publicação
    # que a fixture acabou de fazer, no mesmo segundo, e a recusa era a da data anterior.
    agora = timezone.localtime(timezone.now())

    pagina = client.post(
        url("chamada-externa", bolsista),
        {
            "lista": "",
            "inscricao": str(chave_da_inscricao(na_ampla[0])),
            "ato_em": agora.replace(tzinfo=None).isoformat(),
            "documento": "Edital de convocação 1/2026",
            "fundamento": "Vaga surgida pela ordem vigente",
        },
    ).content.decode()

    assert "Registrar a chamada de" in pagina
    assert agora.strftime("%d/%m/%Y %H:%M") in pagina
    assert agora.strftime("%Y-%m-%dT") not in pagina.split('name="confirmar"')[0]
    assert "<dd>Vaga surgida pela ordem vigente</dd>" in pagina
    assert "Nada será enviado a" in pagina


@pytest.fixture
def publicada(db, gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    from tests.fixtures.sorteio import LISTA_PCD

    return montar_bolsista(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        prefixo="184p",
        sequencia={"positions": [None, LISTA_PCD, None, LISTA_PPI], "endRule": "RESTART"},
    )


def test_a_sequencia_publicada_nao_abre_o_formulario_de_substituir(
    client, seletor_ligado, publicada
):
    """O endereço abria «Substituir a sequência», preenchido com a publicada; a recusa vinha no
    clique. Desde a `225` ela aponta a Retificação, que passou a ter o campo (FR-8631)."""
    identificar(client, "carlos", ["gestor"])

    resposta = client.get(url("sequencia-de-convocacao", publicada), follow=True)

    pagina = resposta.content.decode()
    assert resposta.redirect_chain
    assert "Substituir a sequência de convocação</h1>" not in pagina
    assert "não se transcreve nem se substitui outra" in pagina
    assert "retifique o Edital" in pagina


def test_o_formulario_da_chamada_externa_nao_oferece_quem_ja_foi_chamado(
    client, seletor_ligado, bolsista, gestor
):
    """Pedido do usuário: o formulário listava quem já tinha chamada no Perfil, e só o clique
    final recusava. A escolha usa o critério do ato (`chamadas_do_perfil`), e o ato continua
    recusando — o formulário filtrado não é a única barreira."""
    from django.utils import timezone

    identificar(client, "carlos", ["gestor"])
    transcrever(client, bolsista, "AC\nPPI")
    conferencia = conferir_acrescimo(client, bolsista, 1)
    client.post(
        url("acrescimo-no-perfil", bolsista),
        {
            "quantidade": 1,
            "origem": "Memorando 12/2026",
            "fundamento": "Bolsa disponível",
            "chave": "t-acr",
            "confirmar": "1",
            "leitura": leitura_de(conferencia),
        },
    )
    na_ampla, _, _ = selectors.progrediram_em_ordem(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO, lista_id=None
    )
    chamada = chave_da_inscricao(na_ampla[0])
    outra = chave_da_inscricao(na_ampla[1])
    convocar(
        actor=gestor,
        processo_id=bolsista["processo"].id,
        edital_id=bolsista["edital"].id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        inscricao_id=chamada,
        fundamento="Item 10.5",
        idempotency_key="t-chama-ampla",
        correlation_id="teste-184",
    )

    formulario = client.get(url("chamada-externa", bolsista)).content.decode()
    na_ppi = client.get(
        url("chamada-externa", bolsista), {"lista": str(LISTA_PPI)}
    ).content.decode()

    assert f'value="{chamada}"' not in formulario
    assert f'value="{outra}"' in formulario
    assert "1ª — " not in formulario, "a posição é a da ordem, e não a da lista filtrada"
    assert f'value="{chamada}"' not in na_ppi
    assert "Quem já tem chamada neste Perfil não aparece" in formulario

    agora = timezone.localtime(timezone.now()).replace(tzinfo=None).isoformat()
    dados = {
        "lista": "",
        "inscricao": str(chamada),
        "ato_em": agora,
        "documento": "Edital de convocação 1/2026",
        "fundamento": "Item 10.5",
        "chave": "t-externa-dup",
        "confirmar": "1",
    }
    antes = convocacao.chamadas_do_perfil(
        edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
    )
    resposta = client.post(url("chamada-externa", bolsista), dados)

    corpo = resposta.content.decode()
    assert resposta.status_code == 200, resposta.status_code
    assert "tem convocação neste recorte aguardando desfecho" in corpo
    assert (
        convocacao.chamadas_do_perfil(
            edital=bolsista["edital"], perfil_id=PROFILE_ID, marco_id=MARCO
        )
        == antes
    )
