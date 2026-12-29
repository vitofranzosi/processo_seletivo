"""O texto da comissão para depois da vaga confirmada: escrever, ler, mudar e retirar (241, US3)."""

import re
from types import SimpleNamespace
from uuid import uuid4

import pytest
from django.core import mail
from django.test import Client
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.application import depois_da_vaga as nucleo
from processo_seletivo.convocacao.models import TextoDepoisDaVaga
from processo_seletivo.portal import atendimento
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application import selectors
from processo_seletivo.shared.api.problems import DomainError
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.corte import MARCO
from tests.interface.conftest import identificar
from tests.interface.test_portal_atendimento import abrir, texto

pytestmark = pytest.mark.django_db(transaction=True)

PASSO = "Até 10/01 você recebe por e-mail o termo de compromisso para assinar."
OUTRO = "O termo já foi enviado. Assine até 15/01."
ORIENTACAO = "Orientação da comissão"


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


@pytest.fixture
def aceito(fx):
    return jornada.montar("externo-aceito", fx)


@pytest.fixture
def carlos(client, seletor_ligado):
    identificar(client, "carlos", ["gestor"])
    return client


def rota(cenario):
    return reverse("interface:depois-da-vaga", args=[cenario.edital.id, MARCO])


def campo(pagina, nome):
    return re.search(rf'name="{nome}" value="([^"]*)"', pagina).group(1)


def escrever(client, cenario, conteudo, **dados):
    """Pela tela: abre, preenche e salva, com o `lido` e a chave que a página trouxe."""
    with cenario.relogio():
        pagina = client.get(rota(cenario)).content.decode()
        corpo = {n: campo(pagina, n) for n in ("lista", "chave", "lido", "lido_de_todos")}
        return client.post(rota(cenario), {**corpo, "texto": conteudo, **dados})


def no_portal(cenario):
    return abrir(Client(), cenario, "convocacao")


def test_quem_ja_tinha_a_vaga_confirmada_le_o_texto(carlos, aceito):
    """FR-14309, FR-14312, SC-7703: o aceite é anterior ao texto."""
    antes = no_portal(aceito)
    assert ORIENTACAO not in antes and '<details class="trecho-do-edital" open>' in antes

    resposta = escrever(carlos, aceito, PASSO)
    assert resposta.status_code == 302

    pagina = no_portal(aceito)
    lido = texto(pagina)
    assert PASSO in lido and "Publicada em" in lido
    assert lido.index(PASSO) < lido.index("O que o Edital diz em")
    assert '<details class="trecho-do-edital">' in pagina, "com a resposta dita, ele se recolhe"
    assert atendimento.AINDA_COM_DUVIDA in lido and atendimento.SE_O_EDITAL_NAO_DISSER not in lido
    assert "Esta confirmação ainda não é a matrícula" in lido


def test_a_convocacao_da_gestao_diz_se_ha_texto_e_leva_a_ele(carlos, aceito):
    """FR-14315."""
    convocacao = reverse("interface:convocacao", args=[aceito.edital.id, MARCO])
    with aceito.relogio():
        antes = carlos.get(convocacao).content.decode()
    assert rota(aceito) in antes and "Escrever o próximo passo" in antes
    escrever(carlos, aceito, PASSO)
    with aceito.relogio():
        depois = texto(carlos.get(convocacao).content.decode())
    assert "Texto para depois da vaga confirmada publicado." in depois
    assert "Ver ou mudar o texto" in depois and "Escrever o próximo passo" not in depois


def test_atualizar_grava_outro_e_apagar_retira(carlos, aceito):
    """FR-14310: vale o último, e os anteriores continuam gravados."""
    escrever(carlos, aceito, PASSO)
    escrever(carlos, aceito, OUTRO)
    lido = texto(no_portal(aceito))
    assert OUTRO in lido and PASSO not in lido

    escrever(carlos, aceito, "  \n ")
    assert ORIENTACAO not in no_portal(aceito)
    assert list(
        TextoDepoisDaVaga.objects.order_by("criado_em").values_list("texto", flat=True)
    ) == [
        PASSO,
        OUTRO,
        "",
    ]
    assert RegistroAuditoria.objects.filter(operation=nucleo.ESCREVER).count() == 3


