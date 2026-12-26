"""Os números do diagnóstico: tolerâncias, validades e limites (222, "Tolerâncias e limites").

**São regra, e não configuração** (D-003). Uma tolerância editável por variável de ambiente é uma
verificação que alguém afrouxa para o alerta parar de tocar. O ajuste que a operação pedir entra
por mudança revisada, e a tabela da spec muda no mesmo commit.

**Confirmados pelo usuário em 24/12/2026.** A auditoria propunha uma regra genérica para as rotinas
— três intervalos é atenção, dez é falha —, e ela contradizia o próprio protótipo, que dava falha a
uma limpeza diária parada há cinco dias. Cada rotina tem os limites dela.
"""

from dataclasses import dataclass
from datetime import timedelta

from processo_seletivo.diagnostico.domain import nomes

GIB = 2**30
MIB = 2**20


@dataclass(frozen=True)
class Tolerancia:
    atencao: timedelta
    falha: timedelta | None


# --- Limites de execução (FR-12413) ------------------------------------------------------------
TEMPO_POR_VERIFICACAO = timedelta(seconds=5)
TEMPO_DA_EXECUCAO = timedelta(seconds=30)

# --- Validade do resultado (FR-12455) ----------------------------------------------------------
VALIDADE_CONTINUA = timedelta(minutes=15)
VALIDADE_COMPLETA = timedelta(hours=24)

# --- Rotinas (FR-12437) ------------------------------------------------------------------------
ROTINA_VERIFICACAO_CONTINUA = "verificacao-continua"
DAS_ROTINAS = {
    nomes.ROTINA_DESPACHO: Tolerancia(timedelta(minutes=5), timedelta(minutes=15)),
    ROTINA_VERIFICACAO_CONTINUA: Tolerancia(timedelta(minutes=15), timedelta(minutes=30)),
    nomes.ROTINA_EVENTOS: Tolerancia(timedelta(minutes=15), timedelta(hours=2)),
    nomes.ROTINA_LIMPEZA: Tolerancia(timedelta(hours=26), timedelta(hours=74)),
    nomes.ROTINA_CEP: Tolerancia(timedelta(days=35), timedelta(days=65)),
}

# --- Evidências da infraestrutura (FR-12444) ---------------------------------------------------
EVIDENCIA_BACKUP = "backup"
EVIDENCIA_RESTAURACAO = "restauracao"
EVIDENCIA_CERTIFICADO = "certificado"
EVIDENCIA_VERIFICACAO_EXTERNA = "verificacao-externa"
DAS_EVIDENCIAS = {
    EVIDENCIA_BACKUP: Tolerancia(timedelta(hours=26), timedelta(hours=50)),
    # O ensaio de restauração não tem falha por idade: velho é atenção; ausente, "não verificado".
    EVIDENCIA_RESTAURACAO: Tolerancia(timedelta(days=180), None),
    EVIDENCIA_VERIFICACAO_EXTERNA: Tolerancia(timedelta(minutes=15), timedelta(hours=1)),
}
# O certificado se mede pelo que **falta**, e não pela idade.
CERTIFICADO_ATENCAO = timedelta(days=21)
CERTIFICADO_FALHA = timedelta(days=7)
# A data de expiração lida há mais de uma hora é antiga demais para valer.
CERTIFICADO_LEITURA_MAXIMA = timedelta(hours=1)
# Folga do relógio: uma evidência "do futuro" além disto é recusada (contracts, §4).
FOLGA_DO_RELOGIO = timedelta(minutes=2)

# --- Volumes (FR-12422) ------------------------------------------------------------------------
VOLUME_PERCENTUAL_ATENCAO = 70
VOLUME_PERCENTUAL_FALHA = 85
VOLUME_LIVRE_ATENCAO = 20 * GIB
VOLUME_LIVRE_FALHA = 5 * GIB
INODES_LIVRES_ATENCAO = 200_000
INODES_LIVRES_FALHA = 50_000

