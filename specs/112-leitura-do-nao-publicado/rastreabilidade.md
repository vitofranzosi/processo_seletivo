# Rastreabilidade: Leitura do conteúdo não publicado na gestão

Refeita em 26/12/2026 com os testes que existem. Caminhos relativos a `backend/tests/`: `LEI` é
`authorization/test_leitura_do_nao_publicado.py`, `PAP` é `authorization/test_papel_da_leitura.py` e
`GRA` é `test_gramatica_das_portas.py`.

## Requisitos

| Requisitos | Decisões | Testes |
|---|---|---|
| FR-3501 (não publicado = sem Publicação) | D-002 | `LEI::test_o_que_conta_e_a_publicacao_e_nao_a_situacao` |
| FR-3502, FR-3523 (capacidade própria, conjunto fechado) | D-001 | `PAP::test_a_grafia_e_a_mesma_nos_dois_lugares`, `::test_so_os_quatro_papeis_a_tem`, `::test_quem_pratica_ato_de_edital_ou_de_retificacao_le_o_que_pratica` |
| FR-3503, FR-3511, FR-3512 (o conteúdo) | D-002, D-009 | `LEI::test_quem_trabalha_no_edital_le_tudo_inclusive_o_anexo`, `::test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem`, `::test_nenhuma_pagina_mostra_o_conteudo_a_quem_so_sabe_que_existe` |
| FR-3504 (a existência do Edital) | D-002, D-005 | `LEI::test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem`, `::test_o_vinculo_vale_so_no_proprio_processo`, `::test_o_vinculo_encerrado_deixa_de_valer`, `::test_o_auditor_chega_a_trilha_do_edital_nao_publicado` |
| FR-3505, FR-3510 (a Retificação em curso) | D-002, D-005 | `LEI::test_quem_le_continua_a_saber_que_nao_ha_retificacao_em_curso`, `::test_o_publicado_ao_lado_do_nao_publicado_nao_o_entrega`, `::test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem` |
| FR-3506, FR-3515, FR-3527 (uma regra, antes do estado, em toda rota) | D-009 | `LEI::test_toda_rota_do_nao_publicado_responde_como_a_do_inexistente` |
| FR-3507 (anexos; emenda à FR-017 da `020`) | D-001 | `authorization/test_anexos.py::test_quem_publica_e_quem_conduz_abrem_o_anexo_do_rascunho` |
| FR-3508 (a lista, a busca e as contagens) | D-006 | `LEI::test_a_busca_e_as_abas_nao_contam_o_que_a_lista_omite` |
| FR-3509 (o detalhe reduzido) | D-004 | `LEI::test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem`, `::test_a_presidencia_continua_a_constituir_e_a_alocar_antes_da_publicacao`, `::test_o_cancelado_antes_de_publicar_so_oferece_o_que_abre` |
| FR-3513 (o Processo) | D-002 | `LEI::test_o_publicado_ao_lado_do_nao_publicado_nao_o_entrega`, `::test_quem_administra_acessos_nao_le_e_a_leitura_vale_so_no_proprio_escopo` |
| FR-3514 (Visão Geral e relatório consolidado) | D-002 | `LEI::test_a_visao_institucional_nao_concede_a_leitura` |
| FR-3516 (Agenda, trilha da unidade, e as telas que vierem) | D-007 | `LEI::test_nenhuma_pagina_sem_identificador_conta_que_ele_existe` |
| FR-3517, FR-3519, FR-3520 (as recusas de quem não sabe) | D-004 | `LEI::test_toda_rota_do_nao_publicado_responde_como_a_do_inexistente` (compara o corpo com o do inexistente), `::test_o_identificador_pela_query_responde_como_o_do_inexistente`; `integration/duvidas/test_habilitacao.py::test_o_edital_nunca_publicado_e_como_o_inexistente`; `GRA::test_o_inventario_cobre_toda_funcao_que_responde_inexistente` |
| FR-3518 (a recusa explicada) | D-004 | `LEI::test_a_comissao_e_o_auditor_sabem_do_edital_e_nao_o_leem` |
| FR-3521 (o efeito sobre cada papel) | D-001, D-002 | `LEI` inteira |
| FR-3522 (descrições inalteradas) | D-001 | `PAP::test_a_capacidade_nao_aparece_como_papel` |
| FR-3524, FR-3525 (varredura e rota nova) | D-008, D-009 | `LEI::test_a_varredura_enxerga_as_rotas`, `::test_todo_edital_lido_da_query_tem_quem_o_confira`, `::test_a_rota_com_os_dois_identificadores_confere_os_dois` |
| FR-3526 (sem consulta por linha) | D-006 | `LEI::test_a_lista_nao_paga_por_edital_que_omite`, `::test_a_porta_custa_uma_consulta_a_quem_nao_le_e_nenhuma_a_quem_le` |

