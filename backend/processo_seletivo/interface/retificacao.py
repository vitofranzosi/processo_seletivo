"""Composição de Retificação por diferença sobre o conteúdo vigente.

A Alteração Normativa do domínio é um caminho JSON Pointer com operação e valor novo. Pedir
isso a quem elabora um Edital seria transferir uma decisão de representação para quem tem um
problema administrativo. Aqui a pessoa edita o conteúdo que está vigorando, e a diferença entre
o que ela viu e o que ela deixou é traduzida nas alterações — que é o que US4 descreve como
"o conteúdo vigente ao lado da alteração proposta".

Além de alterar valores, é possível remover e acrescentar Perfis e Eventos. Isso já exigiu uma
coreografia: os REPLACE primeiro, com os índices do vigente; os REMOVE em ordem decrescente,
para que apagar um não movesse os seguintes; os ADD por último. **Ela não existe mais.** Cada
alteração nomeia a entidade de que fala, e nenhuma ordem de emissão muda o resultado.

Nada disso aparece na tela. O formulário identifica seus campos por uma **referência opaca** —
posição no formulário que o servidor acabou de gerar, não caminho normativo —, e é aqui que a
referência volta a ser caminho. Quem elabora um Edital tem um problema administrativo, não um
problema de representação (FR-019).
"""

import copy
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from uuid import NAMESPACE_URL, uuid4, uuid5

from processo_seletivo.editais.domain import cadastro_de_reserva, mutabilidade, nomes_do_sorteio
from processo_seletivo.editais.domain import contato as regra_do_contato
from processo_seletivo.editais.domain import grupos as grupos_de_prioridade
from processo_seletivo.editais.domain import secoes as catalogo
from processo_seletivo.editais.domain import validade as regra_da_validade
from processo_seletivo.editais.domain.etapas import (
    PAPEIS_DO_RESULTADO,
    PAPEL_COM_ARTIGO,
    admite_publicacao_propria,
    eventos_do_resultado,
    vinculo_do_evento,
)
from processo_seletivo.editais.domain.marcos import declara_sorteio
from processo_seletivo.editais.domain.validation import vazio_e_ausencia
from processo_seletivo.inscricoes.domain.pessoais import formatar_telefone, telefone_valido
from processo_seletivo.interface.forms import (
    opcoes_do_metodo,
    sequencia_do_formulario,
    texto_da_sequencia,
)
from processo_seletivo.interface.templatetags.interface_extras import contagem
from processo_seletivo.publicacoes.domain import vocabulario_da_regra
from processo_seletivo.publicacoes.domain.changes import ABSENT, apply_change, resolve_path
from processo_seletivo.publicacoes.infrastructure import pdf
from processo_seletivo.shared.tempo import ZONA as ZONA_INSTITUCIONAL

# A zona institucional mora em `shared/tempo.py` desde a 018: a contagem do prazo recursal é
# domínio, e domínio não importa de `interface` (T-008).
ZONA = ZONA_INSTITUCIONAL
TEXTO, INTEIRO, INSTANTE = "texto", "inteiro", "instante"
# A `006` publicou Etapas, Seções e a Regra Normativa das modalidades, e a tela ficou para trás:
# o motor endereçava os três, a interface alcançava nenhum. Estes três tipos são o que faltava
# para descrevê-los — decimal canônico, texto longo e booleano.
DECIMAL, TEXTO_LONGO, BOOLEANO = "decimal", "texto_longo", "booleano"
# O telefone de contato (238): texto que se guarda numa forma só, e em que vazio é `""`, "sem
# telefone", e não ausência.
TELEFONE = "telefone"
# O Documento Exigido trouxe o primeiro campo que **não** é escalar digitado: `profileId` e
# `modalityId` referenciam entidades do próprio conteúdo, e `null` neles significa "sem restrição"
# (009, FR-009). Digitar UUID à mão faria um erro de digitação mudar em silêncio quem precisa
# enviar o quê — que é o que `documentos.aplicaveis` decide a partir destes dois campos.
REFERENCIA = "referencia"
# O Anexo trouxe o primeiro campo que **não é digitado nem escolhido**: o artefato é um arquivo, e
# o que a Alteração carrega é a identidade dele mais o resumo — os bytes nunca viajam dentro do ato
# (020, FR-035). O campo aparece como `<input type="file">`, e o valor que atravessa as duas fases
# do formulário é a identidade do artefato que o envio criou.
ARQUIVO = "arquivo"
# A identidade de uma linha acrescentada. Não é campo de digitar: nasce no fragmento, viaja em
# campo oculto e é o que torna a confirmação repetível (020).
OCULTO = "oculto"
# Os requisitos de participação: **coleção de texto dentro de uma entidade** (026, canário 2).
#
# **A unidade endereçável é a lista inteira**, e não o item. Item de lista de texto não tem
# identidade estável — "o terceiro requisito" não é endereçar, é contar —, e um ato que diz "onde
# se lê, leia-se" precisa nomear o que substitui. O que ele pode nomear aqui é a lista.
#
# Uma linha por requisito, numa caixa de texto: é a grafia em que a lista se lê e se edita sem
# inventar controle. Linha vazia não vira requisito vazio — some, porque `""` publicado seria
# afirmação de que existe uma exigência sem texto.
LISTA_DE_TEXTO = "lista_de_texto"
# O alcance da Etapa (163, FR-6967): os códigos de Modalidade, um por linha, e a caixa **vazia** é
# "todas as inscrições" — o `null` publicado, e não a lista vazia, que a publicação recusa. É a
# diferença para `LISTA_DE_TEXTO`, em que vazio é lista vazia; por isso um tipo próprio. A lista sai
# ordenada e sem repetição, como a composição a grava (T-002).
ALCANCE = "alcance"
# A sequência de convocação (184, FR-8631): os códigos das Modalidades do Perfil, um por posição, na
# tela; as identidades, no conteúdo. A leitura e a escrita são as da composição, e as opções do
# campo são os pares (identidade, código) do Perfil, com `""` para a ampla.
SEQUENCIA = "sequencia"

# (sufixo do caminho, rótulo, tipo) — aplicado a cada Perfil e a cada Evento.
CAMPOS_PERFIL = [
    # Os requisitos de participação (026, canário 2, FR-306). **É o campo que decide quem pode
    # concorrer**, e até a `026` só se corrigia por chamada de API. A lista inteira é a unidade
    # endereçável: ver `LISTA_DE_TEXTO` acima.
    ("requirements", "Requisitos de participação", LISTA_DE_TEXTO),
    # Qual das Modalidades é a ampla concorrência (014, FR-231). Retificá-la é mudar quais recortes
    # exigem linha de quadro, e por isso é norma — não é rótulo. `REFERENCIA` porque o valor é a
    # identidade de uma Modalidade do próprio Perfil, e não texto livre.
    ("generalCompetitionModalityId", "Modalidade que é a ampla concorrência", REFERENCIA),
    ("name", "Denominação", TEXTO),
    # A descrição do Perfil (026, fase 10). Não era oferecida, e ficava de fora sem razão escrita:
    # o contrato a classificou retificável pela mesma razão de `duties` e `compensation`, que a
    # FR-016 já admitira. É o que a FR-304 obriga — o que é retificável tem caminho pela tela.
    ("description", "Descrição", TEXTO_LONGO),
    ("locality", "Localidade", TEXTO),
    # O que um Edital diz sobre a vaga também se corrige depois de publicado (FR-016). Sem estes
    # três, uma remuneração errada num Edital publicado exigiria chamada de API — o mesmo defeito
    # que o achado 03 da auditoria apontou para cotas, Etapas e seções.
    ("duties", "Atribuições", TEXTO_LONGO),
    ("workload", "Carga horária", TEXTO),
    ("compensation", "Remuneração", TEXTO),
    ("immediateVacancies", "Vagas imediatas", INTEIRO),
    ("reserveLimit", "Limite do Cadastro Reserva", INTEIRO),
    # Como este Perfil comunica a convocação (019, D-009, R-007). **Declarado aqui antes da
    # primeira emissão**, pela lição que a `025` registrou como a que não teria conserto: endereço
    # de Retificação não se conserta depois, porque publicação é ato imutável. O primeiro Edital
    # publicado com a forma declarada nasceria irretificável nela.
    #
    # `REFERENCIA`, e não texto, pelo precedente do `cutRule/tieOutcome`: são dois valores fechados,
    # e caixa de texto publicaria forma que a `019` não interpreta — convocar pela forma errada é
    # alcançar a pessoa por um canal que o Edital não prometeu.
    #
    # **Campo solto do Perfil, e não dentro de objeto**, e por isso entra em `CAMPOS_PERFIL` e não
    # num grupo condicional como o da reversão: ele está sempre no conteúdo, `None` quando não
    # declarado, e retificá-lo é alteração de campo existente — não criação de objeto.
    ("callForm", "Forma de comunicar a convocação", REFERENCIA),
    # Como a pessoa convocada atende, e o Evento (217, FR-12023). `REFERENCIA` pelas razões da forma
    # acima: respostas fechadas, e um Evento do próprio Edital.
    ("callAttendance", "Como a pessoa convocada atende", REFERENCIA),
    ("callAttendanceEventId", "Evento do Cronograma em que se atende", REFERENCIA),
]
CAMPOS_EVENTO = [
    ("description", "Descrição", TEXTO),
    ("startAt", "Início", INSTANTE),
    ("endAt", "Término", INSTANTE),
    # Onde o Evento acontece (026, canário 1, FR-305). A `021` tem como critério de aceitação uma
    # Retificação que altera o local, e a tela não tinha o campo — nem `EVENTO_PUBLICADO` tinha a
    # declaração de forma. Informar local onde não havia é **alteração de valor**, e não acréscimo
    # de campo: `location` é sempre presente, com `""` para "não declarado".
    ("location", "Local", TEXTO),
    # Qual Evento designa o período de inscrições (009). Quantos podem ser verdadeiros é coerência
    # entre itens, e quem recusa dois é a conferência de publicação — não este campo.
    ("isRegistrationPeriod", "É o período de inscrições", BOOLEANO),
    # Se a linha do Evento sai na tabela do Cronograma do PDF (144, P-1): retificável por decisão do
    # usuário, porque ocultar por engano precisa de correção formal. Alterá-lo não muda o Evento —
    # ele continua no ato e operacional —, só a tabela que o documento consolidado imprime.
    ("shownInPdf", "Sai na tabela do Cronograma do PDF", BOOLEANO),
]
# A ordem em que o cartão do Perfil **se desenha**, que é a do editor do Compor (056, FR-1038,
# D-013): o que identifica o Perfil primeiro, os Requisitos depois. `CAMPOS_PERFIL` fica na ordem
# dele porque a referência de cada campo é a posição ali (`g{grupo}c{campo}`) — reordená-lo
# renomearia todo campo do Perfil. A apresentação reordena depois de a referência ser atribuída.
ORDEM_DO_PERFIL_NO_COMPOR = (
    "name",
    "locality",
    "description",
    "workload",
    "compensation",
    "duties",
    "requirements",
    "immediateVacancies",
    "reserveLimit",
    "generalCompetitionModalityId",
    "callForm",
    "callAttendance",
    "callAttendanceEventId",
)


# A sequência de convocação (184, FR-8631), **só no Perfil que a publicou**: ela não nasce por
# Retificação (`mutabilidade.PODE_PASSAR_A_EXISTIR`). Os dois em branco a retiram do Edital.
CAMPOS_DA_SEQUENCIA = [
    ("convocationSequence/positions", "Sequência de convocação", SEQUENCIA),
    ("convocationSequence/endRule", "Depois da última posição da sequência", REFERENCIA),
]
FINS_DA_SEQUENCIA = (("RESTART", "Recomeça da primeira"), ("END", "Encerra"))
_SEQUENCIA_EM_BRANCO = {"positions": [], "endRule": None}


def _trocar_a_retirada(alteracoes, de, para):
    return [
        {**item, "newValue": copy.deepcopy(para)}
        if item["operation"] == "REPLACE"
        and item["targetPath"].endswith("/convocationSequence")
        and item.get("newValue") == de
        else item
        for item in alteracoes
    ]


def retirada_em_branco(alteracoes):
    """A sequência que o rascunho retira, como dois campos vazios, para a edição a poder devolver.

    Nula, ela tirava os campos do cartão, e a retirada só se desfazia cancelando a Retificação
    (225). Só a tela a lê assim: `retirada_nula` a devolve à forma gravada.
    """
    return _trocar_a_retirada(alteracoes, None, _SEQUENCIA_EM_BRANCO)


def retirada_nula(alteracoes):
    return _trocar_a_retirada(alteracoes, _SEQUENCIA_EM_BRANCO, None)


def na_ordem_do_compor(grupo):
    """Os campos do grupo na ordem em que se desenham; só o Perfil muda, e nenhum nome muda."""
    campos = grupo.get("campos") or []
    if grupo.get("tipo") != "Perfil":
        return campos
    posicao = {chave: indice for indice, chave in enumerate(ORDEM_DO_PERFIL_NO_COMPOR)}
    return sorted(campos, key=lambda campo: posicao.get(campo["chave"], len(posicao)))


# Título, Descrição e Declaração são **texto longo** (056, FR-1036, D-011): num campo de uma linha
# de 312 px os três saíam cortados, e no Compor a Descrição já era área de texto. `TEXTO` e
# `TEXTO_LONGO` são convertidos pelo mesmo caminho (`_converter`, `_para_formulario`) — a troca é
# de controle, e não do que se lê, se compara ou se grava. O nome do campo é posicional e não muda.
CAMPOS_RAIZ = [
    ("title", "Título do Edital", TEXTO_LONGO),
    ("description", "Descrição", TEXTO_LONGO),
    # O teto de inscrições por pessoa. **Retificável por decisão anterior**: reduzi-lo não invalida
    # quem já se inscreveu — "publicação anterior não se reescreve: quem entrou sob a norma que a
    # admitia permanece".
    ("maxInscricoesPorCandidato", "Teto de inscrições por candidato", INTEIRO),
    # Onde a convocação é publicada (217, FR-12023). As duas alterações são do mesmo ato quando se
    # passa a publicar em outro endereço, e a publicação recusa uma sem a outra.
    ("callVenue", "Onde a convocação é publicada", REFERENCIA),
    ("callVenueAddress", "Endereço em que a convocação é publicada", TEXTO),
    # O contato (238, FR-14025): o Edital publicado sem ele o declara por aqui.
    ("contactEmail", "E-mail de contato", TEXTO),
    ("contactPhone", "Telefone de contato", TELEFONE),
    ("contactPhoneIsWhatsapp", "O telefone de contato é WhatsApp", BOOLEANO),
    ("contactHours", "Horário de atendimento do contato", TEXTO),
    # O texto da declaração de veracidade do Requerimento de Matrícula (029, `D-011`). **Retificável
    # como todo texto normativo**, e sem risco para quem já aceitou: o aceite guarda o **resumo do
    # texto exibido**, de modo que corrigi-lo aqui não reescreve o que ninguém leu.
    #
    # **O momento da coleta não aparece nesta lista**, e a ausência é a decisão: ele é não
    # retificável, com razão escrita no contrato, e seu rótulo está em `ROTULO_DO_EXCLUIDO`.
    (
        "matriculationRequest/declarationText",
        "Declaração do Requerimento de Matrícula",
        TEXTO_LONGO,
    ),
]

# O método do sorteio comum ao Edital (030, FR-429). **Nove campos, e não dez**: a Etapa que
# habilita a participar do sorteio é do marco, porque depende de quais Etapas aquele marco enumera.
#
# **Oferecido só quando o Edital já o declara**, ao contrário dos dez do marco. A diferença é a
# mesma da forma da ordem: `drawMethod` do marco é objeto que todo Edital anterior ao degrau 10
# carrega **nulo**, e por isso há onde escrever; o do Edital é chave **ausente** em todo Edital
# anterior a esta feature, e ausente de propósito — acrescentá-la a snapshot publicado mudaria o
# conteúdo e o resumo dele (FR-431, SC-142).
#
# E o Edital anterior não precisa dela: cada marco dele carrega o método literal que publicou.
#: O controle de cada dado do sorteio. O nome vem da tabela única (207, FR-11141).
TIPO_DO_CAMPO_DO_SORTEIO = {
    "drawMethod/algorithm": REFERENCIA,
    "drawMethod/source": REFERENCIA,
    "drawMethod/occurrence": TEXTO,
    "drawMethod/occurrenceAt": INSTANTE,
    "drawMethod/derivation": TEXTO_LONGO,
    "drawMethod/normalization/rule": REFERENCIA,
    "drawMethod/normalization/text": TEXTO_LONGO,
    "drawMethod/substitutionRule/rule": REFERENCIA,
    "drawMethod/substitutionRule/text": TEXTO_LONGO,
    "drawMethod/qualifyingStageId": REFERENCIA,
}
CAMPOS_DO_METODO_COMUM = [
    (campo, rotulo, TIPO_DO_CAMPO_DO_SORTEIO[campo])
    for campo, rotulo in nomes_do_sorteio.campos_com_prefixo(com_habilitacao=False)
]

# A regra de validade do processo seletivo (187, FR-8936 a FR-8940). **Sempre oferecida**, como o
# método do marco: no Edital que a declara, os quatro campos a alteram — e o que pode mudar depois
# do início registrado é a conferência de domínio que decide, e não esta lista (D-009); no Edital
# legado,
# `validity` é nula, e os mesmos campos a fazem **nascer** inteira, pelo caminho de `nascendo` — que
# emite um `REPLACE` do objeto, e não de folha para dentro do nulo (FR-8940). Declarada pela metade,
# a publicação recusa, com o campo que falta.
CAMPOS_DA_VALIDADE = [
    ("validity/anchor", "Validade: de que publicação é contada", REFERENCIA),
    ("validity/duration/amount", "Validade: prazo", INTEIRO),
    ("validity/duration/unit", "Validade: unidade do prazo", REFERENCIA),
    ("validity/extension", "Validade: prorrogação", REFERENCIA),
]
OPCOES_DA_VALIDADE = {
    "validity/anchor": tuple(regra_da_validade.ROTULO_DO_MARCO.items()),
    "validity/duration/unit": (
        (regra_da_validade.MESES, "Meses"),
        (regra_da_validade.ANOS, "Anos"),
    ),
    "validity/extension": tuple(regra_da_validade.ROTULO_DA_PRORROGACAO.items()),
}

