# Rastreabilidade — Comunicados do Edital

Cada requisito, com o código que o cumpre e o teste que o prende. Os caminhos são relativos a
`backend/`, e `processo_seletivo/` fica implícito no código. Abreviações dos testes:

- **est**: `tests/unit/comunicados/test_estado.py`
- **txt**: `tests/unit/comunicados/test_texto.py`
- **cpf**: `tests/unit/comunicados/test_cpf.py`
- **doc**: `tests/unit/comunicados/test_documento.py`
- **lnk**: `tests/unit/publicacoes/test_links_sem_navegacao.py`
- **pub**: `tests/integration/comunicados/test_publicar.py`
- **se**: `tests/integration/comunicados/test_sem_efeito.py`
- **conc**: `tests/integration/comunicados/test_concorrencia.py`
- **ao**: `tests/integration/comunicados/test_append_only.py`
- **enc**: `tests/integration/comunicados/test_processo_encerrado.py`
- **nv**: `tests/integration/comunicados/test_nao_viaja.py`
- **ges**: `tests/interface/test_comunicados_gestao.py`
- **perm**: `tests/interface/test_comunicados_permissoes.py`
- **hist**: `tests/interface/test_historico_do_comunicado.py`
- **por**: `tests/portal/test_comunicados_publicos.py`
- **dep**: `tests/test_dependencia_do_comunicado.py`
- **voc**: `tests/test_vocabulario_do_comunicado.py`
- **pap**: `tests/authorization/test_papel_do_comunicado.py`
- **nav**: `tests/navegador/test_jornada_do_comunicado.py`
- **pdfa**: `tests/unit/publicacoes/test_conformidade_pdfa.py` e o job `pdfa` do CI

## Requisitos funcionais

