"""Uma execução do envio: o que o timer roda a cada minuto (210, FR-11401 a FR-11403, FR-11414 a
FR-11423).

**O desenho é o do despacho de avisos da `066`** (D-001), passo a passo:

1. **Chave e configuração.** Desligada, termina sem fazer nada. Ligada e incompleta, recusa nomeando
   o item (FR-11422).
2. **Uma execução por vez**, pela trava consultiva global (FR-11402). Quem não a obtém sai sem
   enviar e sem sinalizar falha.
3. **A tentativa órfã volta à fila.** Com a trava global, toda tentativa sem resultado é de uma
   execução que morreu. Aqui ela recebe `interrompida` e o evento é tentado de novo (FR-11417), ao
   contrário do aviso: o ifes-ads ignora o `id_evento` repetido, e repetir é seguro.
4. **Descoberta**: os atos novos desde o marco viram evento (D-002).
5. **Seleção** na ordem dos atos, até o teto de quantidade, e tentativas até o teto de tempo
   (D-009). Um evento em falha não segura os seguintes (FR-11418). Sem nada elegível, a sonda tenta
   o mais antigo à espera, para perceber a volta do ifes-ads (D-014).
6. **Cada tentativa tem duas gravações**: o início, confirmado antes da chamada, e o resultado,
   depois. O corpo é montado entre as duas e não é gravado (FR-11413).
7. **Alertas** (FR-11423): a execução que gravou falha definitiva ou `fora_da_janela`, ou que
   encontra pendência com mais de um dia, sinaliza falha ao agendador, e o `ps-alerta` avisa.

**Nenhum ato do GPS espera por isto** (FR-11400): nada aqui é chamado de dentro de um ato, e nada
aqui trava as tabelas dos atos.
"""

import hashlib
import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import timedelta

from django.db import connection, transaction
from django.db.models import Max
from django.utils import timezone

from processo_seletivo.integracao_ifes_ads.application import configuracao, consultas, descoberta
from processo_seletivo.integracao_ifes_ads.application.conteudo import ConteudoNaoMontado, montar
from processo_seletivo.integracao_ifes_ads.domain import estado as estado_
from processo_seletivo.integracao_ifes_ads.domain import nomes
from processo_seletivo.integracao_ifes_ads.infrastructure import cliente
from processo_seletivo.integracao_ifes_ads.models import (
    EventoLiberado,
    ResultadoDaEntrega,
    SinalDeAlerta,
    TentativaDeEntrega,
)

# Identificadores, tipos, classes e quantidades. Nunca o corpo, o CPF, o e-mail ou o endereço
# (FR-11420).
logger = logging.getLogger("processo_seletivo.integracao_ifes_ads")

#: A trava da execução: duas execuções nunca enviam juntas.
TRAVA_DO_ENVIO = (
    int.from_bytes(hashlib.sha256(b"integracao_ifes_ads:envio").digest()[:8], "big") >> 1
)


@dataclass
class Resumo:
    desligada: bool = False
    ocupada: bool = False
    orfas: int = 0
    descobertos: int = 0
    tentadas: int = 0
    resultados: dict = field(default_factory=dict)
    parou_por: str = ""
    alertas: list = field(default_factory=list)

    def contar(self, resultado):
        self.resultados[resultado] = self.resultados.get(resultado, 0) + 1

    def __str__(self):
        if self.desligada:
            return "integração com o ifes-ads desligada: nada a enviar"
        if self.ocupada:
            return "outra execução do envio está em curso: nada feito"
        contagem = ", ".join(f"{chave} {valor}" for chave, valor in sorted(self.resultados.items()))
        return (
            f"{self.descobertos} evento(s) descoberto(s); {self.tentadas} tentativa(s)"
            + (f": {contagem}" if contagem else "")
            + (f"; {self.orfas} tentativa(s) interrompida(s) de volta à fila" if self.orfas else "")
            + (f"; parou: {self.parou_por}" if self.parou_por else "")
        )


