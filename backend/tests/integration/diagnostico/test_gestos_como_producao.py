"""Os gestos da página, com os privilégios da role de produção (223).

A suíte conecta como superusuário, e o superusuário passa por cima de toda negação de privilégio.
Aqui cada gesto roda inteiro com `SET ROLE` para a role de runtime — a trava consultiva, a
execução da `222` dentro da transação do pedido, o `SELECT ... FOR UPDATE` da mensagem, a gravação
na trilha e a exclusão da limpeza —, para que nenhum deles dependa de um privilégio que só a suíte
tem.
"""

from datetime import timedelta

import pytest

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.diagnostico import rotinas
from processo_seletivo.diagnostico.application import (
    historico,
    mensagem_de_teste,
    pagina,
    relatorio,
    verificacao_pedida,
)
from processo_seletivo.diagnostico.domain import degraus, nomes
from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico, MensagemDeTeste
from processo_seletivo.interface import diagnostico_do_ambiente_pdf as pdf
from tests.fixtures.diagnostico import administradora, ator_de, gravar_mensagem
from tests.integration.diagnostico.conftest import so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration, so_no_postgresql]


def test_os_gestos_cabem_nos_privilegios_da_role_de_producao(
    como_producao, correio_falso, raiz_de_arquivos
):
    correio_falso()
    ines = administradora()
    ator = ator_de(ines)
    antiga = gravar_mensagem(ines, ha=timedelta(days=120))

    with como_producao():
        registro = verificacao_pedida.pedir(ator)
        mensagem = mensagem_de_teste.enviar(ator)
        mensagem_de_teste.informar_recebimento(ator, mensagem.id, degraus.CAIXA_DE_ENTRADA)
        dados = pagina.ler(ator)
        emitido = relatorio.emitir(ator, pdf.compor)
        fatos = historico.ler()
        removidas = rotinas.apagar_mensagens_de_teste_antigas()

    assert (registro.origem, registro.autor) == (nomes.DE_PESSOA, ines)
    # Como a role de produção, a proteção dos registros imutáveis é lida como ela é de verdade.
    situacoes = {v["codigo"]: v["situacao"] for v in registro.resultados}
    assert situacoes["registros-imutaveis"] == nomes.OPERACIONAL
    assert situacoes["banco"] == nomes.OPERACIONAL
    assert mensagem.envio == degraus.ACEITA
    assert dados["degraus"]["lista"][3]["situacao"] == nomes.OPERACIONAL
    assert emitido.conteudo.startswith(b"%PDF-")
    assert len(fatos) == 3
    assert removidas == 1 and not MensagemDeTeste.objects.filter(id=antiga.id).exists()
    assert ExecucaoDoDiagnostico.objects.count() == 1
    assert RegistroAuditoria.objects.filter(operation__startswith="ambiente.").count() == 4
