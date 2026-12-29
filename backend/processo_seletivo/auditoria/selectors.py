"""Consultas à trilha de auditoria.

A consulta nasceu dentro da view HTTP em T087. Ao ser também necessária pela interface, foi
trazida para a camada de aplicação: o escopo institucional precisa ser aplicado num lugar só,
e a trilha não pode virar a brecha por onde se enxerga o que não se alcança.
"""

import base64
import binascii
import uuid
from datetime import datetime

from django.db.models import Q

from processo_seletivo.auditoria.models import RegistroAuditoria
from processo_seletivo.shared.api.problems import DomainError

LIMITE_PADRAO = 20

#: Os eventos da formalização que podem ter um documento da inscrição por agregado (117). Escritos
#: aqui, e não importados, porque `auditoria` é lida por todo mundo e não deve carregar outro app.
OPERACOES_DO_DOCUMENTO_NA_FORMALIZACAO = (
    "FORMALIZACAO_VISUALIZAR",
    "FORMALIZACAO_DOWNLOAD",
    "ARQUIVO_INDISPONIVEL",
    "INTEGRIDADE",
)
LIMITE_MAXIMO = 100


def parse_limit(valor):
    if valor in (None, ""):
        return LIMITE_PADRAO
    try:
        limite = int(valor)
    except (TypeError, ValueError) as exc:
        raise DomainError("invalid_limit", "O limite deve ser um inteiro.", 400) from exc
    if not 1 <= limite <= LIMITE_MAXIMO:
        raise DomainError("invalid_limit", f"O limite deve estar entre 1 e {LIMITE_MAXIMO}.", 400)
    return limite


def encode_cursor(registro):
    raw = f"{registro.occurred_at.isoformat()}|{registro.event_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor):
    try:
        occurred_at, event_id = base64.urlsafe_b64decode(cursor.encode()).decode().split("|", 1)
        # As duas metades se conferem aqui, e não no filtro: um cursor adulterado mas bem formado
        # chegava ao `occurred_at__lte` e saía como `ValidationError` do Django — 500, e não a
        # recusa de cursor (achado da revisão da 108).
        datetime.fromisoformat(occurred_at)
        uuid.UUID(event_id)
        return occurred_at, event_id
    except (ValueError, UnicodeDecodeError, binascii.Error) as exc:
        raise DomainError("invalid_cursor", "O cursor informado é inválido.", 400) from exc


def consultar(
    *,
    actor,
    aggregate_type=None,
    aggregate_ids=None,
    aggregate_filter=None,
    cursor=None,
    limit=LIMITE_PADRAO,
    operation=None,
):
    """Registros do escopo do ator, do mais recente para o mais antigo, com cursor estável.

    `operation` existe para a trilha de uma comissão grande: constituir uma banca de cento e
    vinte e alocá-la produz centenas de eventos, e “quem perdeu acesso a esta Etapa, e quando”
    não se responde folheando dezenove páginas de vinte.
    """
    registros = RegistroAuditoria.objects.filter(institution_scope=actor.institution_scope)
    if aggregate_type:
        registros = registros.filter(aggregate_type=aggregate_type)
    if aggregate_ids is not None:
        registros = registros.filter(aggregate_id__in=list(aggregate_ids))
    if aggregate_filter is not None:
        # A alternativa a `aggregate_ids` para quem tem escala: um `Q` de subconsultas, resolvido
        # **dentro** do banco. Trazer mil identificadores para o Python e devolvê-los num `IN`
        # produz SQL que cresce com o trabalho da Etapa — quarenta e três mil caracteres para
        # montar uma página de vinte linhas, medidos com mil atribuições.
        registros = registros.filter(aggregate_filter)
    if operation:
        registros = registros.filter(operation=operation)
    return _paginar(registros, cursor=cursor, limit=limit)


def _paginar(registros, *, cursor, limit):
    """A página seguinte ao cursor, do mais recente para o mais antigo, e o cursor da próxima.

    Saiu de `consultar` com a trilha da unidade (108, `D-007`): as duas leem o mesmo registro na
    mesma ordem, e a tela usa o mesmo `pagina_seguinte` para as duas.
    """
    if cursor:
        occurred_at, event_id = decode_cursor(cursor)
        # O cursor aponta para o último item já entregue, na mesma ordem decrescente.
        registros = registros.filter(occurred_at__lte=occurred_at).exclude(
            occurred_at=occurred_at, event_id__gte=event_id
        )
    pagina = list(registros.order_by("-occurred_at", "-event_id")[: limit + 1])
    tem_mais = len(pagina) > limit
    pagina = pagina[:limit]
    return pagina, (encode_cursor(pagina[-1]) if pagina and tem_mais else None)


