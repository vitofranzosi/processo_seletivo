"""O que torna um Edital publicável.

Duas perguntas, e as duas moram aqui. A primeira é sobre a **raiz**: há título, ao menos um Perfil,
ao menos um Evento? A segunda é sobre a **forma de cada entidade**: o Perfil que passa a vigorar tem
os campos que o conteúdo publicado sempre carrega, com o tipo, a nulabilidade e as restrições que o
contrato declara?

A segunda pergunta existe porque o endereçamento da `004` garante **de quem** um ato fala, e não
que o que ele deixa seja um Edital bem formado. `REMOVE` de um campo obrigatório e `REPLACE` de um
Perfil inteiro omitindo campos passavam sem achado impeditivo, e o Perfil mutilado chegava à
consulta pública e ao PDF.

**A forma é transcrita do contrato, não inventada aqui.** `PerfilPublicado` e `EventoPublicado` no
`openapi.yaml` da `001` são a autoridade; um teste de contrato confere esta transcrição contra eles.
O domínio não pode ler o contrato em execução — ele vive em `specs/`, é artefato de processo e não é
distribuído com o pacote —, e a declaração conferida é o mesmo arranjo que a `004` usa para as
coleções com chave: o que é declarado e conferido falha alto quando diverge.

**A linha entre aplicar e inventar.** O que o contrato escreve, aplica-se — faixa de valor e
enumeração inclusive. O que ele não escreve, não se escreve aqui: coerência entre campos, como
`reserveLimit` condicionado ao tipo de reserva ou `endAt` posterior a `startAt`, é decisão normativa
que ninguém tomou.
"""

import math
import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from uuid import UUID

from processo_seletivo.editais.domain import (
    cadastro_de_reserva,
    concurso_no_texto,
    contato,
    grupos,
    marcos,
    nomes_do_sorteio,
    residencia,
)
from processo_seletivo.editais.domain import etapas as etapas_do_dominio
from processo_seletivo.editais.domain import fatos as tipos_de_dado
from processo_seletivo.editais.domain.calendario import (
    ano_do_evento,
    instante_vencido,
    vencido,
)
from processo_seletivo.editais.domain.documentos import (
    ASSINATURA_DO_RESPONSAVEL,
    documentos_da_convocacao_do_perfil,
    perfis_que_o_documento_publicado_alcanca,
    problemas_da_assinatura,
    problemas_da_condicao,
    problemas_do_momento,
    requerimentos_em_documento,
    rotulo_da_modalidade,
)
from processo_seletivo.editais.domain.etapas import (
    criterios_de,
    criterios_repetidos,
    problemas_do_barema,
)
from processo_seletivo.editais.domain.perfis import (
    CAMPOS_DO_METODO,
    ProfileValidationError,
    validate_normative_rule,
)
from processo_seletivo.editais.domain.secoes import CATALOGO, GERADA, TEXTUAL, Secao
from processo_seletivo.editais.domain.teto import teto_declarado
from processo_seletivo.editais.domain.validade import problemas as problemas_da_validade
from processo_seletivo.identidade.domain.enderecos import endereco_aceitavel
from processo_seletivo.inscricoes.domain.periodo import (
    ENCERRADO,
    evento_designado,
    periodo_de_inscricoes,
)
from processo_seletivo.inscricoes.domain.pessoais import formatar_telefone, telefone_valido
from processo_seletivo.publicacoes.domain import grafia
from processo_seletivo.shared.api.problems import DomainError
from processo_seletivo.shared.tempo import ZONA

# **As conferências daqui são sobre as datas que o conteúdo declara**, e não sobre o recebimento: o
# término que já passou, o período declarado cancelado. A suspensão das inscrições (194) não muda
# data nenhuma, e a régua do período, que a exige (FR-9622), a recebe dita como fora da pergunta, e
# não esquecida.
SO_PELAS_DATAS = None


class Severity(StrEnum):
    INFO = "INFO"
    WARNING = "WARNING"
    BLOCKING_ERROR = "BLOCKING_ERROR"


@dataclass(frozen=True)
class ValidationFinding:
    severity: Severity
    code: str
    message: str
    path: str = ""


@dataclass(frozen=True)
class Campo:
    """Um campo da forma publicada, nas dimensões que se verificam.

    `minimo` e `valores` são as restrições que o contrato já escreve. Não há campo para coerência
    entre campos, e a ausência é deliberada: expressá-la aqui seria o primeiro passo para
    inventá-la.
    """

    nome: str
    tipo: type
    admite_nulo: bool = False
    formato: str = ""
    minimo: int | None = None
    valores: tuple[str, ...] = ()
    tipo_do_item: type | None = None
    padrao: str = ""
    # O texto em que `""` é a grafia da ausência — "não declarado" —, e não um valor (146). É o que
    # a tela de Retificação lê para gravar o campo apagado como vazio, e não como nulo: nulo, num
    # campo que não o admite, era recusado na publicação, e a pessoa não tinha como apagar o local
    # de um Evento ou as atribuições de um Perfil. Os nomes ficam de fora de propósito: vazio neles
    # não é ausência, e a recusa do nulo é o que impede publicá-los em branco.
    vazio_e_ausencia: bool = False


RESERVA = ("NONE", "LIMITED", "UNLIMITED")

PERFIL_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("code", str),
    Campo("name", str),
    Campo("description", str, vazio_e_ausencia=True),
    # **Itens de texto**, transcrito do contrato (026). A declaração faltava, e a API aceitava
    # qualquer JSON dentro da lista: número, objeto, outra lista. A tela de Retificação a oferece
    # numa caixa de texto, uma exigência por linha, e item que não é texto não volta de lá igual —
    # o que se publicava não tinha como ser corrigido pelo canal do ator sem se corromper.
    Campo("requirements", list, tipo_do_item=str),
    Campo("immediateVacancies", int, minimo=0),
    Campo("reserveType", str, valores=RESERVA),
    Campo("reserveLimit", int, admite_nulo=True, minimo=0),
    # Qual das Modalidades declaradas é a ampla concorrência (014, D-014, FR-231). **Anulável**: há
    # Edital em que ela existe só como a linha geral do quadro, e nesse caso não há Modalidade a
    # apontar. Que a identidade aponte Modalidade **deste** Perfil é conferido à parte, porque
    # depende do conteúdo do Perfil inteiro e não da forma do campo.
    Campo("generalCompetitionModalityId", str, formato="uuid", admite_nulo=True),
    Campo("locality", str, vazio_e_ausencia=True),
    # `str` sem `admite_nulo`: os três são **sempre presentes**, com `""` quando não informados
    # (FR-014). Declará-los assim é o que faz a versão canônica 3 identificar uma forma só.
    Campo("duties", str, vazio_e_ausencia=True),
    Campo("workload", str, vazio_e_ausencia=True),
    Campo("compensation", str, vazio_e_ausencia=True),
    Campo("classificationInformation", dict),
    Campo("callInformation", dict),
    # A forma de **dentro** de cada Modalidade não é declarada. Que cada item seja objeto, é —
    # `items: { type: object }` está escrito no contrato, e conferi-lo é aplicar, não inventar.
    Campo("competitionModalities", list, tipo_do_item=dict),
    # As duas da versão 7, pela mesma régua: aqui se declara que a coleção existe e que cada item é
    # objeto; o que vai **dentro** do fato e do marco é verificado por `_coerencia_dos_marcos`, que
    # precisa do conteúdo inteiro e não caberia numa forma de campo (015, T-009).
    Campo("declaredFacts", list, tipo_do_item=dict),
    Campo("classificationMilestones", list, tipo_do_item=dict),
    # O quadro de vagas da `025`. Sempre presente depois do degrau 12 — vazio nos Editais
    # anteriores —, porque duas grafias para a ausência, chave ausente e lista vazia, é o que a
    # D-005 existe para não permitir.
    Campo("vacancyTable", list, tipo_do_item=dict),
    # A declaração de reversão da `016` (D-007). **`dict` anulável, e nulo é a declaração de que
    # este Edital não reverte** — não a ausência dela: sempre presente depois do degrau 14, como o
    # quadro depois do 12, porque duas grafias para a ausência é o que a versão canônica existe
    # para não admitir.
    #
    # **A forma de dentro não se declara aqui**, e é a mesma régua de `competitionModalities`: que
    # `kind` exista e seja um dos dois declaráveis é conferido por `_reversao_declarada`, que
    # precisa recusar a publicação com código próprio — `vacancy_reversion_kind_required` — em vez
    # de devolver "tipo inválido".
    #
    # **Ela estava faltando, e o defeito é o do `T110` da `014` repetido**: a publicação emitia o
    # campo, o degrau 14 o elevava, e a forma publicada não o conferia. Quem o encontrou foi
    # `tests/contract/test_forma_publicada.py`, ao acrescentar `vacancyReversion` ao contrato.
    Campo("vacancyReversion", dict, admite_nulo=True),
    # A sequência de convocação da `184` (FR-8628). Objeto anulável, como a reversão: nulo é "não
    # publica"; a forma de dentro é conferida por `_sequencia_de_convocacao`, que recusa com código
    # próprio e nomeia a posição.
    Campo("convocationSequence", dict, admite_nulo=True),
    # A forma de comunicar a convocação da `019` (D-009, R-007). **Texto anulável, e nulo é a
    # declaração de que este Edital não disse como convoca** — não a ausência do campo: sempre
    # presente depois do degrau 15, pela mesma razão do quadro depois do 12 e da reversão depois do
    # 14. Duas grafias para a ausência é o que a versão canônica existe para não admitir.
    #
    # **Campo solto, e não objeto como `vacancyReversion`**: ali o envelope existe porque a decisão
    # da `016` previa parâmetros do gatilho. Aqui há um valor entre dois, e um objeto com uma chave
    # só seria forma sem conteúdo — mais um caminho a endereçar na Retificação, sem nada dentro.
    Campo("callForm", str, admite_nulo=True),
    # Como a pessoa convocada atende, e o Evento (217): textos anuláveis, sempre presentes depois do
    # degrau 32, pela mesma razão da forma de comunicar.
    Campo("callAttendance", str, admite_nulo=True),
    Campo("callAttendanceEventId", str, formato="uuid", admite_nulo=True),
)

# **A forma de dentro da linha É declarada**, ao contrário da de `competitionModalities`, que é a
# única coleção do snapshot cuja forma interna não é. A diferença é o argumento e não uma
# inconsistência: a linha carrega um número que a conferência da FR-161 vai **somar**, e somar
# campo não verificado é somar o que ninguém garantiu ser inteiro (025, R-013).
LINHA_DO_QUADRO_PUBLICADA = (
    Campo("id", str, formato="uuid"),
    Campo("modalityId", str, admite_nulo=True, formato="uuid"),
    Campo("immediateVacancies", int, minimo=0),
)

# A forma canônica do instante, transcrita de `EventoPublicado` no contrato: `T` maiúsculo,
# segundos obrigatórios, fração opcional, deslocamento `±HH:MM`. É o que `datetime.isoformat()`
# produz sobre um instante com fuso, que é o que o snapshot materializa.
INSTANTE = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?[+-]\d{2}:\d{2}$"

EVENTO_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("type", str),
    Campo("description", str),
    Campo("startAt", str, formato="date-time", padrao=INSTANTE),
    Campo("endAt", str, admite_nulo=True, formato="date-time", padrao=INSTANTE),
    Campo("order", int, minimo=0),
    # `status` é produzido pelo sistema e nenhum esquema declara a enumeração dele. Entra como
    # presença e tipo; escrever os valores aqui seria inventar restrição, não transcrever uma.
    Campo("status", str),
    # Onde o Evento acontece (021, D-008). **Faltava**, e o defeito é o do `vacancyReversion`
    # repetido: `publish_edital` o emite em todo Evento publicado, e esta declaração não o conferia
    # — nenhum teste acusava, porque o guarda da forma confere coleções e não campos. Quem o
    # encontrou foi a `026`, ao enumerar os campos publicados para classificar a mutabilidade de
    # cada um: o campo governa onde a pessoa comparece e não tinha forma nem decisão.
    #
    # `str` sem `admite_nulo`, como `duties` e `workload` do Perfil: sempre presente, com `""`
    # quando não declarado. Uma segunda convenção para texto faria a versão canônica admitir mais
    # de uma forma.
    Campo("location", str, vazio_e_ausencia=True),
    # Sempre presente, nunca nulo: a ausência de marca é `false`, e não "não informado". A regra
    # de quantos podem ser verdadeiros é de coerência entre itens e vive em
    # `_periodo_de_inscricoes`, porque a forma confere um campo por vez.
    Campo("isRegistrationPeriod", bool),
    # Se a linha do Evento sai na tabela do Cronograma do PDF (144, D-001). Sempre presente, nunca
    # nulo, pela convenção do vizinho de cima.
    Campo("shownInPdf", bool),
    # O vínculo com a publicação própria de uma Etapa (185, degrau 28, D-001). `null` no Evento que
    # não pertence a nenhuma; que a Etapa exista, declare a publicação e tenha um Evento por papel é
    # coerência entre coleções, e mora em `_coerencia_da_publicacao_propria`.
    Campo("stageResult", dict, admite_nulo=True),
)

# Os dois identificadores e o código são anuláveis por semântica: `null` é "não restringe". É a
# ausência deles que produz as cinco formas de aplicabilidade (044), e declará-los assim é o que
# impede uma sexta forma de existir no conteúdo publicado — nenhum valor especial, nenhum operador.
DOCUMENTO_EXIGIDO_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("key", str),
    Campo("name", str),
    Campo("instructions", str, vazio_e_ausencia=True),
    Campo("required", bool),
    Campo("order", int, minimo=0),
    Campo("profileId", str, admite_nulo=True, formato="uuid"),
    Campo("modalityId", str, admite_nulo=True, formato="uuid"),
    # O Anexo que serve de modelo para este requisito, ou nulo (020, FR-020). Aponta a identidade
    # do **Anexo**, e nunca a do artefato: o artefato é o que aquela versão diz que o Anexo é, e
    # trocá-lo por Retificação não pode obrigar a reescrever o requisito que o cita.
    Campo("attachmentId", str, admite_nulo=True, formato="uuid"),
    # O recorte transversal (044): o **código** da Modalidade, em todos os Perfis que a têm. Texto,
    # e não identidade — é o código que as Modalidades de Perfis diferentes têm em comum.
    Campo("modalityCode", str, admite_nulo=True),
    # Quando é pedido (115, FR-3563), no vocabulário do Requerimento de Matrícula.
    Campo("moment", str, valores=("AT_ENROLLMENT", "AT_CALL")),
    # O documento da inscrição que atende este, da convocação (115, FR-3566).
    Campo("reusesRequirementId", str, admite_nulo=True, formato="uuid"),
    # A condição de exigência (131, FR-4451): texto do Edital, que o sistema não avalia, ou nulo.
    Campo("requiredWhen", str, admite_nulo=True),
    # A finalidade estruturada permite reaproveitar um documento sem inferir seu significado pelo
    # nome ou pelos bytes (182, FR-8404). `null` preserva os requisitos anteriores à feature.
    Campo(
        "identityEvidenceKind",
        str,
        admite_nulo=True,
        valores=("PHOTO_ID", "PHOTO_ID_WITH_CPF", "CPF_PROOF", ASSINATURA_DO_RESPONSAVEL, None),
    ),
)

# A forma canônica do decimal de `weight` e `minimumScore`, os dois `decimal(7,4)`: no máximo três
# dígitos inteiros, sempre quatro casas, e **sem zeros à esquerda**, porque é assim que a
# persistência os materializa. O sinal é admitido de propósito: o padrão descreve **forma**, e a
# faixa é regra de domínio — fazê-lo recusar o sinal misturaria as duas coisas, e foi assim que uma
# invariante não declarada entrou por uma expressão regular. A faixa vive em
# `_coerencia_das_etapas`, que já percorre a coleção.
DECIMAL = r"^-?(0|[1-9]\d{0,2})\.\d{4}$"

# As duas formas de conclusão, como o conteúdo publicado as grafa. A lista literal fica aqui, e não
# importada de `avaliacoes`: este módulo confere a **string publicada** contra o contrato, e não
# conhece o domínio da conclusão — importá-lo inverteria a direção de dependência entre os apps.
FORMAS = ("PONTUADA", "DECISORIA")

# As duas recusas de aplicabilidade, ditas uma vez.
ROTULO = "A Etapa pontuada não publica rótulos de resultado em "
NOTA = "A Etapa decisória não publica nota em "

# Os dois efeitos do desfecho, na grafia publicada (164). Literais aqui pela razão das `FORMAS`:
# este módulo confere a string publicada, e importar o domínio de `resultados` inverteria a direção.
EFEITOS_PUBLICADOS = ("RESERVE_REMOVAL", "ELIMINATION")

# As três regras de deliberação, na grafia publicada (165), literais pela mesma razão.
REGRAS_PUBLICADAS = ("MAJORITY", "UNANIMOUS_FOR_FAVORABLE", "UNANIMOUS_FOR_UNFAVORABLE")

ETAPA_PUBLICADA = (
    Campo("id", str, formato="uuid"),
    Campo("name", str),
    Campo("order", int, minimo=0),
    Campo("weight", str, admite_nulo=True, formato="decimal", padrao=DECIMAL),
    Campo("eliminatory", bool),
    Campo("classificatory", bool),
    Campo("minimumScore", str, admite_nulo=True, formato="decimal", padrao=DECIMAL),
    # As duas do incremento da `012` (FR-007). Inteiro para a contagem de avaliações, que não tem
    # casas; decimal canônico para a máxima, que é `decimal(7,4)` como as outras duas. `null` é
    # "não declarado", e é assim que conteúdo publicado antes do incremento continua legível.
    Campo("evaluationsPerRegistration", int, admite_nulo=True, minimo=1),
    Campo("maximumScore", str, admite_nulo=True, formato="decimal", padrao=DECIMAL),
    # As três do incremento da revisão de `012` (FR-119). `forma` **não** admite nulo, e é o único
    # campo da Etapa publicada que não admite: nulo aqui criaria duas grafias canônicas para a mesma
    # versão — um snapshot com `null` e outro com `"PONTUADA"` descrevendo a mesma Etapa —, e a
    # versão existe para identificar uma forma só. A ausência é lida como pontuada apenas em
    # conteúdo anterior à 6, e quem a lê é `avaliacoes/domain/previsao.py` (FR-120).
    Campo("forma", str, valores=FORMAS),
    # Os rótulos são anuláveis porque neles o "não se aplica" é real: Etapa pontuada não nomeia
    # sentido nenhum. Que sejam obrigatórios na forma decisória é coerência **entre** campos, e
    # `Campo` não a expressa — ela vive em `_coerencia_das_etapas` (FR-121).
    Campo("rotuloFavoravel", str, admite_nulo=True),
    Campo("rotuloDesfavoravel", str, admite_nulo=True),
    Campo("scheduleEventId", str, admite_nulo=True, formato="uuid"),
    # O barema (146, degrau 21). Sempre presente, lista vazia na Etapa sem critério; a forma de
    # cada item é `CRITERIO_PUBLICADO`, conferida em `_coerencia_do_barema` pela régua do marco —
    # aqui se declara que a coleção existe e que cada item é objeto.
    Campo("criteria", list, tipo_do_item=dict),
    # O alcance (163, degrau 22). `null` é "todas as inscrições"; a lista é de códigos de
    # Modalidade. Que ela não seja vazia e que os códigos existam é coerência, e mora em
    # `_coerencia_do_alcance`.
    Campo("modalityCodes", list, admite_nulo=True, tipo_do_item=str),
    # O efeito do desfecho (164, degrau 23). `null` é "sem efeito declarado" — e, na Etapa restrita
    # e eliminatória, conteúdo de antes do degrau, lido "elimina". O `None` entre os valores é o do
    # contrato (`enum` com `null`). Que só essa Etapa o declare é coerência: `_coerencia_do_efeito`.
    Campo("unfavorableOutcomeEffect", str, admite_nulo=True, valores=(*EFEITOS_PUBLICADOS, None)),
    Campo("absenceEffect", str, admite_nulo=True, valores=(*EFEITOS_PUBLICADOS, None)),
    # A regra de deliberação (165, degrau 24). `null` é "sem regra"; que só a Etapa decisória com
    # várias avaliações a declare, e que a maioria peça número ímpar, é `_coerencia_da_deliberacao`.
    Campo("deliberationRule", str, admite_nulo=True, valores=(*REGRAS_PUBLICADAS, None)),
    # A admissão do vídeo (166, degrau 25). Que só a Etapa colegiada, com alcance e período, a
    # declare, e só com a chave, é `_coerencia_do_video`.
    Campo("videoOption", bool),
    # A publicação própria do resultado (185, degrau 28). Que só a Etapa decisória restrita a
    # declare, e com os quatro Eventos vinculados, é `_coerencia_da_publicacao_propria`.
    Campo("ownResultPublication", bool),
    # A comprovação do grupo (204, degrau 31). Que só uma Etapa a declare, e num Edital com grupos,
    # é `_coerencia_dos_grupos`.
    Campo("provesPriorityGroup", bool),
)

# Um grupo de prioridade na forma publicada (204, FR-10800). O nome repetido, o texto vazio, a
# posição repetida e a lista de um só são coerência, e moram em `_coerencia_dos_grupos`.
GRUPO_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("position", int, minimo=1),
    Campo("name", str),
    Campo("definition", str),
)

# Um critério do barema na forma publicada (146, FR-5201). Os decimais na forma canônica da Etapa;
# `pointsPerUnit` nulo é a pontuação direta (D-002), e `unitLabel` e `documentRequirementId` nulos
# são "não declarado". Que a unidade acompanhe os pontos, que a soma feche e que o documento seja
# da inscrição é coerência entre campos, e mora em `etapas.problemas_do_barema`.
CRITERIO_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("name", str),
    Campo("description", str, vazio_e_ausencia=True),
    Campo("maximumScore", str, formato="decimal", padrao=DECIMAL),
    Campo("pointsPerUnit", str, admite_nulo=True, formato="decimal", padrao=DECIMAL),
    Campo("unitLabel", str, admite_nulo=True),
    Campo("documentRequirementId", str, admite_nulo=True, formato="uuid"),
)


def vazio_e_ausencia(colecao: str, campo: str) -> bool:
    """Se, naquela coleção publicada, o texto vazio é a grafia de "não declarado" (146)."""
    return any(
        declarado.nome == campo and declarado.vazio_e_ausencia
        for declarado in _FORMA_POR_COLECAO.get(colecao, ())
    )


# `content` e `source` **não entram**: dependem do tipo, e `Campo` não expressa coerência entre
# campos. A ausência é deliberada, e o que ela deixa de fora está em `_topologia_das_secoes`.
SECAO_PUBLICADA = (
    Campo("id", str, formato="uuid"),
    Campo("key", str),
    Campo("title", str),
    Campo("order", int, minimo=0),
    Campo("type", str, valores=(GERADA, TEXTUAL)),
)

# O Anexo do Edital (020). Quatro campos e nenhum a mais, porque o sistema não conhece o que há
# dentro do artefato: o rótulo é texto único escrito pelo autor — designação e título juntos, sem
# campo separado que convidasse a derivar o numeral da posição (FR-005, FR-006) —, a ordem é campo
# próprio, e o par identidade-do-artefato mais resumo é o que liga a versão aos bytes. O resumo
# **verifica**; quem endereça é `artifactId`, porque dois artefatos de conteúdo idêntico são
# legítimos e o resumo não distingue os dois (FR-011).
ANEXO_PUBLICADO = (
    Campo("id", str, formato="uuid"),
    Campo("label", str),
    Campo("order", int, minimo=0),
    Campo("artifactId", str, formato="uuid"),
    # A grafia do SHA-256 é verificada como a do decimal e a do instante já são: sem ela, um resumo
    # truncado ou em maiúsculas atravessaria a publicação e só falharia na hora de comparar bytes.
    Campo("artifactHash", str, padrao="^[0-9a-f]{64}$"),
)

COLECOES_PUBLICADAS = (
    ("profiles", PERFIL_PUBLICADO),
    ("schedule", EVENTO_PUBLICADO),
    ("stages", ETAPA_PUBLICADA),
    ("sections", SECAO_PUBLICADA),
    ("attachments", ANEXO_PUBLICADO),
    ("documentRequirements", DOCUMENTO_EXIGIDO_PUBLICADO),
    ("priorityGroups", GRUPO_PUBLICADO),
)

# A forma de cada coleção com forma declarada, pelo nome com que o contrato de mutabilidade a
# chama — o barema é coleção aninhada, e a forma dele é conferida em `_coerencia_do_barema`.
_FORMA_POR_COLECAO = {**dict(COLECOES_PUBLICADAS), "criteria": CRITERIO_PUBLICADO}

CAMPO_AUSENTE = "field_required"
TIPO_INVALIDO = "field_type_invalid"
NULO_INVALIDO = "field_null_invalid"
FORMATO_INVALIDO = "field_format_invalid"
RESTRICAO_VIOLADA = "field_constraint_violated"

_NOME_DO_TIPO = {
    str: "texto",
    int: "número inteiro",
    bool: "booleano",
    list: "lista",
    dict: "objeto",
}


def _e_do_tipo(valor, tipo):
    """`bool` é subclasse de `int` em Python, e `True` não é um número de vagas."""
    if tipo is int and isinstance(valor, bool):
        return False
    return isinstance(valor, tipo)


# Formato declarado que não estivesse aqui levantaria `KeyError` na primeira verificação, e é o
# comportamento desejado: erro de programação que falha alto vale mais que formato aceito em
# silêncio por não ter quem o verifique.
_LEITOR_DE_FORMATO = {"uuid": UUID, "date-time": datetime.fromisoformat, "decimal": Decimal}


def _formato_satisfeito(valor, campo):
    """A forma, pelo padrão declarado; a validade, pelo leitor.

    Os dois são necessários e nenhum basta. `datetime.fromisoformat` é parser de ISO 8601, não
    validador de instante: aceita data isolada, instante sem fuso, data de semana, formato básico e
    espaço no lugar do `T` — formas que o snapshot nunca materializa e que tornariam ambígua
    justamente a vigência. O padrão as recusa. E o padrão sozinho aceitaria `2026-02-30`, que tem a
    forma certa e não é um dia; o leitor a recusa.

    O padrão é o do contrato, e é mais estreito que RFC 3339 de propósito: descreve o que este
    sistema escreve, e não tudo o que a norma permitiria. Validar a norma inteira seria
    implementá-la informalmente para conferir um valor que nós mesmos produzimos.
    """
    if campo.padrao and not re.fullmatch(campo.padrao, valor):
        return False
    try:
        _LEITOR_DE_FORMATO[campo.formato](valor)
    except (ValueError, AttributeError, TypeError, InvalidOperation):
        return False
    return True


def _violacao(campo, entidade, caminho):
    """A primeira violação do campo, ou None. Uma por campo: a primeira já diz o que corrigir."""
    if campo.nome not in entidade:
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            CAMPO_AUSENTE,
            f"O campo obrigatório não está presente em {caminho}.",
            caminho,
        )
    valor = entidade[campo.nome]
    if valor is None:
        if campo.admite_nulo:
            return None
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            NULO_INVALIDO,
            f"O campo não admite valor nulo em {caminho}.",
            caminho,
        )
    if not _e_do_tipo(valor, campo.tipo):
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            TIPO_INVALIDO,
            f"O campo deveria ser {_NOME_DO_TIPO[campo.tipo]} em {caminho}.",
            caminho,
        )
    if campo.formato and not _formato_satisfeito(valor, campo):
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            FORMATO_INVALIDO,
            f"O campo não satisfaz o formato {campo.formato} em {caminho}.",
            caminho,
        )
    if campo.tipo_do_item is not None and not all(
        isinstance(item, campo.tipo_do_item) for item in valor
    ):
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            TIPO_INVALIDO,
            f"Todo item deveria ser {_NOME_DO_TIPO[campo.tipo_do_item]} em {caminho}.",
            caminho,
        )
    if campo.minimo is not None and valor < campo.minimo:
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            RESTRICAO_VIOLADA,
            f"O campo não admite valor menor que {campo.minimo} em {caminho}.",
            caminho,
        )
    if campo.valores and valor not in campo.valores:
        return ValidationFinding(
            Severity.BLOCKING_ERROR,
            RESTRICAO_VIOLADA,
            f"O campo admite apenas {', '.join(campo.valores)} em {caminho}.",
            caminho,
        )
    return None


def _caminho_da_entidade(colecao, entidade, posicao):
    """A gramática da `004`, que nomeia a entidade sem consultar a versão vigente.

    Sem identificador utilizável o caminho recua para a posição: a `004` recusa entidade sem `id` no
    momento em que a alteração é aplicada, então isto não deve ocorrer — e é melhor que um achado
    que não nomeia nada.
    """
    identificador = entidade.get("id") if isinstance(entidade, dict) else None
    if isinstance(identificador, str) and identificador:
        return f"/{colecao}/id={identificador}"
    return f"/{colecao}/{posicao}"


def _violacoes_da_colecao(snapshot, colecao, forma):
    """As violações de forma dentro de uma coleção do snapshot.

    Coleção ausente ou vazia é assunto das condições de raiz, que já a reportam. Coleção que existe
    e **não é lista** era silêncio: um objeto é `truthy`, então a condição de raiz passava, e o laço
    daqui não tinha o que percorrer — zero achados para um snapshot que nenhuma consulta pública
    conseguiria projetar.
    """
    findings = []
    itens = snapshot.get(colecao)
    if itens is None:
        return findings
    if not isinstance(itens, list):
        return [
            ValidationFinding(
                Severity.BLOCKING_ERROR,
                TIPO_INVALIDO,
                f"A coleção deveria ser lista em /{colecao}.",
                f"/{colecao}",
            )
        ]
    for posicao, entidade in enumerate(itens):
        caminho = _caminho_da_entidade(colecao, entidade, posicao)
        if not isinstance(entidade, dict):
            findings.append(
                ValidationFinding(
                    Severity.BLOCKING_ERROR,
                    TIPO_INVALIDO,
                    f"O item deveria ser objeto em {caminho}.",
                    caminho,
                )
            )
            continue
        findings.extend(
            achado
            for campo in forma
            if (achado := _violacao(campo, entidade, f"{caminho}/{campo.nome}")) is not None
        )
    return findings


def _impeditivo(codigo, mensagem, caminho):
    return ValidationFinding(Severity.BLOCKING_ERROR, codigo, mensagem, caminho)


def _topologia_de_referencia(topologia):
    """As seções contra as quais conferir, como entradas do catálogo.

    Sem referência, é o catálogo vigente. Com ela — a lista de seções do conteúdo original de um
    Edital publicado —, cada item vira uma entrada com os mesmos campos, para que a comparação
    abaixo seja uma só.
    """
    if topologia is None:
        return {secao.key: secao for secao in CATALOGO}
    return {
        item.get("key"): Secao(
            key=item.get("key"),
            title=item.get("title"),
            order=item.get("order"),
            type=item.get("type"),
            source=item.get("source", ""),
        )
        for item in topologia
        if isinstance(item, dict)
    }


def _topologia_das_secoes(snapshot: dict, topologia=None) -> list[ValidationFinding]:
    """A topologia das seções tem de continuar valendo **depois** da publicação (FR-041 da 006).

    A forma declarada confere um campo por vez e não expressa coerência entre campos. Sem esta
    verificação, uma Retificação faria sobre o conteúdo publicado o que a interface impede:
    acrescentar seção com `ADD /sections/-`, remover uma, trocar `type`, `order`, `title` ou origem,
    ou dar conteúdo a uma gerada. A estrutura valeria na elaboração e deixaria de valer exatamente
    onde mais importa.

    **Contra o quê se confere** (054, FR-987 e FR-988). Na elaboração e na publicação, contra o
    catálogo vigente. Na Retificação, contra a `topologia` do conteúdo original do Edital — e não
    contra o catálogo, que muda: conferida contra ele, a mudança do catálogo de 12 para 22 seções
    trancaria a Retificação de todo Edital publicado antes dela, e a próxima mudança trancaria o
    acervo de novo. A topologia do original é a de todas as versões do Edital, porque nenhuma
    Retificação a altera, e é por isso que ela serve de referência sem que nada precise ser gravado.

    Só o `content` das seções textuais varia — e pode ser vazio desde a `054` (FR-982): a textual
    vazia não sai no documento, e continua no conteúdo para que uma Retificação possa dar-lhe texto
    sem acrescentar seção.
    """
    itens = snapshot.get("sections")
    if not isinstance(itens, list):
        return []  # A forma declarada já reporta coleção que não é lista.

    esperado = _topologia_de_referencia(topologia)
    presentes = [item.get("key") for item in itens if isinstance(item, dict)]
    findings = []
    for chave in sorted(set(presentes) - set(esperado)):
        findings.append(
            _impeditivo(
                RESTRICAO_VIOLADA,
                f"A seção '{chave}' não pertence ao catálogo do Edital.",
                "/sections",
            )
        )
    for chave in sorted(set(esperado) - set(presentes)):
        findings.append(
            _impeditivo(
                CAMPO_AUSENTE,
                f"A seção obrigatória '{chave}' não está presente.",
                "/sections",
            )
        )

    for posicao, item in enumerate(itens):
        if not isinstance(item, dict):
            continue
        secao = esperado.get(item.get("key"))
        if secao is None:
            continue
        caminho = _caminho_da_entidade("sections", item, posicao)
        for atributo, declarado in (
            ("title", secao.title),
            ("order", secao.order),
            ("type", secao.type),
        ):
            if item.get(atributo) != declarado:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"O campo diverge do catálogo em {caminho}/{atributo}.",
                        f"{caminho}/{atributo}",
                    )
                )
        if secao.gerada:
            if item.get("source") != secao.source:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"A origem diverge do catálogo em {caminho}/source.",
                        f"{caminho}/source",
                    )
                )
            if "content" in item:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        "A seção gerada não carrega conteúdo próprio: ele viria a divergir do "
                        f"dado que a origina, em {caminho}/content.",
                        f"{caminho}/content",
                    )
                )
        elif not isinstance(item.get("content"), str):
            findings.append(
                _impeditivo(
                    CAMPO_AUSENTE,
                    f"A seção textual precisa de conteúdo em texto, ainda que vazio, em "
                    f"{caminho}/content.",
                    f"{caminho}/content",
                )
            )
    return findings


def _coerencia_dos_fatos(snapshot: dict) -> list[ValidationFinding]:
    """O fato publicado precisa ser identificável e ter tipo executável (D-2).

    **Por que o tipo é verificado na publicação, e não só na elaboração.** A Retificação altera
    conteúdo já público sem passar pelo rascunho: sem esta verificação, publicar-se-ia por
    Retificação um fato de tipo que o congelamento não sabe gravar nem o desempate comparar — e o
    defeito só apareceria no dia da classificação, sobre valores já congelados.
    """
    findings = []
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = _caminho_da_entidade("profiles", perfil, posicao)
        codigos, nascimentos = [], []
        for indice, fato in enumerate(perfil.get("declaredFacts") or []):
            if not isinstance(fato, dict):
                continue
            chave = fato.get("id")
            dentro = f"id={chave}" if isinstance(chave, str) and chave else str(indice)
            caminho = f"{base}/declaredFacts/{dentro}"
            codigos.append(fato.get("code"))
            if fato.get("type") not in tipos_de_dado.TIPOS:
                findings.append(
                    ValidationFinding(
                        Severity.BLOCKING_ERROR,
                        "declared_fact_type_invalid",
                        "O tipo de um fato declarado deve ser data, número inteiro ou a data de "
                        "nascimento do cadastro.",
                        f"{caminho}/type",
                    )
                )
            if fato.get("type") == tipos_de_dado.NASCIMENTO:
                nascimentos.append(caminho)
        if len(codigos) != len(set(codigos)):
            findings.append(
                ValidationFinding(
                    Severity.BLOCKING_ERROR,
                    "declared_fact_code_duplicated",
                    "Fatos declarados não podem repetir código no Perfil.",
                    f"{base}/declaredFacts",
                )
            )
        if len(nascimentos) > 1:
            findings.append(
                ValidationFinding(
                    Severity.BLOCKING_ERROR,
                    "declared_fact_birth_duplicated",
                    "A data de nascimento do cadastro só pode ser exigida uma vez no Perfil.",
                    f"{nascimentos[1]}/type",
                )
            )
    return findings


