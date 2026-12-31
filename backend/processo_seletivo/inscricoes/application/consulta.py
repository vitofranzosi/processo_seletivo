"""O que a equipe consulta — e sob qual autorização.

A permissão é `inscricao:consultar`, e ela é nova. As existentes não serviam: nenhuma delas
significa "pode ler dado pessoal de candidato", e reaproveitar `processo:encerrar` ou
`edital:elaborar` para abrir documento comprobatório seria decidir por omissão o que a
Constituição manda decidir explicitamente. O papel, esse sim, é o que já existia — a permissão
entra no Gestor, que é quem conduz a seleção.

O escopo institucional é conferido junto: um Edital de outro escopo não é "sem permissão", é
inexistente para quem pergunta — a mesma resposta que `require_permission` já dá (FR-072).
"""

from uuid import UUID

from django.core.paginator import Paginator
from django.db.models import Count, Q

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.editais.domain.documentos import (
    NAO_SE_APLICA,
    OBRIGATORIO,
    aplicabilidade,
    razao_legivel,
)
from processo_seletivo.inscricoes.application.lista_exigida import lista_exigida, listas_exigidas
from processo_seletivo.inscricoes.application.rascunho import (
    NOME_DA_AMPLA,
    nome_da_modalidade,
    o_nulo_e_a_ampla,
    requisitos_da_inscricao,
)
from processo_seletivo.inscricoes.domain import residencia
from processo_seletivo.inscricoes.domain.autenticidade import codigo_de_verificacao
from processo_seletivo.inscricoes.domain.pessoais import formatar_cpf, mascarar_cpf
from processo_seletivo.inscricoes.models import ENVIADAS, DocumentoSubmetido, Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application import selectors
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.arquivos import tamanho_legivel

CONSULTAR = "inscricao:consultar"
#: A conferência de identidade (180, D-002). A trilha do Edital a lê daqui para reuni-la aos atos
#: do certame (`auditoria/selectors._conferencias_de_identidade`).
CONFERIR_IDENTIDADE = "CONFERIR_IDENTIDADE"
#: O motivo vai à trilha, e a trilha não é lugar de redação: o bastante para o número de um
#: processo e uma frase.
TAMANHO_DO_MOTIVO = 300


def _edital_no_escopo(actor, edital_id, *, com_processo=False):
    require_permission(actor, CONSULTAR)
    # O Processo na mesma leitura só para quem o usa: a trilha das Inscrições passa por ele (085,
    # D-003). As outras chamadas só conferem o escopo e descartam o Edital, e a junção ali seria
    # colunas lidas para nada a cada documento aberto.
    editais = Edital.objects.select_related("processo") if com_processo else Edital.objects
    try:
        return editais.get(pk=edital_id, institution_scope=actor.institution_scope)
    except Edital.DoesNotExist as exc:
        raise DomainError("not_found", "Recurso não encontrado.", 404) from exc


def _inscricao_no_escopo(actor, inscricao_id, *relacionados):
    """A inscrição que o ator alcança, ou a recusa — a porta única do dossiê e do que sai dele.

    O detalhe, o documento e a conferência de identidade (180, FR-8317) respondem igual ao mesmo
    ator: 403 a quem não tem a permissão, e 404 ao que não existe e ao que é de outra unidade, sem
    distinguir os dois (FR-072). Eram três cópias do mesmo preâmbulo, e uma porta que mudasse
    sozinha passaria a revelar o que as outras recusam.

    O escopo vai **no filtro**, e não numa segunda leitura do Edital: é a ordem que não vaza (a
    FR-487 da `033`), e custa uma consulta em vez de duas.
    """
    require_permission(actor, CONSULTAR)
    # `select_related()` sem argumento segue toda chave estrangeira; por isso só com o pedido.
    inscricoes = Inscricao.objects
    if relacionados:
        inscricoes = inscricoes.select_related(*relacionados)
    inscricao = inscricoes.filter(
        pk=inscricao_id, edital__institution_scope=actor.institution_scope
    ).first()
    if inscricao is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return inscricao


def _nome_no_conteudo(conteudo, inscricao):
    perfil = next(
        (
            item
            for item in conteudo.get("profiles") or []
            if str(item.get("id")) == str(inscricao.profile_id)
        ),
        {},
    )
    return perfil.get("name", ""), nome_da_modalidade(
        conteudo, inscricao.profile_id, inscricao.modality_id
    )


