"""A leitura da ocupação: a apuração vigente, as causas de obsolescência e os três números.

**Vigente é derivada, e obsolescência é calculada.** Nenhuma das duas é coluna, porque mantê-las
exigiria `UPDATE` numa tabela append-only — o provisionamento instala e verifica a proibição. É o
mesmo desenho de `classificacao/application/corte.py`, e as causas vêm **nomeadas**, nunca como
"divergências": a `018` já pagou esse preço.
"""

from django.db.models import CharField, Exists, OuterRef, Q, Value

from processo_seletivo.classificacao.application.corte import (
    admite_continuacao,
    geracao_vigente,
    linha_do_quadro,
    regra_do_marco,
)
from processo_seletivo.classificacao.application.selectors import ato_vigente, estado_do_marco
from processo_seletivo.classificacao.models import ItemDoCorte
from processo_seletivo.divulgacao.application.definitivas_da_etapa import (
    CODIGOS_DA_DEFINITIVA_DA_ETAPA,
)

# **A primeira dependência de `ocupacao` sobre `editais`**, e ela é deliberada — conferido em
# 18/09/2026: até aqui este módulo importava `classificacao`, `publicacoes` e `resultados`, e nada
# de `editais`. A aresta é legítima na direção em que vai: `editais` é conteúdo normativo, não
# depende de ninguém, e nada depende de `ocupacao`. O que se lê daqui são dois fatos do **marco
# publicado** — se ele declara regra de corte, e se ele emite ordem num dado recorte —, e ambos são
# conteúdo do Edital. Registrada por escrito para que a próxima pessoa saiba que ela foi escolhida,
# e não acidental (032, T034).
from processo_seletivo.editais.domain import marcos
from processo_seletivo.ocupacao.application import efeitos as efeitos_de_ocupacao
from processo_seletivo.ocupacao.domain import acrescimo as conta_do_acrescimo
from processo_seletivo.ocupacao.domain import apuracao as calculo
from processo_seletivo.ocupacao.domain import nomes
from processo_seletivo.ocupacao.models import (
    AcrescimoDeVagas,
    ApuracaoDeOcupacao,
    MovimentoDeVaga,
    VagaNaoPreenchida,
)
from processo_seletivo.publicacoes.application.selectors import effective_version
from processo_seletivo.resultados.models import ResultadoEtapa
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.leitura_unica import uma_vez


def apuracao_vigente(*, edital, perfil_id, marco_id, lista_id=None):
    """A apuração que ninguém sucedeu no recorte, ou `None`.

    **Vigente não é coluna**: é a linha sem sucessora. Uma flag exigiria `UPDATE`, e a constraint
    `uq_apuracao_sucessora_unica` é o que garante que esta pergunta tem no máximo uma resposta —
    sem ela, duas apurações sucederiam a mesma anterior e o recorte teria duas vigentes.
    """
    return (
        ApuracaoDeOcupacao.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        )
        # Com o corte: quem pergunta se ela envelheceu precisa da Etapa que ele governa.
        .select_related("corte")
        .filter(sucessoras__isnull=True)
        .order_by("-emitida_em")
        .first()
    )


def movimentos_lidos_por(apuracao):
    """`(especie, recebida, quantidade)` dos movimentos que **aquela** apuração congelou.

    Lê os ids de `universo.movimentosLidos`, e não "os movimentos de hoje": é o que torna a
    reprodução determinística (`FR-244`). Uma apuração antiga relida hoje devolve o número que ela
    apurou, e não o que o mundo virou depois.
    """
    ids = (apuracao.universo or {}).get("movimentosLidos") or []
    if not ids:
        return []
    encontrados = {str(m.id): m for m in MovimentoDeVaga.objects.filter(id__in=ids)}
    lidos = []
    for identidade in ids:
        movimento = encontrados.get(str(identidade))
        if movimento is None:
            continue
        recebida = calculo.mesma_lista(movimento.destino_lista_id, apuracao.lista_id)
        lidos.append((movimento.especie, recebida, movimento.quantidade))
    return lidos


def acrescimos_do_recorte(*, edital, perfil_id, marco_id, lista_id=None):
    """As vagas acrescidas e desfeitas do recorte **exato**, na ordem do registro (097).

    O recorte é o exato, e não "a linha geral" (`T-002`): a ampla pode ter duas grafias, e a vaga
    vale onde foi registrada. A ordem `(registrado_em, id)` é a que a apuração congela, e a que a
    tela mostra como linha do tempo.
    """
    return list(
        AcrescimoDeVagas.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        ).order_by("registrado_em", "id")
    )


def acrescimos_lidos_por(apuracao):
    """`(especie, quantidade)` das vagas acrescidas que **aquela** apuração congelou.

    Lê os ids de `universo.acrescimosLidos`, e não os acréscimos de hoje — a mesma disciplina de
    `movimentos_lidos_por` (`FR-244`, `SC-922`). Apuração anterior à `097` não tem a chave, e leu
    nenhum.
    """
    ids = (apuracao.universo or {}).get("acrescimosLidos") or []
    if not ids:
        return []
    encontrados = {str(a.id): a for a in AcrescimoDeVagas.objects.filter(id__in=ids)}
    return [
        (encontrados[str(i)].especie, encontrados[str(i)].quantidade)
        for i in ids
        if str(i) in encontrados
    ]


def nao_preenchidas_do_recorte(*, edital, perfil_id, marco_id, lista_id=None):
    """As declarações de vaga não preenchida e os desfazimentos do recorte **exato** (155, R-002).

    O recorte é o exato, como o do acréscimo, e a linha geral é a lista nula (D-014). A ordem
    `(registrado_em, id)` é a que a apuração congela em `naoPreenchidasLidas`.
    """
    return list(
        VagaNaoPreenchida.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
        ).order_by("registrado_em", "id")
    )


def com_o_restante(acrescimos):
    """Os registros do recorte, cada acréscimo com o que ainda tem para desfazer (`FR-2462`).

    Uma passada sobre a lista que a tela já leu, e nenhuma consulta: os desfazimentos citam o
    acréscimo pela FK, e a lista é do mesmo recorte.
    """
    desfeitas = {}
    for registro in acrescimos:
        if registro.especie == nomes.DESFAZIMENTO:
            desfeitas.setdefault(registro.desfaz_id, []).append(registro.quantidade)
    return [
        {
            "registro": registro,
            "restante": (
                conta_do_acrescimo.restante(
                    quantidade=registro.quantidade, desfeitas=desfeitas.get(registro.id, [])
                )
                if registro.especie == nomes.ACRESCIMO
                else 0
            ),
        }
        for registro in acrescimos
    ]


