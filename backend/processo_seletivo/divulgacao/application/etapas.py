"""Prévia e confirmação do resultado da verificação, com a mesma trava do julgamento."""

from dataclasses import dataclass
from datetime import timedelta
from hashlib import sha256

from django.utils import timezone
from django.utils.dateparse import parse_datetime

from processo_seletivo.agendamento.application.leitura import (
    agenda_da_etapa,
    publicacao,
    vigentes_da_agenda,
)
from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.classificacao.domain.nomes import edital_por_extenso
from processo_seletivo.divulgacao.infrastructure.documento_da_etapa import render_pdf
from processo_seletivo.divulgacao.models import DesfechoPublicadoDaEtapa, PublicacaoDaEtapa
from processo_seletivo.editais.domain.etapas import eventos_do_resultado, vinculo_do_evento
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application.contexto_do_ato import contexto_do_ato
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.recursos.application.selectors import (
    reavaliacoes_pendentes,
    recursos_pendentes_da_etapa,
)
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import canonical_sha256
from processo_seletivo.shared.idempotency import finish, reserve

PERMISSAO = "resultado:publicar"
PRELIMINAR = PublicacaoDaEtapa.Natureza.PRELIMINAR
DEFINITIVA = PublicacaoDaEtapa.Natureza.DEFINITIVA
DESFECHOS = {
    "HABILITADA": "Permanece na reserva",
    "RETIRADA_DA_RESERVA": "Segue apenas na ampla concorrência",
    "ELIMINADA": "Eliminada do processo seletivo",
}


def _recusar(codigo, mensagem, status=422):
    raise DomainError(codigo, mensagem, status)


def vigente(edital, etapa_id):
    return PublicacaoDaEtapa.objects.filter(
        edital=edital, etapa_id=etapa_id, sucessora__isnull=True
    ).first()


@dataclass(frozen=True)
class Previa:
    versao: object
    etapa: dict
    convocacao: object
    anterior: PublicacaoDaEtapa | None
    linhas: list
    periodo_de_recurso: tuple
    assinatura: str


#: A quem o prazo da preliminar corrigida se aplica (185, FR-8716, D-008). A correção não reabre o
#: recurso de quem ela só republica, e o documento que anuncia o prazo precisa dizer isso: sem a
#: frase, quem nada mudou lê um prazo aberto, recorre e é recusado.
PRAZO_DA_CORRECAO = (
    "O prazo vale para as inscrições cujo resultado esta correção alterou; "
    "as demais mantêm o prazo da publicação anterior."
)


def eventos_sem_ato(edital_id, conteudo):
    """As identidades dos Eventos da publicação própria da Etapa cujo ato ainda não existe (225).

    **Só o vínculo da `185` sabe do ato** (FR-12751): `stageResult` diz a Etapa e o papel. Nos
    demais Eventos, o cronograma não tem como saber, e continua lendo só as datas. O período de
    recurso aguarda o resultado preliminar, que é o ato que o abre.

    Sem Evento vinculado, nenhuma consulta; com ele, duas, qualquer que seja o número de Eventos.
    """
    vinculos = {
        str(evento.get("id")): vinculo
        for evento in conteudo.get("schedule") or []
        if (vinculo := vinculo_do_evento(evento)) is not None
    }
    if not vinculos:
        return frozenset()
    from processo_seletivo.agendamento.domain.nomes import PUBLICACAO
    from processo_seletivo.agendamento.models import AtoDaAgenda

    praticados = {
        (str(etapa), natureza)
        for etapa, natureza in PublicacaoDaEtapa.objects.filter(edital_id=edital_id).values_list(
            "etapa_id", "natureza"
        )
    }
    praticados |= {(etapa, "RECURSO") for etapa, natureza in praticados if natureza == "PRELIMINAR"}
    praticados |= {
        (str(etapa), "CONVOCACAO")
        for etapa in AtoDaAgenda.objects.filter(
            edital_id=edital_id, especie=PUBLICACAO
        ).values_list("agenda__etapa_id", flat=True)
    }
    return frozenset(evento for evento, vinculo in vinculos.items() if vinculo not in praticados)


def janela_de_recurso(ato):
    """`(abre, fecha)` do recurso contra o desfecho divulgado pela preliminar (185, FR-8705).

    **Abre no início do período publicado, e não antes.** A preliminar pode sair antes do período
    de recurso do Cronograma, e abrir na publicação daria um prazo mais longo que o publicado no
    Edital. Atrasada, ela abre na publicação, e o fim já foi deslocado pelo mesmo atraso, na
    confirmação — o prazo efetivo do candidato nunca é menor que o publicado. O início é lido da
    versão que o ato citou, e não da vigente: uma Retificação posterior não reabre ato praticado.
    """
    conteudo = ato.versao.content
    evento = eventos_do_resultado(conteudo, ato.etapa_id).get("RECURSO") or {}
    inicio = parse_datetime(evento.get("startAt") or "")
    abre = max(ato.publicado_em, inicio) if inicio else ato.publicado_em
    return abre, ato.recurso_ate


