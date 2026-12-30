"""Os recursos da instalação que mudam o comportamento de um Edital, e a diferença entre duas (253).

**Por que existe.** O arquivo garante que a configuração importada é a ensaiada. Não garante que a
instalação se comporta igual: a renúncia à vaga pode estar ligada onde se ensaiou e desligada onde
se publica. Sem dizer isso na conferência, a função prometeria mais do que entrega (FR-15740).

**Lista fechada** (D-005). O que viaja é sim ou não para cada recurso desta lista, e os nomes das
fontes de sorteio, que já são vocabulário publicado. Nenhum endereço, credencial nem segredo: o
teste `test_o_manifesto_nao_leva_segredo` confere que só estas chaves saem.

**Quem classifica é o destino, olhando o Edital do arquivo** (FR-15741). A verificação por vídeo
só interessa ao Edital que tem Etapa com vídeo; a fonte do sorteio, ao que sorteia por ela. Um
aviso que não alcança o Edital não aparece.

A tabela é a de `specs/253-exportacao-e-importacao-de-editais/contracts/arquivo.md`, e as duas
mudam no mesmo commit.
"""

from dataclasses import dataclass

INFORMA = "informa"
REVISAR = "revisar"
PEDE_ESCOLHA = "pede_escolha"
IMPEDE_A_SUBMISSAO = "impede_a_submissao"
IMPEDE_A_PUBLICACAO = "impede_a_publicacao"

NIVEL_LEGIVEL = {
    PEDE_ESCOLHA: "Pede uma escolha para importar",
    INFORMA: "Para saber",
    REVISAR: "Pede revisão",
    IMPEDE_A_SUBMISSAO: "Impede a submissão",
    IMPEDE_A_PUBLICACAO: "Impede a publicação",
}
# Do que mais pesa ao que menos pesa: é a ordem da tabela na tela.
ORDEM_DOS_NIVEIS = (PEDE_ESCOLHA, IMPEDE_A_SUBMISSAO, IMPEDE_A_PUBLICACAO, REVISAR, INFORMA)
HABILITADO = {True: "Habilitada", False: "Desabilitada"}


def tem_marco(conteudo) -> bool:
    return any(perfil.get("classificationMilestones") for perfil in conteudo.get("profiles") or [])


def etapas_com_video(conteudo) -> list:
    return [
        etapa.get("name") or "Etapa"
        for etapa in conteudo.get("stages") or []
        if isinstance(etapa, dict) and etapa.get("videoOption") is True
    ]


def fontes_do_edital(conteudo) -> list:
    """As fontes de sorteio que o Edital declara: a do método comum e a de cada marco."""
    fontes = []
    metodos = [conteudo.get("drawMethod")]
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            metodos.append(marco.get("drawMethod"))
    for metodo in metodos:
        fonte = metodo.get("source") if isinstance(metodo, dict) else None
        if fonte and fonte not in fontes:
            fontes.append(str(fonte))
    return fontes


def fontes_ausentes(conteudo, fontes_do_destino) -> list:
    """As fontes que o Edital declara e o destino não oferece.

    **É a única diferença que a importação não consegue só avisar** (FR-15745). O rascunho recusa
    fonte que a instalação não consulta (046, `FR-757`): o Edital ensaiado com a fonte de
    demonstração nem chegaria a ser gravado em produção. Por isso a escolha da fonte é feita ao
    importar, pela pessoa, entre as que a instalação oferece.
    """
    daqui = set(fontes_do_destino or [])
    return [fonte for fonte in fontes_do_edital(conteudo) if fonte not in daqui]


