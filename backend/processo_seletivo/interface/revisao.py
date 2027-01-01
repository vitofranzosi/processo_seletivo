"""A conferência do que será congelado na submissão, lida do próprio conteúdo canônico.

A `006` acrescentou Etapas, modalidades e Seções ao conteúdo publicado, e a tela de Revisão
continuou mostrando Perfis e Cronograma — porque cada coleção era um bloco escrito à mão no
template, e alguém precisava lembrar de acrescentar o próximo. Quem submetia declarava ter lido
metade do Edital.

Aqui a fonte é `edital_snapshot`, o mesmo conteúdo que a submissão congela. Uma coleção nova
aparece na Revisão porque está no snapshot, e não porque foi lembrada — o que faz a classe de
defeito desaparecer em vez de ser corrigida uma vez.

**A promessa valia só para a raiz, e o defeito voltou uma camada abaixo.** O guardião comparava as
listas de entidades da raiz, e o método comum do sorteio (um dicionário) e os marcos (uma coleção
dentro do Perfil) escaparam dele por construção: a Revisão congelava a Classificação inteira sem
mostrá-la, enquanto a prévia do PDF, na mesma tela, a imprimia. Por isso a declaração passou a ser
**campo a campo**, em `LIDOS` e `NAO_MOSTRADOS`, na grafia do contrato de mutabilidade — cuja
completude a `026` já guarda contra o snapshot. Campo novo sem destino aqui reprova no dia em que
nasce.

**Não é o snapshot cru na tela.** Cada coleção tem uma leitura curta, no vocabulário de quem
elabora; o que este módulo garante é que nenhuma delas fique de fora.
"""

import re
from datetime import datetime

from django.utils import timezone

from processo_seletivo.duvidas.domain import canal as canal_do_texto
from processo_seletivo.editais.domain import alcance as alcance_da_etapa
from processo_seletivo.editais.domain import (
    cadastro_de_reserva,
    grupos,
    nomes_do_sorteio,
    quadro,
    residencia,
)
from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.editais.domain import marcos as regras_do_marco
from processo_seletivo.editais.domain import secoes as catalogo
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.editais.domain.documentos import (
    denominacao_do_codigo,
    e_a_assinatura_do_responsavel,
)
from processo_seletivo.editais.domain.etapas import vinculos_do_resultado
from processo_seletivo.editais.domain.mutabilidade import RAIZ
from processo_seletivo.editais.domain.perfis import CAMPOS_DO_METODO
from processo_seletivo.interface import origens
from processo_seletivo.interface.forms import ZONA
from processo_seletivo.interface.origens import Rotulada
from processo_seletivo.interface.templatetags.interface_extras import contagem, plural, pontuacao
from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
    REDACAO_VIGENTE,
    criterio_com_a_ausencia,
    forma_de_atender_por_extenso,
    forma_de_convocacao_por_extenso,
    por_identificador,
)
from processo_seletivo.publicacoes.infrastructure import pdf

# **As frases do marco são as do documento, lidas do mesmo lugar.** Reescrevê-las aqui daria à
# conferência uma segunda grafia da regra — e é na primeira divergência entre as duas que quem
# submete confere uma coisa e publica outra. `divulgacao` já importa do PDF pela mesma razão.
from processo_seletivo.publicacoes.infrastructure.pdf import (
    FORMA_DA_ORDEM,
    NORMALIZACAO_DO_MARCO,
    SUPLENTES_SEM_CADASTRO,
    SUPLENTES_SEM_CADASTRO_3,
    TIPO_DO_FATO,
    _enumerar,
    _valor_do_campo_do_metodo,
    frase_da_continuacao,
    frase_da_forma_da_ordem,
    frase_da_habilitacao,
    frase_do_arredondamento,
    frase_do_empate,
    frase_do_recurso,
    frases_da_combinacao,
    frases_do_corte,
    sem_cadastro_de_reserva,
    tem_lista_reservada,
    teto_de_inscricoes,
)
from processo_seletivo.requerimentos.domain import nomes as nomes_do_requerimento
from processo_seletivo.resultados.domain import deliberacao as deliberacao_da_etapa
from processo_seletivo.resultados.domain import efeito as efeito_do_desfecho
from processo_seletivo.verificacao.domain import admissao as admissao_do_video

RESERVA = {"NONE": "não há", "LIMITED": "limitado", "UNLIMITED": "ilimitado"}

#: Onde as leituras acham o alcance dos gestos (051, FR-934). O snapshot chega a cada leitura por
#: `_cada`, e é ele que viaja; a chave vive numa cópia rasa feita em `blocos`, e nunca no conteúdo.
_ALCANCE = "__alcance_dos_gestos__"
# A redação do Edital já publicado, pelo mesmo caminho (227, FR-12915); sem ela, a vigente.
_REDACAO = "__redacao_do_documento__"


def _alcance_dos_gestos(snapshot):
    return (snapshot or {}).get(_ALCANCE) or {}


CARATER = (("eliminatory", "eliminatória"), ("classificatory", "classificatória"))


def _instante(valor):
    if not valor:
        return None
    return datetime.fromisoformat(str(valor)).astimezone(ZONA).strftime("%d/%m/%Y %H:%M")


def _perfil(perfil, snapshot):
    linhas = [
        # **O total e o quadro na mesma linha** (027, FR-326, UX-043). A Revisão dizia
        # "2 vaga(s) imediata(s)" e nunca mencionava o quadro: quem submetia lia o número que o
        # Edital publica sem ver o que a apuração usaria, e os dois podiam não ter relação alguma.
        # Ler os dois juntos é o que torna a divergência visível no único momento em que corrigi-la
        # ainda é barato — depois da publicação, a mesma informação custa uma Retificação.
        _vagas_e_quadro(perfil),
        # O texto curto da gestão, pela regra única (162, FR-6930): no limitado, o número vem do
        # corte do marco que convoca, e a Revisão o diz antes da publicação.
        Rotulada("Cadastro Reserva", cadastro_de_reserva.do_perfil(perfil).descricao_curta()),
    ]
    if perfil.get("locality"):
        linhas.append(Rotulada("Localidade", perfil["locality"]))
    # O que o documento imprime sobre a vaga e a conferência não lia. Impressos só quando
    # declarados, como no documento: ausência é "não declarou", e não um valor padrão.
    for rotulo, chave in (
        ("Descrição", "description"),
        ("Carga horária", "workload"),
        ("Remuneração", "compensation"),
        ("Atribuições", "duties"),
    ):
        if perfil.get(chave):
            linhas.append(Rotulada(rotulo, perfil[chave]))
    for requisito in perfil.get("requirements") or []:
        linhas.append(Rotulada("Requisito", requisito))
    for modalidade in perfil.get("competitionModalities") or []:
        regra = modalidade.get("normativeRule") or {}
        partes = [f"{modalidade.get('code', '')} — {modalidade.get('name', '')}"]
        if regra.get("percentage"):
            partes.append(f"{pontuacao(regra['percentage'])}%")
        if regra.get("foundation"):
            partes.append(regra["foundation"])
            if regra.get("version"):
                partes.append(f"versão {_versao(regra['version'])}")
        if regra.get("effectiveFrom"):
            # A data como foi declarada, sem conversão de fuso: vigência é dia, e levar
            # `2014-06-09T00:00Z` para o horário de Brasília a publicaria como 08/06.
            partes.append(f"vigente desde {_dia(regra['effectiveFrom'])}")
        # A descrição que só repete o nome não é informação: é o que o catálogo grava quando
        # ninguém escreveu outra, e imprimi-la dobraria a linha sem dizer nada.
        explicacao = alcance_da_etapa.explicacao_da_modalidade(modalidade)
        if explicacao:
            partes.append(explicacao)
        elif str(modalidade.get("id")) != str(perfil.get("generalCompetitionModalityId") or ""):
            # Não impede nada: o candidato verá só o nome da reserva (276).
            partes.append("sem explicação para o candidato")
        # O arredondamento da reserva, quando declarado (051, FR-933): é ele que decide quantas
        # vagas a sugestão do quadro propõe, e não se corrige depois de publicado.
        if regra.get("rounding"):
            partes.append(f"arredondamento: {quadro.em_palavras(regra['rounding'])}")
        gesto = origens.gesto_da_modalidade(_alcance_dos_gestos(snapshot), perfil, modalidade)
        linhas.append(
            origens.com_origem(
                Rotulada("Modalidade", " · ".join(partes)),
                origens.frase_do_gesto(gesto) if gesto else "",
            )
        )
    if perfil.get("competitionModalities"):
        linhas.append(Rotulada("Ampla concorrência", _ampla(perfil)))
    # O quadro de vagas, na ordem declarada e com a linha geral primeiro. Quem submete precisa ver
    # os números que vai congelar — e o quadro é o que separa o certame de existir como documento.
    denominacoes = {
        str(modalidade.get("id")): f"{modalidade.get('name', '')} ({modalidade.get('code', '')})"
        for modalidade in perfil.get("competitionModalities") or []
        if modalidade.get("id")
    }
    for linha in perfil.get("vacancyTable") or []:
        recorte = (
            denominacoes.get(str(linha.get("modalityId")), "modalidade desconhecida")
            if linha.get("modalityId")
            else "Ampla concorrência"
        )
        modalidade_da_linha = next(
            (
                item
                for item in perfil.get("competitionModalities") or []
                if str(item.get("id")) == str(linha.get("modalityId"))
            ),
            None,
        )
        linhas.append(
            origens.com_origem(
                Rotulada(
                    "Quadro",
                    f"{recorte} — {contagem(linha.get('immediateVacancies', 0), 'vaga,vagas')}",
                ),
                origens.da_linha_do_quadro(
                    linha.get("immediateVacancies"), modalidade_da_linha, perfil
                )
                if modalidade_da_linha
                else "",
            )
        )
    sem_linha = _listas_sem_linha(perfil, denominacoes)
    if sem_linha:
        # Dito aqui, e não só na lista de pendências: quem lê o bloco do Perfil precisa ver, ao
        # lado dos números, qual recorte fica sem quantidade — e não descobrir na etapa seguinte
        # que uma das listas que ele declarou não terá o que apurar (FR-326).
        linhas.append(
            Rotulada(
                "Sem linha no quadro",
                ", ".join(sem_linha)
                + " — a ocupação e a convocação não terão quantidade a apurar "
                + plural(len(sem_linha), "nesse recorte,nesses recortes")
                + ".",
            )
        )
    # A reversão e a forma de comunicar a convocação: duas das declarações que mais pesam na
    # operação, e que depois da publicação só se corrigem por Retificação. A reversão só é dita
    # onde há lista reservada que pudesse reverter — num Perfil só de ampla, "não reverte" seria
    # resposta a uma pergunta que o Perfil não coloca.
    # A sequência de convocação (184, FR-8629): dita por extenso, posição a posição, porque depois
    # de publicada ela decide a lista de cada vaga que surgir.
    sequencia = perfil.get("convocationSequence")
    if isinstance(sequencia, dict):
        linhas.append(Rotulada(ROTULO_DA_SEQUENCIA, frase_da_sequencia(perfil, sequencia)))
    especie = (perfil.get("vacancyReversion") or {}).get("kind")
    if especie or set(denominacoes) - {str(perfil.get("generalCompetitionModalityId"))}:
        gesto = origens.gesto_do_campo(_alcance_dos_gestos(snapshot), perfil, "vacancyReversion")
        reversao = REVERSAO.get(especie, especie or "não")
        if especie and quadro.sem_vaga_imediata(perfil):
            # O documento não a imprime sem vaga imediata (067, ED-12, UX-192): dito aqui, quem
            # submete sabe que a declaração continua no conteúdo e fica fora do ato.
            reversao = f"{reversao} — não sai no documento: o Perfil não tem vaga imediata"
        linhas.append(
            origens.com_origem(
                Rotulada(
                    "Reverter vaga reservada não preenchida para a ampla concorrência", reversao
                ),
                origens.frase_do_gesto(gesto) if gesto else "",
            )
        )
    # A ausência é dita, e não omitida: a `019` recusa convocar quem não declarou a forma, e é
    # aqui que quem submete ainda pode declará-la sem Retificação.
    gesto = origens.gesto_do_campo(_alcance_dos_gestos(snapshot), perfil, "callForm")
    linhas.append(
        origens.com_origem(
            Rotulada(
                "Como a convocação é comunicada",
                forma_de_convocacao_por_extenso(perfil.get("callForm")),
            ),
            origens.frase_do_gesto(gesto)
            if gesto
            else origens.da_forma_de_convocacao(perfil, (snapshot or {}).get("profiles") or []),
        )
    )
    gesto = origens.gesto_do_campo(_alcance_dos_gestos(snapshot), perfil, "callAttendance")
    linhas.append(
        origens.com_origem(
            Rotulada(
                "Como a pessoa convocada atende",
                forma_de_atender_por_extenso(perfil.get("callAttendance")),
            ),
            origens.frase_do_gesto(gesto)
            if gesto
            else origens.da_forma_de_convocacao(
                perfil, (snapshot or {}).get("profiles") or [], "callAttendance"
            ),
        )
    )
    # Os fatos, com o código: é por ele que os critérios de desempate os alcançam, e é ele que
    # identifica o mesmo fato em dois Perfis.
    for fato in perfil.get("declaredFacts") or []:
        tipo = TIPO_DO_FATO.get(fato.get("type"), fato.get("type") or "")
        linhas.append(
            Rotulada(
                "Fato exigido do candidato",
                f"{fato.get('label') or fato.get('code', '')} "
                f"({tipo}, código {fato.get('code', '')})",
            )
        )
    return {"titulo": f"{perfil.get('code', '')} — {perfil.get('name', '')}", "linhas": linhas}