| Requisito | Onde | Teste |
|---|---|---|
| FR-9400 | `comunicados/models.py` (`Comunicado`); `comunicados/domain/nomes.py` | pub `test_publicar_grava_o_ato…` |
| FR-9401 | nenhum leitor de regra (`dep`); `comunicados/application/publicar.py` não toca estado | pub `test_publicar_e_tornar_sem_efeito_nao_mudam_estado_nenhum`; por `test_o_cabecalho_e_o_cronograma_nao_mudam` |
| FR-9402 | a lista permitida de leitores | dep |
| FR-9403 | `publicar.py` (nenhum aviso) | pub `test_nenhum_aviso_nem_mensagem_na_fila` |
| FR-9404 | a orientação (`comunicado_rascunho.html`), a declaração (`nomes.DECLARACAO`) e a transparência (relatório e Histórico) | ges `test_a_jornada_da_pagina_unica`; hist |
| FR-9405 | `models.py` sem campo de Perfil, curso nem polo | ao (o modelo); revisão do esquema |
| FR-9410 | `comunicados/application/comando.py` (`base_do_comunicado`) | perm `test_so_elabora`, `test_so_publica`; se `test_quem_so_elabora_nao_torna_sem_efeito_sozinho` |
| FR-9411 | `interface/identidade.py` (`PAPEIS`); a presidência pelo vínculo em `comando.py` | pap; perm `test_o_gestor_nao_elabora_nem_publica`, `test_a_presidencia_tem_as_duas_pelo_vinculo` |
| FR-9412 | `comando.py` (`LER`); `comunicados.html` | ges `test_a_pagina_dos_comunicados_lista_rascunhos_e_publicados` |
| FR-9413 | `comunicado_rascunho.html` (variações por permissão) | perm `test_so_elabora`, `test_so_publica` |
| FR-9414 | `comando.py` (`nao_encontrado`, `exigir_base`); o inventário da `033` | perm `test_fora_do_escopo_tudo_e_404`; `tests/test_gramatica_das_portas.py` |
| FR-9415 | `comunicado_rascunho.html` (orientação e caminhos recolhidos) | ges `test_a_jornada_da_pagina_unica`; voc `test_a_orientacao_diz_que_o_gps_nao_tem_suspensao`, `test_nenhum_botao_nem_link_de_suspensao` |
| FR-9416 | `portal/urls.py` (número inteiro); `leitura.publico` | por `test_numero_inexistente_e_rascunho_sao_404` |
| FR-9417 | `RascunhoDeComunicado` sem número | ges `test_a_pagina_dos_comunicados…`; conc |
| FR-9418 | `comunicados/domain/texto.py` (`problemas`) | txt `test_limites_e_vazio`, `test_os_limites_valem_sem_os_espacos_das_pontas`; pub `test_titulo_vazio_recusa_na_publicacao` |
| FR-9419 | `texto.py` (`blocos`, `segmentos`) | txt `test_linha_em_branco_separa_paragrafos…`, `test_marcacao_escrita_sai_como_texto` |
| FR-9420 | `rascunhos.py` (`descartar_rascunho`) | ges `test_no_edital_cancelado_so_o_descarte` |
| FR-9421 | `comunicados/templatetags/texto_do_comunicado.py` | txt `test_outro_esquema_nao_e_endereco`; por `test_a_pagina_do_comunicado_tem_os_blocos_e_os_links_seguros` |
| FR-9422 | `publicacoes/infrastructure/pdf.py` (`com_links`); `documento.py` (`enderecos_sem_link`) | lnk; doc `test_os_links_sao_os_enderecos…`, `test_os_enderecos_sem_link…` |
| FR-9423 | `documento.py` (`_item`); o filtro de blocos | doc `test_os_itens_tem_o_marcador`; por (lista) |
| FR-9424 | `comunicados/infrastructure/documento.py` | doc; pdfa |
| FR-9425 | `publicar.py` (`contexto_do_ato`, colunas congeladas) | pub `test_publicar_grava_o_ato…`, `test_autoridade_inabilitada_recusa_nomeando` |
| FR-9426 | "Autoridade responsável" no documento e nas telas | doc `test_tem_a_frase_do_carater_informativo_e_nao_fala_de_assinatura`; voc |
| FR-9427 | `nomes.CARATER_INFORMATIVO` | doc; voc `test_a_frase_do_carater_informativo_e_a_da_spec` |
| FR-9428 | `publicar.py` (declaração); `Comunicado.declaracao` | pub `test_declaracao_ausente`; ges `test_o_detalhe_mostra_a_declaracao…` |
| FR-9429 | `publicar.previa`; `render_comunicado_pdf(previa=True)` | doc `test_a_previa_tem_a_marca…`; ges `test_a_previa_em_pdf_nao_vai_ao_cache` |
| FR-9430 | o quadro das consequências em `comunicado_rascunho.html` | ges `test_a_jornada_da_pagina_unica`; nav |
| FR-9431 | `comunicados/domain/estado.py` | est; pub `test_publicar_com_edital_encerrado_e_processo_ativo` |
| FR-9432 | `estado.py` (a exceção da G-1); `Comunicado.processo_encerrado` | est; enc |
| FR-9433 | `estado.py`; `bloco_do_centro` | est; pub `test_edital_cancelado_recusa`; ges `test_no_edital_cancelado_so_o_descarte` |
| FR-9434 | `comando.py` (transação e trava do Processo) | conc |
| FR-9435 | `models.py` (`save`/`delete`); gatilho da `0001`; `seguranca/papeis.py` | ao; `tests/test_database_permissions.py` |
| FR-9436 | `publicar.proximo_numero`; `uq_comunicado_numero` | pub `test_os_numeros_seguem_por_edital`; ao `test_o_numero_e_unico_por_edital`; conc |
| FR-9440 | `rascunhos.preparar_substituto`; `publicar.publicar_sem_efeito`; `exigir_motivo` | se `test_motivo_fora_de_dez_a_mil` |
| FR-9441 | `preparar_substituto`; `publicar` com alvo | se `test_o_substituto_so_marca_na_publicacao` |
| FR-9442 | `previa_do_sem_efeito`, `publicar_sem_efeito` (sem rascunho) | se `test_o_so_sem_efeito_tem_o_texto_gerado`, `test_quem_so_publica_torna_sem_efeito_sem_rascunho` |
| FR-9443 | `documento.py` (`frase_do_substituto`) | doc `test_o_substituto_diz_o_que_torna_sem_efeito…`; se `test_o_documento_do_substituto…` |
| FR-9444 | `comunicados/domain/situacao.py`; a junção de `leitura.py` | se `test_os_bytes_e_o_resumo_do_alvo_nao_mudam` |
| FR-9445 | `uq_comunicado_torna_sem_efeito`; a FK composta da `0001` | se `test_o_sem_efeito_e_unico`; ao `test_a_fk_composta_recusa_alvo_de_outro_edital` |
| FR-9446 | `rascunhos.exigir_alvo_valido` | se `test_o_so_sem_efeito_nao_pode_ser_alvo`, `test_o_substituto_tornado_sem_efeito_nao_restabelece` |
| FR-9447 | `_documentos_do_edital.html`; `comunicados.html`; o bloco do Centro | por `test_o_sem_efeito_fica_no_mesmo_lugar_com_a_marca`; nav |
| FR-9448 | `portal/comunicado.html` (a marca antes do texto) | por `test_o_sem_efeito_fica_no_mesmo_lugar…` |
| FR-9449 | o sem efeito passa por `comando_de_comunicado` e `_publicar` | se; enc `test_publicar_e_tornar_sem_efeito_com_o_processo_encerrado` |
| FR-9450 | `proximo_numero` sob a trava; a constraint | conc `test_publicacoes_concorrentes_nunca_repetem_numero` |
| FR-9451 | `comando.py` (`reserve`) | pub `test_a_repeticao_pela_chave_devolve_o_mesmo`; conc `test_a_mesma_confirmacao_duas_vezes_grava_um` |
| FR-9452 | `publicar.assinatura_da_previa` | pub `test_previa_desatualizada_pelo_texto`, `…_pelo_numero`, `…_pela_data`; ges `test_texto_mudado_sem_script…` |
| FR-9453 | `rascunhos.gravar_rascunho` (revisão) | conc `test_gravacao_concorrente_do_rascunho…` |
| FR-9454 | `texto.problemas` (`grafia.sem_grafia`); `estrito=True` | txt `test_caractere_sem_grafia…`; pub `test_caractere_sem_grafia_recusa_nomeando` |
| FR-9455 | `publicar._publicar` (composição antes da gravação) | pub `test_falha_de_composicao_nao_grava_nem_audita` |
| FR-9456 | `publicar._recusa_da_autoridade`; `_escolha_da_autoridade.html` | pub `test_autoridade_inabilitada_recusa_nomeando` |
| FR-9457 | `estado.so_descarte`; `comando(so_descarte=True)` | ges `test_no_edital_cancelado_so_o_descarte` |
| FR-9458 | `exigir_alvo_valido`; `rascunhos.desligar_do_alvo` | se `test_rascunho_orfao_e_recusado_e_pode_ser_desligado` |
| FR-9459 | o rascunho fora de `pending_editais` | pub `test_encerrar_o_edital_e_o_processo_com_rascunho_aberto…`, `test_cancelar_o_edital_com_rascunho_aberto…` |
| FR-9460 | a orientação de dados pessoais em `comunicado_rascunho.html` | ges `test_a_jornada_da_pagina_unica` |
| FR-9461 | `texto.cpfs` | cpf `test_mil_validos_sao_todos_apontados`, `test_mil_com_digito_errado…`, `test_nao_aponta_o_que_nao_e_cpf` |
| FR-9462 | `texto.problemas` (`comunicado_com_cpf`, mascarado) | cpf `test_o_aviso_nunca_contem_o_numero_inteiro` |
| FR-9463 | a nota da detecção complementar em `comunicado_rascunho.html` | ges (avisos) |
| FR-9464 | `publicar._publicar` e `rascunhos` (trilha sem texto) | pub `test_a_trilha_grava_o_resumo_e_nunca_o_texto`; hist |
| FR-9465 | `leitura.ComunicadoPublico` (sem `publicado_por`) | por `test_nem_a_lista_nem_a_pagina_mostram_quem_publicou` |
| FR-9466 | `leitura.do_centro`; `_comunicados_no_centro.html` | ges `test_o_cartao_mostra_tres_e_o_total` |
| FR-9467 | `comunicados.html` | ges `test_a_pagina_dos_comunicados…`, `test_o_estado_vazio_diz_para_que_serve` |
| FR-9468 | `comunicado_detalhe.html` | ges `test_o_detalhe_mostra_a_declaracao…` |
| FR-9469 | `relatorio_do_edital.py` (`_documentos_dos_comunicados`); `relatorio_pdf.py`; os rótulos em `views.py` e `relatorio_trilha.py`; `auditoria/selectors.py` | hist |
| FR-9470 | `portal/views.py` (`selecao`); `selecao.html` | por `test_a_secao_aparece_com_um_unico_ato_normativo…`, `test_a_lista_vai_do_mais_novo_ao_mais_antigo` |
| FR-9471 | `portal/views.py` (`comunicado`, `comunicado_em_pdf`) | por `test_a_pagina_do_comunicado…`, `test_o_pdf_sao_os_bytes_gravados_com_etag` |
| FR-9472 | nenhum sinal fora de "Edital e documentos" | por `test_o_cabecalho_e_o_cronograma_nao_mudam` |
| FR-9473 | estrutural: o comunicado fora do conteúdo da versão | nv |
| FR-9474 | `duvidas` não importa os comunicados | `tests/unit/duvidas/test_importacoes.py::test_o_assistente_nao_le_os_comunicados`; dep |
| FR-9475 | `rascunhos.py` e `publicar.py` (`auditar`) | pub `test_a_trilha_grava…`; hist |
| FR-9476 | `tests/pdfa/exemplares.py` (`comunicado`); a emenda à FR-8150 da `178` | pdfa `test_sao_os_quinze_tipos_da_fr_8150`, `EXERCITA` |
| FR-9477 | `seguranca/papeis.py`; `AGENTS.md` (87) | `tests/seguranca/test_homologacao_preservada.py` |
| FR-9478 | a nota das Novidades entra com a liberação, e não agora | `doc/liberacao-dos-comunicados-2026-12-16.md` (registro) |
| FR-9479 | `leitura.publicos_do_edital` sem filtro de estado | por `test_a_pagina_continua_com_o_edital_cancelado` |
| FR-9480 | `doc/liberacao-dos-comunicados-2026-12-16.md` | registro, sem teste |
| FR-9481 | `config/settings/base.py` e `production.py`; `comando.habilitado` | `tests/test_configuracao_producao.py::test_os_comunicados_do_edital_vem_desligados_em_producao`; perm `test_com_a_chave_desligada…` |

