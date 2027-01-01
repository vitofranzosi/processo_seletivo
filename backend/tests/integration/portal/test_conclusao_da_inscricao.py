"""A tela de conclusão diz o que aconteceu e o que vem depois, e a prova continua inteira (282)."""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, identificar, informar
from tests.fixtures.comissao import sem_imutabilidade_da_enviada
from tests.fixtures.jornada_de_inscricao import Pessoa
from tests.fixtures.publicacao import encerrar_inscricoes, retify
from tests.integration.inscricoes.test_fatos_congelados import (
    NASCIMENTO,
    OUTRO,
    PERFIL_DOCENTE,
    declarar_fato,
    enviar,
    pronta,
)
from tests.interface.test_fluxo import texto_de_pdf_bytes

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def partes(corpo):
    """O que se vê de saída, e o que vem recolhido."""
    topo, prova = corpo.split('<details class="comprovante-completo"')
    return _texto(topo), _texto(prova)


def _texto(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


@pytest.fixture
def enviada(client, selecao, candidatos_registrados):
    inscricao = enviar(pronta(selecao))
    identificar(client, MARIA)
    return inscricao


def abrir(client, inscricao):
    return client.get(reverse("portal:comprovante", args=[inscricao.id])).content.decode()


def acrescentar_evento(api_client, edital, nome, inicio, *, suffix="evento"):
    retify(
        api_client,
        edital,
        [
            {
                "targetPath": "/schedule/-",
                "operation": "ADD",
                "newValue": {
                    "id": "00000000-0000-0000-0000-0000000005e1",
                    "type": "Resultado",
                    "description": nome,
                    "startAt": inicio.isoformat(),
                    "endAt": None,
                    "order": 9,
                    "status": "PLANEJADO",
                    "isRegistrationPeriod": False,
                },
            }
        ],
        suffix=suffix,
    )


def test_o_essencial_vem_antes_da_prova(client, enviada):
    topo, prova = partes(abrir(client, enviada))

    for dito in (
        "Sua inscrição foi enviada",
        "Professor de Informática",
        "Campus Serra",
        "Processo Seletivo 2026 · Edital 01/2026",
        enviada.protocolo,
        "Ampla concorrência",
        f"{timezone.localtime(enviada.submitted_at):%d/%m/%Y}",
        "Baixar comprovante em PDF",
        "Acompanhar minha inscrição",
        "O que acontece agora",
    ):
        assert dito in topo, dito
    for recolhido in ("SHA-256", "Código de verificação", "rg.pdf", "CPF"):
        assert recolhido in prova and recolhido not in topo, recolhido


def test_a_tela_nao_sugere_aprovacao(client, enviada):
    topo, _ = partes(abrir(client, enviada))

    assert "Enviar a inscrição não garante a vaga." in topo
    for promessa in ("aprovad", "selecionad", "classificad", "parabéns", "deferid", "garantida"):
        assert promessa not in topo.casefold(), promessa


def test_a_proxima_data_e_a_do_edital_em_vigor(client, api_client, selecao, enviada):
    assert "Próxima data" not in _texto(abrir(client, enviada)), "sem data adiante, nada se inventa"
    quando = timezone.localtime() + timedelta(days=20)
    acrescentar_evento(api_client, selecao, "Publicação dos inscritos", quando)

    topo, _ = partes(abrir(client, enviada))

    assert f"Próxima data, {quando:%d/%m/%Y}: Publicação dos inscritos" in topo


def test_quem_volta_depois_nao_le_uma_data_que_ja_passou(client, api_client, selecao, enviada):
    acrescentar_evento(
        api_client, selecao, "Publicação dos inscritos", timezone.now() - timedelta(hours=1)
    )
    encerrar_inscricoes(api_client, selecao, timezone.now() - timedelta(hours=2))

    topo, _ = partes(abrir(client, enviada))

    assert "Sua inscrição foi enviada" in topo
    assert "Próxima data" not in topo


def test_os_dados_exigidos_entram_no_comprovante_e_no_codigo(
    client, api_client, selecao, candidatos_registrados
):
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "DATA", sufixo="a")
    declarar_fato(api_client, selecao, OUTRO, "MESES", "INTEIRO", sufixo="b")
    inscricao = enviar(pronta(selecao), {NASCIMENTO: "1990-05-20", OUTRO: "0"})
    identificar(client, MARIA)

    _, prova = partes(abrir(client, inscricao))
    pdf = client.get(reverse("portal:comprovante-pdf", args=[inscricao.id])).content
    conferencia = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()

    assert "Dado NASCIMENTO 20/05/1990" in prova and "Dado MESES 0" in prova
    assert "20/05/1990" in texto_de_pdf_bytes(pdf)
    assert conferencia.count("20/05/1990") == 1, "na conferência, uma vez só"

    from processo_seletivo.inscricoes.domain.autenticidade import codigo_de_verificacao

    com = codigo_de_verificacao(inscricao, [])
    inscricao.comprovante_com_dados = False
    assert codigo_de_verificacao(inscricao, []) != com, "o código protege o que o papel mostra"


