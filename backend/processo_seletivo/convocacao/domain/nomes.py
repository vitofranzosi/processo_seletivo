"""O vocabulário da convocação e os códigos de recusa, ditos uma vez.

**Por que este módulo existe separado.** O mesmo código de recusa aparece na aplicação, na
interface e no teste que o prende; escrevê-lo três vezes é como um deles fica para trás numa
renomeação. É a forma que `ocupacao/domain/nomes.py` e `classificacao/domain/nomes.py` já usam.

**O que deliberadamente NÃO está aqui: as formas de comunicar.** `PUBLICATION` e
`INDIVIDUAL_MESSAGE` são vocabulário do **conteúdo publicado**, e moram onde o publicado as define
— `publicacoes/domain/vocabulario_da_regra.py`. Duas grafias do mesmo valor em módulos diferentes é
como uma delas fica para trás numa renomeação, e aqui a renomeação seria uma Retificação.

**O vocabulário é verificado por varredura** (`019`, `UX-035` e `UX-039`): esta feature não afirma
contagem de ocupação — o número é da `016` —, não diz *"recebido em"*, *"lido em"* nem *"entregue
em"*, e não diz *"direito à vaga"*. A fronteira vale nos dois sentidos: a `016` continua proibida
de falar de convocação (`UX-034`).
"""

from processo_seletivo.ocupacao.domain import nomes as nomes_da_ocupacao

# --- Espécies de convocação (019, data-model §1) ------------------------------------------------
# **Três, e a terceira não se chama `REGULARIZACAO`.** O mesmo termo para o ato e para o desfecho
# confunde tela e código: convoca-se **para regularizar**, e o que a pessoa faz em seguida é a
# regularização. São momentos distintos, e o nome de cada um os mantém distintos.
VAGA_INICIAL = "VAGA_INICIAL"
SUPLENCIA = "SUPLENCIA"
PARA_REGULARIZAR = "PARA_REGULARIZAR"
ESPECIES_DE_CONVOCACAO = (VAGA_INICIAL, SUPLENCIA, PARA_REGULARIZAR)
#: As que a pessoa recebe como boa notícia (231). Quem é chamado para regularizar teve resultado
#: indeferido, e "parabéns" se leria como aprovação.
ESPECIES_QUE_CELEBRAM = (VAGA_INICIAL, SUPLENCIA)

# --- Espécies de desfecho (019, R-006) ----------------------------------------------------------
# **Sete, e os dois últimos de exclusão são distintos de propósito** (`D-011`). *Não atendimento à
# convocação* e *cancelamento de matrícula por inércia* têm atores, prazos e fundamentos
# diferentes: o segundo depende de atestado de fato externo; o primeiro, do vencimento informado.
# Colapsá-los num só apagaria norma.
ACEITE = "ACEITE"
REGULARIZACAO = "REGULARIZACAO"
INDEFERIMENTO = "INDEFERIMENTO"
DESISTENCIA_EXPRESSA = "DESISTENCIA_EXPRESSA"
NAO_ATENDIMENTO = "NAO_ATENDIMENTO"
INERCIA = "INERCIA"
RECLASSIFICACAO = "RECLASSIFICACAO"
ESPECIES_DE_DESFECHO = (
    ACEITE,
    REGULARIZACAO,
    INDEFERIMENTO,
    DESISTENCIA_EXPRESSA,
    NAO_ATENDIMENTO,
    INERCIA,
    RECLASSIFICACAO,
)

# **O efeito de cada desfecho na porta é declarado, nunca inferido** (`R-006`). Duas linhas incluem
# e cinco excluem — e é a inclusão que impede o número de só descer: sem ela, a suplente que aceita
# nunca entraria na contagem. A reclassificação exclui **e** move na fila; o movimento é da
# `domain/fila.py`, porque a porta só conhece exclusão e inclusão.
EFEITO_POR_DESFECHO = {
    ACEITE: nomes_da_ocupacao.EFEITO_INCLUSAO,
    REGULARIZACAO: nomes_da_ocupacao.EFEITO_INCLUSAO,
    INDEFERIMENTO: nomes_da_ocupacao.EFEITO_EXCLUSAO,
    DESISTENCIA_EXPRESSA: nomes_da_ocupacao.EFEITO_EXCLUSAO,
    NAO_ATENDIMENTO: nomes_da_ocupacao.EFEITO_EXCLUSAO,
    INERCIA: nomes_da_ocupacao.EFEITO_EXCLUSAO,
    RECLASSIFICACAO: nomes_da_ocupacao.EFEITO_EXCLUSAO,
}

