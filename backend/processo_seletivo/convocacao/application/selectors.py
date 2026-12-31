"""A leitura do recorte da convocação: a fila, o estado de cada chamada, e o histórico (019).

**Os números de ocupação não são calculados aqui** (`UX-035`, `SC-092`). Eles vêm de
`ocupacao.application.selectors.ocupacao_do_recorte`, que é quem responde *"quantas estão
ocupadas"*. Esta feature lê o conjunto de ocupantes para saber **quem** já está servido — que é
outra pergunta —, e nunca afirma a contagem por conta própria.

**Tudo por conjunto, e nunca uma consulta por convocação** (`SC-088`, `SC-090`). O modo de errar
aqui é invisível com 40 pessoas e mata com 1.000: a tela do recorte carrega convocações, desfechos e
comunicações de uma vez, e o custo não cresce com o número de chamadas praticadas.

**Vigente é derivada.** A convocação vigente é a que ninguém sucedeu, como a apuração da `016` e o
corte da `014`; e o estado do prazo é calculado a cada leitura, e não guardado — coluna exigiria
`UPDATE` em tabela append-only, e o relógio andaria dentro de um ato imutável.
"""

from dataclasses import dataclass

from django.db.models import Prefetch
from django.utils import timezone

from processo_seletivo.convocacao.domain import fila, nomes, prazo, vocabulario_do_canal
from processo_seletivo.convocacao.models import Convocacao, DesfechoDaConvocacao
from processo_seletivo.ocupacao.application import efeitos as efeitos_de_ocupacao
from processo_seletivo.ocupacao.application import selectors as ocupacao_selectors
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain.nomes import ALCANCE_RECORTE
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMA_POR_PUBLICACAO
from processo_seletivo.resultados.application.prontidao import sem_a_verificacao
from processo_seletivo.shared.leitura_unica import uma_vez


def convocacoes_do_recorte(*, edital, perfil_id, marco_id, lista_id=None):
    """Todas as convocações do recorte, com desfecho e comunicações já carregados.

    **`prefetch_related`, e não acesso preguiçoso na alça do laço.** Cada convocação tem no máximo
    um desfecho e algumas comunicações; buscá-los por linha custaria duas consultas por pessoa
    chamada, e é exatamente o crescimento que a `SC-090` proíbe.
    """
    return list(
        Convocacao.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
        .select_related("apuracao")
        .prefetch_related("desfechos", "comunicacoes", "sucessoras")
        .order_by("criado_em", "id")
    )


def vigentes(convocacoes):
    """As que ninguém sucedeu. Correção é sucessão, e a sucedida continua legível."""
    return [c for c in convocacoes if not c.sucessoras.all()]


def desfecho_de(convocacao):
    """O desfecho **vigente** da convocação, ou `None` — o que ninguém sucedeu nem negou.

    **Vigente, e não "o único"**: um fato posterior sucede o desfecho sem apagá-lo, e é assim que o
    cancelamento por inércia alcança quem havia aceitado (`US5`). A `FR-273` continua valendo — há
    no máximo um vigente —, e a cadeia inteira continua legível no histórico.

    **O não atendimento tornado sem efeito não vale** (212, FR-11603): volta a valer o que ele havia
    sucedido, ou nada, e então a chamada está em aberto de novo.
    """
    atual = ultimo_registrado(convocacao)
    if atual is None or not atual.sem_efeito:
        return atual
    por_id = {d.id: d for d in convocacao.desfechos.all()}
    while atual is not None and atual.sem_efeito:
        atual = por_id.get(atual.desfecho_anterior_id)
    return atual


def ultimo_registrado(convocacao):
    """A ponta da cadeia de desfechos, valha ela ou não: é a ela que o próximo sucede (212)."""
    desfechos = list(convocacao.desfechos.all())
    sucedidos = {d.desfecho_anterior_id for d in desfechos if d.desfecho_anterior_id}
    pontas = [d for d in desfechos if d.id not in sucedidos]
    return max(pontas, key=lambda d: d.registrado_em) if pontas else None


def reaberta(convocacao):
    """O último registro foi um não atendimento que a comissão tornou sem efeito (212).

    Vale até a correção da convocação, que é outra linha e nasce sem registro, ou até outro
    desfecho.
    """
    ultimo = ultimo_registrado(convocacao)
    return ultimo is not None and ultimo.sem_efeito


def a_que_vale(mais_recentes_primeiro):
    """Entre as convocações vigentes de **uma** pessoa, a que as telas dela e o setor leem (212).

    **A mais recente, e dentro de uma lista sempre ela** (117). O que muda é entre listas: se a mais
    recente se encerrou sem incluir, cede à que está em aberto, ou ao aceite registrado **depois**
    desse encerramento. Sem isso, a chamada reaberta pela revisão ficava atrás de outra já
    indeferida, e a pessoa aceita ocupava a vaga sem chegar ao setor.

    **O aceite anterior ao encerramento não volta**: se o indeferimento numa lista alcança o aceite
    noutra, quem registra é quem diz (decisão do usuário de 24/12/2026, ainda sem entrega), e a
    leitura não pode presumir.

    Lê só o `prefetch` de `desfechos`.
    """
    por_lista = {}
    for convocacao in mais_recentes_primeiro:
        lista = (convocacao.perfil_id, convocacao.marco_id, convocacao.lista_id)
        por_lista.setdefault(lista, convocacao)
    primeira, *outras = por_lista.values()
    encerrou = desfecho_de(primeira)
    if encerrou is None or encerrou.especie in nomes.DESFECHOS_QUE_INCLUEM:
        return primeira
    for outra in outras:
        dela = desfecho_de(outra)
        if dela is None:
            return outra
        # A chamada que teve registro revisto vale desde a revisão, e não desde o aceite: a revisão
        # só cabe com a outra lista já encerrada (223).
        revista = any(d.sem_efeito for d in outra.desfechos.all())
        depois = revista or _desde(outra, dela) > _desde(primeira, encerrou)
        if dela.especie in nomes.DESFECHOS_QUE_INCLUEM and depois:
            return outra
    return primeira


