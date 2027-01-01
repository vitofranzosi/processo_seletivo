"""A escolha da modalidade em cartões, com a explicação do Edital (276)."""

import re
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.candidato import MARIA, MODALIDADE_AC, MODALIDADE_PPP, TELEFONE, identificar
from tests.fixtures.residencia import abrir
from tests.fixtures.selecao import publicar_selecao, rascunho_aberto_com_documentos

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
EXPLICACAO = "Para quem se autodeclara preto, pardo ou indígena.\nHá entrevista de verificação."
TAMBEM = "Quem escolhe uma reserva também concorre à ampla concorrência."


@pytest.fixture
def titular(client):
    identificar(client, MARIA)
    return client


@pytest.fixture
def publicar(raiz_de_arquivos, api_client, manager_headers, process_payload):
    """Publica o Edital com a vaga docente do jeito pedido, e abre a inscrição de Maria."""

    def _publicar(mudar=lambda docente: None):
        rascunho = rascunho_aberto_com_documentos(timezone.now() - timedelta(seconds=1))
        mudar(rascunho["profiles"][0])
        return abrir(
            publicar_selecao(api_client, manager_headers, process_payload, rascunho=rascunho)
        )

    return _publicar


def explicar(docente):
    docente["competitionModalities"][1]["description"] = EXPLICACAO


def so_a_cota(docente):
    """A ampla sem Modalidade: só a reserva declarada, e vaga na linha geral (DP-14)."""
    docente["competitionModalities"] = docente["competitionModalities"][1:]
    docente.pop("generalCompetitionModalityId")


def tela(client, inscricao, rota="portal:inscricao"):
    return client.get(reverse(rota, args=[inscricao.pk])).content.decode()


def escolha(html):
    grupo = re.search(r'<fieldset[^>]*id="modalidade".*?</fieldset>', html, re.S).group(0)
    marcadas = re.findall(r'name="modalidade" value="([^"]*)"[^>]* checked', grupo)
    return " ".join(re.sub(r"<[^>]+>", " ", grupo).split()), marcadas


def guardar(client, inscricao, modalidade, **mais):
    dados = {"telefone": TELEFONE, "modalidade": modalidade, **mais}
    return client.post(reverse("portal:inscricao", args=[inscricao.pk]), dados)


def test_cada_modalidade_diz_para_quem_e_e_nada_vem_marcado(titular, publicar):
    texto, marcadas = escolha(tela(titular, publicar(explicar)))
    assert "Como você deseja concorrer?" in texto
    assert "Ampla concorrência Para todos os candidatos." in texto
    assert "indígenas Para quem se autodeclara preto, pardo ou indígena. Há entrevista" in texto
    assert TAMBEM in texto and "Vale o que está no Edital (PDF)" in texto
    assert marcadas == []


def test_onde_a_ampla_ja_vinha_marcada_continua(titular, publicar):
    """A DP-14 não muda aqui: é decisão separada."""
    texto, marcadas = escolha(tela(titular, publicar(so_a_cota)))
    assert marcadas == [""]
    assert "Ampla concorrência Para todos os candidatos." in texto and TAMBEM in texto


def test_sem_explicacao_aparece_so_o_nome(titular, publicar):
    """A descrição que repete o nome é o que o catálogo grava quando ninguém escreveu outra."""

    def repetir(docente):
        reserva = docente["competitionModalities"][1]
        reserva["description"] = reserva["name"]

    texto, _ = escolha(tela(titular, publicar(repetir)))
    assert texto.count("Pessoas pretas, pardas e indígenas") == 1
    assert "Vale o que está no" not in texto


