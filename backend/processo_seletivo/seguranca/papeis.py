"""Política de privilégios dos papéis PostgreSQL (FR-019 da 003).

O projeto separa quem migra de quem executa: o papel de migração cria e altera esquema; o de
runtime, que é o da aplicação em serviço, só faz o que a operação normal exige. Sobre os registros
append-only ele recebe `SELECT` e `INSERT` e nada mais — nem `UPDATE`, nem `DELETE`.

Isso é a segunda camada da imutabilidade, independente das triggers. A trigger recusa a mutação
mesmo de quem tem privilégio; o privilégio ausente recusa antes, mesmo que a trigger seja removida.
Nenhuma das duas depende da aplicação se comportar.

**A ordem de implantação é: provisionar, migrar, provisionar de novo.** Papel e privilégio default
existem antes de qualquer tabela; privilégio de tabela só pode ser concedido depois que ela existe.
Por isso todo comando que toca tabela é condicional à existência dela — a primeira execução, em
banco vazio, é um no-op silencioso em vez de um erro — e a segunda, depois das migrations, é a que
tranca de fato. O comando informa quantas tabelas protegeu, para que a etapa esquecida apareça no
momento em que é esquecida, e não numa auditoria meses depois.

Este módulo é a **única** fonte da política: o comando `provisionar_papeis` a aplica e os testes de
conformidade a verificam. Uma cópia nos testes verificaria a si mesma.
"""

