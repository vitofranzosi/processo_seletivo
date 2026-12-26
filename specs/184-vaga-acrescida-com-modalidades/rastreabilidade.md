# Rastreabilidade — 184 · Vaga acrescida em Perfil com modalidades

**Frase que governa**: *a vaga que surge depois da publicação vai à lista da posição seguinte da
sequência que o Edital escreve; sem a sequência, o sistema não escolhe, e onde a regra do Edital
falta (D-007, D-009), ele recusa ou não executa.*

Cada linha aponta onde o requisito entrou e o teste que o prende pelo nome. Os incrementos A e B estão
implementados, e a Retificação da sequência (FR-8631) entrou com a `225`; as linhas que dependem da
**D-007** dizem que não foram implementadas, e por quê. Abreviações:

- **US** — `tests/unit/ocupacao/test_sequencia.py`
- **IP** — `tests/integration/ocupacao/test_acrescimo_no_perfil.py`
- **TP** — `tests/interface/test_acrescimo_no_perfil.py`
- **RV** — `tests/unit/editais/test_reserva_convocada_fora.py`
- **EX** — `tests/integration/ocupacao/test_extracao_da_ocupacao_equivale.py`
- **UB** — `tests/unit/editais/test_sequencia_publicada.py`
- **TE** — `tests/interface/test_sequencia_na_elaboracao.py`

## 1. Requisitos