def _periodo_de_recurso(conteudo, etapa):
    # O Evento do recurso é o marcado com esta Etapa (185, D-001), lido da versão que rege o ato.
    evento = eventos_do_resultado(conteudo, etapa["id"]).get("RECURSO") or {}
    inicio = parse_datetime(evento.get("startAt") or "")
    fim = parse_datetime(evento.get("endAt") or "")
    if inicio is None or fim is None or fim <= inicio:
        _recusar("etapa_sem_periodo_recursal", "Confira o período de recurso no Cronograma.")
    return inicio, fim


def _projetar(edital, etapa_id, versao, anterior):
    """As linhas do ato: quem a convocação chamou, com o Resultado vigente de cada um.

    **A sucessora relê a agenda vigente, e não só as linhas da anterior.** Quem foi chamado por ato
    individual depois da preliminar — a remarcação que acrescenta a inscrição esquecida — tem
    Resultado na Etapa, e a definitiva que o deixasse de fora nunca mais conferiria com os
    Resultados vigentes: a classificação do recorte ficaria presa em `definitiva_da_etapa
    _desatualizada`, sem ato que a corrigisse. Ninguém que a anterior listou sai da lista, e a
    convocação citada continua a da cadeia, que é a que o gatilho exige.
    """
    agenda = agenda_da_etapa(edital, etapa_id)
    if anterior:
        convocacao = anterior.convocacao
        inscricoes = [linha.inscricao for linha in anterior.linhas.select_related("inscricao")]
    else:
        convocacao = publicacao(agenda)
        if not convocacao:
            _recusar(
                "etapa_sem_convocacao",
                "Falta publicar a agenda desta Etapa, que é o que convoca cada pessoa. Quem conduz "
                "a seleção a monta e publica pela distribuição da Etapa.",
            )
        inscricoes = []
    ja_listadas = {inscricao.pk for inscricao in inscricoes}
    for horario in vigentes_da_agenda(agenda) if agenda is not None else []:
        if horario.inscricao.pk not in ja_listadas:
            inscricoes.append(horario.inscricao)
            ja_listadas.add(horario.inscricao.pk)
    if not inscricoes:
        _recusar("etapa_sem_convocados", "A Etapa precisa ter inscrições convocadas.")
    resultados = {
        resultado.inscricao_id: resultado
        for resultado in ResultadoEtapa.vigentes.filter(
            etapa_id=etapa_id, inscricao_id__in=[inscricao.id for inscricao in inscricoes]
        )
    }
    perfis = {str(perfil["id"]): perfil["name"] for perfil in versao.content.get("profiles") or []}
    linhas = []
    for inscricao in sorted(inscricoes, key=lambda item: (item.protocolo, str(item.pk))):
        resultado = resultados.get(inscricao.pk)
        if resultado is None:
            _recusar("etapa_com_resultado_pendente", "Há inscrições convocadas sem desfecho.")
        linhas.append(
            DesfechoPublicadoDaEtapa(
                resultado=resultado,
                inscricao=inscricao,
                protocolo=inscricao.protocolo,
                perfil=perfis.get(str(inscricao.profile_id), ""),
                desfecho=resultado.consequencia,
            )
        )
    return convocacao, linhas


def preparar(edital, etapa_id, natureza, *, agora):
    if edital.status != Edital.Status.PUBLICADO:
        _recusar("edital_inativo", "O Edital precisa estar publicado e em andamento.")
    versao = effective_version(edital_id=edital.pk, at=agora)
    conteudo = versao.content if versao else {}
    etapa = next(
        (item for item in conteudo.get("stages") or [] if str(item["id"]) == str(etapa_id)), {}
    )
    if etapa.get("ownResultPublication") is not True:
        _recusar("etapa_sem_publicacao_propria", "A Etapa não prevê publicação própria.", 404)
    if natureza not in PublicacaoDaEtapa.Natureza.values:
        _recusar("natureza_da_etapa_invalida", "Escolha a natureza do resultado.")
    anterior = vigente(edital, etapa_id)
    if natureza == DEFINITIVA:
        if anterior is None:
            _recusar("recurso_da_etapa_em_curso", "Aguarde o encerramento do prazo de recurso.")
        if anterior.recurso_ate and anterior.recurso_ate >= agora:
            fim = timezone.localtime(anterior.recurso_ate)
            _recusar(
                "recurso_da_etapa_em_curso",
                f"Aguarde o encerramento do prazo de recurso, em {fim:%d/%m/%Y} às {fim:%H:%M}.",
            )
        if recursos_pendentes_da_etapa(edital=edital, etapa_id=etapa_id) or reavaliacoes_pendentes(
            edital, etapa_id=etapa_id
        ):
            _recusar(
                "recurso_da_etapa_pendente", "Conclua os julgamentos e as reavaliações da Etapa."
            )
    elif anterior and anterior.natureza == DEFINITIVA:
        _recusar("natureza_da_etapa_regride", "A publicação vigente já é definitiva.")
    periodo = _periodo_de_recurso(conteudo, etapa)
    convocacao, linhas = _projetar(edital, etapa_id, versao, anterior)
    assinatura = canonical_sha256(
        {
            "versao": str(versao.pk),
            "etapa": str(etapa_id),
            "natureza": natureza,
            "convocacao": str(convocacao.pk),
            "anterior": str(anterior.pk) if anterior else "",
            "resultados": [str(linha.resultado_id) for linha in linhas],
        }
    )
    return Previa(versao, etapa, convocacao, anterior, linhas, periodo, assinatura)