# O filtro da ampla sem Modalidade leva o Perfil junto: o recorte nulo existe em todo Perfil, e só
# nomeia a ampla onde ela é uma das opções. Sem o Perfil, o filtro juntaria a ampla de um com a
# escolha por fazer de outro.
PREFIXO_DA_AMPLA = "ampla:"


POR_PAGINA = 25


def consulta_de_inscricoes(
    *,
    actor,
    edital_id,
    pagina=1,
    pagina_rascunhos=1,
    pagina_canceladas=1,
    busca=None,
    perfil=None,
    modalidade=None,
):
    """A consulta administrativa do que chegou (FR-066, FR-067) — e nada de avaliação.

    Porta única: a tela não tem uma leitura e os testes outra. Enquanto conviveram duas — esta e
    uma que devolvia o Edital inteiro sem paginar —, os guardas de autorização e de mascaramento
    ficaram apontados para a que o produto não usava, e uma regressão aqui passaria por todos
    eles em silêncio.


    Mil e quinhentas inscrições numa página só era o convite para o Excel — não por feiura, mas
    porque as perguntas de quem confere não se respondiam ali: "quantas por Perfil", "quantas na
    modalidade reservada", "onde está fulano". Nenhuma delas exige exportar; todas exigem que a
    tela saiba contar e filtrar.

    Os contadores saem de `GROUP BY` e valem o Edital inteiro — o filtro muda o que se lista, e
    nunca o que se conta, senão os números passariam a descrever a pergunta em vez do certame.
    As duas seções paginam em separado porque são dois conjuntos com prazos distintos: o que
    chegou é trabalho, e o que está em preenchimento ainda pode nunca chegar.
    """
    edital = _edital_no_escopo(actor, edital_id, com_processo=True)
    vigente = selectors.selecao_publica(edital_id=edital.id)
    consulta = Inscricao.objects.filter(edital=edital).select_related("versao_aceita")
    contagens = _contagens(edital, vigente, perfil=perfil)
    filtrada = _filtrar(
        consulta,
        busca=busca,
        perfil=perfil,
        modalidade=modalidade,
        conteudo=vigente.content if vigente is not None else {},
    )
    recebidas = _pagina(filtrada.filter(status=Inscricao.Status.SUBMETIDA), pagina)
    rascunhos = _pagina(filtrada.filter(status=Inscricao.Status.RASCUNHO), pagina_rascunhos)
    # **As canceladas pela titular, em seção própria** (190, FR-9224): nem recebidas, porque não
    # valem para a seleção, nem rascunho, porque foram enviadas e têm protocolo e comprovante.
    # A mais recente primeiro pelo **cancelamento**, e não pelo envio: é o fato desta seção, e a
    # ordem do envio misturava as horas da coluna "Situação".
    canceladas = _pagina(
        filtrada.filter(status=Inscricao.Status.CANCELADA).select_related("cancelamento"),
        pagina_canceladas,
        ordem=("-cancelamento__cancelada_em",),
    )
    # Uma vez por requisição, e não uma por seção: a coincidência é do Edital inteiro, e as duas
    # seções perguntam exatamente a mesma coisa.
    coincidentes = _cpfs_coincidentes(edital)
    return {
        "edital": edital,
        "pagina_recebidas": recebidas,
        "pagina_rascunhos": rascunhos,
        "pagina_canceladas": canceladas,
        # As linhas de **cada página**, e não do Edital: é o que torna o custo da tela constante.
        "recebidas": _linhas(edital, list(recebidas), vigente=vigente, coincidentes=coincidentes),
        "em_preenchimento": _linhas(
            edital, list(rascunhos), vigente=vigente, coincidentes=coincidentes
        ),
        "canceladas": _linhas(edital, list(canceladas), vigente=vigente, coincidentes=coincidentes),
        **contagens,
    }


