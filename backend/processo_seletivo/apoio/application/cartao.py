"""O cartão de uma inscrição no Apoio: o que a pessoa vê, e o que responder a ela (247).

**A situação não tem redação aqui** (FR-14900, D-001): à esquerda vai o bloco do portal, pela mesma
leitura e pelo mesmo modelo de tela. À direita, só o que o portal não junta num lugar só, em três
grupos: o que está pendente agora, o que mais ajuda a responder e a orientação a quem atende.

**Nada além do que a pessoa já pode ver** (FR-14924): parecer, voto e deliberação não passam por
aqui, e o nome da lista reservada sai trocado (`apoio/domain/exposicao.py`).
"""

import logging
from dataclasses import dataclass, field, replace
from datetime import timedelta

from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.html import escape
from django.utils.safestring import mark_safe

from processo_seletivo.apoio.domain import exposicao
from processo_seletivo.apoio.domain import natureza as naturezas
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital

logger = logging.getLogger(__name__)

#: As situações em que uma resposta apressada promete ou nega o que não se pode (D-005).
ATENCAO = {
    "CONVOCADO": "A vaga ainda depende do resultado da comissão. Não diga que está garantida.",
    "DESFECHO_ACEITE": "Vaga confirmada não é matrícula feita, e o GPS não sabe se ela já foi "
    "concluída.",
    "AGUARDANDO_CHAMADA": "A posição não garante vaga. Não diga que a pessoa foi aprovada nem que "
    "será chamada.",
    "AGUARDANDO_DEFINITIVO": "O resultado ainda pode mudar, e a posição não garante vaga.",
    "RENUNCIA_CONFIRMADA": "A pessoa renunciou, e a vaga não é mais dela. Diga isso a ela. Se ela "
    "disser que não renunciou, encaminhe à comissão no mesmo dia.",
    "DESFECHO_INDEFERIMENTO": "Só o Edital diz se cabe contestar este resultado. Não prometa "
    "recurso nem novo envio de documento.",
}
#: Quando a comissão deste Edital é procurada, por situação (FR-14922).
QUANDO_ENCAMINHAR = {
    "DESFECHO_ACEITE": "Dúvida de matrícula: o setor que o Edital indica. Se ele não resolver",
    "DESFECHO_INDEFERIMENTO": "Para contestar, ou saber se ainda concorre por outra lista",
    "RENUNCIA_CONFIRMADA": "Para contestar a renúncia",
    "RENUNCIA_REGISTRADA": "Para contestar a renúncia",
}
#: O que a tela mostra e não se diz por telefone (D-004), junto do que o mostra: a regra só no alto
#: da página fazia quem atende quase ler o motivo em voz alta.
NAO_DIGA_O_MOTIVO = "o motivo do indeferimento"
NAO_DIGA_A_LISTA = "que a pessoa está em lista reservada, nem o que se decidiu sobre isso"
PRAZO_OU_EXCECAO = "Prazo perdido, pedido de exceção ou contestação"
O_QUE_FALTAR = "O que esta página não responder"

# O estado do documento e o quanto ele pede: a cor só repete a palavra.
DEVOLVIDO, A_FAZER = "devolvido", "a-fazer"
EM_ANDAMENTO, FEITO, OPCIONAL = "em-andamento", "feito", "opcional"
#: O que ainda depende da pessoa.
PENDENTES = (DEVOLVIDO, A_FAZER)


@dataclass(frozen=True)
class Documento:
    nome: str
    estado: str
    marca: str
    motivo: str = ""


@dataclass(frozen=True)
class Cartao:
    """Uma inscrição, pronta para a tela."""

    situacao: object
    curso: str
    natureza: naturezas.Natureza | None
    prazo: object = None
    prazo_proximo: bool = False
    recurso_disponivel: bool = False
    #: O bloco do portal, em HTML e só leitura; vazio quando não há acompanhamento ou ele falhou.
    bloco: str = ""
    #: O que a lista "Minhas inscrições" diz de quem não tem acompanhamento: rascunho e cancelada.
    fora_do_acompanhamento: tuple = ()
    falhou: bool = False
    documentos: tuple = ()
    pendencias: tuple = ()
    informacoes: tuple = ()
    atencao: str = ""
    #: O que está nesta página e não se diz por telefone.
    nao_diga: str = ""
    #: O texto do Edital a que o portal remete a pessoa, para quem atende não ficar sem ele.
    trechos: tuple = ()
    quando_encaminhar: str = O_QUE_FALTAR
    contato: str = ""
    resultado_publicado: object = None
    dados: tuple = ()
    outras_acoes: tuple = ()
    #: Os textos da situação, para a resposta por e-mail (FR-14926).
    lida: dict = field(default_factory=dict)

    @property
    def inscricao(self):
        return self.situacao.inscricao

    @property
    def exige_acao(self):
        return self.natureza is naturezas.ACAO


