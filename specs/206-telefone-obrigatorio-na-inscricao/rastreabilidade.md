# Rastreabilidade — 206 · Telefone obrigatório no envio da inscrição

**Frase que governa**: *o telefone é exigido para enviar, e só para enviar; o que já foi enviado
fica como está.*

Caminhos de código relativos a `backend/processo_seletivo/`. As abreviações:

- **PE** — `tests/unit/inscricoes/test_pessoais.py` (a validação, pura)
- **ET** — `tests/integration/inscricoes/test_envio_sem_telefone.py` (o comando de envio e o passado)
- **TP** — `tests/integration/inscricoes/test_telefone_de_partida.py` (de onde vem o ponto de partida)
- **TI** — `tests/integration/portal/test_telefone_na_inscricao.py` (a tela, a revisão e o Requerimento)
- **IR** — `tests/integration/interface/test_inscricoes_recebidas.py` (o detalhe na gestão)
- **QL** — `tests/unit/inscricoes/test_quem_le_o_telefone.py` (quem lê a coluna, por varredura)
- **CE** — `tests/integration/portal/test_confirmacao_de_inscricao.py` (a mensagem de confirmação, da `181`)
- **JR** — `tests/navegador/test_jornada_do_requerimento.py` (a jornada no Chromium, da vitrine ao comprovante)

---

## Requisitos funcionais

