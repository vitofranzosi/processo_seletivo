"""Capacidades do tratamento de CPF coincidente, sempre no escopo integral do caso (182)."""

from dataclasses import dataclass

from processo_seletivo.comissoes.domain.autorizacao import (
    BASE_CONFERENCIA,
    cobre_todos_os_perfis_da_conferencia,
    pode_gerir_comissao,
)

BASE_ANALISE = "coincidencias:analisar"
BASE_DECISAO = "coincidencias:decidir"
BASE_REVISAO = "coincidencias:revisar"


@dataclass(frozen=True)
class Capacidade:
    permissao: str
    base_original: str


def _base_de_gestao(ator, edital):
    if ator is None or edital is None:
        return None
    return pode_gerir_comissao(ator, edital.processo)


def pode_analisar(ator, edital, perfil_ids):
    """Gestão analisa tudo; membro alocado somente quando cobre todos os Perfis envolvidos."""
    base = _base_de_gestao(ator, edital)
    if base is not None:
        return Capacidade(BASE_ANALISE, base.permissao)
    if cobre_todos_os_perfis_da_conferencia(ator, edital, perfil_ids):
        return Capacidade(BASE_ANALISE, BASE_CONFERENCIA)
    return None


def pode_decidir(ator, edital):
    base = _base_de_gestao(ator, edital)
    return Capacidade(BASE_DECISAO, base.permissao) if base is not None else None


def pode_revisar(ator, edital):
    base = _base_de_gestao(ator, edital)
    return Capacidade(BASE_REVISAO, base.permissao) if base is not None else None