def _pagina(queryset, numero, ordem=()):
    """A página pedida, sobre uma ordem **total**.

    `-submitted_at, -created_at` não desempata: inscrições gravadas no mesmo instante — uma
    importação, uma carga, o próprio segundo de pico do último dia — empatam nas duas chaves, e
    aí a ordem entre elas fica a critério do plano de execução. Página e página seguinte são
    consultas distintas, então a mesma linha pode aparecer nas duas e outra não aparecer em
    nenhuma. O identificador fecha a ordem, como já fazem os selectors da `012`.
    """
    ordenado = queryset.order_by(*ordem, "-submitted_at", "-created_at", "-id")
    return Paginator(ordenado, POR_PAGINA).get_page(numero)


def _identificador(valor):
    """O UUID do filtro, ou `None` quando o texto não é um.

    `profile_id` e `modality_id` são colunas de UUID, e entregar-lhes texto qualquer levanta
    `ValidationError` — que ninguém captura, e que a tela devolveria como erro de servidor. Uma
    querystring editada à mão, um link antigo ou um rastreador derrubariam a consulta inteira.
    Filtro que não corresponde a identificador nenhum não filtra, como na distribuição da `012`,
    onde valor de cobertura desconhecido cai fora de todos os ramos.
    """
    try:
        return UUID(str(valor))
    except (TypeError, ValueError):
        return None


def _filtrar(consulta, *, busca, perfil, modalidade, conteudo=None):
    """Perfil e modalidade por identificador, e não por nome.

    A denominação vive no conteúdo publicado, e não em coluna: filtrar por ela exigiria varrer o
    JSON de cada inscrição. O identificador é estável e é o que a tela já carrega nos próprios
    links, então é por ele que se filtra — e é por isso que uma denominação alterada por
    Retificação não quebra o filtro de quem estava no meio da conferência.
    """
    if perfil and (identificador := _identificador(perfil)) is not None:
        consulta = consulta.filter(profile_id=identificador)
    if modalidade and str(modalidade).startswith(PREFIXO_DA_AMPLA):
        # A ampla sem Modalidade é o nulo **daquele Perfil** (A-14.3; FR-067), e só onde a regra
        # que gera a opção o reconhece como ampla (`o_nulo_e_a_ampla`). Sem a conferência, um
        # endereço forjado para o Perfil de duas cotas sem vaga na linha geral listaria como ampla
        # os rascunhos com a escolha por fazer. O que não passa não filtra, como o identificador
        # que não é UUID (`_identificador`).
        identificador = _identificador(modalidade[len(PREFIXO_DA_AMPLA) :])
        if identificador is not None and o_nulo_e_a_ampla(conteudo or {}, identificador):
            consulta = consulta.filter(profile_id=identificador, modality_id__isnull=True)
    elif modalidade and (identificador := _identificador(modalidade)) is not None:
        consulta = consulta.filter(modality_id=identificador)
    texto = (busca or "").strip()
    if texto:
        # Quatro formas de procurar a mesma pessoa, porque quem confere tem uma delas em mãos: o
        # nome que leu, o protocolo que ela informou, o CPF de um documento, ou o e-mail de onde ela
        # escreveu (236, FR-13860).
        digitos = "".join(caractere for caractere in texto if caractere.isdigit())
        alcance = Q(nome__icontains=texto) | Q(protocolo__iexact=texto) | Q(email__icontains=texto)
        if digitos:
            alcance |= Q(cpf_normalizado__contains=digitos)
        consulta = consulta.filter(alcance)
    return consulta