# A reversão na grafia das opções da composição, e não a do documento: a do documento é frase
# normativa inteira, e a conferência lê o que foi escolhido.
REVERSAO = {
    "ON_EXHAUSTION": "só quando a lista reservada esgota",
    "ON_BALANCE": "a quantidade que ficou sem preencher",
}


ROTULO_DA_SEQUENCIA = "Sequência de convocação das vagas que surgirem depois da publicação"


def frase_da_sequencia(perfil, sequencia):
    """A sequência por extenso: «1ª ampla concorrência; 2ª PcD; …; depois da 5ª, recomeça.»"""
    nomes_ = {
        str(m.get("id")): m.get("name") or m.get("code") or ""
        for m in perfil.get("competitionModalities") or []
        if isinstance(m, dict)
    }
    posicoes = sequencia.get("positions") or []
    partes = [
        f"{numero}ª {'ampla concorrência' if p is None else nomes_.get(str(p), str(p))}"
        for numero, p in enumerate(posicoes, start=1)
    ]
    fim = {"RESTART": "recomeça da primeira", "END": "encerra"}.get(
        sequencia.get("endRule"), "sem regra de fim declarada"
    )
    return "; ".join(partes) + f". Depois da {len(posicoes)}ª posição, {fim}."


#: Os rótulos dos dois valores do Perfil que o controle do Edital aplica (051, FR-926) — os mesmos
#: com que `_perfil` os lê, para que a prévia e a conferência digam a mesma coisa.
ROTULO_DO_CAMPO_DO_PERFIL = {
    "callForm": "Como a convocação é comunicada",
    "callAttendance": "Como a pessoa convocada atende",
    "callAttendanceEventId": "Evento em que se atende a convocação",
    "vacancyReversion": "Reverter vaga reservada não preenchida para a ampla concorrência",
}


def arredondamento_da_reserva(rounding):
    """O arredondamento da regra normativa em palavras (051, FR-933)."""
    return quadro.em_palavras(rounding)


def _versao(valor):
    """A versão da norma, em dd/mm/aaaa quando ela é uma data (057, FR-1058).

    A versão é texto livre de quem declara a norma: "2014-06-09" é a forma que o catálogo grava, mas
    nada impede "2ª edição". Só a data reconhecível muda de grafia; o resto sai como está.
    """
    texto = str(valor)
    return _dia(texto) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto) else texto


def _dia(valor):
    try:
        return datetime.fromisoformat(str(valor)).strftime("%d/%m/%Y")
    except ValueError:
        return str(valor)


def _ampla(perfil):
    """Qual Modalidade é a ampla concorrência, com as palavras da composição (014, D-014)."""
    ampla = str(perfil.get("generalCompetitionModalityId") or "")
    for modalidade in perfil.get("competitionModalities") or []:
        if ampla and str(modalidade.get("id")) == ampla:
            return f"{modalidade.get('code', '')} — {modalidade.get('name', '')}"
    return "nenhuma Modalidade — a ampla concorrência é só a linha geral do quadro"


def _vagas_e_quadro(perfil):
    """O que o Edital publica e o que o quadro reparte, lado a lado (027, FR-326)."""
    publicadas = contagem(perfil.get("immediateVacancies", 0), "vaga imediata,vagas imediatas")
    linhas = [
        linha
        for linha in perfil.get("vacancyTable") or []
        if isinstance(linha, dict) and isinstance(linha.get("immediateVacancies"), int)
    ]
    if not linhas:
        # Acervo: publicado antes de o quadro existir. Ausência é "não declarou", e nunca zero — a
        # frase diz o que falta em vez de inventar um número que o Edital não tem.
        return f"{publicadas} · o quadro de vagas não é declarado"
    soma = sum(linha["immediateVacancies"] for linha in linhas)
    return f"{publicadas} · o quadro reparte {soma}"


def _listas_sem_linha(perfil, denominacoes):
    """As listas reservadas que o quadro não cobre, pelo nome com que a tela as mostra."""
    ampla = perfil.get("generalCompetitionModalityId")
    ampla = str(ampla) if ampla else None
    com_linha = {
        str(linha.get("modalityId"))
        for linha in perfil.get("vacancyTable") or []
        if isinstance(linha, dict) and linha.get("modalityId")
    }
    return sorted(
        nome
        for identidade, nome in denominacoes.items()
        if identidade != ampla and identidade not in com_linha
    )


def _evento(evento, _snapshot):
    periodo = _instante(evento.get("startAt")) or "—"
    if evento.get("endAt"):
        periodo += f" · Término: {_instante(evento['endAt'])}"
    linhas = [evento.get("description", ""), Rotulada("Início", periodo)]
    if evento.get("location"):
        linhas.append(Rotulada("Onde acontece", evento["location"]))
    # Decidido na etapa Inscrição, e dito aqui porque é propriedade do Evento no que se congela:
    # é por ela que o portal abre e fecha as inscrições.
    if evento.get("isRegistrationPeriod"):
        linhas.append("É o período de inscrições deste Edital")
    # Quem homologa confere o documento (144, D-009, FR-5110): o Evento que não sai na tabela do
    # PDF precisa dizê-lo aqui, ou a conferência aprovaria uma tabela que ela não mostrou.
    if evento.get("shownInPdf") is False:
        linhas.append(NAO_SAI_NO_PDF)
    return {
        "titulo": f"{evento.get('order', '')}. {evento.get('type', '')}",
        "linhas": linhas,
    }


