# Rastreabilidade — Suspensão e retomada das inscrições

Cada requisito, com o código que o cumpre e o teste que o prende. Os caminhos são relativos a
`backend/`, e `processo_seletivo/` fica implícito no código. Abreviações:

- **atos**: `inscricoes/application/suspensao_atos.py` · **leit**: `inscricoes/application/suspensao.py`
- **reg**: `inscricoes/domain/periodo.py` (a régua) · **doc**: `inscricoes/infrastructure/documento_da_suspensao.py`
- **per**: `tests/unit/inscricoes/test_periodo_suspenso.py`
- **tdoc**: `tests/unit/inscricoes/test_documento_da_suspensao.py`
- **sup**: `tests/unit/inscricoes/test_superficies_da_suspensao.py`
- **ao**: `tests/integration/suspensao/test_append_only.py`
- **susp**: `tests/integration/suspensao/test_suspender.py`
- **ret**: `tests/integration/suspensao/test_retomar.py`
- **av**: `tests/integration/suspensao/test_avisos.py`
- **conc**: `tests/integration/suspensao/test_concorrencia.py`
- **conj**: `tests/integration/suspensao/test_conjunto_e_encerramento.py`
- **long**: `tests/integration/suspensao/test_casos_longos.py`
- **efe**: `tests/integration/suspensao/test_efeito_restrito.py`
- **ges**: `tests/interface/test_suspensao_gestao.py`
- **pub**: `tests/portal/test_suspensao_publica.py`
- **cand**: `tests/portal/test_suspensao_candidato.py`
- **pap**: `tests/authorization/test_papel_da_suspensao.py`
- **voc**: `tests/test_vocabulario_da_suspensao.py`
- **exa**: `tests/test_exaustividade_do_periodo.py`
- **nav**: `tests/navegador/test_jornada_da_suspensao.py`
- **pdfa**: `tests/unit/publicacoes/test_conformidade_pdfa.py` e o job `pdfa` do CI

## Requisitos funcionais

