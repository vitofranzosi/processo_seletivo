"""Os campos do Requerimento de Matrícula, do jeito que a tela precisa deles.

**Isto não é um construtor de formulários, e a distinção importa.** A lista abaixo é fixa: o Edital
decide **se** pede o requerimento e **quando** (`FR-368`), e não *quais* campos ele tem. Quem quiser
outro campo escreve spec, não configuração — é a decisão registrada na `D-002`, e este módulo existe
para descrevê-la uma vez, não para torná-la editável.

**Por que um descritor, e não vinte blocos no template.** Vinte repetições de `<div class="campo">`
divergem: uma esquece o `for`, outra o `aria-describedby`, e a rubrica de acessibilidade só acusa a
que ficar sem rótulo. Um laço sobre esta lista faz a marcação ser a mesma nos vinte.

**Os rótulos vêm do domínio, e não daqui.** `requerimentos/domain/rotulos.py` os guarda porque os
**dois** canais os leem: o candidato preenche *"Faixa de renda"* e quem conduz lê
o valor declarado sob o mesmo nome. Escrevê-los duas vezes os faria divergir na primeira correção —
e a divergência apareceria justamente numa conversa em que as duas pessoas olham telas diferentes do
mesmo dado. O que mora aqui é o que é **só desta tela**: tipo de controle, largura, `autocomplete` e
o que fecha quando o CEP é reconhecido.
"""

from dataclasses import dataclass, field

from processo_seletivo.requerimentos.domain import nomes, paises, rotulos

TEXTO = "texto"
DATA = "data"
ESCOLHA = "escolha"
TELEFONE = "telefone"
LONGO = "longo"


@dataclass(frozen=True)
class Campo:
    nome: str
    rotulo: str
    tipo: str = TEXTO
    opcoes: tuple = ()
    # **Texto permanente abaixo do campo, e ele é caro.** Cada linha aqui empurra tudo o que vem
    # depois para baixo, e num formulário de vinte campos isso é tela de rolagem. A régua: só
    # sobrevive o que muda uma **decisão** — não o que ensina a digitar, que vai para `exemplo`.
    ajuda: str = ""
    # O exemplo de formato, **dentro** do campo. `placeholder` curto, porque 375px o corta no meio —
    # é a lição que `_consulta.html` já registra, junto com a de que ele não repete o rótulo.
    exemplo: str = ""
    # Três valores, e os três existem na folha do portal: `""` é uma coluna da grade, `curto`
    # encolhe dentro dela, e `largo` toma a linha inteira. Inventar um quarto quebraria a varredura
    # de classes órfãs — ela confere que toda classe citada tem regra escrita.
    #
    # **`largo` é para o que não cabe em meia coluna sem cortar o que a pessoa digitou**: nome
    # completo de mãe e pai, logradouro, e as opções de renda, que são frases.
    largura: str = ""
    autocomplete: str = ""
    # Somente leitura **enquanto o CEP for reconhecido** (T030). Não é o mesmo que derivado: o
    # código IBGE nunca é editável, e estes voltam a abrir quando a referência não responde.
    fecha_com_o_cep: bool = False
    # Só cabe a quem deu uma destas respostas a outro campo: `(campo, valores)` (242, FR-14421). O
    # script esconde o resto; **sem ele tudo aparece**, com a `ajuda` dizendo a quem se dirige, e o
    # comando descarta o que não cabe.
    mostrar_se: tuple = ()


@dataclass(frozen=True)
class Grupo:
    titulo: str
    campos: tuple
    nota: str = ""
    campos_extras: tuple = field(default=())


def _opcoes(valores, rotulos):
    """Os pares `(valor, rótulo)` na ordem da lista fechada do domínio."""
    return tuple((valor, rotulos[valor]) for valor in valores)


SEXO = _opcoes(nomes.SEXOS, rotulos.SEXO)
NACIONALIDADE = _opcoes(nomes.NACIONALIDADES, rotulos.NACIONALIDADE)
PAIS = tuple(paises.PAISES.items())
ESTADO_CIVIL = _opcoes(nomes.ESTADOS_CIVIS, rotulos.ESTADO_CIVIL)
UF = tuple((sigla, sigla) for sigla in nomes.UFS)

