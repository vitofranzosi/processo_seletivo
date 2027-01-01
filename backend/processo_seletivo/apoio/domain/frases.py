"""Os motivos em palavras de quem atende (236, FR-13828).

A frase que a pessoa leu no portal fala com ela — "Reduza o tamanho e envie novamente" — e nem
sempre se repete aqui: ela pode levar o nome do arquivo ou uma data de outro dia. O registro guarda
o código, e a frase para quem atende mora neste mapa. Código sem frase aparece como recusa por uma
regra, com o código à vista: esconder o que não se sabe dizer seria pior.
"""

MOTIVOS = {
    # O pedido de código (010)
    "espera_de_reenvio": "Pediu antes de passar 1 minuto do pedido anterior",
    "limite_por_endereco": "O endereço já tinha feito 5 pedidos nesta hora",
    "limite_por_origem": "A rede de onde pediu já tinha feito 30 pedidos nesta hora",
    # O prazo e a situação da inscrição
    "registration_closed": "As inscrições não estavam abertas",
    "duplicate_submission": "A inscrição já tinha sido enviada",
    "submission_is_final": "A inscrição já tinha sido enviada, e não se altera",
    "edital_updated": "O Edital tinha sido atualizado, e faltava confirmar a leitura",
    "review_outdated": "Os dados mudaram em outra página, e faltava conferir de novo",
    "registration_limit_reached": "Já tinha enviado o máximo de inscrições que o Edital admite",
    "profile_not_available": "O Perfil não existe mais no Edital vigente",
    # O que faltava
    "missing_required_documents": "Faltava documento",
    "declarations_required": "Faltava marcar as declarações",
    "birth_date_required": "Faltava a data de nascimento",
    "phone_required": "Faltava um telefone válido",
    "residence_required": "Faltava dizer onde mora",
    "invalid_residence": "O município informado não era válido",
    "modality_required": "Faltava escolher como concorre",
    "modality_not_available": "A concorrência escolhida não é deste Perfil",
    "group_required": "Faltava escolher o grupo de prioridade",
    "group_not_available": "O grupo escolhido não é deste Edital",
    "declared_fact_required": "Faltava um dado que o Edital pede",
    "declared_fact_invalid": "Um dado que o Edital pede não estava na forma esperada",
    "declared_fact_out_of_range": "Um dado que o Edital pede tinha um valor impossível",
    "document_not_applicable": "Havia documento que não se aplica mais à inscrição",
    "discard_not_confirmed": "A lista de documentos a descartar tinha mudado",
    "matriculation_request_required": "Faltava enviar o Requerimento de Matrícula",
    "field_required": "Faltavam campos do Requerimento de Matrícula",
    "field_constraint_violated": "Um campo do Requerimento não estava na forma esperada",
    # O arquivo
    "file_missing": "Nenhum arquivo foi escolhido",
    "file_empty": "O arquivo estava vazio",
    "file_too_large": "O arquivo passava do limite de tamanho",
    "file_is_an_image": "O arquivo era uma imagem, e não um PDF",
    "file_not_pdf": "O arquivo não era um PDF",
    "file_incomplete": "O arquivo estava incompleto e não abria",
    "file_needs_password": "O arquivo pedia senha para abrir",
    "file_extension_mismatch": "O nome do arquivo não terminava em .pdf",
    "stored_file_missing": "Um arquivo já enviado não pôde ser lido",
    "stored_file_corrupted": "Um arquivo já enviado não conferia com o recebido",
    "stored_file_invalid": "Um arquivo já enviado não era mais um PDF válido",
    # O cancelamento e a renúncia
    "sem_ciencia": "Faltava marcar a declaração",
    "sem_codigo": "Faltava digitar o código",
    "codigo_recusado": "O código não era válido",
    "already_cancelled": "A inscrição já tinha sido cancelada",
    "not_submitted": "A inscrição ainda não tinha sido enviada",
    "cancellation_after_closing_act": "A inscrição já constava de um ato da seleção",
    "renuncia_nao_admitida": "A renúncia pelo portal não era admitida naquele momento",
    "renuncia_situacao_mudou": "A situação tinha mudado desde que a pessoa abriu a página",
    "renuncia_confirmada": "Já tinha renunciado a esta vaga",
    "renuncia_aguardando_registro": "Havia uma renúncia à espera de registro",
    # O recurso
    "appeal_not_provided": "Não havia prazo de recurso para este resultado",
    "appeal_window_closed": "O prazo de recurso tinha terminado",
    "appeal_already_filed": "Já tinha recorrido deste resultado",
    "appeal_reason_required": "O recurso estava sem fundamentação",
    "appeal_target_superseded": "O resultado tinha sido substituído por outro",
    # A convocação e o Requerimento
    "chamada_fechada": "A convocação já tinha resultado registrado",
    "documento_ja_conferido": "O documento já tinha sido conferido",
    "documento_nao_e_enviado_pelo_portal": "O documento não se envia pelo portal",
    "prazo_da_convocacao_decorrido": "O prazo da convocação tinha terminado",
    "declaration_not_accepted": "Faltava aceitar a declaração de veracidade",
    "matriculation_request_unavailable": "O Requerimento de Matrícula não estava aberto",
    "matriculation_request_already_sent": "O Requerimento de Matrícula já tinha sido enviado",
    "matriculation_request_not_required": "O Edital não pede Requerimento de Matrícula",
    "successor_not_authorized": "Não cabia atualizar o Requerimento de Matrícula",
    "revision_conflict": "O Requerimento tinha sido alterado em outra janela",
    # O que é do sistema
    "coincidencia_de_cpf_pendente": "Havia um caso de CPF coincidente em análise",
    "protocol_generation_failed": "O protocolo não pôde ser gerado",
    "idempotency_conflict": "O mesmo pedido chegou duas vezes ao mesmo tempo",
    "falha_do_sistema": "O sistema falhou ao processar",
}


