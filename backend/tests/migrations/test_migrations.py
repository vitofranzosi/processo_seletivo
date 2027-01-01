"""T089 — as migrations aplicam do zero e a partir da versão anterior, sem reescrita.

A Constituição proíbe reescrever migration já aplicada: correções entram como migration
nova. Estes testes protegem as duas rotas que a produção percorre — instalação limpa e
upgrade incremental — e verificam que os objetos de banco criados fora do ORM (triggers)
sobrevivem às duas.
"""

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.loader import MigrationLoader

# `avaliacoes` e `resultados` entram na revisão de 012–013: até aqui nenhuma migration deles era
# exercida por teste de upgrade, e são justamente os dois que a revisão mais mexe — três backfills
# sobre tabelas com histórico, duas delas protegidas contra `UPDATE` por trigger.
APPS = (
    "processos",
    "editais",
    "publicacoes",
    "auditoria",
    "avaliacoes",
    "resultados",
    "classificacao",
    # A divulgação da 017: três tabelas append-only e a coerência da publicação contra o ato.
    "divulgacao",
    # A contestação da 018: três tabelas append-only e **duas** de coerência — uma por tabela que
    # precisa dela, porque o gatilho é por tabela e uma trigger não valida linha de outra.
    "recursos",
    # A verificação por vídeo da 166: quatro tabelas append-only.
    "verificacao",
    # A lista exigida da 044: uma tabela append-only, e a coerência dela contra a inscrição enviada.
    "inscricoes",
    # O registro de unidades e autoridades da 060: duas tabelas que mudam e nunca se excluem.
    "unidades",
    # Os avisos da 066: seis tabelas append-only e o modelo de aviso, que muda e não se exclui.
    "avisos",
    # A identidade institucional da 106: três tabelas append-only e dois gatilhos sobre a
    # `auth_user`, que é do Django: a pessoa muda, e o identificador dela não; e ela não se exclui.
    "seguranca",
    # A entrega documental à formalização da 117: quatro tabelas append-only e a coerência da
    # exportação contra a designação e a definição do mesmo Edital.
    "formalizacao",
    # A agenda da Etapa da 167: quatro tabelas operacionais, com as duas unicidades do agendamento,
    # e, na entrega B, os dois atos append-only e a coerência do horário publicado.
    "agendamento",
    # A publicação de convocados da 149: três tabelas append-only e a coerência do vínculo entre a
    # convocação, a comunicação e o ato.
    "convocacao",
    # A habilitação do assistente da 170: uma tabela append-only, a dos atos de habilitar e
    # desabilitar. A troca do piloto, no mesmo app, não é append-only (071, R-021).
    "duvidas",
    # O tratamento institucional de CPF coincidente (182): nove atos append-only.
    "coincidencias",
    # Os comunicados do Edital (192): o comunicado append-only, com o alvo do sem efeito preso ao
    # mesmo Edital por FK composta, e o rascunho, que muda.
    "comunicados",
)
# Agrupadas pelo app que as cria, porque o teste de upgrade incremental exercita **um** app por vez:
# voltar `publicacoes` uma migration desaplica também o que depende dela, e exigir ali o conjunto
# inteiro cobraria triggers de apps que o próprio teste acabou de desmontar.
TRIGGERS_POR_APP = {
    # O histórico do nome social da 243.
    "identidade": ("nome_social_registrado_append_only",),
    "coincidencias": (
        "solicitacaodeevidencia_append_only",
        "evidenciadeidentificacao_append_only",
        "consultacadastral_append_only",
        "manifestacaodocaso_append_only",
        "decisaodecpfcoincidente_append_only",
        "conclusaodaidentidade_append_only",
        "efeitodainscricao_append_only",
        "evidenciaconsideradanadecisao_append_only",
        "eliminacaodeevidencia_append_only",
    ),
    "auditoria": ("auditoria_append_only",),
    # O escopo da 110 (`D-013`) **não é append-only**: Processo e Edital mudam em outras colunas; os
    # dois gatilhos recusam só a troca da unidade a que pertencem.
    "processos": (
        "ato_administrativo_append_only",
        "processo_escopo_imutavel",
        "edital_escopo_imutavel",
    ),
    "publicacoes": (
        "publicacao_append_only",
        "documento_publicado_append_only",
        "versao_consolidada_append_only",
        # FR-023 da 003: as duas primeiras são condicionais ao estado final, porque Retificação e
        # Alteração mudam legitimamente enquanto o ato está em curso; as duas últimas são absolutas.
        "retificacao_final_imutavel",
        "alteracao_normativa_final_imutavel",
        "revisao_edital_append_only",
        # A-03: a Homologação admite só a revogação, uma vez.
        "homologacao_imutavel",
    ),
    # A conclusão preservada da 012 e o Resultado da 013. A última não é append-only: é a
    # conferência que impede o Resultado de afirmar o que a Avaliação fonte não afirmou — e, desde
    # D-1, também que o Resultado por Ocorrência afirme fonte nenhuma e cite norma de outro Edital.
    # O nome não mudou com o terceiro ramo: a função foi recriada, e a trigger é a mesma.
    # A-03: a Avaliação concluída só sai de `CONCLUIDA` pela forma exata da reabertura.
    "avaliacoes": (
        "conclusao_avaliacao_append_only",
        "avaliacao_concluida_imutavel",
        # A exposição ao parecer (165, FR-7082).
        "exposicao_ao_parecer_append_only",
    ),
    "resultados": (
        "resultado_etapa_append_only",
        "resultado_etapa_coerente",
        # O Resultado deliberado (165, T-006): os pareceres, imutáveis e coerentes, e os dois
        # adiáveis que conferem a contagem no `COMMIT`.
        "parecer_da_deliberacao_append_only",
        "parecer_da_deliberacao_coerente",
        "parecer_da_deliberacao_completo",
        "resultado_deliberado_completo",
    ),
    # A habilitação do assistente (170): os atos de habilitar e desabilitar.
    "duvidas": ("habilitacao_do_assistente_append_only",),
    # A verificação por vídeo (166): quatro tabelas append-only, um gatilho cada.
    "verificacao": (
        "verificacao_video_append_only",
        "verificacao_abertura_append_only",
        "verificacao_encaminhamento_append_only",
        "verificacao_eliminacao_append_only",
    ),
    "classificacao": (
        "ato_de_ordenacao_append_only",
        # A proveniência do ato, conferida uma vez por ato e não uma vez por posição (T125).
        "ato_de_ordenacao_coerente",
        "posicao_coerente",
        # A citação da decisão (018): imutável como toda proveniência, e coerente porque uma
        # gravação direta que ligasse decisão de um marco a ato de outro liberaria indevidamente a
        # publicação definitiva daquele outro (T-015, FR-112).
        "citacao_append_only",
        "citacao_coerente",
    ),
    # A divulgação da 017: as três de imutabilidade são **absolutas** — publicar não tem ato em
    # curso que legitime mutação, e toda sucessão é linha nova. A quarta é de coerência, no molde
    # de `resultado_etapa_coerente`: ela confere os eixos declarados contra o ato citado e contra
    # a linha predecessora, e é o que impede a publicação de nascer errada (FR-038, FR-040).
    "divulgacao": (
        "publicacao_resultado_append_only",
        "situacao_divulgada_append_only",
        "documento_do_resultado_append_only",
        "publicacao_resultado_coerente",
        # A publicação das inscrições (148): duas de imutabilidade absoluta, uma por tabela, e a
        # coerência do sucessor — mesmo Edital, natureza que não regride (FR-5406, FR-5425).
        "publicacao_das_inscricoes_append_only",
        "inscricao_na_publicacao_append_only",
        "publicacao_das_inscricoes_coerente",
    ),
    # A contestação da 018. As três de imutabilidade são **absolutas** — interpor, admitir e julgar
    # acontecem uma vez cada, e não há ato em curso que legitime mutação. As duas de coerência são
    # **duas** porque o gatilho é por tabela: `recurso_coerente` roda no `INSERT` do `Recurso`, e
    # nenhuma linha de `DecisaoRecurso` passa por ela.
    # A `036` acrescenta o quarto ato do recurso — a instrução — e com ele mais duas: a de
    # imutabilidade, absoluta como as três de cima, e a de coerência, que confere o que `CHECK` não
    # alcança por atravessar tabela — que o documento anexado é da Inscrição da peça, e que só se
    # instrui parecer sobre peça que ataca Resultado.
    "recursos": (
        "recurso_append_only",
        "recurso_coerente",
        "juizo_de_admissibilidade_append_only",
        "decisao_recurso_append_only",
        "decisao_recurso_coerente",
        "ato_de_instrucao_append_only",
        "ato_de_instrucao_coerente",
    ),
    # A lista exigida da 044: append-only, e a coerência que prende a lista ao envio — a inscrição
    # enviada, a versão que ela aceitou, o instante do ato (FR-714, FR-715).
    # O `ValorDeFato` da 015 chega depois dela, pela `0006`: era append-only só pelo privilégio, e a
    # ausência do gatilho não reprovava nada, porque `inscricoes` ainda não estava nesta lista
    # (`doc/achado-valor-de-fato-sem-gatilho.md`).
    "inscricoes": (
        "item_da_lista_exigida_append_only",
        "item_da_lista_exigida_coerente",
        "valor_de_fato_append_only",
        # A-03: condicionais ao envio — o rascunho e os documentos dele continuam mudando.
        "inscricao_enviada_imutavel",
        "documento_da_enviada_imutavel",
        # A suspensão e a retomada das inscrições (194): append-only, e a suspensão aberta única
        # por Edital, que depende da tabela da retomada e por isso é gatilho (FR-9602).
        "suspensao_append_only",
        "retomada_append_only",
        "suspensao_aberta_unica",
    ),
    # O registro da 060. **Não são append-only** — desativar a unidade e encerrar a autoridade são
    # `UPDATE` —, e por isso as tabelas ficam fora de `TABELAS_APPEND_ONLY`: os gatilhos recusam a
    # exclusão, a troca do código e da unidade, e a reescrita do que já respondeu por um ato.
    "unidades": (
        "unidade_nao_se_exclui",
        "unidade_codigo_imutavel",
        "autoridade_nao_se_exclui",
        "autoridade_unidade_imutavel",
        "autoridade_usada_imutavel",
    ),
    # Os avisos da 066. As seis de imutabilidade são **absolutas**: o envio não tem ato em curso que
    # legitime mutação, e reenviar é aviso novo (`R-011`). A sétima recusa só a exclusão do modelo,
    # que muda legitimamente quando a seleção o edita ou inativa.
    "avisos": (
        "aviso_append_only",
        "publicacao_do_aviso_append_only",
        "destinatario_do_aviso_append_only",
        "tentativa_de_envio_append_only",
        "resultado_da_tentativa_append_only",
        "interrupcao_do_aviso_append_only",
        "modelo_de_aviso_nao_se_exclui",
    ),
    # A identidade institucional da 106. As três primeiras são **absolutas**: vínculo se encerra por
    # revogação, que é linha nova. As duas da `auth_user` recusam só a troca do identificador e a
    # exclusão: nome, e-mail, situação e a última entrada mudam legitimamente.
    "seguranca": (
        "identidade_externa_append_only",
        "vinculo_append_only",
        "revogacao_de_vinculo_append_only",
        "pessoa_nao_se_exclui",
        "pessoa_identificador_imutavel",
        # A suspensão e a reativação da 107: absolutas, como o vínculo — a suspensão se encerra por
        # reativação, que é linha nova.
        "suspensao_de_pessoa_append_only",
        "reativacao_de_pessoa_append_only",
    ),
    # A entrega documental à formalização (117). As quatro de imutabilidade são **absolutas**: a
    # versão nova da definição é linha nova, e a designação se encerra por revogação. A quinta
    # confere que a exportação cita a designação e a definição do mesmo Edital.
    "formalizacao": (
        "definicao_formalizacao_append_only",
        "designacao_formalizacao_append_only",
        "revogacao_formalizacao_append_only",
        "exportacao_formalizacao_append_only",
        "exportacao_formalizacao_coerente",
    ),
    # A publicação de convocados (149). As três de imutabilidade são **absolutas**: a publicação não
    # se sucede, e a correção é da convocação (D-006). A quarta confere que o vínculo liga a
    # convocação à comunicação dela, no mesmo Edital, e que o *convoca* cita a publicação do ato.
    "convocacao": (
        "publicacao_de_convocados_append_only",
        "convocacao_publicada_append_only",
        "documento_da_publicacao_de_convocados_append_only",
        "convocacao_publicada_coerente",
        # A renúncia à vaga e a decisão que a torna sem efeito (208): nenhuma das duas se sucede.
        "renuncia_a_vaga_append_only",
        "renuncia_sem_efeito_append_only",
        # Como a pessoa atende (214): é do ato, e a correção grava outra.
        "orientacao_de_atendimento_append_only",
        # O texto para depois da vaga confirmada (241): mudar é gravar outro.
        "texto_depois_da_vaga_append_only",
    ),
    # Os atos da agenda da Etapa (167, entrega B). As três de imutabilidade são **absolutas**: o
    # horário que muda é ato novo, que substitui o anterior sem apagá-lo. A terceira confere que o
    # substituído é da mesma inscrição e da mesma agenda, e que a banca é da agenda do ato.
    "agendamento": (
        "ato_da_agenda_append_only",
        "horario_publicado_append_only",
        "documento_do_ato_da_agenda_append_only",
        "horario_publicado_coerente",
    ),
    # O comunicado do Edital (192, FR-9435): imutabilidade absoluta. O sem efeito é ato novo, que
    # aponta o alvo; o alvo não muda (FR-9444).
    "comunicados": ("comunicado_append_only",),
}
TRIGGERS = tuple(nome for grupo in TRIGGERS_POR_APP.values() for nome in grupo)

