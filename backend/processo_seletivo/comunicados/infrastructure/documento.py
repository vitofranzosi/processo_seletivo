"""O comunicado como documento: o conteúdo canônico e o PDF/A (192, FR-9424 a FR-9429, T-007).

Entra pela costura da família de atos — `Composicao` medida pela fonte que o arquivo embute e
`render_documento` em PDF/A (178) —, com o timbre, a autoridade e a integridade da publicação de
convocados, que já resolveram as mesmas perguntas: a unidade congelada no dia, o instante no fuso da
instituição e o signatário **identificado, e não assinado** (FR-9426).

**Os parágrafos e os itens reusam o laço do Edital** (T-007): um `escrever` por parágrafo e
`_item` por item, sem tocar o compositor. Os links vêm de `com_links=True`, opt-in (D-004).

**Nada aqui consulta banco, e o documento é determinístico**: o conteúdo canônico é composto uma
vez, gravado no ato, e o documento sai dele. O mesmo conteúdo produz sempre o mesmo arquivo.
"""

from datetime import date, datetime

from processo_seletivo.comunicados.domain import nomes
from processo_seletivo.comunicados.domain import texto as dominio_do_texto
from processo_seletivo.convocacao.infrastructure.documento import (
    ENTRE_SECOES,
    _autoridade,
    _integridade,
    _par,
    _timbre,
)
from processo_seletivo.publicacoes.infrastructure.pdf import (
    ANTES_DE_LINHA,
    ANTES_DE_PARAGRAFO,
    CORPO_NOTA,
    CORPO_SECAO,
    CORPO_TEXTO,
    ENDERECO_DA_WEB,
    ENDERECO_DE_EMAIL,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    _grafado,
    _instante,
    _item,
    fecho,
    render_documento,
)

PREVIA = "PRÉVIA"
LINHA_DA_PREVIA = "Prévia — sem valor de publicação."


def edital_por_extenso(conteudo_da_versao, edital):
    """ "Edital nº 28/2026" — o Edital como o comunicado o nomeia, sempre ao lado do número."""
    conteudo_da_versao = conteudo_da_versao or {}
    numero = conteudo_da_versao.get("number") or edital.number
    ano = conteudo_da_versao.get("year") or edital.year
    return f"Edital nº {numero}/{ano}"


def data_br(instante_iso):
    momento = datetime.fromisoformat(str(instante_iso))
    from django.utils import timezone

    if timezone.is_aware(momento):
        momento = timezone.localtime(momento)
    return f"{momento:%d/%m/%Y}"


def texto_do_so_sem_efeito(alvo_numero, alvo_titulo, alvo_publicado_em, motivo):
    """O título e o texto do comunicado gerado pelo GPS, sem substituto (FR-9442).

    `alvo_publicado_em` é o instante do alvo; a data sai no fuso institucional.
    """
    data = data_br(alvo_publicado_em.isoformat())
    titulo = f"Fica sem efeito o Comunicado nº {alvo_numero}"
    corpo = (
        f"Fica sem efeito o Comunicado nº {alvo_numero}, «{alvo_titulo}», publicado em {data}. "
        f"Motivo: {motivo.strip()}"
    )
    return titulo, corpo


def frase_do_substituto(sem_efeito):
    """O que o documento do substituto diz antes do texto (FR-9443)."""
    return (
        f"Este comunicado torna sem efeito o Comunicado nº {sem_efeito['numero']}, de "
        f"{data_br(sem_efeito['publicadoEm'])}. Motivo: {sem_efeito['motivo']}"
    )


def conteudo_do_comunicado(
    *,
    edital,
    conteudo_da_versao,
    numero,
    titulo,
    texto,
    agora,
    assinante,
    unidade,
    sem_efeito=None,
):
    """O conteúdo canônico do ato, congelado no dia: dele saem a página e o documento (data-model).

    O texto entra já partido em blocos: a página não repete a análise, e o que se lê é o que o
    resumo identifica. `sem_efeito`, quando há: número, título, data e motivo do alvo, e se o ato é
    só de sem efeito.
    """
    conteudo_da_versao = conteudo_da_versao or {}
    return {
        "cabecalho": {
            "unidade": {
                "cabecalho": list(unidade.cabecalho),
                "local": unidade.local,
                "sigla": unidade.sigla,
                "nome": unidade.nome,
            },
            "edital": edital_por_extenso(conteudo_da_versao, edital),
            "processo": conteudo_da_versao.get("processoTitle", "") or "",
            "numero": numero,
            "titulo": nomes.titulo(numero),
            "publicadoEm": agora.isoformat(),
            "signatario": {
                "nome": assinante.nome,
                "cargo": assinante.cargo,
                "atoDeNomeacao": assinante.ato_de_nomeacao,
            },
        },
        "tituloDado": dominio_do_texto.normalizar(titulo),
        "blocos": dominio_do_texto.blocos_em_dicionario(texto),
        "semEfeito": sem_efeito,
        "caraterInformativo": nomes.CARATER_INFORMATIVO,
    }


