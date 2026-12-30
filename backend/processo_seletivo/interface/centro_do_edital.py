"""O Centro de Controle do Edital (136): a página do Edital quando há andamento (138). Só leitura.

**Na rota do Edital** (138, FR-4860). A `136` o pôs numa rota própria, ao lado do detalhe, durante
a validação com operadores. Em 10/11/2026 o usuário dispensou a validação e decidiu que o Centro
mora na rota do Edital (D-001 da `138`): `views.detalhe` lê o Edital uma vez e chama `desenhar`
quando a derivação devolve andamento, e o detalhe quando não devolve.

**A leitura é a do detalhe, uma só** (FR-4705 da `136`, FR-4861 da `138`). A porta, a segregação, o
conjunto de ações, as Retificações em curso, o andamento e os destinos do marco chegam prontos em
`views.LeituraDoEdital`. Este módulo não importa `views`: só compõe (`centro.py`) e desenha.

**Nenhum ato.** Todo botão leva à tela real do ato, que continua sendo a que autoriza e a que
recusa: prever não é autorizar.
"""

from django.conf import settings
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from processo_seletivo.coincidencias.application import selectors as coincidencias
from processo_seletivo.interface import (
    acoes,
    andamento,
    centro,
    comunicados,
    edital_exportado,
    quem_faz_o_que,
)
from processo_seletivo.interface import conceitos as c
from processo_seletivo.interface import providencias as prov
from processo_seletivo.publicacoes.application.atendimento import contato_vigente
from processo_seletivo.publicacoes.application.leitura_do_nao_publicado import le_o_conteudo


def _linha_da_validade(edital):
    from django.utils import timezone

    from processo_seletivo.divulgacao.application import validade

    return validade.frase_da_gestao(validade.situacao_da_validade(edital, timezone.now()))


def _por_intencao(leitura):
    """O cartão "Precisa fazer outra coisa?" (198, OP-2): o conjunto da `104`, repartido.

    Nenhuma consulta para quem pratica o que o cartão mostra (SC-3806): a condução e o Processo
    ativo vêm do alcance que o andamento já leu, e o comunicado, do bloco que a página já montou.
    O aviso é a pergunta de `base_do_aviso` para o resultado — o papel que envia, ou a condução —,
    com a chave do envio (FR-10018), o Processo que ainda aceita avisos e, desde 21/12, algo a
    avisar (`avisos.ha_o_que_avisar`): uma ou duas consultas, só para quem envia.
    """
    from processo_seletivo.avisos.application.comando import envio_habilitado
    from processo_seletivo.interface import avisos

    edital, alcance = leitura.edital, leitura.andamento.alcance
    aviso = (
        envio_habilitado()
        and alcance.ativo
        and (leitura.ator.can("aviso:enviar") or alcance.conduz)
        and avisos.ha_o_que_avisar(edital, conduz=alcance.conduz)
    )
    return acoes.por_intencao(
        edital,
        leitura.conjunto,
        comunicado=comunicados.no_cartao_por_intencao(edital, leitura.comunicados_no_centro),
        aviso=aviso,
        conduz=alcance.conduz,
        suspensoes=(leitura.suspensao_no_centro or {}).get("historico"),
        acompanhamento=(
            settings.CENTRAL_DE_CAPTACAO
            and alcance.conduz
            and edital.status == type(edital).Status.PUBLICADO
        ),
    )


