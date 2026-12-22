"""O resultado divulgado como documento oficial — o terceiro a entrar pela mesma costura.

`Composicao` acumula e `render_documento` pagina, e a costura já sustentava dois documentos: o
Edital e o comprovante de inscrição. O terceiro entra pelo mesmo lugar, com `_tabela` para a lista.
Nenhuma biblioteca nova, nenhum motor de layout (T-007).

**Nada aqui consulta banco.** A função recebe os bytes já compostos — o mesmo objeto que virou
`conteudo_publico` — e devolve bytes. É o que torna a correspondência entre a página e o documento
uma consequência da origem comum, e não uma coincidência a conferir (FR-064).

**Determinismo.** Não há data de criação embutida nem identificador aleatório: a mesma composição
produz sempre os mesmos bytes, e é isso que permite publicar o resumo do documento e esperar que
ele confira. O instante impresso é `publicado_em`, que é um fato passado — usar o relógio da
geração faria o mesmo resultado produzir arquivos diferentes a cada download.
"""

from processo_seletivo.divulgacao.domain import vocabulario_dos_atos as vocabulario
from processo_seletivo.divulgacao.domain.conteudo import nome_da_lista, partes_por_grupo
from processo_seletivo.publicacoes.infrastructure.pdf import (
    ALTURA_DO_BRASAO,
    ANTES_DE_LINHA,
    CENTRO,
    CORPO_ATO,
    CORPO_NOTA,
    CORPO_SECAO,
    CORPO_TEXTO,
    DIREITA,
    ESQUERDA,
    METRICA_DO_EDITAL,
    NEGRITO,
    Composicao,
    UnidadeDoAto,
    _tabela,
    linhas_do_orgao,
    render_documento,
)
from processo_seletivo.shared.canonical import canonical_sha256

ENTRE_SECOES = 12.0
RECUO_DO_VALOR = 118.0
# O valor sobe para a linha do rótulo, como no comprovante: um par não precisa da grade de uma
# tabela, e a grade traria fios que este documento não usa.
SUBIR_PARA_A_LINHA = -11.5


def render_resultado_pdf(conteudo: dict) -> bytes:
    """O documento do resultado divulgado, a partir dos bytes que a página também lê."""
    cabecalho = conteudo["cabecalho"]
    # Medida pela fonte que o arquivo embute (178, FR-8158): PDF/A não declara fonte sem arquivo.
    composicao = Composicao(metrica=METRICA_DO_EDITAL)
    _timbre(composicao, cabecalho)
    _identificacao(composicao, cabecalho)
    _lista(
        composicao, conteudo["posicoes"], rotulo_da_pessoa=vocabulario.rotulo_da_pessoa(cabecalho)
    )
    _sorteio(composicao, cabecalho)
    _autoridade(composicao, cabecalho)
    _integridade(composicao, conteudo)
    return render_documento(
        composicao,
        identificacao=f"{cabecalho['edital']} · {cabecalho['marco']}",
    )


def _timbre(composicao, cabecalho):
    # A unidade vem do conteúdo congelado, e não do registro de Unidades (060, FR-1112): o documento
    # deriva dos mesmos bytes que a página, e a unidade renomeada depois não alcança o ato.
    unidade = UnidadeDoAto(cabecalho=tuple(cabecalho["unidade"]["cabecalho"]), local="")
    composicao.espaco(ALTURA_DO_BRASAO - 10)
    for indice, linha in enumerate(linhas_do_orgao(unidade)):
        composicao.escrever(
            linha, tamanho=CORPO_TEXTO, alinhamento=CENTRO, antes=0.0 if indice else 4.0
        )
    # O título já vem resolvido do conteúdo: "Resultado preliminar — Professor de Matemática".
    # Montá-lo aqui faria o documento e a página nomearem o mesmo ato de dois jeitos.
    composicao.escrever(
        cabecalho["titulo"].upper(),
        tamanho=CORPO_ATO,
        fonte=NEGRITO,
        antes=16,
        alinhamento=CENTRO,
    )


