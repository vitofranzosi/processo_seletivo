"""O Edital que declara como a pessoa convocada atende (217), sobre o cenário da `019`.

**O Evento é o prazo da convocação dos titulares**, como no Edital 72/2026: o vencimento padrão de
`convocar` é o fim dele, e é a comparação dos dois que diz se o período vale (FR-12033).
"""

from dataclasses import dataclass, replace
from datetime import timedelta

from django.utils import timezone

from tests.fixtures import documentos_da_convocacao as d
from tests.fixtures.edital import identificador

BALCAO = identificador(2161, 0)
LOCAL = "Secretaria Acadêmica do Cefor, R. Barão de Mauá, 30, Vitória"
PESSOALMENTE, OUTRO_CANAL, NADA = "IN_PERSON", "OTHER_CHANNEL", "NOTHING"
PELO_PORTAL, A_COMISSAO_DIZ = "VIA_GPS", "STATED_IN_CALL"


@dataclass
class Declaracao:
    """O que o Edital declara. `evento` é `(início, fim, local)`, ou `None` sem apontamento."""

    forma: str
    evento: tuple | None = None
    lugar: str = "GPS"
    endereco: str = ""

    def no_rascunho(self, base):
        for perfil in base["profiles"]:
            perfil["callAttendance"] = self.forma
            perfil["callAttendanceEventId"] = BALCAO if self.evento else None
        base["callVenue"], base["callVenueAddress"] = self.lugar, self.endereco
        if self.evento:
            inicio, fim, local = self.evento
            base["schedule"].append(
                {
                    "id": BALCAO,
                    "type": "Matrícula",
                    "description": "Período para entrega de documentos",
                    "startAt": inicio.isoformat(),
                    "endAt": fim.isoformat(),
                    "order": 90,
                    "location": local,
                }
            )


def do_balcao(*, forma=PESSOALMENTE, local=LOCAL, em=timedelta(days=1), ate=timedelta(days=5)):
    """Pessoalmente, no Evento que começa `em` e termina `ate`."""
    agora = timezone.now().replace(second=0, microsecond=0)
    return Declaracao(forma=forma, evento=(agora + em, agora + ate, local))


def certame(fx, declaracao, *, prefixo, documentos=None, requerimento=False, **extras):
    from tests.fixtures.convocacao import montar_cenario_da_convocacao
    from tests.fixtures.jornada_do_convocado import publicar_com_requerimento

    if requerimento:
        extras["publicar"] = publicar_com_requerimento
    if documentos is not None:
        extras["documentos"] = documentos
    return montar_cenario_da_convocacao(
        fx.gestor,
        fx.api_client,
        fx.manager_headers,
        fx.process_payload,
        prefixo=prefixo,
        atendimento=declaracao,
        **extras,
    )


def convocar(certame, fx, *, prefixo, declaracao=None, vencimento=None, comunicar=True, **kwargs):
    """A primeira da fila convocada, com o prazo do Evento, e a mensagem enviada."""
    from tests.fixtures.jornada_do_convocado import Cenario

    if vencimento is None and declaracao is not None and declaracao.evento:
        vencimento = declaracao.evento[1]
    vencimento = vencimento or timezone.now() + timedelta(days=5)
    pessoa, convocacao = d.convocar_primeira(
        certame, fx.gestor, chave=f"convocar-{prefixo}", vencimento=vencimento, **kwargs
    )
    if comunicar:
        d.comunicar(certame[0], fx.gestor, convocacao, chave=f"comunicar-{prefixo}")
    return Cenario(prefixo, certame[0], pessoa, convocacao)


def montar(
    fx, declaracao, *, prefixo, documentos=None, requerimento=False, orientacao=None, **kwargs
):
    """O certame e a primeira convocada, num passo."""
    c = certame(fx, declaracao, prefixo=prefixo, documentos=documentos, requerimento=requerimento)
    return convocar(c, fx, prefixo=prefixo, declaracao=declaracao, orientacao=orientacao, **kwargs)


def vencido(cenario):
    return replace(cenario, adiantar=timedelta(days=6))
