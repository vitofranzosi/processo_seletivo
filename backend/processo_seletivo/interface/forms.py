"""Tradução entre o que a pessoa digita e o payload que os commands esperam.

Aqui não há regra de domínio: a validação real acontece em `editais.domain`, invocada pelo
command. O que existe aqui é conversão de tipo e agrupamento de campos indexados — e as
mensagens que tornam um erro de conversão compreensível antes de chegar ao domínio.
"""

import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from processo_seletivo.avaliacoes.domain.formas import Forma
from processo_seletivo.classificacao.domain.faixa import ALVO_FIXO
from processo_seletivo.editais.domain import (
    cadastro_de_reserva,
    duplicacao,
    modelos_de_etapa,
    nomes_do_sorteio,
    quadro,
    secoes,
)
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.editais.domain.etapas import (
    PAPEIS_DO_RESULTADO,
    PAPEL_COM_ARTIGO,
    admite_publicacao_propria,
    soma_das_maximas,
)
from processo_seletivo.editais.domain.marcos import POR_SORTEIO
from processo_seletivo.editais.domain.perfis import identidade_da_linha_geral, listas_reservadas
from processo_seletivo.editais.models.cronograma import EventoCronograma
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    ATENDEM_FORA_DO_PORTAL,
)
from processo_seletivo.publicacoes.infrastructure import pdf
from processo_seletivo.resultados.domain import deliberacao, efeito
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.decimais import no_campo as _no_campo
from processo_seletivo.shared.tempo import ZONA as ZONA_INSTITUCIONAL

# A zona institucional mora em `shared/tempo.py` desde a 018: a contagem do prazo recursal é
# domínio, e domínio não importa de `interface` (T-008).
ZONA = ZONA_INSTITUCIONAL

RESERVA = [
    ("NONE", "Não há cadastro reserva"),
    ("LIMITED", "Cadastro reserva limitado"),
    ("UNLIMITED", "Cadastro reserva ilimitado"),
]


def _indices(dados, prefixo):
    """Índices presentes no formulário, em ordem — as linhas podem ter buracos após remoções."""
    vistos = set()
    for chave in dados:
        if chave.startswith(f"{prefixo}-") and chave.endswith("-id"):
            vistos.add(chave[len(prefixo) + 1 : -3])
    return sorted(vistos, key=lambda valor: int(valor) if valor.isdigit() else valor)


def _texto(dados, chave):
    return (dados.get(chave) or "").strip()


def _inteiro_opcional(dados, chave):
    """Vazio é `None` — "não declarado" —, e não zero.

    `_inteiro` tem padrão porque `order` sempre existe; aqui a ausência é significativa: ela é o
    que a `012` lê como uma avaliação por inscrição (FR-009).
    """
    bruto = _texto(dados, chave)
    if not bruto:
        return None
    try:
        return int(bruto)
    except ValueError as exc:
        raise ValueError(f"'{bruto}' não é um número inteiro.") from exc


def _inteiro(dados, chave, padrao=0):
    bruto = _texto(dados, chave)
    if not bruto:
        return padrao
    try:
        return int(bruto)
    except ValueError as exc:
        raise ValueError(f"'{bruto}' não é um número inteiro.") from exc


def _decimal(dados, chave):
    """Vazio é ausência, e ausência tem significado: 'esta Etapa não pondera'."""
    bruto = _texto(dados, chave)
    if not bruto:
        return None
    try:
        return Decimal(bruto.replace(",", "."))
    except InvalidOperation as exc:
        raise ValueError(f"'{bruto}' não é um número válido.") from exc


def _marcado(dados, chave):
    return bool(_texto(dados, chave))


def _instante(dados, chave):
    """`datetime-local` chega sem fuso; a zona institucional é aplicada aqui."""
    bruto = _texto(dados, chave)
    if not bruto:
        return None
    try:
        return datetime.fromisoformat(bruto).replace(tzinfo=ZONA)
    except ValueError as exc:
        raise ValueError(f"'{bruto}' não é uma data e hora válidas.") from exc


def _instante_com_fuso(texto):
    """O `datetime` do texto, só quando ele é legível **e** declara o fuso; senão `None`."""
    try:
        lido = datetime.fromisoformat(str(texto or "").strip())
    except ValueError:
        return None
    return lido if lido.utcoffset() is not None else None


def instante_do_sorteio(digitado, gravado=""):
    """O instante do método do sorteio, do campo de data e hora para o conteúdo (202, R-001).

    O campo era texto em RFC 3339 com fuso, e quem compõe o Edital não lê RFC 3339 (o E-22 da
    descoberta do rito do sorteio). O `datetime-local` manda data e hora sem fuso; o fuso que falta
    é o institucional, o mesmo do Cronograma e da Retificação.

    **O que já traz o deslocamento passa como veio**: é a forma da importação, do assistente e das
    fixtures, e não há o que converter. **O ilegível também**: a recusa dele é da validação de
    domínio, que diz o que falta (FR-10510), e não desta conversão.

    **O mesmo minuto devolve o gravado** (202, D-001). O campo vai só até o minuto e não guarda
    deslocamento: reconstruir o valor a cada gravação reescreveria `…T21:00:00-02:00` como
    `…T20:00:00-03:00` e apagaria os segundos de `…T20:00:30-03:00` — o mesmo instante, ou quase,
    alterado sem que ninguém tocasse no campo. A Retificação resolve o mesmo problema comparando ao
    minuto (`_mesmo_instante`); aqui o gravado chega pelo campo oculto, porque o método é lido
    inteiro do formulário.

    É também a leitura do "Conferir na Caixa", sem o gravado: a conferência descarta instante sem
    fuso, e sem esta conversão ela perderia a data declarada (R-005).
    """
    texto = str(digitado or "").strip()
    if not texto:
        return ""
    try:
        lido = datetime.fromisoformat(texto)
    except ValueError:
        return texto
    if lido.utcoffset() is not None:
        return texto
    anterior = _instante_com_fuso(gravado)
    if anterior is not None and anterior.astimezone(ZONA).replace(
        second=0, microsecond=0, tzinfo=None
    ) == lido.replace(second=0, microsecond=0):
        return str(gravado).strip()
    return lido.replace(tzinfo=ZONA).isoformat(timespec="seconds")


def instante_no_campo(gravado):
    """O instante gravado como o `datetime-local` o mostra: fuso institucional, ao minuto (R-004).

    Ao minuto porque o valor com segundos diferentes de zero reprova o `step` padrão do campo, e o
    navegador recusaria enviar o formulário da etapa inteira; os segundos sobrevivem pelo oculto.
    Vazio para o que não é instante com fuso — o campo não sabe mostrá-lo, e a gravação seguinte o
    recusa como ausente (FR-10506), em vez de regravá-lo em silêncio.
    """
    lido = _instante_com_fuso(gravado)
    if lido is None:
        return ""
    return lido.astimezone(ZONA).strftime("%Y-%m-%dT%H:%M")


def _modalidades(dados, prefixo):
    """As modalidades de um Perfil, em campos próprios.

    Substitui a caixa de texto no formato `CÓDIGO — Nome`, que perdia tudo o que não coubesse em
    duas palavras: percentual, fundamento e versão do fundamento não tinham onde ser digitados, e
    a Regra Normativa era destruída a cada gravação.

    A Regra só é montada quando há fundamento. Ela é opcional; o que não é opcional é a `version`
    quando ela existe — o command a exige desde a `001`.
    """
    modalidades = []
    for indice in _indices(dados, prefixo):
        base = f"{prefixo}-{indice}"
        fundamento = _texto(dados, f"{base}-foundation")
        modalidade = {
            "id": _texto(dados, f"{base}-id"),
            "code": _texto(dados, f"{base}-code"),
            "name": _texto(dados, f"{base}-name"),
            "description": _texto(dados, f"{base}-description"),
        }
        arredondamento = _texto(dados, f"{base}-rounding")
        if (
            fundamento
            or _texto(dados, f"{base}-version")
            or _texto(dados, f"{base}-percentage")
            or arredondamento
        ):
            modalidade["normativeRule"] = {
                "id": _texto(dados, f"{base}-ruleId"),
                "foundation": fundamento,
                "version": _texto(dados, f"{base}-version"),
                "percentage": _decimal(dados, f"{base}-percentage"),
                # O arredondamento da reserva (051, FR-933): a lista fechada vira `{"mode": …}`; o
                # marcador de "fora da lista" viaja como está, e a gravação da etapa o troca pelo
                # valor gravado — que é o que ele pede para preservar.
                "rounding": (
                    {"mode": arredondamento}
                    if arredondamento in quadro.ARREDONDAMENTOS
                    else {FORA_DA_LISTA: True}
                    if arredondamento == FORA_DA_LISTA
                    else {}
                ),
            }
        modalidades.append(modalidade)
    return modalidades


#: O valor da escolha que diz "o arredondamento gravado não é da lista; preserve-o" (051, FR-933).
FORA_DA_LISTA = "FORA_DA_LISTA"


def arredondamento_para_o_formulario(rounding):
    """O valor que a escolha do arredondamento mostra: `""`, um modo da lista ou `FORA_DA_LISTA`."""
    modo = quadro.modo_declarado(rounding)
    return FORA_DA_LISTA if modo is None else modo


def _fatos(dados, prefixo):
    """Os fatos declarados de um Perfil, pelo mesmo esquema de prefixo composto da modalidade."""
    fatos = []
    for indice in _indices(dados, prefixo):
        base = f"{prefixo}-{indice}"
        fatos.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "code": _texto(dados, f"{base}-code"),
                "label": _texto(dados, f"{base}-label"),
                "type": _texto(dados, f"{base}-type"),
            }
        )
    return fatos


def _linhas(dados, prefixo):
    """As linhas do quadro de vagas de um Perfil, pelo mesmo prefixo composto da modalidade.

    **Quantidade em branco não grava linha** (FR-159, D-006). A tela oferece uma linha para a ampla
    concorrência e uma para cada Modalidade declarada; quem não declara a quantidade de uma delas
    está dizendo que o Edital não declarou aquela repartição — e não que ela é zero. Quem quiser
    dizer zero digita `0`, que é linha com `0` e não ausência.

    `modalityId` vazio **é** a linha geral, a da ampla concorrência, e não uma referência faltando
    (D-002, D-004).
    """
    linhas = []
    for indice in _indices(dados, prefixo):
        base = f"{prefixo}-{indice}"
        quantidade = _texto(dados, f"{base}-immediateVacancies")
        if not quantidade:
            continue
        linhas.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "modalityId": _texto(dados, f"{base}-modalityId") or None,
                "immediateVacancies": _inteiro(dados, f"{base}-immediateVacancies"),
            }
        )
    return linhas


def ler_classificacao(dados):
    """Os marcos de cada Perfil, indexados pelo identificador do Perfil.

    A chave é a identidade do Perfil, e não o índice de tela: este passo funde os marcos sobre
    Perfis já persistidos, e o índice diria respeito à ordem em que a tela os desenhou.
    """
    return {
        identificador: _marcos(dados, f"marco-{identificador}")
        for identificador in dados.getlist("perfil_id")
    }


def ler_grupos(dados):
    """Os grupos de prioridade digitados, na ordem deles (204), ou `None` se a tela não os trouxe.

    A marca `grupos-na-tela` distingue a lista esvaziada — que retira os grupos — do envio que não
    os desenhou, que não pode apagá-los. A ordem é a do campo oculto, como a do Evento e a da Etapa.
    """
    if "grupos-na-tela" not in dados:
        return None
    grupos = [
        {
            "id": _texto(dados, f"grupo-{indice}-id"),
            "order": _inteiro_opcional(dados, f"grupo-{indice}-order") or 0,
            "nome": _texto(dados, f"grupo-{indice}-nome"),
            "definicao": _texto(dados, f"grupo-{indice}-definicao"),
        }
        for indice in _indices(dados, "grupo")
    ]
    return sorted(grupos, key=lambda grupo: grupo["order"])


def grupos_do_edital(edital):
    """Os grupos gravados, no formato que o cartão desenha."""
    return [
        {"id": str(grupo.id), "nome": grupo.nome, "definicao": grupo.definicao}
        for grupo in edital.grupos_de_prioridade.all()
    ]


def _marcos(dados, prefixo):
    """Os marcos classificatórios de um Perfil, com seus critérios de desempate.

    Duas indexações aninhadas, e não uma: `marco-<perfil>-<sub>` para o marco, e
    `criterio-<perfil>-<sub>-<n>` para cada critério dentro dele. É a mesma composição de prefixo
    que a modalidade usa, um nível mais fundo — porque o critério pertence ao marco, e renumerá-lo
    por Perfil faria dois marcos irmãos disputarem a mesma linha.

    A `order` do critério vem do formulário, e não da posição: é campo publicado, e a Retificação o
    altera por identidade (015, FR-015).
    """
    marcos = []
    # A lista de grupos esvaziada nesta tela leva junto a prioridade dos marcos (204): a folha
    # escondeu a caixa, e gravá-la marcada publicaria uma prioridade sem grupo nenhum.
    sem_grupos = ler_grupos(dados) == []
    for indice in _indices(dados, prefixo):
        base = f"{prefixo}-{indice}"
        criterios = []
        # O critério pertence ao marco, e o marco ao Perfil: o prefixo carrega os dois níveis.
        # `criterio-<perfil>-<marco>-<n>`, e não `criterio-<marco>-<n>` — sem o Perfil, dois
        # Perfis com marco de mesmo índice disputariam a mesma linha do formulário.
        dono = prefixo.removeprefix("marco-")
        for sub_indice in _indices(dados, f"criterio-{dono}-{indice}"):
            criterio_base = f"criterio-{dono}-{indice}-{sub_indice}"
            tipo = _texto(dados, f"{criterio_base}-type")
            # O parâmetro é **do tipo**: quem compara pontuação aponta Etapa, quem compara fato
            # aponta fato. Guardar os dois faria o critério declarar um alvo que ele não consome.
            alvo = _texto(dados, f"{criterio_base}-target")
            parametros = {}
            if alvo:
                parametros = (
                    {"stageId": alvo} if tipo == "MAIOR_PONTUACAO_NA_ETAPA" else {"factId": alvo}
                )
            criterios.append(
                {
                    "id": _texto(dados, f"{criterio_base}-id"),
                    "order": _inteiro(dados, f"{criterio_base}-order"),
                    "type": tipo,
                    "parameters": parametros,
                    "whenMissing": _texto(dados, f"{criterio_base}-whenMissing"),
                }
            )
        escala = _inteiro_opcional(dados, f"{base}-scale")
        modo = _texto(dados, f"{base}-mode")
        # Sob sorteio declarado, nada de arredondamento no conteúdo (067, D-008): a ordem sorteada
        # não vem de nota, e o documento já não o imprimiria — mas o conteúdo publicado continuaria
        # afirmando uma conta que não existe. Os ocultos do cartão só servem à troca de forma.
        arredondamento = (
            {}
            if _texto(dados, f"{base}-orderProduction") == POR_SORTEIO
            else {"scale": escala, "mode": modo}
        )
        marcos.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "code": _texto(dados, f"{base}-code"),
                "name": _texto(dados, f"{base}-name"),
                # A pergunta de entrada do cartão (030, FR-413). É ela que governa quais campos o
                # fragmento seguinte renderiza — e, por isso, precisa viajar no envio como
                # qualquer outra declaração. `""` é o marco composto antes desta feature, relido
                # sem que a tela lhe atribua forma nenhuma.
                "orderProduction": _texto(dados, f"{base}-orderProduction"),
                # As Etapas enumeradas: seleção múltipla, e a ordem aqui não é normativa.
                # `getlist` de um campo vazio devolve `[""]`, que é lista truthy: sem o filtro, um
                # marco sem Etapa alguma passaria pela validação que exige ao menos uma.
                "stages": [item for item in dados.getlist(f"{base}-stages") if item],
                "operation": _texto(dados, f"{base}-operation"),
                "normalization": _texto(dados, f"{base}-normalization"),
                # Escala e modo viajam mesmo vazios: é a validação que recusa, com mensagem que
                # nomeia o que falta — e não o formulário, que devolveria silêncio.
                "rounding": arredondamento,
                # O recurso do marco. **Ausente quando a pergunta ainda não foi respondida**: o
                # rascunho pela metade se grava, e é a publicação que recusa o marco que cala
                # (FR-020, FR-030; 209, FR-11305, FR-11310).
                "appealWindow": _janela_recursal(dados, base),
                # O método do sorteio, **ausente quando o marco não sorteia** — que é a maioria
                # deles. A ausência é a afirmação certa: sem método publicado, o sistema não
                # escolhe um (021, FR-013, FR-066).
                "drawMethod": _metodo_de_sorteio(dados, base),
                # A regra de corte, **ausente quando o marco não corta** — que é a maioria deles. A
                # ausência é a afirmação certa: marco sem regra não corta, e a Etapa que ele
                # alimentaria continua recebendo o conjunto que a progressão da 013 entrega
                # (014, FR-178, FR-214).
                "cutRule": _regra_de_corte(dados, base),
                # A prioridade por grupo (204, FR-10811). Só na ordem pela pontuação: a sorteada não
                # tem o que partir por grupo, e o cartão não a pergunta.
                "groupPriority": (
                    not sem_grupos
                    and _texto(dados, f"{base}-orderProduction") != POR_SORTEIO
                    and _texto(dados, f"{base}-groupPriority") == "1"
                ),
                "tiebreakers": criterios,
            }
        )
    return marcos


def metodo_comum_do_formulario(dados):
    """O método do sorteio comum ao Edital, lido do passo da Classificação (030, FR-429).

    **Reusa `_metodo_de_sorteio`**, com a base `edital` em vez do prefixo do marco: é o mesmo
    objeto normativo, com os mesmos campos e a mesma regra de tudo-ou-nada — só muda de quem ele é.
    Uma segunda leitura própria divergiria da do marco no primeiro campo novo.

    **Sem a Etapa de habilitação**, que é do marco: qual Etapa habilita a participar do sorteio
    depende de quais Etapas aquele marco enumera, e um valor comum a todos endereçaria Etapa que
    parte deles não mede. É a diferença entre os nove campos do Edital e os dez do marco.
    """
    metodo = _metodo_de_sorteio(dados, "edital")
    if metodo is None:
        return None
    return {chave: valor for chave, valor in metodo.items() if chave != "qualifyingStageId"}