def publicar(*, actor, edital_id, etapa_id, natureza, autoridade, assinatura, chave, motivo=""):
    require_permission(actor, PERMISSAO, edital_id=edital_id)
    motivo = motivo.strip()
    with command_context() as agora:
        edital = Edital.objects.filter(
            pk=edital_id, institution_scope=actor.institution_scope
        ).first()
        if edital is None:
            _recusar("edital_nao_encontrado", "Edital não encontrado.", 404)
        ProcessoSeletivo.objects.select_for_update().get(pk=edital.processo_id)
        edital.refresh_from_db(fields=["status"])
        reserva = reserve(
            actor=actor,
            operation=f"etapa:publicar:{edital_id}:{etapa_id}",
            key=chave,
            payload={
                "natureza": natureza,
                "autoridade": str(autoridade),
                "assinatura": assinatura,
                "motivo": motivo,
            },
        )
        if reserva.result_id:
            return PublicacaoDaEtapa.objects.get(pk=reserva.result_id)
        previa = preparar(edital, etapa_id, natureza, agora=agora)
        if previa.assinatura != assinatura:
            _recusar("publication_preview_stale", "Confira novamente a prévia da Etapa.", 409)
        if previa.anterior and previa.anterior.natureza == natureza and not motivo:
            _recusar("etapa_motivo_obrigatorio", "Informe o motivo da correção.")

        inicio, fim = previa.periodo_de_recurso
        recurso_ate = None
        # O início do prazo, como a interposição o grava (`janela_de_recurso`): o do período
        # publicado, ou a publicação, quando ela atrasa. O documento oficial o diz (185, FR-8705).
        recurso_de = max(agora, inicio) if natureza == PRELIMINAR else None
        if natureza == PRELIMINAR:
            recurso_ate = fim + max(agora - inicio, timedelta())
            if previa.anterior and previa.anterior.recurso_ate:
                recurso_ate = max(recurso_ate, previa.anterior.recurso_ate)
        contexto = contexto_do_ato(edital, autoridade, agora)
        signatario = contexto.autoridade
        cabecalho = {
            "titulo": PublicacaoDaEtapa.Natureza(natureza).label,
            "edital": edital_por_extenso(previa.versao.content, edital),
            "etapa": previa.etapa["name"],
            "publicado_em": agora.isoformat(),
            "prazo": recurso_ate.isoformat() if recurso_ate else "",
            "prazo_de": recurso_de.isoformat() if recurso_de else "",
            "prazo_da_correcao": PRAZO_DA_CORRECAO
            if natureza == PRELIMINAR and previa.anterior
            else "",
            "motivo": motivo,
            "signatario_nome": signatario.nome,
            "signatario_cargo": signatario.cargo,
            "signatario_ato_de_nomeacao": signatario.ato_de_nomeacao,
            "unidade": {"cabecalho": list(contexto.unidade.cabecalho)},
        }
        documento = render_pdf(
            cabecalho,
            [(linha.protocolo, linha.perfil, DESFECHOS[linha.desfecho]) for linha in previa.linhas],
        )
        ato = PublicacaoDaEtapa.objects.create(
            edital=edital,
            etapa_id=etapa_id,
            versao=previa.versao,
            convocacao=previa.convocacao,
            natureza=natureza,
            anterior=previa.anterior,
            motivo_da_sucessao=motivo,
            recurso_ate=recurso_ate,
            publicado_por=actor.subject,
            publicado_em=agora,
            signatario_id=signatario.pk,
            signatario_nome=signatario.nome,
            signatario_cargo=signatario.cargo,
            documento=documento,
            documento_hash=sha256(documento).hexdigest(),
        )
        for linha in previa.linhas:
            linha.publicacao = ato
        DesfechoPublicadoDaEtapa.objects.bulk_create(previa.linhas)
        auditar(
            actor=actor,
            permissao=PERMISSAO,
            operation="etapa:publicar",
            aggregate=ato,
            now=agora,
            correlation_id=f"etapa-{etapa_id}",
            reason=f"{natureza} · {len(previa.linhas)} inscrições",
            idempotency_key=chave,
        )
        finish(reserva, ato, 201)
        return ato
