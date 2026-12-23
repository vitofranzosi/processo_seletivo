"""Transformar o conteúdo publicado de um Edital no rascunho de outro.

Funções puras, e a razão de serem puras é o risco: é aqui que mora a parte desta feature que, se
errar, erra **em silêncio**. A cópia preserva a coerência interna do que copia — um identificador da
origem que escape do remapeamento continua consistente com os seus vizinhos, atravessa a validação
da gravação e só falha na publicação, ou nunca (023, T-005).

Por isso `remapear` **falha alto** diante de referência que o mapa não conhece, em vez de deixá-la
passar: identificador não mapeado é defeito determinável, e o lugar de recusá-lo é aqui.
"""

import uuid
from decimal import Decimal

from django.utils.dateparse import parse_datetime

from processo_seletivo.classificacao.domain import faixa
from processo_seletivo.editais.domain import grupos, residencia
from processo_seletivo.editais.domain import secoes as secoes_do_catalogo
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    ATENDEM_FORA_DO_PORTAL,
)

# O que o conteúdo publicado carrega e o rascunho não grava. Não é conveniência: `replace_draft`
# **preserva** campos que nenhuma etapa do assistente desenha, para que gravar uma etapa não apague
# em silêncio o que outra decidiu. Copiá-los entregaria ao novo Edital conteúdo normativo que quem
# elabora não tem como revisar nem remover — beco sem saída na jornada (023, FR-008, D-004).
CAMPOS_SEM_TELA = ("classificationInformation", "callInformation")

# Os instantes que o conteúdo publicado grava como texto ISO. `validate_event` chama
# `timezone.is_aware`, que **estoura** em `str` em vez de recusar: a conversão não é polimento, é
# condição de funcionamento (023, T-002).
#
# E os decimais pela mesma razão, descoberta na implementação: `_decimal_canonico` publica
# `"1.5000"`, e `validate_stage` compara `peso <= 0` — comparação entre `str` e `int` levanta
# `TypeError`. Quem chega de outro formato converte na entrada.
DECIMAIS_DO_CRITERIO = ("maximumScore", "pointsPerUnit")
DECIMAIS_DA_ETAPA = ("weight", "minimumScore", "maximumScore")


class ReferenciaNaoMapeada(ValueError):
    """Referência a identidade que o mapa da cópia não conhece."""


def mapa_de_identidades(conteudo, *, nova=uuid.uuid4) -> dict[str, str]:
    """Identidade da origem → identidade do destino, para tudo o que **é** identidade.

    As dez posições do conteúdo canônico, e a lista é fechada: acrescentar entidade ao Edital
    obriga a acrescentá-la aqui, e é o teste de remapeamento que cobra.

    `attachments` entra **mesmo não viajando no payload** do rascunho: o Anexo é criado pela
    aplicação, com o id que este mapa já reservou, e é isso que permite a `documentRequirements`
    apontar o Anexo do destino por substituição uniforme (023, T-003, T-005).
    """
    mapa: dict[str, str] = {}

    def registrar(valor):
        if valor is None:
            return
        mapa[str(valor)] = str(nova())

    for perfil in conteudo.get("profiles") or []:
        registrar(perfil.get("id"))
        for modalidade in perfil.get("competitionModalities") or []:
            registrar(modalidade.get("id"))
            regra = modalidade.get("normativeRule") or {}
            registrar(regra.get("id"))
        for fato in perfil.get("declaredFacts") or []:
            registrar(fato.get("id"))
        # Passo 1 de 2 da linha do quadro (025, R-012). O `modalityId` dela **não** é registrado
        # aqui: ele referencia a Modalidade, cuja identidade já foi mapeada acima — registrá-lo
        # daria à referência uma identidade própria, e a linha copiada passaria a apontar uma
        # Modalidade que não existe.
        for linha in perfil.get("vacancyTable") or []:
            registrar(linha.get("id"))
        for marco in perfil.get("classificationMilestones") or []:
            registrar(marco.get("id"))
            for criterio in marco.get("tiebreakers") or []:
                registrar(criterio.get("id"))
    for evento in conteudo.get("schedule") or []:
        registrar(evento.get("id"))
    for etapa in conteudo.get("stages") or []:
        registrar(etapa.get("id"))
        # O barema viaja com a Etapa, com identidades novas (146, FR-5212): a mesma ficha em dois
        # Editais são duas fichas, e a Retificação de uma não pode alcançar a outra.
        for criterio in etapa.get("criteria") or []:
            if isinstance(criterio, dict):
                registrar(criterio.get("id"))
    for documento in conteudo.get("documentRequirements") or []:
        registrar(documento.get("id"))
    for anexo in conteudo.get("attachments") or []:
        registrar(anexo.get("id"))
    # Os grupos de prioridade (204, FR-10827): nenhuma outra parte do conteúdo os referencia — quem
    # os aponta é a inscrição, que não viaja —, mas a identidade é do Edital, e duas inscrições em
    # Editais diferentes não podem apontar o mesmo grupo.
    for grupo in conteudo.get("priorityGroups") or []:
        registrar(grupo.get("id"))
    return mapa


