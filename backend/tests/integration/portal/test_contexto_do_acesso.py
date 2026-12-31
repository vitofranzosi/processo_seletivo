"""As telas de acesso dizem para qual vaga a pessoa está se identificando (072, FR-1619 a FR-1621).

Quem tocava "Inscrever-se nesta vaga" sem sessão caía numa tela "Entrar" que não dizia vaga
nenhuma; a do código e "Seus dados" também não. O contexto vem do **destino da identificação**, que
já passa pelas validações de hoje (`_destino_seguro`, a rota resolvida, o Perfil da versão vigente),
e nunca do e-mail — é por isso que a resposta continua a mesma exista ou não identidade (010,
FR-020, FR-021).
"""

import re
import uuid

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.identidade.models import CandidateIdentity, novo_subject
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, PERFIL_DOCENTE, registrar

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

CONTEXTO = "Professor de Informática"


@pytest.fixture
def canal(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.DEFAULT_FROM_EMAIL = "nao-responda@exemplo.test"
    mail.outbox.clear()
    return mail.outbox


def a_vaga(selecao, perfil=PERFIL_DOCENTE):
    return reverse("portal:inscrever", args=[selecao.id, perfil])


def texto(resposta):
    corpo = resposta.content.decode()
    corpo = re.sub(r'<input type="hidden" name="csrfmiddlewaretoken"[^>]*>', "", corpo)
    main = re.search(r"<main[^>]*>(.*)</main>", corpo, re.S).group(1)
    return " ".join(re.sub(r"<[^>]+>", " ", main).split())


def codigo(caixa):
    return re.search(r"\b(\d{6})\b", caixa[-1].body).group(1)


def test_a_caminho_de_uma_vaga_o_acesso_e_o_codigo_nomeiam_a_vaga(client, selecao, canal):
    resposta = client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)})
    acesso = texto(resposta)

    assert titulo(resposta) == "Continue para sua inscrição"
    assert "Confirme seu e-mail para se inscrever" in acesso
    assert CONTEXTO in acesso
    assert "Edital 01/2026" in acesso and "Primeiro Edital" in acesso

    codigo_ = texto(
        client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"}, follow=True)
    )

    assert CONTEXTO in codigo_ and "Edital 01/2026" in codigo_
    assert "spam" in codigo_, "onde procurar o código que não chegou (FR-1621)"


def titulo(resposta):
    return re.search(r"<h1[^>]*>(.*?)</h1>", resposta.content.decode(), re.S).group(1).strip()


def test_sem_destino_de_vaga_o_acesso_e_neutro(client, selecao, canal):
    """Sem destino, a mesma porta serve a quem volta e a quem chega pela primeira vez.

    "Entrar" era a decisão da Q7 da 072; o responsável pelo produto a reviu em 12/11/2026: o título
    diz para que se entra, sem supor inscrição anterior. O contexto continua só quando há vaga.
    """
    resposta = client.get(reverse("portal:acesso"))
    acesso = texto(resposta)

    assert titulo(resposta) == "Acesse sua área do candidato"
    assert "inscrição" not in titulo(resposta)
    assert "Não precisa de senha nem de cadastro" in acesso, "quem chega não procura cadastro"
    assert CONTEXTO not in acesso


def test_quem_entra_depois_de_sair_nao_herda_a_vaga_de_quem_saiu(client, selecao, canal):
    """Num computador compartilhado, o destino de quem saiu não pode guiar quem entra em seguida.

    O "Sair" encerrava só a identidade: a vaga guardada pelo acesso continuava na sessão, e a
    pessoa seguinte, entrando por "Minhas inscrições", lia a vaga de outra e caía em "Seus dados" a
    caminho dela.
    """
    client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)})
    client.post(reverse("portal:acesso"), {"email": "primeira@exemplo.test"})
    primeira = client.post(reverse("portal:acesso-codigo"), {"codigo": codigo(canal)})
    assert primeira.url == reverse("portal:meus-dados")

    client.post(reverse("portal:sair"))
    resposta = client.get(reverse("portal:acesso"))

    assert titulo(resposta) == "Acesse sua área do candidato"
    assert CONTEXTO not in texto(resposta)

    client.post(reverse("portal:acesso"), {"email": "segunda@exemplo.test"})
    segunda = client.post(reverse("portal:acesso-codigo"), {"codigo": codigo(canal)})

    assert segunda.url == reverse("portal:inscricoes")


@pytest.mark.parametrize(
    "destino",
    [
        "https://exemplo.invalido/selecoes/",
        "/selecoes/nao-existe/",
        "pagina-do-edital",
        "perfil-de-outro-edital",
    ],
)
def test_destino_que_nao_e_vaga_valida_nao_nomeia_nada(client, selecao, canal, destino):
    """Nenhuma validação nova: o que não chega como vaga do próprio Edital não vira contexto."""
    if destino == "pagina-do-edital":
        destino = reverse("portal:selecao", args=[selecao.id])
    elif destino == "perfil-de-outro-edital":
        destino = a_vaga(selecao, perfil=uuid.uuid4())

    acesso = texto(client.get(reverse("portal:acesso"), {"destino": destino}))

    assert CONTEXTO not in acesso
    assert "para se inscrever" not in acesso


