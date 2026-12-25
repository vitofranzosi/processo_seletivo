"""O vocabulário do diagnóstico do ambiente (222, FR-12408, FR-12409, FR-12445 a FR-12450).

Os valores são os de `contracts/saidas.md`: minúsculas, sem acento e com hífen. É o que vai ao
registro, à saída estruturada e ao endereço de monitoramento; o rótulo com acento é só da leitura
por gente, e mora ao lado.

**São seis situações, e só seis.** "Não verificado" não é um resto: é a resposta certa para a
verificação que não rodou, que estourou o tempo, que quebrou ou cujo resultado venceu (FR-12411).
Uma sétima situação, "desconhecido", seria o lugar em que um verde indevido se esconderia.
"""

# --- Situações (FR-12408) ----------------------------------------------------------------------
OPERACIONAL = "operacional"
ATENCAO = "atencao"
FALHA = "falha"
NAO_CONFIGURADO = "nao-configurado"
NAO_SE_APLICA = "nao-se-aplica"
NAO_VERIFICADO = "nao-verificado"
SITUACOES = (OPERACIONAL, ATENCAO, FALHA, NAO_CONFIGURADO, NAO_SE_APLICA, NAO_VERIFICADO)

# --- Níveis de evidência (FR-12409) ------------------------------------------------------------
# Nenhuma verificação desta feature alcança "validado de ponta a ponta", e por isso o valor não
# existe aqui: o que não se pode dizer não deve poder ser escrito.
CONFIGURADO = "configurado"
DISPONIVEL = "disponivel"
TESTADO = "testado"
CONFIRMADO_POR_PESSOA = "confirmado-por-pessoa"
NIVEIS = (CONFIGURADO, DISPONIVEL, TESTADO, CONFIRMADO_POR_PESSOA)

# --- Criticidade e aplicabilidade (FR-12445, FR-12446) -----------------------------------------
CRITICA = "critica"
IMPORTANTE = "importante"
INFORMATIVA = "informativa"
CRITICIDADES = (CRITICA, IMPORTANTE, INFORMATIVA)

OBRIGATORIA = "obrigatoria"
OPCIONAL = "opcional"
CONDICIONAL = "condicional"
APLICABILIDADES = (OBRIGATORIA, OPCIONAL, CONDICIONAL)

# --- Origem do resultado (FR-12407, FR-12441) --------------------------------------------------
GPS = "gps"
INFRAESTRUTURA = "infraestrutura"
ORIGENS_DO_RESULTADO = (GPS, INFRAESTRUTURA)

# --- Veredito do ambiente (FR-12447) -----------------------------------------------------------
PRONTO = "pronto"
PRONTO_COM_RESSALVAS = "pronto-com-ressalvas"
NAO_COMPROVADO = "nao-comprovado"
COMPROMETIDO = "comprometido"
VEREDITOS = (PRONTO, PRONTO_COM_RESSALVAS, NAO_COMPROVADO, COMPROMETIDO)

# --- Situação de uma capacidade (FR-12450): a mesma regra, com os nomes dela -------------------
CAPACIDADE_OPERACIONAL = "operacional"
CAPACIDADE_ATENCAO = "atencao"
CAPACIDADE_NAO_COMPROVADA = "nao-comprovada"
CAPACIDADE_COMPROMETIDA = "comprometida"
SITUACOES_DE_CAPACIDADE = (
    CAPACIDADE_OPERACIONAL,
    CAPACIDADE_ATENCAO,
    CAPACIDADE_NAO_COMPROVADA,
    CAPACIDADE_COMPROMETIDA,
)
DO_VEREDITO_A_CAPACIDADE = {
    PRONTO: CAPACIDADE_OPERACIONAL,
    PRONTO_COM_RESSALVAS: CAPACIDADE_ATENCAO,
    NAO_COMPROVADO: CAPACIDADE_NAO_COMPROVADA,
    COMPROMETIDO: CAPACIDADE_COMPROMETIDA,
}

# --- A execução (FR-12415, FR-12453) -----------------------------------------------------------
CONTINUA = "continua"
COMPLETA = "completa"
CONJUNTOS = (CONTINUA, COMPLETA)

DO_COMANDO = "comando"
DA_ROTINA = "rotina"
DE_PESSOA = "pessoa"
ORIGENS_DA_EXECUCAO = (DO_COMANDO, DA_ROTINA, DE_PESSOA)

PRODUCAO = "producao"
DESENVOLVIMENTO = "desenvolvimento"

# --- O registro de execução das rotinas (FR-12434) ---------------------------------------------
SUCESSO = "sucesso"
FALHOU = "falha"
DESFECHOS_DE_ROTINA = (SUCESSO, FALHOU)

ROTINA_DESPACHO = "despacho-dos-avisos"
ROTINA_EVENTOS = "eventos-de-conversao"
ROTINA_LIMPEZA = "limpeza"
ROTINA_CEP = "base-de-cep"
ROTINAS = (ROTINA_DESPACHO, ROTINA_EVENTOS, ROTINA_LIMPEZA, ROTINA_CEP)

# --- Rótulos para a leitura por gente ----------------------------------------------------------
ROTULO_DA_SITUACAO = {
    OPERACIONAL: "operacional",
    ATENCAO: "atenção",
    FALHA: "falha",
    NAO_CONFIGURADO: "não configurado",
    NAO_SE_APLICA: "não se aplica",
    NAO_VERIFICADO: "não verificado",
}
ROTULO_DO_VEREDITO = {
    PRONTO: "pronto",
    PRONTO_COM_RESSALVAS: "pronto com ressalvas",
    NAO_COMPROVADO: "não comprovado",
    COMPROMETIDO: "comprometido",
}
ROTULO_DA_CAPACIDADE = {
    CAPACIDADE_OPERACIONAL: "operacional",
    CAPACIDADE_ATENCAO: "atenção",
    CAPACIDADE_NAO_COMPROVADA: "não comprovada",
    CAPACIDADE_COMPROMETIDA: "comprometida",
}