def remapear(conteudo, mapa):
    """O mesmo conteúdo com identidades e referências do destino.

    A Seção **não** entra: a identidade dela é derivada de `(edital, chave)` e `replace_draft` a
    recalcula a partir do Edital de destino. Remapeá-la aqui criaria uma segunda identidade para a
    mesma seção.
    """

    def trocar(valor, onde):
        if valor is None:
            return None
        chave = str(valor)
        if chave not in mapa:
            raise ReferenciaNaoMapeada(f"{onde} referencia identidade não mapeada: {chave}")
        return mapa[chave]

    perfis = []
    for perfil in conteudo.get("profiles") or []:
        novo_perfil = {**perfil, "id": trocar(perfil.get("id"), "profiles[].id")}
        # **O número digitado do cadastro não viaja** (162, FR-6931, T-003). Copiar um Perfil
        # publicado antes da `162` traria o número para um rascunho que a gravação recusa; o
        # destino lê o dele do corte, que viaja com o marco.
        if "reserveLimit" in novo_perfil:
            novo_perfil["reserveLimit"] = None
        modalidades = []
        for modalidade in perfil.get("competitionModalities") or []:
            nova_modalidade = {
                **modalidade,
                "id": trocar(modalidade.get("id"), "competitionModalities[].id"),
            }
            regra = modalidade.get("normativeRule")
            if regra:
                nova_modalidade["normativeRule"] = {
                    **regra,
                    "id": trocar(regra.get("id"), "normativeRule.id"),
                }
            modalidades.append(nova_modalidade)
        novo_perfil["competitionModalities"] = modalidades
        novo_perfil["declaredFacts"] = [
            {**fato, "id": trocar(fato.get("id"), "declaredFacts[].id")}
            for fato in perfil.get("declaredFacts") or []
        ]
        # Passo 2 de 2, e é o que quebra em silêncio se for esquecido: sem trocar o `modalityId`,
        # a linha copiada continuaria apontando a Modalidade do Edital **anterior**, e nada
        # acusaria. `None` atravessa intocado — a linha geral não referencia nada (025, R-012).
        novo_perfil["vacancyTable"] = [
            {
                **linha,
                "id": trocar(linha.get("id"), "vacancyTable[].id"),
                "modalityId": trocar(linha.get("modalityId"), "vacancyTable[].modalityId"),
            }
            for linha in perfil.get("vacancyTable") or []
        ]
        # **E a declaração de qual Modalidade é a ampla concorrência** (014), pela mesma razão e
        # com o mesmo custo do esquecimento: sem a troca, o Edital copiado apontaria a Modalidade
        # do Edital **anterior** — um identificador de outro Edital dentro do conteúdo canônico
        # deste. `None` atravessa intocado: significa "este Perfil não declara nenhuma".
        #
        # **Achado da `027`.** O campo nasceu na `014` e nunca entrou aqui, e nada acusava porque
        # nenhuma fixture o declarava. Ele só apareceu quando a `027` passou a exigir a declaração
        # para que a linha geral seja derivada — e aí o teste que proíbe a origem de vazar para o
        # destino ficou vermelho.
        novo_perfil["generalCompetitionModalityId"] = trocar(
            perfil.get("generalCompetitionModalityId"), "generalCompetitionModalityId"
        )
        # **E o Evento em que se atende a convocação** (217), só quando a resposta o usa: mudada a
        # resposta por Retificação, o apontamento antigo pode nomear Evento que já saiu.
        if "callAttendanceEventId" in perfil:
            novo_perfil["callAttendanceEventId"] = (
                trocar(perfil["callAttendanceEventId"], "callAttendanceEventId")
                if perfil.get("callAttendance") in ATENDEM_FORA_DO_PORTAL
                else None
            )
        # **E a sequência de convocação** (184), pela razão do quadro: cada posição é a identidade
        # de uma Modalidade, e sem a troca o Edital reaproveitado destinaria vaga a recorte do
        # Edital anterior. `None` é a linha geral, e atravessa intocado.
        sequencia = perfil.get("convocationSequence")
        if isinstance(sequencia, dict):
            novo_perfil["convocationSequence"] = {
                **sequencia,
                "positions": [
                    trocar(p, "convocationSequence.positions[]")
                    for p in sequencia.get("positions") or []
                ],
            }
        marcos = []
        for marco in perfil.get("classificationMilestones") or []:
            novo_marco = {
                **marco,
                "id": trocar(marco.get("id"), "classificationMilestones[].id"),
                "stages": [
                    trocar(etapa, "classificationMilestones[].stages[]")
                    for etapa in marco.get("stages") or []
                ],
            }
            metodo = marco.get("drawMethod")
            if metodo and metodo.get("qualifyingStageId") is not None:
                novo_marco["drawMethod"] = {
                    **metodo,
                    "qualifyingStageId": trocar(
                        metodo["qualifyingStageId"], "drawMethod.qualifyingStageId"
                    ),
                }
            # **A Etapa que o corte alimenta**, e o custo do esquecimento é o da ampla concorrência
            # declarada: a regra copiada governava a Etapa do Edital **anterior**, a gravação não
            # confere a referência, e só a publicação acusava — com uma pendência que quem
            # reaproveitou não causou (achado-etapa-governada-nao-remapeada.md).
            #
            # O sentinela atravessa intocado: `NONE` é a declaração de que o corte não governa Etapa
            # alguma (D-012), e não identidade. Passá-lo por `trocar` recusaria a cópia de todo
            # Edital com marco terminal.
            regra_de_corte = marco.get("cutRule")
            if regra_de_corte and regra_de_corte.get("governedStage") not in (
                None,
                "",
                faixa.SEM_ETAPA_GOVERNADA,
            ):
                novo_marco["cutRule"] = {
                    **regra_de_corte,
                    "governedStage": trocar(
                        regra_de_corte["governedStage"], "cutRule.governedStage"
                    ),
                }
            criterios = []
            for criterio in marco.get("tiebreakers") or []:
                parametros = dict(criterio.get("parameters") or {})
                for chave in ("stageId", "factId"):
                    if parametros.get(chave) is not None:
                        parametros[chave] = trocar(parametros[chave], f"tiebreakers[].{chave}")
                criterios.append(
                    {
                        **criterio,
                        "id": trocar(criterio.get("id"), "tiebreakers[].id"),
                        "parameters": parametros,
                    }
                )
            novo_marco["tiebreakers"] = criterios
            marcos.append(novo_marco)
        novo_perfil["classificationMilestones"] = marcos
        perfis.append(novo_perfil)

    return {
        **conteudo,
        # A regra de CPF coincidente não vai adiante (193, FR-9505): todo Edital segue o
        # tratamento, sem regra declarada. A origem anterior à `193` ainda a tem; o destino, não.
        "coincidentCpfRule": None,
        "profiles": perfis,
        "schedule": [
            {
                **evento,
                "id": trocar(evento.get("id"), "schedule[].id"),
                # O vínculo com a publicação própria aponta a Etapa do **destino** (185, D-001):
                # com a da origem, a gravação recusaria a marca como órfã, e o Edital reaproveitado
                # não nasceria.
                **(
                    {
                        "stageResult": {
                            **evento["stageResult"],
                            "stageId": trocar(
                                evento["stageResult"].get("stageId"),
                                "schedule[].stageResult.stageId",
                            ),
                        }
                    }
                    if isinstance(evento.get("stageResult"), dict)
                    else {}
                ),
            }
            for evento in conteudo.get("schedule") or []
        ],
        "stages": [
            {
                **etapa,
                "id": trocar(etapa.get("id"), "stages[].id"),
                "scheduleEventId": trocar(etapa.get("scheduleEventId"), "stages[].scheduleEventId"),
                # O documento ligado é o novo correspondente (146, FR-5212): o vínculo com o
                # documento da origem apontaria o Edital anterior, e a gravação o recusaria.
                "criteria": [
                    {
                        **criterio,
                        "id": trocar(criterio.get("id"), "criteria[].id"),
                        "documentRequirementId": trocar(
                            criterio.get("documentRequirementId"),
                            "criteria[].documentRequirementId",
                        ),
                    }
                    for criterio in etapa.get("criteria") or []
                ],
            }
            for etapa in conteudo.get("stages") or []
        ],
        "documentRequirements": [
            {
                **documento,
                "id": trocar(documento.get("id"), "documentRequirements[].id"),
                "profileId": trocar(documento.get("profileId"), "documentRequirements[].profileId"),
                "modalityId": trocar(
                    documento.get("modalityId"), "documentRequirements[].modalityId"
                ),
                "attachmentId": trocar(
                    documento.get("attachmentId"), "documentRequirements[].attachmentId"
                ),
                # O aproveitamento aponta outro documento do mesmo Edital (115): no Edital novo, é
                # o id novo daquele documento, ou o vínculo apontaria o Edital de origem.
                "reusesRequirementId": trocar(
                    documento.get("reusesRequirementId"),
                    "documentRequirements[].reusesRequirementId",
                ),
            }
            for documento in conteudo.get("documentRequirements") or []
        ],
        "attachments": [
            {**anexo, "id": trocar(anexo.get("id"), "attachments[].id")}
            for anexo in conteudo.get("attachments") or []
        ],
        "priorityGroups": [
            {**grupo, "id": trocar(grupo.get("id"), "priorityGroups[].id")}
            for grupo in grupos.do_edital(conteudo)
        ],
    }