def _desde(convocacao, vigente):
    """Quando a chamada passou a ter o sentido que tem: incluir, ou não incluir.

    **O registro que corrige o texto e mantém o sentido não muda o instante** (212): corrigir o
    fundamento de um indeferimento antigo o poria depois do aceite da outra lista, e tiraria do
    setor quem ninguém voltou a decidir.
    """
    por_id = {d.id: d for d in convocacao.desfechos.all()}
    inclui = vigente.especie in nomes.DESFECHOS_QUE_INCLUEM
    primeiro = vigente
    anterior = por_id.get(vigente.desfecho_anterior_id)
    while anterior is not None:
        if not anterior.sem_efeito:
            if (anterior.especie in nomes.DESFECHOS_QUE_INCLUEM) != inclui:
                break
            primeiro = anterior
        anterior = por_id.get(anterior.desfecho_anterior_id)
    return primeiro.registrado_em


@uma_vez
def chamada_em_aberto(inscricao):
    """A convocação vigente **sem desfecho** desta Inscrição, ou `None` (029, `FR-373`).

    **Em aberto, e não vigente** — a distinção é a mesma que `convocar.py::_em_aberto_da_pessoa`
    registra, e é a que faz a diferença: uma convocação com desfecho continua **vigente**, porque
    ninguém a sucedeu, mas está **concluída** — a pessoa respondeu, ou a Administração concluiu por
    ela. A primeira versão daquele bloqueio olhava só a vigência e produziu um beco; ler só a
    vigência aqui abriria o requerimento para quem já teve a chamada desfechada.

    **Esta função existe para haver uma fonte só.** A `029` a consome para decidir se o requerimento
    abre e se um sucessor pode nascer; escrever o predicado de novo lá dentro faria duas leituras de
    "em aberto" que divergiriam na primeira mudança — e o preço dessa divergência já foi pago uma
    vez nesta feature.
    """
    convocacoes = vigentes(
        Convocacao.objects.filter(inscricao=inscricao)
        .prefetch_related("desfechos", "sucessoras", "comunicacoes")
        .order_by("-criado_em")
    )
    # **Só a visível ao candidato** (125, FR-3986, D-003): quem consulta aqui é o Requerimento de
    # Matrícula, que é do portal; a chamada por publicação ainda não publicada não abre nada. A
    # gestão, que vê toda convocação, não passa por esta função.
    visiveis = visiveis_ao_candidato(convocacoes)
    for convocacao in convocacoes:
        if desfecho_de(convocacao) is None and convocacao.id in visiveis:
            return convocacao
    return None


# --- A visibilidade ao candidato (125) ---------------------------------------------------------


def forma_do_perfil(profiles, perfil_id):
    """A forma de comunicar que um Perfil declarou, de uma lista `profiles` de versão publicada.

    `None` quando o Perfil não declarou forma, ou declarou uma desconhecida — e nunca a publicação
    por omissão, pela mesma razão de `comunicar.forma_declarada`, que lê daqui.
    """
    from processo_seletivo.classificacao.domain.universo import por_identidade
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMAS_DE_CONVOCACAO

    forma = (por_identidade(profiles, perfil_id) or {}).get("callForm")
    return forma if forma in FORMAS_DE_CONVOCACAO else None


def _comunicada(convocacao):
    """Tem comunicação bem-sucedida? Lê só o que estiver no `prefetch` de `comunicacoes`."""
    return any(
        c.resultado == "ENVIADA" and c.enviado_em is not None for c in convocacao.comunicacoes.all()
    )


def visiveis_ao_candidato(convocacoes):
    """Os `id` das convocações que o portal pode mostrar ao candidato (125, FR-3981).

    **Visível** é a convocação cuja forma citada não é a publicação, ou cuja cadeia de correções —
    ela ou uma anterior — já teve comunicação bem-sucedida, em qualquer forma (D-001). A convocação
    por publicação que ninguém publicou ainda **não existe para o candidato**: na publicação, quem
    convoca é a publicação, e o portal não pode anunciar o ato antes do ato oficial (1ª decisão).

    **A gestão não passa por aqui**: ela vê toda convocação, e diz quando o candidato ainda não vê.

    **Por conjunto, e só paga quem não foi comunicada** (FR-3990, R-002). As comunicações vêm do
    `prefetch` de quem chama; sem convocação pendente, nenhuma consulta. Com alguma, até três: a
    cadeia das inscrições em questão, as comunicadas entre elas, e os `profiles` das versões citadas
    — nunca o conteúdo inteiro, que é o Edital todo. Cada convocação lida no terceiro passo recebe a
    forma em `forma_lida`, para que o vocabulário da tela não a leia de novo.
    """
    from processo_seletivo.convocacao.models import ComunicacaoEmitida
    from processo_seletivo.publicacoes.models import VersaoConsolidada

    convocacoes = list(convocacoes)
    pendentes = [c for c in convocacoes if not _comunicada(c)]
    visiveis = {c.id for c in convocacoes if _comunicada(c)}
    if not pendentes:
        return visiveis

    # **A cadeia**, percorrida em memória: a correção não tem profundidade máxima (a `121` corrige a
    # correção), e subir elo a elo pelo banco custaria uma consulta por elo.
    pela_cadeia = set()
    if any(c.convocacao_anterior_id for c in pendentes):
        inscricoes = {c.inscricao_id for c in pendentes}
        anterior_de = dict(
            Convocacao.objects.filter(inscricao_id__in=inscricoes).values_list(
                "id", "convocacao_anterior_id"
            )
        )
        comunicadas = set(
            ComunicacaoEmitida.objects.filter(
                convocacao__inscricao_id__in=inscricoes,
                resultado="ENVIADA",
                enviado_em__isnull=False,
            ).values_list("convocacao_id", flat=True)
        )
        for convocacao in pendentes:
            atual, vistos = convocacao.convocacao_anterior_id, set()
            while atual is not None and atual not in vistos:
                if atual in comunicadas:
                    pela_cadeia.add(convocacao.id)
                    break
                vistos.add(atual)
                atual = anterior_de.get(atual)
    visiveis |= pela_cadeia

    restantes = [c for c in pendentes if c.id not in pela_cadeia]
    if restantes:
        profiles = dict(
            VersaoConsolidada.objects.filter(id__in={c.versao_id for c in restantes}).values_list(
                "id", "content__profiles"
            )
        )
        for convocacao in restantes:
            convocacao.forma_lida = forma_do_perfil(
                profiles.get(convocacao.versao_id), convocacao.perfil_id
            )
            # Sem forma declarada a convocação não pode ser comunicada, e continua como sempre foi:
            # a 1ª decisão alcança só a publicação.
            if convocacao.forma_lida != FORMA_POR_PUBLICACAO:
                visiveis.add(convocacao.id)
    return visiveis