# **Até onde o efeito de cada desfecho alcança** (208, FR-11200, FR-11206). Quem não está aqui vale
# só na lista em que foi registrado, que é o caso de seis dos sete: não atender numa lista não diz
# nada sobre a outra. Desistir diz — a pessoa abre mão do curso, e não de um jeito de concorrer.
ALCANCE_POR_DESFECHO = {DESISTENCIA_EXPRESSA: nomes_da_ocupacao.ALCANCE_PERFIL}

# **Que desfecho cabe em que chamada** — e a tabela existe porque nem toda combinação é possível
# juridicamente. O enum sozinho aceitaria `ACEITE` numa convocação para regularizar, incluindo a
# pessoa na contagem de ocupantes sem que Resultado nenhum a habilitasse; e `REGULARIZACAO` numa
# chamada para vaga, produzindo sucessor de um Resultado que não estava indeferido.
#
# **`INERCIA` não cabe na chamada para regularizar**: não há matrícula a cancelar antes de a pessoa
# ter regularizado. **`REGULARIZACAO` não cabe na chamada para vaga**: o que ela sucede é um
# indeferimento, e ali não há um.
DESFECHOS_POR_ESPECIE = {
    VAGA_INICIAL: (
        ACEITE,
        INDEFERIMENTO,
        DESISTENCIA_EXPRESSA,
        NAO_ATENDIMENTO,
        INERCIA,
        RECLASSIFICACAO,
    ),
    SUPLENCIA: (
        ACEITE,
        INDEFERIMENTO,
        DESISTENCIA_EXPRESSA,
        NAO_ATENDIMENTO,
        INERCIA,
        RECLASSIFICACAO,
    ),
    PARA_REGULARIZAR: (
        REGULARIZACAO,
        INDEFERIMENTO,
        DESISTENCIA_EXPRESSA,
        NAO_ATENDIMENTO,
        RECLASSIFICACAO,
    ),
}

#: Os dois desfechos que **incluem** na contagem, e portanto pressupõem que a pessoa passe a ocupar.
DESFECHOS_QUE_INCLUEM = (ACEITE, REGULARIZACAO)

# --- Espécies de atestado de fato externo (019, data-model §3) ----------------------------------
# O sistema **não detém o artefato** e não infere o fato: registra que alguém competente concluiu.
ATESTADO_NAO_ACESSO_AO_AMBIENTE = "NAO_ACESSO_AO_AMBIENTE"
ATESTADO_AUSENCIA_NA_PRIMEIRA_SEMANA = "AUSENCIA_NA_PRIMEIRA_SEMANA"
ATESTADO_NAO_ENTREGA_PRESENCIAL = "NAO_ENTREGA_PRESENCIAL"
ESPECIES_DE_ATESTADO = (
    ATESTADO_NAO_ACESSO_AO_AMBIENTE,
    ATESTADO_AUSENCIA_NA_PRIMEIRA_SEMANA,
    ATESTADO_NAO_ENTREGA_PRESENCIAL,
)

# --- Códigos de recusa (019, contrato §3) -------------------------------------------------------
APURACAO_AUSENTE = "apuracao_ausente"
APURACAO_OBSOLETA = "apuracao_obsoleta"
SEM_DEFICIT = "sem_deficit"
FORA_DA_FAIXA = "fora_da_faixa"
ORDEM_NAO_VIGENTE = "ordem_nao_vigente"
PRECEDENCIA_NA_ORDEM = "precedencia_na_ordem"
SEM_A_VERIFICACAO = "sem_a_verificacao"
CONVOCACAO_VIGENTE_EXISTENTE = "convocacao_vigente_existente"
REABILITADO_A_FRENTE = "reabilitado_a_frente"
VENCIMENTO_ANTERIOR_AO_ENVIO = "vencimento_anterior_ao_envio"
DESFECHO_JA_REGISTRADO = "desfecho_ja_registrado"
ATESTADO_OBRIGATORIO = "atestado_obrigatorio"
RECLASSIFICADO_ANTES_DO_ESGOTAMENTO = "reclassificado_antes_do_esgotamento"
LISTA_ALCANCADA_ESGOTADA = "lista_alcancada_esgotada"
FORMA_DE_COMUNICACAO_NAO_DECLARADA = "forma_de_comunicacao_nao_declarada"
MOTIVO_DA_SUCESSAO_OBRIGATORIO = "motivo_da_sucessao_obrigatorio"

