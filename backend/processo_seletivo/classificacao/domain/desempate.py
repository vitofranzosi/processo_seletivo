"""A ordem entre participantes: pontuação, critérios publicados e o empate que sobrevive a todos.

Função pura, e a tabela-verdade inteira cabe num teste unitário.

**A ordem dos critérios é a norma.** Eles são aplicados na sequência que o Edital publicou, e o
código não decide quais existem, em que ordem se aplicam nem qual parâmetro cada um recebe — isso
viaja no snapshot e é retificável (D-004).

**Valor ausente é declarado, nunca inferido.** `whenMissing` diz o que fazer quando o valor que o
critério consome não existe: `ULTIMO_NO_CRITERIO` põe quem não tem por último **naquele critério**,
e `CRITERIO_NAO_SE_APLICA` faz o critério não separar aquele par. O silêncio não vira zero, não vira
último lugar e não vira critério pulado — ele nem chega aqui, porque impede a publicação da regra.

**O empate que sobrevive a todos os critérios não é resolvido.** O sistema não ordena por
identificador, nome, instante de criação nem ordem de retorno do banco: os empatados compartilham
posição, e o ato registra que ali não existe ordem normativa (D-005).

**A numeração é a padrão.** A posição de alguém é o número de participantes à frente dele mais um,
e as posições consumidas por um grupo empatado são puladas — `1, 1, 3`. É o que preserva a contagem
do corte: "os N primeiros" seleciona N pessoas quando nenhum empate atravessa a N-ésima posição.
"""

from decimal import Decimal

ULTIMO_NO_CRITERIO = "ULTIMO_NO_CRITERIO"
CRITERIO_NAO_SE_APLICA = "CRITERIO_NAO_SE_APLICA"

MAIOR_PONTUACAO_NA_ETAPA = "MAIOR_PONTUACAO_NA_ETAPA"
MAIOR_VALOR_DE_FATO = "MAIOR_VALOR_DE_FATO"
MENOR_VALOR_DE_FATO = "MENOR_VALOR_DE_FATO"

MAIOR_PRIMEIRO = {MAIOR_PONTUACAO_NA_ETAPA, MAIOR_VALOR_DE_FATO}


def etapas_do_desempate(marco):
    """As Etapas que um critério do marco compara **sem que o marco as enumere** (114, FR-3546).

    "Em caso de empate, a maior nota na Entrevista", num marco que só soma a Prova, é norma legítima
    — e até a `114` o cálculo lia só as Etapas enumeradas, de modo que o critério nunca separava
    ninguém (achado A11). Estas Etapas contribuem **só com a nota, e só para o desempate**: a
    consequência registrada nelas não decide quem tem posição (FR-3548).

    É uma resposta só para o cálculo, a prévia e a reprodução. A conferência da proveniência no
    banco (`classificacao/0007`) faz a mesma pergunta em SQL, e o teste da trigger prende as duas.
    """
    enumeradas = {str(item) for item in marco.get("stages") or []}
    saida = []
    for criterio in sorted(marco.get("tiebreakers") or [], key=lambda c: c.get("order") or 0):
        if criterio.get("type") != MAIOR_PONTUACAO_NA_ETAPA:
            continue
        etapa = (criterio.get("parameters") or {}).get("stageId")
        if etapa and str(etapa) not in enumeradas and str(etapa) not in saida:
            saida.append(str(etapa))
    return saida


def etapas_que_a_ordem_le(marco):
    """As Etapas cujos Resultados decidem a ordem do marco: as enumeradas e as do desempate (114).

    É a **dependência efetiva** da ordem, e por isso a resposta de todas as perguntas "esta nota
    alcança esta ordem?": o que o cálculo lê, o que o filtro da Supervisão vigia e a que Etapa um
    recurso precisa estar ligado para ser pertinente ao marco (114, D-005). Não é "todas as Etapas
    do Edital": uma Etapa que nenhum critério compara não muda posição nenhuma, e um recurso contra
    ela impedir a definitiva desta ordem seria parar o certame por disputa alheia.

    Ler a Etapa não lhe dá as outras funções: somar na nota final continua sendo só das enumeradas
    (`combinacao`), e decidir quem tem posição também
    (`universo_classificavel.que_decidem_posicao`).
    """
    return [str(item) for item in marco.get("stages") or []] + etapas_do_desempate(marco)


