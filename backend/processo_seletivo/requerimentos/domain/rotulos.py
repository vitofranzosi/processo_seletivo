"""Como cada campo do requerimento se chama, e como cada valor se lê — dito **uma vez**.

**Dois canais leem a mesma coisa, e por isso os rótulos não moram em nenhum dos dois.** O candidato
preenche *"Faixa de renda"* no portal; quem conduz lê o valor declarado no dossiê. Se cada canal
escrevesse o seu rótulo, os dois divergiriam na primeira correção — e a divergência apareceria
justamente numa conversa em que as duas pessoas estão olhando telas diferentes do mesmo dado.

**Por que isto é domínio e não apresentação.** O rótulo da faixa de renda **é normativo**: ele diz,
por extenso, que a faixa mede a **soma da família**, enquanto a coluna de destino significa valor
por pessoa. A divergência é conhecida e decidida (`FR-412`, `R-7`), e escrever só "Renda familiar"
propagaria por ambiguidade de redação aquilo que a decisão existe para conter. Um rótulo que carrega
regra não é decoração.

**O que este módulo não tem**: largura, tipo de controle, `autocomplete`, ordem de tabulação. Isso é
de cada canal, e mora com ele — em `portal/requerimento.py` para quem preenche.

**A lista é fechada, e o Edital não a configura.** Ele liga e agenda (`D-002`); quais campos existem
é decisão de domínio, escrita em spec. A ausência de qualquer mecanismo de configuração aqui é o que
mantém essa recusa real.
"""

from processo_seletivo.inscricoes.domain.pessoais import formatar_cpf
from processo_seletivo.requerimentos.domain import menoridade, nomes, paises

# --- Rótulos de campo ---------------------------------------------------------------------------
ROTULOS = {
    "data_de_nascimento": "Data de nascimento",
    "municipio_natal": "Cidade onde nasceu",
    "uf_natal": "UF onde nasceu",
    "nacionalidade": "Nacionalidade",
    "pais_da_nacionalidade": "País da nacionalidade",
    "sexo": "Sexo",
    "cor_raca": "Cor ou raça",
    "estado_civil": "Estado civil",
    "nome_da_mae": "Nome da mãe",
    "nome_do_pai": "Nome do pai",
    # O responsável de quem tem menos de 18 anos (242, FR-14451).
    "emancipado": "Emancipação",
    "responsavel_nome": "Nome do responsável legal",
    "responsavel_cpf": "CPF do responsável legal",
    "responsavel_vinculo": "Vínculo com o estudante",
    "responsavel_telefone": "Telefone do responsável legal",
    "rg": "Número do documento de identidade",
    "rg_orgao_emissor": "Órgão emissor",
    "rg_expedido_em": "Data de expedição",
    # **Os três dizem "eleitoral" no rótulo**, e não só "Título": num formulário de matrícula,
    # "Título" sozinho é ambíguo com título de eleitor, título de crédito e título acadêmico.
    "titulo_eleitoral": "Título de eleitor",
    "zona_eleitoral": "Zona eleitoral",
    "secao_eleitoral": "Seção eleitoral",
    "telefone_celular": "Telefone celular",
    "necessidade_especifica": "Necessidade específica de atendimento",
    # **O rótulo diz o que a faixa mede.** Ver a razão no topo do módulo.
    "renda_por_pessoa_faixa": "Faixa de renda da família, por pessoa",
    # A medida de antes da `242`, só para ler o que já foi enviado.
    "renda_familiar_faixa": "Faixa de renda somada da família",
    "cep": "CEP",
    "logradouro": "Rua, avenida ou logradouro",
    "numero": "Número",
    "complemento": "Complemento",
    "bairro": "Bairro",
    "municipio": "Município",
    "uf": "UF",
    "codigo_ibge": "Código IBGE do município",
}

# --- Rótulos de valor ---------------------------------------------------------------------------
# **`NAO_DECLARADA` aparece como *"prefiro não declarar"* para quem preenche e como *"não
# declarada"* para quem lê.** São a mesma coisa ditas do lado certo: a primeira é uma escolha que se
# oferece; a segunda, um fato que se registra. Oferecer "não declarada" soaria a formulário
# incompleto; registrar "prefiro não declarar" poria na boca da pessoa uma frase que ela não disse.
SEXO = {nomes.FEMININO: "Feminino", nomes.MASCULINO: "Masculino"}

