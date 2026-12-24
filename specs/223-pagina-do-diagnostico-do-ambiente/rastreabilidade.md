# Rastreabilidade — 223

Escrita depois da implementação, com o nome real de cada teste. `app/` é
`backend/processo_seletivo/diagnostico/`, e `tela/` é `backend/processo_seletivo/interface/`; os
testes partem de `backend/tests/`. Os apelidos dos arquivos de teste:

| Apelido | Arquivo |
|---|---|
| `aut` | `authorization/test_diagnosticar_ambiente.py` |
| `pag` | `integration/diagnostico/test_pagina_do_diagnostico.py` |
| `ped` | `integration/diagnostico/test_verificacao_pedida.py` |
| `msg` | `integration/diagnostico/test_mensagem_de_teste.py` |
| `his` | `integration/diagnostico/test_historico.py` |
| `rel` | `integration/diagnostico/test_relatorio_do_diagnostico.py` |
| `sen` | `integration/diagnostico/test_sentinelas_da_pagina.py` |
| `prd` | `integration/diagnostico/test_gestos_como_producao.py` |
| `lim` | `integration/diagnostico/test_rotinas_e_limpeza.py` |
| `deg` | `unit/diagnostico/test_degraus.py` |
| `pes` | `unit/diagnostico/test_o_que_pesa.py` |
| `dia` | `unit/interface/test_diagramacao_do_diagnostico.py` |
| `tel` | `interface/test_diagnostico_do_ambiente.py` |
| `nav` | `navegador/test_jornada_do_diagnostico.py` |
| `pon` | `test_diagnostico_e_ponta.py` |
| `sit` | `test_situacoes_de_mensagem.py` |

## Requisitos funcionais