def _contagens(edital, vigente, *, perfil=None):
    """Quantas, e de que tipo — por agregação, e sempre sobre o Edital inteiro.

    `perfil`, o do filtro, não muda número nenhum: só restringe as opções de concorrência às dele
    (225, FR-12762). A Modalidade é do Perfil, e a de outro devolveria sempre uma lista vazia.

    Uma consulta para os totais e uma por eixo de recorte. Contar em Python custaria materializar
    mil e quinhentas inscrições para produzir meia dúzia de inteiros.
    """
    conteudo = vigente.content if vigente is not None else {}
    perfis = conteudo.get("profiles") or []
    oferecidos = [p for p in perfis if str(p.get("id")) == str(perfil)] or perfis
    totais = Inscricao.objects.filter(edital=edital).aggregate(
        recebidas=Count("id", filter=Q(status=Inscricao.Status.SUBMETIDA)),
        rascunhos=Count("id", filter=Q(status=Inscricao.Status.RASCUNHO)),
        canceladas=Count("id", filter=Q(status=Inscricao.Status.CANCELADA)),
    )
    enviadas = Inscricao.objects.filter(edital=edital, status=Inscricao.Status.SUBMETIDA)

    def agrupar(campo):
        # Chave em texto: o banco devolve `UUID`, e o conteúdo publicado traz o identificador
        # como string. Comparar os dois sem normalizar não levanta erro — devolve zero para
        # tudo, que é o pior dos dois mundos: a tela conta, e conta errado.
        return {
            str(identificador): quantas
            for identificador, quantas in enviadas.values_list(campo)
            .annotate(quantas=Count("id"))
            .values_list(campo, "quantas")
            if identificador is not None
        }

    por_perfil = agrupar("profile_id")
    por_modalidade = agrupar("modality_id")
    # O nulo, por Perfil: é a ampla sem Modalidade, que a contagem por `modality_id` descartava
    # junto com o `None` (A-14.3; FR-067).
    nulas_por_perfil = {
        str(identificador): quantas
        for identificador, quantas in enviadas.filter(modality_id__isnull=True)
        .values_list("profile_id")
        .annotate(quantas=Count("id"))
        .values_list("profile_id", "quantas")
    }
    return {
        "total": totais["recebidas"],
        "total_rascunhos": totais["rascunhos"],
        "total_canceladas": totais["canceladas"],
        # O rótulo vem do conteúdo vigente, e a contagem do banco: um Perfil sem inscrição
        # aparece com zero, porque "ninguém se inscreveu para esta vaga" é resposta, não ausência.
        "por_perfil": [
            {
                "id": str(item.get("id")),
                "nome": item.get("name", ""),
                "quantas": por_perfil.get(str(item.get("id")), 0),
            }
            for item in perfis
        ],
        "por_modalidade": [
            opcao
            for oferecido in oferecidos
            for opcao in _opcoes_de_concorrencia(
                conteudo, oferecido, por_modalidade, nulas_por_perfil
            )
        ],
    }


def _opcoes_de_concorrencia(conteudo, perfil, por_modalidade, nulas_por_perfil):
    """As opções de concorrência do Perfil como o candidato as viu, a ampla sem Modalidade à frente.

    A mesma regra que nomeia a inscrição (`o_nulo_e_a_ampla`): onde o nulo é a ampla — no Perfil sem
    Modalidade, ou no que a oferece ao lado das cotas —, ele é contado e filtrável; onde é escolha
    por fazer, não vira opção.
    """
    identificador = str(perfil.get("id"))
    opcoes = [
        {
            "id": str(modalidade.get("id")),
            "nome": modalidade.get("name", ""),
            "perfil": perfil.get("name", ""),
            "quantas": por_modalidade.get(str(modalidade.get("id")), 0),
        }
        for modalidade in perfil.get("competitionModalities") or []
    ]
    if o_nulo_e_a_ampla(conteudo, identificador):
        ampla = {
            "id": f"{PREFIXO_DA_AMPLA}{identificador}",
            "nome": NOME_DA_AMPLA,
            "perfil": perfil.get("name", ""),
            "quantas": nulas_por_perfil.get(identificador, 0),
        }
        opcoes = [ampla, *opcoes]
    return opcoes