# Os assuntos da trilha da unidade e os tipos de agregado de cada um (108, `D-005`). O tipo é o nome
# da classe, que é o que `record_event` grava; o mapa mora aqui, e não na tela, porque é ele que
# decide o que a consulta alcança — e o escopo de uma consulta se decide num lugar só.
ASSUNTOS_DA_UNIDADE = {
    "unidade": ("Unidade",),
    "autoridades": ("AutoridadeHabilitada",),
    "modelos": ("ModeloDeAviso",),
    "avisos": ("Aviso", "InterrupcaoDoAviso"),
    # A designação para a formalização (117, FR-3668) é acesso também: concedida e revogada pela
    # mesma capacidade que concede o papel, e é aqui que quem fiscaliza a unidade a procura.
    # O link que abre a central de captação numa TV, sem login, também é acesso (234).
    "acessos": ("Vinculo", "DesignacaoParaFormalizacao", "Televisao"),
    # A página pública de um Edital da unidade aberta ou fechada ao assistente (170, FR-7529). O
    # ato é do Administrador institucional, e é gravado no escopo da unidade do Edital, como o
    # registro de Unidades da 110 — é aqui que quem fiscaliza a unidade o procura.
    "assistente": ("HabilitacaoDoAssistente",),
    # Quem consultou uma pessoa no Apoio ao atendimento (236, FR-13802): é o que se fiscaliza de um
    # papel que só lê. E quem pediu, aprovou ou encerrou a recuperação do acesso de um candidato
    # (237, FR-13950): duas pessoas abrem a conta de alguém, e é aqui que quem fiscaliza as acha.
    "apoio": (
        "CandidateIdentity",
        "EnderecoSemConta",
        "PessoaDaEquipe",
        "CodigoDeReferencia",
        "RecuperacaoDeAcesso",
    ),
}


def trilha_da_unidade(*, actor, assunto=None, cursor=None, limit=LIMITE_PADRAO):
    """Os atos administrativos da unidade do ator, do mais recente para o mais antigo (108).

    É a trilha que até a `108` só se lia pelo `psql`: a unidade, as autoridades, os modelos de
    aviso, os avisos e os acessos. **A unidade é a do ator, e só ela** (`FR-3154`).

    **E uma exceção de escopo, só uma** (`D-002`). O escopo do evento é o do ator, e não o do
    objeto: a concessão do Administrador de acessos do `cefor` pelo administrador institucional fica
    no escopo institucional, e só o detalhe diz que o vínculo é do `cefor`. Sem ela, a concessão que
    mais importa a quem fiscaliza a unidade ficaria de fora. A condição é estreita de propósito —
    vínculo, e com o escopo do vínculo igual à unidade —: suspensão, administração institucional e
    sessão sem unidade continuam fora (`D-003`, `D-004`). É por isso que esta consulta não é um
    parâmetro a mais de `consultar`: um escopo extra ali estaria à disposição de qualquer chamador.

    `assunto` fora do mapa vale como todos (`D-009`). Quem está no escopo institucional não tem
    unidade a ler, e recebe nada (`D-003`); a tela já o recusa antes.
    """
    from processo_seletivo.seguranca.acessos import ESCOPO_INSTITUCIONAL

    unidade = actor.institution_scope
    if not unidade or unidade == ESCOPO_INSTITUCIONAL:
        return [], None
    escolhidos = [assunto] if assunto in ASSUNTOS_DA_UNIDADE else list(ASSUNTOS_DA_UNIDADE)
    tipos = [tipo for chave in escolhidos for tipo in ASSUNTOS_DA_UNIDADE[chave]]
    alcance = Q(institution_scope=unidade, aggregate_type__in=tipos)
    if "acessos" in escolhidos:
        alcance |= Q(
            institution_scope=ESCOPO_INSTITUCIONAL,
            aggregate_type="Vinculo",
            detalhe__escopo=unidade,
        )
    return _paginar(RegistroAuditoria.objects.filter(alcance), cursor=cursor, limit=limit)