| Requisito | Onde | Teste |
|---|---|---|
| FR-9600 | `inscricoes/models.py` (`SuspensaoDasInscricoes`); atos `suspender` | susp `test_o_ato_grava_o_que_o_modelo_de_dados_diz` |
| FR-9601 | reg (`suspensao.desde > agora` não vale) | per `test_antes_do_instante_do_ato_a_suspensao_nao_vale` |
| FR-9602 | gatilho `suspensao_aberta_unica` (`inscricoes/migrations/0011_suspensao.py`); atos | ao `test_o_banco_recusa_a_segunda_suspensao_aberta`; susp `test_a_segunda_suspensao_aberta_e_recusada` |
| FR-9603 | atos `problemas_do_motivo`; CHECK do motivo | susp `test_o_motivo_e_conferido`; ao `test_o_motivo_curto_e_recusado_pelo_banco` |
| FR-9604 | atos `motivo_para_nao_suspender` | susp `test_sem_periodo_designado_nao_ha_o_que_suspender`; long `test_suspender_antes_da_abertura` |
| FR-9605 | atos `previa_da_suspensao` (alcance); `suspensao_das_inscricoes.html` | ges `test_a_jornada_da_pagina_unica` |
| FR-9610 | `RetomadaDasInscricoes` (`OneToOne`); atos `retomar` | ret `test_a_retomada_fecha_a_suspensao_e_devolve_o_periodo_publicado`; ao `test_o_banco_recusa_a_segunda_retomada_da_mesma_suspensao` |
| FR-9611 | reg (a régua lê a versão vigente) | ret `test_a_retomada_fecha_a_suspensao_e_devolve_o_periodo_publicado`; per `test_retomada_antes_do_inicio_devolve_futuro` |
| FR-9612 | atos `motivo_para_nao_retomar` (`termino_publicado_passou`); o link para retificar | long `test_com_o_termino_passado_a_retomada_recusa_e_manda_retificar` |
| FR-9613 | atos `retificacao_citada` (a Retificação que fixou o período, e não a última); doc `frases_da_retomada` | long `test_a_retificacao_que_estende_volta_a_suspenso_e_a_retomada_a_cita`, `test_a_retomada_cita_a_retificacao_que_fixou_o_periodo_e_nao_a_ultima`; tdoc `test_a_retomada_diz_o_termino_e_a_retificacao_quando_houve` |
| FR-9614 | atos `previa_da_retomada` (o mesmo `problemas_do_motivo`) | susp `test_o_motivo_e_conferido` (regra comum); ges `test_a_retomada_pela_tela` |
| FR-9615 | `suspensao_das_inscricoes.html` (término e alcance) | ges `test_a_retomada_pela_tela` |
| FR-9616 | `unique (edital, numero)`; atos | ret `test_suspender_de_novo_cria_a_numero_dois`; ao `test_depois_da_retomada_o_banco_aceita_nova_suspensao` |
| FR-9620 | reg `recebe_inscricoes(..., suspensao)`; `inscricoes/application/rascunho.py` | susp `test_suspensas_o_recebimento_para`, `test_retomadas_o_mesmo_rascunho_e_enviado` |
| FR-9621 | reg (o término passado prevalece; estendido, volta a suspenso) | per `test_o_termino_estendido_por_retificacao_volta_a_suspenso_e_nao_a_aberto`; long `test_a_retificacao_que_estende_volta_a_suspenso_e_a_retomada_a_cita` |
| FR-9622 | `suspensao` obrigatória na régua, sem padrão; leit `suspensoes_abertas` (lote) | exa (os cinco); `tests/performance/test_minhas_atividades_em_escala.py` |
| FR-9623 | o `FOR UPDATE` do Processo no ato contra o `FOR SHARE` do envio | conc `test_nenhum_envio_e_aceito_depois_do_instante_da_suspensao` |
| FR-9630 | leit `fechamento_do_rascunho`; `portal/views.py` (`_fechamento_para_a_tela`) | cand `test_o_rascunho_diz_suspensas_e_guardado` |
| FR-9631 | `portal/templates/portal/_rascunho_fechado.html` | cand `test_o_rascunho_diz_suspensas_e_guardado`; voc |
| FR-9632 | leit `fechamento_do_rascunho` (três motivos); `requerimentos/application/preencher.py` | cand `test_com_o_edital_cancelado_o_rascunho_diz_cancelado`, `test_o_requerimento_diz_o_motivo_do_fechamento` |
| FR-9633 | atos (nenhuma escrita em `Inscricao`) | susp `test_nenhuma_data_nem_inscricao_muda` |
| FR-9634 | reg `admite_cancelamento`; `inscricoes/application/cancelamento.py` | per `test_admite_cancelamento_inclui_a_suspensao`; cand `test_o_cancelamento_da_titular_passa_durante_a_suspensao` |
| FR-9640 | atos `documento_publico`, `documentos_publicos`; `portal/views.py` (`suspensao_em_pdf`, `retomada_em_pdf`) | pub `test_o_documento_e_servido_pelos_bytes_gravados`; ret `test_os_documentos_publicos_sao_lidos_por_um_leitor_so` |
| FR-9641 | doc `titulo` | tdoc `test_os_titulos_levam_o_mesmo_numero` |
| FR-9642 | doc `frases_da_suspensao`, `frases_da_retomada` | tdoc `test_a_suspensao_diz_o_instante_os_rascunhos_e_que_nada_muda`, `test_a_suspensao_antes_da_abertura_o_diz` |
| FR-9643 | doc (o texto montado pelo GPS, sem "prorrogado") | tdoc; voc |
| FR-9644 | `interface/suspensao.py` (`previa_pdf`, por POST: o motivo não vai no endereço); doc `render_pdf(previa=True)` | tdoc `test_a_previa_e_marcada`; ges `test_o_pdf_da_previa_e_marcado`; susp `test_a_previa_desatualizada_recusa` |
| FR-9645 | `tests/pdfa/exemplares.py` (`suspensao`, `retomada`); a emenda à FR-8150 da `178` | pdfa `test_sao_os_quinze_tipos_da_fr_8150` |
| FR-9646 | atos `criar_avisos` (origens `SUSPENSAO` e `RETOMADA`) | av `test_a_suspensao_avisa_quem_tem_rascunho_e_quem_enviou`, `test_quem_tem_rascunho_e_inscricao_enviada_recebe_um_aviso_so`, `test_a_retomada_avisa_quem_tem_rascunho_mesmo_com_outra_inscricao_enviada` |
| FR-9647 | o aviso grava na transação e sai pelo `despachar_avisos` | av `test_com_os_avisos_desligados_o_ato_vale_e_nada_sai` |
| FR-9648 | `avisos/migrations/0006_origem_suspensao.py`; texto sem o motivo | av `test_o_aviso_nao_leva_o_motivo`, `test_a_retomada_avisa_so_quem_tem_rascunho` |
| FR-9650 | `portal/leitura.py`; `_periodo.html` (com a hora) | pub `test_o_cabecalho_diz_suspensas_e_nao_conta_dias`, `test_o_cabecalho_e_a_vitrine_dizem_a_hora`; voc |
| FR-9651 | `portal/leitura.py` (`_a_confirmar`); `_cronograma.html` | sup `test_o_cronograma_marca_o_periodo_e_poe_a_prova_a_confirmar`; pub `test_o_cronograma_nao_diz_acontecendo_agora_no_periodo_suspenso` |
| FR-9652 | `divulgacao/application/inscricoes.py` | sup `test_o_kit_sai_de_circulacao_com_frase_propria` |
| FR-9653 | `duvidas/application/consultar.py` (`_suspensao`); `duvidas/domain/respostas.py` | sup `test_o_assistente_diz_suspensas_e_aponta_o_documento`; `tests/integration/duvidas/test_fronteira_de_leitura.py` |
| FR-9654 | reg (a retomada devolve o período, sem marca de prorrogação) | pub `test_retomadas_a_pagina_volta_e_nada_diz_prorrogado` |
| FR-9655 | `portal/situacao.py` (`_nas_inscricoes_suspensas`); `inscricoes.html` | cand `test_a_lista_diz_suspensas_para_o_rascunho`, `test_a_inscricao_enviada_diz_suspensas_e_oferece_cancelar` |
| FR-9656 | `interface/visao_geral.py`, `supervisao.py`, `agenda.py`; `_linha_do_edital*.html` | voc `test_com_as_inscricoes_suspensas_nenhuma_superficie_diz_outro_estado` |
| FR-9657 | `interface/relatorio_do_edital.py` (`periodo_suspenso`) | voc; `tests/performance/test_relatorio.py` |
| FR-9658 | `centro_do_edital.html` (o retorno e o histórico) | ges `test_o_centro_da_o_retorno_e_guarda_o_historico` |
| FR-9659 | `interface/centro_do_edital.py`, `encerramento.py`, `processos/application/pendencias_do_edital.py` (`PERIODO_SUSPENSO`) | exa; conj `test_distribuir_recusa_com_a_frase_da_suspensao` |
| FR-9660 | `avaliacoes/domain/conjunto.py` (`inscricoes_suspensas`) | conj `test_distribuir_recusa_com_a_frase_da_suspensao` |
| FR-9661 | `encerramento.py` (a pendência); o cancelamento passa | conj `test_encerrar_recusa_com_as_inscricoes_suspensas`, `test_cancelar_passa_e_depois_nao_ha_retomada` |
| FR-9662 | reg (a régua lê a versão vigente sob a suspensão) | long `test_a_retificacao_no_meio_da_suspensao_muda_a_data_e_nao_retoma` |
| FR-9663 | nenhum app dos demais atos lê a suspensão | efe `test_os_demais_atos_nao_leem_a_suspensao`; o documento de identificação (`QE-6`): `tests/integration/coincidencias/test_cpf_coincidente_em_todo_edital.py::test_a_suspensao_das_inscricoes_nao_fecha_o_envio` |
| FR-9664 | o comunicado não lê nem escreve a suspensão | efe `test_o_comunicado_publicado_na_suspensao_nao_retoma` |
| FR-9670 | o `FOR UPDATE` do Processo no ato | conc (os três, `SUSPENSAO_PARES_CONCORRENTES`) |
| FR-9671 | atos (a chave do pedido); `interface/suspensao.py` (publicar passa pelo ato mesmo com impedimento) | susp `test_a_repeticao_do_pedido_devolve_o_mesmo_ato`; ges `test_o_clique_duplo_em_publicar_volta_ao_ato_publicado` |
| FR-9672 | reg (`antes_da_abertura`); doc | per `test_a_suspensao_antes_do_inicio_suspende_antes_da_abertura`; long `test_suspender_antes_da_abertura`, `test_retomar_antes_do_inicio_devolve_por_abrir` (o documento diz quando o recebimento começa), `test_as_telas_dizem_que_o_periodo_ainda_nao_abriu` |
| FR-9673 | atos `motivo_para_nao_suspender` (sem Evento designado) | susp `test_sem_periodo_designado_nao_ha_o_que_suspender`; ges `test_sem_periodo_a_acao_aparece_sem_link_com_o_motivo` |
| FR-9674 | reg (`ENCERRADO` com `suspensa_desde`); `_periodo.html`, `_linha_do_edital*.html` | per `test_o_termino_passado_com_a_suspensao_aberta_encerra_com_a_marca`; long `test_a_pagina_diz_suspensas_e_encerradas_sem_retomada` |
| FR-9675 | a Retificação não retoma | long `test_a_retificacao_no_meio_da_suspensao_muda_a_data_e_nao_retoma` |
| FR-9676 | atos `motivo_para_nao_retomar` (Edital cancelado; período cancelado por Retificação) | conj `test_cancelar_passa_e_depois_nao_ha_retomada`; long `test_com_o_periodo_cancelado_a_retomada_diz_o_cancelamento_e_nao_o_termino` |
| FR-9677 | atos (zero avisos, o ato vale) | av `test_sem_ninguem_o_ato_sai_sem_aviso` |
| FR-9678 | a chave `AVISOS_AOS_CANDIDATOS` | av `test_com_os_avisos_desligados_o_ato_vale_e_nada_sai` |
| FR-9679 | atos (a prévia assinada, com quantos serão avisados) | susp `test_a_previa_desatualizada_recusa`, `test_rascunho_aberto_depois_da_previa_recusa_a_publicacao` |
| FR-9680 | `interface/identidade.py` (`inscricoes:suspender`, só Gestor); atos `exigir_capacidade` | pap; susp `test_sem_a_capacidade_no_escopo_e_403_e_fora_dele_404`; ges `test_sem_a_capacidade_nao_ha_acao_e_a_rota_responde_403` |
| FR-9681 | `interface/suspensao.py` (403 no escopo, 404 fora) | susp `test_sem_a_capacidade_no_escopo_e_403_e_fora_dele_404` |
| FR-9682 | atos `_auditar`; `_avisos_previstos` (o alcance gravado na linha) | efe `test_cada_ato_deixa_na_trilha_o_motivo_e_o_alcance`; av `test_a_linha_do_ato_grava_os_avisos_que_sairam` |
| FR-9683 | modelo, gatilho e privilégio ausente; `seguranca/papeis.py` | ao `test_o_modelo_recusa_save_e_delete`, `test_o_gatilho_recusa_ate_o_superusuario`, `test_as_duas_tabelas_estao_entre_as_append_only` |
| FR-9684 | atos `problemas_do_motivo` (CPF e nome de candidato) | susp `test_o_motivo_e_conferido` |
| FR-9685 | atos `documentos_publicos` (um leitor) | ret `test_os_documentos_publicos_sao_lidos_por_um_leitor_so` |
| FR-9690 | `comunicado_rascunho.html`; `interface/comunicados.py` (`_suspensao_na_orientacao`); a emenda à FR-9404 e à UX da `192` | ges `test_a_orientacao_do_comunicado_aponta_a_suspensao`; `tests/test_vocabulario_do_comunicado.py` |
| FR-9691 | nenhuma mudança em `doc/liberacao-dos-comunicados-2026-12-16.md` nem na chave dos comunicados | revisão do diff |
| FR-9692 | `config/settings/base.py`, `production.py` (`SUSPENSAO_DAS_INSCRICOES`) | `tests/test_configuracao_producao.py` `test_a_suspensao_das_inscricoes_vem_desligada_em_producao` |
| FR-9693 | atos `habilitado`, `recusar_se_desligado` (só as ações) | susp `test_com_a_chave_desligada_as_acoes_somem_e_a_suspensao_continua`; pub `test_com_a_chave_desligada_a_pagina_continua_suspensa`; ges `test_com_a_chave_desligada_a_acao_some_e_a_rota_responde_404` |

