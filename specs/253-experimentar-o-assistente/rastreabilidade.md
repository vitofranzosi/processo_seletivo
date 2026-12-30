# Rastreabilidade: Experimentar o assistente (253)

Caminhos relativos a `backend/tests/`. `motor` é `integration/duvidas/test_experimentar.py`; `tela`, `interface/test_experimentar.py`; `nav`, `navegador/test_jornada_de_experimentar.py`.

| Requisito | Teste |
|---|---|
| FR-15700 | `motor::test_as_mensagens_sao_as_mesmas_da_pagina_publica` |
| FR-15701 | `tela::test_a_mostrada_avisa_que_pode_estar_errada` |
| FR-15702 | `motor::test_sem_ninguem_habilitado_a_conversa_acontece_e_mede`, `nav::test_experimentar_analisar_repetir_e_voltar` |
| FR-15703 | `motor::test_a_versao_anterior_se_consulta_no_ultimo_instante_dela`, `tela::test_edital_forjado_e_404_e_o_grande_nao_comeca` |
| FR-15704 | `motor::test_a_versao_anterior_se_consulta_no_ultimo_instante_dela` |
| FR-15705 | `motor::test_quem_nao_administra_nao_experimenta`, `tela::test_a_demonstracao_nao_chega` |
| FR-15706 | a `perguntar` é a mesma: `motor::test_as_mensagens_sao_as_mesmas_da_pagina_publica` |
| FR-15707 | `motor::test_da_para_experimentar_antes_de_por_em_uso` |
| FR-15708 | `motor::test_experimentar_outro_nao_muda_nem_suspende_o_que_esta_em_uso` |
| FR-15709 | `tela::test_o_modelo_que_saiu_deixa_a_conversa_para_leitura` |
| FR-15710 | `tela::test_a_barrada_mostra_o_texto_so_na_analise`, `tela::test_a_sugestao_responde_sem_o_modelo_e_nao_se_repete` |
| FR-15711 | `tela::test_a_mostrada_avisa_que_pode_estar_errada`, `tela::test_sem_trecho_a_analise_nao_diz_que_ha_o_que_comparar` |
| FR-15712 | `tela::test_a_barrada_mostra_o_texto_so_na_analise`, `tela::test_resposta_ilegivel_nao_quebra_a_pagina` |
| FR-15713 | `nav::test_experimentar_analisar_repetir_e_voltar` |
| FR-15714 | `nav::test_experimentar_analisar_repetir_e_voltar`, `motor::test_sem_ninguem_habilitado_a_conversa_acontece_e_mede` |
| FR-15715 | `motor::test_repetir_leva_as_mesmas_mensagens_ao_outro_modelo_numa_chamada` |
| FR-15716 | `motor::test_repetir_leva_as_mesmas_mensagens_ao_outro_modelo_numa_chamada` |
| FR-15717 | `tela::test_repetir_abre_outra_conversa_e_as_duas_se_acham` |
| FR-15718 | `motor::test_cada_administrador_so_alcanca_as_suas`, `tela::test_o_historico_retoma_e_apaga`, `motor::test_apagar_e_so_o_proprio` |
| FR-15719 | `tela::test_a_conversa_de_outra_pessoa_e_inexistente_em_toda_rota` |
| FR-15720 | `motor::test_aos_trinta_dias_some_e_nada_mais_e_tocado` |
| FR-15721 | `motor::test_a_exclusao_do_piloto_e_a_avaliacao_nao_tocam_experimento` |
| FR-15722 | `motor::test_sem_ninguem_habilitado_a_conversa_acontece_e_mede` |
| FR-15723 | `motor::test_o_que_a_compatibilidade_diz_e_o_que_a_pergunta_faz` |
| FR-15724 | `motor::test_o_edital_que_nao_cabe_nao_comeca_e_indica_quem_atende` |
| FR-15725 | `motor::test_o_edital_que_nao_cabe_nao_comeca_e_indica_quem_atende`, `tela::test_edital_forjado_e_404_e_o_grande_nao_comeca` |
| FR-15726 | `tela::test_escolher_diz_se_cabe_sem_chamar_o_modelo` |
| FR-15727 | `motor::test_o_edital_que_nao_cabe_nao_comeca_e_indica_quem_atende`, `nav::test_experimentar_analisar_repetir_e_voltar` |
| FR-15728 | `tela::test_a_conversa_de_outra_pessoa_e_inexistente_em_toda_rota` |
| FR-15729 | `interface/test_servico_de_ia.py` |
| FR-15730 | `tests/seguranca/test_papel_institucional_administra_unidades.py` |
| FR-15731 | [quickstart.md](quickstart.md), ensaiado por `nav::test_experimentar_analisar_repetir_e_voltar` |
| UX-4600 | `nav::test_experimentar_analisar_repetir_e_voltar` |
| UX-4601 | `interface/static/interface/experimentar.js`, com as frases do painel |
| UX-4602 | `nav::test_experimentar_analisar_repetir_e_voltar` |
| UX-4603 | `tela`: todas as páginas são testadas por formulário, sem script |
| SC-8700 | `nav::test_experimentar_analisar_repetir_e_voltar` |
| SC-8701 | `motor::test_as_mensagens_sao_as_mesmas_da_pagina_publica` |
| SC-8702 | `tela::test_a_conversa_de_outra_pessoa_e_inexistente_em_toda_rota`, `motor::test_cada_administrador_so_alcanca_as_suas` |
| SC-8703 | `motor::test_repetir_leva_as_mesmas_mensagens_ao_outro_modelo_numa_chamada` |
| SC-8704 | `motor::test_o_edital_que_nao_cabe_nao_comeca_e_indica_quem_atende`, `tela::test_escolher_diz_se_cabe_sem_chamar_o_modelo` |
| SC-8705 | `motor::test_aos_trinta_dias_some_e_nada_mais_e_tocado` |
| SC-8706 | humano, pelo [quickstart.md](quickstart.md) |
