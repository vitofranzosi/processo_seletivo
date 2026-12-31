"""O aviso da convocação publicada: um por pessoa, nascido com a publicação (214, US2).

**A oitava porta que grava aviso, e nenhuma linha que envie.** Quem confirma a publicação, ou o
registro dela, leu antes quantas pessoas seriam avisadas (FR-11831), e é essa a decisão humana que
a FR-084 da `010` pede. O despacho da `066` envia, fora da requisição, e relê a convocação antes.

**A falha do aviso nunca é falha da publicação** (FR-11833). Tudo aqui corre num ponto de
salvamento: o que quebrar desfaz só os avisos, vai ao log sem dado pessoal, e fica dito na
comunicação.

**Antes da comunicação, e não depois**: ela é append-only, e guarda no `INSERT` o que houve com o
aviso dela (FR-11848). O aviso não a cita — cita a convocação —, e por isso pode nascer primeiro.
"""

import logging
from types import SimpleNamespace
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.urls import reverse

from processo_seletivo.avisos.domain import convocacao as texto
from processo_seletivo.avisos.domain import nomes as avisos
from processo_seletivo.convocacao.domain import nomes, o_que_fazer, prazo
from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.convocacao.domain.prazo_apresentado import apresentar
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital
from processo_seletivo.shared import correio

logger = logging.getLogger("processo_seletivo.convocacao")

ATO_REENVIAR = "convocacao:reenviar_aviso"
NAO_REENVIAVEL = "aviso_nao_reenviavel"

# --- O que o despacho encontra antes de enviar (FR-11836) ----------------------------------------
CORRIGIDA = "convocação corrigida depois do aviso"
COM_RESULTADO = "convocação com resultado"
RENUNCIOU = "renúncia à vaga à espera de registro"
VENCIDA = "prazo encerrado"
PROCESSO_ENCERRADO = "Processo encerrado ou cancelado"
EDITAL_CANCELADO = "Edital cancelado"


def avisar(
    convocacoes,
    *,
    edital,
    referencia,
    endereco_do_portal,
    agora,
    actor,
    idempotency_key,
    correlation_id,
    publicacao=None,
):
    """Grava o aviso de cada convocação e devolve `({id: situação}, contagens)`.

    `publicacao` é o ato do GPS que convoca, ou `None` no registro da publicação externa. Quem chama
    detém a trava do Processo, e é ela que garante um aviso só por convocação (D-007).
    """
    from processo_seletivo.avisos.application.comando import envio_habilitado

    convocacoes = list(convocacoes)
    if not envio_habilitado():
        return {c.id: nomes.AVISO_DESLIGADO for c in convocacoes}, _contagens()
    try:
        with transaction.atomic():
            return _avisar(
                convocacoes,
                edital=edital,
                referencia=referencia,
                endereco_do_portal=endereco_do_portal,
                agora=agora,
                actor=actor,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
                publicacao=publicacao,
            )
    except Exception:  # noqa: BLE001 — a publicação não depende do aviso (FR-11833)
        logger.exception("Os avisos desta publicação de convocados não foram criados.")
        return (
            {c.id: nomes.AVISO_FALHOU for c in convocacoes},
            _contagens(falhas=len(convocacoes)),
        )


def frase_da_trilha(contagens):
    """*" Avisos por e-mail: 5 na fila, 1 sem endereço."*, ou vazio sem aviso (FR-11894)."""
    if not contagens or not any(contagens.values()):
        return ""
    partes = [f"{contagens['criados'] - contagens['semEndereco']} na fila"]
    if contagens["semEndereco"]:
        partes.append(f"{contagens['semEndereco']} sem endereço")
    if contagens["falhas"]:
        partes.append(f"{contagens['falhas']} não criado(s) por falha")
    return f" Avisos por e-mail: {', '.join(partes)}."


def _contagens(criados=0, sem_endereco=0, falhas=0):
    return {"criados": criados, "semEndereco": sem_endereco, "falhas": falhas}


