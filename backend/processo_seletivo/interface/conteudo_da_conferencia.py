"""O conteúdo que a conferência de classificar e a de publicar mostram antes do botão (270).

As duas pediam a confirmação de um ato que não se desfaz mostrando contagens. O que faltava já
estava calculado: `conducao_do_marco.alcance` compõe a proposta, ou a projeção pública, para
assiná-la. Aqui ela vira linha de tela.

**O que se mostra é o que foi assinado.** Nada recalcula a ordem nem compõe uma segunda projeção: a
tabela sai do mesmo objeto cuja assinatura vai no formulário, e o comando recusa a lista que mudou.

**Chamado só por quem abre a conferência** (FR-17410). A tela da classificação pergunta o alcance
dos gestos a cada abertura, e não mostra nada disto.
"""

from django.utils import timezone

from processo_seletivo.classificacao.application import explicacao as explicacao_da_ordem
from processo_seletivo.classificacao.application import lista_vazia
from processo_seletivo.classificacao.application.selectors import nomear_modalidades
from processo_seletivo.divulgacao.domain import vocabulario_dos_atos
from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista, partes_por_grupo
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.interface import porque_da_ordem
from processo_seletivo.interface.conferencia_da_ordem import rotulo_da_consequencia
from processo_seletivo.interface.templatetags.interface_extras import contagem, motivo_sem_jargao
from processo_seletivo.recursos.application.selectors import (
    DIVULGADO_ANTES,
    NAO_CABE,
    PRAZO_NOVO,
    causas_da_correcao,
    prazo_ao_publicar,
)

#: Até esta soma de pessoas, todas as listas vêm abertas; acima dela, só a primeira (UX-5900).
POUCAS = 20
#: Acima da primeira, a moldura pode cortar a tabela no celular, e a tela diz quantos são; acima da
#: segunda ela corta em qualquer largura, e a tela manda rolar.
CONTA, ROLA = 4, 9
#: O que a tela de uma lista já chama quem não tem consequência gravada (015).
SEM_PONTUACAO = "Sem pontuação"


def abrir(listas):
    """Marca as listas que nascem abertas e dá a cada uma o nome que os identificadores usam."""
    todas = sum(lista["tamanho"] for lista in listas) <= POUCAS
    for indice, lista in enumerate(listas):
        lista["aberta"] = todas or indice == 0
    return listas


# --- Classificar ---------------------------------------------------------------------------------


def da_classificacao(edital, itens):
    """`{listas, regras}` das listas que serão classificadas, na ordem do alcance."""
    listas = [
        pessoas_da_lista(
            edital,
            item["proposta"],
            item["leitura"],
            campo=item["campo"],
            rotulo=item["rotulo"],
            vazia=lista_vazia.da_proposta(item["proposta"]),
        )
        for item in itens
    ]
    regras = []
    if itens:
        proposta, leitura = itens[0]["proposta"], itens[0]["leitura"]
        # Uma vez para todas (UX-5904): a nota e o desempate são da classificação, e não da lista.
        regras = porque_da_ordem.regras_da_nota(
            proposta["versao"].content, proposta["marco"], leitura["textos"]
        )
    return {
        "listas": abrir(listas),
        "regras": regras,
        # A chave dos motivos só aparece quando alguma lista os tem.
        "explicada": any(lista["explicada"] and lista["posicoes"] for lista in listas),
    }