def _identificacao(composicao, cabecalho, previa):
    with composicao.bloco(moldura=True):
        composicao.espaco(4.0)
        for rotulo, valor in (
            ("PROCESSO", cabecalho["processo"]),
            ("EDITAL", cabecalho["edital"]),
            ("PUBLICADO EM", LINHA_DA_PREVIA if previa else _instante(cabecalho["publicadoEm"])),
        ):
            if valor:
                _par(composicao, rotulo, valor)
        composicao.espaco(4.0)


def _composicao(conteudo, *, previa=False):
    cabecalho = conteudo["cabecalho"]
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, cabecalho)
    _identificacao(composicao, cabecalho, previa)
    composicao.escrever(
        conteudo["tituloDado"], tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    sem_efeito = conteudo.get("semEfeito")
    if sem_efeito and not sem_efeito.get("so"):
        composicao.escrever(
            frase_do_substituto(sem_efeito),
            tamanho=CORPO_TEXTO,
            fonte=NEGRITO,
            antes=ANTES_DE_PARAGRAFO,
            justificar=True,
        )
    for bloco in conteudo["blocos"]:
        if "item" in bloco:
            _item(composicao, "•", bloco["item"], recuo=12.0)
        else:
            composicao.escrever(
                bloco["paragrafo"], tamanho=CORPO_TEXTO, antes=ANTES_DE_PARAGRAFO, justificar=True
            )
    composicao.escrever(
        conteudo["caraterInformativo"],
        tamanho=CORPO_TEXTO,
        antes=ENTRE_SECOES,
        justificar=True,
    )
    local = cabecalho["unidade"].get("local") or ""
    if local:
        momento = datetime.fromisoformat(cabecalho["publicadoEm"])
        from django.utils import timezone

        if timezone.is_aware(momento):
            momento = timezone.localtime(momento)
        composicao.escrever(
            fecho(local, date(momento.year, momento.month, momento.day)),
            tamanho=CORPO_TEXTO,
            antes=ENTRE_SECOES,
        )
    composicao.escrever(
        "Autoridade responsável", tamanho=CORPO_NOTA, antes=ENTRE_SECOES, junto=True
    )
    _autoridade(composicao, cabecalho)
    if previa:
        composicao.espaco(ENTRE_SECOES)
        composicao.regua()
        composicao.escrever(LINHA_DA_PREVIA, tamanho=CORPO_NOTA, antes=ANTES_DE_LINHA + 3)
    else:
        _integridade(composicao, conteudo)
    return composicao


def render_comunicado_pdf(conteudo: dict, *, previa: bool = False) -> bytes:
    """O documento do comunicado, dos bytes que a página também lê (FR-9424).

    `estrito=True`, como o Edital: o caractere sem grafia é recusado antes, na publicação, e aqui é
    a segunda guarda — nunca vira `?` (FR-9454). Na prévia, a marca PRÉVIA e a linha que diz que ela
    não vale como publicação.
    """
    if previa:
        # Na prévia, o caractere sem grafia sai como `[U+2265]`, como na prévia do Edital: quem
        # revisa vê o que precisa reescrever, em vez de um erro. A publicação continua recusando-o
        # antes de compor, e o documento publicado, estrito, é a segunda guarda (FR-9454).
        conteudo = _grafado(conteudo, previa=True)
    cabecalho = conteudo["cabecalho"]
    return render_documento(
        _composicao(conteudo, previa=previa),
        identificacao=f"{cabecalho['titulo']} — {cabecalho['edital']}",
        marca=PREVIA if previa else "",
        estrito=True,
        com_links=True,
    )


def enderecos_sem_link(conteudo: dict):
    """Os endereços que ficam sem link no PDF: os que não cabem inteiros numa linha (FR-9422).

    Pagina a mesma composição e procura cada endereço escrito, inteiro, em alguma linha — a mesma
    regra que decide o link (`_anotacoes`). Na página pública eles continuam clicáveis.
    """
    composicao = _composicao(conteudo)
    linhas = [linha[0] for pagina in composicao.paginar() for linha in pagina[0]]
    inteiros = set()
    for linha in linhas:
        for padrao in (ENDERECO_DE_EMAIL, ENDERECO_DA_WEB):
            inteiros.update(casado.group(0) for casado in padrao.finditer(linha))
    escritos = []
    for bloco in conteudo["blocos"]:
        escritos.extend(dominio_do_texto.enderecos(next(iter(bloco.values()))))
    return [endereco for endereco in dict.fromkeys(escritos) if endereco not in inteiros]


__all__ = [
    "conteudo_do_comunicado",
    "enderecos_sem_link",
    "render_comunicado_pdf",
    "texto_do_so_sem_efeito",
]