def com_a_fonte(conteudo, ausentes, escolhida):
    """O conteúdo com `escolhida` no lugar de cada fonte ausente. O resto do método não muda."""
    ausentes = set(ausentes)

    def trocar(metodo):
        if isinstance(metodo, dict) and metodo.get("source") in ausentes:
            return {**metodo, "source": escolhida}
        return metodo

    perfis = []
    for perfil in conteudo.get("profiles") or []:
        marcos = perfil.get("classificationMilestones")
        if isinstance(marcos, list):
            perfil = {
                **perfil,
                "classificationMilestones": [
                    {**marco, "drawMethod": trocar(marco.get("drawMethod"))}
                    if isinstance(marco, dict) and marco.get("drawMethod")
                    else marco
                    for marco in marcos
                ],
            }
        perfis.append(perfil)
    novo = {**conteudo, "profiles": perfis}
    if conteudo.get("drawMethod"):
        novo["drawMethod"] = trocar(conteudo["drawMethod"])
    return novo


def _sempre(conteudo):
    return True


@dataclass(frozen=True)
class Recurso:
    chave: str
    rotulo: str
    configuracao: str
    nivel: str
    alcanca: object
    #: O que dizer quando só a origem tem, e quando só o destino tem.
    so_na_origem: str
    so_no_destino: str


RECURSOS = (
    Recurso(
        "renuncia_a_vaga",
        "Renúncia à vaga",
        "RENUNCIA_A_VAGA",
        REVISAR,
        tem_marco,
        "Aqui a desistência não alcança as outras listas do curso, não se registra depois do "
        "aceite e o portal não a oferece. O que foi ensaiado sobre a renúncia não vale nesta "
        "instalação.",
        "Aqui a desistência alcança todas as listas do curso e o portal a oferece, o que não "
        "aconteceu no ensaio.",
    ),
    Recurso(
        "avisos_aos_candidatos",
        "Avisos por e-mail aos candidatos",
        "AVISOS_AOS_CANDIDATOS",
        REVISAR,
        _sempre,
        "Nesta instalação os candidatos não recebem avisos por e-mail.",
        "Nesta instalação os candidatos recebem avisos por e-mail, o que não aconteceu no ensaio.",
    ),
    Recurso(
        "avisos_de_desfecho",
        "E-mail com o resultado da convocação",
        "AVISOS_DE_DESFECHO",
        REVISAR,
        tem_marco,
        "Nesta instalação a pessoa convocada não recebe o e-mail com o resultado da convocação.",
        "Nesta instalação a pessoa convocada recebe o e-mail com o resultado da convocação, o "
        "que não aconteceu no ensaio.",
    ),
    Recurso(
        "central_de_captacao",
        "Central de captação",
        "CENTRAL_DE_CAPTACAO",
        INFORMA,
        _sempre,
        "O painel de captação não está disponível nesta instalação. A seleção não muda.",
        "O painel de captação está disponível nesta instalação. A seleção não muda.",
    ),
    Recurso(
        "comunicados_do_edital",
        "Comunicados na página do Edital",
        "COMUNICADOS_DO_EDITAL",
        INFORMA,
        _sempre,
        "Nesta instalação não se publicam comunicados na página do Edital.",
        "Nesta instalação é possível publicar comunicados na página do Edital.",
    ),
    Recurso(
        "suspensao_das_inscricoes",
        "Suspensão das inscrições",
        "SUSPENSAO_DAS_INSCRICOES",
        INFORMA,
        _sempre,
        "Nesta instalação não é possível suspender as inscrições pelo GPS.",
        "Nesta instalação é possível suspender as inscrições pelo GPS.",
    ),
)
# O vídeo tem regra própria: o nível depende do lado em que falta.
VIDEO = "verificacao_por_video"
CONFIGURACAO_DO_VIDEO = "VERIFICACAO_POR_VIDEO"
CHAVES = tuple(recurso.chave for recurso in RECURSOS) + (VIDEO,)


def desta_instalacao() -> dict:
    """O que esta instalação declara de si: os indicadores e as fontes do sorteio."""
    from django.conf import settings

    from processo_seletivo.sorteios.infrastructure.fontes import fontes_publicadas

    recursos = {
        recurso.chave: bool(getattr(settings, recurso.configuracao, False)) for recurso in RECURSOS
    }
    recursos[VIDEO] = bool(getattr(settings, CONFIGURACAO_DO_VIDEO, False))
    return {"recursos": recursos, "fontes_do_sorteio": sorted(fontes_publicadas())}