#: A data de nascimento pedida à mão (281, FR-18607). Aviso, e nunca recusa: o nome do dado não é
#: regra, e um Edital pode querer a de outra pessoa — o dependente, o bebê.
NASCIMENTO_PEDIDO_A_MAO = "declared_fact_birth_typed"


def _nascimento_pedido_a_mao(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A pessoa digitaria de novo o que o cadastro já tem, e as duas datas podem ser diferentes."""
    if ato != ATO_DE_PUBLICACAO:
        return []
    achados = []
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = _caminho_da_entidade("profiles", perfil, posicao)
        for ordem, fato in enumerate(perfil.get("declaredFacts") or []):
            if isinstance(fato, dict) and tipos_de_dado.parece_nascimento(fato):
                achados.append(
                    ValidationFinding(
                        Severity.WARNING,
                        NASCIMENTO_PEDIDO_A_MAO,
                        f"«{fato.get('label')}» será digitado de novo na inscrição, e pode sair "
                        "diferente do cadastro. Se é a data de nascimento do candidato, remova "
                        "este fato e acrescente um do tipo “Data de nascimento, do cadastro”.",
                        f"{base}{_caminho_da_entidade('declaredFacts', fato, ordem)}/type",
                    )
                )
    return achados


def _arredondamento_do_marco(marco, caminho) -> list[ValidationFinding]:
    """A regra precisa estar completa **na publicação**, e não no dia em que alguém a executa.

    Sem esta recusa, um marco sem arredondamento declarado publicaria uma regra que só fica
    completa quando o cálculo escolhe um padrão — e aí o padrão seria do código, não do Edital
    (FR-068).
    """
    from processo_seletivo.classificacao.domain.combinacao import (
        RegraIncompleta,
        arredondamento_publicado,
    )

    # **Sob sorteio declarado, a ausência é a resposta certa** (067, ED-03, FR-1311). A ordem
    # sorteada não vem de nota, e não há o que arredondar: exigir a declaração obrigava quem elabora
    # a publicar uma conta que não existe — a auditoria de 08/10/2026 só montou o cenário A assim, e
    # o documento a imprimia. O declarado continua conferido na forma (FR-1312), como o desfecho de
    # empate sob sorteio (`FR-928`): só a ausência fica livre. A forma é a **declarada**
    # (`declara_sorteio`, D-004) — o marco do acervo que não a declara continua exigindo.
    if marcos.declara_sorteio(marco) and not _arredondamento_declarado(marco):
        return []
    try:
        arredondamento_publicado(marco)
    except RegraIncompleta as falta:
        return [
            ValidationFinding(
                Severity.BLOCKING_ERROR,
                "milestone_rounding_invalid",
                str(falta),
                f"{caminho}/rounding",
            )
        ]
    return []


def _arredondamento_declarado(marco) -> bool:
    """Algum dos dois campos do arredondamento foi declarado? `{}`, ou `None` nos dois, não é."""
    arredondamento = marco.get("rounding")
    if not isinstance(arredondamento, dict):
        return arredondamento is not None
    return any(arredondamento.get(campo) is not None for campo in ("scale", "mode"))


def _divisor_do_marco(marco, etapas, caminho) -> list[ValidationFinding]:
    """Operação que divide pela soma dos pesos precisa de soma diferente de zero (FR-073).

    Recusar aqui é o que separa **regra inválida do Edital** de **ausência de dado do
    participante**. Sem isto, o cálculo devolveria "não classificável" para todo mundo, e quem
    lesse a ordem concluiria que os participantes é que estavam incompletos.
    """
    from processo_seletivo.classificacao.domain.combinacao import divide_pela_soma_dos_pesos

    if not divide_pela_soma_dos_pesos(marco):
        return []
    soma = Decimal("0")
    parcelas = 0
    for etapa_id in marco.get("stages") or []:
        etapa = etapas.get(etapa_id) or {}
        if etapa.get("forma") == "DECISORIA":
            continue
        parcelas += 1
        peso = etapa.get("weight")
        if peso is not None:
            soma += Decimal(str(peso))
    # Marco sem parcela numérica não divide coisa alguma: a pontuação combinada é nula, e não há
    # divisor a exigir (FR-077). Recusá-lo aqui impediria uma ordenação legítima.
    if parcelas == 0 or soma != 0:
        return []
    return [
        ValidationFinding(
            Severity.BLOCKING_ERROR,
            "milestone_zero_divisor",
            "A operação do marco divide pela soma dos pesos, e as Etapas enumeradas somam zero: "
            "não há divisor.",
            f"{caminho}/operation",
        )
    ]


def _coerencia_dos_marcos(snapshot: dict) -> list[ValidationFinding]:
    """O marco só é executável se o que ele aponta existir e puder ser apontado (015, D-001).

    Três recusas, e as três dependem do **conteúdo inteiro** — por isso vivem aqui, e não na
    validação de elaboração do Perfil, que enxerga só o Perfil:

    - Etapa enumerada que não existe no mesmo conteúdo: o marco somaria o que ninguém publicou;
    - Etapa enumerada que não é classificatória: o Edital declarou que ela não classifica, e
      contá-la seria o sistema contradizendo o Edital (FR-010);
    - critério que aponta Etapa ou fato inexistente (FR-017). É **aqui** que o critério pendurado é
      impedido, e é por isso que ele não é estado que a tela precise tratar depois: uma Retificação
      que remova a Etapa enumerada sem ajustar o marco não publica (FR-043).

    Pelo mesmo caminho de `_faixa_do_percentual`: função dedicada, porque `COLECOES_PUBLICADAS` só
    percorre coleções de raiz e não desce para dentro do Perfil.
    """
    findings = []
    etapas = {
        etapa.get("id"): etapa
        for etapa in (snapshot.get("stages") or [])
        if isinstance(etapa, dict)
    }
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = _caminho_da_entidade("profiles", perfil, posicao)
        fatos = {
            fato.get("id") for fato in (perfil.get("declaredFacts") or []) if isinstance(fato, dict)
        }
        findings.extend(_ampla_concorrencia_declarada(perfil, base=base))
        findings.extend(_reversao_declarada(perfil, base=base))
        findings.extend(_forma_de_convocacao_declarada(perfil, base))
        findings.extend(_corte_em_dois_marcos(perfil, base=base))
        for indice, marco in enumerate(perfil.get("classificationMilestones") or []):
            if not isinstance(marco, dict):
                continue
            chave = marco.get("id")
            dentro = f"id={chave}" if isinstance(chave, str) and chave else str(indice)
            caminho = f"{base}/classificationMilestones/{dentro}"
            findings.extend(_arredondamento_do_marco(marco, caminho))
            # **A exigência de Etapa é condicionada à forma da ordem** (030, FR-432), pela mesma
            # regra que a elaboração aplica em `editais/domain/perfis` — e a regra é a mesma
            # função, não uma cópia. O marco de sorteio que precede a análise documental não tem
            # Etapa a enumerar, e recusá-lo aqui contradizia a ajuda da própria tela.
            #
            # **Marco que não declara a forma continua exigindo Etapa**: é o que todo Edital
            # publicado antes desta feature afirma, e afrouxar sobre ele mudaria o já publicado.
            if not marco.get("stages") and marcos.exige_etapa(
                marco.get("orderProduction") or "",
                metodo_declarado=bool(marco.get("drawMethod")),
            ):
                findings.append(
                    ValidationFinding(
                        Severity.BLOCKING_ERROR,
                        "milestone_without_stage",
                        "O marco classificatório ordena pela pontuação e não enumera Etapa "
                        "alguma: sem Etapa não há pontuação a combinar, e a ordem não sai.",
                        f"{caminho}/stages",
                    )
                )
            findings.extend(_divisor_do_marco(marco, etapas, caminho))
            findings.extend(
                _regra_de_corte_do_marco(marco, perfil=perfil, etapas=etapas, caminho=caminho)
            )
            for etapa_id in marco.get("stages") or []:
                etapa = etapas.get(etapa_id)
                # Peso é cobrado de **parcela**, e não de porta: a Etapa decisória não soma, e
                # exigir peso dela seria exigir a declaração de um número que a regra não usa
                # (FR-067, FR-074).
                if (
                    etapa is not None
                    and etapa.get("forma") != "DECISORIA"
                    and etapa.get("weight") is None
                ):
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "milestone_stage_without_weight",
                            "O marco enumera uma Etapa sem peso declarado. Quem enumera declara o "
                            "peso: ausência não é equivalência, e o cálculo não a interpreta.",
                            f"{caminho}/stages",
                        )
                    )
                if etapa is None:
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "milestone_stage_missing",
                            "O marco classificatório enumera uma Etapa que não existe no Edital.",
                            f"{caminho}/stages",
                        )
                    )
                elif not etapa.get("classificatory"):
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "milestone_stage_not_classificatory",
                            "O marco classificatório enumera uma Etapa que o Edital não publicou "
                            "como classificatória.",
                            f"{caminho}/stages",
                        )
                    )
            for criterio in marco.get("tiebreakers") or []:
                if not isinstance(criterio, dict):
                    continue
                parametros = criterio.get("parameters") or {}
                alvo_etapa = parametros.get("stageId")
                if alvo_etapa is not None and alvo_etapa not in etapas:
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "tiebreaker_stage_missing",
                            "Um critério de desempate aponta Etapa que não existe no Edital.",
                            f"{caminho}/tiebreakers",
                        )
                    )
                alvo_fato = parametros.get("factId")
                if alvo_fato is not None and alvo_fato not in fatos:
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "tiebreaker_fact_missing",
                            "Um critério de desempate aponta fato declarado que não existe "
                            "no Perfil.",
                            f"{caminho}/tiebreakers",
                        )
                    )
                if not (parametros.get("stageId") or parametros.get("factId")):
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "tiebreaker_without_target",
                            "Um critério de desempate não declara o que compara: falta a Etapa ou "
                            "o fato declarado que ele consome.",
                            f"{caminho}/tiebreakers",
                        )
                    )
                if not criterio.get("whenMissing"):
                    findings.append(
                        ValidationFinding(
                            Severity.BLOCKING_ERROR,
                            "tiebreaker_missing_behaviour",
                            "Um critério de desempate não declara o que fazer quando o valor "
                            "que ele consome não existe.",
                            f"{caminho}/tiebreakers",
                        )
                    )
    return findings


def _marco_nomeado(marco) -> str:
    """Como a recusa chama o marco (014, FR-182, UX-025).

    O `code` é o que quem elabora digitou e o que o documento publica; o identificador só aparece
    quando não há código, porque uma recusa que diga um UUID não diz nada a quem vai corrigi-la. O
    percurso E2E encontrou as cinco recusas da regra de corte mudas quanto ao marco: num Perfil com
    três marcos, "a regra de corte não declara o desfecho" não dizia **qual** abrir (E2E14-002).
    """
    return str(marco.get("code") or marco.get("name") or marco.get("id") or "sem código")


def _regra_de_corte_do_marco(marco, *, perfil, etapas, caminho) -> list[ValidationFinding]:
    """As declarações que o sistema não pode concluir por ninguém (014, FR-182, FR-224, FR-226).

    Quatro dos seis campos da regra existem porque **não há padrão honesto** para eles. Resolver a
    ausência por conta própria afirmaria norma que ninguém escreveu — e as duas saídas fáceis do
    empate são o exemplo: admitir o excedente entrega à Etapa seguinte mais gente do que a comissão
    dimensionou, e parar no alvo corta alguém por desempate que a norma não previu.
    """
    from processo_seletivo.classificacao.domain import faixa

    regra = marco.get("cutRule")
    if not regra:
        return []
    nomeado = _marco_nomeado(marco)
    findings = _forma_do_alvo(regra, caminho=caminho, nomeado=nomeado)
    # **Sob sorteio, o empate na última posição não existe** (051, FR-928): a ordem sorteada é
    # total, e ninguém divide posição com ninguém. Cobrar a declaração era cobrar a resposta a uma
    # pergunta sem efeito — e o cartão já não a faz. Declarada, continua conferida: um valor fora
    # do vocabulário é erro em qualquer marco.
    sorteia = marcos.ordena_por_sorteio(
        marco.get("orderProduction") or "", metodo_declarado=bool(marco.get("drawMethod"))
    )
    if (not sorteia or regra.get("tieOutcome")) and (
        regra.get("tieOutcome") not in faixa.DESFECHOS_DE_EMPATE
    ):
        findings.append(
            _impeditivo(
                "cut_rule_sem_desfecho_de_empate",
                f"A regra de corte do marco {nomeado} não declara o que acontece com o empate que "
                "atravessa a última posição da faixa. O sistema não escolhe por ela.",
                f"{caminho}/cutRule/tieOutcome",
            )
        )
    if regra.get("continuation") not in faixa.POLITICAS_DE_CONTINUACAO:
        findings.append(
            _impeditivo(
                "cut_rule_sem_politica_de_continuacao",
                f"A regra de corte do marco {nomeado} não declara se este Edital admite "
                "continuação além da faixa publicada.",
                f"{caminho}/cutRule/continuation",
            )
        )
    declarada = regra.get("governedStage")
    if not declarada:
        findings.append(
            _impeditivo(
                "cut_rule_sem_etapa_governada",
                f"A regra de corte do marco {nomeado} não declara qual Etapa o corte alimenta. Ela "
                "não é inferida de lugar nenhum: declare a Etapa, ou declare que este corte não "
                "governa nenhuma.",
                f"{caminho}/cutRule/governedStage",
            )
        )
    elif declarada != faixa.SEM_ETAPA_GOVERNADA:
        if str(declarada) not in etapas:
            findings.append(
                _impeditivo(
                    "cut_rule_com_etapa_inexistente",
                    f"A regra de corte do marco {nomeado} declara governar uma Etapa que este "
                    "Edital não publica.",
                    f"{caminho}/cutRule/governedStage",
                )
            )
        # **A guarda é de circularidade, e não de ordem** (FR-229). Num marco cuja ordem é computada
        # a partir de Etapas, governar uma das Etapas que a alimentam fecharia laço: o universo da
        # ordem passaria a depender do corte que ela mesma produz. Num marco que ordena por sorteio
        # não há laço — a ordem vem da relação de habilitados —, e governar a Etapa que o marco
        # enumera é o **caso normal**: é a forma do 77/2026, em que não existe Etapa avaliada antes
        # do sorteio e a única que existe é a análise documental que o corte alimenta. Uma guarda
        # escrita como "a Etapa governada deve suceder a ordem do marco" tornaria aquele Edital
        # impublicável.
        # A pergunta "este marco ordena por sorteio?" passou a ter resposta declarada (030,
        # FR-413), e é `editais/domain/marcos` que a responde — aqui e nos demais leitores. Ler a
        # presença do método direto, como esta linha fazia, era a inferência que a FR-413 veio
        # substituir: ela não distingue *não sorteia* de *sorteia e ainda não declarei o método*.
        elif not marcos.ordena_por_sorteio(
            marco.get("orderProduction") or "", metodo_declarado=bool(marco.get("drawMethod"))
        ) and str(declarada) in {str(item) for item in (marco.get("stages") or [])}:
            findings.append(
                _impeditivo(
                    "cut_rule_com_etapa_circular",
                    f"A regra de corte do marco {nomeado} governa uma Etapa que alimenta a própria "
                    "ordem do marco: o universo da ordem passaria a depender do corte que ela "
                    "produz.",
                    f"{caminho}/cutRule/governedStage",
                )
            )
    findings.extend(_quadro_para_o_corte(regra, perfil=perfil, caminho=caminho, nomeado=nomeado))
    return findings


def _forma_do_alvo(regra, *, caminho, nomeado) -> list[ValidationFinding]:
    """A espécie e a aritmética do alvo, **também** na publicação (014, FR-179).

    Elas já são recusadas na elaboração, e repeti-las aqui não é redundância: a **Retificação não
    passa por `validate_profiles`**. `retificacoes.py` afere o conteúdo produzido apenas por
    `validate_for_publication`, e sem esta conferência uma Retificação poderia gravar
    `targetCount: -5` — ou nulo, com espécie fixa — e publicar. Na emissão, o alvo apurado viraria
    zero e o corte sairia com **ninguém** progredindo, em silêncio, sobre um Edital cuja norma
    publicada diz outra coisa. É a mesma razão pela qual a conferência da soma do quadro mora aqui.
    """
    from processo_seletivo.classificacao.domain import faixa

    especie = regra.get("targetKind")
    if especie not in faixa.ESPECIES_DE_ALVO:
        return [
            _impeditivo(
                "cut_rule_sem_especie_de_alvo",
                f"A regra de corte do marco {nomeado} não declara a espécie do alvo: uma "
                "quantidade fixa, ou a quantidade que o quadro de vagas do recorte publica.",
                f"{caminho}/cutRule/targetKind",
            )
        ]
    findings = []
    alvo = regra.get("targetCount")
    if especie == faixa.ALVO_FIXO and alvo is None:
        findings.append(
            _impeditivo(
                "cut_rule_sem_alvo",
                f"A regra de corte do marco {nomeado} declara alvo fixo e não diz quantos.",
                f"{caminho}/cutRule/targetCount",
            )
        )
    if especie == faixa.ALVO_DO_QUADRO and alvo is not None:
        findings.append(
            _impeditivo(
                "cut_rule_com_alvo_duplicado",
                f"A regra de corte do marco {nomeado} deriva o alvo do quadro de vagas e ainda "
                "assim declara uma quantidade fixa: o alvo tem uma fonte só.",
                f"{caminho}/cutRule/targetCount",
            )
        )
    for campo in ("targetCount", "surplusCount"):
        valor = regra.get(campo)
        if valor is None:
            continue
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
            findings.append(
                _impeditivo(
                    "cut_rule_com_quantidade_invalida",
                    f"As quantidades da regra de corte do marco {nomeado} devem ser números "
                    "inteiros não negativos.",
                    f"{caminho}/cutRule/{campo}",
                )
            )
    return findings


def _quadro_para_o_corte(regra, *, perfil, caminho, nomeado) -> list[ValidationFinding]:
    """Alvo derivado exige linha de quadro para **todo recorte que o marco ordena** (014, FR-183).

    A `025` admite quadro parcial de propósito, e a regra de corte é do **marco**, que pode ordenar
    três listas. Sem esta conferência, um Edital com quadro parcial publicaria uma regra derivada
    inexequível na lista sem linha — e o defeito apareceria no dia da emissão, sob cronograma, com a
    correção dependendo de Retificação.

    **Os recortes são a linha geral e cada Modalidade que terá lista própria.** A Modalidade que o
    Perfil declara como **ampla concorrência** não é recorte próprio: a quantidade dela mora na
    linha geral, que é o recorte que o sorteio consulta, e dar-lhe linha seria declarar duas vezes o
    mesmo número (025, `FR-176`).

    Essa declaração é o que destrava a conferência no formato normal de Edital. A `R-006` da `025`
    registrou que identificar a ampla concorrência **casando o nome** seria decidir no plano uma
    questão que aquela spec deixou aberta — e continua certa. O que faltava era o Edital dizer qual
    é, e é o que `generalCompetitionModalityId` é: sem ele, exigir linha de toda Modalidade tornava
    impublicável o Edital que declara "Ampla concorrência" como Modalidade; com ele, a exigência
    vale inteira, sem heurística nenhuma.

    Linha **zerada** é declaração legítima e publica; o que impede é a ausência.
    """
    from processo_seletivo.classificacao.domain import faixa

    if regra.get("targetKind") != faixa.ALVO_DO_QUADRO:
        return []
    linhas = perfil.get("vacancyTable") or []
    declarados = {
        str(linha.get("modalityId")) if linha.get("modalityId") else None
        for linha in linhas
        if isinstance(linha, dict)
    }
    ampla = perfil.get("generalCompetitionModalityId")
    ampla = str(ampla) if ampla else None
    exigidos = [(None, "a ampla concorrência")]
    for modalidade in perfil.get("competitionModalities") or []:
        if not isinstance(modalidade, dict) or not modalidade.get("id"):
            continue
        identidade = str(modalidade["id"])
        if identidade == ampla:
            continue
        exigidos.append((identidade, modalidade.get("name") or identidade))
    return [
        _impeditivo(
            "cut_rule_sem_linha_de_quadro",
            f"A regra de corte do marco {nomeado} deriva o alvo do quadro de vagas, e não há linha "
            f"para {nome}.",
            f"{caminho}/cutRule/targetKind",
        )
        for chave, nome in exigidos
        if chave not in declarados
    ]


def _forma_de_convocacao_declarada(perfil, base) -> list[ValidationFinding]:
    """A forma declarada é uma das duas, ou nenhuma (019, `FR-287`).

    **Nulo é legítimo, e é o que todo Edital anterior ao degrau 15 afirma.** O que se recusa aqui é
    a forma **desconhecida**: publicada uma grafia que a `019` não interpreta, a convocação seria
    emitida por um canal que ninguém definiu — e convocação alcançada pela forma errada não tem
    conserto depois, porque publicação é ato imutável.
    """
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import FORMAS_DE_CONVOCACAO

    forma = perfil.get("callForm")
    if forma is None:
        return []
    caminho = f"{base}/callForm"
    if not isinstance(forma, str):
        return [_impeditivo(TIPO_INVALIDO, f"O item deveria ser texto em {caminho}.", caminho)]
    if forma not in FORMAS_DE_CONVOCACAO:
        return [
            _impeditivo(
                "call_form_unknown",
                f"A forma de convocação '{forma}' não é uma das declaráveis: o Edital comunica "
                "por publicação ou por mensagem individual.",
                caminho,
            )
        ]
    return []


def _reversao_declarada(perfil, *, base) -> list[ValidationFinding]:
    """A reversão declarada traz a espécie do gatilho, e pressupõe quadro (016, FR-249, FR-251).

    **Três recusas, e a ausência do objeto não é nenhuma delas.** `null` é declaração legítima —
    "este Edital não declara reversão" —, e o 57/2026 prova por que ela tem de ser respeitada: o
    item 4.5 dele proíbe por escrito o remanejamento entre cursos.

    **Objeto sem `kind` não vira espécie padrão.** Os dois Editais da amostra escrevem o gatilho de
    modo diferente — o 28/2026 reverte "havendo ausência de candidatos aprovados", o 57/2026 "na
    hipótese do não preenchimento total" —, e escolher por eles fixaria em ato publicado uma decisão
    de norma. Vaga revertida sob a leitura larga num Edital que manda a estreita é vaga que saiu do
    recorte reservado sem fundamento.

    **E reverter pressupõe quantidade por recorte**: declarar reversão num Perfil sem quadro é regra
    inexequível, e regra publicada inexequível é o que a `014` já recusou a publicar.
    """
    from processo_seletivo.ocupacao.domain.nomes import ESPECIES_DE_REVERSAO

    objeto = perfil.get("vacancyReversion")
    if objeto is None:
        return []
    caminho = f"{base}/vacancyReversion"
    if not isinstance(objeto, dict):
        return [_impeditivo(TIPO_INVALIDO, f"O item deveria ser objeto em {caminho}.", caminho)]
    especie = objeto.get("kind")
    if not especie:
        return [
            _impeditivo(
                "vacancy_reversion_kind_required",
                "O Perfil declara reversão de vaga sem dizer sob qual gatilho: declare por "
                "esgotamento da lista reservada ou por saldo não preenchido.",
                f"{caminho}/kind",
            )
        ]
    if especie not in ESPECIES_DE_REVERSAO:
        return [
            _impeditivo(
                "vacancy_reversion_kind_unknown",
                f"O gatilho de reversão '{especie}' não é um dos declaráveis.",
                f"{caminho}/kind",
            )
        ]
    if not (perfil.get("vacancyTable") or []):
        return [
            _impeditivo(
                "vacancy_reversion_sem_quadro",
                "O Perfil declara reversão de vaga e não publica quadro: não há quantidade por "
                "recorte a reverter.",
                caminho,
            )
        ]
    return []


def _ampla_concorrencia_declarada(perfil, *, base) -> list[ValidationFinding]:
    """A Modalidade declarada como ampla concorrência existe, e não tem linha própria (014, D-014).

    Duas recusas, e as duas são de coerência do que o próprio Perfil publica: apontar Modalidade que
    ele não declara deixaria a conferência do alvo derivado exigindo linha de um recorte que não
    existe, e dar linha à ampla concorrência declararia duas vezes o mesmo número — a quantidade
    dela já está na linha geral.
    """
    ampla = perfil.get("generalCompetitionModalityId")
    if not ampla:
        return _ampla_por_declarar(perfil, base=base)
    ampla = str(ampla)
    modalidades = {
        str(item.get("id"))
        for item in perfil.get("competitionModalities") or []
        if isinstance(item, dict) and item.get("id")
    }
    if ampla not in modalidades:
        return [
            _impeditivo(
                "general_competition_modality_unknown",
                "O Perfil declara como ampla concorrência uma Modalidade que ele não publica.",
                f"{base}/generalCompetitionModalityId",
            )
        ]
    tem_linha = any(
        isinstance(linha, dict) and str(linha.get("modalityId") or "") == ampla
        for linha in perfil.get("vacancyTable") or []
    )
    if not tem_linha:
        return []
    return [
        _impeditivo(
            "general_competition_modality_with_row",
            "A Modalidade declarada como ampla concorrência tem linha própria no quadro de vagas, "
            "e a quantidade dela já está na linha geral.",
            f"{base}/vacancyTable",
        )
    ]


def _ampla_por_declarar(perfil, *, base) -> list[ValidationFinding]:
    """O Perfil declara Modalidade e não diz qual delas é a da ampla concorrência (027, FR-325).

    **É advertência própria, e não a mesma da lista sem linha**, porque o ato que a resolve é outro:
    esta se resolve escolhendo num campo que já existe, aquela escrevendo uma quantidade. Somar os
    dois casos numa frase só mandaria metade das pessoas ao lugar errado.

    **E é o que a `025` prometeu e não teve como cumprir.** A FR-176 dela diz que o sistema deve
    advertir — e não recusar — sobre a Modalidade que o Edital *usa como* ampla concorrência, porque
    identificá-la exigiria casar o nome, e a `R-006` recusou isso por escrito: "Ampla concorrência",
    "AC", "Ampla Concorrência" e "ampla" são o mesmo recorte para quem lê e quatro cadeias
    diferentes para quem compara. O que faltava era o Edital **dizê-lo**, e o campo existe desde a
    `014`.

    O custo de não declarar é concreto: toda Modalidade não apontada conta como lista reservada, de
    modo que a que serve de ampla concorrência passa a exigir linha própria — e a quantidade dela
    mora na linha geral, onde a apuração a procura.
    """
    declaradas = [
        modalidade
        for modalidade in perfil.get("competitionModalities") or []
        if isinstance(modalidade, dict) and modalidade.get("id")
    ]
    if not declaradas:
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        ValidationFinding(
            Severity.WARNING,
            "general_competition_modality_undeclared",
            # **Conferência, e não falta** (225, FR-12718). A frase dizia que o Perfil "não declara
            # qual delas é" a da ampla, e a Revisão, ao lado, "nenhuma Modalidade — a ampla
            # concorrência é só a linha geral do quadro". "Nenhuma" é resposta certa, e o rascunho
            # não a distingue do campo intocado: a frase precisa servir aos dois.
            f"O Perfil '{rotulo}' declara {len(declaradas)} Modalidade(s), e nenhuma está apontada "
            "como a da ampla concorrência: todas contam como lista reservada, cada uma com a sua "
            "linha no quadro, e a ampla é só a linha geral. Se é isso, não há o que fazer. Se uma "
            "delas é a da ampla concorrência, aponte-a na etapa Perfis.",
            f"{base}/generalCompetitionModalityId",
        )
    ]


def _corte_em_dois_marcos(perfil, *, base) -> list[ValidationFinding]:
    """Duas regras de corte do mesmo Perfil não governam a mesma Etapa (014, R-006).

    A Etapa governada decide quem participa dela, e duas declarações com alvos distintos não têm
    desempate possível. Não se escolhe uma: recusa-se o Edital que as publica. Unir as faixas
    aplicaria a soma de dois alvos que ninguém publicou, e "o marco de maior ordem vence" inventaria
    precedência normativa.

    **É dentro do Perfil**, e não do Edital: a Etapa é do Edital e alcança todos os Perfis, mas cada
    inscrição pertence a um Perfil só, e é a regra dele que a governa.
    """
    from processo_seletivo.classificacao.domain import faixa

    governadas = {}
    for marco in perfil.get("classificationMilestones") or []:
        if not isinstance(marco, dict):
            continue
        etapa = faixa.etapa_governada(marco.get("cutRule"))
        if etapa:
            governadas.setdefault(etapa, []).append(marco.get("code") or marco.get("id"))
    return [
        _impeditivo(
            "cut_rule_em_dois_marcos_da_mesma_etapa",
            f"Os marcos {' e '.join(str(item) for item in marcos)} declaram governar a mesma "
            "Etapa, com regras de corte que podem divergir.",
            f"{base}/classificationMilestones",
        )
        for etapa, marcos in governadas.items()
        if len(marcos) > 1
    ]


def _faixa_do_percentual(snapshot: dict) -> list[ValidationFinding]:
    """FR-030 vale também **depois** da publicação.

    A forma declarada confere que cada item de `competitionModalities` é objeto e nada dentro dele
    — decisão registrada em `PERFIL_PUBLICADO`, e mantida. O efeito é que a faixa do percentual
    valia na gravação do rascunho e deixava de valer na Retificação, que é justamente onde o
    conteúdo muda depois de público: publicava-se por Retificação uma cota de zero por cento, ou de
    cento e cinquenta, que a interface e a API de rascunho recusam.

    A regra é a mesma de `validate_normative_rule`, invocada aqui e não reescrita: duas cópias da
    faixa divergiriam, e é exatamente por não repetir a regra que esta verificação não vira um
    segundo domínio.
    """
    findings = []
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = _caminho_da_entidade("profiles", perfil, posicao)
        modalidades = perfil.get("competitionModalities")
        if not isinstance(modalidades, list):
            continue
        for indice, modalidade in enumerate(modalidades):
            if not isinstance(modalidade, dict):
                continue
            regra = modalidade.get("normativeRule")
            if not isinstance(regra, dict):
                continue
            chave = modalidade.get("id")
            dentro = f"id={chave}" if isinstance(chave, str) and chave else str(indice)
            caminho = f"{base}/competitionModalities/{dentro}"
            try:
                validate_normative_rule(regra)
            except ProfileValidationError as exc:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"{exc} Em {caminho}/normativeRule/percentage.",
                        f"{caminho}/normativeRule/percentage",
                    )
                )
    return findings


def _faixa_do_teto(snapshot: dict) -> list[ValidationFinding]:
    """O teto de inscrições por candidato vale também **depois** da publicação (015, FR-063).

    A mesma razão de `_faixa_do_percentual`, e o mesmo remédio. A composição recusa teto abaixo de
    1 (`editais/application/teto.py`), mas a Retificação convertia o campo por `int()` e publicava
    `0` ou negativo — e com `0` o envio recusa a primeira inscrição de todo mundo, sob um Edital que
    anuncia o período aberto (RC-12, registro pré-piloto de 28/09). A regra é a de
    `teto_declarado`, invocada aqui e não reescrita.

    A ausência é *sem limite* (FR-063) e passa: retificar o teto para vazio é retirá-lo.
    """
    try:
        teto_declarado(snapshot.get("maxInscricoesPorCandidato"))
    except DomainError as exc:
        return [_impeditivo(RESTRICAO_VIOLADA, exc.detail, "maxInscricoesPorCandidato")]
    return []


def _forma_da_pergunta_do_municipio(snapshot: dict) -> list[ValidationFinding]:
    """A pergunta sobre o município é `true` ou `false`, e nada mais (205, FR-10900).

    A tela e o comando só gravam os dois; esta é a guarda do que chegar por outro canal. Um texto
    ali seria lido como "não" por quem pergunta e como "sim" por quem lê o Edital. A chave ausente
    passa: é o conteúdo anterior ao degrau 30.
    """
    if isinstance(snapshot.get(residencia.CHAVE, False), bool):
        return []
    return [
        _impeditivo(
            RESTRICAO_VIOLADA,
            "A escolha de solicitar o município e o estado do candidato só pode ser sim ou não.",
            residencia.CHAVE,
        )
    ]


def _coerencia_dos_grupos(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Os grupos de prioridade, os marcos que os usam e a Etapa que os comprova (204, T-008).

    **Vale também na Retificação**, como toda coerência daqui: a composição já recusa o grupo sem
    nome, mas a Retificação edita o texto dele por outro caminho, e o conteúdo consolidado só passa
    por esta conferência.

    As duas advertências só falam na publicação: a da Etapa da comprovação, porque sem ela o
    registro do grupo comprovado fica indisponível (FR-10830), e a do marco que governa Etapa sem
    prioridade (FR-10811). Lembrar delas a cada correção de prazo seria ruído.
    """
    findings = _forma_dos_grupos(snapshot)
    declarados = grupos.tem_grupos(snapshot)
    for perfil in snapshot.get("profiles") or []:
        if not isinstance(perfil, dict):
            continue
        for marco in perfil.get("classificationMilestones") or []:
            if isinstance(marco, dict):
                findings.extend(
                    _grupos_no_marco(snapshot, perfil, marco, declarados=declarados, ato=ato)
                )
    comprovam = [
        etapa
        for etapa in snapshot.get("stages") or []
        if isinstance(etapa, dict) and etapa.get(grupos.CHAVE_DA_ETAPA) is True
    ]
    if len(comprovam) > 1:
        nomes = " e ".join(f"«{etapa.get('name') or ''}»" for etapa in comprovam)
        findings.append(
            _impeditivo(
                "more_than_one_group_proof_stage",
                f"As Etapas {nomes} estão marcadas como a da comprovação do grupo. O grupo se "
                "comprova numa Etapa só: deixe a marca em uma delas.",
                f"/stages/id={comprovam[1].get('id')}/{grupos.CHAVE_DA_ETAPA}",
            )
        )
    if comprovam and not declarados:
        findings.append(
            _impeditivo(
                "group_proof_stage_without_groups",
                f"A Etapa «{comprovam[0].get('name') or ''}» está marcada como a da comprovação do "
                "grupo, e este Edital não declara grupos de prioridade. Retire a marca, ou declare "
                "os grupos.",
                f"/stages/id={comprovam[0].get('id')}/{grupos.CHAVE_DA_ETAPA}",
            )
        )
    if declarados and not comprovam and ato == ATO_DE_PUBLICACAO:
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                "priority_groups_without_proof_stage",
                "Nenhuma Etapa está marcada como a da comprovação do grupo. Sem ela, quem declarar "
                "um grupo que não é o seu concorre nele até o fim: o GPS não oferece onde "
                "registrar o grupo comprovado.",
                # A marca se declara na Etapa, e é para lá que o link da Revisão leva.
                "/stages",
            )
        )
    return findings