# --- A correção pela tela (120) -----------------------------------------------------------------
# **A correção nomeia o que corrige, e assina o que mostrou** (`D-003` e `D-010` da `120`). Pela
# tela, o comando de hoje corrigiria a convocação em aberto *no instante do ato*: um formulário
# aberto antes de outra pessoa corrigir a chamada corrigiria a sucessora, e um aberto antes de um
# desfecho praticaria chamada nova, com o motivo ignorado. Os dois casos têm recusa própria, e a
# prévia que mudou no intervalo — apuração seguinte, Retificação, espécie — também.
MOTIVO_DA_CORRECAO_OBRIGATORIO = "motivo_da_correcao_obrigatorio"
VENCIMENTO_DA_CORRECAO_OBRIGATORIO = "vencimento_da_correcao_obrigatorio"
CORRECAO_SEM_VENCIMENTO = "correcao_sem_vencimento"
CONVOCACAO_CORRIGIDA_SUCEDIDA = "convocacao_corrigida_sucedida"
CONVOCACAO_CORRIGIDA_COM_DESFECHO = "convocacao_corrigida_com_desfecho"
PREVIA_DA_CORRECAO_SUPERADA = "previa_da_correcao_superada"

# **Este não é reescrito aqui, e a diferença é a que importa**: quem recusa é `ocupacao.apurar`,
# e a grafia mora com quem a levanta. Reescrevê-la produziria duas cadeias de caracteres iguais
# hoje e divergentes depois.
EMPATE_NA_FRONTEIRA_DO_ALVO = nomes_da_ocupacao.EMPATE_NA_FRONTEIRA_DO_ALVO

# **Reexportado pela mesma razão**: "declare o fundamento deste ato" é a mesma recusa, e a `019` a
# levanta nos mesmos termos que a porta da `016`. Duas constantes com o mesmo valor divergiriam na
# primeira renomeação, e a tela exibiria um código que a aplicação já não emite.
FUNDAMENTO_OBRIGATORIO = nomes_da_ocupacao.FUNDAMENTO_OBRIGATORIO

# Espécie fora das três declaráveis. Não está no contrato porque não é regra do certame: é forma de
# entrada, e a tela nunca a produz — só um cliente escrevendo à mão chega aqui.
ESPECIE_DE_CONVOCACAO_INVALIDA = "especie_de_convocacao_invalida"
ESPECIE_DE_DESFECHO_INVALIDA = "especie_de_desfecho_invalida"
ESPECIE_DE_ATESTADO_INVALIDA = "especie_de_atestado_invalida"

# **Duas recusas do atestado, e as duas são sobre o que ele precisa dizer para atestar alguma
# coisa.** Sem a conclusão ele não conclui nada; sem a referência do prazo ele diz "não apareceu"
# sem dizer até quando a pessoa deveria ter aparecido — e é contra esse prazo que a inércia se mede.
CONCLUSAO_OBRIGATORIA = "conclusao_obrigatoria"
REFERENCIA_DO_PRAZO_OBRIGATORIA = "referencia_do_prazo_obrigatoria"

# **A publicação precisa dizer onde publicou.** O sistema não publica no site do certame, e gravar
# a emissão sem a referência iniciaria o prazo de uma convocação que ninguém viu (`FR-288`).
REFERENCIA_DA_PUBLICACAO_OBRIGATORIA = "referencia_da_publicacao_obrigatoria"

# **A emissão que reservou a chave e não chegou a registrar o desfecho.** Ou está em curso noutra
# requisição, ou saiu e a gravação falhou depois dela — e as duas hipóteses têm a mesma aparência.
# Reenviar por conta própria entregaria a mesma convocação duas vezes; o desfecho honesto é dizer
# que o estado é indeterminado e pedir reconciliação.
EMISSAO_EM_ESTADO_INDETERMINADO = "emissao_em_estado_indeterminado"

