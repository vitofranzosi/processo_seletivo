"""O ato que transforma avaliações concluídas em Resultado — em lote, e uma vez só.

**Nenhum mecanismo novo.** O invólucro transacional que bloqueia o Processo, reavalia a autorização
depois do bloqueio e reserva a chave é o da 011; o desfecho preservado no `result_payload` e as
recusas agrupadas por motivo são da 012; a trilha é a mesma chamada explícita. A 013 usa os quatro
e não escreve nenhum.

**O que a presidência confirma é um cálculo, e não uma nota.** Não há campo de pontuação, de
consequência nem de justificativa no corpo aceito: a pontuação é cópia exata da fonte e a
consequência sai da regra publicada. Deixar a presidência digitar qualquer um dos dois seria
transformar em decisão humana o que o Edital já decidiu (FR-016).

**Recusa de item e erro do pedido são coisas diferentes**, e a classificação é a mesma da 012: o
que a tela não deveria ter oferecido — seleção vazia, Etapa sem regra, inscrição fora do conjunto —
é erro sobre o pedido e impede qualquer criação; o que o caminho normal encontra — sem conclusão,
incompatibilidade, já consolidada — é recusa de linha, e o lote segue.
"""

from uuid import UUID

from processo_seletivo.avaliacoes.application.distribuicao import resultado_declarado
from processo_seletivo.avaliacoes.application.trilha import auditar
from processo_seletivo.avaliacoes.domain.formas import Sentido
from processo_seletivo.comissoes.application import comando_de_comissao, nao_encontrado
from processo_seletivo.comissoes.application.comissao import identificador
from processo_seletivo.inscricoes.application.rascunho import nome_da_modalidade
from processo_seletivo.inscricoes.models import Inscricao
from processo_seletivo.processos.models import Edital
from processo_seletivo.recursos.application.selectors import REAVALIACAO_MANTIDA
from processo_seletivo.resultados.application import comprovacao as comprovacao_do_grupo
from processo_seletivo.resultados.application.prontidao import (
    AGUARDANDO_O_CORTE,
    E_TAMBEM_FORA,
    ESPERA_O_CORTE,
    FORA_DA_FAIXA,
    FORA_DO_ALCANCE,
    FORA_DO_ALCANCE_RECUSA,
    FORA_DO_CORTE,
    NAO_PARTICIPA,
    PRONTA,
    REAVALIACAO,
    panorama_da_etapa,
)
from processo_seletivo.resultados.domain import deliberacao
from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho
from processo_seletivo.resultados.domain.regra import consequencia
from processo_seletivo.resultados.models import ParecerDaDeliberacao, ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError

CONSOLIDAR = "RESULTADO_CONSOLIDAR"
ATO = "resultado:consolidar"


class Recusa:
    """Uma inscrição que não virou Resultado, e por quê."""

    def __init__(self, inscricao, motivo):
        self.inscricao = inscricao
        self.motivo = motivo

    def declarada(self):
        return {
            "inscricao": self.inscricao.protocolo or str(self.inscricao.id),
            "motivo": self.motivo,
        }

    def __repr__(self):
        return f"Recusa({self.inscricao}, {self.motivo!r})"


def _edital_do_processo(processo, edital_id):
    edital = Edital.objects.filter(pk=identificador(edital_id), processo=processo).first()
    if edital is None:
        raise nao_encontrado()
    return edital


def _etapa_vigente_ou_404(edital, etapa_id):
    """`(etapa, vigentes, conteudo)` — o conteúdo viaja porque a prontidão precisa dele.

    `effective_version` custa duas consultas, e a condição do corte da `014` precisa dos marcos que
    governam a Etapa: relê-lo lá dentro dobraria o custo de toda consolidação (014, R-005).
    """
    from processo_seletivo.comissoes.domain.etapas import conteudo_vigente

    conteudo = conteudo_vigente(edital)
    vigentes = {UUID(str(etapa["id"])): etapa for etapa in conteudo.get("stages") or []}
    etapa = vigentes.get(identificador(etapa_id))
    if etapa is None:
        raise nao_encontrado()
    return etapa, vigentes, conteudo


