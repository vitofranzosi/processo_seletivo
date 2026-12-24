"""Prova de conceito das sondas do diagnóstico do ambiente — NÃO é código de produção.

Anexo da auditoria de 24/12/2026. Existe para responder a uma pergunta só: cada verificação que o
relatório propõe é viável com o que a aplicação já tem, sem tocar dado de certame, e em quanto
tempo? Nada aqui é importado pelo sistema, e nada daqui deve ser copiado para ele sem passar pela
spec — os nomes, os limiares e a forma do resultado são do rascunho.

Como rodar, num banco descartável e com as settings de desenvolvimento:

    cd backend && uv run python manage.py shell -v 0 -c "exec(open('<este arquivo>').read())"

O que ele faz e o que deixa para trás:

- lê o banco; a única escrita é numa tabela temporária, dentro de uma transação desfeita;
- grava, relê e apaga um arquivo de 64 KiB em `<raiz dos arquivos>/.diagnostico/`;
- compõe um PDF/A em memória, com texto fixo, e o descarta;
- abre e fecha uma conexão com um servidor SMTP falso, local, que este mesmo arquivo sobe;
- não envia mensagem, não chama LDAP, Caixa, Ollama nem ifes-ads.

Os quatro níveis de evidência do relatório aparecem na coluna "nível": C (configurado),
D (disponível), T (testado por operação controlada). O quarto, ponta a ponta, nenhuma sonda alcança.
"""

import hashlib
import os
import shutil
import socket
import socketserver
import threading
import time
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.mail import get_connection
from django.db import connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

OPERACIONAL, ATENCAO, FALHA, NAO_CONFIGURADO, NAO_VERIFICADO = (
    "operacional",
    "atenção",
    "falha",
    "não configurado",
    "não verificado",
)
resultados = []


def sonda(componente, nivel):
    """Roda a função, mede e guarda `(estado, evidência)`; exceção vira falha com o tipo do erro."""

    def decorar(funcao):
        inicio = time.perf_counter()
        try:
            estado, evidencia = funcao()
        except Exception as erro:  # noqa: BLE001 — a sonda relata, não propaga
            estado, evidencia = FALHA, f"{type(erro).__name__}: {str(erro)[:120]}"
        resultados.append(
            (componente, nivel, estado, evidencia, (time.perf_counter() - inicio) * 1000)
        )
        return funcao

    return decorar


# --- Banco -------------------------------------------------------------------------------------


@sonda("Banco: conexão e versão", "D")
def _():
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_setting('server_version'), current_user, current_database()")
        versao, papel, banco = cursor.fetchone()
    return OPERACIONAL, f"PostgreSQL {versao}, papel {papel}, banco {banco}"


@sonda("Banco: escrita", "T")
def _():
    # Tabela temporária numa transação desfeita: prova que o papel grava, sem deixar linha.
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("CREATE TEMP TABLE diagnostico_escrita (n int) ON COMMIT DROP")
            cursor.execute("INSERT INTO diagnostico_escrita VALUES (1) RETURNING n")
            gravou = cursor.fetchone() == (1,)
        transaction.set_rollback(True)
    return (OPERACIONAL if gravou else FALHA), "gravou e desfez numa tabela temporária"


@sonda("Banco: migrations", "C")
def _():
    executor = MigrationExecutor(connection)
    pendentes = executor.migration_plan(executor.loader.graph.leaf_nodes())
    aplicadas = len(executor.loader.applied_migrations)
    if pendentes:
        return FALHA, f"{len(pendentes)} pendentes; a primeira é {pendentes[0][0]}"
    return OPERACIONAL, f"{aplicadas} aplicadas, nenhuma pendente"