def _identificacao(composicao, cabecalho):
    """Processo, Edital, marco, recorte, natureza e o ato de origem — o que o documento afirma ser.

    O ato de origem entra com o seu instante: é ele que liga a divulgação à decisão que ela
    divulga, e sem ele o documento afirmaria uma ordem sem dizer de onde ela veio (FR-063).

    **A lista de concorrência entra na moldura, e entra sempre** (034, FR-506). Desde que o marco
    computado também emite por recorte, um marco pode ter três ordens divulgadas — e um documento
    que não nomeasse a sua seria indistinguível dos outros dois. O conteúdo já carregava o dado
    desde a `021`, e a página pública já o exibia; era só o documento que não o imprimia.

    **Sempre, e não só quando há lista**, ao contrário da seção do sorteio logo abaixo. A diferença
    é o que a ausência afirma: uma chave nula de sorteio diria "este resultado não foi sorteado" em
    milhares de atos a que a pergunta nunca foi feita, ao passo que "Ampla concorrência" é
    verdadeiro em todo ato sem lista — é o nome do recorte, e não a negação de outro.
    """
    with composicao.bloco(moldura=True):
        composicao.espaco(4.0)
        for rotulo, valor in (
            ("PROCESSO", cabecalho["processo"]),
            ("EDITAL", cabecalho["edital"]),
            ("PERFIL", cabecalho["perfil"]),
            ("MARCO", cabecalho["marco"]),
            ("LISTA DE CONCORRÊNCIA", nome_da_lista(cabecalho)),
            ("NATUREZA", cabecalho["natureza_rotulo"]),
            # **A causa da retificação, quando existe** (FR-088). Sem ela, o documento de uma
            # divulgação que corrige outra afirmava uma ordem nova sem dizer que corrigia nada —
            # e a página, que lê os mesmos bytes, já dizia.
            ("RETIFICAÇÃO", _retificacao(cabecalho)),
            ("ATO DE ORIGEM", f"emitido em {_instante(cabecalho['ato']['emitido_em'])}"),
            ("PUBLICADO EM", _instante(cabecalho["publicado_em"])),
        ):
            if valor:
                _par(composicao, rotulo, valor)
        composicao.espaco(4.0)


def _retificacao(cabecalho):
    """ "Em razão do julgamento do recurso REC-…, decidido em DD/MM/AAAA às HHhMM" — ou vazio.

    Vazio some da moldura: `_identificacao` só imprime o par que tem valor, e uma linha
    "RETIFICAÇÃO —" numa primeira divulgação afirmaria que houve o que não houve.

    **Todas as causas, e não a primeira** (FR-112). Um ato pode citar mais de uma decisão, e o
    documento que nomeasse só uma delas seria ato administrativo afirmando metade do que houve. A
    chave no singular continua legível: publicação é imutável, e quem muda é o leitor (FR-091).
    """
    causas = [causa for causa in _causas(cabecalho) if (causa or {}).get("recurso")]
    if not causas:
        return ""
    plural = "dos recursos" if len(causas) > 1 else "do recurso"
    escritas = [f"{causa['recurso']}, decidido em {_instante(causa['quando'])}" for causa in causas]
    return f"Em razão do julgamento {plural} " + "; ".join(escritas)


def _causas(cabecalho):
    congeladas = cabecalho.get("retificacoes")
    if congeladas:
        return list(congeladas)
    unica = cabecalho.get("retificacao")
    return [unica] if unica else []


def _par(composicao, rotulo, valor):
    composicao.escrever(rotulo, tamanho=CORPO_NOTA, antes=4.5)
    composicao.escrever(valor, tamanho=CORPO_TEXTO, recuo=RECUO_DO_VALOR, antes=SUBIR_PARA_A_LINHA)