def converter_valores(conteudo):
    """Texto de volta a instante e a decimal, nos campos em que o rascunho espera objeto.

    **Só nos campos nomeados**, e nunca por varredura de formato: converter o que se parece com uma
    data transformaria em data qualquer texto que se pareça com uma.
    """

    def instante(valor):
        return parse_datetime(valor) if isinstance(valor, str) else valor

    def decimal(valor):
        return Decimal(valor) if isinstance(valor, str) else valor

    perfis = []
    for perfil in conteudo.get("profiles") or []:
        modalidades = []
        for modalidade in perfil.get("competitionModalities") or []:
            regra = modalidade.get("normativeRule")
            if regra:
                modalidade = {
                    **modalidade,
                    "normativeRule": {
                        **regra,
                        "effectiveFrom": instante(regra.get("effectiveFrom")),
                    },
                }
            modalidades.append(modalidade)
        perfis.append({**perfil, "competitionModalities": modalidades})

    return {
        **conteudo,
        "profiles": perfis,
        "schedule": [
            {
                **evento,
                "startAt": instante(evento.get("startAt")),
                "endAt": instante(evento.get("endAt")),
            }
            for evento in conteudo.get("schedule") or []
        ],
        "stages": [
            {
                **etapa,
                **{campo: decimal(etapa.get(campo)) for campo in DECIMAIS_DA_ETAPA},
                # Os dois decimais do critério (146), pela mesma razão dos da Etapa.
                "criteria": [
                    {
                        **criterio,
                        **{campo: decimal(criterio.get(campo)) for campo in DECIMAIS_DO_CRITERIO},
                    }
                    for criterio in etapa.get("criteria") or []
                ],
            }
            for etapa in conteudo.get("stages") or []
        ],
    }