def trilha_do_edital(*, actor, edital, cursor=None, limit=LIMITE_PADRAO):
    """Tudo que aconteceu com um Edital, incluindo suas Retificações e a condução do certame.

    Os atos de uma Retificação são auditados sob o identificador dela, não do Edital; quem
    responde questionamento sobre o certame precisa dos dois lados na mesma linha do tempo.

    **E o mesmo vale para a apuração de ocupação e para a convocação** (019, `FR-296`). Eles são
    auditados sob o identificador do próprio ato — a apuração, a convocação, o desfecho —, e sem
    esta reunião a pergunta que alguém de fato faz, *"por que esta pessoa perdeu a vaga"*, não teria
    resposta nesta tela: teria no banco. É a mesma reunião que `trilha_da_comissao` faz, e pela
    mesma razão que a `011` registrou ao fazê-la.

    **E as conferências de identidade das inscrições** (180, D-002), e só elas: ver
    `_conferencias_de_identidade`.

    **O custo é conhecido e aceito**: a lista de identificadores cresce com o certame, e a consulta
    é paginada. A alternativa seria uma coluna de Edital no registro de auditoria — um subsistema
    paralelo de log para uma tela, que é exatamente o que a `D-018` da `011` recusou.
    """
    identificadores = [
        edital.id,
        *edital.retificacoes.values_list("id", flat=True),
        *_atos_da_conducao(edital),
    ]
    return consultar(
        actor=actor,
        aggregate_filter=Q(aggregate_id__in=identificadores) | _conferencias_de_identidade(edital),
        cursor=cursor,
        limit=limit,
    )


def _conferencias_de_identidade(edital):
    """As conferências de identidade das inscrições deste Edital, e só elas (180, D-002, SC-2906).

    A conferência é auditada sob a inscrição, e a inscrição não está entre os agregados que esta
    trilha reúne. Sem isto, "quem viu o CPF e a data desta pessoa, e por quê" teria resposta no
    banco e não na tela de quem audita — o que a D-002 prometeu ao trocar "à vista de todos" por
    "por ato com motivo e trilha".

    **Pela operação, e não pelo identificador da inscrição.** Pôr a inscrição em `identificadores`
    traria junto tudo o que é auditado sob ela — os atos do candidato no rascunho e cada abertura do
    dossiê —, e mudaria o que esta tela mostra por uma razão que não é desta feature. Subconsulta, e
    não lista: não cresce com as inscrições do certame nem acrescenta consulta à página.

    Fora de `_atos_da_conducao` de propósito: o relatório do Edital conta os atos dela como registro
    posterior ao desfecho, e uma conferência é leitura registrada, e não ato do certame.

    O nome da operação vem de quem a grava, e não de uma cópia aqui: import tardio, como o de
    `_atos_da_conducao`, pela mesma razão.
    """
    from processo_seletivo.inscricoes.application.consulta import CONFERIR_IDENTIDADE
    from processo_seletivo.inscricoes.models import Inscricao

    return Q(
        aggregate_type="Inscricao",
        operation=CONFERIR_IDENTIDADE,
        aggregate_id__in=Inscricao.objects.filter(edital=edital).values("id"),
    )


