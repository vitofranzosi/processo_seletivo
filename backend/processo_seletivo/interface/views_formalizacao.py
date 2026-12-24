"""As telas da entrega documental à formalização (117): a do setor e a da definição, na condução.

**Três funções, três donos** (matriz da spec). A condução define **o quê**, na tela da definição; a
gestão de acessos define **quem**, em `acessos.py`; e o setor **exporta**, nas telas daqui. Desde a
revisão de 12/11 (D-025), a presidência do Processo também designa, na seção "Quem acessa os
documentos" da definição, entre quem a gestão de acessos já fez do setor.

**A porta do setor é o predicado único** (FR-3664): `pode_acessar` decide a página, cada arquivo, a
verificação e a exportação, na mesma requisição. Fora do alcance é *inexistente*; sem o papel, a
recusa que o nomeia. Nenhuma outra base alcança estas telas (FR-3665): nem a presidência, nem quem
confere, nem quem consulta inscrições.

**Nada é escolhido antes** (FR-3683): a lista começa sem marcação. A seleção vai por POST, nunca na
URL, e as URLs levam só identificadores opacos (FR-3703).

**Visualizar é a ação primária** (FR-3677): `inline`, sem cache, com a cópia verificada da `009`.
Baixar é secundária e individual, com o nome `‹protocolo›-‹requisito›.pdf`, nunca o nome enviado.

**Desde a `218`, a página é um quadro**: o que falta exportar, o que já saiu e quem deixou de ser
apto depois de exportado. A situação de cada pessoa vem de `formalizacao/application/situacao.py`, e
o desenho, de `quadro_da_formalizacao.py`. Cada pessoa tem página própria, com o leitor ao lado.
"""

import re

from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from processo_seletivo.comissoes.domain.autorizacao import (
    BASES_DA_GESTAO_DA_COMISSAO,
    pode_gerir_comissao,
)
from processo_seletivo.comissoes.domain.funcoes import Funcao
from processo_seletivo.comissoes.models import MembroComissao
from processo_seletivo.formalizacao.application import (
    conjunto,
    definir,
    designar,
    disponibilizar,
    exportar,
    situacao,
)
from processo_seletivo.formalizacao.domain import caminhos, nomes
from processo_seletivo.formalizacao.domain.autorizacao import (
    designacoes_vigentes,
    exigir_o_papel,
    pode_acessar,
    pode_designar,
)
from processo_seletivo.formalizacao.models import (
    DesignacaoParaFormalizacao,
    ExportacaoDeFormalizacao,
)
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.interface import continuidade, identidade
from processo_seletivo.interface import quadro_da_formalizacao as quadros
from processo_seletivo.portal.arquivos import ArquivoIndisponivel, copia_verificada
from processo_seletivo.processos.models import Edital
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    require_authorization_base,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.http import marcar_como_privada

BASE_DA_AUDITORIA = base_de_permissao("consultar a trilha de auditoria")
INTEGRIDADE = (
    "O arquivo guardado não confere com o que foi conferido. O documento não pode ser entregue "
    "como íntegro; registre a ocorrência à presidência."
)


def _ator(request):
    return identidade.ator_da_sessao(request)


def _correlacao(request, sufixo):
    return getattr(request, "correlation_id", "") or f"formalizacao-{sufixo}"


# ---------------------------------------------------------------------------
# A lista e a página do Edital, do setor
# ---------------------------------------------------------------------------


def _designacoes_do_ator(ator):
    return list(
        designacoes_vigentes(pessoa=ator.subject)
        .filter(edital__institution_scope=ator.institution_scope)
        .select_related("edital")
        .order_by("-edital__year", "edital__number")
    )


def _leitura_da_designacao(designacao, **kwargs):
    """A situação das pessoas que esta designação alcança, e de nenhuma outra (FR-12206)."""
    return situacao.ler(
        designacao.edital,
        definicao=definir.vigente(designacao.edital),
        perfis=list(designacao.perfis) or None,
        **kwargs,
    )


def _ultima_revogacao(ator):
    """Quando a última designação desta pessoa foi revogada, ou `None` (FR-12255)."""
    return (
        DesignacaoParaFormalizacao.objects.filter(
            pessoa=ator.subject,
            edital__institution_scope=ator.institution_scope,
            revogacao__isnull=False,
        )
        .order_by("-revogacao__revogado_em")
        .values_list("revogacao__revogado_em", flat=True)
        .first()
    )