## Requisitos de experiência

| Requisito | Onde | Teste |
|---|---|---|
| UX-1400 | `interface/acoes.py` (`Acao.reversivel`, `TERMINAIS` sem retomar); `_acao_do_edital.html`; `centro_do_edital.html` (retomar ao lado da linha) | ges `test_o_cartao_oferece_suspender_como_reversivel`, `test_com_as_inscricoes_suspensas_retomar_fica_a_vista_e_fora_do_cartao`; nav |
| UX-1401 | `suspensao_das_inscricoes.html` (o alcance antes do motivo, sem lista de pessoas) | ges `test_a_jornada_da_pagina_unica` |
| UX-1402 | `suspensao_das_inscricoes.html`; `static/interface/suspensao.js` | ges `test_a_jornada_da_pagina_unica`; nav (o botão desabilita quando o motivo muda) |
| UX-1403 | `portal.css` (`.marca-situacao.suspenso`, cor própria); a palavra "Suspensa" | pub `test_a_vitrine_mostra_o_cartao_suspenso`; nav |
| UX-1404 | `_rascunho_fechado.html` (uma frase só, pelas três telas) | cand `test_o_rascunho_diz_suspensas_e_guardado`, `test_o_requerimento_diz_o_motivo_do_fechamento` |
| UX-1405 | `static/interface/telas/suspensao.css` | nav (375 px sem rolagem horizontal, na página pública e na de retomar) |