## Critérios de sucesso

| Critério | Verificação |
|---|---|
| SC-1061, SC-1063, SC-1064 | `LEI`; quickstart percorrido no navegador em 26/12 |
| SC-1062 | a lista abaixo |
| SC-1065 | `LEI::test_a_lista_nao_paga_por_edital_que_omite` |
| SC-1066 | **aberto**: sessão com o usuário |

## Casos-limite

EC-1 a EC-3 e EC-8 na regra (`LEI::test_o_que_conta_e_a_publicacao_e_nao_a_situacao`,
`::test_quem_administra_acessos_nao_le_e_a_leitura_vale_so_no_proprio_escopo`); EC-4 e EC-5 na
varredura, que faz GET e POST em toda rota; EC-6 e EC-10 a EC-12 nas linhas acima; EC-7 pela
resolução por requisição da `106`; EC-9 não muda.

## Testes que mudam

A identidade do teste passou a ser de quem lê o não publicado, ou o teste passou a afirmar a recusa:

| Teste | O que mudou |
|---|---|
| `authorization/test_anexos.py::test_ator_autenticado_sem_a_capacidade_nao_recebe_os_bytes` | publicador e gestor saíram daqui e ganharam o caso positivo (P-2); auditor recebe 403; entrou o julgador, com 404 |
| `authorization/test_kit_de_divulgacao.py::test_nao_publicado_409` | só com Comunicação, 404; o 409 é de quem também lê |
| `interface/test_kit_de_divulgacao.py::test_antes_da_publicacao_a_acao_e_indisponivel_com_motivo` | Comunicação e Elaborador |
| `interface/test_acoes.py` (dois casos) | a página do Edital no lugar da página anterior, que o auditor não abre mais antes da publicação |
| `interface/test_pagina_do_processo.py::test_aguardando_quem_elabora_so_para_quem_gere` | a julgadora também homologa |
| `interface/test_jornada_da_retificacao_convergencia.py::test_as_retificacoes_em_curso_de_varios_editais_sao_uma_consulta` | o ator do teste ganhou `rascunho:ler` |
| `interface/test_limpeza_dos_achados_da_etapa_4.py` | uma consulta a mais, a da porta, para a presidência e o auditor |
| `integration/relatorio_consolidado/conftest.py` | o gestor do teste ganhou `rascunho:ler`, como o do catálogo |
| `performance/test_escala_da_mesa.py`, `performance/test_orcamento_da_pagina_do_processo.py` | o teto da Mesa foi de 23 a 24, pela consulta da porta; a julgadora também homologa |
| `unidades/test_previa_mede_o_fecho.py`, `unidades/test_documento_da_unidade.py` | a prévia é aberta por quem homologa, e não mais pelo auditor |
| `integration/duvidas/test_habilitacao.py::test_edital_sem_pagina_publica_nao_se_habilita` | o caso usa um Edital publicado; o nunca publicado passou a "não encontrado" |
| `integration/processos/test_recorte_dos_processos.py` | o ator do teste ganhou `rascunho:ler`: os Processos dele não têm Publicação |