| Requisito | Onde | Prova |
|---|---|---|
| FR-11000 | `inscricoes/application/submissao.py` (passo 5c, `phone_required`) | ET: `test_sem_telefone_o_envio_e_recusado_e_nada_muda`, `test_com_telefone_o_envio_conclui_e_a_enviada_o_guarda`, `test_telefone_que_deixou_de_ser_valido_tambem_e_recusado` |
| FR-11001 | a recusa mora no comando; a tela só a antecipa | ET: os casos acima, todos pelo comando; TI: `test_o_envio_pela_revisao_sem_telefone_e_recusado_pelo_comando` |
| FR-11002 | `portal/views.py` (`inscricao`: `acao=guardar` grava sem telefone); `rascunho.gravar_dados`, `anexar_documento`, `remover_documento` não o leem | TI: `test_guardar_a_modalidade_nao_exige_telefone`, `test_anexar_e_remover_documento_nao_exigem_telefone`, `test_guardar_com_o_numero_pela_metade_recusa_e_mantem_o_digitado`; PE: `test_vazio_serve_para_o_rascunho_e_nao_para_o_envio` |
| FR-11003 | `portal/views.py` (`inscricao`: grava o resto e fica na tela); `inscricao.html` (`required`, `autofocus`, a recusa no campo) | TI: `test_seguir_sem_telefone_fica_na_tela_com_a_recusa_no_campo`, `test_seguir_com_telefone_vai_a_revisao_e_guarda_numa_forma_so` |
| FR-11004 | `portal/views.py` (`_pendencias_da_revisao`: `telefone_pendente`); `revisao.html` | TI: `test_a_revisao_sem_telefone_diz_o_que_falta_e_nao_oferece_o_envio`, `test_a_revisao_com_telefone_o_mostra_e_oferece_o_envio`, `test_a_revisao_do_rascunho_com_numero_que_deixou_de_valer_pede_conferencia` |
| FR-11005 | a posição do passo 5c, depois do 5b e antes do 6 | ET: `test_a_falta_da_data_e_dita_antes_da_falta_do_telefone`, `test_a_falta_do_telefone_e_dita_antes_da_falta_de_documento`, `test_com_telefone_a_falta_de_documento_continua_a_mesma_recusa`; a ordem das demais: `tests/integration/inscricoes/test_submissao.py`, inalterado |
| FR-11006 | `inscricoes/domain/pessoais.py` (`DDDS`, `telefone_valido`) | PE: `test_sao_sessenta_e_sete_codigos_de_area`, `test_todo_ddd_da_lista_e_aceito_no_fixo_e_no_celular`, `test_ddd_que_nao_existe_e_recusado`, `test_o_celular_de_onze_digitos_comeca_por_nove`, `test_numero_de_fora_do_brasil_nao_e_aceito`, `test_o_brasileiro_escrito_com_o_codigo_do_pais_e_aceito`, `test_sem_o_mais_o_55_e_o_ddd_do_rio_grande_do_sul`, `test_o_que_vem_depois_do_codigo_do_pais_passa_pelas_mesmas_regras`; TI: `test_o_numero_com_o_codigo_do_pais_segue_e_e_guardado_sem_ele`, `test_o_campo_pede_o_numero_nacional_e_cabe_o_colado_da_agenda` |
| FR-11007 | `telefone_valido` | PE: `test_digitos_todos_iguais_depois_do_ddd_sao_recusados` |
| FR-11008 | `portal/views.py`: inválido não grava, e o digitado volta | TI: `test_numero_invalido_volta_ao_campo_e_nada_e_gravado` |
| FR-11009 | `formatar_telefone`, inalterada | PE: `test_o_telefone_e_guardado_numa_forma_so`, `test_a_forma_guardada_nao_mudou_com_a_validacao`, `test_o_codigo_do_pais_nao_e_guardado`; TI: `test_seguir_com_telefone_vai_a_revisao_e_guarda_numa_forma_so` |
| FR-11010 | `telefone_valido` aceita dez dígitos | PE: `test_o_fixo_continua_aceito` |
| FR-11011 | `inscricoes/application/rascunho.py` (`telefone_de_partida`, `abrir_inscricao`) | TP: `test_vem_da_enviada_mais_recente`, `test_o_rascunho_novo_nasce_com_o_telefone_da_ultima`, `test_a_cancelada_conta_e_quem_refaz_nao_digita_de_novo`, `test_a_enviada_pelo_comando_e_fonte_para_a_vaga_seguinte`, `test_sem_anterior_o_rascunho_nasce_sem_telefone` |
| FR-11012 | a busca é por `identity_subject` | TP: `test_outra_identidade_com_o_mesmo_cpf_nao_e_fonte`, `test_o_telefone_de_outra_pessoa_nao_entra_no_rascunho` |
| FR-11013 | o ponto de partida é cópia; na tela, nada é gravado até a pessoa seguir | TP: `test_trocar_na_nova_nao_alcanca_a_anterior`; TI: `test_o_rascunho_sem_telefone_mostra_o_da_ultima_inscricao_sem_gravar` |
| FR-11014 | `portal/views.py` (`_telefone_de_partida_na_tela`); `requerimentos/application/preencher.py`, inalterado | TI: `test_o_requerimento_aberto_depois_ja_nasce_com_o_telefone_da_inscricao`, `test_o_celular_do_requerimento_enviado_vai_ao_campo_sem_gravar`, `test_o_celular_do_requerimento_em_rascunho_nao_vai_ao_campo`, `test_celular_que_a_inscricao_nao_aceita_nao_vai_ao_campo` |
| FR-11015 | nenhuma migration, nenhuma restrição, nenhuma escrita em enviada | ET: `test_a_enviada_de_antes_continua_igual_linha_a_linha` |
| FR-11016 | a regra só existe no comando de envio; nenhum outro módulo lê a coluna | ET: `test_a_enviada_de_antes_continua_igual_linha_a_linha`; QL: `test_so_os_leitores_declarados_citam_o_telefone_da_inscricao`; toda a suíte de Etapa, classificação, sorteio, convocação e recurso roda sobre `tests.fixtures.comissao.inscrever`, que não grava telefone |
| FR-11017 | os dois escritores do comprovante não foram tocados | ET: `test_o_comprovante_da_enviada_de_antes_nao_muda` |
| FR-11018 | `specs/009-inscricao-simples-documentos/spec.md`, na FR-036 e no SC-UX-001, com a redação anterior | leitura; `tests/test_citacoes_de_requisito.py` confere as citações |
| FR-11019 | `inscricao.html` (`#telefone-finalidade`) | TI: `test_o_campo_e_obrigatorio_e_diz_para_que_serve` |
| FR-11020 | nenhum módulo de aviso, mensagem, publicação ou relatório lê a coluna | QL: `test_so_os_leitores_declarados_citam_o_telefone_da_inscricao`, `test_nenhum_modulo_que_fala_para_fora_esta_entre_os_leitores`; CE: `test_a_mensagem_nao_carrega_CPF_nem_telefone` |
| FR-11021 | nenhuma rota e nenhuma permissão nova; a mesa não lê a coluna | QL: `test_nenhum_modulo_que_fala_para_fora_esta_entre_os_leitores`; IR: `test_a_tela_da_mesa_nao_le_o_telefone` |
| FR-11022 | nenhum módulo de divulgação ou de aviso lê a coluna | QL: `test_nenhum_modulo_que_fala_para_fora_esta_entre_os_leitores` |
| FR-11023 | `interface/templates/interface/inscricao_detalhe.html` | IR: `test_o_detalhe_da_enviada_mostra_o_telefone`, `test_o_detalhe_sem_telefone_diz_que_ele_nao_foi_informado` |
| FR-11024 | `treinamento/construcao.py` (`inscrever`); `processos/management/commands/seed_demo.py`; `scripts/semear_cancelamento.py` | `tests/integration/treinamento`, que envia pelo comando e reprovaria sem telefone; a suíte do `seed_demo` |

