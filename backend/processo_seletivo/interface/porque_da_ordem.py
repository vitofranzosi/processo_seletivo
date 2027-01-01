"""O que as páginas da classificação dizem da ordem: por quê, por quais regras e até onde (228).

Nada aqui calcula posição, nota, corte ou vaga. A razão vem de
`classificacao.application.explicacao`, que lê o caminho do motor; a faixa prevista vem da função
que a simulação da composição já usa, sobre as posições mostradas. Este módulo põe isso em frases,
nas palavras do Edital.

**Uma redação só, para a lista e para o ato.** A mesma pessoa, com a mesma nota e o mesmo critério,
precisa ler o mesmo motivo antes e depois de a lista ser classificada.

**Faixa não é vaga** (FR-13012). Todo texto que fala da faixa diz também o que ela não é: ordem,
faixa, ocupação e convocação são quatro coisas, praticadas em quatro atos, e a pessoa que concorre
pela reserva aparece em mais de uma lista e ocupa no máximo uma vaga.
"""

import re
from datetime import date

from django.urls import reverse
from django.utils import timezone

from processo_seletivo.classificacao.application import previa
from processo_seletivo.classificacao.application.corte import linha_do_quadro
from processo_seletivo.classificacao.domain import explicacao as dominio
from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.classificacao.domain.nomes import nomes_do_marco
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.interface import conferencia_da_ordem
from processo_seletivo.interface.templatetags.interface_extras import contagem, pontuacao
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    REDACAO_VIGENTE,
    criterio_por_extenso,
    por_identificador,
)
from processo_seletivo.publicacoes.infrastructure.pdf import (
    frase_do_arredondamento,
    frases_da_combinacao,
)

PREVISTA, DEFINIDA, RECUSADA, SEM_LINHA, NINGUEM = (
    "prevista",
    "definida",
    "recusada",
    "sem_linha",
    "ninguem",
)
#: O que a faixa é, na língua de quem conduz (273, D-002). Com Etapa seguinte, avançar; sem ela,
#: poder ser convocado. `limite` nomeia o último lugar dela no meio da frase.
AVANCAR = {
    "definida": "Avançam até aqui",
    "prevista": "Avançariam até aqui",
    "regra": "Quem avança",
    "ato": "quem avança se define",
    "nao_e_vaga": "Avançar não é ter vaga.",
    "numero": {DEFINIDA: "avançam", PREVISTA: "avançariam"},
    "limite": "último lugar que avançaria",
    "entra": "passa a avançar",
    "sai": "deixa de avançar",
    "pelas_duas": "pode avançar pelas duas listas",
    "verbo": "Avançam",
    "verbo_um": "Avança",
    "ninguem": "Ninguém avança",
}
CONVOCAR = {
    "definida": "Podem ser convocadas até aqui",
    "prevista": "Poderiam ser convocadas até aqui",
    "regra": "Quem pode ser convocado",
    "ato": "até quem pode ser convocado se define",
    "nao_e_vaga": "Poder ser convocado não é ter vaga.",
    "numero": {DEFINIDA: "podem ser convocadas", PREVISTA: "poderiam ser convocadas"},
    "limite": "último lugar que poderia ser convocado",
    "entra": "passa a poder ser convocada",
    "sai": "deixa de poder ser convocada",
    "pelas_duas": "pode estar dentro do limite nas duas listas",
    "verbo": "Podem ser convocadas",
    "verbo_um": "Pode ser convocada",
    "ninguem": "Ninguém pode ser convocado",
}

# "informado na inscrição" diz ao candidato de onde veio o valor; aqui, repetido em cada linha, ele
# empurra para longe a única coisa que a linha existe para dizer.
_ORIGEM_DO_FATO = re.compile(r",? informad[oa] na inscrição|, registrada no cadastro do candidato")


# --- A razão de cada posição ---------------------------------------------------------------------


def textos_dos_criterios(conteudo, *, perfil_id, marco_id, redacao=REDACAO_VIGENTE):
    """`{id: frase publicada}` dos critérios do marco, pela versão que se está lendo."""
    nomes = nomes_do_marco(conteudo, perfil_id=perfil_id, marco_id=marco_id)
    etapas = por_identificador(conteudo.get("stages"))
    fatos = por_identificador(nomes["perfil"].get("declaredFacts"))
    # Pela ordem publicada, e não pela da lista gravada: é nela que o motor os aplica, e é por ela
    # que a página os numera.
    criterios = sorted(
        nomes["marco"].get("tiebreakers") or [], key=lambda item: item.get("order") or 0
    )
    return {
        str(criterio.get("id")): criterio_por_extenso(criterio, etapas, fatos, redacao=redacao)
        for criterio in criterios
    }