@uma_vez
def causas_de_obsolescencia(apuracao, *, at=None):
    """As **sete** causas, nomeadas (`FR-263`; a quinta veio com a `019`, a sexta com a `097`, a
    sétima com a `155`).

    A quarta — movimento posterior que alcança o recorte — é o que dispensa orquestração: a reversão
    não precisa disparar, em cascata, a emissão do destino. O destino aparece obsoleto, com a causa
    dita, e quem quiser o número novo emite. Reusar a obsolescência que já existe custa uma causa;
    obrigar emissão encadeada custaria uma orquestração entre dois recortes.

    A quinta — efeito posterior — é o mesmo desenho aplicado ao desfecho de convocação: nenhuma
    apuração é reescrita quando alguém desiste ou aceita. A vigente passa a aparecer obsoleta, e o
    número novo sai na **emissão seguinte** (`D-006`). Fosse a `019` a reescrever a apuração, seria
    `UPDATE` em tabela append-only — e a proibição está instalada no banco.
    """
    if apuracao is None:
        return []
    causas = []
    edital = apuracao.edital
    ato = ato_vigente(edital=edital, marco_id=apuracao.marco_id, lista_id=apuracao.lista_id)
    if ato is None or ato.id != apuracao.ato_id:
        causas.append(
            {
                "causa": nomes.CAUSA_ORDEM_SUCEDIDA,
                "descricao": "A ordem deste recorte foi sucedida depois desta apuração.",
            }
        )
    # **A definitiva da verificação que deixou de conferir também torna a ordem obsoleta** (185,
    # FR-8708). `calcular_ordem` a recusa — é o certo para quem emite —, mas esta função serve às
    # telas de leitura e aos comandos que perguntam se a apuração ainda vale: a recusa vira causa,
    # com a frase que diz qual Etapa corrigir, em vez de derrubar a página.
    try:
        estado = estado_do_marco(
            edital=edital, marco_id=apuracao.marco_id, at=at, lista_id=apuracao.lista_id
        )
    except DomainError as recusa:
        if recusa.code not in CODIGOS_DA_DEFINITIVA_DA_ETAPA:
            raise
        estado = {}
        causas.append({"causa": nomes.CAUSA_ORDEM_SUCEDIDA, "descricao": recusa.detail})
    if estado.get("obsoleto"):
        causas.append(
            {
                "causa": nomes.CAUSA_ORDEM_SUCEDIDA,
                "descricao": "A ordem deste recorte está obsoleta.",
            }
        )
    # **A comparação é nos dois sentidos, e o percurso conduzido mostrou por quê.** A versão
    # anterior só olhava o corte quando a apuração citava um: apurado um recorte **antes** de
    # existir corte — o que é legítimo, porque o marco pode ainda não ter cortado — e emitido o
    # corte depois, a apuração continuava aparecendo vigente afirmando `0 ocupada`, quando a faixa
    # recém-criada alcançava 28 pessoas. Corte que **aparece** muda o número tanto quanto corte que
    # é sucedido.
    #
    # O marco que **não corta** continua sem causa: ali não há geração vigente e a apuração não cita
    # corte algum, de modo que os dois lados concordam.
    #
    # A causa é **uma só** para os dois sentidos, e a tela a diz como *"o corte deste recorte não é
    # o que ela leu"* — frase verdadeira tanto quando o corte foi sucedido quanto quando ele nem
    # existia. A primeira redação dizia "não é mais o vigente", que era falsa no segundo caso.
    geracao = geracao_vigente(
        edital=edital,
        perfil_id=apuracao.perfil_id,
        marco_id=apuracao.marco_id,
        lista_id=apuracao.lista_id,
    )
    vigentes = {item.id for item in geracao}
    if apuracao.corte_id is not None and apuracao.corte_id not in vigentes:
        causas.append(
            {
                "causa": nomes.CAUSA_CORTE_OBSOLETO,
                "descricao": "O corte que alimentou esta apuração não é mais o vigente.",
            }
        )
    elif apuracao.corte_id is None and vigentes:
        causas.append(
            {
                "causa": nomes.CAUSA_CORTE_OBSOLETO,
                "descricao": "Esta apuração foi emitida antes de existir corte, e já existe um.",
            }
        )
    if _quadro_retificado(apuracao, at=at):
        causas.append(
            {
                "causa": nomes.CAUSA_QUADRO_RETIFICADO,
                "descricao": "A linha do quadro que esta apuração leu mudou por Retificação.",
            }
        )
    if _movimento_posterior(apuracao):
        causas.append(
            {
                "causa": nomes.CAUSA_MOVIMENTO_POSTERIOR,
                "descricao": (
                    "Uma vaga passou de uma lista a outra depois desta apuração, e isso muda "
                    "o que este recorte conta."
                ),
            }
        )
    # **Uma consulta para as três portas** (155, FR-6326): o efeito, o acréscimo e a declaração de
    # vaga não preenchida eram três `EXISTS` por recorte, e a terceira, que a `155` acrescentou,
    # fazia o relatório do Edital e a confirmação do encerramento pagarem uma consulta a mais por
    # lista. A pergunta continua respondida no banco, e não em Python.
    posteriores = _registros_posteriores(apuracao)
    if EFEITO in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_EFEITO_POSTERIOR,
                # **A descrição não nomeia convocação**, e a `UX-034` é quem o exige: esta
                # feature não conhece esse fato. O que ela conhece é o efeito que entrou pela
                # porta — uma inscrição saiu do conjunto de ocupantes, ou entrou nele —, e quem
                # dá sentido ao fundamento é quem o escreveu.
                "descricao": (
                    "Um efeito registrado depois desta apuração mudou o conjunto de ocupantes "
                    "deste recorte."
                ),
            }
        )
    if ACRESCIMO in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_ACRESCIMO_POSTERIOR,
                "descricao": (
                    "Uma vaga acrescida ou desfeita depois desta apuração mudou as vagas deste "
                    "recorte."
                ),
            }
        )
    if EFEITO_DA_AMPLA in posteriores and EFEITO not in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_EFEITO_POSTERIOR,
                "descricao": (
                    "Um efeito registrado na ampla concorrência depois desta apuração mudou quem "
                    "ocupa pela ampla, e portanto quem este recorte computa."
                ),
            }
        )
    if AMPLA in posteriores and ACRESCIMO not in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_ACRESCIMO_POSTERIOR,
                "descricao": (
                    "Uma vaga acrescida ou desfeita na ampla concorrência depois desta apuração "
                    "mudou quem ocupa pela ampla, e portanto quem este recorte computa."
                ),
            }
        )
    if RESULTADO in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_RESULTADO_POSTERIOR,
                "descricao": (
                    "Um resultado registrado depois desta apuração mudou quem conta nesta lista."
                ),
            }
        )
    if DECLARACAO in posteriores:
        causas.append(
            {
                "causa": nomes.CAUSA_DECLARACAO_POSTERIOR,
                "descricao": (
                    "Uma vaga declarada não preenchida, ou o desfazimento dessa declaração, mudou "
                    "o que este recorte tem a ocupar depois desta apuração."
                ),
            }
        )
    return causas


