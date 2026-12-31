"""A história: o que a pessoa fez e tentou, e o que a instituição fez (236, FR-13826; 247).

Quatro fontes: a trilha, lida **por ator** (decisão 007), porque todo ato do candidato leva o
identificador dele; as tentativas não concluídas; os pedidos de código, cujo uso é o registro da
entrada; e os atos da instituição que a pessoa já vê no portal (`historia.py`).

**Entrar no portal não é história da inscrição** (FR-14941): os códigos e as entradas ficam à parte,
e o mesmo fato repetido em seguida vira uma linha. Nove pedidos escondiam a falha do sistema.
"""

from dataclasses import dataclass, replace

from django.db.models import Q
from django.utils import timezone

from processo_seletivo.apoio.application import historia
from processo_seletivo.apoio.domain import exposicao, frases, nomes
from processo_seletivo.apoio.models import TentativaNaoConcluida
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.identidade.models import TETO_DE_TENTATIVAS, DesafioDeAcesso
from processo_seletivo.processos.models import Edital
from processo_seletivo.shared.arquivos import tamanho_legivel

RECENTES = 20
TETO = 500

FEZ, RECUSADO, ESPERA, INFORMA = "segue", "recusa", "espera", "informa"

_PEDIDO = {
    DesafioDeAcesso.Finalidade.ENTRAR: ("Pediu o código de acesso", "Entrou no portal"),
    DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL: (
        "Pediu o código para acrescentar um e-mail",
        "Provou o e-mail novo",
    ),
    DesafioDeAcesso.Finalidade.RETOMAR: (
        "Pediu o código para retomar a conta anterior",
        "Confirmou com o código",
    ),
    DesafioDeAcesso.Finalidade.CANCELAR_INSCRICAO: (
        "Pediu o código para cancelar a inscrição",
        "Confirmou com o código",
    ),
    DesafioDeAcesso.Finalidade.RENUNCIAR_A_VAGA: (
        "Pediu o código para renunciar à vaga",
        "Confirmou com o código",
    ),
}
ACEITO = "Saiu do GPS"
_ENVIO = {
    DesafioDeAcesso.Envio.ACEITO: (ACEITO, FEZ),
    DesafioDeAcesso.Envio.NAO_ENVIADO: ("Não saiu", RECUSADO),
    DesafioDeAcesso.Envio.DESCONHECIDO: ("Não se sabe se saiu", ESPERA),
}
_TENTOU = {
    nomes.PEDIR_CODIGO: "Pediu o código, e ele não foi enviado",
    nomes.ABRIR_INSCRICAO: "Tentou começar a inscrição",
    nomes.ENVIAR_INSCRICAO: "Tentou enviar a inscrição",
    nomes.ANEXAR_DOCUMENTO: "Tentou anexar um documento",
    nomes.REMOVER_DOCUMENTO: "Tentou remover um documento",
    nomes.CANCELAR_INSCRICAO: "Tentou cancelar a inscrição",
    nomes.RECORRER: "Tentou recorrer",
    nomes.ENVIAR_REQUERIMENTO: "Tentou enviar o Requerimento de Matrícula",
    nomes.APRESENTAR_DOCUMENTO: "Tentou enviar um documento da convocação",
    nomes.RENUNCIAR: "Tentou renunciar à vaga",
    nomes.PAGINA: "Abriu uma página que falhou",
}


@dataclass(frozen=True)
class Evento:
    quando: object
    titulo: str
    selo: str
    tom: str
    detalhe: str = ""
    edital: str = ""
    edital_id: object = None
    referencia: str = ""
    #: Quem agiu, em palavras: "A pessoa", "Instituição" ou "Não concluiu".
    quem: str = "A pessoa"
    #: Código e entrada no portal: ficam recolhidos, fora da história.
    de_acesso: bool = False
    #: Quantas vezes seguidas o mesmo fato aconteceu, e a primeira delas.
    vezes: int = 1
    desde: object = None


