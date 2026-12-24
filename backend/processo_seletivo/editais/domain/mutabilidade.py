"""O que pode ser corrigido depois de publicado, e o que não pode — campo a campo.

Toda vez que o conteúdo publicado de um Edital ganha um campo, alguém precisa ter decidido se ele
pode ser corrigido depois da publicação. Até a `026`, ninguém decidia: a auditoria de 13/09/2026
mediu de 13 a 23 campos de norma publicada por Edital sobre os quais não existia decisão nenhuma —
nem "sim", nem "não", nem "não se aplica".

**Decidir depois é tarde por construção.** O precedente está escrito no próprio código, sobre o
`callForm`: *"o primeiro Edital publicado com a forma declarada nasceria irretificável nela"*. Por
isso este módulo existe antes da interface, e por isso um teste-guardião compara o que o snapshot
publica com o que este dicionário classifica, falhando por **omissão** nos dois sentidos.

**A chave é `(coleção, caminho relativo)`**, e nunca o nome do campo. O nome colide entre coleções
— `name` existe em cinco, `order` em três —, e o último segmento colide dentro da mesma coleção:
`drawMethod/normalization/rule` e `drawMethod/substitutionRule/rule` dariam a mesma chave, e o
contrato não conseguiria representar nominalmente os dez campos do método do sorteio. O caminho
relativo é a grafia que `interface/retificacao.py` já pratica em `CAMPOS_REGRA`.

**A classificação vigente governa os atos futuros** (D-011), inclusive sobre Edital publicado antes
dela: uma Retificação é ato novo, praticado hoje, sob a norma de hoje. O que nenhuma reclassificação
alcança é o conteúdo já publicado, que a Constituição torna imutável. Congelar a classificação em
cada Publicação foi considerado e recusado — faria o contrato deixar de ser código, obrigaria o
guardião a guardar toda classificação histórica, e prenderia cada Edital à classificação do dia em
que foi publicado, que é o precedente do `callForm` outra vez.

**Nenhuma heurística atribui natureza** (D-008). Cada campo é decidido nominalmente, e a decisão
viaja com a razão. Uma classificação inferida por regra geral seria a mesma omissão de hoje, com
aparência de método.

**Dois limites conhecidos, e os dois são deliberados.**

O primeiro é de escopo: a *forma* das seis coleções aninhadas continua não declarada em
`validation.py` (015, T-009). Enumerar um campo e declarar o tipo dele são coisas diferentes, e o
contrato precisa só da primeira (FR-300).

O segundo é de alcance: o guardião cobre **todo campo que o Edital máximo publica**, e não "todo
campo que existir". Campo que só apareça sob condição que a fixture não exercita fica fora da
enumeração até a fixture exercitá-la — lista vazia é o caso concreto, porque `[]` não distingue
coleção sem itens de campo de lista sem valores. Enumerar estaticamente do código do emissor
cobriria todo ramo condicional, e foi recusado: enumeraria a forma que o emissor **escreve**, e não
a que o conteúdo **tem**, que é a diferença que descobriu o `location`.

**Conferido contra a amostra real de Editais em 13/09/2026.** O que os Editais do Cefor de fato
retificam é o Cronograma — "ANEXO I – CRONOGRAMA (RETIFICADO)" aparece literalmente em dois deles —,
e nada na amostra contradiz as exclusões escritas aqui: nenhum Edital lido corrige o próprio número,
o ano, o catálogo de seções ou a chave de um documento exigido.
"""

from dataclasses import dataclass
from enum import StrEnum


class Natureza(StrEnum):
    """As quatro naturezas de mutabilidade. Partição total e exclusiva (D-001)."""

    #: Corrigível administrativamente depois da publicação. A tela de Retificação o oferece.
    RETIFICAVEL = "RETIFICAVEL"
    #: Mudá-lo exige outro mecanismo. Carrega razão **normativa** escrita (D-002).
    NAO_RETIFICAVEL = "NAO_RETIFICAVEL"
    #: Muda como consequência de outro campo. Não aparece na tela, e não precisa de razão própria.
    DERIVADO = "DERIVADO"
    #: Não pertence ao objeto de Retificação: identidade, ou estrutura que outra coleção endereça.
    ESTRUTURAL = "ESTRUTURAL"


class ContratoInvalido(Exception):
    """Entrada incoerente do contrato. Levanta na **carga do módulo**, e não num teste.

    Quem escreve o contrato descobre no `import`, e não depois de rodar a suíte inteira.
    """


@dataclass(frozen=True)
class Mutabilidade:
    """A decisão sobre um campo publicado.

    `razao` é obrigatória para `NAO_RETIFICAVEL` e proibida para as outras três: derivado e
    estrutural se explicam pela própria natureza, e retificável não precisa justificar-se.

    **A razão precisa ser normativa, e não técnica** (D-002). Uma razão que descreva limitação de
    implementação — "caixa de texto publicaria valor que o cálculo não interpreta" — deixa de valer
    quando a limitação some, e ninguém percebe. Uma que descreva norma — "trocar o tipo do fato
    reinterpretaria valor já congelado" — continua valendo. Isso nenhum código confere: é leitura
    humana, em revisão de código.

    `fechou_caminho` é a marca da FR-315: esta entrada resulta de uma reclassificação que **fechou**
    um caminho de correção que existia. Só faz sentido com `NAO_RETIFICAVEL`.

    **O que a marca é**: declaração de quem reclassificou, como a razão já é. O contrato guarda só o
    vigente (D-011), então nada aqui *detecta* a transição — quem a vê é a revisão de código, no
    diff, e a marca é o que faz o diff dizer o que aconteceu em vez de só mostrar uma palavra
    trocada.

    **O que a marca não é**: garantia de que toda transição R→N seja marcada. Isso exigiria guardar
    o passado, que é a alternativa que a D-011 recusou. A verificação cobre uma direção só — marca
    incoerente é recusada; marca ausente, não.
    """

    natureza: Natureza
    razao: str = ""
    fechou_caminho: bool = False

    def __post_init__(self):
        if self.natureza is Natureza.NAO_RETIFICAVEL and not self.razao.strip():
            raise ContratoInvalido(
                "Natureza 'não retificável' exige razão escrita, e a razão precisa ser normativa: "
                "sem ela a exclusão é indistinguível de esquecimento."
            )
        if self.natureza is not Natureza.NAO_RETIFICAVEL and self.razao:
            raise ContratoInvalido(
                f"Natureza {self.natureza} não carrega razão: derivado e estrutural se explicam "
                "pela própria natureza, e retificável não precisa justificar-se."
            )
        if self.fechou_caminho and self.natureza is not Natureza.NAO_RETIFICAVEL:
            raise ContratoInvalido(
                "A marca de caminho fechado só cabe em 'não retificável': ela registra que uma "
                "reclassificação retirou capacidade de quem já publicou (FR-315)."
            )


