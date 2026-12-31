"""Alguém da equipe: o que tem, o que depende dela e o que ela espera (236, FR-13840 a FR-13842).

**A derivação é a de "Minhas atividades"** (decisão 006): a mesma leitura, com o ator que o GPS
montaria para aquela pessoa nesta unidade. É a resposta de "não aparece nada para mim" sem entrar
como ela.
"""

from dataclasses import dataclass, field

from django.contrib.auth import get_user_model

from processo_seletivo.apoio.application import mensagens
from processo_seletivo.comissoes.application import selectors as comissoes
from processo_seletivo.publicacoes.models import VersaoConsolidada
from processo_seletivo.seguranca.application import acessos, suspensao
from processo_seletivo.seguranca.domain import Actor


@dataclass(frozen=True)
class Base:
    """O que dá acesso à pessoa, onde e desde quando."""

    nome: str
    onde: str
    desde: object = None
    por: str = ""
    #: O que há de trabalho nela: "nenhuma inscrição distribuída" explica a tela vazia.
    carga: str = ""


@dataclass(frozen=True)
class PessoaDaEquipe:
    subject: str
    nome: str
    email: str
    ultima_entrada: object
    suspensa_desde: object
    bases: list = field(default_factory=list)
    requerem: list = field(default_factory=list)
    #: O que só se faz se for preciso: "Minhas atividades" mostra, e não conta como obrigação.
    se_preciso: list = field(default_factory=list)
    impedidas: list = field(default_factory=list)
    aguardam: list = field(default_factory=list)
    com_outros: list = field(default_factory=list)
    #: Há trabalho em Edital que quem consulta não pode ler, e ele não se nomeia (FR-13842).
    ha_nao_publicado: bool = False
    #: Editais cuja leitura falhou agora: sem eles, "nada" seria falso (FR-6874 da `160`).
    nao_lidos: list = field(default_factory=list)
    mensagens: list = field(default_factory=list)


def ler(ator, subject):
    """A `PessoaDaEquipe`, ou `None` quando ela não tem acesso nem comissão nesta unidade."""
    pessoa = get_user_model().objects.filter(username=subject).first()
    escopo = ator.institution_scope
    vinculos = (
        list(
            acessos.em_vigor()
            .filter(pessoa=pessoa, escopo=escopo)
            .select_related("processo")
            .order_by("concedido_em", "id")
        )
        if pessoa
        else []
    )
    # Com o seletor da demonstração não há vínculo, e os papéis de outra pessoa não se sabem: a
    # página mostra o que vem da comissão e da alocação.
    dela = Actor(
        subject,
        escopo,
        acessos.permissoes_dos_papeis(v.papel for v in vinculos if not v.processo_id),
        nos_processos=(
            acessos.acesso_da_pessoa(pessoa).permissoes_por_processo(escopo) if pessoa else {}
        ),
    )
    membros = comissoes.comissoes_da_pessoa(dela)
    if not vinculos and not membros:
        return None
    alocacoes = comissoes.minhas_etapas(dela)
    filtro = _Filtro(ator)
    aberta = suspensao.suspensao_aberta(pessoa.pk) if pessoa else None
    atividades = _atividades(dela, membros, alocacoes)
    return PessoaDaEquipe(
        subject=subject,
        nome=acessos.nome_legivel(pessoa) if pessoa else _rotulo(membros, subject),
        email=pessoa.email if pessoa else "",
        ultima_entrada=pessoa.last_login if pessoa else None,
        suspensa_desde=aberta.suspensa_em if aberta else None,
        bases=_bases(vinculos, membros, alocacoes, subject, escopo, filtro),
        # Suspensa, nada depende dela: o acesso inteiro está parado.
        requerem=[] if aberta else filtro.grupos(atividades.requerem),
        se_preciso=[] if aberta else filtro.grupos(atividades.se_preciso),
        impedidas=filtro.grupos(atividades.impedidas),
        aguardam=filtro.grupos(atividades.aguardando_prazo),
        com_outros=filtro.grupos(atividades.com_outros),
        nao_lidos=[
            f"Edital {edital.number}/{edital.year}"
            for edital in atividades.nao_lidos
            if filtro.edital(edital.id)
        ],
        ha_nao_publicado=filtro.escondeu,
        mensagens=mensagens.da_equipe(ator, subject),
    )


def _rotulo(membros, subject):
    return next((m.display_label for m in membros if m.display_label), subject)


