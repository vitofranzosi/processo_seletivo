"""Por que cada pessoa está na posição em que está, lido do caminho que o motor percorreu (228).

Função pura sobre a saída de `desempate.ordenar_com_trajetoria`: não consulta banco, não ordena e
não escreve frase. A ordem é a do motor; aqui só se lê o que ele registrou ao partir os grupos.

**A pergunta é sobre duas posições vizinhas** (015, FR-050). O ato grava, por pessoa, o **último**
critério que separou alguém no grupo dela, e com três ou mais empatados ele pode não ser o que a
separou de quem está à frente: com 46, 36 e 36 meses de experiência, a segunda ficou atrás da
primeira pela experiência, e o último critério do caminho dela é o que a separou da terceira. Por
isso a razão é procurada **no par**, e nunca lida da marca gravada.
"""

from decimal import Decimal

from processo_seletivo.classificacao.domain import combinacao
from processo_seletivo.classificacao.domain.desempate import _valor_do_criterio

#: A razão da posição.
PELA_NOTA, PELO_CRITERIO, A_FRENTE, DIVIDIDA = "nota", "criterio", "a_frente", "dividida"
#: O que um critério fez num conjunto de pessoas com a mesma nota.
SEPAROU, NAO_SEPAROU, NAO_FOI_PRECISO = "separou", "nao_separou", "nao_foi_preciso"


def chave_da_ordem(linhas):
    """O que duas ordenações precisam ter igual para que uma explique a outra (FR-13005)."""
    return [
        (
            str(item["inscricao_id"]),
            item["posicao"],
            None if item["pontuacao"] is None else Decimal(str(item["pontuacao"])),
            item["empate_residual"],
            str((item.get("separado_por") or {}).get("id") or ""),
        )
        for item in linhas
    ]


def _aplicados(item):
    """`{id do critério: separou?}` dos critérios oferecidos a um grupo em que a pessoa estava."""
    return {str(criterio.get("id")): passo == SEPAROU for passo, criterio, _ in item["trajetoria"]}


def _que_separou(frente, atras):
    """O primeiro critério do caminho que pôs `frente` antes de `atras`, e os que não puseram.

    O critério que não particionou o grupo — inclusive o que não se aplica por ausência (FR-071 da
    015) — não separou ninguém, mesmo quando os dois valores diferem. Por isso a pergunta começa
    pelo que o motor registrou, e só depois olha os valores.
    """
    antes = []
    for passo, criterio, _ in atras["trajetoria"]:
        if passo == SEPAROU and _valor_do_criterio(criterio, frente) != _valor_do_criterio(
            criterio, atras
        ):
            return criterio, antes
        antes.append(criterio)
    return None, antes


def razoes(linhas):
    """A razão de cada posição, na ordem de `linhas` (FR-13000 a FR-13003)."""
    por_posicao = {}
    for item in linhas:
        por_posicao.setdefault(item["posicao"], []).append(item)
    # As posições pulam os números que o empate consome: a vizinha se acha na lista delas.
    posicoes = sorted(por_posicao)
    lugar = {posicao: indice for indice, posicao in enumerate(posicoes)}
    saida = []
    for item in linhas:
        aqui = lugar[item["posicao"]]
        frente = por_posicao[posicoes[aqui - 1]][-1] if aqui else None
        da_mesma_nota = {str(pessoa["inscricao_id"]) for pessoa in item["grupo_da_pontuacao"]}
        razao = {
            "especie": PELA_NOTA,
            "frente": frente,
            "criterio": None,
            "antes": [],
            "seguinte": None,
            "dividem": [p for p in por_posicao[item["posicao"]] if p is not item],
            "mesma_nota": len(da_mesma_nota) - 1,
            # A mudança de grupo é dita junto de qualquer razão: quem abre o grupo pode estar
            # empatado dentro dele, e as duas coisas explicam a posição (FR-13003).
            "muda_de_grupo": frente is not None
            and str(frente.get("grupo_id")) != str(item.get("grupo_id")),
        }
        if frente is not None and str(frente["inscricao_id"]) in da_mesma_nota:
            criterio, antes = _que_separou(frente, item)
            razao.update(especie=PELO_CRITERIO, criterio=criterio, antes=antes)
        elif razao["dividem"]:
            razao["especie"] = DIVIDIDA
        elif len(da_mesma_nota) > 1:
            seguinte = por_posicao[posicoes[aqui + 1]][0]
            criterio, antes = _que_separou(item, seguinte)
            razao.update(especie=A_FRENTE, criterio=criterio, antes=antes, seguinte=seguinte)
        saida.append(razao)
    return saida