def ocupacao_do_recorte(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """Os quatro números e o estado do recorte, para a tela e para o contrato (`UX-031`).

    **`faltando` é calculado aqui**, e não lido de coluna: é `efetivas - ocupadas`, aritmética da
    mesma linha. `efetivas` vem de coluna porque depende de somar movimentos, e `CHECK` não agrega.
    """
    versao = effective_version(edital_id=edital.id, at=at)
    linha = linha_do_quadro(versao.content, perfil_id=perfil_id, lista_id=lista_id)
    vigente = apuracao_vigente(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    causas = causas_de_obsolescencia(vigente, at=at)
    estado = calculo.estado(
        tem_quadro=linha is not None,
        tem_apuracao=vigente is not None,
        causas_de_obsolescencia=causas,
    )
    # **Quantidade que nenhum ato produziu vem nula, e nunca zero.** Zero é uma afirmação — "não há
    # vaga a ocupar" —, e sem apuração emitida ninguém afirmou isso. Colapsar o estado em zero é o
    # que o contrato proíbe, e seria "ler ocupa" pela porta dos fundos: a tela passaria a dizer um
    # número que ato nenhum sustenta, contra a `FR-259` e contra a `FR-261`.
    #
    # `publicadas` é a exceção, e por uma razão: ela **não** vem de apuração. Sai da linha do quadro
    # publicado, que é fato normativo do Edital e é rastreável a ele. Dizer "o Edital publicou 3
    # vagas neste recorte, e a ocupação ainda não foi apurada" é verdadeiro nas duas metades.
    marco = marcos.marco_no_conteudo(versao.content, perfil_id=perfil_id, marco_id=marco_id)
    sem_apuracao = vigente is None
    acrescimos = acrescimos_do_recorte(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    return {
        "perfilId": str(perfil_id),
        "marcoId": str(marco_id),
        "listaId": str(lista_id) if lista_id else None,
        "publicadas": _quantidade(linha) if sem_apuracao else vigente.publicadas,
        "efetivas": None if sem_apuracao else vigente.efetivas,
        "ocupadas": None if sem_apuracao else vigente.ocupadas,
        "faltando": None if sem_apuracao else vigente.faltando,
        # As pessoas que a conta achou além das vagas (212): sem isto, "0 a ocupar" diria que fecha.
        "alemDasVagas": 0 if sem_apuracao else vigente.alem_das_vagas,
        "estado": estado,
        "causasDeObsolescencia": [item["causa"] for item in causas],
        # **Os movimentos que a apuração vigente leu**, e não os de hoje: a tela mostra o que o ato
        # considerou, que é o mesmo critério da `FR-244`. Movimento posterior aparece como causa de
        # obsolescência, e não como linha que o número não explica.
        "movimentos": _movimentos_lidos_por_apuracao(vigente),
        # **As vagas acrescidas de hoje, e não as que a vigente leu** (097, `UX-220`). A diferença
        # aparece como a sexta causa de obsolescência, e a tela mostra as duas coisas: o que a
        # apuração considerou nos números dela, e a lista inteira dos atos ao lado.
        "acrescimos": com_o_restante(acrescimos),
        "acrescidas": conta_do_acrescimo.saldo((a.especie, a.quantidade) for a in acrescimos),
        "apuracao": vigente,
        # **Dois booleanos aditivos, e nenhum valor novo em `estado`** (032, `data-model.md`). Um
        # recorte reservado em marco computado **é**, de fato, `NOT_APPRAISED`, e continuará
        # sendo; acrescentar um quinto valor obrigaria todo consumidor que hoje distingue os
        # quatro a aprender um quinto. A `016` registra por escrito que colapsar estados é o que a
        # `UX-032` proíbe, e multiplicá-los sem necessidade é o erro simétrico. Campo é aditivo:
        # quem não o lê continua lendo o que lia.
        #
        # `faixaDisponivel` é falso quando o marco não declara regra de corte alguma (`FR-463`):
        # sem corte não há geração, sem geração não há faixa, e não há faixa seguinte a pedir. O
        # marco do acervo carrega `cutRule` nulo, e é exatamente esse o caso que a tela precisa
        # deixar de oferecer.
        "faixaDisponivel": bool(marco and marco.get("cutRule")),
        # **E só a pede quem a publicou** (014, D-011, FR-226): com a regra de corte e sem
        # continuação admitida, o comando recusa a faixa seguinte — e a tela a oferecia, inclusive
        # na vaga da cota sem concorrente (achado 02 do estudo de 11/11/2026). Aditivo, como o
        # anterior.
        "continuacaoAdmitida": bool(marco) and admite_continuacao(marco.get("cutRule")),
        # **`temOrdem` é o guarda que `apuravel` deixou de ser** (034, `FR-501a`, `FR-502`,
        # `SC-170`). Não é o mesmo campo com outro nome, e a diferença é a razão de este existir:
        #
        # `apuravel` perguntava *"este marco emite ordem neste recorte?"* — propriedade **normativa
        # do marco**, que deixou de variar quando o computado passou a emitir por recorte, e por
        # isso foi removido. `temOrdem` pergunta *"existe ordem vigente neste recorte, agora?"* —
        # **estado do certame**, que varia o tempo todo: ele é falso no recorte reservado enquanto
        # ninguém emitiu a ordem dele, e passa a verdadeiro no instante em que emitem.
        #
        # **Remover um e não pôr o outro foi um defeito real, e ele chegou a existir.** Entre a
        # remoção de `apuravel` e esta linha, a tela ofereceu "Apurar a ocupação deste recorte" em
        # recorte sem ordem, e o comando recusava com `ordem_nao_vigente` (409) — que é exatamente
        # a ação que sempre falha que a `SC-170` proíbe, reintroduzida pela feature que existe para
        # eliminá-la. O teste que a cobria contava botões e não exercitava o clique.
        #
        # **A regra real continua morando na emissão**, e este campo a lê pela mesma porta que ela
        # usa — `ato_vigente` do recorte —, e não por um predicado paralelo. Uma leitura por
        # recorte, que é o mesmo custo que `recortes_do_marco` já declara aceitar.
        "temOrdem": ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id) is not None,
    }


def _movimentos_lidos_por_apuracao(apuracao):
    if apuracao is None:
        return []
    ids = (apuracao.universo or {}).get("movimentosLidos") or []
    if not ids:
        return []
    encontrados = {str(m.id): m for m in MovimentoDeVaga.objects.filter(id__in=ids)}
    return [encontrados[str(i)] for i in ids if str(i) in encontrados]


def historico_do_recorte(*, edital, marco_id, lista_id=None, perfil_id=None):
    """Todas as apurações do recorte, da mais antiga à mais nova, com o que cada uma leu.

    **Lidas como elas foram emitidas**, e não reinterpretadas pela versão vigente: cada apuração
    guarda a versão do quadro, a ordem, o corte e os movimentos que considerou. Uma Retificação
    posterior não reescreve o que uma apuração antiga apurou — o ato é imutável, e a leitura dele
    também precisa ser. É a mesma regra que a `015` aplica ao ato de ordenação.

    **`perfil_id` é opcional de propósito, e é o que faz o histórico sobreviver à Retificação.** As
    apurações guardam o Perfil e o marco como **identidades publicadas**; resolver o Perfil pelo
    snapshot vigente daria 404 no dia em que uma Retificação removesse o marco — e seria justamente
    o histórico antigo, o que mais importa, a desaparecer. A `T058` pedia isso em letras, e a
    primeira versão desta tela o contrariou.
    """
    recorte = {"edital": edital, "marco_id": marco_id, "lista_id": lista_id}
    if perfil_id is not None:
        recorte["perfil_id"] = perfil_id
    apuracoes = list(ApuracaoDeOcupacao.objects.filter(**recorte).order_by("emitida_em"))
    if not apuracoes:
        return []
    vigente = apuracoes[-1] if not apuracoes[-1].sucessoras.exists() else None
    causas = {}
    if vigente is not None:
        causas[vigente.id] = causas_de_obsolescencia(vigente)
    return [
        {
            "apuracao": item,
            "publicadas": item.publicadas,
            "efetivas": item.efetivas,
            "ocupadas": item.ocupadas,
            "faltando": item.faltando,
            "alemDasVagas": item.alem_das_vagas,
            "movimentos": _movimentos_lidos_por_apuracao(item),
            "vigente": item is vigente,
            "causasDeObsolescencia": [c["causa"] for c in causas.get(item.id, [])],
        }
        for item in apuracoes
    ]


def recortes_do_marco(*, edital, perfil_id, marco_id, at=None):
    """Todo recorte do marco, com os quatro números e o estado de cada um (`UX-031`).

    **A derivação deixou de morar aqui** (034, `FR-491`). A regra é a mesma — a Modalidade
    declarada como ampla não é recorte próprio, porque a quantidade dela mora na linha geral, e
    dar-lhe linha declararia duas vezes o mesmo número —, e o que mudou é que ela passou a ser
    respondida por `editais/domain/recortes.py`, que a classificação também consome. Duas listas
    iguais hoje e derivadas em dois lugares divergem na primeira Retificação, e a `SC-172` compara
    as duas justamente por isso.

    **Os rótulos são os mesmos**, e continuam sendo os da derivação: o do recorte sem lista diz que
    ele é a linha geral. A `021` pagou o preço de não dizer — num Edital que declara uma Modalidade
    chamada "Ampla concorrência", a tela mostrava dois blocos homônimos e quem conduz o certame não
    sabia em qual agir.
    """
    from processo_seletivo.editais.domain.recortes import recortes_do_perfil

    versao = effective_version(edital_id=edital.id, at=at)
    recortes = recortes_do_perfil(versao.content, perfil_id=perfil_id)
    return [
        {
            "rotulo": rotulo,
            **ocupacao_do_recorte(
                edital=edital,
                perfil_id=perfil_id,
                marco_id=marco_id,
                lista_id=lista,
                at=at,
            ),
        }
        for lista, rotulo in recortes
    ]


@uma_vez
def progrediram_em_ordem(*, edital, perfil_id, marco_id, lista_id=None):
    """`(sequência ordenada, corte, empates residuais)` do recorte (019, `R-001`, `R-002`).

    **Sequência, e não conjunto, porque titular inicial depende de ordem.** É a correção que a
    `019` trouxe: o cálculo anterior contava capacidade — enquanto sobrassem habilitados na faixa,
    o número saturava no alvo — e 27 suplentes eram promovidas em silêncio antes de ele se mover.

    **A ordem vem de `PosicaoNaOrdem`, e não de `ItemDoCorte`.** Os dois guardam posição, mas é a
    posição na ordem que carrega `empate_residual`, e sem ela não há como saber se um empate não
    julgado atravessa a fronteira do alvo (`R-002`). Ler os dois lugares para o mesmo fato é como
    um deles fica para trás.

    **Marco que não corta continua tendo ocupação apurável**: a `014` fechou que corte de marco
    terminal é legítimo, e há Editais em que o marco não governa Etapa alguma. Nesse caso quem está
    "dentro" é quem o ato de ordenação considerou com posição.
    """
    ato = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
    geracao = geracao_vigente(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    corte = geracao[-1] if geracao else None
    if ato is None:
        return [], corte, {}
    posicoes = [p for p in ato.posicoes.all() if p.posicao is not None]
    posicoes.sort(key=lambda p: p.posicao)
    if geracao:
        itens = ItemDoCorte.objects.filter(
            corte__in=geracao, consequencia=ItemDoCorte.Consequencia.PROGREDIU
        )
        progrediram = {item.inscricao_id for item in itens}
        # **O corte pode alcançar quem o ato vigente não posiciona**, e o contrário também: são
        # atos distintos, e o corte é lido pela faixa que ele emitiu. Quem progrediu sem posição
        # legível entra ao fim, preservando o conjunto que a contagem anterior usava — perder
        # alguém aqui reduziria a ocupação em silêncio, que é o modo de falha mais caro da `016`.
        ordenadas = [p.inscricao_id for p in posicoes if p.inscricao_id in progrediram]
        vistas = set(ordenadas)
        ordenadas += sorted((i for i in progrediram if i not in vistas), key=str)
    else:
        ordenadas = [p.inscricao_id for p in posicoes]
    empates = {p.inscricao_id: p.posicao for p in posicoes if p.empate_residual}
    return ordenadas, corte, empates


def alem_da_faixa(*, edital, perfil_id, marco_id, lista_id=None, at=None):
    """Quem a faixa seguinte ainda pode trazer neste recorte, na ordem. Vazia quando não há.

    **A mesma pergunta da continuação** (`previa_da_continuacao`): só onde o Edital a admite, sobre
    a ordem que a geração leu, e depois da última posição que ela alcançou. Responder outra coisa
    faria alguém esperar por quem faixa nenhuma traz.

    Fica de fora quem viria sem poder ser chamado: o eliminado e o retirado da reserva (164).
    """
    geracao = geracao_vigente(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    if not geracao:
        return []
    corte = geracao[-1]
    conteudo = effective_version(edital_id=edital.id, at=at).content
    if not admite_continuacao(regra_do_marco(conteudo, perfil_id=perfil_id, marco_id=marco_id)):
        return []
    ato = ato_vigente(edital=edital, marco_id=marco_id, lista_id=lista_id)
    if ato is None or corte.ato_id != ato.id:
        return []
    ultima = max((faixa.ultima_posicao or 0 for faixa in geracao), default=0)
    fora = fora_das_vagas(edital=edital, corte=corte)
    posicoes = [p for p in ato.posicoes.all() if p.posicao is not None and p.posicao > ultima]
    posicoes.sort(key=lambda p: p.posicao)
    return [p.inscricao_id for p in posicoes if p.inscricao_id not in fora]


def dentro_da_faixa(*, edital, perfil_id, marco_id, lista_id=None):
    """O **conjunto** de quem progrediu, para quem não precisa da ordem.

    Sobrevive à `019` porque a concorrência concomitante é pergunta de pertinência, e não de
    posição: quem ocupou pela ampla ocupou, e em que lugar da fila não muda nada.
    """
    ordenadas, corte, _ = progrediram_em_ordem(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=lista_id
    )
    return set(ordenadas), corte


def habilitadas_pelo_corte(*, edital, corte, progrediram):
    """Quem o recorte conta como habilitado, lido pela Etapa que o corte **declarou** governar.

    **O corte que declara não governar Etapa é legítimo** (014, `FR-224`): é o marco terminal —
    a forma do 69/2026, que sorteia, publica e convoca. Sem Etapa governada não há Resultado
    posterior a exigir, e quem progrediu na faixa é quem segue. A leitura anterior
    perguntava por uma Etapa nula, e ninguém ocupava nem era chamável — sem recusa nenhuma que
    dissesse por quê (RC-113).

    **Só o `NONE` declarado muda, e não a ausência de corte.** Recorte sem corte algum continua
    lendo o vazio, como lia: o que ele deveria ler não é a pergunta do RC-113, e responder de
    passagem seria decidir que marco sem corte seleciona a ordem inteira.

    Um dono só, e não três condicionais: a apuração, os ocupantes da ampla e a fila de convocação
    fazem a mesma pergunta, e uma resposta divergente entre elas faria a fila chamar quem a
    apuração não conta — ou o inverso.
    """
    return habilitadas_e_saidas(edital=edital, corte=corte, progrediram=progrediram)[0]


def habilitadas_e_saidas(*, edital, corte, progrediram):
    """`(habilitadas, quem saiu por outra Etapa)`, **numa consulta** para as duas perguntas.

    A segunda é `fora_das_vagas(noutra_etapa=True)`. Quem monta a fila precisa das duas, uma vez por
    lista, em telas que têm teto de consultas.
    """
    if corte is None:
        return set(), set()
    governada = corte.etapa_governada_id
    if governada is None and not progrediram:
        return set(), set()
    condicao = _saida_da_lista(corte.lista_id)
    if governada is not None:
        condicao |= Q(etapa_id=governada, consequencia=ResultadoEtapa.Consequencia.HABILITADA)
    favoraveis, sairam, noutra = set(), set(), set()
    # **`vigentes`, e não `objects`**: lido por `objects`, o Resultado superado por recurso deferido
    # voltaria a contar, e a varredura `tests/test_vigencia_do_resultado.py` o cobra.
    for inscricao, etapa, consequencia in ResultadoEtapa.vigentes.filter(
        condicao, edital=edital, inscricao__profile_id=corte.perfil_id
    ).values_list("inscricao_id", "etapa_id", "consequencia"):
        if consequencia == ResultadoEtapa.Consequencia.HABILITADA:
            favoraveis.add(inscricao)
            continue
        sairam.add(inscricao)
        if etapa != governada:
            noutra.add(inscricao)
    base = set(progrediram) if governada is None else favoraveis
    return base - sairam, noutra


def _saida_da_lista(lista_id):
    """O resultado que tira a pessoa desta lista: a eliminação, e na reservada também a retirada."""
    saida = Q(consequencia=ResultadoEtapa.Consequencia.ELIMINADA)
    if lista_id is not None:
        saida |= Q(
            consequencia=ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
            inscricao__modality_id=lista_id,
        )
    return saida


def fora_das_vagas(*, edital, corte, noutra_etapa=False):
    """Quem não ocupa vaga desta lista nem é chamado por ela, por resultado de **qualquer** Etapa.

    São os eliminados e, na lista reservada, os retirados da reserva. A pessoa continua na ordem e
    no lugar da faixa, que não se reabre (164, FR-7015): só não ocupa e não é chamada.

    **Antes ou depois da classificação** (164, FR-7027, emendada em 27/12/2026). A conta parava no
    horizonte do marco, e o Edital que verifica a autodeclaração depois da classificação convocava
    pela vaga reservada quem a banca indeferiu, com a área da pessoa dizendo que ela saíra da
    reserva. O horizonte continua valendo para a ordem, o corte e o sorteio, que já aconteceram; a
    vaga e a chamada ainda não.

    `noutra_etapa` deixa de lado a Etapa que o corte governa: o indeferido nela ainda regulariza.

    **Um dono só**, pela razão de `habilitadas_pelo_corte`: a apuração, a situação da vaga, o
    acréscimo e a fila perguntam todos por ela.
    """
    por_etapa = fora_das_vagas_por_etapa(edital=edital, corte=corte)
    if noutra_etapa and corte is not None:
        por_etapa.pop(corte.etapa_governada_id, None)
    return set().union(*por_etapa.values())


def fora_das_vagas_por_etapa(*, edital, corte):
    """`{etapa: {inscrição}}` do mesmo conjunto: o prazo de recurso é o da Etapa que a tirou."""
    if corte is None:
        return {}
    por_etapa = {}
    for etapa, inscricao in ResultadoEtapa.vigentes.filter(
        _saida_da_lista(corte.lista_id), edital=edital, inscricao__profile_id=corte.perfil_id
    ).values_list("etapa_id", "inscricao_id"):
        por_etapa.setdefault(etapa, set()).add(inscricao)
    return por_etapa


def sairam_depois_de_entrar(*, edital, corte, efeitos_lidos, fora=None):
    """Quem entrou na vaga por ato de convocação e saiu da lista por outra Etapa (164, FR-7014).

    Só pergunta quando alguém entrou por efeito: sem inclusão, a conta já os deixa de fora. `fora`
    é a resposta de `habilitadas_e_saidas`, para quem já a leu.
    """
    entraram = {
        calculo.chave_da_inscricao(inscricao)
        for especie, inscricao in efeitos_lidos
        if especie == nomes.EFEITO_INCLUSAO
    }
    if not entraram:
        return set()
    if fora is None:
        fora = fora_das_vagas(edital=edital, corte=corte, noutra_etapa=True)
    return entraram & {calculo.chave_da_inscricao(i) for i in fora}


def _quantidade(linha):
    """A quantidade da linha publicada, ou `None` quando não há linha.

    `None`, e não zero: sem quadro publicado o Edital não declarou quantidade nenhuma, e zero
    afirmaria que ele declarou nenhuma vaga (`UX-032`).
    """
    if not linha:
        return None
    quantidade = linha.get("immediateVacancies")
    return quantidade if isinstance(quantidade, int) and not isinstance(quantidade, bool) else 0


def _movimentos_do_marco(*, edital, perfil, marco):
    """Os movimentos de um Perfil e marco, pelos **dois** caminhos (155, R-001).

    O movimento da emissão só tem o recorte pela apuração que o gravou; o da destinação tem o
    recorte próprio, e pode não ter apuração — a lista de sorteio sem relação (R-007). Perguntar só
    por `apuracao__...` deixaria este de fora em silêncio: a vaga sairia da reserva e não chegaria à
    ampla.
    """
    return MovimentoDeVaga.objects.filter(
        Q(apuracao__edital=edital, apuracao__perfil_id=perfil, apuracao__marco_id=marco)
        | Q(edital=edital, perfil_id=perfil, marco_id=marco)
    )


def _movimentos_que_alcancam(*, edital, perfil, marco, lista):
    """Os movimentos que alcançam o recorte, cedendo ou recebendo.

    **A busca é pelo recorte, e não pela apuração**: o movimento nasce com a apuração da origem, e
    é a do destino que o lê — procurá-lo por `apuracao` devolveria só o que a própria origem gravou.
    """
    candidatos = _movimentos_do_marco(edital=edital, perfil=perfil, marco=marco).order_by(
        "registrado_em", "id"
    )
    return [m for m in candidatos if alcanca(m, lista)]


def alcanca(movimento, lista):
    """Se o movimento cede ou recebe vaga nesta lista; `None` é a ampla."""
    return calculo.mesma_lista(movimento.origem_lista_id, lista) or calculo.mesma_lista(
        movimento.destino_lista_id, lista
    )


def _quadro_retificado(apuracao, *, at=None):
    """A linha que a apuração leu mudou de quantidade na versão em vigor agora.

    **Compara por identidade da linha**, e não por quantidade: sem `linha_do_quadro_id` não haveria
    como dizer se **esta** apuração ficou para trás, porque a quantidade sozinha não identifica a
    linha. É a lição que o `Corte` já registra para o alvo derivado.
    """
    if apuracao.linha_do_quadro_id is None:
        return False
    versao = effective_version(edital_id=apuracao.edital_id, at=at)
    linha = linha_do_quadro(
        versao.content, perfil_id=apuracao.perfil_id, lista_id=apuracao.lista_id
    )
    if linha is None:
        return True
    if str(linha.get("id")) != str(apuracao.linha_do_quadro_id):
        return True
    return _quantidade(linha) != apuracao.publicadas


def _movimento_posterior(apuracao):
    """Movimento que muda o que o recorte conta, e que a apuração vigente não leu.

    A comparação é por **id congelado**, e não por instante: o movimento nasce na mesma transação da
    apuração da origem, e comparar horários faria o próprio movimento da origem parecer posterior a
    ela mesma.

    **Na reservada, também o movimento que só alcança a ampla** (155, achado da revisão de
    26/12/2026). A vaga que outra cota manda à ampla pode fazer titular dela quem ocupa esta lista:
    a pessoa passava a contar nas duas, a apuração daqui seguia vigente com zero a ocupar, e o
    próximo da cota nunca era chamado. É o que `acrescimosDaAmplaLidos` já faz com a vaga acrescida
    (184). A apuração anterior à chave não a tem: para ela, posterior é o registrado depois de ela
    ser emitida, como nos efeitos da ampla.

    **Só o movimento gravado pelo ato** — a destinação e o desfazimento dela. A cessão que a
    apuração faz por saldo continua como era antes da `155`: a condição dela é decisão em aberto
    (D-015), e reapurar por causa dela tira a vaga de quem a janela encolhida deixa de fora
    (`doc/achado-janela-encolhida-na-reversao-por-saldo.md`).
    """
    universo = apuracao.universo or {}
    lidos = {str(i) for i in universo.get("movimentosLidos") or []}
    da_ampla = universo.get("movimentosDaAmplaLidos")
    if da_ampla is not None:
        lidos |= {str(i) for i in da_ampla}
    for movimento in _movimentos_do_marco(
        edital=apuracao.edital_id, perfil=apuracao.perfil_id, marco=apuracao.marco_id
    ):
        if str(movimento.id) in lidos:
            continue
        if alcanca(movimento, apuracao.lista_id):
            return True
        if (
            apuracao.lista_id is not None
            and movimento.edital_id is not None
            and alcanca(movimento, None)
            and (da_ampla is not None or movimento.registrado_em > apuracao.emitida_em)
        ):
            return True
    return False


def acrescimos_da_ampla(*, edital, perfil_id, marco_id):
    """As vagas acrescidas e desfeitas da linha geral do Perfil (184, T-006).

    A concorrência concomitante da reservada precisa delas: a cotista que vira titular da ampla
    pela vaga acrescida ocupa pela ampla, e a reservada não a computa (FR-8613).

    **Só o recorte nulo.** A `097` aceita também a Modalidade apontada como ampla, mas só em Perfil
    sem linha de Modalidade — onde não há reservada a computar. No Perfil com Modalidade, o
    acréscimo da `184` grava a linha geral sempre no recorte nulo (FR-8601).
    """
    return list(
        AcrescimoDeVagas.objects.filter(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id__isnull=True
        ).order_by("registrado_em", "id")
    )


def ocupantes_da_ampla(
    *,
    edital,
    perfil_id,
    marco_id,
    versao,
    acrescimos=None,
    acrescidas_a_mais=0,
    efeitos=None,
    com_o_empate=True,
):
    """Quem **ocupa vaga** pela ampla concorrência: os titulares dela, e não a faixa inteira.

    É a mesma conta que a apuração da ampla faz, lida de fora — e é ela que a reservada subtrai.

    **Titulares, e não "dentro da faixa"** (019, `R-001`). A versão anterior devolvia a faixa da
    ampla inteira interseccionada com as habilitadas, e isso incluía os **suplentes** dela — gente
    que está na faixa, habilitou, e não ocupa vaga nenhuma até que uma vague. Subtraí-los do recorte
    reservado tirava da reserva quem não estava ocupando nada em lugar algum: num Perfil com 40
    vagas na ampla, faixa de 70 e 2 vagas na PPI, as duas melhores candidatas PPI classificadas
    entre a 41ª e a 70ª posição da ampla eram excluídas da própria reserva, e a PPI apurava
    `ocupadas: 0` com as duas vagas preenchidas.

    O erro não aparecia antes porque o cálculo antigo saturava: `min(cabem, efetivas)` devolvia o
    alvo enquanto sobrasse gente na faixa, e escondia a subtração indevida. Com a contagem de
    titulares da `019` ele passou a sair no número.

    **O item 8.9 do 28/2026 fala de quem foi *"sorteado dentro do número de vagas oferecido para
    ampla concorrência"*** — que é o titular, e não quem apenas alcançou a faixa dela.
    """
    progrediram, corte, empates = progrediram_em_ordem(
        edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=None
    )
    habilitadas = habilitadas_pelo_corte(edital=edital, corte=corte, progrediram=progrediram)
    linha = linha_do_quadro(versao.content, perfil_id=perfil_id, lista_id=None)
    if linha is None:
        # Sem linha geral publicada não há quantidade de ampla, e portanto ninguém a ocupa. É a
        # mesma leitura que a `UX-032` fixa: ausência de quadro não é zero vaga, é nenhuma
        # afirmação — e aqui a afirmação que não se faz é "estas pessoas ocupam vagas de ampla".
        return set()
    movimentos = _movimentos_que_alcancam(
        edital=edital, perfil=perfil_id, marco=marco_id, lista=None
    )
    lidos = [
        (m.especie, calculo.mesma_lista(m.destino_lista_id, None), m.quantidade) for m in movimentos
    ]
    if efeitos is None:
        efeitos = efeitos_de_ocupacao.efeitos_do_recorte(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=None
        )
    # **A decisão é do domínio, e esta função só consulta** (095, D-005): a prévia da classificação
    # chama a mesma conta sobre candidatos fictícios. Os efeitos da ampla entram — quem desistiu de
    # uma vaga de ampla deixou de ocupá-la, e continuar subtraindo essa pessoa da reserva a manteria
    # fora das duas listas ao mesmo tempo.
    # **As vagas acrescidas da ampla entram na janela** (184, FR-8613, T-006). Sem elas, a cotista
    # que vira titular da ampla pela vaga acrescida continuava computada na reservada, e ocupava
    # as duas: a apuração da ampla somava o acréscimo, e esta conta, que a reservada subtrai, não.
    # `acrescidas_a_mais` é a prévia do ato, que pergunta quem ocuparia depois dele.
    if acrescimos is None:
        acrescimos = acrescimos_da_ampla(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
    acrescidas = conta_do_acrescimo.saldo((a.especie, a.quantidade) for a in acrescimos)
    return calculo.ocupantes_pela_ampla(
        progrediram_em_ordem=progrediram,
        publicadas=(_quantidade(linha) or 0) + acrescidas + int(acrescidas_a_mais),
        movimentos_lidos=lidos,
        # **Menos os que alcançam o Perfil** (208, D-003): quem desistiu do curso inteiro não volta
        # à reservada, e lê-lo aqui como exclusão da ampla o traria de volta. É o único lugar que os
        # deixa de lado; em toda outra conta eles são exclusão.
        efeitos_lidos=efeitos_de_ocupacao.efeitos_lidos_por(
            efeitos_de_ocupacao.do_recorte_apenas(efeitos)
        ),
        empates_residuais=empates if com_o_empate else None,
        habilitadas=habilitadas,
    )


def quem_ocupa_a_ampla(*, disputam, **recorte):
    """`(ocupantes, frase)`: quem certamente ocupa a ampla, e o empate que alcança a lista (265).

    **O empate da ampla só importa à reservada quando alguém dela está nele.** Entre duas pessoas
    sem reserva, qualquer desempate deixa a lista reservada como está, e travá-la seria bloqueio
    sem razão. `disputam` é a sequência da lista reservada. Os titulares fora do empate continuam
    certos: devolver ninguém punha na fila da reserva quem já ocupa pela ampla.
    """
    try:
        return ocupantes_da_ampla(**recorte), ""
    except calculo.EmpateNaFronteiraDoAlvo as erro:
        efeitos = recorte.get("efeitos")
        if efeitos is None:
            efeitos = efeitos_de_ocupacao.efeitos_do_recorte(
                edital=recorte["edital"],
                perfil_id=recorte["perfil_id"],
                marco_id=recorte["marco_id"],
                lista_id=None,
            )
        aceitaram = {
            calculo.chave_da_inscricao(inscricao)
            for especie, inscricao in efeitos_de_ocupacao.efeitos_lidos_por(efeitos)
            if especie == nomes.EFEITO_INCLUSAO
        }
        certos = ocupantes_da_ampla(**recorte, com_o_empate=False) - (erro.empatados - aceitaram)
        alcanca = erro.empatados & {calculo.chave_da_inscricao(i) for i in disputam}
        return certos, calculo.frase_do_empate(erro, na_ampla=True) if alcanca else ""


EFEITO = "efeito"
ACRESCIMO = "acrescimo"
DECLARACAO = "declaracao"
# A porta que só a reservada tem (184): o acréscimo da ampla, pela concorrência concomitante.
AMPLA = "acrescimo_da_ampla"
# E o efeito da ampla, pela mesma concorrência concomitante (achado da revisão da 184).
EFEITO_DA_AMPLA = "efeito_da_ampla"
RESULTADO = "resultado"


def _saidas_posteriores(apuracao):
    """O resultado que mudou quem conta nesta lista, depois da apuração e fora da Etapa governada.

    É a banca que indefere, ou a ausência que elimina, com a lista já apurada: a vaga da pessoa fica
    sem ninguém, e a apuração vigente a conta ocupada (164, FR-7014). E é o contrário, o recurso que
    devolve quem tinha saído. O resultado da Etapa governada fica de fora: a apuração a conta só
    quando ele existe, e a faixa seguinte sai dela.

    **Só de quem a faixa alcançou.** A verificação recebe todos os inscritos da reserva, e o
    indeferimento de quem não estava na conta obrigaria a reapurar para chegar ao mesmo número.
    """
    raiz = apuracao.corte.raiz_id or apuracao.corte_id
    na_faixa = ItemDoCorte.objects.filter(
        Q(corte_id=raiz) | Q(corte__raiz_id=raiz),
        inscricao_id=OuterRef("inscricao_id"),
        consequencia=ItemDoCorte.Consequencia.PROGREDIU,
    )
    volta = Q(
        consequencia=ResultadoEtapa.Consequencia.HABILITADA,
        resultado_anterior__consequencia__in=[
            ResultadoEtapa.Consequencia.ELIMINADA,
            ResultadoEtapa.Consequencia.RETIRADA_DA_RESERVA,
        ],
    )
    mudancas = ResultadoEtapa.vigentes.filter(
        _saida_da_lista(apuracao.lista_id) | volta,
        Exists(na_faixa),
        edital=apuracao.edital_id,
        consolidado_em__gt=apuracao.emitida_em,
        inscricao__profile_id=apuracao.perfil_id,
    )
    if apuracao.lista_id is not None:
        mudancas = mudancas.filter(inscricao__modality_id=apuracao.lista_id)
    if apuracao.corte.etapa_governada_id is not None:
        mudancas = mudancas.exclude(etapa_id=apuracao.corte.etapa_governada_id)
    return (
        mudancas.order_by()
        .annotate(porta=Value(RESULTADO, output_field=CharField()))
        .values_list("porta", flat=True)
    )


def _registros_posteriores(apuracao):
    """Quais das três portas têm registro no recorte que a apuração não leu: `{EFEITO, ...}`.

    **Por id congelado, e não por instante** — a disciplina de `_movimento_posterior`, e pela mesma
    razão: o ato grava o registro e emite a apuração no mesmo `now`, e o próprio registro pareceria
    posterior a ela. Apuração anterior à chave (`efeitosLidos` antes da `019`, `acrescimosLidos`
    antes da `097`, `naoPreenchidasLidas` antes da `155`) leu nenhum, e qualquer registro do recorte
    a torna obsoleta: ele é mesmo posterior a ela.

    **Uma consulta, e no banco** (155, FR-6326). A versão de antes fazia três `EXISTS`, e esta
    função corre uma vez por lista de concorrência em `recortes_do_marco`, na tela que tem teto de
    3 s com 1.000 participantes (`SC-090`). Trazer as linhas para descartar tudo menos um booleano
    faria o custo crescer com o número de desfechos. O `UNION` sem `ALL` devolve no máximo três
    linhas, uma por porta, por mais registros que o recorte acumule — e não precisa de `LIMIT` nas
    partes, que o SQLite recusaria num `UNION`.
    """
    from processo_seletivo.ocupacao.models import EfeitoDeOcupacao

    universo = apuracao.universo or {}
    recorte = {
        "edital": apuracao.edital_id,
        "perfil_id": apuracao.perfil_id,
        "marco_id": apuracao.marco_id,
        "lista_id": apuracao.lista_id,
    }

    def porta(modelo, chave, nome, condicao=None):
        lidos = [str(i) for i in universo.get(chave) or []]
        return (
            modelo.objects.filter(condicao if condicao is not None else Q(**recorte))
            .exclude(id__in=lidos)
            .order_by()
            .annotate(porta=Value(nome, output_field=CharField()))
            .values_list("porta", flat=True)
        )

    partes = [
        porta(AcrescimoDeVagas, "acrescimosLidos", ACRESCIMO),
        porta(VagaNaoPreenchida, "naoPreenchidasLidas", DECLARACAO),
    ]
    if apuracao.corte_id is not None:
        partes.append(_saidas_posteriores(apuracao))
    if apuracao.lista_id is not None:
        # **E a quinta, da reservada: o efeito da ampla que ela não leu** (achado da revisão da
        # `184`, FR-252 da `016`). O aceite ou a desistência na ampla muda quem ocupa pela ampla, e
        # portanto quem a reservada computa — e a reservada continuava se dizendo vigente. A
        # apuração anterior a esta correção não tem a chave: para ela, posterior é o efeito
        # registrado depois de ela ser emitida, que é a única leitura possível sem os ids.
        efeitos_da_ampla = EfeitoDeOcupacao.objects.filter(
            edital=apuracao.edital_id,
            perfil_id=apuracao.perfil_id,
            marco_id=apuracao.marco_id,
            lista_id__isnull=True,
        )
        if "efeitosDaAmplaLidos" in universo:
            efeitos_da_ampla = efeitos_da_ampla.exclude(
                id__in=[str(i) for i in universo["efeitosDaAmplaLidos"]]
            )
        else:
            efeitos_da_ampla = efeitos_da_ampla.filter(registrado_em__gt=apuracao.emitida_em)
        partes.append(
            efeitos_da_ampla.order_by()
            .annotate(porta=Value(EFEITO_DA_AMPLA, output_field=CharField()))
            .values_list("porta", flat=True)
        )
        # **A quarta porta, da reservada: o acréscimo da ampla que ela não leu** (184, T-006). Ele
        # muda quem ocupa pela ampla, e portanto quem a reservada computa. Na mesma `UNION`, pelo
        # orçamento da `155`: nenhuma consulta a mais por recorte.
        lidos_da_ampla = [str(i) for i in universo.get("acrescimosDaAmplaLidos") or []]
        partes.append(
            AcrescimoDeVagas.objects.filter(
                edital=apuracao.edital_id,
                perfil_id=apuracao.perfil_id,
                marco_id=apuracao.marco_id,
                lista_id__isnull=True,
            )
            .exclude(id__in=lidos_da_ampla)
            .order_by()
            .annotate(porta=Value(AMPLA, output_field=CharField()))
            .values_list("porta", flat=True)
        )
    # **O efeito que alcança o Perfil vale neste recorte, onde quer que tenha nascido** (208,
    # D-006).
    # A mesma condição que `efeitos_do_recorte` lê: se as duas divergissem, a apuração nasceria
    # obsoleta pelo efeito que ela mesma leu, ou vigente apesar do que não leu.
    alcancam = Q(
        edital=apuracao.edital_id, perfil_id=apuracao.perfil_id
    ) & efeitos_de_ocupacao.que_alcancam(marco_id=apuracao.marco_id, lista_id=apuracao.lista_id)
    return set(porta(EfeitoDeOcupacao, "efeitosLidos", EFEITO, alcancam).union(*partes))


def _efeito_posterior(apuracao):
    """Efeito de ocupação que alcança o recorte e não estava entre os que a apuração leu (019)."""
    return EFEITO in _registros_posteriores(apuracao)


__all__ = [
    "acrescimos_do_recorte",
    "acrescimos_lidos_por",
    "alem_da_faixa",
    "apuracao_vigente",
    "com_o_restante",
    "recortes_do_marco",
    "causas_de_obsolescencia",
    "dentro_da_faixa",
    "progrediram_em_ordem",
    "fora_das_vagas",
    "fora_das_vagas_por_etapa",
    "habilitadas_e_saidas",
    "habilitadas_pelo_corte",
    "historico_do_recorte",
    "movimentos_lidos_por",
    "nao_preenchidas_do_recorte",
    "ocupacao_do_recorte",
    "ocupantes_da_ampla",
    "quem_ocupa_a_ampla",
]


# --- A nota do cadastro legado (162) --------------------------------------------------------------


def nota_do_cadastro_legado(conteudo, perfil_id):
    """A frase da FR-6947 para o Perfil publicado antes da `162` com número digitado, ou `None`.

    **O Edital continua dizendo o número que publicou**, e a publicação é imutável; o que se corrige
    é o que a condução sabe. Sem a nota, quem convoca leria "limitado em 6" e pararia no sexto, ou
    esperaria que o sistema parasse — e quem o sistema alcança é quem o corte alcança. A frase sai
    também quando os dois números coincidem (FR-6949): o sistema continua não aplicando o publicado.
    """
    from processo_seletivo.editais.domain import cadastro_de_reserva

    perfil = next(
        (
            item
            for item in (conteudo or {}).get("profiles") or []
            if isinstance(item, dict) and str(item.get("id")) == str(perfil_id)
        ),
        None,
    )
    if perfil is None:
        return None
    cadastro = cadastro_de_reserva.do_perfil(perfil)
    if not cadastro.legado:
        return None
    inicio = (
        f"O Edital publicou cadastro de reserva limitado em {cadastro.publicado}. O sistema não "
        "aplica esse número"
    )
    if not cadastro.por_lista:
        return f"{inicio}, e nenhum marco que convoca deste Perfil declara corte."
    if cadastro.alcance_cresce:
        return (
            f"{inicio}: a convocação alcança quem o corte alcança, e a faixa cresce pela faixa "
            "seguinte do corte, na ordem."
        )
    unico = cadastro.numero_unico
    if unico is not None:
        alcance = f"até {unico} classificados além das vagas" + (
            " em cada lista de concorrência" if cadastro.com_modalidade else ""
        )
    else:
        alcance = f"até {cadastro_de_reserva.frase_das_listas(cadastro.por_lista)}, além das vagas"
    return f"{inicio}: a convocação alcança quem o corte alcança — {alcance}."