def ler(situacoes, versoes, *, agora):
    """Os cartões na ordem de quem atende: a ação que vence antes, e o que terminou por último."""
    cartoes = [_um(s, versoes.get(s.inscricao.edital_id), agora) for s in situacoes]
    return sorted(cartoes, key=_ordem)


def _ordem(cartao):
    ordem = cartao.natureza.ordem if cartao.natureza else naturezas.AGUARDA.ordem
    # Dentro da mesma natureza sem prazo, a mais recente primeiro.
    return (
        ordem,
        cartao.prazo is None,
        cartao.prazo.timestamp() if cartao.prazo else -cartao.inscricao.created_at.timestamp(),
    )


def _um(situacao, versao, agora):
    from processo_seletivo.portal import views as portal
    from processo_seletivo.publicacoes.application import atendimento

    inscricao = situacao.inscricao
    conteudo = versao.content if versao is not None else {}
    curso = portal._perfil_legivel(portal._perfil_do_conteudo(conteudo, inscricao.profile_id))[
        "nome"
    ]
    comum = {
        "situacao": situacao,
        "curso": curso,
        "contato": atendimento.do_edital(inscricao.edital, conteudo=conteudo).canal(),
    }
    if versao is None:
        return Cartao(natureza=None, falhou=True, **comum)
    nomes = exposicao.nomes_reservados(conteudo)
    if inscricao.status != Inscricao.Status.SUBMETIDA:
        return _fora_do_acompanhamento(situacao, conteudo, nomes, agora, comum)
    try:
        lida = portal.ler_a_situacao(inscricao, versao, agora=agora)
    except Exception as erro:  # noqa: BLE001
        # A página abre com o que o Apoio já tem, e diz o que não leu (EC-7). Sem a mensagem do
        # erro, que pode repetir dado da pessoa.
        logger.error("apoio_situacao_nao_lida", extra={"tipo": type(erro).__name__})
        return Cartao(
            natureza=None,
            falhou=True,
            dados=_dados(situacao, conteudo, nomes, {}),
            **comum,
        )
    return _da_enviada(situacao, versao, lida, nomes, agora, comum)


def _da_enviada(situacao, versao, lida, nomes, agora, comum):
    inscricao = situacao.inscricao
    portal = lida["situacao"]
    # O nome da lista vem da publicação congelada, e uma Retificação pode tê-lo mudado depois.
    reservadas = exposicao.listas_reservadas(versao.content)
    nomes = nomes | {
        c["lista"]: exposicao.LISTA
        for c in lida["resultados_divulgados"]
        if str(c["lista_id"]) in reservadas
    }
    itens = {item.ato: item for item in situacao.itens}
    recorrer = itens.get("recorrer")
    natureza = naturezas.da_situacao(
        portal,
        terminou=_terminou(inscricao),
        processo_final=inscricao.edital.processo.status in PROCESSO_FINAL,
        recurso_em_analise=any(_em_analise(r) for r in lida["meus_recursos"]),
        identificar="identificacao" in itens,
    )
    prazo = _prazo_da_acao(itens, lida, agora) if natureza is naturezas.ACAO else None
    da_chamada = _da_convocacao(situacao, versao, agora)
    pendencias = [*da_chamada["pendencias"]]
    if "identificacao" in itens:
        pendencias.insert(0, ("Identificação", itens["identificacao"].frase))
    trocar = lambda texto: exposicao.sem_os_nomes(texto, nomes)  # noqa: E731
    bloco = _bloco(lida, nomes)
    return Cartao(
        natureza=natureza,
        prazo=prazo,
        prazo_proximo=_proximo(prazo, agora),
        recurso_disponivel=bool(recorrer and recorrer.pode)
        and natureza not in (naturezas.ENCERRADA, naturezas.SEM_PENDENCIA),
        bloco=bloco,
        documentos=tuple(
            Documento(trocar(d.nome), d.estado, d.marca, trocar(d.motivo))
            for d in da_chamada["documentos"]
        ),
        pendencias=_trocados(pendencias, trocar),
        informacoes=_trocados(
            [*_qual_etapa(bloco), *_informacoes(situacao, natureza, lida, agora)], trocar
        ),
        nao_diga=_nao_diga(portal, bloco),
        trechos=_trechos(portal, versao.content),
        atencao="" if _nada_mais_vem(portal, natureza) else ATENCAO.get(portal.codigo, ""),
        quando_encaminhar=QUANDO_ENCAMINHAR.get(portal.codigo)
        or (PRAZO_OU_EXCECAO if natureza in (naturezas.ACAO, naturezas.ANALISE) else O_QUE_FALTAR),
        resultado_publicado=next((c["publicacao"].id for c in lida["resultados_divulgados"]), None),
        dados=_dados(situacao, versao.content, nomes, lida),
        outras_acoes=_outras_acoes(itens),
        lida={"situacao": portal, "trocar": trocar},
        **comum,
    )


