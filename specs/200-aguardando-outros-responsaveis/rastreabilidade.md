# Rastreabilidade: O que eu conduzo e está com outra pessoa

Requisito → onde está → onde se prova. `ps/` é `backend/processo_seletivo/`; `t/` é `backend/tests/`.
Os testes: `PUR` = `t/unit/interface/test_aguardando_outros_responsaveis.py`; `PAG` =
`t/interface/test_aguardando_outros_responsaveis.py`; `CEN` =
`t/integration/treinamento/test_aguardando_outros_nos_cenarios.py`; `ESC` =
`t/performance/test_minhas_atividades_em_escala.py`.

| Requisito | Onde | Prova |
|---|---|---|
| FR-10300 | `minhas_etapas.html` (`<details id="com_outros">`, depois de "Aguardando prazo"); `atividades.COM_OUTROS` | PAG `test_a_presidencia_tem_o_grupo_e_o_resumo_e_os_filtros_valem_para_ele` |
| FR-10301 | `atividades.ler` (só as bases `PRESIDENCIA` e `GESTAO`) | PAG `test_o_gestor_tem_o_grupo_so_onde_ninguem_preside`, `test_quem_nao_conduz_nao_tem_o_grupo_nem_paga_o_resolvedor` |
| FR-10302 | os Editais que `ler` já deriva (`editais_presididos`, `editais_sem_presidencia`) | CEN `test_em_todo_cenario_…[C01]` (Edital não publicado), `[C03]` (sem comissão) |
| FR-10303, FR-10304 | `atividades.de_outros` (R-002, D-001) | PUR `test_o_grupo_e_so_o_que_a_derivacao_marca_de_outro_papel_e_nao_condicional`; CEN `test_em_todo_cenario_…` (23 cenários) |
| FR-10305 | `de_outros` (`DE_OUTRO` exclui `EM_ESPERA`; `not condicional`) | PUR `test_o_grupo_e_so_o_que_…` |
| FR-10306 | `agrupar_entre_editais` no grupo; a lista aberta do parcial | PUR `test_o_mesmo_ato_em_dois_editais_e_uma_linha_com_quem_em_cada_um` |
| FR-10307 | `ordenar` no grupo (R-008) | `atividades.ler`; revisão |
| FR-10308 | `_atividade_com_outros.html` ("com" + `texto_do_papel`) | CEN C08, C04, C05, C16 |
| FR-10309 | `atividades.com_quem` → `Bases.quem_pratica`; `NOMES_JA_NO_ATO` = `andamento.FALTAM_PARECERES` | PUR `test_os_nomes_saem_do_resolvedor_…`, `test_o_ato_que_ja_traz_os_nomes_nao_os_repete_…`; CEN C05, C16, C18, C08 com vínculo |
| FR-10310 | `com_quem` → `quem_faz_o_que.frase_da_falta` | PUR `test_os_nomes_saem_do_resolvedor_…`, `test_a_etapa_sem_alocado_…`; CEN C08, C04 |
| FR-10311 | `atividades` só chama `responsaveis.ler` (D-003) | CEN C08 (`treino.julgamento` não aparece: nada da trilha) |
| FR-10312, FR-10313 | `Linha.ver_no_centro` (`?quem=1#qf-‹fase›`, R-005); `centro_do_edital.desenhar` (`abrir_quem_faz_o_que`) e `_quem_faz_o_que.html`; o parcial sem botão nem link no título | PUR `test_a_linha_leva_ao_centro_…`, `test_a_linha_diz_com_quem_e_leva_ao_centro_sem_ser_link_de_ato`; CEN `test_c08_o_bloco_do_centro_chega_aberto_…` |
| FR-10314, FR-10315 | o parcial ("termina/terminou em", com a origem); `Linha.passou` | PUR `test_a_data_passada_se_diz_no_passado_…`; CEN vocabulário em todos os cenários |
| FR-10316 | `Resumo.com_outros`, `Filtro.url_com_outros`, `filtrar`, `secoes`, `_opcoes_de_edital`, `_opcoes_de_papel`, `Atividades.bases_com_outros`, `pode_agrupar_por_edital` (D-008, R-009) | PAG `test_a_presidencia_tem_o_grupo_e_o_resumo_…`; PUR `test_a_base_unica_e_o_titulo_sao_so_do_trabalho_da_pessoa`, `test_o_seletor_diz_so_com_outros_responsaveis_…`, `test_o_limiar_de_agrupar_por_edital_nao_conta_o_grupo`; PAG `test_o_seletor_de_edital_conta_as_linhas_do_grupo_depois_da_espera`, `test_duas_linhas_proprias_e_quatro_no_grupo_mostram_o_resumo` (T033) |
| FR-10317 | `Atividades.para_fazer` sem o grupo; o modelo | PAG `test_so_com_linhas_do_grupo_a_pagina_diz_que_nada_depende_de_voce_…` |
| FR-10318 | `atividades.ONDE_ENCONTRAR` | `t/interface/test_minhas_atividades.py::test_a_nota_e_uma_frase_e_o_resto_fica_em_onde_encontro` |
| FR-10319 | só leituras | PAG `test_abrir_a_pagina_com_o_grupo_nao_grava_nada` |
| FR-10320, FR-10321, FR-10322 | `responsaveis.ler` só no Edital com linha, com a memória da requisição (R-003) | ESC `TETO_DO_RESOLVEDOR`, `TETO_DO_RESOLVEDOR_POR_EDITAL`, `test_com_editais_com_linha_o_resolvedor_custa_um_termo_por_edital`; PAG `test_a_memoria_do_resolvedor_e_por_processo_e_por_unidade`; `test_o_grupo_le_o_resolvedor_uma_vez_por_edital_com_linha_com_1_e_com_30_conduzidos`, `test_o_grupo_custa_o_mesmo_com_1_e_com_10_pessoas_no_papel`; PAG `test_quem_nao_conduz_…` |
| FR-10323 | o plano começou com a `161` na `main` (`4595bd04`) | [plan.md](plan.md) |
| FR-10324 | `doc/cenarios-de-treinamento/guia-da-equipe.md` | leitura |
| FR-10325 | [plan.md](plan.md), "Operação e ajuda" | leitura |
| UX-2000 a UX-2003 | o parcial e `telas/minhas-etapas.css` | PUR (renderização); conferência no navegador a 1024 e a 375 px |
| SC-4100 | — | CEN `test_c08_a_presidencia_ve_decidir_o_recurso_com_quem_julga_…` |
| SC-4101, SC-4103 | — | CEN `test_c04_com_a_ordem_emitida_…` |
| SC-4102 | — | CEN `test_em_todo_cenario_cada_providencia_aparece_uma_vez_…` (C01 a C23); o acúmulo com Publicador (C04), Julgador (C08) e designação (C16) |
| SC-4104 | — | PAG (Gestor; membro, Publicador e Julgador sem condução) |
| SC-4105 | — | CEN C05, C16, C08 com vínculo |
| SC-4106 | — | CEN (vocabulário em C01 a C23); PUR |
| SC-4107 | — | PAG `test_abrir_a_pagina_com_o_grupo_nao_grava_nada` |
| SC-4108 | — | ESC |
| SC-4109 | — | CEN `test_c08_o_bloco_do_centro_existe_…`; conferência no navegador |
| SC-4110 | humano, pendente | — |