def retificavel() -> Mutabilidade:
    return Mutabilidade(Natureza.RETIFICAVEL)


def nao_retificavel(razao: str, *, fechou_caminho: bool = False) -> Mutabilidade:
    return Mutabilidade(Natureza.NAO_RETIFICAVEL, razao, fechou_caminho)


def derivado() -> Mutabilidade:
    return Mutabilidade(Natureza.DERIVADO)


def estrutural() -> Mutabilidade:
    return Mutabilidade(Natureza.ESTRUTURAL)


#: O nome da coleção que designa a raiz do Edital — os campos soltos do conteúdo canônico.
#: Palavra, e não `""`: ela aparece em mensagem de falha, e "raiz" diz o que `''` não diz.
RAIZ = "raiz"

#: Os objetos **opacos**: o conteúdo de dentro deles não tem forma declarada, e o conjunto de
#: folhas que carregam depende do Edital. A travessia **não desce** neles, e o contrato classifica
#: cada um inteiro.
#:
#: **O critério é quem lê, e não ser `JSONField`.** `rounding` do marco e `parameters` do critério
#: de desempate também são `JSONField` livre — e não são opacos: `classificacao/domain/combinacao`
#: valida `scale` e `mode`, e `classificacao/domain/desempate` lê `stageId`/`factId`. A forma deles
#: é conhecida e o cálculo depende dela; tratá-los como opacos seria classificar **por onde o dado
#: está guardado**, que é razão técnica — exatamente o que a D-002 proíbe.
#:
#: Declarar um objeto como opaco é decisão escrita. Um `grep` que encontre leitor para um opaco
#: declarado é o sinal de que a declaração envelheceu.
OPACOS = frozenset(
    {
        ("profiles", "classificationInformation"),
        ("profiles", "callInformation"),
        ("competitionModalities", "normativeRule/calculation"),
        ("competitionModalities", "normativeRule/rounding"),
        ("competitionModalities", "normativeRule/distribution"),
        ("competitionModalities", "normativeRule/callRules"),
    }
)


