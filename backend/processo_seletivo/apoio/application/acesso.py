"""Se a pessoa consegue entrar no portal, pelo que está registrado (236, FR-13821).

**É a última notícia de cada e-mail** (decisão 005): a resposta mais recente do servidor de correio,
contra o último código usado. O código usado prova que a mensagem chegou; a recusa posterior indica
que a caixa deixou de receber. Só há impedimento provável quando **todos** os e-mails da conta
terminam em recusa — e mesmo assim é provável, e nunca certo.
"""

from dataclasses import dataclass

from django.db.models import Q, Value
from django.db.models.functions import Coalesce, NullIf

from processo_seletivo.apoio.application.mensagens import codigo_de_outra_unidade
from processo_seletivo.apoio.domain import nomes
from processo_seletivo.apoio.models import EnvioDeMensagem
from processo_seletivo.avisos.domain import nomes as dos_avisos
from processo_seletivo.avisos.domain.detalhe import recusou_o_destinatario
from processo_seletivo.avisos.models import ResultadoDaTentativa
from processo_seletivo.identidade.models import DesafioDeAcesso

ENTRA = "entra"
IMPEDIDA = "impedida"
DUVIDA = "duvida"
SEM_NOTICIA = "sem_noticia"

VEREDITOS = {
    ENTRA: "Sim, pelo que está registrado",
    IMPEDIDA: "Há impedimento provável",
    DUVIDA: "Não dá para saber: houve problema no último envio",
    SEM_NOTICIA: "Nada registrado indica impedimento",
}


@dataclass(frozen=True)
class Caixa:
    """Um e-mail da conta e a última notícia dele."""

    endereco: str
    principal: bool
    usado_em: object = None
    noticia_em: object = None
    resultado: str = ""
    detalhe: str = ""

    @property
    def recusada(self):
        """O servidor recusou **o destinatário**. A recusa do remetente ou do conteúdo é nossa."""
        definitiva = self.resultado == dos_avisos.FALHA_DEFINITIVA
        return definitiva and recusou_o_destinatario(self.detalhe) and self._depois_do_uso

    @property
    def em_duvida(self):
        falhou = self.resultado not in ("", dos_avisos.ACEITA)
        return falhou and not self.recusada and self._depois_do_uso

    @property
    def nao_se_sabe(self):
        """A conexão caiu no meio: a mensagem pode ter saído ou não."""
        return self.em_duvida and self.resultado == dos_avisos.INDETERMINADA

    @property
    def _depois_do_uso(self):
        return self.usado_em is None or self.noticia_em > self.usado_em


@dataclass(frozen=True)
class Acesso:
    caixas: tuple
    veredito: str
    ultima_entrada: object

    @property
    def frase(self):
        return VEREDITOS[self.veredito]

    @property
    def impedida(self):
        return self.veredito == IMPEDIDA


def ler(credenciais, inscricoes):
    """`inscricoes` são as da unidade de quem atende: notícia de outra não se usa nem se data."""
    enderecos = [credencial.email_canonico for credencial in credenciais]
    das_inscricoes = [inscricao.pk for inscricao in inscricoes]
    usados, ultima_entrada = _usos(enderecos, das_inscricoes)
    noticias = _noticias(enderecos, das_inscricoes)
    sem_noticia = (None, "", "")
    caixas = tuple(
        Caixa(
            endereco=credencial.email_canonico,
            principal=credencial.principal,
            usado_em=usados.get(credencial.email_canonico),
            noticia_em=noticias.get(credencial.email_canonico, sem_noticia)[0],
            resultado=noticias.get(credencial.email_canonico, sem_noticia)[1],
            detalhe=noticias.get(credencial.email_canonico, sem_noticia)[2],
        )
        for credencial in credenciais
    )
    return Acesso(caixas=caixas, veredito=_veredito(caixas), ultima_entrada=ultima_entrada)


def _veredito(caixas):
    if caixas and all(caixa.recusada for caixa in caixas):
        return IMPEDIDA
    if caixas and all(caixa.recusada or caixa.em_duvida for caixa in caixas):
        return DUVIDA
    if any(caixa.usado_em and not (caixa.recusada or caixa.em_duvida) for caixa in caixas):
        return ENTRA
    return SEM_NOTICIA


def _usos(enderecos, inscricoes):
    usados, ultima_entrada = {}, None
    for endereco, finalidade, quando in (
        DesafioDeAcesso.objects.filter(email_canonico__in=enderecos, consumido_em__isnull=False)
        .filter(Q(alvo_id__isnull=True) | Q(alvo_id__in=inscricoes))
        .order_by("consumido_em")
        .values_list("email_canonico", "finalidade", "consumido_em")
    ):
        usados[endereco] = quando
        if finalidade == DesafioDeAcesso.Finalidade.ENTRAR:
            ultima_entrada = quando
    return usados, ultima_entrada


def _noticias(enderecos, inscricoes):
    """`{endereço: (instante, resultado, detalhe)}`, a mais recente dos envios e da fila."""
    noticias = {}

    def anotar(linhas):
        for endereco, quando, *resto in linhas:
            endereco = endereco.lower()
            if endereco not in noticias or quando > noticias[endereco][0]:
                noticias[endereco] = (quando, *resto)

    anotar(
        EnvioDeMensagem.objects.filter(endereco__in=enderecos)
        .exclude(tipo__in=nomes.FORA_DO_CANDIDATO)
        .filter(Q(inscricao__isnull=True) | Q(inscricao__in=inscricoes))
        .exclude(codigo_de_outra_unidade(inscricoes))
        .order_by("-iniciado_em")
        .values_list("endereco", "iniciado_em", "resultado", "detalhe_tecnico")[:200]
    )
    anotar(
        # Para onde a tentativa foi, e não o endereço confirmado: os dois diferem quando o e-mail
        # saiu da conta no meio (237, FR-13912).
        ResultadoDaTentativa.objects.annotate(
            foi_para=Coalesce(
                NullIf("tentativa__endereco_usado", Value("")), "tentativa__destinatario__endereco"
            )
        )
        .filter(foi_para__in=enderecos, tentativa__destinatario__inscricao__in=inscricoes)
        .order_by("-registrado_em")
        .values_list("foi_para", "registrado_em", "resultado", "detalhe_tecnico")[:200]
    )
    return noticias


__all__ = ["DUVIDA", "ENTRA", "IMPEDIDA", "SEM_NOTICIA", "Acesso", "Caixa", "ler"]
