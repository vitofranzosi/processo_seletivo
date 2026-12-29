"""A tentativa recusada deixa registro, e nada do que a pessoa vê muda (235, US1)."""

import json
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from processo_seletivo.apoio.application import tentativas as servico
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.inscricoes.models import Inscricao
from tests.fixtures.cancelamento import enviar, fechar_o_prazo
from tests.fixtures.candidato import JOAO, MARIA, PERFIL_TECNICO, identificar, imagem, pdf
from tests.fixtures.selecao import DOCUMENTO_DE_TODOS, DOCUMENTO_DO_PERFIL

# `transaction=True`: o registro nasce depois de a transação do comando se desfazer, e é isso que se
# prova aqui.
pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.integration]


def _enviar(client, inscricao, **campos):
    return client.post(reverse("portal:revisao", args=[inscricao.id]), campos)


def _anexar(client, inscricao, arquivo=None):
    return client.post(
        reverse("portal:enviar-documento", args=[inscricao.id, DOCUMENTO_DE_TODOS]),
        {"arquivo": arquivo} if arquivo else {},
    )


def test_o_envio_sem_documento_fica_registrado_com_o_que_faltava(client, maria, tentativas):
    antes = timezone.now()
    eventos = RegistroAuditoria.objects.count()

    resposta = _enviar(client, maria, veracidade="on", ciencia="on")

    assert "Falta enviar" in resposta.content.decode()
    (registro,) = tentativas()
    assert (registro.ato, registro.natureza) == (nomes.ENVIAR_INSCRICAO, nomes.RECUSA)
    assert registro.motivo == "missing_required_documents"
    assert set(registro.detalhe["requisitos"]) == {
        str(DOCUMENTO_DE_TODOS),
        str(DOCUMENTO_DO_PERFIL),
    }
    assert registro.pessoa == MARIA.subject
    assert (registro.inscricao_id, registro.edital_id) == (maria.id, maria.edital_id)
    assert antes <= registro.ocorrida_em <= timezone.now()
    assert registro.correlacao and registro.referencia
    # É tentativa, e não ato: nada foi à trilha (decisão 002).
    assert RegistroAuditoria.objects.count() == eventos


def test_o_instante_e_o_da_chegada_e_nao_o_da_recusa(client, maria, tentativas, monkeypatch):
    """Joana às 16h58: o que se guarda é quando o pedido chegou, por mais que ele demore."""
    from processo_seletivo.portal import views

    original = views.enviar_inscricao
    durante = []

    def demorado(**campos):
        durante.append(timezone.now())
        return original(**campos)

    monkeypatch.setattr(views, "enviar_inscricao", demorado)
    _enviar(client, maria, veracidade="on", ciencia="on")
    (registro,) = tentativas()
    assert registro.ocorrida_em < durante[0]


@pytest.mark.parametrize(
    ("arquivo", "motivo"),
    [
        (lambda: imagem("cpf-da-maria-12345678909.pdf"), "file_is_an_image"),
        (lambda: SimpleUploadedFile("vazio.pdf", b"", "application/pdf"), None),
        (lambda: None, "file_missing"),
    ],
)
def test_o_arquivo_recusado_diz_requisito_e_tamanho_e_nunca_o_nome(
    client, maria, tentativas, arquivo, motivo
):
    enviado = arquivo()
    tamanho = enviado.size if enviado else None

    _anexar(client, maria, enviado)

    (registro,) = tentativas()
    assert registro.ato == nomes.ANEXAR_DOCUMENTO
    assert motivo is None or registro.motivo == motivo
    assert registro.detalhe["requisitos"] == [str(DOCUMENTO_DE_TODOS)]
    if tamanho:
        assert registro.detalhe["tamanho"] == tamanho
    gravado = json.dumps(registro.detalhe) + registro.motivo + registro.endereco
    assert ".pdf" not in gravado and "12345678909" not in gravado