def sorteio_do_formulario(dados, base):
    """O sorteio digitado no bloco `base`: o do Edital, ou o próprio de um marco (207)."""
    return (
        metodo_comum_do_formulario(dados) if base == "edital" else _metodo_de_sorteio(dados, base)
    )


def sorteio_da_exibicao(valores):
    """O sorteio de volta da forma achatada da tela para a do Edital, ou `None` (207).

    A inversa de `_metodo_para_exibicao`: o cartão chega ao template já achatado, e a leitura do
    sorteio fala a forma do Edital.
    """
    campos = {
        "algorithm": "drawAlgorithm",
        "source": "drawSource",
        "occurrence": "drawOccurrence",
        "occurrenceAt": "drawOccurrenceAt",
        "derivation": "drawDerivation",
    }
    metodo = {campo: valores.get(chave) or "" for campo, chave in campos.items()}
    normalizacao = {
        "rule": valores.get("drawNormalizationRule") or "",
        "text": valores.get("drawNormalizationText") or "",
    }
    substituicao = {
        "rule": valores.get("drawSubstitutionRule") or "",
        "text": valores.get("drawSubstitutionText") or "",
    }
    habilita = valores.get("drawQualifyingStageId") or None
    if not any([*metodo.values(), *normalizacao.values(), *substituicao.values(), habilita]):
        return None
    return {
        **metodo,
        "normalization": normalizacao,
        "substitutionRule": substituicao,
        "qualifyingStageId": habilita,
    }


def corte_da_exibicao(valores):
    """A regra de corte de volta da forma achatada da tela para a do Edital, ou `None` (207)."""
    if not valores.get("cutTargetKind"):
        return None

    def numero(chave):
        texto = str(valores.get(chave) if valores.get(chave) is not None else "").strip()
        return int(texto) if texto.isdigit() else None

    return {
        "targetKind": valores["cutTargetKind"],
        "targetCount": numero("cutTargetCount"),
        "surplusCount": numero("cutSurplusCount") or 0,
        "tieOutcome": valores.get("cutTieOutcome") or "",
        "governedStage": valores.get("cutGovernedStage") or "",
        "continuation": valores.get("cutContinuation") or "",
    }


def metodo_comum_para_exibicao(edital):
    """O método comum de volta para a tela, achatado no prefixo `draw`, como o do marco."""
    return _metodo_para_exibicao(edital.metodo_de_sorteio_comum)


def metodo_comum_digitado(dados):
    """O método comum **como está no formulário**, para a reexibição depois de uma recusa (030).

    Existe pela mesma razão que `blocos_opcionais_do_marco`: a recusa existe para que a pessoa
    corrija o que errou, e não para apagar o que ela acertou. A validação do método acontece
    **antes** da gravação — um método pela metade é recusado inteiro —, de modo que ler o Edital do
    banco devolveria a tela com os nove campos vazios, e quem esqueceu a regra de substituição
    teria de redigitar os outros oito.

    Passa pelo mesmo achatamento do marco, e não por uma leitura própria: são os mesmos campos, e
    duas cópias divergiriam na primeira que mudasse.
    """
    return _metodo_para_exibicao(metodo_comum_do_formulario(dados))


# Os seis campos do método, na ordem em que a tela os pede. `normalization` e `substitutionRule`
# são pares `{rule, text}` — o identificador que a máquina aplica e a frase que a pessoa lê —, e é
# por isso que eles não estão nesta tupla simples (021, FR-013).
CAMPOS_SIMPLES_DO_METODO = ("algorithm", "source", "occurrence", "occurrenceAt", "derivation")


def opcoes_do_metodo():
    """As listas fechadas do método, lidas de quem as executa — nas três telas (035, FR-507).

    **Ela nasceu na Retificação, e a composição não a tinha.** A Retificação já oferecia quatro
    campos fechados como escolha; a composição deixava digitar os mesmos quatro e recusava ao
    gravar, de modo que a pessoa descobria o vocabulário por tentativa. Mudá-la de lugar é o que
    torna a `FR-507` *generalizar* em vez de *criar* — e é o que impede a segunda lista: duas
    origens para o mesmo vocabulário divergem na primeira vez que ele muda, e a divergência
    apareceria como a Retificação oferecendo o que a composição não oferece.

    Importadas aqui dentro, e não no topo: `sorteios` é outro contexto, e a tela só precisa das
    listas quando desenha um marco que sorteia.
    """
    from processo_seletivo.sorteios.domain.chave import ALGORITMOS
    from processo_seletivo.sorteios.domain.normalizacao import REGRAS as NORMALIZACOES
    from processo_seletivo.sorteios.domain.substituicao import REGRAS as SUBSTITUICOES
    from processo_seletivo.sorteios.infrastructure.fontes import fontes_publicadas

    vocabularios = {
        "algorithm": ALGORITMOS,
        "source": fontes_publicadas(),
        "normalization/rule": NORMALIZACOES,
        "substitutionRule/rule": SUBSTITUICOES,
    }
    # O rótulo é o mesmo na composição e na Retificação, que mostrava o identificador (207,
    # FR-11140). O valor gravado continua o do vocabulário.
    return {
        f"drawMethod/{campo}": tuple(
            (valor, nomes_do_sorteio.rotulo_da_opcao(campo, valor)) for valor in sorted(valores)
        )
        for campo, valores in vocabularios.items()
    }


def _metodo_de_sorteio(dados, base):
    """`{...}` quando o marco declara o método do sorteio; `None` quando não declara.

    **Nada de meio-declarado sai daqui.** Se a pessoa não preencheu nada, o método é ausente e a
    ausência viaja como ausência. Se preencheu alguma coisa, o objeto viaja inteiro e a validação
    do Perfil é que recusa a metade, nomeando o que falta — o formulário devolveria silêncio, e
    silêncio sobre método é o que faz a escolha voltar para a mesa no dia do sorteio (FR-015).
    """
    from processo_seletivo.sorteios.domain import prosa

    valores = {campo: _texto(dados, f"{base}-draw-{campo}") for campo in CAMPOS_SIMPLES_DO_METODO}
    # **O instante escolhido entre os Eventos do Cronograma** (051, FR-929). O valor da escolha é o
    # próprio instante, em RFC 3339 — nenhuma consulta aqui, e o forjado passa pela validação de
    # formato de sempre. O digitado vale sobre o escolhido: é assim que se diverge do Cronograma.
    # O digitado chega do campo de data e hora, sem fuso, e o oculto traz o gravado para que
    # regravar sem tocar não o reescreva (202, FR-10502, FR-10504).
    valores["occurrenceAt"] = instante_do_sorteio(
        valores["occurrenceAt"], _texto(dados, f"{base}-draw-occurrenceAtGravado")
    ) or _texto(dados, f"{base}-draw-occurrenceEvent")
    regra_normalizacao = _texto(dados, f"{base}-draw-normalizationRule")
    regra_substituicao = _texto(dados, f"{base}-draw-substitutionRule")
    # **A frase gerada da regra, quando ninguém escreveu outra** (051, FR-930). Só no vazio, e só
    # com a regra escolhida: sem regra não há de onde gerar, e o digitado é decisão de quem compôs.
    texto_normalizacao = _texto(dados, f"{base}-draw-normalizationText") or prosa.da_regra(
        regra_normalizacao
    )
    texto_substituicao = _texto(dados, f"{base}-draw-substitutionText") or prosa.da_regra(
        regra_substituicao
    )
    etapa_de_habilitacao = _texto(dados, f"{base}-draw-qualifyingStageId")
    preenchidos = [
        *valores.values(),
        regra_normalizacao,
        texto_normalizacao,
        regra_substituicao,
        texto_substituicao,
        etapa_de_habilitacao,
    ]
    if not any(preenchidos):
        return None
    return {
        **valores,
        "normalization": {"rule": regra_normalizacao, "text": texto_normalizacao},
        "substitutionRule": {"rule": regra_substituicao, "text": texto_substituicao},
        # `None` quando não declarada, e não `""`: a ausência é "não há Etapa de habilitação antes
        # do sorteio", que é o caso dos quatro Editais lidos (021, R-012).
        "qualifyingStageId": etapa_de_habilitacao or None,
    }


# As duas respostas sobre o recurso do marco, como viajam no formulário (209, FR-11300). Nomes em
# português porque é o que a pessoa marca na tela; o conteúdo publicado continua falando `admits`
# (FR-020, FR-113). A terceira, `nao_declarada`, saiu: era o padrão, e gravava o marco que cala.
ADMITE, NAO_ADMITE = "admite", "nao_admite"
# O marco que ainda não respondeu: nenhum rádio marcado. Só existe no rascunho.
SEM_RESPOSTA = ""


def _janela_recursal(dados, base):
    """`{"admits": ..., "durationDays": ..., "unit": ...}` — ou `None`, enquanto não respondido.

    **Duas respostas, e a ausência não é uma delas** (209, D-001). Foram três, e a terceira —
    "não declarar nada" — era o padrão da tela e fazia o sistema aceitar recurso sem prazo. `None`
    aqui é o rascunho em que ninguém marcou nada ainda; a publicação o recusa, nomeando o marco.

    **Valor desconhecido é ausência** (FR-11308): o envio de uma tela antiga, com `nao_declarada`,
    ou o forjado. Ler qualquer coisa diferente de "admite" como negativa inventaria norma.

    **A negativa não carrega prazo**: marco que não admite recurso não tem duração a declarar, e
    declarar uma seria contradição — a validação do Perfil recusa a metade, não a negativa inteira.

    A unidade viaja como campo publicado porque a frase normativa do documento a cita: *"no prazo
    de 5 (cinco) dias corridos"*. Ela é única na V1, e mesmo assim é conteúdo, e não constante de
    código: o dia em que outra unidade existir, os Editais já publicados continuarão dizendo em que
    unidade o prazo deles corria.
    """
    declaracao = _texto(dados, f"{base}-appealDeclaration")
    if declaracao == NAO_ADMITE:
        return {"admits": False, "durationDays": None, "unit": _unidade(dados, base)}
    if declaracao != ADMITE:
        return None
    return {
        "admits": True,
        "durationDays": _inteiro_opcional(dados, f"{base}-appealDurationDays"),
        "unit": _unidade(dados, base),
    }


def _regra_de_corte(dados, base):
    """Os seis campos da regra, ou `None` quando o marco não corta (014, FR-178).

    **A espécie do alvo é o interruptor.** Vazia significa "este marco não corta", e é o estado de
    quase todo marco — não há caixa de marcação separada para isso, pela razão que a janela recursal
    aprendeu a duras penas: um estado que só nasce de uma combinação que ninguém faz é um estado
    inalcançável pela tela que existe para declará-lo.

    **Os quatro campos sem padrão viajam mesmo vazios**, como escala e modo do arredondamento já
    fazem: quem recusa é a aferição de publicabilidade, com mensagem que nomeia o que falta — e não
    o formulário, que devolveria silêncio. O rascunho pode estar pela metade; a publicação não.
    """
    especie = _texto(dados, f"{base}-cutTargetKind")
    if not especie:
        return None
    return {
        "targetKind": especie,
        # `targetCount` só na espécie fixa: o alvo tem uma fonte só, e mandar o número junto com a
        # derivada faria o conteúdo publicado afirmar duas origens para a mesma quantidade.
        "targetCount": (
            _inteiro_opcional(dados, f"{base}-cutTargetCount") if especie == ALVO_FIXO else None
        ),
        "surplusCount": _inteiro_opcional(dados, f"{base}-cutSurplusCount") or 0,
        "tieOutcome": _texto(dados, f"{base}-cutTieOutcome"),
        "governedStage": _texto(dados, f"{base}-cutGovernedStage"),
        "continuation": _texto(dados, f"{base}-cutContinuation"),
    }


def _ou_vazio(valor):
    """Zero é valor, e `None` é ausência: o `or ""` de sempre confundiria os dois aqui."""
    return "" if valor is None else valor


def _corte_para_exibicao(regra):
    """A regra de volta para a tela, campo a campo — e a ausência de volta como ausência."""
    regra = regra or {}
    return {
        "cutTargetKind": regra.get("targetKind") or "",
        "cutTargetCount": _ou_vazio(regra.get("targetCount")),
        "cutSurplusCount": _ou_vazio(regra.get("surplusCount")),
        "cutTieOutcome": regra.get("tieOutcome") or "",
        "cutGovernedStage": regra.get("governedStage") or "",
        "cutContinuation": regra.get("continuation") or "",
    }


def _unidade(dados, base):
    return _texto(dados, f"{base}-appealUnit") or "DIAS_CORRIDOS"


def _metodo_para_exibicao(metodo):
    """Os seis campos do método de volta para a tela, achatados no prefixo `draw`.

    Achatados porque o formulário é plano: `{rule, text}` viraria dois campos de qualquer forma, e
    montá-los aqui é o que mantém o template sem lógica. Vazio quando não há método, e vazio é o
    que a tela desenha — nada de rótulo institucional por padrão.
    """
    declarado = metodo or {}
    normalizacao = declarado.get("normalization") or {}
    substituicao = declarado.get("substitutionRule") or {}
    return {
        "drawAlgorithm": declarado.get("algorithm") or "",
        "drawSource": declarado.get("source") or "",
        "drawOccurrence": declarado.get("occurrence") or "",
        "drawOccurrenceAt": declarado.get("occurrenceAt") or "",
        # O gravado como o campo de data e hora o mostra (202, R-004). O texto gravado continua em
        # `drawOccurrenceAt`: é ele que marca o Evento escolhido e que o oculto devolve.
        "drawOccurrenceAtNoCampo": instante_no_campo(declarado.get("occurrenceAt")),
        "drawDerivation": declarado.get("derivation") or "",
        "drawNormalizationRule": normalizacao.get("rule") or "",
        "drawNormalizationText": normalizacao.get("text") or "",
        "drawSubstitutionRule": substituicao.get("rule") or "",
        "drawSubstitutionText": substituicao.get("text") or "",
        "drawQualifyingStageId": declarado.get("qualifyingStageId") or "",
    }


def marco_do_formulario(dados, indice, sub):
    """O marco de índice `sub` do Perfil `indice`, lido do formulário — `None` se não está lá.

    Existe para o fragmento que recompõe o cartão quando a forma da ordem muda (030, FR-413): o que
    precisa ser relido é o que está **digitado agora**, e não o que está gravado — a pessoa está
    decidindo sobre o preenchimento em curso, e recompor sobre o banco apagaria tudo o que ela
    escreveu desde a última gravação.

    Lê pelo caminho público do passo inteiro, `_marcos`, e não por uma segunda leitura própria:
    duas leituras do mesmo formulário divergiriam no primeiro campo novo.
    """
    for posicao, marco in zip(
        _indices(dados, f"marco-{indice}"), _marcos(dados, f"marco-{indice}"), strict=True
    ):
        if str(posicao) == str(sub):
            return marco
    return None


def marcos_do_formulario(dados, indice):
    """Todos os marcos do Perfil `indice`, lidos do formulário: `[(sub, marco)]`, na ordem da tela.

    A prévia da classificação (094) mostra a jornada do Perfil inteiro, e não só do marco simulado:
    os outros marcos entram como contexto, com o que está **digitado** neles agora. Lê pelo mesmo
    caminho de `marco_do_formulario`, e pela mesma razão — duas leituras do mesmo formulário
    divergiriam no primeiro campo novo.
    """
    return [
        (str(posicao), marco)
        for posicao, marco in zip(
            _indices(dados, f"marco-{indice}"), _marcos(dados, f"marco-{indice}"), strict=True
        )
    ]


def blocos_opcionais_do_marco(marco):
    """Janela recursal, método do sorteio e regra de corte — do contrato para a tela.

    Existe porque a reexibição depois de uma recusa os perdia. `_reexibir_marco` montava o marco
    digitado com identidade, Etapas, arredondamento e critérios, e **não** com estes três: quem
    declarava um corte, errava outro campo e recebia a recusa via o corte sumir da tela — e o
    salvamento seguinte gravava o Edital sem ele, sem que nada avisasse. É a mesma classe de perda
    que `_marco_persistido` nomeia três vezes, num quarto caminho.

    O mapeamento é o do persistido, e por isso mora aqui em vez de na view: são as mesmas chaves,
    e duas cópias divergiriam na primeira que mudasse.
    """
    janela = marco.get("appealWindow") or {}
    return {
        "appealDeclaration": _declaracao_do_marco(marco.get("appealWindow")),
        "appealDurationDays": janela.get("durationDays") or "",
        "appealUnit": janela.get("unit") or "DIAS_CORRIDOS",
        **_metodo_para_exibicao(marco.get("drawMethod")),
        **_corte_para_exibicao(marco.get("cutRule")),
    }


def _declaracao_do_marco(janela):
    """Qual das duas respostas a tela deve reexibir marcada — ou nenhuma (209, FR-11301).

    **Vazio é "ainda não respondido", e não negativa.** O rascunho guarda `{}` quando nada foi
    respondido — o campo tem `default=dict` —, e ler isso como "não cabe recurso" faria a tela
    inventar norma que ninguém escreveu, e gravá-la no salvamento seguinte. O mesmo vale para o
    objeto sem `admits`: sem a resposta, nenhum rádio vem marcado.
    """
    if not isinstance(janela, dict) or not isinstance(janela.get("admits"), bool):
        return SEM_RESPOSTA
    return ADMITE if janela["admits"] else NAO_ADMITE


def ler_identificacao(dados):
    """Título e descrição; número e ano continuam sendo da criação do Edital."""
    return {"title": _texto(dados, "title"), "description": _texto(dados, "description")}


TOKENS_DA_AMPLA = ("AMPLA", "AC")


