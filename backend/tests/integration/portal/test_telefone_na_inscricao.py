"""O telefone na tela da inscrição e na revisão (206, histórias 1, 2 e 3).

A tela deixa de dizer "opcional", diz para que o número serve e segura quem tenta seguir sem ele
(FR-11003, FR-11019); guardar a escolha de modalidade continua não exigindo telefone (FR-11002); a
revisão mostra o que falta antes de qualquer tentativa (FR-11004, SC-4804); e o campo de um rascunho
sem telefone recebe um ponto de partida que só é gravado quando a pessoa segue (FR-11013, FR-11014).
"""

from pathlib import Path

import pytest
from django.urls import reverse

from processo_seletivo.inscricoes.application.rascunho import (
    abrir_inscricao,
    anexar_documento,
    gravar_dados,
    remover_documento,
)
from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao
from processo_seletivo.portal import views
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.domain import nomes
from tests.fixtures.cancelamento import enviar
from tests.fixtures.candidato import (
    MARIA,
    MODALIDADE_AC,
    MODALIDADE_PPP,
    PERFIL_DOCENTE,
    PERFIL_TECNICO,
    TELEFONE,
    enviada_em_outra_vaga,
    identificar,
    pdf,
)
from tests.fixtures.requerimento import campos_de_exemplo, publicar_com_requerimento
from tests.fixtures.selecao import (
    DOCUMENTO_DA_MODALIDADE,
    DOCUMENTO_DE_TODOS,
    DOCUMENTO_DO_PERFIL,
)

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]

OUTRO = "(27) 98888-7766"
FINALIDADE = "A comissão usa este número para falar com você sobre esta seleção."


def _tela(inscricao):
    return reverse("portal:inscricao", args=[inscricao.id])


def _revisao(inscricao):
    return reverse("portal:revisao", args=[inscricao.id])


def _com_documentos(inscricao):
    for requisito, nome in ((DOCUMENTO_DE_TODOS, "rg.pdf"), (DOCUMENTO_DO_PERFIL, "diploma.pdf")):
        anexar_documento(
            identidade=MARIA, inscricao=inscricao, requirement_id=requisito, arquivo=pdf(nome)
        )
    inscricao.refresh_from_db()
    return inscricao


# --- História 1: a tela -------------------------------------------------------------------------


def test_o_campo_e_obrigatorio_e_diz_para_que_serve(client, inscricao_de_maria):
    """UX-2700, UX-2701 e FR-11019."""
    identificar(client, MARIA)

    corpo = client.get(_tela(inscricao_de_maria)).content.decode()

    assert "Telefone (opcional)" not in corpo
    assert "opcional" not in corpo.lower()
    assert '<label for="telefone">Telefone <span class="obrigatorio"' in corpo
    assert 'required aria-required="true"' in corpo.split('id="telefone"')[1].split(">")[0]
    assert FINALIDADE in " ".join(corpo.split())
    assert 'aria-describedby="telefone-finalidade"' in corpo


def test_seguir_sem_telefone_fica_na_tela_com_a_recusa_no_campo(client, inscricao_de_maria):
    """FR-11003: a recusa é dita ali, o foco vai para o campo, e o resto foi guardado."""
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria), {"telefone": "", "modalidade": MODALIDADE_PPP}
    )

    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    assert views.RECUSA_DO_TELEFONE_AUSENTE in corpo
    campo = corpo.split('id="telefone"')[1].split(">")[0]
    assert 'aria-invalid="true"' in campo and "autofocus" in campo
    assert "telefone-recusa" in campo
    assert "data-recusa" not in corpo, "a recusa única é a do campo, e o foco é dele"
    inscricao_de_maria.refresh_from_db()
    assert str(inscricao_de_maria.modality_id) == MODALIDADE_PPP, "a escolha não se perde"
    assert inscricao_de_maria.telefone == ""


def test_a_recusa_nao_oferece_deixar_em_branco(client, inscricao_de_maria):
    """UX-2702."""
    identificar(client, MARIA)

    ausente = client.post(_tela(inscricao_de_maria), {"telefone": "", "modalidade": MODALIDADE_AC})
    invalido = client.post(
        _tela(inscricao_de_maria), {"telefone": "28934", "modalidade": MODALIDADE_AC}
    )

    for resposta in (ausente, invalido):
        assert "em branco" not in resposta.content.decode()
    assert "(27) 99999-0000" in views.RECUSA_DO_TELEFONE_AUSENTE
    assert "(27) 99999-0000" in views.RECUSA_DO_TELEFONE_INVALIDO