def test_a_resposta_ao_pedir_o_codigo_e_a_mesma_exista_ou_nao_identidade(client, selecao, canal):
    """FR-1620 — o contexto vem do destino; com ele, as duas telas continuam indistinguíveis."""
    registrar(MARIA)

    def tela_do_codigo(endereco):
        client.cookies.clear()
        client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)})
        resposta = client.post(reverse("portal:acesso"), {"email": endereco}, follow=True)
        return texto(resposta).replace(endereco, "<endereço>")

    assert tela_do_codigo(MARIA.email) == tela_do_codigo("ninguem@exemplo.test")


def test_a_reconciliacao_tambem_nomeia_a_vaga(client, selecao, canal):
    """A pessoa com participação anterior passa por mais uma tela — e ela também diz a vaga."""
    endereco = "maria.antiga@exemplo.test"
    identidade = CandidateIdentity.objects.create(
        subject=novo_subject(),
        nome_civil="Maria Silva",
        cpf_normalizado="12345678909",
        created_at=timezone.now(),
    )
    Inscricao.objects.create(
        id=uuid.uuid4(),
        identity_subject=identidade.subject,
        edital_id=selecao.id,
        profile_id=PERFIL_DOCENTE,
        nome_civil="Maria Silva",
        cpf="123.456.789-09",
        cpf_normalizado="12345678909",
        email=endereco,
        created_at=timezone.now(),
    )

    client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)})
    client.post(reverse("portal:acesso"), {"email": endereco})
    resposta = client.post(reverse("portal:acesso-codigo"), {"codigo": codigo(canal)}, follow=True)

    assert resposta.redirect_chain[-1][0] == reverse("portal:acesso-reconciliar")
    assert CONTEXTO in texto(resposta)


def test_seus_dados_nomeia_a_vaga_e_diz_para_que_servem_nome_e_cpf(client, selecao, canal):
    """FR-1619, FR-1627 — a finalidade dita no ponto da coleta (texto a validar, ver
    `validacao-humana.md`)."""
    client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)})
    client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"})
    resposta = client.post(reverse("portal:acesso-codigo"), {"codigo": codigo(canal)}, follow=True)

    assert resposta.redirect_chain[-1][0] == reverse("portal:meus-dados")
    dados = texto(resposta)
    assert CONTEXTO in dados
    assert "identificam você nas inscrições e nos resultados" in dados
    assert "uma única vez" in dados


def test_o_numero_nao_se_repete_quando_o_titulo_do_edital_ja_o_traz(
    client, raiz_de_arquivos, api_client, manager_headers, process_payload
):
    """O mesmo cuidado da FR-1606 no contexto: "Edital 01/2026 — Edital 01/2026 — …" foi visto no
    navegador, com o seed, depois da primeira implementação."""
    from datetime import timedelta

    from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos

    edital = publicar_selecao(
        api_client,
        manager_headers,
        {
            **process_payload,
            "firstEdital": {**process_payload["firstEdital"], "title": "Edital 01/2026 — Docentes"},
        },
        rascunho=rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1)),
    )

    resposta = client.get(reverse("portal:acesso"), {"destino": a_vaga(edital)})
    contexto = re.search(r'<p class="vaga-do-destino">(.*?)</p>', resposta.content.decode(), re.S)

    assert contexto.group(1).count("01/2026") == 1
    assert "Edital 01/2026 — Docentes" in contexto.group(1)
    assert "<title>Continue para sua inscrição" in resposta.content.decode()


# --- A caminho da convocação (121, FR-3880) -----------------------------------------------------


def a_convocacao(inscricao_id):
    return reverse("portal:convocacao", args=[inscricao_id])


def test_a_caminho_da_convocacao_as_duas_telas_dizem_para_onde_se_vai(client, selecao, canal):
    resposta = client.get(reverse("portal:acesso"), {"destino": a_convocacao(uuid.uuid4())})
    acesso = texto(resposta)

    assert titulo(resposta) == "Entre para ver a sua convocação"
    assert "Depois do código, você vai direto para a convocação." in acesso

    codigo_ = texto(
        client.post(reverse("portal:acesso"), {"email": "nova@exemplo.test"}, follow=True)
    )

    assert "Depois do código, você vai direto para a convocação." in codigo_


def test_o_texto_e_o_mesmo_para_identificador_real_inventado_e_alheio(client, selecao, canal):
    """FR-3880: a decisão sai só do nome da rota; nada de Edital nem de pessoa."""
    real = Inscricao.objects.create(
        id=uuid.uuid4(),
        identity_subject=novo_subject(),
        edital_id=selecao.id,
        profile_id=PERFIL_DOCENTE,
        nome_civil="Maria Silva",
        cpf="123.456.789-09",
        cpf_normalizado="12345678909",
        email="maria.real@exemplo.test",
        created_at=timezone.now(),
    )

    def tela(inscricao_id):
        client.cookies.clear()
        return texto(client.get(reverse("portal:acesso"), {"destino": a_convocacao(inscricao_id)}))

    telas = {tela(real.id), tela(uuid.uuid4()), tela(uuid.uuid4())}

    assert len(telas) == 1
    (unica,) = telas
    for revelador in ("Maria", "Edital", "01/2026", "Primeiro Edital", CONTEXTO):
        assert revelador not in unica


def test_sem_destino_de_convocacao_nenhuma_frase_nova(client, selecao, canal):
    acesso = texto(client.get(reverse("portal:acesso"), {"destino": a_vaga(selecao)}))

    assert "direto para a convocação" not in acesso
