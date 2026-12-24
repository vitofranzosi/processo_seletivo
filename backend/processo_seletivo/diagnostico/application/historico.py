"""O histórico curto da página do diagnóstico (223, FR-12557 a FR-12559, D-012).

Quatro espécies de fato, das três fontes que o diagnóstico tem: as verificações completas; as
verificações contínuas **cujo veredito difere do da contínua anterior**; e as mensagens de teste,
com o envio e o recebimento como fatos separados.

**Uma linha por mudança, e não por execução.** A verificação contínua grava 288 execuções por dia:
uma linha para cada uma encheria o histórico em uma hora e meia, e o que a pessoa quer saber é
quando o veredito mudou. A comparação com a execução anterior é uma função de janela, sobre o
índice que a `222` já criou.

**Não é série histórica** (FR-12559): vinte fatos, dos últimos 90 dias, sem gráfico, filtro nem
exportação. O que é mais antigo está na trilha de auditoria.

**Só lê.** Nada daqui grava.
"""

from dataclasses import dataclass
from datetime import datetime

from django.db.models import F, Window
from django.db.models.functions import Lag
from django.utils import timezone

from processo_seletivo.diagnostico.domain import degraus, limites, nomes
from processo_seletivo.seguranca.application.acessos import nome_legivel

VERIFICACAO_COMPLETA = "Verificação completa"
MUDANCA_DA_CONTINUA = "Verificação contínua: mudou de veredito"
MENSAGEM_DE_TESTE = "Mensagem de teste"
RECEBIMENTO = "Recebimento da mensagem de teste"

SERVIDOR = "servidor"
COMANDO = "comando"


@dataclass(frozen=True)
class Fato:
    quando: datetime
    o_que: str
    quem: str
    resultado: str


def quem_originou(origem, autor) -> str:
    """O nome da pessoa, "servidor" para a rotina e "comando" para quem implanta (FR-12558)."""
    if origem == nomes.DE_PESSOA:
        return nome_legivel(autor)
    return SERVIDOR if origem == nomes.DA_ROTINA else COMANDO


def _veredito(codigo) -> str:
    return nomes.ROTULO_DO_VEREDITO.get(codigo, codigo).capitalize()


def _completas(desde, limite):
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    execucoes = (
        ExecucaoDoDiagnostico.objects.filter(conjunto=nomes.COMPLETA, iniciada_em__gte=desde)
        .select_related("autor")
        # Só as colunas da linha: os resultados são um documento grande, e não são lidos aqui.
        .only("iniciada_em", "origem", "veredito", "autor__first_name", "autor__email")
        .order_by("-iniciada_em")[:limite]
    )
    return [
        Fato(
            execucao.iniciada_em,
            VERIFICACAO_COMPLETA,
            quem_originou(execucao.origem, execucao.autor),
            _veredito(execucao.veredito),
        )
        for execucao in execucoes
    ]


def _mudancas_da_continua(desde, limite):
    from processo_seletivo.diagnostico.models import ExecucaoDoDiagnostico

    # A comparação é com a contínua imediatamente anterior, pela função de janela. A primeira de
    # todas não tem anterior, e não é mudança.
    mudancas = (
        ExecucaoDoDiagnostico.objects.filter(conjunto=nomes.CONTINUA)
        .annotate(anterior=Window(Lag("veredito"), order_by=F("iniciada_em").asc()))
        .filter(anterior__isnull=False, iniciada_em__gte=desde)
        .exclude(anterior=F("veredito"))
        .order_by("-iniciada_em")
        .values_list("iniciada_em", "anterior", "veredito")[:limite]
    )
    return [
        Fato(
            quando,
            MUDANCA_DA_CONTINUA,
            SERVIDOR,
            f"De “{nomes.ROTULO_DO_VEREDITO.get(anterior, anterior)}” para "
            f"“{nomes.ROTULO_DO_VEREDITO.get(novo, novo)}”",
        )
        for quando, anterior, novo in mudancas
    ]


def _das_mensagens(desde, limite):
    from processo_seletivo.diagnostico.models import MensagemDeTeste

    fatos = []
    mensagens = (
        MensagemDeTeste.objects.filter(pedida_em__gte=desde)
        .select_related("autor")
        .order_by("-pedida_em")[:limite]
    )
    for mensagem in mensagens:
        quem = nome_legivel(mensagem.autor)
        if mensagem.envio == degraus.ACEITA:
            resultado = "Aceita pelo servidor"
        else:
            frase = degraus.FRASE_DA_RECUSA.get(
                mensagem.recusa, degraus.FRASE_DA_RECUSA[degraus.OUTRA]
            )
            resultado = f"Não aceita: {frase}"
        fatos.append(Fato(mensagem.pedida_em, MENSAGEM_DE_TESTE, quem, resultado))
        if mensagem.recebimento and mensagem.recebimento_em:
            fatos.append(
                Fato(
                    mensagem.recebimento_em,
                    RECEBIMENTO,
                    quem,
                    degraus.ROTULO_DO_RECEBIMENTO[mensagem.recebimento],
                )
            )
    return fatos


def ler(*, agora=None) -> list:
    """Os vinte fatos mais recentes dos últimos 90 dias, do mais novo para o mais antigo."""
    agora = agora or timezone.now()
    desde = agora - limites.JANELA_DO_HISTORICO
    limite = limites.FATOS_DO_HISTORICO
    fatos = [
        *_completas(desde, limite),
        *_mudancas_da_continua(desde, limite),
        *_das_mensagens(desde, limite),
    ]
    fatos.sort(key=lambda fato: fato.quando, reverse=True)
    return fatos[:limite]