# **Duas opções são ditas do lado de quem escolhe.** No dossiê, `NAO_DECLARADA` se lê *"não
# declarada"* — um fato registrado. Aqui ela é uma **escolha que se oferece**, e oferecer "não
# declarada" soaria a formulário incompleto. É a única divergência deliberada entre os dois canais,
# e ela está escrita nos dois lugares.
COR_RACA = _opcoes(
    nomes.CORES, {**rotulos.COR_RACA, nomes.COR_NAO_DECLARADA: "Prefiro não declarar"}
)
RENDA = _opcoes(
    nomes.FAIXAS_DE_RENDA, {**rotulos.RENDA, nomes.RENDA_NAO_DECLARADA: "Prefiro não declarar"}
)


def _campo(nome, **extras):
    """Um campo com o rótulo que o domínio dá a ele."""
    return Campo(nome, rotulos.ROTULOS[nome], **extras)


GRUPO_DO_ENDERECO = "Endereço"

# **Fora de `GRUPOS`, porque não é de todos** (242): a tela o desenha num bloco próprio, que só
# existe para quem tem menos de 18 anos.
CAMPOS_DO_RESPONSAVEL = (
    _campo("responsavel_nome", largura="largo"),
    _campo("responsavel_cpf", largura="curto"),
    _campo("responsavel_vinculo", tipo=ESCOLHA, opcoes=tuple(rotulos.VINCULO.items())),
    _campo("responsavel_telefone", tipo=TELEFONE, largura="curto"),
)

