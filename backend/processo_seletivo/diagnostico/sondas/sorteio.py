"""A fonte pública do sorteio, só quando algum Edital vigente a usa (222, FR-12433, D-017).

É a única verificação **condicional ao certame**, e a única que consulta um serviço de terceiro:
por isso só roda na verificação completa. Consultar a Caixa de cinco em cinco minutos, de um
servidor do Ifes, é carga que ninguém pediu.

A leitura é a mesma que a publicação já faz por clique: o último concurso, sem gravar nada.
"""

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Leitura

FONTE = "Loteria Federal"
# Teto da varredura: a condição é uma pergunta de sim ou não, e o primeiro sim basta.
MAXIMO_DE_EDITAIS = 300


def _declara_a_fonte(conteudo) -> bool:
    """Há, em qualquer profundidade do conteúdo publicado, um método de sorteio por esta fonte?"""
    pilha = [conteudo]
    while pilha:
        item = pilha.pop()
        if isinstance(item, dict):
            if item.get("source") == FONTE:
                return True
            pilha.extend(item.values())
        elif isinstance(item, list):
            pilha.extend(item)
    return False


def ha_edital_vigente_com_a_fonte(agora) -> bool:
    """Existe Edital publicado, não encerrado nem cancelado, cuja versão vigente sorteia por ela?

    **O banco filtra antes.** Só são candidatos os Editais que têm alguma versão já vigente citando
    a fonte no conteúdo; para esses poucos, confere-se a versão vigente de verdade. Trazer o
    conteúdo de todo Edital publicado, um a um, faria a pergunta "isto se aplica?" custar mais do
    que a verificação — e estourar o tempo dela.
    """
    from processo_seletivo.processos.models import Edital
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    candidatos = (
        VersaoConsolidada.objects.filter(
            edital__status=Edital.Status.PUBLICADO,
            valid_from__lte=agora,
            content__icontains=FONTE,
        )
        .values_list("edital_id", flat=True)
        .distinct()[:MAXIMO_DE_EDITAIS]
    )
    for edital_id in candidatos:
        vigente = (
            VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__lte=agora)
            .order_by("-valid_from", "-materialized_at")
            .values_list("content", flat=True)
            .first()
        )
        if vigente is not None and _declara_a_fonte(vigente):
            return True
    return False


def fonte_do_sorteio(contexto) -> Leitura:
    if not ha_edital_vigente_com_a_fonte(contexto.agora):
        return Leitura(nomes.NAO_SE_APLICA, f"Nenhum Edital vigente declara sorteio pela {FONTE}.")
    from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import LoteriaFederal

    consulta = LoteriaFederal().consultar_ultimo()
    if consulta.ultimo is None:
        return Leitura(
            nomes.FALHA,
            f"A fonte da {FONTE} não devolveu o último concurso. Nada foi gravado.",
        )
    return Leitura(
        nomes.OPERACIONAL,
        f"A fonte da {FONTE} respondeu: último concurso {consulta.ultimo.numero}. Nada foi "
        "gravado. Não prova que o concurso de um Edital já foi realizado.",
    )