def _curto(textos, criterio):
    return _ORIGEM_DO_FATO.sub("", textos.get(str(criterio.get("id")), ""))


def escrever_valor(valor):
    """Um valor como a tela o escreve: a nota, a data, ou que não foi informado."""
    if valor is None:
        return "não informado"
    if isinstance(valor, date):
        return f"{valor:%d/%m/%Y}"
    return pontuacao(valor)


def _os_dois(criterio, frente, atras):
    """ ", 76 contra 62" — os valores que decidiram, na linha.

    **A data não vai na linha**, e sim no detalhe: "tem data de nascimento mais antiga" já responde
    por que uma está à frente da outra, e a lista inteira não precisa exibir nascimento de ninguém.
    """
    a = dominio._valor_do_criterio(criterio, frente)
    b = dominio._valor_do_criterio(criterio, atras)
    if b is None:
        return " (o desta pessoa não foi informado)"
    if isinstance(a, date):
        return ""
    return f": {escrever_valor(a)}, contra {escrever_valor(b)}"


def _nomear(pessoas, nomes, limite=3):
    ditos = [nomes.get(str(p["inscricao_id"]), "") for p in pessoas]
    if len(ditos) > limite:
        return f"{', '.join(ditos[:limite])} e mais {len(ditos) - limite}"
    return ditos[0] if len(ditos) == 1 else f"{', '.join(ditos[:-1])} e {ditos[-1]}"


def _frase(item, razao, textos, nomes, grupos):
    """`{antes, destaque, depois}` — o critério sai em destaque, e o resto é a frase em volta."""
    tem_nota = item["pontuacao"] is not None
    mesma = "Mesma nota de" if tem_nota else "Empate com"
    especie, criterio = razao["especie"], razao["criterio"]
    antes, destaque, depois = "", "", ""
    if especie == dominio.PELO_CRITERIO:
        antes = f"{mesma} {_nomear([razao['frente']], nomes)}, que tem "
        destaque = _curto(textos, criterio)
        depois = _os_dois(criterio, razao["frente"], item)
        iguais = [_curto(textos, c) for c in razao["antes"]]
        if iguais:
            depois += f". Não separou os dois: {'; '.join(iguais)}"
        if razao["dividem"]:
            depois += f". Divide a posição com {_nomear(razao['dividem'], nomes)}"
    elif especie == dominio.A_FRENTE:
        outras = razao["mesma_nota"]
        quem = "outra pessoa" if outras == 1 else f"outras {outras} pessoas"
        antes = f"{mesma} {quem}; está à frente por "
        destaque = _curto(textos, criterio)
        valor = dominio._valor_do_criterio(criterio, item)
        depois = "" if isinstance(valor, date) else f": {escrever_valor(valor)}"
    elif especie == dominio.DIVIDIDA:
        antes = f"{mesma} {_nomear(razao['dividem'], nomes)}: "
        destaque = "dividem a posição"
        depois = (
            ", e nenhum critério do Edital os separou"
            if textos
            else ", porque o Edital não publica critério de desempate"
        )
    elif tem_nota:
        antes = "Pela nota"
    else:
        antes = "Única pessoa sem empate"
    if razao["muda_de_grupo"]:
        nome = (grupos.get(str(item.get("grupo_id"))) or {}).get("name") or "Sem grupo"
        antes = f"Do grupo {nome}, que vem depois na prioridade do Edital. {antes}"
    return {"antes": antes, "destaque": destaque, "depois": depois}


_EFEITO = {
    dominio.SEPAROU: "Separou",
    dominio.NAO_SEPAROU: "Não separou ninguém",
    dominio.NAO_FOI_PRECISO: "Não foi preciso",
}