def visivel_ao_candidato(convocacao):
    """A FR-3981 para uma convocação só — nos comandos do portal, que leem uma de cada vez."""
    return convocacao.id in visiveis_ao_candidato([convocacao])


def ha_convocacao_visivel_no_recorte(*, edital, perfil_id):
    """O certame chegou a convocar, **para o candidato**, neste Perfil? (125, FR-3984, R-003).

    É a pergunta que separa *"não há convocação"* de *"você não foi chamado"* (US6 da `019`).
    Contar as convocações que ninguém publicou diria a todo inscrito que a convocação começou antes
    de publicada — e diria ao próprio convocado que ele não foi chamado.
    """
    from processo_seletivo.publicacoes.models import VersaoConsolidada

    convocacoes = Convocacao.objects.filter(edital=edital, perfil_id=perfil_id)
    if convocacoes.filter(
        comunicacoes__resultado="ENVIADA", comunicacoes__enviado_em__isnull=False
    ).exists():
        return True
    # As versões citadas são poucas — uma por Retificação —, e de cada uma só os `profiles`.
    versoes = VersaoConsolidada.objects.filter(id__in=convocacoes.values("versao_id")).values_list(
        "content__profiles", flat=True
    )
    return any(forma_do_perfil(p, perfil_id) != FORMA_POR_PUBLICACAO for p in versoes)


@uma_vez
def vigentes_por_inscricao(inscricao_ids):
    """A convocação que o portal mostra de cada Inscrição pedida: `{inscricao_id: Convocacao}`.

    **A que vale, e não só a em aberto** (059, `D-001`; 212). `chamada_em_aberto`, acima,
    responde se o requerimento abre — e some com a convocação desfechada. O portal precisa dela
    também: quem atendeu continua vendo que foi chamado e o que se registrou. Esta é a regra que a
    tela da convocação já usava dentro da view; morar aqui é o que faz a lista, o acompanhamento e
    a tela mostrarem a **mesma** convocação (`FR-1100`).

    **Por conjunto, e em número fixo de consultas.** A lista de inscrições é o lugar onde uma
    leitura por item passa despercebida com três e mata com trezentas — o defeito que
    `tests/performance/test_area_do_candidato.py` existe para pegar. Inscrição sem
    convocação não aparece no dicionário; lista vazia não consulta nada.
    """
    if not inscricao_ids:
        return {}
    por_inscricao = {}
    lidas = list(
        Convocacao.objects.filter(inscricao_id__in=inscricao_ids, sucessoras__isnull=True)
        # **A anterior e as comunicações dela vêm junto** (121, R-008): a linha *"Convocação
        # substituída"* dos dados do ato as lê, e lidas por item quebrariam a contagem fixa que a
        # `118` mede. A anterior entra pelo `JOIN`; as comunicações dela custam uma consulta só
        # quando há alguma anterior, e nenhuma quando nenhuma vigente corrige outra.
        # A orientação do ato também pelo `JOIN` (214, FR-11876): as duas telas a leem.
        .select_related("convocacao_anterior", "orientacao")
        # O atestado do desfecho vem junto, pelo `JOIN` (156, R-002): a frase simples do
        # cancelamento por inércia diz o fato atestado, e lê-lo por item — ou numa consulta a mais
        # — quebraria a mesma contagem fixa.
        .prefetch_related(
            Prefetch("desfechos", DesfechoDaConvocacao.objects.select_related("atestado")),
            "comunicacoes",
            "convocacao_anterior__comunicacoes",
        )
        .order_by("-criado_em", "-id")
    )
    # **Só as visíveis ao candidato** (125, FR-3982, FR-1100 da `059` revista): a convocação por
    # publicação que ninguém publicou é ausente aqui, e por isso é ausente na lista, no
    # acompanhamento, na tela e no Requerimento ao mesmo tempo.
    visiveis = visiveis_ao_candidato(lidas)
    for convocacao in lidas:
        if convocacao.id in visiveis:
            por_inscricao.setdefault(convocacao.inscricao_id, []).append(convocacao)
    return {inscricao: a_que_vale(delas) for inscricao, delas in por_inscricao.items()}


def envio_de(convocacao):
    """O instante do envio bem-sucedido mais recente, ou `None` (`R-009`).

    `None` é o estado *"convocado, prazo não iniciado"*: o ato existe e a mensagem não partiu. Sem
    esta distinção, falha de infraestrutura fica indistinguível de silêncio da pessoa.
    """
    enviados = [c.enviado_em for c in convocacao.comunicacoes.all() if c.enviado_em is not None]
    return max(enviados) if enviados else None


def primeiro_envio_de(convocacao):
    """O primeiro envio bem-sucedido, **só quando houve reenvio**; senão, `None` (225, FR-12740).

    O cartão mostrava só o último, e o reenvio parecia o começo do prazo. Para o Edital que o conta
    do recebimento da mensagem, o primeiro é o que importa.
    """
    enviados = [c.enviado_em for c in convocacao.comunicacoes.all() if c.enviado_em is not None]
    return min(enviados) if len(enviados) > 1 else None


@dataclass(frozen=True)
class Comunicacao:
    """A comunicação que as telas citam: a forma, o instante e, na publicação, a referência."""

    forma: str | None
    instante: object = None
    referencia: str = ""


