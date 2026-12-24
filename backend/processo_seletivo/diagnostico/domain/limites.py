"""Os números da página do diagnóstico (223, "Limites desta spec").

**São regra, e não configuração**, pela razão das tolerâncias da `222`: um limite editável por
variável de ambiente é o limite que alguém afrouxa quando ele incomoda. O ajuste que a operação
pedir entra por mudança revisada, e a tabela da spec muda no mesmo commit.

**São proposta, à espera de confirmação.** O parecer de 24/12/2026 aprovou os mecanismos — o
intervalo, o limite contado, a validade —, e os números são da spec da `223`. Os da `222` foram
confirmados; estes, ainda não.
"""

from datetime import timedelta

# Entre duas verificações completas pedidas pela página, para o sistema inteiro (FR-12527). É o
# ritmo da verificação contínua: pedir de novo antes disso não traria notícia.
INTERVALO_ENTRE_VERIFICACOES = timedelta(minutes=5)

# Mensagens de teste, para o sistema inteiro, aceitas ou não (FR-12540). O que se protege é o
# servidor de correio e a caixa de quem recebe, e não uma cota por pessoa.
MENSAGENS_POR_JANELA = 3
JANELA_DAS_MENSAGENS = timedelta(hours=1)

# Um teste vale por sete dias a contar do pedido (FR-12546). Depois disso, os degraus três e quatro
# voltam a "não verificado", e o recebimento não pode mais ser informado.
VALIDADE_DO_TESTE = timedelta(days=7)

# O dobro do limite de uma verificação da `222`: enviar é uma conversa mais longa do que conectar.
TEMPO_DO_ENVIO = timedelta(seconds=10)

# O histórico é curto de propósito (FR-12557, FR-12559): não é série histórica.
FATOS_DO_HISTORICO = 20
JANELA_DO_HISTORICO = timedelta(days=90)

# A mesma retenção do registro das execuções da `222` (FR-12560).
RETENCAO_DAS_MENSAGENS = timedelta(days=90)