def _etapa(etapa, snapshot):
    caracteres = [rotulo for chave, rotulo in CARATER if etapa.get(chave)]
    linhas = [
        origens.com_origem(
            Rotulada("Caráter", " e ".join(caracteres) if caracteres else "não informado"),
            origens.da_etapa(etapa),
        )
    ]
    if etapa.get("weight") is not None:
        linhas.append(Rotulada("Peso", pontuacao(etapa["weight"])))
    if etapa.get("minimumScore") is not None:
        linhas.append(Rotulada("Nota mínima", pontuacao(etapa["minimumScore"])))
    # O incremento da `012`. Estavam no formulário e no documento publicado, e faltavam
    # justamente aqui — na tela cuja pergunta é "o que será congelado". Quem submetia congelava
    # dois campos que a conferência não mostrava, e a pontuação máxima é o teto contra o qual
    # cada avaliação da Etapa é validada depois. Impressos só quando declarados, como no
    # documento: ausência é "o Edital não declarou", e não "declarou o padrão".
    if etapa.get("maximumScore") is not None:
        linhas.append(Rotulada("Pontuação máxima", pontuacao(etapa["maximumScore"])))
    # A forma, e os rótulos só onde eles existem: quem revisa precisa ver que esta Etapa não pontua
    # antes de submeter, e não descobrir isso no documento publicado (D-008).
    if etapa.get("forma") == "DECISORIA":
        favoravel = etapa.get("rotuloFavoravel") or "—"
        desfavoravel = etapa.get("rotuloDesfavoravel") or "—"
        linhas.append(Rotulada("Conclusão", f"decisão, sem nota ({favoravel} / {desfavoravel})"))
    else:
        linhas.append(Rotulada("Conclusão", "com pontuação"))
    if etapa.get("evaluationsPerRegistration") is not None:
        linhas.append(Rotulada("Avaliações por inscrição", etapa["evaluationsPerRegistration"]))
    # O alcance (163, FR-6984), com as palavras do documento, e só quando ele restringe: a Etapa
    # para todas não ganha linha, como não ganha frase no documento (D-008).
    if frase := alcance_da_etapa.frase_do_alcance(snapshot, etapa):
        linhas.append(Rotulada("Alcance", frase))
    # O efeito do desfecho (164, FR-7023), com as palavras do documento, só onde é declarado.
    if frase := efeito_do_desfecho.frase_do_efeito(etapa):
        linhas.append(Rotulada("Efeito", frase))
    # A regra de deliberação (165, FR-7075), com as palavras do documento, só onde é declarada.
    if frase := deliberacao_da_etapa.frase_da_regra(etapa):
        linhas.append(Rotulada("Deliberação", frase))
    # A admissão do vídeo (166, FR-7106), com as palavras do documento, só onde é declarada.
    if frase := admissao_do_video.frase(etapa):
        linhas.append(Rotulada("Vídeo", frase))
    # A publicação própria (185, FR-8701): a declaração e os Eventos que o GPS vinculou à Etapa.
    if etapa.get("ownResultPublication") is True:
        linhas.append(Rotulada("Resultado", "A etapa terá publicação própria de resultado."))
        linhas.extend(
            Rotulada(rotulo, evento) for rotulo, evento in vinculos_do_resultado(etapa, snapshot)
        )
    # A comprovação do grupo (204, FR-10830), só na Etapa indicada.
    if etapa.get(grupos.CHAVE_DA_ETAPA) is True:
        linhas.append(Rotulada("Grupo de prioridade", "é nesta Etapa que o grupo se comprova"))
    vinculado = next(
        (
            evento
            for evento in (snapshot.get("schedule") or [])
            if evento.get("id") == etapa.get("scheduleEventId")
        ),
        None,
    )
    if vinculado:
        linhas.append(
            Rotulada(
                f"Datas do Evento “{vinculado.get('type', '')}”",
                _instante(vinculado.get("startAt")),
            )
        )
    linhas.extend(_barema(etapa, snapshot))
    return {"titulo": f"{etapa.get('order', '')}. {etapa.get('name', '')}", "linhas": linhas}


def _barema(etapa, snapshot):
    """O barema da Etapa, uma linha por critério e a soma (146, FR-5211).

    Quem homologa confere a ficha que o PDF imprimirá, e por isso as linhas vêm da mesma leitura da
    tabela do documento (`pdf.linhas_do_barema`): o título com a exigência, como se pontua, o teto
    e o documento que comprova. A soma é dita como o que ela é — a pontuação máxima da Etapa.
    """
    lido = pdf.linhas_do_barema(etapa, snapshot)
    if lido is None:
        return []
    criterios, total = lido
    linhas = [
        Rotulada(
            "Barema",
            f"{contagem(len(criterios), 'critério,critérios')}, somando {total} — a pontuação "
            "máxima da Etapa",
        )
    ]
    for posicao, (titulo, pontos, maxima, comprovacao) in enumerate(criterios, 1):
        partes = [titulo, pontos or f"de 0 a {maxima}", f"máxima {maxima}"]
        partes.append(f"comprova: {comprovacao}" if comprovacao != "—" else "sem documento ligado")
        linhas.append(Rotulada(f"Critério {posicao}", " · ".join(partes)))
    return linhas


def _nomes_do_alcance(snapshot):
    """Perfis e modalidades por identificador — o alcance é publicado por `id`, e lido por nome."""
    perfis, modalidades = {}, {}
    for perfil in snapshot.get("profiles") or []:
        perfis[perfil.get("id")] = perfil.get("name") or perfil.get("code", "")
        for modalidade in perfil.get("competitionModalities") or []:
            modalidades[modalidade.get("id")] = modalidade.get("name") or modalidade.get("code", "")
    return perfis, modalidades


def _alcance(documento, snapshot):
    """A quem o documento se aplica, nas cinco formas que a ausência dos campos produz (044).

    É a informação mais fácil de ler errado do bloco: um laudo exigido só de uma modalidade parece
    exigido de todo mundo quando a lista não diz de quem é. O documento publicado já resolve isso
    agrupando as alíneas por destinatário; aqui a mesma frase vem por item, porque a conferência é
    lista de itens e não tem grupos.
    """
    perfil_id, modalidade_id = documento.get("profileId"), documento.get("modalityId")
    if documento.get("modalityCode"):
        # A mesma frase do documento publicado (044, R-008), para a conferência dizer o que ele diz.
        denominacao = denominacao_do_codigo(snapshot, documento["modalityCode"])
        return f"candidatos concorrentes na modalidade {denominacao}, em todos os Perfis"
    if perfil_id is None and modalidade_id is None:
        return "todos os candidatos"
    perfis, modalidades = _nomes_do_alcance(snapshot)
    if modalidade_id is None:
        return f"candidatos ao perfil {perfis.get(perfil_id, '')}"
    if perfil_id is None:
        return f"candidatos concorrentes na modalidade {modalidades.get(modalidade_id, '')}"
    return (
        f"candidatos ao perfil {perfis.get(perfil_id, '')} concorrentes na modalidade "
        f"{modalidades.get(modalidade_id, '')}"
    )


def _nome_do_aproveitado(documento, snapshot):
    """O nome do documento da inscrição que atende este, da convocação, ou vazio (115, FR-3566)."""
    alvo = documento.get("reusesRequirementId")
    if not alvo:
        return ""
    for outro in snapshot.get("documentRequirements") or []:
        if str(outro.get("id")) == str(alvo):
            return outro.get("name", "")
    return ""


def _documento(documento, snapshot):
    linhas = [
        Rotulada("Exigência", "obrigatória" if documento.get("required", True) else "facultativa"),
        Rotulada("Aplica-se a", _alcance(documento, snapshot)),
        # Quando é pedido (115) não é mais linha do item: é o bloco em que ele está (132, FR-4503).
    ]
    # A condição de exigência (131, FR-4454): quem homologa vê o caso em que o obrigatório da
    # convocação se exige, com o texto que o PDF vai imprimir.
    if documento.get("requiredWhen"):
        linhas.append(Rotulada("Exigido somente quando", documento["requiredWhen"]))
    aproveitado = _nome_do_aproveitado(documento, snapshot)
    if aproveitado:
        linhas.append(Rotulada("Atendido por", f"{aproveitado}, se enviado na inscrição"))
    if documento.get("instructions"):
        linhas.append(Rotulada("Instruções", documento["instructions"]))
    finalidade = {
        "PHOTO_ID": "documento oficial com foto",
        "PHOTO_ID_WITH_CPF": "documento oficial com foto e CPF",
        "CPF_PROOF": "comprovante de situação cadastral do CPF",
    }.get(documento.get("identityEvidenceKind"))
    if finalidade:
        linhas.append(Rotulada("Finalidade de identificação", finalidade))
    if e_a_assinatura_do_responsavel(documento):
        # O que o modelo trouxe e nenhuma pergunta mostra, a revisão diz (242, FR-14457).
        linhas.append(
            Rotulada(
                "Assinatura do responsável",
                "pedida só a quem tem menos de 18 anos; o aceite espera por ela",
            )
        )
    return {
        "titulo": f"{documento.get('order', '')}. {documento.get('name', '')}",
        "linhas": linhas,
    }


def _secao(secao, numeros, no_corpo=None, snapshot=None):
    if secao.get("type") == catalogo.GERADA:
        origem = {
            "profiles": "Perfis",
            "schedule": "Cronograma",
            "stages": "Etapas",
            "documentRequirements": "Documentos Exigidos",
            # A conferência de quem homologa lia "Composta a partir de attachments". O anexo é a
            # única coleção do catálogo que não tinha nome em português aqui.
            "attachments": "Anexos",
        }
        nome_da_origem = origem.get(secao.get("source"), secao.get("source"))
        detalhe = f"Composta a partir de {nome_da_origem}."
        # A gerada que não sai diz **por quê**: a coleção de origem está vazia. "Vazia" sozinho
        # não distingue texto a transcrever de dado a cadastrar, e é essa a pergunta de quem
        # homologa diante da seção que falta (code review do PR 233).
        vazia = f"Nada cadastrado em {nome_da_origem} — não sai no documento."
        # **Cadastrado e oculto não é "nada cadastrado"** (144, FR-5110): com todos os Eventos
        # ocultos do PDF a seção também não sai, e dizer que não há Evento mandaria quem homologa
        # pedir um Cronograma que existe.
        if secao.get("source") == "schedule" and (snapshot or {}).get("schedule"):
            vazia = "Nenhum Evento do Cronograma sai no PDF — não sai no documento."
    else:
        detalhe = secao.get("content", "")
        vazia = "Vazia — não sai no documento."
    # **O número é o do documento** (054, FR-985), e não a ordem do catálogo: com 22 seções e as
    # textuais vazias, a ordem diria "16" onde o documento imprime "9", e quem homologa confere a
    # prévia contra o original pela numeração (E10 = B).
    numero = numeros.get(secao.get("key"))
    titulo = str(secao.get("title", ""))
    if numero is None:
        return {"titulo": titulo, "linhas": [vazia]}
    if numero == 0:
        return {"titulo": f"{titulo} (preâmbulo, sem número)", "linhas": [detalhe]}
    # O membro sozinho na seção sai como o corpo dela, sem subtítulo (069): "3. Público-alvo"
    # nomearia um título que o documento não imprime.
    if secao.get("key") in (no_corpo or {}):
        rotulo = no_corpo[secao["key"]]
        return {"titulo": f"{titulo} — sai como o texto de {rotulo}", "linhas": [detalhe]}
    # A subseção da apresentação por perguntas sai como "3.1 Público-alvo", sem o ponto (069).
    if "." in str(numero):
        return {"titulo": f"{numero} {titulo}", "linhas": [detalhe]}
    return {"titulo": f"{numero}. {titulo}", "linhas": [detalhe]}