def test_o_script_repete_as_duas_frases_do_servidor():
    """A mensagem do navegador e a do servidor são a mesma — duas frases diferentes seriam duas
    regras (UX-2702)."""
    from django.contrib.staticfiles import finders

    script = Path(finders.find("portal/telefone.js")).read_text(encoding="utf-8")

    assert views.RECUSA_DO_TELEFONE_AUSENTE in script
    assert views.RECUSA_DO_TELEFONE_INVALIDO in script
    assert "ou deixe em branco" not in script


def test_seguir_com_telefone_vai_a_revisao_e_guarda_numa_forma_so(client, inscricao_de_maria):
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria), {"telefone": "27999990000", "modalidade": MODALIDADE_AC}
    )

    assert resposta.status_code == 302
    assert resposta["Location"] == _revisao(inscricao_de_maria)
    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.telefone == "(27) 99999-0000"


def test_o_numero_com_o_codigo_do_pais_segue_e_e_guardado_sem_ele(client, inscricao_de_maria):
    """Sem JavaScript a máscara não roda, e o servidor recebe o número como a agenda o entrega."""
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria), {"telefone": "+55 27 99999-0000", "modalidade": MODALIDADE_AC}
    )

    assert resposta.status_code == 302
    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.telefone == "(27) 99999-0000"


def test_o_campo_pede_o_numero_nacional_e_cabe_o_colado_da_agenda(client, inscricao_de_maria):
    """`tel` pediria ao navegador o número com o código do país; e dezesseis caracteres cortavam
    `+55 (27) 99999-0000`, de dezenove, antes de a máscara ver o último dígito."""
    identificar(client, MARIA)

    campo = (
        client.get(_tela(inscricao_de_maria))
        .content.decode()
        .split('id="telefone"')[1]
        .split(">")[0]
    )

    assert 'autocomplete="tel-national"' in campo
    assert 'maxlength="20"' in campo


@pytest.mark.parametrize("digitado", ["(00) 99999-0000", "(27) 99999-9999", "28934"])
def test_numero_invalido_volta_ao_campo_e_nada_e_gravado(client, inscricao_de_maria, digitado):
    """FR-11008: recusado, e não aparado nem corrigido."""
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria), {"telefone": digitado, "modalidade": MODALIDADE_PPP}
    )

    assert resposta.status_code == 200
    corpo = resposta.content.decode()
    assert views.RECUSA_DO_TELEFONE_INVALIDO in corpo
    assert f'value="{digitado}"' in corpo
    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.telefone == ""
    assert inscricao_de_maria.modality_id is None


# --- História 2: o rascunho não exige telefone ---------------------------------------------------


def test_guardar_a_modalidade_nao_exige_telefone(client, inscricao_de_maria):
    """FR-11002: a exigência é do envio."""
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria),
        {"telefone": "", "modalidade": MODALIDADE_PPP, "acao": "guardar"},
    )

    assert resposta.status_code == 302
    assert resposta["Location"] == f"{_tela(inscricao_de_maria)}#concorrencia"
    inscricao_de_maria.refresh_from_db()
    assert str(inscricao_de_maria.modality_id) == MODALIDADE_PPP


def test_guardar_com_o_numero_pela_metade_recusa_e_mantem_o_digitado(client, inscricao_de_maria):
    identificar(client, MARIA)

    resposta = client.post(
        _tela(inscricao_de_maria),
        {"telefone": "(27) 9999", "modalidade": MODALIDADE_PPP, "acao": "guardar"},
    )

    assert resposta.status_code == 200
    assert 'value="(27) 9999"' in resposta.content.decode()


def test_anexar_e_remover_documento_nao_exigem_telefone(inscricao_de_maria):
    """FR-11002, pelos comandos: nada além do envio pergunta pelo telefone."""
    assert inscricao_de_maria.telefone == ""

    anexar_documento(
        identidade=MARIA,
        inscricao=inscricao_de_maria,
        requirement_id=DOCUMENTO_DE_TODOS,
        arquivo=pdf("rg.pdf"),
    )
    assert DocumentoSubmetido.objects.filter(inscricao=inscricao_de_maria).count() == 1

    remover_documento(
        identidade=MARIA, inscricao=inscricao_de_maria, requirement_id=DOCUMENTO_DE_TODOS
    )
    assert not DocumentoSubmetido.objects.filter(inscricao=inscricao_de_maria).exists()


