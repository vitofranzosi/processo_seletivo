"""O que a pessoa pode fazer agora em cada inscrição, e por que não pode o resto (236, FR-13824).

**Nenhuma regra mora aqui** (decisão 006): cada linha pergunta à mesma função que o portal consulta
para oferecer o botão. O que se escreve é só a frase, na voz de quem atende. Uma segunda leitura
divergiria da tela da pessoa na primeira mudança, e a equipe responderia o contrário do que ela vê.
"""

from dataclasses import dataclass

from django.utils import timezone

from processo_seletivo.coincidencias.application import evidencias, participacao
from processo_seletivo.coincidencias.models import EfeitoDaInscricao
from processo_seletivo.convocacao.application import documentos, renuncia
from processo_seletivo.convocacao.application import selectors as convocacoes
from processo_seletivo.convocacao.domain import nomes as da_convocacao
from processo_seletivo.convocacao.domain import renuncia as da_renuncia
from processo_seletivo.inscricoes.application import cancelamento, submissao, suspensao
from processo_seletivo.inscricoes.domain.periodo import periodo_de_inscricoes
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital
from processo_seletivo.recursos.application.interpor import objetos_recorriveis
from processo_seletivo.requerimentos.application import preencher
from processo_seletivo.requerimentos.domain import nomes as do_requerimento
from processo_seletivo.shared.leitura_unica import lembrar


@dataclass(frozen=True)
class Possibilidade:
    ato: str
    pode: bool
    frase: str
    #: Até quando, só no que corre contra a pessoa: é daqui que sai o aviso com prazo (FR-13822).
    prazo: object = None
    #: "até ‹prazo›, de ‹resultados›", para a resposta sugerida dizer de que se recorre.
    recursos: str = ""


@dataclass(frozen=True)
class PassoDaConvocacao:
    """O que o portal diz à pessoa na convocação em aberto: o próximo passo, ou que aguarde."""

    aguarda_a_comissao: bool = False
    #: O Processo terminou: ninguém mais confere nem registra.
    encerrada: bool = False
    #: "Corrigir 1 documento", nas palavras do portal; vazio quando nada depende dela.
    proximo: str = ""
    #: Os documentos devolvidos, cada um com o motivo que a comissão escreveu para a pessoa.
    devolvidos: tuple = ()


@dataclass(frozen=True)
class DaInscricao:
    inscricao: Inscricao
    itens: tuple
    convocacao: object = None
    passo: PassoDaConvocacao | None = None
    #: A decisão sobre CPF coincidente que tirou o efeito desta inscrição, nas palavras do portal.
    efeito: str = ""
    #: O resultado da convocação como o portal o nomeia ("Vaga confirmada"); vazio sem resultado.
    resultado: str = ""
    #: Renunciou à vaga, com ou sem o registro da comissão: vence o resultado, como no portal.
    renunciou: bool = False
    #: Quando o prazo da convocação terminou sem resultado registrado; `None` nas demais.
    venceu_em: object = None

    @property
    def prazos(self):
        return [item for item in self.itens if item.pode and item.prazo]


def instante(quando):
    return f"{timezone.localtime(quando):%d/%m/%Y às %Hh%M}"


def _dia(quando):
    return f"{timezone.localtime(quando):%d/%m/%Y}"