def _inscricoes_da_selecao(edital, ids, panorama):
    """As inscrições pedidas, exigindo que sejam submetidas **e participantes** da Etapa.

    Fora do conjunto é **erro do pedido**, e não recusa de linha — a mesma classificação que
    `_inscricoes_atribuiveis` da 012 aplica a inscrição não submetida, e pelo mesmo motivo: pedir
    para consolidar quem foi eliminado numa Etapa anterior não é o caminho normal esbarrando numa
    regra, é uma seleção que a tela não deveria ter oferecido (FR-007).
    """
    # **Na ordem do protocolo**, porque a conferência de uma Etapa inteira são centenas de linhas,
    # e quem a lê procura uma inscrição pelo número que o candidato tem na mão.
    inscricoes = list(
        Inscricao.objects.filter(
            pk__in=ids, edital=edital, status=Inscricao.Status.SUBMETIDA
        ).order_by("protocolo", "id")
    )
    if len(inscricoes) != len(set(ids)):
        raise DomainError(
            "inscricao_nao_consolidavel",
            "Só inscrições submetidas deste Edital podem ser consolidadas.",
            422,
            campo="inscricao_id",
        )
    fora = [i for i in inscricoes if i.id not in panorama["participantes"]]
    if fora:
        # **A causa sai do panorama**, que já a classificou — e não de uma segunda consulta. Dizer
        # "foi eliminada ou aguarda a anterior" a quem a faixa do corte não alcançou afirmaria o
        # que não aconteceu: ele foi considerado, tem posição na ordem, e a norma publicada o
        # deixou de fora (014, FR-210, UX-025, E2E14-008).
        cortadas = [i for i in fora if panorama["estados"].get(i.id, (None,))[0] == FORA_DO_CORTE]
        if any(panorama["estados"].get(i.id, (None, None))[1] == AGUARDANDO_O_CORTE for i in fora):
            raise DomainError("inscricao_fora_da_etapa", ESPERA_O_CORTE, 422, campo="inscricao_id")
        # A 163, pela mesma razão: quem a Etapa não alcança ouve isso, e não a eliminação (FR-6976).
        if any(panorama["estados"].get(i.id, (None,))[0] == FORA_DO_ALCANCE for i in fora):
            raise DomainError(
                "inscricao_fora_da_etapa", FORA_DO_ALCANCE_RECUSA, 422, campo="inscricao_id"
            )
        raise DomainError(
            "inscricao_fora_da_etapa",
            (
                FORA_DA_FAIXA
                if len(cortadas) == len(fora)
                else NAO_PARTICIPA + (E_TAMBEM_FORA if cortadas else "")
            ),
            422,
            campo="inscricao_id",
        )
    return inscricoes


SEM_REAVALIACAO = "a reavaliação determinada por recurso ainda não foi concluída por um avaliador"
REAVALIACAO_COLEGIADA = (
    "a reavaliação determinada não está disponível contra o Resultado de uma Etapa colegiada"
)
MANTIDO = (
    "resultado mantido: a reavaliação saiu pior, e o recurso não pode agravar a situação de quem "
    "recorreu; a avaliação fica registrada e a reavaliação, concluída"
)
MENOR_E_MAIS_FAVORAVEL = (
    "a reavaliação deu pontuação menor que a do resultado protegido, e mesmo assim melhoraria a "
    "situação de quem recorreu, porque a regra da Etapa mudou; o resultado não é superado nem a "
    "reavaliação, encerrada"
)
MOTIVO_DA_REAVALIACAO = (
    "Resultado corrigido em cumprimento da decisão de reavaliação no recurso {protocolo}"
)