postgresql_only = pytest.mark.skipif(
    connection.vendor != "postgresql", reason="migrations validadas em PostgreSQL"
)


@pytest.fixture(autouse=True)
def _esquema_restaurado(request):
    """Cada teste deste arquivo devolve o banco ao grafo completo antes de sair.

    **Por que isto precisa existir.** Os testes daqui desaplicam migrations de propósito — é o que
    eles verificam. Mas desaplicar `publicacoes` desaplica junto **tudo o que depende dela**, e
    reaplicar só `publicacoes` deixa os dependentes de fora: `classificacao`, `resultados` e, desde
    a 017, `divulgacao` ficam sem tabela para o resto da sessão. Como a ordem dos testes é
    sorteada, o efeito aparecia como erro `relation ... does not exist` em arquivos que não têm
    relação nenhuma com migrations — e num arquivo diferente a cada execução.

    O teste que desaplica continua desaplicando; o que muda é que ele não deixa a conta para o
    próximo.
    """
    yield
    # Os testes que só leem arquivo não pedem banco, e tocar a conexão neles seria o erro de
    # acesso a banco que o pytest-django existe para impedir.
    if connection.vendor != "postgresql" or "django_db_setup" not in request.fixturenames:
        return
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    executor.migrate(executor.loader.graph.leaf_nodes())


def _installed_triggers():
    with connection.cursor() as cursor:
        cursor.execute("SELECT tgname FROM pg_trigger WHERE NOT tgisinternal")
        return {row[0] for row in cursor.fetchall()}


def _plan_to(executor, targets):
    return executor.migration_plan(targets)


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_migration_graph_has_a_single_leaf_per_app():
    """Dois leaf nodes no mesmo app quebram qualquer migrate; falhou uma vez neste repo."""
    loader = MigrationLoader(connection)
    for app in APPS:
        leaves = [node for node in loader.graph.leaf_nodes() if node[0] == app]
        assert len(leaves) == 1, f"{app} tem múltiplos leaf nodes: {leaves}"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
def test_every_migration_declares_a_reverse_path():
    """Sem reversão não há rollback de deploy; RunPython precisa de função inversa."""
    loader = MigrationLoader(connection)
    irreversiveis = []
    for (app, name), migration in loader.disk_migrations.items():
        if app not in APPS:
            continue
        for operation in migration.operations:
            if not operation.reversible:
                irreversiveis.append(f"{app}.{name}: {operation.__class__.__name__}")
    assert not irreversiveis, f"operações irreversíveis: {irreversiveis}"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_migrations_apply_from_scratch_and_recreate_the_triggers():
    executor = MigrationExecutor(connection)
    alvos = [(app, None) for app in APPS]

    executor.migrate(alvos)  # desfaz tudo
    assert not _installed_triggers() & set(TRIGGERS)

    executor.loader.build_graph()
    completos = [node for node in executor.loader.graph.leaf_nodes() if node[0] in APPS]
    executor.migrate(completos)

    assert set(TRIGGERS) <= _installed_triggers()
    executor.loader.build_graph()
    assert not _plan_to(executor, completos), "migrate do zero deixou plano pendente"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_upgrade_from_the_previous_version_applies_only_the_new_migrations():
    """Instalação já existente na penúltima migration de publicacoes avança sem reescrever."""
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    publicacoes = sorted(
        name for app, name in executor.loader.disk_migrations if app == "publicacoes"
    )
    assert len(publicacoes) >= 2, "o teste pressupõe histórico incremental em publicacoes"
    anterior, ultima = publicacoes[-2], publicacoes[-1]

    executor.migrate([("publicacoes", anterior)])
    executor.loader.build_graph()
    aplicadas = executor.loader.applied_migrations
    assert ("publicacoes", anterior) in aplicadas
    assert ("publicacoes", ultima) not in aplicadas

    plano = _plan_to(executor, [("publicacoes", ultima)])
    assert [str(migration) for migration, _ in plano] == [f"publicacoes.{ultima}"]

    executor.migrate([("publicacoes", ultima)])
    # As de `publicacoes`, e não o conjunto inteiro: voltar este app desaplicou o que depende dele.
    assert set(TRIGGERS_POR_APP["publicacoes"]) <= _installed_triggers()

    executor.loader.build_graph()
    assert ("publicacoes", ultima) in executor.loader.applied_migrations