# **Duas recusas que o contrato não lista, e são consequência da sucessão.** Corrigida a convocação,
# é a sucessora que vale: gravar o desfecho na anterior o deixaria invisível para a leitura do
# recorte, que só olha as vigentes, e a pessoa apareceria como não tendo respondido. E a
# regularização sem Resultado sucessor seria inclusão na contagem sem habilitação que a sustente.
CONVOCACAO_SUCEDIDA = "convocacao_sucedida"

# **Três recusas sobre *qual* desfecho cabe, e não sobre a forma dele.** O enum diz que a espécie
# existe; estas dizem que ela não cabe **nesta** chamada, **agora**, ou **para esta pessoa**. Sem
# elas o comando aceitaria transições juridicamente impossíveis, e o registro delas é append-only.
DESFECHO_INCOMPATIVEL_COM_A_CHAMADA = "desfecho_incompativel_com_a_chamada"
NAO_ATENDIMENTO_ANTES_DO_VENCIMENTO = "nao_atendimento_antes_do_vencimento"
INERCIA_SEM_OCUPACAO = "inercia_sem_ocupacao"
# **Não atendimento é não ter respondido** (211, FR-11520, FR-11522, FR-11530). A quem enviou algo,
# o desfecho que descreve a falta é o indeferimento, com o fundamento; onde o GPS nada exigiu, quem
# registra declara que olhou os outros canais.
NAO_ATENDIMENTO_COM_RESPOSTA = "nao_atendimento_com_resposta"
DECLARACAO_DOS_OUTROS_CANAIS = "declaracao_dos_outros_canais"
REQUERIMENTO_NAO_ENVIADO = "requerimento_nao_enviado"
MOTIVO_DA_SUCESSAO_DO_DESFECHO_OBRIGATORIO = "motivo_da_sucessao_do_desfecho_obrigatorio"
REGULARIZACAO_EXIGE_SUCESSOR = "regularizacao_exige_sucessor"

# --- A desistência que alcança o Perfil (208) ---------------------------------------------------
DESISTENCIA_NO_PERFIL = "desistencia_no_perfil"
DESISTENCIA_NAO_SE_SUCEDE = "desistencia_nao_se_sucede"
CIENCIA_DO_ACEITE_OBRIGATORIA = "ciencia_do_aceite_obrigatoria"
CIENCIA_DA_PASSAGEM_OBRIGATORIA = "ciencia_da_passagem_obrigatoria"

# --- Uma vaga por pessoa no curso (223) ---------------------------------------------------------
# O primeiro nasceu na chamada feita fora do sistema (184), e passou a valer para toda chamada.
CHAMADA_EM_OUTRO_RECORTE = "chamada_em_outro_recorte"
ACEITE_EM_OUTRA_LISTA = "aceite_em_outra_lista"

# --- A revisão do não atendimento (212) ---------------------------------------------------------
REVISAO_SO_DO_NAO_ATENDIMENTO = "revisao_so_do_nao_atendimento"
NAO_ATENDIMENTO_JA_REVISTO = "nao_atendimento_ja_revisto"
NAO_ATENDIMENTO_SUPERADO = "nao_atendimento_superado"
CIENCIA_DA_VAGA_OBRIGATORIA = "ciencia_da_vaga_obrigatoria"

# --- A renúncia da própria pessoa (208) ---------------------------------------------------------
RENUNCIA_NAO_ADMITIDA = "renuncia_nao_admitida"
RENUNCIA_SITUACAO_MUDOU = "renuncia_situacao_mudou"
RENUNCIA_AGUARDANDO_REGISTRO = "renuncia_aguardando_registro"
RENUNCIA_CONFIRMADA = "renuncia_confirmada"
RENUNCIA_JA_REGISTRADA = "renuncia_ja_registrada"
RENUNCIA_SEM_EFEITO = "renuncia_sem_efeito"
HIPOTESE_INVALIDA = "hipotese_invalida"
MOTIVO_OBRIGATORIO = "motivo_obrigatorio"

# --- Guarda de implantação, e não de domínio (019, contrato §3) ---------------------------------
# **Separada de propósito.** Não é regra do certame: é recusa de subir com duas normas
# contraditórias vigentes no mesmo repositório. A `FR-084` da `010` diz que o sistema envia mensagem
# em exatamente duas situações e que acrescentar uma terceira exige revisar a regra — e a convocação
# é a terceira. Enquanto a revisão não estiver escrita, mensagem individual não existe.
ENVIO_SEM_REVISAO_DA_010 = "envio_sem_revisao_da_010"

