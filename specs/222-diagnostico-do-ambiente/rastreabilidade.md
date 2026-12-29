# Rastreabilidade — 222

Escrita depois da implementação, com o nome real de cada teste. `app/` é
`backend/processo_seletivo/diagnostico/`; os testes partem de `backend/tests/`. `u/` é
`unit/diagnostico/`, e `i/` é `integration/diagnostico/`.

## Requisitos funcionais

| Requisito | Onde foi feito | Onde é verificado |
|---|---|---|
| FR-12400 | a app é ponta; `app/rotinas.py` é a única porta | `test_diagnostico_e_ponta.py::test_nenhum_ato_importa_o_diagnostico`, `::test_o_registro_das_rotinas_e_importado_pelos_comandos_que_devem` |
| FR-12401 | `app/sondas/` só lê; `arquivos.gravacao` em área isolada; `banco.banco` em transação desfeita | `i/test_isolamento_e_sentinelas.py::test_cem_execucoes_completas_nao_mudam_o_certame_nem_enviam_nada`, `i/test_sondas.py::test_o_banco_le_e_grava_sem_deixar_dado`, `::test_a_gravacao_escreve_rele_e_apaga_numa_area_isolada` |
| FR-12402 | `app/sondas/correio.py::conexao` abre e fecha | `test_diagnostico_e_ponta.py::test_nenhuma_verificacao_envia_mensagem`, `i/test_correio.py::test_a_conexao_aceita_autentica_e_nao_envia_nada` |
| FR-12403, FR-12404 | `app/domain/erro.py`; evidências só com quantidades | `i/test_isolamento_e_sentinelas.py::test_nenhum_segredo_e_nenhum_dado_pessoal_saem_do_diagnostico` (ambiente bom e quebrado), `i/test_execucao.py::test_a_verificacao_que_quebra_e_nao_verificada_e_so_diz_a_classe_do_erro` |
| FR-12405 | `app/sondas/correio.py::_servidor`; `diretorio.py` diz só o índice do endereço | `i/test_correio.py::test_a_configuracao_mostra_o_servidor_e_so_a_presenca_da_senha`, `i/test_sondas.py::test_o_diretorio_reaproveita_a_verificacao_por_endereco` |
| FR-12406 | `app/catalogo.py` | `u/test_catalogo.py::test_cada_verificacao_do_contrato_esta_no_catalogo_como_o_contrato_diz`, `::test_toda_verificacao_tem_os_dois_textos_e_uma_sonda_que_existe` |
| FR-12407 | `app/application/executar.py::_resultado` | `i/test_comando_e_saidas.py::test_a_saida_estruturada_tem_os_campos_do_contrato` |
| FR-12408, FR-12409 | `app/domain/nomes.py` | `i/test_execucao.py::test_a_situacao_fora_do_vocabulario_e_nao_verificada`, `i/test_comando_e_saidas.py::test_a_saida_estruturada_tem_os_campos_do_contrato` |
| FR-12410 | as frases de `app/sondas/` | `i/test_correio.py::test_a_conexao_aceita_autentica_e_nao_envia_nada`, `i/test_sondas.py::test_a_data_e_hora_compara_aplicacao_e_banco_e_diz_o_que_nao_prova`, `::test_as_quatro_evidencias_sao_lidas_e_marcadas_como_fornecidas` |
| FR-12411 a FR-12413 | `app/application/executar.py::_rodar` | `i/test_execucao.py::test_a_verificacao_que_quebra_e_nao_verificada_e_so_diz_a_classe_do_erro`, `::test_a_verificacao_que_passa_do_tempo_nao_vira_verde`, `::test_a_falha_constatada_depois_do_tempo_continua_sendo_falha`, `::test_esgotado_o_tempo_da_execucao_o_resto_fica_nao_verificado`, `::test_o_erro_de_banco_de_uma_sonda_nao_derruba_as_outras` |
| FR-12414 | `app/application/executar.py::_trava` | `i/test_execucao.py::test_a_segunda_execucao_nao_espera_nem_grava` |
| FR-12415 | `app/catalogo.py::do_conjunto` | `u/test_catalogo.py::test_a_continua_nao_le_arquivo_de_candidato_nem_consulta_terceiro`, `i/test_execucao.py::test_a_continua_roda_so_as_verificacoes_leves`, `u/test_consolidacao.py::test_a_capacidade_ignora_a_verificacao_que_o_conjunto_nao_executou` |
| FR-12416 | `app/sondas/ambiente.py::versao` | `i/test_sondas.py::test_a_versao_vem_do_arquivo_que_a_implantacao_grava`, `::test_sem_o_arquivo_de_versao_e_nao_verificado` |
| FR-12417 | `app/sondas/ambiente.py::modo_do_ambiente` | `i/test_sondas.py::test_o_modo_do_ambiente_diz_o_que_esta_ligado_sem_dizer_valor`, `::test_recurso_de_demonstracao_ligado_e_atencao` |
| FR-12418 | `app/sondas/banco.py::banco`, `::estrutura` | `i/test_sondas.py::test_o_banco_le_e_grava_sem_deixar_dado`, `::test_a_estrutura_atualizada_e_operacional`, `::test_migration_pendente_e_falha` |
| FR-12419 | `app/sondas/banco.py::registros_imutaveis` | `i/test_sondas.py::test_as_duas_camadas_da_protecao_pelo_papel_de_producao`, `::test_o_papel_que_pode_alterar_uma_tabela_protegida_e_falha`, `::test_um_gatilho_desabilitado_e_falha` |
| FR-12420 | `app/sondas/ambiente.py::data_e_hora` | `i/test_sondas.py::test_a_data_e_hora_compara_aplicacao_e_banco_e_diz_o_que_nao_prova` |
| FR-12421 | `app/sondas/arquivos.py::gravacao` | `i/test_sondas.py::test_a_gravacao_escreve_rele_e_apaga_numa_area_isolada`, `::test_a_raiz_sem_escrita_e_falha` |
| FR-12422 | `app/sondas/arquivos.py::volumes`, `app/domain/tolerancias.py::do_volume` | `u/test_tolerancias.py::test_o_volume_vale_pelo_pior_dos_quatro_limites`, `i/test_sondas.py::test_os_volumes_medem_a_raiz_a_area_temporaria_e_os_declarados` |
| FR-12423, FR-12424 | `app/sondas/documentos.py::integridade` | `i/test_sondas.py::test_a_amostra_integra_e_operacional_e_nao_identifica_ninguem`, `::test_documento_ausente_e_documento_alterado_sao_falha_com_a_quantidade_por_origem`, `::test_a_amostra_interrompida_pelo_tempo_e_atencao_e_diz_quantos_ficaram`, `::test_a_amostra_para_no_teto_de_volume`, `::test_o_resultado_de_menos_de_uma_hora_e_reaproveitado`, `::test_o_terceiro_pedido_na_mesma_hora_tambem_reaproveita` |
| FR-12425 | `app/sondas/documentos.py::composicao` | `i/test_sondas.py::test_a_composicao_confere_os_ativos_e_descarta_o_documento` |
| FR-12426, FR-12427 | `app/sondas/correio.py` | `i/test_correio.py` (os doze casos do servidor falso) |
| FR-12428 | `app/sondas/entrada.py`, `app/domain/tolerancias.py::da_entrada` | `u/test_tolerancias.py::test_a_entrada_dos_candidatos_segue_a_tabela`, `i/test_sondas.py::test_os_quatro_numeros_da_entrada_aparecem_separados`, `::test_sem_pedido_na_ultima_hora_a_entrada_e_nao_verificada` |
| FR-12429 | `identidade/models.py` (`DesafioDeAcesso.envio`), `identidade/application/desafio.py::registrar_envio`, `mensagem.py::enviar_codigo` | `i/test_envio_do_codigo.py` (os seis casos) |
| FR-12430 | `app/sondas/diretorio.py` | `i/test_sondas.py::test_o_diretorio_reaproveita_a_verificacao_por_endereco`, `::test_sem_o_diretorio_declarado_e_nao_configurado` |
| FR-12431 | `app/sondas/correio.py::fila_dos_avisos` | `i/test_correio.py::test_a_fila_vazia_e_operacional`, `::test_aviso_parado_alem_do_limite_e_atencao`, `::test_a_fila_desligada_nao_se_aplica` |
| FR-12432 | `app/sondas/documentos.py::base_de_cep` | `i/test_sondas.py::test_a_base_de_cep_responde_sem_ninguem_ter_carregado_nada`, `::test_a_base_de_cep_ausente_ou_ilegivel_e_falha` |
| FR-12433 | `app/sondas/sorteio.py` | `i/test_sondas.py::test_sem_edital_que_sorteie_a_fonte_nao_se_aplica`, `::test_com_edital_que_sorteia_a_fonte_e_consultada_sem_gravar`, `::test_a_condicao_do_sorteio_le_a_versao_vigente_dos_editais_publicados` |
| FR-12434, FR-12435 | `app/rotinas.py::registrar` | `i/test_sondas.py::test_o_registro_grava_com_trabalho_sem_trabalho_e_com_falha`, `::test_a_falha_ao_gravar_o_registro_nao_se_propaga`, `i/test_rotinas_e_limpeza.py::test_a_falha_do_registro_nao_muda_o_desfecho_do_despacho` |
| FR-12436 | os comandos `despachar_avisos`, `enviar_eventos_ao_ifes_ads` e `limpar_registros_expirados` | `i/test_rotinas_e_limpeza.py` (um caso por caminho de saída de cada comando) |
| FR-12437, FR-12438 | `app/sondas/rotinas.py`, `app/domain/tolerancias.py::da_rotina` | `u/test_tolerancias.py::test_cada_rotina_tem_a_tolerancia_da_tabela`, `i/test_sondas.py::test_o_despacho_segue_a_tolerancia_dele`, `::test_a_rotina_que_nunca_registrou_execucao_e_nao_verificada`, `::test_a_rotina_desligada_nao_se_aplica` |
| FR-12439 | `seguranca/management/commands/limpar_registros_expirados.py`; `implantacao/systemd/ps-limpeza.service` | `i/test_rotinas_e_limpeza.py::test_a_limpeza_roda_as_quatro_partes_e_registra`, `::test_a_falha_de_uma_parte_nao_impede_as_outras_e_o_registro_diz_qual`, `test_scripts_de_implantacao.py` |
| FR-12440 a FR-12442 | `app/domain/evidencia.py`, `app/sondas/infraestrutura.py` | `u/test_evidencia.py` (as recusas do contrato, uma a uma), `i/test_sondas.py::test_as_quatro_evidencias_sao_lidas_e_marcadas_como_fornecidas`, `::test_sem_evidencia_nenhuma_as_quatro_sao_nao_verificadas` |
| FR-12443 | `app/domain/evidencia.py` só abre um arquivo | `i/test_sondas.py::test_as_evidencias_nao_chamam_processo_nem_abrem_rede` |
| FR-12444 | `app/domain/tolerancias.py` | `u/test_tolerancias.py::test_as_evidencias_por_idade`, `::test_o_ensaio_de_restauracao_velho_e_atencao_e_nunca_falha`, `::test_o_certificado_se_mede_pelo_que_falta`, `i/test_sondas.py::test_a_data_de_expiracao_lida_ha_mais_de_uma_hora_nao_vale` |
| FR-12445, FR-12446 | `app/catalogo.py` | `u/test_catalogo.py::test_cada_verificacao_do_contrato_esta_no_catalogo_como_o_contrato_diz` |
| FR-12447, FR-12448 | `app/domain/consolidacao.py::concluir` | `u/test_consolidacao.py::test_o_veredito_segue_a_regra` (31 combinações), `::test_a_quantidade_nao_entra_na_regra` |
| FR-12449, FR-12450 | `app/catalogo.py::CAPACIDADES`, `app/domain/consolidacao.py::capacidades` | `u/test_catalogo.py::test_a_dependencia_das_capacidades_e_a_tabela_do_contrato`, `u/test_consolidacao.py::test_a_capacidade_olha_so_para_as_verificacoes_de_que_depende`, `i/test_cenarios.py::test_a_falha_do_despacho_compromete_so_a_convocacao` |
| FR-12451 | `app/application/saida.py::legivel` | `i/test_comando_e_saidas.py::test_as_capacidades_vem_com_a_declaracao_de_que_sao_evidencia_tecnica` |
| FR-12452 | `app/application/executar.py::consolidar`, usada pela execução e pela leitura | `i/test_cenarios.py::test_a_leitura_consolidada_e_a_execucao_dao_o_mesmo_veredito` |
| FR-12453 | `app/models.py::ExecucaoDoDiagnostico` | `i/test_execucao.py::test_a_execucao_roda_o_conjunto_consolida_e_grava`, `::test_o_autor_so_existe_quando_uma_pessoa_pediu` |
| FR-12454 | `app/rotinas.py::apagar_diagnosticos_antigos` | `i/test_rotinas_e_limpeza.py::test_a_limpeza_apaga_os_diagnosticos_antigos_e_preserva_os_dois_mais_recentes` |
| FR-12455 | `app/application/leitura.py` | `i/test_execucao.py::test_o_resultado_vencido_vira_nao_verificado_e_o_veredito_e_refeito`, `::test_o_que_nao_se_aplica_nao_vence` |
| FR-12456 | `app/management/commands/diagnosticar_ambiente.py` | `i/test_comando_e_saidas.py::test_o_banco_recem_preparado_e_nao_comprovado`, `::test_o_comando_aceita_a_origem_da_rotina` |
| FR-12457, FR-12460 | `app/application/saida.py::legivel` | `i/test_comando_e_saidas.py::test_a_saida_legivel_segue_a_ordem_do_contrato`, `::test_dentro_do_grupo_a_falha_vem_antes_e_so_ela_traz_o_que_fazer`, `::test_a_saida_diz_de_que_processo_e_a_configuracao` |
| FR-12458 | `app/application/saida.py::estruturada` | `i/test_comando_e_saidas.py::test_a_saida_estruturada_tem_os_campos_do_contrato` |
| FR-12459 | o comando | `i/test_comando_e_saidas.py::test_o_codigo_de_saida_distingue_os_vereditos`, `::test_execucao_impossivel_sai_com_tres_e_nao_mostra_nada_como_operacional`, `::test_um_erro_inesperado_tambem_sai_com_tres` |
| FR-12461, FR-12462 | `app/api.py`, `config/urls.py`; o guardião da raiz em `integration/test_observabilidade.py` admite o endereço | `i/test_comando_e_saidas.py::test_o_endereco_responde_o_veredito_da_ultima_continua`, `::test_a_continua_vencida_responde_nao_comprovado_mesmo_que_o_ultimo_fosse_bom`, `::test_a_consulta_do_monitor_nao_executa_verificacao` |
| FR-12463 | `doc/implantacao-em-producao-ubuntu.md`, §14.4 (`location = /diagnostico`) | leitura do manual; o proxy nunca rodou numa VM — quickstart C, passo 8 |
| FR-12464 | o endereço de monitoramento, e o manual, §17 e §21.1 | `i/test_cenarios.py::test_a_rotina_parada_muda_o_que_o_monitor_le_com_o_correio_fora_do_ar`; em servidor, quickstart D, item 2 |
| FR-12465 a FR-12467 | `implantacao/sbin/`, `implantacao/systemd/`, o manual, `.github/workflows/backend.yml` | `test_scripts_de_implantacao.py`; o `shellcheck` só roda no CI |
| FR-12468 | `implantacao/sbin/ps-gravar-evidencia`, `ps-registrar-restauracao`, `ps-backup`, `ps-verificar` | `i/test_cenarios.py::test_a_evidencia_gravada_pelos_scripts_e_lida_sem_recusa`, `::test_o_script_recusa_evidencia_que_a_aplicacao_recusaria`; `ps-backup` e `ps-verificar` não foram executados |
| FR-12469 | `implantacao/sbin/ps-verificar` | `test_scripts_de_implantacao.py` (sintaxe e referências); o comportamento, só em servidor — quickstart C e D |
| FR-12470 | substituída pela `245`: a rotina deixou de existir | `integration/requerimentos/test_base_de_cep.py::test_nao_sobrou_tabela_nem_comando_nem_temporizador` |
| FR-12471 | `doc/implantacao-em-producao-ubuntu.md`, Apêndice B | leitura do manual |

