"""Quem já tem convocação ou aceite por outra lista do mesmo Perfil (223).

**Duas listas não são duas vagas.** O cotista concorre à reservada e à ampla, e ocupa uma vaga só.
A `016` cuida disso quando as duas são apuradas juntas; quando a segunda chamada vinha depois do
aceite da primeira, a pessoa ocupava as duas, e nada acusava.

**Uma leitura para todas as perguntas**: a recusa da chamada, a parada do gesto dos titulares, a
recusa do segundo aceite e o que a tela diz ao lado do nome. Quatro leituras divergiriam, e a tela
ofereceria o que o comando nega.

**Nada aqui decide em qual lista a pessoa fica** (FR-12504). Nenhuma norma lida responde, e a
pergunta é da instituição: as frases dizem o que há e o que se pode fazer, e param aí.
"""

from datetime import datetime
from typing import NamedTuple

from django.db.models import Q
from django.utils import timezone

from processo_seletivo.convocacao.application import selectors
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import Convocacao
from processo_seletivo.editais.domain.recortes import recortes_do_perfil
from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.shared.api.problems import DomainError


class NoutraLista(NamedTuple):
    """A situação da inscrição por outra lista: com aceite, ou com a convocação em aberto."""

    lista: str
    aceita: bool
    desde: datetime


def do_recorte(*, edital, perfil_id, marco_id, lista_id, inscricao_id=None, at=None):
    """`{chave da inscrição: NoutraLista}` de quem as outras listas do Perfil já chamaram.

    **O Perfil, e não o marco** (D-004): é o alcance da desistência da `208`, e a trava precisa ver
    as mesmas convocações que ela encerra. Só as vigentes contam, e a encerrada sem aceite não
    impede (FR-12503).

    **Consulta fixa, por conjunto** (SC-6102): `inscricao_id` só estreita a leitura para o registro
    de um desfecho. A versão do Edital, que dá o rótulo, só é lida quando há o que rotular.
    """
    outras = (
        Convocacao.objects.filter(edital=edital, perfil_id=perfil_id)
        .exclude(Q(marco_id=marco_id) & _da_lista(lista_id))
        .prefetch_related("desfechos", "sucessoras")
        .order_by("criado_em", "id")
    )
    if inscricao_id is not None:
        outras = outras.filter(inscricao_id=inscricao_id)
    lidas = {}
    for convocacao in selectors.vigentes(outras):
        desfecho = selectors.desfecho_de(convocacao)
        if desfecho is not None and desfecho.especie not in nomes.DESFECHOS_QUE_INCLUEM:
            continue
        aceita = desfecho is not None
        desde = desfecho.registrado_em if aceita else convocacao.criado_em
        chave = chave_da_inscricao(convocacao.inscricao_id)
        anterior = lidas.get(chave)
        # O aceite diz mais que a chamada em aberto; entre iguais, o mais recente.
        if anterior is None or (aceita, desde) >= anterior[:2]:
            lidas[chave] = (aceita, desde, convocacao.lista_id)
    if not lidas:
        return {}
    conteudo = effective_version(edital_id=edital.id, at=at).content
    rotulos = {
        str(lista or ""): rotulo
        for lista, rotulo in recortes_do_perfil(conteudo, perfil_id=perfil_id)
    }
    # O rótulo da tela diz também a linha do quadro, que numa frase é ruído.
    rotulos[""] = "Ampla concorrência"
    return {
        chave: NoutraLista(
            # A lista que uma Retificação tirou do Edital ainda tem quem foi aceito por ela.
            lista=rotulos.get(str(lista or ""), "que o Edital já não tem"),
            aceita=aceita,
            desde=desde,
        )
        for chave, (aceita, desde, lista) in lidas.items()
    }


def _da_lista(lista_id):
    # O `NULL` da ampla não compara igual a valor nenhum, e a linha dela sumiria do `exclude`.
    if lista_id is None:
        return Q(lista_id__isnull=True)
    return Q(lista_id=lista_id, lista_id__isnull=False)