def test_a_data_do_cadastro_nao_sai_no_papel_e_a_conferencia_a_diz(
    client, api_client, selecao, candidatos_registrados
):
    """O papel circula: a `180` decidiu que ele não mostra a data, e o tipo novo não muda isso."""
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "NASCIMENTO", sufixo="a")
    declarar_fato(api_client, selecao, OUTRO, "MESES", "INTEIRO", sufixo="b")
    inscricao = enviar(pronta(selecao), {OUTRO: "36"})
    nascimento = f"{inscricao.data_nascimento:%d/%m/%Y}"
    identificar(client, MARIA)

    corpo = abrir(client, inscricao)
    pdf = client.get(reverse("portal:comprovante-pdf", args=[inscricao.id])).content
    conferencia = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()

    assert "Dado MESES" in corpo and nascimento not in corpo
    assert nascimento not in texto_de_pdf_bytes(pdf)
    assert nascimento in conferencia


def test_o_comprovante_ja_mostrado_sem_os_dados_continua_o_mesmo(
    client, api_client, selecao, candidatos_registrados
):
    """A enviada antes da `282`: o papel e o código dela já estão na mão da pessoa (FR-18706)."""
    declarar_fato(api_client, selecao, OUTRO, "MESES", "INTEIRO", sufixo="b")
    inscricao = enviar(pronta(selecao), {OUTRO: "36"})
    with sem_imutabilidade_da_enviada():
        Inscricao.objects.filter(pk=inscricao.pk).update(comprovante_com_dados=False)
    identificar(client, MARIA)

    _, prova = partes(abrir(client, inscricao))
    conferencia = client.get(reverse("portal:inscricao", args=[inscricao.id])).content.decode()

    assert "Dado MESES" not in prova
    assert "Dado MESES" in conferencia, "a conferência não é o papel, e mostra"


def test_a_mensagem_de_confirmacao_nao_leva_os_dados(api_client, selecao, client, mailoutbox):
    """Ela se encaminha, e a `181` tirou dela CPF, telefone e nascimento (FR-8356)."""
    declarar_fato(api_client, selecao, NASCIMENTO, "NASCIMENTO", "DATA", sufixo="a")
    identificar(client, MARIA)
    inscricao = pronta(selecao)
    informar(inscricao, {NASCIMENTO: "1990-05-20"}, identidade=MARIA)
    client.post(
        reverse("portal:revisao", args=[inscricao.id]), {"veracidade": "on", "ciencia": "on"}
    )

    assert Inscricao.objects.get().status == Inscricao.Status.SUBMETIDA
    assert not [m for m in mailoutbox if "20/05/1990" in m.body]


def test_cancelada_nao_diz_que_foi_enviada_e_a_refeita_tem_a_propria_conclusao(selecao):
    pessoa = Pessoa(selecao).ate_abrir().enviar()
    primeira = pessoa.inscricao(str(PERFIL_DOCENTE))
    pessoa.cancelar()

    cancelada = pessoa.client.get(reverse("portal:comprovante", args=[primeira.pk]))
    corpo = cancelada.content.decode()
    topo, prova = partes(corpo)
    assert "Inscrição cancelada" in topo and "não vale mais para a seleção" in topo
    assert "Sua inscrição foi enviada" not in topo and "O que acontece agora" not in topo
    assert primeira.protocolo in prova, "a prova do envio continua"

    pessoa.clicar().enviar()
    segunda = pessoa.inscricao(str(PERFIL_DOCENTE))
    assert segunda.pk != primeira.pk
    topo, _ = partes(
        pessoa.client.get(reverse("portal:comprovante", args=[segunda.pk])).content.decode()
    )
    assert "Sua inscrição foi enviada" in topo
    assert segunda.protocolo in topo and primeira.protocolo not in topo
