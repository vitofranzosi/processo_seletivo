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

# --- As mensagens fora da fila dos avisos: ao candidato (FR-13730) e às demais (239) ----------
CODIGO_DE_ACESSO = "CODIGO_DE_ACESSO"
CONFIRMACAO_DA_INSCRICAO = "CONFIRMACAO_DA_INSCRICAO"
MUDANCA_NO_ACESSO = "MUDANCA_NO_ACESSO"
PEDIDO_DE_RECUPERACAO = "PEDIDO_DE_RECUPERACAO"
AVISO_DE_CANCELAMENTO = "AVISO_DE_CANCELAMENTO"
RECIBO_DA_RENUNCIA = "RECIBO_DA_RENUNCIA"
RENUNCIA_SEM_EFEITO = "RENUNCIA_SEM_EFEITO"
CONVOCACAO = "CONVOCACAO"
CPF_COINCIDENTE_A_EQUIPE = "CPF_COINCIDENTE_A_EQUIPE"
CONVITE_PARA_ACOMPANHAR = "CONVITE_PARA_ACOMPANHAR"
CODIGO_PARA_ACOMPANHAR = "CODIGO_PARA_ACOMPANHAR"

MENSAGENS = {
    CODIGO_DE_ACESSO: "Código de acesso",
    CONFIRMACAO_DA_INSCRICAO: "Confirmação da inscrição",
    MUDANCA_NO_ACESSO: "Mudança no acesso à conta",
    PEDIDO_DE_RECUPERACAO: "Pedido de recuperação de acesso",
    AVISO_DE_CANCELAMENTO: "Aviso de cancelamento da inscrição",
    RECIBO_DA_RENUNCIA: "Recibo da renúncia à vaga",
    RENUNCIA_SEM_EFEITO: "Aviso de renúncia sem efeito",
    CONVOCACAO: "Convocação",
    CPF_COINCIDENTE_A_EQUIPE: "Novo caso de CPF coincidente",
    CONVITE_PARA_ACOMPANHAR: "Convite para acompanhar as inscrições",
    CODIGO_PARA_ACOMPANHAR: "Código para acompanhar as inscrições",
}

#: As que não vão a candidato. A página de um candidato não as mostra, nem com o mesmo e-mail:
#: contariam que ele acompanha um Edital, que pode ser de outra unidade (239, FR-14123).
FORA_DO_CANDIDATO = frozenset(
    {CPF_COINCIDENTE_A_EQUIPE, CONVITE_PARA_ACOMPANHAR, CODIGO_PARA_ACOMPANHAR}
)

#: O que cada uma leva, para quem atende: o texto não se guarda, e recompor mostraria o de hoje
#: (239, FR-14121).
O_QUE_LEVA = {
    CODIGO_DE_ACESSO: "O código, que vale 10 minutos. O GPS não o mostra a ninguém.",
    CONFIRMACAO_DA_INSCRICAO: "O protocolo, os documentos recebidos e o link do comprovante.",
    MUDANCA_NO_ACESSO: "Qual e-mail entrou ou saiu da conta, e com quem falar se não foi a pessoa.",
    PEDIDO_DE_RECUPERACAO: "Que pediram para a conta abrir por outro e-mail, qual, e com quem "
    "falar se não foi a pessoa.",
    AVISO_DE_CANCELAMENTO: "Que a inscrição foi cancelada, quando, e o que fazer se não foi a "
    "pessoa.",
    RECIBO_DA_RENUNCIA: "Que a renúncia à vaga foi registrada, quando, e o link do comprovante.",
    RENUNCIA_SEM_EFEITO: "Que a renúncia deixou de valer, e o link da área do candidato, onde "
    "estão o prazo e o motivo.",
    CONVOCACAO: "O próximo passo, o prazo e o link da convocação, que é onde está o que vale.",
    CPF_COINCIDENTE_A_EQUIPE: "O número do Edital e onde abrir o caso, sem dado de candidato.",
    CONVITE_PARA_ACOMPANHAR: "O Edital e o link da página, que pede um código para abrir.",
    CODIGO_PARA_ACOMPANHAR: "O código, que vale 10 minutos. O GPS não o mostra a ninguém.",
}
