"""Derivação única dos efeitos da decisão sobre as inscrições (182, FR-8440 a FR-8449)."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from processo_seletivo.coincidencias.models import EfeitoDaInscricao


@dataclass(frozen=True)
class InscricaoParaEfeito:
    id: UUID
    identity_subject: str
    profile_id: UUID
    submitted_at: datetime
    protocolo: str


@dataclass(frozen=True)
class EfeitoCalculado:
    inscricao_id: UUID
    efeito: str
    razao: str
    ordem: int
    substituida_por_id: UUID | None = None

    @property
    def efetiva(self):
        return self.efeito == EfeitoDaInscricao.Efeito.EFETIVA


def _ordem(inscricao: InscricaoParaEfeito):
    # O protocolo é o desempate institucional já congelado; o UUID fica só como última defesa para
    # dado sintético ou legado que viole a unicidade que a base atual garante.
    return (inscricao.submitted_at, inscricao.protocolo, str(inscricao.id))


def calcular_efeitos(
    inscricoes: Iterable[InscricaoParaEfeito],
    grupos_por_identidade: dict[str, int],
    compatibilidades_por_identidade: dict[str, str],
    limite: int | None = None,
) -> tuple[EfeitoCalculado, ...]:
    """Exclui identificações incompatíveis e aplica unicidade/teto ao grupo compatível.

    A função não consulta CPF nem banco: recebe a conclusão institucional e devolve a prévia
    reproduzível que a decisão materializa.
    """
    if limite is not None and limite <= 0:
        raise ValueError("O limite de inscrições precisa ser positivo.")

    por_grupo: dict[int, list[InscricaoParaEfeito]] = {}
    calculados: list[EfeitoCalculado] = []
    compatibilidade_por_grupo: dict[int, str] = {}
    ordenadas_globalmente = sorted(inscricoes, key=_ordem, reverse=True)
    ordem_total = {item.id: posicao for posicao, item in enumerate(ordenadas_globalmente, start=1)}
    for inscricao in ordenadas_globalmente:
        try:
            grupo = grupos_por_identidade[inscricao.identity_subject]
            compatibilidade = compatibilidades_por_identidade[inscricao.identity_subject]
        except KeyError as exc:
            raise ValueError("Toda identidade precisa de conclusão antes da decisão.") from exc
        anterior = compatibilidade_por_grupo.setdefault(grupo, compatibilidade)
        if anterior != compatibilidade:
            raise ValueError("Identidades do mesmo grupo precisam ter a mesma compatibilidade.")
        if compatibilidade == "INCOMPATIVEL":
            calculados.append(
                EfeitoCalculado(
                    inscricao.id,
                    EfeitoDaInscricao.Efeito.SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL,
                    EfeitoDaInscricao.Razao.IDENTIFICACAO_INCOMPATIVEL,
                    ordem_total[inscricao.id],
                )
            )
            continue
        if compatibilidade != "COMPATIVEL":
            raise ValueError("A compatibilidade da identificação precisa ser explícita.")
        por_grupo.setdefault(grupo, []).append(inscricao)

    if sum(valor == "COMPATIVEL" for valor in compatibilidade_por_grupo.values()) > 1:
        raise ValueError("Somente um grupo pode ser compatível com o CPF.")

    for integrantes in por_grupo.values():
        ordenadas = sorted(integrantes, key=_ordem, reverse=True)
        por_perfil: dict[UUID, list[InscricaoParaEfeito]] = {}
        for inscricao in ordenadas:
            por_perfil.setdefault(inscricao.profile_id, []).append(inscricao)

        vencedoras = [itens[0] for itens in por_perfil.values()]
        vencedoras.sort(key=_ordem, reverse=True)
        efetivas = vencedoras if limite is None else vencedoras[:limite]
        ids_efetivos = {item.id for item in efetivas}
        referencia_do_limite = efetivas[0] if efetivas else None

        for ordem, inscricao in enumerate(ordenadas, start=1):
            vencedora_do_perfil = por_perfil[inscricao.profile_id][0]
            if inscricao.id in ids_efetivos:
                calculados.append(
                    EfeitoCalculado(
                        inscricao.id,
                        EfeitoDaInscricao.Efeito.EFETIVA,
                        EfeitoDaInscricao.Razao.UNICA_NO_PERFIL
                        if len(por_perfil[inscricao.profile_id]) == 1
                        else EfeitoDaInscricao.Razao.MAIS_RECENTE_NO_PERFIL,
                        ordem,
                    )
                )
            elif inscricao.id != vencedora_do_perfil.id:
                calculados.append(
                    EfeitoCalculado(
                        inscricao.id,
                        EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR,
                        EfeitoDaInscricao.Razao.MAIS_RECENTE_NO_PERFIL,
                        ordem,
                        vencedora_do_perfil.id,
                    )
                )
            else:
                calculados.append(
                    EfeitoCalculado(
                        inscricao.id,
                        EfeitoDaInscricao.Efeito.SUBSTITUIDA_POR_ENVIO_POSTERIOR,
                        EfeitoDaInscricao.Razao.LIMITE_DO_EDITAL,
                        ordem,
                        referencia_do_limite.id if referencia_do_limite else None,
                    )
                )

    return tuple(sorted(calculados, key=lambda efeito: str(efeito.inscricao_id)))