def _avisar(convocacoes, *, edital, referencia, agora, actor, idempotency_key, correlation_id, **k):
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso

    situacoes = {c.id: nomes.AVISO_DISPENSADO for c in convocacoes}
    escolhidas = _a_avisar(convocacoes, referencia=referencia)
    contexto = _Contexto(escolhidas, edital=edital, referencia=referencia, agora=agora, **k)
    pares = []
    for convocacao in escolhidas:
        try:
            assunto, corpo = contexto.compor(convocacao)
        except Exception:  # noqa: BLE001 — o texto de uma pessoa não tira o aviso das outras
            logger.exception("O texto de um aviso de convocação não se compôs.")
            situacoes[convocacao.id] = nomes.AVISO_FALHOU
            continue
        situacoes[convocacao.id] = nomes.AVISO_CRIADO
        pares.append(
            (
                Aviso(
                    edital=edital,
                    institution_scope=edital.institution_scope,
                    origem=avisos.CONVOCACAO,
                    motivo=avisos.PRIMEIRO_AVISO,
                    perfil_id=convocacao.perfil_id,
                    marco_id=convocacao.marco_id,
                    lista_id=convocacao.lista_id,
                    referencia_da_publicacao=referencia,
                    assunto=assunto,
                    corpo=corpo,
                    solicitado_por=actor.subject,
                    solicitado_em=agora,
                    idempotency_key=idempotency_key,
                    correlation_id=correlation_id,
                ),
                convocacao,
            )
        )
    Aviso.objects.bulk_create(aviso for aviso, _ in pares)
    # **Sem endereço, o aviso nasce assim mesmo**, com ele vazio: a pessoa aparece como *sem
    # endereço*, e não some da conta de quem conduz.
    DestinatarioDoAviso.objects.bulk_create(
        DestinatarioDoAviso(
            aviso=aviso,
            inscricao=convocacao.inscricao,
            convocacao=convocacao,
            elegibilidade=avisos.ELEGIVEL,
            endereco=contexto.enderecos.get(convocacao.inscricao_id, ""),
        )
        for aviso, convocacao in pares
    )
    return situacoes, _contagens(
        criados=len(pares),
        sem_endereco=sum(1 for _, c in pares if not contexto.enderecos.get(c.inscricao_id)),
        falhas=sum(1 for situacao in situacoes.values() if situacao == nomes.AVISO_FALHOU),
    )


def _a_avisar(convocacoes, *, referencia):
    """Um primeiro aviso por convocação, e uma mensagem por inscrição em cada publicação (FR-11834).

    A correção registrada com a mesma referência não conta como a mesma publicação: ela substitui o
    que a pessoa leu, e calá-la deixaria valendo um prazo que caiu.
    """
    from processo_seletivo.avisos.models import DestinatarioDoAviso
    from processo_seletivo.convocacao.application.selectors import a_que_vale

    anteriores = DestinatarioDoAviso.objects.filter(
        aviso__origem=avisos.CONVOCACAO, inscricao_id__in=[c.inscricao_id for c in convocacoes]
    ).values_list("convocacao_id", "inscricao_id", "aviso__referencia_da_publicacao")
    avisadas = {convocacao for convocacao, _, _ in anteriores}
    pela_publicacao = {inscricao for _, inscricao, dita in anteriores if dita == referencia}
    por_inscricao = {}
    for convocacao in sorted(convocacoes, key=lambda c: (c.criado_em, c.id), reverse=True):
        if convocacao.id in avisadas:
            continue
        corrige = convocacao.convocacao_anterior_id in avisadas
        if convocacao.inscricao_id in pela_publicacao and not corrige:
            continue
        por_inscricao.setdefault(convocacao.inscricao_id, []).append(convocacao)
    # **A que a página mostra**: a mesma escolha de `vigentes_por_inscricao`.
    escolhidas = {
        (a_que_vale(delas) if delas[1:] else delas[0]).id for delas in por_inscricao.values()
    }
    return [c for c in convocacoes if c.id in escolhidas]


