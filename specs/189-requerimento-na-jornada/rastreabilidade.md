# Rastreabilidade — o Requerimento de Matrícula dentro da jornada

Cada requisito, a mudança que o realiza e o teste que o prende. Os achados da
[auditoria](../../doc/auditoria-requerimento-na-jornada-2026-12-15/README.md) aparecem na última
coluna. Abreviações dos testes:

- **AT** — `tests/integration/requerimentos/test_atualizacao_atomica.py`
- **DI** — `tests/integration/requerimentos/test_disponibilidade_na_inscricao.py`
- **DG** — `tests/integration/requerimentos/test_diagnostico_de_atualizacoes.py`
- **TJ** — `tests/interface/test_requerimento_na_jornada.py`
- **NV** — `tests/navegador/test_jornada_do_requerimento.py`
- **SU** — `tests/integration/requerimentos/test_sucessao.py` e `tests/interface/test_portal_sucessao.py`
- **PF** — `tests/integration/requerimentos/test_processo_em_estado_final.py`

## Requisitos funcionais

| Requisito | Mudança | Teste | Achado |
|---|---|---|---|
| FR-9101 | `portal/requerimento_na_jornada.destino` | TJ: todos os `Location`; NV | RM-01 |
| FR-9102 | `views._gravar_ou_enviar`; cartão | TJ `test_enviar_volta_a_inscricao_com_a_mensagem_e_o_proximo_passo`; NV | RM-01, RM-02 |
| FR-9103 | `views._gravar_ou_enviar`; rótulo `destino.guardar` | TJ `test_guardar_volta_ao_cartao...`, `test_o_formulario_volta_a_convocacao...`; NV | RM-03 |
| FR-9104 | recusa pós-gravação por redirecionamento | TJ `test_a_recusa_do_envio_volta_por_redirecionamento`; `test_portal_requerimento` | RM-05 |
| FR-9105 | `requerimento.html` (volta no topo) | TJ `test_o_formulario_tem_etapa...`; NV | RM-03 |
| FR-9106 | etapas e contexto em `requerimento.html` | TJ `test_o_formulario_tem_etapa...`; NV | RM-03 |
| FR-9107 | `selectors.ENVIADO_COM_A_INSCRICAO_PENDENTE`; volta principal | TJ `test_o_enviado_com_a_inscricao_em_rascunho...`, `test_depois_da_inscricao_enviada...` | RM-01, RM-02 |
| FR-9108 | `_cartao_do_requerimento.html`; `views._cartao_do_requerimento` | TJ `test_guardar_volta...`, `test_o_cartao_nao_oferece_preencher...` | RM-02 |
| FR-9109 | `views._pendencias_da_revisao`; `revisao.html` | TJ `TestARevisao`; NV | RM-04 |
| FR-9110 | `inscricao_enviada.html`; `views._requerimento_enviado_na_inscricao` | TJ `test_depois_da_inscricao_enviada...` | RM-10 |
| FR-9111 | destino de convocação; volta no formulário | TJ `TestNaConvocacao`; NV `test_na_convocacao...` | RM-03 |
| FR-9112 | `_confirmar_o_ato`; `situacao aberto` em `_mensagens.html` | TJ `test_o_formulario_volta_a_convocacao...` | RM-09 |
| FR-9113 | `<p class="papel">` no aceite | TJ `test_o_aceite_esta_no_padrao...`; `validacao.md` (medida) | RM-08 |
| FR-9114 | frase junto das ações; sem diálogo (D-004) | TJ `test_o_formulario_tem_etapa...` | — |
| FR-9115 | conferência com declaração, aceite, *Cancelar* | TJ `test_a_conferencia_traz_declaracao...`; NV | RM-06 |
| FR-9116 | `enviar_atualizacao` sem escrita antes do fim | AT `TestNadaMudaSemOEnvio`; TJ `test_abrir_e_desistir...`; NV | RM-06 |
| FR-9117 | `preencher.enviar_atualizacao` | AT `TestOAtoUnico`; SU; NV | RM-06 |
| FR-9118 | `views._enviar_atualizacao`; `_com_o_digitado` | AT; TJ `test_a_recusa_volta_com_o_que_foi_digitado` | RM-06 |
| FR-9119 | enviado exibido; restrição de sucessor | AT `TestConcorrencia` | RM-06 |
| FR-9120 | — (leitura de sempre, agora sempre enviada) | AT `TestOsLeitoresDepoisDaAtualizacao`; TJ; NV | RM-06 |
| FR-9121 | `atualizar` retirado | AT `TestNenhumCaminhoCriaRascunhoSucessor` | RM-06 |
| FR-9122 | `selectors.ATUALIZACAO_NAO_ENVIADA`; domínio exige chamada do sucessor | AT `TestOLegado`; TJ `test_o_legado_aparece...`; SU | RM-06 |
| FR-9123 | `diagnosticar_atualizacoes_nao_enviadas` | DG | RM-06 |
| FR-9124 | `disponibilidade.inscricao_encerrada`; `preencher._inscricao_recebe_envio` | DI `TestEncerradasAsInscricoes`, `TestAProrrogacao` | RM-07 |
| FR-9125 | `_estado_final_do_processo` nos dois momentos | DI `TestProcessoEmEstadoFinal`; PF `TestNaInscricaoTambemFecha` | RM-07 |
| FR-9126 | o sucessor não consulta a inscrição | DI `TestAAtualizacaoSobConvocacaoValida`; SU `TestQuemDeclarouNaInscricao` | RM-07 |
| FR-9127 | cartão e página leem `apurar` + `leitura` | TJ `test_o_cartao_nao_oferece_preencher...` | RM-07 |
| FR-9128 | `selectors.INSCRICOES_ENCERRADAS`; cartão encerrado | DI `test_a_leitura_diz...`; TJ | RM-07 |
| FR-9129 | recusa no comando; `POST` fora da janela vai ao comando | DI `TestACorrida`; TJ | RM-07 |
| FR-9130 | jornada permanente em navegador | NV `test_da_vitrine_ao_comprovante_sem_o_voltar` (3 larguras) | RM-15 |
| FR-9131 | destinos afirmados e leitores depois da atualização | TJ; AT | RM-15 |

