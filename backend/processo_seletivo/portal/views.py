"""O canal público: quem é de fora encontra a seleção, se inscreve e acompanha o que enviou.

A vitrine e o detalhe do Edital leem **exclusivamente** a versão consolidada vigente (FR-011).
Nenhuma view daqui consulta `PerfilVaga`, `ModalidadeConcorrencia` ou qualquer tabela de
elaboração: o que o candidato lê é o que foi publicado, e é isso que torna reproduzível, depois,
sob qual regra cada pessoa se inscreveu.

Este cabeçalho dizia que a situação das inscrições e o convite por vaga "ainda não" existiam. Eles
chegaram ainda na `009`, com a designação do período (`inscricoes/domain/periodo.py`), e o texto
ficou negando o que o módulo faz. Desde então ele passou a hospedar também o acesso sem senha, a
inscrição, o acompanhamento, o recurso e a situação pública do Edital — cada um documentado na
própria view.
"""

import copy
import datetime
import json
import logging
from contextlib import nullcontext
from dataclasses import dataclass
from hashlib import sha256
from urllib.parse import urlencode, urlparse
from zoneinfo import ZoneInfo

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import Resolver404, resolve, reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods

from processo_seletivo.apoio.application import tentativas
from processo_seletivo.apoio.domain import nomes as atos
from processo_seletivo.comissoes.domain.etapas import conteudo_vigente
from processo_seletivo.divulgacao.application.etapas import eventos_sem_ato
from processo_seletivo.divulgacao.application.selectors import (
    anteriores_da_cadeia,
    documento_do_resultado,
    historico_publico_do_edital,
    historico_publico_dos_editais,
    situacoes_do_candidato,
    vigente_do_marco,
)
from processo_seletivo.divulgacao.application.selectors import (
    publicacao_por_id as publicacao_de_resultado,
)
from processo_seletivo.divulgacao.domain import vocabulario_dos_atos
from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista, partes_por_grupo
from processo_seletivo.editais.domain import cadastro_de_reserva
from processo_seletivo.editais.domain import contato as contato_do_edital
from processo_seletivo.editais.domain import fatos as tipos_de_dado
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.editais.domain import residencia as pergunta_do_municipio
from processo_seletivo.editais.domain.alcance import explicacao_da_modalidade
from processo_seletivo.editais.domain.documentos import (
    NA_CONVOCACAO,
    NA_INSCRICAO,
    OBRIGATORIO,
    aplicaveis,
    modelo_do_requisito,
    nome_com_a_condicao,
)
from processo_seletivo.identidade.application import associacao
from processo_seletivo.identidade.application import credenciais as nucleo_da_identidade
from processo_seletivo.identidade.application import desafio as desafio_de_acesso
from processo_seletivo.identidade.application import nome_social as nome_social_da_conta
from processo_seletivo.identidade.application import recuperacao as recuperacao_de_acesso
from processo_seletivo.identidade.application.endereco import enderecos_da_conta
from processo_seletivo.identidade.application.mensagem import (
    avisar_mudanca_de_credencial,
    enviar_codigo,
)
from processo_seletivo.identidade.domain import codigo as codigo_de_acesso
from processo_seletivo.identidade.domain.enderecos import canonizar, endereco_aceitavel
from processo_seletivo.identidade.models import (
    VALIDADE_EM_MINUTOS,
    DesafioDeAcesso,
    RecuperacaoDeAcesso,
)
from processo_seletivo.inscricoes.application import confirmacao
from processo_seletivo.inscricoes.application.lista_exigida import lista_exigida
from processo_seletivo.inscricoes.application.rascunho import (
    FALTA_ESCOLHER_O_GRUPO,
    NOME_DA_AMPLA,
    abrir_inscricao,
    anexar_documento,
    ator_do_candidato,
    descartes_por_mudanca_de_modalidade,
    gravar_dados,
    modalidades_publicadas,
    nome_da_modalidade,
    oferece_a_ampla_sem_modalidade,
    remover_documento,
    requisitos_da_inscricao,
    telefone_de_partida,
)
from processo_seletivo.inscricoes.application.rascunho import (
    guardar_campos as guardar_os_campos,
)
from processo_seletivo.inscricoes.application.submissao import (
    documentos_que_a_retificacao_invalida,
    edital_foi_retificado,
    enviar_inscricao,
    falta_dizer_onde_mora,
    o_que_se_confere,
    outras_enviadas_no_edital,
    pendencias_dos_fatos,
    pendencias_para_enviar,
    reconhecer_versao,
    teto_atingido,
)
from processo_seletivo.inscricoes.application.suspensao import (
    suspensao_aberta,
    suspensoes_abertas,
)
from processo_seletivo.inscricoes.domain import fatos as fatos_do_edital
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.domain.autenticidade import codigo_de_verificacao
from processo_seletivo.inscricoes.domain.periodo import (
    ABERTO,
    edital_recebe_inscricoes,
    periodo_de_inscricoes,
    recebe_inscricoes,
)
from processo_seletivo.inscricoes.domain.pessoais import (
    formatar_cpf,
    formatar_data,
    formatar_telefone,
    ler_data_de_nascimento,
    limites_da_data_de_nascimento,
    telefone_serve_para_enviar,
    telefone_valido,
)
from processo_seletivo.inscricoes.domain.titularidade import exigir_titularidade
from processo_seletivo.inscricoes.infrastructure import comprovante_pdf
from processo_seletivo.inscricoes.models import ENVIADAS, DocumentoSubmetido, Inscricao
from processo_seletivo.jornada_de_inscricao import coleta as jornada
from processo_seletivo.portal import assistente as assistente_do_edital
from processo_seletivo.portal import atendimento as atendimento_da_convocacao
from processo_seletivo.portal import (
    canal_da_conta,
    leitura,
    obrigacoes,
    passo_da_etapa,
    requerimento_na_jornada,
)
from processo_seletivo.portal import desfecho as desfecho_em_frases
from processo_seletivo.portal import identidade as identidade_do_candidato
from processo_seletivo.portal import requerimento as formulario_do_requerimento
from processo_seletivo.portal import requerimento_em_partes as partes_do_requerimento
from processo_seletivo.portal import situacao as situacao_da_inscricao
from processo_seletivo.portal.arquivos import entregar_ao_titular
from processo_seletivo.processos.application.selectors import desfechos
from processo_seletivo.processos.domain.finalizacao import PROCESSO_FINAL
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application import atendimento as atendimento_do_edital
from processo_seletivo.publicacoes.application import selectors
from processo_seletivo.publicacoes.infrastructure.pdf import teto_de_inscricoes
from processo_seletivo.recursos.application.interpor import objetos_recorriveis
from processo_seletivo.recursos.application.selectors import (
    conteudo_citado,
    edital_nega_recurso,
    janela_da_publicacao_divulgada,
    pareceres_do_titular,
    recursos_do_titular,
)
from processo_seletivo.requerimentos.application import exigencia as exigencia_do_requerimento
from processo_seletivo.requerimentos.application import preencher as preencher_requerimento
from processo_seletivo.requerimentos.application import selectors as leitura_do_requerimento
from processo_seletivo.requerimentos.domain import declaracao as declarado_no_requerimento
from processo_seletivo.requerimentos.domain import (
    disponibilidade as disponibilidade_do_requerimento,
)
from processo_seletivo.requerimentos.domain import endereco as endereco_de_referencia
from processo_seletivo.requerimentos.domain import menoridade as menoridade_do_requerimento
from processo_seletivo.requerimentos.domain import nomes as requerimento_nomes
from processo_seletivo.requerimentos.domain import rotulos as rotulos_do_requerimento
from processo_seletivo.requerimentos.models import RequerimentoDeMatricula
from processo_seletivo.resultados.application.selectors import resultados_visiveis
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.arquivos import tamanho_legivel
from processo_seletivo.shared.http import marcar_como_privada, resposta_privada
from processo_seletivo.shared.leitura_unica import leitura_unica
from processo_seletivo.shared.municipios import estados as estados_do_brasil
from processo_seletivo.shared.nome_social import linhas_do_nome
from processo_seletivo.shared.texto import nome_na_publicacao
from processo_seletivo.sorteios.application.selectors import sorteios_do_edital
from processo_seletivo.unidades.application import identificacao

# O limite da coluna, aplicado antes de a gravação chegar ao banco.
LIMITE_DO_TELEFONE = 30
# As duas recusas do telefone na tela da inscrição (206, UX-2702). Nenhuma oferece "deixe em
# branco": desde a `206` o envio o exige. `telefone.js` repete as duas, palavra por palavra.
RECUSA_DO_TELEFONE_AUSENTE = "Informe seu telefone com DDD, como (27) 99999-0000."
RECUSA_DO_TELEFONE_INVALIDO = "Confira o telefone: informe o DDD e o número, como (27) 99999-0000."

# A mesma tradução que o documento publicado usa, e pelo mesmo motivo: `UNLIMITED` é forma
# interna, e forma interna não é o que se lê numa página de oportunidade.
RESERVA = {
    "NONE": "",
    "LIMITED": "com cadastro reserva",
    "UNLIMITED": "com cadastro reserva ilimitado",
}


#: "A suspensão não foi lida ainda": `_selecao` a lê. `None` quer dizer "lida, e não há".
_LER = object()


def _selecao(versao, agora=None, *, suspensao=_LER):
    """O que a página precisa saber, tirado do conteúdo publicado e de mais nada.

    `agora` é o instante da leitura inteira, quando quem chama já o fixou (047): o período dito
    aqui e o cronograma, o prazo e o próximo Evento ditos pela página precisam ser julgados no
    mesmo instante, ou discordam entre si na fronteira de um Evento.

    A unidade vem do Edital porque escopo institucional é identificação do ato, não conteúdo
    normativo — não está no snapshot e não deveria estar.
    """
    conteudo = versao.content
    # **A suspensão das inscrições** (194, FR-9622): lida aqui quando quem chama não a trouxe — a
    # vitrine a traz em lote, para não pagar uma consulta por cartão.
    if suspensao is _LER:
        suspensao = suspensao_aberta(versao.edital_id)
    return {
        "edital_id": versao.edital_id,
        "suspensao": suspensao,
        "periodo": periodo_de_inscricoes(conteudo, agora or timezone.now(), suspensao=suspensao),
        "processo_codigo": conteudo.get("processoCode", ""),
        "processo_titulo": conteudo.get("processoTitle", ""),
        "unidade": versao.edital.institution_scope.upper(),
        "numero": conteudo.get("number", ""),
        "ano": conteudo.get("year", ""),
        "titulo": conteudo.get("title", ""),
        "descricao": conteudo.get("description", ""),
        "publicacao_id": versao.source_publication_id,
        "anexos": _anexos(conteudo),
    }


def _anexos(conteudo):
    """Os Anexos vigentes, na ordem editorial, **todos** (020, FR-039, FR-039a).

    Sem filtro por Perfil ou modalidade: o Anexo é conteúdo do Edital e não tem Perfil próprio — e
    filtrar por vínculo sumiria com o anexo que requisito nenhum aponta, que é legítimo. A
    filtragem útil acontece onde importa, no fluxo de inscrição, onde o candidato vê o modelo do
    requisito dele.
    """
    return [
        {"rotulo": anexo.get("label", ""), "artefato_id": anexo.get("artifactId")}
        for anexo in sorted(
            conteudo.get("attachments") or [], key=lambda item: item.get("order", 0)
        )
        if anexo.get("artifactId")
    ]


ETAPAS = ("Seus dados e documentos", "Revisão", "Comprovante")


def etapas_ate(atual: int) -> list[dict]:
    """Onde a pessoa está, e quanto falta (L3 da auditoria de percurso).

    Três, e não cinco: a identificação já passou quando esta lista aparece, e os documentos
    acontecem **dentro** da primeira etapa — anunciá-los como etapa própria prometeria uma tela
    que não existe.
    """
    return [
        {
            "nome": nome,
            "estado": "concluida" if indice < atual else "atual" if indice == atual else "pendente",
        }
        for indice, nome in enumerate(ETAPAS)
    ]


def _perfil(perfil, conteudo):
    vagas = perfil.get("immediateVacancies") or 0
    return {
        "codigo": perfil.get("code", ""),
        "nome": perfil.get("name", ""),
        "descricao": perfil.get("description", ""),
        "localidade": perfil.get("locality", ""),
        "vagas": vagas,
        "reserva": RESERVA.get(perfil.get("reserveType"), ""),
        "requisitos": perfil.get("requirements") or [],
        # **O que a vaga é, e não só o que ela exige** (024, FR-134). Os três estavam no conteúdo
        # publicado desde a `007` e não apareciam em tela nenhuma do portal: quem decidia entre
        # duas vagas sabia o título que precisava ter e não sabia o que ia fazer, por quantas horas
        # nem por quanto. Os três são sempre presentes no snapshot, com `""` quando não declarados
        # — e `""` faz a linha sumir, porque "não informado" afirmaria uma omissão do Edital
        # (FR-135).
        "atribuicoes": (perfil.get("duties") or "").strip(),
        "carga_horaria": (perfil.get("workload") or "").strip(),
        "remuneracao": (perfil.get("compensation") or "").strip(),
        "oferta": _oferta(vagas, perfil.get("reserveType"), perfil),
        # A ampla sem Modalidade entra na lista pelo mesmo critério que a inscrição a oferece
        # (FR-039): anunciar só a cota diria ao não-cotista que a vaga não é para ele.
        "modalidades": [
            modalidade["nome"] for modalidade in _modalidades_ofertadas(conteudo, perfil)
        ],
    }


def _oferta(vagas, tipo_de_reserva, perfil):
    """O que está sendo oferecido, na leitura de quem decide (024, FR-136, D-007).

    Um Perfil com zero vagas imediatas e cadastro reserva é oportunidade legítima e frequente — e a
    tela punha o **zero** em corpo 28, com a reserva de legenda embaixo. A leitura que sobrava era
    de ausência: "0 vagas imediatas, com cadastro reserva ilimitado" parece contradição, e quem lê
    rápido fecha a página.

    Devolve `None` quando há vaga imediata: aí o número **é** a notícia, e a tela continua como
    estava. Devolve o par (título, detalhe) quando não há — a oferta passa a ser o que salta, e o
    zero continua dito em posição secundária.

    Nada aqui muda o **fato**. `UNLIMITED` continua `UNLIMITED`, e o documento publicado continua
    dizendo o que disse no dia em que foi publicado (T-010).
    """
    if vagas or not RESERVA.get(tipo_de_reserva):
        return None
    # `is not None`, e não veracidade: o domínio aceita `reserveLimit = 0` — `perfis.py` só recusa
    # limite **negativo** —, e zero é limite declarado. Testado por veracidade, ele caía no ramo do
    # ilimitado e a tela dizia "sem limite declarado" sobre um Edital que declarou o limite.
    # **O número é o da regra única** (162, FR-6945): o digitado no Perfil publicado antes, e o do
    # corte nos demais — por lista, quando o Perfil tem Modalidade.
    cadastro = cadastro_de_reserva.do_perfil(perfil)
    numero = cadastro.numero_mostrado()
    if tipo_de_reserva == "LIMITED" and numero is not None:
        plural = "" if numero == 1 else "s"
        em_cada = (
            " em cada lista de concorrência"
            if cadastro.com_modalidade and not cadastro.legado
            else ""
        )
        detalhe = f"até {numero} classificado{plural}{em_cada}, para convocação futura"
    elif tipo_de_reserva == "LIMITED" and cadastro.por_lista:
        detalhe = (
            f"até {cadastro_de_reserva.frase_das_listas(cadastro.por_lista)}, "
            "para convocação futura"
        )
    else:
        detalhe = "sem limite declarado, para convocação futura"
    return {"titulo": "Cadastro reserva", "detalhe": detalhe}


class DocumentoAnunciado(str):
    """O nome do documento como a página o anuncia, sabendo se é obrigatório (132, FR-4514).

    É o nome, e continua sendo — quem compara, procura ou imprime a lista lê o texto de sempre. O
    que ele acrescenta é a obrigatoriedade, para a página marcar o facultativo e contar só os
    obrigatórios: sem ela, "Currículo" e "Documento de identificação" eram a mesma coisa para quem
    lê antes de se inscrever.

    O construtor recebe o **nome**, como o de `str`, e não o requisito: a cópia e o `pickle` de um
    `str` derivado reconstroem o objeto chamando `cls(texto)`, e um construtor que esperasse o
    dicionário quebrava ali (revisão do PR #429). Do requisito se parte por `do_requisito`.
    """

    obrigatorio: bool

    def __new__(cls, nome, obrigatorio=True):
        anunciado = super().__new__(cls, nome)
        anunciado.obrigatorio = obrigatorio
        return anunciado

    @classmethod
    def do_requisito(cls, requisito):
        return cls(nome_com_a_condicao(requisito), bool(requisito.get("required", True)))


def _anunciados_do_momento(conteudo, perfil, *, momento):
    """O que vale para todos no Perfil, e o que cada modalidade acrescenta, num momento só."""
    perfil_id = str(perfil.get("id"))
    sempre = aplicaveis(conteudo, profile_id=perfil_id, modality_id=None, momento=momento)
    nomes_de_sempre = {str(item.get("id")) for item in sempre}
    por_modalidade = []
    for modalidade in perfil.get("competitionModalities") or []:
        com_ela = [
            DocumentoAnunciado.do_requisito(item)
            for item in aplicaveis(
                conteudo,
                profile_id=perfil_id,
                modality_id=str(modalidade.get("id")),
                momento=momento,
            )
            if str(item.get("id")) not in nomes_de_sempre
        ]
        if com_ela:
            por_modalidade.append({"modalidade": modalidade.get("name", ""), "documentos": com_ela})
    # O nome leva a condição de exigência, como o PDF (131, FR-4454): quem lê antes de se inscrever
    # sabe que o documento só será pedido no caso que o Edital diz.
    return [DocumentoAnunciado.do_requisito(item) for item in sempre], por_modalidade


def _documentos_anunciados(conteudo, perfil):
    """O que será pedido, dito **antes** da identificação (L7 da auditoria de percurso).

    A página pública listava requisitos de titulação e nada sobre arquivos: para descobrir que
    precisaria do diploma digitalizado, a pessoa tinha de se identificar e abrir uma inscrição.
    Quem lê no ônibus e não tem os arquivos à mão desiste no meio — e volta, se souber o que
    preparar.

    A modalidade ainda não foi escolhida, então a lista se divide: o que vale para todo mundo
    naquele Perfil, e o que cada modalidade acrescenta. É a mesma função de aplicabilidade que
    decide o que a inscrição pede — três leituras da mesma regra, e não três interpretações.
    """
    sempre, por_modalidade = _anunciados_do_momento(conteudo, perfil, momento=NA_INSCRICAO)
    # **E o que só a convocação pede** (115): quem lê antes de se inscrever precisa saber que, se
    # for convocado, vai apresentar mais estes — como o Edital diz em "Documentos exigidos na
    # convocação". Ditos à parte, porque não contam para a inscrição. **Com a mesma divisão por
    # modalidade**: a comprovação de renda das cotas é pedida na matrícula, e só a quem concorre
    # nelas — lida só sem modalidade, ela sumia do anúncio (revisão do #369).
    na_convocacao, na_convocacao_por_modalidade = _anunciados_do_momento(
        conteudo, perfil, momento=NA_CONVOCACAO
    )
    return {
        "sempre": sempre,
        "por_modalidade": por_modalidade,
        "na_convocacao": na_convocacao,
        "na_convocacao_por_modalidade": na_convocacao_por_modalidade,
        # **Quantos são**, para o resumo dizer isso antes de a pessoa abrir. Um triângulo com
        # “Documentos que serão pedidos” parece enfeite; um número é informação — e é o que decide
        # se dá para se inscrever agora ou se é preciso preparar.
        #
        # **Só os obrigatórios a todos do Perfil na inscrição** (132, FR-4513, D-007; decisão do
        # usuário de 07/11/2026). A conta somava o facultativo e o que só uma modalidade pede, e
        # quem lia "4 documentos" tomava a soma por sua. O resto continua na lista, com as marcas.
        "total": sum(1 for documento in sempre if documento.obrigatorio),
        "pede_na_inscricao": bool(sempre or por_modalidade),
    }


def vitrine(request):
    """As seleções que estão publicadas, sem nada de gestão e sem pedir identificação.

    O cartão diz o que decide entrar ou não entrar: para qual vaga, quantas, até quando e quanto
    tempo resta. Antes dizia o nome do processo e a data-limite, e descobrir se havia vaga para si
    custava abrir a página — o que quem procura emprego faz uma vez, não dez.

    Abertas primeiro, e entre elas a que fecha antes: a ordem da página é a ordem da urgência de
    quem lê, e não a de criação de quem publicou.
    """
    agora = timezone.now()
    versoes = list(selectors.selecoes_publicas())
    # **O desfecho de todos os cartões numa leitura só** (047, `R-2`, `R-7`): uma consulta aos atos,
    # e só quando algum Edital ou Processo está em estado final.
    finais = desfechos([versao.edital for versao in versoes])
    siglas = _siglas_das_unidades(versoes)
    # **O que foi publicado depois das inscrições, numa leitura para a página inteira** (072,
    # FR-1629 a FR-1635, research T-001). As mesmas linhas e o mesmo prazo que a página da seleção
    # mostra — `historico_publico_dos_editais` e `prazos_de_recurso` são as funções dela —, lidas
    # de uma vez para todos os cartões, e julgadas no mesmo `agora` da página.
    resultados = leitura.prazos_de_recurso(
        historico_publico_dos_editais([versao.edital for versao in versoes]),
        {versao.edital_id: versao.content for versao in versoes},
        agora,
    )
    # **A validade de todos os cartões, em lote** (187, FR-8961, D-018): quatro consultas fixas. No
    # cartão do Edital encerrado é ela que distingue o encerramento da reserva que ainda vale.
    from processo_seletivo.divulgacao.application import validade as validade_app

    validades = validade_app.leituras_em_lote([versao.edital for versao in versoes], agora)
    # As suspensões das inscrições de todos os cartões, numa consulta (194, T-004).
    suspensoes = suspensoes_abertas([versao.edital_id for versao in versoes])
    selecoes = [
        _selecao_da_vitrine(
            versao,
            agora,
            finais[versao.edital_id],
            siglas,
            leitura.resumo_do_acompanhamento(resultados.get(versao.edital_id, [])),
            validade=validade_app.frase_do_cartao(validades[versao.edital_id]),
            suspensao=suspensoes.get(versao.edital_id),
        )
        for versao in versoes
    ]
    selecoes = leitura.ordenar_por_urgencia(selecoes, agora)
    # **A consulta opera sobre o que a página já carregou** (024, D-003): busca, filtro e ordenação
    # não acrescentam consulta nenhuma ao banco. É adequado à ordem de grandeza de dezenas de
    # seleções simultâneas — e o sinal que obrigaria a revisar está nomeado na `D-003`, que é
    # quando o catálogo passar de algumas centenas.
    opcoes = leitura.opcoes_da_consulta(selecoes)
    consulta = leitura.consulta_da_vitrine(request.GET, opcoes)
    encontradas = leitura.filtrar(selecoes, consulta)
    # **O que já fechou as inscrições em páginas, e as oportunidades inteiras.** Com dezenas de
    # Editais fora do prazo, a página era quase toda deles: quem chegava atrás de uma seleção
    # aberta rolava seis telas de cartões que não recebem inscrição. Folheando, as abertas e as
    # próximas ficam inteiras — são o motivo da página, e escondê-las atrás de "Próxima" seria
    # trocar um defeito pelo oposto. Com consulta ativa a lista é uma só (FR-146a), e é ela que se
    # reparte: reparti-la por situação desfaria a ordem que a pessoa escolheu.
    #
    # **"Em andamento" e "Seleções encerradas" formam uma sequência só, com uma paginação.** As em
    # andamento vêm antes, e por isso ocupam as primeiras páginas. Deixá-las inteiras foi a
    # primeira ideia, e não se sustenta: o grupo só esvazia quando a gestão encerra o Edital por
    # ato, e num catálogo em que ninguém encerra ele é o catálogo inteiro. Duas paginações lado a
    # lado pediriam dois parâmetros e dois "Próxima" na mesma tela.
    #
    # O recorte é feito aqui, sobre o que a leitura já carregou e ordenou (024, D-003): a situação
    # de cada seleção sai do conteúdo publicado e dos atos, e não de uma coluna que o banco pudesse
    # ordenar. O que deixa de viajar é o HTML dos cartões que ninguém pediu.
    grupos = [] if consulta["ativa"] else leitura.agrupar_por_situacao(encontradas)
    pagina = None
    if consulta["ativa"]:
        pagina = leitura.paginar(encontradas, consulta, "resultado")
    folheados = [grupo for grupo in grupos if grupo["estado"] in leitura.SITUACOES_FOLHEADAS]
    if folheados:
        pagina = leitura.paginar(
            [selecao for grupo in folheados for selecao in grupo["selecoes"]],
            consulta,
            "fora-do-prazo",
        )
        for grupo in folheados:
            grupo["selecoes"] = [s for s in pagina.itens if s["estado"] == grupo["estado"]]
        # Grupo sem cartão nesta página não aparece: título sobre nada anuncia o que não se vê.
        grupos = [grupo for grupo in grupos if grupo["selecoes"]]
        visiveis = [grupo for grupo in grupos if grupo["estado"] in leitura.SITUACOES_FOLHEADAS]
        # A frase antes do primeiro e a navegação depois do último: os dois grupos são uma lista.
        visiveis[0]["abre_paginas"] = pagina
        visiveis[-1]["fecha_paginas"] = pagina
    exibidas = pagina.itens if consulta["ativa"] else [s for g in grupos for s in g["selecoes"]]
    for selecao in exibidas:
        _recortar_para_o_cartao(selecao, consulta["busca"])
    if pagina is not None:
        consulta = leitura.na_pagina(consulta, pagina.numero)
    return render(
        request,
        "portal/vitrine.html",
        {
            "selecoes": selecoes,
            # **Quantas estão abertas agora, antes de qualquer cartão** (072, FR-1612). Pelo mesmo
            # critério que forma o grupo "Inscrições abertas": dois números para a mesma pergunta
            # seriam duas respostas.
            "abertas": sum(1 for selecao in selecoes if selecao["estado"] == leitura.ABERTO),
            # A unidade entra no título quando o catálogo tem uma só (FR-1611); com várias, o título
            # não escolhe uma delas.
            "unidade_do_catalogo": (opcoes["unidades"][0] if len(opcoes["unidades"]) == 1 else ""),
            "encontradas": pagina.itens if consulta["ativa"] else encontradas,
            "total_encontrado": len(encontradas),
            "pagina": pagina if consulta["ativa"] else None,
            "consulta": consulta,
            "opcoes": opcoes,
            # **Quatro grupos, e não dois** (024, FR-145, FR-146). "Outras" era literalmente tudo o
            # que não estava aberto: futuras, encerradas e sem período designado no mesmo balde,
            # embora o domínio já distinguisse as três. Quem procurava o que ainda vai abrir tinha
            # de ler tudo para descobrir o que já fechou.
            #
            # Hoje são cinco: o que fechou as inscrições se reparte em "Em andamento" e "Seleções
            # encerradas", pelo desfecho do próprio Edital (`leitura.estado_na_vitrine`).
            #
            # Com consulta ativa não há grupos: quatro cabeçalhos sobre um cartão cada é ruído, e a
            # marca de cada cartão é o que mantém as quatro distinguíveis (FR-146a).
            "grupos": grupos,
        },
    )


def _siglas_das_unidades(versoes):
    """`{edital: sigla}` como publicada, numa leitura para a página (072, research T-006; 225).

    O cartão dizia "Unidade: CEFOR" — a chave interna em caixa alta. Desde a `225` (FR-12754) a
    sigla é a que a Publicação gravou, como na página do ato: uma unidade renomeada não muda de nome
    no Edital antigo. Publicação anterior à `060`, sem unidade gravada, recai no registro, e sem
    registro a chave continua sendo o que há para dizer.
    """
    from processo_seletivo.publicacoes.models import Publicacao
    from processo_seletivo.unidades.models import Unidade

    if not versoes:
        return {}
    gravadas = dict(
        Publicacao.objects.filter(
            pk__in=[versao.source_publication_id for versao in versoes]
        ).values_list("pk", "unidade_sigla")
    )
    siglas = {
        versao.edital_id: gravadas.get(versao.source_publication_id) or "" for versao in versoes
    }
    sem_sigla = [versao for versao in versoes if not siglas[versao.edital_id]]
    if sem_sigla:
        registro = dict(
            Unidade.objects.filter(
                codigo__in={versao.edital.institution_scope for versao in sem_sigla}
            ).values_list("codigo", "sigla")
        )
        for versao in sem_sigla:
            siglas[versao.edital_id] = registro.get(versao.edital.institution_scope, "")
    return siglas


def _recortar_para_o_cartao(selecao, busca):
    """Os Perfis e os lugares que o cartão mostra: três de cada, e o resto contado (FR-1608 a 1610).

    Feito depois da consulta, e não antes, porque com busca o que casa com o termo vem primeiro: o
    teto não pode esconder o que fez o cartão ser encontrado.
    """
    selecao["ofertas"], selecao["ofertas_a_mais"] = leitura.os_primeiros(
        selecao["ofertas_todas"], 3, busca, texto=lambda oferta: oferta["nome"]
    )
    selecao["lugares"], selecao["lugares_a_mais"] = leitura.os_primeiros(
        selecao["lugares_todos"], 3, busca
    )


def _selecao_da_vitrine(
    versao, agora, desfecho=None, siglas=None, acompanhamento=None, validade="", *, suspensao=_LER
):
    """O cartão da vitrine: o da página da seleção, mais o que decide clicar.

    Perfis e vagas vêm do conteúdo publicado, e não de uma contagem própria: é o mesmo número que
    a página da seleção mostra, lido do mesmo lugar.
    """
    dados = _selecao(versao, agora, suspensao=suspensao)
    perfis = versao.content.get("profiles") or []
    periodo = dados["periodo"]
    chave, rotulo = leitura.marca_da_selecao(periodo, desfecho)
    numero = f"{dados['numero']}/{dados['ano']}"
    return {
        **dados,
        # A sigla publicada, e é ela que a consulta usa: filtro, busca e cartão dizem o mesmo.
        "unidade": (siglas or {}).get(versao.edital_id) or dados["unidade"],
        "perfis": [perfil.get("name", "") for perfil in perfis if perfil.get("name")],
        # **A oferta por Perfil, e não a soma** (072, FR-1607, FR-1608). "3 vagas imediatas" num
        # cartão de dois Perfis se lia como três para cada um — e um deles não tinha nenhuma.
        "ofertas_todas": [
            {
                "nome": perfil.get("name", ""),
                "quantidade": leitura.quantidade_da_oferta(
                    perfil.get("immediateVacancies") or 0, perfil.get("reserveType")
                ),
            }
            for perfil in perfis
            if perfil.get("name")
        ],
        # O lugar, cada um uma vez, na ordem dos Perfis (FR-1609). Vazio é não declarado, e não
        # vira frase.
        "lugares_todos": list(
            dict.fromkeys(
                (perfil.get("locality") or "").strip()
                for perfil in perfis
                if (perfil.get("locality") or "").strip()
            )
        ),
        # O título do Edital é texto livre e costuma começar pelo número; repeti-lo na linha de
        # apoio era o mesmo dado duas vezes no mesmo cartão (FR-1606).
        "numero_no_titulo": bool(dados["titulo"]) and numero in dados["titulo"],
        # Resultado e prazo de recurso, resumidos pela regra da D-004 (072).
        "acompanhamento": acompanhamento,
        # A validade, quando o término é conhecido (187, FR-8961).
        "validade": validade,
        "dias_restantes": (
            _dias_ate(periodo.fim, agora)
            if periodo.estado == "aberto" and not (desfecho and desfecho.do_edital)
            else None
        ),
        # A marca da situação, no cartão (024, FR-145). Sem ela, a situação de uma seleção sem
        # período designado não era dita em lugar nenhum: `_periodo.html` não escreve prazo para
        # ela — corretamente —, e o cartão ficava mudo sobre o que ela é. Com a 047, o desfecho
        # vence o período na marca, no grupo, na ordem e no filtro (`FR-763`).
        "situacao_chave": chave,
        "situacao_rotulo": rotulo,
        "desfecho": desfecho,
        "estado": leitura.estado_na_vitrine(periodo, desfecho),
        # O instante **do que está sendo mostrado**, que é por onde "mais recentes" ordena
        # (FR-140, T-006).
        "vigente_desde": versao.valid_from,
    }


def _dias_ate(quando, agora):
    """Quantos dias faltam, arredondado para baixo — `None` quando não há prazo declarado.

    Arredondado para baixo porque a pessoa precisa saber de quanto tempo **dispõe**, e dizer
    "faltam 3 dias" para 2 dias e 20 horas empurraria alguém a deixar para depois do prazo.
    """
    if quando is None:
        return None
    return max((quando - agora).days, 0)


def _destino_seguro(request, padrao):
    """Para onde voltar depois de identificar-se (FR-025).

    O destino vem da requisição, e por isso é conferido: um endereço externo aqui transformaria a
    identificação numa ponte para fora do sistema. Só caminho deste host passa.
    """
    destino = request.POST.get("destino") or request.GET.get("destino") or ""
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return padrao


def _ao_acesso_sem_sessao(request):
    """Sem identidade na sessão, o acesso com a volta para cá; com ela, `None` (121, FR-3876; 181).

    **Antes de qualquer consulta.** Os links das mensagens — a convocação e a confirmação da
    inscrição — levam a páginas da titular, e sem sessão eles davam 404 à própria titular. A
    pergunta lê só a chave da sessão, e a resposta não depende do identificador: real, inventado e
    alheio recebem o mesmo redirecionamento, no mesmo tempo. O destino é só um caminho, e a
    titularidade é conferida de novo quando a pessoa voltar. A chave, e não `identidade_da_sessao`:
    ela só existe depois do código provado, e ler o registro aqui seria a segunda leitura da mesma
    identidade, que `_inscricao_do_titular` já faz logo depois.
    """
    if identidade_do_candidato.ha_sessao(request):
        return None
    return redirect(f"{reverse('portal:acesso')}?{urlencode({'destino': request.path})}")


def selecao(request, edital_id, *, assistente=True):
    """O detalhe de uma seleção, orientado à decisão de participar.

    Continua abrindo depois de encerrada e depois de cancelada (FR-017): o que foi publicado
    permanece legível. O que muda com o cancelamento é deixar de ser anunciado na vitrine.

    `assistente=False` é do protótipo da gestão, que acrescenta o painel dele sobre esta página.
    """
    # **Um instante para a leitura inteira** (047, revisão do #193). A versão vigente, o período, o
    # prazo restante, o recebimento, o prazo de recurso, o cronograma e o próximo Evento eram
    # julgados cada um no seu `timezone.now()`: na fronteira de um Evento, a marca dizia "Em breve"
    # e o cronograma logo abaixo "Acontecendo agora". A Constituição (II) pede referência temporal
    # consistente.
    agora = timezone.now()
    try:
        versao = selectors.selecao_publica(edital_id=edital_id, at=agora)
    except DomainError as exc:
        raise Http404 from exc
    contexto = _selecao(versao, agora)
    # **O desfecho vence o período** (047, `FR-760` a `FR-762`, `D-003`). Até aqui a página lia só
    # o período, e um Edital cancelado dentro dele anunciava *"Aberta — faltam 19 dias"*.
    contexto["desfecho"] = desfechos([versao.edital])[versao.edital_id]
    # Só o desfecho do próprio Edital fecha o recebimento; o do Processo é dito como fato.
    contexto["encerra_o_edital"] = bool(contexto["desfecho"] and contexto["desfecho"].do_edital)
    # Uma leitura da identidade para a página inteira: as inscrições dela e o convite para a
    # situação (062) perguntam a mesma coisa, e perguntar duas vezes custaria duas consultas.
    identidade = identidade_do_candidato.identidade_da_sessao(request)
    iniciadas = _inscricoes_iniciadas(identidade, edital_id)
    contexto["perfis"] = [
        _perfil_da_vitrine(perfil, iniciadas, versao.content)
        for perfil in versao.content.get("profiles") or []
    ]
    # **O teto de inscrições por candidato, antes da escolha da vaga** (015, FR-063; RC-12). Só o
    # documento o dizia, e quem escolhia a segunda vaga descobria a norma pela recusa, no envio. A
    # frase é a do documento, e não uma segunda redação da mesma norma. Nenhuma consulta nova: o
    # teto está no conteúdo vigente, já carregado, e as enviadas saem das inscrições que a página
    # já leu para escrever o convite de cada vaga.
    contexto["teto"] = teto_de_inscricoes(versao.content)
    contexto["enviadas"] = sum(
        1 for registro in iniciadas.values() if registro.status == Inscricao.Status.SUBMETIDA
    )
    contexto["teto_atingido"] = contexto["teto"] is not None and teto_atingido(
        versao.content, enviadas=contexto["enviadas"]
    )
    # **O teto atingido não é beco sem saída** (190, FR-9222): dentro do período, cancelar uma
    # enviada libera a vaga. Com uma só, o caminho leva direto ao cancelamento dela; com mais, à
    # lista, onde a pessoa escolhe qual — o sistema não escolhe por ela.
    enviadas_aqui = [
        registro for registro in iniciadas.values() if registro.status == Inscricao.Status.SUBMETIDA
    ]
    # **E só quando alguma delas ainda pode ser cancelada**: num período reaberto por Retificação,
    # a que já consta de ato da seleção não pode, e o caminho levava à recusa.
    contexto["cancelar_para_trocar"] = ""
    if contexto["teto_atingido"] and any(
        (_oferta_de_cancelamento(registro, versao) or {}).get("pode") for registro in enviadas_aqui
    ):
        contexto["cancelar_para_trocar"] = (
            reverse("portal:cancelar-inscricao", args=[enviadas_aqui[0].id])
            if len(enviadas_aqui) == 1
            else reverse("portal:inscricoes")
        )
    # Consultável e recebendo inscrição são decisões diferentes: um Edital cancelado continua
    # legível — o ato publicado não se apaga — e não convida ninguém a se inscrever no que não
    # existe mais.
    # A urgência também aqui, e não só na vitrine: é nesta página que a pessoa decide se começa
    # agora ou depois, e "faltam 3 dias" decide isso melhor do que uma data.
    contexto["dias_restantes"] = (
        _dias_ate(contexto["periodo"].fim, agora)
        if contexto["periodo"].estado == "aberto" and not contexto["encerra_o_edital"]
        else None
    )
    contexto["recebe_inscricoes"] = recebe_inscricoes(
        status=versao.edital.status,
        conteudo=versao.content,
        agora=agora,
        suspensao=contexto["suspensao"],
    )
    # **A descobribilidade do resultado** (FR-050, SC-018). Esta é a página que alguém já abre para
    # conhecer a seleção, e é onde procura o resultado: sem isto, só chegaria à divulgação quem já
    # tivesse o endereço dela. Só as **vigentes** — uma publicação sucedida continua consultável
    # pelo endereço dela, e anunciá-la aqui ofereceria como atual o que já não é.
    # **E o histórico de cada uma, recolhido** (047, `FR-772`): as vigentes continuam em destaque, e
    # cada uma leva as publicações que sucedeu. Antes, o preliminar sucedido só era alcançável por
    # quem tinha guardado o endereço dele.
    contexto["resultados_divulgados"] = historico_publico_do_edital(versao.edital)
    # **As convocações publicadas no GPS** (149, FR-5721 a FR-5723), logo depois dos resultados: é o
    # passo seguinte do certame, e é onde quem procura o resultado procura a convocação. Sem
    # publicação, `None`, e a seção não aparece. Uma consulta, qualquer que seja o número delas.
    from processo_seletivo.convocacao.application.publicacoes import publicacoes_da_selecao

    contexto["convocacoes_publicadas"] = publicacoes_da_selecao(versao.edital_id)
    # **Para onde foi a vaga reservada sem quem a ocupasse** (155, FR-6337): logo depois das
    # convocações, que é onde a procura quem não a viu ser chamada. Duas consultas, sempre.
    from processo_seletivo.ocupacao.application.publico import destinacoes_publicas

    contexto["destinacao_das_vagas"] = destinacoes_publicas(versao.edital)
    # **As agendas publicadas** (167, FR-7227), ao lado das convocações: é o passo seguinte de quem
    # participa de uma Etapa com comparecimento. Uma consulta, e só o que os atos publicaram.
    from processo_seletivo.agendamento.application.leitura import agendas_publicadas_do_edital

    etapas_com_publicacao = {
        str(item["id"])
        for item in versao.content.get("stages") or []
        if item.get("ownResultPublication")
    }
    contexto["agendas_publicadas"] = agendas_publicadas_do_edital(versao.edital_id)
    if etapas_com_publicacao:
        for item in contexto["agendas_publicadas"]:
            item["convocacao_para_verificacao"] = item["etapa_id"] in etapas_com_publicacao
        from processo_seletivo.divulgacao.models import PublicacaoDaEtapa

        publicacoes_da_etapa = PublicacaoDaEtapa.objects.filter(
            edital_id=versao.edital_id, sucessora__isnull=True
        ).select_related("versao")
        contexto["resultados_das_etapas"] = [
            (ato, etapa["name"])
            for ato in publicacoes_da_etapa.order_by("-publicado_em", "-id")
            for etapa in ato.versao.content.get("stages") or []
            if str(etapa["id"]) == str(ato.etapa_id)
        ]
    # **O prazo que ainda corre, ao lado de cada resultado** (047, `FR-770`). A conta é a mesma da
    # página do resultado e da interposição, sobre a versão que cada ato citou e a vigente, que já
    # está carregada (RC-121) — e é a mesma função que a vitrine chama (072, FR-1635).
    leitura.prazos_de_recurso(
        {versao.edital_id: contexto["resultados_divulgados"]},
        {versao.edital_id: versao.content},
        agora,
    )
    # **E a forma da seção Vagas: Perfil, etapa, lista** (062, `FR-1148`). A lista acima continua
    # sendo o que decide se o bloco existe; a árvore é a mesma leitura reorganizada, sem consulta.
    contexto["resultados_por_perfil"] = leitura.resultados_por_perfil(
        contexto["resultados_divulgados"], versao.content
    )
    # **Os atos sobre as inscrições** (148, FR-5428): o vigente em destaque, os anteriores
    # recolhidos — a forma do histórico de um resultado. Uma consulta, sem o documento.
    contexto["inscricoes_publicadas"] = _inscricoes_publicadas(versao.edital)
    contexto["convite_da_situacao"] = (
        _convite_da_situacao(identidade, iniciadas, edital_id)
        if contexto["resultados_divulgados"] or contexto["inscricoes_publicadas"]
        else None
    )
    # **O sorteio, antes de ele acontecer** (021, FR-011). A relação congelada era pública e não era
    # alcançável: quem se inscreveu não tinha por onde saber que participava de um sorteio nem que a
    # lista já estava fechada. A garantia que a feature existe para produzir — *o universo foi
    # comprometido antes de a semente existir* — só era observável depois do fato, pela divulgação
    # do resultado, e por quem já tivesse o endereço.
    contexto["sorteios"] = sorteios_do_edital(versao.edital, versao.content)
    # **E cada sorteio no cartão da vaga dele** (145, FR-5150). A lateral dizia nove listas em nove
    # blocos, a duas telas e meia da vaga a que pertenciam. É a mesma leitura, reorganizada em
    # memória: nenhuma consulta nova.
    sorteio_da_vaga, contexto["resumo_do_sorteio"] = leitura.sorteios_por_vaga(
        contexto["sorteios"], versao.content
    )
    for perfil in contexto["perfis"]:
        perfil["sorteio"] = sorteio_da_vaga.get(perfil["id"])
    # **O Cronograma publicado, antes da identificação** (024, FR-125). Ele já estava no conteúdo
    # publicado e já era renderizado — mas só no acompanhamento, isto é, **depois** de a pessoa se
    # inscrever. Quem já se inscreveu via o calendário; quem estava decidindo se valia a pena, não.
    # É a mesma função que serve as duas telas, e não uma segunda leitura do mesmo dado.
    #
    # **E com o desfecho**: o Edital cancelado no meio do período dizia no cabeçalho que não recebe
    # inscrições e, no Cronograma ao lado, que elas estavam acontecendo (achado de 16/12/2026).
    # O Evento de publicação cuja data chegou sem o ato diz que o aguarda (225, FR-12751).
    sem_ato = eventos_sem_ato(edital_id, versao.content)
    contexto["cronograma"] = leitura.cronograma(
        versao.content,
        agora,
        suspensao=contexto["suspensao"],
        desfecho=contexto["desfecho"],
        sem_ato=sem_ato,
    )
    contexto["desfecho_do_cronograma"] = leitura.desfecho_do_cronograma(
        contexto["cronograma"], contexto["desfecho"]
    )
    # **O que acontece agora e o que vem depois** (047, `FR-767`, `FR-768`), no cabeçalho, onde a
    # pessoa decide. Só sem desfecho do Edital: de um Edital que acabou não há próximo a anunciar,
    # e o de Processo encerrado continua correndo pelo próprio cronograma.
    contexto["agora_e_proximo"] = (
        leitura.agora_e_proximo(
            versao.content, agora, suspensao=contexto["suspensao"], sem_ato=sem_ato
        )
        if not contexto["encerra_o_edital"]
        else None
    )
    # **O histórico normativo** (024, FR-129 a FR-133). Pela Constituição, Edital publicado só muda
    # por Retificação — e o portal mostrava o conteúdo vigente sem nenhum sinal de que ele tivesse
    # mudado. Quem leu na semana passada e voltou hoje lia outra coisa e não tinha como saber.
    #
    # `vigente_desde` é o instante do que está sendo mostrado, e não o do último ato: uma
    # Retificação publicada hoje com vigência futura já é ato publicado e ainda não vale.
    contexto["atos"] = leitura.atos_publicados(edital_id)
    # Do mais novo para o mais antigo: numa lista de documentos, a primeira pergunta é "qual é o
    # mais recente?". A ordem cronológica direta responde primeiro à pergunta de quem audita.
    contexto["atos_recentes"] = list(reversed(contexto["atos"]))
    # O documento do alto nem sempre contém todas as Retificações em vigor (225, FR-12752).
    contexto["documento_parcial"] = leitura.documento_parcial(contexto["atos"], versao)
    # A suspensão e a retomada das inscrições (194, FR-9640): na mesma lista, pelo leitor único.
    from processo_seletivo.inscricoes.application import suspensao_atos

    contexto["documentos_da_suspensao"] = suspensao_atos.documentos_publicos(edital_id)
    # A marca de situação também aqui, e não só no cartão da vitrine: quem chega pelo endereço
    # direto — de um e-mail, de um compartilhamento — nunca passou pela vitrine (FR-145).
    contexto["situacao_chave"], contexto["situacao_rotulo"] = leitura.marca_da_selecao(
        contexto["periodo"], contexto["desfecho"]
    )
    # A pergunta que o histórico responde é "mudou?", e quem responde é a natureza do ato — não a
    # contagem deles. Uma segunda Publicação sem Retificação faria a contagem dizer que sim.
    contexto["houve_retificacao"] = any(
        ato["natureza"] == "retificacao" for ato in contexto["atos"]
    )
    contexto["vigente_desde"] = versao.valid_from
    contexto["contato"] = contato_do_edital.do_conteudo(versao.content)
    # A validade do processo seletivo (187, FR-8945): uma linha perto do período, e os atos de
    # prorrogação na lista de documentos. Depois de expirada, nada some.
    from processo_seletivo.divulgacao.application import validade

    leitura_da_validade = validade.situacao_pelo_conteudo(
        versao.edital, versao.content, timezone.now()
    )
    contexto["linha_da_validade"] = validade.frase_publica(leitura_da_validade)
    contexto["prorrogacoes_da_validade"] = list(reversed(leitura_da_validade.prorrogacoes))
    # Os comunicados do Edital (192, FR-9470): na lista única "Edital e documentos", do mais novo
    # ao mais antigo, pelo seletor público único — uma consulta, constante no número deles. Os sem
    # efeito ficam no mesmo lugar, marcados (FR-9447).
    from processo_seletivo.comunicados.application import leitura as leitura_dos_comunicados

    contexto["comunicados"] = leitura_dos_comunicados.publicos_do_edital(versao.edital_id)
    # **A volta, com a consulta preservada** (024, FR-144). Só os cinco parâmetros declarados
    # atravessam: repassar texto arbitrário de volta para dentro de um endereço é como se abre
    # redirecionamento, e aqui o critério é ainda mais estreito que o de `_destino_seguro` — o que
    # não é consulta reconhecida da vitrine simplesmente não sobrevive (T-007).
    contexto["voltar_para"] = leitura.caminho_de_volta(request.GET, reverse("portal:vitrine"))
    # **"Voltar aos resultados" só para quem veio de resultados** (072, FR-1618). Quem chegou de uma
    # campanha, de um aviso por e-mail ou de um compartilhamento nunca viu resultado nenhum.
    contexto["volta_com_consulta"] = contexto["voltar_para"] != reverse("portal:vitrine")
    # **O resumo do que a seleção oferece, no cabeçalho** (072, FR-1615, FR-1616). No celular a
    # primeira tela era só cabeçalho, e a ação estava a quase duas telas (009, L4). O resumo não
    # escolhe Perfil por ninguém: lista os que existem, com a quantidade dita como no cartão da
    # vitrine, e cada um leva à sua vaga.
    contexto["oferta_resumida"], contexto["oferta_a_mais"] = leitura.os_primeiros(
        [
            {
                "id": str(perfil.get("id")),
                "nome": perfil.get("name", ""),
                "quantidade": leitura.quantidade_da_oferta(
                    perfil.get("immediateVacancies") or 0, perfil.get("reserveType")
                ),
            }
            for perfil in versao.content.get("profiles") or []
            if perfil.get("name")
        ],
        5,
    )
    # **O Requerimento pedido na inscrição, antes da identificação** (072, FR-1626, D-006). Lido do
    # conteúdo publicado: é o que o Edital declarou, e não o que a elaboração diz hoje.
    contexto["requerimento_na_inscricao"] = (versao.content.get("matriculationRequest") or {}).get(
        "moment"
    ) == "AT_ENROLLMENT"
    contexto["volta"] = _volta_para(request, identidade, edital_id, versao.content, contexto)
    # **O assistente na página, só fora de produção** (074, `FR-1680`; 170, FR-7520): pela chave da
    # demonstração ou pelo ato na administração institucional.
    contexto["painel_do_assistente"] = (
        assistente_do_edital.painel(request, versao.edital, agora) if assistente else ""
    )
    contexto["assistente_encerrado"] = assistente and assistente_do_edital.encerrado(
        request, bool(contexto["painel_do_assistente"])
    )
    # **A moldura é a da unidade do ato** (109, FR-3207), e não a da implantação nem a de quem
    # estiver na gestão no mesmo navegador: a página é a do Edital. A da Publicação que originou a
    # versão vigente, porque a página do ato não se reescreve quando a unidade muda de nome.
    contexto["identificacao_publica"] = identificacao.do_ato(
        versao.source_publication.unidade_sigla, versao.edital.institution_scope
    )
    # A mesma sigla no subtítulo, que dizia a chave interna em caixa alta (225, FR-12754).
    contexto["unidade"] = contexto["identificacao_publica"].sigla or contexto["unidade"]
    resposta = render(request, "portal/selecao.html", contexto)
    # A página é pública, mas deixa de ser genérica quando quem lê já começou uma inscrição: o
    # `Continuar inscrição` diz que aquela pessoa se inscreveu. Num computador compartilhado, o
    # histórico entregaria isso a quem sentar depois (FR-075a). **E quando ela traz a mensagem de
    # volta**, que diz o e-mail de quem entrou (072, research T-003): uma identidade nova não tem
    # inscrição iniciada, e sem esta condição um cache compartilhado guardaria a página com o
    # endereço de alguém.
    # E quando traz o painel: a conversa é da sessão, e os formulários dele levam o token dela.
    privada = iniciadas or contexto["volta"] or contexto["painel_do_assistente"]
    return marcar_como_privada(resposta) if privada else resposta


def _volta_para(request, identidade, edital_id, conteudo, contexto):
    """A mensagem de volta da identificação, se ela for desta página — e lida uma vez só.

    Fica na sessão até a pessoa abrir a página do Edital a que ela pertence: lida em outra página,
    seria consumida sem ter sido vista. O Perfil é conferido contra a versão vigente, e sem
    identidade na sessão não há o que dizer.
    """
    volta = request.session.get(CHAVE_DA_VOLTA)
    if not volta or identidade is None or volta.get("edital") != str(edital_id):
        return None
    request.session.pop(CHAVE_DA_VOLTA, None)
    perfis = {str(perfil.get("id")) for perfil in conteudo.get("profiles") or []}
    if volta.get("perfil") not in perfis:
        return None
    return {
        "perfil": volta["perfil"],
        "email": identidade.email,
        "dados_guardados": bool(volta.get("dados_guardados")),
        # Sem inscrição recebida, a mensagem não convida a abrir nada (FR-1623).
        "recebe": contexto["recebe_inscricoes"] and not contexto["teto_atingido"],
        # As inscrições estão abertas, e quem não pode mais é ela (269, FR-17305).
        "no_limite": contexto["recebe_inscricoes"] and contexto["teto_atingido"],
    }


def _convite_da_situacao(identidade, iniciadas, edital_id):
    """O caminho para a própria situação, conforme quem lê (062, `FR-1160` a `FR-1163`, D-003).

    Mandar "Entrar" a quem já entrou seria um passo inútil, e oferecer "ver minha situação" a quem
    não enviou inscrição seria uma promessa vazia. Com mais de uma enviada, o destino é a lista, e
    não uma inscrição escolhida pelo sistema. Nenhuma leitura nova: as inscrições são as que a
    página já leu para o convite de cada vaga.
    """
    if identidade is None:
        aqui = reverse("portal:selecao", args=[edital_id])
        return {
            "texto": "Entrar para ver minha situação",
            "url": f"{reverse('portal:acesso')}?{urlencode({'destino': aqui})}",
        }
    enviadas = [
        registro for registro in iniciadas.values() if registro.status == Inscricao.Status.SUBMETIDA
    ]
    if not enviadas:
        return None
    if len(enviadas) == 1:
        return {
            "texto": "Ver minha situação",
            # O acompanhamento, e não a inscrição: é ali que a situação divulgada aparece; a página
            # da inscrição mostra o que foi enviado, e mandar para lá prometeria o que ela não diz.
            "url": reverse("portal:acompanhamento", args=[enviadas[0].id]),
        }
    return {"texto": "Ver minhas inscrições", "url": reverse("portal:inscricoes")}


def _inscricoes_iniciadas(identidade, edital_id):
    """As inscrições que **esta** pessoa já abriu neste Edital, por Perfil.

    Sem identidade não há o que procurar, e é por isso que a consulta nem acontece: a página
    pública continua sendo pública, e ninguém descobre inscrição de terceiro por ela.

    **Sem as canceladas** (190, FR-9208): uma por Perfil, e a cancelada não é a do Perfil — quem
    cancelou vê de novo o convite para se inscrever, e quem já refez vê o rascunho ou a enviada.
    """
    if identidade is None:
        return {}
    return {
        str(registro.profile_id): registro
        for registro in Inscricao.objects.filter(
            identity_subject=identidade.subject, edital_id=edital_id
        ).exclude(status=Inscricao.Status.CANCELADA)
    }


def _perfil_da_vitrine(perfil, iniciadas, conteudo):
    registro = iniciadas.get(str(perfil.get("id")))
    return {
        **_perfil(perfil, conteudo),
        "documentos_anunciados": _documentos_anunciados(conteudo, perfil),
        "id": str(perfil.get("id")),
        # O convite muda de texto conforme o estado: `Inscrever-se nesta vaga` para quem chega,
        # `Continuar inscrição` para quem voltou, `Ver comprovante` para quem já enviou (FR-016,
        # FR-029, FR-065). Três estados numa linha, e nenhum portal do candidato.
        "inscricao_id": None if registro is None else registro.id,
        "enviada": registro is not None and registro.status == Inscricao.Status.SUBMETIDA,
    }


# ---------------------------------------------------------------------------
# Acesso sem senha (010). Três telas curtas, e a decisão de a qual identidade o endereço pertence
# acontece entre a validação do código e a criação de qualquer vínculo (FR-052).
# ---------------------------------------------------------------------------

CHAVE_DO_ENDERECO = "portal_acesso_email"
CHAVE_DO_DESAFIO = "portal_acesso_desafio"
# Qual desafio está em curso. Sem isto, um código pedido para retomar seria validado como se fosse
# de entrar, e a finalidade da FR-028 seria decorativa.
CHAVE_DA_FINALIDADE = "portal_acesso_finalidade"
# Para onde voltar depois de informar nome e CPF: quem chegou a caminho de uma vaga não pode ser
# despejado numa lista vazia e obrigado a procurar tudo de novo.
CHAVE_DO_DESTINO = "portal_acesso_destino"
# A volta da identificação para a vaga, lida uma vez pela página do Edital certo (072, research
# T-003). Não é `CHAVE_DO_AVISO`: aquela é consumida pela tela seguinte, qualquer que seja ela — e
# foi assim que "Seus dados foram guardados." aparecia na tela da inscrição, fora de contexto.
CHAVE_DA_VOLTA = "portal_volta_a_vaga"
# O que dizer sobre o último pedido de código — inclusive "nada foi enviado". Sobrevive ao
# redirecionamento porque a tela que precisa da notícia é a seguinte, e é lida uma vez só.
CHAVE_DO_ENVIO = "portal_acesso_envio"
# Se o último pedido **desta sessão** esbarrou num teto (FR-031c). Não se lê do teto vigente: a
# pessoa cujo pedido completou os trinta da sala recebeu o código, e o teto que passou a valer
# depois dela é do pedido seguinte, não do dela. Não é consumida na leitura, ao contrário da
# notícia: quem recarrega a tela continua sem código, e continua precisando saber por quê.
CHAVE_DO_TETO = "portal_acesso_teto"
# O que dizer na tela seguinte sobre o ato que acabou de acontecer. Um par de chaves para todo o
# portal, e não uma por tela: quatro atos mudavam a página em silêncio, e silêncio depois de uma
# ação é indistinguível de falha.
CHAVE_DO_AVISO = "portal_aviso"
# A modalidade acabou de ser guardada. Não é `CHAVE_DO_AVISO`: dita no alto, a frase ficava fora da
# tela de quem escolheu no meio da página (276).
CHAVE_DA_ESCOLHA = "portal_escolha_guardada"
CHAVE_DA_RECUSA = "portal_recusa"
# **Sucesso não é aviso** (189, FR-9112): a confirmação de um ato saía na mesma moldura amarela da
# pendência, e "enviado" e "ainda falta" tinham o mesmo peso na tela.
CHAVE_DO_SUCESSO = "portal_sucesso"
# O *Continuar* ou o envio do Requerimento que ficou por completar (246, D-004): a parte, a versão
# lida e se havia aceite. Nunca o que foi digitado: isso ou está gravado, ou volta na resposta.
CHAVE_DA_TENTATIVA = "portal_tentativa_do_requerimento"
# Quando esta sessão gravou o Requerimento pela última vez, para a página dizer "Salvo às 17h35".
CHAVE_DO_SALVO = "portal_requerimento_salvo"


def _avisar(request, texto: str) -> None:
    """Guarda a confirmação para a tela em que a pessoa vai cair."""
    request.session[CHAVE_DO_AVISO] = texto


def _recusar(request, texto: str) -> None:
    request.session[CHAVE_DA_RECUSA] = texto


def _confirmar_o_ato(request, texto: str) -> None:
    """Guarda a confirmação de um ato concluído, desenhada como sucesso (189, FR-9112)."""
    request.session[CHAVE_DO_SUCESSO] = texto


def _mensagens(request) -> dict:
    """Lidas uma vez só, e por quem as exibe.

    Lidas aqui, e não num processador de contexto: aquele roda também para os fragmentos que o
    htmx devolve, e a confirmação seria consumida por um envio de arquivo que aconteceu logo
    depois — some sem nunca ter sido lida.
    """
    return {
        "aviso": request.session.pop(CHAVE_DO_AVISO, ""),
        "recusa": request.session.pop(CHAVE_DA_RECUSA, ""),
        "sucesso": request.session.pop(CHAVE_DO_SUCESSO, ""),
    }


def _origem(request) -> str:
    """O que distingue uma origem da outra, sem guardar de onde veio.

    **O cabeçalho de proxy só é lido quando a implantação declara que existe um proxy.** Ele é
    escrito pelo cliente: lê-lo sempre tornava o limite por origem decorativo — quem varre
    endereços mandava um valor diferente a cada requisição, cada uma parecia vir de outro lugar, e
    o teto nunca era alcançado. Sobrava só o limite por endereço, que não contém exatamente o caso
    que o limite por origem existe para conter.

    Atrás de um proxy que sobrescreve o cabeçalho, `REMOTE_ADDR` é sempre o mesmo e não distingue
    ninguém — daí a variável. Quem implanta declara o que é verdade na sua topologia; o padrão é
    não confiar. O valor é resumido antes de ser gravado (D-005).
    """
    from processo_seletivo.shared.origem import origem_confiavel

    return origem_confiavel(request)


def acesso(request):
    """Informe seu e-mail — e a resposta é a mesma para todo mundo."""
    destino = _destino_seguro(request, "")
    if destino:
        request.session[CHAVE_DO_DESTINO] = destino
    if identidade_do_candidato.identidade_autenticada(request):
        if request.method == "POST" and _vaga_da_tela(destino):
            # A tela ficou para trás, e a pessoa entrou por outra aba: volta à vaga que ela nomeia.
            request.session.pop(CHAVE_DO_DESTINO, None)
            _guardar_a_volta(request, destino)
            return redirect(_de_volta_a_vaga(destino))
        return redirect(reverse("portal:inscricoes"))
    guardado = request.session.get(CHAVE_DO_DESTINO, "")
    vaga = _vaga_do_destino(guardado)
    convocacao = _destino_e_convocacao(guardado)
    if request.method != "POST":
        return render(
            request,
            "portal/acesso_email.html",
            {
                "email": "",
                "erro": "",
                "vaga": vaga,
                "destino_e_convocacao": convocacao,
                "destino_da_tela": _vaga_da_tela(guardado),
            },
        )

    informado = request.POST.get("email", "").strip()
    if not endereco_aceitavel(informado):
        # Recusa da **forma**, anterior a qualquer consulta: ela não revela nada sobre quem existe.
        return render(
            request,
            "portal/acesso_email.html",
            {
                "email": informado,
                "erro": "Informe um e-mail válido.",
                "vaga": vaga,
                "destino_e_convocacao": convocacao,
                "destino_da_tela": _vaga_da_tela(guardado),
            },
        )

    canonico = canonizar(informado)
    # Reenviar é pedir de novo o mesmo endereço estando já na tela do código. A distinção não muda
    # nada do que acontece — muda o que a tela diz depois, e é justamente isso que faltava.
    reenvio = request.session.get(CHAVE_DO_ENDERECO, "") == informado
    recibo, codigo = desafio_de_acesso.solicitar(
        email_canonico=canonico,
        finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
        origem=_origem(request),
    )
    desafio_de_acesso.registrar_envio(
        recibo,
        enviar_codigo(
            para=informado,
            codigo=codigo,
            finalidade=DesafioDeAcesso.Finalidade.ENTRAR,
            pedido_id=recibo.desafio_id,
        ),
    )
    jornada.pediu_codigo(
        request.session,
        _vaga_na_rota(guardado),
        recibo.desafio_id,
        recebe=lambda: _versao_que_recebe(*_vaga_na_rota(guardado)) is not None,
    )
    request.session[CHAVE_DO_ENDERECO] = informado
    request.session[CHAVE_DA_FINALIDADE] = DesafioDeAcesso.Finalidade.ENTRAR
    _guardar_o_pedido(request, recibo, reenvio=reenvio)
    return redirect(reverse("portal:acesso-codigo"))


def _guardar_o_pedido(request, recibo, *, reenvio: bool) -> None:
    request.session[CHAVE_DO_ENVIO] = _noticia_do_envio(recibo, reenvio=reenvio)
    request.session[CHAVE_DO_TETO] = bool(recibo.bloqueio and recibo.bloqueio.e_teto)


def _noticia_do_envio(recibo, *, reenvio: bool) -> str:
    """O que dizer sobre o pedido que acabou de acontecer — inclusive quando nada aconteceu.

    O botão de reenviar estava sempre clicável e, dentro da janela de espera, não enviava nada e
    não dizia nada: a página recarregava idêntica e a recusa que estava na tela sumia junto, o que
    fazia o clique **parecer** ter dado certo. A pessoa passava a esperar um e-mail que nunca foi
    enviado. Silêncio é a pior resposta possível aqui, porque é indistinguível de sucesso.

    Nenhuma das frases depende de existir identidade: o que decide é a contagem de pedidos daquele
    endereço e daquela origem, que avança igual para quem existe e para quem não existe (FR-021).
    """
    if recibo.bloqueio is None:
        return "Enviamos um código novo. Use o mais recente." if reenvio else ""
    if recibo.bloqueio.e_teto:
        # Quem esbarrou num teto lê a explicação da tela, guiada por `CHAVE_DO_TETO` — e não esta
        # frase, que atribuía a recusa a "um pedido anterior" que para quem chegou agora nunca
        # existiu.
        return ""
    # Sem número aqui de propósito: a contagem ao lado do botão é recalculada a cada renderização
    # e corre em tempo real. Repetir o valor apurado no instante do POST punha dois números
    # diferentes para a mesma espera na mesma tela.
    return (
        "Ainda não enviamos outro código — o pedido anterior foi há pouco. "
        "Veja abaixo quando será possível pedir de novo."
    )


def acesso_codigo(request):
    """Informe o código — um campo só, que aceita a colagem inteira (UX-005)."""
    informado = request.session.get(CHAVE_DO_ENDERECO, "")
    if not informado:
        nomeada = _vaga_da_tela(_vaga_do_formulario(request))
        if nomeada and not identidade_do_candidato.identidade_autenticada(request):
            return redirect(f"{reverse('portal:acesso')}?{urlencode({'destino': nomeada})}")
        if nomeada:
            # Já entrou por outra aba. O código daqui não se confere mais, e por isso nada se abre:
            # a conta pode ser a de outra pessoa. A página da vaga diz com qual se entrou.
            _guardar_a_volta(request, nomeada)
            return redirect(_de_volta_a_vaga(nomeada))
        return redirect(reverse("portal:acesso"))
    canonico = canonizar(informado)
    finalidade = request.session.get(CHAVE_DA_FINALIDADE, DesafioDeAcesso.Finalidade.ENTRAR)
    # Recalculado a cada renderização: guardada na sessão, a espera envelhecia junto com a página e
    # anunciava sessenta segundos depois de dois minutos parada ali (UX-006).
    bloqueio = desafio_de_acesso.bloqueio_atual(
        email_canonico=canonico, finalidade=finalidade, origem=_origem(request)
    )
    teto = bloqueio if bloqueio and bloqueio.e_teto else None
    recusado = request.session.get(CHAVE_DO_TETO, False)
    # **A vaga é a que esta tela nomeou, e não a da sessão** (274, FR-17902), como em "Seus dados":
    # noutra aba a pessoa pode ter escolhido outra.
    da_tela = _vaga_da_tela(_vaga_do_formulario(request))
    destino = da_tela or request.session.get(CHAVE_DO_DESTINO, "")
    contexto = {
        "email": informado,
        "erro": "",
        # A contagem em segundos é só a da espera de reenvio. O teto se mede em minutos e não corre
        # na tela: um contador de quarenta minutos com o botão desabilitado convida a ficar parado
        # olhando, quando o que resolve é outra conexão.
        "espera": bloqueio.segundos if bloqueio and teto is None else 0,
        "recusado_pelo_teto": recusado,
        "teto": _explicar_o_teto(teto) if teto and recusado else "",
        "proximo_pedido": _proximo_pedido(teto) if teto else "",
        "noticia": request.session.pop(CHAVE_DO_ENVIO, ""),
        "vaga": _vaga_do_destino(destino),
        "destino_e_convocacao": _destino_e_convocacao(destino),
        "destino_da_tela": _vaga_da_tela(destino),
        **(
            _o_que_o_codigo_abre(destino) if finalidade == DesafioDeAcesso.Finalidade.ENTRAR else {}
        ),
    }
    if request.method != "POST":
        return render(request, "portal/acesso_codigo.html", contexto)

    digitado = request.POST.get("codigo", "")
    if not codigo_de_acesso.formato_aceitavel(digitado):
        contexto["erro"] = "O código tem seis dígitos."
        return render(request, "portal/acesso_codigo.html", contexto)

    desafio = desafio_de_acesso.validar(
        email_canonico=canonico, finalidade=finalidade, codigo=digitado
    )
    if desafio is None:
        contexto["erro"] = _recusa_do_codigo(canonico, finalidade)
        return render(request, "portal/acesso_codigo.html", contexto)

    if finalidade == DesafioDeAcesso.Finalidade.RETOMAR:
        return _abrir_retomada(request, desafio)
    if finalidade == DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL:
        return _concluir_adicao(request, desafio)
    if contexto["destino_da_tela"]:
        request.session[CHAVE_DO_DESTINO] = contexto["destino_da_tela"]
    return _decidir_a_quem_pertence(
        request, desafio, informado, continua=bool(da_tela and request.POST.get("abrir"))
    )


def _vaga_do_formulario(request) -> str:
    """O endereço que a tela levou no formulário, se for deste site (269, 274)."""
    pedida = request.POST.get("vaga", "")
    if url_has_allowed_host_and_scheme(
        pedida, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return pedida
    return ""


def _vaga_da_tela(destino) -> str:
    """O endereço da vaga que a tela nomeia, refeito pela rota — ou vazio, se não for o de uma."""
    rota = _vaga_na_rota(destino)
    return reverse("portal:inscrever", args=rota) if rota else ""


def _o_que_o_codigo_abre(destino) -> dict:
    """Se o botão do código pode dizer que continua a inscrição, e em que vaga (274).

    **Só pela vaga, e nunca pelo e-mail.** Quem já se inscreveu nela ou atingiu o limite só se sabe
    depois do código, e dizê-lo antes contaria a quem digitou o endereço que ele tem conta (010,
    FR-020, FR-021). Para essas pessoas, quem explica é a tela seguinte.
    """
    rota = _vaga_na_rota(destino)
    if rota is None or _versao_que_recebe(*rota) is None:
        return {"continua": False}
    return {"continua": True, "outra_vaga": reverse("portal:selecao", args=[rota[0]])}


def _em_minutos(segundos: int) -> str:
    minutos = max(1, -(-segundos // 60))
    return "cerca de 1 minuto" if minutos == 1 else f"cerca de {minutos} minutos"


def _proximo_pedido(bloqueio) -> str:
    """Para quem recebeu o código, mas cujo próximo pedido já esbarra num teto."""
    alcance = (
        "por esta conexão"
        if bloqueio.motivo == desafio_de_acesso.TETO_DA_ORIGEM
        else "para este e-mail"
    )
    return f"Outro pedido {alcance} só será possível daqui a {_em_minutos(bloqueio.segundos)}."


def _explicar_o_teto(bloqueio) -> str:
    """O que aconteceu, por quanto tempo, e o que resolve — sem nada sobre quem existe (FR-031c).

    O teto da origem é o que pegava a sala de um polo: do trigésimo primeiro pedido da hora em
    diante, cada pessoa lia "o pedido anterior foi há pouco" — ela nunca tinha pedido — e "pode
    pedir outro código agora", com o bloqueio valendo por até uma hora. Repetia, e concluía que o
    e-mail não chegava. A frase agora diz que é a **rede**, e não o e-mail, e aponta a saída que
    funciona: outra conexão. O tempo é o do registro que vai sair da janela, e não uma constante.

    Nenhuma das frases distingue endereço: a da origem é a mesma para qualquer e-mail pedido por
    ela, e a do endereço depende só da contagem dele, que avança igual exista ou não identidade.

    O atendimento não entra aqui: o template o acrescenta pelo `_atendimento.html`, que é quem
    decide, para todo o portal, como o canal aparece e o que dizer quando ele falta.
    """
    quando = _em_minutos(bloqueio.segundos)
    if bloqueio.motivo == desafio_de_acesso.TETO_DA_ORIGEM:
        return (
            "Não é possível enviar código agora. A rede de onde você está acessando atingiu o "
            "limite de pedidos de código por hora — isso acontece quando muitas pessoas usam a "
            "mesma conexão, como num laboratório, polo ou telecentro, e não tem relação com o seu "
            "e-mail. Use outra conexão, como os dados móveis do celular, ou peça de novo daqui a "
            f"{quando}. Um código recebido nos últimos {VALIDADE_EM_MINUTOS} minutos continua "
            "valendo."
        )
    return (
        "Não é possível enviar outro código para este e-mail agora: ele atingiu o limite de "
        "pedidos de código por hora. Use o código mais recente que chegou, se ele tiver menos de "
        f"{VALIDADE_EM_MINUTOS} minutos, ou peça de novo daqui a {quando}."
    )


def _recusa_do_codigo(email_canonico: str, finalidade: str, alvo=None) -> str:
    """Diz qual dos motivos foi — e é a correção de um defeito que perdia candidato.

    A frase única ("código inválido ou expirado") cobria quatro situações, e uma delas é fatal:
    esgotadas as cinco tentativas, o desafio morre, mas quem depois encontrava o código **certo**
    na caixa de entrada e o digitava corretamente lia exatamente a mesma recusa. Do lado de cá o
    sistema estava correto; do lado de lá ele estava mentindo. A pessoa parava ali.

    A FR-031 continua respeitada: ela proíbe distinguir código errado de endereço inexistente, e
    nenhuma destas frases faz isso — `solicitar` cria desafio para qualquer endereço de forma
    aceitável, então motivo e saldo são idênticos exista ou não identidade (ver `estado_atual`).
    """
    estado = desafio_de_acesso.estado_atual(
        email_canonico=email_canonico, finalidade=finalidade, alvo=alvo
    )
    if estado.motivo == desafio_de_acesso.CODIGO_ERRADO:
        if estado.tentativas_restantes == 1:
            return "Código incorreto. Resta 1 tentativa antes de este código ser cancelado."
        return (
            f"Código incorreto. Restam {estado.tentativas_restantes} tentativas "
            "antes de este código ser cancelado."
        )
    if estado.motivo == desafio_de_acesso.ESGOTADO:
        return (
            "As tentativas deste código acabaram e ele foi cancelado — mesmo o código certo não "
            "vale mais. Peça um novo código abaixo."
        )
    if estado.motivo == desafio_de_acesso.EXPIRADO:
        return "Este código expirou. Peça um novo código abaixo."
    return "Este código já foi usado. Peça um novo código abaixo."


def _abrir_retomada(request, desafio):
    """Provado o endereço de novo, o convite volta — agora a partir de dentro."""
    correspondentes = [
        candidata
        for candidata in associacao.correspondencia_historica(desafio.email_canonico)
        if not associacao.esta_vazia(candidata)
    ]
    if not correspondentes:
        return redirect(reverse("portal:inscricoes"))
    associacao.abrir_reconciliacao(desafio, correspondentes)
    request.session[CHAVE_DO_DESAFIO] = str(desafio.pk)
    return redirect(reverse("portal:acesso-reconciliar"))


def _decidir_a_quem_pertence(request, desafio, email_como_informado, *, continua=False):
    """A decisão da FR-052, tomada **antes** de qualquer vínculo existir.

    `continua` é o botão que disse "continuar a inscrição" (274). Com participação anterior a
    confirmar, ele não vai adiante: a pessoa ainda vai dizer qual conta é a dela.
    """
    canonico = desafio.email_canonico
    ja_verificado = associacao.quem_entra_por(canonico)
    if ja_verificado is not None:
        return _entrar(request, ja_verificado, provado_em=desafio.consumido_em, continua=continua)

    correspondentes = associacao.correspondencia_historica(canonico)
    if correspondentes:
        associacao.abrir_reconciliacao(desafio, correspondentes)
        request.session[CHAVE_DO_DESAFIO] = str(desafio.pk)
        return redirect(reverse("portal:acesso-reconciliar"))

    return _entrar(
        request,
        associacao.criar_identidade_com(canonico, email_como_informado),
        provado_em=desafio.consumido_em,
    )


def _entrar(request, identidade, *, provado_em, continua=False):
    destino = request.session.get(CHAVE_DO_DESTINO, "")
    for chave in (
        CHAVE_DO_ENDERECO,
        CHAVE_DO_DESAFIO,
        CHAVE_DA_FINALIDADE,
        CHAVE_DO_DESTINO,
        CHAVE_DO_ENVIO,
        CHAVE_DO_TETO,
    ):
        request.session.pop(chave, None)
    identidade_do_candidato.abrir_sessao(request, identidade, provado_em=provado_em)
    jornada.entrou(
        request.session,
        _vaga_na_rota(destino),
        conta=identidade,
        completo=not nucleo_da_identidade.falta_o_nucleo(identidade),
    )
    if not destino:
        return redirect(reverse("portal:inscricoes"))
    # **Nome e CPF só a caminho de uma vaga** (062, `FR-1161`). Até a `062` todo destino era uma
    # vaga, e por isso a condição não o conferia; com a página do Edital entrando, a mesma linha
    # cobraria CPF de quem só veio olhar a própria situação — e quem tem inscrição enviada já o
    # informou, de modo que a cobrança só alcançaria quem não tem situação nenhuma a ver.
    if _destino_e_vaga(destino) and nucleo_da_identidade.falta_o_nucleo(identidade):
        # Quem veio a caminho de uma vaga e ainda não tem nome nem CPF informa os dois agora, e
        # volta para a vaga em seguida. Mandá-la primeiro ao convite e só depois ao formulário
        # acrescentaria uma tela sem acrescentar nada.
        request.session[CHAVE_DO_DESTINO] = destino
        return redirect(reverse("portal:meus-dados"))
    if continua and _destino_e_vaga(destino):
        return _abrir_a_prometida(request, identidade, destino)
    _guardar_a_volta(request, destino)
    return redirect(_de_volta_a_vaga(destino))


#: As páginas da inscrição a que o acesso devolve a pessoa (121, FR-3878; 180; 279, FR-18402). Abrir
#: uma delas não pratica ato, e todas conferem a titularidade de novo.
PAGINAS_DA_INSCRICAO = frozenset(
    {
        "portal:inscricao",
        "portal:revisao",
        "portal:comprovante",
        "portal:acompanhamento",
        "portal:convocacao",
    }
)


def _de_volta_a_vaga(destino):
    """A página da vaga que a pessoa escolheu, com a vaga à vista.

    **Era uma tela inteira, e ela não dizia nada.** Depois de provar o e-mail — ou de informar nome
    e CPF —, quem tinha vindo de uma vaga caía num interstício com o título "Tudo certo", uma
    frase, um botão e um link. Não nomeava a seleção, não nomeava a vaga, e não trazia nada que a
    tela seguinte não trouxesse: era um clique cobrado para não informar nada.

    **O clique não sumiu, e não podia sumir.** Abrir rascunho cria registro e pratica ato auditado,
    e é por isso que `inscrever` é POST desde a `009`: executar o destino sozinho ao fim da
    autenticação faria um endereço `?destino=…` compartilhado criar inscrição em nome de quem
    apenas se identificou. O que muda é **onde** o clique acontece — na página da vaga, que nomeia
    o certame, mostra o que a vaga é e já traz o mesmo POST no lugar certo; e, se a inscrição já
    existir, o caminho para continuá-la.

    **Desde a `269` e a `274`, o gesto costuma vir antes daqui**: os botões de "Seus dados" e do
    código dizem a vaga e que a inscrição se abre. Esta página fica para quando eles não puderam
    dizê-lo, ou para quando a vaga não abriu e é preciso explicar.

    Destino que não seja uma vaga nem a página do Edital volta para a lista de inscrições: nada mais
    era oferecido por aqui, e um destino inesperado não é convite a praticar ato nenhum.

    **E a página do Edital, desde a `062`** (`FR-1161`, D-007): quem entra pelo convite "Entrar para
    ver minha situação" volta ao bloco de resultados, onde o convite já leva à inscrição. A
    restrição acima é contra **praticar ato** a partir de um endereço compartilhado; a página do
    Edital é pública, é GET e não pratica ato nenhum. Qualquer outra rota continua indo para a
    lista.

    **E a convocação, desde a `121`** (FR-3878, FR-3879, R-005): a lista fechada tem três rotas —
    a vaga, a página do Edital e a convocação. O link da mensagem leva à convocação, e sem sessão o
    caminho passa pelo acesso; depois do código, a pessoa chega a ela sem passar pela lista. O
    endereço é **reconstruído** pela rota, sem consulta nem fragmento vindos de fora, e não carrega
    autorização: a titularidade é conferida de novo pela própria convocação, ao abrir (`S4`). O nome
    da função ficou, porque três chamadores e dois testes o usam.

    **E a revisão, desde a `180`** (FR-8303): a quarta rota da lista. Quem a revisão mandou a "Seus
    dados" para informar a data de nascimento volta ao envio; é GET e não pratica ato.

    **E as outras páginas da inscrição, desde a `279`** (FR-18402). O link da confirmação prometia
    voltar ao comprovante (181, FR-8357) e caía na lista, porque a rota não estava aqui.
    """
    rota = _rota_do_destino(destino)
    if rota is not None and rota.view_name in PAGINAS_DA_INSCRICAO:
        return reverse(rota.view_name, args=[rota.kwargs["inscricao_id"]])
    if rota is not None and rota.view_name == "portal:selecao":
        selecao = reverse("portal:selecao", args=[rota.kwargs["edital_id"]])
        return f"{selecao}#resultados-titulo"
    if rota is None or rota.view_name != "portal:inscrever":
        return reverse("portal:inscricoes")
    selecao = reverse("portal:selecao", args=[rota.kwargs["edital_id"]])
    return f"{selecao}#vaga-{rota.kwargs['profile_id']}"


def _guardar_a_volta(request, destino, *, dados_guardados=False):
    """Deixa para a página da vaga a mensagem que explica a confirmação (072, FR-1622, FR-1625).

    Só quando o destino é uma vaga: é ali que falta um clique, e é esse clique que a mensagem
    explica. O clique continua — abrir rascunho é POST desde a 009 —, e o que muda é a tela dizer.
    """
    rota = _rota_do_destino(destino)
    if rota is None or rota.view_name != "portal:inscrever":
        return
    request.session[CHAVE_DA_VOLTA] = {
        "edital": str(rota.kwargs["edital_id"]),
        "perfil": str(rota.kwargs["profile_id"]),
        "dados_guardados": dados_guardados,
    }


def _vaga_do_destino(destino):
    """A vaga a caminho da qual a pessoa se identifica — ou `None` (072, FR-1619, FR-1620).

    **Do destino, e nunca do e-mail.** O destino já passou pelas validações de hoje
    (`_destino_seguro`, a rota resolvida), e o que se acrescenta é ler o Perfil na versão vigente do
    Edital: rota que não é de vaga, Edital que não é público e Perfil que não é dele não viram
    contexto. Como nada aqui depende do endereço informado, a resposta continua a mesma exista ou
    não identidade para ele (010, FR-020, FR-021).
    """
    rota = _rota_do_destino(destino) if destino else None
    if rota is None or rota.view_name != "portal:inscrever":
        return None
    try:
        versao = selectors.selecao_publica(edital_id=rota.kwargs["edital_id"])
    except DomainError:
        return None
    conteudo = versao.content
    perfil = next(
        (
            perfil
            for perfil in conteudo.get("profiles") or []
            if str(perfil.get("id")) == str(rota.kwargs["profile_id"])
        ),
        None,
    )
    if perfil is None:
        return None
    numero = f"{conteudo.get('number', '')}/{conteudo.get('year', '')}"
    titulo = conteudo.get("title", "")
    return {
        "perfil": perfil.get("name", ""),
        "numero": numero,
        "titulo": titulo,
        # O título do Edital costuma começar pelo número; dizê-lo duas vezes era "Edital 01/2026 —
        # Edital 01/2026 — …" (o mesmo cuidado da FR-1606 no cartão da vitrine).
        "numero_no_titulo": bool(titulo) and numero in titulo,
    }


def _rota_do_destino(destino):
    try:
        return resolve(urlparse(destino).path)
    except (Resolver404, ValueError):
        # `ValueError`: `http://[` não é endereço que se leia, e chega de quem forja o formulário.
        return None


def _destino_e_vaga(destino):
    rota = _rota_do_destino(destino)
    return rota is not None and rota.view_name == "portal:inscrever"


def _vaga_na_rota(destino):
    """`(Edital, Perfil)` do destino, só pela rota: o conteúdo é de `_vaga_do_destino`."""
    rota = _rota_do_destino(destino) if destino else None
    if rota is None or rota.view_name != "portal:inscrever":
        return None
    return rota.kwargs["edital_id"], rota.kwargs["profile_id"]


def _destino_e_do_preenchimento(destino):
    rota = _rota_do_destino(destino) if destino else None
    return rota is not None and rota.view_name in {"portal:inscricao", "portal:revisao"}


def _destino_e_da_inscricao(destino):
    rota = _rota_do_destino(destino) if destino else None
    return rota is not None and rota.view_name in PAGINAS_DA_INSCRICAO


def _destino_e_convocacao(destino):
    """O destino guardado é a convocação? Só pelo nome da rota (121, FR-3880).

    **Não lê o identificador nem abre a inscrição**: o texto das telas de acesso é o mesmo para o
    identificador real, o inventado e o alheio, e não diz de quem é a convocação nem de qual Edital
    (FR-020 e FR-021 da `010`).
    """
    rota = _rota_do_destino(destino) if destino else None
    return rota is not None and rota.view_name == "portal:convocacao"


def _desafio_provado(request):
    """O desafio cujo código **já foi validado nesta sessão** — a única prova que existe aqui.

    A distinção é a correção de um desvio de autenticação. `CHAVE_DO_ENDERECO` é gravada no POST do
    formulário de acesso, **antes** de qualquer prova: ela diz apenas o que alguém digitou. Só
    `CHAVE_DO_DESAFIO` é gravada depois de o código conferir, e só ela autoriza seguir. Exigir
    `consumido_em` fecha a porta também contra uma sessão forjada com um identificador qualquer.
    """
    identificador = request.session.get(CHAVE_DO_DESAFIO)
    if not identificador:
        return None
    return DesafioDeAcesso.objects.filter(pk=identificador, consumido_em__isnull=False).first()


def _endereco_do_desafio(request, desafio):
    """O endereço como a pessoa o informou — mas só se for o mesmo que ela provou.

    O valor da sessão serve para exibição; a identidade é sempre construída sobre o canônico do
    desafio. Divergindo, o canônico ganha: nenhum dado de sessão decide a quem uma credencial
    pertence.
    """
    informado = request.session.get(CHAVE_DO_ENDERECO, "")
    if informado and canonizar(informado) == desafio.email_canonico:
        return informado
    return desafio.email_canonico


def acesso_reconciliar(request):
    """O convite: encontramos participação anterior — e ele é recusável (FR-050)."""
    desafio = _desafio_provado(request)
    if desafio is None:
        # **Sem prova, nada acontece.** A versão anterior criava identidade a partir do endereço
        # guardado na sessão, que é apenas o que alguém digitou no formulário — bastava informar o
        # e-mail de outra pessoa e abrir esta rota para entrar em nome dela, e ainda prender aquele
        # endereço à identidade do atacante pela restrição de unicidade. Quem não validou código
        # nenhum volta para o começo.
        return redirect(reverse("portal:acesso"))

    informado = _endereco_do_desafio(request, desafio)
    if not associacao.reconciliacao_pendente(desafio):
        # Expirou ou esgotou — mas o código **foi** validado, e nenhum desfecho aqui é beco sem
        # saída (FR-052b).
        #
        # A pergunta é a mesma que a primeira associação já faz: aquele endereço **já** pertence a
        # alguém? Na retomada pertence — é uma credencial da identidade em que a pessoa está — e a
        # resposta é reentrar nela. A versão anterior chamava direto a criação de identidade e só
        # não errava porque a violação de unicidade era capturada e devolvia a dona. Correção por
        # acidente: bastava alguém tornar aquela captura estrita para esta linha passar a criar
        # identidade órfã e trocar a sessão da pessoa por ela, sem que nada acusasse.
        dona = associacao.identidade_da_credencial(desafio.email_canonico)
        return _entrar(
            request,
            dona or associacao.criar_identidade_com(desafio.email_canonico, informado),
            provado_em=desafio.consumido_em,
        )

    contexto = {
        "erro": "",
        "vaga": _vaga_do_destino(request.session.get(CHAVE_DO_DESTINO, "")),
        # Com recuperação aprovada, a frase é outra: foi a instituição que disse que este e-mail
        # abre a conta, e não uma inscrição antiga (237, FR-13930).
        "aprovado_pela_equipe": bool(
            RecuperacaoDeAcesso.aprovadas(timezone.now())
            .filter(email_canonico=desafio.email_canonico)
            .exists()
        ),
    }
    if request.method != "POST":
        return render(request, "portal/acesso_reconciliar.html", contexto)

    if request.POST.get("acao") == "continuar":
        associacao.encerrar_reconciliacao(desafio)
        _avisar(
            request,
            "Tudo certo. Se mudar de ideia, você pode vincular a participação anterior enquanto "
            "não abrir nenhuma inscrição.",
        )
        return _entrar(
            request,
            associacao.criar_identidade_com(desafio.email_canonico, informado),
            provado_em=desafio.consumido_em,
        )

    identidade = associacao.confirmar_cpf(desafio, request.POST.get("cpf", ""))
    if identidade is not None and identidade not in associacao.pelo_historico(
        desafio.email_canonico
    ):
        # **Só a recuperação aprovada alcança a conta que já tem e-mail provado** (237). Decidido
        # pela conta, e não por haver aprovação agora: encerrada neste instante, o caminho de baixo
        # acrescentaria o e-mail a ela.
        return _concluir_a_recuperacao(request, desafio, identidade, informado, contexto)
    if identidade is not None:
        vazia = identidade_do_candidato.identidade_autenticada(request)
        if desafio.finalidade == DesafioDeAcesso.Finalidade.RETOMAR and vazia is not None:
            if not associacao.retomar(vazia=vazia, destino=identidade):
                # A premissa caiu dentro do bloqueio: nasceu inscrição no intervalo. Nada se move.
                contexto["erro"] = (
                    "Não foi possível concluir agora. Sua inscrição em andamento permanece como "
                    "está."
                )
                return render(request, "portal/acesso_reconciliar.html", contexto)
            jornada.juntou_as_contas(vazia.subject, identidade.subject)
        else:
            nucleo_da_identidade.reconciliar(
                identidade,
                email_canonico=desafio.email_canonico,
                email_como_informado=informado,
            )
        associacao.encerrar_reconciliacao(desafio)
        # Sem aviso a outra caixa: a conta que se alcança pelo histórico não tem e-mail provado
        # nenhum, e não há a quem avisar (237, D-001).
        # O momento mais aliviante da jornada acontecia em silêncio: a pessoa confirmava o CPF e
        # caía numa lista que, para ela, podia ser a de sempre. Dizer o que aconteceu é o mínimo.
        _avisar(request, "Pronto: sua participação anterior está aqui.")
        return _entrar(request, identidade, provado_em=desafio.consumido_em)

    if not associacao.reconciliacao_pendente(desafio):
        # Tentativas esgotadas: entra na própria identidade, e o convite morre com o desafio.
        #
        # Com uma frase antes: a pessoa digitava o CPF, apertava confirmar e caía noutra tela sem
        # nenhuma explicação do que tinha acontecido — o desfecho mais confuso do percurso todo.
        _avisar(
            request,
            "Não conseguimos confirmar o CPF desta vez. Sua área está aqui, e você pode tentar "
            "vincular a participação anterior de novo abaixo.",
        )
        return _entrar(
            request,
            associacao.criar_identidade_com(desafio.email_canonico, informado),
            provado_em=desafio.consumido_em,
        )
    contexto["erro"] = (
        "Não foi possível confirmar. Confira os números e tente novamente, ou continue sem "
        "vincular sua participação anterior."
    )
    return render(request, "portal/acesso_reconciliar.html", contexto)


def _concluir_a_recuperacao(request, desafio, identidade, informado, contexto):
    """A titular confirmou: o e-mail aprovado passa a ser o único da conta (237, FR-13931).

    A sessão é renovada com o instante do ato, e não com o da prova: o ato acaba de encerrar todas
    as que vieram antes, e a dela é uma delas.
    """
    feita = recuperacao_de_acesso.efetivar(
        identidade,
        email_canonico=desafio.email_canonico,
        email_como_informado=informado,
    )
    if feita is None:
        contexto["erro"] = "Não foi possível concluir. Sua conta está como estava."
        contexto["falar_com_o_atendimento"] = True
        return render(request, "portal/acesso_reconciliar.html", contexto)
    associacao.encerrar_reconciliacao(desafio)
    _avisar(request, "Pronto: sua conta está aqui. Agora ela abre só por este e-mail.")
    return _entrar(request, feita.conta, provado_em=feita.instante)


def acesso_retomar(request):
    """Retomar a reconciliação recusada por engano — enquanto a identidade estiver vazia (FR-053).

    A janela fecha sozinha assim que a pessoa abre qualquer inscrição, e é isso que torna a
    movimentação segura: não há o que fundir, porque a origem não tem nada.

    Passa por desafio novo, e não pela sessão que já está aberta. São duas razões: a contagem de
    tentativas de CPF mora no desafio, e uma regra só vale para os dois caminhos; e o ato que move
    credenciais e descarta uma identidade merece ser reprovado no instante em que acontece.
    """
    identidade = identidade_do_candidato.identidade_autenticada(request)
    if identidade is None:
        return redirect(reverse("portal:acesso"))
    if not associacao.esta_vazia(identidade):
        # Deixou de ser oferecida. `404` e não `403`: a ação não existe mais para esta identidade.
        raise Http404
    credencial = associacao.credencial_com_correspondencia(identidade)
    if credencial is None:
        raise Http404
    if request.method != "POST":
        return redirect(reverse("portal:inscricoes"))

    recibo, codigo = desafio_de_acesso.solicitar(
        email_canonico=credencial.email_canonico,
        finalidade=DesafioDeAcesso.Finalidade.RETOMAR,
        origem=_origem(request),
    )
    desafio_de_acesso.registrar_envio(
        recibo,
        enviar_codigo(
            para=credencial.email_como_informado,
            codigo=codigo,
            finalidade=DesafioDeAcesso.Finalidade.RETOMAR,
            pedido_id=recibo.desafio_id,
        ),
    )
    request.session[CHAVE_DO_ENDERECO] = credencial.email_como_informado
    request.session[CHAVE_DA_FINALIDADE] = DesafioDeAcesso.Finalidade.RETOMAR
    _guardar_o_pedido(request, recibo, reenvio=False)
    return redirect(reverse("portal:acesso-codigo"))


def _conteudos_publicados(inscricoes):
    """O conteúdo vigente de cada Edital da lista — uma leitura por Edital, e não por inscrição.

    Quem tem três inscrições no mesmo Edital lia a versão consolidada três vezes, e cada leitura
    traz o conteúdo publicado inteiro.

    A exceção capturada é **nomeada**: `DomainError` é o que a ausência de versão vigente produz.
    Capturar `Exception` fazia toda a lista degradar em silêncio diante de qualquer defeito de
    leitura — e escondeu um: a primeira versão lia `.conteudo` num objeto cujo atributo se chama
    `content`, e **toda** linha da lista saía sem Edital e sem Perfil, sem que nada acusasse. Os
    testes não pegaram porque afirmavam a situação e a ação, que continuavam certas. Estreitar a
    captura foi o que revelou o defeito.
    """
    conteudos = {}
    for edital_id in {registro.edital_id for registro in inscricoes}:
        try:
            conteudos[edital_id] = selectors.selecao_publica(edital_id=edital_id).content
        except DomainError:
            # Seleção sem versão vigente não apaga a inscrição da lista: a pessoa continua tendo o
            # que enviou, e o protocolo continua valendo.
            conteudos[edital_id] = None
    return conteudos


def _convocacoes_da_lista(minhas):
    """A convocação vigente de cada inscrição **enviada**, numa leitura por conjunto (059, `D-002`).

    Só as enviadas, porque rascunho não é convocado: quem só tem rascunho não paga consulta nenhuma.
    E **nada do requerimento** — a `029` decidiu que o estado dele se lê na tela dele, e o chamado
    fica a um clique, na convocação.
    """
    from processo_seletivo.convocacao.application.selectors import vigentes_por_inscricao

    return vigentes_por_inscricao(
        [registro.id for registro in minhas if registro.status == Inscricao.Status.SUBMETIDA]
    )


def _passo_pendente_na_lista(registro, conteudo, agora):
    """O passo que falta à pessoa numa Etapa restrita, ou `None` (171, achado de 15/11).

    Devolve o `Passo` inteiro, e não só o nome da Etapa, desde a 177: o cartão diz também até quando
    (FR-8106), e o término já vem no passo, sem consulta a mais.

    O aviso do passo manda a pessoa para esta lista, e o cartão dizia só "Inscrição enviada": quem
    chegava pelo e-mail não via o passo sem abrir o acompanhamento. A derivação é a do
    acompanhamento (`passo_da_etapa`), e só a inscrição que uma Etapa restrita alcança paga as
    consultas dela — as demais não consultam nada a mais (FR-7311).
    """
    if registro.status != Inscricao.Status.SUBMETIDA or conteudo is None:
        return None
    # Terminado o Edital, o passo não falta mais: o acompanhamento já o cala (16/12/2026).
    if registro.edital.status in (Edital.Status.ENCERRADO, Edital.Status.CANCELADO):
        return None
    if not passo_da_etapa._restritas_que_alcancam(conteudo, registro.modality_id, set()):
        return None
    passos = passo_da_etapa.passos_da_inscricao(
        registro,
        conteudo=conteudo,
        resultados_visiveis=resultados_visiveis(registro),
        agora=agora,
    )
    return next((x for x in passos if x.estado == passo_da_etapa.FALTA), None)


def _item_da_lista(
    registro,
    conteudo,
    agora,
    convocacao=None,
    passo=None,
    identificacao=None,
    *,
    suspensao=_LER,
    renuncia=None,
):
    """O que decide a próxima ação de uma inscrição, e nada além disso.

    Perfil e Edital vêm do **conteúdo publicado**, como em toda tela do candidato: é o que foi
    publicado que governa a inscrição, e não a linha de elaboração que a Retificação altera depois.

    A ação principal é uma só por item, e é inequívoca: rascunho se continua, enviada se acompanha
    (`SC-UX-005`). Duas ações lado a lado devolveriam à pessoa a decisão que a lista existe para
    tomar por ela.

    **Com convocação aberta, a ação principal é "Ver convocação"** (059, `D-003`): o prazo corre do
    envio da comunicação, e a lista é para onde a mensagem manda a pessoa. "Acompanhar" continua no
    item, como link — sem ele, quem foi chamado perderia o caminho para o resultado e o recurso.
    Concluída, a convocação vira nota e a ação volta a ser "Acompanhar" (`D-004`).
    """
    from processo_seletivo.convocacao.domain.nomes import CONVOCADO_VENCIMENTO_DECORRIDO

    enviada = registro.status == Inscricao.Status.SUBMETIDA
    # **A cancelada continua na lista** (190, FR-9228): é um ato da pessoa, com comprovante, e
    # sumir com ela faria quem cancelou duvidar de que cancelou. Não é rascunho: não tem prazo nem
    # "Continuar".
    cancelada = registro.status == Inscricao.Status.CANCELADA
    chamada = _convocacao_para_a_tela(convocacao, agora)
    # Com renúncia válida não há convocação aberta para a pessoa: nada mais se espera dela, e "Ver
    # convocação" com prazo a chamaria de volta para o que ela já respondeu (208, FR-11235).
    #
    # Nem com o Processo encerrado: ninguém mais recebe nem registra, e a página diz isso (214,
    # FR-11812). O resultado, quando há, continua dito abaixo.
    aberta = (
        chamada["convocacao"] is not None
        and chamada["desfecho"] is None
        and renuncia is None
        and registro.edital.processo.status not in PROCESSO_FINAL
    )
    fechada = periodo = None
    if conteudo is None:
        perfil, edital, processo = {"nome": "", "codigo": ""}, "", ""
    else:
        perfil = _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id))
        edital = f"Edital {conteudo.get('number', '')}/{conteudo.get('year', '')}".strip("/ ")
        # O nome do processo, e não só o número do Edital. Com uma inscrição, "Edital 01/2026"
        # bastava; com três processos abertos ao mesmo tempo — que é a situação normal de um
        # instituto — ele deixa de identificar qualquer coisa.
        processo = conteudo.get("processoTitle", "")
        if not enviada and not cancelada:
            # O período uma vez só: o rascunho fechado e o prazo do cartão leem o mesmo (177).
            # A suspensão vem da lista, lida uma vez para todos os Editais (194, T-004).
            if suspensao is _LER:
                suspensao = suspensao_aberta(registro.edital_id)
            periodo = periodo_de_inscricoes(conteudo, agora, suspensao=suspensao)
            fechada = _rascunho_fechado(registro, conteudo, agora, periodo=periodo)
    prazo = _prazo_do_cartao(
        enviada=enviada,
        fechada=fechada,
        periodo=periodo,
        agora=agora,
        convocacao=chamada["convocacao"] if aberta else None,
        passo=passo,
        identificacao=identificacao,
    )
    return {
        "id": registro.id,
        "perfil": perfil["nome"],
        "processo": processo,
        "edital": edital,
        "enviada": enviada,
        "cancelada": cancelada,
        "cancelada_em": registro.cancelamento.cancelada_em if cancelada else None,
        "protocolo": registro.protocolo,
        # O rascunho que o prazo fechou não se continua: se consulta (009, FR-032). "Continuar"
        # prometia um envio que o domínio já recusava, e a pessoa só o descobria pela recusa.
        "fechada": fechada,
        "convocacao_aberta": aberta,
        # Aberta e com o prazo vencido: a ação é a mesma, e a frase não pode ser a de quem ainda tem
        # prazo (059, FR-1089, revista em 23/12/2026). O estado já foi lido, sem consulta.
        "convocacao_vencida": aberta and chamada["estado"] == CONVOCADO_VENCIMENTO_DECORRIDO,
        "renuncia": renuncia.rotulo if renuncia is not None else "",
        "passo_pendente": passo.etapa if passo else "",
        "identificacao": identificacao,
        "identificacao_pendente": bool(identificacao and identificacao["pode_enviar"]),
        "prazo": prazo,
        # O rótulo do desfecho é o da FR-1172 da `063`, como no acompanhamento e na convocação, e
        # não a espécie crua (156, FR-6405).
        "convocacao_concluida": situacao_da_inscricao.DESFECHOS.get(
            chamada["desfecho"].especie, chamada["desfecho"].get_especie_display()
        )
        if chamada["desfecho"]
        else "",
        "acao": (
            "Ver cancelamento"
            if cancelada
            else "Ver convocação"
            if aberta
            # O verbo e o objeto (191, FR-9304): "Enviar identificação" não dizia o que enviar.
            else "Enviar documento de identificação"
            if identificacao and identificacao["pode_enviar"]
            else "Acompanhar"
            if enviada
            else "Consultar inscrição"
            if fechada
            else "Continuar inscrição"
        ),
    }


def _prazo_do_cartao(*, enviada, fechada, periodo, agora, convocacao, passo, identificacao=None):
    """O prazo da ação que o cartão oferece, ou `None` (177, FR-8106, D-003).

    Um só, e o da ação principal: com a convocação aberta, é ela que o botão abre; sem ela, o
    passo pendente; no rascunho, o envio. Tudo sai do que a lista já leu — a convocação vigente, o
    passo e o conteúdo publicado —, e o laço continua sem consulta (`test_lista_com_convocacao`).

    **Só o prazo que ainda corre.** O vencimento decorrido não é prazo a cumprir, e "Prazo: até"
    uma data passada pareceria convite; a tela da convocação diz o vencido com a frase dela.
    """
    if convocacao is not None:
        fim = convocacao.vencimento
    elif identificacao is not None and identificacao["pode_enviar"]:
        fim = identificacao["prazo"]
    elif passo is not None:
        fim = passo.fim
    elif not enviada and fechada is None and periodo is not None:
        fim = periodo.fim if periodo.estado == ABERTO else None
    else:
        fim = None
    return fim if fim is not None and fim > agora else None


def _fechamento_para_a_tela(registro, conteudo, agora):
    """O rascunho fechado e o motivo dele, para a frase verdadeira (194, FR-9631, FR-9632)."""
    from processo_seletivo.inscricoes.application.suspensao import fechamento_do_rascunho

    fechada = _rascunho_fechado(registro, conteudo, agora)
    return {
        "fechada": fechada,
        "fechamento": fechamento_do_rascunho(registro.edital, fechada) if fechada else None,
    }


def _rascunho_fechado(registro, conteudo, agora, *, periodo=None):
    """O período, quando o rascunho já não pode ser enviado; `None` enquanto pode (009, FR-032).

    A pergunta é a mesma que o domínio faz ao gravar, anexar e enviar — `recebe_inscricoes` —, e não
    uma releitura do período: um Edital cancelado dentro do prazo também fecha o rascunho, e a tela
    que dissesse "continue" contrariaria a recusa logo adiante.
    """
    if periodo is None:
        return _rascunho_fechado(
            registro,
            conteudo,
            agora,
            periodo=periodo_de_inscricoes(
                conteudo, agora, suspensao=suspensao_aberta(registro.edital_id)
            ),
        )
    # É `recebe_inscricoes` com o período já lido: a lista o lê uma vez e o reusa no prazo (177).
    if edital_recebe_inscricoes(registro.edital.status) and periodo.aberto:
        return None
    return periodo


@require_http_methods(["GET", "POST"])
@resposta_privada
def meus_dados(request):
    """Nome, CPF e data de nascimento, uma vez na vida da identidade — e corrigíveis (FR-008).

    Vive fora da jornada de inscrição de propósito: a `009` não é reaberta, e o que mudou foi de
    onde vêm os dados que ela consome, não a jornada que os usa (P-008). A data entrou com a `180`
    (FR-8300); quem se cadastrou antes chega aqui com nome e CPF já preenchidos e só a data a
    informar (FR-8302, UX-1001).
    """
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    editavel = not nucleo_da_identidade.cpf_congelado(registro)
    data_editavel = nucleo_da_identidade.data_editavel(registro)
    dados = {
        "nome": registro.nome_civil,
        "nome_social": registro.nome_social,
        "nome_social_exibido": registro.nome_social,
        "cpf": formatar_cpf(registro.cpf_normalizado) if registro.cpf_normalizado else "",
        "data_nascimento": formatar_data(registro.data_nascimento),
    }
    contexto = {
        "dados": dados,
        "erros": {},
        "cpf_editavel": editavel,
        "data_editavel": data_editavel,
        # O foco vai para o que falta: quem volta só para informar a data não deve cair no nome,
        # que já está certo (UX-1001).
        "foco_na_data": bool(registro.nome_civil and registro.cpf_normalizado)
        and registro.data_nascimento is None,
        # O que o calendário deixa escolher (191, FR-9346), na data de Brasília, pela regra que o
        # servidor aplica ao guardar. O calendário não decide nada: o servidor confere de novo.
        "limites_da_data": limites_da_data_de_nascimento(timezone.localdate()),
        "vaga": _vaga_do_destino(request.session.get(CHAVE_DO_DESTINO, "")),
        # A vaga desta tela vai no formulário; `promete` é o que o botão diz fazer com ela (269).
        "vaga_da_tela": "",
        "promete": False,
        "conta_da_tela": _marca_da_conta(registro),
        # O responsável só se pede a quem tem menos de 18 anos e informa ou muda o nome social (243,
        # FR-14509). O script o mostra quando é o caso; sem ele, a recusa o traz.
        "hoje": timezone.localdate(),
        "pede_o_responsavel": False,
    }
    if request.method != "POST":
        volta = request.GET.get("destino", "")
        if volta and _destino_e_do_preenchimento(volta):
            # A revisão manda para cá quem precisa informar a data antes do envio, e é para ela que
            # a pessoa volta depois de guardar (FR-8303). Desde a `281`, "Sua inscrição" também,
            # para corrigir a data que conta no desempate. Só as duas: a lista fechada de destinos
            # continua a de `_de_volta_a_vaga`, e um `?destino=` qualquer não é guardado.
            request.session[CHAVE_DO_DESTINO] = volta
        elif _destino_e_da_inscricao(request.session.get(CHAVE_DO_DESTINO, "")):
            # A volta à revisão vale para **esta** visita. Quem desistiu e volta dias depois por
            # "Sua conta" não pode ser levado a uma revisão que nem lembra mais. O mesmo para as
            # outras páginas da inscrição, que outra aba pode ter deixado aqui (279).
            request.session.pop(CHAVE_DO_DESTINO, None)
        # Com o cadastro completo, quem está aqui veio corrigir um dado: o destino de uma vaga
        # esquecido na sessão não pode trocar "corrigir" por "abrir a inscrição" (269).
        if nucleo_da_identidade.falta_o_nucleo(registro):
            contexto |= _da_vaga_na_tela(registro, request.session.get(CHAVE_DO_DESTINO, ""))
        contexto |= _mensagens(request)
        return render(request, "portal/meus_dados.html", contexto)

    # **A conta é a que abriu esta tela** (269, FR-17309). Num computador compartilhado, a aba de
    # quem saiu continua aberta, e salvar gravaria os dados dela na conta de quem entrou depois.
    if "conta" in request.POST or request.POST.get("vaga"):
        if not constant_time_compare(request.POST.get("conta", ""), contexto["conta_da_tela"]):
            _recusar(
                request,
                "Esta tela foi aberta com outra conta, e nada foi salvo. Confira e informe os "
                "seus dados.",
            )
            return redirect(reverse("portal:meus-dados"))
    # **A vaga é a que esta tela mostrou, e não a da sessão** (269, FR-17302): noutra aba, a pessoa
    # pode ter escolhido outra, e o botão daqui nomeava esta.
    pedida = _vaga_do_formulario(request)
    prometeu = bool(request.POST.get("abrir"))
    if _vaga_na_rota(pedida):
        contexto |= _da_vaga_na_tela(registro, pedida)
    dados = {
        campo: request.POST.get(campo, "").strip() for campo in ("nome", "cpf", "data_nascimento")
    }
    dados["nome_social"] = nome_social_da_conta.limpo(request.POST.get("nome_social"))
    # **Só muda o nome social quem o mudou nesta tela** (243). A aba aberta antes traz o valor
    # antigo, e guardar nela outro dado retiraria, sem aviso, o nome informado noutra.
    dados["nome_social_exibido"] = nome_social_da_conta.limpo(
        request.POST.get("nome_social_exibido")
    )
    if dados["nome_social"] == dados["nome_social_exibido"]:
        dados["nome_social"] = dados["nome_social_exibido"] = registro.nome_social
    dados["responsavel_do_nome"] = nome_social_da_conta.limpo(
        request.POST.get("responsavel_do_nome")
    )
    dados["pedido_com_o_responsavel"] = bool(request.POST.get("pedido_com_o_responsavel"))
    if not data_editavel:
        # Congelada, ela volta à tela como estava, e não como o campo somente leitura a reenviou.
        dados["data_nascimento"] = formatar_data(registro.data_nascimento)
    erros = nucleo_da_identidade.recusas(
        dados, cpf_editavel=editavel, data_editavel=data_editavel, hoje=timezone.localdate()
    )
    nascimento = registro.data_nascimento
    if data_editavel and "data_nascimento" not in erros:
        nascimento = ler_data_de_nascimento(dados["data_nascimento"], timezone.localdate())
    do_nome = {
        "novo": dados["nome_social"],
        "atual": registro.nome_social,
        "nascimento": nascimento,
        "hoje": timezone.localdate(),
    }
    contexto["pede_o_responsavel"] = nome_social_da_conta.pede_o_responsavel(**do_nome)
    erros |= nome_social_da_conta.recusas(
        **do_nome,
        nome_civil=dados["nome"],
        responsavel=dados["responsavel_do_nome"],
        declarou=dados["pedido_com_o_responsavel"],
    )
    if erros:
        # O foco vai para a primeira recusa, e não para o campo que faltava antes do POST.
        contexto.update(
            {
                "dados": dados,
                "erros": erros,
                "foco_na_data": list(erros) == ["data_nascimento"],
                # Só quando a recusa é toda do nome social: antes dela vem o que está mais acima.
                "foco_no_nome_social": not set(erros) & {"nome", "cpf", "data_nascimento"},
            }
        )
        return render(request, "portal/meus_dados.html", contexto)

    if prometeu and _vaga_na_rota(pedida):
        # O clique que a medição perdeu, ou que não houve, porque a pessoa chegou por um endereço
        # recebido: daqui a inscrição se abre, e sem isto ela não teria começo (266).
        jornada.clicou(
            request.session,
            _vaga_na_rota(pedida),
            conta=registro,
            recebe=lambda: _versao_que_recebe(*_vaga_na_rota(pedida)) is not None,
        )
    nucleo_da_identidade.gravar_nucleo(
        registro,
        nome=dados["nome"],
        cpf=dados["cpf"],
        data_nascimento=dados["data_nascimento"] if data_editavel else "",
    )
    nome_social_da_conta.gravar(
        registro,
        dados["nome_social"],
        responsavel=dados["responsavel_do_nome"] if contexto["pede_o_responsavel"] else "",
    )
    destino = request.session.pop(CHAVE_DO_DESTINO, "")
    if _vaga_na_rota(pedida):
        jornada.completou_o_cadastro(request.session, _vaga_na_rota(pedida))
        # O destino de outra aba continua dela: esta só gasta o da vaga que mostrou.
        if destino and _vaga_na_rota(destino) != _vaga_na_rota(pedida):
            request.session[CHAVE_DO_DESTINO] = destino
        if prometeu:
            return _abrir_a_prometida(request, registro, pedida, dados_guardados=True)
        return _voltar_a_vaga(request, pedida, dados_guardados=True)
    if destino and _destino_e_vaga(destino):
        jornada.completou_o_cadastro(request.session, _vaga_na_rota(destino))
        # A confirmação vai junto da vaga, e não na tela seguinte qualquer que seja (FR-1625).
        _guardar_a_volta(request, destino, dados_guardados=True)
        return redirect(_de_volta_a_vaga(destino))
    _avisar(request, "Seus dados foram guardados.")
    if destino:
        return redirect(_de_volta_a_vaga(destino))
    return redirect(reverse("portal:inscricoes"))


@require_http_methods(["GET"])
@resposta_privada
def conta(request):
    """Acesso à conta: as credenciais provadas, e qual delas a instituição usa."""
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    return render(
        request,
        "portal/conta.html",
        {"credenciais": list(registro.credenciais.order_by("created_at")), **_mensagens(request)},
    )


@require_http_methods(["POST"])
def conta_adicionar(request):
    """Pede o código para um endereço novo — e não pede CPF (FR-016).

    A recusa de endereço que já pertence a outra identidade não diz **a quem** (FR-017), e por isso
    ela acontece aqui, antes de qualquer mensagem: enviar código para um endereço alheio e recusar
    depois já teria contado a essa pessoa que alguém tentou.
    """
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    informado = request.POST.get("email", "").strip()
    if not endereco_aceitavel(informado):
        _recusar(request, "Informe um e-mail válido.")
        return redirect(reverse("portal:conta"))
    canonico = canonizar(informado)
    if nucleo_da_identidade.pertence_a_outra(registro, canonico):
        _recusar(request, "Não foi possível usar este endereço. Tente outro.")
        return redirect(reverse("portal:conta"))
    if canonico in {item.email_canonico for item in registro.credenciais.all()}:
        _avisar(request, "Este endereço já é seu.")
        return redirect(reverse("portal:conta"))

    recibo, codigo = desafio_de_acesso.solicitar(
        email_canonico=canonico,
        finalidade=DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL,
        origem=_origem(request),
    )
    desafio_de_acesso.registrar_envio(
        recibo,
        enviar_codigo(
            para=informado,
            codigo=codigo,
            finalidade=DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL,
            pedido_id=recibo.desafio_id,
        ),
    )
    request.session[CHAVE_DO_ENDERECO] = informado
    request.session[CHAVE_DA_FINALIDADE] = DesafioDeAcesso.Finalidade.ADICIONAR_CREDENCIAL
    _guardar_o_pedido(request, recibo, reenvio=False)
    return redirect(reverse("portal:acesso-codigo"))


def _avisar_que_entrou(registro, principal, endereco):
    """Avisa a caixa principal de que `endereco` passou a abrir a conta (FR-018b da `010`)."""
    if principal is None:
        return
    avisar_mudanca_de_credencial(
        para=principal.email_como_informado,
        endereco=endereco,
        acao="adicionado",
        atendimento=canal_da_conta.do_registro(registro),
        pessoa=registro.subject,
    )


def _concluir_adicao(request, desafio):
    """Provado o endereço, ele passa a ser credencial de quem está na sessão (FR-016)."""
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    if nucleo_da_identidade.pertence_a_outra(registro, desafio.email_canonico):
        # O endereço passou a ser de outra identidade entre o pedido e a confirmação. Antes isto
        # era recusa silenciosa: o código era gasto, nada acontecia, e a pessoa via a lista sem o
        # endereço e sem explicação. A mensagem é a mesma do pedido — não diz a quem pertence.
        _recusar(request, "Não foi possível usar este endereço. Tente outro.")
    else:
        endereco = _endereco_do_desafio(request, desafio)
        try:
            nucleo_da_identidade.adicionar(
                registro,
                email_canonico=desafio.email_canonico,
                email_como_informado=endereco,
                sessao=identidade_do_candidato.prova_da_sessao(request),
                correlation_id=getattr(request, "correlation_id", ""),
            )
        except nucleo_da_identidade.SessaoEncerrada:
            return redirect(reverse("portal:acesso"))
        _avisar(request, f"{endereco} foi adicionado. Você já pode entrar por ele.")
        # Sem senha, a lista de credenciais **é** a conta: quem consegue anexar um endereço entra
        # por ele para sempre. Este aviso é o único sinal que a titular teria disso.
        principal = next((item for item in registro.credenciais.all() if item.principal), None)
        if principal and principal.email_canonico != desafio.email_canonico:
            _avisar_que_entrou(registro, principal, endereco)
    for chave in (CHAVE_DO_ENDERECO, CHAVE_DA_FINALIDADE, CHAVE_DO_ENVIO, CHAVE_DO_TETO):
        request.session.pop(chave, None)
    return redirect(reverse("portal:conta"))


@require_http_methods(["POST"])
def conta_principal(request, credencial_id):
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    try:
        feito = nucleo_da_identidade.tornar_principal(
            registro, credencial_id, sessao=identidade_do_candidato.prova_da_sessao(request)
        )
    except nucleo_da_identidade.SessaoEncerrada:
        return redirect(reverse("portal:acesso"))
    if not feito:
        raise Http404
    _avisar(request, "Pronto: é por este endereço que a instituição vai falar com você.")
    return redirect(reverse("portal:conta"))


@require_http_methods(["GET", "POST"])
@resposta_privada
def conta_remover(request, credencial_id):
    """Remover pergunta antes — e avisa a caixa principal depois.

    O botão ficava ao lado de "Tornar principal" e apagava a credencial no primeiro clique, sem
    perguntar e sem dizer nada. Errar o alvo custava uma via de acesso, e a pessoa só descobria na
    vez seguinte em que tentasse entrar por aquele endereço.

    A pergunta é um `GET` na mesma rota, no mesmo formato da confirmação de descarte de documento:
    a tela enuncia o que se perde, e só o `POST` executa.
    """
    registro = identidade_do_candidato.identidade_autenticada(request)
    if registro is None:
        return redirect(reverse("portal:acesso"))
    alvo = registro.credenciais.filter(pk=credencial_id).first()
    if alvo is None:
        # Credencial de outra identidade não existe para esta — a mesma recusa que a titularidade
        # produz em toda a área.
        raise Http404
    if request.method == "GET":
        return render(
            request,
            "portal/conta_remover.html",
            {"credencial": alvo, "e_a_ultima": registro.credenciais.count() == 1},
        )

    endereco = alvo.email_como_informado
    try:
        desfecho = nucleo_da_identidade.remover(
            registro,
            credencial_id,
            correlation_id=getattr(request, "correlation_id", ""),
            sessao=identidade_do_candidato.prova_da_sessao(request),
        )
    except nucleo_da_identidade.SessaoEncerrada:
        return redirect(reverse("portal:acesso"))
    if desfecho == nucleo_da_identidade.NAO_E_SUA:
        # Credencial de outra identidade não existe para esta — a mesma recusa que a titularidade
        # produz em toda a área, e não uma mensagem sobre a última credencial dela.
        raise Http404
    if desfecho == nucleo_da_identidade.E_A_ULTIMA:
        # A última não sai: removê-la é apagar o próprio acesso (FR-018). A tela não oferece o
        # botão, e o servidor recusa mesmo assim — esconder não é fronteira de segurança.
        _recusar(request, "Você não pode remover seu último e-mail: é por ele que você entra.")
        return redirect(reverse("portal:conta"))
    # As outras sessões caíram com o endereço; esta é a de quem o removeu (237, FR-13911).
    identidade_do_candidato.renovar_sessao(request, registro.sessoes_desde)
    _avisar(request, f"{endereco} foi removido. Você não entra mais por ele.")
    # Lida **depois** do ato: removida a principal, outra foi promovida, e é a que resta que
    # precisa saber. Ler antes mandaria o aviso justamente para a caixa que acabou de sair.
    principal = registro.credenciais.filter(principal=True).first()
    avisar_mudanca_de_credencial(
        para=principal.email_como_informado if principal else "",
        endereco=endereco,
        acao="removido",
        atendimento=canal_da_conta.do_registro(registro),
        pessoa=registro.subject,
    )
    return redirect(reverse("portal:conta"))


def inscricoes(request):
    """Minhas inscrições — a lista, o estado vazio, e a porta de saída dele."""
    identidade = identidade_do_candidato.identidade_autenticada(request)
    if identidade is None:
        return redirect(reverse("portal:acesso"))
    minhas = list(
        Inscricao.objects.filter(identity_subject=identidade.subject)
        # O cancelamento vem na mesma leitura: a cancelada diz quando foi, sem consulta por item.
        # O Processo também: encerrado, a convocação não tem mais prazo a cumprir (214, FR-11812).
        .select_related("edital__processo", "cancelamento")
        .order_by("-created_at")
    )
    conteudos = _conteudos_publicados(minhas)
    agora = timezone.now()
    convocacoes = _convocacoes_da_lista(minhas)
    # Só quem foi convocado pode ter renunciado (208): sem convocação, nenhuma consulta.
    from processo_seletivo.portal import situacao_da_renuncia

    renuncias = situacao_da_renuncia.das_inscricoes(
        [registro for registro in minhas if registro.id in convocacoes]
    )
    from processo_seletivo.coincidencias.application.evidencias import (
        acoes_por_inscricao,
        pendencias_de_identificacao,
    )
    from processo_seletivo.coincidencias.application.participacao import efeitos_para_identidade

    identificacoes = acoes_por_inscricao(minhas, identity_subject=identidade.subject, agora=agora)
    pendencias = pendencias_de_identificacao(identificacoes, minhas)
    # **A pendência de identificação vem antes da lista, uma vez por acesso** (191, FR-9320,
    # D-003). Ela tem prazo, e um selo entre outros não a fazia ser vista. Só aqui, e não num
    # middleware: quem entrou indo a uma vaga, a uma convocação ou ao comprovante chega aonde ia
    # (FR-9323). "Ver todas as minhas inscrições" (`?todas=1`) conta como ter visto (FR-9324).
    mostrada = identidade_do_candidato.CHAVE_IDENTIFICACAO_MOSTRADA
    if request.GET.get("todas"):
        request.session[mostrada] = True
    elif pendencias and not request.session.get(mostrada):
        request.session[mostrada] = True
        return redirect(reverse("portal:identificacao", args=[pendencias[0]["inscricao_id"]]))
    efeitos_de_cpf = efeitos_para_identidade(inscricoes=minhas, identity_subject=identidade.subject)
    # As suspensões das inscrições de todos os Editais da lista, numa consulta (194, T-004).
    suspensoes = suspensoes_abertas({registro.edital_id for registro in minhas})
    itens = []
    for registro in minhas:
        item = _item_da_lista(
            registro,
            conteudos.get(registro.edital_id),
            agora,
            convocacoes.get(registro.id),
            passo=(
                None
                # Quem perdeu o efeito ou renunciou não tem passo a cumprir, como no acompanhamento.
                if registro.id in renuncias
                or (efeitos_de_cpf.get(registro.id) or {}).get("sem_efeito")
                else _passo_pendente_na_lista(registro, conteudos.get(registro.edital_id), agora)
            ),
            identificacao=identificacoes.get(registro.id),
            suspensao=suspensoes.get(registro.edital_id),
            renuncia=renuncias.get(registro.id),
        )
        item["efeito_de_cpf"] = efeitos_de_cpf.get(registro.id)
        itens.append(item)
    por_id = {item["id"]: item for item in itens}
    return render(
        request,
        "portal/inscricoes.html",
        {
            "inscricoes": itens,
            # O bloco do topo, na ordem da FR-9322 (FR-9321): o cartão de cada uma, para o nome
            # do processo e do Edital, e o prazo da própria pendência.
            "pendencias_de_identificacao": [
                {"inscricao": por_id[item["inscricao_id"]], "prazo": item["prazo"]}
                for item in pendencias
            ],
            # O convite de retomada só aparece para quem pode aceitá-lo: identidade sem inscrição
            # alguma e com um endereço que consta de participação anterior de outra identidade. A
            # lista já foi materializada acima; perguntar de novo ao banco seria consulta a mais.
            "pode_retomar": bool(
                not minhas and associacao.credencial_com_correspondencia(identidade)
            ),
            # Um e-mail só, com inscrição enviada: é quem tem o que perder, e a caixa ainda abre
            # (237, FR-13900). As credenciais já vieram com a conta.
            "convidar_segundo_email": len(identidade.credenciais.all()) == 1
            and any(registro.status == Inscricao.Status.SUBMETIDA for registro in minhas),
            **_mensagens(request),
        },
    )


@require_http_methods(["POST"])
def sair(request):
    """Encerra a identidade **e o que ela deixou a caminho**.

    Só a identidade saía: o destino guardado pelo acesso ficava na sessão. Num computador
    compartilhado, quem entrasse depois por "Minhas inscrições" via a vaga de quem tinha saído, e
    depois do código caía em "Seus dados" a caminho dela. O pedido de código em curso, a volta à
    vaga e as mensagens pendentes eram de quem saiu, e saem junto.
    """
    identidade_do_candidato.encerrar(request)
    jornada.esquecer(request.session)
    for chave in (
        CHAVE_DO_ENDERECO,
        CHAVE_DO_DESAFIO,
        CHAVE_DA_FINALIDADE,
        CHAVE_DO_DESTINO,
        CHAVE_DO_ENVIO,
        CHAVE_DO_TETO,
        CHAVE_DA_VOLTA,
        CHAVE_DO_AVISO,
        CHAVE_DA_RECUSA,
    ):
        request.session.pop(chave, None)
    return redirect(_destino_seguro(request, reverse("portal:vitrine")))


def _marca_da_conta(registro) -> str:
    """O que liga o formulário à conta que o abriu, sem escrever nele quem ela é."""
    return salted_hmac("portal.seus-dados", registro.subject).hexdigest()


def _da_vaga_na_tela(registro, destino) -> dict:
    """A vaga que "Seus dados" nomeia, e se o botão pode prometer abrir a inscrição nela (269).

    Ele só promete o que o toque cumpre: com a vaga sem receber, o limite atingido ou a inscrição já
    enviada, o botão guarda os dados e leva à página da vaga, que é quem explica.
    """
    rota = _vaga_na_rota(destino)
    vaga = _vaga_do_destino(destino)
    if vaga is None:
        return {"vaga": None, "vaga_da_tela": "", "promete": False}
    edital_id, perfil_id = rota
    return {
        "vaga": vaga,
        "vaga_da_tela": reverse("portal:inscrever", args=rota),
        "promete": _versao_que_recebe(edital_id, perfil_id) is not None
        and not _no_limite(registro, edital_id)
        and not Inscricao.objects.filter(
            identity_subject=registro.subject,
            edital_id=edital_id,
            profile_id=perfil_id,
            status=Inscricao.Status.SUBMETIDA,
        ).exists(),
        "outra_vaga": reverse("portal:selecao", args=[edital_id]),
    }


def _no_limite(registro, edital_id) -> bool:
    """Já enviou todas as inscrições que o Edital admite por pessoa (015, FR-063)."""
    conteudo = selectors.selecao_publica(edital_id=edital_id).content
    return teto_de_inscricoes(conteudo) is not None and teto_atingido(
        conteudo,
        enviadas=Inscricao.objects.filter(
            identity_subject=registro.subject,
            edital_id=edital_id,
            status=Inscricao.Status.SUBMETIDA,
        ).count(),
    )


def _o_que_segue(conteudo, inscricao, *, falta_o_requerimento) -> dict:
    """O que a caixa da situação e o pé da página dizem do envio (288).

    Com os documentos anexados, a próxima tela só envia se a concorrência foi escolhida e se o
    Requerimento de Matrícula não falta. Quem já enviou todas as que o Edital admite não envia esta.
    """
    no_limite = _no_limite_do_edital(conteudo, inscricao)
    return {
        "no_limite": no_limite,
        "so_falta_enviar": not (
            no_limite or falta_o_requerimento or _falta_a_concorrencia(conteudo, inscricao)
        ),
    }


def _no_limite_do_edital(conteudo, inscricao) -> bool:
    """O rascunho de quem já enviou todas as que o Edital admite: a ele não se diz "envie até"."""
    return teto_de_inscricoes(conteudo) is not None and teto_atingido(
        conteudo, enviadas=outras_enviadas_no_edital(inscricao)
    )


def _abrir_a_prometida(request, registro, pedida, *, dados_guardados=False):
    """Abre a inscrição que o botão prometeu: o de "Seus dados" (269) ou o do código (274).

    Os dados, se havia, já estão guardados, e nada daqui os desfaz. O prazo e a suspensão quem
    confere é o comando, que assim recusa e registra como no clique da página da vaga; o limite ele
    não confere ao abrir, e por isso se pergunta antes.
    """
    edital_id, profile_id = _vaga_na_rota(pedida)
    try:
        if _no_limite(registro, edital_id):
            return _voltar_a_vaga(request, pedida, dados_guardados=dados_guardados)
        inscricao = _abrir(request, registro, edital_id, profile_id)
    except DomainError:
        return _voltar_a_vaga(request, pedida, dados_guardados=dados_guardados)
    enviada = inscricao.status != Inscricao.Status.RASCUNHO
    # O rascunho que já existia se devolve mesmo com o prazo encerrado, e aí ele não está aberto: a
    # página dele é quem explica.
    aberta = not enviada and _versao_que_recebe(edital_id, profile_id) is not None
    # Aberta, a própria página diz: o nome e o CPF estão lá, com "ainda não enviada" (288).
    if dados_guardados and not aberta:
        _confirmar_o_ato(request, "Seus dados foram salvos.")
    elif enviada:
        _confirmar_o_ato(request, "Você já enviou a inscrição nesta vaga.")
    return redirect(reverse("portal:inscricao", args=[inscricao.id]))


def _voltar_a_vaga(request, destino, *, dados_guardados):
    """A página da vaga, que diz por que ela não abriu — ou a lista, se a vaga não existe mais."""
    if _vaga_do_destino(destino) is None:
        saiu = "A vaga que você tinha escolhido não está mais no Edital."
        _avisar(request, f"Seus dados foram guardados. {saiu}" if dados_guardados else saiu)
        return redirect(reverse("portal:inscricoes"))
    _guardar_a_volta(request, destino, dados_guardados=dados_guardados)
    return redirect(_de_volta_a_vaga(destino))


def _abrir(request, registro, edital_id, profile_id):
    """O ato de abrir a inscrição, para os dois gestos que o pedem."""
    with tentativas.observar(
        atos.ABRIR_INSCRICAO,
        pessoa=registro.subject,
        edital_id=edital_id,
        perfil=str(profile_id),
    ):
        return abrir_inscricao(
            identidade=identidade_do_candidato.contrato_de(registro),
            edital_id=edital_id,
            profile_id=profile_id,
            correlation_id=getattr(request, "correlation_id", ""),
        )


def _versao_que_recebe(edital_id, profile_id):
    """A versão vigente, se a vaga existe nela e recebe inscrição agora; senão, `None`."""
    try:
        versao = selectors.selecao_publica(edital_id=edital_id)
    except DomainError:
        return None
    if _perfil_do_conteudo(versao.content, profile_id) and recebe_inscricoes(
        status=versao.edital.status,
        conteudo=versao.content,
        agora=timezone.now(),
        suspensao=suspensao_aberta(edital_id),
    ):
        return versao
    return None


@require_http_methods(["POST"])
def inscrever(request, edital_id, profile_id):
    """Começa — ou retoma — a inscrição naquela vaga.

    POST, e não link: abrir rascunho cria registro e pratica ato auditado, e isso não é o que um
    GET significa. Quem não está identificado vai identificar-se e **volta para cá** (FR-025).
    """
    registro = identidade_do_candidato.identidade_autenticada(request)
    aqui = reverse("portal:inscrever", args=[edital_id, profile_id])
    jornada.clicou(
        request.session,
        (edital_id, profile_id),
        conta=registro,
        completo=registro is not None and not nucleo_da_identidade.falta_o_nucleo(registro),
        recebe=lambda: _versao_que_recebe(edital_id, profile_id) is not None,
    )
    if registro is None:
        return redirect(f"{reverse('portal:acesso')}?destino={aqui}")
    if nucleo_da_identidade.falta_o_nucleo(registro):
        # Nome e CPF são pedidos aqui, e só aqui: quem veio olhar a vitrine não precisa entregar
        # dado pessoal, e quem veio da `009` nunca chega a ver esta tela (FR-005).
        request.session[CHAVE_DO_DESTINO] = aqui
        return redirect(reverse("portal:meus-dados"))
    inscricao = _abrir(request, registro, edital_id, profile_id)
    return redirect(reverse("portal:inscricao", args=[inscricao.id]))


@require_http_methods(["GET", "POST"])
@resposta_privada
def inscricao(request, inscricao_id):
    """`Sua inscrição` — uma tela, e o que ela precisa saber vem do conteúdo publicado.

    Nome, CPF e e-mail chegam da identidade e aparecem como **informação**, não como campo
    desabilitado sem explicação (FR-037). O bloco de concorrência só existe quando há escolha
    relevante: um Perfil sem modalidade declarada não faz pergunta nenhuma (FR-038, FR-039).

    **Sem sessão, o acesso, e a volta para cá** (279, FR-18400): quem deixou a página aberta e a
    recarregava lia "Recurso não encontrado", como se a inscrição tivesse sumido.
    """
    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    identidade = identidade_do_candidato.identidade_da_sessao(request)
    registro = Inscricao.objects.filter(pk=inscricao_id).select_related("edital").first()
    if registro is None:
        # A **mesma** recusa que a titularidade produz, e não um 404 do framework: dois corpos
        # diferentes com o mesmo status continuam dizendo qual identificador existe. Indistinguível
        # é o requisito; igual status não basta (FR-071).
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    exigir_titularidade(registro, identidade)
    versao = selectors.selecao_publica(edital_id=registro.edital_id)
    if registro.status == Inscricao.Status.CANCELADA:
        # A cancelada não se edita nem se confere como enviada: a tela dela é a do resultado do
        # cancelamento, com os dois comprovantes (190, FR-9228).
        return redirect(reverse("portal:inscricao-cancelada", args=[registro.id]))
    if registro.status == Inscricao.Status.SUBMETIDA:
        # Enviada não se edita (FR-075). O que esta tela passa a fazer é o que a `010` prometeu:
        # mostrar exatamente o que o sistema recebeu.
        return _conferencia(request, registro, versao)
    conteudo = versao.content
    perfil = _perfil_do_conteudo(conteudo, registro.profile_id)
    erros = []
    # O grupo de prioridade, só no Edital que os declara (204, FR-10807). Como o telefone, a falta é
    # dita junto ao campo, e só quando a pessoa segue para a revisão.
    grupo_marcado = str(registro.grupo_id or "")
    falta_o_grupo = ""
    # O que a pessoa digitou volta ao campo mesmo quando recusado (SC-UX-007): ler o valor do
    # banco depois de uma recusa apagaria o que ela acabou de escrever.
    telefone_no_campo = registro.telefone
    # A recusa do telefone é dita **junto ao campo**, e o foco vai para ele (206, FR-11003): quem
    # esqueceu o telefone precisa cair onde ele se digita, e não no alto da página.
    telefone_recusado = ""
    # A pergunta sobre onde a pessoa mora, só no Edital que a faz aqui (205). `None` onde não há
    # pergunta: a página sai como sempre foi, e o que vier no `POST` não é lido (FR-10918).
    onde_mora = _onde_mora_nos_campos(request, conteudo, registro)
    # Os dados que o Edital exige e a classificação lê, pedidos aqui desde a `280`. As recusas
    # dizem, por dado, o que há de errado com o que a pessoa escreveu.
    fatos_exigidos = fatos_do_edital.do_perfil(conteudo, registro.profile_id)
    fatos_digitados = _fatos_do_formulario(request, fatos_exigidos)
    # Os que esta tela não mudou ficam de fora da gravação: outra aba pode já os ter corrigido.
    fatos_mudados = {
        chave: valor
        for chave, valor in fatos_digitados.items()
        if request.POST.get(f"antes-fato-{chave}") != valor
    }
    fatos_recusados = {}
    descartes = []
    if request.method == "POST":
        # A mudança de modalidade que invalida documento já enviado é confirmada antes, com a
        # lista do que se perde: nada some em silêncio, e nada é reaproveitado em silêncio
        # (FR-031).
        descartes = descartes_por_mudanca_de_modalidade(
            conteudo, registro, request.POST.get("modalidade", "").strip() or None
        )
        if descartes and not request.POST.get("confirmar_descarte"):
            return render(
                request,
                "portal/descarte.html",
                {
                    "inscricao": registro,
                    "selecao": _selecao(versao),
                    "descartes": descartes,
                    "modalidade": request.POST.get("modalidade", "").strip(),
                    "telefone": request.POST.get("telefone", "").strip(),
                    "grupo": request.POST.get("grupo", "").strip(),
                    "onde_mora": onde_mora,
                    "fatos": list(fatos_mudados.items()),
                    # Levada adiante para que confirmar o descarte devolva a pessoa para onde ela
                    # estava indo: guardar a escolha volta à tela da inscrição; avançar vai à
                    # revisão. Perder isto na confirmação mandaria todo mundo para a revisão.
                    "acao": request.POST.get("acao", ""),
                },
            )
        telefone_no_campo = telefone = request.POST.get("telefone", "").strip()
        if not telefone_valido(telefone):
            # Recusado, e não aparado: um telefone truncado é pior do que nenhum — a equipe liga
            # para um número que não existe e conclui que a pessoa desistiu.
            telefone_recusado = RECUSA_DO_TELEFONE_INVALIDO
        guardando = request.POST.get("acao") == "guardar"
        grupo_marcado = request.POST.get("grupo", "").strip()
        if not guardando and not grupo_marcado and grupos_de_prioridade.tem_grupos(conteudo):
            falta_o_grupo = FALTA_ESCOLHER_O_GRUPO
        fatos_recusados = _recusas_dos_fatos(
            registro, fatos_exigidos, fatos_digitados, faltar_e_recusa=not guardando
        )
        onde_mora_pela_metade = False
        if onde_mora is not None:
            # Conferida aqui também para que as duas recusas apareçam juntas: corrigir o telefone
            # para então descobrir o município custaria uma ida a mais.
            try:
                residencia.ler(onde_mora["estado"], onde_mora["municipio"])
            except DomainError as exc:
                # **Guardar não é avançar** (205): quem envia é o seletor de modalidade, sozinho, e
                # a pessoa pode estar no meio do município. Recusar ali deixava a modalidade sem
                # gravar e a lista de documentos da antiga; quem confere é "Revisar inscrição".
                if guardando:
                    onde_mora_pela_metade = True
                else:
                    erros.append(exc.detail)
                    onde_mora["recusa"] = exc.detail
        if not erros and not telefone_recusado:
            try:
                registro = gravar_dados(
                    descartes_confirmados=[descarte["id"] for descarte in descartes],
                    identidade=identidade,
                    inscricao=registro,
                    dados={
                        "nome_civil": identidade.nome_civil,
                        "cpf": identidade.cpf,
                        "email": identidade.email,
                        # Guardado numa forma só, como o CPF: `(27) 99999-0000`, venha como vier.
                        "telefone": formatar_telefone(telefone)[:LIMITE_DO_TELEFONE],
                        "modality_id": request.POST.get("modalidade", "").strip(),
                        "grupo_id": grupo_marcado,
                        # Guardar a modalidade não apaga: o número com uma letra a mais chega
                        # vazio, e o último valor bom continua no rascunho.
                        "fatos": {
                            chave: valor
                            for chave, valor in fatos_mudados.items()
                            if valor or not guardando
                        },
                        **(
                            {"residencia": onde_mora}
                            if onde_mora is not None and not onde_mora_pela_metade
                            else {}
                        ),
                    },
                    correlation_id=getattr(request, "correlation_id", ""),
                )
                if guardando:
                    # A escolha da modalidade era guardada só ao avançar, e a lista de documentos
                    # só era recalculada ali. Quem escolhia a modalidade reservada continuava
                    # vendo dois documentos e o aviso verde de "todos enviados" — e descobria o
                    # terceiro na revisão, quando já se considerava pronta; quem saía e voltava
                    # reencontrava o campo em branco. Guardar na hora e recarregar resolve as duas
                    # coisas, e o redirecionamento evita que atualizar a página reenvie o POST.
                    request.session[CHAVE_DA_ESCOLHA] = True
                    # Com o município pela metade, a página sai daqui mesmo: o redirecionamento
                    # leria o banco e apagaria o que a pessoa estava escrevendo (SC-UX-007).
                    if not onde_mora_pela_metade and not fatos_recusados:
                        # De volta ao ponto em que ela escolheu, e não ao alto da página (276).
                        inscricao_dela = reverse("portal:inscricao", args=[registro.id])
                        return redirect(f"{inscricao_dela}#concorrencia")
                elif telefone and not falta_o_grupo and not fatos_recusados:
                    return redirect(reverse("portal:revisao", args=[registro.id]))
            except DomainError as exc:
                erros.append(exc.detail)
        if not telefone and not guardando:
            # **Gravado o resto, e só então recusado** (206, FR-11002, FR-11003). A tela relê a
            # modalidade do banco: recusar antes de gravar devolveria a escolha anterior a quem só
            # esqueceu o telefone, e a lista de documentos não seria recalculada. Guardar a escolha
            # continua não exigindo telefone — a exigência é do envio, e é o comando que a decide;
            # aqui ela é só antecipada, na tela em que o campo está. Fora do bloco da gravação, para
            # sair junto da recusa do município (205): corrigir um para então descobrir o outro
            # custaria uma ida a mais.
            telefone_recusado = RECUSA_DO_TELEFONE_AUSENTE
    elif not telefone_no_campo:
        # Rascunho sem telefone — os de antes da `206`, e os que passaram primeiro pelo
        # Requerimento —: o campo recebe um ponto de partida, e **nada é gravado** até a pessoa
        # seguir (FR-11013, FR-11014).
        telefone_no_campo = _telefone_de_partida_na_tela(registro)
    modalidades = _modalidades_ofertadas(conteudo, perfil, registro)
    if (
        erros or telefone_recusado or falta_o_grupo or fatos_recusados
    ) and "modalidade" in request.POST:
        # A recusa de um campo não desfaz a escolha de outro (SC-UX-007): sem isto, corrigir o
        # município devolvia a modalidade à que estava gravada, sem dizer nada.
        escolhida = request.POST["modalidade"].strip()
        modalidades = [{**item, "selecionada": item["id"] == escolhida} for item in modalidades]
    agora = timezone.now()
    exigido = disponibilidade_do_requerimento.exigido_na_inscricao(conteudo)
    cartao_do_requerimento = _cartao_do_requerimento(request, registro, conteudo)
    return render(
        request,
        "portal/inscricao.html",
        {
            "inscricao": registro,
            "selecao": _selecao(versao, agora),
            **_fechamento_para_a_tela(registro, conteudo, agora),
            **_o_que_segue(
                conteudo,
                registro,
                falta_o_requerimento=exigido and not cartao_do_requerimento["requerimento_enviado"],
            ),
            "perfil": _perfil_legivel(perfil),
            "telefone_no_campo": telefone_no_campo,
            "telefone_recusado": telefone_recusado,
            "onde_mora": onde_mora,
            "cpf_do_candidato": formatar_cpf(registro.cpf),
            "grupos": _grupos_ofertados(conteudo, grupo_marcado),
            "falta_o_grupo": falta_o_grupo,
            "fatos": _fatos_nos_campos(registro, fatos_exigidos, fatos_digitados, fatos_recusados),
            "nascimento_do_cadastro": _nascimento_do_cadastro(
                request, perfil, fatos_exigidos, identidade
            ),
            "modalidades": modalidades,
            "concorre_tambem_a_ampla": any(m["ampla"] for m in modalidades)
            and any(not m["ampla"] for m in modalidades),
            "alguma_explicada": any(m["explicada"] for m in modalidades),
            "escolha_guardada": request.session.pop(CHAVE_DA_ESCOLHA, False),
            # Sem a ampla sem Modalidade entre as opções, o vazio é recusa, e não resposta.
            "escolha_obrigatoria": all(modalidade["id"] for modalidade in modalidades),
            "modalidade_unica": _modalidade_unica(conteudo, perfil),
            "identidade": identidade,
            "erros": erros,
            "documentos": _documentos(conteudo, registro),
            # **O cartão do requerimento anuncia o bloqueio antes da tentativa** (`UX-054`, 029).
            # As duas perguntas vêm da política do domínio: a tela não decide nem uma nem outra, e
            # o comando recusa por si quem chegar sem passar por aqui (Princípio IV).
            "requerimento_exigido": exigido,
            **cartao_do_requerimento,
            "descartes": descartes,
            "etapas": etapas_ate(0),
            **_mensagens(request),
        },
    )


def _fatos_do_formulario(request, exigidos):
    """`{dado: o que veio}`, só dos que o Edital exige e que **estavam** no formulário (280).

    O que faltou no pedido não é campo limpo: a página pode ter sido aberta antes da Retificação que
    acrescentou o dado, e quem não o viu não o apagou.
    """
    return {
        str(fato["id"]): request.POST[f"fato-{fato['id']}"].strip()
        for fato in fatos_do_edital.a_perguntar(exigidos)
        if f"fato-{fato['id']}" in request.POST
    }


def _recusas_dos_fatos(registro, exigidos, digitados, *, faltar_e_recusa):
    """`{dado: frase}`. Guardar a escolha da modalidade não cobra o que ainda está em branco."""
    guardados = fatos_do_edital.ainda_valem(exigidos, registro.fatos_do_rascunho)
    recusas = {}
    for fato in fatos_do_edital.a_perguntar(exigidos):
        chave = str(fato["id"])
        valor = digitados.get(chave, guardados.get(chave, {}).get("valor", ""))
        recusado = fatos_do_edital.recusa(fato, valor)
        if recusado and (valor or faltar_e_recusa):
            recusas[chave] = recusado[1]
    return recusas


def _fatos_nos_campos(registro, exigidos, digitados, recusados):
    """Cada dado com o valor que a pessoa escreveu agora ou, sem isso, o do rascunho."""
    guardados = fatos_do_edital.ainda_valem(exigidos, registro.fatos_do_rascunho)
    primeiro = next((str(f["id"]) for f in exigidos if str(f["id"]) in recusados), "")
    return [
        {
            **fato,
            **fatos_do_edital.limites(fato["type"]),
            "valor": digitados.get(
                str(fato["id"]), guardados.get(str(fato["id"]), {}).get("valor", "")
            ),
            # O valor de que a tela partiu, para ela não devolver o que outra aba já mudou.
            "guardado": guardados.get(str(fato["id"]), {}).get("valor", ""),
            "recusa": recusados.get(str(fato["id"]), ""),
            "foco": str(fato["id"]) == primeiro,
            # Só ajuda de leitura: quem soma experiência erra entre anos e meses.
            "em_meses": "meses" in (fato.get("label") or "").casefold(),
        }
        for fato in fatos_do_edital.a_perguntar(exigidos)
    ]


def _nascimento_do_cadastro(request, perfil, exigidos, identidade):
    """A data que o Edital lê do cadastro, para a pessoa ver e corrigir antes de enviar (281)."""
    fato = next((f for f in exigidos if f.get("type") == tipos_de_dado.NASCIMENTO), None)
    if fato is None:
        return None
    conta = identidade_do_candidato.identidade_autenticada(request)
    return {
        "nome": fato.get("label", ""),
        "data": identidade.data_nascimento,
        "desempata": str(fato["id"]) in tipos_de_dado.usados_no_desempate(perfil),
        # Congelada com o CPF desde a primeira inscrição enviada (180, D-001): quem a corrige é a
        # instituição, e a tela diz a quem pedir em vez de levar a um campo fechado.
        "corrigivel": conta is not None and nucleo_da_identidade.data_editavel(conta),
    }


def _onde_mora_nos_campos(request, conteudo, registro):
    """O que os dois campos de "onde você mora" mostram, ou `None` se o Edital não pergunta aqui.

    No `POST`, o que foi digitado; no `GET`, o que está guardado. `preenchido` diz a origem à pessoa
    (205, contrato de telas) e só vale enquanto ela não gravou nada: o rascunho recém-criado está na
    revisão 1, e a primeira gravação já é a resposta dela.
    """
    if pergunta_do_municipio.onde_se_pergunta(conteudo) != pergunta_do_municipio.NA_INSCRICAO:
        return None
    if request.method == "POST":
        campos = {
            "estado": request.POST.get("residencia-estado", "").strip(),
            "municipio": request.POST.get("residencia-municipio", "").strip(),
        }
    else:
        campos = residencia.da_inscricao(registro).campos()
    return {
        **campos,
        "preenchido": bool(
            request.method == "GET" and registro.revision == 1 and registro.residencia_especie
        ),
        "estados": estados_do_brasil(),
        "outras": residencia.OPCOES_SEM_MUNICIPIO,
    }


def _conferencia(request, registro, versao):
    """`Minha inscrição` — o que o sistema recebeu, sem redigitar e sem reenviar nada (FR-067).

    **Lida da versão aceita, e não da vigente.** O ato aconteceu sob uma versão; ler a de hoje
    faria o Perfil e a modalidade conferidos mudarem depois de uma Retificação, e uma conferência
    que se reescreve não confere coisa alguma — é a mesma razão pela qual o comprovante já lê a
    aceita.

    **Reusa `_dados_do_comprovante`.** A página de conferência e o comprovante são duas
    apresentações do mesmo ato; montá-los de fontes diferentes faria os dois divergirem na primeira
    mudança, e o candidato teria uma tela e um papel que não dizem a mesma coisa. O que esta tela
    acrescenta é o acesso ao arquivo, que o comprovante não oferece.
    """
    aceita = registro.versao_aceita or versao
    conteudo = aceita.content
    dados = _dados_do_comprovante(
        request, registro, conteudo, aceita, nomes=linhas_do_nome(registro, rotulo="Candidato")
    )
    documentos = [
        {
            "requisito": linha["nome"],
            "requisito_id": linha["id"],
            "arquivo": linha["enviado"].nome_original,
            "tamanho": linha["tamanho"],
            "quando": linha["enviado"].uploaded_at,
            "resumo": linha["enviado"].content_hash,
        }
        for linha in _documentos(conteudo, registro)["linhas"]
        if linha["enviado"]
    ]
    return render(
        request,
        "portal/inscricao_enviada.html",
        {
            "inscricao": registro,
            # Os que o comprovante não diz: os outros já vêm entre os campos dele (282).
            "dados_exigidos": [
                (nome, valor)
                for nome, valor, no_papel in _fatos_informados(conteudo, registro)
                if not no_papel
            ],
            # **O começo da tela sai da versão vigente** (177, FR-8110, D-008), como o do
            # Acompanhamento: as duas telas são irmãs e levam o mesmo cabeçalho, e depois de uma
            # Retificação que renomeie o Perfil ou o Processo, ler a aceita aqui e a vigente lá
            # mostrava dois nomes para a mesma inscrição. "O que você informou" continua na
            # aceita, porque é a conferência do ato.
            "selecao": _selecao(versao),
            "perfil_da_inscricao": _perfil_legivel(
                _perfil_do_conteudo(versao.content, registro.profile_id)
            )["nome"],
            "campos": _com_onde_mora(dados["campos"], registro),
            "documentos": documentos,
            "codigo_de_verificacao": dados["codigo_de_verificacao"],
            "cancelamento": _oferta_de_cancelamento(registro, versao),
            # A recusa do cancelamento volta para cá (190, UX-1152), e é aqui que ela é dita.
            **_mensagens(request),
            # **O Requerimento enviado *na inscrição* continua a um clique** (189, FR-9110): a
            # auditoria o achou alcançável só pela URL depois da inscrição enviada.
            "requerimento_enviado_na_inscricao": _requerimento_enviado_na_inscricao(
                registro, versao.content
            ),
        },
    )


def _com_onde_mora(campos, registro):
    """A resposta sobre onde mora entra na conferência, e **não** no comprovante (205, FR-10934).

    A conferência é da pessoa; o comprovante circula — vai à mensagem, ao papel e a quem ela o
    entregar —, e onde alguém mora não prova inscrição nenhuma.
    """
    onde = residencia.em_palavras(registro)
    if not onde:
        return campos
    juntos = []
    for rotulo, valor in campos:
        if rotulo == "Enviada em":
            juntos.append(("Onde mora", onde))
        juntos.append((rotulo, valor))
    return juntos


def _oferta_de_cancelamento(registro, versao=None):
    """O que a conferência diz sobre cancelar: o link, ou até quando era possível (190, FR-9228).

    É cortesia, e não fronteira: o comando confere de novo, sob trava. Depois de um ato que fecha o
    universo (FR-9202) a tela não oferece nada nem explica nada — o prazo talvez ainda corra, por
    uma Retificação, e "o prazo terminou" seria falso. Sem `versao`, a pergunta lê a vigente, como
    o comando (191).
    """
    from processo_seletivo.inscricoes.application import cancelamento

    admitida = cancelamento.admissao(
        registro, agora=timezone.now(), conteudo=versao.content if versao else None
    )
    if admitida.admitido:
        # Suspensas as inscrições, a titular ainda cancela (194, `Q-SUS-6`); a tela diz por quê.
        suspensao = suspensao_aberta(registro.edital_id)
        return {
            "pode": True,
            "fim": admitida.fim,
            "suspensa_desde": suspensao.desde if suspensao is not None else None,
        }
    if admitida.motivo == cancelamento.FORA_DO_PRAZO:
        return {"pode": False, "fim": admitida.fim}
    return None


# ---------------------------------------------------------------------------
# Acompanhamento (010). Duas linhas de informação que não se confundem: o que aconteceu **com a
# pessoa** e o que está marcado **para o processo** (FR-076).
# ---------------------------------------------------------------------------


def _fatos_da_participacao(registro):
    """O que aconteceu com **esta** inscrição — e só o que aconteceu (FR-077).

    Hoje há um fato, e é o envio. Resultado de etapa, deferimento e convocação são de features que
    ainda não existem, e a `010` não os inventa: uma linha que diz "sua análise foi concluída"
    porque o Cronograma chegou à data final da Etapa é uma afirmação sobre a pessoa que ninguém
    fez. É o erro que a `FR-077` nomeia, e a forma desta função é o que o impede — ela lê a
    Inscrição, e não o calendário.
    """
    fatos = []
    if registro.submitted_at:
        fatos.append({"rotulo": "Inscrição enviada", "quando": registro.submitted_at})
    return fatos


@require_http_methods(["GET"])
@resposta_privada
def acompanhamento(request, inscricao_id):
    """O que já aconteceu, e o que vem agora — sem inventar o que ninguém disse.

    O Cronograma vem da versão **vigente**, porque ele é o calendário de hoje: uma data remarcada
    por Retificação precisa aparecer remarcada. Os dados da inscrição continuam vindo da versão
    **aceita**, e é justamente por lerem versões diferentes que o aviso da `FR-078` existe.
    """
    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, _identidade, versao = _inscricao_do_titular(request, inscricao_id)
    if registro.status != Inscricao.Status.SUBMETIDA:
        return redirect(reverse("portal:inscricao", args=[registro.id]))
    # Cada fato lido uma vez só durante a abertura (247): a janela de recurso era relida pela
    # oferta, pelo parecer e pelo prazo de cada cartão.
    with leitura_unica():
        lida = ler_a_situacao(registro, versao, agora=timezone.now())
    return render(request, "portal/acompanhamento.html", lida)


def ler_a_situacao(registro, versao, *, agora):
    """O que o "Acompanhar" diz de uma inscrição enviada, inteiro: a situação e o que a sustenta.

    **Pública porque o Apoio ao atendimento mostra o mesmo bloco** (247, FR-14900): quem atende lê o
    que a pessoa lê, pela mesma leitura e pelo mesmo modelo de tela. Só lê: não registra que a
    pessoa abriu a convocação, porque quem abriu pode ser outra.
    """
    from processo_seletivo.coincidencias.application.participacao import efeito_da_inscricao
    from processo_seletivo.convocacao.application.selectors import vigentes_por_inscricao

    recorriveis = objetos_recorriveis(registro)
    resultados_das_etapas = resultados_visiveis(registro)
    chamada = vigentes_por_inscricao([registro.id]).get(registro.id)
    if chamada is not None:
        # O Edital já veio com a inscrição, e é o mesmo: sem isto, a chamada o buscava de novo.
        chamada.edital = registro.edital
    convocacao = _convocacao_para_a_tela(chamada, agora)
    # A renúncia à vaga (208, FR-11235): só quem foi convocado pode tê-la, e só então se pergunta.
    from processo_seletivo.portal import situacao_da_renuncia

    renuncia = situacao_da_renuncia.da_inscricao(registro) if chamada is not None else None
    requerimento, politica = _politica_do_requerimento(registro, chamada, versao.content)
    # **O Cronograma com o desfecho do Edital**, a mesma regra da página da seleção (achado de
    # 16/12/2026). Só o estado final do **próprio** Edital interrompe o Cronograma, e ele já veio
    # com a inscrição: sem ele, nenhuma consulta; com ele, a do ato que dá a data à frase.
    desfecho_do_edital = (
        desfechos([registro.edital])[registro.edital_id]
        if registro.edital.status in (Edital.Status.ENCERRADO, Edital.Status.CANCELADO)
        else None
    )
    # A validade, só no Edital encerrado: é ela que diz ao suplente até quando ele ainda pode ser
    # chamado (225, FR-12753).
    leitura_da_validade = None
    if registro.edital.status == Edital.Status.ENCERRADO:
        from processo_seletivo.divulgacao.application import validade

        leitura_da_validade = validade.situacao_pelo_conteudo(
            registro.edital, versao.content, agora
        )
    suspensao = suspensao_aberta(registro.edital_id)
    cronograma = leitura.cronograma(
        versao.content,
        agora,
        suspensao=suspensao,
        desfecho=desfecho_do_edital,
        sem_ato=eventos_sem_ato(registro.edital_id, versao.content),
    )
    # **As obrigações da convocação, e só com convocação** (118, FR-3734): sem ela nada aqui
    # consulta; com ela, a leitura documental é a da tela da convocação, em número fixo de
    # consultas. É ela que impede o Requerimento enviado de esconder os documentos (F1).
    documentos = _documentos_da_convocacao_para_a_tela(chamada, agora)
    obrigacoes_da_convocacao = _obrigacoes_da_convocacao(
        documentos,
        politica,
        convocacao,
        # O canal só entra na frase do fechamento: sem ela, a unidade não é lida.
        canal=(
            atendimento_do_edital.do_edital(registro.edital).canal()
            if documentos.get("causa_do_fechamento")
            else ""
        ),
    )
    recursos = recursos_do_titular(registro)
    # **O Perfil do conteúdo vigente**, de onde saem o canal e o cadastro reserva: são fatos sobre
    # as próximas chamadas, e o calendário de hoje é o vigente — a mesma razão do Cronograma (063,
    # D-004). Vazio quando uma Retificação o retirou, e então nem canal nem reserva são ditos.
    perfil = _perfil_do_conteudo(versao.content, registro.profile_id)
    # **Um cartão por lista e por marco** (063, D-006), na ordem do certame e, dentro do marco, na
    # das listas do Perfil.
    cartoes = situacao_da_inscricao.ordenar_cartoes(situacoes_do_candidato(registro), perfil)
    # **O horário de cada Etapa com agenda** (167, FR-7228, T-017): o publicado vigente, com o
    # endereço da sala só aqui, na área da própria pessoa (FR-7229). Não é situação nova da
    # inscrição — o horário não é desfecho —, e por isso fica fora de `situacao_da_inscricao`.
    from processo_seletivo.agendamento.application.leitura import horarios_da_inscricao

    horarios = horarios_da_inscricao(registro)
    passos = passo_da_etapa.passos_da_inscricao(
        registro,
        conteudo=versao.content,
        resultados_visiveis=resultados_das_etapas,
        agora=agora,
    )
    efeito_de_cpf = efeito_da_inscricao(registro)
    return {
        "inscricao": registro,
        "horarios": horarios,
        # O passo com as datas dele: o Apoio mostra até quando (247).
        "passos": passos,
        "selecao": _selecao(versao),
        # O Perfil no começo da tela (177, FR-8110), do mesmo conteúdo vigente de onde saem o
        # canal e o cadastro reserva; vazio quando uma Retificação o retirou, e a linha some.
        "perfil_da_inscricao": _perfil_legivel(perfil)["nome"],
        # A decisão é individual: a tela recebe somente o efeito desta Inscrição e dados
        # publicados de revisão. A fundamentação integral permanece no dossiê institucional.
        "efeito_de_cpf": efeito_de_cpf,
        # **A situação antes de tudo** (063, FR-1166): Situação → Por quê → O que fazer, saída
        # de uma função pura sobre o que esta view já leu — nenhuma consulta a mais (D-007).
        # Ela não recebe o corte nem a apuração de ocupação, e é isso que a impede de deduzir
        # vaga da posição (FR-1169, FR-1171).
        "situacao": situacao_da_inscricao.situacao_da_inscricao(
            inscricao=registro,
            perfil=perfil,
            cartoes=cartoes,
            resultados_das_etapas=resultados_das_etapas,
            convocacao=convocacao["convocacao"],
            desfecho=convocacao["desfecho"],
            estado=convocacao["estado"],
            requerimento=requerimento,
            recorriveis=recorriveis,
            recursos=recursos,
            politica_do_requerimento=politica,
            obrigacoes=obrigacoes_da_convocacao,
            # A mesma leitura da página da convocação (214, FR-11812).
            atendimento=_atendimento(
                registro,
                versao,
                convocacao,
                projecao=obrigacoes_da_convocacao,
                politica=politica,
                requerimento=requerimento,
                status_do_processo=(registro.edital.processo.status if chamada is not None else ""),
                como_se_atende=_como_se_atende(chamada, documentos),
                agora=agora,
                # Só sem documento pedido o canal muda o que a pessoa lê: perguntar, ou ir ao
                # Edital (214, FR-11820). Nos demais, a unidade não é lida.
                canal=(
                    atendimento_do_edital.do_edital(registro.edital).canal()
                    if chamada is not None and obrigacoes_da_convocacao is None
                    else ""
                ),
            ),
            inscricao_publicada=_inscricao_publicada(registro),
            # **O passo que falta numa Etapa restrita** (171, FR-7300): derivado aqui, sobre o
            # conteúdo vigente já lido; sem Etapa restrita que alcance a inscrição, nenhuma
            # consulta (FR-7311). Absorve o cartão de acesso ao vídeo da `166` (FR-7314).
            passos=passos,
            # **O desfecho do próprio Edital**, o mesmo do Cronograma (achado de 16/12/2026):
            # com o Edital cancelado, a situação não promete resultado. Sem consulta a mais.
            desfecho_do_edital=desfecho_do_edital,
            validade=leitura_da_validade,
            processo_final=registro.edital.processo.status in PROCESSO_FINAL,
            # As inscrições suspensas (194, FR-9655): a mesma suspensão do Cronograma acima.
            suspensao_das_inscricoes=suspensao,
            renuncia=renuncia if renuncia is not None and renuncia.valida else None,
            # A decisão sobre o CPF já lida acima (182): sem efeito, o topo não promete nada.
            sem_efeito=(
                efeito_de_cpf["rotulo"] if efeito_de_cpf and efeito_de_cpf["sem_efeito"] else ""
            ),
            # Só na suspensão se pergunta: é a única linha que oferece o cancelamento aqui.
            pode_cancelar=suspensao is not None
            and bool((_oferta_de_cancelamento(registro, versao) or {}).get("pode")),
        ),
        # **A convocação, aberta ou concluída** (059, `FR-1093`). Mostrá-la aqui **não** grava
        # leitura na trilha: a trilha responde "a pessoa abriu a convocação?", e a resposta
        # continua vindo só da tela dela (`D-008`). E o requerimento só é perguntado quando a
        # convocação existe — é o que mantém o zero da `029` para quem não foi chamado
        # (`D-006`).
        **convocacao,
        "requerimento": requerimento,
        "fatos": _fatos_da_participacao(registro),
        "cronograma": cronograma,
        "desfecho_do_cronograma": leitura.desfecho_do_cronograma(cronograma, desfecho_do_edital),
        # **Acréscimo, e não reescrita.** `_fatos_da_participacao` continua descrevendo fatos
        # da própria inscrição — o que a pessoa fez —, e a publicação é ato de terceiro sobre
        # ela. Misturar as duas coisas na mesma lista devolveria à tela justamente a confusão
        # que a FR-077 da 010 nomeia (FR-060).
        "resultados_divulgados": cartoes,
        # **O Resultado individual de cada Etapa**, quando a publicação vigente de um marco do
        # Perfil já autoriza mostrá-lo (018, D-003). É acréscimo à mesma tela, e não segunda
        # fonte: `situacoes_do_candidato` responde "o que o marco divulgou sobre mim", e este
        # responde "o que a instituição registrou de mim em cada Etapa que aquele marco
        # conta". Quem foi eliminado antes do marco só existe no segundo — e era exatamente
        # ele que não via nada (E2E17-004, FR-014, FR-015).
        "resultados_das_etapas": resultados_das_etapas,
        # **O parecer que o avaliador escreveu, entregue a quem ele foi escrito para servir**
        # (036, FR-522). O sistema exigia o texto pela razão de servir ao candidato, guardava o
        # texto, e não o entregava a ele — a regra da `012` cumprida pela metade.
        #
        # Vem **ao lado** do motivo, e nunca no lugar dele (FR-525a): o motivo é a regra
        # aplicada ao número — *"30,0000 < 40,0000"* —, e o parecer é a razão que a pessoa
        # escreveu. É no
        # segundo que está *"o currículo não comprova os seis meses"*, e é contra ele que um
        # recurso se escreve; substituir um pelo outro tiraria da tela a aritmética que hoje
        # sustenta a contestação.
        #
        # Dicionário indexado pelo Resultado, e não campo acrescentado a `resultados_visiveis`:
        # a **condição** de exibição é do recurso — prazo aberto, ou peça contra aquele
        # resultado ainda não decidida —, e `resultados` não sabe dizer até quando cabe
        # contestar.
        "parecer_por_resultado": pareceres_do_titular(registro, resultados_das_etapas),
        # Os recursos que a pessoa já interpôs, e o que pode ser contestado agora. A ação
        # **não** é oferecida quando a interposição não é possível: um botão que sempre recusa
        # é pior do que nenhum botão (FR-013).
        "meus_recursos": recursos,
        "recorriveis": recorriveis,
        # O prazo ao lado do resultado que ele alcança, e não só dentro da tela de interposição.
        # Ele existia — a tela "Recorrer" já dizia "até 16/09/2026 às 23h59" —, mas só depois de
        # a pessoa decidir recorrer. Quem lê o resultado e vai pensar no assunto saía daqui sem
        # a única data que decide se ainda dá tempo (auditoria de 13/09).
        "prazo_por_publicacao": {
            alvo["id"]: alvo["fecha_em"]
            for alvo in recorriveis
            if alvo["tipo"] == "publicacao" and alvo["fecha_em"]
        },
        # A versão aceita deixou de ser a vigente: o Edital mudou depois do envio. O aviso
        # informa; ele **não** altera a versão aceita nem reabre coisa alguma (FR-079).
        "retificado": registro.versao_aceita_id != versao.pk,
    }


@require_http_methods(["GET", "POST"])
@resposta_privada
def recorrer(request, inscricao_id):
    """O formulário e o ato de interpor — atrás da titularidade, como todo o resto do portal."""
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    if registro.status != Inscricao.Status.SUBMETIDA:
        return redirect(reverse("portal:inscricao", args=[registro.id]))

    recorriveis = objetos_recorriveis(registro)
    if not recorriveis and request.method != "POST":
        # Nada a contestar: a página do formulário não existe para quem não tem objeto atacável, e
        # devolvê-la vazia convidaria a um ato que seria recusado.
        #
        # **No `POST`, não.** Quem deixou o formulário aberto enquanto a janela corria envia depois
        # dela, e esse envio precisa receber a norma, a abertura e o encerramento (FR-026). Aqui o
        # atalho engolia o pedido antes de ele chegar ao domínio: a pessoa via a página de sempre,
        # sem recusa nenhuma, e ficava sem saber que houve prazo e que ele passou. Recusar em
        # silêncio é pior do que recusar — a única leitura disponível era a de que a interposição
        # tinha acontecido.
        return redirect(reverse("portal:acompanhamento", args=[registro.id]))

    erro = ""
    if request.method == "POST":
        alvo = request.POST.get("objeto", "")
        tipo, _, identificador_do_alvo = alvo.partition(":")
        try:
            with tentativas.observar(atos.RECORRER, inscricao=registro):
                peca = _interpor(request, registro, identidade, tipo, identificador_do_alvo)
        except DomainError as recusa:
            erro = recusa.detail
        else:
            return redirect(reverse("portal:recurso", args=[peca.id]))

    return render(
        request,
        "portal/recorrer.html",
        {
            "inscricao": registro,
            "selecao": _selecao(versao),
            "recorriveis": recorriveis,
            "erro": erro,
            "fundamentacao": request.POST.get("fundamentacao", ""),
        },
    )


def _interpor(request, registro, identidade, tipo, identificador_do_alvo):
    """Traduz o formulário no comando. Objeto inexistente é 404, como qualquer outro.

    A **assinatura** do objeto lido viaja no próprio campo: é o identificador que a tela
    apresentou, e compará-lo com o vigente é o que impede a peça de nascer contra um ato já
    sucedido (FR-009).
    """
    from processo_seletivo.recursos.application.interpor import interpor, objeto_atacado

    alvo = objeto_atacado(registro, tipo, identificador_do_alvo)
    campo = "publicacao" if tipo == "publicacao" else "resultado"

    fundamentacao = request.POST.get("fundamentacao", "")
    assinatura = sha256(fundamentacao.encode()).hexdigest()[:16]
    return interpor(
        identidade=identidade,
        inscricao=registro,
        **{campo: alvo},
        fundamentacao=fundamentacao,
        assinatura_do_objeto=identificador_do_alvo,
        # Chave determinística, como no envio da inscrição: o duplo clique reserva a **mesma**
        # chave e recebe a mesma peça. Uma chave sorteada por requisição não protegeria de nada —
        # seria idempotência só no nome.
        #
        # A fundamentação entra na chave de propósito. Sem ela, uma segunda tentativa com texto
        # diferente bateria no conflito de idempotência — "a chave foi usada com outro conteúdo" —,
        # que é verdade sobre a mecânica e não diz nada sobre o caso. Com ela, essa tentativa chega
        # à recusa que a pessoa precisa ler: você já recorreu deste resultado, pelo recurso tal.
        idempotency_key=f"recurso-{registro.id}-{tipo}-{identificador_do_alvo}-{assinatura}",
        correlation_id=str(registro.id),
    )


@require_http_methods(["GET"])
@resposta_privada
def recurso(request, recurso_id):
    """O comprovante e o acompanhamento da peça, numa página só.

    O protocolo é a prova de que se interpôs, e a situação deriva dos atos que alcançaram a peça —
    não de coluna (D-010). A titularidade é verificada pela **Inscrição** do recurso: é ela que
    responde "este registro é dele?".
    """
    from processo_seletivo.recursos.application.selectors import (
        ETAPA_REAVALIADA,
        mantido_em,
        resumo,
    )
    from processo_seletivo.recursos.models import Recurso

    peca = (
        Recurso.objects.filter(pk=recurso_id)
        .select_related("inscricao")
        .prefetch_related("juizos", "decisoes")
        .first()
    )
    if peca is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    exigir_titularidade(peca.inscricao, identidade_do_candidato.identidade_da_sessao(request))

    return render(
        request,
        "portal/recurso.html",
        {
            "inscricao": peca.inscricao,
            # A versão da página é a **vigente**, e não a que a peça cita: o cabeçalho nomeia a
            # seleção de hoje, enquanto a peça guarda a regra sob a qual foi interposta (FR-024).
            "selecao": _selecao(selectors.selecao_publica(edital_id=peca.inscricao.edital_id)),
            "recurso": resumo(peca),
            "mantido_em": mantido_em(peca),
            "etapa_reavaliada": ETAPA_REAVALIADA,
        },
    )


def _correcao_da_publicacao(publicacao):
    """As decisões de recurso que motivaram esta publicação, se ela corrige outra (FR-088).

    A resposta vem da cadeia — existe publicação anterior, e o ato desta corrige por decisão de
    recurso —, e é a mesma derivação que a natureza e a vigência já usam: não há estado a manter
    coerente com nada.

    **As causas congeladas têm preferência**, e são elas que o documento imprime: o que a página diz
    e o que o documento diz precisam ser a mesma frase, e ela foi decidida no ato de publicar. A
    derivação ao vivo continua aqui para as publicações anteriores a este congelamento, que não têm
    a chave — apagá-la faria a causa sumir de divulgações já feitas.

    **A chave no singular também é lida.** Publicação é imutável, e reescrever conteúdo já publicado
    para caber na forma nova seria alterar ato praticado (FR-091): quem muda é o leitor.
    """
    from processo_seletivo.recursos.application.selectors import causas_da_correcao

    if publicacao.publicacao_anterior_id is None:
        return []
    conteudo = json.loads(bytes(publicacao.conteudo_publico).decode("utf-8"))
    return congeladas_ou_derivadas(conteudo.get("cabecalho") or {}) or causas_da_correcao(
        publicacao.ato
    )


def congeladas_ou_derivadas(cabecalho):
    """As causas gravadas no conteúdo — na forma nova, ou na singular que a antecedeu."""
    congeladas = cabecalho.get("retificacoes")
    if congeladas:
        return list(congeladas)
    unica = cabecalho.get("retificacao")
    return [unica] if unica else []


def _requisitos_pedidos(conteudo, inscricao):
    """O que foi pedido: a lista gravada, se a inscrição foi enviada; a regra vigente, se não (044).

    Enviada, a página e o comprovante leem a mesma lista que a Mesa e a consulta administrativa
    (FR-720). O portal mostra só o que a pessoa enviou, e a reconstrução de uma inscrição anterior à
    `044` não muda isso — por isso ele não traz o aviso de lista reconstruída (FR-726).

    A obrigatoriedade vem junto, e da **situação gravada**, e não do `required` do conteúdo: hoje
    os dois coincidem, porque a situação foi calculada dele no envio — mas a lista existe para o dia
    em que a regra mudar, e nesse dia o portal contaria como faltante o que a Mesa e a consulta
    mostram como facultativo.
    """
    if inscricao.status in ENVIADAS:
        return [
            (veredito.requisito, veredito.situacao == OBRIGATORIO)
            for veredito in lista_exigida(inscricao, conteudo).pedidos
        ]
    return [
        (requisito, requisito.get("required", True))
        for requisito in requisitos_da_inscricao(conteudo, inscricao)
    ]


def _documentos(conteudo, inscricao):
    """Cada requisito aplicável, com o arquivo que já chegou para ele — e o que falta.

    A contagem é do que **falta**, e não do que existe: é a pergunta que o candidato faz, e é a
    que decide se ele pode enviar a inscrição (FR-035, FR-056).
    """
    enviados = {
        str(documento.requirement_id): documento
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
    }
    linhas = []
    for requisito, obrigatorio in _requisitos_pedidos(conteudo, inscricao):
        documento = enviados.get(str(requisito["id"]))
        linhas.append(
            {
                "id": str(requisito["id"]),
                "nome": requisito.get("name", ""),
                "instrucao": requisito.get("instructions", ""),
                "obrigatorio": obrigatorio,
                "enviado": documento,
                # Tamanho e resumo criptográfico vão para o comprovante (D9): são o que permite a
                # alguém, depois, afirmar que o arquivo em mãos é o que foi entregue.
                "tamanho": None if documento is None else tamanho_legivel(documento.tamanho),
                "modelo": modelo_do_requisito(conteudo, requisito),
                # Os critérios do barema que este documento comprova, com o teto de cada um (146,
                # FR-5224), lidos do conteúdo publicado que a pessoa vê. Vazio sem barema.
                "comprova": _comprova(conteudo, requisito["id"]),
            }
        )
    obrigatorios = [linha for linha in linhas if linha["obrigatorio"]]
    recebidos = len([linha for linha in obrigatorios if linha["enviado"]])
    return {
        "linhas": linhas,
        "total": len(obrigatorios),
        "recebidos": recebidos,
        "faltam": len(obrigatorios) - recebidos,
        # Só importa quando a inscrição não pede nada: é quando a tela, calada sobre a convocação,
        # faria a pessoa entender que documento nenhum será pedido.
        "pede_na_convocacao": not linhas
        and bool(
            aplicaveis(
                conteudo,
                profile_id=str(inscricao.profile_id),
                modality_id=str(inscricao.modality_id) if inscricao.modality_id else None,
                momento=NA_CONVOCACAO,
            )
        ),
    }


def _comprova(conteudo, requirement_id):
    """ "Diploma de Doutorado (até 20)" — um por critério que o documento comprova (146, UX-423)."""
    from processo_seletivo.avaliacoes.domain.barema import comprovados_pelo_documento
    from processo_seletivo.publicacoes.infrastructure import humano

    return [
        "{} (até {})".format(
            (criterio.get("name") or "").strip(), humano.decimal(criterio.get("maximumScore"))
        )
        for criterio in comprovados_pelo_documento(conteudo, requirement_id)
    ]


def _modelos_alterados(inscricao, conteudo_vigente):
    """Os modelos que mudaram desde a versão que a pessoa reconheceu (020, POLISH020-010).

    Compara **artefato**, e não rótulo: substituir o formulário mantendo o nome é o caso normal, e é
    exatamente o que precisa ser dito. Só os requisitos daquela inscrição entram — avisar sobre o
    anexo de um Perfil alheio seria ruído.
    """
    reconhecida = getattr(inscricao, "versao_reconhecida", None)
    if reconhecida is None:
        return []
    antes = reconhecida.content
    alterados = []
    for requisito in requisitos_da_inscricao(conteudo_vigente, inscricao):
        agora = modelo_do_requisito(conteudo_vigente, requisito)
        if agora is None:
            continue
        anterior = next(
            (
                modelo_do_requisito(antes, item)
                for item in antes.get("documentRequirements") or []
                if str(item.get("id")) == str(requisito["id"])
            ),
            None,
        )
        if anterior and anterior["artefato_id"] != agora["artefato_id"]:
            alterados.append({"requisito": requisito.get("name", ""), **agora})
    return alterados


def _perfil_do_conteudo(conteudo, profile_id):
    """O Perfil da inscrição, lido do conteúdo publicado — nunca da tabela de elaboração."""
    return (
        next(
            (
                perfil
                for perfil in conteudo.get("profiles") or []
                if str(perfil.get("id")) == str(profile_id)
            ),
            None,
        )
        or {}
    )


def _perfil_legivel(perfil):
    return {"nome": perfil.get("name", ""), "codigo": perfil.get("code", "")}


def _modalidade_unica(conteudo, perfil):
    """A modalidade que o Perfil declara sozinha — informada, e não perguntada (FR-038)."""
    modalidades = _modalidades_ofertadas(conteudo, perfil)
    return modalidades[0] if len(modalidades) == 1 else None


def _modalidades_ofertadas(conteudo, perfil, inscricao=None):
    """As opções de concorrência daquele Perfil, e nenhuma inventada (FR-039).

    Três consequências da mesma regra: um Perfil sem modalidade declarada não pergunta nada — a
    ampla é a condição de todos, e a pergunta simplesmente não é feita (FR-038); um Perfil que
    **declara** a ampla oferece a dele, sem que o sistema acrescente uma segunda com o mesmo
    significado ao lado; e um Perfil que declara só cotas, com vaga na linha geral, oferece a ampla
    **sem Modalidade**, que é o recorte nulo (DP-14). Antes desta, quem não era cotista não tinha
    o que escolher — ou era assumido cotista, quando a cota era uma só.

    A opção da ampla sem Modalidade tem valor vazio, e é o que o servidor lê como ausência de
    reserva (`_modalidade_escolhida`). Por isso ela vem marcada num rascunho sem modalidade: é o
    que ele é.
    """
    atual = "" if inscricao is None or inscricao.modality_id is None else str(inscricao.modality_id)
    geral = str(perfil.get("generalCompetitionModalityId") or "")
    declaradas = [
        {
            "id": str(modalidade.get("id")),
            "nome": modalidade.get("name", ""),
            # A que o Perfil aponta. O nome decide só onde nada foi apontado, como no Apoio.
            "ampla": str(modalidade.get("id")) == geral
            if geral
            else (modalidade.get("name") or "").strip().casefold() == NOME_DA_AMPLA.casefold(),
            "explicacao": explicacao_da_modalidade(modalidade),
        }
        for modalidade in perfil.get("competitionModalities") or []
    ]
    if declaradas and oferece_a_ampla_sem_modalidade(conteudo, perfil.get("id")):
        sem_modalidade = {"id": "", "nome": NOME_DA_AMPLA, "ampla": True, "explicacao": ""}
        declaradas = [sem_modalidade, *declaradas]
    return [
        {
            **opcao,
            "selecionada": opcao["id"] == atual,
            "explicacao": opcao["explicacao"] or (PARA_TODOS if opcao["ampla"] else ""),
            "explicada": bool(opcao["explicacao"]),
        }
        for opcao in declaradas
    ]


#: O que a ampla é, quando o Edital não a explicou: não depende dele.
PARA_TODOS = "Para todos os candidatos."


def _consequencia_da_modalidade(modalidades):
    """O que a escolha decide, dita na revisão (276, FR-18105) — ou vazio, onde não houve escolha.

    Quem concorre a uma reserva concorre também à ampla, quando a vaga a tem: a lista geral reúne
    todas as inscrições do Perfil (`classificacao/application/calculo.py`).
    """
    escolhida = next((m for m in modalidades if m["selecionada"]), None)
    reservas = [m for m in modalidades if not m["ampla"]]
    tem_ampla = len(reservas) < len(modalidades)
    if escolhida is None or not reservas:
        return ""
    if escolhida["ampla"]:
        return "Você não vai concorrer às vagas reservadas."
    if tem_ampla:
        return "Você concorre pela lista reservada e também pela ampla concorrência."
    return ""


def _grupos_ofertados(conteudo, marcado=""):
    """Os grupos de prioridade do Edital, na ordem, para a pessoa escolher um (204, UX-2501)."""
    return [
        {
            "id": str(grupo.get("id")),
            "nome": grupo.get("name") or "",
            "definicao": grupo.get("definition") or "",
            "marcado": str(grupo.get("id")) == marcado,
        }
        for grupo in grupos_de_prioridade.do_edital(conteudo)
    ]


@require_http_methods(["POST"])
@resposta_privada
def guardar_campos(request, inscricao_id):
    """O que a pessoa respondeu em "Sua inscrição", guardado ao sair do campo (275).

    Quem pede é `guardar.js`, e a resposta é dado, não página. Só entra o campo que veio, e quem
    confere a tela inteira continua a ser "Revisar inscrição".

    **Nada daqui escreve na sessão.** Ela é lida e regravada inteira: um pedido destes, em curso
    quando a pessoa toca em "Sair", a devolveria com a conta dentro (D-005).
    """
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    dados, antes = {}, {}
    if "telefone" in request.POST:
        telefone = request.POST["telefone"].strip()
        if not telefone_valido(telefone):
            return JsonResponse(
                {"guardado": False, "motivo": "Confira o telefone, com o DDD."}, status=422
            )
        dados["telefone"] = _telefone_guardado(telefone)
        antes["telefone"] = [
            _telefone_guardado(valor) for valor in request.POST.getlist("antes-telefone")
        ]
    if "grupo" in request.POST:
        dados["grupo_id"] = request.POST["grupo"].strip()
        antes["grupo_id"] = request.POST.getlist("antes-grupo")
    if "residencia-estado" in request.POST:
        onde_mora = _onde_mora_nos_campos(request, versao.content, registro)
        if onde_mora is not None:
            try:
                residencia.ler(onde_mora["estado"], onde_mora["municipio"])
            except DomainError:
                return JsonResponse(
                    {"guardado": False, "motivo": "Confira o estado e o município."}, status=422
                )
            dados["residencia"] = onde_mora
    exigidos = fatos_do_edital.do_perfil(versao.content, registro.profile_id)
    digitados = _fatos_do_formulario(request, exigidos)
    # A Retificação trocou o dado com a página aberta: dizer "Guardado." seria mentira.
    if any(c.startswith("fato-") and c[len("fato-") :] not in digitados for c in request.POST):
        return JsonResponse(
            {"guardado": False, "motivo": "O que o Edital pede mudou. Recarregue a página."},
            status=409,
        )
    recusas = _recusas_dos_fatos(registro, exigidos, digitados, faltar_e_recusa=False)
    for chave in digitados:
        if chave in recusas:
            return JsonResponse({"guardado": False, "motivo": recusas[chave]}, status=422)
    if digitados:
        dados["fatos"] = digitados
        antes["fatos"] = {c: request.POST.getlist(f"antes-fato-{c}") for c in digitados}
    try:
        superados = guardar_os_campos(
            identidade=identidade,
            inscricao=registro,
            dados=dados,
            antes=antes,
            correlation_id=getattr(request, "correlation_id", ""),
        )
    except DomainError as exc:
        return JsonResponse({"guardado": False, "motivo": exc.detail}, status=409)
    for chave, valor in superados.pop("fatos", {}).items():
        superados[f"fato-{chave}"] = valor
    return JsonResponse({"guardado": True, "superados": superados})


def _telefone_guardado(telefone) -> str:
    """Numa forma só, como o CPF: `(27) 99999-0000`, venha como vier."""
    return formatar_telefone(telefone)[:LIMITE_DO_TELEFONE]


@require_http_methods(["POST"])
def enviar_documento(request, inscricao_id, requirement_id):
    """Um requisito, uma requisição — e a resposta é o bloco de documentos inteiro.

    Requisição própria por arquivo é o que faz o envio persistir na hora, sem `Salvar`, e o que
    faz a recusa de um não derrubar os outros (FR-041, FR-049). A resposta devolve o bloco todo
    porque a contagem "n de m" muda junto: devolver só a linha obrigaria a atualizar dois lugares
    no cliente, e um deles ficaria para trás.
    """
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    erro = ""
    codigo = ""
    arquivo = request.FILES.get("arquivo")
    if arquivo is None:
        erro = "Escolha um arquivo em PDF."
        tentativas.recusada(
            atos.ANEXAR_DOCUMENTO,
            "file_missing",
            inscricao=registro,
            requisitos=[str(requirement_id)],
        )
    else:
        try:
            with tentativas.observar(
                atos.ANEXAR_DOCUMENTO,
                inscricao=registro,
                requisitos=[str(requirement_id)],
                tamanho=arquivo.size,
            ):
                anexar_documento(
                    identidade=identidade,
                    inscricao=registro,
                    requirement_id=requirement_id,
                    arquivo=arquivo,
                    correlation_id=getattr(request, "correlation_id", ""),
                )
        except DomainError as exc:
            erro = _erro_do_arquivo(exc)
            codigo = exc.code
    return _bloco_de_documentos(
        request, registro, versao, erro=erro, requisito=requirement_id, codigo=codigo
    )


@require_http_methods(["POST"])
def remover_documento_enviado(request, inscricao_id, requirement_id):
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    erro = ""
    try:
        with tentativas.observar(
            atos.REMOVER_DOCUMENTO, inscricao=registro, requisitos=[str(requirement_id)]
        ):
            remover_documento(
                identidade=identidade,
                inscricao=registro,
                requirement_id=requirement_id,
                correlation_id=getattr(request, "correlation_id", ""),
            )
    except DomainError as exc:
        erro = _erro_do_arquivo(exc)
    return _bloco_de_documentos(request, registro, versao, erro=erro, requisito=requirement_id)


@require_http_methods(["GET"])
def documento_do_candidato(request, inscricao_id, requirement_id):
    """O candidato vê o que enviou — mediado, e recusado a qualquer outra pessoa.

    `?baixar=1` entrega o mesmo arquivo como anexo. É uma decisão de apresentação, e não de
    conteúdo: os bytes são os mesmos, e nenhuma das duas formas altera a inscrição (FR-070).
    """
    registro, _, _ = _inscricao_do_titular(request, inscricao_id)
    return entregar_ao_titular(
        request,
        inscricao=registro,
        identidade=identidade_do_candidato.identidade_da_sessao(request),
        requirement_id=requirement_id,
    )


@require_http_methods(["GET", "POST"])
@resposta_privada
def identificacao_da_inscricao(request, inscricao_id):
    """A ação da própria identidade, ancorada numa inscrição que ela possui (182, FR-8424)."""
    from processo_seletivo.coincidencias.application import evidencias as servico
    from processo_seletivo.portal.forms import EvidenciaDeIdentificacaoForm

    identidade = identidade_do_candidato.identidade_da_sessao(request)
    if identidade is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    contexto = servico.contexto_do_titular(
        inscricao_id=inscricao_id, identity_subject=identidade.subject
    )
    formulario = EvidenciaDeIdentificacaoForm(request.POST or None, request.FILES or None)
    erro = ""
    if request.method == "POST" and formulario.is_valid():
        try:
            servico.enviar(
                solicitacao=contexto.solicitacao,
                identity_subject=identidade.subject,
                tipo=formulario.cleaned_data["tipo"],
                arquivo=formulario.cleaned_data["arquivo"],
            )
        except DomainError as exc:
            erro = exc.detail
        else:
            _avisar(request, "Documento recebido. Guarde o resumo SHA-256 mostrado nesta página.")
            return redirect(reverse("portal:identificacao", args=[inscricao_id]))
    elif request.method == "POST":
        erro = "Confira o tipo e escolha um arquivo em PDF."
    agora = timezone.now()
    pode_enviar = (
        contexto.solicitacao is not None and not contexto.dissolvido and contexto.envio_aberto
    )
    # **Pede ação** só o que pede ação (191, FR-9310, FR-9311), pela mesma pergunta da lista: o
    # documento reaproveitado, o já recebido, o prazo vencido e o caso dissolvido são situação.
    pendente = not contexto.dissolvido and servico.pede_documento(
        solicitacao=contexto.solicitacao,
        recebeu=bool(contexto.evidencias or contexto.documentos_reaproveitados),
        aberto=contexto.envio_aberto,
    )
    if pendente:
        # A pessoa viu uma pendência neste acesso (191, D-002): sem a marca, quem chegasse pela
        # ação do cartão seria levado de volta a esta tela ao abrir a lista. Só a pendência conta:
        # ver um caso já resolvido não pode consumir o desvio para outro que pende (FR-9323).
        request.session[identidade_do_candidato.CHAVE_IDENTIFICACAO_MOSTRADA] = True
    return render(
        request,
        "portal/identificacao.html",
        {
            "contexto": contexto,
            "formulario": formulario,
            "erro": erro,
            "pode_enviar": pode_enviar,
            "pendente": pendente,
            # Onde o formulário aparece, a recusa aparece junto dele; onde não aparece — o prazo
            # que venceu entre abrir a tela e enviar —, ela não pode sumir com ele.
            "formulario_visivel": pendente or (pode_enviar and bool(contexto.evidencias)),
            # O limiar de urgência é o da vitrine (menos de três dias), mas contado em dias do
            # calendário: "Último dia." ao lado de uma data de amanhã se contradiria.
            "dias_restantes": _dias_de_calendario_ate(contexto.prazo, agora)
            if pendente and contexto.prazo
            else None,
            # O cancelamento como saída, só enquanto a 190 o admite (FR-9330, FR-9332), lido na
            # versão vigente, como o comando a lê: a aceita no envio não vê a Retificação.
            "cancelamento": _oferta_de_cancelamento(contexto.inscricao) if pendente else None,
            **_mensagens(request),
        },
    )


def _dias_de_calendario_ate(quando, agora):
    """Quantos dias do calendário, na hora de Brasília, separam hoje do dia do prazo.

    `_dias_ate` conta períodos de 24 horas: um prazo amanhã às 17h, visto hoje às 18h, daria 0 e
    "Último dia." (revisão do PR #610).
    """
    return max((timezone.localdate(quando) - timezone.localdate(agora)).days, 0)


@require_http_methods(["GET"])
def evidencia_de_identificacao(request, inscricao_id, evidencia_id):
    """Entrega bytes conferidos somente ao sujeito da solicitação, sem URL direta."""
    from processo_seletivo.coincidencias.interface.arquivos import entregar_ao_titular

    identidade = identidade_do_candidato.identidade_da_sessao(request)
    if identidade is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return entregar_ao_titular(
        request,
        identidade=identidade,
        inscricao_id=inscricao_id,
        evidencia_id=evidencia_id,
    )


def _erro_do_arquivo(exc):
    """Recusa sobre o arquivo aparece junto do campo; o resto é recusa de página.

    "O arquivo é uma imagem" e "o arquivo é grande demais" são sobre o que a pessoa escolheu, e o
    lugar delas é ao lado do controle. "Este requisito não é seu" e "as inscrições fecharam" não
    são erro de campo — mostrá-las ali sugeriria que escolher outro arquivo resolveria.
    """
    if exc.status != 422:
        raise exc
    return exc.detail


logger = logging.getLogger("processo_seletivo.portal")

# O rótulo da operação na trilha. **Não** é permissão concedida a ninguém: o ator do candidato
# tem o conjunto vazio, como a `009` fixou.
LER_CONVOCACAO = "CONVOCACAO_LER"


def convocacao(request, inscricao_id):
    """A convocação da pessoa, pelo canal do ator dela (019, `US6`, `FR-294`).

    **O candidato não deve depender da caixa de entrada para saber que foi chamado.** Mensagem se
    perde, cai em spam, chega a um endereço que a pessoa não usa mais — e o que está em jogo é a
    vaga dela. A área do candidato é o lugar onde a informação está sempre, e é por isso que esta
    tela existe mesmo nos Editais que comunicam por mensagem individual.

    **A tela distingue *"não há convocação"* de *"você não foi chamado"***, e a diferença não é
    sutil: a primeira diz que o certame ainda não chegou a essa fase; a segunda, que chegou e a
    pessoa não estava entre os chamados. Colapsá-las faria quem ainda tem chance ler que não tem.

    **Ler não move o relógio** (`FR-288b`). O prazo corre do envio da comunicação, e abrir esta
    página não é nem o envio nem o recebimento: o acesso fica na trilha, e o prazo fica onde estava.

    **Sem identidade na sessão, o acesso, e antes de qualquer consulta** (121, FR-3876, R-004). O
    link da mensagem leva aqui; sem sessão ele dava 404 ao próprio titular. A pergunta lê só a
    sessão, e por isso a resposta não depende do identificador: real, inventado e alheio recebem o
    mesmo redirecionamento, no mesmo tempo. O destino é só um caminho, e a titularidade é conferida
    de novo quando a pessoa voltar (FR-3879). As rotas de escrita da convocação continuam como
    estavam (D-002): nenhum redirecionamento leva a praticar ato.
    """
    from processo_seletivo.convocacao.application.selectors import (
        ha_convocacao_visivel_no_recorte,
        vigentes_por_inscricao,
    )

    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    agora = timezone.now()
    # **Vigente é a que ninguém sucedeu**, como em toda a feature: uma convocação corrigida foi
    # substituída, e mostrar a anterior diria à pessoa um prazo que já não vale. A regra mora no
    # seletor da `019`, e não aqui: a lista e o acompanhamento mostram a mesma (059, `FR-1100`).
    chamada = vigentes_por_inscricao([registro.id]).get(registro.id)
    # **O certame chegou a convocar neste recorte?** É esta pergunta que separa as duas ausências.
    # Só a convocação visível ao candidato conta (125, FR-3984): a que ninguém publicou ainda não
    # existe para ele, nem para os outros inscritos do recorte.
    houve_convocacao_no_recorte = (
        ha_convocacao_visivel_no_recorte(edital=registro.edital, perfil_id=registro.profile_id)
        if chamada is None
        else True
    )
    _registrar_leitura_da_convocacao(request, registro, chamada, agora)
    da_convocacao = _convocacao_para_a_tela(chamada, agora)
    # A renúncia à vaga (208): a que existe, e a oferta quando não há uma válida. O import é local
    # porque as telas da renúncia leem este módulo.
    from processo_seletivo.portal import renuncia as telas_da_renuncia
    from processo_seletivo.portal import situacao_da_renuncia

    renuncia = situacao_da_renuncia.da_inscricao(registro) if chamada is not None else None
    oferta = (
        telas_da_renuncia.oferta(registro, agora=agora)
        if chamada is not None and (renuncia is None or renuncia.sem_efeito)
        else None
    )
    # Os documentos pedidos nesta chamada (115, FR-3577): lidos da lista gravada no ato de
    # convocar, e não da regra de hoje. Mostrá-los não registra outra leitura (FR-3613).
    lida = ler_a_convocacao(registro, versao, chamada, da_convocacao, agora=agora)
    documentos, projecao = lida.documentos, lida.projecao
    requerimento, atendimento, como_atender = lida.requerimento, lida.canal, lida.como_atender
    desfecho = da_convocacao["desfecho"]
    selecao = _selecao(versao)
    volta = _volta_do_envio(request, registro, projecao)
    return render(
        request,
        "portal/convocacao.html",
        {
            "inscricao": registro,
            "selecao": selecao,
            **_mensagens(request),
            **da_convocacao,
            **documentos,
            "obrigacoes": projecao,
            "renuncia": renuncia,
            "revisao": _revisao_do_nao_atendimento(chamada, registro.edital),
            "oferta_da_renuncia": oferta,
            # A composição da página da renúncia, aqui também (208, UX-2907).
            "dados_da_renuncia": telas_da_renuncia.dados_da_tela(request, renuncia),
            # A chamada da 121: o contexto curto, o título, o cartão do prazo e a substituída
            # (FR-3858 a FR-3869), e a volta do envio (FR-3870, FR-3871).
            **_chamada_da_tela(
                chamada, projecao, como_atender, da_convocacao, versao, selecao, agora=agora
            ),
            # O que fazer e em que passo a pessoa está, com ou sem documento (214, FR-11800).
            "como_atender": como_atender,
            "proximas_datas": _proximas_datas(registro, versao, como_atender, agora=agora),
            "texto_da_comissao": _texto_da_comissao(registro, como_atender),
            "ressalva_da_confirmacao": (
                desfecho_em_frases.RESSALVA_DA_CONFIRMACAO
                if como_atender is not None and como_atender.vaga_confirmada
                else ""
            ),
            # A lista do que se apresenta fora do portal, sem campo de envio (217, FR-12052).
            "a_levar": lida.a_levar if como_atender and como_atender.aberta else None,
            **volta,
            "titulo_do_painel": (
                # Na vaga confirmada o painel não depende da volta de um envio (241, FR-14301).
                desfecho_em_frases.titulo_da_vaga_confirmada(registro.nome)
                if como_atender is not None and como_atender.vaga_confirmada
                else ""
                if volta["confirmacao_do_envio"] or volta["recusas_do_envio"]
                else _titulo_do_painel(
                    registro, chamada, como_atender, da_convocacao, documentos=documentos
                )
            ),
            "houve_convocacao_no_recorte": houve_convocacao_no_recorte,
            "novas_chamadas": situacao_da_inscricao.NOVAS_CHAMADAS,
            # Com o Processo em estado final, nenhuma das duas frases de espera vale (225).
            "sem_novas_chamadas": (
                situacao_da_inscricao.SEM_NOVAS_CHAMADAS
                if registro.edital.processo.status in PROCESSO_FINAL
                else ""
            ),
            "requerimento": requerimento,
            # O rótulo do desfecho é o do acompanhamento (FR-3750), e não a espécie crua.
            "rotulo_do_desfecho": _rotulo_do_desfecho(desfecho),
            # **Duas camadas** (156, FR-6400, FR-6406): a frase simples, pelo que a tela já leu —
            # a espécie, o registro, o vencimento e, na inércia, o atestado do `prefetch` —, e o
            # fundamento gravado, que o template recolhe.
            **_desfecho_em_duas_camadas(desfecho, chamada),
            **_convocacao_em_duas_camadas(chamada, versao),
            "consequencia": situacao_da_inscricao.NAO_ATENDIMENTO_PODE_SER_REGISTRADO,
            "atendimento": atendimento,
            # **"Publicada em" leva à publicação, quando ela foi feita no GPS** (149, FR-5725).
            # Só nesta tela, que mostra uma convocação, e só na forma por publicação comunicada:
            # a consulta não se paga na mensagem, e a lista e o acompanhamento ficam como estão.
            "publicacao_no_gps": _publicacao_no_gps(chamada, da_convocacao),
        },
    )


def _desfecho_em_duas_camadas(desfecho, chamada):
    if desfecho is None:
        return {}
    return {
        "frase_do_desfecho": desfecho_em_frases.do_desfecho(desfecho, chamada),
        "fundamento_do_registro": desfecho_em_frases.fundamento_do_registro(desfecho),
        "rotulo_do_fundamento": desfecho_em_frases.FUNDAMENTO_DO_REGISTRO,
    }


def _convocacao_em_duas_camadas(chamada, versao):
    """Por que a pessoa foi chamada, e o fundamento do ato recolhido (156, FR-6442; FR-3740 da
    `118`, revista).

    O nome da lista sai do Perfil no conteúdo que a tela já leu, sem consulta (`D-003` da `063`).
    """
    if chamada is None:
        return {}
    perfil = _perfil_do_conteudo(versao.content, chamada.perfil_id)
    lista = situacao_da_inscricao.nome_da_lista_da_convocacao(chamada, perfil, [])
    return {
        "frase_da_convocacao": desfecho_em_frases.frase_da_convocacao(chamada.especie, lista=lista),
        "rotulo_do_fundamento_da_convocacao": desfecho_em_frases.FUNDAMENTO_DA_CONVOCACAO,
    }


def _proximas_datas(registro, versao, como_atender, *, agora):
    """O que o Cronograma ainda tem pela frente, para quem teve a vaga confirmada (241, FR-14305).

    **Só com a vaga confirmada**: antes dela a data que importa é a da convocação, e outra ao lado
    disputaria com ela. O Edital encerrado ou cancelado não anuncia data, como no Cronograma. Nos
    outros estados nada aqui consulta.
    """
    if como_atender is None or not como_atender.vaga_confirmada:
        return []
    if registro.edital.status in (Edital.Status.ENCERRADO, Edital.Status.CANCELADO):
        return []
    eventos = leitura.cronograma(
        versao.content,
        agora,
        suspensao=suspensao_aberta(registro.edital_id),
        sem_ato=eventos_sem_ato(registro.edital_id, versao.content),
    )
    return [evento for evento in eventos if evento["situacao"] in leitura.PELA_FRENTE]


def _texto_da_comissao(registro, como_atender):
    """O que a comissão escreveu para depois da vaga confirmada (241, FR-14312), ou `None`.

    **Só com a vaga confirmada** (FR-14313): a quem ainda responde à convocação, o texto pareceria
    dar a vaga por certa. O Edital encerrado continua mostrando; o cancelado, não.
    """
    if como_atender is None or not como_atender.vaga_confirmada:
        return None
    if registro.edital.status == Edital.Status.CANCELADO:
        return None
    from processo_seletivo.convocacao.application.depois_da_vaga import vigente

    escrito = vigente(registro.edital_id, registro.profile_id)
    if escrito is None:
        return None
    return {
        "texto": escrito.texto,
        "em": escrito.criado_em,
        "guia": atendimento_da_convocacao.SIGA_A_COMISSAO,
        "contato": atendimento_da_convocacao.FICOU_COM_DUVIDA,
    }


def _titulo_do_painel(registro, chamada, como_atender, da_convocacao, *, documentos):
    """O painel verde no alto da página (231, FR-13310, FR-13311), ou vazio.

    Só com a convocação comunicada: antes disso a notícia não foi dada a ninguém. Nunca na que
    corrige outra, que precisa dizer o que mudou. E só até a pessoa começar a responder: quem volta
    para corrigir um documento devolvido não vem ler parabéns.
    """
    leitura = documentos.get("documentos_da_convocacao")
    if chamada is None or not da_convocacao["enviada_em"]:
        return ""
    if chamada.convocacao_anterior_id is not None:
        return ""
    if leitura and leitura.houve_apresentacao:
        return ""
    if como_atender.situacao not in atendimento_da_convocacao.COM_O_PAINEL:
        return ""
    return desfecho_em_frases.titulo_do_painel(chamada.especie, nome=registro.nome)


def _publicacao_no_gps(chamada, da_convocacao):
    from processo_seletivo.convocacao.application.publicacoes import publicacao_da_convocacao

    comunicacao = da_convocacao["comunicacao"]
    if chamada is None or comunicacao is None or not da_convocacao["enviada_em"]:
        return None
    if not da_convocacao["canal_da_comunicacao"].publicacao:
        return None
    return publicacao_da_convocacao(chamada)


@dataclass(frozen=True)
class ConvocacaoLida:
    """O que a página da convocação lê para dizer o que fazer."""

    documentos: dict
    requerimento: str
    politica: object
    canal: str
    projecao: object
    a_levar: object
    como_atender: object


def ler_a_convocacao(registro, versao, chamada, da_convocacao=None, *, agora):
    """A leitura da página da convocação, inteira: o que falta, o que já chegou e o próximo passo.

    **Pública porque o Apoio ao atendimento pergunta aqui** (236, FR-13824): olhando só o
    vencimento, ele dizia que faltava atender a quem o portal mandava aguardar a comissão.
    """
    if da_convocacao is None:
        da_convocacao = _convocacao_para_a_tela(chamada, agora)
    documentos = _documentos_da_convocacao_para_a_tela(chamada, agora)
    como_se_atende = _como_se_atende(chamada, documentos)
    requerimento, politica = _politica_do_requerimento(registro, chamada, versao.content)
    # O contato do Edital, e o canal da unidade na falta (109, FR-3212; 238, FR-14041): é a
    # convocação deste certame, e não a conta da pessoa.
    canal = atendimento_do_edital.do_edital(registro.edital).canal()
    # **Os blocos, com documento na chamada** (118, FR-3735, revista pela 121): a mesma projeção que
    # o acompanhamento lê, e o template não escreve frase de estado nenhuma. O instante e a correção
    # entram para o cartão do prazo (121, FR-3861, FR-3869).
    projecao = _obrigacoes_da_convocacao(
        documentos,
        politica,
        da_convocacao,
        canal=canal,
        agora=agora,
        corrigida=chamada is not None and chamada.convocacao_anterior_id is not None,
    )
    return ConvocacaoLida(
        documentos=documentos,
        requerimento=requerimento,
        politica=politica,
        canal=canal,
        projecao=projecao,
        a_levar=como_se_atende["a_levar"],
        como_atender=_atendimento(
            registro,
            versao,
            da_convocacao,
            projecao=projecao,
            politica=politica,
            requerimento=requerimento,
            # O status do Processo, lido diretamente (214): sem Requerimento pedido, a política não
            # o dizia, e a página mandava atender uma convocação que ninguém mais registra.
            status_do_processo=registro.edital.processo.status if chamada is not None else "",
            canal=canal,
            como_se_atende=como_se_atende,
            agora=agora,
        ),
    )


def _atendimento(
    registro,
    versao,
    da_convocacao,
    *,
    projecao,
    politica,
    requerimento,
    status_do_processo,
    canal="",
    como_se_atende=None,
    agora=None,
):
    """O atendimento da convocação vigente, ou `None` sem ela (214): a mesma leitura para a página e
    para o acompanhamento, sobre o que as duas já leram (FR-11812)."""
    chamada = da_convocacao["convocacao"]
    if chamada is None:
        return None
    desfecho = da_convocacao["desfecho"]
    return atendimento_da_convocacao.do_candidato(
        inscricao=registro,
        obrigacoes=projecao,
        politica=politica,
        requerimento=requerimento,
        estado=da_convocacao["estado"],
        desfecho=desfecho,
        vencimento=chamada.vencimento,
        status_do_processo=status_do_processo,
        conteudo=versao.content,
        rotulo_do_desfecho=_rotulo_do_desfecho(desfecho),
        canal=canal,
        orientacao=como_se_atende["orientacao"],
        a_levar=como_se_atende["a_levar"],
        agora=agora,
        fuso=ZoneInfo(settings.TIME_ZONE),
    )


def _como_se_atende(chamada, documentos):
    """A forma que o Edital declara, com o que a comissão disse, e o que levar (217, D-006).

    `{"orientacao", "a_levar"}`: a orientação como a página a lê, e a lista só quando o portal não
    recebe os documentos.
    """
    from processo_seletivo.convocacao.application import forma_de_atender as da_chamada
    from processo_seletivo.portal import a_levar

    if chamada is None:
        return {"orientacao": None, "a_levar": None}
    leitura = documentos.get("documentos_da_convocacao")
    lido = da_chamada.da_convocacao(chamada, leitura=leitura)
    return {
        "orientacao": lido.a_dizer,
        "a_levar": (
            None if lido.recebe_arquivo else a_levar.da_leitura(leitura, presencial=lido.presencial)
        ),
    }


def _rotulo_do_desfecho(desfecho):
    """O rótulo do acompanhamento (FR-3750 da `118`), e não a espécie crua."""
    if desfecho is None:
        return ""
    return situacao_da_inscricao.DESFECHOS.get(desfecho.especie, desfecho.get_especie_display())


def _obrigacoes_da_convocacao(
    documentos, politica, da_convocacao, *, canal, agora=None, corrigida=False
):
    """A projeção da `118` sobre o que as duas telas já leram, ou `None` sem documento pedido."""
    leitura = documentos.get("documentos_da_convocacao")
    # **O que não se envia por aqui não é tarefa do portal** (217, FR-12051): sem projeção, não há
    # campo de arquivo, contagem nem limite, e a lista do que levar toma o lugar dela.
    if not leitura or not leitura.recebe_arquivo:
        return None
    return obrigacoes.obrigacoes_da_convocacao(
        leitura=leitura,
        requerimento=politica,
        estado_do_prazo=da_convocacao["estado"],
        causa_do_fechamento=documentos["causa_do_fechamento"],
        desfecho=da_convocacao["desfecho"],
        vencimento=documentos["documentos_vencimento"],
        estado_final_do_processo=documentos["estado_final_do_processo"],
        canal=canal,
        agora=agora,
        corrigida=corrigida,
        prazo_nao_iniciado=da_convocacao["canal_da_comunicacao"].prazo_nao_iniciado,
    )


def _chamada_da_tela(chamada, projecao, como_atender, da_convocacao, versao, selecao, *, agora):
    """O contexto curto, o título por estado, o cartão do prazo e a substituída (121).

    **Com ou sem documento, a mesma chamada** (FR-3868): o título é o da situação (214, FR-11801), e
    o cartão do prazo existe com a convocação aberta. Sem convocação, o título continua o de antes.
    """
    if chamada is None:
        return {"titulo_da_chamada": "Convocação"}
    perfil = _perfil_do_conteudo(versao.content, chamada.perfil_id).get("name", "")
    numero = f"Edital {selecao['numero']}/{selecao['ano']}"
    contexto = f"{perfil} · {numero}" if perfil else numero
    corrigida = chamada.convocacao_anterior_id is not None
    if como_atender.situacao == atendimento_da_convocacao.NADA_A_FAZER:
        # O prazo em destaque pediria o que ninguém pediu (214, FR-11881).
        cartao = None
    elif projecao is not None:
        cartao = projecao.cartao
    elif como_atender.aberta:
        from processo_seletivo.convocacao.domain import nomes as convocacao_nomes

        cartao = obrigacoes.cartao_do_prazo(
            prazo_nao_iniciado=(
                da_convocacao["estado"] == convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO
            ),
            frase_do_nao_iniciado=da_convocacao["canal_da_comunicacao"].prazo_nao_iniciado,
            vencimento=chamada.vencimento,
            agora=agora,
            corrigida=corrigida,
        )
    else:
        cartao = None
    return {
        "contexto_da_chamada": contexto,
        "titulo_da_chamada": como_atender.titulo,
        "cartao_do_prazo": cartao,
        # A imediatamente anterior, do *prefetch* da vigente (R-008), em todos os estados.
        "substituida": obrigacoes.linha_da_substituida(chamada.convocacao_anterior)
        if corrigida
        else "",
    }


# A volta do envio de documento da convocação (121, FR-3870, FR-3871, R-006). Registros próprios,
# e não o aviso e a recusa do topo: a confirmação é o primeiro elemento da chamada, e a recusa mora
# no cartão do item. Guardam identificadores, e não texto do documento, para que o nome e a próxima
# tarefa sejam os da projeção **depois** do envio.
CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO = "confirmacao_da_convocacao"
CHAVE_DA_RECUSA_DA_CONVOCACAO = "recusa_da_convocacao"


def _da_inscricao(request, chave, registro):
    """O registro da volta, consumido **só** pela convocação da inscrição em que o envio aconteceu.

    A sessão é da pessoa, e não da inscrição: quem tem duas convocadas e abre a outra antes da volta
    consumiria ali uma confirmação que não acha item nenhum, e a volta certa chegaria vazia.
    """
    guardado = request.session.get(chave)
    if not guardado or guardado.get("inscricao") != str(registro.id):
        return None
    del request.session[chave]
    return {campo: valor for campo, valor in guardado.items() if campo != "inscricao"}


def _envios_da_volta(guardado):
    """Os envios guardados, como lista (150, R-003).

    **Lê também a forma de antes da `150`** — um envio só, sem lista —, porque a sessão aberta
    durante a implantação ainda a traz, e a volta dela chegaria vazia.
    """
    if not guardado:
        return [], 0
    if "envios" in guardado:
        return list(guardado["envios"]), guardado.get("total") or len(guardado["envios"])
    envio = {campo: guardado[campo] for campo in ("item_id", "apresentacao_id", "ja_recebido")}
    return [envio], 1


def _recusas_da_volta(guardado):
    """As recusas guardadas, uma por cartão, como lista; também a forma de antes da `150`."""
    if not guardado:
        return []
    if "recusas" in guardado:
        return list(guardado["recusas"])
    return [{"ancora": guardado["ancora"], "frase": guardado["frase"]}]


def _volta_do_envio(request, registro, projecao):
    """Consome os dois registros da volta do envio, lidos uma vez só, como `_mensagens`.

    **No envio de vários** (150, FR-5608, FR-5609), os dois são listas: a confirmação diz quantos
    chegaram e liga os recusados aos cartões deles, e cada cartão recusado traz a sua recusa.
    """
    envios, total = _envios_da_volta(
        _da_inscricao(request, CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO, registro)
    )
    recusas = _recusas_da_volta(_da_inscricao(request, CHAVE_DA_RECUSA_DA_CONVOCACAO, registro))
    return {
        "confirmacao_do_envio": (
            obrigacoes.confirmacao_do_lote(
                projecao,
                envios=envios,
                total=total,
                # Os recusados só entram na confirmação do envio de vários: no de um, a recusa é a
                # volta inteira (FR-3871 da `121`), e confirmação e recusa juntas viriam de duas
                # abas, e não de um envio.
                recusas=recusas if total > 1 else (),
            )
            if envios and projecao is not None
            else None
        ),
        "recusas_do_envio": recusas,
    }


def _revisao_do_nao_atendimento(chamada, edital):
    """O que a pessoa lê quando o não atendimento dela deixou de valer (212, FR-11622), ou `None`.

    Só enquanto nada foi registrado depois: com outro resultado, a página diz o dele.
    """
    from processo_seletivo.convocacao.application import revisao
    from processo_seletivo.portal import desfecho as frases

    lida = revisao.ultima_da_chamada(chamada) if chamada is not None else None
    if lida is None:
        return None
    return {
        "frase": frases.frase_da_revisao(
            registrado_em=lida.desfecho.registrado_em,
            revisto_em=lida.registrada_em,
            reabriu=revisao.o_que_volta(lida.desfecho) is None,
            terminou=(
                "Este processo seletivo terminou"
                if edital.processo.status in PROCESSO_FINAL
                else "Este Edital foi cancelado"
                if edital.status == "CANCELADO"
                else ""
            ),
        ),
        "rotulo": frases.MOTIVO_DA_REVISAO,
        "motivo": lida.motivo,
    }


def _convocacao_para_a_tela(chamada, agora):
    """O que as telas do candidato dizem de uma convocação — uma tradução só, para três lugares.

    A tela da convocação, a seção do acompanhamento e o item da lista (059) leem as mesmas quatro
    coisas, e calculá-las em cada view faria a lista dizer "aberta" de uma convocação que a tela
    diz desfechada. **Aberta é a que não tem desfecho**, em qualquer estado de prazo: o vencimento
    decorrido não decide nada sozinho (`FR-274`).
    """
    from processo_seletivo.convocacao.application.selectors import (
        comunicacao_de,
        desfecho_de,
        envio_de,
        estado_de,
        primeiro_envio_de,
    )
    from processo_seletivo.convocacao.domain import vocabulario_do_canal

    if chamada is None:
        return {
            "convocacao": None,
            "desfecho": None,
            "enviada_em": None,
            "estado": None,
            "comunicacao": None,
            "canal_da_comunicacao": vocabulario_do_canal.MENSAGEM,
        }
    # **A palavra é a do canal** (125, FR-3998): na publicação, a referência que a comissão
    # registrou, e não o instante do registro, que não é a data da publicação (D-005).
    comunicacao = comunicacao_de(chamada)
    return {
        "convocacao": chamada,
        "desfecho": desfecho_de(chamada),
        "enviada_em": envio_de(chamada),
        "primeira_enviada_em": primeiro_envio_de(chamada),
        "estado": estado_de(chamada, agora=agora),
        "comunicacao": comunicacao,
        "canal_da_comunicacao": vocabulario_do_canal.canal(comunicacao.forma),
    }


def _documentos_da_convocacao_para_a_tela(chamada, agora):
    """A lista da chamada, o estado de cada item e se ainda se apresenta (115, FR-3577, FR-3612).

    Sem convocação, ou sem documento pedido, a chave fica vazia e a tela é a de antes (FR-3574).

    **`chamada` já é a vigente**, a que `vigentes_por_inscricao` (019) leu com os desfechos e as
    comunicações: reler a cadeia a partir da raiz custava consultas a toda tela com convocação, e o
    acompanhamento passou a fazer esta leitura (118, FR-3734).
    """
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao

    if chamada is None:
        return {"documentos_da_convocacao": None}
    raiz = documentos_da_convocacao.raiz_da_chamada(chamada)
    vigente = chamada
    aberta = documentos_da_convocacao.em_aberto(vigente)
    leitura = documentos_da_convocacao.leitura_da_chamada(raiz, decidida=not aberta)
    if not leitura.pedidos:
        return {"documentos_da_convocacao": None}
    from processo_seletivo.portal.obrigacoes import PRAZO, PROCESSO

    # **A causa do fechamento, da mesma condição que recusa o envio** (118, FR-3721, D-015): não há
    # segunda conta. O desfecho fecha antes de qualquer causa, e a causa só existe com a chamada em
    # aberto; com o Processo em estado final e o prazo decorrido juntos, vale o Processo, porque
    # com ele ninguém confere nem desfecha — oferecer o formulário seria convidar a um ato que não
    # existe mais.
    status = raiz.edital.processo.status
    causa = None
    if aberta and status in PROCESSO_FINAL:
        causa = PROCESSO
    elif aberta and documentos_da_convocacao.prazo_decorrido(vigente, agora=agora):
        causa = PRAZO
    return {
        "documentos_da_convocacao": leitura,
        "documentos_vencimento": vigente.vencimento,
        "pode_apresentar": aberta and causa is None,
        "causa_do_fechamento": causa,
        "estado_final_do_processo": status if causa == PROCESSO else "",
    }


#: O cabeçalho do envio de vários (150, R-002): a posição do documento no lote e o total, `k/n`.
CABECALHO_DO_LOTE = "HTTP_X_ENVIO_DE_VARIOS"
SEM_ARQUIVO = "Escolha um arquivo PDF antes de enviar."


def _posicao_no_lote(request):
    """`(k, n)` do cabeçalho do envio de vários, ou `None` — e malformado vale como ausente."""
    k, barra, n = request.META.get(CABECALHO_DO_LOTE, "").strip().partition("/")
    if not barra or not (k.isdigit() and n.isdigit()):
        return None
    k, n = int(k), int(n)
    return (k, n) if 1 <= k <= n else None


class _TamanhoDeclarado:
    """O arquivo que não viajou, só com o tamanho que o navegador declarou (150, R-009).

    O lote não manda o arquivo acima do limite: o proxy o recusaria sem frase do sistema, e acima
    de 12 MB a recusa nem chegaria à sessão. Mandar só o tamanho ao comando de hoje faz a recusa
    ser **a mesma**, pelas mesmas guardas e na mesma ordem — titularidade, conferido, chamada
    fechada, prazo, e só então o limite, em `shared.arquivos.aceitar`, que olha o tamanho antes de
    ler um byte. Só é usado acima do limite, e por isso só produz recusa: quem mentir o tamanho
    recebe uma recusa no próprio cartão.
    """

    name = ""

    def __init__(self, tamanho):
        self.size = tamanho

    def read(self, *_):
        raise RuntimeError("o arquivo acima do limite não viaja e não se lê")


def _tamanho_declarado_acima_do_limite(request):
    """O tamanho declarado, só quando passa do limite; abaixo dele, vale a ausência do arquivo."""
    bruto = request.POST.get("tamanho_declarado", "")
    if not bruto.isdigit():
        return None
    tamanho = int(bruto)
    return tamanho if tamanho > settings.ARQUIVOS_CANDIDATOS_LIMITE_BYTES else None


@require_http_methods(["POST"])
def apresentar_documento_da_convocacao(request, inscricao_id, item_id):
    """O titular apresenta um arquivo para um item da lista da convocação (115, FR-3578).

    **Volta à tela da convocação**, com o resultado dito lá: a recusa sobre o arquivo e a de prazo
    são as mesmas da inscrição e do requerimento.

    **Aceito, a volta é `#confirmacao`; recusado, o cartão do item** (121, FR-3870, FR-3871). A
    volta ao cartão deixava a confirmação no topo, fora da tela, e o cartão — que já tinha descido
    para *O que você já apresentou* — sem dizer o que acontecera. A confirmação é o primeiro
    elemento da chamada, focável pela âncora sem script; a recusa fica no próprio cartão, e
    `recusa.js` lhe dá o foco.

    **No envio de vários** (150, R-002, R-003), o cabeçalho `X-Envio-De-Varios: k/n` troca o
    redirecionamento por JSON, porque o `fetch` segue o redirecionamento e perde a âncora: o script
    não saberia se a volta era a confirmação ou o cartão. O comando é o mesmo, e cada documento é um
    envio próprio (FR-5605); a sessão acumula o lote, e `k = 1` a zera.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao

    registro, identidade, _ = _inscricao_do_titular(request, inscricao_id)
    lote = _posicao_no_lote(request)
    if lote is not None and lote[0] == 1:
        for chave in (CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO, CHAVE_DA_RECUSA_DA_CONVOCACAO):
            request.session.pop(chave, None)
    arquivo = request.FILES.get("arquivo")
    if arquivo is None and lote is not None:
        tamanho = _tamanho_declarado_acima_do_limite(request)
        if tamanho is not None:
            arquivo = _TamanhoDeclarado(tamanho)
    if arquivo is None:
        tentativas.recusada(
            atos.APRESENTAR_DOCUMENTO, "file_missing", inscricao=registro, item=str(item_id)
        )
        _recusar_no_cartao(request, registro, item_id, SEM_ARQUIVO, lote)
        return _volta_do_documento(request, registro, item_id, lote, "recusado", SEM_ARQUIVO)
    try:
        with tentativas.observar(
            atos.APRESENTAR_DOCUMENTO,
            inscricao=registro,
            item=str(item_id),
            tamanho=arquivo.size,
        ):
            feita = documentos_da_convocacao.apresentar(
                identidade=identidade,
                inscricao_id=registro.id,
                item_id=item_id,
                arquivo=arquivo,
                nome_original=arquivo.name,
                correlation_id=getattr(request, "correlation_id", ""),
            )
    except DomainError as recusa:
        if recusa.status == 404:
            raise
        _recusar_no_cartao(request, registro, item_id, recusa.detail, lote)
        return _volta_do_documento(request, registro, item_id, lote, "recusado", recusa.detail)
    if isinstance(arquivo, _TamanhoDeclarado):
        raise RuntimeError("o comando aceitou um arquivo que não viajou")
    envio = {
        "item_id": str(item_id),
        "apresentacao_id": str(feita.apresentacao.id),
        "ja_recebido": feita.ja_recebido,
    }
    guardado = _acumulado(request, CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO, registro, lote)
    guardado.setdefault("envios", []).append(envio)
    guardado["total"] = lote[1] if lote else 1
    request.session[CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO] = guardado
    resultado = "ja_recebido" if feita.ja_recebido else "recebido"
    return _volta_do_documento(request, registro, item_id, lote, resultado, "")


def _acumulado(request, chave, registro, lote):
    """O registro da volta a acrescentar: o do lote em curso, ou um novo.

    Fora do lote, cada envio começa o seu, como antes da `150`. No lote, o que a sessão guarda de
    **outra** inscrição, ou na forma antiga, não se mistura: começa de novo.
    """
    guardado = request.session.get(chave) if lote is not None else None
    if not guardado or guardado.get("inscricao") != str(registro.id):
        return {"inscricao": str(registro.id)}
    if "envios" not in guardado and "recusas" not in guardado:
        return {"inscricao": str(registro.id)}
    return dict(guardado)


def _volta_do_documento(request, registro, item_id, lote, resultado, frase):
    """O redirecionamento de hoje, ou, no lote, o resultado em JSON (150, contrato §1).

    A `volta` do JSON é a do **acumulado**: a confirmação se algum documento do lote já chegou,
    senão o cartão do primeiro recusado (FR-5608, FR-5609). O `?lote=` só obriga o navegador a
    recarregar — ir da página para ela mesma com outra âncora só rolaria a tela (R-004) —, e a
    convocação o ignora.
    """
    convocacao_da_pessoa = reverse("portal:convocacao", args=[registro.id])
    ancora = f"item-{item_id}"
    if lote is None:
        destino = "confirmacao" if resultado != "recusado" else ancora
        return redirect(f"{convocacao_da_pessoa}#{destino}")
    confirmacao = request.session.get(CHAVE_DA_CONFIRMACAO_DA_CONVOCACAO) or {}
    recusas = (request.session.get(CHAVE_DA_RECUSA_DA_CONVOCACAO) or {}).get("recusas") or []
    if confirmacao.get("inscricao") == str(registro.id) and confirmacao.get("envios"):
        destino = "confirmacao"
    else:
        destino = recusas[0]["ancora"] if recusas else ancora
    corpo = {
        "resultado": resultado,
        "ancora": ancora,
        "volta": f"{convocacao_da_pessoa}?lote={lote[1]}#{destino}",
    }
    if frase:
        corpo["frase"] = frase
    return JsonResponse(corpo)


def _recusar_no_cartao(request, registro, item_id, frase, lote=None):
    """A recusa guardada para o cartão do item, e não para o topo (121, FR-3871).

    No lote (150), as recusas se acumulam, uma por cartão.
    """
    guardado = _acumulado(request, CHAVE_DA_RECUSA_DA_CONVOCACAO, registro, lote)
    guardado.setdefault("recusas", []).append({"ancora": f"item-{item_id}", "frase": frase})
    request.session[CHAVE_DA_RECUSA_DA_CONVOCACAO] = guardado


@require_http_methods(["GET"])
def documento_da_convocacao_do_candidato(request, inscricao_id, apresentacao_id):
    """O titular vê o que apresentou na convocação — mediado, como o documento da inscrição."""
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao
    from processo_seletivo.convocacao.application import selectors as selectors_da_convocacao
    from processo_seletivo.convocacao.models import ApresentacaoDeDocumento
    from processo_seletivo.portal.arquivos import entregar_conferido

    registro, identidade, _ = _inscricao_do_titular(request, inscricao_id)
    apresentacao = (
        ApresentacaoDeDocumento.objects.select_related(
            "documento_da_inscricao", "apresentacao_de_origem", "item__chamada"
        )
        .filter(pk=apresentacao_id, item__inscricao=registro)
        .first()
    )
    # **A convocação que ninguém publicou não existe para o candidato** (125, FR-3985), e o arquivo
    # que ele apresentou antes desta regra também não: a mesma recusa do arquivo inexistente.
    if apresentacao is None or not selectors_da_convocacao.visivel_ao_candidato(
        documentos_da_convocacao.vigente_da_chamada(apresentacao.item.chamada)
    ):
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return entregar_conferido(
        request,
        documentos_da_convocacao.fonte_do_arquivo(apresentacao),
        inscricao=registro,
        identidade=identidade,
        requisito=apresentacao.item.requisito_id,
    )


# O chamado que cada estado de leitura da `029` produz (059, `D-007`). "Ainda indisponível" e "não
# aplicável" ficam de fora de propósito: um botão que só levaria a recusa é pior do que nenhum.
CHAMADO_DO_REQUERIMENTO = {
    requerimento_nomes.DISPONIVEL: "preencher",
    requerimento_nomes.EM_PREENCHIMENTO: "preencher",
    requerimento_nomes.ESTADO_ENVIADO: "conferir",
}


def _requerimento_da_convocacao(registro, chamada, conteudo):
    """O chamado ao requerimento — `"preencher"`, `"conferir"` ou `""` —, só onde há convocação."""
    return _politica_do_requerimento(registro, chamada, conteudo)[0]


def _politica_do_requerimento(registro, chamada, conteudo):
    """O chamado ao requerimento e a `Disponibilidade` de onde ele sai, **só** onde há convocação.

    Sem convocação vigente a resposta é vazia sem consulta nenhuma, e é isso que mantém o zero que a
    `029` prende para o acompanhamento de quem não foi chamado (059, `D-006`). Com ela, a pergunta
    vai à mesma política que a tela do requerimento consulta (`FR-1099`): decidir aqui seria uma
    segunda leitura de disponibilidade, e a pessoa leria um chamado que o comando recusa.

    **A `Disponibilidade` viaja junto** (118, FR-3725): a projeção lê dela a exigência, a situação
    e a disponibilidade, nessa ordem, e a linha informativa da chamada sem documento sai dela
    também — sem consulta nova (D-019).
    """
    if chamada is None:
        return "", None
    apurado = preencher_requerimento.apurar(registro, conteudo)
    estado = apurado.estado_de_leitura
    fechado = apurado.prazo_decorrido or apurado.fechado_pelo_processo
    if fechado and estado != requerimento_nomes.ESTADO_ENVIADO:
        # O prazo da chamada terminou (115, FR-3622), ou o Processo está em estado final (FR-373 da
        # `029`, revista): um botão "preencher" levaria a uma recusa.
        return "", apurado
    return CHAMADO_DO_REQUERIMENTO.get(estado, ""), apurado


def _registrar_leitura_da_convocacao(request, registro, chamada, agora):
    """O acesso autenticado entra na **trilha do Edital**, e o prazo não se move (`FR-288b`).

    **Trilha, e não linha de log.** A pergunta que alguém fará um dia é *"a pessoa teve como
    saber?"*, e ela é respondida na mesma tela em que se responde por uma publicação ou por uma
    convocação — não num arquivo do servidor que ninguém audita e que rotaciona.

    **O ator é o candidato, sem uma permissão sequer**, pela forma que a `009` deixou: o conjunto
    vazio é o que impede a trilha de afirmar autoridade que ele não tem, e o escopo é o do Processo
    porque é dele que o ato trata.

    **Ler não move o relógio.** Nada aqui toca `enviado_em`: o prazo corre do envio da comunicação,
    e abrir a página não é nem o envio nem o recebimento. Se ler iniciasse ou reiniciasse o prazo, a
    pessoa seria punida por conferir — e quem não conferisse ficaria em vantagem.
    """
    from processo_seletivo.auditoria.application import record_event
    from processo_seletivo.inscricoes.application.rascunho import ator_do_candidato

    if chamada is None:
        # Sem convocação não há o que registrar: a página informa que ela não existe, e auditar a
        # ausência encheria a trilha de linhas que não respondem pergunta nenhuma.
        return
    record_event(
        actor=ator_do_candidato(
            identidade_do_candidato.identidade_da_sessao(request), registro.edital
        ),
        permission="",
        operation=LER_CONVOCACAO,
        aggregate=chamada,
        now=agora,
        correlation_id=getattr(request, "correlation_id", "portal-convocacao"),
        reason=(
            f"Leitura da convocação {chamada.id} pela titular da inscrição {registro.id}. "
            "A leitura não inicia nem reinicia prazo."
        ),
        new_state="",
        new_revision=None,
    )


def _inscricao_do_titular(request, inscricao_id):
    identidade = identidade_do_candidato.identidade_da_sessao(request)
    registro = Inscricao.objects.filter(pk=inscricao_id).select_related("edital").first()
    if registro is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    exigir_titularidade(registro, identidade)
    return registro, identidade, selectors.selecao_publica(edital_id=registro.edital_id)


def _bloco_de_documentos(request, inscricao, versao, *, erro="", requisito="", codigo=""):
    resposta = render(
        request,
        "portal/_documentos.html",
        {
            "inscricao": inscricao,
            "selecao": _selecao(versao),
            **_o_que_segue(
                versao.content,
                inscricao,
                falta_o_requerimento=(
                    disponibilidade_do_requerimento.exigido_na_inscricao(versao.content)
                    and exigencia_do_requerimento.falta_requerimento(inscricao)
                ),
            ),
            "documentos": _documentos(versao.content, inscricao),
            "erro_do_envio": erro,
            "requisito_recusado": str(requisito) if erro else "",
            # Foto de celular é o erro mais comum de candidato, e a mensagem explica a causa sem
            # explicar o caminho. Quem não sabe converter continua sem saber (L5 da auditoria).
            "erro_de_imagem": codigo == "file_is_an_image",
            # Resposta de envio, e não render inicial: só aqui o resumo do cabeçalho viaja junto.
            "fragmento": True,
        },
    )
    return marcar_como_privada(resposta)


@require_http_methods(["GET", "POST"])
@resposta_privada
def revisao(request, inscricao_id):
    """A segunda e última tela antes do envio (US5, FR-055 a FR-057).

    Resumo legível, com `Editar` em cada bloco — e voltar não apaga nada, porque não há nada a
    perder: os dados já foram gravados na passagem para cá e os arquivos persistiram no envio de
    cada um.

    O aviso de Retificação aparece **aqui**, antes das declarações: confirmar que leu o Edital
    atualizado é parte do ato, e mostrá-lo depois seria pedir concordância com o que ela não viu.
    """
    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    if registro.status in ENVIADAS:
        # A cancelada também: ela nunca volta a ser rascunho (190, FR-9204).
        return redirect(reverse("portal:comprovante", args=[registro.id]))
    conteudo = versao.content
    retificado = edital_foi_retificado(registro, versao)
    erros = []
    # O que a pessoa marcou volta marcado. Uma recusa não pode custar o que já estava certo
    # (SC-UX-007): quem marca uma das duas e esquece a outra reencontrava as duas em branco.
    declaracoes = {
        "veracidade": bool(request.POST.get("veracidade")),
        "ciencia": bool(request.POST.get("ciencia")),
    }
    if request.method == "POST":
        if request.POST.get("reconhecer_versao"):
            reconhecer_versao(
                identidade=identidade,
                inscricao=registro,
                versao=versao,
                correlation_id=getattr(request, "correlation_id", ""),
            )
            # Redirect para um GET novo, e não render direto: no GET seguinte a reconhecida **é** a
            # vigente, e é só então que o botão de envio aparece (015, FR-059).
            return redirect(reverse("portal:revisao", args=[registro.id]))
        else:
            try:
                with tentativas.observar(atos.ENVIAR_INSCRICAO, inscricao=registro):
                    registro = enviar_inscricao(
                        identidade=identidade,
                        inscricao=registro,
                        declaracoes=declaracoes,
                        # A chave é da Inscrição e da revisão dela: o mesmo botão apertado duas
                        # vezes reserva a mesma chave, e a segunda tentativa devolve o mesmo
                        # resultado.
                        idempotency_key=f"envio-{registro.id}-{registro.revision}",
                        conferido=request.POST.get("conferido", ""),
                        correlation_id=getattr(request, "correlation_id", ""),
                    )
                _confirmar_por_email(request, registro, identidade)
                return redirect(reverse("portal:comprovante", args=[registro.id]))
            except DomainError as exc:
                erros.append(exc.detail)
                registro.refresh_from_db()
                retificado = edital_foi_retificado(registro, versao)
                if exc.code == "review_outdated":
                    # Ela declarou verdadeiro o que lia antes, e não o que a página mostra agora.
                    declaracoes["veracidade"] = False
    fatos_para_conferir = _fatos_para_conferir(conteudo, registro, identidade)
    agora = timezone.now()
    # **O teto, dito antes do envio que ele limita** (015, FR-063; RC-12). Atingido, a tela troca o
    # botão pelo aviso, como faz com o prazo encerrado: a recusa continua sendo do comando, e a
    # tela apenas a antecipa (Princípio IV). O rascunho fica como está — rascunho não consome
    # direito (FR-064), e uma Retificação que suba o teto o devolve ao envio. A contagem só existe
    # quando há teto: sem ele, não há o que contar.
    teto = teto_de_inscricoes(conteudo)
    enviadas = outras_enviadas_no_edital(registro) if teto is not None else 0
    return render(
        request,
        "portal/revisao.html",
        {
            "inscricao": registro,
            "teto": teto,
            "enviadas": enviadas,
            "teto_atingido": teto is not None and teto_atingido(conteudo, enviadas=enviadas),
            "selecao": _selecao(versao, agora),
            **_fechamento_para_a_tela(registro, conteudo, agora),
            "perfil": _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id)),
            "modalidade": _modalidade_da_inscricao(conteudo, registro),
            "consequencia": _consequencia_da_modalidade(
                _modalidades_ofertadas(
                    conteudo, _perfil_do_conteudo(conteudo, registro.profile_id), registro
                )
            ),
            "grupo": grupos_de_prioridade.nome(conteudo, registro.grupo_id),
            "falta_o_grupo": not grupos_de_prioridade.escolha_valida(conteudo, registro.grupo_id),
            "falta_a_concorrencia": _falta_a_concorrencia(conteudo, registro),
            "identidade": identidade,
            "documentos": _documentos(conteudo, registro),
            "onde_mora": residencia.em_palavras(registro),
            "falta_dizer_onde_mora": falta_dizer_onde_mora(conteudo, registro),
            **_pendencias_da_revisao(conteudo, registro),
            "retificado": retificado,
            # O que a Retificação deixou de exigir, listado **antes** de a pessoa confirmar: sem
            # isso, o descarte seria silencioso, e sem descarte nenhum ela ficaria presa numa
            # recusa de envio sem saída (FR-031).
            "descartes_da_retificacao": (
                documentos_que_a_retificacao_invalida(registro, versao) if retificado else []
            ),
            # Os modelos que mudaram entre a versão que a pessoa reconheceu e a vigente (020). O
            # aviso genérico — "houve alteração" — não faz ninguém olhar para o formulário que já
            # preencheu e assinou, e é justamente esse o caso em que ela mais perde trabalho.
            "modelos_alterados": (_modelos_alterados(registro, conteudo) if retificado else []),
            "erros": erros,
            "declaracoes": declaracoes,
            "conferido": o_que_se_confere(registro, identidade),
            # Os dados exigidos, para conferir: eles se preenchem em "Sua inscrição" (280).
            "fatos": fatos_para_conferir,
            "falta_dado_do_edital": any(fato["falta"] for fato in fatos_para_conferir),
            "etapas": etapas_ate(1),
        },
    )


def _confirmar_por_email(request, registro, identidade):
    """O recibo do envio, na caixa de quem enviou — depois de a inscrição estar gravada.

    Chamado aqui, e não dentro de `enviar_inscricao`: o ato é do domínio, a mensagem é do canal, e
    amarrar um ao outro faria uma falha de SMTP desfazer uma inscrição válida (ver `mensagem.py`).

    **Uma vez só, e com rastro** (181): `confirmacao.confirmar` trava a inscrição, não envia de novo
    o que já foi aceito — o duplo clique simultâneo devolve a mesma inscrição às duas requisições, e
    as duas chegavam aqui — e registra cada tentativa na trilha. A mesma chamada serve à nova
    tentativa que a titular pede no comprovante.
    """
    if registro.versao_aceita is None:
        # A enviada sem versão aceita não tem o que a mensagem diz; o comprovante dela também não.
        return None
    return confirmacao.confirmar(
        inscricao=registro,
        ator=ator_do_candidato(identidade, registro.edital),
        montar_dados=lambda: dados_da_confirmacao(request, registro),
        correlation_id=getattr(request, "correlation_id", ""),
    )


def dados_da_confirmacao(request, registro):
    """Os dados da mensagem, lidos do que o comprovante mostra.

    Lê a **versão aceita**, como o comprovante: a mensagem e o papel precisam dizer a mesma coisa,
    e a vigente pode já ter mudado por Retificação no instante seguinte.
    """
    aceita = registro.versao_aceita
    dados = _dados_do_comprovante(request, registro, aceita.content, aceita)
    campos = dict(dados["campos"])
    return {
        "protocolo": dados["protocolo"],
        "verificacao": dados["codigo_de_verificacao"],
        # O comprovante **desta** inscrição, e não a vitrine (181, FR-8357). O link não autentica:
        # sem sessão, o comprovante leva ao acesso, e depois do código volta para cá.
        "endereco": request.build_absolute_uri(reverse("portal:comprovante", args=[registro.id])),
        # Sem CPF e sem telefone: não ajudam quem lê, e viajam com a mensagem encaminhada.
        "selecao": f"{campos['Processo Seletivo']}\nEdital {campos['Edital']}",
        "edital": campos["Edital"],
        "perfil": campos["Perfil de Vaga"],
        "modalidade": campos["Concorrência"],
        "quando": campos["Enviada em"],
        "documentos": dados["documentos"],
        # A unidade que o ato gravou, a mesma do comprovante em papel (109, FR-3209, D-004).
        "assinatura": identificacao.do_ato(
            dados["unidade"]["sigla"], registro.edital.institution_scope
        ).rotulo,
    }


#: O que a tela diz a quem pede a nova tentativa antes do intervalo (181, FR-8363).
ESPERE_PARA_TENTAR_DE_NOVO = (
    "Acabamos de tentar enviar a confirmação. Espere um minuto antes de tentar de novo."
)


@require_http_methods(["POST"])
@resposta_privada
def confirmar_de_novo(request, inscricao_id):
    """A nova tentativa da confirmação, pedida pela titular no comprovante (181, FR-8363, D-003).

    **Só a titular, e só da enviada** (FR-8364): sem sessão, de outra pessoa ou de rascunho, a mesma
    resposta de inscrição inexistente, e nada sai. Se a confirmação já foi aceita — a aba antiga, o
    botão apertado duas vezes —, `confirmar` não envia nada, e a tela continua dizendo que saiu.
    """
    registro, identidade, _ = _inscricao_do_titular(request, inscricao_id)
    if registro.status != Inscricao.Status.SUBMETIDA:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    ultima = confirmacao.ultima(registro)
    if ultima is not None and not ultima.enviada and confirmacao.espera_para_tentar_de_novo(ultima):
        # O intervalo de um minuto (FR-8363): o clique repetido não vira carga sobre um servidor de
        # correio fora do ar. `confirmar` também o recusa; aqui só se diz à pessoa por quê.
        _avisar(request, ESPERE_PARA_TENTAR_DE_NOVO)
    else:
        _confirmar_por_email(request, registro, identidade)
    return redirect(reverse("portal:comprovante", args=[registro.id]))


def _unidade_da_versao(versao):
    """A unidade como a Publicação que originou esta versão a registrou (060, FR-1115).

    Da Publicação, e não do registro de Unidades: o comprovante prova o que o candidato aceitou, e a
    unidade renomeada depois não reescreve o papel que ele guardou.
    """
    publicacao = versao.source_publication
    return {
        "sigla": publicacao.unidade_sigla,
        "nome": publicacao.unidade_nome,
        "cabecalho": list(publicacao.unidade_cabecalho),
    }


def _nome_no_ato(registro, instante):
    """O nome no comprovante, como valia no ato (243, FR-14505).

    A página mostra o resumo do arquivo, e o nome social informado depois mudaria os bytes dele.
    """
    # Sem instante ainda não houve ato: vale o de agora.
    social = (
        nome_social_da_conta.valia_em(registro.identity_subject, instante)
        if instante is not None
        else registro.nome_social
    )
    return linhas_do_nome(registro, social=social, rotulo="Candidato")


def _dados_do_comprovante(request, registro, conteudo, versao, *, nomes=None):
    """Os fatos do comprovante, num lugar só.

    `nomes` são os de agora, para a tela; sem eles, os do dia do envio, que são os do arquivo (243).

    A página e o PDF são duas apresentações do mesmo documento, e montá-los de fontes diferentes
    faria os dois divergirem na primeira mudança — o candidato teria uma tela e um papel que não
    dizem a mesma coisa.
    """
    documentos = _documentos(conteudo, registro)
    enviados = DocumentoSubmetido.objects.filter(inscricao=registro)
    perfil = _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id))
    selecao = _selecao(versao)
    modalidade = _modalidade_da_inscricao(conteudo, registro)
    # O grupo **declarado**, e só no Edital que os tem (204, FR-10809): a linha ausente mantém o
    # comprovante das demais inscrições byte a byte o que já era.
    grupo = grupos_de_prioridade.nome(conteudo, registro.grupo_id)
    aceita = registro.versao_aceita
    return {
        "unidade": _unidade_da_versao(versao),
        "protocolo": registro.protocolo,
        "codigo_de_verificacao": codigo_de_verificacao(registro, enviados),
        "endereco": request.build_absolute_uri(reverse("portal:vitrine")),
        "campos": [
            ("Processo Seletivo", f"{selecao['processo_titulo']} ({selecao['processo_codigo']})"),
            ("Edital", f"{selecao['numero']}/{selecao['ano']}"),
            ("Perfil de Vaga", perfil["nome"]),
            *([("Grupo", grupo)] if grupo else []),
            ("Concorrência", modalidade),
            *_fatos_do_comprovante(conteudo, registro),
            *(nomes or _nome_no_ato(registro, registro.submitted_at)),
            ("CPF", formatar_cpf(registro.cpf)),
            ("E-mail", registro.email),
            ("Telefone", registro.telefone),
            ("Enviada em", comprovante_pdf.instante(registro.submitted_at)),
            (
                "Versão do Edital",
                (f"vigente desde {comprovante_pdf.instante(aceita.valid_from)}" if aceita else ""),
            ),
        ],
        "documentos": [
            {
                "requisito": linha["nome"],
                "arquivo": linha["enviado"].nome_original,
                "tamanho": linha["tamanho"],
                "quando": comprovante_pdf.instante(linha["enviado"].uploaded_at),
                "resumo": linha["enviado"].content_hash,
            }
            for linha in documentos["linhas"]
            if linha["enviado"]
        ],
    }


@require_http_methods(["GET"])
def comprovante_em_pdf(request, inscricao_id):
    """O comprovante como arquivo, e não como página impressa (FR-063).

    Gerado no servidor porque é documento: nome de arquivo próprio, sem o endereço que o navegador
    escreve na folha, e **bytes determinísticos** — o mesmo comprovante gera sempre o mesmo
    arquivo, e é isso que permite publicar o resumo do próprio documento.

    Titularidade decide o acesso, como em toda página da inscrição: conhecer o identificador não
    autoriza (FR-071).
    """
    registro, _identidade, versao = _inscricao_do_titular(request, inscricao_id)
    # O comprovante do envio continua valendo depois do cancelamento (190, FR-9220): é a prova do
    # envio, que aconteceu; o do cancelamento é outro arquivo.
    if registro.status not in ENVIADAS:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    versao = registro.versao_aceita or versao
    dados = _dados_do_comprovante(request, registro, versao.content, versao)
    # O escritor que a inscrição registrou no envio (178, FR-8163): o mesmo que a página usou para
    # calcular o resumo que mostra, ou o resumo deixaria de conferir (FR-8165).
    arquivo = comprovante_pdf.render_comprovante_pdf(dados, pdfa=registro.comprovante_em_pdfa)
    resposta = HttpResponse(arquivo, content_type="application/pdf")
    # `attachment`, e não `inline`: o candidato veio buscar um arquivo para guardar, e abrir no
    # visualizador do navegador o devolveria à mesma tela de onde saiu.
    resposta["Content-Disposition"] = f'attachment; filename="Comprovante {registro.protocolo}.pdf"'
    return marcar_como_privada(resposta)


@require_http_methods(["GET"])
@resposta_privada
def comprovante(request, inscricao_id):
    """O que a pessoa leva embora (FR-063).

    Imprimível pelo navegador, e não PDF gerado: o comprovante não é ato normativo — é a prova de
    que a inscrição chegou, e o navegador já sabe imprimir uma página.

    **Sem identidade na sessão, o acesso, e antes de qualquer consulta** (181, FR-8357). O link da
    confirmação leva aqui, e sem sessão ele dava 404 à própria titular. É o desenho da convocação
    (121, FR-3876): a resposta não depende do identificador, e a titularidade é conferida na volta.
    """
    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        return ao_acesso
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    if registro.status not in ENVIADAS:
        return redirect(reverse("portal:inscricao", args=[registro.id]))
    # O comprovante é a prova de um ato, e o ato aconteceu sob uma versão. Ler a vigente faria o
    # Perfil e a modalidade impressos mudarem depois de uma Retificação — um comprovante que se
    # reescreve não prova nada (FR-058, FR-063).
    vigente = versao
    versao = registro.versao_aceita or versao
    conteudo = versao.content
    from processo_seletivo.coincidencias.application.evidencias import acoes_por_inscricao

    identificacao_da_coincidencia = acoes_por_inscricao(
        [registro], identity_subject=identidade.subject, agora=timezone.now()
    ).get(registro.id)
    # Os e-mails da conta, para o convite do segundo e para não dizer que a mensagem foi a um que
    # já saiu dela (237, FR-13900, FR-13912).
    da_conta = enderecos_da_conta(identidade.subject)
    nomes = linhas_do_nome(registro, rotulo="Candidato")
    return render(
        request,
        "portal/comprovante.html",
        {
            "inscricao": registro,
            # A tela trata a pessoa pelo nome de agora; o arquivo é o do dia do envio, e a página o
            # diz quando os dois diferem (243).
            "nomes": nomes,
            "nome_do_arquivo_e_outro": nomes != _nome_no_ato(registro, registro.submitted_at),
            "selecao": _selecao(versao),
            "unidade": _unidade_da_versao(versao),
            "perfil": _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id)),
            "localidade": _perfil_do_conteudo(conteudo, registro.profile_id).get("locality", ""),
            "agora_para_a_pessoa": _o_que_acontece_agora(registro, vigente, timezone.now()),
            "dados_exigidos": _fatos_do_comprovante(conteudo, registro),
            "modalidade": _modalidade_da_inscricao(conteudo, registro),
            "grupo": grupos_de_prioridade.nome(conteudo, registro.grupo_id),
            "identidade": identidade,
            "documentos": _documentos(conteudo, registro),
            "etapas": etapas_ate(2),
            # A versão sob a qual a inscrição foi feita, no próprio comprovante: é ela que diz a
            # que regras a pessoa respondeu, e uma Retificação posterior não a altera (FR-058).
            "versao_aceita": registro.versao_aceita,
            # O documento diz quando foi emitido: o cabeçalho do navegador não é parte dele, e
            # quem imprime meses depois precisa saber de quando é o papel que tem em mãos.
            "agora": timezone.now(),
            # O código que prova que **este papel** é o que o sistema emitiu. O resumo de cada
            # arquivo responde pelos anexos; este responde pelo comprovante.
            "codigo_de_verificacao": codigo_de_verificacao(
                registro, DocumentoSubmetido.objects.filter(inscricao=registro)
            ),
            # O resumo do **arquivo** que o botão baixa. Só é possível publicá-lo porque o PDF é
            # determinístico: gerado agora para calcular o resumo, ele sairá idêntico quando o
            # candidato clicar, e idêntico de novo daqui a um ano.
            "resumo_do_pdf": sha256(
                comprovante_pdf.render_comprovante_pdf(
                    _dados_do_comprovante(request, registro, conteudo, versao),
                    pdfa=registro.comprovante_em_pdfa,
                )
            ).hexdigest(),
            # Formatado na saída, e não só na entrada: inscrições anteriores a esta correção
            # guardaram o CPF como a pessoa digitou.
            "cpf_do_candidato": formatar_cpf(registro.cpf),
            # O que aconteceu com a mensagem, pela última tentativa (181, FR-8362). Sem tentativa —
            # a inscrição anterior à 181, o cenário de treinamento —, a tela não afirma nada.
            "confirmacao": (
                confirmacao.ultima(registro)
                if registro.status == Inscricao.Status.SUBMETIDA
                else None
            ),
            "endereco_da_confirmacao": registro.email
            if canonizar(registro.email) == canonizar(identidade.email)
            else "",
            "endereco_da_proxima": identidade.email or registro.email,
            "convidar_segundo_email": len(da_conta) == 1
            and registro.status == Inscricao.Status.SUBMETIDA,
            # **A cancelada mostra o comprovante do envio com a faixa do cancelamento** (190,
            # FR-9220): o envio aconteceu e o papel o prova; a tela diz, fora do papel, que a
            # inscrição deixou de valer. A confirmação não é reenviada de uma inscrição cancelada.
            "cancelamento": getattr(registro, "cancelamento", None)
            if registro.status == Inscricao.Status.CANCELADA
            else None,
            # Só a frase do intervalo (FR-8363); a recusa, quando houver, é de outra tela.
            "aviso_da_confirmacao": request.session.pop(CHAVE_DO_AVISO, ""),
            # A confirmação continua começando pelo ato concluído; a identificação é uma ação
            # separada e nunca transforma o documento em condição do protocolo (182, UX-1040).
            "identificacao_da_coincidencia": identificacao_da_coincidencia,
        },
    )


def _fatos_para_conferir(conteudo, registro, identidade):
    """O que vai congelar no envio, contra o que o Edital exige: o valor, ou o que falta."""
    exigidos = fatos_do_edital.do_perfil(conteudo, registro.profile_id)
    guardados = fatos_do_edital.ainda_valem(exigidos, registro.fatos_do_rascunho)
    pendentes = {
        str(fato["id"]): frase for fato, _, frase in pendencias_dos_fatos(conteudo, registro)
    }

    def valor(fato):
        if fato["type"] == tipos_de_dado.NASCIMENTO:
            # Sem ela, quem diz que falta é a linha de "Seus dados", que leva ao cadastro.
            data = identidade.data_nascimento
            return f"{data:%d/%m/%Y}, a do seu cadastro" if data else "Falta no seu cadastro."
        chave = str(fato["id"])
        return "" if chave in pendentes else fatos_do_edital.em_palavras(guardados[chave])

    return [
        {
            "nome": fato.get("label", ""),
            "falta": pendentes.get(str(fato["id"]), ""),
            "valor": valor(fato),
        }
        for fato in exigidos
    ]


def _fatos_do_comprovante(conteudo, registro):
    """`[(nome, valor)]` para o papel (282, FR-18706)."""
    return [
        (nome, f"{valor.valor_data:%d/%m/%Y}" if valor.valor_data else str(valor.valor_inteiro))
        for nome, valor, no_papel in _fatos_informados(conteudo, registro)
        if no_papel
    ]


def _o_que_acontece_agora(registro, vigente, agora):
    """O que vem depois do envio, **pelo que este Edital configurou** (282, FR-18703).

    Da mesma leitura do acompanhamento, e não de outra: quem volta meses depois pode ter renunciado,
    sido eliminado ou confirmado a vaga, e uma segunda conta diria "há uma convocação aberta" a quem
    já respondeu. O que já foi decidido não se resume aqui: a tela leva a quem o explica.
    """
    if registro.status != Inscricao.Status.SUBMETIDA:
        return None
    from processo_seletivo.convocacao.domain.nomes import CONVOCADO_VENCIMENTO_DECORRIDO

    lida = ler_a_situacao(registro, vigente, agora=agora)
    situacao = lida["situacao"]
    terminou = registro.edital.status in (Edital.Status.ENCERRADO, Edital.Status.CANCELADO)
    proximos = []
    if situacao.provisoria and not terminou:
        proximos = leitura.agora_e_proximo(
            vigente.content, agora, suspensao=suspensao_aberta(registro.edital_id)
        )["proximos"]
    return {
        "sem_efeito": bool(lida["efeito_de_cpf"] and lida["efeito_de_cpf"]["sem_efeito"]),
        "convocacao_aberta": situacao.codigo == situacao_da_inscricao.CONVOCADO
        and registro.edital.processo.status not in PROCESSO_FINAL,
        "convocacao_vencida": lida["estado"] == CONVOCADO_VENCIMENTO_DECORRIDO,
        "passo": next((p for p in lida["passos"] if p.estado == passo_da_etapa.FALTA), None)
        if situacao.codigo == situacao_da_inscricao.PASSO_PENDENTE
        else None,
        "prazo_do_passo": situacao.prazo_do_passo.rstrip("."),
        "cancelado": registro.edital.status == Edital.Status.CANCELADO,
        "terminou": terminou,
        "so_enviada": situacao.codigo == situacao_da_inscricao.INSCRICAO_ENVIADA,
        "proxima": next(iter(proximos), None),
    }


def _fatos_informados(conteudo, inscricao):
    """`[(nome, valor, no papel)]` dos dados exigidos, com o nome da versão aceita (278, 282).

    Fora do papel ficam os de quem enviou antes da `282`, cujo comprovante já foi mostrado sem eles,
    e a data de nascimento do cadastro: o papel circula, e a `180` decidiu que ele não a mostra. O
    código de verificação a protege, e a conferência da inscrição a diz à titular (FR-18708).
    """
    exigidos = fatos_do_edital.do_perfil(conteudo, inscricao.profile_id)
    if not exigidos:
        return []  # Sem ir ao banco: a maior parte dos Editais não exige dado nenhum.
    valores = {str(valor.fato_id): valor for valor in inscricao.fatos.all()}
    return [
        (
            fato.get("label", ""),
            valores[str(fato["id"])],
            inscricao.comprovante_com_dados and fato.get("type") != tipos_de_dado.NASCIMENTO,
        )
        for fato in exigidos
        if str(fato["id"]) in valores
    ]


def _falta_a_concorrencia(conteudo, inscricao) -> bool:
    """Todas as opções têm Modalidade, e nenhuma foi escolhida: o envio recusa, e a revisão já diz.

    Com uma só, não há o que escolher: ela é informada, e não perguntada (FR-038).
    """
    ofertadas = _modalidades_ofertadas(
        conteudo, _perfil_do_conteudo(conteudo, inscricao.profile_id), inscricao
    )
    return (
        len(ofertadas) > 1
        and all(item["id"] for item in ofertadas)
        and not any(item["selecionada"] for item in ofertadas)
    )


def _modalidade_da_inscricao(conteudo, inscricao):
    # A regra mora em `nome_da_modalidade`, e não aqui: a gestão lê a mesma inscrição, e duas
    # regras deixariam a Mesa em branco onde o comprovante diz "Ampla concorrência". O que fica
    # aqui é o que é só do candidato: no Perfil sem Modalidade nenhuma, nada lhe foi perguntado, e
    # a linha continua ausente, como sempre esteve (FR-038).
    if not modalidades_publicadas(conteudo, inscricao.profile_id):
        return ""
    return nome_da_modalidade(conteudo, inscricao.profile_id, inscricao.modality_id)


# ---------------------------------------------------------------------------
# O resultado divulgado (017). Duas rotas públicas, sem autenticação e sem conta.
#
# **A fronteira é a ausência da consulta, e não um filtro na serialização.** Estas views leem a
# publicação e desserializam `conteudo_publico`. Nenhuma consulta daqui alcança `Inscricao`,
# `PosicaoNaOrdem`, `VersaoConsolidada` ou `SituacaoDivulgada` — a situação individual de quem foi
# considerado mora em tabela à parte, e a superfície pública não tem caminho até ela (T-010,
# T-013). Um filtro no template protegeria a mesma coisa e dependeria de ninguém o remover.
#
# **O número de consultas é constante**: a publicação e a cadeia que diz se ela ainda é a vigente.
# O custo não é — desserializar, montar o HTML e transmiti-lo crescem com o número de posições,
# como em qualquer lista. O que se promete, e o que o teste mede, é derivada zero em consultas.
# ---------------------------------------------------------------------------


@require_http_methods(["GET"])
def resultado(request, publicacao_id):
    """A página pública de um resultado divulgado (FR-047, FR-049).

    **Abrir não recalcula nada.** O conteúdo está gravado, não recomposto: uma Retificação
    posterior não alcança a divulgação concluída porque não há o que alcançar (FR-010, FR-045).
    """
    publicacao = publicacao_de_resultado(publicacao_id)
    if publicacao is None:
        raise Http404
    conteudo = json.loads(bytes(publicacao.conteudo_publico).decode("utf-8"))
    # **Sucedida é uma pergunta; qual é a vigente é outra.** A primeira se responde pela cadeia já
    # trazida no `prefetch` — tem sucessora, logo não vale mais. A segunda **não** é a sucessora
    # imediata: numa cadeia P1 → P2 → P3, a sucessora de P1 é P2, que também já foi sucedida, e
    # oferecê-la levaria de um resultado histórico a outro. Vigente é a que ninguém sucedeu, e é
    # ela que a FR-044 manda oferecer.
    foi_sucedida = bool(publicacao.sucessoras.all())
    # **A vigente é a da mesma lista** (021, D-015, FR-068). Sem o eixo, uma publicação de PPI
    # sucedida oferecia "ver o resultado vigente" apontando para a ampla concorrência — mandando
    # quem consulta a ordem de uma lista para a ordem de outra.
    vigente = (
        vigente_do_marco(
            edital=publicacao.edital,
            marco_id=publicacao.marco_id,
            lista_id=publicacao.lista_id,
        )
        if foi_sucedida
        else None
    )
    # **O prazo de recurso, na página que o público abre** (047, `FR-769`). É a conta que a
    # interposição aplica, e não outra: a data dita aqui é a data em que o sistema deixa de aceitar
    # a peça. Só na vigente — a sucedida leva à vigente, e é lá que o prazo se lê.
    prazo = None
    nao_cabe_recurso = False
    if not foi_sucedida:
        # A norma citada e a vigente, lidas uma vez para as duas perguntas.
        norma = {
            "conteudo": conteudo_citado(publicacao),
            "vigente": conteudo_vigente(publicacao.edital),
        }
        janela = janela_da_publicacao_divulgada(publicacao, **norma)
        if janela is not None:
            abre, fecha = janela
            prazo = {"abre": abre, "fecha": fecha, "aberto": timezone.now() <= fecha}
        # O Edital que nega o recurso o diz também aqui, e não só no PDF (225, FR-12754).
        nao_cabe_recurso = prazo is None and edital_nega_recurso(publicacao, **norma)
    return render(
        request,
        "portal/resultado.html",
        {
            "publicacao": publicacao,
            "cabecalho": conteudo["cabecalho"],
            # **A lista, sempre com nome** — também a ampla concorrência, gravada sem ele. A página
            # do Edital já dizia a lista de cada link (#255), e quem chegava à publicação da ampla
            # não encontrava nela, nem no título da aba, de que lista era: as três ordens de um
            # marco abriam com o mesmo cabeçalho.
            "lista": nome_da_lista(conteudo["cabecalho"]),
            "posicoes": conteudo["posicoes"],
            "partes": partes_por_grupo(conteudo["posicoes"]),
            # A coluna do nome como o ato a gravou, e "Candidato" no ato anterior a 13/11: a página
            # diz o que o PDF gravado diz (vocabulario_dos_atos).
            "rotulo_da_pessoa": vocabulario_dos_atos.rotulo_da_pessoa(conteudo["cabecalho"]),
            "foi_sucedida": foi_sucedida,
            "vigente": vigente,
            "prazo": prazo,
            "nao_cabe_recurso": nao_cabe_recurso,
            # A direção inversa da `FR-044` da 017 (047, `FR-773`): a vigente leva às anteriores.
            "anteriores": anteriores_da_cadeia(publicacao),
            # **Não nasce natureza nova** (FR-087). A definitiva que corrige outra é apresentada
            # pela **causa** — a decisão que a motivou —, derivada da cadeia. Uma natureza
            # `DEFINITIVA_RETIFICADA` seria terceiro valor no enum, mais um par na regra de não
            # regressão, e toda leitura de natureza mudando para dizer o que a cadeia já diz.
            "correcoes": _correcao_da_publicacao(publicacao),
            "edital_id": publicacao.edital_id,
        },
    )


def _inscricao_publicada(inscricao):
    """O que o ato vigente das inscrições diz desta inscrição, pronto para a função pura (148)."""
    from processo_seletivo.divulgacao.application.inscricoes import situacao_publicada

    lida = situacao_publicada(inscricao)
    if lida is None:
        return None
    ato = lida["ato"]
    # A tradução para o vocabulário da tela: a função pura fala de "aceita", e não do ato.
    traducao = {
        "RECEBIDA": situacao_da_inscricao.RECEBIDA_NO_ATO,
        "DEFERIDA": situacao_da_inscricao.ACEITA_NO_ATO,
        "INDEFERIDA": situacao_da_inscricao.NAO_ACEITA_NO_ATO,
    }
    return {
        "natureza": lida["natureza"],
        "situacao": traducao[lida["situacao"]],
        "publicado_em": ato.publicado_em,
        "etapa_id": str(ato.etapa_id) if ato.etapa_id else "",
        "link": reverse("portal:publicacao-das-inscricoes", args=[ato.id]),
    }


def _inscricoes_publicadas(edital):
    """`{vigente, anteriores, recurso_ate}` da cadeia das inscrições, ou `None` sem ato (148)."""
    from processo_seletivo.divulgacao.application.inscricoes import cadeia

    atos = cadeia(edital)
    if not atos:
        return None
    vigente = atos[-1]
    aberto = vigente.recurso_ate is not None and timezone.now() <= vigente.recurso_ate
    return {
        "vigente": vigente,
        "anteriores": list(reversed(atos[:-1])),
        "recurso_ate": vigente.recurso_ate if aberto else None,
    }


@require_http_methods(["GET"])
def publicacao_das_inscricoes(request, publicacao_id):
    """A página pública de um ato sobre as inscrições (148, FR-5428).

    **Lê os bytes gravados, e nada recompõe** — como a página do resultado: uma correção posterior
    não alcança o ato porque não há o que alcançar. A sucessão é dita em texto, e o sucedido leva ao
    vigente; o vigente leva aos anteriores.
    """
    from processo_seletivo.divulgacao.application import inscricoes as atos_das_inscricoes
    from processo_seletivo.divulgacao.domain.inscricoes import (
        FRASE_DAS_LISTAS,
        grupos_publicados,
        tem_lista_reservada,
    )
    from processo_seletivo.divulgacao.infrastructure.documento_das_inscricoes import (
        frase_da_natureza,
        frase_da_sucessao,
    )

    publicacao = atos_das_inscricoes.publica(publicacao_id)
    if publicacao is None:
        raise Http404
    conteudo = json.loads(bytes(publicacao.conteudo_publico).decode("utf-8"))
    cadeia = atos_das_inscricoes.cadeia(publicacao.edital)
    vigente = cadeia[-1] if cadeia else None
    foi_sucedida = vigente is not None and vigente.id != publicacao.id
    anteriores = [ato for ato in cadeia if ato.publicado_em < publicacao.publicado_em]
    prazo = None
    if publicacao.recurso_ate is not None:
        aberto = timezone.now() <= publicacao.recurso_ate
        prazo = {"fecha": publicacao.recurso_ate, "aberto": aberto}
    cabecalho = conteudo["cabecalho"]
    # Os dois formatos dos bytes numa leitura só (FR-5447): o ato anterior à revisão de 12/11 vem
    # como uma lista sem nome por Perfil, e o template não ganha um segundo caminho.
    grupos = grupos_publicados(conteudo)
    return render(
        request,
        "portal/publicacao_das_inscricoes.html",
        {
            "publicacao": publicacao,
            "cabecalho": cabecalho,
            "conteudo": conteudo,
            # As palavras com que o ato nomeia a pessoa, como ele as gravou (vocabulario_dos_atos).
            "rotulo_da_pessoa": vocabulario_dos_atos.rotulo_da_pessoa(conteudo),
            "quem_consulta": vocabulario_dos_atos.quem_consulta(conteudo),
            "grupos": grupos,
            "frase_das_listas": FRASE_DAS_LISTAS if tem_lista_reservada(grupos) else "",
            "explicacao": frase_da_natureza(
                cabecalho["natureza"], pelo_corte=cabecalho.get("pelo_corte", False)
            ),
            "sucessao": frase_da_sucessao(cabecalho.get("sucede")),
            "sem_recurso": (cabecalho.get("prazo") or {}).get("admite") is False,
            "evento_do_prazo": (cabecalho.get("prazo") or {}).get("evento", ""),
            "prazo": prazo,
            "foi_sucedida": foi_sucedida,
            "vigente": vigente if foi_sucedida else None,
            "anteriores": list(reversed(anteriores)),
            "edital_id": publicacao.edital_id,
        },
    )


@require_http_methods(["GET"])
def publicacao_das_inscricoes_em_pdf(request, publicacao_id):
    """Os bytes gravados, e nada recomposto (148, FR-5424), no molde do PDF do resultado."""
    from processo_seletivo.divulgacao.application.inscricoes import documento_publico

    documento = documento_publico(publicacao_id)
    if documento is None:
        raise Http404
    dados, resumo = documento
    resposta = HttpResponse(dados, content_type="application/pdf")
    resposta["ETag"] = f'"{resumo}"'
    resposta["Content-Disposition"] = 'attachment; filename="Inscricoes.pdf"'
    return resposta


@require_http_methods(["GET"])
def resultado_em_pdf(request, publicacao_id):
    """Os bytes gravados, e nada recomposto (FR-062).

    `ETag` igual ao `documento_hash`, no molde de `PublishedDocumentView`: o documento é imutável,
    e o resumo dele é a identidade natural da representação.
    """
    documento = documento_do_resultado(publicacao_id)
    if documento is None:
        raise Http404
    resposta = HttpResponse(bytes(documento.bytes), content_type=documento.content_type)
    resposta["ETag"] = f'"{documento.documento_hash}"'
    # `attachment`, como o comprovante: quem vem buscar o documento oficial vem buscar um arquivo
    # para guardar, e abri-lo no visualizador o devolveria à mesma tela de onde saiu.
    resposta["Content-Disposition"] = 'attachment; filename="Resultado.pdf"'
    return resposta


@require_http_methods(["GET"])
def convocados(request, publicacao_id):
    """A página pública de uma publicação de convocados, sem autenticação (149, FR-5718).

    **Abrir não recompõe nada** (FR-5719): o que o ato afirma sai dos bytes gravados. Fora deles, só
    o que aconteceu depois e não o altera — a correção de alguém numa publicação posterior
    (FR-5720), dita como tal.
    """
    from processo_seletivo.convocacao.application.publicacoes import publicacao_publica

    leitura = publicacao_publica(publicacao_id)
    if leitura is None:
        raise Http404
    return render(
        request,
        "portal/convocados.html",
        {**leitura, "edital_id": leitura["ato"].edital_id},
    )


@require_http_methods(["GET"])
def agenda_da_etapa(request, agenda_id):
    """A agenda publicada de uma Etapa, sem autenticação (167, FR-7225 a FR-7227, T-016).

    **Lê só o que foi publicado**: os horários vigentes do append-only, e nunca o rascunho da
    montagem. A busca é `GET ?busca=`, no servidor — funciona no celular sem script e cabe na CSP.
    Agenda inexistente ou ainda não publicada responde igual: 404.
    """
    from processo_seletivo.agendamento.application.leitura import agenda_publica

    leitura_ = agenda_publica(agenda_id, request.GET.get("busca", ""))
    if leitura_ is None:
        raise Http404
    # **O mesmo nome do link** (185): na Etapa com publicação própria a agenda é a convocação para a
    # verificação, e a página da seleção já a chama assim.
    leitura_["titulo"] = (
        "Convocação para verificação"
        if _etapa_publica_resultado_proprio(leitura_["ato"])
        else "Agenda"
    )
    return render(request, "portal/agenda_da_etapa.html", leitura_)


def _etapa_publica_resultado_proprio(ato):
    from processo_seletivo.editais.domain.etapas import declara_publicacao_propria
    from processo_seletivo.publicacoes.application.selectors import effective_version

    versao = effective_version(edital_id=ato.edital_id, at=timezone.now())
    etapa_id = str(ato.agenda.etapa_id)
    return any(
        declara_publicacao_propria(etapa)
        for etapa in ((versao.content.get("stages") or []) if versao else [])
        if str(etapa.get("id")) == etapa_id
    )


@require_http_methods(["GET"])
def documento_da_agenda(request, agenda_id, ato_id):
    """Os bytes gravados no ato da agenda, e nada recomposto (167, FR-7224, SC-2399, `D-012`).

    Ato de outra agenda, ou ato sem documento, responde igual a inexistente: 404.
    """
    from processo_seletivo.agendamento.models import DocumentoDoAtoDaAgenda

    documento = (
        DocumentoDoAtoDaAgenda.objects.filter(ato_id=ato_id, ato__agenda_id=agenda_id)
        .select_related("ato")
        .first()
    )
    if documento is None:
        raise Http404
    resposta = HttpResponse(bytes(documento.bytes), content_type=documento.content_type)
    resposta["ETag"] = f'"{documento.documento_hash}"'
    resposta["Content-Disposition"] = (
        f'attachment; filename="Agenda-{documento.ato.praticado_em:%Y-%m-%d}.pdf"'
    )
    return resposta


@require_http_methods(["GET"])
def convocados_em_pdf(request, publicacao_id):
    """Os bytes gravados na publicação, e nada recomposto (149, FR-5710, FR-5718)."""
    from processo_seletivo.convocacao.models import DocumentoDaPublicacaoDeConvocados

    documento = (
        DocumentoDaPublicacaoDeConvocados.objects.filter(publicacao_id=publicacao_id)
        .select_related("publicacao")
        .first()
    )
    if documento is None:
        raise Http404
    resposta = HttpResponse(bytes(documento.bytes), content_type=documento.content_type)
    resposta["ETag"] = f'"{documento.documento_hash}"'
    # `attachment`, como o resultado: quem vem buscar o documento oficial vem buscar um arquivo.
    resposta["Content-Disposition"] = (
        f'attachment; filename="Convocados-{documento.publicacao.numero}.pdf"'
    )
    return resposta


@require_http_methods(["GET"])
def relacao_de_habilitados(request, relacao_id):
    """A relação publicada, no canal público e sem autenticação (021, FR-005, FR-011).

    **É o passo que a prática atual não tem**: qualquer pessoa vê o universo comprometido **antes**
    de a semente existir. Depois do sorteio ela continua no ar, e é dela que o verificador de
    terceiro recalcula o resumo em vez de aceitá-lo (R-015).

    Três dados por participante — número público, nome e protocolo —, que são os mesmos que a
    divulgação de resultado da `017` já publica. CPF e identificador interno não aparecem, e não
    aparecem porque não estão na projeção: a página não os filtra, ela não os tem (FR-005).
    """
    from processo_seletivo.sorteios.application.selectors import relacao_publica

    relacao = relacao_publica(relacao_id)
    if relacao is None:
        raise Http404
    return render(
        request,
        "portal/relacao_de_habilitados.html",
        {
            "relacao": relacao,
            # O nome da lista, lido da versão que a relação cita — e não do conteúdo vigente, que
            # uma Retificação posterior poderia ter mudado (FR-045).
            "lista": leitura.nome_da_lista_citada(relacao),
            # O nome na mesma grafia em que o resumo o cobre: quem recalcula parte daqui (R-015).
            "participantes": [
                {
                    "numero": participante.numero_publico,
                    "nome": nome_na_publicacao(participante.nome),
                    "protocolo": participante.protocolo or "",
                }
                for participante in relacao.participantes.select_related("inscricao").order_by(
                    "numero_publico"
                )
            ],
            # Sucedida é o que o cidadão precisa saber antes de citar a relação: ela continua
            # íntegra e legível, e já não é o universo comprometido do certame.
            "sucessora": relacao.sucessoras.first(),
        },
    )


def _sorteio_publicado(sorteio_id):
    from processo_seletivo.sorteios.models import Sorteio

    return (
        Sorteio.objects.filter(pk=sorteio_id)
        .select_related(
            "relacao",
            "relacao__versao",
            "relacao__edital",
            "ocorrencia",
            "ato",
            "sorteio_anterior",
        )
        .prefetch_related("sucessores")
        .first()
    )


@require_http_methods(["GET"])
def verificar_sorteio(request, sorteio_id):
    """ "Verificar este sorteio", no canal público e sem autenticação (021, FR-048..FR-051).

    **Recalcula das entradas, e relata em linguagem de gente.** A página não confere o banco contra
    si mesmo: ela refaz a ordem a partir da relação congelada, da semente derivada do material
    observado e do método que a relação citou — e diz, degrau por degrau, o que conferiu.

    Funciona sem depender de gravação de vídeo nem de canal externo (FR-051): tudo o que ela usa
    está publicado.
    """
    from processo_seletivo.sorteios.application.verificacao import verificar

    sorteio = _sorteio_publicado(sorteio_id)
    if sorteio is None:
        raise Http404
    return render(
        request,
        "portal/verificacao_de_sorteio.html",
        {
            "sorteio": sorteio,
            "relacao": sorteio.relacao,
            "veredito": verificar(sorteio),
            "sucessor": sorteio.sucessores.first(),
        },
    )


@require_http_methods(["GET"])
def manifesto_do_sorteio(request, sorteio_id):
    """O manifesto em JSON, legível por máquina (FR-047).

    **Regenerado, e não guardado.** O que o ato grava é o `manifestHash`; os bytes nascem aqui, das
    mesmas entradas congeladas. Dois downloads produzem bytes idênticos porque nada de vigente é
    lido — é a regra 4 do contrato, e é o que o `ETag` afirma.
    """
    from processo_seletivo.shared.canonical import canonical_bytes
    from processo_seletivo.sorteios.application.verificacao import manifesto_publicado

    sorteio = _sorteio_publicado(sorteio_id)
    if sorteio is None:
        raise Http404
    corpo = canonical_bytes(manifesto_publicado(sorteio))
    resposta = HttpResponse(corpo, content_type="application/json")
    resposta["ETag"] = f'"{sorteio.manifesto_hash}"'
    resposta["Cache-Control"] = "public, max-age=31536000, immutable"
    resposta["Content-Disposition"] = f'attachment; filename="manifesto-{sorteio.id}.json"'
    return resposta


# ---------------------------------------------------------------------------
# O Requerimento de Matrícula (029, `US1`). Uma tela só, com três estados: indisponível, em
# preenchimento e enviado. A política de disponibilidade é do domínio, e esta view a consulta —
# nunca a reescreve (Princípio IV).
# ---------------------------------------------------------------------------


def _valor_do_campo(requerimento, campo):
    """O valor pronto para o controle — a data em dia/mês/ano, como em "Seus dados" (246)."""
    valor = getattr(requerimento, campo.nome, "") if requerimento else ""
    if valor is None:
        return ""
    if campo.tipo == formulario_do_requerimento.DATA and valor:
        # O que não é data volta como foi digitado, para a pessoa corrigir (EC-4).
        lida = _data_lida(valor)
        return formatar_data(lida) if lida else valor
    if campo.tipo == formulario_do_requerimento.CPF:
        return formatar_cpf(valor)
    if campo.nome == "cep":
        # Com o traço, como se escreve; o comando guarda só os números (FR-387).
        return rotulos_do_requerimento.legivel("cep", valor)
    return valor


def _data_lida(valor):
    """A data do modelo ou a que a pessoa digitou; `None` quando não é data."""
    if not valor or isinstance(valor, datetime.date):
        return valor or None
    try:
        return declarado_no_requerimento.ler_data(valor)
    except ValueError:
        return None


def _linha_do_campo(requerimento, campo, erros, **extras):
    """Um campo com o que a tela precisa: valor, recusa, cursor e quem o descreve (246)."""
    erro = erros.get(campo.nome, "")
    # O campo vazio leva a palavra ao lado do rótulo; a frase, só o que precisa de explicação.
    em_branco = erro == FALTA
    descrito_por = [
        f"{prefixo}{campo.nome}"
        for prefixo, tem in (("erro-", erro), ("ajuda-", campo.ajuda))
        if tem
    ]
    if campo.nome == "cep":
        descrito_por.append("aviso-do-cep")
    elif campo.nome == "numero":
        descrito_por.append("ajuda-numero")
    linha = {
        "campo": campo,
        "valor": _valor_do_campo(requerimento, campo),
        "falta": em_branco,
        "erro": "" if em_branco else erro,
        "foco": bool(erro) and next(iter(erros)) == campo.nome,
        "descrito_por": " ".join(descrito_por),
        **extras,
    }
    if campo.tipo == formulario_do_requerimento.DATA:
        hoje = timezone.localdate()
        linha["limites"] = (
            limites_da_data_de_nascimento(hoje)
            if campo.nome == "data_de_nascimento"
            else (datetime.date(declarado_no_requerimento.ANO_MINIMO, 1, 1), hoje)
        )
    return linha


def _tentativa(request, versao, recusa):
    """O que a recusa do envio precisa lembrar para a página dizer onde corrigir (246, D-004)."""
    exibida = request.POST.get("versao_exibida", "")
    return {
        "versao": exibida,
        "aceite": bool(request.POST.get("aceite")) and exibida == str(versao.id),
        "incompleto": recusa.code in ("field_required", requerimento_nomes.DECLARACAO_NAO_ACEITA),
        "campo": recusa.campo,
        "frase": recusa.detail if recusa.campo else "",
    }


# O campo que ficou em branco se diz ao lado do rótulo, com uma palavra, e não numa frase embaixo de
# cada um (246, UX-4171): seis frases iguais eram uma parede vermelha, e nenhuma dizia nada que o
# rótulo já não dissesse.
FALTA = "Falta"


def _erros_do_requerimento(tentativa, exibido, menor, *, parte=None):
    """`{campo: frase}` na ordem da página, para o que ficou por completar (246, FR-14806).

    **As faltas são recalculadas, e não guardadas**: quem sabe o que falta é a regra do envio, sobre
    o que está gravado — ou, quando nada foi gravado, sobre o que a pessoa digitou. Com `parte`, só
    as dela: ninguém é cobrado do que ainda nem viu.
    """
    if not tentativa or exibido is None:
        return {}
    if not tentativa["incompleto"]:
        return {tentativa["campo"]: tentativa["frase"]} if tentativa["campo"] else {}
    visto = copy.copy(exibido)
    visto.cep = endereco_de_referencia.normalizar(visto.cep)
    faltam = preencher_requerimento.campos_faltando(visto, menor=menor)
    if parte is not None:
        desta = partes_do_requerimento.nomes_dos_campos(partes_do_requerimento.POR_CHAVE[parte])
        faltam = [falta for falta in faltam if falta[0] in desta]
    erros = {campo: FALTA for campo, _ in faltam}
    if not tentativa["aceite"] and parte in (None, partes_do_requerimento.CONFERIR):
        erros["aceite"] = "Marque a caixa para aceitar a declaração."
    ordem = formulario_do_requerimento.ORDEM_NA_TELA
    return dict(sorted(erros.items(), key=lambda par: ordem.index(par[0])))


def _com_o_digitado(vigente, digitado):
    """O vigente com o que a pessoa acabou de digitar por cima, para a tela de uma recusa.

    **Recusa não apaga o que se digitou** (189, FR-9118). Quando nada foi gravado — a atualização
    recusada, a revisão obsoleta —, reler o banco mostraria o que estava antes, e a correção que a
    pessoa escreveu sumiria sem aviso. Um objeto de leitura basta: a tela só lê atributos.
    """
    if not digitado:
        return vigente
    from types import SimpleNamespace

    campos = {
        nome: getattr(vigente, nome, "") if vigente is not None else ""
        for nome in (*formulario_do_requerimento.POR_NOME, "emancipado")
    }
    campos.update(digitado)
    campos["emancipado"] = campos["emancipado"] in (True, "1")
    return SimpleNamespace(**campos)


def _responsavel_para_a_tela(registro, conteudo, exibido):
    """O bloco do responsável legal: se aparece, com que valores e o que anuncia (242, FR-14451,
    FR-14480).

    A idade é a do comando (`menoridade.idade_considerada`): entre a data exibida e a do cadastro,
    vale a que indica menoridade. A tela só antecipa; quem decide é o envio.
    """
    from processo_seletivo.convocacao.domain import assinatura
    from processo_seletivo.convocacao.domain.forma_de_atender import forma_declarada
    from processo_seletivo.editais.domain.documentos import exige_a_assinatura
    from processo_seletivo.publicacoes.domain import vocabulario_da_regra
    from processo_seletivo.requerimentos.domain import menoridade

    hoje = timezone.localdate()
    cadastro = preencher_requerimento.nascimento_do_cadastro(registro)
    exibida = _data_lida(getattr(exibido, "data_de_nascimento", None))
    idade = menoridade.idade_considerada(hoje, exibida, cadastro)
    menor, pode = menoridade.e_menor(idade), menoridade.pode_ser_emancipado(idade)
    emancipado = pode and getattr(exibido, "emancipado", False) in (True, "1")
    como = {
        vocabulario_da_regra.ATENDE_PESSOALMENTE: (
            "ele ou ela assina o documento no local, ou você o leva já assinado."
        ),
        vocabulario_da_regra.ATENDE_POR_OUTRO_CANAL: (
            "você baixa o documento, ele ou ela assina, e você o entrega pelo canal indicado na "
            "convocação."
        ),
    }.get(
        forma_declarada(conteudo, registro.profile_id),
        "você baixa o documento, ele ou ela assina, e você envia o PDF pela página da convocação, "
        "no prazo dela.",
    )
    return {
        "hoje": hoje.isoformat(),
        "cadastro": cadastro.isoformat() if cadastro else "",
        "menor": menor,
        "pode_emancipar": pode,
        "emancipado": emancipado,
        # Escondido, o campo não viaja: o script tira e põe o mesmo atributo.
        "fechado": not menor or emancipado,
        "exige": exige_a_assinatura(conteudo),
        "como": como,
        "provas": assinatura.PROVAS,
    }


def _assinatura_que_falta(registro, chamada, desfecho):
    """O item da assinatura ainda não atendido, com a convocação em aberto; senão `None` (242)."""
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao
    from processo_seletivo.convocacao.domain import documentos as dominio_dos_documentos
    from processo_seletivo.editais.domain.documentos import exige_a_assinatura

    if chamada is None or desfecho is not None:
        return None
    raiz = documentos_da_convocacao.raiz_da_chamada(chamada)
    if not exige_a_assinatura(raiz.versao.content):
        return None
    lido = documentos_da_convocacao.leitura_da_chamada(raiz).assinatura
    if lido is None or lido.requerimento is None:
        return None
    return None if lido.vigente or lido.estado in dominio_dos_documentos.ATENDIDOS else lido


@require_http_methods(["GET"])
@resposta_privada
def requerimento_para_assinar(request, inscricao_id):
    """O PDF com o campo de assinatura do responsável legal (242, FR-14453, FR-14454).

    **Só existe para quem deve a assinatura**: menor, com o Requerimento enviado e convocado por
    Edital que a exige. Nos demais casos a rota é inexistente, e não um documento sem função.

    Gerado a cada pedido, e nunca guardado: os mesmos bytes, sempre (FR-12323 da `221`).
    """
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao
    from processo_seletivo.requerimentos.application.documento_da_pessoa import para_assinar

    registro, _, versao = _inscricao_do_titular(request, inscricao_id)
    chamada, _ = _convocacao_do_requerimento(registro)
    lido = (
        documentos_da_convocacao.leitura_da_chamada(chamada).assinatura
        if chamada is not None
        else None
    )
    if lido is None or not lido.a_assinar:
        raise Http404
    perfil = _perfil_legivel(_perfil_do_conteudo(versao.content, registro.profile_id))
    resposta = HttpResponse(
        para_assinar(lido.requerimento, registro, registro.edital, perfil["nome"]),
        content_type="application/pdf",
    )
    resposta["Content-Disposition"] = (
        f'attachment; filename="requerimento-de-matricula-{registro.protocolo}.pdf"'
    )
    return resposta


def _o_que_o_sistema_ja_sabe(registro, identidade, conteudo):
    """O que **não** se pergunta de novo, e de onde cada coisa veio (`FR-378`, `FR-380`, `UX-053`).

    **Informação com caminho, e nunca campo desabilitado.** Um `<input disabled>` com o nome da
    pessoa diz *"isto é um campo, e você não pode usá-lo"* sem dizer por quê nem onde se corrige —
    e a auditoria de UX deste repositório já nomeou esse defeito. Aqui cada linha diz a origem e,
    quando há, para onde ir mudar.

    **Perfil, modalidade, protocolo e Edital são derivados** (`FR-380`): eles saem da Inscrição e do
    conteúdo publicado, e perguntá-los seria pedir à pessoa que repetisse o que ela já escolheu.
    """
    # **O e-mail vem da identidade, e não de uma consulta a credenciais.** `_inscricao_do_titular`
    # devolve o valor de identidade que a sessão já carrega — e é dele que `Sua conta` é a tela de
    # correção. Ler credenciais aqui seria uma segunda consulta para a mesma resposta.
    perfil = _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id))
    return [
        *(
            {
                "rotulo": rotulo,
                "valor": valor,
                "origem": "dos seus dados",
                "caminho": reverse("portal:meus-dados"),
                "onde": "Seus dados",
            }
            for rotulo, valor in registro.os_dois_nomes
        ),
        {
            "rotulo": "CPF",
            "valor": registro.cpf,
            "origem": "dos seus dados",
            "caminho": reverse("portal:meus-dados"),
            "onde": "Seus dados",
        },
        {
            "rotulo": "E-mail",
            "valor": getattr(identidade, "email", ""),
            "origem": "da sua conta",
            "caminho": reverse("portal:conta"),
            "onde": "Sua conta",
        },
        {
            "rotulo": "Edital",
            "valor": conteudo.get("title", ""),
            "origem": "do Edital em que você se inscreveu",
        },
        {"rotulo": "Vaga", "valor": perfil["nome"], "origem": "da sua inscrição"},
        {
            "rotulo": "Concorrência",
            "valor": _modalidade_da_inscricao(conteudo, registro),
            "origem": "da sua inscrição",
        },
    ] + (
        # **Sem protocolo, sem a linha** (PV-05 da auditoria de 15/10). O Requerimento se preenche
        # antes do envio da inscrição, quando o protocolo ainda é `""`, e a linha aparecia com o
        # rótulo e a origem e nada no lugar do valor — lida como dado perdido, e não como dado que
        # ainda não existe.
        [{"rotulo": "Protocolo", "valor": registro.protocolo, "origem": "da sua inscrição"}]
        if registro.protocolo
        else []
    )


def _notas_do_endereco(requerimento, conteudo):
    """De onde veio o município, e para que mais ele serve neste Edital (205, FR-10920)."""
    notas = []
    if pergunta_do_municipio.onde_se_pergunta(conteudo) == pergunta_do_municipio.NO_REQUERIMENTO:
        # Antes dos campos, como em "Sua inscrição": a finalidade se lê antes de responder.
        notas.append(formulario_do_requerimento.FINALIDADE_DO_MUNICIPIO)
    if requerimento is not None and preencher_requerimento.municipio_veio_da_inscricao(
        requerimento
    ):
        notas.append(formulario_do_requerimento.MUNICIPIO_DA_INSCRICAO)
    return notas


def _endereco_na_tela(vigente, digitado):
    """O requerimento a exibir, se município e UF nascem fechados, e o que nele veio do CEP.

    **O que veio do CEP é marcado campo a campo**, porque o script precisa tirá-lo da tela quando a
    pessoa troca o CEP. Rua e bairro só levam a marca se forem iguais ao que a referência diz: o que
    a pessoa escreveu é dela, e fica.

    **Na tela de uma recusa, quem decide é o CEP digitado, e não o gravado.** A UF fechada não viaja
    no `POST`; repeti-la do banco mostrava, trancada, a UF do CEP anterior.
    """
    exibido = _com_o_digitado(vigente, digitado)
    if exibido is None:
        return None, False, frozenset()
    referencia = endereco_de_referencia.referencia_de_cep(exibido.cep)
    if digitado:
        fechado = bool(referencia and referencia.municipio and referencia.uf)
        if fechado:
            exibido.municipio, exibido.uf = referencia.municipio, referencia.uf
    else:
        fechado = vigente.endereco_conferido_por_referencia
    do_cep = {"municipio", "uf"} if fechado else set()
    if referencia is not None:
        do_cep |= {
            nome
            for nome in ("logradouro", "bairro")
            if getattr(referencia, nome) and getattr(exibido, nome) == getattr(referencia, nome)
        }
    return exibido, fechado, frozenset(do_cep)


def _campos_para_a_tela(exibido, responsavel, erros, *, fechado, do_cep):
    """Todos os campos, por nome: o modelo de cada parte escolhe os seus e a linha de cada um."""
    campos = {
        campo.nome: _linha_do_campo(
            exibido,
            campo,
            erros,
            # Somente leitura **só** enquanto a referência responde. Sem esta condição o município
            # ficaria trancado para quem digitou um CEP que a base não conhece — que é o caso em que
            # ele mais precisa estar aberto (`FR-390`).
            fechado=campo.fecha_com_o_cep and fechado,
            do_cep=campo.nome in do_cep,
            mostrar_se=campo.mostrar_se,
        )
        for campo in formulario_do_requerimento.CAMPOS
    }
    for campo in formulario_do_requerimento.CAMPOS_DO_RESPONSAVEL:
        campos[campo.nome] = _linha_do_campo(
            exibido, campo, erros, fechado=responsavel["fechado"], do_responsavel=True
        )
    return campos


# Os seis que nascem recolhidos (246, FR-14808): facultativos, e quase ninguém os tem à mão.
DE_DOCUMENTO = (
    "rg",
    "rg_orgao_emissor",
    "rg_expedido_em",
    "titulo_eleitoral",
    "zona_eleitoral",
    "secao_eleitoral",
)


def _sabidos_por_parte(registro, identidade, conteudo):
    """O que não se pergunta, no lugar em que se confere: nome e CPF, e-mail, e a inscrição.

    Até a `246` vinham todos no alto, e o primeiro campo só aparecia na segunda tela do celular. A
    origem e o caminho de correção continuam (`FR-378`, `FR-380`).
    """
    itens = _o_que_o_sistema_ja_sabe(registro, identidade, conteudo)
    de_quem, da_conta = reverse("portal:meus-dados"), reverse("portal:conta")
    return {
        partes_do_requerimento.PESSOAIS: [i for i in itens if i.get("caminho") == de_quem],
        partes_do_requerimento.CONTATO: [
            i for i in itens if i.get("caminho") == da_conta and i["valor"]
        ],
        "inscricao": [i for i in itens if not i.get("caminho") and i["valor"]],
    }


def _sem_recarregar(request):
    """O script da página pediu a resposta em dados, para não perder o que está na tela se ela
    não vier (246, D-003)."""
    return request.headers.get("X-Sem-Recarregar") == "1"


def _em_dados(resposta):
    """O redirecionamento vira o endereço a abrir; o resto passa como está."""
    if resposta.status_code == 302:
        return marcar_como_privada(JsonResponse({"ir": resposta["Location"]}))
    return resposta


def _recusa_em_dados(registro, recusa):
    vigente = exigencia_do_requerimento.vigente_de(registro)
    return marcar_como_privada(
        JsonResponse(
            {
                "frase": recusa.detail,
                "campo": recusa.campo
                or ("aceite" if recusa.code == requerimento_nomes.DECLARACAO_NAO_ACEITA else ""),
                # A revisão de agora só vai com o conflito: é com ela que a pessoa decide valer o
                # que está na tela, e ninguém a manda sem ter decidido.
                "conflito": recusa.code == "revision_conflict",
                "revisao": vigente.revision if vigente is not None else "",
            },
            status=recusa.status,
        )
    )


@require_http_methods(["GET", "POST"])
@resposta_privada
def requerimento(request, inscricao_id):
    """Preencher, guardar, enviar, conferir e atualizar o Requerimento de Matrícula (029, 189).

    **`@resposta_privada` não é enfeite.** Esta tela carrega filiação, documento de identidade,
    cor/raça, necessidade de atendimento e endereço — o conjunto mais sensível que o portal exibe.
    Sem o cabeçalho, o navegador pode guardá-la em disco e o próximo a usar aquela máquina a
    encontra no histórico.

    **A recusa a quem não é titular vem do seletor**, indistinguível de recurso inexistente
    (`FR-399`): `_inscricao_do_titular` levanta a mesma coisa para inscrição de outra pessoa e para
    inscrição que não existe.

    **Nada aqui decide disponibilidade.** A view pergunta à política do domínio e renderiza o que
    ela responder; um `POST` que chegue sem passar por esta tela encontra a mesma recusa dentro do
    comando.

    **E nada aqui é ilha** (189). Para onde a pessoa volta sai de `requerimento_na_jornada`, e o
    que acontece depois de cada ato é decidido ato a ato, em `_gravar_ou_enviar`.
    """
    # **Sem sessão, o acesso, com a volta para cá** (246, FR-14811). Dava 404 à própria titular, no
    # meio do preenchimento. Quem veio pelo script recebe a notícia em dados, e não perde a página.
    if (ao_acesso := _ao_acesso_sem_sessao(request)) is not None:
        if _sem_recarregar(request):
            return JsonResponse({"sessao": False, "acesso": ao_acesso["Location"]}, status=401)
        return ao_acesso
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    conteudo = versao.content
    apurado = preencher_requerimento.apurar(registro, conteudo)
    if not apurado.exigido:
        # **404, e não uma tela dizendo "não se aplica"**: onde o Edital não declara, o recurso não
        # existe — inclusive por rota digitada à mão (`FR-371`).
        raise Http404
    correlacao = getattr(request, "correlation_id", "")
    # **Conferir e atualizar é um `GET`, e não um `POST`.** Ele não pratica ato: abre o enviado
    # para conferência, com os campos editáveis. O sucessor nasce no envio da atualização, já
    # enviado (189, FR-9117) — abrir, alterar e sair não gravam nada (FR-9116).
    atualizando = bool(request.GET.get("atualizando") or request.POST.get("atualizando"))
    if request.method == "POST" and atualizando:
        resposta = _enviar_atualizacao(request, registro, identidade, versao, correlacao)
        return _em_dados(resposta) if _sem_recarregar(request) else resposta
    if request.method == "POST" and apurado.estado_de_leitura in (
        requerimento_nomes.DISPONIVEL,
        requerimento_nomes.EM_PREENCHIMENTO,
    ):
        # **Também com a escrita fechada**: o comando recusa e a pessoa lê por quê (189,
        # FR-9129). Antes, o `POST` fora da janela caía em silêncio na tela de leitura.
        resposta = _gravar_ou_enviar(request, registro, identidade, versao, correlacao)
        return _em_dados(resposta) if _sem_recarregar(request) else resposta
    if request.method == "POST" and request.POST.get("enviar") and apurado.enviado:
        # O segundo clique, ou a tentativa de novo depois de a resposta se perder (246, FR-14812):
        # já foi recebido, e a pessoa vai para onde iria.
        return _depois_de_enviar(request, registro, em_dados=_sem_recarregar(request))
    if request.method == "POST":
        # Nada do que veio será gravado, e a pessoa precisa saber: é quem tinha outra janela aberta
        # e já enviou por ela (246, FR-14810).
        frase = (
            "O requerimento já foi enviado em outra janela, e o que está nesta tela não foi salvo."
            if apurado.enviado
            else "O requerimento não está aberto agora, e o que está nesta tela não foi salvo."
        )
        if _sem_recarregar(request):
            return JsonResponse({"frase": frase, "campo": "", "ver": True}, status=409)
        _recusar(request, frase)
    vigente = exigencia_do_requerimento.vigente_de(registro)
    if atualizando and vigente is not None and vigente.status == requerimento_nomes.ENVIADO:
        # A conferência: os mesmos campos, preenchidos com o que foi enviado, sem criar linha.
        try:
            preencher_requerimento.autorizacao_para_atualizar(registro, conteudo)
        except DomainError as recusa:
            return _tela_do_requerimento(
                request, registro, identidade, versao, apurado, vigente, recusa=recusa
            )
        return _tela_do_requerimento(
            request, registro, identidade, versao, apurado, vigente, atualizando=True
        )
    if (
        apurado.disponivel
        and vigente is None
        and not apurado.fechado_pelo_processo
        and not apurado.prazo_decorrido
        and not apurado.inscricao_encerrada
    ):
        # Abrir no `GET` é o que faz a cópia-para-a-frente acontecer antes de a pessoa ver a tela:
        # ela encontra o que já sabemos preenchido, em vez de vinte campos vazios (`FR-377`).
        #
        # **Com a escrita fechada, o `GET` não abre** (FR-3754 da `118`; 189, FR-9128): o comando
        # recusaria, e a página diz por quê — o Processo, o prazo ou o fim das inscrições. A regra
        # de disponibilidade não muda (FR-374 da `029`): só a resposta da leitura, e nenhum
        # rascunho nasce.
        vigente = preencher_requerimento.abrir_rascunho(
            inscricao=registro, correlation_id=correlacao
        )
        apurado = preencher_requerimento.apurar(registro, conteudo)
    return _tela_do_requerimento(request, registro, identidade, versao, apurado, vigente)


def _enviar_atualizacao(request, registro, identidade, versao, correlacao):
    """*Enviar atualização*: o ato único da 189 (FR-9117), e a recusa com o que foi digitado.

    **A recusa volta à conferência com o que a pessoa digitou** (FR-9118), e não com o que está
    gravado: nada foi gravado, e reler o banco apagaria a correção que ela acabou de escrever.

    **Depois do envio, a pessoa volta à convocação** (246, FR-14814), que é quem diz o próximo
    passo. O que vale agora e o acesso ao anterior continuam a um clique dali.
    """
    digitado = _declarado(request)
    try:
        with tentativas.observar(atos.ENVIAR_REQUERIMENTO, inscricao=registro):
            preencher_requerimento.enviar_atualizacao(
                identidade=identidade,
                inscricao=registro,
                dados=digitado,
                anterior_exibido_id=request.POST.get("anterior_exibido", ""),
                versao_exibida_id=request.POST.get("versao_exibida", ""),
                declaracao_exibida=request.POST.get("declaracao_exibida", ""),
                aceite=bool(request.POST.get("aceite")),
                correlation_id=correlacao,
            )
    except DomainError as recusa:
        chamada, _ = _convocacao_do_requerimento(registro)
        if recusa.code == "revision_conflict" and preencher_requerimento.atualizacao_ja_recebida(
            exigencia_do_requerimento.vigente_de(registro),
            digitado,
            anterior_id=request.POST.get("anterior_exibido", ""),
        ):
            # A mesma atualização, mandada de novo porque a resposta se perdeu (246, FR-14812).
            return redirect(requerimento_na_jornada.destino(registro, chamada).url)
        if _sem_recarregar(request):
            return _recusa_em_dados(registro, recusa)
        return _tela_do_requerimento(
            request,
            registro,
            identidade,
            versao,
            preencher_requerimento.apurar(registro, versao.content),
            exigencia_do_requerimento.vigente_de(registro),
            recusa=recusa,
            atualizando=True,
            digitado=digitado,
            tentativa=_tentativa(request, versao, recusa),
        )
    _confirmar_o_ato(
        request,
        "Atualização do Requerimento de Matrícula enviada. O que você enviou antes continua "
        "registrado.",
    )
    chamada, _ = _convocacao_do_requerimento(registro)
    return redirect(requerimento_na_jornada.destino(registro, chamada).url)


def _cartao_do_requerimento(request, registro, conteudo):
    """O cartão do Requerimento na *Sua inscrição*: o estado em palavras e a ação dele (FR-9108).

    **A mesma política da tela do Requerimento** (FR-9127): `apurar` e `leitura`, e não uma
    releitura do período. O cartão que oferecesse *Preencher* com as inscrições encerradas
    contradiria o comando logo adiante — e era o que a auditoria viu (RM-07).

    **A mensagem do ato que acabou de acontecer mora aqui** (decisão D-003): guardar e enviar
    levam a este cartão, e o cartão é seguido de *Revisar inscrição*.
    """
    if not disponibilidade_do_requerimento.exigido_na_inscricao(conteudo):
        return {"requerimento_enviado": False}
    apurado = preencher_requerimento.apurar(registro, conteudo)
    lido = leitura_do_requerimento.leitura(apurado, inscricao_em_rascunho=True)
    if apurado.enviado:
        estado = "enviado"
    elif not lido.pode_escrever:
        estado = "encerrado"
    elif apurado.estado_de_leitura == requerimento_nomes.EM_PREENCHIMENTO:
        estado = "em_preenchimento"
    else:
        estado = "a_preencher"
    return {
        "requerimento_enviado": apurado.enviado,
        "estado_do_requerimento": estado,
        "titulo_do_requerimento_encerrado": lido.titulo,
        "aviso_do_requerimento": requerimento_na_jornada.aviso_do_cartao(request),
    }


def _telefone_de_partida_na_tela(registro) -> str:
    """O que o campo mostra quando o rascunho não tem telefone (206, FR-11014).

    Primeiro o celular do Requerimento **enviado** desta mesma inscrição — quem preencheu o
    Requerimento antes de seguir já disse o número, e pedir de novo seria perguntar duas vezes —;
    depois, o da inscrição enviada mais recente da pessoa. O celular do Requerimento é texto como a
    pessoa escreveu, e só serve aqui se for um telefone que esta tela aceita.
    """
    requerimento = exigencia_do_requerimento.vigente_de(registro)
    if requerimento is not None and requerimento.status == requerimento_nomes.ENVIADO:
        celular = formatar_telefone(requerimento.telefone_celular or "")
        if telefone_serve_para_enviar(celular):
            return celular[:LIMITE_DO_TELEFONE]
    return telefone_de_partida(registro.identity_subject, exceto=registro)


def _pendencias_da_revisao(conteudo, registro):
    """O que impede o envio, dito antes da tentativa — documentos **e** Requerimento (FR-9109).

    **Cada pergunta do seu dono** (decisão D-008): os documentos vêm de `pendencias_para_enviar`,
    que a submissão também usa; o Requerimento, da `exigencia` da `029`, que tem recusa própria no
    comando. Juntar os dois aqui, e não no comando, deixa a ordem e o código das recusas da
    submissão como estão.
    """
    pendencias = pendencias_para_enviar(conteudo, registro)
    exigido = disponibilidade_do_requerimento.exigido_na_inscricao(conteudo)
    falta = exigido and exigencia_do_requerimento.falta_requerimento(registro)
    if falta:
        pendencias = [*pendencias, "Requerimento de Matrícula"]
    return {
        "pendencias": pendencias,
        # **Fora de `pendencias`** (206, FR-11004): a lista é do que falta *enviar*, e o telefone
        # se informa — juntos, a tela diria "Falta enviar: Telefone". A recusa continua sendo do
        # comando, na ordem dele; aqui ela é antecipada, como o documento que falta.
        "telefone_pendente": not telefone_serve_para_enviar(registro.telefone),
        "requerimento_pendente": falta,
        "requerimento_enviado_na_revisao": exigido and not falta,
    }


def _requerimento_enviado_na_inscricao(registro, conteudo):
    """O Requerimento enviado *na inscrição*, para a tela da inscrição enviada (FR-9110)."""
    if not disponibilidade_do_requerimento.exigido_na_inscricao(conteudo):
        return None
    vigente = exigencia_do_requerimento.vigente_de(registro)
    if vigente is None or vigente.status != requerimento_nomes.ENVIADO:
        return None
    return vigente


def _convocacao_do_requerimento(registro):
    """A convocação vigente da Inscrição e o desfecho dela, para as frases da página (118).

    **Vigente, e não em aberto**: a política só enxerga a chamada em aberto, e quem teve a chamada
    desfechada lia "Ainda não é a hora" e "quando você for convocado" (FR-3754). A leitura é a do
    seletor da `019`, a mesma da tela da convocação, com os desfechos no `prefetch`.
    """
    from processo_seletivo.convocacao.application.selectors import (
        desfecho_de,
        vigentes_por_inscricao,
    )

    chamada = vigentes_por_inscricao([registro.id]).get(registro.id)
    return chamada, (desfecho_de(chamada) if chamada is not None else None)


def _prazo_do_requerimento(apurado, lido):
    """O prazo, no formato único, na página do Requerimento a preencher (FR-3753 da `118`).

    Só com o Requerimento *na convocação* e o preenchimento admitido; com a comunicação ainda não
    enviada, a frase do prazo que não começou, e nenhuma data como prazo (FR-3749).
    """
    from processo_seletivo.convocacao.application.selectors import estado_de
    from processo_seletivo.convocacao.domain import nomes as convocacao_nomes

    if not lido.pode_escrever or apurado.momento != requerimento_nomes.NA_CONVOCACAO:
        return None
    chamada = apurado.chamada
    if chamada is None:
        return None
    if estado_de(chamada, agora=timezone.now()) == convocacao_nomes.CONVOCADO_PRAZO_NAO_INICIADO:
        from processo_seletivo.convocacao.application.selectors import canal_de

        return {"frase": canal_de(chamada).prazo_nao_iniciado}
    if chamada.vencimento is None:
        return {"frase": obrigacoes.SEM_PRAZO_REGISTRADO}
    return {"frase": "Prazo desta convocação:", "ate": obrigacoes.ate(chamada.vencimento)}


def _aviso_do_envio(registro):
    """O aviso do envio do Requerimento: com documento, que veja se falta algum (FR-3755).

    Aparece na página da convocação, para onde o envio leva desde a `246`.

    Uma consulta, e só quando o envio acontece. Sem documento, o aviso de sempre.
    """
    from processo_seletivo.convocacao.application import documentos as documentos_da_convocacao
    from processo_seletivo.convocacao.application.selectors import vigentes_por_inscricao

    chamada = vigentes_por_inscricao([registro.id]).get(registro.id)
    # Pela leitura, e não pela lista gravada: o requerimento assinado está na lista de todos, e só
    # o menor o deve (242, FR-14460).
    pede_documento = (
        chamada is not None and documentos_da_convocacao.leitura_da_chamada(chamada).pedidos
    )
    if pede_documento:
        # Serve às duas formas: o documento que se envia e o que se leva (217).
        return "Requerimento de Matrícula enviado. Veja abaixo se ainda falta algum documento."
    return "Requerimento de Matrícula enviado."


def _declarado(request):
    """Só os campos que o formulário oferece — e nada além (`FR-388`).

    A lista fechada é a do descritor, e não as chaves do `POST`: é o que impede um `POST` montado à
    mão de plantar coluna que a tela não expõe.
    """
    nomes = [
        campo.nome
        for campo in (
            *formulario_do_requerimento.CAMPOS,
            *formulario_do_requerimento.CAMPOS_DO_RESPONSAVEL,
        )
    ]
    # `get` devolve o último valor: a caixa marcada vence o `0` escondido que a acompanha (242).
    return {
        nome: request.POST.get(nome, "") for nome in (*nomes, "emancipado") if nome in request.POST
    }


def _revisao_declarada(request):
    """A revisão que a tela exibia, ou `None` quando o formulário não a trouxe.

    **`None` desliga o controle otimista**, e é por isso que ela viaja: a primeira redação passava
    `None` sempre, e duas abas da mesma pessoa se sobrescreviam em silêncio — a que gravasse por
    último vencia, sem que nenhuma das duas soubesse.
    """
    declarada = (request.POST.get("revisao") or "").strip()
    return int(declarada) if declarada.isdigit() else None


def _recusar_o_cep_pela_metade(dados):
    """O CEP que não tem oito números volta para a pessoa, como a data inexistente (246, FR-14806).

    Quem grava guarda uma forma só (`FR-387`), e o que não é CEP vira vazio: ela digitava sete
    números, continuava, e o campo voltava em branco dizendo "Falta".
    """
    digitado = str(dados.get("cep") or "").strip()
    if digitado and not endereco_de_referencia.normalizar(digitado):
        raise DomainError(
            "field_constraint_violated",
            "Confira o CEP: são 8 números.",
            422,
            campo="cep",
        )


def _gravar_ou_enviar(request, registro, identidade, versao, correlacao):
    """*Continuar*, *Voltar*, *Salvar e sair* e *Enviar*, e o que acontece depois de cada um (246).

    - **Todos gravam primeiro**, inclusive incompleto: o que falta não impede de salvar o que há.
    - **Continuar** leva à parte seguinte; faltando algo nesta, fica nela e marca o quê (FR-14806).
    - **Voltar** leva à anterior, sem cobrar nada.
    - **Salvar e sair** volta ao destino (FR-9103): na inscrição, ao cartão; na convocação, a ela.
    - **Enviar** leva ao destino, com a confirmação e o próximo passo (FR-9102, FR-14814).
    - **A recusa que impede gravar** responde ao `POST`, com o que a pessoa digitou: nada dela está
      no banco. **As demais** voltam por redirecionamento (FR-9104, decisão D-005 da `189`).
    """
    dados = _declarado(request)
    parte = request.POST.get("parte", "")
    try:
        # Só quando a pessoa mandou enviar: guardar não é o ato, e não tem prazo (235, FR-13700).
        with (
            tentativas.observar(atos.ENVIAR_REQUERIMENTO, inscricao=registro)
            if request.POST.get("enviar")
            else nullcontext()
        ):
            _recusar_o_cep_pela_metade(dados)
            gravado = preencher_requerimento.gravar(
                inscricao=registro,
                dados=dados,
                expected_revision=_revisao_declarada(request),
                correlation_id=correlacao,
            )
    except DomainError as recusa:
        gravado = exigencia_do_requerimento.vigente_de(registro)
        if recusa.code == requerimento_nomes.JA_ENVIADO and request.POST.get("enviar"):
            return _depois_de_enviar(request, registro)
        if recusa.code != "revision_conflict" or not preencher_requerimento.ja_gravado(
            gravado, dados
        ):
            if _sem_recarregar(request):
                return _recusa_em_dados(registro, recusa)
            return _tela_do_requerimento(
                request,
                registro,
                identidade,
                versao,
                preencher_requerimento.apurar(registro, versao.content),
                gravado,
                recusa=recusa,
                digitado=dados,
                tentativa=_tentativa(request, versao, recusa),
                parte=parte,
            )
    request.session[CHAVE_DO_SALVO] = {
        "inscricao": str(registro.id),
        "quando": timezone.now().isoformat(),
    }
    chamada, _ = _convocacao_do_requerimento(registro)
    alvo = requerimento_na_jornada.destino(registro, chamada)
    menor = menoridade_do_requerimento.e_menor(
        preencher_requerimento.idade_no_dia(gravado, registro)
    )
    if request.POST.get("voltar"):
        return redirect(
            _endereco_da_parte(registro, partes_do_requerimento.anterior(parte, menor=menor))
        )
    if request.POST.get("continuar") and parte in partes_do_requerimento.POR_CHAVE:
        conferindo = bool(request.POST.get("conferindo"))
        faltam = partes_do_requerimento.faltas(
            partes_do_requerimento.POR_CHAVE[parte], gravado, menor=menor
        )
        if faltam:
            _lembrar_da_tentativa(request, registro, {**SEM_NADA_A_CORRIGIR, "incompleto": True})
            return redirect(_endereco_da_parte(registro, parte, conferindo=conferindo))
        # De volta à conferência, a pessoa só para antes dela se a correção abriu outra pergunta:
        # quem corrige a data e fica menor precisa do responsável.
        proxima = (
            partes_do_requerimento.primeira_incompleta(gravado, menor=menor)
            if conferindo
            else partes_do_requerimento.seguinte(parte, menor=menor)
        )
        return redirect(_endereco_da_parte(registro, proxima, conferindo=conferindo))
    if not request.POST.get("enviar"):
        texto = "Requerimento de Matrícula salvo. Ele ainda não foi enviado."
        if alvo.na_inscricao:
            requerimento_na_jornada.avisar_no_cartao(request, texto)
            return redirect(alvo.url_do_cartao)
        _confirmar_o_ato(request, texto)
        return redirect(alvo.url)
    try:
        with tentativas.observar(atos.ENVIAR_REQUERIMENTO, inscricao=registro):
            preencher_requerimento.enviar(
                identidade=identidade,
                inscricao=registro,
                versao_exibida_id=request.POST.get("versao_exibida", ""),
                declaracao_exibida=request.POST.get("declaracao_exibida", ""),
                aceite=bool(request.POST.get("aceite")),
                correlation_id=correlacao,
            )
    except DomainError as recusa:
        if recusa.code == requerimento_nomes.JA_ENVIADO:
            return _depois_de_enviar(request, registro)
        _recusar(request, recusa.detail)
        _lembrar_da_tentativa(request, registro, _tentativa(request, versao, recusa))
        if recusa.campo:
            # A resposta que o envio não aceita, embora esteja preenchida: a emancipação de quem
            # corrigiu a data e agora tem menos de 16 anos. A página abre nela.
            alvo_da_recusa = partes_do_requerimento.do_campo(recusa.campo)
            return redirect(_endereco_da_parte(registro, alvo_da_recusa, conferindo=True))
        # Sem parte no endereço: a página abre na primeira em que falta algo, ou na conferência.
        return redirect(reverse("portal:requerimento", args=[registro.id]))
    return _depois_de_enviar(request, registro)


SEM_NADA_A_CORRIGIR = {"versao": "", "aceite": True, "incompleto": False, "campo": "", "frase": ""}


def _lembrar_da_tentativa(request, registro, tentativa):
    request.session[CHAVE_DA_TENTATIVA] = {"inscricao": str(registro.id), **tentativa}


def _endereco_da_parte(registro, parte, *, conferindo=False):
    consulta = {"parte": parte}
    if conferindo and parte != partes_do_requerimento.CONFERIR:
        consulta["conferindo"] = "1"
    return f"{reverse('portal:requerimento', args=[registro.id])}?{urlencode(consulta)}"


def _depois_de_enviar(request, registro, *, em_dados=False):
    """Para a atividade de que o Requerimento é tarefa, com a confirmação (FR-9102, FR-14814).

    **É ela que sabe o próximo passo**: a inscrição, que falta enviá-la; a convocação, se falta
    documento, assinatura ou nada. A página do enviado dizia "veja na convocação", e a pessoa tinha
    de achar o caminho.
    """
    chamada, _ = _convocacao_do_requerimento(registro)
    alvo = requerimento_na_jornada.destino(registro, chamada)
    if alvo.na_inscricao:
        requerimento_na_jornada.avisar_no_cartao(
            request,
            "Requerimento de Matrícula enviado. Agora revise e envie a sua inscrição para "
            "concluir.",
        )
        resposta = redirect(alvo.url_do_cartao)
    else:
        _confirmar_o_ato(request, _aviso_do_envio(registro))
        resposta = redirect(alvo.url)
    return _em_dados(resposta) if em_dados else resposta


def _salvo(request, registro):
    """O instante da última gravação **nesta sessão**, ou `None` (246, FR-14805)."""
    guardado = request.session.get(CHAVE_DO_SALVO) or {}
    if guardado.get("inscricao") != str(registro.id):
        return None
    return datetime.datetime.fromisoformat(guardado["quando"])


def _veio_de_outro(rascunho):
    """O rascunho intocado que já nasceu com respostas de um requerimento anterior (`FR-377`)."""
    return bool(rascunho.nacionalidade or rascunho.sexo)


def _partes_para_ler(vigente, digitado, *, conferindo, sabidos):
    """As partes legíveis: do gravado, ou de como ficaria a atualização em andamento."""
    if vigente is None:
        return []
    lido = vigente
    if conferindo and digitado:
        try:
            lido = preencher_requerimento.como_ficaria(vigente, digitado)
        except DomainError:
            # O valor que nem se lê aparece no campo, com a recusa; a leitura segue a do enviado.
            lido = vigente
    return partes_do_requerimento.leitura(
        lido,
        menor=_menor_na_leitura(lido),
        original=vigente if conferindo else None,
        sabidos=sabidos,
    )


def _partes_da_atualizacao(lidas, erros):
    """As quatro, e a que tem o que corrigir já aberta. A do responsável vem escondida a quem não é
    menor: corrigir a data nesta mesma página pode pedi-la."""
    por_chave = {lida["chave"]: lida for lida in lidas}
    return [
        {
            "linhas": [],
            "chave": parte.chave,
            "nome": parte.nome,
            "escondida": parte.chave not in por_chave,
            **por_chave.get(parte.chave, {}),
            "com_erro": bool(partes_do_requerimento.nomes_dos_campos(parte) & set(erros)),
        }
        for parte in partes_do_requerimento.PARTES[:-1]
    ]


def _menor_na_leitura(lido):
    """A parte do responsável aparece a quem é menor agora ou, no enviado, a quem era no envio."""
    if lido.status == requerimento_nomes.ENVIADO:
        return bool(lido.menor_no_envio)
    return menoridade_do_requerimento.e_menor(
        preencher_requerimento.idade_no_dia(lido, lido.inscricao)
    )


def _tela_do_requerimento(
    request,
    registro,
    identidade,
    versao,
    apurado,
    vigente,
    *,
    recusa=None,
    atualizando=False,
    digitado=None,
    tentativa=None,
    parte="",
):
    conteudo = versao.content
    chamada, desfecho = _convocacao_do_requerimento(registro)
    destino = requerimento_na_jornada.destino(registro, chamada)
    atualizacao_iniciada = (
        vigente is not None
        and vigente.status == requerimento_nomes.RASCUNHO
        and vigente.requerimento_anterior_id is not None
    )
    # **A view não decide estado: ela renderiza o que o tradutor devolver** (T041). Nenhuma leitura
    # de disponibilidade vive aqui nem no template — uma segunda leitura divergiria da do comando, e
    # quem paga é o candidato, que leria na tela um estado que o comando não reconhece. A convocação
    # vigente só muda as frases (FR-3752, FR-3754 da `118`).
    lido = leitura_do_requerimento.leitura(
        apurado,
        convocado=chamada is not None,
        desfechada=desfecho is not None,
        inscricao_em_rascunho=registro.status == Inscricao.Status.RASCUNHO,
        atualizacao_iniciada=atualizacao_iniciada,
    )
    enviado = apurado.enviado
    # **Conferir e atualizar só aparece quando as duas coisas coexistem** (`FR-410`): requerimento
    # enviado **e** chamada em aberto. É também a mitigação do dado envelhecido de quem declarou na
    # inscrição meses antes (`R-2`) — sem regra nova, pelo caminho que a correção já usa.
    pode_atualizar = (
        enviado
        and apurado.chamada is not None
        and not apurado.prazo_decorrido
        and not apurado.fechado_pelo_processo
        and not atualizando
    )
    # **Conferindo**: os campos do enviado, editáveis, e ainda **sem linha nova** — ela nasce em
    # `atualizar`, e só se alguma coisa mudar.
    conferindo = bool(atualizando and enviado)
    # **O anterior, quando há um.** A cadeia é lida da Inscrição para fora; a rota resolve o
    # identificador dentro dela, e não por `get(pk=…)`.
    anterior = vigente.requerimento_anterior_id if vigente is not None else None
    # **As mensagens vêm primeiro, e a recusa do comando vence a da sessão.** `_mensagens` devolve
    # uma chave `recusa` — a que um redirect deixou guardada —, e espalhá-la por último apagava em
    # silêncio a recusa que este `POST` acabou de produzir: a tela voltava sem dizer por quê.
    mensagens = _mensagens(request)
    exibido, fechado, do_cep = _endereco_na_tela(vigente, digitado)
    responsavel = _responsavel_para_a_tela(registro, conteudo, exibido)
    guardada = request.session.pop(CHAVE_DA_TENTATIVA, None)
    if tentativa is None and guardada and guardada["inscricao"] == str(registro.id):
        tentativa = guardada
    preenchendo = (lido.pode_escrever or conferindo) and vigente is not None
    menor = responsavel["menor"]
    # Na atualização não há parte: ela abre na conferência, com tudo na mesma página (FR-14813).
    em_partes = preenchendo and not conferindo
    if em_partes:
        parte = partes_do_requerimento.resolver(
            parte or request.GET.get("parte", ""), exibido, menor=menor
        )
    erros = (
        _erros_do_requerimento(tentativa, exibido, menor, parte=parte if em_partes else None)
        if preenchendo
        else {}
    )
    campos = _campos_para_a_tela(exibido, responsavel, erros, fechado=fechado, do_cep=do_cep)
    sabidos = _sabidos_por_parte(registro, identidade, conteudo)
    lidas = _partes_para_ler(vigente, digitado, conferindo=conferindo, sabidos=sabidos)
    return render(
        request,
        "portal/requerimento.html",
        {
            "inscricao": registro,
            "requerimento": vigente,
            "estado": lido.estado,
            "titulo_do_estado": lido.titulo,
            "explicacao_do_estado": lido.explicacao,
            "pode_escrever": lido.pode_escrever,
            # **Com convocação vigente, a volta é à convocação**, de onde a pessoa veio (FR-3752,
            # FR-3754 da `118`); sem ela, ao acompanhamento, como antes.
            "convocacao_vigente": chamada is not None,
            # **Para onde se volta, de qualquer estado** (189, FR-9101, FR-9105).
            "destino": destino,
            # *Na inscrição*, a etapa e o contexto do Edital, como a *Sua inscrição* (FR-9106): o
            # Requerimento é parte da etapa 1, e não etapa própria.
            "etapas": etapas_ate(0) if destino.na_inscricao else [],
            "selecao": _selecao(versao),
            "perfil": _perfil_legivel(_perfil_do_conteudo(conteudo, registro.profile_id)),
            "atualizacao_iniciada": atualizacao_iniciada,
            "prazo_do_requerimento": _prazo_do_requerimento(apurado, lido),
            "enviado": enviado,
            "parte": parte if em_partes else "",
            "progresso": partes_do_requerimento.progresso(parte, menor=menor)
            if em_partes
            else None,
            # Chegou pela conferência, para corrigir uma parte só: *Continuar* volta a ela.
            # O botão diz para onde leva: a última parte antes da conferência leva a ela.
            "vai_conferir": em_partes
            and partes_do_requerimento.seguinte(parte, menor=menor)
            == partes_do_requerimento.CONFERIR,
            "corrigindo": em_partes
            and bool(request.GET.get("conferindo") or request.POST.get("conferindo")),
            "campos": campos,
            "notas_do_endereco": _notas_do_endereco(vigente, conteudo),
            # Município e UF que vieram do CEP se leem, e não se mostram como campo (UX-4175).
            "municipio_do_cep": f"{exibido.municipio} – {exibido.uf}" if fechado else "",
            "documentos_abertos": any(
                nome in erros or campos[nome]["valor"] for nome in DE_DOCUMENTO
            ),
            "faltam": sum(1 for frase in erros.values() if frase == FALTA),
            "salvo": _salvo(request, registro) if em_partes else None,
            "ja_havia_respostas": em_partes and vigente.revision > 1,
            "de_antes": em_partes and vigente.revision == 1 and _veio_de_outro(vigente),
            "sabidos": sabidos,
            "partes_lidas": lidas,
            "partes_da_atualizacao": _partes_da_atualizacao(lidas, erros) if conferindo else [],
            "responsavel": {**responsavel, "erro_da_emancipacao": erros.get("emancipado", "")},
            "assinatura": _assinatura_que_falta(registro, chamada, desfecho) if enviado else None,
            # **O texto vem do conteúdo publicado, e nunca de literal de código** (`FR-392`).
            #
            # **E, no estado enviado, ele vem da versão *aceita*** — não da vigente. A redação
            # anterior lia sempre a vigente: depois de uma Retificação no texto, a página dizia
            # *"Declaração aceita"* sobre uma declaração que a pessoa **nunca leu**, enquanto o
            # resumo guardado continuava sendo o do texto anterior. A tela afirmava uma coisa e o
            # registro provava outra — e a `SC-129` existe justamente para que o que foi aceito seja
            # reconstituível depois de o Edital mudar (`FR-393`).
            "declaracao": _declaracao_da_tela(conteudo, vigente, enviado),
            "versao_exibida": str(versao.id),
            "erro_do_aceite": erros.get("aceite", ""),
            "foco_no_aceite": next(iter(erros), "") == "aceite",
            # O texto que ela aceitou é o que está na página: a versão é a mesma (FR-14815).
            "aceite_dado": bool(
                tentativa and tentativa["aceite"] and tentativa["versao"] == str(versao.id)
            ),
            "pode_atualizar": pode_atualizar,
            "conferindo": conferindo,
            # A revisão que esta tela exibe, para o `POST` seguinte declarar contra o que ela viu.
            "revisao": vigente.revision if vigente is not None else "",
            "anterior": anterior,
            **mensagens,
            "recusa": recusa.detail if recusa else mensagens["recusa"],
        },
    )


@require_http_methods(["POST"])
@resposta_privada
def requerimento_conferir_mudanca(request, inscricao_id):
    """Como ficaria uma parte da atualização, **sem gravar nada** (246, FR-14813).

    Só o script a chama, ao concluir a edição de uma parte. A regra que diz o que falta e a forma de
    ler cada valor são as do servidor; o script só põe a resposta no lugar.
    """
    if not identidade_do_candidato.ha_sessao(request):
        acesso = _ao_acesso_sem_sessao(request)["Location"]
        return JsonResponse({"sessao": False, "acesso": acesso}, status=401)
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    vigente = exigencia_do_requerimento.vigente_de(registro)
    chave = request.POST.get("parte", "")
    if (
        vigente is None
        or vigente.status != requerimento_nomes.ENVIADO
        or chave not in partes_do_requerimento.LINHAS
    ):
        raise Http404
    try:
        ficaria = preencher_requerimento.como_ficaria(vigente, _declarado(request))
    except DomainError as recusa:
        return _recusa_em_dados(registro, recusa)
    menor = _menor_na_leitura(ficaria)
    lidas = partes_do_requerimento.leitura(
        ficaria,
        menor=menor,
        original=vigente,
        sabidos=_sabidos_por_parte(registro, identidade, versao.content),
    )
    return JsonResponse(
        {
            "menor": menor,
            # Por parte, e não só na pedida: corrigir a data pode abrir a do responsável.
            "faltas": {
                parte.chave: [
                    campo for campo, _ in partes_do_requerimento.faltas(parte, ficaria, menor=menor)
                ]
                for parte in partes_do_requerimento.da_pessoa(menor=menor)[:-1]
            },
            "mudou": any(linha.get("mudou") for lida in lidas for linha in lida["linhas"]),
            "partes": {
                lida["chave"]: render_to_string("portal/_parte_lida.html", {"lida": lida})
                for lida in lidas
            },
        }
    )


@require_http_methods(["POST"])
@resposta_privada
def requerimento_cep(request):
    """O que a referência sabe sobre um CEP, para a tela preencher sem redigitação (T030).

    **`POST` com o CEP no corpo, e não `GET /requerimento/cep/<cep>`.** A `FR-401` proíbe endereço
    em URL, e endereço em URL viaja para log de servidor, histórico de navegador e cabeçalho de
    referência sem que ninguém decida isso. A varredura da `FR-401` reprovaria a própria rota.

    **Sessão de candidato exigida**, ainda que a tabela de CEPs não seja dado de pessoa: rota
    aberta seria um serviço de consulta de CEP hospedado por engano, mantido e pago por esta
    instituição para quem quisesse usá-lo.

    **Nunca devolve erro por CEP desconhecido**, e a resposta não culpa quem digitou (`UX-055`).
    Base ausente, desatualizada ou sem aquele CEP são o mesmo caso para quem preenche, e nenhum
    deles impede o envio (`FR-390`). `conferido: false` é resposta normal, e a tela abre os campos.
    """
    if identidade_do_candidato.identidade_da_sessao(request) is None:
        raise Http404
    achado = endereco_de_referencia.referencia_de_cep(request.POST.get("cep", ""))
    if achado is None:
        return JsonResponse({"conferido": False})
    return JsonResponse(
        {
            "conferido": bool(achado.municipio and achado.uf),
            "logradouro": achado.logradouro,
            "bairro": achado.bairro,
            "municipio": achado.municipio,
            "uf": achado.uf,
        }
    )


def _cadeia_do_requerimento(inscricao):
    """A cadeia inteira de requerimentos desta Inscrição, do mais recente ao mais antigo.

    **Da Inscrição para fora, e nunca do identificador para dentro.** É esta direção que torna o
    segundo identificador da rota inofensivo: o que não estiver nesta lista não existe para quem
    pergunta, seja porque não existe mesmo, seja porque é de outra pessoa.
    """
    return list(
        RequerimentoDeMatricula.objects.filter(inscricao=inscricao)
        .select_related("versao_aceita")
        .order_by("-created_at")
    )


@require_http_methods(["GET"])
@resposta_privada
def requerimento_anterior(request, inscricao_id, requerimento_id):
    """Um requerimento **já sucedido**, como ele foi enviado (029, `US5`, `UX-059`).

    **Corrigir não apaga, e a pessoa precisa poder ver o que declarou antes.** Sem esta tela, a
    correção esconderia o original de quem o escreveu — e quem respondesse a um questionamento sobre
    o que foi declarado em março teria de pedir à instituição o que é dele.

    **O identificador é resolvido dentro da cadeia da Inscrição do titular** (`FR-399`). Um
    `get(pk=requerimento_id)` aqui seria IDOR: `_inscricao_do_titular` confere a **Inscrição**, e o
    segundo identificador ficaria sem dono — bastaria trocá-lo pelo de outra pessoa. É o modo
    clássico de uma rota com dois identificadores vazar, e ele só aparece quando o segundo entra.
    """
    registro, identidade, versao = _inscricao_do_titular(request, inscricao_id)
    alvo = next(
        (
            item
            for item in _cadeia_do_requerimento(registro)
            if str(item.id) == str(requerimento_id)
        ),
        None,
    )
    if alvo is None or alvo.status != requerimento_nomes.ENVIADO:
        # **Rascunho abandonado não é histórico**, e um identificador fora da cadeia é
        # indistinguível de inexistente — a mesma resposta nos dois casos.
        raise Http404
    return render(
        request,
        "portal/requerimento_anterior.html",
        {
            "inscricao": registro,
            "requerimento": alvo,
            # Do **alvo**, e não do vigente: esta tela mostra o que foi sucedido, e ler o vigente
            # aqui exibiria a correção no lugar do corrigido.
            "grupos": _linhas_do_requerimento(alvo),
            "declaracao": preencher_requerimento.declaracao_publicada(
                alvo.versao_aceita.content if alvo.versao_aceita else {}
            ),
        },
    )


def _declaracao_da_tela(conteudo, vigente, enviado):
    """O texto que a tela mostra: o **aceito** quando já houve aceite, o vigente quando não.

    A distinção é a mesma que a `Inscricao` já carrega entre `versao_reconhecida` e `versao_aceita`,
    e pela mesma razão: o que se exibe para **aceitar** é a norma de hoje; o que se exibe como
    **aceito** é a norma daquele dia.
    """
    if enviado and vigente is not None and vigente.versao_aceita_id:
        return preencher_requerimento.declaracao_publicada(vigente.versao_aceita.content)
    return preencher_requerimento.declaracao_publicada(conteudo)


def _linhas_do_requerimento(requerimento):
    """Os sete grupos com rótulo e valor legível — os mesmos que o dossiê da gestão lê.

    **Os rótulos vêm do domínio.** Quem declarou e quem conduz leem o mesmo nome para o mesmo
    campo; escrevê-los de novo aqui os faria divergir na primeira correção.
    """
    return [
        {
            "titulo": titulo,
            "linhas": [
                {
                    "rotulo": rotulos_do_requerimento.ROTULOS[campo],
                    "valor": rotulos_do_requerimento.legivel(campo, getattr(requerimento, campo)),
                }
                for campo in campos
            ],
        }
        for titulo, campos in rotulos_do_requerimento.grupos_de(requerimento)
    ]


@require_http_methods(["GET"])
def comunicado(request, edital_id, numero):
    """A página pública de um comunicado do Edital (192, FR-9471, D-007, `contracts/telas.md` §9).

    **A página é composta do conteúdo público gravado no ato**, e não do rascunho: ela e o PDF dizem
    a mesma coisa. Continua depois do encerramento e do cancelamento (FR-9479), como a página da
    seleção. Não mostra quem publicou, só a autoridade responsável (FR-9465).
    """
    from processo_seletivo.comunicados.application import leitura as leitura_dos_comunicados

    try:
        versao = selectors.selecao_publica(edital_id=edital_id)
    except DomainError as exc:
        raise Http404 from exc
    achado = leitura_dos_comunicados.publico(edital_id, numero)
    if versao is None or achado is None:
        raise Http404
    linha, conteudo = achado
    return render(
        request,
        "portal/comunicado.html",
        {
            "versao": versao,
            "edital": versao.edital,
            "titulo_da_selecao": (versao.content or {}).get("title") or str(versao.edital),
            "comunicado": linha,
            "conteudo": conteudo,
        },
    )


@require_http_methods(["GET"])
def comunicado_em_pdf(request, edital_id, numero):
    """Os bytes gravados no comunicado, e nada recomposto (192, FR-9471, SC-3204)."""
    from processo_seletivo.comunicados.application import leitura as leitura_dos_comunicados

    achado = leitura_dos_comunicados.documento_publico(edital_id, numero)
    if achado is None:
        raise Http404
    documento, resumo, numero = achado
    resposta = HttpResponse(documento, content_type="application/pdf")
    resposta["ETag"] = f'"{resumo}"'
    resposta["Content-Disposition"] = f'attachment; filename="Comunicado-{numero}.pdf"'
    return resposta


def _documento_da_suspensao(edital_id, ato, numero):
    """Os bytes gravados no ato, pelo leitor único dos documentos (194, FR-9640, FR-9685)."""
    from processo_seletivo.inscricoes.application import suspensao_atos

    achado = suspensao_atos.documento_publico(edital_id, ato, numero)
    if achado is None:
        raise Http404
    documento, _titulo = achado
    resposta = HttpResponse(documento, content_type="application/pdf")
    # Sem acento, como os vizinhos ("Prorrogacao-da-validade-N"): o nome com "ã" e "ç" ia cru no
    # cabeçalho, que não é UTF-8, e cada navegador o decifrava de um jeito.
    nome = "Suspensao" if ato == "suspensao" else "Retomada"
    # `inline`, como o Edital e as Retificações da mesma lista: "Veja o documento" abre, não baixa.
    resposta["Content-Disposition"] = f'inline; filename="{nome}-das-inscricoes-{numero}.pdf"'
    return resposta


@require_http_methods(["GET"])
def suspensao_em_pdf(request, edital_id, numero):
    """A suspensão das inscrições nº N, como foi publicada (194)."""
    return _documento_da_suspensao(edital_id, "suspensao", numero)


@require_http_methods(["GET"])
def retomada_em_pdf(request, edital_id, numero):
    """A retomada das inscrições nº N, como foi publicada (194)."""
    return _documento_da_suspensao(edital_id, "retomada", numero)


@require_http_methods(["GET"])
def prorrogacao_da_validade_em_pdf(request, ato_id):
    """Os bytes gravados na prorrogação da validade, e nada recomposto (187, FR-8932)."""
    from processo_seletivo.divulgacao.models import ProrrogacaoDaValidade

    ato = ProrrogacaoDaValidade.objects.filter(pk=ato_id).first()
    if ato is None:
        raise Http404
    resposta = HttpResponse(bytes(ato.documento), content_type="application/pdf")
    resposta["ETag"] = f'"{ato.documento_hash}"'
    resposta["Content-Disposition"] = (
        f'attachment; filename="Prorrogacao-da-validade-{ato.numero}.pdf"'
    )
    return resposta
