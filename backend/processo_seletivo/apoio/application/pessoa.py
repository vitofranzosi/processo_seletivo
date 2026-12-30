"""A página de uma pessoa, reunida (236, FR-13820 a FR-13827; 247).

O "Em resumo" saiu com a `247`: a lista de inscrições diz o mesmo, com a etiqueta e o prazo no
título.
"""

from dataclasses import dataclass, replace

from django.utils import timezone

from processo_seletivo.apoio.application import (
    acesso,
    cartao,
    linha,
    mensagens,
    possibilidades,
    procura,
)
from processo_seletivo.apoio.domain import exposicao
from processo_seletivo.publicacoes.application.selectors import aquecer_a_versao_vigente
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
    #: Uma por inscrição, na ordem de quem atende (247).
    cartoes: list
    aviso: AvisoComPrazo | None
    #: O que não está em nenhuma inscrição e muda a resposta: a falha, e a mensagem que não saiu.
    ocorrencias: list
    #: As outras contas com o mesmo CPF: quem entrou com um segundo e-mail tem duas.
    outras_contas: list

    @property
    def principal(self):
        """O e-mail cadastrado: é com ele que quem atende confere quem fala."""
        return next((c.email_canonico for c in self.credenciais if c.principal), "")

    @property
    def codigos_enviados(self):
        return [m for m in self.mensagens if m.de_acesso]

    @property
    def outras_mensagens(self):
        return [m for m in self.mensagens if not m.de_acesso]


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
    # Já na memória da página: `possibilidades` leu as versões em lote.
    versoes = aquecer_a_versao_vigente({i.edital_id for i in inscricoes})
    aviso = _aviso(lido, situacoes, versoes)
    return Pessoa(
        conta=conta,
        credenciais=credenciais,
        inscricoes=inscricoes,
        acesso=lido,
        mensagens=recebidas,
        linha=linha.da_pessoa(ator, conta, enderecos, inscricoes, edital_id=edital_id, todos=todos),
        situacoes=situacoes,
        cartoes=cartao.ler(situacoes, versoes, agora=agora),
        aviso=aviso,
        ocorrencias=_ocorrencias(
            recebidas,
            linha.falha_mais_recente(ator, conta, enderecos),
            linha.nao_concluidas(ator, conta, enderecos),
            inscricoes,
        ),
        outras_contas=procura.outras_contas(ator, conta),
    )


def _aviso(lido, situacoes, versoes):
    if not lido.impedida:
        return None
    prazos = [(item.prazo, s.inscricao) for s in situacoes for item in s.prazos]
    if not prazos:
        return None
    # O telefone é o da inscrição cujo prazo vence antes.
    _, primeira = min(prazos, key=lambda par: par[0])
    # As frases nomeiam documento e etapa, e o da lista reservada diz qual é ela (FR-14923).
    a_fazer, _, recursos = _frases_por_peso([_sem_a_lista(s, versoes) for s in situacoes])
    return AvisoComPrazo((*a_fazer, *recursos), primeira.telefone)


def _sem_a_lista(situacao, versoes):
    versao = versoes.get(situacao.inscricao.edital_id)
    nomes = exposicao.nomes_reservados(versao.content) if versao is not None else {}
    return replace(
        situacao,
        itens=tuple(
            replace(item, frase=exposicao.sem_os_nomes(item.frase, nomes))
            for item in situacao.itens
        ),
    )


def _frases_por_peso(situacoes):
    """`(o que ela precisa fazer, em que pé está o que não tem prazo, o recurso)`, para o aviso.

    **A convocação nunca fica de fora** (FR-13820): cabiam só os dois prazos mais próximos, e dois
    recursos, que são opcionais, escondiam a chamada que ela ainda precisava atender.
    """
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


@dataclass(frozen=True)
class Ocorrencia:
    frase: str
    #: O sistema falhou: não foi erro da pessoa, e é o que se lê primeiro (FR-14942).
    falha: bool = False
    #: A inscrição foi enviada depois da falha: a boa notícia vem antes, e sem vermelho.
    resolvida: bool = False


def _ocorrencias(recebidas, falha, nao_concluidas, inscricoes):
    lidas = []
    if falha is not None:
        codigo = f" Código {falha.referencia}." if falha.referencia else ""
        resolvida = any(
            i.edital_id == falha.edital_id and i.submitted_at and i.submitted_at >= falha.quando
            for i in inscricoes
        )
        inicio = "A inscrição está enviada. Antes, o" if resolvida else "O"
        lidas.append(
            Ocorrencia(
                f"{inicio} sistema falhou quando a pessoa agiu: {_dita(falha)}. Não foi erro dela."
                f"{codigo}",
                falha=True,
                resolvida=resolvida,
            )
        )
    quantas, ultima = nao_concluidas
    # A única tentativa é a própria falha: dizê-la de novo pareceria outra.
    if quantas and not (quantas == 1 and falha is not None):
        inicio = (
            "Uma tentativa não se concluiu"
            if quantas == 1
            else f"{quantas} tentativas não se concluíram"
        )
        lidas.append(Ocorrencia(f"{inicio}. A mais recente: {_dita(ultima)}."))
    nao_saiu = [m for m in recebidas if m.tom == mensagens.RUIM]
    if nao_saiu:
        ultima = nao_saiu[0]
        quantas = (
            "Uma mensagem não saiu"
            if len(nao_saiu) == 1
            else f"{len(nao_saiu)} mensagens não saíram"
        )
        lidas.append(
            Ocorrencia(
                f"{quantas}. A mais recente: {ultima.nome.lower()}, em "
                f"{possibilidades.instante(ultima.quando)}."
            )
        )
    return lidas


def _dita(evento):
    onde = f" no Edital {evento.edital}" if evento.edital else ""
    titulo = evento.titulo[:1].lower() + evento.titulo[1:]
    return f"{titulo}{onde}, em {possibilidades.instante(evento.quando)}"
