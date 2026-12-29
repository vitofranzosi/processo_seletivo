"""O que levar, ou ter em mãos, quando o documento não se envia pelo portal (217, FR-12052).

**A mesma lista da chamada, sem campo de envio**: o que o Edital exige, com a instrução publicada,
separando o que é de todas as pessoas do que é *só se for o seu caso*. O que veio da inscrição
aparece como já recebido, para ninguém levar de novo.

Puro, sobre a leitura documental que a página já fez.
"""

from dataclasses import dataclass

from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.portal import obrigacoes

O_QUE_LEVAR = "O que levar"
O_QUE_TER_EM_MAOS = "O que ter em mãos"
O_QUE_JA_RECEBEMOS = "O que já recebemos"
ANCORA = "o-que-levar"


@dataclass(frozen=True)
class Documento:
    nome: str
    instrucao: str = ""
    condicao: str = ""
    modelo: dict | None = None
    #: *"Já recebido na inscrição, em 02/12/2026."*, vazio no que ainda se leva.
    recebido: str = ""
    #: O que a comissão escreveu do que faltou (217, FR-12065, FR-12067): só a própria pessoa lê.
    motivo: str = ""
    #: O item do requerimento assinado, que diz quem assina (242); `None` nos demais.
    assinatura: object = None


@dataclass(frozen=True)
class ALevar:
    #: O do que falta; `titulo_da_lista` é o que a página mostra.
    titulo: str
    de_todos: tuple = ()
    se_for_o_caso: tuple = ()
    opcionais: tuple = ()
    ja_recebidos: tuple = ()
    #: O que alguém registrou que faltou, e o instante do último registro.
    pendentes: tuple = ()
    registrado_em: object = None
    #: Algo que veio da inscrição ainda espera a comissão.
    em_analise: bool = False
    #: No balcão. Por outro canal não há "local" onde assinar (242).
    presencial: bool = True

    @property
    def recebida(self):
        """A comissão registrou a entrega, e nada ficou pendente."""
        return self.registrado_em is not None and not self.pendentes and not self.de_todos

    @property
    def titulo_da_lista(self):
        """*"O que levar"* no alto de uma lista toda recebida mandaria levar de novo."""
        return self.titulo if self.ha_o_que_levar else O_QUE_JA_RECEBEMOS

    @property
    def ha_o_que_levar(self):
        return bool(self.pendentes or self.de_todos or self.se_for_o_caso or self.opcionais)

    @property
    def so_se_for_o_caso(self):
        """Quem não está em nenhum caso não precisa fazer nada, e a página o diz."""
        return self.ha_o_que_levar and not (self.de_todos or self.pendentes)


def da_leitura(leitura, *, presencial):
    """A lista de uma chamada que atende fora do portal, ou `None` sem documento pedido."""
    if leitura is None or not leitura.pedidos:
        return None
    grupos = {
        "de_todos": [],
        "se_for_o_caso": [],
        "opcionais": [],
        "ja_recebidos": [],
        "pendentes": [],
    }
    for lido in leitura.pedidos:
        if lido.estado == nomes.ITEM_NAO_SE_APLICA:
            continue
        documento = Documento(
            nome=lido.nome,
            instrucao=lido.instrucao,
            condicao=lido.condicao or "",
            modelo=lido.modelo,
            recebido=_recebido(lido, presencial=presencial),
            motivo=lido.conferencia.motivo if lido.estado == nomes.ITEM_PENDENTE else "",
            assinatura=lido if lido.e_a_assinatura else None,
        )
        if lido.estado == nomes.ITEM_PENDENTE:
            grupos["pendentes"].append(documento)
        elif documento.recebido:
            grupos["ja_recebidos"].append(documento)
        elif not lido.obrigatorio:
            grupos["opcionais"].append(documento)
        elif lido.condicional:
            grupos["se_for_o_caso"].append(documento)
        else:
            grupos["de_todos"].append(documento)
    return ALevar(
        titulo=O_QUE_LEVAR if presencial else O_QUE_TER_EM_MAOS,
        registrado_em=getattr(leitura.recebimento, "conferido_em", None),
        em_analise=bool(leitura.aguardando_conferencia),
        presencial=presencial,
        **{nome: tuple(documentos) for nome, documentos in grupos.items()},
    )


def _recebido(lido, *, presencial):
    if lido.recebido_no_local:
        quando = obrigacoes.data(lido.conferencia.conferido_em)
        return f"Recebido no local, em {quando}." if presencial else f"Recebido em {quando}."
    aproveitada = lido.aproveitada
    if aproveitada is None or lido.estado == nomes.ITEM_PENDENTE:
        return ""
    onde = "na inscrição" if aproveitada["de"] == "inscricao" else "na chamada anterior"
    return f"Já recebido {onde}, em {obrigacoes.data(aproveitada['em'])}. Não leve de novo."


__all__ = ["ALevar", "ANCORA", "Documento", "da_leitura"]