# A modalidade sem Regra Normativa não recebe os campos dela: o caminho não existiria no
# conteúdo, e endereçá-lo seria recusado por caminho inexistente. A tela oferece exatamente o
# que a gramática admite.
CAMPOS_MODALIDADE = [
    ("name", "Denominação", TEXTO),
    ("description", "Explicação para o candidato", TEXTO_LONGO),
]
# A linha do quadro de vagas (025, FR-171). `modalityId` é `REFERENCIA` e não texto pela razão que
# este módulo já escreve acima: digitar UUID à mão faria um erro de digitação mudar em silêncio o
# que a linha significa — transformar a linha da PPI na linha da PcD é publicar outra repartição.
# Vazio é a linha geral, a da ampla concorrência, e o `select` a oferece com esse nome.
CAMPOS_DA_LINHA = [
    ("immediateVacancies", "Vagas imediatas", INTEIRO),
    ("modalityId", "Lista de concorrência", REFERENCIA),
]
CAMPOS_REGRA = [
    ("normativeRule/percentage", "Percentual (%)", DECIMAL),
    ("normativeRule/foundation", "Fundamento normativo", TEXTO),
    ("normativeRule/version", "Versão do fundamento", TEXTO),
    # Desde quando o fundamento vale (026, fase 10). **`INSTANTE`, e não uma data**: o modelo é
    # `DateTimeField`, o snapshot grava `isoformat()`, e a Retificação não tem tipo `DATA` — usar
    # `INSTANTE` é o que já converte pelo fuso institucional, como `CAMPOS_EVENTO` faz com o
    # início do Evento.
    #
    # Entra junto com a versão porque os dois **são** o caminho de correção da regra de cota: a
    # Constituição manda versionar, e não corrigir o parâmetro. Sem este campo, o caminho que o
    # contrato aponta para os quatro objetos da regra estaria pela metade.
    ("normativeRule/effectiveFrom", "Vigente desde", INSTANTE),
]
# O marco não oferece `stages` nem `operation` como texto livre: a primeira é lista de identidades
# e a segunda é escolha entre formas que o motor sabe executar — retificá-las por caixa de texto
# publicaria regra que o cálculo não interpreta. O que a tela alcança aqui é o rótulo.
CAMPOS_MARCO = [
    ("name", "Denominação do marco", TEXTO),
    # Como as pontuações se combinam, e o que as torna comparáveis antes disso (015). **Escolha
    # conferida**: o motor executa duas formas de cada, e texto livre publicaria regra que o
    # cálculo não interpreta (FR-311).
    #
    # Retificá-las torna o ato de ordenação **obsoleto e recomputável** — é o que a `015` decidiu,
    # e é a razão de elas serem retificáveis apesar de mudarem o que as notas significam: a
    # consequência é tratada, e não silenciosa.
    ("operation", "Como as pontuações se combinam", REFERENCIA),
    ("normalization", "Normalização antes de combinar", REFERENCIA),
    # A prioridade por grupo (204, FR-10811). Só se oferece no Edital que declara grupos: nos
    # demais, marcá-la convidaria a uma Retificação que a publicação recusaria.
    ("groupPriority", "Prioridade por grupo", BOOLEANO),
]
# Os grupos de prioridade (204, FR-10806). Corrige-se o nome, a definição e a ordem de um grupo que
# já existe; depois da primeira inscrição enviada, `retificacoes.py` recusa o ato. A tela não
# acrescenta grupo: criar o primeiro muda a regra que decide a vaga, e é composição.
CAMPOS_GRUPO = [
    ("name", "Nome", TEXTO),
    ("definition", "Quem é do grupo", TEXTO_LONGO),
    ("position", "Ordem de prioridade", INTEIRO),
]
# Como a ordem do marco é produzida (030, FR-413). **Lista própria, e oferecida só quando o marco
# já a declara** — ao contrário dos dez campos do método, que a tela oferece sempre.
#
# A diferença está no conteúdo publicado, e não numa preferência de desenho: `drawMethod` é objeto
# que todo Edital anterior ao degrau 10 carrega **nulo**, e por isso há onde escrever. A forma da
# ordem é chave **ausente** no Edital anterior a esta feature — ausente de propósito, porque
# acrescentá-la a snapshot publicado mudaria o conteúdo e o resumo dele (FR-431, SC-142). Oferecer
# um caminho para dentro de chave que não existe seria oferecer uma recusa da gramática.
#
# **E o Edital anterior não precisa dela**: os leitores derivam da ausência o comportamento de
# sempre, que é exatamente o que ele publicou.
CAMPOS_DA_FORMA_DA_ORDEM = [
    ("orderProduction", "Como a ordem é produzida", REFERENCIA),
]
FORMAS_DA_ORDEM = (
    ("POR_PONTUACAO", "Pela pontuação combinada das Etapas"),
    ("POR_SORTEIO", "Por sorteio"),
)
# As duas formas de combinar e as duas de normalizar que o motor executa.
COMBINACOES = (("SOMA_PONDERADA", "Soma ponderada"), ("MEDIA_PONDERADA", "Média ponderada"))
NORMALIZACOES = (("NENHUMA", "Nenhuma"), ("PELA_SOMA_DOS_PESOS", "Pela soma dos pesos"))
# A janela recursal do marco (026, canário 3, FR-307). Objeto composto, com dois escalares e um
# valor de lista fechada — é o canário que obriga o desenho a tratar as duas formas.
#
# **A unidade é lista fechada, e nunca caixa de texto** (FR-311). Ela admite um valor só hoje, e
# `editais/domain/perfis` diz por quê: contar em dias úteis exigiria o calendário de dias sem
# expediente, que o Edital não publica — e contá-los sem ele produziria um prazo errado com
# aparência de exato.
#
# **A coerência entre os três é do domínio, e não daqui**: marco que declara não admitir recurso
# não tem duração a declarar, e duração precisa ser inteiro maior que zero. Quem recusa é
# `_validar_janela_recursal`, reusado — reescrever a regra na interface faria as duas envelhecerem
# separadamente.
# O arredondamento do marco (026, fase 10). **Metade do canário 4 original** — a decisão de origem
# elegia a regra classificatória como quarto canário, e a D-010 trocou pelo sorteio. A
# endereçabilidade destes dois paga parte do que a troca custou.
#
# A escala é a casa decimal da pontuação combinada, e o modo é lista fechada: `combinacao` cobra um
# entre três, e texto livre publicaria arredondamento que o cálculo não interpreta (FR-311).
CAMPOS_DO_ARREDONDAMENTO = [
    ("rounding/scale", "Casas decimais da pontuação", INTEIRO),
    ("rounding/mode", "Como arredondar", REFERENCIA),
]
# Os três modos que o cálculo executa, com as palavras que quem compõe o Edital lê.
MODOS_DE_ARREDONDAR = (
    ("MEIO_PARA_CIMA", "Meio para cima"),
    ("MEIO_PARA_PAR", "Meio para par"),
    ("TRUNCAR", "Truncar"),
)
CAMPOS_DA_JANELA = [
    ("appealWindow/admits", "Admite recurso", BOOLEANO),
    ("appealWindow/durationDays", "Prazo em dias", INTEIRO),
    ("appealWindow/unit", "Contagem do prazo", REFERENCIA),
]
# A declaração do recurso que **nasce** (048, FR-786; 209, FR-11313): a resposta e o prazo. Até a
# `209` só o prazo se oferecia, porque a janela que nascia tinha de conceder: o Edital que calava
# aceitava recurso sem prazo, e negar por Retificação retirava. Hoje o que cala é lido como "não
# cabe", nenhum ato o publica, e a Retificação precisa poder dizer qualquer das duas respostas —
# senão o Edital publicado em silêncio só teria conserto concedendo. A contagem tem uma só, e
# continua vindo do complemento em `NASCIMENTOS`.
#
# A resposta é lista fechada com vazio, e não o booleano da alteração: aquele é um `select` com
# "Não" pré-selecionado, e oferecido a objeto ausente faria toda Retificação declarar "não cabe"
# sem que ninguém pedisse.
CAMPOS_DO_NASCIMENTO_DA_JANELA = [
    ("appealWindow/admits", "Cabe recurso contra o resultado deste marco", REFERENCIA),
    ("appealWindow/durationDays", "Prazo de recurso, em dias corridos", INTEIRO),
]
CABE_RECURSO, NAO_CABE_RECURSO = "CABE", "NAO_CABE"
RESPOSTAS_DO_RECURSO = (
    (CABE_RECURSO, "Cabe recurso, no prazo informado"),
    (NAO_CABE_RECURSO, "Não cabe recurso pelo sistema"),
)


def janela_que_nasce(declarado):
    """O objeto publicado, a partir do que a tela do nascimento colheu (209, FR-11313).

    A lista devolve a opção marcada, e o conteúdo publica `admits` booleano. **O prazo sem resposta
    é "cabe"**: quem informou prazo concedeu — era o único campo da tela até a `209`. **A negativa
    não carrega prazo**, como na composição (`forms._janela_recursal`).
    """
    resposta = declarado.get("admits")
    if resposta == NAO_CABE_RECURSO:
        return {**declarado, "admits": False, "durationDays": None}
    if resposta == CABE_RECURSO or (resposta is None and declarado.get("durationDays") is not None):
        return {**declarado, "admits": True}
    return declarado


# A única contagem que o cálculo interpreta. Lista de um, e a lista existe mesmo assim: é ela que
# torna o campo uma escolha conferida, e não texto livre que publicaria prazo incontável.
UNIDADES_DO_PRAZO = (("DIAS_CORRIDOS", "Dias corridos"),)

# O método do sorteio (026, canário 4, FR-308). **Dez campos**, e é a contradição mais visível do
# produto: a `021` determina que alterá-lo é Retificação, a própria tela do sorteio manda o
# operador retificá-lo, e a Retificação não oferecia um único deles.
#
# **Quatro são escolha conferida, e não texto**: algoritmo, fonte e as duas regras identificam o
# que este sistema **executa**. Texto livre ali publicaria um nome que o motor não conhece — e
# quem reimplementasse a partir do publicado chegaria a outra ordem, concluindo, corretamente, que
# o sorteio não confere. A Etapa de habilitação é referência pela razão de sempre: UUID digitado
# muda em silêncio quem entra no sorteio.
#
# `text` ao lado de `rule` em cada par: o identificador que a máquina aplica e o terceiro
# reimplementa, e a frase publicada que a pessoa lê. Prosa sozinha não atende à FR-015 — ninguém
# executa uma frase —, e identificador sozinho não se lê no Edital.
CAMPOS_DO_METODO = [
    (campo, rotulo, TIPO_DO_CAMPO_DO_SORTEIO[campo])
    for campo, rotulo in nomes_do_sorteio.campos_com_prefixo(com_habilitacao=True)
]


# A regra de corte, alcançada **campo a campo** (014, FR-184). Os dois números e o rótulo são o que
# uma Retificação real muda: "onde se lê 10, leia-se 12".
#
# **A espécie do alvo, a Etapa governada e a política de continuação ficam de fora**, e a ausência é
# a regra — a mesma que mantém `stages` e `operation` fora do marco. Trocar a espécie do alvo por
# caixa de texto publicaria `targetKind` que o cálculo não interpreta; trocar a Etapa governada por
# um UUID digitado publicaria um corte que alimenta Etapa que não existe. Retificações assim são
# possíveis pela API, onde a aferição de publicabilidade as confere inteiras (`cut_rule_*`), e o que
# a tela oferece é o que ela consegue conferir enquanto a pessoa digita.
CAMPOS_DO_CORTE = [
    ("cutRule/targetCount", "Quantos progridem", INTEIRO),
    ("cutRule/surplusCount", "Suplentes alcançados na mesma faixa", INTEIRO),
    # **O desfecho do empate entra, e as três exclusões acima continuam de fora.** A razão delas é
    # a caixa de texto que publicaria valor não interpretável; o desfecho não tem esse problema —
    # são dois valores fechados, e `REFERENCIA` os oferece conferindo a escolha contra a lista.
    # Sem ele, o caminho que o próprio percurso da feature descreve — o empate atravessa a faixa
    # sob alvo estrito, e a comissão decide admitir o excedente — não existia pela tela, e mudar o
    # desfecho de um Edital publicado exigia chamada de API (E2E14-005).
    ("cutRule/tieOutcome", "Empate na última posição", REFERENCIA),
]
# Os dois desfechos, com as mesmas palavras da tela de composição: quem retifica escolhe entre o
# que já leu ao declarar, e não entre dois códigos.
# As duas espécies de gatilho, com as mesmas palavras da tela de composição: quem retifica escolhe
# entre o que já leu ao declarar, e não entre dois códigos.
ESPECIES_DE_REVERSAO = (
    ("ON_EXHAUSTION", "Só quando a lista reservada esgota"),
    ("ON_BALANCE", "A quantidade que ficou sem preencher"),
)
# As duas formas de comunicar a convocação, com as mesmas palavras da tela de composição (019).
# **As duas são normais**, e a amostra tem as duas: o 69/2026 (7.2) convoca por publicação; o 77, o
# 58 e o 59 (8.3) por mensagem individual, com o prazo contado do recebimento.
FORMAS_DE_CONVOCACAO = (
    ("PUBLICATION", "Por publicação"),
    ("INDIVIDUAL_MESSAGE", "Por mensagem individual à pessoa convocada"),
)
FORMAS_DE_ATENDER = tuple(vocabulario_da_regra.ROTULO_DA_FORMA_DE_ATENDER.items())
LUGARES_DA_CONVOCACAO = tuple(vocabulario_da_regra.ROTULO_DO_LUGAR.items())
# A espécie do gatilho da reversão (016, D-007). **Só entra quando o objeto existe**, como os
# campos do corte: um caminho de referência para dentro de objeto ausente não tem o que oferecer, e
# a Retificação que *cria* a declaração é acréscimo de campo, não alteração dele.
#
# `REFERENCIA` e **não** texto livre, pelo precedente literal do `cutRule/tieOutcome`: são valores
# fechados, e a referência os oferece conferindo a escolha contra a lista. Caixa de texto publicaria
# gatilho que o cálculo não interpreta — e reversão sob gatilho errado é vaga que saiu do recorte
# reservado sem fundamento.
CAMPOS_DA_REVERSAO = [
    ("vacancyReversion/kind", "Gatilho da reversão de vaga reservada", REFERENCIA),
]
DESFECHOS_DO_EMPATE = (
    ("ADMITS_SURPLUS", "Todos os empatados progridem"),
    ("STRICT", "O corte espera resolver o empate"),
)
# A regra de corte que **nasce** (048, FR-788): os seis campos, e com eles os três que a lista de
# alteração acima deixa de fora. A razão da exclusão lá é sobre **mudar** o que já foi declarado
# — a espécie do alvo trocada é outra regra, a Etapa governada trocada move quem continua —, e
# nascer não muda nada. Os três são escolha conferida contra a lista, e nunca texto: é o que a
# exclusão temia, e o que a tela de composição já faz.
#
# As palavras são as da tela de composição (`_marco.html`), para quem retifica escolher entre o que
# já leu ao declarar.
CAMPOS_DO_NASCIMENTO_DO_CORTE = [
    ("cutRule/targetKind", "Quantos progridem", REFERENCIA),
    ("cutRule/targetCount", "Alvo (só na quantidade fixa)", INTEIRO),
    ("cutRule/surplusCount", "Suplentes alcançados na mesma faixa", INTEIRO),
    ("cutRule/tieOutcome", "Empate na última posição", REFERENCIA),
    ("cutRule/governedStage", "Etapa que o corte alimenta", REFERENCIA),
    ("cutRule/continuation", "Faixa seguinte", REFERENCIA),
]
ESPECIES_DO_ALVO = (
    ("FIXED", "Uma quantidade fixa, publicada abaixo"),
    ("FROM_VACANCY_TABLE", "Quantas vagas o quadro publicar no recorte"),
)
POLITICAS_DE_CONTINUACAO = (
    ("ALLOWED", "Admite continuar além da faixa publicada"),
    ("NONE", "Não admite: a faixa é o que foi publicado"),
)
SEM_ETAPA_GOVERNADA = ("NONE", "Não governa Etapa alguma")
# **O tipo do fato não está aqui, e a ausência é a regra.** Um fato declarado como data que virasse
# número não é o mesmo fato: reinterpretar o valor já congelado seria o sistema decidindo o que a
# pessoa quis dizer. Mudar o tipo é remover um fato e acrescentar outro, e o que foi congelado sob
# o primeiro permanece legível sob a norma que o governou (015, FR-058).
CAMPOS_FATO = [("label", "Rótulo exibido ao candidato", TEXTO)]
# **A ordem é o campo que importa retificar.** Ela é a norma: reordenar critérios é mudar a regra, e
# é por identidade que cada um é alcançado — substituir a lista inteira perderia os identificadores
# que a própria Retificação endereça (015, FR-015).
CAMPOS_CRITERIO = [("order", "Ordem de aplicação", INTEIRO)]
# **Todos** os campos normativos da Etapa, e não os que alguém lembrou de listar. A lista estava
# incompleta desde a 012 — `maximumScore` e `evaluationsPerRegistration` ficaram de fora —, e o
# custo disso é publicar regra que afeta direito e só se corrige pela API (D-008.10). Fica fora o
# que não é norma: `id` é identidade, `order` é insumo da progressão e `scheduleEventId` é vínculo
# endereçado pela coleção do Cronograma. `tests/contract/test_retificacoes_api.py` guarda a lista
# contra o próximo campo que nascer.
CAMPOS_ETAPA = [
    ("name", "Nome da Etapa", TEXTO),
    ("weight", "Peso", DECIMAL),
    ("minimumScore", "Nota mínima", DECIMAL),
    ("maximumScore", "Pontuação máxima", DECIMAL),
    ("evaluationsPerRegistration", "Avaliações por inscrição", INTEIRO),
    ("eliminatory", "Eliminatória", BOOLEANO),
    ("classificatory", "Classificatória", BOOLEANO),
    ("forma", "Forma da conclusão", TEXTO),
    ("rotuloFavoravel", "Rótulo do resultado favorável", TEXTO),
    ("rotuloDesfavoravel", "Rótulo do resultado desfavorável", TEXTO),
    # O alcance (163, FR-6967, FR-6979, FR-6980): estreitar sobre inscrição já atribuída é recusado
    # na gravação e na publicação, por `retificacoes.py`.
    ("modalityCodes", "Modalidades que a Etapa alcança", ALCANCE),
    # O efeito do desfecho (164, FR-7006, FR-7020): trocá-lo depois do primeiro Resultado
    # desfavorável é recusado na gravação e na publicação, por `retificacoes.py`. A opção vazia é o
    # `null` publicado: na Etapa que não declara efeito, e na ausência, "o mesmo efeito".
    ("unfavorableOutcomeEffect", "Efeito do desfecho desfavorável", REFERENCIA),
    ("absenceEffect", "Efeito do não comparecimento", REFERENCIA),
    # A regra de deliberação (165, FR-7055, FR-7073): trocá-la depois do primeiro Resultado por
    # avaliação é recusado na gravação e na publicação, por `retificacoes.py`.
    ("deliberationRule", "Regra de deliberação", REFERENCIA),
    # A admissão do vídeo (166, FR-7104, FR-7105): acrescentá-la sem a chave, ou retirá-la depois do
    # primeiro vídeo recebido, é recusado por `retificacoes.py`.
    ("videoOption", "Admite vídeo gravado pelo candidato", BOOLEANO),
    # A publicação própria (185, FR-8713). Ligá-la, desligá-la ou trocar o Evento de um papel depois
    # de ato dependente é recusado por `retificacoes.py`; sem ato dependente, desligar desvincula os
    # Eventos — que ficam no Cronograma (D-010) —, e ligar escolhe os Eventos na linha "Publicações
    # próprias da etapa" (`NOVOS_PERIODOS_DO_RESULTADO`), como a composição (D-013).
    ("ownResultPublication", "Publicações próprias da etapa", BOOLEANO),
    # A comprovação do grupo (204, FR-10830). Só se oferece no Edital com grupos; depois do primeiro
    # Resultado na Etapa, `retificacoes.py` recusa a mudança.
    ("provesPriorityGroup", "Comprova o grupo de prioridade", BOOLEANO),
]
# **O vazio não é opção da lista, é rótulo do campo** (auditoria de 17/12/2026, B10). As três
# listas traziam a própria opção `""`, e a linha da Retificação acrescenta sempre a sua — com o
# rótulo padrão "Sem restrição". Saíam duas opções de valor vazio, as duas marcadas: o contador
# abria dizendo "9 campos alterados" sem nada tocado, e "Sem restrição" prometia, na Etapa restrita
# e eliminatória, o contrário do que o vazio grava. O que o vazio significa vai em
# `ROTULOS_DO_VAZIO_DA_ETAPA`, que a linha usa como a sua opção vazia — uma só.
REGRAS_DE_DELIBERACAO = (
    ("MAJORITY", "Favorável quando a maioria dos pareceres é favorável"),
    ("UNANIMOUS_FOR_FAVORABLE", "Favorável só quando todos os pareceres são favoráveis"),
    ("UNANIMOUS_FOR_UNFAVORABLE", "Desfavorável só quando todos os pareceres são desfavoráveis"),
)
EFEITOS_DO_DESFAVORAVEL = (
    ("RESERVE_REMOVAL", "Deixa de concorrer pela reserva e continua na ampla concorrência"),
    ("ELIMINATION", "É eliminado do processo seletivo"),
)
EFEITOS_DA_AUSENCIA = (
    ("RESERVE_REMOVAL", "Deixa de concorrer pela reserva e continua na ampla concorrência"),
    ("ELIMINATION", "É eliminado do processo seletivo"),
)
ROTULOS_DO_VAZIO_DA_ETAPA = {
    # **O vazio é "não declarada", e não um padrão** (165, D-002): na Etapa decisória com várias
    # avaliações, ela continua impedida na consolidação até que uma das três seja escolhida.
    "deliberationRule": "Não declarada",
    # **O vazio publicado não é o padrão da composição** (164, D-002): na Etapa restrita e
    # eliminatória, `null` é o acervo de antes do degrau 23, lido "elimina". Dizê-lo "Não declarado"
    # sem mais faria quem retifica escolher a eliminação achando que escolhia nada.
    "unfavorableOutcomeEffect": (
        "Não declarado (na Etapa restrita e eliminatória, lido como eliminação)"
    ),
    "absenceEffect": "O mesmo efeito do desfecho desfavorável",
}
# O barema da Etapa (146, FR-5210): todo campo do critério, com os rótulos da seção Barema da
# composição. A igualdade da soma com a máxima da Etapa não é campo — é a conferência do conteúdo
# consolidado que a cobra, e por isso acrescentar um critério pede alterar a máxima no mesmo ato.
CAMPOS_CRITERIO_DE_AVALIACAO = [
    ("name", "Critério", TEXTO),
    ("description", "Exigências e observações", TEXTO_LONGO),
    ("maximumScore", "Pontuação máxima do critério", DECIMAL),
    ("pointsPerUnit", "Pontos por unidade", DECIMAL),
    ("unitLabel", "Unidade", TEXTO),
    ("documentRequirementId", "Documento que comprova", REFERENCIA),
]
# Só o conteúdo. O catálogo de seções é fixo: título, ordem, tipo e origem divergentes são
# recusados pela verificação de topologia, e uma seção gerada nem campo de conteúdo tem.
CAMPOS_SECAO = [("content", "Texto da seção", TEXTO_LONGO)]
# O Anexo da `020`. Rótulo e ordem editorial são escalares; o artefato é arquivo. Não há campo de
# `artifactHash` para digitar: ele é derivado do artefato enviado, e oferecê-lo faria a tela pedir
# que alguém copiasse um SHA-256 à mão — e permitiria declarar um resumo que não é o dos bytes.
CAMPOS_ANEXO = [
    ("label", "Rótulo", TEXTO),
    ("order", "Ordem editorial", INTEIRO),
    ("artifactId", "Arquivo do anexo (PDF)", ARQUIVO),
]
# E2E-004. `key` fica de fora de propósito: é a identificação estável com que a inscrição já
# submetida nomeia o arquivo enviado, e trocá-la depois de publicado desligaria o documento do que
# os candidatos mandaram. O que se corrige aqui é o que a pessoa lê e a quem o documento se aplica.
CAMPOS_DOCUMENTO = [
    ("name", "Nome", TEXTO),
    ("instructions", "Instrução ao candidato", TEXTO_LONGO),
    ("required", "Obrigatório", BOOLEANO),
    ("order", "Ordem", INTEIRO),
    ("profileId", "Exigido apenas do Perfil", REFERENCIA),
    ("modalityId", "Exigido apenas da modalidade", REFERENCIA),
    # O recorte transversal (044, FR-722, R-010). Campo próprio, e não o mesmo seletor da
    # composição: cada campo daqui vira uma alteração com caminho próprio, e a gramática não tem
    # alteração que escreva dois caminhos. Trocar de exato para transversal são duas alterações no
    # mesmo ato — `modalityId` vazio e o código aqui —, e a exclusividade é conferida sobre o
    # conteúdo que resulta delas.
    ("modalityCode", "Modalidade em todos os Perfis", REFERENCIA),
    # O modelo que o Edital fornece (020, FR-020). Sem este campo, remover um Anexo apontado por um
    # requisito seria irrealizável pelo canal do ator: a regra da referência pendurada recusaria o
    # ato, e a tela não ofereceria o campo que precisa mudar junto.
    ("attachmentId", "Modelo que o Edital fornece", REFERENCIA),
    # A condição de exigência (131, FR-4456): retificável como a obrigatoriedade, e com o rótulo da
    # composição. Vazia é "incondicional".
    ("requiredWhen", "Exigido somente quando", TEXTO),
]

