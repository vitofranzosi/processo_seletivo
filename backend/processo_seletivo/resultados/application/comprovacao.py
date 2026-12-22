"""O grupo que a documentação comprova, decidido na consolidação da Etapa indicada (204, FR-10824).

**O ato só rebaixa.** A escolha do grupo é do candidato, e a comissão confere: ou o declarado se
comprova, ou vale um de prioridade menor. Ninguém sobe de grupo por decisão de quem avalia — e, no
cumprimento de um recurso, ninguém desce além do que o Resultado protegido já dizia.

Uma regra só para a tela que oferece, para o ato que grava e para o julgamento do recurso.
"""

from typing import NamedTuple

from processo_seletivo.editais.domain import grupos
from processo_seletivo.shared.api.problems import DomainError


class Comprovacao(NamedTuple):
    """O que se pode registrar sobre o grupo de uma inscrição, e o que vale se nada for dito."""

    declarado: str
    declarado_id: str
    # Os grupos que o ato admite além do declarado, na ordem: `{"id", "name", ...}`.
    opcoes: tuple = ()
    # O grupo considerado hoje, quando já não é o declarado — só no cumprimento de decisão.
    atual: str = ""
    motivo: str = ""


def _e_a_etapa(conteudo, etapa_id) -> bool:
    indicada = grupos.etapa_da_comprovacao(conteudo)
    return indicada is not None and str(indicada.get("id")) == str(etapa_id)


def da_inscricao(conteudo, etapa_id, inscricao, *, protegido=None) -> Comprovacao | None:
    """`None` fora da Etapa da comprovação, e para a inscrição que não declarou grupo publicado."""
    if not _e_a_etapa(conteudo, etapa_id):
        return None
    declarado = grupos.por_id(conteudo).get(str(inscricao.grupo_id))
    if declarado is None:
        return None
    opcoes = grupos.inferiores(conteudo, inscricao.grupo_id)
    atual, motivo = "", ""
    if protegido is not None:
        from processo_seletivo.recursos.domain.pejus import piora_no_grupo

        opcoes = [
            grupo
            for grupo in opcoes
            if not piora_no_grupo(conteudo=conteudo, protegido=protegido, grupo_id=grupo["id"])
        ]
        atual = str(protegido.grupo_comprovado_id or "")
        motivo = protegido.motivo_do_grupo
    return Comprovacao(
        declarado=str(declarado.get("name") or ""),
        declarado_id=str(inscricao.grupo_id),
        opcoes=tuple(opcoes),
        atual=atual,
        motivo=motivo,
    )


def decidir(comprovacao, informado, inscricao):
    """`(grupo_comprovado_id, motivo_do_grupo)` a gravar — nulo e vazio no declarado.

    `informado` é `{"grupo", "motivo"}`, ou `None` quando ninguém disse nada: vale então o que já
    valia, que na primeira consolidação é o declarado.
    """
    if informado is None:
        if comprovacao is None or not comprovacao.atual:
            return None, ""
        return comprovacao.atual, comprovacao.motivo
    grupo = str(informado.get("grupo") or "").strip()
    motivo = str(informado.get("motivo") or "").strip()
    if not grupo or (comprovacao is not None and grupo == comprovacao.declarado_id):
        return None, ""
    campo = f"grupo-{inscricao.id}"
    if comprovacao is None:
        raise DomainError(
            "group_proof_not_available",
            "O Edital não indicou esta Etapa para comprovar o grupo de prioridade.",
            422,
            campo=campo,
        )
    if grupo not in {str(opcao["id"]) for opcao in comprovacao.opcoes}:
        raise DomainError(
            "group_not_lower",
            f"Na inscrição {inscricao.protocolo}, escolha o grupo declarado ou um de prioridade "
            "menor: a comprovação não leva ninguém a um grupo de prioridade maior.",
            422,
            campo=campo,
        )
    if not motivo:
        raise DomainError(
            "group_reason_required",
            f"Na inscrição {inscricao.protocolo}, escreva por que a documentação não comprova o "
            f"grupo declarado, {comprovacao.declarado}.",
            422,
            campo=f"motivo-do-grupo-{inscricao.id}",
        )
    return grupo, motivo