class _Contexto:
    """O que todos os textos do gesto leem, em consultas de número fixo."""

    def __init__(self, convocacoes, *, edital, referencia, agora, endereco_do_portal, publicacao):
        from processo_seletivo.convocacao.application.forma_de_atender import das_convocacoes
        from processo_seletivo.convocacao.application.resposta import respostas_das
        from processo_seletivo.convocacao.models import Convocacao
        from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes
        from processo_seletivo.publicacoes.application.selectors import effective_version
        from processo_seletivo.unidades.application import identificacao

        self.edital, self.agora = edital, agora
        self.portal = endereco_do_portal
        self.fuso = ZoneInfo(settings.TIME_ZONE)
        self.instituicao = identificacao.SIGLA_DA_INSTITUICAO
        self.conteudo = effective_version(edital_id=edital.id, at=agora).content or {}
        self.unidade = atendimento_do_edital.do_edital(edital, conteudo=self.conteudo)
        self.oficial = self._oficial(referencia, publicacao)
        # Assina a carta quem assina a publicação que convoca; sem ela, a unidade (231, D-003).
        self.assina = (
            assinatura_de(publicacao.signatario_nome, publicacao.signatario_cargo)
            if publicacao is not None
            else None
        )
        self.enderecos = enderecos_das_inscricoes([c.inscricao for c in convocacoes])
        self.respostas = respostas_das(convocacoes)
        # Com a leitura de cada pessoa: o título diz o que falta a ela, como a página (217).
        self.atendimentos = das_convocacoes(
            convocacoes,
            leituras={r.documentos.chamada_id: r.documentos for r in self.respostas.values()},
        )
        # A cadeia inteira de quem corrige: a comunicada pode não ser a imediatamente anterior.
        corrigem = [c.inscricao_id for c in convocacoes if c.convocacao_anterior_id]
        self.da_cadeia = (
            {
                c.id: c
                for c in Convocacao.objects.filter(inscricao_id__in=corrigem).prefetch_related(
                    "comunicacoes"
                )
            }
            if corrigem
            else {}
        )

    def _oficial(self, referencia, publicacao):
        if publicacao is None:
            return f"A convocação oficial está publicada em {referencia.rstrip('.')}."
        from processo_seletivo.convocacao.domain import publicacao as dominio

        quando = apresentar(publicacao.publicado_em, self.agora, self.fuso).data
        endereco = urljoin(self.portal or "", reverse("portal:convocados", args=[publicacao.id]))
        return (
            f"A convocação oficial é a {dominio.titulo(publicacao.numero)}, de {quando}: {endereco}"
        )

    def compor(self, convocacao):
        from processo_seletivo.convocacao.application.comunicar import link_da_convocacao

        atendimento = self.unidade.canal()
        correcao = self._correcao(convocacao)
        return texto.compor(
            instituicao=self.instituicao,
            assinatura=self.unidade.rotulo,
            edital=f"Edital {self.edital.number}/{self.edital.year}",
            curso=curso_do_perfil(self.conteudo, convocacao.perfil_id),
            processo=self.conteudo.get("processoTitle") or "",
            passo=passo_no_email(
                self.respostas[convocacao.id],
                self.atendimentos[convocacao.id].a_dizer,
                conteudo=self.conteudo,
                vencimento=convocacao.vencimento,
                atendimento=atendimento,
                fuso=self.fuso,
            ),
            prazo=self._prazo(convocacao.vencimento),
            link=link_da_convocacao(self.portal, convocacao.inscricao_id),
            oficial=self.oficial,
            atendimento=atendimento,
            correcao=correcao,
            carta=carta_de(
                convocacao.especie,
                conteudo=self.conteudo,
                nome=convocacao.inscricao.nome,
                assina=self.assina,
            ),
        )

    def _prazo(self, vencimento):
        return apresentar(vencimento, self.agora, self.fuso) if vencimento else None

    def _correcao(self, convocacao):
        """A última comunicada da cadeia, ou `None`: sem ela, a pessoa nada leu antes (FR-11840)."""
        elo = self.da_cadeia.get(convocacao.convocacao_anterior_id)
        while elo is not None:
            enviadas = [c for c in elo.comunicacoes.all() if c.enviado_em is not None]
            if enviadas:
                ultima = max(enviadas, key=lambda c: c.enviado_em)
                break
            elo = self.da_cadeia.get(elo.convocacao_anterior_id)
        else:
            return None
        if ultima.referencia_da_publicacao:
            anterior = f"A informação publicada em {ultima.referencia_da_publicacao.rstrip('.')}"
        else:
            quando = apresentar(ultima.enviado_em, self.agora, self.fuso)
            anterior = f"A mensagem enviada em {quando.data_e_hora}"
        # Em minutos: o segundo que o banco guarda não é mudança para quem lê.
        mudou = _minuto(elo.vencimento) != _minuto(convocacao.vencimento)
        return texto.Correcao(
            anterior=anterior,
            prazo_anterior=self._prazo(elo.vencimento) if mudou else None,
            ja_enviou=self.respostas[convocacao.id].enviou,
            devolvido=self.respostas[convocacao.id].documentos.ha_devolvido,
        )