def _comparacao(lida, textos, nomes):
    if lida is None:
        return None
    return {
        "criterios": [_curto(textos, criterio) for criterio in lida["criterios"]],
        "linhas": [
            {
                "posicao": linha["pessoa"]["posicao"],
                "nome": nomes.get(str(linha["pessoa"]["inscricao_id"]), ""),
                "esta": linha["esta"],
                "valores": [
                    escrever_valor(v["valor"]) if v["aplicado"] else None for v in linha["valores"]
                ],
            }
            for linha in lida["linhas"]
        ],
        "efeitos": [_EFEITO[efeito] for efeito in lida["efeitos"]],
        "outras": lida["outras"],
        "total": lida["total"],
    }


def _conta(lida):
    """A conta, só quando há o que mostrar além da nota que já está na linha."""
    if lida is None:
        return None
    parcelas = lida["parcelas"]
    if lida["simples"] and not any(p.get("ficha") or p.get("de_recurso") for p in parcelas):
        return None
    return {**lida, "com_peso": not lida["simples"]}


def porques(explicada, posicoes, textos, nomes, conteudo):
    """`{inscrição: {frase, conta, comparacao, empate}}`, ou `None` sem explicação confirmada."""
    if explicada is None:
        return None
    grupos = grupos_de_prioridade.por_id(conteudo)
    saida = {}
    for item in posicoes:
        chave = str(item["inscricao_id"])
        lido = explicada["por_inscricao"][chave]
        comparacao, conta = _comparacao(lido["comparacao"], textos, nomes), _conta(lido["conta"])
        saida[chave] = {
            "frase": _frase(item, lido["razao"], textos, nomes, grupos),
            "conta": conta,
            "comparacao": comparacao,
            "empate": lido["razao"]["mesma_nota"] > 0,
            "tem_detalhe": bool(conta or comparacao),
        }
    return saida


# --- A faixa -------------------------------------------------------------------------------------


def _plural(quantos, formas):
    return contagem(quantos, formas)


def _alvo_por_extenso(regra, alvo):
    suplentes = regra["surplusCount"]
    com = f", mais {_plural(suplentes, 'suplente,suplentes')}" if suplentes else ", sem suplentes"
    if regra["targetKind"] == faixa.ALVO_FIXO:
        return f"{_plural(alvo, 'pessoa,pessoas')}, número fixo do Edital{com}"
    return f"{_plural(alvo, 'vaga,vagas')} desta lista no quadro{com}"


def _destino(regra, etapas):
    """O que se pode fazer com quem está na faixa: ir à Etapa seguinte, ou ser chamado."""
    governada = faixa.etapa_governada(regra)
    nome = (etapas.get(str(governada)) or {}).get("name") if governada else None
    return f"seguir para a Etapa {nome}" if nome else "poder ser chamado"


def faixa_da_ordem(*, conteudo, marco, perfil_id, lista_id, posicoes, sem_posicao, geracao=()):
    """Até onde vai a faixa desta ordem, ou `None` quando o marco não corta (FR-13011).

    `geracao` são as faixas **emitidas sobre a ordem mostrada**. Havendo, vale o ato; sem elas, a
    previsão, pela regra publicada e pela mesma função da simulação da composição. A previsão não
    grava nem antecipa o ato: o corte continua recusando o que recusava.
    """
    regra = faixa.normalizar(marco.get("cutRule"))
    if not regra:
        return None
    etapas = por_identificador(conteudo.get("stages"))
    comum = {
        "destino": _destino(regra, etapas),
        "palavras": AVANCAR if faixa.etapa_governada(regra) else CONVOCAR,
        "na_faixa": frozenset(),
        "ultima": None,
    }
    if geracao:
        ultima = max((f.ultima_posicao or 0 for f in geracao), default=0)
        return {
            **comum,
            "especie": DEFINIDA if ultima else NINGUEM,
            "ultima": ultima or None,
            "emitida_em": geracao[0].emitido_em,
            "faixas": len(geracao),
            "descricao": "",
        }
    alvo = regra["targetCount"]
    if regra["targetKind"] == faixa.ALVO_DO_QUADRO:
        linha = linha_do_quadro(conteudo, perfil_id=perfil_id, lista_id=lista_id)
        if linha is None:
            return {**comum, "especie": SEM_LINHA}
        alvo = linha.get("immediateVacancies") or 0
    descricao = _alvo_por_extenso(regra, int(alvo or 0))
    corte = previa.corte_da_ordem(
        regra, posicoes, sem_posicao, alvo=int(alvo or 0), suplentes=regra["surplusCount"]
    )
    if previa.impedido(corte):
        return {
            **comum,
            "especie": RECUSADA,
            "descricao": descricao,
            "empate": {"posicao": corte.get("posicao"), "quantas": corte.get("quantas")},
        }
    na_faixa = frozenset(str(item) for item in corte["progrediram"])
    return {
        **comum,
        "especie": PREVISTA if na_faixa else NINGUEM,
        "descricao": descricao,
        "ultima": corte.get("ultima"),
        "na_faixa": na_faixa,
        "excedentes": len(corte.get("excedentes") or []),
    }