# ------------------------------------------------------------------------------------------------
# A autoridade sobre **quais** campos existem é do contrato de mutabilidade (026, FR-298).
#
# Estas listas continuam sendo a **apresentação** — rótulo, tipo de controle, ordem na tela —, e
# deixaram de ser a fonte de quais campos a Retificação alcança. A diferença não é de estilo: antes
# da `026`, um campo retificável que ninguém acrescentasse à lista simplesmente não existia para a
# tela, e nada acusava. Foi assim que `maximumScore` e `evaluationsPerRegistration` nasceram na
# `012` e ficaram fora até a auditoria encontrá-los.
#
# **A conferência se reparte em duas, e as duas direções têm donos diferentes**:
#
# - *nada se oferece sem decisão* — conferido aqui, na carga do módulo, e vale desde já;
# - *todo retificável é oferecido* — conferido por `tests/interface/test_campos_vem_do_contrato`,
#   que carrega o conjunto dos que ainda não têm tela e exige que ele encolha até esvaziar.
#
# A segunda não cabe aqui enquanto houver campo classificado e ainda não implementado: a produção
# passaria a carregar a lista do que falta, que é registro de trabalho e não norma.
COLECAO_DA_LISTA = {
    "CAMPOS_RAIZ": mutabilidade.RAIZ,
    "CAMPOS_DO_METODO_COMUM": mutabilidade.RAIZ,
    "CAMPOS_DA_VALIDADE": mutabilidade.RAIZ,
    "CAMPOS_PERFIL": "profiles",
    "CAMPOS_DA_REVERSAO": "profiles",
    "CAMPOS_DA_SEQUENCIA": "profiles",
    "CAMPOS_MODALIDADE": "competitionModalities",
    "CAMPOS_REGRA": "competitionModalities",
    "CAMPOS_DA_LINHA": "vacancyTable",
    "CAMPOS_FATO": "declaredFacts",
    "CAMPOS_GRUPO": "priorityGroups",
    "CAMPOS_MARCO": "classificationMilestones",
    "CAMPOS_DA_FORMA_DA_ORDEM": "classificationMilestones",
    "CAMPOS_DO_CORTE": "classificationMilestones",
    "CAMPOS_DA_JANELA": "classificationMilestones",
    "CAMPOS_DO_METODO": "classificationMilestones",
    "CAMPOS_DO_ARREDONDAMENTO": "classificationMilestones",
    "CAMPOS_CRITERIO": "tiebreakers",
    "CAMPOS_EVENTO": "schedule",
    "CAMPOS_ETAPA": "stages",
    "CAMPOS_CRITERIO_DE_AVALIACAO": "criteria",
    "CAMPOS_SECAO": "sections",
    "CAMPOS_ANEXO": "attachments",
    "CAMPOS_DOCUMENTO": "documentRequirements",
}


def _conferir_que_nada_se_oferece_sem_decisao():
    """Nenhum campo chega à tela sem estar classificado como retificável (FR-298).

    Levanta na **carga do módulo**, e não na execução de um teste: quem acrescentar um campo à
    apresentação descobre no `import` que falta a decisão — que é onde a decisão ainda é barata.
    """
    fora = []
    for nome, colecao in COLECAO_DA_LISTA.items():
        for caminho, *_ in globals()[nome]:
            decisao = mutabilidade.CONTRATO.get((colecao, caminho))
            if decisao is None:
                fora.append(f"{nome}: ({colecao}, {caminho}) não está no contrato")
            elif decisao.natureza is not mutabilidade.Natureza.RETIFICAVEL:
                fora.append(f"{nome}: ({colecao}, {caminho}) está classificado {decisao.natureza}")
    if fora:
        raise RuntimeError(
            "a tela de Retificação oferece campo que o contrato de mutabilidade não admite:\n  "
            + "\n  ".join(fora)
        )


_conferir_que_nada_se_oferece_sem_decisao()


# O que a tela oferece **quando o objeto está ausente**, por objeto que pode nascer (048, FR-803).
#
# `(coleção, objeto) → (campos, complemento fixo)`. Os campos são os que a pessoa preenche; o
# complemento é o que o nascimento declara sem perguntar, porque só tem uma resposta admitida — a
# contagem do prazo de recurso, que é sempre em dias corridos.
#
# **As listas de alteração não servem ao nascimento**, e a razão é diferente em cada objeto. A regra
# de corte nasce com três campos que depois não se trocam — espécie do alvo, Etapa governada,
# continuação —, e a guarda acima, com razão, não os admite numa lista de alteração. A declaração
# do recurso nasceria pelo booleano da tela, que é um `select` com "Não" pré-selecionado: oferecido
# para objeto ausente, toda Retificação a faria nascer com "não cabe", sem que ninguém pedisse.
#
# O registro começa vazio e cada objeto entra com a história que o oferece.
NASCIMENTOS: dict[tuple[str, str], tuple[list, dict]] = {
    ("classificationMilestones", "appealWindow"): (
        CAMPOS_DO_NASCIMENTO_DA_JANELA,
        {"unit": UNIDADES_DO_PRAZO[0][0]},
    ),
    ("classificationMilestones", "cutRule"): (CAMPOS_DO_NASCIMENTO_DO_CORTE, {}),
}


def _problemas_do_nascimento(registro):
    """O que está errado num registro de nascimento — vazio quando nada está.

    **A decisão de oferecer campo não retificável no nascimento é declarada aqui**, e não uma
    exceção silenciosa à guarda de cima: o objeto tem de ser um dos que o contrato deixa nascer, e
    todo campo tem de estar no contrato, dentro do objeto, e não ser derivado nem estrutural. Nascer
    não é alterar — a razão dos campos não retificáveis é sobre mudar o que já foi declarado.
    """
    problemas = []
    for (colecao, objeto), (campos, _complemento) in registro.items():
        pode, _razao = mutabilidade.PODE_PASSAR_A_EXISTIR.get((colecao, objeto), (False, ""))
        if not pode:
            problemas.append(f"({colecao}, {objeto}) não pode nascer por Retificação")
        for caminho, *_ in campos:
            decisao = mutabilidade.CONTRATO.get((colecao, caminho))
            if not caminho.startswith(f"{objeto}/"):
                problemas.append(f"({colecao}, {caminho}) não pertence a {objeto}")
            elif decisao is None:
                problemas.append(f"({colecao}, {caminho}) não está no contrato")
            elif decisao.natureza in (
                mutabilidade.Natureza.DERIVADO,
                mutabilidade.Natureza.ESTRUTURAL,
            ):
                problemas.append(f"({colecao}, {caminho}) está classificado {decisao.natureza}")
    return problemas


def _conferir_o_registro_de_nascimento():
    """Levanta na carga do módulo, pela razão de `_conferir_que_nada_se_oferece_sem_decisao`."""
    problemas = _problemas_do_nascimento(NASCIMENTOS)
    if problemas:
        raise RuntimeError(
            "o registro de nascimento da Retificação oferece o que o contrato não admite:\n  "
            + "\n  ".join(problemas)
        )


_conferir_o_registro_de_nascimento()


def complemento_do_nascimento(colecao, objeto):
    """O que o nascimento de `objeto` declara sem perguntar — vazio quando nada."""
    return dict(NASCIMENTOS.get((colecao, objeto), ((), {}))[1])


LISTA = "lista"
# Um Perfil ou Evento acrescentado entra no snapshot publicado; precisa nascer com a mesma
# forma que `edital_snapshot` produz, e não com um subconjunto que a consulta pública quebraria.
NOVO_PERFIL = [
    ("code", "Código", TEXTO),
    ("name", "Denominação", TEXTO),
    ("locality", "Localidade", TEXTO),
    ("description", "Descrição", TEXTO),
    ("duties", "Atribuições", TEXTO_LONGO),
    ("workload", "Carga horária", TEXTO),
    ("compensation", "Remuneração", TEXTO),
    ("immediateVacancies", "Vagas imediatas", INTEIRO),
    # Sem o limite (162, T-003): o Perfil acrescentado nasce sem cadastro de reserva, e "não há"
    # não admite número. O campo que ele oferecia publicava um Perfil incoerente.
    ("requirements", "Requisitos", LISTA),
]
# Uma linha do quadro acrescentada por Retificação (025, FR-171). **Sem ela, nenhum Edital já
# publicado poderia ganhar quadro**: todos eles foram publicados antes de a capacidade existir, e a
# coleção deles é vazia — a alteração de linha existente não alcança quem não tem linha nenhuma.
#
# `profileId` diz a **que Perfil** a linha se acrescenta, e não é campo do conteúdo publicado: a
# linha mora dentro do Perfil, e o que ele compõe aqui é o caminho da Alteração. `modalityId` vazio
# é a linha geral, a da ampla concorrência.
NOVA_LINHA_DO_QUADRO = [
    ("profileId", "Perfil", REFERENCIA),
    ("modalityId", "Lista de concorrência", REFERENCIA),
    ("immediateVacancies", "Vagas imediatas", INTEIRO),
]
NOVO_EVENTO = [
    ("type", "Tipo", TEXTO),
    ("description", "Descrição", TEXTO),
    ("startAt", "Início", INSTANTE),
    ("endAt", "Término", INSTANTE),
    # Onde o Evento acontece (021, D-008). Sem o campo aqui, a prova acrescentada seria publicada
    # sem dizer onde acontece, e o local só chegaria numa segunda Retificação — porque a identidade
    # do Evento nasce no servidor, e o ato não alcança o que ele mesmo acrescenta. Vazio é `""`,
    # "não declarado", e nunca um local institucional por padrão.
    #
    # **`isRegistrationPeriod` fica fora, por decisão** — registrada em
    # `doc/achado-evento-acrescentado-sem-local.md`: Evento que nascesse marcado disputaria a
    # designação com o período vigente, e mudar o período de inscrições é, na prática, retificar as
    # datas do Evento que já o designa.
    ("location", "Local", TEXTO),
]
# Uma Modalidade de Concorrência acrescentada a um Perfil publicado (048, FR-777, a `D-G5`). Até a
# 048 a tela dizia, com todas as letras, que Modalidades "ainda não são definidas por aqui" — e um
# Perfil publicado sem a ampla concorrência não recebia inscrição de quem não é cotista, sem
# conserto que não fosse cancelar e republicar.
#
# Os campos são os da composição (`interface/forms._modalidades`), mais duas decisões que precisam
# vir **no mesmo ato** e que os seletores de hoje não alcançam, porque leem o conteúdo vigente e a
# Modalidade nova ainda não está nele:
#
# - **ser a ampla concorrência do Perfil** — caixa de marcação, e não o `select` Sim/Não: desmarcada
#   ela não é enviada, e nada se declara por estar pré-selecionado (048, FR-785);
# - **as vagas da cota** — a linha do quadro dela. A ampla não tem linha própria: as vagas dela são
#   as da linha geral, e a publicação recusa a Modalidade ampla com linha.
#
# A identidade nasce no fragmento porque as três alterações que a linha emite a citam — a própria
# Modalidade, a declaração da ampla e a linha do quadro —, e ela precisa ser a mesma ao conferir e
# ao confirmar.
NOVA_MODALIDADE = [
    ("id", "", OCULTO),
    ("profileId", "Perfil", REFERENCIA),
    ("code", "Código", TEXTO),
    ("name", "Denominação", TEXTO),
    ("description", "Explicação para o candidato", TEXTO_LONGO),
    ("foundation", "Fundamento normativo", TEXTO),
    ("version", "Versão do fundamento", TEXTO),
    ("percentage", "Percentual (%)", DECIMAL),
    ("general", "É a ampla concorrência deste Perfil", BOOLEANO),
    ("immediateVacancies", "Vagas imediatas da cota", INTEIRO),
]
# Um critério de desempate acrescentado por Retificação (048, FR-792). Até a 048 a tela removia
# critério e não acrescentava, e trocar o critério errado era impossível: ela reduzia a regra de
# desempate, e não a corrigia (NOVO-3 do lote 5 da auditoria de consolidação).
#
# **O marco é uma escolha só, e carrega o Perfil junto** (`perfil|marco`): o caminho da Alteração
# passa pelos dois, e dois `select` encadeados deixariam escolher um marco de outro Perfil. O alvo é
# outra escolha só, como na composição (`_criterio.html`): Etapa classificatória do Edital ou fato
# declarado, e é o tipo que decide qual dos dois o critério consome.
#
# A identidade nasce no fragmento, como a do Anexo: o critério não é citado por outra alteração do
# mesmo ato, mas confirmar de novo precisa produzir o mesmo ato (020).
NOVO_CRITERIO = [
    ("id", "", OCULTO),
    ("milestone", "Marco", REFERENCIA),
    ("type", "O que o critério compara", REFERENCIA),
    ("target", "Etapa ou fato comparado", REFERENCIA),
    ("whenMissing", "Quando o valor não existe", REFERENCIA),
    ("order", "Ordem de aplicação", INTEIRO),
]
# As palavras da tela de composição (`_criterio.html`).
TIPOS_DE_CRITERIO = (
    ("MAIOR_PONTUACAO_NA_ETAPA", "Maior pontuação numa Etapa"),
    ("MAIOR_VALOR_DE_FATO", "Maior valor de um fato declarado"),
    ("MENOR_VALOR_DE_FATO", "Menor valor de um fato declarado"),
)
QUANDO_O_VALOR_NAO_EXISTE = (
    ("ULTIMO_NO_CRITERIO", "Fica por último neste critério"),
    ("CRITERIO_NAO_SE_APLICA", "O critério não se aplica"),
)
_POR_ETAPA = "MAIOR_PONTUACAO_NA_ETAPA"
_SEPARADOR = "|"
# Um critério do barema acrescentado por Retificação (146, FR-5210). A Etapa é uma escolha só,
# entre as pontuadas — a decisória não tem barema (FR-5204) —, e o caminho da Alteração passa por
# ela. Sem "por unidade" ou "direta": o conteúdo deduz a forma da presença dos pontos (D-002), e a
# linha em branco nos pontos é a pontuação atribuída pela comissão.
NOVO_CRITERIO_DE_AVALIACAO = [
    ("id", "", OCULTO),
    ("stage", "Etapa", REFERENCIA),
    ("name", "Critério", TEXTO),
    ("description", "Exigências e observações", TEXTO_LONGO),
    ("maximumScore", "Pontuação máxima do critério", DECIMAL),
    ("pointsPerUnit", "Pontos por unidade (em branco: a comissão atribui)", DECIMAL),
    ("unitLabel", "Unidade", TEXTO),
    ("documentRequirementId", "Documento que comprova", REFERENCIA),
]
#: O prefixo das linhas novas do barema. **Não** `criterio-de-avaliacao`: `_indices_novos` lê o
#: índice depois de `novo-criterio-`, e um prefixo que começasse por ele daria ao desempate uma
#: linha fantasma de índice `de`.
PREFIXO_DO_CRITERIO_DE_AVALIACAO = "barema"
# As publicações próprias de uma Etapa na Retificação (185, FR-8713, D-013). Uma linha por Etapa:
# quem retifica escolhe a Etapa e, para cada papel, um Evento do Cronograma vigente ou "Novo
# Evento", com as datas — as mesmas escolhas da composição, pelo mesmo parcial. O papel deixado em
# branco fica como está. Fora de `COLECAO_DA_LISTA`, como as demais linhas a acrescentar: o que
# nasce aqui é marca em Evento, ou Evento inteiro já marcado, e a marca é derivada (`mutabilidade`).
PREFIXO_DOS_PERIODOS_DO_RESULTADO = "periodos-do-resultado"
#: O valor de "Novo Evento neste Cronograma", o mesmo da composição. **Não** `NOVO_EVENTO`, que é o
#: nome dos campos do Evento acrescentado à mão, mais acima: o mesmo nome sobrescreveria a lista.
ESCOLHA_DE_NOVO_EVENTO = "novo"
NOVOS_PERIODOS_DO_RESULTADO = [
    ("stageId", "Etapa", REFERENCIA),
    *(
        campo
        for papel, rotulo in PAPEIS_DO_RESULTADO.items()
        for campo in (
            (f"{papel}/eventId", rotulo, REFERENCIA),
            (f"{papel}/startAt", f"{rotulo} — início do novo Evento", INSTANTE),
            (f"{papel}/endAt", f"{rotulo} — término do novo Evento", INSTANTE),
        )
    ),
]
# Um Anexo acrescentado por Retificação. O arquivo entra como os demais — enviado antes, citado
# pela identidade —, e o resumo é resolvido no servidor: nem aqui nem em lugar nenhum alguém digita
# um SHA-256 (020, FR-031, FR-035).
NOVO_ANEXO = [
    ("id", "", OCULTO),
    ("label", "Rótulo", TEXTO),
    ("order", "Ordem editorial", INTEIRO),
    ("artifactId", "Arquivo do anexo (PDF)", ARQUIVO),
]


def _ler(conteudo, caminho):
    """Valor em `caminho`, ou None quando ele não resolve.

    Delega ao próprio domínio: a resolução do seletor `id=` mora lá, e uma segunda cópia dela
    aqui divergiria da primeira no dia em que a gramática mudasse.
    """
    valor = resolve_path(conteudo, caminho)
    return None if valor is ABSENT else valor


def _encaixar(objeto, chaves, valor):
    """Grava `valor` fundo adentro de `objeto`, criando os níveis que faltarem."""
    for chave in chaves[:-1]:
        objeto = objeto.setdefault(chave, {})
    objeto[chaves[-1]] = valor


def _declarou_algo(valor):
    """Alguém escreveu alguma coisa aqui dentro? `0` e `False` contam; vazio e ausente, não."""
    if isinstance(valor, dict):
        return any(_declarou_algo(dentro) for dentro in valor.values())
    return valor is not None and valor != "" and valor != []


def _valor(item, chave):
    """Valor de `chave`, que pode atravessar objetos — `normativeRule/percentage`.

    A Regra Normativa é objeto dentro da modalidade, e não item de lista: o caminho até ela é
    composto por nomes de chave, e é assim que a gramática já a endereça.
    """
    atual = item
    for parte in chave.split("/"):
        if not isinstance(atual, dict):
            return None
        atual = atual.get(parte)
    return atual