## Critérios de sucesso

| Critério | Onde é verificado |
|---|---|
| SC-6000 | o comando existe e substitui os dois passos manuais do correio; a medida com uma pessoa é do quickstart C |
| SC-6001 | `i/test_cenarios.py::test_o_cenario_da_auditoria_agora_responde_comprometido`, e o roteiro B em `verificacao.md` |
| SC-6002 | `i/test_isolamento_e_sentinelas.py::test_cem_execucoes_completas_nao_mudam_o_certame_nem_enviam_nada` |
| SC-6003 | `i/test_isolamento_e_sentinelas.py::test_nenhum_segredo_e_nenhum_dado_pessoal_saem_do_diagnostico` |
| SC-6004 | `i/test_cenarios.py::test_a_rotina_parada_muda_o_que_o_monitor_le_com_o_correio_fora_do_ar`; o tempo até o alerta, em servidor, é do quickstart D |
| SC-6005 | `performance/test_diagnostico.py` (dez mil documentos registrados) |
| SC-6006 | `u/test_consolidacao.py` (31 combinações) |
| SC-6007 | `u/test_evidencia.py` |
| SC-6008, SC-6009 | **pendentes, humanos**: quickstart C, num servidor de homologação |

## Casos-limite

| Caso-limite da spec | Onde é verificado |
|---|---|
| Ambiente de desenvolvimento | `i/test_correio.py::test_o_mecanismo_que_nao_entrega_e_nao_configurado`, `i/test_comando_e_saidas.py::test_fora_de_producao_a_saida_avisa_que_o_veredito_nao_vale_como_prontidao` |
| Execução simultânea | `i/test_execucao.py::test_a_segunda_execucao_nao_espera_nem_grava` |
| A própria verificação quebra | `i/test_execucao.py::test_a_verificacao_que_quebra_e_nao_verificada_e_so_diz_a_classe_do_erro` |
| Banco indisponível | `i/test_execucao.py::test_o_banco_fora_do_ar_torna_a_execucao_impossivel`, `i/test_comando_e_saidas.py::test_execucao_impossivel_sai_com_tres_e_nao_mostra_nada_como_operacional`, `::test_com_o_banco_fora_do_ar_o_endereco_responde_sem_quebrar` |
| Resultado vencido | `i/test_execucao.py::test_o_resultado_vencido_vira_nao_verificado_e_o_veredito_e_refeito` |
| Amostra interrompida pelo tempo | `i/test_sondas.py::test_a_amostra_interrompida_pelo_tempo_e_atencao_e_diz_quantos_ficaram` |
| Nenhum documento registrado | `i/test_sondas.py::test_sem_nenhum_documento_a_amostra_nao_se_aplica` |
| Volume declarado ilegível | `i/test_sondas.py::test_o_volume_declarado_que_nao_se_le_e_nao_verificado` |
| Arquivo de versão ausente | `i/test_sondas.py::test_sem_o_arquivo_de_versao_e_nao_verificado` |
| Rotina que falhou | `i/test_sondas.py::test_a_ultima_execucao_com_falha_e_no_minimo_atencao`, `::test_a_rotina_que_so_falha_vira_falha_pela_idade_do_primeiro_registro` |
| Relógio do servidor errado | `i/test_sondas.py::test_a_data_e_hora_compara_aplicacao_e_banco_e_diz_o_que_nao_prova` (a frase diz o limite) |
| Evidência mais nova que o relógio | `u/test_evidencia.py::test_a_evidencia_com_data_futura`, `::test_a_folga_do_relogio_nao_e_futuro` |
| Primeiro dia | `i/test_comando_e_saidas.py::test_o_banco_recem_preparado_e_nao_comprovado` |
