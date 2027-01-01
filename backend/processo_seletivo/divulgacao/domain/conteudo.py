"""As **duas** projeções do ato, e a fronteira que passa entre elas.

`compor(ato)` lê o ato, as suas posições, as inscrições consideradas e a versão normativa que ele
cita, e devolve duas coisas que **não** se misturam:

- **a pública** — o que a instituição divulga: posição, nome, protocolo, modalidade e pontuação, de
  quem recebeu posição. Sem identificador de inscrição, sem dado pessoal interno, sem valor de
  desempate (FR-018 a FR-020);
- **a individual** — uma linha por participante **considerado**, inclusive quem não recebeu
  posição, com a situação e o motivo. É o que a Área do Candidato lê, e é o que **não** atravessa a
  fronteira pública (FR-017, FR-059).

Elas vão para lugares diferentes de propósito (T-010): a pública vira `conteudo_publico`, bytes
canônicos com resumo; a individual vira linhas de `SituacaoDivulgada`. Guardá-las juntas faria toda
leitura pública carregar também o individual, e a fronteira passaria a depender de o template não
renderizar o que a view já tem em mãos.

**Todo rótulo já vem resolvido** (FR-013). Nada na renderização traduz enum nem resolve
identificador: quem lê os bytes lê texto de gente. A única exceção declarada é `marco_codigo`, que
é dado de **ordenação** e não de leitura — ver abaixo.

**`PosicaoNaOrdem.desempate` não é lido.** A coluna não aparece na consulta, e é assim que a FR-020
deixa de depender de disciplina: não há valor em mãos a filtrar depois.
"""

from decimal import Decimal, InvalidOperation

from processo_seletivo.classificacao.domain.nomes import edital_por_extenso, nomes_do_marco
from processo_seletivo.classificacao.models import PosicaoNaOrdem
from processo_seletivo.divulgacao.domain import vocabulario_dos_atos as vocabulario
from processo_seletivo.divulgacao.domain.inscricoes import AMPLA_CONCORRENCIA
from processo_seletivo.divulgacao.models import Natureza, SituacaoDivulgada
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.shared.texto import nome_na_publicacao

# As colunas que a projeção lê. `desempate` está **fora**, e a ausência é o requisito (FR-020).
COLUNAS_DA_POSICAO = (
    "inscricao_id",
    "posicao",
    "pontuacao_combinada",
    "modalidade_id",
    "consequencia",
    "motivo",
    "empate_residual",
    # O grupo com que a inscrição entrou **nesta** ordem (204, FR-10822). Só o ato do marco com
    # prioridade por grupo o tem.
    "grupo_id",
    "inscricao__nome",
    "inscricao__protocolo",
)

ESCALA_PADRAO = 2