def _decisao_a_cumprir(panorama, inscricao, estado):
    """A decisão de reavaliação que esta consolidação cumpre, ou `None`.

    **É a única porta pela qual consolidar cria sucessor** (FR-068). Ela se abre apenas onde há,
    para aquele par, decisão dessa espécie ainda não cumprida — e é por isso que a pergunta é feita
    ao panorama, que já a respondeu para a Etapa inteira numa consulta só, e não ao banco por linha.
    """
    if estado != REAVALIACAO:
        return None
    return next(
        (
            decisao
            for (identidade, _etapa), decisao in panorama["reavaliacoes"].items()
            if identidade == inscricao.id
        ),
        None,
    )


def _conclusao_a_consolidar(panorama, inscricao, cumprindo):
    """A conclusão elegível — e, no cumprimento, a **nova** avaliação, que pode ainda não existir.

    Determinar reavaliação não a produz: alguém precisa avaliar. **A avaliação que fundamentou o
    Resultado protegido é excluída aqui**, e não deixada para a trigger: sem isso, consolidar em
    cumprimento reconsolidaria a mesma nota como se fosse a reavaliação, e o que chegaria ao
    operador seria um erro de banco em vez da frase que diz o que falta.

    **E só a concluída depois da decisão**: a que encerrou uma reavaliação anterior com o resultado
    mantido continua elegível, e contada aqui encerraria a segunda sem ninguém reavaliar.

    Mais de uma nova é o mesmo caso ambíguo de sempre — escolher uma seria o sistema decidindo qual
    nota vale.
    """
    conclusoes = panorama["elegiveis"].get(inscricao.id, [])
    if cumprindo is not None:
        original = getattr(cumprindo.resultado_protegido, "avaliacao_id", None)
        conclusoes = [
            item
            for item in conclusoes
            if item.avaliacao_id != original and item.concluida_em > cumprindo.decidido_em
        ]
    if len(conclusoes) != 1:
        return None
    return conclusoes[0]


def _pioraria(cumprindo, efeito, conclusao):
    from processo_seletivo.recursos.domain.pejus import piora

    protegido = cumprindo.resultado_protegido
    if protegido is None:
        return False
    return piora(protegido=protegido, consequencia=efeito, pontuacao=conclusao.pontuacao)


class Consolidavel:
    """Uma inscrição que virará Resultado, com o que dela já está decidido."""

    def __init__(
        self,
        inscricao,
        conclusao,
        cumprindo,
        efeito,
        causa,
        linha="",
        comprovacao=None,
        mantido=False,
    ):
        self.inscricao = inscricao
        self.conclusao = conclusao
        self.cumprindo = cumprindo
        self.efeito = efeito
        self.causa = causa
        # A linha da deliberação na conferência (165, UX-752): vazia fora da Etapa colegiada.
        self.linha_da_deliberacao = linha
        # O que se pode registrar sobre o grupo de prioridade (204): `None` fora da Etapa que o
        # Edital indicou para comprová-lo.
        self.comprovacao = comprovacao
        # A reavaliação que saiu pior: o ato a encerra, e nenhum Resultado nasce (018, FR-073).
        self.mantido = mantido

    def __repr__(self):
        return f"Consolidavel({self.inscricao}, {self.efeito!r})"


