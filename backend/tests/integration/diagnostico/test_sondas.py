"""As verificações que leem o próprio ambiente: versão, banco, arquivos, documentos e rotinas (222).

Cada caso chama a sonda direto, com o contexto que a execução lhe daria. O que a execução faz em
volta — medir, limitar, capturar — está em `test_execucao.py`.
"""

import hashlib
import os
import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico import rotinas as registro_de_rotinas
from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.models import ExecucaoDeRotina, ExecucaoDoDiagnostico
from processo_seletivo.diagnostico.sondas import (
    ambiente,
    arquivos,
    banco,
    diretorio,
    documentos,
    entrada,
    infraestrutura,
    rotinas,
    sorteio,
)
from processo_seletivo.inscricoes.application.rascunho import (
    ator_do_candidato as confirmacao_ator,
)
from tests.fixtures.comissao import inscrever
from tests.integration.diagnostico.conftest import contexto, so_no_postgresql

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


# --- Ambiente ----------------------------------------------------------------------------------


def test_a_versao_vem_do_arquivo_que_a_implantacao_grava(settings, tmp_path):
    """FR-12416, D-011."""
    arquivo = tmp_path / "REVISION"
    arquivo.write_text(
        "commit=2e4eab76ae4fd36203bce3f9f139d20d42d4cf20\nref=main\n"
        "construida_em=2026-12-22T14:10:00-03:00\nconstruida_por=fulano\n",
        encoding="utf-8",
    )
    settings.VERSAO_ARQUIVO = str(arquivo)

    lida = ambiente.versao(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "2e4eab76ae4f" in lida.evidencia and "2026-12-22T14:10" in lida.evidencia
    # Quem construiu é login de gente do servidor: não vai ao resultado (FR-12404).
    assert "fulano" not in lida.evidencia


def test_sem_o_arquivo_de_versao_e_nao_verificado(settings, tmp_path):
    """O caso-limite "arquivo de versão ausente"."""
    settings.VERSAO_ARQUIVO = str(tmp_path / "nao-existe")
    assert ambiente.versao(contexto()).situacao == nomes.NAO_VERIFICADO
    assert ambiente.ler_versao() is None


def test_o_modo_do_ambiente_diz_o_que_esta_ligado_sem_dizer_valor(settings):
    """FR-12417: nomes de recursos, nunca o conteúdo de uma variável."""
    settings.AMBIENTE_DE_PRODUCAO = True
    settings.DEBUG = False
    for nome, _ in ambiente.DE_DEMONSTRACAO:
        setattr(settings, nome, False)
    settings.ASSISTENTE_SERVICO = "ollama-endereco-interno-sentinela"
    settings.INTEGRACAO_IFES_ADS = False

    lida = ambiente.modo_do_ambiente(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert lida.evidencia.startswith("Produção")
    assert "assistente" in lida.evidencia and "sentinela" not in lida.evidencia
    assert "Desligados: " in lida.evidencia and "eventos de conversão" in lida.evidencia


def test_recurso_de_demonstracao_ligado_e_atencao(settings):
    settings.AMBIENTE_DE_PRODUCAO = False
    settings.INTERFACE_SELETOR_IDENTIDADE = True
    lida = ambiente.modo_do_ambiente(contexto())
    assert lida.situacao == nomes.ATENCAO
    assert "seletor de identidade" in lida.evidencia


@so_no_postgresql
def test_a_data_e_hora_compara_aplicacao_e_banco_e_diz_o_que_nao_prova():
    """FR-12420, e o caso-limite "relógio do servidor errado"."""
    lida = ambiente.data_e_hora(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "Não prova a sincronia com a hora oficial" in lida.evidencia


# --- Banco -------------------------------------------------------------------------------------


@so_no_postgresql
def test_o_banco_le_e_grava_sem_deixar_dado():
    """FR-12418, FR-12401: a tabela temporária some com a transação."""
    lida = banco.banco(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    with connection.cursor() as cursor:
        cursor.execute("SELECT to_regclass('diagnostico_gravacao')")
        assert cursor.fetchone()[0] is None


def test_a_estrutura_atualizada_e_operacional():
    lida = banco.estrutura(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert "nenhuma pendente" in lida.evidencia


def test_migration_pendente_e_falha(monkeypatch):
    from django.db.migrations.executor import MigrationExecutor

    monkeypatch.setattr(MigrationExecutor, "migration_plan", lambda self, alvos: [("x", False)])
    lida = banco.estrutura(contexto())
    assert lida.situacao == nomes.FALHA and "1 migrações pendentes" in lida.evidencia


@so_no_postgresql
def test_as_duas_camadas_da_protecao_pelo_papel_de_producao(como_producao):
    """FR-12419: privilégio ausente **e** gatilho ativo, lidos pelo papel da aplicação."""
    from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

    total = len(TABELAS_APPEND_ONLY)
    with como_producao():
        lida = banco.registros_imutaveis(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert f"{total} de {total} tabelas sem alteração" in lida.evidencia
    assert f"{total} de {total} com gatilho ativo" in lida.evidencia


@so_no_postgresql
def test_o_papel_que_pode_alterar_uma_tabela_protegida_e_falha():
    """A suíte conecta como superusuário, que pode tudo: é exatamente o que a verificação acusa."""
    lida = banco.registros_imutaveis(contexto())
    assert lida.situacao == nomes.FALHA
    assert lida.evidencia.startswith("0 de ")


@so_no_postgresql
@pytest.mark.django_db(transaction=True)
def test_um_gatilho_desabilitado_e_falha(como_producao):
    """A segunda camada, sozinha: o privilégio continua ausente, e o gatilho não protege mais."""
    tabela = "auditoria_registroauditoria"
    with connection.cursor() as cursor:
        cursor.execute(f"ALTER TABLE {tabela} DISABLE TRIGGER USER")
    try:
        with como_producao():
            lida = banco.registros_imutaveis(contexto())
        assert lida.situacao == nomes.FALHA
        assert "com gatilho ativo" in lida.evidencia
    finally:
        with connection.cursor() as cursor:
            cursor.execute(f"ALTER TABLE {tabela} ENABLE TRIGGER USER")


# --- Arquivos ----------------------------------------------------------------------------------


def test_a_gravacao_escreve_rele_e_apaga_numa_area_isolada(raiz_de_arquivos):
    """FR-12421, FR-12401."""
    lida = arquivos.gravacao(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    isolada = raiz_de_arquivos / arquivos.AREA_ISOLADA
    assert isolada.is_dir() and list(isolada.iterdir()) == []


def test_sem_a_raiz_declarada_a_gravacao_e_nao_configurada(settings):
    settings.ARQUIVOS_CANDIDATOS_RAIZ = ""
    assert arquivos.gravacao(contexto()).situacao == nomes.NAO_CONFIGURADO


@pytest.mark.skipif(os.geteuid() == 0, reason="root grava em qualquer lugar")
def test_a_raiz_sem_escrita_e_falha(raiz_de_arquivos):
    os.chmod(raiz_de_arquivos, 0o500)
    try:
        lida = arquivos.gravacao(contexto())
    finally:
        os.chmod(raiz_de_arquivos, 0o700)
    assert lida.situacao == nomes.FALHA and "PermissionError" in lida.evidencia


def test_os_volumes_medem_a_raiz_a_area_temporaria_e_os_declarados(
    raiz_de_arquivos, settings, tmp_path
):
    """FR-12422."""
    settings.DIAGNOSTICO_VOLUMES = (str(tmp_path),)
    lida = arquivos.volumes(contexto())
    assert lida.situacao in (nomes.OPERACIONAL, nomes.ATENCAO, nomes.FALHA)
    assert "Documentos:" in lida.evidencia and "Área temporária:" in lida.evidencia
    assert str(tmp_path) in lida.evidencia and "GiB livres" in lida.evidencia


def test_o_volume_declarado_que_nao_se_le_e_nao_verificado(raiz_de_arquivos, settings, monkeypatch):
    """O caso-limite "volume declarado que a aplicação não consegue ler"."""
    monkeypatch.setattr(arquivos.tolerancias, "do_volume", lambda **medidas: nomes.OPERACIONAL)
    settings.DIAGNOSTICO_VOLUMES = ("/caminho/que/nao/existe",)
    lida = arquivos.volumes(contexto())
    assert lida.situacao == nomes.NAO_VERIFICADO
    assert "/caminho/que/nao/existe" in lida.evidencia


def test_o_volume_cheio_e_falha_mesmo_com_outro_ilegivel(raiz_de_arquivos, settings, monkeypatch):
    monkeypatch.setattr(arquivos.tolerancias, "do_volume", lambda **medidas: nomes.FALHA)
    settings.DIAGNOSTICO_VOLUMES = ("/caminho/que/nao/existe",)
    assert arquivos.volumes(contexto()).situacao == nomes.FALHA


# --- Documentos --------------------------------------------------------------------------------


def test_a_composicao_confere_os_ativos_e_descarta_o_documento():
    """FR-12425: nenhuma publicação nasce do documento de teste."""
    from processo_seletivo.publicacoes.models import Publicacao

    antes = Publicacao.objects.count()
    lida = documentos.composicao(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert Publicacao.objects.count() == antes


def test_sem_nenhum_documento_a_amostra_nao_se_aplica(raiz_de_arquivos):
    """O caso-limite "nenhum documento registrado"."""
    lida = documentos.integridade(contexto())
    assert lida.situacao == nomes.NAO_SE_APLICA


@pytest.fixture
def tres_documentos(inscricao_de_maria):
    from tests.fixtures.comissao import anexar

    return [
        anexar(inscricao_de_maria, uuid.uuid4(), corpo=f"documento {n}".encode()) for n in range(3)
    ]


def test_a_amostra_integra_e_operacional_e_nao_identifica_ninguem(tres_documentos):
    """FR-12423, FR-12404."""
    lida = documentos.integridade(contexto())
    assert lida.situacao == nomes.OPERACIONAL
    assert lida.evidencia.startswith("3 conferidos")
    for documento in tres_documentos:
        assert str(documento.id) not in lida.evidencia
        assert str(documento.inscricao_id) not in lida.evidencia
        assert documento.nome_original not in lida.evidencia


def test_documento_ausente_e_documento_alterado_sao_falha_com_a_quantidade_por_origem(
    tres_documentos,
):
    primeiro, segundo, _ = tres_documentos
    os.remove(primeiro.arquivo.path)
    with open(segundo.arquivo.path, "ab") as arquivo:
        arquivo.write(b"adulterado")

    lida = documentos.integridade(contexto())
    assert lida.situacao == nomes.FALHA
    assert "ausentes: 1 de inscrição" in lida.evidencia.lower()
    assert "diferentes do registrado no envio: 1 de inscrição" in lida.evidencia


def test_a_amostra_interrompida_pelo_tempo_e_atencao_e_diz_quantos_ficaram(tres_documentos):
    """FR-12424, e o caso-limite "amostra interrompida"."""
    lida = documentos.integridade(contexto(segundos=0))
    assert lida.situacao == nomes.ATENCAO
    assert "0 conferidos" in lida.evidencia and "3 ficaram de fora" in lida.evidencia


def test_a_amostra_para_no_teto_de_volume(tres_documentos, monkeypatch):
    monkeypatch.setattr(tolerancias, "AMOSTRA_BYTES", 10)
    lida = documentos.integridade(contexto())
    assert lida.situacao == nomes.ATENCAO


def test_a_amostra_confere_no_maximo_os_duzentos_mais_recentes(tres_documentos, monkeypatch):
    monkeypatch.setattr(tolerancias, "AMOSTRA_DOCUMENTOS", 2)
    lida = documentos.integridade(contexto())
    assert lida.evidencia.startswith("2 conferidos")


def test_o_resultado_de_menos_de_uma_hora_e_reaproveitado(tres_documentos, monkeypatch):
    """FR-12424, D-016: pedir duas vezes na mesma hora não lê duas vezes."""
    agora = timezone.now()
    ExecucaoDoDiagnostico.objects.create(
        conjunto=nomes.COMPLETA,
        origem=nomes.DO_COMANDO,
        iniciada_em=agora - timedelta(minutes=20),
        duracao_ms=1,
        ambiente=nomes.DESENVOLVIMENTO,
        veredito=nomes.PRONTO,
        resultados=[
            {
                "codigo": documentos.CODIGO_DA_AMOSTRA,
                "situacao": nomes.OPERACIONAL,
                "evidencia": "3 conferidos, 0 MiB lidos.",
                "verificado_em": (agora - timedelta(minutes=20)).isoformat(),
            }
        ],
    )
    monkeypatch.setattr(
        documentos, "_resumo_do_arquivo", lambda *a, **k: pytest.fail("releu os arquivos")
    )
    lida = documentos.integridade(contexto(agora=agora))
    assert lida.situacao == nomes.OPERACIONAL and "Reaproveitado" in lida.evidencia

    # Depois de uma hora, lê de novo.
    monkeypatch.undo()
    de_novo = documentos.integridade(contexto(agora=agora + timedelta(minutes=50)))
    assert "Reaproveitado" not in de_novo.evidencia


def test_o_terceiro_pedido_na_mesma_hora_tambem_reaproveita(tres_documentos, monkeypatch):
    """A hora conta da leitura real, e não do último reaproveitamento (achado da revisão)."""
    agora = timezone.now()

    def execucao(ha, evidencia):
        ExecucaoDoDiagnostico.objects.create(
            conjunto=nomes.COMPLETA,
            origem=nomes.DO_COMANDO,
            iniciada_em=agora - ha,
            duracao_ms=1,
            ambiente=nomes.DESENVOLVIMENTO,
            veredito=nomes.PRONTO,
            resultados=[
                {
                    "codigo": documentos.CODIGO_DA_AMOSTRA,
                    "situacao": nomes.OPERACIONAL,
                    "evidencia": evidencia,
                    "verificado_em": (agora - ha).isoformat(),
                }
            ],
        )

    execucao(timedelta(minutes=50), "3 conferidos, 0 MiB lidos.")
    execucao(
        timedelta(minutes=20),
        f"3 conferidos, 0 MiB lidos. {documentos.MARCA_DO_REAPROVEITAMENTO} há pouco.",
    )
    monkeypatch.setattr(
        documentos, "_resumo_do_arquivo", lambda *a, **k: pytest.fail("releu os arquivos")
    )
    lida = documentos.integridade(contexto(agora=agora))
    assert documentos.MARCA_DO_REAPROVEITAMENTO in lida.evidencia
    assert lida.evidencia.count(documentos.MARCA_DO_REAPROVEITAMENTO) == 1

    # Passada a hora da leitura real, lê de novo — ainda que haja um reaproveitamento recente.
    monkeypatch.undo()
    de_novo = documentos.integridade(contexto(agora=agora + timedelta(minutes=15)))
    assert documentos.MARCA_DO_REAPROVEITAMENTO not in de_novo.evidencia


def test_o_resumo_do_documento_e_o_sha256_do_conteudo(tres_documentos):
    """A conferência é contra o resumo real, e não contra o tamanho ou a existência."""
    documento = tres_documentos[0]
    with open(documento.arquivo.path, "rb") as arquivo:
        assert hashlib.sha256(arquivo.read()).hexdigest() == documento.content_hash


# --- Rotinas -----------------------------------------------------------------------------------


def _registro(rotina, *, sucesso_ha=None, desfecho=nomes.SUCESSO, registrada_ha=timedelta(days=30)):
    agora = timezone.now()
    return ExecucaoDeRotina.objects.create(
        rotina=rotina,
        iniciada_em=agora,
        concluida_em=agora,
        desfecho=desfecho,
        ultimo_sucesso_em=None if sucesso_ha is None else agora - sucesso_ha,
        registrada_desde=agora - registrada_ha,
    )


def test_a_rotina_que_nunca_registrou_execucao_e_nao_verificada(settings):
    """FR-12438."""
    settings.AVISOS_AOS_CANDIDATOS = True
    assert rotinas.despacho_dos_avisos(contexto()).situacao == nomes.NAO_VERIFICADO
    assert rotinas.limpeza(contexto()).situacao == nomes.NAO_VERIFICADO


def test_a_rotina_desligada_nao_se_aplica(settings):
    settings.AVISOS_AOS_CANDIDATOS = False
    settings.INTEGRACAO_IFES_ADS = False
    assert rotinas.despacho_dos_avisos(contexto()).situacao == nomes.NAO_SE_APLICA
    assert rotinas.eventos_de_conversao(contexto()).situacao == nomes.NAO_SE_APLICA


@pytest.mark.parametrize(
    ("ha", "esperado"),
    [
        (timedelta(minutes=1), nomes.OPERACIONAL),
        (timedelta(minutes=6), nomes.ATENCAO),
        (timedelta(minutes=42), nomes.FALHA),
    ],
)
def test_o_despacho_segue_a_tolerancia_dele(settings, ha, esperado):
    """FR-12437, e o cenário do protótipo: 42 minutos sem execução é falha."""
    settings.AVISOS_AOS_CANDIDATOS = True
    _registro(nomes.ROTINA_DESPACHO, sucesso_ha=ha)
    lida = rotinas.despacho_dos_avisos(contexto())
    assert lida.situacao == esperado
    assert "Atenção a partir de 5 minutos; falha a partir de 15 minutos." in lida.evidencia


def test_a_limpeza_parada_ha_trinta_e_uma_horas_e_atencao():
    _registro(nomes.ROTINA_LIMPEZA, sucesso_ha=timedelta(hours=31))
    assert rotinas.limpeza(contexto()).situacao == nomes.ATENCAO


def test_a_ultima_execucao_com_falha_e_no_minimo_atencao():
    """O caso-limite "rotina que falhou"."""
    _registro(nomes.ROTINA_LIMPEZA, sucesso_ha=timedelta(hours=1), desfecho=nomes.FALHOU)
    lida = rotinas.limpeza(contexto())
    assert lida.situacao == nomes.ATENCAO and "falhou" in lida.evidencia


def test_a_rotina_que_so_falha_vira_falha_pela_idade_do_primeiro_registro():
    _registro(nomes.ROTINA_LIMPEZA, desfecho=nomes.FALHOU, registrada_ha=timedelta(days=5))
    lida = rotinas.limpeza(contexto())
    assert lida.situacao == nomes.FALHA
    assert "Nenhuma execução bem-sucedida" in lida.evidencia


def test_sem_base_de_cep_a_base_e_a_rotina_dela_nao_se_aplicam():
    """FR-12432."""
    assert rotinas.base_de_cep(contexto()).situacao == nomes.NAO_SE_APLICA
    assert rotinas.atualizacao_da_base_de_cep(contexto()).situacao == nomes.NAO_SE_APLICA


def test_a_base_de_cep_velha_e_atencao():
    from processo_seletivo.requerimentos.models import CargaDeCep

    agora = timezone.now()
    CargaDeCep.objects.create(
        geracao=1,
        origem="banco-ceps.zip",
        checksum="a" * 64,
        iniciada_em=agora - timedelta(days=70),
        concluida_em=agora - timedelta(days=70),
        linhas=10,
        vigente=True,
    )
    assert rotinas.base_de_cep(contexto()).situacao == nomes.ATENCAO
    assert rotinas.atualizacao_da_base_de_cep(contexto()).situacao == nomes.NAO_VERIFICADO


def test_a_verificacao_continua_e_lida_da_ultima_execucao():
    assert rotinas.verificacao_continua(contexto()).situacao == nomes.NAO_VERIFICADO
    agora = timezone.now()
    ExecucaoDoDiagnostico.objects.create(
        conjunto=nomes.CONTINUA,
        origem=nomes.DA_ROTINA,
        iniciada_em=agora - timedelta(minutes=40),
        duracao_ms=1,
        ambiente=nomes.DESENVOLVIMENTO,
        veredito=nomes.PRONTO,
    )
    assert rotinas.verificacao_continua(contexto()).situacao == nomes.FALHA


def test_o_registro_grava_com_trabalho_sem_trabalho_e_com_falha():
    """FR-12434: o sucesso anterior não se perde quando a execução seguinte falha."""
    inicio = timezone.now()
    registro_de_rotinas.registrar(nomes.ROTINA_LIMPEZA, iniciada_em=inicio, sucesso=True)
    primeiro = ExecucaoDeRotina.objects.get(rotina=nomes.ROTINA_LIMPEZA)
    assert primeiro.desfecho == nomes.SUCESSO and primeiro.ultimo_sucesso_em is not None

    registro_de_rotinas.registrar(
        nomes.ROTINA_LIMPEZA, iniciada_em=inicio, sucesso=False, resumo="x" * 500
    )
    segundo = ExecucaoDeRotina.objects.get(rotina=nomes.ROTINA_LIMPEZA)
    assert segundo.desfecho == nomes.FALHOU
    assert segundo.ultimo_sucesso_em == primeiro.ultimo_sucesso_em
    assert segundo.registrada_desde == primeiro.registrada_desde
    assert len(segundo.resumo) == 200
    assert ExecucaoDeRotina.objects.count() == 1


def test_a_falha_ao_gravar_o_registro_nao_se_propaga(logs):
    """FR-12435: a rotina que fez o trabalho e não conseguiu dizer que rodou fez o trabalho."""
    registro_de_rotinas.registrar("rotina-que-nao-existe", iniciada_em=timezone.now(), sucesso=True)
    assert not ExecucaoDeRotina.objects.exists()
    assert "diagnostico_registro_de_rotina_falhou" in "\n".join(logs)


# --- Entrada dos candidatos --------------------------------------------------------------------


def _pedido(envio, *, consumido=False, ha=timedelta(minutes=5), finalidade="ENTRAR"):
    from processo_seletivo.identidade.models import DesafioDeAcesso

    agora = timezone.now()
    return DesafioDeAcesso.objects.create(
        email_canonico=f"{uuid.uuid4().hex}@exemplo.test",
        finalidade=finalidade,
        codigo_hash="x",
        expira_em=agora + timedelta(minutes=10),
        criado_em=agora - ha,
        consumido_em=agora if consumido else None,
        envio=envio,
    )


def test_sem_pedido_na_ultima_hora_a_entrada_e_nao_verificada():
    """FR-12428: ausência de tráfego não é evidência."""
    _pedido("aceito", ha=timedelta(hours=2))
    assert entrada.entrada_dos_candidatos(contexto()).situacao == nomes.NAO_VERIFICADO


def test_os_quatro_numeros_da_entrada_aparecem_separados():
    for _ in range(3):
        _pedido("aceito", consumido=True)
    for _ in range(5):
        _pedido("aceito")
    for _ in range(2):
        _pedido("nao-enviado")
    _pedido("")  # recusado por limite: nenhum código foi gerado, e não conta
    _pedido("aceito", finalidade="RETOMAR")  # outra finalidade

    lida = entrada.entrada_dos_candidatos(contexto())
    assert lida.situacao == nomes.ATENCAO
    assert (
        "10 códigos pedidos: 8 aceitos pelo servidor de correio, 2 não enviados" in lida.evidencia
    )
    assert "3 entradas concluídas" in lida.evidencia
    assert "exemplo.test" not in lida.evidencia


def test_nenhum_codigo_aceito_e_falha():
    _pedido("nao-enviado")
    assert entrada.entrada_dos_candidatos(contexto()).situacao == nomes.FALHA


# --- Confirmação da inscrição (225, FR-12706) ---------------------------------------------------


def _confirmar(inscricao, monkeypatch, *, aceita):
    """Pelo caminho do produto: a tentativa entra na trilha como o envio de verdade a grava."""
    from processo_seletivo.inscricoes.application import confirmacao
    from tests.fixtures.candidato import MARIA

    monkeypatch.setattr(confirmacao.mensagem, "enviar_comprovante", lambda **_: aceita)
    monkeypatch.setattr(confirmacao, "INTERVALO_ENTRE_TENTATIVAS", timedelta(0))
    tentativa = confirmacao.confirmar(
        inscricao=inscricao,
        ator=confirmacao_ator(MARIA, inscricao.edital),
        montar_dados=dict,
    )
    assert tentativa.enviada is aceita


def test_sem_inscricao_na_janela_a_confirmacao_nao_se_aplica():
    lida = entrada.confirmacao_da_inscricao(contexto())
    assert lida.situacao == nomes.NAO_SE_APLICA


def test_a_confirmacao_que_falhou_e_acusada_ate_sair(edital_com_documentos, monkeypatch):
    """Conta a última tentativa: a falha que a pessoa resolveu pedindo de novo não é pendência."""
    primeira, segunda, sem_tentativa = inscrever(edital_com_documentos, 3)
    _confirmar(primeira, monkeypatch, aceita=True)
    _confirmar(segunda, monkeypatch, aceita=False)

    lida = entrada.confirmacao_da_inscricao(contexto())
    assert lida.situacao == nomes.ATENCAO
    assert "2 inscrições" in lida.evidencia
    assert "1 aceitas pelo servidor de correio, 1 sem confirmação enviada" in lida.evidencia
    assert segunda.protocolo not in lida.evidencia and segunda.email not in lida.evidencia

    _confirmar(segunda, monkeypatch, aceita=True)
    assert entrada.confirmacao_da_inscricao(contexto()).situacao == nomes.OPERACIONAL


def test_nenhuma_confirmacao_aceita_e_falha(edital_com_documentos, monkeypatch):
    _confirmar(inscrever(edital_com_documentos)[0], monkeypatch, aceita=False)
    assert entrada.confirmacao_da_inscricao(contexto()).situacao == nomes.FALHA


# --- Diretório, sorteio e infraestrutura -------------------------------------------------------


def test_sem_o_diretorio_declarado_e_nao_configurado(settings):
    settings.GESTAO_PROVEDOR_INSTITUCIONAL = ""
    assert diretorio.diretorio_institucional(contexto()).situacao == nomes.NAO_CONFIGURADO


def test_o_diretorio_reaproveita_a_verificacao_por_endereco(settings, monkeypatch):
    """FR-12430: aprovado em todos, em parte e em nenhum."""
    from processo_seletivo.seguranca.provedores import ldap_ifes

    settings.GESTAO_PROVEDOR_INSTITUCIONAL = diretorio.PROVEDOR_LDAP
    settings.LDAP_IFES_URIS = ("ldaps://a.exemplo.test", "ldaps://b.exemplo.test")
    respostas = {}
    monkeypatch.setattr(ldap_ifes, "verificar_endpoint", lambda indice, endereco: respostas[indice])
    bom = ldap_ifes.ResultadoDiagnosticoLDAP(True)
    ruim = ldap_ifes.ResultadoDiagnosticoLDAP(False, "tls", ldap_ifes.CategoriaLDAP.INDISPONIVEL)

    respostas.update({1: bom, 2: bom})
    todos = diretorio.diretorio_institucional(contexto())
    assert todos.situacao == nomes.OPERACIONAL and "Não prova a entrada" in todos.evidencia

    respostas.update({1: bom, 2: ruim})
    parte = diretorio.diretorio_institucional(contexto())
    assert parte.situacao == nomes.ATENCAO and "endereço 2: falha em tls" in parte.evidencia
    # FR-12405: o endereço do diretório não sai inteiro.
    assert "exemplo.test" not in parte.evidencia

    respostas.update({1: ruim, 2: ruim})
    assert diretorio.diretorio_institucional(contexto()).situacao == nomes.FALHA


def test_sem_edital_que_sorteie_a_fonte_nao_se_aplica(caixa):
    """FR-12433, FR-12446: a condicional sem Edital que a exija não consulta ninguém."""
    assert sorteio.fonte_do_sorteio(contexto()).situacao == nomes.NAO_SE_APLICA
    assert caixa.chamadas_ao_ultimo == 0


def test_a_condicao_do_sorteio_le_a_versao_vigente_dos_editais_publicados():
    assert sorteio._declara_a_fonte(
        {"profiles": [{"m": [{"drawMethod": {"source": sorteio.FONTE}}]}]}
    )
    assert not sorteio._declara_a_fonte({"drawMethod": {"source": "Outra fonte"}})
    assert not sorteio._declara_a_fonte({"profiles": []})
    assert sorteio.ha_edital_vigente_com_a_fonte(timezone.now()) is False


def test_a_condicao_do_sorteio_filtra_no_banco_e_nao_carrega_edital_que_nao_cita_a_fonte(
    selecao, django_assert_max_num_queries
):
    """Um Edital publicado que não sorteia pela fonte custa uma consulta, e nenhum conteúdo."""
    with django_assert_max_num_queries(1):
        assert sorteio.ha_edital_vigente_com_a_fonte(timezone.now()) is False


def test_com_edital_que_sorteia_a_fonte_e_consultada_sem_gravar(monkeypatch, caixa):
    monkeypatch.setattr(sorteio, "ha_edital_vigente_com_a_fonte", lambda agora: True)
    caixa.fora_do_ar()
    assert sorteio.fonte_do_sorteio(contexto()).situacao == nomes.FALHA

    caixa.usar_gravacao()
    respondeu = sorteio.fonte_do_sorteio(contexto())
    assert respondeu.situacao == nomes.OPERACIONAL and "Nada foi gravado" in respondeu.evidencia
    assert caixa.chamadas_ao_ultimo == 2


def _evidencias(tmp_path, settings, **arquivos_e_conteudos):
    pasta = tmp_path / "evidencias"
    pasta.mkdir()
    for nome, conteudo in arquivos_e_conteudos.items():
        (pasta / nome.replace("_", "-")).write_text(conteudo, encoding="utf-8")
        os.chmod(pasta / nome.replace("_", "-"), 0o440)
    os.chmod(pasta, 0o550)
    settings.DIAGNOSTICO_EVIDENCIAS_DIR = str(pasta)
    return pasta


@pytest.mark.skipif(os.geteuid() == 0, reason="como root a recusa por escrita vale sempre")
def test_as_quatro_evidencias_sao_lidas_e_marcadas_como_fornecidas(tmp_path, settings):
    """FR-12440, FR-12441, FR-12444."""
    agora = timezone.now()
    pasta = _evidencias(
        tmp_path,
        settings,
        backup=f"obtida_em={(agora - timedelta(hours=5)).isoformat()}\nresponsavel=CGTI\n"
        "resumo=banco e documentos\n",
        restauracao=f"obtida_em={(agora - timedelta(days=14)).isoformat()}\nresponsavel=CGTI\n"
        "registrada_por=fulano.admin\n",
        certificado=f"obtida_em={agora.isoformat()}\nresponsavel=CGTI\n"
        f"valida_ate={(agora + timedelta(days=10)).isoformat()}\n",
        verificacao_externa=f"obtida_em={(agora - timedelta(minutes=2)).isoformat()}\n"
        "responsavel=Monitoramento\n",
    )
    try:
        backup = infraestrutura.backup(contexto(agora=agora))
        restauracao = infraestrutura.restauracao(contexto(agora=agora))
        certificado = infraestrutura.certificado(contexto(agora=agora))
        externa = infraestrutura.verificacao_externa(contexto(agora=agora))
    finally:
        os.chmod(pasta, 0o750)

    assert backup.situacao == nomes.OPERACIONAL
    assert "Fornecido pela infraestrutura (CGTI)" in backup.evidencia
    assert "Não prova que o backup pode ser restaurado" in backup.evidencia
    assert restauracao.situacao == nomes.OPERACIONAL
    assert "fulano" not in restauracao.evidencia  # FR-12404
    assert certificado.situacao == nomes.ATENCAO  # vence em dez dias
    assert externa.situacao == nomes.OPERACIONAL
    assert "não que ele alertaria" in externa.evidencia


def test_sem_evidencia_nenhuma_as_quatro_sao_nao_verificadas(settings):
    settings.DIAGNOSTICO_EVIDENCIAS_DIR = ""
    for sonda in (
        infraestrutura.backup,
        infraestrutura.restauracao,
        infraestrutura.certificado,
        infraestrutura.verificacao_externa,
    ):
        lida = sonda(contexto())
        assert lida.situacao == nomes.NAO_VERIFICADO
        assert "Quem fornece: a infraestrutura." in lida.evidencia


@pytest.mark.skipif(os.geteuid() == 0, reason="como root a recusa por escrita vale sempre")
def test_a_data_de_expiracao_lida_ha_mais_de_uma_hora_nao_vale(tmp_path, settings):
    agora = timezone.now()
    pasta = _evidencias(
        tmp_path,
        settings,
        certificado=f"obtida_em={(agora - timedelta(hours=2)).isoformat()}\nresponsavel=CGTI\n"
        f"valida_ate={(agora + timedelta(days=60)).isoformat()}\n",
    )
    try:
        lida = infraestrutura.certificado(contexto(agora=agora))
    finally:
        os.chmod(pasta, 0o750)
    assert lida.situacao == nomes.NAO_VERIFICADO


def test_as_evidencias_nao_chamam_processo_nem_abrem_rede(settings, monkeypatch):
    """FR-12443: avaliar as evidências é ler um arquivo, e mais nada."""
    import socket
    import subprocess

    def proibido(*args, **kwargs):
        pytest.fail("a leitura das evidências não pode sair do diretório declarado")

    monkeypatch.setattr(subprocess, "run", proibido)
    monkeypatch.setattr(subprocess, "Popen", proibido)
    monkeypatch.setattr(socket, "create_connection", proibido)
    settings.DIAGNOSTICO_EVIDENCIAS_DIR = "/caminho/que/nao/existe"
    assert infraestrutura.backup(contexto()).situacao == nomes.NAO_VERIFICADO