def pessoas_da_lista(edital, proposta, leitura, *, campo, rotulo, vazia):
    """O que a tela mostra de uma lista: as pessoas na ordem e quem fica de fora, por motivo.

    `leitura` é `{faixa, explicada, textos}`. Serve à conferência de todas as listas e à página de
    uma só (273), que pode trazer a faixa já definida no lugar da prevista.
    """
    conteudo, marco, perfil = proposta["versao"].content, proposta["marco"], proposta["perfil"]
    explicada, faixa = leitura["explicada"], leitura["faixa"]
    posicoes, sem_posicao = proposta["posicoes"], proposta["sem_posicao"]
    nomear_modalidades(proposta, conteudo, perfil_id=perfil["id"], marco_id=marco["id"])
    porque_da_ordem.explicar(proposta, faixa, explicada, leitura["textos"])
    nao_chegaram = explicacao_da_ordem.quem_nao_chegou(
        edital=edital,
        conteudo=conteudo,
        perfil_id=perfil["id"],
        marco=marco,
        lista_id=proposta["lista_id"],
        participantes={str(pessoa) for pessoa in proposta["universo"]["participants"]},
    )
    de_fora = sem_posicao_por_motivo(sem_posicao) + [
        {
            "motivo": motivo,
            "pessoas": [
                {"id": p["id"], "nome": p["nome"], "protocolo": p["protocolo"], "motivo": ""}
                for p in pessoas
            ],
        }
        for motivo, pessoas in nao_chegaram
    ]
    empatadas = sum(bool(linha["empate_residual"]) for linha in posicoes)
    ultima = faixa["ultima"] if faixa else None
    no_limite = sum(linha["posicao"] <= ultima for linha in posicoes) if ultima else 0
    verbo = faixa["palavras"]["numero"][faixa["especie"]] if no_limite else ""
    return {
        "campo": campo,
        "sufixo": f"{campo}-",
        "rotulo": rotulo,
        "posicoes": posicoes,
        "explicada": explicada is not None,
        "tem_grupos": grupos_de_prioridade.prioriza(marco),
        "colunas": 4 + (explicada is not None) + grupos_de_prioridade.prioriza(marco),
        "marca_da_faixa": porque_da_ordem.marca_da_faixa(faixa),
        # A linha do limite, a que um caminho leva direto na lista comprida (273, FR-17708).
        "limite": ultima,
        "de_fora": de_fora,
        "quantas_de_fora": sum(len(grupo["pessoas"]) for grupo in de_fora),
        # Com gente à espera, a página já diz o que falta: dizê-la vazia prometeria a classificação
        # que o comando recusa.
        "vazia": (
            lista_vazia.por_extenso(vazia)
            if vazia is not None and vazia.motivo != lista_vazia.ESPERAM
            else ""
        ),
        "empatadas": empatadas,
        "tamanho": len(posicoes) + len(sem_posicao),
        "conta": len(posicoes) > CONTA,
        "rola": len(posicoes) > ROLA,
        # O que a linha fechada diz. A falta de alguém e o empate sem solução são ditos mesmo sem
        # abrir; o zero, não.
        "numeros": [
            texto
            for quantas, texto in (
                (1, contagem(len(posicoes), "pessoa com posição,pessoas com posição")),
                (len(sem_posicao), f"{len(sem_posicao)} sem posição"),
                (empatadas, f"{empatadas} em posição dividida"),
                (no_limite, f"{no_limite} {_no_singular(verbo) if no_limite == 1 else verbo}"),
            )
            if quantas
        ],
    }


def _no_singular(verbo):
    """ "1 avançaria", e não "1 avançariam"."""
    return {
        "avançam": "avança",
        "avançariam": "avançaria",
        "podem ser convocadas": "pode ser convocada",
        "poderiam ser convocadas": "poderia ser convocada",
    }[verbo]


def sem_posicao_por_motivo(sem_posicao):
    """Os considerados sem posição, agrupados, na ordem em que aparecem.

    **Com consequência, o grupo é ela, e o motivo fica na linha da pessoa**: o motivo da eliminação
    traz a nota de cada um, e agrupar por ele dava um grupo por pessoa.
    """
    grupos = {}
    for pessoa in sem_posicao:
        # Sem o ponto final: a contagem vem logo depois.
        motivo = motivo_sem_jargao(pessoa.get("motivo")).rstrip(".")
        consequencia = pessoa.get("consequencia")
        grupo = rotulo_da_consequencia(consequencia) if consequencia else motivo or SEM_PONTUACAO
        grupos.setdefault(grupo, []).append(
            {
                "id": pessoa["inscricao_id"],
                "nome": pessoa["nome"],
                "protocolo": pessoa["protocolo"],
                "motivo": "; ".join(
                    parte
                    for parte in (motivo if consequencia else "", pessoa.get("sobre", ""))
                    if parte
                ),
            }
        )
    return [{"motivo": motivo, "pessoas": pessoas} for motivo, pessoas in grupos.items()]


def situacao_da_lista(estado, *, vazia, sem_resultado):
    """`{frase, complemento}`: em que pé a lista está, para a página dela (273, FR-17703)."""
    vigente = estado["vigente"]
    quando = (
        timezone.localtime(vigente.emitido_em).strftime("%d/%m/%Y, às %Hh%M") if vigente else ""
    )
    if not estado["recomputavel"]:
        return {
            "frase": "Esta classificação não está mais no Edital.",
            "complemento": f"O que foi registrado em {quando} continua valendo como registro.",
        }
    if vigente is None:
        if sem_resultado:
            return {"frase": "Esta lista ainda não pode ser classificada.", "complemento": ""}
        if vazia is not None:
            return {
                "frase": "Pronta para classificar, sem ninguém.",
                "complemento": f"{_maiuscula(lista_vazia.por_extenso(vazia))}.",
            }
        return {"frase": "Pronta para classificar.", "complemento": ""}
    if estado["obsoleto"]:
        return {
            "frase": "Precisa ser refeita.",
            "complemento": f"Foi classificada em {quando}, e depois disso:",
        }
    return {"frase": f"Classificada em {quando}.", "complemento": ""}


