"""O cartão da inscrição: o que a pessoa vê, e nada que ela não veja (247)."""

import html
import re

import pytest
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import cartao
from processo_seletivo.apoio.domain import natureza
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import CandidateIdentity
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal import situacao
from processo_seletivo.portal import views as portal
from tests.fixtures.cancelamento import cancelar, enviar
from tests.fixtures.candidato import MARIA, identificar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def texto(pagina):
    sem_marcacao = re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", pagina, flags=re.S))
    return " ".join(html.unescape(sem_marcacao).split())


@pytest.fixture
def enviada(pronta):
    enviar(pronta)
    pronta.refresh_from_db()
    return pronta


@pytest.fixture
def abrir(equipe):
    def _abrir():
        conta = CandidateIdentity.objects.get(subject=MARIA.subject)
        resposta = equipe("apoio").get(reverse("interface:apoio-pessoa", args=[conta.pk]))
        assert resposta.status_code == 200
        return resposta.content.decode()

    return _abrir


def do_portal(pagina):
    return re.search(r'<section class="situacao-da-inscricao".*?</section>', pagina, re.S).group(0)


def do_apoio(pagina):
    return re.search(
        r'<div class="situacao-da-inscricao">.*?</div>\s*(?=</section>|<p class="aviso">)',
        pagina,
        re.S,
    ).group(0)


# --- O mesmo bloco -------------------------------------------------------------------------------


def test_quem_atende_le_o_mesmo_que_a_pessoa(client, abrir, enviada):
    identificar(client, MARIA)
    da_pessoa = client.get(reverse("portal:acompanhamento", args=[enviada.pk])).content.decode()
    pagina = abrir()
    assert texto(do_apoio(pagina)) == texto(do_portal(da_pessoa))
    assert "Aguardando próxima etapa" in pagina


@pytest.mark.parametrize("codigo", sorted(situacao.TOM))
def test_em_toda_situacao_o_texto_e_o_mesmo_e_nada_leva_a_conta_dela(codigo):
    """SC-8102: com todo campo que o portal sabe mostrar preenchido."""
    acao = situacao.Acao(
        principal="Ação principal.",
        link="/a",
        link_rotulo="Abrir",
        prazo=timezone.now(),
        aviso_de_prazo="Aviso.",
        consequencia="Consequência.",
        canal="Canal.",
        reserva="Reserva.",
        recurso=({"rotulo": "Prova", "fecha_em": timezone.now()},),
        secundaria="Secundária.",
        secundaria_link="/b",
        secundaria_rotulo="Conferir",
        conclusao="Conclusão.",
        opcional="Opcional.",
        informativo="Informativo.",
        aceite="Aceite.",
    )
    contexto = {
        "situacao": situacao.Situacao(
            codigo,
            "Rótulo",
            codigo in situacao.PROVISORIAS,
            (situacao.Linha("Porquê.", "/c", "Ver", "Fundamento.", "Fundamento do ato"),),
            acao,
            prazo_do_passo="até amanhã.",
        ),
        "inscricao": Inscricao(pk="11111111-1111-4111-8111-111111111111"),
        "recorriveis": [1],
        "efeito_de_cpf": {
            "rotulo": "Efeito",
            "fundamento": "Razão",
            "decidida_em": timezone.now(),
        },
        "retificado": True,
        "selecao": {"edital_id": "22222222-2222-4222-8222-222222222222"},
    }
    modelo = "portal/_situacao_da_inscricao.html"
    pessoa = render_to_string(modelo, contexto)
    equipe = render_to_string(modelo, contexto | {"consulta": True})

    assert texto(pessoa) == texto(equipe)
    assert pessoa.count("<a ") == 5
    for proibido in ("<a ", "href", "<form", "<button", 'id="'):
        assert proibido not in equipe


def test_olhar_nao_registra_que_a_pessoa_abriu_nem_muda_nada(abrir, enviada):
    antes = RegistroAuditoria.objects.count()
    abrir()
    novos = RegistroAuditoria.objects.order_by("-occurred_at")[
        : RegistroAuditoria.objects.count() - antes
    ]
    # Só a consulta de quem atende, que a 236 já registrava.
    assert {registro.actor_subject for registro in novos} == {"silvia.apoio"}
    assert len(novos) == 1


def test_a_situacao_que_nao_pode_ser_lida_nao_derruba_a_pagina(abrir, enviada, monkeypatch):
    def quebrada(*_args, **_kwargs):
        raise RuntimeError("Maria, 123.456.789-09")

    monkeypatch.setattr(portal, "ler_a_situacao", quebrada)
    pagina = abrir()
    assert "Não foi possível ler a situação agora" in pagina
    assert enviada.protocolo in pagina
    assert "Resposta sugerida" not in pagina


# --- A ordem e o que não tem acompanhamento ------------------------------------------------------


def test_o_rascunho_pede_acao_e_diz_o_que_falta_pelo_nome(abrir, maria):
    pagina = abrir()
    assert "Ação necessária" in pagina and "Inscrição não enviada" in pagina
    assert pagina.count("Falta enviar") == 2
    assert "Guardar os dados não é enviar" in pagina


def test_a_cancelada_diz_ate_quando_se_pode_recomecar(abrir, enviada):
    assert cancelar(enviada).cancelada
    pagina = abrir()
    assert "Encerrada" in pagina and "Inscrição cancelada" in pagina
    assert "a pessoa pode fazer nova inscrição até" in pagina