def sem_a_extracao(metodo):
    """O método do sorteio sem o concurso e sem o instante dele (116, FR-3715, D-009).

    **É o mesmo critério do `status` do Evento** (`FR-008a`): o concurso e o instante são o que
    aconteceu — ou ia acontecer — no certame anterior, e um certame novo não sorteia com a extração
    de outro. O resto do método é regra, e vem: algoritmo, fonte, derivação, normalização, regra de
    substituição e a Etapa de habilitação, que `remapear` já trocou pela do destino.

    **Para toda fonte e toda grafia.** O `6010` válido não vem, para não chegar em silêncio a um
    certame novo; o `Concurso 6010` do acervo não vem, e por isso não impede a cópia. O rascunho
    grava o método assim (`perfis._validar_metodo_de_sorteio`, `exigir_a_extracao`), e a submissão
    o recusa até a extração ser declarada.
    """
    from processo_seletivo.editais.domain.perfis import CAMPOS_DA_EXTRACAO

    if not isinstance(metodo, dict) or not metodo:
        return metodo
    return {chave: valor for chave, valor in metodo.items() if chave not in CAMPOS_DA_EXTRACAO}


def _perfil_sem_a_extracao(perfil):
    marcos = perfil.get("classificationMilestones")
    if not isinstance(marcos, list):
        return perfil
    return {
        **perfil,
        "classificationMilestones": [
            {**marco, "drawMethod": sem_a_extracao(marco["drawMethod"])}
            if isinstance(marco, dict) and marco.get("drawMethod")
            else marco
            for marco in marcos
        ],
    }