def _nao_diga(portal, bloco):
    if portal.codigo == "DESFECHO_INDEFERIMENTO":
        return NAO_DIGA_O_MOTIVO
    na_lista = "reservada" in bloco or "reserva de vagas" in bloco
    return NAO_DIGA_A_LISTA if na_lista else ""


def _trechos(portal, conteudo):
    """O que o Edital diz para o que a pessoa pergunta em seguida: e agora, e cabe recurso?"""
    from processo_seletivo.portal import atendimento as do_portal

    if portal.codigo in ("DESFECHO_ACEITE", "DESFECHO_REGULARIZACAO"):
        return do_portal.trechos_depois_da_vaga(conteudo)
    if portal.codigo == "DESFECHO_INDEFERIMENTO":
        return do_portal.trecho_do_recurso(conteudo)
    return ()


def _trocados(linhas, trocar):
    return tuple((rotulo, trocar(texto)) for rotulo, texto in linhas)


def _bloco(lida, nomes):
    """O bloco do portal, sem endereço nenhum e com os nomes reservados trocados."""
    corpo = render_to_string("portal/_situacao_da_inscricao.html", {**lida, "consulta": True})
    escapados = {escape(nome): no_lugar for nome, no_lugar in nomes.items()}
    return mark_safe(exposicao.sem_os_nomes(corpo, escapados))  # noqa: S308


def _terminou(inscricao):
    return (
        inscricao.edital.status in (Edital.Status.ENCERRADO, Edital.Status.CANCELADO)
        or inscricao.edital.processo.status in PROCESSO_FINAL
    )


def _nada_mais_vem(portal, natureza):
    """Quem esperava e não espera mais: a advertência falaria de um resultado que não virá."""
    return portal.codigo in ("CONVOCADO", "AGUARDANDO_CHAMADA") and (
        natureza is naturezas.ENCERRADA or not portal.provisoria
    )


def _em_analise(recurso):
    from processo_seletivo.recursos.application.selectors import (
        AGUARDANDO_ADMISSIBILIDADE,
        AGUARDANDO_JULGAMENTO,
    )

    return recurso["situacao"] in (AGUARDANDO_ADMISSIBILIDADE, AGUARDANDO_JULGAMENTO)


def _qual_etapa(bloco):
    """Por que o nome da etapa não está ali, só quando ele foi mesmo trocado."""
    if exposicao.ETAPA.casefold() not in bloco.casefold():
        return []
    return [
        ("Qual etapa", "Só a pessoa lê o nome, no portal, porque ele diz em que lista ela está.")
    ]


def _prazo_da_acao(itens, lida, agora):
    """O que vence antes, entre o que ainda não venceu e ainda depende da pessoa."""
    from processo_seletivo.portal.passo_da_etapa import FALTA

    prazos = [
        itens[ato].prazo
        for ato in ("convocacao", "enviar", "identificacao")
        if ato in itens and itens[ato].pode and itens[ato].prazo
    ]
    prazos += [passo.fim for passo in lida["passos"] if passo.fim and passo.estado == FALTA]
    return min((prazo for prazo in prazos if prazo > agora), default=None)


def _proximo(prazo, agora):
    return prazo is not None and prazo - agora <= timedelta(days=naturezas.DIAS_DO_PRAZO_PROXIMO)