def test_fora_do_prazo_abrir_e_enviar_ficam_registrados(client, pronta, tentativas, monkeypatch):
    monkeypatch.setattr(
        "processo_seletivo.inscricoes.application.rascunho.recebe_inscricoes",
        lambda *_a, **_k: False,
    )

    _enviar(client, pronta, veracidade="on", ciencia="on")
    client.post(reverse("portal:inscrever", args=[pronta.edital_id, PERFIL_TECNICO]))

    atos = {(registro.ato, registro.motivo) for registro in tentativas()}
    assert atos == {
        (nomes.ENVIAR_INSCRICAO, "registration_closed"),
        (nomes.ABRIR_INSCRICAO, "registration_closed"),
    }
    assert Inscricao.objects.get(pk=pronta.pk).status == Inscricao.Status.RASCUNHO


def test_o_cancelamento_com_codigo_errado_e_fora_do_prazo(
    client, inscricao_de_maria, tentativas, monkeypatch
):
    enviada = enviar(inscricao_de_maria)
    identificar(client, MARIA)
    client.post(reverse("portal:cancelar-inscricao", args=[enviada.id]), {"motivo": "OUTRO"})
    client.post(
        reverse("portal:confirmar-cancelamento", args=[enviada.id]),
        {"codigo": "000000", "ciente": "sim"},
    )
    fechar_o_prazo(monkeypatch)
    client.get(reverse("portal:cancelar-inscricao", args=[enviada.id]))
    assert len(tentativas()) == 1, "abrir a página fora do prazo não é tentar cancelar"
    client.post(reverse("portal:cancelar-inscricao", args=[enviada.id]), {"motivo": "OUTRO"})

    registros = tentativas()
    assert [registro.ato for registro in registros] == [nomes.CANCELAR_INSCRICAO] * 2
    assert registros[0].motivo != registros[1].motivo


def test_a_inscricao_alheia_nao_escreve_nada(client, pronta, tentativas):
    """FR-13706: quem monta endereço recebe o 404 de sempre, e não enche a tabela."""
    identificar(client, JOAO)
    assert _enviar(client, pronta, veracidade="on").status_code == 404
    assert _anexar(client, pronta, pdf()).status_code == 404
    assert tentativas() == []


def test_a_falha_ao_gravar_nao_muda_a_resposta(client, maria, tentativas, monkeypatch, logs):  # noqa: F811
    esperada = _enviar(client, maria, veracidade="on", ciencia="on")

    def quebrado(*_args, **_kwargs):
        raise RuntimeError("segredo@exemplo.test")

    monkeypatch.setattr(TentativaNaoConcluida.objects, "create", quebrado)
    recebida = _enviar(client, maria, veracidade="on", ciencia="on")

    assert recebida.status_code == esperada.status_code
    assert "Falta enviar" in recebida.content.decode()
    assert len(tentativas()) == 1
    falha = [linha for linha in logs if "registro_da_tentativa_falhou" in linha]
    assert len(falha) == 1 and "segredo@" not in falha[0]


def test_ha_um_teto_por_pessoa_em_cada_dia(client, maria, tentativas, monkeypatch):
    monkeypatch.setattr(servico, "TETO_POR_DIA", 2)
    for _ in range(4):
        _enviar(client, maria, veracidade="on", ciencia="on")
    assert len(tentativas()) == 2
    # O teto é do dia: o que é de ontem não impede o de hoje.
    TentativaNaoConcluida.objects.update(ocorrida_em=timezone.now() - timedelta(days=2))
    _enviar(client, maria, veracidade="on", ciencia="on")
    assert len(tentativas()) == 3


def test_a_pagina_que_quebra_muito_nao_cala_as_outras(tentativas, monkeypatch):
    """Falha sem pessoa conta por página: o código de referência das outras continua nascendo."""
    monkeypatch.setattr(servico, "TETO_POR_DIA", 2)

    def falhar(pagina):
        return servico.registrar(
            nomes.PAGINA,
            motivo=nomes.MOTIVO_DA_FALHA,
            natureza=nomes.FALHA,
            detalhe={"pagina": pagina},
        )

    assert [falhar("interface:lista") for _ in range(3)] == [True, True, False]
    assert falhar("portal:vitrine")