# **"Outro país" é uma declaração, e não uma recusa de declarar.** Quem a escolhe disse que não é o
# Brasil; o que falta é o país, e ele não é perguntado enquanto a `Q-7` não disser qual esquema de
# código o destino usa (`D-008`). Quem lê o dossiê precisa ver essa diferença.
#
# **Desde a `242` a pergunta é a nacionalidade, e não o país** (FR-14420): "outro país" ficou para
# ler o que já foi enviado.
NACIONALIDADE = {
    nomes.BRASIL: "Brasileira",
    nomes.BRASILEIRA_DO_EXTERIOR: "Brasileira, nascida no exterior ou naturalizada",
    nomes.ESTRANGEIRA: "Estrangeira",
    nomes.OUTRO_PAIS: "Outro país",
}

COR_RACA = {
    nomes.BRANCA: "Branca",
    nomes.PRETA: "Preta",
    nomes.PARDA: "Parda",
    nomes.AMARELA: "Amarela",
    nomes.INDIGENA: "Indígena",
    nomes.COR_NAO_DECLARADA: "Não declarada",
}

ESTADO_CIVIL = {
    nomes.SOLTEIRO: "Solteiro(a)",
    nomes.CASADO: "Casado(a)",
    nomes.DIVORCIADO: "Divorciado(a)",
    nomes.VIUVO: "Viúvo(a)",
}

# **Em salários mínimos, e da família inteira.** São as sete faixas do formulário institucional, na
# grafia que ele usa — mudá-las aqui tornaria incomparável o que já foi coletado em papel.
RENDA = {
    nomes.ATE_MEIO: "Até meio salário mínimo",
    nomes.DE_MEIO_A_UM: "De meio a 1 salário mínimo",
    nomes.DE_UM_A_UM_E_MEIO: "De 1 a 1,5 salário mínimo",
    nomes.DE_UM_E_MEIO_A_DOIS_E_MEIO: "De 1,5 a 2,5 salários mínimos",
    nomes.DE_DOIS_E_MEIO_A_TRES_E_MEIO: "De 2,5 a 3,5 salários mínimos",
    nomes.ACIMA_DE_TRES_E_MEIO: "Acima de 3,5 salários mínimos",
    nomes.RENDA_NAO_DECLARADA: "Não declarada",
}

VINCULO = {
    menoridade.MAE: "Mãe",
    menoridade.PAI: "Pai",
    menoridade.TUTOR: "Tutor ou tutora",
    menoridade.GUARDIAO: "Guardião ou guardiã",
}

#: **"Declarada", e nunca "emancipado"**: a declaração não prova nada (FR-14471).
EMANCIPACAO_DECLARADA = "Declarada pelo estudante; a declaração não é prova"

VALORES = {
    "responsavel_vinculo": VINCULO,
    "sexo": SEXO,
    "nacionalidade": NACIONALIDADE,
    "pais_da_nacionalidade": paises.PAISES,
    "cor_raca": COR_RACA,
    "estado_civil": ESTADO_CIVIL,
    "renda_por_pessoa_faixa": RENDA,
    "renda_familiar_faixa": RENDA,
}

# --- Os grupos, na ordem em que se pergunta e em que se lê --------------------------------------
# **Os títulos servem aos dois canais**, e por isso são neutros: *"Dados pessoais"* funciona para
# quem preenche e para quem lê o dossiê. *"Sobre você"* — que o formulário usa no primeiro grupo —
# é do canal de quem preenche, e não caberia numa tela em que outra pessoa lê a declaração.
# **A mesma ordem nos dois canais**, e é isso que permite a quem conduz e a quem preencheu falarem
# do mesmo campo sem procurá-lo. O código IBGE fecha o endereço: ele não é digitado, e quem lê o
# dossiê precisa saber se o CEP foi reconhecido.
GRUPOS = (
    (
        "Dados pessoais",
        (
            "data_de_nascimento",
            # A nacionalidade antes do lugar: é ela que diz se a UF se pergunta (242, FR-14421).
            "nacionalidade",
            "pais_da_nacionalidade",
            "municipio_natal",
            "uf_natal",
            "sexo",
            "cor_raca",
            "estado_civil",
        ),
    ),
    (
        "Responsável legal",
        (
            "emancipado",
            "responsavel_nome",
            "responsavel_cpf",
            "responsavel_vinculo",
            "responsavel_telefone",
        ),
    ),
    ("Filiação", ("nome_da_mae", "nome_do_pai")),
    # **Os eleitorais fecham o grupo do documento de identidade** (`031`, `D-007`): são documento,
    # e abrir um grupo só para eles alongaria o formulário com um título por três campos.
    (
        "Documento de identidade",
        (
            "rg",
            "rg_orgao_emissor",
            "rg_expedido_em",
            "titulo_eleitoral",
            "zona_eleitoral",
            "secao_eleitoral",
        ),
    ),
    ("Contato", ("telefone_celular",)),
    ("Atendimento durante o curso", ("necessidade_especifica",)),
    ("Renda", ("renda_por_pessoa_faixa",)),
    (
        "Endereço",
        (
            "cep",
            "logradouro",
            "numero",
            "complemento",
            "bairro",
            "municipio",
            "uf",
            "codigo_ibge",
        ),
    ),
)