def _lista(composicao, posicoes, *, rotulo_da_pessoa):
    composicao.escrever(
        "Resultado", tamanho=CORPO_SECAO, fonte=NEGRITO, antes=ENTRE_SECOES, junto=True
    )
    if not posicoes:
        composicao.escrever(
            "Nenhum participante recebeu posição neste marco.",
            tamanho=CORPO_TEXTO,
            antes=ANTES_DE_LINHA + 3,
        )
        return
    # Uma tabela por grupo de prioridade, com a posição que o ato deu — a numeração não recomeça
    # (204, FR-10822). Sem grupos, é a tabela única de sempre.
    for parte in partes_por_grupo(posicoes):
        if parte["grupo"]:
            titulo_do_grupo(composicao, parte["grupo"])
        _tabela(
            composicao,
            # O rótulo que o ato gravou, e "Candidato" no ato anterior a 13/11
            # (vocabulario_dos_atos).
            ["Posição", rotulo_da_pessoa, "Protocolo", "Modalidade", "Pontuação"],
            [
                [
                    _posicao(item),
                    item["candidato"],
                    item["protocolo"],
                    item["modalidade"] or "—",
                    item["pontuacao"] or "—",
                ]
                for item in parte["posicoes"]
            ],
            recuo=0.0,
            alinhamentos=[CENTRO, ESQUERDA, ESQUERDA, ESQUERDA, DIREITA],
        )


def titulo_do_grupo(composicao, texto):
    """O nome do grupo sobre a tabela dele, preso à primeira linha (204, UX-2502)."""
    composicao.escrever(
        texto, tamanho=CORPO_TEXTO, fonte=NEGRITO, antes=ANTES_DE_LINHA + 5, junto=True
    )


def _posicao(item):
    """`3º (compartilhada)` — o empate residual dito em texto, e não por marca visual (FR-014)."""
    return f"{item['posicao']}º (compartilhada)" if item["compartilhada"] else f"{item['posicao']}º"


def _autoridade(composicao, cabecalho):
    """Quem assinou — nome e cargo, e nunca o identificador (FR-063).

    `signatario_id` é dado de vínculo, não de leitura: ele existe para a auditoria responder quem
    assinou, e imprimi-lo devolveria ao documento o UUID que a `007` tirou dele.
    """
    composicao.espaco(ENTRE_SECOES)
    # **Sem nome, o cargo ocupa a linha do nome** (054, FR-992). O catálogo de autoridades deixou de
    # trazer a designação do cargo no campo de nome, e o nome próprio só entra quando o Cefor o
    # fornecer: até lá, uma linha em branco e o cargo em corpo de nota pareceriam assinatura
    # apagada.
    if not str(cabecalho.get("signatario_nome") or "").strip():
        composicao.escrever(
            cabecalho["signatario_cargo"], tamanho=CORPO_TEXTO, fonte=NEGRITO, alinhamento=CENTRO
        )
        _ato_de_nomeacao(composicao, cabecalho)
        return
    composicao.escrever(
        cabecalho["signatario_nome"], tamanho=CORPO_TEXTO, fonte=NEGRITO, alinhamento=CENTRO
    )
    composicao.escrever(
        cabecalho["signatario_cargo"], tamanho=CORPO_NOTA, alinhamento=CENTRO, antes=2.0
    )
    _ato_de_nomeacao(composicao, cabecalho)


def _ato_de_nomeacao(composicao, cabecalho):
    """O ato de nomeação, quando registrado — como o fecho do Edital o imprime (054, FR-993).

    A Publicação de Resultado passou a congelá-lo com a 060 (FR-1128); antes, ela não o tinha.
    """
    ato = str(cabecalho.get("signatario_ato_de_nomeacao") or "").strip()
    if ato:
        composicao.escrever(ato, tamanho=CORPO_NOTA, alinhamento=CENTRO)