@sonda("Banco: trava das tabelas append-only", "T")
def _():
    # A mesma pergunta do `provisionar_papeis`, feita pelo próprio papel de runtime, mais os
    # gatilhos: são as duas camadas da Constituição, e hoje só a primeira é contada, e só na subida.
    from processo_seletivo.seguranca.papeis import TABELAS_APPEND_ONLY

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT count(*) FILTER (WHERE to_regclass('public.' || nome) IS NULL),
                   count(*) FILTER (WHERE has_table_privilege(current_user, 'public.' || nome, 'UPDATE')
                                       OR has_table_privilege(current_user, 'public.' || nome, 'DELETE'))
              FROM unnest(%s::text[]) AS nome
            """,
            [list(TABELAS_APPEND_ONLY)],
        )
        ausentes, abertas = cursor.fetchone()
        cursor.execute(
            """
            SELECT count(DISTINCT c.relname) FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
             WHERE NOT t.tgisinternal AND t.tgenabled <> 'D' AND c.relname = ANY(%s)
            """,
            [list(TABELAS_APPEND_ONLY)],
        )
        com_gatilho = cursor.fetchone()[0]
    total = len(TABELAS_APPEND_ONLY)
    evidencia = (
        f"{total - abertas - ausentes} de {total} sem UPDATE nem DELETE para este papel; "
        f"{com_gatilho} de {total} com gatilho ativo"
    )
    if ausentes or abertas:
        return FALHA, evidencia
    return (OPERACIONAL if com_gatilho == total else ATENCAO), evidencia


# --- Relógio -----------------------------------------------------------------------------------


@sonda("Relógio e fuso", "D")
def _():
    with connection.cursor() as cursor:
        cursor.execute("SELECT now(), current_setting('TimeZone')")
        do_banco, fuso_do_banco = cursor.fetchone()
    desvio = abs((timezone.now() - do_banco).total_seconds())
    evidencia = (
        f"aplicação em {settings.TIME_ZONE}, sessão do banco em {fuso_do_banco}, "
        f"desvio de {desvio:.2f} s entre os dois relógios"
    )
    # Não prova sincronia com o mundo: aplicação e banco na mesma máquina erram juntos.
    return (OPERACIONAL if desvio < 2 else ATENCAO), evidencia


# --- Armazenamento -----------------------------------------------------------------------------


@sonda("Arquivos: gravar, reler e apagar", "T")
def _():
    raiz = settings.ARQUIVOS_CANDIDATOS_RAIZ
    if not raiz:
        return NAO_CONFIGURADO, "ARQUIVOS_CANDIDATOS_RAIZ vazia"
    pasta = Path(raiz) / ".diagnostico"
    pasta.mkdir(exist_ok=True)
    alvo = pasta / f"{uuid.uuid4()}.sonda"
    conteudo = os.urandom(64 * 1024)
    try:
        with open(alvo, "wb") as arquivo:
            arquivo.write(conteudo)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        confere = hashlib.sha256(alvo.read_bytes()).digest() == hashlib.sha256(conteudo).digest()
    finally:
        alvo.unlink(missing_ok=True)
    return (
        OPERACIONAL if confere else FALHA
    ), "64 KiB gravados com fsync, relidos por SHA-256 e apagados"


@sonda("Arquivos: espaço e inodes", "D")
def _():
    raiz = settings.ARQUIVOS_CANDIDATOS_RAIZ
    uso = shutil.disk_usage(raiz)
    fs = os.statvfs(raiz)
    ocupado = 100 * (uso.total - uso.free) / uso.total
    inodes = 100 * (fs.f_files - fs.f_favail) / fs.f_files if fs.f_files else 0
    evidencia = (
        f"{uso.free / 2**30:.0f} GiB livres de {uso.total / 2**30:.0f} ({ocupado:.0f}% ocupado); "
        f"inodes {inodes:.0f}% ocupados"
    )
    pior = max(ocupado, inodes)
    return (FALHA if pior >= 85 else ATENCAO if pior >= 70 else OPERACIONAL), evidencia


@sonda("Arquivos: registros sem arquivo (amostra)", "T")
def _():
    # Banco → disco, numa amostra dos mais recentes: o manual tem a conferência inteira em shell.
    from processo_seletivo.inscricoes.models import DocumentoSubmetido

    recentes = list(DocumentoSubmetido.objects.order_by("-id")[:200])
    faltando = sum(1 for d in recentes if not os.path.exists(d.arquivo.path))
    if not recentes:
        return NAO_VERIFICADO, "nenhum documento registrado ainda"
    return (
        FALHA if faltando else OPERACIONAL
    ), f"{faltando} ausentes entre os {len(recentes)} mais recentes"


# --- Documentos --------------------------------------------------------------------------------


@sonda("PDF: fontes e perfil de cor da release", "C")
def _():
    from processo_seletivo.publicacoes.infrastructure import fonte, pdfa

    # As duas conferências existem e só a suíte as chama.
    fonte.conferir()
    pdfa.conferir()
    return OPERACIONAL, "Edital Sans e perfil sRGB conferidos contra os resumos do código"


@sonda("PDF: compor um documento sintético em PDF/A", "T")
def _():
    from processo_seletivo.publicacoes.infrastructure.pdf import (
        CORPO_TEXTO,
        METRICA_DO_EDITAL,
        Composicao,
        render_documento,
    )

    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    composicao.escrever("Documento de diagnóstico. Não é ato do certame.", tamanho=CORPO_TEXTO)
    documento = render_documento(composicao, identificacao="Diagnóstico do ambiente")
    valido = (
        documento.startswith(b"%PDF-")
        and b"<pdfaid:conformance>U</pdfaid:conformance>" in documento
    )
    return (
        OPERACIONAL if valido else FALHA
    ), f"{len(documento) / 1024:.0f} KiB em memória, declarado PDF/A-2u; descartado"


@sonda("Kit de Divulgação: rasterizador", "C")
def _():
    from processo_seletivo.interface import kit_pacote

    return (
        OPERACIONAL if kit_pacote.disponivel() else ATENCAO
    ), "resvg carregado" if kit_pacote.disponivel() else "sem o rasterizador: só o SVG sai"


# --- Correio -----------------------------------------------------------------------------------

comandos_recebidos = []


class _SMTPFalso(socketserver.StreamRequestHandler):
    """Fala o mínimo para a conexão do Django abrir e fechar, e anota o que ouviu."""

    def handle(self):
        self.wfile.write(b"220 falso ESMTP\r\n")
        for linha in self.rfile:
            verbo = linha.decode(errors="replace").strip().split(" ")[0].upper()
            comandos_recebidos.append(verbo)
            if verbo == "EHLO":
                self.wfile.write(b"250 falso\r\n")
            elif verbo == "QUIT":
                self.wfile.write(b"221 ate logo\r\n")
                return
            else:
                self.wfile.write(b"250 ok\r\n")


@sonda("Correio: conexão sem envio (servidor falso local)", "D")
def _():
    servidor = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _SMTPFalso)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        conexao = get_connection(
            "django.core.mail.backends.smtp.EmailBackend",
            host="127.0.0.1",
            port=servidor.server_address[1],
            use_tls=False,
            username="",
            password="",
            timeout=5,
        )
        conexao.open()
        conexao.close()
    finally:
        servidor.shutdown()
    enviou = {"MAIL", "RCPT", "DATA"} & set(comandos_recebidos)
    return (
        FALHA if enviou else OPERACIONAL
    ), f"o servidor ouviu {comandos_recebidos}; nenhuma mensagem"


@sonda("Correio: configuração deste processo", "C")
def _():
    backend = settings.EMAIL_BACKEND.rsplit(".", 2)[-2]
    if backend in {"console", "dummy", "locmem", "filebased"}:
        return NAO_CONFIGURADO, f"mecanismo '{backend}': não entrega mensagem"
    senha = "presente" if settings.EMAIL_HOST_PASSWORD else "ausente"
    return (
        OPERACIONAL,
        f"{settings.EMAIL_HOST}:{settings.EMAIL_PORT}, remetente {settings.DEFAULT_FROM_EMAIL}, senha {senha}",
    )


# --- Rotinas agendadas -------------------------------------------------------------------------


@sonda("Rotina: despacho dos avisos", "D")
def _():
    # Não há registro de execução: o que se lê é o rastro do trabalho. Fila vazia e despacho
    # parado dão a mesma leitura — é a lacuna que o relatório nomeia.
    from processo_seletivo.avisos.models import TentativaDeEnvio

    ultima = (
        TentativaDeEnvio.objects.order_by("-iniciada_em")
        .values_list("iniciada_em", flat=True)
        .first()
    )
    if ultima is None:
        return (
            NAO_VERIFICADO,
            "nenhuma tentativa de envio registrada; não distingue fila vazia de rotina parada",
        )
    idade = timezone.now() - ultima
    return OPERACIONAL, f"última tentativa de envio há {idade.total_seconds() / 60:.0f} min"


@sonda("Rotina: base de CEP", "D")
def _():
    from processo_seletivo.requerimentos.models import CargaDeCep

    vigente = CargaDeCep.objects.filter(vigente=True).first()
    if vigente is None:
        return NAO_CONFIGURADO, "nenhuma base carregada; o endereço é digitado à mão"
    idade = timezone.now() - vigente.concluida_em
    return (
        ATENCAO if idade > timedelta(days=60) else OPERACIONAL
    ), f"base de {idade.days} dias, {vigente.linhas} linhas"


@sonda("Rotina: limpeza de sessões e desafios", "D")
def _():
    from django.contrib.sessions.models import Session

    from processo_seletivo.identidade.models import DesafioDeAcesso

    vencidas = Session.objects.filter(expire_date__lt=timezone.now() - timedelta(days=2)).count()
    desafios = DesafioDeAcesso.objects.filter(
        expira_em__lt=timezone.now() - timedelta(days=2)
    ).count()
    evidencia = f"{vencidas} sessões e {desafios} desafios vencidos há mais de dois dias"
    return (ATENCAO if vencidas or desafios else OPERACIONAL), evidencia


# --- Versão ------------------------------------------------------------------------------------


@sonda("Versão implantada", "C")
def _():
    revisao = Path(settings.BASE_DIR).parent / "REVISION"
    if revisao.is_file():
        return OPERACIONAL, revisao.read_text().strip()[:12]
    return (
        NAO_VERIFICADO,
        "sem arquivo REVISION ao lado de backend/: a aplicação não sabe que commit é",
    )


# --- Saída -------------------------------------------------------------------------------------

print(
    f"\nDiagnóstico (prova de conceito) — {settings.SETTINGS_MODULE} — {timezone.localtime():%d/%m/%Y %H:%M:%S %Z}"
)
print(f"{'componente':<52}{'nível':<7}{'estado':<17}{'ms':>6}  evidência")
for componente, nivel, estado, evidencia, ms in resultados:
    print(f"{componente:<52}{nivel:<7}{estado:<17}{ms:>6.0f}  {evidencia}")
total = sum(ms for *_, ms in resultados)
contagem = {}
for _, _, estado, _, _ in resultados:
    contagem[estado] = contagem.get(estado, 0) + 1
print(
    f"\n{len(resultados)} sondas em {total:.0f} ms — "
    + ", ".join(f"{n} {e}" for e, n in contagem.items())
)
socket.setdefaulttimeout(None)