## Critérios de sucesso

| Critério | Como se mede |
|---|---|
| SC-3400 | ges `test_a_jornada_da_pagina_unica`; nav `test_suspender_ler_no_celular_e_retomar` |
| SC-3401 | conc `test_nenhum_envio_e_aceito_depois_do_instante_da_suspensao` (100 pares medidos em 17/12, `ps_194_conc`) |
| SC-3402 | conc `test_suspensoes_concorrentes_gravam_uma_por_par`, `test_retomadas_concorrentes_gravam_uma_por_par` |
| SC-3403 | voc (nove superfícies, seis frases vedadas) |
| SC-3404 | susp `test_nenhuma_data_nem_inscricao_muda` |
| SC-3405 | **humano**: uma pessoa que nunca suspendeu, cronometrada a partir do Centro do Edital (quickstart, cenário 1) |
| SC-3406 | job `pdfa` do CI (os exemplares `suspensao` e `retomada`); localmente, pdfa sem o validador |
| SC-3407 | pap; susp `test_sem_a_capacidade_no_escopo_e_403_e_fora_dele_404`; ges `test_sem_a_capacidade_nao_ha_acao_e_a_rota_responde_403` |
| SC-3408 | nav (nenhuma violação de CSP, nenhuma rolagem horizontal a 375 px) |
| SC-3409 | av (os seis casos) |