def _anexo(anexo, snapshot):
    """O Anexo na conferência, **com o caminho para abrir os bytes** (020, FR-018).

    Conferir bytes que não se pode abrir não é conferir: quem homologa precisa ver o formulário que
    o Edital vai publicar, e não a linha que diz que ele existe. O identificador viaja para que o
    template monte o endereço do rascunho, que não é público.

    A linha nomeia os requisitos que apontam este Anexo como modelo. Sem ela, a tela mostraria duas
    listas sem relação — os anexos de um lado, os documentos exigidos do outro — e quem homologa
    teria de cruzá-las de cabeça.
    """
    identidade = str(anexo.get("id", ""))
    modelos = [
        documento.get("name", "")
        for documento in snapshot.get("documentRequirements") or []
        if str(documento.get("attachmentId") or "") == identidade
    ]
    return {
        "titulo": anexo.get("label") or "sem rótulo",
        "linhas": [
            Rotulada("modelo de", ", ".join(modelos))
            if modelos
            else "não é modelo de nenhum requisito",
        ],
        "anexo_id": identidade,
    }


def _leitura_do_marco(marco, perfil, snapshot):
    """Os pares `(rótulo, valor)` que um marco declara, na ordem em que o documento os imprime.

    **A frase é a do documento** (`frases_da_combinacao`, `frases_do_corte`, `frase_do_recurso`,
    `frase_da_continuacao`, `frase_da_habilitacao`): é a mesma regra, e duas redações dela seriam
    duas normas (FR-1364). Desde a `069` o valor é a frase da redação 2, a que o documento composto
    deste rascunho vai imprimir; o rótulo continua o do campo, que é a palavra da equipe (R-004).
    O empate, a continuação e a habilitação tinham aqui redação própria enquanto o documento os
    calava; o documento passou a imprimi-los, e as frases moram lá. O que a conferência ainda
    acrescenta é a falta dita como falta — o recurso que o marco ainda não respondeu (209,
    FR-11309) — e a Etapa que o corte alimenta quando não há nenhuma, que o documento cala de
    propósito e quem submete precisa ver.

    **Sem a denominação e sem o código**, que viajam à parte: os dois nascem do Perfil (030,
    FR-420), e deixá-los aqui faria dois marcos com a mesma regra parecerem diferentes só porque
    moram em Perfis diferentes — que é justamente o que o agrupamento existe para não fazer.
    """
    etapas = por_identificador(snapshot.get("stages"))
    fatos = por_identificador(perfil.get("declaredFacts"))
    # A mesma pergunta que a tela e a validação fazem, com o método comum resolvido: um marco que
    # referencia o método do Edital sorteia, e quem lesse só a chave dele diria que não.
    sorteia = regras_do_marco.marco_ordena_por_sorteio(
        snapshot, perfil_id=perfil.get("id"), marco_id=marco.get("id")
    )
    pares = []
    # A prioridade por grupo (204, FR-10811): dita com "não" também, no Edital que tem grupos — é a
    # escolha que muda quem é chamado, e o silêncio não a distinguiria de um esquecimento.
    if grupos.tem_grupos(snapshot):
        pares.append(
            (
                "Prioridade por grupo",
                f"sim: {grupos.descrever_ordem(snapshot)}, nesta ordem, antes da pontuação"
                if grupos.prioriza(marco)
                else "não: este marco ordena só pela pontuação",
            )
        )
    if FORMA_DA_ORDEM.get(marco.get("orderProduction")):
        # Sob sorteio o documento não tem frase para a forma (C2): ela é o título do bloco. Aqui
        # o par continua, com o valor do campo.
        pares.append(("Ordem", frase_da_forma_da_ordem(marco) or "por sorteio"))
    if not sorteia:
        # Sob sorteio a combinação não é impressa, e pela razão do documento (032, FR-468): a
        # ordem não vem de nota, e mostrá-la afirmaria um método que o marco não usa. A frase é a
        # do documento, com a Etapa que não pontua (C6 a C10); a normalização continua no par
        # dela, com o valor do campo — "nenhuma" diz à equipe o que o documento cala.
        normalizada = "Depois, o resultado é dividido pela soma dos pesos."
        combinacao = " ".join(
            frase for frase in frases_da_combinacao(marco, etapas) if frase != normalizada
        )
        if not combinacao and marco.get("stages"):
            # O rascunho com Etapas escolhidas e operação ainda não declarada: o documento cala a
            # conta, mas "nenhuma Etapa" contradiria a escolha que a pendência manda completar.
            nomes = [
                (etapas.get(str(identificador)) or {}).get("name") or "Etapa não identificada"
                for identificador in marco["stages"]
            ]
            combinacao = f"operação não declarada, sobre {_enumerar(nomes)}"
        pares.append(("Combinação", combinacao or "nenhuma Etapa enumerada"))
        if NORMALIZACAO_DO_MARCO.get(marco.get("normalization")):
            pares.append(("Normalização", NORMALIZACAO_DO_MARCO[marco["normalization"]]))
    # O arredondamento e o empate seguem a forma **declarada**, que é a do documento (067, D-004):
    # a Revisão mostra o que o documento vai imprimir. A combinação e o bloco do sorteio continuam
    # pela forma resolvida, como antes.
    declara_sorteio = regras_do_marco.declara_sorteio(marco)
    if not declara_sorteio and (arredondamento := frase_do_arredondamento(marco)):
        pares.append(
            (
                "Arredondamento",
                origens.com_origem(arredondamento, origens.do_arredondamento_do_marco(marco)),
            )
        )
    if sorteia:
        pares.append(("Sorteio", _qual_sorteio(snapshot, marco)))
        proprio = marco.get("drawMethod") or {}
        # Só o método **próprio**: o comum já está no alto do bloco, uma vez. E só com ele
        # declarado — o instante vazio sai do PDF como "—", que é verdadeiro e passaria pelo
        # filtro, imprimindo "Quando: —" em todo marco que referencia o comum.
        if proprio:
            pares.extend(
                (
                    f"Sorteio — {nomes_do_sorteio.nome(campo)}",
                    _com_origem_do_metodo(campo, valor, proprio, snapshot),
                )
                for campo, _ in CAMPOS_DO_METODO
                if (valor := _valor_do_campo_do_metodo(campo, proprio))
            )
            pares.append((f"Sorteio — {PARA_CONGELAR}", _janela_para_congelar(proprio, snapshot)))
        pares.append(
            (
                nomes_do_sorteio.nome("qualifyingStageId"),
                frase_da_habilitacao(snapshot, perfil, marco, etapas)
                or "Etapa declarada que não existe neste Edital",
            )
        )
    # "deste marco" no lugar do nome (067, D-012): a denominação está na linha de cima, e com o nome
    # na frase cada Perfil seria um grupo — o que a nota abaixo, sobre a denominação, já recusa.
    # **"Falta responder", e não "nada declarado"** (209, FR-11309): calar deixou de ser resposta,
    # e a linha que o dizia como se fosse lia-se como estado legítimo na tela de quem submete.
    pares.append(("Recurso", frase_do_recurso(marco, objeto="deste marco") or RECURSO_A_RESPONDER))
    regra = marco.get("cutRule")
    if isinstance(regra, dict):
        redacao = snapshot.get(_REDACAO) or REDACAO_VIGENTE
        # A unidade do corte, como o documento a imprime (K1 a K10): o corte, o empate, os suplentes
        # e a continuação. A regra sem alvo não publica, e a pendência o diz; aqui a linha não sai
        # vazia.
        unidade = frases_do_corte(
            marco,
            etapas,
            sem_cadastro=sem_cadastro_de_reserva(snapshot),
            com_reservadas=tem_lista_reservada(snapshot, perfil),
            perfil=perfil,
            redacao=redacao,
        )
        pares.append(
            (
                "Corte",
                origens.com_origem(
                    unidade[0] if unidade else "declarado sem alvo", origens.do_corte(regra)
                ),
            )
        )
        # Logo depois do corte, e sem par quando não declarados: "esse total" é o que ele acabou
        # de dizer, e a ausência impede a publicação (FR-182, FR-226); a pendência da etapa a
        # nomeia. Declarado, o empate é sempre a segunda frase da unidade; sem alvo não há unidade,
        # e a frase sai sem o número.
        if not declara_sorteio and (empate := frase_do_empate(regra, redacao=redacao)):
            pares.append(("Empate no corte", unidade[1] if unidade else empate))
        for frase in (SUPLENTES_SEM_CADASTRO, SUPLENTES_SEM_CADASTRO_3):
            if frase in unidade:
                pares.append(("Suplentes", frase))
        if continuacao := frase_da_continuacao(marco, redacao=redacao):
            pares.append(("Continuação", continuacao))
        if regra.get("governedStage") == "NONE":
            pares.append(("Etapa que o corte alimenta", "nenhuma"))
    else:
        pares.append(("Corte", "este marco não corta"))
    criterios = sorted(marco.get("tiebreakers") or [], key=lambda item: item.get("order") or 0)
    pares.extend(
        (f"Desempate, {indice}º", criterio_com_a_ausencia(criterio, etapas, fatos))
        for indice, criterio in enumerate(criterios, start=1)
    )
    return tuple(pares)


