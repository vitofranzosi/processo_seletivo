"""O vocabulário da ocupação e os códigos de recusa, ditos uma vez.

**Por que este módulo existe separado.** O mesmo código de recusa aparece na aplicação, na
interface e no teste que o prende; escrevê-lo três vezes é como um deles fica para trás numa
renomeação. É a forma que `classificacao/domain/nomes.py` já usa.

**O vocabulário é verificado por varredura** (`016`, `UX-034`): termo de convocação, aceite ou
matrícula não pode aparecer em tela, ato ou mensagem desta feature, porque esses fatos não existem
antes da `019`. Os nomes abaixo são o que sobra depois dessa proibição.
"""

# --- Espécies de gatilho da reversão (016, D-007) -----------------------------------------------
# Os dois Editais da amostra escrevem a reversão de modo diferente: o 28/2026 (4.3) reverte
# "havendo ausência de candidatos aprovados", e o 57/2026 (4.3) "na hipótese do não preenchimento
# total". São gatilhos distintos, e o Edital declara qual usa — inferir seria decidir no código uma
# divergência de norma.
REVERSAO_POR_ESGOTAMENTO = "ON_EXHAUSTION"
REVERSAO_POR_SALDO = "ON_BALANCE"
ESPECIES_DE_REVERSAO = (REVERSAO_POR_ESGOTAMENTO, REVERSAO_POR_SALDO)

# --- Espécie de movimento de vaga ---------------------------------------------------------------
# **Uma só, e a ausência da segunda é o achado.** A reversão move quantidade da cota para a linha
# geral. A concorrência concomitante do item 8.9 do 28/2026 **não** é movimento: ela não transfere
# quantidade nenhuma — o autodeclarado que ocupa pela ampla simplesmente não é computado no
# preenchimento da reservada, que continua com as vagas que publicou. Modelá-la como transferência
# produzia 1 e 2 efetivas onde o Edital manda 2 e 1, e o erro era de leitura, não de conta.
#
# A exclusão mora no cálculo, em `apuracao.apurar`, e não aqui (016, FR-252).
MOVIMENTO_REVERSAO = "REVERSAO_DE_COTA"
# **A segunda espécie é o ato contrário, e não um sentido novo** (155, R-005). Desfazer a destinação
# grava outro movimento, com a mesma quantidade e o sentido invertido, citando o que desfaz: nada se
# apaga, e a apuração o lê como lê qualquer movimento — recebida ou cedida, pelo destino.
MOVIMENTO_DESFAZIMENTO = "DESFAZIMENTO_DA_REVERSAO"
ESPECIES_DE_MOVIMENTO = (MOVIMENTO_REVERSAO, MOVIMENTO_DESFAZIMENTO)

# --- A vaga não preenchida (155, R-002) ---------------------------------------------------------
# **Não é acréscimo negativo.** Reduzir as efetivas diria que a vaga deixou de existir; ela existe,
# e ninguém a preencheu. A declaração sai do "a ocupar" e não mexe nas efetivas. O desfazimento é o
# ato contrário, na mesma tabela, citando a declaração — a forma da vaga acrescida.
NAO_PREENCHIDA_DECLARACAO = "DECLARACAO"
NAO_PREENCHIDA_DESFAZIMENTO = "DESFAZIMENTO"
ESPECIES_DE_NAO_PREENCHIDA = (NAO_PREENCHIDA_DECLARACAO, NAO_PREENCHIDA_DESFAZIMENTO)

# --- A vaga acrescida depois da publicação (097, `T-001`) -----------------------------------------
# **Não é movimento, e a diferença é de onde a quantidade vem.** O movimento leva vaga de um recorte
# a outro do mesmo Perfil, e nasce com a apuração que o determina. A vaga acrescida chega **de fora
# do Edital** — no TMD, a matrícula que não se efetivou no Edital regular — e precede a apuração que
# a lê. As duas espécies são da mesma tabela: o desfazimento é o ato contrário, com motivo, e cita o
# acréscimo que desfaz. Nada se apaga: o erro se corrige por outro ato (`FR-2460`).
ACRESCIMO = "ACRESCIMO"
DESFAZIMENTO = "DESFAZIMENTO"
ESPECIES_DE_ACRESCIMO = (ACRESCIMO, DESFAZIMENTO)