def situacao(noutra):
    """A situação em poucas palavras, para ficar ao lado do nome na fila (UX-3800)."""
    if noutra.aceita:
        return f"com aceite pela lista {noutra.lista}"
    return f"com convocação em aberto pela lista {noutra.lista}"


def motivo_do_impedimento(nome, noutra):
    """Por que ela não pode ser chamada por esta lista."""
    quem = nome or "Esta pessoa"
    dia = f"{timezone.localtime(noutra.desde):%d/%m/%Y}"
    if noutra.aceita:
        return (
            f"{quem} já tem aceite pela lista {noutra.lista}, de {dia}, e cada pessoa ocupa uma "
            "vaga só no curso: não é possível convocar também por esta lista."
        )
    return (
        f"{quem} tem convocação em aberto pela lista {noutra.lista}, de {dia}, e ninguém é "
        "convocado por duas listas do curso ao mesmo tempo."
    )


def frase_da_chamada(nome, noutra):
    """O motivo, e o que quem conduz pode fazer (FR-12504)."""
    saida = (
        "Para chamar quem vem depois na fila, convoque à frente, com o fundamento."
        if noutra.aceita
        else "Registre antes o desfecho daquela convocação."
    )
    return f"{motivo_do_impedimento(nome, noutra)} {saida}"


def na_fila(pessoa, noutras):
    """A pessoa da fila com o que a impede ao lado do nome, ou com `None` (UX-3800)."""
    noutra = noutras.get(chave_da_inscricao(pessoa["id"]))
    if noutra is None:
        return {**pessoa, "noutra_lista": None}
    return {
        **pessoa,
        "noutra_lista": {
            "aceita": noutra.aceita,
            "situacao": situacao(noutra),
            "motivo": motivo_do_impedimento(pessoa["nome"], noutra),
        },
    }


def recusar_a_chamada(noutras, inscricao):
    """A convocação nova de quem outra lista já chamou (FR-12500). A correção não passa por aqui."""
    noutra = noutras.get(chave_da_inscricao(inscricao))
    if noutra is None:
        return
    pessoa = next(iter(selectors.identidades_de([inscricao]).values()), {})
    raise DomainError(
        nomes.CHAMADA_EM_OUTRO_RECORTE, frase_da_chamada(pessoa.get("nome"), noutra), 409
    )


def a_frente_de(noutras, anteriores):
    """A frase da precedência quando alguém à frente está impedido, ou `""` (FR-12508)."""
    impedidas = [i for i in anteriores if chave_da_inscricao(i) in noutras]
    if not impedidas:
        return ""
    pessoas = selectors.identidades_de(impedidas)
    ditas = "; ".join(
        f"{pessoas[i]['nome']}, {situacao(noutras[chave_da_inscricao(i)])}" for i in pessoas
    )
    return (
        f" À frente está quem não pode ser chamado por esta lista: {ditas}. Se não há mais ninguém "
        "a chamar antes, convoque esta pessoa à frente, com o fundamento."
    )


def do_aceite(convocacao, *, at=None):
    """A situação que impede o aceite desta convocação, ou `None` (FR-12510)."""
    lida = do_recorte(
        edital=convocacao.edital,
        perfil_id=convocacao.perfil_id,
        marco_id=convocacao.marco_id,
        lista_id=convocacao.lista_id,
        inscricao_id=convocacao.inscricao_id,
        at=at,
    ).get(chave_da_inscricao(convocacao.inscricao_id))
    return lida if lida is not None and lida.aceita else None


__all__ = [
    "NoutraLista",
    "a_frente_de",
    "do_aceite",
    "do_recorte",
    "frase_da_chamada",
    "motivo_do_impedimento",
    "na_fila",
    "recusar_a_chamada",
    "situacao",
]
