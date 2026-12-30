"""As telas do Edital exportado: exportar, conferir e importar (255).

**A view não decide nada que o comando decida.** Ela lê o arquivo, chama o comando e escolhe a
tela. Leitura do arquivo, permissão, escopo, estado, revisão e rascunho vazio são do comando, que
os confere de novo na confirmação.

**Conferir e importar são a mesma página** (D-004, UX-4707). O arquivo com anexos não cabe no
campo oculto em que a `183` devolve o dela, e nada é guardado no servidor entre os dois passos. A
conferência é desenhada dentro do formulário em que o arquivo foi escolhido, e o botão de importar
reenvia o formulário, com o arquivo. O servidor confere que o arquivo recebido é o conferido, pelo
resumo preso ao vínculo assinado. Sem script, a conferência vem em página inteira e pede o mesmo
arquivo de novo.

**O que existia depois da publicação é lido aqui** (D-007): a agenda, a orientação, o texto para
depois da vaga, a sequência transcrita e os documentos da formalização moram em apps que dependem
de `editais`, e só a interface os compõe. O que sai é a existência, pelo nome da Etapa ou do
Perfil — nunca pessoa, data, link ou texto.

**A porta da importação é a da `183`** (`importacao._porteiro`): a mesma pergunta que decide se o
cartão "Como começar este Edital" oferece a importação.
"""

import hashlib

from django.conf import settings
from django.core import signing
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_http_methods

from processo_seletivo.editais import exportacao as contrato
from processo_seletivo.editais.application import exportacao as servico
from processo_seletivo.editais.domain.modelos import itens_por_categoria
from processo_seletivo.editais.exportacao import arquivo, instalacao, refazer
from processo_seletivo.editais.exportacao.arquivo import Recusa
from processo_seletivo.interface import identidade
from processo_seletivo.processos.application.selectors import obter_edital
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

SAL = "editais.exportado.v1"
CABECALHO_DO_PEDACO = "X-Conferencia-Do-Exportado"
PRONTO, PONTOS, ESCOLHA, RECUSADO = "pronto", "pontos", "decisoes", "recusado"
SITUACAO_LEGIVEL = {"PUBLICADO": "Publicado", "ENCERRADO": "Encerrado"}
# O que está no arquivo e a importação não aplica, com a regra que o diz (FR-15903, FR-15924).
NAO_SE_APLICA = (
    "O número, o título e a descrição do Edital de origem. Os deste Edital não mudam.",
    "O contato do Edital de origem. Vale o deste Edital.",
    "A extração do sorteio declarada na origem. A extração é de cada certame, e se declara aqui.",
    "A situação dos Eventos. Todos entram como planejados.",
)


def e_do_gps(enviado) -> bool:
    """O arquivo enviado é um Edital exportado? Pelo começo do conteúdo, e não pelo nome."""
    if enviado is None:
        return False
    inicio = enviado.read(2)
    enviado.seek(0)
    return arquivo.e_arquivo_exportado(inicio)


# ---- o que existia depois da publicação (D-007) -------------------------------------------------


def o_que_existia(edital, conteudo) -> dict:
    """As configurações feitas depois da publicação que este Edital tem, só pela existência."""
    from processo_seletivo.agendamento.models import AgendaDaEtapa
    from processo_seletivo.convocacao.models import OrientacaoDeAtendimento, TextoDepoisDaVaga
    from processo_seletivo.formalizacao.models import DefinicaoDosDocumentosDaFormalizacao
    from processo_seletivo.ocupacao.models import SequenciaDeConvocacao

    etapas = {str(e.get("id")): e.get("name") or "" for e in conteudo.get("stages") or []}
    perfis = {
        str(p.get("id")): p.get("name") or p.get("code") or ""
        for p in conteudo.get("profiles") or []
    }

    def nomes(identidades, de):
        return sorted({de[str(i)] for i in identidades if de.get(str(i))})

    # O texto que vale é o último de cada Perfil, e o vazio é "não há texto".
    textos = {}
    for perfil_id, texto in (
        TextoDepoisDaVaga.objects.filter(edital=edital)
        .order_by("criado_em")
        .values_list("perfil_id", "texto")
    ):
        textos[str(perfil_id)] = texto
    return {
        "agendas": nomes(
            AgendaDaEtapa.objects.filter(edital=edital).values_list("etapa_id", flat=True), etapas
        ),
        "orientacoes_de_atendimento": OrientacaoDeAtendimento.objects.filter(
            edital=edital
        ).exists(),
        "textos_depois_da_vaga": nomes(
            [perfil_id for perfil_id, texto in textos.items() if (texto or "").strip()], perfis
        ),
        "sequencias_transcritas": nomes(
            SequenciaDeConvocacao.objects.filter(edital=edital).values_list("perfil_id", flat=True),
            perfis,
        ),
        "documentos_da_formalizacao": DefinicaoDosDocumentosDaFormalizacao.objects.filter(
            edital=edital
        ).exists(),
    }