def _linhas(edital, inscricoes, *, vigente=None, coincidentes=None):
    """A linha de cada inscrição, com o que decide a conferência.

    A contagem de documentos é sobre os **obrigatórios aplicáveis àquela inscrição**, e não sobre
    o total do Edital: um candidato de ampla concorrência com dois de dois está completo, e exibir
    "2 de 3" por causa de um requisito que não é dele diria que falta algo que não falta.
    """
    if not inscricoes:
        return []
    if vigente is None:
        vigente = selectors.selecao_publica(edital_id=edital.id)
    # Só os documentos das inscrições desta página: sobre o Edital inteiro, o custo da tela
    # crescia com o certame em vez de com o que ela mostra.
    enviados = {}
    for documento in DocumentoSubmetido.objects.filter(
        inscricao__in=[inscricao.pk for inscricao in inscricoes]
    ):
        enviados.setdefault(documento.inscricao_id, set()).add(str(documento.requirement_id))
    if coincidentes is None:
        coincidentes = _cpfs_coincidentes(edital)
    # As listas exigidas das inscrições **enviadas** desta página, numa consulta só (044, FR-719,
    # R-006). O rascunho continua recalculando sobre a vigente: ele ainda não pediu nada a ninguém.
    # A cancelada também foi enviada, e a lista dela é a gravada no envio (190).
    enviadas = [inscricao for inscricao in inscricoes if inscricao.status in ENVIADAS]
    listas = listas_exigidas(enviadas, lambda inscricao: _conteudo_da_inscricao(inscricao, vigente))
    linhas = []
    for inscricao in inscricoes:
        # **A versão de cada inscrição, e não a vigente para todas.** Uma inscrição enviada
        # responde à versão que ela aceitou: usar a vigente faria Perfil, modalidade e contagem de
        # documentos mudarem retroativamente na lista a cada Retificação — o passado sendo
        # reescrito na tela de quem confere (princípio II).
        conteudo = _conteudo_da_inscricao(inscricao, vigente)
        perfil, modalidade = _nome_no_conteudo(conteudo, inscricao)
        if inscricao.pk in listas:
            obrigatorios = [
                str(veredito.requisito["id"])
                for veredito in listas[inscricao.pk].itens
                if veredito.situacao == OBRIGATORIO
            ]
        else:
            obrigatorios = [
                str(requisito["id"])
                for requisito in requisitos_da_inscricao(conteudo, inscricao)
                if requisito.get("required", True)
            ]
        recebidos = enviados.get(inscricao.id, set())
        linhas.append(
            {
                "id": inscricao.id,
                "protocolo": inscricao.protocolo,
                "candidato": inscricao.nome,
                "cpf": mascarar_cpf(inscricao.cpf),
                "perfil": perfil,
                "modalidade": modalidade,
                "situacao": inscricao.get_status_display(),
                "enviada": inscricao.status == Inscricao.Status.SUBMETIDA,
                "cancelada_em": (
                    inscricao.cancelamento.cancelada_em
                    if inscricao.status == Inscricao.Status.CANCELADA
                    else None
                ),
                "recebidos": len([item for item in obrigatorios if item in recebidos]),
                "esperados": len(obrigatorios),
                "quando": inscricao.submitted_at or inscricao.created_at,
                # Assinalado, e não apenas visível: a coluna mostra o CPF mascarado, e comparar
                # máscaras a olho numa listagem não é detecção (FR-065).
                "cpf_coincidente": (
                    str(inscricao.profile_id),
                    inscricao.cpf_normalizado,
                )
                in coincidentes,
            }
        )
    return linhas


def _cpfs_coincidentes(edital) -> set:
    """Os pares Perfil + CPF com mais de uma inscrição **enviada** neste Edital (FR-064, FR-065).

    O sistema não decide qual das duas vale — essa decisão é institucional, e a regra pertence à
    feature que for avaliar inscrições, junto com o estado, o contraditório e o ato que a
    acompanham. O que ele faz é não deixar a coincidência passar despercebida.

    Só as enviadas: a regra fala do ato de enviar, e rascunho alheio não marca ninguém. E por
    Perfil, porque concorrer a duas vagas distintas é legítimo — a Constituição o diz.
    """
    contagens = (
        Inscricao.objects.filter(edital=edital, status=Inscricao.Status.SUBMETIDA)
        .exclude(cpf_normalizado="")
        .values("profile_id", "cpf_normalizado")
        .annotate(quantas=Count("id"))
        .filter(quantas__gt=1)
    )
    return {(str(linha["profile_id"]), linha["cpf_normalizado"]) for linha in contagens}


def _conteudo_da_inscricao(inscricao, vigente):
    """O conteúdo sob o qual aquela inscrição existe.

    Enviada, é a versão aceita — congelada no ato. Em preenchimento, é a vigente, porque é a ela
    que o candidato ainda está respondendo.
    """
    return (inscricao.versao_aceita or vigente).content


