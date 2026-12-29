"""Os nomes do apoio: os atos que se observam e as mensagens que se registram (235)."""

# --- Os atos do candidato (FR-13700) ---------------------------------------------------------
PEDIR_CODIGO = "PEDIR_CODIGO"
ABRIR_INSCRICAO = "ABRIR_INSCRICAO"
ENVIAR_INSCRICAO = "ENVIAR_INSCRICAO"
ANEXAR_DOCUMENTO = "ANEXAR_DOCUMENTO"
REMOVER_DOCUMENTO = "REMOVER_DOCUMENTO"
CANCELAR_INSCRICAO = "CANCELAR_INSCRICAO"
RECORRER = "RECORRER"
ENVIAR_REQUERIMENTO = "ENVIAR_REQUERIMENTO"
APRESENTAR_DOCUMENTO = "APRESENTAR_DOCUMENTO"
RENUNCIAR = "RENUNCIAR"
#: Uma página que falhou por dentro, sem ato nenhum em curso (FR-13723).
PAGINA = "PAGINA"

ATOS = {
    PEDIR_CODIGO: "Pedir o código de acesso",
    ABRIR_INSCRICAO: "Começar a inscrição",
    ENVIAR_INSCRICAO: "Enviar a inscrição",
    ANEXAR_DOCUMENTO: "Anexar um documento",
    REMOVER_DOCUMENTO: "Remover um documento",
    CANCELAR_INSCRICAO: "Cancelar a inscrição",
    RECORRER: "Recorrer",
    ENVIAR_REQUERIMENTO: "Enviar o Requerimento de Matrícula",
    APRESENTAR_DOCUMENTO: "Enviar um documento da convocação",
    RENUNCIAR: "Renunciar à vaga",
    PAGINA: "Abrir uma página",
}

# --- As duas naturezas -----------------------------------------------------------------------
RECUSA = "recusa"
FALHA = "falha"
NATUREZAS = ((RECUSA, "Recusada por uma regra"), (FALHA, "Não concluída por falha do sistema"))
#: O motivo da falha: a causa técnica fica no registro técnico, e não aqui.
MOTIVO_DA_FALHA = "falha_do_sistema"

# --- As mensagens ao candidato fora da fila dos avisos (FR-13730) ----------------------------
CODIGO_DE_ACESSO = "CODIGO_DE_ACESSO"
CONFIRMACAO_DA_INSCRICAO = "CONFIRMACAO_DA_INSCRICAO"
MUDANCA_NO_ACESSO = "MUDANCA_NO_ACESSO"
PEDIDO_DE_RECUPERACAO = "PEDIDO_DE_RECUPERACAO"
AVISO_DE_CANCELAMENTO = "AVISO_DE_CANCELAMENTO"
RECIBO_DA_RENUNCIA = "RECIBO_DA_RENUNCIA"
RENUNCIA_SEM_EFEITO = "RENUNCIA_SEM_EFEITO"
CONVOCACAO = "CONVOCACAO"

MENSAGENS = {
    CODIGO_DE_ACESSO: "Código de acesso",
    CONFIRMACAO_DA_INSCRICAO: "Confirmação da inscrição",
    MUDANCA_NO_ACESSO: "Mudança no acesso à conta",
    PEDIDO_DE_RECUPERACAO: "Pedido de recuperação de acesso",
    AVISO_DE_CANCELAMENTO: "Aviso de cancelamento da inscrição",
    RECIBO_DA_RENUNCIA: "Recibo da renúncia à vaga",
    RENUNCIA_SEM_EFEITO: "Aviso de renúncia sem efeito",
    CONVOCACAO: "Convocação",
}
