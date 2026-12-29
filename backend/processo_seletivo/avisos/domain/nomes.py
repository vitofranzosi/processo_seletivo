"""O vocabulário dos avisos: origens, motivos, elegibilidades, resultados, estados e recusas (066).

**Num lugar só, e lido pelos modelos, pelo domínio e pelas telas.** As constraints do banco citam
estes valores; uma grafia diferente numa ponta faria o `CHECK` recusar o que a aplicação acha certo,
e o erro apareceria como `IntegrityError` longe da causa.
"""

# --- A origem: de que ato o aviso parte (FR-1241) -------------------------------------------------

RESULTADO = "RESULTADO"
CHAMADA = "CHAMADA"
# **A quinta situação da `FR-084` da `010`** (134, FR-4618): o aviso de pendência documental. Não
# cita publicação nem referência; cita a convocação, pelo destinatário, e o texto é da pessoa.
PENDENCIA = "PENDENCIA"
# **A sétima situação da `FR-084` da `010`** (167, FR-7230, `D-010`): o aviso de agenda — o horário
# de uma pessoa na agenda publicada de uma Etapa. Cita o ato da agenda pela referência; não tem
# marco, porque a agenda é da Etapa, e o texto é da pessoa, como o da pendência.
AGENDA = "AGENDA"
# **O aviso do passo** (171, FR-7315): parte de uma Etapa restrita publicada, e não de uma
# publicação nem de uma chamada. Cita a Etapa, e não o marco nem o Perfil: o passo é de todas as
# inscrições que a Etapa alcança, em qualquer Perfil (research T-004).
PASSO = "PASSO"
COINCIDENCIA = "COINCIDENCIA"
# **A suspensão e a retomada das inscrições** (194, FR-9646, T-010): partem do ato, e não de uma
# publicação de resultado. Do Edital inteiro, sem Perfil, marco nem Etapa; o ato citado vai na
# coluna `ato_da_suspensao`, e o texto é composto pelo GPS, sem modelo da unidade.
SUSPENSAO = "SUSPENSAO"
RETOMADA = "RETOMADA"
# **O aviso da convocação publicada** (214, FR-11830): nasce com a publicação que convoca, ou com o
# registro da externa, um por pessoa. Cita a convocação, pelo destinatário, e a publicação, pela
# referência. A `CHAMADA`, acima, é o aviso que a comissão escreve à parte, e continua.
CONVOCACAO = "CONVOCACAO"
# **O aviso do resultado da convocação** (156, FR-6429), a sexta situação da `FR-084`: quem registra
# o desfecho o pede, e ele diz só que há resultado. Cita o desfecho, pelo destinatário.
DESFECHO = "DESFECHO"
# **O aviso da programação a quem avalia** (179, FR-8220): o único cujo destinatário não é uma
# inscrição, e sim um membro da comissão. Cita a Etapa, como o passo, e o texto é da pessoa.
PROGRAMACAO = "PROGRAMACAO"
# **O lembrete e o comprovante da convocação** (213, FR-11700, FR-11720): os dois que nascem sem
# gesto da comissão. Citam a convocação, pelo destinatário, e o que os impede de repetir é a chave
# deles, única no banco (`uq_aviso_automatico`).
LEMBRETE = "LEMBRETE"
RECEBIMENTO = "RECEBIMENTO"
AUTOMATICAS = (LEMBRETE, RECEBIMENTO)
ORIGENS = (
    RESULTADO,
    CHAMADA,
    PENDENCIA,
    AGENDA,
    PASSO,
    COINCIDENCIA,
    SUSPENSAO,
    RETOMADA,
    CONVOCACAO,
    DESFECHO,
    PROGRAMACAO,
    LEMBRETE,
    RECEBIMENTO,
)
#: A origem por extenso, para as frases que nomeiam onde uma variável tem valor.
ORIGEM_POR_EXTENSO = {
    RESULTADO: "resultado",
    CHAMADA: "chamada",
    PENDENCIA: "pendência",
    AGENDA: "agenda",
    PASSO: "passo de uma etapa",
    COINCIDENCIA: "ação necessária para a inscrição",
    SUSPENSAO: "suspensão das inscrições",
    RETOMADA: "retomada das inscrições",
    CONVOCACAO: "convocação publicada",
    DESFECHO: "resultado da convocação",
    PROGRAMACAO: "programação de entrevistas",
    LEMBRETE: "lembrete da convocação",
    RECEBIMENTO: "comprovante de recebimento da convocação",
}
#: A marca do modelo inicial do aviso do passo (171, FR-7320, T-005).
CHAVE_DO_MODELO_DO_PASSO = PASSO