| Requisito | Onde foi feito | Onde é verificado |
|---|---|---|
| FR-12500 | `seguranca/acessos.py`, a lista do Administrador institucional; `app/application/acesso.py::PERMISSAO` | `aut::test_a_grafia_da_permissao_e_a_mesma`, `::test_nenhum_outro_papel_tem_a_permissao`, `::test_a_permissao_nao_conduz_certame`; `seguranca/test_papel_institucional_administra_unidades.py::test_o_papel_institucional_tem_as_duas_permissoes_e_o_rotulo_novo`; `authorization/test_administrar_unidades.py::test_a_permissao_nao_abre_processo_edital_nem_acesso` |
| FR-12501 | `doc/implantacao-em-producao-ubuntu.md`, §17.1 e Apêndice B; quickstart, roteiro D | leitura do manual; **o registro da autorização é gesto humano, antes do deploy** — ver `verificacao.md` |
| FR-12502 | `app/application/acesso.py::exigir_permissao`, chamado por todo caso de uso | `aut::test_cada_caso_de_uso_recusa_sem_a_permissao` (sete casos de uso × todos os papéis) |
| FR-12503 | `app/application/acesso.py::exigir_pessoa`; `tela/diagnostico_do_ambiente.py::_ator` | `aut::test_o_ator_sem_pessoa_nao_pratica_gesto_nenhum`; `tel::test_a_demonstracao_e_recusada_em_cada_rota_e_nao_ve_o_item`, `::test_a_demonstracao_com_a_permissao_ouve_que_a_pagina_e_da_entrada_institucional`, `::test_sem_sessao_cada_rota_pede_a_identificacao` |
| FR-12504 | `tela/navegacao.py::pode_diagnosticar_ambiente` e `SECOES_DE_ACESSO` | `tel::test_a_administradora_ve_o_item_depois_de_assistente_do_edital`, `::test_a_demonstracao_e_recusada_em_cada_rota_e_nao_ve_o_item` |
| FR-12505 | a recusa de `exigir_permissao`, antes de qualquer leitura | `tel::test_o_papel_de_unidade_recebe_a_recusa_das_vizinhas_sem_conteudo`; `pon::test_as_pontas_da_pagina_existem_e_ninguem_as_importa` (nenhuma outra tela importa a página) |
| FR-12506 | `app/application/pagina.py::ler`, que só lê | `pag::test_cem_aberturas_nao_executam_nao_enviam_e_nao_gravam`; `tel::test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado` |
| FR-12507 | `app/application/pagina.py::_veredito`, `::_capacidades`; `app/domain/consolidacao.py::encobertas` | `pag::test_o_veredito_e_as_capacidades_da_pagina_sao_os_do_registro` (sete casos); `pes` (os seis casos) |
| FR-12508 | nenhum campo na página; as evidências são as da `222` | `sen::test_nada_do_que_a_pagina_mostra_envia_ou_registra_traz_sentinela`; `tel::test_a_confirmacao_mostra_a_consequencia_antes_do_botao_e_nao_tem_campo` |
| FR-12509 | `app/application/pagina.py::_identificacao` | `pag::test_a_identificacao_diz_o_ambiente_a_versao_e_quem_originou_a_completa`; `tel::test_a_identificacao_vem_antes_dos_numeros_na_hora_de_brasilia` |
| FR-12510 | `pagina.py::ler` (`fora_de_producao`); o template | `pag::test_fora_de_producao_o_veredito_nao_vale_como_prontidao`; `tel::test_fora_de_producao_a_pagina_diz_que_o_veredito_nao_vale_como_prontidao` |
| FR-12511 | `pagina.py::_identificacao` (`versao_verificada`) | `pag::test_a_versao_nao_verificada_e_dita_e_nao_deduzida`; `tel::test_a_versao_nao_verificada_e_dita` |
| FR-12512 | `pagina.py::_veredito`; `consolidacao.py::encobertas` | `pes::test_no_comprometido_as_criticas_sem_evidencia_vem_depois_das_falhas`; `pag::test_o_comprometido_nomeia_as_falhas_e_depois_as_criticas_sem_evidencia`, `::test_cada_veredito_tem_o_titulo_dele_e_o_que_pesa`; `tel::test_o_veredito_e_a_primeira_coisa_depois_do_titulo_com_o_que_pesa_nomeado`, `::test_os_quatro_vereditos_pelo_nome` |
| FR-12513 | `pagina.py::_contagem`, `::_veredito` (`operacionais`) | `pag::test_o_comprometido_nomeia_as_falhas_e_depois_as_criticas_sem_evidencia`, `::test_nenhuma_verificacao_do_catalogo_e_omitida`; `tel::test_o_veredito_e_a_primeira_coisa_depois_do_titulo_com_o_que_pesa_nomeado` |
| FR-12514 | `pagina.py::_veredito` (`sem_execucao`) | `pag::test_sem_execucao_o_veredito_e_nao_comprovado_e_as_oito_capacidades_aparecem`; `tel::test_sem_execucao_a_pagina_diz_o_que_falta_e_qual_e_o_primeiro_passo` |
| FR-12515, FR-12516 | `pagina.py::_capacidades`, `DECLARACAO_DAS_CAPACIDADES` | `pag::test_sem_execucao_o_veredito_e_nao_comprovado_e_as_oito_capacidades_aparecem`; `tel::test_as_oito_capacidades_vem_antes_do_detalhe_com_a_declaracao`; `dia::test_o_arquivo_diz_o_que_e_e_traz_a_emissao_no_pe_de_cada_pagina` |
| FR-12517 | `pagina.py::_capacidades` (`determinam`); o cartão do template | `pes::test_cada_capacidade_traz_as_verificacoes_que_a_determinam`; `pag::test_o_veredito_e_as_capacidades_da_pagina_sao_os_do_registro`; `tel::test_as_oito_capacidades_vem_antes_do_detalhe_com_a_declaracao` |
| FR-12518 | `pagina.py::_grupos`; `app/application/leitura.py::_nunca_executada` | `pag::test_nenhuma_verificacao_do_catalogo_e_omitida`, `::test_antes_da_primeira_completa_o_que_nunca_rodou_e_nao_verificado_e_pesa`, `::test_dentro_do_grupo_a_ordem_e_a_do_comando`; `tel::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas` |
| FR-12519, FR-12520 | `pagina.py::_linha` | `pag::test_o_que_depende_o_que_fazer_e_quem_responde_so_onde_ha_o_que_fazer`; `tel::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas` |
| FR-12521 | `pagina.py::_linha` (`vencido`) | `pag::test_o_resultado_vencido_e_nao_verificado_com_a_data_do_ultimo`; `tel::test_o_resultado_vencido_aparece_como_nao_verificado_com_a_data_do_ultimo`, `::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas` |
| FR-12522 | `pagina.py::NAO_VERIFICA` | `tel::test_a_infraestrutura_fica_em_secao_propria_com_o_aviso_de_origem`; `pag::test_as_evidencias_da_infraestrutura_ficam_a_parte_com_quem_responde` |
| FR-12523, FR-12524 | `pagina.py::ler` (`infraestrutura`), `AVISO_DE_ORIGEM` | `pag::test_as_evidencias_da_infraestrutura_ficam_a_parte_com_quem_responde`; `tel::test_a_infraestrutura_fica_em_secao_propria_com_o_aviso_de_origem` |
| FR-12525 | `app/application/verificacao_pedida.py::pedir` | `ped::test_a_execucao_e_a_da_222_com_origem_pessoa_e_a_pessoa_como_autora`; `tel::test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado`; `prd::test_os_gestos_cabem_nos_privilegios_da_role_de_producao` |
| FR-12526 | `pagina.py::NOTA_DO_PEDIDO` | `tel::test_a_nota_do_pedido_diz_o_que_a_verificacao_faz_e_quanto_demora` |
| FR-12527 | `verificacao_pedida.py::pedir`, `app/domain/limites.py` | `ped::test_o_pedido_dentro_do_intervalo_nao_executa_e_nao_grava_evento`, `::test_o_intervalo_e_do_sistema_inteiro_e_so_conta_o_pedido_de_pessoa`, `::test_passado_o_intervalo_o_pedido_executa_de_novo`; `tel::test_o_segundo_pedido_dentro_do_intervalo_volta_a_pagina_com_a_hora_do_proximo` |
| FR-12528 | `verificacao_pedida.py::_obter_a_trava`, e a `EmCurso` da `222` | `ped::test_com_outro_pedido_em_curso_nao_executa_nem_espera`, `::test_com_a_rotina_rodando_o_pedido_diz_que_ha_uma_verificacao_em_curso`, `::test_a_trava_do_pedido_e_outra_e_nao_a_da_execucao`; `tel::test_em_curso_e_impossivel_sao_ditos_como_tal` |
| FR-12529 | `verificacao_pedida.py::pedir` (o evento na mesma transação) | `ped::test_a_execucao_e_a_da_222_com_origem_pessoa_e_a_pessoa_como_autora`, `::test_o_pedido_dentro_do_intervalo_nao_executa_e_nao_grava_evento` |
| FR-12530 | `verificacao_pedida.py` (`verificacao_impossivel`); `tela/diagnostico_do_ambiente.py::verificar` | `ped::test_a_execucao_que_nao_pode_rodar_e_dita_como_tal_e_nao_grava`; `tel::test_em_curso_e_impossivel_sao_ditos_como_tal` |
| FR-12531 | os gestos são POST; `pagina.py::resposta_do_gesto` lê o registro | `tel::test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado`, `::test_o_endereco_forjado_nao_faz_a_pagina_anunciar_o_que_nao_houve` |
| FR-12532, FR-12533 | `pagina.py::_degraus`; `app/domain/degraus.py` | `pag::test_os_degraus_um_dois_e_cinco_sao_os_resultados_da_222_e_nao_se_repetem`; `tel::test_os_cinco_degraus_sao_uma_lista_numerada_com_a_frase_antes` |
| FR-12534 | `pagina.py::_degrau_da_222`, `DOS_DEGRAUS` | `pag::test_os_degraus_um_dois_e_cinco_sao_os_resultados_da_222_e_nao_se_repetem` |
| FR-12535 | `app/domain/degraus.py::dos_testes` | `deg` (os nove casos da tabela) |
| FR-12536 | `pagina.py::_degraus` (`fora_do_veredito`) | `pag::test_os_degraus_tres_e_quatro_nao_mudam_o_veredito_e_a_falha_e_dita_junto_dele`; `tel::test_a_falha_do_degrau_de_pessoa_e_dita_junto_do_veredito`, `::test_os_cinco_degraus_sao_uma_lista_numerada_com_a_frase_antes` |
| FR-12537 | `app/application/mensagem_de_teste.py::enviar`, sem parâmetro de endereço | `msg::test_a_mensagem_vai_a_caixa_de_quem_pediu_e_a_mais_ninguem`, `::test_o_endereco_que_chega_na_requisicao_nao_tem_por_onde_entrar`; `tel::test_o_envio_ignora_endereco_que_chegue_na_requisicao_e_anuncia_o_desfecho` |
| FR-12538 | `mensagem_de_teste.py::_recusa_previa` | `msg::test_sem_email_na_entrada_institucional_nao_ha_teste`; `tel::test_as_tres_recusas_da_confirmacao_nao_oferecem_o_botao` |
| FR-12539 | `mensagem_de_teste.py::correio_entrega`; `degraus.py::dos_testes` | `msg::test_onde_o_correio_nao_entrega_o_teste_nao_e_enviado`; `pag::test_onde_o_correio_nao_entrega_o_teste_nao_e_oferecido`; `deg::test_o_correio_que_nao_entrega_deixa_o_terceiro_como_nao_configurado` |
| FR-12540 | `mensagem_de_teste.py::enviar` (a contagem sob trava), `::_proxima` | `msg::test_a_quarta_da_hora_e_recusada_e_diz_quando_a_proxima_pode_sair`, `::test_o_que_saiu_ha_mais_de_uma_hora_nao_conta`, `::test_duas_confirmacoes_simultaneas_nao_furam_o_limite`, `::test_a_tentativa_e_gravada_antes_do_envio_como_nao_aceita` |
| FR-12541 | `mensagem_de_teste.py::conferir`; `tela/templates/interface/diagnostico_do_ambiente_mensagem.html` | `tel::test_a_confirmacao_mostra_a_consequencia_antes_do_botao_e_nao_tem_campo` |
| FR-12542 | `mensagem_de_teste.py::_despachar` | `msg::test_a_mensagem_vai_a_caixa_de_quem_pediu_e_a_mais_ninguem`, `::test_o_tempo_limite_do_envio_e_o_do_teste_e_nao_o_dos_avisos` |
| FR-12543 | `mensagem_de_teste.py::assunto`, `::corpo` | `msg::test_o_texto_identifica_o_teste_e_nao_traz_link_nem_resultado`, `::test_o_endereco_publico_que_nao_e_nome_de_servidor_nao_vai_ao_assunto` |
| FR-12544 | `mensagem_de_teste.py::_classe_da_recusa`; `app/models.py::MensagemDeTeste` | `msg::test_a_recusa_do_servidor_e_guardada_pela_classe`, `::test_a_porta_fechada_e_o_tempo_esgotado_tem_classe_propria`; `tel::test_a_mensagem_nao_aceita_e_anunciada_com_a_classe_da_recusa` |
| FR-12545 | `mensagem_de_teste.py::enviar` (o evento) | `msg::test_cada_mensagem_grava_um_evento_na_trilha_aceita_ou_nao` |
| FR-12546 | `degraus.py::vale`; `limites.py::VALIDADE_DO_TESTE` | `deg::test_o_teste_vencido_por_um_segundo_volta_a_nao_verificado_com_a_data`; `msg::test_so_de_mensagem_aceita_e_so_enquanto_o_teste_vale` |
| FR-12547 | `mensagem_de_teste.py::informar_recebimento` | `msg::test_so_quem_pediu_informa`, `::test_so_de_mensagem_aceita_e_so_enquanto_o_teste_vale`, `::test_valor_fora_dos_tres_e_recusado_sem_gravar`, `::test_a_mensagem_que_nao_existe_e_404`, `::test_quem_perdeu_o_papel_nao_informa`; `tel::test_as_tres_respostas_do_recebimento_so_para_quem_pediu`, `::test_as_recusas_do_recebimento` |
| FR-12548 | `mensagem_de_teste.py::informar_recebimento` (o evento a cada registro) | `msg::test_quem_pediu_informa_o_recebimento_e_pode_informar_de_novo`; `tel::test_quem_pediu_informa_o_recebimento_e_a_pagina_anuncia` |
| FR-12549 | `degraus.py::LIMITE_DO_TERCEIRO`, `::LIMITE_DO_QUARTO` | `pag::test_as_respostas_do_recebimento_sao_so_de_quem_pediu`; `tel::test_os_cinco_degraus_sao_uma_lista_numerada_com_a_frase_antes` |
| FR-12550 | `app/models.py::MensagemDeTeste`, sem coluna de endereço | `msg::test_o_texto_identifica_o_teste_e_nao_traz_link_nem_resultado` (os campos do modelo); `sen` |
| FR-12551 | `tela/diagnostico_do_ambiente.py::baixar_relatorio`; `tela/diagnostico_do_ambiente_pdf.py` | `rel::test_gerar_nao_executa_e_o_arquivo_e_pdfa_com_a_emissao_no_pe`; `tel::test_o_relatorio_e_baixado_por_envio_como_anexo`; `nav::test_do_item_na_barra_ao_relatorio_baixado` |
| FR-12552 | `diagnostico_do_ambiente_pdf.py::documento` | `dia::test_os_blocos_vem_na_ordem_do_contrato`, `::test_a_tabela_de_verificacoes_traz_a_criticidade_e_o_nivel_de_evidencia`; `rel::test_o_relatorio_diz_o_mesmo_que_a_pagina_verificacao_por_verificacao` |
| FR-12553 | `app/application/relatorio.py::quem_gerou`; `diagnostico_do_ambiente_pdf.py::_origem_da_completa` | `dia::test_so_quem_gerou_e_nomeado`; `rel::test_quem_pediu_a_verificacao_consta_como_pessoa_e_so_quem_gerou_e_nomeado`, `::test_quem_nao_tem_nome_nao_aparece_pelo_email`; `sen` |
| FR-12554 | `relatorio.py::emitir`, que chama `pagina.ler` | `rel::test_gerar_nao_executa_e_o_arquivo_e_pdfa_com_a_emissao_no_pe`, `::test_o_resultado_vencido_consta_como_nao_verificado`, `::test_no_primeiro_dia_o_relatorio_sai_e_diz_que_nada_foi_verificado` |
| FR-12555 | `relatorio.py::emitir` (o evento com o resumo) | `rel::test_a_trilha_guarda_o_resumo_dos_bytes_entregues_e_o_arquivo_nao_e_guardado`, `::test_pedir_de_novo_e_outra_emissao` |
| FR-12556 | `tela/diagramacao.py` (PDF/A, nível A); `tests/pdfa/exemplares.py::diagnostico_do_ambiente` | `dia::test_a_mesma_leitura_com_a_mesma_emissao_da_os_mesmos_bytes`, `::test_o_caractere_sem_grafia_nao_impede_o_relatorio`, `::test_o_exemplar_do_lote_tem_as_seis_situacoes_os_quatro_estados_e_os_cinco_degraus`; `unit/publicacoes/test_conformidade_pdfa.py` (o exemplar em cada caso parametrizado, e `::test_sao_os_dezessete_tipos_da_fr_8150`). **O veraPDF só confere no CI** |
| FR-12557 | `app/application/historico.py::ler` | `his::test_a_continua_so_entra_quando_o_veredito_muda`, `::test_o_envio_e_o_recebimento_sao_fatos_separados`, `::test_sao_os_vinte_mais_recentes_e_nada_alem_de_noventa_dias`, `::test_as_quatro_especies_se_misturam_na_ordem_do_tempo` |
| FR-12558 | `historico.py::quem_originou` | `his::test_a_verificacao_completa_diz_quem_a_originou`; `tel::test_o_historico_diz_quando_o_que_quem_e_o_resultado` |
| FR-12559 | o bloco do histórico no template, sem formulário | `tel::test_o_historico_diz_quando_o_que_quem_e_o_resultado`; `his::test_o_historico_nao_le_os_resultados_das_execucoes` |
| FR-12560 | `app/rotinas.py::apagar_mensagens_de_teste_antigas`; `seguranca/management/commands/limpar_registros_expirados.py` | `lim::test_a_limpeza_apaga_as_mensagens_de_teste_antigas_e_deixa_a_trilha`, `::test_a_limpeza_roda_as_cinco_partes_e_registra`; `prd` |
| FR-12561 | `mensagem_de_teste.py::REVISAO_DA_FR_084_PELA_223`; `specs/010-area-do-candidato/spec.md`, a `FR-084` | `sit::test_nenhum_modulo_envia_fora_das_situacoes_declaradas`, `::test_sao_doze_situacoes_no_codigo`, `::test_a_revisao_da_223_esta_na_norma_escrita` |
| FR-12562 | os casos de uso só gravam execução, mensagem de teste e trilha | `ped::test_a_verificacao_pedida_nao_toca_o_certame_nem_envia_mensagem`; `pag::test_cem_aberturas_nao_executam_nao_enviam_e_nao_gravam`; `msg::test_a_mensagem_vai_a_caixa_de_quem_pediu_e_a_mais_ninguem`; `pon::test_nenhuma_verificacao_importa_o_modulo_que_envia` |
| FR-12563 | `app/domain/erro.py::sem_mensagem` no log do envio; evidências sem segredo | `sen` (ambiente bom e quebrado); `msg::test_a_recusa_do_servidor_e_guardada_pela_classe` |