def _linhas(bruto):
    """As linhas do que a caixa de texto mandou, com o fim de linha normalizado.

    **O navegador envia `CRLF`.** É o que a especificação do `textarea` manda, e a comparação era
    feita contra `LF`: abrir a tela e não tocar em nada emitia um `REPLACE` da lista inteira, com o
    conteúdo idêntico. Normalizar aqui é o que faz a ida e a volta se encontrarem.
    """
    return (bruto or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def _modalidades_da_sequencia(opcoes):
    """As opções do campo na forma que a composição lê; a ampla leva a identidade `AMPLA`."""
    return [{"id": identidade or "AMPLA", "code": codigo} for identidade, codigo in opcoes]


def posicoes_legiveis(valor, opcoes):
    """`1ª AMPLA; 2ª PCD` — como quem confere e quem assina leem a sequência."""
    codigos = _para_formulario(valor or [], SEQUENCIA, opcoes).split("\n") if valor else []
    return "; ".join(f"{numero}ª {codigo}" for numero, codigo in enumerate(codigos, start=1))


def opcoes_da_sequencia(perfil):
    """As Modalidades que uma posição pode nomear, em pares (identidade, código)."""
    ampla = str(perfil.get("generalCompetitionModalityId") or "")
    return tuple(
        ("" if str(modalidade["id"]) == ampla else str(modalidade["id"]), modalidade["code"])
        for modalidade in perfil.get("competitionModalities") or []
        if modalidade.get("id") and modalidade.get("code")
    )


def _mesmo_texto(anterior, novo) -> bool:
    """O formulário devolve a quebra de linha como `\\r\\n`, e o importado tem `\\n` (276)."""
    antes, depois = ("" if valor is None else str(valor) for valor in (anterior, novo))
    return antes == depois or _linhas(antes) == _linhas(depois)


def _para_formulario(valor, tipo, opcoes=()):
    if tipo == SEQUENCIA:
        return texto_da_sequencia({"positions": valor}, _modalidades_da_sequencia(opcoes))
    if tipo == BOOLEANO:
        return "1" if valor else "0"
    if tipo == ALCANCE:
        return "" if valor is None else "\n".join(sorted(str(item) for item in valor))
    if tipo == LISTA_DE_TEXTO:
        # **Item com quebra de linha dentro não tem representação nesta caixa**, e por isso ele não
        # se publica: a forma publicada declara `requirements` como lista de texto, e a conferência
        # de publicação recusa o que não for. Aqui a quebra vira espaço para que o valor **legado**
        # continue legível na tela — corrigi-lo passa a exigir escrevê-lo sem a quebra, que é o que
        # a caixa consegue afirmar.
        return "\n".join(" ".join(str(item).split()) for item in (valor or []))
    if valor is None:
        return ""
    if tipo == INSTANTE:
        # **O rascunho também passa por aqui, e não só o Edital publicado.** As pendências da
        # composição nomeiam os caminhos por este vocabulário, e o método que espera a extração
        # (116, FR-3716) é gravado com `occurrenceAt` vazio: converter sem guarda derrubava a tela
        # da Classificação logo depois de salvá-la (09/11). O que não é instante volta como veio —
        # a recusa dele é da validação, que diz o que falta; a tela só precisa abrir.
        try:
            instante = datetime.fromisoformat(str(valor))
        except ValueError:
            return str(valor)
        return instante.astimezone(ZONA).strftime("%Y-%m-%dT%H:%M")
    return str(valor)


def _descrever(descricao, identificador):
    """`autodeclaracao.pdf · 3 KB`, ou uma frase honesta quando não se sabe qual arquivo era."""
    if not identificador:
        return "—"
    dito = descricao(str(identificador)) if descricao else None
    return dito or "arquivo já publicado"


def _arquivo_de_hoje(descricao, identificador):
    """O PDF que está publicado neste campo, ou vazio quando ainda não há nenhum.

    Distinto de `_descrever`, que serve ao resumo do antes-e-depois e diz "—" onde não havia
    arquivo: aqui a ausência não é um traço a exibir, é o motivo de a tela não escrever a frase.
    """
    if not identificador:
        return ""
    return (descricao(str(identificador)) if descricao else "") or "arquivo já publicado"


# O que a opção vazia de um campo de referência **significa**, por chave. Fora daqui vale "sem
# restrição", que é o que `documentRequirements` quer dizer; na linha do quadro, o vazio é a ampla
# concorrência, e o rótulo genérico diria o oposto do que a linha afirma (025, E2E25-006).
ROTULO_DO_VAZIO = {
    "vacancyTable": {"modalityId": "Ampla concorrência"},
    # "Sem restrição" diria que o documento vale para todos, e não é o que o vazio deste campo diz:
    # diz só que ele não recorta **por código** — os outros dois campos podem estar recortando.
    "documentRequirements": {"modalityCode": "Não recorta por código"},
}


def opcoes_de_evento(conteudo):
    """Os Eventos do conteúdo publicado em que se pode atender à convocação (217, FR-12004)."""
    return tuple(
        (
            evento["id"],
            " — ".join(
                parte
                for parte in (
                    evento.get("description") or evento.get("type") or "",
                    evento.get("location") or "sem local",
                )
                if parte
            ),
        )
        for evento in conteudo.get("schedule") or []
        if isinstance(evento, dict) and evento.get("id") and evento.get("status") != "CANCELADO"
    )


def _campos_do_perfil(perfil):
    """`CAMPOS_PERFIL`, com o limite do cadastro só no Perfil legado (162, FR-6948, FR-6950).

    O Perfil publicado antes da `162` traz o número digitado, e ele continua retificável como era.
    Nos demais, o número vem do corte do marco que convoca, e se retifica pelo alvo e pelo excedente
    dele: um campo de número aqui seria a segunda fonte que a `162` removeu.
    """
    if cadastro_de_reserva.do_perfil(perfil).legado:
        return CAMPOS_PERFIL
    return [campo for campo in CAMPOS_PERFIL if campo[0] != "reserveLimit"]


def _grupo(
    titulo,
    caminho,
    item,
    campos,
    *,
    removivel=True,
    opcoes=None,
    tipo="",
    nome="",
    descricao=None,
    rotulos_do_vazio=None,
):
    """Uma linha do formulário: o que ela é, como ela se chama, e os campos que ela edita.

    `tipo` e `nome` são o mesmo `titulo` partido em dois, e existem porque a tela precisa dos
    dois separados: numa Retificação de Edital extenso são dezenas de cartões idênticos, e o que
    distingue um do outro é o **nome** — "AC — DOC-INFO" —, que numa legenda inteiriça em caixa
    alta tem o mesmo peso da categoria que se repete em todos. `titulo` continua inteiro porque é
    o que a leitura corrida usa, e é dele que sai a pergunta de confirmação da remoção.
    """
    opcoes = opcoes or {}
    return {
        "titulo": titulo,
        "tipo": tipo,
        "nome": nome or titulo,
        "caminho": caminho,
        "removivel": removivel,
        "campos": [
            {
                "caminho": f"{caminho}/{chave}",
                # A chave **relativa** ao grupo, e não só o caminho inteiro. É por ela que a
                # emissão sabe que `drawMethod/algorithm` é folha de um objeto, e qual objeto —
                # recortar o prefixo do caminho absoluto seria a mesma informação escrita duas
                # vezes, e a segunda cópia erra no dia em que o seletor mudar de forma.
                "chave": chave,
                "rotulo": rotulo,
                "tipo": tipo,
                "valor": _para_formulario(_valor(item, chave), tipo, opcoes.get(chave, ())),
                # Vazia em todo campo escalar, e é o que faz o `select` existir só onde há o que
                # escolher. A mesma tupla que a tela lê é a que o POST confere.
                "opcoes": tuple(opcoes.get(chave, ())),
                # Só o campo de arquivo tem o que dizer aqui: qual PDF está publicado hoje. Um
                # seletor de arquivo vazio não distingue "não há anexo" de "há um, e trocá-lo é
                # opcional", e era essa a pergunta de quem abre a tela com dez Anexos na frente.
                "descricao": (
                    _arquivo_de_hoje(descricao, _valor(item, chave)) if tipo == ARQUIVO else ""
                ),
                "rotulo_do_vazio": (rotulos_do_vazio or {}).get(chave, ""),
            }
            for chave, rotulo, tipo in campos
        ],
    }


def opcoes_de_aplicabilidade(conteudo):
    """A quem um Documento Exigido pode se restringir — lido do **conteúdo publicado**.

    Não de `edital.perfis`, que é a linha de elaboração: a Retificação sabe acrescentar Perfil ao
    conteúdo sem escrever de volta ali, e oferecer as opções da elaboração deixaria de fora
    justamente o Perfil que uma Retificação anterior criou. É a mesma razão pela qual a Inscrição
    guarda `profile_id` e não uma chave estrangeira.
    """
    perfis, modalidades = [], []
    for perfil in conteudo.get("profiles") or []:
        identificador = perfil.get("id")
        if not identificador:
            continue
        rotulo_do_perfil = f"{perfil.get('code', '')} — {perfil.get('name', '')}".strip(" —")
        perfis.append((identificador, rotulo_do_perfil))
        for modalidade in perfil.get("competitionModalities") or []:
            if not modalidade.get("id"):
                continue
            rotulo = f"{modalidade.get('code', '')} — {modalidade.get('name', '')}".strip(" —")
            modalidades.append((modalidade["id"], f"{rotulo_do_perfil} · {rotulo}"))
    anexos = [
        (anexo["id"], anexo.get("label") or "sem rótulo")
        for anexo in conteudo.get("attachments") or []
        if anexo.get("id")
    ]
    return {
        "profileId": perfis,
        "modalityId": modalidades,
        "modalityCode": _codigos_em_todos_os_perfis(conteudo),
        "attachmentId": anexos,
    }


def _codigos_em_todos_os_perfis(conteudo):
    """As opções do recorte transversal, do conteúdo publicado, fora a ampla (044, UX-080, FR-704).

    O mesmo rótulo da composição, com o alcance: *"Pessoas com Deficiência (PcD) — em todos os
    Perfis que a têm (16 de 16)"*. O código declarado ampla em qualquer Perfil não é oferecido.
    """
    perfis = [perfil for perfil in conteudo.get("profiles") or [] if perfil.get("id")]
    por_codigo, amplas = {}, set()
    for perfil in perfis:
        for modalidade in perfil.get("competitionModalities") or []:
            codigo = str(modalidade.get("code") or "").strip()
            if not codigo:
                continue
            if str(perfil.get("generalCompetitionModalityId") or "") == str(modalidade.get("id")):
                amplas.add(codigo)
            item = por_codigo.setdefault(codigo, [modalidade.get("name") or codigo, 0])
            item[1] += 1
    return [
        (
            codigo,
            f"{denominacao} ({codigo}) — em todos os Perfis que a têm ({quantos} de {len(perfis)})",
        )
        for codigo, (denominacao, quantos) in sorted(por_codigo.items())
        if codigo not in amplas
    ]


def opcoes_da_linha_nova(conteudo):
    """A que Perfil a linha se acrescenta, e a que lista de concorrência ela se refere.

    As Modalidades vêm rotuladas pelo Perfil a que pertencem — `P1 · PPI` —, como as opções do
    Documento Exigido já vêm: a linha precisa apontar Modalidade **do mesmo Perfil** (FR-158), e o
    rótulo é o que torna o par legível na hora de escolher. Um par incoerente não passa em silêncio:
    a publicação recusa a linha cuja Modalidade não existe no Perfil, nomeando a linha (FR-166).
    """
    aplicabilidade = opcoes_de_aplicabilidade(conteudo)
    return {
        "profileId": aplicabilidade["profileId"],
        "modalityId": aplicabilidade["modalityId"],
    }


def objeto_legivel(valor):
    """O objeto que nasce, ou o item acrescentado, dito por extenso — ou vazio, se não for um deles.

    Serve às telas de conferência do ato (048, FR-800), que leem a alteração gravada e não o
    formulário: um `cutRule` inteiro, sem `name` nem `code`, chegava a quem homologa e a quem assina
    como "—". As palavras são as mesmas que a tela de Retificação ofereceu ao declarar.
    """
    if not isinstance(valor, dict):
        return ""
    if "targetKind" in valor:
        partes = []
        for chave, rotulo, opcoes in (
            ("targetKind", "Quantos progridem", ESPECIES_DO_ALVO),
            ("targetCount", "Alvo", ()),
            ("surplusCount", "Suplentes", ()),
            ("tieOutcome", "Empate", DESFECHOS_DO_EMPATE),
            ("continuation", "Faixa seguinte", POLITICAS_DE_CONTINUACAO),
        ):
            if valor.get(chave) is not None:
                partes.append(f"{rotulo}: {dict(opcoes).get(valor[chave], valor[chave])}")
        return "; ".join(partes)
    if "admits" in valor and "durationDays" in valor:
        if not valor.get("admits"):
            return "Não cabe recurso"
        return f"Cabe recurso em {valor.get('durationDays')} dia(s) corrido(s)"
    if set(valor) == {"kind"}:
        return dict(ESPECIES_DE_REVERSAO).get(valor["kind"], valor["kind"])
    if "immediateVacancies" in valor and "modalityId" in valor:
        # A linha do quadro acrescentada: sem isto, a tela do ato a dizia "—" — defeito anterior à
        # 048, que ela torna mais visível, porque a cota acrescentada leva a linha junto.
        return f"{valor.get('immediateVacancies')} vaga(s)"
    if "whenMissing" in valor and "order" in valor:
        tipo = dict(TIPOS_DE_CRITERIO).get(valor.get("type"), valor.get("type"))
        return f"{valor.get('order')} — {tipo}"
    return ""


def opcoes_da_modalidade_nova(conteudo):
    """Os Perfis a que a Modalidade pode ser acrescentada — os do conteúdo **vigente** (048)."""
    return {"profileId": opcoes_de_aplicabilidade(conteudo)["profileId"]}


def _identidade_derivada(modalidade_id, parte):
    """Identidade estável de algo que a Modalidade acrescentada leva consigo.

    Derivada, e não sorteada: `diferencas` roda ao conferir e de novo ao confirmar, e uma identidade
    nova a cada chamada mudaria o ato sob a mesma chave de idempotência — a segunda tentativa seria
    recusada por conflito em vez de devolver a primeira (a razão que já decidiu o Anexo, 020).
    """
    return str(uuid5(NAMESPACE_URL, f"retificacao/modalidade/{modalidade_id}/{parte}"))


def _modalidade_nova(valores, conteudo, codigos_por_perfil):
    """As alterações que uma Modalidade acrescentada emite, e as linhas do resumo — ou a recusa.

    Valida com `validar_modalidade`, a mesma função que a aplicação chama de novo no ato (048,
    FR-778): a recusa vem **ao conferir**. `codigos_por_perfil` carrega os códigos vigentes de cada
    Perfil mais os das Modalidades acrescentadas antes, neste mesmo ato.
    """
    from processo_seletivo.editais.domain.perfis import ProfileValidationError, validar_modalidade

    perfil_id = valores.get("profileId")
    if not perfil_id:
        raise ValueError("Perfil: diga a que Perfil a Modalidade se acrescenta.")
    identidade = str(valores.get("id") or uuid4())
    regra = None
    if valores.get("foundation") or valores.get("version") or valores.get("percentage"):
        # Como a composição monta (`interface/forms._modalidades`): a regra existe quando há o que
        # ela declare, e os quatro parâmetros opacos nascem vazios, como o modelo os cria.
        regra = {
            "id": _identidade_derivada(identidade, "normativeRule"),
            "foundation": valores.get("foundation") or "",
            "version": valores.get("version") or "",
            "percentage": valores.get("percentage"),
            "calculation": {},
            "rounding": {},
            "distribution": {},
            "callRules": {},
            "effectiveFrom": None,
        }
    modalidade = {
        "id": identidade,
        "code": valores.get("code") or "",
        "name": valores.get("name") or "",
        "description": valores.get("description") or "",
        "normativeRule": regra,
    }
    codigos = codigos_por_perfil.setdefault(perfil_id, set())
    try:
        validar_modalidade(modalidade, codigos_do_perfil=codigos)
    except ProfileValidationError as exc:
        raise ValueError(f"Modalidade acrescentada: {exc}") from exc
    codigos.add(modalidade["code"])
    vagas = valores.get("immediateVacancies")
    ampla = bool(valores.get("general"))
    if ampla and vagas is not None:
        raise ValueError(
            f"Modalidade {modalidade['code']}: a ampla concorrência não tem linha própria — as "
            "vagas dela são as da linha geral do quadro. Deixe as vagas em branco, ou desmarque a "
            "ampla."
        )
    base = f"/profiles/id={perfil_id}"
    grupo = f"Modalidade {modalidade['code']}"
    alteracoes = [
        {
            "targetPath": f"{base}/competitionModalities/-",
            "operation": "ADD",
            "newValue": modalidade,
        }
    ]
    resumo = [
        {
            "grupo": grupo,
            "rotulo": "Acréscimo",
            "antes": "—",
            "depois": f"{modalidade['code']} — {modalidade['name']}".strip(" —"),
        }
    ]
    if ampla:
        alteracoes.append(
            {
                "targetPath": f"{base}/generalCompetitionModalityId",
                "operation": "REPLACE",
                "newValue": identidade,
            }
        )
        resumo.append(
            {
                "grupo": grupo,
                "rotulo": "Ampla concorrência do Perfil",
                "antes": "—",
                "depois": modalidade["name"] or modalidade["code"],
            }
        )
    if vagas is not None:
        alteracoes.append(
            {
                "targetPath": f"{base}/vacancyTable/-",
                "operation": "ADD",
                "newValue": {
                    "id": _identidade_derivada(identidade, "vacancyTable"),
                    "modalityId": identidade,
                    "immediateVacancies": vagas,
                },
            }
        )
        resumo.append(
            {
                "grupo": f"Linha do quadro {modalidade['code']}",
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": contagem(vagas, "vaga,vagas"),
            }
        )
    return alteracoes, resumo


def _codigos_que_continuam(conteudo, removidos):
    """Os códigos das Modalidades vigentes de cada Perfil, fora as marcadas para remover."""
    codigos = {}
    for perfil in conteudo.get("profiles") or []:
        base = f"/profiles/id={perfil.get('id')}"
        codigos[perfil.get("id")] = {
            modalidade.get("code")
            for modalidade in perfil.get("competitionModalities") or []
            if f"{base}/competitionModalities/id={modalidade.get('id')}" not in removidos
        }
    return codigos


def opcoes_do_criterio_novo(conteudo):
    """O que o critério acrescentado pode escolher — lido do conteúdo **vigente** (048).

    O alvo junta as Etapas classificatórias do Edital, que são as que a composição oferece, e os
    fatos de **todos** os Perfis, rotulados pelo Perfil: a conferência de que o fato é do Perfil do
    marco escolhido acontece em `diferencas`, porque só ali se sabe qual marco foi escolhido.
    """
    marcos, fatos = [], []
    for perfil in conteudo.get("profiles") or []:
        do_perfil = f"{perfil.get('code', '')} — {perfil.get('name', '')}".strip(" —")
        for marco in perfil.get("classificationMilestones") or []:
            if perfil.get("id") and marco.get("id"):
                nome = marco.get("name") or marco.get("code") or ""
                marcos.append((f"{perfil['id']}{_SEPARADOR}{marco['id']}", f"{do_perfil} · {nome}"))
        for fato in perfil.get("declaredFacts") or []:
            if fato.get("id"):
                rotulo = fato.get("label") or fato.get("code") or ""
                fatos.append((f"fato{_SEPARADOR}{fato['id']}", f"Fato: {do_perfil} · {rotulo}"))
    etapas = [
        (f"etapa{_SEPARADOR}{etapa['id']}", f"Pontuação na Etapa {etapa.get('name', '')}")
        for etapa in conteudo.get("stages") or []
        if etapa.get("id") and etapa.get("classificatory")
    ]
    return {
        "milestone": tuple(marcos),
        "type": TIPOS_DE_CRITERIO,
        "target": tuple(etapas + fatos),
        "whenMissing": QUANDO_O_VALOR_NAO_EXISTE,
    }


def opcoes_do_barema(conteudo):
    """O documento que comprova um critério do barema — lido do conteúdo **vigente** (146).

    Todos os documentos da inscrição, e não só os que valem para toda inscrição: o `select` é
    conferido contra estas opções, e o critério cujo documento ganhou restrição precisa continuar
    reexibível para ser corrigido. Quem recusa o documento restrito é a conferência do conteúdo
    consolidado (D-010). A leitura e o rótulo são os da composição (`documentos_do_barema`).
    """
    from processo_seletivo.editais.domain.documentos import documentos_do_barema

    return {
        "documentRequirementId": tuple(
            (documento.id, documento.rotulo)
            for documento in documentos_do_barema(conteudo.get("documentRequirements"))
        )
    }


def opcoes_dos_periodos_do_resultado(conteudo):
    """As Etapas e os Eventos que a linha "Publicações próprias da etapa" oferece (D-013, D-016).

    As Etapas admitidas, ou que já declaram a publicação própria — para trocar o Evento de um papel.
    Os Eventos, em ordem cronológica, sem os que já cumprem outra função: o período de inscrições e
    a execução de uma Etapa. O já associado a um papel fica, com o papel e a Etapa no rótulo, para a
    troca de papéis dentro da mesma Etapa, que a composição também permite. A linha não sabe a Etapa
    antes do envio; a recusa do Evento de outra Etapa é de `_eventos_da_publicacao_propria`.
    """
    etapas = [etapa for etapa in conteudo.get("stages") or [] if isinstance(etapa, dict)]
    execucoes = {
        str(etapa.get("scheduleEventId")) for etapa in etapas if etapa.get("scheduleEventId")
    }
    eventos = sorted(
        (
            evento
            for evento in conteudo.get("schedule") or []
            if isinstance(evento, dict)
            and not evento.get("isRegistrationPeriod")
            and str(evento.get("id")) not in execucoes
            and evento.get("status") != "CANCELADO"
        ),
        key=lambda evento: (str(evento.get("startAt") or ""), evento.get("order") or 0),
    )
    nomes = {str(etapa.get("id")): etapa.get("name") or "" for etapa in etapas}
    escolhas = (
        *((str(evento["id"]), _rotulo_do_evento(evento, nomes)) for evento in eventos),
        (ESCOLHA_DE_NOVO_EVENTO, "Novo Evento neste Cronograma"),
    )
    return {
        "stageId": tuple(
            (str(etapa["id"]), etapa.get("name") or "")
            for etapa in etapas
            if etapa.get("id")
            and (admite_publicacao_propria(etapa) or etapa.get("ownResultPublication") is True)
        ),
        **{f"{papel}/eventId": escolhas for papel in PAPEIS_DO_RESULTADO},
    }


def _rotulo_do_evento(evento, nomes_das_etapas=None):
    """O rótulo da composição: "tipo · início[ a fim] — descrição" (185, FR-8717).

    O Evento já associado diz a que papel e a que Etapa (D-013): ele é oferecido para trocar papéis
    dentro da mesma Etapa — o que a composição também permite —, e quem o escolhe para outra Etapa
    precisa ver que ele já tem dono antes de ler a recusa.
    """
    from processo_seletivo.shared.tempo import ZONA

    def legivel(texto):
        try:
            return datetime.fromisoformat(str(texto)).astimezone(ZONA).strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError):
            return ""

    inicio, fim = legivel(evento.get("startAt")), legivel(evento.get("endAt"))
    quando = f"{inicio} a {fim}" if inicio and fim else inicio
    descricao = evento.get("description") or ""
    rotulo = f"{evento.get('type') or ''} · {quando}" + (f" — {descricao}" if descricao else "")
    vinculo = vinculo_do_evento(evento)
    if vinculo is not None:
        etapa = (nomes_das_etapas or {}).get(vinculo[0], "")
        rotulo += f" (hoje: {PAPEIS_DO_RESULTADO[vinculo[1]].lower()} da Etapa {etapa})"
    return rotulo


def opcoes_do_criterio_de_avaliacao_novo(conteudo):
    """As Etapas pontuadas e os documentos, para o critério acrescentado (146)."""
    etapas = tuple(
        (str(etapa["id"]), etapa.get("name") or "")
        for etapa in conteudo.get("stages") or []
        if isinstance(etapa, dict) and etapa.get("id") and etapa.get("forma") != "DECISORIA"
    )
    return {"stage": etapas, **opcoes_do_barema(conteudo)}


def _criterio_de_avaliacao_novo(valores):
    """O critério que a linha declara, com o caminho em que ele entra (146, FR-5210).

    Na forma publicada inteira — `CRITERIO_PUBLICADO` exige toda chave —, e a coerência (soma,
    unidade com pontos, documento da inscrição) fica para a conferência do conteúdo consolidado,
    que é a mesma da gravação do rascunho.
    """
    etapa = valores.get("stage")
    if not etapa:
        raise ValueError("Etapa: diga a que Etapa o critério do barema se acrescenta.")
    criterio = {
        "id": str(valores.get("id") or uuid4()),
        "name": valores.get("name") or "",
        "description": valores.get("description") or "",
        "maximumScore": valores.get("maximumScore"),
        "pointsPerUnit": valores.get("pointsPerUnit"),
        "unitLabel": valores.get("unitLabel") or None,
        "documentRequirementId": valores.get("documentRequirementId") or None,
    }
    if criterio["maximumScore"] is None:
        raise ValueError("Pontuação máxima do critério: o critério acrescentado precisa dela.")
    return f"/stages/id={etapa}/criteria/-", criterio