def sequencia_do_formulario(texto, fim, modalidades, apontada):
    """A sequência de convocação digitada, na forma publicada (184, FR-8627, UX-1084).

    Uma posição por linha, com o código da Modalidade, como o Edital a escreve; `AMPLA` ou `AC` — e
    o código da Modalidade apontada como ampla — é a linha geral, `None`. O número antes do código
    («1ª AC») é aceito e ignorado. **O código desconhecido viaja como foi digitado**: a publicação o
    recusa nomeando a posição, e descartá-lo aqui publicaria outra sequência, sem aviso.
    """
    linhas = [linha for linha in (texto or "").splitlines() if linha.strip()]
    if not linhas and not (fim or "").strip():
        return None
    por_codigo = {
        str(m.get("code") or "").strip().upper(): str(m.get("id"))
        for m in modalidades
        if m.get("id") and str(m.get("code") or "").strip()
    }
    apontada = str(apontada or "")
    posicoes = []
    for linha in linhas:
        token = re.sub(r"^\s*\d+\s*[ªº°.)\-–]?\s*", "", linha).strip().upper()
        identidade = por_codigo.get(token)
        if token in TOKENS_DA_AMPLA and identidade is None or (apontada and identidade == apontada):
            posicoes.append(None)
        else:
            posicoes.append(identidade or token)
    return {"positions": posicoes, "endRule": (fim or "").strip() or None}


def texto_da_sequencia(sequencia, modalidades):
    """A sequência gravada de volta em códigos, uma posição por linha, para o cartão."""
    if not isinstance(sequencia, dict):
        return ""
    codigos = {str(m.get("id")): m.get("code") or "" for m in modalidades if m.get("id")}
    return "\n".join(
        "AMPLA" if posicao is None else codigos.get(str(posicao), str(posicao))
        for posicao in sequencia.get("positions") or []
    )


def ler_perfis(dados):
    perfis = []
    for indice in _indices(dados, "perfil"):
        base = f"perfil-{indice}"
        reserva = _texto(dados, f"{base}-reserveType") or "NONE"
        modalidades_do_perfil = _modalidades(dados, f"modalidade-{indice}")
        perfis.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "code": _texto(dados, f"{base}-code"),
                "name": _texto(dados, f"{base}-name"),
                "description": _texto(dados, f"{base}-description"),
                "requirements": [
                    linha.strip()
                    for linha in _texto(dados, f"{base}-requirements").splitlines()
                    if linha.strip()
                ],
                "immediateVacancies": _inteiro(dados, f"{base}-immediateVacancies"),
                # Qual das Modalidades é a ampla concorrência (014, D-014, FR-231). Vazio significa
                # que o Perfil não declara nenhuma, que é o formato em que ela existe só como a
                # linha geral do quadro.
                "generalCompetitionModalityId": _texto(
                    dados, f"{base}-generalCompetitionModalityId"
                )
                or None,
                # A reversão declarada (016, D-007). Objeto quando há gatilho, `None` quando não —
                # nunca objeto pela metade, que a publicação recusaria nomeando o Perfil.
                "vacancyReversion": (
                    {"kind": especie}
                    if (especie := _texto(dados, f"{base}-vacancyReversion"))
                    else None
                ),
                # Como este Perfil comunica a convocação (019, D-009). Vazio significa que o Edital
                # **não declarou forma** — e não que convoca por publicação: as duas formas da
                # amostra são normais, e a `019` recusa convocar sem declaração em vez de escolher.
                "callForm": _texto(dados, f"{base}-callForm") or None,
                # Como a pessoa convocada atende (217). O Evento só acompanha as duas respostas que
                # atendem fora do portal: escolhida outra, o campo some da tela e o valor não fica.
                "callAttendance": _texto(dados, f"{base}-callAttendance") or None,
                "callAttendanceEventId": (
                    _texto(dados, f"{base}-callAttendanceEventId") or None
                    if _texto(dados, f"{base}-callAttendance") in ATENDEM_FORA_DO_PORTAL
                    else None
                ),
                "reserveType": reserva,
                # **O número não se lê do formulário** (162, FR-6931): o limitado o tira do corte
                # do marco que convoca. Um campo antigo em cache que ainda o envie não grava nada.
                "reserveLimit": None,
                "locality": _texto(dados, f"{base}-locality"),
                "duties": _texto(dados, f"{base}-duties"),
                "workload": _texto(dados, f"{base}-workload"),
                "compensation": _texto(dados, f"{base}-compensation"),
                # As linhas de modalidade são indexadas dentro do índice do Perfil, e não
                # renumeradas: `modalidade-3-…` pertence ao Perfil cujo prefixo é `perfil-3`.
                "competitionModalities": modalidades_do_perfil,
                # A sequência de convocação (184), lida em códigos e gravada em identidades. Na
                # mesma travessia 1 das demais: sem ela, a gravação da etapa seguinte a apagaria.
                "convocationSequence": sequencia_do_formulario(
                    dados.get(f"{base}-convocationSequence", ""),
                    _texto(dados, f"{base}-convocationSequenceEnd"),
                    modalidades_do_perfil,
                    _texto(dados, f"{base}-generalCompetitionModalityId"),
                ),
                # Pelo mesmo esquema de prefixo composto: `marco-3-…` pertence ao `perfil-3`.
                "declaredFacts": _fatos(dados, f"fato-{indice}"),
                "classificationMilestones": _marcos_do_perfil(dados, indice),
                # Travessia 1 de 4. As outras três são `perfis_persistidos`, `perfis_do_edital` e
                # a recriação em `draft.replace_draft`: `replace_draft` apaga e recria tudo, e uma
                # coleção do Perfil que falte em qualquer uma delas **some** na gravação da etapa
                # seguinte, sem erro nenhum (025, R-009).
                "vacancyTable": _linhas(dados, f"linha-{indice}"),
            }
        )
    return perfis


def _marcos_do_perfil(dados, indice):
    """Os marcos que viajam com o Perfil nesta etapa — quase sempre nenhum.

    A etapa Perfis não desenha marco: eles são da Classificação, e a gravação os **preserva** do
    que está gravado (`PRESERVADO_DA_ETAPA`). A exceção é o Perfil criado por duplicação e ainda não
    gravado (043, R-003): ele não tem par gravado de onde preservar, e leva os marcos da origem num
    campo oculto, na forma do contrato. `_preservando` deixa atravessar o que Perfil novo traz, e é
    por isso que a gravação não precisou mudar.

    **É a quinta travessia dos marcos**, ao lado das quatro que a `025` nomeou (R-009). Como elas,
    a que faltar apaga em silêncio — e esta faltaria na recusa, que devolve o digitado.

    **O campo diz também quais marcos têm identidade derivada**, e a leitura a deriva de novo do
    Código e da denominação **digitados agora**: quem corrige o Código da cópia no cartão antes de
    gravar publicaria, sem isso, o marco com o Código de antes da correção (FR-644).
    """
    bruto = _texto(dados, f"perfil-{indice}-marcosEmTransito")
    if not bruto:
        return _marcos(dados, f"marco-{indice}")
    try:
        transito = json.loads(bruto)
        marcos, derivados = transito["marcos"], transito["derivados"]
        legivel = (
            isinstance(marcos, list)
            and all(isinstance(marco, dict) for marco in marcos)
            and isinstance(derivados, list)
            and len(derivados) == len(marcos)
            and all(isinstance(par, list) and len(par) == 2 for par in derivados)
        )
    except (json.JSONDecodeError, TypeError, KeyError):
        legivel = False
    if not legivel:
        raise ValueError(
            "Os marcos de classificação que este Perfil trouxe da duplicação não puderam ser "
            "lidos. Remova este Perfil e duplique a origem de novo."
        )
    return duplicacao.rederivar(
        marcos,
        [(bool(codigo), bool(nome)) for codigo, nome in derivados],
        codigo=_texto(dados, f"perfil-{indice}-code"),
        nome=_texto(dados, f"perfil-{indice}-name"),
    )


def ler_eventos(dados):
    """A ordem é dado enviado, e não a posição de leitura das linhas.

    `_indices` devolve os índices **ordenados numericamente**, de modo que a posição da linha no
    documento é descartada antes de chegar aqui: mover a linha na tela, sozinho, não mudaria nada, e
    o defeito seria silencioso — a tela mostraria a ordem nova e o banco guardaria a antiga. Por
    isso cada linha carrega o próprio `order`, que os botões de subir e descer atualizam.

    A renumeração final é do servidor: o que vem do formulário estabelece a **sequência**, e não os
    números, que precisam ser 1..n sem buraco por causa da unicidade de `(cronograma, order)`.
    """
    eventos = []
    for indice in _indices(dados, "evento"):
        base = f"evento-{indice}"
        eventos.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "type": _texto(dados, f"{base}-type"),
                "description": _texto(dados, f"{base}-description"),
                "startAt": _instante(dados, f"{base}-startAt"),
                "endAt": _instante(dados, f"{base}-endAt"),
                "order": _inteiro(dados, f"{base}-order", 0),
                # Onde o evento acontece (021, D-008). Vazio significa "não declarado", e é o que
                # a tela desenha por padrão: nenhum valor institucional se aplica sozinho.
                "location": _texto(dados, f"{base}-location"),
                # A visibilidade no PDF (144, D-007): o campo oculto que o olho alterna. Só
                # `"false"` oculta; ausente — o rascunho local guardado antes do campo existir, o
                # formulário montado à mão — é exibido, que é o que a pessoa via.
                "shownInPdf": _texto(dados, f"{base}-shownInPdf") != "false",
            }
        )
    return _renumerar(eventos)


def _renumerar(itens):
    """A sequência vem do formulário; os números, do servidor.

    A unicidade de `(edital, order)` não admite buraco nem repetição, e o formulário pode chegar
    com as duas coisas — uma remoção deixa buraco, e um navegador sem JavaScript manda tudo igual.
    A ordenação é estável, então nesse último caso a ordem de leitura prevalece, que é o
    comportamento anterior.
    """
    itens.sort(key=lambda item: item["order"])
    for ordem, item in enumerate(itens, 1):
        item["order"] = ordem
    return itens


def _criterios_de_avaliacao(dados, indice):
    """O barema de uma Etapa, na ordem em que a pessoa o deixou (146, FR-5206).

    `criterio-etapa-<i>-<n>-…`, e não `etapa-<i>-criterio-<n>-…`: `_indices` casa todo campo que
    comece por `etapa-` e termine em `-id`, e `etapa-0-criterio-1-id` criaria uma Etapa espúria de
    índice `0-criterio-1`. O prefixo próprio separa as duas coleções, como `criterio-<perfil>-…`
    separa o desempate do marco.

    A `order` só ordena: é o campo que `ordenacao.js` reescreve ao mover, e o conteúdo publicado não
    a tem — a lista é a ordem. Linha inteiramente em branco não é critério: é o cartão que a pessoa
    acrescentou e não preencheu, e gravá-la seria recusar um critério que ninguém escreveu.
    """
    prefixo = f"criterio-etapa-{indice}"
    linhas = []
    for sub in _indices(dados, prefixo):
        base = f"{prefixo}-{sub}"
        # "A comissão atribui os pontos" descarta o que só a pontuação por unidade usa, pela régua
        # da forma da Etapa: o campo escondido continua sendo enviado (D-002, FR-5202). Sem o rádio
        # — envio montado à mão —, a escolha é a que os campos preenchidos dizem.
        modo = _texto(dados, f"{base}-modo")
        if modo not in (POR_UNIDADE, DIRETA):
            pontos = _texto(dados, f"{base}-pointsPerUnit")
            modo = POR_UNIDADE if pontos or _texto(dados, f"{base}-unitLabel") else DIRETA
        direta = modo == DIRETA
        criterio = {
            "id": _texto(dados, f"{base}-id") or str(uuid4()),
            "name": _texto(dados, f"{base}-name"),
            "description": _texto(dados, f"{base}-description"),
            "maximumScore": _decimal(dados, f"{base}-maximumScore"),
            "pointsPerUnit": None if direta else _decimal(dados, f"{base}-pointsPerUnit"),
            "unitLabel": "" if direta else _texto(dados, f"{base}-unitLabel"),
            "documentRequirementId": _texto(dados, f"{base}-documentRequirementId") or None,
            # A escolha da tela, e não campo do conteúdo (D-002): viaja com o digitado para a recusa
            # reexibir o rádio como a pessoa o deixou, e para a view recusar o "por unidade" sem
            # pontos (`_conferir_pontuacao_por_unidade`) — gravado, seria pontuação atribuída.
            "modo": modo,
        }
        preenchidos = (
            criterio["name"],
            criterio["description"],
            criterio["maximumScore"],
            criterio["pointsPerUnit"],
            criterio["unitLabel"],
            criterio["documentRequirementId"],
        )
        if not any(valor not in (None, "") for valor in preenchidos):
            continue
        linhas.append((_inteiro(dados, f"{base}-order", 0), criterio))
    # Estável: sem JavaScript as ordens chegam iguais, e vale a ordem de leitura.
    linhas.sort(key=lambda par: par[0])
    return [criterio for _, criterio in linhas]


#: As duas escolhas do rádio "Como a comissão pontua" do cartão do critério (146).
POR_UNIDADE, DIRETA = "POR_UNIDADE", "DIRETA"


def ler_etapas(dados):
    etapas = []
    for indice in _indices(dados, "etapa"):
        base = f"etapa-{indice}"
        # A forma governa quatro dos campos ao lado, e o domínio é categórico: a pontuada **proíbe**
        # os rótulos do resultado, a decisória **proíbe** as notas (012, FR-033, FR-121). A tela
        # agora esconde o que a escolha marcada torna inaplicável — mas esconder não é descartar:
        # quem digitou "Deferido" e depois marcou "Com pontuação" continua enviando o rótulo, e
        # envio forjado envia o que quiser. Quem decide o que sobrevive é aqui.
        #
        # É o mesmo lugar e a mesma razão de `_janela_recursal`, que já descarta o prazo do marco
        # que não admite recurso. Sem isto, o formulário oferecia um campo e a submissão o recusava
        # — a recusa era correta, e o convite é que não devia existir.
        #
        # `forma` continua sendo lida crua: trocá-la por um dos dois valores conhecidos faria uma
        # forma inválida virar PONTUADA em silêncio, e a validação deixaria de alcançá-la.
        decisoria = (_texto(dados, f"{base}-forma") or Forma.PONTUADA) == Forma.DECISORIA
        # O barema é da pontuada (146, FR-5204), mas a decisória **não** o descarta, ao contrário
        # das notas logo abaixo: a nota é um número que se digita de novo, e a ficha são vários
        # critérios compostos um a um. Descartá-los em silêncio por um clique no rádio errado era
        # perda que ninguém via. A ficha viaja, o domínio recusa a decisória com barema, e a tela
        # mantém a seção à vista para os critérios serem removidos ou a forma voltar a pontuada.
        # Com critérios, a máxima é a soma deles — a tela a mostra como leitura; quem a calcula é
        # aqui (FR-5203).
        criterios = _criterios_de_avaliacao(dados, indice)
        # A soma é a do domínio (`etapas.soma_das_maximas`), e não uma segunda conta da tela: a
        # máxima que se grava é a mesma que a gravação confere. Sem critério, não há soma.
        soma = soma_das_maximas({"criteria": criterios}) if criterios else None
        maxima = (
            None
            if decisoria
            else (soma if soma is not None else _decimal(dados, f"{base}-maximumScore"))
        )
        etapas.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "name": _texto(dados, f"{base}-name"),
                "order": _inteiro(dados, f"{base}-order", 0),
                "weight": _decimal(dados, f"{base}-weight"),
                # A caixa da forma escolhida (051, FR-931): a da decisória nasce marcada na Etapa
                # nova, e a da pontuada não. Sem o marcador, o envio é de antes das duas caixas.
                "eliminatory": (
                    # Na pontuada de modelo, "Elimina quem ficar abaixo da nota mínima?" (199,
                    # FR-10112): "Não" e "sem resposta" gravam o mesmo `False` da caixa
                    # desmarcada, e a diferença fica no contexto da confirmação.
                    _texto(dados, f"{base}-eliminaResposta") == "SIM"
                    if not decisoria and _texto(dados, f"{base}-{MODELO_DA_ETAPA}")
                    else _marcado(
                        dados,
                        f"{base}-eliminatoryDecisoria"
                        if decisoria and _texto(dados, f"{base}-caraterPorForma")
                        else f"{base}-eliminatory",
                    )
                ),
                "classificatory": _marcado(dados, f"{base}-classificatory"),
                "minimumScore": (None if decisoria else _decimal(dados, f"{base}-minimumScore")),
                # As duas do incremento da `012`. Vazio é "não declarado", e o assistente precisa
                # devolvê-las porque ele reenvia o rascunho inteiro a cada passo: campo que ele não
                # lê vira `null` na próxima gravação de qualquer outra Etapa (FR-007).
                "evaluationsPerRegistration": _inteiro_opcional(
                    dados, f"{base}-evaluationsPerRegistration"
                ),
                "maximumScore": maxima,
                # As três do incremento da revisão (D-008). A forma vem sempre preenchida, porque o
                # controle é um par de opções com uma marcada: `_texto` vazio só acontece em envio
                # forjado, e ali `or PONTUADA` devolve o que a ausência significa (FR-120). Os
                # rótulos vazios significam "não se aplica" e viajam como vazio até o snapshot.
                "forma": _texto(dados, f"{base}-forma") or Forma.PONTUADA,
                "rotuloFavoravel": (_texto(dados, f"{base}-rotuloFavoravel") if decisoria else ""),
                "rotuloDesfavoravel": (
                    _texto(dados, f"{base}-rotuloDesfavoravel") if decisoria else ""
                ),
                # Vazio é "não vinculada a Evento", e não Evento inexistente.
                "scheduleEventId": _texto(dados, f"{base}-scheduleEventId") or None,
                "criteria": criterios,
                "modalityCodes": _alcance(dados, base),
            }
        )
        etapas[-1].update(_efeito(dados, base, etapas[-1]))
        etapas[-1]["deliberationRule"] = _regra_de_deliberacao(dados, base, etapas[-1])
        # A admissão do vídeo (166, FR-7102): a caixa marcada é "admite"; quem recusa a admissão
        # fora da Etapa colegiada, sem alcance, sem período ou sem a chave é a publicação.
        etapas[-1]["videoOption"] = _texto(dados, f"{base}-admiteVideo") == "1"
        # Onde o grupo de prioridade se comprova (204, FR-10830). A caixa só existe num Edital com
        # grupos, e quem confere se cabe nesta Etapa é a publicação.
        etapas[-1]["provesPriorityGroup"] = _texto(dados, f"{base}-provesPriorityGroup") == "1"
        # A publicação própria (185, FR-8700, D-004). A folha esconde a opção fora da Etapa
        # decisória restrita, mas esconder não é descartar: quem marcou Sim e depois trocou a forma
        # ou o alcance continua enviando o Sim. Fora do recorte, é aqui que ele cai — e com ele os
        # Eventos vinculados, que a gravação remove (FR-8712).
        etapas[-1]["ownResultPublication"] = _texto(
            dados, f"{base}-publicaResultadoProprio"
        ) == "1" and admite_publicacao_propria(etapas[-1])
        etapas[-1][PERIODOS_DO_RESULTADO] = _periodos_do_resultado(dados, base)
        etapas[-1].update(_do_modelo(dados, base))
        etapas[-1][NOVO_EVENTO_DA_ETAPA] = _novo_evento_da_etapa(dados, base, etapas[-1])
    return _renumerar(etapas)