## Diretrizes de interface

| Diretriz | Onde é verificada |
|---|---|
| UX-3800 | `tel::test_o_veredito_e_a_primeira_coisa_depois_do_titulo_com_o_que_pesa_nomeado` |
| UX-3801 | `tel::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas`; a folha `tela/static/interface/telas/diagnostico-do-ambiente.css` (neutros para "não verificado" e "não se aplica") |
| UX-3802 | `tel::test_as_oito_capacidades_vem_antes_do_detalhe_com_a_declaracao`; `nav::test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados` (um cartão por linha) |
| UX-3803, UX-3804 | `tel::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas` (a marca "crítica" e o comando como código) |
| UX-3805 | `tel::test_a_infraestrutura_fica_em_secao_propria_com_o_aviso_de_origem` |
| UX-3806 | `tel::test_os_cinco_degraus_sao_uma_lista_numerada_com_a_frase_antes` |
| UX-3807 | `tel::test_a_confirmacao_mostra_a_consequencia_antes_do_botao_e_nao_tem_campo` |
| UX-3808 | `tel::test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado`, `::test_o_segundo_pedido_dentro_do_intervalo_volta_a_pagina_com_a_hora_do_proximo`, `::test_a_mensagem_nao_aceita_e_anunciada_com_a_classe_da_recusa`, `::test_quem_pediu_informa_o_recebimento_e_a_pagina_anuncia` |
| UX-3809 | `tel::test_a_nota_do_pedido_diz_o_que_a_verificacao_faz_e_quanto_demora`; `ped::test_com_outro_pedido_em_curso_nao_executa_nem_espera` |
| UX-3810 | `nav::test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados` |
| UX-3811 | `tel::test_nada_de_estilo_nem_script_embutido_e_a_folha_e_a_da_tela`; `nav` (nenhuma violação da política de conteúdo no console) |
| UX-3812 | `tel::test_a_identificacao_vem_antes_dos_numeros_na_hora_de_brasilia`; `tel::test_o_resultado_vencido_aparece_como_nao_verificado_com_a_data_do_ultimo` |
| UX-3813 | `tel::test_sem_execucao_a_pagina_diz_o_que_falta_e_qual_e_o_primeiro_passo`; `his::test_sem_nada_o_historico_e_vazio` |
| UX-3814 | `tel::test_o_detalhe_traz_os_grupos_na_ordem_do_comando_com_as_seis_situacoes_escritas`, `::test_o_historico_diz_quando_o_que_quem_e_o_resultado`; `nav::test_do_item_na_barra_ao_relatorio_baixado` (o gesto principal pelo teclado) |