def test_a_confirmacao_de_descarte_leva_o_telefone_digitado_adiante(client, inscricao_de_maria):
    """O caso-limite da troca de modalidade: o que a pessoa digitou atravessa a pergunta."""
    identificar(client, MARIA)
    client.post(
        _tela(inscricao_de_maria),
        {"telefone": "", "modalidade": MODALIDADE_PPP, "acao": "guardar"},
    )
    anexar_documento(
        identidade=MARIA,
        inscricao=inscricao_de_maria,
        requirement_id=DOCUMENTO_DA_MODALIDADE,
        arquivo=pdf("autodeclaracao.pdf"),
    )

    pergunta = client.post(
        _tela(inscricao_de_maria), {"telefone": "(27) 3333-4444", "modalidade": MODALIDADE_AC}
    )

    assert "descarta documentos" in pergunta.content.decode()
    assert 'name="telefone" value="(27) 3333-4444"' in pergunta.content.decode()


# --- A revisão ----------------------------------------------------------------------------------


def test_a_revisao_sem_telefone_diz_o_que_falta_e_nao_oferece_o_envio(client, inscricao_de_maria):
    """FR-11004 e SC-4804: quem chega à revisão sem telefone lê isso antes de tentar."""
    gravar_dados(
        identidade=MARIA, inscricao=inscricao_de_maria, dados={"modality_id": MODALIDADE_AC}
    )
    _com_documentos(inscricao_de_maria)
    identificar(client, MARIA)

    corpo = client.get(_revisao(inscricao_de_maria)).content.decode()

    assert "Falta informar." in corpo
    assert "Falta informar um telefone válido." in corpo
    assert f'{_tela(inscricao_de_maria)}#telefone"' in corpo
    assert 'name="veracidade"' not in corpo, "sem telefone a revisão não oferece o envio"


def test_o_envio_pela_revisao_sem_telefone_e_recusado_pelo_comando(client, inscricao_de_maria):
    """FR-11001: quem manda o POST sem passar pelo formulário encontra a mesma recusa."""
    gravar_dados(
        identidade=MARIA, inscricao=inscricao_de_maria, dados={"modality_id": MODALIDADE_AC}
    )
    _com_documentos(inscricao_de_maria)
    identificar(client, MARIA)

    resposta = client.post(_revisao(inscricao_de_maria), {"veracidade": "on", "ciencia": "on"})

    assert resposta.status_code == 200
    assert "Falta informar um telefone válido em Sua inscrição." in resposta.content.decode()
    inscricao_de_maria.refresh_from_db()
    assert inscricao_de_maria.status == Inscricao.Status.RASCUNHO


def test_a_revisao_com_telefone_o_mostra_e_oferece_o_envio(client, inscricao_de_maria):
    gravar_dados(
        identidade=MARIA,
        inscricao=inscricao_de_maria,
        dados={"modality_id": MODALIDADE_AC, "telefone": TELEFONE},
    )
    _com_documentos(inscricao_de_maria)
    identificar(client, MARIA)

    corpo = client.get(_revisao(inscricao_de_maria)).content.decode()

    assert TELEFONE in corpo
    assert "Falta informar" not in corpo
    assert 'name="veracidade"' in corpo


def test_a_revisao_do_rascunho_com_numero_que_deixou_de_valer_pede_conferencia(
    client, inscricao_de_maria
):
    """O rascunho de antes pode guardar um DDD que não existe: a revisão mostra o número e diz
    que ele precisa ser conferido, em vez de oferecer um envio que o comando recusaria."""
    gravar_dados(
        identidade=MARIA, inscricao=inscricao_de_maria, dados={"modality_id": MODALIDADE_AC}
    )
    Inscricao.objects.filter(pk=inscricao_de_maria.pk).update(telefone="(00) 99999-0000")
    _com_documentos(inscricao_de_maria)
    identificar(client, MARIA)

    corpo = client.get(_revisao(inscricao_de_maria)).content.decode()

    assert "(00) 99999-0000" in corpo
    assert "confira o" in " ".join(corpo.split())
    assert 'name="veracidade"' not in corpo


# --- História 3: o ponto de partida na tela ------------------------------------------------------


