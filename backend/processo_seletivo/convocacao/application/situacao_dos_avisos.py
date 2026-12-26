"""O que aconteceu com o aviso por e-mail de cada convocação publicada (214, FR-11842, FR-11848).

**Lido do registro da comunicação e das tentativas de envio, e nunca deduzido da ausência**: a
segunda lista da mesma pessoa, a chamada antiga e os avisos desligados também não têm aviso, e não
são falha.

Com as palavras da `066`: *aceito pelo servidor de correio*, e nunca entregue, recebido ou lido.
"""

from dataclasses import dataclass

from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.convocacao.domain import nomes

#: Por que não saiu, para quem precisa decidir o que fazer.
_RAZAO = {
    avisos.ESTADO_FALHA_DEFINITIVA: "o servidor de correio recusou a mensagem",
    avisos.EXPIRADA_SEM_ENVIO: "o envio não aconteceu a tempo",
    avisos.SEM_ENDERECO: "a pessoa não tem endereço de e-mail. Procure-a por outro meio",
    nomes.AVISO_FALHOU: "a mensagem não pôde ser montada",
}
_NA_FILA = (avisos.PENDENTE, avisos.EM_ENVIO, avisos.ESTADO_FALHA_TEMPORARIA)


@dataclass(frozen=True)
class SituacaoDoEnvio:
    estado: str
    #: O instante em que o servidor aceitou, ou em que o aviso entrou na fila.
    em: object = None
    parado: bool = False
    #: O motivo da interrupção: a convocação deixou de estar em curso, ou alguém parou o envio.
    interrupcao: str = ""
    #: Sem endereço no aviso, e com um agora: dá para reenviar.
    tem_endereco_agora: bool = False
    destinatario: object = None

    @property
    def aceito(self):
        return self.estado == avisos.ESTADO_ACEITA

    @property
    def indeterminado(self):
        return self.estado == avisos.ESTADO_INDETERMINADA

    @property
    def nao_saiu(self):
        return self.estado in _RAZAO

    @property
    def na_fila(self):
        return self.estado in _NA_FILA

    @property
    def pede_atencao(self):
        """O que a providência conta: não saiu, ou não se sabe se saiu (FR-11844)."""
        return self.nao_saiu or self.indeterminado

    @property
    def reenviavel(self):
        if self.estado == avisos.SEM_ENDERECO:
            return self.tem_endereco_agora
        return self.pede_atencao

    @property
    def frase(self):
        from processo_seletivo.avisos.domain.mensagem import instante

        if self.aceito:
            return f"aceito pelo servidor de correio em {instante(self.em)}."
        if self.nao_saiu:
            return f"não saiu: {_RAZAO[self.estado]}."
        if self.indeterminado:
            return "não se sabe se saiu."
        if self.estado == avisos.INTERROMPIDO_ANTES_DO_ENVIO:
            return f"não precisou sair: {self.interrupcao}."
        if self.estado == nomes.AVISO_DESLIGADO:
            return "nenhum: os avisos estavam desligados nesta instalação."
        if self.parado:
            return f"parado na fila desde {instante(self.em)}."
        return "na fila de envio."