# --- Estado de leitura derivado (019, R-009) ----------------------------------------------------
# **Derivado, e não coluna**, pela mesma razão que a `016` calcula obsolescência em vez de
# guardá-la:
# coluna exigiria `UPDATE` em tabela append-only. Sem este estado, falha de infraestrutura fica
# indistinguível de silêncio da pessoa — e o desfecho que decorre disso é perda de vaga.
CONVOCADO_PRAZO_NAO_INICIADO = "CONVOCADO_PRAZO_NAO_INICIADO"
CONVOCADO_PRAZO_EM_CURSO = "CONVOCADO_PRAZO_EM_CURSO"
CONVOCADO_VENCIMENTO_DECORRIDO = "CONVOCADO_VENCIMENTO_DECORRIDO"
DESFECHADO = "DESFECHADO"

# --- Os gestos da `050` -------------------------------------------------------------------------
# **A confirmação carrega a assinatura do que a prévia declarou**, e o comando a recalcula sob a
# trava (`D-007` da `050`). Divergindo, nada é gravado: um ato que alcança N pessoas não pode
# alcançar outras N que ninguém viu — é o contrapeso da `DP-17`.
ALCANCE_MUDOU = "alcance_mudou"

# **A espécie é consequência da posição, e não escolha** (`D-004` e `D-008` da `050`). Até a `050`,
# o formulário deixava chamar um suplente *"para vaga inicial"*, e o ato append-only guardava um
# fato falso. A recusa alcança a API e o formulário forjado; a tela deixou de perguntar.
ESPECIE_DIVERGENTE_DA_POSICAO = "especie_divergente_da_posicao"

# **Gesto sem ninguém no alcance é recusado, e não um ato vazio.** A tela não oferece o botão nesse
# caso; quem chega aqui chegou por formulário velho, e gravar "zero convocados" num ato seria
# afirmar uma chamada que não houve.
NENHUM_TITULAR_A_CONVOCAR = "nenhum_titular_a_convocar"
NENHUMA_CONVOCACAO_VENCIDA = "nenhuma_convocacao_vencida"
#: As do aceite em lote (251): a escolha vazia, e a de quem ainda está no prazo sem a opção.
NENHUMA_VAGA_ESCOLHIDA = "nenhuma_vaga_escolhida"
INCLUSAO_DE_QUEM_ESTA_NO_PRAZO = "inclusao_de_quem_esta_no_prazo"
NENHUMA_COMUNICACAO_PENDENTE = "nenhuma_comunicacao_pendente"

# Comunicar uma chamada que já teve desfecho diria "você foi convocada" a quem já respondeu.
CONVOCACAO_DESFECHADA = "convocacao_desfechada"

# A publicação do GPS que convocou é o ato, e o prazo corre dela: outro registro a trocaria.
CONVOCACAO_PUBLICADA_NO_GPS = "convocacao_publicada_no_gps"

# --- O que houve com o aviso por e-mail da convocação publicada (214, FR-11848) ------------------
# Gravado com a comunicação: a ausência do aviso não diz por quê, e há três ausências legítimas.
AVISO_CRIADO = "CRIADO"
AVISO_FALHOU = "FALHOU"
AVISO_DISPENSADO = "DISPENSADO"
AVISO_DESLIGADO = "DESLIGADO"
SITUACOES_DO_AVISO = (AVISO_CRIADO, AVISO_FALHOU, AVISO_DISPENSADO, AVISO_DESLIGADO)

# **Por que a apuração seguinte não saiu junto com o desfecho** (`D-005` da `050`). Não são recusas:
# o desfecho está gravado, e o que se diz é por que o número novo continua sendo ato da ocupação.
OUTRA_CAUSA_DE_OBSOLESCENCIA = "outra_causa_de_obsolescencia"
MOVERIA_VAGA = "moveria_vaga"
# O desfecho que devolveria a pessoa à lista cuja vaga já foi destinada à ampla (155).
VAGA_JA_DESTINADA = "vaga_ja_destinada"