@dataclass(frozen=True)
class Linha:
    eventos: list
    ha_mais: bool
    #: As entradas no portal e os pedidos de código, com as repetições juntas.
    acessos: tuple = ()
    quantos_acessos: int = 0


def da_pessoa(ator, conta, enderecos, inscricoes, *, edital_id=None, todos=False):
    """Os mais recentes primeiro; `edital_id` deixa só os daquele Edital."""
    quantos = TETO if todos else RECENTES
    editais = {i.edital_id: i.edital for i in inscricoes}
    requisitos = _nomes_dos_requisitos(inscricoes)
    da_historia = [i for i in inscricoes if edital_id is None or str(i.edital_id) == str(edital_id)]
    eventos = [
        *_da_trilha(ator, conta, inscricoes, editais, requisitos, edital_id, quantos),
        *_das_tentativas(ator, conta, enderecos, requisitos, edital_id, quantos),
        *historia.da_instituicao(da_historia, _conteudos(inscricoes), _da_instituicao),
    ]
    if edital_id is None:
        eventos += _dos_pedidos(enderecos, quantos, [i.pk for i in inscricoes])
    eventos.sort(key=lambda evento: evento.quando, reverse=True)
    # Quem pede "todos" quer cada registro, com o seu instante.
    juntar = list if todos else _juntas
    acessos = [evento for evento in eventos if evento.de_acesso]
    demais = juntar([evento for evento in eventos if not evento.de_acesso])
    return Linha(
        eventos=demais[:quantos],
        # Pela conta de antes de juntar: cada fonte para no teto, e as linhas juntas são menos.
        ha_mais=len(eventos) > quantos,
        acessos=tuple(juntar(acessos)[:quantos]),
        quantos_acessos=len(acessos),
    )


def _da_instituicao(quando, titulo, edital, detalhe):
    return Evento(
        quando=quando,
        titulo=titulo,
        selo="",
        tom=INFORMA,
        detalhe=detalhe,
        edital=f"{edital.number}/{edital.year}",
        edital_id=edital.pk,
        quem="Instituição",
    )


def _juntas(eventos):
    """O mesmo fato repetido em seguida vira uma linha, com quantas vezes e desde quando."""
    juntos = []
    for evento in eventos:
        anterior = juntos[-1] if juntos else None
        # A falha do sistema tem código próprio, e cada uma se investiga: não se junta.
        if anterior is not None and not evento.referencia and _igual(anterior, evento):
            juntos[-1] = replace(anterior, vezes=anterior.vezes + 1, desde=evento.quando)
        else:
            juntos.append(evento)
    return juntos


def _igual(um, outro):
    return (um.titulo, um.selo, um.detalhe, um.edital_id, um.quem) == (
        outro.titulo,
        outro.selo,
        outro.detalhe,
        outro.edital_id,
        outro.quem,
    )


def do_endereco(endereco):
    """O que se sabe de um endereço que nunca entrou."""
    eventos = [
        *_dos_pedidos([endereco], TETO),
        *(
            _da_tentativa(tentativa, {})
            for tentativa in TentativaNaoConcluida.objects.filter(pessoa="", endereco=endereco)[
                :TETO
            ]
        ),
    ]
    return _juntas(sorted(eventos, key=lambda evento: evento.quando, reverse=True))