def compor(ato):
    """As duas projeções do ato, com os rótulos da versão que ele cita já resolvidos.

    Devolve `{"cabecalho": ..., "posicoes": ..., "situacoes": ...}`. O cabeçalho traz só o que
    existe **antes** do ato de publicar: natureza, autoridade e instante são escolha ou consequência
    do POST, e entram em `conteudo_divulgado`.
    """
    conteudo = ato.versao.content
    nomes = nomes_do_marco(conteudo, perfil_id=ato.perfil_id, marco_id=ato.marco_id)
    perfil, marco, modalidades = nomes["perfil"], nomes["marco"], nomes["modalidades"]
    escala = _escala(marco)
    grupos = grupos_de_prioridade.por_id(conteudo)

    linhas = list(
        PosicaoNaOrdem.objects.filter(ato=ato)
        .order_by("posicao", "inscricao__protocolo", "inscricao_id")
        .values(*COLUNAS_DA_POSICAO)
    )

    posicoes, situacoes = [], []
    for linha in linhas:
        pontuacao = _apresentar(linha["pontuacao_combinada"], escala)
        if linha["posicao"] is None:
            situacoes.append(
                {
                    "inscricao_id": linha["inscricao_id"],
                    "situacao": SituacaoDivulgada.Situacao.SEM_POSICAO,
                    "posicao": None,
                    "compartilhada": False,
                    "pontuacao": "",
                    "motivo": linha["motivo"] or "",
                    # Para a prévia dizer quantos ficaram sem posição sem repetir o motivo, que
                    # traz a nota da pessoa ou o que a comissão escreveu (270, FR-17405).
                    "consequencia": linha["consequencia"] or "",
                }
            )
            continue
        posicoes.append(
            {
                "posicao": linha["posicao"],
                # O empate residual dito como ele é: posição compartilhada. Nenhum desempate é
                # inventado para desfazê-lo, e nenhum valor de critério atravessa (FR-014).
                "compartilhada": bool(linha["empate_residual"]),
                "candidato": nome_na_publicacao(linha["inscricao__nome"]),
                "protocolo": linha["inscricao__protocolo"] or "",
                "modalidade": modalidades.get(str(linha["modalidade_id"]), ""),
                "pontuacao": pontuacao,
                # **Só o nome do grupo**, e nunca por que a pessoa está nele: o rebaixamento e o
                # motivo são da área do candidato (204, Princípio XIII). A chave só existe onde há
                # grupo, e o resultado do Edital sem grupos continua byte a byte (FR-10823).
                **(
                    {"grupo": (grupos.get(str(linha["grupo_id"])) or {}).get("name") or ""}
                    if linha["grupo_id"]
                    else {}
                ),
            }
        )
        situacoes.append(
            {
                "inscricao_id": linha["inscricao_id"],
                "situacao": SituacaoDivulgada.Situacao.CLASSIFICADA,
                "posicao": linha["posicao"],
                "compartilhada": bool(linha["empate_residual"]),
                "pontuacao": pontuacao,
                "motivo": "",
            }
        )

    return {
        "cabecalho": {
            "processo": nomes["processo"],
            "edital": edital_por_extenso(conteudo, ato.edital),
            "perfil": perfil.get("name", "") or "",
            "marco": marco.get("name", "") or "",
            # **Dado de ordenação, não de leitura.** A 015 emite os marcos ordenados por `code`, e
            # essa é a ordem normativa em que eles se sucedem no certame. Congelá-lo é o que
            # permite à Área do Candidato ordenar os blocos sem reabrir a versão do ato — leitura
            # que a fronteira pública não faz — e sem cair na ordem em que a instituição divulgou,
            # que não é a ordem em que os marcos existem. Nem a página, nem o documento, nem a Área
            # o exibem: o que se mostra é `marco`, o nome publicado (FR-013).
            "marco_codigo": marco.get("code", "") or "",
            # **A lista de concorrência, nomeada** (021, FR-045). Quem lê a ordem publicada precisa
            # saber de qual lista ela é: num certame com cotas há três, e uma ordem sem essa
            # identificação é indistinguível das outras duas. Vazio na ampla concorrência, que é o
            # que todo resultado anterior à 021 é.
            "lista": modalidades.get(str(ato.lista_id), "") if ato.lista_id else "",
            "ato": {"id": str(ato.id), "emitido_em": ato.emitido_em.isoformat()},
            # **A proveniência do sorteio, quando a ordem veio de um** (021, FR-046). A chave só
            # existe quando existe sorteio: um ato computado não carrega campo vazio, pela mesma
            # razão que a retificação não carrega — o resumo canônico cobre o que foi divulgado, e
            # uma chave nula em todo documento afirmaria "este resultado não foi sorteado" em
            # milhares de atos que nunca tiveram a pergunta colocada.
            **_proveniencia_do_sorteio(ato),
        },
        "posicoes": posicoes,
        "situacoes": situacoes,
    }


def _proveniencia_do_sorteio(ato):
    """Identidade, algoritmo, semente e resumos — os cinco dados que a FR-046 manda exibir.

    Lidos do `Sorteio`, e não recompostos: o documento reproduz o que foi divulgado, e recalcular
    aqui faria uma leitura posterior mudar a frase de um ato já praticado.
    """
    sorteio = getattr(ato, "sorteio", None)
    if sorteio is None:
        return {}
    return {
        "sorteio": {
            "id": str(sorteio.id),
            "algoritmo": _algoritmo_do_sorteio(sorteio),
            "semente": sorteio.semente_normalizada,
            "relacao_id": str(sorteio.relacao_id),
            "relacao_resumo": sorteio.relacao.resumo,
            "metodo_resumo": sorteio.metodo_hash,
            "manifesto_resumo": sorteio.manifesto_hash,
            "executado_em": sorteio.executado_em.isoformat(),
        }
    }


def _algoritmo_do_sorteio(sorteio):
    from processo_seletivo.sorteios.domain.metodo import metodo_declarado

    declarado = metodo_declarado(
        sorteio.relacao.versao.content,
        perfil_id=sorteio.relacao.perfil_id,
        marco_id=sorteio.relacao.marco_id,
    )
    return (declarado or {}).get("algorithm", "")