# --- As pendências -------------------------------------------------------------------------------


def _da_convocacao(situacao, versao, agora):
    """Os documentos, um por linha, e quando e onde se entrega (FR-14920, FR-14929)."""
    from processo_seletivo.convocacao.application import documentos as da_chamada
    from processo_seletivo.portal import atendimento as do_portal
    from processo_seletivo.portal.views import ler_a_convocacao
    from processo_seletivo.requerimentos.application import preencher

    chamada = situacao.convocacao
    if chamada is None or situacao.renunciou:
        return {"documentos": [], "pendencias": []}
    leitura = da_chamada.leitura_da_chamada(chamada)
    concluida = bool(situacao.resultado) or bool(situacao.passo and situacao.passo.encerrada)
    vencida = situacao.venceu_em is not None
    documentos = [
        _sem_dizer_a_lista(
            _documento(lido, leitura.recebe_arquivo, concluida=concluida, vencida=vencida),
            lido,
            versao.content,
        )
        for lido in leitura.pedidos
    ]
    apurado = preencher.apurar(situacao.inscricao, versao.content)
    if requerimento := _requerimento(apurado, concluida=concluida, vencida=vencida):
        documentos.insert(0, requerimento)
    ordem = (DEVOLVIDO, A_FAZER, EM_ANDAMENTO, FEITO, OPCIONAL)
    documentos.sort(key=lambda d: ordem.index(d.marca))
    pendencias = []
    lido = ler_a_convocacao(situacao.inscricao, versao, chamada, agora=agora).como_atender
    if lido is not None and lido.situacao in do_portal.ABERTAS and lido.por_outro_meio is not None:
        meio = lido.por_outro_meio
        if meio.titulo:
            pendencias.append(("Compromisso", meio.titulo + "."))
        pendencias += [(a, b) for a, b in meio.linhas if a in ("Quando", "Onde")]
    return {"documentos": documentos, "pendencias": pendencias}


def _sem_dizer_a_lista(documento, lido, conteudo):
    """O nome é o da versão que a chamada citou, e uma Retificação pode tê-lo mudado depois."""
    if not exposicao.documento_reservado(lido.requisito, conteudo):
        return documento
    nome = exposicao.DOCUMENTO
    return replace(documento, nome=nome[:1].upper() + nome[1:])


def _documento(lido, recebe_arquivo, *, concluida, vencida):
    parado = concluida or vencida
    if lido.estado == da_convocacao.ITEM_NAO_SE_APLICA:
        return Documento(lido.nome, "Não se aplica, segundo a comissão", FEITO)
    if lido.estado == da_convocacao.ITEM_PENDENTE:
        motivo = lido.conferencia.motivo if lido.conferencia is not None else ""
        if parado:
            return Documento(lido.nome, "Devolvido pela comissão", OPCIONAL, motivo)
        estado = "Corrigir e enviar de novo" if recebe_arquivo else "Levar de novo"
        return Documento(lido.nome, estado, DEVOLVIDO, motivo)
    if lido.estado == da_convocacao.ITEM_CONFORME:
        return Documento(lido.nome, "Conferido", FEITO)
    if lido.estado in (da_convocacao.ITEM_RECEBIDO, da_convocacao.ITEM_COMPLEMENTADO):
        estado = "Enviado, sem conferência registrada" if concluida else "Enviado, em conferência"
        return Documento(lido.nome, estado, OPCIONAL if concluida else EM_ANDAMENTO)
    if not lido.obrigatorio:
        return Documento(lido.nome, "Opcional, não enviado", OPCIONAL)
    if lido.condicional and parado:
        return Documento(lido.nome, "Só se fosse o caso, não enviado", OPCIONAL)
    if lido.condicional:
        return Documento(
            lido.nome,
            "Pergunte se é o caso",
            OPCIONAL,
            _de_quem_se_exige(lido),
        )
    if parado:
        ate = "" if concluida else " até o prazo"
        # Fora do portal, a ausência diz que a comissão não registrou, e não que não se levou.
        estado = "Não enviado" if recebe_arquivo else "Sem recebimento registrado"
        return Documento(lido.nome, estado + ate, OPCIONAL)
    estado = "Falta enviar" if recebe_arquivo else "Falta entregar no local"
    return Documento(lido.nome, estado, A_FAZER)