def _criterio_novo(valores, conteudo, ordens_por_marco):
    """O critério que a linha declara, com o caminho em que ele entra — ou a recusa que o impede.

    Valida com `validar_criterio`, a mesma função que a aplicação chama no ato (048, FR-793): a
    recusa vem **ao conferir**, e não só ao confirmar. `ordens_por_marco` carrega as ordens que
    **continuam** em cada marco — as vigentes, menos as dos critérios marcados para remover, mais as
    dos acrescentados antes neste mesmo ato.
    """
    from processo_seletivo.editais.domain.perfis import ProfileValidationError, validar_criterio

    escolhido = valores.get("milestone") or ""
    if _SEPARADOR not in escolhido:
        raise ValueError("Marco: diga a que marco o critério de desempate se acrescenta.")
    perfil_id, marco_id = escolhido.split(_SEPARADOR, 1)
    tipo = valores.get("type")
    especie, _, alvo = (valores.get("target") or "").partition(_SEPARADOR)
    if especie == "fato":
        perfil = next(p for p in conteudo.get("profiles") or [] if p.get("id") == perfil_id)
        if alvo not in {str(f.get("id")) for f in perfil.get("declaredFacts") or []}:
            raise ValueError(
                "Etapa ou fato comparado: o fato escolhido não é declarado pelo Perfil deste marco."
            )
    parametros = {}
    if alvo and (especie == "etapa") == (tipo == _POR_ETAPA):
        parametros = {"stageId": alvo} if especie == "etapa" else {"factId": alvo}
    criterio = {
        "id": str(valores.get("id") or uuid4()),
        "order": valores.get("order"),
        "type": tipo,
        "parameters": parametros,
        "whenMissing": valores.get("whenMissing"),
    }
    ordens = ordens_por_marco.setdefault(marco_id, set())
    try:
        validar_criterio(criterio, ordens_do_marco=ordens)
    except ProfileValidationError as exc:
        raise ValueError(f"Critério de desempate acrescentado: {exc}") from exc
    ordens.add(criterio["order"])
    caminho = f"/profiles/id={perfil_id}/classificationMilestones/id={marco_id}/tiebreakers/-"
    return caminho, criterio


def _ordens_que_continuam(conteudo, removidos):
    """As ordens dos critérios vigentes de cada marco, fora os marcados para remover."""
    ordens = {}
    for perfil in conteudo.get("profiles") or []:
        for marco in perfil.get("classificationMilestones") or []:
            base = f"/profiles/id={perfil.get('id')}/classificationMilestones/id={marco.get('id')}"
            ordens[str(marco.get("id"))] = {
                criterio.get("order")
                for criterio in marco.get("tiebreakers") or []
                if f"{base}/tiebreakers/id={criterio.get('id')}" not in removidos
            }
    return ordens


def _referenciar(grupos):
    """Dá a cada grupo e a cada campo o nome pelo qual o formulário os chama.

    A referência é a posição no formulário — `g2c3` —, e não o caminho normativo. É a primeira
    das duas condições de FR-019: o HTML entregue não contém caminho algum. Ela vale só para o
    par requisição/resposta que a gerou, porque o POST reconstrói os mesmos grupos a partir da
    mesma versão base.
    """
    for ordem_grupo, grupo in enumerate(grupos, 1):
        grupo["referencia"] = f"g{ordem_grupo}"
        # A tela precisa saber se a linha pode ser removida sem precisar olhar o caminho — que
        # é justamente o que ela não deve receber. Seção não é removível: o catálogo é fixo, e
        # oferecer a marcação seria oferecer o que a publicação recusa.
        grupo["removivel"] = grupo["removivel"] and bool(grupo["caminho"])
        for ordem_campo, campo in enumerate(grupo["campos"], 1):
            campo["referencia"] = f"g{ordem_grupo}c{ordem_campo}"
    return grupos


def campos_editaveis(conteudo, *, descricao_do_artefato=None):
    """Campos que uma Retificação pode alterar, agrupados como a pessoa os enxerga.

    **Nenhum padrão e nenhuma derivação entram por aqui** (030, FR-421). O valor de cada campo sai
    do conteúdo **publicado**, e nada nesta função o completa: o arredondamento padrão do marco
    novo e a identidade derivada do Perfil moram em `interface/views._marco_novo`, que só o
    fragmento de criação chama. Um Edital publicado antes da `030` entra em Retificação com o
    arredondamento que ele publicou, e a proposta não inclui campo que ninguém pediu para corrigir
    — a autoridade assinaria a mudança sem que ninguém a tivesse decidido.

    A garantia é estrutural, e `tests/integration/editais/test_derivacao_nao_alcanca_o_declarado`
    a declara: esta tela alcança os campos do que já existe, e não há fragmento que acrescente
    marco a uma Retificação.

    Cobre tudo o que o conteúdo publicado carrega e a gramática endereça. A `006` publicou
    Etapas, Seções e a Regra Normativa e não trouxe nenhuma das três para cá; corrigir uma cota
    depois de publicada exigia chamada de API, o que a Constituição não admite como jornada
    concluída.

    A **ordem** desta lista é o que numera as referências (`g7c2`), e o POST reconstrói a mesma
    lista para traduzi-las de volta. Ela não pode mudar entre o GET e o POST — e é por isso que
    a divisão em seções que a tela exibe é feita depois, por `agrupar_em_secoes`, sobre esta
    lista já numerada, e não reordenando-a.

    `descricao_do_artefato` é opcional porque quem só traduz referência em caminho — o POST — não
    precisa nomear arquivo nenhum: a descrição serve à tela, e consultá-la no POST seria uma ida
    ao banco por Anexo para produzir texto que ninguém lê.
    """
    grupos = [
        _grupo(
            "Edital",
            "",
            conteudo,
            CAMPOS_RAIZ
            + CAMPOS_DA_VALIDADE
            + (CAMPOS_DO_METODO_COMUM if isinstance(conteudo.get("drawMethod"), dict) else []),
            removivel=False,
            tipo="Edital",
            opcoes={
                **opcoes_do_metodo(),
                **OPCOES_DA_VALIDADE,
                "callVenue": LUGARES_DA_CONVOCACAO,
            },
            rotulos_do_vazio={
                "callVenue": "Não declarado — quem convoca responde em cada ato",
                "contactPhone": "Em branco, o Edital fica sem telefone de contato",
                "contactHours": "Em branco, o Edital não diz o horário de atendimento",
                "validity/anchor": "Não estruturada — a validade fica só no texto do Edital",
                "validity/duration/unit": "Não declarada",
                "validity/extension": "Não declarada",
                "drawMethod/algorithm": "Não declarado — o sorteio não terá como ser feito",
                "drawMethod/source": "Não declarada — a semente não terá origem",
                "drawMethod/normalization/rule": "Não declarada — a semente não se produz",
                "drawMethod/substitutionRule/rule": "Não declarada — a publicação será impedida",
            },
        )
    ]

    com_grupos = grupos_de_prioridade.tem_grupos(conteudo)
    # Sem remover e sem acrescentar pela tela: ficar com um grupo só a publicação recusa, e a ordem
    # se corrige pela posição (204, FR-10806).
    for grupo in grupos_de_prioridade.do_edital(conteudo):
        nome = f"{grupo.get('position', '')} — {grupo.get('name', '')}".strip(" —")
        grupos.append(
            _grupo(
                f"Grupo de prioridade {nome}",
                f"/{grupos_de_prioridade.CHAVE_DA_RAIZ}/id={grupo.get('id', '')}",
                grupo,
                CAMPOS_GRUPO,
                removivel=False,
                tipo="Grupo de prioridade",
                nome=nome,
            )
        )

    eventos_do_atendimento = opcoes_de_evento(conteudo)
    for perfil in conteudo.get("profiles") or []:
        caminho = f"/profiles/id={perfil.get('id', '')}"
        nome_do_perfil = f"{perfil.get('code', '')} — {perfil.get('name', '')}".strip(" —")
        # As Modalidades **deste** Perfil, e não as do Edital. Servem a dois campos de referência —
        # a ampla concorrência declarada pelo Perfil e a `modalityId` de cada linha do quadro —, e
        # por isso são calculadas antes do primeiro grupo que as usa.
        modalidades_do_perfil = [
            (
                modalidade["id"],
                f"{modalidade.get('code', '')} — {modalidade.get('name', '')}".strip(" —"),
            )
            for modalidade in perfil.get("competitionModalities") or []
            if modalidade.get("id")
        ]
        grupos.append(
            _grupo(
                f"Perfil {nome_do_perfil}",
                caminho,
                perfil,
                # **Sempre**, e não só quando o Perfil já reverte (048, FR-791). A espécie é o único
                # campo da reversão, e ela nasce inteira no mesmo campo que a corrige: o vazio é
                # "este Edital não reverte", e nada nasce enquanto ele fica ali. Até a 048 o campo
                # só aparecia com o objeto declarado, e o Perfil publicado sem reversão não tinha
                # como declará-la pela tela (G16-001).
                _campos_do_perfil(perfil)
                + CAMPOS_DA_REVERSAO
                + (
                    CAMPOS_DA_SEQUENCIA
                    if isinstance(perfil.get("convocationSequence"), dict)
                    else []
                ),
                tipo="Perfil",
                nome=nome_do_perfil,
                # **Sem isto o seletor nasce vazio**, e um campo de referência sem opção não
                # oferece nada e ainda apaga a declaração vigente ao ser submetido em branco: a
                # tela mostraria só o rótulo do vazio, e retificar qualquer outro campo do Perfil
                # levaria junto a ampla concorrência declarada (014, FR-231, FR-238).
                opcoes={
                    "generalCompetitionModalityId": modalidades_do_perfil,
                    "vacancyReversion/kind": ESPECIES_DE_REVERSAO,
                    "convocationSequence/positions": opcoes_da_sequencia(perfil),
                    "convocationSequence/endRule": FINS_DA_SEQUENCIA,
                    "callForm": FORMAS_DE_CONVOCACAO,
                    "callAttendance": FORMAS_DE_ATENDER,
                    "callAttendanceEventId": eventos_do_atendimento,
                },
                rotulos_do_vazio={
                    "generalCompetitionModalityId": (
                        "Nenhuma — a ampla concorrência é só a linha geral do quadro"
                    ),
                    # O vazio existe porque o `select` de referência sempre o desenha. Dizer o que
                    # ele provoca é o mínimo: sem gatilho, a reversão declarada não publica — e a
                    # ausência do objeto inteiro é "este Edital não reverte" (016, FR-251).
                    "vacancyReversion/kind": "Nenhum — este Edital não reverte vaga reservada",
                    "convocationSequence/endRule": "Sem sequência — esvazie também as posições",
                    # **Dizer o que o vazio provoca, e não só que ele existe.** Sem forma
                    # declarada a `019` recusa convocar, e não escolhe uma das duas — é a diferença
                    # entre "não declarou" e "convoca por publicação" (019, FR-287).
                    "callForm": "Nenhuma — este Edital não declarou como convoca",
                    "callAttendance": (
                        "Não declarado — os documentos da convocação vão pela área do candidato"
                    ),
                    "callAttendanceEventId": "Nenhum — a comissão informa o local ao convocar",
                },
            )
        )
        for modalidade in perfil.get("competitionModalities") or []:
            campos = CAMPOS_MODALIDADE + (
                CAMPOS_REGRA if isinstance(modalidade.get("normativeRule"), dict) else []
            )
            nome = f"{modalidade.get('code', '')} — {perfil.get('code', '')}".strip(" —")
            grupos.append(
                _grupo(
                    f"Modalidade {nome}",
                    f"{caminho}/competitionModalities/id={modalidade.get('id', '')}",
                    modalidade,
                    campos,
                    tipo="Modalidade",
                    nome=nome,
                )
            )
        # As linhas do quadro usam a mesma lista de Modalidades calculada acima: uma linha que
        # apontasse Modalidade de outro Perfil é o que a FR-158 recusa, e oferecê-la na tela seria
        # oferecer o que a publicação não aceita.
        for linha in perfil.get("vacancyTable") or []:
            recorte = next(
                (
                    rotulo
                    for identificador, rotulo in modalidades_do_perfil
                    if identificador == linha.get("modalityId")
                ),
                "Ampla concorrência",
            )
            nome = f"{recorte} — {perfil.get('code', '')}".strip(" —")
            grupos.append(
                _grupo(
                    f"Linha do quadro {nome}",
                    f"{caminho}/vacancyTable/id={linha.get('id', '')}",
                    linha,
                    CAMPOS_DA_LINHA,
                    tipo="Linha do quadro de vagas",
                    nome=nome,
                    opcoes={"modalityId": modalidades_do_perfil},
                    rotulos_do_vazio=ROTULO_DO_VAZIO["vacancyTable"],
                )
            )
        for fato in perfil.get("declaredFacts") or []:
            nome = f"{fato.get('code', '')} — {perfil.get('code', '')}".strip(" —")
            grupos.append(
                _grupo(
                    f"Fato {nome}",
                    f"{caminho}/declaredFacts/id={fato.get('id', '')}",
                    fato,
                    CAMPOS_FATO,
                    tipo="Fato declarado",
                    nome=nome,
                )
            )
        for marco in perfil.get("classificationMilestones") or []:
            base_do_marco = f"{caminho}/classificationMilestones/id={marco.get('id', '')}"
            nome_do_marco = f"{marco.get('code', '')} — {perfil.get('code', '')}".strip(" —")
            # A prioridade por grupo só no Edital com grupos, ou no marco que já a declara — para
            # poder desligá-la (204, FR-10811).
            campos_do_marco = [
                campo
                for campo in CAMPOS_MARCO
                if campo[0] != "groupPriority" or com_grupos or grupos_de_prioridade.prioriza(marco)
            ]
            grupos.append(
                _grupo(
                    f"Marco {nome_do_marco}",
                    base_do_marco,
                    marco,
                    campos_do_marco
                    + (
                        CAMPOS_DO_CORTE
                        if isinstance(marco.get("cutRule"), dict)
                        # Ausente, a regra **nasce** inteira (048, FR-788): é o destino do caminho
                        # que a tela do corte oferece ao marco sem regra (FR-790).
                        else CAMPOS_DO_NASCIMENTO_DO_CORTE
                    )
                    # **Só quando o objeto existe**, como os campos do corte: endereçar caminho
                    # para dentro de objeto ausente é recusado pela gramática, e a Retificação que
                    # *cria* a janela é acréscimo de declaração — o contrato diz que ela pode
                    # nascer, e por qual caminho (FR-313).
                    + (CAMPOS_DA_FORMA_DA_ORDEM if "orderProduction" in marco else [])
                    + (CAMPOS_DO_ARREDONDAMENTO if isinstance(marco.get("rounding"), dict) else [])
                    + (
                        CAMPOS_DA_JANELA
                        if isinstance(marco.get("appealWindow"), dict)
                        # Ausente, a janela **nasce** pelo prazo (048, FR-786).
                        else CAMPOS_DO_NASCIMENTO_DA_JANELA
                    )
                    # **Sempre**, e não só quando o marco já sorteia (026, FR-313, corrigido na
                    # segunda revisão do PR #114).
                    #
                    # A primeira redação só oferecia os campos com o objeto declarado, sobre a
                    # premissa — errada — de que o método não podia nascer por Retificação. A
                    # `021` decide o contrário, e por uma razão que a premissa não considerou:
                    # **todo Edital publicado antes do degrau 10 carrega `drawMethod` nulo**, e é
                    # por Retificação que ele passa a declarar o método. Ocultar os campos
                    # deixaria o acervo inteiro dependendo da API — que é o que o princípio VI
                    # não admite.
                    #
                    # Os dez vêm em branco quando o objeto é nulo, e declará-lo pela metade é
                    # recusado na publicação: método declarado vale inteiro.
                    + CAMPOS_DO_METODO,
                    tipo="Marco",
                    nome=nome_do_marco,
                    opcoes={
                        "cutRule/tieOutcome": DESFECHOS_DO_EMPATE,
                        "cutRule/targetKind": ESPECIES_DO_ALVO,
                        "cutRule/continuation": POLITICAS_DE_CONTINUACAO,
                        # **Todas** as Etapas do Edital, como na composição (014, FR-224): a Etapa
                        # que o corte alimenta não precisa ser uma das que o marco mede.
                        "cutRule/governedStage": (
                            SEM_ETAPA_GOVERNADA,
                            *(
                                (str(etapa.get("id")), etapa.get("name", ""))
                                for etapa in conteudo.get("stages") or []
                                if etapa.get("id")
                            ),
                        ),
                        "orderProduction": FORMAS_DA_ORDEM,
                        "operation": COMBINACOES,
                        "normalization": NORMALIZACOES,
                        "rounding/mode": MODOS_DE_ARREDONDAR,
                        "appealWindow/unit": UNIDADES_DO_PRAZO,
                        # Só no nascimento (209, FR-11313): declarada, a resposta é o booleano.
                        "appealWindow/admits": RESPOSTAS_DO_RECURSO,
                        **opcoes_do_metodo(),
                        # As Etapas que **este marco** enumera, e não as do Edital: uma Etapa de
                        # fora seria critério de entrada que a norma do marco não declara.
                        "drawMethod/qualifyingStageId": tuple(
                            (
                                str(identificador),
                                next(
                                    (
                                        etapa.get("name", "")
                                        for etapa in conteudo.get("stages") or []
                                        if str(etapa.get("id")) == str(identificador)
                                    ),
                                    str(identificador),
                                ),
                            )
                            for identificador in marco.get("stages") or []
                        ),
                    },
                    rotulos_do_vazio={
                        # O vazio existe porque o `select` de referência sempre o desenha. Dizer o
                        # que ele provoca é o mínimo: a regra sem desfecho não publica, e a recusa
                        # nomeia o marco.
                        "cutRule/tieOutcome": "Não declarado — a publicação será impedida",
                        # Os três abaixo só existem no nascimento.
                        "cutRule/targetKind": "Não declarada — este marco continua sem cortar",
                        "cutRule/governedStage": "Não declarada — a publicação será impedida",
                        "cutRule/continuation": "Não declarada — a publicação será impedida",
                        # Aqui o vazio **apaga a contagem declarada**, e uma janela sem unidade não
                        # é computável: o candidato leria um prazo que ninguém sabe contar.
                        "appealWindow/unit": "Não declarada — o prazo deixa de ser computável",
                        # Os dois só existem no nascimento (209, FR-11314). O vazio da resposta
                        # deixou de ser um estado admitido — "continua sem prever recurso" —: o
                        # marco que cala impede o ato, e o rótulo o diz antes da recusa.
                        "appealWindow/admits": "Sem resposta — a Retificação será recusada",
                        "appealWindow/durationDays": (
                            ""
                            if isinstance(marco.get("appealWindow"), dict)
                            else "Em branco — preencha quando couber recurso"
                        ),
                        # Sob sorteio declarado o vazio é legítimo (067, FR-1317): a ordem é
                        # sorteada, e a validação não exige o que não tem o que arredondar.
                        "rounding/mode": (
                            "Não declarado — a ordem é sorteada, e não há nota a arredondar"
                            if declara_sorteio(marco)
                            else "Não declarado — a publicação será impedida"
                        ),
                        "orderProduction": "Não declarada — lida como o Edital sempre a leu",
                        "operation": "Não declarada — a publicação será impedida",
                        "normalization": "Não declarada — a publicação será impedida",
                        # A Etapa de habilitação é o único campo do método em que o vazio é
                        # legítimo: `null` significa "nenhuma", e é o caso dos quatro Editais da
                        # amostra, em que a análise documental vem **depois** do sorteio (021).
                        "drawMethod/qualifyingStageId": "Nenhuma — todos participam do sorteio",
                        "drawMethod/algorithm": "Não declarado — o sorteio não terá como ser feito",
                        "drawMethod/source": "Não declarada — a semente não terá origem",
                        "drawMethod/normalization/rule": "Não declarada — a semente não se produz",
                        "drawMethod/substitutionRule/rule": (
                            "Não declarada — a publicação será impedida"
                        ),
                    },
                )
            )
            for criterio in marco.get("tiebreakers") or []:
                nome = f"{criterio.get('order', '')} — marco {marco.get('code', '')}".strip(" —")
                grupos.append(
                    _grupo(
                        f"Critério {nome}",
                        f"{base_do_marco}/tiebreakers/id={criterio.get('id', '')}",
                        criterio,
                        CAMPOS_CRITERIO,
                        tipo="Critério de desempate",
                        nome=nome,
                    )
                )

    nomes_das_etapas = {
        str(etapa.get("id")): etapa.get("name") or ""
        for etapa in conteudo.get("stages") or []
        if isinstance(etapa, dict)
    }
    for evento in conteudo.get("schedule") or []:
        nome = f"{evento.get('order', '')} — {evento.get('type', '')}".strip(" —")
        # **O Evento da publicação própria diz de que Etapa é, e não se remove sozinho** (185,
        # FR-8712). Sem o nome, a PPI e a PcD mostravam dois "Convocação para a verificação"
        # iguais; e a remoção isolada, que a composição não oferece, aqui só chegaria à recusa da
        # conferência. Ele sai com o "Não" da Etapa, que esta tela também oferece.
        vinculo = vinculo_do_evento(evento)
        if vinculo is not None and nomes_das_etapas.get(vinculo[0]):
            nome = f"{nome} — {nomes_das_etapas[vinculo[0]]}"
        grupos.append(
            _grupo(
                f"Evento {nome}",
                f"/schedule/id={evento.get('id', '')}",
                evento,
                CAMPOS_EVENTO,
                removivel=vinculo is None,
                tipo="Evento",
                nome=nome,
            )
        )

    documentos_do_barema = opcoes_do_barema(conteudo)
    for etapa in conteudo.get("stages") or []:
        nome = f"{etapa.get('order', '')} — {etapa.get('name', '')}".strip(" —")
        # **A publicação própria só se oferece onde cabe** (185, FR-8700, D-004): na Etapa
        # decisória restrita, ou na que já a declara — para poder desligá-la. Nas demais, o campo
        # convidaria a uma Retificação que a publicação recusaria.
        fora = set()
        if not admite_publicacao_propria(etapa) and etapa.get("ownResultPublication") is not True:
            fora.add("ownResultPublication")
        if not com_grupos and etapa.get("provesPriorityGroup") is not True:
            fora.add("provesPriorityGroup")
        campos_da_etapa = [campo for campo in CAMPOS_ETAPA if campo[0] not in fora]
        grupos.append(
            _grupo(
                f"Etapa {nome}",
                f"/stages/id={etapa.get('id', '')}",
                etapa,
                campos_da_etapa,
                tipo="Etapa",
                nome=nome,
                opcoes={
                    "unfavorableOutcomeEffect": EFEITOS_DO_DESFAVORAVEL,
                    "absenceEffect": EFEITOS_DA_AUSENCIA,
                    "deliberationRule": REGRAS_DE_DELIBERACAO,
                },
                rotulos_do_vazio=ROTULOS_DO_VAZIO_DA_ETAPA,
            )
        )
        # O barema da Etapa, um cartão por critério, logo abaixo dela (146, FR-5210). Removível:
        # tirar um critério é Retificação como as outras, e a soma que deixa de fechar é recusada
        # pela conferência do conteúdo consolidado, com a mensagem que nomeia a Etapa.
        for criterio in etapa.get("criteria") or []:
            if not isinstance(criterio, dict):
                continue
            rotulo = f"{criterio.get('name', '')} — Etapa {etapa.get('name', '')}".strip(" —")
            grupos.append(
                _grupo(
                    f"Critério {rotulo}",
                    f"/stages/id={etapa.get('id', '')}/criteria/id={criterio.get('id', '')}",
                    criterio,
                    CAMPOS_CRITERIO_DE_AVALIACAO,
                    opcoes=documentos_do_barema,
                    rotulos_do_vazio={"documentRequirementId": "Nenhum documento"},
                    tipo="Critério de avaliação",
                    nome=rotulo,
                )
            )

    aplicabilidade = opcoes_de_aplicabilidade(conteudo)
    for documento in conteudo.get("documentRequirements") or []:
        nome = f"{documento.get('order', '')} — {documento.get('name', '')}".strip(" —")
        grupos.append(
            _grupo(
                f"Documento {nome}",
                f"/documentRequirements/id={documento.get('id', '')}",
                documento,
                CAMPOS_DOCUMENTO,
                # Acrescentar e remover Documento Exigido ficam fora: acrescentar um obrigatório
                # depois de publicado torna incompleta a inscrição de quem já enviou tudo o que se
                # pedia, e o que fazer com essas pessoas é decisão normativa, não de tela.
                removivel=False,
                opcoes=aplicabilidade,
                rotulos_do_vazio=ROTULO_DO_VAZIO["documentRequirements"],
                tipo="Documento exigido",
                nome=nome,
            )
        )

    for anexo in conteudo.get("attachments") or []:
        # **Sem prefixo de posição.** O rótulo já é a identificação editorial completa, e
        # `Anexo 1 — ANEXO I — …` além de gaguejar introduzia um número que o sistema
        # calcula — exatamente o que a D-006 decidiu não fazer. Se a ordem mudar, o prefixo
        # mudaria e passaria a divergir do número impresso dentro do PDF.
        rotulo = anexo.get("label") or "Anexo sem rótulo"
        grupos.append(
            _grupo(
                rotulo,
                f"/attachments/id={anexo.get('id', '')}",
                anexo,
                CAMPOS_ANEXO,
                # Removível, ao contrário do Documento Exigido: tirar um anexo da versão futura não
                # torna incompleta a inscrição de ninguém — o que ele fornecia era a **forma**, e
                # quem já enviou já enviou. Quem fica sem modelo é o requisito, e ele sobrevive
                # sem um (020, D-008, FR-024).
                removivel=True,
                tipo="Anexo",
                nome=rotulo,
                descricao=descricao_do_artefato,
            )
        )

    # **O número é o do documento publicado** (054, FR-985), e não a `order` do catálogo: com 22
    # seções e as textuais vazias, a ordem diria "16" onde o PDF que se retifica imprime "11", e
    # quem retifica procura a seção pelo número que leu no documento.
    numeros = pdf.numeracao(conteudo)
    for secao in conteudo.get("sections") or []:
        # Seção gerada não tem conteúdo próprio: ela é composta a partir do dado que a origina,
        # e é lá que se corrige.
        if secao.get("type") == catalogo.GERADA:
            continue
        numero = numeros.get(secao.get("key"))
        nome = _nome_da_secao(secao, numero)
        grupo = _grupo(
            f"Seção {nome}",
            f"/sections/id={secao.get('id', '')}",
            secao,
            CAMPOS_SECAO,
            removivel=False,
            tipo="Seção",
            nome=nome,
        )
        # **O estado vai para o campo, e não para o nome.** O título do grupo é reusado como nome
        # da seção fora desta tela — no resumo da confirmação e nas pendências da Revisão
        # (`views.nomes_dos_caminhos`) —, e "vazia" no nome rotularia como vazia justamente a
        # seção que a Retificação está preenchendo (code review do PR 233).
        grupo["campos"][0]["descricao"] = _estado_da_secao(numero)
        grupos.append(grupo)

    return _referenciar(grupos)