def _valor_do_criterio(criterio, participante):
    """O valor que este critério consome deste participante, ou `None` quando não existe."""
    parametros = criterio.get("parameters") or {}
    if criterio.get("type") == MAIOR_PONTUACAO_NA_ETAPA:
        return (participante.get("pontuacoes") or {}).get(str(parametros.get("stageId")))
    return (participante.get("fatos") or {}).get(str(parametros.get("factId")))


def particiona_o_grupo(criterio, grupo):
    """Este critério separa alguém **dentro deste grupo**? (FR-071)

    A pergunta é do **grupo**, e não do par. `CRITERIO_NAO_SE_APLICA` avaliado par a par produzia
    comparação não transitiva: bastava o critério não se aplicar a dois pares por ausência e
    aplicar-se ao terceiro para existir A > B > C > A — e aí as permutações da mesma entrada davam
    ordens diferentes, sob a mesma regra publicada.

    Avaliado por grupo, o critério ou particiona o grupo inteiro ou não particiona nenhum par dele,
    e a ordem volta a ser função só das entradas e da norma (FR-070).
    """
    valores = [_valor_do_criterio(criterio, item) for item in grupo]
    if criterio.get("whenMissing") == CRITERIO_NAO_SE_APLICA and any(v is None for v in valores):
        # Ausência em **qualquer** membro desliga o critério para este grupo — e só para ele. Quem
        # está noutro grupo não desativa nada, que é a diferença entre esta regra e a global.
        return False
    return len(_grupos_por_valor(criterio, grupo)) > 1


def _grupos_por_valor(criterio, grupo):
    """O grupo quebrado por valor, na ordem que o critério declara — ausentes sempre no fim.

    **Não se ordena negando o valor.** A primeira redação fazia `-valor` para inverter o sentido, e
    isso quebrava em dois lugares: `Decimal` não é `int` nem `float`, de modo que a inversão era
    silenciosamente ignorada para pontuações — o "maior primeiro" ordenava ao contrário —, e fato
    do tipo data não admite negação nenhuma. Ordenar os **valores distintos** e reverter a
    sequência funciona para os três tipos que o domínio conhece.
    """
    presentes, ausentes = {}, []
    for item in grupo:
        valor = _valor_do_criterio(criterio, item)
        if valor is None:
            ausentes.append(item)
        else:
            presentes.setdefault(valor, []).append(item)
    ordenados = sorted(presentes, reverse=criterio.get("type") in MAIOR_PRIMEIRO)
    saida = [presentes[valor] for valor in ordenados]
    if ausentes:
        # `ULTIMO_NO_CRITERIO`: quem não tem o valor fica atrás de quem tem, **neste** critério.
        saida.append(ausentes)
    return saida


def _particionar(grupo, criterios, trajetoria=()):
    """O grupo, quebrado pelo primeiro critério que o particiona, recursivamente.

    Devolve lista de `(subgrupo, trajetoria)`. Um critério que não particiona **não encerra a
    sequência**: o próximo é oferecido ao mesmo grupo (FR-072).

    A trajetória é o caminho do subgrupo — cada critério oferecido a ele ou a um grupo que o
    continha, com o que fez: `("separou", criterio, grupo)` ou `("nao_separou", criterio, grupo)`.
    O critério que separou, que o ato grava, é o último `separou` dela. Registrar o caminho inteiro
    custa uma tupla por critério oferecido, e é o que deixa a prévia explicar a ordem sem fazer uma
    segunda partição por fora (094, D-011).
    """
    if len(grupo) <= 1:
        return [(grupo, trajetoria)]
    ordenados = sorted(criterios, key=lambda item: item.get("order") or 0)
    for indice, criterio in enumerate(ordenados):
        if not particiona_o_grupo(criterio, grupo):
            trajetoria = (*trajetoria, ("nao_separou", criterio, grupo))
            continue
        saida = []
        separou = (*trajetoria, ("separou", criterio, grupo))
        for subgrupo in _grupos_por_valor(criterio, grupo):
            saida.extend(_particionar(subgrupo, ordenados[indice + 1 :], separou))
        return saida
    return [(grupo, trajetoria)]


def _ultimo_que_separou(trajetoria):
    return next(
        (criterio for passo, criterio, _ in reversed(trajetoria) if passo == "separou"), None
    )


