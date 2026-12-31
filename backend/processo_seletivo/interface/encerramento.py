"""O que a confirmação de encerrar e de cancelar diz antes do ato (113, FR-3534 a FR-3542).

**Só redige; não decide.** O que impede encerrar é a regra de `pendencias_do_edital`, a mesma que o
comando aplica sob as travas — aqui ela é lida antes, para que a tela não ofereça "Confirmar" a um
ato que vai ser recusado (`recusa_certa`). O que só se adverte vem de dois lugares: as situações que
a `113` acrescentou, da mesma regra, e as providências do relatório da `099`, **do próprio
relatório** — o que a confirmação adverte é o que o relatório dirá depois (FR-3535).

**Contagens, nunca pessoas** (FR-3540). Recurso e convocação são fato não público; a tela diz
quantos, e o caminho leva à tela dona, que decide com a permissão dela quem vê quem. As
providências da `099` são somadas no Edital inteiro, e não por Perfil, que é como o relatório
protege o Perfil pequeno.

**O caminho só a quem a tela de destino aceita** (FR-3538, a regra da `104`). A quem ela recusaria,
a frase diz a quem pedir — inteira aqui, e na forma canônica da `033` ("a quem", "à"), porque a
varredura de `test_gramatica_das_portas.py` lê o texto e não enxergaria o destinatário numa variável
do template.
"""

import hashlib
import json
from dataclasses import dataclass, replace

from django.db.models import Exists, OuterRef
from django.urls import reverse

from processo_seletivo.comissoes.domain.autorizacao import pode_gerir_comissao
from processo_seletivo.interface import em_aberto
from processo_seletivo.processos.application import pendencias_do_edital as p
from processo_seletivo.processos.models import Edital


@dataclass(frozen=True)
class Item:
    mensagem: str
    url: str = ""
    rotulo: str = ""
    a_quem_pedir: str = ""
    #: O tipo da situação ou da providência. A confirmação do Edital não o lê; o "Encerrar Processo"
    #: (`130`) precisa dele para saber se há convocado no prazo (UX-276).
    tipo: str = ""


@dataclass(frozen=True)
class Confirmacao:
    """Os blocos da confirmação. Vazio quando o Edital não tem situação a dizer."""

    impedimentos: tuple = ()
    advertencias: tuple = ()
    #: "Continuam depois do encerramento" ou "Serão atingidos pelo cancelamento".
    titulo_das_advertencias: str = ""
    #: Só no encerrar sem situação nenhuma: a frase da FR-3541.
    nada_impede: bool = False
    #: O que o Centro do Edital mostra em aberto (`em_aberto.ProvidenciaAberta`), só no encerrar.
    #: Não decide nada — o que impede continua sendo a regra da `113` —: sem a lista, a tela dizia
    #: "Nenhuma pendência" ao Gestor a quem o Centro dizia "2 ações são suas" (auditoria de
    #: 17/12/2026).
    providencias: tuple = ()


TITULOS = {
    "encerrar": "Continuam depois do encerramento",
    "cancelar": "Serão atingidos pelo cancelamento",
}


def da_confirmacao(edital, ator, *, acao, agora):
    """A `Confirmacao` de `encerrar` ou `cancelar` deste Edital, para este ator."""
    # Antes da publicação não há conteúdo vigente, inscrição, resultado nem Retificação: nenhuma
    # situação desta feature existe, e o cancelamento segue como sempre foi.
    if edital.status != Edital.Status.PUBLICADO or acao not in TITULOS:
        return Confirmacao()
    situacoes = p.situacoes(edital, agora=agora, ato=acao, com_advertencias=True)
    impedimentos = tuple(
        _item(situacao, edital, ator, acao)
        for situacao in situacoes
        if situacao.especie == p.IMPEDIMENTO
    )
    advertencias = [
        _item(situacao, edital, ator, acao)
        for situacao in situacoes
        if situacao.especie == p.ADVERTENCIA
    ]
    advertencias.extend(_providencias_da_099(edital, agora, ator))
    providencias = em_aberto.do_edital(edital, ator, agora=agora) if acao == "encerrar" else ()
    return Confirmacao(
        impedimentos=impedimentos,
        advertencias=tuple(advertencias),
        titulo_das_advertencias=TITULOS[acao],
        nada_impede=(
            acao == "encerrar" and not impedimentos and not advertencias and not providencias
        ),
        providencias=providencias,
    )