#: As migrations do A-03 e os gatilhos que cada uma instala.
MIGRATIONS_DO_A03 = {
    ("inscricoes", "0007_imutabilidade_da_enviada"): (
        "inscricao_enviada_imutavel",
        "documento_da_enviada_imutavel",
    ),
    ("avaliacoes", "0004_imutabilidade_da_concluida"): ("avaliacao_concluida_imutavel",),
    ("publicacoes", "0012_imutabilidade_da_homologacao"): ("homologacao_imutavel",),
}


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
@pytest.mark.parametrize("migration", list(MIGRATIONS_DO_A03), ids=lambda chave: chave[0])
def test_as_migrations_do_a03_se_desfazem_e_se_refazem(migration):
    """Rollback de deploy: voltar uma migration tira os gatilhos dela, e avançar os devolve.

    Só gatilho: nenhuma das três percorre linha, e é por isso que a ida e a volta são simétricas.
    """
    app, nome = migration
    gatilhos = set(MIGRATIONS_DO_A03[migration])
    executor = MigrationExecutor(connection)
    executor.loader.build_graph()
    anterior = executor.loader.graph.node_map[migration].parents
    (antes,) = [pai.key for pai in anterior if pai.key[0] == app]

    executor.migrate([antes])
    assert not gatilhos & _installed_triggers()

    executor.loader.build_graph()
    executor.migrate([migration])
    assert gatilhos <= _installed_triggers()

    # **Até a folha do app**, e não só até a migration do A-03: voltar à anterior desaplicou também
    # o que veio depois dela — a `avaliacoes/0005` da 146 —, e o banco do worker ficaria sem a
    # coluna nova para todos os casos seguintes. É a armadilha que a `editais/0027` encontrou em
    # `test_cronograma_visibilidade.py`.
    executor.loader.build_graph()
    executor.migrate([no for no in executor.loader.graph.leaf_nodes() if no[0] == app])


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_o_salto_para_a_forma_da_conclusao_preenche_o_historico(
    gestor, api_client, manager_headers
):
    """O upgrade com dados, e não só o esquema novo (revisão 012–013, TR-014).

    A suíte roda sobre banco já migrado, e por isso demonstra que o esquema funciona — não que a
    migração até ele funciona. Aqui a instalação é levada ao estado **anterior** à revisão, ganha
    avaliação concluída, rascunho, conclusão preservada e Resultado pontuados, e só então avança:
    é a única forma de provar os três preenchimentos e a recriação das triggers.

    O rascunho está no cenário de propósito. Ele é o caso que a constraint **não** pode exigir: a
    forma é lida no ato de concluir, e carimbá-la no nascimento faria um rascunho aberto antes de
    uma Retificação concluir sob a forma que já não vige.
    """
    # Os testes acima desmontam e remontam o esquema por app, e o que eles remontam é `APPS` — este
    # precisa do banco **inteiro**, porque semeia pelo caminho normal, com inscrição e comissão.
    inicial = MigrationExecutor(connection)
    inicial.loader.build_graph()
    inicial.migrate(inicial.loader.graph.leaf_nodes())

    dados = _semear_historico_pontuado(gestor, api_client, manager_headers)

    # O histórico volta a ser o que era antes da revisão: as colunas somem, as linhas ficam. É o
    # estado de uma instalação em produção no instante em que a migration nova chega.
    executor = MigrationExecutor(connection)
    executor.migrate([("resultados", "0001_initial"), ("avaliacoes", "0001_initial")])
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'avaliacoes_avaliacao' AND column_name = 'forma'"
        )
        assert cursor.fetchone() is None, "o cenário precisa começar sem a coluna"

    executor.loader.build_graph()
    alvos = [node for node in executor.loader.graph.leaf_nodes() if node[0] in APPS]
    executor.migrate(alvos)

    with connection.cursor() as cursor:
        cursor.execute("SELECT forma FROM avaliacoes_avaliacao WHERE id = %s", [dados["concluida"]])
        assert cursor.fetchone()[0] == "PONTUADA"
        cursor.execute("SELECT forma FROM avaliacoes_avaliacao WHERE id = %s", [dados["rascunho"]])
        assert cursor.fetchone()[0] == "", "rascunho não recebe forma: ela é lida ao concluir"
        cursor.execute(
            "SELECT forma FROM avaliacoes_conclusaoavaliacao WHERE id = %s", [dados["conclusao"]]
        )
        assert cursor.fetchone()[0] == "PONTUADA"
        cursor.execute(
            "SELECT forma FROM resultados_resultadoetapa WHERE id = %s", [dados["resultado"]]
        )
        assert cursor.fetchone()[0] == "PONTUADA"

    esperadas = set(TRIGGERS_POR_APP["avaliacoes"]) | set(TRIGGERS_POR_APP["resultados"])
    assert esperadas <= _installed_triggers(), "o salto não recriou as triggers que derrubou"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_a_reversao_recusa_quando_ja_existe_conclusao_decisoria(
    gestor, api_client, manager_headers
):
    """Reverter é possível **enquanto ninguém tiver concluído por decisão** — e a recusa diz isso.

    Desfazer o passo é afirmar de novo que concluída significa "tem nota", e uma conclusão decisória
    não tem nota para oferecer. Sem a guarda, o `migrate` para trás falharia adiante com um erro de
    coluna nula que não explica o que aconteceu; com ela, a recusa nomeia o ato administrativo que
    precisa vir antes.

    O teste anterior verificava apenas que existe caminho de volta declarado. Este verifica o que
    esse caminho faz quando há dado — que é quando ele importa.
    """
    from django.db.migrations.exceptions import IrreversibleError

    from tests.fixtures.comissao import inscrever
    from tests.fixtures.mesa import concluir_como, distribuir_para
    from tests.fixtures.resultado import montar_etapa_de_leitura_unica

    inicial = MigrationExecutor(connection)
    inicial.loader.build_graph()
    inicial.migrate(inicial.loader.graph.leaf_nodes())

    cenario = montar_etapa_de_leitura_unica(
        gestor, api_client, manager_headers, seed=1950, codigo="1950", decisoria=True
    )
    inscricao = inscrever(cenario["edital"], 1, primeiro=1)[0]
    distribuir_para(cenario, gestor, ["joao"], [inscricao], chave="lote-1950")
    concluir_como(cenario, "joao", inscricao, sentido="DESFAVORAVEL", parecer="Sem diploma.")

    executor = MigrationExecutor(connection)
    with pytest.raises(IrreversibleError, match="Desfazê-las é ato administrativo"):
        executor.migrate([("avaliacoes", "0001_initial")])


def _semear_historico_pontuado(gestor, api_client, manager_headers):
    """Uma avaliação concluída, um rascunho, uma conclusão preservada e um Resultado — pontuados.

    Construído pelo caminho normal, e não por `INSERT` cru: o que interessa é o histórico que uma
    instalação real teria, com as chaves estrangeiras que ele de fato carrega.
    """
    from processo_seletivo.avaliacoes.application.avaliacao import gravar
    from processo_seletivo.avaliacoes.models import Avaliacao, ConclusaoAvaliacao
    from processo_seletivo.resultados.application.consolidacao import consolidar
    from processo_seletivo.resultados.models import ResultadoEtapa
    from tests.conftest import ator_institucional
    from tests.fixtures.comissao import inscrever
    from tests.fixtures.mesa import concluir_como, distribuir_para
    from tests.fixtures.resultado import montar_etapa_de_leitura_unica

    cenario = montar_etapa_de_leitura_unica(
        gestor, api_client, manager_headers, seed=1900, codigo="1900"
    )
    inscricoes = inscrever(cenario["edital"], 2, primeiro=1)
    distribuir_para(cenario, gestor, ["joao"], inscricoes, chave="lote-1900")
    # A primeira conclui; a segunda fica em **rascunho**, e é ela que prova a regra do
    # preenchimento — a forma é lida no ato de concluir, e o rascunho não a recebe.
    concluir_como(cenario, "joao", inscricoes[0], pontuacao="75")
    gravar(
        ator=ator_institucional("joao"),
        edital=cenario["edital"],
        etapa_id=cenario["primeira"],
        inscricao_id=inscricoes[1].id,
        pontuacao="60",
        parecer="Em análise.",
        expected_revision=1,
        correlation_id="teste",
    )
    consolidar(
        actor=ator_institucional("maria"),
        processo_id=cenario["processo"].id,
        edital_id=cenario["edital"].id,
        etapa_id=cenario["primeira"],
        inscricao_ids=[inscricoes[0].id],
        idempotency_key="k-1900",
        correlation_id="teste",
    )

    concluida = Avaliacao.objects.filter(estado=Avaliacao.Estado.CONCLUIDA).first()
    rascunho = Avaliacao.objects.filter(estado=Avaliacao.Estado.RASCUNHO).first()
    assert concluida and rascunho, "o cenário precisa das duas, e é o rascunho que prova a regra"
    conclusao = ConclusaoAvaliacao.objects.filter(avaliacao=concluida).first()
    resultado = ResultadoEtapa.objects.filter(avaliacao=concluida).first()
    assert conclusao and resultado, "o cenário precisa da conclusão preservada e do Resultado"
    return {
        "concluida": concluida.pk,
        "rascunho": rascunho.pk,
        "conclusao": conclusao.pk,
        "resultado": resultado.pk,
    }


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_o_salto_para_a_origem_declarada_preenche_o_historico(gestor, api_client, manager_headers):
    """O upgrade de D-1 com dados: `origem` e `versao` nas linhas que já existiam.

    `origem` nasce com `DEFAULT 'AVALIACAO'`, que é DDL e não toca linha nenhuma. `versao` não tem
    valor constante a oferecer — cada Resultado herda a da sua Avaliação —, e por isso o
    preenchimento é um `UPDATE` linha a linha **numa tabela append-only**. É o único passo destas
    migrations que precisa desligar a própria proteção pelo tempo em que corre, e é por isso que
    ele merece prova com dado real em vez de só esquema.
    """
    inicial = MigrationExecutor(connection)
    inicial.loader.build_graph()
    inicial.migrate(inicial.loader.graph.leaf_nodes())

    dados = _semear_historico_pontuado(gestor, api_client, manager_headers)
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT versao_id FROM resultados_resultadoetapa WHERE id = %s", [dados["resultado"]]
        )
        versao_esperada = cursor.fetchone()[0]

    # A instalação volta ao estado anterior a D-1: as colunas somem, as linhas ficam.
    executor = MigrationExecutor(connection)
    executor.migrate([("resultados", "0003_sentido_restrito_aos_dois_valores")])
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM information_schema.columns "
            "WHERE table_name = 'resultados_resultadoetapa' AND column_name = 'origem'"
        )
        assert cursor.fetchone() is None, "o cenário precisa começar sem a coluna"

    executor.loader.build_graph()
    alvos = [node for node in executor.loader.graph.leaf_nodes() if node[0] in APPS]
    executor.migrate(alvos)

    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT origem, versao_id, avaliacao_id FROM resultados_resultadoetapa WHERE id = %s",
            [dados["resultado"]],
        )
        origem, versao, avaliacao = cursor.fetchone()
    assert origem == "AVALIACAO", "o histórico inteiro nasceu de Avaliação"
    assert versao == versao_esperada, "a versão preenchida é a que a junção devolvia"
    assert avaliacao is not None

    esperadas = set(TRIGGERS_POR_APP["resultados"])
    assert esperadas <= _installed_triggers(), "o salto não recriou as triggers que derrubou"