# ---- exportar -----------------------------------------------------------------------------------


def pode_exportar(ator, edital) -> bool:
    """A mesma pergunta da porta, para a página do Edital não oferecer o que a rota recusaria."""
    return ator.can(servico.PERMISSAO) and edital.status in servico.SITUACOES_EXPORTAVEIS


def _edital_para_exportar(request, edital_id):
    """`(ator, edital)`, ou 404: inexistente, de outra unidade, fora das situações ou sem papel.

    Os quatro respondem igual (FR-15900). A página do Edital só oferece a exportação a quem tem
    `edital:elaborar`, e a rota digitada não alcança o que a página não ofereceu.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None or not pode_exportar(ator, edital):
        raise Http404
    return ator, edital


@require_http_methods(["GET", "POST"])
def exportar(request, edital_id):
    """A página de exportar (GET) e o arquivo (POST) — UX-4701, D-010."""
    ator, edital = _edital_para_exportar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    previa = servico.previa_da_exportacao(actor=ator, edital_id=edital.pk)
    erro = ""
    if request.method == "POST":
        try:
            exportado = servico.exportar_edital(
                actor=ator,
                edital_id=edital.pk,
                depois_de_publicar=o_que_existia(edital, previa.versao.content),
                correlation_id=request.correlation_id,
            )
        except DomainError as recusa:
            erro = recusa.detail
        else:
            resposta = HttpResponse(exportado.dados, content_type=contrato.TIPO)
            resposta["Content-Disposition"] = f'attachment; filename="{exportado.nome}"'
            resposta["Content-Length"] = str(len(exportado.dados))
            return marcar_como_privada(resposta)
    ultima = servico.exportacoes_do_edital(edital).first()
    resposta = render(
        request,
        "interface/exportar_edital.html",
        {
            "edital": edital,
            "previa": previa,
            "erro": erro or previa.recusa,
            "situacao": SITUACAO_LEGIVEL.get(edital.status, edital.status),
            "retificacoes": max(len(previa.versao.applied_publications or []) - 1, 0),
            "anexos_em_mb": contrato.megabytes(previa.bytes_dos_anexos),
            "ultima": ultima,
            "voltar": reverse("interface:detalhe", args=[edital.id]),
        },
        status=422 if erro else 200,
    )
    return marcar_como_privada(resposta)


# ---- conferir e importar ------------------------------------------------------------------------


def _ler(enviado):
    """Os bytes do arquivo enviado, sem ler o que passa do limite."""
    limite = settings.EDITAL_EXPORTADO_LIMITE_BYTES
    if enviado.size > limite:
        raise Recusa(
            arquivo.GRANDE_DEMAIS,
            f"O arquivo tem {contrato.megabytes(enviado.size)}, e o GPS aceita até "
            f"{contrato.megabytes(limite)}.",
        )
    return enviado.read()


def _vinculo(edital, ator, sha, fonte):
    return signing.dumps(
        {
            "sha": sha,
            "edital": str(edital.pk),
            "rev": edital.revision,
            "ator": ator.subject,
            "escopo": ator.institution_scope,
            "fonte": fonte,
            "contrato": contrato.CONTRATO,
        },
        salt=SAL,
    )


def _origem_legivel(origem):
    """A origem que o arquivo declara, em palavras. Declarada, e nunca afirmada (FR-15913)."""
    unidade = origem.get("unidade") or {}
    try:
        quando = parse_datetime(origem.get("exportado_em") or "")
    except (ValueError, TypeError):
        # A data que o arquivo declara e não existe: não se mostra, e a página não cai por ela —
        # nem a da conferência, nem a da composição, que a lê do registro a cada visita.
        quando = None
    publicacoes = origem.get("publicacoes") or 0
    return {
        "edital": origem.get("edital", ""),
        "titulo": origem.get("titulo", ""),
        "situacao": SITUACAO_LEGIVEL.get(origem.get("situacao"), ""),
        "retificacoes": max(publicacoes - 1, 0),
        "unidade": unidade.get("sigla") or unidade.get("nome") or unidade.get("codigo") or "",
        "codigo_da_unidade": unidade.get("codigo", ""),
        "instalacao": (
            "instalação de produção"
            if origem.get("producao")
            else "instalação de homologação ou de teste"
        ),
        "quando": quando,
    }


def _o_que_entra(conteudo):
    """As listas de "Ver a lista": nomes, e nenhum valor além das vagas e das datas."""
    perfis = [
        {
            "nome": perfil.get("name") or perfil.get("code"),
            "vagas": perfil.get("immediateVacancies") or 0,
            "listas": 1 + len(perfil.get("vacancyTable") or [])
            if not any(
                linha.get("modalityId") is None for linha in perfil.get("vacancyTable") or []
            )
            else len(perfil.get("vacancyTable") or []),
        }
        for perfil in conteudo.get("profiles") or []
    ]
    eventos = sorted(
        (e for e in conteudo.get("schedule") or [] if isinstance(e, dict)),
        key=lambda e: (e.get("order") or 0, e.get("startAt") or ""),
    )
    return {
        "perfis": perfis[:8],
        "mais_perfis": max(len(perfis) - 8, 0),
        "eventos": [
            {
                "descricao": e.get("description"),
                "inicio": parse_datetime(e["startAt"])
                if isinstance(e.get("startAt"), str)
                else None,
                "termino": parse_datetime(e["endAt"]) if isinstance(e.get("endAt"), str) else None,
            }
            for e in eventos[:6]
        ],
        "mais_eventos": max(len(eventos) - 6, 0),
        "etapas": [
            e.get("name")
            for e in sorted(conteudo.get("stages") or [], key=lambda e: e.get("order") or 0)
        ],
    }


def _anexos_do_arquivo(aberto):
    """Os anexos como serão gravados: o rótulo do conteúdo e o tamanho dos bytes que vieram.

    **E não o que o manifesto diz deles.** O manifesto não entra em resumo nenhum: listado por
    ele, a conferência mostraria um rótulo e um tamanho, e o rascunho receberia outros (FR-15923).
    """
    return [
        {
            "rotulo": anexo.get("label") or "Anexo",
            "tamanho": contrato.megabytes(len(aberto.anexos[str(anexo.get("artifactHash"))])),
        }
        for anexo in sorted(
            aberto.conteudo.get("attachments") or [], key=lambda a: a.get("order") or 0
        )
    ]


def _contexto_da_conferencia(request, ator, edital, dados, nome, *, aviso="", sem_recarregar=False):
    """O que a conferência diz (FR-15922), pronto para o modelo."""
    from processo_seletivo.interface import importacao

    fonte = (request.POST.get("fonte_do_sorteio") or "").strip()
    conferencia = servico.conferir_edital_exportado(
        actor=ator,
        edital_id=edital.pk,
        expected_revision=edital.revision,
        dados=dados,
        nome_do_arquivo=nome,
        fonte_do_sorteio=fonte,
        depois=lambda importado: importacao._pendencias_do_gps(importado, ator),
    )
    contexto = {
        "edital": edital,
        "aviso": aviso,
        "nome_do_arquivo": nome,
        "conferencia": conferencia,
        "sem_recarregar": sem_recarregar,
        "voltar": importacao._composicao(edital),
    }
    if conferencia.recusa is not None:
        return {**contexto, "situacao": RECUSADO, "recusa": conferencia.recusa}
    aberto = conferencia.aberto
    try:
        entra, anexos = _o_que_entra(aberto.conteudo), _anexos_do_arquivo(aberto)
    except servico.ERROS_DE_FORMA:
        # O que a cópia não lê e a lista da tela lê: a mesma recusa do arquivo inconsistente.
        return {
            **contexto,
            "situacao": RECUSADO,
            "recusa": Recusa(servico.INCONSISTENTE, servico.MENSAGEM_DO_INCONSISTENTE),
        }
    origem = _origem_legivel(servico._origem_declarada(aberto.manifesto))
    gps = importacao._resumo_do_gps(conferencia.pendencias_do_gps)
    diferencas = conferencia.diferencas
    pesam = [d for d in diferencas or [] if d["nivel"] != instalacao.INFORMA]
    datas = conferencia.datas
    pontos = gps["impede"] + len(pesam) + (1 if datas and datas["encerradas"] else 0)
    if conferencia.falta_a_fonte:
        situacao = ESCOLHA
    elif pontos:
        situacao = PONTOS
    else:
        situacao = PRONTO
    return {
        **contexto,
        "situacao": situacao,
        "pontos": pontos,
        "origem": origem,
        "de_outra_unidade": bool(
            origem["codigo_da_unidade"] and origem["codigo_da_unidade"] != edital.institution_scope
        ),
        "tamanho": contrato.megabytes(aberto.bytes),
        "resumo": conferencia.resumo,
        "entra": entra,
        "anexos": anexos,
        "nao_se_aplica": NAO_SE_APLICA,
        "revisar": itens_por_categoria(conferencia.revisar),
        "diferencas": diferencas,
        "refazer": conferencia.refazer,
        "sempre": refazer.SEMPRE,
        "gps": gps,
        "datas": datas,
        "reprogramar": request.POST.get("datas") == "reprogramar",
        "fonte_escolhida": fonte if fonte in conferencia.fontes_daqui else "",
        "vinculo": (
            ""
            if conferencia.falta_a_fonte
            else _vinculo(edital, ator, aberto.sha256, fonte if conferencia.fontes_ausentes else "")
        ),
    }


def _responder(request, contexto, *, status=200):
    """O pedaço da conferência, para a página que já está aberta, ou a página inteira."""
    if contexto["sem_recarregar"]:
        # Sempre 200: é um pedaço de página para o script, e a recusa vai dita nele.
        resposta = render(request, "interface/_conferencia_do_exportado.html", contexto)
        # É por este cabeçalho que o script sabe que recebeu o pedaço, e não outra página: a do
        # rascunho que deixou de estar vazio, a de um redirecionamento, a conferência da `183`.
        resposta[CABECALHO_DO_PEDACO] = "1"
    else:
        resposta = render(
            request,
            "interface/importar.html",
            {
                **contexto,
                "erros": [],
                "limite": settings.EDITAL_IMPORTACAO_LIMITE_BYTES // (1024 * 1024),
                "limite_do_exportado": contrato.megabytes(settings.EDITAL_EXPORTADO_LIMITE_BYTES),
                "conferido": True,
            },
            status=status,
        )
    return marcar_como_privada(resposta)


def _conferir(request, ator, edital, dados, nome, *, aviso=""):
    from processo_seletivo.interface import importacao

    sem_recarregar = request.headers.get("X-Sem-Recarregar") == "1"
    try:
        contexto = _contexto_da_conferencia(
            request, ator, edital, dados, nome, aviso=aviso, sem_recarregar=sem_recarregar
        )
    except DomainError as recusa:
        if recusa.code == "draft_not_empty":
            return importacao._conflito(request, edital)
        # Estado, revisão ou escopo mudaram no meio: a composição diz como o Edital está.
        return redirect(importacao._composicao(edital))
    recusado = contexto["situacao"] == RECUSADO
    return _responder(request, contexto, status=422 if recusado else 200)


def conferir(request, ator, edital):
    """A conferência do arquivo enviado na porta "Partir de um arquivo" (FR-15920, FR-15922).

    Chamada pela view da `183`, que já passou pelo porteiro, quando o arquivo é do GPS.
    """
    enviado = request.FILES["arquivo"]
    nome = enviado.name or f"edital{contrato.EXTENSAO}"
    try:
        dados = _ler(enviado)
    except Recusa as recusa:
        sem_recarregar = request.headers.get("X-Sem-Recarregar") == "1"
        from processo_seletivo.interface import importacao

        return _responder(
            request,
            {
                "edital": edital,
                "aviso": "",
                "nome_do_arquivo": nome,
                "situacao": RECUSADO,
                "recusa": recusa,
                "sem_recarregar": sem_recarregar,
                "voltar": importacao._composicao(edital),
            },
            status=422,
        )
    return _conferir(request, ator, edital, dados, nome)


@require_http_methods(["POST"])
def confirmar(request, edital_id):
    """Gravar o que foi conferido, e só o que foi conferido (FR-15923)."""
    from processo_seletivo.interface import importacao

    ator, edital = importacao._porteiro(request, edital_id, exige_vazio=False)
    if ator is None:
        return identidade.pedir_identificacao(request)
    enviado = request.FILES.get("arquivo")
    if enviado is None or not e_do_gps(enviado):
        # Sem o arquivo não há o que gravar: de volta à escolha.
        return redirect("interface:importar", edital.id)
    nome = enviado.name or f"edital{contrato.EXTENSAO}"
    try:
        dados = _ler(enviado)
    except Recusa:
        return redirect("interface:importar", edital.id)
    fonte = (request.POST.get("fonte_do_sorteio") or "").strip()
    vinculo = request.POST.get("vinculo", "")
    try:
        assinado = signing.loads(vinculo, salt=SAL, max_age=settings.EDITAL_IMPORTACAO_VALIDADE_S)
    except signing.SignatureExpired:
        return _conferir(
            request,
            ator,
            edital,
            dados,
            nome,
            aviso="A conferência expirou. Conferimos o arquivo de novo: veja se está tudo como "
            "esperava.",
        )
    except signing.BadSignature:
        return _divergente(request, ator, edital, dados, nome)
    esperado = {
        "sha": hashlib.sha256(dados).hexdigest(),
        "edital": str(edital.pk),
        "ator": ator.subject,
        "escopo": ator.institution_scope,
        "contrato": contrato.CONTRATO,
    }
    if any(assinado.get(chave) != valor for chave, valor in esperado.items()):
        return _divergente(request, ator, edital, dados, nome)
    if assinado.get("fonte") and assinado["fonte"] != fonte:
        return _divergente(request, ator, edital, dados, nome)
    try:
        servico.importar_edital_exportado(
            actor=ator,
            edital_id=edital.pk,
            # A revisão é conferida pelo comando, depois da reserva da chave: o segundo clique do
            # mesmo vínculo termina onde o primeiro terminou (183; 023, FR-017a).
            expected_revision=assinado["rev"],
            dados=dados,
            nome_do_arquivo=nome,
            fonte_do_sorteio=fonte,
            idempotency_key=hashlib.sha256(vinculo.encode()).hexdigest()[:64],
            correlation_id=request.correlation_id,
        )
    except Recusa:
        return _conferir(request, ator, edital, dados, nome)
    except DomainError as recusa:
        if recusa.code == "draft_not_empty":
            return importacao._conflito(request, edital)
        if recusa.code == "stale_revision":
            return _conferir(
                request,
                ator,
                edital,
                dados,
                nome,
                aviso="O rascunho mudou desde a conferência. Conferimos o arquivo de novo: veja "
                "se está tudo como esperava.",
            )
        if recusa.code in (servico.FALTA_A_FONTE, servico.INCONSISTENTE) or recusa.status == 422:
            return _conferir(request, ator, edital, dados, nome)
        return redirect(importacao._composicao(edital))
    if request.POST.get("datas") == "reprogramar":
        return redirect("interface:reprogramar-cronograma", edital.id)
    return redirect(f"{importacao._composicao(edital)}?salvo=exportado")


def _divergente(request, ator, edital, dados, nome):
    return _conferir(
        request,
        ator,
        edital,
        dados,
        nome,
        aviso="O arquivo que chegou para importar não é o que foi conferido. Conferimos o que "
        "chegou: veja se está tudo como esperava.",
    )


# ---- a memória da importação, para a composição e para a página do Edital ----------------------


def origem_na_composicao(edital, registro, *, etapa=None):
    """De que arquivo o rascunho partiu, e o que revisar — tudo do registro (FR-15970)."""
    detalhe = registro.detalhe or {}
    grupos = itens_por_categoria(detalhe.get("revisar") or [])
    troca = detalhe.get("fonte_trocada") or {}
    return {
        **_origem_legivel(detalhe.get("origem") or {}),
        "arquivo": (detalhe.get("arquivo") or {}).get("nome", ""),
        "convertido": (detalhe.get("versao_do_conteudo") or {}).get("do_arquivo")
        != (detalhe.get("versao_do_conteudo") or {}).get("aplicada"),
        "fonte_trocada": troca.get("para", ""),
        "grupos": grupos,
        "grupos_da_etapa": [grupo for grupo in grupos if grupo["etapa"] == etapa],
        "demais_grupos": [grupo for grupo in grupos if grupo["etapa"] != etapa],
        "total": sum(len(grupo["itens"]) for grupo in grupos),
        "refazer": servico.o_que_refazer(registro),
        "diferencas": [
            d for d in detalhe.get("diferencas") or [] if d.get("nivel") != instalacao.PEDE_ESCOLHA
        ],
    }


def na_pagina_do_edital(edital):
    """O que se refaz depois de publicar, para o Edital que partiu de um arquivo (FR-15951).

    Uma consulta à trilha, e só ela. `None` para o Edital que não partiu de arquivo exportado ou
    cuja origem não tinha nada a refazer.
    """
    registro = servico.importacao_do_exportado(edital)
    if registro is None:
        return None
    linhas = servico.o_que_refazer(registro)
    if not linhas:
        return None
    origem = _origem_legivel((registro.detalhe or {}).get("origem") or {})
    return {"linhas": linhas, "origem": origem, "quando": registro.occurred_at}
