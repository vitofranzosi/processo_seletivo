"""A tela que reprograma o Cronograma do rascunho (244, entrega 1A).

**Opcional e isolada**: quem não a abre usa a composição como sempre. Nenhuma rotina existente mudou
por ela; a conta é a dos modelos do GPS, e a gravação é a do passo Cronograma (`_gravar_etapa`), com
os Eventos do rascunho e só as datas trocadas. Montar aqui uma segunda lista de coleções seria o
defeito que `replace_draft` pune calado: o que não se reenvia é apagado.

**Nada se guarda entre os passos.** O formulário leva a partida com que a prévia foi calculada; o
servidor refaz a conta e reconhece como ajuste manual o que difere dela (D-004). Só gravar escreve.
"""

from datetime import date

from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_http_methods

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import reprogramacao as regra
from processo_seletivo.editais.domain.referencia import ancora_aceitavel
from processo_seletivo.interface import forms, identidade
from processo_seletivo.interface.importacao import _porteiro
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada
from processo_seletivo.shared.tempo import ZONA

OPERACAO = "REPROGRAMAR_CRONOGRAMA"
FALTA_A_DATA = "Informe uma data válida entre 2000 e 2100, como 02/03/2027."


def _lida(valor):
    """A data do texto, sem a janela: é para o que a página devolve, e não para o que se digita.

    A data atual do rascunho pode estar fora de 2000 a 2100, e tomá-la por ausente faria os ajustes
    manuais sumirem calados.
    """
    try:
        return date.fromisoformat((valor or "").strip())
    except ValueError:
        return None


def _data(valor):
    lida = _lida(valor)
    return lida if lida is not None and ancora_aceitavel(lida) else None


def _da_tabela(post, eventos, campo_do_inicio, campo_do_termino):
    """`{id: (início, término)}` dos Eventos que a tabela enviou e que continuam no rascunho.

    O que ganhou ou perdeu o término desde a prévia fica de fora: a linha dela não o descreve mais.
    Sem a janela: quem recusa a data fora dela, na linha, é `regra.problema`.
    """
    lidas = {}
    for evento in eventos:
        chave = str(evento["id"])
        tem_termino = evento.get("endAt") is not None
        if (
            f"{campo_do_inicio}-{chave}" not in post
            or (f"{campo_do_termino}-{chave}" in post) != tem_termino
        ):
            continue
        lidas[chave] = (
            _lida(post.get(f"{campo_do_inicio}-{chave}")),
            _lida(post.get(f"{campo_do_termino}-{chave}")) if tem_termino else None,
        )
    return lidas


def _a_mao(post, eventos, digitadas):
    """Os Eventos cuja data a pessoa mudou depois da última conta (D-004, FR-14618).

    A conta se refaz sobre as datas que a prévia mostrou como atuais, e não sobre as de agora: se
    outra pessoa gravou no meio, comparar com as de agora chamaria de ajuste o que ninguém ajustou.
    """
    de, para = _lida(post.get("calculada_de")), _data(post.get("calculada_para"))
    mostradas = {
        chave: datas
        for chave, datas in _da_tabela(post, eventos, "atual-inicio", "atual-termino").items()
        # Data ilegível só chega aqui por envio adulterado: a linha sai da comparação.
        if None not in (datas if f"atual-termino-{chave}" in post else datas[:1])
    }
    if de is None or para is None or not mostradas:
        return set()
    da_previa = regra.com_as_datas(
        [evento for evento in eventos if str(evento["id"]) in mostradas], mostradas
    )
    conta = regra.calcular(da_previa, de=de, para=para)
    return {chave for chave, datas in digitadas.items() if datas != conta.get(chave)}


def _calcular(post, eventos, *, corrigida, para, com_ajustes=True):
    """A prévia sobre o rascunho de agora, com os ajustes manuais por cima da conta."""
    de = corrigida or regra.dia(regra.partida(eventos)["startAt"])
    digitadas = _da_tabela(post, eventos, "inicio", "termino")
    a_mao = _a_mao(post, eventos, digitadas) if com_ajustes else set()
    datas = regra.calcular(eventos, de=de, para=para)
    datas.update({chave: digitadas[chave] for chave in a_mao})
    return {"datas": datas, "a_mao": a_mao, "de": de, "para": para}


