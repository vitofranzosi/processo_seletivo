"""O recebimento presencial: a tela da comissão, a página da pessoa e o aviso (217, US6)."""

import re

import pytest
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.avisos.application import pendencias
from processo_seletivo.avisos.models import Aviso
from processo_seletivo.convocacao.application.recebimento import registrar_recebimento
from processo_seletivo.convocacao.domain import forma_de_atender as dominio
from processo_seletivo.convocacao.models import ConferenciaDeDocumento
from processo_seletivo.portal import atendimento
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures import jornada_do_convocado as jornada
from tests.fixtures.corte import MARCO
from tests.fixtures.edital import PROFILE_ID
from tests.interface.conftest import identificar
from tests.interface.test_portal_atendimento import abrir, secao, texto
from tests.interface.test_portal_atendimento_do_edital import balcao, titulo

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]
FALTOU = "Trouxe só a primeira página."


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos, settings):
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def item(cenario, requisito):
    return str(d.item(cenario.convocacao, requisito).id)


def receber(fx, cenario, chave="rec", **kwargs):
    return registrar_recebimento(
        actor=fx.gestor,
        convocacao_id=cenario.convocacao.id,
        idempotency_key=chave,
        correlation_id="teste-217",
        **kwargs,
    )


# --- A página da pessoa ---------------------------------------------------------------------------


def test_recebido_tudo_a_pagina_diz_que_nao_falta_nada(client, fx):
    """P-08, CA-6."""
    cenario = balcao(fx, "p08")
    receber(fx, cenario)
    pagina = abrir(client, cenario, "convocacao")
    corrido = texto(pagina)
    hoje = f"{timezone.localdate():%d/%m/%Y}"
    assert f"Recebemos os seus documentos. Registrado em {hoje}" in corrido
    assert atendimento.NAO_FALTA_NADA_SEU in corrido
    assert titulo(pagina) != dominio.ENTREGAR
    assert corrido.count(f"Recebido no local, em {hoje}.") == 4
    assert titulo(pagina) == "Aguardar o resultado"
    assert "O que levar" not in corrido and "O que já recebemos" in corrido
    assert "A análise ainda não terminou" not in corrido
    assert "carlos" not in corrido.casefold(), "a pessoa não lê quem registrou"


def test_o_que_faltou_volta_com_motivo_local_e_prazo(client, fx):
    """P-09, FR-12065."""
    cenario = balcao(fx, "p09")
    receber(fx, cenario, faltaram={item(cenario, d.HISTORICO): FALTOU})
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == atendimento.LEVAR_O_QUE_FALTA
    fazer = texto(secao(pagina, 'class="o-que-fazer"'))
    assert "falta 1 documento" in fazer and a.LOCAL in fazer
    assert atendimento.O_MOTIVO_ESTA_NA_LISTA in fazer
    levar = texto(secao(pagina, 'id="o-que-levar"'))
    assert levar.index("O que falta") < levar.index("Histórico escolar") < levar.index(FALTOU)
    assert "Certidão de nascimento" in levar
    with a.vencido(cenario).relogio():
        vencida = abrir(client, cenario, "convocacao")
    assert "Faltou: Histórico escolar" in texto(vencida)
    assert titulo(vencida) != atendimento.LEVAR_O_QUE_FALTA


def test_com_o_requerimento_por_enviar_o_recebimento_nao_encerra(client, fx):
    """FR-12070: o portal continua a pedir o que é dele."""
    cenario = balcao(fx, "p08-r", requerimento=True)
    receber(fx, cenario)
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == "Preencher e enviar o Requerimento de Matrícula"
    assert atendimento.NAO_FALTA_NADA_SEU not in texto(pagina)


# --- O aviso de pendência -------------------------------------------------------------------------


def test_o_aviso_diz_que_falta_levar_e_onde(fx):
    """FR-12065: nada manda enviar pelo portal o que se entrega no local."""
    cenario = balcao(fx, "av")
    receber(fx, cenario, faltaram={item(cenario, d.HISTORICO): FALTOU})
    pendencias.avisar_pendencias(
        actor=fx.gestor,
        edital_id=cenario.edital.id,
        perfil_id=PROFILE_ID,
        marco_id=MARCO,
        lista_id=None,
        convocacao_id=cenario.convocacao.id,
        idempotency_key="av-217",
        correlation_id="teste-217",
        endereco_do_portal="https://exemplo.ifes.edu.br",
    )
    aviso = Aviso.objects.get(origem="PENDENCIA")
    assert aviso.assunto.endswith("falta levar documento da sua convocação")
    assert "a entregar pessoalmente" in aviso.corpo and a.LOCAL in aviso.corpo
    assert "Histórico escolar" in aviso.corpo and "envi" not in aviso.corpo.split("http")[0]


# --- A página da pessoa, para a comissão ----------------------------------------------------------


def tela(client, cenario):
    return client.get(da_pessoa(cenario))


def da_pessoa(cenario):
    return reverse(
        "interface:convocacao-da-pessoa", args=[cenario.edital.id, MARCO, cenario.convocacao.id]
    )


def registrar(client, cenario, *, desmarcar=(), **campos):
    pagina = tela(client, cenario).content.decode()
    form = re.search(r'<form[^>]*/recebimento".*?</form>', pagina, re.S).group()
    marcados = re.findall(r'name="recebido" value="([^"]+)" checked', form)
    chave = re.search(r'name="chave" value="([^"]+)"', form).group(1)
    return client.post(
        reverse(
            "interface:registrar-recebimento",
            args=[cenario.edital.id, MARCO, cenario.convocacao.id],
        ),
        {"recebido": [m for m in marcados if m not in desmarcar], "chave": chave, **campos},
    )


