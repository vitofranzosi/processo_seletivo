# Rastreabilidade: Revisão do não atendimento (212)

Caminhos relativos a `backend/tests/`. Abreviações:

- `ato` = `integration/convocacao/test_revisao_do_nao_atendimento.py`
- `tela` = `interface/test_revisao_do_nao_atendimento.py`
- `nav` = `navegador/test_jornada_da_revisao_do_nao_atendimento.py`

| Requisito | Teste |
|---|---|
| FR-11600 | `ato::TestAVagaAindaLivre`, `ato::TestAsRecusas::test_so_o_nao_atendimento`, `ato::TestAsRecusas::test_quem_nao_gere_a_comissao_recebe_inexistente` |
| FR-11601 | `ato::TestAsRecusas::test_sem_hipotese_sem_motivo_e_sem_resposta`, `tela::TestAProvidencia::test_o_nao_atendimento_de_quem_nada_enviou_nao_e_cobrado` |
| FR-11602 | `ato::TestAVagaAindaLivre::test_nada_do_que_estava_gravado_muda`, `unit/convocacao/test_append_only.py` |
| FR-11603 | `ato::TestAVagaAindaLivre`: reabre, devolve o aceite, devolve o indeferimento, duas vezes na mesma convocação |
| FR-11604 | `ato::TestAVagaAindaLivre::test_a_reaberta_se_corrige_e_se_da_por_ausente_de_novo` |
| FR-11605 | `ato::TestAsRecusas` |
| FR-11606 | `ato::TestQuemTinhaRespondido`, `tela::test_a_trilha_diz_os_dois_atos_em_palavras` |
| FR-11610 | `ato::TestAVagaAindaLivre::test_a_conta_das_tres_listas_volta_ao_que_era`, `ato::TestAVagaQueJaTemOutraPessoa::test_a_suplente_revista_volta_so_a_chamada_em_aberto` |
| FR-11611, SC-5401 | `ato::TestAVagaQueJaTemOutraPessoa::test_so_com_ciencia_e_o_excesso_aparece` |
| FR-11612, UX-3201 | `ato::TestAVagaQueJaTemOutraPessoa::test_quem_foi_chamado_depois_e_dito_com_a_situacao`, `tela::TestAConferencia::test_com_a_vaga_ja_dada_mostra_as_duas_e_exige_a_ciencia` |
| FR-11613 | os dois acima; `tela::TestAConferencia::test_as_duas_aceitas_a_ocupacao_e_o_historico_dizem_o_excesso`; `ato::test_rever_e_chamar_a_suplente_ao_mesmo_tempo` |
| FR-11614 | `ato::TestAVagaAindaLivre`; a que não sai, com a causa, em `ato::TestAVagaDeclaradaNaoPreenchida` |
| FR-11620 | `tela::TestAProvidencia::test_aparece_e_some_com_a_revisao` |
| FR-11621 | `ato::TestAConfirmacao`, `tela::TestAProvidencia::test_confirmado_sai_da_lista_sem_mudar_de_efeito` |
| FR-11622, UX-3202 | `tela::TestOPortal`, `nav::test_a_pessoa_le_o_que_mudou` |
| FR-11623 | `tela::test_o_historico_mostra_os_atos_em_ordem` |
| FR-11624 | `ato::TestAOutraChamadaMaisNova`, `unit/convocacao/test_a_que_vale.py`; o acervo que não muda, em `integration/formalizacao/test_aptidao_em_duas_listas.py` e `integration/matriculas/test_so_os_aceitos.py` |
| FR-11625 | `ato::test_a_reaberta_fica_fora_do_lote_ate_a_correcao`, `tela::TestAProvidencia::test_a_reaberta_pede_decisao_e_nao_o_mesmo_registro` |
| FR-11626 | `tela::TestOPortal::test_terminado_o_certame_ninguem_promete_analise` |
| UX-3200 | os rótulos, em `tela::TestAConferencia` |
| SC-5400 | `ato::TestQuemTinhaRespondido::test_da_entrega_ao_aceite_sem_sair_do_sistema` |
| SC-5402 | `ato::TestAVagaAindaLivre::test_nada_do_que_estava_gravado_muda` |
| SC-5403 | não medido: depende de pessoas |

## Decisões tomadas na implementação

- **Uma tabela, e não duas**: a confirmação é a outra decisão da revisão. Confirmado, o registro ainda pode ser tornado sem efeito.
- **Edital cancelado recusa a revisão**; Edital encerrado, não, porque a convocação continua por toda a validade.
- **Chamada em aberto por outra lista também impede**, e não só o aceite: é a regra da `223`, sem a qual nasceriam duas em aberto.
- **A conta do excesso soma quem ocupa e quem tem chamada em aberto.** Ela vale para qualquer origem do excesso, e não só para a revisão:
  a cotista dada por ausente na ampla volta a contar na reservada, e se a vaga dela já tinha sido aceita por outra, a tela passa a dizê-lo.

## Quem lê "a mais recente da pessoa" (inventário de 26/12/2026)

| Leitor | Situação |
|---|---|
| Portal: página, lista, acompanhamento, Requerimento e renúncia (`vigentes_por_inscricao`) | passou a `a_que_vale` |
| Setor, pacote, Centro, saídas do pacote e planilha de matrícula (`conjunto`) | passou a `a_que_vale` |
| Aviso da convocação publicada (`avisar._a_avisar`) | passou a `a_que_vale` |
| `chamada_em_aberto`, que abre o Requerimento | já procurava a em aberto entre todas |
| Avisos de chamada e de pendência, quadro, relatório, índice, ifes-ads | leem por convocação ou por lista, e não por pessoa |
| Aproveitamento de documento na chamada nova (`documentos._aproveitar`) | continua na chamada anterior por data (`115`): reaproveita arquivo, e não decide aptidão |
| Assistente | não lê convocação |

## O que fica de fora, com registro

- **O ifes-ads não é avisado da revisão.** O contrato da `210` não tem esse evento; o desfecho seguinte cita o anterior e corrige a
  situação lá. A integração está desligada em todo ambiente.
- **O guia da convocação não mudou**: o catálogo de tutoriais está vazio. A ajuda está no próprio formulário.
- **O e-mail à pessoa** é da Frente 3, como a spec diz.
