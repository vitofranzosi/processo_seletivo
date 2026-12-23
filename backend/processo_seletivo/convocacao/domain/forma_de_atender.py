"""Como se atende a uma chamada: o que o Edital declara, com o complemento da comissão (217, D-006).

**Uma leitura só.** Até a `217`, documento pedido na convocação queria dizer arquivo enviado pelo
portal, e o Edital que mandava entregar no balcão era contrariado por ele. Quem responde agora é a
versão que a chamada citou, e a página, o e-mail, a relação, a conferência, o aceite e o não
atendimento perguntam aqui (FR-12071).

**Nada se grava**: a versão é imutável e a chamada a cita, e uma coluna seria a segunda fonte do
mesmo fato.

**De qual versão** (FR-12037): a forma é a da **raiz** da chamada, como a lista de documentos; o
local e o período são os da convocação **vigente**, porque corrigir a convocação é o gesto que os
atualiza.

O resultado é uma `Orientacao`, a mesma da `214`: quem a mostra não sabe se o texto veio do Edital
ou da comissão, e por isso não tem redação própria.

Funções puras: o conteúdo, o prazo e os documentos chegam de quem chama.
"""

from dataclasses import dataclass, replace
from datetime import datetime

from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.convocacao.domain.orientacao import Orientacao
from processo_seletivo.publicacoes.domain import vocabulario_da_regra as vocabulario
from processo_seletivo.shared.api.problems import DomainError

ENTREGAR = "Entregar os documentos pessoalmente"
ENTREGAR_SE_FOR_O_CASO = "Entregar documentos pessoalmente, se for o seu caso"


@dataclass(frozen=True)
class Atendimento:
    #: A resposta do Perfil na versão da raiz, vazia no Edital que não declara.
    declarada: str = ""
    #: A que vale nesta chamada: quem é chamado a regularizar não herda *nada a fazer* (FR-12035).
    forma: str = ""
    #: O que a pessoa lê, ou `None`: só o que o portal pede, ou o que o Edital diz por escrito.
    orientacao: Orientacao | None = None
    #: O nome do Evento em que se atende, e o que veio dele.
    evento: str = ""
    local_do_edital: bool = False
    periodo_do_edital: bool = False
    #: A comissão registrou que esta pessoa entregou tudo no local.
    entregue: bool = False

    @property
    def a_dizer(self):
        """A orientação que ainda cabe dizer **a esta pessoa**: quem já entregou não volta lá."""
        return None if self.entregue else self.orientacao

    @property
    def recebe_arquivo(self):
        """O portal recebe os documentos desta chamada (FR-12051)."""
        return self.forma not in vocabulario.ATENDEM_FORA_DO_PORTAL

    @property
    def definido_no_edital(self):
        """A forma não se escolhe no ato: mudá-la é Retificação (FR-12030)."""
        return bool(self.forma) and self.forma != vocabulario.A_COMISSAO_DIZ

    @property
    def a_comissao_diz(self):
        return self.forma == vocabulario.A_COMISSAO_DIZ

    @property
    def admite_complemento(self):
        """Só o que se faz fora do portal tem horário, local e o que levar a acrescentar."""
        return self.forma in vocabulario.ATENDEM_FORA_DO_PORTAL

    @property
    def tipo(self):
        return self.orientacao.tipo if self.orientacao is not None else ""

    @property
    def presencial(self):
        return self.forma == vocabulario.ATENDE_PESSOALMENTE

    @property
    def nada_a_fazer(self):
        return self.tipo == da_orientacao.NADA_A_FAZER


SEM_DECLARACAO = Atendimento()


def do_perfil(conteudo, perfil_id):
    for perfil in (conteudo or {}).get("profiles") or []:
        if isinstance(perfil, dict) and str(perfil.get("id")) == str(perfil_id):
            return perfil
    return {}


def forma_declarada(conteudo, perfil_id):
    forma = do_perfil(conteudo, perfil_id).get("callAttendance") or ""
    return forma if forma in vocabulario.FORMAS_DE_ATENDER else ""


def titulo_presencial(documentos):
    """O título da entrega pessoal, pelo que falta levar (contrato das telas, seção 2).

    `documentos` são pares `(obrigatorio, condicional)`. Sem nenhum incondicional, quem não está no
    caso não precisa ir, e o título não pode mandá-lo.
    """
    documentos = list(documentos)
    if any(obrigatorio and not condicional for obrigatorio, condicional in documentos):
        return ENTREGAR
    return ENTREGAR_SE_FOR_O_CASO if documentos else da_orientacao.COMPARECER