def _de_quem_se_exige(lido):
    """A condição que o Edital escreveu, para quem atende saber o que perguntar."""
    condicao = (lido.condicao or "").strip().rstrip(".")
    if not condicao:
        return "Só quem está na condição que o Edital descreve precisa enviar."
    return f"Exigido {condicao}."


def _requerimento(apurado, *, concluida, vencida):
    from processo_seletivo.requerimentos.domain import nomes as do_requerimento

    estado = apurado.estado_de_leitura
    nome = "Requerimento de Matrícula"
    if estado == do_requerimento.NAO_APLICAVEL:
        return None
    if estado == do_requerimento.ESTADO_ENVIADO:
        quando = f" em {_dia(apurado.enviado_em)}" if apurado.enviado_em else ""
        return Documento(nome, f"Enviado{quando}", FEITO)
    if concluida or vencida:
        return Documento(nome, "Não enviado" + ("" if concluida else " até o prazo"), OPCIONAL)
    return Documento(nome, "Falta preencher e enviar", A_FAZER)


# --- As informações ------------------------------------------------------------------------------


def _informacoes(situacao, natureza, lida, agora):
    """O que mais ajuda a responder, sem repetir o bloco ao lado (UX-4306)."""
    linhas = [*_da_agenda(lida["horarios"], agora)]
    if lida["resultados_divulgados"] and situacao.convocacao is None:
        linhas.append(("Convocação", "Nenhuma até agora."))
    for recurso in lida["meus_recursos"]:
        linhas.append(
            (
                "Recurso apresentado",
                f"Contra {recurso['objeto']}: {_minuscula(recurso['situacao_rotulo'])}. Protocolo "
                f"{recurso['protocolo']}, de {_dia(recurso['interposto_em'])}."
                + (" O GPS não tem data prevista para a resposta." if _em_analise(recurso) else ""),
            )
        )
    linhas += _dos_prazos_de_recurso(situacao, lida, agora)
    if natureza in (naturezas.AGUARDA, naturezas.ANALISE) and situacao.convocacao is None:
        proximas = [
            f"{evento['nome'].rstrip('.')}, {_periodo(evento)}"
            for evento in lida["cronograma"]
            if evento["inicio"] and evento["inicio"] > agora and evento["situacao"] == "futuro"
        ][:2]
        if proximas:
            linhas.append(("Próximas datas do Edital", "; ".join(proximas) + "."))
    return linhas


def _da_agenda(horarios, agora):
    linhas = []
    for bloco in horarios:
        if not bloco.publicado:
            linhas.append(("Horário", f"{bloco.etapa}: ainda não publicado."))
            continue
        quando = bloco.vigente.inicio
        rotulo = "Horário que já passou" if quando < agora else "Horário marcado"
        # O endereço da sala é só da pessoa: quem atende diz onde ela o encontra (167, FR-7229).
        onde = (
            "Por videoconferência: o endereço da sala está na página da inscrição"
            if bloco.agenda.forma == "REMOTA"
            else f"Local: {bloco.vigente.banca.acesso}"
        )
        linhas.append((rotulo, f"{bloco.etapa}: {_dia_e_hora(quando)}. {onde.rstrip('.')}."))
    return linhas


def _dos_prazos_de_recurso(situacao, lida, agora):
    from processo_seletivo.recursos.application.interpor import prazo_da_publicacao

    recorrer = next((item for item in situacao.itens if item.ato == "recorrer"), None)
    if recorrer is not None and recorrer.pode:
        # O prazo e de que se recorre estão no bloco do portal. Ao lado de um resultado da
        # convocação, porém, o recurso parecia ser contra ele.
        if not situacao.resultado:
            return []
        return [
            (
                "Recurso aberto",
                "É contra a classificação e as etapas, e não contra o resultado da convocação.",
            )
        ]
    linhas = []
    for cartao in lida["resultados_divulgados"]:
        fim = prazo_da_publicacao(situacao.inscricao, cartao["publicacao"], agora)
        qual = f"{cartao['marco']}, {_minuscula(cartao['natureza_rotulo'])}"
        if fim is None:
            linhas.append(("Sem recurso", f"{qual}: o Edital não prevê recurso pelo portal."))
        elif fim < agora:
            # Com o prazo aberto, quem já recorreu lê isso na linha do recurso apresentado.
            linhas.append(("Recurso encerrado", f"{qual}: o prazo terminou em {_dia_e_hora(fim)}."))
    # Quem está em duas listas do mesmo marco leria a mesma frase duas vezes.
    return list(dict.fromkeys(linhas))


