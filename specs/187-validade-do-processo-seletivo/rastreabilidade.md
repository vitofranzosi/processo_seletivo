# Rastreabilidade — Validade do processo seletivo

Cada requisito, com o código que o cumpre e o teste que o prende. Os caminhos são relativos a
`backend/`. Abreviações dos testes:

- **cal**: `tests/unit/divulgacao/test_validade_calendario.py`
- **cla**: `tests/unit/editais/test_clausula_da_validade.py`
- **deg**: `tests/contract/test_elevacao_degrau_29.py`
- **comp**: `tests/interface/test_compor_validade.py`
- **exe**: `tests/integration/divulgacao/test_validade_em_execucao.py`
- **op**: `tests/interface/test_validade_na_operacao.py`
- **sup**: `tests/interface/test_validade_nas_superficies.py` (ampliação de 15/12)
- **rel**: `tests/interface/test_validade_nos_relatorios.py` (ampliação de 15/12)
- **ag**: `tests/interface/test_validade_na_agenda.py` (ampliação de 15/12)
- **conc**: `tests/integration/divulgacao/test_prorrogacoes_concorrentes.py`

## Requisitos funcionais

| Requisito | Onde | Teste |
|---|---|---|
| FR-8900, FR-8901 | `editais/domain/validade.py`; `interface/forms.py` (`ler_validade`) | cal `TestAFormaDaRegra`; comp `TestGravar` |
| FR-8902 | `processos/models.py` (`validade`); `publish_edital.py` (`validity`) | comp `test_reenviar_sem_tocar…`; deg |
| FR-8903 | `publicacoes/domain/elevacao.py` (degrau 29) | deg `test_o_degrau_29_le_o_acervo…` |
| FR-8904 | `divulgacao/application/validade.py` (`frase_*`); `validade_do_processo_seletivo.html` | exe `TestSemRegra`; op `test_o_edital_sem_regra…` |
| FR-8905, FR-8906 | `editais/domain/validade.py` (`clausula`); `_validade_na_composicao.html` | cla; comp `test_a_regra_fica_gravada…` |
| FR-8907 | `pdf.py` (`_abertura_da_secao`); `apresentacao.py` (lugar `VALIDADE`) | cla `test_a_clausula_abre_a_secao…`; `test_catalogo_apresentado.py` |
| FR-8908 | `validation.py` (`_complemento_da_validade_repete_prazo`) | comp `TestAPublicacao` |
| FR-8909 | `interface/revisao.py` (`_validade_do_processo_seletivo`) | `tests/unit/interface/test_revisao.py` (partição) |
| FR-8910 a FR-8916 | `divulgacao/application/validade.py` (`registrar_inicio`) | exe `TestOInicio`; op `test_o_inicio_pendente…` |
| FR-8917 a FR-8920 | `divulgacao/domain/validade.py` | cal `TestACondicao`, calendário |
| FR-8921 a FR-8924, FR-8926 | `exigir_validade_para_provimento`; `convocar.py`, `externa.py`, `acrescimo*.py` | exe `TestOInicio`, `TestAExpiracao`, `TestARevisaoDeCodigo`, `test_depois_do_termino_o_acrescimo…`, `test_o_acrescimo_com_data_do_fato…` |
| FR-8925 | a conferência só na chamada nova (`correcao is None`) | exe `TestAContinuidade` (documento, conferência e desfecho depois do término; a correção e a vaga não preenchida não param na validade) |
| FR-8927 | `exigir_validade_para_provimento` sem regra | exe `TestSemRegra` |
| FR-8928 a FR-8933 | `prorrogar`; `divulgacao/infrastructure/documento_da_validade.py` | exe `TestAProrrogacao`; op `test_a_prorrogacao_pela_tela…` |
| FR-8934, FR-8935 | `divulgacao/models.py`; `divulgacao/migrations/0009_…`; `seguranca/papeis.py` | exe `test_o_registro_e_append_only`; `test_database_permissions.py` |
| FR-8936 a FR-8939 | `retificacoes.py` (`_recusar_mudanca_da_validade`); `mutabilidade.py` | exe `TestARetificacao` |
| FR-8940 | `retificacao.py` (`CAMPOS_DA_VALIDADE`, nascimento) | `test_mutabilidade.py` (`…pode_nascer_tem_caminho_pela_tela`); exe `test_fazer_nascer…` |
| FR-8941 | `centro_do_edital.py`, `centro_do_edital.html`; página da validade | op `test_o_edital_encerrado…` |
| FR-8942 | `interface/andamento.py` (`_providencias_da_validade`) | suíte do Centro (natureza conhecida) |
| FR-8943 | Centro e Andamento; a Lista pela FR-8950 | op; sup `TestAListaDeProcessos` |
| FR-8944 | `interface/encerramento.py` (`_validade_vigente`) | op `test_encerrar_o_processo_adverte…` |
| FR-8945 | `portal/views.py`; `selecao.html`; `_documentos_do_edital.html` | op `TestOPortal`; op `test_a_prorrogacao_pela_tela…` |
| FR-8946 | Centro e portal | op `test_o_edital_encerrado…` |
| FR-8947 | `editais/application/reaproveitamento.py` | suíte do reaproveitamento (rascunho vazio) |
| FR-8948 | `editais/importacao/*` | suíte da importação |
| FR-8949 | `duvidas/domain/cobertura.py`, `fontes.py` | `tests/unit/duvidas/test_cobertura.py`, `test_importacoes.py` |