def _nome_da_secao(secao, numero):
    """`11 — Da Matrícula`, pelo número do documento; sem número, só o título."""
    titulo = str(secao.get("title", "")).strip()
    return f"{numero} — {titulo}" if numero else titulo


def _estado_da_secao(numero):
    """O que o documento publicado faz hoje com a seção, dito junto do campo (054, FR-985)."""
    if numero is None:
        return "vazia, e não sai no documento"
    if numero == 0:
        return "sai como preâmbulo, sem número"
    return f"sai no documento como a seção {numero}"


# A que seção da tela cada tipo de linha pertence. Um Edital extenso produz dezenas de cartões
# indistinguíveis, e a lista plana não dizia onde o Cronograma acabava e as Etapas começavam:
# quem procurava um prazo lia legenda por legenda até encontrar.
SECOES_DA_TELA = (
    ("identificacao", "Identificação", ("Edital",)),
    (
        "perfis",
        "Perfis de Vaga",
        (
            "Perfil",
            "Modalidade",
            "Linha do quadro de vagas",
            "Fato declarado",
            "Marco",
            "Critério de desempate",
        ),
    ),
    ("grupos", "Grupos de prioridade", ("Grupo de prioridade",)),
    ("cronograma", "Cronograma", ("Evento",)),
    ("etapas", "Etapas de Avaliação", ("Etapa", "Critério de avaliação")),
    ("documentos", "Documentos Exigidos", ("Documento exigido",)),
    ("anexos", "Anexos", ("Anexo",)),
    ("secoes", "Seções do texto", ("Seção",)),
)
# Seções em que a tela oferece "Acrescentar": elas aparecem mesmo vazias, porque é nelas que fica
# o botão que cria o primeiro item. Sem isso, um Edital sem Anexo nenhum não teria por onde ganhar
# o primeiro — o botão moraria numa seção que não existe.
SECOES_QUE_ACRESCENTAM = frozenset({"perfis", "cronograma", "anexos"})
# Filhas de um Perfil, desenhadas recuadas sob ele. O recuo diz o que a lista plana não dizia:
# que a Modalidade **pertence** ao Perfil acima, e não é irmã dele. Sem isso, achar a cota de um
# Perfil específico exigia ler o sufixo do nome de cada cartão para descobrir de quem ele era.
TIPOS_ANINHADOS = frozenset(
    {
        "Modalidade",
        "Linha do quadro de vagas",
        "Fato declarado",
        "Marco",
        "Critério de desempate",
        # O critério do barema pertence à Etapa acima dele (146).
        "Critério de avaliação",
    }
)


# O tipo que a tela desenha, e a coleção que o contrato classifica. Explícito, e não derivado do
# rótulo: o rótulo é texto de tela e muda; a coleção é chave de contrato e não pode mudar junto.
COLECAO_DO_TIPO = {
    "Edital": mutabilidade.RAIZ,
    "Perfil": "profiles",
    "Modalidade": "competitionModalities",
    "Linha do quadro de vagas": "vacancyTable",
    "Fato declarado": "declaredFacts",
    "Grupo de prioridade": "priorityGroups",
    "Marco": "classificationMilestones",
    "Critério de desempate": "tiebreakers",
    "Evento": "schedule",
    "Etapa": "stages",
    "Critério de avaliação": "criteria",
    "Documento exigido": "documentRequirements",
    "Anexo": "attachments",
    "Seção": "sections",
}

# Como cada campo **excluído** se chama em português (026, US6, FR-312).
#
# Eles não estão em `CAMPOS_*` justamente por não se corrigirem aqui — e por isso não têm rótulo
# vindo de lá. Sem esta tabela, a tela diria "appealWindow/unit" a quem lê, que é o caminho
# normativo chegando ao HTML: exatamente o que a FR-019 existe para impedir.
ROTULO_DO_EXCLUIDO = {
    (mutabilidade.RAIZ, "number"): "Número do Edital",
    (mutabilidade.RAIZ, "year"): "Ano",
    # O momento da coleta do Requerimento de Matrícula (029). Quem abre a tela de Retificação
    # precisa ler **em português** por que ele não está lá — sem o rótulo, a tela cairia no caminho
    # normativo e mostraria o identificador técnico.
    (mutabilidade.RAIZ, "matriculationRequest/moment"): "Momento do Requerimento de Matrícula",
    # A pergunta sobre o município do candidato (205, FR-10907).
    (mutabilidade.RAIZ, "requestsResidenceMunicipality"): "Município e estado do candidato",
    (
        mutabilidade.RAIZ,
        "coincidentCpfRule/effectiveRegistrationRule",
    ): "Regra da inscrição efetiva quando há CPF coincidente",
    (mutabilidade.RAIZ, "coincidentCpfRule/evidenceEventId"): "Prazo para enviar evidência",
    (mutabilidade.RAIZ, "coincidentCpfRule/reviewEventId"): "Prazo para manifestação e revisão",
    (mutabilidade.RAIZ, "coincidentCpfRule/retentionDays"): "Prazo de guarda da evidência",
    # Os dois textos que a `182` deixava corrigir. Desde a `193` a regra não governa nada, e
    # corrigi-los não mudaria coisa alguma: saem do formulário e entram aqui, com a razão.
    (
        mutabilidade.RAIZ,
        "coincidentCpfRule/institutionalEmail",
    ): "E-mail institucional para CPF coincidente",
    (mutabilidade.RAIZ, "coincidentCpfRule/instructions"): "Orientações para CPF coincidente",
    ("profiles", "reserveType"): "Espécie do Cadastro Reserva",
    ("profiles", "classificationInformation"): "Informações sobre a classificação",
    ("profiles", "callInformation"): "Informações sobre a convocação",
    ("competitionModalities", "normativeRule/calculation"): "Cálculo da reserva",
    ("competitionModalities", "normativeRule/rounding"): "Arredondamento da reserva",
    ("competitionModalities", "normativeRule/distribution"): "Distribuição da reserva",
    ("competitionModalities", "normativeRule/callRules"): "Regras de convocação da reserva",
    ("declaredFacts", "type"): "Tipo do fato",
    ("classificationMilestones", "stages"): "Etapas que o marco mede",
    ("classificationMilestones", "cutRule/targetKind"): "Espécie do alvo do corte",
    ("classificationMilestones", "cutRule/governedStage"): "Etapa que o corte alimenta",
    ("classificationMilestones", "cutRule/continuation"): "Continuação além da faixa",
    ("tiebreakers", "type"): "O que o critério compara",
    ("tiebreakers", "parameters/stageId"): "Etapa comparada pelo critério",
    ("tiebreakers", "parameters/factId"): "Fato comparado pelo critério",
    ("tiebreakers", "whenMissing"): "O que fazer quando o valor não existe",
    ("schedule", "type"): "Espécie do Evento",
    ("sections", "title"): "Título da seção",
    ("sections", "order"): "Ordem da seção",
    ("sections", "type"): "Espécie da seção",
    ("documentRequirements", "key"): "Identificação do documento",
    ("documentRequirements", "moment"): "Quando o documento é pedido",
    (
        "documentRequirements",
        "identityEvidenceKind",
    ): "Uso do documento na conferência de identidade",
    (
        "documentRequirements",
        "reusesRequirementId",
    ): "Documento da inscrição que atende o da convocação",
}


def exclusoes_do_tipo(tipo):
    """Os campos daquela entidade que **não** se corrigem por Retificação, com a razão de cada um.

    Lidos do contrato de mutabilidade, e não de uma lista aqui: a razão é norma e vive no domínio;
    o rótulo é tela e vive aqui.
    """
    colecao = COLECAO_DO_TIPO.get(tipo)
    if colecao is None:
        return []
    return [
        {
            "rotulo": ROTULO_DO_EXCLUIDO.get((colecao, caminho), caminho),
            "razao": decisao.razao,
        }
        for (outra, caminho), decisao in mutabilidade.CONTRATO.items()
        if outra == colecao and decisao.natureza is mutabilidade.Natureza.NAO_RETIFICAVEL
    ]


# Onde a tela desenha o que se acrescenta a cada coleção: a âncora das linhas novas.
_LINHAS_NOVAS_DA_COLECAO = {
    "profiles": "novos-perfis",
    "competitionModalities": "novas-modalidades",
    "vacancyTable": "novas-linhas-do-quadro",
    "tiebreakers": "novos-criterios",
    "schedule": "novos-eventos",
    "stages": "novos-periodos-do-resultado",
    "criteria": "novos-criterios-de-avaliacao",
    "attachments": "novos-anexos",
}


def _do_caminho_para_cima(caminho):
    """O caminho, o do objeto que o contém, o do que contém este… até a raiz (`""`)."""
    while caminho:
        yield caminho
        caminho = caminho.rpartition("/")[0]
    yield ""


def _pela_identidade(grupos, caminho):
    """`/documentRequirements/2/name` como a tela o conhece, `/documentRequirements/id=…/name`.

    Parte dos achados ainda nomeia o item pela posição no conteúdo que o ato produziria, em que os
    marcados para remover já não estão.
    """
    _, colecao, posicao, *resto = [*caminho.split("/"), "", ""]
    if not posicao.isdigit():
        return caminho
    itens = [
        grupo["caminho"]
        for grupo in grupos
        if grupo["caminho"].rpartition("/")[0] == f"/{colecao}"
        and not grupo.get("marcado_para_remover")
    ]
    if int(posicao) >= len(itens):
        return caminho
    return "/".join([itens[int(posicao)], *filter(None, resto)])


def ancora_do_caminho(grupos, caminho):
    """A âncora do que um caminho normativo nomeia na tela (123, FR-3932, FR-3942).

    Serve à linha do resumo e ao impeditivo. Devolve `c-g12c3`, `cartao-g12`, `novos-eventos` ou
    `None`, e nunca o caminho: o HTML continua sem caminho normativo.

    O campo ou o cartão que o caminho nomeia; o primeiro dentro dele, quando ele nomeia uma coleção
    — o achado da soma do quadro leva à primeira linha do quadro daquele Perfil —; ou, subindo, a
    linha acrescentada nesta tela e o cartão que o contém.
    """
    caminho = _pela_identidade(grupos, caminho)
    ancoras = {}
    for grupo in grupos:
        ancoras.setdefault(grupo["caminho"], f"cartao-{grupo['referencia']}")
        for campo in grupo["campos"]:
            ancoras.setdefault(campo["caminho"], f"c-{campo['referencia']}")
    if caminho in ancoras:
        return ancoras[caminho]
    for conhecido, ancora in ancoras.items():
        if caminho and conhecido.startswith(f"{caminho}/"):
            return ancora
    # O campo da raiz mora na Identificação; a coleção de topo sem linha nenhuma, não.
    da_raiz = caminho.strip("/").partition("/")[0] not in COLECAO_DO_TIPO.values()
    for acima in _do_caminho_para_cima(caminho):
        if acima in ancoras and (acima or da_raiz):
            return ancoras[acima]
        colecao, _, entidade = acima.rpartition("/")
        if entidade == "-" or entidade.startswith("id="):
            nova = _LINHAS_NOVAS_DA_COLECAO.get(colecao.rpartition("/")[2])
            if nova:
                return nova
    return None


def marcar_na_proposta(grupos, alteracoes):
    """Marca os cartões que o ato altera e devolve a frase da barra (123, FR-3929, FR-3930, D-001).

    Acrescentar ou remover uma entidade aninhada
    fala dela, e não do Perfil que a contém: por isso só a troca de campo sobe até o cartão. Sem
    cartão ficam o que nasce nesta tela, que já se anuncia "a acrescentar", e, na edição, o que o
    rascunho já remove, que tem o próprio bloco para desfazer.
    """
    cartoes = {grupo["caminho"]: grupo for grupo in grupos}
    acrescimos = remocoes = 0
    for alteracao in alteracoes:
        alvo = alteracao["targetPath"]
        if alteracao["operation"] == "ADD":
            cartao = cartoes.get(f"{alvo.removesuffix('-')}id={alteracao['newValue']['id']}")
            acrescimos += cartao is None
        elif alteracao["operation"] == "REMOVE":
            cartao = cartoes.get(alvo)
            remocoes += cartao is None
        else:
            cartao = next(cartoes[c] for c in _do_caminho_para_cima(alvo) if c in cartoes)
        if cartao is not None:
            cartao["na_proposta"] = True
    marcados = sum(1 for grupo in grupos if grupo.get("na_proposta"))
    partes = [
        contagem(quantos, formas)
        for quantos, formas in (
            (marcados, "cartão alterado,cartões alterados"),
            (acrescimos, "acréscimo,acréscimos"),
            (remocoes, "remoção já declarada,remoções já declaradas"),
        )
        if quantos
    ]
    return f"Na proposta: {', '.join(partes)}" if partes else "Nenhuma alteração na proposta"


def agrupar_em_secoes(grupos):
    """As mesmas linhas, na mesma ordem, divididas nas seções que a tela mostra.

    Não reordena e não renumera: recebe a lista já referenciada por `campos_editaveis` e só diz
    onde cada linha aparece. Uma seção vazia é omitida — um Edital sem Etapa nenhuma não deve
    exibir um título "Etapas de Avaliação" seguido de nada, nem ganhar uma entrada no índice que
    leva a um vazio —, salvo as que acrescentam, que precisam existir para abrigar o botão.
    """
    for grupo in grupos:
        grupo["aninhado"] = grupo["tipo"] in TIPOS_ANINHADOS

    secoes = []
    for identificador, titulo, tipos in SECOES_DA_TELA:
        # A ordem dentro da seção é a de `grupos`, e não a de `tipos`: é ela que mantém cada
        # Modalidade logo abaixo do Perfil de que ela é.
        conjunto = set(tipos)
        linhas = [grupo for grupo in grupos if grupo["tipo"] in conjunto]
        if linhas or identificador in SECOES_QUE_ACRESCENTAM:
            secoes.append(
                {
                    "id": identificador,
                    "titulo": titulo,
                    "grupos": linhas,
                    # **Uma vez por bloco, e não por cartão** (026, US6, FR-312). Explicação que
                    # não muda de um cartão para o outro não se imprime uma vez por cartão — é a
                    # decisão que `test_medida_dos_campos` guarda no assistente, e que reprovou a
                    # primeira tentativa disto no PR #113.
                    #
                    # Só os tipos que a seção **de fato mostra**: declarar o que não se corrige num
                    # Marco para um Edital sem marco nenhum seria responder pergunta que ninguém
                    # fez.
                    "exclusoes": [
                        {"tipo": tipo, "campos": exclusoes_do_tipo(tipo)}
                        for tipo in tipos
                        if any(grupo["tipo"] == tipo for grupo in linhas)
                        and exclusoes_do_tipo(tipo)
                    ],
                }
            )
    return secoes


def reexibir(grupos, dados):
    """Devolve os grupos com o que a pessoa digitou, para o formulário voltar como ela o deixou.

    Resolver isto aqui — e não com um filtro repetido em cada controle do template — é o que
    permite que a tela trate texto, número, instante, decimal, texto longo e booleano pelo mesmo
    caminho. O booleano é o que obriga: um `checkbox` desmarcado não é enviado, e a reexibição
    por filtro não teria como distinguir "desmarcado" de "ausente".
    """
    if dados is None:
        return grupos
    for grupo in grupos:
        grupo["marcado_para_remover"] = bool(dados.get(f"remover:{grupo['referencia']}"))
        for campo in grupo["campos"]:
            enviado = dados.get(f"campo:{campo['referencia']}")
            if enviado is not None:
                campo["valor"] = enviado
    return grupos


def _converter(bruto, tipo, rotulo, opcoes=()):
    bruto = (bruto or "").strip()
    if tipo == BOOLEANO:
        return bruto == "1"
    if tipo == ALCANCE:
        codigos = sorted({linha.strip() for linha in _linhas(bruto) if linha.strip()})
        return codigos or None
    if tipo == SEQUENCIA:
        # O código que o Perfil não tem viaja como foi digitado, como na composição: quem o recusa,
        # nomeando a posição, é a conferência do ato.
        lida = sequencia_do_formulario(bruto, "", _modalidades_da_sequencia(opcoes), "AMPLA")
        return lida["positions"] if lida else []
    if tipo == LISTA_DE_TEXTO:
        # Lista vazia e ausência são coisas diferentes, e as duas são legítimas: um Perfil pode não
        # exigir nada. O que não é legítimo é o item em branco — `""` publicado afirmaria que
        # existe exigência sem texto.
        return [linha.strip() for linha in _linhas(bruto) if linha.strip()]
    if tipo == TELEFONE:
        if not telefone_valido(bruto):
            raise ValueError(f"{rotulo}: {regra_do_contato.FRASE_DO_TELEFONE_INVALIDO}")
        return formatar_telefone(bruto)
    if bruto == "":
        return None
    if tipo == OCULTO:
        return bruto
    if tipo == ARQUIVO:
        # A identidade do artefato que o envio criou. Não há o que converter nem o que validar
        # aqui: quem a produziu foi a view, gravando os bytes que ela mesma conferiu.
        return bruto
    if tipo == REFERENCIA:
        # A tela oferece um `select`, e o `select` não é fronteira: um POST fabricado traria
        # qualquer UUID, e a verificação de publicação o aceitaria — ela confere **forma**, e um
        # UUID que não endereça Perfil algum tem a forma certa. O documento passaria a se aplicar
        # a ninguém, sem recusa em lugar nenhum (Princípio IV).
        if bruto not in {identificador for identificador, _ in opcoes}:
            raise ValueError(f"{rotulo}: a opção escolhida não existe neste Edital.")
        return bruto
    if tipo == DECIMAL:
        # **A forma canônica não é escolha de apresentação.** O conteúdo publicado materializa
        # decimais com quatro casas e sem zero à esquerda, e a verificação de publicação recusa
        # qualquer outra forma. Escrever "2" aqui produziria um conteúdo que a própria
        # Publicação rejeita — e, onde não rejeitasse, faria uma Retificação semanticamente nula
        # alterar o hash. Formatar para leitura humana é assunto da materialização, não daqui.
        try:
            return f"{Decimal(bruto.replace(',', '.')):.4f}"
        except InvalidOperation as exc:
            raise ValueError(f"{rotulo}: '{bruto}' não é um número válido.") from exc
    if tipo == INTEIRO:
        try:
            return int(bruto)
        except ValueError as exc:
            raise ValueError(f"{rotulo}: '{bruto}' não é um número inteiro.") from exc
    if tipo == INSTANTE:
        try:
            # O snapshot guarda instantes em UTC; converter mantém a comparação honesta.
            return datetime.fromisoformat(bruto).replace(tzinfo=ZONA).astimezone(UTC).isoformat()
        except ValueError as exc:
            raise ValueError(f"{rotulo}: '{bruto}' não é uma data e hora válidas.") from exc
    return bruto


