"""O que um Modelo de Edital diz sobre si, derivado do conteúdo da versão-base (188).

Funções puras, sobre o conteúdo **elevado** (`elevar`), como o resumo da origem do `023`. Nenhuma
delas lê o que o curador escreveu: as características e os itens a revisar saem do que a versão
publicou, por regra fechada (D-006, D-007). Uma etiqueta escrita poderia afirmar um sorteio que a
versão não faz; uma derivada não tem como.
"""

import unicodedata
from dataclasses import dataclass

from processo_seletivo.avaliacoes.domain.previsao import forma_publicada
from processo_seletivo.editais.domain import secoes as secoes_do_catalogo

# As etapas da composição onde cada categoria se corrige (research T-008). As chaves são as de
# `ETAPAS_COMPOSICAO`, da interface; aqui ficam como texto para o domínio não importar a interface.
CATEGORIAS_A_REVISAR = (
    # (chave, rótulo, etapa da composição)
    ("vagas", "Vagas", "perfis"),
    ("datas", "Datas do cronograma", "cronograma"),
    ("textos", "Textos das seções", "conteudo"),
    # Nenhum conteúdo novo gera item de contatos desde a `193` (FR-9501): o único era o e-mail da
    # regra de CPF coincidente. A categoria fica para as trilhas já gravadas continuarem agrupadas.
    ("contatos", "Contatos institucionais", "inscricao"),
    ("anexos", "Anexos", "anexos"),
    ("fundamentos", "Fundamentos e percentuais das cotas", "perfis"),
    # Só o modelo de referência do GPS gera esta (201, FR-10428): os trechos próprios do Cefor que
    # ficaram no texto, onde estiverem. A etapa abaixo é só o padrão — cada trecho leva a do
    # elemento em que está, porque o nome de um curso se corrige nos Perfis e o texto de uma seção
    # no Conteúdo (research T-008). Um modelo da instituição nunca a tem (FR-10437).
    ("trechos", "Trechos do edital de referência", "conteudo"),
)


@dataclass(frozen=True)
class Caracteristica:
    chave: str
    rotulo: str


def _marcos(conteudo):
    for perfil in conteudo.get("profiles") or []:
        yield from perfil.get("classificationMilestones") or []


def _forma_da_ordem(marco):
    """A forma da ordem do marco, com a leitura do acervo anterior à `030`.

    A chave some quando a forma não foi declarada (`publish_edital`, `orderProduction`), e o
    comportamento daquele acervo é o de sempre: sorteia se o método está declarado (SC-142).
    """
    declarada = marco.get("orderProduction")
    if declarada:
        return declarada
    return "POR_SORTEIO" if marco.get("drawMethod") else ""


def caracteristicas(conteudo):
    """As características da configuração, na ordem em que a biblioteca as mostra (FR-9015)."""
    perfis = conteudo.get("profiles") or []
    etapas = conteudo.get("stages") or []
    formas = {_forma_da_ordem(marco) for marco in _marcos(conteudo)}
    achadas = []
    if "POR_SORTEIO" in formas:
        achadas.append(Caracteristica("sorteio", "Sorteio"))
    if "POR_PONTUACAO" in formas:
        achadas.append(Caracteristica("pontuacao", "Classificação por pontuação"))
    # Ação afirmativa é **lista reservada** — linha do quadro que aponta Modalidade —, e não a
    # simples existência de Modalidade: a ampla concorrência declarada como Modalidade também é uma.
    if any(
        linha.get("modalityId") for perfil in perfis for linha in perfil.get("vacancyTable") or []
    ):
        achadas.append(Caracteristica("cotas", "Ações afirmativas"))
    if any(etapa.get("criteria") for etapa in etapas):
        achadas.append(Caracteristica("barema", "Barema"))
    if etapas:
        quantas = len(etapas)
        achadas.append(Caracteristica("etapas", "1 Etapa" if quantas == 1 else f"{quantas} Etapas"))
    if any((perfil.get("reserveType") or "NONE") != "NONE" for perfil in perfis):
        achadas.append(Caracteristica("reserva", "Cadastro de reserva"))
    if any((marco.get("appealWindow") or {}).get("admits") for marco in _marcos(conteudo)):
        achadas.append(Caracteristica("recurso", "Recurso previsto"))
    if any(
        documento.get("moment") == "AT_CALL"
        for documento in conteudo.get("documentRequirements") or []
    ):
        achadas.append(Caracteristica("convocacao", "Documentos na convocação"))
    if (conteudo.get("matriculationRequest") or {}).get("moment"):
        achadas.append(Caracteristica("requerimento", "Requerimento de Matrícula"))
    return achadas