def ler(inscricoes, *, agora=None):
    """Uma `DaInscricao` por inscrição, na ordem recebida."""
    from processo_seletivo.publicacoes.application.selectors import aquecer_a_versao_vigente

    agora = agora or timezone.now()
    editais = {i.edital_id for i in inscricoes}
    vigentes = aquecer_a_versao_vigente(editais)
    suspensao.aquecer_a_suspensao(editais)
    chamadas = convocacoes.vigentes_por_inscricao([i.pk for i in inscricoes])
    renuncias = renuncia.validas_por_inscricao(list(chamadas))
    for inscricao in inscricoes:
        # O lote já respondeu: quem perguntar por uma inscrição só não volta ao banco (247).
        pk = inscricao.pk
        if pk in chamadas:
            chamadas[pk].edital = inscricao.edital
        delas = {pk: chamadas[pk]} if pk in chamadas else {}
        lembrar(convocacoes.vigentes_por_inscricao, delas, [pk])
        validas = {pk: renuncias[pk]} if pk in renuncias else {}
        if pk in chamadas:
            lembrar(renuncia.validas_por_inscricao, validas, [pk])
    efeitos, identificacoes = _da_coincidencia(inscricoes, agora)
    lidas = []
    for inscricao in inscricoes:
        versao = vigentes.get(inscricao.edital_id)
        if versao is None:
            lidas.append(DaInscricao(inscricao, (), efeito=efeitos.get(inscricao.pk, "")))
            continue
        chamada = chamadas.get(inscricao.pk)
        # Quem renunciou já respondeu à chamada, mesmo antes de a comissão registrar (208): dali em
        # diante nada da convocação espera por ela.
        ato = renuncias.get(inscricao.pk) if chamada is not None else None
        renunciou = ato is not None
        da_vaga = (
            renuncia.situacao_de(
                ato, processo_final=inscricao.edital.processo.status in PROCESSO_FINAL
            )
            if renunciou
            else None
        )
        desfecho = convocacoes.desfecho_de(chamada) if chamada is not None else None
        passo = None if renunciou else _passo_da_convocacao(inscricao, versao, chamada, agora)
        da_chamada = _convocacao(
            chamada, agora, passo, desfecho=desfecho, situacao_da_renuncia=da_vaga
        )
        # Com resultado, ou com o Processo terminado, ninguém mais confere nem espera documento.
        concluida = desfecho is not None or (passo is not None and passo.encerrada)
        venceu_em = None if renunciou else _venceu_sem_resultado(chamada, desfecho, agora)
        vencida = venceu_em is not None
        efeito = efeitos.get(inscricao.pk, "")
        # Só a linha da convocação em aberto diz os devolvidos; vencido o prazo, ela não os diz.
        ditos = passo.devolvidos if passo is not None and da_chamada.pode else ()
        candidatas = (
            _fim_do_edital(inscricao, chamada),
            _enviar(inscricao, versao.content, agora),
            _cancelar(inscricao, versao.content, agora),
            _recorrer(inscricao, com_resultado=desfecho is not None, efeito=efeito),
            da_chamada,
            None
            if renunciou
            else _documentos(chamada, ditos, concluida=concluida, vencida=vencida),
            None
            if renunciou
            else _requerimento(inscricao, versao.content, com_resultado=desfecho is not None),
            _renunciar(inscricao, agora),
            _identificar_se(identificacoes.get(inscricao.pk)),
        )
        lidas.append(
            DaInscricao(
                inscricao,
                tuple(c for c in candidatas if c),
                chamada,
                passo=passo,
                efeito=efeito,
                resultado=_resultado(desfecho),
                renunciou=renunciou,
                venceu_em=venceu_em,
            )
        )
    return lidas


def _venceu_sem_resultado(chamada, desfecho, agora):
    if chamada is None or desfecho is not None:
        return None
    vencida = convocacoes.estado_de(chamada, agora=agora) == (
        da_convocacao.CONVOCADO_VENCIMENTO_DECORRIDO
    )
    return chamada.vencimento if vencida else None


def _fim_do_edital(inscricao, chamada):
    """O Edital que terminou: sem dizê-lo, a inscrição enviada parecia à espera de resultado."""
    if inscricao.status != Inscricao.Status.SUBMETIDA:
        return None
    if inscricao.edital.status == Edital.Status.ENCERRADO:
        return Possibilidade("edital", False, "O Edital foi encerrado.")
    if inscricao.edital.status != Edital.Status.CANCELADO:
        return None
    # Quem foi convocada tem fato registrado, e o portal não lhe diz que a seleção não continua.
    fim = "." if chamada is not None else ", e esta seleção não continua."
    return Possibilidade("edital", False, f"O Edital foi cancelado{fim}")


def _resultado(desfecho):
    if desfecho is None:
        return ""
    # Local: o portal importa este app para registrar as tentativas.
    from processo_seletivo.portal.situacao import DESFECHOS

    return DESFECHOS.get(desfecho.especie, desfecho.get_especie_display())