def declarada(manifesto) -> dict | None:
    """O que o arquivo declara da origem, só nas chaves conhecidas — ou `None`, se não declara.

    O arquivo é entrada não confiável: chave a mais é ignorada, valor que não é sim ou não também.
    Sem nenhum indicador válido, a comparação não se faz, e a tela o diz (FR-15744).
    """
    instalacao = manifesto.get("instalacao") if isinstance(manifesto, dict) else None
    if not isinstance(instalacao, dict) or not isinstance(instalacao.get("recursos"), dict):
        return None
    recursos = {
        chave: instalacao["recursos"][chave]
        for chave in CHAVES
        if isinstance(instalacao["recursos"].get(chave), bool)
    }
    if not recursos:
        return None
    fontes = instalacao.get("fontes_do_sorteio")
    fontes = [str(f)[:120] for f in fontes[:50]] if isinstance(fontes, list) else []
    return {"recursos": recursos, "fontes_do_sorteio": fontes}


def _linha(chave, rotulo, origem, destino, nivel, consequencia):
    return {
        "chave": chave,
        "rotulo": rotulo,
        "origem": origem,
        "destino": destino,
        "nivel": nivel,
        "nivel_legivel": NIVEL_LEGIVEL[nivel],
        "consequencia": consequencia,
    }


def diferencas(origem, destino, conteudo) -> list | None:
    """As diferenças que alcançam o Edital, da que mais pesa à que menos pesa, ou `None`.

    `origem` é o que `declarada` devolveu; `destino`, o `desta_instalacao`. Nunca altera nada: só
    lê e descreve (FR-15743).
    """
    if origem is None:
        return None
    linhas = []
    la, aqui = origem["recursos"], destino["recursos"]
    for recurso in RECURSOS:
        if recurso.chave not in la or la[recurso.chave] == aqui.get(recurso.chave):
            continue
        if not recurso.alcanca(conteudo):
            continue
        linhas.append(
            _linha(
                recurso.chave,
                recurso.rotulo,
                HABILITADO[la[recurso.chave]],
                HABILITADO[bool(aqui.get(recurso.chave))],
                recurso.nivel,
                recurso.so_na_origem if la[recurso.chave] else recurso.so_no_destino,
            )
        )
    com_video = etapas_com_video(conteudo)
    if com_video and VIDEO in la and la[VIDEO] != aqui.get(VIDEO):
        nomes = ", ".join(f"«{nome}»" for nome in com_video)
        falta_aqui = la[VIDEO]
        linhas.append(
            _linha(
                VIDEO,
                "Verificação por vídeo",
                HABILITADO[la[VIDEO]],
                HABILITADO[bool(aqui.get(VIDEO))],
                IMPEDE_A_PUBLICACAO if falta_aqui else INFORMA,
                (
                    f"A Etapa {nomes} admite vídeo, e esta instalação não tem a verificação por "
                    "vídeo: o Edital não é publicado assim. Retire o vídeo da Etapa, na etapa "
                    "Etapas de Avaliação."
                    if falta_aqui
                    else f"A Etapa {nomes} admite vídeo, e só esta instalação tem a verificação "
                    "por vídeo: ela não foi ensaiada na origem."
                ),
            )
        )
    for fonte in fontes_ausentes(conteudo, destino.get("fontes_do_sorteio")):
        linhas.append(
            _linha(
                "fonte_do_sorteio",
                "Fonte do sorteio",
                f"«{fonte}»",
                "Indisponível",
                PEDE_ESCOLHA,
                f"O Edital sorteia pela «{fonte}», que esta instalação não oferece. Escolha, "
                "ao importar, a fonte do sorteio deste Edital.",
            )
        )
    return sorted(linhas, key=lambda linha: ORDEM_DOS_NIVEIS.index(linha["nivel"]))