def _item(situacao, edital, ator, acao):
    return replace(_item_sem_tipo(situacao, edital, ator, acao), tipo=situacao.tipo)


def _item_sem_tipo(situacao, edital, ator, acao):
    mensagem = p.frase(situacao, acao) + "."
    if acao == "cancelar":
        # No cancelamento o item diz o efeito; o caminho para resolver antes seria contraditório.
        return Item(mensagem)
    tipo = situacao.tipo
    if tipo in (p.PERIODO_EM_CURSO, p.PERIODO_SEM_TERMINO):
        from processo_seletivo.interface.acoes import pode_retificar

        if pode_retificar(edital, ator):
            return Item(mensagem, reverse("interface:retificar", args=[edital.id]), "Retificar")
        if tipo == p.PERIODO_EM_CURSO:
            return Item(mensagem, a_quem_pedir="Peça a quem elabora Retificações.")
        return Item(mensagem)
    if tipo == p.PERIODO_SUSPENSO:
        from processo_seletivo.inscricoes.application import suspensao_atos

        if suspensao_atos.habilitado() and suspensao_atos.pode_suspender(ator, edital):
            return Item(
                mensagem,
                reverse("interface:retomar-inscricoes", args=[edital.id]),
                "Retomar as inscrições",
            )
        return Item(mensagem, a_quem_pedir="Peça ao Gestor do Edital.")
    if tipo == p.PERIODO_POR_ABRIR:
        if ator.can("edital:cancelar"):
            return Item(
                mensagem, reverse("interface:ato", args=[edital.id, "cancelar"]), "Cancelar"
            )
        return Item(mensagem, a_quem_pedir="Peça a quem pode cancelar o Edital.")
    if tipo == p.RECURSO_AGUARDANDO:
        from processo_seletivo.recursos.application import admitir

        if ator.can(admitir.PERMISSAO):
            return Item(
                mensagem, reverse("interface:recursos", args=[edital.id]), "Ir aos recursos"
            )
        return Item(mensagem, a_quem_pedir="Peça a quem julga recursos.")
    if situacao.marco_id and tipo in (
        p.REAVALIACAO_PENDENTE,
        p.PROVIDENCIA_PENDENTE,
        p.CORRECAO_POR_PUBLICAR,
        p.RESULTADO_POR_DIVULGAR,
    ):
        if pode_gerir_comissao(ator, edital.processo) is not None:
            return Item(
                mensagem,
                reverse("interface:marco", args=[edital.id, situacao.marco_id]),
                "Conduzir o marco",
            )
        return Item(mensagem, a_quem_pedir="Peça à presidência da comissão.")
    if tipo in (p.RETIFICACAO_HOMOLOGADA, p.RETIFICACAO_EM_CURSO):
        # O detalhe da Retificação é aberto a todo ator do escopo (103): o caminho vale para todos.
        return Item(
            mensagem,
            reverse("interface:retificacao-detalhe", args=[situacao.retificacao_id]),
            "Abrir a Retificação",
        )
    return Item(mensagem)


# As providências da `099` que a confirmação repete. Recurso, reavaliação e providência de recurso
# ficam de fora: já são impedimentos, ditos pela regra da `113`, e apareceriam duas vezes.
DA_099 = (
    p.CONVOCACAO_SEM_COMUNICACAO,
    p.CONVOCACAO_AGUARDANDO,
    p.CONVOCACAO_VENCIDA,
    p.RENUNCIA_SEM_REGISTRO,
    p.RESULTADO_NAO_DIVULGADO,
    p.DEFINITIVO_NAO_PUBLICADO,
    p.APURACAO_DESATUALIZADA,
    p.APURACAO_AGUARDA_CPF,
    # A passagem ao setor (153, FR-6124): advertência no Edital e no Processo, pela mesma regra.
    p.APTAS_SEM_DISPONIBILIZACAO,
)


