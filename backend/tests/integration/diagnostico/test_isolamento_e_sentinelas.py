"""O diagnóstico não toca o certame, não envia nada e não diz segredo (222, SC-6002, SC-6003).

São as duas promessas que tornam seguro rodá-lo em produção de cinco em cinco minutos:

- **isolamento** (FR-12401, FR-12402): cem execuções completas, e nenhuma tabela nem arquivo do
  certame muda;
- **sentinelas** (FR-12403, FR-12404): segredos e dados pessoais plantados no ambiente não aparecem
  em saída, registro nem log, com o ambiente bom e com o ambiente quebrado.
"""

import json
import os
import uuid
from datetime import timedelta

import pytest
from django.core import mail
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico import rotinas as registro_de_rotinas
from processo_seletivo.diagnostico.application import executar, saida
from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.models import ExecucaoDeRotina, ExecucaoDoDiagnostico
from tests.integration.diagnostico.conftest import so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

DO_DIAGNOSTICO = ("diagnostico_execucaododiagnostico", "diagnostico_execucaoderotina")


def _retrato_do_banco():
    """Contagem e resumo de cada tabela que não é do diagnóstico."""
    retrato = {}
    with connection.cursor() as cursor:
        tabelas = [
            tabela
            for tabela in connection.introspection.table_names(cursor)
            if tabela not in DO_DIAGNOSTICO
        ]
        for tabela in tabelas:
            cursor.execute(
                f"SELECT count(*), md5(coalesce(string_agg(t::text, ',' ORDER BY t::text), '')) "  # noqa: S608
                f'FROM "{tabela}" t'
            )
            retrato[tabela] = cursor.fetchone()
    return retrato


def _retrato_do_disco(raiz):
    return sorted(
        (str(caminho.relative_to(raiz)), caminho.stat().st_size)
        for caminho in raiz.rglob("*")
        if caminho.is_file()
    )


@so_no_postgresql
def test_cem_execucoes_completas_nao_mudam_o_certame_nem_enviam_nada(
    inscricao_de_maria, raiz_de_arquivos
):
    """SC-6002."""
    from tests.fixtures.comissao import anexar

    anexar(inscricao_de_maria, uuid.uuid4())
    banco_antes, disco_antes = _retrato_do_banco(), _retrato_do_disco(raiz_de_arquivos)
    assert banco_antes["inscricoes_inscricao"][0] == 1

    for _ in range(100):
        executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO)

    assert _retrato_do_banco() == banco_antes
    assert _retrato_do_disco(raiz_de_arquivos) == disco_antes
    assert mail.outbox == []
    assert ExecucaoDoDiagnostico.objects.count() == 100


# --- Sentinelas ---------------------------------------------------------------------------------

SEGREDOS = {
    "senha do correio": "senha-do-correio-sentinela",
    "chave da aplicação": "chave-da-aplicacao-sentinela-" + "x" * 30,
    "credencial do assistente": "credencial-do-assistente-sentinela",
    "senha do diretório": "senha-do-diretorio-sentinela",
    "conta técnica do diretório": "cn=conta-tecnica-sentinela",
    "senha do banco": "senha-do-banco-sentinela",
}
PESSOAIS = {
    "cpf": "123.456.789-09",
    "cpf sem pontuação": "12345678909",
    "e-mail do pedido de código": "candidata-sentinela@exemplo.test",
    "login de quem registrou o ensaio": "fulano.sentinela",
}


