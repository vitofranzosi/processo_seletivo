"""Popula uma demonstração navegável, percorrendo o fluxo normativo real.

Não insere nada direto no banco: usa os mesmos commands da API, com atores distintos, para que
a segregação de funções e a auditoria fiquem verdadeiras. Serve para inspecionar o sistema no
ar; não é fixture de teste nem carga de produção.
"""

import contextlib
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from processo_seletivo.processos.models import Edital, ProcessoSeletivo
from processo_seletivo.publicacoes.application.publish_edital import (
    homologate_edital,
    publish_edital,
    submit_edital,
)
from processo_seletivo.publicacoes.application.retificacoes import (
    create_retification,
    publish_retification,
    transition_retification,
)
from processo_seletivo.publicacoes.models_retificacao import Retificacao, VersaoConsolidada
from processo_seletivo.seguranca.domain import Actor
from processo_seletivo.shared.tempo import ZONA
from processo_seletivo.unidades.application.autoridades import cadastrar as cadastrar_autoridade
from processo_seletivo.unidades.application.selectors import autoridades_vigentes
from processo_seletivo.unidades.application.semente import semear as semear_unidades
from processo_seletivo.unidades.domain.nomes import GERIR as GERIR_AUTORIDADES

ESCOPO = "cefor"
#: A data de nascimento de toda pessoa da demonstração (180). Uma só, porque nenhum roteiro a
#: compara entre pessoas; o cadastro e a inscrição enviada a recebem iguais, como o envio faria.
NASCIMENTO_DA_DEMONSTRACAO = date(1994, 7, 12)
# As autoridades que a demonstração usa, só com o cargo, como o registro inicial do Cefor fica até
# o Cefor fornecer nome e portaria (060, FR-1124). São cadastradas pelo comando, com um Gestor, e
# reaproveitadas quando a demonstração roda de novo com outro código.
CARGO_DO_EDITAL = "Reitora"
CARGO_DO_RESULTADO = "Diretora-Geral do Centro de Referência em Formação e em Educação a Distância"


@contextlib.contextmanager
def _relogio_atrasado(dias):
    """Roda a demonstração inteira como se ela tivesse acontecido há `dias` dias.

    **Não é atalho de produto, e nenhuma regra é afrouxada**: o certame percorre os mesmos
    commands, com as mesmas aferições; só o instante em que ele ocorreu é outro. Sem isso, um
    prazo recursal de cinco dias declarado hoje só poderia ser demonstrado **aberto** — e o que
    a instituição precisa ver é também a recusa depois do encerramento, que nenhuma tela alcança
    sem esperar cinco dias.

    O deslocamento vale só enquanto o `seed` roda; a aplicação continua lendo o relógio real, e é
    por isso que o resultado semeado aparece, no navegador, com a janela já encerrada.
    """
    if not dias:
        yield
        return
    real = timezone.now
    deslocamento = timedelta(days=dias)

    def atrasado():
        return real() - deslocamento

    timezone.now = atrasado
    try:
        yield
    finally:
        timezone.now = real


def ator(subject, *permissoes):
    return Actor(subject, ESCOPO, frozenset(permissoes))


def _janela_do_marco(escolha):
    """As duas respostas que o marco publica sobre o recurso (209, FR-11300, FR-11342).

    Havia uma terceira, "ausente": o marco calava, e o sistema aceitava recurso sem prazo. O marco
    que cala deixou de ser publicável, e a demonstração deixou de semeá-lo.
    """
    if escolha == "negada":
        return {"appealWindow": {"admits": False, "durationDays": None, "unit": "DIAS_CORRIDOS"}}
    return {"appealWindow": {"admits": True, "durationDays": 5, "unit": "DIAS_CORRIDOS"}}


def perfis(numero, *, janela_recursal="declarada"):
    return [
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000b1",
            "code": "DOC-INFO",
            "name": "Professor de Informática",
            "description": "Docência em Informática no ensino técnico e superior.",
            "requirements": ["Mestrado em Computação ou área afim"],
            "immediateVacancies": 2,
            # **Limitado, e o número vem do corte** (162, FR-6929). Até a `162` este Perfil dizia
            # "limitado em 6" ao lado de um corte — alvo de 2 e excedente de 1, em cada lista —
            # que alcança dois classificados além da vaga de cada uma, e o documento se
            # contradizia. O "até 2 em cada lista" que ele imprime agora é o que a convocação
            # alcança.
            "reserveType": "LIMITED",
            "locality": "Campus Serra",
            # **Como a convocação é comunicada** (051, FR-943). O marco deste Perfil corta, e quem
            # corta sem declarar a forma deixou de ser publicável: a demonstração convocaria e a
            # comunicação seria recusada depois. Por mensagem individual porque é a forma que o
            # correio local da demonstração entrega.
            "callForm": "INDIVIDUAL_MESSAGE",
            # O marco classificatório da 015: a combinação das duas Etapas pontuadas, com o
            # desempate declarado sobre os fatos que `_declarar_fatos_e_teto` cria. Ele existe aqui
            # porque sem marco não há ordem a emitir — e sem ordem emitida não há resultado a
            # divulgar, que é a demonstração que a 017 precisa deixar navegável.
            "classificationMilestones": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000a1",
                    "code": "FINAL",
                    "name": "Classificação final",
                    # Declarada, e não inferida da ausência do método (030, FR-413). Este marco
                    # enumera **duas** Etapas, e por isso continua perguntando como as pontuações
                    # se combinam — é o contraponto do Edital canônico, que tem uma só.
                    "orderProduction": "POR_PONTUACAO",
                    "stages": [
                        f"00000000-0000-0000-00{numero}-0000000000d1",
                        f"00000000-0000-0000-00{numero}-0000000000d2",
                    ],
                    "operation": "SOMA_PONDERADA",
                    "normalization": "NENHUMA",
                    "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                    "tiebreakers": [],
                    # A janela recursal declarada (018, degrau 8). Ela existe aqui porque o prazo é
                    # **norma publicada**, e a demonstração precisa mostrar o candidato lendo os
                    # instantes exatos de abertura e encerramento — e não uma tela que fala de
                    # recurso sem dizer até quando (FR-024, FR-030).
                    #
                    # As **duas** respostas (FR-020, FR-113; 209, FR-11300):
                    #
                    # ```text
                    # declarada  cabe recurso, por cinco dias corridos
                    # negada     não cabe recurso pelo sistema, e o Edital publica isso
                    # ```
                    #
                    # São as duas respostas da `209`. O marco do outro Perfil deste Edital
                    # responde a que este não responder — a demonstração mostra as duas.
                    **_janela_do_marco(janela_recursal),
                    # A regra de corte da `014`. **Sem ela não há faixa**, e sem faixa não há
                    # apuração de ocupação nem convocação — de modo que o arco da demonstração
                    # parava no resultado divulgado e a jornada da matrícula ficava inalcançável.
                    #
                    # A Etapa governada é a **Análise documental**, que é eliminatória e sem peso:
                    # é exatamente o papel que o corte governa, e os rótulos dela já dizem
                    # *Deferido* e *Indeferido*.
                    #
                    # `surplusCount: 1` é o que faz existir **suplente**: sem excedente, a faixa
                    # para no alvo e a suplência — que é a razão inteira da `D-004` — não teria
                    # como ser demonstrada.
                    "cutRule": {
                        "targetKind": "FIXED",
                        "targetCount": 2,
                        "surplusCount": 1,
                        "tieOutcome": "STRICT",
                        "governedStage": f"00000000-0000-0000-00{numero}-0000000000d3",
                        "continuation": "NONE",
                    },
                }
            ],
            "competitionModalities": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000e1",
                    "code": "AC",
                    "name": "Ampla concorrência",
                },
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000e2",
                    "code": "PPP",
                    "name": "Pessoas pretas, pardas e indígenas",
                    "normativeRule": {
                        "id": f"00000000-0000-0000-00{numero}-0000000000f2",
                        "foundation": "Lei 12.990/2014",
                        "version": "2014-06-09",
                        "percentage": "20.0000",
                        "rounding": {"modo": "PARA_CIMA"},
                    },
                },
            ],
            # **Qual delas é a ampla concorrência, e como as 2 vagas se repartem** (027, FR-338).
            # A demonstração publicava um total que a apuração não usava — os três Editais dela
            # estavam na mesma condição do achado que a `027` fecha, e uma demonstração que
            # reproduz o defeito ensina o defeito. O sistema não reconhece a "AC" pelo nome: a
            # `025` recusou por escrito identificá-la assim, e é o Edital que declara.
            "generalCompetitionModalityId": f"00000000-0000-0000-00{numero}-0000000000e1",
            "vacancyTable": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000fa",
                    "modalityId": None,
                    "immediateVacancies": 1,
                },
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000fb",
                    "modalityId": f"00000000-0000-0000-00{numero}-0000000000e2",
                    "immediateVacancies": 1,
                },
            ],
        },
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000b2",
            "code": "TEC-LAB",
            "name": "Técnico de Laboratório",
            "description": "Apoio técnico aos laboratórios de informática.",
            "requirements": ["Curso técnico em Informática"],
            "immediateVacancies": 0,
            "reserveType": "UNLIMITED",
            "locality": "Campus Vitória",
            # **Como a convocação é comunicada** (051, FR-943). O marco deste Perfil corta, e quem
            # corta sem declarar a forma deixou de ser publicável: a demonstração convocaria e a
            # comunicação seria recusada depois. Por mensagem individual porque é a forma que o
            # correio local da demonstração entrega.
            "callForm": "INDIVIDUAL_MESSAGE",
            # **O marco do cadastro de reserva** (032, FR-457). Este Perfil não tinha marco
            # nenhum, e a demonstração publicava um Perfil que não classificava ninguém — o
            # mesmo defeito que a auditoria de 16/09/2026 encontrou em Edital real, semeado
            # aqui como se fosse normal. Uma demonstração que reproduz o defeito ensina o
            # defeito.
            #
            # **Ordena pela pontuação das mesmas Etapas** do Perfil docente: é o mesmo certame,
            # e quem concorre ao cadastro de reserva faz as mesmas provas.
            #
            # **E o corte declara não governar Etapa alguma** (014, FR-224). Aqui isso não é
            # economia: o Perfil oferece zero vaga imediata, a lista dele é cadastro de reserva,
            # e não há Etapa seguinte a alimentar — o corte publica a ordem e para. É também o
            # segundo dos dois estados que a `FR-224` distingue, e semear só o primeiro deixaria
            # a distinção indemonstrável no navegador.
            #
            # **Este marco responde que não cabe recurso** (209, FR-11342): o do Perfil acima
            # responde, por padrão, que cabe em cinco dias, e a demonstração fica com as duas
            # respostas no mesmo Edital. Ele calava — era o "terceiro estado" —, e o marco que
            # cala deixou de ser publicável.
            "classificationMilestones": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000a2",
                    "code": "RESERVA",
                    "name": "Classificação do cadastro de reserva",
                    "orderProduction": "POR_PONTUACAO",
                    "stages": [
                        f"00000000-0000-0000-00{numero}-0000000000d1",
                        f"00000000-0000-0000-00{numero}-0000000000d2",
                    ],
                    "operation": "SOMA_PONDERADA",
                    "normalization": "NENHUMA",
                    "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                    "tiebreakers": [],
                    "cutRule": {
                        "targetKind": "FIXED",
                        "targetCount": 3,
                        "surplusCount": 0,
                        "tieOutcome": "ADMITS_SURPLUS",
                        "governedStage": "NONE",
                        # **Com continuação** (162, FR-6934): o cadastro deste Perfil é sem
                        # limite, e um corte que parasse nos 3 primeiros diria o contrário no
                        # mesmo documento.
                        "continuation": "ALLOWED",
                    },
                    "appealWindow": {
                        "admits": False,
                        "durationDays": None,
                        "unit": "DIAS_CORRIDOS",
                    },
                }
            ],
            "competitionModalities": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000e3",
                    "code": "AC",
                    "name": "Ampla concorrência",
                }
            ],
            # Declarada, e sem lista reservada nenhuma: aqui a linha geral **é** derivada do total
            # na gravação, e não precisa ser escrita. Zero vagas imediatas dá linha geral de zero —
            # que diz "zero", e não "não declarou". É o caso que a demonstração precisava ter para
            # mostrar os dois lados da FR-318.
            "generalCompetitionModalityId": f"00000000-0000-0000-00{numero}-0000000000e3",
        },
    ]


