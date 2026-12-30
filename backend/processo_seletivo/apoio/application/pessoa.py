"""A página de uma pessoa, reunida (236, FR-13820 a FR-13827)."""

from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.apoio.application import acesso, linha, mensagens, possibilidades, procura
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.shared.leitura_unica import leitura_unica


@dataclass(frozen=True)
class AvisoComPrazo:
    """Não consegue entrar, e corre um prazo: é o que se lê antes de tudo (FR-13822)."""

    frases: tuple
    telefone: str


@dataclass(frozen=True)
class Pessoa:
    conta: object
    credenciais: list
    inscricoes: list
    acesso: object
    mensagens: list
    linha: object
    situacoes: list
    aviso: AvisoComPrazo | None
    resumo: list
    #: As outras contas com o mesmo CPF: quem entrou com um segundo e-mail tem duas.
    outras_contas: list


def ler(ator, conta, *, edital_id=None, todos=False, agora=None):
    """A página inteira, com cada fato lido uma vez só (247, FR-14950)."""
    with leitura_unica():
        return _ler(ator, conta, edital_id=edital_id, todos=todos, agora=agora)


def _ler(ator, conta, *, edital_id, todos, agora):
    agora = agora or timezone.now()
    credenciais = procura.credenciais_de(conta)
    enderecos = [credencial.email_canonico for credencial in credenciais]
    inscricoes = list(
        procura.inscricoes_da_unidade(ator)
        .filter(identity_subject=conta.subject)
        .select_related("edital", "edital__processo")
        .order_by("-created_at")
    )
    lido = acesso.ler(credenciais, inscricoes)
    recebidas = mensagens.da_pessoa(conta, enderecos, inscricoes)
    situacoes = possibilidades.ler(inscricoes, agora=agora)
    aviso = _aviso(lido, situacoes)
    return Pessoa(
        conta=conta,
        credenciais=credenciais,
        inscricoes=inscricoes,
        acesso=lido,
        mensagens=recebidas,
        linha=linha.da_pessoa(ator, conta, enderecos, inscricoes, edital_id=edital_id, todos=todos),
        situacoes=situacoes,
        aviso=aviso,
        resumo=_resumo(
            lido,
            situacoes,
            recebidas,
            inscricoes,
            linha.nao_concluidas(ator, conta, enderecos),
        ),
        outras_contas=procura.outras_contas(ator, conta),
    )


def _aviso(lido, situacoes):
    if not lido.impedida:
        return None
    prazos = [(item.prazo, s.inscricao) for s in situacoes for item in s.prazos]
    if not prazos:
        return None
    # O telefone é o da inscrição cujo prazo vence antes.
    _, primeira = min(prazos, key=lambda par: par[0])
    a_fazer, _, recursos = _frases_por_peso(situacoes)
    return AvisoComPrazo((*a_fazer, *recursos), primeira.telefone)


def frases_da_situacao(situacoes, *, so_sem_prazo=False):
    """O que a pessoa tem a fazer, em que pé está cada convocação e, por último, o recurso.

    **A convocação nunca fica de fora** (FR-13820): cabiam só os dois prazos mais próximos, e dois
    recursos — que são opcionais — escondiam a chamada que ela ainda precisava atender.
    `so_sem_prazo` é o resumo de quem já teve os prazos ditos no aviso, antes de tudo.
    """
    a_fazer, em_que_pe, recursos = _frases_por_peso(situacoes)
    return em_que_pe if so_sem_prazo else [*a_fazer, *em_que_pe, *recursos]


def _frases_por_peso(situacoes):
    """`(o que ela precisa fazer, em que pé está o que não tem prazo, o recurso)`."""
    varias = len(situacoes) > 1

    def dita(situacao, frase):
        # Com mais de uma inscrição, o prazo sem o Edital não diz onde agir.
        edital = situacao.inscricao.edital
        return f"Edital {edital.number}/{edital.year}: {frase}" if varias else frase

    com_prazo = sorted(
        ((item.prazo, dita(s, item.frase), item.ato) for s in situacoes for item in s.prazos),
        key=lambda lido: lido[0],
    )
    a_fazer = [frase for _, frase, ato in com_prazo if ato != "recorrer"]
    recursos = [frase for _, frase, ato in com_prazo if ato == "recorrer"]
    if len(recursos) > 1:
        recursos = [
            f"Há prazo de recurso aberto em {len(recursos)} inscrições. O que vence antes, "
            f"{recursos[0]}"
        ]
    em_que_pe = []
    for s in situacoes:
        if s.efeito:
            em_que_pe.append(dita(s, f"{s.efeito}, por decisão da comissão."))
        em_que_pe += [
            dita(s, item.frase)
            for item in s.itens
            if item.ato in ("edital", "convocacao") and item not in s.prazos
        ]
    return a_fazer, em_que_pe, recursos


def _resumo(lido, situacoes, recebidas, inscricoes, nao_concluidas):
    """O que se conclui de cada parte, na ordem em que se responde a um e-mail."""
    frases = []
    if lido.ultima_entrada:
        frases.append(
            f"Entrou no portal pela última vez em {possibilidades.instante(lido.ultima_entrada)}."
        )
    else:
        frases.append("Não há registro de entrada recente no portal.")
    frases.append(_das_inscricoes(inscricoes))
    # Com impedimento, os prazos já vieram no aviso, antes de tudo.
    frases += frases_da_situacao(situacoes, so_sem_prazo=lido.impedida)
    quantas, ultima = nao_concluidas
    if quantas:
        inicio = (
            "Uma tentativa não se concluiu"
            if quantas == 1
            else f"{quantas} tentativas não se concluíram"
        )
        onde = f" no Edital {ultima.edital}" if ultima.edital else ""
        titulo = ultima.titulo[:1].lower() + ultima.titulo[1:]
        frases.append(
            f"{inicio}. A mais recente: {titulo}{onde}, em "
            f"{possibilidades.instante(ultima.quando)}."
        )
    nao_saiu = [m for m in recebidas if m.tom == mensagens.RUIM]
    if nao_saiu:
        ultima = nao_saiu[0]
        quantas = (
            "Uma mensagem não saiu"
            if len(nao_saiu) == 1
            else f"{len(nao_saiu)} mensagens não saíram"
        )
        frases.append(
            f"{quantas}. A mais recente: {ultima.nome.lower()}, em "
            f"{possibilidades.instante(ultima.quando)}."
        )
    return frases


def _das_inscricoes(inscricoes):
    if not inscricoes:
        return "Tem conta no portal, e não começou nenhuma inscrição."
    por_situacao = {
        Inscricao.Status.SUBMETIDA: ("enviada", "enviadas"),
        Inscricao.Status.RASCUNHO: ("começada e não enviada", "começadas e não enviadas"),
        Inscricao.Status.CANCELADA: ("cancelada", "canceladas"),
    }
    partes = []
    for situacao, (uma, varias) in por_situacao.items():
        if quantas := sum(1 for i in inscricoes if i.status == situacao):
            partes.append(f"{quantas} {uma if quantas == 1 else varias}")
    total = len(inscricoes)
    if total == 1:
        return f"Tem 1 inscrição nesta unidade, {partes[0].removeprefix('1 ')}."
    return f"Tem {total} inscrições nesta unidade: {', '.join(partes)}."