def conteudo_divulgado(composicao, *, natureza, publicado_em, signatario, unidade, retificacoes=()):
    """A forma final de `conteudo_publico` — a pública, acrescida do que o ato de publicar decide.

    **A projeção individual não entra.** O resumo publicado é o do que foi divulgado, que é o que a
    SC-004 afirma; incluí-la faria o resumo cobrir também o que não foi divulgado (T-010).

    **As causas da retificação entram, e são decididas aqui** (FR-088, FR-112). A página e o
    documento leem estes mesmos bytes, e é daí que vem a correspondência entre os dois: derivá-las
    de novo na renderização faria uma decisão posterior mudar a frase de um ato já praticado. A
    chave só existe quando há causa — divulgação que não corrige nada não carrega campo vazio.

    **São várias, e não uma.** Um ato pode citar mais de uma decisão, e a ordem em que elas entram
    é a que o selector fixa: o conteúdo entra no resumo canônico, e ordem instável faria o mesmo
    ato produzir bytes diferentes a cada publicação.
    """
    rotulo = Natureza(natureza).label
    cabecalho = composicao["cabecalho"]
    return {
        "cabecalho": {
            **cabecalho,
            "titulo": _titulo(rotulo, cabecalho["perfil"]),
            "natureza": str(natureza),
            "natureza_rotulo": rotulo,
            "publicado_em": publicado_em.isoformat(),
            "signatario_nome": signatario.nome,
            "signatario_cargo": signatario.cargo,
            # O ato de nomeação e a unidade entraram com a 060 (FR-1128). Ficam **nos bytes**, como
            # o signatário: a página e o documento os leem daqui, e a unidade renomeada depois não
            # alcança o ato já praticado.
            "signatario_ato_de_nomeacao": signatario.ato_de_nomeacao,
            "unidade": {
                "sigla": unidade.sigla,
                "nome": unidade.nome,
                "cabecalho": list(unidade.cabecalho),
            },
            **({"retificacoes": list(retificacoes)} if retificacoes else {}),
            # O rótulo da coluna do nome, gravado no ato (revisão de 13/11), no cabeçalho: o
            # primeiro nível dos bytes é contrato da `017` (cabeçalho e posições). O ato anterior,
            # sem ele, continua dizendo "Candidato" na página e no PDF.
            **vocabulario.para_gravar(),
        },
        "posicoes": composicao["posicoes"],
    }


def _titulo(rotulo, perfil):
    return f"{rotulo} — {perfil}" if perfil else rotulo


def partes_por_grupo(posicoes):
    """As posições divididas por grupo, na ordem em que o ato as deu — `[{"grupo", "posicoes"}]`.

    O ato do marco com prioridade já ordenou por grupo, e por isso basta cortar onde o nome muda
    (204, FR-10822). Sem grupo — todo ato anterior, e o marco que não prioriza —, uma parte sem
    nome, e a página e o documento omitem o título.
    """
    partes = []
    for item in posicoes:
        grupo = item.get("grupo") or ""
        if not partes or partes[-1]["grupo"] != grupo:
            partes.append({"grupo": grupo, "posicoes": []})
        partes[-1]["posicoes"].append(item)
    return partes


def nome_da_lista(cabecalho):
    """O recorte que a publicação ordena, com nome mesmo quando é a ampla concorrência.

    `compor` grava `lista` vazia no ato sem lista — e o ato sem lista **é** a ampla concorrência, o
    que toda publicação anterior à `021` também é. O vazio é verdade nos bytes e não serve a quem
    lê: a página do Edital listava as três ordens de um marco com o mesmo texto, e só a lista as
    distingue. Uma função só para o documento e para a página, para que os dois não divirjam no
    nome do mesmo recorte.
    """
    # A constante é a da relação das inscrições (148): os dois atos nomeiam a mesma lista, e uma
    # grafia em cada módulo os deixaria divergir sem que teste algum comparasse.
    return cabecalho.get("lista") or AMPLA_CONCORRENCIA


def _escala(marco):
    """As casas decimais que o **marco** declarou — a apresentação não decide de novo.

    A pontuação já foi arredondada pela regra do marco quando a ordem foi calculada; aqui só se
    escreve o número com as casas que ele declara. Ler a escala de outro lugar faria a divulgação
    apresentar uma precisão que o ato não tem.
    """
    escala = (marco.get("rounding") or {}).get("scale")
    return escala if isinstance(escala, int) and escala >= 0 else ESCALA_PADRAO


def _apresentar(valor, escala):
    """`185,00` — decimal já formatado como texto, na apresentação institucional.

    Vai formatado para os bytes porque reformatar na renderização seria decidir de novo: a página
    e o documento leem os mesmos bytes, e é daí que vem a correspondência entre os dois (FR-064).
    """
    if valor is None:
        return ""
    try:
        numero = Decimal(str(valor)).quantize(Decimal(1).scaleb(-escala))
    except (InvalidOperation, TypeError, ValueError):
        return str(valor)
    return f"{numero:f}".replace(".", ",")


__all__ = ["compor", "conteudo_divulgado"]