def _exibir(valor, campo):
    """O que o resumo mostra — e, na referência, o rótulo, nunca o identificador.

    O resumo é o que a pessoa confirma antes de submeter a Retificação. Exibir
    `f4c1…-…` no lugar de "Todos os Perfis → AC — Ampla Concorrência" pediria que ela
    conferisse um UUID de cor, que é o mesmo que não conferir.

    Pela mesma razão, o instante sai na forma em que ele se lê e não na em que o `datetime-local`
    o transporta: conferir "2026-07-10T14:21 → 2026-07-30T23:40" é conferir duas cadeias quase
    iguais, e a diferença entre o dia 10 e o dia 30 é exatamente o que a Retificação está
    mudando. `_para_formulario` continua servindo ao campo, que é outro trabalho.
    """
    if campo["tipo"] == BOOLEANO:
        # O resumo lê "Eliminatória: 1 → 0", que é o valor do controle e não a resposta que ele
        # dá. A tela já escreve Sim e Não no `select`; conferir o ato pelo dígito seria conferir
        # outra coisa.
        return "Sim" if _para_formulario(valor, BOOLEANO) == "1" else "Não"
    if campo["tipo"] == SEQUENCIA:
        return posicoes_legiveis(valor, campo.get("opcoes", ()))
    if campo["tipo"] == INSTANTE and valor is not None:
        bruto = _para_formulario(valor, INSTANTE)
        try:
            return datetime.fromisoformat(bruto).strftime("%d/%m/%Y %H:%M") if bruto else ""
        except ValueError:
            # O que `_para_formulario` devolveu como veio por não ser instante.
            return bruto
    if campo["tipo"] != REFERENCIA:
        return _para_formulario(valor, campo["tipo"])
    if valor is None:
        # O critério do barema sem documento não é "sem restrição" (146): é sem comprovação ligada.
        if campo.get("chave") == "documentRequirementId":
            return "nenhum documento"
        # O resumo diz do vazio o mesmo que a opção vazia do campo disse: "Eliminação → sem
        # restrição" no efeito da Etapa contaria, na conferência, a promessa que a auditoria de
        # 17/12 tirou do formulário (B10).
        return campo.get("rotulo_do_vazio") or "sem restrição"
    for identificador, rotulo in campo.get("opcoes", ()):
        if identificador == valor:
            return rotulo
    return str(valor)


def _mesmo_instante(anterior, novo):
    """O campo `datetime-local` tem precisão de minuto; o snapshot guarda segundos.

    Comparar com precisão total acusava alteração em todo Evento cujo instante não terminasse
    em zero segundos: abrir a tela e não tocar em nada listava quatro mudanças inexistentes.
    Diferença abaixo de um minuto não foi a pessoa que fez — ela não tem como fazê-la.
    """
    if anterior is None or novo is None:
        return anterior == novo

    def ao_minuto(valor):
        return datetime.fromisoformat(str(valor)).replace(second=0, microsecond=0)

    return ao_minuto(anterior) == ao_minuto(novo)


def _marcados_para_remover(dados, grupos):
    """Caminhos que a pessoa marcou para remover.

    Sem ordem nenhuma: cada caminho nomeia a entidade, e apagar um não move os outros. Era
    exatamente essa a razão de a ordem decrescente existir.
    """
    return [
        grupo
        for grupo in grupos
        if grupo["removivel"] and dados.get(f"remover:{grupo['referencia']}")
    ]


def _indices_novos(dados, prefixo):
    """Os índices das linhas acrescentadas, lidos **depois** do prefixo.

    Contar hifens a partir do começo da chave supunha que todo prefixo fosse uma palavra só, e a
    suposição só se revelou falsa quando `linha-do-quadro` chegou: `novo-linha-do-quadro-7-…`
    devolvia `"do"` como índice, e a linha acrescentada sumia sem recusa nenhuma. Descontar o
    prefixo antes de partir é o que faz a leitura não depender de como ele se escreve.
    """
    inicio = f"novo-{prefixo}-"
    return sorted(
        {
            resto.split("-")[0]
            for chave in dados
            if chave.startswith(inicio) and "-" in (resto := chave[len(inicio) :])
        }
    )


def novas_para_formulario(dados, prefixo, campos, *, opcoes=None):
    """Linhas acrescentadas com o que foi digitado, para reexibir depois do POST.

    Sem isto, ver o resumo devolvia um formulário sem as linhas novas e sem as marcações de
    remoção: a pessoa lia "vai remover e acrescentar" e confirmava um conjunto vazio.
    """
    return [
        {
            "indice": indice,
            "campos": [
                {
                    "chave": chave,
                    "rotulo": rotulo,
                    "tipo": tipo,
                    "valor": dados.get(f"novo-{prefixo}-{indice}-{chave}") or "",
                    "opcoes": tuple((opcoes or {}).get(chave, ())),
                }
                for chave, rotulo, tipo in campos
            ],
        }
        for indice in _indices_novos(dados, prefixo)
    ]


def _linhas_novas(dados, prefixo, campos, opcoes=None):
    """Linhas acrescentadas, agrupadas pelo índice que o servidor deu a cada uma.

    `opcoes` só existe para os campos de referência: o `select` da tela **não** é fronteira — um
    POST fabricado traria qualquer UUID —, e é aqui que a escolha é conferida contra o que o
    conteúdo vigente de fato oferece.
    """
    opcoes = opcoes or {}
    indices = _indices_novos(dados, prefixo)
    linhas = []
    for indice in indices:
        valores = {}
        vazia = True
        for chave, rotulo, tipo in campos:
            bruto = (dados.get(f"novo-{prefixo}-{indice}-{chave}") or "").strip()
            # A identidade oculta nasce preenchida no fragmento, e não é a pessoa que a escreve:
            # contá-la faria a linha deixada em branco parecer declarada (048).
            if bruto and tipo != OCULTO:
                vazia = False
            if tipo == LISTA:
                valores[chave] = [linha.strip() for linha in bruto.splitlines() if linha.strip()]
            else:
                valores[chave] = _converter(bruto, tipo, rotulo, tuple(opcoes.get(chave, ())))
        # Linha em branco é a que a pessoa acrescentou e desistiu de preencher.
        if not vazia:
            linhas.append(valores)
    return linhas


def _perfil_completo(valores):
    """Forma que `edital_snapshot` produz — um subconjunto quebraria a consulta pública."""
    return {
        "id": str(uuid4()),
        "code": valores.get("code") or "",
        "name": valores.get("name") or "",
        "description": valores.get("description") or "",
        "requirements": valores.get("requirements") or [],
        "immediateVacancies": valores.get("immediateVacancies") or 0,
        "reserveType": "NONE",
        "reserveLimit": None,
        "locality": valores.get("locality") or "",
        # Os três **precisam** estar aqui, ainda que vazios: a forma tem de ser a que
        # `edital_snapshot` produz, e um Perfil acrescentado por Retificação sem estas chaves seria
        # conteúdo de versão 3 incompleto — exatamente o que o docstring acima existe para impedir.
        "duties": valores.get("duties") or "",
        "workload": valores.get("workload") or "",
        "compensation": valores.get("compensation") or "",
        "classificationInformation": {},
        "callInformation": {},
        "competitionModalities": [],
        # As duas da versão 7, pelo mesmo motivo do comentário acima: um Perfil acrescentado por
        # Retificação sem elas nasceria com a forma da versão 6, e o guarda de
        # `test_perfil_acrescentado_nasce_com_a_forma_do_snapshot` é justamente quem impede isso.
        "declaredFacts": [],
        "classificationMilestones": [],
        # A da versão 12, pela mesma razão. Vazia diz que este Perfil não declara quadro — que é
        # legítimo, e é o que o acervo inteiro afirma —, e quem quiser declará-lo acrescenta as
        # linhas na Retificação seguinte, pela coleção que já é endereçável (025, D-005, D-006).
        "vacancyTable": [],
        # A da versão 13, pela mesma razão de novo. `None` diz que este Perfil não declara qual das
        # suas Modalidades é a ampla concorrência — e um Perfil que nasce sem Modalidade nenhuma não
        # teria mesmo o que apontar (014, FR-231).
        "generalCompetitionModalityId": None,
        # A da versão 14, e é a última por enquanto. `None` diz que este Perfil não declara reversão
        # de vaga reservada, e nunca "reverte do jeito comum" — declarar reversão num Perfil que
        # nasce sem quadro seria, além disso, regra inexequível, que a publicação recusa
        # (016, FR-245, FR-251).
        "vacancyReversion": None,
        # A sequência de convocação (184): o Perfil que nasce por Retificação não a publica — ela
        # não nasce por Retificação nesta entrega (FR-8631).
        "convocationSequence": None,
        # A da versão 15, e é a última por enquanto. `None` diz que este Perfil não declarou como
        # comunica a convocação — e nunca "convoca por publicação": as duas formas da amostra são
        # normais, e escolher uma por omissão decidiria norma no lugar do Edital (019, FR-287).
        "callForm": None,
        # As da versão 32, pela mesma razão: "não declarado", e nada se escolhe por omissão (217).
        "callAttendance": None,
        "callAttendanceEventId": None,
    }


def _evento_completo(valores, ordem):
    """Forma que `edital_snapshot` produz — um subconjunto é recusado na elaboração do ato.

    Não é a consulta pública que quebra aqui, como no Perfil: é `EVENTO_PUBLICADO`, que a
    elaboração da Retificação confere sobre o conteúdo que o ato produz. Um Evento sem as duas
    últimas chaves abaixo fazia a tela devolver "campo obrigatório não está presente" a quem só
    quis acrescentar um Evento — e nenhum teste via, porque os do domínio declaravam o Evento
    inteiro à mão.
    """
    return {
        "id": str(uuid4()),
        "type": valores.get("type") or "",
        "description": valores.get("description") or "",
        "startAt": valores.get("startAt"),
        "endAt": valores.get("endAt"),
        "order": ordem,
        "status": "PLANEJADO",
        # `""` quando a pessoa não o informou: é a grafia de "não declarado" que a D-008 da `021`
        # fixou — nunca um local institucional por padrão, que publicaria o que o Edital não disse.
        "location": valores.get("location") or "",
        # **Fixo, e não lido do formulário**: `NOVO_EVENTO` não o oferece, por decisão escrita ao
        # lado dele. `False` é a ausência de marca, e não "não informado" (009).
        "isRegistrationPeriod": False,
        # **Nasce exibido, e também fixo** (144, FR-5113): acrescentar um Evento por Retificação é
        # publicá-lo, e quem quiser ocultá-lo depois retifica o campo, que é retificável.
        "shownInPdf": True,
        # **Nasce sem vínculo** (185, degrau 28): o Evento acrescentado à mão não pertence à
        # publicação própria de Etapa nenhuma. Os que pertencem nascem pela linha dos períodos,
        # que acrescenta a marca (`_eventos_da_publicacao_propria`).
        "stageResult": None,
    }


def _anexo_completo(valores, resumo_do_artefato):
    """Forma que `edital_snapshot` produz. Um subconjunto quebraria a validação da coleção.

    O resumo vem do artefato, e não do formulário: é a mesma razão da substituição — ninguém digita
    SHA-256, e permitir declará-lo deixaria alguém afirmar bytes que não são os enviados.
    """
    artefato = str(valores.get("artifactId") or "")
    conferido = resumo_do_artefato(artefato) if artefato and resumo_do_artefato else None
    if not conferido:
        raise ValueError(
            "Arquivo do anexo (PDF): envie o arquivo do Anexo que está sendo acrescentado."
        )
    return {
        # **Nasce no fragmento e atravessa as duas fases.** Gerar aqui produziria identidade nova a
        # cada chamada de `diferencas`, e reenviar a confirmação — o duplo clique, o F5 — mudaria o
        # payload sob a mesma chave de idempotência: a segunda tentativa seria recusada por
        # conflito em vez de devolver a primeira.
        "id": str(valores.get("id") or uuid4()),
        "label": valores.get("label") or "",
        "order": valores.get("order") or 0,
        "artifactId": artefato,
        "artifactHash": conferido,
    }