@pytest.mark.django_db(transaction=True)
@pytest.mark.integration
@postgresql_only
def test_a_reversao_de_d1_recusa_quando_ja_existe_ocorrencia(gestor, api_client, manager_headers):
    """Reverter é possível **enquanto ninguém tiver registrado ocorrência** — e a recusa diz isso.

    Desfazer o passo é afirmar de novo que todo Resultado tem Avaliação, e o Resultado por
    Ocorrência não tem nenhuma a oferecer. Sem a guarda, o `migrate` para trás falharia adiante com
    um erro de coluna nula que não explica o que aconteceu.
    """
    from django.db.migrations.exceptions import IrreversibleError

    from processo_seletivo.resultados.application.ocorrencia import registrar_ocorrencia
    from tests.conftest import ator_institucional
    from tests.fixtures.comissao import inscrever
    from tests.fixtures.resultado import montar_etapa_de_leitura_unica

    inicial = MigrationExecutor(connection)
    inicial.loader.build_graph()
    inicial.migrate(inicial.loader.graph.leaf_nodes())

    cenario = montar_etapa_de_leitura_unica(
        gestor, api_client, manager_headers, seed=1960, codigo="1960"
    )
    inscricao = inscrever(cenario["edital"], 1, primeiro=1)[0]
    registrar_ocorrencia(
        actor=ator_institucional("maria"),
        processo_id=cenario["processo"].id,
        edital_id=cenario["edital"].id,
        etapa_id=cenario["etapa"],
        inscricao_ids=[inscricao.id],
        motivo="não compareceu à Entrevista (item 6.3 do Edital)",
        idempotency_key="k-1960",
        correlation_id="teste",
    )

    executor = MigrationExecutor(connection)
    with pytest.raises(IrreversibleError, match="Desfazê-los é ato administrativo"):
        executor.migrate([("resultados", "0003_sentido_restrito_aos_dois_valores")])


DOMINIO_OU_APLICACAO = ("domain", "application")


def _modulos_de_migration():
    from importlib import import_module
    from pathlib import Path

    for app in APPS:
        pacote = import_module(f"processo_seletivo.{app}.migrations")
        pasta = Path(pacote.__file__).parent
        for arquivo in sorted(pasta.glob("[0-9]*.py")):
            yield (
                f"processo_seletivo/{app}/migrations/{arquivo.name}",
                arquivo.read_text(encoding="utf-8"),
            )


def test_migrations_do_not_import_domain_or_application_code():
    """Migration aplicada tem de continuar significando o que significava no dia em que rodou.

    Importar uma função do domínio faz uma alteração futura nela mudar retroativamente o efeito
    de uma migration já executada em produção. A lógica de que a migration precisa é copiada e
    congelada dentro dela; a duplicação é o preço de a história ser fixa.
    """
    infratores = [
        (caminho, linha.strip())
        for caminho, fonte in _modulos_de_migration()
        for linha in fonte.splitlines()
        if linha.startswith(("import processo_seletivo", "from processo_seletivo"))
        and any(f".{camada}" in linha for camada in DOMINIO_OU_APLICACAO)
    ]
    assert not infratores, f"migrations acopladas ao código vivo: {infratores}"


# Os apps que a 017 **lê** e não toca. `divulgacao` depende dos quatro, e a direção da dependência
# é única: nenhum deles passa a conhecê-la (017, T-001).
APPS_QUE_A_017_NAO_TOCA = ("classificacao", "resultados", "editais", "publicacoes")


