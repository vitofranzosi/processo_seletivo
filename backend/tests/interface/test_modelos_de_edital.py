"""As telas da biblioteca de Modelos de Edital (188, contracts/telas.md).

O elaborador entra pelo seletor, como em toda tela da composição; a curadora, pela entrada
institucional do provedor simulado, como a Administradora da `170` — o papel dela só existe por
vínculo institucional. Os casos percorrem o que só a tela prova: o que a biblioteca promete, o
destino que viaja no endereço, a aplicabilidade antes de gravar, o banner do derivado e as recusas.
"""

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.editais.application import modelos as servico
from processo_seletivo.editais.models.modelos import ModeloDeEdital
from processo_seletivo.seguranca.acessos import ADMINISTRADOR_INSTITUCIONAL, ESCOPO_INSTITUCIONAL
from tests.fixtures import provedor_simulado
from tests.fixtures.modelos_de_edital import aplicar, disponibilizar
from tests.interface.conftest import identificar
from tests.seguranca.apoio import entrar, pessoa, vincular

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

BIBLIOTECA = reverse("interface:modelos-de-edital")


@pytest.fixture
def provedor(settings):
    provedor_simulado.limpar()
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = provedor_simulado.CAMINHO
    yield provedor_simulado
    provedor_simulado.limpar()


@pytest.fixture
def curadoria(client, provedor):
    """A Administradora institucional, com a sessão institucional aberta neste cliente."""
    vincular(
        pessoa("ines", nome="Inês Institucional"), ESCOPO_INSTITUCIONAL, ADMINISTRADOR_INSTITUCIONAL
    )
    assert entrar(client, "ines", nome="Inês Institucional").status_code == 302
    return client


@pytest.fixture
def modelo(curadora, base_rica):
    return disponibilizar(curadora, base_rica)


def entrar_no_campus(client):
    identificar(client, "elaboradora-a", ["elaborador"], escopo="campus-a")


def detalhe(modelo, edital=None):
    endereco = reverse("interface:modelo-de-edital", args=[modelo.id])
    return f"{endereco}?edital={edital.id}" if edital is not None else endereco


# ---- a biblioteca --------------------------------------------------------------------------------


def test_a_biblioteca_mostra_o_cartao_com_o_que_o_conteudo_diz(
    client, seletor_ligado, modelo, campus
):
    entrar_no_campus(client)

    pagina = client.get(BIBLIOTECA).content.decode()

    assert "Ingresso por sorteio" in pagina
    assert "Sorteio" in pagina
    assert "Estudantes" in pagina
    assert "Edital 01/2026 — Cefor" in pagina
    # Nenhum termo técnico na listagem (UX-1121).
    for termo in ("hash", "schema", "snapshot", "sha256", str(modelo.versao_id)):
        assert termo not in pagina.lower()


def test_a_busca_e_o_filtro(client, seletor_ligado, modelo, campus):
    entrar_no_campus(client)
    assert "Ingresso por sorteio" in client.get(BIBLIOTECA, {"busca": "SORTEIO"}).content.decode()
    vazio = client.get(BIBLIOTECA, {"categoria": "BOLSISTAS"}).content.decode()
    assert "Ingresso por sorteio" not in vazio
    assert "Nenhum modelo corresponde" in vazio


def test_a_biblioteca_vazia_diz_o_que_fazer(client, seletor_ligado, campus):
    entrar_no_campus(client)
    pagina = client.get(BIBLIOTECA).content.decode()
    assert "ainda não disponibilizou modelos" in pagina
    assert "Edital anterior" in pagina


def test_sem_elaborar_nem_curar_a_biblioteca_recusa(client, seletor_ligado):
    identificar(client, "auditora", ["auditor"])
    assert client.get(BIBLIOTECA).status_code == 403


def test_o_item_da_barra_aparece_a_quem_elabora(client, seletor_ligado, campus):
    entrar_no_campus(client)
    assert f'href="{BIBLIOTECA}"' in client.get(BIBLIOTECA).content.decode()


# ---- o detalhe -----------------------------------------------------------------------------------


def test_o_detalhe_sem_destino_diz_como_usar(client, seletor_ligado, modelo, campus):
    entrar_no_campus(client)
    pagina = client.get(detalhe(modelo)).content.decode()
    assert "Quando usar" in pagina
    assert "O que você revisa" in pagina
    assert "sem a extração" in pagina
    assert "Partir de um modelo da instituição" in pagina
    assert "Usar este modelo" not in pagina
    assert reverse("public-document", args=[modelo.versao.source_publication_id]) in pagina