def _linhas(eventos, datas, a_mao, *, edital):
    hoje = timezone.now().astimezone(ZONA).date()
    inicios = [datas[str(evento["id"])][0] for evento in eventos]
    distantes = regra.distantes(inicios) if all(inicios) else set()
    linhas = []
    for posicao, evento in enumerate(eventos):
        chave = str(evento["id"])
        inicio, termino = datas[chave]
        recusa = regra.problema(evento, inicio, termino)
        linhas.append(
            {
                "id": chave,
                "descricao": evento.get("description") or evento.get("type") or "Evento",
                "inicio_atual": evento["startAt"].astimezone(ZONA),
                "termino_atual": (
                    evento["endAt"].astimezone(ZONA) if evento.get("endAt") is not None else None
                ),
                "dia_do_inicio_atual": regra.dia_da_semana(regra.dia(evento["startAt"])),
                "dia_do_termino_atual": regra.dia_da_semana(regra.dia(evento.get("endAt"))),
                "inicio": inicio,
                "termino": termino,
                "dia_do_inicio": regra.dia_da_semana(inicio),
                "dia_do_termino": regra.dia_da_semana(termino),
                "a_mao": chave in a_mao,
                "recusa": recusa,
                "marcas": (
                    regra.marcas(
                        inicio, termino, hoje=hoje, ano=edital.year, distante=posicao in distantes
                    )
                    if not recusa
                    else []
                ),
            }
        )
    return linhas


def _extracoes_do_sorteio(edital):
    """Quando são as extrações que o rascunho declara: elas não andam (FR-14617)."""
    conteudo = edital_snapshot(edital)
    metodos = [conteudo.get("drawMethod")]
    for perfil in conteudo.get("profiles") or []:
        metodos += [m.get("drawMethod") for m in perfil.get("classificationMilestones") or []]
    instantes = {
        instante.astimezone(ZONA)
        for metodo in metodos
        if isinstance(metodo, dict)
        and (instante := parse_datetime(str(metodo.get("occurrenceAt") or ""))) is not None
        and instante.tzinfo is not None
    }
    return sorted(instantes)


def _sintese(dias, linhas):
    semanas = abs(dias) // 7 if dias and dias % 7 == 0 else None
    return {
        "dias": abs(dias),
        "para_tras": dias < 0,
        "semanas": semanas,
        "a_conferir": sum(1 for linha in linhas if linha["marcas"] or linha["recusa"]),
        "a_mao": sum(1 for linha in linhas if linha["a_mao"]),
    }


def _longe_demais(evento):
    quando = (evento.get("endAt") or evento["startAt"]).astimezone(ZONA)
    return (
        f"O Evento «{evento.get('description') or evento.get('type')}» está em "
        f"{quando.day:02d}/{quando.month:02d}/{quando.year:04d}, longe demais para a conta. "
        "Corrija a data dele no Cronograma e volte."
    )


def _cronograma(edital):
    return reverse("interface:compor-etapa", args=[edital.id, "cronograma"])


@require_http_methods(["GET", "POST"])
def reprogramar(request, edital_id):
    try:
        return _reprogramar(request, edital_id)
    except regra.ForaDoCalendario as exc:
        _, edital = _porteiro(request, edital_id, exige_vazio=False)
        eventos = forms.eventos_persistidos(edital)
        return _tela(request, edital, eventos, aviso=_longe_demais(exc.evento), status=422)