def _da_coincidencia(inscricoes, agora):
    """`({inscrição: efeito}, {inscrição: ação})`, pelas leituras da lista do portal (182, 191)."""
    if not inscricoes:
        return {}, {}
    subject = inscricoes[0].identity_subject
    lidos = participacao.efeitos_para_identidade(inscricoes=inscricoes, identity_subject=subject)
    for inscricao in inscricoes:
        lembrar(participacao.efeito_da_inscricao, lidos.get(inscricao.pk), inscricao)
    efeitos = {
        pk: lido["rotulo"]
        for pk, lido in lidos.items()
        if lido["efeito"] != EfeitoDaInscricao.Efeito.EFETIVA
    }
    acoes = evidencias.acoes_por_inscricao(inscricoes, identity_subject=subject, agora=agora)
    return efeitos, acoes


def _identificar_se(acao):
    if acao is None or not acao["pode_enviar"]:
        return None
    ate = f" até {instante(acao['prazo'])}" if acao["prazo"] else ""
    return Possibilidade(
        "identificacao",
        True,
        f"Precisa enviar pelo portal um documento de identificação{ate}, para a comissão conferir "
        "o CPF.",
        acao["prazo"],
    )


_FECHADA = {
    suspensao.EDITAL_CANCELADO: "o Edital foi cancelado",
    suspensao.SUSPENSAS: "as inscrições estão suspensas",
    suspensao.PERIODO_CANCELADO: "o período de inscrições foi cancelado",
    suspensao.ENCERRADAS: "as inscrições terminaram",
    suspensao.SEM_PERIODO: "o Edital não está recebendo inscrições",
}


def _porque_fechou(motivo, quando):
    frase = _FECHADA[motivo]
    if quando:
        frase += f" {'desde' if motivo == suspensao.SUSPENSAS else 'em'} {instante(quando)}"
    return frase


def _enviar(inscricao, conteudo, agora):
    if inscricao.status != Inscricao.Status.RASCUNHO:
        return None
    periodo = periodo_de_inscricoes(
        conteudo, agora, suspensao=suspensao.suspensao_aberta(inscricao.edital_id)
    )
    if fechado := suspensao.fechamento_do_rascunho(inscricao.edital, periodo):
        return Possibilidade("enviar", False, f"Não pode enviar: {_porque_fechou(*fechado)}.")
    enviadas = submissao.outras_enviadas_no_edital(inscricao)
    if submissao.teto_atingido(conteudo, enviadas=enviadas):
        return Possibilidade(
            "enviar",
            False,
            "Não pode enviar: já enviou o máximo de inscrições que este Edital admite.",
        )
    faltam = submissao.pendencias_para_enviar(conteudo, inscricao)
    # O Edital pode não trazer a data de término, e então não há prazo a dizer.
    ate = f" até {instante(periodo.fim)}" if periodo.fim else ""
    frase = f"Pode enviar a inscrição{ate}."
    if faltam:
        frase += f" Ainda falta: {', '.join(faltam)}."
    return Possibilidade("enviar", True, frase, periodo.fim)


def _cancelar(inscricao, conteudo, agora):
    if inscricao.status != Inscricao.Status.SUBMETIDA:
        return None
    admitida = cancelamento.admissao(inscricao, agora=agora, conteudo=conteudo)
    if admitida.admitido:
        fim = f" até {instante(admitida.fim)}" if admitida.fim else ""
        return Possibilidade("cancelar", True, f"Pode cancelar a inscrição{fim}.")
    if admitida.motivo == cancelamento.ATO_POSTERIOR:
        porque = "a inscrição já consta de um ato da seleção"
    elif admitida.fim and admitida.fim <= agora:
        porque = f"o prazo terminou em {instante(admitida.fim)}"
    else:
        porque = "as inscrições não estão abertas"
    return Possibilidade("cancelar", False, f"Não pode cancelar a inscrição: {porque}.")