#: As chaves da tela que viajam na Etapa só para a gravação e a reexibição, e saem antes do
#: `replace_draft` (`com_eventos_da_publicacao_propria`), como os períodos da publicação própria.
MODELO_DA_ETAPA = "modelo"
RESPOSTAS_DO_MODELO = "respostasDoModelo"
OCULTOS_DO_MODELO = "contextosDoModelo"
NOVO_EVENTO_DA_ETAPA = "novoEventoDaEtapa"
CHAVES_DA_TELA = (
    "ownResultPeriods",
    MODELO_DA_ETAPA,
    RESPOSTAS_DO_MODELO,
    OCULTOS_DO_MODELO,
    NOVO_EVENTO_DA_ETAPA,
    "nova",
)


def _do_modelo(dados, base):
    """O modelo do cartão e o que o envio diz das decisões críticas (199, R-005, R-007).

    **Resposta é presença, e não valor.** "O mesmo efeito" vale `""`, como "sem resposta" valeria
    para `_texto`; o que distingue os dois é o campo estar no envio — o rádio desmarcado não envia
    nada. Fora do cartão de modelo nada disto é lido, e a Etapa se lê exatamente como antes.
    """
    chave = _texto(dados, f"{base}-{MODELO_DA_ETAPA}")
    if not modelos_de_etapa.modelo_da_chave(chave):
        return {MODELO_DA_ETAPA: "", RESPOSTAS_DO_MODELO: [], OCULTOS_DO_MODELO: {}}
    enviados = {
        modelos_de_etapa.ELIMINATORIA: f"{base}-eliminaResposta",
        modelos_de_etapa.EFEITO_DESFAVORAVEL: f"{base}-efeitoDesfavoravel",
        modelos_de_etapa.EFEITO_DA_AUSENCIA: f"{base}-efeitoDaAusencia",
    }
    return {
        MODELO_DA_ETAPA: chave,
        RESPOSTAS_DO_MODELO: [campo for campo, nome in enviados.items() if nome in dados],
        OCULTOS_DO_MODELO: {
            campo: _texto(dados, f"{base}-contexto-{campo}")
            for campo in modelos_de_etapa.DECISOES_CRITICAS
        },
    }


def contextos_a_gravar(etapas):
    """`{id: {"modelo", "confirmadas"}}` das Etapas de modelo deste envio (FR-10141)."""
    return {
        str(etapa["id"]): {
            "modelo": etapa[MODELO_DA_ETAPA],
            "confirmadas": modelos_de_etapa.confirmadas_na_gravacao(
                etapa, set(etapa.get(RESPOSTAS_DO_MODELO) or []), etapa.get(OCULTOS_DO_MODELO) or {}
            ),
        }
        for etapa in etapas
        if etapa.get(MODELO_DA_ETAPA)
    }


def _novo_evento_da_etapa(dados, base, etapa):
    """O "Novo Evento neste Cronograma" do Evento da Etapa (199, FR-10120, R-009).

    O seletor envia `novo`, e o Evento só nasce na gravação que dá certo
    (`com_eventos_da_publicacao_propria`). As datas inválidas se recusam aqui, como as dos papéis.
    """
    if etapa.get("scheduleEventId") != NOVO_EVENTO:
        return None
    _instante(dados, f"{base}-evento-inicio")
    _instante(dados, f"{base}-evento-fim")
    return {
        "inicio": _texto(dados, f"{base}-evento-inicio"),
        "fim": _texto(dados, f"{base}-evento-fim"),
    }


#: A escolha de cada papel da publicação própria, como o cartão da Etapa a envia (185, D-009). **Não
#: é campo do contrato**: a gravação das Etapas a transforma em marcas nos Eventos e a retira da
#: Etapa antes do `replace_draft` (`com_eventos_da_publicacao_propria`). Viaja na Etapa só para que
#: a recusa reexiba o que foi escolhido.
PERIODOS_DO_RESULTADO = "ownResultPeriods"
#: O valor da opção "Novo Evento neste Cronograma" no seletor de um papel.
NOVO_EVENTO = "novo"
#: O nome curto de cada papel no cartão (185, FR-8718). O do domínio ("Período de recurso") continua
#: no tipo e na descrição do Evento criado e no documento; no cartão, cada linha já está dentro de
#: "Publicações próprias da etapa", e o recurso é um prazo, contra a preliminar.
ROTULO_NA_TELA = {
    "CONVOCACAO": "Convocação",
    "PRELIMINAR": "Resultado preliminar",
    "RECURSO": "Prazo de recurso",
    "DEFINITIVA": "Resultado definitivo",
}


def _periodo(papel, evento, inicio, fim):
    return {
        "papel": papel,
        "rotulo": PAPEIS_DO_RESULTADO[papel],
        "rotuloNaTela": ROTULO_NA_TELA[papel],
        # O campo com que o domínio ancora a recusa do papel (`problemas_da_publicacao_propria`): a
        # âncora da tela é `etapa-<índice>-<campo>`, o `id` do seletor.
        "campo": f"stageResult/{papel}",
        # Vazio, a identidade de um Evento do Cronograma, ou `NOVO_EVENTO`.
        "evento": evento,
        # Só para `NOVO_EVENTO`: as datas do Evento que a gravação cria. As do Evento adotado são as
        # dele, e se leem no rótulo da opção.
        "inicio": inicio,
        "fim": fim,
    }


def _periodos_do_resultado(dados, base):
    """A escolha de cada papel, na ordem dos papéis. A data inválida é recusada aqui."""
    periodos = []
    for papel in PAPEIS_DO_RESULTADO:
        evento = _texto(dados, f"{base}-resultado-{papel}-evento")
        inicio = _texto(dados, f"{base}-resultado-{papel}-inicio")
        fim = _texto(dados, f"{base}-resultado-{papel}-fim")
        # Lidos só para recusar o que não é data; a gravação converte de novo, com a mesma regra.
        _instante(dados, f"{base}-resultado-{papel}-inicio")
        _instante(dados, f"{base}-resultado-{papel}-fim")
        periodos.append(_periodo(papel, evento, inicio, fim))
    return periodos


def periodos_vazios():
    """Os quatro papéis sem Evento, na ordem dos papéis: o cartão da Etapa ainda sem escolha."""
    return [_periodo(papel, "", "", "") for papel in PAPEIS_DO_RESULTADO]


def periodos_gravados(edital):
    """`{identidade da Etapa: papéis}` com os Eventos já associados, para o cartão."""
    cronograma = getattr(edital, "cronograma", None)
    if cronograma is None:
        return {}
    por_etapa = {}
    for evento in cronograma.eventos.filter(etapa_do_resultado__isnull=False):
        por_etapa.setdefault(str(evento.etapa_do_resultado_id), {})[evento.papel_no_resultado] = (
            str(evento.id)
        )
    return {
        etapa: [_periodo(papel, eventos.get(papel, ""), "", "") for papel in PAPEIS_DO_RESULTADO]
        for etapa, eventos in por_etapa.items()
    }


def _instante_do_periodo(bruto):
    return datetime.fromisoformat(bruto).replace(tzinfo=ZONA) if bruto else None


def _recusa_do_papel(mensagem, periodo, etapa):
    return DomainError(
        "invalid_stages",
        mensagem,
        422,
        campo=periodo["campo"],
        identidade=str(etapa.get("id") or ""),
    )


def _como_instante(valor):
    """O início de um Evento do conteúdo — `datetime` do gravado, texto do digitado — ou `None`."""
    if isinstance(valor, datetime):
        return valor if valor.tzinfo else valor.replace(tzinfo=ZONA)
    if isinstance(valor, str) and valor:
        try:
            instante = datetime.fromisoformat(valor)
        except ValueError:
            return None
        return instante if instante.tzinfo else instante.replace(tzinfo=ZONA)
    return None


def _na_posicao_da_data(eventos, novo):
    """O Cronograma com o Evento novo antes do primeiro que começa depois dele (185, D-014).

    A 144 decidiu que nada se reordena sem o gesto (FR-5124): os Eventos que já estavam continuam na
    ordem em que estavam, inclusive a manual. O que muda é onde o novo entra — no fim, ele publicava
    a convocação depois do resultado definitivo, porque o documento imprime pela posição.
    """
    inicio = _como_instante(novo["startAt"])
    for posicao, evento in enumerate(eventos):
        outro = _como_instante(evento.get("startAt"))
        if outro is not None and inicio is not None and outro > inicio:
            return [*eventos[:posicao], novo, *eventos[posicao:]]
    return [*eventos, novo]


#: O tipo do Evento que o cartão da Etapa cria para a execução dela (199, FR-10121).
TIPO_DO_EVENTO_DA_ETAPA = "Avaliação"


def _evento_novo_da_etapa(novo, etapa):
    nome = etapa.get("name", "")
    inicio = _instante_do_periodo(novo.get("inicio") or "")
    fim = _instante_do_periodo(novo.get("fim") or "")
    recusa = None
    if inicio is None:
        recusa = (
            f"Informe o início do novo Evento da Etapa {nome}, ou escolha um Evento que já está "
            "no Cronograma."
        )
    elif fim is not None and fim < inicio:
        recusa = f"O novo Evento da Etapa {nome} termina antes de começar."
    if recusa:
        raise DomainError(
            "invalid_stages",
            recusa,
            422,
            campo="scheduleEventId",
            identidade=str(etapa.get("id") or ""),
        )
    return {
        "id": str(uuid4()),
        "type": TIPO_DO_EVENTO_DA_ETAPA,
        "description": f"{TIPO_DO_EVENTO_DA_ETAPA} — {nome}".strip(" —"),
        "startAt": inicio,
        "endAt": fim,
        "order": 0,
        "status": EventoCronograma.Status.PLANEJADO,
        "isRegistrationPeriod": False,
        "location": "",
        "shownInPdf": True,
        "stageResult": None,
    }


def com_eventos_da_publicacao_propria(etapas, eventos, *, nomes_anteriores=None):
    """As Etapas sem as escolhas, o Cronograma com as marcas, e os Eventos desvinculados (185).

    É a gravação das Etapas escrevendo em duas coleções, como a de Inscrição já faz com o período de
    inscrições. **Quem escolhe o Evento é quem elabora** (D-009), e a marca continua morando nele
    (D-001):

    - o Evento escolhido para um papel recebe a marca da Etapa e do papel; tipo, descrição, datas,
      local, visibilidade e posição ficam como estão — as datas se editam no Cronograma;
    - "Novo Evento" cria o Evento com tipo e descrição compostos pelo papel e pelo nome da Etapa, na
      posição da data dele (D-014);
    - o papel sem escolha fica sem Evento, e o rascunho grava (D-015);
    - **todo Evento que perdeu a marca continua no Cronograma** (D-010): a Etapa com Não, a que saiu
      do formulário, a que deixou de ser admitida e o papel que trocou de Evento só desvinculam. A
      terceira coleção devolvida os nomeia, para a tela dizer o que ficou sem vínculo.

    A descrição que o GPS compôs com o nome anterior da Etapa acompanha o nome novo; qualquer outra
    fica como está — inclusive a do Evento adotado, que é de quem o cadastrou.

    Não altera as listas recebidas: a recusa ainda precisa reexibir o que foi escolhido.
    """
    nomes_anteriores = nomes_anteriores or {}
    por_id = {str(evento.get("id")): evento for evento in eventos}
    escolhidos, novos, limpas = {}, [], []
    for etapa in etapas:
        limpa = {chave: valor for chave, valor in etapa.items() if chave not in CHAVES_DA_TELA}
        limpas.append(limpa)
        novo_da_etapa = etapa.get(NOVO_EVENTO_DA_ETAPA)
        if etapa.get("scheduleEventId") == NOVO_EVENTO:
            # O Evento da execução (199, R-009): o mesmo mecanismo dos papéis, com o tipo da
            # avaliação. A identidade nova vai para a Etapa, e é ela que a tela seguinte mostra
            # selecionada — o que impede a segunda criação (FR-10145).
            evento = _evento_novo_da_etapa(novo_da_etapa or {}, etapa)
            novos.append(evento)
            limpa["scheduleEventId"] = evento["id"]
        if etapa.get("ownResultPublication") is not True:
            continue
        etapa_id, nome = str(etapa["id"]), etapa.get("name", "")
        for periodo in etapa.get(PERIODOS_DO_RESULTADO) or []:
            escolha, rotulo = periodo.get("evento") or "", periodo["rotulo"]
            if not escolha:
                continue
            if escolha == NOVO_EVENTO:
                inicio = _instante_do_periodo(periodo["inicio"])
                fim = _instante_do_periodo(periodo["fim"])
                if inicio is None:
                    raise _recusa_do_papel(
                        f"Informe o início do novo Evento de «{rotulo}» da Etapa {nome}, ou "
                        "escolha um Evento que já está no Cronograma.",
                        periodo,
                        etapa,
                    )
                if fim is not None and fim < inicio:
                    raise _recusa_do_papel(
                        f"O novo Evento de «{rotulo}» da Etapa {nome} termina antes de começar.",
                        periodo,
                        etapa,
                    )
                novos.append(
                    {
                        "id": str(uuid4()),
                        "type": rotulo,
                        "description": f"{rotulo} — {nome}".strip(" —"),
                        "startAt": inicio,
                        "endAt": fim,
                        "order": 0,
                        "status": EventoCronograma.Status.PLANEJADO,
                        "isRegistrationPeriod": False,
                        "location": "",
                        "shownInPdf": True,
                        "stageResult": {"stageId": etapa_id, "role": periodo["papel"]},
                    }
                )
                continue
            # O seletor não é fronteira: um POST forjado traria qualquer identidade.
            if escolha not in por_id:
                raise _recusa_do_papel(
                    f"O Evento escolhido para «{rotulo}» da Etapa {nome} não está no Cronograma "
                    "deste Edital.",
                    periodo,
                    etapa,
                )
            # O cancelado sai das opções; o que já cumpria este papel continua aceito, para que o
            # rascunho anterior ao cancelamento ainda grave (D-016).
            if por_id[escolha].get("status") == EventoCronograma.Status.CANCELADO and (
                por_id[escolha].get("stageResult") or {}
            ) != {"stageId": etapa_id, "role": periodo["papel"]}:
                raise _recusa_do_papel(
                    f"O Evento «{por_id[escolha].get('description') or ''}» está cancelado e não "
                    f"pode ser {PAPEL_COM_ARTIGO[periodo['papel']]} da Etapa {nome}.",
                    periodo,
                    etapa,
                )
            if escolha in escolhidos:
                outra_etapa, outro_papel = escolhidos[escolha]
                raise _recusa_do_papel(
                    f"O Evento «{por_id[escolha].get('description') or ''}» já foi escolhido para "
                    f"«{PAPEIS_DO_RESULTADO[outro_papel]}»"
                    + ("" if outra_etapa == etapa_id else " de outra Etapa")
                    + ". Um Evento cumpre um papel só: escolha outro, ou crie um novo.",
                    periodo,
                    etapa,
                )
            escolhidos[escolha] = (etapa_id, periodo["papel"])
    nomes = {str(etapa["id"]): etapa.get("name", "") for etapa in limpas}
    # O Evento da execução que o GPS compôs acompanha o nome da Etapa (199, FR-10124), pela regra
    # dos papéis: só a descrição que é exatamente a composta com o nome anterior.
    execucao = {
        str(etapa["scheduleEventId"]): str(etapa["id"])
        for etapa in limpas
        if etapa.get("scheduleEventId")
    }
    cronograma, desvinculados = [], []
    for evento in eventos:
        dono = execucao.get(str(evento.get("id")))
        anterior = nomes_anteriores.get(dono) if dono else None
        if anterior is not None and evento.get("description") == (
            f"{TIPO_DO_EVENTO_DA_ETAPA} — {anterior}"
        ):
            evento = {
                **evento,
                "description": f"{TIPO_DO_EVENTO_DA_ETAPA} — {nomes.get(dono, '')}".strip(" —"),
            }
        antes = evento.get("stageResult") or None
        marca = escolhidos.get(str(evento.get("id")))
        depois = {"stageId": marca[0], "role": marca[1]} if marca else None
        descricao = evento.get("description")
        if antes and depois and str(antes.get("stageId")) == depois["stageId"]:
            rotulo = PAPEIS_DO_RESULTADO.get(antes.get("role"), "")
            anterior = nomes_anteriores.get(depois["stageId"])
            composta = f"{rotulo} — {anterior}"
            if anterior is not None and descricao == composta and antes.get("role") == marca[1]:
                descricao = f"{rotulo} — {nomes.get(depois['stageId'], '')}".strip(" —")
        if antes and not depois:
            desvinculados.append(evento.get("description") or evento.get("type") or "")
        cronograma.append({**evento, "description": descricao, "stageResult": depois})
    for novo in novos:
        cronograma = _na_posicao_da_data(cronograma, novo)
    for ordem, evento in enumerate(cronograma, 1):
        evento["order"] = ordem
    return limpas, cronograma, desvinculados