def desenhar(request, leitura):
    """O Centro, a partir da leitura do Edital. Quem chama garante que há andamento."""
    edital, dados = leitura.edital, leitura.andamento
    composto = centro.compor(
        edital,
        dados,
        documentos=leitura.documentos,
        em_curso=leitura.em_curso,
        alcance=dados.alcance,
    )
    abertas, no_edital = coincidencias.casos_na_fila(ator=leitura.ator, edital=edital)
    intencoes = _por_intencao(leitura)
    return render(
        request,
        "interface/centro_do_edital.html",
        {
            "edital": edital,
            "centro": composto,
            # O Edital exportado (253): a entrada de exportar, a quem elabora, e o lembrete do que
            # a origem tinha, no Edital que partiu de um arquivo. Uma consulta à trilha.
            "pode_exportar": edital_exportado.pode_exportar(leitura.ator, edital),
            "refazer_do_importado": edital_exportado.na_pagina_do_edital(edital),
            "fase": centro.fase_consultada(composto, request.GET.get("fase")),
            "andamento": dados,
            "linha_das_inscricoes": andamento.linha_das_inscricoes(dados.inscricoes),
            # **Quem faz o quê** (161, FR-6900, FR-6901): só para quem já vê "Onde cada lista está".
            # Para os demais, nem a leitura das bases roda — o Centro custa o de antes (FR-6924).
            "quem_faz_o_que": (
                quem_faz_o_que.ler(edital, composto, dados) if composto.ve_a_matriz else None
            ),
            # O contato em vigor (238, UX-4103).
            "contato": contato_vigente(edital.id),
            "ator_subject": getattr(leitura.ator, "subject", ""),
            # **Chegar com o bloco aberto** (200, FR-10312): "Ver no Centro", de "Aguardando outros
            # responsáveis", manda `?quem=1`, e o `details` vem aberto do servidor. A âncora sozinha
            # dependia de o navegador abrir o `details` pelo fragmento, o que nem todos fazem; e um
            # script para isso seria o primeiro desta tela (code review do #664).
            "abrir_quem_faz_o_que": request.GET.get("quem") == "1",
            # A validade do processo seletivo ao lado da situação administrativa (187, FR-8941,
            # FR-8946): "Encerrado" não aparece sozinho quando a reserva ainda vale.
            "linha_da_validade": _linha_da_validade(edital),
            "porque_nada": "" if composto.tem_algo else prov.porque_nada(dados, edital),
            # A "Atenção" das Etapas sem efeito no GPS (127, FR-4087), a mesma frase do detalhe.
            "frase_da_atencao": prov.frase_da_atencao(dados.atencoes),
            # **Os destinos dos marcos a quem não vê a matriz** (127, FR-4108). Quem vê a matriz os
            # lê em "Onde cada lista está"; os demais — quem só divulga resultado, por exemplo —
            # chegavam por eles no detalhe sem abrir a matriz, e sem eles voltaria o `ACH-40`.
            "perfis_com_destinos": (
                [] if dados.ve_a_matriz else [perfil for perfil in dados.perfis if perfil.destinos]
            ),
            # A principal do conjunto é o ato do Edital, e vem cheia como no detalhe — a não ser
            # que a pessoa tenha o que fazer, e então a principal é isso (127, FR-4088).
            "peso_da_principal": "secundario" if composto.tem_sua else "",
            "documentos": leitura.documentos,
            "retificacoes_em_curso": leitura.em_curso,
            # "Nenhuma em curso" só a quem as leria (112, FR-3510).
            "le_retificacoes_em_curso": le_o_conteudo(leitura.ator),
            "participantes": leitura.participantes,
            "pendencias": leitura.pendencias,
            # O que foi para "Precisa fazer outra coisa?" sai daqui: cada ação num lugar só (198,
            # FR-10023). A ação com motivo fica, como estava (FR-10018).
            "grupo": acoes.hierarquia(intencoes.restantes(leitura.conjunto)),
            "intencoes": intencoes,
            "pode_ver_avisos": leitura.pode_ver_avisos,
            # A fila precisa ser encontrável pela navegação normal; a autorização da própria fila
            # continua sendo a barreira, e a contagem não existe para quem não alcança caso algum.
            "coincidencias_abertas": abertas,
            # Também sem caso em aberto (190): o definitivo e o dissolvido continuam consultáveis.
            "coincidencias_no_edital": no_edital,
            # O que só o detalhe oferecia ao Edital publicado, nas mesmas condições (138, FR-4871).
            "pode_conversar_com_o_assistente": leitura.pode_conversar_com_o_assistente,
            "assistente_na_pagina_publica": leitura.assistente_na_pagina_publica,
            "conducao_do_imutavel": leitura.conducao_do_imutavel,
            # Os comunicados do Edital no cartão "Documentos publicados" (192, FR-9466).
            "comunicados_no_centro": leitura.comunicados_no_centro,
            # A suspensão das inscrições: o retorno do ato e o histórico (194, FR-9658).
            "suspensao_no_centro": leitura.suspensao_no_centro,
            # O retorno do ato que acabou de acontecer (138, FR-4865): publicar e encerrar chegam
            # aqui.
            "conferencia_do_ato": leitura.conferencia_do_ato,
            # **A publicação das convocações, ao lado dos documentos publicados** (149, FR-5737).
            # Só com a fase Convocação começada, e lida da composição que a página já fez: nenhuma
            # consulta nova. Antes dela, o único caminho era a seção das pendentes por publicação.
            "publicacao_das_convocacoes": any(
                fase.chave == c.CONVOCACAO and fase.andamento in (c.EM_CURSO, c.CONCLUIDA)
                for fase in composto.fases
            ),
        },
    )


@require_http_methods(["GET"])
def centro_do_edital(request, edital_id):
    """O endereço da `136`, que leva à página do Edital com os mesmos parâmetros (138, FR-4863).

    **Sem porta própria** (D-003 da `138`). A resposta é a mesma para qualquer identificador, e a
    página de destino aplica a dela: o Edital de outra unidade e o inexistente dão o mesmo 404 lá.
    O fragmento não chega ao servidor; o navegador o reaplica depois do redirecionamento.
    """
    destino = reverse("interface:detalhe", args=[edital_id])
    consulta = request.META.get("QUERY_STRING", "")
    return redirect(f"{destino}?{consulta}" if consulta else destino)