def _plantar(settings, tmp_path, *, quebrado):
    from processo_seletivo.identidade.models import DesafioDeAcesso

    settings.SECRET_KEY = SEGREDOS["chave da aplicação"]
    settings.ASSISTENTE_CREDENCIAL = SEGREDOS["credencial do assistente"]
    settings.LDAP_IFES_BIND_DN = SEGREDOS["conta técnica do diretório"]
    segredo_do_diretorio = tmp_path / "bind.senha"
    segredo_do_diretorio.write_text(SEGREDOS["senha do diretório"], encoding="utf-8")
    settings.LDAP_IFES_BIND_SENHA_ARQUIVO = str(segredo_do_diretorio)
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = (
        "processo_seletivo.seguranca.provedores.ldap_ifes.ProvedorLDAPIfes"
    )
    settings.LDAP_IFES_URIS = ("ldaps://diretorio.nao-existe.invalid:636",)
    settings.DATABASES["default"]["PASSWORD"] = settings.DATABASES["default"]["PASSWORD"]

    agora = timezone.now()
    DesafioDeAcesso.objects.create(
        email_canonico=PESSOAIS["e-mail do pedido de código"],
        finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
        codigo_hash="x",
        expira_em=agora + timedelta(minutes=10),
        criado_em=agora - timedelta(minutes=5),
        envio=DesafioDeAcesso.Envio.NAO_ENVIADO if quebrado else DesafioDeAcesso.Envio.ACEITO,
    )

    pasta = tmp_path / "evidencias"
    pasta.mkdir()
    conteudo = (
        "isto não é chave e valor"
        if quebrado
        else f"obtida_em={agora.isoformat()}\nresponsavel=CGTI\n"
        f"registrada_por={PESSOAIS['login de quem registrou o ensaio']}\n"
    )
    for nome in ("backup", "restauracao", "verificacao-externa"):
        (pasta / nome).write_text(conteudo, encoding="utf-8")
        os.chmod(pasta / nome, 0o440)
    os.chmod(pasta, 0o550)
    settings.DIAGNOSTICO_EVIDENCIAS_DIR = str(pasta)
    if quebrado:
        settings.DIAGNOSTICO_VOLUMES = ("/volume/que/nao/existe",)
    return pasta


@pytest.mark.skipif(os.geteuid() == 0, reason="como root a recusa por escrita vale sempre")
@pytest.mark.parametrize("quebrado", [False, True], ids=["ambiente bom", "ambiente quebrado"])
def test_nenhum_segredo_e_nenhum_dado_pessoal_saem_do_diagnostico(
    quebrado, settings, tmp_path, correio_falso, inscricao_de_maria, logs
):
    """SC-6003: na saída legível, na estruturada, nos registros e nos logs."""
    from tests.fixtures.comissao import anexar

    documento = anexar(inscricao_de_maria, uuid.uuid4())
    if quebrado:
        os.remove(documento.arquivo.path)
    correio_falso(aceita_a_conta=not quebrado)
    assert settings.EMAIL_HOST_PASSWORD == SEGREDOS["senha do correio"]
    pasta = _plantar(settings, tmp_path, quebrado=quebrado)
    try:
        dados = executar.executar(conjunto=nomes.COMPLETA, origem=nomes.DO_COMANDO).dados
        registro_de_rotinas.registrar(
            nomes.ROTINA_LIMPEZA, iniciada_em=timezone.now(), sucesso=not quebrado, resumo="3 itens"
        )
    finally:
        os.chmod(pasta, 0o750)

    situacoes = {v["codigo"]: v["situacao"] for v in dados["verificacoes"]}
    if quebrado:
        # O cenário quebrou de verdade o que devia: cada verificação chegou ao ramo de erro dela.
        assert situacoes["correio-conexao"] == nomes.FALHA
        assert situacoes["documentos-integridade"] == nomes.FALHA
        assert situacoes["diretorio-institucional"] == nomes.FALHA
        assert situacoes["evidencia-backup"] == nomes.NAO_VERIFICADO
        assert situacoes["volumes"] == nomes.NAO_VERIFICADO
        assert situacoes["entrada-dos-candidatos"] == nomes.FALHA
    else:
        assert situacoes["correio-conexao"] == nomes.OPERACIONAL
        assert situacoes["evidencia-backup"] == nomes.OPERACIONAL

    escrito = "\n".join(
        [
            saida.legivel(dados),
            saida.estruturada(dados),
            json.dumps(
                list(ExecucaoDoDiagnostico.objects.values("resultados", "capacidades", "versao")),
                ensure_ascii=False,
                default=str,
            ),
            json.dumps(list(ExecucaoDeRotina.objects.values()), ensure_ascii=False, default=str),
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
        assert valor not in escrito, f"{rotulo} apareceu no que o diagnóstico escreveu"
    # O que a saída diz do correio é a presença da senha, e o servidor.
    assert "senha presente" in escrito
