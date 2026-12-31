import hashlib

from django.db.models import F
from django.utils import timezone

from processo_seletivo.auditoria.application import record_event
from processo_seletivo.editais.domain.validation import (
    ATO_DE_RETIFICACAO,
    EXTRACAO_INVIAVEL_NA_RETIFICACAO,
    OUTRO_CONCURSO_NO_TEXTO_NA_RETIFICACAO,
    Severity,
    ValidationFinding,
    blocking_findings,
    validate_for_publication,
)
from processo_seletivo.processos.domain.finalizacao import (
    ensure_edital_accepts_changes,
    ensure_processo_accepts_changes,
)
from processo_seletivo.processos.models import Edital
from processo_seletivo.publicacoes.application.contexto_do_ato import contexto_do_ato
from processo_seletivo.publicacoes.application.publish_edital import congelar_artefatos
from processo_seletivo.publicacoes.domain.changes import (
    AcrescimoPosicionado,
    CampoNaoRetificavel,
    ChaveNaoEncontrada,
    ColecaoAtomica,
    ColecaoDescaracterizada,
    EnderecamentoPosicional,
    EntidadeSemChave,
    IdentidadeImplicita,
    IdentidadeNaoEnderecavel,
    SeletorInvalido,
    apply_changes,
    recusar_troca_de_campo_nao_retificavel,
)
from processo_seletivo.publicacoes.domain.conflicts import (
    DUPLICATE_KEY,
    HASH_MISMATCH,
    KEY_NOT_FOUND,
    TARGET_PRESENT,
    content_conflicts,
    derive_preconditions,
    duplicate_keys,
)
from processo_seletivo.publicacoes.domain.consolidation import consolidate
from processo_seletivo.publicacoes.domain.elevacao import elevar, elevar_alteracoes
from processo_seletivo.publicacoes.infrastructure.pdf import (
    Consolidacao,
    render_edital_pdf,
)
from processo_seletivo.publicacoes.models import DocumentoPublicado, Publicacao
from processo_seletivo.publicacoes.models_retificacao import (
    AlteracaoNormativa,
    ProvenienciaConteudo,
    Retificacao,
    VersaoConsolidada,
)
from processo_seletivo.seguranca.application.authorization import require_permission
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.application.commands import command_context
from processo_seletivo.shared.canonical import SCHEMA_VERSION, canonical_bytes, canonical_sha256
from processo_seletivo.shared.concurrency import compare_and_swap
from processo_seletivo.shared.idempotency import finish as finish_idempotency
from processo_seletivo.shared.idempotency import reserve
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.sorteios.application import conferencia
from processo_seletivo.sorteios.domain import conferencia as dominio_da_conferencia


def _retificacao(actor, retificacao_id):
    try:
        item = (
            Retificacao.objects.select_for_update()
            .select_related("edital__processo")
            .get(pk=retificacao_id, edital__institution_scope=actor.institution_scope)
        )
    except Retificacao.DoesNotExist as exc:
        raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
    ensure_processo_accepts_changes(item.edital.processo)
    # **O Edital também, e aqui** (A-09, auditoria de prontidão de 31/10). Só o Processo era
    # conferido, e uma Retificação homologada antes do encerramento se publicava depois dele: o
    # Edital em estado final ganhava versão normativa nova (103, *Edge Cases*). Conferir aqui, e
    # não em cada ato, é o que põe a conferência sob a trava: o `FOR UPDATE` acima não leva `OF`, e
    # no PostgreSQL tranca também a linha do Edital que o `select_related` junta — a mesma que o
    # encerramento tranca. Se ele confirmou antes, a linha relida já diz o estado final; se vem
    # depois, espera este ato terminar.
    ensure_edital_accepts_changes(item.edital)
    return item


def _changes_payload(retificacao):
    """As Alterações gravadas, na forma canônica vigente.

    **Único lugar que carrega alteração do banco**, e é chamado tanto por `_acts` — a consolidação
    — quanto pela publicação. Elevar aqui cobre as duas de uma vez, e é o que impede que um ato v4
    que acrescentou Etapa reintroduza essa Etapa fora de forma quando for reaplicado (012, T-001).
    """
    return elevar_alteracoes(
        [
            {
                "targetPath": item.target_path,
                "operation": item.operation,
                "newValue": item.new_value,
                "expectedPreviousHash": item.expected_previous_hash,
            }
            for item in retificacao.alteracoes.all()
        ]
    )


# Endereçar por posição só faz sentido recusar na elaboração: impede o ato instável de nascer,
# e nenhum ato já elaborado pode conter essa forma (FR-007).
POSITIONAL_REFUSED = "positional_addressing_refused"

CONFLICT_MESSAGES = {
    KEY_NOT_FOUND: (
        "O item normativo endereçado em {paths} não existe no conteúdo sobre o qual esta "
        "Retificação passaria a valer: outra Retificação publicada no intervalo o removeu. "
        "Refaça a Retificação sobre a versão consolidada atual."
    ),
    DUPLICATE_KEY: (
        "A composição deixaria mais de um item com o mesmo identificador em: {paths}. "
        "Refaça a Retificação sobre a versão consolidada atual."
    ),
    HASH_MISMATCH: (
        "O conteúdo anterior informado não corresponde ao vigente em: {paths}. "
        "Refaça a Retificação sobre a versão consolidada atual."
    ),
    TARGET_PRESENT: (
        "A operação ADD pressupõe caminho ausente, mas já há conteúdo vigente em: {paths}. "
        "Use REPLACE sobre a versão consolidada atual."
    ),
}


def _reject_stale_changes(content, changes):
    """Rejeita alterações cuja precondição de conteúdo já não se verifica (FR-036)."""
    conflicts = content_conflicts(content, changes)
    for code in (KEY_NOT_FOUND, DUPLICATE_KEY, HASH_MISMATCH, TARGET_PRESENT):
        paths = conflicts.get(code)
        if paths:
            raise DomainError(code, CONFLICT_MESSAGES[code].format(paths=", ".join(paths)), 409)


def _reject_changes_before_the_base(edital, base, changes, vigencia, *, now):
    """A mesma recusa, dita com a causa quando a base ainda não vigora (225, FR-12731).

    A Retificação se compõe sobre a última versão publicada, mesmo que ela só passe a valer depois.
    Vigorando antes dela, o ato declararia substituir um valor que não está em vigor, e a publicação
    sempre recusou — mas só depois de três pessoas, e mandando refazer sobre a versão que o causou.
    **A regra é a de `_reject_stale_changes`**; o que muda é quando se pergunta e o que se responde.

    Sem vigência declarada, a elaboração não recusa: publicada depois daquela data, ela vale. Quem
    avisa é a tela.
    """
    if vigencia is None or vigencia >= base.valid_from or base.valid_from <= now:
        return
    conflicts = content_conflicts(_content_in_force(edital, vigencia), changes)
    if conflicts:
        inicio = base.valid_from.astimezone(ZONA).strftime("%d/%m/%Y às %Hh%M")
        paths = ", ".join(sorted({path for paths in conflicts.values() for path in paths}))
        raise DomainError(
            next(iter(conflicts)),
            "Esta Retificação passaria a valer antes de outra, já publicada, que vigora a partir "
            f"de {inicio}, e as duas mudam o mesmo conteúdo: {paths}. Declare vigência a partir "
            "dessa data, publique-a depois dela, ou retire esses campos.",
            409,
        )


MISSING_PRECONDITION = "precondition_missing"


def _reject_changes_without_content_precondition(changes):
    """`REPLACE` e `REMOVE` não são publicáveis sem hash do conteúdo que substituem ou apagam.

    O caminho por chave garante que o ato ainda fala da mesma entidade; ele não diz nada sobre o
    conteúdo dela. Sem o hash, duas Retificações que alterem o mesmo campo do mesmo Perfil
    passariam as duas, e a segunda sobrescreveria a primeira em silêncio — que é o caso original
    da FR-036, e a razão de a precondição por hash não ter saído junto com a âncora (FR-014).

    Alcança qualquer linha que chegue por fora da elaboração. Recusar é o comportamento seguro:
    devolver e reenviar o rascunho sobre a versão vigente reconstrói a precondição.
    """
    orphans = [
        change["targetPath"]
        for change in changes
        if change["operation"] in {"REPLACE", "REMOVE"} and not change.get("expectedPreviousHash")
    ]
    if orphans:
        raise DomainError(
            MISSING_PRECONDITION,
            "Esta Retificação não declara o conteúdo anterior de: "
            f"{', '.join(orphans)}, e não pode ser publicada sem ele. Devolva-a para elaboração "
            "e reenvie o rascunho sobre a versão consolidada atual.",
            409,
        )


# A ordem importa: `ChaveNaoEncontrada` é um `CaminhoInexistente`, e a específica precisa ser
# reconhecida antes da genérica. `invalid_change` recebe o que é erro de forma do caminho —
# seletor malformado, coleção atômica item a item, acréscimo em posição, entidade sem chave e as
# duas violações de identidade —, porque o contrato declara três códigos novos e não nove.
RECUSAS_DE_CAMINHO = (
    (EnderecamentoPosicional, POSITIONAL_REFUSED, 422),
    (ChaveNaoEncontrada, KEY_NOT_FOUND, 409),
    (SeletorInvalido, "invalid_change", 422),
    (ColecaoAtomica, "invalid_change", 422),
    (CampoNaoRetificavel, "invalid_change", 422),
    (AcrescimoPosicionado, "invalid_change", 422),
    (EntidadeSemChave, "invalid_change", 422),
    (IdentidadeNaoEnderecavel, "invalid_change", 422),
    (IdentidadeImplicita, "invalid_change", 422),
    (ColecaoDescaracterizada, "invalid_change", 422),
)


def _recusa_de_caminho(exc):
    """Traduz a recusa do domínio no código do contrato.

    A mensagem do domínio é preservada porque é ela que nomeia o caminho envolvido (FR-010).
    """
    for tipo, code, status in RECUSAS_DE_CAMINHO:
        if isinstance(exc, tipo):
            return DomainError(code, str(exc), status)
    return DomainError("invalid_change", str(exc), 422)


