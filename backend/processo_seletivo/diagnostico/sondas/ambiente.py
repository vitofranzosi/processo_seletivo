"""Versão implantada, modo do ambiente e relógio (222, FR-12416, FR-12417, FR-12420)."""

from pathlib import Path

from django.conf import settings
from django.db import connection
from django.utils import timezone

from processo_seletivo.diagnostico.domain import nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura

# Recursos que só existem para demonstrar. Em produção as settings recusam subir com qualquer um
# deles; aqui a verificação os **lê**, para o ambiente que não é de produção dizer o que tem ligado.
DE_DEMONSTRACAO = (
    ("INTERFACE_SELETOR_IDENTIDADE", "seletor de identidade"),
    ("PORTAL_IDENTIDADE_DEMO", "identidade de demonstração do portal"),
    ("SORTEIO_FONTE_DE_DEMONSTRACAO", "fonte de demonstração do sorteio"),
    ("CENARIOS_DE_TREINAMENTO", "cenários de treinamento"),
    ("ASSISTENTE_PILOTO", "atalho do piloto do assistente"),
    ("ASSISTENTE_NA_PAGINA_DO_EDITAL", "assistente na página pública"),
    ("VERIFICACAO_POR_VIDEO", "verificação por vídeo"),
)
# Recursos que a implantação pode ligar ou desligar. Só o nome e o estado: nenhum valor.
OPCIONAIS = (
    ("AVISOS_AOS_CANDIDATOS", "avisos aos candidatos"),
    ("COMUNICADOS_DO_EDITAL", "comunicados"),
    ("SUSPENSAO_DAS_INSCRICOES", "suspensão das inscrições"),
    ("RENUNCIA_A_VAGA", "renúncia à vaga"),
    ("INTEGRACAO_IFES_ADS", "eventos de conversão"),
    ("JORNADA_DE_INSCRICAO", "medição da jornada de inscrição"),
    ("KIT_DE_DIVULGACAO_PECA", "peça do kit de divulgação"),
)


def ler_versao():
    """`{"commit", "construida_em"}` do arquivo que a implantação grava, ou `None` (D-011)."""
    try:
        conteudo = Path(settings.VERSAO_ARQUIVO).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    campos = {}
    for linha in conteudo.splitlines():
        chave, separador, valor = linha.partition("=")
        if separador:
            campos[chave.strip()] = valor.strip()
    if not campos.get("commit"):
        return None
    return {"commit": campos["commit"][:12], "construida_em": campos.get("construida_em", "")}


def versao(contexto) -> Leitura:
    lida = ler_versao()
    if lida is None:
        # Em desenvolvimento é o esperado: quem grava o arquivo é a construção da release.
        return Leitura(
            nomes.NAO_VERIFICADO,
            "O arquivo de versão da release não foi encontrado: a aplicação não sabe que commit é.",
        )
    quando = f", construída em {lida['construida_em']}" if lida["construida_em"] else ""
    return Leitura(nomes.OPERACIONAL, f"Versão {lida['commit']}{quando}.")


def modo_do_ambiente(contexto) -> Leitura:
    producao = getattr(settings, "AMBIENTE_DE_PRODUCAO", False)
    ligados_de_demonstracao = [
        rotulo for nome, rotulo in DE_DEMONSTRACAO if getattr(settings, nome, False)
    ]
    ligados = [rotulo for nome, rotulo in OPCIONAIS if getattr(settings, nome, False)]
    desligados = [rotulo for nome, rotulo in OPCIONAIS if not getattr(settings, nome, False)]
    recursos = (
        f" Ligados: {', '.join(ligados) or 'nenhum'}."
        f" Desligados: {', '.join(desligados) or 'nenhum'}."
    )
    if ligados_de_demonstracao or settings.DEBUG:
        de_demonstracao = [*ligados_de_demonstracao, *(["depuração"] if settings.DEBUG else [])]
        return Leitura(
            nomes.ATENCAO,
            f"{'Produção' if producao else 'Desenvolvimento'}, com recurso de demonstração ligado: "
            f"{', '.join(de_demonstracao)}.{recursos}",
        )
    if not producao:
        return Leitura(
            nomes.OPERACIONAL,
            "Desenvolvimento, sem recurso de demonstração ligado. Não é ambiente de produção."
            + recursos,
        )
    return Leitura(
        nomes.OPERACIONAL,
        "Produção, com a depuração desligada e nenhum recurso de demonstração ligado." + recursos,
    )


def canal_de_atendimento(contexto) -> Leitura:
    """Toda unidade ativa diz por onde o candidato a procura (238, FR-14054)."""
    from processo_seletivo.unidades.models import Unidade

    ativas = list(
        Unidade.objects.filter(ativa=True).order_by("sigla").values_list("sigla", "atendimento")
    )
    sem_canal = [sigla for sigla, canal in ativas if not canal.strip()]
    if sem_canal:
        return Leitura(
            nomes.ATENCAO, f"Unidade ativa sem canal de atendimento: {', '.join(sem_canal)}."
        )
    if not ativas:
        return Leitura(nomes.OPERACIONAL, "Nenhuma unidade ativa.")
    return Leitura(
        nomes.OPERACIONAL,
        "Toda unidade ativa tem canal de atendimento. Não prova que alguém o atenda.",
    )


def data_e_hora(contexto) -> Leitura:
    with connection.cursor() as cursor:
        # `clock_timestamp`, e não `now()`: dentro de uma transação `now()` é o início dela.
        cursor.execute(
            "SELECT clock_timestamp()"
            if connection.vendor == "postgresql"
            else "SELECT CURRENT_TIMESTAMP"
        )
        do_banco = cursor.fetchone()[0]
    if isinstance(do_banco, str) or do_banco is None or timezone.is_naive(do_banco):
        return Leitura(
            nomes.NAO_VERIFICADO, "O banco deste ambiente não informa o instante com fuso."
        )
    desvio = abs((timezone.now() - do_banco).total_seconds())
    frase = (
        f"Fuso {settings.TIME_ZONE}. Aplicação e banco marcam a mesma hora, com {desvio:.2f} s de "
        "diferença. Não prova a sincronia com a hora oficial: essa é conferida pelo servidor."
    )
    limite = tolerancias.DESVIO_DO_RELOGIO.total_seconds()
    return Leitura(nomes.OPERACIONAL if desvio <= limite else nomes.ATENCAO, frase)