def test_a_017_nao_acrescenta_migration_aos_apps_que_ela_apenas_le():
    """FR-070: a divulgação lê os agregados existentes e não altera nenhum deles.

    A tentação concreta que isto bloqueia tem nome: acrescentar uma coluna de "publicado" ao
    `AtoDeOrdenacao`, ou um campo de vigência ao lado dele. Qualquer uma das duas faria a 015
    passar a conhecer a 017 — e a sucessão do ato e a da divulgação, que são cadeias diferentes
    sobre objetos diferentes, começariam a se confundir numa coluna só.

    A guarda é por **contagem**: a 017 nasce depois destas migrations, e qualquer uma nova nesses
    quatro apps que ela precisasse teria de vir com justificativa própria — que é exatamente a
    conversa que este teste força.
    """
    import pathlib as _pathlib

    raiz = _pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"
    esperadas = {
        # **Sobe para 4 com a 018**, e a justificativa é própria: a `classificacao/0004` cria a
        # `CitacaoDeDecisao` — a proveniência que liga o ato de ordenação à decisão de recurso que
        # ele executa. Sem ela, o cumprimento da providência a jusante só poderia ser presumido
        # ("publicou-se ato novo"), e um ato emitido por razão alheia encerraria a pendência sem
        # que ninguém tivesse corrigido o vício reconhecido (018, T-015, FR-112).
        # **Sobe para 5 com a 021**, e a justificativa é própria: a `classificacao/0005` acrescenta
        # `origem` e `lista_id` ao `AtoDeOrdenacao` e parte `uq_ato_raiz_por_marco` em duas
        # constraints parciais. Não é a 017 tocando o que lê — é a 021 dizendo que a ordem pode vir
        # de sorteio e que três listas de concorrência produzem três atos raiz no mesmo marco. A
        # metade sem lista continua sob exatamente a constraint que já a governava (021, D-006).
        # **Sobe para 6 com a 014**, e a justificativa é própria: a `classificacao/0006` cria o
        # `Corte` e o `ItemDoCorte` — a faixa da ordem que progride para a Etapa governada, com as
        # duas travas append-only que a 015 estabeleceu para o ato. Não é a 017 tocando o que
        # lê: é outra feature, dizendo quem prossegue no certame (014, FR-192, FR-223).
        # **Sobe para 7 com a 114**: a `classificacao/0007` só troca a função da trigger de
        # proveniência, para aceitar a Etapa que um critério do marco compara sem enumerá-la. Não
        # cria coluna nem percorre linha (114, FR-3551).
        # **Sobe para 8 com a 204**: a `classificacao/0008` grava na posição o grupo com que a
        # pessoa foi ordenada, para o ato se explicar sem reler a inscrição (FR-10818). Nula nos
        # atos de antes.
        "classificacao": 8,
        # **Sobe para 5 com a 018**, e a justificativa é a que este teste existe para exigir: a
        # `resultados/0005` dá sucessão ao `ResultadoEtapa` — o único elo da cadeia que não a
        # tinha —, para que um recurso deferido possa superar um Resultado sem alterá-lo. Não é
        # a 017 acrescentando migration a um app que ela lê: é outra feature, com decisão própria
        # (018, decisão C §1.1).
        # **Sobe para 6 com a 019**, e a justificativa é a mesma que este teste existe para
        # exigir: a `resultados/0006` acrescenta a quinta origem legítima — o sucessor por
        # regularização, com o desfecho de convocação como fonte jurídica própria. Não é a 017
        # acrescentando migration a um app que ela lê: é outra feature, e a alternativa recusada
        # foi afrouxar a constraint para admitir sucessor sem fonte (019, R-005).
        # **Sobe para 7 com a 164**: a `resultados/0007` acrescenta a terceira consequência,
        # `RETIRADA_DA_RESERVA`, à constraint de valores. A constraint foi **estendida**, não
        # afrouxada: ela continua recusando todo texto que nenhuma regra produz (164, D-003).
        # **Sobe para 8 com a 165**: a `resultados/0008` acrescenta a sexta origem, `DELIBERACAO`,
        # e a tabela append-only dos pareceres. A constraint de origem foi **estendida**, e a
        # invariante de proveniência revista com a mesma força (165, FR-7065, T-006).
        # **Sobe para 9 com a 204**: a `resultados/0009` guarda no Resultado o grupo comprovado na
        # Etapa indicada (FR-10825). Nula onde nada se comprovou.
        "resultados": 9,
        # **Sobe para 11 com a 018**: a `editais/0011` acrescenta `janela_recursal` ao marco
        # classificatório — o degrau 8. É elaboração, e não divulgação: quem declara o prazo é o
        # Edital, e é por isso que o campo mora aqui e não na 017 (FR-020, FR-030).
        # **Sobe para 13 com a 020**: a `editais/0012` cria o Anexo e o seu artefato e liga o
        # Documento Exigido ao modelo; a `0013` põe no banco a imutabilidade do artefato já
        # publicado. São duas porque protegem coisas diferentes — criar tabela e trancar o que ela
        # guarda —, e a segunda é condicional ao estado, como a `publicacoes/0007` (020, FR-010).
        # **Sobe para 15 com a 021**, e são duas migrations pela mesma razão que os degraus são
        # dois. A `editais/0014` acrescenta `metodo_de_sorteio` ao marco classificatório — o degrau
        # 10 —, mesmo lugar e mesma razão da janela recursal do degrau 8: quem declara o método é o
        # Edital, e alterá-lo é Retificação. Uma tabela de método no app do sorteio seria registro
        # operacional que se diz normativo. A `editais/0015` acrescenta `location` ao Evento do
        # Cronograma — o degrau 11 —, que é elaboração e não sorteio: onde o evento acontece é dado
        # do Edital, e vale para qualquer evento, sorteie ele ou não (021, D-008, D-013, FR-014).
        # **Sobe para 16 com a 025**: a `editais/0016` cria a `LinhaDoQuadroDeVagas` — a
        # repartição das vagas imediatas do Perfil por lista de concorrência, o degrau 12. É
        # elaboração pela mesma razão das duas anteriores: quem declara quantas vagas cabem em cada
        # recorte é o Edital, e alterá-lo depois de publicado é Retificação. Aditiva: cria tabela e
        # duas constraints parciais, e não toca em campo algum da `RegraNormativa` (025, FR-174).
        # **Sobe para 17 com a 014**: a `editais/0017` acrescenta `regra_de_corte` ao marco
        # classificatório — o degrau 13. Elaboração pela mesma razão das anteriores: quem declara
        # como o certame corta é o Edital, e alterá-lo depois de publicado é Retificação. Aditiva:
        # uma coluna com default, e não toca em nada do que já existe (014, FR-178, FR-184).
        # **Sobe para 18 com a 014**: a `editais/0018` acrescenta `modalidade_ampla_concorrencia`
        # ao Perfil — qual das Modalidades declaradas corresponde à linha geral do quadro. É
        # elaboração pela razão das anteriores, e é o que permite exigir linha de quadro para todo
        # recorte que o marco ordena sem tornar impublicável o Edital que declara "Ampla
        # concorrência" como Modalidade (014, D-014).
        # **Sobe para 19 com a 016**: a `editais/0019` acrescenta `especie_de_reversao` ao Perfil.
        # É elaboração pela razão das anteriores — o gatilho da reversão é declarado pelo Edital, e
        # não inferido do estado das listas, porque o 28/2026 e o 57/2026 o escrevem de modo
        # diferente e escolher por eles fixaria norma em ato publicado (016, D-007).
        #
        # **Sobe para 20 com a 019**: a `editais/0020` acrescenta `forma_de_convocacao` ao Perfil,
        # pela mesma razão da anterior — a forma de comunicar a convocação é declarada pelo Edital,
        # e não inferida do texto dele: o 69/2026 convoca por publicação e o 77, o 58 e o 59 por
        # mensagem individual (019, D-009, R-007).
        #
        # **Sobe para 21 com a 030**: a `editais/0021` acrescenta `forma_da_ordem` ao marco
        # classificatório. É elaboração pela razão das anteriores — como a ordem do marco é
        # produzida passa a ser declarado em vez de inferido da presença do método do sorteio, e a
        # inferência não distinguia "não sorteia" de "sorteia e ainda não declarei o método". A
        # coluna nasce vazia e a migration não percorre linha publicada (030, FR-413, SC-142).
        #
        # **Sobe para 22 com a 044**: a `editais/0022` acrescenta `modalidade_codigo` ao Documento
        # Exigido — o recorte pela Modalidade de um código em todos os Perfis — e a restrição que o
        # torna exclusivo com Perfil e Modalidade exata. É elaboração pela razão das anteriores: a
        # quem o documento é pedido é declarado pelo Edital. A coluna nasce vazia e a migration não
        # percorre linha publicada (044, FR-700, D-006).
        #
        # **Sobe para 23 com a 069**: a `editais/0023` troca os rótulos das `choices` da forma de
        # convocação pelos da redação 2 ("Por publicação", sem "no endereço eletrônico do
        # certame"). Não é tocar o que se lê: é a cópia da frase do documento que a tela mostra, e
        # que muda junto dela para não haver duas redações da mesma forma (069, R-004, FR-1364).
        # `AlterField` de `choices` não emite SQL, e os valores gravados não mudam.
        #
        # **Sobe para 24 com a 115**: a `editais/0024` acrescenta o momento e o aproveitamento ao
        # Documento Exigido — quando ele é pedido, na inscrição ou na convocação. É elaboração pela
        # razão das anteriores, e a coluna nasce com a inscrição, que é o que todo documento
        # anterior significava; a migration não percorre linha publicada (115, FR-3563).
        #
        # **Sobe para 25 com a 131**: a `editais/0025` acrescenta a condição de exigência ao
        # Documento Exigido — o caso em que o obrigatório da convocação é exigido, como o Edital o
        # publica. É elaboração pela razão das anteriores, e a coluna nasce vazia, que é o que todo
        # documento anterior significava: incondicional (131, FR-4451, FR-4477).
        # **Sobe para 26 com a 144**: a `editais/0026` acrescenta `shown_in_pdf` ao Evento do
        # Cronograma — se a linha dele sai na tabela do PDF. Elaboração pela mesma razão, e a coluna
        # nasce verdadeira, que é o que todo Edital anterior imprimiu (FR-5100).
        # **Sobe para 27 com a 146**: a `editais/0027` cria `CriterioAvaliacao`, o barema da Etapa.
        # Elaboração, como a própria Etapa — muda até publicar, e depois só por Retificação —, e por
        # isso não é append-only nem entra no `M` do provisionamento. Só acrescenta tabela: nenhuma
        # Etapa existente ganha critério (FR-5200, D-001).
        # **Sobe para 28 com a 162**: a `editais/0028` afrouxa a metade limitada de
        # `ck_perfil_reserve_limit_compatible` — o cadastro limitado deixa de exigir número, porque
        # ele passa a vir do corte do marco que convoca (FR-6931). Só afrouxa: nenhuma linha
        # existente viola a condição nova, e `PerfilVaga` é elaboração, fora do `M`.
        # **Sobe para 29 com a 163**: a `editais/0029` acrescenta `alcance` à Etapa — os códigos de
        # Modalidade que ela alcança, `NULL` para "todas as inscrições" (FR-6960). Nasce sem
        # preenchimento, porque `NULL` é o que toda Etapa significava; elaboração, fora do `M`.
        # **Sobe para 30 com a 164**: a `editais/0030` acrescenta à Etapa o efeito do desfecho
        # desfavorável e o do não comparecimento (FR-7000, FR-7004). Nascem vazios — "não
        # declarado" —, que é o que toda Etapa significava; elaboração, fora do `M`.
        # **Sobe para 31 com a 165**: a `editais/0031` acrescenta à Etapa a regra de deliberação
        # (FR-7050). Nasce vazia — "não declarada", sem padrão (D-002); elaboração, fora do `M`.
        # **Sobe para 32 com a 166**: a `editais/0032` acrescenta à Etapa a admissão do vídeo
        # (FR-7102). Nasce `False` — "não admite" —, que é o que toda Etapa significava; elaboração,
        # fora do `M`.
        # **Sobe para 33 com a 182**: a finalidade de identificação distingue o documento que pode
        # instruir o caso; é elaboração e não reescreve ato publicado.
        # **Sobe para 34 com a 184**: a `editais/0034` acrescenta ao Perfil a sequência de
        # convocação (FR-8627). Nasce nula — "não declara" —; elaboração, fora do `M`.
        # **Sobe para 36 com a 185**: a `editais/0035` acrescenta à Etapa a declaração de
        # publicação própria do resultado (FR-8700), e a `0036` dá ao Evento a marca da Etapa e do
        # papel (D-001). Nascem `False` e vazias — o que toda Etapa e todo Evento significavam —;
        # elaboração, fora do `M`.
        # **Sobe para 37 com a 188**: a `editais/0037` cria o Modelo de Edital — metadados que
        # apontam uma versão publicada, mutáveis e nunca excluídos (gatilho). Tabela nova, sem
        # tocar linha existente; fora de `TABELAS_APPEND_ONLY`, como o modelo de aviso.
        # **Sobe para 38 com a 199**: a `editais/0038` cria o contexto dos modelos de etapa — por
        # Edital em elaboração, qual modelo e em que contexto cada decisão crítica foi confirmada
        # (FR-10141). Tabela nova, só de rascunho e fora do conteúdo; mutável, fora do `M`.
        # **Sobe para 39 com a 204**: a `editais/0039` cria os grupos de prioridade do Edital e diz,
        # no marco, se a ordem os observa e, na Etapa, se é nela que o grupo se comprova (FR-10800,
        # FR-10811, FR-10830). Tabela nova, só de elaboração; os booleanos nascem falsos.
        # **Sobe para 40 com a 217**: a `editais/0040` diz, no Perfil, como a pessoa convocada
        # atende e em que Evento. Duas colunas com padrão constante, sem `UPDATE` de linha.
        # **Sobe para 41 com a 242**: a `editais/0041` acrescenta um valor à lista da finalidade do
        # Documento Exigido — o requerimento assinado pelo responsável. Só `choices`: nenhum DDL.
        # **Sobe para 42 com a 281**: a `editais/0042` acrescenta à lista de tipos do dado exigido a
        # data de nascimento do cadastro. Só `choices`: nenhum DDL.
        "editais": 42,
        # **Sobe para 9 com a 054**: a `publicacoes/0009` acrescenta `signatory_appointment` à
        # `Publicacao` — o ato de nomeação de quem assina, que o fecho do Edital oficial imprime ao
        # lado do nome e do cargo. Não é a 022 tocando o que lê: é outra feature, registrando no ato
        # o que ele passa a afirmar. `ADD COLUMN` com padrão constante não reescreve linha nem
        # dispara o gatilho append-only, e as Publicações anteriores ficam com o campo vazio, que é
        # verdade — não o registraram (054, FR-991).
        # **Sobe para 10 com a 060**: a `publicacoes/0010` acrescenta à `Publicacao` as cinco
        # colunas da unidade que praticou o ato — código, sigla, nome, linhas do cabeçalho e
        # local —, congeladas no dia como o signatário. Não é a 022 tocando o que lê: é outra
        # feature, registrando no ato a unidade que o documento passou a dizer. `ADD COLUMN` com
        # padrão constante, sem reescrever linha nem disparar o gatilho append-only (060, FR-1128).
        # **Sobe para 11 com a 069**: a `publicacoes/0011` acrescenta à `Publicacao` a redação com
        # que o documento foi composto, que a página do ato de ordenação lê para dizer a frase que o
        # ato publicou (FR-1397). Não é tocar o que se lê: é outra feature, registrando no ato o que
        # ele passa a afirmar. `ADD COLUMN` com padrão 1, sem reescrever linha nem disparar o
        # gatilho append-only — e as anteriores leem 1, que é a redação que publicaram.
        # **Sobe para 12 com o A-03**: a `publicacoes/0012` dá à `Homologacao` o gatilho que recusa
        # reescrever autoria e motivo e admite só a revogação, uma vez. Não cria coluna nem percorre
        # linha (`doc/parecer-a03-imutabilidade-2026-11-01.md`).
        "publicacoes": 12,
        # **Sobe para 2 com a 018**: a `divulgacao/0002` acrescenta os três campos da declaração
        # expressa de encerramento do prazo e a constraint que os mantém inteiros (FR-085).
        #
        # **Sobe para 3 com a 021**, e esta é a que mais precisava da conversa que este teste
        # força. A `divulgacao/0003` acrescenta `lista_id` à `PublicacaoResultado` e parte
        # `uq_publicacao_raiz_por_marco` em duas parciais. Não é a 017 crescendo por dentro: é a
        # dimensão da lista de concorrência, que a 021 abriu no ato, atravessando até a divulgação
        # — três atos raiz num marco exigem três publicações, e a constraint de hoje recusava a
        # segunda. A metade sem lista mantém nome e garantia (021, D-015, FR-068).
        # **Sobe para 4 com a 060**: a `divulgacao/0004` acrescenta à `PublicacaoResultado` o ato de
        # nomeação de quem respondeu pelo ato e as cinco colunas da unidade, congelados no dia.
        # Outra feature, e não esta lendo: `ADD COLUMN` com padrão constante, que não reescreve
        # linha nem dispara o gatilho append-only (060, FR-1128).
        # **Sobe para 5 com a 148**: a `divulgacao/0005` cria as duas tabelas da publicação das
        # inscrições e os seus gatilhos. Só cria: nenhuma coluna em tabela existente, nenhuma linha
        # percorrida (148, FR-5437).
        # **Sobe para 6 com a 182**: a publicação congela a assinatura da participação e admite a
        # situação substituída sem retirar nenhuma inscrição da relação de recebidas.
        # **Sobe para 7 ainda com a 182**: a decisão institucional também pode deixar sem efeito a
        # inscrição cuja identificação seja incompatível com o CPF declarado.
        # **Sobe para 8 com a 185**: a `divulgacao/0008` cria as duas tabelas append-only da
        # publicação do resultado da Etapa e os seus gatilhos. Só cria: nenhuma coluna em tabela
        # existente, nenhuma linha percorrida (FR-8709).
        # **Sobe para 9 com a 187**: a `divulgacao/0009` cria as duas tabelas append-only da
        # validade do processo seletivo — o início e as prorrogações — e os gatilhos delas. Só cria
        # (FR-8934).
        "divulgacao": 9,
    }
    for app, quantas in esperadas.items():
        migrations = sorted((raiz / app / "migrations").glob("[0-9]*.py"))
        assert len(migrations) == quantas, (
            f"{app} tem {len(migrations)} migrations, e a 017 não acrescenta nenhuma a ele "
            f"(FR-070). Se a mudança é legítima, ela é de outra feature — e este número sobe "
            f"junto com a justificativa."
        )