def comunicacao_de(convocacao):
    """A última comunicação bem-sucedida, ou só a forma, quando nenhuma houve (125, R-007).

    **A forma é a da convocação**, e não a vigente do Edital: a da comunicação, que é o que
    aconteceu; sem comunicação nenhuma, a que a visibilidade já leu (`forma_lida`); e só na falta
    das duas, a versão citada, numa consulta — o caso da correção de convocação publicada que
    aguarda a própria publicação. `envio_de` continua sendo a fonte do prazo: o instante que inicia
    o prazo não muda (FR-4005).
    """
    comunicacoes = list(convocacao.comunicacoes.all())
    enviadas = [c for c in comunicacoes if c.resultado == "ENVIADA" and c.enviado_em is not None]
    if enviadas:
        ultima = max(enviadas, key=lambda c: c.enviado_em)
        return Comunicacao(
            forma=ultima.forma,
            instante=ultima.enviado_em,
            referencia=(ultima.referencia_da_publicacao or "").strip(),
        )
    if comunicacoes:
        # Só a mensagem falha: a publicação não tem envio que falhe.
        return Comunicacao(forma=comunicacoes[0].forma)
    if hasattr(convocacao, "forma_lida"):
        return Comunicacao(forma=convocacao.forma_lida)
    from processo_seletivo.convocacao.application.comunicar import forma_declarada

    return Comunicacao(forma=forma_declarada(convocacao))


def canal_de(convocacao):
    """As frases do canal desta convocação (FR-4004)."""
    from processo_seletivo.convocacao.domain import vocabulario_do_canal

    return vocabulario_do_canal.canal(comunicacao_de(convocacao).forma)


def estado_de(convocacao, *, agora):
    """Em qual dos quatro estados a convocação está, para a tela e para o portal."""
    return prazo.estado(
        tem_desfecho=desfecho_de(convocacao) is not None,
        enviado_em=envio_de(convocacao),
        vencimento=convocacao.vencimento,
        agora=agora,
    )


