"""As telas da renúncia à vaga pela pessoa convocada (208).

Quatro rotas, e a ordem é a do cuidado que o ato pede, a mesma do cancelamento da inscrição (190):

1. **As consequências** (`renunciar`): o `GET` diz o que muda e o que não muda, e não altera nada; o
   `POST` pede o código. O botão principal é voltar.
2. **A confirmação** (`confirmar`): código, declaração e o botão que nomeia o ato; os três.
3. **A renúncia** (`situacao`): o que já aconteceu e o que falta, com o comprovante.
4. **O comprovante** (`comprovante_em_pdf`), em PDF/A.

**O que a pessoa leu viaja com ela** (FR-11226): a assinatura das convocações mostradas vai no
formulário e volta ao comando. Se a comissão registrou algo entre a leitura e o botão, a
confirmação é recusada, e as consequências são lidas de novo.

A tela não é fronteira de segurança: o comando confere tudo sob trava
(`convocacao/application/renuncia.py`).
"""

from contextlib import nullcontext

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.apoio.application import tentativas
from processo_seletivo.apoio.domain.nomes import RENUNCIAR
from processo_seletivo.convocacao.application import liberacao, mensagens_da_renuncia
from processo_seletivo.convocacao.application import renuncia as nucleo
from processo_seletivo.convocacao.domain import nomes
from processo_seletivo.convocacao.models import RenunciaAVaga
from processo_seletivo.identidade.application import confirmacao
from processo_seletivo.inscricoes.domain.autenticidade import codigo_de_verificacao_da_renuncia
from processo_seletivo.inscricoes.infrastructure import comprovante_pdf
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.portal import identidade as identidade_do_candidato
from processo_seletivo.portal import situacao_da_renuncia, views
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada, resposta_privada
from processo_seletivo.unidades.application import identificacao

#: O que a pessoa leu nas consequências, à espera da confirmação. Por inscrição, como o motivo do
#: cancelamento: duas abas com duas inscrições não trocam uma pela outra.
CHAVE_DO_QUE_LEU = "portal_renuncia_leitura:{}"
#: Se o servidor de correio aceitou o recibo (`True`) ou não (`False`). Ausente, noutra sessão, a
#: página nada diz dele (UX-2910).
CHAVE_DO_RECIBO = "portal_renuncia_recibo:{}"
RECIBO = {True: "ENVIADO", False: "NAO_SAIU"}
OUTRO_CODIGO = "Enviamos outro código. Use o mais recente."

NADA_REGISTRADO = "Nada foi registrado."
FALTA = {
    confirmacao.SEM_CIENCIA: "Marque a declaração para confirmar a renúncia.",
    confirmacao.SEM_CODIGO: "Digite o código que enviamos para o seu e-mail.",
}


def oferta(registro, *, agora):
    """O que a página da convocação oferece no fim, ou `None` quando nada (FR-11210 a FR-11214).

    Com a chave desligada não consulta nada: é a situação de produção até a liberação.
    """
    if not liberacao.ligada():
        return None
    admitida = nucleo.admissao(registro, agora=agora)
    return admitida if admitida.admitida or admitida.orienta else None


def _da_titular(request, inscricao_id):
    """A inscrição, a identidade e a versão vigente — 404 para quem não é a titular (FR-11215)."""
    return views._inscricao_do_titular(request, inscricao_id)


def _para_a_convocacao(registro):
    return redirect(reverse("portal:convocacao", args=[registro.id]))


def _para_a_renuncia(registro):
    return redirect(reverse("portal:renuncia", args=[registro.id]))


def _contexto(request, registro, versao):
    """O que identifica a inscrição nas três telas."""
    perfil = views._perfil_legivel(views._perfil_do_conteudo(versao.content, registro.profile_id))
    return {
        "inscricao": registro,
        "selecao": views._selecao(versao),
        "perfil_da_inscricao": perfil["nome"],
        "curso": perfil["nome"] or "este curso",
        "atendimento": identificacao.da_unidade(registro.edital.institution_scope).canal(),
        **views._mensagens(request),
    }


