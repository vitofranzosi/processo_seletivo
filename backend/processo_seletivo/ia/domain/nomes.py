"""Os nomes do serviço de IA: a permissão, as operações da trilha, as recusas e os itens (252)."""

# Por extenso também no papel `administrador-institucional`, em `seguranca/acessos.py`.
ADMINISTRAR = "ia:administrar"
SERVICO = "litellm"

OPERACAO_CONECTAR = "CADASTRAR_CHAVE_DE_IA"
OPERACAO_CONFIGURAR = "CONFIGURAR_SERVICO_DE_IA"
OPERACAO_TROCAR_A_CHAVE = "SUBSTITUIR_CHAVE_DE_IA"
OPERACAO_LIMITES = "MUDAR_LIMITES_DE_IA"

MOTIVO_OBRIGATORIO = "motivo_obrigatorio"
SO_ENTRADA_INSTITUCIONAL = "so_entrada_institucional"
DESTINO_RECUSADO = "destino_recusado"
CHAVE_OBRIGATORIA = "chave_obrigatoria"
SERVICO_RECUSOU = "servico_recusou"
SEM_CHAVE_DE_CIFRA = "sem_chave_de_cifra"
CONFERENCIA_NAO_APROVADA = "conferencia_nao_aprovada"
CONFERENCIA_EM_CURSO = "conferencia_em_curso"
LIMITE_INVALIDO = "limite_invalido"
MODELO_INVALIDO = "modelo_invalido"

# Os seis itens da conferência (FR-15622), na ordem da tela.
FORMATO, LEITURA, CONTAGEM = "formato", "leitura", "contagem"
MESMO_MODELO, NO_IFES, TEMPO = "mesmo_modelo", "no_ifes", "tempo"
ITENS = (FORMATO, LEITURA, CONTAGEM, MESMO_MODELO, NO_IFES, TEMPO)

APROVADO, REPROVADO, NAO_COMPROVADO = "APROVADO", "REPROVADO", "NAO_COMPROVADO"

EM_CURSO, INTERROMPIDA = "EM_CURSO", "INTERROMPIDA"
APROVADA, REPROVADA = "APROVADA", "REPROVADA"
# A conferência que deixou de valer: o modelo em experimento respondeu por outra instalação (253).
MUDOU = "MUDOU"

# Os limites editáveis (FR-15621). A espera fica abaixo dos 120 s do servidor de aplicação, para que
# a pessoa leia "não respondeu agora", e não um erro; e o teto, abaixo dos cinco processos que
# atendem o GPS inteiro (`D-008` da `071`).
ESPERA_MINIMA, ESPERA_MAXIMA, ESPERA_PADRAO = 10, 110, 90
SIMULTANEAS_MINIMAS, SIMULTANEAS_MAXIMAS, SIMULTANEAS_PADRAO = 1, 3, 2