GRUPOS = (
    Grupo(
        "Sobre você",
        (
            _campo("data_de_nascimento", tipo=DATA, largura="curto", autocomplete="bday"),
            # **Lista, e não mais texto livre** (`031`, `D-008`). O exemplo *"Brasileira"* que
            # estava aqui é justamente o que a lista fechada elimina: ele produzia *"Brasileira"*,
            # *"Brasil"* e *"BRASIL"* na mesma coluna.
            #
            # **Antes do lugar de nascimento desde a `242`**: é a resposta dela que diz se a UF se
            # pergunta, e se o país se pergunta.
            _campo("nacionalidade", tipo=ESCOLHA, opcoes=NACIONALIDADE),
            _campo(
                "pais_da_nacionalidade",
                tipo=ESCOLHA,
                opcoes=PAIS,
                ajuda="Só para nacionalidade estrangeira.",
                mostrar_se=("nacionalidade", (nomes.ESTRANGEIRA,)),
            ),
            _campo("municipio_natal"),
            _campo(
                "uf_natal",
                tipo=ESCOLHA,
                opcoes=UF,
                largura="curto",
                ajuda="Só para quem nasceu no Brasil.",
                mostrar_se=("nacionalidade", ("", nomes.BRASIL)),
            ),
            _campo("sexo", tipo=ESCOLHA, opcoes=SEXO, largura="curto"),
            # Sem ajuda: *"as categorias são as do IBGE"* é curiosidade, e *"declarar é opcional"*
            # já está dito pela opção **Prefiro não declarar**, que a pessoa lê ao abrir a lista.
            _campo("cor_raca", tipo=ESCOLHA, opcoes=COR_RACA),
            _campo("estado_civil", tipo=ESCOLHA, opcoes=ESTADO_CIVIL, largura="curto"),
        ),
    ),
    Grupo(
        "Filiação",
        (
            _campo("nome_da_mae", largura="largo", autocomplete="off"),
            _campo("nome_do_pai", largura="largo", autocomplete="off"),
        ),
        # **A ausência é a regra, e não a exceção** (`FR-384`). Dizê-lo aqui evita que a pessoa
        # procure um documento que não existe, ou invente um nome para passar da tela.
        nota="Deixe em branco o que não constar do seu registro de nascimento.",
    ),
    Grupo(
        "Documento de identidade",
        (
            _campo("rg", largura="curto"),
            _campo("rg_orgao_emissor", largura="curto", exemplo="SSP"),
            _campo("rg_expedido_em", tipo=DATA, largura="curto"),
            # **Os três eleitorais** (`031`, `D-007`). `curto` nos três: são números de até doze
            # dígitos, e um campo de linha inteira para quatro dígitos convida a digitar outra
            # coisa. O exemplo mostra a pontuação que a pessoa vê no cartão — ela é aceita e
            # descartada na gravação, porque o que se guarda é uma forma só (`FR-387`).
            _campo("titulo_eleitoral", largura="curto", exemplo="0123 4567 8901"),
            _campo("zona_eleitoral", largura="curto", exemplo="034"),
            _campo("secao_eleitoral", largura="curto", exemplo="0128"),
        ),
        # **Tudo aqui é facultativo desde a `242`** (FR-14440): o CPF já identifica. Dizê-lo evita
        # que alguém pare o preenchimento para procurar o documento, e a frase da carteira nova
        # responde a quem não acha número nenhum além do CPF.
        nota="Seu CPF já identifica você: preencha só o que tiver em mãos. Na carteira de "
        "identidade nova, o número é o do próprio CPF.",
    ),
    Grupo(
        "Contato",
        (_campo("telefone_celular", tipo=TELEFONE, largura="curto", autocomplete="tel"),),
    ),
    Grupo(
        "Atendimento durante o curso",
        (_campo("necessidade_especifica", tipo=LONGO, largura="largo"),),
        # **Distinto da cota de pessoa com deficiência** (`FR-385`). Colapsar os dois faria quem
        # precisa de acessibilidade achar que está declarando cota — e quem concorre pela cota
        # achar que já pediu atendimento.
        # **A única nota que cresce em vez de encolher, e a razão é o custo do mal-entendido.** Sem
        # ela, alguém declara aqui achando que está pedindo a cota — e descobre tarde demais, quando
        # a concorrência já foi decidida por outro critério. As demais notas economizam rolagem;
        # esta economiza um recurso.
        nota="Não é a cota para pessoa com deficiência, e não muda a sua concorrência: é para a "
        "instituição se preparar para receber você.",
    ),
    Grupo(
        "Renda",
        (_campo("renda_por_pessoa_faixa", tipo=ESCOLHA, opcoes=RENDA, largura="largo"),),
        # A conta inteira, porque é ela que erra (242, FR-14430): quem soma e não divide declara
        # três faixas acima. **Crianças e quem não tem renda** entram na divisão.
        nota="Some a renda de todas as pessoas da casa, inclusive a sua, e divida pelo número de "
        "pessoas. Conte também as crianças e quem não tem renda. Exemplo: 2 salários mínimos "
        "para 4 pessoas dão meio salário mínimo por pessoa.",
    ),
    Grupo(
        GRUPO_DO_ENDERECO,
        (
            _campo("cep", largura="curto", autocomplete="postal-code"),
            _campo("logradouro", largura="largo", autocomplete="address-line1"),
            _campo("numero", largura="curto", exemplo="s/n"),
            _campo("complemento", largura="curto"),
            _campo("bairro"),
            _campo("municipio", fecha_com_o_cep=True),
            _campo("uf", tipo=ESCOLHA, opcoes=UF, largura="curto", fecha_com_o_cep=True),
        ),
    ),
)

# As duas notas do endereço que dependem do caso, e não do formulário (205, contrato de telas, 4).
MUNICIPIO_DA_INSCRICAO = "Município e UF vieram da sua inscrição. Informe o CEP para completar."
FINALIDADE_DO_MUNICIPIO = (
    "O município também ajuda o Ifes a conhecer de onde vêm os inscritos. Não interfere na "
    "classificação."
)

CAMPOS = tuple(campo for grupo in GRUPOS for campo in grupo.campos)
POR_NOME = {campo.nome: campo for campo in CAMPOS}
