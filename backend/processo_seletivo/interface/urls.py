from django.urls import include, path

from processo_seletivo.interface import (
    acessos,
    agenda_da_etapa,
    assistente,
    avisos,
    centro_do_edital,
    comunicados,
    diagnostico_do_ambiente,
    documentacao,
    duvidas,
    duvidas_dos_visitantes,
    edital_exportado,
    entrada_institucional,
    experimentar,
    guia_do_gps,
    habilitacao_do_assistente,
    importacao,
    inscricoes_publicadas,
    instrucao_do_recurso,
    kit_de_divulgacao,
    modelos_de_edital,
    novidades_do_gps,
    prototipo_do_assistente,
    relatorio,
    reprogramacao,
    resultados_da_etapa,
    servico_de_ia,
    suspensao,
    trilha_da_unidade,
    unidades,
    verificacao,
    views,
    views_confirmar_vagas,
    views_da_equipe,
    views_da_nao_preenchida,
    views_da_sequencia,
    views_depois_da_vaga,
    views_formalizacao,
)

app_name = "interface"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("identificar", views.identificar, name="identificar"),
    path("sair", views.sair, name="sair"),
    path(
        "processos/<uuid:processo_id>/editais/<uuid:edital_id>/coincidencias/",
        include("processo_seletivo.coincidencias.urls"),
    ),
    # A escolha de identidades da demonstração, em etapa própria da página de acesso (075). O envio
    # continua indo a `identificar`, como sempre foi.
    path(
        "identificar/demonstracao",
        views.identificar_demonstracao,
        name="identificar-demonstracao",
    ),
    # A entrada institucional (106): a ida ao provedor, o retorno dele e a troca da unidade ativa.
    # Nenhuma tem template — respondem redirecionamento, a página de entrada não configurada ou a
    # recusa do domínio (`D-012`).
    path("entrar/institucional", entrada_institucional.entrar, name="entrar-institucional"),
    path(
        "entrar/institucional/retorno",
        views.retorno_institucional,
        name="retorno-institucional",
    ),
    path("unidade-ativa", views.unidade_ativa, name="unidade-ativa"),
    # A gestão de acessos pela interface (107): quem entrou sem acesso, e os dois níveis de
    # administração, servidos pelas mesmas views (`D-002`).
    path("sem-acesso", acessos.sem_acesso, name="sem-acesso"),
    # A designação para a formalização (117, US2), ao lado dos vínculos da unidade: a mesma
    # capacidade, `acesso:gerir`, concede o papel e designa o Edital (D-013).
    path("acessos/formalizacao", acessos.formalizacao, name="acessos-formalizacao"),
    path(
        "acessos/formalizacao/<uuid:designacao_id>/revogar",
        acessos.revogar_designacao,
        name="acessos-formalizacao-revogar",
    ),
    # A página do setor que formaliza (117, US3 e US4). Seção própria da barra, e não filha do
    # Edital: o setor não alcança o resto do Edital, e o endereço não deve sugerir que alcança.
    path("formalizacao/", views_formalizacao.lista, name="formalizacao"),
    path(
        "formalizacao/editais/<uuid:edital_id>",
        views_formalizacao.edital,
        name="formalizacao-edital",
    ),
    # A pessoa apta, com os documentos e o leitor ao lado (218, FR-12230).
    path(
        "formalizacao/editais/<uuid:edital_id>/pessoas/<uuid:inscricao_id>",
        views_formalizacao.pessoa,
        name="formalizacao-pessoa",
    ),
    path(
        "formalizacao/editais/<uuid:edital_id>/pessoas/<uuid:inscricao_id>/documentos/"
        "<str:origem>/<uuid:objeto_id>",
        views_formalizacao.documento,
        name="formalizacao-documento",
    ),
    path(
        "formalizacao/editais/<uuid:edital_id>/verificar",
        views_formalizacao.verificar,
        name="formalizacao-verificar",
    ),
    path(
        "formalizacao/editais/<uuid:edital_id>/baixar",
        views_formalizacao.baixar,
        name="formalizacao-baixar",
    ),
    path(
        "formalizacao/editais/<uuid:edital_id>/pessoas/<uuid:inscricao_id>/exportar",
        views_formalizacao.exportar_pessoa,
        name="formalizacao-exportar-pessoa",
    ),
    path("acessos", acessos.lista, {"nivel": "unidade"}, name="acessos"),
    # Por que a pessoa entra, e a suspensão só nesta unidade (249).
    path("acessos/pessoas/<str:identificador>", acessos.pessoa_na_unidade, name="acessos-pessoa"),
    path(
        "acessos/pessoas/<str:identificador>/suspender",
        acessos.suspender_na_unidade,
        name="acessos-pessoa-suspender",
    ),
    path(
        "acessos/pessoas/<str:identificador>/reverter",
        acessos.reverter_na_unidade,
        name="acessos-pessoa-reverter",
    ),
    path("acessos/conceder", acessos.conceder, {"nivel": "unidade"}, name="acessos-conceder"),
    # Todos os papéis de uma pessoa na unidade, de uma vez: marcar concede, desmarcar revoga (254).
    path(
        "acessos/pessoas/<str:identificador>/papeis",
        acessos.papeis_da_pessoa,
        name="acessos-pessoa-papeis",
    ),
    path(
        "administracao-de-acessos",
        acessos.lista,
        {"nivel": "institucional"},
        name="administracao-de-acessos",
    ),
    path(
        "administracao-de-acessos/conceder",
        acessos.conceder,
        {"nivel": "institucional"},
        name="administracao-de-acessos-conceder",
    ),
    path(
        "administracao-de-acessos/vinculos/<uuid:vinculo_id>/revogar",
        acessos.revogar,
        {"nivel": "institucional"},
        name="administracao-de-acessos-revogar",
    ),
    # A suspensão e a reativação de pessoa (107, incremento 2): só do nível institucional.
    path(
        "administracao-de-acessos/pessoas",
        acessos.pessoas,
        name="administracao-de-acessos-pessoas",
    ),
    path(
        "administracao-de-acessos/pessoas/<str:identificador>/suspender",
        acessos.suspender,
        name="administracao-de-acessos-suspender",
    ),
    path(
        "administracao-de-acessos/pessoas/<str:identificador>/reativar",
        acessos.reativar,
        name="administracao-de-acessos-reativar",
    ),
    # O registro de Unidades (110), do Administrador institucional. A ficha mora sob `unidades/`, e
    # não direto sob a raiz da seção, para que nenhum código de unidade colida com `cadastrar`.
    path("administracao-de-unidades", unidades.lista, name="unidades"),
    path("administracao-de-unidades/cadastrar", unidades.cadastrar, name="unidade-cadastrar"),
    path("administracao-de-unidades/unidades/<str:codigo>", unidades.ficha, name="unidade"),
    path(
        "administracao-de-unidades/unidades/<str:codigo>/editar",
        unidades.editar,
        name="unidade-editar",
    ),
    path(
        "administracao-de-unidades/unidades/<str:codigo>/desativar",
        unidades.desativar,
        name="unidade-desativar",
    ),
    path(
        "administracao-de-unidades/unidades/<str:codigo>/reativar",
        unidades.reativar,
        name="unidade-reativar",
    ),
    # A habilitação do assistente (170), do Administrador institucional, ao lado de Unidades. O
    # piloto é um por implantação; a página pública, por Edital (Q-1).
    path(
        "administracao-do-assistente",
        habilitacao_do_assistente.pagina,
        name="administracao-do-assistente",
    ),
    path(
        "administracao-do-assistente/piloto/<str:ato>",
        habilitacao_do_assistente.piloto,
        name="administracao-do-assistente-piloto",
    ),
    path(
        "administracao-do-assistente/editais/<uuid:edital_id>/<str:ato>",
        habilitacao_do_assistente.pagina_publica,
        name="administracao-do-assistente-edital",
    ),
    # O serviço de IA (252): os três passos da configuração e os dois gestos sobre o que está em
    # uso. Dentro da administração do assistente, sem item novo na barra.
    path(
        "administracao-do-assistente/servico/conexao",
        servico_de_ia.conexao,
        name="servico-de-ia-conexao",
    ),
    path(
        "administracao-do-assistente/servico/conexao/<uuid:chave_id>/modelo",
        servico_de_ia.modelo,
        name="servico-de-ia-modelo",
    ),
    path(
        "administracao-do-assistente/servico/conferencias/<uuid:conferencia_id>",
        servico_de_ia.conferencia,
        name="servico-de-ia-conferencia",
    ),
    path(
        "administracao-do-assistente/servico/conferencias/<uuid:conferencia_id>/avancar",
        servico_de_ia.avancar,
        name="servico-de-ia-avancar",
    ),
    path(
        "administracao-do-assistente/servico/conferir",
        servico_de_ia.conferir_de_novo,
        name="servico-de-ia-conferir",
    ),
    path(
        "administracao-do-assistente/servico/abandonar",
        servico_de_ia.abandonar,
        name="servico-de-ia-abandonar",
    ),
    path(
        "administracao-do-assistente/servico/chave",
        servico_de_ia.chave,
        name="servico-de-ia-chave",
    ),
    path(
        "administracao-do-assistente/servico/limites",
        servico_de_ia.limites,
        name="servico-de-ia-limites",
    ),
    # Experimentar o assistente (253): a conversa do administrador consigo mesmo. O endereço de uma
    # conversa só responde ao dono dela.
    path("administracao-do-assistente/experimentar", experimentar.inicio, name="experimentar"),
    path(
        "administracao-do-assistente/experimentar/compatibilidade",
        experimentar.compatibilidade_dos_editais,
        name="experimentar-compatibilidade",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>",
        experimentar.conversa,
        name="experimento",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>/perguntar",
        experimentar.perguntar,
        name="experimento-perguntar",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>/sugestao",
        experimentar.sugestao,
        name="experimento-sugestao",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>/nova",
        experimentar.nova,
        name="experimento-nova",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>/apagar",
        experimentar.apagar,
        name="experimento-apagar",
    ),
    path(
        "administracao-do-assistente/experimentar/<uuid:experimento_id>/trocas/<int:ordem>/repetir",
        experimentar.repetir,
        name="experimento-repetir",
    ),
    # O diagnóstico do ambiente (224), do Administrador institucional, ao lado de Unidades e do
    # Assistente do Edital. A página só lê; os três gestos são POST, e cada um grava na trilha.
    path(
        "administracao-do-ambiente",
        diagnostico_do_ambiente.pagina_do_diagnostico,
        name="diagnostico-do-ambiente",
    ),
    path(
        "administracao-do-ambiente/verificar",
        diagnostico_do_ambiente.verificar,
        name="diagnostico-do-ambiente-verificar",
    ),
    path(
        "administracao-do-ambiente/mensagem-de-teste",
        diagnostico_do_ambiente.mensagem,
        name="diagnostico-do-ambiente-mensagem",
    ),
    path(
        "administracao-do-ambiente/mensagens-de-teste/<uuid:mensagem_id>/recebimento",
        diagnostico_do_ambiente.recebimento,
        name="diagnostico-do-ambiente-recebimento",
    ),
    # A trilha da unidade (108): só leitura, sem identificador no endereço — a unidade é a do ator.
    path("trilha-da-unidade", trilha_da_unidade.trilha_da_unidade, name="trilha-da-unidade"),
    path("visao-geral", views.visao_geral, name="visao-geral"),
    # A central de captação (232). Por `include`, e não por import: a app é ponta.
    path("central-de-captacao/", include("processo_seletivo.captacao.urls")),
    # O Apoio ao atendimento (236): a consulta de quem responde ao e-mail do Edital.
    path("apoio-ao-atendimento/", include("processo_seletivo.apoio.urls")),
    # A Agenda dos Editais (101): só leitura, as duas visualizações na mesma rota.
    path("agenda", views.agenda, name="agenda"),
    # As Novidades do GPS (168): o que mudou no produto, e o que a identidade ainda não viu.
    path("novidades", novidades_do_gps.novidades, name="novidades"),
    # O Guia do GPS (203): "como faço", tarefa a tarefa. Lê o arquivo da release, e nada grava.
    path("guia", guia_do_gps.guia, name="guia"),
    # A Visão do Sistema (105). **Com barra no fim**, ao contrário das vizinhas: o manual pede os
    # arquivos dele por endereço relativo (`assets/style.css`), e sem a barra o navegador os
    # procuraria em `/gestao/assets/`.
    # A orientação do arquivo de configuração e os downloads da skill (183, FR-8552, FR-8555).
    path(
        "arquivo-de-configuracao/",
        importacao.arquivo_de_configuracao,
        name="arquivo-de-configuracao",
    ),
    path(
        "arquivo-de-configuracao/<str:arquivo>",
        importacao.arquivo_de_configuracao_baixar,
        name="arquivo-de-configuracao-baixar",
    ),
    path("documentacao/", documentacao.visao_do_sistema, name="documentacao"),
    path(
        "documentacao/<path:arquivo>",
        documentacao.visao_do_sistema,
        name="documentacao-arquivo",
    ),
    # O relatório consolidado da unidade (100): a escolha do conjunto, a camada executiva e o PDF,
    # sob a porta da Visão Geral, de onde ele parte.
    path(
        "visao-geral/relatorio",
        relatorio.relatorio_consolidado_escolha,
        name="relatorio-consolidado",
    ),
    path(
        "visao-geral/relatorio/conjunto",
        relatorio.relatorio_consolidado,
        name="relatorio-consolidado-ver",
    ),
    path(
        "visao-geral/relatorio/pdf",
        relatorio.emitir_relatorio_consolidado,
        name="relatorio-consolidado-pdf",
    ),
    # As autoridades da unidade (060): de topo, como a visão geral, porque não pertencem a Processo
    # nenhum — respondem pelos atos de todos os da unidade.
    path("autoridades", views.autoridades, name="autoridades"),
    path("processos/criar", views.criar_processo, name="processo-criar"),
    path("processos/<uuid:processo_id>/", views.processo_detalhe, name="processo-detalhe"),
    path(
        "processos/<uuid:processo_id>/editais/criar",
        views.criar_edital,
        name="edital-criar",
    ),
    path(
        "processos/<uuid:processo_id>/atos/<slug:acao>",
        views.praticar_ato_processo,
        name="processo-ato",
    ),
    # A supervisão do Processo (022). Pende do Processo, e não do Edital, porque é justamente o
    # nível que não existia: a soma acima do Edital e o tempo acima de todos (FR-001).
    path(
        "processos/<uuid:processo_id>/supervisao",
        views.supervisao,
        name="supervisao",
    ),
    # A página do Edital: o Centro de Controle quando há andamento, o detalhe quando não (138).
    path("editais/<uuid:edital_id>/", views.detalhe, name="detalhe"),
    # O endereço do Centro na `136`, que agora leva à página do Edital com a mesma consulta (138).
    path(
        "editais/<uuid:edital_id>/centro/",
        centro_do_edital.centro_do_edital,
        name="centro-do-edital",
    ),
    # O detalhe de antes, por um ciclo, alcançado por um link só no Centro (138, D-004).
    path(
        "editais/<uuid:edital_id>/pagina-anterior/",
        views.pagina_anterior,
        name="pagina-anterior",
    ),
    # A validação interna das respostas do assistente de dúvidas (070). Só leitura, por GET, no
    # alcance da página do Edital (`D-010`); nenhuma rota pública nesta fase (`D-001`).
    path(
        "editais/<uuid:edital_id>/duvidas/",
        duvidas.respostas_do_assistente,
        name="duvidas",
    ),
    # O que os visitantes perguntaram na página pública, para quem gere a comissão (258).
    path(
        "editais/<uuid:edital_id>/duvidas-dos-visitantes",
        duvidas_dos_visitantes.duvidas_dos_visitantes,
        name="duvidas-dos-visitantes",
    ),
    # O piloto interno do assistente do Edital (071): a pergunta livre, com a permissão própria
    # além do alcance da página do Edital (`FR-1460`). Nenhuma rota pública (`FR-1462`).
    path(
        "editais/<uuid:edital_id>/assistente/",
        assistente.conversar,
        name="assistente",
    ),
    path(
        "editais/<uuid:edital_id>/assistente/nova/",
        assistente.nova_conversa,
        name="assistente-nova",
    ),
    # O protótipo do painel de dúvidas (Fase C), com o mesmo acesso do piloto: a experiência se
    # avalia aqui, e não numa rota que o candidato alcance.
    path(
        "editais/<uuid:edital_id>/assistente/prototipo/",
        prototipo_do_assistente.prototipo,
        name="assistente-prototipo",
    ),
    path(
        "editais/<uuid:edital_id>/assistente/prototipo/perguntar",
        prototipo_do_assistente.prototipo_perguntar,
        name="assistente-prototipo-perguntar",
    ),
    path(
        "editais/<uuid:edital_id>/assistente/prototipo/sugestao",
        prototipo_do_assistente.prototipo_sugestao,
        name="assistente-prototipo-sugestao",
    ),
    path(
        "editais/<uuid:edital_id>/assistente/prototipo/nova",
        prototipo_do_assistente.prototipo_nova,
        name="assistente-prototipo-nova",
    ),
    path("editais/<uuid:edital_id>/compor", views.compor, name="compor"),
    path("editais/<uuid:edital_id>/compor/<slug:etapa>", views.compor_etapa, name="compor-etapa"),
    # Partir de um Edital anterior (023). Fora do POST da etapa porque não é gravação de etapa:
    # é um ato só, sobre um rascunho que precisa estar vazio.
    path("editais/<uuid:edital_id>/reaproveitar", views.reaproveitar, name="reaproveitar"),
    # Reprogramar o Cronograma do rascunho (244): ver, calcular e gravar, numa rota só. Fora do POST
    # da etapa porque é opcional: quem não a abre não encontra diferença nenhuma no passo.
    path(
        "editais/<uuid:edital_id>/reprogramar-cronograma",
        reprogramacao.reprogramar,
        name="reprogramar-cronograma",
    ),
    # Partir de um arquivo de configuração (183): escolher e conferir, confirmar, e marcar um item
    # da importação como conferido. Fora do POST da etapa pela razão do reaproveitamento.
    path("editais/<uuid:edital_id>/importar", importacao.importar, name="importar"),
    # O Edital exportado de outra instalação (255): a mesma porta de entrada, que reconhece o tipo
    # do arquivo; a confirmação tem endereço próprio porque recebe o arquivo de novo (D-004).
    path(
        "editais/<uuid:edital_id>/importar/exportado",
        edital_exportado.confirmar,
        name="importar-exportado",
    ),
    # Exportar a configuração do Edital publicado ou encerrado (255): a página e, por POST, o
    # arquivo. Fora da porta do não publicado: só existe para Edital já publicado.
    path("editais/<uuid:edital_id>/exportar", edital_exportado.exportar, name="exportar-edital"),
    path(
        "editais/<uuid:edital_id>/importar/confirmar",
        importacao.importar_confirmar,
        name="importar-confirmar",
    ),
    path(
        "editais/<uuid:edital_id>/importacao/conferir-item",
        importacao.importacao_conferir_item,
        name="importacao-conferir-item",
    ),
    path("editais/<uuid:edital_id>/previa", views.previa, name="previa"),
    path(
        "editais/<uuid:edital_id>/previa/documento",
        views.previa_documento,
        name="previa-documento",
    ),
    path("editais/<uuid:edital_id>/atos/<slug:acao>", views.praticar_ato, name="ato"),
    path("editais/<uuid:edital_id>/retificar", views.retificar, name="retificar"),
    # As cinco operações sobre a coleção de Anexos, e o download do artefato antes da publicação.
    # A coleção não viaja no `replace_draft`, então não passa pelo POST da etapa (020, R-006).
    path("editais/<uuid:edital_id>/anexos", views.anexos_acao, name="anexos"),
    path(
        "editais/<uuid:edital_id>/anexos/<uuid:anexo_id>/arquivo",
        views.anexo_do_rascunho,
        name="anexo-arquivo",
    ),
    path("editais/<uuid:edital_id>/auditoria", views.auditoria, name="auditoria"),
    # O relatório do Edital (099): a página que lê e o envio que emite o PDF. A emissão é `POST`
    # porque fica registrada na trilha (FR-2515).
    path(
        "editais/<uuid:edital_id>/relatorio",
        relatorio.relatorio,
        name="relatorio-do-edital",
    ),
    path(
        "editais/<uuid:edital_id>/relatorio/pdf",
        relatorio.emitir,
        name="relatorio-do-edital-pdf",
    ),
    # O kit de divulgação (111): a tela que lê e o envio que exporta. Exportar é `POST` porque fica
    # registrado na trilha (FR-3435, FR-3436).
    path(
        "editais/<uuid:edital_id>/kit-de-divulgacao/",
        kit_de_divulgacao.kit,
        name="kit-de-divulgacao",
    ),
    # A prévia da peça (111, `D-014`): o PNG que a tela mostra, por GET e sem registro.
    path(
        "editais/<uuid:edital_id>/kit-de-divulgacao/previa.png",
        kit_de_divulgacao.previa,
        name="kit-de-divulgacao-previa",
    ),
    path(
        "editais/<uuid:edital_id>/kit-de-divulgacao/exportar/<str:formato>",
        kit_de_divulgacao.exportar,
        name="kit-de-divulgacao-exportar",
    ),
    # A definição dos documentos para a formalização (117, US1): na condução, pela presidência ou
    # por `comissao:gerir`; o auditor lê.
    path(
        "editais/<uuid:edital_id>/formalizacao",
        views_formalizacao.definicao,
        name="formalizacao-definicao",
    ),
    # Designar e revogar na mesma tela, pela presidência do Processo (117, revisão de 12/11, D-025):
    # filhas da definição, porque é ali que a presidência vê quem acessa os documentos (UX-700).
    path(
        "editais/<uuid:edital_id>/formalizacao/designar",
        views_formalizacao.designar_na_definicao,
        name="formalizacao-designar",
    ),
    path(
        "editais/<uuid:edital_id>/formalizacao/designacoes/<uuid:designacao_id>/revogar",
        views_formalizacao.revogar_na_definicao,
        name="formalizacao-designacao-revogar",
    ),
    # A exportação de matrículas (031). Pende do **Edital**, e não do marco: o que se exporta é o
    # conjunto de pessoas que vai se matricular naquele certame, e a população — convocados de um
    # marco, ou um resultado divulgado — é escolhida **dentro** da tela, porque é a escolha que a
    # `FR-433` obriga a ser explícita. Pendurá-la no marco faria a URL já escolher por quem abre.
    path(
        "editais/<uuid:edital_id>/matriculas",
        views.exportar_matriculas,
        name="exportar-matriculas",
    ),
    path(
        "editais/<uuid:edital_id>/inscricoes",
        views.inscricoes_recebidas,
        name="inscricoes",
    ),
    # A publicação das inscrições (148): histórico, próximo ato, prévia e confirmação numa tela só
    # (UX-460). A porta é a da divulgação de resultado — publicar é de quem divulga; a auditoria lê.
    path(
        "editais/<uuid:edital_id>/inscricoes/publicacoes",
        inscricoes_publicadas.publicacoes_das_inscricoes,
        name="publicacoes-das-inscricoes",
    ),
    path(
        "editais/<uuid:edital_id>/etapas/<uuid:etapa_id>/resultado",
        resultados_da_etapa.publicar,
        name="publicar-resultado-da-etapa",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/",
        views.inscricao_recebida,
        name="inscricao-recebida",
    ),
    # A conferência de identidade (180, D-002): só `POST`, e sem página com endereço próprio — a
    # revelação do CPF completo e da data não fica no histórico do navegador.
    path(
        "inscricoes/<uuid:inscricao_id>/conferir-identidade",
        views.conferir_identidade,
        name="conferir-identidade",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/documentos/<uuid:requirement_id>",
        views.documento_da_inscricao,
        name="documento-da-inscricao",
    ),
    path(
        "retificacoes/<uuid:retificacao_id>/",
        views.retificacao_detalhe,
        name="retificacao-detalhe",
    ),
    # A edição do mesmo registro (103, FR-2716): a devolvida volta a ser editável pela tela, e não
    # só pela API.
    path(
        "retificacoes/<uuid:retificacao_id>/editar",
        views.retificacao_editar,
        name="retificacao-editar",
    ),
    path(
        "retificacoes/<uuid:retificacao_id>/atos/<slug:acao>",
        views.praticar_ato_retificacao,
        name="retificacao-ato",
    ),
    # Escopado ao Edital: a linha de Etapa precisa dos Eventos daquele Cronograma para oferecer
    # o vínculo. Os demais fragmentos não dependem de conteúdo e continuam sem escopo.
    path(
        "editais/<uuid:edital_id>/fragmentos/etapa",
        views.fragmento_etapa,
        name="fragmento-etapa",
    ),
    # A linha do barema (146): escopada ao Edital pela lista de documentos que ela oferece, e à
    # Etapa pelo índice do cartão, que compõe o nome de cada campo.
    path(
        "editais/<uuid:edital_id>/fragmentos/etapa/<str:indice>/criterio",
        views.fragmento_criterio_de_avaliacao,
        name="fragmento-criterio-de-avaliacao",
    ),
    path(
        "editais/<uuid:edital_id>/fragmentos/documento",
        views.fragmento_documento,
        name="fragmento-documento",
    ),
    path("fragmentos/perfil", views.fragmento_perfil, name="fragmento-perfil"),
    # O índice do Perfil vai na rota porque os campos da modalidade são nomeados por ele:
    # `modalidade-<perfil>-<n>-…`. Sem isso a linha nova não saberia a que Perfil pertence.
    path(
        "fragmentos/perfil/<str:indice>/modalidade",
        views.fragmento_modalidade,
        name="fragmento-modalidade",
    ),
    # Duplicar lê o Perfil de índice `indice` da tela e devolve outro (043).
    path(
        "fragmentos/perfil/<str:indice>/duplicar",
        views.fragmento_perfil_duplicado,
        name="fragmento-perfil-duplicado",
    ),
    # Conferir o concurso na Caixa, sob demanda: na composição e na tela do sorteio (116).
    path(
        "fragmentos/leitura-do-sorteio",
        views.fragmento_leitura_do_sorteio,
        name="fragmento-leitura-do-sorteio",
    ),
    path(
        "fragmentos/conferir-referencia",
        views.fragmento_conferir_referencia,
        name="fragmento-conferir-referencia",
    ),
    path(
        "fragmentos/perfil/<str:indice>/quadro",
        views.fragmento_quadro,
        name="fragmento-quadro",
    ),
    # O marco segue o mesmo esquema da modalidade, e o critério vai um nível mais fundo: os
    # campos dele são `criterio-<perfil>-<marco>-<n>-…`, e sem os dois índices na rota a linha nova
    # não saberia a que marco de que Perfil pertence.
    path(
        "fragmentos/perfil/<str:indice>/fato",
        views.fragmento_fato,
        name="fragmento-fato",
    ),
    path(
        "fragmentos/perfil/<str:indice>/marco",
        views.fragmento_marco,
        name="fragmento-marco",
    ),
    path(
        "fragmentos/perfil/<str:indice>/marco/<str:sub>/recompor",
        views.fragmento_marco_recomposto,
        name="fragmento-marco-recomposto",
    ),
    path(
        "fragmentos/perfil/<str:indice>/marco/<str:sub>/previa",
        views.fragmento_previa_da_classificacao,
        name="fragmento-previa-da-classificacao",
    ),
    path(
        "fragmentos/previa-da-classificacao/fechar",
        views.fragmento_previa_da_classificacao_fechar,
        name="fragmento-previa-da-classificacao-fechar",
    ),
    path(
        "fragmentos/perfil/<str:indice>/marco/<str:sub>/criterio",
        views.fragmento_criterio,
        name="fragmento-criterio",
    ),
    path("fragmentos/evento", views.fragmento_evento, name="fragmento-evento"),
    path("fragmentos/grupo", views.fragmento_grupo, name="fragmento-grupo"),
    path(
        "fragmentos/retificacao/perfil",
        views.fragmento_retificacao_perfil,
        name="fragmento-retificacao-perfil",
    ),
    path(
        "fragmentos/retificacao/evento",
        views.fragmento_retificacao_evento,
        name="fragmento-retificacao-evento",
    ),
    path(
        "fragmentos/retificacao/anexo",
        views.fragmento_retificacao_anexo,
        name="fragmento-retificacao-anexo",
    ),
    # Escopada ao Edital porque os dois campos de escolha da linha — Perfil e lista de
    # concorrência — saem do conteúdo vigente **daquele** Edital, como no fragmento da Etapa.
    path(
        "fragmentos/retificacao/<uuid:edital_id>/linha-do-quadro",
        views.fragmento_retificacao_linha_do_quadro,
        name="fragmento-retificacao-linha-do-quadro",
    ),
    # A Modalidade acrescentada (048), escopada ao Edital pela mesma razão.
    path(
        "fragmentos/retificacao/<uuid:edital_id>/modalidade",
        views.fragmento_retificacao_modalidade,
        name="fragmento-retificacao-modalidade",
    ),
    # O critério de desempate acrescentado (048), escopado ao Edital pela mesma razão.
    path(
        "fragmentos/retificacao/<uuid:edital_id>/criterio",
        views.fragmento_retificacao_criterio,
        name="fragmento-retificacao-criterio",
    ),
    path(
        "editais/<uuid:edital_id>/fragmentos/retificacao/criterio-de-avaliacao",
        views.fragmento_retificacao_criterio_de_avaliacao,
        name="fragmento-retificacao-criterio-de-avaliacao",
    ),
    path(
        "editais/<uuid:edital_id>/fragmentos/retificacao/periodos-do-resultado",
        views.fragmento_retificacao_periodos_do_resultado,
        name="fragmento-retificacao-periodos-do-resultado",
    ),
    path("fragmentos/remover", views.fragmento_remover, name="fragmento-remover"),
    # A organização do trabalho (011). Nenhuma rota usa `etapas/` como segmento: a palavra já
    # significa "passo do compositor" em `editais/<uuid>/compor/<slug:etapa>` (D-009, D-015).
    # Equipe do Processo (250): uma página no lugar de Comissão e Alocação por Etapa. O nome da rota
    # continua `comissao`, que as outras telas citam; os endereços antigos levam a ela.
    path("processos/<uuid:processo_id>/equipe", views_da_equipe.pagina, name="comissao"),
    path(
        "processos/<uuid:processo_id>/comissao",
        views_da_equipe.endereco_antigo,
        name="comissao-antiga",
    ),
    path(
        "processos/<uuid:processo_id>/alocacoes",
        views_da_equipe.endereco_antigo,
        name="alocacoes-antiga",
    ),
    path(
        "processos/<uuid:processo_id>/auditoria",
        views.auditoria_da_comissao,
        name="auditoria-comissao",
    ),
    # A execução do trabalho (012). O segmento é `distribuicao`, e não `etapas`, pela restrição
    # de vocabulário que a 011 fixou: `etapa` já significa "passo do compositor" em `compor/`.
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>",
        views.distribuicao,
        name="distribuicao",
    ),
    # A agenda da Etapa (167): configurar, montar, conferir e publicar. Segmento próprio,
    # `agenda-da-etapa`, e nunca `agenda`, que é a Agenda dos Editais da 101 (T-001); sem `etapas/`,
    # pela decisão de rotas da 011. A porta é a da Distribuição, e as recusas estão no contrato.
    *[
        path(
            f"editais/<uuid:edital_id>/agenda-da-etapa/<uuid:etapa_id>/{segmento}",
            view,
            name=f"agenda-{segmento}",
        )
        for segmento, view in (
            ("configurar", agenda_da_etapa.configurar),
            ("capacidade", agenda_da_etapa.capacidade),
            ("montar", agenda_da_etapa.montar),
            ("painel", agenda_da_etapa.painel),
            ("preencher", agenda_da_etapa.preencher),
            ("agendar", agenda_da_etapa.agendar),
            ("liberar", agenda_da_etapa.liberar),
            ("conferir", agenda_da_etapa.conferir),
            ("publicar", agenda_da_etapa.publicar),
            ("publicada", agenda_da_etapa.publicada),
            ("reenviar", agenda_da_etapa.reenviar),
            ("avisar-avaliadores", agenda_da_etapa.avisar_avaliadores),
        )
    ],
    # Os atos individuais depois da publicação (entrega C): uma pessoa por vez, pela inscrição.
    # `remarcar` é também a inclusão de quem não tem horário publicado (contracts/telas.md).
    *[
        path(
            f"editais/<uuid:edital_id>/agenda-da-etapa/<uuid:etapa_id>/{segmento}/"
            "<uuid:inscricao_id>",
            view,
            name=f"agenda-{segmento}",
        )
        for segmento, view in (
            ("remarcar", agenda_da_etapa.remarcar),
            ("cancelar", agenda_da_etapa.cancelar),
        )
    ],
    # A consequência do trabalho (013). Pende do mesmo caminho da organização da Etapa, porque é
    # dali que ela é alcançada e porque a autorização é a mesma.
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/consolidar",
        views.consolidar_resultados,
        name="consolidar-resultados",
    ),
    # O encaminhamento à entrevista ao vivo (166): o vídeo não confirmou, e só confirma (R-11).
    # Pende da consolidação, porque é ela que separa quem encaminhar, e a porta é a mesma.
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/encaminhar",
        verificacao.encaminhar,
        name="encaminhar-ao-vivo",
    ),
    # O desfecho de quem não foi avaliado (D-1). Página própria, e não um botão a mais na
    # distribuição: o ato tem conteúdo próprio — o motivo constatado —, elimina e não se desfaz.
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/ocorrencia",
        views.registrar_ocorrencia,
        name="registrar-ocorrencia",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/remover",
        views.remover_atribuicao,
        name="distribuicao-remover",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/selecao",
        views.selecao_da_distribuicao,
        name="distribuicao-selecao",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/impedimentos",
        views.impedimentos,
        name="impedimentos",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/reabrir",
        views.reabrir_avaliacao,
        name="reabrir-avaliacao",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/trilha",
        views.trilha_da_avaliacao,
        name="trilha-da-avaliacao",
    ),
    # A preservação de FR-094 só é preservação se for consultável (FR-091). A porta é a mesma da
    # trilha — presidência ou auditoria —, porque são os dois que respondem a recurso.
    # A consulta do Resultado. Mesma porta das conclusões preservadas — presidência e auditoria —,
    # porque são as duas que respondem a recurso.
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/resultados",
        views.resultados_da_etapa,
        name="resultados-da-etapa",
    ),
    # A classificação pende do marco publicado, e não de uma Etapa isolada: o mesmo ato serve
    # tanto ao marco intermediário quanto à combinação final de várias Etapas (015, D-001).
    # O percurso de uma pessoa (230). Pende do Edital, e não do marco: atravessa todos.
    path(
        "editais/<uuid:edital_id>/percursos/<uuid:inscricao_id>",
        views.percurso_da_inscricao,
        name="percurso",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>",
        views.ordenacao,
        name="ordenacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/emitir",
        views.emitir_ordenacao,
        name="emitir-ordenacao",
    ),
    # A leitura de um corte pela identidade dele, sucedido ou vigente (014, UX-024). Pende do
    # Edital, e não do marco: o corte histórico continua legível depois de a Retificação remover o
    # marco da versão vigente, e exigir o marco na rota a tornaria inalcançável justamente aí.
    path(
        "editais/<uuid:edital_id>/cortes/<uuid:corte_id>",
        views.corte_historico,
        name="corte-historico",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/atos/<uuid:ato_id>",
        views.ato_de_ordenacao,
        name="ato-de-ordenacao",
    ),
    # O corte (014). Pende do **marco**, como as da 015 e as do sorteio, e o recorte vem em
    # `?lista=`: um marco de cotas tem três, e cada um tem a sua faixa. O GET calcula e mostra, e
    # não grava nada — abrir a tela não pode mudar quem participa da Etapa seguinte (FR-190).
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/corte",
        views.corte,
        name="corte",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/corte/emitir",
        views.emitir_corte_view,
        name="emitir-corte",
    ),
    # A ocupação (016). Pende do **marco**, como as da 015, do corte e do sorteio, porque é o
    # recorte que ela lista: um marco com cotas tem três recortes, e cada um tem o seu número.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao",
        views.ocupacao,
        name="ocupacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/apurar",
        views.emitir_apuracao_view,
        name="emitir-apuracao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/faixa-seguinte",
        views.causar_faixa_view,
        name="causar-faixa",
    ),
    # A vaga acrescida depois da publicação e o ato que a desfaz (097). Pendem da ocupação porque
    # mudam o número dela, e cada uma tem dois passos na mesma rota — sem `confirmar`, a
    # conferência; com ele, o ato —, como a emissão da ordem.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/acrescentar-vagas",
        views.acrescentar_vagas_view,
        name="acrescentar-vagas",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/desfazer-acrescimo",
        views.desfazer_acrescimo_view,
        name="desfazer-acrescimo",
    ),
    # A sequência de convocação, o acréscimo do Perfil, o desfazimento do lote, a história e a
    # chamada feita fora do sistema (184). Pendem da ocupação pela razão do acréscimo da `097`:
    # mudam as vagas dos recortes que ela mostra.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/sequencia",
        views_da_sequencia.sequencia,
        name="sequencia-de-convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/historia",
        views_da_sequencia.historia,
        name="historia-externa",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/acrescimo-no-perfil",
        views_da_sequencia.acrescimo_no_perfil,
        name="acrescimo-no-perfil",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/desfazer-lote",
        views_da_sequencia.desfazer_lote,
        name="desfazer-lote",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/chamada-externa",
        views_da_sequencia.chamada_externa,
        name="chamada-externa",
    ),
    # A destinação da vaga à ampla, a declaração de não preenchida e o desfazimento de cada uma
    # (155, FR-6308, FR-6323, FR-6334). Pendem da ocupação, onde a situação é dita, e têm os dois
    # passos na mesma rota, como o acréscimo.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/destinar-vaga",
        views_da_nao_preenchida.destinar_vaga,
        name="destinar-vaga",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/desfazer-destinacao",
        views_da_nao_preenchida.desfazer_destinacao,
        name="desfazer-destinacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/declarar-nao-preenchida",
        views_da_nao_preenchida.declarar_nao_preenchida,
        name="declarar-nao-preenchida",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/desfazer-nao-preenchida",
        views_da_nao_preenchida.desfazer_nao_preenchida,
        name="desfazer-nao-preenchida",
    ),
    # O histórico de um recorte (016, FR-259). O caminho **carrega** o marco, como a leitura, e o
    # recorte vem em `?lista=`: o que se lista é a **série** de um recorte, e é ela que o recorte
    # identifica.
    #
    # **Carregar não é resolver, e é aqui que a distinção importa.** A view não chama
    # `_perfil_do_marco`, que levanta 404 quando o marco não está na versão vigente: uma Retificação
    # que removesse o marco faria desaparecer justamente o histórico que explica os números daquela
    # época. A série é encontrada pelas identidades publicadas que as apurações guardaram. É o
    # mesmo motivo pelo qual `corte-historico` endereça o **corte**, e não o marco.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/ocupacao/historico",
        views.ocupacao_historico,
        name="ocupacao-historico",
    ),
    # A publicação das convocações no GPS (149, FR-5727). Pende do **Edital**, e não do marco: uma
    # publicação reúne os recortes que a comissão escolher, e a 1ª chamada de um Edital de N vagas e
    # listas é um ato, e não N (D-009). GET mostra a prévia; POST publica.
    path(
        "editais/<uuid:edital_id>/convocacoes/publicacao",
        views.publicacao_de_convocados,
        name="publicacao-de-convocados",
    ),
    # A validade do processo seletivo (187): a situação, o registro do início e a prorrogação. Pende
    # do **Edital**, porque a regra é dele (D-001). GET mostra; POST pratica um dos atos.
    path(
        "editais/<uuid:edital_id>/validade",
        views.validade_do_processo_seletivo,
        name="validade-do-processo-seletivo",
    ),
    # A convocação (019). Pende do **marco**, como a ocupação, e pela mesma razão: é o recorte que
    # ela conduz, e um marco com cotas tem três — cada um com a sua fila. O recorte vem em
    # `?lista=`, e não no caminho, pelo mesmo precedente do histórico da `016`.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao",
        views.convocacao,
        name="convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/convocar",
        views.convocar_view,
        name="convocar",
    ),
    # Os três gestos da `050`, que alcançam N pessoas do recorte num ato só. Pendem do recorte, e
    # não de uma convocação, porque o alcance deles é o recorte: os titulares ainda não chamados, as
    # convocações vencidas, e as comunicações que ainda não saíram.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/titulares",
        views.convocar_titulares_view,
        name="convocar-titulares",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/vencidos",
        views.nao_atendimento_dos_vencidos_view,
        name="nao-atendimento-dos-vencidos",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/pendentes",
        views.emitir_pendentes_view,
        name="emitir-pendentes",
    ),
    # O aviso de pendência documental (134): o gesto grava, e o despacho da 066 envia.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/avisar-pendencias",
        views.avisar_pendencias_view,
        name="avisar-pendencias",
    ),
    # O reenvio do aviso da convocação publicada que não saiu (214), pessoa a pessoa.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/"
        "reenviar-aviso",
        views.reenviar_aviso_da_convocacao_view,
        name="reenviar-aviso-da-convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/"
        "recebimento",
        views.registrar_recebimento_view,
        name="registrar-recebimento",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/"
        "requerimento-para-assinar",
        views.requerimento_para_assinar,
        name="requerimento-para-assinar",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>",
        views.convocacao_da_pessoa,
        name="convocacao-da-pessoa",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/confirmar-vagas",
        views_confirmar_vagas.confirmar_vagas_em_lote,
        name="confirmar-vagas-em-lote",
    ),
    # O que a comissão diz a quem teve a vaga confirmada (241): do Perfil, a partir da convocação.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/depois-da-vaga",
        views_depois_da_vaga.depois_da_vaga,
        name="depois-da-vaga",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/historico",
        views.convocacao_historico,
        name="convocacao-historico",
    ),
    # O que a comissão faz com a renúncia feita no portal (208): registrá-la, ou decidir que ela
    # não tem efeito. Pendem da **renúncia**, e não da convocação: um registro encerra todas as
    # chamadas.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/renuncias/<uuid:renuncia_id>/"
        "registrar",
        views.registrar_renuncia_view,
        name="registrar-renuncia",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/renuncias/<uuid:renuncia_id>/"
        "sem-efeito",
        views.tornar_renuncia_sem_efeito_view,
        name="tornar-renuncia-sem-efeito",
    ),
    # A releitura de um não atendimento (212): torná-lo sem efeito, ou confirmar que está certo.
    # Pendem do **registro**, e não da convocação: um formulário velho não revê o registro seguinte.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/nao-atendimentos/"
        "<uuid:desfecho_id>/sem-efeito",
        views.rever_nao_atendimento_view,
        name="tornar-nao-atendimento-sem-efeito",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/nao-atendimentos/"
        "<uuid:desfecho_id>/confirmar",
        views.confirmar_nao_atendimento_view,
        name="confirmar-nao-atendimento",
    ),
    # As duas ações que pendem de **uma** convocação, e por isso a carregam no caminho: o desfecho
    # e a comunicação são atos sobre a chamada, e não sobre o recorte.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/desfecho",
        views.desfechar_view,
        name="desfechar",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/comunicar",
        views.comunicar_view,
        name="comunicar-convocacao",
    ),
    # Os documentos da convocação (115): a página filha da linha, a entrega do arquivo e a
    # conferência de um item. Pendem de **uma** convocação, como o desfecho e a comunicação.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/documentos",
        views.documentos_da_convocacao,
        name="documentos-da-convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/documentos/"
        "<uuid:apresentacao_id>",
        views.documento_da_convocacao,
        name="documento-da-convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/documentos/"
        "itens/<uuid:item_id>/conferencia",
        views.conferir_documento_view,
        name="conferir-documento",
    ),
    # O cartão de um item, relido depois de uma abertura, e o pedido de aviso de uma pessoa (157).
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/documentos/"
        "itens/<uuid:item_id>/cartao",
        views.cartao_do_documento_da_convocacao,
        name="cartao-do-documento-da-convocacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/<uuid:convocacao_id>/"
        "aviso-de-pendencia",
        views.pedir_aviso_de_pendencia_view,
        name="pedir-aviso-de-pendencia",
    ),
    # O atestado de fato externo (019, US5). Pende da **Inscrição**, e não do marco: o fato é sobre
    # a pessoa — ela não acessou o ambiente, não apareceu na primeira semana —, e não sobre o
    # recorte. É por isso que ele existe antes e fora do desfecho que o cita.
    path(
        "inscricoes/<uuid:inscricao_id>/atestado",
        views.atestar_view,
        name="atestar",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/corte/continuar",
        views.continuar_corte_view,
        name="continuar-corte",
    ),
    # O sorteio (021). A rota pende do **marco**, como as da 015, e é o recorte que ela lista: um
    # marco de sorteio com cotas tem três recortes, e cada um tem o seu estado. O GET não escreve
    # nada e não calcula ordem nenhuma — não há o que calcular antes da semente (D-010).
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/sorteio",
        views.sorteio,
        name="sorteio",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/sorteio/relacao",
        views.publicar_relacao_do_sorteio,
        name="publicar-relacao-do-sorteio",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/sorteio/ocorrencia",
        views.observar_ocorrencia_do_sorteio,
        name="observar-ocorrencia-do-sorteio",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/sorteio/realizar",
        views.realizar_sorteio,
        name="realizar-sorteio",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/sorteio/anular",
        views.anular_o_sorteio,
        name="anular-sorteio",
    ),
    # A divulgação (017). A rota pende do **ato**, e não do marco, pelo mesmo motivo que as da 015
    # pendem do marco: é dali que ela é alcançada, e é o ato que a autorização qualifica. O GET
    # compõe a prévia e não grava nada; o POST é o ato.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/atos/<uuid:ato_id>/publicar",
        views.previa_de_publicacao,
        name="previa-de-publicacao",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/atos/<uuid:ato_id>/publicar/confirmar",
        views.publicar_resultado,
        name="publicar-resultado",
    ),
    # Consultar o histórico é de dois — quem publica **ou** quem audita; publicar é de um.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/publicacoes",
        views.publicacoes_do_marco,
        name="publicacoes-do-marco",
    ),
    # Os avisos complementares aos candidatos (066). O de resultado pende do **marco**, porque o
    # aviso reúne as publicações vigentes do marco com a mesma natureza e deduplica por inscrição
    # (`D-002`); o de chamada, da **convocação do marco**, com a comunicação âncora na consulta.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/avisos/novo",
        avisos.aviso_do_resultado,
        name="aviso-do-resultado",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/convocacao/avisos/novo",
        avisos.aviso_da_chamada,
        name="aviso-da-chamada",
    ),
    # O aviso do passo de uma Etapa restrita (171): pende da **Etapa**, que é o ato que ele cita.
    path(
        "editais/<uuid:edital_id>/etapas/<uuid:etapa_id>/avisos/novo",
        avisos.aviso_do_passo,
        name="aviso-do-passo",
    ),
    path("editais/<uuid:edital_id>/avisos", avisos.avisos_do_edital, name="avisos-do-edital"),
    # Os comunicados do Edital (192, contracts/atos.md, *Rotas*). Pendem do **Edital**: o
    # comunicado é do Edital inteiro (FR-9405). O publicado é endereçado pelo número, que é o que a
    # tela e o documento dizem; o rascunho, pelo identificador, porque não tem número (FR-9417).
    path("editais/<uuid:edital_id>/comunicados/", comunicados.comunicados, name="comunicados"),
    # A suspensão e a retomada das inscrições (194, `contracts/atos.md` § Rotas): duas páginas de
    # escrever, conferir e publicar, e o PDF da prévia, composto na hora.
    path(
        "editais/<uuid:edital_id>/inscricoes/suspender",
        suspensao.suspender,
        name="suspender-inscricoes",
    ),
    path(
        "editais/<uuid:edital_id>/inscricoes/retomar",
        suspensao.retomar,
        name="retomar-inscricoes",
    ),
    path(
        "editais/<uuid:edital_id>/inscricoes/previa/<slug:ato>.pdf",
        suspensao.previa_pdf,
        name="inscricoes-previa-pdf",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/novo",
        comunicados.comunicado_novo,
        name="comunicado-novo",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/rascunhos/<uuid:rascunho_id>/",
        comunicados.comunicado_rascunho,
        name="comunicado-rascunho",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/rascunhos/<uuid:rascunho_id>/previa.pdf",
        comunicados.comunicado_previa_pdf,
        name="comunicado-previa-pdf",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/rascunhos/<uuid:rascunho_id>/descartar",
        comunicados.comunicado_descartar,
        name="comunicado-descartar",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/<int:numero>/",
        comunicados.comunicado,
        name="comunicado",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/<int:numero>/sem-efeito",
        comunicados.comunicado_sem_efeito,
        name="comunicado-sem-efeito",
    ),
    path(
        "editais/<uuid:edital_id>/comunicados/<int:numero>/sem-efeito/previa.pdf",
        comunicados.comunicado_sem_efeito_previa_pdf,
        name="comunicado-sem-efeito-previa-pdf",
    ),
    path("avisos/<uuid:aviso_id>", avisos.aviso, name="aviso"),
    path(
        "avisos/<uuid:aviso_id>/interromper",
        avisos.aviso_interromper,
        name="aviso-interromper",
    ),
    path("avisos/<uuid:aviso_id>/reenviar", avisos.aviso_reenviar, name="aviso-reenviar"),
    # A biblioteca institucional de Modelos de Edital (188): descoberta para quem elabora, em
    # qualquer unidade, e curadoria para quem cura. A aplicação é POST, a partir do Edital vazio.
    path("modelos-de-edital", modelos_de_edital.biblioteca, name="modelos-de-edital"),
    path(
        "modelos-de-edital/disponibilizar",
        modelos_de_edital.disponibilizar,
        name="modelo-de-edital-disponibilizar",
    ),
    path("modelos-de-edital/<uuid:modelo_id>", modelos_de_edital.detalhe, name="modelo-de-edital"),
    # Os modelos do GPS (201): pela chave textual, sob `gps/`, para não colidir com o identificador
    # dos modelos da instituição. O detalhe calcula as datas sem gravar; a aplicação é POST.
    path(
        "modelos-de-edital/gps/<slug:chave>",
        modelos_de_edital.detalhe_de_referencia,
        name="modelo-de-referencia",
    ),
    path(
        "modelos-de-edital/gps/<slug:chave>/aplicar",
        modelos_de_edital.aplicar_referencia,
        name="modelo-de-referencia-aplicar",
    ),
    path(
        "modelos-de-edital/<uuid:modelo_id>/aplicar",
        modelos_de_edital.aplicar,
        name="modelo-de-edital-aplicar",
    ),
    path(
        "modelos-de-edital/<uuid:modelo_id>/editar",
        modelos_de_edital.editar,
        name="modelo-de-edital-editar",
    ),
    path(
        "modelos-de-edital/<uuid:modelo_id>/atualizar-versao",
        modelos_de_edital.atualizar_versao,
        name="modelo-de-edital-atualizar",
    ),
    path(
        "modelos-de-edital/<uuid:modelo_id>/descontinuar",
        modelos_de_edital.descontinuar,
        name="modelo-de-edital-descontinuar",
    ),
    path(
        "modelos-de-edital/<uuid:modelo_id>/reativar",
        modelos_de_edital.reativar,
        name="modelo-de-edital-reativar",
    ),
    # Os modelos de aviso, de topo como as autoridades: pertencem à unidade, e não a Processo
    # nenhum (`FR-1260`).
    path("modelos-de-aviso", avisos.modelos_de_aviso, name="modelos-de-aviso"),
    path("modelos-de-aviso/novo", avisos.modelo_de_aviso, name="modelo-de-aviso-novo"),
    path("modelos-de-aviso/<uuid:modelo_id>", avisos.modelo_de_aviso, name="modelo-de-aviso"),
    path(
        "modelos-de-aviso/<uuid:modelo_id>/situacao",
        avisos.modelo_de_aviso_situacao,
        name="modelo-de-aviso-situacao",
    ),
    # A condução do marco (049). Pende do **marco**, e não do recorte: é a unidade do gesto e do
    # indicador (`D-001`). O GET mostra o estado de cada recorte e não grava nada; o POST confere o
    # alcance, e só com `confirmar` pratica — um ato por recorte, pelo comando de hoje.
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/conducao",
        views.marco,
        name="marco",
    ),
    path(
        "editais/<uuid:edital_id>/marcos/<uuid:marco_id>/conducao/<str:operacao>",
        views.gesto_do_marco,
        name="gesto-do-marco",
    ),
    path(
        "editais/<uuid:edital_id>/distribuicao/<uuid:etapa_id>/conclusoes",
        views.conclusoes_preservadas,
        name="conclusoes-preservadas",
    ),
    # Os recursos (018). A lista pende do **Edital** porque é a unidade que o julgador escolhe, e
    # as três rotas da peça pendem do recurso: julgar não é ato de marco nem de Etapa, e endereçá-lo
    # por um deles obrigaria a inventar um caminho para o recurso contra a publicação.
    path("editais/<uuid:edital_id>/recursos", views.recursos_do_edital, name="recursos"),
    path("recursos/<uuid:recurso_id>", views.recurso_recebido, name="recurso"),
    path("recursos/<uuid:recurso_id>/admitir", views.admitir_recurso, name="recurso-admitir"),
    path("recursos/<uuid:recurso_id>/julgar", views.julgar_recurso, name="recurso-julgar"),
    # O ato de instrução e o documento que ele alcança (036). As duas pendem do **recurso**, como as
    # três acima e pela mesma razão: instruir não é ato de marco nem de Etapa.
    #
    # O documento tem rota própria em vez de link para `inscricao-recebida` porque a autorização é
    # outra: ali a porta é `inscricao:consultar`, que quem julga não tem e que esta feature **não**
    # amplia; aqui é o ato de instrução daquela peça (`FR-530`, `FR-531`).
    #
    # **A instrução tem tela própria desde a `197`**, aberta pela base da gestão da comissão, e não
    # pela permissão de julgar: a lista dos recursos a instruir, a tela de um recurso e o envio, que
    # manteve o endereço e o nome e mudou de porta (R-001, R-003).
    path(
        "editais/<uuid:edital_id>/recursos/instrucao",
        instrucao_do_recurso.recursos_a_instruir,
        name="recursos-a-instruir",
    ),
    path(
        "recursos/<uuid:recurso_id>/instrucao",
        instrucao_do_recurso.instrucao_do_recurso,
        name="recurso-instrucao",
    ),
    path(
        "recursos/<uuid:recurso_id>/instruir",
        instrucao_do_recurso.instruir_recurso,
        name="recurso-instruir",
    ),
    path(
        "recursos/<uuid:recurso_id>/instrucao/<uuid:documento_id>",
        views.documento_instruido,
        name="recurso-documento-instruido",
    ),
    path("minhas-etapas", views.minhas_etapas, name="minhas-etapas"),
    # A inscrição como instrumento de trabalho, sob a Mesa que a autoriza (012, US3). O caminho
    # pende de `minhas-etapas` porque é dali que ele é alcançado, e porque a autorização é a
    # mesma: a Etapa pela alocação, a inscrição pela Atribuição.
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>",
        views.inscricao_da_mesa,
        name="mesa-inscricao",
    ),
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>/avaliacao",
        views.avaliacao_gravar,
        name="mesa-avaliacao-gravar",
    ),
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>"
        "/avaliacao/concluir",
        views.avaliacao_concluir,
        name="mesa-avaliacao-concluir",
    ),
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>"
        "/documentos/<uuid:requirement_id>",
        views.documento_da_mesa,
        name="mesa-documento",
    ),
    # A lista de documentos da inscrição, relida depois de uma abertura (157, FR-6547).
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>/documentos",
        views.documentos_da_mesa,
        name="mesa-documentos",
    ),
    # O vídeo da verificação na Mesa (166): abrir é ato registrado; assistir é a entrega dele, com
    # `Range` e sem evento (D-007). A autorização é a da Mesa: alocação e Atribuição.
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>/video/abrir",
        verificacao.abrir_video,
        name="mesa-video-abrir",
    ),
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>/inscricoes/<uuid:inscricao_id>"
        "/video/<uuid:abertura_id>",
        verificacao.video,
        name="mesa-video",
    ),
    path(
        "minhas-etapas/<uuid:edital_id>/<uuid:etapa_id>",
        views.minha_etapa,
        name="minha-etapa",
    ),
]