def resumo_do_conteudo(conteudo):
    """O que a cópia entrega, contado como o resumo da origem do `023` conta (research T-012)."""
    return {
        "perfis": len(conteudo.get("profiles") or []),
        "eventos": len(conteudo.get("schedule") or []),
        "etapas": len(conteudo.get("stages") or []),
        "documentos": len(conteudo.get("documentRequirements") or []),
        "anexos": len(conteudo.get("attachments") or []),
        "secoes": len(_secoes_redigidas(conteudo)),
    }


def _secoes_redigidas(conteudo):
    # As mesmas que a cópia leva (`payload_do_conteudo`): textuais, com texto que alguém escreveu.
    return [
        secao
        for secao in conteudo.get("sections") or []
        if secoes_do_catalogo.e_textual(secao.get("key") or "")
        and secoes_do_catalogo.texto_redigido(secao.get("content"))
    ]


def _titulo_da_secao(chave):
    secao = secoes_do_catalogo.POR_CHAVE.get(chave)
    return secao.title if secao is not None else chave


def itens_a_revisar(conteudo):
    """O que é da oferta de origem e precisa ser conferido no derivado (FR-9032).

    Só rótulos — o nome do Perfil, a descrição do Evento, o título da seção —, e nenhum valor: os
    valores estão no rascunho, que é a fonte (Princípio II). A lista vai para o evento de aplicação
    e é lida de lá, para que mudar o modelo depois não a mude (FR-9035).
    """
    itens = []
    for perfil in conteudo.get("profiles") or []:
        nome = perfil.get("name") or perfil.get("code") or "Perfil"
        tem_vaga = (perfil.get("immediateVacancies") or 0) > 0 or any(
            (linha.get("immediateVacancies") or 0) > 0 for linha in perfil.get("vacancyTable") or []
        )
        if tem_vaga:
            itens.append({"categoria": "vagas", "rotulo": nome})
        for modalidade in perfil.get("competitionModalities") or []:
            if modalidade.get("normativeRule"):
                itens.append(
                    {
                        "categoria": "fundamentos",
                        "rotulo": f"{modalidade.get('name') or modalidade.get('code')} — {nome}",
                    }
                )
    for evento in conteudo.get("schedule") or []:
        itens.append({"categoria": "datas", "rotulo": evento.get("description") or "Evento"})
    for secao in _secoes_redigidas(conteudo):
        itens.append({"categoria": "textos", "rotulo": _titulo_da_secao(secao.get("key"))})
    for anexo in conteudo.get("attachments") or []:
        itens.append({"categoria": "anexos", "rotulo": anexo.get("label") or "Anexo"})
    return itens


# Quantos itens de cada categoria aparecem por extenso; o resto vira "e mais N". Um Edital com vinte
# Perfis ou trinta Eventos transformava a categoria num parágrafo que ninguém lê, e a revisão se faz
# na etapa, com a lista inteira à vista — aqui basta saber o que é e quanto (revisão de UX do #605).
ITENS_VISIVEIS = 3


def itens_por_categoria(itens):
    """Os itens agrupados na ordem das categorias, com o rótulo e a etapa de cada uma.

    **O item que leva a própria etapa forma grupo próprio** (201, UX-2106): os trechos do edital
    de referência se corrigem onde estão, e o banner os agrupa por etapa dentro da categoria. Os
    itens da `188` não levam etapa, e agrupam como sempre.
    """
    from processo_seletivo.editais.domain.referencia import NOME_DA_ETAPA

    grupos = []
    for chave, rotulo, etapa in CATEGORIAS_A_REVISAR:
        da_chave = [item for item in itens if item.get("categoria") == chave]
        proprio = any(item.get("etapa") for item in da_chave)
        por_etapa = {}
        for item in da_chave:
            por_etapa.setdefault(item.get("etapa") or etapa, []).append(item["rotulo"])
        for etapa_do_grupo, da_categoria in por_etapa.items():
            grupos.append(
                {
                    "chave": chave,
                    "rotulo": (
                        f"{rotulo}, na etapa {NOME_DA_ETAPA.get(etapa_do_grupo, etapa_do_grupo)}"
                        if proprio
                        else rotulo
                    ),
                    "etapa": etapa_do_grupo,
                    "itens": da_categoria,
                    "visiveis": da_categoria[:ITENS_VISIVEIS],
                    "restantes": max(0, len(da_categoria) - ITENS_VISIVEIS),
                }
            )
    return grupos


