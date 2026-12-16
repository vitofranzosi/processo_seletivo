"""Os nomes estáveis dos comunicados: capacidades, operações da trilha e códigos de recusa (192).

As capacidades vão **escritas** em `interface/identidade.py`, como todas as do mapa de papéis, e a
concordância é conferida por `tests/authorization/test_papel_do_comunicado.py`: nada no código liga
os dois lugares.
"""

ELABORAR = "comunicado:elaborar"
PUBLICAR = "comunicado:publicar"
# A presidência da comissão do Processo tem as duas pelo vínculo (FR-9411, D-006). Não é papel nem
# capacidade do catálogo: o nome existe para a trilha dizer qual base autorizou o ato.
BASE_PRESIDENCIA = "comissao:presidir"

# As operações da trilha (FR-9475, T-013). Gravar o rascunho não vai à trilha: não é operação
# sensível, e cada "guardar" encheria o Histórico. O sem efeito é a publicação, com o alvo no
# contexto.
RASCUNHO_CRIAR = "COMUNICADO_RASCUNHO_CRIAR"
RASCUNHO_DESCARTAR = "COMUNICADO_RASCUNHO_DESCARTAR"
PUBLICAR_OPERACAO = "COMUNICADO_PUBLICAR"
OPERACOES = (RASCUNHO_CRIAR, RASCUNHO_DESCARTAR, PUBLICAR_OPERACAO)

# As operações da idempotência — o par (operação, chave) é o que a reserva guarda.
IDEMPOTENCIA_CRIAR = "comunicado:criar"
IDEMPOTENCIA_DESCARTAR = "comunicado:descartar"
IDEMPOTENCIA_PUBLICAR = "comunicado:publicar"
IDEMPOTENCIA_SUBSTITUTO = "comunicado:substituto"

# Os códigos de recusa (contracts/atos.md).
INDISPONIVEL = "comunicado_indisponivel"
EM_EDITAL_CANCELADO = "comunicado_em_edital_cancelado"
DESLIGADO = "comunicados_desligados"
RASCUNHO_ALTERADO = "rascunho_alterado"
RASCUNHO_ENCERRADO = "rascunho_encerrado"
RASCUNHO_SEM_ALVO = "rascunho_sem_alvo"
TITULO_INVALIDO = "titulo_invalido"
TEXTO_INVALIDO = "texto_invalido"
MOTIVO_INVALIDO = "motivo_invalido"
CARACTERE_SEM_GRAFIA = "caractere_sem_grafia"
COM_CPF = "comunicado_com_cpf"
AUTORIDADE_NAO_HABILITADA = "autoridade_nao_habilitada"
JA_SEM_EFEITO = "comunicado_ja_sem_efeito"
ALVO_SO_SEM_EFEITO = "alvo_so_sem_efeito"
PREVIA_DESATUALIZADA = "previa_desatualizada"
DECLARACAO_AUSENTE = "declaracao_ausente"
COMPOSICAO_FALHOU = "composicao_falhou"
CONFLITO = "conflict"

# A declaração que quem publica marca (FR-9428). O texto exato vai ao ato.
DECLARACAO = (
    "Declaro que este comunicado apenas informa: não altera prazo, data do Cronograma, vaga, "
    "requisito, critério, resultado nem situação de candidato."
)
# A frase fixa de todo documento e de toda página (FR-9427).
CARATER_INFORMATIVO = (
    "Este comunicado tem caráter exclusivamente informativo e não altera o Edital, o seu "
    "Cronograma nem os atos do processo seletivo."
)


def titulo(numero):
    """ "Comunicado nº 3" — por Edital, sem ano (D-002)."""
    return f"Comunicado nº {numero}"