def que_atendem(perfis_do_edital, forma):
    """Os Perfis com a resposta de como a pessoa convocada atende (217, FR-12082)."""
    return [{**perfil, "callAttendance": forma} for perfil in perfis_do_edital]


def cronograma(agora, numero):
    # `type` é texto livre e a tela o exibe como foi escrito: "INSCRICAO" aparecia cru no
    # Cronograma e no PDF. Aqui vale escrever como um Edital de verdade escreveria.
    marcos = [
        ("Inscrições", "Inscrições pelo sistema, com isenção de taxa até o 5º dia.", 0, 20),
        ("Prova objetiva", "Aplicação da prova no Campus Vitória, em turno único.", 35, None),
        ("Resultado final", "Resultado final e abertura do prazo recursal.", 60, None),
    ]
    return [
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000c{indice}",
            "type": tipo,
            "description": descricao,
            # A camada de aplicação recebe datetime; a conversão de ISO é do serializer.
            "startAt": agora + timedelta(days=inicio),
            "endAt": None if fim is None else agora + timedelta(days=fim),
            "order": indice,
            # O primeiro marco é o período de inscrições, e a demonstração precisa que ele **se
            # diga** período: sem a marca, a vitrine não teria situação a anunciar e o candidato
            # não teria prazo. Chamar-se "Inscrições" não basta, e é essa a diferença.
            "isRegistrationPeriod": indice == 1,
        }
        for indice, (tipo, descricao, inicio, fim) in enumerate(marcos, 1)
    ]


def documentos_exigidos(numero):
    """As quatro aplicabilidades numa demonstração só.

    Identificação de todos, diploma do Perfil docente, autodeclaração de quem concorre na
    modalidade reservada. É o cenário do critério emblemático da `009`: o candidato de ampla
    concorrência recebe dois pedidos, e o da modalidade, três.
    """
    return [
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d1",
            "key": "identificacao",
            "name": "Documento de identificação com foto",
            "instructions": "Frente e verso em arquivo único.",
            "required": True,
            "order": 1,
        },
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d2",
            "key": "diploma",
            "name": "Diploma de graduação",
            "instructions": "Diploma ou certidão de conclusão, com histórico.",
            "required": True,
            "order": 2,
            "profileId": f"00000000-0000-0000-00{numero}-0000000000b1",
        },
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d3",
            "key": "autodeclaracao",
            "name": "Autodeclaração étnico-racial",
            "instructions": "Conforme o modelo do Anexo do Edital.",
            "required": True,
            "order": 3,
            "modalityId": f"00000000-0000-0000-00{numero}-0000000000e2",
        },
    ]


def etapas(numero):
    """Três Etapas: duas pontuadas e uma decisória.

    As duas primeiras mostram que as datas vêm do Cronograma e que o vínculo é opcional. A terceira
    é a análise documental dos Editais 35 e 57 do Cefor/Ifes — eliminatória, concluída por decisão e
    **sem nota**. Ela existe aqui porque a forma decisória precisa existir em ambiente de
    demonstração, e não só em teste: quem abre o sistema para conhecer precisa ver que avaliar nem
    sempre é pontuar (D-008).
    """
    return [
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d1",
            "name": "Prova objetiva",
            "order": 1,
            "weight": Decimal("2.0000"),
            "eliminatory": True,
            "classificatory": True,
            "minimumScore": Decimal("6.0000"),
            "scheduleEventId": f"00000000-0000-0000-00{numero}-0000000000c2",
        },
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d2",
            "name": "Análise de títulos",
            "order": 2,
            "weight": Decimal("1.0000"),
            "eliminatory": False,
            "classificatory": True,
            "minimumScore": None,
            "scheduleEventId": None,
        },
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000d3",
            "name": "Análise documental",
            "order": 3,
            "weight": None,
            "eliminatory": True,
            "classificatory": False,
            # Nem mínima nem máxima: nesta forma elas não se aplicam, e publicá-las seria regra
            # normativa fictícia (FR-121).
            "minimumScore": None,
            "forma": "DECISORIA",
            "rotuloFavoravel": "Deferido",
            "rotuloDesfavoravel": "Indeferido",
            "scheduleEventId": None,
        },
    ]


# Os Perfis do seed são fixos — docência em Informática e técnico de laboratório. Fazer o
# título variar sem variar o conteúdo produziria um Processo anunciando "Tutoria a distância"
# cujos Perfis são outros; quem precisa de execuções distintas usa --titulo.
AREA = "Professor Substituto e Técnico-Administrativo"


def _numero_do_segundo_edital(numero):
    """Dois dígitos, derivados do primeiro e sempre diferentes dele.

    Devolve `None` quando o número informado não é numérico: o segundo Edital é conveniência da
    demonstração, e inventar um identificador a partir de texto arbitrário produziria UUID
    inválido — melhor não criá-lo e dizê-lo do que falhar no meio.
    """
    if not numero.isdigit():
        return None
    return f"{(int(numero) + 50) % 100:02d}"


def _numero_do_quarto_edital(numero):
    """Dois dígitos, distintos dos três anteriores — o Edital reaproveitado (028).

    **O deslocamento é 75 pela mesma aritmética que escolheu o 25 do terceiro**: com 50 ele voltaria
    ao segundo, e os dois disputariam coordenada. Com 75, os quatro números são sempre distintos
    entre si.

    Aqui, porém, a razão é outra e é nova. Este Edital nasce no ano **seguinte**, e a restrição
    `uq_edital_scope_number_year` é global ao escopo: repetir o número do primeiro poria a
    demonstração de 2026 ocupando a coordenada `(cefor, 01, 2027)`, que a demonstração de 2027
    tentaria ocupar depois. Duas demonstrações de anos consecutivos com o mesmo `--numero`
    colidiriam — e a colisão apareceria como erro de integridade no meio da semeadura, e não como a
    recusa explicada que o comando dá para código repetido.
    """
    if not numero.isdigit():
        return None
    return f"{(int(numero) + 75) % 100:02d}"


def _numero_do_terceiro_edital(numero):
    """Dois dígitos, diferentes dos dois primeiros — o Edital de sorteio (021).

    O deslocamento é 25, e não 50: com 50 o terceiro voltaria ao primeiro em aritmética modular, e
    os três Editais disputariam identificador de Perfil, Etapa e marco. Com 25, os três números são
    sempre distintos entre si.
    """
    if not numero.isdigit():
        return None
    return f"{(int(numero) + 25) % 100:02d}"


def metodo_do_sorteio(numero):
    """O método declarado no Edital, **antes** do congelamento (021, D-013, FR-013).

    Ele mora no conteúdo publicado do marco, e não numa tabela: alterá-lo é Retificação.

    `occurrence` é a ocorrência **concreta** — o concurso —, e `derivation` é a prosa que explica
    como ela foi escolhida a partir da data programada. Se fosse a regra em prosa, escolher qual
    extração observar voltaria para a mesa no dia do sorteio.

    **O concurso deriva do número do Edital**, e não é constante. `OcorrenciaDaFonte` é única por
    `(fonte, referência)` no acervo inteiro — como deve ser: a extração 5900 da Loteria Federal é
    um fato do mundo, e não um fato de cada certame. Duas demonstrações que citassem o mesmo
    concurso compartilhariam a linha, e a segunda encontraria uma ocorrência observada **antes** de
    a relação dela ser congelada — o comando recusaria, com razão. Certames diferentes citam
    extrações diferentes, e é o que esta derivação reproduz.
    """
    concurso = f"59{numero}"
    return {
        "algorithm": "IFES-SORTEIO-SHA256-v1",
        # **A fonte de demonstração, e não a Loteria Federal**: a demonstração precisa rodar sem
        # rede, e a fonte declarada é o que determina o adaptador consultado (FR-076). Declarar a
        # Caixa aqui faria o seed depender da internet — e mentiria sobre de onde a semente veio.
        "source": "Fonte de demonstração",
        "occurrence": concurso,
        # No passado, para que o roteiro possa observar a ocorrência logo depois de semear.
        "occurrenceAt": "2020-01-01T20:00:00-03:00",
        "derivation": (
            f"Concurso {concurso}: a extração de sábado imediatamente anterior à data publicada "
            "do sorteio."
        ),
        "normalization": {
            "rule": "DIGITOS_EM_SEQUENCIA",
            "text": "Os cinco números sorteados, na ordem dos prêmios, separados por espaço.",
        },
        "substitutionRule": {
            "rule": "OCORRENCIA_SEGUINTE_DA_MESMA_FONTE",
            "text": (
                "Não havendo extração na data prevista, vale a extração seguinte da mesma fonte."
            ),
        },
        "qualifyingStageId": None,
    }


def metodo_comum_do_edital(numero):
    """O mesmo método, como o **Edital** o declara — uma vez, para todos os marcos (030, FR-429).

    **Nove campos, e não dez**: a Etapa que habilita a participar do sorteio é do marco, porque
    depende de quais Etapas aquele marco enumera. Derivado do construtor do método do marco, e não
    escrito de novo: dois textos normativos que deveriam ser o mesmo divergiriam na primeira
    correção.
    """
    return {
        chave: valor
        for chave, valor in metodo_do_sorteio(numero).items()
        if chave != "qualifyingStageId"
    }