@contextmanager
def _trava_global():
    # Fora do PostgreSQL é no-op, e é honesto que seja: o SQLite serializa a escrita inteira.
    if connection.vendor != "postgresql":
        yield True
        return
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [TRAVA_DO_ENVIO])
        obtida = cursor.fetchone()[0]
    try:
        yield obtida
    finally:
        if obtida:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [TRAVA_DO_ENVIO])


def _tentativas(evento_id):
    return [
        estado_.Tentativa(
            t.numero,
            t.iniciada_em,
            getattr(getattr(t, "resultado", None), "resultado", None),
            getattr(getattr(t, "resultado", None), "registrado_em", None),
            getattr(getattr(t, "resultado", None), "proxima_em", None),
        )
        for t in TentativaDeEntrega.objects.filter(evento_id=evento_id)
        .select_related("resultado")
        .order_by("numero")
    ]


def _liberado_em(evento_id):
    return EventoLiberado.objects.filter(evento_id=evento_id).aggregate(
        ultima=Max("liberacao__liberado_em")
    )["ultima"]


def _registrar(tentativa, resposta, config, *, imediata=False):
    """Grava o resultado. A temporária ganha a próxima tentativa, ou vira `expirado` (FR-11416)."""
    agora = timezone.now()
    resultado, proxima = resposta.resultado, None
    if resultado in nomes.TEMPORARIAS:
        tentativas = _tentativas(tentativa.evento_id)
        liberado_em = _liberado_em(tentativa.evento_id)
        inicio = estado_.inicio_do_prazo(tentativas, liberado_em=liberado_em)
        if imediata:
            proxima = agora if agora <= inicio + config.prazo else None
        else:
            proxima = estado_.depois_da_temporaria(
                feitas_no_prazo=len(
                    estado_.tentativas_no_prazo(tentativas, liberado_em=liberado_em)
                ),
                registrado_em=agora,
                inicio_do_prazo=inicio,
                intervalos=config.intervalos,
                prazo=config.prazo,
            )
        if proxima is None:
            resultado = nomes.EXPIRADO
    with transaction.atomic():
        ResultadoDaEntrega.objects.create(
            tentativa=tentativa,
            resultado=resultado,
            codigo_http=resposta.codigo_http,
            codigo_erro=resposta.codigo_erro,
            proxima_em=proxima,
            registrado_em=agora,
        )
    return resultado


def _marcar_orfas(config):
    orfas = list(TentativaDeEntrega.objects.filter(resultado__isnull=True).order_by("id"))
    interrompida = cliente.Resposta(nomes.INTERROMPIDA, None, nomes.ERRO_EXECUCAO_INTERROMPIDA)
    resultados = [_registrar(t, interrompida, config, imediata=True) for t in orfas]
    return len(orfas), resultados


def _iniciar(evento):
    """O início da tentativa, gravado e confirmado antes da chamada (D-001)."""
    with transaction.atomic():
        anterior = TentativaDeEntrega.objects.filter(evento=evento).aggregate(n=Max("numero"))["n"]
        return TentativaDeEntrega.objects.create(
            evento=evento, numero=(anterior or 0) + 1, iniciada_em=timezone.now()
        )


def _inesperado(evento, erro):
    """A exceção não prevista é falha definitiva **deste** evento, com alerta, e a fila segue.

    Sem isso, ela derrubaria a execução e deixaria a tentativa órfã; a órfã volta à fila na hora e,
    sendo a mais antiga, seria a primeira da execução seguinte, que cairia de novo — o evento
    seguraria a fila inteira por sete dias (FR-11418). Só o nome da classe: a mensagem pode trazer
    o conteúdo (FR-11420).
    """
    classe = type(erro).__name__
    logger.error(
        "Evento ao ifes-ads %s (%s) não montado ou não enviado: exceção %s",
        evento.id_evento,
        evento.tipo,
        classe,
    )
    return cliente.Resposta(nomes.NAO_MONTADO, None, f"{nomes.ERRO_INESPERADO}:{classe}"[:64])