def opcoes_dos_papeis(etapas, eventos):
    """As Etapas com as opções de cada papel da publicação própria (185, FR-8711, D-016).

    Em ordem cronológica, porque escolher um papel é procurar uma data. Saem o período de
    inscrições, o Evento de execução de qualquer Etapa, o Evento escolhido para outra Etapa e o
    cancelado — cada um já cumpre outra função, e a gravação os recusa do mesmo jeito. O Evento já
    escolhido para **este** papel fica sempre, para a tela mostrar o que está gravado. Os escolhidos
    para outro papel da mesma Etapa também ficam: trocar dois papéis de lugar é uma gravação só, e a
    repetição é recusada ao lado do seletor.
    """
    execucoes = {
        str(etapa.get("scheduleEventId")) for etapa in etapas if etapa.get("scheduleEventId")
    }
    dono = {
        str(periodo.get("evento")): str(etapa.get("id"))
        for etapa in etapas
        if etapa.get("ownResultPublication")
        for periodo in etapa.get(PERIODOS_DO_RESULTADO) or []
        if periodo.get("evento") and periodo.get("evento") != NOVO_EVENTO
    }
    cronologicos = sorted(eventos, key=lambda evento: (evento["startAt"], evento["order"]))
    resultado = []
    for etapa in etapas:
        etapa_id = str(etapa.get("id"))
        periodos = []
        for periodo in etapa.get(PERIODOS_DO_RESULTADO) or periodos_vazios():
            escolhido = periodo.get("evento") or ""
            opcoes = [
                {
                    "id": evento["id"],
                    "rotulo": evento.get("rotuloComPeriodo") or evento["rotulo"],
                    "descricao": evento.get("description") or "",
                }
                for evento in cronologicos
                if evento["id"] == escolhido
                or not (
                    evento.get("isRegistrationPeriod")
                    or evento["id"] in execucoes
                    or evento.get("cancelado")
                    or dono.get(evento["id"], etapa_id) != etapa_id
                )
            ]
            periodos.append({**periodo, "opcoes": opcoes})
        resultado.append({**etapa, PERIODOS_DO_RESULTADO: periodos})
    return resultado


def _regra_de_deliberacao(dados, base, etapa):
    """A regra enviada (165, UX-750), na grafia publicada; `None` fora da Etapa colegiada.

    **Lida só na decisória com mais de uma avaliação**, pela razão do efeito: sem `:has`, o grupo
    aparece sempre, e uma opção esquecida ali não pode declarar regra onde ela não vale.
    """
    if not deliberacao.decisoria_com_varias(etapa):
        return None
    return _texto(dados, f"{base}-regraDeDeliberacao") or None


#: As duas opções do alcance na composição (163, UX-730).
ALCANCE_TODAS = "TODAS"
ALCANCE_RESTRITA = "RESTRITA"


def _efeito(dados, base, etapa):
    """Os dois efeitos do desfecho enviados (164, UX-740, UX-741), na grafia publicada.

    **Lidos só na Etapa restrita e eliminatória**, pela razão das marcas do alcance: sem JavaScript
    o grupo aparece sempre, e uma opção esquecida ali não pode declarar efeito numa Etapa que não o
    tem. Nas demais, `None` — "não declarado" —, que a publicação grava `null`.
    """
    if etapa.get("modalityCodes") is None or not etapa.get("eliminatory"):
        return {"unfavorableOutcomeEffect": None, "absenceEffect": None}
    return {
        "unfavorableOutcomeEffect": _texto(dados, f"{base}-efeitoDesfavoravel") or None,
        "absenceEffect": _texto(dados, f"{base}-efeitoDaAusencia") or None,
    }


def _alcance(dados, base):
    """O alcance enviado: `None` com "Todas as inscrições", a lista marcada com a outra opção.

    **As marcas são ignoradas quando a opção é "todas"**, e é deliberado: sem JavaScript a lista
    aparece sempre (UX-730), e uma marca esquecida ali não pode restringir a Etapa às escondidas.
    Com "só estas" e nada marcado, a lista vazia segue para `validate_stage`, que a recusa com a
    mensagem que diz como corrigir (FR-6962).
    """
    if _texto(dados, f"{base}-alcance") != ALCANCE_RESTRITA:
        return None
    return [codigo for codigo in dados.getlist(f"{base}-modalityCodes") if codigo.strip()]


def _modalidade_para_o_formulario(modalidade):
    regra = getattr(modalidade, "regra_normativa", None)
    return {
        "id": str(modalidade.id),
        "code": modalidade.code,
        "name": modalidade.name,
        "description": modalidade.description,
        # A linha carrega os dois identificadores. O da Regra existe mesmo quando ela ainda não
        # existe: a linha nova precisa nascer com identidade, ou não há o que preservar.
        "ruleId": str(regra.id) if regra else str(uuid4()),
        "foundation": regra.foundation if regra else "",
        "version": regra.version if regra else "",
        "percentage": "" if regra is None or regra.percentage is None else f"{regra.percentage:f}",
        "rounding": arredondamento_para_o_formulario(regra.rounding if regra else {}),
    }


def ler_secoes(dados):
    """Só as textuais, e só as que têm texto.

    Desde a `054` o catálogo não tem redação padrão (FR-983): ausência de linha é seção vazia, e o
    campo apagado é a seção esvaziada — `replace_draft` apaga a linha que não é reenviada. Gravar a
    vazia criaria linha para seção que ninguém escreveu, e duas grafias do mesmo fato.

    O texto é gravado sem espaço nas bordas: um `\\r\\n` que o navegador acrescenta não é edição.
    """
    editadas = []
    for chave in sorted(secoes.CHAVES_TEXTUAIS):
        digitado = _texto(dados, f"secao-{chave}")
        if digitado:
            editadas.append({"key": chave, "content": digitado})
    return editadas


def ler_validade(dados):
    """A regra de validade dos quatro campos da seção "Prazo de validade" (187, UX-1100).

    **"Não estruturada" ignora os outros três**, de propósito: sem o script que os esconde, eles
    aparecem sempre, e o que vier deles com a forma "não estruturada" não é declaração de ninguém.
    O número que não é número chega como texto, e é o comando que o recusa com o campo — a regra
    mora no comando, e não aqui (T-002).
    """
    forma = _texto(dados, "validade-forma")
    if forma not in regra_da_validade.MARCOS:
        return None
    bruto = _texto(dados, "validade-quantidade")
    try:
        quantidade = int(bruto)
    except ValueError:
        quantidade = bruto or None
    return regra_da_validade.montar(
        marco=forma,
        quantidade=quantidade,
        unidade=_texto(dados, "validade-unidade") or None,
        prorrogacao=_texto(dados, "validade-prorrogacao") or None,
    )


def validade_para_o_formulario(regra):
    """Os valores que os campos da validade mostram, e as opções de cada um (187, UX-1100)."""
    regra = regra if isinstance(regra, dict) else None
    duracao = (regra or {}).get("duration") or {}
    return {
        "forma": (regra or {}).get("anchor") or "",
        "quantidade": "" if duracao.get("amount") is None else str(duracao.get("amount")),
        "unidade": duracao.get("unit") or regra_da_validade.ANOS,
        "prorrogacao": (regra or {}).get("extension") or "",
        "estruturada": regra is not None,
        "previa": pdf.clausula_da_validade(regra) if regra is not None else None,
        "formas": (("", "Não estruturada — o Edital trata da validade só no texto abaixo"),)
        + tuple(regra_da_validade.ROTULO_DO_MARCO.items()),
        "unidades": ((regra_da_validade.MESES, "meses"), (regra_da_validade.ANOS, "anos")),
        "prorrogacoes": tuple(regra_da_validade.ROTULO_DA_PRORROGACAO.items()),
    }


def secoes_do_edital(edital, snapshot=None):
    """O catálogo inteiro, na ordem, com o texto de cada seção textual e o número no documento.

    As geradas aparecem para que quem elabora veja a estrutura do documento — e leia, ao lado de
    cada uma, de que dado ela vem. Elas não têm campo de texto: o conteúdo se corrige no dado que
    o origina.

    **O número é o que o documento imprimirá** (054, FR-985), da mesma regra que o compositor usa
    (`pdf.numeracao`), sobre o conteúdo gravado: `None` para a seção que não sai, `0` para o
    preâmbulo. A `norma` é o que o documento acrescentará à seção — a frase do teto, a declaração
    do Requerimento (UX-132) —, para quem elabora não a repetir. Sem `snapshot`, nenhum dos dois é
    calculado, e a tela cai no que o script da etapa refaz.
    """
    redigidas = {item.key: item.content for item in edital.secoes.all()}
    numeros = pdf.numeracao(snapshot) if snapshot is not None else {}
    grupos = _grupos_sem_principal(snapshot)
    etapas = _numeros_das_etapas(snapshot)
    sai_sem_texto = _principais_que_saem_sem_texto(snapshot)
    no_corpo = (
        pdf._apresentacao().membros_no_corpo(snapshot) if numeracao_apresentada(snapshot) else {}
    )
    return [
        {
            "key": secao.key,
            "title": secao.title,
            "order": secao.order,
            "gerada": secao.gerada,
            "source": secao.source,
            "origem": ORIGEM.get(secao.source, (secao.source, ""))[0],
            "etapa_da_origem": ORIGEM.get(secao.source, ("", ""))[1],
            "content": redigidas.get(secao.key, ""),
            "numero": numeros.get(secao.key),
            "rotulo_do_numero": (
                ""
                if secao.key in no_corpo
                else etapas.get(secao.key) or rotulo_do_numero(numeros.get(secao.key))
            ),
            # O membro sozinho na seção sai como o corpo dela, sem subtítulo (069): a legenda
            # diz isso, em vez de um "3. Público-alvo" que o documento não imprime.
            "estado_apresentado": (
                f" (sai como o texto de {no_corpo[secao.key]})" if secao.key in no_corpo else ""
            ),
            "grupo": grupos.get(secao.key, ""),
            "sai_sem_texto": secao.key in sai_sem_texto,
            "norma": pdf.norma_acrescentada(secao.key, snapshot) if snapshot is not None else [],
            "preambulo": secao.key == pdf.SECAO_DE_PREAMBULO,
        }
        for secao in secoes.CATALOGO
    ]


def rotulo_do_numero(numero):
    """O número como a legenda o imprime: "3. " para a seção, "3.1 " para a subseção (069, R-003).

    Igual ao documento: a seção leva ponto depois do número, e a subseção não. Vazio para a seção
    que não sai e para o preâmbulo.
    """
    if not numero:
        return ""
    return f"{numero} " if "." in str(numero) else f"{numero}. "


def numeracao_apresentada(snapshot):
    """O documento deste conteúdo sai por perguntas? Então o número vem do servidor (069, R-003).

    Na apresentação por perguntas, as seções se reúnem e o número não é a contagem das que saem: o
    script da etapa, que recontava, passa a ler o número que o servidor calculou.
    """
    return snapshot is not None and pdf.por_perguntas(snapshot)


def _grupos_sem_principal(snapshot):
    """`{chave: "3. Quem pode se inscrever?"}` para o primeiro membro de cada seção reunida sem
    texto próprio (069, FR-1368): a etapa Conteúdo mostra o título da pergunta antes da subseção
    3.1, que sem ele apareceria sozinha."""
    if not numeracao_apresentada(snapshot):
        return {}
    grupos = {}
    for secao in pdf._apresentacao().plano(snapshot).secoes:
        if secao.entrada.principal is not None:
            continue
        # O primeiro membro do catálogo, tenha ele texto ou não: a seção pode sair só pelo que o
        # sistema gera nela (os requisitos dos Perfis), e o campo vazio ainda é onde o texto entra.
        if secao.entrada.membros:
            grupos[secao.entrada.membros[0]] = secao.rotulo
    return grupos


def _principais_que_saem_sem_texto(snapshot):
    """As chaves principais cuja pergunta sai mesmo sem o texto delas (069, FR-1369).

    "Como se inscrever?" sai pelo período de inscrições, "Como recorrer?" pelo recurso dos marcos:
    a etapa Conteúdo diz que a seção sai — como diz da seção com norma acrescentada (054, UX-132) —,
    e não "vazia — não sai no documento", que seria falso.
    """
    if not numeracao_apresentada(snapshot):
        return set()
    return {
        secao.entrada.principal
        for secao in pdf._apresentacao().plano(snapshot).secoes
        if secao.entrada.principal
        # O lembrete do Requerimento não conta: o plano só o imprime quando a seção existe por
        # outra razão, e com ele só, esvaziar a principal tira a seção do documento.
        and any(
            parte.chave != secao.entrada.principal
            and parte.lugar != secoes.LEMBRETE_DO_REQUERIMENTO
            for parte in secao.partes
        )
    }


def _numeros_das_etapas(snapshot):
    """Na apresentação por perguntas a legenda das Etapas diz os números delas: "8.3 a 8.4 " (069).

    "8. Etapas de avaliação" diria um item 8 que o documento dá à seleção inteira.
    """
    if not numeracao_apresentada(snapshot):
        return {}
    faixa = pdf._apresentacao().faixa_das_etapas(snapshot)
    return {secoes.CHAVE_DAS_ETAPAS: f"{faixa} "} if faixa else {}


# Como cada origem é lida por quem elabora, e onde ela se edita. A chave é a coleção do snapshot,
# e o valor liga o vocabulário do conteúdo publicado ao do assistente — que é o que permite
# oferecer, ao lado de uma seção gerada, o caminho para o dado que a origina.
# As cinco origens que o catálogo de seções gera. Faltavam duas, e a ausência não era silenciosa:
# a seção caía no token inglês — "Composta automaticamente a partir de attachments" — e perdia o
# link para a etapa que a origina, que é o segundo elemento de cada par.
ORIGEM = {
    "profiles": ("Perfis de Vaga", "perfis"),
    "schedule": ("Cronograma", "cronograma"),
    "stages": ("Etapas de Avaliação", "etapas"),
    "documentRequirements": ("Documentos Exigidos", "inscricao"),
    "attachments": ("Anexos do Edital", "anexos"),
}


def secoes_persistidas(edital):
    """Seções textuais já editadas, no formato do command — para preservá-las ao salvar outra
    etapa. Ausência de linha significa seção vazia desde a `054` (FR-982)."""
    return [{"key": item.key, "content": item.content} for item in edital.secoes.all()]


def _perfil_para_o_cadastro(perfil):
    """O mínimo do conteúdo que a derivação do cadastro lê, montado das linhas já pré-carregadas.

    Na forma de `edital_snapshot`, e sem chamá-lo: compô-lo inteiro custaria as consultas de todas
    as coleções do Edital para ler três coisas do Perfil. As linhas do quadro saem na ordem dele.
    """
    return {
        "immediateVacancies": perfil.immediate_vacancies,
        "reserveType": "LIMITED",
        "reserveLimit": None,
        "competitionModalities": [
            {"id": str(m.id), "code": m.code, "name": m.name} for m in perfil.modalidades.all()
        ],
        "vacancyTable": [
            {
                "id": str(linha.id),
                "modalityId": str(linha.modalidade_id) if linha.modalidade_id else None,
                "immediateVacancies": linha.vagas_imediatas,
            }
            for linha in sorted(
                perfil.quadro_de_vagas.all(), key=lambda item: (item.ordem, str(item.id))
            )
        ],
        "classificationMilestones": [
            {
                "id": str(marco.id),
                "name": marco.name,
                "stages": [str(etapa) for etapa in marco.etapas or []],
                "cutRule": marco.regra_de_corte,
            }
            for marco in perfil.marcos.all()
        ],
    }


def cadastro_para_o_cartao(perfil_do_conteudo):
    """A nota e o resumo da opção limitada no cartão do Perfil (162, FR-6932, contrato P).

    Calculados sobre o corte **salvo**, qualquer que seja a espécie marcada agora: quem troca para
    limitado lê, na mesma hora, o número que o corte já declarado produziria.
    """
    cadastro = cadastro_de_reserva.do_perfil({**perfil_do_conteudo, "reserveLimit": None})
    marco = cadastro.marco_que_convoca
    if not cadastro.por_lista:
        return {"frase": "", "listas": [], "resumo": cadastro.resumo_limitado()}
    nome = cadastro_de_reserva.nome_do_marco(marco)
    unico = cadastro.numero_unico
    if unico is not None:
        sufixo = " em cada lista de concorrência" if cadastro.com_modalidade else ""
        frase = f"O número vem do corte d{nome}: até {unico} classificados{sufixo}."
        listas = []
    else:
        frase = f"O número vem do corte d{nome}:"
        listas = [f"{lista.nome}: até {lista.numero}" for lista in cadastro.por_lista]
    return {"frase": frase, "listas": listas, "resumo": cadastro.resumo_limitado()}