@require_http_methods(["GET"])
def lista(request):
    """Os Editais com designação vigente do ator, e quanto há a exportar em cada um (FR-12243)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    exigir_o_papel(ator)
    designacoes = _designacoes_do_ator(ator)
    # As versões de todos os Editais numa consulta só, e não uma por linha.
    definir.guardar_conteudos([designacao.edital for designacao in designacoes])
    linhas = []
    for designacao in designacoes:
        perfis = {p.id: p.nome for p in definir.perfis_do_edital(designacao.edital)}
        leitura = _leitura_da_designacao(designacao, com_autores=False)
        linhas.append(
            {
                "edital": designacao.edital,
                "perfis": [perfis.get(str(p), "Perfil") for p in designacao.perfis],
                "a_exportar": leitura.quantas(situacao.A_EXPORTAR),
                "deixaram": leitura.quantas(situacao.DEIXARAM),
                "url": quadros.endereco(designacao.edital),
                "url_de_quem_saiu": quadros.endereco(
                    designacao.edital, grupo=situacao.DEIXARAM, ancora="#relacao"
                ),
            }
        )
    return marcar_como_privada(
        render(
            request,
            "interface/formalizacao_lista.html",
            {
                "linhas": linhas,
                "revogada_em": None if linhas else _ultima_revogacao(ator),
            },
        )
    )


def tem_trabalho_do_setor(ator):
    """Se há atividade desta pessoa na formalização: alguém a exportar, ou que saiu há pouco.

    **Só nos Editais que "Minhas atividades" lê**: é para lá que se manda quem tem trabalho, e um
    Edital que ela não mostra levaria a pessoa a uma página que diz não haver nada.
    """
    from processo_seletivo.interface.prefiltros import editais_designados

    if ator is None or not ator.can(nomes.CAPACIDADE):
        return False
    agora = timezone.now()
    mostrados = {edital.id for edital in editais_designados(ator)}
    for designacao in _designacoes_do_ator(ator):
        if designacao.edital_id not in mostrados:
            continue
        leitura = _leitura_da_designacao(designacao, com_autores=False)
        if leitura.quantas(situacao.A_EXPORTAR) or any(
            saida.recente(agora) for saida in leitura.saidas
        ):
            return True
    return False


def destino_da_entrada(ator, padrao):
    """Onde cai quem entrou sem destino pedido (218, FR-12244, D-011).

    O setor caía na lista de Processos, que não diz nada do trabalho dele. **Pelo trabalho, e não
    pelo papel**: quem acumula papéis e nada tem a exportar continua caindo onde caía. Sem a
    capacidade do papel, nenhuma consulta.
    """
    if tem_trabalho_do_setor(ator):
        return reverse("interface:minhas-etapas")
    return padrao


def _perfis_no_alcance(acesso):
    todos = definir.perfis_do_edital(acesso.edital)
    return [perfil for perfil in todos if acesso.cobre(perfil.id)]


def _historico_de_exportacoes(edital, *, perfis=None, exportacoes=None):
    """`(linhas, ha_de_outros)`: as exportações do Edital, com as pessoas pelo protocolo e nome.

    `perfis`, quando dado, restringe ao alcance de quem lê (FR-3679 da `117`, FR-12220): o pacote
    com alguém do alcance aparece **só com as pessoas do alcance**, e diz que há outras; o que não
    tem ninguém dele só acende `ha_de_outros`. Antes, o pacote misto sumia inteiro, e a página dizia
    "Nenhum pacote foi gerado" ao lado de "Última exportação: por Renata".

    Uma consulta pelas exportações, uma pelas convocações e uma pelas pessoas citadas.
    """
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores

    if exportacoes is None:
        exportacoes = conjunto.exportacoes_do_edital(edital)
    perfil_de = {}
    if perfis is not None:
        from processo_seletivo.convocacao.models import Convocacao

        perfil_de = {
            str(convocacao): str(perfil)
            for convocacao, perfil in Convocacao.objects.filter(
                id__in={p["convocacao"] for e in exportacoes for p in e.pessoas}
            ).values_list("id", "perfil_id")
        }

    def do_alcance(pessoas):
        if perfis is None:
            return pessoas
        return [p for p in pessoas if perfil_de.get(str(p["convocacao"])) in perfis]

    visiveis = [(e, do_alcance(e.incluidas), do_alcance(e.nao_incluidas)) for e in exportacoes]
    mostradas = [linha for linha in visiveis if linha[1] or linha[2]]
    inscricoes = {
        str(i.id): i
        for i in Inscricao.objects.filter(
            id__in={p["inscricao"] for _, dentro, fora in mostradas for p in (*dentro, *fora)}
        ).only("id", "protocolo", "nome")
    }
    autores = nomes_dos_autores({e.exportado_por for e, _, _ in mostradas})
    perfis_do = {p.id: p.nome for p in definir.perfis_do_edital(edital)}

    def legivel(pessoa):
        registro = inscricoes.get(pessoa["inscricao"])
        return {
            "protocolo": registro.protocolo if registro else pessoa["inscricao"],
            "nome": registro.nome if registro else "",
            "motivo": nomes.ROTULO_DA_SITUACAO.get(pessoa.get("motivo", ""), ""),
        }

    linhas = []
    for exportacao, incluidas, nao_incluidas in mostradas:
        alcance = nomes.ROTULO_DO_ALCANCE[exportacao.alcance]
        if exportacao.perfil_id:
            alcance += f" do Perfil {perfis_do.get(str(exportacao.perfil_id), '')}"
        ha_outras = len(incluidas) + len(nao_incluidas) < len(exportacao.pessoas)
        linhas.append(
            {
                "exportacao": exportacao,
                "autor": autores.get(exportacao.exportado_por, exportacao.exportado_por),
                "alcance": alcance,
                # O total e o tamanho são do pacote inteiro: com gente de fora, diriam quantas são.
                "ha_outras": ha_outras,
                "resultado": exportar.frase_do_resultado(
                    exportacao.resultado, len(exportacao.incluidas), len(exportacao.pessoas)
                ),
                "incluidas": [legivel(p) for p in incluidas],
                "nao_incluidas": [legivel(p) for p in nao_incluidas],
                "tamanho": conjunto.tamanho_legivel(exportacao.tamanho),
            }
        )
    return linhas, len(mostradas) < len(visiveis)


def _presidencia(edital):
    """Quem preside a comissão do Processo, pelo nome: com quem o setor fala (FR-12251)."""
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores

    membros = list(
        MembroComissao.objects.filter(
            processo_id=edital.processo_id, ativo=True, funcao=Funcao.PRESIDENTE
        ).order_by("criado_em")
    )
    legiveis = nomes_dos_autores({m.identity_subject for m in membros}) if membros else {}
    # Sem pessoa registrada, o nome legível é o identificador; o rótulo da comissão diz mais.
    return [
        m.display_label
        if m.display_label and legiveis[m.identity_subject] == m.identity_subject
        else legiveis[m.identity_subject]
        for m in membros
    ]


def _perfil_pedido(valor, no_alcance):
    """O Perfil do recorte, ou a recusa: fora da designação, ele não existe para quem pede."""
    perfil = valor or ""
    if perfil and perfil not in {p.id for p in no_alcance}:
        raise Http404
    return perfil


def _confirmacao(request, ator, edital):
    """O pacote que esta pessoa acabou de gerar neste Edital, ou `None` (FR-12225, FR-12226).

    O identificador vem do endereço e não autoriza nada: o de outra pessoa, de outro Edital ou o
    adulterado não confirmam coisa nenhuma.
    """
    identificador = _uuid(request.GET.get("pacote"))
    if identificador is None:
        return None
    exportacao = ExportacaoDeFormalizacao.objects.filter(
        pk=identificador, edital=edital, exportado_por=ator.subject
    ).first()
    if exportacao is None:
        return None
    return {
        "em": exportacao.exportado_em,
        "pessoas": len(exportacao.incluidas),
        "fora": len(exportacao.nao_incluidas),
    }


def _uuid(valor):
    import uuid

    try:
        return uuid.UUID(str(valor))
    except ValueError:
        return None


def _pagina_do_edital(request, ator, acesso, *, dados, busca="", erro="", status=200):
    """O quadro do setor (FR-12200 a FR-12220). `dados` traz o grupo e o Perfil do recorte."""
    no_alcance = _perfis_no_alcance(acesso)
    perfil = _perfil_pedido(dados.get("perfil"), no_alcance)
    # Uma leitura dos registros de exportação, para a situação de cada um e para o histórico.
    exportacoes = conjunto.exportacoes_do_edital(acesso.edital)
    leitura = situacao.ler(
        acesso.edital,
        definicao=definir.vigente(acesso.edital),
        perfis=[perfil] if perfil else (list(acesso.designacao.perfis) or None),
        exportacoes=exportacoes,
    )
    historico, ha_de_outros = _historico_de_exportacoes(
        acesso.edital,
        exportacoes=exportacoes,
        perfis=({str(p) for p in acesso.designacao.perfis} if acesso.designacao.perfis else None),
    )
    return marcar_como_privada(
        render(
            request,
            "interface/formalizacao_edital.html",
            {
                "edital": acesso.edital,
                "leitura": leitura,
                "quadro": quadros.montar(
                    leitura, grupo=dados.get("grupo") or "", perfil=perfil, busca=busca
                ),
                "url_de_quem_saiu": quadros.endereco(
                    acesso.edital, grupo=situacao.DEIXARAM, perfil=perfil, ancora="#relacao"
                ),
                "url_sem_busca": quadros.endereco(acesso.edital, perfil=perfil),
                "confirmacao": _confirmacao(request, ator, acesso.edital),
                "erro": erro,
                "perfis_no_alcance": no_alcance if len(no_alcance) > 1 else [],
                "presidencia": _presidencia(acesso.edital),
                "requerimento_por_fora": definir.requerimento_por_fora(
                    acesso.edital, leitura.definicao
                ),
                "historico": historico,
                "ha_de_outros": ha_de_outros,
            },
            status=status,
        )
    )


@require_http_methods(["GET", "POST"])
def edital(request, edital_id):
    """A página do setor. O `POST` é a busca, e nada grava: o nome procurado não vai ao endereço
    nem ao registro do servidor (FR-12214, D-004)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    acesso = pode_acessar(ator, edital_id)
    if request.method == "POST":
        busca = request.POST.get("q", "").strip()[:100]
        if busca:
            return _pagina_do_edital(request, ator, acesso, dados=request.POST, busca=busca)
        # Só o Perfil: ele é opaco, e vai ao endereço, que se recarrega e se guarda.
        perfil = _perfil_pedido(request.POST.get("perfil"), _perfis_no_alcance(acesso))
        grupo = request.POST.get("grupo", "")
        return redirect(
            quadros.endereco(
                acesso.edital,
                grupo=grupo if grupo in situacao.SITUACOES else "",
                perfil=perfil,
                ancora="#relacao",
            )
        )
    return _pagina_do_edital(request, ator, acesso, dados=request.GET)