def test_com_varias_a_que_exige_acao_vem_primeiro_e_so_ela_nasce_aberta(abrir, enviada, selecao):
    from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao
    from tests.fixtures.candidato import PERFIL_TECNICO

    abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    pagina = abrir()
    assert "2 inscrições: 1 com ação necessária" in pagina
    assert pagina.count('<details class="cartao-da-inscricao" open>') == 1
    assert pagina.index("Ação necessária") < pagina.index("Aguardando próxima etapa")


# --- Quem fala, e o que não se mostra ------------------------------------------------------------


def test_a_confirmacao_de_identidade_vem_antes_da_inscricao_e_e_proposta(abrir, enviada):
    pagina = abrir()
    assert pagina.index("Antes de falar da inscrição") < pagina.index("cartao-da-inscricao")
    assert "à espera de validação da instituição" in pagina


def test_a_conta_sem_inscricao_tambem_orienta_a_identificar(equipe, candidatos_registrados):
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    resposta = equipe("apoio").get(reverse("interface:apoio-pessoa", args=[conta.pk]))
    if resposta.status_code == 200:
        assert "Antes de falar da inscrição" in resposta.content.decode()


def test_a_lista_reservada_nao_aparece_e_a_autorizacao_a_mostra(abrir, maria, monkeypatch):
    from processo_seletivo.apoio.domain import exposicao
    from processo_seletivo.inscricoes.application.rascunho import gravar_dados
    from tests.fixtures.candidato import MODALIDADE_PPP

    gravar_dados(identidade=MARIA, inscricao=maria, dados={"modality_id": MODALIDADE_PPP})
    conteudo = maria.versao_reconhecida.content
    (nome,) = {
        m["name"]
        for perfil in conteudo["profiles"]
        for m in perfil.get("competitionModalities") or []
        if str(m["id"]) == str(MODALIDADE_PPP)
    }
    pagina = html.unescape(abrir())
    assert nome not in pagina
    assert "Lista reservada. A pessoa lê qual é no portal" in pagina
    assert "documento da lista reservada" in pagina
    monkeypatch.setattr(exposicao, "MOSTRA_O_NOME_DA_LISTA", True)
    assert nome in html.unescape(abrir())


def test_o_prazo_proximo_e_so_da_acao(abrir, maria, monkeypatch):
    assert "Prazo próximo" not in abrir()
    monkeypatch.setattr(natureza, "DIAS_DO_PRAZO_PROXIMO", 3650)
    assert "Prazo próximo" in abrir()


def test_nenhuma_advertencia_fala_de_situacao_que_o_portal_nao_conhece():
    assert set(cartao.ATENCAO) | set(cartao.QUANDO_ENCAMINHAR) <= set(situacao.TOM)


def test_o_rascunho_completo_diz_que_so_falta_enviar(abrir, pronta):
    assert "Nada falta preencher: é só revisar, marcar as declarações e enviar" in abrir()


def test_a_resposta_nao_leva_a_nota_nem_aponta_para_abaixo():
    from processo_seletivo.apoio.application.resposta import _fora_da_pagina

    eliminada = "Pontuação inferior à nota mínima da Etapa (5,0000 < 6,0000)."
    assert _fora_da_pagina(eliminada) == "Pontuação inferior à nota mínima da Etapa."
    assert "abaixo" not in _fora_da_pagina("O motivo está no fundamento, abaixo.")


def test_quem_ja_recomecou_nao_le_que_pode_recomecar(abrir, enviada, selecao):
    from processo_seletivo.inscricoes.application.rascunho import abrir_inscricao

    assert cancelar(enviada).cancelada
    abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=enviada.profile_id)
    assert "Pode recomeçar" not in abrir()


def test_o_aviso_de_quem_nao_entra_tambem_troca_o_nome(abrir, maria):
    """O alerta do alto trazia o nome do documento que o cartão escondia."""
    from processo_seletivo.apoio.domain import nomes
    from processo_seletivo.apoio.models import EnvioDeMensagem
    from processo_seletivo.inscricoes.application.rascunho import gravar_dados
    from tests.fixtures.candidato import MODALIDADE_PPP

    gravar_dados(identidade=MARIA, inscricao=maria, dados={"modality_id": MODALIDADE_PPP})
    EnvioDeMensagem.objects.create(
        tipo=nomes.CODIGO_DE_ACESSO,
        endereco=MARIA.email,
        iniciado_em=timezone.now(),
        resultado="FALHA_DEFINITIVA",
        detalhe_tecnico="SMTPRecipientsRefused 550: recusa definitiva",
    )
    pagina = html.unescape(abrir())
    aviso = pagina[pagina.index("aviso-com-prazo") : pagina.index("titulo-inscricoes")]
    assert "documento da lista reservada" in aviso
    (reservado,) = {
        r["name"]
        for r in maria.versao_reconhecida.content["documentRequirements"]
        if str(r.get("modalityId")) == str(MODALIDADE_PPP)
    }
    assert reservado not in pagina


def test_o_caminho_de_quem_perdeu_o_email_fica_a_vista(equipe, enviada):
    """Ele foi parar dentro de "Consegue entrar no portal?", que nasce fechado."""
    conta = CandidateIdentity.objects.get(subject=MARIA.subject)
    rota = reverse("interface:apoio-pessoa", args=[conta.pk])
    pagina = equipe("gestor").get(rota).content.decode()
    recolhido = pagina[pagina.index('<details class="entra-no-portal"') :]
    recolhido = recolhido[: recolhido.index("</details>")]
    assert "Recuperar o acesso" in pagina and "Recuperar o acesso" not in recolhido