def contexto_do_recorte(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """O que a fila e as recusas precisam saber, lido de uma vez só.

    Devolve a apuração vigente e as causas de obsolescência dela, a faixa alcançada em ordem, o
    conjunto de quem já ocupa, as convocações do recorte e a própria fila de chamada.

    **A apuração pode ser `None`, e isso não é zero.** Recorte sem apuração emitida não tem déficit
    conhecido, e chamar ali seria prometer o que ninguém apurou (`apuracao_ausente`).
    """
    ordem, corte, empatados = ocupacao_selectors.progrediram_em_ordem(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    etapa = corte.etapa_governada_id if corte is not None else None
    # Lida uma vez, e só na reservada: é ela que a concorrência concomitante precisa, e a ampla não
    # paga nada.
    versao = effective_version(edital_id=edital.id, at=at) if lista_id is not None else None
    habilitadas, sairam_noutra_etapa = ocupacao_selectors.habilitadas_e_saidas(
        edital=edital,
        corte=corte,
        progrediram=ordem,
    )
    # A concorrência concomitante, lida **pela `016`** e não por uma segunda conta: quem ocupa vaga
    # de ampla é titular dela, e essa definição tem um dono só (`FR-252`, `UX-035`).
    #
    # **O empate na última vaga é resposta, e não erro** (265). Ele surge depois de uma lista já
    # apurada, quando a Etapa habilita os empatados, e a exceção subia crua: o Centro do Edital
    # inteiro caía, e a convocação respondia `500`. A leitura segue, e `empate` diz o que impede.
    empate = ""
    try:
        concomitantes = (
            ocupacao_selectors.ocupantes_da_ampla(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                versao=versao,
            )
            if lista_id is not None
            else set()
        )
    except calculo.EmpateNaFronteiraDoAlvo as erro:
        concomitantes, empate = set(), calculo.frase_do_empate(erro, na_ampla=True)
    alcancados = fila.alcancados(
        progrediram_em_ordem=ordem,
        habilitadas=habilitadas,
        ocupantes_da_ampla=concomitantes,
    )
    apuracao = ocupacao_selectors.apuracao_vigente(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    causas = ocupacao_selectors.causas_de_obsolescencia(apuracao, at=at)
    efeitos = efeitos_de_ocupacao.efeitos_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    # **Os titulares saem da sequência que progrediu, e não dos alcançados** (`R-001`). A janela é
    # recortada antes de perguntar por habilitação: quem é titular e foi eliminado não ocupa a vaga
    # dele, e ela fica faltando. Recortá-la sobre os alcançados promoveria o próximo em silêncio —
    # que é o defeito que esta feature existe para eliminar.
    titulares = calculo.titulares_iniciais(
        progrediram_em_ordem=ordem,
        # A janela, e não as efetivas: a vaga que a comissão destinou à ampla não a encolhe (155).
        efetivas=apuracao.janela if apuracao else 0,
        ocupantes_da_ampla=concomitantes,
    )
    try:
        # A mesma janela, com o empate conferido: é a recusa que a apuração daria hoje.
        calculo.titulares_iniciais(
            progrediram_em_ordem=ordem,
            efetivas=apuracao.janela if apuracao else 0,
            ocupantes_da_ampla=concomitantes,
            empates_residuais=empatados,
            habilitadas=habilitadas,
        )
    except calculo.EmpateNaFronteiraDoAlvo as erro:
        empate = empate or calculo.frase_do_empate(erro)
    # **Quem já está servido**, e não quantos: a contagem é da `016`, e a `UX-035` a varre.
    ocupando = calculo.ocupantes(
        titulares=titulares,
        habilitadas=habilitadas,
        efeitos_lidos=efeitos_de_ocupacao.efeitos_lidos_por(efeitos),
        sairam=ocupacao_selectors.sairam_depois_de_entrar(
            edital=edital,
            corte=corte,
            efeitos_lidos=efeitos_de_ocupacao.efeitos_lidos_por(efeitos),
            fora=sairam_noutra_etapa,
        ),
    )
    convocacoes = convocacoes_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    em_aberto, servidos, encerrados, reclassificados = _situacoes(convocacoes)
    # **Quem saiu do Perfil por outra lista também encerrou aqui** (208, FR-11201), tenha ou não
    # convocação neste recorte. Sai dos reclassificados, que voltariam ao fim da fila, e dos
    # servidos: o desfecho que os servia foi sucedido no mesmo ato.
    desistentes = efeitos_de_ocupacao.exclusoes_do_perfil(efeitos)
    encerrados = encerrados | set(desistentes)
    reclassificados = reclassificados - set(desistentes)
    servidos = servidos - set(desistentes)
    # Quem foi reclassificado já teve a vez que o recurso lhe devolveu: fica no fim, e não à frente.
    reabilitados = (
        set(reabilitados_por_deferimento(edital=edital, etapa_id=etapa)) - reclassificados
    )
    from processo_seletivo.convocacao.application import noutra_lista

    chamadas_noutra_lista = noutra_lista.do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=at
    )
    # **O reclassificado também espera quem a faixa seguinte ainda pode trazer** (FR-283, emendada
    # em 26/12/2026). Sem suplente declarado no corte, a fila acaba com os demais classificados
    # ainda à espera, e ele voltava antes deles. Perguntado só quando há reclassificado.
    alem_da_faixa = []
    if reclassificados:
        nao_seguram = {
            calculo.chave_da_inscricao(i)
            for grupo in (
                em_aberto,
                servidos,
                encerrados,
                reclassificados,
                concomitantes,
                chamadas_noutra_lista,
            )
            for i in grupo
        }
        alem_da_faixa = [
            i
            for i in ocupacao_selectors.alem_da_faixa(
                edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=at
            )
            if calculo.chave_da_inscricao(i) not in nao_seguram
        ]

    regularizaveis = fila.regularizaveis(
        progrediram_em_ordem=ordem,
        habilitadas=habilitadas,
        ja_chamados=em_aberto | servidos | encerrados | reclassificados,
    )
    # **Só o indeferido na Etapa que o corte governa tem o que regularizar.** Quem saiu por outra,
    # pela banca que o tirou da reserva ou pela ausência que o eliminou, recorre lá.
    regularizaveis = [i for i in regularizaveis if i not in sairam_noutra_etapa]

    return {
        "apuracao": apuracao,
        "causasDeObsolescencia": [c["causa"] for c in causas],
        # Quem está empatado na última vaga: nenhuma chamada sai enquanto não se resolve (265).
        "empate": empate,
        "corte": corte,
        "alcancados": alcancados,
        "titulares": titulares,
        "ocupando": ocupando,
        # Para refazer a conta sem um efeito: a prévia da revisão (212) pergunta quem ocuparia.
        "habilitadas": habilitadas,
        "efeitos": efeitos,
        "convocacoes": convocacoes,
        "emAberto": em_aberto,
        "servidos": servidos,
        "encerrados": encerrados,
        # `{inscrição: efeito}` — a recusa de convocar nomeia a data (208, FR-11205).
        "desistentes": desistentes,
        # Quem outra lista do Perfil já chamou ou aceitou, e não pode ser chamado aqui (223).
        "noutraLista": chamadas_noutra_lista,
        "reclassificados": reclassificados,
        # Quem ainda vem antes do reclassificado, e só a faixa seguinte traz. Vazia sem ele.
        "alemDaFaixa": alem_da_faixa,
        "reabilitados": reabilitados,
        # Quem a banca ainda não ouviu não é chamado pela vaga reservada (164, FR-7014).
        "semVerificacao": (
            sem_a_verificacao(
                edital=edital, conteudo=versao.content, lista_id=lista_id, inscricoes=alcancados
            )
            if versao is not None
            else {}
        ),
        # **Quem pode ser chamado para regularizar é outro conjunto** (`US3`): quem a faixa alcançou
        # e que **não** habilitou — o indeferido. Ele não está na fila de chamada porque não ocupa
        # e não pode ocupar vaga nenhuma enquanto o indeferimento valer; o que a convocação para
        # regularizar lhe dá é a chance de corrigir o que faltou, na ordem de classificação.
        "regularizaveis": regularizaveis,
        "fila": fila.ordem_de_chamada(
            alcancados_em_ordem=alcancados,
            servidos=servidos,
            com_chamada_em_aberto=em_aberto,
            # Enquanto houver quem trazer, ele não é chamável: a fila esgota, e as telas oferecem a
            # faixa seguinte em vez dele.
            encerrados=encerrados | reclassificados if alem_da_faixa else encerrados,
            reclassificados=reclassificados,
            reabilitados=reabilitados,
        ),
    }


def _so_aceitos_noutra_lista(contexto):
    noutra = contexto["noutraLista"]
    situacoes = [noutra.get(calculo.chave_da_inscricao(i)) for i in contexto["fila"]]
    return all(situacao is not None and situacao.aceita for situacao in situacoes)


def pessoas_a_mais(contexto):
    """Quantas pessoas ocupam vaga, ou têm chamada em aberto, além das vagas do recorte (212).

    **É o que "0 a ocupar" não diz.** A apuração para de contar no teto, e a chamada em aberto nem
    entra nela: depois da revisão, duas pessoas podem estar para a mesma vaga com o recorte dizendo
    que nada falta.
    """
    apuracao = contexto["apuracao"]
    if apuracao is None:
        return 0
    pessoas = contexto["ocupando"] | {
        calculo.chave_da_inscricao(inscricao) for inscricao in contexto["emAberto"]
    }
    return max(len(pessoas) - vagas_a_preencher(apuracao), 0)


def vagas_sem_pessoa(contexto, *, menos=None):
    """As vagas do recorte que ninguém ocupa e que nenhuma chamada em aberto cobre, contadas agora.

    **A faixa seguinte sai depois da apuração, e não a refaz** (133, FR-4547). Quem ela alcança
    dentro das vagas passa a titular, e a apuração vigente continua dizendo que falta alguém. Lida
    sozinha, ela mandava chamar outra pessoa para a mesma vaga: cinco aceites para três vagas, na
    simulação de 27/12/2026.

    `menos` é a inscrição cuja chamada se corrige: ela não conta contra si mesma.
    """
    apuracao = contexto["apuracao"]
    if apuracao is None:
        return 0
    em_aberto = {calculo.chave_da_inscricao(i) for i in contexto["emAberto"]}
    if menos is not None:
        em_aberto.discard(calculo.chave_da_inscricao(menos))
    return max(vagas_a_preencher(apuracao) - len(contexto["ocupando"] | em_aberto), 0)


def vagas_a_preencher(apuracao):
    """As vagas do recorte menos as declaradas não preenchidas, que ninguém pode ocupar."""
    return apuracao.efetivas - apuracao.nao_preenchidas


def reabilitados_por_deferimento(*, edital, etapa_id):
    """Quem voltou a ser habilitado porque um recurso foi deferido (`FR-292b`).

    **A `018` devolveu a essa pessoa uma habilitação que ela deveria ter tido desde o começo**, e é
    isso que a põe na frente: chamá-la depois de quem passou à frente enquanto o recurso corria
    seria executar a decisão pela metade — ela receberia o direito e não a vez.

    A leitura é pela **origem** do Resultado vigente, e não pela existência de um recurso: o que
    importa é que a habilitação de hoje veio de uma decisão recursal, e é o Resultado que diz isso.
    """
    from processo_seletivo.resultados.models import ResultadoEtapa

    if etapa_id is None:
        return set()
    # `vigentes`, e não `objects`: um Resultado superado depois não devolve precedência nenhuma.
    return {
        resultado.inscricao_id
        for resultado in ResultadoEtapa.vigentes.filter(
            edital=edital,
            etapa_id=etapa_id,
            origem=ResultadoEtapa.Origem.RECURSO,
            consequencia=ResultadoEtapa.Consequencia.HABILITADA,
        )
    }


def _forma_do_recorte(convocacoes):
    """A forma declarada que as convocações deste recorte citam, ou `None`.

    Lida da **versão que cada convocação congelou**, e não da vigente: é a norma que valia quando o
    ato foi praticado. Todas as do recorte citam a mesma, salvo Retificação no meio do caminho — e
    aí a primeira responde, porque é a que a tela está prestes a emitir.
    """
    from processo_seletivo.convocacao.application.comunicar import forma_declarada

    for convocacao in convocacoes:
        forma = forma_declarada(convocacao)
        if forma is not None:
            return forma
    return None


def comunicacao_da_linha(convocacao, forma_do_recorte):
    """A comunicação e as frases do canal de um cartão, **sem consulta** (125, FR-4000; `SC-088`).

    Com comunicação, a forma dela; sem nenhuma, a do recorte — que é a que a convocação citou,
    salvo Retificação no meio do caminho. `comunicacao_de` leria a versão de cada cartão sem
    comunicação, e a tela tem dezenas.
    """
    comunicacoes = list(convocacao.comunicacoes.all())
    if comunicacoes:
        comunicacao = comunicacao_de(convocacao)
    else:
        comunicacao = Comunicacao(forma=forma_do_recorte)
    return {
        "comunicacao": comunicacao,
        "canal": vocabulario_do_canal.canal(comunicacao.forma),
    }


def identidades_de(inscricoes):
    """`{id: {"id", "protocolo", "nome"}}` — o que a tela mostra no lugar do identificador.

    **Numa consulta só** (`SC-088`), e com o identificador preservado: ele continua sendo o valor
    que o formulário envia e a âncora que a auditoria usa. O que muda é o que a pessoa **lê**.
    """
    from processo_seletivo.inscricoes.models import Inscricao

    if not inscricoes:
        return {}
    return {
        registro.id: {
            "id": registro.id,
            "protocolo": registro.protocolo or str(registro.id),
            "nome": registro.nome,
        }
        for registro in Inscricao.objects.filter(id__in=inscricoes).only("id", "protocolo", "nome")
    }


def posicoes_na_classificacao(convocacoes):
    """`{(ato, inscrição): posição}` das convocações, numa consulta só (FR-5736).

    A posição é a do ato de ordenação que a convocação citou, e não a da ordem vigente: é a fila
    que valia quando ela foi chamada.
    """
    from processo_seletivo.classificacao.models import PosicaoNaOrdem

    if not convocacoes:
        return {}
    return {
        (linha["ato_id"], linha["inscricao_id"]): linha["posicao"]
        for linha in PosicaoNaOrdem.objects.filter(
            ato_id__in={c.ato_de_ordenacao_id for c in convocacoes},
            inscricao_id__in={c.inscricao_id for c in convocacoes},
        ).values("ato_id", "inscricao_id", "posicao")
    }


def na_ordem_das_chamadas(convocacoes, identidades):
    """As convocações na ordem em que foram chamadas, e as do mesmo gesto, na da classificação.

    **Uma ordem só para as duas telas** (143, FR-5024). As do mesmo gesto nascem no mesmo instante;
    desempata a posição no ato de ordenação que cada uma citou, e só depois o protocolo. Os cartões
    já faziam assim, e a página dos documentos desempatava direto pelo protocolo: até 23/12/2026 a
    primeira da tela era a "Pessoa 3 de 4" na conferência.
    """
    posicao = posicoes_na_classificacao(convocacoes)
    return sorted(
        convocacoes,
        key=lambda c: (
            c.criado_em,
            posicao.get((c.ato_de_ordenacao_id, c.inscricao_id)) or 10**9,
            identidades[c.inscricao_id]["protocolo"],
        ),
    )


def desistencias_na_lista(*, edital, perfil_id, inscricoes):
    """As desistências que valeram só na lista em que foram registradas (208, FR-11207, D-005).

    **O acervo não é relido**: quem desistiu antes da regra continua chamável pelas outras listas do
    curso, e quem convoca precisa saber disso antes de chamar. Uma consulta para o conjunto.
    """
    if not inscricoes:
        return []
    return list(
        DesfechoDaConvocacao.objects.filter(
            convocacao__edital=edital,
            convocacao__perfil_id=perfil_id,
            convocacao__inscricao_id__in=list(inscricoes),
            especie=nomes.DESISTENCIA_EXPRESSA,
            efeito__alcance=ALCANCE_RECORTE,
            sucessores__isnull=True,
        )
        .select_related("convocacao__inscricao")
        .order_by("registrado_em", "id")
    )


def _atestados_por_inscricao(inscricoes):
    """Os atestados de fato externo de cada Inscrição chamada, numa consulta só."""
    from processo_seletivo.convocacao.models import AtestadoDeFatoExterno

    if not inscricoes:
        return {}
    por_inscricao = {}
    for atestado in AtestadoDeFatoExterno.objects.filter(inscricao_id__in=inscricoes).order_by(
        "atestado_em"
    ):
        por_inscricao.setdefault(atestado.inscricao_id, []).append(atestado)
    return por_inscricao


def _situacoes(convocacoes):
    """Quem tem chamada em aberto, quem já foi servido, quem encerrou e quem foi reclassificado.

    **Só as vigentes contam.** Uma convocação sucedida foi corrigida, e o desfecho dela — se houver
    — pertence ao ato que já não vale; lê-lo faria a correção de um erro de digitação encerrar a
    participação de alguém.

    **"Servido" não é "ocupante", e a distinção é a que faz a US1 existir.** Pela contagem da `016`,
    os titulares ocupam vaga desde a emissão da apuração — antes de qualquer chamada. Se a fila
    tirasse os ocupantes, ninguém jamais seria convocado para vaga inicial: a primeira chamada do
    certame seria recusada por não haver quem chamar. Servido é quem **respondeu** com um desfecho
    que inclui — aceite ou regularização —, e é só esse que não precisa ser chamado de novo.
    """
    em_aberto, servidos, encerrados, reclassificados = set(), set(), set(), set()
    for convocacao in vigentes(convocacoes):
        desfecho = desfecho_de(convocacao)
        if desfecho is None:
            em_aberto.add(convocacao.inscricao_id)
            continue
        if desfecho.especie in fila.DESFECHOS_QUE_ENCERRAM:
            encerrados.add(convocacao.inscricao_id)
        elif desfecho.especie == nomes.RECLASSIFICACAO:
            reclassificados.add(convocacao.inscricao_id)
        else:
            servidos.add(convocacao.inscricao_id)
    return em_aberto, servidos, encerrados, reclassificados


def pessoas_chamadas(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """Quantas pessoas do recorte têm chamada em aberto ou atendida — a trava do desfazimento (097).

    **A ocupação pergunta, e a convocação responde** (`T-005`). Desfazer uma vaga acrescida não
    pode deixar sem vaga quem já recebeu a chamada, e quem foi chamado é fato desta feature, que a
    ocupação não conhece (`UX-034`). Quem encerrou — indeferimento, desistência, não atendimento,
    inércia — e o reclassificado não contam: nenhum deles espera a vaga.

    `at` é aceito pela forma da pergunta e não muda nada: as situações não dependem do relógio.
    """
    em_aberto, servidos, _, _ = _situacoes(
        convocacoes_do_recorte(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
    )
    return len(em_aberto | servidos)


def chamadas_do_perfil(*, edital, perfil_id, marco_id, at=None):
    """`{chave da inscrição: [(recorte, "pendente"|"confirmada")]}` no Perfil e marco (184, D-007).

    **A ocupação pergunta, e a convocação responde**, como em `pessoas_chamadas` (`T-005` da
    `097`): o acréscimo do Perfil precisa saber quem já tem chamada em algum recorte para não fazer
    dessa pessoa titular de outro sem a regra de prevalência que a D-007 deixou pendente. Pendente é
    a chamada sem desfecho; confirmada, a que teve desfecho que inclui. Quem encerrou não conta.

    Uma consulta para o Perfil inteiro, e não uma por recorte. O recorte é a identidade da lista em
    texto, `""` para a ampla — a grafia de `ocupacao/domain/sequencia.py`.
    """
    from processo_seletivo.ocupacao.domain.apuracao import chave_da_inscricao
    from processo_seletivo.ocupacao.domain.sequencia import CONFIRMADA, PENDENTE

    convocacoes = list(
        Convocacao.objects.filter(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
        .prefetch_related("desfechos", "sucessoras")
        .order_by("criado_em", "id")
    )
    por_recorte = {}
    for convocacao in convocacoes:
        por_recorte.setdefault(str(convocacao.lista_id or ""), []).append(convocacao)
    chamadas = {}
    for recorte, do_recorte in por_recorte.items():
        em_aberto, servidos, _, _ = _situacoes(do_recorte)
        for inscricao in em_aberto:
            chamadas.setdefault(chave_da_inscricao(inscricao), []).append((recorte, PENDENTE))
        for inscricao in servidos:
            chamadas.setdefault(chave_da_inscricao(inscricao), []).append((recorte, CONFIRMADA))
    return chamadas


def _anotar_o_impedimento(linhas, contexto, *, edital, perfil_id, marco_id, lista_id):
    """`linha["impedimentoDoRecorte"]`: o que as vagas e as outras listas dizem do aceite em lote.

    **Aqui, e não na tela** (251, FR-15503): o quadro, o andamento e o comando leem o recorte por
    esta função, e uma segunda conta ofereceria no lote quem o registro recusa. Sem consulta, salvo
    a das destinações, e só onde alguém que saiu da lista foi chamado de novo.
    """
    from processo_seletivo.convocacao.domain import atendimento
    from processo_seletivo.ocupacao.application import destinacao
    from processo_seletivo.ocupacao.domain import destinacao as conta

    abertas = [linha for linha in linhas if linha["desfecho"] is None]
    if not abertas:
        return
    a_mais = pessoas_a_mais(contexto)
    voltariam = set()
    if lista_id is not None:
        sairam = conta.excluidos_por_efeito(
            efeitos_de_ocupacao.efeitos_lidos_por(contexto["efeitos"])
        )
        voltariam = sairam & {conta.chave(x["convocacao"].inscricao_id) for x in abertas}
        apuracao = contexto["apuracao"]
        if voltariam and (
            (apuracao is not None and apuracao.faltando)
            or not destinacao.destinacoes_de_pe(
                edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
            )
        ):
            voltariam = set()
    for linha in abertas:
        inscricao = linha["convocacao"].inscricao_id
        noutra = contexto["noutraLista"].get(calculo.chave_da_inscricao(inscricao))
        if noutra is not None and noutra.aceita:
            linha["impedimentoDoRecorte"] = atendimento.OUTRA_LISTA
        elif conta.chave(inscricao) in voltariam:
            linha["impedimentoDoRecorte"] = atendimento.VAGA_DESTINADA
        elif a_mais:
            # Escolher quem fica com a vaga é decisão, e o lote confirmaria as duas.
            linha["impedimentoDoRecorte"] = atendimento.SEM_VAGA_PARA_TODAS


def leitura_do_recorte(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """O que a tela do recorte mostra: os quatro números da `016` e o estado de cada chamada.

    **Os quatro números vêm da `016`, e não são recalculados aqui** (`UX-035`, `SC-092`). Esta
    feature lê o conjunto de ocupantes para montar a fila — que é outra pergunta —, e a contagem
    continua tendo uma resposta só.

    **As três quantidades desta feature são de chamadas, e não de vagas**: quantas foram convocadas,
    quantas responderam, e se a lista alcançada esgotou. Chamá-las de "ocupadas" seria a `019`
    afirmar contagem de ocupação por conta própria, que é o que a varredura recusa.
    """
    contexto = contexto_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=at
    )
    agora = at or timezone.now()
    vigentes_do_recorte = vigentes(contexto["convocacoes"])
    # **Os atestados do recorte, lidos por conjunto** (`SC-088`): uma consulta para todas as
    # inscrições chamadas, e não uma por linha da tela.
    atestados = _atestados_por_inscricao([c.inscricao_id for c in vigentes_do_recorte])
    identificadas = identidades_de({c.inscricao_id for c in vigentes_do_recorte})
    # **Na ordem em que foram chamadas** (050), a mesma da página dos documentos.
    vigentes_do_recorte = na_ordem_das_chamadas(vigentes_do_recorte, identificadas)
    forma_do_recorte = _forma_do_recorte(vigentes_do_recorte)
    # As renúncias à espera de registro (208, FR-11250), por conjunto como tudo aqui.
    from processo_seletivo.convocacao.application.renuncia import a_espera

    renuncias = a_espera([c.inscricao_id for c in vigentes_do_recorte])
    linhas = [
        {
            "inscricao": identificadas[convocacao.inscricao_id],
            "convocacao": convocacao,
            "desfecho": desfecho_de(convocacao),
            # Fora do registro em conjunto: quem reabriu decide esta pessoa uma a uma (212).
            "reaberta": reaberta(convocacao),
            "enviadaEm": envio_de(convocacao),
            "primeiraEnviadaEm": primeiro_envio_de(convocacao),
            "estado": estado_de(convocacao, agora=agora),
            "comunicacoes": list(convocacao.comunicacoes.all()),
            "atestados": atestados.get(convocacao.inscricao_id, []),
            "renuncia": renuncias.get(convocacao.inscricao_id),
            **comunicacao_da_linha(convocacao, forma_do_recorte),
        }
        for convocacao in vigentes_do_recorte
    ]
    _anotar_o_impedimento(
        linhas, contexto, edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    # **Quem conduz o certame não reconhece ninguém por UUID.** O percurso conduzido encontrou a
    # fila, os dois seletores e o histórico inteiro escritos em identificador — tecnicamente exato e
    # operacionalmente inútil: a pessoa que vai convocar precisa conferir contra a lista publicada,
    # e a lista publicada tem protocolo e nome. É a lição que a fixture de inscrição da `009` já
    # registra ao gerar `INS-<ano>-NNNN` em vez de quatro dígitos nus.
    identificadas |= identidades_de({*contexto["fila"], *contexto["regularizaveis"]})
    from processo_seletivo.convocacao.application.noutra_lista import na_fila

    return {
        **contexto,
        "ocupacao": ocupacao_selectors.ocupacao_do_recorte(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id, at=at
        ),
        "fila": [na_fila(identificadas[i], contexto["noutraLista"]) for i in contexto["fila"]],
        "regularizaveis": [
            na_fila(identificadas[i], contexto["noutraLista"]) for i in contexto["regularizaveis"]
        ],
        "identificadas": identificadas,
        "linhas": linhas,
        # A tela precisa saber **qual** forma o Edital declarou para oferecer o campo certo: a
        # emissão por publicação pede onde se publicou, e a individual não tem esse campo.
        "formaPorPublicacao": forma_do_recorte == FORMA_POR_PUBLICACAO,
        # As frases do canal do recorte (125, FR-4000), para o que a tela diz do recorte inteiro.
        "canal": vocabulario_do_canal.canal(forma_do_recorte),
        "formaDoRecorte": forma_do_recorte,
        "convocadas": len(vigentes_do_recorte),
        # **Quantas chamadas em cada estado**, para a tela dizer onde agir antes da lista (050). São
        # contagens de chamadas, e não de vagas: a contagem de ocupação continua sendo da `016`.
        # Quem renunciou já respondeu, e conta à parte: "aguardando resposta" seria falso (208).
        "comRenuncia": len(renuncias),
        "porEstado": {
            estado: sum(
                1 for linha in linhas if linha["estado"] == estado and linha["renuncia"] is None
            )
            for estado in (
                nomes.CONVOCADO_PRAZO_NAO_INICIADO,
                nomes.CONVOCADO_PRAZO_EM_CURSO,
                nomes.CONVOCADO_VENCIMENTO_DECORRIDO,
                nomes.DESFECHADO,
            )
        },
        "respondidas": sum(1 for linha in linhas if linha["desfecho"] is not None),
        # Quem aceitou por outra lista não volta a esta (223): se só ele resta e há quem trazer, o
        # próximo ato é a faixa seguinte. A chamada ainda aberta na outra lista se decide lá antes.
        "esgotou": fila.esgotou(contexto["fila"])
        or bool(contexto["alemDaFaixa"] and _so_aceitos_noutra_lista(contexto)),
        # Quem ocupa e quem tem chamada em aberto, além das vagas (212, FR-11613).
        "aMais": pessoas_a_mais(contexto),
        # E o inverso: as que ninguém ocupa nem foi chamado a ocupar (133, FR-4547).
        "vagasSemPessoa": vagas_sem_pessoa(contexto),
    }


__all__ = [
    "contexto_do_recorte",
    "convocacoes_do_recorte",
    "desfecho_de",
    "envio_de",
    "estado_de",
    "identidades_de",
    "leitura_do_recorte",
    "pessoas_chamadas",
    "reabilitados_por_deferimento",
    "vigentes",
]