def _recorrer(inscricao, *, com_resultado=False, efeito=""):
    if inscricao.status != Inscricao.Status.SUBMETIDA:
        return None
    if efeito:
        # O prazo pode estar aberto, e o comando recusa a inscrição sem efeito (182).
        return Possibilidade(
            "recorrer", False, "Não pode recorrer: a inscrição não está mais em vigor."
        )
    abertos = objetos_recorriveis(inscricao)
    if not abertos:
        return Possibilidade("recorrer", False, "Não há prazo de recurso aberto.")
    por_prazo = {}
    for item in sorted(abertos, key=lambda item: item["fecha_em"]):
        por_prazo.setdefault(item["fecha_em"], []).append(item["rotulo"])
    frase = "; ".join(
        f"até {instante(fecha)}, de {', '.join(rotulos)}" for fecha, rotulos in por_prazo.items()
    )
    # O prazo é o da classificação e das Etapas. Ao lado de um indeferimento, parecia ser dele.
    ressalva = " Não é recurso contra o resultado da convocação." if com_resultado else ""
    return Possibilidade(
        "recorrer",
        True,
        f"Pode recorrer {frase}.{ressalva}",
        min(por_prazo),
        frase,
    )


def _passo_da_convocacao(inscricao, versao, chamada, agora):
    """O próximo passo da página da convocação, lido por ela mesma; `None` sem nada em aberto."""
    if chamada is None or convocacoes.desfecho_de(chamada) is not None:
        return None
    # Local: o portal importa este app para registrar as tentativas.
    from processo_seletivo.portal import atendimento as do_portal
    from processo_seletivo.portal.views import ler_a_convocacao

    lida = ler_a_convocacao(inscricao, versao, chamada, agora=agora)
    lido = lida.como_atender
    if lido.situacao in do_portal.A_FAZER:
        return PassoDaConvocacao(proximo=lido.titulo_do_bloco, devolvidos=_devolvidos(lida))
    if lido.situacao == do_portal.FECHADA:
        return PassoDaConvocacao(encerrada=True)
    # Quem entregou tudo espera a comissão, e o fim do prazo não muda isso.
    if lido.situacao in do_portal.ABERTAS or lido.tudo_recebido:
        return PassoDaConvocacao(aguarda_a_comissao=True)
    return None


def _devolvidos(lida):
    """Os documentos que a comissão devolveu, enviados pelo portal ou entregues no local."""
    itens = ()
    if lida.projecao is not None:
        itens = [item for item in lida.projecao.tarefas_de_documento if item.com_motivo]
    elif lida.a_levar is not None:
        itens = lida.a_levar.pendentes
    return tuple(_devolvido(item.nome, item.motivo) for item in itens)


def _devolvido(nome, motivo):
    motivo = motivo.strip().rstrip(".")
    return f"{nome} ({motivo})" if motivo else nome


#: As três em que uma renúncia válida pode estar: com o Processo terminado, ninguém mais a registra.
_REGISTRO_DA_RENUNCIA = {
    da_renuncia.A_ESPERA: "Falta a comissão registrar.",
    da_renuncia.REGISTRADA: "A comissão já registrou.",
    da_renuncia.SEM_REGISTRO: "O Processo terminou sem o registro da comissão, e nada mais depende "
    "dela.",
}