def _atos_da_conducao(edital):
    """Os identificadores dos atos que conduzem o certame: apuração, vaga acrescida, convocação, e a
    instrução.

    Import tardio porque `auditoria` é lida por todo mundo: um import no topo faria este módulo
    carregar `ocupacao` e `convocacao` em qualquer processo que só quisesse gravar um registro.

    **A instrução do recurso entrou com a `036`**, e sem ela a feature registraria o ato e o acesso
    num lugar que nenhuma tela alcança — que é a `FR-533`/`FR-534` cumprida no banco e não no canal
    do ator, exatamente o que o Princípio VI recusa.

    São **dois** identificadores, porque os dois registros da `036` têm agregados diferentes, e a
    diferença é deliberada: o **ato** é anotado sob a linha que ele criou, que é o que nomeia o que
    foi anexado; o **acesso** é anotado sob a **peça**, porque o que se leu foi a instrução dela
    inteira, e anotá-lo por item faria o custo da tela crescer com a quantidade instruída.

    **Incluir a peça traz junto a interposição dela**, e isso é efeito colateral conhecido e aceito:
    ele alcança **só os recursos instruídos**, e a interposição é proveniência do certame como a
    convocação é — nada de conteúdo sensível viaja nela, que é o que a `018` já prende. Os demais
    atos do recurso — admitir e julgar — são auditados sob o juízo e sob a decisão, e **continuam
    fora**: trazê-los mudaria o que esta tela mostra por uma razão que não é desta feature.
    """
    from processo_seletivo.comissoes.models import AlocacaoAConferencia
    from processo_seletivo.comunicados.models import Comunicado, RascunhoDeComunicado
    from processo_seletivo.convocacao.models import (
        ApresentacaoDeDocumento,
        AtestadoDeFatoExterno,
        ComunicacaoEmitida,
        ConferenciaDeDocumento,
        Convocacao,
        DesfechoDaConvocacao,
        RenunciaAVaga,
        RenunciaSemEfeito,
        RevisaoDoNaoAtendimento,
        TextoDepoisDaVaga,
    )
    from processo_seletivo.divulgacao.models import InicioDaValidade, ProrrogacaoDaValidade
    from processo_seletivo.formalizacao.models import DesignacaoParaFormalizacao
    from processo_seletivo.inscricoes.models import DocumentoSubmetido
    from processo_seletivo.ocupacao.models import AcrescimoDeVagas, ApuracaoDeOcupacao
    from processo_seletivo.recursos.models import AtoDeInstrucao, Recurso
    from processo_seletivo.requerimentos.models import RequerimentoDeMatricula

    convocacoes = list(Convocacao.objects.filter(edital=edital).values_list("id", flat=True))
    return [
        *AtoDeInstrucao.objects.filter(recurso__inscricao__edital=edital).values_list(
            "id", flat=True
        ),
        *Recurso.objects.filter(inscricao__edital=edital, instrucoes__isnull=False)
        .distinct()
        .values_list("id", flat=True),
        *ApuracaoDeOcupacao.objects.filter(edital=edital).values_list("id", flat=True),
        # A vaga acrescida e o desfazimento (097, `FR-2466`): sem eles na trilha do Edital, o
        # número que mudou entre duas apurações não teria, na tela de quem audita, o ato que o
        # mudou.
        *AcrescimoDeVagas.objects.filter(edital=edital).values_list("id", flat=True),
        *convocacoes,
        *DesfechoDaConvocacao.objects.filter(convocacao_id__in=convocacoes).values_list(
            "id", flat=True
        ),
        *ComunicacaoEmitida.objects.filter(convocacao_id__in=convocacoes).values_list(
            "id", flat=True
        ),
        *AtestadoDeFatoExterno.objects.filter(inscricao__edital=edital).values_list(
            "id", flat=True
        ),
        # Os documentos da convocação (115, FR-3603): a apresentação e a consulta a ela, sob a
        # apresentação; a conferência; e a alocação de quem confere. A consulta à página fica sob a
        # chamada, que já está acima. **Uma consulta para os três**, e não três: o relatório do
        # Edital lê esta mesma lista, e o orçamento dele é de número constante.
        *ApresentacaoDeDocumento.objects.filter(item__chamada__edital=edital)
        .values_list("id", flat=True)
        .union(
            ConferenciaDeDocumento.objects.filter(item__chamada__edital=edital).values_list(
                "id", flat=True
            ),
            AlocacaoAConferencia.objects.filter(edital=edital).values_list("id", flat=True),
            # A entrega documental à formalização (117, FR-3699): a designação, sob ela mesma, e o
            # documento da inscrição que o setor abriu ou baixou — só os que têm evento da
            # formalização, para que a lista não cresça com todos os documentos do certame. Os da
            # convocação já estão acima, sob a apresentação; os do Edital (definição, verificação,
            # pacote e recusa), sob o próprio Edital.
            DesignacaoParaFormalizacao.objects.filter(edital=edital).values_list("id", flat=True),
            DocumentoSubmetido.objects.filter(
                inscricao__edital=edital,
                id__in=RegistroAuditoria.objects.filter(
                    aggregate_type="DocumentoSubmetido",
                    operation__in=OPERACOES_DO_DOCUMENTO_NA_FORMALIZACAO,
                ).values("aggregate_id"),
            ).values_list("id", flat=True),
            # O Requerimento que o setor abriu ou baixou (221, FR-12340): só os que têm evento.
            RequerimentoDeMatricula.objects.filter(
                inscricao__edital=edital,
                id__in=RegistroAuditoria.objects.filter(
                    aggregate_type="RequerimentoDeMatricula",
                    operation__in=OPERACOES_DO_DOCUMENTO_NA_FORMALIZACAO,
                ).values("aggregate_id"),
            ).values_list("id", flat=True),
            # O início, a correção do início e a prorrogação da validade (187, FR-8953): auditados
            # sob o próprio registro, e sem esta linha nenhuma tela os alcançava — o Princípio VI
            # cumprido no banco e não no canal de quem audita. Na mesma união, para que o
            # orçamento do relatório continue constante.
            InicioDaValidade.objects.filter(edital=edital).values_list("id", flat=True),
            ProrrogacaoDaValidade.objects.filter(edital=edital).values_list("id", flat=True),
            # Os comunicados do Edital (192, FR-9469, T-013): a publicação, auditada sob o próprio
            # ato, e a criação e o descarte do rascunho, sob ele. Na mesma união, para que o
            # orçamento do relatório continue constante.
            Comunicado.objects.filter(edital=edital).values_list("id", flat=True),
            RascunhoDeComunicado.objects.filter(edital=edital).values_list("id", flat=True),
            # A renúncia à vaga e a decisão que a torna sem efeito (208, FR-11270): auditadas sob o
            # próprio ato. O registro da comissão já vem acima, pelo desfecho. Na mesma união.
            RenunciaAVaga.objects.filter(inscricao__edital=edital).values_list("id", flat=True),
            RenunciaSemEfeito.objects.filter(renuncia__inscricao__edital=edital).values_list(
                "id", flat=True
            ),
            # A revisão do não atendimento (212, FR-11606), sob ela mesma. Na mesma união.
            RevisaoDoNaoAtendimento.objects.filter(desfecho__convocacao__edital=edital).values_list(
                "id", flat=True
            ),
            # O que a comissão escreveu para depois da vaga confirmada (241). Na mesma união.
            TextoDepoisDaVaga.objects.filter(edital=edital).values_list("id", flat=True),
        ),
    ]


