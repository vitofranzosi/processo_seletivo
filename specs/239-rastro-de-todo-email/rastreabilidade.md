# Rastreabilidade: Todo e-mail do GPS deixa rastro (239)

Caminhos relativos a `backend/tests/`. `envios`, `texto` e `queda` são `integration/apoio/test_envios.py`, `integration/apoio/test_texto_das_mensagens.py` e `integration/avisos/test_despacho_falhas.py`; `confirma` é `integration/inscricoes/test_confirmacao_por_email.py`; `guarda` é `test_situacoes_de_mensagem.py`.

| Requisito | Teste |
|---|---|
| FR-14100 | `envios::test_aceita_recusada_e_fora_do_ar`, `guarda::test_nenhuma_mensagem_vai_ao_servidor_sem_registro` |
| FR-14101 | `envios::test_o_processo_que_cai_no_meio_deixa_indeterminado`, `confirma::test_o_processo_que_cai_no_meio_deixa_que_nao_se_sabe` |
| FR-14102 | `envios::test_reenviar_o_convite_guarda_os_dois_envios` |
| FR-14103 | `guarda::test_quem_entrega_grava_o_registro`; nenhuma tabela nas migrations |
| FR-14104 | `envios::test_o_registro_nao_guarda_assunto_corpo_nem_codigo`; `integration/apoio/test_prazos.py`, que lê a tabela inteira, sem filtrar tipo |
| FR-14110 | `envios::test_aceita_recusada_e_fora_do_ar`, `texto::test_a_presidencia_que_nao_recebeu_o_caso_aparece_no_apoio` |
| FR-14111 | `queda::test_a_falta_de_conexao_fica_na_trilha_uma_vez_por_queda`, `queda::test_se_a_trilha_falha_a_queda_continua_sendo_dita`, `queda::test_conexao_que_nao_abre_nao_registra_tentativa` |
| FR-14112 | `confirma::test_o_processo_que_cai_no_meio_deixa_que_nao_se_sabe`, `confirma::test_quem_nao_chegou_a_enviar_nao_deixa_registro`, `confirma::test_duas_requisicoes_simultaneas_mandam_uma_mensagem` |
| FR-14120 | `texto::test_o_texto_do_aviso_e_o_que_a_pessoa_recebeu`, `texto::test_o_endereco_da_sala_nao_aparece` |
| FR-14121 | `texto::test_a_mensagem_sem_texto_guardado_diz_o_que_leva`, `envios::test_o_que_cada_mensagem_leva_esta_escrito` |
| FR-14122 | `texto::test_sem_conexao_a_mensagem_diz_por_que_espera`, `texto::test_a_pagina_do_aviso_diz_que_faltou_conexao` |
| FR-14123 | `envios::test_o_que_nao_vai_a_candidato_nao_aparece_a_quem_atende_um` |
| FR-14124 | `texto::test_a_presidencia_que_nao_recebeu_o_caso_aparece_no_apoio`, `texto::test_a_programacao_aparece_na_pagina_de_quem_avalia` |
| FR-14130 | `guarda::test_nenhuma_mensagem_vai_ao_servidor_sem_registro`, `guarda::test_ninguem_usa_os_atalhos_do_django`, `guarda::test_a_guarda_ve_o_envio_direto` |
| FR-14131 | `guarda::test_toda_mensagem_esta_na_matriz`, `envios::test_o_que_cada_mensagem_leva_esta_escrito` |
| SC-7500 | `envios::test_aceita_recusada_e_fora_do_ar`, `envios::test_sao_as_mensagens_do_vocabulario` |
| SC-7501 | `apoio/0003` só muda as opções de um campo |
| SC-7502 | `queda::test_a_falta_de_conexao_fica_na_trilha_uma_vez_por_queda` |
| SC-7503 | conferido na tela |
