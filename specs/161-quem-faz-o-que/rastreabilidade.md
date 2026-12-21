# Rastreabilidade: Quem faz o quê

Requisito → onde está → onde se prova. `ps/` é `backend/processo_seletivo/`; `t/` é `backend/tests/`.
Os testes: `RES` = `t/interface/test_responsaveis.py`; `BLO` = `t/interface/test_quem_faz_o_que.py`;
`COMP` = `t/interface/test_quem_faz_o_que_composicao.py`; `CEN` =
`t/integration/treinamento/test_quem_faz_o_que_nos_cenarios.py`.

| Requisito | Onde | Prova |
|---|---|---|
| FR-6900 | `_quem_faz_o_que.html`, incluído em `centro_do_edital.html` depois da `cc-grade` | BLO `test_o_bloco_fica_depois_da_primeira_dobra_e_recolhido` |
| FR-6901, FR-6902 | `centro_do_edital.desenhar` (só com `ve_a_matriz`; o Centro só existe com andamento) | BLO `test_quem_ve_o_bloco` |
| FR-6903, FR-6904 | `quem_faz_o_que.compor` (fases do Centro, `centro.etapas_governadas`, `sem_frente`) | COMP `test_a_etapa_governada_fica_na_frente_vagas_e_as_vazias_numa_linha_so` |
| FR-6905 | `compor` lê `Macrofase.providencias` | BLO `test_as_linhas_sao_as_providencias_do_centro_fase_a_fase` |
| FR-6906 | `responsaveis.Bases.quem_pratica` | RES `test_cada_papel_da_derivacao_acha_a_sua_base`, CEN C12 |
| FR-6907 | `responsaveis.ler` (vínculos vigentes, pela permissão do catálogo) | RES `test_o_papel_da_unidade_e_lido_pelo_vinculo_vigente_da_unidade_do_edital`; BLO `test_o_papel_da_unidade_sem_vinculo_diz_o_que_leu_e_com_vinculo_nomeia`; CEN C08 |
| FR-6908 | `responsaveis.juntar`, `Quem.texto_das_bases`; "você" no parcial | RES `test_a_mesma_pessoa_aparece_uma_vez_com_as_bases_juntas`; BLO `test_a_presidencia_e_voce_e_o_nome_vem_com_a_base` |
| FR-6909 | `quem_faz_o_que._falta`, `url_da_base`, `url_da_conferencia` (R-010) | BLO `test_a_etapa_sem_alocacao_conta_no_titulo_e_leva_a_alocacao`; COMP `test_a_conferencia_sem_ninguem_leva_a_tela_que_aloca` |
| FR-6910 | o parcial (espera com origem, impedimento com quem resolve) | COMP `test_a_espera_diz_a_data_com_a_origem_e_nao_quem_pode`, `test_o_impedimento_diz_quem_resolve_pela_derivacao`; CEN C08 |
| FR-6911 | `NOTA_DO_GESTOR`, `NOTA_SEM_PRESIDENCIA` | BLO `test_a_presidencia_e_voce_e_o_nome_vem_com_a_base`, `test_a_comissao_sem_presidencia_conta_e_diz_que_o_gestor_responde` |
| FR-6912 | `Bloco.sem_presidencia`, contagem (Q-161-1, respondida em 21/12: opção (a)) | BLO `test_a_comissao_sem_presidencia_conta_e_diz_que_o_gestor_responde` |
| FR-6913 | `_etapas_na_fase`; `Andamento.etapas`; `pendentes_por_membro_nas_etapas` | BLO `test_cada_etapa_com_os_alocados_e_a_conta_da_mesa`, `test_a_etapa_sem_efeito_no_gps_nao_diz_pendentes`; CEN C05 |
| FR-6914 | `Frente.conferencia` (R-008); a frase sem presidência no parcial (D-011) | COMP `test_a_conferencia_sem_alocado_nao_conta`, `test_a_conferencia_sem_ninguem_leva_a_tela_que_aloca`; CEN C12 |
| FR-6915 | `Frente.designacoes`, `designacao_conta` | CEN C16, C17 |
| FR-6916 | `responsaveis.ler` (ativo, revogação, papel vigente; a suspensão nos papéis da unidade e na designação; na comissão, a leitura da derivação, pela emenda de 21/12 e a D-011) | RES `test_alocacao_e_vinculo_inativos_nao_contam`, `test_a_presidencia_e_lida_como_a_derivacao_le_e_pelo_nome`, `test_o_papel_da_unidade_e_lido_pelo_vinculo_vigente_da_unidade_do_edital`, `test_a_designacao_conta_so_com_o_papel_formalizacao_vigente` |
| FR-6917, FR-6918, FR-6919 | nenhum texto de prazo da comissão nem de "parado"; o bloco só lê providências | BLO `test_o_bloco_tem_a_nota_de_cobertura_e_nao_fala_em_atraso`; CEN (vocabulário em C05, C08, C12, C16, C17) |
| FR-6920 | `COBERTURA`, `FORA` | BLO `test_o_bloco_tem_a_nota_de_cobertura_e_nao_fala_em_atraso` |
| FR-6921 | `responsaveis.ler` e `quem_faz_o_que.ler` só consultam | BLO `test_abrir_o_bloco_nao_grava_nada` |
| FR-6922 | nenhum ato no parcial; os links levam às telas que verificam | BLO (o parcial não tem formulário); revisão do parcial |
| FR-6923, FR-6924 | consultas fixas (R-006); o bloco só para quem vê a matriz | BLO `test_o_custo_do_bloco_nao_cresce_com_alocados_nem_designacoes`, `test_quem_nao_ve_o_bloco_nao_paga_a_leitura` |
| FR-6925, FR-6926 | as providências da derivação entram como estão, com o papel delas | BLO `test_as_linhas_sao_as_providencias_do_centro_fase_a_fase`; CEN C08 |
| FR-6927 | o bloco é Edital × frente, e a base é uma tupla de textos (uma nova base entra sem mudar as outras) | `responsaveis.Quem.bases` |
| FR-6928 | `doc/cenarios-de-treinamento/guia-da-equipe.md`; o [quickstart](quickstart.md) | leitura |
| SC-2290 | — | BLO `test_as_linhas_sao_as_providencias_do_centro_fase_a_fase` |
| SC-2291 | — | CEN C05, C08, C12, C16, C17 |
| SC-2292 | — | BLO `test_a_etapa_sem_alocacao_conta_no_titulo_e_leva_a_alocacao`, `test_sem_ausencia_o_titulo_nao_fala_em_sem_ninguem`, `test_a_comissao_sem_presidencia_conta_e_diz_que_o_gestor_responde`; CEN C17 |
| SC-2293 | — | BLO e CEN (vocabulário) |
| SC-2294 | — | BLO `test_o_custo_do_bloco_nao_cresce_com_alocados_nem_designacoes` |
| SC-2295 | — | BLO `test_abrir_o_bloco_nao_grava_nada` |
| SC-2296 | — | BLO `test_quem_ve_o_bloco`; CEN `test_c12_quem_so_confere_abre_o_centro_sem_o_bloco` |
| SC-2297 | humano, pendente | — |
| UX-720 | o `summary` do parcial | BLO `test_a_etapa_sem_alocacao_conta_no_titulo_e_leva_a_alocacao`, `test_sem_ausencia_o_titulo_nao_fala_em_sem_ninguem` |
| UX-721, UX-722 | o parcial ("Quem pode:", "Sem ninguém" com sinal; sinal e palavra da fase do mapa) | BLO, COMP |
| UX-723 | `telas/centro.css` (lista, `overflow-wrap`) | conferência no navegador a 375 px |
| UX-724 | `responsaveis.ler` (nome legível) | RES `test_a_presidencia_e_lida_como_a_derivacao_le_e_pelo_nome`; CEN C16 |