#: O tempo que a comissão terá, dito antes de publicar (207, FR-11123). Não é campo do Edital.
PARA_CONGELAR = "Tempo para congelar a relação"
# O que a linha do recurso diz do marco que ainda não respondeu (209, FR-11309).
RECURSO_A_RESPONDER = "falta responder se cabe recurso — o Edital não publica sem a resposta"


def _janela_para_congelar(metodo, snapshot):
    from processo_seletivo.editais.domain.validation import fim_das_inscricoes
    from processo_seletivo.interface.leitura_do_sorteio import janela

    texto, sem_janela = janela(metodo, fim_das_inscricoes(snapshot, timezone.now()))
    return texto or sem_janela


def _qual_sorteio(snapshot, marco):
    """Qual sorteio ordena o marco, pelos nomes da tela (207). O documento o diz com os dele."""
    proprio, comum = marco.get("drawMethod"), (snapshot or {}).get("drawMethod")
    if not proprio:
        return "o deste Edital" if comum else "não declarado"
    if comum and any(proprio.get(campo) != comum.get(campo) for campo, _ in CAMPOS_DO_METODO):
        return "próprio deste marco, diferente do deste Edital"
    return "próprio deste marco"


def _com_origem_do_metodo(campo, valor, metodo, snapshot):
    """O campo do método com a origem, quando ela é derivada: o Evento, ou a frase da regra."""
    if campo == "occurrenceAt":
        return origens.com_origem(
            valor, origens.do_instante(metodo.get("occurrenceAt"), (snapshot or {}).get("schedule"))
        )
    if campo in ("normalization", "substitutionRule"):
        return origens.com_origem(valor, origens.da_prosa(metodo.get(campo)))
    return valor


def _quem(codigos):
    if len(codigos) == 1:
        return f"Perfil {codigos[0]}"
    return f"{len(codigos)} Perfis: {_enumerar(codigos)}"


def _denominacao(grupo):
    """A denominação do grupo, dita uma vez quando ela é a mesma, ou quando segue a derivada.

    A derivada (030, FR-420) repete o nome do Perfil — "Classificação final — Professor de
    Matemática" —, e listá-la Perfil a Perfil devolveria à tela o muro que o agrupamento tirou.
    """
    nomes = [nome for _, nome, _ in grupo["membros"]]
    if len(set(nomes)) == 1:
        return nomes[0] or "—"
    if all(nome == derivada for _, nome, derivada in grupo["membros"]):
        return "Classificação final — o nome de cada Perfil"
    return "; ".join(f"{codigo}: {nome or '—'}" for codigo, nome, _ in grupo["membros"])


def _marcos_agrupados(snapshot):
    """Os marcos, agrupados pelo que declaram — e o que diverge, dito como divergência.

    **Por que agrupar.** Num Edital de 16 Perfis são 16 marcos, e em quase todos a regra é a mesma:
    ler 16 vezes o mesmo corte não é conferir, é procurar a diferença a olho. O agrupamento faz o
    que a Revisão já faz com Evento e Etapa, que são do Edital e aparecem uma vez: o que é igual
    aparece uma vez, com os Perfis a que se aplica.

    **O que diverge é nomeado, e não só separado.** O grupo mais numeroso de cada posição é a
    referência; cada outro diz em que rótulos difere dela. Um grupo à parte, sem essa linha,
    mandaria quem confere comparar duas listas de dez linhas para achar a única que mudou.

    **Por posição, e não pelo Edital inteiro.** Um Perfil com dois marcos — o que corta para a
    entrevista e o que classifica ao final — tem dois marcos que não se comparam entre si; o
    primeiro de um Perfil se compara com o primeiro dos outros.
    """
    grupos = {}
    for perfil in snapshot.get("profiles") or []:
        _, derivada = regras_do_marco.identidade_derivada(
            codigo_do_perfil=perfil.get("code"), nome_do_perfil=perfil.get("name")
        )
        for posicao, marco in enumerate(perfil.get("classificationMilestones") or []):
            pares = _leitura_do_marco(marco, perfil, snapshot)
            grupo = grupos.setdefault(
                (posicao, pares), {"posicao": posicao, "pares": pares, "membros": []}
            )
            grupo["membros"].append((perfil.get("code", ""), marco.get("name", ""), derivada))
            gesto = origens.gesto_do_marco(_alcance_dos_gestos(snapshot), perfil)
            if gesto is not None:
                grupo.setdefault("gestos", {}).setdefault(gesto.pk, (gesto, []))[1].append(
                    perfil.get("code", "")
                )
    varios = any(grupo["posicao"] for grupo in grupos.values())
    itens = []
    for posicao in sorted({grupo["posicao"] for grupo in grupos.values()}):
        da_posicao = [grupo for grupo in grupos.values() if grupo["posicao"] == posicao]
        # `sorted` é estável: no empate de tamanho, vale a ordem dos Perfis.
        da_posicao.sort(key=lambda grupo: -len(grupo["membros"]))
        referencia = da_posicao[0]
        for grupo in da_posicao:
            codigos = [codigo for codigo, _, _ in grupo["membros"]]
            titulo = _quem(codigos)
            if varios:
                titulo = f"{posicao + 1}º marco — {titulo}"
            item = {
                "titulo": titulo,
                "linhas": [Rotulada("Denominação", _denominacao(grupo))]
                + [Rotulada(rotulo, valor) for rotulo, valor in grupo["pares"]]
                # A origem do materializado (051, FR-934, FR-935): quem o gesto alcançou e ainda
                # tem o valor que ele gravou. O que foi editado depois não aparece aqui.
                + [
                    Rotulada("Origem", f"{_enumerar(codigos)} — {origens.frase_do_gesto(gesto)}")
                    for gesto, codigos in (grupo.get("gestos") or {}).values()
                ],
            }
            if grupo is not referencia:
                diferentes = _divergencias(grupo["pares"], referencia["pares"])
                quantos = len(referencia["membros"])
                de_quem = (
                    f"do marco de {quantos} Perfis"
                    if quantos > 1
                    else f"do marco do Perfil {referencia['membros'][0][0]}"
                )
                item["diverge"] = f"Diverge {de_quem} em: {_enumerar(diferentes)}."
            itens.append(item)
    return itens


def _divergencias(pares, referencia):
    """Os rótulos cujo valor difere entre as duas leituras, ou que só uma delas tem."""
    proprios, outros = dict(pares), dict(referencia)
    return [
        rotulo
        for rotulo in dict.fromkeys([*proprios, *outros])
        if proprios.get(rotulo) != outros.get(rotulo)
    ]


def _classificacao(snapshot):
    """O método comum do sorteio, os marcos de cada Perfil e os Perfis que não têm marco.

    Não é coleção-raiz, e é por isso que escapou: o método comum é um dicionário da raiz, e os
    marcos moram dentro de cada Perfil. O bloco existe porque a etapa existe — é na
    `classificacao` que tudo isto se corrige.
    """
    itens = []
    comum = snapshot.get("drawMethod")
    if isinstance(comum, dict) and comum:
        itens.append(
            {
                "titulo": nomes_do_sorteio.SORTEIO_DO_EDITAL,
                "linhas": [
                    Rotulada(
                        nomes_do_sorteio.nome(campo),
                        _com_origem_do_metodo(campo, valor, comum, snapshot),
                    )
                    for campo, _ in CAMPOS_DO_METODO
                    if (valor := _valor_do_campo_do_metodo(campo, comum))
                ]
                + [Rotulada(PARA_CONGELAR, _janela_para_congelar(comum, snapshot))],
            }
        )
    itens.extend(_marcos_agrupados(snapshot))
    sem_marco = [
        perfil.get("code", "")
        for perfil in snapshot.get("profiles") or []
        if not perfil.get("classificationMilestones")
    ]
    if sem_marco:
        itens.append(
            {
                "titulo": "Sem marco classificatório",
                "linhas": [
                    f"{_quem(sem_marco)} — "
                    + ("não produz" if len(sem_marco) == 1 else "não produzem")
                    + " ordem, e não há o que ocupar."
                ],
            }
        )
    return itens


def _secoes_do_documento(snapshot):
    """As seções com o número do documento, calculado uma vez para todas (054, FR-985)."""
    numeros = pdf.numeracao(snapshot)
    # Na apresentação por perguntas as Etapas saem como subseções da seleção, e a linha delas diz
    # os números delas (069, R-003).
    no_corpo = {}
    if pdf.por_perguntas(snapshot):
        if numeros.get(catalogo.CHAVE_DAS_ETAPAS):
            numeros[catalogo.CHAVE_DAS_ETAPAS] = pdf._apresentacao().faixa_das_etapas(snapshot)
        no_corpo = pdf._apresentacao().membros_no_corpo(snapshot)
    return [_secao(secao, numeros, no_corpo, snapshot) for secao in snapshot.get("sections") or []]


def _cada(chave, leitura):
    """A leitura item a item de uma coleção-raiz."""
    return lambda snapshot: [leitura(item, snapshot) for item in snapshot.get(chave) or []]


def _bloco(titulo, etapa, leitura):
    """Um bloco só, com os itens que `leitura` produz e a etapa em que se corrige."""
    return lambda snapshot: [{"titulo": titulo, "etapa": etapa, "itens": leitura(snapshot)}]


NAO_SAI_NO_PDF = "Não sai na tabela do Cronograma do PDF"
SECAO_DO_CRONOGRAMA_NAO_SAI = (
    "Nenhum Evento sai no PDF: a seção Cronograma não será impressa. Os Eventos continuam valendo "
    "para as Etapas e para o período de inscrições."
)