def _oculto(email):
    """`ma•••@ex.br`: o bastante para a pessoa reconhecer a caixa, e não para outra anotá-la."""
    nome, _, dominio = (email or "").partition("@")
    return f"{nome[:2]}•••@{dominio}" if dominio else ""


def _outras_inscricoes(registro, conteudo):
    """As outras inscrições enviadas da pessoa no mesmo Edital, pelo nome do curso (FR-11221)."""
    outras = Inscricao.objects.filter(
        edital_id=registro.edital_id,
        identity_subject=registro.identity_subject,
        status=Inscricao.Status.SUBMETIDA,
    ).exclude(pk=registro.pk)
    return [
        {
            "curso": views._perfil_legivel(views._perfil_do_conteudo(conteudo, o.profile_id))[
                "nome"
            ],
            "protocolo": o.protocolo,
        }
        for o in outras.order_by("created_at", "id")
    ]


def _nao_admitida(request, registro, admitida):
    """Quem já renunciou vê a renúncia; os outros voltam à convocação, com a frase do motivo."""
    if nucleo.valida(registro.pk) is not None:
        return _para_a_renuncia(registro)
    try:
        # Só o `POST`: abrir a página fora do prazo não é tentar renunciar.
        with (
            tentativas.observar(RENUNCIAR, inscricao=registro)
            if request.method == "POST"
            else nullcontext()
        ):
            nucleo.recusar(admitida)
    except DomainError as recusa:
        views._recusar(request, recusa.detail)
    return _para_a_convocacao(registro)


@require_http_methods(["GET", "POST"])
@resposta_privada
def renunciar(request, inscricao_id):
    """As consequências, antes de qualquer efeito (FR-11220). O `POST` só pede o código."""
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, _identidade, versao = _da_titular(request, inscricao_id)
    admitida = nucleo.admissao(registro, agora=timezone.now())
    if not admitida.admitida:
        return _nao_admitida(request, registro, admitida)
    mudou = False
    if request.method == "POST":
        if request.POST.get("leitura") == admitida.assinatura:
            request.session[CHAVE_DO_QUE_LEU.format(registro.id)] = admitida.assinatura
            return _pedir_codigo(request, registro)
        mudou = True
    principal = confirmacao.principal_da_conta(
        identidade_do_candidato.identidade_autenticada(request)
    )
    convocacoes = nucleo.convocacoes_para_a_leitura(registro, admitida, versao.content)
    listas = nucleo.listas_da_inscricao(registro, versao.content)
    return render(
        request,
        "portal/renunciar.html",
        {
            "convocacoes": convocacoes,
            "aceitas": [c for c in convocacoes if c["aceita_em"]],
            "em_aberto": [c for c in convocacoes if not c["aceita_em"]],
            **_contexto(request, registro, versao),
            "listas": listas,
            # Convocada em todas, a linha das listas repetiria a das convocações, palavra por
            # palavra. Com uma convocação só, a das convocações não aparece, e a das listas fica.
            "listas_a_parte": len(convocacoes) < 2
            or not set(listas) <= {c["lista"] for c in convocacoes},
            "outras": _outras_inscricoes(registro, versao.content),
            "leitura": admitida.assinatura,
            "email": _oculto(principal.email_como_informado if principal else ""),
            "mudou": mudou,
        },
        status=409 if mudou else 200,
    )


def _pedir_codigo(request, registro):
    """Pede o código e leva à confirmação, dizendo o que aconteceu com o pedido."""
    conta = identidade_do_candidato.identidade_autenticada(request)
    try:
        recibo = nucleo.pedir_codigo(conta=conta, inscricao=registro, origem=views._origem(request))
    except DomainError as recusa:
        views._recusar(request, recusa.detail)
        return _para_a_convocacao(registro)
    if recibo.bloqueio is not None:
        views._recusar(
            request,
            views._explicar_o_teto(recibo.bloqueio)
            if recibo.bloqueio.e_teto
            else "Acabamos de enviar um código para o seu e-mail. Use o mais recente, ou peça "
            f"outro daqui a {views._em_minutos(recibo.bloqueio.segundos)}.",
        )
    elif request.POST.get("outro"):
        views._avisar(request, OUTRO_CODIGO)
    return redirect(reverse("portal:confirmar-renuncia", args=[registro.id]))