def _reprogramar(request, edital_id):
    ator, edital = _porteiro(request, edital_id, exige_vazio=False)
    if ator is None:
        return identidade.pedir_identificacao(request)
    eventos = forms.eventos_persistidos(edital)
    if not eventos:
        return redirect(_cronograma(edital))
    if request.method == "GET":
        return _tela(request, edital, eventos)

    post = request.POST
    suspeita = regra.partida_suspeita(eventos)
    para = _data(post.get("para"))
    corrige = suspeita and post.get("origem") == "corrigida"
    corrigida = _data(post.get("corrigida")) if corrige else None
    erros = {}
    if para is None:
        erros["para"] = FALTA_A_DATA
    if suspeita and post.get("origem") not in ("certa", "corrigida"):
        erros["origem"] = "Diga se a data atual está certa ou informe a correta."
    elif corrige and corrigida is None:
        erros["corrigida"] = FALTA_A_DATA
    if erros:
        # A prévia que já estava na tela continua nela, com os ajustes (SC-7953).
        de, ate = _lida(post.get("calculada_de")), _data(post.get("calculada_para"))
        previa = _calcular(post, eventos, corrigida=de, para=ate) if de and ate else None
        return _tela(request, edital, eventos, previa=previa, erros=erros, status=422)
    previa = _calcular(
        post, eventos, corrigida=corrigida, para=para, com_ajustes=post.get("acao") != "recalcular"
    )
    if post.get("acao") != "gravar":
        return _tela(request, edital, eventos, previa=previa)
    if post.get("revisao") != str(edital.revision):
        return _tela(request, edital, eventos, previa=previa, aviso="revisao", status=409)
    if (post.get("calculada_de"), post.get("calculada_para")) != (
        previa["de"].isoformat(),
        para.isoformat(),
    ):
        # A partida mudou depois da conta: a tabela não mostrava o que se ia gravar (FR-14623).
        return _tela(request, edital, eventos, previa=previa, aviso="partida", status=409)
    datas = previa["datas"]
    if any(regra.problema(evento, *datas[str(evento["id"])]) for evento in eventos):
        return _tela(request, edital, eventos, previa=previa, aviso="recusa", status=422)
    if datas == regra.atuais(eventos):
        return _tela(request, edital, eventos, previa=previa, aviso="nada")
    try:
        _gravar(request, ator, edital, eventos, previa, corrigida=corrigida)
    except DomainError as exc:
        # Outra gravação passou entre a leitura e esta: a prévia volta sobre o rascunho de agora.
        _, edital = _porteiro(request, edital_id, exige_vazio=False)
        eventos = forms.eventos_persistidos(edital)
        if not eventos:
            return redirect(_cronograma(edital))
        return _tela(
            request,
            edital,
            eventos,
            previa=_calcular(post, eventos, corrigida=corrigida, para=para),
            aviso="revisao" if exc.code == "stale_revision" else exc.detail,
            status=409,
        )
    # `salvo=cronograma` é a confirmação de sempre daquele passo, e apaga o preenchimento dele que o
    # navegador guardou: oferecê-lo de volta traria as datas antigas (FR-14622).
    return redirect(f"{_cronograma(edital)}?salvo=cronograma")


@transaction.atomic
def _gravar(request, ator, edital, eventos, previa, *, corrigida):
    """As datas e o registro, juntos ou nenhum (FR-14625).

    Pela gravação do passo Cronograma, sem tocá-la: para `replace_draft`, reprogramar é o mesmo que
    alguém ter digitado as datas nos cartões.
    """
    from processo_seletivo.interface.views import _gravar_etapa

    anterior, datas = edital.revision, previa["datas"]
    _gravar_etapa(request, ator, edital, "cronograma", regra.com_as_datas(eventos, datas))
    edital.refresh_from_db()
    detalhe = regra.registro(
        eventos, datas, corrigida=corrigida, para=previa["para"], a_mao=previa["a_mao"]
    )
    de = date.fromisoformat(detalhe["partida"]["de"])
    record_event(
        actor=ator,
        permission="edital:elaborar",
        operation=OPERACAO,
        aggregate=edital,
        now=timezone.now(),
        correlation_id=request.correlation_id,
        previous_state=edital.status,
        previous_revision=anterior,
        reason=(
            f"Cronograma reprogramado — «{detalhe['partida']['descricao'][:120]}» de "
            f"{de:%d/%m/%Y} para {datas[detalhe['partida']['evento']][0]:%d/%m/%Y}"
        ),
        detalhe=detalhe,
    )


def _vizinho(eventos, alvo):
    """O Evento ao lado da partida, para a tela mostrar as duas datas em choque."""
    posicao = eventos.index(alvo)
    lado = posicao - 1 if posicao else min(1, len(eventos) - 1)
    return eventos[lado]


def _tela(request, edital, eventos, *, previa=None, aviso="", erros=None, status=200):
    alvo = regra.partida(eventos)
    atual = regra.dia(alvo["startAt"])
    suspeita = regra.partida_suspeita(eventos)
    contexto = {
        "edital": edital,
        "voltar": _cronograma(edital),
        "partida": alvo,
        "da_inscricao": bool(alvo.get("isRegistrationPeriod")),
        "atual": atual,
        "dia_atual": regra.dia_da_semana(atual),
        "suspeita": suspeita,
        "vizinho": _vizinho(eventos, alvo) if suspeita else None,
        "origem": request.POST.get("origem", ""),
        "corrigida": request.POST.get("corrigida", ""),
        "para_digitada": request.POST.get("para", ""),
        "aviso": aviso,
        "erros": erros or {},
    }
    if previa is not None:
        linhas = _linhas(eventos, previa["datas"], previa["a_mao"], edital=edital)
        contexto |= {
            "linhas": linhas,
            "de": previa["de"],
            "para": previa["para"],
            "sintese": _sintese((previa["para"] - previa["de"]).days, linhas),
            "extracoes": _extracoes_do_sorteio(edital),
        }
    return marcar_como_privada(
        render(request, "interface/reprogramar.html", contexto, status=status)
    )
