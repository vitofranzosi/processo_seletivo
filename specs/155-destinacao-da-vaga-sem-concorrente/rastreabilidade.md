# Rastreabilidade: Destinação da vaga reservada sem ocupante

Cada requisito da [spec](spec.md) e onde ele é verificado. Caminhos relativos a `backend/`.

A primeira entrega é de 12/11/2026, e a segunda, de 26/12/2026 (*A segunda entrega*, na spec). O que diz
*não entrou* está implementado e testado na tag `155-destinacao-completa`, e não aqui.

| Requisito | Onde é verificado | Observação |
|---|---|---|
| FR-6300 a FR-6303 | `tests/unit/ocupacao/test_destinacao_dominio.py`, `tests/interface/test_destinacao_na_ocupacao.py`, `tests/unit/interface/test_andamento_situacoes.py` | uma conta só para ocupação, Centro e convocação; onde a vaga não sai, a frase diz por quê, sem botão |
| FR-6304 | `tests/unit/ocupacao/test_destinacao_dominio.py`, `tests/integration/ocupacao/test_condicao_do_esgotamento.py` | V-1, V-2, V-4 e V-5, no Edital silente e com a reversão declarada |
| FR-6305 | — | bloqueada pela D-015: nenhuma regra do saldo foi escrita |
| FR-6306 e FR-6307 | `tests/unit/ocupacao/test_destinacao_dominio.py`, `tests/integration/ocupacao/test_condicao_do_esgotamento.py` | resultado provisório, recurso, reavaliação determinada e a nova eliminação (`test_destinacao_e_a_publicacao.py`), chamada em curso, ampla sem aceite, apuração obsoleta |
| FR-6308 a FR-6314 | `tests/integration/ocupacao/test_destinacao.py`, `tests/integration/ocupacao/test_acrescimo_no_perfil.py`, `tests/interface/test_destinacao_na_ocupacao.py` | o ato, a conferência e as recusas; no acréscimo, a reversão publicada e a transcrita |
| FR-6315 e FR-6316 | `tests/integration/ocupacao/test_condicao_do_esgotamento.py`, `tests/integration/ocupacao/test_destinacao.py`, `tests/test_gravacao_da_destinacao.py` | por esgotamento; por saldo a apuração ainda cede |
| FR-6317 a FR-6319 | — | **não entrou**: a passagem entre cotas é da `158`, à espera do usuário |
| FR-6320 a FR-6327 | `tests/integration/ocupacao/test_nao_preenchida.py`, `tests/interface/test_destinacao_na_ocupacao.py`, `tests/unit/ocupacao/test_apuracao_com_nao_preenchida.py`, `tests/unit/ocupacao/test_vaga_nao_preenchida_append_only.py` | Edital silente, linha geral, fundamento obrigatório, recusa onde o Edital declara a reversão; o relatório e a página pública da FR-6326 são da próxima entrega |
| FR-6328 a FR-6331 | `tests/interface/test_conducao_do_marco.py` | **não entrou** o gesto próprio; a condução do marco leva a lista vazia com as outras até a publicação |
| FR-6332 e FR-6333 | `tests/integration/ocupacao/test_destinacao_no_sorteio.py` | a lista de sorteio sem relação, com a prova na relação da ampla, e o aviso no Centro; também a que a Etapa de habilitação esvaziou |
| FR-6334 a FR-6336 | `tests/integration/ocupacao/test_desfazimento_da_nao_preenchida.py`, `tests/integration/ocupacao/test_desfazimento_da_destinacao.py`, `tests/interface/test_destinacao_na_ocupacao.py` | os dois desfazimentos, com e sem chamada dependente |
| FR-6337 a FR-6339 | `tests/portal/test_destinacao_na_selecao.py` | a página pública e o relatório, sem PDF novo |
| FR-6340 | — | **não entrou**: a citação no fundamento da chamada |
| FR-6341 e FR-6342 | `tests/integration/ocupacao/test_nao_preenchida.py`, `tests/integration/ocupacao/test_destinacao.py`, `tests/interface/test_destinacao_na_ocupacao.py` | permissão e reprodução dos dois atos |
| FR-6343 | `tests/integration/classificacao/test_previa_por_recorte_equivale_ao_oficial.py`, `tests/integration/sorteios/test_previa_do_sorteio_equivale_ao_oficial.py`, `tests/interface/test_previa_por_recorte.py`, `tests/interface/test_previa_do_sorteio.py` | por esgotamento, o lado oficial é a conta da destinação |
| FR-6344 | `tests/test_vocabulario_da_ocupacao.py` | |
| UX-600 a UX-602 | `tests/interface/test_destinacao_na_ocupacao.py`, `tests/unit/interface/test_andamento_situacoes.py`, `tests/test_vermelho_da_confirmacao.py` | a conferência da destinação confirma na cor comum, e a dos desfazimentos, em vermelho |
| UX-603 | — | **não entrou**: a limitação da passagem entre cotas |
| SC-2100 | `tests/interface/test_destinacao_na_ocupacao.py` | a declaração, com uma confirmação, tira a providência da PPP |
| SC-2101 | `tests/interface/test_destinacao_na_ocupacao.py` | |
| SC-2102 | `tests/integration/ocupacao/test_nao_preenchida.py`, `tests/integration/ocupacao/test_destinacao.py` | |
| SC-2103 | `tests/test_gravacao_da_destinacao.py` | |
| SC-2104 e SC-2106 | `tests/integration/ocupacao/test_condicao_do_esgotamento.py`, `tests/integration/ocupacao/test_destinacao.py`, `tests/integration/ocupacao/test_desfazimento_da_destinacao.py` | V-1, V-2 e V-4; S-1 a S-4 esperam a D-015 |
| SC-2105 | `tests/interface/test_conducao_do_marco.py` | nenhuma confirmação é só da lista vazia, conduzindo o marco |
| SC-2107 | — | **não entrou**, com a passagem entre cotas |
| SC-2108 | — | roteiro com pessoas, pendente |

A tabela nova é append-only nas duas camadas: `tests/seguranca/test_homologacao_preservada.py` (59
tabelas), `tests/integration/test_database_permissions.py` (percorre `TABELAS_APPEND_ONLY`) e
`tests/unit/ocupacao/test_vaga_nao_preenchida_append_only.py`.

A revisão de 26/12/2026: `tests/integration/ocupacao/test_destinacao_com_duas_cotas.py` (uma cota muda quem
ocupa a outra), `tests/integration/convocacao/test_volta_a_vaga_destinada.py` (o desfecho corrigido depois da
destinação) e `tests/integration/ocupacao/test_destinacao.py` (o quadro retificado depois).

A de 27/12/2026: `tests/integration/ocupacao/test_destinacao_caminhos.py` (a cota esvaziada por cada caminho,
do Centro ao desfazimento, e quem volta a ela depois) e
`tests/integration/resultados/test_espera_pela_verificacao.py` (a vaga que espera a verificação). A revisão
independente do mesmo dia: o mesmo arquivo dos caminhos, `tests/integration/ocupacao/test_destinacao_e_a_publicacao.py`
(a eliminação por publicar) e o aviso em `test_destinacao_com_duas_cotas.py`.