def test_as_recusas_do_dia_nao_calam_a_falha(tentativas, monkeypatch):
    """Quem recebeu um código de referência precisa ser achado por ele."""
    monkeypatch.setattr(servico, "TETO_POR_DIA", 1)
    recusa = {"motivo": "file_not_pdf", "pessoa": MARIA.subject}
    assert servico.registrar(nomes.ANEXAR_DOCUMENTO, **recusa)
    assert not servico.registrar(nomes.ANEXAR_DOCUMENTO, **recusa)
    assert servico.registrar(
        nomes.ANEXAR_DOCUMENTO,
        motivo=nomes.MOTIVO_DA_FALHA,
        natureza=nomes.FALHA,
        pessoa=MARIA.subject,
    )


def test_o_robo_que_troca_de_endereco_nao_enche_a_tabela(tentativas, monkeypatch):
    monkeypatch.setattr(servico, "TETO_DA_REDE_POR_HORA", 3)
    for n in range(5):
        servico.registrar(
            nomes.PEDIR_CODIGO, motivo=servico.LIMITE_POR_ORIGEM, endereco=f"r{n}@exemplo.test"
        )
    assert len(tentativas()) == 3


def test_o_motivo_do_limite_da_rede_e_o_do_desafio():
    from processo_seletivo.identidade.application import desafio

    assert servico.LIMITE_POR_ORIGEM == desafio.TETO_DA_ORIGEM


def test_o_ato_que_da_certo_nao_deixa_tentativa(client, pronta, tentativas):
    resposta = _enviar(client, pronta, veracidade="on", ciencia="on")
    assert resposta.status_code == 302
    assert tentativas() == []


def test_o_segundo_clique_de_enviar_nao_inventa_recusa(client, pronta, tentativas):
    """O primeiro conclui; o segundo encontra a inscrição enviada e vai ao comprovante (EC-3)."""
    _enviar(client, pronta, veracidade="on", ciencia="on")
    assert _enviar(client, pronta, veracidade="on", ciencia="on").status_code == 302
    assert tentativas() == []


# --- O recurso, a convocação e a renúncia: os atos de depois da inscrição -------------------------


def test_o_recurso_recusado_nao_guarda_o_texto(
    client, gestor, api_client, manager_headers, process_payload, tentativas
):
    from tests.fixtures.divulgacao import (
        emitir,
        entrar_como_titular,
        montar_marco,
        pontuar,
        publicar_o_ato,
    )
    from tests.fixtures.edital import cabe_recurso

    cenario = montar_marco(
        gestor,
        api_client,
        manager_headers,
        process_payload,
        seed=95,
        codigo="0795",
        janela_recursal=cabe_recurso(),
    )
    cenario["inscricoes"] = pontuar(
        cenario, gestor, ["90.0000", "70.0000"], primeiro=951, sufixo="95"
    )
    cenario["ato"] = emitir(cenario, gestor, chave="emitir-235")
    publicada = publicar_o_ato(cenario)
    inscricao = cenario["inscricoes"][1]
    entrar_como_titular(client, inscricao)
    client.post(
        reverse("portal:recorrer", args=[inscricao.id]),
        {"objeto": f"publicacao:{publicada.pk}", "fundamentacao": "   "},
    )
    (registro,) = tentativas()
    assert (registro.ato, registro.natureza) == (nomes.RECORRER, nomes.RECUSA)
    assert registro.pessoa == inscricao.identity_subject


@pytest.fixture
def convocada(client, gestor, api_client, manager_headers, process_payload):
    from tests.fixtures.duas_listas import montar_duas_listas
    from tests.fixtures.renuncia import identidade_de

    montado = montar_duas_listas(gestor, api_client, manager_headers, process_payload)
    montado.publicar(*montado.chamar_nas_duas())
    identificar(client, identidade_de(montado.pessoa))
    return montado


def test_a_renuncia_sem_declaracao_fica_registrada(client, convocada, tentativas):
    import re

    pagina = client.get(reverse("portal:renunciar-a-vaga", args=[convocada.pessoa]))
    leitura = re.search(r'name="leitura" value="([^"]*)"', pagina.content.decode()).group(1)
    client.post(reverse("portal:renunciar-a-vaga", args=[convocada.pessoa]), {"leitura": leitura})
    client.post(reverse("portal:confirmar-renuncia", args=[convocada.pessoa]), {"codigo": "000000"})
    (registro,) = tentativas()
    assert (registro.ato, str(registro.inscricao_id)) == (nomes.RENUNCIAR, str(convocada.pessoa))