@require_http_methods(["GET", "POST"])
@resposta_privada
def confirmar(request, inscricao_id):
    """A confirmação: código, declaração e botão — os três, ou nada (FR-11223)."""
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, identidade, versao = _da_titular(request, inscricao_id)
    chave = CHAVE_DO_QUE_LEU.format(registro.id)
    conta = identidade_do_candidato.identidade_autenticada(request)
    principal = confirmacao.principal_da_conta(conta)
    falha = ""
    if request.method == "GET":
        # No `POST` quem recusa é o comando, sob trava; aqui é só não oferecer o que não vale.
        admitida = nucleo.admissao(registro, agora=timezone.now())
        if not admitida.admitida:
            return _nao_admitida(request, registro, admitida)
        if chave not in request.session:
            return redirect(reverse("portal:renunciar-a-vaga", args=[registro.id]))
    else:
        try:
            with tentativas.observar(RENUNCIAR, inscricao=registro):
                desfecho = nucleo.renunciar(
                    identidade=identidade,
                    conta=conta,
                    inscricao=registro,
                    codigo=request.POST.get("codigo", ""),
                    ciente=request.POST.get("ciente") == "sim",
                    assinatura=request.session.get(chave, ""),
                    # **A mesma chave enquanto a situação lida for a mesma**: o duplo clique cai na
                    # mesma reserva, e a renúncia nova depois de uma sem efeito nasce de outra
                    # leitura.
                    idempotency_key=_chave_do_ato(registro),
                    correlation_id=getattr(request, "correlation_id", ""),
                    ao_concluir=lambda ato: _enviar_recibo(request, ato),
                )
        except DomainError as recusa:
            if recusa.status == 404:
                raise
            views._recusar(request, recusa.detail)
            if recusa.code == nomes.RENUNCIA_SITUACAO_MUDOU:
                request.session.pop(chave, None)
                return redirect(reverse("portal:renunciar-a-vaga", args=[registro.id]))
            return _para_a_convocacao(registro)
        if desfecho.recusa:
            tentativas.recusada(RENUNCIAR, desfecho.recusa, inscricao=registro)
        if desfecho.renuncia is not None:
            request.session.pop(chave, None)
            return _para_a_renuncia(registro)
        motivo = FALTA.get(desfecho.recusa) or views._recusa_do_codigo(
            principal.email_canonico, nucleo.FINALIDADE, alvo=registro.id
        )
        falha = f"{motivo} {NADA_REGISTRADO}"
    return render(
        request,
        "portal/renunciar_confirmar.html",
        {
            **_contexto(request, registro, versao),
            "email": principal.email_como_informado if principal else "",
            "validade": views.VALIDADE_EM_MINUTOS,
            "declaracao": nucleo.declaracao_de(registro, versao.content),
            "leitura": request.session.get(chave, ""),
            "falha": falha,
        },
        status=422 if falha else 200,
    )


def _chave_do_ato(registro):
    """Uma chave por renúncia possível: conta as que já existiram nesta inscrição."""
    anteriores = RenunciaAVaga.objects.filter(inscricao=registro, sem_efeito__isnull=False).count()
    return f"renuncia-{registro.id}-{anteriores}"


def _enviar_recibo(request, ato):
    """O recibo a toda credencial, depois do commit; a página diz se o correio o aceitou."""
    aceitas = mensagens_da_renuncia.enviar_recibo(
        ato, endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes"))
    )
    request.session[CHAVE_DO_RECIBO.format(ato.pk)] = bool(aceitas)


def _identificacao(ato):
    """O Perfil e as listas que a renúncia alcança, lidos do ato e da versão que ele cita.

    **Uma leitura só para a tela e para o comprovante** (UX-2907, D-017): da versão vigente, uma
    Retificação que renomeasse o Perfil faria os dois identificarem a mesma vaga de dois jeitos.
    """
    return {
        "perfil": mensagens_da_renuncia.curso_da(ato),
        "listas": nucleo.listas_da_inscricao(
            ato.inscricao, ato.versao_vigente.content, chamadas=[a["lista"] for a in ato.alcancadas]
        ),
    }