def _maiuscula(frase):
    return frase[:1].upper() + frase[1:]


# --- Publicar ------------------------------------------------------------------------------------


def da_publicacao(itens, *, vigente, agora=None):
    """`{listas, prazos, substituidas}` das listas que serão publicadas.

    `vigente` é o conteúdo do Edital agora: a norma do prazo é a que o ato citou, salvo o que a
    vigente concede.
    """
    agora = agora or timezone.now()
    listas = abrir([_lista_a_publicar(item, vigente, agora) for item in itens])
    por_frase = {}
    for lista in listas:
        if lista["prazo"]:
            por_frase.setdefault(lista["prazo"], []).append(lista["lista"])
    return {
        "listas": listas,
        # O prazo igual em todas se diz uma vez, sem nomear nenhuma.
        "prazos": [
            {"frase": frase, "listas": [] if len(rotulos) == len(listas) else rotulos}
            for frase, rotulos in por_frase.items()
        ],
        "substituidas": [lista for lista in listas if lista["sucede"]],
    }


def _lista_a_publicar(item, vigente, agora):
    return {
        "campo": item["campo"],
        "sufixo": f"{item['campo']}-",
        "rotulo": item["rotulo"],
        **previa_publica(item["ato"], item["projecao"], item["sucede"], vigente, agora),
    }


def previa_publica(ato, projecao, sucede, vigente, agora):
    """O que a página pública dirá deste ato, e o que fica fora dela (FR-17404 a FR-17406)."""
    cabecalho, posicoes = projecao["cabecalho"], projecao["posicoes"]
    sem_posicao = {}
    for situacao in projecao["situacoes"]:
        if situacao["posicao"] is None:
            consequencia = situacao["consequencia"]
            grupo = rotulo_da_consequencia(consequencia) if consequencia else SEM_PONTUACAO
            sem_posicao[grupo] = sem_posicao.get(grupo, 0) + 1
    return {
        "cabecalho": cabecalho,
        # O nome que vai para a página, e não o da gestão.
        "lista": nome_da_lista(cabecalho),
        "partes": partes_por_grupo(posicoes) if posicoes else [],
        "rotulo_da_pessoa": vocabulario_dos_atos.ROTULO_DA_PESSOA,
        "tamanho": len(posicoes),
        "conta": len(posicoes) > CONTA,
        "rola": len(posicoes) > ROLA,
        # Só a consequência, e nunca o motivo: ele traz a nota da pessoa ou o texto da comissão, e
        # quem só publica não os lê (FR-17405).
        "sem_posicao": list(sem_posicao.items()),
        "quantas_sem_posicao": sum(sem_posicao.values()),
        "sucede": sucede,
        "correcoes": _juntar(
            [causa["recurso"] for causa in causas_da_correcao(ato)] if sucede else []
        ),
        "prazo": _frase_do_prazo(
            prazo_ao_publicar(ato, sucede=sucede, vigente=vigente, agora=agora), agora
        ),
    }


def _juntar(nomes):
    """Como a página pública os escreve, com o artigo: "do recurso A", "dos recursos A e B"."""
    if not nomes:
        return ""
    if len(nomes) == 1:
        return f"do recurso {nomes[0]}"
    return f"dos recursos {', '.join(nomes[:-1])} e {nomes[-1]}"


def _frase_do_prazo(prazo, agora):
    if prazo is None:
        return ""
    especie, fecha = prazo
    if especie == NAO_CABE:
        return "Não cabe recurso contra este resultado, conforme o Edital, e a página dirá isso."
    quando = timezone.localtime(fecha).strftime("%d/%m/%Y, às %Hh%M")
    if especie == PRAZO_NOVO:
        return f"O prazo de recurso começa agora e termina em {quando}."
    assert especie == DIVULGADO_ANTES
    verbo = "termina" if fecha >= agora else "terminou"
    return (
        "Não abre prazo de recurso novo: é o mesmo resultado que já estava divulgado, e o prazo "
        f"dele {verbo} em {quando}."
    )


__all__ = [
    "CONTA",
    "POUCAS",
    "ROLA",
    "abrir",
    "da_classificacao",
    "da_publicacao",
    "pessoas_da_lista",
    "previa_publica",
    "sem_posicao_por_motivo",
    "situacao_da_lista",
]
