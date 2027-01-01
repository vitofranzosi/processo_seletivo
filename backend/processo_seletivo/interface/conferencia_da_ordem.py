"""Quem espera resultado em qual Etapa, e o nome da consequência, nas telas da classificação.

**"Sem resultado" é a chave da Etapa ausente em `pontuacoes`, e não o motivo gravado** (126). O
motivo ("Sem pontuação nas Etapas enumeradas: X, Y.") lista também a Etapa decisória com resultado,
porque ela nunca tem pontuação; para contar quem está sem resultado, ele diria a mais. A chave
existe sempre que há Resultado vigente da Etapa, com ou sem pontuação
(`universo_classificavel.preparar`).
"""

from processo_seletivo.editais.domain import alcance as alcance_da_etapa


def rotulo_da_consequencia(consequencia):
    """O nome da consequência, e não o enum (164): o rótulo do próprio modelo, uma grafia só."""
    from processo_seletivo.resultados.models import ResultadoEtapa

    try:
        return ResultadoEtapa.Consequencia(consequencia).label
    except ValueError:
        return consequencia


def alcance_das_etapas(proposta):
    """`{Etapa enumerada: Modalidades que ela alcança, ou None = todas}` (163).

    A Etapa que não alcança a pessoa não está pendente para ela: sem isto, a heteroidentificação
    aparecia como resultado que falta a quem concorre só pela ampla (228).
    """
    versao, etapas = proposta.get("versao"), proposta.get("etapas") or {}
    conteudo = versao.content if versao is not None else {}
    return {
        identidade: alcance_da_etapa.modalidades_alcancadas(conteudo, etapas.get(identidade) or {})
        for identidade in (str(item) for item in (proposta.get("marco") or {}).get("stages") or [])
    }


def espera_resultado(item, etapa_id, alcancadas):
    """A pessoa ainda não tem resultado nesta Etapa, e a Etapa a alcança?"""
    return etapa_id not in (item.get("pontuacoes") or {}) and (
        alcancadas is None or str(item.get("modalidade_id")) in alcancadas
    )


__all__ = ["alcance_das_etapas", "espera_resultado", "rotulo_da_consequencia"]
