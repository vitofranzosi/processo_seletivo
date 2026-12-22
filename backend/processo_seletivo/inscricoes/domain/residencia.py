"""O que a pessoa responde sobre onde mora (205, FR-10912 a FR-10914).

Três respostas valem: um município de um estado, "Moro fora do Brasil" e "Prefiro não informar". A
quarta possibilidade não é resposta: é o rascunho de quem ainda não respondeu, ou o Edital que não
perguntou. Por isso a espécie vazia existe e nunca se lê como "preferiu não informar".

**A tela manda dois campos, e o primeiro decide.** "Moro fora do Brasil" e "Prefiro não informar"
são opções do seletor de estado; com qualquer das duas, o município que vier junto é ignorado, e
não recusado — sem script no navegador, o campo continua na tela, e cobrar que a pessoa o apague
seria cobrar dela um detalhe da página (R-006).
"""

from dataclasses import dataclass

from processo_seletivo.shared import municipios
from processo_seletivo.shared.api.problems import DomainError

SEM_RESPOSTA = ""
MUNICIPIO = "MUNICIPIO"
EXTERIOR = "EXTERIOR"
NAO_INFORMADA = "NAO_INFORMADA"
ESPECIES = (MUNICIPIO, EXTERIOR, NAO_INFORMADA)

#: As duas opções do seletor de estado que não são estado.
OPCOES_SEM_MUNICIPIO = ((EXTERIOR, "Moro fora do Brasil"), (NAO_INFORMADA, "Prefiro não informar"))

FORA_DO_BRASIL = "Fora do Brasil"
PREFERE_NAO_INFORMAR = "Prefere não informar"

FALTA_RESPONDER = (
    "Falta dizer em qual estado você reside. Se preferir, escolha “Prefiro não informar”."
)


@dataclass(frozen=True)
class Resposta:
    especie: str = SEM_RESPOSTA
    municipio: municipios.Municipio | None = None

    def colunas(self) -> dict:
        """As quatro colunas da Inscrição — sempre as quatro, para a troca não deixar resto."""
        lugar = self.municipio
        return {
            "residencia_especie": self.especie,
            "residencia_codigo_ibge": lugar.codigo_ibge if lugar else "",
            "residencia_municipio": lugar.nome if lugar else "",
            "residencia_uf": lugar.uf if lugar else "",
        }

    def campos(self) -> dict:
        """O que os dois campos da tela mostram para esta resposta."""
        if self.municipio:
            return {"estado": self.municipio.uf, "municipio": self.municipio.nome}
        return {"estado": self.especie, "municipio": ""}


def ler(estado, municipio) -> Resposta:
    """A resposta que os dois campos dizem, conferida contra a lista — ou a recusa, em palavras."""
    estado = str(estado or "").strip()
    municipio = " ".join(str(municipio or "").split())
    if estado in (EXTERIOR, NAO_INFORMADA):
        return Resposta(estado)
    if not estado:
        if municipio:
            raise _recusa("Escolha o estado em que fica esse município.")
        return Resposta()
    nome_do_estado = municipios.nome_do_estado(estado)
    if not nome_do_estado:
        raise _recusa("Escolha o estado na lista.")
    if not municipio:
        raise _recusa("Informe o município.")
    achado = municipios.encontrar(estado, municipio)
    if achado is None:
        raise _recusa(
            f"Não encontramos esse município em {nome_do_estado}. Confira o nome ou o estado."
        )
    return Resposta(MUNICIPIO, achado)


def _recusa(frase):
    return DomainError("invalid_residence", frase, 422)


def da_inscricao(inscricao) -> Resposta:
    """O que está gravado, como foi gravado: sem reler a lista, que pode ter mudado."""
    if inscricao.residencia_especie != MUNICIPIO:
        return Resposta(inscricao.residencia_especie)
    return Resposta(
        MUNICIPIO,
        municipios.Municipio(
            inscricao.residencia_codigo_ibge,
            inscricao.residencia_municipio,
            inscricao.residencia_uf,
        ),
    )


def em_palavras(inscricao) -> str:
    """ "Serra/ES", "Fora do Brasil", "Prefere não informar" — ou vazio, sem resposta."""
    resposta = da_inscricao(inscricao)
    if resposta.municipio:
        return resposta.municipio.rotulo
    return {EXTERIOR: FORA_DO_BRASIL, NAO_INFORMADA: PREFERE_NAO_INFORMAR}.get(resposta.especie, "")