def trilha_da_comissao(
    *, actor, processo, cursor=None, limit=LIMITE_PADRAO, operation=None, pessoa=None
):
    """Tudo que aconteceu com a comissão deste Processo — membros e alocações na mesma linha.

    Os eventos da 011 têm por agregado o membro e a alocação, e não o Processo: é assim que a
    trilha responde "qual Etapa foi afetada". Reunir os dois pelo mesmo `consultar` que já busca
    por conjunto de identificadores é o que evita um subsistema paralelo de log (011, D-018).
    """
    from processo_seletivo.comissoes.models import AlocacaoEtapa, MembroComissao

    da_comissao = MembroComissao.objects.filter(processo=processo)
    if pessoa:
        # Por identificador exato, e não por pedaço do motivo: o motivo é texto livre, e filtrar
        # “ana” trazia os atos de “susana.lima” e as Etapas com “análise” no nome. Numa trilha,
        # mostrar atos de terceiros sob o rótulo de um filtro é pior que não filtrar.
        da_comissao = da_comissao.filter(identity_subject=pessoa)
    membros = list(da_comissao.values_list("id", flat=True))
    alocacoes = list(
        AlocacaoEtapa.objects.filter(membro_id__in=membros).values_list("id", flat=True)
    )
    if pessoa and not membros:
        return [], None
    return consultar(
        actor=actor,
        aggregate_ids=[*membros, *alocacoes],
        cursor=cursor,
        limit=limit,
        operation=operation,
    )


