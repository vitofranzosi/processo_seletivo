"""O serviço de IA que o assistente usa (252, FR-15641).

**Não conversa com o modelo.** Pede a lista de modelos, que não ocupa a GPU: prova que o serviço
responde, que aceita a chave e que o modelo em uso continua lá. Não prova que ele responde bem, nem
que é o mesmo de antes; isso é da conferência, na página do assistente.

Só se aplica ao serviço configurado pela interface e com alguém usando: sem frente habilitada, um
serviço fora do ar não faz falta a ninguém.
"""

from processo_seletivo.diagnostico.domain import nomes
from processo_seletivo.diagnostico.sondas.base import Leitura


def _alguem_usa() -> bool:
    from processo_seletivo.duvidas.application import habilitacao
    from processo_seletivo.duvidas.models import HabilitacaoDoAssistente

    if habilitacao.piloto_atende():
        return True
    editais = HabilitacaoDoAssistente.objects.exclude(edital=None).values_list("edital", flat=True)
    return any(habilitacao.pagina_publica_atende(edital) for edital in editais.distinct())


def servico_de_ia(contexto) -> Leitura:
    from processo_seletivo.ia.application import servico
    from processo_seletivo.ia.application.configuracao import FRASES
    from processo_seletivo.ia.domain import falhas
    from processo_seletivo.ia.domain.falhas import FalhaDoServico
    from processo_seletivo.ia.infrastructure import litellm

    configuracao = servico.ultima()
    if configuracao is None:
        return Leitura(nomes.NAO_SE_APLICA, "Nenhum serviço de IA configurado.")
    if not _alguem_usa():
        return Leitura(nomes.NAO_SE_APLICA, "O assistente não está habilitado para ninguém.")
    if configuracao.estado.suspenso_em is not None:
        return Leitura(
            nomes.ATENCAO,
            "Suspenso: respondeu uma instalação que não foi conferida. Só volta depois de uma nova "
            "conferência.",
        )
    try:
        oferecidos = litellm.listar(
            configuracao.endereco,
            servico.abrir_chave(configuracao.chave),
            # São duas leituras, a lista e os detalhes: cada uma com metade do que resta.
            tempo_limite=max(contexto.resta() / 2, 0.5),
        )
    except FalhaDoServico as falha:
        return Leitura(nomes.ATENCAO, FRASES.get(falha.codigo, FRASES[falhas.INDISPONIVEL]))
    oferta = next((item for item in oferecidos if item.nome == configuracao.modelo), None)
    if oferta is None:
        return Leitura(
            nomes.ATENCAO,
            f"O serviço respondeu, mas não oferece mais o modelo em uso ({configuracao.modelo}).",
        )
    conhecidas = set(configuracao.instalacoes)
    if conhecidas and oferta.instalacoes and not conhecidas & set(oferta.instalacoes):
        return Leitura(
            nomes.ATENCAO,
            f"O serviço trocou a instalação do modelo {configuracao.modelo}. O assistente vai "
            "parar na próxima pergunta, até uma nova conferência.",
        )
    return Leitura(
        nomes.OPERACIONAL,
        f"O serviço respondeu, aceitou a chave e oferece o modelo {configuracao.modelo}. Não prova "
        "a qualidade das respostas.",
    )
