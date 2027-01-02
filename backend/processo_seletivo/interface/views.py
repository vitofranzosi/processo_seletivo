"""Views da interface administrativa.

Cada view invoca a camada de aplicação — nunca modelos direto, nunca a própria API por HTTP.
A decisão de autorização continua no backend: ocultar uma ação na tela é conveniência, não
fronteira de segurança (FR-002).
"""

import hashlib
import json
import logging
import re
import secrets
from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.http import Http404, HttpResponse, JsonResponse, QueryDict
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from django.utils.html import escape
from django.utils.http import urlencode
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_http_methods

from processo_seletivo.agendamento.application import leitura as leitura_da_agenda
from processo_seletivo.agendamento.domain.nomes import ROTULOS_DA_TRILHA as ROTULOS_DA_AGENDA
from processo_seletivo.auditoria import selectors as auditoria_selectors
from processo_seletivo.auditoria.application import record_event
from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.avaliacoes.application import avaliacao as avaliacao_app
from processo_seletivo.avaliacoes.application import distribuicao as distribuicao_app
from processo_seletivo.avaliacoes.application import ficha as ficha_app
from processo_seletivo.avaliacoes.application import impedimento as impedimento_app
from processo_seletivo.avaliacoes.application import mesa as mesa_app
from processo_seletivo.avaliacoes.application import selectors as avaliacao_selectors
from processo_seletivo.avaliacoes.application.aviso_da_programacao import (
    ROTULOS_DA_TRILHA as ROTULOS_DA_PROGRAMACAO,
)
from processo_seletivo.avaliacoes.application.mesa import (
    BASE_DA_MESA,
    CONSULTAR_DOCUMENTO,
    INTEGRIDADE,
)
from processo_seletivo.avaliacoes.application.trilha import auditar as auditar_ato
from processo_seletivo.avaliacoes.domain import barema
from processo_seletivo.avaliacoes.domain.conjunto import recusa_por_inscricoes_em_curso
from processo_seletivo.avaliacoes.domain.formas import Forma
from processo_seletivo.avaliacoes.domain.previsao import (
    avaliacoes_previstas,
    forma_publicada,
    rotulos,
)
from processo_seletivo.avisos.application import lembretes
from processo_seletivo.avisos.application import pendencias as avisos_pendencias
from processo_seletivo.classificacao.application import explicacao as explicacao_da_ordem
from processo_seletivo.classificacao.application import (
    lista_vazia,
    ordem_antes_da_verificacao,
    ordem_sem_resultado,
)
from processo_seletivo.classificacao.application.calculo import calcular_ordem
from processo_seletivo.classificacao.application.corte import (
    calcular_corte,
    corte_por_id,
    divergencias_da_reproducao,
    estado_do_corte,
    geracao_do_corte,
    geracao_sobre_o_ato,
    linha_do_quadro,
    nomes_do_corte,
    reproduzir_corte,
)
from processo_seletivo.classificacao.application.emissao import assinatura_da_proposta, emitir_ordem
from processo_seletivo.classificacao.application.emissao_do_corte import (
    assinatura_da_proposta as assinatura_do_corte,
)
from processo_seletivo.classificacao.application.emissao_do_corte import (
    continuar_corte,
    emitir_corte,
    previa_da_continuacao,
)
from processo_seletivo.classificacao.application.selectors import (
    ato_por_id,
    ato_vigente,
    estado_do_marco,
    mudancas_desde_o_anterior,
    nomear_criterios,
    nomear_grupos,
    nomes_do_ato,
    posicoes_do_ato,
    sucessor_de,
)
from processo_seletivo.classificacao.application.selectors import (
    historico as historico_da_ordenacao,
)
from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.classificacao.domain.nomes import nomes_do_marco
from processo_seletivo.comissoes.application import selectors as comissao_selectors
from processo_seletivo.comissoes.application.acesso import quem_administra_os_acessos
from processo_seletivo.comissoes.domain.autorizacao import (
    BASE_DA_PRESIDENCIA_DO_PROCESSO,
    BASE_DE_GESTAO_DA_COMISSAO,
    BASES_DA_GESTAO_DA_COMISSAO,
    PERMISSAO_SISTEMICA,
    pode_atuar_na_etapa,
    pode_gerir_comissao,
)
from processo_seletivo.comissoes.domain.etapas import (
    conteudo_vigente,
    etapa_vigente,
    etapas_vigentes,
    evento_vigente,
)
from processo_seletivo.comissoes.models import Funcao
from processo_seletivo.convocacao.domain import atendimento as atendimento_da_convocacao
from processo_seletivo.convocacao.domain import orientacao as da_orientacao
from processo_seletivo.convocacao.domain import vocabulario_dos_documentos
from processo_seletivo.divulgacao.application import validade as validade_app
from processo_seletivo.divulgacao.application.publicar import (
    assinatura_da_previa,
    recusa_do_prazo_novo,
)
from processo_seletivo.divulgacao.application.publicar import (
    publicar_resultado as publicar_resultado_do_marco,
)
from processo_seletivo.divulgacao.application.selectors import (
    divulgacao_do_ato,
    lista_da_publicacao,
)
from processo_seletivo.divulgacao.application.selectors import (
    historico_do_marco as historico_das_publicacoes,
)
from processo_seletivo.divulgacao.application.selectors import (
    vigente_do_marco as publicacao_vigente_do_marco,
)
from processo_seletivo.divulgacao.domain.conteudo import compor as compor_divulgacao
from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista
from processo_seletivo.divulgacao.domain.publicabilidade import aferir as aferir_publicabilidade
from processo_seletivo.divulgacao.models import Natureza
from processo_seletivo.duvidas.application import habilitacao as habilitacao_do_assistente
from processo_seletivo.duvidas.application.perguntar import PERMISSAO as PERMISSAO_DO_PILOTO
from processo_seletivo.editais.application import anexos as anexos_command
from processo_seletivo.editais.application import exportacao as edital_exportado_command
from processo_seletivo.editais.application import grupos as grupos_command
from processo_seletivo.editais.application import modelos_de_etapa as modelos_de_etapa_command
from processo_seletivo.editais.application import residencia as residencia_command
from processo_seletivo.editais.application import teto as teto_command
from processo_seletivo.editais.application import validade as validade_command
from processo_seletivo.editais.application.aplicacao import gravar_aplicacao
from processo_seletivo.editais.application.draft import (
    advertencias_do_numero_digitado,
    replace_draft,
)
from processo_seletivo.editais.application.identificacao import update_edital_identification
from processo_seletivo.editais.application.modelos import APLICAR as OPERACAO_DE_MODELO
from processo_seletivo.editais.application.modelos_de_referencia import (
    OPERACAO as OPERACAO_DE_REFERENCIA,
)
from processo_seletivo.editais.application.reaproveitamento import (
    OPERACAO as OPERACAO_DE_REAPROVEITAMENTO,
)
from processo_seletivo.editais.application.reaproveitamento import (
    com_resumo_da_origem,
    o_que_sera_descartado,
    origens_elegiveis,
    rascunho_vazio,
    reaproveitar_edital,
)
from processo_seletivo.editais.application.requerimento import (
    atualizar_requerimento_de_matricula,
)
from processo_seletivo.editais.domain import aplicacao as regra_da_aplicacao
from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.editais.domain import duplicacao, marcos, nomes_do_sorteio
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.editais.domain import modelos_de_etapa as modelos_de_etapa_domain
from processo_seletivo.editais.domain.calendario import vencido
from processo_seletivo.editais.domain.duplicacao import duplicar_perfil
from processo_seletivo.editais.domain.etapas import PAPEL_COM_ARTIGO
from processo_seletivo.editais.domain.modelos_de_etapa import (
    DECISAO_A_CONFIRMAR as DECISAO_DO_MODELO,
)
from processo_seletivo.editais.domain.perfis import listas_reservadas
from processo_seletivo.editais.domain.reaproveitamento import ReferenciaNaoMapeada
from processo_seletivo.editais.domain.recortes import (
    FRASE_DA_MODALIDADE_APONTADA,
    NOME_DA_AMPLA,
    ROTULO_DA_AMPLA,
    com_o_nome_curto,
    ha_homonima_da_ampla,
    recortes_do_perfil,
)
from processo_seletivo.editais.domain.regras_usuais_do_sorteio import REGRAS_USUAIS
from processo_seletivo.editais.domain.teto import CAMPO as CAMPO_DO_TETO
from processo_seletivo.editais.domain.validation import (
    ATO_DE_PUBLICACAO,
    CARACTERE_SEM_GRAFIA,
    CODIGOS_DA_NUMERACAO_DIGITADA,
    RECURSO_SEM_RESPOSTA,
    REMISSAO_PELO_TITULO,
    fatos_do_conteudo_publicado,
    validate_for_publication,
)
from processo_seletivo.editais.models.anexos import ArtefatoAnexo
from processo_seletivo.editais.models.perfis import MarcoClassificatorio
from processo_seletivo.formalizacao.domain.nomes import ROTULOS_DA_TRILHA as ROTULOS_DA_FORMALIZACAO
from processo_seletivo.inscricoes.application.consulta import (
    CONSULTAR,
    consulta_de_inscricoes,
    documento_para_consulta,
    identidade_para_conferencia,
    inscricao_para_consulta,
)
from processo_seletivo.inscricoes.application.suspensao import suspensao_aberta
from processo_seletivo.interface import (
    a_distribuir,
    acoes,
    agenda_na_distribuicao,
    agora_na_classificacao,
    agora_na_convocacao,
    alcance_da_desistencia,
    andamento,
    atividades,
    atos,
    atos_processo,
    atos_retificacao,
    camadas_do_portal,
    centro_do_edital,
    conceitos,
    conducao_da_convocacao,
    conducao_do_marco,
    conferencia_da_ordem,
    conferencia_do_texto,
    conteudo_da_conferencia,
    continuidade,
    demonstracao,
    duvidas_dos_visitantes,
    encerramento,
    etapa_explicada,
    forms,
    identidade,
    leitura_do_sorteio,
    lista_de_processos,
    mapa_do_certame,
    mudanca_do_calculo,
    navegacao,
    orientacao_da_convocacao,
    origens,
    pagina_do_processo,
    percurso,
    pessoa_da_conferencia,
    porque_da_ordem,
    providencias,
    quadro_da_convocacao,
    quem_avanca,
    quem_faz_o_que,
    relatorio_do_edital,
    resultado_preliminar,
    revisao,
    vagas_a_definir,
    vagas_explicadas,
    versao_base,
)
from processo_seletivo.interface import agenda as agenda_dos_editais
from processo_seletivo.interface import aplicacao as aplicacao_ui
from processo_seletivo.interface import aplicacao_na_retificacao as gesto_na_retificacao
from processo_seletivo.interface import avisos as avisos_da_interface
from processo_seletivo.interface import equipe as equipe_do_processo
from processo_seletivo.interface import importacao as importacao_porta
from processo_seletivo.interface import modelos_de_etapa as modelos_de_etapa_ui
from processo_seletivo.interface import retificacao as retificacao_ui
from processo_seletivo.interface import supervisao as supervisao_do_processo
from processo_seletivo.interface import visao_geral as visao_institucional
from processo_seletivo.interface.agenda import DIAS_DA_SEMANA
from processo_seletivo.interface.conducao import CONDUCAO_DA_RETIFICACAO
from processo_seletivo.interface.porta_do_nao_publicado import exigir_a_leitura
from processo_seletivo.interface.templatetags import interface_extras
from processo_seletivo.interface.templatetags.interface_extras import motivo_sem_jargao
from processo_seletivo.portal.arquivos import (
    ArquivoIndisponivel,
    copia_verificada,
    entregar,
    entregar_e_registrar_ao_fim,
)
from processo_seletivo.processos.application.commands import (
    add_edital,
    create_process_with_first_edital,
)
from processo_seletivo.processos.application.selectors import (
    contar_por_situacao,
    editais_da_unidade,
    listar_processos,
    obter_edital,
)
from processo_seletivo.processos.domain.finalizacao import (
    PROCESSO_FINAL,
    ensure_processo_accepts_changes,
    pending_editais,
)
from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application import leitura_do_nao_publicado
from processo_seletivo.publicacoes.application.aplicacao import criar_retificacao_com_gestos
from processo_seletivo.publicacoes.application.atendimento import contato_vigente
from processo_seletivo.publicacoes.application.contexto_do_ato import (
    fechos_previstos,
    unidade_para_o_compositor,
)
from processo_seletivo.publicacoes.application.papel_do_recorte import frase_do_ato
from processo_seletivo.publicacoes.application.publish_edital import edital_snapshot
from processo_seletivo.publicacoes.application.retificacoes import (
    advertencias_do_ato,
    advertencias_do_vigente,
    alteracoes_declaradas,
    conferir_alteracoes,
    conteudo_base,
    edit_retification,
)
from processo_seletivo.publicacoes.application.selectors import (
    effective_version,
    homologar_fecharia_a_publicacao,
    impede_por_segregacao,
    participantes_do_edital,
    versao_vigente_da_requisicao,
)
from processo_seletivo.publicacoes.domain.changes import apply_changes
from processo_seletivo.publicacoes.domain.elevacao import elevar
from processo_seletivo.publicacoes.domain.fusao import aplicar as aplicar_alteracoes
from processo_seletivo.publicacoes.domain.fusao import fundir
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import REDACAO_VIGENTE
from processo_seletivo.publicacoes.infrastructure import humano
from processo_seletivo.publicacoes.infrastructure.pdf import MODO_PREVIA, render_edital_pdf
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from processo_seletivo.recursos.application import admitir as recursos_admitir
from processo_seletivo.recursos.application import julgar as recursos_julgar
from processo_seletivo.recursos.application import selectors as recursos_selectors
from processo_seletivo.recursos.domain.elegibilidade import RAZOES, impedimento
from processo_seletivo.recursos.models import AtoDeInstrucao, Recurso
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento
from processo_seletivo.resultados.application import consolidacao as consolidacao_app
from processo_seletivo.resultados.application import ocorrencia as ocorrencia_app
from processo_seletivo.resultados.application import prontidao as prontidao_013
from processo_seletivo.resultados.application import selectors as resultado_selectors
from processo_seletivo.resultados.domain import deliberacao as deliberacao_da_etapa
from processo_seletivo.seguranca.acessos import GERIR as GERIR_ACESSOS
from processo_seletivo.seguranca.application.authorization import (
    base_de_permissao,
    frase_do_aviso,
    require_authorization_base,
    require_permission,
)
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.arquivos import aceitar, tamanho_legivel
from processo_seletivo.shared.http import marcar_como_privada
from processo_seletivo.shared.leitura_unica import leitura_unica
from processo_seletivo.shared.politica_de_conteudo import (
    CABECALHO as CABECALHO_DA_POLITICA,
)
from processo_seletivo.shared.politica_de_conteudo import (
    POLITICA_DA_PREVIA_DO_EMAIL,
)
from processo_seletivo.shared.tempo import ZONA as ZONA_INSTITUCIONAL
from processo_seletivo.sorteios.application import conferencia as conferencia_do_sorteio
from processo_seletivo.unidades.application import selectors as unidades_selectors
from processo_seletivo.unidades.application.autoridades import cadastrar as cadastrar_autoridade
from processo_seletivo.unidades.application.autoridades import corrigir as corrigir_autoridade
from processo_seletivo.unidades.application.autoridades import encerrar as encerrar_autoridade
from processo_seletivo.unidades.domain import nomes as nomes_das_unidades
from processo_seletivo.unidades.domain import vigencia as vigencia_de_autoridade
from processo_seletivo.unidades.domain.nomes import GERIR as GERIR_AUTORIDADES
from processo_seletivo.unidades.domain.rotulos import rotulo_da_autoridade
from processo_seletivo.verificacao.application import mesa as verificacao_na_mesa
from processo_seletivo.verificacao.application.ganchos import ENCAMINHAR_AO_VIVO

# `ACOES_POR_SITUACAO` foi removido: era a segunda fonte de verdade que FR-023 proíbe, e ela **já
# divergia**. O mapa não conhecia `Cancelar`, então um gestor via a ação no detalhe do Edital e a
# listagem, ao lado, afirmava que não havia nenhuma — a mesma contradição do achado 08, um nível
# acima. `acoes.do_edital` é agora o único lugar que responde à pergunta.


def _sem_espacos(texto):
    return " ".join((texto or "").split()).casefold()


@require_http_methods(["GET"])
def lista(request):
    """A página inicial da gestão: a faixa de trabalho e os Processos, recortados (129).

    **Duas leituras distintas, e de propósito.** A faixa "Ações disponíveis para você" lê os
    Editais da **unidade inteira** (FR-4323): Edital encerrado ainda convoca e recebe recurso, e um
    recorte que alcançasse a faixa esconderia trabalho (D-006). A lista lê só a página. Os Editais
    da página saem da mesma leitura da faixa, agrupados por Processo — um `prefetch` seria uma
    consulta a mais, que some quando a página vem vazia, e o custo mudaria com a aba (FR-4327).

    **A linha diz fatos, e não ações** (variante V1, D-003): a lista não chama mais
    `acoes.do_edital` por Edital, e o custo que crescia com o acervo para quem exporta para
    matrícula — duas consultas por Edital — saiu com a coluna (D-007).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)

    recorte = lista_de_processos.recorte_de(request.GET)
    editais = list(editais_da_unidade(actor=ator))
    # **A validade de todos os Editais da unidade, em lote** (187, FR-8950 a FR-8952): quatro
    # consultas, quantos Editais houver. Todos, e não só os da página, porque o filtro escolhe os
    # Processos antes de paginar — e um Processo entra quando algum Edital dele atende (D-013).
    validades = validade_app.leituras_em_lote(editais)
    filtrados = None
    if recorte.validade:
        filtrados = {
            edital.processo_id
            for edital in editais
            if validade_app.atende(validades[edital.id], recorte.validade)
        }
    contagem = contar_por_situacao(actor=ator, busca=recorte.busca, processo_ids=filtrados)
    total = (
        contagem.encontrados_no_total
        if recorte.busca
        else (contagem.todos if recorte.grupo is None else contagem.por_grupo[recorte.grupo])
    )
    pagina = lista_de_processos.paginar(recorte, total)
    processos = list(
        listar_processos(
            actor=ator, grupo=recorte.grupo, busca=recorte.busca, processo_ids=filtrados
        )[pagina.inicio : pagina.inicio + lista_de_processos.POR_PAGINA]
    )

    # **A entrada de quem homologa e de quem publica** (103, FR-2706, D-002): uma consulta para a
    # unidade inteira (FR-2707). Serve à marca da linha e à faixa, que a recebe pronta.
    em_curso = atos_retificacao.em_curso_por_edital((edital.id for edital in editais), ator)
    por_processo = {}
    for edital in editais:
        edital.retificacoes_em_curso = em_curso.get(edital.id, [])
        por_processo.setdefault(edital.processo_id, []).append(edital)

    # A base contextual da 011: sem isto a tela decide só por `ator.permissions` e diz a quem
    # preside uma comissão que sua conta não possui papel algum.
    vinculos = {v.processo_id: v for v in comissao_selectors.comissoes_da_pessoa(ator)}
    # Integrar a comissão não é geri-la: a lista oferecia as duas telas a qualquer membro, e
    # ambas exigem **gerir** — o link levava ao 404. A porta aqui é a mesma de
    # `pode_gerir_comissao`, resolvida sobre os vínculos já lidos para não custar uma consulta
    # por Processo.
    gere_por_papel = ator.can("comissao:gerir")
    for processo in processos:
        processo.editais_da_linha = por_processo.get(processo.id, [])
        for edital in processo.editais_da_linha:
            # O título do Edital só quando difere do do Processo (FR-4318): na maioria repete, e a
            # linha compacta não tem por que dizer a mesma coisa duas vezes.
            edital.titulo_difere = _sem_espacos(edital.title) != _sem_espacos(processo.title)
            # A validade, ao lado do estado, e nunca coluna (FR-8950, UX-1107).
            edital.frase_da_validade, edital.validade_em_destaque = validade_app.frase_da_lista(
                validades[edital.id], recorte.validade
            )
        processo.vinculo = vinculos.get(processo.id)
        # E a recíproca: **quem pode gerir vê o caminho**, ainda que não integre a comissão. O
        # gestor com `comissao:gerir` que não fosse membro não recebia link nenhum para a comissão
        # nem para a alocação — e é justamente ele quem constitui a comissão que ainda não integra.
        # Sem consulta nova: a permissão sistêmica ou a presidência **deste** Processo, sobre os
        # vínculos já lidos.
        processo.pode_gerir = gere_por_papel or (
            processo.vinculo is not None and processo.vinculo.funcao == Funcao.PRESIDENTE
        )

    # O nome do registro de Unidades, e não o código do escopo (FR-4322). Sem registro, o código.
    unidade = unidades_selectors.unidade(ator.institution_scope)
    return render(
        request,
        "interface/lista.html",
        {
            "processos": processos,
            "vinculos": list(vinculos.values()),
            "recorte": recorte,
            "pagina": pagina,
            "contagem": contagem,
            "abas": lista_de_processos.abas(recorte, contagem),
            "filtros_de_validade": lista_de_processos.FILTROS_DE_VALIDADE,
            "sem_filtro_de_validade": lista_de_processos.sem_filtro_de_validade(recorte),
            "frase": (
                lista_de_processos.frase_da_busca(pagina, contagem)
                if recorte.busca
                else lista_de_processos.frase_do_recorte(pagina)
            ),
            "nome_da_unidade": unidade.nome if unidade else ator.institution_scope,
            # Quem não sabe de todos não pode ler que a unidade não tem nenhum (260, FR-16409).
            "conhece_todos": leitura_do_nao_publicado.conhece_todos(ator),
            # Visão Geral, Autoridades e Modelos de aviso saíram da lista para a barra (077,
            # `FR-1740`): a capacidade deles é decidida em `navegacao.py`, e só lá.
            "pode_criar": ator.can("processo:criar"),
            # Quem preside uma comissão tem o que fazer, mesmo sem papel sistêmico.
            "sem_papel": not (ator.permissions or ator.nos_processos or vinculos),
        },
    )


def visao_geral(request):
    """A visão institucional dos Processos Seletivos — acima do Processo (040, `FR-581`).

    **A recusa mora na aplicação, e a tela apenas a antecipa** (Princípio IV). Quem colar o endereço
    sem a capacidade encontra a mesma recusa que a lista esconde: retirar o link não substitui a
    verificação, e é o que a `FR-482` da `033` cobra.

    **Não há 404 de escopo aqui, e a ausência é decisão.** Em tela de objeto, escopo alheio devolve
    "não encontrado" para que objeto inexistente e objeto de outra unidade sejam indistinguíveis.
    Esta página não endereça objeto: é listagem, e listagem de escopo alheio não existe — o ator vê
    o **seu** escopo, sempre, porque o filtro é da consulta.

    Montagem de contexto, e nada além: as derivações moram em `visao_geral.py`, onde se testam sem
    requisição.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # **Pela porta que nomeia o que falta**, e não por `require_permission` (033, `FR-481`). A
    # recusa desta família tem de dizer qual capacidade faltou e a quem pedi-la, e
    # `require_permission` devolve *"A operação não é permitida"* — verdade, e não acionável.
    # `bases` com **uma**
    # alternativa é uso legítimo — a função recebe o conjunto aceito **naquele ponto de chamada**,
    # e aqui não há vínculo que sirva: não existe "presidir a instituição".
    require_authorization_base(
        ator.can(visao_institucional.CONSULTAR),
        bases=[base_de_permissao("consultar a visão institucional")],
    )

    recorte, linhas, consolidado = visao_institucional.ler(ator, request.GET)
    return render(
        request,
        "interface/visao_geral.html",
        {
            "recorte": recorte,
            "linhas": linhas,
            "consolidado": consolidado,
            "situacoes": Edital.Status.choices,
            "situacoes_do_periodo": visao_institucional.SITUACOES_DO_PERIODO,
            "ordens": visao_institucional.ORDENS,
            "todos_os_anos": visao_institucional.TODOS,
            # O instante da leitura, declarado — a mesma cortesia que a Supervisão já presta.
            "lido_em": timezone.localtime(),
        },
    )


def agenda(request):
    """A Agenda dos Editais: os cronogramas publicados e vigentes da unidade, no tempo (101).

    **Toda identidade da gestão entra, e a ausência de recusa é decisão** (`D-004`, decidida pelo
    usuário em 29/10/2026). A página só mostra o que a página pública de cada Edital já mostra a
    qualquer pessoa, e a lista de Processos já mostra esses Editais a toda identidade do escopo:
    pedir a capacidade da visão institucional excluiria a presidência e a comissão, que conduzem
    os Processos, sem proteger dado nenhum.

    **Não há 404**, pela razão da Visão Geral: é listagem, e o escopo é o filtro da consulta.
    Parâmetro inválido cai no padrão, e identificador alheio é ignorado (`FR-2610`).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return render(
        request,
        "interface/agenda.html",
        {"leitura": agenda_dos_editais.ler(ator, request.GET)},
    )


@require_http_methods(["GET", "POST"])
def criar_processo(request):
    """FR-025 da 003 — FR-004 da 002 estava especificado e o botão apontava para `#`.

    Processo e primeiro Edital nascem juntos porque o domínio não admite um sem o outro. A view
    traduz o formulário e delega ao command, que é quem verifica permissão, unicidade e auditoria.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)

    contexto = {
        "digitado": request.POST if request.method == "POST" else {},
        "ano_corrente": timezone.localtime().year,
        # A chave atravessa o reenvio do formulário: recarregar depois de um erro de preenchimento
        # não pode criar dois Processos quando a segunda tentativa der certo.
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
    }
    contexto["contato"] = forms.contato_do_formulario(contexto["digitado"])
    if request.method == "GET":
        return render(request, "interface/processo_criar.html", contexto)

    try:
        processo, _ = create_process_with_first_edital(
            actor=ator,
            data=_processo_do_formulario(request.POST),
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=request.correlation_id,
        )
    except RecusaDoFormulario as exc:
        return render(
            request,
            "interface/processo_criar.html",
            _com_recusas(contexto, exc.recusas),
            status=422,
        )
    except ValueError as exc:
        # Recusa sem campo conhecido continua em texto: apontar um campo qualquer seria pior.
        return render(
            request,
            "interface/processo_criar.html",
            _com_recusas(contexto, [{"mensagem": str(exc), "ancora": ""}]),
            status=422,
        )
    except DomainError as exc:
        recusas = [{"mensagem": exc.detail, "ancora": CAMPO_DO_CONFLITO.get(exc.code, "")}]
        return render(
            request,
            "interface/processo_criar.html",
            _com_recusas(contexto, recusas),
            status=exc.status,
        )
    return redirect(reverse("interface:processo-detalhe", args=[processo.id]))


@require_http_methods(["GET", "POST"])
def criar_edital(request, processo_id):
    """O segundo Edital do mesmo Processo — o modelo sempre admitiu, e faltava a porta (FR-005).

    Um Processo reúne Editais que podem ter cronogramas próprios, e `add_edital` já existia
    atendendo à API desde a `002`. Pela interface, porém, o único caminho até um Edital era a tela
    que cria o Processo: quem conduzia o certame terminava com o Edital com que o Processo nasceu,
    e acrescentar o segundo exigia sair do sistema.

    **A recusa por estado final fica com o comando.** `ensure_processo_accepts_changes` é quem
    decide, e repetir a regra aqui criaria a segunda derivação que divergiria dela; o que a tela
    faz é não oferecer o botão, que é outra coisa.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    processo = _processo_do_ator(ator, processo_id)
    if not ator.can("edital:criar"):
        # O mesmo 404 que a composição devolve: distinguir "não existe" de "você não pode" diria a
        # quem não alcança que o Processo existe.
        raise Http404

    contexto = {
        "processo": processo,
        "digitado": request.POST if request.method == "POST" else {},
        "ano_corrente": timezone.localtime().year,
        # A chave atravessa o reenvio do formulário: recarregar depois de um erro de preenchimento
        # não pode criar dois Editais quando a segunda tentativa der certo.
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
    }
    contexto["contato"] = forms.contato_do_formulario(contexto["digitado"])
    if request.method == "GET":
        return render(request, "interface/edital_criar.html", contexto)

    def recusado(recusas, status):
        return render(
            request,
            "interface/edital_criar.html",
            _com_recusas(contexto, recusas),
            status=status,
        )

    try:
        edital, _ = add_edital(
            actor=ator,
            processo_id=processo.id,
            data=_edital_do_formulario(request.POST),
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=request.correlation_id,
        )
    except RecusaDoFormulario as exc:
        return recusado(exc.recusas, 422)
    except ValueError as exc:
        # Recusa sem campo conhecido continua em texto: apontar um campo qualquer seria pior.
        return recusado([{"mensagem": str(exc), "ancora": ""}], 422)
    except DomainError as exc:
        return recusado(
            [{"mensagem": exc.detail, "ancora": CAMPO_DO_CONFLITO.get(exc.code, "")}], exc.status
        )
    # Para o Edital recém-criado, e **não** para `compor`: `edital:criar` é do Gestor e
    # `edital:elaborar` não — mandá-lo direto à composição daria 404 justamente a quem acabou de
    # criar o Edital. A página do Edital sabe dizer as duas coisas: oferece elaborar a quem elabora
    # e nomeia a espera a quem não elabora.
    return redirect(reverse("interface:detalhe", args=[edital.id]))


# Os campos obrigatórios, separados por agregado porque **duas telas** os preenchem: a criação do
# Processo pede os dois grupos de uma vez, e o Edital acrescentado a um Processo que já existe pede
# só o segundo. Uma lista única obrigaria a segunda tela a exigir o que ela não tem o que fazer com.
CAMPOS_DO_PROCESSO = {
    "codigo": "Identificação institucional",
    "titulo": "Título do Processo",
}
CAMPOS_DO_EDITAL = {
    "numero": "Número do Edital",
    "ano": "Ano do Edital",
    "titulo_edital": "Título do Edital",
}

# (campo do formulário, rótulo, modelo, campo do modelo). O limite vem de `_meta` em vez de ser
# repetido aqui: campo maior que a coluna vira erro 500 no PostgreSQL, e um número copiado à mão
# se desatualiza em silêncio na primeira migration que mudar o tamanho.
TEXTOS_DO_PROCESSO = (
    ("codigo", "Identificação institucional", ProcessoSeletivo, "institutional_code"),
    ("titulo", "Título do Processo", ProcessoSeletivo, "title"),
)
TEXTOS_DO_EDITAL = (
    ("numero", "Número do Edital", Edital, "number"),
    ("titulo_edital", "Título do Edital", Edital, "title"),
)
TEXTOS_DA_CRIACAO = TEXTOS_DO_PROCESSO + TEXTOS_DO_EDITAL
ANO_MINIMO, ANO_MAXIMO = 2000, 9999

# O campo a que cada recusa do domínio pertence, na criação. `edital_identifier_conflict` nasceu na
# `007` apontando o Edital; aqui a interface o leva até o controle que a pessoa precisa corrigir.
CAMPO_DO_CONFLITO = {
    "institutional_identifier_conflict": "codigo",
    "edital_identifier_conflict": "numero",
}


def _com_recusas(contexto, recusas):
    """O contexto com o resumo e o mapa por campo — a mesma forma das etapas do assistente."""
    return {
        **contexto,
        "erros": recusas,
        "recusas": {r["ancora"]: r["mensagem"] for r in recusas if r["ancora"]},
    }


class RecusaDoFormulario(ValueError):
    """Recusas da tela de criação, uma por campo.

    Existe para que o resumo possa ancorar e a mensagem aparecer junto do controle — o mesmo que
    as etapas do assistente fazem com as recusas do domínio.
    """

    def __init__(self, recusas):
        super().__init__("; ".join(item["mensagem"] for item in recusas))
        self.recusas = recusas


def _recusar(recusas):
    """Interrompe se houver o que recusar. Existe para que cada verificação caiba numa linha."""
    if recusas:
        raise RecusaDoFormulario(recusas)


def _vazios(dados, campos):
    """Uma recusa **por campo**, e não uma frase agregada (FR-033).

    "Preencha: A, B, C." obriga a pessoa a reencontrar cada um dos três; com a recusa presa ao
    campo, o resumo leva até ele.
    """
    return [
        {"mensagem": f"{rotulo} é obrigatório.", "ancora": chave}
        for chave, rotulo in campos.items()
        if not (dados.get(chave) or "").strip()
    ]


def _excedidos(dados, textos):
    return [
        {
            "mensagem": (
                f"{rotulo} excede o máximo de "
                f"{modelo._meta.get_field(campo).max_length} caracteres."
            ),
            "ancora": chave,
        }
        for chave, rotulo, modelo, campo in textos
        if len(dados[chave].strip()) > modelo._meta.get_field(campo).max_length
    ]


def _recusas_do_contato(dados):
    """O que o domínio recusaria no contato, um por campo e de uma vez (238, FR-14002)."""
    contato = forms.contato_do_formulario(dados)
    return [
        {
            "mensagem": frase,
            "ancora": CONTROLE_DO_CAMPO_DE_RAIZ[regra_do_contato.CHAVE_DA_RECUSA[codigo]],
        }
        for codigo, frase in regra_do_contato.problemas(
            contato[regra_do_contato.EMAIL],
            contato[regra_do_contato.TELEFONE],
            contato[regra_do_contato.HORARIO],
        )
    ]


def _ano_do_formulario(dados):
    try:
        ano = int(dados["ano"])
    except ValueError as exc:
        raise RecusaDoFormulario(
            [{"mensagem": f"'{dados['ano']}' não é um ano válido.", "ancora": "ano"}]
        ) from exc
    if not ANO_MINIMO <= ano <= ANO_MAXIMO:
        raise RecusaDoFormulario(
            [
                {
                    "mensagem": (f"O ano do Edital deve estar entre {ANO_MINIMO} e {ANO_MAXIMO}."),
                    "ancora": "ano",
                }
            ]
        )
    return ano


def _edital_do_formulario(dados):
    """Os campos do Edital, traduzidos para o comando.

    Compartilhado com a criação do Processo porque é o **mesmo** Edital: a tela que abre o Processo
    cria o primeiro e a que o acrescenta cria o segundo, e duas validações separadas divergiriam na
    primeira migration que mudasse o tamanho de uma coluna.
    """
    _recusar(_vazios(dados, CAMPOS_DO_EDITAL) + _recusas_do_contato(dados))
    _recusar(_excedidos(dados, TEXTOS_DO_EDITAL))
    return {
        "number": dados["numero"].strip(),
        "year": _ano_do_formulario(dados),
        "title": dados["titulo_edital"].strip(),
        "description": (dados.get("descricao") or "").strip(),
        **forms.contato_do_formulario(dados),
    }


def _processo_do_formulario(dados):
    """Traduz o formulário e recusa o que a persistência não aguentaria (FR-020/SC-007).

    A tela nova entrava direto no command, sem passar pelo serializer que a API usa: o que
    excedesse a coluna atravessava a borda e voltava como 500. Quem decide continua sendo o
    domínio; o que se faz aqui é não deixar o erro chegar ao banco sem forma.

    **Os dois grupos são conferidos juntos, antes de delegar ao do Edital.** Conferir o Processo e
    só depois o Edital devolveria os campos faltantes em duas rodadas — a pessoa corrigiria dois e
    descobriria outros três no reenvio, que é exatamente o que a recusa por campo existe para
    evitar.
    """
    _recusar(
        _vazios(dados, {**CAMPOS_DO_PROCESSO, **CAMPOS_DO_EDITAL}) + _recusas_do_contato(dados)
    )
    _recusar(_excedidos(dados, TEXTOS_DA_CRIACAO))
    return {
        "institutionalCode": dados["codigo"].strip(),
        "title": dados["titulo"].strip(),
        "firstEdital": _edital_do_formulario(dados),
    }


def _escolha_de_identidade(request, *, proximo, erro=False, status=200):
    """A escolha de identidades da demonstração (075, `FR-1692` a `FR-1695`).

    Presidir e avaliar **não são papéis** — vêm do vínculo com a comissão —, e por isso as entradas
    de comissão não concedem papel nenhum. Sem elas, quem quisesse percorrer a Mesa tinha de
    adivinhar um nome que estivesse numa comissão.
    """
    entradas_de_comissao = demonstracao.comissoes()
    entradas_de_papel = demonstracao.responsabilidades()
    return render(
        request,
        "interface/identificar_demonstracao.html",
        {
            "comissoes": entradas_de_comissao,
            "responsabilidades": entradas_de_papel,
            "com_busca": len(entradas_de_comissao) + len(entradas_de_papel)
            > demonstracao.LIMIAR_DA_BUSCA,
            "proximo": proximo,
            "erro": erro,
        },
        status=status,
    )


@require_http_methods(["GET", "POST"])
def identificar(request):
    """A página de acesso à gestão, e o envio da identidade escolhida (075, `FR-1690`).

    O método de entrada vem de `identidade.metodos_disponiveis()`. Sem nenhum — produção, enquanto
    o diretório institucional não chega —, a página diz que a entrada não está configurada, com o
    mesmo desenho, e não oferece ação nenhuma (`FR-1691`).
    """
    if not identidade.metodos_disponiveis():
        return render(request, "interface/sem_autenticacao.html", status=503)
    proximo = identidade.destino_seguro(
        request, request.POST.get("proximo") or request.GET.get("proximo")
    )
    # O envio é o do seletor, e só vale onde ele existe: com só a entrada institucional, a página
    # abre e o envio da demonstração não (106, `FR-3002`).
    if request.method == "POST" and not identidade.seletor_disponivel():
        return render(request, "interface/sem_autenticacao.html", status=503)
    if request.method == "POST":
        # Só papéis que existem: a lista de caixas é a do mapa, e o que vier fora dele é envio
        # montado à mão, que não tem por que chegar à sessão.
        papeis = [p for p in request.POST.getlist("papeis") if p in identidade.PAPEIS]
        # A identidade escolhida na lista tem prioridade sobre o campo livre: quem clicou num nome
        # sugerido disse o que queria, e o campo pode estar com o exemplo que veio preenchido.
        subject = (
            request.POST.get("identidade_sugerida") or request.POST.get("subject") or ""
        ).strip()
        if subject:
            # Papel deixou de ser obrigatório com a 011: quem integra uma comissão pode não ter
            # capacidade sistêmica nenhuma — sua autorização vem do vínculo, objeto a objeto — e
            # ainda assim precisa entrar para ver `Minhas Etapas`. Exigir papel aqui tornava esse
            # ator, que é metade da feature, impossível de representar.
            identidade.identificar(request, subject=subject, papeis=papeis)
            # O destino pedido antes da identificação, se for da gestão (`FR-1696`); senão, o
            # lugar de sempre.
            if proximo is None:
                from processo_seletivo.interface.views_formalizacao import destino_da_entrada

                proximo = destino_da_entrada(
                    identidade.ator_da_sessao(request),
                    reverse("interface:lista") if papeis else reverse("interface:minhas-etapas"),
                )
            return redirect(proximo)
        return _escolha_de_identidade(request, proximo=proximo, erro=True, status=422)
    ator = identidade.ator_da_sessao(request)
    nome = identidade.nome_do_ator(request, ator) if ator else ""
    return render(
        request,
        "interface/identificar.html",
        {
            "proximo": proximo,
            "iniciais": demonstracao.iniciais(nome) if ator else "",
            # Por que a sessão anterior terminou, dito uma vez (107, `FR-3125`).
            "sessao_encerrada": request.session.pop(identidade.CHAVE_SESSAO_ENCERRADA, ""),
        },
    )


@require_http_methods(["GET"])
def identificar_demonstracao(request):
    """A escolha de identidades, em etapa própria da página de acesso (075, `FR-1692`)."""
    if not identidade.seletor_disponivel():
        return render(request, "interface/sem_autenticacao.html", status=503)
    return _escolha_de_identidade(
        request, proximo=identidade.destino_seguro(request, request.GET.get("proximo"))
    )


@require_http_methods(["POST"])
def sair(request):
    """Sai e volta à página de acesso (075, `FR-1697`)."""
    identidade.sair(request, correlation_id=request.correlation_id)
    return redirect(reverse("interface:identificar"))


def _recusa_da_entrada():
    return DomainError(
        "entrada_institucional_recusada",
        "A entrada institucional não se concluiu. Volte à página de acesso e entre de novo.",
        403,
    )


@require_http_methods(["GET"])
def entrar_institucional(request):
    """A ida ao provedor institucional (106, `D-007`).

    **O estado nasce aqui, e não no provedor.** Guardado na sessão e conferido no retorno, ele é o
    que impede alguém de entregar a outra pessoa um retorno pronto — a sessão dela entraria como a
    dele (*login CSRF*).
    """
    from processo_seletivo.seguranca import relogio
    from processo_seletivo.seguranca.autenticacao import provedor_configurado

    provedor = provedor_configurado()
    if provedor is None:
        return render(request, "interface/sem_autenticacao.html", status=503)
    estado = secrets.token_urlsafe(32)
    request.session[identidade.CHAVE_ESTADO_INSTITUCIONAL] = {
        "estado": estado,
        "emitido_em": relogio.agora().timestamp(),
        "proximo": identidade.destino_seguro(request, request.GET.get("proximo")),
    }
    retorno = request.build_absolute_uri(reverse("interface:retorno-institucional"))
    return provedor.iniciar(request, retorno=retorno, estado=estado)


@require_http_methods(["GET"])
def retorno_institucional(request):
    """O retorno do provedor: a identidade que ele afirma, ou a recusa (106, `FR-3022`, `FR-3023`).

    O estado sai da sessão **antes** de qualquer conferência, e por isso um retorno repetido não
    vale. Nada do pedido vira identidade além do que o adaptador devolve — nenhum cabeçalho é lido
    aqui.
    """
    from processo_seletivo.interface.entrada_institucional import VALIDADE_DO_ESTADO_SEGUNDOS
    from processo_seletivo.seguranca import relogio
    from processo_seletivo.seguranca.autenticacao import (
        estado_do_retorno,
        modo_do_provedor,
        provedor_configurado,
    )

    provedor = provedor_configurado()
    if provedor is None:
        return render(request, "interface/sem_autenticacao.html", status=503)
    if modo_do_provedor(provedor) != "redirecionamento":
        # O LDAP da 186 não tem retorno: o estado do formulário dele mora na mesma chave da sessão,
        # e um `state` copiado da página passava a conferência e chegava a um `concluir` que o
        # provedor não tem — 500 com rastro no log (revisão do #601). Recusa antes de consumir o
        # estado, para não derrubar o formulário aberto em outra aba.
        raise _recusa_da_entrada()
    ida = request.session.pop(identidade.CHAVE_ESTADO_INSTITUCIONAL, None) or {}
    estado = ida.get("estado")
    emitido = ida.get("emitido_em")
    recebido = estado_do_retorno(provedor, request)
    idade = relogio.agora().timestamp() - float(emitido) if emitido is not None else -1
    if (
        not estado
        or not secrets.compare_digest(estado, recebido)
        or idade < 0
        or idade >= VALIDADE_DO_ESTADO_SEGUNDOS
    ):
        raise _recusa_da_entrada()
    autenticada = provedor.concluir(request, estado=estado)
    if autenticada is None or autenticada.provedor != provedor.nome:
        raise _recusa_da_entrada()
    if (
        identidade.entrar_institucional(request, autenticada, correlation_id=request.correlation_id)
        is None
    ):
        if _suspensa(autenticada):
            # A própria pessoa sabe que está suspensa, e a quem pedir — sem o motivo nem quem
            # suspendeu, que são da trilha (107, `FR-3141`).
            raise DomainError(
                "acesso_suspenso",
                "Seu acesso à gestão está suspenso. Peça a reativação ao administrador "
                "institucional.",
                403,
            )
        raise _recusa_da_entrada()
    from processo_seletivo.interface.views_formalizacao import destino_da_entrada

    return redirect(
        ida.get("proximo")
        or destino_da_entrada(identidade.ator_da_sessao(request), reverse("interface:lista"))
    )


def _suspensa(autenticada):
    from processo_seletivo.seguranca.application.suspensao import suspensao_aberta
    from processo_seletivo.seguranca.models import IdentidadeExterna

    externa = IdentidadeExterna.objects.filter(
        provedor=autenticada.provedor, identificador=autenticada.identificador
    ).first()
    return externa is not None and suspensao_aberta(externa.pessoa_id) is not None


@require_http_methods(["POST"])
def unidade_ativa(request):
    """Troca a unidade em que a pessoa atua (106, `FR-3019`)."""
    identidade.trocar_unidade(
        request, request.POST.get("unidade", ""), correlation_id=request.correlation_id
    )
    return redirect(reverse("interface:lista"))


SEVERIDADE = {"BLOCKING_ERROR": "erro", "WARNING": "aviso", "INFO": "informacao"}

# Onde cada achado do domínio se resolve: a etapa que trata aquele conteúdo, a âncora da seção
# dentro dela, e se a pessoa consegue de fato corrigi-lo ali. FR-027 pede a pendência ao lado do
# campo, e o domínio já diz de qual campo fala — a informação existia e era descartada na
# tradução para a tela.
#
# Para `profiles` e `schedule` a âncora é a seção, não um campo: a pendência é "não há nenhum", e
# o lugar de agir é o botão de acrescentar, dentro da seção.
#
# `title` e `description` passaram a ser corrigíveis: a etapa de Identificação deixou de ser
# somente leitura quando `update_edital_identification` nasceu (FR-006). Enquanto não havia o ato,
# o caminho terminava numa tela que não corrigia nada — pior do que não oferecer caminho.
DESTINO_DA_PENDENCIA = {
    "title": ("identificacao", "#ident-titulo", True),
    "description": ("identificacao", "#ident-titulo", True),
    "profiles": ("perfis", "#perfis-titulo", True),
    "schedule": ("cronograma", "#cronograma-titulo", True),
    "stages": ("etapas", "#etapas-titulo", True),
    # A designação do período é achado sobre `/schedule`, mas se resolve na etapa `Inscrição`, que
    # é onde existe o controle. Chave exata, e por isso vence a busca por coleção logo abaixo —
    # mandar quem lê para o Cronograma seria mandá-lo a uma tela sem o que corrigir.
    "/schedule": ("inscricao", "#inscricao-periodo", True),
    "documentRequirements": ("inscricao", "#inscricao-documentos", True),
    "attachments": ("anexos", "#anexos-lista", True),
    # O marco vive **dentro** do Perfil, e por isso a busca por coleção o mandava para `perfis`:
    # toda pendência de marco terminava numa tela sem marco nenhum, que é a única do assistente
    # onde o conteúdo não se corrige. A etapa que o trata é `classificacao`, e reconhecê-la exige
    # olhar o caminho inteiro — o segmento de coleção sozinho não distingue um do outro.
    "classificationMilestones": ("classificacao", "#titulo-classificacao", True),
    # O método de sorteio comum é campo de raiz, e se compõe na Classificação, ao lado dos marcos
    # que o herdam. Sem esta linha, o caractere sem grafia num campo dele (achado de 08/10)
    # aparecia como não corrigível — e o `common_draw_method_invalid`, que tem o mesmo caminho,
    # também.
    "drawMethod": ("classificacao", "#titulo-classificacao", True),
    # Os grupos de prioridade (204) se compõem na mesma etapa, no bloco antes dos marcos.
    "priorityGroups": ("classificacao", "#grupos-de-prioridade", True),
    # O texto da declaração do Requerimento de Matrícula (029). É campo de **raiz**, como `title`,
    # e se resolve na etapa `Inscrição`, que é onde ele é composto. Sem esta linha a pendência
    # cairia em `(None, "", False)` e apareceria como **não corrigível** — o sistema apontaria um
    # defeito e informaria que não há caminho, que é exatamente o que a `FR-007` proíbe e o que a
    # Identificação sofreu antes de ganhar ato próprio.
    "matriculationRequest/declarationText": ("inscricao", "#inscricao-requerimento", True),
    # A pergunta sobre o município (205): campo de raiz, na seção própria da etapa Inscrição.
    "requestsResidenceMunicipality": ("inscricao", "#inscricao-municipio", True),
    # Onde a convocação é publicada (217): campo de raiz, composto na etapa Perfis.
    "callVenue": ("perfis", "#lugar-da-convocacao", True),
    "callVenueAddress": ("perfis", "#lugar-da-convocacao", True),
    # O contato (238): campos de raiz, na etapa Identificação.
    **{chave: ("identificacao", "#ident-contato", True) for chave in regra_do_contato.CHAVES},
    # A regra de validade (187): campo de raiz composto na seção "Prazo de validade" da etapa
    # Conteúdo, que é onde ela se corrige.
    "validity": ("conteudo", "#validade-do-processo-seletivo", True),
}

# Pendência do marco que **não** se resolve no marco. O peso é campo da Etapa, e a Etapa é quem o
# declara; mandar para a Classificação faria a pessoa procurar, no cartão do marco, um controle que
# está a duas telas dali. É a única exceção, e por isso é por código do achado, e não por caminho.
DESTINO_POR_CODIGO = {
    "milestone_stage_without_weight": ("etapas", "#etapas-titulo", True),
    # O período declarado cancelado se desfaz onde o período se designa (RC-119).
    "registration_period_cancelled": ("inscricao", "#inscricao-periodo", True),
}

# **Os dois avisos que se revisam no texto da seção** (DP-20, 28/09; o segundo trocado pela `054`,
# FR-986), e só eles. Mapear a coleção `sections` inteira para a etapa Conteúdo — como a primeira
# redação fazia — tornava "corrigíveis" ali os impeditivos de topologia do catálogo, seção ausente,
# alheia, título ou ordem trocados, que a tela não corrige: a pendência oferecia um caminho que não
# existe, que é o que a `FR-007` proíbe. Achado da revisão do PR 221.
DESTINO_DO_TEXTO_DA_SECAO = ("conteudo", "#conteudo-titulo", True)
# O caractere sem grafia no texto da seção se corrige no mesmo lugar (achado de 08/10) — e só no
# texto: o título da seção é do catálogo, e a pendência sobre ele é tão incorrigível quanto a de
# topologia.
CODIGOS_DO_TEXTO_DA_SECAO = frozenset(
    {"attachment_cited_without_label", "section_universal_empty", CARACTERE_SEM_GRAFIA}
    # A numeração digitada e as remissões (065) também se corrigem no texto da seção, e a remissão
    # pelo título (069, R-013) também.
    | CODIGOS_DA_NUMERACAO_DIGITADA
    | {REMISSAO_PELO_TITULO}
)
# O identificador da seção no caminho do achado: `/sections/id=<uuid>/content`.
SECAO_DO_CAMINHO = re.compile(r"^/sections/id=([^/]+)/content$")


def _ancora_da_secao(caminho, codigo, chaves_das_secoes):
    """A legenda da seção, para os achados da 065 (D-008, UX-160); `None` para os demais.

    O achado de numeração diz "a seção sai como 4", e a pessoa precisa chegar ao campo cuja legenda
    mostra esse 4 — o topo da etapa a deixaria procurando entre vinte e duas seções. Só os códigos
    desta feature: trocar o destino dos avisos que já existiam é melhoria à parte, e mudaria o que
    outras features prendem por teste.
    """
    if codigo not in CODIGOS_DA_NUMERACAO_DIGITADA | {REMISSAO_PELO_TITULO}:
        return None
    encontrado = SECAO_DO_CAMINHO.match(caminho or "")
    chave = chaves_das_secoes.get(encontrado.group(1)) if encontrado else None
    return f"#titulo-{chave}" if chave else None


# O marco no caminho do achado do recurso sem resposta:
# `…/classificationMilestones/id=<uuid>/appealWindow`.
MARCO_DO_RECURSO = re.compile(r"/classificationMilestones/id=([^/]+)/appealWindow$")


def _ancora_do_recurso(caminho, codigo):
    """A pergunta do recurso **daquele marco**, para o impeditivo da `209` (FR-11310); senão `None`.

    A etapa Classificação mostra um Perfil por vez (053), e o topo dela — o destino de toda
    pendência de marco — deixaria a pessoa abrindo cartão por cartão atrás do marco que calou. A
    âncora é a legenda da pergunta, que leva a identidade do marco; a vista do conjunto abre o
    cartão que a contém. Só este código, como `_ancora_da_secao`: trocar o destino dos achados que
    já existiam mudaria o que outras features prendem por teste. Achado da revisão do PR da `209`.
    """
    if codigo != RECURSO_SEM_RESPOSTA:
        return None
    encontrado = MARCO_DO_RECURSO.search(caminho or "")
    return f"#recurso-do-marco-{encontrado.group(1)}" if encontrado else None


def _destino(caminho, codigo=""):
    """A etapa onde o achado se resolve.

    Achado de raiz vem com o nome da coleção (`profiles`); achado de forma vem com o caminho da
    entidade (`/profiles/id=…/name`). Os dois se resolvem no mesmo lugar, e resolver só o primeiro
    faria a pendência mais específica — a que já diz qual campo corrigir — ser a única sem caminho.

    O `codigo` vence o caminho quando o campo a corrigir mora em outra etapa que não a do conteúdo
    que o achado endereça.
    """
    if codigo in DESTINO_POR_CODIGO:
        return DESTINO_POR_CODIGO[codigo]
    if caminho.startswith("/sections"):
        # Só os dois avisos do texto se corrigem na etapa Conteúdo. O resto do que se diz sobre uma
        # seção é topologia do catálogo, que nenhuma etapa corrige — e a busca por segmento, abaixo,
        # mandava `/sections/id=…/title` para a Identificação, porque `title` ali é o do Edital.
        if codigo in CODIGOS_DO_TEXTO_DA_SECAO and not caminho.endswith("/title"):
            return DESTINO_DO_TEXTO_DA_SECAO
        return (None, "", False)
    if caminho in DESTINO_DA_PENDENCIA:
        return DESTINO_DA_PENDENCIA[caminho]
    # Do mais específico para o mais geral: o marco é a coleção mais profunda do caminho, e a
    # primeira — `profiles` — é a mais rasa. Ler de trás para frente é o que faz a pendência do
    # marco chegar à Classificação em vez de parar nos Perfis.
    for segmento in reversed(caminho.split("/")):
        if segmento in DESTINO_DA_PENDENCIA:
            return DESTINO_DA_PENDENCIA[segmento]
    return (None, "", False)


# Caminho que a tradução não conhece — os da forma publicada, por exemplo — não ganha destino nem
# explicação inventada. FR-007 proíbe declarar incorrigível o que a etapa resolve; não obriga a
# justificar o que ninguém mapeou.
MOTIVO_SEM_DESTINO = "não há etapa do assistente que trate deste conteúdo"


# Um caminho normativo dentro da frase: tem ao menos uma identidade (`id=`), e termina antes do
# ponto ou do espaço que a frase põe depois dele. Sem `id=` não há o que traduzir — `/schedule`
# sozinho é nome de coleção, e as mensagens de raiz já o dizem em português.
CAMINHO_NA_MENSAGEM = re.compile(r"/[\w/=-]*id=[\w/=-]+")


def nomes_dos_caminhos(snapshot):
    """Caminho normativo → como a pessoa o enxerga, lido do vocabulário da Retificação.

    **O vocabulário é o da Retificação, e não um segundo.** `campos_editaveis` já nomeia cada
    entidade ("Etapa Prova didática") e cada campo ("Rótulo do resultado favorável") para a tela
    que corrige o Edital publicado; um dicionário próprio da Revisão divergiria dele no primeiro
    campo novo, e a mesma coisa teria dois nomes conforme o estado do Edital.
    """
    grupos, campos = {}, {}
    for grupo in retificacao_ui.campos_editaveis(snapshot):
        if grupo["caminho"]:
            grupos[grupo["caminho"]] = grupo["titulo"]
        for campo in grupo["campos"]:
            campos[campo["caminho"]] = (grupo["titulo"], campo["rotulo"])
    return grupos, campos


def _caminho_legivel(caminho, grupos, campos):
    """`/stages/id=…/rotuloFavoravel` → `«Etapa Prova didática», campo «Rótulo do resultado…»`.

    Campo que a Retificação não nomeia recua para a entidade que o contém: dizer só "Etapa Prova
    didática" é menos do que o caminho dizia, mas é o que a pessoa consegue ler — e o "Ir para" ao
    lado leva ao cartão. Caminho sem entidade conhecida fica como está, porque inventar-lhe nome
    seria pior do que mostrá-lo.
    """
    if caminho in campos:
        entidade, rotulo = campos[caminho]
        return f"«{entidade}», campo «{rotulo}»"
    prefixo = caminho
    while "/" in prefixo:
        if prefixo in grupos:
            return f"«{grupos[prefixo]}»"
        prefixo = prefixo.rsplit("/", 1)[0]
    return caminho


def mensagem_legivel(mensagem, grupos, campos):
    """A mensagem do domínio com cada caminho trocado pelo nome (§12, item 4 do estudo de esforço).

    **A mensagem normativa não muda** — ela é lida pela API e por outras superfícies, e o caminho é
    o que a torna inequívoca. Quem troca é a tela, que é quem sabe para quem está escrevendo: o
    estudo mediu `/stages/id=3338c19f-…/rotuloFavoravel` como o ponto em que a interface mais exigia
    do operador o modelo interno.
    """
    return CAMINHO_NA_MENSAGEM.sub(
        lambda achado: _caminho_legivel(achado.group(0), grupos, campos), mensagem
    )


def frases_legiveis(mensagens, conteudo, alteracoes=()):
    """As mensagens de um ato, com os nomes do conteúdo que ele produziria (225).

    Com as Alterações aplicadas, porque o impeditivo costuma ser do item que o próprio ato
    acrescenta, e o conteúdo de partida não o conhece. Os nomes só se montam quando alguma mensagem
    traz caminho: percorrer o Edital inteiro para traduzir nada seria trabalho em toda recusa.
    """
    mensagens = list(mensagens)
    if not any(CAMINHO_NA_MENSAGEM.search(mensagem) for mensagem in mensagens):
        return mensagens
    try:
        conteudo, _ = apply_changes(conteudo, list(alteracoes), publication_id="conferencia")
    except (ValueError, KeyError, TypeError):
        # O ato que não se monta é recusado por isso; o que já existia continua tendo nome.
        pass
    grupos, campos = nomes_dos_caminhos(conteudo)
    return [mensagem_legivel(mensagem, grupos, campos) for mensagem in mensagens]


def pode_compor(edital, ator) -> bool:
    """Esta pessoa pode compor **este** Edital? (037, `FR-542`)

    A pergunta já era feita por `compor_etapa`, para decidir se a etapa é formulário ou leitura.
    O que ela não era é consultável — e a pendência passou a precisar dela para saber se quem lê
    consegue resolver o que a tela acabou de nomear.

    **Uma derivação, e não duas**, pela razão de sempre: duas respostas para a mesma pergunta
    divergem na primeira mudança, e aqui o custo seria a tela mandar pedir a outra pessoa
    exatamente onde ela própria oferece o formulário.

    **O estado entra no predicado**, e não só a permissão: Edital que saiu da elaboração não se
    compõe por ninguém — nem por quem detém `edital:elaborar`.
    """
    return edital.status == Edital.Status.EM_ELABORACAO and ator.can("edital:elaborar")


def falta_permissao_para_compor(edital, ator) -> bool:
    """Há alguém a quem pedir a correção? (037, `FR-542`, `FR-544`)

    **Não é a negação de `pode_compor`, e foi exatamente assim que esta feature errou na primeira
    escrita.** `not pode_compor(...)` reúne duas negativas que pedem respostas opostas:

    | Por que não pode | Há o que pedir? |
    |---|---|
    | está em elaboração e falta a permissão | **sim** — outra pessoa compõe |
    | saiu da elaboração | **não** — ninguém compõe por esta rota, nem quem tem a permissão |

    Negando o predicado inteiro, a tela de um Edital **publicado** mandava pedir *"a alguém com a
    permissão de elaborar o Edital"* — e mandava **a quem já a tem**. Duas falsidades numa frase:
    nomeia como solução uma permissão que não abre aquele estado, e a oferece a quem não precisaria
    pedi-la. É o que a `FR-544` proíbe, e é a razão de a `D-002` insistir que condução depende de
    quem lê **e** do que o estado admite.

    O estado continua entrando — mas pelo lado certo: só há a quem pedir onde a composição ainda é
    possível para alguém.
    """
    return edital.status == Edital.Status.EM_ELABORACAO and not ator.can("edital:elaborar")


# Os estados em que a validação de publicabilidade ainda julga alguma coisa (046, `FR-755`).
# Depois deles o Edital é ato imutável, e perguntar se ele "pode ser publicado" produzia o
# *"Impede — corrija antes de publicar"* sobre um Edital publicado (`RC-32`).
ANTES_DA_PUBLICACAO = frozenset(
    {Edital.Status.EM_ELABORACAO, Edital.Status.EM_REVISAO, Edital.Status.HOMOLOGADO}
)


def _pendencias(edital, *, agora=None, ator=None, snapshot=None):
    """FR-008 e FR-027: o que falta para submeter, e onde cada coisa se resolve.

    **`agora` é recebido, e não lido aqui, quando a página também desenha o selo das etapas**
    (`028`, FR-341). O selo do Cronograma e estas pendências respondem à mesma pergunta — que
    Eventos venceram —, e dois relógios lidos na mesma requisição podem discordar: a etapa
    apareceria pendente sem a explicação correspondente, que é o que a UX-049 proíbe. Quem não tem
    selo a desenhar continua chamando sem o argumento.

    **`ator` é o que a `037` acrescentou, e é o que torna a condução possível** (`FR-542`,
    `FR-542a`). "O que falta" e "onde se resolve" já eram ditos; "a quem pedir" **não podia** ser,
    porque esta montagem não conhecia quem está olhando — e condução depende de quem lê: *"peça a
    alguém com a permissão de X"* é falso para quem tem a permissão de X (`FR-544`, `D-002`).

    **Sem `ator`, nenhuma condução** — e é assim que as duas outras chamadas continuam intactas.
    A tela do Edital e a de confirmação do ato exibem a pendência noutra moldura, e levá-la a elas
    é decisão de navegação com a garantia da `033` a respeitar; fica registrado em
    `achado-do-ach-02.md`, e não vira escopo aqui.

    **A condução nasce aqui, e não na mensagem normativa** (`FR-542a`): a mensagem descreve o
    defeito do **conteúdo**, é lida por mais de uma superfície e não conhece permissão nenhuma.
    """
    rotulos = {chave: rotulo for chave, rotulo, _ in ETAPAS_COMPOSICAO}
    pendencias = []
    agora = agora or timezone.now()
    # **Uma pergunta para a lista inteira**, e não uma por item: o predicado é do par
    # Edital×ator, e repeti-lo por pendência custaria uma consulta de permissão por linha sem
    # poder responder diferente em nenhuma delas.
    conduzir = ator is not None and falta_permissao_para_compor(edital, ator)
    # Recebido de quem já o montou para outra leitura da mesma tela — a origem dos marcos, na
    # Classificação (053) —, e montado aqui quando não.
    snapshot = snapshot if snapshot is not None else edital_snapshot(edital)
    grupos, campos = nomes_dos_caminhos(snapshot)
    # **Fora da elaboração, o gate não roda** (046, `FR-755`, `FR-756`): o Edital publicado é ato
    # imutável, e perguntar se ele pode ser publicado produzia o *"Impede"* do `RC-32`. O que fica
    # são os fatos do conteúdo publicado que uma spec mandou dizer ali, derivados cada um pela sua
    # função — e não a validação inteira filtrada depois, que executaria no Edital publicado cada
    # regra nova de publicação.
    achados = (
        validate_for_publication(snapshot, ato=ATO_DE_PUBLICACAO, agora=agora)
        # O número digitado antes da `162` só se lê nas linhas do rascunho (FR-6940).
        + advertencias_do_numero_digitado(edital, snapshot)
        # O dia da semana da extração se confere sem a Caixa, que a Revisão não consulta (227).
        + conferencia_do_sorteio.avisos_do_dia_da_semana(snapshot)
        # As decisões dos modelos de etapa sem resposta (199, FR-10143): impedem a submissão, e
        # por isso estão no que falta para submeter.
        + (
            modelos_de_etapa_command.achados(edital, snapshot.get("stages") or [])
            if edital.status == Edital.Status.EM_ELABORACAO
            else []
        )
        if edital.status in ANTES_DA_PUBLICACAO
        else fatos_do_conteudo_publicado(snapshot)
    )
    chaves_das_secoes = {
        str(secao.get("id")): secao.get("key")
        for secao in snapshot.get("sections") or []
        if isinstance(secao, dict)
    }
    for item in achados:
        etapa, ancora, corrigivel = _destino(item.path, item.code)
        ancora = (
            _ancora_da_secao(item.path, item.code, chaves_das_secoes)
            or _ancora_do_recurso(item.path, item.code)
            or ancora
        )
        pendencias.append(
            {
                "severidade": SEVERIDADE.get(str(item.severity), "informacao"),
                "mensagem": mensagem_legivel(item.message, grupos, campos),
                "codigo": item.code,
                "campo": item.path,
                "etapa": etapa,
                "ancora": ancora,
                "corrigivel": corrigivel,
                "rotulo_etapa": rotulos.get(etapa, ""),
                "motivo": "" if corrigivel else MOTIVO_SEM_DESTINO,
                # **Só onde há o que pedir.** A pendência que nenhuma etapa do assistente trata
                # não se resolve compondo, e mandar pedir a composição dela nomearia um caminho
                # que não existe — o defeito que o `MOTIVO_SEM_DESTINO` acima existe para evitar,
                # com outra roupa.
                "conducao": CONDUCAO_DA_COMPOSICAO if (conduzir and corrigivel) else "",
            }
        )
    return pendencias


# O caminho do achado de forma nomeia a entidade: `/profiles/id=<uuid>/…` (ver `_destino`).
PERFIL_DO_CAMINHO = re.compile(r"^/profiles/id=([^/]+)")


def _pendencias_por_perfil(pendencias):
    """`{id do Perfil: quantas}` — as pendências da etapa que têm um Perfil por objeto (052, R-003).

    Contadas sobre a lista que a etapa já mostra, e não sobre a validação inteira: a linha da
    tabela não pode dizer uma pendência que o bloco da etapa não diz. A que é sobre o conjunto dos
    Perfis (`profiles`, sem identidade) não é de linha nenhuma, e fica só no bloco (FR-948).
    """
    contagem = {}
    for item in pendencias:
        if encontrado := PERFIL_DO_CAMINHO.match(item.get("campo") or ""):
            contagem[encontrado.group(1)] = contagem.get(encontrado.group(1), 0) + 1
    return contagem


#: O caminho do achado que o cartão da Etapa mostra ao lado do campo (185, FR-8717): o papel sem
#: Evento, a ordem e a declaração. Fora do bloco do topo, para não dizer a mesma coisa duas vezes.
CAMINHO_DA_PUBLICACAO_PROPRIA = re.compile(
    r"^/stages/id=(?P<etapa>[^/]+)/(?:stageResult/(?P<papel>[A-Z]+)|ownResultPublication)$"
)


def _da_publicacao_propria(item):
    return bool(CAMINHO_DA_PUBLICACAO_PROPRIA.match(item.get("campo") or ""))


def _cartoes_das_etapas(etapas, eventos, pendencias, registros=None):
    """As Etapas com as opções de cada papel e os avisos ao lado do campo (185, FR-8717, D-016).

    Os avisos são os achados da conferência da publicação — o mesmo texto que a recusa dará —, e
    não uma segunda regra da tela: no rascunho, o papel sem Evento e a ordem fora do lugar são
    aviso; na publicação, impeditivo.
    """
    avisos = {}
    for item in pendencias:
        if casou := CAMINHO_DA_PUBLICACAO_PROPRIA.match(item.get("campo") or ""):
            chave = (casou["etapa"], casou["papel"] or "")
            avisos.setdefault(chave, []).append(item["mensagem"])
    cartoes = []
    for etapa in forms.opcoes_dos_papeis(etapas, eventos):
        identidade = str(etapa.get("id"))
        periodos = [
            {**periodo, "avisos": avisos.get((identidade, periodo["papel"]), [])}
            for periodo in etapa.get(forms.PERIODOS_DO_RESULTADO) or []
        ]
        cartoes.append(
            {
                **etapa,
                forms.PERIODOS_DO_RESULTADO: periodos,
                # O que o cartão mostra do modelo de etapa (199, FR-10108, FR-10110): `None` na
                # Etapa que não veio de modelo, e então o cartão é o de sempre.
                "estadoDoModelo": modelos_de_etapa_ui.estado(
                    etapa, (registros or {}).get(identidade)
                ),
                "avisosDaPublicacaoPropria": avisos.get((identidade, ""), []),
                # Quantos Eventos estão associados agora: o Não diz, antes de gravar, o que acontece
                # com eles (D-010).
                "associados": sum(
                    1
                    for periodo in periodos
                    if periodo.get("evento") and periodo["evento"] != forms.NOVO_EVENTO
                ),
            }
        )
    return cartoes


def _pendencias_da_etapa(pendencias, etapa):
    """As que a pessoa consegue resolver sem sair desta tela."""
    return [item for item in pendencias if item["etapa"] == etapa and item["corrigivel"]]


# O wizard só tem as etapas que o domínio sustenta. A Identificação era leitura porque nenhum
# command alterava título ou descrição depois da criação; com `update_edital_identification` ela
# passou a ser etapa como as outras.
ETAPAS_COMPOSICAO = [
    ("identificacao", "Identificação", "interface/compor_identificacao.html"),
    ("perfis", "Perfis de Vaga", "interface/compor_perfis.html"),
    ("cronograma", "Cronograma", "interface/compor_cronograma.html"),
    # Depois do Cronograma porque a Etapa referencia Evento dele: pedir o vínculo antes de existir
    # o que vincular seria oferecer uma lista vazia e chamá-la de escolha.
    ("etapas", "Etapas de Avaliação", "interface/compor_etapas.html"),
    # Depois dos Perfis, das Modalidades e do Cronograma: a designação do período escolhe um
    # Evento que precisa existir, e a aplicabilidade de cada documento referencia Perfil e
    # modalidade que precisam existir. Pedir antes seria oferecer listas vazias.
    # Depois das Etapas, e pela mesma razão que a `inscricao` veio depois do Cronograma: o marco
    # **enumera** Etapas e seus critérios apontam Etapa e fato declarado. Oferecê-lo no passo dos
    # Perfis, que vem antes, seria oferecer uma lista vazia e chamá-la de escolha — e foi assim que
    # a primeira redação o colocou (015, T072).
    ("classificacao", "Classificação", "interface/compor_classificacao.html"),
    ("inscricao", "Inscrição", "interface/compor_inscricao.html"),
    # Depois da Inscrição, porque é o requisito que aponta o modelo — oferecer os anexos antes
    # seria oferecê-los sem o que eles servem. **Fora de `ETAPAS_GRAVAVEIS`**: a coleção não viaja
    # no `replace_draft`, e cada operação tem comando próprio (020, R-006).
    ("anexos", "Anexos", "interface/compor_anexos.html"),
    # Depois de tudo o que gera conteúdo: as seções textuais complementam o que o sistema já
    # sabe, e quem as redige precisa ver o que já está estruturado.
    ("conteudo", "Conteúdo", "interface/compor_conteudo.html"),
    ("revisao", "Revisão", "interface/compor_revisao.html"),
]
CHAVES_ETAPA = [chave for chave, _, _ in ETAPAS_COMPOSICAO]
# As que aceitam POST. `revisao` consolida e não grava.
ETAPAS_GRAVAVEIS = {
    "identificacao",
    "perfis",
    "cronograma",
    "etapas",
    "classificacao",
    "inscricao",
    "conteudo",
}


def _conteudo_gravado(edital):
    """A etapa Conteúdo já foi gravada: o registro de auditoria da gravação, pela área (FR-042)."""
    return RegistroAuditoria.objects.filter(
        aggregate_id=edital.id,
        operation="ALTERAR_RASCUNHO",
        reason=dict((chave, rotulo) for chave, rotulo, _ in ETAPAS_COMPOSICAO)["conteudo"],
    ).exists()


# Três estados, e não dois (FR-040). O terceiro existe por um defeito preciso: `conteudo` era
# `True` fixo, porque as seções nasciam com o texto do catálogo e, tecnicamente, nada faltava —
# então um Edital recém-criado exibia o passo 5 como **concluído** sem que ninguém o tivesse
# aberto. O sistema afirmava que a pessoa fez algo que ela não fez.
#
# "Aberta" seria o critério errado e caro: exigiria persistir "esta pessoa visitou esta etapa", por
# Edital e por pessoa — estado novo, sem valor normativo, que ainda afirmaria revisão onde houve
# exibição. Gravar já é sinal, já existe e já é auditado.
PENDENTE, PRONTA, CONCLUIDA = "pendente", "pronta", "concluida"

ROTULO_DO_ESTADO = {
    PENDENTE: "pendente",
    PRONTA: "pronta para revisar",
    CONCLUIDA: "concluída",
}


# Prefixo do nome dos campos de cada etapa, para reconstruir o `id` do controle recusado.
PREFIXO_DA_ETAPA = {
    "perfis": "perfil",
    "classificacao": "marco",
    "cronograma": "evento",
    "etapas": "etapa",
    "inscricao": "documento",
}


#: O controle de cada campo de raiz que o assistente recusa junto do campo (FR-033). Só o teto, que
#: é o que o RC-12 acrescentou; os do Requerimento de Matrícula seguem como a 029 os deixou, com a
#: recusa no resumo da etapa.
CONTROLE_DO_CAMPO_DE_RAIZ = {
    CAMPO_DO_TETO: "teto-inscricoes",
    regra_do_contato.EMAIL: "contato_email",
    regra_do_contato.TELEFONE: "contato_telefone",
    regra_do_contato.HORARIO: "contato_horario",
}

#: O bloco dos grupos de prioridade na etapa Classificação (204).
ID_DOS_GRUPOS = "grupos-de-prioridade"


def _contato_para_a_tela(contato):
    return {
        regra_do_contato.EMAIL: contato.email,
        regra_do_contato.TELEFONE: contato.telefone,
        regra_do_contato.WHATSAPP: contato.whatsapp,
        regra_do_contato.HORARIO: contato.horario,
    }


def _recusa(exc, digitados, etapa):
    """A recusa do domínio, com a âncora do campo quando ele é conhecido (FR-033).

    O domínio nomeia o campo e a entidade; a interface sabe em que **linha** aquela entidade foi
    digitada. Juntando os dois sai o `id` do controle — `perfil-3-immediateVacancies` —, que é o que
    a âncora do resumo e a marcação junto do campo precisam.

    Quando a recusa não pertence a campo nenhum — "o Edital deve possuir ao menos um Perfil" — a
    âncora fica vazia e o resumo a mostra como texto. Apontar um campo qualquer seria pior.
    """
    campo = getattr(exc, "campo", "")
    identidade = getattr(exc, "identidade", "")
    mensagem = getattr(exc, "detail", None) or str(exc)
    # Campo de **raiz** do Edital não tem linha: o controle é um só, e a âncora é o `id` dele.
    if campo in CONTROLE_DO_CAMPO_DE_RAIZ and not identidade:
        return {"mensagem": mensagem, "ancora": CONTROLE_DO_CAMPO_DE_RAIZ[campo]}
    if etapa == "classificacao" and campo.startswith("grupo") and not identidade:
        # Os grupos de prioridade (204): o comando já nomeia o controle, na posição em que a tela
        # os redesenha; o que é da lista inteira aponta o bloco.
        return {"mensagem": mensagem, "ancora": ID_DOS_GRUPOS if campo == "grupos" else campo}
    if etapa == "classificacao" and identidade and isinstance(digitados, dict):
        return {
            "mensagem": mensagem,
            "ancora": _ancora_na_classificacao(digitados, campo, identidade),
        }
    prefixo = PREFIXO_DA_ETAPA.get(etapa, "")
    if not (campo and identidade and prefixo):
        return {"mensagem": mensagem, "ancora": ""}

    # `digitados` é a lista de linhas na ordem em que o formulário as enviou; o índice do
    # formulário é o que compõe o `id` do controle. A etapa `Inscrição` envia duas coisas — a
    # designação do período e as linhas —, e são as linhas que têm campo a ancorar.
    linhas = digitados.get("documentos", []) if isinstance(digitados, dict) else (digitados or [])
    for indice, linha in enumerate(linhas):
        if str(linha.get("id", "")) == identidade:
            return {"mensagem": mensagem, "ancora": f"{prefixo}-{indice}-{campo}"}
        # O critério do barema é entidade **dentro** da Etapa, e a recusa nomeia o critério (146):
        # a âncora é o campo da linha dele, na posição em que a tela o redesenha.
        for n, criterio in enumerate(linha.get("criteria") or []):
            if str(criterio.get("id", "")) == identidade:
                return {
                    "mensagem": mensagem,
                    "ancora": f"criterio-etapa-{indice}-{n}-{campo}",
                }
        # A linha do quadro é entidade **dentro** do Perfil, e a recusa nomeia a linha, não o
        # Perfil. Sem esta descida a mensagem viraria texto solto no resumo, e quem compõe um
        # Edital de sete polos teria de procurar em qual deles o número não fecha (025, UX-023).
        #
        # O índice vem de `quadro_do_formulario`, que é o que a tela **desenha** — e não da lista
        # lida do POST, que já descartou as linhas em branco. Contar na lista lida daria o `id` de
        # um controle que não existe, e a âncora apontaria para o nada.
        if not linha.get("vacancyTable"):
            continue
        oferecidas = forms.quadro_do_formulario(linha)
        for sub, do_quadro in enumerate(oferecidas):
            if str(do_quadro.get("id", "")) == identidade:
                return {"mensagem": mensagem, "ancora": f"linha-{indice}-{sub}-{campo}"}
        # **A linha recusada pode não estar entre as oferecidas**, e o caso é justamente o da
        # duplicata: a tela oferece uma linha por recorte, e a segunda linha do mesmo recorte não
        # tem onde aparecer. A âncora recua para a linha **daquele recorte** — que é onde a pessoa
        # corrige o problema —, em vez de virar texto solto no resumo (025, E2E25-003).
        recusada = next(
            (item for item in linha["vacancyTable"] if str(item.get("id", "")) == identidade),
            None,
        )
        if recusada is None:
            continue
        recorte = str(recusada.get("modalityId") or "")
        for sub, do_quadro in enumerate(oferecidas):
            if str(do_quadro.get("modalityId") or "") == recorte:
                return {"mensagem": mensagem, "ancora": f"linha-{indice}-{sub}-{campo}"}
    return {"mensagem": mensagem, "ancora": ""}


#: Os campos do marco e do critério que o cartão **sempre** desenha com `id` (053, R-006). Os demais
#: podem não estar na tela — o método sob pontuação, a combinação com uma Etapa, as Etapas sem Etapa
#: classificatória —, e a recusa sobre eles aponta o cartão do marco, que sempre está.
CONTROLE_DO_MARCO = {
    "code": "code",
    "name": "name",
    "orderProduction": "orderProduction",
    "rounding": "scale",
    "scale": "scale",
    "mode": "mode",
}
CONTROLE_DO_CRITERIO = {
    "order": "order",
    "type": "type",
    "parameters": "target",
    "whenMissing": "whenMissing",
}


def _ancora_na_classificacao(digitados, campo, identidade):
    """O `id` do elemento recusado na tela que a Classificação devolve (053, FR-973).

    `digitados` é `{Perfil: [marcos]}`, e a tela devolvida desenha cada marco na posição em que ele
    veio — `sub` é o índice na lista —, e cada critério também. É por isso que a posição aqui é a
    do `id` lá. A recusa que nomeia o Perfil aponta o cartão dele.
    """
    for perfil, do_perfil in digitados.items():
        if str(perfil) == identidade:
            return f"cartao-{perfil}"
        for sub, marco in enumerate(do_perfil or []):
            cartao = f"marco-{perfil}-{sub}"
            if str(marco.get("id") or "") == identidade:
                controle = CONTROLE_DO_MARCO.get(campo)
                return f"{cartao}-{controle}" if controle else cartao
            for n, criterio in enumerate(marco.get("tiebreakers") or []):
                if str(criterio.get("id") or "") == identidade:
                    controle = CONTROLE_DO_CRITERIO.get(campo)
                    return f"criterio-{perfil}-{sub}-{n}-{controle}" if controle else cartao
    return ""


def _eventos_do_cronograma(edital):
    """Os Eventos do Cronograma, **numa consulta**, para serem passados adiante.

    A página da etapa precisa deles duas vezes — o selo pergunta se algum venceu, a frase diz
    quantos venceram —, e buscá-los duas vezes era consulta a mais contra a restrição que o plano
    declara. Lidos aqui uma vez, os dois cálculos trabalham sobre a mesma lista, que é também o que
    garante que o número exibido e o selo falem do mesmo cronograma.
    """
    cronograma = getattr(edital, "cronograma", None)
    return list(cronograma.eventos.all()) if cronograma is not None else []


def eventos_do_sorteio(edital, eventos=None):
    """Os Eventos do Cronograma como instantes que o método do sorteio pode escolher (051, FR-929).

    **O instante já estava declarado em outro lugar**, e o operador o redigitava em RFC 3339, com
    fuso. O valor de cada opção é o próprio instante, no fuso institucional e no formato que o
    método publica — a escolha grava exatamente o que se digitaria, e a Revisão diz de que Evento
    ele veio.
    """
    if edital is None:
        return []
    return [
        {
            "instante": timezone.localtime(evento.start_at).isoformat(timespec="seconds"),
            "descricao": evento.description,
            # O dia da semana na própria opção (207, FR-11157): o domingo se via só depois.
            "rotulo": (
                f"{evento.description} — "
                f"{DIAS_DA_SEMANA[timezone.localtime(evento.start_at).weekday()]}, "
                f"{timezone.localtime(evento.start_at).strftime('%d/%m/%Y %H:%M')}"
            ),
        }
        # `eventos` é o que a página já leu, quando leu: uma consulta por página (028, FR-341).
        for evento in (_eventos_do_cronograma(edital) if eventos is None else eventos)
    ]


def _base_do_fragmento(edital, eventos):
    """A base da leitura no cartão desenhado sozinho: o sorteio do Edital é o gravado."""
    if edital is None:
        return None
    return leitura_do_sorteio.Base(edital, eventos=eventos, comum=edital.metodo_de_sorteio_comum)


def _algum_marco_usa_o_sorteio_do_edital(perfis):
    """O bloco do sorteio abre quando algum marco depende dele, ainda que vazio (207, FR-11131)."""
    return any(
        marco.get("orderProduction") == marcos.POR_SORTEIO and not forms.sorteio_da_exibicao(marco)
        for perfil in perfis or []
        for marco in perfil.get("marcos") or []
    )


def _vencidos_entre(eventos, *, agora):
    """Quais daqueles Eventos já passaram, pelo predicado do domínio."""
    return [evento for evento in eventos if vencido(evento.start_at, evento.end_at, agora=agora)]


def _estado_do_cronograma(edital, *, agora=None, eventos=None):
    """Concluída quando há Evento e nenhum deles venceu (`028`, FR-359, FR-360).

    Pendente **não impede nada** (FR-362): o selo orienta quem retoma o trabalho, e quem fecha porta
    é o achado impeditivo do período de inscrições encerrado. E como o estado é derivado e não
    persistido, ele volta sozinho assim que as datas são corrigidas — que é também o que o faz estar
    certo na primeira abertura depois do reaproveitamento, sem gravação nenhuma.

    `eventos` evita a segunda consulta quando quem chama já os tem; sem ele, busca por conta
    própria — é o que mantém a função utilizável sozinha, de teste e de shell.
    """
    eventos = _eventos_do_cronograma(edital) if eventos is None else eventos
    if not eventos:
        return PENDENTE
    if _vencidos_entre(eventos, agora=agora or timezone.now()):
        return PENDENTE
    return CONCLUIDA


def _progresso(edital, atual, *, agora=None, eventos_do_cronograma=None):
    """Cada etapa sabe se já está resolvida — o que orienta quem retoma o trabalho depois."""
    estados = {
        "identificacao": CONCLUIDA,
        "perfis": CONCLUIDA if edital.perfis.exists() else PENDENTE,
        # **Concluída passou a significar "válida", e não "tem Evento"** (`028`, FR-359). O critério
        # era `eventos.exists()`, e por isso um Edital criado a partir de outro nascia com o
        # Cronograma concluído carregando o cronograma inteiro da oferta anterior — todas as nove
        # etapas verdes, e um período de inscrições do ano passado já encerrado.
        #
        # O predicado é o mesmo que a conferência de publicação usa; ele mora em
        # `editais/domain/calendario.py` justamente para que o selo e a Revisão não possam discordar
        # sobre o mesmo cronograma. A leitura é em Python, e não um filtro no banco, pela mesma
        # razão: um `Q(start_at__lt=...)` poria a regra numa expressão que o domínio não alcança.
        #
        # **O ano não entra aqui.** Divergência de ano é advertência; apagar o selo por ela daria a
        # um Edital legítimo de dezembro a aparência de incompleto.
        "cronograma": _estado_do_cronograma(edital, agora=agora, eventos=eventos_do_cronograma),
        # Etapas são opcionais; "concluída" aqui quer dizer "já tem conteúdo", não "obrigatória".
        "etapas": CONCLUIDA if edital.etapas.exists() else PENDENTE,
        # Como `etapas`: um Edital pode não classificar, e nesta versão isso é legítimo. "Concluída"
        # diz "já tem marco", e não "é obrigatório ter".
        "classificacao": CONCLUIDA
        if MarcoClassificatorio.objects.filter(perfil__edital=edital).exists()
        else PENDENTE,
        # Como `etapas`: o contrato de inscrição é opcional nesta versão — um Edital pode ser
        # publicado sem receber inscrições pelo sistema —, e "concluída" diz "já tem conteúdo".
        "inscricao": CONCLUIDA
        if edital.documentos_exigidos.exists() or forms.periodo_do_edital(edital)
        else PENDENTE,
        # Como `etapas`: Edital sem anexo é legítimo, e "concluída" diz "já tem", não "é
        # obrigatório ter" (FR-024).
        "anexos": CONCLUIDA if edital.anexos.exists() else PENDENTE,
        # "Concluída" é **"gravada ao menos uma vez"** (FR-040 da 007). Até a `054` a linha de
        # `SecaoEdital` era esse sinal: nascia na primeira edição. Sem redação padrão, gravar a
        # etapa com todas as seções vazias — o Edital só de dados estruturados, que é legítimo —
        # não cria linha, e o selo ficaria "pronta para revisar" para sempre (code review do PR
        # 233). O outro sinal é o que a FR-040 já nomeia: a gravação, que é auditada com a área.
        "conteudo": CONCLUIDA if edital.secoes.exists() or _conteudo_gravado(edital) else PRONTA,
        "revisao": PENDENTE,
    }
    return [
        {
            "chave": chave,
            "rotulo": rotulo,
            "numero": indice + 1,
            "atual": chave == atual,
            "estado": estados[chave],
            "rotulo_estado": ROTULO_DO_ESTADO[estados[chave]],
            # Preservado para quem já lia `concluida`: a etapa atual não se anuncia concluída.
            "concluida": estados[chave] == CONCLUIDA and chave != atual,
        }
        for indice, (chave, rotulo, _) in enumerate(ETAPAS_COMPOSICAO)
    ]


def _recarregar(edital):
    """Relê o Edital depois de uma gravação, sem perder o Processo que veio junto.

    `refresh_from_db()` descarta a relação em cache quando a instância relida não a traz, e a
    trilha da composição lê o código do Processo (078, `FR-1768`): cada tela remontada depois de
    uma gravação — a recusa, a prévia de um gesto — pagava uma consulta a mais por isso. Relida
    com o Processo, a instância o devolve na mesma consulta.
    """
    edital.refresh_from_db(from_queryset=Edital.objects.select_related("processo"))


def _vizinhas(atual):
    indice = CHAVES_ETAPA.index(atual)
    return (
        CHAVES_ETAPA[indice - 1] if indice > 0 else None,
        CHAVES_ETAPA[indice + 1] if indice + 1 < len(CHAVES_ETAPA) else None,
    )


@require_http_methods(["GET"])
def compor(request, edital_id):
    return redirect(reverse("interface:compor-etapa", args=[edital_id, CHAVES_ETAPA[0]]))


@require_http_methods(["POST"])
def anexos_acao(request, edital_id):
    """As cinco operações sobre a coleção de Anexos, numa rota só (020, FR-015).

    Uma rota e não cinco porque as cinco são a mesma decisão de quem elabora — "como este Edital
    publica os seus anexos" —, e porque a fronteira que importa não é a rota: é o comando, que
    verifica `edital:elaborar` e o estado do Edital **depois** de travar a linha.

    A view não decide nada. Ela lê o formulário, chama o comando e volta para a etapa; a recusa
    volta pela mensagem, no lugar onde a pessoa estava.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    acao = request.POST.get("acao", "")
    destino = f"{reverse('interface:compor-etapa', args=[edital.id, 'anexos'])}"
    comum = {
        "actor": ator,
        "edital_id": edital.id,
        "expected_revision": edital.revision,
        "correlation_id": request.correlation_id,
    }
    try:
        if acao == "anexar":
            arquivo = request.FILES.get("arquivo")
            if arquivo is None:
                raise DomainError("file_required", "Escolha o arquivo do anexo.", 422)
            anexos_command.anexar(**comum, arquivo=arquivo, rotulo=request.POST.get("rotulo", ""))
        elif acao == "substituir":
            arquivo = request.FILES.get("arquivo")
            if arquivo is None:
                raise DomainError("file_required", "Escolha o arquivo do anexo.", 422)
            anexos_command.substituir(
                **comum, anexo_id=request.POST.get("anexo", ""), arquivo=arquivo
            )
        elif acao == "rotular":
            anexos_command.rotular(
                **comum,
                anexo_id=request.POST.get("anexo", ""),
                rotulo=request.POST.get("rotulo", ""),
            )
        elif acao == "mover":
            anexos_command.mover(
                **comum,
                anexo_id=request.POST.get("anexo", ""),
                direcao=request.POST.get("direcao", ""),
            )
        elif acao == "reordenar":
            anexos_command.reordenar(**comum, ordem=request.POST.getlist("ordem"))
        elif acao == "remover":
            anexos_command.remover(**comum, anexo_id=request.POST.get("anexo", ""))
        else:
            raise Http404
    except DomainError as exc:
        # A recusa volta pela **sessão**, e não pela query string: a mensagem inteira no endereço
        # sobrevive a recarregar, a compartilhar e ao histórico do navegador, e não é conteúdo de
        # endereço nenhum. Junto vai o que a pessoa digitou, para que escolher o arquivo errado não
        # custe redigitar o rótulo.
        request.session["anexos_recusa"] = {
            "mensagem": exc.detail,
            "rotulo": request.POST.get("rotulo", ""),
            "anexo": request.POST.get("anexo", ""),
        }
        return redirect(destino)
    return redirect(f"{destino}?salvo=anexos")


@require_http_methods(["GET"])
def anexo_do_rascunho(request, edital_id, anexo_id):
    """Os bytes do anexo do rascunho, para quem lê o não publicado (020, FR-018; 112, FR-3507).

    Conferir bytes que não se pode abrir não é conferir, e o artefato de Edital não publicado não é
    conteúdo público. A regra é a da prévia e da composição desde a `112`: até ali, a FR-017 da
    `020` nomeava elaboração, revisão e homologação, e o publicador lia na prévia o anexo que aqui
    lhe era recusado. **No Edital publicado também**: o que está aqui é a tabela da elaboração, e
    quem não a lê tem o anexo na página pública.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    if not leitura_do_nao_publicado.le_o_conteudo(ator):
        raise Http404
    anexo = edital.anexos.select_related("artefato").filter(pk=anexo_id).first()
    if anexo is None:
        raise Http404
    resposta = HttpResponse(bytes(anexo.artefato.bytes), content_type=anexo.artefato.content_type)
    resposta["Content-Disposition"] = f'inline; filename="{anexo.artefato.nome_original}"'
    return marcar_como_privada(resposta)


@require_http_methods(["GET", "POST"])
def compor_etapa(request, edital_id, etapa):
    """Composição em etapas (US2 e US3 da 002), no formato de assistente guiado."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    if etapa not in CHAVES_ETAPA:
        raise Http404
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404

    editavel = pode_compor(edital, ator)
    anterior, proxima = _vizinhas(etapa)
    erros, digitados, restaurado, previa, quadro_preenchido = [], None, False, None, None
    pendentes = None

    if (
        request.method == "POST"
        and etapa == "perfis"
        and editavel
        and request.POST.get("preencher_quadro")
    ):
        # **Preencher pelo percentual** (051, FR-932): as linhas vazias de lista reservada recebem a
        # sugestão, e a tela volta com o formulário preenchido — sem gravar. O alcance é dito na
        # frase, e a confirmação é o *Salvar* de sempre.
        try:
            digitados, quadro_preenchido = aplicacao_ui.preencher_quadro(_ler_etapa(request, etapa))
        except ValueError as exc:
            erros.append(_recusa(exc, None, etapa))
    elif (
        request.method == "POST"
        and etapa in ETAPAS_DO_GESTO
        and editavel
        and (pedido := aplicacao_ui.pedido(request.POST)) is not None
    ):
        # **"Aplicar aos demais Perfis"** (051). O gesto é um envio da etapa, e não um caminho
        # próprio de gravação (R-001): a prévia devolve esta mesma tela com o digitado, e só a
        # confirmação grava — pela gravação da etapa, com o registro do gesto na mesma transação.
        digitados, previa, destino = _gesto(request, ator, edital, etapa, pedido, erros)
        if destino:
            return redirect(destino)
        _recarregar(edital)
    elif request.method == "POST" and etapa in ETAPAS_GRAVAVEIS and request.POST.get("restaurar"):
        # **Reexibir o rascunho local, sem gravar nada** (RC-08; FR-020 da 002). A leitura é a
        # mesma da recusa, logo abaixo, e é por isso que a Modalidade, o fato, a linha do quadro e
        # os marcos em trânsito voltam: remontá-los no navegador perdia tudo que era aninhado. Não
        # grava porque restaurar põe na tela, e quem envia continua sendo a pessoa — o guardado
        # pode ser mais velho que o servidor. Pede a mesma permissão de compor: reexibir não
        # escreve, mas a tela que volta é a do formulário editável.
        if editavel:
            try:
                digitados = _ler_etapa(request, etapa)
                restaurado = True
            except ValueError as exc:
                erros.append(_recusa(exc, digitados, etapa))
    elif request.method == "POST" and etapa in ETAPAS_GRAVAVEIS:
        if not editavel:
            erros.append(
                {
                    "mensagem": (
                        "Este Edital não está em elaboração ou você não tem permissão "
                        "para editá-lo."
                    ),
                    "ancora": "",
                }
            )
        else:
            try:
                # A leitura acontece antes da gravação para que o digitado sobreviva à recusa.
                digitados = _ler_etapa(request, etapa)
                if etapa == "perfis":
                    _conferir_marcos_em_transito(edital, digitados)
            except ValueError as exc:
                erros.append(_recusa(exc, digitados, etapa))
            else:
                # **A escolha do Edital ainda não aplicada impede gravar** (051, FR-916, FR-926).
                # Aplicá-la aqui pularia a prévia; ignorá-la a descartaria em silêncio sob um botão
                # chamado *Salvar*. A tela volta inteira, e conferir continua sendo o gesto do
                # controle. Nenhuma prévia abre sozinha: com as duas escolhas pendentes, abrir uma
                # delas inventaria uma ordem entre elas.
                pendentes = (
                    aplicacao_ui.escolhas_pendentes(
                        digitados, request.POST, gravados=forms.perfis_persistidos(edital)
                    )
                    if etapa == "perfis"
                    else {}
                )
                erros.extend(
                    {
                        "mensagem": (
                            f"{aplicacao_ui.ROTULO_DO_CONTROLE[campo]}: a escolha ainda não foi "
                            "aplicada aos Perfis."
                        ),
                        "ancora": f"edital-{campo}",
                    }
                    for campo in pendentes
                )
            if not erros:
                try:
                    # **Antes de gravar**, porque a gravação é quem sobrescreve: a derivação
                    # reafirma a linha geral com o total, e quem digitou outro número precisa saber
                    # que ele saiu (027, FR-322).
                    rederivadas = _linhas_gerais_rederivadas(etapa, digitados)
                    _gravar_etapa(request, ator, edital, etapa, digitados)
                    if rederivadas:
                        request.session["quadro_rederivado"] = rederivadas
                    # Os Eventos que a gravação desvinculou (185, D-010), anunciados na tela
                    # seguinte. Depois da gravação, e não dentro dela: recusada, não há notícia.
                    if getattr(request, "eventos_desvinculados", None):
                        request.session["eventos_desvinculados"] = request.eventos_desvinculados
                    destino = request.POST.get("destino") or etapa
                    # A etapa salva viaja na confirmação porque "Avançar" grava uma e abre outra:
                    # "Rascunho salvo" sozinho, na tela seguinte, dizia respeito à anterior.
                    return redirect(
                        f"{reverse('interface:compor-etapa', args=[edital.id, destino])}"
                        f"?salvo={etapa}"
                    )
                except DomainError as exc:
                    erros.append(_recusa(exc, digitados, etapa))
        _recarregar(edital)

    _, _, template = ETAPAS_COMPOSICAO[CHAVES_ETAPA.index(etapa)]
    # **Um instante para a página inteira** (`028`, FR-341). O selo da etapa Cronograma e as
    # pendências respondem à mesma pergunta, e um Evento que vencesse entre as duas leituras faria
    # a página exibir a etapa pendente sem a explicação que diz por quê — a UX-049 exige as duas
    # juntas, e a única forma de garanti-lo é as duas olharem o mesmo relógio.
    agora = timezone.now()
    # O conteúdo canônico, uma vez, para as pendências e para a origem dos marcos (053, R-004) — e,
    # na etapa Conteúdo, para o número que cada seção terá no documento (054, FR-985).
    snapshot_da_etapa = edital_snapshot(edital) if etapa in ("classificacao", "conteudo") else None
    pendencias = _pendencias(edital, agora=agora, ator=ator, snapshot=snapshot_da_etapa)
    # A frase que liga os avisos ao selo, e só na etapa que a exibe (`028`, UX-049). O selo diz
    # PENDENTE; sem isto, quem lê vê os avisos logo abaixo e precisa ligar as duas coisas sozinho.
    # A lista é pedida — e não um booleano — porque a frase diz **quantos** Eventos a mantêm assim.
    eventos_do_cronograma = _eventos_do_cronograma(edital)
    vencidos = _vencidos_entre(eventos_do_cronograma, agora=agora) if etapa == "cronograma" else []
    # A conferência é lida do conteúdo canônico, e não montada bloco a bloco no template: é o que
    # impede a Revisão de envelhecer quando uma coleção nova entra no Edital.
    #
    # **Publicado, o conteúdo é o vigente, e não o relacional** (ED-07 da auditoria de 15/10). A
    # Retificação não reescreve as tabelas do Edital, que ficam no dia da publicação: lida delas, a
    # Revisão de um Edital retificado mostrava a norma revogada — 40 vagas onde vigoram 45 —, sem
    # aviso, a quem confere a regra para decidir sobre ela. Antes da publicação não há versão
    # vigente, e o relacional é o próprio rascunho; com a vigência da publicação ainda no futuro,
    # também não, e o relacional é o que ela publicou.
    versao_vigente = (
        supervisao_do_processo.versao_vigente_do_edital(edital) if etapa == "revisao" else None
    )
    snapshot_da_revisao = (
        elevar(versao_vigente.content)
        if versao_vigente is not None
        else edital_snapshot(edital)
        if etapa == "revisao"
        else None
    )
    conferencia = (
        revisao.blocos(
            snapshot_da_revisao,
            # Os gestos de aplicar a todos deste Edital, em ordem: é deles que a Revisão tira a
            # origem do que foi materializado (051, FR-934, FR-935).
            RegistroAuditoria.objects.filter(
                aggregate_id=edital.id, operation="APLICAR_A_TODOS"
            ).order_by("occurred_at"),
            # Publicado, as frases do corte são as do documento dele (227, FR-12915).
            redacao=versao_vigente and versao_vigente.source_publication.redacao_do_documento,
        )
        if etapa == "revisao"
        else []
    )
    # O que não se corrige depois de publicado, antes do botão de submeter (051, FR-936, UX-115).
    definitivos = revisao.definitivos(snapshot_da_revisao) if etapa == "revisao" else []
    anexos = _anexos_da_etapa(edital) if etapa == "anexos" else []
    recusa_de_anexo = request.session.pop("anexos_recusa", None) if etapa == "anexos" else None
    # **Consumido em qualquer etapa, e não só na dos Perfis.** "Avançar" grava uma etapa e abre a
    # seguinte: preso ao destino `perfis`, o aviso não aparecia para quem avança — e ficava na
    # sessão esperando uma visita futura, onde surgiria já obsoleto, falando de uma gravação que
    # ninguém lembra. Notícia do que acabou de acontecer não sobrevive à próxima tela (FR-322).
    rederivadas = request.session.pop("quadro_rederivado", None)
    # Pela mesma razão, em qualquer etapa: "Salvar e editar o cronograma" grava as Etapas e abre o
    # Cronograma, que é justamente onde os Eventos desvinculados se removem (185, D-010).
    desvinculados = request.session.pop("eventos_desvinculados", None)
    # O controle do Edital como o envio o trouxe; depois de um gesto confirmado, a escolha do outro
    # controle, que o redirecionamento perderia (051) — ver `_gesto`.
    controle_do_edital = (
        request.POST
        if request.method == "POST"
        else request.session.pop("escolhas_do_edital", None) or {}
        if etapa == "perfis"
        else {}
    )
    perfis = (
        _reexibir_perfis(digitados, edital=edital)
        if etapa == "perfis" and digitados is not None
        else _reexibir_classificacao(edital, digitados)
        if etapa == "classificacao" and digitados is not None
        else forms.perfis_do_edital(edital)
    )
    oferecidos_ao_sorteio, metodo_comum, base_do_sorteio = [], {}, None
    if etapa == "classificacao":
        oferecidos_ao_sorteio = eventos_do_sorteio(edital, eventos_do_cronograma)
        metodo_comum = (
            forms.metodo_comum_digitado(request.POST)
            if digitados is not None
            else forms.metodo_comum_para_exibicao(edital)
        )
        base_do_sorteio = leitura_do_sorteio.Base(
            edital,
            eventos=oferecidos_ao_sorteio,
            comum=forms.sorteio_da_exibicao(metodo_comum),
            snapshot=snapshot_da_etapa,
            agora=agora,
        )
    return render(
        request,
        template,
        {
            "edital": edital,
            "etapa": etapa,
            # A outra metade de FR-033: a mensagem junto do campo, por `id` do controle.
            "recusas": {
                erro["ancora"]: erro["mensagem"]
                for erro in erros
                if isinstance(erro, dict) and erro.get("ancora")
            },
            "anexos": anexos,
            "recusa_de_anexo": recusa_de_anexo,
            # A Revisão diz de que conteúdo fala: o vigente, quando há (ED-07).
            "versao_vigente": versao_vigente,
            # O que a derivação reafirmou nesta gravação (027, FR-322). Sobrescrever em silêncio
            # seria trocar um defeito por outro: quem repartiu 60 na ampla e removeu a última lista
            # reservada precisa ver que a ampla voltou a ser o total.
            "quadro_rederivado": rederivadas,
            "eventos_desvinculados": desvinculados,
            "progresso": _progresso(
                edital, etapa, agora=agora, eventos_do_cronograma=eventos_do_cronograma
            ),
            "cronograma_vencidos": vencidos,
            "anterior": anterior,
            "proxima": proxima,
            "editavel": editavel,
            # **Só esta tela liga a leitura** (132, D-002). Os cartões são os mesmos que os
            # fragmentos htmx e a Retificação desenham, e nem todos têm `editavel` no contexto:
            # ausente, ele desabilitaria o cartão que o "Acrescentar" acabou de pedir. Ausente,
            # `somente_leitura` é o cartão de sempre (FR-4509).
            "somente_leitura": not editavel,
            "erros": erros,
            "salvo": dict((chave, rotulo) for chave, rotulo, _ in ETAPAS_COMPOSICAO).get(
                request.GET.get("salvo", "")
            ),
            # A chave da etapa que acabou de ser gravada, e não o rótulo dela: é o que o rascunho
            # local precisa para apagar exatamente o que o servidor passou a ter. "Avançar" grava
            # uma etapa e abre outra, então nem sempre é a etapa desta tela.
            "salvo_chave": request.GET.get("salvo", ""),
            "restaurado": restaurado,
            # A prévia do gesto, quando este envio a pediu (051, FR-916); e, depois da confirmação,
            # quantos Perfis ela alcançou — a notícia do que acabou de acontecer.
            "previa": previa,
            "aplicado": request.GET.get("aplicado", ""),
            "quadro_preenchido": quadro_preenchido,
            "identificacao": (
                digitados
                if etapa == "identificacao" and digitados is not None
                else {
                    "title": edital.title,
                    "description": edital.description,
                    "contato": _contato_para_a_tela(_contato_do_edital(edital)),
                }
            ),
            # O item como o documento o escreve (238, FR-14013), do que está gravado.
            "previa_do_contato": (
                regra_do_contato.clausula(_contato_do_edital(edital))
                if etapa == "identificacao"
                else None
            ),
            "perfis": perfis,
            "quantos_perfis": len(perfis or []),
            # O que a vista do conjunto não sabe sozinha (052, R-003, R-004): quantas pendências da
            # etapa cada Perfil tem por objeto, e quais Perfis a tela devolve diferentes do gravado.
            # A Classificação (053) recebe as mesmas duas coisas: o achado de marco nomeia o Perfil
            # antes do marco, e é ao Perfil que ele vai (R-008).
            "pendencias_por_perfil": (
                _pendencias_por_perfil(_pendencias_da_etapa(pendencias, etapa))
                if etapa in ETAPAS_DA_VISTA
                else {}
            ),
            # A tela voltou de um envio que não gravou: o que ela traz no alto — a prévia, a
            # recusa, o aviso do preenchimento — é a notícia, e o cartão reaberto não a tira de
            # vista (052, R-007).
            "devolvido": etapa in ETAPAS_DA_VISTA and digitados is not None,
            "perfis_alterados": (
                forms.perfis_alterados(digitados, forms.perfis_persistidos(edital))
                if etapa == "perfis" and digitados is not None
                else _marcos_alterados(digitados, edital)
                if etapa == "classificacao" and digitados is not None
                else set()
            ),
            # De onde veio o marco de cada Perfil, pela regra e com a frase da Revisão (053, R-004).
            "origem_dos_marcos": (
                origens.origem_dos_marcos(
                    snapshot_da_etapa.get("profiles"),
                    origens.gestos_por_destino(
                        RegistroAuditoria.objects.filter(
                            aggregate_id=edital.id, operation="APLICAR_A_TODOS"
                        ).order_by("occurred_at")
                    ),
                )
                if etapa == "classificacao"
                else {}
            ),
            # O que os Perfis concordam em declarar, para o controle do Edital na etapa Perfis
            # (051, FR-926). Depois de um envio, o que foi escolhido no controle.
            "comuns": _comuns(perfis, controle_do_edital) if etapa == "perfis" else {},
            # Onde se publica e os Eventos em que se atende (217): o digitado depois de uma recusa,
            # e o gravado fora disso.
            **(_da_convocacao_na_tela(request, edital) if etapa == "perfis" else {}),
            # A escolha do controle que a prévia ainda teria o que fazer: o aviso junto dele diz
            # que ela não foi aplicada, e *Salvar* a recusa (051, FR-916).
            "pendentes": (
                pendentes
                if pendentes is not None
                else _escolhas_pendentes_na_tela(edital, digitados, controle_do_edital)
                if etapa == "perfis"
                else {}
            ),
            # O prefixo dos campos do primeiro marco desta tela — `marco-<perfil>-0` (030,
            # FR-426, FR-427). **Vazio significa que não há marco**, e é o que faz o bloco de
            # ajuda da etapa não ser apresentado: ajuda sobre campos que ninguém tem à frente é
            # pior que ruído, porque ensina a preencher o que não existe.
            #
            # É também a âncora de cada item do bloco. Do **primeiro** marco, e não de todos: o
            # bloco é da etapa, e um por marco reintroduziria a repetição que trazê-lo para cá
            # veio resolver — num Edital de três Perfis, três blocos idênticos.
            "ancora_do_marco": _ancora_do_primeiro_marco(perfis)
            if etapa == "classificacao"
            else "",
            "campo_do_arredondamento": _campo_do_arredondamento(perfis),
            # O método do sorteio comum ao Edital (030, FR-429): o passo o oferece uma vez, e cada
            # cartão de marco o referencia em vez de redigitá-lo.
            #
            # **Depois de uma recusa, o que volta é o digitado**, e não o gravado — a mesma regra
            # dos marcos, logo acima, e pela mesma razão. A validação do método acontece antes da
            # gravação: ler o banco aqui devolveria os nove campos vazios a quem esqueceu um deles,
            # e a recusa existe para corrigir o que se errou, não para apagar o que se acertou.
            "metodo_comum": metodo_comum,
            "eventos_do_sorteio": oferecidos_ao_sorteio,
            # Os grupos de prioridade (204): o digitado depois de uma recusa, o gravado fora disso.
            # Na etapa Etapas só a pergunta sobre a comprovação depende deles.
            "grupos": (
                _grupos_na_tela(request, edital, digitados) if etapa == "classificacao" else []
            ),
            "tem_grupos": etapa == "etapas" and edital.grupos_de_prioridade.exists(),
            # A leitura do sorteio da tela (207): lê do conteúdo que a etapa já montou, e nada mais.
            "base_do_sorteio": base_do_sorteio,
            "abrir_o_sorteio": base_do_sorteio is not None
            and _algum_marco_usa_o_sorteio_do_edital(perfis),
            "tem_metodo_comum": (
                bool(forms.metodo_comum_do_formulario(request.POST))
                if etapa == "classificacao" and digitados is not None
                else bool(edital.metodo_de_sorteio_comum)
            ),
            "eventos": (
                _reexibir_eventos(digitados, forms.eventos_do_edital(edital))
                if etapa == "cronograma" and digitados is not None
                else forms.eventos_do_edital(edital)
            ),
            # A sugestão de local: o do evento anterior, se houver (021, FR-059). Ela vive no
            # `placeholder` e **não** preenche o campo — sugerir é da tela, presumir é do conteúdo
            # publicado.
            "sugestao_de_local": forms.ultimo_local_declarado(edital),
            # Após recusa, o que a pessoa digitou; fora disso, o que está gravado — a mesma regra
            # das demais etapas, e o que impede a recusa apagar o preenchimento.
            "documentos": (
                digitados["documentos"]
                if etapa == "inscricao" and digitados is not None
                else forms.documentos_do_edital(edital)
            ),
            "periodo_escolhido": (
                digitados["periodo"]
                if etapa == "inscricao" and digitados is not None
                else forms.periodo_do_edital(edital)
            ),
            # Após recusa, o que a pessoa digitou; fora disso, o que está gravado — a mesma regra
            # das demais etapas, e o que impede a recusa apagar o preenchimento (029, T047).
            "requerimento_momento": (
                digitados["requerimento_momento"]
                if etapa == "inscricao" and digitados is not None
                else edital.requerimento_momento
            ),
            "requerimento_declaracao": (
                digitados["requerimento_declaracao"]
                if etapa == "inscricao" and digitados is not None
                else edital.requerimento_declaracao
            ),
            "momentos_do_requerimento": MOMENTOS_DO_REQUERIMENTO,
            # A mesma regra, para o teto (RC-12): recusado, volta o texto digitado — um "0" que
            # sumisse do campo deixaria a pessoa sem saber o que a mensagem recusou.
            "teto_de_inscricoes": (
                digitados["teto"]
                if etapa == "inscricao" and digitados is not None
                else edital.max_inscricoes_por_candidato or ""
            ),
            # A pergunta sobre o município (205): recusada a etapa, volta o que foi marcado.
            "solicita_municipio": (
                digitados["solicita_municipio"]
                if etapa == "inscricao"
                and digitados is not None
                and digitados["solicita_municipio"] is not None
                else edital.solicita_municipio
            ),
            "alcance": forms.alcance_da_aplicabilidade(edital) if etapa == "inscricao" else [],
            "transversais": (
                forms.modalidades_em_todos_os_perfis(edital) if etapa == "inscricao" else []
            ),
            "anexos_do_edital": (forms.anexos_do_edital(edital) if etapa == "inscricao" else []),
            # As listas que o marco e o critério escolhem. Só no passo da classificação: montá-las
            # em toda tela custaria duas consultas por render sem servir a nenhuma delas.
            "etapas_classificatorias": (
                _etapas_e_fatos_do_edital(edital)[0] if etapa == "classificacao" else []
            ),
            # Todas as Etapas, para a Etapa governada pelo corte: ela não precisa classificar
            # (014, FR-224).
            "etapas_governaveis": (_etapas_governaveis(edital) if etapa == "classificacao" else []),
            "fatos_declarados": (
                _etapas_e_fatos_do_edital(edital)[1] if etapa == "classificacao" else []
            ),
            "etapas_avaliacao": (
                _cartoes_das_etapas(
                    _reexibir_etapas(digitados)
                    if digitados is not None
                    else forms.etapas_do_edital(edital),
                    forms.eventos_do_edital(edital),
                    # Os avisos são do conteúdo gravado; sobre o que a recusa reexibe, eles
                    # contradiriam a escolha que está na tela — e quem fala ali é a recusa.
                    pendencias if digitados is None else [],
                    # O contexto dos modelos (199): o gravado, ou, depois de uma recusa, o que o
                    # envio confirmaria — a recusa não pode desfazer uma resposta dada.
                    forms.contextos_a_gravar(digitados)
                    if digitados is not None
                    else modelos_de_etapa_command.ler(edital),
                )
                if etapa == "etapas"
                else []
            ),
            # A escolha dos modelos de etapa (199, FR-10100). Só no passo das Etapas.
            "opcoes_dos_modelos": (
                modelos_de_etapa_ui.opcoes_da_escolha() if etapa == "etapas" else []
            ),
            # Os documentos que comprovam critério do barema (146, FR-5205). Só no passo das
            # Etapas, pela razão das listas da classificação acima.
            "documentos_do_barema": (
                forms.documentos_para_o_barema(edital) if etapa == "etapas" else []
            ),
            # O que o alcance oferece (163, UX-731), pela mesma razão: só no passo das Etapas.
            "modalidades_do_alcance": (
                forms.modalidades_para_o_alcance(edital) if etapa == "etapas" else None
            ),
            "secoes": (
                _reexibir_secoes(edital, digitados, snapshot_da_etapa)
                if etapa == "conteudo" and digitados is not None
                else forms.secoes_do_edital(edital, snapshot_da_etapa)
            ),
            # A regra de validade, na seção "Prazo de validade" (187, UX-1100). Na volta com recusa,
            # o que foi escolhido, e não o gravado — como as seções.
            "validade": (
                forms.validade_para_o_formulario(
                    forms.ler_validade(request.POST) if digitados is not None else edital.validade
                )
                if etapa == "conteudo"
                else None
            ),
            # Na apresentação por perguntas o número vem do servidor, e o script da etapa não o
            # reconta (069, R-003).
            "numeracao_apresentada": (
                etapa == "conteudo" and forms.numeracao_apresentada(snapshot_da_etapa)
            ),
            "reservas": forms.RESERVA,
            "conferencia": conferencia,
            # O mapa do certame (199, FR-10126): só antes da publicação, lido do rascunho e das
            # pendências desta mesma tela — os avisos dele são estes, postos no ponto (D-009).
            "mapa_do_certame": (
                mapa_do_certame.mapa(
                    snapshot_da_revisao,
                    pendencias,
                    modelos_de_etapa_command.ler(edital),
                    lambda item: reverse("interface:compor-etapa", args=[edital.id, item["etapa"]])
                    + (item.get("ancora") or ""),
                )
                if etapa == "revisao"
                and versao_vigente is None
                and edital.status in ANTES_DA_PUBLICACAO
                else None
            ),
            "definitivos": definitivos,
            "pendencias": pendencias,
            # A tela de revisão mostra tudo; as demais, só o que se resolve nelas — pendência
            # exibida onde não há como agir vira ruído que a pessoa aprende a ignorar.
            "pendencias_aqui": [
                item
                for item in _pendencias_da_etapa(pendencias, etapa)
                if not (etapa == "etapas" and _da_publicacao_propria(item))
                # A decisão do modelo a confirmar já está no aviso do cartão, com o caminho até o
                # campo (199, oportunidade 8): no alto do passo, ela se lia duas vezes. A Revisão
                # continua com todas (FR-10143).
                and not (etapa == "etapas" and item["codigo"] == DECISAO_DO_MODELO)
            ],
            # Partir de um Edital anterior só é oferecido onde é possível: rascunho vazio e
            # permissão de elaborar (023, FR-001, FR-002). Oferecer o que se vai recusar é pior do
            # que não oferecer — e a conta das seis coleções só é paga na etapa que exibe o cartão.
            "pode_reaproveitar": (editavel and etapa == CHAVES_ETAPA[0] and rascunho_vazio(edital)),
            # Partir de um modelo da instituição (188, FR-9022): a condição dos outros dois atalhos,
            # porque a mesma regra de rascunho vazio vale para os três.
            "pode_partir_de_modelo": (
                editavel
                and etapa == CHAVES_ETAPA[0]
                and rascunho_vazio(edital)
                # A pergunta do porteiro, como a importação faz: sem ela o cartão seria oferecido
                # num Processo encerrado, e o detalhe culparia o modelo pela recusa do Processo.
                and importacao_porta.processo_aceita_mudancas(edital)
            ),
            # O aviso permanente, em todas as etapas: este Edital partiu de outro, e as informações
            # são da oferta anterior até alguém atualizá-las (023, FR-014). Desde a `188`, também
            # quando partiu de um modelo, que é a mesma cópia com a versão fixada.
            "origem_reaproveitada": (
                origem_do_rascunho := _origem_reaproveitada(edital, etapa=etapa)
            ),
            "modelo_aplicado": request.GET.get("salvo") == "modelo",
            # O Edital que partiu de um arquivo exportado (255): a notícia da importação, e, na
            # Revisão, o que mudou desde ela (FR-15960) — comparado com o retrato do registro.
            "exportado_importado": request.GET.get("salvo") == "exportado",
            "mudou_desde_a_importacao": (
                edital_exportado_command.o_que_mudou(
                    origem_do_rascunho["registro"], snapshot_da_revisao
                )
                if etapa == "revisao"
                and versao_vigente is None
                and origem_do_rascunho
                and origem_do_rascunho.get("exportado")
                else None
            ),
            # Partir de um arquivo de configuração (183, UX-1050): a mesma condição do
            # reaproveitamento, porque a mesma regra de rascunho vazio vale para os dois.
            "pode_importar": (
                editavel
                and etapa == CHAVES_ETAPA[0]
                and rascunho_vazio(edital)
                and importacao_porta.processo_aceita_mudancas(edital)
            ),
            # O painel da importação, enquanto o Edital não é publicado, a quem lê o rascunho
            # (FR-8547, FR-8551). Uma consulta à trilha, e só para quem pode ler.
            **_contexto_da_importacao(request, edital, ator, etapa),
        },
    )


def _contexto_da_importacao(request, edital, ator, etapa):
    from processo_seletivo.editais.application.importacao import importacao_do_edital
    from processo_seletivo.interface.importacao import decisoes_legiveis

    if edital.status not in ANTES_DA_PUBLICACAO or not leitura_do_nao_publicado.le_o_conteudo(ator):
        return {"importacao": None}
    importacao = importacao_do_edital(edital)
    if importacao is None:
        return {"importacao": None}
    acabou_de_importar = request.GET.get("salvo") == "importacao"
    return {
        "importacao": importacao,
        "importacao_decisoes": decisoes_legiveis(importacao["decisoes"]),
        "importacao_concluida": acabou_de_importar,
        # Aberto na página que segue a importação, e na volta de uma marca; recolhido no resto
        # (UX-1056). Sem estado guardado: a URL diz de onde a pessoa veio.
        "painel_aberto": acabou_de_importar or request.GET.get("painel") == "importacao",
        "pode_marcar_importacao": pode_compor(edital, ator),
        # Para o botão de quem ainda não conferiu o item, mesmo depois da marca de outra pessoa.
        "sujeito_atual": ator.subject,
        "grupo_aberto": request.GET.get("grupo", ""),
        "etapa_atual": etapa,
    }


@require_http_methods(["GET", "POST"])
def reaproveitar(request, edital_id):
    """Escolher o Edital de onde partir, e partir (023, US1).

    A view não decide nada: lista as origens elegíveis, lê dois campos e chama o comando. Os dois
    campos são a origem e a chave de idempotência — `forms.py` existe para reconstruir coleções a
    partir de campos indexados, e aqui não há coleção.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    composicao = reverse("interface:compor-etapa", args=[edital.id, CHAVES_ETAPA[0]])
    # **Antes do comando, só o que não muda com a operação**: a permissão de elaborar e o escopo,
    # que são autorização. Situação do Edital, Processo e rascunho vazio ficam **inteiramente** para
    # o serviço, depois da reserva da chave (`FR-017a`, `§7.1`).
    #
    # A razão é a mesma que moveu a reserva para antes das precondições, e vale para todas elas, não
    # só para o rascunho: a operação muda o estado que seria conferido. Depois da primeira cópia o
    # rascunho tem conteúdo — e o Edital pode até ter avançado de situação, se alguém o submeteu no
    # intervalo. Barrar o reenvio aqui devolveria 404 onde a reserva já tem resposta pronta.
    if not ator.can("edital:elaborar"):
        raise Http404
    # A exibição é outra conversa: o que a tela oferece precisa ser o que a tela consegue fazer.
    # **Rascunho cheio não fecha mais a porta**, ele muda o que a porta avisa: escolher outra origem
    # substitui o que está aqui, e o que se perde é enumerado antes de se perder (D-009).
    if request.method == "GET" and edital.status != Edital.Status.EM_ELABORACAO:
        raise Http404
    vazio = rascunho_vazio(edital)

    erros = []
    if request.method == "POST":
        origem_id = request.POST.get("origem", "")
        confirmada = bool(request.POST.get("confirmar_troca"))
        chave = request.POST.get("chave_idempotencia", "")
        try:
            reaproveitar_edital(
                actor=ator,
                edital_id=edital.id,
                origem_id=origem_id,
                expected_revision=edital.revision,
                idempotency_key=chave,
                correlation_id=request.correlation_id,
                substituindo=confirmada,
            )
        except DomainError as exc:
            # **A tela de confirmação é a recusa apresentada na forma em que se pode agir sobre
            # ela**, e não uma segunda verificação da mesma precondição. A ordem importa por uma
            # razão que já custou dois defeitos: perguntar antes de chamar o comando faria a
            # repetição conhecida — mesma chave, cópia já feita — cair na pergunta em vez de
            # terminar onde a primeira terminou. Quem sabe se é repetição é a reserva, e ela mora
            # no comando.
            #
            # A lista é o requisito: descartar em silêncio e reaproveitar em silêncio são os dois
            # erros simétricos, e enumerar o que se perde antes de perder é o que evita os dois
            # (`portal/descarte.html`, e agora aqui).
            origem = (
                origens_elegiveis(ator, excluindo=edital.pk).filter(pk=origem_id).first()
                if exc.code == "draft_not_empty" and not confirmada
                else None
            )
            if origem is not None:
                return render(
                    request,
                    "interface/reaproveitar_confirmar.html",
                    {
                        "edital": edital,
                        "origem": com_resumo_da_origem([origem])[0],
                        "descarte": o_que_sera_descartado(edital),
                        "chave_idempotencia": chave,
                        "voltar": reverse("interface:reaproveitar", args=[edital.id]),
                    },
                )
            erros.append({"mensagem": exc.detail, "ancora": ""})
        else:
            return redirect(f"{composicao}?salvo=reaproveitamento")

    from django.core.paginator import Paginator

    busca = (request.GET.get("busca") or "").strip()
    origens = origens_elegiveis(ator, excluindo=edital.pk, busca=busca)
    # Paginada porque o acervo só cresce: a lista é de **todos** os Editais publicados do escopo, e
    # uma instituição com alguns anos de casa tem centenas. O tamanho é o das demais listas da
    # gestão.
    paginas = Paginator(origens, 20)
    pagina = paginas.get_page(request.GET.get("pagina") or 1)
    return render(
        request,
        "interface/reaproveitar.html",
        {
            "edital": edital,
            "pagina": pagina,
            # O que cada origem traz, contado no conteúdo que vigora — só da página exibida, que é
            # o que separa duas consultas de uma por linha.
            "origens": com_resumo_da_origem(pagina.object_list),
            "busca": busca,
            "total": paginas.count,
            # A pergunta que trouxe a pessoa até aqui viaja com a paginação: avançar de página não
            # pode desfazer o filtro.
            "filtro": urlencode({"busca": busca}) if busca else "",
            "vazio": vazio,
            # O que a escolha vai substituir, quando houver o que substituir.
            "descarte": None if vazio else o_que_sera_descartado(edital),
            "erros": erros,
            "voltar": composicao,
            # A chave atravessa o reenvio do formulário, como nas telas de criação: recarregar
            # depois de uma recusa não pode produzir duas cópias.
            "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        },
    )


def _reexibir_perfis(perfis, *, edital=None):
    """Após erro, devolve o que a pessoa digitou — nunca o que estava salvo.

    **A nota do cadastro é a exceção** (162, FR-6932): o número vem do corte **salvo**, que não está
    no formulário da etapa. Com o Edital, ela é a do Perfil gravado; sem ele — a cópia que ainda não
    existe —, a dos marcos que a cópia leva.
    """
    gravados = (
        {perfil["id"]: perfil["cadastro"] for perfil in forms.perfis_do_edital(edital)}
        if edital is not None
        else {}
    )
    return [
        {
            **perfil,
            "requirements": "\n".join(perfil["requirements"]),
            "modalidades": [
                _reexibir_modalidade(modalidade) for modalidade in perfil["competitionModalities"]
            ],
            # As linhas nascem das Modalidades **do formulário**, e não das gravadas: a recusa que
            # esta tela está mostrando pode ter sido causada por uma Modalidade que ainda não
            # existe no banco, e derivar dali devolveria a tela sem o que a pessoa digitou (R-009).
            "quadro": forms.quadro_do_formulario(perfil),
            # Pela mesma razão: a lista reservada que faz o bloco existir pode ter sido acrescentada
            # neste envio, e ainda não estar no banco. Lida do formulário, a tela volta com o bloco
            # que a pessoa tinha na frente quando a recusa aconteceu (027, FR-321).
            "tem_lista_reservada": bool(listas_reservadas(perfil)),
            # **Os fatos e a reversão na forma que o cartão lê** (achado da `043`, R-012). A leitura
            # devolve `declaredFacts` e `{"kind": …}`; o cartão desenha `perfil.fatos` e compara a
            # reversão com o texto da espécie. Sem a tradução, a recusa devolvia o cartão **sem os
            # fatos** e com a reversão desmarcada — e a gravação seguinte apagava os dois, em
            # silêncio. A duplicação passa pelo mesmo caminho, e a cópia nascia sem eles.
            "fatos": perfil.get("declaredFacts") or [],
            "vacancyReversion": (perfil.get("vacancyReversion") or {}).get("kind") or "",
            # A sequência de convocação (184) como o cartão a desenha: códigos, uma por linha.
            "convocationSequenceText": forms.texto_da_sequencia(
                perfil.get("convocationSequence"), perfil.get("competitionModalities") or []
            ),
            "convocationSequenceEnd": (perfil.get("convocationSequence") or {}).get("endRule")
            or "",
            # Os marcos que a cópia ainda não gravada leva (043, R-003, FR-650). Sem esta linha a
            # recusa devolveria a cópia sem eles, e a gravação seguinte a gravaria sem marco nenhum
            # — em silêncio, porque Perfil sem marco só é recusado na publicação.
            "marcos_em_transito": _marcos_em_transito(perfil),
            "cadastro": gravados.get(perfil.get("id")) or forms.cadastro_para_o_cartao(perfil),
        }
        for perfil in perfis
    ]


def _marcos_em_transito(perfil):
    """O campo oculto da cópia, ou `""` — Perfil lido da tela não traz marco de outro jeito.

    Leva os marcos **e** quais deles têm código e denominação derivados do Perfil, medidos agora,
    enquanto o Código ainda é o que os derivou: a leitura seguinte os deriva de novo do Código que
    estiver digitado então (`forms._marcos_do_perfil`).
    """
    marcos = perfil.get("classificationMilestones") or []
    if not marcos:
        return ""
    derivados = duplicacao.derivacoes(
        marcos, codigos={perfil.get("code")}, nomes={perfil.get("name")}
    )
    return json.dumps({"marcos": marcos, "derivados": derivados}, cls=DjangoJSONEncoder)


def _conferir_marcos_em_transito(edital, perfis):
    """Os marcos em trânsito só citam Etapas **deste** Edital e fatos **do próprio** Perfil.

    O campo oculto da cópia (043, R-003) é entrada de quem envia, e não passa pelo leitor da etapa
    Classificação. Sem esta conferência, um envio forjado gravaria num Perfil novo marcos citando
    Etapas de outro Edital, ou fatos de outro Perfil, e a inconsistência só apareceria na
    publicação. Perfil já gravado fica de fora: para ele a gravação preserva os marcos gravados, e
    o campo é ignorado.
    """
    novos = [perfil for perfil in perfis if perfil.get("classificationMilestones")]
    if not novos:
        return
    gravados = {str(item) for item in edital.perfis.values_list("id", flat=True)}
    etapas = {str(item) for item in edital.etapas.values_list("id", flat=True)}
    for perfil in novos:
        if str(perfil.get("id")) in gravados:
            continue
        fatos = {str(fato.get("id")) for fato in perfil.get("declaredFacts") or []}
        for marco in perfil["classificationMilestones"]:
            citadas = list(marco.get("stages") or [])
            citadas.append((marco.get("drawMethod") or {}).get("qualifyingStageId"))
            governada = (marco.get("cutRule") or {}).get("governedStage")
            if governada != faixa.SEM_ETAPA_GOVERNADA:
                citadas.append(governada)
            citados = []
            for criterio in marco.get("tiebreakers") or []:
                parametros = criterio.get("parameters") or {}
                citadas.append(parametros.get("stageId"))
                citados.append(parametros.get("factId"))
            if {str(item) for item in citadas if item} - etapas or {
                str(item) for item in citados if item
            } - fatos:
                raise ValueError(
                    f"O Perfil {perfil.get('code') or ''} leva marcos que citam Etapa ou fato que "
                    "não são deste Edital nem deste Perfil. Remova-o e duplique a origem de novo."
                )


def _campo_do_arredondamento(perfis):
    """Para onde a ajuda "Casas decimais e arredondamento" leva no marco da âncora (067, FR-427).

    Sob sorteio declarado o campo não está no cartão (D-008); o destino passa a ser a forma da
    ordem, que é a pergunta que o tirou — o texto da ajuda já diz que sob sorteio não se arredonda.
    """
    for perfil in perfis or []:
        if perfil.get("marcos"):
            return "orderProduction" if marcos.declara_sorteio(perfil["marcos"][0]) else "scale"
    return "scale"


def _ancora_do_primeiro_marco(perfis):
    """`marco-<perfil>-0` do primeiro Perfil que tem marco; `""` quando nenhum tem (030, FR-426)."""
    for perfil in perfis or []:
        if perfil.get("marcos"):
            return f"marco-{perfil['id']}-0"
    return ""


def _grupos_na_tela(request, edital, digitados):
    """O digitado depois de uma recusa — inclusive a lista esvaziada —, e o gravado fora disso."""
    dos_campos = forms.ler_grupos(request.POST) if digitados is not None else None
    return forms.grupos_do_edital(edital) if dos_campos is None else dos_campos


def _reexibir_classificacao(edital, marcos_por_perfil):
    """Funde o digitado sobre os Perfis persistidos depois de uma recusa.

    O POST deste passo traz somente os marcos. Voltar a consultar `perfis_do_edital` sem esta
    transformação fazia a resposta 200 descartar visualmente tudo o que a pessoa acabara de
    preencher, embora o domínio tivesse recusado justamente para que ela pudesse corrigir.
    """
    perfis = forms.perfis_do_edital(edital)
    for perfil in perfis:
        digitados = marcos_por_perfil.get(perfil["id"], [])
        perfil["marcos"] = [_reexibir_marco(marco) for marco in digitados]
    return perfis


def _impressao_dos_marcos(marcos):
    """Os marcos como o cartão os desenha, normalizados para comparar (053, R-005).

    **Pela mesma `_reexibir_marco` dos dois lados**: é ela que desenha o cartão depois de uma
    recusa, e o que ela não desenha não entra na comparação — o falso positivo que a 052 pagou
    comparando campos que o cartão não mostra. A normalização é a do que a gravação e a leitura
    escrevem diferente: inteiro e texto, `None` e vazio, a ordem das Etapas, dos marcos e dos
    critérios.
    """

    def normal(valor):
        if isinstance(valor, list):
            return sorted(normal(item) for item in valor)
        if isinstance(valor, dict):
            return sorted((chave, normal(item)) for chave, item in valor.items())
        return "" if valor is None else str(valor)

    return sorted(normal(_reexibir_marco(marco)) for marco in marcos or [])


def _marcos_alterados(digitados, edital):
    """Os Perfis cujos marcos a tela devolve diferentes do gravado (053, FR-967).

    Só quando a tela volta do digitado — recusa, prévia, cancelamento, restauração —, que é quando o
    valor inicial dos campos já não é o gravado e a tela, sozinha, não teria como saber.
    """
    gravados = {
        str(perfil.id): forms.marcos_persistidos(perfil)
        for perfil in edital.perfis.prefetch_related("marcos__criterios")
    }
    return {
        str(perfil)
        for perfil, do_perfil in (digitados or {}).items()
        if _impressao_dos_marcos(do_perfil) != _impressao_dos_marcos(gravados.get(str(perfil)))
    }


def _reexibir_marco(marco):
    arredondamento = marco.get("rounding") or {}
    return {
        "id": marco.get("id", ""),
        "code": marco.get("code", ""),
        "name": marco.get("name", ""),
        # Sem esta linha, uma recusa devolveria o cartão sem a resposta de entrada — e o cartão
        # sem resposta esconde tudo o que a resposta revela (030, FR-413).
        "orderProduction": marco.get("orderProduction", ""),
        "etapas": marco.get("stages") or [],
        "operation": marco.get("operation", ""),
        "normalization": marco.get("normalization", ""),
        "scale": arredondamento.get("scale", ""),
        "mode": arredondamento.get("mode", ""),
        # **Os três blocos opcionais, que esta função perdia.** Quem declarava um corte, errava
        # outro campo e recebia a recusa via o corte sumir da tela — e o salvamento seguinte
        # gravava o Edital sem ele. A recusa existe para que a pessoa corrija o que errou, e não
        # para apagar o que ela acertou.
        **forms.blocos_opcionais_do_marco(marco),
        "groupPriority": bool(marco.get("groupPriority")),
        "criterios": [_reexibir_criterio(item) for item in marco.get("tiebreakers") or []],
    }


def _reexibir_criterio(criterio):
    parametros = criterio.get("parameters") or {}
    return {
        "id": criterio.get("id", ""),
        "order": criterio.get("order", ""),
        "type": criterio.get("type", ""),
        "target": parametros.get("stageId") or parametros.get("factId") or "",
        "whenMissing": criterio.get("whenMissing", ""),
    }


def _reexibir_modalidade(modalidade):
    regra = modalidade.get("normativeRule") or {}
    percentual = regra.get("percentage")
    return {
        "id": modalidade.get("id", ""),
        "code": modalidade.get("code", ""),
        "name": modalidade.get("name", ""),
        "description": modalidade.get("description", ""),
        # A Regra que ainda não existe nasce com identidade, como em
        # `_modalidade_para_o_formulario`: vazia, quem digitasse um fundamento na Modalidade sem
        # Regra — a ampla concorrência de toda cópia (043) — gravaria uma Regra de `id` vazio.
        "ruleId": regra.get("id") or str(uuid4()),
        "foundation": regra.get("foundation", ""),
        "version": regra.get("version", ""),
        "percentage": "" if percentual is None else f"{percentual:f}",
        "rounding": (
            forms.FORA_DA_LISTA
            if forms.FORA_DA_LISTA in (regra.get("rounding") or {})
            else forms.arredondamento_para_o_formulario(regra.get("rounding"))
        ),
    }


def _reexibir_secoes(edital, digitadas, snapshot=None):
    """Após erro, o texto digitado por cima da estrutura do catálogo, que não vem do formulário.

    **Textual ausente em `digitadas` é textual que chegou vazia**, e volta vazia. O formulário
    envia todas as textuais, e `ler_secoes` descarta a vazia; cair no texto gravado devolvia à
    tela a seção que a pessoa tinha acabado de apagar, e o próximo Salvar a gravaria de novo sem
    aviso. Desde a `054` esvaziar uma seção a tira do documento (FR-982), e a reexibição não pode
    desfazer isso (code review do PR 233).

    O número continua o do conteúdo gravado; o script da etapa o refaz sobre o que está nos campos.
    """
    texto = {item["key"]: item["content"] for item in digitadas}
    return [
        secao if secao["gerada"] else {**secao, "content": texto.get(secao["key"], "")}
        for secao in forms.secoes_do_edital(edital, snapshot)
    ]


def _reexibir_etapas(etapas):
    """Após erro, devolve o que a pessoa digitou — inclusive o valor que o domínio recusou."""
    return [
        {
            **etapa,
            "weight": "" if etapa["weight"] is None else f"{etapa['weight']:f}",
            "minimumScore": "" if etapa["minimumScore"] is None else f"{etapa['minimumScore']:f}",
            "scheduleEventId": etapa["scheduleEventId"] or "",
            # O barema digitado (146), com o número como foi escrito e o vazio como vazio.
            "criteria": [
                {
                    **criterio,
                    "maximumScore": _decimal_digitado(criterio.get("maximumScore")),
                    "pointsPerUnit": _decimal_digitado(criterio.get("pointsPerUnit")),
                    "documentRequirementId": criterio.get("documentRequirementId") or "",
                }
                for criterio in etapa.get("criteria") or []
            ],
        }
        for etapa in etapas
    ]


def _decimal_digitado(valor):
    return "" if valor is None else f"{valor:f}"


def _reexibir_eventos(eventos, gravados=()):
    """O que foi digitado, de volta ao formulário, com o que a tela do Cronograma não digita.

    O vínculo com a publicação própria (185, FR-8712) vem do gravado, pela identidade: o
    formulário não o carrega, e sem ele o Evento vinculado voltava da recusa com a lixeira — e
    removê-lo produzia outra recusa, ancorada numa Etapa que não está nesta tela.
    """
    vinculos = {str(item["id"]): item.get("vinculoDoResultado", "") for item in gravados}
    return [
        {
            **evento,
            "startAt": evento["startAt"].strftime("%Y-%m-%dT%H:%M") if evento["startAt"] else "",
            "endAt": evento["endAt"].strftime("%Y-%m-%dT%H:%M") if evento["endAt"] else "",
            "vinculoDoResultado": vinculos.get(str(evento.get("id", "")), ""),
        }
        for evento in eventos
    ]


# Qual coleção do rascunho cada etapa do assistente escreve.
COLECAO_DA_ETAPA = {
    "perfis": "profiles",
    # Escreve em `profiles` como o passo de Perfis, porque o marco mora dentro do Perfil. O que
    # muda é **o que** do Perfil vem do formulário: ali, o Perfil inteiro; aqui, só os marcos,
    # fundidos sobre o que já está persistido.
    "classificacao": "profiles",
    "cronograma": "schedule",
    "etapas": "stages",
    "conteudo": "sections",
}

# O que a tela da etapa **não** oferece e, por isso, não pode apagar.
#
# `replace_draft` substitui o rascunho inteiro: a coleção da etapa atual vem do formulário, e o
# formulário conhece só os campos que desenha. Sem esta fusão, gravar de novo a etapa dona da
# coleção apaga em silêncio decisão tomada noutra tela — corrigir a data de um Evento
# desdesignava o período de inscrições, que é decisão da etapa `Inscrição`.
#
# É o mesmo defeito que `eventos_persistidos` tinha, pelo outro caminho: lá o estado se perdia ao
# gravar **outra** etapa; aqui, ao gravar a **própria**. Fechar só um dos dois deixaria a marca
# morrendo por meia jornada.
PRESERVADO_DA_ETAPA = {
    # O vínculo com a publicação própria (185, D-002) entra pela razão do período de inscrições:
    # quem o decide é outra etapa — a das Etapas —, e esta não o desenha.
    "cronograma": ("status", "isRegistrationPeriod", "stageResult"),
    # Os objetos do Perfil que **esta** tela não desenha. O quadro de vagas **não** entra aqui, e
    # não é esquecimento: esta tela o desenha, e preservar o gravado por cima do digitado faria
    # remover uma linha ser impossível — a remoção voltaria da fusão (025, T034).
    #
    # Os marcos entram pela razão oposta, e custaram o percurso E2E da 014: quem desenha o marco é
    # a etapa `classificacao`, que tem ramo próprio logo abaixo. Sem preservá-los aqui, salvar os
    # Perfis mandava `classificationMilestones: []` para o `replace_draft` — que apaga e recria — e
    # o marco inteiro sumia sem erro nenhum, levando junto a regra de corte declarada na etapa
    # anterior (014, E2E14-001).
    "perfis": ("classificationMilestones",),
}

LEITURA_DA_ETAPA = {
    "identificacao": forms.ler_identificacao,
    "perfis": forms.ler_perfis,
    "cronograma": forms.ler_eventos,
    "etapas": forms.ler_etapas,
    "classificacao": forms.ler_classificacao,
    "inscricao": forms.ler_inscricao,
    "conteudo": forms.ler_secoes,
}


def _ler_etapa(request, etapa):
    return LEITURA_DA_ETAPA[etapa](request.POST)


def _linhas_gerais_rederivadas(etapa, digitados):
    """Os Perfis cuja linha geral a gravação vai reafirmar com o total, e com outro número (027).

    Acontece quando a última lista reservada sai do Perfil: a repartição deixa de existir, a ampla
    concorrência volta a ser a vaga imediata inteira, e o número que estava declarado na linha é
    substituído. A derivação está certa — com uma lista de concorrência só, os dois são o mesmo
    número —, mas fazê-lo sem dizer seria esconder do operador que a conta dele mudou.

    Só reporta quando o valor **muda**: reafirmar 2 sobre 2 não é notícia.
    """
    if etapa != "perfis":
        return []
    reafirmadas = []
    for perfil in digitados or []:
        if not isinstance(perfil, dict) or listas_reservadas(perfil):
            continue
        total = perfil.get("immediateVacancies")
        geral = next(
            (
                linha
                for linha in perfil.get("vacancyTable") or []
                if isinstance(linha, dict) and not linha.get("modalityId")
            ),
            None,
        )
        if geral is None or geral.get("immediateVacancies") == total:
            continue
        reafirmadas.append({"code": perfil.get("code") or "", "total": total})
    return reafirmadas


def _da_convocacao_na_tela(request, edital):
    enviado = forms.lugar_da_convocacao(request.POST) if request.method == "POST" else None
    return {
        "lugar_da_convocacao": enviado
        or {
            "callVenue": edital.lugar_da_convocacao,
            "callVenueAddress": edital.endereco_da_convocacao,
        },
        "eventos_do_atendimento": forms.eventos_do_atendimento(edital),
    }


def _comuns(perfis, dados):
    """Os valores do controle do Edital: o escolhido neste envio, senão o que os Perfis concordam.

    `varia` diz se os Perfis divergem — o controle mostra isso em vez de um valor, porque "não
    declarado" seria falso sobre um Edital em que metade dos Perfis declara.
    """
    comuns = {}
    for campo in regra_da_aplicacao.CAMPOS_DO_PERFIL:
        valores = {regra_da_aplicacao.valor_do_campo(perfil, campo) for perfil in perfis or []}
        chave = f"edital-{campo}"
        comuns[campo] = (
            dados.get(chave) if chave in dados else regra_da_aplicacao.valor_comum(perfis, campo)
        )
        comuns[f"{campo}_varia"] = len(valores) > 1
    return comuns


def _escolhas_pendentes_na_tela(edital, digitados, controle):
    """As escolhas pendentes do controle do Edital, sobre o que esta tela mostra (051).

    Na forma do conteúdo, e não na do formulário: é nela que a reversão enxerga a lista reservada,
    e a tela aberta sem envio desenha o gravado.
    """
    if not controle:
        return {}
    gravados = forms.perfis_persistidos(edital)
    return aplicacao_ui.escolhas_pendentes(
        gravados if digitados is None else digitados, controle, gravados=gravados
    )


#: As etapas com a vista do conjunto e um Perfil por vez: a dos Perfis (052) e a da Classificação
#: (053).
ETAPAS_DA_VISTA = ("perfis", "classificacao")

#: As etapas em que o gesto de aplicar aos demais Perfis existe (051): o marco é da Classificação; a
#: Modalidade, a forma de convocação e a reversão, dos Perfis.
ETAPAS_DO_GESTO = ("classificacao", "perfis")


def _gesto(request, ator, edital, etapa, pedido, erros):
    """`(digitados, prévia, destino)` de um envio que pede ou confirma o gesto (051).

    Nada é gravado sem confirmação, e a confirmação só grava se a prévia de agora for a que foi
    mostrada (FR-919): a impressão cobre todos os destinos, e qualquer mudança na tela ou no banco
    entre as duas faz a tela mostrar a prévia nova, com a razão.
    """
    try:
        digitados = _ler_etapa(request, etapa)
    except ValueError as exc:
        erros.append(_recusa(exc, None, etapa))
        return None, None, None
    if pedido.cancelar:
        return digitados, None, None
    try:
        efeitos, perfis, origem, na_tela = aplicacao_ui.efeitos(
            pedido, etapa=etapa, digitados=digitados, dados=request.POST, edital=edital
        )
    except aplicacao_ui.PedidoInvalido:
        erros.append(
            {
                "mensagem": (
                    "A origem pedida não está nesta tela. Recarregue a etapa e peça a aplicação "
                    "de novo."
                ),
                "ancora": "",
            }
        )
        return digitados, None, None
    recusa = ""
    if pedido.confirmar:
        if regra_da_aplicacao.assinatura(efeitos) != pedido.impressao:
            recusa = (
                "O que estava na tela mudou depois da prévia. Confira a prévia de agora antes de "
                "aplicar."
            )
        elif not regra_da_aplicacao.alcancados(efeitos, pedido.incluidos):
            recusa = "Nenhum Perfil está marcado para receber a aplicação."
    if not pedido.confirmar or recusa:
        return (
            digitados,
            aplicacao_ui.previa(
                pedido,
                efeitos,
                perfis,
                edital=edital,
                dados=request.POST,
                recusa=recusa,
                valor=na_tela,
            ),
            None,
        )
    novos = aplicacao_ui.aplicar(pedido, efeitos, perfis, dados=request.POST)
    # **A outra escolha do Edital sobrevive à confirmação.** A forma de convocação e a reversão
    # podem ter mudado juntas, e confirmar uma delas — ou a Modalidade — grava e redireciona: sem
    # guardá-la, a outra sumiria da tela em silêncio. A do próprio gesto não volta, porque o que
    # ficou de fora dele foi excluído na prévia, de propósito.
    escolhas = (
        {
            f"edital-{campo}": valor
            for campo, valor in aplicacao_ui.escolhas_pendentes(
                novos, request.POST, gravados=forms.perfis_persistidos(edital)
            ).items()
            if pedido.valor != f"edital:{campo}"
        }
        if etapa == "perfis"
        else {}
    )
    try:
        if etapa == "perfis":
            _conferir_marcos_em_transito(edital, novos)
        _gravar_etapa(
            request,
            ator,
            edital,
            etapa,
            novos,
            gesto={
                "registro": aplicacao_ui.registro(
                    pedido, efeitos, perfis, etapa=etapa, origem=origem
                ),
                "razao": aplicacao_ui.razao(pedido, efeitos, origem=origem),
            },
        )
    except (ValueError, DomainError) as exc:
        erros.append(_recusa(exc, novos, etapa))
        return novos, None, None
    quantos = len(regra_da_aplicacao.alcancados(efeitos, pedido.incluidos))
    if escolhas:
        request.session["escolhas_do_edital"] = escolhas
    return (
        novos,
        None,
        f"{reverse('interface:compor-etapa', args=[edital.id, etapa])}"
        f"?salvo={etapa}&aplicado={quantos}",
    )


@transaction.atomic
def _gravar_etapa(request, ator, edital, etapa, digitados, *, gesto=None):
    """Grava uma seção preservando a outra: replace_draft substitui o rascunho inteiro.

    Com `gesto` (051), grava pelo mesmo `replace_draft` e registra o gesto na mesma transação.
    """
    if etapa == "etapas":
        _conferir_pontuacao_por_unidade(digitados)
    if etapa == "identificacao":
        # A identificação não é conteúdo do rascunho: tem ato próprio, com auditoria própria.
        return update_edital_identification(
            actor=ator,
            edital_id=edital.id,
            expected_revision=edital.revision,
            title=digitados["title"],
            description=digitados["description"],
            contato=digitados["contato"],
            correlation_id=request.correlation_id,
        )
    # `replace_draft` substitui o rascunho inteiro: o que não for reenviado é apagado. Por isso as
    # três coleções viajam sempre, e só a da etapa atual vem do formulário.
    conteudo = {
        "profiles": forms.perfis_persistidos(edital),
        "schedule": forms.eventos_persistidos(edital),
        "stages": forms.etapas_persistidas(edital),
        "sections": forms.secoes_persistidas(edital),
        "documentRequirements": forms.documentos_persistidos(edital),
    }
    if etapa == "inscricao":
        # A única etapa que escreve em duas coleções, porque a designação do período mora **no**
        # Evento: para quem elabora é uma decisão só — como este Edital recebe inscrição —, e
        # separá-la em duas telas partiria o contrato ao meio.
        conteudo["documentRequirements"] = _preservando(
            digitados["documentos"],
            conteudo["documentRequirements"],
            PRESERVADO_DA_ETAPA.get(etapa, ()),
        )
        conteudo["schedule"] = [
            {**evento, "isRegistrationPeriod": str(evento["id"]) == digitados["periodo"]}
            for evento in conteudo["schedule"]
        ]
        conteudo["stages"] = _sem_documento_removido(
            conteudo["stages"], conteudo["documentRequirements"]
        )
        # **O teto, primeiro de tudo** (RC-12). É coluna de raiz, como o requerimento logo abaixo,
        # e pelo mesmo ato próprio. Vem antes dos outros dois porque é o único destes campos que o
        # formulário deixa digitar à vontade: a recusa dele interrompe a gravação antes que
        # qualquer outra coisa seja escrita.
        teto_command.atualizar_teto_de_inscricoes(
            actor=ator,
            edital_id=edital.id,
            expected_revision=edital.revision,
            teto=digitados["teto"],
            correlation_id=request.correlation_id,
        )
        _recarregar(edital)
        # A pergunta sobre o município (205, FR-10903), pelo mesmo caminho do teto.
        if digitados["solicita_municipio"] is not None:
            residencia_command.atualizar_municipio_do_candidato(
                actor=ator,
                edital_id=edital.id,
                expected_revision=edital.revision,
                solicita=digitados["solicita_municipio"],
                correlation_id=request.correlation_id,
            )
            _recarregar(edital)
        # **Ato próprio, e antes do `replace_draft`** (029, T045). Os dois campos são de **raiz** do
        # Edital, e `replace_draft` não os carrega: passar por ele apagaria as coleções que ele
        # substitui sem gravar nenhum dos dois. O ato próprio também tem auditoria própria, com o
        # momento na razão — quem audita precisa saber *quando* o Edital passou a pedir isto.
        #
        # **Antes, e não depois**: este comando faz `compare_and_swap` e a revisão sobe; chamá-lo
        # depois de `replace_draft` levaria a `expected_revision` obsoleta que o outro acabou de
        # invalidar. Aqui, o `_recarregar(edital)` devolve a revisão que o `replace_draft`
        # seguinte vai declarar.
        atualizar_requerimento_de_matricula(
            actor=ator,
            edital_id=edital.id,
            expected_revision=edital.revision,
            momento=digitados["requerimento_momento"],
            declaracao=digitados["requerimento_declaracao"],
            correlation_id=request.correlation_id,
        )
        _recarregar(edital)
    elif etapa == "classificacao":
        # **Os grupos de prioridade, por ato próprio e antes do `replace_draft`** (204), como a
        # validade na etapa Conteúdo: são do Edital, a recusa deles interrompe a gravação antes de
        # qualquer marco, e a mesma lista não grava nem audita.
        grupos = forms.ler_grupos(request.POST)
        if grupos is not None:
            grupos_command.atualizar_grupos(
                actor=ator,
                edital_id=edital.id,
                expected_revision=edital.revision,
                grupos=[
                    {"id": g["id"], "name": g["nome"], "definition": g["definicao"]} for g in grupos
                ],
                correlation_id=request.correlation_id,
            )
            _recarregar(edital)
            if not grupos:
                # Sem grupo não há o que comprovar, e a etapa Etapas deixa de oferecer a caixa: a
                # marca que ficasse seria uma pendência que nenhuma tela corrige.
                conteudo["stages"] = [
                    {**item, "provesPriorityGroup": False} for item in conteudo["stages"]
                ]
        # Só os marcos vêm do formulário; o resto de cada Perfil é o que já estava gravado.
        marcos_por_perfil = {str(chave): valor for chave, valor in digitados.items()}
        conteudo["profiles"] = [
            {**perfil, "classificationMilestones": marcos_por_perfil.get(str(perfil["id"]), [])}
            for perfil in conteudo["profiles"]
        ]
    else:
        if etapa == "conteudo":
            # **A regra de validade, antes das seções** (187, T-001): coluna de raiz, por ato
            # próprio, como o teto na etapa Inscrição — `replace_draft` não a carrega, e a recusa
            # dela (prazo zero, campo faltando) interrompe a gravação antes de qualquer seção.
            validade_command.atualizar_validade(
                actor=ator,
                edital_id=edital.id,
                expected_revision=edital.revision,
                regra=forms.ler_validade(request.POST),
                correlation_id=request.correlation_id,
            )
            _recarregar(edital)
        colecao = COLECAO_DA_ETAPA[etapa]
        # O gravado, lido uma vez: a fusão por Perfil e a da regra normativa comparam com ele.
        persistidos = conteudo[colecao]
        conteudo[colecao] = _preservando(digitados, persistidos, PRESERVADO_DA_ETAPA.get(etapa, ()))
        if etapa == "perfis":
            conteudo[colecao] = _preservando_a_regra(conteudo[colecao], persistidos)
        if etapa == "etapas":
            # **A segunda etapa que escreve em duas coleções** (185, D-002), como a de Inscrição:
            # a escolha de cada papel marca o Evento adotado ou cria o novo, e o Evento que perdeu
            # a marca continua no Cronograma, sem vínculo (FR-8711, FR-8712, D-009, D-010).
            conteudo["stages"], conteudo["schedule"], desvinculados = (
                forms.com_eventos_da_publicacao_propria(
                    conteudo["stages"],
                    conteudo["schedule"],
                    nomes_anteriores={
                        str(etapa["id"]): etapa.get("name", "") for etapa in persistidos
                    },
                )
            )
            request.eventos_desvinculados = desvinculados
        if etapa == "cronograma":
            _recusar_remocao_do_evento_associado(persistidos, conteudo["schedule"])
    gravar = (
        replace_draft
        if gesto is None
        else lambda **gravacao: gravar_aplicacao(
            registro=gesto["registro"], razao=gesto["razao"], **gravacao
        )
    )
    resultado = _gravar_conteudo(gravar, request, ator, edital, etapa, conteudo)
    if etapa == "etapas":
        # O contexto dos modelos (199, FR-10141), na transação desta gravação (`_gravar_etapa` é
        # atômica): a confirmação gravada sem o rascunho que ela confirma — ou o contrário — seria
        # o descompasso que a derivação do pendente existe para evitar.
        modelos_de_etapa_command.regravar(
            actor=ator,
            edital_id=edital.id,
            registros=forms.contextos_a_gravar(digitados),
        )
    return resultado


def _gravar_conteudo(gravar, request, ator, edital, etapa, conteudo):
    return gravar(
        actor=ator,
        edital_id=edital.id,
        expected_revision=edital.revision,
        profiles=conteudo["profiles"],
        schedule=conteudo["schedule"],
        stages=conteudo["stages"],
        sections=conteudo["sections"],
        document_requirements=conteudo["documentRequirements"],
        # **Só no passo da Classificação, e `None` nos demais** (030, FR-429). É onde o método
        # comum é oferecido, e é o único envio que fala dele: `None` nas outras etapas preserva o
        # que já estava, em vez de apagá-lo na primeira visita ao Cronograma.
        draw_method=(
            forms.metodo_comum_do_formulario(request.POST) or {}
            if etapa == "classificacao"
            else None
        ),
        # Onde a convocação é publicada, só na etapa que o pergunta (217, FR-12006).
        call_venue=forms.lugar_da_convocacao(request.POST) if etapa == "perfis" else None,
        correlation_id=request.correlation_id,
        # O rótulo da etapa, como quem elabora a vê no assistente (FR-042).
        area=dict((chave, rotulo) for chave, rotulo, _ in ETAPAS_COMPOSICAO).get(etapa, ""),
    )


def _recusar_remocao_do_evento_associado(persistidos, digitados):
    """O Evento associado a um papel não sai sozinho pelo Cronograma (185, FR-8712, D-010).

    O cartão já não oferece a lixeira; isto é para o POST que a contorna. Com o rascunho incompleto
    gravável (D-015), a remoção deixaria a Etapa com o papel vazio sem que ninguém a tivesse
    desvinculado — e a recusa diz onde se troca o Evento, que é o caminho de quem quer removê-lo.
    """
    presentes = {str(evento.get("id")) for evento in digitados}
    for evento in persistidos:
        marca = evento.get("stageResult")
        if not marca or str(evento.get("id")) in presentes:
            continue
        papel = PAPEL_COM_ARTIGO.get(marca.get("role"), "um papel")
        raise DomainError(
            "invalid_schedule",
            f"O Evento «{evento.get('description') or evento.get('type') or ''}» é "
            f"{papel} de uma Etapa com publicação própria e não pode ser removido daqui. "
            "No cartão da Etapa, escolha outro Evento para esse papel ou declare Não; depois, "
            "remova-o aqui.",
            422,
        )


def _conferir_pontuacao_por_unidade(etapas):
    """O critério marcado "por unidade" e sem pontos por unidade é recusado (146, D-002).

    Na tela, e não no domínio: o conteúdo não tem a escolha — deduz a forma da presença dos pontos
    —, e gravado assim o critério seria pontuação atribuída pela comissão, o contrário do que a
    pessoa marcou. A recusa nomeia o critério e se ancora no campo que falta.
    """
    for etapa in etapas or []:
        # Na decisória o que se recusa é o barema inteiro (FR-5204), e é essa a frase que a pessoa
        # precisa ler primeiro: corrigir os pontos de uma ficha que não pode existir é perda.
        if etapa.get("forma") == Forma.DECISORIA:
            continue
        for criterio in etapa.get("criteria") or []:
            if criterio.get("modo") == forms.POR_UNIDADE and criterio.get("pointsPerUnit") is None:
                nome = criterio.get("name") or "sem nome"
                raise DomainError(
                    "invalid_stages",
                    f"O critério «{nome}» da Etapa «{etapa.get('name') or 'sem nome'}» é pontuado "
                    "por unidade apresentada e não diz quantos pontos vale cada unidade. Informe "
                    "os pontos por unidade, ou escolha «A comissão atribui os pontos».",
                    422,
                    campo="pointsPerUnit",
                    identidade=str(criterio.get("id") or ""),
                )


def _sem_documento_removido(etapas, documentos):
    """O barema sem o vínculo com o documento que esta gravação remove (146, casos-limite).

    Remover o Documento Exigido na etapa Inscrição desfaz o vínculo do critério que ele comprovava,
    e o critério continua: o barema é da Etapa, e o documento é só a comprovação esperada. Sem isto,
    a gravação seria recusada por um vínculo que a pessoa não vê nesta tela. A API não passa por
    aqui — quem a usa envia o barema que quer, e o vínculo pendente é recusado (FR-5205).
    """
    existentes = {str(documento.get("id")) for documento in documentos}
    return [
        {
            **etapa,
            "criteria": [
                {**criterio, "documentRequirementId": None}
                if criterio.get("documentRequirementId")
                and str(criterio["documentRequirementId"]) not in existentes
                else criterio
                for criterio in etapa.get("criteria") or []
            ],
        }
        for etapa in etapas
    ]


#: Os campos da regra normativa que a etapa Perfis não desenha (051, FR-933, R-007). A fusão de
#: `_preservando` é por Perfil, e não desce na Modalidade: sem esta, gravar a etapa zerava o que a
#: API ou o reuso de Edital (023) tinham gravado neles.
CAMPOS_DA_REGRA_SEM_TELA = ("calculation", "distribution", "callRules", "effectiveFrom")


def _preservando_a_regra(perfis, persistidos):
    """As regras digitadas com os campos sem tela do que está gravado, pela identidade da regra.

    O arredondamento entra quando a tela o devolveu como *"fora da lista"*: é o marcador de que o
    gravado não é da lista fechada, e que ele deve ficar como está.
    """
    gravadas = {
        str((modalidade.get("normativeRule") or {}).get("id")): modalidade["normativeRule"]
        for perfil in persistidos
        for modalidade in perfil.get("competitionModalities") or []
        if modalidade.get("normativeRule")
    }
    resultado = []
    for perfil in perfis:
        modalidades = []
        for modalidade in perfil.get("competitionModalities") or []:
            regra = modalidade.get("normativeRule")
            gravada = gravadas.get(str((regra or {}).get("id")))
            if regra and gravada:
                regra = {
                    **regra,
                    **{
                        campo: gravada[campo]
                        for campo in CAMPOS_DA_REGRA_SEM_TELA
                        if campo in gravada and campo not in regra
                    },
                }
                if forms.FORA_DA_LISTA in (regra.get("rounding") or {}):
                    regra["rounding"] = gravada.get("rounding") or {}
                modalidade = {**modalidade, "normativeRule": regra}
            elif regra and forms.FORA_DA_LISTA in (regra.get("rounding") or {}):
                modalidade = {**modalidade, "normativeRule": {**regra, "rounding": {}}}
            modalidades.append(modalidade)
        resultado.append({**perfil, "competitionModalities": modalidades})
    return resultado


def _preservando(digitados, persistidos, campos):
    """Funde, sobre o que o formulário enviou, os campos que ele não oferece.

    A correspondência é pela identidade, que o formulário carrega em campo próprio. Linha nova —
    sem par no que estava gravado — fica com o padrão do contrato, e é o certo: não há decisão
    anterior a preservar sobre um item que acabou de nascer.
    """
    if not campos:
        return digitados
    anterior = {str(item["id"]): item for item in persistidos}
    fundidos = []
    for item in digitados:
        gravado = anterior.get(str(item.get("id", "")))
        if gravado is None:
            fundidos.append(item)
            continue
        fundidos.append({**item, **{campo: gravado[campo] for campo in campos if campo in gravado}})
    return fundidos


def _indice_de_linha(request):
    """Índice único dentro do formulário — duas linhas com o mesmo índice viram uma só ao ler.

    Nasce no servidor para que a página não dependa de `hx-vals='js:{...}'`, que exige o
    `allowEval` do HTMX e quebraria sob uma CSP que proíba `unsafe-eval`. Quem informar o
    próprio índice continua sendo atendido: é o que a restauração do rascunho local faz.
    """
    informado = request.GET.get("indice", "")
    return informado if informado.isdigit() else str(secrets.randbelow(10**15))


@require_http_methods(["GET"])
def fragmento_perfil(request):
    """O Perfil novo nasce com a linha geral do quadro, e **sem caixa para ela** (027, FR-316).

    A `025` fez a linha nascer com o Perfil porque a seção do quadro aparecia vazia — título e mais
    nada — e quem compunha do zero não tinha onde escrever a quantidade da ampla concorrência. A
    `027` resolveu o mesmo beco por outro lado, e melhor: o Perfil novo não tem lista reservada, e
    a quantidade da ampla concorrência **é** a vaga imediata dele. O campo já existe, e é um só.

    A linha continua nascendo aqui — identidade e quantidade em campo oculto —, porque é ela que a
    gravação preserva e que a Retificação alcança depois de publicada. O que não nasce é o segundo
    campo para o mesmo número, que é o que produzia o achado. As reservadas continuam nascendo com
    as Modalidades, uma a uma, porque é delas que vêm o rótulo e a identidade que a linha aponta.
    """
    identidade_nova = str(uuid4())
    # O Edital vem na query desde a `043`, para que o cartão recém-acrescentado também ofereça
    # *Duplicar* — sem ele, o diálogo não teria para onde pedir a cópia. **A autorização é a da
    # tela que o contém** (`_edital_do_fragmento`), e sem o parâmetro o cartão nasce como sempre
    # nasceu: sem o diálogo. É o que acontece na restauração do rascunho local, que pede o
    # fragmento sem ele.
    edital, ator = _edital_do_fragmento(request, com_ator=True)
    # **A forma de convocação que todos os Perfis declaram iguais** (051, FR-926): o Edital a
    # declara uma vez, e o Perfil novo não precisa que ela seja declarada de novo. Divergindo, nada:
    # escolher uma das formas seria decidir pelo operador. A reversão não vem junto — o Perfil
    # novo não tem lista reservada, e ela só existe onde há uma.
    # A forma de atender e o Evento dela, pela mesma regra (217).
    gravados = (
        forms.perfis_do_edital(edital) if edital is not None and edital.perfis.exists() else []
    )
    comuns = {
        campo: regra_da_aplicacao.valor_comum(gravados, campo) if gravados else ""
        for campo in ("callForm", "callAttendance", "callAttendanceEventId")
    }
    return render(
        request,
        "interface/_perfil.html",
        {
            "perfil": {
                "id": identidade_nova,
                "reserveType": "NONE",
                **comuns,
                "quadro": forms.quadro_do_formulario({"id": identidade_nova}),
                "tem_lista_reservada": False,
            },
            "indice": _indice_de_linha(request),
            "reservas": forms.RESERVA,
            "eventos_do_atendimento": forms.eventos_do_atendimento(edital),
            "edital": edital,
            "editavel": edital is not None and pode_compor(edital, ator),
        },
    )


logger = logging.getLogger("processo_seletivo.interface")

# `perfil-<índice>-code`, e só ele: o Código de cada Perfil que a tela tem à frente. O índice é
# qualquer coisa sem hífen — nasce no servidor como número, mas a restauração o informa.
CAMPO_DE_CODIGO = re.compile(r"perfil-[^-]+-code")


@require_http_methods(["GET"])
def fragmento_perfil_duplicado(request, indice):
    """Um Perfil novo a partir do Perfil `indice` da tela (043).

    **Não grava nada** (FR-638). Devolve um cartão, como *Acrescentar Perfil* devolve, e a cópia
    passa a existir no rascunho quando a etapa for gravada — pelo único caminho de gravação que a
    etapa tem (D-001).

    **Lê a origem do formulário**, e não do banco (FR-636, D-002): quem duplica acabou de ler o
    cartão, e espera que a cópia seja aquele cartão. A exceção são os marcos, que a etapa Perfis não
    desenha: vêm do que a origem tem gravado, ou do campo em trânsito quando a origem é ela mesma
    uma cópia ainda não gravada (R-003).

    **GET, como todos os fragmentos da composição** (R-004). E a recusa volta como `200` com
    `HX-Retarget`, e não como `422`: o htmx deste repositório não troca resposta 4xx, e o botão
    ficaria mudo, sem mensagem.

    **A autorização é a de compor** (FR-648, R-006): o escopo pelo `_edital_do_fragmento` — fora
    dele, 404 —, e `pode_compor` por cima, porque este fragmento lê marcos e Documentos gravados, e
    não só as listas que os outros fragmentos oferecem. A origem gravada é buscada **dentro** do
    Edital resolvido: identidade de outro Edital é tratada como origem não gravada.
    """
    # O índice nasce no servidor como número (`_indice_de_linha`), e é refletido num cabeçalho e em
    # `id`s: outro formato não é índice de linha nenhuma, e aceitá-lo deixaria um `%0A` na rota
    # derrubar a resposta com 500 no `HX-Retarget`.
    if not request.GET.get("edital") or not indice.isdigit():
        raise Http404
    edital, ator = _edital_do_fragmento(request, com_ator=True)
    if not pode_compor(edital, ator):
        return HttpResponse(status=403)

    codigo = (request.GET.get("duplicar-codigo") or "").strip()
    localidade = (request.GET.get("duplicar-localidade") or "").strip()

    def recusa(mensagem, *, no_codigo=False):
        resposta = render(
            request,
            "interface/_duplicar_perfil.html",
            {
                "indice": indice,
                "edital": edital,
                "aberto": True,
                "codigo": codigo,
                "localidade": localidade,
                "erro": mensagem,
                "erro_no_codigo": no_codigo,
            },
        )
        resposta["HX-Retarget"] = f"#duplicar-{indice}"
        resposta["HX-Reswap"] = "outerHTML"
        return resposta

    try:
        perfis = forms.ler_perfis(request.GET)
    except (ValueError, KeyError):
        return recusa(
            "Este Perfil tem um campo que precisa ser corrigido antes de ser duplicado — um número "
            "que não é número, por exemplo. Corrija-o e duplique de novo."
        )
    identidade_da_origem = request.GET.get(f"perfil-{indice}-id", "")
    origem = next((item for item in perfis if str(item.get("id")) == identidade_da_origem), None)
    if origem is None:
        return recusa("Não foi possível ler este Perfil. Recarregue a página e duplique de novo.")
    if not codigo:
        return recusa("Informe o Código do novo Perfil.", no_codigo=True)
    na_tela = {
        valor.strip()
        for chave, valores in request.GET.lists()
        if CAMPO_DE_CODIGO.fullmatch(chave)
        for valor in valores
    }
    if codigo in na_tela:
        return recusa(
            f"Já existe um Perfil com o Código {codigo} neste Edital. O Código identifica o "
            "Perfil, e não pode se repetir.",
            no_codigo=True,
        )

    gravada = _origem_gravada(edital, identidade_da_origem)
    if gravada is not None and not origem.get("classificationMilestones"):
        origem = {
            **origem,
            "classificationMilestones": forms.marcos_persistidos(gravada),
        }
    try:
        copia = duplicar_perfil(
            origem,
            codigo=codigo,
            localidade=localidade,
            etapas_do_edital=[str(etapa) for etapa in edital.etapas.values_list("id", flat=True)],
            codigo_gravado=gravada.code if gravada else None,
            nome_gravado=gravada.name if gravada else None,
        )
    except ReferenciaNaoMapeada as exc:
        # Defeito determinável, e não dado de quem compõe: o detalhe vai para o log, com a
        # correlação, e a tela diz só que não deu (princípio V).
        logger.warning(
            "duplicar_perfil recusou referência não mapeada",
            extra={"correlation_id": request.correlation_id, "detalhe": str(exc)},
        )
        return recusa(
            "Não foi possível duplicar este Perfil: ele cita algo que não pertence a ele nem ao "
            "Edital. Grave a etapa e revise o Perfil antes de duplicar."
        )

    (cartao,) = _reexibir_perfis([copia])
    # O diálogo da origem volta **fechado e vazio**, fora de banda: sem isso, ficava aberto com a
    # recusa anterior e o Código da cópia ainda digitados, e quem duplicasse de novo a partir dele
    # partiria de um "Já existe" que já não é verdade.
    dialogo = render_to_string(
        "interface/_duplicar_perfil.html",
        {"indice": indice, "edital": edital, "oob": True},
        request=request,
    )
    cartao_da_copia = render_to_string(
        "interface/_perfil.html",
        {
            "perfil": cartao,
            "indice": _indice_de_linha(request),
            "reservas": forms.RESERVA,
            "edital": edital,
            "eventos_do_atendimento": forms.eventos_do_atendimento(edital),
            "editavel": True,
            "duplicado": {
                "origem": origem.get("code") or "",
                "marcos": len(copia.get("classificationMilestones") or []),
                "documentos": _documentos_restritos_a(edital, gravada),
            },
        },
        request=request,
    )
    return HttpResponse(cartao_da_copia + dialogo)


def _origem_gravada(edital, identificador):
    """O Perfil de origem **deste** Edital, ou `None` — nunca o de outro (FR-648)."""
    try:
        UUID(str(identificador))
    except ValueError:
        return None
    return edital.perfis.prefetch_related("marcos__criterios").filter(pk=identificador).first()


def _documentos_restritos_a(edital, gravada):
    """Quantos Documentos Exigidos gravados recortam a origem, pelo Perfil ou por Modalidade dela.

    Esses não são replicados (FR-645): uma ação da etapa Perfis não produz registro na de
    Documentos. Origem não gravada não tem documento que a recorte — zero, e o aviso não aparece.
    """
    if gravada is None:
        return 0
    return (
        edital.documentos_exigidos.filter(
            Q(perfil_id=gravada.id) | Q(modalidade__perfil_id=gravada.id)
        )
        .distinct()
        .count()
    )


@require_http_methods(["GET"])
def fragmento_evento(request):
    return render(
        request,
        "interface/_evento.html",
        {"evento": {"id": str(uuid4())}, "indice": _indice_de_linha(request)},
    )


@require_http_methods(["GET"])
def fragmento_grupo(request):
    """Um grupo de prioridade novo, já com a identidade que a inscrição vai guardar (204)."""
    return render(
        request,
        "interface/_grupo.html",
        {"grupo": {"id": str(uuid4())}, "n": _indice_de_linha(request)},
    )


@require_http_methods(["GET"])
def fragmento_documento(request, edital_id):
    """A linha nova de Documento Exigido.

    Escopada ao Edital, como a da Etapa: os dois `select` de aplicabilidade precisam dos Perfis e
    das modalidades **daquele** Edital para oferecer a escolha. Sem escopo, a linha nasceria com
    duas listas vazias e a restrição só poderia ser declarada recarregando a página.
    """
    ator = identidade.ator_da_sessao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id) if ator else None
    if edital is None:
        raise Http404
    return render(
        request,
        "interface/_documento.html",
        {
            "documento": {"id": str(uuid4()), "required": True},
            "indice": _indice_de_linha(request),
            "alcance": forms.alcance_da_aplicabilidade(edital),
            "transversais": forms.modalidades_em_todos_os_perfis(edital),
            "anexos_do_edital": forms.anexos_do_edital(edital),
            # Os documentos já gravados, que o seletor do aproveitamento oferece (115): sem eles, a
            # linha nova só oferecia "não aproveita" até a etapa ser gravada e recarregada.
            "documentos": forms.documentos_do_edital(edital),
        },
    )


@require_http_methods(["GET"])
def fragmento_fato(request, indice):
    """A linha nova nasce com identidade: é por ela que o valor congelado dirá de qual fato é."""
    return render(
        request,
        "interface/_fato.html",
        {
            "fato": {"id": str(uuid4())},
            "indice": indice,
            "sub": _indice_de_linha(request),
        },
    )


def _edital_do_fragmento(request, *, com_ator=False):
    """O Edital que o fragmento htmx está compondo, ou `None`.

    O fragmento não recebe o Edital na rota — ele é um pedaço de uma tela que já o tem. O
    identificador viaja na query, como o índice da linha já viaja.

    **E a autorização é a mesma da tela que o contém** (princípio III: negar por padrão, e
    verificar escopo em toda operação). O identificador vem da query, e query é entrada de quem
    chama: sem esta guarda, quem conhecesse o UUID de um Edital de outra unidade lia por aqui as
    Etapas classificatórias, os fatos declarados e — desde a `030`, que passou a derivar a
    identidade do marco — o código e a denominação dos Perfis dele. Nenhuma dessas leituras passava
    por `ator_da_sessao` nem por `obter_edital`.

    **Fora do escopo é 404, e não 403**, como na tela: a existência do Edital de outra unidade não
    é informação que este ator tenha direito de obter.

    **Sem o parâmetro continua sendo `None`**, e não recusa: é o fragmento pedido de uma tela que
    ainda não tem Edital, e os chamadores desenham listas vazias. Distinguir os dois casos é o
    ponto — ausência de parâmetro é estado legítimo; parâmetro que aponta para fora do escopo é
    tentativa de leitura alheia.
    """
    identificador = request.GET.get("edital")
    if not identificador:
        return (None, None) if com_ator else None
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        raise Http404
    edital = obter_edital(actor=ator, edital_id=identificador)
    if edital is None:
        raise Http404
    # O identificador vem da query, e a porta das rotas só lê o do caminho (112, FR-3511).
    exigir_a_leitura(ator, edital.id)
    # `com_ator` devolve também quem pediu, para que o chamador que precisa dele — os fragmentos da
    # duplicação (043) — não o resolva uma segunda vez.
    return (edital, ator) if com_ator else edital


def _etapas_e_fatos_do_edital(edital):
    """As Etapas classificatórias e os fatos declarados que o marco pode apontar.

    Só as **classificatórias**: uma Etapa que o Edital não publicou como classificatória não pode
    integrar marco, e oferecê-la na tela seria convidar a uma recusa que só apareceria na
    publicação (FR-010).
    """
    etapas = [
        {
            "id": str(etapa.id),
            "rotulo": f"{etapa.name}",
            # **Se a Etapa declara peso** (037, `FR-551`). É campo a mais no que já era montado, e
            # não consulta nova nem controle novo — é o que mantém a `FR-551a` satisfeita num
            # cartão que a auditoria já acusa de ter 28 controles.
            #
            # Aqui, e não em cada chamador: esta lista é consumida em **quatro** pontos do
            # arquivo, e acrescentar o campo em três deixaria o cartão mudo numa das rotas —
            # justamente o fragmento recomposto, que é o que dá o "no momento em que enumera".
            "tem_peso": etapa.weight is not None,
            # **O peso escrito ao lado da caixa**, como o documento o escreve (`_etapa_com_o_peso`):
            # quem escolhe as Etapas de uma soma ponderada decide sobre os fatores, e eles foram
            # declarados três passos antes. É dado do Edital, e não ajuda — a FR-428 da 030 fica
            # como está. A Etapa decisória não pondera: é porta (015, FR-074), e diz-se isso.
            "peso": humano.decimal(etapa.weight),
            "nao_pontua": etapa.forma == Forma.DECISORIA,
        }
        for etapa in edital.etapas.filter(classificatory=True).order_by("order")
    ]
    fatos = [
        {"id": str(fato.id), "rotulo": f"{perfil.code} · {fato.label}", "perfil": str(perfil.id)}
        for perfil in edital.perfis.prefetch_related("fatos").order_by("code")
        for fato in sorted(perfil.fatos.all(), key=lambda item: item.code)
    ]
    return etapas, fatos


def _etapas_governaveis(edital):
    """**Todas** as Etapas do Edital, e não só as classificatórias (014, FR-224).

    A Etapa que o corte alimenta não precisa classificar: no 77/2026 ela é a análise documental,
    eliminatória e decisória, que não entra em ordem nenhuma. Oferecer só as classificatórias aqui
    deixaria de fora justamente a Etapa do Edital que mais motiva esta feature.
    """
    if edital is None:
        return []
    return [
        {"id": str(etapa.id), "rotulo": etapa.name} for etapa in edital.etapas.order_by("order")
    ]


def _marco_novo(edital, indice, *, marcos_na_tela=0):
    """O marco recém-acrescentado, já com o que o sistema sabe responder por ele (030).

    **Identidade primeiro**, pela mesma razão da modalidade: a gravação preserva o `id` recebido, e
    uma linha sem identidade não teria o que preservar.

    **Depois o que era pergunta sem resposta possível.** O arredondamento nasce com o par que o
    projeto pratica (FR-419) e a identidade nasce derivada do Perfil (FR-420) — as duas obrigatórias
    sem padrão e o código inventado para um objeto lido pela primeira vez, que eram três das vinte e
    oito perguntas do Edital mais simples.

    **Só no marco novo.** Nada disto alcança marco já declarado, nem em Retificação (FR-421): esta
    função só é chamada pelo fragmento que cria a linha.

    **E o corte, quando é o único marco do Perfil** (051, FR-927). `marcos_na_tela` conta os cartões
    que o Perfil já tem **na tela**, e não os gravados: o segundo marco acrescentado antes de gravar
    o primeiro é o intermediário, e nasceria com o corte do final se a conta fosse a do banco.
    """
    novo = {"id": str(uuid4()), **marcos.ARREDONDAMENTO_PADRAO}
    if not marcos_na_tela:
        padrao = marcos.CORTE_PADRAO
        novo.update(
            {
                "cutTargetKind": padrao["targetKind"],
                "cutTargetCount": "",
                "cutSurplusCount": padrao["surplusCount"],
                "cutGovernedStage": padrao["governedStage"],
                # O bloco nasce **fechado**: o resumo já diz o que foi declarado (*"o que o quadro
                # de vagas publicar"*), e abri-lo poria cinco controles na chegada do cartão que a
                # `030` mediu para caber em menos de dez (SC-138).
                "corte_padrao": True,
            }
        )
    # **A Etapa, quando só uma pode entrar.** Com uma Etapa classificatória no Edital, "quais
    # entram na ordem" tem resposta dedutível — e a 030 não pergunta o que já se sabe (SC-139). O
    # marco nasce com ela, e o cartão a diz numa frase em vez de oferecê-la como escolha. Só aqui,
    # pela mesma razão do arredondamento: marco já declarado não é alcançado (FR-421).
    if edital is not None:
        classificatorias = list(
            edital.etapas.filter(classificatory=True).values_list("id", flat=True)[:2]
        )
        if len(classificatorias) == 1:
            novo["etapas"] = [str(classificatorias[0])]
    perfil = None if edital is None else edital.perfis.filter(pk=indice).first()
    if perfil is None:
        return novo
    codigo, nome = marcos.identidade_derivada(
        codigo_do_perfil=perfil.code,
        nome_do_perfil=perfil.name,
        codigos_em_uso=perfil.marcos.values_list("code", flat=True),
    )
    return {**novo, "code": codigo, "name": nome}


def fragmento_marco(request, indice):
    """A linha nova nasce com identidade, pela mesma razão da modalidade.

    `indice` é o do Perfil que a contém: os campos são `marco-<perfil>-<n>-…`.
    """
    edital = _edital_do_fragmento(request)
    etapas, fatos = _etapas_e_fatos_do_edital(edital) if edital else ([], [])
    sub = _indice_de_linha(request)
    return render(
        request,
        "interface/_marco_acrescentado.html",
        {
            "marco": _marco_novo(
                edital, indice, marcos_na_tela=len(forms._indices(request.GET, f"marco-{indice}"))
            ),
            "indice": indice,
            "sub": sub,
            # Quantos Perfis o Edital tem: o botão de aplicar aos demais só existe com destino
            # (051, UX-110).
            "quantos_perfis": edital.perfis.count() if edital else 0,
            "eventos_do_sorteio": (oferecidos := eventos_do_sorteio(edital)),
            "base_do_sorteio": _base_do_fragmento(edital, oferecidos),
            # **O cartão precisa saber se o Edital declara método comum** (030, FR-429): sem isto
            # o fragmento diria "ainda não declarado" sobre um marco que referencia o comum, e a
            # tela inteira — que sabe — passaria a contradizer o pedaço dela que o htmx troca.
            "tem_metodo_comum": bool(edital.metodo_de_sorteio_comum) if edital else False,
            # O bloco de ajuda da etapa vem junto, fora de banda: até este marco nascer não havia a
            # que ele se referir, e quem acrescentou o marco não deveria recarregar a página para
            # descobrir que a ajuda existe (030, FR-426).
            "ancora_do_marco": f"marco-{indice}-{sub}",
            # Sem as listas, a linha nova nasceria com os selects vazios — e quem acrescentasse um
            # marco não teria o que escolher, que é o defeito que este passo existe para evitar.
            "etapas_classificatorias": etapas,
            "etapas_governaveis": _etapas_governaveis(edital),
            "fatos_declarados": fatos,
            # O marco não é folha: dele nasce o botão que pede o fragmento de critério, e esse
            # pedido carrega o Edital na query. Sem `edital` aqui, o `hx-get` do botão sairia com o
            # parâmetro vazio e o critério acrescentado a partir de um marco recém-criado nasceria
            # sem alvo — o mesmo defeito que as listas acima evitam, um nível abaixo.
            "edital": edital,
        },
    )


@require_http_methods(["GET"])
def fragmento_marco_recomposto(request, indice, sub):
    """O cartão do marco reconstruído a partir do que está digitado agora (030, FR-413 a FR-418).

    **Existe porque a resposta de entrada governa quais campos o cartão tem.** Escolher "por
    sorteio" precisa trazer o método à tela; escolher "pela pontuação" precisa tirá-lo, e a segunda
    Etapa precisa fazer a combinação voltar a ser perguntada. Sem a ida ao servidor, isso seria
    JavaScript — que a CSP desta interface não admite — ou ocultação por CSS, que mantém o
    `required` ativo e reproduz a submissão que o navegador recusa sem mostrar o que falta.

    Lê o marco do **formulário**, e não do banco, pela mesma razão de `fragmento_quadro`: o que a
    pessoa está decidindo é sobre o que ela acabou de digitar, e recompor sobre o gravado apagaria
    tudo desde a última gravação.

    **Conteúdo incompleto não troca nada.** Quem está no meio de preencher pode não ter ainda o que
    a leitura exige; responder 204 faz o htmx deixar a tela como está, que é melhor do que devolver
    um cartão montado sobre metade do marco.
    """
    edital = _edital_do_fragmento(request)
    etapas, fatos = _etapas_e_fatos_do_edital(edital) if edital else ([], [])
    try:
        marco = forms.marco_do_formulario(request.GET, indice, sub)
    except (ValueError, KeyError):
        return HttpResponse(status=204)
    if marco is None:
        return HttpResponse(status=204)
    exibido = _reexibir_marco(marco)
    if marcos.declara_sorteio(marco):
        # Sob sorteio a gravação não leva arredondamento (067, D-008), e o marco lido do formulário
        # vem com `{}`. Mas o cartão leva oculto o que veio oculto: é o que a troca para pontuação,
        # no próximo recompor, devolve à tela — o arredondamento que o marco tinha, e não o padrão.
        base = f"marco-{indice}-{sub}"
        exibido.update(
            scale=request.GET.get(f"{base}-scale", ""), mode=request.GET.get(f"{base}-mode", "")
        )
    return render(
        request,
        "interface/_marco.html",
        {
            "marco": exibido,
            "indice": indice,
            "sub": sub,
            "quantos_perfis": edital.perfis.count() if edital else 0,
            "eventos_do_sorteio": (oferecidos := eventos_do_sorteio(edital)),
            "base_do_sorteio": _base_do_fragmento(edital, oferecidos),
            # Como no fragmento que cria a linha, e pela mesma razão: o pedaço trocado não pode
            # saber menos do que a tela que o contém (030, FR-429).
            "tem_metodo_comum": bool(edital.metodo_de_sorteio_comum) if edital else False,
            "etapas_classificatorias": etapas,
            "etapas_governaveis": _etapas_governaveis(edital),
            "fatos_declarados": fatos,
            "edital": edital,
        },
    )


@require_http_methods(["GET"])
def fragmento_previa_da_classificacao(request, indice, sub):
    """A prévia da classificação do marco `sub` do Perfil `indice` (094).

    **Só leitura e cálculo** (FR-2234): o marco vem do formulário — o que está digitado agora, pelo
    mesmo leitor da gravação —, as Etapas, os fatos e o quadro vêm do rascunho gravado, e os
    candidatos são fictícios. Nenhuma escrita, nenhum ato, nenhum evento de trilha: a prévia existe
    só nesta resposta.

    **A autorização é a dos demais fragmentos da composição** (FR-2235): `_edital_do_fragmento`
    recusa o Edital fora do escopo com 404, como a tela. Sem Edital na query, ou com um Perfil que
    o rascunho ainda não tem, não há o que simular, e o painel diz isso — é estado da tela, e não
    recurso inexistente.
    """
    from processo_seletivo.classificacao.application.corte import linha_do_quadro
    from processo_seletivo.classificacao.domain.universo import por_identidade
    from processo_seletivo.interface import previa_da_classificacao as previa
    from processo_seletivo.ocupacao.domain import reversao

    edital = _edital_do_fragmento(request)
    if edital is None:
        return HttpResponse(status=204)
    # O snapshot é o conteúdo do rascunho na forma publicada — a mesma que a etapa monta para as
    # pendências, e a mesma que o caminho oficial lê da versão publicada. Lidas dele, Etapas e
    # pesos chegam à prévia com a grafia que o motor recebe de verdade.
    snapshot = edital_snapshot(edital)
    perfil = por_identidade(snapshot.get("profiles"), indice)
    try:
        marcos = [
            {**marco, "sub": chave}
            for chave, marco in forms.marcos_do_formulario(request.GET, indice)
        ]
    except (ValueError, KeyError):
        marcos = []
    if perfil is None or not any(marco["sub"] == str(sub) for marco in marcos):
        return render(
            request,
            "interface/_previa_da_classificacao.html",
            {"previa_url": request.path, "indice": indice, "sem_marco": True},
        )
    linha = linha_do_quadro(snapshot, perfil_id=perfil["id"], lista_id=None)
    # Os recortes são os da derivação única que a classificação e a ocupação usam (095, FR-2301),
    # e a linha de cada um é a que o corte e a apuração leriam. A espécie de reversão é a do
    # Perfil gravado no passo Perfis: não é campo deste cartão (FR-2326).
    recortes = []
    for lista_id, rotulo in recortes_do_perfil(snapshot, perfil_id=perfil["id"]):
        do_recorte = linha_do_quadro(snapshot, perfil_id=perfil["id"], lista_id=lista_id)
        recortes.append(
            {
                "lista_id": lista_id,
                "rotulo": rotulo,
                "vagas": (do_recorte or {}).get("immediateVacancies"),
            }
        )
    # **A forma do marco digitado decide qual prévia responde** (098, R-007). A rota é uma só: a
    # autorização, a leitura do rascunho e a derivação dos recortes acima valem para as duas, e o
    # botão do cartão não precisa escolher URL pela forma — é decisão que o servidor toma melhor.
    marco = next(m for m in marcos if m["sub"] == str(sub))
    if marco.get("orderProduction") == "POR_SORTEIO":
        from processo_seletivo.interface import previa_do_sorteio

        contexto = previa_do_sorteio.contexto(
            perfil=perfil,
            marco=marco,
            sub=str(sub),
            snapshot=snapshot,
            edital=edital,
            indice=indice,
            recortes=recortes,
            especie=reversao.declarada(perfil),
            dados=request.GET,
        )
        return render(request, "interface/_previa_do_sorteio.html", contexto)
    contexto = previa.contexto(
        perfil=perfil,
        marcos=marcos,
        sub=str(sub),
        etapas=snapshot.get("stages") or [],
        fatos=perfil.get("declaredFacts") or [],
        vagas=(linha or {}).get("immediateVacancies"),
        dados=request.GET,
        edital=edital,
        indice=indice,
        recortes=recortes,
        especie=reversao.declarada(perfil),
        grupos=grupos_de_prioridade.do_edital(snapshot),
    )
    return render(request, "interface/_previa_da_classificacao.html", contexto)


@require_http_methods(["GET"])
def fragmento_previa_da_classificacao_fechar(request):
    """O painel vazio, e o anúncio de que fechou. O foco volta ao botão pelo script estático."""
    return HttpResponse(
        '<p id="anuncio-da-previa" class="oculto" role="status" aria-live="polite" '
        'hx-swap-oob="true">Prévia fechada.</p>'
    )


def fragmento_criterio(request, indice, sub):
    """Um nível mais fundo: o critério pertence ao marco, e não ao Perfil.

    Renumerar critérios por Perfil faria dois marcos irmãos disputarem a mesma linha do formulário,
    que é o mesmo defeito que a composição de prefixo da modalidade já evita um nível acima.
    """
    edital = _edital_do_fragmento(request)
    etapas, fatos = _etapas_e_fatos_do_edital(edital) if edital else ([], [])
    return render(
        request,
        "interface/_criterio.html",
        {
            "criterio": {"id": str(uuid4())},
            "indice": indice,
            "sub": sub,
            "n": _indice_de_linha(request),
            "etapas_classificatorias": etapas,
            "fatos_declarados": fatos,
        },
    )


@require_http_methods(["GET"])
def fragmento_quadro(request, indice):
    """O quadro reconstruído a partir do que está digitado agora (027, FR-317, FR-321).

    **Existe porque a escolha da ampla concorrência muda o quadro, e mudava só na gravação.**
    Apontar uma Modalidade como a da ampla tira-a das listas reservadas: a caixa dela deixa de
    existir, e o Perfil que fica sem lista reservada nenhuma deixa de ter bloco. Enquanto isso só
    era recalculado ao salvar, a tela mentia entre uma gravação e outra — a caixa continuava lá, e
    quem digitasse nela levava recusa na submissão.

    Lê o Perfil do **formulário**, e não do banco: a Modalidade recém-acrescentada e o total
    recém-digitado ainda não foram gravados, e é sobre eles que a pessoa está decidindo.

    **Conteúdo incompleto não troca nada.** Quem está no meio de preencher pode não ter ainda o que
    `ler_perfis` exige; responder 204 faz o htmx deixar a tela como está, que é melhor do que
    devolver um quadro montado sobre metade do Perfil.
    """
    try:
        perfis = forms.ler_perfis(request.GET)
    except (ValueError, KeyError):
        return HttpResponse(status=204)
    identidade = request.GET.get(f"perfil-{indice}-id")
    perfil = next((item for item in perfis if str(item.get("id")) == str(identidade)), None)
    if perfil is None:
        return HttpResponse(status=204)
    return render(
        request,
        "interface/_quadro_do_perfil.html",
        {
            "perfil": {
                **perfil,
                "quadro": forms.quadro_do_formulario(perfil),
                "tem_lista_reservada": bool(listas_reservadas(perfil)),
            },
            "indice": indice,
        },
    )


def _tem_lista_reservada_no_formulario(request, indice):
    """Se este Perfil **já** declara lista reservada, lido do formulário que veio junto (027).

    Lista reservada é Modalidade declarada menos a que o Perfil aponta como a da ampla
    concorrência (FR-317) — a mesma definição do domínio, sobre a outra fonte: aqui o dado não está
    no banco, está sendo digitado agora.
    """
    ampla = request.GET.get(f"perfil-{indice}-generalCompetitionModalityId", "")
    declaradas = {
        valor
        for chave, valor in request.GET.items()
        if chave.startswith(f"modalidade-{indice}-") and chave.endswith("-id") and valor
    }
    return bool(declaradas - {ampla})


def fragmento_modalidade(request, indice):
    """A linha nova nasce com **os dois** identificadores: o da modalidade e o da sua Regra.

    A gravação preserva o `id` recebido, e uma linha sem identidade não teria o que preservar. O da
    Regra nasce mesmo antes de a Regra existir, porque quem digitar o fundamento em seguida vai
    criá-la, e a identidade precisa estar no formulário nesse momento.

    `indice` é o do Perfil que contém a linha: os nomes dos campos são `modalidade-<perfil>-<n>-…`.

    **E a linha do quadro nasce junto, fora de banda.** A UX-021 promete que as linhas do quadro
    são oferecidas a partir das Modalidades declaradas; quem acrescenta uma Modalidade e digita a
    quantidade dela antes de gravar precisa ver a linha aparecer, e não descobrir depois que não
    havia onde escrever o número. O rótulo dela só fica completo na volta do servidor, porque o
    código e a denominação estão sendo digitados agora — e a alternativa seria espelhá-los por
    JavaScript, que a CSP desta interface não admite.
    """
    sub = _indice_de_linha(request)
    modalidade = {"id": str(uuid4()), "ruleId": str(uuid4())}
    return render(
        request,
        "interface/_modalidade_com_linha.html",
        {
            "modalidade": modalidade,
            "indice": indice,
            "sub": sub,
            # **A seção do quadro nasce aqui quando esta é a primeira lista reservada** (027,
            # FR-321). O bloco não está na página enquanto não há repartição a pedir, e mandar a
            # linha sozinha para um destino que não existe a perderia em silêncio — o `hx-swap-oob`
            # não acha alvo e **não erra**.
            "secao_nova": not _tem_lista_reservada_no_formulario(request, indice),
            # A linha geral vem preenchida com o total que está no formulário: é o valor que a
            # gravação materializaria, e vê-lo é o que faz a repartição começar de um lugar
            # verdadeiro em vez de um campo vazio.
            "geral": {
                "id": request.GET.get(f"linha-{indice}-0-id") or str(uuid4()),
                "modalityId": "",
                "rotulo": "Ampla concorrência",
                "geral": True,
                "derivada": False,
                "immediateVacancies": request.GET.get(f"perfil-{indice}-immediateVacancies", ""),
            },
            "linha": {
                "id": str(uuid4()),
                "modalityId": modalidade["id"],
                "rotulo": "Modalidade nova",
                "geral": False,
                "derivada": False,
                "immediateVacancies": "",
            },
        },
    )


@require_http_methods(["GET"])
def fragmento_etapa(request, edital_id):
    """A linha nova nasce com identidade, como as de Perfil e Evento.

    A gravação preserva o `id` recebido; sem gerá-lo aqui, a Etapa criada pela tela nasceria sem
    identidade e não haveria o que preservar. A rota é escopada ao Edital porque o vínculo com
    Evento precisa da lista de Eventos **daquele** Cronograma.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    # O modelo de etapa (199, FR-10100). Vazio é "Em branco", o cartão de hoje; chave que o catálogo
    # não conhece é rota que não existe.
    chave = request.GET.get("modelo", "")
    if chave and modelos_de_etapa_domain.modelo_da_chave(chave) is None:
        raise Http404
    return render(
        request,
        "interface/_etapa.html",
        {
            # `nova`: a caixa "Eliminatória" da forma decisória nasce marcada (051, FR-931). Os
            # períodos em branco da publicação própria (185, D-002): sem eles, o "Sim" da Etapa
            # recém-acrescentada abria um bloco de períodos sem campo nenhum.
            "etapa_linha": _cartoes_das_etapas(
                [modelos_de_etapa_ui.etapa_nova(chave, forms.periodos_vazios())],
                forms.eventos_do_edital(edital),
                [],
            )[0],
            "indice": _indice_de_linha(request),
            "eventos": forms.eventos_do_edital(edital),
            "opcoes_dos_modelos": modelos_de_etapa_ui.opcoes_da_escolha(),
            "documentos_do_barema": forms.documentos_para_o_barema(edital),
            "modalidades_do_alcance": forms.modalidades_para_o_alcance(edital),
            "tem_grupos": edital.grupos_de_prioridade.exists(),
            "edital": edital,
        },
    )


@require_http_methods(["GET"])
def fragmento_criterio_de_avaliacao(request, edital_id, indice):
    """Uma linha nova do barema, dentro do cartão da Etapa `indice` (146, FR-5206).

    Nasce com identidade, como a Etapa: a gravação preserva o `id` recebido, e é por ele que a
    Retificação alcança a linha depois de publicada. Escopada ao Edital porque a escolha do
    documento que comprova o critério lista os Documentos Exigidos **daquele** Edital.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    return render(
        request,
        "interface/_criterio_de_avaliacao.html",
        {
            "criterio": {"id": str(uuid4()), "novo": True, "modo": forms.POR_UNIDADE},
            "indice": indice if str(indice).isdigit() else "0",
            "n": _indice_de_linha(request),
            "documentos_do_barema": forms.documentos_para_o_barema(edital),
            "edital": edital,
        },
    )


def _campos_de(definicoes):
    """Os campos de uma linha nova, já com o valor inicial de cada um.

    O campo de identidade nasce **aqui**, e não em `diferencas`: é o fragmento que cria a linha,
    e é dele que a identidade precisa vir para atravessar conferência e confirmação sem mudar. Sem
    isso, reenviar a confirmação produz um payload diferente sob a mesma chave de idempotência.
    """
    return [
        {
            "chave": chave,
            "rotulo": rotulo,
            "tipo": tipo,
            "valor": str(uuid4()) if tipo == retificacao_ui.OCULTO else "",
        }
        for chave, rotulo, tipo in definicoes
    ]


@require_http_methods(["GET"])
def fragmento_retificacao_perfil(request):
    """Perfil a acrescentar por Retificação (US4). Só a linha; o que ela vira é decidido na
    composição por diferença, ao comparar com o conteúdo vigente."""
    return render(
        request,
        "interface/_retificacao_perfil.html",
        {"indice": _indice_de_linha(request), "campos": _campos_de(retificacao_ui.NOVO_PERFIL)},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_evento(request):
    return render(
        request,
        "interface/_retificacao_evento.html",
        {"indice": _indice_de_linha(request), "campos": _campos_de(retificacao_ui.NOVO_EVENTO)},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_anexo(request):
    return render(
        request,
        "interface/_retificacao_anexo.html",
        {"indice": _indice_de_linha(request), "campos": _campos_de(retificacao_ui.NOVO_ANEXO)},
    )


def _campos_do_fragmento_de_retificacao(request, edital_id, definicoes, opcoes_de):
    """Os campos de uma linha a acrescentar, com as opções lidas do conteúdo **vigente** do Edital.

    `None` quando o Edital não é alcançável — quem chama responde 404, como o fragmento da linha do
    quadro sempre respondeu.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None
    edital = obter_edital(actor=ator, edital_id=edital_id)
    base = _base_da_composicao(edital, None) if edital is not None else None
    if base is None:
        return None
    opcoes = opcoes_de(conteudo_base(base))
    return [
        {**campo, "opcoes": tuple(opcoes.get(campo["chave"], ()))}
        for campo in _campos_de(definicoes)
    ]


@require_http_methods(["GET"])
def fragmento_retificacao_modalidade(request, edital_id):
    """Uma Modalidade a acrescentar a um Perfil publicado (048, FR-777, a `D-G5`).

    Escopado ao Edital: os Perfis que ela pode escolher saem do conteúdo vigente **daquele** Edital,
    como na linha do quadro.
    """
    if identidade.ator_da_sessao(request) is None:
        return identidade.pedir_identificacao(request)
    campos = _campos_do_fragmento_de_retificacao(
        request,
        edital_id,
        retificacao_ui.NOVA_MODALIDADE,
        retificacao_ui.opcoes_da_modalidade_nova,
    )
    if campos is None:
        raise Http404
    return render(
        request,
        "interface/_retificacao_modalidade.html",
        {"indice": _indice_de_linha(request), "campos": campos},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_criterio(request, edital_id):
    """Um critério de desempate a acrescentar por Retificação (048, FR-792).

    Escopado ao Edital, como o da linha do quadro, e pela mesma razão: o marco, a Etapa e o fato que
    ele escolhe saem do conteúdo vigente **daquele** Edital.
    """
    if identidade.ator_da_sessao(request) is None:
        return identidade.pedir_identificacao(request)
    campos = _campos_do_fragmento_de_retificacao(
        request, edital_id, retificacao_ui.NOVO_CRITERIO, retificacao_ui.opcoes_do_criterio_novo
    )
    if campos is None:
        raise Http404
    return render(
        request,
        "interface/_retificacao_criterio.html",
        {"indice": _indice_de_linha(request), "campos": campos},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_criterio_de_avaliacao(request, edital_id):
    """Um critério do barema a acrescentar por Retificação (146, FR-5210).

    Escopado ao Edital, como o critério de desempate: a Etapa e o documento que ele escolhe saem
    do conteúdo vigente **daquele** Edital.
    """
    if identidade.ator_da_sessao(request) is None:
        return identidade.pedir_identificacao(request)
    campos = _campos_do_fragmento_de_retificacao(
        request,
        edital_id,
        retificacao_ui.NOVO_CRITERIO_DE_AVALIACAO,
        retificacao_ui.opcoes_do_criterio_de_avaliacao_novo,
    )
    if campos is None:
        raise Http404
    return render(
        request,
        "interface/_retificacao_criterio_de_avaliacao.html",
        {"indice": _indice_de_linha(request), "campos": campos},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_periodos_do_resultado(request, edital_id):
    """Os períodos da publicação própria de uma Etapa que a Retificação liga (185, FR-8713).

    Escopado ao Edital, como o critério do barema: as Etapas oferecidas saem do conteúdo vigente
    **daquele** Edital — as admitidas e ainda sem Eventos vinculados.
    """
    if identidade.ator_da_sessao(request) is None:
        return identidade.pedir_identificacao(request)
    campos = _campos_do_fragmento_de_retificacao(
        request,
        edital_id,
        retificacao_ui.NOVOS_PERIODOS_DO_RESULTADO,
        retificacao_ui.opcoes_dos_periodos_do_resultado,
    )
    if campos is None:
        raise Http404
    return render(
        request,
        "interface/_retificacao_periodos_do_resultado.html",
        {"indice": _indice_de_linha(request), "campos": campos},
    )


@require_http_methods(["GET"])
def fragmento_retificacao_linha_do_quadro(request, edital_id):
    """Uma linha do quadro a acrescentar por Retificação (025, FR-171).

    A rota é escopada ao Edital porque os dois campos de escolha — o Perfil e a lista de
    concorrência — saem do **conteúdo vigente daquele** Edital, e não de um catálogo global. É o
    mesmo motivo pelo qual o fragmento da Etapa é escopado ao Edital.

    Sem este caminho, nenhum Edital já publicado poderia ganhar quadro: todos foram publicados
    antes de a capacidade existir, e alterar linha existente não alcança quem não tem linha alguma.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    base = _base_da_composicao(edital, None)
    if base is None:
        raise Http404
    opcoes = retificacao_ui.opcoes_da_linha_nova(conteudo_base(base))
    campos = [
        {**campo, "opcoes": tuple(opcoes.get(campo["chave"], ()))}
        for campo in _campos_de(retificacao_ui.NOVA_LINHA_DO_QUADRO)
    ]
    return render(
        request,
        "interface/_retificacao_linha_do_quadro.html",
        {"indice": _indice_de_linha(request), "campos": campos},
    )


# O que `junto=` aceita: um `id` de elemento, e nada que possa virar marcação. O valor é escrito
# num atributo `id` do fragmento devolvido, e o autoescape do template já o protegeria — mas a
# recusa aqui é o que garante que só saia daqui um seletor plausível, e não texto qualquer.
ALVO_DE_REMOCAO = re.compile(r"^[A-Za-z][A-Za-z0-9-]{0,80}$")


@require_http_methods(["GET"])
def fragmento_remover(request):
    """A linha removida é substituída por nada; o conteúdo digitado some junto.

    `junto=` pede que **outro** elemento saia no mesmo ato, pelo `id` dele. Existe porque nem toda
    linha do formulário mora inteira dentro do próprio `fieldset`: a Modalidade de Concorrência tem
    uma linha correspondente na seção do quadro de vagas, e `closest fieldset` não a alcança.
    Deixá-la para trás fazia o salvamento seguinte ser recusado por uma referência a uma Modalidade
    que a pessoa acabara de remover — e que já não aparecia em lugar nenhum da tela (025).

    Sem o parâmetro, o comportamento é o de sempre: devolver o vazio que apaga o alvo do
    `hx-target`.
    """
    alvo = request.GET.get("junto", "")
    if not alvo:
        return HttpResponse("")
    if not ALVO_DE_REMOCAO.match(alvo):
        raise Http404
    return render(request, "interface/_remover_junto.html", {"alvo": alvo})


ETAPAS = [
    ("EM_ELABORACAO", "Em elaboração"),
    ("EM_REVISAO", "Em revisão"),
    ("HOMOLOGADO", "Homologado"),
    ("PUBLICADO", "Publicado"),
    ("ENCERRADO", "Encerrado"),
]


def _trilha(edital):
    """Onde o Edital está no fluxo ordinário. Cancelado sai da trilha, não avança nela."""
    if edital.status == "CANCELADO":
        return [{"chave": c, "rotulo": r, "estado": "fora"} for c, r in ETAPAS]
    atual = [c for c, _ in ETAPAS].index(edital.status)
    return [
        {
            "chave": chave,
            "rotulo": rotulo,
            "estado": "concluida" if i < atual else "atual" if i == atual else "futura",
        }
        for i, (chave, rotulo) in enumerate(ETAPAS)
    ]


# `ESTADOS_COM_PREVIA` mora em `acoes`, junto de quem decide o que a tela oferece.
ESTADOS_COM_PREVIA = acoes.ESTADOS_COM_PREVIA


def _edital_com_previa(request, edital_id):
    """O Edital cuja prévia se pode ver, ou a recusa que explica por quê."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    if edital.status not in ESTADOS_COM_PREVIA:
        raise DomainError(
            "invalid_state",
            "A prévia existe enquanto o Edital está em elaboração, submetido ou homologado. "
            "Depois da publicação, o documento é o publicado.",
            409,
        )
    return edital, None


# De onde a pessoa veio, para onde ela volta. Sem isto, "voltar" da prévia significava o botão do
# navegador — e, quando a prévia era um arquivo baixado, não significava nada.
ORIGEM_DA_PREVIA = {"revisao": "revisao", "conteudo": "conteudo", "etapas": "etapas"}

# O documento é o mesmo nos três estados; o que muda é o que quem lê está prestes a decidir.
ROTULO_DA_PREVIA = {
    Edital.Status.EM_ELABORACAO: "Ver o Edital",
    Edital.Status.EM_REVISAO: "Ver o Edital submetido",
    Edital.Status.HOMOLOGADO: "Ver o Edital homologado",
}


@require_http_methods(["GET"])
def previa(request, edital_id):
    """A prévia como **tela**, com o documento embutido e o caminho de volta visível.

    Entregar o PDF direto fazia o navegador tratá-lo como download: o ciclo de olhar e voltar a
    editar virava baixar, abrir noutro aplicativo e procurar a aba. FR-012 pede que se possa
    retornar e continuar editando, e não havia para onde retornar.

    O artefato continua sendo o mesmo PDF — não há representação paralela do documento.
    """
    edital, desvio = _edital_com_previa(request, edital_id)
    if desvio is not None:
        return desvio
    origem = ORIGEM_DA_PREVIA.get(request.GET.get("origem", ""))
    # **O que o documento não imprime é dito aqui, e não só na Revisão** (achado de 08/10). Na
    # prévia o caractere aparece como `[U+2265]`, e quem lê só o PDF precisa saber o que aquilo
    # significa e onde se corrige. Só esta pendência: as demais são da Revisão, e repeti-las aqui
    # faria da prévia uma segunda Revisão.
    sem_grafia = [
        item
        for item in _pendencias(edital, ator=identidade.ator_da_sessao(request))
        if item["codigo"] == CARACTERE_SEM_GRAFIA
    ]
    return render(
        request,
        "interface/previa.html",
        {
            "edital": edital,
            "sem_grafia": sem_grafia,
            "voltar": reverse("interface:compor-etapa", args=[edital.id, origem])
            if origem
            else reverse("interface:detalhe", args=[edital.id]),
            "rotulo_voltar": "Voltar para a Revisão" if origem == "revisao" else "Voltar",
        },
    )


@require_http_methods(["GET"])
def previa_documento(request, edital_id):
    """Os bytes da prévia, para a tela embutir e para quem quiser abrir o arquivo.

    Não é command: não altera estado, não gera ato e não tem chave de idempotência. É leitura que
    compõe um documento a partir do snapshot atual — que nos três estados admitidos **é** o
    conteúdo que será publicado, porque depois da submissão o rascunho não é editável e a
    publicação já recusa divergência entre rascunho e revisão homologada. Uma segunda origem
    existiria para reproduzir o que a primeira já garante.
    """
    edital, desvio = _edital_com_previa(request, edital_id)
    if desvio is not None:
        return desvio
    # A unidade registrada agora: a prévia não é ato e não congela nada, mas abre com o cabeçalho
    # que o documento publicado vai ter (060, FR-1112).
    unidade = unidades_selectors.exigir_unidade(edital.institution_scope)
    hoje = timezone.now().astimezone(ZONA_INSTITUCIONAL).date()
    documento = render_edital_pdf(
        edital_snapshot(edital),
        "",
        modo=MODO_PREVIA,
        unidade=unidade_para_o_compositor(unidade),
        # O espaço do fecho, medido pelas autoridades que podem responder pelo ato (096, D-012):
        # sem ele, a última seção saltava só no publicado, e a prévia mostrava uma página a menos.
        fechos_previstos=fechos_previstos(unidade, hoje),
    )
    resposta = HttpResponse(documento, content_type="application/pdf")
    nome = f"previa-edital-{edital.number}-{edital.year}.pdf".replace("/", "-")
    resposta["Content-Disposition"] = f'inline; filename="{nome}"'
    return resposta


def _documentos_publicados(edital):
    """O documento de cada Publicação, na ordem, identificado pelo ato que o produziu (FR-002).

    **Nenhum é apresentado como vigente, e a omissão é a parte que importa.** A vigência pertence à
    Versão Consolidada (`publicacoes/application/selectors.py:26`), que não tem documento próprio; e
    uma Retificação pode ser publicada com vigência futura, de modo que a Publicação mais recente
    nem sempre é a que vigora. Rotular a última como vigente seria afirmar sobre o documento uma
    propriedade que ele não tem.
    """
    documentos = []
    for publicacao in edital.publicacoes.select_related("retificacao").order_by(
        "publication_order"
    ):
        retificacao = getattr(publicacao, "retificacao", None)
        documentos.append(
            {
                "ordem": publicacao.publication_order,
                "ato": "Retificação" if retificacao else "Publicação original",
                "retificacao_id": retificacao.id if retificacao else None,
                "publicada_em": publicacao.published_at,
                "url": reverse("public-document", args=[publicacao.id]),
            }
        )
    return documentos


@dataclass
class LeituraDoEdital:
    """O que a página do Edital lê do Edital para a pessoa, uma vez só (138, FR-4861, R-001).

    **Uma leitura, duas composições.** O Centro de Controle (136) e o detalhe liam as mesmas
    funções, na mesma ordem (FR-4705), cada um na sua view; com o Centro na rota do Edital, a rota
    precisa do andamento para escolher qual desenhar, e lê-lo de novo para desenhar divergiria na
    próxima mudança — a lição da `103` e da `104`. A porta fica fora daqui, em cada view, para que o
    inventário da `033` continue lendo o 404 na função que o responde.
    """

    ator: object
    edital: object
    participantes: dict
    pendencias: list
    segregacao: bool
    conjunto: list
    em_curso: list
    andamento: object
    marcos: list
    documentos: list
    pode_ver_avisos: bool
    pode_conversar_com_o_assistente: bool
    assistente_na_pagina_publica: object
    conducao_do_imutavel: str
    conferencia_do_ato: list
    # Os comunicados do Edital no cartão "Documentos publicados" (192, FR-9466), ou `None`.
    comunicados_no_centro: object = None
    # A suspensão das inscrições: o retorno do ato e o histórico (194, FR-9658), ou `None`.
    suspensao_no_centro: object = None


def _assistente_na_pagina_publica(edital, ator):
    if habilitacao_do_assistente.em_producao():
        return None
    return {
        "ato": habilitacao_do_assistente.estado_do_edital(edital.id),
        # O link para o que os visitantes perguntaram, só a quem a página abre (258, FR-16212).
        "ve_as_duvidas": duvidas_dos_visitantes.pode_ver(ator, edital),
    }


def _leitura_do_edital(request, ator, edital):
    participantes = participantes_do_edital(edital)
    pendencias = _pendencias(edital)
    segregacao = impede_por_segregacao(participantes, ator)
    # Um conjunto só (FR-023): a lista e a mensagem de ausência saem daqui, e a previsão de recusa
    # é a mesma que `praticar_ato` usa. Nada de `pode_compor`, `pode_visualizar` e `pode_auditar`
    # como bandeiras soltas — eram elas que o `{% empty %}` não enxergava.
    conjunto = acoes.do_edital(edital, ator, pendencias=pendencias, segregacao=segregacao)
    em_curso = atos_retificacao.em_curso(edital, ator)
    # **O andamento da seleção, depois da publicação** (127, FR-4050, FR-4080). `None` antes dela:
    # o cartão continua o de hoje, com a trilha e o bastão, que orientam bem até ali.
    andamento_do_edital = andamento.do_edital(edital, ator, em_curso=em_curso)
    marcos_classificatorios = _marcos_publicados(edital, ator)
    if andamento_do_edital is not None:
        # **O nível 2 leva os destinos do cartão que substitui** (127, FR-4108): os mesmos que
        # `_marcos_publicados` decide por destino (033), agora no Perfil de cada marco.
        for perfil in andamento_do_edital.perfis:
            perfil.destinos = [
                item
                for item in marcos_classificatorios
                if str(item["perfil"].get("id")) == str(perfil.perfil.get("id"))
            ]
    return LeituraDoEdital(
        ator=ator,
        edital=edital,
        participantes=participantes,
        pendencias=pendencias,
        segregacao=segregacao,
        conjunto=conjunto,
        em_curso=em_curso,
        andamento=andamento_do_edital,
        marcos=marcos_classificatorios,
        documentos=_documentos_publicados(edital),
        # O caminho para os avisos aos candidatos (066), condicionado a quem os lê: oferecer um
        # destino que a autorização recusa é o `N-03` da 038.
        pode_ver_avisos=_pode_ver_avisos(ator, edital),
        # O piloto do assistente (071), só para quem participa dele, e só com o piloto ligado:
        # a mesma regra que a tela aplica, para que a entrada não leve a uma recusa.
        pode_conversar_com_o_assistente=habilitacao_do_assistente.piloto_atende()
        and ator.can(PERMISSAO_DO_PILOTO),
        # A página pública deste Edital aberta ao assistente, ou não (170, FR-7522): o que a página
        # pública, aberta a todos, já mostra. `None` em produção, onde ela não abre (FR-7519).
        assistente_na_pagina_publica=_assistente_na_pagina_publica(edital, ator),
        # **O aviso de conteúdo imutável cala quando a ação está oferecida** (037, `FR-541b`):
        # dizer "peça a alguém" ao lado do botão que a pessoa pode clicar ensina a desconfiar
        # da tela. A pergunta é a **mesma** que decidiu se `Retificar` entrou em `conjunto`, e
        # é derivada uma vez (`FR-541a`) — duas respostas divergiriam na primeira mudança.
        #
        # A decisão fica aqui, e não no template, pela razão de sempre: deixá-la lá obrigaria
        # a tela a conhecer metade da derivação. E é **prosa no aviso**, nunca uma ação
        # desabilitada com motivo (`FR-541c`) — a lista não oferece destino que o ator não
        # abre, e desfazer isso desfaria a regra da `007` e da `033`.
        conducao_do_imutavel=(
            "" if acoes.pode_retificar(edital, ator) else CONDUCAO_DA_RETIFICACAO
        ),
        # O retorno do ato que acabou de acontecer (116, FR-3646), nas duas composições: o ato
        # que chega a um Edital publicado chega ao Centro (138, FR-4865).
        conferencia_do_ato=_conferencia_do_ato(
            edital, OPERACAO_DO_ATO_COM_CONFERENCIA.get(request.GET.get("ato", ""))
        ),
        # Os comunicados do Edital (192, FR-9466, T-023): duas consultas, constantes no número
        # deles. `None` com a chave desligada, e antes da publicação: o cartão é o de hoje.
        comunicados_no_centro=_comunicados_no_centro(request, ator, edital),
        # A suspensão das inscrições (194, FR-9658): uma consulta, e só no Edital publicado.
        suspensao_no_centro=_suspensao_no_centro(request, ator, edital),
    )


def _suspensao_no_centro(request, ator, edital):
    from processo_seletivo.interface.suspensao import bloco_do_centro

    return bloco_do_centro(request, ator, edital)


def _comunicados_no_centro(request, ator, edital):
    from processo_seletivo.interface.comunicados import bloco_do_centro

    return bloco_do_centro(request, ator, edital)


def _so_a_existencia(request, ator, edital):
    """A porta já leu o alcance nesta requisição; sem ela — teste, shell —, a regra responde."""
    alcance = getattr(request, "alcance_do_edital", None)
    if alcance is None:
        alcance = leitura_do_nao_publicado.alcance_do_edital(ator, edital.id)
    return alcance is not leitura_do_nao_publicado.Alcance.CONTEUDO


def _desenhar_sem_o_conteudo(request, ator, edital):
    """O Edital não publicado para a comissão e o auditor: que existe, e em que passo (FR-3509).

    Nada do conteúdo é lido aqui — nem pendências, nem quem atuou, nem a prévia.
    """
    return render(
        request,
        "interface/edital_sem_leitura.html",
        {
            "edital": edital,
            "trilha": _trilha(edital),
            "acoes": acoes.do_edital(edital, ator),
            "gere_a_comissao": pode_gerir_comissao(ator, edital.processo) is not None,
        },
    )


@require_http_methods(["GET"])
def detalhe(request, edital_id):
    """A página do Edital: o Centro de Controle, quando há andamento; o detalhe, quando não (138).

    **A rota escolhe a composição, e não redireciona** (FR-4860, D-002). Antes da publicação, no
    cancelado, ou com a derivação indisponível, o detalhe desenha bem o Edital, com a trilha e o
    bastão — a mesma regra pela qual o Centro mandava ao detalhe (a segunda decisão da `136`).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    if _so_a_existencia(request, ator, edital):
        return _desenhar_sem_o_conteudo(request, ator, edital)
    # A versão vigente lida uma vez por Edital nesta requisição (160, R-009): a derivação a relia
    # a cada função de outra feature. Só leitura, e só aqui dentro (D-009 da `160`).
    with versao_vigente_da_requisicao():
        leitura = _leitura_do_edital(request, ator, edital)
        if leitura.andamento is not None:
            return centro_do_edital.desenhar(request, leitura)
        return _desenhar_o_detalhe(request, leitura)


@require_http_methods(["GET"])
def pagina_anterior(request, edital_id):
    """O detalhe de antes, por um ciclo (138, FR-4873, D-004). A mesma porta da página do Edital.

    Alcançada por um link só, no fim de "Documentos, consultas e histórico" do Centro (FR-4874). Sai
    quando a spec que a retirar disser — o ciclo é decisão do usuário.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    return _desenhar_o_detalhe(
        request, _leitura_do_edital(request, ator, edital), pagina_anterior=True
    )


def _contato_do_edital(edital):
    """O contato em vigor; antes da publicação, o do rascunho (238, UX-4103)."""
    if edital.publicacoes.exists():
        return contato_vigente(edital.id)
    return regra_do_contato.do_edital_em_elaboracao(edital)


def _desenhar_o_detalhe(request, leitura, *, pagina_anterior=False):
    """Situação do Edital, quem já atuou e o que se pode fazer agora (US3 da 002)."""
    edital, ator = leitura.edital, leitura.ator
    andamento_do_edital = leitura.andamento
    nivel_1 = andamento_do_edital.nivel_1 if andamento_do_edital is not None else None
    conjunto, em_curso = leitura.conjunto, leitura.em_curso
    return render(
        request,
        "interface/detalhe.html",
        {
            "edital": edital,
            # O caminho de navegação da página anterior leva de volta ao Centro (138, FR-4875).
            "pagina_anterior": pagina_anterior,
            # **A trilha sai depois da publicação** (127, D-002, FR-4089): o selo ao lado do título
            # diz a situação, e a trilha sugeria que faltava pouco quando a seleção nem começara.
            "trilha": _trilha(edital) if andamento_do_edital is None else [],
            "andamento": andamento_do_edital,
            "nivel_1": nivel_1,
            # Com providência da pessoa, nenhuma ação vem cheia: a principal é a providência (127,
            # FR-4088). O peso sai daqui para que o template desenhe a principal num lugar só.
            "peso_da_principal": "secundario" if nivel_1 and nivel_1.suas else "",
            "contagem_de_providencias": providencias.contagem(nivel_1) if nivel_1 else "",
            "frase_da_atencao": (
                providencias.frase_da_atencao(andamento_do_edital.atencoes)
                if andamento_do_edital is not None
                else ""
            ),
            "porque_nada": (
                providencias.porque_nada(andamento_do_edital, edital)
                if andamento_do_edital is not None and not nivel_1
                else ""
            ),
            "participantes": leitura.participantes,
            # O contato em vigor, ou o do rascunho antes da publicação (238, UX-4103).
            "contato": _contato_do_edital(edital),
            "documentos": leitura.documentos,
            # As Retificações ainda não publicadas (103, FR-2701). As publicadas estão em
            # `documentos`, e não se repetem aqui (FR-2703): a seção é do trabalho em curso.
            "retificacoes_em_curso": em_curso,
            # "Nenhuma em curso" só a quem as leria: aos demais, a seção não vem (112, FR-3510).
            "le_retificacoes_em_curso": leitura_do_nao_publicado.le_o_conteudo(ator),
            # Se alguma delas espera esta pessoa (104, FR-2819): o cartão "O que fazer agora" a
            # nomeia, e deixa de afirmar que não há ato.
            "retificacao_aguarda_voce": any(item["meu_ato"] for item in em_curso),
            "pendencias": leitura.pendencias,
            "acoes": conjunto,
            # O mesmo conjunto, repartido pelo peso de cada ação (057, D-002). É de `grupo` que
            # a tela desenha a lista **e** a mensagem de ausência — uma variável só, que é o que a
            # FR-023 guarda; `acoes` fica para quem lê o conjunto inteiro, na ordem de origem.
            "grupo": acoes.hierarquia(conjunto),
            "impedido_por_segregacao": leitura.segregacao,
            "pode_ver_avisos": leitura.pode_ver_avisos,
            "pode_conversar_com_o_assistente": leitura.pode_conversar_com_o_assistente,
            "assistente_na_pagina_publica": leitura.assistente_na_pagina_publica,
            "conducao_do_imutavel": leitura.conducao_do_imutavel,
            # Os comunicados do Edital (192, FR-9466): também no detalhe, que desenha o cancelado.
            "comunicados_no_centro": leitura.comunicados_no_centro,
            "suspensao_no_centro": leitura.suspensao_no_centro,
            "proximo_passo": acoes.proximo_passo(edital, ator, segregacao=leitura.segregacao),
            # **Quem vê o "Andamento da seleção" é quem via o cartão "Classificação"** (127, D-004,
            # FR-4100): a mesma lista, que é vazia para quem não alcança destino nenhum.
            "marcos_classificatorios": leitura.marcos,
            "linha_das_inscricoes": (
                andamento.linha_das_inscricoes(andamento_do_edital.inscricoes)
                if andamento_do_edital is not None
                else ""
            ),
            "conferencia_do_ato": leitura.conferencia_do_ato,
        },
    )


# Os atos do Edital em que a conferência do concurso roda (116, FR-3634), pela chave do `?ato=`.
OPERACAO_DO_ATO_COM_CONFERENCIA = {"submeter": "SUBMETER", "publicar": "PUBLICAR"}


def _conferencia_do_ato(agregado, operacao):
    """O que a conferência do concurso disse no ato que acabou de acontecer (116, FR-3646).

    **Lida do registro de auditoria do ato**, e não de sessão nem de consulta nova: a advertência e
    a informação são as do instante em que a Caixa foi consultada, e o registro é o lugar onde elas
    ficaram (FR-3647). Só o que prosseguiu chega aqui — a recusa não gravou registro, e aparece na
    confirmação, como as demais.
    """
    from processo_seletivo.sorteios.domain import conferencia as dominio

    if not operacao:
        return []
    registro = (
        RegistroAuditoria.objects.filter(
            aggregate_type=agregado.__class__.__name__,
            aggregate_id=agregado.pk,
            operation=operacao,
        )
        .order_by("-occurred_at")
        .first()
    )
    entradas = ((registro.detalhe or {}) if registro else {}).get("conferenciaDaReferencia") or []
    classes = {"PROSSEGUIU_COM_ADVERTENCIA": "aviso", "PROSSEGUIU": "nota"}
    itens = []
    for entrada in entradas:
        classe = classes.get(entrada.get("decisao"))
        if classe is None:
            continue
        itens.append({"classe": classe, "texto": dominio.mensagem_do_registro(entrada)})
    return itens


def _destinos_do_marco(edital, marco, *, sorteia, pode_classificar, pode_divulgar, tem_ordem):
    """Para onde este marco leva **aquele** ator, e nada além.

    Um destino entra se, e só se, quem está olhando o alcança — que é o princípio que esta tela já
    declarava. O que muda é o sujeito dele: era aplicado à lista inteira, por uma porta escolhida
    de antemão, e passa a ser aplicado **a cada destino**.

    Os destinos do primeiro grupo pendem da mesma porta que `_edital_para_classificar` guarda; o
    da divulgação pende de `resultado:publicar`, que não decorre de nenhuma das outras. Eram dois
    eixos de autorização e uma pergunta só — e é daí que vinha o `ACH-40`.
    """
    marco_id = str(marco.get("id"))
    destinos = []
    if pode_classificar:
        # **O marco que ordena por sorteio abre a tela do sorteio** (021, D-013): o rótulo diz o
        # que se vai encontrar, e "ordenação" nomearia um recálculo que aquele marco não tem.
        # `sorteia` vem resolvido de quem tem o conteúdo: o marco que usa o método comum do Edital
        # não tem `drawMethod` próprio (030, FR-429).
        if sorteia:
            destinos.append(
                {
                    "rotulo": marco.get("name") or "",
                    "url": reverse("interface:sorteio", args=[edital.id, marco_id]),
                    "principal": True,
                    "nota": "sorteio público",
                }
            )
        else:
            destinos.append(
                {
                    "rotulo": marco.get("name") or "",
                    "url": reverse("interface:ordenacao", args=[edital.id, marco_id]),
                    "principal": True,
                    "nota": "",
                }
            )
        # **O destino do corte não pende mais da regra de corte** (037, FR-538). Ele pendia — a
        # `032` avaliou a condição aqui em vez de no template, e não mudou o que ela decidia —, e
        # o efeito era o inverso do pretendido: quem mais precisa entender por que não há faixa é
        # exatamente quem não declarou a regra, e era dele que o caminho sumia. A tela de destino
        # já explica a ausência, com frase própria escrita para este caso; o que faltava era o
        # link (`FR-539`, e é por isso que esta feature não a reescreve).
        #
        # **O que continua condicionado é o alcance do ator**, e é outra coisa (`FR-540`): é a
        # garantia da `033` de que a tela não oferece destino que quem olha não abre. As duas
        # condições moram a dez linhas uma da outra, e confundi-las produz becos opostos.
        destinos.append(
            {
                # O nome é o do ato: sem Etapa a alimentar, ninguém avança (267, FR-17108).
                "rotulo": "quem avança"
                if conducao_do_marco.avanca(marco)
                else "até quem pode ser convocado",
                "url": reverse("interface:corte", args=[edital.id, marco_id]),
            }
        )
        destinos.append(
            {"rotulo": "vagas", "url": reverse("interface:ocupacao", args=[edital.id, marco_id])}
        )
        # **A convocação não tinha porta** (033, `FR-473`): só se chegava a ela digitando o
        # endereço. A porta é a mesma da ocupação — `_edital_para_classificar` na consulta —, de
        # modo que quem vê um destino abre o outro (`FR-476`). Sem `?lista=` ela abre a ampla, e a
        # navegação entre recortes da própria tela leva aos demais.
        destinos.append(
            {
                "rotulo": "convocação",
                "url": reverse("interface:convocacao", args=[edital.id, marco_id]),
            }
        )
    # **A divulgação, um caminho por marco** (122, FR-3906, D-001). Era um link por ato emitido,
    # todos com o mesmo rótulo e na ordem de emissão — quatro "divulgar o resultado" iguais num
    # marco com três recortes e um ato do recorte excedente. O caminho leva agora ao quadro de
    # recortes da condução, onde cada um aparece pelo nome, com o estado e a prévia (FR-3908).
    #
    # Ele continua dependendo de haver ordem: marco sem ato não tem o que divulgar, e oferecer um
    # caminho que termina em nada é o mesmo defeito que este bloco existe para evitar (FR-476 da
    # `033`). A ordem contada é a dos recortes operacionais, lida do resumo que a tela já faz.
    if pode_divulgar and tem_ordem:
        destinos.append(
            {
                "rotulo": "divulgar o resultado",
                "url": reverse("interface:marco", args=[edital.id, marco_id]) + "#divulgacao",
            }
        )
    return destinos


def _marcos_publicados(edital, ator=None):
    """Os marcos do Edital publicado, com os destinos que **aquele ator** alcança em cada um.

    **A derivação era por porta, e passou a ser por destino.** A lista inteira dependia de
    `_edital_para_classificar` — presidência ou auditoria —, e essa porta é a de *um* dos eixos de
    autorização do produto. Quem detinha `resultado:publicar` sem vínculo de comissão nenhum podia
    divulgar o resultado, a tela de divulgação abria para ele, e esta tela não mostrava caminho
    nenhum até lá: ele só chegava sabendo montar a URL. Era o `ACH-40`, e a segregação de papéis
    que o produto recomenda ficava inexecutável por causa dele.

    O princípio que a versão anterior já declarava continua inteiro, e é o que impede a correção
    de virar o defeito espelhado: *oferecer o que se vai recusar é pior do que não oferecer*.
    Aplicado à lista, ele fazia quem julga recursos ver "Classificação final" e receber erro ao
    clicar; aplicado a cada destino, ele responde pelos dois sentidos — nenhum caminho oferecido
    que se vá recusar, e nenhum caminho alcançável escondido (`FR-473`, `FR-476`).

    Marco sem destino nenhum não entra, e Edital em que nenhum marco rende destino devolve lista
    vazia: a tela não desenha o bloco, e **a ausência do bloco não é recusa** — é ausência.
    """
    try:
        conteudo = effective_version(edital_id=edital.id).content
    except DomainError:
        return []
    perfis_com_marcos = [
        perfil
        for perfil in conteudo.get("profiles") or []
        if perfil.get("classificationMilestones")
    ]
    if not perfis_com_marcos:
        return []

    pode_classificar = ator is None or _pode_ver_a_classificacao(ator, edital)
    pode_divulgar = ator is not None and ator.can("resultado:publicar")

    # **O resumo por marco é presença, e numa leitura só** (049, `UX-090`, `R-6`): quatro consultas
    # para o Edital inteiro, e não uma por recorte. O que envelheceu aparece inteiro na tela do
    # marco, e continua sinalizado na Supervisão.
    resumo = conducao_do_marco.resumo_dos_marcos(edital, conteudo)
    itens = []
    for perfil in perfis_com_marcos:
        for marco in perfil["classificationMilestones"]:
            destinos = _destinos_do_marco(
                edital,
                marco,
                sorteia=marcos.marco_ordena_por_sorteio(
                    conteudo, perfil_id=perfil.get("id"), marco_id=marco.get("id")
                ),
                pode_classificar=pode_classificar,
                pode_divulgar=pode_divulgar,
                tem_ordem=bool((resumo.get(str(marco.get("id"))) or {}).get("ordem")),
            )
            if not destinos:
                continue
            # **A tela do marco é destino de quem classifica ou publica** (049, `FR-830`): a
            # mesma pergunta que decidiu os destinos acima, e não uma porta nova. Entra logo depois
            # do principal, porque é por ela que se conduz o marco inteiro.
            destinos.insert(
                1 if destinos[0].get("principal") else 0,
                {
                    "rotulo": "todas as listas",
                    "url": reverse("interface:marco", args=[edital.id, marco.get("id")]),
                },
            )
            itens.append(
                {
                    "perfil": perfil,
                    "marco": marco,
                    "destinos": destinos,
                    "resumo": resumo.get(str(marco.get("id"))),
                }
            )
    return itens


@require_http_methods(["GET", "POST"])
def praticar_ato(request, edital_id, acao):
    """FR-010: nenhum ato irreversível ocorre sem confirmação que diga o que ele provoca."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    ato = atos.ATOS.get(acao)
    if edital is None or ato is None:
        raise Http404

    participantes = participantes_do_edital(edital)
    segregacao = ato.chave == "publicar" and impede_por_segregacao(participantes, ator)
    # **O impedimento de publicar, anunciado em Homologar** — que é onde ele passa a existir. Ele
    # não impede homologar, e por isso não entra em `recusa_certa`: acumular os dois papéis é
    # permitido, e o que falta é a pessoa saber, antes de praticar, que a publicação ficará com
    # outra (FR-021 da 001).
    homologar_fecha_a_publicacao = ato.chave == "homologar" and homologar_fecharia_a_publicacao(
        participantes, ator
    )
    pendencias = _pendencias(edital) if ato.chave in {"submeter", "publicar"} else []
    # Alcançável por URL direta: sem isto a tela oferece "Confirmar" para um ato que o
    # command recusaria, e a recusa só apareceria depois do clique.
    impedimento = atos.impedimento(edital, ator, ato)
    contexto = {
        "edital": edital,
        "ato": ato,
        "participantes": participantes,
        "impedido_por_segregacao": segregacao,
        "homologar_fecha_a_publicacao": homologar_fecha_a_publicacao,
        "pendencias": pendencias,
        "impedimento": impedimento,
        # As três previsões usam exatamente o que o command aplica — a mesma
        # `validate_for_publication`, a mesma regra de segregação —, então dizer que o ato será
        # recusado e ainda oferecer o botão só adia a recusa para depois do clique.
        "recusa_certa": bool(impedimento)
        or segregacao
        or any(item["severidade"] == "erro" for item in pendencias),
        # A chave nasce aqui: confirmar duas vezes repete o mesmo ato, não pratica dois.
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        "pode_visualizar": edital.status in ESTADOS_COM_PREVIA,
        "rotulo_previa": ROTULO_DA_PREVIA.get(edital.status, "Ver o Edital"),
        # Passagem de bastão dita antes do ato (FR-028): quem submete está entregando a alguém.
        "entrega_para": acoes.entrega_para(ato),
        "escolha_da_autoridade": _escolha_da_autoridade(edital),
    }
    # Sem autoridade vigente na unidade, publicar é recusa certa (060, FR-1127): o comando a
    # recusaria, e oferecer o botão só adiaria a recusa para depois do clique.
    if ato.exige_signatario and not contexto["escolha_da_autoridade"]["opcoes"]:
        contexto["recusa_certa"] = True

    if request.method == "GET":
        _situacoes_do_desfecho(contexto, edital, ator, ato)
        return render(request, "interface/confirmar.html", contexto)

    try:
        _executar(ato, request, ator, edital)
    except DomainError as exc:
        [contexto["erro"]] = frases_legiveis([exc.detail], edital_snapshot(edital))
        # **A lista de agora, e não a da abertura da tela** (113, FR-3543): o que impediu pode ter
        # nascido depois do GET, e a tela que reexibe a recusa precisa mostrá-lo.
        edital.refresh_from_db()
        _situacoes_do_desfecho(contexto, edital, ator, ato)
        return render(request, "interface/confirmar.html", contexto, status=exc.status)
    return redirect(f"{reverse('interface:detalhe', args=[edital.id])}?ato={ato.chave}")


def _situacoes_do_desfecho(contexto, edital, ator, ato):
    """O que encerrar e cancelar dizem antes do ato (113). O impedimento esconde o confirmar.

    **Só a quem pode praticar o ato, e só quando a tela vai ser mostrada.** Quem não tem a
    permissão já lê "Você não pode praticar este ato", e as contagens do Edital não são dele; e o
    POST aceito redireciona — a conferência que vale é a do comando, sob as travas.
    """
    if contexto.get("impedimento"):
        confirmacao = encerramento.Confirmacao()
    else:
        confirmacao = encerramento.da_confirmacao(
            edital, ator, acao=ato.chave, agora=timezone.now()
        )
    contexto["desfecho"] = confirmacao
    # "O que aparece acima como continuando" só quando há o bloco acima (auditoria de 17/12/2026).
    contexto["consequencias"] = [
        consequencia
        for consequencia in ato.consequencias
        if consequencia != atos.O_QUE_CONTINUA or confirmacao.advertencias
    ]
    if contexto.get("impedimento"):
        return
    if confirmacao.impedimentos:
        contexto["recusa_certa"] = True


def _resumo_pendente(ator):
    """O resumo de um artefato que **este ator** enviou e que nenhuma versão publicou ainda.

    É consulta ao banco, e não campo oculto: o formulário tem duas fases, e o arquivo só existe na
    primeira — confiar no navegador para carregar o resumo entre elas seria confiar nele para
    dizer o que os bytes são.

    As duas condições são a fronteira. **Não congelado** impede citar artefato de outro Edital já
    publicado, que passaria a ser publicado sob este; **enviado por este ator** impede citar o
    rascunho de outra pessoa. Nenhuma das duas é conveniência: sem elas, um POST fabricado
    escolheria qualquer artefato do sistema.
    """

    def resolver(identificador):
        return (
            ArtefatoAnexo.objects.filter(
                pk=identificador, congelado_em__isnull=True, enviado_por=ator.subject
            )
            .values_list("document_hash", flat=True)
            .first()
        )

    return resolver


def _anexos_da_etapa(edital):
    """Cada Anexo com a posição, o total e os requisitos que o citam como modelo (020).

    Posição e total existem porque a tela precisa dizer **qual** anexo cada ação alcança — foi a
    ausência disso que fez a auditoria de polish classificar a lista como risco de erro operacional.
    Os requisitos vêm junto pela mesma razão: a tela onde se remove era a única que não dizia que
    havia vínculo, e remover desfaz o vínculo.
    """
    anexos = list(edital.anexos.select_related("artefato").prefetch_related("requisitos"))
    return [
        {
            "anexo": anexo,
            "posicao": posicao,
            "total": len(anexos),
            "modelo_de": [requisito.name for requisito in anexo.requisitos.all()],
        }
        for posicao, anexo in enumerate(anexos, start=1)
    ]


def _descricao_do_artefato(identificador):
    """`autodeclaracao.pdf · 3 KB` — o que a conferência precisa para ser conferência."""
    artefato = ArtefatoAnexo.objects.filter(pk=identificador).first()
    if artefato is None:
        return ""
    return f"{artefato.nome_original} · {tamanho_legivel(artefato.tamanho)}"


def _artefatos_enviados(request, ator):
    """Grava os arquivos que a Retificação envia, e devolve o POST com as identidades no lugar.

    **Os bytes entram antes do ato, e não dentro dele** (020, FR-035). O artefato nasce
    descongelado, como o de elaboração, e só a publicação da Retificação o torna público e
    imutável — o que também significa que uma Retificação abandonada deixa um artefato que
    ninguém alcança e que continua apagável, exatamente como as Alterações dela.

    A gravação acontece na fase de conferência porque é ela que produz o resumo "antes e depois":
    sem o artefato gravado não há resumo a mostrar, e pedir o arquivo de novo na confirmação faria
    a pessoa escolhê-lo duas vezes.
    """
    dados = request.POST.copy()
    for chave, arquivo in request.FILES.items():
        if not chave.startswith("arquivo:") or not arquivo:
            continue
        # Duas formas, uma regra: `arquivo:<referencia>` alimenta o campo `campo:<referencia>` de um
        # Anexo que já existe; `arquivo::<destino>` grava a identidade em `<destino>`, que é como o
        # Anexo **acrescentado** recebe o seu. Quem nomeia o destino é o formulário, e não a view.
        destino = (
            chave.removeprefix("arquivo::")
            if chave.startswith("arquivo::")
            else f"campo:{chave.removeprefix('arquivo:')}"
        )
        aceitar(
            arquivo,
            nome_original=arquivo.name,
            limite_em_bytes=settings.EDITAL_ANEXOS_LIMITE_BYTES,
        )
        arquivo.seek(0)
        conteudo = arquivo.read()
        artefato = ArtefatoAnexo.objects.create(
            bytes=conteudo,
            tamanho=len(conteudo),
            document_hash=hashlib.sha256(conteudo).hexdigest(),
            nome_original=arquivo.name[:255],
            enviado_por=ator.subject,
            enviado_em=timezone.now(),
        )
        dados[destino] = str(artefato.id)
    return dados


def _escolha_da_autoridade(edital):
    """As autoridades que a tela de publicar oferece: as da unidade do Edital, vigentes hoje (060).

    Hoje no fuso institucional, que é o dia que o comando confere (FR-1119). A unidade é dita pela
    sigla registrada (UX-150); só o escopo sem unidade registrada, que não tem nome, aparece pelo
    código — e ali a publicação é recusada de qualquer modo.
    """
    hoje = timezone.now().astimezone(ZONA_INSTITUCIONAL).date()
    unidade = unidades_selectors.unidade(edital.institution_scope)
    return {
        "unidade": unidade.sigla if unidade else edital.institution_scope,
        "opcoes": [
            {"valor": str(autoridade.pk), "rotulo": rotulo_da_autoridade(autoridade)}
            for autoridade in unidades_selectors.autoridades_vigentes(
                edital.institution_scope, hoje
            )
        ],
    }


def _executar(ato, request, ator, edital):
    argumentos = {
        "actor": ator,
        "edital_id": edital.id,
        "expected_revision": edital.revision,
        "idempotency_key": request.POST.get("chave_idempotencia", ""),
        "correlation_id": request.correlation_id,
    }
    if ato.exige_motivo:
        motivo = (request.POST.get("motivo") or "").strip()
        if not motivo:
            raise DomainError("motivo_obrigatorio", f"{ato.rotulo_motivo} é obrigatório.", 422)
        argumentos["reason"] = motivo
    if ato.exige_signatario:
        # Só o identificador da autoridade escolhida. Nome, cargo e ato de nomeação saem do
        # registro, e a conferência contra a unidade e a vigência é do comando (060, FR-1126).
        argumentos["autoridade_id"] = request.POST.get("signatario", "")
        argumentos["reason"] = (request.POST.get("motivo") or "").strip()
    return ato.command(**argumentos)


def _ultima_versao_publicada(edital):
    """A base da composição: a de maior início de vigência, **mesmo que ainda não vigore** (123)."""
    return (
        VersaoConsolidada.objects.filter(edital=edital)
        .order_by("-valid_from", "-materialized_at")
        .first()
    )


def _base_da_composicao(edital, dados):
    """A versão sobre a qual o formulário foi montado, e não a que estiver vigente agora.

    O formulário identifica seus campos por referência de posição — `g2c3` —, que só significa
    alguma coisa contra o conteúdo que a gerou. Resolver o POST contra a versão vigente do
    momento fazia a mesma referência apontar para outra entidade quando uma Publicação
    concorrente entrava no intervalo entre abrir a tela e confirmar: a pessoa editava o Perfil
    que viu e o ato saía sobre outro. Por isso a versão base atravessa o formulário e o POST
    volta a ela; quem publicou no intervalo é tratado pelas precondições da elaboração.
    """
    if dados is None:
        return _ultima_versao_publicada(edital)
    # No POST a versão é obrigatória, e não opcional com queda para a vigente: um formulário
    # antigo que não a envie resolveria as referências contra outro conteúdo, que é o defeito
    # que esta função existe para impedir.
    try:
        declarada = UUID(str(dados.get("base", "")))
    except ValueError:
        return None
    return VersaoConsolidada.objects.filter(edital=edital, pk=declarada).first()


@require_http_methods(["GET", "POST"])
def retificar(request, edital_id):
    """Compõe uma Retificação editando o conteúdo vigente (US4 da 002)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    # **O POST com os arquivos já gravados**, e não o cru. A gravação acontece antes de tudo o que
    # lê o formulário porque a reexibição também precisa dela: sem isso, a conferência devolve a
    # linha nova sem a identidade do artefato, e quem confirma perde o arquivo que acabou de
    # enviar — sem erro, e com a tela dizendo que estava tudo certo (020, FR-035).
    dados = request.POST if request.method == "POST" else None
    base = _base_da_composicao(edital, dados)
    if base is None and dados is not None:
        # A versão declarada sumiu ou não é deste Edital: recompor sobre a vigente sem avisar
        # produziria alterações sobre um conteúdo que a pessoa não viu.
        raise DomainError(
            "base_desconhecida",
            "A versão sobre a qual esta Retificação estava sendo composta não está mais "
            "disponível. Abra a tela novamente para partir da versão vigente.",
            409,
        )
    if base is None or edital.status != Edital.Status.PUBLICADO:
        # O Edital existe e está no escopo de quem pediu; dizer "não encontrado" esconderia
        # a razão real. Retificação incide sobre o que já foi publicado.
        raise DomainError(
            "edital_nao_publicado",
            "Só é possível retificar um Edital publicado. Este ainda não foi.",
            409,
        )

    # **A projeção que o autor compõe** (012, T-015). Quem escreve a Retificação vê o conteúdo na
    # forma vigente, e é dela que sai `expectedPreviousHash` — o hash "do conteúdo que o autor
    # encontrou". Servir a forma antiga aqui e conferir a nova na publicação faria o autor errar um
    # alvo que não lhe foi mostrado. Projetar não é persistir nem publicar: a linha continua como
    # está, e a leitura pública continua literal (T-002).
    projecao = conteudo_base(base)

    def gravar(alteracoes, calculados):
        nova, _ = criar_retificacao_com_gestos(
            gestos=[gesto_na_retificacao.registro(c) for c in calculados],
            actor=ator,
            edital_id=edital.id,
            data={
                "baseSnapshotId": base.id,
                "justification": (request.POST.get("justificativa") or "").strip(),
                "changes": alteracoes,
                **_vigencia(request.POST),
            },
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=request.correlation_id,
        )
        # O sinal do ato, como editar e os atos da cadeia: a tela abria sem dizer que a
        # Retificação existia agora (198, FR-10001, FR-10014).
        return redirect(f"{reverse('interface:retificacao-detalhe', args=[nova.id])}?ato=criar")

    return _compor_retificacao(request, ator, edital, base, projecao, dados, gravar)


def _impeditivos_do_ato(recusa, grupos, legiveis):
    """Cada achado da recusa, com a âncora do cartão em que ele se corrige (123, FR-3941, FR-3942).

    A recusa de uma guarda não traz achados: ela é uma frase só, sem cartão que se possa apontar.
    `legiveis` troca o caminho pelo nome: a frase do domínio é a da API, e aqui quem lê é a pessoa.
    """
    frases = legiveis([achado.message for achado in recusa.achados] or [recusa.detail])
    destinos = [
        retificacao_ui.ancora_do_caminho(grupos, achado.path) for achado in recusa.achados
    ] or [None]
    return [
        {"mensagem": frase, "destino": destino}
        for frase, destino in zip(frases, destinos, strict=True)
    ]


def _compor_retificacao(
    request, ator, edital, base, projecao, dados, gravar, edicao=None, ato_inteiro=None
):
    """O formulário de Retificar, para criar ou para editar (103, R-005).

    **Um miolo, duas portas.** A criação parte do conteúdo vigente e grava uma Retificação nova; a
    edição parte do conteúdo **proposto** de uma Retificação em elaboração e grava nela mesma. Tudo
    o que fica entre abrir a tela e confirmar — derivar as Alterações, reexibir o digitado,
    conferir, recusar — é o mesmo, e é por isso que mora aqui uma vez: uma segunda cópia deste
    formulário divergiria na primeira correção.

    `gravar(ato, calculados)` é o que a confirmação faz, e devolve o redirecionamento. `edicao` é
    `None` na criação; na edição, o que a tela precisa dizer da Retificação que está sendo editada.

    `ato_inteiro(todas)` são as Alterações que a confirmação deixaria no ato: na criação, as desta
    tela; na edição, a fusão delas com o que a Retificação já declara. É delas que saem a marca "na
    proposta" e a conferência dos impeditivos (123).
    """
    ato_inteiro = ato_inteiro or (lambda todas: todas)
    erros, resumo = [], []
    # O ato como a confirmação o deixaria, ou `None` enquanto não se pôde calculá-lo; e a recusa que
    # o conteúdo dele teria.
    ato, recusa = ato_inteiro([]) if dados is None and edicao else None, None
    # Os gestos de "aplicar a todos" declarados na tela (051, R-011). Lidos **antes** de tudo o que
    # pode recusar o envio: uma recusa não pode apagar da tela o gesto que a pessoa declarou. **Não
    # na edição** (103, D-008, FR-2724): o gesto é registrado como ato próprio ao criar, e
    # conciliá-lo com o que o rascunho já declara é outra feature.
    gestos = (
        gesto_na_retificacao.declarados(dados, retificacao_ui.campos_editaveis(projecao))
        if dados is not None and edicao is None
        else []
    )
    calculados, consequencias, todas, proposto = [], [], [], projecao
    if request.method == "POST":
        if not ator.can("retificacao:elaborar"):
            erros.append("Você não tem a permissão para elaborar Retificações.")
        else:
            try:
                # A gravação acontece **dentro** da verificação de permissão, e é por isso que
                # ela fica aqui e não no topo: subida para antes, ela escreveria artefato no banco
                # a pedido de quem não pode elaborar Retificação. O `dados` rebindado é o que a
                # reexibição usa depois, então a linha nova volta com a identidade do artefato.
                dados = _artefatos_enviados(request, ator)
                alteracoes, resumo = retificacao_ui.diferencas(
                    projecao,
                    dados,
                    resumo_do_artefato=_resumo_pendente(ator),
                    descricao_do_artefato=_descricao_do_artefato,
                )
                # **O gesto lê o conteúdo proposto**, e não o vigente: quem corrige o prazo no
                # primeiro marco pede para aplicar aquele prazo (R-011). O que o digitado não
                # consegue montar é recusado aqui, com a frase da gramática.
                if gestos:
                    proposto, _ = apply_changes(projecao, alteracoes, publication_id="conferencia")
                calculados, recusas = gesto_na_retificacao.calcular(
                    gestos,
                    proposto,
                    alteracoes,
                    tem_resultado=lambda etapa: resultado_selectors.ha_resultado_em(
                        edital=edital, etapa_id=etapa
                    ),
                )
                erros.extend(recusas)
                gestos = [calculado.gesto for calculado in calculados]
                todas = alteracoes + [
                    alteracao for calculado in calculados for alteracao in calculado.alteracoes
                ]
                ato = ato_inteiro(todas)
                # Na edição, nenhuma diferença é legítimo: a pessoa pode estar só corrigindo a
                # justificativa ou desfazendo uma remoção. Se o ato inteiro ficar vazio, quem diz é
                # a gravação, depois da fusão (103, FR-2718).
                if not todas and not calculados and edicao is None:
                    erros.append(
                        "Nenhum campo foi alterado. Uma Retificação precisa mudar algum "
                        "conteúdo para ter efeito."
                    )
                elif request.POST.get("confirmar") == "1":
                    # **A confirmação carrega a identidade do que foi mostrado** (FR-919): se a
                    # conferência de agora não é a que a pessoa viu, nada é criado, e a tela volta
                    # com a de agora.
                    if any(calculado.divergiu for calculado in calculados):
                        erros.append(gesto_na_retificacao.DIVERGIU)
                    elif vazios := [c for c in calculados if c.sem_destino]:
                        erros.extend(
                            f"Nenhum Perfil marcado para aplicar {gesto_na_retificacao.rotulo(c)}:"
                            " marque um Perfil ou desfaça o gesto."
                            for c in vazios
                        )
                    elif not todas and edicao is None:
                        erros.append(
                            "Nenhum campo foi alterado. Uma Retificação precisa mudar algum "
                            "conteúdo para ter efeito."
                        )
                    else:
                        return gravar(ato, calculados)
                elif ato:
                    # O que "Criar" recusaria, dito já aqui (123, FR-3940): antes, a pessoa só
                    # descobria depois de escrever a justificativa.
                    vigencia = _vigencia(request.POST).get("effectiveAt")
                    try:
                        conferir_alteracoes(edital, base, ato, vigencia=vigencia)
                    except DomainError as exc:
                        recusa = exc
            except ValueError as exc:
                erros.append(str(exc))
            except DomainError as exc:
                erros.append(exc.detail)
                # Recusado ao confirmar, a tela volta com o caminho até cada achado.
                recusa = exc if exc.achados else None
        # **As consequências só para a tela que volta**, e nunca antes de criar: quem confirmou foi
        # redirecionado, e ler ordens e divulgações para ele seria trabalho que ninguém lê (FR-941).
        # O proposto já traz as Alterações digitadas; basta somar as dos gestos. E conteúdo que nem
        # se monta não é aconselhado aqui: a recusa é do ato, que a diz ao criar — como antes desta
        # feature, quando a conferência não montava o conteúdo.
        if todas:
            if proposto is projecao:
                partida, faltam = projecao, todas
            else:
                partida = proposto
                faltam = [a for calculado in calculados for a in calculado.alteracoes]
            try:
                resultante, _ = apply_changes(partida, faltam, publication_id="conferencia")
                consequencias = gesto_na_retificacao.consequencias(edital, projecao, resultante)
            except ValueError:
                consequencias = []

    grupos = retificacao_ui.reexibir(
        retificacao_ui.campos_editaveis(projecao, descricao_do_artefato=_descricao_do_artefato),
        dados,
    )
    if ator.can("retificacao:elaborar") and edicao is None:
        gesto_na_retificacao.anotar_botoes(grupos, projecao)
    blocos = gesto_na_retificacao.blocos(calculados, projecao)
    if ato is not None:
        estado_da_proposta = retificacao_ui.marcar_na_proposta(grupos, ato)
    elif dados:
        # Sem proposta calculada, qualquer marca seria palpite (123, D-008).
        estado_da_proposta = "Proposta não conferida: veja a recusa no alto"
    else:
        estado_da_proposta = "Proposta ainda não conferida"
    for item in resumo:
        item["destino"] = retificacao_ui.ancora_do_caminho(grupos, item["caminho"])

    def legiveis(mensagens):
        return frases_legiveis(mensagens, projecao, todas)

    return render(
        request,
        "interface/retificar.html",
        {
            "edital": edital,
            "base": base,
            "versao_base": versao_base.descrever(base),
            "estado_da_proposta": estado_da_proposta,
            "impeditivos": _impeditivos_do_ato(recusa, grupos, legiveis) if recusa else [],
            "grupos": grupos,
            # As mesmas linhas, divididas nas seções que a tela desenha e que o índice do topo
            # alcança. `grupos` continua servindo a leitura de quem não pode elaborar, que é uma
            # lista corrida e não um formulário para navegar.
            "secoes": retificacao_ui.agrupar_em_secoes(grupos),
            "digitado": dados,
            # As linhas acrescentadas nascem no cliente, mas precisam voltar do servidor depois
            # do POST: sem isto, ver o resumo devolve um formulário sem elas.
            "novos_perfis": retificacao_ui.novas_para_formulario(
                dados or {}, "perfil", retificacao_ui.NOVO_PERFIL
            ),
            "novos_eventos": retificacao_ui.novas_para_formulario(
                dados or {}, "evento", retificacao_ui.NOVO_EVENTO
            ),
            "novos_anexos": retificacao_ui.novas_para_formulario(
                dados or {}, "anexo", retificacao_ui.NOVO_ANEXO
            ),
            # As linhas do quadro acrescentadas voltam com as **opções** junto: os dois campos de
            # escolha vêm do conteúdo vigente, e reexibi-los sem elas devolveria dois `select`
            # vazios — a pessoa leria "vai acrescentar" e confirmaria uma linha sem Perfil.
            "novas_linhas_do_quadro": retificacao_ui.novas_para_formulario(
                dados or {},
                "linha-do-quadro",
                retificacao_ui.NOVA_LINHA_DO_QUADRO,
                opcoes=retificacao_ui.opcoes_da_linha_nova(projecao),
            ),
            # A Modalidade e o critério acrescentados voltam com as opções pela mesma razão da linha
            # do quadro (048).
            "novas_modalidades": retificacao_ui.novas_para_formulario(
                dados or {},
                "modalidade",
                retificacao_ui.NOVA_MODALIDADE,
                opcoes=retificacao_ui.opcoes_da_modalidade_nova(projecao),
            ),
            "novos_criterios": retificacao_ui.novas_para_formulario(
                dados or {},
                "criterio",
                retificacao_ui.NOVO_CRITERIO,
                opcoes=retificacao_ui.opcoes_do_criterio_novo(projecao),
            ),
            # O critério do barema acrescentado (146), com as opções pela mesma razão.
            "novos_criterios_de_avaliacao": retificacao_ui.novas_para_formulario(
                dados or {},
                retificacao_ui.PREFIXO_DO_CRITERIO_DE_AVALIACAO,
                retificacao_ui.NOVO_CRITERIO_DE_AVALIACAO,
                opcoes=retificacao_ui.opcoes_do_criterio_de_avaliacao_novo(projecao),
            ),
            # Os períodos da publicação própria de uma Etapa ligada pela Retificação (185), com as
            # opções pela mesma razão.
            "novos_periodos_do_resultado": retificacao_ui.novas_para_formulario(
                dados or {},
                retificacao_ui.PREFIXO_DOS_PERIODOS_DO_RESULTADO,
                retificacao_ui.NOVOS_PERIODOS_DO_RESULTADO,
                opcoes=retificacao_ui.opcoes_dos_periodos_do_resultado(projecao),
            ),
            "resumo": resumo,
            # Os gestos declarados (051): os valores voltam ocultos no formulário, e cada um que
            # pôde ser calculado ganha o seu bloco na conferência, agrupado (FR-941).
            "gestos_declarados": [gesto.valor for gesto in gestos],
            "gestos": blocos,
            "consequencias": consequencias,
            "alteracoes_do_ato": len(todas),
            "alteracoes_dos_gestos": sum(bloco["alteracoes"] for bloco in blocos),
            "alteracoes_digitadas": len(todas) - sum(bloco["alteracoes"] for bloco in blocos),
            "erros": legiveis(erros),
            "justificativa": (
                (request.POST.get("justificativa") or "")
                if dados
                else (edicao["justificativa"] if edicao else "")
            ),
            "vigencia": (
                (request.POST.get("vigencia") or "")
                if dados
                else (edicao["vigencia"] if edicao else "")
            ),
            "pode_elaborar": ator.can("retificacao:elaborar"),
            # A edição do mesmo registro (103): a tela diz qual Retificação está editando, carrega a
            # revisão que mostrou (FR-2722) e as remoções que se podem desfazer (FR-2719).
            "edicao": edicao,
            "acao_do_formulario": (
                reverse("interface:retificacao-editar", args=[edicao["retificacao"].id])
                if edicao
                else reverse("interface:retificar", args=[edital.id])
            ),
            # As Retificações que já estão em curso, antes de compor outra (103, FR-2709, D-005).
            # Não impede: só diz o que existe, e oferece continuar a que está em elaboração.
            "em_curso": [] if edicao else atos_retificacao.em_curso(edital, ator),
            # Nasce no primeiro GET e atravessa o resumo até a confirmação: reenviar o mesmo
            # formulário devolve a Retificação já criada em vez de criar uma segunda.
            "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        },
    )


def _vigencia(dados):
    bruto = (dados.get("vigencia") or "").strip()
    if not bruto:
        return {}
    momento = parse_datetime(bruto)
    if momento is None:
        raise ValueError(f"'{bruto}' não é uma data e hora válidas.")
    if timezone.is_naive(momento):
        momento = momento.replace(tzinfo=ZONA_INSTITUCIONAL)
    return {"effectiveAt": momento}


REVISAO_MUDOU = (
    "Esta Retificação foi alterada depois que você abriu a tela — por outra pessoa, ou por você em "
    "outra aba. Nada foi gravado. Abra a Retificação de novo para partir da versão atual."
)


@require_http_methods(["GET", "POST"])
def retificacao_editar(request, retificacao_id):
    """Edita a mesma Retificação em elaboração (103, US2, FR-2716 a FR-2724).

    **A devolvida volta a ser editável pela tela** (D-001, AUD-RET-04). A devolução prometia "pode
    ser editada novamente", e só a API cumpria: pela tela, quem corrigia compunha outra Retificação,
    e a devolvida ficava em elaboração para sempre.

    O formulário é o de Retificar, sobre o conteúdo **proposto** — a base com o que o rascunho já
    declara —, para que a pessoa veja o que declarou. O que volta dele é a diferença sobre esse
    proposto; a fusão a junta às Alterações gravadas e confere que o ato inteiro reproduz o que a
    pessoa conferiu (R-006). Quem grava é `edit_retification`, com a revisão que a tela mostrou.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # Fora do escopo, "não encontrado" — o mesmo de toda tela de Retificação, e já inventariado na
    # 033. As outras duas recusas se distinguem pela frase (FR-2727).
    item = _retificacao_do_ator(ator, retificacao_id)
    if not ator.can("retificacao:elaborar"):
        raise DomainError(
            "forbidden",
            "Editar uma Retificação exige a permissão retificacao:elaborar, que não está entre as "
            "suas. Nada foi alterado.",
            403,
        )
    if item.status != Retificacao.Status.EM_ELABORACAO:
        raise DomainError(
            "invalid_state",
            f"Esta Retificação está {interface_extras.situacao(item.status).lower()}, e só a "
            "Retificação em elaboração se edita. Para corrigi-la, quem homologa precisa devolvê-la "
            "para elaboração. Nada foi alterado.",
            409,
        )
    dados = request.POST if request.method == "POST" else None
    # **A revisão antes de ler o formulário** (D-007, R-007). As referências dos campos são posições
    # no proposto que a tela mostrou; lidas contra outro proposto, apontariam para outro campo. A
    # corrida entre esta leitura e a gravação é do `compare_and_swap` do comando.
    if dados is not None and dados.get("revisao") != str(item.revision):
        raise DomainError("stale_revision", REVISAO_MUDOU, 412)

    base = item.base_snapshot
    projecao_da_base = conteudo_base(base)
    existentes = retificacao_ui.retirada_em_branco(alteracoes_declaradas(item))
    # O proposto mostrado leva **todas** as remoções, desfeitas ou não: é dele que saem as
    # referências do formulário, e elas não podem mudar porque a pessoa marcou uma caixa.
    proposto = aplicar_alteracoes(projecao_da_base, existentes)
    desfeitas = {
        int(indice)
        for indice in (dados.getlist("desfazer-remocao") if dados is not None else [])
        if str(indice).isdigit()
    }

    def gravar(fundidas, calculados):
        if not fundidas:
            raise ValueError(
                "Com esta edição a Retificação não mudaria conteúdo nenhum do Edital. Desfaça "
                "menos, ou, se ela não é mais necessária, peça a quem gere o Processo que a "
                "cancele."
            )
        try:
            edit_retification(
                actor=ator,
                retificacao_id=item.id,
                expected_revision=item.revision,
                data={
                    "baseSnapshotId": base.id,
                    "justification": (request.POST.get("justificativa") or "").strip(),
                    "changes": fundidas,
                    **_vigencia(request.POST),
                },
                correlation_id=request.correlation_id,
            )
        except DomainError as exc:
            if exc.code == "stale_revision":
                raise DomainError("stale_revision", REVISAO_MUDOU, 412) from exc
            raise
        return redirect(f"{reverse('interface:retificacao-detalhe', args=[item.id])}?ato=editar")

    nomes = {
        grupo["caminho"]: grupo["titulo"]
        for grupo in retificacao_ui.campos_editaveis(projecao_da_base)
    }
    vigencia = (
        timezone.localtime(item.effective_at, ZONA_INSTITUCIONAL).strftime("%Y-%m-%dT%H:%M")
        if item.effective_at
        else ""
    )
    edicao = {
        "retificacao": item,
        "revisao": item.revision,
        "justificativa": item.justification,
        "vigencia": vigencia,
        "remocoes": [
            {
                "indice": indice,
                "descricao": nomes.get(alteracao["targetPath"], alteracao["targetPath"]),
                "desfeita": indice in desfeitas,
            }
            for indice, alteracao in enumerate(existentes)
            if alteracao["operation"] == "REMOVE"
        ],
    }
    return _compor_retificacao(
        request,
        ator,
        item.edital,
        base,
        proposto,
        dados,
        gravar,
        edicao=edicao,
        ato_inteiro=lambda todas: retificacao_ui.retirada_nula(
            fundir(projecao_da_base, existentes, todas, desfeitas=desfeitas)[0]
        ),
    )


@require_http_methods(["GET"])
def retificacao_detalhe(request, retificacao_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    item = _retificacao_do_ator(ator, retificacao_id)
    # As quatro perguntas da tela (103, FR-2710): onde está — a trilha do cabeçalho —, em que
    # situação, quem age a seguir e o que a pessoa pode fazer. As duas últimas saem das mesmas
    # ofertas, para que a frase e o botão não divirjam (FR-2712, FR-2730).
    ofertas = atos_retificacao.ofertas(item, ator)
    return render(
        request,
        "interface/retificacao_detalhe.html",
        {
            "retificacao": item,
            "edital": item.edital,
            "alteracoes": _alteracoes_legiveis(item),
            "versao_base": versao_base.descrever(item.base_snapshot),
            "ofertas": ofertas,
            "proximo_passo": atos_retificacao.proximo_passo(item, ator, ofertas),
            "pode_editar": atos_retificacao.pode_editar(item, ator),
            "vigencia": item.effective_at,
            "publicada": item.publication,
            "conferencia_do_ato": _conferencia_do_ato(
                item, "PUBLICAR" if request.GET.get("ato") == "publicar" else None
            ),
        },
    )


def _retificacao_do_ator(ator, retificacao_id):
    item = (
        Retificacao.objects.filter(
            pk=retificacao_id, edital__institution_scope=ator.institution_scope
        )
        .select_related("edital__processo", "publication", "base_snapshot")
        .prefetch_related("alteracoes")
        .first()
    )
    if item is None:
        raise Http404
    return item


def _resumo_de_linha(valor):
    """Perfil e Evento inteiros são ilegíveis como dicionário; o que identifica basta.

    Instante sai no fuso institucional. O conteúdo canônico materializa cada um como texto ISO em
    UTC, e era assim que ele chegava às colunas "antes" e "depois": um término digitado como
    `10/10/2026 23:59`, em Brasília, aparecia a quem homologa e a quem assina como
    `2026-10-11T02:59:00+00:00` — outro dia, não só outra hora (auditoria de 13/09).
    """
    if isinstance(valor, str):
        return interface_extras.instante(valor) if _PARECE_INSTANTE.match(valor) else valor
    if not isinstance(valor, dict):
        return valor
    nascido = retificacao_ui.objeto_legivel(valor)
    if nascido:
        return nascido
    for chave in ("code", "type", "name", "description"):
        if valor.get(chave):
            return valor[chave]
    return "—"


# Texto ISO com fuso, que é a forma em que o conteúdo canônico materializa instante. Restrita de
# propósito: um rótulo que comece com data — "2026: o ano em que…" — não é instante, e convertê-lo
# apagaria o texto que a pessoa escreveu.
_PARECE_INSTANTE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")


# O vocabulário da tela de composição, reaproveitado para dizer em português o campo que a
# Retificação alterou. Ele já existe — é o que rotula cada controle na hora de elaborar —, e
# reconstruí-lo aqui criaria dois nomes para o mesmo campo, que divergiriam no primeiro rename.
#
# **A chave é o par (coleção, campo), e não o campo sozinho.** Quatro nomes se repetem entre as
# listas, e `name` se repete cinco vezes: achatá-las num dicionário só fazia a última vencer, e a
# tela que confere o ato irreversível passava a chamar a Denominação do Perfil de "Nome", a Ordem de
# aplicação do critério de desempate de "Ordem", e a Lista de concorrência da linha do quadro de
# "Exigido apenas da modalidade".
#
# Campo aninhado — `cutRule/targetCount`, `normativeRule/percentage` — entra pelo último segmento,
# que é como ele chega no caminho normativo, sob a coleção da entidade que o carrega.
CAMPOS_POR_COLECAO = {
    "": retificacao_ui.CAMPOS_RAIZ,
    "profiles": retificacao_ui.CAMPOS_PERFIL
    + retificacao_ui.CAMPOS_DA_REVERSAO
    + retificacao_ui.CAMPOS_DA_SEQUENCIA,
    "schedule": retificacao_ui.CAMPOS_EVENTO,
    "stages": retificacao_ui.CAMPOS_ETAPA,
    "sections": retificacao_ui.CAMPOS_SECAO,
    "attachments": retificacao_ui.CAMPOS_ANEXO,
    "documentRequirements": retificacao_ui.CAMPOS_DOCUMENTO,
    "priorityGroups": retificacao_ui.CAMPOS_GRUPO,
    "competitionModalities": retificacao_ui.CAMPOS_MODALIDADE + retificacao_ui.CAMPOS_REGRA,
    "vacancyTable": retificacao_ui.CAMPOS_DA_LINHA,
    "classificationMilestones": retificacao_ui.CAMPOS_MARCO + retificacao_ui.CAMPOS_DO_CORTE,
    "tiebreakers": retificacao_ui.CAMPOS_CRITERIO,
    "declaredFacts": retificacao_ui.CAMPOS_FATO,
}

CAMPO_EM_PORTUGUES = {
    (colecao, nome.rsplit("/", 1)[-1]): rotulo
    for colecao, lista in CAMPOS_POR_COLECAO.items()
    for nome, rotulo, *_ in lista
} | {
    # O objeto que **nasce** por Retificação é endereçado inteiro (048): o caminho termina no nome
    # dele, e não num campo. Sem o nome em português, a tela onde o ato é assinado diria o marco e
    # nada mais.
    ("classificationMilestones", "cutRule"): "Regra de corte",
    ("classificationMilestones", "appealWindow"): "Janela recursal",
    ("classificationMilestones", "drawMethod"): nomes_do_sorteio.SORTEIO_PROPRIO,
    ("profiles", "vacancyReversion"): "Reversão de vaga reservada",
    # A sequência que o ato retira sai inteira, pelo objeto (184).
    ("profiles", "convocationSequence"): "Sequência de convocação",
}


# Como cada coleção se chama quando é preciso dizer "onde" a alteração acontece.
COLECAO_EM_PORTUGUES = {
    "profiles": "Perfil",
    "schedule": "Evento do cronograma",
    "stages": "Etapa de avaliação",
    "sections": "Seção do texto",
    "documentRequirements": "Documento exigido",
    "priorityGroups": "Grupo de prioridade",
    "attachments": "Anexo",
    "competitionModalities": "Modalidade",
    "vacancyTable": "Linha do quadro de vagas",
    "classificationMilestones": "Marco classificatório",
    "tiebreakers": "Critério de desempate",
    "declaredFacts": "Fato declarado",
}


def _nome_da_entidade(entidade):
    """Como a pessoa reconhece a entidade que a alteração alcança."""
    if not isinstance(entidade, dict):
        return ""
    for chave in ("label", "name", "title", "description", "code", "type", "order"):
        if entidade.get(chave):
            return str(entidade[chave])
    return ""


def _onde_e_campo(base, caminho):
    """O caminho normativo dito em português: a entidade alcançada e o campo dela.

    `interface/retificacao.py` abre dizendo por que isto existe — *"quem elabora um Edital tem um
    problema administrativo, não um problema de representação"* — e a tela de composição obedece.
    As telas de conferência, não: a Retificação chegava a quem homologa e a quem assina o ato
    irreversível como `/schedule/id=1705f922-…/endAt`. A `004` verifica a tela de composição; estas
    ficaram de fora (auditoria de 13/09).
    """
    segmentos = [parte for parte in (caminho or "").split("/") if parte]
    if not segmentos:
        return "", ""
    # A entidade é o último seletor por identidade do caminho; a coleção dela, o segmento anterior.
    # É essa coleção que desambigua o rótulo do campo: `name` existe em cinco listas.
    posicao = next(
        (i for i in range(len(segmentos) - 1, 0, -1) if segmentos[i].startswith("id=")),
        None,
    )
    colecao = segmentos[posicao - 1] if posicao is not None else ""
    campo = ""
    if not segmentos[-1].startswith("id="):
        campo = CAMPO_EM_PORTUGUES.get((colecao, segmentos[-1]), "")
    onde = ""
    if posicao is not None:
        rotulo = COLECAO_EM_PORTUGUES.get(colecao, colecao)
        # O nome é ornamento útil, e a coleção já diz o essencial. Um caminho que não resolva —
        # entidade removida por uma Retificação anterior, seletor de forma antiga — degrada para
        # "Perfil" em vez de derrubar a tela onde o ato irreversível é assinado.
        try:
            entidade = retificacao_ui._ler(base, "/" + "/".join(segmentos[: posicao + 1]))
        except Exception:  # noqa: BLE001 — a tela de conferência não pode cair por um nome
            entidade = None
        nome = _nome_da_entidade(entidade)
        onde = f"{rotulo} “{nome}”" if nome else rotulo
    elif segmentos[0] in COLECAO_EM_PORTUGUES:
        onde = COLECAO_EM_PORTUGUES[segmentos[0]]
    elif campo:
        onde = "Identificação do Edital"
    return onde, campo


def _alteracoes_legiveis(retificacao):
    """Antes e depois de cada caminho alterado, lidos do snapshot que serviu de base.

    Acréscimo não tem antes — `/profiles/-` é a posição de acréscimo, e nada existe ali.
    Remoção não tem depois: o que havia sai do Edital.
    """
    base = conteudo_base(retificacao.base_snapshot)
    legiveis = []
    for alteracao in retificacao.alteracoes.all():
        anterior = retificacao_ui._ler(base, alteracao.target_path)
        removendo = alteracao.operation == "REMOVE"
        legivel = _anexo_legivel(base, alteracao, anterior) or _sequencia_legivel(
            base, alteracao, anterior
        )
        if legivel is _OMITIR:
            continue
        legiveis.append(
            legivel
            or {
                "caminho": alteracao.target_path,
                **dict(
                    zip(("onde", "campo"), _onde_e_campo(base, alteracao.target_path), strict=True)
                ),
                "operacao": alteracao.operation,
                "antes": _resumo_de_linha(anterior) if anterior is not None else "—",
                "depois": "removido do Edital"
                if removendo
                else _resumo_de_linha(alteracao.new_value)
                if alteracao.new_value is not None
                else "—",
            }
        )
    return legiveis


# A linha que existe no ato e não se mostra: dizer duas vezes a mesma substituição, uma delas em
# SHA-256, é o que esta correção veio desfazer.
_OMITIR = object()


def _sequencia_legivel(base, alteracao, anterior):
    """A sequência de convocação em códigos (184): gravada, ela é uma lista de identidades."""
    caminho = alteracao.target_path or ""
    dono, _, folha = caminho.partition("/convocationSequence")
    if not caminho.startswith("/profiles/") or dono == caminho:
        return None
    if folha == "/endRule":
        ler = dict(retificacao_ui.FINS_DA_SEQUENCIA).get
    else:
        # A Modalidade que este mesmo ato acrescenta não está na base, e a sequência já a nomeia.
        opcoes = [
            *retificacao_ui.opcoes_da_sequencia(retificacao_ui._ler(base, dono) or {}),
            *(
                (str(item.new_value.get("id")), item.new_value.get("code") or "")
                for item in alteracao.retificacao.alteracoes.all()
                if item.target_path == f"{dono}/competitionModalities/-"
            ),
        ]

        def ler(valor):
            posicoes = valor.get("positions") if isinstance(valor, dict) else valor
            return retificacao_ui.posicoes_legiveis(posicoes, opcoes)

    onde, campo = _onde_e_campo(base, caminho)
    return {
        "caminho": caminho,
        "onde": onde,
        "campo": campo,
        "operacao": alteracao.operation,
        "antes": ler(anterior) or "—",
        "depois": ler(alteracao.new_value) or "retirada do Edital",
    }


CAMPO_DO_ANEXO = {
    "artifactId": "Arquivo do anexo",
    "artifactHash": "Conferência do arquivo",
    "label": "Rótulo",
    "order": "Ordem editorial",
}


def _anexo_legivel(base, alteracao, anterior):
    """A alteração sobre um Anexo, dita em português (020, POLISH020-002).

    Sem isto, substituir o formulário rendia duas linhas de UUID e SHA-256 — e é **nesta** tela que
    o homologador aprova e o publicador assina, sem terem visto a tela de composição. As colunas
    "antes" e "depois" existem para conferir, e conferir dois identificadores opacos é confiar.

    O rótulo do anexo vem do conteúdo-base, e não do banco: é o que aquela versão dizia, que é o que
    quem aprova precisa ler.
    """
    caminho = alteracao.target_path or ""
    if not caminho.startswith("/attachments/"):
        return None
    partes = caminho[len("/attachments/") :].split("/")
    seletor, campo = partes[0], (partes[1] if len(partes) > 1 else "")
    identidade_do_anexo = seletor.removeprefix("id=")
    anexo = next(
        (
            item
            for item in base.get("attachments") or []
            if str(item.get("id")) == identidade_do_anexo
        ),
        None,
    )
    onde = (anexo or {}).get("label") or "Anexo acrescentado"
    if not campo:
        # A coleção inteira: acréscimo ou remoção do anexo.
        novo = alteracao.new_value if isinstance(alteracao.new_value, dict) else {}
        return {
            "caminho": caminho,
            "onde": onde if alteracao.operation == "REMOVE" else novo.get("label") or onde,
            "campo": "O anexo",
            "operacao": alteracao.operation,
            "antes": onde if alteracao.operation == "REMOVE" else "—",
            "depois": "removido do Edital"
            if alteracao.operation == "REMOVE"
            else "acrescentado ao Edital",
        }
    if campo == "artifactHash":
        # A conferência anda junto com o arquivo e não é decisão própria: mostrá-la como linha
        # separada duplicaria o mesmo fato e devolveria o SHA-256 à tela.
        return _OMITIR
    return {
        "caminho": caminho,
        "onde": onde,
        "campo": CAMPO_DO_ANEXO.get(campo, campo),
        "operacao": alteracao.operation,
        "antes": "o arquivo publicado até aqui"
        if campo == "artifactId"
        else (_resumo_de_linha(anterior) if anterior is not None else "—"),
        "depois": "um arquivo novo, que passa a ser o publicado"
        if campo == "artifactId"
        else (_resumo_de_linha(alteracao.new_value) if alteracao.new_value is not None else "—"),
    }


def _frases_da_retificacao(retificacao, mensagens):
    return frases_legiveis(
        mensagens,
        conteudo_base(retificacao.base_snapshot),
        [
            {
                "targetPath": item.target_path,
                "operation": item.operation,
                "newValue": item.new_value,
            }
            for item in retificacao.alteracoes.all()
        ],
    )


@require_http_methods(["GET", "POST"])
def praticar_ato_retificacao(request, retificacao_id, acao):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    item = _retificacao_do_ator(ator, retificacao_id)
    ato = atos_retificacao.ATOS.get(acao)
    if ato is None:
        raise Http404

    impedimento = atos_retificacao.impedimento(item, ator, ato)
    todas = advertencias_do_ato(item)
    ja_valiam = advertencias_do_vigente(item) if todas else set()
    advertencias = [a for a in todas if (a.code, a.path) not in ja_valiam]
    anteriores = [a for a in todas if (a.code, a.path) in ja_valiam]
    contexto = {
        "retificacao": item,
        "edital": item.edital,
        "ato": ato,
        "alteracoes": _alteracoes_legiveis(item),
        "versao_base": versao_base.descrever(item.base_snapshot),
        "impedimento": impedimento,
        "recusa_certa": bool(impedimento),
        # A passagem de bastão dita antes do ato (103, FR-2728), e a segregação que o ato vai
        # armar para a publicação (FR-2726) — as duas como no Edital, e pelas mesmas funções.
        "entrega": atos_retificacao.entrega(ato),
        "fecharia_a_publicacao": atos_retificacao.fecharia_a_publicacao(item, ator, ato),
        "vigencia": item.effective_at,
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
        "escolha_da_autoridade": _escolha_da_autoridade(item.edital),
        # O que a conferência do ato sabe e descartava (027, FR-336). A submissão de um rascunho
        # mostra as advertências dele; a Retificação as calculava e jogava fora, de modo que o
        # mesmo conteúdo dizia duas coisas diferentes conforme o caminho por onde chegava.
        "advertencias": _frases_da_retificacao(item, [a.message for a in advertencias]),
        # As que o conteúdo vigente já tinha, recolhidas abaixo das que esta Retificação introduz
        # (104, FR-2825): quem homologa a correção de uma localidade lia, primeiro, avisos sobre
        # vagas de outra modalidade que nada tinham com o ato.
        "advertencias_anteriores": _frases_da_retificacao(item, [a.message for a in anteriores]),
    }
    if ato.exige_signatario and not contexto["escolha_da_autoridade"]["opcoes"]:
        contexto["recusa_certa"] = True
    if request.method == "GET":
        return render(request, "interface/retificacao_confirmar.html", contexto)

    try:
        if ato.exige_motivo and not (request.POST.get("motivo") or "").strip():
            raise DomainError("motivo_obrigatorio", f"{ato.rotulo_motivo} é obrigatório.", 422)
        # **São dois fluxos de publicação**, e o do Edital não é o único: corrigir um Edital
        # publicado passa por aqui. A autoridade é conferida pelo comando, como lá (060, FR-1126).
        autoridade_id = request.POST.get("signatario", "") if ato.exige_signatario else None
        atos_retificacao.executar(ato, request, ator, item, autoridade_id)
    except DomainError as exc:
        [contexto["erro"]] = _frases_da_retificacao(item, [exc.detail])
        return render(request, "interface/retificacao_confirmar.html", contexto, status=exc.status)
    return redirect(f"{reverse('interface:retificacao-detalhe', args=[item.id])}?ato={ato.chave}")


# Como cada operação auditada é lida por quem responde um questionamento.
def _versao_por_identificador(identificador):
    """A versão que o motivo do registro nomeia, ou `None`.

    O motivo é campo de texto, e o que esta feature grava nele é sempre um identificador — mas a
    coluna não promete isso. Texto que não é UUID levanta `ValidationError` na consulta, e uma
    entrada antiga com outro conteúdo derrubaria a tela inteira: o que se perde aqui é o detalhe,
    nunca a página.
    """
    try:
        return (
            VersaoConsolidada.objects.filter(pk=identificador)
            .select_related("edital", "source_publication")
            .first()
        )
    except (ValidationError, ValueError, TypeError):
        return None


def _origem_reaproveitada(edital, *, etapa=None):
    """De qual Edital e de qual versão este Edital partiu, ou `None` (023, FR-014, FR-014a).

    Lido da **trilha**, e não de coluna nova: a origem é ato, e ato mora na auditoria. O registro
    guarda o identificador da **versão** para não envelhecer (FR-015a), e é aqui que ele volta a ser
    legível — resolver a versão dá o Edital de graça, porque o Edital deriva dela.

    Nada é interpretado do texto: o motivo é um identificador, e um identificador não muda de forma
    quando alguém renomeia um rótulo.
    """
    registro = (
        RegistroAuditoria.objects.filter(
            aggregate_type="Edital",
            aggregate_id=edital.id,
            # **O mais recente dos três** (188, research T-007; 201, research T-005): a
            # substituição vale em todos os sentidos, e o evento mais recente é o que descreve o
            # rascunho de agora.
            operation__in=(
                OPERACAO_DE_REAPROVEITAMENTO,
                OPERACAO_DE_MODELO,
                OPERACAO_DE_REFERENCIA,
                edital_exportado_command.OPERACAO_DE_IMPORTACAO,
            ),
        )
        .order_by("-occurred_at")
        .first()
    )
    if registro is None:
        return None
    if registro.operation == edital_exportado_command.OPERACAO_DE_IMPORTACAO:
        # O arquivo de Edital exportado de outra instalação (255, FR-15970): tudo do registro da
        # importação, porque o arquivo não existe mais em lugar nenhum.
        if edital.status not in ANTES_DA_PUBLICACAO:
            return None
        from processo_seletivo.interface import edital_exportado

        return {
            "exportado": edital_exportado.origem_na_composicao(edital, registro, etapa=etapa),
            "registro": registro,
            "quando": registro.occurred_at,
            "ator": registro.actor_subject,
            "secoes_de_texto": 0,
            "metodos_sem_a_extracao": _metodos_sem_a_extracao(edital),
        }
    if registro.operation == OPERACAO_DE_REFERENCIA:
        if edital.status not in ANTES_DA_PUBLICACAO:
            return None
        return _origem_por_modelo_de_referencia(edital, registro, etapa=etapa)
    if registro.operation == OPERACAO_DE_MODELO:
        # Enquanto o Edital não é publicado (FR-9033): depois, o que ele diz é o que publicou.
        if edital.status not in ANTES_DA_PUBLICACAO:
            return None
        return _origem_por_modelo(edital, registro, etapa=etapa)
    # **O texto também veio, e o aviso não o dizia** (estudo de esforço, §12, item 15). O reuso
    # copia as seções de Conteúdo inteiras, e o aviso falava só de "datas, vagas e prazos": no
    # 140/2025, 10.900 caracteres com a função e o curso de outro certame estavam prontos para sair
    # no PDF de quem confiasse nele. Contadas as que têm texto, porque a vazia não traz nada.
    secoes_de_texto = edital.secoes.exclude(content="").count()
    # **A extração do sorteio não vem, e o aviso diz até ela ser declarada** (116, FR-3718). É o que
    # falta, e não o que aconteceu: conta os métodos do rascunho de agora que esperam a extração, e
    # some quando o último a recebe — a submissão os recusa enquanto isso (FR-3717).
    metodos_sem_a_extracao = _metodos_sem_a_extracao(edital)
    versao = _versao_por_identificador(registro.reason)
    if versao is None:
        # A versão não é apagável — é append-only —, mas um motivo que não resolve não pode derrubar
        # a composição: o que se perde é o detalhe, não a tela.
        return {
            "edital": None,
            "versao": None,
            "quando": registro.occurred_at,
            "secoes_de_texto": secoes_de_texto,
            "metodos_sem_a_extracao": metodos_sem_a_extracao,
        }
    return {
        "secoes_de_texto": secoes_de_texto,
        "metodos_sem_a_extracao": metodos_sem_a_extracao,
        "edital": versao.edital,
        "versao": versao,
        # A mesma frase da trilha, pela mesma razão: sem as duas datas, duas versões distintas se
        # anunciam iguais.
        "versao_por_extenso": _versao_por_extenso(versao),
        "quando": registro.occurred_at,
        "ator": registro.actor_subject,
    }


def _origem_por_modelo(edital, registro, *, etapa=None):
    """O Edital partiu de um Modelo de Edital (188, FR-9033 a FR-9036).

    Tudo vem do `detalhe` do evento, e nada do modelo de agora: renomear, atualizar ou descontinuar
    o modelo depois não muda o que o derivado diz de si (FR-9035). E **nenhum link** para a gestão
    do Edital-base (FR-9034): ele pode ser de outra unidade, e o endereço responderia 404.
    """
    from processo_seletivo.editais.domain.modelos import itens_por_categoria

    detalhe = registro.detalhe or {}
    base = detalhe.get("edital_base") or {}
    desde = detalhe.get("versao_base_desde") or ""
    grupos = itens_por_categoria(detalhe.get("revisar") or [])
    return {
        "modelo": {
            "nome": detalhe.get("nome", ""),
            "id": detalhe.get("modelo", ""),
            "numero": base.get("numero", ""),
            "ano": base.get("ano", ""),
            "unidade": base.get("unidade", ""),
            "desde": parse_datetime(desde) if desde else None,
            "grupos": grupos,
            # **Aberto só o que é desta etapa** (revisão de UX do #605). O aviso mostrava todas as
            # categorias em toda etapa e, no celular, empurrava o formulário duas telas para baixo;
            # o resto fica recolhido, a um clique, e a contagem diz quanto há.
            "grupos_da_etapa": [grupo for grupo in grupos if grupo["etapa"] == etapa],
            "demais_grupos": [grupo for grupo in grupos if grupo["etapa"] != etapa],
            "total": sum(len(grupo["itens"]) for grupo in grupos),
            # Trocar de origem substitui o rascunho: a ação fica onde se escolhe a origem.
            "na_identificacao": etapa == "identificacao",
        },
        "quando": registro.occurred_at,
        "ator": registro.actor_subject,
        "secoes_de_texto": 0,
        "metodos_sem_a_extracao": _metodos_sem_a_extracao(edital),
    }


def _origem_por_modelo_de_referencia(edital, registro, *, etapa=None):
    """O Edital partiu de um modelo do GPS (201, FR-10425, FR-10429; UX-2106).

    **Só do evento, e nada do catálogo de agora** (FR-10425): uma versão nova, um nome novo ou a
    retirada do modelo não mudam o que o derivado diz de si. Nenhum link para página de gestão — o
    modelo do GPS não tem página que não seja a da biblioteca, e o banner fala do rascunho.
    """
    from processo_seletivo.editais.domain.modelos import itens_por_categoria

    detalhe = registro.detalhe or {}
    grupos = itens_por_categoria(detalhe.get("revisar") or [])
    ancora = detalhe.get("ancora") or {}
    lancada = detalhe.get("lancada_em") or ""
    data = ancora.get("data") or ""
    return {
        "referencia": {
            "nome": detalhe.get("nome", ""),
            "versao": detalhe.get("versao_do_modelo"),
            "lancada_em": parse_date(lancada) if lancada else None,
            "edital_de_referencia": detalhe.get("edital_de_referencia", ""),
            "ancora_evento": ancora.get("evento", ""),
            "ancora_data": parse_date(data) if data else None,
            "grupos": grupos,
            "grupos_da_etapa": [grupo for grupo in grupos if grupo["etapa"] == etapa],
            "demais_grupos": [grupo for grupo in grupos if grupo["etapa"] != etapa],
            "total": sum(len(grupo["itens"]) for grupo in grupos),
            "na_identificacao": etapa == "identificacao",
        },
        "quando": registro.occurred_at,
        "ator": registro.actor_subject,
        "secoes_de_texto": 0,
        "metodos_sem_a_extracao": _metodos_sem_a_extracao(edital),
    }


def _metodos_sem_a_extracao(edital):
    """Quantos métodos do sorteio do rascunho esperam a extração: o comum e os dos marcos."""
    from processo_seletivo.editais.domain.perfis import espera_a_extracao
    from processo_seletivo.editais.models.perfis import MarcoClassificatorio

    proprios = MarcoClassificatorio.objects.filter(perfil__edital=edital).exclude(
        metodo_de_sorteio={}
    )
    comum = [edital.metodo_de_sorteio_comum] if edital.metodo_de_sorteio_comum else []
    return sum(
        1
        for metodo in [*comum, *(marco.metodo_de_sorteio for marco in proprios)]
        if espera_a_extracao(metodo)
    )


def _motivo_legivel(registro):
    """O motivo como pessoa lê. Hoje só a origem precisa de tradução (023, FR-014a).

    **Só a entrada desta operação**, e não a trilha inteira: outras operações gravam identificador
    no motivo — a `020` grava `anexo <uuid>` —, e uniformizá-las é decisão de quem for dono delas.
    """
    if registro.operation == edital_exportado_command.OPERACAO_DE_IMPORTACAO:
        # A importação de um Edital exportado (255): de onde o arquivo declara vir, do `detalhe`.
        origem = (registro.detalhe or {}).get("origem") or {}
        if not origem.get("edital"):
            return registro.reason
        unidade = (origem.get("unidade") or {}).get("sigla") or ""
        return (
            f"a partir de um arquivo exportado do GPS: Edital {origem['edital']}"
            f"{f', unidade {unidade}' if unidade else ''} (declarado no arquivo)"
        )
    if registro.operation == OPERACAO_DE_REFERENCIA:
        # A aplicação de um modelo do GPS (201): o nome e a versão **no instante**, e a data em
        # que as inscrições foram ancoradas, tudo do `detalhe`.
        detalhe = registro.detalhe or {}
        if not detalhe.get("nome"):
            return registro.reason
        data = parse_date((detalhe.get("ancora") or {}).get("data") or "")
        com_a_data = f", com as inscrições em {data.strftime('%d/%m/%Y')}" if data else ""
        return (
            f"a partir do modelo do GPS “{detalhe['nome']}”, versão "
            f"{detalhe.get('versao_do_modelo')}{com_a_data}"
        )
    if registro.operation == OPERACAO_DE_MODELO:
        # A aplicação de um modelo (188, FR-9048): o nome do modelo **no instante**, do `detalhe`,
        # e a base pelo que o evento gravou — e não pela versão de agora, que pode ser de outra
        # unidade, cuja gestão o leitor desta trilha não alcança.
        detalhe = registro.detalhe or {}
        base = detalhe.get("edital_base") or {}
        if not detalhe.get("nome"):
            return registro.reason
        return (
            f"a partir do modelo “{detalhe['nome']}”, Edital {base.get('numero')}/"
            f"{base.get('ano')} da unidade {base.get('unidade')}"
        )
    if registro.operation != OPERACAO_DE_REAPROVEITAMENTO:
        return registro.reason
    versao = _versao_por_identificador(registro.reason)
    if versao is None:
        return registro.reason
    origem = versao.edital
    return f"a partir do Edital {origem.number}/{origem.year}, {_versao_por_extenso(versao)}"


def _versao_por_extenso(versao):
    """A versão nomeada pelo ato que a produziu e pela vigência dela (023, FR-014a, SC-005).

    **Data não nomeia versão.** Publicar uma Retificação rematerializa **uma versão por fronteira
    temporal** (`publicacoes/application/retificacoes.py`), e uma Retificação posterior refaz as
    mesmas fronteiras: duas linhas distintas — com identificadores distintos, e conteúdo distinto —
    apareceriam como a mesma *"versão de 09/09/2026"*. `SC-005` ficaria atendido no banco e não na
    tela, que é o inverso do que ele pede.

    O par `(publicação que a produziu, vigência)` é **único por construção**: dentro de uma
    materialização as fronteiras são um conjunto, e entre materializações a Publicação de origem
    muda. E é a língua que o resto da interface já fala — a lista de documentos do Edital nomeia os
    atos pela ordem de publicação.
    """
    publicacao = versao.source_publication
    vigencia = timezone.localtime(versao.valid_from).strftime("%d/%m/%Y %H:%M")
    return f"versão da publicação nº {publicacao.publication_order}, vigente desde {vigencia}"


# Os dois momentos declaráveis, com o rótulo em português que a etapa **Inscrição** mostra. A
# ausência de declaração é a **primeira** opção da lista, com valor vazio: ela é o padrão, e não um
# terceiro valor — o Edital que não pede requerimento é a esmagadora maioria dos casos.
MOMENTOS_DO_REQUERIMENTO = (
    (nomes_do_requerimento.NA_INSCRICAO, "No ato da inscrição"),
    (nomes_do_requerimento.NA_CONVOCACAO, "Na convocação"),
)


OPERACOES = {
    "CRIAR": "Criação",
    # A exportação do kit de divulgação (111, FR-3436): não é ato do certame, e o rótulo o diz.
    "EXPORTAR_MATERIAL": "Exportação do kit de divulgação",
    # As emissões dos relatórios gerenciais (099, 100). Chegavam cruas à trilha: a view as passa por
    # constante de outro módulo, e o guardião só via o literal até a 111.
    "EMITIR_RELATORIO": "Emissão do relatório do Edital",
    "EMITIR_RELATORIO_CONSOLIDADO": "Emissão do relatório consolidado da unidade",
    "ALTERAR_RASCUNHO": "Alteração do rascunho",
    # As datas do Cronograma movidas de uma vez (244). A frase da trilha diz de onde para onde.
    "REPROGRAMAR_CRONOGRAMA": "Reprogramação do Cronograma",
    "ALTERAR_GRUPOS_DE_PRIORIDADE": "Alteração dos grupos de prioridade",
    # O gesto que materializa uma declaração em vários Perfis (051, FR-921). A frase da trilha diz
    # a unidade, a origem e quantos Perfis ela alcançou.
    "APLICAR_A_TODOS": "Aplicação a vários Perfis",
    "ALTERAR_IDENTIFICACAO": "Alteração da identificação",
    # A declaração do Requerimento de Matrícula (029). Sem rótulo, a trilha exibiria o código cru
    # a quem responde *"quando o Edital passou a pedir isto?"*.
    "ALTERAR_REQUERIMENTO": "Alteração do Requerimento de Matrícula",
    # A regra de CPF coincidente do Edital (182) saiu na `193`, e o comando com ela; os eventos
    # que ele gravou continuam na trilha, e continuam precisando do rótulo.
    "ALTERAR_REGRA_DE_CPF_COINCIDENTE": "Alteração da regra de CPF coincidente",
    # O teto de inscrições por candidato (RC-12). A razão diz o valor, e o rótulo diz o que ele é.
    teto_command.OPERACAO: "Alteração das inscrições por candidato",
    residencia_command.OPERACAO: "Alteração da pergunta sobre o município do candidato",
    validade_command.OPERACAO: "Alteração da validade do processo seletivo",
    # Os atos da validade em execução (187, FR-8953): sem rótulo, o Histórico os diria pelo código.
    validade_app.REGISTRAR_INICIO: "Registro do início da validade",
    validade_app.CORRIGIR_INICIO: "Correção do início da validade",
    validade_app.PRORROGAR: "Prorrogação da validade",
    # Os comunicados do Edital (192, FR-9469, FR-9475, T-013). O sem efeito é a publicação, e a
    # razão do evento diz qual comunicado ele torna sem efeito. Nenhum leva o texto (FR-9464).
    "COMUNICADO_RASCUNHO_CRIAR": "Rascunho de comunicado criado",
    "COMUNICADO_RASCUNHO_DESCARTAR": "Rascunho de comunicado descartado",
    "COMUNICADO_PUBLICAR": "Publicação de comunicado",
    # A cópia de configuração de outro Edital (023). Sem esta entrada a trilha exibiria o
    # código cru, e `US3` ficaria atendida no banco e não no canal do ator.
    "REAPROVEITAR_EDITAL": "Criação a partir de Edital anterior",
    # A biblioteca de Modelos de Edital (188): a aplicação, na trilha do Edital derivado, e os atos
    # da curadoria, na do modelo.
    "APLICAR_MODELO_DE_EDITAL": "Criação a partir de modelo da instituição",
    # O modelo do GPS (201): a outra origem, com rótulo próprio, para a trilha distinguir as duas.
    "APLICAR_MODELO_DE_REFERENCIA": "Criação a partir de modelo do GPS",
    "DISPONIBILIZAR_MODELO_DE_EDITAL": "Disponibilização de modelo de Edital",
    "ALTERAR_MODELO_DE_EDITAL": "Alteração de modelo de Edital",
    "ATUALIZAR_VERSAO_DO_MODELO": "Atualização da versão-base de modelo de Edital",
    "DESCONTINUAR_MODELO_DE_EDITAL": "Descontinuação de modelo de Edital",
    "REATIVAR_MODELO_DE_EDITAL": "Reativação de modelo de Edital",
    # A importação por arquivo (183) e a marca de item conferido no painel dela.
    "IMPORTAR_CONFIGURACAO": "Importação de arquivo de configuração",
    "CONFERIR_IMPORTACAO": "Item da importação conferido",
    # O Edital exportado de outra instalação (255): a exportação, na trilha da origem, e a
    # importação, na do destino. O motivo das duas é o mesmo resumo do conteúdo.
    "EXPORTAR_EDITAL": "Exportação da configuração do Edital",
    "IMPORTAR_EDITAL_EXPORTADO": "Importação de Edital exportado",
    "ATIVAR": "Ativação do Processo",
    "SUBMETER": "Submissão para revisão",
    "HOMOLOGAR": "Homologação",
    "REVOGAR_HOMOLOGACAO": "Revogação da homologação",
    "PUBLICAR": "Publicação",
    "ENCERRAR": "Encerramento",
    "CANCELAR": "Cancelamento",
    "DEVOLVER": "Devolução para elaboração",
    # Atos do candidato (009). Entram aqui porque a trilha é uma só: quem responde a um
    # questionamento sobre uma inscrição lê a mesma tela de quem responde sobre um Edital.
    "GRAVAR": "Preenchimento da inscrição",
    "ANEXAR": "Envio de documento",
    "REMOVER": "Remoção de documento",
    "INTEGRIDADE": "Falha de integridade de documento",
    # O arquivo que o registro aponta e não existe (117, FR-3695): nas views da inscrição, da mesa
    # e da convocação, e na página da formalização.
    "ARQUIVO_INDISPONIVEL": "Arquivo indisponível",
    "CONSULTAR_DOCUMENTO": "Consulta a documento do candidato",
    "APOIO_CONSULTAR": "Consulta no Apoio ao atendimento",
    # A verificação por vídeo (166). A abertura é um evento por abertura, e não um por pedaço
    # entregue (FR-7130); nenhum evento leva o conteúdo do vídeo (FR-7151).
    "VIDEO_DA_VERIFICACAO_RECEBIDO": "Recebimento do vídeo da verificação",
    "VISUALIZAR_VIDEO_DA_VERIFICACAO": "Abertura do vídeo da verificação",
    "VIDEO_DA_VERIFICACAO_INTEGRIDADE": "Vídeo da verificação divergente do resumo registrado",
    "ENCAMINHAR_A_ENTREVISTA_AO_VIVO": "Encaminhamento à entrevista ao vivo",
    "ELIMINAR_VIDEO_DA_VERIFICACAO": "Eliminação do arquivo de vídeo pelo prazo de retenção",
    # A organização do trabalho (011). Mesma trilha, pela mesma razão: quem investiga quem
    # perdeu acesso a uma Etapa lê a mesma tela de quem investiga uma publicação.
    # A execução do trabalho (012). Os sete atos de FR-052 na mesma trilha, pela razão de sempre:
    # quem investiga por que uma avaliação não conta lê a mesma tela de quem investiga uma
    # publicação.
    # A prévia da exportação de matrículas (031). Ela nomeia quem declarou cor/raça que o
    # formato de destino não comporta, e por isso é registrada — a razão está em
    # `matriculas/domain/nomes.py`.
    "MATRICULA_PREVER": "Prévia de exportação para matrícula",
    "AVALIACAO_ATRIBUIR": "Atribuição de inscrição a avaliador",
    "AVALIACAO_ATRIBUICAO_REMOVER": "Remoção de atribuição",
    "AVALIACAO_GRAVAR": "Gravação de avaliação",
    "AVALIACAO_CONCLUIR": "Conclusão de avaliação",
    "AVALIACAO_REABRIR": "Reabertura de avaliação",
    "AVALIACAO_IMPEDIR": "Registro de impedimento",
    "AVALIACAO_TORNAR_INELEGIVEL": "Avaliação tornada inelegível",
    "COMISSAO_INCLUIR_MEMBRO": "Inclusão na comissão",
    "COMISSAO_ALTERAR_FUNCAO": "Alteração de função na comissão",
    "COMISSAO_REMOVER_MEMBRO": "Remoção da comissão",
    "ALOCACAO_INCLUIR": "Alocação em Etapa",
    "ALOCACAO_REMOVER": "Remoção de alocação",
    # A apuração de ocupação (016) e os quatro atos da convocação (019), na mesma trilha e pela
    # razão de sempre: quem investiga por que alguém perdeu uma vaga lê a mesma tela de quem
    # investiga uma publicação.
    #
    # **A `016` estava faltando aqui**, e a trilha exibia `OCUPACAO_APURAR` cru. O achado é da `019`
    # e a correção é de uma linha — deixá-la para depois manteria o código na tela de quem audita.
    "OCUPACAO_APURAR": "Apuração de ocupação de vagas",
    # A vaga acrescida depois da publicação e o ato que a desfaz (097).
    "OCUPACAO_ACRESCENTAR_VAGAS": "Acréscimo de vagas depois da publicação",
    "OCUPACAO_DESFAZER_ACRESCIMO": "Desfazimento de vaga acrescida",
    # A vaga não preenchida e o desfazimento dela (155, FR-6341).
    "OCUPACAO_DECLARAR_NAO_PREENCHIDA": "Declaração de vaga não preenchida",
    "OCUPACAO_DESFAZER_NAO_PREENCHIDA": "Desfazimento de declaração de vaga não preenchida",
    "OCUPACAO_DESFAZIMENTO_IMPEDIDO": "Pedido de desfazimento recusado por pessoa chamada",
    # **As quatro frases dizem o ato praticado, e não o nome da função** (`FR-296`). "Convocação
    # praticada" é o que aconteceu; `CONVOCACAO_CONVOCAR` é como o sistema o chama internamente, e
    # quem audita não tem por que aprender esse vocabulário.
    "CONVOCACAO_CONVOCAR": "Convocação praticada",
    "CONVOCACAO_DESFECHAR": "Desfecho de convocação registrado",
    # A renúncia da própria pessoa e a decisão sobre ela (208, FR-11270). O registro é um desfecho.
    "CONVOCACAO_RENUNCIAR": "Renúncia à vaga confirmada pela pessoa convocada",
    "CONVOCACAO_RENUNCIA_SEM_EFEITO": "Renúncia à vaga tornada sem efeito",
    # A releitura do não atendimento (212, FR-11606).
    "CONVOCACAO_NAO_ATENDIMENTO_SEM_EFEITO": "Não atendimento tornado sem efeito",
    "CONVOCACAO_NAO_ATENDIMENTO_CONFIRMADO": "Não atendimento relido e mantido",
    # O que a comissão diz a quem teve a vaga confirmada (241, FR-14310).
    "CONVOCACAO_DEPOIS_DA_VAGA": "Texto para depois da vaga confirmada publicado ou retirado",
    "CONVOCACAO_COMUNICAR": "Comunicação de convocação emitida",
    "CONVOCACAO_ATESTAR": "Atestado de fato externo registrado",
    # A leitura do candidato (`FR-288b`). Entra na mesma trilha porque a pergunta que ela responde
    # — *"a pessoa teve como saber?"* — é feita por quem responde por todo o resto do certame.
    "CONVOCACAO_LER": "Convocação lida pela pessoa convocada",
    # Os documentos da convocação (115, FR-3603, FR-3604): quem apresentou, quem conferiu, quem foi
    # alocado à conferência, e quem abriu — o documento, a página dos documentos e o dossiê.
    "CONVOCACAO_APRESENTAR": "Documento apresentado na convocação",
    "CONVOCACAO_CONFERIR": "Documento da convocação conferido",
    "CONVOCACAO_RECEBER": "Recebimento presencial de documentos registrado",
    "CONVOCACAO_ALOCAR_CONFERENCIA": "Membro alocado à conferência dos documentos",
    "CONVOCACAO_REVOGAR_ALOCACAO": "Alocação à conferência dos documentos revogada",
    "CONSULTAR_DOCUMENTO_DA_CONVOCACAO": "Consulta a documento apresentado na convocação",
    "CONSULTAR_REQUERIMENTO_PARA_ASSINAR": "Consulta ao Requerimento para o responsável assinar",
    "CONSULTAR_DOCUMENTOS_DA_CONVOCACAO": "Consulta aos documentos de uma convocação",
    "CONSULTAR_DOSSIE": "Consulta ao dossiê da inscrição",
    # A conferência de identidade (180, D-002): quem viu o CPF completo e a data de nascimento de
    # uma inscrição, e por quê. O motivo vai na frase; os valores, nunca (FR-8316).
    "CONFERIR_IDENTIDADE": "Conferência de identidade de inscrição",
    # O envio do Requerimento de Matrícula (029). Mesma trilha, pela razão de sempre: quem responde
    # *"o que esta pessoa declarou, e sob qual declaração?"* lê a mesma tela de quem investiga uma
    # publicação. **As duas frases dizem o ato, e não o nome da função** (`FR-296`).
    "REQUERIMENTO_ENVIAR": "Requerimento de Matrícula enviado",
    "REQUERIMENTO_SUCEDER": "Requerimento de Matrícula atualizado por sucessão",
    # A instrução do recurso e o acesso que ela concede (036, `FR-533`, `FR-534`). **São duas
    # entradas porque são duas perguntas**: saber que a prova foi anexada não responde quem a viu, e
    # é a segunda que torna o acesso defensável. As frases dizem o ato praticado, e não o nome da
    # função, como as quatro da `019`.
    "RECURSO_INSTRUIR": "Instrução do recurso praticada",
    "RECURSO_INSTRUCAO_ACESSAR": "Acesso ao que foi instruído no recurso",
    # A leitura do recurso por quem instrui, na tela própria da instrução (197, FR-9958).
    "RECURSO_INSTRUCAO_LER": "Leitura do recurso para instruir",
    # **A interposição passou a ter rótulo porque passou a ser exibida** (036). Ela sempre foi
    # registrada, sob o identificador da peça; o que mudou é que a trilha do Edital agora reúne os
    # recursos **instruídos**, para que o acesso concedido por instrução tenha onde ser lido — e a
    # peça veio junto. Sem esta linha a tela exibiria `recurso:interpor` cru a quem pergunta quem
    # leu o quê, que é o defeito que a `019` já corrigira para a apuração de ocupação.
    #
    # `recurso:admitir` e `recurso:julgar` continuam **sem** rótulo aqui, e a ausência é coerente:
    # eles são auditados sob o juízo e sob a decisão, que esta tela não reúne. Rótulo para o que não
    # se exibe seria promessa de uma tela que não existe.
    "recurso:interpor": "Recurso interposto",
    # O registro de Unidades e as autoridades da unidade (060). A sincronização registra sob o ator
    # `implantacao`; a manutenção das autoridades, sob quem a fez na tela. Os detalhes — antes e
    # depois — vão em `detalhe`, e o rótulo diz só o que aconteceu.
    "REGISTRAR_UNIDADE": "Registro da unidade",
    "ALTERAR_UNIDADE": "Alteração da unidade",
    "CADASTRAR_AUTORIDADE": "Cadastro de autoridade",
    "CORRIGIR_AUTORIDADE": "Correção de autoridade",
    "ENCERRAR_AUTORIDADE": "Encerramento de autoridade",
    # Os demais atos administrativos da unidade, que só a trilha da unidade mostra (108, `FR-3165`):
    # a exclusão dos registros do piloto (071), os avisos aos candidatos (066) e os acessos (106).
    # O modelo de aviso tem uma operação só para os quatro atos, e a trilha da unidade a nomeia pela
    # situação; esta entrada é a de quem a encontrar fora dela.
    "EXCLUIR_REGISTROS_DO_PILOTO": "Exclusão dos registros do piloto do assistente",
    # A habilitação do assistente (170): o piloto, no escopo institucional, e a página pública de um
    # Edital, na trilha da unidade dele.
    "HABILITAR_ASSISTENTE": "Habilitação do assistente do Edital",
    "DESABILITAR_ASSISTENTE": "Desabilitação do assistente do Edital",
    # O diagnóstico do ambiente (224), no escopo institucional: os três gestos da página. As chaves
    # são as do app `diagnostico`, escritas por extenso — este módulo não o importa, porque o
    # diagnóstico é ponta (`tests/test_diagnostico_e_ponta.py`).
    "ambiente.verificacao_pedida": "Verificação completa do ambiente, pedida pela página",
    "ambiente.mensagem_de_teste": "Mensagem de teste do ambiente",
    "ambiente.recebimento_informado": "Recebimento da mensagem de teste informado",
    "AVISO_MODELO": "Alteração de modelo de aviso",
    "AVISO_CONFIRMAR": "Confirmação de aviso aos candidatos",
    "AVISO_INTERROMPER": "Interrupção de aviso aos candidatos",
    # O aviso de pendência documental (134): o gesto de quem confere e cada resultado do despacho.
    "AVISO_PENDENCIAS": "Aviso de pendência documental às pessoas convocadas",
    "AVISO_PENDENCIA_ENVIO": "Resultado do envio de aviso de pendência documental",
    # O lembrete que o despacho gera sozinho (213, FR-11709).
    "AVISO_LEMBRETE": "Lembrete automático da convocação",
    "AVISO_SEM_CONEXAO": "Aviso à espera: sem conexão com o servidor de correio",
    # Cada tentativa da confirmação da inscrição por e-mail (181, FR-8358). "Enviada" quer dizer
    # aceita pelo servidor de correio, e não recebida (FR-8359): o rótulo diz tentativa, e não
    # entrega.
    "CONFIRMAR_POR_EMAIL": "Tentativa da confirmação da inscrição por e-mail",
    # A conta do candidato (010, 235). Os eventos têm escopo vazio e não chegam a trilha nenhuma da
    # gestão; quem os lê é o Apoio ao atendimento.
    "ASSOCIAR_CREDENCIAL": "Acréscimo de um e-mail à conta",
    "REMOVER_CREDENCIAL": "Remoção de um e-mail da conta",
    "TROCAR_EMAIL_PRINCIPAL": "Troca do e-mail principal",
    "ALTERAR_CADASTRO": "Alteração do cadastro",
    "RECONCILIAR_CONTA": "Ligação de um e-mail à conta anterior",
    "RETOMAR_CONTA": "Retomada da conta anterior",
    # A recuperação de quem perdeu todos os e-mails (237). Os três primeiros são da equipe, e têm o
    # escopo dela; o último é da titular.
    "RECUPERACAO_PEDIR": "Pedido de recuperação de acesso de candidato",
    "RECUPERACAO_APROVAR": "Aprovação de recuperação de acesso de candidato",
    "RECUPERACAO_ENCERRAR": "Encerramento de recuperação de acesso de candidato",
    "RECUPERACAO_REQUERIMENTO_ABRIR": "Abertura do requerimento de recuperação de acesso",
    "RECUPERACAO_REQUERIMENTO_FALHA": "Requerimento de recuperação de acesso que não abriu",
    "RECUPERAR_ACESSO": "Recuperação do acesso pela titular",
    "ACESSO_CONCEDER": "Concessão de acesso",
    "ACESSO_REVOGAR": "Revogação de acesso",
    # Quem acompanha as inscrições de um Edital (233, FR-13509). Escritas, porque a central é ponta.
    "acompanhamento.convidar": "Convite para acompanhar as inscrições",
    "acompanhamento.retirar": "Retirada de acesso ao acompanhamento das inscrições",
    # O link com que uma TV abre a central de captação (234).
    "televisao.criar": "Criação do link de uma TV para a central de captação",
    "televisao.trocar": "Troca do link de uma TV da central de captação",
    "televisao.retirar": "Retirada do link de uma TV da central de captação",
    # A entrega documental à formalização (117, FR-3699): a definição, a designação, a consulta e o
    # download de cada documento, a verificação, o pacote e as recusas. Os rótulos moram no
    # vocabulário da feature, e dizem só o que o GPS fez — nenhum diz obtido, encaminhado ou
    # recebido.
    **ROTULOS_DA_FORMALIZACAO,
    **ROTULOS_DA_AGENDA,
    **ROTULOS_DA_PROGRAMACAO,
}
AGREGADOS = {
    "ProcessoSeletivo": "Processo Seletivo",
    "Edital": "Edital",
    "Retificacao": "Retificação",
    "Inscricao": "Inscrição",
    "MembroComissao": "Membro da comissão",
    "AlocacaoEtapa": "Alocação em Etapa",
    "Atribuicao": "Atribuição de avaliação",
    "Avaliacao": "Avaliação",
    "Impedimento": "Impedimento",
    "ApuracaoDeOcupacao": "Apuração de ocupação",
    "AcrescimoDeVagas": "Vaga acrescida",
    "Convocacao": "Convocação",
    "DesfechoDaConvocacao": "Desfecho de convocação",
    "RenunciaAVaga": "Renúncia à vaga",
    "RenunciaSemEfeito": "Renúncia à vaga sem efeito",
    "RevisaoDoNaoAtendimento": "Revisão de não atendimento",
    "ComunicacaoEmitida": "Comunicação de convocação",
    "AtestadoDeFatoExterno": "Atestado de fato externo",
    "ApresentacaoDeDocumento": "Documento apresentado na convocação",
    "ConferenciaDeDocumento": "Conferência de documento da convocação",
    "AlocacaoAConferencia": "Alocação à conferência dos documentos",
    "AtoDeInstrucao": "Ato de instrução do recurso",
    "Recurso": "Recurso",
    # Os comunicados do Edital (192, T-013).
    "Comunicado": "Comunicado na página do Edital",
    "RascunhoDeComunicado": "Rascunho de comunicado",
}

# Os sete atos de FR-052, na ordem do percurso. É esta lista que a tela oferece como filtro.
OPERACOES_DA_AVALIACAO = (
    "AVALIACAO_ATRIBUIR",
    "AVALIACAO_ATRIBUICAO_REMOVER",
    "CONSULTAR_DOCUMENTO",
    # A abertura do vídeo pela comissão, sob a Atribuição, como a consulta ao documento (166).
    "VISUALIZAR_VIDEO_DA_VERIFICACAO",
    "VIDEO_DA_VERIFICACAO_INTEGRIDADE",
    "AVALIACAO_GRAVAR",
    "AVALIACAO_CONCLUIR",
    "AVALIACAO_REABRIR",
    "AVALIACAO_IMPEDIR",
)


@require_http_methods(["GET"])
def auditoria(request, edital_id):
    """Trilha do Edital e de suas Retificações (US6 da 002)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    require_permission(ator, "auditoria:consultar")

    registros, proximo = auditoria_selectors.trilha_do_edital(
        actor=ator,
        edital=edital,
        cursor=request.GET.get("cursor"),
        limit=auditoria_selectors.parse_limit(request.GET.get("limit")),
    )
    return render(
        request,
        "interface/auditoria.html",
        {
            "edital": edital,
            "registros": [
                {
                    "quando": registro.occurred_at,
                    "ator": registro.actor_subject,
                    "operacao": OPERACOES.get(registro.operation, registro.operation),
                    "agregado": AGREGADOS.get(registro.aggregate_type, registro.aggregate_type),
                    "de": registro.previous_state,
                    "para": registro.new_state,
                    "motivo": _motivo_legivel(registro),
                    "correlacao": registro.correlation_id,
                }
                for registro in registros
            ],
            "proximo_cursor": proximo,
        },
    )


def _processo_do_ator(ator, processo_id):
    processo = (
        ProcessoSeletivo.objects.filter(pk=processo_id, institution_scope=ator.institution_scope)
        .prefetch_related("editais")
        .first()
    )
    if processo is None:
        raise Http404
    return processo


def _editais_conhecidos_do_processo(ator, processo):
    """Os Editais do Processo que a pessoa sabe que existem (112, FR-3513)."""
    return list(
        leitura_do_nao_publicado.editais_conhecidos(ator, processo.editais.all()).order_by(
            "year", "number"
        )
    )


@require_http_methods(["GET"])
def processo_detalhe(request, processo_id):
    """Situação do Processo, seus Editais, os atos do ciclo de vida — e onde cada Edital está.

    **O guia deixava de conduzir no instante da publicação** (`038`, `FR-556`). Publicado o Edital,
    esta página listava Editais e oferecia encerrar ou cancelar — justamente quando há inscrição
    chegando, comissão a compor e avaliação a organizar. O que faltava não era cálculo: o pulso e a
    Atenção já existiam, a uma tela de distância, e ninguém os reunia aqui.

    **Lidos, e nunca recalculados** (`FR-557`). São as mesmas duas funções que a Supervisão chama, e
    é por isso que as duas telas não podem divergir: não há segundo cálculo a divergir. Uma cópia
    das derivações aqui seria a segunda verdade que esta série passou a semana removendo.

    **Quem alcança o Processo lê o estado** (`FR-556`, e o caso-limite da spec: *"lê o estado e não
    recebe caminho algum"*). O Pulso é agregado — quanto chegou, quando encerra —, não carrega
    destino nem dado pessoal, e esta página já diz que o Processo existe, quais são os Editais dele
    e em que situação estão. Condicioná-lo à porta da Supervisão tirava dessas pessoas exatamente o
    estado que o requisito manda mostrar.

    **A porta continua existindo, e é por sinal.** `alcance` decide espécie a espécie (`FR-004`), e
    o que carrega destino é o sinal. Quem não alcança **nenhuma** espécie não recebe a região da
    Atenção: dizer-lhe *"nenhuma condição de atenção"* afirmaria que não há nada quando o que há é
    coisa que ela não pode ver — que é a supressão silenciosa virada do avesso.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    processo = _processo_do_ator(ator, processo_id)
    # Lido uma vez e passado adiante: `pode_gerir_comissao` consulta a comissão, e recalculá-lo
    # dentro de `sinais` custaria a mesma leitura duas vezes.
    alcancadas = supervisao_do_processo.alcance(ator, processo)
    alguma = any(alcancadas.values())
    editais = _editais_conhecidos_do_processo(ator, processo)
    pulso = supervisao_do_processo.pulso(processo, editais=editais)
    sinais = supervisao_do_processo.sinais(processo, ator, alcancadas=alcancadas) if alguma else ()
    pendentes = pending_editais(processo, editais)
    atos = list(atos_processo.disponiveis(processo, ator))
    # **Um Processo reúne Editais, e o painel só sabia mostrar o primeiro.** O modelo sempre
    # admitiu mais de um, e `add_edital` já servia à API. Processo em estado final não recebe a
    # porta: `ensure_processo_accepts_changes` recusaria, e oferecer o botão convidaria a um ato que
    # será recusado.
    pode_criar_edital = ator.can("edital:criar") and processo.status not in PROCESSO_FINAL
    # As duas telas da comissão exigem gerir (011, FR-016): a oferta é a mesma decisão que a view de
    # destino toma.
    gere_a_comissao = pode_gerir_comissao(ator, processo) is not None
    primeiro_em_elaboracao = next(
        (edital for edital in editais if edital.status == Edital.Status.EM_ELABORACAO), None
    )
    # Criado o Processo, o próximo passo é elaborar o Edital: o primeiro em elaboração, para quem
    # elabora. Para quem **gere** e não elabora, a mesma pergunta pelo outro lado — "Aguardando quem
    # elabora" separa "não há o que fazer" de "não há o que **você** faça agora". Só para quem gere
    # (147, FR-5304, D-005): a quem só avalia, julga ou divulga, a frase ocupava o lugar do trabalho
    # dele com o de outro papel.
    elaboravel = primeiro_em_elaboracao if ator.can("edital:elaborar") else None
    aguardando = (
        primeiro_em_elaboracao
        if not ator.can("edital:elaborar") and (pode_criar_edital or gere_a_comissao)
        else None
    )
    # A página inteira reagrupada por Edital (147): nenhum número calculado aqui.
    pagina = pagina_do_processo.compor(
        processo=processo,
        ator=ator,
        editais=editais,
        pulso=pulso,
        sinais=sinais,
        atos=atos,
        pendentes=pendentes,
        elaboravel=elaboravel,
    )
    # Quem leva cada Edital até a publicação e o que falta (260, 261), para quem conduz. Na
    # demonstração não há vínculo, e a leitura diria que ninguém pode: ali fica a frase de antes.
    orientacoes = []
    if (
        processo.status not in PROCESSO_FINAL
        and (pode_criar_edital or gere_a_comissao)
        and identidade.resolucao_institucional(request).pessoa is not None
    ):
        orientacoes = equipe_do_processo.orientacoes(
            processo,
            editais,
            da_pessoa=[
                objeto.edital.id
                for linha in pagina.linhas
                for objeto in linha.meus
                if objeto.natureza == "edital"
            ],
        )
    return render(
        request,
        "interface/processo_detalhe.html",
        {
            "processo": processo,
            # As mesmas chamadas da Supervisão — lidas, nunca recalculadas (038, FR-557).
            "pulso": pulso,
            "atencao_visivel": alguma,
            # A linha de ausência sai do mesmo `alcancadas` que decide a região (045, `FR-730`):
            # global só para quem alcança o catálogo inteiro, relativa para quem alcança parte.
            "ausencia": supervisao_do_processo.frase_de_ausencia(alcancadas),
            "sinais": sinais,
            "editais": editais,
            "pendentes": pendentes,
            "pode_criar_edital": pode_criar_edital,
            "pode_auditar": ator.can("auditoria:consultar"),
            "pode_gerir_comissao": gere_a_comissao,
            # O próximo passo de Minhas atividades (196, linha 8), dito também aqui: a página
            # respondia "nenhuma ação sua" a quem tinha a comissão por constituir (248, FR-15112).
            "constituir_comissao": (
                processo.status == ProcessoSeletivo.Status.ATIVO
                and ator.can(PERMISSAO_SISTEMICA)
                and not comissao_selectors.tem_presidente(processo)
            ),
            "elaboravel": elaboravel,
            "aguardando_elaboracao": aguardando,
            "orientacoes": orientacoes,
            # A quem pedir, só quando há o que pedir agora.
            "administram": (
                quem_administra_os_acessos(processo.institution_scope)
                if any(dita["falta"] for dita in orientacoes)
                else []
            ),
            "pode_conceder": ator.can(GERIR_ACESSOS),
            "pagina": pagina,
        },
    )


@require_http_methods(["GET"])
def supervisao(request, processo_id):
    """O Pulso e a Atenção do Processo, numa leitura só (022, FR-001).

    **A porta é a mesma da página do Processo** — presidência deste Processo ou a permissão
    sistêmica de gerir comissão, cada uma suficiente sozinha (FR-002). Tudo o que o ator não
    alcança responde a mesma coisa que um Processo inexistente responderia: distinguir "não existe"
    de "você não pode" diria a quem não alcança que o Processo existe (FR-003, SC-012).

    Nada aqui grava: a resposta é idempotente e não gera trilha. Ler um agregado do próprio
    Processo que se preside não é ato sensível, e nenhuma tela de leitura existente registra.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    processo = _processo_do_ator(ator, processo_id)
    if supervisao_do_processo.pode_supervisionar(ator, processo) is None:
        raise Http404
    # Lido uma vez: é dele que saem os sinais **e** a linha de ausência, e as duas coisas não
    # podem consultar alcances diferentes (045, `FR-730`).
    alcancadas = supervisao_do_processo.alcance(ator, processo)
    return render(
        request,
        "interface/supervisao.html",
        {
            "processo": processo,
            "pulso": supervisao_do_processo.pulso(processo),
            # Os sinais recebem o ator, e o Pulso não: a supressão por alcance é **por sinal**,
            # porque é o sinal que tem destino (FR-004, FR-004a).
            "sinais": supervisao_do_processo.sinais(processo, ator, alcancadas=alcancadas),
            # A Supervisão só abre para a gestão, e a gestão sozinha **não** alcança o catálogo
            # inteiro — recursos e divulgação têm porta própria. Aqui a frase global é de quem
            # acumula papéis, e é o comportamento certo.
            "ausencia": supervisao_do_processo.frase_de_ausencia(alcancadas),
        },
    )


@require_http_methods(["GET", "POST"])
def praticar_ato_processo(request, processo_id, acao):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    processo = _processo_do_ator(ator, processo_id)
    ato = atos_processo.ATOS.get(acao)
    if ato is None:
        raise Http404

    contexto = {
        "processo": processo,
        "ato": ato,
        "chave_idempotencia": request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
    }
    motivo = (request.POST.get("motivo") or "").strip()
    if ato.chave == "encerrar":
        # Só no encerrar o motivo volta ao formulário: a renovação devolve a tela sem que o gestor
        # tenha errado, e perder o texto dele ali seria castigo. Ativar e cancelar ficam como eram
        # (FR-4364 da `130`).
        contexto["motivo"] = motivo
    _situacao_do_ato_processo(contexto, processo, ator, ato)
    if request.method == "GET":
        return render(request, "interface/processo_confirmar.html", contexto)

    advertencia = contexto.get("advertencia")
    if advertencia is not None and (
        request.POST.get("resumo_das_providencias") != advertencia.resumo
    ):
        # **A lista mudou desde que a tela abriu** (130, FR-4365, D-005): a confirmação volta com a
        # lista de agora, sem chamar o comando — e por isso sem reservar a chave de idempotência. É
        # renovação, e não impedimento: confirmada de novo diante dela, encerra (FR-4366). Fica a
        # janela entre esta releitura e a trava do comando, em que uma mudança não é vista.
        contexto["renovada"] = True
        return render(request, "interface/processo_confirmar.html", contexto, status=409)

    if not motivo:
        # A lista já foi lida neste pedido, logo acima: a tela volta com a de agora, sem relê-la.
        contexto["erro"] = f"{ato.rotulo_motivo} é obrigatório."
        return render(request, "interface/processo_confirmar.html", contexto, status=422)

    try:
        ato.command(
            actor=ator,
            processo_id=processo.id,
            expected_revision=processo.revision,
            reason=motivo,
            idempotency_key=request.POST.get("chave_idempotencia", ""),
            correlation_id=request.correlation_id,
        )
    except DomainError as exc:
        contexto["erro"] = exc.detail
        if ato.chave == "encerrar":
            # **A situação de agora, e não a da abertura** (FR-4360 da `130`): o comando recusou,
            # e o que mudou pode ser o próprio Processo. A advertência só volta se a tela ainda
            # oferece o Confirmar.
            processo.refresh_from_db()
            _situacao_do_ato_processo(contexto, processo, ator, ato)
        else:
            contexto["pendentes"] = _pendentes_do_ato(processo, ator, ato)
        return render(request, "interface/processo_confirmar.html", contexto, status=exc.status)
    return redirect(f"{reverse('interface:processo-detalhe', args=[processo.id])}?ato={ato.chave}")


def _pendentes_do_ato(processo, ator, ato):
    """Os Editais que impedem o ato, dos que a pessoa conhece (112): a confirmação abre a toda a
    unidade. Quem pratica o ato conhece todos, e para ele a lista é a do comando."""
    if not ato.depende_dos_editais:
        return []
    return pending_editais(processo, _editais_conhecidos_do_processo(ator, processo))


def _situacao_do_ato_processo(contexto, processo, ator, ato):
    """O que a confirmação do ato do Processo diz antes da tentativa.

    FR-018 da `002`: o que impede é mostrado antes, com caminho para cada pendência. No encerrar, e
    só quando a tela oferece o Confirmar, as providências em aberto dos Editais finais (130,
    FR-4357): com recusa certa a leitura não decide nada, e as contagens não são de quem não pode
    praticar o ato (D-004 da `130`).
    """
    pendentes = _pendentes_do_ato(processo, ator, ato)
    impedimento = atos_processo.impedimento(processo, ator, ato)
    recusa_certa = bool(impedimento) or bool(pendentes)
    contexto.update(pendentes=pendentes, impedimento=impedimento, recusa_certa=recusa_certa)
    contexto.pop("advertencia", None)
    if ato.chave == "encerrar" and not recusa_certa:
        # Um instante só para todos os Editais (FR-4361), e o bloco se fecha aqui: o comando abre a
        # transação dele, com as travas, e dentro de um `REPEATABLE READ` leria o retrato do início.
        with relatorio_do_edital.leitura_consistente():
            advertencia = encerramento.do_processo(processo, ator, agora=timezone.now())
        contexto["advertencia"] = advertencia
        # O que se deve a quem recorreu esconde o Confirmar, como no Edital (256, FR-16000).
        contexto["recusa_certa"] = bool(advertencia.impedimentos)


@require_http_methods(["GET"])
def inscricoes_recebidas(request, edital_id):
    """`Inscrições` no contexto do Edital (US6 da 009, FR-066, FR-067).

    A tela que substitui a planilha: quantas chegaram, de quem, para qual Perfil, e quantos
    documentos vieram dos que aquela inscrição exige. Nada de avaliação — a `009` termina em
    "recebido e consultável", e a próxima jornada é que transforma isso em avaliável.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    busca = (request.GET.get("busca") or "").strip()
    perfil = request.GET.get("perfil") or ""
    modalidade = request.GET.get("modalidade") or ""
    # Recebido é o que foi entregue. O rascunho continua na tela — em seção própria e sob o nome do
    # que é —, mas fora do total: contá-lo diria à gestão que recebeu inscrição que ninguém enviou.
    contexto = consulta_de_inscricoes(
        actor=ator,
        edital_id=edital_id,
        pagina=request.GET.get("pagina") or 1,
        pagina_rascunhos=request.GET.get("rascunhos") or 1,
        pagina_canceladas=request.GET.get("canceladas") or 1,
        busca=busca or None,
        perfil=perfil or None,
        modalidade=modalidade or None,
    )
    # O filtro viaja em todo link da tela — nas duas paginações e em cada cartão de Perfil. Montá-lo
    # uma vez evita a cadeia de `{% if %}` repetida por link, que foi como o cartão acabou perdendo
    # a busca que o formulário preservava.
    filtro = _querystring(busca=busca, perfil=perfil, modalidade=modalidade)
    return marcar_como_privada(
        render(
            request,
            "interface/inscricoes.html",
            {
                **contexto,
                "busca": busca,
                "perfil": perfil,
                "modalidade": modalidade,
                "filtrando": bool(busca or perfil or modalidade),
                "pode_ver_publicacoes": acoes.pode_consultar_a_divulgacao(ator),
                "filtro": filtro,
                # Sem o Perfil, para que o cartão possa trocá-lo sem descartar a busca. A
                # concorrência sai junto: ela é do Perfil que se deixa (225, FR-12762).
                "filtro_sem_perfil": _querystring(busca=busca),
                # A posição das outras seções, para que paginar uma não devolva as outras ao
                # começo. Três desde a 190, com as canceladas pela titular.
                "pagina_da_irma": _querystring(
                    pagina=contexto["pagina_recebidas"].number,
                    canceladas=contexto["pagina_canceladas"].number,
                ),
                "rascunhos_da_irma": _querystring(
                    rascunhos=contexto["pagina_rascunhos"].number,
                    canceladas=contexto["pagina_canceladas"].number,
                ),
                "canceladas_da_irma": _querystring(
                    pagina=contexto["pagina_recebidas"].number,
                    rascunhos=contexto["pagina_rascunhos"].number,
                ),
            },
        )
    )


def _querystring(**parametros):
    """Os parâmetros informados, codificados, sem separador nenhum na frente.

    Sem o `&` inicial porque quem monta o link sabe se ele é o primeiro parâmetro ou não, e um
    separador embutido produziria `?&busca=…` nos links que começam por ele. Devolve `""` quando
    não há nada a dizer. Página 1 não entra: é o padrão, e carregá-la só alongaria a URL.
    """
    presentes = {chave: valor for chave, valor in parametros.items() if valor not in (None, "", 1)}
    return urlencode(presentes) if presentes else ""


# ---------------------------------------------------------------------------
# A exportação de matrículas (031). Duas metades numa rota só: o GET escolhe a população e **lê as
# lacunas antes do download** (`UX-060`), e o POST gera o arquivo. Depois do download ninguém lê o
# resumo, e é por isso que ele não pode vir junto.
#
# **É aqui que `interface` passa a conhecer `matriculas`, e é a única porta.** O app é a ponta da
# leitura e ninguém o importa — `tests/test_matriculas_e_ponta.py` prende isso, com esta view como a
# exceção nomeada: `interface` é o canal do ator, e nenhum app de domínio a importa de volta, de
# modo que o ciclo continua impossível.
# ---------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def exportar_matriculas(request, edital_id):
    """A tela que gera o arquivo de importação do Registro Acadêmico (031, `US1`, `US2`).

    **A recusa mora na aplicação, e a tela apenas a antecipa** (Princípio IV). Quem colar o endereço
    direto, sem a permissão própria, encontra a mesma recusa que o menu esconde — e quem não tem o
    Edital no escopo recebe 404, indistinguível de inexistente.
    """
    from processo_seletivo.matriculas.application import exportar as exportacao
    from processo_seletivo.matriculas.application import populacao as populacoes
    from processo_seletivo.matriculas.domain import nomes as nomes_da_exportacao

    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    # 403 quando falta a permissão própria, e a página de recusa diz qual é. Esconder a tela com um
    # 404 aqui confundiria *"você não pode"* com *"isto não existe"* — e a primeira é acionável.
    require_permission(ator, nomes_da_exportacao.EXPORTAR)

    dados = request.POST if request.method == "POST" else request.GET
    escolha = (dados.get("populacao") or "").strip()
    especie, _, referencia = escolha.partition(":")
    contexto = {
        "processo": edital.processo,
        "edital": edital,
        "populacoes": populacoes.opcoes(edital),
        "escolha": escolha,
    }
    if not escolha:
        return marcar_como_privada(render(request, "interface/matriculas.html", contexto))
    try:
        if request.method == "POST":
            arquivo = exportacao.gerar(
                ator=ator,
                edital=edital,
                especie=especie,
                referencia=referencia,
                # **A assinatura do que a pessoa conferiu** (`UX-060`). Ela viaja num campo oculto
                # da prévia; quem chega por `POST` sem passar por lá não a tem, e quem passou por
                # uma prévia que envelheceu tem a errada. Os dois são recusados pelo comando.
                confirmacao_do_resumo=request.POST.get("confirmacao_do_resumo", ""),
            )
            resposta = HttpResponse(
                arquivo.conteudo, content_type=nomes_da_exportacao.TIPO_DO_ARQUIVO
            )
            # `attachment`: o arquivo é para o Registro Acadêmico, e não para ser lido no navegador.
            resposta["Content-Disposition"] = f'attachment; filename="{arquivo.nome}"'
            return marcar_como_privada(resposta)
        composicao = exportacao.compor(
            ator=ator, edital=edital, especie=especie, referencia=referencia
        )
    except DomainError as recusa:
        # **A recusa volta para esta tela, e não para a página genérica** (`UX-061`): quem conduz
        # precisa ler quem falta com a escolha ainda à vista, para cobrar a pessoa ou trocar de
        # população sem refazer o caminho.
        contexto["erro"] = recusa.detail
        return marcar_como_privada(
            render(request, "interface/matriculas.html", contexto, status=recusa.status)
        )
    # **A prévia que nomeia pessoas é acesso a dado sensível, e fica registrada** (Princípio III).
    # Ela diz *"fulana declarou Indígena"* — cor/raça, nominalmente —, e a `GeracaoDeArquivo` não a
    # alcança de propósito: aquele registro é do **arquivo**, e a prévia não gera arquivo nenhum.
    # Sem esta linha, a leitura mais sensível desta tela seria a única que não deixa rastro.
    #
    # **O registro referencia e não copia**: ator, Edital, população e instante. Uma trilha que
    # repetisse a declaração multiplicaria a superfície em vez de protegê-la (`FR-401` da `029`).
    if composicao.nomeia_pessoas:
        record_event(
            actor=ator,
            permission=nomes_da_exportacao.EXPORTAR,
            operation=nomes_da_exportacao.OPERACAO_PREVIA,
            aggregate=edital,
            now=timezone.now(),
            correlation_id=request.correlation_id,
            reason=f"prévia de exportação: {composicao.populacao.rotulo}; "
            f"{composicao.quantidade} linha(s)",
            new_state=edital.status,
            new_revision=None,
        )
    contexto.update(
        {
            "composicao": composicao,
            "populacao": composicao.populacao,
            "relatorio": composicao.relatorio,
        }
    )
    return marcar_como_privada(render(request, "interface/matriculas.html", contexto))


@require_http_methods(["GET"])
def inscricao_recebida(request, inscricao_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    contexto = inscricao_para_consulta(actor=ator, inscricao_id=inscricao_id)
    _registrar_consulta_ao_dossie(ator, inscricao_id, request)
    contexto["conta_no_apoio"] = _conta_no_apoio(ator, contexto["inscricao"])
    return marcar_como_privada(render(request, "interface/inscricao_detalhe.html", contexto))


def _conta_no_apoio(ator, inscricao):
    """A conta de quem se inscreveu, a quem pode consultá-la no Apoio ao atendimento (236)."""
    from processo_seletivo.identidade.models import CandidateIdentity

    if not ator.can("apoio:consultar"):
        return None
    return (
        CandidateIdentity.objects.filter(subject=inscricao.identity_subject)
        .values_list("pk", flat=True)
        .first()
    )


def _registrar_consulta_ao_dossie(ator, inscricao_id, request):
    """Quem abriu o dossiê de quem, e quando — o A-07 da auditoria de 31/10 (115, FR-3604).

    Depois da consulta, e não antes: só registra quem a regra deixou entrar, e a recusa fica com o
    registro de recusa que já existe. Grava o ato, e nada do dossiê: nem dado pessoal, nem o que a
    página mostrou.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    inscricao = Inscricao.objects.filter(pk=inscricao_id).first()
    if inscricao is None:
        return
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=CONSULTAR,
            operation="CONSULTAR_DOSSIE",
            aggregate=inscricao,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=f"Dossiê da inscrição {inscricao.id}.",
            new_state="",
            new_revision=None,
        )


@require_http_methods(["POST"])
def conferir_identidade(request, inscricao_id):
    """O CPF completo e a data de nascimento de uma inscrição enviada, por ato com motivo (180).

    **Só `POST`, e a página que responde não tem endereço próprio.** Um `GET` deixaria a revelação
    no histórico do navegador e repetível por um clique; o `POST` com CSRF obriga o gesto, e cada
    gesto é uma conferência na trilha. Atualizar a página reenvia o formulário, e o navegador avisa.

    **Sem motivo, volta o dossiê com a recusa, e nada é revelado** (FR-8315). A porta já passou
    quando a recusa do motivo chega — `identidade_para_conferencia` confere permissão e escopo
    antes —, e por isso reabrir o dossiê aqui não mostra nada a quem não o abriria.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        contexto = identidade_para_conferencia(
            actor=ator,
            inscricao_id=inscricao_id,
            motivo=request.POST.get("motivo"),
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as exc:
        if exc.code != "reason_required":
            raise
        contexto = inscricao_para_consulta(actor=ator, inscricao_id=inscricao_id)
        # O dossiê voltou à tela, e a abertura dele deixa rastro como qualquer outra (115, FR-3604).
        _registrar_consulta_ao_dossie(ator, inscricao_id, request)
        contexto["recusa_da_conferencia"] = exc.detail
        contexto["conta_no_apoio"] = _conta_no_apoio(ator, contexto["inscricao"])
        return marcar_como_privada(
            render(request, "interface/inscricao_detalhe.html", contexto, status=422)
        )
    return marcar_como_privada(
        render(request, "interface/conferencia_de_identidade.html", contexto)
    )


@require_http_methods(["GET"])
def documento_da_inscricao(request, inscricao_id, requirement_id):
    """O documento apresentado, conferido **antes** de sair um byte (FR-053a, FR-069).

    A conferência não pode acontecer durante o streaming: uma vez enviados, os bytes não voltam, e
    descobrir a divergência no meio do arquivo deixaria a pessoa com meio documento e nenhuma
    explicação. Ler para conferir e depois servir custa uma leitura a mais por consulta — o preço
    de poder afirmar que o que a comissão abriu é o que o candidato enviou.

    `inline` para ver; `?baixar=1` para guardar. Baixar é ação secundária e individual: não existe
    download em lote, porque é dele que a feature existe para tirar a equipe (FR-069, FR-084).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    documento = documento_para_consulta(
        actor=ator, inscricao_id=inscricao_id, requirement_id=requirement_id
    )
    # Uma passagem só: a cópia é conferida e é **ela** que vai para a resposta. Conferir o
    # arquivo e depois reabri-lo pelo caminho deixaria uma janela entre as duas leituras — e uma
    # verificação que aprova um conteúdo e serve outro é pior do que verificação nenhuma, porque
    # produz a afirmação de integridade que ninguém checou.
    try:
        copia, calculado = copia_verificada(documento)
    except ArquivoIndisponivel:
        # O registro antes da recusa, e sem o nome do arquivo (117, FR-3695): é o que distingue o
        # arquivo que sumiu de um erro que ninguém viu.
        _registrar_na_trilha(ator, documento, request, "ARQUIVO_INDISPONIVEL")
        raise
    if calculado != documento.content_hash:
        copia.close()
        _registrar_divergencia(ator, documento, request)
    _registrar_consulta(ator, documento, request)
    return entregar(documento, anexo=bool(request.GET.get("baixar")), verificado=copia)


def _registrar_consulta(ator, documento, request):
    """Quem abriu o documento de quem, e quando (L10 da auditoria de percurso).

    FR-077 audita os atos do candidato e dispensa a consulta pública; sobre a consulta
    **administrativa** a spec é silenciosa, e o silêncio deixava o sistema sem resposta para a
    pergunta que uma auditoria de dados pessoais faz primeiro. Documento de candidato inclui
    autodeclaração étnico-racial: é dado sensível, e acesso a dado sensível deixa rastro.

    Registra a leitura, e não o conteúdo — nem o nome do arquivo, que é do candidato (FR-074). O
    requisito basta para saber o que foi aberto.
    """
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=CONSULTAR,
            operation="CONSULTAR_DOCUMENTO",
            aggregate=documento.inscricao,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=mesa_app.motivo_da_abertura(documento.requirement_id),
        )


def _registrar_divergencia(ator, documento, request):
    _registrar_na_trilha(ator, documento, request, "INTEGRIDADE")
    raise _documento_nao_integro()


def _registrar_na_trilha(ator, documento, request, operacao):
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=CONSULTAR,
            operation=operacao,
            aggregate=documento.inscricao,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=mesa_app.motivo_da_abertura(documento.requirement_id),
        )


def _documento_nao_integro():
    """A recusa da entrega cujo arquivo não confere com o que se recebeu — da gestão (009, 115)."""
    return DomainError(
        "document_integrity_failed",
        "O arquivo guardado não confere com o que foi recebido. O documento não pode ser "
        "apresentado como íntegro; registre a ocorrência e solicite novo envio ao candidato.",
        409,
    )


# ---------------------------------------------------------------------------
# A comissão e a alocação por Etapa (011).
#
# Duas portas, e elas não se misturam: `comissao` e `alocacoes` dependem de **gerir**;
# `minhas_etapas` e `minha_etapa` dependem de **atuar**. A página da Etapa aceita as duas e diz
# por qual delas o ator chegou (D-006).
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# **As bases que as portas da gestão aceitam, nomeadas como a recusa as apresenta** (033).
#
# Ficam aqui, e não na camada de segurança, porque o conjunto aceito é **de quem chama** e não da
# porta: duas portas têm modo, e nelas o conjunto muda conforme a tela (`FR-479`, `FR-489`). O
# mecanismo mora em `seguranca/application`; a composição é de quem pergunta.
#
# A presidência é a única que não nasce de `base_de_permissao`, e a diferença é o ponto da
# `FR-485`: ela **não é papel**, vem da composição da comissão, e nenhum papel a concede. Mandar
# pedir "o papel de presidente" mandaria pedir o que não existe.
# ---------------------------------------------------------------------------

# A base de quem propõe Retificação e a condução dela moraram aqui até a `045`: a Atenção passou a
# dizê-la também, e as duas vivem em `interface/conducao.py`, importadas no topo deste módulo.
# E a de quem compõe (037, `FR-542`). **O percurso da `T011` é que a autorizou a existir**: ele
# reproduziu o Gestor da reauditoria e mediu que o caminho até os Perfis existe, leva à etapa, e
# termina numa tela de leitura — *"Você não tem a permissão `edital:elaborar`"*. O que falta ali é
# a outra metade, e é só ela: **a quem pedir**.
BASE_DE_COMPOR = base_de_permissao("elaborar o Edital")
CONDUCAO_DA_COMPOSICAO = frase_do_aviso((BASE_DE_COMPOR,), acao="A correção", que="a faça")
BASE_DE_AUDITORIA = base_de_permissao("consultar auditoria")
BASE_DE_PUBLICAR_RESULTADO = base_de_permissao("publicar resultado")

# **As duas bases da gestão da comissão mudaram de casa** (036), e a razão é que a interface deixou
# de ser a única a perguntá-las: o ato de instrução do recurso — que é comando, e recusa dentro da
# transação — pergunta a mesma coisa. Definir o par duas vezes criaria a segunda formulação que a
# `FR-486` existe para não haver, e a cópia divergiria na primeira palavra que alguém melhorasse.
#
# O par vive agora junto do predicado que o decide, em `comissoes/domain/autorizacao.py`, e continua
# citável por estes nomes aqui — a composição por ponto de chamada, que é o que a `FR-489` prende,
# não muda: quem escolhe o conjunto continua sendo quem chama.
BASE_DE_GESTAO = BASE_DE_GESTAO_DA_COMISSAO
BASE_DA_PRESIDENCIA = BASE_DA_PRESIDENCIA_DO_PROCESSO
# E o mesmo, acrescido da leitura por auditoria — que serve em **algumas** chamadas, nunca em
# todas. É por isso que são duas constantes e não uma com argumento opcional.
BASES_DA_GESTAO_OU_AUDITORIA = (BASE_DE_GESTAO, BASE_DA_PRESIDENCIA, BASE_DE_AUDITORIA)


def _processo_para_gerir(request, processo_id):
    """Processo, ator e base — com 404 só para o que não existe ou é de outra unidade (D-017).

    **A negativa era 404 para tudo**, e ela confundia duas coisas diferentes. Processo de outro
    escopo institucional é 404 e continua sendo: `_processo_do_ator` filtra por escopo na própria
    consulta, e o ator não deve sequer saber que aquele Processo existe. Falta de base é sobre o
    ator, e responder "não encontrado" fazia a tela mentir sobre por que ela não abre (033,
    `FR-478`).

    A pergunta desta porta é **composta** — a permissão sistêmica de gerir a comissão **ou** a
    presidência deste Processo, cada uma suficiente sozinha —, e é por não haver como recusá-la
    num ponto só que esta porta improvisou o seu próprio `raise Http404`, igual às outras três.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None
    processo = _processo_do_ator(ator, processo_id)
    base = pode_gerir_comissao(ator, processo)
    require_authorization_base(base is not None, bases=BASES_DA_GESTAO_DA_COMISSAO)
    return ator, processo, base


def _etapa_para_distribuir(request, edital_id, etapa_id):
    """Edital, Etapa e ator — ou 404 para tudo que este ator não alcança (FR-044).

    A porta é a de **gestão da comissão**, e não a de atuação: distribuir é ato de quem responde
    pela organização do trabalho, e o guard contextual da 011 continua respondendo por quem
    executa (FR-067).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    # **Duas condições, duas respostas — e elas compartilhavam um `if`** (033, `FR-488`):
    #
    #     if edital is None or pode_gerir_comissao(ator, edital.processo) is None:
    #
    # Enquanto estivessem juntas, trocar o 404 por recusa explicada responderia recusa explicada
    # também para Edital de outra unidade, e isso é vazamento — não melhoria. **Separar veio
    # antes de mudar a gramática**, e não como arrumação: é a ordem que impede o vazamento.
    #
    # A de cima continua sendo 404 e continua sendo indistinguível de objeto inexistente, porque a
    # consulta acima filtra por `institution_scope` (`FR-487`). A de baixo é sobre o ator.
    if edital is None:
        raise Http404
    require_authorization_base(
        pode_gerir_comissao(ator, edital.processo) is not None,
        bases=BASES_DA_GESTAO_DA_COMISSAO,
    )
    try:
        etapa = etapa_vigente(edital, etapa_id)
    except DomainError:
        etapa = None
    if etapa is None:
        raise Http404
    return ator, edital, etapa


@require_http_methods(["GET", "POST"])
def impedimentos(request, edital_id, etapa_id):
    """Registrar impedimento, e ver o que ele já tirou do conjunto (US5 da `012`)."""
    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    erro, confirmacao = None, None
    # Da linha da inscrição, na distribuição, vêm a inscrição e quem a avalia (293, FR-20026). O
    # motivo e a conferência do alcance continuam os mesmos.
    digitado = {
        "inscricao_id": _protocolo_no_edital(edital, request.GET.get("inscricao")),
        "identity_subject": request.GET.get("avaliador") or "",
    }
    if request.method == "POST":
        dados = forms.ler_impedimento(request.POST)
        digitado = dados
        try:
            # **Sem a assinatura do alcance não há confirmação**, e o passo é refeito. Aceitar o
            # POST sem ela deixaria a proteção de FR-106 desligável por quem monta o formulário —
            # que é a mesma falha, um nível acima.
            if request.POST.get("confirmar") != "1" or not request.POST.get("alcance"):
                # **A confirmação declara o alcance antes de o ato acontecer** (FR-041): retirar
                # trabalho de alguém não pode ser efeito colateral silencioso de registrar um
                # motivo. Quem confirma vê quantas atribuições e quantas conclusões serão
                # alcançadas.
                #
                # O motivo é cobrado **aqui**, e não só no comando: sem isso, o passo de
                # confirmação aceitaria um formulário incompleto e a recusa só apareceria depois
                # de a pessoa confirmar — o que transforma a validação em armadilha.
                impedimento_app.exigir_dados(**dados)
                confirmacao = impedimento_app.alcance_do_impedimento(
                    processo=edital.processo,
                    identity_subject=dados["identity_subject"],
                    inscricao_id=dados["inscricao_id"],
                )
            else:
                resultado = impedimento_app.registrar_impedimento(
                    actor=ator,
                    processo_id=edital.processo_id,
                    identity_subject=dados["identity_subject"],
                    inscricao_id=dados["inscricao_id"],
                    motivo=dados["motivo"],
                    idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                    correlation_id=getattr(request, "correlation_id", ""),
                    # A assinatura do alcance que esta pessoa viu. O comando a confere **sob
                    # trava**, contra o conjunto que vai mesmo inativar.
                    alcance_confirmado=request.POST.get("alcance") or None,
                )
                request.session["resultado_do_impedimento"] = resultado
                return redirect(request.path)
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            erro = recusa.detail
            if recusa.code == "alcance_mudou":
                # Recusar sem mostrar o novo alcance devolveria a pessoa ao formulário vazio para
                # ela repetir exatamente o mesmo ato às cegas. A confirmação é refeita sobre o que
                # existe agora (FR-041).
                confirmacao = impedimento_app.alcance_do_impedimento(
                    processo=edital.processo,
                    identity_subject=dados["identity_subject"],
                    inscricao_id=dados["inscricao_id"],
                )
    inelegiveis, pagina_dos_inelegiveis = avaliacao_selectors.avaliacoes_inelegiveis(
        edital=edital, etapa_id=etapa_id, pagina=request.GET.get("pagina") or 1
    )
    # Às cegas e exposição (165, FR-7056, FR-7082), pela razão das Conclusões preservadas.
    from processo_seletivo.avaliacoes.application import cegas

    cegas.proteger_linhas(
        inelegiveis, subject=ator.subject, edital=edital, etapa=etapa, etapa_id=etapa_id
    )
    return marcar_como_privada(
        render(
            request,
            "interface/impedimentos.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "etapa": etapa,
                "carga": avaliacao_selectors.carga_por_avaliador(edital=edital, etapa_id=etapa_id),
                "inelegiveis": [
                    # O ato por extenso, e não a constante: a trilha já traduz `AVALIACAO_…` e
                    # esta tabela mostrava o código cru para a mesma pessoa.
                    {
                        **linha,
                        "ato_rotulo": OPERACOES.get(getattr(linha["ato"], "operation", ""), ""),
                    }
                    for linha in inelegiveis
                ],
                "pagina_dos_inelegiveis": pagina_dos_inelegiveis,
                "erro": erro,
                "confirmacao": confirmacao,
                "digitado": digitado,
                "resultado": (resultado := request.session.pop("resultado_do_impedimento", None)),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10013).
                "em_seguida": continuidade.depois_do_ato(resultado, edital, ator),
                "chave_idempotencia": uuid4().hex,
            },
        )
    )


def _protocolo_no_edital(edital, identificador):
    """O protocolo da inscrição que veio no link: é o que a pessoa reconhece no campo."""
    from processo_seletivo.inscricoes.models import Inscricao

    if not identificador or not _e_identificador(identificador):
        return ""
    achada = Inscricao.objects.filter(
        pk=identificador, edital=edital, status=Inscricao.Status.SUBMETIDA
    ).first()
    return (achada.protocolo or str(achada.id)) if achada else ""


@require_http_methods(["POST"])
def reabrir_avaliacao(request, edital_id, etapa_id):
    """Reabertura: ato da presidência, com motivo, registrado (FR-036).

    Chamada da página de **conclusões preservadas**, que é onde se lê o que foi concluído antes de
    decidir sobre aquilo — e para onde a resposta volta.
    """
    ator, edital, _ = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = forms.ler_reabertura(request.POST)
    try:
        avaliacao_app.reabrir(
            actor=ator,
            processo_id=edital.processo_id,
            avaliacao_id=dados["avaliacao_id"],
            motivo=dados["motivo"],
            expected_revision=dados["expected_revision"],
            idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        request.session["resultado_da_reabertura"] = (
            "Avaliação reaberta. Ela voltou a ser trabalho pendente na Mesa de quem tem a "
            "atribuição, e o que havia sido concluído continua nesta página."
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        request.session["erro_da_reabertura"] = recusa.detail
    return redirect(reverse("interface:conclusoes-preservadas", args=[edital_id, etapa_id]))


@require_http_methods(["POST"])
def consolidar_resultados(request, edital_id, etapa_id):
    """O lote da 013: as inscrições prontas viram Resultado num ato confirmado (FR-018).

    Rota própria, e não um ramo do formulário de distribuir. A razão é a mesma que a 012 usou para
    separar remover de atribuir, e aqui o custo do engano seria maior: consolidar é irreversível, e
    a V1 não oferece anulação.

    A porta é a de gestão da comissão — a mesma da reabertura —, e não há capacidade nova. Quem
    preside o Processo consolida a Etapa dele; quem não preside recebe a resposta uniforme.

    **Confirmação em dois passos, como a ocorrência e como o impedimento da 012.** O primeiro passo
    declara o alcance — quantas viram Resultado, com que consequência, e quais ficam de fora e por
    quê — e o segundo pratica o ato. O botão ficava numa barra ao lado de "Distribuir as
    selecionadas", que se desfaz, e este não: consolidar é irreversível, e a V1 não oferece
    anulação.
    """
    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:distribuicao", args=[edital_id, etapa_id])
    # **As identidades viajam num campo só**, e não num por inscrição. A conferência de todas as
    # prontas devolve centenas delas, e o Django recusa com 400 o envio de mais de mil campos
    # (`DATA_UPLOAD_MAX_NUMBER_FIELDS`): medido em 27/09, a confirmação de mil inscrições morria
    # antes de chegar aqui, que é exatamente o teto que a SC-002 promete. As caixas da listagem
    # continuam chegando como `inscricao_id`, porque ali são no máximo uma página.
    marcadas = request.POST.getlist("inscricao_id") + request.POST.get("inscricoes", "").split()
    chave = request.POST.get("chave_idempotencia") or uuid4().hex
    todas_as_prontas = request.POST.get("alcance") == "prontas"
    # O grupo de prioridade que cada documentação comprova (204): só existe na conferência da Etapa
    # que o Edital indicou para isso, e volta preenchido quando algum foi recusado.
    grupos = _grupos_comprovados(request.POST)
    recusa_do_grupo = None
    if request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_consolidacao"] = consolidacao_app.consolidar(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                etapa_id=etapa_id,
                inscricao_ids=marcadas,
                idempotency_key=chave,
                correlation_id=getattr(request, "correlation_id", ""),
                grupos=grupos,
            )
            lote = request.session["resultado_da_consolidacao"]
            request.session["selecao_feita"] = request.POST.get("da_selecao") == "1" and bool(
                lote.get("feitas") or lote.get("mantidas")
            )
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            if recusa.code.startswith("group_"):
                # **Na própria conferência**, e não na distribuição: quem escreveu trinta motivos e
                # errou um não pode ter de escrever os trinta de novo.
                recusa_do_grupo = recusa
            else:
                request.session["erro_da_consolidacao"] = recusa.detail
    if request.POST.get("confirmar") != "1" or recusa_do_grupo is not None:
        try:
            if todas_as_prontas:
                _etapa, consolidaveis, recusas = consolidacao_app.prever_as_prontas(
                    edital=edital, etapa_id=etapa_id
                )
            else:
                _etapa, consolidaveis, recusas = consolidacao_app.prever(
                    edital=edital, etapa_id=etapa_id, inscricao_ids=marcadas
                )
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            # Erro sobre o **pedido** — seleção vazia, Etapa bloqueada, inscrição que a tela não
            # deveria ter oferecido — volta para a tela que o produziu. Declarar o alcance de um
            # pedido que não se pode praticar seria oferecer a confirmação de coisa nenhuma.
            request.session["erro_da_consolidacao"] = recusa.detail
            return redirect(destino)
        # **A conferência entrega a contagem**, e a contagem é o sentido dos pareceres alheios
        # (165, FR-7082): quem a lê fica exposto àquelas inscrições, ainda que não as consolide.
        from processo_seletivo.avaliacoes.application import cegas

        if cegas.colegiada(_etapa):
            cegas.registrar_exposicao(
                ator.subject, edital, etapa_id, [item.inscricao.id for item in consolidaveis]
            )
        for item in consolidaveis:
            if item.comprovacao is not None:
                dito = grupos.get(str(item.inscricao.id))
                item.grupo_escolhido = dito["grupo"] if dito else item.comprovacao.atual
                item.motivo_digitado = dito["motivo"] if dito else item.comprovacao.motivo
        return marcar_como_privada(
            render(
                request,
                "interface/consolidacao_confirmar.html",
                {
                    "edital": edital,
                    "processo": edital.processo,
                    "etapa": etapa,
                    "consolidaveis": consolidaveis,
                    "quadros": a_distribuir.quadros_da_consolidacao(
                        consolidaveis,
                        tudo_a_vista=any(item.comprovacao is not None for item in consolidaveis),
                    ),
                    "recusas": recusas,
                    "a_vista": a_distribuir.A_VISTA,
                    # O vídeo que não confirmou (166, FR-7138): a ação de encaminhar, na mesma tela.
                    "encaminhar_ao_vivo": any(
                        recusa.motivo == ENCAMINHAR_AO_VIVO for recusa in recusas
                    ),
                    "todas_as_prontas": todas_as_prontas,
                    # Volta preenchido quando o grupo comprovado foi recusado, e a conferência se
                    # refaz: o campo é o da própria confirmação.
                    "da_selecao": bool(request.POST.getlist("inscricao_id"))
                    or request.POST.get("da_selecao") == "1",
                    # Centenas de linhas não se conferem uma a uma: o total por consequência é
                    # o que a presidência compara com o que esperava da Etapa, antes de descer
                    # à tabela. Sai do mesmo plano que o ato relê, e não de uma contagem à parte.
                    # A reavaliação encerrada com o resultado mantido conta à parte (018, FR-073):
                    # "1 eliminada" diria que o ato elimina alguém, e ele não muda nada.
                    "por_consequencia": _por_consequencia(
                        Counter(item.efeito for item in consolidaveis if not item.mantido)
                    )
                    + _reavaliacoes_mantidas(sum(item.mantido for item in consolidaveis)),
                    "chave_idempotencia": chave,
                    "comprova_o_grupo": any(item.comprovacao is not None for item in consolidaveis),
                    "recusa_do_grupo": recusa_do_grupo,
                },
                status=recusa_do_grupo.status if recusa_do_grupo is not None else 200,
            )
        )
    return redirect(destino)


def _grupos_comprovados(dados):
    """`{id da inscrição: {"grupo", "motivo"}}` da conferência da consolidação (204, UX-2503)."""
    prefixo = "grupo-"
    return {
        campo.removeprefix(prefixo): {
            "grupo": valor.strip(),
            "motivo": dados.get(f"motivo-do-{campo}", "").strip(),
        }
        for campo, valor in dados.items()
        if campo.startswith(prefixo)
    }


@require_http_methods(["GET", "POST"])
def registrar_ocorrencia(request, edital_id, etapa_id):
    """O desfecho de quem não foi avaliado, alcançável por quem preside (D-1).

    **Página própria, e não um `formaction` a mais na distribuição.** Consolidar compartilha o
    formulário de distribuir porque a seleção é a mesma e nada mais é informado; aqui a presidência
    informa o motivo, e um campo obrigatório ao lado de três botões pertenceria visualmente aos
    três. O ato também é de outra natureza: ele **elimina** quem a Etapa nunca avaliou, e não se
    desfaz.

    **Confirmação em dois passos, como o impedimento da 012.** O primeiro passo declara o alcance —
    quantas e quais inscrições serão eliminadas — antes de o ato acontecer; o segundo o executa.
    Retirar alguém do Processo não pode ser efeito colateral de um clique.

    A porta é a de gestão da comissão — a mesma de consolidar e de reabrir —, e não há capacidade
    nova: quem preside o Processo constata a ocorrência na Etapa dele, e quem não preside recebe a
    resposta uniforme.
    """
    from django.core.paginator import Paginator

    from processo_seletivo.agendamento.application.leitura import horarios_na_ocorrencia
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.resultados.domain import efeito

    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    vigentes = etapas_vigentes(edital)
    erro, confirmacao = None, None
    motivo = (request.POST.get("motivo") or "").strip() if request.method == "POST" else ""
    marcadas = request.POST.getlist("inscricao_id") if request.method == "POST" else []
    if request.method == "POST":
        try:
            # O motivo e a seleção são cobrados **aqui**, e não só no comando: sem isso o passo de
            # confirmação aceitaria um formulário incompleto e a recusa só apareceria depois de a
            # pessoa confirmar, o que transforma a validação em armadilha.
            ocorrencia_app.exigir_motivo(motivo)
            if not marcadas:
                raise DomainError(
                    "selecao_vazia",
                    "Selecione ao menos uma inscrição para registrar a ocorrência.",
                    422,
                    campo="inscricao_id",
                )
            if request.POST.get("confirmar") != "1":
                confirmacao = list(
                    Inscricao.objects.filter(pk__in=marcadas, edital=edital).order_by(
                        "protocolo", "id"
                    )
                )
            else:
                request.session["resultado_da_ocorrencia"] = ocorrencia_app.registrar_ocorrencia(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    etapa_id=etapa_id,
                    inscricao_ids=marcadas,
                    motivo=motivo,
                    idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                return redirect(
                    reverse("interface:registrar-ocorrencia", args=[edital_id, etapa_id])
                )
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            erro = recusa.detail

    pendentes = ocorrencia_app.participantes_sem_resultado(
        edital=edital, etapa=etapa, vigentes=vigentes
    )
    paginas = Paginator(pendentes, 25)
    pagina = paginas.get_page(request.GET.get("pagina") or 1)
    linhas = list(pagina)
    # O horário publicado da pessoa, **só como informação** (167, R-23, FR-7250): quem constata a
    # ausência confere o horário que a pessoa perdeu sem abrir outra tela. A agenda nunca registra
    # ausência, e nada aqui muda o que a Ocorrência aceita. `None` é a Etapa sem agenda publicada,
    # e então a coluna nem aparece.
    horarios = horarios_na_ocorrencia(
        edital, etapa_id, [i.id for i in [*linhas, *(confirmacao or [])]]
    )
    if horarios is not None:
        for inscricao in [*linhas, *(confirmacao or [])]:
            inscricao.horario_publicado = horarios.get(str(inscricao.id))
    return marcar_como_privada(
        render(
            request,
            "interface/ocorrencia.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "etapa": etapa,
                "linhas": linhas,
                "com_agenda": horarios is not None,
                "retira_da_reserva": efeito.efeito_da_ausencia(etapa) == efeito.RETIRA_DA_RESERVA,
                "pagina": pagina,
                "erro": erro,
                "confirmacao": confirmacao,
                "motivo": motivo,
                "marcadas": set(marcadas),
                "resultado": (resultado := request.session.pop("resultado_da_ocorrencia", None)),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10013); só quando algo
                # foi registrado.
                "em_seguida": continuidade.depois_do_ato(
                    (resultado or {}).get("feitas"), edital, ator
                ),
                "chave_idempotencia": uuid4().hex,
            },
        )
    )


@require_http_methods(["POST"])
def remover_atribuicao(request, edital_id, etapa_id):
    """Retira Atribuições da Etapa — as que ainda não têm Avaliação concluída.

    Rota própria, e não um ramo do formulário de distribuir: `acao` decidindo entre criar e
    remover foi como a 011 descobriu que ramo irmão decide sozinho, e aqui o custo do engano seria
    retirar trabalho de alguém.

    **E uma confirmação antes**, como a inclusão na comissão já tinha. As caixas ficam numa lista
    em colunas, duas por inscrição, e marcar a errada é retirar trabalho de alguém sem que nada o
    pergunte. A conferência nomeia quem perde cada inscrição — e quais a via comum não alcança,
    que era a recusa que só se lia depois de tentar (FR-092).
    """
    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:distribuicao", args=[edital_id, etapa_id])
    marcadas = [i for i in request.POST.getlist("atribuicao_id") if _e_identificador(i)]
    chave = request.POST.get("chave_idempotencia") or uuid4().hex
    if request.POST.get("confirmar") != "1":
        # Da lista vêm as inscrições, e de quem retirar: a seleção é uma só, a mesma de distribuir e
        # de consolidar (293, FR-20024). As paradas continuam vindo pela própria atribuição.
        inscricoes = {i for i in request.POST.getlist("inscricao_id") if _e_identificador(i)}
        sem_ela = 0
        if inscricoes and not marcadas:
            achadas = a_distribuir.atribuicoes_das(
                edital, etapa_id, inscricoes, request.POST.get("retirar_de") or ""
            )
            marcadas = [atribuicao for atribuicao, _ in achadas]
            sem_ela = len(inscricoes) - len({inscricao for _, inscricao in achadas})
        if not marcadas:
            request.session["erro_da_distribuicao"] = (
                "Nenhuma das inscrições selecionadas está distribuída a quem você escolheu."
                if inscricoes
                else "Selecione ao menos uma inscrição para retirar."
            )
            return redirect(destino)
        return marcar_como_privada(
            render(
                request,
                "interface/distribuicao_remover_confirmar.html",
                {
                    "edital": edital,
                    "processo": edital.processo,
                    "etapa": etapa,
                    "etapa_id": etapa_id,
                    **a_distribuir.alcance_da_retirada(edital, etapa_id, marcadas),
                    "sem_ela": sem_ela,
                    "de_alguem": bool(request.POST.get("retirar_de")),
                    "da_selecao": bool(inscricoes),
                    "chave_idempotencia": chave,
                },
            )
        )
    try:
        request.session["resultado_da_distribuicao"] = distribuicao_app.remover_atribuicao(
            actor=ator,
            processo_id=edital.processo_id,
            atribuicao_ids=marcadas,
            idempotency_key=chave,
            correlation_id=getattr(request, "correlation_id", ""),
        )
        # Só o ato praticado sobre a seleção a encerra: retirar as paradas não mexe nela (293).
        request.session["selecao_feita"] = (
            request.POST.get("da_selecao") == "1"
            and request.session["resultado_da_distribuicao"]["feitas"] > 0
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        request.session["erro_da_distribuicao"] = recusa.detail
    return redirect(destino)


def _e_identificador(valor):
    """Um `atribuicao_id` que não é UUID não é recusa de linha: é pedido que a tela não fez."""
    try:
        UUID(str(valor))
    except (TypeError, ValueError):
        return False
    return True


@require_http_methods(["GET", "POST"])
def distribuicao(request, edital_id, etapa_id):
    """A distribuição das inscrições de uma Etapa (US1 da `012`).

    A porta é a de gestão da comissão — as duas bases que a 011 reconhece —, e não a de atuação:
    distribuir é ato de quem responde pela organização do trabalho, e o guard contextual da 011
    continua respondendo por quem **executa** (FR-067).
    """
    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)

    erro = request.session.pop("erro_da_distribuicao", None)
    proposta = None
    if request.method == "POST":
        dados = forms.ler_distribuicao(request.POST)
        chave = request.POST.get("chave_idempotencia") or uuid4().hex
        try:
            if dados["acao"] == "propor":
                # **Propor não grava nada** (FR-107). A tela mostra a proposta inteira — quanto
                # cada pessoa recebe e o que fica de fora — e nada acontece até a confirmação.
                proposta = distribuicao_app.propor_rodizio(
                    actor=ator,
                    processo=edital.processo,
                    edital_id=edital.id,
                    etapa_id=etapa_id,
                    membro_ids=dados["membro_ids"],
                )
            elif dados["acao"] == "confirmar_rodizio":
                resultado = distribuicao_app.confirmar_rodizio(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    etapa_id=etapa_id,
                    membro_ids=dados["membro_ids"],
                    assinatura=dados["assinatura"],
                    idempotency_key=chave,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                request.session["resultado_da_distribuicao"] = resultado
                return redirect(request.get_full_path())
            else:
                resultado = distribuicao_app.distribuir(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    etapa_id=etapa_id,
                    membro_ids=dados["membro_ids"],
                    inscricao_ids=dados["inscricao_ids"],
                    idempotency_key=chave,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                request.session["resultado_da_distribuicao"] = resultado
                request.session["selecao_feita"] = bool(resultado["feitas"])
                return redirect(request.get_full_path())
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            erro = recusa.detail
            if recusa.code == "proposta_mudou":
                # Recusar sem mostrar a nova proposta devolveria a pessoa ao ponto de partida para
                # repetir o mesmo ato às cegas.
                proposta = distribuicao_app.propor_rodizio(
                    actor=ator,
                    processo=edital.processo,
                    edital_id=edital.id,
                    etapa_id=etapa_id,
                    membro_ids=dados["membro_ids"],
                )

    # O panorama da 013 é resolvido **uma vez** e entregue ao resumo e à listagem. Consultá-lo nos
    # dois lugares daria dois números para a mesma Etapa, que é o que D-004 recusa; consultá-lo por
    # linha devolveria à listagem o custo que a 012 tirou dela (FR-006, FR-009).
    # O conteúdo publicado é lido **uma vez** e entregue: `effective_version` custa duas consultas,
    # e a condição do corte da 014 precisa dos marcos que governam esta Etapa (014, R-005).
    conteudo_publicado = conteudo_vigente(edital)
    # Sem a espera do período na leitura (193): a tela já a anuncia com aviso próprio, e sem
    # panorama ela cairia na página de erro em vez de dizer até quando esperar.
    panorama = prontidao_013.panorama_da_etapa(
        edital=edital, etapa=etapa, conteudo=conteudo_publicado, exigir_periodo=False
    )
    # **A agenda dentro da Distribuição** (179): o horário de cada inscrição, o filtro por sessão e
    # a coerência — lidos uma vez e entregues à listagem, que não consulta de novo (FR-8204).
    agenda_aqui = agenda_na_distribuicao.contexto(
        edital, etapa_id, previstas=avaliacoes_previstas(etapa)
    )
    pedido = _filtros_da_distribuicao(request.GET)
    linhas, pagina = avaliacao_selectors.inscricoes_da_etapa(
        edital=edital,
        etapa=etapa,
        pagina=request.GET.get("pagina") or 1,
        panorama=panorama,
        horarios=agenda_aqui.horarios,
        **pedido,
    )
    resumo = avaliacao_selectors.resumo_da_etapa(edital=edital, etapa=etapa, panorama=panorama)
    carga = avaliacao_selectors.carga_por_avaliador(
        edital=edital, etapa_id=etapa_id, participantes=panorama["participantes"]
    )
    avaliadores = etapa_explicada.em_ordem_do_que_falta(carga)
    # **O impedimento anunciado antes de alguém bater nele**: distribuir com o período aberto é
    # recusado nos três caminhos, e a tela não oferece o que seria recusado.
    em_curso = recusa_por_inscricoes_em_curso(
        conteudo_publicado, timezone.now(), suspensao=suspensao_aberta(edital.id)
    )
    minhas = next(
        (x["pendentes"] for x in carga if x["membro"].identity_subject == ator.subject), 0
    )
    situacao = etapa_explicada.explicar(
        edital,
        etapa_id,
        resumo=resumo,
        lida=andamento.da_etapa(
            edital,
            ator,
            etapa_id,
            conteudo=conteudo_publicado,
            panorama=panorama,
            resumo=resumo,
            minhas=minhas,
        ),
        carga=carga,
        final=(
            edital.processo.get_status_display().lower()
            if edital.processo.status in PROCESSO_FINAL
            else ""
        ),
        bloqueio=panorama["bloqueio_da_etapa"],
        em_curso=bool(em_curso),
        minhas=minhas,
    )
    # Quem vem marcado para receber, e quem perdeu as que faltam (FR-20020, FR-20021).
    receber, avisos_de_volta = avaliadores, []
    if situacao.distribui:
        falta = a_distribuir.faltantes(
            edital,
            etapa,
            etapa_id,
            panorama=panorama,
            pessoas=[linha["membro"].identity_subject for linha in carga],
        )
        receber, avisos_de_volta = a_distribuir.marcar(avaliadores, falta)
        if proposta:
            proposta["voltam"] = a_distribuir.voltariam(proposta["pares"], falta.origem)
    if proposta:
        proposta["por_motivo"] = a_distribuir.agrupar_os_de_fora(proposta["fora"])
        # O comando distribui também a que já tem resultado sem avaliação, como a ausência (012): a
        # conferência diz quantas, ou o número dela não bateria com o do botão que a abriu.
        proposta["com_resultado"] = len(
            {i for i, _ in proposta["pares"]} & set(panorama["resultados"] or ())
        )
    resultado = request.session.pop("resultado_da_distribuicao", None)
    consolidacao = request.session.pop("resultado_da_consolidacao", None)
    gravou = (resultado or {}).get("feitas") or (consolidacao or {}).get("feitas")
    # A distribuição manual e a consolidação da seleção, só onde o comando as aceitaria (293,
    # FR-20001). A reavaliação cumprida se consolida por aqui, uma a uma.
    escolhe_quem = (
        bool(carga)
        and not situacao.so_consulta
        and not em_curso
        and bool(situacao.distribui or resumo.get("reavaliacoes"))
    )
    consolida_selecao = (
        not situacao.so_consulta
        and not em_curso
        and not panorama["bloqueio_da_etapa"]
        and bool(situacao.consolida or resumo.get("reavaliacoes"))
    )
    # Há o que retirar: alguma avaliação ainda não concluída, inclusive a de quem saiu da Etapa.
    retira_selecao = not situacao.so_consulta and bool(
        resumo["paradas"] or any(linha["ativas"] > linha["concluidas"] for linha in carga)
    )
    # A página seguinte leva a pergunta inteira, menos a própria página (FR-049).
    filtros = request.GET.copy()
    filtros.pop("pagina", None)
    return marcar_como_privada(
        render(
            request,
            "interface/distribuicao.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "etapa": etapa,
                "linhas": linhas,
                "pagina": pagina,
                "carga": avaliadores,
                # Quem escolhe alguém procura pelo nome; a tabela é que segue o que falta.
                "por_nome": sorted(receber, key=lambda linha: linha["nome"].casefold()),
                "avisos_de_volta": avisos_de_volta,
                "resumo": resumo,
                "situacao": situacao,
                "numeros": etapa_explicada.numeros(resumo),
                # Antes da primeira distribuição, os números e a tabela seriam uma coluna de zeros.
                "comecou": bool(resumo["atribuicoes"] or resumo.get("consolidadas")),
                "grupos": etapa_explicada.grupos(
                    resumo,
                    cobertura=pedido["cobertura"] or "",
                    prontidao_=pedido["prontidao"] or "",
                ),
                "busca": pedido["busca"] or "",
                "so_pendentes": pedido["pendentes"],
                "filtros": filtros.urlencode(),
                # A lista vem recolhida, e aberta a quem perguntou algo a ela (FR-20008).
                "lista_aberta": bool(request.GET),
                "escolhe_quem": escolhe_quem,
                "consolida_selecao": consolida_selecao,
                "retira_selecao": retira_selecao,
                "selecao_feita": request.session.pop("selecao_feita", False),
                "escolhe_de_quem": resumo["previstas"] > 1
                or any(len(linha["atribuicoes"]) > 1 for linha in linhas),
                "seleciona": escolhe_quem or consolida_selecao or retira_selecao,
                # O próximo passo do Edital custa a derivação inteira: só a Etapa concluída o lê, e
                # depois de um ato o "Em seguida" já o diz.
                "proximo_passo": (
                    continuidade.em_seguida(edital, ator)
                    if situacao.concluida and not gravou
                    else None
                ),
                # A seção "Agenda" da Etapa (167, UX-765): a participação é a que o resumo acima
                # já contou, e não uma segunda leitura.
                "agenda_da_etapa": _resumo_da_agenda(edital, etapa_id, resumo),
                # Quem voltou ao certame por recurso aparece **nomeada** na Mesa: sem isso, ela
                # entraria na lista como mais uma pendente, e a presidência não saberia por que
                # alguém que estava eliminada reapareceu (FR-077).
                "reabilitadas": _reabilitadas_da_etapa(edital, etapa_id),
                # **O histórico do par não entra aqui**, e a razão não é custo: a Mesa organiza
                # trabalho — quem falta avaliar, quem falta consolidar —, e a pergunta "o que a
                # decisão alterou" é do painel de Resultados. Foi tentar respondê-la nas duas
                # telas que quebrou esta: aqui as linhas são dicionários de prontidão, e não
                # `ResultadoEtapa`.
                "quem_filtra": etapa_explicada.quem_filtra(
                    avaliadores,
                    avaliacao_selectors.avaliaram_e_sairam(edital=edital, etapa_id=etapa_id),
                    pedido["avaliador"],
                ),
                "dia": pedido["dia"] or "",
                "banca": pedido["banca"] or "",
                "agenda_aqui": agenda_aqui,
                "conflitos_da_pessoa": agenda_na_distribuicao.conflitos_da_pessoa(
                    agenda_aqui.coerencia
                ),
                "erro": erro,
                "proposta": proposta,
                "resultado": resultado,
                "consolidacao": consolidacao,
                # O que vem depois de distribuir, remover, consolidar ou encaminhar, e a volta ao
                # Edital: a Distribuição morava fora dele (198, FR-10013, B5 da auditoria).
                # Só quando algo foi gravado: o lote recusado por inteiro é recusa, e não ato
                # (Edge Cases da `198`).
                "em_seguida": continuidade.depois_do_ato(gravou, edital, ator),
                "erro_da_consolidacao": request.session.pop("erro_da_consolidacao", None),
                "chave_consolidacao": uuid4().hex,
                "chave_consolidacao_das_prontas": uuid4().hex,
                "chave_idempotencia": uuid4().hex,
                "chave_remocao": uuid4().hex,
                "chave_rodizio": uuid4().hex,
                "paradas": avaliacao_selectors.avaliacoes_paradas(
                    edital=edital, etapa_id=etapa_id, resolvidas=panorama["resultados"]
                ),
            },
        )
    )


def _filtros_da_distribuicao(dados):
    """Os filtros da lista, como a consulta os recebe: a tela e a seleção leem os mesmos.

    Um filtro só para as contagens da `012` e da `013` (293, FR-20007). Os endereços com `cobertura`
    e `prontidao` continuam valendo: outras telas os usam.
    """
    campo, _, valor = (dados.get("mostrar") or "").partition(":")
    return {
        "cobertura": (valor if campo == "cobertura" else dados.get("cobertura")) or None,
        "prontidao": (valor if campo == "prontidao" else dados.get("prontidao")) or None,
        "avaliador": dados.get("avaliador") or None,
        "dia": dados.get("dia") or None,
        "banca": dados.get("banca") or None,
        "busca": (dados.get("q") or "").strip() or None,
        "pendentes": dados.get("pendentes") == "1",
    }


@require_http_methods(["GET", "POST"])
def selecao_da_distribuicao(request, edital_id, etapa_id):
    """O que a seleção entre páginas pergunta ao servidor. **Não grava nada** (293, FR-20024).

    `GET` devolve as primeiras inscrições do filtro, na ordem da lista (FR-20025); `POST`, os nomes
    das que a pessoa selecionou. A aba guarda só os identificadores: nome de candidato não fica no
    navegador, e os identificadores não vão no endereço.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    ator, edital, etapa = _etapa_para_distribuir(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    conteudo = conteudo_vigente(edital)
    panorama = prontidao_013.panorama_da_etapa(
        edital=edital, etapa=etapa, conteudo=conteudo, exigir_periodo=False
    )
    if request.method == "GET":
        pedidas = request.GET.get("primeiras") or ""
        agenda_aqui = agenda_na_distribuicao.contexto(
            edital, etapa_id, previstas=avaliacoes_previstas(etapa)
        )
        linhas = []
        # `isdecimal` e o teto: um número absurdo no endereço não vira consulta.
        if pedidas.isdecimal() and 0 < int(pedidas[:6]):
            linhas, _ = avaliacao_selectors.inscricoes_da_etapa(
                edital=edital,
                etapa=etapa,
                panorama=panorama,
                horarios=agenda_aqui.horarios,
                primeiras=int(pedidas[:6]),
                **_filtros_da_distribuicao(request.GET),
            )
        return marcar_como_privada(
            JsonResponse({"inscricoes": [str(linha["inscricao"].id) for linha in linhas]})
        )
    pedidas = [i for i in request.POST.getlist("inscricao_id") if _e_identificador(i)]
    participantes = panorama["participantes"]
    return marcar_como_privada(
        JsonResponse(
            {
                "inscricoes": [
                    {
                        "id": str(inscricao.id),
                        "protocolo": inscricao.protocolo or str(inscricao.id),
                        "nome": inscricao.nome or "—",
                        # A que deixou de participar, ou foi cancelada, faz o envio inteiro ser
                        # recusado: a relação diz qual é, para a pessoa tirá-la.
                        "fora": inscricao.id not in participantes,
                    }
                    for inscricao in Inscricao.objects.filter(edital=edital, pk__in=pedidas)
                    .exclude(status=Inscricao.Status.RASCUNHO)
                    .order_by("protocolo", "id")
                ]
            }
        )
    )


def _resumo_da_agenda(edital, etapa_id, resumo):
    from processo_seletivo.interface.agenda_da_etapa import resumo_para_a_etapa

    return resumo_para_a_etapa(edital, etapa_id, resumo.get("inscricoes") or 0)


def _mesa_do_avaliador(request, edital_id, etapa_id):
    """Ator e Edital para as rotas da Mesa — a primeira metade da autorização composta.

    A segunda metade é por inscrição, e vive em `avaliacoes.application.mesa`: aqui só se resolve
    o Edital e o ator, e tudo o que o ator não alcança responde como inexistente (FR-044).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    return ator, edital


@require_http_methods(["GET"])
def inscricao_da_mesa(request, edital_id, etapa_id, inscricao_id):
    """O que o candidato enviou, sob a Atribuição que autoriza abrir (US3 da `012`)."""
    ator, edital = _mesa_do_avaliador(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        contexto = mesa_app.inscricao_para_avaliar(
            ator=ator, edital=edital, etapa_id=etapa_id, inscricao_id=inscricao_id
        )
    except DomainError as recusa:
        raise Http404 from recusa
    leituras = _leituras_por_requisito(ator, contexto["atribuicao"])
    leitura = max(leituras.values(), default=None)
    documentos = [
        {**documento, "aberto_em": leituras.get(str(documento["id"]))}
        for documento in contexto["documentos"]
    ]
    contexto["documentos"] = documentos
    digitado = request.session.pop("digitado_na_avaliacao", None)
    if contexto.get("ficha") and not contexto["ficha"]["concluida"] and digitado:
        # **O digitado antes da recusa volta à ficha**, como volta ao campo único: a avaliadora que
        # deixou um critério pendente e clicou "Concluir" não pode perder as outras linhas (146).
        contexto["ficha"] = ficha_app.ficha_do_barema(
            barema.criterios_da_etapa(contexto["etapa"]),
            digitado.get("criterios") or [],
            contexto["documentos"],
            contexto["versao_vigente"].content,
        )
    tem_documento = any(documento["enviado"] for documento in documentos)
    abertos = sum(1 for documento in documentos if documento["enviado"] and documento["aberto_em"])
    # **O vídeo da verificação** (166, FR-7128, FR-7133): no painel do documento, e, em modo vídeo,
    # os dois sentidos com os nomes do vídeo. Fora da Etapa que o admite, nada, e nenhuma consulta.
    video_da_mesa = verificacao_na_mesa.contexto(
        request,
        ator=ator,
        edital=edital,
        etapa=contexto.get("etapa"),
        inscricao_id=inscricao_id,
    )
    if video_da_mesa and video_da_mesa["em_modo_video"]:
        contexto["rotulo_favoravel"] = verificacao_na_mesa.CONFIRMO
        contexto["rotulo_desfavoravel"] = verificacao_na_mesa.NAO_DA
    # A **página** carrega dado pessoal, e não só o arquivo: protocolo, nome e CPF mascarado não
    # podem ficar no cache do navegador (FR-056).
    return marcar_como_privada(
        render(
            request,
            "interface/mesa_inscricao.html",
            {
                **contexto,
                "edital": edital,
                "processo": edital.processo,
                "etapa_id": etapa_id,
                "aviso": request.session.pop("aviso_da_avaliacao", None),
                # **Se esta pessoa já abriu algum documento desta inscrição.** Não é palpite nem
                # estado de sessão: é a trilha, que registra cada abertura sob a Atribuição. Serve
                # a duas coisas — dizer, a quem volta a uma Mesa de centenas, se já leu esta; e
                # decidir onde o foco começa, porque a tela abria com o cursor na nota, pronta
                # para receber uma pontuação antes de qualquer leitura.
                "ultima_leitura": leitura,
                # A Etapa colegiada (165, UX-751, UX-754): a Mesa diz que o parecer é às cegas, e
                # que o desfavorável chega ao candidato sem o nome de quem o escreveu.
                "colegiada": deliberacao_da_etapa.colegiada(contexto.get("etapa")),
                "documentos_abertos": abertos,
                "video_da_mesa": video_da_mesa,
                "documentos_entregues": sum(1 for d in documentos if d["enviado"]),
                "ja_abriu_documento": leitura is not None,
                "tem_documento": tem_documento,
                # Onde o cursor para: na nota só quando não há o que ler antes.
                "foco_na_nota": leitura is not None or not tem_documento,
                # Para onde ir depois desta. Com centenas atribuídas, voltar pela trilha de
                # navegação a cada inscrição faz o caminho ser mais longo que o trabalho.
                "proxima": avaliacao_selectors.proxima_pendente(
                    ator=ator, edital=edital, etapa_id=etapa_id, depois_de=inscricao_id
                ),
                # O que a tela exibe nos campos, resolvido **aqui**: o digitado antes da recusa
                # tem prioridade — perder o parecer escrito porque a revisão estava obsoleta
                # seria punir duas vezes —, e depois o que já estava gravado.
                "valores": _valores_da_avaliacao(digitado, contexto.get("avaliacao")),
                # **A recusa certa, dita antes do clique** (RC-62, revisão do PR 221). Sem isto a
                # tela oferecia "Concluir avaliação" a quem já tem Resultado nesta Etapa, e a recusa
                # só vinha depois de o parecer estar escrito. A frase é a do comando, e não outra.
                "impedimento_de_concluir": avaliacao_app.impedimento_de_concluir(
                    edital, etapa_id, inscricao_id
                ),
            },
        )
    )


def _leituras_por_requisito(ator, atribuicao):
    """Quais documentos desta inscrição **esta pessoa** já abriu, e quando cada um.

    Numa inscrição com dez documentos exigidos, "onde eu parei" deixa de ser uma pergunta que se
    responde olhando — e a resposta já está registrada, um evento por abertura, com o requisito no
    motivo (FR-027).

    O que se marca é **aberto**, e não avaliado: a Avaliação é uma só por inscrição, e não há
    julgamento por documento a exibir. Chamar isto de "avaliado" inventaria um veredito que o
    domínio não tem.
    """
    from processo_seletivo.auditoria.models import RegistroAuditoria

    leituras = {}
    for motivo, quando in RegistroAuditoria.objects.filter(
        operation=CONSULTAR_DOCUMENTO,
        aggregate_id=atribuicao.id,
        actor_subject=ator.subject,
    ).values_list("reason", "occurred_at"):
        requisito = mesa_app.requisito_do_motivo(motivo)
        if requisito is None:
            continue
        # A mais recente de cada requisito. `datetime.min` não serve de piso aqui: ele é ingênuo,
        # e os instantes da trilha têm fuso.
        anterior = leituras.get(requisito)
        if anterior is None or quando > anterior:
            leituras[requisito] = quando
    return leituras


def _valores_da_avaliacao(digitado, avaliacao):
    if digitado:
        return {
            "pontuacao": digitado.get("pontuacao", ""),
            "sentido": digitado.get("sentido", ""),
            "parecer": digitado.get("parecer", ""),
        }
    if avaliacao is None:
        return {"pontuacao": "", "sentido": "", "parecer": ""}
    return {
        "pontuacao": "" if avaliacao.pontuacao is None else f"{avaliacao.pontuacao:f}",
        "sentido": avaliacao.sentido,
        "parecer": avaliacao.parecer,
    }


@require_http_methods(["POST"])
def avaliacao_gravar(request, edital_id, etapa_id, inscricao_id):
    """Salvar o rascunho — sem exigir conclusão (FR-031)."""
    return _registrar_avaliacao(
        request, edital_id, etapa_id, inscricao_id, avaliacao_app.gravar, "Rascunho salvo."
    )


@require_http_methods(["POST"])
def avaliacao_concluir(request, edital_id, etapa_id, inscricao_id):
    """Concluir — ato explícito, distinto de salvar (FR-032) — **e seguir para a próxima**.

    Concluir e ir para a próxima eram dois cliques, cobrados uma vez por inscrição: numa Mesa de
    230 são 230 cliques para dizer "continuo trabalhando". Quem conclui uma avaliação está, quase
    sempre, indo para a seguinte — e quando não está, a Mesa fica a um clique.

    O aviso nomeia **qual** inscrição foi concluída, porque a tela que aparece é a de outra: sem o
    protocolo escrito, a confirmação passaria a se referir a um candidato diferente do que ela
    confirma.
    """
    return _registrar_avaliacao(
        request,
        edital_id,
        etapa_id,
        inscricao_id,
        avaliacao_app.concluir,
        "Avaliação concluída.",
        seguir=True,
    )


def _registrar_avaliacao(
    request, edital_id, etapa_id, inscricao_id, comando, sucesso, *, seguir=False
):
    """O caminho comum das duas rotas: autorizar, executar, e devolver a recusa legível.

    A recusa volta para a mesma tela, e não vira 500: revisão obsoleta, parecer obrigatório e
    versão mudada são coisas que a pessoa precisa **ler** para corrigir.
    """
    ator, edital = _mesa_do_avaliador(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = forms.ler_avaliacao(request.POST)
    destino = reverse("interface:mesa-inscricao", args=[edital_id, etapa_id, inscricao_id])
    argumentos = {
        "ator": ator,
        "edital": edital,
        "etapa_id": etapa_id,
        "inscricao_id": inscricao_id,
        "pontuacao": dados["pontuacao"],
        "sentido": dados["sentido"],
        "parecer": dados["parecer"],
        "criterios": dados["criterios"],
        "expected_revision": dados["expected_revision"],
        "correlation_id": getattr(request, "correlation_id", ""),
    }
    if comando is avaliacao_app.concluir:
        argumentos["versao_reconhecida"] = dados["versao_reconhecida"]
    try:
        comando(**argumentos)
        texto = sucesso
        if seguir:
            texto, destino = _para_a_proxima(ator, edital, etapa_id, inscricao_id, destino)
        request.session["aviso_da_avaliacao"] = {"tipo": "sucesso", "texto": texto}
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        request.session["aviso_da_avaliacao"] = {"tipo": "erro", "texto": recusa.detail}
        request.session["digitado_na_avaliacao"] = {
            "pontuacao": dados["pontuacao"],
            "sentido": dados["sentido"],
            "parecer": dados["parecer"],
            "criterios": dados["criterios"],
        }
    return redirect(destino)


def _para_a_proxima(ator, edital, etapa_id, inscricao_id, destino):
    """O aviso e o destino depois de concluir: a próxima pendente, ou o fim do trabalho.

    O protocolo da que foi concluída entra no texto porque a página que se abre é a de outra
    inscrição — uma confirmação sem nome se referiria ao candidato errado.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    concluida = Inscricao.objects.filter(pk=inscricao_id).first()
    protocolo = (concluida.protocolo or inscricao_id) if concluida else inscricao_id
    proxima = avaliacao_selectors.proxima_pendente(
        ator=ator, edital=edital, etapa_id=etapa_id, depois_de=inscricao_id
    )
    if proxima is None:
        return (
            f"Avaliação da inscrição {protocolo} concluída. "
            "Não há mais inscrições pendentes suas nesta Etapa.",
            destino,
        )
    return (
        f"Avaliação da inscrição {protocolo} concluída. Esta é a próxima pendente da sua Mesa.",
        reverse("interface:mesa-inscricao", args=[edital.id, etapa_id, proxima.id]),
    )


@xframe_options_sameorigin
@require_http_methods(["GET"])
def documento_da_mesa(request, edital_id, etapa_id, inscricao_id, requirement_id):
    """O documento do candidato, conferido **antes** de sair um byte.

    **Emoldurável pela própria origem**, e só por ela. A Mesa exibe o documento ao lado do
    formulário, e sem isto o `X-Frame-Options: DENY` do resto do sistema bloquearia a moldura —
    inclusive a nossa. A proteção contra clickjacking continua valendo contra qualquer outra
    origem, que é de quem ela protege; e o que vai dentro da moldura é a mesma resposta
    autenticada, conferida e não armazenável de sempre.

    A mecânica é a mesma da consulta administrativa da 009 — e a autorização não é: aqui vale a
    Atribuição, e nunca a permissão que alcança o Edital inteiro (D-005).
    """
    ator, edital = _mesa_do_avaliador(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        documento, atribuicao = mesa_app.documento_para_avaliar(
            ator=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=inscricao_id,
            requirement_id=requirement_id,
        )
    except DomainError as recusa:
        raise Http404 from recusa
    # Uma passagem só: a cópia é conferida e é **ela** que vai para a resposta. Verificar um
    # conteúdo e servir outro é pior do que não verificar, porque produz a afirmação de
    # integridade que ninguém checou (FR-029).
    # **No painel, a recusa é legível** (157, FR-6545): com `?painel=1`, a recusa da entrega volta
    # como o documento pequeno da recusa, emoldurável, e não como a página da área, que a moldura
    # bloquearia. Só a forma muda: o evento e a autorização são os de sempre.
    no_painel = bool(request.GET.get("painel"))
    try:
        copia, calculado = copia_verificada(documento)
    except ArquivoIndisponivel as recusa:
        _registrar_na_mesa(ator, atribuicao, documento, request, "ARQUIVO_INDISPONIVEL")
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise
    if calculado != documento.content_hash:
        copia.close()
        _registrar_na_mesa(ator, atribuicao, documento, request, INTEGRIDADE)
        recusa = DomainError(
            "document_integrity_failed",
            "O arquivo guardado não confere com o que foi recebido. O documento não pode ser "
            "apresentado como íntegro; registre a ocorrência à presidência.",
            409,
        )
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise recusa
    # **A abertura da Mesa continua gravada antes da entrega** (157, FR-6548). Na Mesa ela só
    # informa — nenhuma regra a exige para avaliar —, e a FR-027 da `012` não foi revista; a da
    # convocação, que autoriza o "conforme", passou a ser gravada ao fim (FR-6544).
    _registrar_na_mesa(ator, atribuicao, documento, request, CONSULTAR_DOCUMENTO)
    return entregar(documento, anexo=bool(request.GET.get("baixar")), verificado=copia)


@require_http_methods(["GET"])
def documentos_da_mesa(request, edital_id, etapa_id, inscricao_id):
    """A lista de documentos da inscrição, relida depois de uma abertura (157, FR-6547, R-005).

    Pela porta da Mesa e pela Atribuição, como a página; sem registro, que é da abertura de cada
    arquivo. A marca "aberto" volta da trilha, e não do clique.
    """
    ator, edital = _mesa_do_avaliador(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        contexto = mesa_app.inscricao_para_avaliar(
            ator=ator, edital=edital, etapa_id=etapa_id, inscricao_id=inscricao_id
        )
    except DomainError as recusa:
        raise Http404 from recusa
    leituras = _leituras_por_requisito(ator, contexto["atribuicao"])
    documentos = [
        {**documento, "aberto_em": leituras.get(str(documento["id"]))}
        for documento in contexto["documentos"]
    ]
    return marcar_como_privada(
        render(
            request,
            "interface/_documentos_da_mesa.html",
            {
                **contexto,
                "documentos": documentos,
                "edital": edital,
                "etapa_id": etapa_id,
                "documentos_abertos": sum(
                    1 for documento in documentos if documento["enviado"] and documento["aberto_em"]
                ),
                "documentos_entregues": sum(1 for d in documentos if d["enviado"]),
                # A lista relida não ganha foco automático: o foco é do visualizador.
                "ja_abriu_documento": True,
            },
        )
    )


def _registrar_na_mesa(ator, atribuicao, documento, request, operacao):
    """Cada abertura fica registrada **sob a Atribuição que a autorizou** (FR-027, FR-053).

    O agregado é a Atribuição, e não a Inscrição, porque é ela que nomeia as quatro coisas que o
    registro precisa identificar: quem, qual inscrição, qual Etapa e por qual vínculo. A Inscrição
    nomeia uma só — e ancorar ali fazia a trilha de uma Etapa exibir as aberturas de outra, e
    exibir as consultas administrativas da 009, que registram a mesma operação sobre a mesma
    Inscrição sob outra permissão. Histórico que mistura origens é pior que histórico incompleto.

    A base registrada é a da Mesa, e não a permissão da consulta administrativa: é ela que diz
    **por que** o acesso foi concedido — a Atribuição, e não um papel (FR-051).

    A trilha guarda que o ato aconteceu, e nunca o nome do arquivo, que é do candidato (FR-054).
    """
    with command_context() as agora:
        # Pelo emissor da 012, e não por `record_event` direto: a Atribuição não tem ciclo de vida,
        # e o registrador leria `aggregate.status` de um objeto que não tem estado (D-014, FR-070).
        auditar_ato(
            actor=ator,
            permissao=BASE_DA_MESA,
            operation=operacao,
            aggregate=atribuicao,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=mesa_app.motivo_da_abertura(documento.requirement_id),
        )


@require_http_methods(["GET"])
def resultados_da_etapa(request, edital_id, etapa_id):
    """Os Resultados da Etapa, com a origem de cada um (US4 da `013`).

    **Consultar é de dois; consolidar é de um.** A presidência e a auditoria leem esta página pela
    mesma porta das conclusões preservadas — são as duas que respondem a recurso —, e ler não
    concede o poder de decidir: consolidar continua exigindo a base de gestão da comissão.

    A resposta carrega pontuação e protocolo de candidato, e por isso não fica no cache do
    navegador (013, FR-039).
    """
    ator, edital, etapa, pode_gerir_a_comissao = _etapa_para_auditar(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    pagina = resultado_selectors.resultados_da_etapa(
        edital=edital,
        etapa_id=etapa_id,
        consequencia=(request.GET.get("consequencia") or "").upper() or None,
        pagina=request.GET.get("pagina") or 1,
    )
    linhas = list(pagina)
    # A vigência da norma resolvida **uma vez por versão distinta**, e pendurada na linha. Um Edital
    # tem duas ou três Versões Consolidadas; `select_related("versao")` traria uma cópia do Edital
    # inteiro em JSON por linha da página para imprimir esta data, e a contagem de consultas não
    # mudaria — nenhum teste de custo denunciaria (D-1).
    vigencias = resultado_selectors.vigencias_das_versoes({linha.versao_id for linha in linhas})
    # Quem formou cada Resultado deliberado (165, FR-7081), pendurado na linha como a vigência.
    pareceristas = resultado_selectors.pareceristas_das_deliberacoes(linhas)
    for linha in linhas:
        linha.pareceristas = pareceristas.get(linha.pk, [])
    for linha in linhas:
        linha.vigencia = vigencias.get(linha.versao_id)
    return marcar_como_privada(
        render(
            request,
            "interface/resultados.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "etapa": etapa,
                "linhas": linhas,
                "pagina": pagina,
                # A contestação superveniente vai ao lado da decisão, e não escondida na trilha:
                # quem consulta precisa saber que a origem foi questionada depois (FR-032).
                "contestados": resultado_selectors.contestacoes_supervenientes(linhas),
                # A reabilitação por recurso, nomeada na própria linha: a nota mudou porque um
                # recurso foi deferido, e quem lê o painel precisa saber disso sem sair da tela
                # (FR-077). Uma consulta para a Etapa inteira, e nenhuma por linha.
                "reabilitadas": _reabilitadas_da_etapa(edital, etapa_id),
                # **O histórico do par, para quem responde a um recurso** (FR-064). Sem ele, a
                # tela mostra a nota corrigida e cala sobre a que foi corrigida — e quem precisa
                # conferir o que a decisão alterou teria de sair do sistema para fazê-lo.
                "historicos": _historicos_superados(linhas, etapa_id),
                "consequencia": request.GET.get("consequencia") or "",
                # Os rótulos que **este** Edital publicou: quem consulta o Resultado tem direito ao
                # vocabulário do Edital, e não ao enum do domínio (FR-118).
                "rotulo_favoravel": rotulos(etapa)[0],
                "rotulo_desfavoravel": rotulos(etapa)[1],
                # A Alocação e a Etapa da trilha só para quem as abre (090, `FR-2062`).
                "pode_gerir_a_comissao": pode_gerir_a_comissao,
            },
        )
    )


def _historicos_superados(linhas, etapa_id):
    """`{inscricao_id: [linhas do par]}` — **somente** onde houve superação, numa consulta só.

    A leitura é feita só para quem tem sucessor: o par sem cadeia responde uma linha só, e pagar
    uma leitura por inscrição para descobrir isso devolveria à listagem o custo por linha que a
    012 tirou dela.

    **E é uma leitura para todos, e não uma por par.** A primeira versão chamava `historico_do_par`
    dentro do laço, e a página lista até vinte e cinco linhas: com metade delas vindas de recurso
    deferido, a tela pagava mais de uma dezena de consultas extras — e o custo crescia com o
    **sucesso** dos recursos, que é o que a instituição espera que aconteça (FR-061).
    """
    from processo_seletivo.resultados.application.selectors import historicos_dos_pares

    return historicos_dos_pares(
        [
            linha.inscricao_id
            for linha in linhas
            if getattr(linha, "resultado_anterior_id", None) is not None
        ],
        etapa_id,
    )


def _reabilitadas_da_etapa(edital, etapa_id):
    """`{inscricao_id: linha}` de quem voltou por recurso e é relevante para esta Etapa.

    Alcança **todas** as Etapas do Edital, e não só esta: quem foi reabilitada na Etapa 1 reaparece
    como pendência na Etapa 2, e é ali que a presidência precisa do aviso. Restringir à Etapa atual
    nomearia a reabilitação só onde ela já é evidente, e a esconderia onde ela surpreende.
    """
    from processo_seletivo.resultados.application.selectors import (
        reabilitacao_da_inscricao,
        reabilitadas_por_recurso,
    )

    return {
        identidade: reabilitacao_da_inscricao(resultado)
        for identidade, resultado in reabilitadas_por_recurso(edital=edital).items()
    }


def _decisoes_a_citar(edital, marco_id, marco):
    """O que a tela de emissão oferece para citar — e nada além.

    Só as providências **pendentes deste marco**: oferecer as já cumpridas convidaria a recitar por
    engano, e oferecer as de outro marco convidaria a liberar uma definitiva que ninguém corrigiu.
    """
    from processo_seletivo.divulgacao.models import PublicacaoResultado
    from processo_seletivo.recursos.application.selectors import decisoes_a_citar

    publicacoes = list(
        PublicacaoResultado.objects.filter(edital=edital, marco_id=marco_id).values_list(
            "id", flat=True
        )
    )
    return decisoes_a_citar(
        edital=edital, marco_id=marco_id, marco=marco, publicacoes_do_marco=publicacoes
    )


def _pode_ver_a_classificacao(ator, edital):
    """A porta das telas da 015, lida de fora delas.

    É o mesmo teste que `_edital_para_classificar` aplica, e existe separado porque as telas da
    017 precisam **oferecer ou não** o caminho antes de alguém batê-lo: link para porta fechada
    responde 404, e 404 não explica nada a quem o recebe (FR-022, E2E17-002).
    """
    return pode_gerir_comissao(ator, edital.processo) is not None or ator.can("auditoria:consultar")


def _edital_para_classificar(request, edital_id, *, somente_gestao=False, admite_conferencia=False):
    """A porta do marco: presidência ou auditoria lê; só a base de gestão emite.

    **O 404 fica com o escopo e com o que não existe**; falta de base é recusa explicada, como em
    toda porta desta família (033, `FR-478`). O identificador público do marco não confere
    autorização e, no POST, a aplicação volta a conferir a gestão depois de obter a trava.

    **Esta porta tem dois modos, e o conjunto de bases muda entre eles** (`FR-489`). Na consulta, a
    capacidade de auditoria é uma das bases aceitas; com `somente_gestao` — que é a maioria das
    chamadas, porque emitir é ato de quem gere — ela **não** serve. Recusar as duas com a mesma
    frase mandaria metade das pessoas pedir uma permissão que não abriria aquela tela.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, False
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    pode_emitir = pode_gerir_comissao(ator, edital.processo) is not None
    bases = BASES_DA_GESTAO_DA_COMISSAO if somente_gestao else BASES_DA_GESTAO_OU_AUDITORIA
    # **A conferência lê a condução** (115, FR-3595): o membro alocado entra na leitura, e o Perfil
    # que a alocação cobre é conferido por quem chama, depois de resolver o marco.
    confere = False
    if admite_conferencia and not somente_gestao:
        from processo_seletivo.comissoes.domain.autorizacao import (
            BASE_DA_ALOCACAO_A_CONFERENCIA,
            perfis_da_conferencia,
        )

        confere = perfis_da_conferencia(ator, edital) != set()
        bases = (*bases, BASE_DA_ALOCACAO_A_CONFERENCIA)
    require_authorization_base(
        pode_emitir or (not somente_gestao and ator.can("auditoria:consultar")) or confere,
        bases=bases,
    )
    return ator, edital, pode_emitir


def _recorte_pedido(edital, marco_id, pedido):
    """O recorte de `?lista=`, reduzido à grafia canônica — ou 404 (034, FR-499, FR-503).

    **Normalizar aqui, e não só no cálculo**, porque a tela faz duas perguntas com o mesmo recorte —
    "qual é o ato vigente?" e "qual é a proposta de agora?" — e elas precisam falar do mesmo. Pedida
    a Modalidade que o Perfil aponta como sendo a ampla, o cálculo a reduziria ao nulo e a busca do
    vigente continuaria procurando por ela: a tela mostraria a ordem da ampla ao lado de um vigente
    que nunca existiu.

    A derivação é a única (`editais/domain/recortes.py`), e é a mesma que a ocupação consome.

    **Marco que a norma vigente já não conhece devolve o pedido cru, e não 404.** A tela do marco
    removido existe de propósito (`015`, `E2E15-010`), e não há Perfil vigente contra o qual
    conferir recorte algum: exigi-lo aqui tornaria inalcançável justamente a tela do ato histórico,
    que é a que mais importa. O ato é buscado pela identidade, e não pela derivação.
    """
    from processo_seletivo.editais.domain.recortes import normalizar_recorte
    from processo_seletivo.publicacoes.application.selectors import effective_version

    lista_id = _identidade_ou_404(pedido)
    perfil, _ = _marco_publicado(edital, marco_id)
    if perfil is None:
        return lista_id
    try:
        return normalizar_recorte(
            effective_version(edital_id=edital.id).content,
            perfil_id=perfil["id"],
            lista_id=lista_id,
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        raise


def _recortes_navegaveis(edital, marco_id, *, rota, atual):
    """Os recortes do marco com o endereço de cada um — **derivados na view** (034, FR-497).

    **A decisão é da view, e não do template.** Repetir a derivação no template criaria duas
    verdades sobre a mesma lista, e elas divergem na primeira mudança: é a lição que a `033` pagou.
    O template recebe rótulo, endereço e qual é o atual, e não monta endereço nenhum.

    Devolve lista vazia quando o Perfil tem **um** recorte só. Um Edital sem reserva não ganha
    navegação nova — é a contraprova da `FR-493` vista na tela, e oferecer um seletor de um item
    seria dizer que há escolha onde não há.
    """
    from processo_seletivo.publicacoes.application.selectors import effective_version

    perfil, _ = _marco_publicado(edital, marco_id)
    if perfil is None:
        return []
    conteudo = effective_version(edital_id=edital.id).content
    recortes = recortes_do_perfil(conteudo, perfil_id=perfil["id"])
    if len(recortes) < 2:
        return []
    destino = reverse(rota, args=[edital.id, marco_id])
    return [
        {
            "lista_id": lista,
            "rotulo": rotulo,
            "href": destino if lista is None else f"{destino}?lista={lista}",
            "atual": lista == atual,
        }
        for lista, rotulo in com_o_nome_curto(recortes)
    ]


def _recortes_sem_inscrito(edital, marco_id):
    """Os recortes do marco que nenhuma inscrição declarou, em texto — `None` é a ampla (126).

    A mesma pergunta da condução do marco, feita pela convocação e pela ocupação: as três telas
    precisam dizer a mesma coisa da mesma lista (FR-4020, FR-4024, FR-4026). Marco que a norma
    vigente não conhece não tem recorte sem inscrito: a tela do ato histórico continua como é.
    """
    conteudo, perfil, marco_publicado = conducao_do_marco.marco_publicado(edital, marco_id)
    if perfil is None:
        return set()
    return {
        str(lista) if lista else None
        for lista in conducao_do_marco.recortes_sem_inscrito(
            edital, conteudo, perfil, marco_publicado
        )
    }


def _navegacao_do_recorte(edital, marco_id, *, rota, atual):
    """`{recortes, recorte_atual, url_do_recorte}` — o que a navegação lê, derivado junto.

    **Juntas de propósito.** A tela do corte recebeu, numa primeira versão, só `recortes`, e o
    cabeçalho dela saiu com *"Recorte:"* seguido de nada: o template lia `recorte_atual`, que
    ninguém tinha passado, e o mecanismo trata variável ausente como vazia. Não houve erro, exceção
    nem teste vermelho — só uma tela que deixou de dizer em qual recorte se está, que é metade do
    que a `FR-497` pede. Foi o percurso do `quickstart` que o pegou.

    **`url_do_recorte` é o endereço desta mesma tela no recorte em que se está**, e existe para que
    nenhum template monte endereço com `?lista=` na mão. Quem volta de uma confirmação tem de voltar
    ao recorte que estava confirmando: um "Cancelar e voltar" que perde a `?lista=` devolve a pessoa
    à ampla concorrência, e ela reabre a conferência do recorte errado sem perceber.

    **Ela é calculada fora da lista de navegação, e não a partir dela.** A lista é vazia quando o
    Perfil tem um recorte só — é a contraprova da `FR-493` —, e derivar o endereço dali faria a
    volta sumir justamente no Edital sem reserva, que é onde ela sempre funcionou.
    """
    recortes = _recortes_navegaveis(edital, marco_id, rota=rota, atual=atual)
    return {
        "recortes": recortes,
        "recorte_atual": next((item for item in recortes if item["atual"]), None),
        "url_do_recorte": _url_no_recorte(edital, marco_id, rota=rota, lista_id=atual),
    }


def _url_no_recorte(edital, marco_id, *, rota, lista_id):
    """O endereço de uma tela do marco num recorte — `None` é a ampla concorrência, sem `?lista=`.

    À parte de `_navegacao_do_recorte` porque o Ato de classificação precisa só dele (088): pedir a
    navegação inteira leria os recortes do Perfil para descartá-los.
    """
    destino = reverse(rota, args=[edital.id, marco_id])
    return f"{destino}?lista={lista_id}" if lista_id else destino


@require_http_methods(["GET"])
def ordenacao(request, edital_id, marco_id):
    """Calcula a ordem vigente de **um recorte**, sem constituir ato algum (015, FR-022).

    **O recorte vem em `?lista=`**, como na tela do corte (034, `FR-497`). A rota do corte já
    declarava esse padrão por escrito — "um marco de cotas tem três, e cada um tem a sua faixa" —, e
    inventar uma segunda gramática para a mesma coisa seria criar duas maneiras de dizer o mesmo.
    Ausente, o recorte é a ampla concorrência, que é o que esta tela sempre mostrou.
    """
    ator, edital, pode_emitir = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # **Marco de sorteio não se ordena por aqui, e a porta é esta.** A tela da `015` pende do
    # marco, e o Edital publica em quais marcos a ordem nasce de sorteio: aberta num deles, ela
    # calculava a ordem por Etapas e oferecia "Emitir ordem". O ato saía com `origem=COMPUTADO` e
    # `lista_id` nulo — que é exatamente a raiz que o sorteio da ampla concorrência precisa —, e
    # `constituir_sorteio` passava a recusar o certame inteiro com `ordering_act_already_exists`.
    # Não havia volta: a tabela é append-only, e a sucessão de um ato sorteado nasce da anulação
    # de um sorteio que nunca existiu (`021`, `D-006`, `FR-069`).
    if _e_marco_de_sorteio(edital, marco_id):
        return redirect(reverse("interface:sorteio", args=[edital_id, marco_id]))
    lista_id = _recorte_pedido(edital, marco_id, request.GET.get("lista"))
    return _pagina_da_lista(request, ator, edital, marco_id, lista_id, pode_emitir)


def _pagina_da_lista(
    request, ator, edital, marco_id, lista_id, pode_emitir, *, recusa=None, status=200
):
    """A lista, e a conferência dela: o conteúdo, as consequências e o botão que confirma (273).

    **Uma página só para ler e para a recusa.** Quando o cálculo muda entre a leitura e o clique, o
    envio volta aqui, sem gravar: `recusa` traz o retrato que a pessoa tinha lido, o motivo e as
    decisões que tinha informado (FR-17702). A assinatura e a chave são sempre as desta página.
    """
    try:
        estado = estado_do_marco(edital=edital, marco_id=marco_id, lista_id=lista_id)
    except DomainError as erro_da_leitura:
        if erro_da_leitura.status == 404:
            raise Http404 from erro_da_leitura
        raise
    proposta = estado["proposta"] or {"posicoes": [], "sem_posicao": []}
    navegacao = _navegacao_do_recorte(edital, marco_id, rota="interface:ordenacao", atual=lista_id)
    vazia = lista_vazia.da_proposta(estado["proposta"]) if estado["proposta"] else None
    sem_resultado = _ordem_sem_resultado(edital, estado, pode_emitir, vazia=vazia)
    erro = request.session.pop("erro_da_ordenacao", None)
    resultado = request.session.pop("resultado_da_ordenacao", None)
    corte = _corte_do_marco(edital, marco_id, estado["marco"], lista_id=lista_id)
    return marcar_como_privada(
        render(
            request,
            "interface/ordenacao.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "perfil": estado["perfil"],
                "marco": estado["marco"],
                "lista_id": lista_id,
                **navegacao,
                # Em que pé a lista está, em uma frase (273, FR-17703).
                "avanca": conducao_do_marco.avanca(estado["marco"]),
                "url_de_quem_avanca": _url_no_recorte(
                    edital, marco_id, rota="interface:corte", lista_id=lista_id
                ),
                "situacao": conteudo_da_conferencia.situacao_da_lista(
                    estado, vazia=vazia, sem_resultado=sem_resultado
                ),
                # **A ordem única que já existe neste marco, quando este recorte não tem a sua**
                # (`FR-504`, `T032`). O ato da ampla não é corrigido nem substituído: emitir a
                # ordem deste recorte é ato novo, e o da ampla continua vigente. A tela diz isso em
                # vez de oferecer um conserto que a imutabilidade não permite — e a frase é
                # verdadeira tanto para o Edital do acervo quanto para o que está em andamento.
                "ordem_unica_do_marco": (
                    ato_vigente(edital=edital, marco_id=marco_id, lista_id=None)
                    if lista_id and estado["vigente"] is None
                    else None
                ),
                # As pessoas, o porquê, as regras, o limite e o que olhar antes (228; 273).
                **_porque_da_lista(
                    edital, estado, lista_id, corte, pode_emitir, sem_resultado, vazia=vazia
                ),
                "ato_vigente": estado["vigente"],
                "obsoleto": estado["obsoleto"],
                "recomputavel": estado["recomputavel"],
                "divergencias": estado["divergencias"],
                "posicoes_divergentes": estado["posicoes_divergentes"],
                "pode_emitir": pode_emitir,
                # **De quem é o ato de divulgar, lido contra quem está olhando** (033, `FR-477`).
                # Esta tela manda o operador à do ato, três vezes, para divulgar. Quem a lê é a
                # presidência — que é justamente quem **não** divulga na configuração segregada,
                # porque `resultado:publicar` não decorre de `comissao:gerir` nem da presidência.
                # Mandá-la a uma tela onde não haverá botão é o beco que o `ACH-38` descreve, e a
                # correção não é esconder a instrução: é dizer de quem o ato é.
                "pode_divulgar": ator.can("resultado:publicar"),
                # **A quem pedir a emissão, pelo mecanismo** (037, `FR-486`, `FR-543a`). A tela
                # escrevia esta frase à mão e reproduzia o que `frase_do_aviso` produz das mesmas
                # bases — duas redações para o mesmo pedido, que divergiriam na primeira que
                # alguém melhorasse. Montada aqui, ela é a mesma das outras conduções, e traz a
                # oração do ato que faltava.
                #
                # **É aviso, e não recusa**: a tela informa de quem é o ato a quem não o pratica;
                # ninguém tentou emitir nada para chegar até aqui.
                "conducao_para_emitir": frase_do_aviso(
                    BASES_DA_GESTAO_DA_COMISSAO,
                    acao="Classificar a lista deste marco",
                    que="a classifique",
                ),
                # As providências a jusante pendentes deste marco: a emissão as oferece para que o
                # ato as cite, e é a citação **publicada** que prova o cumprimento (FR-089, T-015).
                "decisoes_a_citar": _decisoes_a_citar(edital, marco_id, estado["marco"]),
                # O que a pessoa tinha informado, e o que mudou desde o que ela leu: só na volta do
                # envio recusado (273, FR-17702).
                "recusada": recusa is not None,
                # Outra pessoa praticou o ato antes, e ele está em dia: pedir que se confirme de
                # novo faria refazer, com motivo, uma classificação igual.
                "ja_classificada": (
                    recusa is not None and estado["vigente"] is not None and not estado["obsoleto"]
                ),
                "motivo": (recusa or {}).get("motivo", ""),
                "decisoes_marcadas": (recusa or {}).get("decisoes", []),
                "mudanca_desde_a_leitura": (
                    _o_que_mudou_desde_a_leitura(edital, estado, lista_id, recusa["retrato"])
                    if recusa and recusa["retrato"]
                    else None
                ),
                "resultado": resultado,
                # Quem só voltou à página lê o que vem depois, e publica pelo registro do ato, como
                # a página já diz: aqui há estado, e não publicação (017, SC-002).
                "proximo_nesta_lista": _proximo_nesta_lista(
                    edital,
                    ator,
                    marco_id,
                    lista_id,
                    recem=resultado is not None,
                    publica_aqui=resultado is not None,
                ),
                # **A recusa da `128` não é dita duas vezes** (R-4): o bloco que fica no lugar do
                # formulário já traz a frase, e é ele que recebe o foco.
                "erro": None if sem_resultado and erro == sem_resultado["frase"] else erro,
                "sem_resultado": sem_resultado,
                "sem_resultado_em_destaque": bool(sem_resultado and erro == sem_resultado["frase"]),
                "chave_idempotencia": uuid4().hex,
                "confirmacao_do_calculo": (
                    assinatura_da_proposta(proposta, ato_vigente=estado["vigente"])
                    if estado["proposta"] is not None
                    else ""
                ),
                "historico": historico_da_ordenacao(
                    edital=edital, marco_id=marco_id, lista_id=lista_id
                ),
                # Emitir não divulga, e a tela nunca dizia isso. Depois de um recurso deferido, a
                # sucessão do ato deixava a divulgação pública para trás — a página do candidato
                # seguia afirmando "Este é o resultado vigente" com a ordem anterior — e o marco
                # respondia apenas "Ordem emitida", sem mencionar publicação em lugar nenhum
                # (auditoria de 13/09). O estado é a correção; o botão sozinho não era.
                **_divulgacao_do_marco(edital, marco_id, estado["vigente"], lista_id=lista_id),
                # **A obsolescência do corte aparece ao abrir o marco** (014, UX-027). Sem isto,
                # quem sucede a ordem não fica sabendo que a faixa emitida leu o ato anterior:
                # descobriria ao tentar conduzir a Etapa governada, e a recusa chegaria no meio do
                # trabalho em vez de na tela que existe para conferir o marco.
                **corte,
            },
            status=status,
        )
    )


def _porque_da_lista(edital, estado, lista_id, corte, pode_emitir, sem_resultado, *, vazia):
    """O que a página da lista diz além da ordem (228, FR-13000 a FR-13023, FR-13050).

    Nada recalcula a ordem: a explicação confere-se com a proposta que a página já tem, e a faixa é
    a definida, quando foi emitida sobre esta mesma ordem, ou a prevista.
    """
    proposta = estado["proposta"]
    if proposta is None or not estado["recomputavel"]:
        return {}
    versao, marco, perfil = proposta["versao"], proposta["marco"], proposta["perfil"]
    conteudo = versao.content
    explicada = explicacao_da_ordem.da_proposta(proposta)
    textos = porque_da_ordem.textos_dos_criterios(
        conteudo, perfil_id=perfil["id"], marco_id=marco["id"]
    )
    # A faixa definida só vale na linha quando a ordem mostrada é a que ela leu: com o ato obsoleto,
    # o que a tabela mostra é o cálculo novo, e a faixa dele ainda não existe. **O corte obsoleto
    # por outra causa continua valendo** até a geração que o suceda, e a página já avisa dele.
    geracao = corte["geracao_do_corte"]
    vigente = estado["vigente"]
    if geracao and (
        estado["obsoleto"] or vigente is None or str(geracao[0].ato_id) != str(vigente.id)
    ):
        geracao = ()
    lida = porque_da_ordem.faixa_da_ordem(
        conteudo=conteudo,
        marco=marco,
        perfil_id=perfil["id"],
        lista_id=lista_id,
        posicoes=proposta["posicoes"],
        sem_posicao=proposta["sem_posicao"],
        geracao=geracao,
    )
    participantes = {str(item) for item in proposta["universo"]["participants"]}
    a_classificar = estado["vigente"] is None or estado["obsoleto"]
    campo = conducao_do_marco.lista_para_o_formulario(lista_id)
    lista = conteudo_da_conferencia.pessoas_da_lista(
        edital,
        proposta,
        {"faixa": lida, "explicada": explicada, "textos": textos},
        campo=campo,
        rotulo=_rotulo_do_recorte(conteudo, perfil["id"], lista_id),
        vazia=vazia,
    )
    nao_chegaram = lista["quantas_de_fora"] - len(proposta["sem_posicao"])
    return {
        "lista": lista,
        "regras_da_ordem": porque_da_ordem.regras(
            conteudo=conteudo,
            perfil=perfil,
            marco=marco,
            lista_id=lista_id,
            consideradas=len(participantes),
            textos=textos,
            lida=lida if proposta["posicoes"] else None,
            tem_reservas=len(recortes_do_perfil(conteudo, perfil_id=perfil["id"])) > 1,
            de_fora=nao_chegaram,
        )
        if participantes
        else [],
        # O que a tela mostra, para a recusa dizer o que mudou desde ela (229).
        "retrato": mudanca_do_calculo.compor(proposta, lida, ato_vigente=vigente)
        if pode_emitir
        else "",
        # O efeito de suceder o ato vigente, com quem troca de lado na faixa dele (229, FR-13106).
        "mudanca_no_ato": mudanca_do_calculo.desde_o_ato(
            edital, vigente, proposta, lida, ate_o_corte=_fim_da_faixa(corte, vigente)
        )
        if estado["obsoleto"]
        else None,
        "alertas_da_ordem": porque_da_ordem.alertas(
            proposta, lida, explicada, textos, edital=edital, pode_distribuir=pode_emitir
        )
        if a_classificar and not sem_resultado
        else [],
    }


def _rotulo_do_recorte(conteudo, perfil_id, lista_id):
    return dict(recortes_do_perfil(conteudo, perfil_id=perfil_id)).get(lista_id, "")


def _o_que_mudou_desde_a_leitura(edital, estado, lista_id, retrato):
    """Quem mudou entre a página que a pessoa leu e a de agora (229, FR-13104)."""
    proposta = estado["proposta"]
    if proposta is None:
        return None
    _, lida = conducao_do_marco.o_que_olhar(edital, proposta, lista_id)
    return mudanca_do_calculo.desde_a_leitura(
        edital, retrato, proposta, lida, ato_vigente=estado["vigente"]
    )


def _fim_da_faixa(corte, vigente):
    """A última posição da faixa definida sobre o ato vigente, ou `None` sem ela.

    A faixa definida em mais de uma vez não se compara: a prevista só sabe da primeira, e todo mundo
    que entrou depois pareceria sair.
    """
    geracao = corte["geracao_do_corte"]
    if len(geracao) != 1 or str(geracao[0].ato_id) != str(vigente.id):
        return None
    return geracao[0].ultima_posicao


def _divulgacao_do_marco(edital, marco_id, ato_vigente, *, lista_id=None):
    """Se o que está divulgado corresponde ao ato vigente deste marco, na forma do contexto.

    **Estado, e não ação.** A `017`, SC-002, declara que a tela de cálculo não oferece publicar, e
    o cenário de aceitação põe a ação na tela do ato. O que faltava aqui nunca foi o botão: era o
    operador não ter como saber que o ato e a divulgação tinham se separado — e descobrir isso pela
    página do candidato, que seguia afirmando "Este é o resultado vigente" com a ordem anterior.

    **A derivação saiu daqui, e o que a tela faz com ela não mudou** (`038`, `FR-557`). Ela vivia
    neste ajudante privado, e a Supervisão passou a precisar da mesma resposta para o `UX-066`:
    duas cópias divergiriam na primeira mudança, e a tela mandaria divulgar enquanto o painel
    diria que está tudo publicado. O que resta aqui é o envelope do contexto do template.
    """
    return {
        "divulgacao": divulgacao_do_ato(
            edital=edital, marco_id=marco_id, ato=ato_vigente, lista_id=lista_id
        )
    }


def _com_o_corte(edital, marco, recortes):
    """Acrescenta a cada recorte o estado da faixa dele, sem exigir uma visita por lista (UX-029).

    Uma leitura por recorte, e não por participante: são no máximo as listas que o Perfil declara,
    e é a mesma pergunta que a tela do corte faz para um deles.
    """
    if not (marco or {}).get("cutRule"):
        return recortes
    perfil_id = _perfil_do_marco(edital, marco["id"])
    for recorte in recortes:
        estado = estado_do_corte(
            edital=edital,
            perfil_id=perfil_id,
            marco_id=marco["id"],
            lista_id=recorte.get("lista_id") or None,
        )
        recorte["corte"] = {
            "faixas": estado["geracao"],
            "obsoleto": estado["obsoleto"],
            "causas": estado["causas"],
        }
    return recortes


def _corte_do_marco(edital, marco_id, marco, *, lista_id=None):
    """O estado da faixa vigente **deste recorte**, ou nada quando o marco não corta (014, UX-027).

    O recorte entra porque a faixa é dele (034, `FR-497`): sem ele, a tela do recorte de PPI
    anunciaria a obsolescência da faixa da ampla, que é de outra cadeia.
    """
    if not (marco or {}).get("cutRule"):
        return {"corte_obsoleto": False, "causas_do_corte": [], "geracao_do_corte": []}
    # **O marco removido chega aqui com a regra que tinha** (046): `estado_do_marco` devolve o marco
    # histórico, para a tela do ato que a norma vigente já não conhece (`015`, `E2E15-010`). Ele não
    # tem faixa vigente a mostrar, e resolver o Perfil pela norma vigente devolvia 404 — a tela do
    # ato histórico quebrava justamente quando o marco cortava, que a `046` tornou o caso comum.
    perfil, _ = _marco_publicado(edital, marco_id)
    if perfil is None:
        return {"corte_obsoleto": False, "causas_do_corte": [], "geracao_do_corte": []}
    estado = estado_do_corte(
        edital=edital,
        perfil_id=perfil["id"],
        marco_id=marco_id,
        lista_id=lista_id,
    )
    return {
        "corte_obsoleto": estado["obsoleto"],
        "causas_do_corte": estado["causas"],
        "tem_corte": bool(estado["geracao"]),
        "geracao_do_corte": estado["geracao"],
    }


def _marco_publicado(edital, marco_id):
    """`(perfil, marco)` como o Edital em vigor os publica, ou `(None, None)`.

    Devolver em vez de recusar porque nem todo chamador quer 404: a tela do marco removido existe
    justamente para o marco que a norma vigente já não conhece (`015`, `E2E15-010`).

    **A busca mora em `conducao_do_marco.marco_publicado`** (049): a tela do marco precisava da
    mesma pergunta com o conteúdo junto, e duas varreduras iguais divergiriam na primeira mudança.
    """
    _, perfil, marco_publicado = conducao_do_marco.marco_publicado(edital, marco_id)
    return perfil, marco_publicado


def _e_marco_de_sorteio(edital, marco_id):
    """Se o Edital em vigor declara que a ordem daquele marco nasce de sorteio (`021`, `FR-014`).

    A pergunta é do **Edital publicado**, e não do que já foi emitido: um marco de sorteio ainda
    sem ato nenhum é o caso perigoso — é nele que a tela da `015` calculava uma ordem por Etapas
    para um marco que só o sorteio ordena.
    """
    from processo_seletivo.publicacoes.application.selectors import effective_version

    perfil, _ = _marco_publicado(edital, marco_id)
    if perfil is None:
        return False
    # **Pela resolução, e não pela chave do marco** (030, FR-429). Um marco que referencia o método
    # comum do Edital não tem `drawMethod` próprio, e ler a chave dele concluiria que ele não
    # sorteia — a tela da `015` voltaria a calcular uma ordem por Etapas para um marco que só o
    # sorteio ordena, que é o caso perigoso que esta função existe para desviar.
    return marcos.marco_ordena_por_sorteio(
        effective_version(edital_id=edital.id).content,
        perfil_id=perfil["id"],
        marco_id=marco_id,
    )


def _perfil_do_marco(edital, marco_id):
    """Resolve o pai normativo do marco sem depender da linha de elaboração."""
    perfil, _ = _marco_publicado(edital, marco_id)
    if perfil is None:
        raise Http404
    return perfil["id"]


@require_http_methods(["POST"])
def emitir_ordenacao(request, edital_id, marco_id):
    """Constitui o cálculo do servidor e volta à leitura pelo padrão POST-redirect-GET.

    **A página da lista é a conferência** (273, D-001). Ela mostra a ordem inteira, quem fica de
    fora e as consequências, e o botão dela confirma; a tela do meio, que repetia as contagens,
    saiu. O envio continua precisando de `confirmar=1`: o de uma página aberta antes disso, que
    pedia a conferência, não grava e volta à lista.
    """
    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # Marco de sorteio não passa por aqui — ver a porta em `ordenacao`. Fechar só o GET deixaria
    # esta rota alcançável por quem tivesse a tela antiga aberta, e é ela que grava o ato.
    if _e_marco_de_sorteio(edital, marco_id):
        return redirect(reverse("interface:sorteio", args=[edital_id, marco_id]))
    # **O recorte vem no POST, e o destino volta para ele** (034, `FR-490`). Sem isso, emitir a
    # ordem de PPI devolveria o operador à tela da ampla — e a confirmação seria recomposta sobre
    # outro recorte, que é exatamente o que a `FR-495` existe para impedir.
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    destino = reverse("interface:ordenacao", args=[edital_id, marco_id]) + (
        f"?lista={lista_id}" if lista_id else ""
    )
    chave = request.POST.get("chave_idempotencia") or uuid4().hex
    motivo = request.POST.get("motivo", "")
    decisoes = request.POST.getlist("decisao")
    confirmacao_do_calculo = request.POST.get("confirmacao_do_calculo", "")
    if request.POST.get("confirmar") != "1":
        return redirect(destino)
    try:
        resultado = emitir_ordem(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=_perfil_do_marco(edital, marco_id),
            marco_id=marco_id,
            lista_id=lista_id,
            idempotency_key=chave,
            correlation_id=getattr(request, "correlation_id", ""),
            confirmacao_do_calculo=confirmacao_do_calculo,
            motivo=motivo,
            # As decisões que este ato executa. A tela as oferece; gravá-las é do comando, na mesma
            # transação do ato — citação é proveniência, e não passo humano separado (FR-089).
            decisoes=decisoes,
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        if recusa.code in mudanca_do_calculo.RECUSAS:
            # **A recusa mostra o que mudou, na própria página** (229, FR-13104; 273, FR-17702),
            # com o que a pessoa tinha escrito: redirecionar perderia os dois.
            return _pagina_da_lista(
                request,
                ator,
                edital,
                marco_id,
                lista_id,
                True,
                recusa={
                    "motivo": motivo,
                    "decisoes": decisoes,
                    "retrato": request.POST.get("retrato", ""),
                },
                status=recusa.status,
            )
        request.session["erro_da_ordenacao"] = recusa.detail
        return redirect(destino)
    request.session["resultado_da_ordenacao"] = {
        **resultado,
        **_posicoes_do_ato_emitido(resultado),
    }
    return redirect(destino)


def _ordem_sem_resultado(edital, estado, pode_emitir, *, vazia=None):
    """O impedimento da `128` para a tela da ordem, e o caminho até a distribuição (FR-4212).

    **Prever não é autorizar**, e não esconder: a ordem calculada continua na tela (FR-4214), e o
    comando recusa sozinho. O link vai só a quem tem a base de gestão da comissão, que é a mesma que
    a distribuição exige (FR-4213); para os outros, ele levaria a uma recusa (FR-476 da `033`).
    """
    if estado["proposta"] is None or not estado["recomputavel"]:
        return None
    achado = ordem_sem_resultado.impedimento(estado["proposta"])
    if achado is None:
        # **O cotista à espera da verificação também impede** (225), e a frase é a do comando: sem
        # ela, a página diria "pronta" do que ele recusa. Em dia, não há o que prever.
        if estado["vigente"] is None or estado["obsoleto"]:
            try:
                ordem_antes_da_verificacao.recusar(
                    edital=edital,
                    conteudo=estado["proposta"]["versao"].content,
                    perfil_id=estado["proposta"]["perfil"]["id"],
                    marco_id=estado["proposta"]["marco"]["id"],
                )
            except DomainError as recusa:
                return {"frase": recusa.detail, "etapas": [], "distribuicoes": []}
        # **A lista vazia com alguém ainda à espera é a mesma situação** (265): falta resultado, e o
        # caminho é a Etapa que o deve.
        vazia = vazia or lista_vazia.da_proposta(estado["proposta"])
        if vazia is None or vazia.motivo != lista_vazia.ESPERAM:
            return None
        achado = {"frase": lista_vazia.frase_da_espera(vazia), "etapas": vazia.espera.etapas}
    return {
        **achado,
        "distribuicoes": (
            [
                (nome, reverse("interface:distribuicao", args=[edital.id, etapa_id]))
                for etapa_id, nome in achado["etapas"]
            ]
            if pode_emitir
            else []
        ),
    }


def _posicoes_do_ato_emitido(resultado):
    """Quantos **o ato emitido** posicionou e quantos ficaram sem posição (126, FR-4015).

    Do ato que o comando devolveu, e não do vigente: outra emissão entre o comando e esta leitura —
    ou a repetição do envio, que devolve o desfecho da primeira — faria a mensagem dizer os números
    de outro ato. Uma consulta só.
    """
    from django.db.models import Count, Q

    from processo_seletivo.classificacao.models import PosicaoNaOrdem

    ids = (resultado or {}).get("ids") or []
    if not ids:
        return {}
    contagem = PosicaoNaOrdem.objects.filter(ato_id=ids[0]).aggregate(
        total=Count("id"), com=Count("id", filter=Q(posicao__isnull=False))
    )
    return {"comPosicao": contagem["com"], "semPosicao": contagem["total"] - contagem["com"]}


@require_http_methods(["GET"])
def corte_historico(request, edital_id, corte_id):
    """Um corte pela identidade dele — sucedido ou vigente —, com a proveniência inteira (UX-024).

    **Lido pela versão que ele congelou**, e não pela vigente: uma Retificação que renomeie o
    Perfil, o marco ou a Modalidade do recorte não reescreve como um corte antigo é lido. É a mesma
    regra que a `015` aplica ao ato de ordenação, e pela mesma razão — o ato é imutável, e a
    leitura dele também precisa ser.

    A reprodução aparece aqui porque é onde ela serve: registrar o que foi usado e **chegar de novo
    ao mesmo resultado** são coisas distintas, e a segunda é o que a Constituição pede (FR-199).
    """
    ator, edital, _ = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    corte = corte_por_id(edital=edital, corte_id=corte_id)
    if corte is None:
        raise Http404
    itens = [
        {
            "inscricao_id": str(item.inscricao_id),
            "posicao": item.posicao,
            "consequencia": item.consequencia,
            "motivo": item.motivo,
            "excedente_por_empate": item.excedente_por_empate,
        }
        for item in corte.itens.all().order_by("posicao", "inscricao_id")
    ]
    _com_a_inscricao(itens)
    _com_a_causa(corte, itens)
    reproduzido = reproduzir_corte(corte)
    return marcar_como_privada(
        render(
            request,
            "interface/corte_historico.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "corte": corte,
                "nomes": nomes_do_corte(corte),
                "regra": (corte.universo or {}).get("cutRule") or {},
                "universo": corte.universo or {},
                "itens": itens,
                "governa_etapa": corte.etapa_governada_id is not None,
                "geracao": geracao_do_corte(corte),
                # Quem abre um corte histórico precisa ler, **antes** dos valores, que a geração
                # dele já foi sucedida — sem isso dá para citar uma faixa superada sem perceber.
                "sucessores": list(corte.sucessores.all()) if corte.raiz_id is None else [],
                "reproduzido": reproduzido,
                "divergencias": divergencias_da_reproducao(corte, reproduzido=reproduzido),
            },
        )
    )


def _com_a_inscricao(itens):
    """Põe protocolo e nome ao lado da posição, no lugar do identificador interno (014, UX-025).

    O cálculo do corte é do domínio e não conhece `Inscricao` — ele fala em identidades, e é assim
    que o ato as congela. Quem lê a tela, porém, procura o protocolo: a tabela mostrava catorze
    UUIDs, e conferir quem progrediu exigia traduzi-los por fora (E2E14-006). Uma consulta só,
    como a tela do ato de ordenação faz na mesma coluna.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    por_identidade = {
        str(inscricao.id): inscricao
        for inscricao in Inscricao.objects.filter(
            id__in=[item["inscricao_id"] for item in itens]
        ).only("id", "protocolo", "nome")
    }
    for item in itens:
        item["inscricao"] = por_identidade.get(item["inscricao_id"])
    return itens


@require_http_methods(["GET"])
def percurso_da_inscricao(request, edital_id, inscricao_id):
    """Onde uma pessoa está no certame, e por quê (230).

    **A porta é a da classificação** (FR-13201): presidência, gestão da comissão ou auditoria. A
    ficha da inscrição pede a permissão do Gestor e mostra os dados pessoais; aqui não há CPF, data
    de nascimento nem documento.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    ator, edital, _ = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # O rascunho não é participação, e quem o começou ainda não se apresentou à comissão.
    inscricao = (
        Inscricao.objects.filter(pk=inscricao_id, edital=edital)
        .exclude(status=Inscricao.Status.RASCUNHO)
        .first()
    )
    if inscricao is None:
        raise Http404
    return marcar_como_privada(
        render(
            request,
            "interface/percurso.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "inscricao": inscricao,
                "percurso": percurso.montar(edital, inscricao),
            },
        )
    )


def _por_qual_lista_segue(edital, marco_id, lista_id, itens):
    """`{inscrição: outra lista}` de quem não avança por esta e segue por outra (230, FR-13207)."""
    fora = [item for item in itens if item["consequencia"] != "PROGREDIU"]
    perfil, _ = _marco_publicado(edital, marco_id)
    if not fora or perfil is None:
        return {}
    rotulos = dict(
        recortes_do_perfil(effective_version(edital_id=edital.id).content, perfil_id=perfil["id"])
    )
    # Uma lista só: não há outra por onde seguir, e a consulta seria à toa.
    if len(rotulos) < 2:
        return {}
    return percurso.segue_por(
        edital,
        perfil_id=perfil["id"],
        marco_id=marco_id,
        lista_id=lista_id,
        inscricoes=[item["inscricao_id"] for item in fora],
        rotulos=rotulos,
    )


def _identidade_ou_404(valor):
    """Uma identidade vinda da URL ou do formulário, ou `None` — e nunca lixo para o ORM.

    `?lista=abc` chegava ao banco como filtro de UUID e virava 500. O identificador público não
    confere autorização **e** não derruba o servidor: o que não é identidade é ausência.
    """
    if not valor:
        return None
    try:
        return str(UUID(str(valor)))
    except (TypeError, ValueError) as erro:
        raise Http404 from erro


def _inteiro_do_formulario(valor):
    """O que o campo numérico traz, ou `0` — a recusa é do domínio, e não do `int()`."""
    try:
        return int(str(valor).strip())
    except (TypeError, ValueError):
        return 0


def _caminho_da_recusa_do_corte(codigo, *, edital, ator, para_a_ordenacao):
    """Qual caminho acompanha **aquela** recusa da tela do corte (037, `FR-539a`, `FR-539b`).

    São **três** recusas passando pelo mesmo bloco, e até aqui as três recebiam o mesmo caminho.
    Ele resolve duas — falta a ordem, ou ela está obsoleta —, e as duas se resolvem na
    classificação do recorte. A terceira pede **conteúdo do Edital**: num Edital publicado a regra
    de corte não se edita, ela muda por Retificação.

    **Ela era inalcançável até agora**, porque sem regra não havia caminho até esta tela. A
    `FR-538` a tornou alcançável — e mandar quem a lê para a classificação entregaria, no fim do
    caminho aberto para remover um beco, um segundo caminho que não resolve. É o `ACH-40` outra
    vez, criado pela correção do `ACH-46`.

    **O alcance é o de retificar, e não o de classificar** (`FR-539b`). Quem classifica pode não
    poder retificar, e a capacidade que governa esta tela — a de classificar, `FR-540` — é outra,
    a dez linhas de distância. Oferecer o caminho a quem não o abre reabriria, dentro da correção
    de um beco, o beco que a `033` fechou. Não o alcançando, o que se recebe é a frase que diz a
    quem pedir, pelo mecanismo único e não redigida aqui (`FR-543`).
    """
    if codigo != "marco_sem_regra_de_corte":
        return {"url": para_a_ordenacao, "rotulo": "Ir para a classificação desta lista"}, ""
    if acoes.pode_retificar(edital, ator):
        return {
            "url": reverse("interface:retificar", args=[edital.id]),
            "rotulo": "Retificar o Edital para dizer quantas passam",
        }, ""
    return None, CONDUCAO_DA_RETIFICACAO


def _corte_governa_etapa(edital, marco_id, proposta):
    """Se o corte leva a uma Etapa, ou se define quem pode ser convocado (152, FR-5827).

    Da regra que a proposta já leu; sem proposta, porque o cálculo recusou, do marco publicado.
    """
    from processo_seletivo.classificacao.domain.faixa import etapa_governada
    from processo_seletivo.interface import conducao_do_marco

    if proposta:
        regra = proposta["regra"]
    else:
        _, _, marco = conducao_do_marco.marco_publicado(edital, marco_id)
        regra = (marco or {}).get("cutRule")
    return etapa_governada(regra) is not None


@require_http_methods(["GET"])
def corte(request, edital_id, marco_id):
    """Calcula a faixa para conferência, sem constituir ato algum (014, FR-190).

    Abrir a tela **não emite**: é o mesmo desenho da ordem, e pela mesma razão — um corte
    regenerado em silêncio quando a tela abre mudaria, sozinho, quem participa da Etapa seguinte.
    """
    ator, edital, pode_emitir = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # **Pela derivação única, e não só por `_identidade_ou_404`** (034, `FR-499`). Antes, um
    # identificador bem formado que não fosse Modalidade alguma do Perfil chegava ao corte como
    # recorte vazio — indistinguível de um recorte legítimo sem ordem, o que esconde erro de
    # digitação. E a Modalidade declarada como ampla, que o cálculo da linha já apelida para a linha
    # geral, procurava um ato vigente que nunca existiria.
    lista_id = _recorte_pedido(edital, marco_id, request.GET.get("lista"))
    return _pagina_de_quem_avanca(request, ator, edital, marco_id, lista_id, pode_emitir)


def _pagina_de_quem_avanca(
    request, ator, edital, marco_id, lista_id, pode_emitir, *, recusa_do_envio=None, status=200
):
    """Quem avança nesta lista, e o botão que o define (273, FR-17720 a FR-17724).

    **A página é a conferência**, como a da lista: a frase que explica o número, quem está no
    limite, as pessoas e as consequências, antes do botão. `recusa_do_envio` é a volta do envio que
    encontrou outra conta: traz o que a pessoa tinha lido e o motivo que escreveu, e nada se grava.
    """
    perfil_id = _perfil_do_marco(edital, marco_id)
    _, perfil, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    # O estado traz a geração **e** as causas da obsolescência na mesma leitura: perguntá-las em
    # dois lugares daria duas respostas para a mesma faixa (014, UX-027).
    estado = estado_do_corte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    geracao = estado["geracao"]
    proposta, recusa, codigo_da_recusa, empatadas = None, None, "", []
    try:
        proposta = calcular_corte(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
    except DomainError as erro:
        if erro.status == 404:
            raise Http404 from erro
        # A recusa é **mostrada**, e não devolvida como erro de servidor: "este marco não corta" e
        # "a ordem está obsoleta" são estados legítimos da tela, e quem os lê precisa do motivo.
        recusa = erro.detail
        # **O código, e não só a frase** (037, `FR-539a`). A frase nasce no domínio e não muda; o
        # que passa a depender de qual recusa é o **caminho** que a tela anexa a ela.
        codigo_da_recusa = erro.code
        empatadas = _empatadas_no_limite(edital, marco_id, lista_id, erro)
    campo = conducao_do_marco.lista_para_o_formulario(lista_id)
    segue_por = _por_qual_lista_segue(
        edital, marco_id, lista_id, (proposta or {}).get("itens") or []
    )
    # O que se mostra é o que vale: a definição em dia, com as chamadas depois dela. Sem definição,
    # ou com ela por refazer, é o que o Edital manda agora.
    if proposta and (not geracao or estado["obsoleto"]):
        lista = quem_avanca.da_proposta(proposta, campo=campo, outra_lista=segue_por)
    elif geracao:
        lista = quem_avanca.da_definicao(geracao, campo=campo, outra_lista=segue_por)
    else:
        lista = None
    # O aviso só sai no formulário de emissão, que só quem emite vê: os outros não pagam a leitura.
    espera = (
        _espera_do_corte(edital, marco_id, lista_id)
        if proposta and not geracao and pode_emitir
        else None
    )
    # O mesmo dono do aviso de espera: só quem emite lê, e só quando há o que emitir (141, FR-4840).
    reingressos = _reingressos_no_corte(edital, marco_id) if proposta and pode_emitir else 0
    para_a_ordenacao = _url_no_recorte(
        edital, marco_id, rota="interface:ordenacao", lista_id=lista_id
    )
    caminho_da_recusa, conducao_da_recusa = (
        _caminho_da_recusa_do_corte(
            codigo_da_recusa, edital=edital, ator=ator, para_a_ordenacao=para_a_ordenacao
        )
        if recusa
        else (None, "")
    )
    lido = recusa_do_envio or {}
    resultado = request.session.pop("resultado_do_corte", None)
    return marcar_como_privada(
        render(
            request,
            "interface/corte.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "marco": marco,
                "perfil": perfil,
                "lista_id": lista_id,
                **_navegacao_do_recorte(edital, marco_id, rota="interface:corte", atual=lista_id),
                # O caminho para a classificação **desta** lista, que é o que falta quando não há de
                # onde tirar quem avança (`FR-498`).
                "para_a_ordenacao": para_a_ordenacao,
                # O caminho **daquela** recusa, escolhido na view (037, `FR-539a`): o template
                # imprime o que recebeu, em vez de anexar um caminho só às três.
                "caminho_da_recusa": caminho_da_recusa,
                "conducao_da_recusa": conducao_da_recusa,
                "recusa": recusa,
                "empatadas": empatadas,
                "proposta": proposta,
                "frase_ao_refazer": quem_avanca.frase(proposta) if proposta and geracao else "",
                # Quem entra e quem sai ao refazer. Em dia e sem chamada depois, refazer dá as
                # mesmas pessoas, e a leitura seria à toa.
                "mudanca_ao_refazer": (
                    quem_avanca.ao_refazer(edital, geracao, proposta)
                    if proposta and geracao and (estado["obsoleto"] or len(geracao) > 1)
                    else None
                ),
                # A definição vale, e a classificação que ela leu ficou para trás (273, revisão).
                "classificacao_para_tras": bool(geracao) and codigo_da_recusa == "ato_obsoleto",
                "lista": lista,
                "frase_de_hoje": (
                    quem_avanca.frase_de_hoje(geracao) if geracao and estado["obsoleto"] else ""
                ),
                "espera_do_corte": espera,
                "reingressos": reingressos,
                "governa_etapa": _corte_governa_etapa(edital, marco_id, proposta),
                "etapa_seguinte": _etapa_seguinte(edital, marco),
                "geracao": geracao,
                "corte_obsoleto": estado["obsoleto"],
                "causas_do_corte": estado["causas"],
                "confirmacao": (assinatura_do_corte(proposta, geracao=geracao) if proposta else ""),
                # **A chave nasce aqui, e não no POST.** Gerada a cada POST, ela fazia de cada
                # clique um pedido novo: duplo clique ou reenvio do navegador produzia duas faixas
                # sucessivas, e a geração avançava duas vezes sem que ninguém pedisse. Nascida no
                # GET e enviada em campo oculto, a segunda tentativa da mesma leitura devolve o
                # desfecho da primeira — que é o que a idempotência existe para fazer.
                "chave_idempotencia": uuid4().hex,
                "pode_emitir": pode_emitir,
                # Quem lê e não define sabe a quem pedir, pelo mecanismo único (033, FR-484).
                "conducao_para_emitir": (
                    frase_do_aviso(
                        BASES_DA_GESTAO_DA_COMISSAO,
                        acao=f"Definir {faixa.o_que_o_corte_define((marco or {}).get('cutRule'))}",
                        que="o faça",
                    )
                    if not pode_emitir and (not geracao or estado["obsoleto"])
                    else ""
                ),
                "recusada": recusa_do_envio is not None,
                # Outra pessoa definiu antes, e está em dia: não há o que confirmar de novo. Só para
                # quem definia: quem refazia ainda tem a correção por fazer.
                "ja_definida": (
                    bool(recusa_do_envio is not None and geracao)
                    and not estado["obsoleto"]
                    and not lido.get("refazia")
                ),
                "mudanca_desde_a_leitura": (
                    quem_avanca.desde_a_leitura(edital, lido.get("retrato"), proposta, geracao)
                    if recusa_do_envio is not None
                    else None
                ),
                "retrato": (
                    quem_avanca.retrato(proposta, geracao) if proposta and pode_emitir else ""
                ),
                "motivo": lido.get("motivo", ""),
                "resultado": resultado,
                "proximo_nesta_lista": _proximo_nesta_lista(
                    edital, ator, marco_id, lista_id, recem=resultado is not None
                ),
                # Qual dos dois atos voltou (126, FR-4014): chamar mais pessoas não é definir, e
                # dizer o número dela como se fosse o total enganaria.
                "acao": request.session.pop("acao_do_corte", None),
                "erro": request.session.pop("erro_do_corte", None),
            },
            status=status,
        )
    )


def _etapa_seguinte(edital, marco):
    """O nome da Etapa a que se avança, ou vazio sem ela (273, D-002)."""
    alvo = faixa.etapa_governada((marco or {}).get("cutRule"))
    if not alvo:
        return ""
    for etapa in effective_version(edital_id=edital.id).content.get("stages") or []:
        if str(etapa.get("id")) == alvo:
            return etapa.get("name") or ""
    return ""


def _empatadas_no_limite(edital, marco_id, lista_id, recusa):
    """Quem divide o último lugar, quando é o empate que impede definir (273, US3)."""
    posicao = getattr(recusa.__cause__, "posicao", None)
    if recusa.code != "empate_atravessa_o_corte" or posicao is None:
        return []
    vigente = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
    return [
        {"posicao": posicao, "nome": nome, "protocolo": protocolo}
        for nome, protocolo in vigente.posicoes.filter(posicao=posicao)
        .order_by("inscricao__protocolo")
        .values_list("inscricao__nome", "inscricao__protocolo")
    ]


def _com_a_causa(corte, itens):
    """Põe em cada pessoa do registro a causa em palavras, e se ela já tinha entrado antes (273).

    O motivo gravado não muda e continua no banco; ele fala em faixa, e dizia que não avança quem a
    definição anterior já tinha alcançado.
    """
    from processo_seletivo.classificacao.models import ItemDoCorte

    antes = set()
    if corte.faixa_anterior_id:
        anteriores = [x.id for x in geracao_do_corte(corte) if x.emitido_em < corte.emitido_em]
        antes = {
            str(inscricao)
            for inscricao in ItemDoCorte.objects.filter(
                corte_id__in=anteriores, consequencia="PROGREDIU"
            ).values_list("inscricao_id", flat=True)
        }
    for item in itens:
        item["ja_entrou"] = item["inscricao_id"] in antes
        if item["ja_entrou"]:
            item["causa"] = "Alcançada antes desta chamada."
        elif item["consequencia"] == "PROGREDIU" or item["posicao"] is None:
            item["causa"] = motivo_sem_jargao(item["motivo"])
        elif corte.ultima_posicao:
            item["causa"] = f"Vem depois do {corte.ultima_posicao}º lugar, o último que entrou."
        else:
            item["causa"] = "Ninguém entrou."


def _esperas_das_listas(edital, marco_id, itens):
    """`[{razao, listas}]` das esperas recomendadas, com as listas só quando não são todas."""
    por_razao = {}
    for item in itens:
        espera = _espera_do_corte(edital, marco_id, item["lista_id"])
        if espera:
            por_razao.setdefault(str(espera["razao"]), []).append(item["rotulo"])
    return [
        {"razao": razao, "listas": [] if len(rotulos) == len(itens) else rotulos}
        for razao, rotulos in por_razao.items()
    ]


def _ha_vagas_a_definir(recorte, agora):
    """Se esta lista tem ato de vagas a praticar agora, pela derivação ou pela conta da tela: é a
    quem decide que o aviso do resultado serve (291, FR-19700)."""
    if agora is None or not agora.ativo or recorte["semInscrito"]:
        return False
    situacao, _ = agora.vagas.get(str(recorte["listaId"] or ""), ("", None))
    return situacao in andamento.A_PRATICAR or bool(recorte["linha"]["atualizar"])


def _alcanca_todas(grupos, quantas):
    """Se a recomendação de aguardar vale para todas as listas da página (290, FR-19608).

    `grupos` são os rótulos de cada aviso, vazios quando ele vale para todas. Duas listas com
    prazos diferentes são dois avisos, e as duas esperam do mesmo jeito.
    """
    grupos = list(grupos)
    return any(not rotulos for rotulos in grupos) or (
        len({rotulo for rotulos in grupos for rotulo in rotulos}) == quantas > 0
    )


def _nota_do_cadastro(edital, perfil_id):
    """A nota do cadastro legado (162, FR-6947), lida do conteúdo vigente; `None` fora do legado."""
    from processo_seletivo.ocupacao.application.selectors import nota_do_cadastro_legado

    return nota_do_cadastro_legado(effective_version(edital_id=edital.id).content, perfil_id)


@require_http_methods(["GET"])
def ocupacao(request, edital_id, marco_id):
    """Os quatro números de cada recorte do marco, e o estado de cada um (016, UX-031).

    **Abrir a tela não apura nada** (FR-261): é o mesmo desenho da ordem e do corte, e pela mesma
    razão — um número regenerado em silêncio quando a tela abre passaria a afirmar ocupação que ato
    nenhum sustenta.

    **Quantidade que nenhum ato produziu chega nula, e o template não a desenha.** Zero é afirmação
    — quer dizer "não há vaga a ocupar" —, e sem apuração emitida ninguém a fez (UX-032a).
    """
    # A orientação, as listas e a prévia de cada uma releem os mesmos atos: aqui, uma vez (247).
    with leitura_unica():
        return _pagina_da_ocupacao(request, edital_id, marco_id)


def _pagina_da_ocupacao(request, edital_id, marco_id):
    from processo_seletivo.interface import destinacao_da_vaga
    from processo_seletivo.ocupacao.application.selectors import recortes_do_marco

    ator, edital, pode_emitir = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    perfil_id = _perfil_do_marco(edital, marco_id)
    # Uma hora só para a página inteira: as listas e a orientação perguntam o mesmo.
    momento = timezone.now()
    recortes = recortes_do_marco(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    _com_o_acrescimo(edital, perfil_id, recortes)
    # A vaga sem quem a ocupe, com a mesma conta do Centro e da convocação (155, R-008).
    destinacao_da_vaga.anotar_recortes(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, recortes=recortes, at=momento
    )
    # **O marco intermediário não apura** (133, FR-4538): nenhum formulário, e o aviso leva à
    # ocupação do marco que apura. O que já existe continua legível.
    intermediario = _marco_intermediario(edital, marco_id, "interface:ocupacao")
    if intermediario is not None:
        pode_emitir = False
    # **A lista que ninguém declarou não manda emitir ordem** (126, FR-4026): a ordem dela nunca
    # existirá, e "emita a ordem deste recorte" levava à tela do sorteio, onde não há o que fazer.
    resultado = request.session.pop("resultado_da_ocupacao", None)
    sem_inscrito = _recortes_sem_inscrito(edital, marco_id)
    for recorte in recortes:
        recorte["semInscrito"] = (
            str(recorte["listaId"]) if recorte.get("listaId") else None
        ) in sem_inscrito
        # Para todos os papéis: é leitura, e quem só consulta lia "pronta" onde o comando recusa.
        if intermediario is None and recorte.get("temOrdem") and not recorte["semInscrito"]:
            _com_o_que_a_apuracao_faria(edital, perfil_id, marco_id, recorte)
    versao = effective_version(edital_id=edital.id)
    conteudo, perfil, marco_publicado = conducao_do_marco.marco_publicado(edital, marco_id)
    agora_nas_vagas = (
        _agora_nas_vagas(
            edital, ator, conteudo, perfil, marco_publicado, recortes, pode_emitir, momento
        )
        if intermediario is None
        else None
    )
    vagas = vagas_explicadas.ler(
        edital,
        versao,
        perfil,
        marco_publicado,
        recortes,
        agora=agora_nas_vagas,
        pode_emitir=pode_emitir,
        define_em=intermediario["nome_do_marco_que_le"] if intermediario else "",
        momento=momento,
    )
    for recorte, linha in zip(recortes, vagas["linhas"], strict=True):
        recorte["linha"] = linha
    return marcar_como_privada(
        render(
            request,
            "interface/ocupacao.html",
            {
                "marco": marco_publicado,
                "perfil": perfil,
                # A conta que fecha, os motivos e o próximo passo (277).
                "vagas": vagas,
                # Antes de definir, a quem define (291, FR-19700).
                "avisos_do_resultado": (
                    resultado_preliminar.das_listas(
                        edital,
                        marco_publicado,
                        [
                            (recorte["listaId"], recorte["linha"]["rotulo"])
                            for recorte in recortes
                            if _ha_vagas_a_definir(recorte, agora_nas_vagas)
                        ],
                        at=momento,
                        sem_ato=[
                            recorte["linha"]["rotulo"]
                            for recorte in recortes
                            if not _ha_vagas_a_definir(recorte, agora_nas_vagas)
                        ],
                    )
                    if pode_emitir
                    else []
                ),
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "recortes": recortes,
                # O Perfil publicado antes da `162` com número digitado (FR-6947): a tela diz que o
                # sistema não o aplica, e quem o corte alcança.
                "nota_do_cadastro": _nota_do_cadastro(edital, perfil_id),
                # **Quem pode retificar vê o caminho; quem não pode, vê o encaminhamento** (027,
                # FR-332). Critério da `026`: um link para quem não elabora Retificação terminaria
                # numa tela que se anuncia somente leitura, e trocar o beco sem saída por um beco
                # sinalizado não é ganho.
                "pode_retificar": ator.can("retificacao:elaborar"),
                # O caminho da Retificação no Edital silente (155, FR-6321): a fase a admite; quem
                # pode praticá-la é outra pergunta, e a tela nomeia o caminho mesmo para quem não o
                # pratica.
                "retificacao_admitida": edital.status == "PUBLICADO",
                # A chave nasce no GET pela razão que o corte já registra: gerada a cada POST, um
                # duplo clique produziria duas apurações sucessivas sem que ninguém pedisse.
                "chave_idempotencia": uuid4().hex,
                "pode_emitir": pode_emitir,
                "marco_intermediario": intermediario,
                # A sequência do Perfil que reparte vagas entre modalidades (184, UX-1080): o bloco
                # vem num parcial próprio, e `None` no Perfil que a `097` continua atendendo.
                "sequencia": _sequencia_do_perfil(edital, perfil_id, marco_id),
                # **Quem lê e não apura sabe a quem pedir** (045, `FR-740`). A auditoria abre a
                # ocupação pelo `UX-065` e encontrava só "Ocupação ainda não apurada", sem botão e
                # sem dizer de quem é o ato. Pelo mecanismo único, das mesmas bases da ordenação.
                "conducao_para_emitir": (
                    ""
                    if pode_emitir or intermediario
                    else frase_do_aviso(
                        BASES_DA_GESTAO_DA_COMISSAO,
                        acao="Definir quem ocupa cada vaga deste marco",
                        que="o faça",
                    )
                ),
                "resultado": resultado,
                "proximo_nesta_lista": _proximo_nesta_lista(
                    edital, ator, marco_id, (resultado or {}).get("listaId") or None
                ),
                "recorte_apurado": next(
                    (
                        recorte["rotulo"]
                        for recorte in recortes
                        if (resultado or {}).get("listaId") is not None
                        and (recorte.get("listaId") or "") == resultado["listaId"]
                    ),
                    "",
                ),
                # **Qual das duas ações aconteceu**, e não só que algo deu certo. As duas voltam
                # para esta tela, e um aviso único dizia "Apuração emitida" depois de causar a
                # faixa seguinte — frase falsa, porque apuração nenhuma foi emitida ali, e quem
                # acabara de pedir a faixa ficava sem confirmação de que ela saiu. Encontrado no
                # percurso conduzido da `016`.
                "acao": request.session.pop("acao_da_ocupacao", None),
                "erro": request.session.pop("erro_da_ocupacao", None),
                # A recusa por validade leva ao lugar que resolve (187, UX-1103).
                "caminho_da_validade": _caminho_da_validade(request, edital),
                # **De qual ato é a recusa** (097). A frase "Não foi possível apurar" ficava falsa
                # quando o que se recusou foi o acréscimo, que não apura nada sozinho.
                "acao_do_erro": request.session.pop("acao_do_erro_da_ocupacao", None),
            },
        )
    )


def _agora_nas_vagas(
    edital, ator, conteudo, perfil, marco_publicado, recortes, pode_emitir, momento
):
    """A orientação da condução, lida para a tela da ocupação: o que se espera e o que vem depois.

    É a mesma da `267`, para as duas telas e o Centro dizerem o mesmo (277, D-005).
    """
    pode = {
        "emitir": pode_emitir,
        "classificar": True,
        "publicar": ator.can("resultado:publicar"),
    }
    indicador = conducao_do_marco.indicador_do_marco(
        edital,
        conteudo,
        perfil,
        marco_publicado,
        pode_classificar=pode["classificar"],
        pode_publicar=pode["publicar"],
    )
    definitivo = pode["publicar"] and conducao_do_marco.ha_definitivo_a_publicar(edital, indicador)

    def aceitaria(operacao):
        """As listas em que o comando definiria as vagas agora: a tela já o perguntou a ele, e as
        outras operações não se antecipam daqui."""
        if operacao != conducao_do_marco.APURAR:
            return set()
        return {
            recorte["listaId"]
            for recorte in recortes
            if recorte["estado"] == vagas_explicadas.SEM_DEFINICAO
            and recorte["temOrdem"]
            and not recorte["semInscrito"]
            and not recorte.get("impedimentoDaApuracao")
        }

    return _agora_na_classificacao(
        edital,
        ator,
        conteudo,
        perfil,
        marco_publicado,
        indicador,
        _gestos_oferecidos(
            conteudo, perfil, marco_publicado, pode, indicador, definitivo=definitivo
        ),
        conducao_do_marco.sorteia(conteudo, perfil, marco_publicado),
        aceitaria=aceitaria,
        momento=momento,
    )


def _com_o_que_a_apuracao_faria(edital, perfil_id, marco_id, recorte):
    """A recusa que o comando daria, ou quantas vagas ele passaria à ampla (265).

    O botão desta tela grava no clique, e a vaga cedida não volta: o que ele faria é dito ao lado
    dele, e o que ele recusaria toma o lugar dele.
    """
    from processo_seletivo.ocupacao.application.emissao import conferir_apuracao
    from processo_seletivo.ocupacao.domain.nomes import EMPATE_NA_FRONTEIRA_DO_ALVO

    if recorte["estado"] == "NO_VACANCY_TABLE":
        return
    try:
        conta = conferir_apuracao(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=recorte["listaId"]
        )
    except DomainError as recusa:
        recorte["impedimentoDaApuracao"] = recusa.detail
        recorte["empate"] = recusa.code == EMPATE_NA_FRONTEIRA_DO_ALVO
    else:
        recorte["cederia"] = conta.cede
        recorte["ocupariam"] = conta.ocupadas


def _sequencia_do_perfil(edital, perfil_id, marco_id):
    from processo_seletivo.ocupacao.application.sequencia import leitura_da_sequencia

    return leitura_da_sequencia(edital=edital, perfil_id=perfil_id, marco_id=marco_id)


def _com_o_acrescimo(edital, perfil_id, recortes):
    """Se cada recorte aceita a vaga acrescida, e a frase de quando não aceita (097, `FR-2463`).

    **A frase só aparece no Perfil que publicou cadastro de reserva.** No Perfil sem reserva — a
    maioria dos Editais — o acréscimo não é caminho de nada, e a frase da recusa em toda tela de
    ocupação seria ruído. No que publicou reserva e reparte vagas entre modalidades, ela é o que
    evita procurar um formulário que não vem (`FR-2464`).
    """
    from processo_seletivo.ocupacao.application.acrescimo import impedimento
    from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao
    from processo_seletivo.publicacoes.application.selectors import effective_version

    conteudo = effective_version(edital_id=edital.id).content
    for recorte in recortes:
        recusa = impedimento(conteudo, perfil_id=perfil_id, lista_id=recorte["listaId"])
        recorte["aceitaAcrescimo"] = recusa is None
        recorte["impedimentoDoAcrescimo"] = (
            recusa[1]
            if recusa and recusa[0] == nomes_da_ocupacao.ACRESCIMO_FORA_DA_LINHA_GERAL
            else ""
        )


@require_http_methods(["GET"])
def ocupacao_historico(request, edital_id, marco_id):
    """Todas as apurações de um recorte, da mais antiga à mais nova (016, FR-259).

    **O recorte vem no caminho, e nada é resolvido no snapshot vigente.** A rota carrega o marco
    porque é ele que identifica a série, mas a busca é pelas **identidades publicadas** que as
    apurações guardaram — é o que mantém o histórico acessível depois de uma Retificação remover o
    marco, que é o precedente do `corte-historico`.

    **Lidas como foram emitidas.** Cada apuração guarda a versão do quadro, a ordem, o corte e os
    movimentos que considerou: uma Retificação posterior não reescreve o que uma apuração antiga
    apurou.
    """
    from processo_seletivo.ocupacao.application.selectors import historico_do_recorte

    ator, edital, _ = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.GET.get("lista"))
    # **Sem `_perfil_do_marco` aqui, e a ausência é a regra.** Aquele helper resolve o marco na
    # versão **vigente** e levanta 404 quando ele não está nela — de modo que uma Retificação que
    # removesse o marco faria o histórico antigo desaparecer, que é exatamente o que esta tela
    # existe para impedir. As apurações guardam Perfil e marco como identidades publicadas, e é por
    # elas que a série é encontrada.
    return marcar_como_privada(
        render(
            request,
            "interface/ocupacao_historico.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "lista_id": lista_id,
                "serie": _com_as_datas_citadas(
                    historico_do_recorte(edital=edital, marco_id=marco_id, lista_id=lista_id)
                ),
            },
        )
    )


def _com_as_datas_citadas(serie):
    """Cada apuração cita a versão, a ordem e o corte que leu **pela data**, e não pelo UUID.

    O identificador só servia a quem consulta o banco (problema novo N-05 da reavaliação de
    12/11/2026, o mesmo do achado 19 na convocação); ele continua no `title`, para quem rastreia.
    Três consultas para a série inteira, e só das colunas de data: a versão traz o conteúdo
    publicado inteiro, que não se carrega para ler um instante.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao, Corte
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    apuracoes = [passo["apuracao"] for passo in serie]
    if not apuracoes:
        return serie
    versoes = dict(
        VersaoConsolidada.objects.filter(id__in={a.versao_id for a in apuracoes}).values_list(
            "id", "valid_from"
        )
    )
    ordens = dict(
        AtoDeOrdenacao.objects.filter(id__in={a.ato_id for a in apuracoes}).values_list(
            "id", "emitido_em"
        )
    )
    cortes = dict(
        Corte.objects.filter(
            id__in={a.corte_id for a in apuracoes if a.corte_id is not None}
        ).values_list("id", "emitido_em")
    )
    return [
        {
            **passo,
            "versaoVigenteDesde": versoes.get(passo["apuracao"].versao_id),
            "ordemEmitidaEm": ordens.get(passo["apuracao"].ato_id),
            "corteEmitidoEm": cortes.get(passo["apuracao"].corte_id),
        }
        for passo in serie
    ]


@require_http_methods(["GET", "POST"])
def emitir_apuracao_view(request, edital_id, marco_id):
    """Confere quem ocuparia as vagas de uma lista e, com `confirmar`, define (277, FR-18220).

    **Abrir não grava.** O envio leva a assinatura do que a página mostrou, conferida sob a trava do
    comando; a lista que mudou volta à página, dizendo quem entrou e quem saiu (FR-18222). Gravada,
    a pessoa volta à ocupação, como antes.
    """
    from processo_seletivo.ocupacao.application.emissao import conferir_apuracao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = request.POST if request.method == "POST" else request.GET
    lista_id = _identidade_ou_404(dados.get("lista"))
    conteudo, perfil, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    perfil_id = _perfil_do_marco(edital, marco_id)
    destino = reverse("interface:ocupacao", args=[edital_id, marco_id])
    motivo = (request.POST.get("motivo") or "").strip()
    confirmando = request.method == "POST" and request.POST.get("confirmar") == "1"
    recusa = None
    if confirmando:
        try:
            definida = conducao_do_marco.apurar_conferido(
                ator=ator,
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista_id,
                assinatura=request.POST.get("assinatura", ""),
                chave=request.POST.get("chave") or uuid4().hex,
                correlacao=f"interface-ocupacao-{edital_id}",
                motivo=motivo,
            )
        except DomainError as erro:
            recusa = erro
        else:
            # O recorte apurado vai junto (126, FR-4016): a tela mostra todas as listas, e a
            # mensagem sem dizer qual deixava a pessoa procurar o que mudou.
            request.session["resultado_da_ocupacao"] = {
                **definida,
                "listaId": str(lista_id) if lista_id else "",
            }
            request.session["acao_da_ocupacao"] = "apuracao"
            return redirect(destino)
    try:
        # Com o Processo terminado, o comando recusa: a página mostraria um botão que não grava.
        ensure_processo_accepts_changes(edital.processo)
        conta = conferir_apuracao(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
    except DomainError as impedimento:
        request.session["erro_da_ocupacao"] = impedimento.detail
        request.session["codigo_do_erro"] = getattr(impedimento, "code", "")
        return redirect(destino)
    mudou = recusa is not None and recusa.code == "stale_occupancy_reading"
    rotulo = next(
        (
            nome
            for lista, nome in conducao_do_marco.recortes_do_marco(conteudo, perfil)
            if (str(lista) if lista else None) == (str(lista_id) if lista_id else None)
        ),
        "",
    )
    lida = vagas_a_definir.das_listas(edital, [{"conta": conta, "campo": "", "rotulo": rotulo}])
    avisos = resultado_preliminar.das_listas(edital, marco, [(lista_id, "")])
    return marcar_como_privada(
        render(
            request,
            "interface/ocupacao_conferir.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "perfil": perfil,
                "marco": marco,
                "marco_id": marco_id,
                "lista_id": lista_id,
                "voltar": destino,
                "conteudo": lida,
                "vigente": conta.vigente,
                "avisos_do_resultado": avisos,
                "recomenda_aguardar": bool(
                    lida.get("esperam") or any(aviso.aguardar for aviso, _ in avisos)
                ),
                "assinatura": lida["listas"][0]["assinatura"],
                "retrato": vagas_a_definir.retrato(conta),
                # Nova a cada abertura, e a mesma no duplo clique.
                "chave": uuid4().hex,
                "motivo": motivo,
                "mudou": mudou,
                "mudanca": (
                    vagas_a_definir.desde_a_leitura(edital, request.POST.get("lido", ""), conta)
                    if mudou
                    else None
                ),
                "erro": recusa.detail if recusa is not None else "",
            },
        )
    )


@require_http_methods(["POST"])
def acrescentar_vagas_view(request, edital_id, marco_id):
    """A vaga acrescida depois da publicação, em dois passos na mesma rota (097, `T-010`).

    **Sem `confirmar`, a conferência; com ele, o ato.** A prévia depende da quantidade digitada, e
    por isso não pode ser calculada no `GET` da ocupação, como a dos titulares da `050` é. Os campos
    são conferidos antes de abrir a conferência: mostrar a prévia de uma vaga sem origem é mostrar o
    que o ato recusaria.
    """
    from processo_seletivo.ocupacao.application import acrescimo
    from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    perfil_id = _perfil_do_marco(edital, marco_id)
    destino = reverse("interface:ocupacao", args=[edital_id, marco_id])
    campos = {
        "quantidade": (request.POST.get("quantidade") or "").strip(),
        "origem": (request.POST.get("origem") or "").strip(),
        "fundamento": (request.POST.get("fundamento") or "").strip(),
        "referencia": (request.POST.get("referencia") or "").strip(),
    }
    chave = request.POST.get("chave") or uuid4().hex
    aviso = ""
    if request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = acrescimo.acrescentar_vagas(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista_id,
                leitura_confirmada=request.POST.get("leitura", ""),
                idempotency_key=chave,
                correlation_id=f"interface-acrescimo-{edital_id}",
                **campos,
            )
            request.session["acao_da_ocupacao"] = "acrescimo"
            return redirect(destino)
        except DomainError as erro:
            # **A leitura mudada volta à conferência, recalculada**, e nunca à ocupação, onde a
            # pessoa teria de digitar tudo de novo (`contracts/tela.md`).
            if erro.code != nomes_da_ocupacao.LEITURA_DO_RECORTE_MUDOU:
                return _recusa_da_ocupacao(request, destino, erro, "acrescimo")
            aviso = erro.detail
    try:
        acrescimo.conferir_campos(
            quantidade=campos["quantidade"],
            origem=campos["origem"],
            fundamento=campos["fundamento"],
        )
        previa = acrescimo.previa_do_acrescimo(
            edital=edital,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
            quantidade=campos["quantidade"],
        )
        acrescimo.conferir_recorte(previa)
    except DomainError as erro:
        return _recusa_da_ocupacao(request, destino, erro, "acrescimo")
    return _conferencia_da_ocupacao(
        request,
        edital,
        marco_id,
        modo="acrescimo",
        previa=previa,
        lista_id=lista_id,
        campos=campos,
        chave=chave,
        aviso=aviso,
    )


@require_http_methods(["POST"])
def desfazer_acrescimo_view(request, edital_id, marco_id):
    """O ato contrário à vaga acrescida, em dois passos, como o acréscimo (097, `FR-2460`).

    **A trava é da convocação, e chega como argumento** (`T-005`): a ocupação não sabe quem foi
    chamado, e a pergunta é avaliada dentro do ato, sob o lock do Processo.
    """
    from processo_seletivo.convocacao.application.selectors import pessoas_chamadas
    from processo_seletivo.ocupacao.application import acrescimo
    from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    _perfil_do_marco(edital, marco_id)
    destino = reverse("interface:ocupacao", args=[edital_id, marco_id])
    acrescimo_id = (request.POST.get("acrescimo") or "").strip()
    campos = {
        "quantidade": (request.POST.get("quantidade") or "").strip(),
        "motivo": (request.POST.get("motivo") or "").strip(),
    }
    chave = request.POST.get("chave") or uuid4().hex
    aviso = ""
    if request.POST.get("confirmar") == "1":
        try:
            request.session["resultado_da_ocupacao"] = acrescimo.desfazer_acrescimo(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                acrescimo_id=acrescimo_id,
                pessoas_chamadas=pessoas_chamadas,
                leitura_confirmada=request.POST.get("leitura", ""),
                idempotency_key=chave,
                correlation_id=f"interface-desfazimento-{edital_id}",
                **campos,
            )
            request.session["acao_da_ocupacao"] = "desfazimento"
            return redirect(destino)
        except DomainError as erro:
            if erro.code not in (
                nomes_da_ocupacao.LEITURA_DO_RECORTE_MUDOU,
                nomes_da_ocupacao.MOTIVO_OBRIGATORIO,
            ):
                return _recusa_da_ocupacao(request, destino, erro, "desfazimento")
            aviso = erro.detail
    try:
        previa = acrescimo.previa_do_desfazimento(
            edital=edital,
            acrescimo_id=acrescimo_id,
            quantidade=campos["quantidade"],
            pessoas_chamadas=pessoas_chamadas,
        )
        acrescimo.conferir_desfazimento(previa)
    except DomainError as erro:
        return _recusa_da_ocupacao(request, destino, erro, "desfazimento")
    return _conferencia_da_ocupacao(
        request,
        edital,
        marco_id,
        modo="desfazimento",
        previa=previa,
        lista_id=previa["acrescimo"].lista_id,
        campos=campos,
        chave=chave,
        aviso=aviso,
    )


def _recusa_da_ocupacao(request, destino, erro, acao):
    request.session["erro_da_ocupacao"] = erro.detail
    request.session["codigo_do_erro"] = getattr(erro, "code", "")
    request.session["acao_do_erro_da_ocupacao"] = acao
    return redirect(destino)


def _conferencia_da_ocupacao(
    request, edital, marco_id, *, modo, previa, lista_id, campos, chave, aviso
):
    """A conferência dos dois atos da vaga acrescida (`contracts/tela.md`)."""
    return marcar_como_privada(
        render(
            request,
            "interface/ocupacao_acrescimo.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "modo": modo,
                "previa": previa,
                "lista_id": lista_id,
                "campos": campos,
                # Conferida antes de a conferência abrir: aqui ela já é inteiro a partir de 1.
                "quantidade": int(campos["quantidade"]),
                "chave_idempotencia": chave,
                "aviso": aviso,
            },
        )
    )


def _exigir_alcance_da_conferencia(ator, edital, perfil_id, pode_emitir):
    """Quem só confere precisa alcançar **este** Perfil; quem emite ou audita passa como antes."""
    from processo_seletivo.comissoes.domain.autorizacao import pode_conferir_documentos

    if pode_emitir or ator.can("auditoria:consultar"):
        return
    if pode_conferir_documentos(ator, edital, perfil_id) is None:
        raise Http404


def _requerimento_das_encerradas(linhas, *, raizes, leituras):
    """O Requerimento de quem já tem desfecho ou renunciou, como estava ali (216, FR-12131).

    Sem ele, a página da pessoa listava seis itens pedidos antes do aceite e cinco depois. Uma
    leitura para todas, e nenhuma quando não há encerrada.
    """
    from processo_seletivo.convocacao.application import resposta as resposta_app

    encerradas = [linha for linha in linhas if linha["resposta"] is None]
    if not encerradas:
        return
    respostas = resposta_app.respostas_das(
        [linha["convocacao"] for linha in encerradas],
        raizes=raizes,
        leituras=leituras,
        ate={
            linha["convocacao"].id: linha["renuncia"].confirmada_em
            if linha["renuncia"] is not None
            else linha["desfecho"].registrado_em
            for linha in encerradas
        },
    )
    for linha in encerradas:
        linha["requerimento"] = respostas[linha["convocacao"].id].requerimento


def _quem_tem_dois_nomes(inscricao_id, *, confere):
    """A inscrição de quem tem nome social, para quem compara com o documento (243, FR-14503).

    `None` para quem não confere, e para quem não tem nome social: o template não mostra nada. Lido
    à parte, e não junto da relação, porque a relação aparece a quem só acompanha.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    if not confere:
        return None
    return (
        Inscricao.objects.exclude(nome_social="")
        .filter(pk=inscricao_id)
        .only("id", "nome_social", "nome_civil")
        .first()
    )


def _documentos_por_linha(linhas, *, ordem="", agora=None):
    """O estado documental e as contagens de cada linha da condução (115, FR-3607, FR-3610).

    **Uma leitura para o recorte**, em três consultas, e não uma por linha. A ordem `documentos`
    põe primeiro o que pede trabalho: vencimento mais próximo, depois o estado.

    E o atalho do indeferimento (152, FR-5800 a FR-5802): o que o faz aparecer, o fundamento dele e
    o que aguarda conferência, lidos da mesma leitura, sem consulta nova.

    Devolve as raízes e as leituras, para a prévia do aviso de pendência (134) não as ler de novo.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.application import resposta as resposta_app
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
    from processo_seletivo.convocacao.domain import prazo as prazo_da_convocacao

    agora = agora or timezone.now()

    raizes = documentos_app.raizes_das(linha["convocacao"] for linha in linhas)
    decididas = {
        raizes[linha["convocacao"].id].id for linha in linhas if linha["desfecho"] is not None
    }
    leituras = documentos_app.leituras_por_chamada(set(raizes.values()), decididas=decididas)
    # O que cada pessoa fez diante do que lhe foi pedido (211): o passo, o seletor, o índice e a
    # prévia dos vencidos leem daqui, e não cada um por si.
    resposta_app.anotar(linhas, raizes=raizes, leituras=leituras)
    _requerimento_das_encerradas(linhas, raizes=raizes, leituras=leituras)
    for linha in linhas:
        leitura = leituras.get(raizes[linha["convocacao"].id].id)
        linha["documentos"] = leitura if leitura is not None and leitura.pedidos else None
        linha["atende_no_edital"] = _como_atende_no_cartao(linha["resposta"])
        linha["itensDoRecebimento"] = _itens_do_recebimento(linha)
        linha["rotulo_documental"] = (
            ROTULO_DOCUMENTAL.get(leitura.estado, "") if linha["documentos"] else ""
        )
        # **A regra de `documentos.prazo_decorrido`**, com o envio que a leitura do recorte já leu:
        # pela função da aplicação, cada linha pagaria a leitura do envio de novo.
        decorrido = prazo_da_convocacao.decorrido(
            vencimento=linha["convocacao"].vencimento,
            enviado_em=linha.get("enviadaEm"),
            agora=agora,
        )
        resposta = linha["resposta"]
        # **O Requerimento de Matrícula conta como um obrigatório** (211, FR-11524): quem respondeu
        # e não o enviou no prazo tem entrega incompleta.
        falta_requerimento = (
            resposta is not None
            and decorrido
            and resposta.enviou
            and resposta.requerimento.falta_na_chamada
        )
        if resposta is not None:
            motivos = leitura.motivos_do_atalho(
                prazo_decorrido=decorrido, respondeu=resposta.enviou
            )
            linha["indeferir_pelas_pendencias"] = bool(motivos) or falta_requerimento
            linha["fundamento_do_atalho"] = leitura.fundamento_do_atalho(
                prazo_decorrido=decorrido,
                respondeu=resposta.enviou,
                falta_requerimento=falta_requerimento,
            )
        else:
            linha["indeferir_pelas_pendencias"] = False
            linha["fundamento_do_atalho"] = ""
        # **"Apto para formalização"**, e nunca matriculado, vinculado ou encaminhado (D-005).
        # Quem renunciou depois do aceite não segue ao setor, já antes do registro (208, FR-11236).
        linha["apto"] = (
            linha["renuncia"] is None
            and linha["desfecho"] is not None
            and linha["desfecho"].especie in nomes_da_convocacao.DESFECHOS_QUE_INCLUEM
        )
    if ordem == "documentos":
        longe = timezone.now() + timedelta(days=36500)

        def chave(linha):
            estado = linha["documentos"].estado if linha["documentos"] else "SEM_EXIGENCIA"
            if linha["desfecho"] is not None:
                estado = "DECIDIDA"
            return (linha["convocacao"].vencimento or longe, ORDEM_DOCUMENTAL.index(estado))

        linhas.sort(key=chave)
    return raizes, leituras


def _itens_do_recebimento(linha):
    """O que o registro do recebimento lista, ou `None` fora da entrega pessoal (217, FR-12060).

    Sem registro, o que é de todos vem marcado; com ele, o que se registrou (UX-3603).
    """
    from processo_seletivo.convocacao.application.recebimento import itens_a_registrar

    leitura = linha["documentos"]
    atendimento = getattr(linha["resposta"], "atendimento", None)
    itens = {"de_todos": [], "se_for_o_caso": [], "assinatura": []}
    for lido in itens_a_registrar(leitura, getattr(atendimento, "forma", "")):
        # A assinatura do responsável tem marcação própria, e nasce desmarcada (242, FR-14462).
        de_todos = lido.obrigatorio and not lido.condicional and not lido.e_a_assinatura
        grupo = "de_todos" if de_todos else "se_for_o_caso"
        itens["assinatura" if lido.e_a_assinatura else grupo].append(
            {
                "id": str(lido.item.id),
                "lido": lido,
                "nome": ("O responsável assinou, e eu conferi" if lido.a_assinar else lido.nome),
                "condicao": lido.condicao,
                "facultativo": not lido.obrigatorio,
                "de_todos": de_todos,
                "marcado": (lido.estado != "PENDENTE" if de_todos else lido.estado == "CONFORME"),
                "motivo": lido.conferencia.motivo if lido.estado == "PENDENTE" else "",
                # O facultativo só falta depois de recebido: desmarcá-lo desfaz o registro.
                "pede_motivo": lido.obrigatorio or lido.estado != "A_APRESENTAR",
            }
        )
    return itens if any(itens.values()) else None


def _com_a_recusa_do_recebimento(linhas, recusa):
    """O formulário recusado volta com o que foi marcado e escrito (217), pela sessão, uma vez."""
    if not recusa:
        return
    for linha in linhas:
        if str(linha["convocacao"].id) != recusa["convocacao"] or not linha["itensDoRecebimento"]:
            continue
        linha["recusaDoRecebimento"] = recusa
        for grupo in linha["itensDoRecebimento"].values():
            for item in grupo:
                item["marcado"] = item["id"] in recusa["campos"]["recebidos"]
                item["motivo"] = recusa["campos"]["motivos"].get(item["id"], "")
                item["recusado"] = recusa["campo"] == f"motivo-{item['id']}"


def _como_atende_no_cartao(resposta):
    """A frase do cartão no lugar da situação dos documentos, ou `""` (217, FR-12057).

    Só quando o Edital declara que não se atende pelo portal: nas outras, a linha é a de sempre.
    """
    from processo_seletivo.publicacoes.domain import vocabulario_da_regra as vocabulario

    atendimento = getattr(resposta, "atendimento", None)
    if atendimento is not None and atendimento.presencial and resposta.documentos.recebimento:
        return "Entrega pessoal."  # a linha seguinte diz o que se recebeu, e quando
    return {
        vocabulario.ATENDE_PESSOALMENTE: (
            "Entrega pessoal. O sistema não acompanha o que é entregue no local."
        ),
        vocabulario.ATENDE_POR_OUTRO_CANAL: ("Atende por outro canal. O sistema não acompanha."),
        vocabulario.NADA_A_FAZER: "Nada é pedido a esta pessoa.",
    }.get(getattr(atendimento, "forma", ""), "")


def _desfechos_por_linha(linhas, *, ocupando, agora, noutra_lista=None):
    """O que o seletor do desfecho oferece e o que a nota diz, por linha (152, FR-5835 a FR-5840).

    **A verificação é a do comando** (FR-5838): os predicados de `desfechos_cabiveis`, que as
    guardas de `desfechar` também levantam. Sem isso, o seletor oferecia as sete espécies a toda
    chamada, e o comando recusava três delas numa chamada para vaga com o prazo em curso (achado 12
    do estudo de 11/11/2026).

    **Sem consulta** (R-006): a ocupação é a do contexto do recorte que a leitura já trouxe, e o
    envio, o canal, os atestados e as pendências já estão na linha. Os rótulos são os do modelo, e
    não mudam (FR-5841, D-010).
    """
    from processo_seletivo.convocacao.domain import desfechos_cabiveis
    from processo_seletivo.convocacao.models import DesfechoDaConvocacao
    from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao

    rotulos = dict(DesfechoDaConvocacao._meta.get_field("especie").choices)
    for linha in linhas:
        convocacao = linha["convocacao"]
        noutra = (noutra_lista or {}).get(chave_da_inscricao(convocacao.inscricao_id))
        cabem, ainda_nao = desfechos_cabiveis.cabiveis(
            especie_da_chamada=convocacao.especie,
            enviado_em=linha["enviadaEm"],
            vencimento=convocacao.vencimento,
            agora=agora,
            canal=linha["canal"],
            ocupando=chave_da_inscricao(convocacao.inscricao_id) in ocupando,
            tem_atestado=bool(linha["atestados"]),
            pendentes=(linha["documentos"].pendencias_para_incluir if linha["documentos"] else []),
            resposta=linha["resposta"],
            noutra=noutra if noutra is not None and noutra.aceita else None,
        )
        linha["desfechos"] = {
            "cabem": [(especie, rotulos[especie]) for especie in cabem],
            "ainda_nao": [
                {
                    "rotulo": rotulos[especie],
                    "frase": achado.frase,
                    "a_partir_de": achado.a_partir_de,
                }
                for especie, achado in ainda_nao
            ],
        }
        # **O atestado segue a inércia** (FR-5840, D-009): ele não tem outro uso no sistema, e na
        # chamada para regularizar não há matrícula a cancelar.
        linha["admite_atestado"] = desfechos_cabiveis.admite_inercia(convocacao.especie)


def convocacao(request, edital_id, marco_id):
    """A tela do recorte: quem foi chamado, o que respondeu, e quantas vagas ainda faltam (019).

    **Os quatro números são da `016`, e esta tela não os recalcula** (`UX-035`, `SC-092`). O que ela
    acrescenta é o que a planilha paralela guardava até hoje: quantas pessoas foram convocadas,
    quantas responderam, e quem é a próxima da fila.

    **Abrir a tela não convoca ninguém, e não apura nada.** É o mesmo desenho da ordem, do corte e
    da apuração — e pela mesma razão: um ato praticado por abrir uma página é um ato que ninguém
    decidiu praticar.

    **O quadro no lugar dos cartões** (216): cada pessoa está num grupo só, e os atos sobre ela
    moram na página dela (`convocacao_da_pessoa`).
    """
    ator, edital, pode_emitir = _edital_para_classificar(
        request, edital_id, admite_conferencia=True
    )
    if ator is None:
        return identidade.pedir_identificacao(request)
    perfil_id = _perfil_do_marco(edital, marco_id)
    # **O membro alocado à conferência lê a condução**, e só do Perfil que a alocação cobre (115,
    # FR-3595): a recusa de inexistente para o Perfil de fora, como na página dos documentos.
    _exigir_alcance_da_conferencia(ator, edital, perfil_id, pode_emitir)
    # A mesma porta da ordenação e do corte (034, FR-499, FR-503): recorte que o Perfil não tem é
    # 404, e não a tela vazia de um recorte que "ainda não começou"; e a Modalidade apontada como
    # ampla é a ampla, e não um recorte à parte, sem apuração, onde convocar é recusado.
    lista_id = _recorte_pedido(edital, marco_id, request.GET.get("lista"))
    contexto = _contexto_da_conducao(
        request, ator, edital, marco_id, lista_id, perfil_id, pode_emitir=pode_emitir
    )
    consulta, avisos = quadro_da_convocacao.ler(request.GET)
    sem_aviso = quadro_da_convocacao.Consulta(aviso=quadro_da_convocacao.NAO_SAIU)
    nao_avisadas = quadro_da_convocacao.filtrar(contexto["leitura"]["linhas"], sem_aviso)
    # Quem confere a ampla e passa à reservada continua no mesmo grupo e passo (216, FR-12150).
    base = reverse("interface:convocacao", args=[edital.id, marco_id])
    agora = _agora_na_convocacao(
        contexto,
        ator,
        edital,
        perfil_id,
        marco_id,
        lista_id,
        nao_avisadas=nao_avisadas,
        sem_aviso=sem_aviso,
    )
    mesma_vista = quadro_da_convocacao.Consulta(grupo=consulta.grupo, passos=consulta.passos)
    for recorte in contexto["recortes"]:
        recorte["href"] = quadro_da_convocacao.endereco(base, recorte["lista_id"], mesma_vista)
    return marcar_como_privada(
        render(
            request,
            "interface/convocacao.html",
            {
                **contexto,
                "agora": agora,
                # Só quando há quem chamar, e a quem chama (291, FR-19700).
                "avisos_do_resultado": (
                    resultado_preliminar.das_listas(
                        edital, _marco_publicado(edital, marco_id)[1], [(lista_id, "")]
                    )
                    if agora.convoca
                    else []
                ),
                **_secoes_sob_demanda(request, contexto, agora, base, lista_id),
                "url_dos_avisos_que_nao_sairam": (
                    _destino_da_relacao(edital.id, marco_id, lista_id, sem_aviso, nao_avisadas)
                    if nao_avisadas
                    else ""
                ),
                "quadro": _quadro_do_atendimento(
                    contexto["leitura"]["linhas"],
                    consulta,
                    avisos,
                    edital=edital,
                    marco_id=marco_id,
                    lista_id=lista_id,
                    pode_emitir=pode_emitir,
                    confere=contexto["confere"],
                ),
            },
        )
    )


def _agora_na_convocacao(
    contexto, ator, edital, perfil_id, marco_id, lista_id, *, nao_avisadas, sem_aviso
):
    """A situação da lista e as ações de quem abriu (263), da mesma leitura que a tela já fez."""
    from processo_seletivo.convocacao.application import fluxo
    from processo_seletivo.convocacao.application.selectors import vagas_a_preencher
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao

    leitura, apuracao = contexto["leitura"], contexto["leitura"]["apuracao"]
    da_lista = f"?lista={lista_id}" if lista_id else ""
    do_marco = [edital.id, marco_id]
    # Só quem ainda pode responder: é a contagem que o Centro cobra (214, FR-11844).
    sem_aviso_no_prazo = [
        x
        for x in nao_avisadas
        if x["estado"] == nomes_da_convocacao.CONVOCADO_PRAZO_EM_CURSO
        and not x.get("renuncia")
        and not atendimento_da_convocacao.nada_mais_se_espera(x)
    ]
    uma_a_uma = quadro_da_convocacao.filtrar(leitura["linhas"], quadro_da_convocacao.A_DECIDIR)

    def destino(consulta, pessoas):
        return _destino_da_relacao(*do_marco, lista_id, consulta, pessoas) if pessoas else ""

    pendencias = contexto["pendencias_a_avisar"] or {}
    avisa = bool(pendencias.get("habilitado") and pendencias.get("alcancadas"))
    # De quem já tem desfecho, ou renunciou, não se espera correção: não há aviso a explicar.
    encerradas = {avisos_pendencias.COM_DESFECHO, avisos_pendencias.RENUNCIOU}
    ainda_pendentes = bool(pendencias.get("alcancadas")) or any(
        exclusao["motivo"] not in encerradas for exclusao in pendencias.get("exclusoes", ())
    )
    nao_iniciadas = [
        x["convocacao"].id
        for x in leitura["linhas"]
        if x["estado"] == nomes_da_convocacao.CONVOCADO_PRAZO_NAO_INICIADO
    ]
    return agora_na_convocacao.ler(
        leitura=leitura,
        perguntas=contexto["perguntas"],
        titulares=contexto["titulares_do_indice"],
        sem_inscrito=contexto["sem_inscrito"],
        pode_emitir=contexto["pode_emitir"],
        confere=contexto["confere"],
        pode_retificar=contexto["pode_retificar"],
        fatos=agora_na_convocacao.Fatos(
            vagas=vagas_a_preencher(apuracao) if apuracao is not None else 0,
            nao_preenchidas=apuracao.nao_preenchidas if apuracao is not None else 0,
            sem_chamada=contexto["vagas_sem_chamada"],
            a_comunicar=(
                len(contexto["pendentes"]["linhas"])
                if contexto["pode_emitir"]
                else len(nao_iniciadas) - len(fluxo._com_emissao_indeterminada(nao_iniciadas))
                if nao_iniciadas
                else 0
            ),
            a_avisar=pendencias["alcancadas"] if avisa else 0,
            aviso_a_explicar=not avisa and ainda_pendentes,
            a_decidir=(
                len(uma_a_uma),
                destino(quadro_da_convocacao.A_DECIDIR, uma_a_uma),
                any(
                    x["estado"] != nomes_da_convocacao.CONVOCADO_VENCIMENTO_DECORRIDO
                    for x in uma_a_uma
                ),
            ),
            avisos_que_nao_sairam=(len(sem_aviso_no_prazo), destino(sem_aviso, sem_aviso_no_prazo)),
            espera=lambda: conducao_da_convocacao.espera_da_convocacao(
                edital, ator, perfil_id, marco_id, lista_id
            ),
            continuacao_admitida=contexto["continuacao_admitida"],
            com_quadro=not contexto["sem_quadro_publicado"],
            vaga_sem_concorrente=(
                conducao_da_convocacao.vaga_sem_concorrente(edital, perfil_id, marco_id, lista_id)
                if contexto["sem_inscrito"] and contexto["marco_intermediario"] is None
                else None
            ),
            enderecos={
                "ocupacao": reverse("interface:ocupacao", args=do_marco),
                "confirmar": reverse("interface:confirmar-vagas-em-lote", args=do_marco) + da_lista,
                "nao_atendimento": reverse("interface:nao-atendimento-dos-vencidos", args=do_marco)
                + da_lista,
                "retificar": (
                    reverse("interface:retificar", args=[edital.id])
                    if edital.status == edital.Status.PUBLICADO
                    else ""
                ),
            },
        ),
    )


def _secoes_sob_demanda(request, contexto, agora, base, lista_id):
    """O que aparece recolhido, e o que o servidor já abre (263, FR-16705, FR-16709).

    `?abrir=` acompanha o fragmento nos links: abrir o `details` pelo fragmento depende do navegador
    (a decisão da `200` para "Quem faz o quê").
    """
    leitura, pedida = contexto["leitura"], request.GET.get("abrir")

    def endereco(secao):
        parametros = {**({"lista": lista_id} if lista_id else {}), "abrir": secao}
        return f"{base}?{urlencode(parametros)}#{secao}"

    convoca_aqui = contexto["marco_intermediario"] is None
    return {
        "mostra_fila": (
            convoca_aqui and not contexto["sem_inscrito"] and leitura["apuracao"] is not None
        ),
        "mostra_regularizar": convoca_aqui and bool(leitura["regularizaveis"]),
        # Quem segura a vez por outra lista do curso (223, UX-3802): o aviso está na fila.
        "fila_aberta": (
            pedida == "fila"
            or agora_na_convocacao.FILA in agora.secoes
            or bool(leitura["fila"] and leitura["fila"][0].get("noutra_lista"))
        ),
        "regularizar_aberto": pedida == "regularizar",
        "numeros_abertos": pedida == "numeros",
        "url_da_fila": endereco("fila"),
        "url_de_regularizar": endereco("regularizar"),
    }


def _quadro_do_atendimento(
    linhas, consulta, avisos, *, edital, marco_id, lista_id, pode_emitir, confere
):
    """O quadro com os endereços e a ação de cada linha, para quem a pratica (216, FR-12110)."""
    from processo_seletivo.convocacao.application import fluxo

    base = reverse("interface:convocacao", args=[edital.id, marco_id])
    quadro = quadro_da_convocacao.montar(linhas, consulta, avisos)
    # A emissão que reservou a chave e não registrou o que aconteceu: a linha diz por que o prazo
    # não corre, e reenviar sem conferir entregaria a mensagem duas vezes. Uma consulta, só aqui.
    indeterminadas = (
        fluxo._com_emissao_indeterminada([x["convocacao"].id for x in quadro.linhas])
        if quadro.consulta.grupo == atendimento_da_convocacao.NAO_INICIADO
        else ()
    )
    for linha in quadro.linhas:
        linha["emissao_indeterminada"] = linha["convocacao"].id in indeterminadas
        identidade_da_linha = [edital.id, marco_id, linha["convocacao"].id]
        da_pessoa = quadro_da_convocacao.endereco(
            reverse("interface:convocacao-da-pessoa", args=identidade_da_linha),
            lista_id,
            quadro.consulta,
        )
        linha["url_da_pessoa"] = da_pessoa
        linha["acao_do_quadro"] = quadro_da_convocacao.acao(
            linha,
            pode_emitir=pode_emitir,
            confere=confere,
            da_pessoa=da_pessoa,
            dos_documentos=quadro_da_convocacao.endereco(
                reverse("interface:documentos-da-convocacao", args=identidade_da_linha),
                lista_id,
                quadro.consulta,
            ),
        )
    return quadro_da_convocacao.enderecar(quadro, base, lista_id)


@require_http_methods(["GET"])
def convocacao_da_pessoa(request, edital_id, marco_id, convocacao_id):
    """Uma convocação, com tudo o que se sabe e se faz dela (216, FR-12130 a FR-12135).

    **A porta é a da condução**, e não a dos documentos: a auditoria lê, e não confere. A lista é a
    da convocação, e não a do endereço. A corrigida leva à vigente da mesma chamada: o endereço de
    ontem continua achando a pessoa.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.application import situacao_dos_avisos
    from processo_seletivo.convocacao.models import Convocacao

    ator, edital, pode_emitir = _edital_para_classificar(
        request, edital_id, admite_conferencia=True
    )
    if ator is None:
        return identidade.pedir_identificacao(request)
    chamada = Convocacao.objects.filter(pk=convocacao_id, edital=edital, marco_id=marco_id).first()
    if chamada is None:
        raise Http404
    _exigir_alcance_da_conferencia(ator, edital, chamada.perfil_id, pode_emitir)
    consulta, _ = quadro_da_convocacao.ler(request.GET)
    proxima = _identidade_ou_404(request.GET.get("proxima"))
    lista_id = str(chamada.lista_id) if chamada.lista_id else None
    vigente = documentos_app.vigente_da_chamada(chamada)
    if vigente.id != chamada.id:
        return redirect(
            _url_da_pessoa(edital.id, marco_id, vigente.id, lista_id, consulta, proxima=proxima)
        )
    contexto = _contexto_da_conducao(
        request, ator, edital, marco_id, lista_id, chamada.perfil_id, pode_emitir=pode_emitir
    )
    linhas = contexto["leitura"]["linhas"]
    linha = next((x for x in linhas if x["convocacao"].id == chamada.id), None)
    if linha is None:
        raise Http404
    vizinhas = quadro_da_convocacao.vizinhas(linhas, consulta, chamada.id, proxima_id=proxima)
    seguinte = vizinhas["seguinte"]
    itens = quadro_da_convocacao.itens_da_pessoa(linha)
    return marcar_como_privada(
        render(
            request,
            "interface/convocacao_pessoa.html",
            {
                **contexto,
                "linha": linha,
                # No balcão, quem recebe os documentos lê o nome civil neles (243, FR-14503).
                "dois_nomes": _quem_tem_dois_nomes(
                    linha["convocacao"].inscricao_id, confere=contexto["confere"]
                ),
                "lembrete": lembretes.situacao(
                    linha["convocacao"], linha.get("resposta"), agora=timezone.now()
                ),
                "revisao": _revisao_na_pagina(linha),
                "aviso_do_resultado": (
                    situacao_dos_avisos.do_desfecho(chamada.id, agora=timezone.now())
                    if linha["desfecho"] is not None
                    else ""
                ),
                "itens": itens,
                "tem_motivo": any(item["motivo"] for item in itens),
                "vizinhas": {
                    **vizinhas,
                    **{
                        f"url_da_{qual}": _url_da_pessoa(
                            edital.id, marco_id, vizinhas[qual]["convocacao"].id, lista_id, consulta
                        )
                        for qual in ("anterior", "seguinte")
                        if vizinhas[qual] is not None
                    },
                },
                "url_da_relacao": quadro_da_convocacao.endereco(
                    reverse("interface:convocacao", args=[edital.id, marco_id]), lista_id, consulta
                )
                + "#chamadas",
                "titulo_da_relacao": quadro_da_convocacao.titulo(consulta),
                "url_dos_documentos": quadro_da_convocacao.endereco(
                    reverse(
                        "interface:documentos-da-convocacao", args=[edital.id, marco_id, chamada.id]
                    ),
                    lista_id,
                    consulta,
                ),
                # O que cada formulário leva para voltar aqui (R-004): a relação é relida pelo mesmo
                # analisador, e a próxima é a que esta página mostra.
                "relacao": urlencode(consulta.pares()),
                "proxima_da_relacao": seguinte["convocacao"].id if seguinte is not None else "",
            },
        )
    )


def _destino_da_relacao(edital_id, marco_id, lista_id, consulta, pessoas):
    """A relação no quadro, ou a página da pessoa quando ela é uma só (216, FR-12151)."""
    if len(pessoas) == 1:
        return _url_da_pessoa(edital_id, marco_id, pessoas[0]["convocacao"].id, lista_id, consulta)
    base = reverse("interface:convocacao", args=[edital_id, marco_id])
    return quadro_da_convocacao.endereco(base, lista_id, consulta) + "#chamadas"


def _url_da_pessoa(edital_id, marco_id, convocacao_id, lista_id, consulta=None, *, proxima=None):
    return quadro_da_convocacao.endereco(
        reverse("interface:convocacao-da-pessoa", args=[edital_id, marco_id, convocacao_id]),
        lista_id,
        consulta,
        proxima=proxima,
    )


def _contexto_da_conducao(request, ator, edital, marco_id, lista_id, perfil_id, *, pode_emitir):
    """O que a tela da convocação e a página da pessoa leem do recorte (216, R-003).

    **Uma leitura para as duas**, em número fixo de consultas. A página de uma pessoa poderia ler só
    a dela, e seria mais uma derivação do passo a divergir: a página dos documentos já montou a sua,
    e a `211` precisou corrigi-la.

    Consome da sessão o resultado do ato, a recusa e a conferência do texto: quem mostra é a tela
    para onde o ato voltou.
    """
    from processo_seletivo.comissoes.domain.autorizacao import pode_conferir_documentos
    from processo_seletivo.convocacao.application import fluxo, liberacao, situacao_dos_avisos
    from processo_seletivo.convocacao.application.avisar import previsao_de_cada
    from processo_seletivo.convocacao.application.publicar import chave_do_recorte
    from processo_seletivo.convocacao.application.selectors import leitura_do_recorte
    from processo_seletivo.convocacao.models import RenunciaSemEfeito

    # **O marco intermediário não convoca** (133, FR-4538): some o que cria convocação — titulares,
    # chamada da fila, regularização, correção —, e o que encerra uma convocação legada continua.
    intermediario = _marco_intermediario(edital, marco_id, "interface:convocacao")
    agora = timezone.now()
    leitura = leitura_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=agora
    )
    # Os documentos de cada linha, numa leitura só para o recorte inteiro (115, FR-3607).
    raizes, leituras_documentais = _documentos_por_linha(
        leitura["linhas"], ordem=request.GET.get("ordem") or "", agora=agora
    )
    _com_a_recusa_do_recebimento(
        leitura["linhas"], request.session.pop("recusa_do_recebimento", None)
    )
    _desfechos_por_linha(
        leitura["linhas"],
        ocupando=leitura["ocupando"],
        agora=agora,
        noutra_lista=leitura["noutraLista"],
    )
    recusa_da_correcao = request.session.pop("recusa_da_correcao", None)
    # **As prévias dos gestos da `050` saem da mesma leitura**, e não de três: o que a tela mostra
    # e o que cada gesto alcançaria são a mesma fotografia do recorte (`FR-888`).
    recorte = {
        "edital": edital,
        "perfil_id": perfil_id,
        "marco_id": marco_id,
        "lista_id": lista_id,
        "at": agora,
        "leitura": leitura,
    }
    previas = _previas_da_convocacao(fluxo, recorte, leitura) if pode_emitir else {}
    if pode_emitir:
        # Quem assina a publicação que a confirmação pratica (159, FR-6802): nos formulários de
        # convocar, de corrigir e das pendentes, e não num segundo percurso.
        previas["escolha_da_autoridade"] = _escolha_da_autoridade(edital)
    publicadas_no_gps = _publicadas_no_gps(leitura)
    # O aviso por e-mail de cada convocação publicada (214, FR-11842): uma leitura para o recorte.
    envios = situacao_dos_avisos.dos_avisos(
        [linha["convocacao"] for linha in leitura["linhas"]], agora=agora
    )
    # Quem será avisado ao publicar ou corrigir uma só (214, FR-11831), e só para quem o faz.
    previsoes = (
        previsao_de_cada(linha["convocacao"].inscricao_id for linha in leitura["linhas"])
        if pode_emitir and leitura["canal"].publicacao and leitura["linhas"]
        else {}
    )
    for linha in leitura["linhas"]:
        linha["envio"] = envios.get(linha["convocacao"].id)
        linha["previsao_do_aviso"] = previsoes.get(linha["convocacao"].inscricao_id)
    # O aviso de pendência documental (134, FR-4603, FR-4605): para quem confere este Perfil, com
    # quantas pessoas o gesto alcançaria agora e quantas ficam de fora — e, desde a `143`, o motivo
    # de cada chamada, que o cartão dela diz (FR-5017).
    pendencias_a_avisar = avisos_pendencias.previa(
        actor=ator,
        edital=edital,
        perfil_id=perfil_id,
        marco_id=marco_id,
        lista_id=lista_id,
        agora=agora,
        # A mesma fotografia que a tela acabou de ler, e não uma segunda leitura.
        conducao={
            "convocacoes": leitura["convocacoes"],
            "raizes": raizes,
            "leituras": leituras_documentais,
        },
    )
    # **O passo de cada chamada e a situação do aviso dela** (143, FR-5011, FR-5015 a FR-5017):
    # leituras dos estados que a tela já tem, e do registro do aviso, numa consulta para o recorte.
    conducao_da_convocacao.anotar(
        leitura["linhas"],
        convocacoes=leitura["convocacoes"],
        raizes=raizes,
        previa_do_aviso=pendencias_a_avisar,
        agora=agora,
    )
    # O que o Edital vigente diz de como atender e de onde publicar (217, FR-12038, FR-12039).
    from processo_seletivo.convocacao.application.depois_da_vaga import (
        admite_escrita as admite_texto_depois_da_vaga,
    )
    from processo_seletivo.convocacao.application.depois_da_vaga import (
        vigente as texto_depois_da_vaga,
    )
    from processo_seletivo.convocacao.application.lugar import do_edital as lugar_do_edital_da

    versao_vigente = effective_version(edital_id=edital.id, at=agora)
    atendimento_retificado = conducao_da_convocacao.retificadas_depois(
        leitura["linhas"], versao_vigente
    )
    for motivo, pessoas in (atendimento_retificado or {}).items():
        for linha in pessoas:
            linha["retificado_depois"] = motivo
            linha["url_da_pessoa"] = _url_da_pessoa(
                edital.id, marco_id, linha["convocacao"].id, lista_id
            )
    sem_inscrito = (str(lista_id) if lista_id else None) in _recortes_sem_inscrito(edital, marco_id)
    pode_convocar = pode_emitir and intermediario is None
    acao = request.session.pop("acao_da_convocacao", None)
    resultado = request.session.pop("resultado_da_convocacao", None)
    # Quem desfecha confere (115, FR-3595); o membro alocado, só o Perfil da alocação.
    confere = pode_emitir or pode_conferir_documentos(ator, edital, perfil_id) is not None
    # **O índice responde perguntas, e não prioriza** (143, D-002): a ordem é fixa, e o próximo do
    # andamento continua aparecendo depois de cada ato.
    contexto_do_recorte = conducao_da_convocacao.contexto_do_recorte(edital, marco_id, lista_id)
    # **Para todos os que leem** (revisão do #453): quem não convoca lê que há titulares esperando,
    # por outro papel. A prévia é leitura, da mesma fotografia do recorte.
    titulares_do_indice = (
        None
        if sem_inscrito or intermediario is not None
        else previas.get("titulares") or fluxo.previa_dos_titulares(**recorte)
    )
    perguntas = conducao_da_convocacao.indice(
        leitura=leitura,
        titulares=titulares_do_indice,
        pode_convocar=pode_convocar,
        pode_emitir=pode_emitir,
        confere=confere,
        sem_inscrito=sem_inscrito,
        marco_intermediario=intermediario,
        secao_dos_pendentes=bool(pode_emitir and (previas.get("pendentes") or {}).get("linhas")),
        destino=lambda consulta, pessoas: _destino_da_relacao(
            edital.id, marco_id, lista_id, consulta, pessoas
        ),
    )
    return {
        "processo": edital.processo,
        "edital": edital,
        "marco_id": marco_id,
        "lista_id": lista_id,
        "nota_do_cadastro": _nota_do_cadastro(edital, perfil_id),
        **_navegacao_do_recorte(edital, marco_id, rota="interface:convocacao", atual=lista_id),
        "leitura": leitura,
        # **Só para quem pode praticar os gestos**: as seções que as leem não aparecem para
        # quem só consulta, e calculá-las ali seria trabalho sem leitor.
        **previas,
        # A publicação no GPS (149, FR-5731): o caminho com este recorte escolhido, e a
        # publicação de cada chamada que saiu numa — uma consulta para o recorte inteiro.
        "publicar_no_gps": (
            reverse("interface:publicacao-de-convocados", args=[edital.id])
            + "?"
            + urlencode(
                {
                    "escolha": "1",
                    "recorte": chave_do_recorte(perfil_id, marco_id, lista_id),
                }
            )
        ),
        "publicadas_no_gps": publicadas_no_gps,
        "total_dos_avisos": situacao_dos_avisos.total(envios.values()),
        # Os e-mails que o sistema mandará sozinho, ditos antes (213, Q-LN-1).
        "lembretes_previstos": lembretes.previstos(
            leitura["linhas"], convocacoes=leitura["convocacoes"], agora=agora
        ),
        "avisos_ligados": settings.AVISOS_AOS_CANDIDATOS,
        # **As comunicadas que ainda não estão na página pública**, em qualquer forma
        # (149, FR-5737). Sem isto, o Perfil que convoca por mensagem não tinha caminho
        # nenhum até a publicação: o "Publicar no GPS" mora nas pendentes por publicação,
        # e a mensagem enviada não deixa pendência. Contadas da mesma leitura, sem consulta.
        "a_divulgar_no_gps": sum(
            1
            for linha in leitura["linhas"]
            if linha["enviadaEm"] and linha["convocacao"].id not in publicadas_no_gps
        ),
        "atendimento_retificado": atendimento_retificado,
        # O que a comissão diz a quem teve a vaga confirmada (241, FR-14315), para quem o escreve.
        "texto_depois_da_vaga": (
            texto_depois_da_vaga(edital.id, perfil_id) if pode_emitir else None
        ),
        "admite_texto_depois_da_vaga": pode_emitir and admite_texto_depois_da_vaga(edital),
        "lugar_do_edital": lugar_do_edital_da(versao_vigente),
        # O lugar do recorte, no alto (143, FR-5000), e o índice (FR-5001 a FR-5004).
        "contexto_do_recorte": contexto_do_recorte,
        "continuacao_admitida": contexto_do_recorte["continuacao_admitida"],
        "perguntas": perguntas,
        "titulares_do_indice": titulares_do_indice,
        "sem_providencia": conducao_da_convocacao.sem_providencia(perguntas),
        # **Sem vaga a ocupar, a frase é essa**, e não a da faixa esgotada, que soava como
        # problema com as vagas cheias (problema novo N-04 da reavaliação de 12/11/2026).
        "vagas_sem_chamada": conducao_da_convocacao.vagas_sem_chamada(leitura),
        "confere": confere,
        # A desistência vale para o curso inteiro (208), e o formulário diz isso antes.
        "desistencia_no_curso": liberacao.ligada(),
        "aptas": sum(1 for linha in leitura["linhas"] if linha.get("apto")),
        # A conferência do texto pendente, consumida aqui (125, FR-3993).
        "hipoteses_sem_efeito": RenunciaSemEfeito.Hipotese.choices,
        "conferencia": (conferencia_do_texto.da_sessao(request) if pode_emitir else None),
        **(
            _correcoes_por_linha(fluxo, recorte, leitura, recusa_da_correcao) if pode_emitir else {}
        ),
        # **A lista que ninguém declarou não tem convocação** (126, FR-4024). A tela mandava
        # apurar a ocupação e, logo abaixo, pedir a faixa seguinte — dois caminhos que só
        # terminam em recusa, para um recorte que nunca terá ordem.
        "sem_inscrito": sem_inscrito,
        # **Se a fila esgotou porque o Edital não declarou quantidade** (027, FR-332).
        # "Não há mais quem chamar dentro da faixa que o corte alcançou" é verdadeiro e
        # manda a pessoa à Ocupação pedir a faixa seguinte — que responde "não há
        # quantidade declarada a apurar". Dois becos em sequência, e a causa em nenhum dos
        # dois. Dizer aqui qual é ela poupa a viagem.
        "sem_quadro_publicado": linha_do_quadro(
            effective_version(edital_id=edital.id).content,
            perfil_id=perfil_id,
            lista_id=lista_id,
        )
        is None,
        "pode_retificar": ator.can("retificacao:elaborar"),
        # A chave nasce no GET pela razão que o corte e a ocupação já registram: gerada a
        # cada POST, um duplo clique praticaria dois atos sem que ninguém pedisse.
        "chave_idempotencia": uuid4().hex,
        "pode_emitir": pode_emitir,
        "pode_convocar": pode_convocar,
        "marco_intermediario": intermediario,
        # O aviso complementar das chamadas comunicadas por publicação (066, `UX-174`): a
        # mesma porta da comunicação, e nada para quem convoca por mensagem individual.
        "chamadas_publicadas": avisos_da_interface.chamadas_publicadas(
            ator, edital, marco_id, lista_id
        )
        if pode_emitir
        else {"itens": []},
        "pendencias_a_avisar": pendencias_a_avisar,
        # **Qual ato aconteceu, e não só que algo deu certo** (`UX-036`). Foi o defeito
        # `E2E16-004` da `016`: três ações voltavam para a mesma tela com um aviso único, e
        # quem acabara de desfechar lia "Apuração emitida".
        "acao": acao,
        "resultado": resultado,
        "resposta": _resposta_da_convocacao(
            resultado,
            acao,
            leitura=leitura,
            aviso_da_chamada=lambda comunicacao: (
                reverse("interface:aviso-da-chamada", args=[edital.id, marco_id])
                + "?"
                + urlencode(
                    {
                        "comunicacao": comunicacao,
                        **({"lista": lista_id} if lista_id else {}),
                    }
                )
            ),
        ),
        "proximo_nesta_lista": _proximo_nesta_lista(
            edital,
            ator,
            marco_id,
            lista_id,
            depois_de=andamento.CONVOCACAO,
            recem=resultado is not None,
        ),
        "erro": request.session.pop("erro_da_convocacao", None),
        # A recusa por validade leva ao lugar que resolve (187, UX-1103).
        "caminho_da_validade": _caminho_da_validade(request, edital),
    }


@require_http_methods(["GET"])
def convocacao_historico(request, edital_id, marco_id):
    """Todos os atos do recorte, com a proveniência de cada um (019, `FR-294`).

    **Inclusive os sucedidos.** Correção é sucessão, e é a linha anterior que explica o que foi
    corrigido e por quê — esconder as sucedidas deixaria a trilha contando metade da história.
    """
    from processo_seletivo.convocacao.application.selectors import (
        comunicacao_da_linha,
        convocacoes_do_recorte,
        desfecho_de,
        envio_de,
        identidades_de,
        leitura_do_recorte,
        vigentes,
    )

    ator, edital, _ = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.GET.get("lista"))
    # **Sem `_perfil_do_marco` aqui, pela razão que a `016` já registra**: aquele helper resolve o
    # marco na versão vigente e levanta 404 quando ele não está nela, de modo que uma Retificação
    # que removesse o marco faria desaparecer o histórico que explica os atos daquela época.
    perfil_id = _perfil_do_marco(edital, marco_id)
    convocacoes = convocacoes_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    if not convocacoes:
        # **A série gravada vem antes da norma vigente.** Os atos guardam o recorte pela identidade
        # do dia em que foram praticados, e uma Retificação que depois removesse a Modalidade, ou a
        # apontasse como a ampla, faria a normalização esconder a série que explica aqueles atos.
        # Só onde não há série alguma a pergunta é pela norma de agora, e aí o recorte inexistente
        # é 404, e a grafia-armadilha é a ampla (034, FR-499, FR-503).
        lista_id = _recorte_pedido(edital, marco_id, request.GET.get("lista"))
        convocacoes = convocacoes_do_recorte(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
    em_vigor = {c.id for c in vigentes(convocacoes)}
    # **A posição nova do reclassificado é derivada, e aparece no histórico** (019, `FR-291`). Ela
    # não é coluna: guardá-la exigiria `UPDATE` numa tabela append-only, e cada chamada seguinte a
    # deslocaria. O que o histórico mostra é onde ele está **agora** na fila — que é a pergunta que
    # quem conduz o certame faz ao ler a linha.
    contexto = leitura_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    posicoes = {str(item["id"]): indice for indice, item in enumerate(contexto["fila"], start=1)}
    forma_do_recorte = contexto["formaDoRecorte"]
    identificadas = identidades_de({c.inscricao_id for c in convocacoes})
    # **O ato citado pela data em que foi emitido, e não pelo identificador** (achado 19 do estudo
    # de 11/11/2026): o UUID só servia a quem consulta o banco. Duas consultas para a série
    # inteira; o identificador continua no `title`, para quem rastreia.
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.ocupacao.models import ApuracaoDeOcupacao

    apuracoes_citadas = dict(
        ApuracaoDeOcupacao.objects.filter(id__in={c.apuracao_id for c in convocacoes}).values_list(
            "id", "emitida_em"
        )
    )
    ordens_citadas = dict(
        AtoDeOrdenacao.objects.filter(
            id__in={c.ato_de_ordenacao_id for c in convocacoes}
        ).values_list("id", "emitido_em")
    )
    from processo_seletivo.convocacao.application import renuncia as nucleo_da_renuncia
    from processo_seletivo.convocacao.application import revisao as revisao_do_nao_atendimento

    return marcar_como_privada(
        render(
            request,
            "interface/convocacao_historico.html",
            {
                # As renúncias pelo portal e o que a comissão fez com cada uma (208, FR-11271).
                "renuncias": [
                    {
                        "ato": ato,
                        "situacao": situacao,
                        "inscricao": identificadas[ato.inscricao_id],
                    }
                    for ato, situacao in nucleo_da_renuncia.historico(
                        {c.inscricao_id for c in convocacoes}, processo=edital.processo
                    )
                ],
                # Os não atendimentos relidos, com os atos em ordem (212, FR-11623).
                "revisoes": [
                    {"inscricao": identificadas[c.inscricao_id], "atos": atos}
                    for c, atos in revisao_do_nao_atendimento.historico(convocacoes)
                ],
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "lista_id": lista_id,
                "serie": [
                    {
                        "inscricao": identificadas[convocacao.inscricao_id],
                        "convocacao": convocacao,
                        "desfecho": desfecho_de(convocacao),
                        "enviadaEm": envio_de(convocacao),
                        "comunicacoes": list(convocacao.comunicacoes.all()),
                        # A palavra do canal (125, FR-4000), sem consulta por linha.
                        **comunicacao_da_linha(convocacao, forma_do_recorte),
                        "vigente": convocacao.id in em_vigor,
                        "posicaoNaFila": posicoes.get(str(convocacao.inscricao_id)),
                        "apuracaoEmitidaEm": apuracoes_citadas.get(convocacao.apuracao_id),
                        "ordemEmitidaEm": ordens_citadas.get(convocacao.ato_de_ordenacao_id),
                    }
                    for convocacao in convocacoes
                ],
            },
        )
    )


# ---------------------------------------------------------------------------
# Os documentos da convocação (115).
#
# Três portas, e uma regra de autorização só: o predicado da conferência (FR-3595). Quem desfecha
# confere; o membro alocado à conferência confere e não desfecha; e ninguém mais abre o arquivo —
# nem o auditor, nem quem só consulta inscrições, nem o membro só alocado a uma Etapa (FR-3598).
# ---------------------------------------------------------------------------

#: O estado documental de uma linha da condução, dito para quem conduz (FR-3591, FR-3607).
ROTULO_DOCUMENTAL = {
    "SEM_EXIGENCIA": "Sem documento pedido",
    "AGUARDANDO_DOCUMENTACAO": "Aguardando documentação",
    "PARA_CONFERIR": "Documentos para conferir",
    "COM_PENDENCIA": "Documentos com pendência",
    "PRONTA_PARA_DECIDIR": "Pronta para decidir",
    "DECIDIDA": "Decidida",
    # Apresentados no local ou por outro canal: ninguém espera arquivo (217, FR-12057).
    "FORA_DO_PORTAL": "Documentos fora do portal",
}

#: A ordem da fila de conferência: o que pede trabalho primeiro (FR-3607).
ORDEM_DOCUMENTAL = (
    "PARA_CONFERIR",
    "COM_PENDENCIA",
    "AGUARDANDO_DOCUMENTACAO",
    "FORA_DO_PORTAL",
    "PRONTA_PARA_DECIDIR",
    "SEM_EXIGENCIA",
    "DECIDIDA",
)

ROTULO_DO_ITEM = {
    "A_APRESENTAR": "A apresentar",
    "RECEBIDO": "Recebido, aguardando conferência",
    "PENDENTE": "Pendente",
    # O nome do reenviado é um só, na gestão e no portal (154, FR-6211).
    "COMPLEMENTADO": vocabulario_dos_documentos.REENVIADO,
    "CONFORME": "Conforme",
    # **"após análise"** (131, UX-301): é juízo de quem conferiu, e não o "não se aplica" do
    # recorte, que nem chega a esta página.
    "NAO_SE_APLICA": "Não se aplica após análise",
}


def _convocacao_para_conferir(request, edital_id, convocacao_id):
    """A porta dos documentos da convocação: o predicado único (115, FR-3595, FR-3599).

    **404 para o que está fora do alcance**: escopo alheio, Edital ou convocação inexistente, e a
    convocação de Perfil que a alocação não cobre. **Recusa de autorização para quem está no escopo
    e não tem base nenhuma**, como a condução já responde (033, `FR-478`).
    """
    from processo_seletivo.comissoes.domain.autorizacao import (
        BASES_DA_CONFERENCIA,
        perfis_da_conferencia,
        pode_conferir_documentos,
    )
    from processo_seletivo.convocacao.models import Convocacao

    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None, None
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    convocacao = (
        Convocacao.objects.filter(pk=convocacao_id, edital=edital)
        .select_related("inscricao")
        .first()
    )
    if convocacao is None:
        raise Http404
    base = pode_conferir_documentos(ator, edital, convocacao.perfil_id)
    if base is None:
        if perfis_da_conferencia(ator, edital):
            raise Http404
        require_authorization_base(False, bases=BASES_DA_CONFERENCIA)
    return ator, edital, convocacao, base


@require_http_methods(["GET"])
def documentos_da_convocacao(request, edital_id, marco_id, convocacao_id):
    """Os documentos de uma convocação, item a item, com a conferência (115, FR-3608).

    **Filha da condução**, e não painel novo: chega-se a ela pela linha da convocação. Abrir a
    página deixa rastro (FR-3604), e abrir cada arquivo também — é a abertura que o "conforme"
    exige (FR-3611).

    Desde a 157, o contexto é montado por `_contexto_dos_documentos`, que os fragmentos do registro
    sem recarga e da releitura do cartão também usam: o que eles trocam no lugar é, por construção,
    o que a página recarregada mostraria (SC-2146). Só a página grava a consulta.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app

    ator, edital, convocacao, base = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    contexto = _contexto_dos_documentos(request, ator, edital, marco_id, convocacao)
    raiz = contexto["raiz"]
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=base.permissao,
            operation=documentos_app.CONSULTAR_DOCUMENTOS,
            aggregate=raiz,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=f"Documentos da chamada {raiz.id}.",
            new_state="",
            new_revision=None,
        )
    return marcar_como_privada(
        render(
            request,
            "interface/convocacao_documentos.html",
            {
                **contexto,
                "recusa": _recusa_da_conferencia(
                    request, contexto["leitura"], pode_conferir=contexto["pode_conferir"]
                ),
                "aviso": request.session.pop("aviso_da_conferencia", None),
            },
        )
    )


def _consulta_do_formulario(request, lista):
    """A lista e a relação que o formulário trouxe, relidas e remontadas (216, FR-12134)."""
    consulta, _ = quadro_da_convocacao.ler(QueryDict(request.POST.get("relacao") or ""))
    return quadro_da_convocacao.endereco("", lista, consulta)


def _relacao_dos_documentos(request, edital, marco_id, vigente, vizinhas):
    """A relação de onde a pessoa veio, na página dos documentos (216, FR-12134).

    Com relação no endereço, as vizinhas e a próxima a conferir são as dela; sem, continuam as do
    recorte, e a leitura não paga nada a mais.
    """
    pares = request.GET if "relacao" not in request.POST else QueryDict(request.POST["relacao"])
    consulta, _ = quadro_da_convocacao.ler(pares)
    lista_id = str(vigente.lista_id) if vigente.lista_id else None
    outra_no_recorte = bool(vizinhas["proxima_a_conferir"])
    if not consulta.vazia:
        vizinhas = {**vizinhas, **_vizinhas_da_consulta(edital, vigente, consulta)}

    def documentos_de(pessoa):
        return quadro_da_convocacao.endereco(
            reverse(
                "interface:documentos-da-convocacao",
                args=[edital.id, marco_id, pessoa["convocacao"].id],
            ),
            lista_id,
            consulta,
        )

    return {
        "vizinhas": {
            **vizinhas,
            **{
                f"url_da_{qual}": documentos_de(vizinhas[qual])
                for qual in ("anterior", "seguinte", "proxima_a_conferir")
                if vizinhas.get(qual)
            },
        },
        "url_da_pessoa": _url_da_pessoa(edital.id, marco_id, vigente.id, lista_id, consulta),
        "url_da_relacao": quadro_da_convocacao.endereco(
            reverse("interface:convocacao", args=[edital.id, marco_id]), lista_id, consulta
        )
        + "#chamadas",
        "titulo_da_relacao": quadro_da_convocacao.titulo(consulta),
        "relacao": urlencode(consulta.pares()),
        # O cartão se recarrega sozinho depois de uma abertura: sem a relação no endereço dele, o
        # formulário novo a perdia.
        "consulta_do_cartao": quadro_da_convocacao.endereco("", lista_id, consulta),
        "outra_no_recorte": outra_no_recorte,
    }


def _vizinhas_da_consulta(edital, vigente, consulta):
    """As vizinhas na relação, na forma que a página dos documentos já lê."""
    from processo_seletivo.convocacao.application.selectors import leitura_do_recorte

    linhas = leitura_do_recorte(
        edital=edital,
        perfil_id=vigente.perfil_id,
        marco_id=vigente.marco_id,
        lista_id=vigente.lista_id,
    )["linhas"]
    _documentos_por_linha(linhas, ordem=consulta.ordem)
    achadas = quadro_da_convocacao.vizinhas(linhas, consulta, vigente.id)

    def pessoa(linha):
        return {"convocacao": linha["convocacao"], **linha["inscricao"]} if linha else None

    # A próxima **depois** desta, e depois as de antes: quem confere segue adiante.
    a_conferir = [
        linha
        for linha in quadro_da_convocacao.filtrar(linhas, consulta)
        if atendimento_da_convocacao.CONFERIR in linha["atendimento"].filtros
        and linha["convocacao"].id != vigente.id
    ]
    posicao = {linha["convocacao"].id: n for n, linha in enumerate(linhas)}
    aqui = posicao.get(vigente.id, 0)
    a_conferir.sort(key=lambda linha: posicao[linha["convocacao"].id] < aqui)
    return {
        "anterior": pessoa(achadas["anterior"]),
        "seguinte": pessoa(achadas["seguinte"]),
        "proxima_a_conferir": pessoa(a_conferir[0] if a_conferir else None),
        "posicao": achadas["posicao"],
        "total": achadas["total"],
    }


def _contexto_dos_documentos(request, ator, edital, marco_id, convocacao):
    """O que a página dos documentos mostra — e os fragmentos dela trocam (157, FR-6514).

    Sem registro de consulta: quem grava é a página (FR-3604 da `115`). Sem a recusa e o aviso da
    sessão, que são de um carregamento só, e que a página acrescenta.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.application import resposta as resposta_app
    from processo_seletivo.convocacao.application.selectors import (
        desfecho_de,
        envio_de,
        estado_de,
        identidades_de,
        reaberta,
    )
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    raiz = documentos_app.raiz_da_chamada(convocacao)
    vigente = documentos_app.vigente_da_chamada(raiz)
    desfecho = desfecho_de(vigente)
    # **A pessoa no recorte dela** (143, FR-5019 a FR-5024): as pessoas vizinhas, numa leitura do
    # recorte que traz também a leitura documental e a identidade desta — não se leem de novo
    # (revisão do #453). Fora do recorte, que não deveria acontecer, a leitura da chamada sozinha.
    vizinhas = conducao_da_convocacao.pessoas_do_recorte(edital=edital, vigente=vigente)
    leitura = vizinhas["leituras"].get(raiz.id) or documentos_app.leitura_da_chamada(
        raiz, decidida=desfecho is not None
    )
    inscricao = (
        vizinhas["identidades"].get(convocacao.inscricao_id)
        or identidades_de({convocacao.inscricao_id})[convocacao.inscricao_id]
    )
    apresentacoes = [a.id for lido in leitura.itens for a in lido.apresentacoes]
    # O lugar (Edital, Perfil, marco e lista), o passo e o aviso da pendência — os mesmos do cartão
    # da chamada. O recorte é o da convocação, e não o do endereço: a página sabe de que lista é.
    agora = timezone.now()
    lista_id = request.GET.get("lista") or (str(vigente.lista_id) if vigente.lista_id else "")
    previa_do_aviso = avisos_pendencias.previa(
        actor=ator,
        edital=edital,
        perfil_id=vigente.perfil_id,
        marco_id=vigente.marco_id,
        lista_id=vigente.lista_id,
        agora=agora,
        conducao={
            "convocacoes": vizinhas["convocacoes"],
            "raizes": vizinhas["raizes"],
            "leituras": vizinhas["leituras"],
        },
    )
    linha = {
        "convocacao": vigente,
        "desfecho": desfecho,
        "estado": estado_de(vigente, agora=agora),
        "reaberta": reaberta(vigente),
        "documentos": leitura if leitura.pedidos else None,
        **vizinhas["comunicacao"],
    }
    # O mesmo passo do cartão da chamada, pela mesma situação da resposta (211, FR-11506).
    resposta_app.anotar([linha], raizes={vigente.id: raiz}, leituras={raiz.id: leitura})
    conducao_da_convocacao.anotar(
        [linha],
        convocacoes=vizinhas["convocacoes"],
        raizes={vigente.id: raiz},
        previa_do_aviso=previa_do_aviso,
        agora=agora,
    )
    abertas_por_voce = set(
        RegistroAuditoria.objects.filter(
            operation=documentos_app.CONSULTAR_APRESENTACAO,
            actor_subject=ator.subject,
            aggregate_id__in=apresentacoes,
        ).values_list("aggregate_id", flat=True)
    )
    # E com o Processo aberto: o comando recusa conferir em estado final, e o formulário seria
    # convite a um ato que não existe mais (revisão do #369).
    pode_conferir = desfecho is None and edital.processo.status not in PROCESSO_FINAL
    urls, tamanhos = _arquivos_dos_documentos(edital, marco_id, raiz, leitura)
    return {
        "processo": edital.processo,
        "edital": edital,
        "marco_id": marco_id,
        "lista_id": lista_id,
        "convocacao": vigente,
        "contexto_do_recorte": conducao_da_convocacao.contexto_do_recorte(
            edital, marco_id, vigente.lista_id
        ),
        "linha": linha,
        "enviada_em": envio_de(vigente),
        "primeiro_a_conferir": next(
            (
                lido
                for lido in leitura.pedidos
                if lido.estado in ("RECEBIDO", "COMPLEMENTADO") or lido.sem_condicao_publicada
            ),
            None,
        ),
        # O desfecho é da gestão (D-005): o link ao cartão da chamada, só para quem conduz.
        "pode_emitir": pode_gerir_comissao(ator, edital.processo) is not None,
        "url_da_convocacao": _volta_para_convocacao(edital.id, marco_id, lista_id),
        **_relacao_dos_documentos(request, edital, marco_id, vigente, vizinhas),
        "raiz": raiz,
        "desfecho": desfecho,
        "inscricao": inscricao,
        "dois_nomes": _quem_tem_dois_nomes(raiz.inscricao_id, confere=pode_conferir),
        "leitura": leitura,
        "rotulo_documental": ROTULO_DOCUMENTAL.get(leitura.estado, ""),
        "rotulo_do_item": ROTULO_DO_ITEM,
        "abertas_por_voce": abertas_por_voce,
        "pode_conferir": pode_conferir,
        "chave_idempotencia": uuid4().hex,
        "proximo_nesta_lista": _proximo_nesta_lista(
            edital, ator, marco_id, getattr(vigente, "lista_id", None)
        ),
        "urls_dos_documentos": urls,
        "tamanhos": tamanhos,
    }


def _arquivos_dos_documentos(edital, marco_id, raiz, leitura):
    """O endereço e o tamanho legível do arquivo de cada apresentação (157, FR-6512, UX-641).

    O tamanho é o do arquivo guardado, lido do armazenamento e não do banco: o mesmo que o envio
    conferiu contra o limite. O arquivo que não se lê fica sem tamanho, e quem o abre recebe a
    recusa de arquivo indisponível (FR-3695 da `117`).
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app

    urls, tamanhos = {}, {}
    for lido in leitura.itens:
        for apresentacao in lido.apresentacoes:
            urls[apresentacao.id] = reverse(
                "interface:documento-da-convocacao",
                args=[edital.id, marco_id, raiz.id, apresentacao.id],
            )
            try:
                tamanhos[apresentacao.id] = tamanho_legivel(
                    documentos_app.fonte_do_arquivo(apresentacao).arquivo.size
                )
            except (OSError, ValueError, AttributeError):
                tamanhos[apresentacao.id] = ""
    return urls, tamanhos


def _recusa_da_conferencia(request, leitura, *, pode_conferir):
    """A recusa da última conferência, e onde a página a imprime (FR-3611).

    **No cartão do item, quando o formulário dele está na página**; no topo, quando não está. O
    formulário some quando a chamada ganhou desfecho ou o Processo se encerrou entre abrir a página
    e registrar — e são justamente as recusas dessas duas corridas que se perdiam se a recusa só
    morasse no cartão. O item volta como UUID, para o template compará-lo ao id do item; o que não
    se lê como UUID se perde, e a página abre sem recusa, como abriria sem ela.
    """
    recusa = request.session.pop("recusa_da_conferencia", None)
    if not isinstance(recusa, dict):
        return None
    try:
        item = UUID(str(recusa.get("item")))
    except ValueError:
        return None
    no_cartao = pode_conferir and any(lido.item.id == item for lido in leitura.pedidos)
    # O item fica nulo quando a recusa vai ao topo: nenhum cartão a reclama, e a âncora do endereço
    # (`#recusa-<item>`) passa a ser a do topo.
    return {**recusa, "item": item if no_cartao else None, "no_topo": not no_cartao, "ancora": item}


def _espera_do_corte(edital, marco_id, lista_id):
    """A espera recomendada do primeiro corte desta lista, ou `None` (133, FR-4544, FR-4546).

    **A mesma leitura do andamento** (`andamento.espera_da_lista`): a tela do corte diz a
    consequência antes do botão, e o cartão do Edital diz a mesma coisa. O botão continua: esperar é
    recomendação, e não impedimento (R2 do usuário).
    """
    from processo_seletivo.interface import andamento, conducao_do_marco

    _, _, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    if marco is None:
        return None
    return andamento.espera_da_lista(
        edital=edital, marco=marco, lista_id=lista_id, at=timezone.now()
    )


def _reingressos_no_corte(edital, marco_id):
    """Quantas inscrições reabilitadas por recurso ainda não têm resultado numa Etapa do marco (141,
    FR-4840, D-005).

    **O predicado da publicação, e o mesmo que segura o corte no andamento** (D-003): a tela e o
    Centro concordam sobre quando o corte espera. A conferência da ordem avisa a partir da proposta
    da ordem, que esta tela não tem; o reingresso é o caso do F-2, em que o reabilitado fica sem
    posição e, por isso, fora da faixa. O aviso não impede: o comando aceita o corte (FR-4841).
    """
    from processo_seletivo.divulgacao.domain.publicabilidade import reingressos_pendentes
    from processo_seletivo.interface import andamento, conducao_do_marco

    _, _, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    if marco is None or andamento.por_sorteio(marco):
        return 0
    return len(reingressos_pendentes(edital=edital, marco=marco, at=timezone.now()))


def _marco_intermediario(edital, marco_id, rota):
    """O impedimento do marco intermediário para a tela, com o link do marco que apura (133,
    FR-4538), ou `None`. A frase é a da recusa do comando: a tela prevê o que ele diria.

    Pela busca única do marco (`marco_publicado`): uma leitura da versão vigente, com o Perfil.
    """
    from processo_seletivo.classificacao.application import marco_intermediario
    from processo_seletivo.interface import conducao_do_marco

    conteudo, perfil, _ = conducao_do_marco.marco_publicado(edital, marco_id)
    if perfil is None:
        return None
    impedimento = marco_intermediario.impedimento(conteudo, perfil.get("id"), marco_id)
    if impedimento is None:
        return None
    return {
        **impedimento,
        "url": reverse(rota, args=[edital.id, impedimento["marco_que_le_id"]]),
    }


def _proximo_nesta_lista(
    edital,
    ator,
    marco_id,
    lista_id,
    *,
    todas_as_listas=False,
    depois_de=None,
    recem=True,
    publica_aqui=True,
):
    """O "Próximo nesta lista": depois de um ato (127, FR-4090 a FR-4092, D-015) e para quem volta
    à lista com o ato em dia (290, FR-19607).

    **Um callable, e não o valor**: o template só o lê onde o bloco aparece, uma vez, com
    `{% with %}`. Quem o lê paga a derivação do Perfil do marco, e não a do Edital inteiro. A tela
    do sorteio não o usa: ela já mostra a ação da vez no alto (264).

    **"Sua" é a regra do andamento** (`Andamento.e_sua`), a mesma do nível 1: a porta do papel, a
    mesa da `104` e a alocação à conferência. Refazê-la aqui era a segunda regra que diverge.

    **Sem ato recém-praticado (`recem=False`), o bloco só fala quando tem o que dizer**: com o
    Processo encerrado, nenhum ato da comissão é aceito, e sem nada em aberto a lista pode só estar
    à espera de algo que a derivação não nomeia. E um erro de leitura não derruba a página.
    """

    def ler():
        lido = andamento.do_edital(edital, ator, perfis=[_perfil_do_marco(edital, marco_id)])
        if lido is None or (not recem and not lido.alcance.ativo):
            return None
        proximo = _o_proximo(lido, edital, marco_id, lista_id, todas_as_listas, depois_de)
        if not recem and proximo["desta"] is None:
            proximo["so_as_outras"] = True
        if not publica_aqui:
            for item in [proximo["desta"], *(item for _, item in proximo["outras"])]:
                if item is not None and item["natureza"] == andamento.RESULTADO:
                    item["url"] = ""
        return proximo

    def sem_derrubar():
        try:
            return ler()
        except Exception:  # noqa: BLE001 — a mesma razão de `andamento.do_edital`
            logger.exception("proximo_indisponivel", extra={"edital": str(edital.id)})
            return None

    return ler if recem else sem_derrubar


def _o_proximo(atual, edital, marco_id, lista_id, todas_as_listas, depois_de=None):
    """O bloco do "Próximo nesta lista", lido de um andamento já derivado."""
    desta, outras, perfil = andamento.da_lista(
        atual,
        marco_id,
        lista_id,
        preferir=atual.e_sua,
        todas_as_listas=todas_as_listas,
        depois_de=depois_de,
    )
    com_quem = quem_faz_o_que.leitor(edital, atual)

    def de_quem(celula):
        """Quem pratica o que não é da pessoa: o nome, a falta, ou o papel (290, FR-19606)."""
        papel = andamento.PAPEIS.get(celula.responsavel, "")
        if celula.situacao not in andamento.A_PRATICAR or not papel:
            return ""
        # A avaliação é de quem está alocado **àquela** Etapa: sem o id dela, a leitura diria que
        # não há ninguém.
        etapa = next(
            (
                ponto.etapa.get("id")
                for no_perfil in atual.perfis
                for ponto in no_perfil.pontos
                if ponto.etapa and any(x is celula for x in ponto.celulas.values())
            ),
            None,
        )
        nomes, falta = com_quem(
            celula.responsavel, etapa_id=etapa, perfil_id=(perfil or {}).get("id")
        )
        return f" ({falta})" if falta else f", com {nomes or papel.lower()}"

    def item(celula):
        sua = atual.e_sua(celula, perfil)
        # O nome do Centro, e não o termo do GPS (U2, B7): "Próximo nesta lista" é o mesmo ato.
        ato = (
            conceitos.ato_simples(celula.natureza, celula.ato, celula.avanca)
            if celula.ato
            else celula.rotulo
        )
        return {
            "ato": ato,
            "ato_minusculo": ato[:1].lower() + ato[1:],
            "natureza": celula.natureza,
            "condicional": celula.condicional,
            "situacao": celula.situacao,
            "rotulo": celula.rotulo,
            "razao": celula.razao,
            "sua": sua,
            "url": celula.url if sua else "",
            "com_quem": "" if sua else de_quem(celula),
        }

    homonima = ha_homonima_da_ampla(
        rotulo
        for no_perfil in atual.perfis
        if no_perfil.perfil is perfil
        for _, rotulo in no_perfil.listas
    )
    das_outras = [
        (NOME_DA_AMPLA if rotulo == ROTULO_DA_AMPLA and not homonima else rotulo, item(celula))
        for rotulo, celula in outras
    ]
    # A condicional por último, como no Centro (290, FR-19600).
    das_outras.sort(key=lambda par: par[1]["condicional"])
    return {
        "desta": item(desta) if desta is not None else None,
        "outras": das_outras,
        # As que a própria pessoa resolve, para quem só voltou à página (290, FR-19607).
        "outras_suas": [par for par in das_outras if par[1]["url"] and not par[1]["condicional"]],
        # **O retorno vem com o bloco, e não de cada tela** (139, FR-4768): a tela que passar a
        # mostrá-lo ganha a volta sem lembrar dela, e a volta nunca aparece sem ele. Desde a
        # `138` o Centro é a página do Edital (FR-4864), cuja porta é o escopo do Edital, a
        # mesma desta tela.
        "centro": reverse("interface:detalhe", args=[edital.id]),
    }


@xframe_options_sameorigin
@require_http_methods(["GET"])
def documento_da_convocacao(request, edital_id, marco_id, convocacao_id, apresentacao_id):
    """O arquivo apresentado na convocação, conferido **antes** de sair um byte (FR-3605, FR-3606).

    A mesma entrega do documento da inscrição: cópia verificada, `inline` para ver, `?baixar=1` como
    ação secundária individual. Não há lote. A abertura fica na trilha, sob a apresentação — é ela
    que o "conforme" lê (FR-3611).

    **A abertura é o acesso ao arquivo, gravado ao fim da entrega** (157, FR-6544; decisão do
    usuário de 11/11/2026: *"abertura como acesso ao arquivo vigente, sem afirmar comprovação
    de exibição ou leitura"*). Antes, a consulta era gravada aqui, antes da resposta, e o pedido
    que caía no primeiro byte virava abertura. Agora quem a grava é a própria entrega, depois do
    último bloco (`entregar_e_registrar_ao_fim`); o clique, o painel e o pedido interrompido não
    gravam nada.

    **Emoldurável pela própria origem** (157, FR-6504), como o documento da Mesa: a conferência o
    mostra num painel ao lado do formulário. E o painel pede com `?painel=1`, que muda só a forma da
    recusa da entrega — integridade e arquivo indisponível — para um documento pequeno, legível
    dentro da moldura (FR-6510). Sem o parâmetro, a recusa é a página da área, como antes; e a
    autorização não muda com ele.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.models import ApresentacaoDeDocumento, ItemDaListaDaConvocacao

    ator, edital, convocacao, base = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    raiz = documentos_app.raiz_da_chamada(convocacao)
    apresentacao = (
        ApresentacaoDeDocumento.objects.select_related(
            "item", "documento_da_inscricao", "apresentacao_de_origem"
        )
        .filter(pk=apresentacao_id, item__chamada=raiz)
        # O item que o recorte excluiu não se abre, como não se confere (131, FR-4464). Hoje não há
        # apresentação nele — o envio é recusado —, e a regra fica aqui para continuar não havendo.
        .exclude(item__situacao=ItemDaListaDaConvocacao.Situacao.NAO_SE_APLICA)
        .first()
    )
    if apresentacao is None:
        raise Http404
    no_painel = bool(request.GET.get("painel"))
    baixar = bool(request.GET.get("baixar"))

    def registrar(operacao, motivo):
        with command_context() as agora:
            record_event(
                actor=ator,
                permission=base.permissao,
                operation=operacao,
                aggregate=apresentacao,
                now=agora,
                correlation_id=getattr(request, "correlation_id", ""),
                # O requisito, e nunca o nome do arquivo (FR-3603). O download fica dito.
                reason=motivo,
                new_state="",
                new_revision=None,
            )

    requisito = f"requisito {apresentacao.item.requisito_id}"
    fonte = documentos_app.fonte_do_arquivo(apresentacao)
    try:
        copia, calculado = copia_verificada(fonte)
    except ArquivoIndisponivel as recusa:
        # Antes da `117` esta linha era o 500 sem evento (§2.9 do diagnóstico, FR-3695).
        registrar("ARQUIVO_INDISPONIVEL", requisito)
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise
    if calculado != apresentacao.content_hash:
        copia.close()
        registrar("INTEGRIDADE", requisito)
        recusa = _documento_nao_integro()
        if no_painel:
            return _recusa_no_painel(request, recusa)
        raise recusa
    return entregar_e_registrar_ao_fim(
        fonte,
        anexo=baixar,
        verificado=copia,
        ao_fim=lambda: registrar(
            documentos_app.CONSULTAR_APRESENTACAO, requisito + (", baixado" if baixar else "")
        ),
    )


@require_http_methods(["GET"])
def requerimento_para_assinar(request, edital_id, marco_id, convocacao_id):
    """O Requerimento com o campo de assinatura, para quem recebe no balcão ou confere (242).

    Pela porta da conferência, e registrado: traz filiação, documento e endereço da pessoa.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.requerimentos.application.documento_da_pessoa import para_assinar

    ator, edital, convocacao, base = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    raiz = documentos_app.raiz_da_chamada(convocacao)
    lido = documentos_app.leitura_da_chamada(raiz).assinatura
    if lido is None or not lido.a_assinar:
        raise Http404
    perfil = next(
        (
            p
            for p in raiz.versao.content.get("profiles") or []
            if str(p.get("id")) == str(raiz.perfil_id)
        ),
        {},
    )
    documento = para_assinar(
        lido.requerimento, raiz.inscricao, edital, perfil.get("name") or perfil.get("code") or ""
    )
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=base.permissao,
            operation="CONSULTAR_REQUERIMENTO_PARA_ASSINAR",
            aggregate=lido.requerimento,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=f"inscrição {raiz.inscricao_id}",
            new_state="",
            new_revision=None,
        )
    resposta = HttpResponse(documento, content_type="application/pdf")
    resposta["Content-Disposition"] = (
        f'inline; filename="requerimento-de-matricula-{raiz.inscricao.protocolo}.pdf"'
    )
    return marcar_como_privada(resposta)


def _recusa_no_painel(request, recusa):
    """A recusa da entrega, legível **dentro** do painel do visualizador (157, FR-6510, FR-6545).

    A recusa que sai como exceção vira a página da área, e o `X-Frame-Options: DENY` do resto do
    sistema a bloqueia na moldura: o painel mostrava a página de bloqueio do navegador, e não a
    frase. Esta é um documento pequeno, sem a barra da gestão, emoldurável pela própria origem. A
    raiz leva `data-recusa-no-painel`, e o visualizador leva a frase para o texto do painel.
    """
    resposta = render(
        request,
        "interface/_recusa_no_painel.html",
        {"detalhe": recusa.detail, "codigo": recusa.code},
        status=recusa.status,
    )
    # O middleware não sobrescreve o cabeçalho que a resposta já traz.
    resposta["X-Frame-Options"] = "SAMEORIGIN"
    return marcar_como_privada(resposta)


@require_http_methods(["POST"])
def conferir_documento_view(request, edital_id, marco_id, convocacao_id, item_id):
    """Registra a conferência de um item e volta à página dos documentos (FR-3585).

    **Com `HX-Request`, sem recarga** (157, FR-6514 a FR-6518): o mesmo comando, a mesma chave e a
    mesma recusa, e a resposta é o cartão do item, com a situação, as pessoas do recorte e a
    confirmação trocadas no lugar. Sempre 200 — o htmx não troca resposta 4xx (a recusa de fragmento
    da gestão é assim desde a 086). Sem o cabeçalho, o redirecionamento de sempre.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao

    sem_recarga = request.headers.get("HX-Request") == "true"
    ator, edital, convocacao, _ = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        if sem_recarga:
            # A sessão terminou entre abrir a página e registrar (157, FR-6518, UX-646). O
            # formulário fica, com o que foi digitado: só a mensagem dele é trocada.
            return _mensagem_do_formulario(
                item_id,
                "A conferência não foi registrada. Sua sessão terminou; entre de novo. "
                "O que você marcou continua aqui.",
            )
        return identidade.pedir_identificacao(request)
    # O recorte vem do formulário, e vai codificado: um valor com `#` ou `&` deslocaria a âncora do
    # item, ou da recusa, para dentro da query.
    lista = request.POST.get("lista")
    destino = reverse(
        "interface:documentos-da-convocacao", args=[edital.id, marco_id, convocacao.id]
    ) + _consulta_do_formulario(request, lista)
    raiz = documentos_app.raiz_da_chamada(convocacao)
    if not raiz.itens_da_lista.filter(pk=item_id).exists():
        raise Http404
    preenchido = {
        "resultado": request.POST.get("resultado") or "",
        "motivo": request.POST.get("motivo") or "",
        "motivo_da_substituicao": request.POST.get("motivo_da_substituicao") or "",
    }
    recusa = None
    try:
        documentos_app.conferir(
            actor=ator,
            item_id=item_id,
            apresentacao_id=request.POST.get("apresentacao") or None,
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-conferencia-{convocacao.id}",
            **preenchido,
        )
    except DomainError as erro:
        if erro.status == 404:
            raise Http404 from erro
        # **A recusa volta ao cartão do documento, e não ao topo** (FR-3611). O endereço leva a tela
        # ao item, e a recusa era impressa acima do contexto e da situação, a uma tela inteira dali:
        # quem marcava "conforme" sem abrir o arquivo via a página recarregar no mesmo lugar e
        # concluía que o botão não fazia nada. O que foi marcado e digitado volta junto — o motivo
        # do "não se aplica", que a mesma regra recusa, se perdia.
        superada = erro.code == nomes_da_convocacao.VERSAO_SUPERADA
        recusa = {
            "item": str(item_id),
            "detalhe": erro.detail,
            # O link "abrir a versão" só acompanha a recusa que pede a abertura — a da versão
            # superada também, que manda abrir a atual. Ao lado de "diga o motivo", ele mandaria
            # abrir o arquivo para resolver outra coisa.
            "falta_abrir": superada
            or erro.code
            in (
                nomes_da_convocacao.CONFORME_SEM_ABERTURA,
                nomes_da_convocacao.NAO_SE_APLICA_SEM_ABERTURA,
            ),
            # A recusa por falta de abertura diz o que falta e como prosseguir (157, UX-651); a
            # da versão superada fica com a frase do comando, que nomeia a versão nova.
            "sem_abertura": erro.code
            in (
                nomes_da_convocacao.CONFORME_SEM_ABERTURA,
                nomes_da_convocacao.NAO_SE_APLICA_SEM_ABERTURA,
            ),
            **preenchido,
            # O juízo era sobre a versão anterior: marcado de volta, ele apareceria como juízo sobre
            # a nova, que a pessoa ainda não viu. O texto digitado fica, para ser relido.
            **({"resultado": ""} if superada else {}),
        }
    if sem_recarga:
        return _conferencia_sem_recarga(
            request, ator, edital, marco_id, convocacao, item_id, recusa, destino
        )
    if recusa is not None:
        request.session["recusa_da_conferencia"] = recusa
        return redirect(f"{destino}#recusa-{item_id}")
    request.session["aviso_da_conferencia"] = "Conferência registrada."
    return redirect(f"{destino}#item-{item_id}")


def _mensagem_do_formulario(item_id, frase):
    """Só a mensagem do formulário, quando nada mais pode ser lido (157, FR-6518)."""
    resposta = HttpResponse(escape(frase))
    resposta["HX-Retarget"] = f"#mensagem-{item_id}"
    resposta["HX-Reswap"] = "innerHTML"
    return marcar_como_privada(resposta)


def _conferencia_sem_recarga(request, ator, edital, marco_id, convocacao, item_id, recusa, destino):
    """O cartão, a situação, as pessoas do recorte e a confirmação, no lugar (157, R-006).

    Montados pelo mesmo `_contexto_dos_documentos` da página: o que troca é o que a página
    recarregada mostraria (SC-2146). A recusa que não tem cartão onde morar — o formulário some
    quando a chamada ganhou desfecho ou o Processo se encerrou — recarrega a página inteira, com a
    recusa no alto, como no caminho sem script (FR-6516).
    """
    contexto = _contexto_dos_documentos(request, ator, edital, marco_id, convocacao)
    lido = next((lido for lido in contexto["leitura"].pedidos if lido.item.id == item_id), None)
    if recusa is not None and (lido is None or not contexto["pode_conferir"]):
        request.session["recusa_da_conferencia"] = recusa
        resposta = HttpResponse("")
        resposta["HX-Refresh"] = "true"
        return marcar_como_privada(resposta)
    if lido is None:
        resposta = HttpResponse("")
        resposta["HX-Redirect"] = destino
        return marcar_como_privada(resposta)
    if recusa is not None:
        recusa = {**recusa, "item": item_id, "no_topo": False, "ancora": item_id}
    corpo = render_to_string(
        "interface/_documento_da_convocacao.html",
        {
            **contexto,
            "lido": lido,
            "recusa": recusa,
            "confirmacao": None
            if recusa is not None
            else _confirmacao_da_conferencia(contexto, lido),
        },
        request=request,
    )
    parciais = ("interface/_situacao_dos_documentos.html", "interface/_pessoas_do_recorte.html")
    for parcial in parciais:
        corpo += render_to_string(parcial, {**contexto, "oob": True}, request=request)
    return marcar_como_privada(HttpResponse(corpo))


def _confirmacao_da_conferencia(contexto, lido):
    """O que foi registrado e o passo seguinte da conferência (157, FR-6519 a FR-6522, R-007).

    **Oferece, e não abre nem registra.** O próximo documento é um link de abrir como os do cartão —
    no painel em tela larga, fora da página na estreita, sempre por gesto (D-003 da 157). Sem
    documento a conferir nesta pessoa, a próxima pessoa com documento a conferir, pelo critério da
    FR-5024 da `143`; sem nenhuma, o fim do recorte. E, terminada a pessoa com pendência, o pedido
    de aviso dela (D-008 da 157).
    """
    conferencia = lido.conferencia
    resultado = conferencia.get_resultado_display().lower() if conferencia is not None else ""
    proximo = next(
        (
            outro
            for outro in contexto["leitura"].pedidos
            if outro.item.id != lido.item.id
            and outro.vigente is not None
            and outro.estado in ("RECEBIDO", "COMPLEMENTADO")
        ),
        None,
    )
    aviso = contexto["linha"].get("aviso")
    pendente = conferencia is not None and conferencia.resultado == "PENDENTE"
    pedido = None
    if proximo is None and aviso is not None and aviso.pendencia_em is not None:
        pedido = _oferta_do_pedido_de_aviso(aviso)
    return {
        "nome": lido.nome,
        "resultado": resultado,
        "pendente": pendente,
        "pessoa": contexto["inscricao"]["nome"],
        "proximo": proximo,
        "proxima_pessoa": contexto["vizinhas"].get("proxima_a_conferir"),
        "pedido_de_aviso": pedido,
    }


def _oferta_do_pedido_de_aviso(aviso):
    """O gesto do aviso de uma pessoa, ou por que não cabe agora (157, FR-6537, FR-6541).

    Lido da mesma prévia que a tela da convocação usa (FR-4605 da `134`): a regra é uma só. A data
    só no "já avisada hoje", porque é o único motivo que o tempo resolve sozinho; nada é agendado.
    """
    if aviso.aviso_em is not None:
        # Já houve aviso desde esta pendência: a situação, acima, diz o que aconteceu com ele.
        return None
    if not aviso.habilitado:
        return {"desabilitado": True}
    if aviso.alcancavel:
        return {"alcancavel": True}
    if aviso.alcancavel is None:
        return None
    if aviso.motivo == avisos_pendencias.JA_AVISADA_HOJE:
        return {
            "motivo": aviso.motivo,
            "a_partir_de": avisos_pendencias.proximo_dia_do_pedido(timezone.now()),
        }
    return {"motivo": aviso.motivo}


@require_http_methods(["POST"])
def pedir_aviso_de_pendencia_view(request, edital_id, marco_id, convocacao_id):
    """*"Pedir aviso para ‹nome›"*: o aviso de pendência de uma pessoa (157, D-008).

    FR-6537 a FR-6542 da `157`.

    **O gesto da `134`, no recorte de uma pessoa** (FR-4603 da `134`, revista): o mesmo comando, a
    mesma autorização de quem confere, o mesmo limite de um aviso por pessoa, por chamada, por dia,
    e nada agendado. Grava, e não envia: quem envia é o despacho (FR-4619 da `134`). Registrar a
    pendência continua sem gravar aviso (FR-4604 da `134`): este é sempre um gesto à parte.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_app

    sem_recarga = request.headers.get("HX-Request") == "true"
    ator, edital, convocacao, _ = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    vigente = documentos_app.vigente_da_chamada(documentos_app.raiz_da_chamada(convocacao))
    try:
        avisos_pendencias.avisar_pendencias(
            actor=ator,
            edital_id=edital.id,
            perfil_id=vigente.perfil_id,
            marco_id=vigente.marco_id,
            lista_id=vigente.lista_id,
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=getattr(request, "correlation_id", ""),
            convocacao_id=vigente.id,
        )
        frase = (
            "Aviso solicitado; aguardando envio. A mensagem sai pelo despacho dos avisos, e não "
            "neste clique."
        )
    except DomainError as erro:
        if erro.status == 404:
            raise Http404 from erro
        frase = erro.detail
    if not sem_recarga:
        request.session["aviso_da_conferencia"] = frase
        lista = request.POST.get("lista")
        return redirect(
            reverse("interface:documentos-da-convocacao", args=[edital.id, marco_id, convocacao.id])
            + _consulta_do_formulario(request, lista)
            + "#situacao-da-convocacao"
        )
    contexto = _contexto_dos_documentos(request, ator, edital, marco_id, convocacao)
    corpo = render_to_string(
        "interface/_confirmacao_da_conferencia.html",
        {**contexto, "confirmacao": {}, "resultado_do_pedido": frase},
        request=request,
    ) + render_to_string(
        "interface/_situacao_dos_documentos.html", {**contexto, "oob": True}, request=request
    )
    return marcar_como_privada(HttpResponse(corpo))


@require_http_methods(["GET"])
def cartao_do_documento_da_convocacao(request, edital_id, marco_id, convocacao_id, item_id):
    """O cartão de um item, relido depois de uma abertura (157, FR-6503, FR-6511, R-005).

    Pela mesma porta da página, e sem registro de consulta: quem lê o cartão é a própria página, que
    já registrou a dela (FR-3604 da `115`).
    """
    ator, edital, convocacao, _ = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    contexto = _contexto_dos_documentos(request, ator, edital, marco_id, convocacao)
    lido = next((lido for lido in contexto["leitura"].pedidos if lido.item.id == item_id), None)
    if lido is None:
        raise Http404
    return marcar_como_privada(
        render(
            request,
            "interface/_documento_da_convocacao.html",
            {**contexto, "lido": lido, "recusa": None},
        )
    )


@require_http_methods(["POST"])
def convocar_view(request, edital_id, marco_id):
    """Pratica a convocação, comunica no mesmo ato, e volta à leitura (050, `FR-870`, `FR-871`) —
    **depois da conferência** (152, FR-5810).

    **Espécie e fundamento não vêm do formulário.** A espécie sai da posição da pessoa, e o
    fundamento do Edital e dos atos que sustentam a chamada; o que vem é o vencimento — digitado ou
    tirado de um Evento do Cronograma — e o complemento opcional. A espécie ainda chega no
    formulário de regularizar, como campo oculto, e o comando a confere contra a derivada.

    **A chamada individual e a para regularizar passam pela conferência do lote** (152, D-004):
    sem `etapa=confirmar` e o resumo do que foi conferido, o pedido responde a conferência e nada
    mais. Até a 152 elas eram praticadas e comunicadas no primeiro clique (achado 08 do estudo de
    11/11/2026). A correção (`120`) continua com a prévia assinada dela (FR-5823).
    """
    from processo_seletivo.convocacao.application.fluxo import (
        convocar_e_comunicar,
        forma_vigente,
    )
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMA_POR_PUBLICACAO

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # Normalizado também aqui, e não só na tela: o formulário antigo, ou forjado, chega ao comando
    # sem passar por ela — o mesmo cuidado da emissão da ordem (034, FR-499).
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    destino = _volta_do_ato(request, edital_id, marco_id, lista_id)
    # **A correção pela tela (120)** chega pela mesma porta, com a convocação que corrige e a
    # assinatura da prévia que mostrou (`FR-3843`, `FR-3857`). É o mesmo ato, com a mesma
    # autorização: o ramo existe só para o portador da recusa e para o resultado (`R-005`).
    corrige = (request.POST.get("corrige") or "").strip()
    correcao = (
        {
            "convocacao_id": _identidade_ou_404(corrige),
            "assinatura": request.POST.get("previa") or "",
        }
        if corrige
        else None
    )
    chave = request.POST.get("chave") or uuid4().hex
    if correcao is None:
        # Uma conferência só (FR-5821): a desta spec substitui a de texto da `125` nestes gestos.
        pagina = _conferir_a_chamada(request, ator, edital, marco_id, lista_id, chave)
        if pagina is not None:
            return pagina
    else:
        # **O texto que o candidato lerá, antes do ato** (125, FR-3993): com complemento digitado,
        # a conferência mostra o fundamento composto e só depois deixa praticar.
        conferencia = conferencia_do_texto.exigir(
            request,
            acao="correcao",
            compor=lambda: _texto_da_correcao(request, edital, marco_id, lista_id, corrige),
            destino=destino,
            atendimento=_atendimento_da_correcao(request, edital, corrige),
            quem=pessoa_da_conferencia.da_correcao(edital, correcao["convocacao_id"]),
        )
        if conferencia is not None:
            return conferencia
    try:
        publicacao = _publicacao_do_formulario(request)
        if correcao is not None:
            # Na chamada, a conferência já perguntou (215, FR-11960).
            _exigir_o_lugar(
                publicacao,
                forma_vigente(
                    effective_version(edital_id=edital.id), _perfil_do_marco(edital, marco_id)
                )
                == FORMA_POR_PUBLICACAO,
            )
        declarado = _serializavel(
            convocar_e_comunicar(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=_perfil_do_marco(edital, marco_id),
                marco_id=marco_id,
                lista_id=lista_id,
                inscricao_id=_identidade_ou_404(request.POST.get("inscricao")),
                especie=request.POST.get("especie") or "",
                vencimento=_instante_ou_none(request.POST.get("vencimento")),
                evento_id=(request.POST.get("evento") or "").strip(),
                complemento=request.POST.get("complemento") or "",
                motivo=(request.POST.get("motivo") or "").strip(),
                justifica_precedencia=bool(request.POST.get("justifica_precedencia")),
                **publicacao,
                idempotency_key=chave,
                correlation_id=f"interface-convocacao-{edital_id}",
                endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
                correcao=correcao,
                orientacao=orientacao_da_convocacao.do_formulario(request.POST),
            )
        )
        if correcao is not None:
            declarado = {**declarado, **_resultado_da_correcao(declarado)}
        request.session["resultado_da_convocacao"] = declarado
        request.session["acao_da_convocacao"] = "correcao" if correcao is not None else "convocacao"
    except DomainError as erro:
        if correcao is None and erro.code in _RECUSAS_DA_CONFERENCIA:
            return _conferir_a_chamada(
                request, ator, edital, marco_id, lista_id, chave, recusa=erro
            )
        if correcao is None:
            request.session["erro_da_convocacao"] = erro.detail
            request.session["codigo_do_erro"] = getattr(erro, "code", "")
        elif erro.status == 404:
            # A convocação nomeada fora do recorte ou da inscrição: referência fora do escopo do
            # ato, e a resposta é a de toda referência assim (`FR-3847`).
            raise Http404 from erro
        else:
            request.session["recusa_da_correcao"] = _recusa_da_correcao(request, corrige, erro)
    return redirect(destino)


def _atendimento_da_correcao(request, edital, corrige):
    """Os pares que a correção passa a dizer, ou vazio quando ela não muda como atender (214)."""
    from processo_seletivo.convocacao.application.fluxo import resolver_vencimento
    from processo_seletivo.convocacao.models import Convocacao

    nova = orientacao_da_convocacao.do_formulario(request.POST)
    corrigida = (
        Convocacao.objects.filter(edital=edital, id=_identidade_ou_404(corrige))
        .select_related("orientacao")
        .first()
    )
    if nova is None or corrigida is None or not da_orientacao.mudou(corrigida.orientacao, nova):
        return ()
    if not (nova.tipo or nova.tem_campo):
        return (("Orientação", "Nenhuma: a página volta a mostrar só o que o Edital diz."),)
    if not nova.tipo:
        return ()  # a recusa é a do comando, com o campo nomeado
    try:
        vencimento, _ = resolver_vencimento(
            versao=effective_version(edital_id=edital.id),
            vencimento=_instante_ou_none(request.POST.get("vencimento")),
            evento_id=(request.POST.get("evento") or "").strip(),
        )
    except DomainError:
        return ()  # a recusa do prazo é a do comando
    from processo_seletivo.convocacao.application import forma_de_atender as atendimento

    # Como a página a dirá, com o que vem do Edital (217, FR-12040).
    lida = atendimento.da_correcao(
        corrigida,
        effective_version(edital_id=edital.id),
        vencimento=vencimento,
        orientacao=nova,
    ).a_dizer
    if lida is None:
        return ()
    return (
        ("O que fazer", da_orientacao.titulo(lida)),
        *da_orientacao.linhas(lida, vencimento=vencimento, fuso=ZoneInfo(settings.TIME_ZONE)),
    )


def _texto_da_correcao(request, edital, marco_id, lista_id, corrige):
    """O fundamento que a correção gravará, como o candidato o lerá (125, FR-3993).

    Da mesma derivação do comando: a prévia da `120`, e o complemento depois, por
    `com_complemento`. Sem a convocação a corrigir, `None`: a recusa é a do comando, como sempre.
    A chamada individual não passa mais por aqui — tem a conferência da 152 (FR-5821).
    """
    from processo_seletivo.convocacao.application import fluxo
    from processo_seletivo.convocacao.application.grupos import do_recorte
    from processo_seletivo.convocacao.application.selectors import leitura_do_recorte
    from processo_seletivo.convocacao.domain import fundamento

    if not (request.POST.get("vencimento") or request.POST.get("evento")) and (
        "vencimento" in request.POST
    ):
        # A correção sem vencimento novo é recusada pelo comando, com o campo nomeado e o que foi
        # digitado de volta no cartão (120, `FR-3850`): conferir um texto antes dela seria um passo
        # que só leva à recusa.
        return None
    perfil_id = _perfil_do_marco(edital, marco_id)
    agora = timezone.now()
    leitura = leitura_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=agora
    )
    fundamentos = fluxo.fundamentos_por_especie(
        edital=edital,
        perfil_id=perfil_id,
        lista_id=lista_id,
        apuracao=leitura["apuracao"],
        at=agora,
    )
    versao = effective_version(edital_id=edital.id, at=agora)
    previa = fluxo.previa_das_correcoes(
        leitura,
        versao=versao,
        perfil_id=perfil_id,
        fundamentos=fundamentos,
        grupos=do_recorte(
            edital=edital,
            conteudo=versao.content if versao is not None else {},
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
        ),
    ).get(corrige)
    if previa is None:
        return None
    # A frase do grupo vem por último, como o comando a grava (204).
    texto = fundamento.com_o_grupo(
        fundamento.com_complemento(previa["derivado"], request.POST.get("complemento") or ""),
        previa["razaoDoGrupo"],
    )
    camadas = camadas_do_portal.da_convocacao(corrige, versao.content, texto)
    return camadas, 1, "Corrigir a convocação"


#: A confirmação da conferência (140, 152). Uma só: o lugar é a opção marcada, e não o botão (215).
ETAPA_DE_CONFIRMAR = "confirmar"

#: Ninguém disse onde a convocação por publicação será publicada (215, FR-11916).
LUGAR_NAO_INFORMADO = "lugar_nao_informado"

#: As recusas que se corrigem na própria conferência, e o campo de cada uma (auditoria de
#: 23/12/2026, D2). A conferência volta com o que foi preenchido; antes, a pessoa caía no começo da
#: tela da convocação e refazia tudo. As demais recusas são do recorte, que mudou, e voltam a ele.
_RECUSAS_DA_CONFERENCIA = {
    "veiculo_nao_declarado": "declaracao_do_veiculo",
    nomes_das_unidades.SIGNATARIO_OBRIGATORIO: "autoridade",
    nomes_das_unidades.AUTORIDADE_INDISPONIVEL: "autoridade",
    nomes_das_unidades.AUTORIDADE_FORA_DE_VIGENCIA: "autoridade",
    LUGAR_NAO_INFORMADO: "veiculo",
    # A página de antes de uma Retificação que declarou o lugar (217, FR-12039).
    "lugar_definido_no_edital": "veiculo",
}

#: As do prazo, que a conferência também edita (215, FR-11934, R-006).
_RECUSAS_DO_PRAZO = {
    "vencimento_com_duas_origens",
    "evento_do_vencimento_inexistente",
    "vencimento_anterior_ao_envio",
}


def _conferencia_com_o_prazo(request, compor):
    """A conferência com o prazo digitado, ou com o último conferido e a recusa do digitado (215).

    `compor(vencimento, evento_id)` devolve a conferência. O prazo se altera na própria página
    (FR-11934, R-006), e um prazo inválido é recusado ali, no campo, com o resto como estava. Sem um
    prazo já conferido — a página ainda não existe —, a recusa é a de sempre, com a volta.

    Devolve `(conferencia, prazo, recusa)`: `prazo` traz o digitado, que volta ao campo, e o
    conferido, que a página mostra e o formulário leva.
    """
    digitado = {
        "vencimento": (request.POST.get("vencimento") or "").strip(),
        "evento": (request.POST.get("evento") or "").strip(),
    }
    conferencia = compor(_instante_ou_none(digitado["vencimento"]), digitado["evento"])
    recusa = conferencia["recusa"]
    if (
        recusa is not None
        and recusa["codigo"] in _RECUSAS_DO_PRAZO
        and "vencimento_conferido" in request.POST
    ):
        conferido = {
            "vencimento": request.POST["vencimento_conferido"].strip(),
            "evento": (request.POST.get("evento_conferido") or "").strip(),
        }
        anterior = compor(_instante_ou_none(conferido["vencimento"]), conferido["evento"])
        if anterior["recusa"] is None:
            erro = DomainError(recusa["codigo"], recusa["detalhe"], 422, campo="vencimento")
            return anterior, {"digitado": digitado, "conferido": conferido}, erro
    return conferencia, {"digitado": digitado, "conferido": digitado}, None


def _confirma_o_que_viu(request, resumo):
    """A confirmação traz o resumo do que a página mostrou (FR-4809, FR-5816)."""
    return (
        request.POST.get("etapa") == ETAPA_DE_CONFIRMAR
        and request.POST.get("texto_conferido") == resumo
    )


def _conferir_a_chamada(request, ator, edital, marco_id, lista_id, chave, recusa=None):
    """As etapas da conferência da chamada individual (152, FR-5810 a FR-5821, R-008).

    As do lote dos titulares, com uma pessoa: a confirmação cuja chave já foi concluída vai ao
    comando, que repete o resultado (FR-5818); a que traz o resumo igual ao recomposto agora
    também vai (FR-5816). Todo o resto responde a conferência, sem gravar nada (FR-5815) — e também
    a `recusa` do comando que se corrige nela.

    Devolve a página, ou `None` quando é para praticar.
    """
    from processo_seletivo.convocacao.application import fluxo

    if (
        recusa is None
        and request.POST.get("etapa") == ETAPA_DE_CONFIRMAR
        and fluxo.gesto_ja_concluido(actor=ator, chave=chave, operation=fluxo.GESTO_CHAMADA)
    ):
        return None
    complemento = request.POST.get("complemento") or ""
    especie = (request.POST.get("especie") or "").strip()
    justifica = bool(request.POST.get("justifica_precedencia"))
    inscricao = _identidade_ou_404(request.POST.get("inscricao"))

    def compor(vencimento, evento_id):
        return fluxo.conferencia_da_chamada(
            edital=edital,
            perfil_id=_perfil_do_marco(edital, marco_id),
            marco_id=marco_id,
            lista_id=lista_id,
            inscricao_id=inscricao,
            especie=especie,
            vencimento=vencimento,
            evento_id=evento_id,
            complemento=complemento,
            justifica_precedencia=justifica,
            orientar=_orientar(request, edital, marco_id, evento_id),
            assina=_quem_assina_a_carta(request, edital),
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
        )

    conferencia, prazo, recusa_do_prazo = _conferencia_com_o_prazo(request, compor)
    recusa = recusa or recusa_do_prazo
    resumo, orientacao = "", conferencia.get("orientacao")
    if conferencia["recusa"] is None:
        recusa = recusa or orientacao["recusa"]
        resumo = conferencia_do_texto.resumo(
            _com_a_orientacao(_texto_conferido_da_chamada(conferencia), orientacao), 1
        )
        if recusa is None and _confirma_o_que_viu(request, resumo):
            recusa = _recusa_do_lugar(request, conferencia)
            if recusa is None:
                return None
    return _pagina_da_conferencia(
        request,
        edital,
        marco_id,
        lista_id,
        conferencia=conferencia,
        resumo=resumo,
        prazo=prazo,
        # A pessoa viaja sem edição (FR-5820): mudá-la é voltar à tela.
        campos={
            "lista": "" if lista_id is None else str(lista_id),
            "chave": chave,
            "inscricao": str(inscricao),
            # **A espécie conferida, e não a do formulário** (revisão do #502): a da fila chega
            # vazia, e o comando derivaria outra sem dizer. Levada aqui, a confirmação que chega
            # depois de uma apuração nova é recusada por `especie_divergente_da_posicao`.
            "especie": (conferencia.get("especie") or especie)
            if conferencia["recusa"] is None
            else especie,
            "justifica_precedencia": "1" if justifica else "",
        },
        complemento=complemento,
        recusa=recusa,
        chamada=True,
        orientacao=orientacao,
    )


def _orientar(request, edital, marco_id, evento_id):
    """Como a pessoa atende, para a conferência compor junto do prazo e da mensagem (214)."""

    def orientar(*, versao, inscricoes, vencimento, regulariza):
        return orientacao_da_convocacao.compor(
            request.POST,
            edital=edital,
            versao=versao,
            perfil_id=_perfil_do_marco(edital, marco_id),
            inscricoes=inscricoes,
            regulariza=regulariza,
            vencimento=vencimento,
            evento_id=evento_id,
            fuso=ZoneInfo(settings.TIME_ZONE),
        )

    return orientar


def _quem_assina_a_carta(request, edital):
    """A autoridade marcada, ou a única vigente, para a prévia do e-mail (231). Só para ler: quem
    confere a que assina é o comando."""
    from processo_seletivo.convocacao.application.avisar import assinatura_de

    hoje = timezone.now().astimezone(ZONA_INSTITUCIONAL).date()
    vigentes = unidades_selectors.autoridades_vigentes(edital.institution_scope, hoje)
    marcada = request.POST.get("autoridade") or ""
    escolhidas = [a for a in vigentes if str(a.pk) == marcada] or list(vigentes)
    if len(escolhidas) != 1:
        return None
    return assinatura_de(escolhidas[0].nome, escolhidas[0].cargo)


def _email_como_chega(conferencia, qual):
    """O e-mail na forma em que sai, numa página só dele (231, FR-13321). Não grava nada."""
    emails = [*conferencia["mensagens"], *conferencia["cartas"]]
    if not qual.isdigit() or int(qual) >= len(emails):
        raise Http404
    resposta = HttpResponse(emails[int(qual)]["html"])
    resposta[CABECALHO_DA_POLITICA] = POLITICA_DA_PREVIA_DO_EMAIL
    return marcar_como_privada(resposta)


def _com_a_orientacao(texto, orientacao):
    """O texto que o resumo assina, com a orientação quando há uma (214, FR-11877)."""
    return f"{texto}\n{orientacao['assinado']}" if orientacao["assinado"] else texto


def _recusa_do_lugar(request, conferencia):
    """A recusa de quem confirma sem dizer onde publicar, ou `None` (215, FR-11916)."""
    try:
        _exigir_o_lugar(_publicacao_do_formulario(request), conferencia["publicacao"])
    except DomainError as recusa:
        return recusa
    return None


def _texto_conferido_da_chamada(conferencia):
    """O que o resumo da chamada assina (FR-5816): pessoa, espécie, fundamento, mensagem e prazo.

    E quem ela passa à frente e o Resultado que a regularização sucede: os dois são mostrados na
    conferência, e um deles mudado depois dela é outra coisa a confirmar (revisão do #502).
    """
    resultado = conferencia.get("resultado") or {}
    partes = [
        str(conferencia["pessoa"]["id"]),
        conferencia["especie"],
        conferencia["fundamento"],
        conferencia["prazo"]["frase"],
        ",".join(str(pessoa["id"]) for pessoa in conferencia["passa_a_frente_de"]),
        f"{resultado.get('em') or ''}|{resultado.get('motivo') or ''}",
        # A desistência anterior, que a conferência mostra (208, FR-11207).
        *(aviso["frase"] for aviso in conferencia["desistencias_anteriores"]),
        # A versão do Edital (215, FR-11916, R-005): retificado no meio, o lugar volta a ser
        # perguntado.
        str(conferencia["versao"].id),
    ]
    for mensagem in conferencia["mensagens"]:
        partes += [mensagem["assunto"], mensagem["corpo"]]
    return "\n".join(partes)


#: As recusas em que o cartão mudou no intervalo: o motivo não volta ao formulário (`R-008`).
_CARTAO_MUDOU = {"convocacao_corrigida_sucedida", "convocacao_corrigida_com_desfecho"}


def _recusa_da_correcao(request, corrige, erro):
    """O que volta ao cartão depois de uma recusa, com o que foi digitado (120, `FR-3850`).

    **A sessão é o portador**, como do resultado e do erro de hoje: a tela seguinte a consome. O
    motivo fica na sessão do próprio operador por um redirecionamento, e sai dela ao ser exibido.
    """
    return {
        "convocacao": corrige,
        "inscricao": (request.POST.get("inscricao") or "").strip(),
        "codigo": erro.code,
        "detalhe": erro.detail,
        "campo": erro.campo,
        "campos": {
            chave: request.POST.get(chave) or ""
            for chave in (
                "motivo",
                "vencimento",
                "evento",
                "complemento",
                "autoridade",
                "veiculo",
                "declaracao_do_veiculo",
                *orientacao_da_convocacao.CAMPOS,
            )
        },
        "cartaoMudou": erro.code in _CARTAO_MUDOU,
    }


def _resultado_da_correcao(declarado):
    """Os dois vencimentos e o efeito, lidos das convocações, e não do formulário (`FR-3849`)."""
    from processo_seletivo.convocacao.application.fluxo import efeito_do_vencimento
    from processo_seletivo.convocacao.models import Convocacao
    from processo_seletivo.inscricoes.models import Inscricao

    def por_extenso(instante):
        return timezone.localtime(instante).strftime("%d/%m/%Y %H:%M") if instante else ""

    sucessora = (
        Convocacao.objects.select_related("convocacao_anterior")
        .filter(id=declarado["convocacao"]["id"])
        .first()
    )
    if sucessora is None or sucessora.convocacao_anterior is None:
        return {}
    anterior = sucessora.convocacao_anterior
    inscricao = Inscricao.objects.filter(id=sucessora.inscricao_id).only("protocolo").first()
    return {
        "protocolo": getattr(inscricao, "protocolo", "") or str(sucessora.inscricao_id),
        "vencimentoAnterior": por_extenso(anterior.vencimento),
        "vencimentoNovo": por_extenso(sucessora.vencimento),
        "efeito": efeito_do_vencimento(anterior.vencimento, sucessora.vencimento),
    }


def _previas_da_convocacao(fluxo, recorte, leitura):
    """As prévias dos gestos da `050` e o que a chamada individual mostra antes do ato."""
    from processo_seletivo.convocacao.application.avisar import previsao
    from processo_seletivo.convocacao.domain import vocabulario_do_canal

    titulares = fluxo.previa_dos_titulares(**recorte)
    pendentes = fluxo.previa_das_pendentes(**recorte)
    if pendentes["porPublicacao"]:
        # Aqui, e não na prévia: o andamento a lê em cada recorte, e não precisa disto (214).
        pendentes["avisos"] = previsao(linha["inscricao"]["id"] for linha in pendentes["linhas"])
    return {
        "titulares": titulares,
        # As frases do canal que o Perfil declara hoje, para os gestos que vão convocar (125,
        # FR-4000): o que sai no ato, e a partir de quando o prazo corre.
        "canal_declarado": vocabulario_do_canal.canal(titulares["forma"]),
        "vencidos": fluxo.previa_dos_vencidos(**recorte),
        "pendentes": pendentes,
        # O fundamento de cada espécie (`FR-870`): a espécie depende de quem for escolhido.
        "fundamentos": fluxo.fundamentos_por_especie(
            edital=recorte["edital"],
            perfil_id=recorte["perfil_id"],
            lista_id=recorte["lista_id"],
            apuracao=leitura["apuracao"],
            at=recorte["at"],
        ),
        **_fila_com_especie(leitura),
    }


def _correcoes_por_linha(fluxo, recorte, leitura, recusa):
    """A prévia da correção em cada cartão em aberto, e a recusa no cartão dela (120).

    **Da mesma leitura, sem consulta por cartão** (`FR-3855`): a versão e os fundamentos são lidos
    uma vez por página. A recusa volta ao cartão **da mesma inscrição** — a chamada é a mesma, ainda
    que a convocação vigente agora seja outra (`FR-3850`); sem cartão, ela cai no topo da tela.
    """
    versao = effective_version(edital_id=recorte["edital"].id, at=recorte["at"])
    fundamentos = fluxo.fundamentos_por_especie(
        edital=recorte["edital"],
        perfil_id=recorte["perfil_id"],
        lista_id=recorte["lista_id"],
        apuracao=leitura["apuracao"],
        at=recorte["at"],
    )
    from processo_seletivo.convocacao.application.grupos import do_recorte
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
    from processo_seletivo.requerimentos.domain import nomes as requerimento_nomes
    from processo_seletivo.requerimentos.domain.disponibilidade import momento_declarado

    grupos = do_recorte(
        edital=recorte["edital"],
        conteudo=versao.content if versao is not None else {},
        perfil_id=recorte["perfil_id"],
        marco_id=recorte["marco_id"],
        lista_id=recorte["lista_id"],
    )
    previas = fluxo.previa_das_correcoes(
        leitura,
        versao=versao,
        perfil_id=recorte["perfil_id"],
        fundamentos=fundamentos,
        grupos=grupos,
    )
    # Onde a correção será publicada, uma leitura para todos os cartões (215, FR-11960): a resposta
    # é do Edital, e só o cartão recusado mostra as marcas que a pessoa enviou.
    lugar = (
        _lugar_da_publicacao(recorte["edital"], versao)
        if previas and leitura["canal"].publicacao
        else None
    )
    sem_cartao = recusa
    requerimento_na_convocacao = (
        momento_declarado(versao.content if versao is not None else {})
        == requerimento_nomes.NA_CONVOCACAO
    )
    for linha in leitura["linhas"]:
        linha["correcao"] = previas.get(str(linha["convocacao"].id))
        linha["lugar"] = lugar
        linha["recusaDaCorrecao"] = None
        documentos = linha.get("documentos")
        linha["orientacaoDaCorrecao"] = orientacao_da_convocacao.da_correcao(
            linha["convocacao"],
            recusa
            if recusa and str(linha["convocacao"].inscricao_id) == recusa.get("inscricao")
            else None,
            pede=requerimento_na_convocacao or bool(documentos and documentos.pedidos),
            atendimento=getattr(linha.get("resposta"), "atendimento", None),
        )
        if recusa and str(linha["convocacao"].inscricao_id) == recusa.get("inscricao"):
            linha["recusaDaCorrecao"] = recusa
            sem_cartao = None
            # Com a prévia superada, o Edital pode ter sido retificado com o cartão aberto, e o
            # lugar de antes não volta marcado (215, FR-11916): vale a leitura de agora, como na
            # conferência.
            if (
                lugar is not None
                and recusa["campos"].get("veiculo")
                and recusa["codigo"] != nomes_da_convocacao.PREVIA_DA_CORRECAO_SUPERADA
            ):
                linha["lugar"] = {
                    **lugar,
                    "marcado": recusa["campos"]["veiculo"],
                    "item": recusa["campos"]["declaracao_do_veiculo"],
                    "reaproveitado": False,
                }
    from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL

    return {
        # A chamada individual mostra o fundamento por espécie, antes de se escolher a pessoa: a
        # frase do grupo é dela, e a tela diz que ela virá (204).
        "convoca_por_grupo": grupos.tem_grupo,
        "impedimento_da_correcao": fluxo.impedimento_da_correcao(leitura),
        "recusa_da_correcao_sem_cartao": sem_cartao,
        # **Com o Processo encerrado ou cancelado, a ação não aparece** (`FR-3838`): o comando a
        # recusaria como recusa toda escrita no Processo em estado final.
        "correcao_fechada": recorte["edital"].processo.status in PROCESSO_FINAL,
    }


def _fila_com_especie(leitura):
    """A fila com a espécie de cada pessoa, e quais espécies ela tem (050, `UX-101`).

    **As espécies presentes decidem quais fundamentos a chamada individual mostra**: depois do gesto
    dos titulares, a fila costuma ter só suplentes, e o fundamento da vaga inicial ao lado era um
    parágrafo inteiro sobre uma chamada que ninguém ali pode receber.
    """
    from processo_seletivo.convocacao.domain.especie import derivada

    fila = [
        {
            **pessoa,
            "especie": derivada(
                pessoa["id"],
                ocupando=leitura["ocupando"],
                alcancados=leitura["alcancados"],
                regularizaveis=(),
            ),
        }
        for pessoa in leitura["fila"]
    ]
    # Quem outra lista do curso já chamou fica na fila, e fora do seletor (223, UX-3801).
    chamaveis = [pessoa for pessoa in fila if not pessoa["noutra_lista"]]
    return {
        "fila_rotulada": fila,
        "fila_chamavel": chamaveis,
        "especies_na_fila": {pessoa["especie"] for pessoa in chamaveis},
        "regularizaveis_chamaveis": [
            pessoa for pessoa in leitura["regularizaveis"] if not pessoa["noutra_lista"]
        ],
    }


def _serializavel(valor):
    """O declarado de um gesto, pronto para a sessão: instantes e identidades viram texto."""
    return json.loads(json.dumps(valor, cls=DjangoJSONEncoder))


def _gesto_da_convocacao(request, edital_id, marco_id, *, acao, praticar, ao_recusar=None):
    """O esqueleto comum dos três gestos da `050`: autorizar, praticar, e voltar ao recorte.

    **`alcance_mudou` volta à tela, e a tela recalcula a prévia** (`UX-104`): quem confirmou vê o
    alcance de agora ao lado da recusa, e não um formulário vazio.

    `ao_recusar(erro)` é de quem tem página própria para a recusa: devolve-a, ou `None` quando a
    recusa é a do recorte, como sempre.
    """
    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    destino = _volta_para_convocacao(edital_id, marco_id, lista_id)
    comum = {
        "actor": ator,
        "processo_id": edital.processo_id,
        "edital_id": edital.id,
        "perfil_id": _perfil_do_marco(edital, marco_id),
        "marco_id": marco_id,
        "lista_id": lista_id,
        "alcance_confirmado": request.POST.get("alcance") or "",
        "idempotency_key": request.POST.get("chave") or uuid4().hex,
    }
    try:
        request.session["resultado_da_convocacao"] = _serializavel(praticar(**comum))
        request.session["acao_da_convocacao"] = acao
    except DomainError as erro:
        pagina = ao_recusar(erro) if ao_recusar is not None else None
        if pagina is not None:
            return pagina
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


@require_http_methods(["POST"])
def convocar_titulares_view(request, edital_id, marco_id):
    """Convoca num ato só os titulares que a prévia declarou (050, `FR-860`) — **depois da
    conferência** (140, FR-4800).

    **O mesmo endereço, duas etapas.** Sem `etapa=confirmar` e o resumo do texto conferido, o pedido
    responde a conferência, e nada mais: nenhuma convocação, nenhuma mensagem, nenhuma trilha,
    nenhuma reserva da chave, nada na sessão (FR-4807, D-002). No C10 da `134`, "Convocar as 3"
    praticou e enviou três mensagens num clique, e a ajuda ao lado prometia uma conferência que só
    existia com complemento digitado.

    **A confirmação repetida vai direto ao comando** (D-005): depois do primeiro clique o recorte já
    está convocado, e recompor a conferência recusaria o duplo clique como "alcance mudou", sobre um
    ato que aconteceu. Com a chave concluída, o comando devolve o desfecho de antes.
    """
    from processo_seletivo.convocacao.application import fluxo

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    # A chave vem da tela da convocação, que a emite no GET; um formulário sem ela ganha uma aqui,
    # e a conferência a devolve — gerá-la a cada POST faria o duplo clique praticar duas vezes.
    chave = request.POST.get("chave") or uuid4().hex
    complemento = request.POST.get("complemento") or ""

    def praticar(**comum):
        return fluxo.convocar_titulares(
            **comum,
            vencimento=_instante_ou_none(request.POST.get("vencimento")),
            evento_id=(request.POST.get("evento") or "").strip(),
            complemento=complemento,
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            orientacao=orientacao_da_convocacao.do_formulario(request.POST),
            **_publicacao_do_formulario(request),
        )

    def gesto():
        return _gesto_da_convocacao(
            request,
            edital_id,
            marco_id,
            acao="titulares",
            praticar=praticar,
            ao_recusar=lambda erro: (
                conferir(recusa=erro) if erro.code in _RECUSAS_DA_CONFERENCIA else None
            ),
        )

    def compor(vencimento, evento_id):
        return fluxo.conferencia_dos_titulares(
            actor=ator,
            edital=edital,
            perfil_id=_perfil_do_marco(edital, marco_id),
            marco_id=marco_id,
            lista_id=lista_id,
            alcance_confirmado=request.POST.get("alcance") or "",
            vencimento=vencimento,
            evento_id=evento_id,
            complemento=complemento,
            agora=timezone.now(),
            orientar=_orientar(request, edital, marco_id, evento_id),
            assina=_quem_assina_a_carta(request, edital),
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
        )

    def conferir(recusa=None):
        """A conferência de agora, ou o gesto, quando o que se confirma é o que se viu.

        Com a `recusa` do comando que se corrige nela, sempre a conferência, com o preenchido.
        """
        conferencia, prazo, recusa_do_prazo = _conferencia_com_o_prazo(request, compor)
        recusa = recusa or recusa_do_prazo
        resumo, orientacao = "", conferencia.get("orientacao")
        if conferencia["recusa"] is None:
            recusa = recusa or orientacao["recusa"]
            resumo = conferencia_do_texto.resumo(
                _com_a_orientacao(_texto_conferido_dos_titulares(conferencia), orientacao),
                len(conferencia["pessoas"]),
            )
            if recusa is None and _confirma_o_que_viu(request, resumo):
                recusa = _recusa_do_lugar(request, conferencia)
                if recusa is None:
                    return gesto()
        return _pagina_da_conferencia(
            request,
            edital,
            marco_id,
            lista_id,
            conferencia=conferencia,
            resumo=resumo,
            prazo=prazo,
            campos={
                "lista": "" if lista_id is None else str(lista_id),
                "chave": chave,
                "alcance": request.POST.get("alcance") or "",
            },
            complemento=complemento,
            recusa=recusa,
            orientacao=orientacao,
        )

    if request.POST.get("etapa") == ETAPA_DE_CONFIRMAR and fluxo.gesto_ja_concluido(
        actor=ator, chave=chave
    ):
        return gesto()
    return conferir()


def _texto_conferido_dos_titulares(conferencia):
    """O que o resumo assina, além do número de pessoas (140, D-006).

    O alcance assinado pela tela já cobre quem, a apuração, a versão e a forma; o que muda sem mudar
    o alcance — o complemento, a unidade que assina a mensagem, a contagem de dias — é texto, e a
    pessoa confirma o texto que viu.
    """
    partes = [conferencia["fundamento"], conferencia["prazo"]["frase"]]
    for mensagem in conferencia["mensagens"]:
        partes += [mensagem["assunto"], mensagem["corpo"], ",".join(mensagem["inscricoes"])]
    return "\n".join(partes)


def _pagina_da_conferencia(
    request,
    edital,
    marco_id,
    lista_id,
    *,
    conferencia,
    resumo,
    prazo,
    campos,
    complemento,
    recusa=None,
    chamada=False,
    orientacao=None,
):
    """A conferência do lote dos titulares (140) ou, com `chamada`, a de uma pessoa (152, R-008).

    **Uma página para os dois** (D-004): duas divergiriam no primeiro polimento, como divergiram a
    ordem e o lote até o #467.

    `recusa` é a que se corrige aqui (`_RECUSAS_DA_CONFERENCIA` e as do prazo): a página volta com o
    status dela, a frase no alto e a marca no campo.
    """
    from processo_seletivo.convocacao.application.fluxo import rotulos

    if "ver_o_email" in request.POST and conferencia["recusa"] is None:
        return _email_como_chega(conferencia, request.POST["ver_o_email"])
    versao = conferencia.get("versao") or effective_version(edital_id=edital.id)
    rotulo_do_edital, rotulo_do_recorte = rotulos(
        edital, versao, perfil_id=_perfil_do_marco(edital, marco_id), lista_id=lista_id
    )
    # As marcas enviadas só valem se a página que as mostrou leu a mesma versão do Edital
    # (215, FR-11916, R-005): retificado no meio, a pergunta volta sem marca.
    da_mesma_versao = request.POST.get("versao") == str(versao.id)
    enviado = _publicacao_do_formulario(request) if da_mesma_versao else {}
    lugar = (
        _lugar_da_publicacao(
            edital,
            versao,
            marcado=enviado.get("veiculo", ""),
            item=enviado.get("declaracao_do_veiculo", ""),
        )
        if conferencia.get("publicacao")
        else None
    )
    quantas = 1 if chamada else len(conferencia.get("pessoas") or ())
    # O botão nomeia a pessoa (UX-530 da 152) ou diz quantas são.
    quem = (
        (conferencia.get("pessoa") or {}).get("nome", "")
        if chamada
        else f"{quantas} {'pessoa' if quantas == 1 else 'pessoas'}"
    )
    confirmou = request.POST.get("etapa") == ETAPA_DE_CONFIRMAR
    avisos_do_resultado = resultado_preliminar.das_listas(
        edital, _marco_publicado(edital, marco_id)[1], [(lista_id, "")]
    )
    return marcar_como_privada(
        render(
            request,
            "interface/convocacao_conferir.html",
            {
                "avisos_do_resultado": avisos_do_resultado,
                "recomenda_aguardar": any(aviso.aguardar for aviso, _ in avisos_do_resultado),
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "destino": _volta_para_convocacao(edital.id, marco_id, lista_id),
                "rotulo_do_edital": rotulo_do_edital,
                "rotulo_do_recorte": rotulo_do_recorte,
                "conferencia": conferencia,
                "resumo": resumo,
                "versao": versao,
                "prazo": prazo,
                "campos": campos,
                "orientacao": orientacao,
                "complemento": complemento,
                "texto_mudou": (
                    conferencia_do_texto.TEXTO_MUDOU if confirmou and recusa is None else ""
                ),
                "recusa_do_campo": (
                    {
                        "campo": (
                            recusa.campo
                            if recusa.code in da_orientacao.RECUSAS
                            else _RECUSAS_DA_CONFERENCIA.get(recusa.code, "vencimento")
                        ),
                        "detalhe": recusa.detail,
                    }
                    if recusa is not None
                    else None
                ),
                "lugar": lugar,
                "escolha_da_autoridade": _escolha_da_autoridade(edital),
                "autoridade_escolhida": request.POST.get("autoridade") or "",
                "quem": quem,
                "quantas": quantas,
                "chamada": chamada,
                "avisos_ligados": settings.AVISOS_AOS_CANDIDATOS,
                "acao": "interface:convocar" if chamada else "interface:convocar-titulares",
            },
            status=recusa.status if recusa is not None else 200,
        )
    )


@require_http_methods(["GET", "POST"])
def nao_atendimento_dos_vencidos_view(request, edital_id, marco_id):
    """A conferência do registro em lote, e o registro (050, `FR-877`; 211, FR-11518; 216, R-008).

    **Ler não grava nada, nem na sessão.** A página é a resposta do pedido: até a `216` ela era
    recomposta no alto da tela da convocação, longe da lista, e deixava na sessão o nome de todas as
    pessoas do lote. Grava só o envio com `etapa=confirmar`, com o alcance e o texto que a página
    mostrou; e o comando reconfere o alcance sob a trava (FR-11514).

    **A chave concluída vai primeiro** (FR-12147): depois do registro o grupo está vazio, e recompor
    a conferência recusaria o duplo clique sobre um ato que aconteceu.
    """
    from processo_seletivo.convocacao.application import fluxo

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    dados = request.POST if request.method == "POST" else request.GET
    lista_id = _recorte_pedido(edital, marco_id, dados.get("lista"))
    chave = request.POST.get("chave") or uuid4().hex
    complemento = (request.POST.get("complemento") or "").strip()
    confirmar = request.POST.get("etapa") == "confirmar"

    def registrar():
        request.session["resultado_da_convocacao"] = _serializavel(
            fluxo.registrar_nao_atendimento_dos_vencidos(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                perfil_id=_perfil_do_marco(edital, marco_id),
                marco_id=marco_id,
                lista_id=lista_id,
                alcance_confirmado=request.POST.get("alcance") or "",
                idempotency_key=chave,
                complemento=complemento,
                avisar=request.POST.get("avisar") == "1",
                endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            )
        )
        request.session["acao_da_convocacao"] = "vencidos"
        return redirect(_grupo_do_quadro(edital.id, marco_id, lista_id, "decidida"))

    if confirmar and fluxo.gesto_ja_concluido(
        actor=ator, chave=chave, operation=fluxo.GESTO_VENCIDOS
    ):
        return registrar()
    try:
        ensure_processo_accepts_changes(edital.processo)
    except DomainError as erro:
        return _pagina_do_lote(request, edital, marco_id, lista_id, None, recusa=erro)
    lote = _conferencia_do_lote(edital, marco_id, lista_id, complemento)
    if not lote["pessoas"]:
        request.session["erro_da_convocacao"] = (
            "Não há convocação vencida sem nenhum envio neste recorte."
        )
        return redirect(_grupo_do_quadro(edital.id, marco_id, lista_id, ""))
    recusa, texto_mudou = None, False
    if confirmar:
        texto_mudou = request.POST.get("texto_conferido") != lote["resumo"]
        # O alcance que mudou quem recusa é o comando, com a razão; o texto, a página.
        if not texto_mudou or request.POST.get("alcance") != lote["alcance"]:
            try:
                return registrar()
            except DomainError as erro:
                recusa, texto_mudou = erro, False
                lote = _conferencia_do_lote(edital, marco_id, lista_id, complemento)
    return _pagina_do_lote(
        request,
        edital,
        marco_id,
        lista_id,
        lote,
        recusa=recusa,
        texto_mudou=texto_mudou,
        chave=chave,
        complemento=complemento,
    )


def _grupo_do_quadro(edital_id, marco_id, lista_id, grupo):
    return quadro_da_convocacao.endereco(
        reverse("interface:convocacao", args=[edital_id, marco_id]),
        lista_id,
        quadro_da_convocacao.Consulta(grupo=grupo),
    )


def _conferencia_do_lote(edital, marco_id, lista_id, complemento):
    """O que a página do lote mostra, do alcance de agora (216, FR-12141 a FR-12146).

    **O que é igual para todas sobe ao resumo; o que difere fica na linha** (FR-12143): vencimento,
    comunicação e itens pedidos, cada um pela própria conta.
    """
    from processo_seletivo.convocacao.application import fluxo
    from processo_seletivo.convocacao.domain import fundamento

    previa = fluxo.previa_dos_vencidos(
        edital=edital,
        perfil_id=_perfil_do_marco(edital, marco_id),
        marco_id=marco_id,
        lista_id=lista_id,
    )
    pessoas = previa["linhas"]
    comuns = quadro_da_convocacao.pedidos_em_comum(pessoas)
    vencimentos = sorted({linha["convocacao"].vencimento for linha in pessoas})
    camadas = camadas_do_portal.do_nao_atendimento_em_lote(
        vencimentos[0] if len(vencimentos) == 1 else None,
        fundamento.com_complemento(previa["fundamento"], complemento),
    )
    fora = previa["fora"]
    # Por que cada vencida não entra (211, FR-11511): "83 se decidem uma a uma" não distinguia quem
    # enviou de quem o sistema não tem como saber.
    casos = "; ".join(
        f"{fora[razao]} {uma if fora[razao] == 1 else varias}"
        for razao, uma, varias in (
            ("enviou", "enviou algo", "enviaram algo"),
            ("naComissao", "está à espera da comissão", "estão à espera da comissão"),
            ("atendida", "já atendeu ao que foi pedido", "já atenderam ao que foi pedido"),
            ("semExigencia", "nada tinha a enviar pelo GPS", "nada tinham a enviar pelo GPS"),
            # O que a comissão disse ao convocar (214, FR-11879, FR-11882).
            (
                "outroMeio",
                "foi mandada atender por outro meio",
                "foram mandadas atender por outro meio",
            ),
            ("nadaAFazer", "não tinha nada a fazer", "não tinham nada a fazer"),
            ("listaIncompleta", "tem a lista incompleta", "têm a lista incompleta"),
            ("reaberta", "foi reaberta pela comissão", "foram reabertas pela comissão"),
        )
        if fora.get(razao)
    )
    frases = [
        (len(previa["individuais"]), "se decide uma a uma", "se decidem uma a uma", "individual"),
        (
            fora.get("renunciaAguardando", 0),
            "tem renúncia a registrar",
            "têm renúncia a registrar",
            "individual",
        ),
        (fora["emCurso"], "está com o prazo em curso", "estão com o prazo em curso", "em_curso"),
        (fora["semVencimento"], "não tem vencimento", "não têm vencimento", "em_curso"),
        (
            fora["naoIniciado"],
            "está com o prazo não iniciado",
            "estão com o prazo não iniciado",
            "nao_iniciado",
        ),
    ]
    return {
        "pessoas": pessoas,
        "alcance": previa["assinatura"],
        "camadas": camadas,
        "aviso": pessoa_da_conferencia.aviso_do_resultado(
            linha["convocacao"].inscricao_id for linha in pessoas
        ),
        "resumo": conferencia_do_texto.resumo("\n".join(dito for _, dito in camadas), len(pessoas)),
        "varia_o_vencimento": len(vencimentos) > 1,
        "primeiro_vencimento": vencimentos[0] if vencimentos else None,
        "ultimo_vencimento": vencimentos[-1] if vencimentos else None,
        # Ao minuto, que é o que a tela diz: a chamada em lote envia uma mensagem por vez.
        "varia_o_envio": len({x["enviadaEm"].strftime("%Y%m%d%H%M") for x in pessoas}) > 1,
        "enviada_em": pessoas[0]["enviadaEm"] if pessoas else None,
        **comuns,
        "comecados": sum(1 for linha in pessoas if linha["entrega"]["comecado"]),
        "de_fora": sum(quantas for quantas, *_ in frases),
        "razoes_de_fora": [
            {
                "texto": f"{quantas} {uma if quantas == 1 else varias}",
                "casos": casos if uma == "se decide uma a uma" else "",
                "url": _grupo_do_quadro(edital.id, marco_id, lista_id, grupo) + "#chamadas",
            }
            for quantas, uma, varias, grupo in frases
            if quantas
        ],
    }


def _pagina_do_lote(
    request,
    edital,
    marco_id,
    lista_id,
    lote,
    *,
    recusa=None,
    texto_mudou=False,
    chave="",
    complemento="",
):
    cancelar = _grupo_do_quadro(edital.id, marco_id, lista_id, "sem_envio")
    for linha in (lote or {}).get("pessoas", ()):
        linha["url_da_pessoa"] = _url_da_pessoa(
            edital.id,
            marco_id,
            linha["convocacao"].id,
            lista_id,
            quadro_da_convocacao.Consulta(grupo="sem_envio"),
        )
    return marcar_como_privada(
        render(
            request,
            "interface/nao_atendimento_conferir.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "lista_id": lista_id,
                "contexto_do_recorte": conducao_da_convocacao.contexto_do_recorte(
                    edital, marco_id, lista_id
                ),
                "aqui": reverse(
                    "interface:nao-atendimento-dos-vencidos", args=[edital.id, marco_id]
                ),
                "cancelar": cancelar,
                **(lote or {"pessoas": []}),
                "recusa": recusa.detail if recusa is not None else "",
                "texto_mudou": texto_mudou,
                "chave": chave,
                "complemento": complemento,
                "avisar": request.POST.get("avisar") == "1",
            },
            status=recusa.status if recusa is not None else 422 if texto_mudou else 200,
        )
    )


def _resposta_da_convocacao(resultado, acao, *, leitura, aviso_da_chamada):
    """O que a tela diz depois de convocar, lido das convocações do gesto (215, FR-11940, R-010).

    A sessão levou só os identificadores: o nome e o prazo saem da leitura que a tela já fez.
    `aviso_da_chamada(comunicacao_id)` dá o endereço do aviso manual.
    """
    if not resultado or acao not in ("convocacao", "titulares"):
        return None
    ids = {
        str(c["id"])
        for c in (resultado.get("convocadas") or [resultado.get("convocacao") or {}])
        if c.get("id")
    }
    linhas = [linha for linha in leitura["linhas"] if str(linha["convocacao"].id) in ids]
    if not linhas:
        return None
    primeira = linhas[0]
    comunicacoes = [
        c for c in primeira["convocacao"].comunicacoes.all() if c.enviado_em is not None
    ]
    return {
        "quantas": len(ids),
        "nome": primeira["inscricao"]["nome"],
        "convocacao": primeira["convocacao"].id,
        "vencimento": primeira["convocacao"].vencimento,
        "publicada_em": primeira["enviadaEm"],
        "aviso": (
            aviso_da_chamada(comunicacoes[-1].id)
            if comunicacoes and settings.AVISOS_AOS_CANDIDATOS
            else ""
        ),
    }


def _publicadas_no_gps(leitura):
    """As chamadas do recorte que saíram numa publicação do GPS: qual, e se foi ela que convocou.

    `oficial` é o efeito *convoca*: aquela publicação é o ato, e não a relação informativa de uma
    convocação já comunicada por outro caminho.
    """
    from processo_seletivo.convocacao.models import ConvocacaoPublicada

    ids = [linha["convocacao"].id for linha in leitura["linhas"]]
    if not ids:
        return {}
    return {
        vinculo.convocacao_id: {
            "id": vinculo.publicacao_id,
            "numero": vinculo.publicacao.numero,
            "oficial": vinculo.efeito == ConvocacaoPublicada.Efeito.CONVOCA,
        }
        for vinculo in ConvocacaoPublicada.objects.filter(convocacao_id__in=ids).select_related(
            "publicacao"
        )
    }


@require_http_methods(["GET", "POST"])
def publicacao_de_convocados(request, edital_id):
    """A publicação das convocações do Edital no GPS: a prévia e o ato (149, FR-5727 a FR-5732).

    **Abrir, escolher recortes e ver a prévia não grava nada** (FR-5708, SC-1864): a prévia é a
    resposta do GET, e o ato é só o POST, com a assinatura do que a prévia mostrou. É o desenho da
    conferência dos titulares (`140`): o que se confirma é o que se viu.

    **A porta é a da condução** (FR-5732): presidência e auditoria leem as publicações e a prévia;
    publicar exige a base de gestão da comissão, e o comando volta a conferi-la sob a trava.
    """
    from processo_seletivo.convocacao.application import publicacoes
    from processo_seletivo.convocacao.application.avisar import previsao
    from processo_seletivo.convocacao.application.lugar import do_edital as lugar_do_edital_da
    from processo_seletivo.convocacao.application.lugar import lugar_vigente
    from processo_seletivo.convocacao.application.publicar import (
        previa_da_publicacao,
        publicar_convocados,
    )
    from processo_seletivo.convocacao.domain import publicacao as dominio_da_publicacao

    ator, edital, pode_emitir = _edital_para_classificar(
        request, edital_id, somente_gestao=request.method == "POST"
    )
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:publicacao-de-convocados", args=[edital.id])
    erro, declaracao, autoridade = None, "", ""
    if request.method == "POST":
        recortes = request.POST.getlist("recorte")
        declaracao = request.POST.get("declaracao_do_veiculo") or ""
        autoridade = request.POST.get("autoridade") or ""
        try:
            declarado = publicar_convocados(
                actor=ator,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                recortes=recortes,
                alcance_confirmado=request.POST.get("alcance") or "",
                autoridade=autoridade or None,
                declaracao_do_veiculo=declaracao,
                idempotency_key=request.POST.get("chave") or "",
                correlation_id=request.correlation_id,
                endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            )
        except DomainError as recusa:
            # **A recusa volta à mesma prévia, com o que foi digitado** (FR-5708): a declaração e a
            # autoridade não se perdem, e a prévia é a de agora — a que a pessoa vai conferir de
            # novo antes de tentar outra vez.
            erro = recusa.detail
        else:
            request.session["publicacao_de_convocados_feita"] = declarado
            return redirect(destino)
        escolhidos = set(recortes)
    else:
        escolhidos = (
            set(request.GET.getlist("recorte")) if request.GET.get("escolha") == "1" else None
        )
    previa = previa_da_publicacao(edital=edital, recortes=escolhidos, at=timezone.now())
    if request.method == "GET" and previa["convoca"]:
        # O item da última convocação deste Edital, editável (215, FR-11961).
        vigente = lugar_vigente(edital=edital, versao=effective_version(edital_id=edital.id))
        declaracao = vigente.item if vigente is not None else ""
    lugar_do_edital = lugar_do_edital_da(effective_version(edital_id=edital.id))
    feitas = publicacoes.publicacoes_da_selecao(edital.id)
    # Os grupos como a página pública os dirá: a mesma frase de efeito e o prazo como instante.
    # Uma cópia, e não os grupos da prévia, que são o que a confirmação congela.
    grupos_da_previa = [
        {
            **grupo,
            "nota": dominio_da_publicacao.nota_do_grupo(grupo),
            "como_atender": dominio_da_publicacao.como_atender(grupo),
            "prazo": dominio_da_publicacao.instante(grupo["vencimento"]),
            "pessoas": [
                {**pessoa, "prazo": dominio_da_publicacao.instante(pessoa["vencimento"])}
                for pessoa in grupo["pessoas"]
            ],
        }
        for grupo in previa["grupos"]
    ]
    return marcar_como_privada(
        render(
            request,
            "interface/publicacao_de_convocados.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "previa": previa,
                "grupos_da_previa": grupos_da_previa,
                "previsao_dos_avisos": previsao(
                    x["convocacao"].inscricao_id
                    for x in previa["escolhidas"]
                    if x["linha"]["efeito"] == dominio_da_publicacao.CONVOCA
                ),
                "feitas": [*feitas["recentes"], *feitas["anteriores"]] if feitas else [],
                "feita_agora": (
                    feita := request.session.pop("publicacao_de_convocados_feita", None)
                ),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10002).
                "em_seguida": continuidade.depois_do_ato(feita, edital, ator),
                "pode_emitir": pode_emitir,
                "erro": erro,
                "declaracao": declaracao,
                "lugar_do_edital": lugar_do_edital,
                "autoridade_escolhida": autoridade,
                "escolha_da_autoridade": _escolha_da_autoridade(edital) if pode_emitir else None,
                "chave": request.POST.get("chave") or f"ui-{uuid4().hex}",
                "destino": destino,
            },
        )
    )


@require_http_methods(["POST"])
def emitir_pendentes_view(request, edital_id, marco_id):
    """Emite as comunicações pendentes do recorte, pessoa a pessoa (050, `FR-874`, `FR-876`)."""
    from processo_seletivo.convocacao.application.fluxo import emitir_pendentes

    def praticar(**comum):
        return emitir_pendentes(
            **comum,
            referencia_da_publicacao=request.POST.get("referencia_da_publicacao") or "",
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            autoridade=request.POST.get("autoridade") or None,
        )

    return _gesto_da_convocacao(request, edital_id, marco_id, acao="pendentes", praticar=praticar)


def _publicacao_do_formulario(request):
    """O lugar, a autoridade e o item que a confirmação enviou (159, FR-6816; 215, FR-11916, R-004).

    O lugar vem da opção marcada na página, que ou é a que a pessoa marcou ou é a do último ato do
    Edital, dita com nome e data; nunca de um padrão do sistema. **Em outro lugar, a autoridade não
    segue**: ela não assina nada ali, e uma vencida recusaria um ato que não a usa.
    """
    from processo_seletivo.convocacao.application.lugar import EXTERNO, GPS

    veiculo = request.POST.get("veiculo") or ""
    veiculo = veiculo if veiculo in (GPS, EXTERNO) else ""
    return {
        "veiculo": veiculo,
        "autoridade": None if veiculo == EXTERNO else request.POST.get("autoridade") or None,
        "declaracao_do_veiculo": request.POST.get("declaracao_do_veiculo") or "",
    }


def _exigir_o_lugar(publicacao, por_publicacao):
    """Sem dizer onde, não se convoca por publicação (215, FR-11916, R-004). O comando não muda."""
    if por_publicacao and not publicacao["veiculo"]:
        raise DomainError(
            LUGAR_NAO_INFORMADO,
            "Diga onde o Edital manda publicar a convocação.",
            422,
            campo="veiculo",
        )


def _lugar_da_publicacao(edital, versao, *, marcado="", item=""):
    """O que a página mostra em "Onde será publicada" (215, FR-11910 a FR-11915).

    `marcado` e `item` são os que o formulário enviou, e prevalecem: quem confirma pratica o que
    viu. Sem eles, vale a resposta do último ato do Edital sob esta versão; sem ela, a pergunta.
    """
    from processo_seletivo.convocacao.application import lugar

    vigente = lugar.lugar_vigente(edital=edital, versao=versao)
    if vigente is not None and vigente.do_edital:
        marcado, item = vigente.lugar, vigente.item
    if not marcado and vigente is not None:
        marcado, item = vigente.lugar, vigente.item
    return {
        "vigente": vigente,
        "marcado": marcado,
        "item": item,
        # A resposta dita, com o bloco de alterar fechado: só quando é ela que está marcada.
        "reaproveitado": vigente is not None
        and (marcado, item.strip()) == (vigente.lugar, vigente.item),
        "mudou": vigente is None and lugar.mudou_depois_da_resposta(edital=edital, versao=versao),
    }


@require_http_methods(["POST"])
def avisar_pendencias_view(request, edital_id, marco_id):
    """*"Avisar as pessoas com pendência nesta chamada"* (134, FR-4603): grava, e não envia.

    **Fora de `_gesto_da_convocacao`**, porque a porta é outra: aquele esqueleto exige a gestão da
    comissão, e este gesto é de quem pode conferir os documentos do Perfil (FR-3595 da `115`). A
    recusa de inexistente segue para o middleware; as demais voltam à tela, com o motivo.
    """
    from processo_seletivo.avisos.application.pendencias import avisar_pendencias

    ator, edital, pode_emitir = _edital_para_classificar(
        request, edital_id, admite_conferencia=True
    )
    if ator is None:
        return identidade.pedir_identificacao(request)
    perfil_id = _perfil_do_marco(edital, marco_id)
    _exigir_alcance_da_conferencia(ator, edital, perfil_id, pode_emitir=False)
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    destino = _volta_para_convocacao(edital_id, marco_id, lista_id)
    try:
        declarado = avisar_pendencias(
            actor=ator,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=request.correlation_id,
        )
    except DomainError as erro:
        if erro.status == 404:
            raise
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
        return redirect(destino)
    request.session["resultado_da_convocacao"] = _serializavel(declarado)
    request.session["acao_da_convocacao"] = "pendencias_avisadas"
    return redirect(destino)


@require_http_methods(["POST"])
def reenviar_aviso_da_convocacao_view(request, edital_id, marco_id, convocacao_id):
    """*"Reenviar o aviso"*, na página da pessoa (214, FR-11843): grava, e não envia."""
    from processo_seletivo.convocacao.application.avisar import reenviar

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _recorte_pedido(edital, marco_id, request.POST.get("lista"))
    try:
        request.session["resultado_da_convocacao"] = reenviar(
            actor=ator,
            processo_id=edital.processo_id,
            convocacao_id=convocacao_id,
            justificativa=request.POST.get("justificativa") or "",
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=request.correlation_id,
        )
        request.session["acao_da_convocacao"] = "aviso_reenviado"
    except DomainError as erro:
        if erro.status == 404:
            raise
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(_volta_do_ato(request, edital_id, marco_id, lista_id))


@require_http_methods(["POST"])
def registrar_recebimento_view(request, edital_id, marco_id, convocacao_id):
    """*"Registrar recebimento"*, na página da pessoa (217, FR-12060): a porta da conferência."""
    from processo_seletivo.convocacao.application import documentos as documentos_app
    from processo_seletivo.convocacao.application.recebimento import (
        itens_a_registrar,
        registrar_recebimento,
    )
    from processo_seletivo.convocacao.domain.forma_de_atender import forma_declarada

    ator, edital, convocacao, _ = _convocacao_para_conferir(request, edital_id, convocacao_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # Sempre à página da pessoa: é ela que mostra a recusa, com o que foi marcado.
    destino = _volta_do_ato(
        request,
        edital.id,
        marco_id,
        str(convocacao.lista_id) if convocacao.lista_id else None,
        pessoa=convocacao.id,
    )
    raiz = documentos_app.raiz_da_chamada(convocacao)
    a_registrar = itens_a_registrar(
        documentos_app.leitura_da_chamada(raiz),
        forma_declarada(raiz.versao.content, raiz.perfil_id),
    )
    recebidos = set(request.POST.getlist("recebido"))
    motivos = {
        str(lido.item.id): request.POST.get(f"motivo-{lido.item.id}") or "" for lido in a_registrar
    }
    # **Desmarcado o que é de todos, faltou; marcado o que é de alguns, chegou.** O que é de alguns
    # e ficou desmarcado só se registra com o que faltou escrito, ou desfazendo o que se registrou:
    # quem recebe nem sempre sabe se era devido.
    #
    # A assinatura do responsável é como o condicional: só se grava marcada, ou com o que faltou
    # escrito (242, FR-14462).
    de_todos = {
        str(lido.item.id)
        for lido in a_registrar
        if lido.obrigatorio and not lido.condicional and not lido.e_a_assinatura
    }
    ja_recebidos = {str(lido.item.id) for lido in a_registrar if lido.recebido_no_local}
    escritos = {item for item, motivo in motivos.items() if motivo.strip()}
    faltaram = (de_todos | ja_recebidos | escritos) - recebidos
    try:
        feito = registrar_recebimento(
            actor=ator,
            convocacao_id=convocacao.id,
            faltaram={item: motivos[item] for item in faltaram},
            condicionais_recebidos=(recebidos & set(motivos)) - de_todos,
            motivo_da_substituicao=request.POST.get("motivo_da_substituicao") or "",
            envio_conferido=request.POST.get("envio_conferido", ""),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=request.correlation_id,
        )
        request.session["resultado_da_convocacao"] = feito
        request.session["acao_da_convocacao"] = "recebimento"
    except DomainError as erro:
        if erro.status == 404:
            raise Http404 from erro
        request.session["recusa_do_recebimento"] = {
            "convocacao": str(convocacao.id),
            "detalhe": erro.detail,
            "campo": erro.campo or "",
            "campos": {
                "recebidos": sorted(recebidos),
                "motivos": motivos,
                "motivo_da_substituicao": request.POST.get("motivo_da_substituicao") or "",
            },
        }
    return redirect(destino)


@require_http_methods(["POST"])
def desfechar_view(request, edital_id, marco_id, convocacao_id):
    """Registra o desfecho e volta à leitura."""
    from processo_seletivo.convocacao.application.desfechar import desfechar
    from processo_seletivo.convocacao.models import Convocacao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    destino = _volta_do_ato(request, edital_id, marco_id, lista_id)
    especie = request.POST.get("especie") or ""
    alcance = alcance_da_desistencia.da_conferencia(edital, convocacao_id, especie)
    # O fundamento do desfecho chega ao candidato (125, FR-3993): a conferência sempre, porque ele é
    # obrigatório. Sem espécie escolhida, a recusa é a do comando.
    conferencia = conferencia_do_texto.exigir(
        request,
        acao="desfecho",
        compor=lambda: (
            (camadas, 1, _botao_do_desfecho(especie, request.POST.get("depois_do_aceite") == "1"))
            if (
                camadas := camadas_do_portal.do_desfecho(
                    edital,
                    convocacao_id,
                    especie,
                    request.POST.get("fundamento") or "",
                    _identidade_ou_404(request.POST.get("atestado")),
                )
            )
            else None
        ),
        destino=destino,
        alcance=alcance,
        declaracao=_declaracao_do_desfecho(edital, convocacao_id, especie),
        quem=pessoa_da_conferencia.do_desfecho(
            edital,
            convocacao_id,
            especie,
            depois_do_aceite=request.POST.get("depois_do_aceite") == "1",
            com_alcance=alcance is not None,
        ),
        retira=pessoa_da_conferencia.retira_a_vaga(especie),
        aviso=pessoa_da_conferencia.aviso_do_resultado(
            Convocacao.objects.filter(id=convocacao_id, edital=edital).values_list(
                "inscricao_id", flat=True
            )
        ),
    )
    if conferencia is not None:
        return conferencia
    try:
        request.session["resultado_da_convocacao"] = desfechar(
            actor=ator,
            processo_id=edital.processo_id,
            convocacao_id=convocacao_id,
            especie=especie,
            fundamento=request.POST.get("fundamento") or "",
            atestado_id=_identidade_ou_404(request.POST.get("atestado")),
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-desfecho-{edital_id}",
            # A ciência dos obrigatórios considerados não aplicáveis, e a assinatura do que a tela
            # mostrou (131, FR-4468). O comando confere as duas; a tela só as leva.
            ciencia={
                "assinatura": request.POST.get("inaplicabilidades") or "",
                "marcada": request.POST.get("ciencia_das_inaplicabilidades") == "1",
            },
            ciencia_do_aceite=request.POST.get("ciencia_do_aceite") == "1",
            depois_do_aceite=request.POST.get("depois_do_aceite") == "1",
            ciencia_da_saida=request.POST.get("ciencia_da_saida") == "1",
            outros_canais=request.POST.get("outros_canais") == "1",
            ciencia_do_prazo=request.POST.get("ciencia_do_prazo") == "1",
            avisar=request.POST.get("avisar") == "1",
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
        )
        request.session["acao_da_convocacao"] = "desfecho"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


def _declaracao_do_desfecho(edital, convocacao_id, especie):
    """O que se declara antes de registrar: um quadro e uma marca, ou `None`.

    No não atendimento, onde o GPS nada exigiu (211, FR-11522); no indeferimento, com o prazo da
    pessoa em curso (152, FR-5803). Nunca as duas: cada uma é de uma espécie.
    """
    from processo_seletivo.convocacao.application.resposta import resposta_da
    from processo_seletivo.convocacao.domain import desfechos_cabiveis
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao
    from processo_seletivo.convocacao.models import Convocacao

    if especie not in (nomes_da_convocacao.NAO_ATENDIMENTO, nomes_da_convocacao.INDEFERIMENTO):
        return None
    chamada = Convocacao.objects.filter(id=convocacao_id, edital=edital).first()
    if chamada is not None and especie == nomes_da_convocacao.INDEFERIMENTO:
        return pessoa_da_conferencia.ciencia_do_prazo(chamada, resposta_da(chamada))
    if chamada is None or not desfechos_cabiveis.exige_os_outros_canais(
        especie=especie, resposta=resposta_da(chamada)
    ):
        return None
    return {
        "campo": "outros_canais",
        "quadro": "O GPS nada registra que esta pessoa devesse enviar por aqui: o vencimento, "
        "sozinho, não prova que ela deixou de atender.",
        "frase": "Verifiquei os outros canais, e esta pessoa não atendeu à convocação.",
        "falta": "Nada foi gravado. Confirme que verificou os outros canais.",
    }


def _renuncia_do_edital(edital, renuncia_id):
    """A renúncia deste Edital, ou `None` — a recusa é a do comando, que a procura no Processo."""
    from processo_seletivo.convocacao.models import RenunciaAVaga

    return (
        RenunciaAVaga.objects.filter(pk=renuncia_id, inscricao__edital=edital)
        .select_related("inscricao__edital", "chamada")
        .first()
    )


@require_http_methods(["POST"])
def registrar_renuncia_view(request, edital_id, marco_id, renuncia_id):
    """O registro da renúncia feita no portal (208, FR-11251): conferência sempre, e volta à lista.

    A conferência é obrigatória mesmo sem complemento: o que se encerra, a vaga que fica livre e as
    ciências precisam ser lidos antes de um ato que o GPS não desfaz.
    """
    from processo_seletivo.convocacao.application import renuncia as nucleo
    from processo_seletivo.convocacao.application.registro_da_renuncia import (
        fundamento_do_registro,
        registrar_renuncia,
    )

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _volta_do_ato(
        request, edital_id, marco_id, _identidade_ou_404(request.POST.get("lista"))
    )
    complemento = request.POST.get("complemento") or ""
    renuncia = _renuncia_do_edital(edital, renuncia_id)
    a_espera = (
        renuncia is not None
        and nucleo.a_espera([renuncia.inscricao_id]).get(renuncia.inscricao_id) == renuncia
    )
    conferencia = conferencia_do_texto.exigir(
        request,
        acao="renuncia",
        # Já registrada ou sem efeito, não há o que conferir: a recusa é a do comando, que diz o
        # que aconteceu com ela.
        compor=lambda: (
            (
                camadas_do_portal.da_renuncia(
                    renuncia, fundamento_do_registro(renuncia, complemento)
                ),
                1,
                "Registrar a renúncia",
            )
            if a_espera
            else None
        ),
        destino=destino,
        alcance=alcance_da_desistencia.da_renuncia(renuncia) if a_espera else None,
        sempre=True,
        quem=pessoa_da_conferencia.da_renuncia(renuncia, "Conferir a renúncia"),
        retira=True,
    )
    if conferencia is not None:
        return conferencia
    try:
        request.session["resultado_da_convocacao"] = registrar_renuncia(
            actor=ator,
            processo_id=edital.processo_id,
            renuncia_id=renuncia_id,
            complemento=complemento,
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-renuncia-{edital_id}",
            ciencia_do_aceite=request.POST.get("ciencia_do_aceite") == "1",
            ciencia_da_saida=request.POST.get("ciencia_da_saida") == "1",
        )
        request.session["acao_da_convocacao"] = "renuncia"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


@require_http_methods(["POST"])
def tornar_renuncia_sem_efeito_view(request, edital_id, marco_id, renuncia_id):
    """A decisão de que a renúncia não vale (208, FR-11255), com o aviso à pessoa depois dela."""
    from processo_seletivo.convocacao.application import mensagens_da_renuncia
    from processo_seletivo.convocacao.application.registro_da_renuncia import tornar_sem_efeito

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _volta_do_ato(
        request, edital_id, marco_id, _identidade_ou_404(request.POST.get("lista"))
    )
    motivo = request.POST.get("motivo") or ""
    conferencia = conferencia_do_texto.exigir(
        request,
        acao="renuncia_sem_efeito",
        compor=lambda: (
            [("Fundamento da decisão", motivo.strip())],
            1,
            "Tornar a renúncia sem efeito",
        ),
        destino=destino,
        quem=pessoa_da_conferencia.da_renuncia(
            _renuncia_do_edital(edital, renuncia_id), "Tornar sem efeito a renúncia"
        ),
    )
    if conferencia is not None:
        return conferencia
    aceitas = []
    try:
        declarado = tornar_sem_efeito(
            actor=ator,
            processo_id=edital.processo_id,
            renuncia_id=renuncia_id,
            hipotese=request.POST.get("hipotese") or "",
            motivo=motivo,
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-renuncia-{edital_id}",
            ao_concluir=lambda decisao: aceitas.append(
                mensagens_da_renuncia.avisar_sem_efeito(
                    decisao,
                    endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
                )
            ),
        )
        request.session["resultado_da_convocacao"] = {**declarado, "avisada": any(aceitas)}
        request.session["acao_da_convocacao"] = "renuncia_sem_efeito"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


def _nao_atendimento_do_edital(edital, desfecho_id):
    """O registro deste Edital que ainda pode ser revisto, ou `None` — a recusa é a do comando."""
    from processo_seletivo.convocacao.application import revisao
    from processo_seletivo.convocacao.models import DesfechoDaConvocacao

    desfecho = (
        DesfechoDaConvocacao.objects.filter(pk=desfecho_id, convocacao__edital=edital)
        .select_related("convocacao__edital__processo", "efeito")
        .first()
    )
    if desfecho is None or revisao.impedimento(desfecho) is not None:
        return None
    return desfecho


@require_http_methods(["POST"])
def rever_nao_atendimento_view(request, edital_id, marco_id, desfecho_id):
    """Tornar sem efeito um não atendimento (212, FR-11600): a conferência sempre, e a volta."""
    from processo_seletivo.convocacao.application import revisao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _volta_do_ato(
        request, edital_id, marco_id, _identidade_ou_404(request.POST.get("lista"))
    )
    motivo = request.POST.get("motivo") or ""
    desfecho = _nao_atendimento_do_edital(edital, desfecho_id)
    vaga = revisao.a_vaga(desfecho) if desfecho is not None else None
    conferencia = conferencia_do_texto.exigir(
        request,
        acao="nao_atendimento_sem_efeito",
        compor=lambda: (
            (camadas_do_portal.da_revisao(desfecho, motivo.strip()), 1, "Tornar sem efeito")
            if desfecho is not None
            else None
        ),
        destino=destino,
        declaracao=pessoa_da_conferencia.ciencia_da_vaga(vaga) if vaga is not None else None,
        quem=pessoa_da_conferencia.da_revisao(desfecho, vaga) if vaga is not None else None,
    )
    if conferencia is not None:
        return conferencia
    try:
        request.session["resultado_da_convocacao"] = revisao.tornar_sem_efeito(
            actor=ator,
            processo_id=edital.processo_id,
            desfecho_id=desfecho_id,
            hipotese=request.POST.get("hipotese") or "",
            motivo=motivo,
            ciencia_da_vaga=request.POST.get("ciencia_da_vaga") == "1",
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=request.correlation_id,
        )
        request.session["acao_da_convocacao"] = "nao_atendimento_sem_efeito"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


@require_http_methods(["POST"])
def confirmar_nao_atendimento_view(request, edital_id, marco_id, desfecho_id):
    """O registro está certo (212, FR-11621). Sem conferência: o texto não chega a ninguém."""
    from processo_seletivo.convocacao.application import revisao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    try:
        request.session["resultado_da_convocacao"] = revisao.confirmar_registro(
            actor=ator,
            processo_id=edital.processo_id,
            desfecho_id=desfecho_id,
            motivo=request.POST.get("motivo") or "",
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=request.correlation_id,
        )
        request.session["acao_da_convocacao"] = "nao_atendimento_confirmado"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    return redirect(_volta_do_ato(request, edital_id, marco_id, lista_id))


def _revisao_na_pagina(linha):
    """O que a página da pessoa diz e oferece sobre o não atendimento dela (212), ou `None`.

    Com o registro em vigor, os formulários — ou por que não cabem. Reaberta a chamada, o que foi
    revisto: sem isso a página mostraria uma chamada em aberto sem história.
    """
    from processo_seletivo.convocacao.application import revisao
    from processo_seletivo.convocacao.domain import nomes as nomes_da_convocacao

    desfecho = linha["desfecho"]
    if desfecho is None or desfecho.especie != nomes_da_convocacao.NAO_ATENDIMENTO:
        feita = revisao.ultima_da_chamada(linha["convocacao"])
        return {"feita": feita} if feita is not None else None
    impedimento = revisao.impedimento(desfecho)
    resposta = revisao.resposta_no_registro(desfecho)
    return {
        "desfecho": desfecho,
        "impedimento": impedimento[1] if impedimento is not None else "",
        "encerrado": impedimento is not None and impedimento[0] == "invalid_state",
        "hipoteses": revisao.hipoteses(resposta),
        "a_rever": linha.get("a_rever"),
        "constava": conducao_da_convocacao.o_que_constava(resposta),
        "confirmacao": desfecho.revisoes.first(),
    }


def _botao_do_desfecho(especie, depois_do_aceite):
    if especie == "INDEFERIMENTO":
        return "Registrar indeferimento"
    return "Registrar a desistência" if depois_do_aceite else "Registrar desfecho"


@require_http_methods(["POST"])
def comunicar_view(request, edital_id, marco_id, convocacao_id):
    """Emite a comunicação na forma declarada e volta à leitura."""
    from processo_seletivo.convocacao.application.comunicar import comunicar

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    destino = _volta_do_ato(request, edital_id, marco_id, lista_id)
    try:
        request.session["resultado_da_convocacao"] = comunicar(
            actor=ator,
            processo_id=edital.processo_id,
            convocacao_id=convocacao_id,
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-comunicar-{edital_id}",
            endereco_do_portal=request.build_absolute_uri(reverse("portal:inscricoes")),
            referencia_da_publicacao=request.POST.get("referencia_da_publicacao") or "",
        )
        request.session["acao_da_convocacao"] = "comunicacao"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


@require_http_methods(["POST"])
def atestar_view(request, inscricao_id):
    """Registra o atestado de fato externo e volta para onde o pedido veio.

    **O atestado não cancela matrícula nenhuma**: ele é insumo do desfecho de inércia, que é outro
    ato — possivelmente de outra pessoa. Quem constata o fato e quem decide a consequência dele não
    precisam ser a mesma, e separá-los é o que torna a decisão auditável (`D-004`).
    """
    from processo_seletivo.convocacao.application.atestar import atestar
    from processo_seletivo.inscricoes.models import Inscricao

    inscricao = Inscricao.objects.filter(pk=inscricao_id).select_related("edital").first()
    if inscricao is None:
        raise Http404
    ator, edital, _ = _edital_para_classificar(request, inscricao.edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = _destino_interno(
        request.POST.get("voltar"), reverse("interface:detalhe", args=[edital.id])
    )
    try:
        request.session["resultado_da_convocacao"] = atestar(
            actor=ator,
            processo_id=edital.processo_id,
            inscricao_id=inscricao_id,
            especie=request.POST.get("especie") or "",
            conclusao=request.POST.get("conclusao") or "",
            referencia_do_prazo=request.POST.get("referencia_do_prazo") or "",
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-atestado-{inscricao_id}",
        )
        request.session["acao_da_convocacao"] = "atestado"
    except DomainError as erro:
        request.session["erro_da_convocacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


def _destino_interno(pedido, padrao):
    """O destino do POST-redirect-GET, **conferido** antes de virar `Location`.

    **Um `voltar` vindo do corpo do pedido é entrada do usuário, e não configuração.** Sem esta
    conferência, um formulário forjado noutro domínio levaria quem está autenticado na gestão para
    fora do sistema com um clique — e a página de destino veria um visitante que acabou de praticar
    um ato administrativo.

    Aceita só caminho do próprio servidor: nem host, nem esquema, nem `//` que o navegador leria
    como origem.
    """
    from django.utils.http import url_has_allowed_host_and_scheme

    candidato = (pedido or "").strip()
    if candidato and url_has_allowed_host_and_scheme(candidato, allowed_hosts=None):
        return candidato
    return padrao


def _volta_para_convocacao(edital_id, marco_id, lista_id):
    """O destino do POST-redirect-GET, **preservando o recorte**.

    Sem o `?lista=`, desfechar numa lista reservada devolveria a pessoa à ampla concorrência — e ela
    leria a confirmação de um ato ao lado dos números de outro recorte.
    """
    destino = reverse("interface:convocacao", args=[edital_id, marco_id])
    return f"{destino}?lista={lista_id}" if lista_id else destino


def _volta_do_ato(request, edital_id, marco_id, lista_id, *, pessoa=None):
    """De volta à página da pessoa, quando o ato foi praticado nela; senão, à tela (216, FR-12133).

    **O endereço é remontado, e nunca seguido** (R-004): o formulário leva a convocação, a relação e
    a próxima pessoa, e as três são relidas aqui. Identidade que não existe responde 404 na página.
    """
    # Na correção, a recusa mora na página da pessoa: sem o campo, como numa aba antiga,
    # a tela recarregaria sem dizer que nada foi corrigido.
    pessoa = pessoa or _identidade_ou_404(request.POST.get("pessoa") or request.POST.get("corrige"))
    if pessoa is None:
        return _volta_para_convocacao(edital_id, marco_id, lista_id)
    consulta, _ = quadro_da_convocacao.ler(QueryDict(request.POST.get("relacao") or ""))
    return _url_da_pessoa(
        edital_id,
        marco_id,
        pessoa,
        lista_id,
        consulta,
        proxima=_identidade_ou_404(request.POST.get("proxima")),
    )


def _instante_ou_none(valor):
    """O vencimento informado no formulário, ou `None` quando o Edital não publica prazo.

    **O sistema não calcula dias úteis** (`R-004`): o que entra aqui é a data e a hora que quem
    convoca digitou, interpretadas no fuso da instalação.
    """
    from django.utils.dateparse import parse_datetime

    texto = (valor or "").strip()
    if not texto:
        return None
    instante = parse_datetime(texto)
    if instante is None:
        raise Http404
    return instante if timezone.is_aware(instante) else timezone.make_aware(instante)


@require_http_methods(["POST"])
def causar_faixa_view(request, edital_id, marco_id):
    """Pede à `014` a faixa seguinte com o déficit apurado como causa (016, FR-255).

    **Esta ação não seleciona ninguém.** Ela entrega quantidade e motivo; quem lê a ordem e escolhe
    é a `014`, do outro lado da chamada.
    """
    from processo_seletivo.ocupacao.application.causar_faixa import causar_faixa_seguinte

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    destino = reverse("interface:ocupacao", args=[edital_id, marco_id])
    try:
        request.session["resultado_da_ocupacao"] = causar_faixa_seguinte(
            actor=ator,
            processo_id=edital.processo_id,
            edital=edital,
            perfil_id=_perfil_do_marco(edital, marco_id),
            marco_id=marco_id,
            lista_id=lista_id,
            idempotency_key=request.POST.get("chave") or uuid4().hex,
            correlation_id=f"interface-faixa-{edital_id}",
        )
        request.session["acao_da_ocupacao"] = "faixa"
    except DomainError as erro:
        request.session["erro_da_ocupacao"] = erro.detail
        request.session["codigo_do_erro"] = getattr(erro, "code", "")
    return redirect(destino)


@require_http_methods(["POST"])
def emitir_corte_view(request, edital_id, marco_id):
    """Define quem avança e volta à leitura pelo padrão POST-redirect-GET.

    **A página que lê é a que confirma** (273, FR-17723). O envio precisa de `confirmar=1`, da
    assinatura do que a página mostrou e da chave dela: sem a confirmação explícita, nada se grava
    e a página volta; com outra conta ou outra definição no meio, ela volta com o que mudou.
    """
    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    destino = reverse("interface:corte", args=[edital_id, marco_id])
    if lista_id:
        destino = f"{destino}?lista={lista_id}"
    if request.POST.get("confirmar") != "1":
        return redirect(destino)
    motivo = request.POST.get("motivo", "")
    try:
        request.session.pop("acao_do_corte", None)
        request.session["resultado_do_corte"] = emitir_corte(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=_perfil_do_marco(edital, marco_id),
            marco_id=marco_id,
            lista_id=lista_id,
            idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
            correlation_id=getattr(request, "correlation_id", ""),
            confirmacao_do_calculo=request.POST.get("confirmacao_do_calculo", ""),
            motivo=motivo,
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        if recusa.code in ("calculo_divergente", "corte_ja_emitido"):
            return _pagina_de_quem_avanca(
                request,
                ator,
                edital,
                marco_id,
                _recorte_pedido(edital, marco_id, lista_id),
                True,
                recusa_do_envio={
                    "retrato": request.POST.get("lido", ""),
                    "motivo": motivo,
                    # Só o formulário de refazer traz o campo do motivo.
                    "refazia": "motivo" in request.POST,
                },
                status=recusa.status,
            )
        request.session["erro_do_corte"] = recusa.detail
    return redirect(destino)


@require_http_methods(["POST"])
def continuar_corte_view(request, edital_id, marco_id):
    """A faixa seguinte, onde a regra publicada a admite (014, FR-202) — **depois da
    conferência** (152, FR-5829).

    Sem `confirmar=1`, a conferência: as posições e as pessoas que a faixa alcança, ou a recusa
    que o comando daria, antes do botão. Com ele, o comando, com a assinatura da conferência.
    """
    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    lista_id = _identidade_ou_404(request.POST.get("lista"))
    destino = reverse("interface:corte", args=[edital_id, marco_id])
    if lista_id:
        destino = f"{destino}?lista={lista_id}"
    chave = request.POST.get("chave_idempotencia") or uuid4().hex
    # O texto chega como texto, e vira recusa de domínio — nunca `ValueError` no meio do
    # comando. `abc` no campo é erro de quem preenche, e não defeito de servidor.
    quantidade = _inteiro_do_formulario(request.POST.get("quantidade"))
    motivo = request.POST.get("motivo", "")
    perfil_id = _perfil_do_marco(edital, marco_id)
    if request.POST.get("confirmar") != "1":
        try:
            previa = previa_da_continuacao(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista_id,
                quantidade=quantidade,
                motivo=motivo,
            )
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            return _conferir_a_chamada_de_mais_pessoas(
                request, edital, marco_id, lista_id, destino=destino, recusa=recusa.detail
            )
        return _conferir_a_chamada_de_mais_pessoas(
            request,
            edital,
            marco_id,
            lista_id,
            destino=destino,
            proposta=previa["proposta"],
            assinatura=previa["assinatura"],
            motivo=previa["motivo"],
            chave=chave,
            quantidade=quantidade,
        )
    try:
        request.session["resultado_do_corte"] = continuar_corte(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=lista_id,
            idempotency_key=chave,
            correlation_id=getattr(request, "correlation_id", ""),
            quantidade=quantidade,
            motivo=motivo,
            # **Sempre presente, mesmo vazia** (FR-5831): a confirmação forjada sem a assinatura é
            # recusada como cálculo divergente, e nunca emite.
            confirmacao_do_calculo=request.POST.get("confirmacao_do_calculo", ""),
        )
        # **Só depois do sucesso** (126): gravada antes do comando, a marca sobrava na sessão quando
        # ele recusava com 404, e o corte seguinte, em qualquer marco, se diria "faixa seguinte".
        request.session["acao_do_corte"] = "continuacao"
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        request.session["erro_do_corte"] = recusa.detail
    return redirect(destino)


def _conferir_a_chamada_de_mais_pessoas(
    request,
    edital,
    marco_id,
    lista_id,
    *,
    destino,
    recusa="",
    proposta=None,
    assinatura="",
    motivo="",
    chave="",
    quantidade=0,
):
    """Quem seria chamado a mais, antes de confirmar (152, FR-5829; 273, FR-17724). Não grava nada.

    A conferência própria continua aqui, e só aqui: a quantidade só se sabe depois de pedida.
    """
    _, perfil, marco = conducao_do_marco.marco_publicado(edital, marco_id)
    lista = None
    if proposta:
        lista = quem_avanca.da_chamada(
            proposta, campo=conducao_do_marco.lista_para_o_formulario(lista_id)
        )
    return marcar_como_privada(
        render(
            request,
            "interface/corte_confirmar.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "marco": marco,
                "perfil": perfil,
                "lista_id": lista_id,
                **_navegacao_do_recorte(edital, marco_id, rota="interface:corte", atual=lista_id),
                "destino": destino,
                "recusa": recusa,
                "lista": lista,
                "frase": quem_avanca.frase_da_chamada(proposta, quantidade) if proposta else "",
                "governa_etapa": _corte_governa_etapa(edital, marco_id, proposta),
                "confirmacao_do_calculo": assinatura,
                "motivo": motivo,
                "chave_idempotencia": chave,
                "quantidade": quantidade,
            },
        )
    )


@require_http_methods(["GET"])
def ato_de_ordenacao(request, edital_id, marco_id, ato_id):
    """A proveniência inteira do snapshot, pela porta de presidência ou auditoria."""
    ator, edital, _ = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    ato = ato_por_id(edital=edital, marco_id=marco_id, ato_id=ato_id)
    if ato is None:
        raise Http404
    pagina = posicoes_do_ato(
        ato=ato,
        pagina=request.GET.get("pagina") or 1,
    )
    linhas = nomear_grupos(nomear_criterios(list(pagina), ato), ato)
    return marcar_como_privada(
        render(
            request,
            "interface/ato_ordenacao.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "ato": ato,
                # "Classificação", na trilha, volta ao recorte **deste** ato (088, D-004): sem ele,
                # o ato de uma lista levava à ampla concorrência — o desvio que a `FR-497` da 034
                # fechou na conferência. O endereço é o mesmo que "Cancelar e voltar" usa lá; se a
                # Retificação tirou o recorte, a Classificação o recusa, e não esconde (D-006).
                "url_da_classificacao": _url_no_recorte(
                    edital, marco_id, rota="interface:ordenacao", lista_id=ato.lista_id
                ),
                # Os nomes vêm da versão que **este** ato cita, e acompanham os identificadores
                # sem os substituir: na proveniência o UUID é a âncora de auditoria, e o nome é o
                # que torna a página citável fora da máquina (E2E15-006).
                "nomes": nomes_do_ato(ato),
                # Quem abre um ato histórico precisa ler, antes dos valores, que eles já foram
                # sucedidos — sem isso dá para citar um ato superado sem perceber (E2E15-010).
                "sucessor": sucessor_de(ato),
                # O ato do recorte excedente diz de onde veio e por que não opera (122, FR-3904).
                "frase_do_excedente": frase_do_ato(ato),
                # O critério de desempate é nomeado pela versão que o ato cita, como tudo o mais
                # nesta tela: o snapshot guarda o enum, e a FR-050 pede a frase (E2E15-006).
                "linhas": linhas,
                # Por que cada um ficou onde ficou, pelo que o ato congelou (228, FR-13040).
                **_porque_do_ato(edital, ato, linhas, primeira=pagina.start_index()),
                # O ato do marco com prioridade gravou o grupo de cada um (204, FR-10818).
                "tem_grupos_na_ordem": "participantGroups" in ato.universo,
                "pagina": pagina,
                # A porta da divulgação é outra — `resultado:publicar` —, e por isso o conjunto de
                # ações é calculado com o ator desta requisição, e não com a porta que abriu a
                # tela: quem consulta o ato pode não poder divulgá-lo (017, FR-069).
                "acoes": list(acoes.do_ato_de_ordenacao(ato, ator, edital=edital)),
            },
        )
    )


def _porque_do_ato(edital, ato, linhas, *, primeira):
    """A explicação do ato, da versão que ele cita e dos dados que ele congelou (228, FR-13040).

    **Posição, nota e motivo mostrados são os gravados** (FR-13041): `linhas` vem do snapshot, e a
    explicação entra ao lado. Sem ela — porque a refeitura não bateu —, a página mostra o gravado e
    avisa (FR-13005).
    """
    from processo_seletivo.classificacao.models import PosicaoNaOrdem

    conteudo = ato.versao.content
    nomes_da_versao = nomes_do_marco(conteudo, perfil_id=ato.perfil_id, marco_id=ato.marco_id)
    for linha in linhas:
        linha.modalidade = nomes_da_versao["modalidades"].get(str(linha.modalidade_id), "")
        linha.consequencia_por_extenso = conferencia_da_ordem.rotulo_da_consequencia(
            linha.consequencia
        )
    if (ato.universo or {}).get("origem") == explicacao_da_ordem.ORIGEM_SORTEIO:
        # Sem nota nem critério: a posição vem do sorteio, e a página dele é que a confere.
        return {"do_sorteio": True, "colunas_da_ordem": 3}
    perfil, marco = nomes_da_versao["perfil"], nomes_da_versao["marco"]
    origem = getattr(ato.versao, "source_publication", None)
    textos = porque_da_ordem.textos_dos_criterios(
        conteudo,
        perfil_id=ato.perfil_id,
        marco_id=ato.marco_id,
        redacao=getattr(origem, "redacao_do_documento", None) or REDACAO_VIGENTE,
    )
    explicada = explicacao_da_ordem.do_ato(ato)
    na_pagina = {str(linha.inscricao_id) for linha in linhas if linha.posicao}
    porques = None
    if explicada is not None:
        porques = porque_da_ordem.porques(
            explicada,
            [item for item in explicada["linhas"] if str(item["inscricao_id"]) in na_pagina],
            textos,
            {
                str(identidade): nome
                for identidade, nome in PosicaoNaOrdem.objects.filter(ato=ato).values_list(
                    "inscricao_id", "inscricao__nome"
                )
            },
            conteudo,
        )
    # Só a faixa emitida sobre **este** ato: a previsão é de quem ainda vai classificar.
    lida = porque_da_ordem.faixa_da_ordem(
        conteudo=conteudo,
        marco=marco,
        perfil_id=ato.perfil_id,
        lista_id=ato.lista_id,
        posicoes=[],
        sem_posicao=[],
        geracao=geracao_sobre_o_ato(ato),
    )
    if lida is not None and "emitida_em" not in lida:
        lida = None
    participantes = {str(item) for item in ato.universo.get("participants") or []}
    nao_chegaram = explicacao_da_ordem.quem_nao_chegou(
        edital=edital,
        conteudo=conteudo,
        perfil_id=ato.perfil_id,
        marco=marco,
        lista_id=ato.lista_id,
        participantes=participantes,
        em=ato.emitido_em,
    )
    porque_da_ordem.acomodar(
        linhas,
        porques,
        lida,
        primeira=primeira,
        ate_a_faixa=(
            PosicaoNaOrdem.objects.filter(ato=ato, posicao__lte=lida["ultima"]).count()
            if lida and lida["ultima"]
            else None
        ),
    )
    return {
        "explicada": explicada is not None,
        "colunas_da_ordem": 4 + (explicada is not None) + ("participantGroups" in ato.universo),
        "marca_da_faixa": porque_da_ordem.marca_da_faixa(lida),
        "faixa": lida,
        "regras_da_ordem": porque_da_ordem.regras(
            conteudo=conteudo,
            perfil=perfil,
            marco=marco,
            lista_id=ato.lista_id,
            consideradas=len(participantes),
            textos=textos,
            lida=lida,
            tem_reservas=len(recortes_do_perfil(conteudo, perfil_id=perfil["id"])) > 1,
            de_fora=sum(len(pessoas) for _, pessoas in nao_chegaram),
        )
        if participantes
        else [],
        "mudancas": mudancas_desde_o_anterior(ato),
        "nao_chegaram": nao_chegaram,
    }


# ---------------------------------------------------------------------------
# A divulgação do resultado (017). Três telas: a prévia, o ato e o histórico.
#
# **A porta é outra.** A da 015 é a presidência da comissão ou a auditoria; esta é a capacidade
# `resultado:publicar`, e ela não decorre de nenhuma outra: quem emitiu o ato não ganha, por
# tê-lo emitido, o poder de divulgá-lo (FR-025, FR-026).
# ---------------------------------------------------------------------------


def _edital_para_publicar(request, edital_id, *, consulta=False):
    """A porta da divulgação: `resultado:publicar` — e `auditoria:consultar` só para consultar.

    **Sem a capacidade é 403, e não 404**, inclusive para quem preside a comissão: a recusa é sobre
    o ator, e escondê-la atrás de "não encontrado" faria a tela mentir sobre por que ela não abre.
    O 404 fica para o que o ator **não alcança** — Edital de outro escopo institucional, que ele
    não deve sequer saber que existe (FR-026).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, False
    pode_publicar = ator.can("resultado:publicar")
    pode_consultar = acoes.pode_consultar_a_divulgacao(ator) if consulta else pode_publicar
    # **O status desta porta sempre esteve certo; o que ela não dizia era o quê** (033, `FR-481`).
    # A frase genérica de antes — *"A operação não é permitida."* — nunca mentiu, porque não
    # nomeava nada. **É ao nomear que ela passa a poder mentir**, e esta porta tem modo: com
    # `consulta` a capacidade de auditoria serve, sem ele não serve. A única porta que não
    # precisava de conserto é a que esta mudança pode quebrar, e é por isso que o conjunto vem
    # daqui, do ponto de chamada, e não de uma constante da porta (`FR-489`).
    require_authorization_base(
        pode_consultar,
        bases=(
            (BASE_DE_PUBLICAR_RESULTADO, BASE_DE_AUDITORIA)
            if consulta
            else (BASE_DE_PUBLICAR_RESULTADO,)
        ),
    )
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    return ator, edital, pode_publicar


def _ato_para_publicar(edital, marco_id, ato_id):
    ato = ato_por_id(edital=edital, marco_id=marco_id, ato_id=ato_id)
    if ato is None:
        raise Http404
    return ato


@require_http_methods(["GET"])
def previa_de_publicacao(request, edital_id, marco_id, ato_id):
    """O que **seria** divulgado, composto pela mesma função que o POST usa — e nada gravado.

    Não há rascunho a persistir (D-008, FR-035): a prévia é uma leitura, e sair dela não deixa
    nada para trás. Havendo impedimento, a tela mostra a recusa nomeada e **não** oferece o botão —
    não existe publicar mediante confirmação adicional (D-001).
    """
    ator, edital, _ = _edital_para_publicar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    ato = _ato_para_publicar(edital, marco_id, ato_id)
    return _renderizar_previa(request, ator, edital, ato, marco_id)


def _renderizar_previa(request, ator, edital, ato, marco_id, *, erro="", status=200):
    """A prévia composta agora — usada pelo GET e pela **recusa do POST**.

    Recusado, o POST volta a esta mesma tela com o status HTTP que o domínio declarou, e não com um
    redirect. Isso importa além da fidelidade ao contrato: a assinatura e a chave de idempotência
    são **recompostas aqui**, e é exatamente disso que a autoridade precisa depois de uma recusa por
    prévia obsoleta — a projeção que ela vai reconfirmar é a de agora, não a que envelheceu.
    """
    # **A lista vem do ato, e atravessa as duas leituras** (021, D-015, FR-068). Sem ela, a prévia
    # de um ato de PPI lia a cadeia da ampla concorrência: o ato aparecia como já sucedido, ou a
    # assinatura nascia do predecessor errado — e a lista simplesmente não se publicava pela tela.
    # O teste das três listas não pegava isso porque chamava o domínio direto, já com `lista_id`.
    sucede = publicacao_vigente_do_marco(edital=edital, marco_id=marco_id, lista_id=ato.lista_id)
    try:
        # `sucede` entra na aferição porque é ele que produz o degrau do meio da FR-005: publicar
        # sobre um marco já divulgado não impede nada, e ainda assim é o que a autoridade precisa
        # ler antes de confirmar.
        publicabilidade = aferir_publicabilidade(
            edital=edital,
            marco_id=marco_id,
            ato=ato,
            sucede=sucede,
            lista_id=ato.lista_id,
            # A tela oferece a natureza num `select`, e aferia como preliminar — o padrão seguro.
            # O efeito era anunciar "nada impede esta divulgação" ao lado de uma opção que o
            # comando recusaria depois do clique. Perguntar aqui custa as consultas da
            # definitividade e **não** recalcula o estado, que é a parte cara: ele já foi lido.
            prever_a_definitiva=True,
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        raise
    projecao = compor_divulgacao(ato)
    return marcar_como_privada(
        render(
            request,
            "interface/previa_de_publicacao.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "ato": ato,
                "marco_id": marco_id,
                "cabecalho": projecao["cabecalho"],
                # **A lista que esta confirmação divulga, nomeada.** A prévia já lia a cadeia pela
                # lista do ato (021, FR-068) e não a dizia: com três recortes no marco, quem publica
                # confirmava um ato irreversível sem ver de qual lista ele é. O nome é o que vai
                # para os bytes — a mesma função da página pública e do documento (FR-045) —, e
                # não o rótulo de gestão: a prévia mostra o que será divulgado.
                "lista": nome_da_lista(projecao["cabecalho"]),
                # O que o público lerá, pelo modelo da própria página, e o prazo de recurso que a
                # publicação produz (270, FR-17404 a FR-17406).
                "previa": conteudo_da_conferencia.previa_publica(
                    ato, projecao, sucede, conteudo_vigente(edital), timezone.now()
                ),
                # O Processo encerrado não abre prazo de recurso novo: dito antes do clique.
                "recusa_do_prazo": recusa_do_prazo_novo(edital.processo, ato),
                "consideradas": len(projecao["situacoes"]),
                "publicabilidade": publicabilidade,
                # O ato do recorte excedente, com a frase da origem (122, FR-3904); "" nos demais.
                "frase_do_excedente": frase_do_ato(ato),
                # Quem alcança a tela da classificação. A porta dela é outra — presidência ou
                # auditoria —, e quem só publica recebe 404 lá. Oferecer o caminho a essa pessoa
                # é oferecer um beco, e foi o que a auditoria da 017 encontrou (E2E17-002).
                "pode_ver_a_classificacao": _pode_ver_a_classificacao(ator, edital),
                # **O ato sucessor não é de quem publica** (045, `FR-740`). A prévia bloqueia o ato
                # obsoleto e manda emitir o sucessor na classificação — tela que quem só publica
                # não abre, e cujo link por isso some. Sem esta frase, a pessoa recebia a instrução
                # e nenhum caminho nem a quem pedir.
                "conducao_do_sucessor": frase_do_aviso(
                    BASES_DA_GESTAO_DA_COMISSAO,
                    acao="Emitir o ato sucessor",
                    que="o emita",
                ),
                "sucede": sucede,
                "naturezas": _naturezas_oferecidas(sucede),
                "escolha_da_autoridade": _escolha_da_autoridade(edital),
                "confirmacao_da_previa": assinatura_da_previa(
                    ato=ato, publicacao_anterior=sucede, projecao=projecao
                ),
                "chave_idempotencia": uuid4().hex,
                "erro": erro,
            },
            status=status,
        )
    )


def _naturezas_oferecidas(sucede):
    """As duas desde a primeira publicação; a preliminar sai depois de uma definitiva.

    Um certame pode divulgar diretamente o resultado definitivo, e condicionar `DEFINITIVA` à
    existência de uma preliminar inventaria uma etapa que o Edital não declarou. O que se retira é
    a `PRELIMINAR` depois de uma definitiva — a ordem entre naturezas tem sentido único (D-007).
    """
    from processo_seletivo.divulgacao.domain.publicabilidade import natureza_regride

    return [
        (valor, rotulo) for valor, rotulo in Natureza.choices if not natureza_regride(sucede, valor)
    ]


@require_http_methods(["POST"])
def publicar_resultado(request, edital_id, marco_id, ato_id):
    """O ato, pelo padrão POST-redirect-GET: publicado, a tela seguinte é o histórico do marco."""
    ator, edital, _ = _edital_para_publicar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    ato = _ato_para_publicar(edital, marco_id, ato_id)
    try:
        publicacao = publicar_resultado_do_marco(
            actor=ator,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            marco_id=marco_id,
            ato_id=ato_id,
            natureza=request.POST.get("natureza", ""),
            autoridade=request.POST.get("autoridade", ""),
            confirmacao_da_previa=request.POST.get("confirmacao_da_previa", ""),
            idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
            correlation_id=getattr(request, "correlation_id", ""),
            # A declaração expressa de encerramento do prazo, exigida só na definitiva e só onde
            # não há janela computável (FR-085, FR-086). O comando decide se ela é exigida, se é
            # recusada ou se é gravada — a tela apenas a transporta.
            declaracao_de_encerramento=request.POST.get("declaracao_de_encerramento", ""),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        # **A recusa devolve o status que o contrato declara**, e não um 302. O ato não aconteceu,
        # e responder "redirecione-se" a um 409 esconde do cliente — pessoa, script ou proxy — que
        # nada foi gravado. A tela volta composta de novo, com a recusa nomeada e com a assinatura
        # recalculada, que é o que a autoridade precisa para reconfirmar.
        return _renderizar_previa(
            request, ator, edital, ato, marco_id, erro=recusa.detail, status=recusa.status
        )
    request.session["resultado_da_publicacao"] = str(publicacao.id)
    return redirect(reverse("interface:publicacoes-do-marco", args=[edital_id, marco_id]))


def _pode_ver_avisos(ator, edital):
    from processo_seletivo.avisos.application.comando import pode_consultar

    return pode_consultar(ator, edital.processo)


def _com_a_marca_do_excedente(edital, historico):
    """Cada publicação do recorte excedente marcada, com a frase da origem (122, FR-3904).

    Ela continua na lista, e como foi feita: a marca só diz que a operação de hoje não a usa. As
    versões do Edital se leem uma vez para a lista inteira.
    """
    from processo_seletivo.publicacoes.application.papel_do_recorte import versoes_do_edital

    if not historico:
        return historico
    versoes = versoes_do_edital(edital)
    for linha in historico:
        linha["fora_da_operacao"] = frase_do_ato(linha["ato"], versoes)
    return historico


def _com_a_lista_publicada(historico):
    """Cada publicação com o nome da lista que ela gravou (021, FR-045).

    A situação é por cadeia, e o marco com cotas tem uma cadeia por lista: sem o nome, a tabela
    dizia "Vigente" três vezes, e só a data distinguia as linhas. Aqui, e não no selector, porque
    só esta tela o lê (ver `lista_da_publicacao`).
    """
    for linha in historico:
        linha["lista"] = lista_da_publicacao(linha["publicacao"])
    return historico


@require_http_methods(["GET"])
def publicacoes_do_marco(request, edital_id, marco_id):
    """O que foi divulgado, quando, por quem — e o que vale hoje (FR-068).

    **Consultar é de dois; publicar é de um.** A auditoria lê esta página inteira e não age nela, e
    é por isso que a ação de publicar depende da capacidade que a rota de consulta não exige.
    """
    ator, edital, _ = _edital_para_publicar(request, edital_id, consulta=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    return marcar_como_privada(
        render(
            request,
            "interface/publicacoes_do_marco.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "marco_id": marco_id,
                "historico": _com_a_lista_publicada(
                    _com_a_marca_do_excedente(
                        edital, historico_das_publicacoes(edital=edital, marco_id=marco_id)
                    )
                ),
                # Os dois caminhos para as telas da 015 — o **ato de origem** e a **classificação
                # do marco** — condicionados à autorização de quem lê: elas têm porta própria, e
                # oferecê-las a quem receberia 404 seria oferecer um beco (FR-022).
                #
                # O da classificação era condicionado a `pode_publicar`, invocando a FR-069:
                # publicar é de um, consultar é de dois. Mas a FR-069 governa a **ação** de
                # publicar, e este link não é ação — é navegação para uma tela de leitura, cuja
                # porta é a da presidência e da auditoria. Sob a capacidade errada, ele aparecia
                # exatamente para quem cairia no 404 e sumia para quem podia lê-la (E2E17-002).
                # A ação de publicar não vive nesta página: ela é do ato, e a porta dela continua
                # sendo `resultado:publicar`.
                "pode_ver_o_ato": _pode_ver_a_classificacao(ator, edital),
                "publicada_agora": (
                    publicada_agora := request.session.pop("resultado_da_publicacao", None)
                ),
                # O bloco do marco depois de publicar (198, FR-10027): o resultado vale para o
                # marco, e o próximo passo é do marco, como depois de observar a semente.
                "proximo_nesta_lista": (
                    _proximo_nesta_lista(edital, ator, marco_id, None, todas_as_listas=True)
                    if publicada_agora
                    else None
                ),
                # "Avisar candidatos" ao lado da publicação vigente, e a linha do último aviso
                # (066, `UX-174`, `UX-175`). O aviso é gesto posterior, de outra capacidade.
                "avisos": avisos_da_interface.contexto_do_marco(ator, edital, marco_id),
            },
        )
    )


# ---------------------------------------------------------------------------
# A condução do marco (049). Uma tela por marco, com o indicador recorte × operação e quatro gestos.
#
# **As portas não se fundem aqui** (`R-7`). A tela abre para quem abre qualquer tela de recorte
# daquele marco; os gestos de ordenar, cortar e apurar passam pela porta da gestão da comissão, e o
# de publicar pela de `resultado:publicar` — quem emite o ato não ganha, por tê-lo emitido, o poder
# de divulgá-lo (017, FR-025).
# ---------------------------------------------------------------------------


def _marco_para_conduzir(request, edital_id):
    """A porta da tela do marco: classificar, auditar **ou** publicar resultado (049, `FR-830`).

    É a união das duas famílias de porta que as telas de recorte já têm, e não uma terceira: quem
    abre a ordenação, o corte ou a ocupação daquele marco abre esta; quem abre a divulgação também.
    Quem não abre nenhuma delas recebe a recusa explicada, com as bases que teriam servido — e o
    404 fica com o Edital de outra unidade, que é indistinguível do inexistente (`FR-487`).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, {}
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    pode_classificar = _pode_ver_a_classificacao(ator, edital)
    pode_publicar = ator.can("resultado:publicar")
    require_authorization_base(
        pode_classificar or pode_publicar,
        bases=(*BASES_DA_GESTAO_OU_AUDITORIA, BASE_DE_PUBLICAR_RESULTADO),
    )
    return (
        ator,
        edital,
        {
            "classificar": pode_classificar,
            "emitir": pode_gerir_comissao(ator, edital.processo) is not None,
            "publicar": pode_publicar,
        },
    )


def _marco_do_edital(edital, marco_id):
    """`(conteudo, perfil, marco)` pela norma vigente, ou 404 (`FR-813`).

    O marco que uma Retificação removeu não tem recortes a operar: os atos dele continuam nas telas
    de histórico de hoje, que o alcançam pela identidade gravada.
    """
    try:
        conteudo, perfil, marco_publicado = conducao_do_marco.marco_publicado(edital, marco_id)
    except DomainError as recusa:
        # Edital sem versão publicada: não há marco a conduzir, e o 404 é o do objeto que falta.
        raise Http404 from recusa
    if marco_publicado is None:
        raise Http404
    return conteudo, perfil, marco_publicado


def _chave_do_gesto(pedida):
    """A chave que a conferência gerou — 32 dígitos hexadecimais — ou uma nova.

    **A forma é conferida porque ela vira coluna.** A chave de cada recorte e a correlação da trilha
    são derivadas dela, e têm limite de tamanho: uma chave longa vinda de um formulário adulterado
    estourava a coluna no meio do laço, com `DataError`, que não é recusa de domínio — o gesto
    parava em 500 depois de gravar parte dos recortes, e o desfecho não chegava à tela. Uma chave
    nova perde a idempotência só de quem a adulterou; os comandos continuam recusando o que já foi
    feito.
    """
    pedida = (pedida or "").strip()
    return pedida if re.fullmatch(r"[0-9a-f]{32}", pedida) else uuid4().hex


def _chave_do_desfecho(marco_id):
    return f"desfecho_do_gesto_{marco_id}"


def _gestos_oferecidos(conteudo, perfil, marco_publicado, pode, indicador, *, definitivo):
    """Os gestos que **esta pessoa** pratica neste marco — e nenhum outro (`FR-829`).

    Ordenar não é oferecido em marco de sorteio, e cortar não é oferecido em marco sem regra
    (`FR-817`): oferecer e recusar depois do clique é a ação que sempre falha, que a `034` proibiu.

    **E nenhum gesto é oferecido onde nada falta.** O gesto só pratica o primeiro ato de cada
    recorte (`D-002`); com todos feitos — ou obsoletos, cuja sucessão é na tela do recorte —, a
    conferência diria sempre "não há recorte a praticar". O percurso de 28/09 mostrou os três
    botões ao pé de um marco completo, e cada um levava a essa mesma frase.

    **O preliminar publicado não encerra a publicação** (`FR-826`): o definitivo é outro ato, e com
    várias listas o Centro manda praticá-lo aqui. Com os recortes "feitos", o gesto sumia, e quem só
    publica ficava sem caminho até a prévia. Ele volta quando algum definitivo já pode sair.
    """
    faltam = {
        operacao
        for operacao in conducao_do_marco.OPERACOES
        if any(
            linha["celulas"][operacao]["estado"] == conducao_do_marco.FALTA
            for linha in indicador["linhas"]
        )
    }
    if definitivo:
        faltam.add(conducao_do_marco.PUBLICAR)
    gestos = []
    if pode["emitir"]:
        if not conducao_do_marco.sorteia(conteudo, perfil, marco_publicado):
            gestos.append(conducao_do_marco.ORDENAR)
        if conducao_do_marco.corta(marco_publicado):
            gestos.append(conducao_do_marco.CORTAR)
        gestos.append(conducao_do_marco.APURAR)
    if pode["publicar"]:
        gestos.append(conducao_do_marco.PUBLICAR)
    return [
        {"operacao": item, "nome": conducao_do_marco.nome_do_gesto(item, marco_publicado)}
        for item in gestos
        if item in faltam
    ]


@require_http_methods(["GET"])
def marco(request, edital_id, marco_id):
    """O indicador do marco e os gestos, sem constituir ato algum (049, `UX-091`).

    **Abrir a tela não pratica nada**, como a ordem, o corte e a ocupação: o gesto tem duas fases,
    e a primeira — a conferência — também não grava. O desfecho do último gesto aparece uma vez,
    pelo padrão POST-redirect-GET; perdida a sessão, o indicador continua dizendo o que foi feito,
    porque ele lê os atos gravados (`R-10`).
    """
    ator, edital, pode = _marco_para_conduzir(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    conteudo, perfil, marco_publicado = _marco_do_edital(edital, marco_id)
    indicador = conducao_do_marco.indicador_do_marco(
        edital,
        conteudo,
        perfil,
        marco_publicado,
        pode_classificar=pode["classificar"],
        pode_publicar=pode["publicar"],
    )
    definitivo = pode["publicar"] and conducao_do_marco.ha_definitivo_a_publicar(edital, indicador)
    gestos = _gestos_oferecidos(
        conteudo, perfil, marco_publicado, pode, indicador, definitivo=definitivo
    )
    sorteia = conducao_do_marco.sorteia(conteudo, perfil, marco_publicado)
    return marcar_como_privada(
        render(
            request,
            "interface/marco.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "perfil": perfil,
                "marco": marco_publicado,
                "sorteia": sorteia,
                "agora": _agora_na_classificacao(
                    edital, ator, conteudo, perfil, marco_publicado, indicador, gestos, sorteia
                ),
                "indicador": indicador,
                "gestos": gestos,
                "naturezas": list(Natureza.choices),
                # Já escolhida quando é a única que falta: com o preliminar em todos os recortes,
                # deixá-lo selecionado levaria a uma conferência que não tem o que praticar.
                "natureza_sugerida": (
                    Natureza.DEFINITIVA
                    if definitivo and not conducao_do_marco.falta_publicar(indicador)
                    else ""
                ),
                "escolha_da_autoridade": _escolha_da_autoridade(edital),
                # **Quem não pratica sabe a quem pedir**, pelo mecanismo único (`FR-829`; 037,
                # `FR-543a`) — e cada frase só existe para quem não tem aquele eixo.
                "conducao_para_emitir": (
                    ""
                    if pode["emitir"]
                    else frase_do_aviso(
                        BASES_DA_GESTAO_DA_COMISSAO,
                        acao="Classificar, definir o corte e as vagas desta classificação",
                        que="os pratique",
                    )
                ),
                "conducao_para_publicar": (
                    ""
                    if pode["publicar"]
                    else frase_do_aviso(
                        (BASE_DE_PUBLICAR_RESULTADO,),
                        acao="Publicar o resultado desta classificação",
                        que="o publique",
                    )
                ),
                "desfecho": request.session.pop(_chave_do_desfecho(marco_id), None),
                "erro": request.session.pop(f"erro_do_gesto_{marco_id}", None),
            },
        )
    )


def _agora_na_classificacao(
    edital,
    ator,
    conteudo,
    perfil,
    marco_publicado,
    indicador,
    gestos,
    sorteia,
    *,
    aceitaria=None,
    momento=None,
):
    """A situação e a ação da vez, pela derivação do Centro, e só a deste Perfil (267).

    `None` quando ela não responde: a tela volta à tabela e aos gestos de antes (FR-17112). A
    leitura daqui também não derruba a tela: orientação que falha não leva os atos junto.
    """
    from processo_seletivo.classificacao.domain.faixa import etapa_governada

    if indicador["nada_a_conduzir"]:
        return None
    lido = andamento.do_edital(edital, ator, perfis=[perfil["id"]], agora=momento)
    if lido is None or not lido.perfis:
        return None
    governada = etapa_governada(marco_publicado.get("cutRule"))
    nomes = {str(e.get("id")): e.get("name") or "" for e in conteudo.get("stages") or []}
    try:
        return agora_na_classificacao.ler(
            lido,
            lido.perfis[0],
            marco_publicado,
            indicador,
            gestos,
            sorteia=sorteia,
            nome_da_etapa=nomes.get(governada, ""),
            aceitaria=aceitaria
            or (
                lambda operacao: conducao_do_marco.listas_que_aceitam(
                    edital, conteudo, perfil, marco_publicado, operacao
                )
            ),
            estado_final=edital.processo.get_status_display().lower(),
            com_quem=quem_faz_o_que.leitor(edital, lido),
        )
    except Exception:  # noqa: BLE001 — a mesma razão de `andamento.do_edital`
        logger.exception("conducao_sem_orientacao", extra={"edital": str(edital.id)})
        return None


def _itens_confirmados(request, conteudo, perfil):
    """Os recortes que o formulário devolveu, **na ordem da derivação**, e os que deixaram de ser.

    Devolve `(itens, ausentes)`: os recortes do marco pedidos, cada um com a assinatura, e os
    identificadores pedidos que a derivação de agora já não conhece.

    **Só o que a conferência mostrou é praticado** (`SC-303`), e o que não é recorte do marco
    **agora** nunca é praticado. Ele não derruba o gesto: entre a conferência e o clique, uma
    Retificação pode ter retirado uma Modalidade, e o 404 do gesto inteiro deixava sem ato os
    recortes que continuavam válidos, com um "não encontrado" que não explicava nada. O ausente
    volta como recusado, com a razão. O que nem identidade é continua 404: não é recorte de marco
    nenhum, e não há recusa a nomear.
    """
    derivados = conducao_do_marco.recortes_do_marco(conteudo, perfil)
    pedidos = []
    for valor in request.POST.getlist("recorte"):
        campo = valor if valor == conducao_do_marco.AMPLA else _identidade_ou_404(valor)
        if campo not in pedidos:
            pedidos.append(campo)
    validos = {conducao_do_marco.lista_para_o_formulario(lista) for lista, _ in derivados}
    itens = [
        (lista, rotulo, request.POST.get(f"assinatura_{campo}", ""))
        for lista, rotulo in derivados
        if (campo := conducao_do_marco.lista_para_o_formulario(lista)) in pedidos
    ]
    return itens, [campo for campo in pedidos if campo not in validos]


@require_http_methods(["POST"])
def gesto_do_marco(request, edital_id, marco_id, operacao):
    """Confere o alcance e, com `confirmar`, pratica um ato por recorte (049, `FR-816` a `FR-825`).

    **Duas fases, como a emissão da ordem de hoje.** Sem `confirmar`, a resposta é a conferência:
    o alcance recorte a recorte, e nada gravado (`FR-818`). Com `confirmar`, cada recorte devolvido
    pelo formulário é praticado pelo comando de hoje, na sua transação, e o desfecho vai para a
    sessão e volta à tela do marco.

    **A porta é a do ato unitário** (`FR-829`, `R-7`): publicar pela de `resultado:publicar`, os
    outros três pela da gestão da comissão. Nenhum gesto abre por uma porta mais larga que a do ato
    que ele pratica.
    """
    if operacao not in conducao_do_marco.OPERACOES:
        raise Http404
    if operacao == conducao_do_marco.PUBLICAR:
        ator, edital, _ = _edital_para_publicar(request, edital_id)
    else:
        ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    conteudo, perfil, marco_publicado = _marco_do_edital(edital, marco_id)
    destino = reverse("interface:marco", args=[edital.id, marco_id])
    natureza = request.POST.get("natureza", "")
    autoridade = request.POST.get("autoridade", "")

    if request.POST.get("confirmar") != "1":
        try:
            itens = conducao_do_marco.alcance(
                edital,
                conteudo,
                perfil,
                marco_publicado,
                operacao,
                natureza=natureza,
                autoridade=autoridade,
            )
        except DomainError as recusa:
            request.session[f"erro_do_gesto_{marco_id}"] = recusa.detail
            return redirect(destino)
        grupos = {
            situacao: [item for item in itens if item["situacao"] == situacao]
            for situacao in (
                conducao_do_marco.PRATICAR,
                conducao_do_marco.FORA,
                conducao_do_marco.IMPEDIDO,
            )
        }
        a_praticar = grupos[conducao_do_marco.PRATICAR]
        # **O conteúdo, só aqui** (270, FR-17410): a tela da classificação pergunta o mesmo alcance
        # a cada abertura, e não o mostra.
        conteudo_da_lista = None
        if operacao == conducao_do_marco.ORDENAR:
            conteudo_da_lista = conteudo_da_conferencia.da_classificacao(edital, a_praticar)
        elif operacao == conducao_do_marco.CORTAR:
            conteudo_da_lista = quem_avanca.das_listas(a_praticar)
        elif operacao == conducao_do_marco.PUBLICAR:
            conteudo_da_lista = conteudo_da_conferencia.da_publicacao(a_praticar, vigente=conteudo)
        elif operacao == conducao_do_marco.APURAR:
            conteudo_da_lista = vagas_a_definir.das_listas(edital, a_praticar)
            for item, lista in zip(a_praticar, conteudo_da_lista["listas"], strict=True):
                item["assinatura"] = lista["assinatura"]
                item["retrato"] = vagas_a_definir.retrato(item["conta"])
        corta = operacao == conducao_do_marco.CORTAR
        esperas = _esperas_das_listas(edital, marco_id, a_praticar) if corta else []
        reingressos = _reingressos_no_corte(edital, marco_id) if corta and a_praticar else 0
        # Nas vagas, o resultado que ainda pode mudar (291); ao definir quem avança, a espera acima
        # já o diz, com a mesma regra.
        avisos_do_resultado = (
            resultado_preliminar.das_listas(
                edital,
                marco_publicado,
                [(item["lista_id"], item["rotulo"]) for item in a_praticar],
            )
            if operacao == conducao_do_marco.APURAR
            else []
        )
        return marcar_como_privada(
            render(
                request,
                "interface/marco_conferir.html",
                {
                    "processo": edital.processo,
                    "edital": edital,
                    "perfil": perfil,
                    "marco": marco_publicado,
                    "operacao": operacao,
                    "nome": conducao_do_marco.nome_do_gesto(operacao, marco_publicado),
                    "a_praticar": a_praticar,
                    "com_conteudo": conteudo_da_lista is not None,
                    "conteudo": conteudo_da_lista,
                    "governa_etapa": conducao_do_marco.avanca(marco_publicado),
                    "etapa_seguinte": _etapa_seguinte(edital, marco_publicado),
                    "fora": grupos[conducao_do_marco.FORA],
                    "impedidos": grupos[conducao_do_marco.IMPEDIDO],
                    "verbo": conducao_do_marco.verbo_da_confirmacao(
                        operacao, len(a_praticar), marco_publicado
                    ),
                    # Quantas pessoas estão em mais de uma faixa prevista (228, FR-13032).
                    # Os alertas de cada lista, com o nome dela (228, FR-13031).
                    "alertas_das_listas": [
                        {**alerta, "lista": item["rotulo"]}
                        for item in a_praticar
                        for alerta in item.get("alertas") or []
                    ],
                    # As recomendações da página de uma lista, também aqui (273, FR-17727).
                    "esperas": esperas,
                    "reingressos": reingressos,
                    "avisos_do_resultado": avisos_do_resultado,
                    # **Só quando vale para todas as listas da página** (290, FR-19608): com uma a
                    # esperar e três prontas, desaconselhar o gesto inteiro desaconselharia as três.
                    "recomenda_aguardar": bool(
                        _alcanca_todas((espera["listas"] for espera in esperas), len(a_praticar))
                        or _alcanca_todas(
                            (rotulos for aviso, rotulos in avisos_do_resultado if aviso.aguardar),
                            len(a_praticar),
                        )
                        or reingressos
                        or (
                            operacao == conducao_do_marco.APURAR
                            and (conteudo_da_lista or {}).get("esperam")
                        )
                    ),
                    "em_duas_faixas": conducao_do_marco.em_mais_de_uma_faixa(a_praticar),
                    "natureza": natureza,
                    "natureza_rotulo": dict(Natureza.choices).get(natureza, ""),
                    # Relida pelo identificador, na unidade do Edital: a de outra unidade não se
                    # mostra, e o comando a recusaria na confirmação (060, FR-1126).
                    "autoridade": unidades_selectors.autoridade_da_unidade(
                        autoridade, edital.institution_scope
                    ),
                    # **A chave nasce na conferência**, e não na confirmação: gerada a cada POST,
                    # um duplo clique seria um gesto novo, e os recortes seriam praticados de novo
                    # sob chaves novas — é a razão que o corte já registra (`R-5`).
                    "chave": uuid4().hex,
                },
            )
        )

    itens, ausentes = _itens_confirmados(request, conteudo, perfil)
    desfechos = conducao_do_marco.recortes_ausentes(ausentes) + conducao_do_marco.praticar(
        ator=ator,
        edital=edital,
        perfil=perfil,
        marco=marco_publicado,
        operacao=operacao,
        itens=itens,
        chave=_chave_do_gesto(request.POST.get("chave")),
        natureza=natureza,
        autoridade=autoridade,
        declaracao=request.POST.get("declaracao_de_encerramento", ""),
    )
    if operacao == conducao_do_marco.ORDENAR:
        _dizer_o_que_mudou(request, edital, perfil, marco_publicado, desfechos)
    elif operacao == conducao_do_marco.APURAR:
        _dizer_quem_mudou_de_vaga(request, edital, perfil, marco_publicado, desfechos)
    request.session[_chave_do_desfecho(marco_id)] = {
        "operacao": operacao,
        "nome": conducao_do_marco.nome_do_gesto(operacao, marco_publicado),
        "frase": conducao_do_marco.frase_do_desfecho(
            operacao, sum(1 for item in desfechos if item["feito"]), len(desfechos)
        ),
        "feitos": sum(1 for item in desfechos if item["feito"]),
        "recusados": sum(1 for item in desfechos if not item["feito"]),
        # **Os recusados primeiro** (`UX-093`): o que pede ação vem antes do que já está feito.
        "itens": sorted(desfechos, key=lambda item: item["feito"]),
    }
    return redirect(destino)


def _dizer_o_que_mudou(request, edital, perfil, marco, desfechos):
    """Na lista recusada porque o cálculo mudou, quem mudou e com que efeito (229, FR-13105)."""
    for item in desfechos:
        if item.get("codigo") not in mudanca_do_calculo.RECUSAS:
            continue
        lista_id = item["lista_id"]
        campo = conducao_do_marco.lista_para_o_formulario(lista_id)
        try:
            proposta = calcular_ordem(
                edital=edital, perfil_id=perfil["id"], marco_id=marco["id"], lista_id=lista_id
            )
            _, lida = conducao_do_marco.o_que_olhar(edital, proposta, lista_id)
            frase = mudanca_do_calculo.em_uma_frase(
                mudanca_do_calculo.desde_a_leitura(
                    edital,
                    request.POST.get(f"retrato_{campo}", ""),
                    proposta,
                    lida,
                    ato_vigente=ato_vigente(edital=edital, marco_id=marco["id"], lista_id=lista_id),
                )
            )
        except DomainError:
            # As outras listas já foram gravadas, e o desfecho delas ainda não está na tela:
            # explicar é acréscimo, e não pode derrubá-lo.
            continue
        item["razao"] = f"{item['razao']} {frase}".strip()


def _dizer_quem_mudou_de_vaga(request, edital, perfil, marco, desfechos):
    """Na lista recusada porque a conta mudou, quem passou a ocupar e quem deixou (277)."""
    from processo_seletivo.ocupacao.application.emissao import conferir_apuracao

    ocupacao = reverse("interface:ocupacao", args=[edital.id, marco["id"]])
    for item in desfechos:
        if item.get("codigo") != "stale_occupancy_reading":
            continue
        campo = conducao_do_marco.lista_para_o_formulario(item["lista_id"])
        try:
            conta = conferir_apuracao(
                edital=edital,
                perfil_id=perfil["id"],
                marco_id=marco["id"],
                lista_id=item["lista_id"],
            )
        except DomainError as impedimento:
            item.update(razao=impedimento.detail, conferir=False, url=ocupacao)
            continue
        lido = request.POST.get(f"retrato_{campo}", "")
        mudanca = vagas_a_definir.desde_a_leitura(edital, lido, conta)
        frase = vagas_a_definir.em_uma_frase(mudanca)
        if mudanca and mudanca["definida"]:
            # Outra pessoa a definiu no meio: não há o que conferir de novo, e a razão já diz tudo.
            item.update(razao=frase, conferir=False, url=ocupacao)
            continue
        item["razao"] = f"{item['razao']} {frase}".strip()


@require_http_methods(["GET"])
def conclusoes_preservadas(request, edital_id, etapa_id):
    """O que foi concluído e deixou de valer — íntegro, e legível por quem responde (FR-091).

    Esta página existe porque "está gravado em algum lugar" não é resposta a um recurso. A trilha
    diz que a reabertura aconteceu e quem a praticou; ela não diz — e não deve dizer — qual era a
    pontuação, o parecer e a versão que governava (FR-054). Isso vive no registro append-only do
    domínio, e é o que esta tela lê.
    """
    ator, edital, etapa, pode_gerir_a_comissao = _etapa_para_auditar(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    # **Consultar é de dois; reabrir é de um.** A auditoria lê esta página inteira e não age nela,
    # e é por isso que o formulário de reabertura depende da mesma base que a rota do ato exige — a
    # que a porta acabou de perguntar (090), e que a trilha também usa.
    inscricao = (request.GET.get("inscricao") or "").strip()
    filtro_invalido = None
    procurada = _inscricao_do_filtro(edital, inscricao) if inscricao else None
    if inscricao and procurada is None:
        filtro_invalido = "Não há inscrição com este protocolo ou identificador neste Edital."
        linhas, pagina = [], None
    else:
        encontradas, pagina = avaliacao_selectors.conclusoes_preservadas(
            edital=edital,
            etapa_id=etapa_id,
            inscricao_id=procurada,
            pagina=request.GET.get("pagina") or 1,
        )
        linhas = [
            {**linha, "rotulo": SITUACAO_DA_CONCLUSAO[linha["situacao"]]} for linha in encontradas
        ]
        # **Às cegas, no servidor** (165, FR-7056, FR-7082): quem tem parecer pendente sobre uma
        # inscrição da Etapa colegiada não recebe o dos colegas sobre ela; o que é entregue fica
        # registrado como exposição, e barra a atribuição e a reabertura.
        from processo_seletivo.avaliacoes.application import cegas

        cegas.proteger_linhas(
            linhas, subject=ator.subject, edital=edital, etapa=etapa, etapa_id=etapa_id
        )
    return marcar_como_privada(
        render(
            request,
            "interface/conclusoes.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "etapa": etapa,
                "linhas": linhas,
                "pagina": pagina,
                "inscricao_filtro": inscricao,
                "filtro_invalido": filtro_invalido,
                "pode_reabrir": pode_gerir_a_comissao,
                "pode_gerir_a_comissao": pode_gerir_a_comissao,
                "erro": request.session.pop("erro_da_reabertura", None),
                "resultado": (resultado := request.session.pop("resultado_da_reabertura", None)),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10013).
                "em_seguida": continuidade.depois_do_ato(resultado, edital, ator),
                "chave_reabertura": uuid4().hex,
            },
        )
    )


# O que aconteceu com cada conclusão preservada, dito por extenso. Preservar não é o mesmo que
# continuar valendo, e a tela que não distingue as duas coisas engana quem consulta.
SITUACAO_DA_CONCLUSAO = {
    "em_vigor": "Em vigor",
    "reaberta": "Substituída por reabertura",
    "inelegivel": "Preservada e inelegível",
}


def _inscricao_do_filtro(edital, valor):
    """O identificador da inscrição a filtrar, aceitando **protocolo** ou UUID.

    As telas exibem o protocolo — a trilha diz “inscrição 7529 — bruno” — e o filtro exigia o UUID,
    recusando exatamente o número que ela acabara de mostrar. Devolve `None` quando o texto não
    corresponde a inscrição nenhuma deste Edital, e quem chama transforma isso em aviso de
    formulário, nunca em erro de servidor.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    texto = str(valor or "").strip()
    consulta = Inscricao.objects.filter(edital=edital)
    try:
        encontrada = consulta.filter(pk=UUID(texto)).first()
    except (TypeError, ValueError):
        encontrada = consulta.filter(protocolo=texto).first()
    return str(encontrada.id) if encontrada is not None else None


def _etapa_para_auditar(request, edital_id, etapa_id):
    """A porta da consulta: presidência **ou** auditoria — nunca as duas ao mesmo tempo (FR-091).

    Exigir a conjunção reduzia a trilha ao usuário híbrido: quem preside sem o papel de auditor
    lia 403, e quem audita sem gerir o Processo lia 404. Quem responde a um recurso é um dos dois,
    e quase nunca é os dois — o que a spec concede a cada um, a porta negava a ambos.

    **A recusa deixou de ser 404 para as duas** (033, `FR-478`). O que ela protegia — não revelar
    a existência do que o ator não alcança — continua protegido, e por outro mecanismo: a consulta
    abaixo filtra por `institution_scope`, de modo que Edital de outra unidade é indistinguível de
    Edital inexistente (`FR-487`). O que o 404 fazia **a mais** era esconder do ator do mesmo
    escopo a razão de a tela não abrir, e essa parte era ruído, não proteção.

    **Devolve também se quem lê gere a comissão** (090, `FR-2064`). É o primeiro termo da porta, e
    é a mesma pergunta das portas da Alocação e da Distribuição: a trilha destas telas oferece os
    dois níveis só a quem os abre (`FR-2062`), e as Conclusões, a reabertura. Recalculá-lo na view
    custava uma consulta à presidência por tela — que a decisão 003 da `080` deixou de pagar
    aceitando, na trilha, dois links que respondiam 403 a quem só audita.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None, None, False
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    gere_a_comissao = pode_gerir_comissao(ator, edital.processo) is not None
    require_authorization_base(
        gere_a_comissao or ator.can("auditoria:consultar"), bases=BASES_DA_GESTAO_OU_AUDITORIA
    )
    try:
        etapa = etapa_vigente(edital, etapa_id)
    except DomainError:
        etapa = None
    if etapa is None:
        raise Http404
    return ator, edital, etapa, gere_a_comissao


@require_http_methods(["GET"])
def trilha_da_avaliacao(request, edital_id, etapa_id):
    """A trilha da execução do trabalho, filtrável pelas três dimensões de FR-050.

    Volumosa por natureza — duas mil atribuições e cada documento aberto —, ela nasce filtrável por
    inscrição, por avaliador e por operação. As duas primeiras não saem de `aggregate_id` nem de
    `actor_subject` sozinhos, e a razão está em T-016.
    """
    ator, edital, etapa, pode_gerir_a_comissao = _etapa_para_auditar(request, edital_id, etapa_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    operacao = (request.GET.get("operacao") or "").strip()
    inscricao = (request.GET.get("inscricao") or "").strip()
    avaliador = (request.GET.get("avaliador") or "").strip()
    # O campo é digitado, e o que a tela mostra é o protocolo — é ele que precisa funcionar aqui.
    filtro_invalido = None
    procurada = _inscricao_do_filtro(edital, inscricao) if inscricao else None
    if inscricao and procurada is None:
        filtro_invalido = "Não há inscrição com este protocolo ou identificador neste Edital."
        registros, proximo = [], None
    else:
        registros, proximo = auditoria_selectors.trilha_da_avaliacao(
            actor=ator,
            edital=edital,
            etapa_id=etapa_id,
            inscricao=procurada,
            avaliador=avaliador or None,
            cursor=request.GET.get("cursor"),
            limit=auditoria_selectors.parse_limit(request.GET.get("limit")),
            operation=operacao or None,
        )
    rotulos = avaliacao_selectors.rotulos_dos_agregados(registros)
    # Os nomes dos requisitos, para a trilha dizer qual documento foi aberto em vez do UUID dele.
    nomes_dos_requisitos = mesa_app.nomes_dos_requisitos(edital.id)
    return marcar_como_privada(
        render(
            request,
            "interface/auditoria.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "etapa": etapa,
                "da_avaliacao": True,
                "pode_gerir_a_comissao": pode_gerir_a_comissao,
                "filtro_invalido": filtro_invalido,
                "operacao_filtro": operacao,
                "inscricao_filtro": inscricao,
                "avaliador_filtro": avaliador,
                "avaliadores_da_etapa": [
                    linha["membro"]
                    for linha in avaliacao_selectors.carga_por_avaliador(
                        edital=edital, etapa_id=etapa_id
                    )
                ],
                "operacoes_da_avaliacao": [
                    (chave, OPERACOES[chave]) for chave in OPERACOES_DA_AVALIACAO
                ],
                "registros": [
                    {
                        "quando": registro.occurred_at,
                        "ator": registro.actor_subject,
                        "operacao": OPERACOES.get(registro.operation, registro.operation),
                        "agregado": AGREGADOS.get(registro.aggregate_type, registro.aggregate_type),
                        "identificador": registro.aggregate_id,
                        # A que o ato se refere, em nome de gente: sem isto a trilha dizia
                        # "Conclusão de avaliação, por joao" e escondia de qual inscrição.
                        "sobre": rotulos.get(registro.aggregate_id),
                        "permissao": registro.permission,
                        "motivo": mesa_app.motivo_legivel(registro.reason, nomes_dos_requisitos),
                    }
                    for registro in registros
                ],
                "proximo_cursor": proximo,
            },
        )
    )


@require_http_methods(["GET"])
def minhas_etapas(request):
    """A área pessoal de quem trabalha (US5 da 011), "Minhas atividades" desde a `160`.

    Não exige permissão nenhuma: para quem não tem alocação, ela é o estado vazio — e não uma
    recusa. Mostrar as Etapas alheias como bloqueadas seria dizer que existem (UX-011).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    atribuicoes = comissao_selectors.minhas_etapas(ator)
    # Quanto falta em cada Etapa: a primeira pergunta de quem trabalha, e a tela respondia só
    # depois de entrar. As contagens vêm de uma agregação só, e não de uma consulta por Etapa.
    carga = avaliacao_selectors.carga_nas_etapas(ator=ator, atribuicoes=atribuicoes)
    for item in atribuicoes:
        item["carga"] = carga.get((item["edital"].id, str(item["etapa_id"])))
    vinculos = comissao_selectors.comissoes_da_pessoa(ator)
    # O que é da pessoa entre Editais (160): a leitura recebe os vínculos, as alocações e a carga
    # que a página já leu, para que quem não preside pague o mesmo de antes (FR-6877).
    # A versão vigente uma vez por Edital presidido, nesta requisição (R-009 da `160`).
    with versao_vigente_da_requisicao():
        leitura = atividades.ler(ator, vinculos=vinculos, atribuicoes=atribuicoes, carga=carga)
    # Os filtros são só apresentação (FR-6886 da `160`, FR-9841 da `196`): valor inválido mostra
    # tudo, e nenhum responde 404. O resumo é o de antes do filtro (FR-9850).
    completa = leitura
    leitura, filtro, opcoes_de_edital, opcoes_de_papel, resumo = atividades.filtrar(
        leitura,
        request.GET.get("edital"),
        papel=request.GET.get("papel"),
        situacao=request.GET.get("situacao"),
        mostrar=request.GET.get("mostrar"),
        agrupar=request.GET.get("agrupar"),
    )
    pode_agrupar = atividades.pode_agrupar_por_edital(completa)
    return render(
        request,
        "interface/minhas_etapas.html",
        {
            "atividades": leitura,
            "completa": completa,
            # "você" no lugar do próprio nome, em "Aguardando outros responsáveis" (200), como no
            # bloco "Quem faz o quê" da `161`.
            "ator_subject": getattr(ator, "subject", ""),
            "filtro": filtro,
            "resumo": resumo,
            "secoes": atividades.secoes(leitura, filtro),
            "pode_agrupar": pode_agrupar,
            "por_edital": (
                atividades.por_edital(leitura) if pode_agrupar and filtro.agrupar else None
            ),
            "opcoes_de_edital": opcoes_de_edital,
            "opcoes_de_papel": opcoes_de_papel,
            "edital_escolhido": filtro.edital,
            # A exportação para a matrícula fica fora (Q-MA-5): dita, e com a ressalva no vazio,
            # só a quem exporta (FR-9828, FR-9838).
            "onde_encontrar": (
                (*atividades.ONDE_ENCONTRAR, atividades.FORA_DO_EXPORTADOR)
                if ator.can("matricula:exportar")
                else atividades.ONDE_ENCONTRAR
            ),
            "cobertura": atividades.COBERTURA,
            "cobertura_do_gestor": atividades.COBERTURA_DO_GESTOR,
            "nada_para_fazer": (
                atividades.NADA_PARA_FAZER_NO_QUE_COBRE
                if ator.can("matricula:exportar")
                else atividades.NADA_PARA_FAZER
            ),
            "atribuicoes": atribuicoes,
            # As Etapas com avaliação pendente ficam abertas; as concluídas e as sem inscrição
            # distribuída, recolhidas (160, revisão visual de 12/11): eram 27 cartões abertos
            # para um ato só.
            "etapas_abertas": [i for i in atribuicoes if (i["carga"] or {}).get("pendentes")],
            "etapas_recolhidas": [
                i for i in atribuicoes if not (i["carga"] or {}).get("pendentes")
            ],
            # Quanto falta em cada Etapa. Sem isto a tela listava Etapas e um botão “Abrir”, e a
            # primeira pergunta de quem trabalha — quanto falta — só era respondida entrando.
            # As comissões que a pessoa integra, com destaque para as que ela preside: sem isto,
            # quem preside não tinha rota nenhuma até a própria comissão — o acesso existia, o
            # caminho não.
            "vinculos": vinculos,
            # Presidir não atribui trabalho de avaliação, e o estado vazio precisa dizer isso a
            # quem preside — e não a quem é membro, para quem a frase seria falsa.
            "preside": any(v.funcao == "PRESIDENTE" for v in vinculos),
            # A orientação da 002 é para quem não tem nada. Mostrá-la a quem já integra uma
            # comissão mandava a pessoa pedir exatamente o que ela já tem (FR-028 da 002).
            "sem_papel_nem_atribuicao": not (
                atribuicoes or ator.permissions or ator.nos_processos or vinculos
            ),
        },
    )


# As duas visões da Mesa numa Etapa com agenda (179).
VISAO_PROGRAMACAO = "programacao"
VISAO_INSCRICOES = "inscricoes"


@require_http_methods(["GET"])
def minha_etapa(request, edital_id, etapa_id):
    """A Etapa como contexto de trabalho — e nada além disso (§27 e §50 da spec)."""
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = (
        Edital.objects.filter(pk=edital_id, institution_scope=ator.institution_scope)
        .select_related("processo")
        .first()
    )
    if edital is None:
        raise Http404
    por_alocacao = pode_atuar_na_etapa(ator, edital, etapa_id)
    por_gestao = pode_gerir_comissao(ator, edital.processo) is not None
    if not (por_alocacao or por_gestao):
        # A mesma resposta para Etapa não alocada, de outro Processo ou de outro escopo: a
        # existência não é enumerável por quem não tem acesso (FR-057).
        raise Http404
    try:
        # **O conteúdo publicado inteiro**, e não só a coleção de Etapas: é o que aquele wrapper
        # leria por dentro, a Mesa precisa das Etapas para resolver a progressão, e a condição do
        # corte da `014` precisa dos marcos que governam esta Etapa. Ler uma vez e repassar mantém
        # o custo onde estava — o orçamento de consulta desta tela é testado (013, FR-006).
        conteudo_da_mesa = conteudo_vigente(edital)
        vigentes = {UUID(str(item["id"])): item for item in conteudo_da_mesa.get("stages") or []}
    except DomainError:
        conteudo_da_mesa, vigentes = {}, {}
    etapa = vigentes.get(etapa_id)
    if etapa is None:
        raise Http404
    try:
        publicado = evento_vigente(edital, etapa.get("scheduleEventId"))
    except DomainError:
        publicado = None
    # O conteúdo publicado guarda instantes em texto ISO; a tela mostra data brasileira, como
    # todas as outras. A conversão é aqui para o template não conhecer o formato canônico.
    evento = (
        {
            "inicio": parse_datetime(publicado["startAt"]),
            "fim": parse_datetime(publicado["endAt"]) if publicado.get("endAt") else None,
        }
        if publicado
        else None
    )
    # A Mesa: **todas e somente** as inscrições atribuídas a esta pessoa nesta Etapa (FR-020). Quem
    # chegou por gestão não tem Mesa — organizar o trabalho não é executá-lo —, e a página continua
    # sendo a da Etapa, dizendo por qual atribuição o ator chegou (011, D-006). **A Programação**
    # (179, FR-8211, FR-8212, `D-005`): numa Etapa com agenda, a Mesa ganha a visão por horário, que
    # é a primeira quando a agenda está publicada. É outra ordem das mesmas Atribuições, com a mesma
    # autorização e os mesmos filtros — e não outra tela.
    agenda_da_mesa, agenda_publicada = (
        leitura_da_agenda.agenda_e_publicacao(edital, etapa_id) if por_alocacao else (None, False)
    )
    pedida = request.GET.get("visao") or ""
    visao = (
        ""
        if agenda_da_mesa is None
        else pedida
        if pedida in (VISAO_PROGRAMACAO, VISAO_INSCRICOES)
        else VISAO_PROGRAMACAO
        if agenda_publicada
        else VISAO_INSCRICOES
    )
    programacao_da_mesa = None
    if por_alocacao and visao == VISAO_PROGRAMACAO:
        linhas, pagina = None, None
        programacao_da_mesa, contagens = avaliacao_selectors.programacao_da_mesa(
            ator=ator,
            edital=edital,
            etapa_id=etapa_id,
            filtro=request.GET.get("filtro") or None,
            vigentes=vigentes,
            conteudo=conteudo_da_mesa,
            agenda=agenda_da_mesa,
            publicada=agenda_publicada,
        )
    else:
        linhas, pagina, contagens = (
            avaliacao_selectors.mesa(
                ator=ator,
                edital=edital,
                etapa_id=etapa_id,
                pagina=request.GET.get("pagina") or 1,
                filtro=request.GET.get("filtro") or None,
                vigentes=vigentes,
                conteudo=conteudo_da_mesa,
            )
            if por_alocacao
            else (None, None, None)
        )
    if por_gestao and not por_alocacao:
        # Pela gestão, a Etapa é de Processos Seletivos, como a Alocação de onde se veio (077,
        # `FR-1752`); o endereço, que é o de Minhas Etapas, diria a seção errada.
        navegacao.declarar_secao(request, "interface:lista")
    # A resposta carrega protocolo de candidato: é dado pessoal, e não fica no cache (FR-056).
    return marcar_como_privada(
        render(
            request,
            "interface/minha_etapa.html",
            {
                "edital": edital,
                "processo": edital.processo,
                "etapa": etapa,
                "evento": evento,
                "por_alocacao": por_alocacao,
                "por_gestao": por_gestao and not por_alocacao,
                "linhas": linhas,
                "pagina": pagina,
                "contagens": contagens,
                "filtro": request.GET.get("filtro") or "",
                "visao": visao,
                "agenda_publicada": agenda_publicada,
                "programacao": programacao_da_mesa,
                # O que saiu desta Mesa, e por qual ato: a revogação é imediata e silenciosa, e
                # quem perdeu o trabalho era o único sem canal para saber por quê.
                "retiradas": (
                    avaliacao_selectors.retiradas_do_avaliador(
                        ator=ator, edital=edital, etapa_id=etapa_id
                    )
                    if por_alocacao
                    else []
                ),
            },
        )
    )


@require_http_methods(["GET"])
def auditoria_da_comissao(request, processo_id):
    """A trilha da comissão deste Processo, ao lado da trilha do Edital que já existia.

    Sem esta tela a auditoria da 011 só seria verificável por consulta ao banco, e o princípio VI
    da Constituição não a consideraria entregue (D-018).
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    processo = _processo_do_ator(ator, processo_id)
    require_permission(ator, "auditoria:consultar")
    operacao = (request.GET.get("operacao") or "").strip()
    pessoa = (request.GET.get("pessoa") or "").strip()
    registros, proximo = auditoria_selectors.trilha_da_comissao(
        actor=ator,
        processo=processo,
        cursor=request.GET.get("cursor"),
        limit=auditoria_selectors.parse_limit(request.GET.get("limit")),
        operation=operacao or None,
        pessoa=pessoa or None,
    )
    return render(
        request,
        "interface/auditoria.html",
        {
            "processo": processo,
            "da_comissao": True,
            "operacao_filtro": operacao,
            "pessoa_filtro": pessoa,
            # Escolha, e não digitação: o filtro compara identificador exato, e um campo livre
            # transformaria "maria" — quando o identificador é "maria.presidente" — em "nenhum
            # ato encontrado". Falso negativo numa trilha é pior que falso positivo.
            "pessoas_da_trilha": comissao_selectors.pessoas_da_trilha(processo),
            "operacoes_da_comissao": [
                ("COMISSAO_INCLUIR_MEMBRO", OPERACOES["COMISSAO_INCLUIR_MEMBRO"]),
                ("COMISSAO_ALTERAR_FUNCAO", OPERACOES["COMISSAO_ALTERAR_FUNCAO"]),
                ("COMISSAO_REMOVER_MEMBRO", OPERACOES["COMISSAO_REMOVER_MEMBRO"]),
                ("ALOCACAO_INCLUIR", OPERACOES["ALOCACAO_INCLUIR"]),
                ("ALOCACAO_REMOVER", OPERACOES["ALOCACAO_REMOVER"]),
            ],
            "registros": [
                {
                    "quando": registro.occurred_at,
                    "ator": registro.actor_subject,
                    "operacao": OPERACOES.get(registro.operation, registro.operation),
                    "agregado": AGREGADOS.get(registro.aggregate_type, registro.aggregate_type),
                    "identificador": registro.aggregate_id,
                    "permissao": registro.permission,
                    "motivo": registro.reason,
                }
                for registro in registros
            ],
            "proximo_cursor": proximo,
        },
    )


# ---------------------------------------------------------------------------
# Os recursos (018). Julgar é ato de autoridade **própria**: a capacidade `recurso:julgar` não
# deriva de presidir a comissão, de avaliar, de consolidar, de emitir nem de publicar — e é por
# isso que estas views não passam por `comando_de_comissao` (D-005, T-005, FR-037).
# ---------------------------------------------------------------------------


@require_http_methods(["GET"])
def recursos_do_edital(request, edital_id):
    """Os recursos recebidos, para escolher qual abrir.

    **Sem consulta de impedimento por linha** (T-006): a lista mostra recursos que o ator talvez
    não possa julgar, e quem nomeia o impedimento é a tela da peça. A fundamentação também não vem
    — ela é conteúdo do juízo, e a lista serve para escolher.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    edital = obter_edital(actor=ator, edital_id=edital_id)
    if edital is None:
        raise Http404
    require_permission(ator, recursos_admitir.PERMISSAO, edital_id=edital_id)

    situacao = request.GET.get("situacao", "")
    return render(
        request,
        "interface/recursos.html",
        {
            "edital": edital,
            "recursos": recursos_selectors.recursos_do_edital(edital, situacao=situacao),
            "situacao": situacao,
            "situacoes": sorted(recursos_selectors.SITUACOES.items()),
        },
    )


def _peca_para_julgar(request, recurso_id):
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return None, None
    peca = (
        Recurso.objects.filter(pk=recurso_id)
        .select_related(
            "inscricao",
            "inscricao__edital",
            # O Processo entra no `select_related` porque a tela pergunta pela presidência dele
            # para decidir quais caminhos oferecer: sem esta linha, a pergunta custaria uma
            # consulta a mais por leitura da peça.
            "inscricao__edital__processo",
            "versao",
            "resultado_atacado",
            "resultado_atacado__avaliacao",
            "publicacao_atacada",
            "publicacao_atacada__ato",
        )
        .prefetch_related("juizos", "decisoes")
        # **Houve instrução nesta peça?** — por subconsulta, e não por `prefetch_related` (036).
        # A diferença é o orçamento: `EXISTS` viaja na mesma leitura e não custa consulta nenhuma,
        # enquanto um `prefetch` custaria uma **em toda** abertura da tela, inclusive nas que não
        # têm ato a mostrar, que são a maioria. As linhas do ato são lidas depois, e só quando esta
        # resposta é verdadeira — e aí uma leitura só, que não cresce com o número de atos.
        .annotate(
            instrucoes_praticadas=Exists(AtoDeInstrucao.objects.filter(recurso=OuterRef("pk")))
        )
        .first()
    )
    if peca is None or peca.inscricao.edital.institution_scope != ator.institution_scope:
        raise Http404
    require_permission(ator, recursos_admitir.PERMISSAO, recurso_id=recurso_id)
    return ator, peca


@require_http_methods(["GET"])
def recurso_recebido(request, recurso_id):
    """A peça, com a proveniência da FR-092 e o impedimento **antes de qualquer botão**.

    Nomear o impedimento depois do clique faria a pessoa escrever a motivação inteira para só
    então descobrir que não podia decidir (FR-042).
    """
    ator, peca = _peca_para_julgar(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)

    razao = impedimento(ator, peca)
    # **Uma pergunta, duas respostas** (036). A base da gestão da comissão decide dois blocos desta
    # tela — quais caminhos oferecer até o objeto atacado, e quem pode praticar a instrução —, e ela
    # custa uma consulta para quem não tem a permissão sistêmica. Lida aqui, uma vez, e entregue aos
    # dois: o orçamento desta tela é constante e prendido por teste.
    base = pode_gerir_comissao(ator, peca.inscricao.edital.processo)
    # **A resposta carrega a fundamentação e o protocolo de quem recorreu**, e por isso não fica no
    # cache do navegador: é o mesmo cuidado que a 013 aplicou às telas de Resultado, e a mesma razão
    # — computador compartilhado, e o botão "voltar" de quem já saiu (FR-105).
    return marcar_como_privada(
        render(
            request,
            "interface/recurso.html",
            {
                "edital": peca.inscricao.edital,
                "peca": peca,
                "resumo": recursos_selectors.resumo(peca),
                "proveniencia": recursos_selectors.proveniencia(peca),
                "impedimento": RAZOES.get(razao, ""),
                "pode_decidir": razao is None,
                "assinatura": recursos_selectors.assinatura_do_estado_da_peca(peca),
                "retorno": _retorno_do_julgamento(
                    request, ator, peca, next(iter(peca.decisoes.all()), None)
                ),
                "admissao": _retorno_da_admissao(request, ator, peca),
                **_alvo_da_correcao(peca),
                **_para_conferir_o_objeto(ator, peca, base=base),
                **_instrucao_da_peca(request, ator, peca, base=base),
            },
        )
    )


def _alvo_da_correcao(peca, digitado=None):
    """As Etapas que a decisão pode alcançar, e a forma que cada uma exige.

    **O objeto atacado e o lugar do erro são eixos distintos** (D-001). Um recurso contra a
    publicação cujo mérito é *"minha nota da Etapa 2 está errada"* corrige o `ResultadoEtapa` da
    Etapa 2 — e enquanto esta função só olhava para `resultado_atacado`, esse recurso chegava à tela
    sem alvo, e o formulário escondia as espécies `CORRECAO_FIXADA` e `REAVALIACAO_DETERMINADA`.
    Quem recorreu da divulgação por causa da própria nota não tinha, pelo canal real, como obter a
    correção que a decisão institucional prometeu.

    No ramo do Resultado há **uma** Etapa alcançável, e ela já vem escolhida. No ramo da publicação
    há as que o marco enumera, e o julgador escolhe: são elas que o ato divulgado ordena, e nenhuma
    outra.

    A tela pede **pontuação ou sentido conforme a forma que a Etapa publica**, e nunca as duas: um
    formulário que oferecesse os dois campos convidaria a preencher o errado, e a decisão nasceria
    incoerente com a própria norma que cita.
    """
    from processo_seletivo.recursos.domain.consequencia import etapa_publicada
    from processo_seletivo.resultados.models import ResultadoEtapa

    alcancaveis, etapas_do_objeto = [], []
    # A versão vigente, lida **uma vez** e só se houver o que corrigir: é por ela que o julgamento
    # calcula (a decisão cita a vigente), e por isso é ela, e não a da interposição, que decide se a
    # Etapa tem barema — uma Retificação entre as duas deixaria a tela oferecendo o campo que o
    # julgamento recusa (146).
    vigente_do_edital = None
    for etapa_id in recursos_selectors.etapas_alcancaveis(peca):
        etapa = etapa_publicada(peca.versao, etapa_id) or {}
        # **A leitura é mais larga que a correção**, e por isso esta lista é montada antes do
        # `continue` abaixo: a Etapa sem Resultado vigente não pode ser corrigida, mas continua
        # sendo o que se contesta — e é justamente ela que quem julga precisa abrir para entender
        # por que não há vigente. Nenhuma consulta nova: o nome sai do conteúdo já carregado.
        nome = etapa.get("name") or str(etapa_id)
        etapas_do_objeto.append({"etapa_id": str(etapa_id), "nome": nome})
        vigente = ResultadoEtapa.vigentes.filter(
            inscricao_id=peca.inscricao_id, etapa_id=etapa_id
        ).first()
        if vigente is None:
            # Sem Resultado vigente não há o que corrigir naquela Etapa — e oferecê-la levaria a
            # uma recusa que a tela poderia ter evitado (FR-013).
            continue
        if vigente_do_edital is None:
            vigente_do_edital = _conteudo_vigente(peca.inscricao.edital_id)
        alcancaveis.append(
            {
                "resultado": vigente,
                "etapa_id": str(etapa_id),
                "nome": nome,
                # Vazia no ramo da Ocorrência: ali não há grandeza a fixar, e a decisão declara a
                # consequência diretamente (FR-059).
                "forma": "" if vigente.forma == "" else forma_publicada(etapa),
                "sentidos": rotulos(etapa),
                # A Etapa colegiada (165, FR-7071): a reavaliação não está disponível contra ela.
                "colegiada": vigente.origem == "DELIBERACAO"
                or deliberacao_da_etapa.colegiada(etapa),
                "grupos": _grupos_do_julgamento(peca, vigente, vigente_do_edital),
                **_fichas_do_julgamento(vigente, etapa_id, digitado, vigente_do_edital),
            }
        )
    return {
        "alcancaveis": alcancaveis,
        # **Sem a espécie, e com a razão** (165, FR-7071, contrato `frases.md`): quando toda Etapa
        # alcançável é colegiada, a tela não oferece o que o comando recusaria. Com Etapas dos dois
        # tipos, a opção fica, e o comando recusa a que não cabe.
        "sem_reavaliacao": bool(alcancaveis) and all(a["colegiada"] for a in alcancaveis),
        "etapas_do_objeto": etapas_do_objeto,
        "tem_ficha": any(alvo.get("ficha_corrigir") for alvo in alcancaveis),
    }


def _grupos_do_julgamento(peca, vigente, conteudo):
    """Os grupos de prioridade que a correção admite, do declarado ao considerado (204, FR-10824).

    Vazio quando o Resultado não rebaixou o grupo: não há o que devolver, e o campo não aparece.
    """
    if vigente.grupo_comprovado_id is None:
        return []
    ordem = grupos_de_prioridade.precedencia(conteudo)
    declarado = ordem.get(str(peca.inscricao.grupo_id))
    considerado = ordem.get(str(vigente.grupo_comprovado_id))
    if declarado is None or considerado is None:
        return []
    return [
        {
            "id": str(grupo["id"]),
            "nome": grupo.get("name"),
            "nota": {declarado: "o declarado", considerado: "o considerado hoje"}.get(posicao, ""),
        }
        for posicao, grupo in enumerate(grupos_de_prioridade.do_edital(conteudo), start=1)
        if declarado <= posicao <= considerado
    ]


def _conteudo_vigente(edital_id):
    """O conteúdo da versão vigente do Edital, numa consulta só — a mesma que `effective_version`
    escolhe, sem as proveniências e sem reler a linha, que esta tela não usa. A tela do recurso tem
    orçamento de consultas, e é por ele que esta leitura não passa por `selecao_publica`.
    """
    from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada

    return (
        VersaoConsolidada.objects.filter(edital_id=edital_id, valid_from__lte=timezone.now())
        .order_by("-valid_from", "-materialized_at")
        .values_list("content", flat=True)
        .first()
    ) or {}


def _fichas_do_julgamento(vigente, etapa_id, digitado, conteudo_vigente):
    """As duas fichas da tela de julgamento numa Etapa com barema (146, FR-5226, FR-5227).

    **A do Resultado atacado**, em leitura, com o barema da versão que ele cita (D-011): é o que
    quem julga confere contra o que o candidato contesta. **A da correção**, editável, com o barema
    vigente — a decisão cita a versão vigente no julgamento, e é contra ela que o total é calculado
    —, pré-preenchida com o detalhamento atacado reconciliado: quem corrige uma parcela não digita
    as outras quatro de novo. Depois de uma recusa, o digitado volta no lugar do atacado.

    Só a Etapa com barema **na versão vigente** paga as leituras das fichas: a tela do recurso tem
    orçamento de consultas, e a Etapa sem barema não muda nada nele.
    """
    from processo_seletivo.resultados.application.selectors import detalhamento_do_resultado

    vigentes = barema.barema_da_versao(conteudo_vigente, etapa_id)
    if vigente.forma == "" or not vigentes:
        return {}
    atacado = detalhamento_do_resultado(vigente)
    versao_do_resultado = vigente.versao
    criterios_atacados = barema.barema_da_versao(versao_do_resultado, etapa_id)
    fichas = {}
    if criterios_atacados and atacado:
        fichas["ficha_atacada"] = ficha_app.ficha_do_barema(
            criterios_atacados,
            atacado,
            [],
            versao_do_resultado.content,
            total=vigente.pontuacao,
            concluida=True,
            titulo="Pontuação por critério do resultado atacado",
            chave=f"atacada-{etapa_id}",
            na_mesa=False,
        )
    base = digitado if digitado else barema.reconciliar(atacado, vigentes)
    fichas["ficha_corrigir"] = ficha_app.ficha_do_barema(
        vigentes,
        base,
        [],
        # O conteúdo vigente, e não um vazio: é dele que sai o nome do documento que comprova
        # cada critério — sem ele a linha dizia "Comprovação:" e nada mais.
        conteudo_vigente,
        titulo="Correção por critério",
        chave=f"corrigir-{etapa_id}",
        na_mesa=False,
    )
    return fichas


def _para_conferir_o_objeto(ator, peca, *, base):
    """Quais caminhos até o objeto atacado esta pessoa pode abrir.

    **A tela do recurso tinha três links, e os três eram a migalha de navegação.** Quem julga
    abria a peça e não alcançava a nota atacada, a avaliação que a produziu nem os documentos que
    o candidato entregou: cada um exigia procurar por fora, num fluxo que corre contra prazo.

    A oferta é a **mesma decisão que a view de destino toma** — a porta da Etapa é presidência ou
    auditoria (FR-091), e a dos documentos é `inscricao:consultar` (FR-072). Oferecer o que a
    outra tela recusaria devolveria 404, e 404 não explica nada a quem o recebe.

    Nenhuma consulta nova: as duas bases já estão nos vínculos lidos, e as Etapas vêm do conteúdo
    que `_alvo_da_correcao` já resolveu.

    **`base` chega pronta, e não é relida aqui** (036). A presidência do Processo custa uma consulta
    para quem não tem a permissão sistêmica, e a tela passou a precisar da mesma resposta em dois
    lugares — este bloco e o da instrução. Perguntá-la duas vezes elevava o orçamento desta tela de
    oito para nove consultas, e o teste que o prende existe justamente para que esse tipo de custo
    não entre em silêncio.
    """
    return {
        "pode_auditar_a_etapa": base is not None or ator.can("auditoria:consultar"),
        "pode_ver_a_inscricao": ator.can(CONSULTAR),
    }


def _instrucao_da_peca(request, ator, peca, *, base):
    """O que foi instruído nesta peça, e o que a tela pode oferecer sobre isso (036, US2 e US3).

    **Três estados, e não dois** (`FR-532`). O terceiro — *houve instrução, e o acesso terminou com
    a decisão* — é o que a primeira redação da spec não tinha, e é fácil de esquecer porque o código
    que o produz é o mesmo que produz o primeiro: sem ele, a tela diria *"nada foi instruído"* a
    quem viu a prova ontem, e isso é falso sobre um ato que aconteceu.

    **O parecer sai do que a porta já carregou** (`research.md` `R-3`): a avaliação do resultado
    atacado está no `select_related`, de modo que exibi-lo não custa consulta. O que esta função
    paga é a leitura das linhas do ato — uma, e só quando a subconsulta disse que há ato — e a das
    conclusões preservadas, que é o que faz a `FR-523` valer aqui como vale no portal.

    **O acesso exercido é registrado no estado aberto** (`FR-534`): saber que a prova foi anexada
    não responde quem a viu. **Um** registro por leitura da tela, descrevendo o **escopo** do que
    foi visto — o parecer e quantos documentos —, que é a forma dos dois precedentes do repositório:
    a prévia da exportação da `031` e a consulta a documento da `009`.

    **Um, e não um por item**, e a razão é o orçamento: um registro por linha faria o custo desta
    tela crescer com o número de atos de instrução, que é exatamente o que o teste de orçamento
    desta tela existe para impedir. A precisão por item continua onde ela de fato importa: na rota
    do documento, onde cada abertura é um acesso a um arquivo e rende o seu próprio registro.

    E registra-se para quem quer que esteja lendo, a autoridade inclusive, cujo acesso vem da base
    dela e não da instrução: um rastro que só cobrisse parte dos leitores responderia menos do que
    parece.
    """
    from processo_seletivo.recursos.application.instruir import (
        OPERACAO_DE_ACESSO,
        alcance_da_instrucao,
        motivo_do_acesso_a_peca,
        razao_do_encerramento,
    )

    # `atos=()` quando a subconsulta já disse que não há: é o que mantém em **zero** o custo da tela
    # sem instrução, que é a maioria delas.
    alcance = alcance_da_instrucao(peca, atos=None if peca.instrucoes_praticadas else ())
    desfecho = encerrado_o_recurso(peca)
    contexto = {
        "instrucao": alcance,
        # *"com a decisão"* ou *"com a inadmissão"*: a tela diz qual, em vez de acertar por sorte.
        "instrucao_razao_do_fim": razao_do_encerramento(peca) if alcance.encerrado else "",
        # A frase do que falta e a quem pedir, na **formulação única** que a `033` fixou (`FR-486`).
        # Escrever uma segunda aqui criaria duas maneiras de dizer a mesma coisa, e a segunda
        # divergiria na primeira palavra que alguém melhorasse.
        #
        # **É a forma de aviso, e não a de recusa** (037, `FR-543d`). Esta tela informa que não
        # houve instrução; ninguém tentou operação alguma ao chegar aqui, e a frase de recusa abria
        # com *"Esta operação depende de…"*, nomeando um ato que não aconteceu. Quando a `036`
        # nasceu havia uma forma só, e ela era a da recusa; a `037` separou as duas situações de
        # fala **sem** separar o "a quem pedir", que continua sendo o mesmo texto — é por isso que
        # trocar a chamada não cria segunda formulação, e é o que mantém a `FR-486` de pé.
        #
        # E a forma cheia traz a oração do ato (`FR-543a`): "…que a pratique" diz o que se pede, e
        # não só a quem. A `FR-532` pede *"o que falta e a quem pedir"* — as duas metades.
        "instrucao_a_quem_pedir": frase_do_aviso(
            BASES_DA_GESTAO_DA_COMISSAO, acao="A instrução", que="a pratique"
        ),
        # **O link para a tela de instrução**, e não mais o formulário (197, FR-9960): a instrução
        # tem tela própria, aberta pela base da gestão da comissão, e esta é a tela de quem julga.
        # Peça encerrada não o oferece: o comando recusaria, e um caminho que sempre recusa ensina a
        # pessoa a desconfiar da tela (`FR-013` da `018`).
        "pode_instruir": base is not None and not desfecho,
        "parecer_instruido": "",
    }
    if alcance.aberto and alcance.pareceres:
        contexto["parecer_instruido"] = _parecer_atacado(peca)
    if alcance.aberto:
        with command_context() as agora:
            record_event(
                actor=ator,
                permission=recursos_admitir.PERMISSAO,
                operation=OPERACAO_DE_ACESSO,
                aggregate=peca,
                now=agora,
                correlation_id=getattr(request, "correlation_id", ""),
                reason=motivo_do_acesso_a_peca(peca, alcance),
                # Revisão nula porque **nada mudou de estado**: é leitura, e o `Recurso` não tem nem
                # coluna de estado a informar. É o padrão da `031`, e a sentinela de `record_event`
                # existe justamente para que o nulo deliberado não caia no valor do agregado.
                new_state="",
                new_revision=None,
            )
    return contexto


def _parecer_atacado(peca):
    """O parecer que fundamenta o resultado atacado — o mesmo que o titular lê (`FR-523`).

    **A fonte é a conclusão preservada**, e não o campo corrente da Avaliação: vale o que o ato
    citou. Uma leitura, e ela só acontece quando há instrução aberta com parecer anexado — de modo
    que a tela sem instrução continua custando exatamente o que custava.
    """
    from processo_seletivo.avaliacoes.models import ConclusaoAvaliacao

    resultado = peca.resultado_atacado
    if resultado is not None and resultado.origem == "DELIBERACAO":
        # **A autoridade recursal lê todos os pareceres, com a autoria** (165, FR-7081): a
        # restrição da FR-7077 é da apresentação ao candidato, e não reduz o que ela vê.
        return "\n\n".join(
            f"Parecer de {avaliacao.identity_subject} ({avaliacao.sentido.lower()}): {texto}"
            for avaliacao, texto in recursos_selectors.textos_da_deliberacao(resultado)
            if texto
        )
    if resultado is None or resultado.avaliacao_id is None:
        return ""
    conclusoes = list(
        ConclusaoAvaliacao.objects.filter(avaliacao_id=resultado.avaliacao_id).order_by("-ordem")
    )
    return recursos_selectors.parecer_que_fundamenta(resultado, conclusoes)


def encerrado_o_recurso(peca):
    """A peça acabou — **por decisão ou por inadmissão** (`FR-529`).

    As duas encerram, e a segunda é a que a primeira redação desta feature esqueceu: juízo negativo
    é terminal, e o banco o garante.
    """
    from processo_seletivo.recursos.application.instruir import encerrado

    return encerrado(peca)


@require_http_methods(["GET"])
def documento_instruido(request, recurso_id, documento_id):
    """O documento citado, alcançado **por referência** e por causa de um ato (036, `FR-531`).

    **Não há segunda cópia**: os bytes saem do documento original que o candidato apresentou,
    conferidos contra o resumo que a inscrição gravou, exatamente como a tela de documentos da
    comissão faz. O que muda é a autorização — aqui ela não é `inscricao:consultar`, é o ato de
    instrução daquela peça.

    O nome da classe do documento **não** é escrito nesta prosa de propósito: `views.py` já conhece
    o artefato do Anexo, e há um guardião que recusa qualquer arquivo que cite os dois ao mesmo
    tempo — a comparação entre o modelo e o devolvido é juízo da banca, e não do sistema. A
    varredura é por texto e não distingue prosa de código, e é bom que não distinga: quem lê um
    arquivo que nomeia os dois não sabe, de antemão, se ele só fala ou se ele compara.

    É por isso que esta rota existe em vez de um link para a tela de documentos: aquela porta exige
    uma capacidade que quem julga não tem e que esta feature **não** amplia, e oferecer um caminho
    que devolveria 403 seria a tela oferecendo o que aquele ator não alcança.
    """
    from processo_seletivo.recursos.application.instruir import (
        OPERACAO_DE_ACESSO,
        ato_alcancado,
        motivo_do_acesso,
    )

    ator, peca = _peca_para_julgar(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    ato = ato_alcancado(peca, documento_id=documento_id)
    documento = ato.documento
    copia, calculado = copia_verificada(documento)
    if calculado != documento.content_hash:
        copia.close()
        _registrar_divergencia(ator, documento, request)
    with command_context() as agora:
        record_event(
            actor=ator,
            permission=recursos_admitir.PERMISSAO,
            operation=OPERACAO_DE_ACESSO,
            aggregate=ato,
            now=agora,
            correlation_id=getattr(request, "correlation_id", ""),
            reason=motivo_do_acesso(peca, ato),
            new_state="",
            new_revision=None,
        )
    return entregar(documento, anexo=bool(request.GET.get("baixar")), verificado=copia)


@require_http_methods(["POST"])
def admitir_recurso(request, recurso_id):
    ator, peca = _peca_para_julgar(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)

    try:
        recursos_admitir.admitir(
            actor=ator,
            recurso_id=peca.id,
            admitido=request.POST.get("admitido") == "sim",
            motivo=request.POST.get("motivo", ""),
            assinatura_do_estado=request.POST.get("assinatura", ""),
            idempotency_key=f"admitir-{peca.id}",
            correlation_id=str(peca.id),
        )
    except DomainError as recusa:
        if recusa.status == 403 and recusa.code == "forbidden":
            raise
        return _recurso_com_recusa(request, ator, peca, recusa)
    # O sinal do ato no endereço, como o julgamento (`?julgado=1`): a tela recarregava sem dizer que
    # o juízo foi gravado, nem o que vinha depois (198, FR-10001).
    return redirect(f"{reverse('interface:recurso', args=[peca.id])}?admitido=1")


def _recurso_com_recusa(request, ator, peca, recusa):
    """A recusa volta **na própria tela da peça**, e não numa página de erro.

    Quem escreveu a motivação precisa lê-la de volta junto da razão da recusa; mandá-la para uma
    página de erro obrigaria a escrever tudo de novo.
    """
    peca.refresh_from_db()
    razao = impedimento(ator, peca)
    base = pode_gerir_comissao(ator, peca.inscricao.edital.processo)
    resposta = marcar_como_privada(
        render(
            request,
            "interface/recurso.html",
            {
                "edital": peca.inscricao.edital,
                "peca": peca,
                "resumo": recursos_selectors.resumo(peca),
                "proveniencia": recursos_selectors.proveniencia(peca),
                "impedimento": RAZOES.get(razao, ""),
                "pode_decidir": razao is None,
                "assinatura": recursos_selectors.assinatura_do_estado_da_peca(peca),
                "erro": recusa.detail,
                "motivo": request.POST.get("motivo", ""),
                "motivacao": request.POST.get("motivacao", ""),
                **_alvo_da_correcao(peca, forms.ler_avaliacao(request.POST)["criterios"]),
                **_para_conferir_o_objeto(ator, peca, base=base),
                **_instrucao_da_peca(request, ator, peca, base=base),
            },
            status=recusa.status,
        )
    )
    return resposta


def _criterios_da_etapa_escolhida(dados, peca, etapa_id):
    """O detalhamento enviado, só das linhas do barema vigente da Etapa escolhida — ou `None`.

    `None` sem ficha, ou quando a Etapa não tem barema: o domínio distingue "não mandou" de "mandou
    vazio", e a correção de Etapa sem barema segue pela pontuação.
    """
    from processo_seletivo.publicacoes.application.selectors import selecao_publica

    enviados = forms.ler_avaliacao(dados)["criterios"]
    if not enviados or not etapa_id:
        return None
    da_etapa = {
        str(criterio["id"])
        for criterio in barema.barema_da_versao(
            selecao_publica(edital_id=peca.inscricao.edital_id), etapa_id
        )
    }
    escolhidos = [linha for linha in enviados if linha["criterionId"] in da_etapa]
    return escolhidos or None


def _pontuacao_digitada(bruto):
    """O que a pessoa escreveu, com a vírgula traduzida — e `None` quando ela não escreveu nada.

    Não valida: o que não for número segue para o domínio, que recusa com motivo. Validar aqui
    duplicaria a regra e deixaria a recusa dependente da porta por onde o pedido entrou.
    """
    texto = (bruto or "").strip()
    return texto.replace(",", ".") if texto else None


JULGAMENTO_JA_REGISTRADO = (
    "Já existe um julgamento registrado com outros dados. Atualize a página para consultar a "
    "decisão."
)


@require_http_methods(["POST"])
def julgar_recurso(request, recurso_id):
    """A decisão de mérito, nas quatro espécies.

    A consequência **não** vem do formulário: o julgador fixa a conclusão, e a regra publicada da
    Etapa diz o que ela produz (FR-059). Um campo `consequencia` aqui permitiria declarar
    `HABILITADA` com nota abaixo da mínima.
    """
    ator, peca = _peca_para_julgar(request, recurso_id)
    if ator is None:
        return identidade.pedir_identificacao(request)

    # A opção carrega `etapa|resultado`: a Etapa que a decisão alcança e a assinatura do Resultado
    # vigente que a tela leu para ela. Separá-los em dois campos deixaria a assinatura descolar da
    # Etapa quando o julgador trocasse a escolha.
    etapa_id, _, assinatura = request.POST.get("etapa", "").partition("|")
    try:
        recursos_julgar.julgar(
            actor=ator,
            recurso_id=peca.id,
            especie=request.POST.get("especie", ""),
            motivacao=request.POST.get("motivacao", ""),
            etapa_id=etapa_id or None,
            # A vírgula é o separador decimal do país, e é o que estas telas imprimem — "8,5000",
            # "26,00". Passá-la adiante como veio derrubava o julgamento em `InvalidOperation`:
            # traduzi-la aqui é trabalho de apresentação, e o domínio segue recebendo número.
            pontuacao=_pontuacao_digitada(request.POST.get(f"pontuacao-{etapa_id}")),
            sentido=request.POST.get(f"sentido-{etapa_id}", ""),
            # A ficha da correção na Etapa com barema (146, FR-5227): só as linhas do barema da
            # Etapa escolhida, porque a tela desenha uma ficha por Etapa alcançável.
            criterios=_criterios_da_etapa_escolhida(request.POST, peca, etapa_id),
            # O grupo de prioridade depois da correção (204), quando o contestado o rebaixou.
            grupo_id=request.POST.get(f"grupo-{etapa_id}") or None,
            assinatura_do_resultado=assinatura,
            idempotency_key=f"julgar-{peca.id}",
            correlation_id=str(peca.id),
        )
    except DomainError as recusa:
        if recusa.status == 403 and recusa.code == "forbidden":
            raise
        if recusa.code == "idempotency_conflict":
            # **Só a frase, e só nesta tela.** A chave é fixa por peça, e o conflito aqui quer dizer
            # que já há julgamento desta pessoa com outros dados — o reenvio de um formulário
            # alterado depois do sucesso. A frase do domínio fala de chave, que quem julga não vê;
            # o código e o `409` continuam os do domínio, que outros comandos compartilham.
            recusa = DomainError(recusa.code, JULGAMENTO_JA_REGISTRADO, recusa.status)
        return _recurso_com_recusa(request, ator, peca, recusa)
    # **O retorno diz o que foi gravado e quem age em seguida** (auditoria de 17/12/2026, C08). A
    # tela recarregava com "Julgado", sem mensagem e sem dizer a quem a decisão passava o Edital.
    return redirect(f"{reverse('interface:recurso', args=[peca.id])}?julgado=1")


#: O que cada espécie grava, dito no retorno do julgamento. É o que `recursos.application.julgar`
#: faz na mesma transação — e só isso: quem cumpre o que a decisão determina diz a derivação do
#: Centro, no bloco "Em seguida".
EFEITO_DA_DECISAO = {
    "INDEFERIDO": "O resultado contestado continua como estava.",
    "CORRECAO_FIXADA": (
        "O resultado corrigido substituiu o contestado, que continua registrado no histórico."
    ),
    "REAVALIACAO_DETERMINADA": (
        "Nenhum resultado mudou ainda: a decisão determina que a Etapa seja reavaliada."
    ),
    "PROVIDENCIA_A_JUSANTE": (
        "A decisão nomeia a providência, e não a executa: ela se cumpre pelo ato que alcança."
    ),
}


def _retorno_da_admissao(request, ator, peca):
    """O "Em seguida" depois do juízo de admissibilidade (198, FR-10002): instruir e decidir."""
    if not request.GET.get("admitido"):
        return None
    edital = peca.inscricao.edital
    return continuidade.em_seguida(
        edital,
        ator,
        naturezas=(andamento.RECURSO, andamento.INSTRUIR),
        frente="sobre recursos",
        lista=("aos recursos do Edital", reverse("interface:recursos", args=[edital.id])),
    )


def _retorno_do_julgamento(request, ator, peca, decisao):
    """O bloco que segue o julgamento: o gravado, o que vem depois e a volta (padrão da `139`).

    **O que vem depois é o do Centro**, e não uma frase por espécie: as providências do Edital nas
    naturezas que uma decisão de recurso move — o próprio recurso, a reavaliação, a publicação do
    resultado —, pela mesma derivação (`em_aberto`). A espécie diz o que o ato gravou; quem age em
    seguida depende do resto do Edital, que só a derivação conhece.

    Só no retorno do ato (`?julgado=1`), e não em toda abertura da peça: a tela tem orçamento de
    consultas preso por teste, e a derivação do Edital não cabe nele.
    """
    if decisao is None or not request.GET.get("julgado"):
        return None
    edital = peca.inscricao.edital
    return {
        "efeito": EFEITO_DA_DECISAO.get(decisao.especie, ""),
        # O bloco comum das telas de ato (198, FR-10015): o mesmo recorte e a mesma volta de antes.
        "em_seguida": continuidade.em_seguida(
            edital,
            ator,
            naturezas=(
                andamento.RECURSO,
                andamento.REAVALIAR,
                andamento.RESULTADO,
                andamento.PUBLICAR_ETAPA,
            ),
            frente="sobre recursos e resultados",
            lista=("aos recursos do Edital", reverse("interface:recursos", args=[edital.id])),
        ),
    }


# ---------------------------------------------------------------------------
# 021 — o sorteio público auditável
# ---------------------------------------------------------------------------


@require_http_methods(["GET"])
def sorteio(request, edital_id, marco_id):
    """O estado de cada recorte do marco, e o que falta em cada um (021, FR-062).

    **Não calcula ordem nenhuma**, e a ausência é a regra: depois de a semente ser conhecida, uma
    prévia da ordem seria o ensaio que a D-010 existe para impedir; antes dela não há o que
    calcular. O que esta tela mostra é o **universo** — quem entra, com que número — e o estado do
    compromisso.

    Um marco de sorteio com cotas tem três recortes, e cada um tem a sua relação, a sua ocorrência
    e o seu ato. Listá-los juntos é o que evita que alguém publique dois e esqueça o terceiro.
    """
    from processo_seletivo.interface import agora_no_sorteio, jornada_do_sorteio
    from processo_seletivo.sorteios.application.previa import recortes_do_marco

    ator, edital, pode_emitir = _edital_para_classificar(request, edital_id)
    if ator is None:
        return identidade.pedir_identificacao(request)
    perfil_id = _perfil_do_marco(edital, marco_id)
    try:
        estado = recortes_do_marco(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        raise
    # **A situação de cada passo é a que o Centro mostra** (142, D-001, FR-4902): a derivação da
    # `127`, lida uma vez para o Perfil do marco. Sem ela (Edital antes da publicação, ou a falha
    # que `do_edital` registra no log), os passos aparecem sem situação e a tela opera como antes.
    atual = andamento.do_edital(edital, ator, perfis=[perfil_id])
    pontos = jornada_do_sorteio.pontos_do_marco(atual, marco_id)
    recortes = _com_o_corte(edital, estado["marco"], estado["recortes"])
    for recorte in recortes:
        celulas = jornada_do_sorteio.celulas_da_lista(pontos, recorte["lista_id"])
        recorte["celula_da_relacao"] = celulas.get(andamento.RELACAO)
        recorte["celula_do_sorteio"] = celulas.get(andamento.SORTEIO)
        # O que a tela pode afirmar da divulgação: o dado, e não a frase, decide (FR-4913) — e numa
        # célula *Obsoleta* ou *Depois* ele é do ato anterior, e a tela diz a razão.
        recorte["celula_do_resultado"] = celulas.get(andamento.RESULTADO)
        recorte["divulgacao"] = jornada_do_sorteio.divulgacao(recorte["celula_do_resultado"])
        # A ordem que o ato gravou, só depois dele (D-006): não é prévia, e sem sorteio é vazia.
        recorte["ordem"] = jornada_do_sorteio.ordem_gravada(recorte["sorteio"])
    passos = jornada_do_sorteio.da_tela(pontos, recortes, conduz=pode_emitir)
    semente = passos[1].celula
    pode_publicar = ator.can("resultado:publicar")
    agora_no_sorteio.preparar(
        recortes,
        metodo=estado["metodo"],
        ocorrencia=estado["ocorrencia"],
        inscricoes_em_curso=estado["inscricoes_em_curso"],
        pode_emitir=pode_emitir,
    )
    agora = agora_no_sorteio.ler(
        recortes, passos, estado, semente=semente, conduz=pode_emitir, pode_publicar=pode_publicar
    )
    # As outras vagas da mesma extração (264, FR-16808), da leitura que já se fez.
    extracao = (atual.extracoes if atual is not None else {}).get(str(marco_id), {})
    nome = estado["marco"].get("name") or ""
    return marcar_como_privada(
        render(
            request,
            "interface/sorteio.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "perfil": estado["perfil"],
                "marco": estado["marco"],
                # Lido do Edital publicado e **exibido sem campo de edição**: quem conduz o sorteio
                # não declara o método, e alterá-lo é Retificação (D-013, FR-014).
                "metodo": estado["metodo"],
                # **Quem pode retificar vê o caminho; quem não pode, vê o encaminhamento** (026).
                #
                # A frase "alterá-lo é uma Retificação" fala a toda pessoa que abre esta tela — e
                # a presidência da comissão, que é quem mais a abre, não tem `retificacao:elaborar`.
                # Um link para ela terminaria numa tela que se anuncia somente leitura: trocar o
                # beco sem saída por um beco sinalizado não é ganho.
                "pode_retificar": ator.can("retificacao:elaborar"),
                "metodo_hash": estado["metodo_hash"],
                # A ocorrência da vez — a declarada, ou a que a regra de substituição pôs no
                # lugar dela —, é o que põe a semente à vista **antes** do ato, que é o que a
                # transmissão precisa mostrar.
                "ocorrencia": estado["ocorrencia"],
                # Em que pé o sorteio está, e o que cabe a quem o abriu (264).
                "agora": agora,
                "semente": semente,
                "vagas_da_extracao": extracao.get("vagas", 1),
                "vagas_a_congelar": extracao.get("a_congelar", []),
                # O nome do marco quase sempre já diz "Sorteio": a tela não o repete.
                "titulo_da_tela": (
                    nome if nome.lower().startswith("sorteio") else f"Sorteio — {nome}"
                ),
                # A lista que está inteira no lugar da ação não ganha cartão.
                "listas_no_cartao": [
                    r
                    for r in recortes
                    if agora.acao != agora_no_sorteio.CONGELAR
                    or r["lista_id"] not in agora.listas
                    or (r.get("corte") or {}).get("faixas")
                ],
                # **O que a fonte publica do instante da extração** (124, FR-3964): a Loteria
                # Federal publica o dia, e o 00h00 que a tela mostrava é o limite que o sistema
                # deduz — lido como hora da extração, ele afirmava o que a fonte nunca disse.
                # `None` para fonte fora do vocabulário deste ambiente, e a tela então não afirma
                # nem uma coisa nem outra.
                "fonte_publica_so_a_data": _fonte_publica_so_a_data(estado["ocorrencia"]),
                # A referência que ainda falta observar, derivada pela regra publicada. É ela que a
                # tela nomeia no botão: quem observa precisa saber o que vai buscar, e não há campo
                # para trocá-la (FR-015, FR-017).
                "proxima_referencia": estado["proxima_referencia"],
                # E as que a indisponibilidade descartou, visíveis de propósito: o descarte de
                # ocorrência é justamente o que precisa ser auditável (R-006).
                "ocorrencias_descartadas": estado["ocorrencias_descartadas"],
                # **Por que não há ocorrência da vez**, distinguindo a fonte que não publicou da
                # declaração que não pôde ser lida (035, FR-516). Sem isto a tela atribuía à fonte
                # externa uma falha da declaração, e mandava esperar por algo que não viria.
                "recusa_da_ocorrencia": estado["recusa_da_ocorrencia"],
                "ocorre_em": estado["ocorre_em"],
                # A recusa de congelar com o período correndo, anunciada antes do clique (021, US1).
                "inscricoes_em_curso": estado["inscricoes_em_curso"],
                # **E o congelamento que condena o sorteio** (102, FR-2659): congelar não se
                # desfaz, e quem congelava no dia da extração só sabia na recusa do sorteio.
                "congelar_agora_inviavel": estado["congelar_agora_inviavel"],
                # **Conferir na Caixa antes de congelar** (116, FR-3645): oferecido quando a
                # referência da vez é a declarada, numa fonte que sabe conferir. A tela não consulta
                # sozinha (FR-3644); o botão pede.
                "pode_conferir_a_referencia": _pode_conferir_a_referencia(
                    estado["metodo"], estado["proxima_referencia"]
                ),
                # **Com o estado do corte de cada um** (014, UX-029). Esta é a tela que já reúne
                # os recortes do marco; sem o corte aqui, enxergar o estado das três listas exigia
                # uma visita por lista — e num certame com cotas é justamente onde o esforço se
                # multiplica.
                "recortes": recortes,
                # Os quatro passos (142, FR-4900), sempre; sem derivação, sem situação (FR-4918).
                "passos": passos,
                # **O que mudou na `122`**, dito na tela: a Modalidade apontada como a ampla não tem
                # sorteio (FR-3895), e o que o sorteio fez nela antes fica à parte (FR-3903).
                "frase_da_modalidade_apontada": (
                    FRASE_DA_MODALIDADE_APONTADA.format(nome=estado["modalidade_apontada"])
                    if estado["modalidade_apontada"]
                    else ""
                ),
                "registros_excedentes": estado["registros_excedentes"],
                "pode_emitir": pode_emitir,
                # **Quem lê e não conduz o sorteio sabe a quem pedir** (045, `FR-740`). A tela
                # escondia todo formulário de quem não emite, e a auditoria que chegava pelo
                # `UX-004` não descobria de quem era o ato. Pelo mecanismo, como na ordenação.
                "conducao_para_emitir": (
                    ""
                    if pode_emitir
                    else frase_do_aviso(
                        BASES_DA_GESTAO_DA_COMISSAO,
                        acao="Conduzir o sorteio deste marco",
                        que="o conduza",
                    )
                ),
                # **Quem publica o resultado não é necessariamente quem conduz o sorteio**
                # (`017`, FR-025): a capacidade é própria, e oferecer o caminho a quem receberia
                # 403 seria oferecer um beco. Com ela, o passo seguinte fica **na tela em que o
                # sorteio terminou**, em vez de exigir que alguém reconstrua a navegação por cinco
                # telas com a transmissão no ar.
                "pode_publicar": pode_publicar,
                "resultado": request.session.pop("resultado_do_sorteio", None),
                "erro": request.session.pop("erro_do_sorteio", None),
                # **A chave de idempotência nasce na leitura, e viaja no formulário** — como a tela
                # da `015` já fazia. Sem ela, cada envio gerava chave nova: o duplo clique no botão
                # de sortear não era reconhecido como repetição, batia em `draw_already_constituted`
                # e pintava a tela de vermelho **depois** de o sorteio ter dado certo, ao vivo. Com
                # ela, o segundo envio devolve o desfecho do primeiro.
                "chave_idempotencia": uuid4().hex,
            },
        )
    )


# Os quatro comandos da tela do sorteio, nomeados. **O desfecho de cada um é dele**, e a faixa que
# a tela mostra tem de dizer o que aconteceu — não o que aconteceria se o comando fosse outro
# (`021`, FR-062).
#
# Antes havia uma frase só, escrita para a publicação da relação, e ela respondia aos quatro: depois
# de observar a extração a tela anunciava *"Relação publicada e congelada, com  participante"*, e
# depois de **realizar o sorteio** anunciava *"Relação publicada e congelada, com 327
# participantes"* — no minuto mais visto do certame, com a transmissão aberta. A recusa tinha o
# mesmo vício, e prefixava *"Não foi possível publicar"* uma falha da fonte externa.
RELACAO, OCORRENCIA, SORTEIO, ANULACAO = "relacao", "ocorrencia", "sorteio", "anulacao"


def _fonte_publica_so_a_data(ocorrencia):
    from processo_seletivo.sorteios.infrastructure import fontes

    if ocorrencia is None:
        return None
    return fontes.publica_so_a_data(ocorrencia.fonte)


def _pode_conferir_a_referencia(metodo, proxima_referencia):
    from processo_seletivo.sorteios.infrastructure import fontes

    if not metodo or proxima_referencia != str(metodo.get("occurrence") or ""):
        return False
    return fontes.sabe_conferir(metodo.get("source")) is True


@require_http_methods(["GET"])
def fragmento_leitura_do_sorteio(request):
    """O que o sorteio digitado vai declarar, para a tela acompanhar o preenchimento (207).

    **Não grava, não registra e não consulta a Caixa** (FR-11114). A porta é a dos demais fragmentos
    da composição: 404 fora do escopo ou com prefixo de outro formato, 403 sem permissão de compor.

    Lê do formulário, pelos leitores da gravação, e responde só com trechos fora de banda: cada um
    troca o conteúdo do seu lugar (`contracts/leitura-do-sorteio.md`).
    """
    prefixo = request.GET.get("prefixo") or ""
    if not PREFIXO_DO_METODO.fullmatch(prefixo):
        raise Http404
    edital, ator = _edital_do_fragmento(request, com_ator=True)
    if edital is None:
        raise Http404
    if not pode_compor(edital, ator):
        return HttpResponse(status=403)
    do_edital = prefixo == "edital-draw"
    metodo, escolhido, informado = leitura_do_sorteio.do_formulario(request.GET, prefixo)
    # O sorteio do Edital é o **da tela**, mesmo vazio: cair no gravado diria "diferente do deste
    # Edital" a quem acabou de apagá-lo.
    base = leitura_do_sorteio.Base(
        edital,
        eventos=eventos_do_sorteio(edital),
        comum=forms.metodo_comum_do_formulario(request.GET),
    )
    marco = None
    if not do_edital:
        perfil_id, sub = _partes_do_prefixo(prefixo)
        try:
            marco = forms.marco_do_formulario(request.GET, perfil_id, sub)
        except (ValueError, KeyError):
            marco = None
    return render(
        request,
        "interface/_leitura_do_sorteio.html",
        {
            "p": prefixo,
            "leitura": leitura_do_sorteio.ler(
                metodo,
                base=base,
                escolhido=escolhido,
                informado=informado,
                marco=None if do_edital else (marco or {}),
            ),
            "do_marco": not do_edital,
            "corte": leitura_do_sorteio.corte_no_documento(marco, base=base, perfil_id=perfil_id)
            if marco
            else [],
        },
    )


def _partes_do_prefixo(prefixo):
    """`marco-<perfil>-<n>-draw` em `(perfil, n)`; o Perfil é UUID, com hífens dentro."""
    inicio, sub = prefixo.removesuffix("-draw").rsplit("-", 1)
    return inicio.removeprefix("marco-"), sub


# O prefixo dos campos do método na composição: o do marco, `marco-<índice>-<sub>-draw`, ou o do
# comum, `edital-draw`. Outro formato não é campo de formulário nenhum, e é refletido numa resposta.
PREFIXO_DO_METODO = re.compile(r"(?:marco-[\w-]+-\d+|edital)-draw")


@require_http_methods(["GET"])
def fragmento_conferir_referencia(request):
    """Conferir na Caixa, sob demanda, o concurso que a tela mostra (116, FR-3645, D-007).

    **Não grava nada, e não é ato**: é a mesma pergunta que a submissão, a publicação e o
    congelamento fazem, feita quando alguém pede, para ver **antes** do ato irreversível (Princípio
    IV). Nenhuma renderização chama isto; só o clique (FR-3644).

    **Dois lugares, duas portas, e as duas são as da tela de origem** (negar por padrão):

    - na composição, `prefixo` diz quais campos ler — o método como está na tela, ainda não gravado
      — e a porta é a de compor (`_edital_do_fragmento` e `pode_compor`), como na duplicação;
    - na tela do sorteio, `marco` diz qual método **publicado** ler, e a porta é a da tela
      (`_edital_para_classificar`). Nada vem do formulário: o método do sorteio não se digita.

    **GET, como todos os fragmentos da composição** (R-004 da `043`), e a recusa de entrada volta
    como 404 sem consultar.
    """
    from processo_seletivo.sorteios.application import conferencia
    from processo_seletivo.sorteios.domain import conferencia as dominio
    from processo_seletivo.sorteios.domain import metodo as dominio_do_metodo
    from processo_seletivo.sorteios.infrastructure import fontes

    try:
        UUID(str(request.GET.get("edital") or ""))
    except ValueError as exc:
        raise Http404 from exc
    marco_id = request.GET.get("marco")
    if marco_id:
        try:
            UUID(str(marco_id))
        except ValueError as exc:
            raise Http404 from exc
        # Antes da porta da tela, que diria por um 403 que o Edital existe (112, FR-3517).
        ator = identidade.ator_da_sessao(request)
        if ator is not None:
            exigir_a_leitura(ator, request.GET["edital"])
        ator, edital, _ = _edital_para_classificar(request, request.GET["edital"])
        if ator is None:
            return HttpResponse(status=403)
        try:
            versao = effective_version(edital_id=edital.id)
        except DomainError as exc:
            raise Http404 from exc
        metodo = (
            dominio_do_metodo.metodo_declarado(
                versao.content, perfil_id=_perfil_do_marco(edital, marco_id), marco_id=marco_id
            )
            or {}
        )
        fonte = str(metodo.get("source") or "")
        referencia = str(metodo.get("occurrence") or "")
        ocorre_em = str(metodo.get("occurrenceAt") or "")
        ato = dominio.CONGELAMENTO
    else:
        prefixo = request.GET.get("prefixo") or ""
        if not PREFIXO_DO_METODO.fullmatch(prefixo):
            raise Http404
        edital, ator = _edital_do_fragmento(request, com_ator=True)
        if edital is None:
            raise Http404
        if not pode_compor(edital, ator):
            return HttpResponse(status=403)
        fonte = (request.GET.get(f"{prefixo}-source") or "").strip()
        # Os zeros à esquerda saem como a gravação os tira (FR-3623); nada mais se transforma.
        referencia = dominio.normalizar(request.GET.get(f"{prefixo}-occurrence") or "")
        # O instante da tela, como a gravação o leria (202, FR-10507): o campo de data e hora chega
        # sem fuso, e a conferência descarta instante sem fuso; vazio, vale o Evento escolhido.
        ocorre_em = (
            forms.instante_do_sorteio(request.GET.get(f"{prefixo}-occurrenceAt"))
            or (request.GET.get(f"{prefixo}-occurrenceEvent") or "").strip()
        )
        ato = dominio.SUBMISSAO

    # **Sem fonte escolhida, a pergunta vai à Loteria Federal** (207, FR-11155): é a Caixa do nome
    # do botão, e na tela ele vem antes das regras. A resposta diz que falta escolher a fonte.
    sem_fonte = not marco_id and not fonte
    if sem_fonte:
        fonte = REGRAS_USUAIS["source"]
    if fontes.sabe_conferir(fonte) is not True:
        contexto = {
            "classe": "informa",
            "texto": (
                f"A fonte {fonte} não é conferida antes dos atos: não há o que perguntar a ela."
            ),
        }
    elif not marco_id and not referencia:
        # O número em branco pergunta qual foi o último, que é de onde se conta (FR-11154).
        consulta = conferencia.ultimo_realizado(fonte)
        contexto = {
            "classe": "informa" if consulta.ultimo else "adverte",
            "texto": dominio.mensagem_do_ultimo(
                consulta, fonte=fonte, dia_da_semana=lambda dia: DIAS_DA_SEMANA[dia.weekday()]
            ),
        }
    else:
        alvo = conferencia.Referencia(
            fonte=fonte, referencia=referencia, caminho="", alvo="", ocorre_em=ocorre_em
        )
        agora = timezone.now()
        (item,) = conferencia.conferidas(
            [alvo], conferencia.conferir([alvo], agora=agora), agora=agora
        )
        contexto = {
            "classe": {
                dominio.IMPEDE: "impede",
                dominio.ADVERTE: "adverte",
                dominio.INFORMA: "informa",
            }[item.decisao(ato)],
            "texto": f"{item.mensagem(ato)} {item.aviso_da_data(ato)}".rstrip(),
        }
    if sem_fonte:
        contexto["texto"] += (
            f" «{nomes_do_sorteio.nome('source')}» ainda não foi escolhida, nas regras do sorteio: "
            f"a consulta foi à {fonte}."
        )
    return render(request, "interface/_conferencia_sob_demanda.html", contexto)


def _desfecho_do_sorteio(request, tipo, declarado):
    request.session["resultado_do_sorteio"] = {"tipo": tipo, **(declarado or {})}


def _com_a_lista_da_relacao(declarado):
    """O desfecho do sorteio e da anulação, com a lista da relação que o ato sorteou (142).

    A publicação da relação já trazia `listaId`; o sorteio e a anulação não, e a tela lia o campo
    ausente como a ampla: depois de sortear uma cota, "Ver a ordem sorteada" levava à ordem da
    ampla, a ampla abria, e o "Próximo nesta lista" era o da ampla (a revisão do PR #452). A lista
    vem da relação que o comando gravou, e nunca do formulário.
    """
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados

    lista_id = (
        RelacaoDeHabilitados.objects.filter(pk=(declarado or {}).get("relacao"))
        .values_list("lista_id", flat=True)
        .first()
    )
    return {**(declarado or {}), "listaId": str(lista_id) if lista_id else ""}


def _recusa_do_sorteio(request, tipo, recusa):
    request.session["erro_do_sorteio"] = {"tipo": tipo, "detalhe": recusa.detail}


@require_http_methods(["POST"])
def publicar_relacao_do_sorteio(request, edital_id, marco_id):
    """Publica — que é congelar — a relação de um recorte, e volta pela leitura (FR-001)."""
    from processo_seletivo.sorteios.application.relacao import publicar_relacao

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:sorteio", args=[edital_id, marco_id])
    lista_id = request.POST.get("lista_id") or None
    try:
        _desfecho_do_sorteio(
            request,
            RELACAO,
            {
                **publicar_relacao(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    perfil_id=_perfil_do_marco(edital, marco_id),
                    marco_id=marco_id,
                    lista_id=lista_id,
                    idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                    correlation_id=getattr(request, "correlation_id", ""),
                    motivo=request.POST.get("motivo", ""),
                ),
                # De qual recorte é a relação (126, FR-4017): a tela mostra todos os do marco.
                "listaId": lista_id or "",
            },
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        _recusa_do_sorteio(request, RELACAO, recusa)
    return redirect(destino)


@require_http_methods(["POST"])
def observar_ocorrencia_do_sorteio(request, edital_id, marco_id):
    """Busca a ocorrência declarada na fonte e a registra. **Não sorteia** (021, R-006).

    **A fonte e a ocorrência vêm do método publicado, e o formulário não as recebe.** O que a tela
    envia é a intenção de observar, e nunca *qual* ocorrência observar: escolher a extração no dia
    do sorteio seria a mesma fresta que escolher a semente. O Edital nomeia o concurso antes do
    congelamento, e `derivation` publica como ele foi escolhido a partir da data programada
    (FR-013, FR-017).
    """
    from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
    from processo_seletivo.sorteios.application.previa import recortes_do_marco

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:sorteio", args=[edital_id, marco_id])
    estado = recortes_do_marco(
        edital=edital, perfil_id=_perfil_do_marco(edital, marco_id), marco_id=marco_id
    )
    metodo = estado["metodo"] or {}
    # **A referência da vez, derivada pela regra publicada** — e não a declarada no Edital
    # (FR-015). Registrada uma indisponibilidade, é a regra que diz qual ocorrência a substitui, e
    # observar sempre a declarada travava o certame para sempre na primeira extração não publicada.
    referencia = estado["proxima_referencia"]
    if not referencia:
        request.session["erro_do_sorteio"] = {
            "tipo": OCORRENCIA,
            "detalhe": (
                "A extração declarada e todas as substitutas previstas pela regra publicada "
                "estão indisponíveis. Prosseguir exige Retificação que declare outro método."
            ),
        }
        return redirect(destino)
    try:
        _desfecho_do_sorteio(
            request,
            OCORRENCIA,
            observar_ocorrencia(
                actor=ator,
                processo_id=edital.processo_id,
                fonte=metodo.get("source", ""),
                referencia=referencia,
                idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                correlation_id=getattr(request, "correlation_id", ""),
                # O instante publicado da ocorrência: antes dele, a ausência não é definitiva.
                ocorre_em=estado["ocorre_em"],
            ),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        _recusa_do_sorteio(request, OCORRENCIA, recusa)
    return redirect(destino)


@require_http_methods(["POST"])
def realizar_sorteio(request, edital_id, marco_id):
    """Um botão só. Calcula a ordem e constitui o ato, numa transação (FR-029).

    **Não há prévia, e não há confirmação de cálculo.** O fluxo da `015` — calcular, conferir
    assinatura, confirmar, emitir — admite calcular várias vezes antes de decidir emitir, e isso,
    depois da semente, é o ensaio que a D-010 existe para impedir.
    """
    from processo_seletivo.sorteios.application.sorteio import constituir_sorteio

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:sorteio", args=[edital_id, marco_id])
    try:
        _desfecho_do_sorteio(
            request,
            SORTEIO,
            _com_a_lista_da_relacao(
                constituir_sorteio(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    relacao_id=request.POST.get("relacao_id"),
                    ocorrencia_id=request.POST.get("ocorrencia_id"),
                    idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
            ),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        _recusa_do_sorteio(request, SORTEIO, recusa)
    return redirect(destino)


@require_http_methods(["POST"])
def anular_o_sorteio(request, edital_id, marco_id):
    """Anular **é** constituir o sucessor, com motivo obrigatório (FR-052, FR-053)."""
    from processo_seletivo.sorteios.application.sorteio import anular_sorteio

    ator, edital, _ = _edital_para_classificar(request, edital_id, somente_gestao=True)
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:sorteio", args=[edital_id, marco_id])
    try:
        _desfecho_do_sorteio(
            request,
            ANULACAO,
            _com_a_lista_da_relacao(
                anular_sorteio(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    sorteio_anterior_id=request.POST.get("sorteio_anterior_id"),
                    relacao_id=request.POST.get("relacao_id"),
                    ocorrencia_id=request.POST.get("ocorrencia_id"),
                    motivo=request.POST.get("motivo", ""),
                    idempotency_key=request.POST.get("chave_idempotencia") or uuid4().hex,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
            ),
        )
    except DomainError as recusa:
        if recusa.status == 404:
            raise Http404 from recusa
        _recusa_do_sorteio(request, ANULACAO, recusa)
    return redirect(destino)


# ---------------------------------------------------------------------------
# As autoridades da unidade (060). Leitura e gestos, pela permissão do Gestor (D-005).
# ---------------------------------------------------------------------------

GRUPOS_DE_AUTORIDADES = (
    ("vigentes", "Vigentes", "Nenhuma autoridade vigente hoje: a publicação fica indisponível."),
    ("futuras", "A partir de uma data futura", "Nenhuma com vigência a começar."),
    ("encerradas", "Encerradas", "Nenhuma encerrada."),
)


def _autoridades_em_grupos(codigo, hoje):
    """As autoridades da unidade, separadas pela situação de hoje (UX-149)."""
    grupos = {chave: [] for chave, _, _ in GRUPOS_DE_AUTORIDADES}
    destino = {
        vigencia_de_autoridade.VIGENTE: "vigentes",
        vigencia_de_autoridade.FUTURA: "futuras",
        vigencia_de_autoridade.ENCERRADA: "encerradas",
    }
    for autoridade in unidades_selectors.autoridades_da_unidade(codigo):
        grupos[destino[vigencia_de_autoridade.situacao(autoridade, hoje)]].append(
            {
                "id": str(autoridade.pk),
                "rotulo": rotulo_da_autoridade(autoridade),
                "periodo": vigencia_de_autoridade.periodo(autoridade),
                "usada": autoridade.usada_em is not None,
                "cargo": autoridade.cargo,
                "nome": autoridade.nome,
                "ato_de_nomeacao": autoridade.ato_de_nomeacao,
                "inicio_iso": autoridade.inicio_vigencia.isoformat(),
            }
        )
    return [
        {"chave": chave, "titulo": titulo, "vazio": vazio, "itens": grupos[chave]}
        for chave, titulo, vazio in GRUPOS_DE_AUTORIDADES
    ]


def _praticar_na_autoridade(acao, ator, dados, chave, correlacao):
    comuns = {"actor": ator, "idempotency_key": chave, "correlation_id": correlacao}
    if acao == "cadastrar":
        return cadastrar_autoridade(
            cargo=dados["cargo"],
            nome=dados["nome"],
            ato_de_nomeacao=dados["ato_de_nomeacao"],
            inicio_vigencia=dados["inicio_vigencia"],
            **comuns,
        )
    if acao == "corrigir":
        return corrigir_autoridade(
            autoridade_id=dados["autoridade"],
            cargo=dados["cargo"],
            nome=dados["nome"],
            ato_de_nomeacao=dados["ato_de_nomeacao"],
            inicio_vigencia=dados["inicio_vigencia"],
            **comuns,
        )
    if acao == "encerrar":
        return encerrar_autoridade(
            autoridade_id=dados["autoridade"], fim_vigencia=dados["fim_vigencia"], **comuns
        )
    raise DomainError("acao_desconhecida", "Ação desconhecida.", 422)


@require_http_methods(["GET", "POST"])
def autoridades(request):
    """As autoridades que podem responder pelos atos da unidade (060, FR-1122, UX-149).

    **A recusa mora na aplicação, e a tela apenas a antecipa**, como na visão institucional: quem
    colar o endereço sem a permissão recebe a recusa que nomeia o que falta. A autoridade de outra
    unidade responde 404, indistinguível de inexistente — o comando a procura só no escopo do ator.
    """
    ator = identidade.ator_da_sessao(request)
    if ator is None:
        return identidade.pedir_identificacao(request)
    require_authorization_base(
        ator.can(GERIR_AUTORIDADES),
        bases=[base_de_permissao("gerir as autoridades da unidade")],
    )
    unidade = unidades_selectors.unidade(ator.institution_scope)
    erro = ""
    status = 200
    if request.method == "POST" and unidade is not None:
        acao = request.POST.get("acao", "")
        try:
            _praticar_na_autoridade(
                acao,
                ator,
                forms.ler_autoridade(request.POST),
                request.POST.get("chave_idempotencia") or f"ui-{uuid4().hex}",
                getattr(request, "correlation_id", ""),
            )
        except DomainError as recusa:
            if recusa.status == 404:
                raise Http404 from recusa
            erro, status = recusa.detail, recusa.status
        else:
            return redirect(f"{reverse('interface:autoridades')}?feito={acao}")
    hoje = timezone.now().astimezone(ZONA_INSTITUCIONAL).date()
    return render(
        request,
        "interface/autoridades.html",
        {
            "unidade": unidade,
            "codigo": ator.institution_scope,
            "grupos": _autoridades_em_grupos(ator.institution_scope, hoje) if unidade else [],
            "hoje_iso": hoje.isoformat(),
            "chave_idempotencia": f"ui-{uuid4().hex}",
            "erro": erro,
        },
        status=status,
    )


# Os nomes das consequências na confirmação da consolidação, no singular e no plural (164, UX-743).
# "retirada da reserva" não se pluraliza pelo filtro do template, que poria o "s" no fim.
NOMES_DAS_CONSEQUENCIAS = {
    "HABILITADA": ("habilitada", "habilitadas"),
    "RETIRADA_DA_RESERVA": ("retirada da reserva", "retiradas da reserva"),
    "ELIMINADA": ("eliminada", "eliminadas"),
}


def _reavaliacoes_mantidas(quantas):
    if not quantas:
        return []
    termo = "reavaliação encerrada" if quantas == 1 else "reavaliações encerradas"
    return [f"{quantas} {termo} com o resultado mantido"]


def _por_consequencia(contagem):
    """ "3 habilitadas, 1 retirada da reserva" — a presidência vê o efeito antes de confirmar."""
    return [
        f"{contagem[chave]} {NOMES_DAS_CONSEQUENCIAS[chave][0 if contagem[chave] == 1 else 1]}"
        for chave in NOMES_DAS_CONSEQUENCIAS
        if contagem.get(chave)
    ]


def _data_br(iso):
    ano, mes, dia = iso.split("-")
    return f"{dia}/{mes}/{ano}"


@require_http_methods(["GET", "POST"])
def validade_do_processo_seletivo(request, edital_id):
    """A validade do processo seletivo do Edital: a situação, o histórico e os dois atos (187).

    **Uma página, e não três** (`contracts/tela.md`, telas 3, 4 e 5): a situação é o que se confere
    antes de registrar o início ou prorrogar, e ver as duas coisas juntas é o que a conferência
    pede. Abrir não grava nada; o POST pratica um dos atos, com a conferência que a página mostrou.

    **A porta é a da condução** (FR-8910, FR-8928): presidência e auditoria leem; registrar e
    prorrogar exigem a base de gestão da comissão, e o comando volta a conferi-la sob a trava.
    """
    from datetime import date

    from processo_seletivo.divulgacao.application import validade as validade_app
    from processo_seletivo.divulgacao.domain import validade as conta
    from processo_seletivo.editais.domain import validade as regra_da_validade

    ator, edital, pode_agir = _edital_para_classificar(
        request, edital_id, somente_gestao=request.method == "POST"
    )
    if ator is None:
        return identidade.pedir_identificacao(request)
    destino = reverse("interface:validade-do-processo-seletivo", args=[edital.id])
    erro, digitado = None, {}
    if request.method == "POST":
        acao = request.POST.get("acao") or ""
        digitado = request.POST
        try:
            if acao in ("inicio", "corrigir"):
                bruta = (request.POST.get("ato_externo_data") or "").strip()
                try:
                    data_externa = date.fromisoformat(bruta) if bruta else None
                except ValueError:
                    data_externa = None
                # Um grupo só de opções: `pub:<id>` para um resultado definitivo, ou o ato externo.
                escolha = request.POST.get("fundamento") or ""
                publicacao_id = escolha[4:] if escolha.startswith("pub:") else None
                declarado = validade_app.registrar_inicio(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    fundamento=(validade_app.PUBLICACAO if publicacao_id else escolha or ""),
                    publicacao_id=publicacao_id,
                    ato_externo={
                        "identificacao": request.POST.get("ato_externo_identificacao"),
                        "referencia": request.POST.get("ato_externo_referencia"),
                        "data": data_externa,
                    },
                    motivo=request.POST.get("motivo") or "",
                    corrigir=acao == "corrigir",
                    idempotency_key=request.POST.get("chave") or "",
                    correlation_id=request.correlation_id,
                )
                request.session["validade_feita"] = {
                    "acao": acao,
                    "termino": _data_br(declarado["termino"]),
                }
            elif acao == "prorrogar":
                declarado = validade_app.prorrogar(
                    actor=ator,
                    processo_id=edital.processo_id,
                    edital_id=edital.id,
                    autoridade_id=request.POST.get("autoridade") or None,
                    motivo=request.POST.get("motivo") or "",
                    idempotency_key=request.POST.get("chave") or "",
                    correlation_id=request.correlation_id,
                )
                request.session["validade_feita"] = {
                    "acao": acao,
                    "numero": declarado["numero"],
                    "termino": _data_br(declarado["terminoNovo"]),
                }
            else:
                raise DomainError("acao_desconhecida", "Escolha o que registrar.", 422)
        except DomainError as recusa:
            erro = recusa.detail
        else:
            return redirect(destino)
    leitura = validade_app.situacao_da_validade(edital, timezone.now())
    situacao = leitura.situacao
    definitivas = (
        validade_app.publicacoes_definitivas(edital)
        if situacao.condicao in (conta.INICIO_PENDENTE, conta.VIGENTE)
        else []
    )
    sugerida = validade_app.sugestao(definitivas)
    regra = situacao.regra
    pode_prorrogar = (
        pode_agir
        and not leitura.cancelado
        and situacao.condicao == conta.VIGENTE
        and regra is not None
        and conta.recusa_da_prorrogacao(regra, situacao.usadas) is None
    )
    novo_termino = (
        conta.termino(situacao.inicio, regra, situacao.usadas + 1) if pode_prorrogar else None
    )
    return marcar_como_privada(
        render(
            request,
            "interface/validade_do_processo_seletivo.html",
            {
                "processo": edital.processo,
                "edital": edital,
                "leitura": leitura,
                "situacao": situacao,
                "regra": regra,
                "clausula": regra_da_validade.clausula(regra),
                "rotulo_da_prorrogacao": (
                    regra_da_validade.ROTULO_DA_PRORROGACAO.get(regra.get("extension"))
                    if regra
                    else ""
                ),
                "definitivas": validade_app.opcoes_do_inicio(definitivas, regra),
                "sugerida": sugerida,
                "pode_agir": pode_agir and not leitura.cancelado,
                "pode_prorrogar": pode_prorrogar,
                "novo_termino": novo_termino,
                "recusa_da_prorrogacao": (
                    validade_app.FRASE_DA_RECUSA.get(
                        conta.recusa_da_prorrogacao(regra, situacao.usadas)
                    )
                    if regra and situacao.condicao == conta.VIGENTE
                    else ""
                ),
                "feita_agora": (feita := request.session.pop("validade_feita", None)),
                # O que vem depois do ato, e a volta ao Edital (198, FR-10002).
                "em_seguida": continuidade.depois_do_ato(feita, edital, ator),
                "erro": erro,
                "digitado": digitado,
                "escolha_da_autoridade": _escolha_da_autoridade(edital) if pode_prorrogar else None,
                "chave": request.POST.get("chave") or f"ui-{uuid4().hex}",
                "destino": destino,
                "conta": conta,
            },
        )
    )


def _caminho_da_validade(request, edital):
    """O endereço da validade quando a recusa que voltou à tela foi por ela (187, UX-1103)."""
    from processo_seletivo.divulgacao.application.validade import (
        INICIO_NAO_REGISTRADO,
        VALIDADE_EXPIRADA,
    )

    codigo = request.session.pop("codigo_do_erro", "")
    if codigo not in (INICIO_NAO_REGISTRADO, VALIDADE_EXPIRADA):
        return ""
    return reverse("interface:validade-do-processo-seletivo", args=[edital.id])