def _por_grupo(participantes, precedencia):
    """Os participantes em blocos, um por grupo de prioridade, na ordem deles (204, FR-10813).

    `precedencia` é `{id do grupo: 1, 2, 3…}`. Sem ela, um bloco só, com todos: é a ordem de antes.
    Quem não tem grupo conhecido fica no último bloco. A inscrição enviada num Edital com grupos
    sempre tem o seu; o bloco existe para que a ausência nunca passe alguém à frente.
    """
    if not precedencia:
        return [list(participantes)]
    ultimo = len(precedencia) + 1
    blocos = {}
    for participante in participantes:
        ordem = precedencia.get(str(participante.get("grupo_id")), ultimo)
        blocos.setdefault(ordem, []).append(participante)
    return [blocos[ordem] for ordem in sorted(blocos)]


def ordenar_com_trajetoria(participantes, criterios, *, precedencia=None):
    """`ordenar`, com o caminho que levou cada um à sua posição (094, D-011).

    Cada item traz, além do que `ordenar` devolve, `trajetoria` — a lista de
    `(passo, criterio, grupo)` na ordem em que os critérios foram oferecidos ao grupo dele — e
    `grupo_da_pontuacao`, os participantes com a mesma pontuação combinada.

    **É uma partição só.** `ordenar` é esta função sem as duas chaves, e não uma segunda
    implementação: recompor a trajetória fora daqui seria outra ordenação, que poderia discordar da
    oficial em silêncio. As chaves também não vão para `ordenar` direto, porque a saída dela chega à
    emissão do ato, e uma chave com listas de participantes viajaria até onde ninguém a espera.

    **A ordem dos critérios é a norma.** Eles são aplicados na sequência que o Edital publicou;
    o elaborador declara quais existem e com quais parâmetros, e o código só os aplica (D-004).

    **O grupo de prioridade parte antes de tudo** (204, FR-10813): com `precedencia`, a partição por
    pontuação e os critérios rodam dentro de cada grupo, e as posições seguem contínuas de um para o
    outro. Dois candidatos de grupos diferentes com a mesma nota não estão empatados — quem decide
    entre eles é o grupo.
    """

    def _do_maior_para_o_menor(par):
        # Pontuação nula é o marco sem parcela numérica: todos entram no mesmo grupo, e a ordem
        # entre grupos não se coloca porque só existe um (FR-077, FR-078).
        valor = par[1][0].get("pontuacao")
        return Decimal("0") if valor is None else Decimal(str(valor))

    def _grupos_por_pontuacao(bloco):
        por_pontuacao = {}
        for participante in bloco:
            por_pontuacao.setdefault(str(participante.get("pontuacao")), []).append(participante)
        ordenados = sorted(por_pontuacao.items(), key=_do_maior_para_o_menor, reverse=True)
        return [grupo for _, grupo in ordenados]

    resultado = []
    for grupo in (
        grupo
        for bloco in _por_grupo(participantes, precedencia)
        for grupo in _grupos_por_pontuacao(bloco)
    ):
        for subgrupo, trajetoria in _particionar(grupo, criterios):
            # A posição é quantos estão à frente mais um: o grupo anterior consome as posições que
            # ocupou, e este começa na seguinte — `1, 1, 3` (FR-026).
            posicao = len(resultado) + 1
            empatado = len(subgrupo) > 1
            separou = _ultimo_que_separou(trajetoria)
            for item in subgrupo:
                resultado.append(
                    {
                        **item,
                        "posicao": posicao,
                        "separado_por": separou,
                        "empate_residual": empatado,
                        "trajetoria": list(trajetoria),
                        "grupo_da_pontuacao": grupo,
                    }
                )
    return resultado


def ordenar(participantes, criterios, *, precedencia=None):
    """Os classificáveis em ordem, com posição, empate residual e o critério que separou.

    **Partição sucessiva de grupos, e não comparação par a par.** A pontuação combinada separa
    primeiro; dentro de cada grupo empatado, cada critério publicado é oferecido na ordem, e o
    primeiro que particiona o grupo o quebra em subgrupos — sobre os quais os critérios seguintes
    são oferecidos de novo. Um critério que não particiona não encerra a sequência.

    É essa forma que torna a ordem **transitiva**, e portanto determinística: ela não depende de
    comparar pares, e por isso não pode ter ciclo (FR-070, FR-071, FR-072).

    É `ordenar_com_trajetoria` sem `trajetoria` e `grupo_da_pontuacao`: a saída daqui chega ao ato,
    e o caminho da partição é só da prévia.
    """
    return [
        {
            chave: valor
            for chave, valor in item.items()
            if chave not in ("trajetoria", "grupo_da_pontuacao")
        }
        for item in ordenar_com_trajetoria(participantes, criterios, precedencia=precedencia)
    ]