ESPECIES_EM_PALAVRAS = {
    "instituicao": "vale para a instituição",
    "substituir": "exemplo a substituir",
}


def itens_a_revisar_da_referencia(conteudo, trechos, anexos_esperados):
    """Os itens a revisar de um modelo do GPS: os da `188` e mais dois (FR-10428, FR-10456).

    Os **anexos esperados** entram na categoria "anexos", como anexos a acrescentar: o modelo não
    traz arquivo (D-004), e o formulário que o texto cita a Unidade acrescenta com o rótulo que o
    texto usa. Os **trechos** entram na categoria nova, cada um com o lugar, a espécie e a etapa do
    elemento onde está — e **sem o motivo**, que é anotação de quem preparou o modelo e mora fora
    do conteúdo e do evento (FR-10451).
    """
    from processo_seletivo.editais.domain import referencia

    itens = itens_a_revisar(conteudo)
    for anexo in anexos_esperados or []:
        itens.append(
            {
                "categoria": "anexos",
                "rotulo": f"{anexo.get('rotulo')} — {anexo.get('conteudo')} (a acrescentar)",
            }
        )
    for trecho in trechos or []:
        lugar = referencia.lugar_do_elemento(conteudo, trecho.get("elemento"))
        especie = ESPECIES_EM_PALAVRAS.get(trecho.get("especie"), "")
        itens.append(
            {
                "categoria": "trechos",
                "rotulo": ", ".join(
                    parte for parte in (f"«{trecho.get('texto')}»", lugar, especie) if parte
                ),
                "etapa": referencia.etapa_do_elemento(trecho.get("elemento")),
            }
        )
    return itens


def sintese_das_etapas(conteudo):
    """As Etapas pela ordem e, ao fim, como a classificação se produz (UX-1123)."""
    etapas = sorted(conteudo.get("stages") or [], key=lambda etapa: etapa.get("order") or 0)
    linhas = []
    for etapa in etapas:
        criterios = len(etapa.get("criteria") or [])
        # Em palavras de quem compõe, e não no vocabulário do domínio (revisão de UX do #605):
        # "pontuada" e "decisória" são os nomes do código, e a pessoa pensa em nota e em apto.
        forma = "apto ou inapto" if forma_publicada(etapa) == "DECISORIA" else "com nota"
        linhas.append(
            {
                "nome": etapa.get("name") or "Etapa",
                "forma": forma,
                "criterios": criterios,
            }
        )
    formas = {_forma_da_ordem(marco) for marco in _marcos(conteudo)} - {""}
    if formas == {"POR_SORTEIO"}:
        classificacao = "por sorteio"
    elif formas == {"POR_PONTUACAO"}:
        classificacao = "por pontuação"
    elif formas:
        classificacao = "por sorteio ou por pontuação, conforme o Perfil"
    else:
        classificacao = ""
    return {"etapas": linhas, "classificacao": classificacao}


def declara_sorteio(conteudo):
    """A versão-base sorteia: a extração não vem, e a publicação a pedirá (FR-9036)."""
    return bool(conteudo.get("drawMethod")) or any(
        _forma_da_ordem(marco) == "POR_SORTEIO" for marco in _marcos(conteudo)
    )


def _sem_acento(texto):
    decomposto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in decomposto if not unicodedata.combining(c)).casefold()


def corresponde_a_busca(termo, *textos):
    """O termo aparece em algum dos textos, sem distinguir maiúsculas nem acentos (FR-9016)."""
    procurado = _sem_acento(termo).strip()
    if not procurado:
        return True
    return any(procurado in _sem_acento(texto) for texto in textos)


def titulo_sem_o_numero(numero, ano, titulo):
    """O título do Edital sem o "Edital N/AAAA" que ele às vezes repete no começo.

    A tela já diz "Edital 26/2026"; o título que começa por ele mesmo produzia "Edital 26/2026 —
    Edital 26/2026 — seleção por sorteio" (revisão de UX do #605). Só o prefixo exato sai, com o
    separador que vem depois dele; qualquer outro título fica como está.
    """
    titulo = titulo or ""
    prefixo = f"Edital {numero}/{ano}"
    if not titulo.startswith(prefixo):
        return titulo
    resto = titulo[len(prefixo) :].lstrip(" —–-:")
    return resto or titulo
