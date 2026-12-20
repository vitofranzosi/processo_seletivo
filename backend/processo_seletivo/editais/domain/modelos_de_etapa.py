"""Os modelos de etapa e as decisões que eles deixam para confirmar (199).

**O modelo é ponto de partida, e não tipo de Etapa** (D-001). Cada um é um dicionário no formato
que o cartão da Etapa já lê (`interface.forms.ler_etapas`): o fragmento o desenha como desenharia a
Etapa reexibida depois de uma recusa, e a Etapa gravada é igual a qualquer outra. Nada aqui entra no
conteúdo normativo.

**O que se guarda é o contexto, e não "o que falta"** (R-004). O rascunho lembra, por Etapa vinda de
modelo, qual modelo e em que contexto cada decisão crítica foi confirmada
(`ContextoDosModelosDeEtapa`). O pendente se deriva: a decisão que a configuração atual mostra e que
não foi confirmada **neste** contexto. Guardar a lista de pendências duplicaria a configuração, e
envelheceria com ela — uma mudança pela API a deixaria errada.

**O contexto é o que, mudado, faz da decisão outra decisão** (FR-10142, D-005). Mudar o nome ou o
peso não muda nada; mudar as Modalidades do alcance muda o que "deixa de concorrer pela reserva"
quer dizer. Quem esconde a decisão e a faz voltar perde a confirmação, porque a gravação que a
encontra escondida não a guarda.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from processo_seletivo.editais.domain.validation import Severity, ValidationFinding

PONTUADA, DECISORIA = "PONTUADA", "DECISORIA"

#: As três decisões críticas (FR-10111), pelo nome do campo do conteúdo.
ELIMINATORIA = "eliminatory"
EFEITO_DESFAVORAVEL = "unfavorableOutcomeEffect"
EFEITO_DA_AUSENCIA = "absenceEffect"
DECISOES_CRITICAS = (ELIMINATORIA, EFEITO_DESFAVORAVEL, EFEITO_DA_AUSENCIA)

#: O achado que impede a submissão (FR-10143). Só a submissão e "O que falta para submeter" o leem;
#: a conferência da publicação (`028`) não o conhece (FR-10119).
DECISAO_A_CONFIRMAR = "decisao_do_modelo_a_confirmar"

#: Os campos que o modelo deixa para completar (FR-10110).
EVENTO_DA_ETAPA = "scheduleEventId"
MODALIDADES = "modalityCodes"
EVENTOS_DAS_PUBLICACOES = "ownResultPeriods"


@dataclass(frozen=True)
class Modelo:
    chave: str
    nome: str
    descricao: str
    #: Os valores sugeridos, no formato de `ler_etapas`.
    valores: dict
    #: O que o modelo não tem como saber.
    a_completar: tuple = ()
    #: O barema sugerido, sem identidade: o fragmento dá uma a cada critério.
    criterios: tuple = field(default_factory=tuple)


def _pontuada(nome):
    return {
        "name": nome,
        "forma": PONTUADA,
        "maximumScore": Decimal("100"),
        "weight": Decimal("1"),
        "classificatory": True,
        "eliminatory": False,
        "modalityCodes": None,
    }


def _criterio(nome, maxima, pontos, unidade):
    return {
        "name": nome,
        "description": "",
        "maximumScore": Decimal(maxima),
        "pointsPerUnit": Decimal(pontos),
        "unitLabel": unidade,
        "documentRequirementId": None,
        "modo": "POR_UNIDADE",
    }


#: Os seis modelos, na ordem da escolha. Os valores são os da v3 aprovada em 20/12 (a *Tabela dos
#: modelos* da spec); as fontes de cada um estão nas notas do protótipo da COMP-1.
MODELOS = {
    modelo.chave: modelo
    for modelo in (
        Modelo(
            "entrevista",
            "Entrevista",
            "com nota; a banca atende cada pessoa num horário",
            _pontuada("Entrevista"),
            (EVENTO_DA_ETAPA,),
        ),
        Modelo(
            "heteroidentificacao",
            "Heteroidentificação",
            "verificação da autodeclaração, só nas Modalidades escolhidas",
            {
                # O nome da Etapa não é o do modelo (FR-10107): o candidato lê o nome no
                # acompanhamento, e a publicação adverte a Etapa restrita que use o termo (171).
                "name": "Verificação da autodeclaração",
                "forma": DECISORIA,
                "rotuloFavoravel": "Deferido",
                "rotuloDesfavoravel": "Indeferido",
                "eliminatory": True,
                "classificatory": False,
                # Restrita, com as Modalidades a completar: a lista vazia é o "Só as inscrições
                # destas Modalidades" sem marca, que a composição já cobra.
                "modalityCodes": [],
                "evaluationsPerRegistration": 3,
                "deliberationRule": "UNANIMOUS_FOR_FAVORABLE",
                "ownResultPublication": True,
            },
            (MODALIDADES, EVENTOS_DAS_PUBLICACOES, EVENTO_DA_ETAPA),
        ),
        Modelo(
            "analise_documental",
            "Análise documental",
            "Deferido ou Indeferido, para todas as inscrições",
            {
                "name": "Análise documental",
                "forma": DECISORIA,
                "rotuloFavoravel": "Deferido",
                "rotuloDesfavoravel": "Indeferido",
                "eliminatory": True,
                "classificatory": False,
                "modalityCodes": None,
            },
            (EVENTO_DA_ETAPA,),
        ),
        Modelo(
            "analise_de_titulos",
            "Análise de títulos",
            "curricular, com nota pela ficha (barema)",
            {**_pontuada("Prova de Títulos"), "maximumScore": Decimal("58")},
            (EVENTO_DA_ETAPA,),
            (
                _criterio("Especialização", "4", "4", "diploma"),
                _criterio("Mestrado", "6", "6", "diploma"),
                _criterio("Doutorado", "8", "8", "diploma"),
                _criterio("Experiência na função", "40", "2", "mês"),
            ),
        ),
        Modelo(
            "prova_objetiva",
            "Prova objetiva ou escrita",
            "com nota, aplicada a todos no mesmo dia",
            _pontuada("Prova objetiva"),
            (EVENTO_DA_ETAPA,),
        ),
        Modelo(
            "prova_didatica",
            "Prova de desempenho didático",
            "com nota; a banca assiste a uma aula de cada pessoa",
            _pontuada("Prova didática"),
            (EVENTO_DA_ETAPA,),
        ),
    )
}

#: Os campos cujo valor o modelo sugere e a tela marca como sugestão (FR-10110), na ordem do cartão.
CAMPOS_SUGERIVEIS = (
    "name",
    "forma",
    "rotuloFavoravel",
    "rotuloDesfavoravel",
    "maximumScore",
    "weight",
    "classificatory",
    "evaluationsPerRegistration",
    "deliberationRule",
    "ownResultPublication",
)


def modelo_da_chave(chave):
    return MODELOS.get(chave or "")


def _restrita(etapa):
    return etapa.get(MODALIDADES) is not None


def visiveis(etapa):
    """As decisões críticas que a configuração mostra (FR-10111)."""
    resultado = []
    if (etapa.get("forma") or PONTUADA) == PONTUADA:
        resultado.append(ELIMINATORIA)
    if _restrita(etapa) and etapa.get("eliminatory"):
        resultado += [EFEITO_DESFAVORAVEL, EFEITO_DA_AUSENCIA]
    return resultado


def contexto(etapa, campo):
    """O contexto da decisão: o que, mudado, faz dela outra decisão (FR-10142)."""
    forma = etapa.get("forma") or PONTUADA
    if campo == ELIMINATORIA:
        return forma
    codigos = ",".join(sorted(str(codigo) for codigo in etapa.get(MODALIDADES) or []))
    return f"{forma}|R:{codigos}"


def _sem_nota_minima(etapa):
    return etapa.get("eliminatory") and etapa.get("minimumScore") in (None, "")


def pendentes(etapa, registro):
    """As decisões críticas visíveis sem confirmação no contexto atual (FR-10143).

    `registro` é o da Etapa no contexto dos modelos (`{"modelo", "confirmadas"}`); sem ele, a Etapa
    não veio de modelo e nada é pendente — "Em branco" é o cartão de hoje (FR-10106).
    """
    if not registro or not registro.get("modelo"):
        return []
    confirmadas = registro.get("confirmadas") or {}
    resultado = []
    for campo in visiveis(etapa):
        if confirmadas.get(campo) != contexto(etapa, campo):
            resultado.append(campo)
        elif campo == ELIMINATORIA and _sem_nota_minima(etapa):
            # "Sim" sem nota mínima é a Etapa que elimina sem dizer abaixo de quanto: a resposta foi
            # dada, mas a decisão não está completa.
            resultado.append(campo)
    return resultado


def confirmadas_na_gravacao(etapa, respondidas, ocultos):
    """O que a gravação confirma, pela regra do oculto de contexto (R-005).

    `respondidas` são as decisões com resposta no envio; `ocultos`, o contexto que cada decisão
    trazia desenhado (`""` quando foi desenhada pendente). Confirma-se a decisão visível respondida
    cujo oculto é o contexto atual ou vazio. O oculto antigo com resposta é a opção que ficou
    marcada de outro contexto — a mudança feita sem JavaScript —, e não confirma.
    """
    confirmadas = {}
    for campo in visiveis(etapa):
        atual = contexto(etapa, campo)
        if campo in respondidas and (ocultos.get(campo) or "") in ("", atual):
            confirmadas[campo] = atual
    return confirmadas


ROTULO_DA_DECISAO = {
    ELIMINATORIA: "se ela elimina quem ficar abaixo da nota mínima",
    EFEITO_DESFAVORAVEL: "o que acontece com quem tem desfecho desfavorável nela",
    EFEITO_DA_AUSENCIA: "o que acontece com quem não comparece a ela",
}


def mensagem(etapa, campo):
    nome = etapa.get("name") or "sem nome"
    if campo == ELIMINATORIA and etapa.get("eliminatory") and _sem_nota_minima(etapa):
        return (
            f"A Etapa «{nome}» elimina quem ficar abaixo da nota mínima, e a nota mínima não foi "
            "informada. Informe-a no cartão da Etapa."
        )
    return (
        f"Confirme, na Etapa «{nome}», {ROTULO_DA_DECISAO[campo]}. A decisão veio do modelo sem "
        "resposta, e o Edital não é submetido sem ela."
    )


def achados(etapas, registros):
    """As decisões pendentes como achados impeditivos da submissão (FR-10143, R-008)."""
    resultado = []
    for etapa in etapas or []:
        identidade = str(etapa.get("id") or "")
        for campo in pendentes(etapa, (registros or {}).get(identidade)):
            resultado.append(
                ValidationFinding(
                    Severity.BLOCKING_ERROR,
                    DECISAO_A_CONFIRMAR,
                    mensagem(etapa, campo),
                    f"/stages/id={identidade}/{campo}",
                )
            )
    return resultado