| Identificador | Onde entrou | O que o prende |
|---|---|---|
| **FR-8600** | `ocupacao/models.py::SequenciaDeConvocacao`; `ocupacao/application/sequencia.py::transcrever_sequencia` | IP `test_registra_a_sequencia_com_os_codigos_deste_perfil`; TP `test_a_transcricao_mostra_a_sequencia_lida_e_registra` |
| **FR-8601** | `sequencia.py::recortes_aceitos` (posição = identidade da Modalidade; `""` = linha geral) | IP `test_registra_a_sequencia_com_os_codigos_deste_perfil` |
| **FR-8602** | `sequencia.py::conferir_transcricao` | IP `test_codigo_que_o_quadro_nao_tem_e_recusado_sem_importar_outra_tabela`, `test_perfil_so_com_a_linha_geral_continua_na_097`; TP `test_codigo_fora_do_quadro_volta_com_a_linha` |
| **FR-8603** | `domain/sequencia.py::proximas`, `restantes`, `recorte_da_posicao` | US `TestRegraDeFim`; IP `test_a_sequencia_que_encerra_recusa_alem_da_ultima`, `test_as_recusas_da_transcricao` |
| **FR-8604** | nenhum cálculo de percentual em lugar nenhum (leitura do diff); `ler_posicoes` só aceita códigos do Perfil | IP `test_codigo_que_o_quadro_nao_tem_e_recusado_sem_importar_outra_tabela` |
| **FR-8605** | `domain/sequencia.py::posicoes_alteradas`; `conferir_transcricao` | US `TestSubstituicao`; IP `test_segunda_sequencia_so_por_substituicao_que_preserva_as_consumidas` |
| **FR-8606** | `_sequencia_do_perfil.html`, só na gestão | TP `test_sem_sequencia_a_ocupacao_diz_o_que_falta` |
| **FR-8607** | `acrescimo_do_perfil.py::acrescentar_vagas_no_perfil` (lote) | IP `test_cinco_vagas_vao_aos_recortes_da_sequencia`; TP `test_o_acrescimo_mostra_cada_vaga_e_o_botao_com_o_numero` |
| **FR-8608** | `domain/sequencia.py::consumidas` (por contagem), `proximas` | US `TestConferencia1`; IP `test_um_e_depois_quatro_da_o_mesmo_que_cinco` |
| **FR-8609** | `previa_do_acrescimo_no_perfil` (sequência ausente, recorte sem ordem ou fora do quadro vigente) | IP `test_sem_sequencia_a_confirmacao_e_recusada` |
| **FR-8610** | nada novo: a vaga devolvida fica no recorte pela convocação de sempre (leitura do diff) | IP `test_a_desistencia_devolve_a_vaga_ao_recorte_sem_consumir_posicao` |
| **FR-8611** | `emissao.py::_transcrita` (reversão transcrita); `_vagas` (frase da falta); D-009 não executada | IP `TestAFaltaDeCandidato` |
| **FR-8612** | nenhuma conta nova: as linhas do lote são vagas acrescidas da `097` (leitura do diff) | IP `test_cinco_vagas_vao_aos_recortes_da_sequencia` |
| **FR-8613** | `selectors.py::acrescimos_da_ampla`, `ocupantes_da_ampla`; `emissao.py` congela `acrescimosDaAmplaLidos`; porta `AMPLA` em `_registros_posteriores` | IP `TestAConcorrenciaConcomitante`; EX `test_numero_de_consultas` |
| **FR-8614** | `acrescimo_do_perfil.py::_emitir_afetados` | IP `test_cinco_vagas_vao_aos_recortes_da_sequencia`, `test_com_reversao_transcrita_a_vaga_sai_pela_apuracao` |
| **FR-8615** | **não implementado**: a regra de prevalência depende da D-007, pendente (`research.md`, T-008) | — |
| **FR-8616** | `previa_do_acrescimo_no_perfil`; `ocupacao_acrescimo_no_perfil.html` | TP `test_o_acrescimo_mostra_cada_vaga_e_o_botao_com_o_numero` |
| **FR-8617** | assinatura da prévia; `comando_de_comissao` | IP `test_a_confirmacao_repetida_nao_consome_duas_vezes`, `test_a_previa_vencida_e_recusada_sem_gravar` |
| **FR-8618** | `acrescimo.py::impedimento` inalterado para o Perfil só geral | IP `test_perfil_so_com_a_linha_geral_continua_na_097`; suíte da `097` |
| **FR-8619** | `domain/sequencia.py::devolvidas`; `desfazer_lote`; a linha do lote não se desfaz pela `097` | US `test_desfazer_o_anterior_devolve_a_posicao_dele`, `test_a_posicao_devolvida_e_a_primeira_reusada`; IP `test_desfazer_o_anterior_preserva_o_posterior_e_a_posicao_volta`, `test_a_linha_do_lote_nao_se_desfaz_pela_097` |
| **FR-8620** | `previa_do_desfazimento_do_lote` (trava por recorte) | IP `test_o_desfazimento_que_tiraria_vaga_de_quem_foi_chamado_e_recusado` |
| **FR-8621** | `comando_de_comissao` em todo ato novo | IP `test_quem_nao_gere_a_comissao_nao_transcreve`; TP `test_quem_nao_gere_nao_transcreve` |
| **FR-8622** | `auditar` em transcrição, história, lote e desfazimento (`_razao`) | IP `test_cinco_vagas_vao_aos_recortes_da_sequencia` (atos gravados); leitura do diff |
| **FR-8623** | nenhum ato toca o publicado, a ordem ou a convocação (leitura do diff) | IP `test_desfazer_o_anterior_preserva_o_posterior_e_a_posicao_volta` |
| **FR-8624** | `convocacao/application/externa.py`; `RegistroDeChamadaExterna`; `AcrescimoDeVagas.fato_em` | IP `TestAChamadaExterna` |
| **FR-8625** | `editais/domain/validation.py::_reserva_com_linhas_reservadas` | RV `test_e_advertido_que_o_acrescimo_pede_a_sequencia` |
| **FR-8626** | `SequenciaDeConvocacao.convocacao_externa`; `HistoriaExternaRegistrada`; `_recusa_da_historia` | IP `TestAHistoriaExterna` |
| **FR-8627** | `PerfilVaga.sequencia_de_convocacao`; `forms.sequencia_do_formulario`, `texto_da_sequencia`; as quatro travessias; `_perfil.html` | UB `TestOFormulario`; TE (todos) |
| **FR-8628** | `publish_edital._sequencia_publicada`; degrau 27 (`canonical.py`, `elevacao.py`); `PERFIL_PUBLICADO`; `pdf.frase_da_sequencia_de_convocacao`; `apresentacao.py` | UB `test_o_documento_escreve_a_sequencia_por_extenso`; TE `test_o_snapshot_publica_a_sequencia`; IP `test_o_conteudo_publicado_guarda_as_identidades`; `tests/contract/test_elevacao_degrau_27.py` |
| **FR-8629** | `validation._sequencia_de_convocacao`; `revisao.frase_da_sequencia` | UB `TestAConferenciaDePublicacao` |
| **FR-8630** | `sequencia.sequencia_publicada`, `sequencia_vigente`; recusa `sequencia_publicada` | IP `TestASequenciaPublicada` |
| **FR-8631** | `interface/retificacao.py` (`CAMPOS_DA_SEQUENCIA`), `mutabilidade.py`, `ocupacao/application/sequencia.py` (`avisos_da_retificacao`); acrescentar fica com a transcrição (`research.md`, T-017) — entregue pela `225` | `tests/interface/test_retificar_sequencia.py`, `tests/contract/test_elevacao_degrau_27.py` |
| **FR-8632** | `domain/sequencia.py::conflitos`; `previa_do_acrescimo_no_perfil`, `previa_do_desfazimento_do_lote` | US `TestConflitos`; IP `TestAPrevalenciaPendente`; TP `test_o_conflito_da_d007_nao_tem_botao` |
| **FR-8633** | **não implementado**: o reenquadramento depende da D-007 | — |
| **SC-3000** | o percurso pela interface | TP `test_a_transcricao_mostra_a_sequencia_lida_e_registra`, `test_o_acrescimo_mostra_cada_vaga_e_o_botao_com_o_numero`; roteiro de homologação |
| **SC-3001** | `domain/sequencia.py` | US `test_toda_particao_sem_desfazimento_equivale_ao_acrescimo_unico` |
| **SC-3002** | concomitância e recusas da D-007 e da chamada externa | IP `test_antes_de_qualquer_chamada_ela_passa_a_ampla_e_a_ppi_chama_a_seguinte`, `test_a_mesma_pessoa_noutro_recorte_e_recusada` |
| **SC-3003** | `conferir_previa`; `ck_sequencia_com_fundamento` | IP `test_sem_sequencia_a_confirmacao_e_recusada`, `test_as_recusas_da_transcricao` |
| **SC-3004** | a apuração lê o lote como vaga acrescida do recorte | IP `test_cinco_vagas_vao_aos_recortes_da_sequencia` |
| **SC-3005** | prévia lê os acréscimos do Perfil uma vez | IP `test_o_orcamento_de_consulta_nao_cresce_com_os_acrescimos` |
| **SC-3006** | o percurso elaborar → publicar → acrescentar pela sequência publicada | TE `test_o_snapshot_publica_a_sequencia`; IP `test_a_ocupacao_usa_a_publicada_sem_transcricao` |
| **UX-1080 a UX-1083** | `_sequencia_do_perfil.html`, `ocupacao_sequencia.html`, `ocupacao_acrescimo_no_perfil.html` | TP (todos) |
| **UX-1084** | `_perfil.html`; a frase por extenso no documento | TE `test_a_sequencia_gravada_volta_ao_cartao_em_codigos`; UB `test_o_documento_escreve_a_sequencia_por_extenso` |