def _cronograma(snapshot):
    """O Cronograma, e a frase de quando nenhum Evento sai no PDF (144, FR-5110, D-004).

    A seção não sai, pela regra que omite seção gerada sem o que compor — e quem homologa precisa
    sabê-lo antes, e não descobri-lo no documento. A pergunta é a do PDF (`pdf.fonte_presente`), e
    não uma segunda contagem.
    """
    itens = [_evento(evento, snapshot) for evento in snapshot.get("schedule") or []]
    bloco = {"titulo": "Cronograma", "etapa": "cronograma", "itens": itens}
    if itens and not pdf.fonte_presente(snapshot, "schedule"):
        bloco["nota"] = SECAO_DO_CRONOGRAMA_NAO_SAI
    return [bloco]


TITULO_DOS_DOCUMENTOS_NA_INSCRICAO = "Documentos Exigidos na inscrição"
TITULO_DOS_DOCUMENTOS_NA_CONVOCACAO = "Documentos Exigidos na convocação"


def _documentos_por_momento(snapshot):
    """Os Documentos Exigidos em um bloco por momento, na ordem declarada (132, FR-4501 a FR-4503).

    O da inscrição existe sempre — vazio, diz "Nada declarado." como o bloco único dizia —; o da
    convocação, só quando há algum, como a seção do PDF. O número do item continua o da ordem
    declarada, e não recomeça no bloco (D-001): o "Revisar" leva aos cartões "Documento exigido 6 de
    8", e a conferência e a correção falariam de números diferentes para o mesmo documento.
    """
    documentos = snapshot.get("documentRequirements") or []
    da_convocacao = [d for d in documentos if d.get("moment") == "AT_CALL"]
    da_inscricao = [d for d in documentos if d.get("moment") != "AT_CALL"]
    blocos_ = [
        {
            "titulo": TITULO_DOS_DOCUMENTOS_NA_INSCRICAO,
            "etapa": "inscricao",
            "itens": [_documento(documento, snapshot) for documento in da_inscricao],
        }
    ]
    if da_convocacao:
        blocos_.append(
            {
                "titulo": TITULO_DOS_DOCUMENTOS_NA_CONVOCACAO,
                "etapa": "inscricao",
                "itens": [_documento(documento, snapshot) for documento in da_convocacao],
            }
        )
    return blocos_


def _grupos_de_prioridade(snapshot):
    """Os grupos, na ordem, com a definição que o candidato vai ler (204, FR-10800).

    Só no Edital que os declara: quase nenhum tem, e um bloco vazio em todos os outros faria a
    conferência perguntar por uma regra que o Edital não usa.
    """
    declarados = grupos.do_edital(snapshot)
    if not declarados:
        return []
    etapa = grupos.etapa_da_comprovacao(snapshot)
    bloco = {
        "titulo": "Grupos de prioridade",
        "etapa": "classificacao",
        "itens": [
            {
                "titulo": f"{ordem}º {grupo.get('name') or ''}",
                "linhas": [Rotulada("Quem é do grupo", grupo.get("definition") or "—")],
            }
            for ordem, grupo in enumerate(declarados, start=1)
        ],
    }
    bloco["nota"] = (
        f"O grupo se comprova na Etapa {etapa.get('name') or ''}."
        if etapa
        else "Nenhuma Etapa comprova o grupo: cada candidato concorre no que declarar."
    )
    return [bloco]


# Bloco da conferência → como se lê, e onde se corrige. A ordem é a do assistente. Cada entrada
# produz a **lista** de blocos que lhe cabe: quase todas, um; os Documentos Exigidos, um por
# momento.
BLOCOS = (
    _bloco("Perfis de Vaga", "perfis", _cada("profiles", _perfil)),
    _cronograma,
    _bloco("Etapas de Avaliação", "etapas", _cada("stages", _etapa)),
    # Depois das Etapas porque é a ordem do assistente: o marco enumera Etapas, e é na etapa
    # `classificacao` que ele se corrige.
    _grupos_de_prioridade,
    _bloco("Classificação", "classificacao", _classificacao),
    # Estava no snapshot que a submissão congela e não estava aqui: quem revisava homologava
    # sem ver o que o Edital exigiria do candidato. Entre Etapas e Conteúdo porque é a ordem
    # do assistente, e a etapa é `inscricao` — é lá que se corrige.
    # **Dois blocos, por momento** (132, FR-4501, FR-4502): oito documentos numa fila só, cada um
    # com "Pedido: na inscrição" ou "na convocação", deixavam a quem homologa a conta de quantos
    # são de cada momento — que o PDF já faz separando a seção da convocação (FR-3569 da 115).
    _documentos_por_momento,
    # Depois dos Documentos Exigidos pela mesma razão: no assistente, Anexos vem logo após
    # Inscrição, e é o Anexo que serve de modelo ao requisito — não o contrário.
    _bloco("Anexos do Edital", "anexos", _cada("attachments", _anexo)),
    _bloco("Conteúdo do Edital", "conteudo", _secoes_do_documento),
)


# **O que a conferência lê, campo a campo**, na grafia `(coleção, caminho)` do contrato de
# mutabilidade. Com `NAO_MOSTRADOS`, é uma partição do contrato — e o contrato, a `026` já o
# prende ao snapshot. É assim que um campo novo reprova aqui no dia em que nasce, e não quando
# alguém nota que a tela não o mostra.
#
# **"Lido" é "a conferência o mostra ou o resolve"**: `stages` do marco não aparece como lista,
# e sim na combinação, com o nome e o peso de cada Etapa — e, sob sorteio, nem assim, como no
# documento (032, FR-468); `scheduleEventId` aparece nas datas do Evento.
_METODO_LIDO = (
    "algorithm",
    "source",
    "occurrence",
    "occurrenceAt",
    "derivation",
    "normalization/text",
    "substitutionRule/text",
)
_LIDOS_POR_COLECAO = {
    RAIZ: (
        "number",
        "year",
        "title",
        "description",
        "processoCode",
        "processoTitle",
        "maxInscricoesPorCandidato",
        "coincidentCpfRule/evidenceEventId",
        "coincidentCpfRule/reviewEventId",
        "coincidentCpfRule/institutionalEmail",
        "coincidentCpfRule/instructions",
        "coincidentCpfRule/retentionDays",
        "coincidentCpfRule/effectiveRegistrationRule",
        "matriculationRequest/moment",
        "matriculationRequest/declarationText",
        "requestsResidenceMunicipality",
        "callVenue",
        "callVenueAddress",
        "contactEmail",
        "contactPhone",
        "contactPhoneIsWhatsapp",
        "contactHours",
        *(f"drawMethod/{campo}" for campo in _METODO_LIDO),
        "validity/anchor",
        "validity/duration/amount",
        "validity/duration/unit",
        "validity/extension",
    ),
    "profiles": (
        "code",
        "name",
        "description",
        "requirements",
        "immediateVacancies",
        "reserveType",
        "reserveLimit",
        "locality",
        "duties",
        "workload",
        "compensation",
        "generalCompetitionModalityId",
        "vacancyReversion/kind",
        "convocationSequence/positions",
        "convocationSequence/endRule",
        "callForm",
        "callAttendance",
        "callAttendanceEventId",
    ),
    "competitionModalities": (
        "code",
        "name",
        "description",
        "normativeRule/foundation",
        "normativeRule/version",
        "normativeRule/percentage",
        "normativeRule/effectiveFrom",
    ),
    "vacancyTable": ("modalityId", "immediateVacancies"),
    # Os grupos (204): a posição é o ordinal do título.
    "priorityGroups": ("position", "name", "definition"),
    "declaredFacts": ("code", "label", "type"),
    "classificationMilestones": (
        "name",
        "orderProduction",
        "stages",
        "operation",
        "normalization",
        "rounding/scale",
        "rounding/mode",
        "appealWindow/admits",
        "appealWindow/durationDays",
        # A frase diz "dias corridos", e é a única contagem que a validação admite.
        "appealWindow/unit",
        *(f"drawMethod/{campo}" for campo in _METODO_LIDO),
        "drawMethod/qualifyingStageId",
        "cutRule/targetKind",
        "cutRule/targetCount",
        "cutRule/surplusCount",
        "cutRule/tieOutcome",
        "cutRule/governedStage",
        "cutRule/continuation",
        "groupPriority",
    ),
    "tiebreakers": (
        "order",
        "type",
        "parameters/stageId",
        "parameters/factId",
        "whenMissing",
    ),
    "schedule": (
        "type",
        "description",
        "startAt",
        "endAt",
        "order",
        "location",
        "isRegistrationPeriod",
        # A visibilidade no PDF (144, D-009): "Não sai na tabela do Cronograma do PDF".
        "shownInPdf",
        # O vínculo com a publicação própria (185, D-001): a linha da Etapa lista os Eventos dela,
        # pelo papel, em `_etapa`.
        "stageResult",
    ),
    # O barema (146, FR-5211): cada critério numa linha da Etapa — o documento, pelo nome.
    "criteria": (
        "name",
        "description",
        "maximumScore",
        "pointsPerUnit",
        "unitLabel",
        "documentRequirementId",
    ),
    "stages": (
        "order",
        "scheduleEventId",
        "name",
        "weight",
        "minimumScore",
        "maximumScore",
        "evaluationsPerRegistration",
        "eliminatory",
        "classificatory",
        "forma",
        "rotuloFavoravel",
        "rotuloDesfavoravel",
        # O alcance (163, FR-6984): a linha "Alcance" de `_etapa`, só na Etapa restrita.
        "modalityCodes",
        # O efeito do desfecho (164, FR-7023): a linha "Efeito" de `_etapa`, só onde é declarado.
        "unfavorableOutcomeEffect",
        "absenceEffect",
        # A regra de deliberação (165, FR-7075): a linha "Deliberação" de `_etapa`.
        "deliberationRule",
        # A admissão do vídeo (166, FR-7106): a linha "Vídeo" de `_etapa`.
        "videoOption",
        "ownResultPublication",
        # A comprovação do grupo (204, FR-10830): a linha "Grupo de prioridade" de `_etapa`.
        "provesPriorityGroup",
    ),
    "sections": ("title", "order", "type", "content", "source"),
    # A ordem é a da lista: o conteúdo publica os Anexos na ordem editorial, e a conferência os
    # mostra nela.
    "attachments": ("label", "order"),
    "documentRequirements": (
        "name",
        "instructions",
        "required",
        "order",
        "profileId",
        "modalityId",
        "attachmentId",
        "modalityCode",
        "moment",
        "reusesRequirementId",
        "requiredWhen",
        "identityEvidenceKind",
    ),
}
LIDOS = frozenset(
    (colecao, caminho) for colecao, caminhos in _LIDOS_POR_COLECAO.items() for caminho in caminhos
)