def curso_do_perfil(conteudo, perfil_id):
    perfis = (conteudo or {}).get("profiles") or []
    return next((p.get("name") or "" for p in perfis if str(p.get("id")) == str(perfil_id)), "")


def assinatura_de(nome, cargo):
    """O nome e o cargo, um por linha; a autoridade pode ter só o cargo (060)."""
    return tuple(linha for linha in (nome, cargo) if linha) or None


def carta_de(especie, *, conteudo, nome, assina):
    """A carta da espécie, ou `None` na chamada para regularizar (231, FR-13300, D-001)."""
    from processo_seletivo.requerimentos.domain.disponibilidade import momento_declarado

    if especie not in nomes.ESPECIES_QUE_CELEBRAM:
        return None
    return texto.Carta(
        seguinte=especie == nomes.SUPLENCIA,
        primeiro_nome=texto.primeiro_nome(nome),
        assina=assina,
        requerimento=bool(momento_declarado(conteudo)),
    )


def _minuto(instante):
    return instante.replace(second=0, microsecond=0) if instante else None


def passo_no_email(resposta, orientacao, *, conteudo, vencimento, atendimento, fuso):
    """O próximo passo, com o título da página e **sem as contagens do dia** (FR-11837).

    O e-mail fica na caixa: *"enviar 3 documentos"* seria falso depois do primeiro envio.
    """
    if orientacao is not None and orientacao.tipo == da_orientacao.NADA_A_FAZER:
        return texto.Passo(
            da_orientacao.NAO_PRECISA_FAZER_NADA,
            ("A comissão registra o resultado, que aparece na sua convocação.",),
            nada=True,
        )
    do_portal = _passo_do_portal(resposta)
    if orientacao is not None:
        return _com_a_orientacao(
            do_portal, orientacao, vencimento=vencimento, fuso=fuso, resposta=resposta
        )
    if do_portal is not None:
        return do_portal
    if resposta.documentos.entrega_registrada:
        # A correção chega também a quem já entregou tudo no local (217, FR-12065).
        return texto.Passo(
            o_que_fazer.AGUARDAR_O_RESULTADO,
            ("A comissão já recebeu os seus documentos. Não falta nada seu.",),
            nada=True,
        )
    from processo_seletivo.portal.atendimento import trechos_do_edital

    if trechos_do_edital(conteudo):
        return texto.Passo(
            o_que_fazer.VER_NO_EDITAL,
            (
                "Esta convocação não pede envio pelo portal. Veja na sua convocação o que o Edital "
                "diz.",
            ),
        )
    a_quem = f" Fale com {atendimento}." if atendimento else ""
    return texto.Passo(
        o_que_fazer.PERGUNTAR, (f"Esta convocação não pede envio pelo portal.{a_quem}",)
    )


def _passo_do_portal(resposta):
    # O que não se envia por aqui não é passo do portal (217, FR-12057): só o Requerimento fica.
    pedidos = resposta.documentos.pedidos if resposta.documentos.recebe_arquivo else []
    devidos = [
        lido
        for lido in pedidos
        if lido.obrigatorio and lido.estado in (nomes.ITEM_A_APRESENTAR, nomes.ITEM_PENDENTE)
    ]
    requerimento = resposta.requerimento.falta_na_chamada
    if devidos and requerimento:
        return texto.Passo(
            "Enviar documentos e preencher o Requerimento de Matrícula",
            (
                "Esta convocação pede documentos e o Requerimento de Matrícula, que você envia "
                "pela sua área do candidato.",
            ),
        )
    if devidos:
        condicional = all(lido.condicional for lido in devidos)
        return texto.Passo(
            "Enviar documentos" + (o_que_fazer.SE_FOR_O_SEU_CASO if condicional else ""),
            (
                "Esta convocação pede documentos, que você envia pela sua área do candidato."
                + (f" {o_que_fazer.SE_NAO_FOR_O_SEU_CASO}" if condicional else ""),
            ),
        )
    if requerimento:
        return texto.Passo(
            o_que_fazer.PREENCHER_E_ENVIAR,
            (
                "Esta convocação pede o Requerimento de Matrícula, que você preenche pela sua "
                "área do candidato.",
            ),
        )
    if resposta.requerimento.pedido_na_chamada or any(lido.obrigatorio for lido in pedidos):
        return texto.Passo(
            o_que_fazer.AGUARDAR_A_ANALISE,
            (
                "O que esta convocação pede pelo portal você já enviou. A comissão ainda vai "
                "concluir a análise.",
            ),
        )
    if pedidos:
        return texto.Passo(
            o_que_fazer.NADA_OBRIGATORIO,
            (
                "Esta convocação só pede documento opcional, que você pode enviar pela sua área do "
                "candidato.",
            ),
        )
    return None