#: A situação da inscrição como a pessoa a diria: "submetida" e "rascunho" são palavras do sistema.
SITUACOES = {"SUBMETIDA": "enviada", "RASCUNHO": "começada e não enviada", "CANCELADA": "cancelada"}


def motivo(codigo):
    return MOTIVOS.get(codigo) or f"Recusa por uma regra do sistema (código {codigo})"


#: Os atos da pessoa na linha do tempo, pela operação da trilha. **Na voz do que ela fez**: o rótulo
#: da trilha ("Preenchimento da inscrição") nomeia o ato para quem audita.
ATOS_DA_PESSOA = {
    "CRIAR": "Começou a inscrição",
    "GRAVAR": "Guardou os dados da inscrição",
    "ANEXAR": "Anexou um documento",
    "REMOVER": "Removeu um documento",
    "SUBMETER": "Enviou a inscrição",
    "CANCELAR": "Cancelou a inscrição",
    "ASSOCIAR_CREDENCIAL": "Acrescentou um e-mail à conta",
    "REMOVER_CREDENCIAL": "Removeu um e-mail da conta",
    "TROCAR_EMAIL_PRINCIPAL": "Trocou o e-mail principal",
    "ALTERAR_CADASTRO": "Alterou o cadastro",
    "RECONCILIAR_CONTA": "Ligou um e-mail à conta que já tinha",
    "RETOMAR_CONTA": "Retomou a conta que já tinha",
    "RECUPERAR_ACESSO": "Recuperou o acesso, com o e-mail que a equipe aprovou",
    "CONVOCACAO_LER": "Abriu a convocação",
    "CONVOCACAO_APRESENTAR": "Enviou um documento da convocação",
    "CONVOCACAO_RENUNCIAR": "Renunciou à vaga",
    "REQUERIMENTO_ENVIAR": "Enviou o Requerimento de Matrícula",
    "REQUERIMENTO_SUCEDER": "Atualizou o Requerimento de Matrícula",
    "recurso:interpor": "Recorreu",
    "VIDEO_DA_VERIFICACAO_RECEBIDO": "Enviou o vídeo da verificação",
    "EVIDENCIA_IDENTIFICACAO_ENVIAR": "Enviou documento de identificação",
    "EVIDENCIA_IDENTIFICACAO_LER": "Abriu o documento de identificação que enviou",
}

CAMPOS_DO_CADASTRO = {"nome": "nome", "cpf": "CPF", "data_nascimento": "data de nascimento"}

__all__ = ["ATOS_DA_PESSOA", "CAMPOS_DO_CADASTRO", "MOTIVOS", "SITUACOES", "motivo"]