def perfis_do_edital(edital):
    """Perfis persistidos, no formato que o formulário renderiza."""
    return [
        {
            "id": str(perfil.id),
            "code": perfil.code,
            "name": perfil.name,
            "description": perfil.description,
            "requirements": "\n".join(perfil.requirements or []),
            "immediateVacancies": perfil.immediate_vacancies,
            "reserveType": perfil.reserve_type,
            "reserveLimit": perfil.reserve_limit,
            "locality": perfil.locality,
            "duties": perfil.duties,
            "workload": perfil.workload,
            "compensation": perfil.compensation,
            # Travessia 3: sem isto a declaração gravada não voltaria à tela, e a gravação seguinte
            # a apagaria — porque `ler_perfis` leria um formulário sem ela.
            "generalCompetitionModalityId": (
                str(perfil.modalidade_ampla_concorrencia)
                if perfil.modalidade_ampla_concorrencia
                else ""
            ),
            # Travessia 3, pela mesma razão: sem isto a espécie gravada não voltaria à tela, e a
            # gravação seguinte a apagaria — `ler_perfis` leria um formulário sem ela.
            "vacancyReversion": perfil.especie_de_reversao,
            # A sequência de convocação (184), em códigos para a caixa de texto. Travessia 3.
            "convocationSequenceText": texto_da_sequencia(
                perfil.sequencia_de_convocacao,
                [{"id": m.id, "code": m.code} for m in perfil.modalidades.all()],
            ),
            "convocationSequenceEnd": (perfil.sequencia_de_convocacao or {}).get("endRule") or "",
            # Travessia 3 de novo, e o defeito que ela evita é o mesmo: declarada a forma e gravado
            # qualquer passo seguinte, o formulário voltaria sem ela e a gravação a apagaria — um
            # Edital publicado sem declarar como convoca, sem que ninguém tenha desfeito nada.
            "callForm": perfil.forma_de_convocacao,
            # Travessia 3, pela mesma razão (217).
            "callAttendance": perfil.atendimento_da_convocacao,
            "callAttendanceEventId": str(perfil.evento_do_atendimento or ""),
            "modalidades": [
                _modalidade_para_o_formulario(m) for m in perfil.modalidades.order_by("code")
            ],
            "marcos": [_marco_para_o_formulario(m) for m in perfil.marcos.order_by("code")],
            "fatos": [_fato_para_o_formulario(f) for f in perfil.fatos.order_by("code")],
            # Travessia 3 de 4: sem isto o quadro gravado não voltaria à tela, e a gravação
            # seguinte o apagaria — porque `ler_perfis` leria um formulário sem linha nenhuma.
            "quadro": _quadro_para_o_formulario(perfil),
            # **O bloco do quadro só existe quando há repartição a pedir** (027, D-002, FR-321).
            # Sem lista reservada não há o que repartir, e desenhá-lo é o que produzia o defeito:
            # dois campos para o mesmo número, um rotulado em português corrente e o outro sem
            # explicação visível.
            "tem_lista_reservada": bool(_listas_reservadas_do_modelo(perfil)),
            "cadastro": cadastro_para_o_cartao(_perfil_para_o_cadastro(perfil)),
        }
        for perfil in edital.perfis.prefetch_related(
            "modalidades__regra_normativa",
            "marcos__criterios",
            "fatos",
            # `quadro_de_vagas`, e **não** `quadro_de_vagas__modalidade`: o rótulo da linha vem de
            # `perfil.modalidades`, e daqui só saem `modalidade_id` e a quantidade — que já estão
            # na própria linha. Descer até a Modalidade era uma consulta a mais por página, para
            # carregar objetos que nenhuma linha deste arquivo lê.
            "quadro_de_vagas",
        ).order_by("code")
    ]


def quadro_do_formulario(perfil):
    """As linhas do quadro **a partir do que está no formulário**, e não do que está no banco.

    É a metade que a reexibição depois de uma recusa precisa, e é a que faz a UX-021 valer no
    momento em que ela importa: quem acrescenta uma Modalidade e digita a quantidade dela antes de
    gravar precisa ver a linha — a Modalidade ainda não existe no banco, e derivar dali devolveria
    uma tela que perdeu o que a pessoa acabou de escrever (R-009).

    A ordem é a mesma da tela: a geral primeiro, e uma por Modalidade declarada. Quantidade não
    digitada volta **em branco**, porque em branco é o que ela era — e nunca zero.
    """
    # **A primeira ocorrência vence, e não a última.** Um envio com duas linhas para o mesmo
    # recorte é recusado pelo domínio, e a tela precisa devolver o que a pessoa digitou para que
    # ela possa corrigir. Com a última vencendo, a linha duplicada **sobrescrevia** a boa: quem
    # tinha `56` na ampla concorrência recebia de volta a quantidade da duplicata, e o número certo
    # sumia na tela que existe para mostrá-lo (025, E2E25-004).
    digitadas = {}
    for linha in perfil.get("vacancyTable") or []:
        digitadas.setdefault(str(linha.get("modalityId") or ""), linha)
    geral = digitadas.get("")
    # Pela mesma razão de `_quadro_para_o_formulario`, do outro lado: aqui o Perfil é o que veio do
    # formulário, e a lista reservada é lida dele (027, FR-317).
    derivada = not listas_reservadas(perfil)
    linhas = [
        {
            "id": (geral or {}).get("id") or str(identidade_da_linha_geral(perfil.get("id"))),
            "modalityId": "",
            "rotulo": "Ampla concorrência",
            "geral": True,
            "derivada": derivada,
            "immediateVacancies": (
                perfil.get("immediateVacancies", "")
                if derivada
                else (geral or {}).get("immediateVacancies", "")
            ),
        }
    ]
    # **A Modalidade declarada como ampla concorrência não recebe linha** (025, D-004, FR-176; 027,
    # FR-317). A quantidade dela mora na linha geral, e oferecer uma caixa própria seria oferecer um
    # campo cujo preenchimento a publicação recusa — `general_competition_modality_with_row`. Era o
    # segundo campo para o mesmo número voltando pela porta dos fundos: no Perfil que só declara a
    # ampla, a caixa aparecia inclusive fora do bloco que esta feature condicionou.
    ampla = str(perfil.get("generalCompetitionModalityId") or "")
    for modalidade in perfil.get("competitionModalities") or []:
        chave = str(modalidade.get("id") or "")
        if ampla and chave == ampla:
            continue
        digitada = digitadas.get(chave)
        nome = modalidade.get("name") or ""
        codigo = modalidade.get("code") or ""
        regra = modalidade.get("normativeRule") or {}
        linhas.append(
            {
                "id": (digitada or {}).get("id") or str(uuid4()),
                "modalityId": chave,
                "rotulo": f"{nome} ({codigo})" if nome or codigo else "Modalidade sem denominação",
                "geral": False,
                "immediateVacancies": (digitada or {}).get("immediateVacancies", ""),
                "sugestao": quadro.sugestao(
                    percentual=regra.get("percentage"),
                    vagas_imediatas=perfil.get("immediateVacancies"),
                    rounding=regra.get("rounding"),
                ),
            }
        )
    return linhas


def _listas_reservadas_do_modelo(perfil):
    """As listas reservadas de um Perfil **do banco** (027, FR-317).

    `listas_reservadas` lê a carga; esta lê o modelo. O conceito é um só e está escrito lá — as
    Modalidades declaradas menos a que o Perfil aponta como a da ampla concorrência —, e duplicar
    a regra seria pedir que as duas divirjam na primeira mudança. O que muda é de onde vem o dado.
    """
    ampla = perfil.modalidade_ampla_concorrencia
    return {modalidade.id for modalidade in perfil.modalidades.all() if modalidade.id != ampla}


def _quadro_para_o_formulario(perfil):
    """As linhas que a tela desenha: a geral primeiro, e uma por Modalidade declarada.

    **As linhas são oferecidas, e não digitadas** (UX-021, SC-048). O rótulo de cada uma vem da
    Modalidade que já está declarada no Perfil; o que falta é a quantidade. Modalidade sem linha
    gravada aparece com o campo **vazio** — que é "não declarado", e nunca zero (FR-159).

    A identidade de uma linha ainda não gravada nasce aqui, e não no navegador: a gravação preserva
    o `id` recebido, e linha que nascesse sem identidade não teria o que preservar — é o mesmo
    argumento que a Modalidade e a Regra Normativa já registram.
    """
    gravadas = {
        str(linha.modalidade_id) if linha.modalidade_id else "": linha
        for linha in perfil.quadro_de_vagas.all()
    }
    geral = gravadas.get("")
    # **A linha geral é projeção enquanto não há lista reservada** (027, D-001, FR-318). Aí ela não
    # tem caixa: pedir o mesmo número duas vezes é o que criava a divergência que o Princípio II
    # proíbe. Ela continua viajando no formulário — identidade e quantidade em campo oculto —,
    # porque é ela que a gravação preserva e a Retificação alcança depois de publicada.
    derivada = not _listas_reservadas_do_modelo(perfil)
    linhas = [
        {
            "id": str(geral.id) if geral else str(identidade_da_linha_geral(perfil.id)),
            "modalityId": "",
            "rotulo": "Ampla concorrência",
            "geral": True,
            "derivada": derivada,
            "immediateVacancies": (
                perfil.immediate_vacancies if derivada else (geral.vagas_imediatas if geral else "")
            ),
        }
    ]
    # **A Modalidade declarada como ampla concorrência não recebe linha** (025, D-004, FR-176; 027,
    # FR-317). A quantidade dela mora na linha geral, e oferecer uma caixa própria seria oferecer um
    # campo cujo preenchimento a publicação recusa — `general_competition_modality_with_row`. Era o
    # segundo campo para o mesmo número voltando pela porta dos fundos: no Perfil que só declara a
    # ampla, a caixa aparecia inclusive fora do bloco que esta feature condicionou.
    for modalidade in perfil.modalidades.order_by("code"):
        if modalidade.id == perfil.modalidade_ampla_concorrencia:
            continue
        gravada = gravadas.get(str(modalidade.id))
        regra = getattr(modalidade, "regra_normativa", None)
        linhas.append(
            {
                "id": str(gravada.id) if gravada else str(uuid4()),
                "modalityId": str(modalidade.id),
                "rotulo": f"{modalidade.name} ({modalidade.code})",
                "geral": False,
                "immediateVacancies": gravada.vagas_imediatas if gravada else "",
                # A quantidade que o percentual produz (051, FR-932): sugestão, e não valor.
                "sugestao": (
                    quadro.sugestao(
                        percentual=regra.percentage,
                        vagas_imediatas=perfil.immediate_vacancies,
                        rounding=regra.rounding,
                    )
                    if regra is not None
                    else None
                ),
            }
        )
    return linhas


def eventos_do_edital(edital):
    cronograma = getattr(edital, "cronograma", None)
    if cronograma is None:
        return []
    return [
        {
            "id": str(evento.id),
            "type": evento.type,
            "description": evento.description,
            "startAt": evento.start_at.astimezone(ZONA).strftime("%Y-%m-%dT%H:%M"),
            "endAt": evento.end_at.astimezone(ZONA).strftime("%Y-%m-%dT%H:%M")
            if evento.end_at
            else "",
            "order": evento.order,
            "location": evento.location,
            # A visibilidade no PDF (144): a etapa a desenha no campo oculto do cartão.
            "shownInPdf": evento.shown_in_pdf,
            # A que publicação própria o Evento pertence (185, D-002): o cartão do Cronograma o diz,
            # e não oferece remover o Evento sozinho — ele sai com a Etapa ou com o "Não" (FR-8712).
            "vinculoDoResultado": _vinculo_legivel(evento),
            # O rótulo que a Etapa mostra ao escolher o vínculo (FR-036). A Etapa se vincula a um
            # Evento **para herdar as datas** — é o que a ajuda promete —, e a lista mostrava
            # "tipo — descrição", cortava por falta de largura e não mostrava data nenhuma: para
            # saber que datas estava herdando, era preciso voltar ao Cronograma.
            "rotulo": (
                f"{evento.type} · {evento.start_at.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}"
            ),
            # O que o seletor de cada papel da publicação própria lê (185, D-016): a função que o
            # Evento já cumpre, o estado e o período inteiro no rótulo — a data só se lê ali.
            "isRegistrationPeriod": evento.is_registration_period,
            "cancelado": evento.status == EventoCronograma.Status.CANCELADO,
            "rotuloComPeriodo": _rotulo_com_periodo(evento.type, evento.start_at, evento.end_at),
            # O do seletor do Evento da Etapa (199, oportunidade 6): o período inteiro, para quem
            # acabou de criar "de 2 a 4 de fevereiro" conferir o que criou, e a descrição sem o
            # tipo repetido quando ela começa por ele ("Avaliação — Entrevista").
            "rotuloNaEtapa": _rotulo_na_etapa(evento),
        }
        for evento in cronograma.eventos.order_by("order").select_related("etapa_do_resultado")
    ]


def _rotulo_na_etapa(evento):
    """ "Avaliação · 02/02/2027 08:00 a 04/02/2027 18:00 — Entrevista"."""
    descricao = evento.description or ""
    prefixo = f"{evento.type} — "
    if descricao.startswith(prefixo):
        descricao = descricao[len(prefixo) :]
    rotulo = _rotulo_com_periodo(evento.type, evento.start_at, evento.end_at)
    return f"{rotulo} — {descricao}" if descricao else rotulo


def _rotulo_com_periodo(tipo, inicio, fim):
    """ "Recurso · 18/12/2026 08:00 a 19/12/2026 17:00" — o rótulo da opção de um papel.

    O do Evento da Etapa (`rotulo`) mostra só o início, porque a execução se lê pelo começo. O do
    papel precisa do término: o prazo de recurso é um intervalo, e escolher o Evento dele sem ver
    quando termina era o que obrigava a voltar ao Cronograma.
    """

    def legivel(instante):
        return instante.astimezone(ZONA).strftime("%d/%m/%Y %H:%M")

    quando = f"{legivel(inicio)} a {legivel(fim)}" if fim else legivel(inicio)
    return f"{tipo} · {quando}"


def perfis_persistidos(edital):
    """Perfis já salvos, no formato do command — para preservá-los ao salvar outra etapa."""
    return [
        {
            "id": str(perfil.id),
            "code": perfil.code,
            "name": perfil.name,
            "description": perfil.description,
            "requirements": perfil.requirements or [],
            "immediateVacancies": perfil.immediate_vacancies,
            "reserveType": perfil.reserve_type,
            "reserveLimit": None,  # 162: o rascunho guarda o digitado sozinho (FR-6940)
            # **Travessia 2, e ela vale para este campo tanto quanto para o quadro**: sem esta
            # linha, declarar a ampla concorrência no passo dos Perfis e gravar qualquer etapa
            # seguinte publicaria um Edital que não a declara — e a conferência do alvo derivado
            # voltaria a exigir linha de quadro para ela (014, FR-231).
            "generalCompetitionModalityId": (
                str(perfil.modalidade_ampla_concorrencia)
                if perfil.modalidade_ampla_concorrencia
                else None
            ),
            "vacancyReversion": (
                {"kind": perfil.especie_de_reversao} if perfil.especie_de_reversao else None
            ),
            # A sequência de convocação (184). Travessia 2: sem ela, gravar outra etapa a apagaria.
            "convocationSequence": perfil.sequencia_de_convocacao or None,
            # **Travessia 2, e ela vale aqui pela mesma razão.** Sem esta linha, declarar a forma
            # no passo dos Perfis e gravar qualquer etapa seguinte publicaria um Edital que não a
            # declara — e a `019` recusaria convocar nele, sem que nada explicasse por quê.
            "callForm": perfil.forma_de_convocacao or None,
            # Travessia 2, pela mesma razão (217).
            "callAttendance": perfil.atendimento_da_convocacao or None,
            "callAttendanceEventId": (
                str(perfil.evento_do_atendimento) if perfil.evento_do_atendimento else None
            ),
            "locality": perfil.locality,
            "duties": perfil.duties,
            "workload": perfil.workload,
            "compensation": perfil.compensation,
            # A modalidade inteira, com a Regra e os dois identificadores. Antes daqui só `code` e
            # `name` viajavam: salvar o Cronograma relia os Perfis, reenviava metade da modalidade
            # e apagava a Regra Normativa — configurar cotas e ir a outra etapa destruía o que
            # tinha sido configurado.
            "competitionModalities": [
                _modalidade_persistida(m) for m in perfil.modalidades.order_by("code")
            ],
            # Pela razão do comentário acima, e ela vale igual: sem isto, gravar o Cronograma
            # apagaria os marcos configurados no passo dos Perfis.
            "classificationMilestones": [
                _marco_persistido(m) for m in perfil.marcos.order_by("code")
            ],
            "declaredFacts": [_fato_persistido(f) for f in perfil.fatos.order_by("code")],
            # Travessia 2 de 4, e é a que mata em silêncio: `replace_draft` apaga e recria tudo, de
            # modo que o quadro que não for reenviado ao gravar **outra** etapa some sem erro
            # nenhum — quantidade publicável desaparecendo por causa de uma visita ao Cronograma.
            "vacancyTable": [_linha_persistida(linha) for linha in perfil.quadro_de_vagas.all()],
            # Pela mesma razão dos dois acima, e com um agravante: nenhuma tela do assistente os
            # desenha. Conteúdo normativo que só o contrato administrativo escreve atravessaria o
            # assistente uma vez e sumiria na primeira gravação — sem que houvesse tela onde
            # reparar a perda (E2E17-001, classe do defeito).
            "classificationInformation": perfil.classification_information,
            "callInformation": perfil.call_information,
        }
        for perfil in edital.perfis.prefetch_related(
            "modalidades__regra_normativa", "marcos__criterios", "quadro_de_vagas"
        ).order_by("code")
    ]


def perfis_alterados(digitados, gravados):
    """As identidades dos Perfis que a tela devolve diferentes do gravado (052, FR-949, R-004).

    Só quando a tela volta de um envio que não gravou — recusa, prévia, preenchimento,
    restauração —, porque ali o valor inicial de cada campo já é o digitado, e a tela não tem mais
    com o que comparar. Compara **só o que o cartão mostra**: o que ele não desenha (os marcos, a
    descrição da Modalidade, os textos que só o contrato escreve) ele também não tem como mudar, e
    comparar isso acusaria alteração num Perfil em que ninguém tocou. Perfil sem par gravado é
    alterado: ainda não existe no rascunho.
    """
    por_identidade = {str(perfil["id"]): _o_que_o_cartao_mostra(perfil) for perfil in gravados}
    return {
        str(perfil["id"])
        for perfil in digitados
        if por_identidade.get(str(perfil["id"])) != _o_que_o_cartao_mostra(perfil)
    }