def marca_da_faixa(lida):
    """A linha que a tabela desenha depois da última posição da faixa, ou `""`."""
    if lida is None or lida["ultima"] is None:
        return ""
    palavras = lida["palavras"]
    if lida["especie"] == DEFINIDA:
        quando = timezone.localtime(lida["emitida_em"]).strftime("%d/%m/%Y")
        em = f", em {lida['faixas']} chamadas" if lida["faixas"] > 1 else ""
        return f"{palavras['definida']}, como definido em {quando}{em}. {palavras['nao_e_vaga']}"
    return f"{palavras['prevista']}, por {lida['descricao']}. {palavras['nao_e_vaga']}"


def acomodar(linhas, porques, lida, *, primeira=1, ate_a_faixa=None):
    """Põe em cada linha o seu porquê e marca a última da faixa, para o template só desenhar.

    `linhas` são os dicionários da proposta ou as `PosicaoNaOrdem` do ato. `primeira` é o lugar da
    primeira linha na lista inteira, e `ate_a_faixa`, quantas pessoas a faixa alcança: no ato, que é
    paginado, a última da página pode não ser a última da faixa.
    """
    ultima = lida["ultima"] if lida else None
    if ate_a_faixa is None and ultima is not None:
        ate_a_faixa = sum(1 for linha in linhas if (_campo(linha, "posicao") or 0) <= ultima)
    for indice, linha in enumerate(linhas, primeira):
        dados = {
            "porque": (porques or {}).get(str(_campo(linha, "inscricao_id"))),
            "fecha_a_faixa": ultima is not None and indice == ate_a_faixa,
        }
        if isinstance(linha, dict):
            linha.update(dados)
        else:
            vars(linha).update(dados)
    return linhas


def explicar(proposta, lida, explicada, textos):
    """Põe em cada posição da proposta o porquê e a marca da faixa; devolve os porquês (270).

    Uma função para a tela de uma lista e para a conferência de todas: a mesma pessoa lê o mesmo
    motivo nas duas.
    """
    motivos = porques(
        explicada,
        proposta["posicoes"],
        textos,
        {str(item["inscricao_id"]): item["nome"] for item in proposta["posicoes"]},
        proposta["versao"].content,
    )
    acomodar(proposta["posicoes"], motivos, lida)
    return motivos


def _campo(linha, nome):
    return linha[nome] if isinstance(linha, dict) else getattr(linha, nome)


# --- As regras -----------------------------------------------------------------------------------


def _frase_da_faixa(lida):
    especie = lida["especie"]
    if especie == DEFINIDA:
        return f"até o {lida['ultima']}º lugar, como foi definido."
    if especie == PREVISTA:
        extra = (
            f" {_plural(lida['excedentes'], 'pessoa entra,pessoas entram')} a mais pelo empate na "
            "última posição, como o Edital manda."
            if lida["excedentes"]
            else ""
        )
        return (
            f"até o {lida['ultima']}º lugar, por {lida['descricao']}.{extra} É previsão: "
            f"{lida['palavras']['ato']} em outro ato, depois deste."
        )
    if especie == RECUSADA:
        return (
            "não dá para prever: um empate cai no último lugar, e o Edital manda esperar o "
            "desempate."
        )
    if especie == SEM_LINHA:
        return "não dá para prever: o quadro de vagas não tem linha para esta lista."
    return f"ninguém por enquanto: {lida['descricao']}." if lida["descricao"] else "ninguém."


