"""O vocabulário da integração: tipos, origens, resultados e classes (210, D-007).

Os tipos e os códigos de erro são os do contrato v1, literais, porque são o que vai no fio e o que
volta dele. Os resultados são do GPS: um vocabulário só para o que uma tentativa produziu, e a
classe de cada um sai daqui, e não de quem grava.
"""

# Os cinco tipos do contrato, **na ordem do desempate** (D-009): atos com o mesmo instante saem na
# ordem natural do funil, o edital antes da inscrição, e a inscrição antes do que acontece com ela.
EDITAL_ATUALIZADO = "edital_atualizado"
INSCRICAO_ENVIADA = "inscricao_enviada"
INSCRICAO_CANCELADA = "inscricao_cancelada"
CONVOCADA = "convocada"
DESFECHO_DA_CONVOCACAO = "desfecho_da_convocacao"
TIPOS = (
    EDITAL_ATUALIZADO,
    INSCRICAO_ENVIADA,
    INSCRICAO_CANCELADA,
    CONVOCADA,
    DESFECHO_DA_CONVOCACAO,
)

# De onde o evento vem (D-003). O Edital tem duas origens: a versão consolidada (publicação e
# retificação) e o ato administrativo (encerramento e cancelamento).
VERSAO_CONSOLIDADA = "versao_consolidada"
ATO_ADMINISTRATIVO = "ato_administrativo"
INSCRICAO = "inscricao"
CANCELAMENTO = "cancelamento"
CONVOCACAO = "convocacao"
DESFECHO = "desfecho"
ORIGENS = (VERSAO_CONSOLIDADA, ATO_ADMINISTRATIVO, INSCRICAO, CANCELAMENTO, CONVOCACAO, DESFECHO)

# A situação do retrato do Edital (contrato, `edital_atualizado`).
PUBLICADO = "PUBLICADO"
ENCERRADO = "ENCERRADO"
CANCELADO = "CANCELADO"

# O que uma tentativa produziu (D-007).
ACEITO = "aceito"
JA_RECEBIDO = "ja_recebido"
FORA_DA_JANELA = "fora_da_janela"
INDISPONIVEL = "indisponivel"
INTERROMPIDA = "interrompida"
RECUSADO = "recusado"
NAO_MONTADO = "nao_montado"
EXPIRADO = "expirado"
RESULTADOS = (
    ACEITO,
    JA_RECEBIDO,
    FORA_DA_JANELA,
    INDISPONIVEL,
    INTERROMPIDA,
    RECUSADO,
    NAO_MONTADO,
    EXPIRADO,
)

ENTREGUE = "entregue"
TEMPORARIA = "temporaria"
DEFINITIVA = "definitiva"
CLASSES = (ENTREGUE, TEMPORARIA, DEFINITIVA)

ENTREGUES = (ACEITO, JA_RECEBIDO)
TEMPORARIAS = (FORA_DA_JANELA, INDISPONIVEL, INTERROMPIDA)
DEFINITIVAS = (RECUSADO, NAO_MONTADO, EXPIRADO)

#: Os resultados que fazem a execução sinalizar falha ao agendador (FR-11423). `fora_da_janela` é
#: temporária, e alerta assim mesmo: repetir só resolve quando alguém acertar o relógio.
QUE_ALERTAM = (FORA_DA_JANELA, RECUSADO, NAO_MONTADO, EXPIRADO)


def classe(resultado):
    if resultado in ENTREGUES:
        return ENTREGUE
    if resultado in TEMPORARIAS:
        return TEMPORARIA
    if resultado in DEFINITIVAS:
        return DEFINITIVA
    raise ValueError(f"resultado desconhecido: {resultado}")


# Os códigos de erro do contrato, como o ifes-ads os devolve no campo `erro`.
ERRO_HORARIO_FORA_DA_JANELA = "horario_fora_da_janela"
ERRO_ASSINATURA_INVALIDA = "assinatura_invalida"
ERRO_PAYLOAD_INVALIDO = "payload_invalido"
ERRO_CORPO_GRANDE_DEMAIS = "corpo_grande_demais"
ERRO_INTEGRACAO_DESLIGADA = "integracao_desligada"
#: O que o GPS grava quando a resposta não é nenhuma das que o contrato prevê.
ERRO_RESPOSTA_FORA_DO_CONTRATO = "resposta_fora_do_contrato"
#: O que o GPS grava na tentativa que uma execução interrompida deixou sem resultado.
ERRO_EXECUCAO_INTERROMPIDA = "execucao_interrompida"
#: Exceção não prevista ao montar ou enviar um evento; o código leva só o nome da classe.
ERRO_INESPERADO = "erro_inesperado"
#: O que o GPS grava quando o prazo de entrega passou (FR-11416).
ERRO_PRAZO_DE_ENTREGA = "prazo_de_entrega"

# O estado derivado de um evento (data-model, "Estado derivado").
NOVO = "novo"
EM_TENTATIVA = "em_tentativa"
AGUARDANDO = "aguardando_nova_tentativa"
ELEGIVEL = "elegivel"
EM_FALHA = "em_falha_definitiva"
# `ENTREGUE` é estado e classe ao mesmo tempo.

# Os motivos do sinal de alerta guardado (D-010).
PENDENCIA_ANTIGA = "pendencia_antiga"
MOTIVOS_DE_ALERTA = (PENDENCIA_ANTIGA,)

#: Há quanto tempo um evento pendente passa a alertar, e de quanto em quanto tempo (FR-11423).
PENDENCIA_ANTIGA_HORAS = 24

#: Sem nada registrado há este tempo e com evento à espera, o mais antigo é tentado fora da escada:
#: é como o retorno do ifes-ads é percebido sem ato novo (SC-5202, D-014).
SONDA_DO_RETORNO_MINUTOS = 15