def cabe(campo: str, requerimento) -> bool:
    """Se este campo é pergunta que se faz a **esta** pessoa (242, FR-14421, FR-14422).

    A UF de nascimento só cabe a quem nasceu no Brasil, e o país, ao estrangeiro. Ler o campo que
    não cabe como *"não informado"* acusaria uma falta que não existe.
    """
    if campo == "uf_natal":
        return requerimento.nacionalidade not in (nomes.BRASILEIRA_DO_EXTERIOR, nomes.ESTRANGEIRA)
    if campo == "pais_da_nacionalidade":
        return requerimento.nacionalidade == nomes.ESTRANGEIRA
    if campo == "emancipado":
        return bool(requerimento.emancipado)
    if campo.startswith("responsavel_"):
        # Do maior nada se grava, e o grupo inteiro não aparece (FR-14451).
        return any(getattr(requerimento, nome) for nome, _ in menoridade.DO_RESPONSAVEL)
    return True


def grupos_de(requerimento):
    """Os grupos deste requerimento, só com os campos que cabem a ele — a leitura das três telas.

    **A renda se lê na medida em que foi declarada** (242, FR-14432): o enviado antes da `242` diz a
    soma da família, e mostrá-la sob o rótulo *"por pessoa"* poria outra resposta na boca de quem
    declarou.
    """
    antiga = requerimento.renda_familiar_faixa and not requerimento.renda_por_pessoa_faixa
    lidos = []
    for titulo, campos in GRUPOS:
        cabiveis = tuple(
            "renda_familiar_faixa" if antiga and campo == "renda_por_pessoa_faixa" else campo
            for campo in campos
            if cabe(campo, requerimento)
        )
        if cabiveis:
            lidos.append((titulo, cabiveis))
    return tuple(lidos)


def legivel(campo: str, valor) -> str:
    """O valor como uma pessoa o lê — nunca o código guardado.

    **Vazio vira `""`, e quem exibe decide o que dizer.** Devolver aqui *"não informado"* obrigaria
    as duas telas à mesma frase, e elas têm públicos diferentes: no dossiê, um campo em branco é
    informação sobre a declaração; no portal, é um campo que a pessoa ainda pode preencher.
    """
    if valor in (None, ""):
        return ""
    if campo == "emancipado":
        return EMANCIPACAO_DECLARADA
    if campo == "responsavel_cpf":
        return formatar_cpf(valor)
    if campo in VALORES:
        return VALORES[campo].get(valor, valor)
    # **Data em dd/mm/aaaa, e não em ISO.** O formato ISO é o que o controle `<input type="date">`
    # consome, e quem monta o formulário o obtém de outro lugar; aqui é texto que uma pessoa lê, dos
    # dois lados do balcão. `1994-07-12` numa tela em português é data que se lê duas vezes.
    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y")
    if campo == "titulo_eleitoral":
        # Guardado sem pontuação e **lido** em três blocos de quatro, pela razão do CEP logo
        # abaixo: a forma única é da coluna, e não da leitura. Doze dígitos corridos num dossiê são
        # conferidos contando com o dedo.
        return " ".join(valor[i : i + 4] for i in range(0, 12, 4)) if len(valor) == 12 else valor
    if campo == "cep":
        # O CEP é guardado sem pontuação (`FR-387`) e **lido** com ela: a forma única é da coluna,
        # e não da leitura.
        return f"{valor[:5]}-{valor[5:]}" if len(valor) == 8 else valor
    return str(valor)
