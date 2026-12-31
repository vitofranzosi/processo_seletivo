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

**Um campo por linha até a `246`; desde ela, doze colunas.** A página se divide em partes, e o que
diz em qual cada campo está é `requerimento_em_partes.py`.
"""

from dataclasses import dataclass

from processo_seletivo.requerimentos.application.preencher import PODEM_SER_EXIGIDOS
from processo_seletivo.requerimentos.domain import nomes, paises, rotulos
from processo_seletivo.shared.municipios import nome_do_estado

TEXTO = "texto"
DATA = "data"
ESCOLHA = "escolha"
TELEFONE = "telefone"
LONGO = "longo"
CPF = "cpf"
OPCOES = "opcoes"
FAIXAS = "faixas"
CIDADE = "cidade"


@dataclass(frozen=True)
class Campo:
    nome: str
    rotulo: str
    tipo: str = TEXTO
    opcoes: tuple = ()
    # **Texto permanente abaixo do campo, e ele é caro.** A régua: só sobrevive o que muda uma
    # **decisão** — não o que ensina a digitar, que vai para `exemplo`.
    ajuda: str = ""
    # O exemplo de formato, **dentro** do campo. `placeholder` curto, porque 375px o corta no meio.
    exemplo: str = ""
    # Quantas das doze colunas o campo ocupa (246, UX-4170). **As linhas fecham todas na margem
    # direita do painel**, com dois, três ou quatro campos. No celular cada campo toma a linha,
    # salvo os que dizem também quanto tomam dela ali.
    medida: str = "tomar-4"
    autocomplete: str = ""
    # O teclado de números no celular.
    numerico: bool = False
    # Somente leitura **enquanto o CEP for reconhecido** (T030). Não é o mesmo que derivado: o
    # código IBGE nunca é editável, e estes voltam a abrir quando a referência não responde.
    fecha_com_o_cep: bool = False
    # Só cabe a quem deu uma destas respostas a outro campo: `(campo, valores)` (242, FR-14421). O
    # script esconde o resto; **sem ele tudo aparece**, com a `ajuda` dizendo a quem se dirige, e o
    # comando descarta o que não cabe.
    mostrar_se: tuple = ()

    @property
    def opcional(self) -> bool:
        """A marca do rótulo (246, FR-14807). O número da casa não a leva: ele não é exigido porque
        há casa sem número, e chamá-lo de opcional convidaria a esquecê-lo."""
        return self.nome not in PODEM_SER_EXIGIDOS and self.nome != "numero"


def _opcoes(valores, rotulos):
    """Os pares `(valor, rótulo)` na ordem da lista fechada do domínio."""
    return tuple((valor, rotulos[valor]) for valor in valores)


SEXO = _opcoes(nomes.SEXOS, rotulos.SEXO)
NACIONALIDADE = _opcoes(nomes.NACIONALIDADES, rotulos.NACIONALIDADE)
PAIS = tuple(paises.PAISES.items())
ESTADO_CIVIL = _opcoes(nomes.ESTADOS_CIVIS, rotulos.ESTADO_CIVIL)
# O nome por extenso na escolha, e a sigla no que se guarda e se lê (246).
UF = tuple((sigla, nome_do_estado(sigla)) for sigla in nomes.UFS)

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


def _campo(nome, na_tela="", **extras):
    """Um campo com o rótulo que o domínio dá a ele.

    `na_tela` é a mesma pergunta dita a quem responde, onde o título do assunto já deu o contexto
    (246, UX-4174): debaixo de "Quem responde por você", "Nome do responsável legal" repetia o
    título. O dossiê, o PDF e a planilha continuam com o rótulo do domínio.
    """
    return Campo(nome, na_tela or rotulos.ROTULOS[nome], **extras)


# **Os campos, na ordem em que a página os pergunta.** Em que parte cada um está é de
# `requerimento_em_partes.py`; a linha em que aparece, do modelo da parte.
CAMPOS_PESSOAIS = (
    _campo("data_de_nascimento", tipo=DATA, medida="tomar-3", autocomplete="bday"),
    # **Lista, e não texto livre** (`031`, `D-008`), e antes do lugar de nascimento desde a `242`: é
    # a resposta dela que diz se a UF se pergunta, e se o país se pergunta.
    _campo("nacionalidade", tipo=ESCOLHA, opcoes=NACIONALIDADE, medida="tomar-3"),
    _campo(
        "pais_da_nacionalidade",
        tipo=ESCOLHA,
        opcoes=PAIS,
        medida="tomar-3",
        ajuda="Só para nacionalidade estrangeira.",
        mostrar_se=("nacionalidade", (nomes.ESTRANGEIRA,)),
    ),
    _campo(
        "uf_natal",
        "Estado onde nasceu",
        tipo=ESCOLHA,
        opcoes=UF,
        medida="tomar-3",
        ajuda="Só para quem nasceu no Brasil.",
        mostrar_se=("nacionalidade", ("", nomes.BRASIL)),
    ),
    _campo("municipio_natal", tipo=CIDADE, medida="tomar-3"),
    # Duas opções se escolhem num toque; a lista pedia três.
    _campo("sexo", tipo=OPCOES, opcoes=SEXO),
    _campo("estado_civil", tipo=ESCOLHA, opcoes=ESTADO_CIVIL),
    # Sem ajuda: *"declarar é opcional"* já está dito pela opção **Prefiro não declarar**.
    _campo("cor_raca", tipo=ESCOLHA, opcoes=COR_RACA),
    # **À vista, embora opcionais** (246, D-006): a planilha de matrícula tem coluna para os dois, e
    # recolhê-los faria menos gente informar. A ausência continua sendo legítima (`FR-384`).
    _campo("nome_da_mae", medida="tomar-6", autocomplete="off"),
    _campo("nome_do_pai", medida="tomar-6", autocomplete="off"),
    # **Os seis de documento são facultativos desde a `242`** (FR-14440), e nascem recolhidos.
    _campo("rg", "Número da identidade"),
    _campo("rg_orgao_emissor", exemplo="SSP"),
    _campo("rg_expedido_em", tipo=DATA),
    # Aceitos com a pontuação do cartão, e guardados sem ela (`FR-387`).
    _campo("titulo_eleitoral", exemplo="0123 4567 8901", numerico=True),
    _campo("zona_eleitoral", exemplo="034", numerico=True, medida="tomar-4 metade"),
    _campo("secao_eleitoral", exemplo="0128", numerico=True, medida="tomar-4 metade"),
)

CAMPOS_DO_RESPONSAVEL = (
    _campo("responsavel_nome", "Nome completo", medida="tomar-8", autocomplete="off"),
    _campo(
        "responsavel_vinculo",
        "Vínculo com você",
        tipo=ESCOLHA,
        opcoes=tuple(rotulos.VINCULO.items()),
    ),
    _campo("responsavel_cpf", "CPF", tipo=CPF, medida="tomar-6", autocomplete="off"),
    _campo("responsavel_telefone", "Telefone", tipo=TELEFONE, medida="tomar-6", autocomplete="off"),
)

CAMPOS_DO_CONTATO = (
    _campo("telefone_celular", tipo=TELEFONE, medida="tomar-3", autocomplete="tel"),
    _campo("cep", autocomplete="postal-code", medida="tomar-3 do-cep", numerico=True),
    _campo("municipio", medida="tomar-6", fecha_com_o_cep=True),
    _campo("uf", "Estado", tipo=ESCOLHA, opcoes=UF, medida="tomar-3", fecha_com_o_cep=True),
    _campo("logradouro", "Rua ou avenida", medida="tomar-6", autocomplete="address-line1"),
    _campo("numero", medida="tomar-3 um-terco"),
    _campo("complemento", medida="tomar-3 dois-tercos"),
    _campo("bairro", medida="tomar-6"),
)

CAMPOS_DA_RENDA = (
    # **As faixas à vista** (246, UX-4176): a pessoa compara e toca uma vez. A lista que se abre
    # escondia a escala de que a resposta depende.
    _campo(
        "renda_por_pessoa_faixa",
        "Qual é a renda da sua família, por pessoa?",
        tipo=FAIXAS,
        opcoes=RENDA,
        medida="",
    ),
    _campo("necessidade_especifica", "Do que você precisa?", tipo=LONGO, medida=""),
)

# As duas notas do endereço que dependem do caso, e não do formulário (205, contrato de telas, 4).
MUNICIPIO_DA_INSCRICAO = "Município e UF vieram da sua inscrição. Informe o CEP para completar."
FINALIDADE_DO_MUNICIPIO = (
    "O município também ajuda o Ifes a conhecer de onde vêm os inscritos. Não interfere na "
    "classificação."
)

CAMPOS = (*CAMPOS_PESSOAIS, *CAMPOS_DO_CONTATO, *CAMPOS_DA_RENDA)
POR_NOME = {campo.nome: campo for campo in (*CAMPOS, *CAMPOS_DO_RESPONSAVEL)}

# A ordem em que a página os mostra, para o cursor ir ao primeiro que falta (246, FR-14806).
ORDEM_NA_TELA = tuple(
    campo.nome
    for campo in (
        *CAMPOS_PESSOAIS,
        *CAMPOS_DO_RESPONSAVEL,
        *CAMPOS_DO_CONTATO,
        *CAMPOS_DA_RENDA,
    )
) + ("emancipado", "aceite")