def _forma_dos_grupos(snapshot) -> list[ValidationFinding]:
    """Nome e definição presentes, nome e posição únicos, e nunca um grupo só (FR-10802)."""
    declarados = grupos.do_edital(snapshot)
    findings, nomes, posicoes = [], set(), set()

    def recusar(mensagem, caminho):
        findings.append(_impeditivo("priority_group_incomplete", mensagem, caminho))

    if 0 < len(declarados) < grupos.MINIMO:
        recusar(
            "O Edital declara um grupo de prioridade só, e com um não há prioridade a ordenar. "
            "Acrescente o segundo grupo, ou retire este.",
            f"/{grupos.CHAVE_DA_RAIZ}",
        )
    for ordem, grupo in enumerate(declarados, start=1):
        base = f"/{grupos.CHAVE_DA_RAIZ}/id={grupo.get('id')}"
        nome = " ".join(str(grupo.get("name") or "").split())
        if not nome:
            recusar(f"O {ordem}º grupo de prioridade está sem nome.", f"{base}/name")
        elif len(nome) > grupos.MAXIMO_DO_NOME:
            recusar(
                f"O nome do {ordem}º grupo de prioridade tem mais de {grupos.MAXIMO_DO_NOME} "
                "caracteres. Deixe no nome só o que identifica o grupo, e o resto na definição.",
                f"{base}/name",
            )
        elif (normalizado := grupos.normalizar_nome(nome)) in nomes:
            recusar(f"Dois grupos de prioridade têm o nome «{nome}».", f"{base}/name")
        else:
            nomes.add(normalizado)
        if not str(grupo.get("definition") or "").strip():
            recusar(
                f"O grupo de prioridade «{nome or ordem}» está sem definição: é por ela que o "
                "candidato escolhe.",
                f"{base}/definition",
            )
        if grupo.get("position") in posicoes:
            recusar(
                f"Dois grupos de prioridade ocupam a posição {grupo.get('position')}. A posição é "
                "a ordem de prioridade, e não admite empate.",
                f"{base}/position",
            )
        posicoes.add(grupo.get("position"))
    return findings


def _grupos_no_marco(snapshot, perfil, marco, *, declarados, ato) -> list[ValidationFinding]:
    """A prioridade do marco contra os grupos do Edital (FR-10811, FR-10831)."""
    from processo_seletivo.classificacao.domain import faixa

    caminho = (
        f"/profiles/id={perfil.get('id')}/classificationMilestones/id={marco.get('id')}"
        f"/{grupos.CHAVE_DO_MARCO}"
    )
    nomeado = f"{_marco_nomeado(marco)} do Perfil {perfil.get('code') or perfil.get('name') or ''}"
    declarada = marco.get(grupos.CHAVE_DO_MARCO, False)
    if not isinstance(declarada, bool):
        return [
            _impeditivo(
                TIPO_INVALIDO,
                f"A prioridade por grupo do marco {nomeado} só pode ser sim ou não.",
                caminho,
            )
        ]
    if not declarados:
        if not declarada:
            return []
        return [
            _impeditivo(
                "group_priority_without_groups",
                f"O marco {nomeado} tem prioridade por grupo, e este Edital não declara grupos de "
                "prioridade. Declare os grupos, ou retire a prioridade do marco.",
                caminho,
            )
        ]
    governada = faixa.etapa_governada(marco.get("cutRule"))
    terminal = governada is None
    # **Ordem sorteada não conhece grupo.** A posição sai da relação de habilitados e da semente, e
    # não da nota: aceitar a prioridade ali publicaria uma regra que o cálculo não executa. Nenhum
    # dos editais com grupos sorteia; recusar é o que impede a regra de falhar em silêncio.
    sorteia = marcos.marco_ordena_por_sorteio(
        snapshot, perfil_id=perfil.get("id"), marco_id=marco.get("id")
    )
    if (declarada or terminal) and sorteia:
        return [
            _impeditivo(
                "group_priority_over_draw",
                f"O marco {nomeado} ordena por sorteio, e a prioridade por grupo só existe na "
                "ordem por pontuação. Ordene o marco pela pontuação, ou retire os grupos do "
                "Edital.",
                caminho,
            )
        ]
    if terminal and not declarada:
        return [
            _impeditivo(
                "terminal_milestone_without_group_priority",
                f"O marco {nomeado} decide a vaga e não tem prioridade por grupo. Num Edital com "
                "grupos, a ordem dos grupos vale até a vaga: marque a prioridade por grupo neste "
                "marco.",
                caminho,
            )
        ]
    if declarada or ato != ATO_DE_PUBLICACAO:
        return []
    # **Advertência, e nunca recusa**: a prioridade do marco que governa Etapa é escolha do Edital
    # (FR-10811). O documento publica a exceção (`grupos.clausula`), e quem publica precisa saber
    # que ela existe — a caixa desmarcada por esquecimento tem a mesma cara da escolhida.
    etapa = next(
        (
            str(item.get("name") or "")
            for item in snapshot.get("stages") or []
            if isinstance(item, dict) and str(item.get("id")) == governada
        ),
        "",
    )
    da_vaga = " e quem é chamado para a vaga" if grupos.decide_a_vaga(perfil, marco) else ""
    saida = (
        "A ordem por sorteio não admite essa prioridade."
        if sorteia
        else "Se a ordem dos grupos deve valer ali, marque a prioridade por grupo neste marco."
    )
    return [
        ValidationFinding(
            Severity.WARNING,
            "intermediate_milestone_without_group_priority",
            f"O marco {nomeado} decide quem vai à Etapa «{etapa}»{da_vaga}, e não tem prioridade "
            "por grupo: quem é de um grupo pode ser convocado antes de quem é dos grupos "
            f"anteriores, e o documento do Edital publica essa exceção. {saida}",
            caminho,
        )
    ]


# A Etapa que não referencia Evento nenhum (045, `FR-739`, `UX-086`). Código **próprio**, e não o
# `field_constraint_violated` da referência inexistente: `advertencias_do_ato` descarta aviso cujo
# código coincida com o de um impeditivo, e o invariante da declaração única prende que os dois
# conjuntos não se cruzem.
ETAPA_SEM_EVENTO = "stage_without_schedule_event"


def _etapa_sem_evento(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Etapa sem vínculo com o Cronograma — aviso de composição, e nunca recusa.

    **Aviso, porque a ausência é publicável e legítima** (`022`, `FR-026`): a validação recusa a
    referência a Evento **inexistente** e admite a ausência de referência. Torná-la impeditiva
    mudaria o que o sistema aceita publicar, e esta feature não decide isso.

    **Era sinal da Atenção, e saiu de lá** (045, `D-003`). Na condução ele apontava para uma
    Retificação que não alcança o vínculo — `scheduleEventId` é estrutural (`026`) —, e aparecia
    para sempre, sobre um fato que ninguém podia mudar. Seis dos quinze sinais do gestor, em 20/09.
    O momento em que a ausência se corrige sem custo é a composição, e é aqui que ela é dita.

    **Só no ato de publicação.** Na Retificação o aviso seria o mesmo beco com outra roupa: o
    vínculo não se retifica, e a tela da Retificação não o oferece.

    A ausência é dita nesses termos, e **nunca** como atraso, espera ou progresso zero: a Etapa não
    tem situação temporal a receber (`022`, `UX-001`, cuja regra de apresentação vem para cá).
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []
    findings = []
    for posicao, item in enumerate(itens):
        if not isinstance(item, dict) or item.get("scheduleEventId"):
            continue
        caminho = _caminho_da_entidade("stages", item, posicao)
        # **A Etapa nomeada na própria mensagem** (`UX-086`), e o caminho só no `path`. A convenção
        # deste módulo é escrever o caminho e deixar a tela trocá-lo pelo nome — mas a submissão
        # pela API devolve a mensagem crua, e quem a lia recebia "A Etapa … em /stages/id=<uuid>".
        # O caminho continua inequívoco onde ele serve, no `path`, que é o que a tela usa para
        # levar à etapa do assistente.
        nome = str(item.get("name") or "").strip() or f"{posicao + 1}ª"
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                ETAPA_SEM_EVENTO,
                f"A Etapa «{nome}» não está vinculada a nenhum Evento do Cronograma.",
                f"{caminho}/scheduleEventId",
            )
        )
    return findings


# A Etapa classificatória que marco nenhum enumera (199, FR-10148). Código próprio pela mesma razão
# da Etapa sem Evento: `advertencias_do_ato` descarta aviso cujo código coincida com o de um
# impeditivo.
ETAPA_CLASSIFICATORIA_FORA_DOS_MARCOS = "classificatory_stage_outside_milestones"


def _etapa_classificatoria_fora_dos_marcos(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A nota de Etapa classificatória que nenhum marco usa — advertência, e nunca recusa (199).

    **Nasceu no teste visual do mapa** (21/12/2026, item 2 das oportunidades da `199`): no 76/2027,
    a Prova didática, "classificatória · peso 2", vinha depois do único marco, e a nota dela não
    entrava em classificação nenhuma. O mapa não podia dizê-lo, porque só põe no ponto o que a
    composição já adverte (D-009 da `199`); o usuário decidiu, em 21/12, que é advertência.

    **Advertência, porque pode ser intenção**: a Etapa que o Edital chama de classificatória e cuja
    nota só se publica, ou o marco que ainda vai ser declarado numa Retificação. Recusar mudaria o
    que o sistema aceita publicar, e isso não foi decidido.

    **"Usar" é enumerar ou desempatar.** A Etapa que só um critério de desempate compara contribui
    com a nota (114), e avisá-la seria falso: a pergunta é a de `etapas_que_a_ordem_le`, a mesma
    que o cálculo, o filtro da Supervisão e o recurso fazem. Governar pelo corte não conta: o corte
    decide quem participa da Etapa, e não usa a nota dela.

    **No Edital inteiro, e não por Perfil.** A Etapa é do Edital e alcança todos os Perfis, mas um
    Perfil pode legitimamente classificar sem ela; avisar por Perfil diria a mesma Etapa uma vez por
    Perfil. **Sem marco nenhum, cala**: o Perfil sem marco já é recusa (032, FR-457), e um aviso por
    Etapa em cima dela seria a mesma causa repetida — e o rascunho que ainda não chegou ao passo
    Classificação veria um aviso a cada Etapa classificatória que acabou de compor.

    **A Etapa restrita fica de fora**: restrita e classificatória já é impeditivo da `163`, que diz
    o que resolve. **Só no ato de publicação**, como a Etapa sem Evento.
    """
    from processo_seletivo.classificacao.domain.desempate import etapas_que_a_ordem_le
    from processo_seletivo.editais.domain import alcance

    if ato != ATO_DE_PUBLICACAO:
        return []
    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []
    marcos = [
        marco for perfil in _perfis_bem_formados(snapshot) for marco in _marcos_bem_formados(perfil)
    ]
    if not marcos:
        return []
    usadas = {str(item) for marco in marcos for item in etapas_que_a_ordem_le(marco)}
    findings = []
    for posicao, item in enumerate(itens):
        if not isinstance(item, dict) or item.get("classificatory") is not True:
            continue
        if alcance.restrita(item) or str(item.get("id")) in usadas:
            continue
        nome = str(item.get("name") or "").strip() or f"{posicao + 1}ª"
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                ETAPA_CLASSIFICATORIA_FORA_DOS_MARCOS,
                f"A Etapa «{nome}» é classificatória, e nenhum marco a enumera: a nota dela não "
                "entra em classificação nenhuma. Enumere-a num marco na etapa Classificação, ou "
                "desmarque «Classificatória» na etapa Etapas.",
                f"{_caminho_da_entidade('stages', item, posicao)}/classificatory",
            )
        )
    return findings


# A Etapa de que nenhum ato do GPS depende, e a eliminatória que não elimina (225, FR-12715).
ETAPA_SEM_ATO_DEPENDENTE = "stage_without_dependent_act"
ELIMINATORIA_COM_MINIMA_ZERO = "eliminatory_stage_with_zero_minimum"


def _etapa_sem_ato_dependente(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A Etapa que nenhum ato lê — a "Atenção" do Edital publicado, dita antes de publicar (225).

    **Só na publicação**, como a Etapa sem Evento: depois dela a Etapa não se retira, e quem conduz
    já lê a mesma frase no Centro do Edital.

    **Cala onde outro achado já diz a causa**: a que não terá Resultado, a classificatória que
    nenhum marco enumera, e o Edital que ainda não tem marco nenhum. Cala também na Etapa da
    comprovação do grupo (204), em que um ato do GPS se apoia sem ler o Resultado.

    **Na Etapa restrita, a publicação própria não basta.** Ela é um ato que lê o resultado (185), e
    por isso o andamento a espera; mas o desfavorável só tira alguém da reserva quando a Etapa vem
    antes do horizonte do marco (164, FR-7027). É outra pergunta, e a frase é outra.
    """
    from processo_seletivo.editais.domain import alcance, expectativa
    from processo_seletivo.editais.domain.etapas import PUBLICACAO_PROPRIA
    from processo_seletivo.resultados.domain import efeito
    from processo_seletivo.resultados.domain.regra import impedimento_da_regra

    if ato != ATO_DE_PUBLICACAO or not isinstance(snapshot.get("stages"), list):
        return []
    etapas = [item for item in snapshot["stages"] if isinstance(item, dict)]
    perfis = [
        {**perfil, "classificationMilestones": _marcos_bem_formados(perfil)}
        for perfil in _perfis_bem_formados(snapshot)
    ]
    # A ordem torta é recusa própria da Etapa, e a progressão não se calcula sobre ela.
    if not any(perfil["classificationMilestones"] for perfil in perfis) or any(
        not isinstance(etapa.get("order") or 0, int) for etapa in etapas
    ):
        return []
    pelos_marcos = [
        {**etapa, PUBLICACAO_PROPRIA: False} if alcance.restrita(etapa) else etapa
        for etapa in etapas
    ]
    esperado = expectativa.expectativa_das_etapas({**snapshot, "stages": pelos_marcos}, perfis)
    ja_ditas = {
        achado.path.removesuffix("/classificatory")
        for achado in _etapa_classificatoria_fora_dos_marcos(snapshot, ato=ato)
    }
    findings = []
    for posicao, item in enumerate(snapshot["stages"]):
        if not isinstance(item, dict) or esperado.get(str(item.get("id"))) != (
            expectativa.SEM_EFEITO
        ):
            continue
        caminho = _caminho_da_entidade("stages", item, posicao)
        if (
            caminho in ja_ditas
            or impedimento_da_regra(item) is not None
            or item.get(grupos.CHAVE_DA_ETAPA) is True
        ):
            continue
        nome = str(item.get("name") or "").strip() or f"{posicao + 1}ª"
        if efeito.declara_efeito(item):
            # **Depois da classificação, ela vale para a vaga e para a chamada** (164, FR-7014), e
            # não para a lista já publicada: é a diferença que quem elabora precisa conhecer.
            mensagem = (
                f"A Etapa «{nome}» alcança só algumas Modalidades e vem depois da classificação: "
                "quem tiver resultado desfavorável não é chamado pela vaga reservada, mas continua "
                "na lista classificada que for publicada. Para que ele saia também da lista, a "
                "Etapa precisa vir antes da que o corte do marco alimenta, ou da última que a "
                "classificação enumera."
            )
        elif alcance.restrita(item):
            mensagem = (
                f"A Etapa «{nome}» alcança só algumas Modalidades, não é eliminatória, e nenhum "
                "marco lê o resultado dela: quem tiver resultado desfavorável continua nas listas, "
                "e a ocupação e a convocação o contam."
            )
        else:
            mensagem = (
                f"A Etapa «{nome}» {expectativa.SEM_EFEITO_NO_GPS}. Se ela deve decidir algo, "
                "ligue-a a um marco na etapa Classificação; se é só uma data do certame, como "
                "recurso ou convocação, declare-a como Evento no Cronograma, e não como Etapa."
            )
        findings.append(
            ValidationFinding(Severity.WARNING, ETAPA_SEM_ATO_DEPENDENTE, mensagem, caminho)
        )
    return findings


def _eliminatoria_com_minima_zero(snapshot: dict) -> list[ValidationFinding]:
    """A Etapa pontuada e eliminatória com nota mínima zero — advertência, e nunca recusa (225).

    Recusar seria afirmar norma: o Edital pode querer exatamente isso. Vale também na Retificação,
    porque a nota mínima se retifica.
    """
    from processo_seletivo.avaliacoes.domain.formas import Forma
    from processo_seletivo.avaliacoes.domain.previsao import forma_publicada
    from processo_seletivo.resultados.domain.regra import eliminatoria, nota_minima

    itens = snapshot.get("stages")
    findings = []
    for posicao, item in enumerate(itens if isinstance(itens, list) else []):
        if not eliminatoria(item) or forma_publicada(item) == Forma.DECISORIA:
            continue
        if nota_minima(item) != 0:
            continue
        nome = str(item.get("name") or "").strip() or f"{posicao + 1}ª"
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                ELIMINATORIA_COM_MINIMA_ZERO,
                f"A Etapa «{nome}» é eliminatória com nota mínima 0: toda nota alcança a mínima, e "
                "ninguém é eliminado pela nota. Se ela deve eliminar, declare a nota mínima; se "
                "não deve, desmarque «Eliminatória».",
                f"{_caminho_da_entidade('stages', item, posicao)}/minimumScore",
            )
        )
    return findings


# **Os termos técnicos que o candidato não lê** (171, FR-7330): a tabela de linguagem do estudo da
# verificação. O texto fixo das telas do candidato nunca os usa; o nome da Etapa é do Edital, e por
# isso aqui só se adverte (FR-7336). Por raiz, e sem acento, para casar "Heteroidentificação",
# "fenotípica" e "Aferição".
TERMOS_TECNICOS_DO_CANDIDATO = {
    "heteroidentifica": "heteroidentificação",
    "fenotip": "fenótipo",
    "aferi": "aferição",
    "indeferid": "indeferido",
}
NOME_DA_ETAPA_RESTRITA_COM_TERMO_TECNICO = "restricted_stage_name_with_technical_term"