def _o_que_o_cartao_mostra(perfil):
    """O Perfil na forma em que a leitura do formulário e a gravação escrevem igual.

    As duas escrevem diferente o que é o mesmo valor — o percentual `25` volta `25.0000`, o vazio é
    `""` de um lado e `None` do outro, as vagas não declaradas são `0` na tela —, e a comparação
    sem isto acusaria alteração em todo Perfil devolvido.
    """

    def texto(valor):
        return (valor or "").strip() if isinstance(valor, str) or valor is None else str(valor)

    reserva = perfil.get("reserveType") or "NONE"
    return (
        tuple(
            texto(perfil.get(campo))
            for campo in (
                "code",
                "name",
                "locality",
                "description",
                "workload",
                "compensation",
                "duties",
                "generalCompetitionModalityId",
                "callForm",
                "callAttendance",
                "callAttendanceEventId",
            )
        ),
        tuple(linha.strip() for linha in perfil.get("requirements") or [] if linha.strip()),
        perfil.get("immediateVacancies") or 0,
        reserva,
        # O número do limitado não é do cartão desde a `162`: vem do corte, e o cartão não o mostra.
        None,
        texto((perfil.get("vacancyReversion") or {}).get("kind")),
        repr(perfil.get("convocationSequence") or None),
        tuple(
            sorted(
                (
                    texto(modalidade.get("id")),
                    texto(modalidade.get("code")),
                    texto(modalidade.get("name")),
                    _no_campo((modalidade.get("normativeRule") or {}).get("percentage")),
                    texto((modalidade.get("normativeRule") or {}).get("foundation")),
                    texto((modalidade.get("normativeRule") or {}).get("version")),
                    arredondamento_para_o_formulario(
                        (modalidade.get("normativeRule") or {}).get("rounding")
                    ),
                )
                for modalidade in perfil.get("competitionModalities") or []
            )
        ),
        tuple(
            sorted(
                (texto(linha.get("modalityId")), linha.get("immediateVacancies"))
                for linha in perfil.get("vacancyTable") or []
            )
        ),
        tuple(
            sorted(
                tuple(texto(fato.get(campo)) for campo in ("id", "code", "label", "type"))
                for fato in perfil.get("declaredFacts") or []
            )
        ),
    )


def _linha_persistida(linha):
    return {
        "id": str(linha.id),
        "modalityId": str(linha.modalidade_id) if linha.modalidade_id else None,
        "immediateVacancies": linha.vagas_imediatas,
    }


def _fato_para_o_formulario(fato):
    return {"id": str(fato.id), "code": fato.code, "label": fato.label, "type": fato.tipo}


def _fato_persistido(fato):
    return {"id": str(fato.id), "code": fato.code, "label": fato.label, "type": fato.tipo}


def _marco_para_o_formulario(marco):
    arredondamento = marco.arredondamento or {}
    return {
        "id": str(marco.id),
        "code": marco.code,
        "name": marco.name,
        "orderProduction": marco.forma_da_ordem,
        "etapas": [str(etapa) for etapa in marco.etapas],
        "operation": marco.operacao,
        "normalization": marco.normalizacao,
        "scale": arredondamento.get("scale", ""),
        "mode": arredondamento.get("mode", ""),
        # A resposta volta como foi gravada, e a falta dela volta como falta (209, FR-11301):
        # devolver a negativa como "sem resposta" apagaria a norma no salvamento seguinte.
        "appealDeclaration": _declaracao_do_marco(marco.janela_recursal),
        "appealDurationDays": (marco.janela_recursal or {}).get("durationDays") or "",
        "appealUnit": (marco.janela_recursal or {}).get("unit") or "DIAS_CORRIDOS",
        **_metodo_para_exibicao(marco.metodo_de_sorteio),
        **_corte_para_exibicao(marco.regra_de_corte),
        "groupPriority": marco.prioridade_por_grupo,
        "criterios": [
            {
                "id": str(criterio.id),
                "order": criterio.ordem,
                "type": criterio.tipo,
                # O alvo é um só, e a tela o oferece conforme o tipo — guardar `stageId` e
                # `factId` separados aqui faria a reexibição escolher qual mostrar.
                "target": (criterio.parametros or {}).get("stageId")
                or (criterio.parametros or {}).get("factId")
                or "",
                "whenMissing": criterio.quando_ausente,
            }
            for criterio in sorted(marco.criterios.all(), key=lambda item: item.ordem)
        ],
    }


def marcos_persistidos(perfil):
    """Os marcos de um Perfil gravado, no formato do contrato do rascunho, ordenados por código.

    Pública porque a duplicação (043) precisa deles fora deste módulo. Ordena em memória, e não por
    `order_by`, para aproveitar o `prefetch` de quem chama.
    """
    return [_marco_persistido(marco) for marco in sorted(perfil.marcos.all(), key=lambda m: m.code)]


def _marco_persistido(marco):
    return {
        "id": str(marco.id),
        "code": marco.code,
        "name": marco.name,
        # Travessia da forma da ordem, pela mesma razão da janela, do método e do corte abaixo: o
        # reenvio carrega **o contrato inteiro**, e não os campos que a tela da etapa atual
        # desenha. Sem esta linha, declarar a forma no passo Classificação e gravar qualquer passo
        # seguinte apagaria a declaração — e o marco voltaria a ser lido por inferência (030).
        "orderProduction": marco.forma_da_ordem,
        "stages": [str(etapa) for etapa in marco.etapas],
        "operation": marco.operacao,
        "normalization": marco.normalizacao,
        "rounding": marco.arredondamento,
        # A janela recursal, pelo mesmo motivo que `status` e `isRegistrationPeriod` viajam no
        # Evento: o reenvio precisa carregar **o contrato inteiro**, e não os campos que a tela da
        # etapa atual desenha. Sem ela, declarar "admite recurso em 5 dias" no passo Classificação
        # e gravar qualquer passo seguinte publicava um Edital que nada declara sobre recurso —
        # e todo recurso nascia sem prazo computável (E2E18-005). Desde a `209` a publicação
        # recusaria esse Edital; a travessia continua, para que a resposta dada não se perca.
        # `or None` como em `publish_edital`: `{}` é a ausência, e a ausência viaja como ausência.
        "appealWindow": marco.janela_recursal or None,
        # **E o método pelo mesmo motivo, no mesmo lugar.** São dois caminhos de perda, e fechar só
        # um deixa o defeito vivo: sem esta linha, declarar o método no passo Classificação e
        # gravar qualquer passo seguinte publicaria um Edital que não declara método nenhum — e o
        # congelamento da relação seria recusado sem que ninguém entendesse por quê.
        "drawMethod": marco.metodo_de_sorteio or None,
        # **E a regra de corte pela mesma razão, no mesmo lugar.** São três caminhos de perda, e
        # fechar dois deixa o defeito vivo: sem esta linha, declarar o corte no passo Classificação
        # e gravar qualquer passo seguinte publicaria um Edital que não corta — e a Etapa governada
        # voltaria a receber todos os habilitados sem que ninguém pedisse.
        "cutRule": marco.regra_de_corte or None,
        # A prioridade por grupo (204), pela razão das quatro acima.
        "groupPriority": marco.prioridade_por_grupo,
        "tiebreakers": [
            {
                "id": str(criterio.id),
                "order": criterio.ordem,
                "type": criterio.tipo,
                "parameters": criterio.parametros,
                "whenMissing": criterio.quando_ausente,
            }
            for criterio in sorted(marco.criterios.all(), key=lambda item: item.ordem)
        ],
    }


def _modalidade_persistida(modalidade):
    regra = getattr(modalidade, "regra_normativa", None)
    persistida = {
        "id": str(modalidade.id),
        "code": modalidade.code,
        "name": modalidade.name,
        "description": modalidade.description,
    }
    if regra is not None:
        persistida["normativeRule"] = {
            "id": str(regra.id),
            "foundation": regra.foundation,
            "version": regra.version,
            "percentage": regra.percentage,
            "calculation": regra.calculation,
            "rounding": regra.rounding,
            "distribution": regra.distribution,
            "callRules": regra.call_rules,
            "effectiveFrom": regra.effective_from,
        }
    return persistida


def ler_distribuicao(dados):
    """O corpo do lote e o da remoção, na mesma porta.

    `acao` decide qual, e não a presença dos campos: um envio com `acao=remover` que carregasse
    `inscricao_id` por sobra de formulário não pode distribuir — foi assim que a 011 descobriu que
    ramo irmão decide sozinho.
    """
    acao = (_texto(dados, "acao") or "distribuir").strip()
    conhecidas = {"remover", "propor", "confirmar_rodizio"}
    return {
        "acao": acao if acao in conhecidas else "distribuir",
        "membro_ids": dados.getlist("membro_id"),
        "inscricao_ids": dados.getlist("inscricao_id"),
        "atribuicao_ids": dados.getlist("atribuicao_id"),
        # A assinatura da proposta que a pessoa leu. O comando a confere depois da trava.
        "assinatura": _texto(dados, "assinatura"),
    }


def ler_impedimento(dados):
    """Quem, sobre qual inscrição, e por quê. O motivo é o que faz do impedimento um ato."""
    return {
        "identity_subject": _texto(dados, "identity_subject"),
        "inscricao_id": _texto(dados, "inscricao_id"),
        "motivo": _texto(dados, "motivo"),
    }


def ler_reabertura(dados):
    return {
        "avaliacao_id": _texto(dados, "avaliacao_id"),
        "motivo": _texto(dados, "motivo"),
        "expected_revision": _inteiro(dados, "expected_revision", 0),
    }


def ler_avaliacao(dados):
    """Pontuação, parecer e a revisão esperada — que não é opcional.

    `expected_revision` é a precondição de FR-081: sem ela, duas abas do mesmo avaliador se
    sobrescreveriam em silêncio. Vazio vira `0`, que nunca corresponde a revisão real e produz a
    recusa por revisão obsoleta em vez de uma gravação cega.
    """
    return {
        "pontuacao": _texto(dados, "pontuacao"),
        # O instrumento da outra forma chega vazio quando a tela é a certa, e preenchido quando
        # alguém forjou o envio — e é o domínio que recusa, não a leitura (FR-122).
        "sentido": _texto(dados, "sentido"),
        "parecer": _texto(dados, "parecer"),
        "expected_revision": _inteiro(dados, "expected_revision", 0),
        "versao_reconhecida": _texto(dados, "versao_reconhecida") or None,
        "criterios": _criterios_da_ficha(dados),
    }


# `ficha-<id do critério>-quantidade|pontos|justificativa`, como `_ficha_do_barema.html` os nomeia.
# O prefixo **não** é `criterio-`: esse é o da composição do barema (`criterio-etapa-…`), e a Mesa e
# a composição não dividem formulário, mas dividem a leitura de quem procura campos por prefixo.
_CAMPO_DA_FICHA = re.compile(
    r"^ficha-(?P<id>[0-9a-fA-F-]{36})-(?P<campo>quantidade|pontos|justificativa)$"
)


def _criterios_da_ficha(dados):
    """O detalhamento que a ficha da Mesa enviou, na ordem dos campos — ou `None` sem ficha.

    `None`, e não lista vazia, quando o formulário não tem ficha: é a Etapa sem barema, e o domínio
    distingue "não mandou detalhamento" de "mandou um vazio" para recusar o segundo onde não cabe.
    """
    linhas = {}
    for chave in dados:
        casou = _CAMPO_DA_FICHA.match(chave)
        if not casou:
            continue
        linha = linhas.setdefault(casou["id"], {"criterionId": casou["id"]})
        linha[casou["campo"]] = _texto(dados, chave)
    return list(linhas.values()) or None


def etapas_do_edital(edital):
    """Etapas persistidas, no formato que o formulário renderiza.

    Com os períodos da publicação própria lidos dos Eventos vinculados (185, D-002): o cartão os
    mostra, e quem os grava é a etapa Etapas, que os devolve ao Cronograma.
    """
    periodos = periodos_gravados(edital)
    return [
        {**etapa, PERIODOS_DO_RESULTADO: periodos.get(etapa["id"]) or periodos_vazios()}
        for etapa in _etapas_gravadas_para_o_cartao(edital)
    ]


def _etapas_gravadas_para_o_cartao(edital):
    return [
        {
            "id": str(etapa.id),
            "name": etapa.name,
            "order": etapa.order,
            "weight": _no_campo(etapa.weight),
            "eliminatory": etapa.eliminatory,
            "classificatory": etapa.classificatory,
            "minimumScore": _no_campo(etapa.minimum_score),
            "evaluationsPerRegistration": (
                ""
                if etapa.evaluations_per_registration is None
                else etapa.evaluations_per_registration
            ),
            "maximumScore": _no_campo(etapa.maximum_score),
            "forma": etapa.forma,
            "rotuloFavoravel": etapa.rotulo_favoravel,
            "rotuloDesfavoravel": etapa.rotulo_desfavoravel,
            "scheduleEventId": "" if etapa.evento_id is None else str(etapa.evento_id),
            # O alcance (163): `None` é "todas as inscrições", e o cartão marca a opção por ele.
            "modalityCodes": None if etapa.alcance is None else list(etapa.alcance),
            # O efeito do desfecho (164). O vazio do desfavorável é o padrão, e o cartão o marca
            # como "retira da reserva" (FR-7001); o vazio da ausência é "o mesmo efeito".
            "unfavorableOutcomeEffect": efeito.da_coluna(etapa.efeito_desfavoravel)
            or efeito.PUBLICADO[efeito.RETIRA_DA_RESERVA],
            "absenceEffect": efeito.da_coluna(etapa.efeito_da_ausencia) or "",
            # A regra de deliberação (165): o vazio é "não declarada", e nada nasce marcado.
            "deliberationRule": deliberacao.da_coluna(etapa.regra_de_deliberacao) or "",
            # A admissão do vídeo (166).
            "videoOption": etapa.admite_video,
            "provesPriorityGroup": etapa.comprova_o_grupo,
            # A publicação própria (185). Os períodos se juntam depois, pelos Eventos vinculados.
            "ownResultPublication": etapa.publica_resultado_proprio,
            # O barema (146), no formato que o cartão desenha: números sem zeros à direita.
            "criteria": [
                {
                    "id": str(criterio.id),
                    "name": criterio.nome,
                    "description": criterio.descricao,
                    "maximumScore": _no_campo(criterio.maxima),
                    "pointsPerUnit": _no_campo(criterio.pontos_por_unidade),
                    "unitLabel": criterio.unidade,
                    "documentRequirementId": (
                        "" if criterio.documento is None else str(criterio.documento)
                    ),
                    "modo": POR_UNIDADE if criterio.pontos_por_unidade is not None else DIRETA,
                }
                for criterio in etapa.criterios.all()
            ],
        }
        for etapa in edital.etapas.order_by("order").prefetch_related("criterios")
    ]


def _criterios_persistidos(etapa):
    """O barema gravado, no formato do command (146, risco 2 do plano)."""
    return [
        {
            "id": str(criterio.id),
            "name": criterio.nome,
            "description": criterio.descricao,
            "maximumScore": criterio.maxima,
            "pointsPerUnit": criterio.pontos_por_unidade,
            "unitLabel": criterio.unidade,
            "documentRequirementId": None
            if criterio.documento is None
            else str(criterio.documento),
        }
        for criterio in etapa.criterios.all()
    ]


def documentos_para_o_barema(edital):
    """Os documentos que a seção Barema oferece para comprovar um critério (146, FR-5205).

    A leitura é a do domínio (`documentos.documentos_do_barema`), a mesma da tela de Retificação. A
    seção oferece só os que valem para toda inscrição (D-010): oferecer o que a gravação recusa
    seria convidar ao erro. O ligado que deixou de valer continua, marcado, pelo `elegivel`.
    """
    from processo_seletivo.editais.domain.documentos import documentos_do_barema

    return [
        {
            "id": documento.id,
            "name": documento.nome,
            "rotulo": documento.rotulo,
            "elegivel": documento.vale_para_toda_inscricao,
        }
        for documento in documentos_do_barema(documentos_do_edital(edital))
    ]


def modalidades_para_o_alcance(edital):
    """O que o grupo "A quem a Etapa se aplica" oferece: um código por linha (163, UX-731).

    **Um código, e não uma Modalidade por Perfil** (D-001): num Edital de 16 Perfis a pessoa marca
    `PPI` uma vez (SC-2315). Cada linha diz a denominação e os Perfis que têm o código, porque o
    alcance vale onde o código existe. A Modalidade que o Perfil declara como a sua ampla fica de
    fora: ela não restringe Etapa (FR-6968), e oferecê-la seria convidar à recusa da publicação.
    """
    perfis = list(edital.perfis.order_by("code").prefetch_related("modalidades"))
    por_codigo = {}
    amplas = set()
    for perfil in perfis:
        rotulo = (perfil.code or perfil.name or "").strip()
        for modalidade in sorted(perfil.modalidades.all(), key=lambda m: m.code):
            if perfil.modalidade_ampla_concorrencia == modalidade.id:
                amplas.add((modalidade.code or "").strip())
                continue
            codigo = (modalidade.code or "").strip()
            if not codigo:
                continue
            item = por_codigo.setdefault(
                codigo,
                {
                    "codigo": codigo,
                    "denominacao": (modalidade.name or codigo).strip(),
                    "perfis": [],
                },
            )
            if rotulo not in item["perfis"]:
                item["perfis"].append(rotulo)
    return {
        "codigos": [por_codigo[codigo] for codigo in sorted(por_codigo)],
        "perfis": [(perfil.code or perfil.name or "").strip() for perfil in perfis],
        # Os códigos que algum Perfil declara como a sua ampla: o cartão os nomeia se marcados.
        "amplas": sorted(amplas - {""}),
    }


def etapas_persistidas(edital):
    """Etapas já salvas, no formato do command — para preservá-las ao salvar outra etapa."""
    return [
        {
            "id": str(etapa.id),
            "name": etapa.name,
            "order": etapa.order,
            "weight": etapa.weight,
            "eliminatory": etapa.eliminatory,
            "classificatory": etapa.classificatory,
            "minimumScore": etapa.minimum_score,
            "evaluationsPerRegistration": etapa.evaluations_per_registration,
            "maximumScore": etapa.maximum_score,
            "forma": etapa.forma,
            "rotuloFavoravel": etapa.rotulo_favoravel,
            "rotuloDesfavoravel": etapa.rotulo_desfavoravel,
            "scheduleEventId": None if etapa.evento_id is None else str(etapa.evento_id),
            # O alcance (163), pela mesma razão do barema logo abaixo: gravar outra etapa do
            # assistente sem ele devolveria toda Etapa a "todas as inscrições" em silêncio.
            "modalityCodes": None if etapa.alcance is None else list(etapa.alcance),
            # O efeito do desfecho (164), pela mesma razão: gravar outra etapa do assistente sem
            # ele apagaria a escolha de quem elaborou.
            "unfavorableOutcomeEffect": efeito.da_coluna(etapa.efeito_desfavoravel),
            "absenceEffect": efeito.da_coluna(etapa.efeito_da_ausencia),
            # A regra de deliberação (165), pela mesma razão do efeito.
            "deliberationRule": deliberacao.da_coluna(etapa.regra_de_deliberacao),
            # A admissão do vídeo (166), pela mesma razão do efeito.
            "videoOption": etapa.admite_video,
            # A Etapa em que o grupo se comprova (204), pela mesma razão.
            "provesPriorityGroup": etapa.comprova_o_grupo,
            # A publicação própria (185), pela razão de tudo nesta lista. Os períodos não: são os
            # Eventos vinculados, que `eventos_persistidos` preserva com a marca.
            "ownResultPublication": etapa.publica_resultado_proprio,
            # **E o barema, pela razão de tudo nesta lista** (146, risco 2 do plano): sem ele,
            # gravar Perfis, Cronograma ou Inscrição depois de compor a ficha a apagaria em
            # silêncio — `replace_draft` recria as Etapas, e a `CASCADE` leva os critérios junto.
            "criteria": _criterios_persistidos(etapa),
        }
        for etapa in edital.etapas.order_by("order").prefetch_related("criterios")
    ]