## Critérios de sucesso

| Critério | Como se verifica |
|---|---|
| SC-3151 | NV a 375, 768 e 1280 px, sem `goto` depois da vitrine e sem `go_back` |
| SC-3152 | AT (enviada, recusada, abandonada, concorrente) e TJ/NV (convocação) |
| SC-3153 | AT `TestNenhumCaminhoCriaRascunhoSucessor` |
| SC-3154 | DI `TestEncerradasAsInscricoes` e TJ `TestNaInscricaoComAsInscricoesEncerradas` |
| SC-3155 | TJ: volta nos estados a preencher, guardado, enviado (inscrição em rascunho e enviada), convocação, encerrado; o "ainda indisponível" pelo template comum |
| SC-3156 | a suíte inteira (`validacao.md`) e a prova contra o código anterior |

## Experiência

| Requisito | Como se verifica |
|---|---|
| UX-1141 | TJ `test_o_formulario_tem_etapa...` (uma `principal`); NV |
| UX-1142 | NV: mensagem e *Revisar inscrição* `to_be_in_viewport` a 375 px |
| UX-1143 | NV e TJ: a mensagem mora no cartão ancorado |
| UX-1144 | `test_vocabulario_do_requerimento`, `test_sem_masculino_generico`; TJ (nada de falsa conclusão) |
| UX-1145 | nenhuma classe nova além de `a.secundario`, regra para link de uma classe que já existe |

## Casos-limite

| Caso | Teste |
|---|---|
| Período encerra entre abrir e enviar | DI `TestACorrida` |
| Prazo da convocação vence durante a conferência | PF (prazo) e AT `test_depois_do_prazo...` |
| Desfecho durante a conferência | SU `TestSemChamadaEmAberto`; DG (fechada) |
| Edital retificado durante a conferência | AT `test_edital_retificado_durante_a_conferencia` |
| Duplo clique em *Enviar atualização* | AT `test_a_corrida_no_banco_vira_a_mesma_recusa` |
| Cadeia legada | AT `TestOLegado`; DG; TJ |
| Sessão expirada | fora do escopo (RM-11) |
| Edital sem Requerimento | `test_portal_requerimento` (`404` por rota digitada) |
| JavaScript bloqueado | TJ inteiro (cliente HTTP, sem script) |

## Achados da análise (`/speckit-analyze`)

| ID | Tratamento |
|---|---|
| I1 | o destino sem convocação passou a ser a inscrição; TJ `test_depois_da_inscricao_enviada...` |
| U1 | coberto por TJ, como acima |
| U2 | Visão do Sistema e Novidades no merge, pela prática do repositório |
| D1 | aceito |