def test_o_detalhe_com_destino_mostra_a_aplicabilidade_sem_gravar(
    client, seletor_ligado, modelo, campus
):
    alvo, _ = campus
    entrar_no_campus(client)
    antes = RegistroAuditoria.objects.count()

    pagina = client.get(detalhe(modelo, alvo)).content.decode()

    assert "Pode ser usado neste Edital" in pagina
    assert "Usar este modelo" in pagina
    assert RegistroAuditoria.objects.count() == antes
    alvo.refresh_from_db()
    assert servico.rascunho_vazio(alvo)


def test_o_destino_de_outra_unidade_responde_404(client, seletor_ligado, modelo, vazio_do_cefor):
    entrar_no_campus(client)
    assert client.get(detalhe(modelo, vazio_do_cefor)).status_code == 404


def test_modelo_descontinuado_responde_404_a_quem_elabora(
    client, seletor_ligado, modelo, curadora, campus
):
    servico.descontinuar(actor=curadora, modelo_id=modelo.id, expected_revision=1)
    entrar_no_campus(client)
    assert client.get(detalhe(modelo)).status_code == 404


# ---- aplicar pela tela ---------------------------------------------------------------------------


def test_aplicar_pela_tela_leva_a_composicao_com_o_banner(client, seletor_ligado, modelo, campus):
    alvo, _ = campus
    entrar_no_campus(client)

    resposta = client.post(
        reverse("interface:modelo-de-edital-aplicar", args=[modelo.id]),
        {"edital": alvo.id, "chave_idempotencia": "ui-aplicar-0001"},
    )

    composicao = reverse("interface:compor-etapa", args=[alvo.id, "identificacao"])
    assert resposta.status_code == 302
    assert resposta["Location"] == f"{composicao}?salvo=modelo"
    pagina = client.get(resposta["Location"]).content.decode()
    assert "iniciado a partir do modelo “Ingresso por sorteio”" in pagina
    assert "da unidade Cefor" in pagina
    assert "Vagas" in pagina and "Datas do cronograma" in pagina
    assert reverse("interface:compor-etapa", args=[alvo.id, "cronograma"]) in pagina
    # Nenhum link para a gestão do Edital-base (FR-9034).
    base = modelo.versao.edital
    assert reverse("interface:detalhe", args=[base.id]) not in pagina
    assert reverse("interface:compor-etapa", args=[base.id, "perfis"]) not in pagina


def test_rascunho_cheio_pede_confirmacao_pela_tela(client, seletor_ligado, modelo, campus):
    alvo, ator = campus
    aplicar(modelo, alvo, ator)
    entrar_no_campus(client)
    endereco = reverse("interface:modelo-de-edital-aplicar", args=[modelo.id])

    pagina = client.post(endereco, {"edital": alvo.id, "chave_idempotencia": "ui-aplicar-0002"})

    assert pagina.status_code == 200
    assert "Substituir o que está no Edital?" in pagina.content.decode()
    confirmada = client.post(
        endereco,
        {"edital": alvo.id, "chave_idempotencia": "ui-aplicar-0002", "confirmar_troca": "1"},
    )
    assert confirmada.status_code == 302


def test_o_quarto_ponto_de_partida(client, seletor_ligado, campus):
    alvo, _ = campus
    entrar_no_campus(client)
    pagina = client.get(
        reverse("interface:compor-etapa", args=[alvo.id, "identificacao"])
    ).content.decode()
    assert "Partir de um modelo da instituição" in pagina
    assert f"{BIBLIOTECA}?edital={alvo.id}" in pagina


def test_o_banner_do_reaproveitamento_continua_o_de_sempre(
    client, seletor_ligado, base_rica, vazio_do_cefor
):
    """SC-3128: quem parte de Edital anterior vê o aviso do `023`, e não o do modelo."""
    from processo_seletivo.editais.application.reaproveitamento import reaproveitar_edital
    from tests.conftest import ator_institucional

    reaproveitar_edital(
        actor=ator_institucional("preparadora", "edital:elaborar"),
        edital_id=vazio_do_cefor.id,
        origem_id=base_rica.id,
        expected_revision=vazio_do_cefor.revision,
        idempotency_key="ui-reapr-0001",
    )
    identificar(client, "preparadora", ["elaborador"])
    pagina = client.get(
        reverse("interface:compor-etapa", args=[vazio_do_cefor.id, "perfis"])
    ).content.decode()
    assert "Este Edital foi iniciado a partir do Edital 01/2026" in pagina
    assert "a partir do modelo" not in pagina