def test_sem_ampla_na_vaga_nao_se_promete_a_ampla(titular, publicar):
    def tudo_reservado(docente):
        pcd = {**docente["competitionModalities"][1], "code": "PcD"}
        pcd["id"] = "00000000-0000-0000-0000-000000004040"
        pcd["name"] = "Pessoa com deficiência"
        pcd["normativeRule"] = {
            **pcd["normativeRule"],
            "id": "00000000-0000-0000-0000-000000004050",
        }
        so_a_cota(docente)
        docente["competitionModalities"].append(pcd)
        geral, reserva = docente["vacancyTable"]
        geral["immediateVacancies"] = 0
        docente["vacancyTable"].append(
            {**reserva, "id": "00000000-0000-0000-0000-000000004060", "modalityId": pcd["id"]}
        )

    inscricao = publicar(tudo_reservado)
    texto, marcadas = escolha(tela(titular, inscricao))
    assert marcadas == [] and "Ampla concorrência" not in texto and TAMBEM not in texto
    guardar(titular, inscricao, MODALIDADE_PPP)
    assert "também pela ampla" not in tela(titular, inscricao, "portal:revisao")


def test_guardar_a_escolha_volta_ao_mesmo_ponto_e_diz_ali(titular, publicar):
    inscricao = publicar(explicar)
    resposta = guardar(titular, inscricao, MODALIDADE_PPP, acao="guardar")
    assert resposta.url.endswith("#concorrencia")
    texto, marcadas = escolha(tela(titular, inscricao))
    assert marcadas == [MODALIDADE_PPP]
    assert "Escolha guardada. A lista de documentos foi atualizada." in texto
    assert "Escolha guardada" not in tela(titular, inscricao), "uma vez só"


def test_sem_escolher_nao_se_avanca(titular, publicar):
    inscricao = publicar(explicar)
    resposta = guardar(titular, inscricao, "")
    assert resposta.status_code == 200
    assert Inscricao.objects.get().modality_id is None


@pytest.mark.parametrize(
    "escolhida,consequencia",
    [
        (MODALIDADE_PPP, "Você concorre pela lista reservada e também pela ampla concorrência."),
        (MODALIDADE_AC, "Você não vai concorrer às vagas reservadas."),
    ],
)
def test_a_revisao_destaca_a_escolha_e_a_consequencia(titular, publicar, escolhida, consequencia):
    inscricao = publicar(explicar)
    guardar(titular, inscricao, escolhida)
    html = tela(titular, inscricao, "portal:revisao")
    assert re.search(rf"<dt>Concorrência</dt><dd><strong>[^<]+</strong><br>{consequencia}", html)


def test_a_ampla_que_o_perfil_nao_apontou_nao_vira_reserva(titular, publicar):
    """O Edital publica só com uma advertência, e a revisão dizia "pela lista reservada"."""

    def sem_apontar(docente):
        explicar(docente)
        docente["generalCompetitionModalityId"] = None

    inscricao = publicar(sem_apontar)
    guardar(titular, inscricao, MODALIDADE_AC)
    texto = tela(titular, inscricao, "portal:revisao")
    assert "Você não vai concorrer às vagas reservadas." in texto
    assert "lista reservada" not in texto


def test_o_texto_do_edital_sai_escapado(titular, publicar):
    def com_sinais(docente):
        docente["competitionModalities"][1]["description"] = (
            'Renda < 1 & "laudo"\n<script>x</script>'
        )

    html = tela(titular, publicar(com_sinais))
    assert "Renda &lt; 1 &amp; &quot;laudo&quot;<br>&lt;script&gt;x" in html


def test_a_revisao_da_ampla_ja_marcada_tambem_diz_a_consequencia(titular, publicar):
    """É a proteção que resta a quem seguiu sem olhar, enquanto a DP-14 não muda."""
    inscricao = publicar(so_a_cota)
    guardar(titular, inscricao, "")
    assert "Você não vai concorrer às vagas reservadas." in tela(
        titular, inscricao, "portal:revisao"
    )


def test_a_vaga_de_modalidade_unica_nao_fala_de_consequencia(titular, selecao):
    from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
    from tests.fixtures.candidato import PERFIL_TECNICO, registrar

    registrar(MARIA)
    inscricao = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    assert "vagas reservadas" not in tela(titular, inscricao, "portal:revisao")
