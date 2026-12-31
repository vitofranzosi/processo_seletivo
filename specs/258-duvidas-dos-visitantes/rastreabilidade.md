# Rastreabilidade: a retenção e a página "Dúvidas dos visitantes" (258)

Caminhos relativos a `backend/tests/`. `retencao` é `integration/duvidas/test_retencao_das_perguntas.py`; `pagina`, `portal/test_assistente_na_pagina.py`.

| Requisito | Teste |
|---|---|
| FR-16200 | `retencao::test_so_a_pagina_publica_e_so_o_que_passou_do_corte`, `retencao::test_a_rotina_diaria_limpa_com_a_role_de_producao` |
| FR-16201 | `retencao::test_com_a_rotina_diaria_nada_passa_do_que_se_diz_ao_candidato` |
| FR-16202 | `duvidas/domain/retencao.py`; `retencao::test_com_a_rotina_diaria_nada_passa_do_que_se_diz_ao_candidato` |
| FR-16203 | `retencao::test_os_numeros_sao_os_mesmos_depois_de_limpar_e_de_limpar_de_novo`, `retencao::test_o_mes_e_o_da_zona_institucional_e_os_editais_nao_se_misturam` |
| FR-16204 | `retencao::test_a_parte_conta_uma_vez_por_resposta_e_so_o_que_e_do_edital` |
| FR-16205 | `retencao::test_a_limpeza_que_cai_no_meio_nao_muda_nada` |
| FR-16206 | `retencao::test_duas_limpezas_ao_mesmo_tempo_somam_uma_vez` |
| FR-16207 | `retencao::test_a_conversa_que_atravessa_o_corte_conta_uma_vez` |
| FR-16208 | `retencao::test_as_contagens_nao_levam_a_uma_pergunta` |
| FR-16209 | `pagina::test_a_conversa_termina_antes_de_as_perguntas_dela_sairem`, `pagina::test_o_envio_que_nao_grava_nao_mantem_viva_a_conversa_apagada`, `pagina::test_nova_conversa_comeca_a_contar_dali`, `pagina::test_marca_ilegivel_na_sessao_nao_quebra_o_envio` |
| FR-16210 | `retencao::test_quem_le_durante_a_limpeza_ve_os_mesmos_numeros` |
| FR-16211 | a situação do `RA-3` e do `RA-12` em `duvidas/domain/habilitacao.py`, que a página lista |
| FR-16212 | na segunda entrega |
| FR-16213 | na segunda entrega |
| FR-16214 | na segunda entrega |
| FR-16215 | na segunda entrega |
| FR-16216 | na segunda entrega |
| FR-16217 | na segunda entrega |
| FR-16218 | na segunda entrega |
| FR-16219 | na segunda entrega |
| FR-16220 | na segunda entrega |
| FR-16221 | na segunda entrega |
| FR-16222 | na segunda entrega |
| FR-16223 | na segunda entrega |
| FR-16224 | na segunda entrega |
| FR-16225 | na segunda entrega |
| FR-16226 | na segunda entrega |
| FR-16227 | na segunda entrega |
| FR-16228 | na segunda entrega |
| FR-16229 | na segunda entrega |
| SC-9200 | `retencao::test_os_numeros_sao_os_mesmos_depois_de_limpar_e_de_limpar_de_novo`, `retencao::test_duas_limpezas_ao_mesmo_tempo_somam_uma_vez` |
| SC-9201 | `retencao::test_a_limpeza_que_cai_no_meio_nao_muda_nada` |
| SC-9202 | `retencao::test_as_contagens_nao_levam_a_uma_pergunta` |
| SC-9203 | na segunda entrega |
| SC-9204 | na segunda entrega |
| SC-9205 | na segunda entrega |
| SC-9206 | na segunda entrega |
| UX-4900 | na segunda entrega |
| UX-4901 | na segunda entrega |
| UX-4902 | na segunda entrega |
| UX-4903 | na segunda entrega |
| UX-4904 | na segunda entrega |
| UX-4905 | na segunda entrega |
| UX-4906 | na segunda entrega |