# Tabelas cujo conteúdo é histórico normativo ou trilha de auditoria: nascem e não mudam mais.
# `Retificacao` e `AlteracaoNormativa` ficam de fora de propósito — mudam legitimamente enquanto o
# ato está em curso, e a imutabilidade delas é condicional ao estado final, o que só a trigger
# consegue expressar. Pela mesma razão ficam de fora a Inscrição enviada e os documentos dela, a
# Avaliação concluída e a Homologação (A-03): têm gatilho condicional e nenhuma restrição de
# privilégio, porque o rascunho, a reabertura e a revogação são escritas legítimas.
#
# `identidade_candidateidentity` e `identidade_candidateemail` não têm nem uma camada nem outra, e
# é decisão, não esquecimento: a retomada da `010` apaga a identidade vazia, e trocar ou remover
# credencial é operação do candidato (FR-018, FR-019 da 010). Credencial é como se entra, não o que
# se enviou — o endereço do ato é `Inscricao.email`, coberto pelo gatilho da Inscrição. Proteção
# adicional ali espera a política de retenção (B-2) e a correção institucional de CPF
# (`doc/parecer-a03-imutabilidade-2026-11-01.md`).
TABELAS_APPEND_ONLY = (
    "auditoria_registroauditoria",
    # O caso de CPF coincidente (182): solicitações, evidências e decisões preservam o que foi
    # recebido e decidido. O caso operacional e a regra de rascunho ficam fora porque mudam
    # legitimamente; estes nove atos nascem e não mudam, inclusive quando uma revisão os sucede.
    "coincidencias_solicitacaodeevidencia",
    "coincidencias_evidenciadeidentificacao",
    "coincidencias_consultacadastral",
    "coincidencias_manifestacaodocaso",
    "coincidencias_decisaodecpfcoincidente",
    "coincidencias_conclusaodaidentidade",
    "coincidencias_efeitodainscricao",
    "coincidencias_evidenciaconsideradanadecisao",
    "coincidencias_eliminacaodeevidencia",
    # A conclusão preservada da `012`: o que uma pessoa havia concluído antes de cada reabertura.
    # É histórico pela mesma razão que os demais — nasce e não muda —, e a garantia precisa valer
    # também para quem chegue por fora da aplicação (FR-094).
    "avaliacoes_conclusaoavaliacao",
    "processos_atoadministrativo",
    # O Resultado da Etapa da `013`: a consequência registrada de um ato da presidência. Histórico
    # pela mesma razão dos demais, e com um agravante próprio — ele é a origem do que a
    # classificação e o recurso vão ler depois (013, FR-029).
    "resultados_resultadoetapa",
    # O valor que a inscrição congelou (015, D-2): nasce na submissão e não muda mais, porque a
    # classificação histórica depende de ele ser o do momento da inscrição.
    "inscricoes_valordefato",
    # O ato da titular que cancela a inscrição enviada (190, FR-9205): o gatilho da Inscrição só
    # admite a transição para `CANCELADA` se ele existir, e ele não muda depois.
    "inscricoes_cancelamentodainscricao",
    # A suspensão e a retomada das inscrições (194, FR-9683): o ato que para o recebimento e o que
    # o devolve. Uma suspensão "corrigida" no lugar mudaria, sem rastro, o instante em que um envio
    # foi recusado.
    "inscricoes_suspensaodasinscricoes",
    "inscricoes_retomadadasinscricoes",
    # O ato da classificação e as posições que constituem seu snapshot (015): a sucessão cria
    # outra linha, e nem o cabeçalho nem uma posição emitida podem ser reinterpretados depois.
    "classificacao_atodeordenacao",
    "classificacao_posicaonaordem",
    # O corte da `014` e os seus itens: a faixa emitida decide quem prossegue no certame, e é o ato
    # mais contestável que o sistema produz. Append-only pela razão das demais — nasce e não muda —,
    # com um agravante próprio: sucessão e continuação já criam linha nova, de modo que nenhuma
    # alteração de linha existente é sequer legítima (014, FR-223).
    "classificacao_corte",
    "classificacao_itemdocorte",
    # A apuração de ocupação da `016` e o movimento de vaga: quantas vagas cada recorte tem e a
    # quantidade que muda de recorte. Append-only pela razão das demais — nascem e não mudam —, com
    # um agravante próprio: a apuração é o número que alguém vai contestar, e a sucessão já cria
    # linha nova, de modo que nenhuma alteração de linha existente é sequer legítima (016, FR-260).
    "ocupacao_apuracaodeocupacao",
    "ocupacao_movimentodevaga",
    # A divulgação do resultado (017): o ato publicado, a situação congelada de cada participante
    # e o documento oficial. As três são históricas pela mesma razão das demais — nascem e não
    # mudam —, com um agravante próprio: o que elas guardam já é público, e reescrevê-lo depois
    # alteraria em silêncio o que a instituição divulgou (017, FR-071).
    "divulgacao_documentodoresultado",
    "divulgacao_publicacaoresultado",
    "divulgacao_situacaodivulgada",
    # A publicação das inscrições (148) e a sua projeção individual: o ato publicado sobre as
    # inscrições e a situação de cada uma naquele ato. Históricas pela razão da divulgação de
    # resultado — o que guardam já é público, ou é a prova do que foi —, e a sucessão já cria linha
    # nova, de modo que nenhuma alteração de linha existente é sequer legítima (148, FR-5425).
    "divulgacao_publicacaodasinscricoes",
    "divulgacao_inscricaonapublicacao",
    "divulgacao_publicacaodaetapa",
    "divulgacao_desfechopublicadodaetapa",
    # A contestação do que foi divulgado (018): a peça, o juízo de admissibilidade e a decisão.
    # Históricas pela mesma razão das demais — nascem e não mudam —, e com um agravante próprio:
    # a decisão é a fonte jurídica de um Resultado sucessor, e reescrevê-la depois faria o
    # Resultado citar um fundamento que já não é o que a autoridade decidiu (018, FR-046).
    "recursos_decisaorecurso",
    "recursos_juizodeadmissibilidade",
    # A citação da decisão pelo ato de ordenação (018, T-013): proveniência do ato, e por isso
    # append-only pela mesma razão que o próprio ato é — apagá-la reabriria uma providência que já
    # foi cumprida, sem deixar rastro de que alguém a reabriu.
    "classificacao_citacaodedecisao",
    "recursos_recurso",
    # O sorteio auditável (021): o universo comprometido, os seus participantes numerados, o
    # material observado da fonte externa e a proveniência do ato. As quatro são históricas pela
    # razão das demais — nascem e não mudam —, e com um agravante que é a feature inteira: a
    # relação publicada **é** o compromisso anterior à semente, e reescrevê-la depois de conhecida
    # a ocorrência é exatamente o ataque que esta capacidade existe para tornar impossível
    # (021, FR-007).
    "sorteios_relacaodehabilitados",
    "sorteios_participantehabilitado",
    "sorteios_ocorrenciadafonte",
    "sorteios_sorteio",
    "publicacoes_documentopublicado",
    "publicacoes_publicacao",
    "publicacoes_revisaoedital",
    "publicacoes_versaoconsolidada",
    # A porta de efeitos da `019`: a exclusão e a inclusão que os desfechos da convocação produzem
    # no conjunto de ocupantes de um recorte. Append-only pela razão das demais — nasce e não muda
    # —, com um agravante próprio: é a única linha que explica por que a contagem de ocupação de
    # hoje difere da de ontem. Reescrevê-la faria a diferença ficar sem causa, e o número que
    # alguém contesta deixaria de ser reconstruível a partir dos atos (019, R-003).
    "ocupacao_efeitodeocupacao",
    # A vaga acrescida depois da publicação (097): a quantidade que entra num recorte por fato de
    # fora do Edital, e o ato que a desfaz. Append-only pela razão das demais — nasce e não muda —,
    # com um agravante próprio: é a única linha que explica por que um recorte de 0 vagas
    # publicadas tem 3 efetivas. Reescrevê-la apagaria o erro que o desfazimento corrige com rastro.
    "ocupacao_acrescimodevagas",
    # As quatro da `019`: o ato que chama a pessoa, o que ela respondeu, a comunicação emitida e o
    # atestado de fato externo. Históricas pela razão das demais — nascem e não mudam —, e com um
    # agravante próprio: é sobre elas que se decide quem ocupa vaga. Reescrever um desfecho mudaria,
    # sem rastro, quem foi chamado e o que respondeu; reescrever uma comunicação moveria o instante
    # de onde o prazo corre, que é o que decide se alguém perdeu a vaga (019, FR-272, FR-288a).
    "convocacao_convocacao",
    "convocacao_desfechodaconvocacao",
    "convocacao_comunicacaoemitida",
    "convocacao_atestadodefatoexterno",
    # O registro de geração do arquivo de matrícula (031): quem exportou o conjunto mais
    # concentrado de dado pessoal deste sistema, quando, de qual população e sob quais regras de
    # conversão. Append-only pela razão das demais — nasce e não muda —, e com um agravante próprio:
    # o arquivo **não é guardado** (`FR-456`), de modo que este registro é a única prova de que a
    # exportação aconteceu. Reescrevê-lo apagaria o rastro de um acesso a dado pessoal sem deixar
    # rastro de que alguém o apagou (031, FR-447).
    "matriculas_geracaodearquivo",
    # O ato de instrução do recurso (036): quem decidiu anexar **aquela** prova **àquele** recurso,
    # quando, e o que anexou. Append-only pela razão das demais — nasce e não muda —, e com um
    # agravante próprio: é este registro que torna defensável um acesso a dado pessoal concedido a
    # quem não teria permissão para ele. Reescrevê-lo mudaria, sem rastro, quem autorizou quem a ver
    # o quê; apagá-lo deixaria o acesso exercido sem fato que o justifique (036, FR-529, FR-533).
    "recursos_atodeinstrucao",
    # A lista exigida da inscrição: o que foi pedido a ela, documento a documento, gravado no envio
    # (044, FR-715). É a reprodução que a Constituição pede dos documentos exigidos de cada
    # Inscrição; reescrevê-la mudaria, depois do fato, o que se pediu a alguém — e é contra ela que
    # quem analisa decide se faltou documento.
    "inscricoes_itemdalistaexigida",
    # As seis dos avisos aos candidatos (066): o aviso, as publicações que ele cita, o universo de
    # destinatários, e o início e o resultado de cada tentativa de envio, mais a interrupção.
    # Append-only pela razão das demais, e com um agravante próprio: é este registro que diz se uma
    # mensagem saiu. Reescrever uma tentativa apagaria a prova de que o servidor de correio aceitou,
    # ou faria o despacho tomar por pendente o que já foi enviado — e reenviar (066, `R-003`,
    # `FR-1277`). O modelo de aviso fica fora: ele muda, e só não se exclui.
    "avisos_aviso",
    "avisos_publicacaodoaviso",
    "avisos_destinatariodoaviso",
    "avisos_tentativadeenvio",
    "avisos_resultadodatentativa",
    "avisos_interrupcaodoaviso",
    # As três da identidade institucional (106): a associação com o provedor, o vínculo e a
    # revogação. Append-only pela razão das demais, e com um agravante próprio: é aqui que se
    # responde quem tinha qual papel em qual unidade numa data. Reescrever um vínculo mudaria, sem
    # rastro, quem estava autorizado a praticar um ato que já está publicado.
    "seguranca_identidadeexterna",
    "seguranca_vinculo",
    "seguranca_revogacaodevinculo",
    # A suspensão e a reativação de pessoa (107, incremento 2). "Quem estava suspenso quando" é a
    # pergunta da fiscalização, como "quem tinha o papel": reescrever uma suspensão mudaria, sem
    # rastro, se um ato praticado naquele dia podia ter sido praticado.
    "seguranca_suspensaodepessoa",
    "seguranca_reativacaodepessoa",
    # As três dos documentos da convocação (115): o que a chamada pediu, o que se apresentou, e o
    # juízo de quem conferiu. Append-only pela razão das demais, e com um agravante próprio: é este
    # registro que responde por que a pessoa foi aceita ou indeferida. Reescrever uma conferência
    # mudaria, sem rastro, o fundamento de um desfecho que já excluiu ou incluiu alguém da vaga.
    "convocacao_itemdalistadaconvocacao",
    "convocacao_apresentacaodedocumento",
    "convocacao_conferenciadedocumento",
    # As quatro da entrega documental à formalização (117): a definição dos documentos, a designação
    # do setor, a revogação dela e o registro de cada pacote gerado. Append-only pela razão das
    # demais, e com um agravante próprio: o pacote **não é guardado** (D-004), e o registro é a
    # única prova de quem levou quais documentos, de quais pessoas, sob qual definição e com qual
    # hash. Reescrever uma designação mudaria, sem rastro, quem estava autorizado a exportar.
    "formalizacao_definicaodosdocumentosdaformalizacao",
    "formalizacao_designacaoparaformalizacao",
    "formalizacao_revogacaodadesignacao",
    "formalizacao_exportacaodeformalizacao",
    # As três da publicação de convocados (149): o ato, o vínculo de cada convocação e o documento.
    # Append-only pela razão das demais, e com um agravante próprio: no efeito *convoca*, o ato é o
    # que inicia o prazo de cada convocado. Reescrevê-lo mudaria, sem rastro, quem foi convocado em
    # público e quando — e o que a página e o documento disseram a quem os consultou.
    "convocacao_publicacaodeconvocados",
    "convocacao_convocacaopublicada",
    "convocacao_documentodapublicacaodeconvocados",
    # A vaga não preenchida (155): a declaração de que a vaga reservada, ou a da linha geral, não
    # será preenchida, e o ato que a desfaz. Append-only pela razão das demais — nasce e não muda —,
    # com um agravante próprio: é a única linha que explica por que um recorte com vaga efetiva não
    # tem nada "a ocupar". Reescrevê-la poria a vaga de volta na conta, ou a tiraria, sem fundamento
    # nem autor; e o desfazimento existe para que o erro se corrija com rastro (FR-6325).
    "ocupacao_vaganaopreenchida",
    # Os pareceres da deliberação (165): o vínculo entre o Resultado de uma Etapa colegiada e os N
    # pareceres que a regra combinou. Reescrevê-lo trocaria a fonte de um ato consolidado (FR-7065).
    "resultados_parecer_da_deliberacao",
    # A exposição ao parecer (165): o fato de o sistema ter entregado a alguém o parecer de outro
    # membro. Apagá-la devolveria a quem já leu o caminho de avaliar a mesma inscrição (FR-7082).
    "avaliacoes_exposicao_ao_parecer",
    # A verificação por vídeo (166): o vídeo recebido, cada abertura, o encaminhamento à entrevista
    # ao vivo e a eliminação do arquivo. O vídeo é a evidência que a comissão viu; reescrever a
    # abertura devolveria ao titular a troca de um vídeo já analisado (FR-7124), e apagar o
    # encaminhamento devolveria ao vídeo o poder de produzir "não confirmada" (FR-7139).
    "verificacao_video",
    "verificacao_abertura_do_video",
    "verificacao_encaminhamento",
    "verificacao_eliminacao_do_video",
    # A habilitação do assistente (170): cada ato de habilitar ou desabilitar uma frente. O estado é
    # o último ato; reescrever um deles mudaria quem decidiu abrir o assistente, e por quê
    # (FR-7527).
    "duvidas_habilitacao_do_assistente",
    # Os atos da agenda da Etapa (167): o ato — publicação, e depois remarcação, inclusão e
    # cancelamento — e o horário que ele publicou para cada pessoa. Append-only pela razão das
    # demais, e com um agravante próprio: o horário publicado é o de que a ausência conta, e o
    # Edital pune a ausência. Reescrevê-lo mudaria, sem rastro, quando alguém foi chamado.
    "agendamento_atodaagenda",
    "agendamento_horariopublicado",
    # E o documento de cada ato (`D-012`): os bytes do PDF como saíram. Um compositor que mudasse
    # depois não pode mudar o documento publicado, e o banco é quem garante.
    "agendamento_documentodoatodaagenda",
    # A sequência de convocação transcrita e a história externa registrada (184). Append-only pela
    # razão da vaga acrescida que elas destinam: a sequência é o que explica por que a vaga de hoje
    # foi à PPIQ e não à ampla, e reescrevê-la mudaria, sem rastro, o recorte de vagas já chamadas.
    "ocupacao_sequenciadeconvocacao",
    "ocupacao_historiaexternaregistrada",
    # A chamada feita fora do sistema, levada a ele depois (184): a data do ato original e o
    # documento que a prova. Reescrevê-la moveria o instante de onde o prazo correu.
    "convocacao_registrodechamadaexterna",
    # O início e as prorrogações da validade do processo seletivo (187, FR-8934).
    "divulgacao_iniciodavalidade",
    "divulgacao_prorrogacaodavalidade",
    # O comunicado do Edital publicado (192, FR-9435, FR-9477). O rascunho fica fora: não é dado
    # normativo, e muda.
    "comunicados_comunicado",
    # A renúncia da pessoa convocada e a decisão que a torna sem efeito (208, FR-11230). É a prova
    # de que ela abriu mão da vaga: reescrevê-la tiraria a vaga de quem não a renunciou.
    "convocacao_renunciaavaga",
    "convocacao_renunciasemefeito",
    # As seis da integração com o ifes-ads (210, FR-11419): o evento descoberto, o início e o
    # resultado de cada tentativa, a liberação da operação e o que ela liberou, e o alerta já dado.
    # Append-only pela razão dos avisos da 066: é este registro que diz se um evento chegou ao outro
    # sistema. Reescrever um resultado faria o despacho reenviar o que já foi entregue, ou esquecer
    # o que não foi. Nenhuma guarda o conteúdo enviado nem dado pessoal.
    "integracao_ifes_ads_eventodeconversao",
    "integracao_ifes_ads_tentativadeentrega",
    "integracao_ifes_ads_resultadodaentrega",
    "integracao_ifes_ads_liberacaodeeventos",
    "integracao_ifes_ads_eventoliberado",
    "integracao_ifes_ads_sinaldealerta",
    # Como a pessoa convocada atende por outro meio (214, FR-11874): é o que ela leu para cumprir o
    # prazo. Reescrita, a página passaria a dizer outro lugar a quem já foi ao primeiro.
    "convocacao_orientacaodeatendimento",
    # A revisão do não atendimento (212): por que um registro que tirou a vaga de alguém deixou de
    # valer, ou por que ficou. Reescrevê-la mudaria quem decidiu isso.
    "convocacao_revisaodonaoatendimento",
    # O que a comissão disse a quem teve a vaga confirmada (241): a pessoa agiu pelo que leu, e o
    # texto daquele dia precisa continuar legível.
    "convocacao_textodepoisdavaga",
    # A suspensão na unidade e a reversão dela (249, FR-15209): quem a unidade barrou, quando e por
    # quê, pela razão da suspensão institucional, acima.
    "seguranca_suspensaonaunidade",
    "seguranca_reversaodesuspensaonaunidade",
    # O nome social, e desde quando vale (243): é por ele que se sabe com que nome cada documento
    # saiu. Reescrevê-lo faria o comprovante que a pessoa guardou deixar de conferir.
    "identidade_nomesocialregistrado",
    # A configuração do serviço de IA (252, FR-15617): quem escolheu o modelo que respondeu aos
    # candidatos, quando e por quê. A chave de API não está nela.
    "ia_configuracaodoservico",
)