# --- Amostra de integridade (FR-12424, D-016) --------------------------------------------------
AMOSTRA_DOCUMENTOS = 200
AMOSTRA_BYTES = 256 * MIB
AMOSTRA_TEMPO = timedelta(seconds=10)
AMOSTRA_REAPROVEITAMENTO = timedelta(hours=1)

# --- Outros limiares -------------------------------------------------------------------------
DESVIO_DO_RELOGIO = timedelta(seconds=2)
BASE_DE_CEP_ATENCAO = timedelta(days=60)
JANELA_DA_ENTRADA = timedelta(hours=1)
JANELA_DA_FILA = timedelta(hours=24)
JANELA_DA_CONFIRMACAO = timedelta(hours=24)
ENTRADA_MINIMO_PARA_FALHA = 5


def por_idade(idade: timedelta, tolerancia: Tolerancia) -> str:
    """Operacional até a tolerância de atenção, inclusive; falha só **além** da de falha."""
    if tolerancia.falha is not None and idade > tolerancia.falha:
        return nomes.FALHA
    if idade > tolerancia.atencao:
        return nomes.ATENCAO
    return nomes.OPERACIONAL


def da_rotina(*, idade_do_ultimo_sucesso: timedelta, ultimo_desfecho: str, tolerancia: Tolerancia):
    """A situação de uma rotina que tem registro (FR-12437).

    A idade é a da última execução **bem-sucedida** — ou, se nunca houve uma, a do primeiro
    registro. Quando a execução mais recente falhou, a situação é no mínimo atenção: a rotina está
    rodando, e está errando.
    """
    situacao = por_idade(idade_do_ultimo_sucesso, tolerancia)
    if situacao == nomes.OPERACIONAL and ultimo_desfecho == nomes.FALHOU:
        return nomes.ATENCAO
    return situacao


def do_certificado(falta: timedelta) -> str:
    if falta < CERTIFICADO_FALHA:
        return nomes.FALHA
    if falta < CERTIFICADO_ATENCAO:
        return nomes.ATENCAO
    return nomes.OPERACIONAL


def do_volume(*, percentual, livre, percentual_de_inodes=None, inodes_livres=None) -> str:
    """O pior dos quatro limites (FR-12422).

    Os inodes entram só quando o sistema de arquivos os informa: alguns respondem zero no total, e
    zero não é "esgotado".
    """
    falha = percentual >= VOLUME_PERCENTUAL_FALHA or livre < VOLUME_LIVRE_FALHA
    atencao = percentual >= VOLUME_PERCENTUAL_ATENCAO or livre < VOLUME_LIVRE_ATENCAO
    if percentual_de_inodes is not None and inodes_livres is not None:
        falha = (
            falha
            or percentual_de_inodes >= VOLUME_PERCENTUAL_FALHA
            or inodes_livres < INODES_LIVRES_FALHA
        )
        atencao = (
            atencao
            or percentual_de_inodes >= VOLUME_PERCENTUAL_ATENCAO
            or inodes_livres < INODES_LIVRES_ATENCAO
        )
    if falha:
        return nomes.FALHA
    return nomes.ATENCAO if atencao else nomes.OPERACIONAL


def da_entrada(*, pedidos: int, aceitos: int, nao_enviados: int) -> str:
    """A tabela "Entrada dos candidatos" da spec (FR-12428), que a confirmação usa também.

    **Sem pedido, é "não verificado"**: ausência de tráfego não é evidência de que o correio
    funciona. Numa madrugada sem ninguém entrando, é o estado correto.
    """
    if pedidos == 0:
        return nomes.NAO_VERIFICADO
    if aceitos == 0:
        return nomes.FALHA
    if pedidos >= ENTRADA_MINIMO_PARA_FALHA and nao_enviados * 2 > pedidos:
        return nomes.FALHA
    if nao_enviados:
        return nomes.ATENCAO
    return nomes.OPERACIONAL