@require_http_methods(["GET"])
def pessoa(request, edital_id, inscricao_id):
    """Uma pessoa apta, com os documentos dela e o leitor ao lado (FR-12230 a FR-12234)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    acesso = pode_acessar(ator, edital_id)
    perfil = _perfil_pedido(request.GET.get("perfil"), _perfis_no_alcance(acesso))
    # O alcance inteiro, e não só a pessoa: a vizinhança é a da relação de onde se veio, e o custo
    # em consultas é o mesmo da página do Edital.
    leitura = situacao.ler(
        acesso.edital,
        definicao=definir.vigente(acesso.edital),
        perfis=[perfil] if perfil else (list(acesso.designacao.perfis) or None),
        com_saidas=False,
    )
    alvo = next((p for p in leitura.pessoas if p.inscricao_id == str(inscricao_id)), None)
    if alvo is None:
        raise Http404
    grupo = request.GET.get("grupo") or ""
    return marcar_como_privada(
        render(
            request,
            "interface/formalizacao_pessoa.html",
            {
                "edital": acesso.edital,
                "pessoa": alvo,
                "situacao": quadros.TITULOS[leitura.situacoes[alvo.inscricao_id]],
                "falta": leitura.faltas.get(alvo.inscricao_id, []),
                "documentos": [
                    {"documento": d, "sinal": quadros.sinal(d)} for d in alvo.documentos
                ],
                "vizinhas": quadros.vizinhas(
                    leitura, alvo.inscricao_id, grupo=grupo, perfil=perfil
                ),
                "url_da_pessoa": quadros.endereco_da_pessoa(
                    acesso.edital,
                    alvo.inscricao_id,
                    grupo=grupo if grupo in situacao.DAS_APTAS else "",
                    perfil=perfil,
                ),
                "confirmacao": _confirmacao(request, ator, acesso.edital),
                "requerimento_por_fora": definir.requerimento_por_fora(
                    acesso.edital, leitura.definicao
                ),
            },
        )
    )


# ---------------------------------------------------------------------------
# O arquivo, um por vez
# ---------------------------------------------------------------------------


def _evento_do_documento(ator, operacao, documento, request):
    with transaction.atomic():
        exportar.registrar_evento(
            ator,
            operacao,
            documento.objeto,
            reason=f"requisito {documento.requisito_id}",
            correlation_id=_correlacao(request, "documento"),
        )


@require_http_methods(["GET"])
def documento(request, edital_id, inscricao_id, origem, objeto_id):
    """Um documento definido de uma pessoa apta do alcance, conferido antes de sair um byte.

    `?painel=1` muda só a forma da recusa, para o leitor ao lado (218, FR-12232).
    """
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    acesso = pode_acessar(ator, edital_id)
    if origem not in nomes.ORIGENS:
        raise Http404
    pessoas = conjunto.aptos(
        acesso.edital,
        definicao=definir.vigente(acesso.edital),
        perfis=list(acesso.designacao.perfis) or None,
        inscricoes=[inscricao_id],
        com_exportacoes=False,
    )
    alvo = next(
        (
            (pessoa, item)
            for pessoa in pessoas
            for item in pessoa.incluiveis
            if item.origem == origem and item.objeto_id == str(objeto_id)
        ),
        None,
    )
    if alvo is None:
        raise Http404
    pessoa, item = alvo
    no_painel = bool(request.GET.get("painel"))
    try:
        copia, calculado = copia_verificada(item.fonte)
    except ArquivoIndisponivel as recusa:
        _evento_do_documento(ator, nomes.ARQUIVO_INDISPONIVEL, item, request)
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise
    if not item.gerado and calculado != item.hash_esperado:
        copia.close()
        _evento_do_documento(ator, "INTEGRIDADE", item, request)
        recusa = DomainError("document_integrity_failed", INTEGRIDADE, 409)
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise recusa
    baixar = bool(request.GET.get("baixar"))
    _evento_do_documento(ator, nomes.DOWNLOAD if baixar else nomes.VISUALIZAR, item, request)
    resposta = FileResponse(
        copia,
        content_type="application/pdf",
        as_attachment=baixar,
        filename=caminhos.nome_do_download_individual(pessoa.nome, item.nome),
    )
    if not baixar:
        # Emoldurável só pela própria origem: o arquivo abre ao lado da lista, como na conferência
        # (157), e o resto do sistema continua recusando moldura (FR-12232).
        resposta["X-Frame-Options"] = "SAMEORIGIN"
    return marcar_como_privada(resposta)


def _recusa_no_painel(request, recusa):
    """A recusa da entrega, legível dentro do painel: a mesma da conferência (157, FR-6510)."""
    from processo_seletivo.interface.views import _recusa_no_painel as da_conferencia

    return da_conferencia(request, recusa)


# ---------------------------------------------------------------------------
# A verificação e a exportação
# ---------------------------------------------------------------------------


def _recusa(request, edital_id, erro, *, status=None):
    """A página das recusas da exportação, que oferece verificar de novo (FR-3689)."""
    contexto = {
        "edital_id": edital_id,
        "titulo": "A exportação não aconteceu",
        "detalhe": erro.detail,
        "codigo": erro.code,
        "limite": getattr(erro, "pessoas", None),
        "limite_total": conjunto.tamanho_legivel(getattr(erro, "total", 0)),
    }
    if isinstance(erro, exportar.PessoaIncompleta):
        contexto["titulo"] = "O pacote desta pessoa não foi gerado"
    if isinstance(erro, exportar.ExportacaoInterrompida):
        contexto["titulo"] = "A exportação não foi concluída"
    return marcar_como_privada(
        render(
            request,
            "interface/formalizacao_recusa.html",
            contexto,
            status=status or erro.status,
        )
    )


#: As recusas que a página da exportação explica; as demais são da matriz e vão à página comum.
RECUSAS_DA_EXPORTACAO = (
    exportar.LimiteExcedido,
    exportar.VerificacaoDefasada,
    exportar.PessoaIncompleta,
    exportar.ExportacaoInterrompida,
)
CODIGOS_DA_EXPORTACAO = {
    nomes.VERIFICACAO_INVALIDA,
    nomes.VERIFICACAO_EXPIRADA,
    nomes.EXPORTACAO_EM_ANDAMENTO,
    nomes.SEM_DOCUMENTO,
    nomes.SEM_PESSOA,
    nomes.ALCANCE_INVALIDO,
}


#: O cookie que diz à página que o pacote dela começou a chegar (FR-12225, D-007).
COOKIE_DO_PACOTE = "gps_pacote"


def _servir(request, gerado):
    """O pacote como anexo, com o sinal de que ele começou a chegar.

    **A resposta é o arquivo, e o navegador não sai da página** nem lhe avisa nada. O cookie chega
    com os cabeçalhos dele: `volta-do-pacote.js` o reconhece pela vez que ele mesmo mandou — duas
    abas não se confundem — e volta à lista. Leva só o identificador do pacote, que é opaco e que a
    página de volta confere de novo; vale um minuto, e só nas telas do setor.
    """
    resposta = FileResponse(
        gerado.arquivo,
        content_type="application/zip",
        as_attachment=True,
        filename=gerado.nome,
    )
    vez = re.sub(r"[^0-9a-z]", "", request.POST.get("vez", ""))[:24]
    if vez:
        resposta.set_cookie(
            COOKIE_DO_PACOTE,
            f"{vez}.{gerado.exportacao.id}",
            max_age=60,
            path=reverse("interface:formalizacao"),
            secure=request.is_secure(),
            samesite="Lax",
        )
    return marcar_como_privada(resposta)


def _exportando(request, edital_id, fazer):
    try:
        return fazer()
    except DomainError as erro:
        if isinstance(erro, RECUSAS_DA_EXPORTACAO) or erro.code in CODIGOS_DA_EXPORTACAO:
            return _recusa(request, edital_id, erro)
        raise


#: O envio do quadro que pede o grupo inteiro (FR-12217). Não é alcance do registro: vira um.
DO_GRUPO = "grupo"
NINGUEM_MARCADO = "Ninguém foi marcado. Marque ao menos uma pessoa na relação abaixo."
NINGUEM_NO_GRUPO = "Não há mais ninguém a exportar neste grupo. A relação abaixo está atualizada."


def _do_grupo(acesso, grupo, perfil):
    """`(alcance, pessoas)` do grupo **neste instante** (FR-12217, D-006).

    Os alcances que o registro admite são três, e o banco os confere. O grupo segue como seleção;
    quando é a população inteira que se pode exportar, segue como o recorte, e o histórico continua
    dizendo "todos os aptos".
    """
    leitura = situacao.ler(
        acesso.edital,
        definicao=definir.vigente(acesso.edital),
        perfis=[perfil] if perfil else (list(acesso.designacao.perfis) or None),
        com_autores=False,
        com_saidas=False,
    )
    com_documento = {p.inscricao_id for p in leitura.pessoas if p.incluiveis}
    do_grupo = [
        p.inscricao_id
        for p in (leitura.das(grupo) if grupo in quadros.EXPORTAVEIS else [])
        if p.inscricao_id in com_documento
    ]
    if do_grupo and len(do_grupo) == len(com_documento):
        return nomes.RECORTE, []
    return nomes.SELECAO, do_grupo


@require_http_methods(["POST"])
def verificar(request, edital_id):
    """A verificação: lê e confere tudo, e mostra o resultado antes do download (FR-3684)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    acesso = pode_acessar(ator, edital_id)
    pedido = request.POST.get("alcance")
    perfil = _perfil_pedido(request.POST.get("perfil"), _perfis_no_alcance(acesso))
    if pedido == DO_GRUPO:
        alcance, pessoas = _do_grupo(acesso, request.POST.get("grupo", ""), perfil)
    elif pedido == "todos":
        alcance, pessoas = nomes.RECORTE, []
    else:
        alcance, pessoas = nomes.SELECAO, request.POST.getlist("pessoa")
    if alcance == nomes.SELECAO and not pessoas:
        # No lugar, e não numa página à parte: quem esqueceu de marcar está a um clique (FR-12218).
        return _pagina_do_edital(
            request,
            ator,
            acesso,
            dados=request.POST,
            busca=request.POST.get("q", "").strip()[:100],
            erro=NINGUEM_NO_GRUPO if pedido == DO_GRUPO else NINGUEM_MARCADO,
            status=422,
        )

    def fazer():
        verificacao, comprovante = exportar.verificar(
            ator,
            edital_id=edital_id,
            alcance=alcance,
            perfil_id=perfil if alcance == nomes.RECORTE else "",
            pessoas=pessoas,
            correlation_id=_correlacao(request, "verificar"),
        )
        perfis = {p.id: p.nome for p in definir.perfis_do_edital(verificacao.edital)}
        return marcar_como_privada(
            render(
                request,
                "interface/formalizacao_verificacao.html",
                {
                    "edital": verificacao.edital,
                    "verificacao": verificacao,
                    "comprovante": comprovante,
                    "frase": exportar.frase_do_resultado(
                        verificacao.resultado,
                        len(verificacao.incluidas),
                        len(verificacao.pessoas),
                    ),
                    "alcance": nomes.ROTULO_DO_ALCANCE[verificacao.alcance],
                    "perfil_do_recorte": perfis.get(verificacao.perfil_id, ""),
                    "url_da_lista": quadros.endereco(verificacao.edital, perfil=perfil),
                    "requerimento_por_fora": definir.requerimento_por_fora(
                        verificacao.edital, verificacao.definicao
                    ),
                    "nomes": nomes,
                },
            )
        )

    return _exportando(request, edital_id, fazer)