## Critérios de sucesso

| Critério | Onde é verificado |
|---|---|
| SC-6100 | **não verificado**: é o roteiro C do quickstart, em homologação, com quem exerce o papel |
| SC-6101 | `pag::test_cem_aberturas_nao_executam_nao_enviam_e_nao_gravam` |
| SC-6102 | `pag::test_o_veredito_e_as_capacidades_da_pagina_sao_os_do_registro` |
| SC-6103 | `sen::test_nada_do_que_a_pagina_mostra_envia_ou_registra_traz_sentinela` (ambiente bom e quebrado) |
| SC-6104 | `msg::test_a_mensagem_vai_a_caixa_de_quem_pediu_e_a_mais_ninguem`; `tel::test_o_envio_ignora_endereco_que_chegue_na_requisicao_e_anuncia_o_desfecho` |
| SC-6105 | `aut::test_cada_caso_de_uso_recusa_sem_a_permissao`; `tel::test_o_papel_de_unidade_recebe_a_recusa_das_vizinhas_sem_conteudo` |
| SC-6106 | `rel::test_o_relatorio_diz_o_mesmo_que_a_pagina_verificacao_por_verificacao`; a conferência de PDF/A pelo veraPDF é do CI |
| SC-6107 | `nav::test_do_item_na_barra_ao_relatorio_baixado`, `::test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados` |
| SC-6108 | `ped::test_a_verificacao_pedida_nao_toca_o_certame_nem_envia_mensagem`; a parte medida com pessoa é do roteiro C |
| SC-6109 | `ped::test_a_execucao_e_a_da_222_com_origem_pessoa_e_a_pessoa_como_autora`; `msg::test_cada_mensagem_grava_um_evento_na_trilha_aceita_ou_nao`, `::test_quem_pediu_informa_o_recebimento_e_pode_informar_de_novo`; `rel::test_a_trilha_guarda_o_resumo_dos_bytes_entregues_e_o_arquivo_nao_e_guardado` |
| SC-6110 | `msg::test_a_quarta_da_hora_e_recusada_e_diz_quando_a_proxima_pode_sair`, `::test_duas_confirmacoes_simultaneas_nao_furam_o_limite`; `tel::test_as_tres_recusas_da_confirmacao_nao_oferecem_o_botao` |

