# Rastreabilidade da 288

`E` é `backend/tests/integration/portal/test_inscricao_enxuta.py`; `N`, `backend/tests/navegador/test_jornada_enxuta.py`; `D`, `backend/tests/navegador/test_jornada_dos_dados_que_abrem.py`.

| Requisito | Prova |
|---|---|
| FR-19400 | `E::test_a_vaga_tem_a_troca_ao_lado_e_nenhuma_frase_a_repete` e o inventário de [research.md](research.md) |
| FR-19401 | `E::test_situacao_prazo_e_pendencia_seguem_juntos_depois_de_cada_arquivo`, `N::test_a_caixa_da_situacao_conserva_o_prazo_depois_de_anexar`, `E::test_quem_atingiu_o_limite_le_o_prazo_e_nao_um_convite`, `E::test_faltando_so_escolher_como_concorrer_a_tela_nao_diz_que_so_falta_enviar`, `backend/tests/interface/test_requerimento_na_jornada.py::TestARevisao::test_com_os_documentos_anexados_a_inscricao_nao_promete_o_envio` |
| FR-19402 | `E::test_a_regra_do_arquivo_aparece_uma_vez_e_descreve_cada_campo` |
| FR-19403 | `E::test_o_que_o_edital_pede_fica_a_vista_ate_anexar_e_a_um_toque_depois`, `N::test_com_nome_comprido_as_gavetas_abrem_e_nada_rola_para_o_lado`, `backend/tests/portal/test_documento_comprova_criterio.py::test_o_que_vale_pontos_nao_se_recolhe_depois_de_anexado` |
| FR-19404 | `E::test_a_revisao_avisa_antes_do_botao` |
| FR-19405 | `E::test_a_revisao_diz_que_falta_a_concorrencia_e_nao_oferece_enviar`, `E::test_a_concorrencia_escolhida_nao_se_cobra` |
| FR-19406 | `E::test_o_nome_social_tem_destaque_e_o_decreto_fica_na_explicacao` |
| FR-19407 | `E::test_encerrado_o_prazo_nada_convida`, e os casos de prazo, suspensão, limite e retificação que já existiam |
| FR-19409 | `N::test_trocar_de_vaga_pergunta_so_a_quem_digitou`, `E::test_sem_script_o_aviso_da_troca_de_vaga_fica_a_vista` |
| FR-19408, UX-7800 | A suíte do portal: só mudaram os textos conferidos. O roteiro medido antes e depois é o mesmo |
| UX-7801 | `D::test_um_toque_depois_dos_dados` |
| UX-7802 | `N::test_cada_gaveta_e_cada_botao_dizem_de_que_documento_sao` |
| SC-12400, SC-12401 | A medida abaixo, `N::test_anexado_o_documento_recolhe_o_que_servia_para_anexar`, `N::test_com_nome_comprido_as_gavetas_abrem_e_nada_rola_para_o_lado` e `N::test_com_a_letra_larga_e_a_pagina_ampliada_nada_rola_para_o_lado` |

## A medida

Palavras do GPS, sem nome, valor nem texto do Edital, e altura em telas de 375 por 812.

| Tela | Palavras, Edital com reserva | Altura | Palavras, Edital simples | Altura |
|---|---|---|---|---|
| E-mail | 47 → 27 | 1,0 → 1,0 | 51 → 31 | 1,0 → 1,0 |
| Código | 141 → 56 | 1,6 → 1,1 | 149 → 60 | 1,7 → 1,2 |
| Seus dados | 133 → 48 | 1,6 → 1,0 | 141 → 52 | 1,7 → 1,0 |
| Sua inscrição | 336 → 171 | 6,7 → 4,9 | 141 → 97 | 1,8 → 1,4 |
| Revisar e enviar | 121 → 113 | 4,1 → 2,9 | 86 → 77 | 1,7 → 1,3 |
| Inscrição enviada | 146 → 114 | 1,5 → 1,4 | 171 → 132 | 1,7 → 1,5 |
| **Total** | **924 → 529** | **16,5 → 12,4** | **739 → 449** | **9,5 → 7,5** |

O Edital com reserva é o modelo de ingresso por títulos, com nove documentos na ampla e dez na reserva. O simples é o de chamada pública por sorteio, sem documentos.