def _tentar(evento, config):
    try:
        dados = montar(evento)
        corpo_bruto = cliente.corpo(dados)
    except ConteudoNaoMontado as erro:
        return cliente.Resposta(nomes.NAO_MONTADO, None, erro.motivo)
    except Exception as erro:  # ver `_inesperado`
        return _inesperado(evento, erro)
    try:
        return cliente.enviar(
            url=config.url,
            segredo=config.segredo,
            corpo_bruto=corpo_bruto,
            tempo_limite=config.tempo_limite,
        )
    except Exception as erro:  # ver `_inesperado`
        return _inesperado(evento, erro)


def _pendencia_antiga(agora):
    """Pendência com mais de um dia alerta, e no máximo uma vez por dia (FR-11423, D-010)."""
    limite = agora - timedelta(hours=nomes.PENDENCIA_ANTIGA_HORAS)
    mais_antiga = consultas.pendentes().values_list("pendente_desde", flat=True).first()
    if mais_antiga is None or mais_antiga > limite:
        return False
    if SinalDeAlerta.objects.filter(motivo=nomes.PENDENCIA_ANTIGA, emitido_em__gt=limite).exists():
        return False
    SinalDeAlerta.objects.create(motivo=nomes.PENDENCIA_ANTIGA, emitido_em=agora)
    return True


def _alertas(resumo, agora):
    alertas = [
        f"{resumo.resultados[resultado]} {resultado}"
        for resultado in nomes.QUE_ALERTAM
        if resumo.resultados.get(resultado)
    ]
    if _pendencia_antiga(agora):
        alertas.append(
            f"evento pendente há mais de {nomes.PENDENCIA_ANTIGA_HORAS} horas "
            "(situacao_dos_eventos_ao_ifes_ads)"
        )
    return alertas


def enviar_eventos(*, limite=None, relogio=time.monotonic):
    """Uma execução. Devolve o resumo; `ConfiguracaoIncompleta` com a chave ligada e item
    faltando."""
    resumo = Resumo()
    config = configuracao.ler()
    if config is None:
        resumo.desligada = True
        return resumo
    limite = limite or config.limite
    with _trava_global() as obtida:
        if not obtida:
            resumo.ocupada = True
            return resumo
        resumo.orfas, resultados_das_orfas = _marcar_orfas(config)
        for resultado in resultados_das_orfas:
            if resultado == nomes.EXPIRADO:
                resumo.contar(resultado)
        resumo.descobertos = descoberta.descobrir(desde=config.desde)
        agora = timezone.now()
        selecionados = list(consultas.elegiveis(agora=agora)[:limite]) or list(
            consultas.sonda(agora=agora)
        )
        inicio = relogio()
        for evento in selecionados:
            if relogio() - inicio > config.duracao_maxima:
                resumo.parou_por = "teto de tempo da execução"
                break
            tentativa = _iniciar(evento)
            resposta = _tentar(evento, config)
            resultado = _registrar(tentativa, resposta, config)
            resumo.tentadas += 1
            resumo.contar(resultado)
            if resultado not in nomes.ENTREGUES:
                logger.warning(
                    "Evento ao ifes-ads %s (%s), tentativa %s: %s %s %s.",
                    evento.id_evento,
                    evento.tipo,
                    tentativa.numero,
                    resultado,
                    resposta.codigo_http or "-",
                    resposta.codigo_erro or "-",
                )
        resumo.alertas = _alertas(resumo, timezone.now())
    logger.info("Envio ao ifes-ads: %s.", resumo)
    return resumo


__all__ = ["Resumo", "TRAVA_DO_ENVIO", "enviar_eventos"]
