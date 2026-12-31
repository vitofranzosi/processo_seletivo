# Rastreabilidade: O link da TV (234)

Caminhos relativos a `backend/tests/`. `tv` = `captacao/test_televisoes.py`; `acesso` = `captacao/test_acesso.py`; `conta` = `captacao/test_central.py`; `nav` =
`navegador/test_central_de_captacao.py::test_do_link_criado_na_tela_a_tv_ligada_e_retirada`.

| Requisito | Teste |
|---|---|
| FR-13600 | `tv::test_so_o_gestor_tem_a_permissao`, `tv::test_sem_a_permissao_nem_se_ve_nem_se_cria_nem_se_retira`, `tv::test_sem_login_a_tela_leva_a_entrada` |
| FR-13601 | `conta::test_a_tv_so_ve_a_unidade_do_link_e_o_endereco_nao_a_amplia`, `conta::test_sem_alcance_nenhum_nada_se_le`, `tv::test_a_tela_so_oferece_os_editais_da_unidade_e_recusa_o_de_outra` |
| FR-13602 | `tv::test_cada_unidade_so_alcanca_as_tvs_dela` |
| FR-13603 | `tv::test_a_tv_sem_nome_que_sirva_e_recusada_e_o_formulario_fica`, `tv::test_recarregar_a_pagina_do_link_nao_cria_outra_tv_nem_o_mostra` |
| FR-13604 | `tv::test_do_link_a_tv_com_os_editais_e_o_rodizio_escolhidos`, `tv::test_sem_escolher_a_tv_mostra_tambem_o_que_abrir_depois`, `nav` |
| FR-13605 | `tv::test_a_chave_nao_fica_no_banco_na_sessao_no_log_nem_na_trilha`, `tv::test_recarregar_a_pagina_do_link_nao_cria_outra_tv_nem_o_mostra`, `nav`; o log do nginx, só no manual (§14) |
| FR-13606 | `tv::test_gerar_outro_mata_o_anterior_e_guarda_as_escolhas`, `tv::test_a_consulta_com_o_link_antigo_nao_conta_para_o_novo` |
| FR-13607 | `acesso::test_a_chave_abre_a_central_e_some_do_endereco`, `acesso::test_a_televisao_nao_entra_na_gestao`, `acesso::test_o_cookie_forjado_nao_vale`, `nav` |
| FR-13608 | `tv::test_retirar_tira_uma_tv_e_deixa_as_outras`, `nav` |
| FR-13609 | `acesso::test_a_chave_abre_a_central_e_some_do_endereco` (o cookie se renova a cada abertura) |
| FR-13610 | `tv::test_a_ultima_consulta_se_registra_uma_vez_por_minuto_e_so_a_da_tv`, `test_captacao_e_ponta.py::test_o_painel_nao_grava_nada` |
| FR-13611 | `tv::test_a_tela_diz_que_tv_e_um_aparelho_e_onde_ela_pode_ficar`, `tv::test_a_instrucao_nao_manda_favoritar_depois_de_abrir` |
| FR-13612 | `tv::test_os_tres_atos_vao_a_trilha_da_unidade_com_o_nome_do_aparelho`, `tv::test_a_chave_nao_fica_no_banco_na_sessao_no_log_nem_na_trilha` |
| FR-13613 | `tv::test_a_central_leva_o_gestor_a_tela_e_desligada_ela_nao_existe`, `tv::test_sem_a_permissao_nem_se_ve_nem_se_cria_nem_se_retira` |
| FR-13614 | a configuração saiu de `config/settings/`, do `.env.example` e do manual; `acesso::test_a_chave_errada_e_recusada_e_nao_aparece_no_log` |
| SC-7005 | `nav` |
| SC-7006 | `nav` espera até 15 segundos pela TV retirada |
| EC-1 | `tv::test_recarregar_a_pagina_do_link_nao_cria_outra_tv_nem_o_mostra` |
| EC-2 | `tv::test_retirar_tira_uma_tv_e_deixa_as_outras`, `nav` |
| EC-3 | `tv::test_o_edital_escolhido_que_encerrou_sai_da_tela_sem_virar_nao_encontrado` |
| EC-4 | `tv::test_quem_criou_o_link_continua_vendo_como_pessoa_no_proprio_navegador` |
| EC-5 | a entrada da TV não consulta quem criou o link (`captacao/televisoes.py`, `pelo_resumo`); só por leitura do código |
| EC-6 | o endereço está escrito na página (`templates/captacao/televisoes.html`); o alfabeto é conferido em `tv::test_a_chave_nao_fica_no_banco_na_sessao_no_log_nem_na_trilha` |
| EC-8 | `tv::test_o_navegador_que_abriu_uma_tv_mostra_a_pessoa_os_editais_dela` |
| EC-7 | `tv::test_o_segundo_clique_em_gerar_outro_nao_mata_o_link_ja_copiado` |

## Capturas

[O formulário](capturas/tvs.jpg), [o link, logo depois de criado](capturas/link.jpg) e [a lista](capturas/lista.jpg). Os dados e o link são de teste.

**Falta, e é humano:** abrir o link numa TV de verdade, pelo navegador dela.