## Critérios de sucesso

| Critério | Como se prova |
|---|---|
| SC-3200 | nav `test_publicar_ler_e_tornar_sem_efeito`; a demonstração pela interface |
| SC-3201 | o cronômetro do cenário 1 na auditoria de UI (`auditoria-de-ui.md`) |
| SC-3202 | est; pub `test_publicar_e_tornar_sem_efeito_nao_mudam_estado_nenhum` |
| SC-3203 | conc (100 pares de cada) |
| SC-3204 | se `test_os_bytes_e_o_resumo_do_alvo_nao_mudam`; por `test_o_sem_efeito_fica_no_mesmo_lugar…`; ao |
| SC-3205 | cpf |
| SC-3206 | pdfa; lnk; o veraPDF no CI |
| SC-3207 | nv |
| SC-3208 | dep |
| SC-3209 | voc; `tests/interface/test_acessibilidade.py`; `tests/interface/test_folha_estatica.py`; nav (375 px, CSP) |
| SC-3210 | perm |

## Diretrizes de interface

| Diretriz | Onde | Teste |
|---|---|---|
| UX-1200 | `_comunicados_no_centro.html`; a trilha de `comunicados.html` | ges `test_a_jornada…`, `test_o_cartao…` |
| UX-1201 | a orientação de quatro linhas e o `<details>` | ges `test_a_jornada_da_pagina_unica` |
| UX-1202 | o subtítulo da elaboração | auditoria de UI |
| UX-1203 | as variações por permissão | perm `test_so_elabora`, `test_so_publica` |
| UX-1204 | `comunicados.js` (contador em região viva educada) | nav; auditoria de UI |
| UX-1205 | "Sem efeito" em texto; os que valem sem marca | voc; por |
| UX-1206 | a página única; o botão que desabilita | nav; ges `test_texto_mudado_sem_script…` |
| UX-1207 | `comunicado_sem_efeito.html` (o motivo primeiro) | nav; se |
| UX-1208 | `telas/comunicados.css` (uma coluna, botões empilhados) | auditoria de UI |
| UX-1209 | `portal/comunicado.html`; `portal.css` | por; nav (375 px) |
| UX-1210 | a lista de avisos com campo e linha | txt; cpf; ges |
| UX-1211 | "Comunicados do Edital" ao lado de "Avisos aos candidatos", com o canal | auditoria de UI |