def test_o_rascunho_sem_telefone_mostra_o_da_ultima_inscricao_sem_gravar(
    client, selecao, inscricao_de_maria
):
    """FR-11013: o rascunho que já existia sem telefone recebe o ponto de partida no campo, e o
    banco só muda quando a pessoa segue."""
    antigo = abrir_inscricao(identidade=MARIA, edital_id=selecao.id, profile_id=PERFIL_TECNICO)
    enviar(inscricao_de_maria)
    assert antigo.telefone == "", "nasceu antes de haver inscrição enviada"
    identificar(client, MARIA)

    corpo = client.get(_tela(antigo)).content.decode()

    assert f'value="{TELEFONE}"' in corpo
    antigo.refresh_from_db()
    assert antigo.telefone == ""


def test_sem_nada_anterior_o_campo_vem_em_branco(client, inscricao_de_maria):
    identificar(client, MARIA)

    corpo = client.get(_tela(inscricao_de_maria)).content.decode()

    assert 'name="telefone" value=""' in corpo


@pytest.fixture
def com_requerimento_na_inscricao(raiz_de_arquivos, api_client, manager_headers, process_payload):
    return publicar_com_requerimento(
        api_client, manager_headers, process_payload, nomes.NA_INSCRICAO
    )


def _requerimento_enviado(inscricao, celular):
    preencher.abrir_rascunho(inscricao=inscricao)
    preencher.gravar(
        inscricao=inscricao,
        dados={**campos_de_exemplo(), "telefone_celular": celular},
        expected_revision=None,
    )
    versao = preencher._conteudo(inscricao)
    return preencher.enviar(
        identidade=MARIA,
        inscricao=inscricao,
        versao_exibida_id=versao.id,
        declaracao_exibida=preencher.declaracao_publicada(versao.content),
        aceite=True,
    )


def test_o_requerimento_aberto_depois_ja_nasce_com_o_telefone_da_inscricao(
    com_requerimento_na_inscricao, candidatos_registrados
):
    """FR-11014, na direção que a `029` já tinha: o rascunho novo traz o telefone, e o
    Requerimento aberto em seguida o recebe."""
    enviada_em_outra_vaga(com_requerimento_na_inscricao, telefone=OUTRO)
    inscricao = abrir_inscricao(
        identidade=MARIA, edital_id=com_requerimento_na_inscricao.id, profile_id=PERFIL_DOCENTE
    )

    requerimento = preencher.abrir_rascunho(inscricao=inscricao)

    assert inscricao.telefone == OUTRO
    assert requerimento.telefone_celular == OUTRO


def test_o_celular_do_requerimento_enviado_vai_ao_campo_sem_gravar(
    client, com_requerimento_na_inscricao, candidatos_registrados
):
    """FR-11014, na direção nova: quem preencheu o Requerimento primeiro não digita de novo."""
    inscricao = abrir_inscricao(
        identidade=MARIA, edital_id=com_requerimento_na_inscricao.id, profile_id=PERFIL_DOCENTE
    )
    _requerimento_enviado(inscricao, "27 98888 7766")
    identificar(client, MARIA)

    corpo = client.get(_tela(inscricao)).content.decode()

    assert f'value="{OUTRO}"' in corpo, "na forma em que a inscrição guarda"
    inscricao.refresh_from_db()
    assert inscricao.telefone == ""


def test_o_celular_do_requerimento_em_rascunho_nao_vai_ao_campo(
    client, com_requerimento_na_inscricao, candidatos_registrados
):
    """Só o enviado é fonte: o rascunho do Requerimento pode ter um número pela metade."""
    inscricao = abrir_inscricao(
        identidade=MARIA, edital_id=com_requerimento_na_inscricao.id, profile_id=PERFIL_DOCENTE
    )
    preencher.abrir_rascunho(inscricao=inscricao)
    preencher.gravar(inscricao=inscricao, dados={"telefone_celular": OUTRO}, expected_revision=None)
    identificar(client, MARIA)

    corpo = client.get(_tela(inscricao)).content.decode()

    assert 'name="telefone" value=""' in corpo


def test_celular_que_a_inscricao_nao_aceita_nao_vai_ao_campo(
    client, com_requerimento_na_inscricao, candidatos_registrados
):
    """O Requerimento guarda o celular como a pessoa o escreveu; a inscrição só oferece o que
    ela mesma aceita."""
    inscricao = abrir_inscricao(
        identidade=MARIA, edital_id=com_requerimento_na_inscricao.id, profile_id=PERFIL_DOCENTE
    )
    _requerimento_enviado(inscricao, "+351 912 345 678")
    identificar(client, MARIA)

    corpo = client.get(_tela(inscricao)).content.decode()

    assert 'name="telefone" value=""' in corpo