@pytest.mark.parametrize(
    ("primeiro", "segundo", "frase"),
    [
        ("", "", "Escreva o que acontece"),
        (PASSO, PASSO, "Este já é o texto publicado"),
        ("", "a" * 2001, "o limite é 2000"),
    ],
)
def test_o_que_nao_muda_nada_ou_passa_do_limite_e_recusado(
    carlos, aceito, primeiro, segundo, frase
):
    if primeiro:
        escrever(carlos, aceito, primeiro)
    antes = TextoDepoisDaVaga.objects.count()
    resposta = escrever(carlos, aceito, segundo)
    assert resposta.status_code == 422 and frase in resposta.content.decode()
    assert segundo in resposta.content.decode(), "o que a pessoa escreveu continua no campo"
    assert TextoDepoisDaVaga.objects.count() == antes


def test_quem_escreve_sobre_texto_que_mudou_e_avisado(carlos, aceito):
    """FR-14310: a tela aberta antes não apaga o que outra pessoa publicou."""
    escrever(carlos, aceito, PASSO)
    resposta = escrever(carlos, aceito, OUTRO, lido="")
    pagina = resposta.content.decode()
    assert resposta.status_code == 409 and "Outra pessoa mudou este texto" in pagina
    assert OUTRO in pagina and PASSO in pagina, "o de quem escreveu e o publicado, os dois"
    assert PASSO in texto(no_portal(aceito))


def test_a_repeticao_da_mesma_chave_nao_grava_de_novo(carlos, aceito):
    chave = uuid4().hex
    escrever(carlos, aceito, PASSO, chave=chave, lido="")
    resposta = escrever(carlos, aceito, PASSO, chave=chave, lido="")
    assert resposta.status_code == 302
    assert TextoDepoisDaVaga.objects.count() == 1


def test_vale_em_todos_os_perfis_e_a_tela_diz_quantos_substitui(carlos, aceito, monkeypatch):
    """FR-14311."""
    novo = str(uuid4())
    versao = selectors.effective_version(edital_id=aceito.edital.id)
    perfis = [*versao.content["profiles"], {**versao.content["profiles"][0], "id": novo}]
    com_dois = SimpleNamespace(content={**versao.content, "profiles": perfis})
    monkeypatch.setattr(nucleo, "effective_version", lambda **_: com_dois)
    monkeypatch.setattr(selectors, "effective_version", lambda **_: com_dois)

    escrever(carlos, aceito, PASSO, em_todos="1")
    assert nucleo.vigente(aceito.edital.id, novo).texto == PASSO
    with aceito.relogio():
        pagina = carlos.get(rota(aceito)).content.decode()
    assert "no outro Perfil deste Edital (1). Substitui o texto que já existe em 1" in pagina

    escrever(carlos, aceito, OUTRO)
    assert nucleo.vigente(aceito.edital.id, novo).texto == PASSO, "sem a marca, só o do Perfil"


def test_so_quem_teve_a_vaga_confirmada_le(carlos, fx):
    """FR-14313: a quem ainda responde, o texto pareceria dar a vaga por certa."""
    aberta = jornada.montar("externo", fx)
    escrever(carlos, aberta, PASSO)
    assert PASSO not in no_portal(aberta)


def test_ninguem_recebe_email(carlos, aceito):
    """FR-14313."""
    avisos, enviados = Aviso.objects.count(), len(mail.outbox)
    escrever(carlos, aceito, PASSO)
    assert (Aviso.objects.count(), len(mail.outbox)) == (avisos, enviados)


def test_a_tela_mostra_o_que_o_edital_ja_diz(carlos, aceito):
    """FR-14314."""
    with aceito.relogio():
        pagina = texto(carlos.get(rota(aceito)).content.decode())
    assert "Menores de idade comparecem com o responsável legal." in pagina
    assert "O texto não muda o Edital" in pagina and "não cite nome nem dado" in pagina
    assert "Ninguém recebe e-mail por isso" in pagina


def test_o_texto_sai_escapado_e_o_endereco_vira_link(carlos, aceito):
    escrever(carlos, aceito, "Acesse https://ava.exemplo.test\n\n<script>alert(1)</script>")
    pagina = no_portal(aceito)
    assert "<script>alert" not in pagina and "&lt;script&gt;" in pagina
    assert 'href="https://ava.exemplo.test"' in pagina


