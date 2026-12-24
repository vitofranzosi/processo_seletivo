"""A página, o relatório, a mensagem, a trilha e o log não dizem segredo nem dado pessoal (223).

O mesmo cenário de sentinelas da `222` — segredos plantados no ambiente, dado pessoal plantado no
banco, com o ambiente bom e com o ambiente quebrado —, agora percorrido **pela tela**: a
Administradora institucional pede a verificação completa, envia a mensagem de teste, abre a página
e baixa o relatório. Nada do que ela vê, recebe ou deixa registrado traz um valor-sentinela
(FR-12508, FR-12553, FR-12563, SC-6103).
"""

import json
import os
import uuid

import pytest
from django.urls import reverse

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico.domain import degraus
from processo_seletivo.diagnostico.models import MensagemDeTeste
from tests.fixtures import diagnostico as estado
from tests.fixtures import provedor_simulado
from tests.integration.diagnostico.test_isolamento_e_sentinelas import (
    PESSOAIS,
    SEGREDOS,
    _plantar,
)
from tests.interface.test_fluxo import texto_de_pdf_bytes
from tests.seguranca.apoio import entrar

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

PAGINA = reverse("interface:diagnostico-do-ambiente")
VERIFICAR = reverse("interface:diagnostico-do-ambiente-verificar")
MENSAGEM = reverse("interface:diagnostico-do-ambiente-mensagem")
RELATORIO = reverse("interface:diagnostico-do-ambiente-relatorio")


@pytest.mark.skipif(os.geteuid() == 0, reason="como root a recusa por escrita vale sempre")
@pytest.mark.parametrize("quebrado", [False, True], ids=["ambiente bom", "ambiente quebrado"])
def test_nada_do_que_a_pagina_mostra_envia_ou_registra_traz_sentinela(
    quebrado, settings, tmp_path, client, correio_falso, inscricao_de_maria, logs
):
    """SC-6103: na página, na confirmação, no relatório, na mensagem, na trilha e no log."""
    from tests.fixtures.comissao import anexar

    documento = anexar(inscricao_de_maria, uuid.uuid4())
    if quebrado:
        os.remove(documento.arquivo.path)
    servidor = correio_falso(aceita_a_conta=not quebrado)
    pasta = _plantar(settings, tmp_path, quebrado=quebrado)
    # O plantio troca a chave da aplicação, o que derrubaria uma sessão já aberta, e aponta a
    # entrada para o diretório: a pessoa entra depois dele, pelo provedor simulado.
    provedor_simulado.limpar()
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = provedor_simulado.CAMINHO
    estado.administradora()
    assert entrar(client, "ines", nome="Inês Institucional", email="ines@exemplo.test")
    try:
        assert client.post(VERIFICAR).status_code == 302
        confirmacao = client.get(MENSAGEM)
        assert client.post(MENSAGEM).status_code == 302
        pagina = client.get(f"{PAGINA}?feito=mensagem")
        relatorio = client.post(RELATORIO)
    finally:
        os.chmod(pasta, 0o750)
        provedor_simulado.limpar()

    assert pagina.status_code == 200 and relatorio.status_code == 200
    mensagem = MensagemDeTeste.objects.get()
    if quebrado:
        # O cenário quebrou de verdade o que devia: a mensagem foi recusada pela conta.
        assert (mensagem.envio, mensagem.recusa) == (degraus.NAO_ACEITA, degraus.AUTENTICACAO)
        assert "Ambiente comprometido" in pagina.content.decode()
    else:
        assert mensagem.envio == degraus.ACEITA
        assert len(servidor.mensagens) == 1
    eventos = list(
        RegistroAuditoria.objects.filter(operation__startswith="ambiente.").values(
            "operation", "new_state", "previous_state", "reason", "detalhe"
        )
    )
    assert {e["operation"] for e in eventos} == {
        "ambiente.verificacao_pedida",
        "ambiente.mensagem_de_teste",
        "ambiente.relatorio_gerado",
    }

    texto_do_relatorio = " ".join(texto_de_pdf_bytes(relatorio.content).split())
    escrito = "\n".join(
        [
            pagina.content.decode(),
            confirmacao.content.decode(),
            texto_do_relatorio,
            *(recebida["conteudo"] for recebida in servidor.mensagens),
            json.dumps(eventos, ensure_ascii=False, default=str),
            json.dumps(list(MensagemDeTeste.objects.values()), ensure_ascii=False, default=str),
            *logs,
        ]
    )
    identificadores = {
        "id da inscrição": str(inscricao_de_maria.id),
        "id do documento": str(documento.id),
        "nome do arquivo": documento.nome_original,
    }
    for rotulo, valor in {**SEGREDOS, **PESSOAIS, **identificadores}.items():
        if rotulo == "senha do banco":
            continue  # plantada só como lembrete: a suíte conecta sem senha
        assert valor not in escrito, f"{rotulo} apareceu no que a página escreveu"
    # O segredo só como presença, e o endereço de serviço só como servidor e porta (FR-12508).
    assert "senha presente" in pagina.content.decode()
    assert f"127.0.0.1:{servidor.porta}" in pagina.content.decode()
    assert "senha presente" in texto_do_relatorio
    # O relatório traz só o nome de quem o gerou, e nenhum endereço de e-mail de pessoa (FR-12553).
    assert texto_do_relatorio.count("Inês Institucional") == 1
    assert "ines@exemplo.test" not in texto_do_relatorio
    # O registro da mensagem e a trilha não guardam o endereço de destino (FR-12550).
    assert "ines@exemplo.test" not in json.dumps(
        [eventos, list(MensagemDeTeste.objects.values())], default=str
    )
    assert "ines@exemplo.test" not in "\n".join(logs)