def _dos_pedidos(enderecos, quantos, inscricoes=()):
    agora = timezone.now()
    # O código de cancelar e o de renunciar são de uma inscrição: a de outra unidade não se mostra.
    da_unidade = Q(alvo_id__isnull=True) | Q(alvo_id__in=inscricoes)
    eventos = []
    for pedido in DesafioDeAcesso.objects.filter(
        da_unidade, email_canonico__in=enderecos, finalidade__in=_PEDIDO
    ).order_by("-criado_em")[: quantos + 1]:
        pediu, usou = _PEDIDO[pedido.finalidade]
        selo, tom = _ENVIO[pedido.envio]
        erros = pedido.tentativas_codigo - (1 if pedido.consumido_em else 0)
        detalhe = f"Para {pedido.email_canonico}."
        if erros > 0:
            detalhe += f" Errou o código {erros} {'vez' if erros == 1 else 'vezes'}"
            detalhe += ", e ele foi cancelado." if erros >= TETO_DE_TENTATIVAS else "."
        elif pedido.consumido_em is None and pedido.expira_em <= agora:
            detalhe += " Nenhum código digitado até o prazo."
        eventos.append(Evento(pedido.criado_em, pediu, selo, tom, detalhe, de_acesso=True))
        if pedido.consumido_em:
            eventos.append(Evento(pedido.consumido_em, usou, "Código certo", FEZ, de_acesso=True))
    return eventos


def _tentativas_da_conta(ator, conta, enderecos):
    # A de outra unidade existe, e não se mostra (EC-1). Sem inscrição, vale o Edital: abrir fora do
    # prazo é tentar num Edital em que a pessoa não chegou a ter inscrição.
    return TentativaNaoConcluida.objects.filter(
        Q(pessoa=conta.subject) | Q(pessoa="", endereco__in=enderecos)
    ).filter(
        Q(edital__isnull=True)
        | Q(edital__in=Edital.objects.filter(institution_scope=ator.institution_scope))
    )


def _das_tentativas(ator, conta, enderecos, requisitos, edital_id, quantos):
    consulta = _tentativas_da_conta(ator, conta, enderecos)
    if edital_id is not None:
        consulta = consulta.filter(edital=edital_id)
    achadas = consulta.select_related("edital").order_by("-ocorrida_em")[: quantos + 1]
    return [_da_tentativa(tentativa, requisitos) for tentativa in achadas]


def nao_concluidas(ator, conta, enderecos):
    """`(quantas, a mais recente)` no período guardado, para o resumo."""
    consulta = _tentativas_da_conta(ator, conta, enderecos)
    ultima = consulta.select_related("edital").order_by("-ocorrida_em").first()
    if ultima is None:
        return 0, None
    return consulta.count(), _da_tentativa(ultima, {})


def falha_mais_recente(ator, conta, enderecos):
    """A última vez que o sistema falhou com a pessoa, no período guardado, ou `None`."""
    ultima = (
        _tentativas_da_conta(ator, conta, enderecos)
        .filter(natureza=nomes.FALHA)
        .select_related("edital")
        .order_by("-ocorrida_em")
        .first()
    )
    return None if ultima is None else _da_tentativa(ultima, {})


def _da_tentativa(tentativa, requisitos):
    falha = tentativa.natureza == nomes.FALHA
    faltou = [
        requisitos[item] for item in tentativa.detalhe.get("requisitos", ()) if item in requisitos
    ]
    partes = [frases.motivo(tentativa.motivo) + (": " + ", ".join(faltou) if faltou else "") + "."]
    # O tamanho só ajuda quando foi ele que impediu.
    tamanho = tentativa.detalhe.get("tamanho")
    if tamanho and tentativa.motivo == "file_too_large":
        partes.append(f"Arquivo de {tamanho_legivel(tamanho)}.")
    edital = tentativa.edital if tentativa.edital_id else None
    return Evento(
        quando=tentativa.ocorrida_em,
        titulo=_TENTOU[tentativa.ato],
        selo="Falha do sistema" if falha else "Não concluído",
        tom=RECUSADO,
        detalhe=" ".join(partes),
        edital=f"{edital.number}/{edital.year}" if edital else "",
        edital_id=tentativa.edital_id,
        referencia=tentativa.referencia if falha else "",
        quem="Não concluiu",
        de_acesso=tentativa.ato == nomes.PEDIR_CODIGO and not falha,
    )