def _planejar(etapa, panorama, inscricoes, conteudo=None):
    """O que a consolidação fará com cada inscrição da seleção — sem fazer nada.

    **Uma regra só para o ato e para a tela que o precede.** Consolidar é irreversível e a V1 não
    oferece anulação, de modo que a confirmação precisa declarar o alcance antes; e uma previsão
    escrita à parte seria uma segunda regra, livre para divergir da primeira justamente no caso em
    que isso importa — o cumprimento de decisão, que o panorama classifica como não-pronta e que
    **é** consolidável. A tela diria "será recusada" sobre o que seria criado.

    Nenhuma consulta: tudo sai do panorama, que já respondeu pela Etapa inteira de uma vez.
    """
    from processo_seletivo.verificacao.application import ganchos

    consolidaveis, recusas = [], []
    # **As inscrições em modo vídeo** (166, FR-7136): uma consulta, só na Etapa que admite o vídeo.
    inscricoes = list(inscricoes)
    pelo_video = ganchos.em_modo_video_na_selecao(etapa, inscricoes)
    for inscricao in inscricoes:
        estado, motivo = panorama["estados"][inscricao.id]
        cumprindo = _decisao_a_cumprir(panorama, inscricao, estado)
        if estado != PRONTA and cumprindo is None:
            recusas.append(Recusa(inscricao, motivo))
            continue
        if deliberacao.colegiada(etapa):
            # **A Etapa colegiada delibera** (165, T-009). O cumprimento de reavaliação não chega
            # aqui — o julgamento o recusa antes de gravar (D-007) —, e se chegasse seria recusado
            # pela mesma frase, e não consolidado pela regra de uma avaliação.
            if cumprindo is not None:
                recusas.append(Recusa(inscricao, REAVALIACAO_COLEGIADA))
                continue
            conclusoes = panorama["elegiveis"].get(inscricao.id, [])
            conclusao = deliberacao.Deliberacao(
                regra=deliberacao.regra_publicada(etapa),
                sentidos=tuple(str(item.sentido) for item in conclusoes),
                pareceres=tuple(item.avaliacao_id for item in conclusoes),
            )
            if inscricao.id in pelo_video and conclusao.sentido == str(Sentido.DESFAVORAVEL):
                # **O vídeo só confirma** (166, R-11, FR-7138): a deliberação pelo vídeo que não
                # confirma não vira Resultado — encaminha à entrevista ao vivo, por ato da
                # presidência.
                recusas.append(Recusa(inscricao, ganchos.ENCAMINHAR_AO_VIVO))
                continue
        else:
            conclusao = _conclusao_a_consolidar(panorama, inscricao, cumprindo)
        if conclusao is None:
            recusas.append(Recusa(inscricao, SEM_REAVALIACAO))
            continue
        efeito, causa = consequencia(etapa, conclusao)
        if efeito == ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA:
            # **O motivo diz a reserva perdida e a ampla mantida** (164, FR-7008): lido depois, por
            # si, ele precisa dizer o que aconteceu, e "a avaliação concluiu Indeferido" deixaria o
            # titular achando que saiu do certame. A regra não conhece a inscrição; quem a conhece
            # completa a frase, sem consulta — a denominação vem do conteúdo já lido.
            causa = efeito_do_desfecho.motivo_com_a_reserva(
                causa, nome_da_modalidade(conteudo, inscricao.profile_id, inscricao.modality_id)
            )
        if cumprindo is not None and _pioraria(cumprindo, efeito, conclusao):
            # **A vedação de piora alcança este caminho** (FR-073). A nova Avaliação fica
            # registrada — ela é o juízo do avaliador, e apagá-la seria mentir sobre o que ele
            # concluiu —, mas o seu Resultado não vira sucessor. Sem isto, a reavaliação
            # ordenada seria a porta dos fundos da *non reformatio*.
            #
            # **Mas a reavaliação terminou**, e isso também é consolidado: recusar aqui deixava a
            # decisão pendente para sempre, e com ela o definitivo e o encerramento do Edital.
            #
            # A exceção é a nota menor que melhora a consequência, com a mínima retificada no meio:
            # dizer "saiu pior" seria falso, e o ato não se desfaz. Essa continua pendente.
            if efeito_do_desfecho.mais_grave(cumprindo.resultado_protegido.consequencia, efeito):
                recusas.append(Recusa(inscricao, MENOR_E_MAIS_FAVORAVEL))
                continue
            consolidaveis.append(
                Consolidavel(
                    inscricao,
                    conclusao,
                    cumprindo,
                    cumprindo.resultado_protegido.consequencia,
                    MANTIDO,
                    mantido=True,
                )
            )
            continue
        linha = (
            deliberacao.linha_da_conferencia(etapa, conclusao)
            if isinstance(conclusao, deliberacao.Deliberacao)
            else ""
        )
        comprovacao = comprovacao_do_grupo.da_inscricao(
            conteudo,
            etapa["id"],
            inscricao,
            protegido=cumprindo.resultado_protegido if cumprindo is not None else None,
        )
        consolidaveis.append(
            Consolidavel(inscricao, conclusao, cumprindo, efeito, causa, linha, comprovacao)
        )
    return consolidaveis, recusas