def inscricao_para_consulta(*, actor, inscricao_id):
    """O detalhe, com cada documento **sob o requisito que ele atende** (FR-068).

    É a diferença entre o que este sistema entrega e uma pasta de arquivos: a lista é a dos
    requisitos, e o arquivo aparece dentro do seu. Requisito sem arquivo aparece como requisito
    sem arquivo, que é informação — não uma linha que some.
    """
    # `edital__processo`, e não só `edital`: a trilha da tela passa pelo Processo (085, D-003).
    inscricao = _inscricao_no_escopo(actor, inscricao_id, "edital__processo", "versao_aceita")
    versao = inscricao.versao_aceita or selectors.selecao_publica(edital_id=inscricao.edital_id)
    conteudo = versao.content
    perfil, modalidade = _nome_no_conteudo(conteudo, inscricao)
    bloco_do_requerimento = _requerimento_do_dossie(inscricao)
    enviados = {
        str(documento.requirement_id): documento
        for documento in DocumentoSubmetido.objects.filter(inscricao=inscricao)
    }
    # Enviada, a lista é a gravada no envio, com os três estados e a razão (044, FR-719). Em
    # rascunho, o que a versão vigente pede agora — nada foi pedido ainda.
    lista = lista_exigida(inscricao, conteudo) if inscricao.status in ENVIADAS else None
    vereditos = (
        lista.pedidos
        if lista is not None
        else [
            veredito
            for veredito in aplicabilidade(
                conteudo,
                profile_id=str(inscricao.profile_id),
                modality_id=None if inscricao.modality_id is None else str(inscricao.modality_id),
            )
            if veredito.situacao != NAO_SE_APLICA
        ]
    )
    documentos = [
        {
            "id": str(veredito.requisito["id"]),
            "nome": veredito.requisito.get("name", ""),
            "obrigatorio": veredito.situacao == OBRIGATORIO,
            "razao": razao_legivel(veredito, conteudo) if lista is not None else "",
            "enviado": enviados.get(str(veredito.requisito["id"])),
            # O tamanho legível acompanha o nome porque dois arquivos com o mesmo nome quase nunca
            # têm o mesmo tamanho; o resumo, que vem do próprio documento, decide quando têm.
            "tamanho": (
                None
                if enviados.get(str(veredito.requisito["id"])) is None
                else tamanho_legivel(enviados[str(veredito.requisito["id"])].tamanho)
            ),
        }
        for veredito in vereditos
    ]
    nao_se_aplicam = (
        []
        if lista is None
        else [
            {
                "nome": veredito.requisito.get("name", ""),
                "razao": razao_legivel(veredito, conteudo),
            }
            for veredito in lista.nao_se_aplicam
        ]
    )
    return {
        "inscricao": inscricao,
        # O ato da titular, quando houve (190, FR-9224): o dossiê diz quando e por quê, e continua
        # mostrando o que foi enviado — os documentos ficam guardados.
        "cancelamento": (
            inscricao.cancelamento if inscricao.status == Inscricao.Status.CANCELADA else None
        ),
        "perfil": perfil,
        "modalidade": modalidade,
        # O grupo que a pessoa **declarou** (204, FR-10809). O comprovado é decisão da Etapa, e
        # aparece no resultado dela.
        "grupo": grupos_de_prioridade.nome(conteudo, inscricao.grupo_id),
        # A quem já pode ver a inscrição, e só aqui (205, FR-10934): a mesa de avaliação, a lista e
        # a exportação não a mostram, porque nenhuma delas decide nada com isso.
        "onde_mora": residencia.em_palavras(inscricao),
        # O mesmo código impresso no comprovante do candidato: é comparando os dois que quem
        # confere recusa um papel alterado, sem ter de conferir linha por linha.
        "codigo_de_verificacao": (
            codigo_de_verificacao(inscricao, enviados.values()) if inscricao.protocolo else ""
        ),
        "cpf": mascarar_cpf(inscricao.cpf),
        # A conferência de identidade só existe para a enviada (180, FR-8312): rascunho não é ato, e
        # o que ele mostraria é o cadastro de agora, e não o que a pessoa declarou num envio. Chave
        # própria pela mesma razão de `enviado_o_requerimento`, abaixo.
        "conferivel": inscricao.status == Inscricao.Status.SUBMETIDA,
        "tamanho_do_motivo": TAMANHO_DO_MOTIVO,
        "versao": versao,
        "documentos": documentos,
        "nao_se_aplicam": nao_se_aplicam,
        "lista_reconstruida": lista is not None and lista.reconstruida,
        # **O Requerimento de Matrícula, sob a mesma permissão e na mesma tela** (029, `US4`).
        # `None` quando o certame não coleta, e o dossiê não desenha bloco nenhum.
        #
        # **O import é tardio, e a razão é o sentido da dependência.** `requerimentos` conhece
        # `inscricoes` — o requerimento aponta a Inscrição —, e importá-lo no topo daqui fecharia o
        # ciclo no carregamento dos módulos. É o mesmo recurso que `submissao.py` usa, e pela mesma
        # razão.
        "requerimento": bloco_do_requerimento,
        # Chave própria porque `{% if requerimento.enviado %}` no template silencia quando a chave
        # some numa renomeação — e o bloco passaria a dizer *"em preenchimento"* sobre um
        # requerimento enviado, sem que nada acusasse.
        "enviado_o_requerimento": bool(bloco_do_requerimento and bloco_do_requerimento["enviado"]),
    }