# --- Estado de um recorte na leitura (016, contrato) --------------------------------------------
# **Quatro valores, e dois deles não são erro.** `NAO_APURADO` é recorte sem apuração emitida;
# `SEM_QUADRO` é Edital publicado antes do degrau 12, que não tem quadro. Colapsar os dois em
# "0 vagas" é exatamente o que a `UX-032` proíbe.
VIGENTE = "CURRENT"
OBSOLETO = "OBSOLETE"
NAO_APURADO = "NOT_APPRAISED"
SEM_QUADRO = "NO_VACANCY_TABLE"

# --- Recusas da emissão -------------------------------------------------------------------------
ORDEM_NAO_VIGENTE = "ordem_nao_vigente"
SEM_QUADRO_PUBLICADO = "sem_quadro_publicado"
RECORTE_SEM_LINHA = "recorte_sem_linha"
MOTIVO_DA_SUCESSAO_OBRIGATORIO = "motivo_da_sucessao_obrigatorio"
DEFICIT_ZERO = "deficit_zero"
APURACAO_OBSOLETA = "apuracao_obsoleta"

# --- Causas de obsolescência (016, FR-263) ------------------------------------------------------
# **Quatro, e a quarta é o que dispensa orquestração.** Movimento posterior à apuração vigente
# torna o recorte obsoleto, e quem quiser o número novo emite — em vez de a reversão ter de
# disparar, em cascata, a emissão do destino.
CAUSA_ORDEM_SUCEDIDA = "ordem_sucedida"
CAUSA_CORTE_OBSOLETO = "corte_obsoleto"
CAUSA_QUADRO_RETIFICADO = "quadro_retificado"
CAUSA_MOVIMENTO_POSTERIOR = "movimento_posterior"
# **A quinta, e ela chegou com a `019`.** Desfecho de convocação muda o conjunto de ocupantes do
# recorte, e nenhuma apuração é reescrita por causa disso: a apuração vigente passa a aparecer
# obsoleta, com a causa dita, e o número novo sai na emissão seguinte (`D-006`). É o mesmo desenho
# da quarta — obsolescência em vez de orquestração.
CAUSA_EFEITO_POSTERIOR = "efeito_posterior"
# **A sexta, e ela chegou com a `097`.** Vaga acrescida ou desfeita depois da apuração muda as
# efetivas do recorte — o mesmo desenho das duas anteriores: obsolescência em vez de orquestração.
CAUSA_ACRESCIMO_POSTERIOR = "acrescimo_posterior"
# **A sétima, e ela chegou com a `155`.** Vaga declarada não preenchida, ou o desfazimento dessa
# declaração, depois da apuração muda o "a ocupar" do recorte. O desenho das três anteriores:
# obsolescência em vez de orquestração.
CAUSA_DECLARACAO_POSTERIOR = "declaracao_posterior"
#: A banca indeferiu, ou a ausência eliminou, alguém que a apuração contava (164, FR-7014).
CAUSA_RESULTADO_POSTERIOR = "resultado_posterior"

# --- Espécies de efeito de ocupação (019, R-003) ------------------------------------------------
# **A porta por onde a `019` mexe na contagem, e ela mora aqui porque a tabela mora aqui.** A `016`
# não sabe o que é convocação: sabe que uma inscrição foi excluída do conjunto de ocupantes ou
# incluída nele, com fundamento e proveniência. Quem dá sentido ao fundamento é quem o escreveu.
#
# **Duas, e a segunda é o que impede o número de só descer.** Sem a inclusão, quatro dos sete
# desfechos da `019` reduzem a contagem e nenhum a recompõe — a suplente que aceita nunca entraria.
EFEITO_EXCLUSAO = "EXCLUSAO"
EFEITO_INCLUSAO = "INCLUSAO"
# **A negação, e não o efeito contrário** (212, D-003): o ato que originou um efeito foi tornado sem
# efeito. Gravar a inclusão no lugar contaria o suplente que nunca aceitou; negar devolve cada um ao
# que era.
EFEITO_NEGACAO = "NEGACAO"
ESPECIES_DE_EFEITO = (EFEITO_EXCLUSAO, EFEITO_INCLUSAO, EFEITO_NEGACAO)