@pytest.mark.parametrize("papel", ["avaliador", "auditor"])
def test_quem_nao_gere_a_comissao_nao_escreve(client, seletor_ligado, aceito, papel):
    identificar(client, "outra", [papel])
    with aceito.relogio():
        assert client.get(rota(aceito)).status_code in (403, 404)
        resposta = client.post(rota(aceito), {"texto": PASSO, "chave": uuid4().hex, "lido": ""})
    assert resposta.status_code in (403, 404)
    assert not TextoDepoisDaVaga.objects.exists()


def test_o_comando_recusa_o_perfil_de_fora_e_o_edital_cancelado(aceito, fx):
    comum = {
        "actor": fx.gestor,
        "processo_id": aceito.edital.processo_id,
        "edital_id": aceito.edital.id,
        "texto": PASSO,
        "lido": "",
        "correlation_id": "241",
    }
    with aceito.relogio(), pytest.raises(DomainError) as fora:
        nucleo.escrever(**comum, perfil_id=uuid4(), idempotency_key="241-fora")
    assert fora.value.status == 404
    Edital.objects.filter(pk=aceito.edital.pk).update(status=Edital.Status.CANCELADO)
    with aceito.relogio(), pytest.raises(DomainError) as cancelado:
        nucleo.escrever(
            **comum, perfil_id=aceito.convocacao.perfil_id, idempotency_key="241-cancelado"
        )
    assert cancelado.value.code == "invalid_state"
    assert not TextoDepoisDaVaga.objects.exists()


def test_encerrado_o_processo_o_texto_fica_e_nao_muda(carlos, aceito):
    escrever(carlos, aceito, PASSO)
    ProcessoSeletivo.objects.filter(pk=aceito.edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    with aceito.relogio():
        corpo = {"texto": OUTRO, "chave": uuid4().hex, "lido": ""}
        assert carlos.post(rota(aceito), corpo).status_code == 409
    assert PASSO in texto(no_portal(aceito))


def test_cancelado_o_edital_o_texto_nao_aparece(carlos, aceito):
    escrever(carlos, aceito, PASSO)
    Edital.objects.filter(pk=aceito.edital.pk).update(status=Edital.Status.CANCELADO)
    assert PASSO not in no_portal(aceito)


def test_o_conflito_mostra_o_que_a_outra_pessoa_publicou(carlos, aceito):
    """FR-14310: sem ver o texto, o segundo clique o apagaria às cegas."""
    escrever(carlos, aceito, OUTRO)
    pagina = escrever(carlos, aceito, "O meu texto.", lido="").content.decode()
    assert OUTRO in re.search(r"Publicado em.*?<form", pagina, re.S).group(0)
    assert ">O meu texto.</textarea>" in pagina


def test_em_todos_nao_substitui_o_que_mudou_noutro_perfil(carlos, aceito):
    """FR-14310, FR-14311: a tela disse quantos textos trocaria, e o número já é outro."""
    resposta = escrever(carlos, aceito, PASSO, em_todos="1", lido_de_todos="antes")
    assert resposta.status_code == 409
    assert "O texto de outro Perfil mudou" in resposta.content.decode()
    assert not TextoDepoisDaVaga.objects.exists()
    assert escrever(carlos, aceito, PASSO, lido_de_todos="antes").status_code == 302


@pytest.mark.parametrize("com_texto", [True, False])
def test_encerrado_o_processo_nada_se_oferece_escrever(carlos, aceito, com_texto):
    if com_texto:
        escrever(carlos, aceito, OUTRO)
    ProcessoSeletivo.objects.filter(pk=aceito.edital.processo_id).update(
        status=ProcessoSeletivo.Status.ENCERRADO
    )
    with aceito.relogio():
        convocacao = carlos.get(
            reverse("interface:convocacao", args=[aceito.edital.id, MARCO])
        ).content.decode()
        pagina = carlos.get(rota(aceito)).content.decode()
    assert "Escrever o próximo passo" not in convocacao
    assert (rota(aceito) in convocacao) is com_texto
    assert "<textarea" not in pagina and (OUTRO in pagina) is com_texto


def test_a_trilha_diz_o_ato_em_portugues():
    from processo_seletivo.interface.views import OPERACOES

    assert OPERACOES[nucleo.ESCREVER].startswith("Texto para depois da vaga")