# As migrations que a **017** escreveu. A guarda de alteração vale para elas, e não para o app
# inteiro: a 018 acrescenta a `0002`, e ela **altera de propósito** a tabela da própria divulgação —
# os três campos da declaração expressa. Manter a proibição sobre o app inteiro faria a guarda dizer
# "a 017 não altera esquema" e verificar "ninguém altera esta tabela nunca", que é outra coisa e
# congelaria a divulgação para sempre.
MIGRATIONS_DA_017 = ("0001_initial.py",)


def test_a_017_nao_toca_o_esquema_de_outros_apps():
    """O espelho da guarda da 011: a migration da divulgação não nomeia app alheio.

    Ela **depende** de `classificacao`, `inscricoes` e `processos` — é preciso, para as chaves
    estrangeiras —, e o que ela não pode é alterar tabela deles.

    A proibição de nomear app alheio vale para **todas** as migrations da divulgação, inclusive as
    que outras features acrescentarem: nenhuma delas tem por que alterar tabela de terceiro por
    aqui. A proibição de alterar campo vale só para as da 017 — ver `MIGRATIONS_DA_017`.
    """
    import pathlib as _pathlib

    raiz = _pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"
    migrations = sorted((raiz / "divulgacao" / "migrations").glob("[0-9]*.py"))
    assert migrations, "a 017 precisa ter ao menos uma migration"

    alteracoes = ("AlterField", "AddField", "RemoveField", "RenameField", "DeleteModel")
    for arquivo in migrations:
        corpo = arquivo.read_text()
        if arquivo.name in MIGRATIONS_DA_017:
            for operacao in alteracoes:
                assert operacao not in corpo, (
                    f"{arquivo.name} usa {operacao}: a 017 cria as tabelas dela e não altera as "
                    "existentes (FR-070)"
                )
        for app_alheio in APPS_QUE_A_017_NAO_TOCA:
            assert f'model_name="{app_alheio}' not in corpo


def test_a_011_nao_altera_o_esquema_de_outros_apps():
    """FR-083 e SC-018: a comissão é operacional, e não toca o normativo.

    A tentação concreta que isto bloqueia tem nome — acrescentar `avaliadores_exigidos` à Etapa —
    e ela mudaria conteúdo normativo publicável por necessidade operacional (011, D-005).
    """
    import pathlib as _pathlib

    raiz = _pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"
    migrations = sorted((raiz / "comissoes" / "migrations").glob("[0-9]*.py"))
    assert migrations, "a 011 precisa ter ao menos uma migration"

    for arquivo in migrations:
        corpo = arquivo.read_text()
        for app_alheio in ("editais", "publicacoes", "auditoria", "inscricoes"):
            assert f'"{app_alheio}' not in corpo.lower(), f"{arquivo.name} toca {app_alheio}"


# Os apps que a **022** lê, e nada além de ler. São todos os que compõem o Pulso e os cinco
# sinais: a supervisão observa a fronteira entre eles, e por isso conhece muitos — mas não é dona
# de fato nenhum (022, T-001).
APPS_QUE_A_022_NAO_TOCA = (
    "avaliacoes",
    "classificacao",
    "comissoes",
    "divulgacao",
    "editais",
    "inscricoes",
    "processos",
    "publicacoes",
    "recursos",
    "resultados",
)