def test_o_formulario_vem_marcado_e_um_clique_basta(client, fx):
    """FR-12060, UX-3603."""
    cenario = balcao(fx, "t1")
    identificar(client, "carlos", ["gestor"])
    antes = texto(tela(client, cenario).content.decode())
    assert "Nenhum recebimento registrado. O registro é opcional" in antes
    resposta = registrar(client, cenario)
    assert resposta.status_code == 302
    assert resposta.url == da_pessoa(cenario)
    depois = texto(tela(client, cenario).content.decode())
    assert "Recebimento registrado. Recebidos: " in depois and "Nada ficou pendente." in depois
    assert "Mudar o recebimento" in depois
    assert "os documentos obrigatórios foram recebidos" in depois


def test_sem_motivo_a_recusa_volta_a_pagina_com_o_que_foi_marcado(client, fx):
    cenario = balcao(fx, "t2")
    identificar(client, "carlos", ["gestor"])
    historico = item(cenario, d.HISTORICO)
    certidao = item(cenario, d.CERTIDAO)
    registrar(
        client,
        cenario,
        desmarcar=(historico, certidao),
        **{f"motivo-{certidao}": "Veio rasurada."},
    )
    assert not ConferenciaDeDocumento.objects.exists()
    pagina = tela(client, cenario).content.decode()
    assert "O recebimento não foi registrado." in texto(pagina)
    assert "Veio rasurada." in pagina
    assert f'value="{historico}" checked' not in pagina
    assert re.search(rf'id="motivo-{historico}"[^>]*aria-invalid="true"', pagina)
    assert "O recebimento não foi registrado." not in texto(tela(client, cenario).content.decode())


@pytest.mark.parametrize("forma", [a.PELO_PORTAL, a.OUTRO_CANAL])
def test_fora_da_entrega_pessoal_nao_ha_formulario(client, fx, forma):
    cenario = balcao(fx, "t3", declaracao=a.Declaracao(forma))
    identificar(client, "carlos", ["gestor"])
    assert "Registrar recebimento" not in texto(tela(client, cenario).content.decode())


def test_quem_nao_confere_nao_registra(client, fx):
    """FR-12063."""
    cenario = balcao(fx, "t4")
    identificar(client, "ana", ["elaborador"])
    resposta = client.post(
        reverse(
            "interface:registrar-recebimento",
            args=[cenario.edital.id, MARCO, cenario.convocacao.id],
        ),
        {"recebido": []},
    )
    assert resposta.status_code in (403, 404)
    assert not ConferenciaDeDocumento.objects.exists()


def com_condicional():
    return [
        {**doc, "requiredWhen": "no caso de quem mudou de nome"} if doc["id"] == d.CERTIDAO else doc
        for doc in d.documentos_do_aluno()
    ]


def test_o_condicional_se_registra_e_se_desfaz(client, fx):
    """FR-12060, FR-12063: desmarcar o que já se recebeu pede o que faltou, e não passa calado."""
    cenario = balcao(fx, "t5", documentos=com_condicional())
    identificar(client, "carlos", ["gestor"])
    certidao = item(cenario, d.CERTIDAO)
    pagina = tela(client, cenario).content.decode()
    assert f'value="{certidao}" checked' not in pagina
    assert "Se era o caso e faltou, diga o quê" in texto(pagina)
    receber(fx, cenario, condicionais_recebidos=[certidao])
    registrar(client, cenario, desmarcar=(certidao,), motivo_da_substituicao="Marquei errado.")
    assert "Diga o que faltou em «Certidão" in texto(tela(client, cenario).content.decode())
    registrar(
        client,
        cenario,
        desmarcar=(certidao,),
        motivo_da_substituicao="Marquei errado.",
        **{f"motivo-{certidao}": "Traga a certidão."},
    )
    ultima = ConferenciaDeDocumento.objects.filter(item_id=certidao).latest("conferido_em")
    assert (ultima.resultado, ultima.motivo) == ("PENDENTE", "Traga a certidão.")


def test_a_pagina_nao_se_contradiz_depois_do_registro(client, fx):
    cenario = balcao(fx, "t6")
    identificar(client, "carlos", ["gestor"])
    assert "O sistema não acompanha" in texto(tela(client, cenario).content.decode())
    receber(fx, cenario)
    assert "O sistema não acompanha" not in texto(tela(client, cenario).content.decode())


def test_com_o_requerimento_a_pagina_nao_manda_voltar_ao_balcao(client, fx):
    cenario = balcao(fx, "t7", requerimento=True)
    receber(fx, cenario)
    pagina = texto(abrir(client, cenario, "convocacao"))
    assert atendimento.ALEM_DO_ENVIO not in pagina and "Comparecer" not in pagina


def test_por_outro_canal_o_que_falta_se_apresenta(client, fx):
    from tests.integration.convocacao.test_recebimento_presencial import recusado_na_inscricao

    cenario = recusado_na_inscricao(fx, "t8", a.Declaracao(a.OUTRO_CANAL))
    assert titulo(abrir(client, cenario, "convocacao")) == atendimento.APRESENTAR_O_QUE_FALTA
    acompanhamento = texto(abrir(client, cenario, "acompanhamento"))
    assert atendimento.O_MOTIVO_ESTA_NA_LISTA not in acompanhamento