## Casos-limite da spec

| Caso-limite | Onde é verificado |
|---|---|
| Nenhuma execução registrada | `pag::test_sem_execucao_o_veredito_e_nao_comprovado_e_as_oito_capacidades_aparecem`; `tel::test_sem_execucao_a_pagina_diz_o_que_falta_e_qual_e_o_primeiro_passo` |
| A verificação contínua parou | `tel::test_o_resultado_vencido_aparece_como_nao_verificado_com_a_data_do_ultimo` |
| Ambiente que não é de produção | `tel::test_fora_de_producao_a_pagina_diz_que_o_veredito_nao_vale_como_prontidao` |
| A pessoa não tem e-mail na entrada institucional | `msg::test_sem_email_na_entrada_institucional_nao_ha_teste`; `tel::test_as_tres_recusas_da_confirmacao_nao_oferecem_o_botao` |
| O correio do ambiente não entrega mensagem | `deg::test_o_correio_que_nao_entrega_deixa_o_terceiro_como_nao_configurado`; `msg::test_onde_o_correio_nao_entrega_o_teste_nao_e_enviado` |
| A mensagem demora a chegar | `msg::test_so_de_mensagem_aceita_e_so_enquanto_o_teste_vale` |
| Quem pediu a mensagem perdeu o papel | `msg::test_quem_perdeu_o_papel_nao_informa` |
| Duas pessoas pedem a verificação ao mesmo tempo | `ped::test_com_outro_pedido_em_curso_nao_executa_nem_espera`, `::test_o_intervalo_e_do_sistema_inteiro_e_so_conta_o_pedido_de_pessoa` |
| A execução pedida não conseguiu rodar | `ped::test_a_execucao_que_nao_pode_rodar_e_dita_como_tal_e_nao_grava`; `tel::test_em_curso_e_impossivel_sao_ditos_como_tal` |
| O relatório no primeiro dia | `rel::test_no_primeiro_dia_o_relatorio_sai_e_diz_que_nada_foi_verificado`; `dia::test_sem_execucao_o_relatorio_sai_e_diz_que_nada_foi_verificado` |
| Recarregar depois de um gesto | `tel::test_a_verificacao_so_acontece_por_gesto_e_o_resultado_novo_e_anunciado` |
| A 375 px | `nav::test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados` |
| Texto longo de evidência | `nav::test_a_375_px_a_pagina_nao_rola_na_horizontal_em_cinco_estados` (a evidência sem espaço para quebrar) |
| A leitura muda entre a tela e o relatório | `rel::test_o_resultado_vencido_consta_como_nao_verificado` (o relatório é do instante em que é gerado) |
| Sessão expirada no meio | `tel::test_sem_sessao_cada_rota_pede_a_identificacao` |