def _da_trilha(ator, conta, inscricoes, editais, requisitos, edital_id, quantos):
    consulta = RegistroAuditoria.objects.filter(
        actor_subject=conta.subject,
        operation__in=frases.ATOS_DA_PESSOA,
        # O ato sobre a conta tem escopo vazio, por decisão da `010`: não pertence a Edital.
        institution_scope__in=(ator.institution_scope, ""),
    )
    dono = _de_qual_inscricao(inscricoes)
    if edital_id is not None:
        consulta = consulta.filter(
            aggregate_id__in=[
                objeto for objeto, edital in dono.items() if str(edital) == str(edital_id)
            ]
        )
    eventos = []
    for registro in consulta.order_by("-occurred_at", "-event_id")[: quantos + 1]:
        edital = editais.get(dono.get(registro.aggregate_id))
        eventos.append(
            Evento(
                quando=registro.occurred_at,
                titulo=frases.ATOS_DA_PESSOA[registro.operation],
                selo="Feito",
                tom=FEZ,
                detalhe=_detalhe_do_ato(registro, requisitos),
                edital=f"{edital.number}/{edital.year}" if edital else "",
                edital_id=edital.pk if edital else None,
            )
        )
    return eventos


def _detalhe_do_ato(registro, requisitos):
    detalhe = registro.detalhe or {}
    if registro.operation in ("ANEXAR", "REMOVER"):
        nome = requisitos.get(registro.reason.removeprefix("requisito ").strip(), "")
        return f"{nome}." if nome else ""
    if registro.operation == "ALTERAR_CADASTRO":
        campos = [frases.CAMPOS_DO_CADASTRO.get(c, c) for c in detalhe.get("campos", ())]
        return "Mudou: " + ", ".join(campos) + "." if campos else ""
    return ""


def _de_qual_inscricao(inscricoes):
    """`{objeto do ato: Edital}`: a trilha guarda o objeto, e quem atende pensa no Edital."""
    from processo_seletivo.convocacao.models import (
        ApresentacaoDeDocumento,
        Convocacao,
        RenunciaAVaga,
    )
    from processo_seletivo.recursos.models import Recurso
    from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

    editais = {inscricao.pk: inscricao.edital_id for inscricao in inscricoes}
    dono = dict(editais)
    if not editais:
        return dono
    for modelo, caminho in (
        (Recurso, "inscricao_id"),
        (Convocacao, "inscricao_id"),
        (RenunciaAVaga, "inscricao_id"),
        (RequerimentoDeMatricula, "inscricao_id"),
        (ApresentacaoDeDocumento, "item__inscricao_id"),
    ):
        campo = caminho.removesuffix("_id")
        for objeto, inscricao in modelo.objects.filter(
            **{f"{campo}__in": list(editais)}
        ).values_list("pk", caminho):
            dono[objeto] = editais[inscricao]
    return dono


def _conteudos(inscricoes):
    from processo_seletivo.publicacoes.application.selectors import aquecer_a_versao_vigente

    vigentes = aquecer_a_versao_vigente({inscricao.edital_id for inscricao in inscricoes})
    return {edital_id: versao.content for edital_id, versao in vigentes.items()}


def _nomes_dos_requisitos(inscricoes):
    """`{requisito: nome}` do conteúdo vigente dos Editais em que a pessoa se inscreveu."""
    from processo_seletivo.inscricoes.application.rascunho import requisitos_da_inscricao

    conteudos = _conteudos(inscricoes)
    # O documento que só existe para a lista reservada diz qual é ela (247, FR-14923).
    trocas = {e: exposicao.nomes_reservados(conteudo) for e, conteudo in conteudos.items()}
    return {
        str(requisito["id"]): exposicao.sem_os_nomes(
            requisito.get("name", ""), trocas[inscricao.edital_id]
        )
        for inscricao in inscricoes
        if inscricao.edital_id in conteudos
        for requisito in requisitos_da_inscricao(conteudos[inscricao.edital_id], inscricao)
    }


__all__ = ["ACEITO", "RECENTES", "Evento", "Linha", "da_pessoa", "do_endereco"]