NADA_PRONTO = "Nenhuma inscrição desta Etapa está pronta para consolidar agora."


def _plano_do_lote(edital, etapa_id, ids):
    """`(etapa, consolidáveis, recusas)` para aquela seleção, na Etapa vigente.

    **Uma leitura do panorama, antes do laço.** Elegíveis, Resultados existentes e conjuntos da
    progressão saem daqui; dentro do laço não há consulta nenhuma.

    `ids=None` é o alcance **todas as prontas da Etapa**, e ele sai do mesmo panorama que conta o
    "N prontas para consolidar" da tela: um segundo critério para o mesmo conjunto daria ao botão um
    número e à conferência outro.
    """
    etapa, vigentes, conteudo = _etapa_vigente_ou_404(edital, etapa_id)
    panorama = panorama_da_etapa(
        edital=edital, etapa=etapa, etapas_vigentes=vigentes, conteudo=conteudo
    )
    bloqueio = panorama["bloqueio_da_etapa"]
    if bloqueio is not None:
        # Bloqueio da **Etapa inteira** é erro do pedido: nenhuma inscrição dela pode ser
        # consolidada, e recusar linha a linha repetiria a mesma frase mil vezes (FR-015).
        raise DomainError(bloqueio[0], bloqueio[1].capitalize() + ".", 422)
    if ids is None:
        # **Só as prontas**, e não também o cumprimento de decisão de reavaliação, que o panorama
        # classifica à parte e que também é consolidável. Cada um desses sucede um Resultado
        # protegido por recurso (FR-068), e chegar a ele pelo botão de um número que não o conta
        # seria consolidá-lo sem que ninguém o tivesse pedido; ele continua pela seleção.
        ids = [
            identidade
            for identidade, (estado, _motivo) in panorama["estados"].items()
            if estado == PRONTA
        ]
        if not ids:
            raise DomainError("nada_pronto", NADA_PRONTO, 422)
    inscricoes = _inscricoes_da_selecao(edital, ids, panorama)
    return (etapa, *_planejar(etapa, panorama, inscricoes, conteudo))


def planejar(*, edital, etapa_id, inscricao_ids=None):
    """`(etapa, consolidáveis, recusas)` — a entrada pública do plano, para quem age sobre ele.

    O encaminhamento à entrevista ao vivo (166) separa as inscrições pelo motivo da recusa que este
    plano declara, e precisa da mesma leitura que a conferência faz. Por aqui, e não por
    `_plano_do_lote`: o plano continua sendo um só, e o contrato com quem o usa fica nomeado.
    """
    ids = None if inscricao_ids is None else [identificador(i) for i in inscricao_ids]
    return _plano_do_lote(edital, etapa_id, ids)


def edital_do_processo(processo, edital_id):
    """O Edital do Processo travado pelo comando, ou a recusa de recurso inexistente."""
    return _edital_do_processo(processo, edital_id)


def _selecao_exigida(inscricao_ids):
    ids = [identificador(i) for i in inscricao_ids]
    if not ids:
        raise DomainError(
            "selecao_vazia",
            "Selecione ao menos uma inscrição para consolidar.",
            422,
            campo="inscricao_id",
        )
    return ids


def prever(*, edital, etapa_id, inscricao_ids):
    """O alcance do ato, lido sem praticá-lo — o que vira Resultado e o que fica de fora, e por quê.

    Custa um panorama, e ele é relido no ato: a confirmação não guarda o que viu, e o que vale é o
    estado do instante em que o ato acontece. Declarar o alcance sobre uma leitura velha seria
    prometer o que a transação seguinte não precisa cumprir — a recusa que aparece depois continua
    sendo a palavra final, e é por isso que ela não sumiu da tela de destino.

    A autorização é de quem chama: aqui não há ato a praticar, e a porta da Etapa já foi conferida
    por quem chegou até esta leitura.
    """
    return _plano_do_lote(edital, etapa_id, _selecao_exigida(inscricao_ids))