#: A classificação de cada campo do conteúdo canônico publicado, transcrita da matriz aprovada em
#: 13/09/2026 (`specs/026-contrato-de-mutabilidade-normativa/matriz.md`).
#:
#: A ordem segue a do conteúdo publicado, e não a alfabética: quem confere lê na mesma sequência em
#: que `publish_edital.edital_snapshot` emite.
CONTRATO: dict[tuple[str, str], Mutabilidade] = {
    # ---- Raiz do Edital ---------------------------------------------------------------------
    (RAIZ, "schemaVersion"): estrutural(),
    (RAIZ, "editalId"): estrutural(),
    (RAIZ, "processoId"): estrutural(),
    (RAIZ, "processoCode"): derivado(),
    (RAIZ, "processoTitle"): derivado(),
    (RAIZ, "number"): nao_retificavel(
        "O número do Edital é como o certame é citado em todo lugar — outros atos, ofícios, o "
        "Diário. Trocá-lo por Retificação faria dois documentos nomearem coisas diferentes com o "
        "mesmo nome."
    ),
    (RAIZ, "year"): nao_retificavel(
        "Mesma razão do número: ano e número identificam o certame perante terceiros, e a "
        "identificação não se corrige sem desfazer as citações que já existem."
    ),
    (RAIZ, "title"): retificavel(),
    (RAIZ, "description"): retificavel(),
    # **Retificável, e a decisão não é desta spec.** A matriz o classificou como não retificável
    # argumentando que reduzi-lo invalidaria inscrição já aceita. O sistema decide o contrário, e
    # trata a consequência: `tests/integration/inscricoes/test_fatos_congelados` reduz o teto por
    # Retificação e afirma que a inscrição já submetida **permanece** — "publicação anterior não se
    # reescreve: quem entrou sob a norma que a admitia permanece".
    #
    # Encontrado ao ligar o contrato à API, na revisão do PR #114.
    (RAIZ, "maxInscricoesPorCandidato"): retificavel(),
    # O tratamento de CPF coincidente nasce antes da publicação (182, FR-8400 e FR-8401).
    # Canal e instruções podem ser corrigidos; janelas, retenção e regra de efeitos mudariam
    # direitos e a interpretação de inscrições já recebidas.
    (RAIZ, "coincidentCpfRule/evidenceEventId"): nao_retificavel(
        "Mudar a janela depois da publicação alteraria o prazo concedido a quem já se inscreveu."
    ),
    (RAIZ, "coincidentCpfRule/reviewEventId"): nao_retificavel(
        "Mudar a janela depois da publicação alteraria o prazo de revisão já concedido."
    ),
    # **Os dois textos não se corrigem mais** (193, FR-9504). A regra deixou de governar caso,
    # prazo e aviso; corrigi-la por Retificação publicaria um texto sem efeito nenhum.
    (RAIZ, "coincidentCpfRule/institutionalEmail"): nao_retificavel(
        "Desde a 193 o tratamento de CPF coincidente não usa canal próprio; o e-mail publicado "
        "não governa nada, e corrigi-lo não teria efeito."
    ),
    (RAIZ, "coincidentCpfRule/instructions"): nao_retificavel(
        "Desde a 193 a orientação ao candidato é uma só, do sistema; o texto publicado não "
        "governa nada, e corrigi-lo não teria efeito."
    ),
    (RAIZ, "coincidentCpfRule/retentionDays"): nao_retificavel(
        "O prazo publicado governa a guarda de evidência sensível e não pode mudar retroativamente."
    ),
    (RAIZ, "coincidentCpfRule/effectiveRegistrationRule"): nao_retificavel(
        "A regra define qual inscrição produz vantagem e não é mera correção de redação."
    ),
    # ---- validity (187) ----------------------------------------------------------------------
    # A regra de validade do processo seletivo (187, FR-8936 a FR-8939). **Retificável nos quatro
    # campos, e só pela natureza**: o que a Retificação pode mudar depende do que já aconteceu — o
    # início registrado, a prorrogação, a expiração —, e isso é fato da execução, que o contrato
    # estático não enxerga. A conferência que lê os fatos é `_recusar_mudanca_da_validade`
    # (`publicacoes/application/retificacoes.py`, D-009): antes do início tudo muda; depois dele só
    # o que concede; depois de expirada, nada.
    (RAIZ, "validity/anchor"): retificavel(),
    (RAIZ, "validity/duration/amount"): retificavel(),
    (RAIZ, "validity/duration/unit"): retificavel(),
    (RAIZ, "validity/extension"): retificavel(),
    # ---- matriculationRequest (029) ----------------------------------------------------------
    (RAIZ, "matriculationRequest/moment"): nao_retificavel(
        "O momento da coleta define o que foi exigido de quem já se inscreveu. Mudá-lo depois da "
        "publicação ou invalida inscrição submetida — quem enviou sem requerimento porque o Edital "
        "o pedia na convocação passaria a estar incompleto — ou cobra dado de quem já cumpriu o "
        "que o Edital pedia. Não é correção de redação: é outra exigência."
    ),
    (RAIZ, "matriculationRequest/declarationText"): retificavel(),
    # A pergunta sobre o município do candidato (205, FR-10907, D-007).
    (RAIZ, "requestsResidenceMunicipality"): nao_retificavel(
        "A pergunta foi feita, ou não, a quem já se inscreveu sob o Edital publicado. Ligá-la ou "
        "desligá-la no meio do prazo deixaria parte dos inscritos com a resposta e parte sem, e "
        "mudaria o que o Edital disse que faria com o dado de quem já respondeu."
    ),
    # Onde a convocação é publicada (217, FR-12023), pela razão da forma de atender, no Perfil.
    (RAIZ, "callVenue"): retificavel(),
    (RAIZ, "callVenueAddress"): retificavel(),
    # ---- priorityGroups (204, FR-10806) -------------------------------------------------------
    # **Todos retificáveis, menos a identidade.** Nome e definição se corrigem a qualquer tempo. A
    # lista — acrescentar, retirar e reordenar — se corrige até a primeira inscrição enviada, e quem
    # recusa depois dela é `retificacoes.py`: a condição depende de fato do mundo, e este contrato
    # só sabe da forma. A troca de duas posições são duas Alterações do mesmo ato.
    ("priorityGroups", "id"): estrutural(),
    ("priorityGroups", "position"): retificavel(),
    ("priorityGroups", "name"): retificavel(),
    ("priorityGroups", "definition"): retificavel(),
    # O método do sorteio comum ao Edital (030, FR-429). **Nove entradas, espelhando as do marco**
    # — e são nove, e não dez: a Etapa que habilita a participar do sorteio é do marco, porque
    # depende de quais Etapas aquele marco enumera, e um valor comum a todos endereçaria Etapa que
    # parte deles não mede.
    #
    # Retificáveis pela mesma razão que as do marco: a `021` determina que alterar o método é
    # Retificação, e a fronteira do congelamento já existe — a relação congelada carrega o seu
    # `metodo_hash` e não relê o vigente.
    #
    # **As nove do marco permanecem**, e não são substituídas: elas endereçam a divergência, e
    # Edital publicado depende delas.
    (RAIZ, "drawMethod/algorithm"): retificavel(),
    (RAIZ, "drawMethod/source"): retificavel(),
    (RAIZ, "drawMethod/occurrence"): retificavel(),
    (RAIZ, "drawMethod/occurrenceAt"): retificavel(),
    (RAIZ, "drawMethod/derivation"): retificavel(),
    (RAIZ, "drawMethod/normalization/rule"): retificavel(),
    (RAIZ, "drawMethod/normalization/text"): retificavel(),
    (RAIZ, "drawMethod/substitutionRule/rule"): retificavel(),
    (RAIZ, "drawMethod/substitutionRule/text"): retificavel(),
    # ---- profiles ---------------------------------------------------------------------------
    ("profiles", "id"): estrutural(),
    ("profiles", "code"): estrutural(),
    ("profiles", "name"): retificavel(),
    ("profiles", "description"): retificavel(),
    # Canário 2 da `026` (FR-306). **A unidade endereçável é a lista inteira**, e não o item: texto
    # em lista não tem identidade estável, e "o terceiro requisito" não é endereçar — é contar. Um
    # ato que diz "onde se lê, leia-se" precisa nomear o que substitui, e o que ele pode nomear
    # aqui é a lista. A tela a oferece como uma linha por requisito; linha em branco não vira
    # requisito vazio, porque `""` publicado afirmaria exigência sem texto.
    ("profiles", "requirements"): retificavel(),
    ("profiles", "immediateVacancies"): retificavel(),
    ("profiles", "reserveType"): nao_retificavel(
        "A espécie do cadastro reserva define o que o Edital ofereceu: nenhum, limitado ou "
        "ilimitado. Quem se inscreveu decidiu concorrer sabendo se havia reserva e de que tipo; "
        "trocá-la depois não corrige um erro de redação, oferece outra coisa. O limite dentro da "
        "espécie é parâmetro, e esse se corrige."
    ),
    ("profiles", "reserveLimit"): retificavel(),
    ("profiles", "locality"): retificavel(),
    ("profiles", "duties"): retificavel(),
    ("profiles", "workload"): retificavel(),
    ("profiles", "compensation"): retificavel(),
    ("profiles", "classificationInformation"): nao_retificavel(
        "O domínio não reconhece forma nem semântica para este objeto; portanto, não consegue "
        "determinar o que seria uma correção administrativa válida. Atribuir-lhe significado "
        "normativo exige decisão e especificação próprias, não uma Retificação. "
        "Nenhum canal do sistema exibe este conteúdo hoje, e isso é evidência do problema e não a "
        "justificativa: não é por faltar tela que ele não se corrige — é por não haver o que se "
        "corrija."
    ),
    ("profiles", "callInformation"): nao_retificavel(
        "Mesma razão: o domínio não reconhece forma nem semântica para este objeto, e por isso não "
        "consegue determinar o que seria uma correção válida. O contraponto reforça a decisão: a "
        "forma de comunicar a convocação, ao lado, se corrige e é exibida — ela tem forma "
        "declarada, valor de lista fechada e destino observável, e é isso que falta aqui."
    ),
    ("profiles", "generalCompetitionModalityId"): retificavel(),
    ("profiles", "vacancyReversion/kind"): retificavel(),
    ("profiles", "callForm"): retificavel(),
    # Como a pessoa convocada atende, e o Evento em que atende (217, FR-12023). Retificáveis: é o
    # caminho do Edital que não declarou. A Retificação não alcança a chamada já feita, que lê a
    # versão que citou.
    ("profiles", "callAttendance"): retificavel(),
    ("profiles", "callAttendanceEventId"): retificavel(),
    # **A sequência de convocação não se retifica nesta entrega** (184, T-013, pelo precedente da
    # `182`). A Retificação de uma lista posicional pede um campo novo na tela da Retificação —
    # códigos na tela, identidades no conteúdo —, e a posição já consumida não pode mudar de recorte
    # (FR-8631). Sem a tela, declarar `retificavel` ofereceria um caminho que ninguém percorre.
    ("profiles", "convocationSequence/positions"): nao_retificavel(
        "A sequência publicada não se retifica nesta entrega: a tela da Retificação ainda não tem "
        "o campo da lista de posições, e a posição já consumida por uma vaga não pode mudar de "
        "lista."
    ),
    ("profiles", "convocationSequence/endRule"): nao_retificavel(
        "Pela razão da lista de posições: a regra de fim muda a lista das posições depois da "
        "última, e sem a tela da Retificação não há onde conferi-la."
    ),
    # ---- competitionModalities --------------------------------------------------------------
    ("competitionModalities", "id"): estrutural(),
    ("competitionModalities", "code"): estrutural(),
    ("competitionModalities", "name"): retificavel(),
    ("competitionModalities", "description"): retificavel(),
    ("competitionModalities", "normativeRule/id"): estrutural(),
    ("competitionModalities", "normativeRule/foundation"): retificavel(),
    ("competitionModalities", "normativeRule/version"): retificavel(),
    ("competitionModalities", "normativeRule/percentage"): retificavel(),
    ("competitionModalities", "normativeRule/effectiveFrom"): retificavel(),
    # A Constituição, em Restrições e Invariantes: "Cotas DEVEM ser definidas por Perfil e, quando
    # necessário, versionar modalidade, fundamento, percentual, cálculo, arredondamento,
    # distribuição e vigência."
    ("competitionModalities", "normativeRule/calculation"): nao_retificavel(
        "Os parâmetros da cota mudam por versionamento da regra normativa, e não por correção do "
        "texto publicado. O caminho existe e é outro: corrigir a versão do fundamento e a data em "
        "que ela passa a valer, que se retificam. Alterar o parâmetro no lugar de versionar a "
        "regra apagaria sob qual norma cada Edital anterior concorreu."
    ),
    ("competitionModalities", "normativeRule/rounding"): nao_retificavel(
        "Mesma razão constitucional: o arredondamento é um dos parâmetros da cota que mudam por "
        "versionamento. Ele decide quantas vagas a reserva recebe, e reescrevê-lo sem versionar a "
        "regra apagaria sob qual norma cada Edital anterior concorreu."
    ),
    ("competitionModalities", "normativeRule/distribution"): nao_retificavel(
        "Mesma razão constitucional: a distribuição é um dos parâmetros que mudam por "
        "versionamento, e não por correção do texto publicado."
    ),
    ("competitionModalities", "normativeRule/callRules"): nao_retificavel(
        "Mesma razão constitucional: as regras de convocação da reserva são parâmetro da cota, e "
        "mudam por versionamento da regra normativa."
    ),
    # ---- vacancyTable -----------------------------------------------------------------------
    ("vacancyTable", "id"): estrutural(),
    ("vacancyTable", "modalityId"): retificavel(),
    ("vacancyTable", "immediateVacancies"): retificavel(),
    # ---- declaredFacts ----------------------------------------------------------------------
    ("declaredFacts", "id"): estrutural(),
    ("declaredFacts", "code"): estrutural(),
    ("declaredFacts", "label"): retificavel(),
    ("declaredFacts", "type"): nao_retificavel(
        "Trocar o tipo reinterpretaria valor já declarado sob o tipo anterior: mudar o tipo é "
        "remover um fato e acrescentar outro, e o que foi congelado sob o primeiro permanece "
        "legível sob a norma que o governou."
    ),
    # ---- classificationMilestones -----------------------------------------------------------
    ("classificationMilestones", "id"): estrutural(),
    ("classificationMilestones", "code"): estrutural(),
    ("classificationMilestones", "name"): retificavel(),
    # Como a ordem do marco é produzida (030, FR-413). **Retificável**, e a decisão é do contrato
    # desta feature — `specs/030-composicao-que-se-explica/contracts/conteudo-normativo.md`.
    #
    # Ela convive com a exclusão de `stages`, logo abaixo, e a fronteira entre as duas é estreita:
    # trocar as Etapas que o marco mede é declarar outro marco, e trocar a forma da ordem é
    # corrigir o que o Edital disse sobre o marco que já existe. A consequência de uma correção
    # aqui é a mesma de `operation` — o ato vigente fica obsoleto e recomputável, que é reavaliar
    # feito direito, e não em silêncio.
    #
    # **A chave é omitida quando não declarada**, e não grafada como nula: ver `edital_snapshot`.
    # Marco publicado antes desta feature não a tem, e o contrato não a cobra dele — o guardião
    # enumera o que o Edital **máximo** publica, e é ele que a declara.
    ("classificationMilestones", "orderProduction"): retificavel(),
    ("classificationMilestones", "stages"): nao_retificavel(
        "Quais Etapas o marco mede é o que o marco é, e não um parâmetro dele. Um marco que "
        "passa a medir outras Etapas não é o mesmo marco corrigido: é outro marco, sob o mesmo "
        "nome e o mesmo código, com as pontuações já registradas valendo para uma pergunta que "
        "ninguém fez. O caminho para mudar o que se mede é declarar marco novo."
    ),
    # **Retificáveis, e a decisão não é desta spec** (015). A primeira redação da matriz os
    # classificou como não retificáveis, com a razão de que combinar as pontuações de outro jeito
    # reinterpreta toda nota já registrada. A razão é verdadeira e a conclusão era errada: o
    # sistema **trata** essa consequência, e trata de propósito.
    #
    # `publicacoes/domain/colecoes` registra a decisão em palavras — "`operation` e `normalization`
    # do marco continuam retificáveis de propósito: a spec exige que a regra seja retificável, e
    # cita a Retificação da operação como causa de obsolescência do ato já emitido" — e
    # `tests/integration/classificacao/test_calculo` a exerce: retificar a operação torna o ato
    # vigente **obsoleto e recomputável**, que é reavaliar feito direito, e não em silêncio.
    #
    # Encontrado na revisão do PR #114, ao ligar o contrato à API de Retificação: classificá-los
    # como não retificáveis **removeria** uma capacidade que o produto tem por decisão escrita.
    ("classificationMilestones", "operation"): retificavel(),
    ("classificationMilestones", "normalization"): retificavel(),
    ("classificationMilestones", "rounding/scale"): retificavel(),
    ("classificationMilestones", "rounding/mode"): retificavel(),
    # Canário 3 da `026` (FR-307). Objeto composto: dois escalares e um valor de lista fechada. A
    # unidade do prazo é oferecida como **escolha** e nunca como texto livre (FR-311) — contar em
    # dias úteis exigiria o calendário de dias sem expediente, que o Edital não publica.
    #
    # **O canário encontrou um buraco maior do que o campo**: `_validar_janela_recursal` alcançava
    # só a elaboração, e a publicação nunca conferia a janela — uma Retificação com zero dias
    # publicava sem recusa. `validation._coerencia_da_janela_recursal` passou a reusar a mesma
    # regra, e agora os dois caminhos cobram o mesmo.
    ("classificationMilestones", "appealWindow/admits"): retificavel(),
    ("classificationMilestones", "appealWindow/durationDays"): retificavel(),
    ("classificationMilestones", "appealWindow/unit"): retificavel(),
    # Canário 4 da `026` (FR-308). **Dez campos**, e a contradição mais visível do produto: a `021`
    # determina que alterar o método é Retificação, a própria tela do sorteio manda retificá-lo, e
    # a Retificação não oferecia um único deles.
    #
    # **A fronteira do congelamento já existia** (R-005): `sorteios.RelacaoDeHabilitados` grava o
    # `metodo_hash` no congelamento e o `Sorteio` o copia e confere — a relação congelada não relê
    # o método vigente, ela carrega o seu. Por isso o canário custou campos na tela e um teste de
    # fronteira, e não trabalho de domínio.
    #
    # Quatro são escolha conferida contra o que este sistema **executa**; texto livre publicaria um
    # nome que o motor não conhece, e quem reimplementasse chegaria a outra ordem.
    ("classificationMilestones", "drawMethod/algorithm"): retificavel(),
    ("classificationMilestones", "drawMethod/source"): retificavel(),
    ("classificationMilestones", "drawMethod/occurrence"): retificavel(),
    ("classificationMilestones", "drawMethod/occurrenceAt"): retificavel(),
    ("classificationMilestones", "drawMethod/derivation"): retificavel(),
    ("classificationMilestones", "drawMethod/normalization/rule"): retificavel(),
    ("classificationMilestones", "drawMethod/normalization/text"): retificavel(),
    ("classificationMilestones", "drawMethod/substitutionRule/rule"): retificavel(),
    ("classificationMilestones", "drawMethod/substitutionRule/text"): retificavel(),
    ("classificationMilestones", "drawMethod/qualifyingStageId"): retificavel(),
    ("classificationMilestones", "cutRule/targetKind"): nao_retificavel(
        "A espécie do alvo diz se o corte tem número fixo ou derivado do quadro: são duas regras "
        "diferentes, e não dois valores da mesma. A quantidade dentro da espécie fixa é "
        "parâmetro, e essa se corrige."
    ),
    ("classificationMilestones", "cutRule/targetCount"): retificavel(),
    ("classificationMilestones", "cutRule/surplusCount"): retificavel(),
    ("classificationMilestones", "cutRule/tieOutcome"): retificavel(),
    # A razão já estava escrita em `classificacao/domain/faixa.etapa_governada`; aqui ela é dita
    # para quem lê a tela, e não para quem lê o código (FR-312).
    ("classificationMilestones", "cutRule/governedStage"): nao_retificavel(
        "É o campo que decide quem progride no certame. Corrigi-lo depois de o corte ter sido "
        "aplicado moveria, em silêncio, quem continua — sem que ninguém fosse reavaliado."
    ),
    ("classificationMilestones", "cutRule/continuation"): nao_retificavel(
        "Mesma razão da Etapa governada, do outro lado: admitir ou não continuação além da faixa "
        "decide quem segue no certame, e mudá-la depois do corte reescreveria o resultado de um "
        "ato já praticado."
    ),
    # A prioridade por grupo (204, FR-10811). Retificável como `operation`, e com a mesma
    # consequência: a ordem já emitida fica obsoleta e se recomputa. Quem impede tirá-la do marco
    # terminal de um Edital com grupos é a conferência da publicação (FR-10831).
    ("classificationMilestones", "groupPriority"): retificavel(),
    # ---- tiebreakers ------------------------------------------------------------------------
    ("tiebreakers", "id"): estrutural(),
    ("tiebreakers", "order"): retificavel(),
    ("tiebreakers", "type"): nao_retificavel(
        "O que o critério compara é o que ele é: trocá-lo não corrige o desempate, substitui-o "
        "por outro, e os empates já resolvidos sob o anterior ficariam resolvidos por um critério "
        "que o Edital não tem mais."
    ),
    ("tiebreakers", "parameters/stageId"): nao_retificavel(
        "Mesma razão do tipo: a Etapa que o critério compara é parte do que ele é, e trocá-la "
        "substitui o critério em vez de corrigi-lo."
    ),
    ("tiebreakers", "parameters/factId"): nao_retificavel(
        "Mesma razão: o fato que o critério compara é parte do que ele é."
    ),
    # O domínio registra por que ela é declarada e nunca inferida: o silêncio não vira zero nem
    # último lugar (015, FR-018).
    ("tiebreakers", "whenMissing"): nao_retificavel(
        "O que fazer quando o valor não existe é regra de desempate como qualquer outra. Mudá-la "
        "depois de os empates terem sido resolvidos os resolveria de outro jeito."
    ),
    # ---- schedule ---------------------------------------------------------------------------
    ("schedule", "id"): estrutural(),
    ("schedule", "type"): nao_retificavel(
        "A espécie do Evento é o que liga o Cronograma às regras que dependem dele — o período de "
        "inscrições, a Etapa vinculada. Trocá-la depois de publicado muda a que o Evento serve, e "
        "não o que ele diz."
    ),
    ("schedule", "description"): retificavel(),
    ("schedule", "startAt"): retificavel(),
    ("schedule", "endAt"): retificavel(),
    ("schedule", "order"): estrutural(),
    ("schedule", "status"): derivado(),
    # Canário 1 da `026` (FR-305). **Informar local onde não havia é alteração de valor, e não
    # acréscimo de campo**: `location` é sempre presente no conteúdo publicado, com `""` para "não
    # declarado" — a convenção que `publish_edital` documenta e que `duties` e `workload` já
    # seguem. Não há caminho inexistente a endereçar, e por isso a gramática da `004` não precisou
    # de regra nova para o segundo cenário de aceitação da história.
    ("schedule", "location"): retificavel(),
    # **Retificável por decisão anterior** (009).
    # `tests/integration/editais/test_contrato_de_inscricao` retifica a designação do período junto
    # com o documento exigido, e o nome do teste diz o que ele guarda: "a Retificação alcança o
    # documento e a designação". Encontrado na revisão do PR #114.
    ("schedule", "isRegistrationPeriod"): retificavel(),
    # **Retificável por decisão do usuário** (144, P-1, 10/11/2026): ocultar por engano precisa de
    # correção formal, e a Retificação é a única que alcança o ato publicado. É campo de
    # apresentação — o Evento oculto continua no conteúdo e operacional —, e por isso alterá-lo não
    # reinterpreta ato praticado.
    ("schedule", "shownInPdf"): retificavel(),
    # O vínculo com a publicação própria de uma Etapa (185, D-001). Derivado: quem o estabelece é o
    # GPS, ao ligar a publicação própria da Etapa, e a Retificação o alcança por esse ato — os
    # Eventos vinculados nascem e saem com ele —, nunca apontando um Evento à mão (FR-8711).
    ("schedule", "stageResult"): derivado(),
    # ---- stages -----------------------------------------------------------------------------
    ("stages", "id"): estrutural(),
    ("stages", "order"): estrutural(),
    ("stages", "scheduleEventId"): estrutural(),
    ("stages", "name"): retificavel(),
    ("stages", "weight"): retificavel(),
    ("stages", "minimumScore"): retificavel(),
    ("stages", "maximumScore"): retificavel(),
    ("stages", "evaluationsPerRegistration"): retificavel(),
    ("stages", "eliminatory"): retificavel(),
    ("stages", "classificatory"): retificavel(),
    ("stages", "forma"): retificavel(),
    ("stages", "rotuloFavoravel"): retificavel(),
    ("stages", "rotuloDesfavoravel"): retificavel(),
    # **O alcance** (163, D-006, FR-6967). Diz **quem passa pela Etapa**, da mesma natureza do
    # recorte transversal do Documento Exigido, que a `044` deixou retificável. O que protege a
    # avaliação já feita não é congelar o campo: é a Retificação recusar o estreitamento sobre
    # inscrição já atribuída ou avaliada (FR-6980). Ampliar só acrescenta pendentes.
    ("stages", "modalityCodes"): retificavel(),
    # **O efeito do desfecho, retificável até o primeiro desfavorável** (164, FR-7020, D-008). O
    # erro mais provável de composição — a opção marcada contrariar a cláusula do Edital — precisa
    # de correção formal. O que protege quem já teve desfecho não é congelar o campo: é a
    # Retificação recusar a troca depois do primeiro Resultado desfavorável, superado ou não.
    ("stages", "unfavorableOutcomeEffect"): retificavel(),
    ("stages", "absenceEffect"): retificavel(),
    # **A regra de deliberação, retificável até o primeiro Resultado por avaliação** (165, FR-7055,
    # FR-7073, D-008). A divergência entre o item do Edital e a opção marcada precisa de correção
    # formal; o que protege quem já teve desfecho é a Retificação recusar a troca depois do primeiro
    # Resultado, favorável ou desfavorável, superado ou não.
    ("stages", "deliberationRule"): retificavel(),
    # **A admissão do vídeo, retificável** (166, FR-7105): acrescentá-la cabe enquanto a chave
    # existir; retirá-la depois do primeiro vídeo recebido é recusado por `retificacoes.py`, porque
    # tiraria o meio de quem já o usou.
    ("stages", "videoOption"): retificavel(),
    # A publicação própria (185, FR-8713). Retificável, mas não depois de ato que dependa do regime
    # vigente: ligar ou desligar então mudaria de onde sai o prazo de recurso de quem já foi
    # avaliado. A recusa é de `retificacoes.py`, na gravação e na publicação do ato.
    ("stages", "ownResultPublication"): retificavel(),
    # A Etapa em que o grupo se comprova (204, FR-10830). Retificável até o primeiro Resultado dela:
    # a recusa é de `retificacoes.py`, como a das vizinhas.
    ("stages", "provesPriorityGroup"): retificavel(),
    # ---- criteria (o barema da Etapa, 146) ----------------------------------------------------
    # **Todos retificáveis, menos a identidade** (FR-5210). O barema é a regra contra a qual a
    # comissão pontua, e um título errado, uma máxima trocada ou o documento que não comprova o que
    # se pede precisam de correção formal. O que protege as conclusões já feitas não é congelar o
    # campo: é a versão da norma, que a conclusão guarda e a consolidação compara (D-006).
    ("criteria", "id"): estrutural(),
    ("criteria", "name"): retificavel(),
    ("criteria", "description"): retificavel(),
    ("criteria", "maximumScore"): retificavel(),
    ("criteria", "pointsPerUnit"): retificavel(),
    ("criteria", "unitLabel"): retificavel(),
    ("criteria", "documentRequirementId"): retificavel(),
    # ---- sections ---------------------------------------------------------------------------
    ("sections", "id"): estrutural(),
    ("sections", "key"): estrutural(),
    ("sections", "title"): nao_retificavel(
        "As seções do Edital vêm do catálogo institucional, e não são escolha deste Edital: "
        "título, ordem e espécie são os do catálogo com que ele foi publicado, e é isso que torna "
        "um Edital legível por quem já leu outro. O que este Edital escreve é o conteúdo, e esse "
        "se corrige — inclusive o de uma seção que foi publicada vazia."
    ),
    ("sections", "order"): nao_retificavel(
        "Mesma razão: é a ordem do catálogo institucional, e não deste Edital."
    ),
    ("sections", "type"): nao_retificavel(
        "Mesma razão: é a espécie declarada pelo catálogo institucional."
    ),
    ("sections", "content"): retificavel(),
    ("sections", "source"): estrutural(),
    # ---- attachments ------------------------------------------------------------------------
    ("attachments", "id"): estrutural(),
    ("attachments", "label"): retificavel(),
    ("attachments", "order"): retificavel(),
    ("attachments", "artifactId"): retificavel(),
    ("attachments", "artifactHash"): derivado(),
    # ---- documentRequirements ---------------------------------------------------------------
    ("documentRequirements", "id"): estrutural(),
    ("documentRequirements", "key"): nao_retificavel(
        "É a identificação estável com que a inscrição já submetida nomeia o arquivo enviado, e "
        "trocá-la depois de publicado desligaria o documento do que os candidatos mandaram."
    ),
    ("documentRequirements", "name"): retificavel(),
    ("documentRequirements", "instructions"): retificavel(),
    ("documentRequirements", "required"): retificavel(),
    ("documentRequirements", "order"): retificavel(),
    ("documentRequirements", "profileId"): retificavel(),
    ("documentRequirements", "modalityId"): retificavel(),
    ("documentRequirements", "attachmentId"): retificavel(),
    # O recorte transversal (044, D-002). Diz **quem deve apresentar**, da mesma natureza de
    # `profileId` e `modalityId`, que já se retificam: uma Retificação pode mudar a quem o
    # documento é pedido nas inscrições futuras. O que protege as inscrições já enviadas é a lista
    # exigida gravada no envio, e não o congelamento deste campo. E o valor que ele aponta — o
    # código da Modalidade — já é estrutural, de modo que o recorte não se desfaz por renomeação.
    ("documentRequirements", "modalityCode"): retificavel(),
    # O momento e o aproveitamento (115, D-014). Os dois dizem **quando e de quem** a exigência se
    # cumpre, e mudá-los depois de publicado mudaria a regra a que o candidato se submeteu ao se
    # inscrever: mover um documento para a convocação dispensaria, depois do fato, quem já o enviou,
    # e trazê-lo para a inscrição o cobraria de quem já se inscreveu. É a razão que a `029` deu para
    # o momento do Requerimento.
    ("documentRequirements", "moment"): nao_retificavel(
        "Muda quando a exigência se cumpre: o candidato se inscreveu sob a regra publicada, e "
        "mover o documento entre a inscrição e a convocação é outra exigência, e não correção dela."
    ),
    ("documentRequirements", "reusesRequirementId"): nao_retificavel(
        "Muda de quem o documento é pedido na convocação: quem enviou o documento aproveitado na "
        "inscrição contou com não precisar enviá-lo de novo, e retirar ou acrescentar esse vínculo "
        "depois de publicado é outra exigência."
    ),
    # A condição de exigência (131, D-013). Diz **a quem** o obrigatório da convocação se aplica,
    # da mesma natureza da obrigatoriedade e do recorte, que já se retificam. O que protege as
    # convocações já praticadas é a lista da chamada, que lê a versão em que nasceu (FR-3573 da
    # `115`), e não o congelamento deste campo.
    ("documentRequirements", "requiredWhen"): retificavel(),
    ("documentRequirements", "identityEvidenceKind"): nao_retificavel(
        "A finalidade qualifica o arquivo já enviado; mudá-la reinterpretaria evidência pretérita."
    ),
}


