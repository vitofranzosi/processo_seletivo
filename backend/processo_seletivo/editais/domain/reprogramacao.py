"""Reprogramar o Cronograma: todas as datas a partir da nova abertura das inscrições (244).

Funções puras sobre os Eventos na forma do rascunho (`startAt` e `endAt` como `datetime`). Nada aqui
grava: quem grava é a tela, pela mesma porta do passo Cronograma.

**A conta é a dos modelos do GPS** (FR-14611): `referencia.deslocar`, chamada como está. Uma segunda
conta divergiria dela na primeira mudança, e refatorá-la para cá poria em risco a reconstrução dos
modelos já aplicados, que depende do resultado byte a byte.
"""

from datetime import date, datetime

from processo_seletivo.editais.domain import referencia
from processo_seletivo.shared.tempo import ZONA

# Acima disto dos dois vizinhos, a data costuma ser ano digitado errado. Em quinze Editais do
# Cefor/Ifes o Evento mais afastado fica a 50 dias do vizinho mais próximo; os anos errados que eles
# publicaram, a mais de 350 (244, D-003).
DISTANCIA_SUSPEITA = 180


class ForaDoCalendario(ValueError):
    """Um Evento do rascunho está tão longe que a conta sai dos anos 1 a 9999."""

    def __init__(self, evento):
        self.evento = evento
        super().__init__("Evento fora do calendário")


def dia(instante) -> date | None:
    return instante.astimezone(ZONA).date() if instante is not None else None


def atuais(eventos):
    """`{id: (início, término)}` como estão no rascunho."""
    return {
        str(evento["id"]): (dia(evento["startAt"]), dia(evento.get("endAt"))) for evento in eventos
    }


def partida(eventos):
    """O período de inscrições ou, sem ele, o Evento que começa primeiro (FR-14605)."""
    designado = next((evento for evento in eventos if evento.get("isRegistrationPeriod")), None)
    return designado or min(eventos, key=lambda evento: evento["startAt"], default=None)


def distantes(inicios):
    """As posições longe demais dos dois vizinhos, na ordem do Cronograma (FR-14607).

    Na ponta valem os dois mais próximos: com um só, a linha certa seria acusada pelo erro da linha
    ao lado.
    """
    total = len(inicios)
    achadas = set()
    for posicao, inicio in enumerate(inicios):
        if posicao == 0:
            vizinhos = (1, 2)
        elif posicao == total - 1:
            vizinhos = (posicao - 1, posicao - 2)
        else:
            vizinhos = (posicao - 1, posicao + 1)
        distancias = [
            abs((inicio - inicios[vizinho]).days) for vizinho in vizinhos if 0 <= vizinho < total
        ]
        if distancias and min(distancias) > DISTANCIA_SUSPEITA:
            achadas.add(posicao)
    return achadas


def partida_suspeita(eventos) -> bool:
    inicios = [dia(evento["startAt"]) for evento in eventos]
    return eventos.index(partida(eventos)) in distantes(inicios)


def calcular(eventos, *, de: date, para: date):
    """`{id: (início, término)}` com todo Evento movido `para - de` dias corridos (FR-14610).

    `de` é a data de partida como a pessoa a confirmou: a do rascunho, ou a que ela corrigiu.
    Levanta `ForaDoCalendario` com o Evento que não cabe: o Cronograma aceita 31/12/9999.
    """
    alvo = partida(eventos)
    linhas = []
    for evento in eventos:
        inicio = evento["startAt"].astimezone(ZONA)
        if evento is alvo:
            inicio = inicio.replace(year=de.year, month=de.month, day=de.day)
        termino = evento.get("endAt")
        linhas.append(
            {
                "id": str(evento["id"]),
                "startAt": inicio.isoformat(),
                "endAt": termino.isoformat() if termino is not None else None,
            }
        )
    try:
        movido = referencia.deslocar({"schedule": linhas}, ancora_id=str(alvo["id"]), data=para)
    except OverflowError as exc:
        mais_longe = max(
            eventos,
            key=lambda evento: abs((dia(evento.get("endAt") or evento["startAt"]) - de).days),
        )
        raise ForaDoCalendario(mais_longe) from exc
    return {
        linha["id"]: (
            dia(datetime.fromisoformat(linha["startAt"])),
            dia(datetime.fromisoformat(linha["endAt"])) if linha["endAt"] else None,
        )
        for linha in movido["schedule"]
    }


def _na_data(instante, data):
    """O mesmo horário de parede em outro dia. No mesmo dia, o próprio instante, sem tocá-lo."""
    if instante is None or data == dia(instante):
        return instante
    parede = instante.astimezone(ZONA)
    return parede.replace(year=data.year, month=data.month, day=data.day)


def com_as_datas(eventos, datas):
    """Os Eventos do rascunho com as datas conferidas, e nada mais mudado (FR-14613)."""
    return [
        {
            **evento,
            "startAt": _na_data(evento["startAt"], datas[str(evento["id"])][0]),
            "endAt": _na_data(evento.get("endAt"), datas[str(evento["id"])][1]),
        }
        for evento in eventos
    ]


def problema(evento, inicio, termino) -> str:
    """Por que estas datas não se gravam, ou `""` (FR-14615)."""
    exigidas = [inicio] if evento.get("endAt") is None else [inicio, termino]
    if any(data is None or not referencia.ancora_aceitavel(data) for data in exigidas):
        return "Informe uma data válida entre 2000 e 2100."
    novo = com_as_datas([evento], {str(evento["id"]): (inicio, termino)})[0]
    if novo["endAt"] is not None and novo["endAt"] < novo["startAt"]:
        return "O término fica antes do início."
    return ""


def dia_da_semana(data) -> str:
    return referencia.DIAS_DA_SEMANA[data.weekday()] if data is not None else ""


def marcas(inicio, termino, *, hoje, ano, distante=False):
    """O que pede conferência, em palavras. Nenhuma destas impede de gravar (FR-14614)."""
    achadas = []
    if inicio < hoje:
        achadas.append("antes de hoje")
    if inicio.weekday() >= 5:
        achadas.append(f"começa no {dia_da_semana(inicio)}")
    if termino is not None and termino.weekday() >= 5:
        achadas.append(f"termina no {dia_da_semana(termino)}")
    if inicio.year != ano:
        achadas.append(f"fora de {ano}")
    if distante:
        achadas.append("longe dos Eventos vizinhos")
    return achadas


def registro(eventos, datas, *, corrigida, para, a_mao):
    """O `detalhe` da trilha: a partida e, de cada Evento, o antes e o depois (FR-14626)."""
    alvo = partida(eventos)
    return {
        "versao": 1,
        "partida": {
            "evento": str(alvo["id"]),
            "descricao": alvo.get("description") or "",
            "de": dia(alvo["startAt"]).isoformat(),
            "corrigida": corrigida.isoformat() if corrigida else None,
            "para": para.isoformat(),
        },
        "eventos": [
            {
                "id": str(evento["id"]),
                "inicio": [
                    dia(evento["startAt"]).isoformat(),
                    datas[str(evento["id"])][0].isoformat(),
                ],
                "termino": (
                    [dia(evento["endAt"]).isoformat(), datas[str(evento["id"])][1].isoformat()]
                    if evento.get("endAt") is not None
                    else None
                ),
                "a_mao": str(evento["id"]) in a_mao,
            }
            for evento in eventos
        ],
    }