# --- Até onde o efeito alcança (208, D-002) -----------------------------------------------------
# **`RECORTE` é o de sempre, e o de toda linha gravada antes da `208`**: o efeito vale na lista em
# que foi registrado. `PERFIL` vale em todas as listas e em todos os marcos do mesmo Perfil, e só a
# exclusão o admite. Quem decide quando usar cada um é quem escreve o efeito.
ALCANCE_RECORTE = "RECORTE"
ALCANCE_PERFIL = "PERFIL"
ALCANCES_DE_EFEITO = (ALCANCE_RECORTE, ALCANCE_PERFIL)

# --- Recusa da determinação de titulares (019, R-002) -------------------------------------------
# A `014` trata o empate na última posição **da faixa** (`alvo + excedente`), e o Edital declara
# `tieOutcome` para ela. Titular inicial é contado até o **alvo**, que é outra fronteira, e para
# essa a norma publicada não diz nada. Incluir todos os empatados faria `ocupadas > efetivas` e a
# constraint recusaria o ato; escolher por ordem de chegada inventaria desempate. Recusar é o que a
# `014` já faz quando o Edital publicou alvo estrito e o empate cruza a faixa.
EMPATE_NA_FRONTEIRA_DO_ALVO = "empate_na_fronteira_do_alvo"

# --- Recusas da porta de efeitos (019, R-003) ---------------------------------------------------
# Aqui, e não como literal em `application/efeitos.py`, pela razão que o topo deste módulo escreve:
# o mesmo código aparece na aplicação, na tela e no teste que o prende, e escrevê-lo três vezes é
# como um deles fica para trás numa renomeação.
ESPECIE_DE_EFEITO_INVALIDA = "especie_de_efeito_invalida"
FUNDAMENTO_OBRIGATORIO = "fundamento_obrigatorio"
PROVENIENCIA_OBRIGATORIA = "proveniencia_obrigatoria"

# --- Recusas dos atos da vaga acrescida (097, contrato `atos.md`) -------------------------------
# A ordem em que o ato as confere é a do contrato: a mais específica primeiro, e as do recorte —
# ordem vigente e linha no quadro — com os mesmos códigos que a emissão da apuração já usa.
QUANTIDADE_INVALIDA = "quantidade_invalida"
ORIGEM_OBRIGATORIA = "origem_obrigatoria"
MOTIVO_OBRIGATORIO = "motivo_obrigatorio"
ACRESCIMO_SEM_CADASTRO_DE_RESERVA = "acrescimo_sem_cadastro_de_reserva"
ACRESCIMO_FORA_DA_LINHA_GERAL = "acrescimo_fora_da_linha_geral"
LEITURA_DO_RECORTE_MUDOU = "leitura_do_recorte_mudou"
ACRESCIMO_INEXISTENTE = "acrescimo_inexistente"
DESFAZIMENTO_ALEM_DO_ACRESCIMO = "desfazimento_alem_do_acrescimo"
DESFAZIMENTO_COM_PESSOAS_CHAMADAS = "desfazimento_com_pessoas_chamadas"
OUTRA_CAUSA_DE_OBSOLESCENCIA = "outra_causa_de_obsolescencia"