def _sorteio(composicao, cabecalho):
    """A proveniência do sorteio, quando a ordem veio de um (021, FR-046).

    **Cinco dados, e cada um responde a uma pergunta de quem lê o papel.** A identidade diz qual
    ato foi; o algoritmo, sob que regra; a semente, de onde veio o acaso; e os dois resumos
    permitem conferir que a relação e o manifesto publicados são os que este documento cita — sem
    pedir nada à instituição.

    Documento de ato **computado** não traz esta seção, e não traz porque a chave não existe: um
    bloco vazio afirmaria que aquele resultado não foi sorteado, em milhares de atos que nunca
    tiveram a pergunta colocada.
    """
    sorteio = cabecalho.get("sorteio")
    if not sorteio:
        return
    composicao.espaco(ENTRE_SECOES)
    composicao.regua()
    composicao.escrever(
        "Ordem constituída por sorteio público",
        tamanho=CORPO_SECAO,
        fonte=NEGRITO,
        antes=ANTES_DE_LINHA + 3,
    )
    _par(composicao, "Sorteio", sorteio["id"])
    _par(composicao, "Algoritmo", sorteio["algoritmo"])
    _par(composicao, "Semente", sorteio["semente"])
    _par(composicao, "Resumo da relação de habilitados", sorteio["relacao_resumo"])
    _par(composicao, "Resumo do método declarado", sorteio["metodo_resumo"])
    _par(composicao, "Resumo do manifesto", sorteio["manifesto_resumo"])
    composicao.escrever(
        "A ordem acima foi produzida por sorteio, a partir da relação de habilitados congelada "
        "antes de a semente existir. Qualquer pessoa pode reproduzi-la: o manifesto e a relação "
        "estão publicados no portal, e os resumos acima permitem conferir que são os mesmos.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )


def _integridade(composicao, conteudo):
    """O resumo criptográfico do conteúdo divulgado — o que torna o documento conferível.

    É o mesmo `conteudo_publico_hash` que a publicação gravou, porque é calculado sobre o mesmo
    objeto. Quem recebe o papel pode compará-lo com o do sistema e saber que nada foi alterado
    (FR-011, SC-004).
    """
    composicao.espaco(ENTRE_SECOES)
    composicao.regua()
    composicao.escrever(
        f"SHA-256 do conteúdo divulgado: {canonical_sha256(conteudo)}",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA + 3,
    )
    composicao.escrever(
        "Este documento reproduz o conteúdo divulgado na data e hora indicadas. O resumo acima é "
        "calculado sobre esse conteúdo: a comissão o compara com o do sistema para confirmar que "
        "nada foi alterado.",
        tamanho=CORPO_NOTA,
        antes=ANTES_DE_LINHA,
        justificar=True,
    )


def _instante(texto: str) -> str:
    """`18/10/2026, às 17h42` — o instante já congelado, escrito como um ato o escreve.

    Lê o texto ISO gravado no conteúdo, e **não** o relógio: reformatar a partir de agora faria o
    documento mudar de conteúdo entre duas gerações do mesmo ato.

    **Convertido para o fuso da instituição antes de formatado**, pelo mesmo motivo que o
    comprovante da 009 já converte: `humano.instante` escreve o que recebe, e o conteúdo carrega o
    instante em UTC. Sem a conversão, a mesma publicação sai `às 11h14` na página — que passa pelo
    filtro `date`, e esse localiza — e `às 14h14` aqui. Três horas de diferença entre a página e o
    documento, justamente no dado que o documento existe para provar: quando o resultado foi
    divulgado. E o erro cresce perto da meia-noite, onde ele muda também o **dia**.

    O determinismo continua valendo: a conversão é do texto congelado para um fuso fixo, e não uma
    leitura do relógio — o mesmo conteúdo produz sempre os mesmos bytes.
    """
    from django.utils import timezone
    from django.utils.dateparse import parse_datetime

    from processo_seletivo.publicacoes.infrastructure import humano

    momento = parse_datetime(texto or "")
    if momento is None:
        return texto or "—"
    return humano.instante(timezone.localtime(momento) if timezone.is_aware(momento) else momento)


__all__ = ["render_resultado_pdf"]