def _no_effective_change():
    return DomainError(
        "no_effective_change",
        "A Retificação não altera o conteúdo normativo do Edital.",
        422,
    )


def _apply_declared_changes(edital, base, changes, *, vigencia=None):
    """Aplica sobre a base declarada e exige efeito prático (FR-026) e precondições (FR-036)."""
    try:
        content, _ = apply_changes(base, changes, publication_id="draft")
    except ValueError as exc:
        raise _recusa_de_caminho(exc) from exc
    _recusar_o_que_o_ato_acrescenta(edital, base, content)
    _recusar_grupos_com_vigencia_marcada(base, content, vigencia)
    _reject_stale_changes(base, changes)
    # Depois das precondições: o Perfil acrescentado com a chave de outro é item repetido, e
    # compará-lo ao que já existia diria "trocou o código" de quem quis acrescentar (225).
    _recusar_troca_pelo_objeto_inteiro(base, content)
    # Depois das precondições, porque quando as duas valem a precondição é mais acionável: ela diz
    # "outra pessoa publicou no intervalo", enquanto esta diz "o que você mandou está incompleto".
    # Antes do efeito prático, porque "não muda nada" é queixa mais fraca que "deixaria um Perfil
    # sem denominação" (FR-002).
    _assert_well_formed(
        content, "O conteúdo que esta Retificação produz", topologia_publicada(edital)
    )
    if canonical_sha256(content) == canonical_sha256(base):
        raise _no_effective_change()
    return content


def conferir_alteracoes(edital, base, changes, *, vigencia=None, now=None):
    """Tudo o que criar e editar recusam pelo conteúdo do ato, sem gravar nada (123, FR-3940).

    **Uma porta só para os três**: a criação, a edição e "Ver o que vai mudar". A tela diz o que a
    criação diria porque é a mesma função, e a guarda que alguém acrescentar vale nas duas. Devolve
    o conteúdo da base e as Alterações como vão ser gravadas.
    """
    alteracoes = elevar_alteracoes(changes)
    conteudo = conteudo_base(base)
    _apply_declared_changes(edital, conteudo, alteracoes, vigencia=vigencia)
    com_precondicao = [
        {**alteracao, "expectedPreviousHash": precondicao}
        for alteracao, precondicao in zip(
            alteracoes, derive_preconditions(conteudo, alteracoes), strict=True
        )
    ]
    _reject_changes_before_the_base(
        edital, base, com_precondicao, vigencia, now=now or timezone.now()
    )
    return conteudo, alteracoes


def _recusar_troca_pelo_objeto_inteiro(base, content):
    """O campo que não se retifica não muda nem pela substituição do objeto que o contém (RC-130).

    Mora no ato, com as guardas do que o ato acrescenta, e pela mesma razão: `apply_changes` também
    reproduz atos já publicados, e a guarda lá recusaria a história. Roda na elaboração, na edição
    e na publicação — a tela nunca a alcança, porque só monta o objeto inteiro quando ele está
    ausente, e nascer não é trocar.
    """
    try:
        recusar_troca_de_campo_nao_retificavel(base, content)
    except ValueError as exc:
        raise _recusa_de_caminho(exc) from exc


def _recusar_o_que_o_ato_acrescenta(edital, base, content, *, vigencia=None):
    """O que este ato faz nascer ou acrescenta vale o que a composição exigiria (048).

    **Mora no ato, e não em `apply_changes`**, que também reproduz atos já publicados em
    `consolidate`: uma guarda lá julgaria atos que foram válidos quando praticados. Aqui ela alcança
    só a Retificação que está sendo elaborada ou publicada — e por isso roda nas duas, porque entre
    uma e outra o mundo muda.
    """
    # A janela recursal que nasce não é mais julgada aqui (209, FR-11313): nasce com qualquer das
    # duas respostas, e quem cobra que ela exista é a conferência do ato.
    _recusar_corte_sobre_etapa_com_resultado(edital, base, content)
    _recusar_alcance_estreitado_sobre_atribuicao(edital, base, content)
    _recusar_efeito_mudado_apos_desfavoravel(edital, base, content)
    _recusar_colegiada_sem_regra(base, content)
    _recusar_deliberacao_mudada_apos_resultado(edital, base, content)
    _recusar_reducao_abaixo_das_conclusoes(edital, base, content)
    _recusar_video_sem_protocolo(base, content)
    _recusar_video_retirado_apos_recebido(edital, base, content)
    _recusar_mudanca_de_regime_com_ato_dependente(edital, base, content)
    _recusar_mudanca_da_validade(edital, base, content, vigencia=vigencia)
    _recusar_grupos_mudados_apos_envio(edital, base, content)
    _recusar_comprovacao_mudada_apos_resultado(edital, base, content)
    _recusar_criterio_que_a_composicao_recusaria(base, content)
    _recusar_modalidade_que_a_composicao_recusaria(base, content)
    _recusar_valor_em_campo_sem_leitor(base, content)
    _recusar_contato_apagado(base, content)


def _recusar_contato_apagado(base, content):
    """O e-mail de contato declarado se troca, e não se apaga (238, FR-14025).

    Sem ele, o item sairia do documento e as respostas iriam a quem ninguém escolheu. O Edital que
    nunca o declarou não é alcançado: retifica o que quiser e continua sem declarar.
    """
    from processo_seletivo.editais.domain import contato

    if contato.do_conteudo(base).declarado and not contato.do_conteudo(content).declarado:
        raise DomainError(
            "contact_email_removed",
            "O e-mail de contato do Edital não pode ser apagado. Informe o novo endereço.",
            422,
        )


def _lista_de_grupos(conteudo):
    """As identidades dos grupos, na ordem de prioridade."""
    from processo_seletivo.editais.domain import grupos

    return [str(grupo.get("id")) for grupo in grupos.do_edital(conteudo)]


def _etapas_da_comprovacao(conteudo):
    return {
        identidade
        for identidade, etapa in _etapas_por_id(conteudo).items()
        if etapa.get("provesPriorityGroup") is True
    }


def _recusar_grupos_com_vigencia_marcada(base, content, vigencia):
    """A lista de grupos e a Etapa da comprovação mudam na publicação, e não depois (204, FR-10806).

    As duas guardas abaixo perguntam se **já** há inscrição enviada, ou Resultado. Com vigência
    marcada para depois, a resposta valeria só até a publicação: no intervalo o Edital em vigor
    continua oferecendo os grupos antigos, alguém envia por um deles, e na vigência a escolha dessa
    pessoa apontaria um grupo que não existe mais — a ordem a poria atrás de todos.
    """
    if vigencia is None:
        return
    if _lista_de_grupos(base) == _lista_de_grupos(content) and (
        _etapas_da_comprovacao(base) == _etapas_da_comprovacao(content)
    ):
        return
    raise DomainError(
        "priority_groups_change_with_scheduled_effect",
        "A mudança na lista de grupos de prioridade, ou na Etapa em que o grupo se comprova, vale "
        "a partir da publicação. Deixe a vigência em branco, ou separe essa mudança em outra "
        "Retificação.",
        422,
    )