_IDENTIDADE = (
    "identidade: é o que as outras declarações referenciam, e a conferência a mostra resolvida no "
    "nome de quem é referenciado"
)
_REGRA_DO_METODO = (
    "o identificador que a máquina aplica; a conferência mostra a frase publicada (`text`), que "
    "é o que o documento imprime e o que a pessoa lê"
)
_SEM_CONSUMIDOR = (
    "a composição não o pede e nenhum consumidor o lê; decide-se na spec que o consumiria (ordem "
    "adotada em 27/09, passos 1 e 3)"
)
_OPACO = "objeto opaco (026): o sistema deixou de guardá-lo (227), e o documento nunca o imprimiu"

#: O que a conferência **não** mostra, e por quê. Cada entrada é decisão escrita: "esqueci" não
#: cabe numa razão.
NAO_MOSTRADOS = {
    (RAIZ, "schemaVersion"): (
        "a versão do formato canônico diz como o conteúdo se lê, e não o que o Edital declara"
    ),
    (RAIZ, "editalId"): _IDENTIDADE,
    (RAIZ, "processoId"): _IDENTIDADE,
    (RAIZ, "drawMethod/normalization/rule"): _REGRA_DO_METODO,
    (RAIZ, "drawMethod/substitutionRule/rule"): _REGRA_DO_METODO,
    ("profiles", "id"): _IDENTIDADE,
    ("profiles", "classificationInformation"): _OPACO,
    ("profiles", "callInformation"): _OPACO,
    ("competitionModalities", "id"): _IDENTIDADE,
    ("competitionModalities", "normativeRule/id"): _IDENTIDADE,
    ("competitionModalities", "normativeRule/calculation"): _SEM_CONSUMIDOR,
    ("competitionModalities", "normativeRule/rounding"): _SEM_CONSUMIDOR,
    ("competitionModalities", "normativeRule/distribution"): _SEM_CONSUMIDOR,
    ("competitionModalities", "normativeRule/callRules"): _SEM_CONSUMIDOR,
    ("vacancyTable", "id"): _IDENTIDADE,
    ("priorityGroups", "id"): _IDENTIDADE,
    ("declaredFacts", "id"): _IDENTIDADE,
    ("classificationMilestones", "id"): _IDENTIDADE,
    ("classificationMilestones", "code"): (
        "nasce do código do Perfil (030, FR-420), e a conferência agrupa os marcos pelo Perfil a "
        "que pertencem"
    ),
    ("classificationMilestones", "drawMethod/normalization/rule"): _REGRA_DO_METODO,
    ("classificationMilestones", "drawMethod/substitutionRule/rule"): _REGRA_DO_METODO,
    ("tiebreakers", "id"): _IDENTIDADE,
    ("schedule", "id"): _IDENTIDADE,
    ("schedule", "status"): (
        "derivado das datas e do instante corrente (045, D-001); a conferência mostra as datas, "
        "que são a declaração"
    ),
    ("stages", "id"): _IDENTIDADE,
    ("criteria", "id"): _IDENTIDADE,
    ("sections", "id"): _IDENTIDADE,
    ("sections", "key"): "identidade da seção no catálogo; a conferência mostra o título",
    ("attachments", "id"): _IDENTIDADE,
    ("attachments", "artifactId"): (
        "o endereço dos bytes, que a conferência entrega pelo caminho de abrir o arquivo (020, "
        "FR-018), e não imprime"
    ),
    ("attachments", "artifactHash"): (
        "o resumo dos bytes, derivado deles: conferir é abrir o arquivo, e não ler o resumo"
    ),
    ("documentRequirements", "id"): _IDENTIDADE,
    ("documentRequirements", "key"): (
        "identidade do documento exigido; a conferência mostra o nome"
    ),
}


# Os dois momentos, ditos como quem revisa precisa lê-los. **Não é o código**: `AT_ENROLLMENT` não
# diz nada a quem confere um Edital antes de publicá-lo.
_QUANDO = {
    nomes_do_requerimento.NA_INSCRICAO: "no ato da inscrição",
    # Como o Edital da redação vigente o diz (redação 3, 2026-11-13).
    nomes_do_requerimento.NA_CONVOCACAO: "na convocação",
}


def _municipio_do_candidato(snapshot):
    """Se o Edital pergunta onde o candidato mora, e onde pergunta (205, FR-10908).

    **O bloco aparece também com "não"**, ao contrário do teto e do Requerimento: a escolha não se
    retifica, e quem esqueceu de ligá-la só descobriria depois de publicar.
    """
    linhas = [frase] if (frase := residencia.frase_publicada(snapshot)) else []
    return [
        {
            "titulo": "Município e estado do candidato",
            "etapa": "inscricao",
            "itens": [{"titulo": residencia.resumo(snapshot), "linhas": linhas}],
        }
    ]


def _o_que_a_pessoa_convocada_le(snapshot):
    """O lugar, a forma de atender e o que a página dirá, ao lado do texto (217, FR-12008).

    **O sistema não confere o texto, e é por isso que o põe ao lado** (FR-12001): o Edital que diz
    "compareça" e declara "nada a fazer" só uma pessoa percebe, e aqui ela lê as duas coisas juntas,
    antes de publicar.
    """
    from processo_seletivo.convocacao.application import forma_de_atender as atendimento
    from processo_seletivo.publicacoes.domain.vocabulario_da_regra import (
        FORMA_POR_PUBLICACAO,
        LUGAR_OUTRO,
        ROTULO_DO_LUGAR,
    )

    perfis = [p for p in snapshot.get("profiles") or [] if isinstance(p, dict)]
    linhas = []
    if any(perfil.get("callForm") == FORMA_POR_PUBLICACAO for perfil in perfis):
        lugar = snapshot.get("callVenue")
        valor = ROTULO_DO_LUGAR.get(lugar, "não declarado neste Edital")
        if lugar == LUGAR_OUTRO:
            valor = f"{valor}: {snapshot.get('callVenueAddress') or 'sem endereço'}"
        linhas.append(Rotulada("Onde a convocação é publicada", valor))
    por_texto = {}
    for perfil in perfis:
        if texto := atendimento.previa_do_edital(snapshot, perfil):
            por_texto.setdefault(texto, []).append(perfil.get("code") or "")
    for texto, codigos in por_texto.items():
        de_quem = "" if len(codigos) == len(perfis) else f" ({', '.join(codigos)})"
        linhas.append(Rotulada(f"A pessoa convocada lerá{de_quem}", texto))
    if not linhas:
        return []
    for secao in snapshot.get("sections") or []:
        texto = catalogo.texto_redigido(secao.get("content"))
        if secao.get("key") in ("convocacao", "matricula") and texto:
            linhas.append(Rotulada(f"O texto do Edital em «{secao.get('title') or ''}»", texto))
    return [
        {
            "titulo": "O que a pessoa convocada lerá",
            "etapa": "perfis",
            "itens": [{"titulo": "Confira se a página e o texto dizem o mesmo", "linhas": linhas}],
        }
    ]


def _requerimento_de_matricula(snapshot):
    """O que o Edital passou a exigir do candidato — e o texto que ele vai aceitar (029, T046).

    **Quem revisa antes de publicar um ato imutável precisa ver isto.** Sem o bloco, a única
    confirmação do texto da declaração seria a tela onde ele foi digitado: quem conferisse o Edital
    na Revisão publicaria sem nunca reler o que o candidato vai ter de aceitar — e depois da
    publicação a correção não é digitar de novo, e sim Retificar.

    **O bloco some quando o Edital não declara**, e é o certo: uma linha dizendo *"não exige"* em
    todo Edital do acervo seria ruído numa tela que já é longa. A ausência de exigência é o padrão.

    **O texto aparece por extenso, e não resumido.** É norma que vai ao conteúdo publicado; cortá-lo
    com reticências faria a conferência confirmar o que ninguém leu.
    """
    declaracao = snapshot.get("matriculationRequest") or {}
    momento = declaracao.get("moment") or ""
    if not momento:
        return []
    return [
        {
            "titulo": "Requerimento de Matrícula",
            "etapa": "inscricao",
            "itens": [
                {
                    "titulo": f"Exigido {_QUANDO.get(momento, momento)}",
                    "linhas": [
                        declaracao.get("declarationText")
                        or "sem o texto da declaração — a publicação será recusada",
                    ],
                }
            ],
        }
    ]


def _identificacao(snapshot):
    linhas = [
        snapshot.get("title") or "—",
        snapshot.get("description") or "sem descrição",
    ]
    if snapshot.get("processoCode") or snapshot.get("processoTitle"):
        codigo = snapshot.get("processoCode") or "—"
        linhas.append(f"Processo {codigo} — {snapshot.get('processoTitle') or '—'}")
    return linhas