## Requisitos de experiência

| Requisito | Onde | Prova |
|---|---|---|
| UX-2700 | `inscricao.html`: o rótulo e a marca `.obrigatorio` | TI: `test_o_campo_e_obrigatorio_e_diz_para_que_serve` |
| UX-2701 | `inscricao.html`: a frase logo abaixo do campo, ligada por `aria-describedby` | TI: `test_o_campo_e_obrigatorio_e_diz_para_que_serve`; `verificacao.md` |
| UX-2702 | `portal/views.py` (`RECUSA_DO_TELEFONE_AUSENTE`, `RECUSA_DO_TELEFONE_INVALIDO`); `static/portal/telefone.js` | TI: `test_a_recusa_nao_oferece_deixar_em_branco`, `test_o_script_repete_as_duas_frases_do_servidor` |
| UX-2703 | `static/portal/portal.css`: uma regra, `.campo input[type=tel]`, para o campo curto num bloco de largura normal | `verificacao.md`: a tela a 375 px, sem rolagem lateral |

## Critérios de sucesso

| Critério | Prova |
|---|---|
| SC-4800 | ET: `test_sem_telefone_o_envio_e_recusado_e_nada_muda`, `test_com_telefone_o_envio_conclui_e_a_enviada_o_guarda` |
| SC-4801 | ET: `test_a_enviada_de_antes_continua_igual_linha_a_linha`, `test_o_comprovante_da_enviada_de_antes_nao_muda` |
| SC-4802 | TP: `test_o_rascunho_novo_nasce_com_o_telefone_da_ultima`; TI: `test_o_rascunho_sem_telefone_mostra_o_da_ultima_inscricao_sem_gravar` |
| SC-4803 | nenhuma tela e nenhum acionamento novos; a jornada de referência continua presa pelos testes da `009` (`tests/acceptance/test_jornada_do_candidato.py`); JR: `test_da_vitrine_ao_comprovante_sem_o_voltar`, com o telefone preenchido uma vez |
| SC-4804 | TI: `test_seguir_sem_telefone_fica_na_tela_com_a_recusa_no_campo`, `test_a_revisao_sem_telefone_diz_o_que_falta_e_nao_oferece_o_envio` |
| SC-4805 | QL: os dois casos da lista de leitores; CE: `test_a_mensagem_nao_carrega_CPF_nem_telefone` |
| SC-4806 | **aferição em uso real**: só se mede na primeira chamada de suplentes de um Edital aberto depois da mudança. A parte verificável hoje é o IR: `test_o_detalhe_da_enviada_mostra_o_telefone` |

## Casos-limite

| Caso | Prova |
|---|---|
| Rascunho aberto antes da mudança, já na revisão | TI: `test_a_revisao_sem_telefone_diz_o_que_falta_e_nao_oferece_o_envio`, `test_o_envio_pela_revisao_sem_telefone_e_recusado_pelo_comando` |
| Inscrição enviada antes, sem telefone | ET: `test_a_enviada_de_antes_continua_igual_linha_a_linha`; IR: `test_o_detalhe_sem_telefone_diz_que_ele_nao_foi_informado` |
| Inscrição cancelada e nova inscrição no mesmo Edital | TP: `test_a_cancelada_conta_e_quem_refaz_nao_digita_de_novo` |
| Duas pessoas com o mesmo CPF declarado | TP: `test_outra_identidade_com_o_mesmo_cpf_nao_e_fonte` |
| Número inventado para passar | PE: `test_ddd_que_nao_existe_e_recusado`, `test_digitos_todos_iguais_depois_do_ddd_sao_recusados`; TI: `test_numero_invalido_volta_ao_campo_e_nada_e_gravado` |
| Mudança de modalidade com confirmação de descarte | TI: `test_a_confirmacao_de_descarte_leva_o_telefone_digitado_adiante` |
| Período encerrado, inscrições suspensas ou Edital retificado | `tests/integration/inscricoes/test_submissao.py` e `tests/integration/suspensao`, inalterados: as recusas que já existiam vêm antes e têm o mesmo texto |
| Quem só tem número de fora do Brasil | PE: `test_numero_de_fora_do_brasil_nao_e_aceito` |
