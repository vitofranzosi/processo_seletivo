"""O conteúdo público da agenda: por dia, por horário, e só o que a FR-7225 permite (167, T-014).

**Uma função para três lugares**: a conferência a chama para a prévia da página pública; a
publicação, para os bytes canônicos do ato; e a página pública mostra o cabeçalho que ela compôs.
A prévia é igual ao que a página mostrará porque as duas saem daqui (FR-7222).

**O que não está na entrada não pode vazar na saída.** A função recebe nome e protocolo de cada
pessoa, e o nome e o local de cada banca — nunca o endereço da sala, o CPF, o e-mail, o telefone, a
Modalidade ou o desfecho (FR-7226). O endereço da sala e o local presencial moram no mesmo campo da
banca (`acesso`), e por isso quem chama passa o `acesso` e a forma, e é esta função que decide: na
forma remota o local sai vazio, sempre.

**Na Etapa restrita por Modalidade, a pessoa é só o protocolo** (`D-009`): a agenda dela é, por
construção, a lista de quem concorre pela reserva; com o nome, publicaria a autodeclaração.
"""

from dataclasses import dataclass
from datetime import UTC

from processo_seletivo.agendamento.domain import nomes
from processo_seletivo.agendamento.domain.horarios import zona
from processo_seletivo.shared.texto import nome_na_publicacao

# A 2 é a do nome em maiúsculas (revisão de 22/12). A página pública lê o nome da inscrição, e não
# dos bytes, porque a lista dela é a dos horários vigentes de todos os atos: é por esta versão que
# ela sabe com que grafia a agenda foi publicada (`nome_publicado`).
VERSAO = 2


@dataclass(frozen=True)
class Item:
    """Uma pessoa num horário, com o que o conteúdo público pode levar dela."""

    inicio: object
    fim: object
    banca: str
    nome: str
    protocolo: str


def nome_publicado(conteudo, nome) -> str:
    """O nome na página da agenda, na grafia da **publicação** — a anterior à 2 fica como saiu."""
    return nome_na_publicacao(nome) if conteudo["versao"] >= 2 else nome or ""


def identificacao(restrita: bool) -> str:
    return nomes.PROTOCOLO if restrita else nomes.NOME_E_PROTOCOLO


def _instante(valor):
    """O instante em UTC, como texto: a forma canônica não depende da zona de quem compõe."""
    return valor.astimezone(UTC).isoformat() if valor is not None else None


def compor(
    *,
    unidade,
    edital,
    etapa,
    publicado_em,
    signatario,
    veiculo,
    forma,
    duracao,
    bancas,
    itens,
    restrita,
    orientacoes="",
    veiculo_detalhe="",
    especie=nomes.PUBLICACAO,
    nota="",
):
    """O conteúdo público, como valor que `canonical_bytes` serializa.

    As orientações entram porque são públicas — o que levar, como se portar —, e o documento do ato
    as imprime; o veículo vem com o detalhe que a confirmação declarou (`D-008`).

    `unidade` é `{"cabecalho", "local", "sigla", "nome"}`; `signatario` é `{"nome", "cargo",
    "atoDeNomeacao"}` ou `None` na prévia, que não é ato e não tem quem assine; `bancas` é
    `[(nome, acesso), …]` na ordem; `itens` é `[Item, …]`, em qualquer ordem.

    Nos atos individuais (entrega C), `itens` é a linha da pessoa afetada, e `nota` diz o que o ato
    muda — "substitui o horário publicado em …", "deixa de valer" —, sem o motivo, que fica na
    trilha (FR-7246, FR-7248).
    """
    modo = identificacao(restrita)
    varias = len(bancas) > 1
    presencial = forma == nomes.PRESENCIAL
    dias = {}
    for item in sorted(itens, key=lambda i: (i.inicio, _ordem(bancas, i.banca), i.protocolo)):
        pessoa = {"protocolo": item.protocolo}
        if modo == nomes.NOME_E_PROTOCOLO:
            pessoa["nome"] = nome_na_publicacao(item.nome)
        horario = {"inicio": _instante(item.inicio), "fim": _instante(item.fim), "pessoa": pessoa}
        if varias:
            horario["banca"] = item.banca
        dia = item.inicio.astimezone(zona()).date().isoformat()
        dias.setdefault(dia, []).append(horario)
    return {
        "versao": VERSAO,
        "cabecalho": {
            "unidade": {
                "cabecalho": list((unidade or {}).get("cabecalho") or []),
                "local": (unidade or {}).get("local", ""),
                "sigla": (unidade or {}).get("sigla", ""),
                "nome": (unidade or {}).get("nome", ""),
            },
            "edital": edital,
            "etapa": etapa,
            "publicadoEm": _instante(publicado_em),
            "signatario": signatario,
            "especie": especie,
            "veiculo": veiculo,
            "veiculoDetalhe": veiculo_detalhe,
            "orientacoes": (orientacoes or "").strip(),
            "forma": forma,
            "duracao": duracao,
            "identificacao": modo,
            **({"nota": nota} if nota else {}),
        },
        "bancas": [
            {"nome": nome, "local": (acesso or "").strip() if presencial else ""}
            for nome, acesso in bancas
        ],
        "dias": [{"dia": dia, "horarios": horarios} for dia, horarios in sorted(dias.items())],
    }


def _ordem(bancas, nome):
    for posicao, (banca, _acesso) in enumerate(bancas):
        if banca == nome:
            return posicao
    return len(bancas)