def regras(
    *, conteudo, perfil, marco, lista_id, consideradas, textos, lida, tem_reservas, de_fora=0
):
    """Como a ordem se forma, em pares `(rótulo, texto)`, com as frases do documento (FR-13010).

    `de_fora` são as inscrições da lista que não chegaram a esta classificação. Sem dizê-las, o
    número de quem entrou se lia como o de quem se inscreveu.
    """
    quantas = _plural(consideradas, "inscrição,inscrições")
    if lista_id is not None:
        nome = nomes_do_marco(conteudo, perfil_id=perfil["id"], marco_id=marco["id"])[
            "modalidades"
        ].get(str(lista_id), "")
        quem = f"{quantas} de quem concorre por {nome}. Cada uma está também na ampla concorrência."
    elif tem_reservas:
        quem = f"{quantas}, inclusive as de quem concorre pela reserva."
    else:
        quem = f"{quantas}."
    if de_fora:
        quem += (
            f" {_plural(de_fora, 'inscrição não chegou,inscrições não chegaram')} até aqui, e os "
            "motivos estão nesta página."
        )
    pares = [("Quem entra", quem)] + regras_da_nota(conteudo, marco, textos)
    if lida is not None:
        palavras = lida["palavras"]
        pares.append((palavras["regra"], _frase_da_faixa(lida)))
        duas = (
            " Quem concorre pela reserva está também na ampla, "
            f"{palavras['pelas_duas']} e ocupa no máximo uma vaga."
            if tem_reservas
            else ""
        )
        pares.append(
            (
                "O que isso quer dizer",
                f"é {lida['destino']}, e não ter vaga. Quem ocupa cada vaga e quem é convocado se "
                f"definem depois, cada um no seu ato.{duas}",
            )
        )
    return [(rotulo, texto) for rotulo, texto in pares if texto]


def regras_da_nota(conteudo, marco, textos):
    """As regras que valem para toda lista da classificação: grupos, nota e desempate (270)."""
    etapas = por_identificador(conteudo.get("stages"))
    nota = frases_da_combinacao(marco, etapas)
    if any(
        (etapas.get(str(item)) or {}).get("forma") != "DECISORIA" for item in marco["stages"] or []
    ):
        nota.append(frase_do_arredondamento(marco))
    pares = []
    if grupos_de_prioridade.prioriza(marco):
        nomes = [str(g.get("name") or "") for g in grupos_de_prioridade.do_edital(conteudo)]
        pares.append(
            ("Antes da nota", f"os grupos de prioridade, nesta ordem: {', '.join(nomes)}.")
        )
    pares.append(("Nota", " ".join(frase for frase in nota if frase)))
    pares.append(
        (
            "Mesma nota",
            "; ".join(f"{ordem}º {texto}" for ordem, texto in enumerate(textos.values(), 1)) + "."
            if textos
            else "o Edital não publica critério de desempate, e a posição é dividida.",
        )
    )
    return [(rotulo, texto) for rotulo, texto in pares if texto]


def no_desempate(explicada, textos, nomes, inscricao_id, *, quem=""):
    """Por que esta pessoa ficou atrás de quem tem a mesma nota; `""` se não foi pelo critério."""
    razao = explicada["por_inscricao"][str(inscricao_id)]["razao"]
    if razao["especie"] != dominio.PELO_CRITERIO:
        return ""
    dentro, criterio = razao["frente"], razao["criterio"]
    fora = next(
        item for item in explicada["linhas"] if str(item["inscricao_id"]) == str(inscricao_id)
    )
    return (
        f"{quem or nomes[str(dentro['inscricao_id'])] + f' ({dentro["posicao"]}º)'} e "
        f"{nomes[str(inscricao_id)]} ({fora['posicao']}º) têm a mesma nota. Fica dentro quem tem "
        f"{_curto(textos, criterio)}{_os_dois(criterio, dentro, fora)}."
    )


# --- Antes de classificar, olhe ------------------------------------------------------------------


def _sem_resultado(proposta, linhas):
    """`[(Etapa, nome da Etapa, [pessoas])]` de quem, em `linhas`, espera resultado.

    A Etapa que não alcança a pessoa não está pendente para ela (163).
    """
    etapas = proposta.get("etapas") or {}
    saida = []
    for identidade, alcancadas in conferencia_da_ordem.alcance_das_etapas(proposta).items():
        faltam = [
            item
            for item in linhas
            if conferencia_da_ordem.espera_resultado(item, identidade, alcancadas)
        ]
        if faltam:
            nome = (etapas.get(identidade) or {}).get("name") or ""
            saida.append((identidade, nome, faltam))
    return saida