# ---- curadoria pela tela -------------------------------------------------------------------------


def test_a_curadora_disponibiliza_pela_tela(curadoria, base_rica):
    formulario = curadoria.get(reverse("interface:modelo-de-edital-disponibilizar"))
    assert "Edital 01/2026" in formulario.content.decode()

    resposta = curadoria.post(
        reverse("interface:modelo-de-edital-disponibilizar"),
        {
            "edital": base_rica.id,
            "nome": "Seleção por sorteio",
            "finalidade": "Curso técnico com sorteio.",
            "categoria": "ESTUDANTES",
            "chave_idempotencia": "ui-disp-0001",
        },
    )

    assert resposta.status_code == 302
    assert ModeloDeEdital.objects.get().nome == "Seleção por sorteio"
    pagina = curadoria.get(resposta["Location"]).content.decode()
    assert "Modelo disponibilizado" in pagina
    assert "Disponibilizar modelo" in pagina


def test_a_curadora_edita_e_descontinua_pela_tela(curadoria, modelo):
    editado = curadoria.post(
        reverse("interface:modelo-de-edital-editar", args=[modelo.id]),
        {"nome": "Novo nome", "finalidade": modelo.finalidade, "categoria": "OUTRAS", "revisao": 1},
    )
    assert editado.status_code == 302
    descontinuado = curadoria.post(
        reverse("interface:modelo-de-edital-descontinuar", args=[modelo.id]), {"revisao": 2}
    )
    assert descontinuado.status_code == 302
    pagina = curadoria.get(BIBLIOTECA).content.decode()
    assert "Fora da biblioteca" in pagina
    assert "Novo nome" in pagina


def test_revisao_obsoleta_volta_com_a_mensagem(curadoria, modelo):
    resposta = curadoria.post(
        reverse("interface:modelo-de-edital-descontinuar", args=[modelo.id]), {"revisao": 7}
    )
    assert resposta.status_code == 412
    assert "obsoleta" in resposta.content.decode()


def test_quem_elabora_nao_cura_pela_tela(client, seletor_ligado, modelo, campus):
    entrar_no_campus(client)
    assert client.get(reverse("interface:modelo-de-edital-disponibilizar")).status_code == 403
    assert (
        client.post(
            reverse("interface:modelo-de-edital-descontinuar", args=[modelo.id]), {"revisao": 1}
        ).status_code
        == 403
    )
    assert "Disponibilizar modelo" not in client.get(BIBLIOTECA).content.decode()


def test_a_trilha_do_derivado_diz_o_modelo_em_palavras(client, seletor_ligado, modelo, campus):
    """FR-9048: qual modelo e de onde, sem o identificador cru da versão."""
    alvo, ator = campus
    aplicar(modelo, alvo, ator)
    identificar(client, "auditora-a", ["auditor"], escopo="campus-a")

    pagina = client.get(reverse("interface:auditoria", args=[alvo.id])).content.decode()

    assert "Criação a partir de modelo da instituição" in pagina
    assert "a partir do modelo “Ingresso por sorteio”, Edital 01/2026 da unidade Cefor" in pagina


# ---- achados da revisão de código do #605 --------------------------------------------------------


@pytest.mark.parametrize("onde", ["biblioteca", "detalhe", "aplicar"])
def test_edital_malformado_responde_404_e_nao_500(client, seletor_ligado, modelo, campus, onde):
    entrar_no_campus(client)
    if onde == "biblioteca":
        resposta = client.get(BIBLIOTECA, {"edital": "nao-e-uuid"})
    elif onde == "detalhe":
        resposta = client.get(
            reverse("interface:modelo-de-edital", args=[modelo.id]), {"edital": "nao-e-uuid"}
        )
    else:
        resposta = client.post(
            reverse("interface:modelo-de-edital-aplicar", args=[modelo.id]),
            {"edital": "nao-e-uuid", "chave_idempotencia": "ui-malformado-0001"},
        )
    assert resposta.status_code == 404