def _providencias_da_099(edital, agora, ator=None):
    """As providências do relatório, somadas no Edital, com a frase do relatório (FR-3535)."""
    from processo_seletivo.interface.relatorio_do_edital import (
        Pendencia,
        fatos_do_edital,
        texto_da_pendencia,
    )

    pendencias = [
        pendencia
        for pendencia in fatos_do_edital(edital, agora=agora).pendencias
        if pendencia.tipo in DA_099
    ]
    somadas = []
    # A convocação sem comunicação enviada é espécie própria (126, FR-4029): somada a "aguardando
    # resposta", a única lista do que falta no Edital dizia o contrário do domínio.
    da_convocacao = (
        p.CONVOCACAO_SEM_COMUNICACAO,
        p.CONVOCACAO_AGUARDANDO,
        p.CONVOCACAO_VENCIDA,
        p.RENUNCIA_SEM_REGISTRO,
    )
    for tipo in da_convocacao:
        do_tipo = [pendencia for pendencia in pendencias if pendencia.tipo == tipo]
        if do_tipo:
            prazos = [pendencia.ate for pendencia in do_tipo if pendencia.ate]
            somadas.append(
                Pendencia(
                    tipo,
                    None,
                    sum(pendencia.quantidade for pendencia in do_tipo),
                    ate=max(prazos) if prazos else None,
                )
            )
    vistos = set()
    for pendencia in pendencias:
        if pendencia.tipo in da_convocacao:
            continue
        # Por marco, e não por Perfil: o nome do marco é público, e o Perfil pequeno não aparece.
        chave = (pendencia.tipo, pendencia.marco)
        if chave not in vistos:
            vistos.add(chave)
            somadas.append(pendencia)
    return [
        _item_da_passagem(pendencia, edital, ator)
        if pendencia.tipo == p.APTAS_SEM_DISPONIBILIZACAO
        else Item(
            _frase_da_099(texto_da_pendencia(pendencia)) + _consequencia_da_renuncia(pendencia),
            tipo=pendencia.tipo,
        )
        for pendencia in somadas
    ]


def _consequencia_da_renuncia(pendencia):
    """O que o encerramento do Processo faz com a renúncia que ninguém registrou (208, FR-11254).

    **Avisa, e não impede** (decisão do usuário de 22/12/2026): a pessoa já fez a parte dela, e a
    situação "sem registro" fica dita no portal e na gestão.
    """
    if pendencia.tipo != p.RENUNCIA_SEM_REGISTRO:
        return ""
    if pendencia.quantidade == 1:
        return (
            " Depois de encerrar o Processo, não será possível registrá-la, e a vaga continuará "
            "contada como ocupada."
        )
    return (
        " Depois de encerrar o Processo, não será possível registrá-las, e as vagas continuarão "
        "contadas como ocupadas."
    )


#: O caminho de cada causa da passagem ao setor, e a quem pedir (153, FR-6126, FR-3538 da `113`).
_A_QUEM_PEDIR_NA_PASSAGEM = {
    "sem_definicao": "Peça a quem conduz a seleção.",
    "sem_quem_receba": "Peça à presidência ou a quem administra os acessos da unidade.",
    "a_exportar": "Peça ao setor da formalização.",
}


