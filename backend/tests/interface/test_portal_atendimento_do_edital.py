"""O que a pessoa convocada lê quando o Edital diz como se atende (217, matriz de aceite, SC-5800).

O título é a ação dela, e página, acompanhamento, e-mail e relação dizem o mesmo (SC-5808).
"""

import re
from datetime import timedelta

import pytest
from django.core import mail
from django.test import Client
from django.utils import timezone

from processo_seletivo.convocacao.domain import forma_de_atender as dominio
from processo_seletivo.convocacao.domain import orientacao
from processo_seletivo.convocacao.domain import publicacao as da_publicacao
from processo_seletivo.portal import atendimento, situacao
from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures import forma_de_atender as a
from tests.fixtures import jornada_do_convocado as jornada
from tests.interface.test_portal_atendimento import abrir, secao, texto

pytestmark = pytest.mark.django_db(transaction=True)
CONSEQUENCIA = situacao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO


@pytest.fixture
def fx(gestor, api_client, manager_headers, process_payload, raiz_de_arquivos):
    return jornada.Montagem(gestor, api_client, manager_headers, process_payload)


def titulo(pagina):
    return re.search(r'id="o-que-fazer-titulo">([^<]+)<', pagina).group(1)


def da_convocacao(documento):
    return documento["moment"] == "AT_CALL"


def balcao(fx, prefixo, **kwargs):
    kwargs.setdefault("documentos", d.documentos_do_aluno())
    return a.montar(fx, kwargs.pop("declaracao", a.do_balcao()), prefixo=prefixo, **kwargs)


def test_entrega_pessoal_diz_onde_quando_e_o_que_levar(client, fx):
    """P-04, FR-12051, FR-12052, FR-12075."""
    pagina = abrir(client, balcao(fx, "p04"), "convocacao")
    assert titulo(pagina) == "Entregar os documentos pessoalmente"
    fazer = texto(secao(pagina, 'class="o-que-fazer"'))
    assert a.LOCAL in fazer and orientacao.CONFIRA_O_HORARIO in fazer
    assert re.search(r"De \d\d/\d\d/\d{4}, às \d\dh\d\d, até", fazer)
    levar = texto(secao(pagina, 'id="o-que-levar"'))
    for nome in ("Certidão de nascimento", "Histórico escolar", "Comprovante de residência"):
        assert nome in levar
    assert 'type="file"' not in pagina and "Falta enviar" not in pagina
    assert "Enviar" not in texto(pagina) and "GPS" not in texto(pagina)
    # Antes do início, o passo diz a partir de quando, e não "agora".
    assert "A partir de" in texto(secao(pagina, 'id="onde-voce-esta"'))


def test_o_suplente_nao_ve_o_periodo_que_passou(client, fx):
    """P-05."""
    declaracao = a.do_balcao()
    cenario = balcao(
        fx, "p05", declaracao=declaracao, vencimento=timezone.now() + timedelta(days=60)
    )
    pagina = texto(abrir(client, cenario, "convocacao"))
    assert a.LOCAL in pagina
    assert timezone.localtime(declaracao.evento[1]).strftime("%d/%m/%Y") not in pagina


def test_sem_local_em_lugar_nenhum_a_pagina_manda_perguntar(client, fx):
    """P-06."""
    cenario = balcao(fx, "p06", declaracao=a.Declaracao(a.PESSOALMENTE))
    assert orientacao.SEM_LOCAL in texto(abrir(client, cenario, "convocacao"))


def test_com_requerimento_o_portal_vem_primeiro_e_a_entrega_continua(client, fx):
    """P-07, FR-12005, FR-12070."""
    cenario = balcao(fx, "p07", requerimento=True)
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == "Preencher e enviar o Requerimento de Matrícula"
    corrido = texto(pagina)
    assert corrido.index(atendimento.ALEM_DO_ENVIO) < corrido.index(dominio.ENTREGAR)
    jornada.enviar_requerimento(cenario.pessoa)
    assert titulo(abrir(client, cenario, "convocacao")) == dominio.ENTREGAR


def test_so_condicional_nao_ameaca_quem_nao_esta_no_caso(client, fx):
    """Contrato das telas, IN_PERSON só com condicionais."""
    condicionais = [
        {**doc, "requiredWhen": "no caso de quem mudou de nome"}
        if doc["moment"] == "AT_CALL"
        else doc
        for doc in d.documentos_do_aluno()
    ]
    pagina = abrir(client, balcao(fx, "p04c", documentos=condicionais), "convocacao")
    assert titulo(pagina) == dominio.ENTREGAR_SE_FOR_O_CASO
    assert atendimento.SE_NENHUM_FOR_O_CASO in texto(pagina)
    assert "Só se for o seu caso" in pagina and CONSEQUENCIA not in texto(pagina)