# --- Os dados, e o que mais a pessoa pode fazer --------------------------------------------------


def _dados(situacao, conteudo, nomes, lida):
    from processo_seletivo.inscricoes.application.rascunho import nome_da_modalidade

    inscricao = situacao.inscricao
    trocar = lambda texto: exposicao.sem_os_nomes(texto, nomes)  # noqa: E731
    concorre = nome_da_modalidade(conteudo, inscricao.profile_id, inscricao.modality_id)
    linhas = [
        ("Protocolo", inscricao.protocolo or "Só depois do envio"),
        (
            ("Enviada em", _dia_e_hora(inscricao.submitted_at))
            if inscricao.submitted_at
            else ("Começada em", _dia_e_hora(inscricao.created_at))
        ),
    ]
    if concorre:
        trocado = trocar(concorre)
        linhas.append(
            (
                "Como concorre",
                f"{trocado[:1].upper()}{trocado[1:]}"
                + ("" if trocado == concorre else ". A pessoa lê qual é no portal"),
            )
        )
    arquivos = _arquivos(inscricao, conteudo)
    linhas.append(("Documentos na inscrição", trocar("; ".join(arquivos)) or "Nenhum"))
    if notas := _resultado(lida.get("resultados_divulgados", ())):
        linhas.append(("Resultado publicado", trocar(notas)))
    return tuple(linhas)


def _arquivos(inscricao, conteudo):
    nomes = {
        str(r.get("id")): r.get("name", "") for r in conteudo.get("documentRequirements") or []
    }
    return [
        f"{nomes.get(str(arquivo.requirement_id)) or 'Documento'}, vale o arquivo de "
        f"{_dia_e_hora(arquivo.uploaded_at)}"
        for arquivo in inscricao.documentos.all()
    ]


def _resultado(cartoes):
    from processo_seletivo.portal.situacao import natureza_do_cartao

    partes = []
    for cartao in cartoes:
        onde = f"{cartao['marco']}, {_minuscula(natureza_do_cartao(cartao))}, {cartao['lista']}"
        if not cartao["classificada"]:
            partes.append(f"{onde}: sem posição")
            continue
        nota = f", {cartao['pontuacao']} pontos" if cartao["pontuacao"] else ""
        junto = ", posição compartilhada" if cartao["compartilhada"] else ""
        partes.append(f"{onde}: {cartao['posicao']}º lugar{nota}{junto}")
    return "; ".join(partes)


#: O texto que o portal mostra antes da renúncia, na voz de quem explica (FR-14927).
DESISTIR = (
    "Só a própria pessoa, pelo portal, na página da inscrição, com um código enviado ao e-mail. É "
    "definitivo: ela deixa de concorrer neste curso, em todas as listas, e perde a vaga já aceita."
)


def _outras_acoes(itens):
    acoes = []
    if "renunciar" in itens:
        renunciar = itens["renunciar"]
        acoes.append(
            ("Desistir da vaga (renúncia)", DESISTIR if renunciar.pode else renunciar.frase)
        )
    if "cancelar" in itens and itens["cancelar"].pode:
        acoes.append(("Cancelar a inscrição", itens["cancelar"].frase))
    return tuple(acoes)


# --- Quem não tem acompanhamento -----------------------------------------------------------------


