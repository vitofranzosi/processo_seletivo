# Rastreabilidade da 285

`P` é `backend/tests/integration/portal/test_pdf_que_nao_abre.py`; `U`, `backend/tests/unit/test_pdf_que_abre.py`; `R`, `backend/tests/integration/apoio/test_requerimento_assinado.py`.

| Requisito | Prova |
|---|---|
| FR-19100 | `P::test_na_inscricao_a_recusa_explica_e_o_anterior_continua`, `P::test_na_convocacao_recusa_no_cartao_e_avisa_na_duvida`, `P::test_na_identificacao_e_recusado`, `P::test_na_consulta_cadastral_e_recusado`, `P::test_no_anexo_do_edital_e_recusado`, `R::test_o_que_nao_serve_e_recusado_na_pagina` |
| FR-19101 | `U::test_a_recusa_diz_o_que_fazer_e_deixa_o_arquivo_onde_estava`, `P::test_na_inscricao_a_recusa_explica_e_o_anterior_continua` |
| FR-19102, FR-19104 | `P::test_encerradas_as_inscricoes_o_aviso_some`, `P::test_o_duvidoso_e_guardado_igual_e_o_aviso_fica_ate_ser_trocado`, `P::test_na_convocacao_recusa_no_cartao_e_avisa_na_duvida` |
| FR-19103 | `P::test_o_que_foi_recebido_antes_da_regra_e_dito_e_nao_vira_inscricao`, `P::test_a_enviada_nao_se_mexe_nem_recebe_aviso` |
| FR-19105 | `U::test_o_arquivo_hostil_nao_segura_o_atendimento` |
| FR-19107 | `U::test_a_pagina_escrita_de_um_jeito_incomum_nunca_e_recusada`, `U::test_protecao_que_nao_se_soube_ler_deixa_duvida`, `U::test_nenhum_arquivo_estragado_derruba_a_pagina`, `U::test_o_protegido_anexado_dentro_de_outro_nao_protege_o_de_fora` |
| FR-19108 | `P::test_o_inventario_conta_os_rascunhos_e_nao_diz_de_quem` |
| FR-19106 | `U::test_toda_situacao_ruim_tem_frase_em_cada_lugar` |
| UX-7500 | `P::test_o_bom_passa_sem_uma_palavra` |
| SC-12100 | `U::test_o_bom_abre`, `U::test_os_legitimos_passam_sem_aviso`, `U::test_o_cortado_e_incompleto`, `U::test_so_a_senha_de_abertura_recusa`, e a amostra do estudo, conferida com o código final em 01/01/2027 |