# --- Recusas da destinação e da vaga não preenchida (155, contrato `comandos-e-telas.md`) -------
# Os códigos ficam aqui pela razão do topo deste módulo: a aplicação, a tela e o teste os leem.
SEM_REVERSAO_DECLARADA = "sem_reversao_declarada"
REVERSAO_POR_SALDO_AGUARDA_DECISAO = "reversao_por_saldo_aguarda_decisao"
AINDA_HA_QUEM_OCUPAR = "ainda_ha_quem_ocupar"
DESTINACAO_IMPEDIDA = "destinacao_impedida"
SEM_SALDO_A_DESTINAR = "sem_saldo_a_destinar"
DESTINACAO_COM_CHAMADA_DEPENDENTE = "destinacao_com_chamada_dependente"
# Onde o Edital declara a reversão, a vaga não é declarada não preenchida (FR-6327).
O_EDITAL_MANDA_DESTINAR = "o_edital_manda_destinar"
# Os desfazimentos (155, R-005): o ato que já foi desfeito, o que não existe neste Edital, e a vaga
# destinada que a ampla declarou não preenchida depois de recebê-la — desfazer a destinação ali
# faria a apuração seguinte passar das vagas.
ATO_JA_DESFEITO = "ato_ja_desfeito"
ATO_INEXISTENTE = "ato_inexistente"
DESTINACAO_COM_DECLARACAO_DEPENDENTE = "destinacao_com_declaracao_dependente"
# **A conta que o banco recusaria, dita pelo nome** (155, R-002): `ocupadas + nao_preenchidas`
# acima das efetivas. A emissão e a declaração a recusam antes de chegar à constraint.
NAO_PREENCHIDAS_ALEM_DAS_VAGAS = "nao_preenchidas_alem_das_vagas"
# A lista cedeu à ampla mais do que o quadro retificado lhe deixa.
CEDIDAS_ALEM_DAS_VAGAS = "cedidas_alem_das_vagas"
# Alguém voltou à lista depois de a vaga dela ir à ampla: só a apuração desta lista espera.
VOLTA_SEM_VAGA_NA_COTA = "volta_sem_vaga_na_cota"

# A reversão que cederia a vaga reservada com gente da faixa à espera da verificação (FR-12768).
CESSAO_ANTES_DA_VERIFICACAO = "cessao_antes_da_verificacao"
# A mesma cessão com qualquer outra pendência que ainda possa mudar quem ocupa a vaga (265).
CESSAO_COM_PENDENCIA = "cessao_com_pendencia"

# --- A sequência de convocação e o acréscimo do Perfil (184) -----------------------------------
# As regras de fim da sequência (FR-8603): o que acontece quando as posições acabam. Declaradas, e
# nunca escolhidas pelo sistema — o 140/2025 só diz o que faz porque a resposta institucional disse.
RECOMECA = "RECOMECA"
ENCERRA = "ENCERRA"
REGRAS_DE_FIM = (RECOMECA, ENCERRA)
# **A linha geral numa grafia só** (FR-8601): a posição que nomeia a ampla guarda o texto vazio, e
# o recorte dela é o nulo, como em toda a ocupação.
LINHA_GERAL = ""
# O token que a transcrição aceita para a linha geral, além do código da Modalidade apontada como
# ampla (research, T-011).
TOKEN_DA_AMPLA = "AMPLA"

SEQUENCIA_SEM_MODALIDADE = "sequencia_sem_modalidade"
SEQUENCIA_VAZIA = "sequencia_vazia"
POSICAO_FORA_DO_QUADRO = "posicao_fora_do_quadro"
REGRA_DE_FIM_OBRIGATORIA = "regra_de_fim_obrigatoria"
REVERSAO_INVALIDA = "reversao_invalida"
REVERSAO_JA_PUBLICADA = "reversao_ja_publicada"
SEQUENCIA_VIGENTE_EXISTENTE = "sequencia_vigente_existente"
SEQUENCIA_SUBSTITUIDA = "sequencia_substituida"
SUBSTITUICAO_ALTERA_CONSUMIDAS = "substituicao_altera_consumidas"
SEQUENCIA_AUSENTE = "sequencia_ausente"
SEQUENCIA_ESGOTADA = "sequencia_esgotada"
# **A D-007 pendente, dita pelo nome** (FR-8632): o ato faria titular de um recorte quem já tem
# chamada noutro, e a regra que decide o que prevalece não foi declarada.
PREVALENCIA_PENDENTE = "prevalencia_pendente"
HISTORIA_EXTERNA_PENDENTE = "historia_externa_pendente"
HISTORIA_JA_REGISTRADA = "historia_ja_registrada"
HISTORIA_SEM_DECLARACAO = "historia_sem_declaracao"
FATO_NO_FUTURO = "fato_no_futuro"
LOTE_INEXISTENTE = "lote_inexistente"
ACRESCIMO_DO_PERFIL = "acrescimo_do_perfil"
SEQUENCIA_PUBLICADA = "sequencia_publicada"
