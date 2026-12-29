"""O Requerimento de Matrícula como documento, para o setor que formaliza (221, FR-12320 a 12324).

**Gerado quando se pede, e nunca guardado** (D-003 da `221`): é o dado mais concentrado que o
sistema coleta sobre uma pessoa, e um acervo dele em arquivo é o que a `031` já havia recusado.

**Nada aqui consulta banco, e o documento é determinístico**: o mesmo Requerimento dá sempre os
mesmos bytes. É o que deixa a exportação conferir, no download, que o arquivo é o que a verificação
mostrou — e por isso o instante da geração não entra em lugar nenhum dele.

**Os rótulos e os valores são os do dossiê** (`domain/rotulos.py`): quem conduz, quem declarou e
quem formaliza leem o mesmo campo com o mesmo nome.
"""

from dataclasses import dataclass

from processo_seletivo.publicacoes.infrastructure.pdf import (
    ANTES_DE_LINHA,
    CENTRO,
    CORPO_ATO,
    CORPO_NOTA,
    CORPO_SECAO,
    CORPO_TEXTO,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    render_documento,
)
from processo_seletivo.requerimentos.domain import rotulos

TITULO = "Requerimento de Matrícula"


@dataclass(frozen=True)
class Assinatura:
    """O que se escreve junto do campo de assinatura do responsável legal (242, FR-14453)."""

    declaracao: str
    estudante: str
    aceita_em: str
    responsavel: str
    cpf: str
    vinculo: str
    #: Distingue este envio do anterior: a assinatura vale para um só.
    codigo: str


NAO_INFORMADO = "não informado"
# Apertados de propósito: com todos os campos numa linha, o documento cabe numa página só, e quem
# formaliza não vira a folha para ler o envio.
ENTRE_GRUPOS = 7.0
ENTRE_PARES = 0.0
RECUO_DO_VALOR = 205.0
SUBIR_PARA_A_LINHA = -11.5
# Cabe a assinatura à mão e o selo da eletrônica.
ESPACO_PARA_ASSINAR = 52.0


def _par(composicao, rotulo, valor):
    composicao.escrever(rotulo, tamanho=CORPO_NOTA, antes=ENTRE_PARES)
    composicao.escrever(valor, tamanho=CORPO_TEXTO, recuo=RECUO_DO_VALOR, antes=SUBIR_PARA_A_LINHA)


def _grupo(composicao, titulo, pares):
    composicao.escrever(titulo, tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_GRUPOS, junto=True)
    for rotulo, valor in pares:
        _par(composicao, rotulo, valor or NAO_INFORMADO)


def _lista(itens):
    itens = [item[:1].lower() + item[1:] for item in itens]
    return itens[0] if len(itens) == 1 else f"{', '.join(itens[:-1])} e {itens[-1]}"


def _campo_de_assinatura(composicao, assinatura):
    """A declaração, quem já a aceitou e a linha do responsável, num bloco que não se parte.

    **O estudante não assina de novo** (D-003): o aceite dele, na conta dele, está dito com dia e
    hora. A linha é de quem o representa ou assiste.
    """
    with composicao.bloco():
        composicao.escrever(
            "Assinatura do responsável legal",
            tamanho=CORPO_SECAO,
            fonte=NEGRITO,
            antes=ENTRE_GRUPOS,
            junto=True,
        )
        composicao.escrever(assinatura.declaracao, tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA)
        composicao.escrever(
            f"{assinatura.estudante} aceitou esta declaração em {assinatura.aceita_em}.",
            tamanho=CORPO_NOTA,
            antes=ANTES_DE_LINHA + 3,
        )
        composicao.espaco(ESPACO_PARA_ASSINAR)
        composicao.regua()
        composicao.escrever(assinatura.responsavel, tamanho=CORPO_TEXTO, antes=ANTES_DE_LINHA + 3)
        composicao.escrever(
            f"{assinatura.vinculo} · CPF {assinatura.cpf}",
            tamanho=CORPO_NOTA,
            antes=ANTES_DE_LINHA,
        )
        composicao.escrever(
            f"Vale para o envio {assinatura.codigo}. Se o Requerimento for atualizado, é preciso "
            "assinar de novo.",
            tamanho=CORPO_NOTA,
            antes=ANTES_DE_LINHA + 3,
        )


def render_pdf(requerimento, *, protocolo, identificacao, envio, fora=(), assinatura=None) -> bytes:
    """O PDF do requerimento enviado.

    `protocolo` vai no rodapé. `identificacao` e `envio` são listas de pares já legíveis: o Edital,
    o Perfil e a pessoa; quando ela enviou e aceitou a declaração. `fora` são os campos que este
    documento não leva, e ele diz quais são — calar faria o leitor concluir que a pessoa não os
    declarou.
    """
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    composicao.escrever(TITULO.upper(), tamanho=CORPO_ATO, fonte=NEGRITO, alinhamento=CENTRO)
    _grupo(composicao, "Identificação", identificacao)
    grupos = rotulos.grupos_de(requerimento)
    # A renda sai na medida em que foi declarada (242), e só essa se nomeia entre os que faltam.
    fora = tuple(campo for _, campos in grupos for campo in campos if campo in fora)
    for titulo, campos in grupos:
        pares = [
            (rotulos.ROTULOS[campo], rotulos.legivel(campo, getattr(requerimento, campo)))
            for campo in campos
            if campo not in fora
        ]
        if pares:
            _grupo(composicao, titulo, pares)
    _grupo(composicao, "Envio", envio)
    if assinatura is not None:
        _campo_de_assinatura(composicao, assinatura)
    composicao.espaco(ENTRE_GRUPOS)
    composicao.regua()
    composicao.escrever(
        "Dados declarados pela pessoa. A comissão não os confere.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA + 3,
    )
    if fora:
        composicao.escrever(
            f"Não constam deste documento: {_lista([rotulos.ROTULOS[c] for c in fora])}.",
            tamanho=CORPO_NOTA,
            antes=ANTES_DE_LINHA,
        )
    # Sem o brasão: é a cópia legível do que a pessoa declarou, e não um ato da instituição.
    return render_documento(composicao, identificacao=f"{TITULO} · {protocolo}", com_brasao=False)


__all__ = ["TITULO", "render_pdf"]