def _fora_do_acompanhamento(situacao, conteudo, nomes, agora, comum):
    """O rascunho e a cancelada: o que a lista "Minhas inscrições" diz (EC-1)."""
    from processo_seletivo.portal import views as portal

    inscricao = situacao.inscricao
    trocar = lambda texto: exposicao.sem_os_nomes(texto, nomes)  # noqa: E731
    comum = comum | {"dados": _dados(situacao, conteudo, nomes, {})}
    if inscricao.status == Inscricao.Status.CANCELADA:
        quando = _dia_e_hora(inscricao.cancelamento.cancelada_em)
        fim = _ate_quando_recomeca(inscricao, conteudo, agora)
        return Cartao(
            natureza=naturezas.ENCERRADA,
            fora_do_acompanhamento=("Inscrição cancelada", f"Cancelada em {quando}."),
            informacoes=(
                (
                    "Pode recomeçar",
                    f"A cancelada não volta, mas a pessoa pode fazer nova inscrição até {fim}.",
                ),
            )
            if fim
            else (),
            **comum,
        )
    enviar = next(item for item in situacao.itens if item.ato == "enviar")
    pendencias, documentos = [], []
    if enviar.pode:
        falta = portal._pendencias_da_revisao(conteudo, inscricao)
        documentos = [Documento(trocar(n), "Falta enviar", A_FAZER) for n in falta["pendencias"]]
        pendencias = _dados_que_faltam(inscricao, conteudo, falta["telefone_pendente"])
        # Guardar tudo não é enviar, e as declarações só se marcam na revisão.
        completo = not documentos and not pendencias
        pendencias.append(
            (
                "Envio",
                ("Nada falta preencher: é só revisar" if completo else "Depois, revisar")
                + ", marcar as declarações e enviar.",
            )
        )
        texto = "A pessoa começou a inscrição e ainda não a enviou."
    else:
        texto = enviar.frase
    return Cartao(
        natureza=naturezas.ACAO if enviar.pode else naturezas.ENCERRADA,
        prazo=enviar.prazo if enviar.pode else None,
        prazo_proximo=enviar.pode and _proximo(enviar.prazo, agora),
        fora_do_acompanhamento=("Inscrição não enviada", texto),
        documentos=tuple(documentos),
        pendencias=tuple(pendencias),
        atencao=(
            "Enquanto não for enviada, a inscrição não vale. Guardar os dados não é enviar."
            if enviar.pode
            else ""
        ),
        quando_encaminhar=O_QUE_FALTAR if enviar.pode else PRAZO_OU_EXCECAO,
        **comum,
    )


def _dados_que_faltam(inscricao, conteudo, falta_o_telefone):
    """O que a revisão do portal cobra além dos documentos, pelas perguntas dela."""
    from processo_seletivo.editais.domain import grupos
    from processo_seletivo.identidade.models import CandidateIdentity
    from processo_seletivo.inscricoes.application.submissao import pendencias_dos_fatos
    from processo_seletivo.portal.views import falta_dizer_onde_mora

    conta = CandidateIdentity.objects.filter(subject=inscricao.identity_subject).first()
    perguntas = (
        ("Telefone", falta_o_telefone),
        ("Data de nascimento", conta is None or conta.data_nascimento is None),
        ("Onde mora", falta_dizer_onde_mora(conteudo, inscricao)),
        ("Grupo de prioridade", not grupos.escolha_valida(conteudo, inscricao.grupo_id)),
    )
    do_edital = [
        (fato.get("label") or "Dado do Edital", "Falta informar.")
        for fato, _codigo, _frase in pendencias_dos_fatos(conteudo, inscricao)
    ]
    return [(pergunta, "Falta informar.") for pergunta, falta in perguntas if falta] + do_edital


def _ate_quando_recomeca(inscricao, conteudo, agora):
    from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
    from processo_seletivo.inscricoes.domain.periodo import (
        periodo_de_inscricoes,
        recebe_inscricoes,
    )

    # Quem já recomeçou tem o cartão da nova, e a oferta aqui a faria pensar que falta alguma coisa.
    if (
        Inscricao.objects.filter(
            identity_subject=inscricao.identity_subject,
            edital=inscricao.edital_id,
            profile_id=inscricao.profile_id,
        )
        .exclude(status=Inscricao.Status.CANCELADA)
        .exists()
    ):
        return ""
    suspensao = suspensao_aberta(inscricao.edital_id)
    if not recebe_inscricoes(
        status=inscricao.edital.status, conteudo=conteudo, agora=agora, suspensao=suspensao
    ):
        return ""
    fim = periodo_de_inscricoes(conteudo, agora, suspensao=suspensao).fim
    return _dia_e_hora(fim) if fim else ""


# --- As palavras ---------------------------------------------------------------------------------


def _minuscula(texto):
    return texto[:1].lower() + texto[1:]


def _dia(quando):
    return f"{timezone.localtime(quando):%d/%m/%Y}"


def _dia_e_hora(quando):
    return f"{timezone.localtime(quando):%d/%m/%Y às %Hh%M}"


def _periodo(evento):
    inicio, fim = _dia(evento["inicio"]), _dia(evento["fim"]) if evento["fim"] else ""
    return f"de {inicio} a {fim}" if fim and fim != inicio else f"em {inicio}"


__all__ = ["Cartao", "Documento", "ler"]