# --- Documentos e conferência na convocação (115) -----------------------------------------------
# **Os resultados da conferência são três, e nenhum é estado da convocação** (115, D-004). O estado
# do item e o da convocação são derivados das apresentações e das conferências, e a única
# consequência da conferência é a guarda dos desfechos que incluem (FR-3592).
CONFORME = "CONFORME"
PENDENTE = "PENDENTE"
NAO_SE_APLICA_NA_CONFERENCIA = "NAO_SE_APLICA"
RESULTADOS_DA_CONFERENCIA = (CONFORME, PENDENTE, NAO_SE_APLICA_NA_CONFERENCIA)

# O estado do item, derivado (FR-3590).
ITEM_A_APRESENTAR = "A_APRESENTAR"
ITEM_RECEBIDO = "RECEBIDO"
ITEM_PENDENTE = "PENDENTE"
ITEM_COMPLEMENTADO = "COMPLEMENTADO"
ITEM_CONFORME = "CONFORME"
ITEM_NAO_SE_APLICA = "NAO_SE_APLICA"

# O estado documental da convocação, derivado (FR-3591), na ordem da precedência.
DOCUMENTOS_DECIDIDA = "DECIDIDA"
DOCUMENTOS_SEM_EXIGENCIA = "SEM_EXIGENCIA"
DOCUMENTOS_PARA_CONFERIR = "PARA_CONFERIR"
DOCUMENTOS_COM_PENDENCIA = "COM_PENDENCIA"
DOCUMENTOS_AGUARDANDO = "AGUARDANDO_DOCUMENTACAO"
DOCUMENTOS_PRONTA = "PRONTA_PARA_DECIDIR"
# Os documentos são apresentados fora do portal, e o sistema não os acompanha (217, FR-12057).
DOCUMENTOS_FORA_DO_PORTAL = "FORA_DO_PORTAL"

# Recusas.
DOCUMENTOS_NAO_CONFERIDOS = "documentos_nao_conferidos"
DOCUMENTO_NAO_E_ENVIADO_PELO_PORTAL = "documento_nao_e_enviado_pelo_portal"
RECEBIMENTO_FORA_DA_ENTREGA_PESSOAL = "recebimento_fora_da_entrega_pessoal"
NADA_A_RECEBER = "recebimento_sem_documento"
# A lista da chamada não tem o que a versão dela pede à pessoa — defeito do registro, e não
# pendência de quem foi convocado.
LISTA_DA_CONVOCACAO_INCOMPLETA = "lista_da_convocacao_incompleta"
PRAZO_DA_CONVOCACAO_DECORRIDO = "prazo_da_convocacao_decorrido"
CHAMADA_FECHADA = "chamada_fechada"
VERSAO_SUPERADA = "versao_superada"
CONFORME_SEM_ABERTURA = "conforme_sem_abertura"
CONFORME_SEM_APRESENTACAO = "conforme_sem_apresentacao"
MOTIVO_DA_CONFERENCIA_OBRIGATORIO = "motivo_da_conferencia_obrigatorio"
MOTIVO_DA_SUBSTITUICAO_OBRIGATORIO = "motivo_da_substituicao_obrigatorio"
# A inaplicabilidade com fundamento publicado (131): o "não se aplica" só no obrigatório que o
# Edital publicou com condição, sobre o arquivo aberto, e o motivo com alguma palavra.
NAO_SE_APLICA_SEM_CONDICAO = "nao_se_aplica_sem_condicao"
NAO_SE_APLICA_SEM_ABERTURA = "nao_se_aplica_sem_abertura"
MOTIVO_SEM_CONTEUDO = "motivo_sem_conteudo"
# A ciência de quem desfecha sobre as inaplicabilidades (131, FR-4468).
CIENCIA_DAS_INAPLICABILIDADES = "ciencia_das_inaplicabilidades"
INAPLICABILIDADES_MUDARAM = "inaplicabilidades_mudaram"
# A ciência de quem indefere com o prazo em curso (152, FR-5805, D-003). **O comando a confere, e
# não só a tela**: um formulário antigo, ou outra tela que um dia registre desfecho, não pode
# pular a marca — a regra afeta desfecho, e validação de interface não é fronteira.
CIENCIA_DO_PRAZO_EM_CURSO = "ciencia_do_prazo_em_curso"
RESULTADO_DA_CONFERENCIA_INVALIDO = "resultado_da_conferencia_invalido"
DOCUMENTO_JA_RECEBIDO = "documento_ja_recebido"
DOCUMENTO_JA_CONFERIDO = "documento_ja_conferido"