def _com_a_orientacao(do_portal, orientacao, *, vencimento, fuso, resposta):
    """Onde e quando no e-mail; o que levar, na página (FR-11876)."""
    todas = da_orientacao.linhas(orientacao, vencimento=vencimento, fuso=fuso)
    curtas = [f"{rotulo}: {dito}" for rotulo, dito in todas if rotulo in ("Quando", "Onde")]
    if not resposta.documentos.recebe_arquivo and resposta.documentos.pedidos:
        # A lista é a do Edital, e fica na página: nome de documento não vai ao e-mail (217).
        mais = ("A lista dos documentos e as instruções estão na sua convocação.",)
    elif len(curtas) < len(todas):
        mais = ("O que levar e as outras instruções estão na sua convocação.",)
    else:
        mais = ()
    titulo = da_orientacao.titulo(orientacao)
    ha_tarefa = do_portal is not None and do_portal.titulo not in (
        o_que_fazer.AGUARDAR_A_ANALISE,
        o_que_fazer.NADA_OBRIGATORIO,
    )
    linhas = ("\n".join(curtas),) if curtas else ()
    if ha_tarefa:
        # A tarefa primeiro, como na página: o ato não dispensa o envio (FR-11883).
        return texto.Passo(
            do_portal.titulo,
            (
                *do_portal.paragrafos,
                f"Além do envio pelo portal: {titulo.rstrip('.')}.",
                *linhas,
                *mais,
            ),
        )
    antes = do_portal.paragrafos if do_portal is not None else ()
    return texto.Passo(titulo, (*linhas, *mais, *antes))


# --- O e-mail, antes de confirmar (231, FR-13320, FR-13321) --------------------------------------

#: O que só existe depois do ato, ou é de cada pessoa, dito como lugar marcado.
NOME_NA_CONFERENCIA = "[primeiro nome]"
ASSINA_NA_CONFERENCIA = "[quem assinar a publicação]"
OFICIAL_NA_CONFERENCIA = "A convocação oficial é a publicação que este ato vai fazer: [o link dela]"
SEM_INSCRICAO = "00000000-0000-0000-0000-000000000000"