def test_a_022_nao_acrescenta_migration_aos_apps_que_ela_apenas_le():
    """FR-007 e SC-014: a supervisão não introduz estrutura de dados persistente nenhuma.

    A tentação concreta que isto bloqueia tem nome, e ela é a mais sedutora da feature: gravar o
    sinal. Uma tabela de "condições de atenção" tornaria a região barata de renderizar e cara de
    manter — passaria a existir estado a sincronizar com sete agregados, e a primeira divergência
    entre o gravado e o real seria invisível, porque a página leria o gravado.

    `D-007` faz da necessidade de persistir estado um motivo para **revisar a spec**, e não para
    escrever migration. A guarda é por contagem, no formato que a 017 e a 011 já usam: qualquer
    migration nova nesses apps vem de outra feature, com justificativa própria — que é exatamente
    a conversa que este teste força.
    """
    import pathlib as _pathlib

    raiz = _pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"
    esperadas = {
        # **Sobe para 4 com o A-03**: a `avaliacoes/0004` leva ao banco a imutabilidade da Avaliação
        # concluída, admitindo só a forma exata da reabertura da presidência. Só gatilho: não cria
        # coluna nem percorre linha (`doc/parecer-a03-imutabilidade-2026-11-01.md`).
        # **Sobe para 5 com a 146**: a `avaliacoes/0005` acrescenta o detalhamento por critério à
        # Avaliação e à Conclusão preservada, e recria a função do gatilho da concluída com a
        # coluna nova. Duas colunas com default `[]`, que não reescrevem linha nem disparam o
        # append-only; o total continua em `pontuacao`, e a 022 lê o de sempre (D-004).
        # **Sobe para 6 com a 165**: a `avaliacoes/0006` cria a tabela append-only da exposição ao
        # parecer (FR-7082). Tabela nova, que não toca a Avaliação nem a Conclusão.
        "avaliacoes": 6,
        # **Sobe para 5 com a 021**: a `classificacao/0005` dá ao ato de ordenação a origem e a
        # lista de concorrência — o ato passa a poder nascer de um sorteio, e não só de nota.
        # **Sobe para 6 com a 014**, e a justificativa é própria: a `classificacao/0006` cria o
        # `Corte` e o `ItemDoCorte` — a faixa da ordem que progride para a Etapa governada, com as
        # duas travas append-only que a 015 estabeleceu para o ato. Não é a 022 tocando o que
        # lê: é outra feature, dizendo quem prossegue no certame (014, FR-192, FR-223).
        # **Sobe para 7 com a 114**: a `classificacao/0007` só troca a função da trigger de
        # proveniência, para aceitar a Etapa que um critério do marco compara sem enumerá-la. Não
        # cria coluna nem percorre linha (114, FR-3551).
        # **Sobe para 8 com a 204**: a `classificacao/0008` grava na posição o grupo com que a
        # pessoa foi ordenada, para o ato se explicar sem reler a inscrição (FR-10818). Nula nos
        # atos de antes.
        "classificacao": 8,
        # **Sobe para 2 com a 115**: a `comissoes/0002` cria a alocação à conferência dos documentos
        # da convocação — quem da comissão confere, por Edital e Perfil, no molde da alocação à
        # Etapa. Não é a 022 tocando o que lê: é outra feature, dizendo quem confere (115, D-010).
        "comissoes": 2,
        # **Sobe para 3 com a 021**: a `divulgacao/0003` publica por lista de concorrência.
        # **Sobe para 4 com a 060**: a `divulgacao/0004` acrescenta à `PublicacaoResultado` o ato de
        # nomeação de quem respondeu pelo ato e as cinco colunas da unidade, congelados no dia.
        # Outra feature, e não esta lendo: `ADD COLUMN` com padrão constante, que não reescreve
        # linha nem dispara o gatilho append-only (060, FR-1128).
        # **Sobe para 5 com a 148**: a `divulgacao/0005` cria as duas tabelas da publicação das
        # inscrições. Não é a 022 tocando o que lê: é outra feature, e só cria — nenhuma coluna em
        # tabela existente, nenhuma linha percorrida (148, FR-5437).
        # **Sobe para 6 com a 182**: outra feature registra participação efetiva, sem persistir
        # estado da supervisão da 022.
        # **Sobe para 7 ainda com a 182**: a publicação distingue a inscrição sem efeito por
        # identificação incompatível; continua sem alterar estado da supervisão.
        # **Sobe para 8 com a 185**: a `divulgacao/0008` cria as duas tabelas append-only da
        # publicação do resultado da Etapa e os seus gatilhos. Só cria: nenhuma coluna em tabela
        # existente, nenhuma linha percorrida (FR-8709).
        # **Sobe para 9 com a 187**: a `divulgacao/0009` cria as duas tabelas append-only da
        # validade do processo seletivo — o início e as prorrogações — e os gatilhos delas. Só cria
        # (FR-8934).
        "divulgacao": 9,
        # **Sobe para 15 com a 021**: a `editais/0014` põe o método de sorteio no marco e a `0015`
        # o local do Evento. As duas são elaboração — quem declara é o Edital —, e nenhuma delas é
        # da supervisão.
        # **Sobe para 16 com a 025**: a `editais/0016` cria a `LinhaDoQuadroDeVagas` — a
        # repartição das vagas imediatas do Perfil por lista de concorrência, o degrau 12. É
        # elaboração pela mesma razão das duas anteriores: quem declara quantas vagas cabem em cada
        # recorte é o Edital, e alterá-lo depois de publicado é Retificação. Aditiva: cria tabela e
        # duas constraints parciais, e não toca em campo algum da `RegraNormativa` (025, FR-174).
        # **Sobe para 17 com a 014**: a `editais/0017` acrescenta `regra_de_corte` ao marco
        # classificatório — o degrau 13. Elaboração pela mesma razão das anteriores: quem declara
        # como o certame corta é o Edital, e alterá-lo depois de publicado é Retificação. Aditiva:
        # uma coluna com default, e não toca em nada do que já existe (014, FR-178, FR-184).
        # **Sobe para 18 com a 014**: a `editais/0018` acrescenta `modalidade_ampla_concorrencia`
        # ao Perfil — qual das Modalidades declaradas corresponde à linha geral do quadro. É
        # elaboração pela razão das anteriores, e é o que permite exigir linha de quadro para todo
        # recorte que o marco ordena sem tornar impublicável o Edital que declara "Ampla
        # concorrência" como Modalidade (014, D-014).
        # **Sobe para 19 com a 016**: a `editais/0019` acrescenta `especie_de_reversao` ao Perfil.
        # É elaboração pela razão das anteriores — o gatilho da reversão é declarado pelo Edital, e
        # não inferido do estado das listas, porque o 28/2026 e o 57/2026 o escrevem de modo
        # diferente e escolher por eles fixaria norma em ato publicado (016, D-007).
        # **Sobe para 20 com a 019**: a `editais/0020` acrescenta `forma_de_convocacao` ao Perfil.
        # É elaboração pela razão das anteriores — a forma de comunicar a convocação é declarada
        # pelo Edital, e não inferida do texto dele: o 69/2026 convoca por publicação e o 77, o 58
        # e o 59 por mensagem individual, e escolher por eles fixaria norma em ato publicado
        # (019, D-009, R-007).
        #
        # **Sobe para 21 com a 030**: a `editais/0021` acrescenta `forma_da_ordem` ao marco
        # classificatório. É elaboração pela razão das anteriores — como a ordem do marco é
        # produzida passa a ser declarado em vez de inferido da presença do método do sorteio, e a
        # inferência não distinguia "não sorteia" de "sorteia e ainda não declarei o método". A
        # coluna nasce vazia e a migration não percorre linha publicada (030, FR-413, SC-142).
        #
        # **Sobe para 22 com a 044**: a `editais/0022` acrescenta `modalidade_codigo` ao Documento
        # Exigido — o recorte pela Modalidade de um código em todos os Perfis — e a restrição que o
        # torna exclusivo com Perfil e Modalidade exata. É elaboração pela razão das anteriores: a
        # quem o documento é pedido é declarado pelo Edital. A coluna nasce vazia e a migration não
        # percorre linha publicada (044, FR-700, D-006).
        #
        # **Sobe para 23 com a 069**: a `editais/0023` troca os rótulos das `choices` da forma de
        # convocação pelos da redação 2 ("Por publicação", sem "no endereço eletrônico do
        # certame"). Não é tocar o que se lê: é a cópia da frase do documento que a tela mostra, e
        # que muda junto dela para não haver duas redações da mesma forma (069, R-004, FR-1364).
        # `AlterField` de `choices` não emite SQL, e os valores gravados não mudam.
        #
        # **Sobe para 24 com a 115**: a `editais/0024` acrescenta o momento e o aproveitamento ao
        # Documento Exigido — quando ele é pedido, na inscrição ou na convocação. É elaboração pela
        # razão das anteriores, e a coluna nasce com a inscrição, que é o que todo documento
        # anterior significava; a migration não percorre linha publicada (115, FR-3563).
        #
        # **Sobe para 25 com a 131**: a `editais/0025` acrescenta a condição de exigência ao
        # Documento Exigido — o caso em que o obrigatório da convocação é exigido, como o Edital o
        # publica. É elaboração pela razão das anteriores, e a coluna nasce vazia, que é o que todo
        # documento anterior significava: incondicional (131, FR-4451, FR-4477).
        # **Sobe para 26 com a 144**: a `editais/0026` acrescenta `shown_in_pdf` ao Evento do
        # Cronograma — se a linha dele sai na tabela do PDF. Elaboração pela mesma razão, e a coluna
        # nasce verdadeira, que é o que todo Edital anterior imprimiu (FR-5100).
        # **Sobe para 27 com a 146**: a `editais/0027` cria `CriterioAvaliacao`, o barema da Etapa.
        # Elaboração, como a própria Etapa — muda até publicar, e depois só por Retificação —, e por
        # isso não é append-only nem entra no `M` do provisionamento. Só acrescenta tabela: nenhuma
        # Etapa existente ganha critério (FR-5200, D-001).
        # **Sobe para 28 com a 162**: a `editais/0028` afrouxa a metade limitada de
        # `ck_perfil_reserve_limit_compatible` — o número do cadastro limitado passa a vir do corte
        # (FR-6931). Não é a 022 tocando o que lê: só afrouxa, nenhuma linha muda.
        # **Sobe para 29 com a 163**: a `editais/0029` acrescenta o alcance da Etapa (FR-6960). Não
        # é a 022 tocando o que lê: coluna anulável, sem preenchimento, nenhuma linha muda.
        # **Sobe para 30 com a 164**: a `editais/0030` acrescenta à Etapa o efeito do desfecho
        # desfavorável e o do não comparecimento (FR-7000, FR-7004). Nascem vazios — "não
        # declarado" —, que é o que toda Etapa significava; elaboração, fora do `M`.
        # **Sobe para 31 com a 165**: a `editais/0031` acrescenta à Etapa a regra de deliberação
        # (FR-7050). Nasce vazia — "não declarada", sem padrão (D-002); elaboração, fora do `M`.
        # **Sobe para 32 com a 166**: a `editais/0032` acrescenta à Etapa a admissão do vídeo
        # (FR-7102). Nasce `False` — "não admite" —, que é o que toda Etapa significava; elaboração,
        # fora do `M`.
        # **Sobe para 33 com a 182**: finalidade de identificação é elaboração do Edital.
        # **Sobe para 34 com a 184**: a `editais/0034` acrescenta ao Perfil a sequência de
        # convocação (FR-8627). Nasce nula — "não declara" —; elaboração, fora do `M`.
        # **Sobe para 36 com a 185**: a `editais/0035` acrescenta à Etapa a declaração de
        # publicação própria do resultado (FR-8700), e a `0036` dá ao Evento a marca da Etapa e do
        # papel (D-001). Nascem `False` e vazias — o que toda Etapa e todo Evento significavam —;
        # elaboração, fora do `M`.
        # **Sobe para 37 com a 188**: a `editais/0037` cria o Modelo de Edital — metadados que
        # apontam uma versão publicada, mutáveis e nunca excluídos (gatilho). Tabela nova, sem
        # tocar linha existente; fora de `TABELAS_APPEND_ONLY`, como o modelo de aviso.
        # **Sobe para 38 com a 199**: a `editais/0038` cria o contexto dos modelos de etapa — por
        # Edital em elaboração, qual modelo e em que contexto cada decisão crítica foi confirmada
        # (FR-10141). Tabela nova, só de rascunho e fora do conteúdo; mutável, fora do `M`.
        # **Sobe para 39 com a 204**: a `editais/0039` cria os grupos de prioridade do Edital e diz,
        # no marco, se a ordem os observa e, na Etapa, se é nela que o grupo se comprova (FR-10800,
        # FR-10811, FR-10830). Tabela nova, só de elaboração; os booleanos nascem falsos.
        # **Sobe para 40 com a 217**: a `editais/0040` diz, no Perfil, como a pessoa convocada
        # atende e em que Evento. Duas colunas com padrão constante, sem `UPDATE` de linha.
        # **Sobe para 41 com a 242**: a `editais/0041` acrescenta um valor à lista da finalidade do
        # Documento Exigido — o requerimento assinado pelo responsável. Só `choices`: nenhum DDL.
        # **Sobe para 42 com a 281**: a `editais/0042` acrescenta à lista de tipos do dado exigido a
        # data de nascimento do cadastro. Só `choices`: nenhum DDL.
        "editais": 42,
        # **Sobe para 5 com a 044**: a `inscricoes/0005` cria a lista exigida — o que foi pedido a
        # cada inscrição, gravado no envio, append-only nas duas camadas. Não é a 022 tocando o que
        # lê: é a Constituição pedindo que os documentos exigidos se **reproduzam**, em vez de se
        # recalcularem (044, FR-714, FR-715, D4).
        # **Sobe para 6 com a correção do `ValorDeFato`**: a `inscricoes/0006` dá à tabela da 015 o
        # gatilho append-only que ela nunca teve. Não cria coluna nem percorre linha: fecha a camada
        # que faltava a uma tabela que já estava em `TABELAS_APPEND_ONLY`
        # (`doc/achado-valor-de-fato-sem-gatilho.md`, decidido em 25/09 para depois da 044).
        # **Sobe para 7 com o A-03**: a `inscricoes/0007` leva ao banco a imutabilidade da Inscrição
        # enviada e dos documentos dela, que até ali só `save()` recusava. Só gatilhos, condicionais
        # ao estado — o rascunho continua mudando (`doc/parecer-a03-imutabilidade-2026-11-01.md`).
        # **Sobe para 8 com a 178**: a `inscricoes/0008` registra, em cada inscrição, qual escritor
        # compõe o comprovante — falso nas que já existiam, para que o resumo já mostrado ao
        # candidato continue conferindo (178, FR-8163, D-002). Coluna nova por catálogo, sem
        # percorrer linha: o gatilho da enviada não dispara.
        # **Sobe para 9 com a 180**: a `inscricoes/0009` dá à inscrição a data de nascimento do
        # cadastro, escrita só no envio (180, FR-8308). Nula nas que já existiam, sem percorrer
        # linha.
        # **Sobe para 10 com a 190**: a `inscricoes/0010` acrescenta o estado `CANCELADA`, o ato
        # append-only do cancelamento pela titular e o gatilho que só admite a transição quando o
        # ato existe (FR-9204 a FR-9206). Tabela nova; a enviada não é reescrita.
        # **Sobe para 11 com a 194**: a `inscricoes/0011` cria as duas tabelas append-only da
        # suspensão e da retomada das inscrições, os gatilhos delas e o que recusa a segunda
        # suspensão aberta (FR-9602, FR-9683). Só cria: nenhuma coluna em tabela existente.
        # **Sobe para 12 com a 205**: a `inscricoes/0012` acrescenta onde a pessoa mora — a espécie
        # da resposta e o município —, com a restrição que recusa meia resposta. Colunas com padrão
        # vazio, que é "não perguntado", sem percorrer linha (FR-10912, FR-10917).
        # **Sobe para 13 com a 204**: a `inscricoes/0013` acrescenta o grupo de prioridade que a
        # pessoa escolheu. Nula em toda inscrição de antes, que é "este Edital não tem grupos"
        # (FR-10807).
        # **Sobe para 14 com a 243**: a `inscricoes/0014` separa o nome civil do nome social. A
        # coluna existente muda de nome, com os valores que tem, e `nome` volta calculada pelo
        # banco. O gatilho da enviada passa a admitir só a cópia do nome social da conta
        # (FR-14502).
        "inscricoes": 15,
        # **Sobe para 3 com a 029**, e a justificativa é própria: a `processos/0003` dá ao Edital a
        # declaração do Requerimento de Matrícula — se o certame o exige, em que momento, e com que
        # texto de veracidade. Não é a 022 tocando o que lê: é outra feature, dizendo o que o
        # Edital passa a poder declarar (029, `FR-368`, `FR-407`).
        # **Sobe para 4 com a 030**: a `processos/0004` acrescenta `metodo_de_sorteio_comum` ao
        # Edital. É conteúdo normativo pela razão das colunas de elaboração dos outros apps — o
        # método do sorteio é declarado pelo Edital e alterá-lo é Retificação —, e ele mora aqui
        # porque o sorteio é um evento: a mesma extração semeia todas as listas do certame, e sete
        # Perfis declaravam a mesma regra sete vezes. A coluna nasce vazia e a migration não
        # percorre linha publicada (030, FR-429, SC-142).
        # **Sobe para 5 com a 110**: a `processos/0005` cria os gatilhos que recusam mudar o escopo
        # de Processo e de Edital depois de criados. Não acrescenta coluna nem percorre linha: é o
        # banco recusando mover um certame de unidade, o que nenhum caminho da aplicação faz
        # (110, FR-3333, `D-013`).
        # **Sobe para 6 com a 187**: a `processos/0006` acrescenta `validade` ao Edital — a regra de
        # validade do processo seletivo, anulável. Não percorre linha: todo Edital existente fica
        # "não estruturado", que é a verdade sobre ele (187, FR-8903).
        # **Sobe para 7 com a 205**: a `processos/0007` acrescenta `solicita_municipio` ao Edital —
        # se o certame pergunta em que município o candidato mora. Todo Edital existente fica com
        # "não", que é a verdade sobre ele (205, FR-10900, FR-10905).
        # E 8 com a `217`: a `processos/0008` diz, no Edital, onde a convocação é publicada.
        # E 9 com a `238`: a `processos/0009` acrescenta ao Edital o contato que ele publica. Todo
        # Edital existente fica sem contato declarado, que é a verdade sobre ele (FR-14024).
        # E 10 pela mesma `238`: a `processos/0010` acrescenta o horário de atendimento (FR-14009).
        "processos": 10,
        # **Sobe para 9 com a 054**: a `publicacoes/0009` acrescenta `signatory_appointment` à
        # `Publicacao` — o ato de nomeação de quem assina, que o fecho do Edital oficial imprime ao
        # lado do nome e do cargo. Não é a 022 tocando o que lê: é outra feature, registrando no ato
        # o que ele passa a afirmar. `ADD COLUMN` com padrão constante não reescreve linha nem
        # dispara o gatilho append-only, e as Publicações anteriores ficam com o campo vazio, que é
        # verdade — não o registraram (054, FR-991).
        # **Sobe para 10 com a 060**: a `publicacoes/0010` acrescenta à `Publicacao` as cinco
        # colunas da unidade que praticou o ato — código, sigla, nome, linhas do cabeçalho e
        # local —, congeladas no dia como o signatário. Não é a 022 tocando o que lê: é outra
        # feature, registrando no ato a unidade que o documento passou a dizer. `ADD COLUMN` com
        # padrão constante, sem reescrever linha nem disparar o gatilho append-only (060, FR-1128).
        # **Sobe para 11 com a 069**: a `publicacoes/0011` acrescenta à `Publicacao` a redação com
        # que o documento foi composto, que a página do ato de ordenação lê para dizer a frase que o
        # ato publicou (FR-1397). Não é tocar o que se lê: é outra feature, registrando no ato o que
        # ele passa a afirmar. `ADD COLUMN` com padrão 1, sem reescrever linha nem disparar o
        # gatilho append-only — e as anteriores leem 1, que é a redação que publicaram.
        # **Sobe para 12 com o A-03**: a `publicacoes/0012` dá à `Homologacao` o gatilho que recusa
        # reescrever autoria e motivo e admite só a revogação, uma vez. Não cria coluna nem percorre
        # linha (`doc/parecer-a03-imutabilidade-2026-11-01.md`).
        "publicacoes": 12,
        # **Sobe para 2 com a 036**: a `recursos/0002` cria o `AtoDeInstrucao` — o ato pelo qual a
        # autoridade anexa a **um** recurso o parecer atacado e o documento citado, para que quem
        # julga decida com o que se contesta à vista. Não é a 022 tocando o que lê: é outra feature,
        # e a tabela nasce append-only nas duas camadas que a Constituição exige — trigger e
        # privilégio ausente. Ela **não** guarda cópia de documento, nem texto de parecer, nem lista
        # de quem pode ver: o alcance é derivado do estado do recurso, e é isso que a separa de uma
        # permissão (036, FR-527, FR-528, FR-530).
        # **Sobe para 3 com a 146**: a `recursos/0003` acrescenta à `DecisaoRecurso` o detalhamento
        # da correção fixada numa Etapa com barema. Uma coluna com default `[]`, que não reescreve
        # linha nem dispara o append-only; o total segue em `pontuacao`, e a 022 lê o de sempre.
        # **Sobe para 4 com a 164**: a `recursos/0004` estende `ck_decisao_consequencia` à
        # consequência nova. A decisão continua derivando a consequência da regra publicada (018,
        # FR-059); a constraint só aceita o valor que a regra agora produz.
        # **Sobe para 5 com a 185**: a `recursos/0005` acrescenta ao Recurso a linha publicada da
        # preliminar da Etapa que ele contesta (FR-8705). Coluna anulável, sem preenchimento:
        # nenhuma linha muda, e o recurso de antes continua citando o que sempre citou.
        "recursos": 5,
        # **Sobe para 6 com a 019**: a `resultados/0006` acrescenta a quinta linha legítima de
        # `ck_resultado_origem` — o sucessor por regularização — e a fonte jurídica própria dele.
        # Não é a 022 tocando o que lê: é outra feature, e a constraint foi **estendida**, não
        # afrouxada. Admitir sucessor sem fonte destruiria a garantia que ela existe para dar
        # (019, R-005, D-008).
        # **Sobe para 7 com a 164**: a `resultados/0007` acrescenta a terceira consequência,
        # `RETIRADA_DA_RESERVA`, à constraint de valores. A constraint foi **estendida**, não
        # afrouxada: ela continua recusando todo texto que nenhuma regra produz (164, D-003).
        # **Sobe para 8 com a 165**: a `resultados/0008` acrescenta a sexta origem, `DELIBERACAO`,
        # e a tabela append-only dos pareceres. A constraint de origem foi **estendida**, e a
        # invariante de proveniência revista com a mesma força (165, FR-7065, T-006).
        # **Sobe para 9 com a 204**: a `resultados/0009` guarda no Resultado o grupo comprovado na
        # Etapa indicada (FR-10825). Nula onde nada se comprovou.
        "resultados": 9,
    }
    assert set(esperadas) == set(APPS_QUE_A_022_NAO_TOCA)
    for app, quantas in esperadas.items():
        migrations = sorted((raiz / app / "migrations").glob("[0-9]*.py"))
        assert len(migrations) == quantas, (
            f"{app} tem {len(migrations)} migrations, e a 022 não acrescenta nenhuma a ele "
            f"(FR-007). Se a mudança é legítima, ela é de outra feature — e este número sobe "
            f"junto com a justificativa."
        )


def test_a_022_nao_cria_app_com_migrations_proprias():
    """T-001: app sem modelo criaria a expectativa de que um dia terá.

    A `011` abriu app novo porque trouxe agregado; a `022` não traz nenhum. Este teste é a metade
    que a contagem acima não cobre: ela vigia os apps que existem, e este vigia o que não existe.
    """
    import pathlib as _pathlib

    raiz = _pathlib.Path(__file__).resolve().parents[2] / "processo_seletivo"

    assert not (raiz / "supervisao").exists(), (
        "a supervisão é módulo de leitura em `interface/`, e não app: ela não é dona de fato "
        "persistido algum (FR-007, T-001)."
    )