def perfil_de_sorteio(numero):
    """O Perfil do Edital de sorteio: um marco que ordena por sorteio, e não por pontuação.

    **Sem cotas, de propósito.** O certame com três listas é o do 57 e do 28, e a demonstração dele
    exigiria três relações, três atos e três divulgações — muito para o que este seed precisa
    mostrar, que é o ciclo inteiro de um sorteio auditável. As listas têm teste de integração
    próprio.
    """
    return [
        {
            "id": f"00000000-0000-0000-00{numero}-0000000000b1",
            "code": "TEC-EAD",
            "name": "Técnico em Informática (EaD)",
            "description": "Curso técnico subsequente, na modalidade a distância.",
            "requirements": ["Ensino médio completo"],
            "immediateVacancies": 40,
            "reserveType": "NONE",
            "reserveLimit": None,
            "locality": "Polo Serra",
            # **Como a convocação é comunicada** (051, FR-943). O marco deste Perfil corta, e quem
            # corta sem declarar a forma deixou de ser publicável: a demonstração convocaria e a
            # comunicação seria recusada depois. Por mensagem individual porque é a forma que o
            # correio local da demonstração entrega.
            "callForm": "INDIVIDUAL_MESSAGE",
            "duties": "Curso técnico subsequente.",
            "workload": "1.200 horas",
            "compensation": "Gratuito",
            "classificationInformation": {
                "criterio": "A ordem é produzida por sorteio público auditável.",
            },
            "callInformation": {"forma": "A convocação segue a ordem sorteada."},
            # **As duas modalidades existem, e o marco continua sem listas.** Elas estão aqui
            # porque `documentos_exigidos` aponta a segunda, e um Documento Exigido que aponte
            # modalidade de nenhum Perfil é recusado na elaboração — corretamente. Declarar
            # modalidade **não** cria lista de sorteio: a relação nasce por recorte quando alguém a
            # publica, e este seed publica só a de ampla concorrência (021, D-006).
            "competitionModalities": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000e1",
                    "code": "AC",
                    "name": "Ampla concorrência",
                },
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000e2",
                    "code": "PPP",
                    "name": "Pessoas pretas, pardas e indígenas",
                    "normativeRule": {
                        "id": f"00000000-0000-0000-00{numero}-0000000000f2",
                        "foundation": "Lei 12.990/2014",
                        "version": "2014-06-09",
                        "percentage": "20.0000",
                        "rounding": {"modo": "PARA_CIMA"},
                    },
                },
            ],
            # **O quadro das 40 vagas** (027, FR-338, FR-339). Este é o Perfil que a Ocupação e a
            # Convocação percorrem na demonstração, e era ele que respondia "não há quantidade
            # declarada a apurar" depois de o Edital publicar "40 vagas imediatas". A repartição é
            # declarada porque há lista reservada: com a PPP declarada, a linha geral deixa de ser
            # derivada — derivá-la escreveria na ampla um número que o Edital não repartiu.
            "generalCompetitionModalityId": f"00000000-0000-0000-00{numero}-0000000000e1",
            "vacancyTable": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000fa",
                    "modalityId": None,
                    "immediateVacancies": 30,
                },
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000fb",
                    "modalityId": f"00000000-0000-0000-00{numero}-0000000000e2",
                    "immediateVacancies": 10,
                },
            ],
            "declaredFacts": [],
            "classificationMilestones": [
                {
                    "id": f"00000000-0000-0000-00{numero}-0000000000a1",
                    "code": "SORTEIO",
                    "name": "Sorteio público",
                    # Declarada, e não inferida da presença do método (030, FR-413). É o que a
                    # demonstração precisa mostrar: a pergunta de entrada do cartão existe, e é ela
                    # que governa o que o restante dele pergunta.
                    "orderProduction": "POR_SORTEIO",
                    "stages": [f"00000000-0000-0000-00{numero}-0000000000d2"],
                    "operation": "SOMA_PONDERADA",
                    "normalization": "NENHUMA",
                    "rounding": {"scale": 2, "mode": "MEIO_PARA_CIMA"},
                    "tiebreakers": [],
                    "appealWindow": {"admits": True, "durationDays": 5, "unit": "DIAS_CORRIDOS"},
                    # **Referencia o método comum do Edital, e não o redigita** (030, FR-429). É o
                    # que faz a `021` funcionar desde a `030`: o método continua publicado antes do
                    # congelamento, e a resolução o encontra — só que declarado uma vez.
                    "drawMethod": None,
                    # **Corta, e não governa Etapa** (046, `FR-752`): Perfil em que nenhum marco
                    # corta não convoca ninguém, e deixou de ser publicável. É a forma do 69/2026 —
                    # a regra existe e não muda quem participa de nada. O alvo é o quadro inteiro
                    # deste Perfil, 30 da ampla e 10 da reservada.
                    "cutRule": {
                        "targetKind": "FIXED",
                        "targetCount": 40,
                        "surplusCount": 0,
                        "tieOutcome": "STRICT",
                        "governedStage": "NONE",
                        "continuation": "NONE",
                    },
                }
            ],
        }
    ]


def _titulo_do_processo(ano, titulo_informado):
    return titulo_informado or f"Processo Seletivo Simplificado {ano}"