def comparacao(item, criterios, por_id, *, antes=2, depois=3):
    """Quem tem a mesma nota, critério a critério — ou `None` quando ninguém tem (FR-13008).

    **Só o valor que o motor usou aparece.** A data de nascimento de quem já fora separado pela
    experiência não entrou na conta de ninguém, e mostrá-la seria expor dado pessoal que não explica
    nada. É o caminho de **cada pessoa** que diz o que foi usado com ela.

    O conjunto é recortado à vizinhança: com quarenta pessoas na mesma nota, a tabela inteira
    repetida em cada linha faria a página crescer com o quadrado, e a pergunta é sobre os vizinhos.

    `por_id` são as linhas da ordem por inscrição: o grupo que o motor guarda traz os participantes
    como entraram, sem posição nem caminho.
    """
    empatados = item["grupo_da_pontuacao"]
    if len(empatados) < 2:
        return None
    ordenados = sorted(
        (por_id[str(p["inscricao_id"])] for p in empatados), key=lambda p: p["posicao"]
    )
    aqui = next(i for i, p in enumerate(ordenados) if p["inscricao_id"] == item["inscricao_id"])
    vizinhos = ordenados[max(0, aqui - antes) : aqui + depois + 1]
    caminhos = {str(p["inscricao_id"]): _aplicados(p) for p in ordenados}
    linhas = [
        {
            "pessoa": pessoa,
            "esta": pessoa["inscricao_id"] == item["inscricao_id"],
            "valores": [
                {
                    "aplicado": str(criterio.get("id")) in caminhos[str(pessoa["inscricao_id"])],
                    "criterio": criterio,
                    "valor": _valor_do_criterio(criterio, pessoa),
                }
                for criterio in criterios
            ],
        }
        for pessoa in vizinhos
    ]
    efeitos = []
    for criterio in criterios:
        chave = str(criterio.get("id"))
        usos = [caminho[chave] for caminho in caminhos.values() if chave in caminho]
        efeitos.append(NAO_FOI_PRECISO if not usos else SEPAROU if any(usos) else NAO_SEPAROU)
    return {
        "criterios": criterios,
        "linhas": linhas,
        "efeitos": efeitos,
        "outras": len(ordenados) - len(vizinhos),
        "total": len(ordenados),
    }


def conta(marco, etapas, pontuacoes, pontuacao):
    """As parcelas da nota, ou `None` quando não há nota (FR-13006).

    A conta é refeita pelas funções do motor, e só é devolvida quando chega à nota mostrada.
    """
    if pontuacao is None:
        return None
    parcelas = []
    total = soma_dos_pesos = Decimal("0")
    for identidade in (str(item) for item in marco.get("stages") or []):
        etapa = etapas.get(identidade) or {}
        if combinacao.e_porta(etapa):
            continue
        nota = Decimal(str(pontuacoes[identidade]))
        peso = combinacao.peso_da_etapa(etapa)
        total += nota * peso
        soma_dos_pesos += peso
        parcelas.append(
            {
                "etapa_id": identidade,
                "nome": etapa.get("name") or "",
                "nota": nota,
                "peso": peso,
                "produto": nota * peso,
            }
        )
    divide = combinacao.divide_pela_soma_dos_pesos(marco)
    refeita = combinacao.combinar(marco, etapas, pontuacoes)
    if refeita is combinacao.SEM_PONTUACAO or refeita != Decimal(str(pontuacao)):
        return None
    return {
        "parcelas": parcelas,
        "total": total,
        "divisor": soma_dos_pesos if divide else None,
        "pontuacao": refeita,
        # Uma Etapa só, de peso 1 ou em média: a nota do marco é a dela, e não há conta a mostrar.
        "simples": len(parcelas) == 1 and (divide or parcelas[0]["peso"] == 1),
        "arredondou": (total / soma_dos_pesos if divide else total) != refeita,
    }


__all__ = [
    "A_FRENTE",
    "DIVIDIDA",
    "NAO_FOI_PRECISO",
    "NAO_SEPAROU",
    "PELA_NOTA",
    "PELO_CRITERIO",
    "SEPAROU",
    "chave_da_ordem",
    "comparacao",
    "conta",
    "razoes",
]
