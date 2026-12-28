# Rastreabilidade: Central de captação (232)

Caminhos relativos a `backend/tests/`. `conta` = `captacao/test_central.py`; `js` = `javascript/central.test.js`; `nav` =
`navegador/test_central_de_captacao.py`; `ponta` = `test_captacao_e_ponta.py`; `acesso` =
`captacao/test_acesso.py`.

| Requisito | Teste |
|---|---|
| FR-13400 | `conta::test_entram_as_abertas_e_as_suspensas_e_a_futura_fica_a_parte`, `nav::test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos` |
| FR-13401 | `conta::test_o_endereco_escolhe_os_editais_e_diz_o_que_nao_achou`, `conta::test_a_unidade_separa_editais_de_mesmo_numero`, `nav::test_sem_resposta_os_numeros_ficam_e_o_rodizio_comeca_pelo_endereco` |
| FR-13402 | `conta::test_conta_as_enviadas_menos_as_canceladas_e_nunca_o_rascunho` |
| FR-13403 | `conta::test_entram_as_abertas_e_as_suspensas_e_a_futura_fica_a_parte`, `conta::test_a_prorrogacao_aparece_na_leitura_seguinte` |
| FR-13404 | `conta::test_os_totais_sao_os_da_visao_geral`, `js` (sem vaga imediata; a razão) |
| FR-13405 | `test_configuracao_producao.py::test_a_central_de_captacao_vem_desligada_e_a_meta_comeca_em_duas_por_vaga` |
| FR-13406 | `conta::test_o_numero_de_consultas_nao_cresce` |
| FR-13410 | `conta::test_nenhum_dado_de_pessoa_nem_instante_de_envio_sai` |
| FR-13411 | `conta::test_a_localidade_pequena_sai_somada_e_sem_nome`, `conta::test_a_oferta_pequena_nao_se_deduz_das_outras`, `conta::test_o_edital_pequeno_nao_entra_na_distribuicao_do_conjunto` |
| FR-13412 | `nav::test_a_tela_muda_sozinha_comemora_uma_vez_e_corrige_em_silencio` |
| FR-13413 | `conta::test_desligada_a_central_nao_existe`, e o de configuração acima |
| FR-13414 | `conta::test_so_se_le`, `ponta::test_a_central_nao_grava_nada` |
| FR-13420 | `nav::test_a_tela_muda_sozinha_comemora_uma_vez_e_corrige_em_silencio` |
| FR-13421 | `nav::test_sem_resposta_os_numeros_ficam_e_o_rodizio_comeca_pelo_endereco`; o silêncio depois de um minuto fora, só por leitura do código |
| FR-13422 | `js` (o marco é comemorado uma vez; sem inscrição nova não há marco), `nav::test_a_tela_muda_sozinha_comemora_uma_vez_e_corrige_em_silencio` |
| FR-13423 | `js` (o alerta só vale perto do fim), `nav::test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos` |
| FR-13424 | `nav::test_sem_resposta_os_numeros_ficam_e_o_rodizio_comeca_pelo_endereco` |
| FR-13425 | a página nasce com o botão "Ligar o som"; o som em si não foi ouvido numa televisão |
| FR-13426 | `conta::test_sem_a_pergunta_nao_ha_territorio`, `nav::test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos` |
| FR-13427 | `conta::test_a_pagina_nao_traz_estilo_nem_script_no_documento`, `conta::test_o_script_nao_escreve_estilo_no_texto`, `nav::test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos` |
| FR-13428 | `nav::test_tudo_cabe_na_televisao_com_seis_selecoes_e_oito_polos` |
| FR-13429 | `conta::test_o_navegador_da_televisao_pode_ser_de_alguns_anos_atras`; nenhuma televisão antiga foi usada |
| FR-13430 | `js` (a localidade distingue), `nav::test_a_tela_muda_sozinha_comemora_uma_vez_e_corrige_em_silencio` |
| FR-13440 | `acesso::test_sem_login_a_pagina_leva_a_entrada_e_volta`, `acesso::test_sem_a_permissao_a_recusa_diz_o_que_falta_e_o_menu_nao_oferece`, `nav::test_a_pessoa_entra_pela_gestao_e_volta_a_ela` |
| FR-13441 | `acesso::test_so_o_gestor_e_o_papel_captacao_tem_a_permissao`, `acesso::test_quem_tem_a_permissao_entra_e_tem_o_caminho_de_volta` |
| FR-13442 | `acesso::test_a_pessoa_so_ve_a_unidade_dela` |
| FR-13443 | `acesso::test_o_menu_oferece_a_central_so_com_ela_ligada`, `interface/test_shell_da_gestao.py::test_os_itens_sao_exatamente_os_destinos_que_abrem` |
| FR-13444 | `acesso::test_trocar_a_chave_tira_a_televisao`, `acesso::test_sem_chave_que_valha_nenhuma_televisao_entra`, `test_configuracao_producao.py::test_a_chave_da_televisao_e_conferida_na_subida` |
| FR-13445 | `acesso::test_a_chave_abre_a_central_e_some_do_endereco`, `acesso::test_a_televisao_nao_entra_na_gestao`, `acesso::test_o_cookie_forjado_nao_vale` |
| FR-13446 | `seguranca/test_sessao_com_prazo.py::test_a_central_de_captacao_aberta_nao_prolonga_a_sessao` |
| SC-7000 | a consulta é a cada 10 segundos; `nav` espera até 15 |
| SC-7001 | `conta::test_os_totais_sao_os_da_visao_geral` |
| SC-7002 | `conta::test_o_conteudo_do_edital_encerrado_nao_e_lido`; medido em 28/12/2026: 27 ms com 20 mil inscrições em 10 Editais de 8 ofertas; 129 KB antes da compressão |

**Capturas**, em 1920 × 1080: [visão geral](capturas/geral.jpg), [uma seleção](capturas/selecao.jpg), [uma oferta](capturas/oferta.jpg) e
[a comemoração](capturas/marco.jpg). E [o item no menu](capturas/menu.jpg), para quem tem só o papel Captação.

**Falta, e é humano:** ver numa televisão de verdade, a alguns metros, com o som ligado.
