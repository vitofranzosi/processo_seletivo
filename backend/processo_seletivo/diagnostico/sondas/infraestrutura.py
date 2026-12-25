"""As quatro evidências que a infraestrutura fornece (222, FR-12440 a FR-12444).

**O GPS só lê.** Não executa backup, não restaura, não consulta o certificado de fora e não ganha
privilégio para nada disso (FR-12443). Cada frase termina dizendo de onde a informação veio e o que
ela não prova — o que a infraestrutura forneceu não se confunde com o que o GPS verificou.
"""

from django.conf import settings

from processo_seletivo.diagnostico.domain import evidencia, nomes, tolerancias
from processo_seletivo.diagnostico.sondas.base import Leitura
from processo_seletivo.diagnostico.sondas.texto import duracao, instante

QUEM_FORNECE = "Quem fornece: a infraestrutura."


def _ler(contexto, nome):
    """A evidência aceita, ou a `Leitura` de "não verificado" com o motivo do contrato."""
    try:
        return evidencia.ler(settings.DIAGNOSTICO_EVIDENCIAS_DIR, nome, agora=contexto.agora), None
    except evidencia.Recusa as recusa:
        motivo = recusa.motivo[0].upper() + recusa.motivo[1:]
        return None, Leitura(nomes.NAO_VERIFICADO, f"{motivo}. {QUEM_FORNECE}")


def _origem(lida):
    return f"Fornecido pela infraestrutura ({lida.responsavel})."


def _resumo(lida):
    return f": {lida.resumo}" if lida.resumo else ""


def _por_idade(contexto, nome, frase, limite):
    lida, recusa = _ler(contexto, nome)
    if recusa:
        return recusa
    idade = contexto.agora - lida.obtida_em
    situacao = tolerancias.por_idade(idade, tolerancias.DAS_EVIDENCIAS[nome])
    return Leitura(
        situacao,
        f"{frase} em {instante(lida.obtida_em)}, há {duracao(idade)}{_resumo(lida)}. "
        f"{_origem(lida)} {limite}",
    )


def backup(contexto) -> Leitura:
    return _por_idade(
        contexto,
        tolerancias.EVIDENCIA_BACKUP,
        "Concluído",
        "Não prova que o backup pode ser restaurado.",
    )


def restauracao(contexto) -> Leitura:
    return _por_idade(
        contexto,
        tolerancias.EVIDENCIA_RESTAURACAO,
        "Ensaiada",
        "Vale pelo registro de quem fez o ensaio.",
    )


def verificacao_externa(contexto) -> Leitura:
    return _por_idade(
        contexto,
        tolerancias.EVIDENCIA_VERIFICACAO_EXTERNA,
        "O monitor consultou o sistema",
        "Prova que o monitor consultou, e não que ele alertaria.",
    )


def certificado(contexto) -> Leitura:
    lida, recusa = _ler(contexto, tolerancias.EVIDENCIA_CERTIFICADO)
    if recusa:
        return recusa
    if contexto.agora - lida.obtida_em > tolerancias.CERTIFICADO_LEITURA_MAXIMA:
        return Leitura(
            nomes.NAO_VERIFICADO,
            f"A data de expiração foi lida em {instante(lida.obtida_em)}, há mais de uma hora: é "
            f"antiga demais para valer. {QUEM_FORNECE}",
        )
    falta = lida.valida_ate - contexto.agora
    situacao = tolerancias.do_certificado(falta)
    if falta.total_seconds() < 0:
        prazo = f"Vencido em {instante(lida.valida_ate)}."
    else:
        prazo = f"Válido até {instante(lida.valida_ate)}, por mais {duracao(falta)}."
    return Leitura(
        situacao, f"{prazo} {_origem(lida)} É o certificado em uso no servidor, lido por ele."
    )