def _link_da_distribuicao(edital, etapa_id, pode_distribuir):
    if not pode_distribuir or edital is None:
        return ""
    return reverse("interface:distribuicao", args=[edital.id, etapa_id])


def alertas(proposta, lida, explicada, textos, *, edital=None, pode_distribuir=False):
    """O que olhar antes de classificar: `[{forte, texto, url, rotulo}]` (FR-13020 a FR-13022).

    Vazio quando não há nada: um bloco permanente viraria decoração, e o dia em que ele tivesse o
    que dizer passaria despercebido.
    """
    if not proposta["posicoes"] and not proposta["sem_posicao"]:
        return []
    nomes = {
        str(item["inscricao_id"]): item["nome"]
        for item in proposta["posicoes"] + proposta["sem_posicao"]
    }
    saida = []
    sem_posicao = [item for item in proposta["sem_posicao"] if not item["consequencia"]]
    for identidade, etapa, faltam in _sem_resultado(proposta, sem_posicao):
        saida.append(
            {
                "forte": (
                    f"{_nomear(faltam, nomes)} ainda não "
                    f"{'tem' if len(faltam) == 1 else 'têm'} resultado"
                ),
                "texto": (
                    f" na Etapa {etapa}, e {'fica' if len(faltam) == 1 else 'ficam'} sem posição. "
                    "Quando o resultado sair, esta lista precisa ser classificada de novo, com "
                    "motivo."
                ),
                "url": _link_da_distribuicao(edital, identidade, pode_distribuir),
                "rotulo": "Abrir a distribuição da Etapa",
            }
        )
    # **Quem falta analisar e mesmo assim tem posição.** A Etapa de decisão não soma na nota, e o
    # cálculo dá posição a quem ainda não tem resultado nela: sem este aviso, a falta de alerta se
    # leria como "nada pendente".
    for identidade, etapa, faltam in _sem_resultado(proposta, proposta["posicoes"]):
        um = len(faltam) == 1
        saida.append(
            {
                "forte": f"{_nomear(faltam, nomes)} {'está' if um else 'estão'} na ordem sem "
                f"resultado na Etapa {etapa}.",
                "texto": (
                    f" Essa Etapa não dá nota, e por isso {'a pessoa tem' if um else 'elas têm'} "
                    "posição mesmo assim. Se o resultado eliminar alguém, esta lista precisa ser "
                    "classificada de novo, com motivo."
                ),
                "url": _link_da_distribuicao(edital, identidade, pode_distribuir),
                "rotulo": "Abrir a distribuição da Etapa",
            }
        )
    if lida is None:
        return saida
    palavras = lida["palavras"]
    if lida["especie"] == RECUSADA:
        empate = lida["empate"]
        saida.append(
            {
                "forte": f"Um empate cai no {palavras['limite']}.",
                "texto": (
                    f" {_plural(empate['quantas'], 'pessoa divide,pessoas dividem')} o "
                    f"{empate['posicao']}º lugar, e o Edital manda esperar o desempate. A lista "
                    f"pode ser classificada agora, e {palavras['ato']} depois dele."
                ),
            }
        )
    elif lida["especie"] == PREVISTA and lida["excedentes"]:
        saida.append(
            {
                "forte": "Um empate no último lugar traria mais gente do que o previsto.",
                "texto": (
                    f" O Edital manda incluir todos os empatados nele, e "
                    f"{_plural(lida['excedentes'], 'pessoa entraria,pessoas entrariam')} a mais."
                ),
            }
        )
    elif lida["especie"] == PREVISTA and explicada is not None:
        fora = next(
            (item for item in proposta["posicoes"] if item["posicao"] > lida["ultima"]), None
        )
        separou = no_desempate(explicada, textos, nomes, fora["inscricao_id"]) if fora else ""
        if separou:
            saida.append(
                {
                    "forte": f"O {palavras['limite']} se decide no desempate.",
                    "texto": f" {separou}",
                }
            )
    return saida


__all__ = [
    "DEFINIDA",
    "NINGUEM",
    "PREVISTA",
    "RECUSADA",
    "SEM_LINHA",
    "acomodar",
    "alertas",
    "explicar",
    "escrever_valor",
    "faixa_da_ordem",
    "marca_da_faixa",
    "no_desempate",
    "porques",
    "regras",
    "regras_da_nota",
    "textos_dos_criterios",
]