def dos_avisos(convocacoes, *, agora):
    """`{id da convocação: SituacaoDoEnvio}`, em consultas de número fixo.

    `convocacoes` com as `comunicacoes` em `prefetch`, como a leitura do recorte as traz. Convocação
    sem aviso a mostrar — por mensagem, anterior à `214`, dispensada — fica fora do dicionário.
    """
    from datetime import timedelta

    from django.conf import settings

    from processo_seletivo.avisos.application.selectors import ultimos_por_convocacao
    from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes

    pela_comunicacao = {}
    for convocacao in convocacoes:
        ditas = [c for c in convocacao.comunicacoes.all() if c.aviso_ao_candidato]
        if ditas:
            ultima = max(ditas, key=lambda c: c.enviado_em)
            pela_comunicacao[convocacao.id] = ultima.aviso_ao_candidato
    if not pela_comunicacao:
        return {}
    lidos = ultimos_por_convocacao(list(pela_comunicacao), origem=avisos.CONVOCACAO, agora=agora)
    sem_endereco = [d.inscricao for d, estado, _ in lidos.values() if estado == avisos.SEM_ENDERECO]
    enderecos = enderecos_das_inscricoes(sem_endereco) if sem_endereco else {}
    limite = timedelta(minutes=settings.AVISOS_ALERTA_DE_PENDENTE_MIN)
    situacoes = {}
    for convocacao_id, dita in pela_comunicacao.items():
        if convocacao_id not in lidos:
            if dita in (nomes.AVISO_FALHOU, nomes.AVISO_DESLIGADO):
                situacoes[convocacao_id] = SituacaoDoEnvio(estado=dita)
            continue
        destinatario, estado, aceito_em = lidos[convocacao_id]
        solicitado_em = destinatario.aviso.solicitado_em
        situacoes[convocacao_id] = SituacaoDoEnvio(
            estado=estado,
            em=aceito_em or solicitado_em,
            parado=estado == avisos.PENDENTE and agora > solicitado_em + limite,
            interrupcao=razao_da_interrupcao(destinatario.aviso),
            tem_endereco_agora=bool(enderecos.get(destinatario.inscricao_id)),
            destinatario=destinatario,
        )
    return situacoes


def do_desfecho(convocacao_id, *, agora):
    """O estado do aviso do resultado desta convocação, numa frase, ou `""` (156, FR-6445).

    **"Solicitado" até a tentativa, e "enviado" só depois de o servidor de correio aceitar**: a
    resposta do registro sai antes do despacho, e dizer "enviado" ali seria mentir.
    """
    from processo_seletivo.avisos.application.selectors import ultimos_por_convocacao
    from processo_seletivo.avisos.domain.mensagem import instante

    lido = ultimos_por_convocacao([convocacao_id], origem=avisos.DESFECHO, agora=agora)
    if not lido:
        return ""
    destinatario, estado, aceito_em = lido[convocacao_id]
    situacao = SituacaoDoEnvio(
        estado=estado, em=aceito_em, interrupcao=razao_da_interrupcao(destinatario.aviso)
    )
    if situacao.na_fila:
        return f"solicitado em {instante(destinatario.aviso.solicitado_em)}."
    if situacao.aceito:
        return f"enviado em {instante(aceito_em)}: o servidor de correio aceitou a mensagem."
    return situacao.frase


def razao_da_interrupcao(aviso):
    interrupcao = getattr(aviso, "interrupcao", None)
    if interrupcao is None:
        return ""
    # A frase do despacho começa dizendo quem interrompeu; aqui só interessa por quê.
    return interrupcao.motivo.split("antes do envio: ", 1)[-1].rstrip(".")


def total(situacoes):
    """*"5 aceitos pelo servidor de correio, 1 não saiu"*, ou vazio sem aviso nenhum."""
    lidas = [s for s in situacoes if s.estado != nomes.AVISO_DESLIGADO]
    partes = [
        (sum(s.aceito for s in lidas), "aceito", "aceitos", " pelo servidor de correio"),
        (sum(s.na_fila for s in lidas), "na fila", "na fila", ""),
        (sum(s.nao_saiu for s in lidas), "não saiu", "não saíram", ""),
        (sum(s.indeterminado for s in lidas), "sem resposta certa", "sem resposta certa", ""),
        (
            sum(s.estado == avisos.INTERROMPIDO_ANTES_DO_ENVIO for s in lidas),
            "não precisou sair",
            "não precisaram sair",
            "",
        ),
    ]
    return ", ".join(f"{n} {um if n == 1 else muitos}{fim}" for n, um, muitos, fim in partes if n)


__all__ = ["SituacaoDoEnvio", "do_desfecho", "dos_avisos", "razao_da_interrupcao", "total"]