def _nome_da_restrita_com_termo_tecnico(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A Etapa restrita cujo nome traz termo técnico — advertência, e nunca recusa (171, FR-7336).

    **Contextual, e sem sugerir nome**: a Etapa restrita pode ser a verificação da autodeclaração ou
    a perícia de pessoa com deficiência, e o GPS não sabe qual (`163`, decisão do usuário de 14/11).
    A mensagem diz o termo encontrado e por que importa: o candidato lê o nome no acompanhamento.
    Só na publicação, como a Etapa sem Evento: o nome não se retifica por esta tela.
    """
    from processo_seletivo.editais.domain import alcance
    from processo_seletivo.shared.texto import dobrar

    if ato != ATO_DE_PUBLICACAO:
        return []
    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []
    findings = []
    for posicao, item in enumerate(itens):
        if not isinstance(item, dict) or not alcance.restrita(item):
            continue
        nome = str(item.get("name") or "").strip()
        dobrado = dobrar(nome).lower()
        termo = next(
            (t for raiz, t in TERMOS_TECNICOS_DO_CANDIDATO.items() if raiz in dobrado), None
        )
        if termo is None:
            continue
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                NOME_DA_ETAPA_RESTRITA_COM_TERMO_TECNICO,
                f"O nome da etapa «{nome}» usa o termo «{termo}», e o candidato lê esse nome no "
                "acompanhamento. Se o Edital permitir, prefira um nome sem ele.",
                f"{_caminho_da_entidade('stages', item, posicao)}/name",
            )
        )
    return findings


# **Os fatos do conteúdo publicado que continuam ditos depois da publicação** (046, `FR-755`,
# `D-003`). Por nome, e só por decisão: a `045` levou a Etapa sem Evento da Atenção para a página
# do Edital (`FR-739`, `UX-086`), e a convergência de 20/09 vetou silenciá-la. Cada entrada é a
# função que **deriva** o fato, e não um código a filtrar da validação inteira: o Edital publicado
# não passa pela validação de publicabilidade (`FR-756`), nem para ser filtrado depois. Só entra
# fato que a Retificação não alcança — quem o lê monta o conteúdo do relacional, que guarda o estado
# do dia da publicação, e não a versão vigente.
FATOS_DO_CONTEUDO_PUBLICADO = {ETAPA_SEM_EVENTO: _etapa_sem_evento}


def fatos_do_conteudo_publicado(snapshot: dict) -> list[ValidationFinding]:
    """Os fatos da lista, e nada do juízo de publicabilidade (046, `FR-755`, `FR-756`)."""
    return [
        achado
        for derivar in FATOS_DO_CONTEUDO_PUBLICADO.values()
        for achado in derivar(snapshot, ato=ATO_DE_PUBLICACAO)
    ]


def _coerencia_das_etapas(snapshot: dict) -> list[ValidationFinding]:
    """Uma passagem, três conferências (FR-020 e FR-022).

    A forma declarada confere que `scheduleEventId` é um UUID, não que ele **exista**; e o padrão
    decimal descreve a forma de `weight` e `minimumScore`, não a faixa. As três coisas ficam aqui,
    onde a coleção já é percorrida.
    """
    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []

    eventos = {
        evento.get("id"): evento
        for evento in (snapshot.get("schedule") or [])
        if isinstance(evento, dict) and isinstance(evento.get("id"), str)
    }
    findings = []
    for posicao, item in enumerate(itens):
        if not isinstance(item, dict):
            continue
        caminho = _caminho_da_entidade("stages", item, posicao)
        referencia = item.get("scheduleEventId")
        publica_resultado = item.get("ownResultPublication", False)
        if type(publica_resultado) is not bool or (
            publica_resultado and not etapas_do_dominio.admite_publicacao_propria(item)
        ):
            findings.append(
                _impeditivo(
                    RESTRICAO_VIOLADA,
                    "A publicação própria exige uma Etapa decisória restrita por modalidade.",
                    f"{caminho}/ownResultPublication",
                )
            )
        elif publica_resultado:
            findings.extend(_cronograma_do_resultado_da_etapa(item, snapshot, eventos, caminho))
            from processo_seletivo.resultados.domain.regra import impedimento_da_regra

            impedimento = impedimento_da_regra(item)
            if impedimento:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"A Etapa precisa produzir resultado para ter publicação própria. "
                        f"{impedimento[1]}.",
                        f"{caminho}/ownResultPublication",
                    )
                )
        if referencia is not None and referencia not in eventos:
            findings.append(
                _impeditivo(
                    RESTRICAO_VIOLADA,
                    "A Etapa referencia um Evento que não existe no Cronograma, em "
                    f"{caminho}/scheduleEventId.",
                    f"{caminho}/scheduleEventId",
                )
            )
        for atributo, minimo, mensagem in (
            ("weight", None, "O peso da Etapa deve ser maior que zero em"),
            ("minimumScore", 0, "A nota mínima da Etapa não pode ser negativa em"),
            ("maximumScore", None, "A pontuação máxima da Etapa deve ser maior que zero em"),
        ):
            valor = _decimal_ou_none(item.get(atributo))
            fora = valor is not None and (valor <= 0 if minimo is None else valor < minimo)
            if fora:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"{mensagem} {caminho}/{atributo}.",
                        f"{caminho}/{atributo}",
                    )
                )
        # A aplicabilidade por forma (FR-119, FR-121). `Campo` valida um campo por vez e não
        # expressa isto: publicar `maximumScore = 100` numa Etapa que não pontua seria a regra
        # normativa fictícia que P-007 existe para impedir, e uma Etapa decisória sem rótulo
        # publicaria um juízo que ninguém sabe ler.
        #
        # **São três estados, e não dois.** O rótulo é exigido numa forma e proibido na outra; a
        # nota é proibida na decisória e apenas **admitida** na pontuada — Etapa pontuada sem nota
        # mínima nem máxima é legítima, e é o que FR-066 chama de limite não declarado. Tratar
        # "admitido" como "exigido" recusaria Edital que o sistema publica desde a 012.
        #
        # "Proibido" significa **nulo**, e nunca ausente: no conteúdo publicado toda chave da Etapa
        # está sempre lá, e o que se recusa é o valor.
        decisoria = item.get("forma") == "DECISORIA"
        for atributo, exigido, proibido, recusa in (
            ("rotuloFavoravel", decisoria, not decisoria, ROTULO),
            ("rotuloDesfavoravel", decisoria, not decisoria, ROTULO),
            ("minimumScore", False, decisoria, NOTA),
            ("maximumScore", False, decisoria, NOTA),
        ):
            valor = item.get(atributo)
            # Rótulo em branco não é rótulo: um documento com `""` no lugar do indeferimento não
            # diz nada a quem lê o Edital. Para os decimais, `strip` não se aplica.
            presente = valor.strip() != "" if isinstance(valor, str) else valor is not None
            if exigido and not presente:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA,
                        f"A Etapa decisória deve publicar os rótulos do resultado em "
                        f"{caminho}/{atributo}.",
                        f"{caminho}/{atributo}",
                    )
                )
            elif proibido and presente:
                findings.append(
                    _impeditivo(
                        RESTRICAO_VIOLADA, f"{recusa}{caminho}/{atributo}.", f"{caminho}/{atributo}"
                    )
                )

        # Coerência entre os dois, e não faixa de um só: nota mínima acima da máxima descreveria
        # uma Etapa em que ninguém pode ser aprovado. Vale só na forma pontuada, porque é a única
        # em que os dois existem (012, FR-033, FR-121).
        minima = _decimal_ou_none(item.get("minimumScore"))
        maxima = _decimal_ou_none(item.get("maximumScore"))
        if minima is not None and maxima is not None and minima > maxima:
            findings.append(
                _impeditivo(
                    RESTRICAO_VIOLADA,
                    "A nota mínima da Etapa não pode superar a pontuação máxima em "
                    f"{caminho}/minimumScore.",
                    f"{caminho}/minimumScore",
                )
            )
    return findings


def _cronograma_do_resultado_da_etapa(item, snapshot, eventos, caminho):
    """A ordem dos períodos da publicação própria, lidos dos Eventos vinculados (185, D-001).

    Os Eventos que faltam são recusados por `_coerencia_da_publicacao_propria`, com o papel que
    falta; aqui só se confere a ordem, e só quando os quatro existem. A verificação, que é o Evento
    da própria Etapa, entra entre a convocação e o resultado preliminar.
    """
    vinculados = etapas_do_dominio.eventos_do_resultado(snapshot, item.get("id"))
    if set(vinculados) != set(etapas_do_dominio.PAPEIS_DO_RESULTADO):
        return []
    verificacao = eventos.get(item.get("scheduleEventId"))
    if verificacao is None:
        return [
            _impeditivo(
                RESTRICAO_VIOLADA,
                "Vincule a Etapa ao Evento da verificação: os períodos da publicação própria se "
                "ordenam em torno dele.",
                f"{caminho}/scheduleEventId",
            )
        ]
    inicio = [
        _instante(evento.get("startAt"))
        for evento in (
            vinculados["CONVOCACAO"],
            verificacao,
            vinculados["PRELIMINAR"],
            vinculados["RECURSO"],
            vinculados["DEFINITIVA"],
        )
    ]
    fim_recurso = _instante(vinculados["RECURSO"].get("endAt"))
    fim_da_verificacao = _instante(verificacao.get("endAt")) or inicio[1]
    violacao = _primeira_fora_de_ordem(
        [
            ("a", "convocação", inicio[0]),
            ("a", "execução da Etapa", inicio[1]),
            ("o", "fim da execução da Etapa", fim_da_verificacao),
            ("o", "resultado preliminar", inicio[2]),
            ("o", "início do prazo de recurso", inicio[3]),
            ("o", "fim do prazo de recurso", fim_recurso),
            ("o", "resultado definitivo", inicio[4]),
        ],
        estrita={("início do prazo de recurso", "fim do prazo de recurso")},
    )
    if violacao is None:
        return []
    return [
        _impeditivo(
            RESTRICAO_VIOLADA,
            "Os períodos da publicação própria precisam seguir esta ordem: convocação, "
            f"verificação, resultado preliminar, período de recurso (com término) e resultado "
            f"definitivo. {violacao}",
            f"{caminho}/ownResultPublication",
        )
    ]


def _primeira_fora_de_ordem(marcos, *, estrita=frozenset()):
    """A frase do primeiro par fora de ordem, ou `None` (185, FR-8717).

    A recusa dizia só a ordem esperada, e quem tinha sete datas no cartão precisava achar sozinho
    qual delas estava errada. Agora nomeia o par e as datas: o primeiro par vizinho que viola a
    ordem, já que corrigir um costuma resolver os seguintes. `marcos` é `(artigo, nome, instante)`.
    """
    from processo_seletivo.shared.tempo import ZONA

    def legivel(instante):
        return instante.astimezone(ZONA).strftime("%d/%m/%Y %H:%M")

    for artigo, nome, instante in marcos:
        if instante is None:
            return f"Falta a data d{artigo} {nome}."
    for (artigo_a, antes, quando_antes), (artigo_d, depois, quando_depois) in zip(
        marcos, marcos[1:], strict=False
    ):
        fora = (
            quando_depois <= quando_antes
            if (antes, depois) in estrita
            else quando_depois < quando_antes
        )
        if not fora:
            continue
        if quando_depois < quando_antes:
            return (
                f"{artigo_d.upper()} {depois} ({legivel(quando_depois)}) está antes "
                f"d{artigo_a} {antes} ({legivel(quando_antes)})."
            )
        return (
            f"{artigo_d.upper()} {depois} precisa vir depois d{artigo_a} {antes} "
            f"({legivel(quando_antes)})."
        )
    return None


def _coerencia_da_publicacao_propria(snapshot: dict) -> list[ValidationFinding]:
    """As marcas dos Eventos contra as Etapas do conteúdo (185, FR-8711, FR-8712).

    A mesma função da gravação do rascunho, aqui sobre o conteúdo que será publicado — inclusive o
    que uma Retificação produz, que não passa pela gravação.
    """
    return [
        _impeditivo(
            RESTRICAO_VIOLADA,
            mensagem,
            f"/stages/id={identidade}/{campo}" if identidade else "/schedule",
        )
        for identidade, campo, mensagem in etapas_do_dominio.problemas_da_publicacao_propria(
            snapshot.get("stages") or [], snapshot.get("schedule") or []
        )
    ]


def _coerencia_do_barema(snapshot: dict) -> list[ValidationFinding]:
    """A forma de cada critério, e a mesma regra que a gravação aplica (146, FR-5203 a FR-5205).

    **Em todo ato**, e não só na publicação: a Retificação confere o conteúdo consolidado por aqui,
    e é assim que a igualdade da soma vale também depois dela (FR-5210). E é aqui que se pega a
    restrição acrescentada ao documento depois do vínculo — por Retificação do documento, que não
    passa pela gravação do rascunho (D-010, SC-1634).

    A regra é a de `etapas.problemas_do_barema`, a mesma da gravação: uma regra, duas leituras.
    Critério fora de forma não entra nela — o achado de forma já diz o que corrigir, e a regra
    leria um decimal que não é decimal.
    """
    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []
    documentos = [
        documento
        for documento in snapshot.get("documentRequirements") or []
        if isinstance(documento, dict)
    ]
    # A identidade repetida, que a Retificação poderia produzir acrescentando um critério com o id
    # de outro: a mesma regra da gravação.
    findings = [
        _impeditivo(BAREMA_INCOERENTE, mensagem, f"/stages/id={etapa}/criteria")
        for etapa, mensagem in criterios_repetidos(
            [etapa for etapa in itens if isinstance(etapa, dict)]
        )
    ]
    for posicao, etapa in enumerate(itens):
        if not isinstance(etapa, dict) or not isinstance(etapa.get("criteria"), list):
            continue
        caminho = _caminho_da_entidade("stages", etapa, posicao)
        de_forma = []
        for indice, criterio in enumerate(criterios_de(etapa)):
            if not isinstance(criterio, dict):
                continue
            base = f"{caminho}{_caminho_da_entidade('criteria', criterio, indice)}"
            de_forma.extend(
                achado
                for campo in CRITERIO_PUBLICADO
                if (achado := _violacao(campo, criterio, f"{base}/{campo.nome}")) is not None
            )
        findings.extend(de_forma)
        if de_forma:
            continue
        for identidade, campo, mensagem in problemas_do_barema(etapa, documentos):
            if identidade and identidade != str(etapa.get("id") or ""):
                alvo = f"{caminho}/criteria/id={identidade}/{campo}"
            else:
                alvo = f"{caminho}/{campo}"
            findings.append(_impeditivo(BAREMA_INCOERENTE, mensagem, alvo))
    return findings


#: A recusa do barema que não fecha (146). Código próprio, e não `field_constraint_violated`: a
#: mensagem já nomeia a Etapa e o critério, e quem a lê pela API precisa distingui-la da forma.
BAREMA_INCOERENTE = "stage_criteria_inconsistent"


def _coerencia_do_efeito(snapshot: dict) -> list[ValidationFinding]:
    """Só a Etapa restrita e eliminatória declara efeito do desfecho (164, FR-7002).

    A publicação nunca grava efeito em outra Etapa (`resultados/domain/efeito.publicar`); o achado
    pega o que chega por Retificação — a Etapa que volta a alcançar todas, ou que deixa de ser
    eliminatória, com o efeito ainda escrito. "Retira da reserva" nela não teria reserva de onde
    tirar ninguém, e "elimina" repetiria o caráter com outra palavra.
    """
    from processo_seletivo.editais.domain import alcance

    findings = []
    for etapa in snapshot.get("stages") or []:
        if not isinstance(etapa, dict):
            continue
        declarados = [
            campo
            for campo in ("unfavorableOutcomeEffect", "absenceEffect")
            if etapa.get(campo) is not None
        ]
        if not declarados:
            continue
        nome = _nome(etapa, "name") or "sem nome"
        invalidos = [c for c in declarados if etapa.get(c) not in EFEITOS_PUBLICADOS]
        if invalidos:
            findings.append(
                _impeditivo(
                    "efeito_invalido",
                    f"O efeito do desfecho da Etapa «{nome}» não é um dos previstos.",
                    f"/stages/id={etapa.get('id', '')}/{invalidos[0]}",
                )
            )
            continue
        if alcance.restrita(etapa) and etapa.get("eliminatory") is True:
            continue
        motivo = (
            "alcança todas as inscrições" if not alcance.restrita(etapa) else "não é eliminatória"
        )
        findings.append(
            _impeditivo(
                "efeito_sem_reserva",
                f"A Etapa «{nome}» declara o efeito do desfecho, mas ela {motivo}. Só a Etapa "
                "eliminatória restrita a algumas Modalidades declara efeito: só ela tem reserva de "
                "onde tirar alguém.",
                f"/stages/id={etapa.get('id', '')}/{declarados[0]}",
            )
        )
    return findings


def _coerencia_da_deliberacao(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A regra de deliberação de cada Etapa, e o que ela exige (165, FR-7051 a FR-7053).

    Três achados valem em qualquer ato, porque só nascem de alguém escrevendo a regra errada: valor
    fora dos três, regra na Etapa que não a usa, e maioria com número par. O quarto — a Etapa
    decisória com várias avaliações e **sem** regra — vale só na publicação (research T-003). O
    conteúdo retificado é elevado ao degrau corrente antes desta conferência, e por isso aqui não se
    distingue o acervo do que se compõe: na Retificação, quem recusa a falta de regra é
    `retificacoes.py`, e só quando o ato compõe ou recompõe a Etapa (FR-7051).
    """
    findings = []
    for etapa in snapshot.get("stages") or []:
        if not isinstance(etapa, dict):
            continue
        nome = _nome(etapa, "name") or "sem nome"
        regra = etapa.get("deliberationRule")
        decisoria = etapa.get("forma") == "DECISORIA"
        previstas = etapa.get("evaluationsPerRegistration")
        varias = isinstance(previstas, int) and not isinstance(previstas, bool) and previstas > 1
        caminho = f"/stages/id={etapa.get('id', '')}/deliberationRule"
        if regra is None:
            if decisoria and varias and ato == ATO_DE_PUBLICACAO:
                findings.append(
                    _impeditivo(
                        "deliberacao_sem_regra",
                        f"A Etapa «{nome}» prevê {previstas} pareceres por inscrição e não declara "
                        "como a comissão chega ao resultado. Escolha uma das três regras.",
                        caminho,
                    )
                )
            continue
        if regra not in REGRAS_PUBLICADAS:
            findings.append(
                _impeditivo(
                    "regra_invalida",
                    f"A regra de deliberação da Etapa «{nome}» não é uma das previstas.",
                    caminho,
                )
            )
            continue
        if not decisoria or not varias:
            motivo = "é pontuada" if not decisoria else "prevê uma avaliação por inscrição"
            findings.append(
                _impeditivo(
                    "regra_sem_colegiado",
                    f"A Etapa «{nome}» declara regra de deliberação, mas ela {motivo}. Só a Etapa "
                    "decisória com mais de uma avaliação por inscrição declara como a comissão "
                    "chega ao resultado.",
                    caminho,
                )
            )
            continue
        if regra == "MAJORITY" and previstas % 2 == 0:
            findings.append(
                _impeditivo(
                    "maioria_com_numero_par",
                    f"A Etapa «{nome}» decide por maioria com {previstas} pareceres por inscrição. "
                    "A maioria exige número ímpar, porque o empate não tem regra publicada; com "
                    "número par, escolha uma das regras de unanimidade.",
                    caminho,
                )
            )
    return findings


def _coerencia_do_video(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A admissão do vídeo de cada Etapa, e o que ela exige (166, FR-7103, FR-7104, D-002).

    **O vídeo só confirma, e quem confirma é a deliberação** (R-11): sem a Etapa colegiada da `165`
    não há regra a aplicar ao vídeo. Sem alcance, a ampla concorrência gravaria uma autodeclaração
    que não fez; sem início e fim, a R-12 — não enviar não é ausência — não tem quando valer.

    **A chave só pesa na publicação.** Na Retificação o conteúdo inteiro é reconferido, e recusar
    ali toda Etapa que já admitia o vídeo travaria a correção de um prazo só porque a chave foi
    desligada depois; quem recusa a Retificação que **acrescenta** o vídeo sem a chave é
    `retificacoes.py`.
    """
    from django.conf import settings

    findings = []
    eventos = {
        str(evento.get("id")): evento
        for evento in snapshot.get("schedule") or []
        if isinstance(evento, dict)
    }
    for etapa in snapshot.get("stages") or []:
        if not isinstance(etapa, dict) or etapa.get("videoOption") is not True:
            continue
        nome = _nome(etapa, "name") or "sem nome"
        caminho = f"/stages/id={etapa.get('id', '')}/videoOption"
        previstas = etapa.get("evaluationsPerRegistration")
        varias = isinstance(previstas, int) and not isinstance(previstas, bool) and previstas > 1
        if ato == ATO_DE_PUBLICACAO and not getattr(settings, "VERIFICACAO_POR_VIDEO", False):
            findings.append(
                _impeditivo(
                    "video_sem_protocolo",
                    f"A Etapa «{nome}» admite o vídeo, mas o vídeo depende de protocolo "
                    "institucional que ainda não existe.",
                    caminho,
                )
            )
        if not (
            etapa.get("forma") == "DECISORIA"
            and varias
            and etapa.get("deliberationRule") is not None
        ):
            findings.append(
                _impeditivo(
                    "video_fora_da_colegiada",
                    f"A Etapa «{nome}» admite o vídeo, mas só a Etapa decisória com regra de "
                    "deliberação pode admiti-lo: o vídeo só confirma, e quem confirma é a "
                    "deliberação.",
                    caminho,
                )
            )
        if not etapa.get("modalityCodes"):
            findings.append(
                _impeditivo(
                    "video_sem_alcance",
                    f"A Etapa «{nome}» admite o vídeo, mas não declara as Modalidades que alcança.",
                    caminho,
                )
            )
        evento = eventos.get(str(etapa.get("scheduleEventId")))
        if not evento or not evento.get("startAt") or not evento.get("endAt"):
            findings.append(
                _impeditivo(
                    "video_sem_periodo",
                    f"A Etapa «{nome}» admite o vídeo, mas o período dela não tem início e fim.",
                    caminho,
                )
            )
    return findings


def _coerencia_do_alcance(snapshot: dict) -> list[ValidationFinding]:
    """O que o alcance de cada Etapa aponta, e o papel que ela ocupa (163, FR-6963 a FR-6965).

    **Na publicação e na Retificação, e não na gravação.** O rascunho pode estar pela metade — quem
    renomeia uma Modalidade não pode ter a gravação dos Perfis travada por uma Etapa —, e o que não
    pode estar pela metade é o Edital publicado (FR-6963). A forma do alcance, sim, é da gravação:
    `etapas._validate_alcance`.

    **Os papéis proibidos são os que decidem por todos** (D-005). A Etapa restrita só avalia quem
    ela alcança; classificar, ponderar, desempatar, ser a nota medida por um marco, ser a Etapa cujo
    `HABILITADA` a ocupação conta ou a que habilita ao sorteio decidiria pelos outros com um juízo
    que eles não receberam.
    """
    from processo_seletivo.editais.domain import alcance

    findings = []
    perfis = _perfis_bem_formados(snapshot)
    modalidades = [
        (perfil, modalidade)
        for perfil in perfis
        for modalidade in perfil.get("competitionModalities") or []
        if isinstance(modalidade, dict)
    ]
    ja_conferidos = {
        str(documento.get("modalityCode")).strip()
        for documento in snapshot.get("documentRequirements") or []
        if isinstance(documento, dict) and documento.get("modalityCode")
    }
    papeis = _papeis_das_etapas(snapshot, perfis)
    for etapa in snapshot.get("stages") or []:
        if not isinstance(etapa, dict) or not alcance.restrita(etapa):
            continue
        codigos = etapa.get("modalityCodes")
        if not isinstance(codigos, list):
            continue
        nome = _nome(etapa, "name") or "sem nome"
        caminho = f"/stages/id={etapa.get('id', '')}/modalityCodes"
        for codigo in sorted({str(item).strip() for item in codigos if isinstance(item, str)}):
            com_o_codigo = [
                (perfil, modalidade)
                for perfil, modalidade in modalidades
                if str(modalidade.get("code") or "").strip() == codigo
            ]
            if not com_o_codigo:
                findings.append(
                    _impeditivo(
                        "alcance_codigo_inexistente",
                        f"A Etapa «{nome}» alcança a Modalidade «{codigo}», que nenhum Perfil "
                        "deste Edital tem.",
                        caminho,
                    )
                )
                continue
            for perfil, modalidade in com_o_codigo:
                ampla = perfil.get("generalCompetitionModalityId")
                if ampla and str(ampla) == str(modalidade.get("id")):
                    findings.append(
                        _impeditivo(
                            "alcance_alcanca_a_ampla",
                            f"A Etapa «{nome}» alcança a Modalidade «{codigo}», que é a ampla "
                            f"concorrência no Perfil «{_nome(perfil, 'code', 'name')}». A ampla "
                            'não restringe Etapa: escolha "Todas as inscrições" ou outra '
                            "Modalidade.",
                            caminho,
                        )
                    )
                    break
            if codigo in ja_conferidos:
                # A coerência da `044` já acusou este código, com a mensagem do documento: um
                # segundo achado diria dois problemas onde há um.
                continue
            por_denominacao = {}
            for perfil, modalidade in com_o_codigo:
                denominacao = str(modalidade.get("name") or "").strip()
                por_denominacao.setdefault(denominacao, []).append(_nome(perfil, "code", "name"))
            if len(por_denominacao) > 1:
                partes = "; ".join(
                    f"«{denominacao}» em {', '.join(sorted(rotulos))}"
                    for denominacao, rotulos in sorted(por_denominacao.items())
                )
                findings.append(
                    _impeditivo(
                        "alcance_denominacao_divergente",
                        f"A Modalidade «{codigo}», que a Etapa «{nome}» alcança, tem denominações "
                        f"diferentes entre os Perfis: {partes}. Use a mesma denominação em todos.",
                        "/profiles",
                    )
                )
                ja_conferidos.add(codigo)
        for papel in papeis.get(str(etapa.get("id")), []):
            findings.append(
                _impeditivo(
                    "alcance_em_papel_de_todos",
                    f"A Etapa «{nome}» alcança só algumas Modalidades e não pode {papel}: o que "
                    "ela decide valeria para quem ela não avalia.",
                    f"/stages/id={etapa.get('id', '')}",
                )
            )
    return findings


def _papeis_das_etapas(snapshot: dict, perfis: list[dict]) -> dict:
    """`{identidade da Etapa: [papel, ...]}` — os papéis que decidem por todas as listas (D-005)."""
    from processo_seletivo.classificacao.domain import faixa

    papeis: dict[str, list[str]] = {}

    def anotar(etapa_id, papel):
        lista = papeis.setdefault(str(etapa_id), [])
        if papel not in lista:
            lista.append(papel)

    for etapa in snapshot.get("stages") or []:
        if not isinstance(etapa, dict):
            continue
        if etapa.get("classificatory"):
            anotar(etapa.get("id"), "ser classificatória")
        if etapa.get("weight") is not None:
            anotar(etapa.get("id"), "ter peso")
    publicadas = {
        str(etapa.get("id")): etapa
        for etapa in snapshot.get("stages") or []
        if isinstance(etapa, dict)
    }
    for perfil in perfis:
        for marco in _marcos_bem_formados(perfil):
            nomeado = _marco_nomeado(marco)
            for etapa_id in marco.get("stages") or []:
                publicada = publicadas.get(str(etapa_id)) or {}
                # A classificatória já está anotada, e duas frases para o mesmo problema seriam
                # ruído: a "pontuada e medida" é a que o marco enumera sem a declarar
                # classificatória.
                if publicada.get("forma") != "DECISORIA" and not publicada.get("classificatory"):
                    anotar(etapa_id, f"ser pontuada e medida pelo marco {nomeado}")
            for criterio in marco.get("tiebreakers") or []:
                if isinstance(criterio, dict):
                    alvo = (criterio.get("parameters") or {}).get("stageId")
                    if alvo:
                        anotar(
                            alvo,
                            f"ser a Etapa comparada pelo critério de desempate do marco {nomeado}",
                        )
            governada = faixa.etapa_governada(marco.get("cutRule"))
            if governada:
                anotar(governada, f"ser a Etapa que o corte do marco {nomeado} governa")
            metodo = (
                marcos.metodo_que_governa(
                    snapshot, perfil_id=perfil.get("id"), marco_id=marco["id"]
                )
                if marco.get("id")
                else None
            )
            habilitacao = (metodo or {}).get("qualifyingStageId")
            if habilitacao:
                anotar(habilitacao, f"ser a Etapa de habilitação ao sorteio do marco {nomeado}")
    return papeis


def _decimal_ou_none(valor):
    """Valor fora da forma decimal não é assunto daqui: a forma declarada já o reporta."""
    try:
        return None if valor is None else Decimal(valor)
    except (ValueError, TypeError, InvalidOperation):
        return None


# Os dois atos que conferem conteúdo normativo, e a razão de eles serem distinguidos (027, D-004,
# FR-323, T-003). Publicar Edital novo sem linha geral **cria hoje** o defeito que a feature remove;
# retificar Edital publicado antes dela é o único caminho que o acervo tem. Uma exigência impeditiva
# escrita sem este recorte bloquearia toda Retificação de todo Edital do acervo — inclusive as que
# corrigem uma data e nada têm com vagas —, e coagir não é o mecanismo.
ATO_DE_PUBLICACAO = "publicacao"
ATO_DE_RETIFICACAO = "retificacao"


def validate_for_publication(
    snapshot: dict,
    *,
    ato: str = ATO_DE_PUBLICACAO,
    agora: datetime | None = None,
    topologia: list | None = None,
    marcos_sorteados: frozenset = frozenset(),
    situacoes: list | None = None,
) -> list[ValidationFinding]:
    """Os achados do conteúdo, classificados pelo ato que está sendo conferido.

    **Publicação é o padrão de propósito.** As chamadas de teste que não dizem o ato continuam
    valendo, e — o que importa mais — esquecer de passá-lo erra pelo lado que **recusa**, e não
    pelo que deixa passar. Quem precisa do comportamento estreito é uma só: `retificacoes.py`.

    **E o instante do ato é resolvido aqui, uma vez** (`028`, FR-341). Não a cada Evento: dois
    Eventos do mesmo cronograma seriam julgados contra instantes diferentes, e um cronograma cujo
    Evento vence no meio da passada produziria um relatório que não corresponde a estado nenhum.
    Quem grava passa o `now` da própria transação — é o que a Constituição pede no Princípio II,
    *"operações relacionadas DEVEM compartilhar referência temporal consistente na mesma
    transação"* —, e o padrão `None` lê o relógio, errando de novo pelo lado que acusa.

    **`topologia` é a das seções do Edital já publicado** (`054`, FR-988), e só a Retificação a
    passa. Omitida, a topologia é conferida contra o catálogo vigente, que é o certo para o que
    ainda não foi publicado.

    **`marcos_sorteados` são os marcos já sorteados em todos os recortes** (`102`, FR-2656), e
    também só a Retificação o passa: o método desses marcos não governa mais ato nenhum, e advertir
    sobre a extração deles a cada Retificação seria ruído. Vazio, o erro cai para o lado que acusa.

    **`situacoes` são as referências já conferidas na fonte** (`116`, FR-3634), e só os comandos as
    passam: a consulta é de rede e acontece antes da transação, como `marcos_sorteados` é lido antes
    de chegar aqui. **`None` quer dizer que a conferência não rodou**, e então não há achado desta
    feature — é o caso da revisão e da tela de confirmar, que não podem consultar (FR-3644). É a
    escolha oposta à do `ato` padrão, e por isso cada um dos quatro comandos tem teste que conta as
    chamadas à fonte: é o guardião contra esquecer o argumento.
    """
    agora = agora or datetime.now(ZONA)
    findings = []
    if not snapshot.get("title"):
        findings.append(
            ValidationFinding(
                Severity.BLOCKING_ERROR, "title_required", "Título obrigatório.", "title"
            )
        )
    if not snapshot.get("profiles"):
        findings.append(
            ValidationFinding(
                Severity.BLOCKING_ERROR,
                "profiles_required",
                "Ao menos um Perfil é obrigatório.",
                "profiles",
            )
        )
    if not snapshot.get("schedule"):
        findings.append(
            ValidationFinding(
                Severity.BLOCKING_ERROR,
                "schedule_required",
                "Ao menos um Evento é obrigatório.",
                "schedule",
            )
        )
    if not snapshot.get("description"):
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                "description_missing",
                "O Edital não possui descrição.",
                "description",
            )
        )
    for colecao, forma in COLECOES_PUBLICADAS:
        findings.extend(_violacoes_da_colecao(snapshot, colecao, forma))
    findings.extend(_topologia_das_secoes(snapshot, topologia))
    findings.extend(_coerencia_das_etapas(snapshot))
    findings.extend(_coerencia_da_publicacao_propria(snapshot))
    findings.extend(_coerencia_do_barema(snapshot))
    findings.extend(_coerencia_do_alcance(snapshot))
    findings.extend(_coerencia_do_efeito(snapshot))
    findings.extend(_coerencia_da_deliberacao(snapshot, ato=ato))
    findings.extend(_coerencia_do_video(snapshot, ato=ato))
    findings.extend(_etapa_sem_evento(snapshot, ato=ato))
    findings.extend(_nome_da_restrita_com_termo_tecnico(snapshot, ato=ato))
    findings.extend(_etapa_classificatoria_fora_dos_marcos(snapshot, ato=ato))
    findings.extend(_etapa_sem_ato_dependente(snapshot, ato=ato))
    findings.extend(_eliminatoria_com_minima_zero(snapshot))
    findings.extend(_faixa_do_percentual(snapshot))
    findings.extend(_faixa_do_teto(snapshot))
    findings.extend(_forma_da_pergunta_do_municipio(snapshot))
    findings.extend(_coerencia_dos_grupos(snapshot, ato=ato))
    findings.extend(_coerencia_dos_fatos(snapshot))
    findings.extend(_nascimento_pedido_a_mao(snapshot, ato=ato))
    findings.extend(_coerencia_dos_marcos(snapshot))
    findings.extend(_coerencia_da_janela_recursal(snapshot, ato=ato))
    findings.extend(_coerencia_do_metodo_de_sorteio(snapshot, ato=ato))
    findings.extend(_coerencia_da_forma_da_ordem(snapshot))
    findings.extend(_forma_da_ordem_declarada(snapshot, ato=ato))
    findings.extend(_perfil_sem_marco(snapshot, ato=ato))
    findings.extend(_perfil_sem_corte(snapshot, ato=ato))
    findings.extend(_perfil_que_corta_sem_forma_de_convocacao(snapshot, ato=ato))
    findings.extend(_onde_a_convocacao_e_publicada(snapshot, ato=ato))
    findings.extend(_contato_do_edital(snapshot, ato=ato))
    findings.extend(_contato_escrito_no_texto(snapshot))
    findings.extend(_como_a_pessoa_convocada_atende(snapshot, ato=ato))
    findings.extend(_etapa_sem_resultado(snapshot, ato=ato))
    findings.extend(_marco_sem_regra_de_corte(snapshot, ato=ato))
    findings.extend(_metodo_do_sorteio_publicavel(snapshot, ato=ato))
    findings.extend(
        _extracao_inviavel(snapshot, ato=ato, agora=agora, marcos_sorteados=marcos_sorteados)
    )
    findings.extend(_concurso_citado_no_texto(snapshot, ato=ato, marcos_sorteados=marcos_sorteados))
    findings.extend(_situacao_da_referencia(situacoes, ato=ato))
    findings.extend(_coerencia_dos_requisitos(snapshot))
    findings.extend(_periodo_de_inscricoes(snapshot))
    findings.extend(_eventos_vencidos(snapshot, ato=ato, agora=agora))
    findings.extend(_ano_dos_eventos(snapshot, ato=ato))
    findings.extend(_declaracao_do_requerimento(snapshot, ato=ato))
    findings.extend(_periodo_de_inscricoes_encerrado(snapshot, ato=ato, agora=agora))
    findings.extend(_periodo_de_inscricoes_cancelado(snapshot, ato=ato, agora=agora))
    findings.extend(_coerencia_dos_documentos_exigidos(snapshot))
    findings.extend(_momento_dos_documentos_exigidos(snapshot))
    findings.extend(_assinatura_do_responsavel(snapshot))
    findings.extend(_requerimento_pedido_duas_vezes(snapshot, ato=ato))
    findings.extend(_condicao_dos_documentos_exigidos(snapshot))
    findings.extend(_coerencia_dos_anexos(snapshot))
    findings.extend(_anexo_citado_sem_rotulo(snapshot, ato=ato))
    findings.extend(_secao_universal_vazia(snapshot, ato=ato))
    findings.extend(_forma_da_validade(snapshot))
    findings.extend(_complemento_da_validade_repete_prazo(snapshot, ato=ato))
    findings.extend(_coerencia_do_quadro_de_vagas(snapshot, ato=ato))
    findings.extend(_coerencia_dos_cadastros(snapshot, ato=ato))
    findings.extend(_caractere_sem_grafia(snapshot))
    findings.extend(_numeracao_e_remissoes(snapshot, ato=ato))
    findings.extend(_conferencia_do_recurso(snapshot))
    return findings


CONFERENCIA_DO_RECURSO = "appeal_schedule_review"
# Palavra iniciada por "recurs" — recurso, recursos, recursal —, e não "concurso" nem "percurso".
_PALAVRA_DE_RECURSO = re.compile(r"\brecurs\w*", re.IGNORECASE)
# Acima disto, "18 Perfis" em vez da enumeração: no cenário B ela ocuparia a mensagem inteira.
_PERFIS_ENUMERADOS_ATE = 6


def eventos_de_recurso(snapshot: dict) -> list[dict]:
    """Os Eventos do Cronograma que falam de recurso no tipo ou na descrição (067, FR-1305).

    **Texto livre, e por isso só alimenta aviso.** O tipo do Evento não é vocabulário fechado, e
    nada liga Evento a marco: inferir dali uma regra de direito é o que o modelo do Cronograma
    desaconselha (`EventoCronograma.is_registration_period`). Aqui o texto só decide o que se
    **mostra** a quem elabora.
    """
    eventos = snapshot.get("schedule")
    return [
        evento
        for evento in (eventos if isinstance(eventos, list) else [])
        if isinstance(evento, dict)
        and _PALAVRA_DE_RECURSO.search(
            f"{evento.get('type') or ''} {evento.get('description') or ''}"
        )
    ]


def _conferencia_do_recurso(snapshot: dict) -> list[ValidationFinding]:
    """Os prazos de recurso dos marcos ao lado dos Eventos de recurso do Cronograma (067, ED-02).

    **O documento publicava dois prazos de recurso sem nada que os relacionasse.** No cenário A da
    auditoria de 08/10/2026, cada marco por sorteio dizia "2 dias, contados da divulgação do
    resultado" — o do sorteio, em 16/11 —, e o único período de recurso do Cronograma era o da
    análise documental, de 26/11 a 27/11. O sistema não tem como provar que um corresponde ao
    outro: o Evento é texto livre, e nenhum campo o liga a marco. O que ele pode é pôr os dois
    lados na frente de quem elabora, antes do ato (D-002) — e é só isso que este aviso faz.

    **Sempre que algum marco publica regra de recurso** — que cabe, ou que não cabe —, e só então:
    recurso contra ato fora dos marcos (homologação, heteroidentificação) é legítimo, e um
    Cronograma com Eventos de recurso sem marco que os declare não é, por si, divergência.

    **Aviso, em todo ato, e com código que não coincide com impeditivo nenhum** — a confirmação da
    Retificação não o subtrai (`advertencias_do_ato`). O caminho é `schedule`, que a interface leva
    à etapa Cronograma; o caminho exato `/schedule` é o do período de inscrições.

    **O aviso não afirma correspondência, falta nem sobra** (FR-1307): no cenário B, três dos quatro
    períodos de recurso são contra atos que o sistema não modela como marco, e estão certos.
    """
    # A grafia do prazo e do instante é a do documento, e mora no compositor — a mesma razão da
    # importação adiada de `itens_do_documento` (065, decisão 004): duas grafias do mesmo prazo
    # seriam duas normas.
    from processo_seletivo.publicacoes.infrastructure.pdf import (
        _instante,
        prazo_do_recurso,
        resultado_do_marco,
    )

    # **Conteúdo malformado não derruba a conferência** — quem o acusa é a validação de forma, e
    # uma exceção aqui apagaria a mensagem dela (achado da revisão da 067: a Retificação que remove
    # o início de um Evento de recurso devolvia erro interno no lugar de `field_required`).
    regras = {}
    for perfil in _perfis_bem_formados(snapshot):
        marcos_do_perfil = perfil.get("classificationMilestones")
        for marco in marcos_do_perfil if isinstance(marcos_do_perfil, list) else []:
            if not isinstance(marco, dict) or not isinstance(marco.get("appealWindow"), dict):
                continue
            janela = marco["appealWindow"]
            if janela.get("admits") is False:
                regra = "não cabe recurso"
            elif prazo := prazo_do_recurso(marco):
                regra = f"{prazo}, contados da divulgação desse resultado"
            else:
                continue
            chave = (resultado_do_marco(marco) or "“sem denominação”", regra)
            regras.setdefault(chave, []).append(str(perfil.get("code") or ""))
    if not regras:
        return []

    def perfis(codigos):
        if len(codigos) > _PERFIS_ENUMERADOS_ATE:
            return f"{len(codigos)} Perfis"
        return ", ".join(codigos)

    marcos_ = "; ".join(
        f"{resultado} ({perfis(codigos)}) — {regra}"
        for (resultado, regra), codigos in regras.items()
    )
    eventos = eventos_de_recurso(snapshot)
    if eventos:

        def periodo(evento):
            if evento.get("endAt"):
                return f"de {_instante(evento.get('startAt'))}, a {_instante(evento['endAt'])}"
            return f"em {_instante(evento.get('startAt'))}"

        quantos = (
            "1 Evento de recurso" if len(eventos) == 1 else f"{len(eventos)} Eventos de recurso"
        )
        cronograma = f"O Cronograma tem {quantos}: " + "; ".join(
            f"{evento.get('description') or evento.get('type') or ''} — {periodo(evento)}"
            for evento in eventos
        )
    else:
        cronograma = "O Cronograma não tem Evento de recurso"
    return [
        ValidationFinding(
            Severity.WARNING,
            CONFERENCIA_DO_RECURSO,
            f"Prazos de recurso a conferir. Os marcos publicam recurso: {marcos_}. {cronograma}. "
            "O sistema não relaciona o Cronograma aos marcos: confira se há período de recurso "
            "para o resultado de cada marco e se os demais períodos são contra outros atos, "
            "ditos assim no texto do Edital.",
            "schedule",
        )
    ]


def _perfis_bem_formados(snapshot: dict) -> list[dict]:
    """Os Perfis que são objetos — os demais já têm achado próprio.

    **A conferência de coerência não pode quebrar sobre conteúdo malformado**: o trabalho dela é
    acusá-lo, e uma exceção aqui apagaria todos os achados seguintes, inclusive os que dizem *por
    que* o conteúdo está malformado. Quem recusa `profiles` que não é lista, ou item que não é
    objeto, é `_violacoes_da_colecao`, e a mensagem dele é a que a pessoa precisa ler.
    """
    profiles = snapshot.get("profiles")
    if not isinstance(profiles, list):
        return []
    return [perfil for perfil in profiles if isinstance(perfil, dict)]


def _marcos_bem_formados(perfil: dict) -> list[dict]:
    """Idem, um nível abaixo."""
    marcos = perfil.get("classificationMilestones")
    if not isinstance(marcos, list):
        return []
    return [marco for marco in marcos if isinstance(marco, dict)]


def _coerencia_dos_requisitos(snapshot: dict) -> list[ValidationFinding]:
    """Uma exigência por item, com texto, e nenhuma quebra de linha dentro dele (026).

    O tipo do item é conferido pela forma publicada; o que não cabe lá é a **quebra**, porque ela é
    string válida. A restrição existe pelo canal do ator: a Retificação oferece a lista numa caixa
    de texto, uma linha por exigência, e um item com `\n` dentro se parte em dois ao voltar. Sem
    esta recusa, o Edital publicaria conteúdo que ninguém consegue corrigir sem corrompê-lo.

    É a mesma régua que a `026` aplicou ao `location` e à janela recursal: oferecer um campo cujo
    valor ninguém confere é publicar, pela via administrativa, o que a via de elaboração recusa.
    """
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        for posicao, requisito in enumerate(perfil.get("requirements") or []):
            if not isinstance(requisito, str):
                continue
            caminho = f"/profiles/id={perfil.get('id', '')}/requirements/{posicao}"
            if "\n" in requisito or "\r" in requisito:
                findings.append(
                    ValidationFinding(
                        severity=Severity.BLOCKING_ERROR,
                        code="requirement_multiline",
                        message=(
                            "Cada requisito de participação é uma exigência, e não um parágrafo: "
                            "quebra de linha dentro de um deles não tem como ser corrigida pela "
                            "tela de Retificação, que os oferece um por linha."
                        ),
                        path=caminho,
                    )
                )
            elif not requisito.strip():
                # **O item em branco pela mesma régua da quebra**, e a borda da API já o recusa:
                # a Retificação oferece a lista uma exigência por linha e descarta a linha vazia
                # ao converter, de modo que `""` publicado é exigência que ninguém lê e ninguém
                # corrige. Não exigir nada continua legítimo — é `requirements: []`, e não um
                # item sem texto.
                findings.append(
                    ValidationFinding(
                        severity=Severity.BLOCKING_ERROR,
                        code="requirement_blank",
                        message=(
                            "Requisito de participação em branco afirma que existe exigência sem "
                            "texto. Perfil que não exige nada publica a lista vazia."
                        ),
                        path=caminho,
                    )
                )
    return findings


RECURSO_SEM_RESPOSTA = "appeal_declaration_required"


def _coerencia_da_janela_recursal(
    snapshot: dict, *, ato: str = ATO_DE_PUBLICACAO
) -> list[ValidationFinding]:
    """Todo marco diz se cabe recurso, e o que diz é computável — **em todo ato** (026, US3; 209).

    A regra existia e alcançava um caminho só. `validate_classification_milestones` a aplica na
    **elaboração** do Perfil, e a publicação nunca a conferiu: uma Retificação que gravasse
    `durationDays: 0` publicava sem recusa alguma, e o candidato leria um prazo de zero dias.

    Quem descobriu foi o canário 3 da `026`, ao levar o campo para a tela: oferecer um número que
    ninguém confere é publicar, pela via administrativa, o que a via de elaboração recusa.

    **O marco que cala não publica** (209, FR-11310, FR-11312, D-002). Até a `209` a ausência era
    resposta, a terceira opção da tela e o padrão dela — e o sistema a lia como recurso sem prazo,
    contra o preliminar, contra o definitivo e depois do encerramento, enquanto o documento não
    dizia uma palavra (`doc/achado-recurso-oferecido-no-silencio-do-marco.md`). **Sem recorte por
    ato**, ao contrário dos impeditivos que nasceram com acervo: não há Edital em produção, e uma
    regra só nos dois atos é o que impede a Retificação de apagar a resposta publicada. Código
    próprio, porque "falta responder" e "respondeu errado" pedem ações diferentes de quem lê.

    **`ato` muda a frase, e não a regra**: na Retificação não há cartão do marco, e a recusa diz
    onde se declara ali (UX-3003).

    **A regra não é reescrita aqui** — `_validar_janela_recursal` continua sendo a única, e este
    achado a invoca. Duas cópias envelheceriam separadamente, e a que ficasse para trás seria
    justamente a do caminho menos percorrido.
    """
    from processo_seletivo.editais.domain.perfis import (
        RECURSO_SEM_RESPOSTA_NA_RETIFICACAO,
        ProfileValidationError,
        _validar_janela_recursal,
    )

    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            janela = marco.get("appealWindow")
            try:
                _validar_janela_recursal(janela, exigir_a_declaracao=True)
            except ProfileValidationError as recusa:
                # Ausente, vazia ou objeto sem a resposta: falta responder. O resto — texto no
                # lugar do objeto, prazo zero, unidade desconhecida — é resposta dada errado.
                if janela is None or (
                    isinstance(janela, dict) and not isinstance(janela.get("admits"), bool)
                ):
                    codigo = RECURSO_SEM_RESPOSTA
                    falta = (
                        RECURSO_SEM_RESPOSTA_NA_RETIFICACAO if ato == ATO_DE_RETIFICACAO else recusa
                    )
                    mensagem = (
                        f"O marco {_marco_nomeado(marco)}, do Perfil "
                        f"{perfil.get('code') or perfil.get('name') or 'sem código'}, {falta}"
                    )
                else:
                    codigo = "appeal_window_invalid"
                    mensagem = f"Marco {marco.get('code', '')}: {recusa}"
                findings.append(
                    ValidationFinding(
                        severity=Severity.BLOCKING_ERROR,
                        code=codigo,
                        message=mensagem,
                        path=(
                            f"/profiles/id={perfil.get('id', '')}"
                            f"/classificationMilestones/id={marco.get('id', '')}/appealWindow"
                        ),
                    )
                )
    return findings


def _coerencia_do_metodo_de_sorteio(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """O método declarado vale inteiro — **também depois de retificado** (026, US4).

    Mesma lacuna da janela recursal, encontrada pelo mesmo caminho:
    `validate_classification_milestones` cobra o método completo na **elaboração** do Perfil, e a
    publicação nunca o conferia. Uma Retificação podia esvaziar a regra de substituição e publicar
    — e no dia da indisponibilidade a escolha da ocorrência voltaria para a mesa, que é exatamente
    o que a `021` proíbe.

    **A regra não é reescrita aqui**: `_validar_metodo_de_sorteio` continua sendo a única, e ela
    confere também o algoritmo, a fonte, as duas regras e a Etapa de habilitação contra o que este
    sistema executa.

    **A conferência da forma da ocorrência só entra na publicação** (035, FR-514). Ela é a sexta
    guarda do método, e a única que alcança conteúdo publicado que nunca passou por ela — as outras
    cinco existem desde que o método existe. Ligada no ato de Retificação, ela prenderia o Edital do
    acervo cuja ocorrência está em prosa: a Retificação é a **única** saída que ele tem, e é por
    onde a `FR-517` manda a pessoa ir. É o mesmo recorte, e pela mesma razão, que
    `_metodo_do_sorteio_publicavel` escreveu na `032`.

    **E não é afrouxamento.** O Edital que se publica hoje continua sendo impedido; o que muda é
    que corrigir o de ontem continua possível.
    """
    from processo_seletivo.editais.domain.perfis import (
        ProfileValidationError,
        _validar_metodo_de_sorteio,
        validate_common_draw_method,
    )

    conferir_forma = ato == ATO_DE_PUBLICACAO
    findings = []
    # **O método comum do Edital passa pela mesma conferência** (030, FR-429). A elaboração o
    # valida em `replace_draft`; a Retificação não passa por lá — ela opera sobre o snapshot, e o
    # que a governa é esta função. Sem esta passagem, remover `/drawMethod/substitutionRule` da
    # raiz, trocar a fonte por uma que este sistema não consulta ou invalidar o instante comum
    # publicava sem recusa.
    #
    # **E o dano é maior do que o do marco**, porque é um só ato: o método comum governa todo marco
    # que não declara o próprio, e uma Retificação que o esvazie devolve à mesa a escolha da
    # ocorrência de todos eles de uma vez.
    if snapshot.get("drawMethod") is not None:
        try:
            validate_common_draw_method(
                snapshot.get("drawMethod"), conferir_forma_da_ocorrencia=conferir_forma
            )
        except ProfileValidationError as recusa:
            findings.append(
                ValidationFinding(
                    severity=Severity.BLOCKING_ERROR,
                    code="common_draw_method_invalid",
                    message=f"{nomes_do_sorteio.SORTEIO_DO_EDITAL}: {recusa}",
                    path="/drawMethod",
                )
            )
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            try:
                _validar_metodo_de_sorteio(
                    marco.get("drawMethod"),
                    etapas=marco.get("stages") or [],
                    conferir_forma_da_ocorrencia=conferir_forma,
                )
            except ProfileValidationError as recusa:
                findings.append(
                    ValidationFinding(
                        severity=Severity.BLOCKING_ERROR,
                        code="draw_method_invalid",
                        message=(
                            f"{nomes_do_sorteio.sorteio_do_marco(_marco_nomeado(marco))}: {recusa}"
                        ),
                        path=(
                            f"/profiles/id={perfil.get('id', '')}"
                            f"/classificationMilestones/id={marco.get('id', '')}/drawMethod"
                        ),
                    )
                )
    return findings


def _forma_da_ordem_declarada(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Marco que se publica pela primeira vez declara como a ordem dele é produzida (030, FR-413).

    **A tela obriga, e obrigar na tela não basta.** O `select` da composição é `required`, mas
    regra normativa não pode depender do navegador: a interface administrativa não é o único
    caminho até o conteúdo publicado — a API de rascunho é pública ao elaborador, e um envio que
    omita a chave gravava `""` sem que nada acusasse. O princípio IV pede a verificação no
    servidor, e é esta.

    **Na publicação, e não na gravação do rascunho.** O rascunho pode estar pela metade — é o que
    `cutRule`, `drawMethod` e `appealWindow` já praticam —, e recusar ali tornaria ilegal todo
    payload que os clientes de hoje produzem, sem que requisito nenhum peça essa quebra. O que não
    pode estar pela metade é o Edital publicado.

    **E não alcança a Retificação**, pela mesma razão que os achados do Cronograma não alcançam:
    `""` é o estado legítimo de todo marco do acervo, e cobrar dele uma declaração que a capacidade
    não oferecia quando ele foi composto seria pedir que a autoridade decidisse hoje o que o Edital
    de então não disse. A ausência continua sendo lida como sempre foi — sorteia quem declara
    método (FR-431, SC-142).
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            if marco.get("orderProduction"):
                continue
            findings.append(
                ValidationFinding(
                    severity=Severity.BLOCKING_ERROR,
                    code="order_production_nao_declarada",
                    message=(
                        f"O marco {marco.get('code', '')} não declara como a ordem dele é "
                        "produzida. Responda a primeira pergunta do cartão — pela pontuação "
                        "combinada das Etapas, ou por sorteio: sem ela o sistema volta a inferir a "
                        "forma da presença do método do sorteio, e a inferência não distingue quem "
                        "não sorteia de quem sorteia e ainda não declarou o método."
                    ),
                    path=(
                        f"/profiles/id={perfil.get('id', '')}"
                        f"/classificationMilestones/id={marco.get('id', '')}/orderProduction"
                    ),
                )
            )
    return findings


def _perfil_sem_marco(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Perfil que não declara marco algum não classifica ninguém (032, FR-457).

    **O achado de maior severidade da auditoria de 16/09/2026** (`ACH-49`), e o mais barato de
    evitar: a etapa de Classificação já dizia, em prosa, que *"um Perfil sem marco não
    classifica"*, e a Revisão respondia `IMPEDE: []` sobre um Edital em que isso era verdade. O
    Edital saiu publicado — ato imutável —, e a saída virou Retificação.

    **Na publicação, e não na gravação do rascunho**, pela razão que `_forma_da_ordem_declarada`
    escreve por extenso: o rascunho pode estar pela metade, e recusar ali tornaria ilegal todo
    payload que os clientes de hoje produzem. Um Perfil ganha marco na etapa de Classificação, que
    vem **depois** da de Perfis; cobrá-lo antes recusaria o assistente no meio do próprio caminho.

    **E não alcança a Retificação** (FR-460). O Edital sem marco existe: é o que a auditoria
    publicou. Tornar irretificável justamente o Edital que esta família existe para evitar trocaria
    um problema por outro pior — e é o que aconteceria sem o recorte, porque `retificacoes.py`
    afere o conteúdo produzido com `blocking_findings(validate_for_publication(...))`.

    **A truthiness é sobre o que o Perfil declara, e não sobre marcos bem formados.** Um
    `classificationMilestones` malformado já tem acusação própria em `_violacoes_da_colecao`, e
    empilhar duas sobre a mesma causa esconde a que resolve.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        if perfil.get("classificationMilestones"):
            continue
        # **`code` antes de `name`, como os três achados do quadro de vagas já fazem.** Não é
        # preferência: os quatro aparecem juntos na mesma lista da Revisão, e um Perfil chamado
        # `DOC-INFO` numa linha e `Professor de Informática` na seguinte pareceriam dois Perfis.
        rotulo = perfil.get("code") or perfil.get("name") or ""
        findings.append(
            ValidationFinding(
                severity=Severity.BLOCKING_ERROR,
                code="profile_without_milestone",
                message=(
                    f"O Perfil '{rotulo}' não declara marco classificatório algum: sem marco "
                    "ninguém é classificado por ele. Declare ao menos um na etapa Classificação."
                ),
                path=f"/profiles/id={perfil.get('id', '')}/classificationMilestones",
            )
        )
    return findings


def quem_exige_o_resultado(snapshot: dict) -> dict:
    """O nome público de `_quem_exige_o_resultado`, para quem lê a expectativa de uma Etapa (127).

    O andamento da seleção pergunta aqui quais Etapas um marco consome, em vez de reescrever as
    três ligações: a resposta é a mesma que impede publicar Edital com Etapa que nunca consolidaria,
    e duas cópias dela divergiriam na primeira mudança (D-012 da `127`).
    """
    return _quem_exige_o_resultado(snapshot)


def _quem_exige_o_resultado(snapshot: dict) -> dict:
    """`{identidade da Etapa: frase do consumidor}` para toda Etapa que um marco referencia.

    **Só declaração publicada, e nenhuma leitura de execução** (046, `D-001`): as três maneiras de
    um marco consumir o Resultado de uma Etapa — enumerá-la, governá-la pelo corte, ou designá-la
    Etapa de habilitação do sorteio. A quarta, o caráter eliminatório, é da própria Etapa, e quem a
    lê é `_etapa_sem_resultado`.

    **O marco de sorteio que enumera Etapa também conta**, embora a ordem dele nasça da semente
    (`faixa.etapa_governada`): distinguir aqui exigiria ler a forma da ordem, e errar pelo lado que
    recusa custa a quem compõe retirar a Etapa do marco — que está ao alcance dele.

    **A Etapa decisória enumerada não conta** (RC-114). Ela é porta, e não parcela (015,
    `FR-074`): a combinação a salta, e quem não tem Resultado nela não é eliminado por ela — o marco
    posiciona do mesmo jeito. A primeira redação a contava, e recusava dizendo *"ninguém é
    posicionado"*, o que só é verdade para a pontuada. A pergunta é feita a `e_porta`, a mesma que
    `combinar` faz, pela razão que `_etapa_sem_resultado` dá para a regra: duas cópias divergem.
    Governada ou designada para o sorteio, a decisória continua exigida — ali o Resultado ausente
    deixa, de fato, ninguém convocado ou sorteado.
    """
    from processo_seletivo.classificacao.domain import faixa
    from processo_seletivo.classificacao.domain.combinacao import e_porta

    publicadas = {
        str(etapa.get("id")): etapa
        for etapa in snapshot.get("stages") or []
        if isinstance(etapa, dict)
    }
    exigidas = {}
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            nomeado = _marco_nomeado(marco)
            for etapa in marco.get("stages") or []:
                if e_porta(publicadas.get(str(etapa)) or {}):
                    continue
                exigidas.setdefault(
                    str(etapa), f"o marco {nomeado} a enumera, e ninguém é posicionado por ele"
                )
            governada = faixa.etapa_governada(marco.get("cutRule"))
            if governada:
                exigidas.setdefault(
                    str(governada),
                    f"o corte do marco {nomeado} a governa, e ninguém é convocado por ele",
                )
            metodo = (
                marcos.metodo_que_governa(
                    snapshot, perfil_id=perfil.get("id"), marco_id=marco["id"]
                )
                if marco.get("id")
                else None
            )
            habilitacao = (metodo or {}).get("qualifyingStageId")
            if habilitacao:
                exigidas.setdefault(
                    str(habilitacao),
                    f"o sorteio do marco {nomeado} só admite quem habilitou nela, e ninguém "
                    "entra na relação",
                )
    return exigidas


def _etapa_sem_resultado(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Etapa que a consolidação nunca concluirá, sob o fluxo que o Edital publica (046, `FR-746`).

    **A regra não é escrita aqui: é perguntada** (`FR-747`). `impedimento_da_regra` é a função
    pura que a consolidação aplica — mais de uma avaliação sem regra de combinação; pontuada,
    eliminatória e sem nota mínima; decisória e não eliminatória —, e a frase que ela devolve é a
    que a recusa cita. Copiar os três predicados para cá faria as duas respostas divergirem na
    primeira mudança. A importação é local, como as de `classificacao` e `ocupacao` neste módulo, e
    não fere a nota de `avaliacoes/domain/formas.py`: esta função não lê forma nem sentido —
    pergunta a quem lê.

    **Impeditivo só quando o fluxo exige o Resultado** (046, `D-001`). A `013` recusou, em 03/09,
    *"exigir caráter eliminatório de toda Etapa decisória, proibindo na elaboração o que um Edital
    poderia legitimamente publicar"* (`FR-047`). A Etapa cujo Resultado nada consome não trava
    coisa alguma se nunca consolidar, e recebe aviso. A que é eliminatória, ou que um marco
    referencia, é impossibilidade conhecida no ato de publicar: a primeira seguiria sem eliminar
    ninguém, a segunda deixaria o marco sem ninguém.

    **Dois códigos, e não um em duas severidades** (046, `R-3`). Na Retificação a família é só
    advertência (032, `FR-460`), e `advertencias_do_ato` subtrai os códigos que impediriam a
    publicação: com um código só, a advertência da Retificação sumiria justamente na Etapa exigida.
    """
    from processo_seletivo.avaliacoes.domain.formas import Forma
    from processo_seletivo.avaliacoes.domain.previsao import forma_publicada
    from processo_seletivo.editais.domain import alcance
    from processo_seletivo.resultados.domain.regra import eliminatoria, impedimento_da_regra

    itens = snapshot.get("stages")
    if not isinstance(itens, list):
        return []
    exigidas = None
    findings = []
    for posicao, etapa in enumerate(itens):
        if not isinstance(etapa, dict):
            continue
        impedimento = impedimento_da_regra(etapa)
        if impedimento is None:
            continue
        _, motivo = impedimento
        nome = etapa.get("name") or etapa.get("id") or ""
        caminho = _caminho_da_entidade("stages", etapa, posicao)
        if exigidas is None:
            exigidas = _quem_exige_o_resultado(snapshot)
        consumidor = (
            "ela é eliminatória, e ninguém é eliminado por ela: o Edital seguiria sem o critério "
            "que publicou"
            if eliminatoria(etapa)
            else exigidas.get(str(etapa.get("id")))
        )
        consequencia = f"{consumidor[0].upper()}{consumidor[1:]}" if consumidor else ""
        if consumidor and ato == ATO_DE_PUBLICACAO:
            onde = "Corrija-a na etapa Etapas"
            if not eliminatoria(etapa):
                onde += ", ou retire-a do marco na etapa Classificação"
            findings.append(
                ValidationFinding(
                    severity=Severity.BLOCKING_ERROR,
                    code="stage_result_unreachable",
                    message=(
                        f"A Etapa '{nome}' não terá Resultado: {motivo}. {consequencia}. {onde}."
                    ),
                    path=caminho,
                )
            )
            continue
        # **A verificação que indefere e não tira ninguém** (225, FR-12715, M-1 do achado de 17/12):
        # restrita, decisória e não eliminatória. "Não terá Resultado" não dizia o que acontece com
        # a pessoa, e é a única destas falhas com consequência jurídica para o candidato.
        sem_efeito_na_reserva = (
            alcance.restrita(etapa)
            and forma_publicada(etapa) == Forma.DECISORIA
            and not eliminatoria(etapa)
        )
        findings.append(
            ValidationFinding(
                severity=Severity.WARNING,
                code="stage_without_result",
                message=(
                    f"A Etapa '{nome}' não terá Resultado: {motivo}. "
                    + (
                        "Quem for indeferido nela continua concorrendo na lista reservada: só a "
                        "Etapa eliminatória tira alguém de lá. "
                        if sem_efeito_na_reserva
                        else ""
                    )
                    + (
                        f"{consequencia}. "
                        if consequencia
                        else "Nada neste Edital depende dele"
                        + (
                            ", e por isso a publicação não é impedida. "
                            if ato == ATO_DE_PUBLICACAO
                            else ". "
                        )
                    )
                    # **Onde se corrige, também no aviso** (046, `FR-749`). A confirmação da
                    # Retificação exibe só a frase, e o caminho do achado não chega a quem lê.
                    # Na publicação, a correção é na etapa Etapas do assistente; na Retificação não
                    # há assistente, e a Etapa enumerada não sai do marco — a enumeração não é
                    # retificável (`mutabilidade`) —, de modo que resta retificar a própria Etapa.
                    + (
                        "Para que ela tenha Resultado, corrija-a na etapa Etapas."
                        if ato == ATO_DE_PUBLICACAO
                        else "Para que ela tenha Resultado, retifique a própria Etapa."
                    )
                ),
                path=caminho,
            )
        )
    return findings


def _nenhum_marco_corta(perfil) -> bool:
    """O Perfil tem marco, e nenhum deles declara regra de corte (046, `FR-752`).

    A truthiness é a de `_marco_sem_regra_de_corte`: regra que declara não governar Etapa alguma
    **é** regra declarada. Perfil sem marco nenhum não entra — é a recusa da `FR-457`, e empilhar
    duas sobre a mesma causa esconde a que resolve.
    """
    marcos_do_perfil = _marcos_bem_formados(perfil)
    return bool(marcos_do_perfil) and not any(marco.get("cutRule") for marco in marcos_do_perfil)


def _perfil_sem_corte(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Perfil em que nenhum marco corta classifica, e ninguém dele é convocado (046, `FR-752`).

    **A invariante é do Perfil, e não do marco** (046, `D-002`). A `D-G1` de 19/09 mandava impedir
    todo marco sem regra de corte, contando que *"não governa Etapa alguma"* fosse a declaração de
    quem não corta. Não é: aquela declaração continua sendo regra de corte, com alvo. O marco que
    legitimamente não corta — o preliminar de um Perfil que corta no final — não tem outra forma de
    existir senão a ausência, e a tela a oferece por extenso (*"Este marco não corta"*). O que o
    sistema sabe no ato de publicar é outra coisa: se **nenhum** marco do Perfil corta, não há
    faixa, e a convocação só chama dentro de faixa.

    **Só na publicação**, pela mesma razão de `_perfil_sem_marco`: a Retificação do acervo sem
    corte continua aceita (032, `FR-460`; 046, `FR-754`).
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        if not _nenhum_marco_corta(perfil):
            continue
        rotulo = perfil.get("code") or perfil.get("name") or ""
        findings.append(
            ValidationFinding(
                severity=Severity.BLOCKING_ERROR,
                code="profile_without_cut_rule",
                message=(
                    f"Nenhum marco do Perfil '{rotulo}' declara regra de corte: sem corte não há "
                    "faixa, e a convocação não alcança ninguém deste Perfil. Declare a regra em ao "
                    "menos um marco, na etapa Classificação — ela pode declarar que não governa "
                    "Etapa alguma."
                ),
                path=f"/profiles/id={perfil.get('id', '')}/classificationMilestones",
            )
        )
    return findings


def _perfil_que_corta_sem_forma_de_convocacao(snapshot, *, ato):
    """Perfil que corta e não diz como convoca não convoca ninguém (051, FR-943).

    **O defeito aparecia depois do ato imutável.** A forma não declarada publicava sem achado, e a
    convocação — a primeira operação que precisa dela — recusava, mandando retificar (019; 050,
    `D-002`). Quem corta vai convocar: a faixa existe para isso. Declarada uma vez no Edital
    (FR-926), cumprir custa um gesto, e a pergunta volta para antes da publicação, onde ainda é
    rascunho.

    **Só na publicação**, pela mesma razão de `_perfil_sem_corte`: o acervo publicado sem forma
    continua retificável, e a Retificação não é o lugar de cobrar o que a composição deixou passar.
    O Perfil que não corta fica de fora — ele não convoca, e cobrar a forma dele seria cobrar a
    resposta a uma pergunta que ele não coloca.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        if _nenhum_marco_corta(perfil) or perfil.get("callForm"):
            continue
        rotulo = perfil.get("code") or perfil.get("name") or ""
        findings.append(
            ValidationFinding(
                severity=Severity.BLOCKING_ERROR,
                code="profile_cuts_without_call_form",
                message=(
                    f"O Perfil '{rotulo}' corta e não declara como a convocação é comunicada: a "
                    "convocação dele seria recusada depois de publicado. Declare a forma na etapa "
                    "Perfis de Vaga — uma vez para todos os Perfis, no controle do Edital."
                ),
                path=f"/profiles/id={perfil.get('id', '')}/callForm",
            )
        )
    return findings


def _contato_do_edital(snapshot, *, ato):
    """O contato que o Edital publica (238, FR-14002 a FR-14004, FR-14023, FR-14024).

    **A falta só impede a publicação**, pela regra da forma de comunicar: o acervo que não o declara
    continua retificável. A forma errada impede as duas, e a conferência é a da criação — a
    Retificação pela API não passa por tela nenhuma.
    """
    email, telefone = snapshot.get(contato.EMAIL), snapshot.get(contato.TELEFONE)
    whatsapp, horario = snapshot.get(contato.WHATSAPP), snapshot.get(contato.HORARIO)
    achados = []
    if not str(email or "").strip():
        if ato == ATO_DE_PUBLICACAO:
            achados.append(
                _impeditivo(
                    "contact_email_missing",
                    "Este Edital não informa o e-mail de contato, que atende os candidatos. "
                    "Informe-o na etapa Identificação; se o Edital já saiu da elaboração, "
                    "devolva-o para elaboração antes.",
                    f"/{contato.EMAIL}",
                )
            )
        elif telefone:
            achados.append(
                _impeditivo(
                    "contact_phone_without_email",
                    "O telefone de contato acompanha um e-mail, e este Edital não informa nenhum. "
                    "Informe o e-mail de contato.",
                    f"/{contato.EMAIL}",
                )
            )
        elif horario:
            achados.append(
                _impeditivo(
                    "contact_hours_without_email",
                    "O horário de atendimento acompanha um e-mail de contato, e este Edital não "
                    "informa nenhum. Informe o e-mail de contato.",
                    f"/{contato.EMAIL}",
                )
            )
    elif not isinstance(email, str) or email != email.strip() or not endereco_aceitavel(email):
        achados.append(
            _impeditivo(
                contato.EMAIL_INVALIDO, contato.FRASE_DO_EMAIL_INVALIDO, f"/{contato.EMAIL}"
            )
        )
    if telefone and (
        not isinstance(telefone, str)
        or not telefone_valido(telefone)
        or formatar_telefone(telefone) != telefone
    ):
        achados.append(
            _impeditivo(
                contato.TELEFONE_INVALIDO,
                contato.FRASE_DO_TELEFONE_INVALIDO,
                f"/{contato.TELEFONE}",
            )
        )
    if whatsapp not in (None, True, False):
        achados.append(
            _impeditivo(
                "contact_whatsapp_invalid",
                "A indicação de que o telefone de contato é WhatsApp é sim ou não.",
                f"/{contato.WHATSAPP}",
            )
        )
    elif whatsapp and not telefone:
        achados.append(
            _impeditivo(
                "contact_whatsapp_without_phone",
                "A indicação de WhatsApp precisa de um telefone de contato. Informe o número, ou "
                "diga que não é WhatsApp.",
                f"/{contato.WHATSAPP}",
            )
        )
    if horario and not contato.horario_aceitavel(horario):
        achados.append(
            _impeditivo(
                contato.HORARIO_INVALIDO, contato.FRASE_DO_HORARIO_INVALIDO, f"/{contato.HORARIO}"
            )
        )
    return achados


def _contato_escrito_no_texto(snapshot):
    """O canal de dúvidas que alguém também escreveu à mão (238, FR-14017).

    **Aviso, e nunca impeditivo**: o texto pode trazer o canal de outro assunto, e o sistema não
    sabe distinguir. O que ele sabe é que, na próxima Retificação do contato, a cópia escrita fica
    para trás — e que duas respostas diferentes à mesma pergunta já estão no papel.

    Quem acha o canal no texto é a leitura do assistente de dúvidas, que tropeçaria nele depois.
    """
    declarado = contato.do_conteudo(snapshot)
    if not declarado.declarado:
        return []
    from processo_seletivo.duvidas.domain import canal

    achados = []
    for escrito in canal.escritos_no_texto(snapshot):
        titulo = _nome(escrito.secao, "title", "key")
        diferentes = canal.diferentes_do_declarado(escrito.contatos, declarado)
        como = (
            f"com um canal que não é o contato declarado ({contato.no_resumo(declarado)})"
            if diferentes
            else "e repete o contato, que já sai no item «Dúvidas e contato»"
        )
        achados.append(
            ValidationFinding(
                Severity.WARNING,
                "contact_written_in_text",
                f"O texto da seção «{titulo}» diz a quem perguntar, {como}. "
                f"Lá está escrito: «{escrito.paragrafo}» Confira se o trecho deve ficar.",
                f"/sections/id={escrito.secao.get('id', '')}/content",
            )
        )
    return achados


def _onde_a_convocacao_e_publicada(snapshot, *, ato):
    """O lugar da publicação, quando algum Perfil convoca por publicação (217, FR-12006, FR-12011).

    **A falta só impede a publicação**, pela regra da forma de comunicar: o acervo que não o diz
    continua retificável, e quem convoca responde onde, como na `215`. O endereço que falta impede
    as duas: declarar "outro endereço" sem dizer qual é declarar nada.
    """
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
        FORMA_POR_PUBLICACAO,
        LUGAR_OUTRO,
        LUGARES_DA_CONVOCACAO,
    )

    lugar, endereco = snapshot.get("callVenue"), snapshot.get("callVenueAddress")
    if lugar is not None and lugar not in LUGARES_DA_CONVOCACAO:
        return [
            _impeditivo(
                "call_venue_unknown",
                f"O lugar da publicação da convocação '{lugar}' não é um dos declaráveis.",
                "/callVenue",
            )
        ]
    if lugar == LUGAR_OUTRO and not str(endereco or "").strip():
        return [
            _impeditivo(
                "call_venue_address_missing",
                "Este Edital publica a convocação em outro endereço e não diz qual. Informe o "
                "endereço oficial.",
                "/callVenueAddress",
            )
        ]
    if lugar is not None or ato != ATO_DE_PUBLICACAO:
        return []
    convoca_por_publicacao = any(
        perfil.get("callForm") == FORMA_POR_PUBLICACAO and not _nenhum_marco_corta(perfil)
        for perfil in _perfis_bem_formados(snapshot)
    )
    if not convoca_por_publicacao:
        return []
    return [
        _impeditivo(
            "call_venue_missing",
            "Este Edital convoca por publicação e não diz onde. Responda na etapa Perfis de Vaga, "
            "em Onde a convocação é publicada.",
            "/callVenue",
        )
    ]


def _como_a_pessoa_convocada_atende(snapshot, *, ato):
    """A forma de atender, e a coerência dela com o que se pede na convocação (217, FR-12010 a 016).

    **É aqui que a contradição para.** Um Edital que diz "nada a fazer" e pede um documento, ou que
    diz "pelo GPS" e não pede nada, publicaria uma norma que a página do candidato desmente, e só
    outra Retificação a corrigiria. A falta da resposta impede só a publicação; a contradição,
    também a Retificação que a produziria (FR-12015).

    Só no Perfil que convoca: o que não corta não chama ninguém.
    """
    from processo_seletivo.publicacoes.domain import vocabulario_da_regra as vocabulario
    from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento

    findings = []
    eventos = snapshot.get("schedule") or []
    requerimento = (snapshot.get("matriculationRequest") or {}).get("moment")
    pede_requerimento = requerimento == nomes_do_requerimento.NA_CONVOCACAO
    for perfil in _perfis_bem_formados(snapshot):
        rotulo = perfil.get("code") or perfil.get("name") or ""
        base = f"/profiles/id={perfil.get('id', '')}"
        caminho = f"{base}/callAttendance"
        forma = perfil.get("callAttendance")
        if forma is not None and forma not in vocabulario.FORMAS_DE_ATENDER:
            findings.append(
                _impeditivo(
                    "call_attendance_unknown",
                    f"A forma de atender '{forma}', no Perfil '{rotulo}', não é uma das "
                    "declaráveis.",
                    caminho,
                )
            )
            continue
        if _nenhum_marco_corta(perfil):
            continue
        if forma is None:
            if ato == ATO_DE_PUBLICACAO:
                findings.append(
                    _impeditivo(
                        "profile_cuts_without_call_attendance",
                        f"O Perfil '{rotulo}' convoca e não diz como a pessoa convocada atende. "
                        "Responda na etapa Perfis de Vaga — uma vez para todos os Perfis, no "
                        "controle do Edital.",
                        caminho,
                    )
                )
            continue
        pedidos = [
            requisito.get("name") or ""
            for requisito in documentos_da_convocacao_do_perfil(snapshot, perfil)
        ]
        if pede_requerimento:
            pedidos.append("Requerimento de Matrícula")
        if forma == vocabulario.ATENDE_PELO_GPS and not pedidos:
            findings.append(
                _impeditivo(
                    "call_via_gps_without_request",
                    f"O Perfil '{rotulo}' diz que a pessoa convocada atende pelo GPS, e nada é "
                    "pedido na convocação. Peça um documento ou o Requerimento de Matrícula na "
                    "convocação, na etapa Inscrição, ou mude a resposta.",
                    caminho,
                )
            )
        if forma == vocabulario.NADA_A_FAZER and pedidos:
            findings.append(
                _impeditivo(
                    "call_nothing_with_request",
                    f"O Perfil '{rotulo}' diz que a pessoa convocada não tem nada a fazer, e a "
                    f"convocação pede: {'; '.join(pedidos)}. Tire o pedido, na etapa Inscrição, "
                    "ou mude a resposta.",
                    caminho,
                )
            )
        if forma not in vocabulario.ATENDEM_FORA_DO_PORTAL:
            continue
        evento = vocabulario.evento_do_atendimento(perfil, eventos)
        if perfil.get("callAttendanceEventId") and evento is None:
            findings.append(
                _impeditivo(
                    "call_event_missing",
                    f"O Evento em que se atende a convocação, no Perfil '{rotulo}', não está no "
                    "Cronograma ou foi cancelado. Escolha outro, ou nenhum.",
                    f"{base}/callAttendanceEventId",
                )
            )
        elif forma == vocabulario.ATENDE_PESSOALMENTE and not (evento or {}).get("location"):
            findings.append(
                ValidationFinding(
                    Severity.WARNING,
                    "call_in_person_without_place",
                    f"O Perfil '{rotulo}' manda atender pessoalmente e não aponta Evento com "
                    "local. A comissão terá de informar o local em cada convocação.",
                    f"{base}/callAttendanceEventId",
                )
            )
    return findings


def _marco_sem_regra_de_corte(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Marco sem regra de corte classifica e não convoca — e isso passa a ser dito (032, FR-461).

    **A distinção que esta função existe para fazer**: *ausência* de `cutRule` e `cutRule` que
    declara **não governar Etapa alguma** são estados diferentes, e só o primeiro dispara. A `014`
    criou o segundo de propósito (`FR-224`): a regra existe, a faixa nasce, e a convocação alcança
    — é o Edital 69/2026 da amostra, que sorteia, publica, convoca e manda comparecer, sem análise
    documental entre a ordem e a chamada. Cobrar dele uma regra que ele **tem** seria falso
    positivo no Edital mais simples e mais comum do acervo, e ruído treina a pessoa a ignorar a
    família inteira — que é o oposto do que o Princípio IV pede.

    **Aviso, e não impedimento — quando outro marco do Perfil corta.** Marco que não corta é
    legítimo, e a `014` fechou isso por escrito. O Perfil em que **nenhum** marco corta é outra
    coisa, e é recusa de `_perfil_sem_corte` (046, `FR-752`); a `D-G1` de 19/09, que mandava tornar
    este aviso impeditivo por marco, foi substituída pela `D-002` da `046`.

    O que a auditoria mediu (`ACH-46`) foi o silêncio: a tela dizia *"sem ele, a Etapa
    seguinte recebe todos os habilitados"* — verdade, e a metade menos importante. A consequência
    que importa é a outra ponta da cadeia, e a mensagem a nomeia inteira.

    **Recebe `ato` ainda sendo aviso**, e é deliberado: aviso não impede publicação nenhuma, mas
    sem o recorte a Retificação do Edital do acervo viria cheia de avisos sobre o que aquele Edital
    publicou e não tem como deixar de ter publicado.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        # **O Perfil em que nenhum marco corta tem um relato só** (046, `FR-753`): a recusa de
        # `_perfil_sem_corte`, que diz o que resolve. Um aviso por marco em cima dela seria a
        # mesma causa três vezes, e a que resolve ficaria no meio.
        if _nenhum_marco_corta(perfil):
            continue
        for marco in _marcos_bem_formados(perfil):
            if marco.get("cutRule"):
                continue
            findings.append(
                ValidationFinding(
                    severity=Severity.WARNING,
                    code="milestone_without_cut_rule",
                    message=(
                        f"O marco {_marco_nomeado(marco)} não declara regra de corte. Sem corte "
                        "não há geração, sem geração não há faixa, e sem faixa não há convocação: "
                        "este marco classifica e não convoca. Declare a regra na etapa "
                        "Classificação — ela pode declarar que não governa Etapa alguma."
                    ),
                    path=(
                        f"/profiles/id={perfil.get('id', '')}"
                        f"/classificationMilestones/id={marco.get('id', '')}/cutRule"
                    ),
                )
            )
    return findings


def _metodo_do_sorteio_publicavel(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Quem ordena por sorteio publica o método que o governa (032, FR-467).

    **O `ACH-50` da auditoria de 16/09/2026**: um Edital de sorteio foi publicado sem algoritmo,
    sem fonte, sem semente, sem normalização e sem regra de substituição. A tela já dizia que *"o
    método é conteúdo publicado do Edital"*; o que faltava era a verificação. Sem o método
    publicado, quem recebe o resultado não tem contra o que conferir o sorteio — e a verificação
    pública que a `021` construiu fica sem base normativa.

    **É a ausência, e não a declaração pela metade.** O método incompleto já tem achado próprio
    desde a `026` — `draw_method_invalid`, que reusa `_validar_metodo_de_sorteio` e confere os sete
    campos, a fonte que o sistema consulta e as duas regras com identificador e frase. Este trata
    do caso em que não há método nenhum: nem próprio no marco, nem comum na raiz do Edital.

    **A resolução é uma só** — `marcos.metodo_que_governa`, que é o ponto único desde a `030`. Uma
    segunda leitura aqui divergiria da do renderizador na primeira mudança, e a divergência
    apareceria como documento publicado dizendo uma coisa e sorteio fazendo outra.

    **Marco sem identidade não é endereçável**, e por isso a resolução não o alcança: ele recebe o
    achado, o que erra pelo lado que recusa. Quem tem a mensagem certa para ele é a conferência de
    forma, que já o acusa.

    **Só na publicação**, e não alcança a Retificação: `orderProduction` vazio é o estado legítimo
    de todo marco do acervo, e um Edital que declarou o sorteio antes desta feature não pode ficar
    irretificável por não ter dito o que a capacidade não pedia.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            identidade = marco.get("id")
            metodo = (
                marcos.metodo_que_governa(snapshot, perfil_id=perfil.get("id"), marco_id=identidade)
                if identidade
                else None
            )
            if not marcos.ordena_por_sorteio(
                marco.get("orderProduction") or "", metodo_declarado=bool(metodo)
            ):
                continue
            if metodo:
                continue
            findings.append(
                ValidationFinding(
                    severity=Severity.BLOCKING_ERROR,
                    code="drawn_milestone_without_method",
                    message=(
                        f"O marco {_marco_nomeado(marco)} ordena por sorteio, e o sorteio não "
                        "está declarado — nem o deste Edital, nem um próprio do marco. Sem ele "
                        "publicado, ninguém consegue conferir o resultado. Declare-o na etapa "
                        "Classificação."
                    ),
                    path=(
                        f"/profiles/id={perfil.get('id', '')}"
                        f"/classificationMilestones/id={identidade or ''}/drawMethod"
                    ),
                )
            )
    return findings


EXTRACAO_INVIAVEL = "draw_occurrence_not_after_registration"
# **Outro código na Retificação, e não a mesma advertência com outra severidade** (`102`, R-004).
# `advertencias_do_ato` subtrai da lista da Retificação todo código que impediria a publicação: com
# um código só, a advertência sumiria justamente onde a FR-2656 a quer. É a armadilha que
# `_etapa_sem_resultado` já registra.
EXTRACAO_INVIAVEL_NA_RETIFICACAO = "draw_occurrence_not_after_registration_on_retification"


def fim_das_inscricoes(snapshot: dict, agora: datetime) -> datetime | None:
    """O fim que o congelamento obedece, ou `None` quando não há um fim a comparar (`102`).

    Sem período marcado, com mais de um, com o período cancelado ou sem término, não há. A tela da
    composição pergunta aqui a mesma coisa que a publicação (207, FR-11111, FR-11122).
    """
    marcados = sum(
        1
        for _, evento in _eventos_bem_formados(snapshot)
        if evento.get("isRegistrationPeriod") is True
    )
    if marcados != 1:
        return None
    periodo = periodo_de_inscricoes(snapshot, agora, suspensao=SO_PELAS_DATAS)
    return None if periodo.cancelado else periodo.fim


def limite_da_extracao(metodo: dict) -> datetime | None:
    """A partir de quando a extração vale, para fonte que publica só a data (`102`)."""
    from processo_seletivo.sorteios.domain import viabilidade
    from processo_seletivo.sorteios.infrastructure.fontes import publica_so_a_data

    return viabilidade.limite_previsto(
        metodo.get("occurrenceAt"), so_a_data=publica_so_a_data(metodo.get("source"))
    )


def limite_inviavel(metodo: dict, fim: datetime | None) -> datetime | None:
    """O limite da extração, quando nenhum congelamento cabe antes dele; senão, `None`."""
    from processo_seletivo.sorteios.domain import viabilidade

    limite = limite_da_extracao(metodo)
    return limite if viabilidade.inviavel(limite, fim) else None


def _extracao_inviavel(
    snapshot: dict, *, ato: str, agora: datetime, marcos_sorteados: frozenset
) -> list[ValidationFinding]:
    """A extração declarada que o sorteio sempre recusará (`102`, FR-2652–FR-2657).

    **O Edital 72/2026.** Inscrições até 28/10 às 9h; Loteria Federal, extração declarada para 28/10
    às 20h05. A Caixa publica só a data, a data vale a partir de 00h00, e a relação só se congela
    depois do fim das inscrições — nenhum congelamento possível vinha antes da extração. O sistema
    sabia as três coisas na publicação, e a recusa só apareceu no dia do sorteio, com o certame em
    curso e sem saída barata.

    **O fim vem de `periodo_de_inscricoes`**, a leitura que o congelamento obedece, e não de uma
    leitura própria do `endAt`: se as duas divergissem, a publicação recusaria um cronograma que o
    congelamento aceita. Com dois Eventos marcados o achado recua, como em
    `_periodo_de_inscricoes_encerrado`, e o período cancelado ou sem término não tem fim a comparar.

    **Método com outro defeito não recebe este achado.** Fonte fora do vocabulário, instante
    ilegível ou campo faltando já têm achado próprio, e empilhar dois relatos esconde o que resolve.
    A conferência repete a validação do método só para saber se deve se calar.

    **Impeditivo na publicação, advertência na Retificação** (D-005, D-003). A Retificação é a saída
    do Edital que já está condenado; recusá-la tiraria dele também a saída. E o método comum é
    acusado uma vez, enquanto algum marco que ele governa ainda tiver sorteio por fazer.
    """
    from processo_seletivo.editais.domain.perfis import (
        _validar_metodo_de_sorteio,
        validate_common_draw_method,
    )

    if ato not in (ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO):
        return []
    fim = fim_das_inscricoes(snapshot, agora)
    if fim is None:
        return []
    na_publicacao = ato == ATO_DE_PUBLICACAO

    def bem_formado(metodo, *, etapas=None) -> bool:
        try:
            if etapas is None:
                validate_common_draw_method(metodo, conferir_forma_da_ocorrencia=na_publicacao)
            else:
                _validar_metodo_de_sorteio(
                    metodo, etapas=etapas, conferir_forma_da_ocorrencia=na_publicacao
                )
        except ProfileValidationError:
            return False
        return True

    def achado(metodo, *, alvo, caminho):
        if not isinstance(metodo, dict):
            return None
        fonte = metodo.get("source")
        limite = limite_inviavel(metodo, fim)
        if limite is None:
            return None
        dia = limite.strftime("%d/%m/%Y")
        dia_do_fim = fim.astimezone(ZONA).strftime("%d/%m/%Y")
        mensagem = (
            f"{alvo} declara a extração de {fonte} em {dia}, e as inscrições terminam em "
            f"{_por_extenso(fim)}. {fonte} publica só a data da extração, sem o horário, e "
            "a data vale a partir de 00h00: a relação de participantes precisaria ser congelada "
            f"antes de {dia}, mas ela só pode ser congelada depois do fim das inscrições. Com este "
            "cronograma, o sorteio será sempre recusado. "
        )
        if na_publicacao:
            mensagem += (
                f"Declare uma extração de dia posterior a {dia_do_fim}, ou encerre as inscrições "
                f"antes de {dia}."
            )
        else:
            mensagem += (
                "Se a relação ainda não foi congelada, esta Retificação pode declarar uma "
                "extração de dia posterior ao congelamento. Se já foi, a saída é retificar o "
                "método e depois publicar relação nova, sucedendo a atual."
            )
        return ValidationFinding(
            severity=Severity.BLOCKING_ERROR if na_publicacao else Severity.WARNING,
            code=EXTRACAO_INVIAVEL if na_publicacao else EXTRACAO_INVIAVEL_NA_RETIFICACAO,
            message=mensagem,
            path=caminho,
        )

    findings = []
    for metodo, etapas, alvo, caminho in _metodos_com_sorteio_a_fazer(
        snapshot, ato=ato, marcos_sorteados=marcos_sorteados
    ):
        if not bem_formado(metodo, etapas=etapas):
            continue
        encontrado = achado(metodo, alvo=alvo, caminho=caminho)
        if encontrado is not None:
            findings.append(encontrado)
    return findings


def _metodos_com_sorteio_a_fazer(snapshot: dict, *, ato: str, marcos_sorteados: frozenset):
    """`(método, etapas, alvo, caminho)` de cada método que governa sorteio por fazer.

    Primeiro os próprios, na ordem dos marcos, e no fim o comum, uma vez só, enquanto algum marco
    que ele governa ainda sortear; nele, `etapas` é `None`. Na Retificação, o marco já sorteado em
    todos os recortes sai: o método dele não governa mais ato nenhum (`102`, D-003).
    """
    sorteados = {str(m) for m in marcos_sorteados} if ato == ATO_DE_RETIFICACAO else set()
    governa_o_comum = False
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            identidade = marco.get("id")
            if not identidade or str(identidade) in sorteados:
                continue
            metodo = marcos.metodo_que_governa(
                snapshot, perfil_id=perfil.get("id"), marco_id=identidade
            )
            if not metodo or not marcos.ordena_por_sorteio(
                marco.get("orderProduction") or "", metodo_declarado=True
            ):
                continue
            if not marco.get("drawMethod"):
                governa_o_comum = True
                continue
            yield (
                marco["drawMethod"],
                marco.get("stages") or [],
                f"O sorteio próprio do marco {_marco_nomeado(marco)}",
                f"/profiles/id={perfil.get('id', '')}"
                f"/classificationMilestones/id={identidade}/drawMethod",
            )
    if governa_o_comum:
        yield snapshot.get("drawMethod"), None, "O sorteio deste Edital", "/drawMethod"


OUTRO_CONCURSO_NO_TEXTO = "draw_derivation_cites_another_occurrence"
# Outro código na Retificação, pela razão de `EXTRACAO_INVIAVEL_NA_RETIFICACAO`.
OUTRO_CONCURSO_NO_TEXTO_NA_RETIFICACAO = "draw_derivation_cites_another_occurrence_on_retification"


def _concurso_citado_no_texto(
    snapshot: dict, *, ato: str, marcos_sorteados: frozenset
) -> list[ValidationFinding]:
    """O texto da derivação cita um concurso que não é o declarado (`116`, FR-13630 a FR-13633).

    **O número antigo atravessava o reaproveitamento dentro da prosa.** A cópia deixa o concurso
    para trás (D-009) e traz a derivação, que é regra; quando ela dizia "concurso 5900: a extração
    de sábado…", o Edital novo publicava o 7777 numa linha e o 5900 na seguinte. O sorteio usaria o
    declarado, mas o documento oficial afirmaria os dois.

    **Cala-se quando o texto cita também o declarado** — "a seguinte à do concurso 6114, isto é, o
    concurso 6115" —, e quando não há concurso declarado: essa falta já tem frase própria.

    **Impede na publicação e adverte na Retificação**: a Retificação é a saída de quem já publicou.
    """
    if ato not in (ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO):
        return []
    na_publicacao = ato == ATO_DE_PUBLICACAO
    findings = []
    for metodo, _, alvo, caminho in _metodos_com_sorteio_a_fazer(
        snapshot, ato=ato, marcos_sorteados=marcos_sorteados
    ):
        if not isinstance(metodo, dict) or not isinstance(metodo.get("derivation"), str):
            continue
        declarado = str(metodo.get("occurrence") or "")
        citado = concurso_no_texto.outro_concurso(metodo["derivation"], declarado)
        if citado is None:
            continue
        findings.append(
            ValidationFinding(
                severity=Severity.BLOCKING_ERROR if na_publicacao else Severity.WARNING,
                code=(
                    OUTRO_CONCURSO_NO_TEXTO
                    if na_publicacao
                    else OUTRO_CONCURSO_NO_TEXTO_NA_RETIFICACAO
                ),
                message=(
                    f"{alvo}: o texto de «{nomes_do_sorteio.nome('derivation')}» cita o concurso "
                    f"{citado}, e o declarado é o {declarado}. O documento diria os dois. "
                    + (
                        f"Escreva no texto o {declarado}, ou tire o número, na etapa Classificação."
                        if na_publicacao
                        else "Esta Retificação pode corrigir o texto."
                    )
                ),
                path=f"{caminho}/derivation",
            )
        )
    return findings


CONCURSO_JA_REALIZADO = "draw_occurrence_already_drawn"
CONCURSO_NAO_VERIFICADO = "draw_occurrence_not_checked"
CONCURSO_AINDA_NAO_REALIZADO = "draw_occurrence_not_drawn_yet"
CONCURSO_FORA_DA_FORMA = "draw_occurrence_malformed"
DATA_FORA_DA_CONTAGEM = "draw_occurrence_date_unexpected"


def achado_da_data(referencia, aviso: str) -> ValidationFinding:
    """O dia que não é o que se espera da Loteria Federal (227, FR-12905). Nunca impede."""
    return ValidationFinding(
        severity=Severity.WARNING,
        code=DATA_FORA_DA_CONTAGEM,
        message=f"{referencia.alvo}: {aviso}",
        path=referencia.caminho,
    )


def _situacao_da_referencia(situacoes, *, ato: str) -> list[ValidationFinding]:
    """O concurso declarado já foi realizado? A resposta da fonte, por método (`116`, FR-3634).

    **O caso é o concurso 5000, de 2015, declarado para dezembro de 2026.** Ele atravessava a
    composição, a publicação e o congelamento, e só era recusado na constituição do sorteio, com o
    certame em curso e a saída custando uma Retificação e uma relação nova.

    **A situação vem pronta** (`sorteios/application/conferencia.py`): quais referências conferir —
    os métodos que governam marco com sorteio a fazer, e na Retificação só as introduzidas — é
    pergunta do orquestrador, e a consulta é de rede, fora da transação. Aqui ela vira achado:
    realizado impede, inconclusivo adverte, e ainda não realizado é `INFO`, que não impede e não
    adverte, porque nada de errado foi encontrado (D-003). O caminho é o do método, como na `102`,
    para a revisão levar ao campo.

    **A forma inválida na publicação não é repetida aqui**: a conferência de forma do método já a
    acusa (`perfis._validar_forma_da_ocorrencia`, FR-3624). Na Retificação a forma do método não é
    reconferida (a FR-514 da `035`), e então é a situação que impede a referência introduzida.

    A mensagem é a mesma na submissão, na publicação e na Retificação (`contracts/mensagens.md`).

    **A data declarada tem achado próprio** (227, FR-12905): o número pode estar certo e o dia não.
    """
    if situacoes is None:
        return []
    from processo_seletivo.sorteios.domain import conferencia

    ato_da_conferencia = (
        conferencia.RETIFICACAO if ato == ATO_DE_RETIFICACAO else conferencia.PUBLICACAO
    )
    findings = []
    for item in situacoes:
        estado = item.situacao.estado
        if estado == conferencia.REFERENCIA_INVALIDA and ato == ATO_DE_PUBLICACAO:
            continue
        severidade, codigo = {
            conferencia.REALIZADO: (Severity.BLOCKING_ERROR, CONCURSO_JA_REALIZADO),
            conferencia.INCONCLUSIVO: (Severity.WARNING, CONCURSO_NAO_VERIFICADO),
            conferencia.AINDA_NAO_REALIZADO: (Severity.INFO, CONCURSO_AINDA_NAO_REALIZADO),
            conferencia.REFERENCIA_INVALIDA: (Severity.BLOCKING_ERROR, CONCURSO_FORA_DA_FORMA),
        }[estado]
        findings.append(
            ValidationFinding(
                severity=severidade,
                code=codigo,
                message=f"{item.referencia.alvo}: {item.mensagem(ato_da_conferencia)}",
                path=item.referencia.caminho,
            )
        )
        if aviso := item.aviso_da_data(ato_da_conferencia):
            findings.append(achado_da_data(item.referencia, aviso))
    return findings


def _coerencia_da_forma_da_ordem(snapshot: dict) -> list[ValidationFinding]:
    """O marco não publica duas declarações incompatíveis sobre como a ordem nasce (030, FR-413).

    **A regra está escrita em `data-model.md`**: `POR_PONTUACAO` com método de sorteio preenchido é
    válido no rascunho — é o campo oculto que a FR-418 exige, e é ele que faz trocar a resposta não
    apagar o que já foi declarado — e **recusado na publicação**.

    **Por que a projeção de `edital_snapshot` não basta.** Ela descarta o método impertinente ao
    compor o snapshot, e com isso o ato de publicação nunca chega aqui com a contradição. A
    Retificação não passa por ela: ela opera sobre o conteúdo vigente, campo a campo, e uma
    Alteração que troque **só** `orderProduction` de `POR_SORTEIO` para `POR_PONTUACAO` deixa o
    `drawMethod` do marco onde estava. O resultado seria norma publicada dizendo, no mesmo objeto,
    que a ordem nasce da pontuação e que o sorteio tem fonte, ocorrência e regra de substituição.

    A recusa nomeia a saída, porque ela existe e é uma só: alterar os dois no mesmo ato. Um ato que
    muda a forma da ordem **é** um ato sobre o método, e separá-los publica a metade.
    """
    findings = []
    for perfil in _perfis_bem_formados(snapshot):
        for marco in _marcos_bem_formados(perfil):
            if marco.get("orderProduction") != "POR_PONTUACAO" or not marco.get("drawMethod"):
                continue
            findings.append(
                ValidationFinding(
                    severity=Severity.BLOCKING_ERROR,
                    code="order_production_contradiz_o_metodo",
                    message=(
                        f"O marco {marco.get('code', '')} declara que a ordem nasce da pontuação "
                        "e publica método de sorteio. As duas coisas não valem ao mesmo tempo: "
                        "retire o método no mesmo ato que muda a forma da ordem, ou mantenha a "
                        "forma por sorteio."
                    ),
                    path=(
                        f"/profiles/id={perfil.get('id', '')}"
                        f"/classificationMilestones/id={marco.get('id', '')}/orderProduction"
                    ),
                )
            )
    return findings


def _periodo_de_inscricoes(snapshot: dict) -> list[ValidationFinding]:
    """Um período, no máximo — e nenhum é aviso, não impedimento (FR-004 da 009).

    A constraint do banco garante um por Cronograma na elaboração. Ela não alcança o conteúdo
    publicado: duas Retificações sucessivas marcam dois Eventos, cada uma partindo de uma versão
    em que só o outro estava marcado, e o resultado passaria sem que nada acusasse. A publicação é
    onde esse estado para.

    A ausência de marca é caso legítimo: nem todo Edital abre inscrição por este sistema nesta
    versão. Ele continua publicável, e simplesmente não recebe inscrições.
    """
    eventos = snapshot.get("schedule")
    if not isinstance(eventos, list):
        return []
    # Item malformado é assunto da forma declarada, que já o reporta. Aqui ele é ignorado para
    # que a coerência não vire um segundo relato do mesmo defeito — nem uma exceção.
    marcados = [
        evento
        for evento in eventos
        if isinstance(evento, dict) and evento.get("isRegistrationPeriod") is True
    ]
    if len(marcados) > 1:
        return [
            _impeditivo(
                "registration_period_ambiguous",
                "Mais de um Evento do Cronograma está marcado como período de inscrições. "
                f"São {len(marcados)}, e o Edital precisa de um só.",
                "/schedule",
            )
        ]
    if not marcados:
        return [
            ValidationFinding(
                Severity.WARNING,
                "registration_period_missing",
                "Nenhum Evento do Cronograma está marcado como período de inscrições. "
                "O Edital será publicado, mas não receberá inscrições pelo sistema.",
                "/schedule",
            )
        ]
    return []


# --- O cronograma conferido contra o instante do ato (028) --------------------------------------
#
# As três verificações abaixo existem porque o reaproveitamento copia o conteúdo normativo inteiro,
# datas inclusive, e nada acusava o Edital que nascia com o cronograma do ano anterior. Nenhuma
# delas move data: elas dizem, e quem declara prazo continua sendo quem assina o Edital.
#
# **As três valem só no ato de publicação.** No acervo, Evento vencido é a condição normal — o
# cronograma de todo Edital publicado vence com o tempo —, e produzi-las numa Retificação faria
# toda correção de vírgula carregar uma advertência por Evento. O que se repete a cada ato deixa de
# ser lido, e recusar prenderia o acervo inteiro. É a mesma forma que a `027` pratica em
# `_linha_geral_exigida` e `_acervo_sem_quadro`, pela mesma razão (FR-354).


def _instante(texto) -> datetime | None:
    """O instante declarado, ou nada quando o texto não descreve um.

    **Recuar em silêncio é deliberado.** Quem acusa texto que não é instante é a conferência de
    forma — `EVENTO_PUBLICADO` com o padrão `INSTANTE` —, e empilhar duas acusações sobre a mesma
    causa esconde a que resolve. É o mesmo recuo que `_perfis_bem_formados` pratica um nível acima.

    Instante sem deslocamento também não passa: comparar ingênuo com consciente levanta exceção, e
    a forma publicada exige o deslocamento. Quem o omitiu já tem achado próprio.
    """
    if not isinstance(texto, str):
        return None
    try:
        lido = datetime.fromisoformat(texto)
    except ValueError:
        return None
    return lido if lido.tzinfo is not None else None


def _eventos_bem_formados(snapshot: dict) -> list[tuple[int, dict]]:
    """Os Eventos que são objetos, com a posição em que foram declarados."""
    eventos = snapshot.get("schedule")
    if not isinstance(eventos, list):
        return []
    return [(posicao, evento) for posicao, evento in enumerate(eventos) if isinstance(evento, dict)]


def _nome_do_evento(evento: dict) -> str:
    """Como a mensagem chama o Evento — o que a pessoa digitou, e não o identificador."""
    for chave in ("description", "type"):
        valor = evento.get(chave)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return "sem descrição"


def _por_extenso(instante: datetime) -> str:
    """O instante como quem lê o Edital o escreve, na zona institucional (UX-047).

    Nunca texto ISO cru e nunca UTC: a auditoria de 13/09/2026 registrou como achado próprio a
    conferência que devolvia JSON Pointer e instante em UTC a quem só queria saber que data mudar.
    """
    return instante.astimezone(ZONA).strftime("%d/%m/%Y às %H:%M")


def _declaracao_do_requerimento(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Momento declarado sem texto de declaração — **erro impeditivo** (029, `FR-407`).

    **Impeditivo, e não advertência.** O texto é o que o candidato aceita, e é o que o cancelamento
    por informação falsa invoca. Sem ele, o aceite da `FR-393` guardaria o resumo de uma string
    vazia: um aceite de nada, gravado como se fosse aceite de alguma coisa. E publicação é ato
    imutável — o Edital nasceria com um requerimento inaceitável, e a correção não seria digitar de
    novo, e sim Retificar.

    **Condicionado ao ato de publicação**, como os achados que a `028` acrescentou. Uma exigência
    impeditiva sem esse recorte bloquearia toda Retificação de todo Edital do acervo, inclusive as
    que corrigem uma data e nada têm com requerimento — é a lição que a `027` deixou escrita.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    declaracao = snapshot.get("matriculationRequest")
    if not isinstance(declaracao, dict) or not declaracao.get("moment"):
        return []
    if (declaracao.get("declarationText") or "").strip():
        return []
    return [
        ValidationFinding(
            Severity.BLOCKING_ERROR,
            "matriculation_request_without_declaration",
            "O Edital exige Requerimento de Matrícula e não tem o texto da declaração de "
            "veracidade. O candidato precisa aceitar um texto, e não um campo vazio.",
            "matriculationRequest/declarationText",
        )
    ]


def _eventos_vencidos(snapshot: dict, *, ato: str, agora: datetime) -> list[ValidationFinding]:
    """Evento cujo início ou término já passou — advertência, nunca recusa (FR-343).

    **Advertência porque existe Edital legítimo com Evento vencido**: o que registra o que já
    ocorreu, o que abre inscrições e é publicado no mesmo dia. Recusar transformaria "esta data já
    passou" em "este Edital não pode existir".

    **Um achado por Evento**, e ele nomeia o término quando os dois passaram (FR-343a): é o
    instante mais tardio, o que diz que o Evento inteiro acabou. O caminho acompanha o instante
    nomeado, para que a âncora leve ao campo de que a frase fala.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for posicao, evento in _eventos_bem_formados(snapshot):
        inicio = _instante(evento.get("startAt"))
        termino = _instante(evento.get("endAt"))
        if not vencido(inicio, termino, agora=agora):
            continue
        alvo = instante_vencido(inicio, termino, agora=agora)
        campo = "endAt" if alvo is termino else "startAt"
        quando = "terminou" if campo == "endAt" else "começou"
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                "schedule_event_in_past",
                f"O Evento '{_nome_do_evento(evento)}' {quando} em {_por_extenso(alvo)}, "
                f"que já passou. O Edital será publicado com esta data como ela está.",
                f"{_caminho_da_entidade('schedule', evento, posicao)}/{campo}",
            )
        )
    return findings


def _ano_dos_eventos(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """Evento cujo ano diverge do ano do Edital — advertência, nunca recusa (FR-344).

    **Nunca recusa, e são duas as razões.** Um Edital de 2027 publicado em dezembro de 2026 marca
    legitimamente eventos dos dois anos; e o `year` do Edital é **não retificável** pelo contrato da
    `026`, de modo que um impedimento apontaria para um campo que ninguém pode mexer.

    **O ano é o do início, e nunca o do término.** Um Evento que começa em dezembro e termina em
    janeiro é a definição de período que atravessa o ano; conferir os dois acusaria todo Edital de
    fim de ano, que é exatamente o caso que esta advertência não quer incomodar.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    ano = snapshot.get("year")
    if isinstance(ano, bool) or not isinstance(ano, int):
        return []
    findings = []
    for posicao, evento in _eventos_bem_formados(snapshot):
        inicio = _instante(evento.get("startAt"))
        if inicio is None or ano_do_evento(inicio) == ano:
            continue
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                "schedule_event_year_mismatch",
                f"O Evento '{_nome_do_evento(evento)}' começa em {_por_extenso(inicio)}, que é "
                f"de {ano_do_evento(inicio)}, e o Edital é de {ano}. Confira se a data é a desta "
                "oferta.",
                f"{_caminho_da_entidade('schedule', evento, posicao)}/startAt",
            )
        )
    return findings


def _periodo_de_inscricoes_encerrado(
    snapshot: dict, *, ato: str, agora: datetime
) -> list[ValidationFinding]:
    """Publicar um Edital cujas inscrições já fecharam é publicar um certame que ninguém pode
    disputar — e é o único achado desta feature que fecha porta (FR-346).

    **A leitura não é escrita aqui.** `periodo_de_inscricoes` é a função que o **portal** obedece
    para decidir se aceita uma inscrição; se a validação dissesse "encerrado" e o portal dissesse
    "aberto", o sistema recusaria publicar um Edital que em seguida receberia inscrição — dado
    independente e divergente, que é o que o Princípio II proíbe. O `>` estrito dela é também a
    FR-347: término exatamente igual ao instante do ato ainda é prazo.

    Sem término declarado não há encerramento, e a mesma função já responde assim: inventar um fim
    seria o sistema criando prazo que o Edital não fixou.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    # **Com marca ambígua, este achado recua.** `periodo_de_inscricoes` escolhe o **primeiro**
    # Evento marcado, e com dois marcados essa escolha é arbitrária: se o primeiro estiver
    # encerrado, o conteúdo receberia `registration_period_ambiguous` **e**
    # `registration_period_closed` ao mesmo tempo, sobre uma causa só. Quem responde nesse caso é o
    # impeditivo que já existia — o Edital precisa de um período só antes de se poder dizer se ele
    # encerrou. Empilhar dois relatos esconde o que resolve.
    marcados = sum(
        1
        for _, evento in _eventos_bem_formados(snapshot)
        if evento.get("isRegistrationPeriod") is True
    )
    if marcados != 1:
        return []
    periodo = periodo_de_inscricoes(snapshot, agora, suspensao=SO_PELAS_DATAS)
    # O período cancelado também está encerrado (RC-119), mas não pela data: dizer que ele
    # "encerrou em" um término futuro seria falso, e este achado é sobre o término (`FR-346`).
    if periodo.estado != ENCERRADO or periodo.fim is None or periodo.cancelado:
        return []
    designado = evento_designado(snapshot) or {}
    posicao = next(
        (posicao for posicao, evento in _eventos_bem_formados(snapshot) if evento is designado),
        0,
    )
    return [
        _impeditivo(
            "registration_period_closed",
            f"O período de inscrições encerrou em {_por_extenso(periodo.fim)}. Publicado assim, "
            "o Edital não receberá inscrição alguma — corrija a data do Evento na etapa "
            "Cronograma antes de publicar.",
            f"{_caminho_da_entidade('schedule', designado, posicao)}/endAt",
        )
    ]


def _periodo_de_inscricoes_cancelado(
    snapshot: dict, *, ato: str, agora: datetime
) -> list[ValidationFinding]:
    """Publicar com o período de inscrições declarado cancelado é publicar sem inscrição (RC-119).

    Desde 28/09/2026 o período `CANCELADO` não recebe inscrição (`inscricoes/domain/periodo.py`), e
    publicá-lo assim é o caso que a `028`, `FR-346`, impede para o período vencido: um certame que
    ninguém pode disputar. **Código próprio, e não o do vencido**: a `FR-347` proíbe produzir aquele
    impedimento com término futuro — que é o normal aqui —, e a `FR-348` pede um código por achado.

    A mesma leitura do portal, pela mesma razão do achado do vencido, e o mesmo recuo com marca
    ambígua: quem responde ali é o impeditivo que já existia.

    **O que fazer** tem dois caminhos, e a frase diz os dois: o cancelamento só se declara pela API
    (`045`, `FR-736`), e é por ela que se retira; ou o período designado passa a ser outro Evento,
    na etapa Inscrição.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    marcados = sum(
        1
        for _, evento in _eventos_bem_formados(snapshot)
        if evento.get("isRegistrationPeriod") is True
    )
    if (
        marcados != 1
        or not periodo_de_inscricoes(snapshot, agora, suspensao=SO_PELAS_DATAS).cancelado
    ):
        return []
    designado = evento_designado(snapshot) or {}
    posicao = next(
        (posicao for posicao, evento in _eventos_bem_formados(snapshot) if evento is designado),
        0,
    )
    return [
        _impeditivo(
            "registration_period_cancelled",
            f"O Evento '{_nome_do_evento(designado)}', designado como período de inscrições, está "
            "declarado cancelado, e período cancelado não recebe inscrição: publicado assim, o "
            "Edital não receberá inscrição alguma. Designe outro Evento como período na etapa "
            "Inscrição, ou retire a declaração de cancelamento pela API antes de publicar.",
            f"{_caminho_da_entidade('schedule', designado, posicao)}/status",
        )
    ]


def _coerencia_dos_anexos(snapshot: dict) -> list[ValidationFinding]:
    """O que impede publicar um Edital cujos anexos não estão de pé (020, FR-005, FR-023).

    Três regras, e a terceira é a que dá nome à feature. **Rótulo vazio** é impeditivo porque o
    documento publicado cita o anexo por ele: sem rótulo, o Edital manda o candidato a um anexo que
    não tem nome. **Referência pendurada** é impeditivo porque um requisito que aponta anexo
    inexistente é exatamente o defeito que a `020` veio corrigir, entrando pela porta de trás — a
    Retificação que remove o anexo e esquece o vínculo.

    **Rótulo repetido é aviso, e não impedimento**, porque rótulo não é identidade: dois anexos
    podem legitimamente se chamar igual — o Edital que publica dois modelos de declaração sob o
    mesmo título —, e recusar a publicação por isso seria o sistema decidindo redação por norma.
    """
    anexos = snapshot.get("attachments")
    if not isinstance(anexos, list):
        return []
    findings = []
    identidades = set()
    vistos = {}
    for indice, anexo in enumerate(anexos):
        if not isinstance(anexo, dict):
            continue
        caminho = _caminho_da_entidade("attachments", anexo, indice)
        identidades.add(str(anexo.get("id")))
        rotulo = anexo.get("label")
        if not isinstance(rotulo, str) or not rotulo.strip():
            findings.append(
                _impeditivo(
                    "attachment_label_required",
                    "O Anexo precisa de rótulo: é por ele que o Edital o cita.",
                    caminho,
                )
            )
        elif rotulo.strip() in vistos:
            findings.append(
                ValidationFinding(
                    Severity.WARNING,
                    "attachment_duplicate_label",
                    f"Dois Anexos têm o mesmo rótulo: '{rotulo.strip()}'.",
                    caminho,
                )
            )
        else:
            vistos[rotulo.strip()] = indice
    for indice, documento in enumerate(snapshot.get("documentRequirements") or []):
        if not isinstance(documento, dict):
            continue
        vinculo = documento.get("attachmentId")
        if vinculo is not None and str(vinculo) not in identidades:
            findings.append(
                _impeditivo(
                    "attachment_reference_dangling",
                    f"O Documento Exigido '{documento.get('name', '')}' aponta um Anexo que não "
                    "existe nesta versão do Edital.",
                    _caminho_da_entidade("documentRequirements", documento, indice),
                )
            )
    return findings


# A remissão a anexo no texto: a palavra em qualquer caixa, o numeral romano **só em maiúsculas**,
# como os Editais o escrevem, ou arábico. Aceitar o romano em minúsculas faria "anexo civil" ou
# "anexo dim" virarem remissão.
_REMISSAO_A_ANEXO = re.compile(r"(?i:\banexos?)\s+(?P<rotulo>[IVXLCDM]+|\d+)\b")
ANEXO_CITADO_SEM_ROTULO = "attachment_cited_without_label"
# O rótulo que **abre** pelo identificador — "IV — Formulário", "2. Declaração", "IV" — também é o
# Anexo IV ou o 2: o autor não é obrigado a repetir a palavra no rótulo de um Anexo, e sem isto a
# remissão certa ao "ANEXO IV" recebia o aviso (revisão do PR 221).
_ROTULO_QUE_ABRE_PELO_IDENTIFICADOR = re.compile(
    r"^\s*(?P<rotulo>[IVXLCDM]+|\d+)(?=\s*(?:[—–\-.:)]|$))"
)


def _secoes_textuais(snapshot: dict):
    """`(posição, seção)` das textuais do conteúdo, na ordem em que o documento as imprime."""
    itens = snapshot.get("sections")
    if not isinstance(itens, list):
        return []
    return [
        (posicao, item)
        for posicao, item in enumerate(itens)
        if isinstance(item, dict) and item.get("type") == TEXTUAL
    ]


def _anexo_citado_sem_rotulo(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """ "ANEXO IV" citado no texto, e nenhum Anexo publicado com esse rótulo (RC-21, DP-20).

    **Aviso, e nunca impeditivo — decidido pelo usuário em 28/09.** A remissão casa também o
    *"Anexo III da Resolução…"*, que é de outro ato, e o sistema não tem como distinguir as duas: um
    impeditivo recusaria o Edital certo. Nenhum requisito da `020` cobre a remissão no texto; a
    `FR-006` de lá proíbe derivar ou renumerar o rótulo, e não proíbe conferi-lo — o que esta regra
    faz é só ler.

    **Por que importa.** O RC-21 se materializou no estudo de 21/09: o 140/2025 citava o ANEXO IV e
    não o publicava. Desde 28/09 o PDF do sistema é o documento oficial do piloto, e a remissão a um
    anexo que não existe é norma que manda o candidato a lugar nenhum.

    **Só no ato de publicação**, como a Etapa sem Evento: a Revisão é onde a correção não custa
    nada. Na Retificação o aviso não foi pedido, e fica fora.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    publicados = set()
    for anexo in snapshot.get("attachments") or []:
        if isinstance(anexo, dict) and isinstance(anexo.get("label"), str):
            publicados.update(
                achado["rotulo"] for achado in _REMISSAO_A_ANEXO.finditer(anexo["label"])
            )
            abre = _ROTULO_QUE_ABRE_PELO_IDENTIFICADOR.match(anexo["label"])
            if abre:
                publicados.add(abre["rotulo"])
    findings = []
    for posicao, secao in _secoes_textuais(snapshot):
        vistos = set()
        for achado in _REMISSAO_A_ANEXO.finditer(str(secao.get("content") or "")):
            rotulo = achado["rotulo"]
            if rotulo in publicados or rotulo in vistos:
                continue
            vistos.add(rotulo)
            titulo = str(secao.get("title") or secao.get("key") or "").strip()
            findings.append(
                ValidationFinding(
                    Severity.WARNING,
                    ANEXO_CITADO_SEM_ROTULO,
                    f"A seção «{titulo}» cita o ANEXO {rotulo}, e nenhum Anexo deste Edital tem "
                    "esse rótulo: o documento mandaria o candidato a um anexo que não publica. "
                    "Se a remissão é a este Edital, inclua o Anexo na etapa Anexos ou corrija o "
                    "texto na etapa Conteúdo; se é a anexo de outro ato, o aviso não impede a "
                    "publicação.",
                    f"{_caminho_da_entidade('sections', secao, posicao)}/content",
                )
            )
    return findings


VALIDADE_INVALIDA = "validade_invalida"
COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO = "complemento_da_validade_repete_prazo"

# Um número — com o extenso entre parênteses, como os Editais escrevem — seguido da unidade. Busca
# literal, e não leitura de norma: a decisão é de quem confere (187, T-005, D-006).
_PRAZO_NO_TEXTO = re.compile(r"\b\d+\s*(?:\([^)]*\)\s*)?(?:m[eê]s|meses|anos?)\b", re.IGNORECASE)


def _forma_da_validade(snapshot: dict) -> list[ValidationFinding]:
    """A regra de validade mal formada não publica (187, T-002).

    A tela e o comando já recusam; esta é a guarda do que chegar por outro canal — a Retificação
    que faz a regra nascer pela metade, a importação. Regra pela metade não se aplica, e publicada
    seria norma que o GPS não sabe executar.
    """
    return [
        _impeditivo(VALIDADE_INVALIDA, frase, f"/validity/{campo}")
        for campo, frase in problemas_da_validade(snapshot.get("validity"))
    ]


def _complemento_da_validade_repete_prazo(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """O texto da seção "Prazo de validade" parece repetir o prazo que a regra já declara (187).

    **Advertência, e não impedimento** (FR-8908; plano, nota do princípio II): impedir exigiria
    interpretar o texto, e o usuário vetou isso em 15/12/2026. O efeito operacional e a cláusula do
    documento vêm **só** da regra estruturada; o aviso põe a possível contradição diante de quem
    confere, e a Revisão mostra as duas lado a lado. Só no ato de publicação, como o das seções
    universais vazias.
    """
    if ato != ATO_DE_PUBLICACAO or not isinstance(snapshot.get("validity"), dict):
        return []
    for posicao, secao in _secoes_textuais(snapshot):
        if secao.get("key") != "prazo-de-validade":
            continue
        if _PRAZO_NO_TEXTO.search(str(secao.get("content") or "")):
            return [
                ValidationFinding(
                    Severity.WARNING,
                    COMPLEMENTO_DA_VALIDADE_REPETE_PRAZO,
                    "O texto da seção «Prazo de validade» parece repetir o prazo. A regra "
                    "declarada na seção já abre o texto no documento, e é ela que o GPS aplica: "
                    "confira se o texto não diz outro prazo e, se repetir o mesmo, deixe só o "
                    "complemento.",
                    f"{_caminho_da_entidade('sections', secao, posicao)}/content",
                )
            ]
    return []


SECAO_UNIVERSAL_VAZIA = "section_universal_empty"

# As duas seções que os quinze Editais da amostra do Cefor têm **sem exceção** (DP-20, §3): o
# preâmbulo, em que a autoridade pratica o ato — "A Diretora do Cefor [...] faz saber" —, e as
# disposições finais, com os casos omissos.
SECOES_UNIVERSAIS = ("apresentacao", "disposicoes-finais")


def _secao_universal_vazia(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A Apresentação ou as Disposições Finais vão ao ato vazias (054, FR-986).

    **Substitui o aviso da redação padrão sem revisão** (PR 220), que perdeu o objeto: desde a `054`
    o catálogo não tem redação padrão (FR-983), a textual nasce vazia e a vazia não sai no
    documento. O risco mudou de lado — do texto que ninguém escreveu indo ao ato para a seção que
    ninguém escreveu faltando nele —, e o aviso acompanhou.

    **Só as duas universais, e não toda seção vazia.** O catálogo tem as seções das quatro famílias
    da amostra, e cada Edital usa as suas: avisar as vazias seria avisar dezesseis vezes por Edital,
    e o aviso que aparece sempre é o que se aprende a ignorar.

    **Aviso, e nunca impeditivo**, como os dois de 28/09: publicar sem preâmbulo é estranho, e não é
    inválido. **Só no ato de publicação**: na Retificação o texto se corrige pela própria
    Retificação, e o aviso não foi pedido.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    findings = []
    for posicao, secao in _secoes_textuais(snapshot):
        if secao.get("key") not in SECOES_UNIVERSAIS or str(secao.get("content") or "").strip():
            continue
        titulo = str(secao.get("title") or secao.get("key") or "").strip()
        findings.append(
            ValidationFinding(
                Severity.WARNING,
                SECAO_UNIVERSAL_VAZIA,
                f"A seção «{titulo}» está vazia e não sairá no documento, e todos os Editais do "
                "Cefor a têm. Se este Edital a tem, transcreva-a na etapa Conteúdo.",
                f"{_caminho_da_entidade('sections', secao, posicao)}/content",
            )
        )
    return findings


def _condicao_dos_documentos_exigidos(snapshot: dict) -> list[ValidationFinding]:
    """A condição de exigência onde ela não cabe (131, FR-4453).

    A gravação do rascunho já recusa, mas a Retificação alcança o documento sem passar pela tela:
    tornar facultativo um documento condicional deixaria a condição sem o que ela qualifica.
    """
    requisitos = snapshot.get("documentRequirements")
    if not isinstance(requisitos, list):
        return []
    posicao = {str(r.get("id")): i for i, r in enumerate(requisitos) if isinstance(r, dict)}
    return [
        _impeditivo(
            "document_requirement_condition_incoherent",
            mensagem,
            f"/documentRequirements/{posicao.get(identidade, 0)}/{campo}",
        )
        for identidade, campo, mensagem in problemas_da_condicao(requisitos)
    ]


def _assinatura_do_responsavel(snapshot: dict) -> list[ValidationFinding]:
    """O requerimento assinado que o GPS não teria como cobrar (242, FR-14458).

    Só na conferência, e não no rascunho: a comissão liga o Requerimento e edita os documentos em
    etapas diferentes, e recusar a gravação no meio travaria quem ainda vai fazer a outra.
    """
    requisitos = snapshot.get("documentRequirements")
    if not isinstance(requisitos, list):
        return []
    posicao = {str(r.get("id")): i for i, r in enumerate(requisitos) if isinstance(r, dict)}
    pede = bool((snapshot.get("matriculationRequest") or {}).get("moment"))
    return [
        _impeditivo(
            "guardian_signature_incoherent",
            mensagem,
            f"/documentRequirements/{posicao.get(identidade, 0)}/{campo}",
        )
        for identidade, campo, mensagem in problemas_da_assinatura(
            requisitos, pede_requerimento=pede
        )
    ]


REQUERIMENTO_PEDIDO_DUAS_VEZES = "matriculation_request_asked_twice"


def _requerimento_pedido_duas_vezes(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """O Requerimento pelo GPS e também como documento exigido (029, FR-395a).

    Três modelos do GPS o trazem como documento, e ligar o formulário sem retirá-lo faz a pessoa
    responder duas vezes. Conferido o arquivo, só o formulário ainda muda, e os dois divergem.

    **Aviso, e nunca impeditivo**: quem decide se os dois convivem é o Edital (FR-395), e o arquivo
    pode ser outro papel. **Só na publicação**: a tela da Retificação não muda o momento do
    formulário nem retira documento, e o aviso mandaria fazer o que ela não oferece.
    """
    if ato != ATO_DE_PUBLICACAO:
        return []
    if not (snapshot.get("matriculationRequest") or {}).get("moment"):
        return []
    return [
        ValidationFinding(
            Severity.WARNING,
            REQUERIMENTO_PEDIDO_DUAS_VEZES,
            "Este Edital pede o Requerimento de Matrícula pelo GPS e também como documento exigido "
            f"(«{str(requisito.get('name')).strip()}»). A pessoa responderia a mesma coisa duas "
            "vezes, e os dois podem divergir. Se o documento não for outro papel, retire-o em "
            "Documentos exigidos antes de publicar.",
            f"/documentRequirements/{posicao}/name",
        )
        for posicao, requisito in requerimentos_em_documento(snapshot.get("documentRequirements"))
    ]


def _momento_dos_documentos_exigidos(snapshot: dict) -> list[ValidationFinding]:
    """Aproveitamento que aponta o que não é da inscrição deste Edital (115, FR-3566).

    A gravação do rascunho já recusa, mas a Retificação alcança o documento aproveitado sem passar
    pela tela: remover o documento da inscrição deixaria o da convocação aproveitando nada.
    """
    requisitos = snapshot.get("documentRequirements")
    if not isinstance(requisitos, list):
        return []
    posicao = {str(r.get("id")): i for i, r in enumerate(requisitos) if isinstance(r, dict)}
    return [
        _impeditivo(
            "document_requirement_moment_incoherent",
            mensagem,
            f"/documentRequirements/{posicao.get(identidade, 0)}/{campo}",
        )
        for identidade, campo, mensagem in problemas_do_momento(requisitos)
    ]


def _coerencia_dos_documentos_exigidos(snapshot: dict) -> list[ValidationFinding]:
    """Requisito inaplicável nunca seria pedido a ninguém — e ninguém perceberia (FR-006 da 009).

    A elaboração já recusa Perfil e modalidade alheios. Aqui a mesma regra vale sobre o conteúdo
    que passa a vigorar, porque uma Retificação alcança tanto o requisito quanto o Perfil que ele
    aponta: remover o Perfil deixaria para trás um documento restrito a nada.
    """
    requisitos = snapshot.get("documentRequirements")
    if not isinstance(requisitos, list):
        return []
    perfis = {
        str(perfil.get("id")): perfil
        for perfil in snapshot.get("profiles") or []
        if isinstance(perfil, dict) and perfil.get("id")
    }
    findings = []
    for indice, documento in enumerate(requisitos):
        if not isinstance(documento, dict):
            continue
        caminho = f"/documentRequirements/{indice}"
        perfil_id = documento.get("profileId")
        modalidade_id = documento.get("modalityId")
        if documento.get("modalityCode"):
            achado = _recorte_por_codigo(documento, perfis, caminho)
            if achado is not None:
                findings.append(achado)
            continue
        if perfil_id is not None and str(perfil_id) not in perfis:
            findings.append(
                _impeditivo(
                    "document_requirement_profile_unknown",
                    f"O Documento Exigido '{documento.get('name', '')}' restringe-se a um Perfil "
                    "que não existe neste Edital.",
                    caminho,
                )
            )
            continue
        if modalidade_id is None:
            continue
        alcance = [perfis[str(perfil_id)]] if perfil_id is not None else perfis.values()
        modalidades = {
            str(modalidade.get("id"))
            for perfil in alcance
            for modalidade in perfil.get("competitionModalities") or []
        }
        if str(modalidade_id) not in modalidades:
            findings.append(
                _impeditivo(
                    "document_requirement_modality_unknown",
                    f"O Documento Exigido '{documento.get('name', '')}' restringe-se a uma "
                    "modalidade que não existe no alcance declarado.",
                    caminho,
                )
            )
            continue
        if perfil_id is None:
            achado = _recorte_que_o_documento_publicado_alarga(documento, perfis, caminho)
            if achado is not None:
                findings.append(achado)
    findings.extend(_denominacoes_do_codigo(requisitos, perfis))
    return findings


def _recorte_por_codigo(documento: dict, perfis: dict, caminho: str) -> ValidationFinding | None:
    """As três recusas do recorte transversal sobre o conteúdo que passa a vigorar (044, R-007).

    A gravação do rascunho já as faz, e aqui elas valem de novo porque uma Retificação alcança o
    Perfil e a Modalidade sem passar pela gravação: remover o código do último Perfil, ou declarar
    ampla a Modalidade dele, deixaria o documento sem ninguém a quem ser pedido (FR-724, FR-704).
    """
    nome = documento.get("name", "")
    codigo = str(documento.get("modalityCode")).strip()
    if documento.get("profileId") is not None or documento.get("modalityId") is not None:
        return _impeditivo(
            "document_requirement_scope_conflict",
            f"O Documento Exigido '{nome}' recorta pela modalidade '{codigo}' em todos os Perfis, "
            "e declara também um Perfil ou a modalidade de um Perfil. Escolha um recorte só.",
            caminho,
        )
    com_o_codigo = [
        (perfil, modalidade)
        for perfil in perfis.values()
        for modalidade in perfil.get("competitionModalities") or []
        if str(modalidade.get("code") or "").strip() == codigo
    ]
    if not com_o_codigo:
        return _impeditivo(
            "document_requirement_modality_code_unknown",
            f"O Documento Exigido '{nome}' é pedido de quem concorre na modalidade '{codigo}', mas "
            "nenhum Perfil deste Edital tem modalidade com esse código. Ele não seria pedido a "
            "ninguém.",
            caminho,
        )
    for perfil, modalidade in com_o_codigo:
        ampla = perfil.get("generalCompetitionModalityId")
        if ampla and str(ampla) == str(modalidade.get("id")):
            return _impeditivo(
                "document_requirement_modality_code_general",
                f"O Documento Exigido '{nome}' é pedido de quem concorre na modalidade '{codigo}', "
                "mas ela é a ampla concorrência no Perfil "
                f"'{perfil.get('code') or perfil.get('name') or ''}'. A ampla concorrência não "
                "recorta documento.",
                caminho,
            )
    return None


def _denominacoes_do_codigo(requisitos: list, perfis: dict) -> list[ValidationFinding]:
    """O mesmo código, a mesma denominação — onde o Edital afirma que é a mesma modalidade (FR-706).

    **Só para código referido por documento transversal** (D-001): um Edital que não usa o recorte
    não afirma identidade nenhuma entre Perfis. **Só a denominação** (FR-707): percentual e
    fundamento são da cota, e a cota é por Perfil. **Um achado por código**, e não por Perfil
    divergente: com 16 Perfis num empate de 8 a 8, oito achados diriam oito problemas onde há um.

    A comparação apara as pontas e mais nada (D-005). O documento publicado imprime **uma**
    denominação no título do grupo, e não pode escolher entre duas que diferem por uma maiúscula.
    O caminho aponta os Perfis, porque é lá que se corrige.
    """
    referidos = []
    for documento in requisitos:
        if isinstance(documento, dict) and documento.get("modalityCode"):
            codigo = str(documento["modalityCode"]).strip()
            if codigo not in referidos:
                referidos.append(codigo)
    findings = []
    for codigo in referidos:
        por_denominacao = {}
        for perfil in perfis.values():
            for modalidade in perfil.get("competitionModalities") or []:
                if str(modalidade.get("code") or "").strip() != codigo:
                    continue
                denominacao = str(modalidade.get("name") or "").strip()
                rotulo = perfil.get("code") or perfil.get("name") or ""
                por_denominacao.setdefault(denominacao, []).append(rotulo)
        if len(por_denominacao) < 2:
            continue
        partes = "; ".join(
            f"'{denominacao}' em {', '.join(sorted(rotulos))}"
            for denominacao, rotulos in sorted(por_denominacao.items())
        )
        findings.append(
            _impeditivo(
                "modality_code_name_divergent",
                f"A modalidade '{codigo}' tem denominações diferentes entre os Perfis: {partes}. "
                "Um documento é pedido dela em todos os Perfis, e o Edital publicado precisa "
                "nomeá-la de um jeito só. Iguale a denominação nos Perfis.",
                "/profiles",
            )
        )
    return findings


def _recorte_que_o_documento_publicado_alarga(
    documento: dict, perfis: dict, caminho: str
) -> ValidationFinding | None:
    """Todos os Perfis, com a modalidade de um só: o Edital e a inscrição diriam coisas diferentes.

    Cada Perfil tem as suas Modalidades, e a inscrição aplica o recorte **pela identidade** — o
    documento restrito ao PcD do C1 nunca é pedido ao PcD do C2. O documento publicado, sem Perfil
    declarado, escreve o grupo **pelo nome**: *"Dos candidatos concorrentes na modalidade Pessoas
    com Deficiência"*. Com outro Perfil tendo modalidade de mesmo nome, o ato publicado exige o
    documento de todos eles e o portal o pede de um só. Foi o que a conferência do portal mostrou:
    um candidato PcD do C2 enviou a inscrição sem o laudo que o Edital dizia exigir dele
    (doc/achado-documento-condicional-no-portal.md). "Partir de um Edital anterior" produz esse
    recorte sozinho, ao acrescentar Perfis a uma origem que tinha um só.

    **Só quando o nome se repete.** Se nenhum outro Perfil tem modalidade com aquele nome, o grupo
    publicado alcança exatamente quem o portal alcança, e não há o que acusar. A pergunta mora em
    `documentos.py` porque a lista exigida da `044` a faz também (R-004).

    **A saída que a `044` acrescenta** vem em segundo lugar na mensagem, porque é a que o Edital da
    amostra quer dizer: "todo candidato PcD" — a modalidade daquele código em todos os Perfis.
    """
    dono, modalidade, outros = perfis_que_o_documento_publicado_alcanca(documento, perfis)
    if dono is None or not outros:
        return None
    rotulo = rotulo_da_modalidade(modalidade)
    codigo = str(modalidade.get("code") or "").strip()
    perfil_dono = dono.get("code") or dono.get("name") or ""
    return _impeditivo(
        "document_requirement_modality_scope_ambiguous",
        f"O Documento Exigido '{documento.get('name', '')}' vale para todos os Perfis, mas "
        f"está restrito à modalidade '{rotulo}' do Perfil '{perfil_dono}'. O Edital publicado o "
        f"exigiria de todo candidato em '{rotulo}', e a inscrição o pediria só no Perfil "
        f"'{perfil_dono}'. Declare o Perfil '{perfil_dono}' no documento, ou use a modalidade "
        f"'{rotulo}' ({codigo}) em todos os Perfis — ou, para exigi-lo em Perfis escolhidos, "
        "repita-o com a modalidade de cada um.",
        caminho,
    )


def _coerencia_do_quadro_de_vagas(
    snapshot: dict, *, ato: str = ATO_DE_PUBLICACAO
) -> list[ValidationFinding]:
    """O quadro de vagas depois da publicação: referência, soma e advertência (025).

    **A conferência vale sobre o conteúdo que uma Retificação produziria**, e é isso que a faz
    alcançar os dois pares de movimentos que a feature exige. Remover a Modalidade **e** a linha no
    mesmo ato passa; remover só a Modalidade é recusado (D-008). Reduzir a linha da PPI **e** o
    total do Perfil no mesmo ato passa; reduzir só a linha é recusado (FR-161). Verificar o
    resultado, e não a operação, é o que faz as duas coisas serem verdadeiras sem código de
    orquestração nenhum: `retificacoes.py` e `publish_edital.py` já chamam esta função.

    **A igualdade só roda em quadro completo; o limite superior roda sempre.** Somar menos que o
    total é legítimo num quadro parcial — o Edital declarou parte da repartição e não a toda
    (D-006). Somar **mais** não é legítimo em quadro algum: nenhum Edital reserva mais vagas do que
    oferece, e essa metade não precisa esperar pela completude (FR-177). É ela que alcança o Edital
    que declara uma Modalidade chamada "Ampla concorrência" e que, por seguir a FR-176, nunca fica
    completo — a lacuna que sobra está registrada em `research.md`, R-006.

    **A advertência do percentual nunca bloqueia e nunca escreve.** A FR-157 proíbe derivar,
    calcular ou recalcular quantidade a partir de percentual; a D-003 autoriza advertir e nada
    além. Ela compara e reporta — e aceita o arredondamento em qualquer direção, porque `Q 1` e
    `PCD 1` de um Edital real saem de arredondamento sobre censo.
    """
    findings = []
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        base = _caminho_da_entidade("profiles", perfil, posicao)
        findings.extend(_reserva_convocada_fora(perfil, base=base, ato=ato))
        findings.extend(_reserva_com_linhas_reservadas(perfil, base=base, ato=ato))
        findings.extend(_sequencia_de_convocacao(perfil, base=base, ato=ato))
        linhas = perfil.get("vacancyTable")
        if not isinstance(linhas, list) or not linhas:
            # **Quadro ausente tem duas leituras, e é o ato que decide qual vale** (027, FR-323).
            # No acervo, ausência é o que **todo** Edital publicado antes do degrau 12 afirma, e
            # continua legítima: ausência não é zero (025, D-005, FR-160). Publicando Edital novo,
            # não: a linha geral é materializada na gravação, e chegar aqui sem ela significa que
            # alguém a contornou — publicar assim criaria hoje o Edital inerte que a feature existe
            # para deixar de produzir.
            findings.extend(_linha_geral_exigida(perfil, base=base, ato=ato))
            findings.extend(_acervo_sem_quadro(perfil, base=base, ato=ato))
            continue
        modalidades = {
            str(modalidade.get("id")): modalidade
            for modalidade in perfil.get("competitionModalities") or []
            if isinstance(modalidade, dict) and modalidade.get("id")
        }
        total = perfil.get("immediateVacancies")
        rotulo = perfil.get("code") or perfil.get("name") or ""

        soma = 0
        com_linha = set()
        tem_linha_geral = False
        for indice, linha in enumerate(linhas):
            if not isinstance(linha, dict):
                findings.append(
                    _impeditivo(
                        TIPO_INVALIDO,
                        f"O item deveria ser objeto em {base}/vacancyTable/{indice}.",
                        f"{base}/vacancyTable/{indice}",
                    )
                )
                continue
            caminho = f"{base}/vacancyTable/{_dentro(linha, indice)}"
            # A forma de dentro da linha, campo a campo. `COLECOES_PUBLICADAS` só percorre coleções
            # de **raiz**, e o quadro é aninhado no Perfil — é o mesmo caminho que a coerência dos
            # marcos e a faixa do percentual já tomam.
            findings.extend(
                achado
                for campo in LINHA_DO_QUADRO_PUBLICADA
                if (achado := _violacao(campo, linha, f"{caminho}/{campo.nome}")) is not None
            )
            quantidade = linha.get("immediateVacancies")
            if isinstance(quantidade, int) and not isinstance(quantidade, bool):
                soma += quantidade
            modalidade_id = linha.get("modalityId")
            if modalidade_id is None:
                # A unicidade vale **também** depois da publicação: a elaboração a garante por
                # constraint parcial, e a constraint não alcança o conteúdo publicado. Duas
                # Retificações sucessivas, cada uma partindo de uma versão em que só uma linha
                # geral existia, produziriam duas — e o quadro afirmaria a ampla concorrência duas
                # vezes, com números diferentes (FR-154, invariante 2 da §5).
                if tem_linha_geral:
                    findings.append(
                        _impeditivo(
                            "vacancy_general_row_duplicated",
                            f"O quadro do Perfil '{rotulo}' declara mais de uma linha de ampla "
                            "concorrência, e ela tem uma linha só.",
                            caminho,
                        )
                    )
                tem_linha_geral = True
                continue
            modalidade_id = str(modalidade_id)
            if modalidade_id in com_linha:
                # Pela mesma razão da linha geral, um nível abaixo (FR-155).
                findings.append(
                    _impeditivo(
                        "vacancy_modality_row_duplicated",
                        f"O quadro do Perfil '{rotulo}' declara mais de uma linha para a mesma "
                        "modalidade, e cada uma tem no máximo uma.",
                        caminho,
                    )
                )
            if modalidade_id not in modalidades:
                findings.append(
                    _impeditivo(
                        "vacancy_row_modality_missing",
                        f"A linha de {quantidade} vaga(s) do quadro do Perfil '{rotulo}' aponta "
                        "uma modalidade que não existe neste Perfil.",
                        caminho,
                    )
                )
                continue
            com_linha.add(modalidade_id)
            findings.extend(
                _divergencia_do_percentual(modalidades[modalidade_id], quantidade, total, caminho)
            )

        if not tem_linha_geral:
            findings.extend(_linha_geral_exigida(perfil, base=base, ato=ato))

        if not isinstance(total, int) or isinstance(total, bool):
            continue
        caminho_do_quadro = f"{base}/vacancyTable"
        # **A completude desconta a Modalidade declarada como ampla** (027, FR-317, T-002). Ela,
        # por norma, não tem linha — a quantidade dela mora na geral (025, D-004) —, e contá-la
        # aqui fazia a diferença nunca ser vazia: no formato mais comum do acervo, uma Modalidade
        # "Ampla concorrência" mais as reservadas, a igualdade **nunca rodava**. Era a lacuna que a
        # `025` registrou em R-006 e não tinha como fechar, porque não havia quem dissesse qual das
        # Modalidades era a ampla. Agora há, e a conferência alcança o Edital normal.
        ampla = perfil.get("generalCompetitionModalityId")
        reservadas = set(modalidades) - ({str(ampla)} if ampla else set())
        if soma > total:
            findings.append(
                _impeditivo(
                    "vacancy_sum_exceeds_total",
                    f"O quadro de vagas do Perfil '{rotulo}' soma {soma} e o Perfil declara "
                    f"{total} vagas imediatas — excesso de {soma - total}.",
                    caminho_do_quadro,
                )
            )
        elif tem_linha_geral and not (reservadas - com_linha) and soma != total:
            # **Sem lista reservada os dois números são o mesmo número** (027, FR-335), e a
            # mensagem diz isso em vez de deixar quem lê deduzir. Num Perfil que reparte, a
            # diferença pode ser de qualquer uma das linhas e a frase genérica é a certa; aqui há
            # uma linha só, e o conserto é mover as duas pontas no mesmo ato.
            findings.append(
                _impeditivo(
                    "vacancy_sum_mismatch",
                    (
                        f"O Perfil '{rotulo}' declara {total} vaga(s) imediata(s) e a linha da "
                        f"ampla concorrência diz {soma}. Este Perfil não declara lista reservada: "
                        "os dois são o mesmo número, e mudam no mesmo ato."
                        if not reservadas
                        else f"O quadro de vagas do Perfil '{rotulo}' soma {soma} e o Perfil "
                        f"declara {total} vagas imediatas — diferença de {total - soma}."
                    ),
                    caminho_do_quadro,
                )
            )

        findings.extend(
            _listas_reservadas_sem_linha(
                perfil, reservadas - com_linha, modalidades, base=base, rotulo=rotulo, soma=soma
            )
        )
    return findings


def _listas_reservadas_sem_linha(
    perfil, sem_linha, modalidades, *, base, rotulo, soma
) -> list[ValidationFinding]:
    """O que ficará sem quantidade a apurar, dito antes de a publicação torná-lo imutável (027).

    **Advertência, e não recusa.** Quadro parcial é legítimo: um Edital pode declarar a quantidade
    de uma lista e não a de outra, e a `025` decidiu isso com razão que continua de pé — ausência
    diz "o Edital não declarou", e recusar transformaria isso em "o Edital não pode existir".

    O que a `027` acrescenta é que o sistema **diga**. Era o quinto dos seis pontos em que a cadeia
    podia ter avisado e não avisava: o Perfil declarava a lista, não declarava a quantidade dela, a
    etapa 9 dizia "nada pendente", e a Ocupação respondia meses depois — quando a correção já não é
    digitar de novo, e sim Retificar.

    **Em números, e não só sinalizada** (UX-044): quem lê precisa saber o que o Perfil publica, o
    que o quadro reparte e qual recorte fica de fora, sem abrir outra tela para descobrir.
    """
    if not sem_linha:
        return []
    total = perfil.get("immediateVacancies")
    if isinstance(total, bool) or not isinstance(total, int):
        return []
    nomes = sorted(
        (modalidades[chave].get("name") or modalidades[chave].get("code") or "")
        for chave in sem_linha
        if chave in modalidades
    )
    if not nomes:
        return []
    return [
        ValidationFinding(
            Severity.WARNING,
            "vacancy_reserved_list_without_row",
            f"O Perfil '{rotulo}' publica {total} vaga(s) imediata(s) e reparte {soma} no quadro. "
            f"Sem linha no quadro: {', '.join(nomes)} — a ocupação e a convocação não terão "
            "quantidade a apurar nesse(s) recorte(s).",
            f"{base}/vacancyTable",
        )
    ]


def _acervo_sem_quadro(perfil, *, base, ato) -> list[ValidationFinding]:
    """O Edital do acervo publica vaga e não publica linha: o ato que resolve tem nome (027).

    **Só no ato de Retificação, e é deliberado.** Publicando Edital novo, a ausência de linha geral
    é impedimento — a FR-323 a recusa, e a derivação faz com que ela não aconteça. No acervo ela é
    a condição normal: todo Edital publicado antes desta feature declara vaga imediata e não
    declara quadro, porque a capacidade não existia.

    **E é advertência, nunca recusa.** Prender a Retificação de um Edital antigo até que alguém lhe
    dê quadro bloquearia até a correção de uma data, e coagir não é o mecanismo (FR-323). O que o
    sistema faz é dizer — aqui, que é onde quem pode agir já está: a tela de Retificação é
    exatamente o lugar onde a linha se acrescenta (FR-332).
    """
    if ato != ATO_DE_RETIFICACAO:
        return []
    # **Zero é uma declaração, e ausência não é zero** (025, D-005). Um Perfil legado que publica
    # `0` vaga imediata e nenhuma linha continua sem dizer quanto a ampla concorrência tem: a
    # Ocupação responde "não publicou quadro", e não "zero". Excluir o `0` daqui faria a FR-331
    # alcançar quase todo o acervo em vez de todo ele — e o `TEC-LAB` da demonstração é exatamente
    # essa forma. Negativo continua de fora porque a conferência de forma já o recusa, e empilhar
    # duas acusações sobre a mesma causa esconde a que resolve.
    total = perfil.get("immediateVacancies")
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        ValidationFinding(
            Severity.WARNING,
            "vacancy_table_absent_in_archive",
            f"O Perfil '{rotulo}' publica {total} vaga(s) imediata(s) e não publica quadro de "
            "vagas: a ocupação e a convocação não têm quantidade a apurar. Acrescentar a linha da "
            "ampla concorrência a este Perfil, nesta Retificação, é o ato que declara a "
            "quantidade.",
            f"{base}/vacancyTable",
        )
    ]


def _reserva_convocada_fora(perfil, *, base, ato) -> list[ValidationFinding]:
    """Perfil só de cadastro de reserva: a convocação depende de vagas acrescidas depois (097).

    **O código continua o mesmo, e a frase mudou** (`T-008`). Até a `097` este aviso dizia que a
    convocação era feita fora do sistema: convocar exige vaga faltante apurada, e com zero vagas
    imediatas a apuração nunca tinha déficit. A `DP-05` voltou à opção A em 21/10/2026, com o Edital
    de remanescentes do TMD: a vaga que o Edital regular libera é registrada na ocupação, e a
    convocação que já existe chama o próximo da ordem. Frase verdadeira que vira falsa é defeito
    maior do que frase ausente — quem a lesse convocaria por planilha um recorte que o sistema
    convoca (`FR-2474`). O código não mudou porque Revisões registradas e a `096` o citam.

    **O alcance entra quando a faixa não cresce sozinha** (`T-011`). Sem continuação admitida, a
    convocação alcança só quem o corte publicado selecionou; com alvo do quadro, o alvo é o zero
    deste Perfil, e o acréscimo não o recalcula. Dizer o número antes de publicar é o que evita
    descobri-lo na primeira vaga.

    **Advertência, e só na publicação.** O Edital é legítimo — os 140/2025 e 173/2025 são assim —,
    e recusá-lo afirmaria o contrário. Na Retificação o aviso repetiria, a cada correção de data,
    o que já foi dito antes de publicar.

    **Zero sem reserva não entra aqui.** Oferta sem vaga e sem cadastro é outra pergunta, e este
    aviso a responderia errado.
    """
    if not _so_de_reserva(perfil, ato):
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        ValidationFinding(
            Severity.WARNING,
            "reserve_only_convocation_external",
            f"O Perfil '{rotulo}' oferta só cadastro de reserva, com 0 vaga imediata. A "
            "classificação e o resultado são conduzidos no sistema, e a convocação depende de "
            "vagas acrescidas depois da publicação, registradas na ocupação."
            + _alcance_da_faixa(perfil),
            f"{base}/immediateVacancies",
        )
    ]


def _reserva_com_linhas_reservadas(perfil, *, base, ato) -> list[ValidationFinding]:
    """Perfil só de reserva com linha de Modalidade: o acréscimo pede a sequência (`FR-8625`).

    A vaga acrescida vale só na ampla de Perfil cujo quadro tem só a linha geral (`D-003`): com
    linha de Modalidade, a concorrência concomitante faria a vaga da ampla mudar quem ocupa a
    reservada, e a repartição entre modalidades — a sequência de convocação dos Editais de
    bolsista — é spec própria. Advertir antes de publicar evita procurar, na ocupação, um formulário
    que não vem.
    """
    if not _so_de_reserva(perfil, ato):
        return []
    if perfil.get("convocationSequence") is not None:
        # O Perfil publica a sequência (184, FR-8628): não há o que advertir.
        return []
    linhas = perfil.get("vacancyTable") or []
    if not any(isinstance(item, dict) and item.get("modalityId") for item in linhas):
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        ValidationFinding(
            Severity.WARNING,
            "reserve_only_with_reserved_lines",
            # **A frase mudou com a `184`** (FR-8625): o Perfil tem caminho no sistema, pela
            # sequência de convocação transcrita na ocupação. A sequência publicada no próprio
            # Edital é o incremento B da `184`, e a frase a nomeará quando ela existir.
            f"O Perfil '{rotulo}' oferta só cadastro de reserva e reparte vagas entre "
            "modalidades. As vagas que surgirem depois da publicação só serão destinadas às "
            "listas pela sequência de convocação: declare-a neste Perfil, para que o Edital a "
            "publique, ou ela terá de ser transcrita na ocupação, com o item de onde vem.",
            f"{base}/vacancyTable",
        )
    ]


def _coerencia_dos_cadastros(snapshot, *, ato) -> list[ValidationFinding]:
    """A coerência do cadastro de cada Perfil, chamada por `validate_for_publication` (162)."""
    findings = []
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if isinstance(perfil, dict):
            base = _caminho_da_entidade("profiles", perfil, posicao)
            findings.extend(_coerencia_do_cadastro(perfil, base=base, ato=ato))
    return findings


def _coerencia_do_cadastro(perfil, *, base, ato) -> list[ValidationFinding]:
    """A espécie do cadastro contra o corte do marco que convoca (162, FR-6933 a FR-6939).

    **Impeditivas**, porque o par incoerente é contradição no ato legal: "até 6" ao lado de "poderão
    ser chamados outros" é a frase que motivou a feature. **O recorte pelo ato** mora em
    `cadastro_de_reserva.incoerencias` (T-004), e o caminho é o da espécie: é na Etapa Perfis que
    quem elabora troca o limitado pelo ilimitado, se o corte for o certo.
    """
    if ato not in (ATO_DE_PUBLICACAO, ATO_DE_RETIFICACAO):
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        ValidationFinding(Severity.BLOCKING_ERROR, codigo, frase, f"{base}/reserveType")
        for codigo, frase in cadastro_de_reserva.incoerencias(
            cadastro_de_reserva.do_perfil(perfil),
            rotulo=rotulo,
            na_publicacao=ato == ATO_DE_PUBLICACAO,
        )
    ]


FINS_DA_SEQUENCIA = ("RESTART", "END")


def _sequencia_de_convocacao(perfil, *, base, ato) -> list[ValidationFinding]:
    """A sequência de convocação publicada (184, FR-8629): impeditivos e uma advertência.

    **Impeditivo**, porque a sequência errada destina vaga ao recorte errado e só sai por
    Retificação: posição que não nomeia linha do quadro deste Perfil, sequência vazia, regra de fim
    ausente, e sequência em Perfil sem reserva ou sem linha de Modalidade. **Advertência**, no ato
    de publicação, para o Perfil de reserva que reparte vagas e não a publica — que é legítimo: a
    comissão poderá transcrevê-la na ocupação.

    **Na Retificação também impede** (225): enquanto a tela não tinha o campo, impedir travaria o
    quadro para sempre, e era advertência. Agora quem tira do quadro a linha que a sequência nomeia
    corrige a sequência no mesmo ato.

    O sistema não infere nem completa nada (FR-8604): a conferência só compara o que foi declarado
    com o quadro do próprio Perfil.
    """
    sequencia = perfil.get("convocationSequence")
    caminho = f"{base}/convocationSequence"
    rotulo = perfil.get("code") or perfil.get("name") or ""
    linhas = [item for item in perfil.get("vacancyTable") or [] if isinstance(item, dict)]
    com_linha = {str(item["modalityId"]) for item in linhas if item.get("modalityId")}
    tem_geral = any(not item.get("modalityId") for item in linhas)
    reserva = perfil.get("reserveType") in ("LIMITED", "UNLIMITED")
    if sequencia is None:
        if ato == ATO_DE_PUBLICACAO and reserva and com_linha and not _so_de_reserva(perfil, ato):
            return [
                ValidationFinding(
                    Severity.WARNING,
                    "convocation_sequence_absent",
                    f"O Perfil '{rotulo}' oferta cadastro de reserva e reparte vagas entre "
                    "modalidades, e não declara a sequência de convocação: as vagas que surgirem "
                    "depois da publicação só serão destinadas às listas pela sequência que a "
                    "comissão transcrever na ocupação.",
                    caminho,
                )
            ]
        return []
    if not isinstance(sequencia, dict):
        return [_impeditivo("convocation_sequence_invalid", "Sequência malformada.", caminho)]

    achados = []
    if not reserva or not com_linha:
        achados.append(
            _impeditivo(
                "convocation_sequence_without_modalities",
                f"O Perfil '{rotulo}' declara sequência de convocação sem cadastro de reserva ou "
                "sem linha de Modalidade no quadro: a sequência reparte vagas futuras entre "
                "modalidades, e aqui não há o que repartir.",
                caminho,
            )
        )
    posicoes = sequencia.get("positions")
    if not isinstance(posicoes, list) or not posicoes:
        achados.append(
            _impeditivo(
                "convocation_sequence_empty",
                f"A sequência de convocação do Perfil '{rotulo}' não tem posição nenhuma.",
                f"{caminho}/positions",
            )
        )
    else:
        codigos = {
            str(m.get("id")): m.get("code")
            for m in perfil.get("competitionModalities") or []
            if isinstance(m, dict) and m.get("code")
        }
        for numero, posicao in enumerate(posicoes, start=1):
            valida = (posicao is None and tem_geral) or (
                isinstance(posicao, str) and posicao in com_linha
            )
            if not valida:
                nomeada = (
                    codigos.get(posicao, posicao) if posicao is not None else "ampla concorrência"
                )
                achados.append(
                    _impeditivo(
                        "convocation_sequence_position_outside_table",
                        f"A {numero}ª posição da sequência de convocação do Perfil '{rotulo}' "
                        f"(«{nomeada}») não nomeia linha do quadro de vagas deste Perfil.",
                        f"{caminho}/positions",
                    )
                )
    if sequencia.get("endRule") not in FINS_DA_SEQUENCIA:
        achados.append(
            _impeditivo(
                "convocation_sequence_end_rule_required",
                f"A sequência de convocação do Perfil '{rotulo}' não diz o que acontece depois da "
                "última posição: recomeça da primeira, ou encerra.",
                f"{caminho}/endRule",
            )
        )
    return achados


def _so_de_reserva(perfil, ato):
    total = perfil.get("immediateVacancies")
    if ato != ATO_DE_PUBLICACAO or isinstance(total, bool) or total != 0:
        return False
    return perfil.get("reserveType") in ("LIMITED", "UNLIMITED")


def _alcance_da_faixa(perfil):
    """A frase do alcance, ou nada quando a faixa pode crescer por continuação (`T-011`).

    **A conta é a do número do cadastro** (162, T-006): no Perfil só de reserva as vagas são zero, e
    o que a faixa alcança é o número que o documento imprime. Ler a regra aqui, de novo, faria a
    advertência e o cadastro divergirem no primeiro corte que um dos dois lesse diferente — e o
    marco intermediário, que esta função somava, não convoca ninguém (`133`).
    """
    cadastro = cadastro_de_reserva.do_perfil(perfil)
    if not cadastro.por_lista or cadastro.alcance_cresce:
        return ""
    alcance = max(lista.numero for lista in cadastro.por_lista)
    return (
        f" Sem continuação admitida no corte, a convocação poderá alcançar até {alcance} "
        "classificados."
    )


def _linha_geral_exigida(perfil, *, base, ato) -> list[ValidationFinding]:
    """Um Perfil publicado hoje declara quantas vagas a ampla concorrência tem (027, FR-323).

    **A exigência é do ato de publicação, e só dele.** No ato de Retificação ela não é produzida —
    não por brandura, mas porque o acervo inteiro foi publicado antes de a capacidade existir, e
    uma recusa aqui prenderia até a Retificação que corrige uma data. O caminho do acervo é a
    FR-331 e a FR-332: dizer quem precisa do ato, e qual ato é.

    **Total malformado ou negativo não chega a esta recusa**: quem tem a mensagem certa para ele é
    a conferência de forma do Perfil, e empilhar duas acusações sobre a mesma causa esconde a que
    resolve. Quem corrige o total resolve as duas de uma vez; quem lê duas não sabe por onde
    começar.
    """
    total = perfil.get("immediateVacancies")
    if ato != ATO_DE_PUBLICACAO or isinstance(total, bool) or not isinstance(total, int):
        return []
    if total < 0:
        return []
    rotulo = perfil.get("code") or perfil.get("name") or ""
    return [
        _impeditivo(
            "vacancy_general_row_missing",
            f"O Perfil '{rotulo}' publica {total} vaga(s) imediata(s) e não declara a linha da "
            "ampla concorrência no quadro de vagas — sem ela, a ocupação e a convocação não teriam "
            "quantidade a apurar.",
            f"{base}/vacancyTable",
        )
    ]


def _dentro(entidade, posicao):
    """O segmento que nomeia a entidade dentro da coleção: identidade, ou posição se não houver."""
    identificador = entidade.get("id")
    if isinstance(identificador, str) and identificador:
        return f"id={identificador}"
    return str(posicao)


def _divergencia_do_percentual(modalidade, quantidade, total, caminho) -> list[ValidationFinding]:
    """Dizer que `4` não é 20% de `80` é serviço legítimo; recalcular `4` não é (D-003, FR-163).

    O arredondamento é aceito nas duas direções porque a norma que fundamenta a cota manda
    arredondar, e Editais reais arredondam para cima e para baixo. O que se adverte é a quantidade
    que não cabe em arredondamento nenhum do percentual publicado.
    """
    regra = modalidade.get("normativeRule")
    if not isinstance(regra, dict):
        return []
    bruto = regra.get("percentage")
    if bruto is None or not isinstance(quantidade, int) or isinstance(quantidade, bool):
        return []
    if not isinstance(total, int) or isinstance(total, bool) or total <= 0:
        return []
    try:
        percentual = Decimal(str(bruto))
    except InvalidOperation:
        return []
    esperado = Decimal(total) * percentual / Decimal(100)
    piso, teto = math.floor(esperado), math.ceil(esperado)
    if piso <= quantidade <= teto:
        return []
    return [
        ValidationFinding(
            Severity.WARNING,
            "vacancy_row_percentage_divergence",
            f"A linha da modalidade '{modalidade.get('code', '')}' declara {quantidade} vaga(s), e "
            f"o percentual publicado na Regra Normativa ({_percentual_legivel(percentual)}%) sobre "
            f"{total} vagas daria {piso if piso == teto else f'{piso} ou {teto}'}. "
            "A quantidade declarada é a que vale.",
            caminho,
        )
    ]


def _percentual_legivel(percentual: Decimal) -> str:
    """O percentual sem zeros à direita, para que a advertência se leia como uma frase."""
    normalizado = percentual.normalize()
    return f"{normalizado:f}"


CARACTERE_SEM_GRAFIA = "caractere_sem_grafia"


def _nome(entidade, *chaves):
    """Como a mensagem identifica a entidade: o primeiro texto que ela tiver, entre as chaves."""
    for chave in chaves:
        valor = entidade.get(chave)
        if isinstance(valor, str) and valor.strip():
            return valor.strip()
    return ""


def _textos_do_metodo(metodo, caminho, lugar):
    """Os campos do método de sorteio que o documento imprime — o `text`, quando é par."""
    if not isinstance(metodo, dict):
        return
    for campo, _ in CAMPOS_DO_METODO:
        rotulo = nomes_do_sorteio.nome(campo)
        valor = metodo.get(campo)
        if isinstance(valor, dict):
            yield f"{caminho}/{campo}/text", f"no campo «{rotulo}» {lugar}", valor.get("text")
        else:
            yield f"{caminho}/{campo}", f"no campo «{rotulo}» {lugar}", valor


def _textos_impressos(snapshot: dict):
    """`(caminho, lugar, texto)` de cada texto livre que o documento oficial imprime.

    **Só os impressos** — decisão do responsável pelo produto, 08/10/2026: a descrição da
    Modalidade, por exemplo, aparece só na web, que é UTF-8, e recusar o `≥` dela seria recusar o
    que não perde nada. A lista é a do renderizador, e não se confia na memória dela: um teste
    injeta um caractere sem grafia em **cada** texto de um snapshot completo e exige que, onde a
    validação não recusa, o documento publicado saia — e ele falha alto se o caractere chega ao
    papel.

    `lugar` já vem com a preposição, porque é o que abre a frase da mensagem.
    """
    for campo, lugar in (
        ("title", "no título do Edital"),
        # Um endereço pode trazer letra acentuada, e o documento o imprime (238).
        ("contactEmail", "no e-mail de contato"),
        ("contactHours", "no horário de atendimento do contato"),
        # O documento o imprime na frase da convocação (217).
        ("callVenueAddress", "no endereço em que a convocação é publicada"),
        ("number", "no número do Edital"),
        ("description", "na descrição do Edital"),
        ("processoTitle", "no título do Processo Seletivo"),
        ("processoCode", "no código do Processo Seletivo"),
    ):
        yield campo, lugar, snapshot.get(campo)
    requerimento = snapshot.get("matriculationRequest")
    if isinstance(requerimento, dict):
        yield (
            "matriculationRequest/declarationText",
            "na declaração do Requerimento de Matrícula",
            requerimento.get("declarationText"),
        )
    yield from _textos_do_metodo(
        snapshot.get("drawMethod"), "/drawMethod", "do método de sorteio comum a este Edital"
    )
    for posicao, secao in enumerate(snapshot.get("sections") or []):
        if not isinstance(secao, dict):
            continue
        caminho = _caminho_da_entidade("sections", secao, posicao)
        titulo = _nome(secao, "title", "key")
        yield f"{caminho}/title", f"no título da seção «{titulo}»", secao.get("title")
        yield f"{caminho}/content", f"no texto da seção «{titulo}»", secao.get("content")
    for posicao, perfil in enumerate(snapshot.get("profiles") or []):
        if not isinstance(perfil, dict):
            continue
        caminho = _caminho_da_entidade("profiles", perfil, posicao)
        do_perfil = f"do Perfil «{_nome(perfil, 'name', 'code')}»"
        for campo, lugar in (
            ("name", "no nome"),
            ("code", "no código"),
            ("description", "na descrição"),
            ("duties", "nas atribuições"),
            ("workload", "na carga horária"),
            ("compensation", "na remuneração"),
            ("locality", "na localidade"),
        ):
            yield f"{caminho}/{campo}", f"{lugar} {do_perfil}", perfil.get(campo)
        requisitos = perfil.get("requirements")
        for indice, requisito in enumerate(requisitos if isinstance(requisitos, list) else []):
            yield (
                f"{caminho}/requirements/{indice}",
                f"no {indice + 1}º requisito {do_perfil}",
                requisito,
            )
        for ordem, modalidade in enumerate(perfil.get("competitionModalities") or []):
            if not isinstance(modalidade, dict):
                continue
            caminho_da_modalidade = (
                f"{caminho}/{_caminho_da_entidade('competitionModalities', modalidade, ordem)[1:]}"
            )
            da_modalidade = f"da Modalidade «{_nome(modalidade, 'name', 'code')}» {do_perfil}"
            yield (
                f"{caminho_da_modalidade}/name",
                f"no nome {da_modalidade}",
                modalidade.get("name"),
            )
            yield (
                f"{caminho_da_modalidade}/code",
                f"no código {da_modalidade}",
                modalidade.get("code"),
            )
            regra = modalidade.get("normativeRule")
            if isinstance(regra, dict):
                yield (
                    f"{caminho_da_modalidade}/normativeRule/foundation",
                    f"no fundamento {da_modalidade}",
                    regra.get("foundation"),
                )
        for ordem, fato in enumerate(perfil.get("declaredFacts") or []):
            if isinstance(fato, dict):
                yield (
                    f"{caminho}/{_caminho_da_entidade('declaredFacts', fato, ordem)[1:]}/label",
                    f"no rótulo do fato declarado «{_nome(fato, 'label', 'code')}» {do_perfil}",
                    fato.get("label"),
                )
        marcos = perfil.get("classificationMilestones")
        for ordem, marco in enumerate(marcos if isinstance(marcos, list) else []):
            if not isinstance(marco, dict):
                continue
            caminho_do_marco = (
                f"{caminho}/{_caminho_da_entidade('classificationMilestones', marco, ordem)[1:]}"
            )
            do_marco = f"do marco «{_nome(marco, 'name', 'code')}» {do_perfil}"
            yield f"{caminho_do_marco}/name", f"no nome {do_marco}", marco.get("name")
            yield f"{caminho_do_marco}/code", f"no código {do_marco}", marco.get("code")
            yield from _textos_do_metodo(
                marco.get("drawMethod"), f"{caminho_do_marco}/drawMethod", f"do método {do_marco}"
            )
    for colecao, campos, entidade, chaves in (
        # A cláusula dos grupos (204) imprime o nome e a definição de cada um.
        (
            grupos.CHAVE_DA_RAIZ,
            (("name", "no nome"), ("definition", "na definição")),
            "do grupo de prioridade",
            ("name",),
        ),
        (
            "schedule",
            (("description", "na descrição"), ("location", "no local")),
            "do Evento",
            ("description",),
        ),
        (
            "stages",
            (
                ("name", "no nome"),
                ("rotuloFavoravel", "no rótulo do resultado favorável"),
                ("rotuloDesfavoravel", "no rótulo do resultado desfavorável"),
            ),
            "da Etapa",
            ("name",),
        ),
        ("attachments", (("label", "no rótulo"),), "do Anexo", ("label",)),
        (
            "documentRequirements",
            # A condição de exigência (131) sai no PDF depois do nome, e passa pela mesma regra.
            (
                ("name", "no nome"),
                ("instructions", "nas instruções"),
                ("requiredWhen", "na condição de exigência"),
            ),
            "do documento exigido",
            ("name", "key"),
        ),
    ):
        for posicao, item in enumerate(snapshot.get(colecao) or []):
            if not isinstance(item, dict):
                continue
            caminho = _caminho_da_entidade(colecao, item, posicao)
            for campo, lugar in campos:
                yield (
                    f"{caminho}/{campo}",
                    f"{lugar} {entidade} «{_nome(item, *chaves)}»",
                    item.get(campo),
                )
    # O barema (146): a tabela da Etapa imprime o título, a descrição e a unidade de cada critério.
    for posicao, etapa in enumerate(snapshot.get("stages") or []):
        if not isinstance(etapa, dict):
            continue
        caminho_da_etapa = _caminho_da_entidade("stages", etapa, posicao)
        for indice, criterio in enumerate(criterios_de(etapa)):
            if not isinstance(criterio, dict):
                continue
            caminho = f"{caminho_da_etapa}{_caminho_da_entidade('criteria', criterio, indice)}"
            do_criterio = (
                f"do critério «{_nome(criterio, 'name')}» da Etapa «{_nome(etapa, 'name')}»"
            )
            for campo, lugar in (
                ("name", "no nome"),
                ("description", "nas exigências"),
                ("unitLabel", "na unidade"),
            ):
                yield f"{caminho}/{campo}", f"{lugar} {do_criterio}", criterio.get(campo)


def _caractere_sem_grafia(snapshot: dict) -> list[ValidationFinding]:
    """Texto impresso com caractere que o documento oficial não desenha.

    O achado e a decisão de 08/10 estão em
    `doc/achado-documento-troca-caractere-por-interrogacao.md`.

    O renderizador trocava o caractere por `?` em silêncio, e o Edital 90/2026 saiu na prévia com
    uma interrogação no lugar de cada marcador das atribuições. O que `grafia.normalizar` resolve
    sem mudar o significado — marcador cheio, invisível, espaço tipográfico, texto decomposto — não
    chega aqui; o que sobra, sim.

    **Impeditivo, e nos dois atos.** A Constituição (Princípio II) pede que a divergência entre a
    versão homologada e o documento impeça a publicação, e a Retificação recompõe o documento
    inteiro: um Edital publicado antes desta regra, com o `?` no papel, só se retifica corrigindo o
    texto que o produziu — e a mensagem diz qual é.
    """
    findings = []
    for caminho, lugar, texto in _textos_impressos(snapshot):
        if not isinstance(texto, str):
            continue
        faltantes = grafia.sem_grafia(texto)
        if not faltantes:
            continue
        descritos = [grafia.descrever(caractere) for caractere in faltantes]
        nomes = " e ".join(filter(None, (", ".join(descritos[:-1]), descritos[-1])))
        um_so = len(faltantes) == 1
        findings.append(
            _impeditivo(
                CARACTERE_SEM_GRAFIA,
                f"{lugar[0].upper()}{lugar[1:]}, há {nomes} — "
                f"{'caractere' if um_so else 'caracteres'} que o documento oficial não imprime. "
                f"Reescreva o trecho sem {'ele' if um_so else 'eles'}.",
                caminho,
            )
        )
    return findings


# --- A numeração digitada e as remissões (065) --------------------------------------------------
#
# O texto das seções é transcrito do Word com a numeração do original, e o número da seção é
# calculado (054, FR-985): quando os dois divergem, o ato oficial imprime "3.1" dentro da seção 4 e
# remissões que apontam para outro lugar — o ED-01 da auditoria de 08/10/2026. O reconhecimento
# mora em `numeracao_digitada`; aqui se cruza com o documento e se escreve a mensagem.

CONFLITO_DE_NUMERACAO = "typed_numbering_conflict"
# **Código próprio na Retificação, e não o mesmo com outra severidade** (065, D-006).
# `advertencias_do_ato` descarta da confirmação da Retificação todo código que seria impeditivo numa
# publicação; com o mesmo código, o aviso da D-002 — a única proteção que a Retificação tem contra o
# conflito que ela mesma introduz — sumiria da tela em silêncio. O acervo sem quadro resolveu o
# mesmo problema do mesmo jeito.
CONFLITO_DE_NUMERACAO_NA_RETIFICACAO = "typed_numbering_conflict_in_retification"
TITULO_TRANSCRITO = "typed_numbering_suspected_title"
REMISSAO_AMBIGUA = "cross_reference_ambiguous"
REMISSAO_SEM_DESTINO = "cross_reference_without_target"
REMISSAO_SUSPEITA = "cross_reference_suspected"
# A remissão a uma seção pelo título que ela não tem no documento (069, FR-1400, R-013). Código à
# parte, e não mais um da `065`: a remissão numérica tem as regras dela, e este aviso só existe no
# ato de publicação.
REMISSAO_PELO_TITULO = "cross_reference_by_section_title"
CODIGOS_DA_NUMERACAO_DIGITADA = frozenset(
    {
        CONFLITO_DE_NUMERACAO,
        CONFLITO_DE_NUMERACAO_NA_RETIFICACAO,
        TITULO_TRANSCRITO,
        REMISSAO_AMBIGUA,
        REMISSAO_SEM_DESTINO,
        REMISSAO_SUSPEITA,
    }
)

# O começo do parágrafo que a mensagem cita: o bastante para achá-lo por busca no campo (SC-468).
_TAMANHO_DO_TRECHO = 80


def _trecho(paragrafo: str) -> str:
    """O começo do parágrafo, cortado em fim de palavra e com reticências quando cortado."""
    if len(paragrafo) <= _TAMANHO_DO_TRECHO:
        return paragrafo
    corte = paragrafo[:_TAMANHO_DO_TRECHO]
    espaco = corte.rfind(" ")
    if espaco > 0:
        corte = corte[:espaco]
    return corte.rstrip(" ,;:") + "…"


def _secoes_impressas(snapshot: dict):
    """`(posição, seção, número, parágrafos)` das textuais que saem no documento, na ordem dele.

    **O número é o do documento impresso** (`pdf.numeracao_impressa`), lido do compositor por
    importação adiada: é a regra única da `054` (FR-985), e reescrevê-la aqui seria a segunda (065,
    D-004). `0` é o preâmbulo, que sai sem número. Os parágrafos são os da composição — texto
    normalizado por `grafia`, dividido por `_paragrafos` —, e o ordinal da mensagem é o desta
    divisão (D-009).

    **Conteúdo malformado não quebra a conferência**, como em `_perfis_bem_formados`: o trabalho
    dela é acusar, e quem acusa a forma é `_violacoes_da_colecao`.
    """
    from processo_seletivo.publicacoes.infrastructure import pdf

    try:
        numeros = pdf.numeracao_impressa(snapshot)
    except (AttributeError, TypeError):
        return []
    impressas = []
    for posicao, secao in _secoes_textuais(snapshot):
        numero = numeros.get(secao.get("key"))
        if numero is None:
            continue
        paragrafos = pdf._paragrafos(grafia.normalizar(str(secao.get("content") or "")))
        impressas.append((posicao, secao, numero, paragrafos))
    # Na ordem do documento: na apresentação por perguntas (069, R-003) ela é a do número
    # apresentado, e não a `order` do catálogo — "Atendimento à pessoa com deficiência" sai dentro
    # de "Como se inscrever?", antes de "Quais documentos enviar?".
    return sorted(impressas, key=lambda item: _grupos_apresentados(item[2]))


def _grupos_apresentados(numero) -> tuple:
    """O número com que a seção sai — `4`, `"4"` ou `"4.1"` — como tupla de grupos (069, R-003)."""
    return tuple(int(grupo) for grupo in str(numero).split("."))


def _numeros_apresentados(snapshot) -> frozenset:
    """Os números que o documento imprime como seção ou subseção, como tuplas de grupos (069).

    É o que a conferência de conflito lê para saber **de quem** é um número digitado: o número
    apresentado mais longo que o prefixa. Lidos de `pdf.itens_do_documento`, a regra que compõe.
    """
    from processo_seletivo.publicacoes.infrastructure import pdf

    try:
        itens = pdf.itens_do_documento(snapshot)
    except (AttributeError, TypeError):
        return frozenset()
    return frozenset(_grupos_apresentados(item.numero) for item in itens)


def _subitem_coerente(digitado: str, numero, apresentados) -> bool:
    """O subitem digitado pertence à seção ou subseção em que está escrito? (065; 069, R-003)

    **Pelo prefixo apresentado.** O dono de um número digitado é o número impresso mais longo que o
    prefixa: "8.1.2" é da subseção 8.1, se ela existe, e da seção 8, se não. O subitem é coerente
    quando o dono é a própria seção ou subseção **e** o número não é ele mesmo um item impresso —
    "8.1" no texto da seção 8 que imprime a subseção 8.1 seriam dois itens 8.1 no ato.

    Na apresentação plana as seções textuais não têm subseção impressa, e a regra se reduz à da
    `065`: o primeiro grupo é o número da seção.
    """
    if not numero:
        return False
    grupos = _grupos_apresentados(digitado)
    if grupos in apresentados:
        return False
    proprio = _grupos_apresentados(numero)
    prefixos = [
        prefixo
        for prefixo in apresentados | {proprio}
        if len(prefixo) < len(grupos) and grupos[: len(prefixo)] == prefixo
    ]
    return bool(prefixos) and max(prefixos, key=len) == proprio


def _mensagem_do_conflito(titulo, numero, afetados, ato, ocupados=()) -> str:
    if numero == 0:
        abertura, de_onde = "O preâmbulo sai no documento sem número", "por número de subitem"
        orientacao = (
            "Subitem numerado não cabe no preâmbulo: leve o parágrafo para a seção a que ele "
            "pertence ou retire o número."
        )
    else:
        especie = "subseção" if "." in str(numero) else "seção"
        abertura = f"A {especie} «{titulo}» sai no documento como {numero}"
        de_onde = "por número de outra seção" if especie == "seção" else "por número de outro item"
        orientacao = (
            f"No documento, os subitens desta {especie} começam por {numero}"
            + (
                f", e {_enumerar_descricoes(ocupados)} "
                f"{'já é subseção' if len(ocupados) == 1 else 'já são subseções'} dela"
                if ocupados
                else ""
            )
            + f". Corrija a numeração no texto da {especie}."
        )
    quantos = "1 parágrafo começa" if len(afetados) == 1 else f"{len(afetados)} parágrafos começam"
    lista = "; ".join(f"parágrafo {ordinal}, «{_trecho(texto)}»" for ordinal, texto in afetados)
    mensagem = f"Conflito de numeração — comprovado. {abertura}, e {quantos} {de_onde}: {lista}. "
    mensagem += orientacao
    if ato == ATO_DE_RETIFICACAO:
        mensagem += (
            " Na Retificação, isto é aviso e não impede o ato: se ninguém corrigir, o consolidado "
            "sai assim."
        )
    return mensagem


def _numeracao_digitada(
    impressas, *, ato: str, apresentados=frozenset()
) -> list[ValidationFinding]:
    """O subitem com número de outra seção, e o título do original colado no texto (065).

    **Conflito comprovado** (FR-1200): parágrafo que começa por número de subitem cujo primeiro
    grupo não é o número com que a seção sai no documento — ou qualquer subitem no preâmbulo, que
    sai sem número. É **impeditivo** no Edital (D-001): com a forma estreita de
    `numeracao_digitada`, "3.1" dentro da seção 4 sempre se lê como o item 3.1 deste Edital. Na
    Retificação é **aviso**, com código próprio (D-002, D-006): retificar um ato antigo não pode
    exigir corrigir toda a numeração dele, e o conflito que a própria Retificação introduz também
    não é bloqueado.

    **Um achado por seção** (FR-1215), que enumera os parágrafos — o cenário B da auditoria seria
    quinze linhas na Revisão, e assim são cinco.

    **Suspeita** (FR-1201): o parágrafo com forma de título de seção ("11. DA CONVOCAÇÃO") e outro
    número. "11." sozinho também abre lista, e por isso é aviso nos dois atos.

    **Nada é renumerado** (FR-1203): a mensagem diz por qual número os subitens começam, e só.
    """
    from processo_seletivo.editais.domain.numeracao_digitada import (
        numero_de_subitem,
        titulo_transcrito,
    )

    na_retificacao = ato == ATO_DE_RETIFICACAO
    findings = []
    for posicao, secao, numero, paragrafos in impressas:
        titulo = _nome(secao, "title", "key")
        caminho = f"{_caminho_da_entidade('sections', secao, posicao)}/content"
        afetados, titulos = [], []
        for ordinal, paragrafo in enumerate(paragrafos, 1):
            subitem = numero_de_subitem(paragrafo)
            if subitem is not None:
                if not _subitem_coerente(subitem.texto, numero, apresentados):
                    afetados.append((ordinal, paragrafo))
                continue
            transcrito = titulo_transcrito(paragrafo)
            if transcrito is not None and transcrito != _grupos_apresentados(numero)[0]:
                titulos.append((ordinal, paragrafo))
        # As subseções que o documento imprime dentro desta seção, para a mensagem dizer por que
        # o número digitado não cabe (069): "8.1 e 8.2 já são subseções dela".
        proprio = _grupos_apresentados(numero)
        # Pelos grupos, como número: "8.2" vem antes de "8.10".
        ocupados = [
            ".".join(map(str, grupos))
            for grupos in sorted(apresentados)
            if numero and len(grupos) == len(proprio) + 1 and grupos[: len(proprio)] == proprio
        ]
        if afetados:
            findings.append(
                ValidationFinding(
                    Severity.WARNING if na_retificacao else Severity.BLOCKING_ERROR,
                    CONFLITO_DE_NUMERACAO_NA_RETIFICACAO
                    if na_retificacao
                    else CONFLITO_DE_NUMERACAO,
                    _mensagem_do_conflito(titulo, numero, afetados, ato, ocupados),
                    caminho,
                )
            )
        onde = f"«{titulo}» ({numero})" if numero else "o preâmbulo"
        for ordinal, paragrafo in titulos:
            findings.append(
                ValidationFinding(
                    Severity.WARNING,
                    TITULO_TRANSCRITO,
                    f"Numeração a conferir — suspeita. O parágrafo {ordinal} da seção {onde} "
                    f"parece o título de uma seção do original: «{_trecho(paragrafo)}». O "
                    "documento já imprime o título da seção; confira se a linha deve sair do "
                    "texto.",
                    caminho,
                )
            )
    return findings


def _numeracao_e_remissoes(snapshot: dict, *, ato: str) -> list[ValidationFinding]:
    """A numeração digitada e as remissões, seção a seção, na ordem do documento (065, D-007).

    Os achados de uma seção ficam juntos — os de numeração e logo depois os de remissão dela —, para
    que quem corrige percorra o texto uma vez (UX-161); as remissões dos demais campos vêm depois.
    """
    impressas = _secoes_impressas(snapshot)
    apresentados = _numeros_apresentados(snapshot)
    numeracao = _numeracao_digitada(impressas, ato=ato, apresentados=apresentados)
    remissoes = _remissoes_internas(snapshot, impressas)
    if ato == ATO_DE_PUBLICACAO:
        remissoes = remissoes + _remissao_a_secao_pelo_titulo(snapshot, impressas)
    ordem = [
        f"{_caminho_da_entidade('sections', secao, posicao)}/content"
        for posicao, secao, _, _ in impressas
    ]
    juntos = []
    for caminho in ordem:
        juntos.extend(achado for achado in numeracao if achado.path == caminho)
        juntos.extend(achado for achado in remissoes if achado.path == caminho)
    das_secoes = set(ordem)
    juntos.extend(achado for achado in numeracao + remissoes if achado.path not in das_secoes)
    return juntos


def _remissao_a_secao_pelo_titulo(snapshot: dict, impressas) -> list[ValidationFinding]:
    """A seção citada pelo título que ela não tem no documento (069, FR-1400, R-013).

    **Aviso, e nunca impeditivo, e o texto não muda.** Os títulos procurados são os que o documento
    não imprime: os do catálogo da `054` — com que o texto do Word cita as seções — e os do catálogo
    vigente cuja seção não sai. O destino vem de `DESTINOS_DOS_TITULOS_DA_054`, e só os que saem no
    documento são sugeridos: um destino sugere a seção; a seção que foi repartida diz isso e lista
    os lugares, porque o sistema não sabe de qual parte o texto fala.

    Só no ato de publicação: na Retificação o documento é o consolidado do original, e o original
    imprime os títulos que o texto dele cita.
    """
    from processo_seletivo.editais.domain import secoes as catalogo
    from processo_seletivo.editais.domain.numeracao_digitada import remissoes_por_titulo
    from processo_seletivo.publicacoes.infrastructure import pdf

    try:
        itens = pdf.itens_do_documento(snapshot)
    except (AttributeError, TypeError):
        return []
    impressos = {str(item.descricao or "").casefold(): item.numero for item in itens}
    # Uma grafia por título, a da `054` primeiro: é ela que `DESTINOS_DOS_TITULOS_DA_054` conhece,
    # e "Etapas de avaliação", do catálogo vigente, casa o mesmo trecho que "Etapas de Avaliação".
    candidatos = {}
    for secao in (*catalogo.CATALOGO_DA_054, *catalogo.CATALOGO):
        if secao.title.casefold() not in impressos and secao.key != "apresentacao":
            candidatos.setdefault(secao.title.casefold(), secao.title)
    if not candidatos:
        return []
    destinos_por_titulo = {
        titulo.casefold(): destinos
        for titulo, destinos in catalogo.DESTINOS_DOS_TITULOS_DA_054.items()
    }
    findings = []
    for posicao, secao, numero, paragrafos in impressas:
        titulo = _nome(secao, "title", "key")
        onde = f"no texto da seção «{titulo}» ({numero})" if numero else "no preâmbulo"
        caminho = f"{_caminho_da_entidade('sections', secao, posicao)}/content"
        vistas = set()
        for ordinal, paragrafo in enumerate(paragrafos, 1):
            for remissao in remissoes_por_titulo(paragrafo, candidatos.values()):
                if remissao.titulo in vistas:
                    continue
                vistas.add(remissao.titulo)
                previstos = destinos_por_titulo.get(remissao.titulo.casefold(), ())
                destinos = [
                    (destino, impressos[destino.casefold()])
                    for destino in previstos
                    if destino.casefold() in impressos
                ]
                repartida = len(previstos) > 1
                mensagem = (
                    f"Remissão a conferir. {onde[0].upper()}{onde[1:]}, no parágrafo {ordinal}, "
                    f"há a remissão «{remissao.literal}», e este documento não tem seção com esse "
                    "título."
                )
                lugares = (
                    _enumerar_descricoes(
                        [f"«{destino}» (item {item})" for destino, item in destinos]
                    )
                    if destinos
                    else ""
                )
                if repartida and destinos:
                    mensagem += (
                        f" A matéria de «{remissao.titulo}» foi repartida neste documento, e está "
                        f"em {lugares}: confira a qual delas a remissão se refere."
                    )
                elif destinos:
                    mensagem += f" A matéria dela está em {lugares}: confira o destino da remissão."
                else:
                    mensagem += " Confira o destino da remissão."
                mensagem += " O sistema não altera o texto."
                findings.append(
                    ValidationFinding(Severity.WARNING, REMISSAO_PELO_TITULO, mensagem, caminho)
                )
    return findings


def _chave_do_numero(numero: str) -> tuple:
    """ "04.1" e "4.1" são o mesmo item: a comparação é por grupo, como número."""
    return tuple(int(grupo) for grupo in numero.split("."))


def _enumerar_descricoes(partes):
    return partes[0] if len(partes) == 1 else f"{', '.join(partes[:-1])} e {partes[-1]}"


_DESCRICAO_DO_ITEM = {
    "secao": "a seção {numero}, «{descricao}»",
    "perfil": "o Perfil «{descricao}»",
    "atribuicoes_comuns": "a subseção «{descricao}»",
    "requisitos_comuns": "a subseção «{descricao}»",
    "marcos_comuns": "a subseção «{descricao}»",
    "etapa": "a Etapa «{descricao}»",
    # A subseção da apresentação por perguntas (069, R-003): a textual reunida sob a pergunta, e a
    # gerada — requisitos, atribuições, regras de classificação, dados do sorteio.
    "subsecao": "a subseção {numero}, «{descricao}»",
}


def _itens_impressos(snapshot, impressas):
    """`{número: [(descrição, seção em que sai, se está fora da sua seção)]}` e os totais (D-011).

    Os itens do documento vêm do compositor (`pdf.itens_do_documento`, D-004); os subitens
    digitados, da leitura dos parágrafos — os coerentes **e** os em conflito, porque os dois saem
    impressos.
    """
    from processo_seletivo.editais.domain.numeracao_digitada import numero_de_subitem
    from processo_seletivo.publicacoes.infrastructure import pdf

    try:
        do_documento = pdf.itens_do_documento(snapshot)
        tabelas = pdf.tabelas_do_documento(snapshot)
    except (AttributeError, TypeError):
        do_documento, tabelas = [], 0
    mapa, secoes_ = {}, []
    apresentados = frozenset(_grupos_apresentados(item.numero) for item in do_documento)
    for item in do_documento:
        if item.natureza == "secao":
            secoes_.append(int(item.numero))
        descricao = _DESCRICAO_DO_ITEM[item.natureza].format(
            numero=item.numero, descricao=item.descricao
        )
        mapa.setdefault(_chave_do_numero(item.numero), []).append((descricao, None, False))
    for _, secao, numero, paragrafos in impressas:
        titulo = _nome(secao, "title", "key")
        for ordinal, paragrafo in enumerate(paragrafos, 1):
            subitem = numero_de_subitem(paragrafo)
            if subitem is None:
                continue
            onde = (
                f"o parágrafo {ordinal} da seção «{titulo}»"
                if numero
                else (f"o parágrafo {ordinal} do preâmbulo")
            )
            fora = not _subitem_coerente(subitem.texto, numero, apresentados)
            mapa.setdefault(_chave_do_numero(subitem.texto), []).append((onde, numero, fora))
    return mapa, max(secoes_, default=0), tabelas


def _remissoes_internas(snapshot: dict, impressas) -> list[ValidationFinding]:
    """A remissão que aponta para mais de um item, para nenhum, ou que é suspeita (065).

    **Avisos, e nunca impeditivos** (FR-1211, D-003): a remissão pode ser a outro ato, e o sistema
    não tem como distinguir sempre — o fundamento da decisão do RC-21, de 28/09.

    **Em todo texto livre impresso** (FR-1204, D-003), pela lista de `_textos_impressos`: a alínea
    "e" dos documentos do 28/2026 remete ao item 5.14. Ficam de fora o título da seção, que é do
    catálogo, e o rótulo do Anexo, que nomeia o próprio Anexo.

    **Nada diz que uma remissão está certa** (FR-1209): o número com um item só não gera achado, e o
    destino único não prova que a remissão cita o que quis citar. A única exceção é o destino único
    que é ele mesmo um subitem fora da sua seção — o número existe, mas no lugar errado (FR-1208).
    """
    from processo_seletivo.editais.domain.numeracao_digitada import remissoes
    from processo_seletivo.publicacoes.infrastructure import pdf

    mapa, total_de_secoes, total_de_tabelas = _itens_impressos(snapshot, impressas)
    das_secoes = {
        f"{_caminho_da_entidade('sections', secao, posicao)}/content": (secao, numero, paragrafos)
        for posicao, secao, numero, paragrafos in impressas
    }
    findings, vistas = [], set()
    for caminho, lugar, texto in _textos_impressos(snapshot):
        if not isinstance(texto, str) or caminho.startswith("/attachments"):
            continue
        if caminho.startswith("/sections") and not caminho.endswith("/content"):
            continue
        if caminho.startswith("/sections"):
            if caminho not in das_secoes:
                continue
            secao, numero, paragrafos = das_secoes[caminho]
            titulo = _nome(secao, "title", "key")
            lugar = f"no texto da seção «{titulo}» ({numero})" if numero else "no preâmbulo"
            trechos = list(enumerate(paragrafos, 1))
        else:
            trechos = [(None, " ".join(pdf._paragrafos(grafia.normalizar(texto))))]
        for ordinal, trecho in trechos:
            for remissao in remissoes(trecho):
                chave = (caminho, remissao.especie, remissao.numeros)
                if chave in vistas:
                    continue
                vistas.add(chave)
                onde = f"{lugar[0].upper()}{lugar[1:]}"
                if ordinal is not None:
                    onde += f", no parágrafo {ordinal}"
                abertura = f"{onde}, há a remissão «{remissao.literal}»"
                findings.extend(
                    _achados_da_remissao(
                        remissao, abertura, caminho, mapa, total_de_secoes, total_de_tabelas
                    )
                )
    return findings


def _sem_destino(remissao, abertura, caminho, alvo):
    exemplo = alvo.split(" e ")[0].replace("itens", "item")
    return ValidationFinding(
        Severity.WARNING,
        REMISSAO_SEM_DESTINO,
        f"Remissão sem destino neste documento. {abertura}, e este documento não tem {alvo}. "
        "Se a remissão é a outro ato, deixe isso explícito no texto (por exemplo, "
        f"«{exemplo} do Edital nº …»); se é a este Edital, corrija o número.",
        caminho,
    )


def _achados_da_remissao(remissao, abertura, caminho, mapa, total_de_secoes, total_de_tabelas):
    if remissao.especie == "quadro":
        return [
            ValidationFinding(
                Severity.WARNING,
                REMISSAO_SUSPEITA,
                f"Remissão a conferir — suspeita. {abertura}. As tabelas deste documento se chamam "
                "«Tabela N», e nenhuma se chama «Quadro». Se o quadro está num Anexo, cite o Anexo "
                f"(por exemplo, «{remissao.literal} do Anexo III»); se é uma tabela deste "
                "documento, use o nome com que ela sai.",
                caminho,
            )
        ]
    if remissao.especie in ("tabela", "secao"):
        limite = total_de_tabelas if remissao.especie == "tabela" else total_de_secoes
        alem = [numero for numero in remissao.numeros if not 0 < int(numero) <= limite]
        if not alem:
            return []
        nome = "Tabela" if remissao.especie == "tabela" else "seção"
        alvo = _enumerar_descricoes([f"{nome} {numero}" for numero in alem])
        return [_sem_destino(remissao, abertura, caminho, alvo)]
    ambiguos, ausentes, fora = [], [], []
    for numero in remissao.numeros:
        destinos = mapa.get(_chave_do_numero(numero), [])
        if len(destinos) > 1:
            ambiguos.append((numero, destinos))
        elif not destinos:
            ausentes.append(numero)
        elif destinos[0][2]:
            fora.append((numero, destinos[0]))
    achados = []
    if ambiguos:
        detalhe = " ".join(
            f"Este documento tem {len(destinos)} itens {numero}: "
            f"{_enumerar_descricoes([descricao for descricao, _, _ in destinos])}."
            for numero, destinos in ambiguos
        )
        achados.append(
            ValidationFinding(
                Severity.WARNING,
                REMISSAO_AMBIGUA,
                f"Remissão ambígua. {abertura}. {detalhe} O sistema não sabe a qual deles o texto "
                "se refere: confira a remissão e a numeração digitada.",
                caminho,
            )
        )
    if ausentes:
        palavra = "item" if len(ausentes) == 1 else "itens"
        alvo = f"{palavra} {_enumerar_descricoes(ausentes)}"
        achados.append(_sem_destino(remissao, abertura, caminho, alvo))
    for numero, (descricao, numero_da_secao, _) in fora:
        sai = f"que sai como {numero_da_secao}" if numero_da_secao else "que sai sem número"
        achados.append(
            ValidationFinding(
                Severity.WARNING,
                REMISSAO_SUSPEITA,
                f"Remissão a conferir — suspeita. {abertura}. O único item {numero} deste "
                f"documento é {descricao}, {sai} — o número existe, mas fora da sua seção. "
                "Corrija a numeração da seção e confira a remissão.",
                caminho,
            )
        )
    return achados


def blocking_findings(findings):
    return [item for item in findings if item.severity == Severity.BLOCKING_ERROR]