def efetivo(
    *,
    da_raiz,
    vigente,
    perfil_id,
    regulariza=False,
    vencimento=None,
    orientacao=None,
    documentos=(),
):
    """O `Atendimento` de uma chamada. `da_raiz` e `vigente` são os conteúdos das duas versões."""
    declarada = forma_declarada(da_raiz, perfil_id)
    forma = declarada
    if forma == vocabulario.NADA_A_FAZER and regulariza:
        # Quem é chamado para regularizar tem o que fazer, e só a comissão sabe o quê.
        forma = vocabulario.A_COMISSAO_DIZ
    base = Atendimento(declarada=declarada, forma=forma, orientacao=orientacao)
    if forma in ("", vocabulario.A_COMISSAO_DIZ):
        return base
    if forma == vocabulario.ATENDE_PELO_GPS:
        return replace(base, orientacao=None)
    if forma == vocabulario.NADA_A_FAZER:
        return replace(base, orientacao=Orientacao(tipo=da_orientacao.NADA_A_FAZER, do_edital=True))
    perfil = {**do_perfil(vigente, perfil_id), "callAttendance": forma}
    evento = vocabulario.evento_do_atendimento(perfil, (vigente or {}).get("schedule")) or {}
    inicio = inicio_do_evento(evento, vencimento)
    dita = orientacao or Orientacao()
    presencial = forma == vocabulario.ATENDE_PESSOALMENTE
    return replace(
        base,
        evento=evento.get("description") or evento.get("type") or "",
        local_do_edital=bool(evento.get("location")),
        periodo_do_edital=inicio is not None,
        orientacao=Orientacao(
            tipo=da_orientacao.PRESENCIAL if presencial else da_orientacao.OUTRO_CANAL,
            o_que_fazer=(
                titulo_presencial(documentos)
                if presencial
                else dita.o_que_fazer or da_orientacao.POR_OUTRO_CANAL
            ),
            local=evento.get("location") or dita.local,
            inicio=inicio or dita.inicio,
            horario=dita.horario,
            o_que_levar=dita.o_que_levar,
            outras_instrucoes=dita.outras_instrucoes,
            do_edital=True,
        ),
    )


def inicio_do_evento(evento, vencimento):
    """O início do Evento, **só quando o prazo da convocação veio dele** (FR-12033).

    Os suplentes são chamados um mês depois: para eles o local continua certo, e o período estaria
    vencido. Quem diz se o prazo veio do Evento é a comparação do vencimento com o fim dele, e não
    um campo a mais.
    """
    inicio, fim = _instante(evento.get("startAt")), _instante(evento.get("endAt"))
    if inicio is None or fim is None or vencimento is None:
        return None
    if _minuto(fim) != _minuto(vencimento) or inicio >= vencimento:
        return None
    return inicio


def conferir(atendimento, orientacao, *, vencimento, pede_por_aqui, regulariza):
    """O que a comissão disse, pronto para gravar, ou `None`. Recusa antes de gravar.

    `atendimento` é o do Edital, sem o complemento: é ele que diz o que cabe à comissão.
    """
    dita = da_orientacao.limpa(orientacao) if orientacao is not None else None
    vazia = dita is None or not dita.tem_campo
    if not atendimento.forma:
        return da_orientacao.conferir(
            orientacao, vencimento=vencimento, pede_por_aqui=pede_por_aqui, regulariza=regulariza
        )
    if atendimento.a_comissao_diz:
        if dita is not None and dita.tipo == da_orientacao.NADA_A_FAZER or vazia:
            raise _a_comissao_nao_disse(atendimento)
        conferida = da_orientacao.conferir(
            orientacao, vencimento=vencimento, pede_por_aqui=pede_por_aqui, regulariza=regulariza
        )
        if not conferida.o_que_fazer:
            raise _a_comissao_nao_disse(atendimento)
        return conferida
    if dita is not None and dita.tipo not in ("", da_orientacao.DO_EDITAL):
        raise DomainError(
            da_orientacao.DEFINIDO_NO_EDITAL,
            "O Edital já define como a pessoa atende. Para mudar, retifique o Edital.",
            422,
            campo="orientacao_tipo",
        )
    if vazia:
        return None
    if not atendimento.admite_complemento:
        raise DomainError(
            da_orientacao.SEM_COMPLEMENTO,
            "Com a resposta do Edital, não há local, horário nem o que levar a acrescentar.",
            422,
            campo="orientacao_tipo",
        )
    dita = replace(
        dita,
        tipo=da_orientacao.DO_EDITAL,
        # **O que vem do Edital não se grava de novo** (FR-12031): a cópia envelheceria na primeira
        # Retificação, e a página diria os dois.
        o_que_fazer="" if atendimento.presencial else dita.o_que_fazer,
        local="" if atendimento.local_do_edital else dita.local,
        inicio=None if atendimento.periodo_do_edital else dita.inicio,
        do_edital=False,
    )
    return da_orientacao.conferir_os_campos(dita, vencimento=vencimento) if dita.tem_campo else None


def _a_comissao_nao_disse(atendimento):
    porque = (
        "O Edital não diz o que faz quem é chamado para regularizar."
        if atendimento.declarada == vocabulario.NADA_A_FAZER
        else "O Edital deixa para a comissão dizer, em cada convocação, o que a pessoa faz."
    )
    return DomainError(
        da_orientacao.A_COMISSAO_NAO_DISSE,
        f"{porque} Diga o que ela precisa fazer.",
        422,
        campo="orientacao_o_que_fazer",
    )


def _instante(valor):
    if not valor:
        return None
    if isinstance(valor, datetime):
        return valor
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None


def _minuto(instante):
    return instante.replace(second=0, microsecond=0)


__all__ = [
    "Atendimento",
    "ENTREGAR",
    "ENTREGAR_SE_FOR_O_CASO",
    "SEM_DECLARACAO",
    "conferir",
    "do_perfil",
    "efetivo",
    "forma_declarada",
    "inicio_do_evento",
    "titulo_presencial",
]