def dados_da_tela(request, renuncia):
    """O que a composição da renúncia válida mostra, na página dela e na da convocação."""
    if renuncia is None or not renuncia.valida:
        return {}
    enviado = request.session.get(CHAVE_DO_RECIBO.format(renuncia.ato.pk))
    return {**_identificacao(renuncia.ato), "recibo": RECIBO.get(enviado, "")}


@require_http_methods(["GET"])
@resposta_privada
def situacao(request, inscricao_id):
    """A renúncia e a situação dela: confirmada, registrada, ou sem efeito (FR-11231, FR-11235)."""
    if (ao_acesso := views._ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, _identidade, versao = _da_titular(request, inscricao_id)
    renuncia = situacao_da_renuncia.da_inscricao(registro)
    if renuncia is None:
        return _para_a_convocacao(registro)
    return render(
        request,
        "portal/renuncia.html",
        {
            **_contexto(request, registro, versao),
            "renuncia": renuncia,
            "prazo_da_convocacao": (_prazo_da_convocacao(registro) if renuncia.sem_efeito else ""),
            "dados_da_renuncia": dados_da_tela(request, renuncia),
        },
    )


def _prazo_da_convocacao(registro):
    """O prazo da convocação que voltou a valer, com as frases que a página dela já usa."""
    from processo_seletivo.convocacao.application.selectors import vigentes_por_inscricao
    from processo_seletivo.portal import obrigacoes

    chamada = vigentes_por_inscricao([registro.id]).get(registro.id)
    if chamada is None or chamada.vencimento is None:
        return ""
    if chamada.vencimento <= timezone.now():
        return obrigacoes.frase_do_prazo_decorrido(chamada.vencimento)
    return f"O prazo desta convocação vai {obrigacoes.ate(chamada.vencimento)}."


def dados_do_comprovante(request, ato):
    """Os fatos do comprovante, lidos do ato e da versão que ele cita, sem relógio (D-017)."""
    registro, versao = ato.inscricao, ato.versao_vigente
    selecao = views._selecao(versao)
    vaga = _identificacao(ato)
    return {
        "unidade": views._unidade_da_versao(versao),
        "protocolo": ato.protocolo,
        "codigo_de_verificacao": codigo_de_verificacao_da_renuncia(ato),
        "endereco": request.build_absolute_uri(reverse("portal:vitrine")),
        "declaracao": ato.declaracao,
        "campos": [
            ("Processo Seletivo", f"{selecao['processo_titulo']} ({selecao['processo_codigo']})"),
            ("Edital", f"{selecao['numero']}/{selecao['ano']}"),
            ("Perfil de Vaga", vaga["perfil"]),
            ("Listas alcançadas", "; ".join(vaga["listas"])),
            ("Candidato", registro.nome),
            ("Inscrição", registro.protocolo),
            ("Convocação", f"{ato.chamada.chamada}ª chamada"),
            ("Renúncia confirmada em", comprovante_pdf.instante(ato.confirmada_em)),
        ],
    }


@require_http_methods(["GET"])
def comprovante_em_pdf(request, inscricao_id, renuncia_id):
    """O comprovante de renúncia como arquivo, para guardar (FR-11240).

    Pelo identificador do ato, e não "o da inscrição": a renúncia tornada sem efeito continua tendo
    o comprovante dela, e a seguinte tem outro.
    """
    registro, _identidade, _versao = _da_titular(request, inscricao_id)
    ato = (
        RenunciaAVaga.objects.filter(pk=renuncia_id, inscricao=registro)
        .select_related("inscricao__edital", "chamada", "versao_vigente__source_publication")
        .first()
    )
    if ato is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    arquivo = comprovante_pdf.render_comprovante_de_renuncia_pdf(dados_do_comprovante(request, ato))
    resposta = HttpResponse(arquivo, content_type="application/pdf")
    resposta["Content-Disposition"] = f'attachment; filename="Renuncia {ato.protocolo}.pdf"'
    return marcar_como_privada(resposta)
