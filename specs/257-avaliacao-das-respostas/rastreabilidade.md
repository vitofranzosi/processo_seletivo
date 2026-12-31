# Rastreabilidade: a origem da página pública e a avaliação do candidato (257)

Caminhos relativos a `backend/tests/`. `exclusao` é `integration/duvidas/test_exclusao.py`; `pagina`, `portal/test_assistente_na_pagina.py`; `esclareceu`, `portal/test_esclareceu.py`; `nav`, `navegador/test_jornada_do_esclareceu.py`.

| Requisito | Teste |
|---|---|
| FR-16100 | `pagina::test_a_pagina_grava_com_a_origem_dela_e_a_gestao_com_a_do_piloto` |
| FR-16101 | `pagina::test_a_pagina_grava_com_a_origem_dela_e_a_gestao_com_a_do_piloto`; o Experimentar, `integration/duvidas/test_experimentar.py` |
| FR-16102 | sem padrão na assinatura; quem não diz a origem falha com `TypeError` |
| FR-16103 | `exclusao::test_a_exclusao_nao_alcanca_a_pagina_publica_nem_o_experimentar` |
| FR-16104 | `exclusao::test_a_exportacao_do_piloto_nao_traz_a_pagina_publica` |
| FR-16105 | a `duvidas/0005` só troca a restrição |
| SC-9100 | `pagina::test_a_pagina_grava_com_a_origem_dela_e_a_gestao_com_a_do_piloto` |
| SC-9101 | `exclusao::test_a_exclusao_nao_alcanca_a_pagina_publica_nem_o_experimentar` |
| FR-16106 | `esclareceu::test_sim_agradece_e_da_para_mudar_para_nao`, `esclareceu::test_falha_nao_pergunta_nem_aceita` |
| FR-16107 | `esclareceu::test_sim_agradece_e_da_para_mudar_para_nao` |
| FR-16108 | `esclareceu::test_sim_agradece_e_da_para_mudar_para_nao`; a troca só ganha a coluna `esclareceu` |
| FR-16109 | `esclareceu::test_outra_sessao_nao_marca_a_resposta_de_ninguem`, `esclareceu::test_conversa_nova_noutra_aba_nao_leva_a_marca_da_antiga`, `esclareceu::test_resposta_que_nao_existe_nao_grava`, `esclareceu::test_falha_nao_pergunta_nem_aceita` |
| FR-16110 | `esclareceu::test_valor_forjado_nao_grava` |
| FR-16111 | `esclareceu::test_dizer_nao_chama_o_modelo_nem_conta_turno` |
| FR-16112 | `esclareceu::test_nao_mostra_o_contato_do_rodape` |
| FR-16113 | o módulo `esclareceu` inteiro, que envia o formulário sem script |
| FR-16114 | `esclareceu::test_o_prototipo_da_gestao_nao_pergunta`; o Experimentar não recebe a rota |
| SC-9102 | `nav::test_sim_alterar_para_nao_e_continuar` |
| SC-9103 | `esclareceu::test_outra_sessao_nao_marca_a_resposta_de_ninguem` |
| SC-9104 | `nav::test_sim_alterar_para_nao_e_continuar`, a 375 e a 1280 px |
| UX-4800 | `nav::test_sim_alterar_para_nao_e_continuar`, com a fonte comum e com uma larga |
| UX-4801 | `nav::test_sim_alterar_para_nao_e_continuar` |
| UX-4802 | `nav::test_sim_alterar_para_nao_e_continuar` |
| UX-4803 | `nav::test_sim_alterar_para_nao_e_continuar` |
| UX-4804 | `nav::test_sim_alterar_para_nao_e_continuar` |
