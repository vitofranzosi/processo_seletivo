from django.urls import path

from processo_seletivo.portal import (
    assistente,
    cancelamento,
    renuncia,
    resultados_da_etapa,
    verificacao,
    views,
)

app_name = "portal"

urlpatterns = [
    path(
        "resultados-de-etapa/<uuid:publicacao_id>/",
        resultados_da_etapa.resultado,
        name="resultado-da-etapa",
    ),
    path(
        "resultados-de-etapa/<uuid:publicacao_id>/documento.pdf",
        resultados_da_etapa.documento,
        name="resultado-da-etapa-documento",
    ),
    path("", views.vitrine, name="vitrine"),
    # Acesso sem senha (010). Três telas curtas e nenhuma delas carrega dado pessoal no endereço.
    path("acesso", views.acesso, name="acesso"),
    path("acesso/codigo", views.acesso_codigo, name="acesso-codigo"),
    path("acesso/reconciliar", views.acesso_reconciliar, name="acesso-reconciliar"),
    path("acesso/reconciliar/retomar", views.acesso_retomar, name="acesso-retomar"),
    path("meus-dados", views.meus_dados, name="meus-dados"),
    path("conta", views.conta, name="conta"),
    path("conta/emails", views.conta_adicionar, name="conta-adicionar"),
    path(
        "conta/emails/<uuid:credencial_id>/principal",
        views.conta_principal,
        name="conta-principal",
    ),
    path(
        "conta/emails/<uuid:credencial_id>/remover",
        views.conta_remover,
        name="conta-remover",
    ),
    path("inscricoes/", views.inscricoes, name="inscricoes"),
    path("sair", views.sair, name="sair"),
    # A Inscrição fora do caminho do Edital: ela pertence a quem a abriu, e o endereço não carrega
    # nada sobre a pessoa — nem CPF, nem nome (FR-073).
    path("inscricoes/<uuid:inscricao_id>/", views.inscricao, name="inscricao"),
    path("inscricoes/<uuid:inscricao_id>/campos", views.guardar_campos, name="guardar-campos"),
    path("inscricoes/<uuid:inscricao_id>/revisao", views.revisao, name="revisao"),
    # O cancelamento pela titular, dentro do período (190): as consequências, a confirmação com
    # o código, o resultado e o comprovante. Só o `POST` da confirmação produz efeito.
    path(
        "inscricoes/<uuid:inscricao_id>/cancelar",
        cancelamento.cancelar,
        name="cancelar-inscricao",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/cancelar/confirmar",
        cancelamento.confirmar,
        name="confirmar-cancelamento",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/cancelada",
        cancelamento.cancelada,
        name="inscricao-cancelada",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/cancelamento.pdf",
        cancelamento.comprovante_em_pdf,
        name="comprovante-de-cancelamento",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/acompanhamento",
        views.acompanhamento,
        name="acompanhamento",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/identificacao/",
        views.identificacao_da_inscricao,
        name="identificacao",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/identificacao/<uuid:evidencia_id>/arquivo",
        views.evidencia_de_identificacao,
        name="evidencia-de-identificacao",
    ),
    # As duas rotas do recurso (018, US2). O identificador está no **endereço**, e não na
    # linguagem apresentada — que é a distinção que a 017 fixou e esta feature herda.
    # A convocação da pessoa (019, US6). Pende da **Inscrição**, como o acompanhamento e o
    # comprovante: é dela que a titularidade é conferida, e é ela que o candidato reconhece.
    path("inscricoes/<uuid:inscricao_id>/convocacao", views.convocacao, name="convocacao"),
    # A renúncia à vaga pela pessoa convocada (208): as consequências, a confirmação com o código, a
    # renúncia com a situação dela e o comprovante. Só o `POST` da confirmação produz efeito.
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/renunciar",
        renuncia.renunciar,
        name="renunciar-a-vaga",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/renunciar/confirmar",
        renuncia.confirmar,
        name="confirmar-renuncia",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/renuncia",
        renuncia.situacao,
        name="renuncia",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/renuncia/<uuid:renuncia_id>/comprovante",
        renuncia.comprovante_em_pdf,
        name="comprovante-de-renuncia",
    ),
    # Os documentos da convocação (115): apresentar e ver o que apresentou. Pendem da Inscrição,
    # como a convocação, porque é dela que a titularidade é conferida.
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/documentos/<uuid:item_id>",
        views.apresentar_documento_da_convocacao,
        name="apresentar-documento-da-convocacao",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/convocacao/apresentacoes/<uuid:apresentacao_id>",
        views.documento_da_convocacao_do_candidato,
        name="documento-da-convocacao",
    ),
    path("inscricoes/<uuid:inscricao_id>/recorrer", views.recorrer, name="recorrer"),
    path("recursos/<uuid:recurso_id>", views.recurso, name="recurso"),
    # O Requerimento de Matrícula (029). Pende da **Inscrição**, como o acompanhamento, o
    # comprovante e a convocação: é dela que a titularidade é conferida, e é ela que o candidato
    # reconhece. O endereço não carrega nada sobre a pessoa — a FR-401 proíbe endereço, documento e
    # filiação em URL, e o identificador da Inscrição não é nenhum dos três.
    # **O CEP vai no corpo, e não no endereço** (`FR-401`): endereço em URL viaja para log de
    # servidor, histórico de navegador e cabeçalho de referência sem que ninguém decida isso.
    path("requerimento/cep", views.requerimento_cep, name="requerimento-cep"),
    path(
        "inscricoes/<uuid:inscricao_id>/requerimento",
        views.requerimento,
        name="requerimento",
    ),
    # O PDF que o responsável legal de quem é menor assina (242, FR-14454).
    path(
        "inscricoes/<uuid:inscricao_id>/requerimento/conferir-mudanca",
        views.requerimento_conferir_mudanca,
        name="requerimento-conferir-mudanca",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/requerimento/para-assinar",
        views.requerimento_para_assinar,
        name="requerimento-para-assinar",
    ),
    # **O anterior, pelo segundo identificador — e ele é buscado dentro da cadeia da Inscrição do
    # titular, nunca por `get(pk=…)`.** A titularidade confere a Inscrição; ninguém confere o
    # requerimento. Sem o filtro pela cadeia, um identificador de outra pessoa passaria — é o IDOR
    # que a `FR-399` proíbe, e ele nasce justamente onde há **dois** identificadores na rota.
    path(
        "inscricoes/<uuid:inscricao_id>/requerimento/anterior/<uuid:requerimento_id>",
        views.requerimento_anterior,
        name="requerimento-anterior",
    ),
    path("inscricoes/<uuid:inscricao_id>/comprovante", views.comprovante, name="comprovante"),
    # A nova tentativa da confirmação por e-mail, pedida pela titular no comprovante (181, FR-8363).
    path(
        "inscricoes/<uuid:inscricao_id>/comprovante/confirmacao",
        views.confirmar_de_novo,
        name="comprovante-confirmacao",
    ),
    # A verificação da autodeclaração por vídeo (166), atrás da chave `VERIFICACAO_POR_VIDEO`, que a
    # produção recusa. A Etapa vai no endereço porque um Edital pode ter mais de uma que admita o
    # vídeo; nada sobre a pessoa vai nele (FR-073 da `009`).
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/",
        verificacao.pagina,
        name="verificacao",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/envios",
        verificacao.iniciar,
        name="verificacao-envios",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/envios/<uuid:envio_id>",
        verificacao.estado_do_envio,
        name="verificacao-envio",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/envios/<uuid:envio_id>/partes",
        verificacao.parte,
        name="verificacao-envio-partes",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/envios/<uuid:envio_id>/concluir",
        verificacao.concluir,
        name="verificacao-envio-concluir",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/comprovante",
        verificacao.comprovante,
        name="verificacao-comprovante",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/video/abrir",
        verificacao.abrir,
        name="verificacao-abrir",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/verificacao/<uuid:etapa_id>/video/<uuid:abertura_id>",
        verificacao.video,
        name="verificacao-video",
    ),
    # O mesmo documento, como arquivo. `.pdf` no endereço porque é o que ele devolve, e porque um
    # endereço que termina em `.pdf` é o que uma pessoa reconhece como arquivo para guardar.
    path(
        "inscricoes/<uuid:inscricao_id>/comprovante.pdf",
        views.comprovante_em_pdf,
        name="comprovante-pdf",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/documentos/<uuid:requirement_id>",
        views.enviar_documento,
        name="enviar-documento",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/documentos/<uuid:requirement_id>/remover",
        views.remover_documento_enviado,
        name="remover-documento",
    ),
    path(
        "inscricoes/<uuid:inscricao_id>/documentos/<uuid:requirement_id>/arquivo",
        views.documento_do_candidato,
        name="documento-do-candidato",
    ),
    # A divulgação do resultado (017). Endereço **estável e histórico**: uma publicação sucedida
    # continua respondendo no mesmo lugar, dizendo que foi sucedida (FR-047, FR-048). Não colide
    # com `<uuid:edital_id>/`, que fecha este arquivo: `resultados` não casa com `uuid`.
    path("resultados/<uuid:publicacao_id>/", views.resultado, name="resultado"),
    # `.pdf` no fim segue o precedente do comprovante — é o que uma pessoa reconhece como arquivo
    # para guardar. A rota nasce junto com a view: separá-las deixaria este módulo apontando para
    # uma view inexistente e quebraria o import do portal inteiro.
    path(
        "resultados/<uuid:publicacao_id>/documento.pdf",
        views.resultado_em_pdf,
        name="resultado-documento",
    ),
    # A publicação das inscrições (148): relação de recebidas, resultado preliminar da análise e
    # homologação. Endereço estável e histórico pela identidade do ato, no precedente de
    # `resultados/<uuid>` — o sucedido continua respondendo aqui, dizendo que foi sucedido.
    path(
        "inscricoes-publicadas/<uuid:publicacao_id>/",
        views.publicacao_das_inscricoes,
        name="publicacao-das-inscricoes",
    ),
    path(
        "inscricoes-publicadas/<uuid:publicacao_id>/documento.pdf",
        views.publicacao_das_inscricoes_em_pdf,
        name="publicacao-das-inscricoes-documento",
    ),
    # A publicação de convocados (149, FR-5718). Endereço **estável pela identidade do ato**, como o
    # resultado: a publicação não se sucede, e o que ela publicou responde sempre aqui. Não colide
    # com `<uuid:edital_id>/`: `convocacoes` não casa com `uuid`.
    path("convocacoes/<uuid:publicacao_id>/", views.convocados, name="convocados"),
    # A agenda publicada de uma Etapa (167, FR-7227). Endereço **estável pela identidade da
    # agenda**, e não do ato: a agenda publica uma vez, e as remarcações depois aparecem no mesmo
    # lugar, marcadas. Não colide com `<uuid:edital_id>/`: `agendas` não casa com `uuid`.
    path("agendas/<uuid:agenda_id>/", views.agenda_da_etapa, name="agenda-da-etapa"),
    # O documento de cada ato da agenda (`D-012`): os bytes gravados no ato, e nada recomposto.
    path(
        "agendas/<uuid:agenda_id>/atos/<uuid:ato_id>/documento.pdf",
        views.documento_da_agenda,
        name="documento-da-agenda",
    ),
    path(
        "convocacoes/<uuid:publicacao_id>/documento.pdf",
        views.convocados_em_pdf,
        name="convocados-documento",
    ),
    # O documento da prorrogação da validade (187, FR-8932): os bytes gravados no ato.
    path(
        "validade/prorrogacoes/<uuid:ato_id>/documento.pdf",
        views.prorrogacao_da_validade_em_pdf,
        name="prorrogacao-da-validade",
    ),
    # O sorteio auditável (021). **Endereço estável e histórico pela identidade do artefato**, e
    # não pelo recorte: uma relação sucedida continua respondendo no mesmo lugar, dizendo que foi
    # sucedida — é o precedente que `resultados/<uuid>` estabeleceu, e é o que permite ao manifesto
    # e ao documento publicado citarem um endereço que não muda (FR-011, FR-055).
    path(
        "sorteio/relacoes/<uuid:relacao_id>/",
        views.relacao_de_habilitados,
        name="relacao-de-habilitados",
    ),
    path(
        "sorteio/<uuid:sorteio_id>/verificar",
        views.verificar_sorteio,
        name="verificar-sorteio",
    ),
    path(
        "sorteio/<uuid:sorteio_id>/manifesto.json",
        views.manifesto_do_sorteio,
        name="manifesto-do-sorteio",
    ),
    path("<uuid:edital_id>/", views.selecao, name="selecao"),
    # A página pública de cada comunicado do Edital (192, FR-9471, D-007) e o documento dele: os
    # bytes gravados no ato, e nada recomposto. Pelo número, que é o que a lista diz; um
    # identificador de rascunho não casa com `int`, e responde 404 (FR-9416).
    path(
        "<uuid:edital_id>/comunicados/<int:numero>/",
        views.comunicado,
        name="comunicado",
    ),
    path(
        "<uuid:edital_id>/comunicados/<int:numero>/documento.pdf",
        views.comunicado_em_pdf,
        name="comunicado-documento",
    ),
    # Os documentos da suspensão e da retomada das inscrições (194, FR-9640): os bytes gravados no
    # ato, pelo número, que é o que a lista diz. Não passam pela chave (FR-9693).
    path(
        "<uuid:edital_id>/suspensoes/<int:numero>/documento.pdf",
        views.suspensao_em_pdf,
        name="suspensao-documento",
    ),
    path(
        "<uuid:edital_id>/retomadas/<int:numero>/documento.pdf",
        views.retomada_em_pdf,
        name="retomada-documento",
    ),
    # O assistente na página da seleção, só no desenvolvimento local (074): desligada a chave, as
    # três respondem 404, como qualquer endereço que não existe.
    path(
        "<uuid:edital_id>/assistente/perguntar",
        assistente.perguntar,
        name="assistente-perguntar",
    ),
    path("<uuid:edital_id>/assistente/sugestao", assistente.sugestao, name="assistente-sugestao"),
    path("<uuid:edital_id>/assistente/nova", assistente.nova, name="assistente-nova"),
    path(
        "<uuid:edital_id>/assistente/esclareceu",
        assistente.esclareceu,
        name="assistente-esclareceu",
    ),
    path(
        "<uuid:edital_id>/vagas/<uuid:profile_id>/inscrever",
        views.inscrever,
        name="inscrever",
    ),
]