def identidade_para_conferencia(*, actor, inscricao_id, motivo, correlation_id=""):
    """O CPF completo e a data de nascimento de uma inscrição enviada, por ato com motivo (180).

    É a D-002: o único lugar da gestão em que os dois aparecem inteiros. Não é leitura: é ato, e
    fica na trilha com quem conferiu e por quê. **A trilha recebe o motivo e o protocolo, e nunca o
    CPF nem a data** (FR-8316) — o registro diz que alguém viu, e não o que viu.

    **A porta é a do detalhe** (FR-8317): `_inscricao_no_escopo`, a mesma de
    `inscricao_para_consulta`. Quem não abre o dossiê não chega aqui por endereço montado à mão, e
    recebe a mesma resposta que receberia lá.

    **Os valores são os da inscrição, e não os do cadastro.** O que a pessoa declarou no envio é o
    que está congelado no ato; o cadastro pode ter sido corrigido depois por ato institucional. A
    enviada antes da `180` não tem data, e devolve `None` — a tela diz que não foi informada, em vez
    de buscar a do cadastro e apresentá-la como se fosse daquele envio (FR-8304).

    **O motivo é conferido antes de qualquer leitura do que será revelado** (FR-8315), e o registro
    é gravado na mesma transação que devolve os valores: sem registro não há revelação (SC-2906).
    """
    inscricao = _inscricao_no_escopo(actor, inscricao_id, "edital__processo")
    if inscricao.status != Inscricao.Status.SUBMETIDA:
        # Rascunho não tem o que conferir. Inexistente, e não recusa explicada: a tela do rascunho
        # não oferece a ação, e quem chega aqui montou o endereço.
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    # Espaços e quebras de linha viram um espaço só: o motivo é uma linha na trilha, e "só espaços"
    # é motivo nenhum.
    texto = " ".join((motivo or "").split())[:TAMANHO_DO_MOTIVO].strip()
    if not texto:
        raise DomainError(
            "reason_required", "Escreva o motivo da conferência.", 422, campo="motivo"
        )
    with command_context() as agora:
        record_event(
            actor=actor,
            permission=CONSULTAR,
            operation=CONFERIR_IDENTIDADE,
            aggregate=inscricao,
            now=agora,
            correlation_id=correlation_id,
            # O protocolo vai na frase porque a tela da trilha mostra o tipo do agregado, e não o
            # identificador: sem ele, "qual inscrição" (FR-8316) estaria no banco e não na tela.
            reason=f"Conferência de identidade da inscrição {inscricao.protocolo}: {texto}",
            new_state="",
            new_revision=None,
        )
    return {
        "inscricao": inscricao,
        "nomes": inscricao.os_dois_nomes,
        "cpf": formatar_cpf(inscricao.cpf),
        "data_nascimento": inscricao.data_nascimento,
        "motivo": texto,
        "conferida_em": agora,
        "conferida_por": actor.subject,
    }


def _requerimento_do_dossie(inscricao):
    from processo_seletivo.requerimentos.application.selectors import para_o_dossie

    return para_o_dossie(inscricao)


def documento_para_consulta(*, actor, inscricao_id, requirement_id):
    """O documento que a equipe abre, conferido antes de sair um byte."""
    inscricao = _inscricao_no_escopo(actor, inscricao_id)
    documento = DocumentoSubmetido.objects.filter(
        inscricao=inscricao, requirement_id=requirement_id
    ).first()
    if documento is None:
        raise DomainError("not_found", "Recurso não encontrado.", 404)
    return documento