# --- O motivo: primeiro aviso, ou reenvio (R-011) -------------------------------------------------

PRIMEIRO_AVISO = "PRIMEIRO_AVISO"
# Terminar de entregar o que foi confirmado: falha definitiva e expirada sem envio. A mensagem não
# saiu, e por isso não há o que justificar; o texto é o do aviso anterior.
REENVIO_DE_FALHAS = "REENVIO_DE_FALHAS"
# Mandar de novo o que pode ter saído (indeterminada), o que alguém decidiu parar (interrompido), ou
# a publicação inteira já avisada. Exige justificativa, e o texto pode mudar.
REENVIO_JUSTIFICADO = "REENVIO_JUSTIFICADO"
MOTIVOS = (PRIMEIRO_AVISO, REENVIO_DE_FALHAS, REENVIO_JUSTIFICADO)

# --- Natureza do resultado citado ----------------------------------------------------------------

PRELIMINAR = "PRELIMINAR"
DEFINITIVA = "DEFINITIVA"
NATUREZAS = (PRELIMINAR, DEFINITIVA)

# --- A elegibilidade de cada destinatário do universo (D-003) -------------------------------------

ELEGIVEL = "ELEGIVEL"
NAO_ELEGIVEL_DESFECHO = "NAO_ELEGIVEL_DESFECHO"
NAO_ELEGIVEL_SUCEDIDA = "NAO_ELEGIVEL_SUCEDIDA"
NAO_ELEGIVEL_VENCIDA = "NAO_ELEGIVEL_VENCIDA"
NAO_ELEGIVEL_RENUNCIA = "NAO_ELEGIVEL_RENUNCIA"
ELEGIBILIDADES = (
    ELEGIVEL,
    NAO_ELEGIVEL_DESFECHO,
    NAO_ELEGIVEL_SUCEDIDA,
    NAO_ELEGIVEL_VENCIDA,
    NAO_ELEGIVEL_RENUNCIA,
)

MOTIVO_DA_INELEGIBILIDADE = {
    NAO_ELEGIVEL_DESFECHO: "desfecho registrado",
    NAO_ELEGIVEL_SUCEDIDA: "convocação sucedida",
    NAO_ELEGIVEL_VENCIDA: "vencimento decorrido",
    NAO_ELEGIVEL_RENUNCIA: "renúncia à vaga à espera de registro",
}

# --- O resultado de uma tentativa (R-004) --------------------------------------------------------

ACEITA = "ACEITA"
FALHA_TEMPORARIA = "FALHA_TEMPORARIA"
FALHA_DEFINITIVA = "FALHA_DEFINITIVA"
INDETERMINADA = "INDETERMINADA"
RESULTADOS = (ACEITA, FALHA_TEMPORARIA, FALHA_DEFINITIVA, INDETERMINADA)

# --- O estado derivado do destinatário (data-model §2) — nunca coluna ----------------------------

NAO_ELEGIVEL = "NAO_ELEGIVEL"
SEM_ENDERECO = "SEM_ENDERECO"
INTERROMPIDO_ANTES_DO_ENVIO = "INTERROMPIDO_ANTES_DO_ENVIO"
EXPIRADA_SEM_ENVIO = "EXPIRADA_SEM_ENVIO"
PENDENTE = "PENDENTE"
EM_ENVIO = "EM_ENVIO"
ESTADO_ACEITA = "ACEITA"
ESTADO_FALHA_TEMPORARIA = "FALHA_TEMPORARIA"
ESTADO_FALHA_DEFINITIVA = "FALHA_DEFINITIVA"
ESTADO_INDETERMINADA = "INDETERMINADA"

# **"Aceita pelo servidor de correio", e nunca "entregue", "recebida" ou "lida"** (`UX-172`). O
# sistema sabe o que o servidor respondeu; o que aconteceu na caixa de entrada ele não sabe.
ROTULO_DO_ESTADO = {
    NAO_ELEGIVEL: "não elegível para o aviso",
    SEM_ENDERECO: "sem endereço",
    INTERROMPIDO_ANTES_DO_ENVIO: "interrompido antes do envio",
    EXPIRADA_SEM_ENVIO: "expirado sem envio",
    PENDENTE: "pendente",
    EM_ENVIO: "em envio",
    ESTADO_ACEITA: "aceita pelo servidor de correio",
    ESTADO_FALHA_TEMPORARIA: "falha temporária",
    ESTADO_FALHA_DEFINITIVA: "falha",
    ESTADO_INDETERMINADA: "resultado indeterminado",
}