class Command(BaseCommand):
    help = "Cria um Processo Seletivo demonstrativo, publicado e retificado."

    def add_arguments(self, parser):
        parser.add_argument(
            "--codigo", default="PS-DEMO-2026", help="identificação institucional do Processo"
        )
        parser.add_argument(
            "--numero",
            default="01",
            help="número do Edital; precisa ser único no escopo para o mesmo ano",
        )
        parser.add_argument(
            "--titulo",
            default=None,
            help="título do Processo (padrão: Processo Seletivo Simplificado <ano>)",
        )
        parser.add_argument(
            "--ano", type=int, default=None, help="ano do Edital (padrão: o ano corrente)"
        )
        parser.add_argument(
            "--janela-recursal",
            choices=["declarada", "negada"],
            default="declarada",
            help=(
                "o que o marco do Perfil docente responde sobre recurso: cabe, em cinco dias, ou "
                "não cabe pelo sistema"
            ),
        )
        parser.add_argument(
            "--dias-atras",
            type=int,
            default=0,
            help=(
                "roda a demonstração como se ela tivesse ocorrido há N dias; serve para "
                "exibir um prazo recursal já encerrado"
            ),
        )

    def _unidade_e_autoridades(self):
        """O Cefor registrado e as duas autoridades da demonstração, vigentes há um ano (060).

        O registro de Unidades vem da semente, como na implantação — num banco que já tem unidade,
        ela não grava nada (110); as autoridades, do comando de cadastro, como pela tela — a
        demonstração percorre o fluxo real, e não grava direto.
        """
        semear_unidades()
        gestor = ator("gabriel.gestor", GERIR_AUTORIDADES)
        hoje = timezone.now().astimezone(ZONA).date()
        vigentes = {
            autoridade.cargo: autoridade
            for autoridade in autoridades_vigentes(ESCOPO, hoje)
            if not autoridade.nome
        }
        self.autoridades = {}
        for cargo in (CARGO_DO_EDITAL, CARGO_DO_RESULTADO):
            autoridade = vigentes.get(cargo) or cadastrar_autoridade(
                actor=gestor,
                cargo=cargo,
                inicio_vigencia=hoje - timedelta(days=365),
                idempotency_key=f"seed-demo-autoridade-{cargo[:20]}",
                correlation_id="seed-demo",
            )
            self.autoridades[cargo] = str(autoridade.pk)

    def handle(self, *args, **opcoes):
        # Antes de qualquer escrita, inclusive a sincronização das Unidades: o comando publica
        # Editais fictícios, e publicação não se desfaz — a trilha e as tabelas append-only recusam.
        # O guia de implantação dizia "NUNCA em produção", e nada o impedia.
        if settings.AMBIENTE_DE_PRODUCAO:
            raise CommandError(
                "seed_demo não roda em produção: ele publica Editais fictícios, e publicação é "
                "ato imutável."
            )
        with _relogio_atrasado(opcoes["dias_atras"]):
            self._semear(**opcoes)

    def _semear(self, **opcoes):
        self.janela_recursal = opcoes["janela_recursal"]
        self._unidade_e_autoridades()
        codigo = opcoes["codigo"]
        existente = ProcessoSeletivo.objects.filter(
            institution_scope=ESCOPO, institutional_code=codigo
        )
        if existente.exists():
            # Não há `--recriar`, e é decisão e não esquecimento: apagar a demonstração exigiria
            # excluir Publicações, que a Constituição proíbe e que as triggers de imutabilidade
            # recusam. A saída é criar outra demonstração com outro código.
            raise CommandError(
                f"Já existe Processo com o código {codigo}. Use --codigo para outro identificador."
            )

        numero = opcoes["numero"]
        agora = timezone.now()
        ano = opcoes["ano"] or agora.year
        titulo = _titulo_do_processo(ano, opcoes["titulo"])
        elaborador = ator("ana.elaboradora", "processo:criar", "edital:elaborar", "edital:submeter")
        homologador = ator("bruno.homologador", "edital:homologar")
        publicador = ator("carla.publicadora", "edital:publicar")

        with transaction.atomic():
            processo, _ = self._criar(elaborador, codigo, numero, ano, titulo)
            edital = Edital.objects.get(processo=processo)
            self._elaborar(elaborador, edital, agora, numero)
            self._declarar_o_requerimento(elaborador, edital, "AT_ENROLLMENT")
            self._anexar_formularios(edital, numero)
            self._declarar_fatos_e_teto(edital, numero)
            self._publicar(elaborador, homologador, publicador, edital)

        # O segundo Edital e a divulgação dele. Fora da transação do primeiro, e depois de ele
        # estar publicado: cada Edital é um ato completo, e falhar aqui não desfaz aquele.
        #
        # **O número do segundo deriva do primeiro e tem de caber em dois dígitos**: ele entra nos
        # identificadores publicados como `00000000-0000-0000-00<numero>-…`, e três dígitos ali não
        # formam UUID. O deslocamento de 50 em aritmética modular nunca devolve o próprio número, e
        # é o que garante que os dois Editais não disputem identificador de Perfil, Etapa ou marco.
        segundo = _numero_do_segundo_edital(numero)
        publicacao = None
        # `concluido` é inicializado junto de `publicacao`, e pela mesma razão: os dois só existem
        # quando o segundo Edital existe, e o quarto — que parte dele — precisa saber disso sem
        # estourar. Com `--numero` não numérico, a demonstração tem um Edital só, e o diz.
        concluido = None
        if segundo is None:
            self.stdout.write(
                "Número do Edital não é numérico: o segundo Edital, com resultado divulgado, "
                "não foi criado. Use --numero com dois dígitos para tê-lo."
            )
        else:
            concluido = self._edital_encerrado(
                elaborador, homologador, publicador, processo, segundo, ano, agora
            )
            publicacao = self._divulgar_resultado(concluido, segundo, agora)

        # O terceiro Edital: o do sorteio (021). Fora da transação dos anteriores, pela mesma
        # razão — cada Edital é um ato completo, e falhar aqui não desfaz os outros.
        terceiro = _numero_do_terceiro_edital(numero)
        sorteio = None
        if terceiro is not None:
            sorteado = self._edital_de_sorteio(
                elaborador, homologador, publicador, processo, terceiro, ano, agora
            )
            sorteio = self._sortear(sorteado, terceiro, agora)

        self._retificar(edital, agora)
        # O quarto Edital: o que **não** publica, e é isso que ele demonstra (`028`, FR-366).
        # Depois de tudo, porque parte de um dos anteriores já publicados.
        reaproveitado = None
        if concluido is not None:
            reaproveitado = self._edital_reaproveitado(elaborador, codigo, numero, ano, concluido)
        self._resumo(processo, edital, publicacao, sorteio, reaproveitado)

    def _edital_reaproveitado(self, elaborador, codigo, numero, ano, origem):
        """Um **quarto** Edital, criado a partir do segundo e deixado em elaboração (`028`).

        **Ele não é publicado, e não é escolha: o sistema o impede.** É o cenário que a auditoria
        exploratória de 13/09/2026 mediu — o Edital 12/2027 criado a partir do 90/2026, que nascia
        com as nove etapas CONCLUÍDA e um período de inscrição do ano anterior, já encerrado, e
        seguia para a publicação sem que nada o acusasse.

        Três condições de uma vez, sem arranjo nenhum: a origem tem o cronograma no passado, o
        período dela está encerrado, e o ano declarado aqui é o **seguinte** — de modo que a
        divergência de ano também aparece. Reaproveitar o Edital encerrado produz o caso inteiro.

        **Num Processo próprio, e não como quarto Edital do primeiro.** O ano seguinte é outro
        certame, e a demonstração já afirma — com teste — que os Editais de um Processo compartilham
        o ano: *"um certame não tem dois anos"*. Pendurar aqui a oferta de 2027 quebraria essa
        invariante para produzir um cenário que, na vida, já nasce separado. O 12/2027 da auditoria
        foi criado a partir do 90/2026 exatamente assim.

        **Pela mesma porta que a pessoa usa**, e não escrevendo o rascunho direto: a demonstração
        existe para mostrar o caminho que alguém vai percorrer, que é a razão de a `023` existir.
        """
        from processo_seletivo.editais.application.reaproveitamento import reaproveitar_edital

        self.stdout.write("Criando o quarto Edital, reaproveitado e com o cronograma vencido…")
        seguinte = ano + 1
        quarto = _numero_do_quarto_edital(numero)
        # A coordenada do ano seguinte pode já estar ocupada por uma demonstração daquele ano. O
        # comando **diz e segue**, como já faz quando o número não é numérico: abortar aqui
        # desfaria três Editais corretos por causa do quarto, e semear sem conferir devolveria um
        # erro de integridade no meio do log em vez de uma frase que explica.
        if (
            quarto is None
            or Edital.objects.filter(
                institution_scope=ESCOPO, number=quarto, year=seguinte
            ).exists()
        ):
            self.stdout.write(
                f"  Já existe Edital {quarto}/{seguinte} neste escopo: o quarto Edital, "
                "reaproveitado, não foi criado. Use --numero ou --ano para tê-lo."
            )
            return None
        processo, _ = self._criar(
            elaborador,
            f"{codigo}-R",
            quarto,
            seguinte,
            _titulo_do_processo(seguinte, None),
            anuncio=f"Criando o Processo de {seguinte}, onde o Edital reaproveitado é composto…",
        )
        edital = Edital.objects.get(processo=processo)
        reaproveitar_edital(
            actor=elaborador,
            edital_id=edital.id,
            origem_id=origem.id,
            expected_revision=edital.revision,
            idempotency_key=f"seed-demo-reaproveitar-{processo.id.hex[:12]}",
            correlation_id="seed-demo",
        )
        edital.refresh_from_db()
        self.stdout.write(
            f"  Edital {edital.number}/{edital.year} permanece EM ELABORAÇÃO: o Cronograma "
            "copiado já venceu, e a publicação é recusada enquanto o período de inscrições "
            "estiver encerrado."
        )
        return edital

    def _criar(self, elaborador, codigo, numero, ano, titulo, *, anuncio=None):
        """Cria o Processo e o Edital inicial dele.

        `anuncio` existe porque este método passou a ter **dois** chamadores: o da demonstração
        principal e o do Processo do ano seguinte, onde mora o Edital reaproveitado. A frase fixa
        "primeiro Edital" aparecia duas vezes no log, a segunda logo depois de o comando anunciar
        que estava criando o quarto — duas afirmações contraditórias sobre o mesmo passo, numa
        saída cujo propósito é ensinar o fluxo.
        """
        self.stdout.write(anuncio or "Criando Processo e primeiro Edital…")
        from processo_seletivo.processos.application.commands import (
            create_process_with_first_edital,
        )

        return create_process_with_first_edital(
            actor=elaborador,
            data={
                "institutionalCode": codigo,
                "title": titulo,
                "firstEdital": {
                    "number": numero,
                    "year": ano,
                    "title": f"Edital {numero}/{ano} — {AREA}",
                    "description": "Seleção simplificada para professor substituto e técnico.",
                },
            },
            idempotency_key=f"seed-demo-{codigo}-{numero}-01",
            correlation_id="seed-demo",
        )

    def _elaborar(self, elaborador, edital, agora, numero):
        from processo_seletivo.editais.application.draft import replace_draft

        self.stdout.write("Elaborando Perfis, Cronograma, Etapas e contrato de inscrição…")
        replace_draft(
            actor=elaborador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            # Nada se pede na convocação deste Edital, e ele o diz (217).
            profiles=que_atendem(perfis(numero, janela_recursal=self.janela_recursal), "NOTHING"),
            schedule=cronograma(agora, numero),
            stages=etapas(numero),
            document_requirements=documentos_exigidos(numero),
            correlation_id="seed-demo",
        )
        edital.refresh_from_db()

    def _anexar_formularios(self, edital, numero):
        """Os Anexos que o Edital publica, e o vínculo do requisito que os cita (020).

        **Pelos modelos, e não pelo rascunho**, pela mesma razão dos fatos: a coleção fica fora do
        `replace_draft`, e é comando próprio que a mantém. Precisa rodar **depois** de `_elaborar`,
        que apaga e recria os Documentos Exigidos — e o vínculo mora num deles.

        Dois anexos porque a demonstração precisa do caso com modelo e do sem: a autodeclaração
        cita o Anexo I; a identificação e o diploma não fornecem forma própria, que é o caso mais
        comum de todos.
        """
        import hashlib

        from django.utils import timezone

        from processo_seletivo.editais.models.anexos import AnexoEdital, ArtefatoAnexo
        from processo_seletivo.editais.models.documentos import DocumentoExigido

        self.stdout.write("Publicando os Anexos que o Edital fornece…")
        for ordem, (rotulo, marca) in enumerate(
            [
                ("ANEXO I — AUTODECLARAÇÃO ÉTNICO-RACIAL", b"autodeclaracao"),
                ("ANEXO II — DECLARAÇÃO DE ANUÊNCIA DA CHEFIA IMEDIATA", b"anuencia"),
            ],
            start=1,
        ):
            conteudo = b"%PDF-1.4\n% " + marca + b" (demonstracao)\n%%EOF\n"
            artefato = ArtefatoAnexo.objects.create(
                bytes=conteudo,
                tamanho=len(conteudo),
                document_hash=hashlib.sha256(conteudo).hexdigest(),
                nome_original=f"{marca.decode()}.pdf",
                enviado_por="ana.elaboradora",
                enviado_em=timezone.now(),
            )
            anexo = AnexoEdital.objects.create(
                edital=edital, rotulo=rotulo, order=ordem, artefato=artefato
            )
            if ordem == 1:
                DocumentoExigido.objects.filter(edital=edital, key="autodeclaracao").update(
                    anexo=anexo
                )

    def _declarar_fatos_e_teto(self, edital, numero):
        """Os fatos que o desempate consome, e o teto do certame (D-2, D-3).

        **Pelo modelo, e não pelo rascunho**, porque a elaboração de fatos ainda não existe no
        caminho de produto — `replace_draft` não os conhece. Duas consequências que valem estar
        escritas: isto precisa rodar **depois** de `_elaborar`, que apaga e recria os Perfis; e este
        método sai daqui no dia em que a `US2` entregar o serializer e a persistência, quando os
        fatos passarão a viajar no próprio rascunho, como as Modalidades já viajam.
        """
        from processo_seletivo.editais.models.perfis import FatoDeclarado, PerfilVaga

        self.stdout.write("Declarando os fatos exigidos do candidato e o teto de inscrições…")
        perfil = PerfilVaga.objects.filter(edital=edital).order_by("code").first()
        if perfil is not None:
            FatoDeclarado.objects.bulk_create(
                [
                    FatoDeclarado(
                        id=f"00000000-0000-0000-00{numero}-0000000000f1",
                        perfil=perfil,
                        code="NASCIMENTO",
                        label="Data de nascimento",
                        tipo=FatoDeclarado.Tipo.DATA,
                    ),
                    FatoDeclarado(
                        id=f"00000000-0000-0000-00{numero}-0000000000f2",
                        perfil=perfil,
                        code="EXPERIENCIA",
                        label="Meses de experiência na área",
                        tipo=FatoDeclarado.Tipo.INTEIRO,
                    ),
                ]
            )
        # Uma inscrição por candidato, que é o que os Editais 14 (7.8) e 57 exigem.
        Edital.objects.filter(pk=edital.pk).update(max_inscricoes_por_candidato=1)
        edital.refresh_from_db()

    def _publicar(self, elaborador, homologador, publicador, edital):
        self.stdout.write("Submetendo, homologando e publicando…")
        edital, _, _ = submit_edital(
            actor=elaborador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            idempotency_key=f"seed-demo-sub-{edital.id.hex[:12]}",
            correlation_id="seed-demo",
        )
        edital, _ = homologate_edital(
            actor=homologador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            reason="Conteúdo conferido pela comissão.",
            idempotency_key=f"seed-demo-hom-{edital.id.hex[:12]}",
            correlation_id="seed-demo",
        )
        publish_edital(
            actor=publicador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            autoridade_id=self.autoridades[CARGO_DO_EDITAL],
            reason="Publicação do edital original.",
            idempotency_key=f"seed-demo-pub-{edital.id.hex[:12]}",
            correlation_id="seed-demo",
        )

    def _edital_encerrado(self, elaborador, homologador, publicador, processo, numero, ano, agora):
        """Um **segundo** Edital, com o período de inscrições já vencido (T072).

        **Por que dois, e não um.** Distribuir exige o conjunto fechado: enquanto o prazo corre,
        distribuir deixaria sem avaliador quem se inscrever depois, e o domínio recusa — com razão.
        O primeiro Edital da demonstração existe justamente para mostrar o período **aberto**, com a
        contagem de dias na vitrine e a inscrição funcionando; forçar ali um resultado divulgado
        exigiria ou fechar o prazo, tirando a jornada do candidato da demonstração, ou contornar a
        regra por dentro, semeando linhas que a aplicação nunca teria aceitado.

        Dois Editais no mesmo Processo é o que um Processo Seletivo real tem, e resolve os dois
        estados sem que nenhum deles seja mentira: um em curso, outro concluído e divulgado.
        """
        from processo_seletivo.editais.application.draft import replace_draft
        from processo_seletivo.processos.application.commands import add_edital

        self.stdout.write("Criando o segundo Edital, já com as inscrições encerradas…")
        # Criar Edital é do Gestor, e elaborar é de quem elabora: são pessoas diferentes, como no
        # resto deste arquivo. Reusar o elaborador aqui daria a ele uma capacidade que o mapa de
        # papéis não lhe concede — e a demonstração passaria a mentir sobre a segregação.
        edital, _ = add_edital(
            actor=ator("gustavo.gestor", "edital:criar"),
            processo_id=processo.id,
            data={
                "number": numero,
                # **O ano é o informado, e não o do relógio.** Os dois Editais são do mesmo
                # Processo: um `--ano` que valesse só para o primeiro produziria uma demonstração
                # com dois anos diferentes dentro do mesmo certame.
                "year": ano,
                "title": f"Edital {numero}/{ano} — seleção concluída",
                "description": "Seleção com inscrições encerradas e resultado divulgado.",
            },
            idempotency_key=f"seed-demo-edital2-{processo.id.hex[:12]}",
            correlation_id="seed-demo",
        )
        # O Cronograma inteiro deslocado para trás: o período de inscrições vai de 60 a 40 dias
        # atrás, e é isso que torna o conjunto fechado.
        #
        # **Mas ele não é publicado assim** (`028`, FR-346, FR-355). Publicar um Edital cujas
        # inscrições já fecharam é publicar um certame que ninguém pode disputar, e o sistema
        # passou a recusar. A demonstração deixa de tomar o atalho e passa a contar a verdade:
        # o Edital é publicado com o prazo **aberto**, como todo Edital do mundo, e o prazo é
        # encerrado em seguida por uma Retificação — que é o ato que existe para isso.
        calendario = cronograma(agora - timedelta(days=60), numero)
        encerramento = calendario[0]["endAt"]
        calendario[0]["endAt"] = agora + timedelta(days=1)
        replace_draft(
            actor=elaborador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            # O Requerimento, declarado logo abaixo, é pedido na convocação e vai pelo portal.
            profiles=que_atendem(perfis(numero, janela_recursal=self.janela_recursal), "VIA_GPS"),
            schedule=calendario,
            stages=etapas(numero),
            document_requirements=documentos_exigidos(numero),
            correlation_id="seed-demo",
        )
        edital.refresh_from_db()
        # **Na convocação, e não na inscrição** — o oposto do primeiro Edital, de propósito: são os
        # dois momentos que a `FR-368` admite, e uma demonstração com um só deixaria metade da
        # regra sem como ser vista.
        self._declarar_o_requerimento(elaborador, edital, "AT_CALL")
        self._publicar(elaborador, homologador, publicador, edital)
        edital.refresh_from_db()
        self._encerrar_as_inscricoes(edital, calendario[0]["id"], encerramento)
        edital.refresh_from_db()
        return edital

    def _declarar_o_requerimento(self, elaborador, edital, momento):
        """O Edital passa a pedir o Requerimento de Matrícula (029, `FR-368`).

        **Pelo command da aplicação**, como todo o resto deste arquivo. Um `UPDATE` direto gravaria
        os dois campos sem trilha e sem a conferência de estado, e a demonstração passaria a mostrar
        um Edital num estado que nenhum ator alcança pela tela.

        **O texto da declaração é obrigatório quando há momento** (`FR-407`): sem ele a publicação
        é recusada, e é justamente esse o achado impeditivo que a etapa Inscrição do assistente
        anuncia. Semear sem o texto faria a demonstração parar na publicação.
        """
        from processo_seletivo.editais.application.requerimento import (
            atualizar_requerimento_de_matricula,
        )

        atualizar_requerimento_de_matricula(
            actor=elaborador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            momento=momento,
            declaracao=(
                "Declaro, sob as penas da Lei, que as informações prestadas neste Requerimento de "
                "Matrícula são verdadeiras, e estou ciente de que a inexatidão ou a falsidade de "
                "qualquer delas acarreta o cancelamento da matrícula, a qualquer tempo."
            ),
            correlation_id="seed-demo",
        )
        edital.refresh_from_db()

    def _encerrar_as_inscricoes(self, edital, evento_id, encerramento):
        """A Retificação que fecha o prazo do segundo Edital (`028`, FR-355).

        **Antes de distribuir, e não depois.** A distribuição exige o conjunto fechado, e o domínio
        a recusa enquanto as inscrições correm; uma Retificação publicada depois dela deixaria a
        demonstração distribuindo com o prazo ainda aberto. É por isso que a chamada mora aqui, no
        fim da composição do Edital, e não perto do passo que avalia.

        Sem vigência futura declarada: o ato vale do instante em que é publicado, e o que ele
        afirma é o término que o Edital sempre teve por intenção.
        """
        elaborador = ator("ana.elaboradora", "retificacao:elaborar", "retificacao:submeter")
        homologador = ator("bruno.homologador", "retificacao:homologar")
        publicador = ator("carla.publicadora", "retificacao:publicar")
        sufixo = f"enc-{edital.id.hex[:8]}"
        base = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
        retificacao, _ = create_retification(
            actor=elaborador,
            edital_id=edital.id,
            data={
                "baseSnapshotId": base.id,
                "justification": "Encerramento do prazo de inscrições, conforme o cronograma.",
                "changes": [
                    {
                        "targetPath": f"/schedule/id={evento_id}/endAt",
                        "operation": "REPLACE",
                        "newValue": encerramento.isoformat(),
                    }
                ],
            },
            idempotency_key=f"seed-demo-{sufixo}-elaborar",
            correlation_id=f"seed-demo-{sufixo}",
        )
        for acao, ator_da_vez in (("submeter", elaborador), ("homologar", homologador)):
            retificacao, _ = transition_retification(
                actor=ator_da_vez,
                retificacao_id=retificacao.id,
                expected_revision=retificacao.revision,
                action=acao,
                reason="Conferido.",
                idempotency_key=f"seed-demo-{sufixo}-{acao}",
                correlation_id=f"seed-demo-{sufixo}",
            )
        publish_retification(
            actor=publicador,
            retificacao_id=retificacao.id,
            expected_revision=retificacao.revision,
            autoridade_id=self.autoridades[CARGO_DO_EDITAL],
            idempotency_key=f"seed-demo-{sufixo}-publicar",
            correlation_id=f"seed-demo-{sufixo}",
        )

    def _edital_de_sorteio(self, elaborador, homologador, publicador, processo, numero, ano, agora):
        """Um **terceiro** Edital, cujo marco ordena por sorteio (021).

        **Por que um Edital próprio, e não um marco a mais nos existentes.** O método é conteúdo
        publicado do marco, e um marco que sorteia não pontua: enxertá-lo num dos Editais anteriores
        faria a demonstração exibir um certame que ordena das duas maneiras ao mesmo tempo, que não
        é coisa que exista. Os quatro Editais reais da amostra sorteiam **em vez de** pontuar.

        O período de inscrições vai de 30 a 10 dias atrás: o universo precisa estar fechado para que
        a relação possa ser congelada, e é ela o compromisso que o sorteio consome.
        """
        from processo_seletivo.editais.application.draft import replace_draft
        from processo_seletivo.processos.application.commands import add_edital

        self.stdout.write("Criando o terceiro Edital, que ordena por sorteio…")
        edital, _ = add_edital(
            actor=ator("gustavo.gestor", "edital:criar"),
            processo_id=processo.id,
            data={
                "number": numero,
                "year": ano,
                "title": f"Edital {numero}/{ano} — seleção por sorteio",
                "description": "Seleção cuja ordem é produzida por sorteio público auditável.",
            },
            idempotency_key=f"seed-demo-edital3-{processo.id.hex[:12]}",
            correlation_id="seed-demo",
        )
        # Mesmo caminho do segundo Edital, e pela mesma razão (`028`, FR-346, FR-355): publica-se
        # com o prazo aberto e encerra-se por Retificação. O universo tem de estar fechado para que
        # a relação possa ser congelada, e o ato que o fecha passa a aparecer na demonstração.
        calendario = cronograma(agora - timedelta(days=30), numero)
        encerramento = calendario[0]["endAt"]
        calendario[0]["endAt"] = agora + timedelta(days=1)
        replace_draft(
            actor=elaborador,
            edital_id=edital.id,
            expected_revision=edital.revision,
            profiles=que_atendem(perfil_de_sorteio(numero), "NOTHING"),
            schedule=calendario,
            stages=etapas(numero),
            document_requirements=documentos_exigidos(numero),
            # O método declarado uma vez, no Edital (030, FR-429). O marco acima o referencia.
            draw_method=metodo_comum_do_edital(numero),
            correlation_id="seed-demo",
        )
        edital.refresh_from_db()
        self._publicar(elaborador, homologador, publicador, edital)
        edital.refresh_from_db()
        self._encerrar_as_inscricoes(edital, calendario[0]["id"], encerramento)
        edital.refresh_from_db()
        return edital

    def _sortear(self, edital, numero, agora):
        """O ciclo inteiro da 021, pelos mesmos commands da aplicação.

        Congelar a relação, observar a ocorrência e constituir o ato — **nesta ordem**, que é a
        inversão que organiza a feature: o universo é comprometido antes de a semente existir, e o
        comando recusa o contrário.

        A fonte é o falso de teste, e ele mora no código de produção justamente para isto: um seed
        que dependesse de rede não rodaria numa máquina sem internet, e o roteiro do `quickstart`
        deixaria de ser executável (R-005).
        """
        from processo_seletivo.inscricoes.application.lista_exigida import gravar_lista_exigida
        from processo_seletivo.inscricoes.models import Inscricao
        from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada
        from processo_seletivo.sorteios.application.ocorrencia import observar_ocorrencia
        from processo_seletivo.sorteios.application.relacao import publicar_relacao
        from processo_seletivo.sorteios.application.sorteio import constituir_sorteio
        from processo_seletivo.sorteios.infrastructure.fontes.loteria_federal import FonteDeTeste
        from processo_seletivo.sorteios.models import Sorteio

        self.stdout.write("Congelando a relação, observando a ocorrência e sorteando…")
        chave = edital.id.hex[:8]
        perfil_id = f"00000000-0000-0000-00{numero}-0000000000b1"
        marco_id = f"00000000-0000-0000-00{numero}-0000000000a1"
        versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")

        # **A comissão é do Processo, e já existe.** Ela foi constituída para o segundo Edital, e
        # `paulo.presidente` já a preside: adicioná-lo de novo esbarraria em
        # `uq_membro_ativo_por_processo` — corretamente, porque uma pessoa não é membro duas vezes
        # do mesmo Processo. Um Edital novo no mesmo Processo herda a comissão que já existe, e é
        # assim num certame real.
        presidencia = ator("paulo.presidente")

        # **Elenco próprio, e não o das outras demonstrações.** Reusar as candidatas do segundo
        # Edital faria uma pessoa aparecer em dois certames com o mesmo `identity_subject`, e a
        # Área do Candidato passaria a mostrar as duas inscrições misturadas.
        sorteadas = [
            "Amanda Lisboa",
            "Bruno Tavares",
            "Camila Duarte",
            "Diego Prado",
            "Elaine Vasques",
            "Fábio Nunes",
            "Gisele Amaro",
        ]
        for indice, nome in enumerate(sorteadas, 1):
            inscricao = Inscricao.objects.create(
                created_at=agora,
                identity_subject=f"cand:sorteio-{chave}-{indice:02d}",
                edital=edital,
                profile_id=perfil_id,
                nome=nome,
                cpf="111.444.777-35",
                cpf_normalizado="11144477735",
                email=f"{nome.split()[0].lower()}.sorteio@exemplo.test",
                # Exigido no envio desde a `206`: o dado de demonstração obedece à regra do produto.
                telefone=f"(27) 99999-{indice:04d}",
            )
            Inscricao.objects.filter(pk=inscricao.pk).update(
                status=Inscricao.Status.SUBMETIDA,
                protocolo=f"INS-{edital.year}-{chave.upper()}{indice:02d}",
                submitted_at=agora,
                versao_aceita=versao,
                declaracoes_aceitas_em=agora,
                # A data do cadastro, como o envio a congela desde a `180`: sem ela, a conferência
                # de identidade da demonstração diria "não informada" em toda inscrição.
                data_nascimento=NASCIMENTO_DA_DEMONSTRACAO,
            )
            inscricao.refresh_from_db()
            # A lista do que foi pedido, como o envio grava (044): com a versão e o instante do
            # envio, que é o que o gatilho de coerência exige. Sem ela a demonstração mostraria só
            # listas reconstruídas, e a Mesa anunciaria em todas uma reconstrução que não houve.
            gravar_lista_exigida(inscricao, versao=versao, agora=agora)
            self._dar_acesso(inscricao)

        relacao = publicar_relacao(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            idempotency_key=f"seed-demo-relacao-{chave}",
            correlation_id="seed-demo",
        )
        # **Lidos do conteúdo publicado**, e não da constante: é assim que a gestão os obtém, e é
        # o que garante que a demonstração observe a ocorrência que o Edital declarou — e não uma
        # que o código tenha em mãos.
        metodo = metodo_do_sorteio(numero)
        ocorrencia = observar_ocorrencia(
            actor=presidencia,
            processo_id=edital.processo_id,
            fonte=metodo["source"],
            referencia=metodo["occurrence"],
            idempotency_key=f"seed-demo-ocorrencia-{chave}",
            correlation_id="seed-demo",
            fonte_externa=FonteDeTeste(),
        )
        declarado = constituir_sorteio(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            relacao_id=relacao["relacao"],
            ocorrencia_id=ocorrencia["ocorrencia"],
            idempotency_key=f"seed-demo-sorteio-{chave}",
            correlation_id="seed-demo",
        )
        return Sorteio.objects.get(pk=declarado["sorteio"])

    def _divulgar_resultado(self, edital, numero, agora):
        """A cadeia da 011 à 017, para que a demonstração chegue ao que o candidato lê (T072).

        **Pelos mesmos commands da aplicação**, como o resto deste arquivo: constituir a comissão,
        alocar, inscrever, avaliar, consolidar, emitir a ordem e divulgá-la. Semear a publicação
        por `INSERT` produziria uma linha que a aplicação nunca teria aceitado — sem trilha, sem
        idempotência e sem a aferição de publicabilidade —, e a demonstração passaria a mostrar um
        estado que o sistema não sabe alcançar.

        A autoridade que divulga é **outra pessoa**, com capacidade própria: `resultado:publicar`
        não decorre de `classificacao:emitir`, e a demonstração precisa tornar isso visível
        (FR-025, FR-026).
        """
        from processo_seletivo.avaliacoes.application.avaliacao import concluir
        from processo_seletivo.avaliacoes.application.distribuicao import distribuir
        from processo_seletivo.classificacao.application.calculo import calcular_ordem
        from processo_seletivo.classificacao.application.emissao import (
            assinatura_da_proposta,
            emitir_ordem,
        )
        from processo_seletivo.classificacao.models import AtoDeOrdenacao
        from processo_seletivo.comissoes.application.alocacao import alocar
        from processo_seletivo.comissoes.application.comissao import adicionar_membro
        from processo_seletivo.comissoes.domain.funcoes import Funcao
        from processo_seletivo.divulgacao.application.publicar import (
            assinatura_da_previa,
            publicar_resultado,
        )
        from processo_seletivo.divulgacao.domain.conteudo import compor
        from processo_seletivo.inscricoes.application.lista_exigida import gravar_lista_exigida
        from processo_seletivo.inscricoes.models import Inscricao
        from processo_seletivo.resultados.application.consolidacao import consolidar

        self.stdout.write("Constituindo a comissão e alocando a banca…")
        gestor = ator("gustavo.gestor", "comissao:gerir")
        # **Consolidar e emitir são atos da presidência**, e não da gestão que constituiu a
        # comissão. Os dois caminhos autorizam — `comando_de_comissao` aceita presidência **ou**
        # `comissao:gerir` —, e quem os pratica na demonstração precisa ser quem os pratica no
        # certame: sem isso, o impedimento da 018 fica indemonstrável, porque quem consolidou o
        # Resultado não é ninguém que o seletor de identidade ofereça (018, FR-039).
        presidencia = ator("paulo.presidente")
        perfil_id = f"00000000-0000-0000-00{numero}-0000000000b1"
        marco_id = f"00000000-0000-0000-00{numero}-0000000000a1"
        primeira = f"00000000-0000-0000-00{numero}-0000000000d1"
        segunda = f"00000000-0000-0000-00{numero}-0000000000d2"
        chave = edital.id.hex[:8]

        membros = {}
        for indice, (subject, funcao) in enumerate(
            [
                ("paulo.presidente", Funcao.PRESIDENTE),
                ("joana.avaliadora", Funcao.MEMBRO),
                # **Um segundo avaliador, e não um enfeite**: a reavaliação determinada por
                # recurso exige avaliador diverso do que concluiu a original — a unicidade de
                # conclusão por pessoa impede a segunda —, e sem ele o passo 9 do roteiro esbarra
                # numa garantia estrutural em vez de ser percorrido (018, FR-068).
                ("otavio.avaliador", Funcao.MEMBRO),
            ]
        ):
            membro, _ = adicionar_membro(
                actor=gestor,
                processo_id=edital.processo_id,
                identity_subject=subject,
                funcao=funcao,
                idempotency_key=f"seed-demo-membro-{chave}-{indice}",
                correlation_id="seed-demo",
            )
            membros[subject] = membro
        # **A Etapa governada entra na alocação junto com as outras duas** (029). É ela que o corte
        # governa, e sem alguém alocado ali ninguém pode habilitar — de modo que não haveria quem
        # ocupasse vaga, não haveria o que apurar, e a convocação não teria a quem chamar.
        terceira = f"00000000-0000-0000-00{numero}-0000000000d3"
        for etapa in (primeira, segunda, terceira):
            # Os **dois** avaliadores alocados nas Etapas: quem conclui a original é a Joana,
            # e o Otávio fica disponível para a reavaliação que um deferimento pode determinar.
            # Alocar só na hora seria um passo a mais no roteiro, e um passo que a presidência já
            # teria dado ao montar a banca.
            for nome in ("joana.avaliadora", "otavio.avaliador"):
                alocar(
                    actor=gestor,
                    processo_id=edital.processo_id,
                    membro_id=membros[nome].id,
                    edital_id=edital.id,
                    etapa_id=etapa,
                    idempotency_key=f"seed-demo-aloc-{chave}-{etapa[-4:]}-{nome[:6]}",
                    correlation_id="seed-demo",
                )

        self.stdout.write("Recebendo inscrições e avaliando…")
        versao = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
        candidatas = [
            ("Ana Silva", "8.5000", "9.0000"),
            ("Bruno Costa", "7.0000", "8.0000"),
            # Empate residual com a segunda: o marco não declara critério de desempate, e por isso
            # as duas permanecem empatadas — a demonstração precisa mostrar a posição compartilhada.
            ("Clara Dias", "7.0000", "8.0000"),
            # Habilitado na primeira Etapa e **sem nota na segunda**: considerado pelo ato e sem
            # posição. É ele quem torna a fronteira visível — não aparece na lista pública e vê a
            # própria situação dentro da inscrição.
            #
            # Sem Resultado em Etapa alguma ele não estaria aqui: quem não passou pela Etapa
            # eliminatória anterior não é participante da seguinte, e o ato nem o consideraria.
            ("Daniel Rocha", "7.5000", None),
            # **Eliminada na Etapa 1**, abaixo da mínima de 6,0: é ela quem o roteiro da 018 segue.
            # Fora do universo do ato, ela não aparece na lista pública — e, desde a 018, lê o
            # próprio Resultado com o motivo escrito e tem por onde recorrer (FR-014, FR-015).
            ("Elisa Moraes", "4.0000", None),
        ]
        inscricoes = []
        for indice, (nome, _, _) in enumerate(candidatas, 1):
            inscricao = Inscricao.objects.create(
                created_at=agora,
                identity_subject=f"cand:seed-{chave}-{indice:02d}",
                edital=edital,
                profile_id=perfil_id,
                nome=nome,
                cpf="111.444.777-35",
                cpf_normalizado="11144477735",
                email=f"{nome.split()[0].lower()}@exemplo.test",
                telefone=f"(27) 99999-{indice:04d}",
                modality_id=f"00000000-0000-0000-00{numero}-0000000000e1",
            )
            Inscricao.objects.filter(pk=inscricao.pk).update(
                status=Inscricao.Status.SUBMETIDA,
                protocolo=f"INS-{edital.year}-{chave.upper()}{indice:02d}",
                submitted_at=agora,
                versao_aceita=versao,
                declaracoes_aceitas_em=agora,
                # A data do cadastro, como o envio a congela desde a `180`: sem ela, a conferência
                # de identidade da demonstração diria "não informada" em toda inscrição.
                data_nascimento=NASCIMENTO_DA_DEMONSTRACAO,
            )
            inscricao.refresh_from_db()
            # A lista do que foi pedido, como o envio grava (044): com a versão e o instante do
            # envio, que é o que o gatilho de coerência exige. Sem ela a demonstração mostraria só
            # listas reconstruídas, e a Mesa anunciaria em todas uma reconstrução que não houve.
            gravar_lista_exigida(inscricao, versao=versao, agora=agora)
            self._dar_acesso(inscricao)
            inscricoes.append(inscricao)

        avaliadora = ator("joana.avaliadora")
        notas_por_inscricao = {
            inscricao.id: notas
            for inscricao, (_, *notas) in zip(inscricoes, candidatas, strict=True)
        }
        for etapa, posicao in ((primeira, 0), (segunda, 1)):
            # Só quem tem nota **nesta** Etapa entra no lote dela: distribuir alguém para depois
            # não concluir deixaria uma avaliação pendente, que é outro estado e não o que se quer
            # demonstrar aqui.
            desta_etapa = [
                inscricao
                for inscricao in inscricoes
                if notas_por_inscricao[inscricao.id][posicao] is not None
            ]
            distribuir(
                actor=gestor,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                etapa_id=etapa,
                membro_ids=[membros["joana.avaliadora"].id],
                inscricao_ids=[item.id for item in desta_etapa],
                idempotency_key=f"seed-demo-lote-{chave}-{etapa[-4:]}",
                correlation_id="seed-demo",
            )
            for inscricao in desta_etapa:
                concluir(
                    ator=avaliadora,
                    edital=edital,
                    etapa_id=etapa,
                    inscricao_id=inscricao.id,
                    pontuacao=notas_por_inscricao[inscricao.id][posicao],
                    parecer="Avaliação concluída.",
                    expected_revision=1,
                    versao_reconhecida=versao.id,
                    correlation_id="seed-demo",
                )
            consolidar(
                actor=presidencia,
                processo_id=edital.processo_id,
                edital_id=edital.id,
                etapa_id=etapa,
                inscricao_ids=[item.id for item in desta_etapa],
                idempotency_key=f"seed-demo-consolidar-{chave}-{etapa[-4:]}",
                correlation_id="seed-demo",
            )

        self.stdout.write("Emitindo a ordem classificatória da ampla concorrência…")
        # **O recorte é dito, e não herdado** (034, `FR-490`). Desde que o marco computado emite uma
        # ordem por recorte, "a ordem do marco" deixou de ser pergunta com uma resposta só: o
        # certame da semeadura tem um recorte — a ampla —, e nomeá-lo é o que impede este comando
        # de emitir num recorte por omissão no dia em que o cenário ganhar cota. Comando de
        # semeadura que quebra só reclama na próxima vez que alguém semeia.
        proposta = calcular_ordem(
            edital=edital, perfil_id=perfil_id, marco_id=marco_id, lista_id=None
        )
        emitir_ordem(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=None,
            idempotency_key=f"seed-demo-ordem-{chave}",
            correlation_id="seed-demo",
            confirmacao_do_calculo=assinatura_da_proposta(proposta, ato_vigente=None),
        )
        ato = AtoDeOrdenacao.objects.get(
            edital=edital, marco_id=marco_id, lista_id=None, sucessores__isnull=True
        )

        self.stdout.write("Divulgando o resultado…")
        publicadora = ator("paula.publicadora", "resultado:publicar")
        publicacao = publicar_resultado(
            actor=publicadora,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            marco_id=marco_id,
            ato_id=ato.id,
            natureza="PRELIMINAR",
            autoridade=self.autoridades[CARGO_DO_RESULTADO],
            confirmacao_da_previa=assinatura_da_previa(
                ato=ato, publicacao_anterior=None, projecao=compor(ato)
            ),
            idempotency_key=f"seed-demo-divulgar-{chave}",
            correlation_id="seed-demo",
        )
        self._convocar_para_a_matricula(
            edital=edital,
            perfil_id=perfil_id,
            marco_id=marco_id,
            governada=terceira,
            inscricoes=inscricoes,
            presidencia=presidencia,
            avaliadora=membros["joana.avaliadora"],
            chave=chave,
        )
        return publicacao

    def _convocar_para_a_matricula(
        self,
        *,
        edital,
        perfil_id,
        marco_id,
        governada,
        inscricoes,
        presidencia,
        avaliadora,
        chave,
    ):
        """A faixa, a apuração e a chamada — o que faltava para a demonstração chegar à matrícula.

        **O `seed_demo` não criava convocação nenhuma**, e isso não era opção de roteiro: era um
        vazio. Sem chamada praticada, o Edital que coleta o Requerimento de Matrícula *na
        convocação* nunca abre a tela para ninguém, e a `US2` inteira fica indemonstrável — o
        roteiro chegava ao resultado divulgado e parava ali.

        **Pelos mesmos commands da aplicação**, como o resto deste arquivo, e nesta ordem, que é a
        do domínio: consolidar a Etapa **governada** (só quem habilitou ali ocupa vaga), emitir a
        faixa, apurar a ocupação, e só então convocar. Pular um passo faz o seguinte recusar — e a
        recusa é a regra funcionando, não obstáculo a contornar.

        **Três habilitadas para duas vagas**, porque é a única forma de existir suplente: o alvo é
        dois e o excedente é um. É o recorte do 77/2026, e é o que torna visível a decisão que a
        `D-004` tomou — o gatilho do requerimento é a **chamada em aberto**, e não a classificação,
        justamente para que o suplente chamado depois não fique de fora.
        """
        from processo_seletivo.avaliacoes.application.avaliacao import concluir
        from processo_seletivo.avaliacoes.application.distribuicao import distribuir
        from processo_seletivo.classificacao.application.corte import calcular_corte
        from processo_seletivo.classificacao.application.emissao_do_corte import (
            assinatura_da_proposta as assinatura_do_corte,
        )
        from processo_seletivo.classificacao.application.emissao_do_corte import emitir_corte
        from processo_seletivo.convocacao.application.convocar import convocar
        from processo_seletivo.ocupacao.application.emissao import emitir_apuracao
        from processo_seletivo.publicacoes.application.selectors import effective_version
        from processo_seletivo.resultados.application.consolidacao import consolidar

        self.stdout.write("Habilitando na Etapa governada, para que haja quem ocupe vaga…")
        quem_avalia = ator("joana.avaliadora")
        habilitadas = inscricoes[:3]
        versao = effective_version(edital_id=edital.id)
        distribuir(
            actor=ator("gustavo.gestor", "comissao:gerir"),
            processo_id=edital.processo_id,
            edital_id=edital.id,
            etapa_id=governada,
            membro_ids=[avaliadora.id],
            inscricao_ids=[item.id for item in habilitadas],
            idempotency_key=f"seed-demo-lote-gov-{chave}",
            correlation_id="seed-demo",
        )
        for inscricao in habilitadas:
            concluir(
                ator=quem_avalia,
                edital=edital,
                etapa_id=governada,
                inscricao_id=inscricao.id,
                pontuacao=None,
                parecer="Documentação conferida e regular.",
                expected_revision=1,
                versao_reconhecida=versao.id,
                correlation_id="seed-demo",
                sentido="FAVORAVEL",
            )
        consolidar(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            etapa_id=governada,
            inscricao_ids=[item.id for item in habilitadas],
            idempotency_key=f"seed-demo-consolidar-gov-{chave}",
            correlation_id="seed-demo",
        )

        self.stdout.write("Emitindo a faixa de corte e apurando a ocupação…")
        corte = emitir_corte(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            idempotency_key=f"seed-demo-corte-{chave}",
            correlation_id="seed-demo",
            # **A confirmação é do cálculo que o ator viu.** Ela existe para que emitir não seja
            # um clique sobre número que mudou entre a conferência e o ato — e semear sem ela
            # exigiria contornar a guarda, que é o que este arquivo não faz.
            confirmacao_do_calculo=assinatura_do_corte(
                calcular_corte(edital=edital, perfil_id=perfil_id, marco_id=marco_id)
            ),
        )
        emitir_apuracao(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            lista_id=None,
            idempotency_key=f"seed-demo-apurar-{chave}",
            correlation_id="seed-demo",
            motivo="",
        )

        self.stdout.write("Convocando a primeira colocada…")
        convocar(
            actor=presidencia,
            processo_id=edital.processo_id,
            edital_id=edital.id,
            perfil_id=perfil_id,
            marco_id=marco_id,
            inscricao_id=habilitadas[0].id,
            especie="VAGA_INICIAL",
            fundamento="No interesse da Administração, conforme o item 8.2 do Edital.",
            idempotency_key=f"seed-demo-convocar-{chave}",
            correlation_id="seed-demo",
        )
        self._declarar_para_a_matricula(edital, habilitadas[0])
        return corte

    def _declarar_para_a_matricula(self, edital, inscricao):
        """O Requerimento de Matrícula **enviado** de quem foi chamado (031, `T036`).

        **Sem ele não há o que exportar**, e a `031` fica indemonstrável: a exportação só inclui
        requerimento enviado (`FR-434`), e recusa a geração nomeando quem falta (`FR-435`). O
        roteiro chegava à convocação e parava ali.

        **Cor indígena, de propósito** (`FR-440`, `SC-146`, `R-1`). O formato de destino não
        comporta o valor: a coluna `COR` sai vazia e a pessoa aparece **nomeada** no relatório. O
        caso precisa existir na demonstração para ser visto — e a contradição que ele expõe é do
        destino, que reserva vaga pela Modalidade `PPP`, fundada na lei que nomeia indígenas, e não
        sabe registrá-los na coluna de cor.

        **Pelos comandos da aplicação**, como o resto deste arquivo: abrir o rascunho, gravar o que
        a pessoa declara, e enviar aceitando a declaração publicada. Gravar direto no banco pularia
        o saneamento — e a demonstração passaria a exibir dado que o produto não aceitaria.
        """
        from processo_seletivo.portal.identidade import IdentidadeDoCandidato
        from processo_seletivo.publicacoes.application.selectors import effective_version
        from processo_seletivo.requerimentos.application import preencher
        from processo_seletivo.requerimentos.domain import nomes as requerimento

        self.stdout.write("Declarando o Requerimento de Matrícula de quem foi convocada…")
        identidade = IdentidadeDoCandidato(
            inscricao.identity_subject, inscricao.nome, inscricao.cpf, inscricao.email
        )
        rascunho = preencher.abrir_rascunho(inscricao=inscricao, correlation_id="seed-demo")
        preencher.gravar(
            inscricao=inscricao,
            expected_revision=rascunho.revision,
            correlation_id="seed-demo",
            dados={
                "data_de_nascimento": "1994-07-12",
                "municipio_natal": "Cariacica",
                "uf_natal": "ES",
                "nacionalidade": requerimento.BRASIL,
                "sexo": requerimento.FEMININO,
                "cor_raca": requerimento.INDIGENA,
                "estado_civil": requerimento.CASADO,
                "nome_da_mae": "Antônia Ferreira Gonçalves",
                "nome_do_pai": "",
                "rg": "0123456",
                "rg_orgao_emissor": "SSP-ES",
                "rg_expedido_em": "2015-06-01",
                "titulo_eleitoral": "0123 4567 8901",
                "zona_eleitoral": "34",
                "secao_eleitoral": "128",
                "telefone_celular": "(27) 98888-7766",
                "necessidade_especifica": "NENHUMA",
                "renda_familiar_faixa": requerimento.DE_UM_E_MEIO_A_DOIS_E_MEIO,
                "cep": "29040860",
                "logradouro": "Rua Barão de Mauá",
                "numero": "s/n",
                "bairro": "Jucutuquara",
                "municipio": "Vitória",
                "uf": "ES",
            },
        )
        versao = effective_version(edital_id=edital.id)
        preencher.enviar(
            identidade=identidade,
            inscricao=inscricao,
            versao_exibida_id=str(versao.id),
            declaracao_exibida=preencher.declaracao_publicada(versao.content),
            aceite=True,
            correlation_id="seed-demo",
        )

    def _dar_acesso(self, inscricao):
        """A identidade e a credencial de quem já se inscreveu — para que ela consiga entrar.

        **Não é atalho de demonstração**: são exatamente as linhas que o produto cria quando o
        candidato prova o controle do e-mail, e a premissa deste seed é que essas pessoas já se
        inscreveram — logo, já entraram alguma vez. Sem elas, o `identity_subject` das inscrições
        seria um valor que nenhum login produz, e a demonstração ficaria com uma tela de
        acompanhamento inalcançável: quem entrasse com o e-mail da Elisa criaria uma identidade
        nova e vazia, e a inscrição dela responderia 404 — corretamente, e para ninguém.

        A credencial nasce **verificada**, pela mesma razão: ela representa uma prova que já
        aconteceu. A alternativa seria semear o desafio de acesso pendente, que é estado de
        transição e não estado de mundo.
        """
        from processo_seletivo.identidade.domain.enderecos import canonizar
        from processo_seletivo.identidade.models import CandidateEmail, CandidateIdentity

        agora = timezone.now()
        identidade, _ = CandidateIdentity.objects.get_or_create(
            subject=inscricao.identity_subject,
            defaults={
                "nome": inscricao.nome,
                "cpf_normalizado": inscricao.cpf_normalizado,
                # A data entrou no cadastro com a `180`: sem ela, quem entra no portal com uma
                # identidade da demonstração seria levado a "Seus dados" antes de qualquer vaga.
                "data_nascimento": NASCIMENTO_DA_DEMONSTRACAO,
                "created_at": agora,
            },
        )
        if identidade.data_nascimento is None:
            # Num banco semeado antes da `180`, a identidade já existe e o `get_or_create` não a
            # completa.
            CandidateIdentity.objects.filter(pk=identidade.pk).update(
                data_nascimento=NASCIMENTO_DA_DEMONSTRACAO
            )
        CandidateEmail.objects.get_or_create(
            email_canonico=canonizar(inscricao.email),
            defaults={
                "identidade": identidade,
                "email_como_informado": inscricao.email,
                "principal": True,
                "verified_at": agora,
                "created_at": agora,
            },
        )

    def _retificar(self, edital, agora):
        """Uma vigente e outra com vigência futura, para a consulta temporal ter o que mostrar."""
        elaborador = ator("ana.elaboradora", "retificacao:elaborar", "retificacao:submeter")
        homologador = ator("bruno.homologador", "retificacao:homologar")
        publicador = ator("carla.publicadora", "retificacao:publicar")

        # As alterações nascem do conteúdo vigente, porque o caminho nomeia a entidade: o
        # identificador do Perfil e o do Evento só existem depois de o Edital ter sido publicado.
        def vagas_do_primeiro_perfil(conteudo):
            """A vaga nova entra na ampla concorrência, e os dois movimentos são um ato só.

            Desde a `027` o total e o quadro não podem divergir (FR-335): alterar `2` para `3` sem
            mover nenhuma linha publicaria um quadro que não fecha, e a conferência recusa dizendo
            os dois números. Aqui a demonstração mostra o ato completo — que é também o que ela
            precisa ensinar a quem for retificar de verdade.
            """
            perfil = conteudo["profiles"][0]
            geral = next(
                linha for linha in perfil["vacancyTable"] if linha.get("modalityId") is None
            )
            return [
                {
                    "targetPath": f"/profiles/id={perfil['id']}/immediateVacancies",
                    "operation": "REPLACE",
                    "newValue": 3,
                },
                {
                    "targetPath": (
                        f"/profiles/id={perfil['id']}/vacancyTable/id={geral['id']}"
                        "/immediateVacancies"
                    ),
                    "operation": "REPLACE",
                    "newValue": 2,
                },
            ]

        def termino_do_primeiro_evento(conteudo):
            evento = conteudo["schedule"][0]["id"]
            return [
                {
                    "targetPath": f"/schedule/id={evento}/endAt",
                    "operation": "REPLACE",
                    "newValue": (agora + timedelta(days=30)).isoformat(),
                }
            ]

        for sufixo, montar_mudancas, vigencia, motivo in (
            (
                "a",
                vagas_do_primeiro_perfil,
                None,
                "Ampliação de uma vaga imediata no perfil de docência.",
            ),
            (
                "b",
                termino_do_primeiro_evento,
                agora + timedelta(days=15),
                "Prorrogação das inscrições, vigente a partir de 15 dias.",
            ),
        ):
            self.stdout.write(f"Publicando Retificação {sufixo}…")
            base = VersaoConsolidada.objects.filter(edital=edital).latest("materialized_at")
            dados = {
                "baseSnapshotId": base.id,
                "justification": motivo,
                "changes": montar_mudancas(base.content),
            }
            if vigencia is not None:
                dados["effectiveAt"] = vigencia
            correlacao = f"seed-demo-{sufixo}"
            retificacao, _ = create_retification(
                actor=elaborador,
                edital_id=edital.id,
                data=dados,
                idempotency_key=f"seed-demo-{sufixo}-elaborar",
                correlation_id=correlacao,
            )
            for acao, ator_da_vez in (
                ("submeter", elaborador),
                ("homologar", homologador),
            ):
                retificacao, _ = transition_retification(
                    actor=ator_da_vez,
                    retificacao_id=retificacao.id,
                    expected_revision=retificacao.revision,
                    action=acao,
                    reason="Conferido.",
                    idempotency_key=f"seed-demo-{sufixo}-{acao}",
                    correlation_id=correlacao,
                )
            publish_retification(
                actor=publicador,
                retificacao_id=retificacao.id,
                expected_revision=retificacao.revision,
                autoridade_id=self.autoridades[CARGO_DO_EDITAL],
                idempotency_key=f"seed-demo-{sufixo}-publicar",
                correlation_id=correlacao,
            )

    def _resumo(self, processo, edital, publicacao=None, sorteio=None, reaproveitado=None):
        publicada = Retificacao.objects.filter(
            edital=edital, status=Retificacao.Status.PUBLICADA
        ).first()
        versoes = VersaoConsolidada.objects.filter(edital=edital).count()
        self.stdout.write(self.style.SUCCESS("\nDemonstração criada.\n"))
        self.stdout.write(f"  Processo  {processo.institutional_code}  {processo.id}")
        self.stdout.write(f"  Edital    {edital.number}/{edital.year}  {edital.id}")
        self.stdout.write(f"  Versões consolidadas: {versoes}\n")
        # **O quarto Edital precisa de endereço, ou não é percorrível** (`028`, SC-119). Ele é o
        # único que não publica, então não tem URL pública nenhuma na lista abaixo — e sem esta
        # linha a única forma de chegar até ele era consultar o banco pelo código terminado em
        # `-R`. A demonstração existe para ser percorrida, e o caso que ela acrescenta é este.
        if reaproveitado is not None:
            self.stdout.write(
                f"  Reaproveitado  {reaproveitado.number}/{reaproveitado.year}  "
                f"{reaproveitado.id}  (em elaboração — a publicação é recusada)"
            )
            self.stdout.write(
                "  Abra a composição dele, com o seletor de identidade ligado, em\n"
                f"    http://localhost:8000/gestao/editais/{reaproveitado.id}/compor/cronograma\n"
            )
        # `localhost`, e não `127.0.0.1`: o padrão de `ALLOWED_HOSTS` no código aceita só o
        # primeiro, e quem roda `runserver` sem o `.env` do compose recebe `DisallowedHost` ao
        # colar estes endereços. O README manda usar `localhost`; imprimir outra coisa aqui
        # contradizia o roteiro no ponto exato em que ele é seguido.
        self.stdout.write("Abra no navegador (consulta pública, sem autenticação):")
        for rotulo, caminho in (
            ("versão vigente", f"/api/v1/public/editais/{edital.id}/versao-vigente"),
            ("histórico", f"/api/v1/public/editais/{edital.id}/historico"),
            ("retificação", f"/api/v1/public/retificacoes/{publicada.id}" if publicada else ""),
            (
                "resultado",
                f"/selecoes/resultados/{publicacao.id}/" if publicacao else "",
            ),
            (
                "relação do sorteio",
                f"/selecoes/sorteio/relacoes/{sorteio.relacao_id}/" if sorteio else "",
            ),
            (
                "verificar o sorteio",
                f"/selecoes/sorteio/{sorteio.id}/verificar" if sorteio else "",
            ),
            (
                "manifesto do sorteio",
                f"/selecoes/sorteio/{sorteio.id}/manifesto.json" if sorteio else "",
            ),
            (
                "documento",
                f"/selecoes/resultados/{publicacao.id}/documento.pdf" if publicacao else "",
            ),
            ("saúde", "/health"),
        ):
            if caminho:
                self.stdout.write(f"  {rotulo:16} http://localhost:8000{caminho}")