def _recusar_grupos_mudados_apos_envio(edital, base, content):
    """A lista de grupos não muda depois da primeira inscrição enviada (204, FR-10806).

    Cada inscrição enviada escolheu entre os grupos que leu: tirar um deixaria a escolha apontando
    nada, acrescentar um ofereceria a quem se inscrevesse depois o que os primeiros não tiveram, e
    reordenar mudaria quem vem antes de quem sem que ninguém escolhesse de novo. **Nome e definição
    continuam corrigíveis**: a correção não muda em que grupo a pessoa está.

    Compara a sequência de identidades na ordem de prioridade, e não os números das posições: trocar
    1, 2, 3 por 1, 3, 5 não muda a ordem de ninguém. Roda sob o bloqueio que o envio também toma.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    if _lista_de_grupos(base) == _lista_de_grupos(content):
        return
    if Inscricao.objects.filter(edital=edital).exclude(status=Inscricao.Status.RASCUNHO).exists():
        raise DomainError(
            "priority_groups_changed_after_submission",
            "Há inscrição enviada neste Edital: os grupos podem ter nome e definição corrigidos, "
            "mas não podem ser acrescentados, retirados nem reordenados.",
            422,
        )


def _recusar_comprovacao_mudada_apos_resultado(edital, base, content):
    """A Etapa da comprovação do grupo não muda depois do primeiro Resultado dela (204, T-009).

    O Resultado da Etapa marcada diz qual grupo a documentação comprova, e o nulo dele diz "o
    declarado". Marcar uma Etapa já consolidada faria todos os Resultados dela afirmarem uma
    comprovação que ninguém conferiu; desmarcar apagaria o efeito dos rebaixamentos já registrados.
    """
    from processo_seletivo.resultados.application.selectors import ha_resultado_em

    antes, depois = _etapas_por_id(base), _etapas_por_id(content)
    for identidade in antes.keys() | depois.keys():
        era = (antes.get(identidade) or {}).get("provesPriorityGroup") is True
        passa_a_ser = (depois.get(identidade) or {}).get("provesPriorityGroup") is True
        if era == passa_a_ser or not ha_resultado_em(edital=edital, etapa_id=identidade):
            continue
        nome = (depois.get(identidade) or antes.get(identidade) or {}).get("name") or ""
        raise DomainError(
            "group_proof_stage_changed_after_result",
            f"A Etapa «{nome}» já tem Resultado registrado: ela não pode passar a ser, nem deixar "
            "de ser, a Etapa em que o grupo se comprova.",
            422,
        )


def _recusar_valor_em_campo_sem_leitor(base, content):
    """O Perfil que o ato acrescenta não traz valor no campo que ninguém lê (227, FR-12925).

    É a recusa da composição. O Perfil que já existia passa com o que publicou: o ato não toca nele.
    """
    from processo_seletivo.editais.domain.reaproveitamento import CAMPOS_SEM_TELA

    antes = {str(perfil.get("id")) for perfil in base.get("profiles") or []}
    for perfil in content.get("profiles") or []:
        if str(perfil.get("id")) in antes:
            continue
        for campo in CAMPOS_SEM_TELA:
            if perfil.get(campo):
                raise DomainError(
                    "added_entity_invalid",
                    f"Perfil acrescentado '{perfil.get('code') or perfil.get('id')}': "
                    f"o campo {campo} não recebe mais valor.",
                    422,
                )


def _recusar_modalidade_que_a_composicao_recusaria(base, content):
    """A Modalidade que o ato acrescenta vale o que a composição exigiria dela (048, FR-778).

    Pela mesma razão do critério, logo abaixo: a tela confere ao conferir, e esta é a mesma função
    no ato. Antes dela a API publicava Modalidade só com `id` e `code`. **Só a acrescentada**.
    """
    from processo_seletivo.editais.domain.perfis import ProfileValidationError, validar_modalidade

    antes = {
        str(modalidade.get("id"))
        for perfil in base.get("profiles") or []
        for modalidade in perfil.get("competitionModalities") or []
    }
    for perfil in content.get("profiles") or []:
        modalidades = perfil.get("competitionModalities") or []
        for modalidade in modalidades:
            if str(modalidade.get("id")) in antes:
                continue
            outros = {m.get("code") for m in modalidades if m.get("id") != modalidade.get("id")}
            try:
                validar_modalidade(modalidade, codigos_do_perfil=outros)
            except ProfileValidationError as exc:
                raise DomainError(
                    "added_entity_invalid",
                    f"Modalidade acrescentada ao Perfil '{perfil.get('code') or perfil.get('id')}'"
                    f": {exc}",
                    422,
                ) from exc


def _recusar_criterio_que_a_composicao_recusaria(base, content):
    """O critério que o ato acrescenta vale o que a composição exigiria dele (048, FR-793).

    A tela já o confere ao conferir; esta é a mesma função, no ato, para a confirmação, a publicação
    e a API. **Só o acrescentado** — identidade presente depois e ausente antes —, e nunca o
    conteúdo inteiro: julgar o acervo pela regra de hoje o tornaria irretificável em qualquer campo.
    """
    from processo_seletivo.editais.domain.perfis import ProfileValidationError, validar_criterio

    antes = {
        str(criterio.get("id"))
        for marco in _marcos(base).values()
        for criterio in marco.get("tiebreakers") or []
    }
    for marco in _marcos(content).values():
        criterios = marco.get("tiebreakers") or []
        for criterio in criterios:
            if str(criterio.get("id")) in antes:
                continue
            outras = {c.get("order") for c in criterios if c.get("id") != criterio.get("id")}
            try:
                validar_criterio(criterio, ordens_do_marco=outras)
            except ProfileValidationError as exc:
                raise DomainError(
                    "added_entity_invalid",
                    f"Critério de desempate acrescentado ao marco "
                    f"'{marco.get('name') or marco.get('code')}': {exc}",
                    422,
                ) from exc


def _marcos(conteudo):
    """Cada marco do conteúdo, pela identidade do Perfil e do marco."""
    return {
        (perfil.get("id"), marco.get("id")): marco
        for perfil in conteudo.get("profiles") or []
        for marco in perfil.get("classificationMilestones") or []
    }


def _recusar_corte_sobre_etapa_com_resultado(edital, base, content):
    """A regra de corte não nasce governando Etapa que já foi avaliada (048, FR-789).

    É a razão que o contrato já dá para não retificar `cutRule/governedStage` — *"corrigi-lo depois
    de o corte ter sido aplicado moveria, em silêncio, quem continua"* — aplicada ao nascimento: a
    regra nascida sobre uma Etapa com Resultado, quando o corte fosse emitido, tiraria dela quem já
    foi avaliado. Regra que não governa Etapa não tem esse efeito, e passa.

    **Consulta `resultados`, e por importação local**: `resultados/models.py` importa
    `publicacoes.models_retificacao`, e a importação no topo faria ciclo. O seletor é o que já lê
    pela vigência — uma leitura nova por `ResultadoEtapa.objects` reprovaria o guarda de quem lê
    fora dela, e toda cadeia de Resultado tem raiz vigente.
    """
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.resultados.application.selectors import ha_resultado_em

    antes = _marcos(base)
    nomes = {str(etapa.get("id")): etapa.get("name", "") for etapa in content.get("stages") or []}
    for chave, marco in _marcos(content).items():
        regra = marco.get("cutRule")
        if chave not in antes or antes[chave].get("cutRule") or not isinstance(regra, dict):
            continue
        etapa = faixa.etapa_governada(regra)
        if etapa and ha_resultado_em(edital=edital, etapa_id=etapa):
            raise DomainError(
                "cut_rule_born_over_evaluated_stage",
                f"O marco '{marco.get('name') or marco.get('code')}' passaria a cortar, e a "
                f"Etapa '{nomes.get(etapa, etapa)}', que o corte governaria, já tem Resultado "
                "registrado: o corte excluiria dela quem já foi avaliado. Declare a regra sem "
                "governar Etapa, ou governando uma Etapa ainda sem Resultado.",
                422,
            )


def _recusar_alcance_estreitado_sobre_atribuicao(edital, base, content):
    """O alcance não se estreita sobre inscrição já atribuída ou avaliada (163, FR-6980, D-006).

    É a razão da regra de corte que nasce sobre Etapa com Resultado, logo acima, aplicada ao
    alcance: estreitar tiraria da Etapa um ato praticado sob a norma publicada. **Ampliar passa**
    — só acrescenta pendentes (FR-6979) —, e estreitar sem nenhuma Atribuição também. A Atribuição
    aberta se remove antes, pela distribuição, com motivo; a concluída e o Resultado não se removem,
    e por isso depois deles o estreitamento fica impossível. Foi a decisão do usuário no clarify de
    13/11: recusar, e não encerrar em silêncio o trabalho da comissão.

    Roda na elaboração, na edição e na publicação, sob o bloqueio do Edital que a distribuição
    também toma: ou a Atribuição entra antes e a publicação é recusada, ou a Retificação é publicada
    antes e a distribuição já lê o alcance novo — nunca as duas.
    """
    from django.db.models import Exists, OuterRef, Q

    from processo_seletivo.avaliacoes.models import Atribuicao
    from processo_seletivo.editais.domain import alcance
    from processo_seletivo.inscricoes.models import Inscricao
    from processo_seletivo.resultados.models import ResultadoEtapa

    antes = {
        str(etapa.get("id")): etapa for etapa in base.get("stages") or [] if isinstance(etapa, dict)
    }
    for etapa in content.get("stages") or []:
        if not isinstance(etapa, dict) or str(etapa.get("id")) not in antes:
            continue
        anterior = antes[str(etapa.get("id"))]
        depois = alcance.modalidades_alcancadas(content, etapa)
        if depois is None:
            continue
        era = alcance.modalidades_alcancadas(base, anterior)
        if era is None:
            saem = ~Q(modality_id__in=list(depois)) | Q(modality_id__isnull=True)
            codigos = "que ela deixa de alcançar"
        else:
            perdidas = era - depois
            if not perdidas:
                continue
            saem = Q(modality_id__in=list(perdidas))
            perdidos = sorted((alcance.codigos(anterior) or set()) - alcance.codigos(etapa))
            codigos = ", ".join(f"«{codigo}»" for codigo in perdidos) or "que ela deixa de alcançar"
        etapa_id = etapa.get("id")
        quantas = (
            Inscricao.objects.filter(edital=edital, status=Inscricao.Status.SUBMETIDA)
            .filter(saem)
            .filter(
                Exists(
                    Atribuicao.objects.filter(
                        inscricao_id=OuterRef("pk"), etapa_id=etapa_id, ativo=True
                    )
                )
                | Exists(
                    ResultadoEtapa.vigentes.filter(inscricao_id=OuterRef("pk"), etapa_id=etapa_id)
                )
            )
            .count()
        )
        if quantas:
            quem = (
                "1 inscrição dessas Modalidades já tem"
                if quantas == 1
                else f"{quantas} inscrições dessas Modalidades já têm"
            )
            raise DomainError(
                "stage_scope_narrowed_over_assigned",
                f"A Retificação tiraria do alcance da Etapa «{etapa.get('name') or ''}» as "
                f"Modalidades {codigos}, e {quem} Atribuição ou Resultado nessa Etapa. Remova "
                "antes as Atribuições abertas, pela distribuição; inscrição com avaliação "
                "concluída ou Resultado não sai do alcance.",
                422,
            )


def _recusar_efeito_mudado_apos_desfavoravel(edital, base, content):
    """O efeito do desfecho não muda depois do primeiro Resultado desfavorável (164, FR-7020).

    Depois de aplicado, o efeito decidiu a vida de alguém: trocá-lo daria a dois candidatos com o
    mesmo desfecho efeitos diferentes, e o Resultado já consolidado não se reescreve. **O
    impedimento é histórico** (D-008): conta o superado também, porque o desfavorável superado por
    recurso foi praticado sob aquele efeito — o recurso foi julgado contra ele. Se o impedimento
    caísse quando todos fossem superados, o fato de alguém ter recorrido decidiria quando a regra
    pode mudar. A contagem mora no seletor do histórico (`desfavoraveis_registrados`), que é onde a
    varredura de vigência admite ver o superado.

    Compara o efeito **resolvido** (`resultados/domain/efeito.py`), e não o campo cru: devolver a
    Etapa a todas as inscrições, ou torná-la não eliminatória, muda o efeito tanto quanto trocar a
    opção, e o nulo do acervo já é "elimina". Roda na elaboração e na publicação, sob o bloqueio do
    Processo que a consolidação e a Ocorrência também tomam (FR-7022).
    """
    from processo_seletivo.resultados.application.selectors import desfavoraveis_registrados
    from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho

    antes = {
        str(etapa.get("id")): etapa for etapa in base.get("stages") or [] if isinstance(etapa, dict)
    }
    for etapa in content.get("stages") or []:
        if not isinstance(etapa, dict) or str(etapa.get("id")) not in antes:
            continue
        anterior = antes[str(etapa.get("id"))]
        mudou = (
            efeito_do_desfecho.efeito_desfavoravel(anterior),
            efeito_do_desfecho.efeito_da_ausencia(anterior),
        ) != (
            efeito_do_desfecho.efeito_desfavoravel(etapa),
            efeito_do_desfecho.efeito_da_ausencia(etapa),
        )
        if not mudou:
            continue
        quantos = desfavoraveis_registrados(edital=edital, etapa_id=etapa.get("id"))
        if quantos:
            registrados = (
                "1 resultado desfavorável"
                if quantos == 1
                else f"{quantos} resultados desfavoráveis"
            )
            raise DomainError(
                "stage_effect_changed_after_unfavorable",
                f"A Retificação mudaria o efeito do desfecho da Etapa «{etapa.get('name') or ''}», "
                f"que já registrou {registrados}, contando os superados por recurso. O efeito "
                "aplicado a alguém não muda mais nesta Etapa.",
                422,
            )


def _etapas_por_id(conteudo):
    return {
        str(etapa.get("id")): etapa
        for etapa in (conteudo or {}).get("stages") or []
        if isinstance(etapa, dict)
    }


def _recusar_colegiada_sem_regra(base, content):
    """A Etapa que o ato compõe ou recompõe como colegiada precisa declarar a regra (165, FR-7051).

    **Só a que o ato toca** (research T-003): Etapa nova, ou com a forma, o número de avaliações ou
    a própria regra mudados. A Etapa colegiada do acervo, que nunca declarou regra, não trava toda
    Retificação do Edital — nem a de um prazo — à espera de uma escolha que é da CPVA; ela continua
    impedida na consolidação, como era, até um ato declarar a regra.
    """
    from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas
    from processo_seletivo.resultados.domain import deliberacao

    antes = _etapas_por_id(base)
    for etapa in (content or {}).get("stages") or []:
        if not isinstance(etapa, dict) or not deliberacao.decisoria_com_varias(etapa):
            continue
        if etapa.get("deliberationRule") is not None:
            continue
        anterior = antes.get(str(etapa.get("id")))
        tocada = (
            anterior is None
            or anterior.get("forma") != etapa.get("forma")
            or anterior.get("deliberationRule") != etapa.get("deliberationRule")
            or avaliacoes_previstas(anterior) != avaliacoes_previstas(etapa)
        )
        if tocada:
            raise DomainError(
                "stage_deliberation_without_rule",
                f"A Retificação compõe a Etapa «{etapa.get('name') or ''}» com "
                f"{etapa.get('evaluationsPerRegistration')} pareceres por inscrição e sem regra de "
                "deliberação. Escolha uma das três regras.",
                422,
            )


def _recusar_deliberacao_mudada_apos_resultado(edital, base, content):
    """A regra e o número de avaliações não mudam depois do primeiro Resultado (165, FR-7073).

    **Conta todo Resultado por avaliação**, favorável ou desfavorável, vigente ou superado (D-008):
    a regra decide também o favorável, e três pareceres para uns e cinco para outros é a mesma
    desigualdade que dois efeitos para o mesmo desfecho. Só a Etapa decisória: na pontuada, o número
    de avaliações segue o contrato de hoje. Roda sob o bloqueio do Processo que a consolidação
    também toma (FR-7074).
    """
    from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas
    from processo_seletivo.resultados.application.selectors import (
        resultados_por_avaliacao_registrados,
    )

    antes = _etapas_por_id(base)
    for etapa in (content or {}).get("stages") or []:
        if not isinstance(etapa, dict) or str(etapa.get("id")) not in antes:
            continue
        anterior = antes[str(etapa.get("id"))]
        if "DECISORIA" not in (anterior.get("forma"), etapa.get("forma")):
            continue
        # **O número pela leitura, e não pelo valor cru**: `null` e `1` dizem a mesma coisa, e
        # gravar o explícito onde a base tinha o nulo não muda a regra de ninguém.
        mudou = anterior.get("deliberationRule") != etapa.get(
            "deliberationRule"
        ) or avaliacoes_previstas(anterior) != avaliacoes_previstas(etapa)
        if not mudou:
            continue
        quantos = resultados_por_avaliacao_registrados(edital=edital, etapa_id=etapa.get("id"))
        if quantos:
            registrados = "1 resultado" if quantos == 1 else f"{quantos} resultados"
            raise DomainError(
                "stage_deliberation_changed_after_result",
                f"A Retificação mudaria a regra de deliberação ou o número de pareceres da Etapa "
                f"«{etapa.get('name') or ''}», que já registrou {registrados} por avaliação, "
                "contando os superados por recurso. A regra aplicada a alguém não muda mais nesta "
                "Etapa.",
                422,
            )


def _recusar_reducao_abaixo_das_conclusoes(edital, base, content):
    """O número de avaliações não cai abaixo das conclusões que alguma inscrição já tem (FR-7073).

    Sem isto, a inscrição ficaria com pareceres a mais, não consolidável, e o sistema não escolhe
    quais contam (FR-7062). Recusar o ato que a produziria é o que fecha o beco; o resíduo de
    conteúdo anterior sai pela inativação da Atribuição por ato nomeado.
    """
    from django.db.models import Count

    from processo_seletivo.avaliacoes.application.selectors import avaliacoes_elegiveis
    from processo_seletivo.avaliacoes.domain.previsao import avaliacoes_previstas

    antes = _etapas_por_id(base)
    for etapa in (content or {}).get("stages") or []:
        if not isinstance(etapa, dict) or str(etapa.get("id")) not in antes:
            continue
        anterior = antes[str(etapa.get("id"))]
        # **Só a Etapa decisória** (FR-7073): na pontuada, o número de avaliações segue o contrato
        # de hoje, e as conclusões a mais caem na recusa da prontidão que a `013` já tem.
        if "DECISORIA" not in (anterior.get("forma"), etapa.get("forma")):
            continue
        novo = avaliacoes_previstas(etapa)
        if novo >= avaliacoes_previstas(anterior):
            continue
        acima = (
            avaliacoes_elegiveis(edital=edital, etapa_id=etapa.get("id"))
            .order_by()
            .values("atribuicao__inscricao_id")
            .annotate(quantas=Count("id"))
            .filter(quantas__gt=novo)
            .count()
        )
        if acima:
            quem = "1 inscrição já tem" if acima == 1 else f"{acima} inscrições já têm"
            raise DomainError(
                "stage_evaluations_below_concluded",
                f"A Retificação reduziria a Etapa «{etapa.get('name') or ''}» a {novo} "
                f"{'parecer' if novo == 1 else 'pareceres'} por inscrição, e {quem} mais "
                "pareceres concluídos que isso.",
                422,
            )


def _recusar_video_sem_protocolo(base, content):
    """A Retificação que **acrescenta** o vídeo a uma Etapa exige a chave (166, FR-7104).

    Só o acréscimo: a Etapa que já admitia o vídeo continua Retificável com a chave desligada,
    porque o vídeo já recebido continua sendo analisado (achado I1 do `/speckit-analyze`).
    """
    from django.conf import settings

    if getattr(settings, "VERIFICACAO_POR_VIDEO", False):
        return
    antes = _etapas_por_id(base)
    for etapa in (content or {}).get("stages") or []:
        if not isinstance(etapa, dict) or etapa.get("videoOption") is not True:
            continue
        if (antes.get(str(etapa.get("id"))) or {}).get("videoOption") is True:
            continue
        raise DomainError(
            "video_sem_protocolo",
            f"A Etapa «{etapa.get('name') or ''}» passaria a admitir o vídeo, mas o vídeo "
            "depende de protocolo institucional que ainda não existe.",
            422,
        )


def _recusar_video_retirado_apos_recebido(edital, base, content):
    """A Etapa não deixa de admitir o vídeo depois do primeiro recebido (166, FR-7105).

    Tiraria o meio de quem já o usou: o vídeo recebido ficaria sem Etapa que o admite, e a R-11, que
    protege quem o vídeo não confirmou, deixaria de ter onde valer.
    """
    from processo_seletivo.verificacao.application.disponibilidade import videos_recebidos

    depois = _etapas_por_id(content)
    for identidade, anterior in _etapas_por_id(base).items():
        if anterior.get("videoOption") is not True:
            continue
        # **A Etapa removida inteira também** (achado 5 do code review do #547): a recusa de Etapa
        # com Atribuição não cobre o vídeo recebido antes da distribuição.
        if (depois.get(identidade) or {}).get("videoOption") is True:
            continue
        if videos_recebidos(edital=edital, etapa_id=identidade):
            raise DomainError(
                "video_ja_recebido",
                f"A Etapa «{anterior.get('name') or ''}» já recebeu vídeo, e deixar de admiti-lo "
                "agora tiraria o meio de quem o usou.",
                422,
            )


def _recusar_mudanca_da_validade(edital, base, content, *, vigencia=None):
    """A Retificação da regra de validade, conforme o que já aconteceu (187, D-009, FR-8936 a 8940).

    | Momento                     | Concede            | Encurta, retira ou muda o marco |
    | sem início registrado       | aceita             | aceita                          |
    | com início, vigente         | aceita, e alcança  | recusada                        |
    | depois de uma prorrogação   | só na prorrogação  | recusada                        |
    | expirada                    | recusada           | recusada                        |

    **Recusar, e não "aceitar sem alcançar"**, como a janela recursal faria: a Retificação aceita
    que não produz efeito deixaria o documento dizendo uma coisa e o sistema fazendo outra — a
    contradição que a 187 existe para eliminar. Os atos anteriores nunca são revistos.

    Fazer nascer a regra num Edital legado é "sem início registrado": não há início sem regra.
    """
    antes, depois = base.get("validity"), content.get("validity")
    if antes == depois or not isinstance(antes, dict):
        return
    from django.utils import timezone

    from processo_seletivo.divulgacao.application import validade
    from processo_seletivo.divulgacao.domain import validade as conta
    from processo_seletivo.editais.domain import validade as regra_da_validade

    registro = validade.inicio_vigente(edital)
    if registro is None:
        return
    usadas = validade.ProrrogacaoDaValidade.objects.filter(edital=edital).count()
    termino = conta.termino(registro.data_do_inicio, antes, usadas)
    # **O instante é o em que a mudança passa a valer**, e não o da conferência (code review de
    # 15/12). Uma Retificação publicada antes do término com vigência depois dele deixaria o certame
    # expirado no intervalo e o faria reviver na vigência — a reativação que a D-009 proíbe. A
    # elaboração não tem vigência firme e confere com o agora; a publicação passa a dela.
    agora = timezone.now()
    instante = vigencia if vigencia is not None and vigencia > agora else agora
    if instante > conta.fim_do_dia(termino):
        raise DomainError(
            "validade_expirada",
            f"A validade termina em {termino:%d/%m/%Y}, antes de esta Retificação passar a valer. "
            "A Retificação não reativa um certame expirado."
            if instante is not agora
            else f"A validade terminou em {termino:%d/%m/%Y}. A Retificação não reativa um "
            "certame expirado.",
            422,
        )
    if not regra_da_validade.concede(antes, depois):
        raise DomainError(
            "validade_ja_iniciada",
            f"A validade começou a contar em {registro.data_do_inicio:%d/%m/%Y}. Depois do início, "
            "a Retificação só pode ampliar o prazo ou a prorrogação; encurtar, retirar a "
            "prorrogação ou mudar o marco alcançaria quem está no cadastro de reserva.",
            422,
        )
    if usadas and antes.get("duration") != depois.get("duration"):
        raise DomainError(
            "validade_ja_prorrogada",
            "A validade já foi prorrogada, e a prorrogação citou o prazo publicado. O prazo não se "
            "retifica mais; a forma da prorrogação, sim.",
            422,
        )


def _recusar_mudanca_de_regime_com_ato_dependente(edital, base, content):
    """A Etapa não muda de regime de publicação depois de ato que dependa do vigente (185, FR-8713).

    Ligar ou desligar a publicação própria muda de onde sai o prazo de recurso do resultado da
    Etapa — da preliminar dela ou da publicação do marco — e se a classificação espera a definitiva.
    Depois de um ato apoiado no regime vigente, a mudança substituiria a regra que o regeu: a recusa
    vale nos dois sentidos (D-003). A Etapa removida com publicação própria conta como desligar.

    Os atos se procuram no conteúdo **base**, que é onde eles foram praticados.
    """
    from processo_seletivo.editais.domain.etapas import eventos_do_resultado

    depois = _etapas_por_id(content)
    for identidade, anterior in _etapas_por_id(base).items():
        antes_declara = anterior.get("ownResultPublication") is True
        atual = depois.get(identidade)
        depois_declara = (atual or {}).get("ownResultPublication") is True
        # Trocar o Evento de um papel também muda o regime (D-013): o prazo de recurso que regeu
        # quem já foi avaliado sairia de outro Evento. As datas dos Eventos continuam retificáveis.
        papeis_antes = {
            papel: evento.get("id")
            for papel, evento in eventos_do_resultado(base, identidade).items()
        }
        papeis_depois = {
            papel: evento.get("id")
            for papel, evento in eventos_do_resultado(content, identidade).items()
        }
        if antes_declara == depois_declara and (not antes_declara or papeis_antes == papeis_depois):
            continue
        ato = _ato_que_depende_do_regime(edital, base, identidade)
        if ato is None:
            continue
        gesto = (
            "Trocar o Evento de um papel da publicação própria"
            if antes_declara == depois_declara
            else "Ligar a publicação própria"
            if depois_declara
            else "Desligar a publicação própria"
        )
        raise DomainError(
            "regime_da_etapa_com_ato_dependente",
            f"A Etapa «{anterior.get('name') or ''}» já tem {ato}. {gesto} "
            "agora mudaria de onde sai o prazo de recurso de quem já foi avaliado.",
            422,
        )


def _ato_que_depende_do_regime(edital, conteudo, etapa_id):
    """O primeiro ato que se apoiou no regime de publicação da Etapa, por extenso, ou `None`.

    A lista é a da D-003. Os marcos que "leem" a Etapa são os de `efeito.etapas_lidas_pelo_marco` —
    o critério que decide quem vê o resultado pela publicação do marco — e o marco sorteado cuja
    Etapa de habilitação é ela.
    """
    from processo_seletivo.classificacao.models import AtoDeOrdenacao
    from processo_seletivo.divulgacao.models import (
        PublicacaoDaEtapa,
        PublicacaoDasInscricoes,
        PublicacaoResultado,
    )
    from processo_seletivo.editais.domain.marcos import metodo_que_governa
    from processo_seletivo.recursos.models import Recurso
    from processo_seletivo.resultados.domain import efeito
    from processo_seletivo.sorteios.models import RelacaoDeHabilitados

    if PublicacaoDaEtapa.objects.filter(edital=edital, etapa_id=etapa_id).exists():
        return "resultado publicado em ato próprio"
    if PublicacaoDasInscricoes.objects.filter(edital=edital, etapa_id=etapa_id).exists():
        return "publicação das inscrições"
    if Recurso.objects.filter(
        inscricao__edital=edital, resultado_atacado__etapa_id=etapa_id
    ).exists():
        return "recurso interposto contra o resultado dela"
    etapas = _etapas_por_id(conteudo)
    marcos = set()
    for perfil in (conteudo or {}).get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            metodo = (
                metodo_que_governa(conteudo, perfil_id=perfil.get("id"), marco_id=marco.get("id"))
                or {}
            )
            if etapa_id in efeito.etapas_lidas_pelo_marco(marco, etapas) or str(
                metodo.get("qualifyingStageId") or ""
            ) == str(etapa_id):
                marcos.add(str(marco.get("id")))
    if not marcos:
        return None
    if PublicacaoResultado.objects.filter(edital=edital, marco_id__in=marcos).exists():
        return "resultado divulgado pela publicação de um marco que a lê"
    if AtoDeOrdenacao.objects.filter(edital=edital, marco_id__in=marcos).exists():
        return "ordem de classificação emitida para um marco que a lê"
    if RelacaoDeHabilitados.objects.filter(edital=edital, marco_id__in=marcos).exists():
        return "relação de habilitados publicada para um marco que a lê"
    return None


def _replace_changes(retificacao, changes, base_content):
    """Persiste as alterações já com a precondição de conteúdo que valerá na Publicação.

    Quem elabora vê a base declarada em `baseSnapshotId`; derivar a precondição dela aqui é o
    que garante que o ato publicado encontre o conteúdo que estava à vista, e não o que outra
    Retificação publicada no intervalo tenha deixado no lugar (FR-036 da `001`).
    """
    preconditions = derive_preconditions(base_content, changes)
    retificacao.alteracoes.all().delete()
    AlteracaoNormativa.objects.bulk_create(
        [
            AlteracaoNormativa(
                retificacao=retificacao,
                target_path=item["targetPath"],
                operation=item["operation"],
                new_value=item.get("newValue"),
                expected_previous_hash=precondition,
                order=index,
            )
            for index, (item, precondition) in enumerate(
                zip(changes, preconditions, strict=True), 1
            )
        ]
    )


def create_retification(*, actor, edital_id, data, idempotency_key, correlation_id):
    require_permission(actor, "retificacao:elaborar", edital_id=edital_id)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"retificacao:elaborar:{edital_id}",
            key=idempotency_key,
            payload=data,
        )
        if idem.result_id:
            return Retificacao.objects.get(pk=idem.result_id), idem.response_status
        try:
            edital = Edital.objects.select_related("processo").get(
                pk=edital_id, institution_scope=actor.institution_scope
            )
            base = VersaoConsolidada.objects.get(pk=data["baseSnapshotId"], edital=edital)
        except (Edital.DoesNotExist, VersaoConsolidada.DoesNotExist) as exc:
            raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        ensure_processo_accepts_changes(edital.processo)
        if edital.status != Edital.Status.PUBLICADO:
            raise DomainError("invalid_state", "Somente Edital publicado pode ser retificado.", 409)
        retificacao = Retificacao.objects.create(
            edital=edital,
            base_snapshot=base,
            justification=data["justification"],
            effective_at=data.get("effectiveAt"),
            created_by=actor.subject,
            created_at=now,
        )
        conteudo, alteracoes = conferir_alteracoes(
            edital, base, data["changes"], vigencia=data.get("effectiveAt"), now=now
        )
        _replace_changes(retificacao, alteracoes, conteudo)
        record_event(
            actor=actor,
            permission="retificacao:elaborar",
            operation="CRIAR",
            aggregate=retificacao,
            now=now,
            correlation_id=correlation_id,
            idempotency_key=idempotency_key,
        )
        finish_idempotency(idem, retificacao, 201)
        return retificacao, 201


def alteracoes_declaradas(retificacao):
    """As Alterações gravadas, na forma vigente — a leitura que a tela de edição funde (103)."""
    return _changes_payload(retificacao)


def edit_retification(*, actor, retificacao_id, expected_revision, data, correlation_id=""):
    require_permission(actor, "retificacao:elaborar", retificacao_id=retificacao_id)
    with command_context() as now:
        item = _retificacao(actor, retificacao_id)
        if item.status != Retificacao.Status.EM_ELABORACAO:
            raise DomainError("invalid_state", "Retificação não está em elaboração.", 409)
        # Rebase: uma Retificação devolvida por conflito precisa poder reapontar para a
        # versão consolidada atual, senão a correção nasce sobre a mesma base obsoleta.
        base = item.base_snapshot
        if data.get("baseSnapshotId") and data["baseSnapshotId"] != base.pk:
            try:
                base = VersaoConsolidada.objects.get(
                    pk=data["baseSnapshotId"], edital=item.edital_id
                )
            except VersaoConsolidada.DoesNotExist as exc:
                raise DomainError("not_found", "Recurso não encontrado.", 404) from exc
        conteudo, alteracoes = conferir_alteracoes(
            item.edital, base, data["changes"], vigencia=data.get("effectiveAt"), now=now
        )
        compare_and_swap(
            Retificacao.objects,
            pk=item.pk,
            expected_revision=expected_revision,
            base_snapshot=base,
            justification=data["justification"],
            effective_at=data.get("effectiveAt"),
        )
        _replace_changes(item, alteracoes, conteudo)
        item.refresh_from_db()
        # **A edição entra na trilha** (103, D-006, FR-2723). Mudar o conteúdo normativo de um ato
        # em preparação é operação sensível (Princípio III), e até a 103 ela não deixava rastro: a
        # trilha dizia quem criou e quem submeteu, e não quem compôs o que foi submetido. A
        # operação é a do rascunho do Edital, que a trilha já sabe ler.
        record_event(
            actor=actor,
            permission="retificacao:elaborar",
            operation="ALTERAR_RASCUNHO",
            aggregate=item,
            now=now,
            correlation_id=correlation_id,
            previous_state=item.status,
            previous_revision=expected_revision,
        )
        return item


def _recusa_de_cancelamento(situacao):
    """Por que não dá para cancelar **desta** situação — e, quando há, qual é o caminho de volta.

    A mensagem genérica de transição diria apenas "inválida", e quem está com uma Retificação
    homologada nas mãos precisa saber que existe saída: devolver para elaboração e cancelar
    depois. Situação final não tem saída nenhuma, e dizer o contrário seria pior que calar.
    """
    if situacao in {Retificacao.Status.PUBLICADA, Retificacao.Status.CANCELADA}:
        return DomainError("invalid_state", "Retificação final não pode ser cancelada.", 409)
    return DomainError(
        "invalid_state",
        "Retificação em revisão ou homologada precisa ser devolvida para elaboração antes de ser "
        "cancelada.",
        409,
    )


# Estados de origem admitidos e estado alvo de cada transição. Todas os declaram: `cancelar` era a
# única a dizer `None` — "qualquer estado não final" — e deixou de dizer com E2E-021.
TRANSITIONS = {
    "submeter": ((Retificacao.Status.EM_ELABORACAO,), Retificacao.Status.EM_REVISAO),
    "homologar": ((Retificacao.Status.EM_REVISAO,), Retificacao.Status.HOMOLOGADA),
    "devolver": (
        (Retificacao.Status.EM_REVISAO, Retificacao.Status.HOMOLOGADA),
        Retificacao.Status.EM_ELABORACAO,
    ),
    # Só o que está **em elaboração** (E2E-021). Cancelar abandona um ato em preparação; desfazer
    # um ato já aprovado é devolver, e são coisas diferentes — exigir os dois passos para abandonar
    # uma Retificação homologada não é atrito acidental: alguém desfaz a aprovação e alguém
    # abandona o rascunho, e a trilha guarda os dois. `None` aqui admitia as três situações, e a
    # decisão de governança de 02/09/2026 recusou atravessar os estados de aprovação.
    "cancelar": ((Retificacao.Status.EM_ELABORACAO,), Retificacao.Status.CANCELADA),
}

# Devolver desfaz revisão ou homologação: é ato de quem homologa, como a revogação de
# homologação do Edital, que também exige `edital:homologar`.
TRANSITION_PERMISSIONS = {"devolver": "retificacao:homologar"}


def transition_retification(
    *, actor, retificacao_id, expected_revision, action, reason="", idempotency_key, correlation_id
):
    permission = TRANSITION_PERMISSIONS.get(action, f"retificacao:{action}")
    require_permission(actor, permission, retificacao_id=retificacao_id)
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"retificacao:{action}:{retificacao_id}",
            key=idempotency_key,
            payload={"reason": reason},
        )
        if idem.result_id:
            return Retificacao.objects.get(pk=idem.result_id), idem.response_status
        item = _retificacao(actor, retificacao_id)
        origins, target = TRANSITIONS[action]
        previous = item.status
        if action == "cancelar" and previous != Retificacao.Status.EM_ELABORACAO:
            raise _recusa_de_cancelamento(previous)
        if previous not in origins:
            raise DomainError("invalid_state", "Transição inválida para a Retificação.", 409)
        if action == "devolver" and not reason.strip():
            raise DomainError("reason_required", "A devolução exige motivo.", 422)
        changes = {"status": target}
        if action == "submeter":
            changes.update(prepared_by=actor.subject, submitted_at=now)
        elif action == "homologar":
            changes.update(
                homologated_by=actor.subject, homologated_at=now, homologation_reason=reason
            )
        elif action == "devolver":
            # A homologação desfeita não pode continuar descrevendo um ato em elaboração;
            # sua autoria permanece no registro de auditoria do evento HOMOLOGAR.
            changes.update(
                homologated_by="",
                homologated_at=None,
                homologation_reason="",
                return_reason=reason,
            )
        else:
            changes["cancellation_reason"] = reason
        compare_and_swap(
            Retificacao.objects, pk=item.pk, expected_revision=expected_revision, **changes
        )
        item.refresh_from_db()
        record_event(
            actor=actor,
            permission=permission,
            operation=action.upper(),
            aggregate=item,
            now=now,
            correlation_id=correlation_id,
            reason=reason,
            previous_state=previous,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
        )
        finish_idempotency(idem, item, 200)
        return item, 200


def conteudo_base(versao):
    """O conteúdo de uma Versão Consolidada, na forma vigente, **para compor ou consolidar**.

    A porta única por onde conteúdo entra no fluxo de Retificação. A linha gravada não muda: a
    elevação é leitura, e o que ela produz vai para uma Versão Consolidada nova, que é artefato
    novo com hash próprio (012, D-002, T-001).

    Fora deste fluxo ninguém chama isto: a consulta pública e o documento de uma Publicação já
    existente servem o conteúdo literal, que é o que o `content_hash` cobre (T-002).
    """
    return elevar(versao.content)


def _original_version(edital):
    return (
        VersaoConsolidada.objects.filter(edital=edital, source_publication__revisao__isnull=False)
        .order_by("valid_from")
        .first()
    )


def topologia_publicada(edital):
    """As seções do conteúdo original do Edital — a topologia de todas as versões dele (054, D-003).

    Nenhuma Retificação muda a topologia, e por isso a do original é a de qualquer versão: é contra
    ela, e não contra o catálogo vigente, que a Retificação confere a sua. `None` quando o Edital
    ainda não tem versão original — a conferência cai então no catálogo, que é o certo para o que
    nunca foi publicado.
    """
    original = _original_version(edital)
    if original is None:
        return None
    return conteudo_base(original).get("sections")


def _published_retifications(edital):
    return list(
        Retificacao.objects.filter(edital=edital, status=Retificacao.Status.PUBLICADA)
        .select_related("publication")
        .prefetch_related("alteracoes")
    )


def _acts(items):
    return [
        {
            "effectiveAt": item.publication.effective_at,
            "publicationOrder": item.publication.publication_order,
            "publicationId": str(item.publication_id),
            "changes": _changes_payload(item),
        }
        for item in items
    ]


def _consolidate(base_content, acts):
    """Consolida, traduzindo alteração inaplicável em rejeição em vez de erro interno.

    A composição só é conhecida ao aplicar todos os atos vigentes em ordem: uma Retificação
    pode remover o caminho que outra, publicada antes mas com vigência posterior, substitui.
    Nesse caso não há resultado determinístico a materializar, e a FR-039 exige que haja.
    """
    try:
        content, provenance = consolidate(base_content, acts)
    except ValueError as exc:
        raise DomainError(
            "inconsistent_consolidation",
            f"A composição das Retificações vigentes ficaria inconsistente: {exc}. "
            "Refaça a Retificação sobre a versão consolidada atual.",
            409,
        ) from exc
    repetidas = duplicate_keys(content)
    if repetidas:
        raise DomainError(
            DUPLICATE_KEY,
            CONFLICT_MESSAGES[DUPLICATE_KEY].format(paths=", ".join(repetidas)),
            409,
        )
    return content, provenance


def _content_in_force(edital, moment):
    """Conteúdo consolidado das Retificações já publicadas que vigoram em `moment`."""
    applicable = [
        item for item in _published_retifications(edital) if item.publication.effective_at <= moment
    ]
    content, _ = _consolidate(conteudo_base(_original_version(edital)), _acts(applicable))
    return content


def _assert_effective_change(edital, retificacao, effective_at, publication_order):
    """O efeito prático é medido no início da própria vigência (FR-027).

    Compara o conteúdo que já vigoraria sem este ato com o conteúdo que passa a vigorar
    com ele. Captura tanto a mudança declarada sem efeito quanto o ato esvaziado por
    outra Retificação publicada entre a homologação e esta Publicação.
    """
    original = _original_version(edital)
    in_force = _acts(
        [
            item
            for item in _published_retifications(edital)
            if item.publication.effective_at <= effective_at
        ]
    )
    pendente = {
        "effectiveAt": effective_at,
        "publicationOrder": publication_order,
        "publicationId": "pending",
        "changes": _changes_payload(retificacao),
    }
    conteudo = conteudo_base(original)
    antes, _ = _consolidate(conteudo, in_force)
    depois, _ = _consolidate(conteudo, [*in_force, pendente])
    if canonical_sha256(antes) == canonical_sha256(depois):
        raise _no_effective_change()


def _assert_well_formed(content, contexto, topologia, situacoes=None):
    """As invariantes da Publicação valem também para o que a Retificação faz vigorar (FR-006).

    `publish_edital` recusa Edital sem título, sem Perfil ou sem Cronograma, e desde a `005` recusa
    também Perfil ou Evento malformado. Sem esta verificação a mesma regra deixaria de valer
    justamente no caminho pelo qual o conteúdo muda depois de público.

    Cada mensagem de achado já nomeia o caminho do campo e diz qual violação ocorreu; `contexto`
    diz de que conteúdo se fala, porque a mesma verificação roda em dois momentos e, na Publicação,
    uma vez por fronteira de vigência.
    """
    # **Pelo ato de Retificação** (027, FR-323, T-003): a ausência de linha geral é impeditiva ao
    # publicar Edital novo e não o é aqui, porque o acervo inteiro foi publicado antes de a
    # capacidade existir. Recusar aqui prenderia até a Retificação que corrige uma data.
    # `topologia` é a do conteúdo original do Edital (054, FR-988), lida uma vez por quem chama:
    # na publicação, o mesmo Edital é conferido uma vez por fronteira de vigência.
    # `situacoes` são as referências que **esta** Retificação introduz, já conferidas na fonte
    # (116, FR-3635): só a publicação da Retificação as passa, e as que ela não muda não estão lá.
    errors = blocking_findings(
        validate_for_publication(
            content, ato=ATO_DE_RETIFICACAO, topologia=topologia, situacoes=situacoes
        )
    )
    if errors:
        raise DomainError(
            "blocking_findings",
            f"{contexto} possui erros impeditivos: " + "; ".join(item.message for item in errors),
            422,
            achados=tuple(errors),
        )


def advertencias_do_ato(retificacao):
    """O que a conferência **sabe** e hoje descarta (027, FR-336).

    `_assert_well_formed` calcula os achados do conteúdo que a Retificação produziria e fica só com
    os impeditivos; o resto — as advertências — é jogado fora. A FR-336 pede que a conferência da
    Retificação diga sobre esse conteúdo o mesmo que a submissão diz sobre o rascunho, e a
    informação já existia: faltava mostrá-la.

    É o que faz o caso da borda parar de ser silencioso: retificar um Edital publicado acrescentando
    a primeira Modalidade deixa o quadro parcial, que é legítimo — e quem o faz precisa saber que
    aquele recorte ficará sem quantidade a apurar.

    **Não levanta nada.** Achado impeditivo é assunto da conferência que recusa o ato; aqui, se o
    conteúdo não puder sequer ser montado, a resposta é a lista vazia — o erro aparece no ato, que
    é onde ele impede alguma coisa.

    **E parte do conteúdo que vai vigorar, e não do conteúdo-base isolado.** O ato foi elaborado
    sobre uma Versão Consolidada; o que a publicação confere é o resultado de consolidar **todas**
    as Retificações vigentes na fronteira. Uma Retificação concorrente e não conflitante pode
    acrescentar ou retirar exatamente a advertência que esta tela mostra — outra pessoa declarando
    a linha de um recorte faz a advertência daquele recorte deixar de existir, e a confirmação
    estaria mostrando um conselho sobre um mundo que já passou. A composição usada aqui é a mesma
    que `publish_retification` usa para recusar alteração obsoleta: `_content_in_force` no instante
    de vigência do ato.
    """
    changes = _changes_payload(retificacao)
    if not changes:
        return []
    momento = retificacao.effective_at or timezone.now()
    try:
        vigente = _content_in_force(retificacao.edital, momento)
        content, _ = apply_changes(vigente, changes, publication_id="draft")
    except (ValueError, KeyError, TypeError):
        # Conteúdo que nem se monta é assunto do ato, que recusa e diz por quê. Aqui a resposta é a
        # lista vazia: conselho sobre conteúdo impossível não ajuda ninguém.
        return []
    from processo_seletivo.ocupacao.application.destinacao import avisos_do_quadro_retificado
    from processo_seletivo.ocupacao.application.sequencia import avisos_da_retificacao

    # Depende da ocupação, e não só do conteúdo: por isso não está em `validate_for_publication`.
    return (
        [
            *_advertencias_do_conteudo(retificacao, content),
            # O dia da semana da extração introduzida, sem consultar a Caixa (227, FR-12905).
            *conferencia.avisos_do_dia_da_semana(content, base=vigente),
        ]
        + [
            ValidationFinding(
                Severity.WARNING,
                "convocation_sequence_already_consumed",
                frase,
                f"/profiles/id={perfil_id}/convocationSequence",
            )
            for perfil_id, frase in avisos_da_retificacao(
                edital=retificacao.edital, antes=vigente, depois=content
            )
        ]
        + [
            ValidationFinding(
                Severity.WARNING,
                "vacancy_already_destined",
                frase,
                f"/profiles/id={perfil_id}/vacancyTable",
            )
            for perfil_id, frase in avisos_do_quadro_retificado(
                edital=retificacao.edital, antes=vigente, depois=content
            )
        ]
    )


def advertencias_do_vigente(retificacao):
    """Os pares (código, caminho) das advertências que o conteúdo vigente **já** tinha (104, R-009).

    A confirmação mostrava, para quem homologa a correção da localidade de um Perfil, avisos sobre
    as vagas de outra modalidade e os prazos de recurso — verdadeiros, e anteriores à Retificação.
    Calculados aqui sobre o mesmo conteúdo em vigor, **sem** as alterações, e com a mesma função, a
    diferença é exatamente o que o ato introduz. Nada aqui muda o que se adverte; muda o que vem
    primeiro na tela.
    """
    momento = retificacao.effective_at or timezone.now()
    try:
        content = _content_in_force(retificacao.edital, momento)
    except (ValueError, KeyError, TypeError):
        return set()
    return {(item.code, item.path) for item in _advertencias_do_conteudo(retificacao, content)}


def _advertencias_do_conteudo(retificacao, content):
    # **O ato omitido aqui é deliberado, e não esquecimento.** Esta chamada usa o padrão —
    # publicação — porque o que ela calcula é o conjunto de códigos que *impediriam* o conteúdo, e
    # serve só para subtraí-los da lista logo abaixo. Passar `ATO_DE_RETIFICACAO` aqui mudaria o
    # conjunto subtraído e alteraria, em silêncio, o que a confirmação da Retificação mostra.
    # A `028` acrescentou achados condicionados ao ato e reconfirmou a leitura: o que volta para a
    # tela vem da chamada de baixo, e nenhum achado daquela feature existe num ato de Retificação.
    # A topologia de referência nas duas chamadas (054, FR-988): sem ela, o Edital publicado sob
    # um catálogo anterior veria a diferença de catálogo como impeditivo e advertência ao mesmo
    # tempo, e a confirmação mostraria ruído sobre seções que ninguém tocou.
    #
    # **A subtração é pelo par (código, caminho), e não pelo código** (issue #117, ED-13 da
    # auditoria de 15/10). Pelo código, um impeditivo num Perfil apagava em silêncio a advertência
    # de mesmo código noutro Perfil, e quem confirma o ato deixava de ver o aviso sobre aquele
    # recorte. No mesmo caminho o par continua subtraindo, e por isso a variante da Retificação de
    # um achado que impede a publicação ainda precisa de código próprio (`R-3` da `046`).
    topologia = topologia_publicada(retificacao.edital)
    impeditivos = {
        (item.code, item.path)
        for item in blocking_findings(validate_for_publication(content, topologia=topologia))
    }
    achados = validate_for_publication(content, ato=ATO_DE_RETIFICACAO, topologia=topologia)
    # **Os marcos já sorteados em todos os recortes** (102, FR-2656, D-003): o método deles não
    # governa mais ato nenhum, e advertir sobre a extração deles a cada Retificação seria ruído que
    # ensina a não ler a confirmação. Só aqui, e não na recusa do ato: o achado é advertência na
    # Retificação, e `_assert_well_formed` só olha impeditivos.
    #
    # **E só quando a advertência aparece.** Saber quais marcos estão sorteados lê o banco, recorte
    # a recorte; perguntá-lo em toda confirmação pagaria essa leitura pela vírgula corrigida.
    if any(
        item.code in (EXTRACAO_INVIAVEL_NA_RETIFICACAO, OUTRO_CONCURSO_NO_TEXTO_NA_RETIFICACAO)
        for item in achados
    ):
        from processo_seletivo.sorteios.application.selectors import (
            marcos_sorteados_em_todos_os_recortes,
        )

        sorteados = marcos_sorteados_em_todos_os_recortes(retificacao.edital, content)
        if sorteados:
            achados = validate_for_publication(
                content, ato=ATO_DE_RETIFICACAO, topologia=topologia, marcos_sorteados=sorteados
            )
    return [item for item in achados if (item.code, item.path) not in impeditivos]


def _assert_versao_canonica(content, contexto):
    """A versão registrada tem de ser a versão do conteúdo (FR-047).

    A Publicação de Retificação carimba a constante global sobre conteúdo derivado de uma
    Publicação-base que carrega a própria `schemaVersion`. Depois de um incremento as duas podem
    divergir, e o registro afirmaria uma versão que o conteúdo não tem.

    A recusa é uma comparação; a alternativa seria uma máquina. Converter v1 em v2, ou atualizar em
    massa os snapshots existentes, construiria compatibilidade para conteúdo que não existe.
    """
    declarada = content.get("schemaVersion")
    if declarada != SCHEMA_VERSION:
        raise DomainError(
            "canonical_schema_version_mismatch",
            f"{contexto} está na versão canônica {declarada}, e a vigente é {SCHEMA_VERSION}. "
            "Consolidar produziria registro que afirma uma versão que o conteúdo não tem.",
            409,
        )


def _assert_structurally_publishable(content, boundary, topologia, situacoes=None):
    _assert_versao_canonica(content, f"O conteúdo que passaria a vigorar em {boundary.isoformat()}")
    _assert_well_formed(
        content,
        f"O conteúdo que passaria a vigorar em {boundary.isoformat()}",
        topologia,
        situacoes=situacoes,
    )


def _materialize_affected_versions(retificacao, publication, now, situacoes=None):
    original = _original_version(retificacao.edital)
    published = _published_retifications(retificacao.edital)
    boundaries = sorted(
        {
            item.publication.effective_at
            for item in published
            if item.publication.effective_at >= publication.effective_at
        }
    )
    publications = {str(item.publication_id): item.publication for item in published}
    # A topologia do original, uma vez para todas as fronteiras (054, FR-988).
    topologia = conteudo_base(original).get("sections")
    for boundary in boundaries:
        applicable = [item for item in published if item.publication.effective_at <= boundary]
        acts = _acts(applicable)
        content, provenance = _consolidate(conteudo_base(original), acts)
        _assert_structurally_publishable(content, boundary, topologia, situacoes=situacoes)
        version = VersaoConsolidada.objects.create(
            edital=retificacao.edital,
            valid_from=boundary,
            materialized_at=now,
            source_publication=publication,
            content=content,
            canonical_content=canonical_bytes(content),
            content_hash=canonical_sha256(content),
            applied_publications=[act["publicationId"] for act in acts],
        )
        ProvenienciaConteudo.objects.bulk_create(
            [
                ProvenienciaConteudo(
                    versao=version,
                    target_path=path,
                    publicacao=publications[publication_id],
                )
                for path, publication_id in provenance.items()
            ]
        )


def _consolidacao(edital, base, now, effective_at):
    """As datas que o consolidado declara abaixo do anúncio (054, FR-995, R-010).

    **As Retificações que o documento incorpora são as da versão-base, mais esta.** O documento é
    composto do conteúdo-base desta Retificação com as mudanças dela, e não do conteúdo em vigor:
    uma Retificação elaborada sobre a versão original, e publicada depois de outra que mudou campo
    diferente, passa pela conferência de precondição — que só olha os caminhos que ela altera — e
    sai sem as mudanças da outra. Tirar as datas das Retificações em vigor faria a marca declarar
    um ato que o documento não contém. `applied_publications` da versão-base diz exatamente o que
    ela aplicou. Cada data é a de publicação, que é o ato que o leitor procura.
    """
    original = _original_version(edital)
    anteriores = Publicacao.objects.filter(
        pk__in=base.applied_publications or [], revisao__isnull=True
    ).order_by("publication_order")
    dia = now.astimezone(ZONA).date()
    vigencia = effective_at.astimezone(ZONA).date()
    return Consolidacao(
        publicado_em=original.source_publication.published_at.astimezone(ZONA).date(),
        retificado_em=tuple(
            publicacao.published_at.astimezone(ZONA).date() for publicacao in anteriores
        )
        + (dia,),
        vigencia=vigencia if vigencia != dia else None,
    )


def _referencias_introduzidas(edital, base, content):
    """As referências que a Retificação introduz ou substitui, em marco por sortear (FR-3633).

    **Os marcos sorteados só são lidos se houver o que conferir**: a leitura é recorte a recorte, e
    a Retificação que não toca a referência — a imensa maioria — não paga por ela (SC-1100).
    """
    from processo_seletivo.sorteios.application.selectors import (
        marcos_sorteados_em_todos_os_recortes,
    )

    if not conferencia.referencias_a_conferir(content, base=base):
        return []
    return conferencia.referencias_a_conferir(
        content,
        base=base,
        marcos_sorteados=marcos_sorteados_em_todos_os_recortes(edital, content),
    )


def _consultar_antes_da_retificacao(actor, retificacao_id, *, idempotency_key):
    """A conferência do concurso introduzido, sem trava e antes de `command_context()` (FR-3632).

    A leitura daqui só diz **o que** consultar; o que vale é o conteúdo que a transação monta sob
    trava. Retificação alheia, fora de Homologada, ato já concluído ou alteração que nem se aplica
    não consultam nada: a transação vai recusar ou repetir.
    """
    if conferencia.ja_concluido(
        actor=actor, operation=f"retificacao:publicar:{retificacao_id}", key=idempotency_key
    ):
        return {}
    item = (
        Retificacao.objects.select_related("edital", "base_snapshot")
        .filter(
            pk=retificacao_id,
            edital__institution_scope=actor.institution_scope,
            status=Retificacao.Status.HOMOLOGADA,
        )
        .first()
    )
    if item is None:
        return {}
    try:
        base = conteudo_base(item.base_snapshot)
        content, _ = apply_changes(base, _changes_payload(item), publication_id="pending")
    except (ValueError, KeyError, TypeError, DomainError):
        return {}
    referencias = _referencias_introduzidas(item.edital, base, content)
    return conferencia.conferir(referencias) if referencias else {}


def publish_retification(
    *, actor, retificacao_id, expected_revision, autoridade_id, idempotency_key, correlation_id
):
    require_permission(actor, "retificacao:publicar", retificacao_id=retificacao_id)
    # **Só a referência que esta Retificação introduz é conferida** (116, FR-3635, D-006): a que
    # corrige uma data de um Edital cujo concurso consolidado já foi realizado não é bloqueada por
    # ele, e não consulta a Caixa. O congelamento é que pega o concurso antigo (FR-3636).
    situacoes = _consultar_antes_da_retificacao(
        actor, retificacao_id, idempotency_key=idempotency_key
    )
    with command_context() as now:
        idem = reserve(
            actor=actor,
            operation=f"retificacao:publicar:{retificacao_id}",
            key=idempotency_key,
            payload={"autoridade": str(autoridade_id or "")},
        )
        if idem.result_id:
            return Publicacao.objects.get(pk=idem.result_id), idem.response_status
        item = _retificacao(actor, retificacao_id)
        edital = Edital.objects.select_for_update().get(pk=item.edital_id)
        if item.status != Retificacao.Status.HOMOLOGADA:
            raise DomainError("invalid_state", "Retificação não está homologada.", 409)
        if item.prepared_by == item.homologated_by == actor.subject:
            raise DomainError(
                "segregation_of_duties", "Uma pessoa não pode elaborar, homologar e publicar.", 403
            )
        effective_at = item.effective_at or now
        if effective_at < now:
            raise DomainError("invalid_effective_at", "Vigência não pode ser retroativa.", 422)
        # Antes de aplicar: o conteúdo-base é o que a Publicação vai carimbar com a constante
        # global, e carimbá-la sobre conteúdo de outra versão canônica seria registrar uma
        # afirmação falsa.
        # Elevado antes de qualquer uso: a comparação de versão, as precondições e a aplicação
        # falam do mesmo conteúdo, e é isso que impede uma `Publicacao` carimbada v5 de carregar
        # Etapa em forma v4 (012, T-001).
        base_publicacao = conteudo_base(item.base_snapshot)
        _assert_versao_canonica(base_publicacao, "O conteúdo-base desta Retificação")
        changes = _changes_payload(item)
        _reject_changes_without_content_precondition(changes)
        _reject_changes_before_the_base(edital, item.base_snapshot, changes, effective_at, now=now)
        _reject_stale_changes(_content_in_force(edital, effective_at), changes)
        _assert_effective_change(edital, item, effective_at, edital.next_publication_order)
        content, _ = apply_changes(base_publicacao, changes, publication_id="pending")
        _recusar_troca_pelo_objeto_inteiro(base_publicacao, content)
        _recusar_o_que_o_ato_acrescenta(edital, base_publicacao, content, vigencia=effective_at)
        _recusar_grupos_com_vigencia_marcada(base_publicacao, content, item.effective_at)
        conferidas = conferencia.conferidas(
            _referencias_introduzidas(edital, base_publicacao, content), situacoes, agora=now
        )
        canonical = canonical_bytes(content)
        # O documento consolidado usa a mesma composição, e a autoridade e a unidade da própria
        # Publicação da Retificação, conferidas no dia dela (`008`, FR-043; `060`, FR-1130).
        ato = contexto_do_ato(edital, autoridade_id, now)
        # **A Retificação fala como o Edital que ela retifica** (227, FR-12915): recomposto na
        # redação vigente, o consolidado mudaria frases que ato nenhum alterou.
        redacao = item.base_snapshot.source_publication.redacao_do_documento
        pdf = render_edital_pdf(
            content,
            canonical_sha256(content),
            unidade=ato.para_o_compositor,
            autoridade=ato.assinante,
            data_do_ato=ato.data_do_ato,
            consolidacao=_consolidacao(edital, item.base_snapshot, now, effective_at),
            redacao=redacao,
        )
        publication = Publicacao.objects.create(
            edital=edital,
            revisao=None,
            publication_order=edital.next_publication_order,
            published_at=now,
            effective_at=effective_at,
            content_hash=canonical_sha256(content),
            canonical_content=canonical,
            canonical_schema_version=SCHEMA_VERSION,
            published_by=actor.subject,
            # A redação com que o documento acima foi composto (069, FR-1397): a página do ato
            # de ordenação a lê para dizer a frase que esta Publicação publicou.
            redacao_do_documento=redacao,
            **ato.colunas,
        )
        DocumentoPublicado.objects.create(
            publicacao=publication, bytes=pdf, document_hash=hashlib.sha256(pdf).hexdigest()
        )
        # Os artefatos que **esta versão** publica (020, FR-010, FR-025). O anexo acrescentado ou
        # substituído por Retificação nasce descongelado, como o de elaboração, e é aqui que ele
        # vira público e imutável — na mesma transação em que a `Publicacao` nasce, pela mesma
        # razão. Os que já vinham da versão anterior atravessam sem serem tocados: congelar o
        # congelado é no-op, e é isso que torna seguro chamar sobre a coleção inteira.
        congelar_artefatos(content, now=now)
        updated = Retificacao.objects.filter(pk=item.pk, revision=expected_revision).update(
            status=Retificacao.Status.PUBLICADA, publication=publication, revision=F("revision") + 1
        )
        if updated != 1:
            raise DomainError("stale_revision", "A revisão informada está obsoleta.", 412)
        item.refresh_from_db()
        # Publicar é o ato que muda o que o público vê; era o único da Retificação que não
        # deixava registro, porque não passa pela transição compartilhada com os demais.
        record_event(
            actor=actor,
            permission="retificacao:publicar",
            operation="PUBLICAR",
            aggregate=item,
            now=now,
            correlation_id=correlation_id,
            previous_state=Retificacao.Status.HOMOLOGADA,
            previous_revision=expected_revision,
            idempotency_key=idempotency_key,
            detalhe=conferencia.detalhe(conferidas, dominio_da_conferencia.RETIFICACAO),
        )
        try:
            _materialize_affected_versions(item, publication, now, situacoes=conferidas)
        except DomainError:
            # O ato recusado não grava trilha: o registro acima some com a transação, e o log
            # estruturado guarda a conferência (FR-3649).
            conferencia.registrar_no_log(
                conferidas,
                dominio_da_conferencia.RETIFICACAO,
                correlation_id=correlation_id,
                desfecho="RECUSADO",
            )
            raise
        conferencia.registrar_no_log(
            conferidas,
            dominio_da_conferencia.RETIFICACAO,
            correlation_id=correlation_id,
            desfecho="CONCLUIDO",
        )
        Edital.objects.filter(pk=edital.pk).update(
            next_publication_order=F("next_publication_order") + 1
        )
        finish_idempotency(idem, publication, 201)
        return publication, 201