# Os estados que o reenvio alcança, por motivo (`FR-1264`, `R-011`).
ALCANCE_DO_REENVIO = {
    REENVIO_DE_FALHAS: (ESTADO_FALHA_DEFINITIVA, EXPIRADA_SEM_ENVIO),
    REENVIO_JUSTIFICADO: (ESTADO_INDETERMINADA, INTERROMPIDO_ANTES_DO_ENVIO),
}

# --- Recusas (contracts/telas.md) ----------------------------------------------------------------

AVISO_SEM_ATO = "aviso_sem_ato"
AVISO_SEM_PUBLICACAO_NOVA = "aviso_sem_publicacao_nova"
AVISO_JUSTIFICATIVA_OBRIGATORIA = "aviso_justificativa_obrigatoria"
AVISO_SEM_ELEGIVEL = "aviso_sem_elegivel"
AVISO_PREVIA_DEFASADA = "aviso_previa_defasada"
AVISO_VARIAVEL_DESCONHECIDA = "aviso_variavel_desconhecida"
AVISO_VARIAVEL_SEM_VALOR = "aviso_variavel_sem_valor"
AVISO_CHAMADA_POR_MENSAGEM_INDIVIDUAL = "aviso_chamada_por_mensagem_individual"
AVISO_PROCESSO_EM_ESTADO_FINAL = "aviso_processo_em_estado_final"
AVISO_CONCLUIDO = "aviso_concluido"
AVISO_FALHAS_JA_REENVIADAS = "aviso_falhas_ja_reenviadas"
AVISO_ENVIO_DESABILITADO = "aviso_envio_desabilitado"
AVISO_TEXTO_INVALIDO = "aviso_texto_invalido"
AVISO_NAO_ENCONTRADO = "aviso_nao_encontrado"
# 134: o gesto sem ninguém a avisar, e o reenvio que o aviso de pendência não tem (FR-4609, D-008).
AVISO_SEM_PENDENCIA_A_AVISAR = "aviso_sem_pendencia_a_avisar"
AVISO_DE_PENDENCIA_SEM_REENVIO = "aviso_de_pendencia_sem_reenvio"
AVISO_DE_AGENDA_SEM_REENVIO = "aviso_de_agenda_sem_reenvio"
# 214: reenvia-se na página da pessoa, com a convocação relida.
AVISO_DE_CONVOCACAO_SEM_REENVIO = "aviso_de_convocacao_sem_reenvio"
# 156: o texto é de uma pessoa e de um registro, como os três acima.
AVISO_DE_DESFECHO_SEM_REENVIO = "aviso_de_desfecho_sem_reenvio"
# 179: como o da agenda, reenvia-se na agenda publicada, pessoa a pessoa.
AVISO_DE_PROGRAMACAO_SEM_REENVIO = "aviso_de_programacao_sem_reenvio"
# 213: ninguém os pediu, e o texto deles é o de um instante.
AVISO_AUTOMATICO_SEM_REENVIO = "aviso_automatico_sem_reenvio"
MODELO_NAO_ENCONTRADO = "modelo_de_aviso_nao_encontrado"
MODELO_COM_NOME_REPETIDO = "modelo_de_aviso_com_nome_repetido"

# --- Operações na trilha -------------------------------------------------------------------------

OPERACAO_CONFIRMAR = "AVISO_CONFIRMAR"
OPERACAO_INTERROMPER = "AVISO_INTERROMPER"
OPERACAO_MODELO = "AVISO_MODELO"
ATO_CONFIRMAR = "aviso:confirmar"
# 134: o gesto, e cada resultado de envio do aviso de pendência (FR-4620, FR-4621).
OPERACAO_AVISAR_PENDENCIAS = "AVISO_PENDENCIAS"
OPERACAO_ENVIO_DA_PENDENCIA = "AVISO_PENDENCIA_ENVIO"
ATO_AVISAR_PENDENCIAS = "aviso:pendencias"
# 213: cada lembrete que o despacho gera sozinho (FR-11709).
OPERACAO_LEMBRETE = "AVISO_LEMBRETE"
# O servidor de correio não abriu a conexão, e o aviso ficou esperando (239, FR-14111).
OPERACAO_SEM_CONEXAO = "AVISO_SEM_CONEXAO"
#: Quem assina, na trilha, o que o despacho registra: ele roda num timer, e não há pessoa.
SUJEITO_DO_DESPACHO = "sistema:despacho-de-avisos"
ATO_INTERROMPER = "aviso:interromper"

PERMISSAO = "aviso:enviar"

# --- Limites do texto (FR-1254) ------------------------------------------------------------------

ASSUNTO_MAXIMO = 150
CORPO_MAXIMO = 5000
NOME_DO_MODELO_MAXIMO = 120