def _convocacao(chamada, agora, passo=None, *, desfecho=None, situacao_da_renuncia=None):
    if chamada is None:
        return None
    # **Antes do resultado, como no portal**: a renúncia pode vir depois do aceite, e dizer só o
    # aceite faria a equipe responder que a vaga é dela.
    if situacao_da_renuncia is not None:
        return Possibilidade(
            "convocacao",
            False,
            "Foi convocada, e já renunciou à vaga pelo portal. "
            f"{_REGISTRO_DA_RENUNCIA[situacao_da_renuncia]}",
        )
    if desfecho is not None:
        return Possibilidade(
            "convocacao",
            False,
            "Foi convocada, e a convocação já tem resultado registrado: "
            f"{desfecho.get_especie_display().lower()}.",
        )
    if passo is not None and passo.encerrada:
        return Possibilidade(
            "convocacao",
            False,
            "Foi convocada, e o Processo terminou sem resultado registrado: não há mais o que "
            "atender.",
        )
    estado = convocacoes.estado_de(chamada, agora=agora)
    if estado == da_convocacao.CONVOCADO_PRAZO_NAO_INICIADO:
        return Possibilidade(
            "convocacao", False, "Foi convocada, e o prazo ainda não começou: a mensagem não saiu."
        )
    if passo is not None and passo.aguarda_a_comissao:
        return Possibilidade(
            "convocacao",
            False,
            "Está convocada, e nada depende dela agora: o portal manda aguardar a comissão, que "
            "registra o resultado.",
        )
    if estado == da_convocacao.CONVOCADO_VENCIMENTO_DECORRIDO:
        return Possibilidade(
            "convocacao",
            False,
            f"Foi convocada, e o prazo terminou em {instante(chamada.vencimento)}, sem resultado "
            "registrado.",
        )
    falta = f" Próximo passo: {passo.proximo[:1].lower()}{passo.proximo[1:]}." if passo else ""
    if passo is not None and passo.devolvidos:
        falta += f" A comissão devolveu: {'; '.join(passo.devolvidos)}."
    if chamada.vencimento is None:
        return Possibilidade("convocacao", True, f"Está convocada, sem data de vencimento.{falta}")
    return Possibilidade(
        "convocacao",
        True,
        f"Está convocada, e precisa atender até {instante(chamada.vencimento)}.{falta}",
        chamada.vencimento,
    )


_ESTADO_DO_DOCUMENTO = (
    (da_convocacao.ITEM_PENDENTE, "devolvido pela comissão"),
    (da_convocacao.ITEM_RECEBIDO, "enviado, à espera de conferência"),
    (da_convocacao.ITEM_COMPLEMENTADO, "reenviado, à espera de conferência"),
    (da_convocacao.ITEM_CONFORME, "conferido"),
)
#: Os mesmos, depois do resultado: a conferência não vem mais.
_ESTADO_NA_CONCLUIDA = {
    da_convocacao.ITEM_RECEBIDO: "enviado, sem conferência registrada",
    da_convocacao.ITEM_COMPLEMENTADO: "reenviado, sem conferência registrada",
}


def _sem_registro(leitura, *, concluida=False, vencida=False):
    """O que não tem arquivo nem recebimento: só o obrigatório pedido pelo portal é que falta.

    Fora do portal, a ausência quer dizer que a comissão não registrou, e não que a pessoa não levou
    (217, FR-12053). E o que só se pede de quem está na condição não falta a ninguém por si.
    """
    abertos = [i for i in leitura.pedidos if i.estado == da_convocacao.ITEM_A_APRESENTAR]
    exigidos = [i.nome for i in abertos if i.obrigatorio and not i.condicional]
    se_for_o_caso = [i.nome for i in abertos if i.obrigatorio and i.condicional]
    opcionais = [i.nome for i in abertos if not i.obrigatorio]
    falta = (
        "falta enviar"
        if leitura.recebe_arquivo
        else "a entregar no local que o Edital indica, sem recebimento registrado"
    )
    if concluida:
        falta = "não enviado" if leitura.recebe_arquivo else "sem recebimento registrado"
    elif vencida:
        # "Falta enviar" e "a entregar" mandavam a pessoa fazer o que já não cabe.
        falta = (
            "não enviado até o prazo"
            if leitura.recebe_arquivo
            else "sem recebimento registrado até o prazo"
        )
    return [
        f"{rotulo}: {', '.join(nomes)}"
        for rotulo, nomes in (
            (falta, exigidos),
            ("só se for o caso dela, e não enviado", se_for_o_caso),
            ("opcional, e não enviado", opcionais),
        )
        if nomes
    ]