def previa_dos_avisos(
    *, edital, versao, inscricoes, vencimento, agora, orientacao, especie, assina, portal
):
    """Os avisos que a publicação criaria agora, **sem criar nenhum**, pela composição do envio.

    Um item por texto distinto, como `previa_das_mensagens`: o que muda de uma pessoa para outra é o
    que a chamada pede. Lê o que a convocação **pediria**; o que a pessoa já tenha enviado noutra
    chamada só o envio sabe.
    """
    from processo_seletivo.convocacao.application.comunicar import link_da_convocacao
    from processo_seletivo.convocacao.application.documentos import recebe_arquivo
    from processo_seletivo.convocacao.domain import documentos as do_documento
    from processo_seletivo.convocacao.domain import resposta as dominio
    from processo_seletivo.editais.domain.documentos import (
        NA_CONVOCACAO,
        aplicabilidade,
        condicao_de,
    )
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.requerimentos.domain import nomes as do_requerimento
    from processo_seletivo.requerimentos.domain.disponibilidade import momento_declarado
    from processo_seletivo.unidades.application import identificacao

    conteudo, fuso = versao.content or {}, ZoneInfo(settings.TIME_ZONE)
    unidade = atendimento_do_edital.do_edital(edital)
    momento = momento_declarado(conteudo)
    requerimento = dominio.Requerimento(
        exigido=bool(momento), pedido_na_chamada=momento == do_requerimento.NA_CONVOCACAO
    )
    # Uma composição por Perfil e Modalidade, que é o que muda o pedido, e não uma por pessoa.
    concorrencias = {}
    for inscricao, *concorrencia in Inscricao.objects.filter(id__in=list(inscricoes)).values_list(
        "id", "profile_id", "modality_id"
    ):
        concorrencias.setdefault(tuple(concorrencia), []).append(str(inscricao))
    grupos = {}
    for (perfil, modalidade), quem in concorrencias.items():
        pedidos = [
            SimpleNamespace(
                obrigatorio=veredito.situacao == do_documento.OBRIGATORIO,
                condicional=condicao_de(veredito.requisito) is not None,
                estado=nomes.ITEM_A_APRESENTAR,
            )
            for veredito in aplicabilidade(
                conteudo,
                profile_id=str(perfil),
                modality_id=None if modalidade is None else str(modalidade),
                momento=NA_CONVOCACAO,
            )
            if veredito.situacao != do_documento.NAO_SE_APLICA
        ]
        documentos = SimpleNamespace(
            pedidos=pedidos,
            recebe_arquivo=recebe_arquivo(versao, perfil),
            entrega_registrada=False,
        )
        composto = texto.compor(
            instituicao=identificacao.SIGLA_DA_INSTITUICAO,
            assinatura=unidade.rotulo,
            edital=f"Edital {edital.number}/{edital.year}",
            curso=curso_do_perfil(conteudo, perfil),
            processo=conteudo.get("processoTitle") or "",
            passo=passo_no_email(
                SimpleNamespace(documentos=documentos, requerimento=requerimento),
                orientacao,
                conteudo=conteudo,
                vencimento=vencimento,
                atendimento=unidade.canal(),
                fuso=fuso,
            ),
            prazo=apresentar(vencimento, agora, fuso) if vencimento else None,
            link=link_da_convocacao(portal, SEM_INSCRICAO),
            oficial=OFICIAL_NA_CONFERENCIA,
            atendimento=unidade.canal(),
            carta=carta_de(
                especie, conteudo=conteudo, nome="", assina=assina or (ASSINA_NA_CONFERENCIA,)
            ),
        )
        grupos.setdefault(composto, []).extend(quem)
    return [_na_conferencia(*composto, quem) for composto, quem in grupos.items()]


def _na_conferencia(assunto, corpo, inscricoes):
    """O texto como sai do despacho, com o nome por preencher, e o HTML dele."""
    from processo_seletivo.avisos.domain.mensagem import para_a_pessoa

    assunto, corpo = para_a_pessoa(assunto=assunto, corpo=corpo, nome_do_candidato="")
    if corpo.startswith(correio.TITULOS_DA_CARTA):
        corpo = f"{NOME_NA_CONFERENCIA},\n\n{corpo}"
    return {
        "assunto": assunto,
        "corpo": corpo,
        "html": correio.html_do_aviso(assunto=assunto, corpo=corpo, e_convocacao=True),
        "inscricoes": inscricoes,
    }


# --- Quantas pessoas, antes de confirmar (FR-11831) ----------------------------------------------


def previsao(inscricoes):
    """`{"ligado", "com_endereco", "sem_endereco": [nomes]}`, para a tela dizer antes do botão."""
    return _previsao(_com_endereco(inscricoes))


def previsao_de_cada(inscricoes):
    """`{id da inscrição: previsão}`, em duas consultas: a dos cartões, que avisam uma por vez."""
    return {par[0].id: _previsao([par]) for par in _com_endereco(inscricoes)}


def _com_endereco(inscricoes):
    from processo_seletivo.identidade.application.endereco import enderecos_das_inscricoes
    from processo_seletivo.inscricoes.models import Inscricao

    lidas = list(Inscricao.objects.filter(id__in={str(i) for i in inscricoes}))
    enderecos = enderecos_das_inscricoes(lidas)
    return [(inscricao, enderecos[inscricao.id]) for inscricao in lidas]


def _previsao(pares):
    from processo_seletivo.avisos.application.comando import envio_habilitado

    return {
        "ligado": envio_habilitado(),
        "com_endereco": sum(1 for _, endereco in pares if endereco),
        "sem_endereco": sorted(i.nome or i.protocolo for i, endereco in pares if not endereco),
    }