def test_vencida_sem_registro_nao_diz_que_a_pessoa_nao_atendeu(fx):
    """P-10."""
    cenario = a.vencido(balcao(fx, "p10"))
    pagina = abrir(Client(), cenario, "convocacao")
    assert titulo(pagina) == "Aguardar o resultado"
    assert atendimento.A_ENTREGA_NAO_APARECE in pagina and 'id="o-que-levar"' not in pagina
    assert "não atendeu" not in texto(pagina)


def test_por_outro_canal(client, fx):
    """P-11: o texto da comissão, e o endereço é a ação."""
    dita = orientacao.Orientacao(
        tipo=orientacao.DO_EDITAL,
        o_que_fazer="Fazer a matrícula no gov.br",
        local="https://www.gov.br/matricula",
    )
    cenario = balcao(fx, "p11", declaracao=a.Declaracao(a.OUTRO_CANAL), orientacao=dita)
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == "Fazer a matrícula no gov.br"
    assert 'href="https://www.gov.br/matricula">Abrir www.gov.br</a>' in pagina
    assert "O que ter em mãos" in pagina and 'type="file"' not in pagina


def test_por_outro_canal_sem_texto_diz_com_quem_falar(client, fx):
    """P-12."""
    cenario = balcao(fx, "p12", declaracao=a.Declaracao(a.OUTRO_CANAL))
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == orientacao.POR_OUTRO_CANAL
    assert orientacao.SEM_CANAL in texto(pagina)


@pytest.mark.parametrize("venceu", [False, True], ids=["em curso", "vencida"])
def test_nada_a_fazer_e_dito_e_nada_e_cobrado(client, fx, venceu):
    """P-13, P-14, FR-12072, CA-12."""
    cenario = a.montar(fx, a.Declaracao(a.NADA), prefixo="p13")
    if venceu:
        cenario = a.vencido(cenario)
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina) == "Você não precisa fazer nada"
    assert atendimento.NAO_PRECISA_IR in pagina and 'class="principal"' not in pagina
    corrido = texto(pagina)
    assert CONSEQUENCIA not in corrido and "O prazo" not in corrido and "faltam" not in corrido
    assert "Documentos da inscrição Já enviados" in corrido
    acompanhamento = texto(abrir(client, cenario, "acompanhamento"))
    assert "Você não precisa fazer nada" in acompanhamento and CONSEQUENCIA not in acompanhamento


def test_a_comissao_diz_e_o_portal_ainda_recebe(client, fx):
    """P-16."""
    dita = orientacao.Orientacao(tipo="PRESENCIAL", o_que_fazer="Assinar o termo", local="Sala 3")
    cenario = balcao(fx, "p16", declaracao=a.Declaracao(a.A_COMISSAO_DIZ), orientacao=dita)
    pagina = abrir(client, cenario, "convocacao")
    assert titulo(pagina).startswith("Enviar 4 documentos") and 'type="file"' in pagina
    assert "Assinar o termo" in pagina and "Sala 3" in pagina


@pytest.mark.parametrize("tela", ["convocacao", "acompanhamento"])
def test_pelo_gps_e_igual_a_nao_declarar(client, fx, tela):
    """P-01, P-17, SC-5804."""
    cenario = balcao(fx, "p01", declaracao=a.Declaracao(a.PELO_PORTAL))
    assert "Enviar 4 documentos" in abrir(client, cenario, tela)


def test_forma_local_e_periodo_sao_os_mesmos_em_todo_lugar(client, fx):
    """SC-5808, FR-12071, FR-12074: página, e-mail e relação, caractere a caractere."""
    from processo_seletivo.convocacao.application.publicar import previa_da_publicacao

    cenario = balcao(fx, "sc5808")
    pagina = texto(abrir(client, cenario, "convocacao"))
    (grupo,) = previa_da_publicacao(edital=cenario.edital, at=timezone.now())["grupos"]
    relacao = da_publicacao.como_atender(grupo)
    email = mail.outbox[-1].body
    assert relacao["titulo"] in pagina and relacao["titulo"] in email
    for rotulo, dito in relacao["linhas"]:
        assert f"{rotulo} {dito}" in pagina, rotulo
        assert f"{rotulo}: {dito}" in email, rotulo
    assert "Histórico" not in email, "nome de documento não vai ao e-mail"
    assert "só pela sua área do candidato" not in email