def test_revisao_obsoleta_nao_substitui_o_que_a_pessoa_nao_viu(
    client, seletor_ligado, modelo, campus
):
    alvo, ator = campus
    entrar_no_campus(client)
    vista = alvo.revision
    aplicar(modelo, alvo, ator)  # alguém compôs o rascunho depois da leitura

    resposta = client.post(
        reverse("interface:modelo-de-edital-aplicar", args=[modelo.id]),
        {
            "edital": alvo.id,
            "revisao": vista,
            "confirmar_troca": "1",
            "chave_idempotencia": "ui-obsoleta-0001",
        },
    )

    assert resposta.status_code == 412
    assert "obsoleta" in resposta.content.decode()
    assert (
        RegistroAuditoria.objects.filter(aggregate_id=alvo.id, operation=servico.APLICAR).count()
        == 1
    )


def test_o_cartao_nao_aparece_quando_o_processo_nao_aceita_mudanca(
    client, seletor_ligado, campus, monkeypatch
):
    from processo_seletivo.interface import importacao

    monkeypatch.setattr(importacao, "processo_aceita_mudancas", lambda edital: False)
    alvo, _ = campus
    entrar_no_campus(client)
    pagina = client.get(
        reverse("interface:compor-etapa", args=[alvo.id, "identificacao"])
    ).content.decode()
    assert "Partir de um modelo da instituição" not in pagina


# ---- refinamentos de UX da revisão do #605 -------------------------------------------------


def test_o_aviso_abre_so_o_que_e_da_etapa_e_recolhe_o_resto(client, seletor_ligado, modelo, campus):
    alvo, ator = campus
    aplicar(modelo, alvo, ator)
    entrar_no_campus(client)

    cronograma = client.get(
        reverse("interface:compor-etapa", args=[alvo.id, "cronograma"])
    ).content.decode()
    aberto, recolhido = cronograma.split('<details class="revisar-tudo">', 1)
    recolhido = recolhido.split("</details>", 1)[0]

    assert "Nesta etapa:" in aberto
    assert "Datas do cronograma" in aberto
    assert "Datas do cronograma" not in recolhido
    assert "Vagas" in recolhido
    # Trocar de origem substitui o rascunho: só na Identificação.
    assert "Escolher outro modelo" not in cronograma
    identificacao = client.get(
        reverse("interface:compor-etapa", args=[alvo.id, "identificacao"])
    ).content.decode()
    assert "Escolher outro modelo" in identificacao


def test_o_botao_diz_substituir_quando_o_rascunho_tem_conteudo(
    client, seletor_ligado, modelo, campus
):
    alvo, ator = campus
    entrar_no_campus(client)
    vazio = client.get(detalhe(modelo, alvo)).content.decode()
    assert "Usar este modelo" in vazio
    assert "Substituir pelo modelo" not in vazio

    aplicar(modelo, alvo, ator)
    cheio = client.get(detalhe(modelo, alvo)).content.decode()
    assert "Substituir pelo modelo…" in cheio
    assert "Usar este modelo</button>" not in cheio


def test_o_que_vem_nao_lista_o_que_e_zero(client, seletor_ligado, modelo, campus, monkeypatch):
    from processo_seletivo.editais.domain import modelos as dominio

    original = dominio.resumo_do_conteudo

    def sem_anexos(conteudo):
        return {**original(conteudo), "anexos": 0}

    monkeypatch.setattr(dominio, "resumo_do_conteudo", sem_anexos)
    entrar_no_campus(client)
    pagina = client.get(detalhe(modelo)).content.decode()
    o_que_vem = pagina.split('<ul class="o-que-vem">', 1)[1].split("</ul>", 1)[0]
    assert "anexo" not in o_que_vem
    assert "Perfil de vaga" in o_que_vem


def test_o_cartao_tem_um_alvo_so_e_o_destino_em_tom_de_informacao(
    client, seletor_ligado, modelo, campus
):
    alvo, _ = campus
    entrar_no_campus(client)
    pagina = client.get(BIBLIOTECA, {"edital": alvo.id}).content.decode()
    assert "Conhecer o modelo" not in pagina
    assert 'class="destino-do-modelo"' in pagina
    assert pagina.count(f'href="{detalhe(modelo, alvo)}"') == 1


def test_o_detalhe_abre_pela_finalidade_e_separa_a_classificacao(
    client, seletor_ligado, modelo, campus
):
    entrar_no_campus(client)
    pagina = client.get(detalhe(modelo)).content.decode()
    assert '<p class="finalidade-do-modelo"><strong>Quando usar:</strong>' in pagina
    sintese = pagina.split('<ol class="sintese-das-etapas">', 1)[1]
    lista, depois = sintese.split("</ol>", 1)
    assert "Classificação" not in lista
    assert "Ao final, a classificação é por sorteio." in depois
