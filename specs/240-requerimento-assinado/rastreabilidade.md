# Rastreabilidade: O requerimento assinado entra na recuperação de acesso (240)

Caminhos relativos a `backend/tests/`. `req` é `integration/apoio/test_requerimento_assinado.py`; `jornada`, `navegador/test_jornada_da_recuperacao.py`.

| Requisito | Teste |
|---|---|
| FR-14200 | `req::test_lucia_anexa_e_paulo_recebe_o_original`, `req::test_o_que_nao_serve_e_recusado_na_pagina`, `req::test_o_limite_e_o_dos_documentos_do_candidato`, `req::test_a_recusa_nunca_manda_regravar_o_arquivo` |
| FR-14201 | `req::test_na_prova_presencial_nada_se_anexa`, `integration/apoio/test_recuperar.py::test_a_jornada_das_duas_pessoas` |
| FR-14202 | `req::test_lucia_anexa_e_paulo_recebe_o_original`, `req::test_o_banco_recusa_o_que_o_comando_nao_faria`, `req::test_o_pedido_que_nao_se_grava_nao_deixa_arquivo` |
| FR-14203 | `req::test_o_requerimento_continua_no_pedido_terminado`; a página não tem ato que troque ou apague |
| FR-14204 | `req::test_nenhum_outro_papel_abre`, `req::test_de_outra_unidade_ou_por_outra_conta_nao_existe` |
| FR-14205 | `req::test_cada_abertura_vai_a_trilha_sem_dado_pessoal`, `req::test_o_arquivo_que_sumiu_ou_mudou_nao_e_entregue` |
| FR-14206 | `req::test_o_arquivo_que_sumiu_ou_mudou_nao_e_entregue` |
| FR-14207 | `req::test_lucia_anexa_e_paulo_recebe_o_original`, `req::test_o_pedido_de_antes_nao_se_aprova_e_diz_o_que_fazer` |
| FR-14208 | O texto do campo; nenhuma tela diz que a assinatura é válida |
| FR-14209 | `req::test_o_diagnostico_e_o_inventario_alcancam_o_requerimento`, `integration/diagnostico/test_conferencia_da_restauracao.py` |
| SC-7600 | `req::test_o_pedido_de_antes_nao_se_aprova_e_diz_o_que_fazer`, `jornada::test_ana_volta_e_envia_o_documento` |
| SC-7601 | `req::test_lucia_anexa_e_paulo_recebe_o_original`, `jornada::test_ana_volta_e_envia_o_documento` |
| SC-7602 | `req::test_nenhum_outro_papel_abre`, `req::test_de_outra_unidade_ou_por_outra_conta_nao_existe` |