def _contato_do_edital(snapshot):
    """O item do contato como sai no documento, ao lado do que o texto disser (238, FR-14017).

    O texto entra inteiro: se ele repete o contato ou traz outro, só quem lê os dois decide.
    """
    contato = regra_do_contato.do_conteudo(snapshot)
    linhas = [
        Rotulada(
            "Como sai no Edital",
            regra_do_contato.clausula(contato) or "não declarado neste Edital",
        )
    ]
    if contato.declarado:
        linhas.extend(
            Rotulada(f"O texto do Edital em «{e.secao.get('title') or ''}»", e.paragrafo)
            for e in canal_do_texto.escritos_no_texto(snapshot)
        )
    return [
        {
            "titulo": "Contato do Edital",
            "etapa": "identificacao",
            "itens": [{"titulo": "Dúvidas e contato", "linhas": linhas}],
        }
    ]


def _teto_de_inscricoes(snapshot):
    """Quantas inscrições cada candidato pode enviar, na frase do documento (RC-12).

    **Na etapa Inscrição, e não na Identificação.** Era lá que a linha morava enquanto o teto não
    tinha campo na composição, e o caminho de volta levava a uma tela onde ele não se corrigia.
    Desde que se declara junto do período, o bloco leva para lá.

    **A frase é a do PDF**, e não um rótulo com o número: quem confere antes de publicar lê o que o
    candidato vai ler. O bloco some sem teto, como o do Requerimento de Matrícula — sem limite é o
    padrão, e o documento também não diz nada.
    """
    frase = teto_de_inscricoes(snapshot)
    if frase is None:
        return []
    return [
        {
            "titulo": "Inscrições por candidato",
            "etapa": "inscricao",
            "itens": [{"titulo": frase, "linhas": []}],
        }
    ]


def _regra_de_cpf_coincidente(snapshot):
    """A regra institucional que será publicada e aplicada antes das etapas de vantagem (182)."""
    regra = snapshot.get("coincidentCpfRule") or {}
    if not regra:
        return []
    eventos = {str(item.get("id")): item for item in snapshot.get("schedule") or []}

    def evento(identidade):
        item = eventos.get(str(identidade)) or {}
        descricao = item.get("description") or "Evento não identificado"
        instante = _instante(item.get("startAt"))
        return f"{descricao} · {instante}" if instante else descricao

    regra_efetiva = {
        "LATEST_PER_PROFILE_THEN_EDITAL_LIMIT": (
            "a última inscrição enviada em cada Perfil permanece efetiva; depois se aplica "
            "o limite de inscrições do Edital"
        )
    }.get(regra.get("effectiveRegistrationRule"), regra.get("effectiveRegistrationRule") or "—")
    return [
        {
            "titulo": "Tratamento de CPF coincidente",
            "etapa": "inscricao",
            "itens": [
                {
                    "titulo": "Regra institucional",
                    "linhas": [
                        Rotulada("Prazo para evidência", evento(regra.get("evidenceEventId"))),
                        Rotulada("Prazo para revisão", evento(regra.get("reviewEventId"))),
                        Rotulada("Canal", regra.get("institutionalEmail") or "—"),
                        Rotulada("Orientações", regra.get("instructions") or "—"),
                        Rotulada("Retenção", f"{regra.get('retentionDays')} dias"),
                        Rotulada("Inscrição efetiva", regra_efetiva),
                    ],
                }
            ],
        }
    ]


def _validade_do_processo_seletivo(snapshot):
    """A regra que vai produzir efeito operacional, e a cláusula que o documento imprime (187).

    **A regra e o complemento lado a lado** (FR-8908, FR-8909): a regra é a fonte primária da
    disposição, e o texto da seção é complemento. Pôr os dois juntos é o que deixa a contradição à
    vista de quem confere antes de publicar — nenhuma regra se extrai do texto (D-006).

    Sem regra, uma linha só, que diz que a validade não está estruturada — e não que ela não existe
    (FR-8904).
    """
    regra = snapshot.get("validity")
    complemento = next(
        (
            (secao.get("content") or "").strip()
            for secao in snapshot.get("sections") or []
            if secao.get("key") == pdf.SECAO_DA_VALIDADE
        ),
        "",
    )
    if not isinstance(regra, dict):
        return [
            {
                "titulo": "Validade do processo seletivo",
                "etapa": "conteudo",
                "itens": [
                    {
                        "titulo": (
                            "Não estruturada: o Edital trata da validade só no texto da seção "
                            "Prazo de validade."
                        ),
                        "linhas": [],
                    }
                ],
            }
        ]
    duracao = regra.get("duration") or {}
    unidade = regra_da_validade.ROTULO_DA_UNIDADE.get(duracao.get("unit"), "")
    linhas = [
        Rotulada(
            "Regra",
            f"{duracao.get('amount')} {unidade}, "
            + regra_da_validade.ROTULO_DO_MARCO.get(regra.get("anchor"), "—").lower(),
        ),
        Rotulada(
            "Prorrogação",
            regra_da_validade.ROTULO_DA_PRORROGACAO.get(regra.get("extension"), "—"),
        ),
        Rotulada("Como sai no Edital", pdf.clausula_da_validade(regra) or "—"),
        Rotulada("Informações complementares", complemento or "—"),
    ]
    return [
        {
            "titulo": "Validade do processo seletivo",
            "etapa": "conteudo",
            "itens": [{"titulo": "Regra que produz efeito", "linhas": linhas}],
        }
    ]


def blocos(snapshot, registros=None, redacao=None):
    """O Edital inteiro, na ordem em que se elabora, com o caminho de volta para cada etapa.

    `registros` são as linhas `APLICAR_A_TODOS` da trilha deste Edital, em ordem de ocorrência
    (051): é delas que sai a origem do que um gesto materializou. `redacao` é a do documento, quando
    o Edital já foi publicado: a conferência diz do corte o que ele publicou.
    """
    if registros:
        snapshot = {**snapshot, _ALCANCE: origens.gestos_por_destino(registros)}
    if redacao:
        snapshot = {**snapshot, _REDACAO: redacao}
    conferencia = [
        {
            "titulo": "Identificação",
            "etapa": "identificacao",
            "itens": [
                {
                    "titulo": f"Edital {snapshot.get('number', '')}/{snapshot.get('year', '')}",
                    "linhas": _identificacao(snapshot),
                }
            ],
        }
    ]
    conferencia.extend(_contato_do_edital(snapshot))
    conferencia.extend(_teto_de_inscricoes(snapshot))
    conferencia.extend(_regra_de_cpf_coincidente(snapshot))
    conferencia.extend(_municipio_do_candidato(snapshot))
    conferencia.extend(_requerimento_de_matricula(snapshot))
    for compor in BLOCOS:
        conferencia.extend(compor(snapshot))
    conferencia.extend(_o_que_a_pessoa_convocada_le(snapshot))
    # Depois das seções, na ordem do documento: a regra abre a seção "Prazo de validade", que vem
    # perto do fim (187).
    conferencia.extend(_validade_do_processo_seletivo(snapshot))
    return conferencia


# ---- o que não se corrige depois de publicado (051, FR-936, a DP-19) ----------------------------

_ESPECIE_DO_ALVO = {
    "FIXED": "uma quantidade fixa",
    "FROM_VACANCY_TABLE": "quantas vagas o quadro publicar",
}
_CONTINUACAO = {
    "ALLOWED": "admite continuar além da faixa publicada",
    "NONE": "a faixa é o que foi publicado",
}
_TIPO_DO_CRITERIO = {
    "MAIOR_PONTUACAO_NA_ETAPA": "a maior pontuação numa Etapa",
    "MAIOR_VALOR_DE_FATO": "o maior valor de um fato",
    "MENOR_VALOR_DE_FATO": "o menor valor de um fato",
}
_QUANDO_FALTA = {
    "ULTIMO_NO_CRITERIO": "fica por último no critério",
    "CRITERIO_NAO_SE_APLICA": "o critério não se aplica",
}


def _valor_definitivo(colecao, caminho, valor, snapshot):
    """O valor de um campo definitivo como quem confere o lê — nunca o enum, nunca a identidade."""
    etapas = por_identificador(snapshot.get("stages"))

    def etapa(identidade):
        return (etapas.get(str(identidade)) or {}).get("name") or "Etapa que não existe"

    if caminho == residencia.CHAVE:
        return "solicitados" if valor else "não solicitados"
    if caminho == "matriculationRequest/moment":
        return _QUANDO.get(valor, str(valor))
    if (colecao, caminho) == ("profiles", "reserveType"):
        return RESERVA.get(valor, str(valor))
    if caminho == "normativeRule/rounding":
        return quadro.em_palavras(valor)
    if (colecao, caminho) == ("declaredFacts", "type"):
        return TIPO_DO_FATO.get(valor, str(valor))
    if (colecao, caminho) == ("classificationMilestones", "stages"):
        return ", ".join(etapa(item) for item in valor) or "nenhuma"
    if caminho == "cutRule/targetKind":
        return _ESPECIE_DO_ALVO.get(valor, str(valor))
    if caminho == "cutRule/governedStage":
        return "nenhuma" if valor == "NONE" else etapa(valor)
    if caminho == "cutRule/continuation":
        return _CONTINUACAO.get(valor, str(valor))
    if (colecao, caminho) == ("tiebreakers", "type"):
        return _TIPO_DO_CRITERIO.get(valor, str(valor))
    if caminho == "parameters/stageId":
        return etapa(valor)
    if caminho == "parameters/factId":
        for perfil in snapshot.get("profiles") or []:
            for fato in perfil.get("declaredFacts") or []:
                if str(fato.get("id")) == str(valor):
                    return fato.get("code") or "—"
        return "fato que não existe"
    if caminho == "whenMissing":
        return _QUANDO_FALTA.get(valor, str(valor))
    return str(valor)


def definitivos(snapshot):
    """Os campos que este Edital declara e que não se corrigem depois de publicados (FR-936)."""
    from processo_seletivo.interface.retificacao import ROTULO_DO_EXCLUIDO

    return origens.campos_definitivos(
        snapshot, rotulos=ROTULO_DO_EXCLUIDO, em_palavras=_valor_definitivo
    )