# A reserva da 186 é efêmera e precisa de DELETE para a limpeza, mas nunca de UPDATE. Ela não entra
# no total append-only: não é ato nem história, e sai fisicamente quando perde a finalidade.
TABELAS_SEM_UPDATE = ("seguranca_reservadetentativainstitucional",)


def _citar(identificador: str) -> str:
    """Aspas duplas com escape, para nome de papel vindo de configuração."""
    return '"' + identificador.replace('"', '""') + '"'


def _literal(valor: str) -> str:
    return "'" + valor.replace("'", "''") + "'"


def _lista_sql(valores) -> str:
    return "ARRAY[" + ", ".join(_literal(valor) for valor in valores) + "]"


def comandos_de_papeis(
    *, database, migration_role, runtime_role, migration_password, runtime_password
):
    """Papéis, senhas, acesso ao banco e privilégios default. Válido em banco vazio.

    `ALTER DEFAULT PRIVILEGES` é o que faz tabela criada por migration futura já nascer acessível
    ao runtime. Não cobre a restrição das append-only: privilégio default não sabe distinguir uma
    tabela da outra, e é por isso que a segunda passada continua sendo necessária.
    """
    banco, migracao, runtime = _citar(database), _citar(migration_role), _citar(runtime_role)
    return [
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {_literal(migration_role)}) THEN
                CREATE ROLE {migracao} LOGIN;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = {_literal(runtime_role)}) THEN
                CREATE ROLE {runtime} LOGIN;
            END IF;
        END
        $$;
        """,
        # Senha reafirmada em vez de o papel ser recriado: derrubá-lo exigiria desconectar a
        # aplicação em serviço. O papel de migração também autentica — `.env.example` sempre
        # declarou `DB_MIGRATION_PASSWORD`, e criá-lo com LOGIN e sem senha deixava a variável
        # descrevendo uma credencial que não existia.
        f"ALTER ROLE {migracao} WITH PASSWORD {_literal(migration_password)}",
        f"ALTER ROLE {runtime} WITH PASSWORD {_literal(runtime_password)}",
        f"GRANT CONNECT ON DATABASE {banco} TO {migracao}, {runtime}",
        f"GRANT USAGE ON SCHEMA public TO {runtime}",
        f"GRANT USAGE, CREATE ON SCHEMA public TO {migracao}",
        f"ALTER SCHEMA public OWNER TO {migracao}",
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {migracao} IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {runtime}",
        f"ALTER DEFAULT PRIVILEGES FOR ROLE {migracao} IN SCHEMA public "
        f"GRANT USAGE, SELECT ON SEQUENCES TO {runtime}",
    ]


def comandos_de_privilegios(
    *,
    migration_role,
    runtime_role,
    tabelas=TABELAS_APPEND_ONLY,
    tabelas_sem_update=TABELAS_SEM_UPDATE,
):
    """Propriedade e privilégios sobre as tabelas que já existem. No-op em banco vazio.

    A transferência de propriedade não é detalhe: `GRANT ALL` deixa o papel de migração usar as
    tabelas, mas `ALTER TABLE` exige ser dono. Sem isto, um esquema criado pelo superusuário faz
    a próxima migration falhar em produção — no pior momento possível, com o deploy no meio.
    """
    migracao, runtime = _citar(migration_role), _citar(runtime_role)
    return [
        f"""
        DO $$
        DECLARE alvo record;
        BEGIN
            FOR alvo IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
                EXECUTE format('ALTER TABLE public.%I OWNER TO {migracao}', alvo.tablename);
            END LOOP;
            FOR alvo IN SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' LOOP
                EXECUTE format('ALTER SEQUENCE public.%I OWNER TO {migracao}', alvo.sequencename);
            END LOOP;
        END
        $$;
        """,
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {runtime}",
        f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {runtime}",
        # Condicional à existência: em banco vazio não há o que revogar, e falhar ali obrigaria a
        # migrar antes de existir papel para migrar — a ordem não fecharia.
        f"""
        DO $$
        DECLARE nome text;
        BEGIN
            FOREACH nome IN ARRAY {_lista_sql(tabelas)} LOOP
                IF to_regclass('public.' || nome) IS NOT NULL THEN
                    EXECUTE format('REVOKE UPDATE, DELETE ON public.%I FROM {runtime}', nome);
                END IF;
            END LOOP;
        END
        $$;
        """,
        f"""
        DO $$
        DECLARE nome text;
        BEGIN
            FOREACH nome IN ARRAY {_lista_sql(tabelas_sem_update)} LOOP
                IF to_regclass('public.' || nome) IS NOT NULL THEN
                    EXECUTE format('REVOKE UPDATE ON public.%I FROM {runtime}', nome);
                END IF;
            END LOOP;
        END
        $$;
        """,
    ]


def comandos(*, database, migration_role, runtime_role, runtime_password, migration_password):
    """A política inteira, na ordem de execução. Idempotente e segura em banco vazio."""
    return [
        *comandos_de_papeis(
            database=database,
            migration_role=migration_role,
            runtime_role=runtime_role,
            migration_password=migration_password,
            runtime_password=runtime_password,
        ),
        *comandos_de_privilegios(migration_role=migration_role, runtime_role=runtime_role),
    ]


CONSULTA_DE_CONFERENCIA = """
SELECT nome,
       has_table_privilege(%s, 'public.' || nome, 'UPDATE')
       OR has_table_privilege(%s, 'public.' || nome, 'DELETE') AS excessivo
FROM unnest(%s::text[]) AS nome
WHERE to_regclass('public.' || nome) IS NOT NULL
"""


def conferencia(runtime_role):
    """Argumentos de `CONSULTA_DE_CONFERENCIA`: quais append-only existentes ainda dão escrita.

    Conferir depois de aplicar é o que transforma "rodei o comando" em "a política está valendo".
    Sem isso, esquecer a segunda passada — a de depois das migrations — deixaria o runtime com
    UPDATE e DELETE sobre a trilha de auditoria, e nada avisaria.
    """
    return (runtime_role, runtime_role, list(TABELAS_APPEND_ONLY))