def eventos_do_atendimento(edital):
    """`((id, rótulo), …)`: os Eventos em que se pode atender à convocação (217, FR-12004).

    O rótulo traz o período e o local, porque é por eles que se escolhe: a página da pessoa
    convocada vai mostrar os dois.
    """
    if edital is None:
        return ()
    return tuple(
        (evento["id"], _rotulo_do_atendimento(evento))
        for evento in eventos_do_edital(edital)
        if not evento["cancelado"]
    )


def _rotulo_do_atendimento(evento):
    partes = [evento["description"] or evento["type"], evento["rotulo"].split(" · ")[-1]]
    return " — ".join([*partes, evento["location"] or "sem local"])


def lugar_da_convocacao(dados):
    """`{callVenue, callVenueAddress}` do envio da etapa Perfis (217, FR-12006), ou `None`.

    `None` é "este envio não fala do lugar": a tela sem o campo não o apaga.
    """
    if "edital-callVenue" not in dados:
        return None
    return {
        "callVenue": _texto(dados, "edital-callVenue"),
        "callVenueAddress": _texto(dados, "edital-callVenueAddress"),
    }


def eventos_persistidos(edital):
    """Eventos já salvos, no formato do command — para preservá-los ao salvar outra etapa.

    **O contrato inteiro, e não os campos que a tela do Cronograma desenha.** `replace_draft`
    substitui o rascunho inteiro e reconstrói cada Evento a partir do que recebe: campo omitido
    aqui volta ao padrão do modelo na gravação seguinte, sem recusa e sem aviso. `status` e
    `isRegistrationPeriod` faltavam, e a marca do período — que é decisão da etapa `Inscrição` —
    morria no passo seguinte do assistente. O Edital era publicado anunciando prazo de inscrição
    que o sistema não receberia (E2E17-001).
    """
    cronograma = getattr(edital, "cronograma", None)
    if cronograma is None:
        return []
    return [
        {
            "id": str(evento.id),
            "type": evento.type,
            "description": evento.description,
            "startAt": evento.start_at,
            "endAt": evento.end_at,
            "order": evento.order,
            # **Só o cancelamento viaja** (045, `FR-737`). Um rascunho gravado pela API antes da
            # `045` pode guardar `EM_ANDAMENTO` ou `CONCLUIDO`, que o domínio passou a recusar; a
            # pessoa nunca os digitou nesta tela, e recusar a gravação por eles seria travá-la num
            # valor que a leitura nem considera mais. O rascunho não foi publicado: normalizar aqui
            # não reescreve ato nenhum.
            "status": (
                evento.status
                if evento.status == EventoCronograma.Status.CANCELADO
                else EventoCronograma.Status.PLANEJADO
            ),
            "isRegistrationPeriod": evento.is_registration_period,
            # **E o local pelo mesmo motivo.** É o terceiro campo a entrar nesta lista pela lição
            # que a E2E17-001 deixou: campo omitido aqui volta ao padrão do modelo na gravação
            # seguinte, sem recusa e sem aviso — e o Edital seria publicado sem o local que alguém
            # digitou dois passos antes (021, FR-057).
            "location": evento.location,
            # **E a visibilidade no PDF pelo mesmo motivo** (144, FR-5104): o quarto campo desta
            # lista. Sem ele, ocultar no Cronograma e gravar Perfis, Etapas ou Inscrição depois
            # voltaria a exibir o Evento sem aviso — e o PDF publicaria a linha que se ocultou.
            "shownInPdf": evento.shown_in_pdf,
            # **E o vínculo com a publicação própria pelo mesmo motivo** (185, D-002): o quinto
            # campo desta lista. Sem ele, gravar Perfis ou o Cronograma depois de compor a Etapa
            # apagaria a marca, e a Etapa com "Sim" ficaria sem os Eventos que o GPS criou para ela.
            "stageResult": (
                {"stageId": str(evento.etapa_do_resultado_id), "role": evento.papel_no_resultado}
                if evento.etapa_do_resultado_id
                else None
            ),
        }
        for evento in cronograma.eventos.order_by("order")
    ]


def _vinculo_legivel(evento):
    """ "Período de recurso da Etapa Heteroidentificação", ou vazio para o Evento sem vínculo."""
    if not evento.etapa_do_resultado_id:
        return ""
    etapa = getattr(evento.etapa_do_resultado, "name", "") if evento.etapa_do_resultado else ""
    return f"{PAPEIS_DO_RESULTADO[evento.papel_no_resultado]} da Etapa {etapa}".strip()


def ler_inscricao(dados):
    """O contrato operacional de inscrição: qual Evento é o período, e o que se exige do candidato.

    Duas coisas numa etapa só porque são uma coisa só para quem elabora — "como este Edital recebe
    inscrição" —, embora vivam em coleções diferentes do rascunho. Partir isso em duas etapas
    obrigaria a procurar metade do contrato em cada lugar.

    Vazio em `periodo` é decisão legítima: o Edital não recebe inscrições por este sistema, e a
    publicação avisa sem impedir.
    """
    documentos = []
    for indice in _indices(dados, "documento"):
        base = f"documento-{indice}"
        documentos.append(
            {
                "id": _texto(dados, f"{base}-id"),
                "key": _texto(dados, f"{base}-key"),
                "name": _texto(dados, f"{base}-name"),
                "instructions": _texto(dados, f"{base}-instructions"),
                "required": _marcado(dados, f"{base}-required"),
                "order": _inteiro(dados, f"{base}-order", 0),
                # Vazio é "não restringe", e é a ausência dos dois que faz o requisito valer para
                # todos. `None` e não `""`: o command grava chave estrangeira.
                "profileId": _texto(dados, f"{base}-profileId") or None,
                # O seletor da modalidade carrega as duas formas (044, R-009): o valor `codigo:X` é
                # a modalidade de código X em todos os Perfis; um UUID é a Modalidade de um Perfil.
                # Um seletor só é o que torna as duas exclusivas — não há como escolher ambas.
                **_modalidade_escolhida(_texto(dados, f"{base}-modalityId")),
                # A tela ainda não oferece o campo; a chave viaja vazia para que `_preservando`
                # tenha onde encaixar o que já estava gravado (020, FR-020).
                "attachmentId": _texto(dados, f"{base}-attachmentId") or None,
                # Quando é pedido, e o documento da inscrição que o atende (115). Vazio é a
                # inscrição e "não aproveita", como em todo documento anterior.
                "moment": _texto(dados, f"{base}-moment") or "AT_ENROLLMENT",
                "reusesRequirementId": _texto(dados, f"{base}-reusesRequirementId") or None,
                # A condição de exigência (131). Vazia é "incondicional"; a coerência com a
                # obrigatoriedade e o momento é do domínio, que devolve a recusa a este campo.
                "requiredWhen": _texto(dados, f"{base}-requiredWhen") or None,
                "identityEvidenceKind": _texto(dados, f"{base}-identityEvidenceKind") or None,
            }
        )
    return {
        "periodo": _texto(dados, "periodo-inscricoes"),
        # **O texto como veio, e não o inteiro** (RC-12). Quem converte e recusa é o comando: a
        # leitura aqui não pode falhar antes dele, ou a regra do teto passaria a morar no
        # formulário. E, recusado, é o texto digitado que volta ao campo.
        "teto": _texto(dados, "teto-inscricoes"),
        "documentos": _renumerar(documentos),
        # **O Requerimento de Matrícula entra nesta etapa, e não numa nova** (029, `T-003`). É aqui
        # que quem elabora decide o que se pede ao candidato — o período e os Documentos Exigidos já
        # são compostos neste mesmo lugar, e o requerimento é a terceira face da mesma decisão.
        #
        # **Dois campos, e nem um a mais.** O Edital liga e agenda; quais campos o requerimento tem
        # é decisão de domínio, escrita em spec (`D-002`). Não há construtor de formulário aqui, e
        # a ausência é o que mantém essa recusa real.
        "requerimento_momento": _texto(dados, "requerimento-momento"),
        "requerimento_declaracao": _texto(dados, "requerimento-declaracao"),
        # Se o Edital pergunta o município do candidato (205). `None` quando o envio não traz nem
        # "sim" nem "não" — a página aberta antes desta versão —, e aí a escolha gravada fica.
        "solicita_municipio": {"sim": True, "nao": False}.get(_texto(dados, "solicita-municipio")),
    }


PREFIXO_DO_CODIGO = "codigo:"


def _modalidade_escolhida(valor):
    """`modalityId` e `modalityCode` a partir do valor do seletor único da modalidade."""
    if valor.startswith(PREFIXO_DO_CODIGO):
        return {"modalityId": None, "modalityCode": valor[len(PREFIXO_DO_CODIGO) :] or None}
    return {"modalityId": valor or None, "modalityCode": None}


def documentos_do_edital(edital):
    """As linhas de Documento Exigido, no formato do formulário."""
    return [
        {
            "id": str(documento.id),
            "key": documento.key,
            "name": documento.name,
            "instructions": documento.instructions,
            "required": documento.required,
            "order": documento.order,
            "profileId": "" if documento.perfil_id is None else str(documento.perfil_id),
            "modalityId": "" if documento.modalidade_id is None else str(documento.modalidade_id),
            "modalityCode": documento.modalidade_codigo,
            "attachmentId": "" if documento.anexo_id is None else str(documento.anexo_id),
            "moment": documento.momento,
            "reusesRequirementId": "" if documento.aproveita is None else str(documento.aproveita),
            "requiredWhen": documento.condicao,
            "identityEvidenceKind": documento.finalidade_de_identificacao,
        }
        for documento in edital.documentos_exigidos.order_by("order")
    ]


def anexos_do_edital(edital):
    """Os Anexos que a etapa `Inscrição` oferece como modelo (020, FR-020).

    Só os deste Edital: o vínculo é com a identidade do Anexo, e oferecer o de outro Edital seria
    oferecer uma referência que a publicação recusaria como pendurada.
    """
    return [
        {"id": str(anexo.id), "rotulo": anexo.rotulo or "sem rótulo"}
        for anexo in edital.anexos.order_by("order")
    ]


def documentos_persistidos(edital):
    """Como o command os espera — para preservá-los ao gravar outra etapa."""
    return [
        {
            "id": str(documento.id),
            "key": documento.key,
            "name": documento.name,
            "instructions": documento.instructions,
            "required": documento.required,
            "order": documento.order,
            "profileId": None if documento.perfil_id is None else str(documento.perfil_id),
            "modalityId": None if documento.modalidade_id is None else str(documento.modalidade_id),
            # Sem ele, gravar qualquer outra etapa apagaria o recorte transversal em silêncio: as
            # linhas são recriadas a cada gravação (044).
            "modalityCode": documento.modalidade_codigo or None,
            "attachmentId": None if documento.anexo_id is None else str(documento.anexo_id),
            # E o momento e o aproveitamento, pela mesma razão (115).
            "moment": documento.momento,
            "reusesRequirementId": None
            if documento.aproveita is None
            else str(documento.aproveita),
            # E a condição de exigência, pela mesma razão (131).
            "requiredWhen": documento.condicao or None,
            "identityEvidenceKind": documento.finalidade_de_identificacao or None,
        }
        for documento in edital.documentos_exigidos.order_by("order")
    ]


def periodo_do_edital(edital):
    """O identificador do Evento marcado como período de inscrições, ou vazio."""
    cronograma = getattr(edital, "cronograma", None)
    if cronograma is None:
        return ""
    evento = cronograma.eventos.filter(is_registration_period=True).first()
    return "" if evento is None else str(evento.id)


def alcance_da_aplicabilidade(edital):
    """Perfis e modalidades a que um Documento Exigido pode se restringir.

    A modalidade carrega o Perfil a que pertence porque a tela precisa recusar a combinação
    impossível antes do servidor — e o servidor recusa de novo, que é onde a regra vale.
    """
    perfis = []
    for perfil in edital.perfis.order_by("code"):
        perfis.append(
            {
                "id": str(perfil.id),
                "rotulo": f"{perfil.code} — {perfil.name}",
                "modalidades": [
                    {
                        "id": str(modalidade.id),
                        "rotulo": f"{modalidade.code} — {modalidade.name}",
                    }
                    for modalidade in perfil.modalidades.order_by("code")
                ],
            }
        )
    return perfis


def modalidades_em_todos_os_perfis(edital):
    """As opções do recorte transversal: uma por código do Edital, fora a ampla (044, UX-080).

    O rótulo diz o alcance — *"Pessoas com Deficiência (PcD) — em todos os Perfis que a têm (16 de
    16)"* —, porque "em todos os Perfis" num Edital em que só três têm a modalidade prometeria mais
    do que o documento faz. **O código declarado ampla em qualquer Perfil não aparece** (FR-704): a
    ampla concorrência é a linha geral, e não recorta documento. A denominação é a do primeiro
    Perfil que tem o código; se houver duas, a publicação as acusa (FR-706).
    """
    perfis = list(edital.perfis.prefetch_related("modalidades").order_by("code"))
    total = len(perfis)
    por_codigo = {}
    amplas = set()
    for perfil in perfis:
        for modalidade in perfil.modalidades.all():
            codigo = (modalidade.code or "").strip()
            if not codigo:
                continue
            if perfil.modalidade_ampla_concorrencia and str(
                perfil.modalidade_ampla_concorrencia
            ) == str(modalidade.id):
                amplas.add(codigo)
            item = por_codigo.setdefault(codigo, {"denominacao": modalidade.name, "perfis": 0})
            item["perfis"] += 1
    return [
        {
            "valor": f"{PREFIXO_DO_CODIGO}{codigo}",
            "codigo": codigo,
            "rotulo": (
                f"{item['denominacao'] or codigo} ({codigo}) — em todos os Perfis que a têm "
                f"({item['perfis']} de {total})"
            ),
        }
        for codigo, item in sorted(por_codigo.items())
        if codigo not in amplas
    ]


# ---------------------------------------------------------------------------
# A comissão e a alocação (011). Leitura, e nada além: quem decide se a pessoa existe, se pode
# ser alocada e se a Etapa é vigente é o command.
# ---------------------------------------------------------------------------


def ler_membro(dados):
    """Identificador, rótulo e função. O rótulo é leitura humana e não identifica ninguém."""
    return {
        "identity_subject": _texto(dados, "identity_subject"),
        "display_label": _texto(dados, "display_label"),
        # Sem padrão: "não informado" e "informado como MEMBRO" são coisas diferentes, e
        # confundi-las rebaixaria uma presidente em silêncio num formulário truncado. Quem
        # valida é o command, que recusa função fora do conjunto.
        "funcao": _texto(dados, "funcao"),
    }


def ler_alocacao(dados):
    return {
        "membro_id": _texto(dados, "membro_id"),
        "edital_id": _texto(dados, "edital_id"),
        "etapa_id": _texto(dados, "etapa_id"),
    }


def ler_membros_em_lote(dados):
    """Uma pessoa por linha: `identificador` ou `identificador, Nome de exibição`.

    Colar a lista é como a informação chega de verdade — de uma portaria, de uma planilha, de um
    e-mail. Exigir um formulário por pessoa era transformar quarenta linhas em oitenta envios.
    """
    bruto = dados.get("lista") or ""
    entradas = []
    for linha in bruto.splitlines():
        linha = linha.strip()
        if not linha:
            continue
        identificador, separador, rotulo = linha.partition(",")
        if not separador:
            identificador, separador, rotulo = linha.partition(";")
        entradas.append((identificador.strip(), rotulo.strip()))
    return {"entradas": entradas, "funcao": _texto(dados, "funcao"), "lista": bruto}


def ultimo_local_declarado(edital):
    """O local do último Evento que declarou um — a sugestão que a tela oferece (021, FR-059).

    **Sugestão, e não preenchimento.** Ela chega ao template como `placeholder`: o campo continua
    vazio, e vazio continua significando "não declarado". Um `value` aqui aplicaria ao Edital um
    local que ninguém escreveu, que é a degradação que os rótulos da Etapa e o default institucional
    do Evento já recusaram (FR-058).
    """
    cronograma = getattr(edital, "cronograma", None)
    if cronograma is None:
        return ""
    for evento in cronograma.eventos.order_by("-order"):
        if evento.location:
            return evento.location
    return ""


# ---------------------------------------------------------------------------
# As autoridades da unidade (060). Leitura, e nada além: quem decide se o cargo basta, se a data
# retroage e se a autoridade é desta unidade é o comando.
# ---------------------------------------------------------------------------


def _data(dados, campo):
    """A data do campo `date`, ou `None` se vazia. Malformada é recusa, e não `None` em silêncio."""
    valor = _texto(dados, campo)
    if not valor:
        return None
    try:
        return date.fromisoformat(valor)
    except ValueError as exc:
        raise DomainError(
            "data_invalida", "Informe a data no formato dia/mês/ano.", 422, campo=campo
        ) from exc


def ler_autoridade(dados):
    return {
        "autoridade": _texto(dados, "autoridade"),
        "cargo": _texto(dados, "cargo"),
        "nome": _texto(dados, "nome"),
        "ato_de_nomeacao": _texto(dados, "ato_de_nomeacao"),
        "inicio_vigencia": _data(dados, "inicio_vigencia"),
        "fim_vigencia": _data(dados, "fim_vigencia"),
    }