def _item_da_passagem(pendencia, edital, ator):
    """A frase do relatório, com o caminho da causa (FR-6124 a FR-6126).

    **A frase é a do relatório, sem acréscimo** (FR-4351 da `130`): que a exportação continua já é
    o que o título do bloco diz, "Continuam depois do encerramento".

    **O caminho é o da primeira causa**, que é a que prende as demais (D-004 da `153`): sem
    definição, não adianta designar. Vai só a quem a tela de destino aceita; aos demais, a frase diz
    a quem pedir.
    """
    from processo_seletivo.formalizacao.domain import nomes as nomes_da_formalizacao
    from processo_seletivo.formalizacao.domain.autorizacao import designacoes_vigentes
    from processo_seletivo.interface.relatorio_do_edital import texto_da_pendencia

    mensagem = _frase_da_099(texto_da_pendencia(pendencia))
    causa = pendencia.detalhe[0][0] if pendencia.detalhe else ""
    if ator is None or not causa:
        return Item(mensagem, tipo=pendencia.tipo)
    if causa == "sem_definicao":
        pode = pode_gerir_comissao(ator, edital.processo) is not None
        url = reverse("interface:formalizacao-definicao", args=[edital.id])
        rotulo = "Definir os documentos"
    elif causa == "sem_quem_receba":
        # A presidência também designa, desde a revisão de 12/11 da `117` (FR-6708).
        from processo_seletivo.interface.andamento import _onde_designar

        pode, url = _onde_designar(ator, edital)
        rotulo = "Designar quem recebe"
    else:
        pode = (
            ator.can(nomes_da_formalizacao.CAPACIDADE)
            and designacoes_vigentes(pessoa=ator.subject, edital=edital).exists()
        )
        url = reverse("interface:formalizacao-edital", args=[edital.id])
        rotulo = "Exportar"
    if pode:
        return Item(mensagem, url, rotulo, tipo=pendencia.tipo)
    return Item(mensagem, a_quem_pedir=_A_QUEM_PEDIR_NA_PASSAGEM[causa], tipo=pendencia.tipo)


def _frase_da_099(texto):
    return texto[:1].upper() + texto[1:] + "."


# --- O "Encerrar Processo" (130) ----------------------------------------------------------------
#
# **A mesma regra e a mesma frase do Edital, Edital a Edital** (FR-4351). O encerramento do
# Processo corta o que ainda corre nos Editais finais dele — o convocado no prazo é o caso que
# motivou a feature —, e a tela diz isso antes do ato. Desde a `256`, o que se deve a quem recorreu
# impede, porque depois do fim não há como cumprir; o resto continua sendo dito, e não impede.

#: Os tipos da `113` e da `256` que dizem algo verdadeiro num Edital já final. No encerrado,
#: impedem; no cancelado, são advertência (256, FR-16004).
TIPOS_NO_PROCESSO = p.TIPOS_NO_PROCESSO

#: Os que não: o Edital final já não recebe inscrição, e desde o A-09 recusa os atos da
#: Retificação — a frase da homologada mandaria "publique-a ou devolva-a" (D-002 da `130`). O
#: rascunho só existe no cancelar. Um tipo novo em `pendencias_do_edital` reprova o guardião até
#: cair num dos três conjuntos.
TIPOS_FORA_DO_PROCESSO = frozenset(
    {
        p.PERIODO_EM_CURSO,
        p.PERIODO_POR_ABRIR,
        p.PERIODO_SUSPENSO,
        p.PERIODO_SEM_TERMINO,
        p.RETIFICACAO_HOMOLOGADA,
        p.RETIFICACAO_EM_CURSO,
        p.RASCUNHOS_NAO_ENVIAVEIS,
    }
)


@dataclass(frozen=True)
class GrupoDoEdital:
    edital: object
    itens: tuple


@dataclass(frozen=True)
class AdvertenciaDoProcesso:
    """O que a confirmação do Processo diz, e o resumo que o envio devolve (FR-4365)."""

    grupos: tuple = ()
    #: Os que impedem, por Edital encerrado (256). Fora do resumo: com eles o Confirmar some.
    impedimentos: tuple = ()
    convocado_no_prazo: bool = False
    resumo: str = ""

    @property
    def vazia(self):
        return not self.grupos and not self.impedimentos

    @classmethod
    def de(cls, grupos, impedimentos=()):
        grupos = tuple(grupos)
        return cls(
            grupos=grupos,
            impedimentos=tuple(impedimentos),
            convocado_no_prazo=any(
                item.tipo == p.CONVOCACAO_AGUARDANDO for grupo in grupos for item in grupo.itens
            ),
            resumo=resumo_de(grupos),
        )