### Ampliação de 15/12 (D-012)

| Requisito | Espécie | Onde | Teste |
|---|---|---|---|
| FR-8950 | aberto | `frase_da_lista`; `interface/views.py` (`lista`); `lista.html`; `telas/lista.css` | sup `test_o_filtro_acompanha…`, `test_o_inicio_pendente…`, `test_o_edital_sem_regra…` |
| FR-8951 | ampliação | `lista_de_processos.py` (`Recorte.validade`, `DO_FILTRO`); `processos/application/selectors.py` (`processo_ids`) | sup `test_o_filtro_acompanha…`, `test_o_filtro_combina…`, `test_valor_desconhecido…` |
| FR-8952 | aberto | `leituras_em_lote`; `publicacoes/application/selectors.py` (`validades_vigentes`) | sup `test_a_lista_le_a_validade_em_numero_fixo…` |
| FR-8953 | defeito | `auditoria/selectors.py` (`_atos_da_conducao`); `relatorio_trilha.py`; `OPERACOES` em `interface/views.py` | sup `TestOHistoricoEOInstante` |
| FR-8954 a FR-8956 | ampliação | `relatorio_do_edital.py`; `relatorio_pdf.py`; template do relatório | rel |
| FR-8957 | defeito | `inicio_vigente(ate=)`, `_prorrogacoes(ate=)`, `situacao_da_validade` | sup `test_a_leitura_num_instante…`; rel |
| FR-8958 | ampliação | `relatorio_consolidado.py`; `relatorio_consolidado_pdf.py` | rel |
| FR-8959, FR-8960 | ampliação | `interface/agenda.py` (`marco_da_validade`); `_agenda_marco.html`; `telas/agenda.css` | ag |
| FR-8961 | defeito | `frase_do_cartao`; `portal/views.py` (`vitrine`); `_cartao_da_selecao.html` | sup `TestAVitrineEAMesmaData` |
| FR-8962 | ampliação | `divulgacao/application/validade.py` e `divulgacao/domain/validade.py`, as únicas fontes | sup `TestAVitrineEAMesmaData`; ag (o lote e a leitura de um Edital) |

## Diretrizes de interface

| Diretriz | Onde | Verificação |
|---|---|---|
| UX-1100 | `_validade_na_composicao.html`; `compor-conteudo.css` (divulgação progressiva) | comp `TestAEtapa` |
| UX-1101 | a prévia é `norma_acrescentada`; o complemento ganha `complemento-da-validade` | comp `test_a_regra_fica_gravada…` |
| UX-1102 | a linha "Validade" em `cc-estados` do Centro | op `test_o_edital_encerrado…`; `auditoria-de-ui.md` |
| UX-1103 | `_caminho_da_validade`; `convocacao.html`, `ocupacao.html`, `ocupacao_chamada_externa.html` | op `test_a_recusa_na_chamada_externa…` |
| UX-1104 | "Registrar início da validade", nunca "homologação" | op `test_o_inicio_pendente…` |
| UX-1105 | o portal expirado mantém os atos | op `test_expirada_o_portal_diz_e_nada_some` |
| UX-1106 | "Prorrogação da validade nº N"; o Kit continua só com as inscrições | `auditoria-de-ui.md` |
| UX-1107 | a frase em `linha-do-edital`, depois do estado | sup `test_o_filtro_acompanha…` |
| UX-1108 | `filtro-de-validade` em `lista.html`; "Limpar o filtro de validade" | sup `test_o_filtro_combina…`; `auditoria-de-ui.md` |
| UX-1109 | `prazo-derivado` e a frase da natureza em `_agenda_marco.html` | ag |
| UX-1110 | a seção da validade no relatório e no PDF | rel |

## Critérios de sucesso

| Critério | Teste |
|---|---|
| SC-3100 | comp `test_a_regra_fica_gravada…` (a prévia é a cláusula do documento) |
| SC-3101 | cla (doze Editais da amostra) |
| SC-3102 | exe `TestAExpiracao`, `TestAContinuidade`, `test_depois_do_termino_o_acrescimo…` |
| SC-3103 | exe `TestOInicio` |
| SC-3104 | cal |
| SC-3105 | conc `test_cada_par_concorrente_grava_exatamente_uma` (cem pares, em fios com barreira); exe `test_a_mesma_chave…` |
| SC-3106 | roteiro do `quickstart.md` pelo navegador (T047) |
| SC-3107 | op `TestOCentroEOEncerramento` |
| SC-3108 | exe `TestSemRegra`; a suíte inteira verde com o acervo |
| SC-3109 | sup `test_a_lista_le_a_validade_em_numero_fixo…`; ag (orçamento da Agenda) |
| SC-3110 | sup `test_o_filtro_acompanha…`, `test_o_filtro_combina…`, `test_o_edital_sem_regra…` |
| SC-3111 | sup `TestAVitrineEAMesmaData`; rel; ag |
| SC-3112 | sup `test_o_historico_alcanca…`, `test_o_historico_mostra…` |

## Pendências registradas

- **Resolvidas na ampliação de 15/12:** a faixa da lista de Processos (FR-8943, agora FR-8950 a
  FR-8952), os cem pares concorrentes (SC-3105) e a antecipação em "Ver o que vai mudar" (T058).
