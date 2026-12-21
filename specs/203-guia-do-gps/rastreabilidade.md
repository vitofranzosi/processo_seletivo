# Rastreabilidade: Guia do GPS

Requisito → onde está → onde se prova. Implementada em 21/12/2026 (branch
`claude/203-implementacao-guia`). `ps/` é
`backend/processo_seletivo/`; `t/` é `backend/tests/guia/`. Os testes: `CAT` = `t/test_catalogo.py`;
`PRO` = `t/test_producao.py`; `CEN` = `t/test_conferencia_nos_cenarios.py`; `DEM` =
`t/test_demonstrativo.py`; `PAG` = `t/test_pagina.py`; `AJU` = `t/test_ajuda_contextual.py`.

| Requisito | Onde | Prova |
|---|---|---|
| FR-10700 | `ps/guia/tutoriais.toml`, `ps/guia/catalogo.py` (sem modelo, R-001) | CAT: o catálogo da release se lê e está vazio |
| FR-10701 | `catalogo._tutorial` (campos obrigatórios) | CAT: falta de cada campo recusada |
| FR-10702 | `catalogo.PAPEIS_DE_VINCULO` + `acessos.catalogo()` (R-003) | CAT: papel fora do vocabulário recusado; DEM |
| FR-10703 | `catalogo` (código) e `treinamento.catalogo` | CAT: cenário inexistente reprova; DEM |
| FR-10704 | `catalogo._passo`; marca « » (R-002) | CAT: rótulos extraídos, « sem », papel de passo fora do tutorial, onze passos |
| FR-10705 | `catalogo` (opcionais) | CAT: tutorial com e sem cada opcional |
| FR-10706 | `catalogo.vocabulario` (R-013) | CAT: jargão e palavra do sistema fora da marca reprovam, dentro passam; nome de ator `treino.*` reprova |
| FR-10707 | `CatalogoInvalido` | CAT: mensagem com número, `id` e campo |
| FR-10708 | a ordem da leitura | PAG: a página na ordem do arquivo |
| FR-10709 | campo desconhecido recusado | CAT: `imagem` e `captura` recusados |
| FR-10710 a FR-10713 | `t/test_catalogo.py`, `t/test_conferencia_nos_cenarios.py` | CAT (rota, papel, cenário, âncora, spec); CEN (rótulo, alcance); DEM (um vermelho por guardião) |
| FR-10714 | `catalogo.disponiveis` | PAG: desligada no ambiente, some da lista, da busca, do filtro e da barra; AJU: some da linha |
| FR-10715 | `t/producao.py` (ambiente mínimo, subprocesso, R-005) | PRO: `VERIFICACAO_POR_VIDEO` declarada reprova; `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` passam |
| FR-10716 | `t/producao.como_em_producao` (exceções com motivo; `AMBIENTE_DE_PRODUCAO` verdadeira e só a entrada substituída) | DEM `test_os_guardioes_no_c08`: «Assistente na página pública» passa com a configuração da suíte e reprova como em produção, sem declaração; `test_sem_a_substituicao_da_entrada_a_sessao_da_suite_cai`; PRO `test_toda_excecao_e_uma_configuracao_com_motivo`, `test_a_marca_de_producao_entra_na_conferencia` |
| FR-10717 | a forma da mensagem (contrato) | DEM: cada vermelho confere a linha |
| FR-10718 | `tutoriais.toml` vazio; `t/tutoriais_de_teste.toml` | CAT: vazio passa; DEM: o demonstrativo não está na release |
| FR-10720 | `navegacao.SECOES` (`_ha_tutorial_disponivel`, R-010); `base.html` (`i-guia`) | PAG `test_sem_tutorial_a_barra_nao_tem_a_entrada_…`, `test_com_tutorial_a_entrada_fica_antes_das_novidades`; `test_shell_da_gestao` (`test_cada_item_tem_icone_…`, `test_os_itens_sao_exatamente_os_destinos_que_abrem`) |
| FR-10721 | `guia_do_gps.filtrar` (R-009) | PAG: acento e maiúscula, todas as palavras, palavras de busca, contagem por papel, sem resultado |
| FR-10722 | a view abre sem filtro e não lê papel da pessoa | PAG: duas identidades, mesma lista; consultas iguais |
| FR-10723 | `guia_do_gps.html` | PAG: a ordem das partes; parte ausente não aparece |
| FR-10724 | `navegacao.secao_da_rota` + `alcanca` (a regra da FR-7412) | PAG: "Abrir a tela" só a quem alcança a seção; tela de Edital sem link |
| FR-10725 | `?abrir=‹id›#tutorial-‹id›` | PAG: abre aberto; `abrir` desconhecido, a página no topo, 200 |
| FR-10726 | a view só lê | PAG: nenhuma escrita (consultas sem `INSERT`/`UPDATE`) |
| FR-10730 a FR-10732 | `interface_extras.passo_a_passo`; `_passo_a_passo.html`; os 16 templates (`COM_A_LINHA`) | AJU `test_a_linha_leva_aos_tutoriais_que_citam_a_tela`, `test_a_tag_esta_uma_vez_no_bloco_escolhido`, `test_toda_tela_com_bloco_de_ajuda_tem_a_linha_uma_vez_e_fora_de_laco`, `test_duas_etapas_da_mesma_rota_sao_telas_diferentes`, `test_com_o_catalogo_vazio_nenhuma_tela_muda`; DEM: a linha no Centro do C08 |
| FR-10740 | `doc/curadoria-do-guia.md` | revisão do PR (a lista da revisão) |
| FR-10741 | `catalogo` (limites, R-013) | CAT |
| FR-10742, FR-10743 | `doc/curadoria-do-guia.md`; o modelo da descrição de PR que o guia traz | revisão do PR; quickstart §3 diz o que os guardiões não provam |
| UX-2400 | `guia_do_gps.html` (`<details>`, componentes da gestão) | PAG; `test_acessibilidade` (classe com regra na folha) |
| UX-2401 | formulário `GET`, sem script; `telas/guia-do-gps.css` | PAG: busca e filtro pela própria página; quickstart §4 (375 px) |
| UX-2402 | as « » mostradas como estão | PAG |
| UX-2403 | `.passo-a-passo` na folha comum, só espaço | AJU; `test_acessibilidade` |
| SC-4500 | DEM | um vermelho por tipo de reprovação |
| SC-4501 | PRO | a cada PR |
| SC-4502 | PAG, CAT | catálogo vazio: sem entrada, suíte verde |
| SC-4503 | PAG; `t/../interface/test_novidades.py` (a barra a zero consultas) | `django_assert_num_queries` |
| SC-4504 | AJU | contagem dos blocos recolhidos de ajuda antes e depois |
| SC-4505 | validação da primeira leva (GUIA-2) | fora desta entrega |
| SC-4506 | `doc/curadoria-do-guia.md` | uma pessoa que não escreveu o guia escreve um tutorial de teste (fora desta entrega, na primeira leva) |