def _documentos(chamada, ditos=(), *, concluida=False, vencida=False):
    """Como está cada documento da convocação, com o motivo que a comissão escreveu.

    `ditos` são os devolvidos que a linha da convocação já traz: repeti-los aqui punha o mesmo
    documento e o mesmo motivo em duas linhas seguidas.
    """
    if chamada is None:
        return None
    leitura = documentos.leitura_da_chamada(chamada)
    if not leitura.pedidos:
        return None
    partes = _sem_registro(leitura, concluida=concluida, vencida=vencida)
    for estado, rotulo in _ESTADO_DO_DOCUMENTO:
        if concluida:
            rotulo = _ESTADO_NA_CONCLUIDA.get(estado, rotulo)
        deles = [
            _com_o_motivo(lido)
            for lido in leitura.pedidos
            if lido.estado == estado and not _ja_dito(lido, ditos)
        ]
        if deles:
            partes.append(f"{rotulo}: {', '.join(deles)}")
    if not partes:
        return None
    falta = any(
        (lido.estado == da_convocacao.ITEM_PENDENTE and not _ja_dito(lido, ditos))
        or (lido.estado == da_convocacao.ITEM_A_APRESENTAR and lido.obrigatorio)
        for lido in leitura.pedidos
    )
    return Possibilidade(
        "documentos",
        not falta and not concluida,
        f"Documentos da convocação — {'; '.join(partes)}.",
    )


def _motivo(lido):
    return lido.conferencia.motivo if lido.conferencia is not None else ""


def _ja_dito(lido, ditos):
    pendente = lido.estado == da_convocacao.ITEM_PENDENTE
    return pendente and _devolvido(lido.nome, _motivo(lido)) in ditos


def _com_o_motivo(lido):
    motivo = _motivo(lido)
    pendente = lido.estado == da_convocacao.ITEM_PENDENTE
    return f"{lido.nome} (motivo: {motivo.rstrip('.')})" if pendente and motivo else lido.nome


def _porque_o_requerimento_fechou(apurado):
    if apurado.fechado_pelo_processo:
        return "o processo seletivo foi encerrado"
    if apurado.inscricao_encerrada:
        return _porque_fechou(*(apurado.fechamento or (suspensao.ENCERRADAS, None)))
    return "o prazo da convocação terminou" if apurado.prazo_decorrido else ""


def _requerimento(inscricao, conteudo, *, com_resultado=False):
    apurado = preencher.apurar(inscricao, conteudo)
    estado = apurado.estado_de_leitura
    if estado == do_requerimento.NAO_APLICAVEL:
        return None
    if estado == do_requerimento.ESTADO_ENVIADO:
        quando = f" em {_dia(apurado.enviado_em)}" if apurado.enviado_em else ""
        return Possibilidade(
            "requerimento", False, f"Já enviou o Requerimento de Matrícula{quando}."
        )
    if porque := _porque_o_requerimento_fechou(apurado):
        return Possibilidade(
            "requerimento", False, f"Não enviou o Requerimento de Matrícula, e não pode: {porque}."
        )
    if com_resultado:
        # Sem a chamada em aberto ele volta a "indisponível", e a frase abaixo negaria a convocação.
        return Possibilidade(
            "requerimento",
            False,
            "Não enviou o Requerimento de Matrícula, e não pode: a convocação já tem resultado "
            "registrado.",
        )
    if estado == do_requerimento.AINDA_INDISPONIVEL:
        return Possibilidade(
            "requerimento", False, "O Requerimento de Matrícula só abre quando ela for convocada."
        )
    return Possibilidade(
        "requerimento",
        True,
        "Pode enviar o Requerimento de Matrícula, e ainda não enviou.",
    )


_NAO_RENUNCIA = {
    da_renuncia.PROCESSO_ENCERRADO: "Não pode renunciar pelo portal: o processo foi encerrado.",
    da_renuncia.DEPOIS_DA_PASSAGEM: "Não pode renunciar pelo portal: os dados já foram para o "
    "setor que formaliza. A desistência se trata com o atendimento.",
    da_renuncia.MENOR_DE_IDADE: "Não pode renunciar pelo portal, por ser menor de idade. A "
    "desistência se trata com o atendimento.",
}


def _renunciar(inscricao, agora):
    admitida = renuncia.admissao(inscricao, agora=agora)
    if not admitida.motivo:
        return Possibilidade("renunciar", True, "Pode renunciar à vaga pelo portal.")
    # Sem convocação, ou com a renúncia desligada no ambiente, o portal nada mostra, e aqui também.
    # A renúncia que já existe é dita na linha da convocação.
    if admitida.motivo not in _NAO_RENUNCIA:
        return None
    return Possibilidade("renunciar", False, _NAO_RENUNCIA[admitida.motivo])


__all__ = ["DaInscricao", "Possibilidade", "instante", "ler"]