def _atividades(dela, membros, alocacoes):
    from processo_seletivo.avaliacoes.application.selectors import carga_nas_etapas
    from processo_seletivo.interface import atividades
    from processo_seletivo.publicacoes.application.selectors import versao_vigente_da_requisicao

    carga = carga_nas_etapas(ator=dela, atribuicoes=alocacoes)
    for item in alocacoes:
        item["carga"] = carga.get((item["edital"].id, str(item["etapa_id"])))
    with versao_vigente_da_requisicao():
        return atividades.ler(dela, vinculos=membros, atribuicoes=alocacoes, carga=carga)


class _Filtro:
    """O que se pode nomear a quem consulta: tudo, ou só o que já foi publicado (112)."""

    def __init__(self, ator):
        self.le_tudo = ator.can("rascunho:ler")
        self.escondeu = False
        self._editais = {}
        self._processos = {}

    def edital(self, edital_id):
        if self.le_tudo:
            return True
        if edital_id not in self._editais:
            self._editais[edital_id] = VersaoConsolidada.objects.filter(edital=edital_id).exists()
        return self._editais[edital_id] or self._esconder()

    def processo(self, processo_id):
        if self.le_tudo:
            return True
        if processo_id not in self._processos:
            self._processos[processo_id] = VersaoConsolidada.objects.filter(
                edital__processo=processo_id
            ).exists()
        return self._processos[processo_id] or self._esconder()

    def _esconder(self):
        self.escondeu = True
        return False

    def grupos(self, grupos):
        """`[{ato, onde, razao, quem, data}]`, um por ato, só com os lugares que se podem dizer."""
        lidos = []
        for grupo in grupos:
            lugares = [linha.contexto for linha in grupo.linhas if self._le(linha.edital)]
            if lugares:
                item = grupo.providencia
                lidos.append(
                    {
                        "ato": grupo.ato,
                        "onde": ", ".join(dict.fromkeys(lugares)),
                        "razao": item.razao,
                        "quem": item.texto_de_quem_resolve,
                        "com": item.texto_do_papel,
                        "data": grupo.data.ate if grupo.data else None,
                    }
                )
        return lidos

    def _le(self, lugar):
        if hasattr(lugar, "rotulo_na_atividade"):
            return self.processo(lugar.processo.pk)
        return self.edital(lugar.id)


def _carga(carga):
    if not carga or not carga["total"]:
        return "nenhuma inscrição distribuída a ela"
    return f"{carga['pendentes']} a avaliar, de {carga['total']} distribuídas a ela"


def _bases(vinculos, membros, alocacoes, subject, escopo, filtro):
    from processo_seletivo.comissoes.models import AlocacaoAConferencia
    from processo_seletivo.formalizacao.models import DesignacaoParaFormalizacao

    catalogo = acessos.catalogo()
    bases = [
        Base(
            f"Papel: {catalogo.get(v.papel, (v.papel,))[0]}",
            f"Processo {v.processo.institutional_code}" if v.processo else "Toda a unidade",
            v.concedido_em,
            v.concedido_por,
        )
        for v in vinculos
        if v.processo is None or filtro.processo(v.processo_id)
    ]
    bases += [
        Base(
            f"Comissão: {m.get_funcao_display().lower()}",
            f"Processo {m.processo.institutional_code}",
            m.criado_em,
            m.criado_por,
        )
        for m in membros
        if filtro.processo(m.processo_id)
    ]
    bases += [
        Base(
            f"Alocação à Etapa: {item['nome']}",
            f"Edital {item['edital'].number}/{item['edital'].year}",
            item["alocacao"].criado_em,
            item["alocacao"].criado_por,
            _carga(item["carga"]),
        )
        for item in alocacoes
        if filtro.edital(item["edital"].id)
    ]
    for alocacao in AlocacaoAConferencia.objects.filter(
        ativo=True,
        membro__ativo=True,
        membro__identity_subject=subject,
        edital__institution_scope=escopo,
    ).select_related("edital"):
        if filtro.edital(alocacao.edital_id):
            bases.append(
                Base(
                    "Conferência dos documentos da convocação",
                    f"Edital {alocacao.edital.number}/{alocacao.edital.year}",
                    alocacao.criado_em,
                    alocacao.criado_por,
                )
            )
    for designacao in DesignacaoParaFormalizacao.objects.filter(
        pessoa=subject, edital__institution_scope=escopo, revogacao__isnull=True
    ).select_related("edital"):
        if filtro.edital(designacao.edital_id):
            bases.append(
                Base(
                    "Designação para a formalização",
                    f"Edital {designacao.edital.number}/{designacao.edital.year}",
                    designacao.designado_em,
                    designacao.designado_por,
                )
            )
    return bases


__all__ = ["Base", "PessoaDaEquipe", "ler"]