def prever_as_prontas(*, edital, etapa_id):
    """O alcance de consolidar **todas as prontas da Etapa**, e não as da página da listagem.

    A página de 25 é da leitura, e não do ato: a confirmação já declara o alcance, e declarar 600
    não protege menos que declarar 25 — só pedia 24 atos da presidência para uma decisão só (013,
    FR-018, SC-002). O que esta leitura fixa são as **identidades**: a conferência as mostra, a
    confirmação as devolve, e o ato consolida essas, e não "as que estiverem prontas" no instante
    dele. Resolver o conjunto de novo no ato consolidaria quem ficou pronto entre as duas telas sem
    que a presidência o tivesse visto — e a mesma chave, sobre outro conjunto, deixaria de ser a
    repetição do mesmo ato (FR-021, FR-022).

    **Um ato, e não blocos.** Medido em 27/09 contra PostgreSQL: 600 inscrições consolidam em
    ~0,21 s, e a trava do Processo fica presa o mesmo tanto; 2719, o maior recorte da amostra, em
    ~0,85 s. O custo é linear — um Resultado e um evento por linha — e cabe numa transação com
    folga, de modo que dividi-la só abriria a janela em que metade da decisão existe.
    """
    return _plano_do_lote(edital, etapa_id, None)


def consolidar(
    *,
    actor,
    processo_id,
    edital_id,
    etapa_id,
    inscricao_ids,
    idempotency_key,
    correlation_id,
    grupos=None,
):
    """Cria o Resultado das inscrições prontas, e declara por que as demais ficaram de fora.

    `grupos` é `{id da inscrição: {"grupo", "motivo"}}`, na Etapa que comprova o grupo de prioridade
    (204, FR-10824). Quem não vem comprovou o declarado. A recusa sobre um grupo é **erro do
    pedido**, e desfaz o lote: consolidar os outros gravaria, sem volta, metade do que a presidência
    conferiu.
    """
    ids = _selecao_exigida(inscricao_ids)
    grupos = {str(inscricao): dict(dito) for inscricao, dito in (grupos or {}).items()}
    with comando_de_comissao(
        actor=actor,
        processo_id=processo_id,
        operation=ATO,
        payload={
            "etapa": str(etapa_id),
            "inscricoes": sorted(str(i) for i in ids),
            # O que se decidiu do grupo é parte do pedido: a mesma chave com outro grupo não é a
            # repetição do mesmo ato.
            **({"grupos": grupos} if grupos else {}),
        },
        idempotency_key=idempotency_key,
    ) as ctx:
        edital = _edital_do_processo(ctx.processo, edital_id)
        if ctx.repetido:
            # Antes de qualquer trabalho: a repetição devolve o desfecho original, e não um
            # recálculo que responderia "zero criados" sobre um estado que já mudou (FR-021).
            return ctx.desfecho_anterior
        # **A mesma regra que a confirmação declarou**, relida aqui: o que vale é o estado do
        # instante do ato, e não o que a tela anterior viu.
        etapa, consolidaveis, recusas = _plano_do_lote(edital, etapa_id, ids)
        # O gate vem depois de validar a seleção pelo contrato antigo e antes da primeira escrita
        # (182, FR-8434). Assim, uma inscrição de outro Edital continua sendo erro do pedido, em vez
        # de receber a recusa de participação que só faz sentido para este certame.
        from processo_seletivo.coincidencias.application.divergencias import RESULTADO
        from processo_seletivo.coincidencias.application.participacao import (
            exigir_inscricoes_efetivas,
        )

        exigir_inscricoes_efetivas(
            edital=edital,
            inscricao_ids=ids,
            instante=ctx.now,
            operacao="consolidar os resultados",
            ator=actor,
            cadeia=RESULTADO,
            corrige_cadeia=True,
        )

        criados = []
        # **A versão da regra aplicada é a vigente no ato** (165, D-006), lida uma vez e só quando
        # há deliberação: os pareceres podem ter sido concluídos sob versões diferentes, todas
        # compatíveis com ela, e o Resultado cita a cuja regra aplicou.
        versao_vigente = None
        if any(isinstance(item.conclusao, deliberacao.Deliberacao) for item in consolidaveis):
            from processo_seletivo.publicacoes.application.selectors import selecao_publica

            versao_vigente = selecao_publica(edital_id=edital.id)
        for item in consolidaveis:
            if item.mantido:
                _manter(item, etapa, ctx, actor, correlation_id, idempotency_key)
                criados.append(item.cumprindo.resultado_protegido)
                continue
            grupo, motivo_do_grupo = comprovacao_do_grupo.decidir(
                item.comprovacao, grupos.get(str(item.inscricao.id)), item.inscricao
            )
            item.grupo = {"grupo_comprovado_id": grupo, "motivo_do_grupo": motivo_do_grupo}
            if isinstance(item.conclusao, deliberacao.Deliberacao):
                criados.append(_criar_deliberado(item, edital, etapa, versao_vigente, ctx, actor))
                _auditar_consolidacao(
                    actor, ctx, criados[-1], etapa, item, correlation_id, idempotency_key
                )
                continue
            inscricao, conclusao, cumprindo = item.inscricao, item.conclusao, item.cumprindo
            efeito, causa = item.efeito, item.causa
            resultado = ResultadoEtapa.objects.create(
                inscricao=inscricao,
                edital=edital,
                etapa_id=etapa["id"],
                origem=ResultadoEtapa.Origem.AVALIACAO,
                # A identidade basta: o Resultado guarda a chave estrangeira, e materializar o
                # modelo da fonte para gravá-la traria o Edital inteiro em JSON junto (T-011).
                avaliacao_id=conclusao.avaliacao_id,
                # A versão **da fonte**, copiada e não inventada: a trigger recusa qualquer outra.
                # Pela mesma razão que acima, a identidade basta — materializar a Versão
                # Consolidada traria o Edital inteiro em JSON por linha do lote (D-1).
                versao_id=conclusao.versao_id,
                # A conclusão é **copiada conforme a forma**, e não convertida: o indeferimento
                # não vira zero, e a nota não vira sentido (013, D-008, FR-016).
                forma=conclusao.forma,
                pontuacao=conclusao.pontuacao,
                sentido=conclusao.sentido,
                consequencia=efeito,
                motivo=causa,
                consolidado_em=ctx.now,
                consolidado_por=actor.subject,
                # A **exceção única**: fora do cumprimento de decisão, estes três campos são vazios
                # e a consolidação continua recusando o par que já tem Resultado vigente (FR-055).
                resultado_anterior=(
                    cumprindo.resultado_protegido if cumprindo is not None else None
                ),
                motivo_da_superacao=(
                    MOTIVO_DA_REAVALIACAO.format(protocolo=cumprindo.recurso.protocolo)
                    if cumprindo is not None
                    else ""
                ),
                decisao=cumprindo,
                **item.grupo,
            )
            criados.append(resultado)
            # Um evento por Resultado, inclusive no lote: a trilha responde por agregado, e "qual
            # foi a consequência desta inscrição, e quem a produziu" é a pergunta que ela existe
            # para responder. **Sem pontuação e sem parecer** — a assinatura de `auditar` não tem
            # por onde eles caberem, e a omissão é de projeto (FR-040).
            _auditar_consolidacao(
                actor, ctx, resultado, etapa, item, correlation_id, idempotency_key
            )
        declarado = resultado_declarado(criados, recusas, "consolidada")
        declarado["mantidas"] = sum(item.mantido for item in consolidaveis)
        ctx.concluir_sem_resultado(201, declarado)
        return declarado