# --- Antes de cada tentativa (FR-11836) ----------------------------------------------------------


def motivo_para_nao_enviar(destinatario, *, agora):
    """Por que o aviso não deve sair agora, ou `""`. O despacho a chama sob a trava do aviso."""
    return _por_que_nao_avisar(destinatario.convocacao_id, agora=agora)


def certame_parado(edital):
    """O que tira do certame inteiro a razão de avisar, ou `""`: ninguém vai conferir mais nada.

    **O Edital encerrado não para**: a convocação segue pela validade do processo seletivo (187).
    """
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    if edital.processo.status in PROCESSO_FINAL:
        return PROCESSO_ENCERRADO
    return EDITAL_CANCELADO if edital.status == edital.Status.CANCELADO else ""


def _por_que_nao_avisar(convocacao_id, *, agora):
    from processo_seletivo.convocacao.application.renuncia import valida
    from processo_seletivo.convocacao.application.selectors import desfecho_de, envio_de
    from processo_seletivo.convocacao.models import Convocacao

    convocacao = (
        Convocacao.objects.select_related("edital__processo")
        .prefetch_related("desfechos", "comunicacoes", "sucessoras")
        .get(pk=convocacao_id)
    )
    if convocacao.sucessoras.all():
        return CORRIGIDA
    if desfecho_de(convocacao) is not None:
        return COM_RESULTADO
    if valida(convocacao.inscricao_id) is not None:
        return RENUNCIOU
    if parado := certame_parado(convocacao.edital):
        return parado
    if prazo.decorrido(
        vencimento=convocacao.vencimento, enviado_em=envio_de(convocacao), agora=agora
    ):
        return VENCIDA
    return ""


# --- O reenvio, pessoa a pessoa (FR-11843) -------------------------------------------------------