def diferencas(conteudo, dados, *, resumo_do_artefato=None, descricao_do_artefato=None):
    """Alterações Normativas derivadas do que mudou entre o vigente e o que foi submetido.

    **A ordem de emissão deixou de ser a garantia de correção.** Cada alteração nomeia a
    entidade de que fala, então remover um Perfil não move os outros e nenhuma sequência produz
    resultado diferente de outra. A ordem abaixo é a que fica legível no resumo, e só isso.

    `resumo_do_artefato` é uma **função**, e não um dicionário, e a diferença é o defeito que ela
    corrige. O formulário tem duas fases — conferir e confirmar —, e o arquivo só existe na
    primeira: um mapa montado no envio volta vazio na confirmação, e a Alteração seria gravada com
    resumo em branco, para ser recusada na publicação pela própria verificação de integridade.
    Resolver por função faz o resumo ser lido do artefato nas duas fases, **no servidor**, e nunca
    trafegar por campo oculto — que o navegador poderia trocar.

    `descricao_do_artefato` é outra função, pela mesma razão, e serve ao resumo: sem ela a linha
    dizia "arquivo anterior → arquivo novo", que não permite a ninguém notar que escolheu o arquivo
    errado — e a conferência existe exatamente para isso (POLISH020-005).

    Substituir o artefato emite **duas** alterações — identidade e resumo —, porque o conteúdo
    publicado carrega as duas e uma sem a outra deixaria a versão afirmando bytes que não são os
    que ela entrega (020, FR-034, FR-035).
    """
    alteracoes, resumo = [], []
    grupos = campos_editaveis(conteudo)
    grupos_removidos = _marcados_para_remover(dados, grupos)
    removidos = [grupo["caminho"] for grupo in grupos_removidos]

    def dentro_de_removido(caminho):
        """Remover um Perfil leva junto as modalidades dele: alterá-las não teria efeito."""
        return any(
            caminho == removido or caminho.startswith(f"{removido}/") for removido in removidos
        )

    # A Modalidade acrescentada neste ato já pode ser nomeada pela sequência do Perfil dela (184):
    # trocar uma lista por outra é um ato só.
    modalidades_novas = {}
    for valores in _linhas_novas(
        dados, "modalidade", NOVA_MODALIDADE, opcoes_da_modalidade_nova(conteudo)
    ):
        if valores.get("id") and valores.get("code"):
            modalidades_novas.setdefault(valores.get("profileId"), []).append(
                (str(valores["id"]), valores["code"])
            )

    for grupo in grupos:
        # Alterar campo de linha que será removida não tem efeito e confundiria o resumo.
        if grupo["caminho"] and dentro_de_removido(grupo["caminho"]):
            continue
        # **O objeto que ainda não existe se declara inteiro, e num `REPLACE` só.**
        #
        # A tela oferece os dez campos do método do sorteio mesmo quando `drawMethod` é nulo,
        # porque é por Retificação que o acervo anterior ao degrau 10 declara o método (021,
        # FR-014). Emitir um `REPLACE` por folha endereçava caminho para dentro de um objeto que
        # não existe, e a gramática recusava o ato inteiro com `CaminhoInexistente` — a tela
        # oferecia um caminho que não chegava a lugar nenhum, que é o que o Princípio VI não
        # admite. Quem endereça o objeto endereça também a decisão que o contrato guarda sobre
        # ele: `normativeRule` de Modalidade, se um dia for oferecida ausente, é recusada aqui
        # com a razão escrita, e não com um erro de caminho.
        nascendo = {}
        da_sequencia = [
            campo for campo in grupo["campos"] if campo["chave"].startswith("convocationSequence/")
        ]
        # Já vazios, como a edição traz a sequência que o rascunho retirou, não há o que retirar.
        retirada = any(campo["valor"] for campo in da_sequencia) and all(
            (dados.get(f"campo:{campo['referencia']}", "ausente") or "").strip() == ""
            for campo in da_sequencia
        )
        for campo in grupo["campos"]:
            enviado = dados.get(f"campo:{campo['referencia']}")
            if enviado is None or (retirada and campo in da_sequencia):
                continue
            if campo["tipo"] == SEQUENCIA:
                novas = modalidades_novas.get(grupo["caminho"].rsplit("id=", 1)[-1], [])
                campo["opcoes"] = (*campo["opcoes"], *novas)
            novo_valor = _converter(
                enviado, campo["tipo"], campo["rotulo"], campo.get("opcoes", ())
            )
            anterior = _ler(conteudo, campo["caminho"])
            # **O texto apagado vira vazio onde vazio é a ausência** (146): o local do Evento, as
            # atribuições do Perfil, a descrição do critério do barema. `_converter` devolve nulo
            # para todo texto em branco, e nulo num campo que não o admite era recusado na
            # publicação — a pessoa não conseguia apagar o que a forma publicada declara opcional.
            # Quem decide é a forma publicada, e não uma lista daqui.
            if (
                novo_valor is None
                and campo["tipo"] in (TEXTO, TEXTO_LONGO)
                and vazio_e_ausencia(COLECAO_DO_TIPO.get(grupo["tipo"], ""), campo["chave"])
            ):
                novo_valor = ""
            chaves = campo.get("chave", "").split("/")
            objeto = f"{grupo['caminho']}/{chaves[0]}" if len(chaves) > 1 else ""
            if objeto and _ler(conteudo, objeto) is None:
                _encaixar(nascendo.setdefault(objeto, {}), chaves[1:], novo_valor)
                if _declarou_algo(novo_valor):
                    resumo.append(
                        {
                            "caminho": campo["caminho"],
                            "grupo": grupo["titulo"],
                            "rotulo": campo["rotulo"],
                            "antes": "—",
                            "depois": _exibir(novo_valor, campo) or "—",
                        }
                    )
                continue
            if campo["tipo"] == ARQUIVO:
                if not novo_valor or str(anterior) == str(novo_valor):
                    continue
                alteracoes.append(
                    {
                        "targetPath": campo["caminho"],
                        "operation": "REPLACE",
                        "newValue": str(novo_valor),
                    }
                )
                resumo_novo = resumo_do_artefato(str(novo_valor)) if resumo_do_artefato else None
                if not resumo_novo:
                    raise ValueError(
                        f"{campo['rotulo']}: o arquivo enviado não foi encontrado. Envie-o "
                        "novamente."
                    )
                alteracoes.append(
                    {
                        "targetPath": campo["caminho"].replace("/artifactId", "/artifactHash"),
                        "operation": "REPLACE",
                        "newValue": resumo_novo,
                    }
                )
                resumo.append(
                    {
                        "caminho": campo["caminho"],
                        "grupo": grupo["titulo"],
                        "rotulo": campo["rotulo"],
                        # O nome e o tamanho dos dois, e não "anterior/novo": a conferência é onde
                        # um arquivo trocado por engano deveria aparecer, e era a única etapa que
                        # não permitia notá-lo (POLISH020-005).
                        "antes": _descrever(descricao_do_artefato, anterior),
                        "depois": _descrever(descricao_do_artefato, novo_valor),
                    }
                )
                continue
            if campo["tipo"] == INSTANTE:
                if _mesmo_instante(anterior, novo_valor):
                    continue
            elif campo["tipo"] == SEQUENCIA:
                # Pela caixa, e não pelo valor, pela razão da lista de texto logo abaixo.
                if "\n".join(_linhas(enviado)) == campo["valor"]:
                    continue
            elif campo["tipo"] == ALCANCE:
                # O conjunto, e não a grafia: a ordem e a repetição não são alteração (T-002).
                if (novo_valor or None) == (sorted(anterior) if anterior else None):
                    continue
            elif campo["tipo"] == LISTA_DE_TEXTO:
                # **Comparar pela ida e volta, e não pelo valor cru** (026, achado da revisão).
                #
                # A caixa de texto não é uma representação reversível de qualquer lista: item que
                # não é string vira string, espaço nas pontas some, e quebra de linha dentro de um
                # item o parte em dois. Comparar o convertido com o valor publicado acusaria
                # alteração em toda lista que não sobrevivesse à ida e volta — e o formulário envia
                # **todos** os campos, de modo que corrigir a denominação de um Perfil emitiria,
                # junto, um `REPLACE` dos requisitos que ninguém pediu.
                #
                # A comparação é contra **o que a caixa trazia**, e não contra a reconversão: a
                # caixa nasceu preenchida com a forma do valor publicado, e se o que voltou é
                # idêntico byte a byte, ninguém a tocou. Comparar as duas listas convertidas não
                # resolveria — `['  Diploma  ']` e `['Diploma']` continuam diferentes, e a
                # normalização sozinha viraria "correção".
                if "\n".join(_linhas(enviado)) == _para_formulario(anterior, LISTA_DE_TEXTO):
                    continue
            elif _mesmo_texto(anterior, novo_valor):
                continue
            alteracoes.append(
                {"targetPath": campo["caminho"], "operation": "REPLACE", "newValue": novo_valor}
            )
            resumo.append(
                {
                    "caminho": campo["caminho"],
                    "grupo": grupo["titulo"],
                    "rotulo": campo["rotulo"],
                    "antes": _exibir(anterior, campo) or "—",
                    "depois": _exibir(novo_valor, campo) or "—",
                }
            )
        if retirada:
            # Os dois campos em branco são o Perfil **sem** sequência, e não uma sequência vazia,
            # que a publicação recusa: o objeto sai inteiro (184, FR-8631).
            alteracoes.append(
                {
                    "targetPath": f"{grupo['caminho']}/convocationSequence",
                    "operation": "REPLACE",
                    "newValue": None,
                }
            )
            resumo.append(
                {
                    "caminho": da_sequencia[0]["caminho"],
                    "grupo": grupo["titulo"],
                    "rotulo": "Sequência de convocação",
                    "antes": _exibir(_ler(conteudo, da_sequencia[0]["caminho"]), da_sequencia[0]),
                    "depois": "retirada do Edital",
                }
            )
        for caminho, declarado in nascendo.items():
            # Nada preenchido é nada declarado: quem abriu a tela e não escreveu o método não
            # quis criar objeto nenhum. Preenchido pela metade **vai** — e é a publicação que
            # recusa o método incompleto, com a mensagem que nomeia o campo que falta.
            if _declarou_algo(declarado):
                # O complemento entra **depois** de saber que alguém declarou algo, e nunca antes:
                # entrando antes, ele próprio contaria como declaração, e todo objeto ausente
                # nasceria a cada Retificação (048, FR-785).
                complemento = complemento_do_nascimento(
                    COLECAO_DO_TIPO.get(grupo["tipo"], ""), caminho.rsplit("/", 1)[-1]
                )
                if caminho.endswith("/appealWindow"):
                    declarado = janela_que_nasce(declarado)
                alteracoes.append(
                    {
                        "targetPath": caminho,
                        "operation": "REPLACE",
                        "newValue": {**complemento, **declarado},
                    }
                )

    for grupo in grupos_removidos:
        atual = _ler(conteudo, grupo["caminho"]) or {}
        nome = atual.get("name") or atual.get("type") or atual.get("code")
        alteracoes.append({"targetPath": grupo["caminho"], "operation": "REMOVE"})
        resumo.append(
            {
                "caminho": grupo["caminho"],
                # O título do grupo já nomeia a entidade em qualquer coleção; derivar o rótulo
                # do prefixo do caminho errava para modalidade, que também começa em /profiles.
                "grupo": grupo["titulo"],
                "rotulo": "Remoção",
                "antes": nome or "—",
                "depois": "removido do Edital",
            }
        )

    for valores in _linhas_novas(dados, "perfil", NOVO_PERFIL):
        alteracoes.append(
            {
                "targetPath": "/profiles/-",
                "operation": "ADD",
                "newValue": _perfil_completo(valores),
            }
        )
        resumo.append(
            {
                "caminho": "/profiles/-",
                "grupo": f"Perfil {valores.get('code') or ''}".strip(),
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": valores.get("name") or "novo Perfil",
            }
        )

    # As Modalidades acrescentadas vêm **antes** das linhas do quadro, e é só ordem de leitura: cada
    # alteração nomeia a entidade de que fala, e a linha da cota nova já sai daqui, junto dela.
    codigos_por_perfil = _codigos_que_continuam(conteudo, set(removidos))
    for valores in _linhas_novas(
        dados, "modalidade", NOVA_MODALIDADE, opcoes_da_modalidade_nova(conteudo)
    ):
        emitidas, linhas = _modalidade_nova(valores, conteudo, codigos_por_perfil)
        alteracoes.extend(emitidas)
        da_modalidade = f"/profiles/id={valores['profileId']}/competitionModalities/-"
        resumo.extend({**linha, "caminho": da_modalidade} for linha in linhas)

    # Uma vez, e não uma por linha: `opcoes_da_linha_nova` percorre todos os Perfis, Modalidades e
    # Anexos do conteúdo vigente, e ele não muda dentro do laço.
    opcoes_da_linha = opcoes_da_linha_nova(conteudo)
    for valores in _linhas_novas(dados, "linha-do-quadro", NOVA_LINHA_DO_QUADRO, opcoes_da_linha):
        perfil_id = valores.get("profileId")
        if not perfil_id:
            raise ValueError("Perfil: a linha do quadro precisa dizer a que Perfil ela pertence.")
        quantidade = valores.get("immediateVacancies")
        # **Em branco não vira zero, e a recusa é a resposta certa** (FR-159, D-006). Aqui a linha
        # só existe porque alguém clicou para acrescentá-la: engolir o vazio como `0` publicaria
        # "este recorte tem zero vagas" — afirmação normativa que ninguém fez —, e descartá-la em
        # silêncio faria o acréscimo pedido não acontecer sem dizer por quê.
        #
        # É por isso que a regra aqui **difere** da composição, onde a linha em branco é ignorada:
        # lá as linhas são oferecidas para toda Modalidade declarada, e não declarar a quantidade
        # de uma delas é a forma de dizer "o Edital não repartiu esta". Quem quiser mesmo dizer
        # zero digita zero, e é o que a mensagem manda fazer.
        if quantidade is None:
            raise ValueError(
                "Vagas imediatas: a linha do quadro precisa dizer quantas vagas o recorte tem. "
                "Em branco significa quantidade não declarada, e não zero — para declarar zero, "
                "digite 0. Para desistir do acréscimo, use 'Não acrescentar esta linha'."
            )
        recorte = next(
            (
                rotulo
                for identificador, rotulo in opcoes_da_linha["modalityId"]
                if identificador == valores.get("modalityId")
            ),
            "Ampla concorrência",
        )
        alteracoes.append(
            {
                "targetPath": f"/profiles/id={perfil_id}/vacancyTable/-",
                "operation": "ADD",
                "newValue": {
                    # A identidade nasce **aqui**, e é ela que a Retificação seguinte usa para
                    # alcançar a linha: acrescentar sem identidade produziria linha endereçável só
                    # por posição, que é o que o sistema proíbe (FR-170, FR-171).
                    "id": str(uuid4()),
                    "modalityId": valores.get("modalityId") or None,
                    "immediateVacancies": quantidade,
                },
            }
        )
        resumo.append(
            {
                "caminho": f"/profiles/id={perfil_id}/vacancyTable/-",
                "grupo": f"Linha do quadro {recorte}",
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": contagem(quantidade, "vaga,vagas"),
            }
        )

    opcoes_do_criterio = opcoes_do_criterio_novo(conteudo)
    ordens_por_marco = _ordens_que_continuam(conteudo, set(removidos))
    for valores in _linhas_novas(dados, "criterio", NOVO_CRITERIO, opcoes_do_criterio):
        caminho, criterio = _criterio_novo(valores, conteudo, ordens_por_marco)
        alteracoes.append({"targetPath": caminho, "operation": "ADD", "newValue": criterio})
        resumo.append(
            {
                "caminho": caminho,
                "grupo": "Critério de desempate "
                + dict(opcoes_do_criterio["milestone"]).get(valores.get("milestone"), ""),
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": (
                    f"{criterio['order']} — {dict(TIPOS_DE_CRITERIO).get(criterio['type'], '')}"
                    f": {dict(opcoes_do_criterio['target']).get(valores.get('target'), '')}"
                ),
            }
        )

    # Os critérios do barema acrescentados (146, FR-5210). A soma que deixa de fechar com a máxima
    # da Etapa é recusada pela conferência do conteúdo consolidado, e a mensagem diz o valor que a
    # máxima precisa ter: quem acrescenta corrige a máxima no mesmo ato.
    opcoes_do_barema_novo = opcoes_do_criterio_de_avaliacao_novo(conteudo)
    for valores in _linhas_novas(
        dados, PREFIXO_DO_CRITERIO_DE_AVALIACAO, NOVO_CRITERIO_DE_AVALIACAO, opcoes_do_barema_novo
    ):
        caminho, criterio = _criterio_de_avaliacao_novo(valores)
        alteracoes.append({"targetPath": caminho, "operation": "ADD", "newValue": criterio})
        resumo.append(
            {
                "caminho": caminho,
                "grupo": "Critério do barema da Etapa "
                + dict(opcoes_do_barema_novo["stage"]).get(valores.get("stage"), ""),
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": f"{criterio['name'] or 'novo critério'} — "
                f"{pdf.pontuacao_do_criterio(criterio)}",
            }
        )

    for valores in _linhas_novas(dados, "anexo", NOVO_ANEXO):
        alteracoes.append(
            {
                "targetPath": "/attachments/-",
                "operation": "ADD",
                "newValue": _anexo_completo(valores, resumo_do_artefato),
            }
        )
        resumo.append(
            {
                "caminho": "/attachments/-",
                "grupo": f"Anexo {valores.get('order') or ''}".strip(),
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": valores.get("label") or "novo Anexo",
            }
        )

    # **O vínculo não sobrevive ao alvo** (020, FR-022). Remover o Anexo sem desfazer a referência
    # deixaria o conteúdo com um requisito apontando o que aquela versão não publica, e a validação
    # recusaria o ato inteiro — a pessoa veria a recusa e não teria como resolvê-la, porque tirar o
    # anexo e soltar o vínculo são coisas que ela faria no mesmo lugar.
    #
    # A alteração é emitida **e aparece no resumo**: desfazer em silêncio seria o sistema decidindo
    # conteúdo normativo sem dizer.
    #
    # **E só quando ninguém já decidiu por aquele caminho.** A T065 pôs o vínculo na tela, então a
    # pessoa pode remover o Anexo A e escolher o B no mesmo ato — e as duas alterações cairiam
    # sobre o mesmo caminho, com a automática por último, apagando a escolha. Quem decide é quem
    # compõe; o automático existe para o caso em que ninguém decidiu.
    ja_endereçados = {alteracao["targetPath"] for alteracao in alteracoes}
    anexos_removidos = {
        caminho.split("id=", 1)[-1]
        for caminho in removidos
        if caminho.startswith("/attachments/id=")
    }
    for documento in conteudo.get("documentRequirements") or []:
        vinculo = str(documento.get("attachmentId") or "")
        caminho_do_vinculo = f"/documentRequirements/id={documento.get('id', '')}/attachmentId"
        if caminho_do_vinculo in ja_endereçados:
            continue
        if vinculo and vinculo in anexos_removidos:
            alteracoes.append(
                {
                    "targetPath": caminho_do_vinculo,
                    "operation": "REPLACE",
                    "newValue": None,
                }
            )
            resumo.append(
                {
                    "caminho": caminho_do_vinculo,
                    "grupo": f"Documento {documento.get('name', '')}".strip(),
                    "rotulo": "Modelo que o Edital fornece",
                    "antes": "o Anexo removido",
                    "depois": "não fornece modelo",
                }
            )

    # **A linha do quadro NÃO ganha o equivalente disto, e a recusa é a resposta certa** (025,
    # D-008, FR-172). É o padrão que se copiaria sem pensar: remover a Modalidade e emitir sozinho
    # o `REMOVE` da linha que a aponta. Lá em cima, a emissão automática desfaz um **vínculo** —
    # o requisito deixa de fornecer modelo, e nenhum valor normativo se perde. Aqui ela apagaria
    # uma **quantidade publicada** como efeito colateral de outro movimento, e quem retifica não
    # veria o número sumir. A D-008 recusou essa alternativa por escrito.
    #
    # O que acontece em vez disso: `validate_for_publication` recusa o ato, nomeando a linha que o
    # impede, e quem retifica declara os dois movimentos. Remover a Modalidade **e** a linha no
    # mesmo ato passa — a verificação é sobre o conteúdo resultante, e não sobre cada operação.
    eventos_removidos = [caminho for caminho in removidos if caminho.startswith("/schedule/")]
    proxima_ordem = len(conteudo.get("schedule") or []) - len(eventos_removidos)
    for deslocamento, valores in enumerate(_linhas_novas(dados, "evento", NOVO_EVENTO)):
        alteracoes.append(
            {
                "targetPath": "/schedule/-",
                "operation": "ADD",
                "newValue": _evento_completo(valores, proxima_ordem + deslocamento + 1),
            }
        )
        resumo.append(
            {
                "caminho": "/schedule/-",
                "grupo": f"Evento {valores.get('type') or ''}".strip(),
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": valores.get("description") or "novo Evento",
            }
        )
        # Linha própria, e não sufixo da descrição: o local é o que a pessoa candidata vai seguir
        # para comparecer, e a conferência existe para quem retifica notar que digitou o lugar
        # errado antes de o ato ser gravado.
        if valores.get("location"):
            resumo.append(
                {
                    "caminho": "/schedule/-",
                    "grupo": f"Evento {valores.get('type') or ''}".strip(),
                    "rotulo": "Local",
                    "antes": "—",
                    "depois": valores["location"],
                }
            )

    _eventos_da_publicacao_propria(conteudo, dados, alteracoes, resumo, removidos)
    resumo.extend(_cadastro_retificado(conteudo, alteracoes))
    return alteracoes, resumo


def _eventos_da_publicacao_propria(conteudo, dados, alteracoes, resumo, removidos):
    """As marcas acompanham o regime da Etapa na Retificação (185, FR-8713, D-010, D-013).

    **Desligar desvincula, e não remove.** A Etapa que passa a Não, ou que sai do Edital, perde as
    marcas; os Eventos dela continuam no Cronograma, como na composição, e o resumo diz isso, Evento
    a Evento. Quem quiser retirá-los retifica o Cronograma no mesmo ato, como qualquer Evento.

    **Ligar e trocar escolhem o Evento**, na linha "Publicações próprias da etapa": adotar marca um
    Evento vigente (`REPLACE` da marca), criar acrescenta o Evento inteiro já marcado — no fim do
    Cronograma, porque a posição dos publicados não se retifica (D-014) —, e o Evento que deixa o
    papel perde a marca. Com ato dependente, `retificacoes.py` recusa antes, nos três sentidos.

    As marcas se acumulam por Evento e saem uma vez cada: o mesmo Evento pode perder a marca de uma
    Etapa desligada e ganhar a de outra no mesmo ato, e duas Alterações no mesmo caminho seriam
    ambíguas.
    """
    desligadas = {
        alteracao["targetPath"].split("/")[2].removeprefix("id=")
        for alteracao in alteracoes
        if alteracao.get("operation") == "REPLACE"
        and alteracao["targetPath"].startswith("/stages/")
        and alteracao["targetPath"].endswith("/ownResultPublication")
        and alteracao.get("newValue") is not True
    } | {
        caminho.removeprefix("/stages/id=")
        for caminho in removidos
        if caminho.startswith("/stages/id=") and caminho.count("/") == 2
    }
    eventos = {
        str(evento.get("id")): evento
        for evento in conteudo.get("schedule") or []
        if isinstance(evento, dict) and f"/schedule/id={evento.get('id')}" not in removidos
    }
    etapas = {str(etapa.get("id")): etapa for etapa in conteudo.get("stages") or []}
    # `{identidade do Evento: marca nova}`; a ausência é "não muda".
    marcas = {}
    for identidade, evento in eventos.items():
        vinculo = vinculo_do_evento(evento)
        if vinculo is not None and vinculo[0] in desligadas:
            marcas[identidade] = None
    acrescentados = sum(
        1
        for alteracao in alteracoes
        if alteracao.get("operation") == "ADD" and alteracao["targetPath"] == "/schedule/-"
    )
    tirados = sum(
        1
        for alteracao in alteracoes
        if alteracao.get("operation") == "REMOVE"
        and alteracao["targetPath"].startswith("/schedule/")
    )
    ordem = len(conteudo.get("schedule") or []) - tirados + acrescentados
    novos = []
    escolhidos = {}
    for valores in _linhas_novas(
        dados,
        PREFIXO_DOS_PERIODOS_DO_RESULTADO,
        NOVOS_PERIODOS_DO_RESULTADO,
        opcoes_dos_periodos_do_resultado(conteudo),
    ):
        etapa_id = valores.get("stageId")
        if not etapa_id:
            raise ValueError("Publicações próprias da etapa: escolha a Etapa.")
        nome = (etapas.get(etapa_id) or {}).get("name") or ""
        atuais = {
            papel: str(evento.get("id"))
            for papel, evento in eventos_do_resultado(conteudo, etapa_id).items()
        }
        for papel, rotulo in PAPEIS_DO_RESULTADO.items():
            escolha = valores.get(f"{papel}/eventId")
            if not escolha or escolha == atuais.get(papel):
                continue
            if escolha == ESCOLHA_DE_NOVO_EVENTO:
                inicio = valores.get(f"{papel}/startAt")
                if not inicio:
                    raise ValueError(
                        f"Publicações próprias da etapa: informe o início do novo Evento de "
                        f"«{rotulo}» da Etapa {nome}."
                    )
                ordem += 1
                novos.append(
                    {
                        **_evento_completo(
                            {
                                "type": rotulo,
                                "description": f"{rotulo} — {nome}".strip(" —"),
                                "startAt": inicio,
                                "endAt": valores.get(f"{papel}/endAt"),
                            },
                            ordem,
                        ),
                        "stageResult": {"stageId": etapa_id, "role": papel},
                    }
                )
            else:
                # As opções vêm do conteúdo vigente inteiro, e `eventos` não tem os que este ato
                # remove: escolher um deles era KeyError, e a tela respondia 500.
                if escolha not in eventos:
                    raise ValueError(
                        f"Publicações próprias da etapa: o Evento escolhido para «{rotulo}» da "
                        f"Etapa {nome} sai do Edital nesta Retificação. Escolha outro, ou não o "
                        "remova."
                    )
                if escolha in escolhidos:
                    raise ValueError(
                        f"Publicações próprias da etapa: o Evento «"
                        f"{eventos[escolha].get('description') or ''}» foi escolhido para dois "
                        "papéis. Um Evento cumpre um papel só."
                    )
                # O Evento de outra Etapa só muda de dono se a outra Etapa o solta neste ato
                # (D-012): uma Etapa por Evento, e a troca entre papéis da mesma Etapa é livre.
                dono = vinculo_do_evento(eventos[escolha])
                solto = escolha in marcas and marcas[escolha] is None
                if dono is not None and dono[0] != etapa_id and not solto:
                    raise ValueError(
                        f"Publicações próprias da etapa: o Evento «"
                        f"{eventos[escolha].get('description') or ''}» já é "
                        f"{PAPEL_COM_ARTIGO[dono[1]]} da Etapa "
                        f"{(etapas.get(dono[0]) or {}).get('name') or ''}."
                    )
                escolhidos[escolha] = papel
                marcas[escolha] = {"stageId": etapa_id, "role": papel}
            # O Evento atual do papel perde a marca, salvo se o ato o remove inteiro.
            if atuais.get(papel) in eventos and atuais[papel] not in escolhidos:
                marcas.setdefault(atuais[papel], None)
    for identidade, marca in marcas.items():
        evento = eventos[identidade]
        if (evento.get("stageResult") or None) == marca:
            continue
        alteracoes.append(
            {
                "targetPath": f"/schedule/id={identidade}/stageResult",
                "operation": "REPLACE",
                "newValue": marca,
            }
        )
        etapa = (etapas.get((marca or {}).get("stageId")) or {}).get("name") or ""
        resumo.append(
            {
                "caminho": f"/schedule/id={identidade}/stageResult",
                "grupo": f"Evento {evento.get('type') or ''}".strip(),
                "rotulo": "Publicação própria",
                "antes": evento.get("description") or "—",
                "depois": (
                    f"passa a ser {PAPEL_COM_ARTIGO[marca['role']]} da Etapa {etapa}"
                    if marca
                    else "deixa de ser associado a uma Etapa e continua no Cronograma"
                ),
            }
        )
    for evento in novos:
        alteracoes.append({"targetPath": "/schedule/-", "operation": "ADD", "newValue": evento})
        resumo.append(
            {
                # Quem o declara é a linha "Publicações próprias da etapa", e não um Evento novo.
                "caminho": "/stages/-",
                "grupo": f"Evento {evento['type']}",
                "rotulo": "Acréscimo",
                "antes": "—",
                "depois": f"{evento['description']}, associado à publicação própria da Etapa",
            }
        )


def _cadastro_retificado(conteudo, alteracoes):
    """A linha derivada "Cadastro de reserva", quando o corte mudou o número (162, FR-6950).

    **O número não é campo**, e por isso nenhuma alteração o nomeia: quem retifica o excedente de 3
    para 5 precisa ler, na conferência, que o cadastro do Perfil passa de "até 3" a "até 5". O
    conteúdo retificado é o vigente com as alterações aplicadas numa cópia; a que não se aplica é
    a publicação quem recusa, com a mensagem dela, e aqui só não produz linha.
    """
    if not alteracoes:
        return []
    depois = copy.deepcopy(conteudo)
    for alteracao in alteracoes:
        try:
            apply_change(depois, alteracao)
        except (ValueError, KeyError, TypeError):
            return []
    finais = {
        str(perfil.get("id")): perfil
        for perfil in depois.get("profiles") or []
        if isinstance(perfil, dict)
    }
    linhas = []
    for perfil in conteudo.get("profiles") or []:
        if not isinstance(perfil, dict) or str(perfil.get("id")) not in finais:
            continue
        antes = cadastro_de_reserva.do_perfil(perfil)
        if antes.especie != cadastro_de_reserva.LIMITADO or antes.legado:
            continue
        novo = cadastro_de_reserva.do_perfil(finais[str(perfil.get("id"))])
        if antes.descricao_curta() == novo.descricao_curta():
            continue
        nome = f"{perfil.get('code', '')} — {perfil.get('name', '')}".strip(" —")
        linhas.append(
            {
                "caminho": f"/profiles/id={perfil.get('id')}",
                "grupo": f"Perfil {nome}",
                "rotulo": "Cadastro de reserva",
                "antes": antes.descricao_curta(),
                "depois": novo.descricao_curta(),
            }
        )
    return linhas