def trilha_da_avaliacao(
    *,
    actor,
    edital,
    etapa_id,
    inscricao=None,
    avaliador=None,
    cursor=None,
    limit=LIMITE_PADRAO,
    operation=None,
):
    """Tudo que aconteceu na execução do trabalho de uma Etapa — filtrável pelas três dimensões.

    FR-050 pede a trilha filtrável por inscrição, por avaliador e por operação, e as duas primeiras
    **não saem de graça**:

    - **`aggregate_id` não é a inscrição.** Os sete atos têm agregados diferentes: abrir documento
      registra sobre `Inscricao`, herdado da 009; atribuir e remover sobre `Atribuicao`; gravar,
      concluir e reabrir sobre `Avaliacao`; impedir sobre o `Impedimento`, e sobre cada Atribuição
      inativada. Filtrar por um só traria um sétimo dos eventos e esconderia o resto — pior que
      não filtrar, porque parece completo.
    - **`actor_subject` não é o avaliador.** Ele é quem praticou o ato, e nos atos da presidência o
      avaliador é o **afetado**. Perguntar "o que aconteceu com o trabalho da Ana" por ele
      devolveria só o que a Ana fez, e nada do que fizeram com ela.

    Daí os sete atos serem resolvidos **pelas relações**, e não por um campo do registro. Todos
    eles ancoram em objeto que nomeia a Etapa: atribuir, remover e abrir documento na Atribuição;
    gravar, concluir e reabrir na Avaliação; impedir no Impedimento (T-016).

    A abertura de documento **ancorou na Inscrição até 2026-09-02**, e ancorar ali era defeito: a
    Inscrição não distingue Etapa nem avaliador, de modo que a trilha de uma Etapa mostrava as
    aberturas de outra — e as consultas administrativas da 009, que registram a mesma operação
    sobre a mesma Inscrição, apareciam como se fossem trabalho da Mesa. Um histórico que mistura
    atos de origens diferentes é pior que um histórico incompleto, porque parece verdadeiro.

    O molde é `trilha_da_comissao`: resolver identificadores pelas relações e entregar o conjunto
    ao `consultar` que já existe, em vez de carimbar a inscrição em cada evento. Sendo **uma**
    consulta, e não duas reunidas em memória, o cursor da paginação continua valendo — duas
    páginas somadas fora do banco não têm cursor comum, e a segunda ficava inalcançável.
    """
    from processo_seletivo.avaliacoes.models import Atribuicao, Avaliacao, Impedimento
    from processo_seletivo.comissoes.models import AlocacaoEtapa

    atribuicoes = Atribuicao.objects.filter(edital=edital, etapa_id=etapa_id)
    # **O impedimento é da pessoa e da inscrição, e não da Etapa** — e por isso ele precisa de um
    # critério de pertinência, ou apareceria na trilha de toda Etapa do Edital, inclusive naquelas
    # em que a pessoa nunca trabalhou.
    #
    # O critério é a **alocação**: o impedimento só tem efeito onde a pessoa poderia receber
    # trabalho. Vale a alocação em qualquer estado, porque a removida é história e a trilha existe
    # para lê-la; e é o que preserva o caso preventivo — impedir antes de distribuir aparece na
    # Etapa em que aquela pessoa atua, que é onde a decisão importa (T-016).
    alocados = AlocacaoEtapa.objects.filter(edital=edital, etapa_id=etapa_id).values_list(
        "membro__identity_subject", flat=True
    )
    impedimentos = Impedimento.objects.filter(
        inscricao__edital=edital, identity_subject__in=alocados
    )
    if inscricao:
        atribuicoes = atribuicoes.filter(inscricao_id=inscricao)
        impedimentos = impedimentos.filter(inscricao_id=inscricao)
    if avaliador:
        # Por Atribuição, e não pelo ator: nos atos da presidência quem pratica é ela, e filtrar
        # pelo ator devolveria só o que a pessoa fez — nunca o que fizeram com o trabalho dela.
        atribuicoes = atribuicoes.filter(membro__identity_subject=avaliador)
        impedimentos = impedimentos.filter(identity_subject=avaliador)
    # Subconsultas, e não listas de identificadores: numa Etapa de duas mil atribuições, resolver
    # em Python e devolver o resultado num `IN` faz o texto da consulta crescer com o trabalho já
    # distribuído — e ele não tem relação nenhuma com o tamanho da página que se quer ler.
    alcance = (
        Q(aggregate_id__in=atribuicoes.values("id"))
        | Q(aggregate_id__in=Avaliacao.objects.filter(atribuicao__in=atribuicoes).values("id"))
        | Q(aggregate_id__in=impedimentos.values("id"))
    )
    return consultar(
        actor=actor,
        aggregate_filter=alcance,
        cursor=cursor,
        limit=limit,
        operation=operation,
    )
