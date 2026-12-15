"""Lista as atualizações do Requerimento que ficaram em rascunho, sem gravar nada (189, FR-9123).

**De onde elas vêm.** Até a `189`, *Conferir e atualizar* criava o sucessor **em rascunho** e
deixava o aceite para a tela seguinte — e, antes disso, uma redação de `autorizacao_para_atualizar`
o criava no clique. Como vigente é a folha da cadeia, quem saía no meio voltava a ser "não
enviado" na convocação, no dossiê e na exportação. A `189` tornou a atualização um ato único, e
nenhum caminho cria esse estado de novo; o que existia continua existindo, e este comando o mostra.

**O que ele não faz, e a ausência é regra.** Não promove rascunho a enviado — o envio exige o aceite
da pessoa —, não apaga, não altera e não desconsidera nada (decisão D-006 da `189`). A transação é
aberta em modo somente leitura no PostgreSQL, e qualquer escrita por engano seria recusada pelo
próprio banco.

**O que ele mostra.** Identificadores e datas — Edital, protocolo, inscrição, quando o enviado foi
recebido e quando o rascunho nasceu — e se a pessoa ainda consegue concluir a atualização pelo
portal. **Nenhum dado declarado**: o que importa para decidir é o estado da cadeia, e não o que ela
diz.

A coluna *escrita* é a resposta da mesma política que o portal usa (`preencher.apurar` e
`selectors.leitura`): *aberta* quer dizer que a pessoa vê a atualização iniciada e pode enviá-la com
o aceite; *fechada* traz o motivo, e é o caso que espera a decisão Q-1 da `189`.
"""

import csv
import io

from django.core.management.base import BaseCommand
from django.db import connection, transaction

from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.application import selectors as leitura_do_requerimento
from processo_seletivo.requerimentos.domain import nomes
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

COLUNAS = (
    "edital",
    "protocolo",
    "inscricao",
    "enviado_em",
    "rascunho_criado_em",
    "escrita",
    "motivo",
)


def atualizacoes_nao_enviadas():
    """As cadeias cujo vigente é um sucessor em rascunho, na ordem do Edital e do protocolo."""
    sucedidos = RequerimentoDeMatricula.objects.filter(requerimento_anterior__isnull=False).values(
        "requerimento_anterior_id"
    )
    rascunhos = (
        RequerimentoDeMatricula.objects.filter(
            status=nomes.RASCUNHO, requerimento_anterior__isnull=False
        )
        .exclude(pk__in=sucedidos)
        .select_related("inscricao__edital", "requerimento_anterior")
        .order_by("inscricao__edital__year", "inscricao__edital__number", "inscricao__protocolo")
    )
    for rascunho in rascunhos:
        inscricao = rascunho.inscricao
        apurado = preencher.apurar(inscricao)
        lido = leitura_do_requerimento.leitura(apurado, convocado=True, atualizacao_iniciada=True)
        yield {
            "edital": f"{inscricao.edital.number}/{inscricao.edital.year}",
            "protocolo": inscricao.protocolo or "",
            "inscricao": str(inscricao.id),
            "enviado_em": rascunho.requerimento_anterior.enviado_em.isoformat()
            if rascunho.requerimento_anterior.enviado_em
            else "",
            "rascunho_criado_em": rascunho.created_at.isoformat(),
            "escrita": "aberta" if lido.pode_escrever else "fechada",
            "motivo": "" if lido.pode_escrever else _motivo(apurado),
        }


def _motivo(apurado):
    """Por que a pessoa não consegue mais enviar — na ordem em que o comando recusaria."""
    if apurado.fechado_pelo_processo:
        return f"Processo {apurado.estado_final_do_processo.lower()}"
    if apurado.chamada is None:
        return "sem convocação em aberto"
    if apurado.prazo_decorrido:
        return "prazo da convocação decorrido"
    return "escrita fechada"


class Command(BaseCommand):
    help = (
        "Lista, sem gravar nada, as atualizações do Requerimento de Matrícula que ficaram em "
        "rascunho (189, FR-9123)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--csv",
            action="store_true",
            help="Saída em CSV, para planilha; o padrão é texto para leitura.",
        )

    def handle(self, *args, **options):
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION READ ONLY")
            linhas = list(atualizacoes_nao_enviadas())
        if options["csv"]:
            texto = io.StringIO()
            escritor = csv.DictWriter(texto, fieldnames=COLUNAS)
            escritor.writeheader()
            escritor.writerows(linhas)
            self.stdout.write(texto.getvalue(), ending="")
            return
        if not linhas:
            self.stdout.write("Nenhuma atualização do Requerimento em rascunho.")
            return
        for linha in linhas:
            motivo = f" — {linha['motivo']}" if linha["motivo"] else ""
            self.stdout.write(
                f"Edital {linha['edital']} · {linha['protocolo'] or linha['inscricao']} · "
                f"enviado em {linha['enviado_em']} · rascunho de {linha['rascunho_criado_em']} · "
                f"escrita {linha['escrita']}{motivo}"
            )
        abertas = sum(1 for linha in linhas if linha["escrita"] == "aberta")
        self.stdout.write(
            f"{len(linhas)} atualização(ões) em rascunho: {abertas} com a escrita aberta, "
            f"{len(linhas) - abertas} com a escrita fechada."
        )