def payload_do_conteudo(conteudo):
    """As cinco coleções que `replace_draft` aceita, já sem o que não se copia.

    O que sai daqui: os campos sem tela (`FR-008`), a identificação do Edital — que é entrada da
    criação, e não conteúdo a copiar (`FR-007`) —, as Seções geradas, o `status` do Evento, que
    descreve o que **aconteceu** e por isso reinicia (`FR-008a`), e, pela mesma razão, a extração
    de cada método do sorteio (116, FR-3715).
    """
    perfis = [
        _perfil_sem_a_extracao(
            {chave: valor for chave, valor in perfil.items() if chave not in CAMPOS_SEM_TELA}
        )
        for perfil in conteudo.get("profiles") or []
    ]
    return {
        "profiles": perfis,
        "schedule": [
            {**evento, "status": "PLANEJADO"} for evento in conteudo.get("schedule") or []
        ],
        "stages": list(conteudo.get("stages") or []),
        # Só as textuais: a gerada não carrega texto, e persistir o que é derivado criaria dois
        # endereços para o mesmo conteúdo normativo (006, FR-036).
        #
        # **E só o texto que alguém escreveu** (054, FR-983). A vazia não vira linha — ausência de
        # linha é a seção vazia, e a linha vazia seria a segunda grafia do mesmo fato, além de
        # marcar a etapa Conteúdo como concluída sem texto nenhum. E a redação padrão que o acervo
        # anterior à `054` publicou não é copiada: ela nunca foi escrita para aquele Edital, e
        # copiá-la a publicaria como norma deste, agora sem o aviso que a acusava.
        "sections": [
            {"key": secao["key"], "content": texto}
            for secao in conteudo.get("sections") or []
            if secoes_do_catalogo.e_textual(secao.get("key") or "")
            and (texto := secoes_do_catalogo.texto_redigido(secao.get("content")))
        ],
        "documentRequirements": list(conteudo.get("documentRequirements") or []),
        # O método do sorteio comum ao Edital (030, FR-429). **Copia-se, e não se remapeia**: os
        # nove campos dele são texto normativo e listas fechadas, e nenhum é identificador — a
        # Etapa de habilitação, que é o único campo do método que aponta para outra entidade, é do
        # marco e continua sendo tratada lá.
        #
        # **`{}` quando o Edital de origem não o declara**, e é o caso de todo Edital publicado
        # antes desta feature. Esquecer esta linha faria o Edital reaproveitado de um Edital de
        # sorteio nascer sem método comum, e os sete marcos que o referenciavam passariam a
        # referenciar nada — defeito silencioso, porque a gravação não confere o que a publicação
        # cobra (023, FR-010a).
        #
        # **E sem a extração** (116, FR-3715): o concurso e o instante dela não vêm.
        "drawMethod": sem_a_extracao(conteudo.get("drawMethod")) or {},
    }


def configuracao_da_inscricao(conteudo):
    """O teto, o Requerimento de Matrícula e a pergunta do município, nos nomes das colunas.

    **Fora de `payload_do_conteudo`** porque não viajam pelo rascunho: os dois são campos de raiz,
    que `replace_draft` não carrega e por isso preserva (015, FR-063; 029, `FR-368`). Até o A-10 da
    auditoria de 31/10 eles não eram copiados — a `023` os excluía por não terem tela, e a etapa
    Inscrição passou a desenhá-los depois —, e o Edital reaproveitado de um certame que pedia o
    Requerimento na convocação publicava sem exigi-lo: a convocada recebia 404.

    **A ausência viaja como ausência.** `null` no teto é sem limite, e `null` no Requerimento é que
    o Edital não o exige — copiar uma e outra é o que impede o destino de inventar exigência que a
    origem não fazia. Só converte; validar é da aplicação, com as regras dos comandos de cada campo.
    """
    requerimento = conteudo.get("matriculationRequest") or {}
    return {
        "max_inscricoes_por_candidato": conteudo.get("maxInscricoesPorCandidato"),
        "requerimento_momento": requerimento.get("moment") or "",
        "requerimento_declaracao": requerimento.get("declarationText") or "",
        # Se o certame pergunta onde o candidato mora (205, FR-10909). A origem anterior à pergunta
        # não a fazia, e copia "não": é o que ela publicou.
        "solicita_municipio": residencia.solicita(conteudo),
        # Onde a convocação é publicada (217). A origem anterior à pergunta copia "não declarado", e
        # a publicação do destino a cobra.
        "lugar_da_convocacao": conteudo.get("callVenue") or "",
        "endereco_da_convocacao": conteudo.get("callVenueAddress") or "",
    }