def reenviar(
    *,
    actor,
    processo_id,
    convocacao_id,
    endereco_do_portal,
    idempotency_key,
    correlation_id,
    justificativa="",
):
    """Reenvia o aviso que não saiu, com o mesmo texto, ou cria o que não chegou a nascer.

    A porta, a trava, a chave ligada e o Processo em curso são as de todo aviso
    (`comando_de_aviso`), com a base de quem conduz a convocação. O aceito não se reenvia por aqui;
    o de resultado indeterminado pode ter saído, e pede justificativa.
    """
    from processo_seletivo.avaliacoes.application.trilha import auditar
    from processo_seletivo.avisos.application.comando import comando_de_aviso
    from processo_seletivo.convocacao.application.situacao_dos_avisos import dos_avisos
    from processo_seletivo.convocacao.models import Convocacao
    from processo_seletivo.shared.api.problems import DomainError
    from processo_seletivo.shared.idempotency import finish_batch

    justificativa = (justificativa or "").strip()
    with comando_de_aviso(
        actor=actor,
        processo_id=processo_id,
        origem=avisos.CONVOCACAO,
        operation=ATO_REENVIAR,
        payload={"convocacao": str(convocacao_id), "justificativa": justificativa},
        idempotency_key=idempotency_key,
    ) as ctx:
        if ctx.repetido:
            return ctx.desfecho_anterior
        convocacao = (
            Convocacao.objects.filter(id=convocacao_id, edital__processo_id=processo_id)
            .select_related("edital", "inscricao", "orientacao")
            .prefetch_related("comunicacoes")
            .first()
        )
        if convocacao is None:
            raise DomainError("convocacao_nao_encontrada", "Convocação não encontrada.", 404)
        situacao = dos_avisos([convocacao], agora=ctx.now).get(convocacao.id)
        if situacao is None or not situacao.reenviavel:
            raise DomainError(
                NAO_REENVIAVEL,
                "Este aviso não se reenvia: "
                + (situacao.frase if situacao is not None else "a convocação não tem aviso."),
                409,
            )
        impedimento = _por_que_nao_avisar(convocacao.id, agora=ctx.now)
        if impedimento:
            raise DomainError(
                NAO_REENVIAVEL, f"Este aviso não se reenvia mais: {impedimento}.", 409
            )
        if situacao.indeterminado and not justificativa:
            raise DomainError(
                avisos.AVISO_JUSTIFICATIVA_OBRIGATORIA,
                "Este aviso pode ter saído. Diga por que enviar de novo.",
                422,
                campo="justificativa",
            )
        novo = (
            _repetir(
                situacao.destinatario,
                convocacao,
                justificativa=justificativa if situacao.indeterminado else "",
                actor=actor,
                agora=ctx.now,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
            if situacao.destinatario is not None
            else _criar_o_que_faltou(
                convocacao,
                endereco_do_portal=endereco_do_portal,
                actor=actor,
                agora=ctx.now,
                idempotency_key=idempotency_key,
                correlation_id=correlation_id,
            )
        )
        auditar(
            actor=actor,
            permissao=ctx.base.permissao,
            operation=avisos.OPERACAO_CONFIRMAR,
            aggregate=novo,
            now=ctx.now,
            correlation_id=correlation_id,
            reason=(
                f"Aviso da convocação {convocacao.id} reenviado; o anterior {situacao.frase}"
                + (f" Justificativa: {justificativa}" if situacao.indeterminado else "")
            ),
            idempotency_key=idempotency_key,
        )
        declarado = {"aviso": str(novo.id), "convocacao": str(convocacao.id)}
        finish_batch(ctx.reserva, 201, declarado)
        return declarado


def _repetir(
    destinatario, convocacao, *, justificativa, actor, agora, idempotency_key, correlation_id
):
    """O mesmo texto, no endereço de agora (FR-11843)."""
    from processo_seletivo.avisos.models import Aviso, DestinatarioDoAviso
    from processo_seletivo.identidade.application.endereco import endereco_da_inscricao

    anterior = destinatario.aviso
    novo = Aviso.objects.create(
        edital=anterior.edital,
        institution_scope=anterior.institution_scope,
        origem=anterior.origem,
        motivo=avisos.REENVIO_JUSTIFICADO if justificativa else avisos.REENVIO_DE_FALHAS,
        aviso_anterior=anterior,
        justificativa=justificativa,
        perfil_id=anterior.perfil_id,
        marco_id=anterior.marco_id,
        lista_id=anterior.lista_id,
        referencia_da_publicacao=anterior.referencia_da_publicacao,
        assunto=anterior.assunto,
        corpo=anterior.corpo,
        solicitado_por=actor.subject,
        solicitado_em=agora,
        idempotency_key=idempotency_key,
        correlation_id=correlation_id,
    )
    DestinatarioDoAviso.objects.create(
        aviso=novo,
        inscricao=convocacao.inscricao,
        convocacao=convocacao,
        elegibilidade=avisos.ELEGIVEL,
        endereco=endereco_da_inscricao(convocacao.inscricao),
    )
    return novo


def _criar_o_que_faltou(convocacao, *, endereco_do_portal, **k):
    """O aviso cujo texto não se montou na publicação (`FALHOU`): a mesma montagem, de novo."""
    from processo_seletivo.avisos.models import Aviso
    from processo_seletivo.convocacao.models import ConvocacaoPublicada
    from processo_seletivo.shared.api.problems import DomainError

    ultima = max(
        (c for c in convocacao.comunicacoes.all() if c.enviado_em is not None),
        key=lambda c: c.enviado_em,
    )
    vinculo = (
        ConvocacaoPublicada.objects.filter(
            comunicacao=ultima, efeito=ConvocacaoPublicada.Efeito.CONVOCA
        )
        .select_related("publicacao")
        .first()
    )
    situacoes, _ = avisar(
        [convocacao],
        edital=convocacao.edital,
        referencia=ultima.referencia_da_publicacao,
        endereco_do_portal=endereco_do_portal,
        publicacao=vinculo.publicacao if vinculo is not None else None,
        **k,
    )
    if situacoes[convocacao.id] != nomes.AVISO_CRIADO:
        raise DomainError(
            NAO_REENVIAVEL, "A mensagem continua sem poder ser montada. Tente mais tarde.", 409
        )
    return Aviso.objects.get(destinatarios__convocacao=convocacao, origem=avisos.CONVOCACAO)


__all__ = [
    "avisar",
    "certame_parado",
    "frase_da_trilha",
    "motivo_para_nao_enviar",
    "passo_no_email",
    "previa_dos_avisos",
    "previsao",
    "previsao_de_cada",
    "reenviar",
]