@require_http_methods(["POST"])
def baixar(request, edital_id):
    """O download do pacote verificado. O comprovante vem no corpo, nunca na URL (FR-3689a)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return _exportando(
        request,
        edital_id,
        lambda: _servir(
            request,
            exportar.baixar(
                ator,
                edital_id=edital_id,
                token=request.POST.get("comprovante", ""),
                correlation_id=_correlacao(request, "baixar"),
            ),
        ),
    )


@require_http_methods(["POST"])
def exportar_pessoa(request, edital_id, inscricao_id):
    """A exportação de uma pessoa só: o ZIP num clique, ou a página com o motivo (FR-3685)."""
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return _exportando(
        request,
        edital_id,
        lambda: _servir(
            request,
            exportar.exportar_pessoa(
                ator,
                edital_id=edital_id,
                inscricao_id=inscricao_id,
                correlation_id=_correlacao(request, "pessoa"),
            ),
        ),
    )


# ---------------------------------------------------------------------------
# A definição, na condução
# ---------------------------------------------------------------------------


def _edital_da_definicao(ator, edital_id):
    """O Edital e o modo da tela: `gravar` para a condução, `ler` para o auditor (FR-3711).

    Outra unidade ou inexistente é 404; no escopo, sem gerir a comissão nem auditar, a recusa que
    diz o que falta — e o setor da formalização está entre os recusados.
    """
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    pode_gravar = pode_gerir_comissao(ator, edital.processo) is not None
    pode_ler = pode_gravar or ator.can("auditoria:consultar")
    require_authorization_base(pode_ler, bases=(*BASES_DA_GESTAO_DA_COMISSAO, BASE_DA_AUDITORIA))
    return edital, pode_gravar


def _designacoes_para_leitura(edital, ator=None, pode=False):
    """As designações vigentes; `revogavel` só para quem designa e nunca a própria (FR-6702)."""
    from processo_seletivo.seguranca.application.acessos import nomes_dos_autores

    vigentes = list(designacoes_vigentes(edital=edital).order_by("designado_em", "id"))
    nomes_legiveis = nomes_dos_autores(
        {d.pessoa for d in vigentes} | {d.designado_por for d in vigentes}
    )
    perfis = {p.id: p.nome for p in definir.perfis_do_edital(edital)}
    return [
        {
            "designacao": d,
            "pessoa": nomes_legiveis.get(d.pessoa, d.pessoa),
            "por": nomes_legiveis.get(d.designado_por, d.designado_por),
            "perfis": [perfis.get(str(p), "Perfil") for p in d.perfis],
            "revogavel": pode and ator is not None and d.pessoa != ator.subject,
        }
        for d in vigentes
    ]


def _quem_designa(ator, edital):
    """O que a seção "Quem acessa os documentos" oferece a este ator (UX-700, UX-701).

    `None` para quem só lê. Para quem designa, as pessoas com o papel e os Perfis do Edital — e o
    formulário só no estado em que a designação cabe, publicado ou encerrado (FR-6706).
    """
    from processo_seletivo.formalizacao.application.designar import ESTADOS_DESIGNAVEIS
    from processo_seletivo.seguranca.application.acessos import nome_legivel

    if pode_designar(ator, edital) is None:
        return None
    vinculos, todas_designadas = designar.oferta_para_designar(ator, edital=edital)
    pessoas = [
        {"identificador": v.pessoa.username, "nome": nome_legivel(v.pessoa)} for v in vinculos
    ]
    return {
        "designavel": edital.status in ESTADOS_DESIGNAVEIS,
        "papel": nomes.NOME_DO_PAPEL,
        "perfis": definir.perfis_do_edital(edital),
        "pessoas": pessoas,
        "todas_designadas": todas_designadas,
    }


def _gravar_a_definicao(request, ator, edital_da_tela, *, requisitos, motivo):
    """Só a definição, ou as duas partes num envio, quando se escolheu quem recebe (FR-12245).

    Devolve a frase do que foi gravado. As recusas são as dos comandos, e nenhuma deixa metade.
    """
    escolhida = request.POST.get("pessoa", "")
    if not escolhida:
        definir.definir(
            actor=ator,
            edital_id=edital_da_tela.id,
            requisitos=requisitos,
            motivo=motivo,
            correlation_id=_correlacao(request, "definir"),
        )
        return "Definição gravada. Ela vale para as próximas consultas e exportações do setor."
    # A base de designar vem antes de procurar a pessoa, como em `designar_na_definicao`.
    designar.edital_da_unidade(ator, edital_da_tela.id)
    disponibilizar.disponibilizar(
        ator,
        edital_id=edital_da_tela.id,
        requisitos=requisitos,
        pessoa=designar.pessoa_da_lista(ator, escolhida, edital=edital_da_tela),
        perfis=request.POST.getlist("perfil"),
        motivo=motivo,
        now=timezone.now(),
        correlation_id=_correlacao(request, "disponibilizar"),
    )
    return (
        "Definição e designação gravadas. O setor já alcança os documentos das pessoas aptas. "
        "Daqui em diante, cada parte se muda em separado."
    )


@require_http_methods(["GET", "POST"])
def definicao(request, edital_id):
    """A definição dos documentos para a formalização, o histórico e quem os acessa (US1).

    **Na primeira vez, as duas partes num envio só** (218, FR-12245): com nada definido e ninguém
    designado, quem pode as duas coisas as grava com um motivo. Depois, cada parte se muda em
    separado. O atalho marca os documentos pedidos na convocação e devolve a tela, sem gravar.
    """
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital_da_tela, pode_gravar = _edital_da_definicao(ator, edital_id)
    requisitos = definir.requisitos_do_edital(edital_da_tela)
    vigente = definir.vigente(edital_da_tela)
    marcados = {str(r) for r in (vigente.requisitos if vigente else [])}
    # O Requerimento fica fora do atalho: ele junta CPF, filiação e endereço, e pede escolha própria
    # (221, D-005).
    do_atalho = {r.id for r in requisitos if not (r.da_inscricao or r.por_modalidade or r.gerado)}
    erro = motivo = pelo_atalho = ""
    if request.method == "POST":
        if not pode_gravar:
            require_authorization_base(False, bases=BASES_DA_GESTAO_DA_COMISSAO)
        marcados = set(request.POST.getlist("requisito"))
        motivo = request.POST.get("motivo", "")
        if request.POST.get("atalho") == "convocacao":
            marcados |= do_atalho
            pelo_atalho = "Marcados os documentos pedidos na convocação. Nada foi gravado ainda."
        else:
            try:
                gravado = _gravar_a_definicao(
                    request, ator, edital_da_tela, requisitos=sorted(marcados), motivo=motivo
                )
            except DomainError as recusa:
                if not _recusa_de_negocio(recusa):
                    raise
                erro = recusa.detail
            else:
                request.session["aviso_da_definicao"] = gravado
                return redirect(
                    reverse("interface:formalizacao-definicao", args=[edital_da_tela.id])
                )
    from processo_seletivo.interface.navegacao import declarar_secao

    declarar_secao(request, "interface:lista")
    quem_designa = _quem_designa(ator, edital_da_tela)
    designacoes = _designacoes_para_leitura(edital_da_tela, ator, pode=quem_designa is not None)
    # As duas partes num envio: só enquanto nenhuma existe, e a quem pode as duas (D-008).
    num_gesto = bool(
        pode_gravar
        and requisitos
        and vigente is None
        and not designacoes
        and quem_designa
        and quem_designa["designavel"]
        and quem_designa["pessoas"]
    )
    return marcar_como_privada(
        render(
            request,
            "interface/formalizacao_definicao.html",
            {
                "processo": edital_da_tela.processo,
                "edital": edital_da_tela,
                "requisitos": requisitos,
                "marcados": marcados,
                "pode_gravar": pode_gravar,
                "historico": definir.historico(edital_da_tela, requisitos),
                "designacoes": designacoes,
                "quem_designa": quem_designa,
                "num_gesto": num_gesto,
                "tem_atalho": bool(do_atalho),
                "pelo_atalho": pelo_atalho,
                "pessoa_escolhida": request.POST.get("pessoa", ""),
                "perfis_escolhidos": request.POST.getlist("perfil"),
                "designacao_feita": (
                    designacao := request.session.pop("aviso_da_designacao", None)
                ),
                "erro_da_designacao": request.session.pop("erro_da_designacao_na_definicao", ""),
                "exportacoes": _historico_de_exportacoes(edital_da_tela)[0],
                "erro": erro,
                "motivo": motivo,
                "aviso": (aviso := request.session.pop("aviso_da_definicao", None)),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10002).
                "em_seguida": continuidade.depois_do_ato(aviso or designacao, edital_da_tela, ator),
            },
            status=422 if erro else 200,
        )
    )


# ---------------------------------------------------------------------------
# Designar e revogar pela presidência, na definição (revisão de 12/11/2026, D-025)
# ---------------------------------------------------------------------------


def _de_volta_a_quem_acessa(edital_id):
    url = reverse("interface:formalizacao-definicao", args=[edital_id])
    return redirect(f"{url}#quem-acessa")


def _recusa_de_negocio(recusa):
    """A recusa que volta à seção com a frase (UX-702): motivo, papel, autodesignação, vigente."""
    return recusa.status in (409, 422) or recusa.code == nomes.AUTODESIGNACAO


@require_http_methods(["POST"])
def designar_na_definicao(request, edital_id):
    """A designação nova pela seção "Quem acessa os documentos" (FR-6700 a FR-6702, UX-700).

    **O mesmo comando da tela de acessos**, que confere o escopo e a base de novo, dentro da
    transação, depois de trancar o Processo: a presidência que mudou entre esta view e a gravação
    é recusada ali. A primeira conferência, aqui, vem antes de procurar a pessoa: quem não designa
    recebe a recusa de autorização, e não aprende pelo erro quem é pessoa institucional.
    """
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        edital_da_tela, _ = designar.edital_da_unidade(ator, edital_id)
        designar.designar(
            ator,
            edital_id=edital_da_tela.id,
            # Só entre as pessoas que esta tela ofereceu (134, FR-6731), e não entre as
            # institucionais: é o que deixa a pessoa de treino ser designada no Edital de treino.
            pessoa=designar.pessoa_da_lista(
                ator, request.POST.get("pessoa", ""), edital=edital_da_tela
            ),
            perfis=request.POST.getlist("perfil"),
            motivo=request.POST.get("motivo", ""),
            now=timezone.now(),
            correlation_id=_correlacao(request, "designar"),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        if not _recusa_de_negocio(recusa):
            raise
        request.session["erro_da_designacao_na_definicao"] = recusa.detail
        return _de_volta_a_quem_acessa(edital_id)
    request.session["aviso_da_designacao"] = "Designação gravada. Vale na próxima ação da pessoa."
    return _de_volta_a_quem_acessa(edital_id)


@require_http_methods(["POST"])
def revogar_na_definicao(request, edital_id, designacao_id):
    """A revogação de qualquer designação deste Edital, com motivo (FR-6703).

    Designação de outro Edital ou de outra unidade é inexistente aqui (FR-6707).
    """
    ator = _ator(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        designar.revogar(
            ator,
            designacao_id=designacao_id,
            edital_id=edital_id,
            motivo=request.POST.get("motivo", ""),
            now=timezone.now(),
            correlation_id=_correlacao(request, "revogar"),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        if not _recusa_de_negocio(recusa):
            raise
        request.session["erro_da_designacao_na_definicao"] = recusa.detail
        return _de_volta_a_quem_acessa(edital_id)
    request.session["aviso_da_designacao"] = (
        "Designação revogada. A pessoa perde o acesso na próxima ação."
    )
    return _de_volta_a_quem_acessa(edital_id)