def resumo_de(grupos):
    """O hash do que o gestor leu: o Edital e as frases, na ordem (R-5 da `130`).

    **As frases, e não os fatos**: a frase já leva a contagem, a data e o marco, que é o que precisa
    ser igual. O caminho fica fora, porque depende de quem lê. Sem assinatura: o resumo não autoriza
    nada — quem o forjasse só pularia uma renovação que confirmar duas vezes já pula.

    **As frases de cada Edital entram ordenadas**: a regra da `113` percorre os recortes de
    resultado sem `order_by`, e a ordem dos prazos de recurso entre marcos é a do banco. Na tela
    isso é só exibição; aqui seria um 409 sem nada ter mudado. Os Editais, de ordem estável, entram
    nela.
    """
    lido = [
        [str(grupo.edital.id), sorted(item.mensagem for item in grupo.itens)] for grupo in grupos
    ]
    texto = json.dumps(lido, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _validade_vigente(edital, agora):
    """A validade que ainda permitiria convocar, e que o encerramento corta (187, FR-8944).

    Com a validade estruturada, a advertência da `130` deixa de dizer só que o GPS não sabe: ela diz
    a data, e o que se perde. Expirada ou não estruturada, nada a dizer aqui.
    """
    from processo_seletivo.divulgacao.application import validade
    from processo_seletivo.divulgacao.domain import validade as conta

    regra = validade.regra_vigente(edital, agora)
    if regra is None:
        return []
    situacao = validade.situacao_pelo_conteudo(edital, {"validity": regra}, agora).situacao
    url = reverse("interface:validade-do-processo-seletivo", args=[edital.id])
    if situacao.condicao == conta.VIGENTE:
        return [
            Item(
                f"A validade do processo seletivo vai até {situacao.termino:%d/%m/%Y}. Encerrar o "
                "Processo impede as convocações que ela ainda permitiria.",
                url,
                "Ver a validade",
                tipo="validade_vigente",
            )
        ]
    if situacao.condicao == conta.INICIO_PENDENTE:
        return [
            Item(
                "O resultado definitivo foi publicado e o início da validade não foi registrado: o "
                "GPS não sabe até quando a reserva vale. Encerrar o Processo impede as convocações "
                "que ela ainda permitiria.",
                url,
                "Registrar início da validade",
                tipo="validade_inicio_pendente",
            )
        ]
    return []


def do_processo(processo, ator, *, agora):
    """O que está em aberto em cada Edital final publicado: o que impede, e o que só se adverte.

    Supõe `leitura_consistente` aberta por quem chama, como `fatos_do_edital`: os Editais são lidos
    no mesmo instante (FR-4361). O Edital nunca publicado não tem conteúdo vigente, e fica de fora;
    o final sem nada em aberto também (FR-4358). A ordem é a em que a recusa nomeia os pendentes.
    """
    from processo_seletivo.processos.domain.finalizacao import EDITAL_FINAL
    from processo_seletivo.publicacoes.models import Publicacao

    editais = (
        processo.editais.filter(status__in=EDITAL_FINAL)
        .filter(Exists(Publicacao.objects.filter(edital=OuterRef("pk"))))
        .order_by("year", "number", "id")
    )
    grupos, impedimentos = [], []
    for edital in editais:
        itens = [
            _item(situacao, edital, ator, "encerrar")
            for situacao in p.situacoes(edital, agora=agora, ato="encerrar", com_advertencias=True)
            if situacao.tipo in TIPOS_NO_PROCESSO
        ]
        if edital.status == Edital.Status.ENCERRADO:
            if itens:
                impedimentos.append(GrupoDoEdital(edital, tuple(itens)))
            itens = []
        itens.extend(_providencias_da_099(edital, agora, ator))
        itens.extend(_validade_vigente(edital, agora))
        if itens:
            grupos.append(GrupoDoEdital(edital, tuple(itens)))
    return AdvertenciaDoProcesso.de(grupos, impedimentos)