def natureza_de(colecao: str, caminho: str) -> Mutabilidade:
    """A decisão sobre um campo publicado. Levanta `KeyError` para par não declarado.

    **Não devolve padrão**, e a ausência é deliberada: um padrão seria a decisão implícita que a
    D-008 proíbe — o campo novo herdaria em silêncio a natureza mais conveniente, que é exatamente
    o estado que esta feature veio fechar, com outro nome.
    """
    return CONTRATO[(colecao, caminho)]


#: Os objetos normativos que podem **estar ausentes** do conteúdo publicado, e se a declaração pode
#: passar a existir por Retificação (FR-313, D-007).
#:
#: `None` não é campo sem natureza: é declaração que não foi feita. A natureza de cada campo de
#: dentro continua sendo a que `CONTRATO` diz quando o objeto existe; o que se decide aqui é se o
#: objeto pode **nascer** por Retificação — que é acréscimo de declaração, e não alteração de valor.
#:
#: Transcrito da matriz aprovada em 13/09/2026.
PODE_PASSAR_A_EXISTIR: dict[tuple[str, str], tuple[bool, str]] = {
    # **Pode** (187, FR-8940): os Editais de bolsista de 2025 e 2026 publicaram a validade só no
    # texto e estão em plena validade. Estruturá-la por Retificação, fiel ao texto, é o caminho que
    # o usuário decidiu em 15/12/2026 para os legados — ato público, com autoridade e motivo, que
    # não alcança nenhum ato anterior a ele.
    (RAIZ, "validity"): (
        True,
        "O Edital publicado com a validade só no texto passa a tê-la estruturada por Retificação, "
        "fiel ao texto; os atos anteriores a ela continuam como foram (187, FR-8940).",
    ),
    (RAIZ, "coincidentCpfRule"): (
        False,
        "O tratamento de CPF coincidente afeta direitos desde a inscrição e deve constar do "
        "Edital inicial; não nasce por Retificação nesta entrega (182, FR-8401).",
    ),
    ("classificationMilestones", "cutRule"): (
        True,
        "Um marco que não cortava passa a cortar por Retificação, com a regra inteira num ato só — "
        "declarar pela metade é o que a validação já recusa.",
    ),
    ("classificationMilestones", "appealWindow"): (
        True,
        "O marco publicado sem dizer se cabe recurso passa a dizê-lo por Retificação, com "
        "qualquer das duas respostas: o que cala já é lido como o que nega, e nenhum ato o "
        "publica mais (209).",
    ),
    # **Pode, e a `021` existe para isso.** A matriz propôs o contrário — "um marco que não
    # declarou método não sorteia" —, e a FR-014 da `021` decide ao contrário com uma razão que a
    # matriz não considerou: **todo Edital publicado antes do degrau 10 tem `drawMethod: null`**, e
    # recusar o acréscimo deixaria o acervo inteiro sem caminho para declarar o método.
    # `tests/contract/test_elevacao_degrau_10` eleva um Edital da versão 9 e declara o método por
    # Retificação. Encontrado na revisão do PR #114.
    ("classificationMilestones", "drawMethod"): (
        True,
        "Todo Edital publicado antes do degrau 10 da versão canônica carrega `drawMethod` nulo, e "
        "é por Retificação que ele passa a declarar o método (021, FR-014). Declarar o método "
        "inteiro num ato só é o que a validação já exige: método pela metade não publica.",
    ),
    ("profiles", "vacancyReversion"): (
        True,
        "A `016` já trata a reversão como declaração do Edital, e dizer como as vagas "
        "reservadas não preenchidas revertem não retira nada de quem concorre.",
    ),
    ("profiles", "convocationSequence"): (
        False,
        "Nesta entrega a sequência de convocação nasce na elaboração e não por Retificação: o "
        "Edital publicado sem ela continua atendido pela sequência que a comissão transcreve na "
        "ocupação, com o item do Edital.",
    ),
    ("competitionModalities", "normativeRule"): (
        False,
        "Modalidade sem regra normativa é Modalidade sem fundamento; acrescentá-lo depois é criar "
        "reserva que o Edital publicado não tinha, e não corrigir a que ele tinha.",
    ),
}