__all__ = [
    "ATO",
    "CONSOLIDAR",
    "NADA_PRONTO",
    "Consolidavel",
    "Recusa",
    "consolidar",
    "edital_do_processo",
    "planejar",
    "prever",
    "prever_as_prontas",
]


def _manter(item, etapa, ctx, actor, correlation_id, idempotency_key):
    """Encerra a reavaliação que saiu pior, com o Resultado protegido intacto (018, FR-073).

    **Um ato sobre a decisão, e não um Resultado sucessor**: a fonte dele seria a nova avaliação,
    com a nota pior, e o banco exige que os dois digam o mesmo. A nota não entra no motivo, pela
    mesma razão do resto da trilha (FR-040 da `013`).
    """
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=REAVALIACAO_MANTIDA,
        aggregate=item.cumprindo,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=(
            f"Reavaliação determinada no recurso {item.cumprindo.recurso.protocolo} concluída na "
            f"Etapa {etapa.get('name') or etapa['id']}, com o resultado mantido: a nova avaliação "
            "não pode agravar a situação de quem recorreu."
        ),
        idempotency_key=idempotency_key,
        com_ato_administrativo=True,
    )


def _criar_deliberado(item, edital, etapa, versao, ctx, actor):
    """O Resultado `DELIBERACAO` e os seus N pareceres, na mesma transação (165, T-005, T-006).

    O Resultado primeiro: o gatilho do parecer confere a origem dele. A contagem é conferida no
    `COMMIT`, pelo gatilho adiável, contra os pareceres ligados — e é por isso que os dois podem
    nascer em duas instruções sem que um Resultado sem pareceres sobreviva.
    """
    conclusao = item.conclusao
    # A guarda da R-11 no ato, e não só no plano (166, FR-7139): a chamada direta também é recusada.
    from processo_seletivo.verificacao.application import ganchos

    ganchos.recusar_desfavoravel_pelo_video(
        edital=edital,
        etapa_id=etapa["id"],
        inscricao_id=item.inscricao.id,
        sentido=conclusao.sentido,
    )
    resultado = ResultadoEtapa.objects.create(
        inscricao=item.inscricao,
        edital=edital,
        etapa_id=etapa["id"],
        origem=ResultadoEtapa.Origem.DELIBERACAO,
        avaliacao=None,
        versao_id=versao.id,
        forma=conclusao.forma,
        pontuacao=None,
        sentido=conclusao.sentido,
        consequencia=item.efeito,
        motivo=item.causa,
        consolidado_em=ctx.now,
        consolidado_por=actor.subject,
        regra_de_deliberacao=deliberacao.PUBLICADO[conclusao.regra],
        favoraveis=conclusao.favoraveis,
        desfavoraveis=conclusao.desfavoraveis,
        **item.grupo,
    )
    ParecerDaDeliberacao.objects.bulk_create(
        ParecerDaDeliberacao(resultado=resultado, avaliacao_id=avaliacao_id)
        for avaliacao_id in conclusao.pareceres
    )
    return resultado


def _auditar_consolidacao(actor, ctx, resultado, etapa, item, correlation_id, idempotency_key):
    """O evento da consolidação, nos dois ramos: a consequência, e nunca a nota, o parecer, a regra
    nem a contagem (FR-040 da `013`, FR-7060). O grupo de prioridade não comprovado entra pelo nome,
    porque é outra decisão no mesmo ato (204, FR-10825); o motivo dele fica no Resultado."""
    comprovado = next(
        (
            opcao["name"]
            for opcao in (item.comprovacao.opcoes if item.comprovacao else ())
            if str(opcao["id"]) == str(resultado.grupo_comprovado_id)
        ),
        "",
    )
    auditar(
        actor=actor,
        permissao=ctx.base.permissao,
        operation=CONSOLIDAR,
        aggregate=resultado,
        now=ctx.now,
        correlation_id=correlation_id,
        reason=(
            f"Resultado da Etapa {etapa.get('name') or etapa['id']} para a inscrição "
            f"{item.inscricao.protocolo or item.inscricao.id}: {item.efeito.lower()}."
            + (f" Grupo de prioridade considerado: {comprovado}." if comprovado else "")
        ),
        idempotency_key=idempotency_key,
    )
