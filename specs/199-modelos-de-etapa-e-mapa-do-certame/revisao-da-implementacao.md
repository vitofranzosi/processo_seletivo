# Revisão da implementação (199) — 20/12/2026

A implementação está na branch `claude/199-implementacao-modelos-e-mapa`, sobre a da spec. Este
documento traz as evidências, confere o resultado contra a v3 aprovada, os requisitos e os critérios
de sucesso, e lista o que fica para aprovação. A **validação com os elaboradores não aconteceu**, e
nada aqui a substitui (FR-10139).

## Evidências

| O quê | Resultado |
|---|---|
| Suíte inteira contra PostgreSQL (4 workers, `make test-pg DB_NAME=ps_199`, sozinha no cluster) | 24 430 passaram, 45 foram pulados e 1 falhou: o guardião da `066`, que trata como tela de aviso todo template com "aviso" no nome. O parcial foi renomeado para `_estado_do_modelo.html`, e o guardião e as varreduras voltaram a passar: 1 564 casos, com os testes novos |
| Testes novos | domínio, 28 (`tests/unit/editais/test_modelos_de_etapa.py`); cartão e gravação, 23; Novo Evento, 6; mapa, 10; submissão, 3; script, 5 (`node --test`) |
| Lint | `ruff check` e `ruff format --check` sem achado |
| Navegador (banco `ps_199`, `seed_demo`, Edital 76/2027 em elaboração, como `ana.elaboradora`) | o roteiro do [quickstart](quickstart.md), a 1280 px e a 375 px. As capturas estão em [`capturas/`](capturas/) |

### O que o navegador encontrou, e foi corrigido

1. Editar a nota mínima tirava a marca de sugestão da forma de conclusão: o campo mora dentro do
   grupo.
2. A marca "a completar" não saía do campo depois de completado.
3. No mapa, a decisão pendente aparecia duas vezes no mesmo ponto: como *a confirmar* e como aviso
   "Impede".
4. O resumo do marco tinha sete frases, contra "uma linha" da FR-10128. As frases do documento foram
   para um bloco recolhido, "O que o Edital diz deste marco".
5. As colunas do mapa herdavam `display:flex` de uma regra comum e desalinhavam.
6. As cinco trocas de modelo ocupavam o aviso. Foram para "Escolher outro modelo", como na v3.

## Conferência contra a v3

| Da v3 | Na implementação |
|---|---|
| Uma linha por modelo, e "Em branco" por último | igual ([captura 1](capturas/01-painel-dos-modelos.jpg)) |
| Três estados, com o aviso "Confirme / Complete" e "Ir ao campo" | igual. O "Ir ao campo" leva o foco ao campo ([captura 2](capturas/02-cartao-da-entrevista.jpg)) |
| "Elimina quem ficar abaixo da nota mínima?" sem resposta | igual |
| A verificação abre como "Verificação da autodeclaração", com os efeitos sem resposta | igual ([captura 3](capturas/03-cartao-da-verificacao.jpg)) |
| "Novo Evento neste Cronograma" no Evento da Etapa | igual. O término é opcional (R-011 corrigiu o protótipo) |
| Mapa em três colunas, seis publicações e avisos no ponto | igual ([capturas 4 a 6](capturas/)) |
| A verificação antes do marco, no mapa de heteroidentificação | **diverge**: a `jornada()` põe o marco depois da última Etapa que ele enumera, e a verificação, que ele não enumera, vem depois dele. O mapa segue a `jornada()` (SC-3905) |
| "Agenda publicada pela comissão" na entrevista | **diverge**: a composição não declara agenda, e o mapa só mostra a convocação própria da `185` (R-011) |
| Aviso "a agenda desta Etapa não poderá ser montada" | **não entra**: não há essa verificação no GPS (D-009, R-011) |

## Rastreabilidade

| Requisitos | Onde | Teste |
|---|---|---|
| FR-10100, FR-10101, FR-10104, FR-10109 | `editais/domain/modelos_de_etapa.py`, `_painel_dos_modelos.html` | `test_o_catalogo_tem_os_seis_modelos…`, `test_os_modelos_so_usam_campos…`, `test_o_painel_oferece_os_sete_comecos…` |
| FR-10102, FR-10141, SC-3900 | `editais/models/modelos_de_etapa.py`, `editais/0038` | `test_o_contexto_nao_entra_no_conteudo`, `test_a_etapa_de_modelo_e_igual_a_etapa_em_branco` |
| FR-10103, FR-10105, FR-10107, FR-10108, FR-10110 | `interface/modelos_de_etapa.py`, `_estado_do_modelo.html`, `_etapa.html` | `test_o_fragmento_de_cada_modelo_abre_preenchido…`, `test_a_verificacao_nasce…`, `test_os_valores_sugeridos…` |
| FR-10106 | `fragmento_etapa` | `test_em_branco_e_o_cartao_de_hoje` |
| FR-10111, FR-10112, FR-10116 | `_etapa.html`, `forms.ler_etapas` | `test_a_pontuada_de_modelo_pergunta…`, `test_nao_e_resposta…`, `test_a_decisoria_de_modelo…` |
| FR-10113, FR-10114, FR-10142, SC-3901 | domínio, `forms._do_modelo`, `modelos-de-etapa.js` | `test_toda_decisao_visivel…`, `test_a_confirmacao_vale_no_contexto…`, `test_mudar_as_modalidades…`, `test_recarregar_e_mudar…`, os do script |
| FR-10115, FR-10117, FR-10118, FR-10119, FR-10143, SC-3902 | `publish_edital.submit_edital`, `views._pendencias` | `test_submissao_com_confirmacao_pendente.py`, `test_o_rascunho_grava_sem_resposta…` |
| FR-10144 | `mapa_do_certame._destino_da_etapa` | `test_o_efeito_pendente_aparece_a_confirmar…`, `test_a_pendencia_da_decisao_nao_se_repete…` |
| FR-10120 a FR-10125, FR-10145, SC-3910 | `forms._evento_novo_da_etapa`, `com_eventos_da_publicacao_propria` | `test_novo_evento_da_etapa.py` (6 casos) |
| FR-10126 a FR-10135, FR-10146, SC-3905 a SC-3907 | `interface/mapa_do_certame.py`, `_mapa_do_certame.html` | `test_mapa_do_certame.py` (10 casos); o guardião do marco sem corte (`test_perfil_sem_corte.py`) |
| FR-10148 | `validation._etapa_classificatoria_fora_dos_marcos`; o resumo em `RESUMO_DAS_REPETIDAS` | `test_etapa_classificatoria_fora_dos_marcos.py` (10 casos); `test_a_classificatoria_fora_dos_marcos_aparece_no_ponto_e_no_que_falta` |
| FR-10136, FR-10137, FR-10147, SC-3909 | `compor_etapas.html`, `compor_cronograma.html` | `test_as_entradas_novas_do_como_preencher`; o guardião da FR-428 continua verde |
| UX-1800 a UX-1804 | as folhas `compor-etapas.css`, `compor-revisao.css` e `gestao/telas.css` | `test_acessibilidade.py` (classe com regra), a verificação no navegador a 375 px |
| FR-10139, SC-3903, SC-3904, SC-3908 | — | **pendentes**: a sessão com os elaboradores |
| FR-10140 | a seção "Operação e ajuda" do `plan.md` | — |

## O que fica para aprovação

1. **A sessão com os elaboradores** (`Q-VAL-1` a `Q-VAL-8`; SC-3903, SC-3904 e SC-3908). Ela precede
   a integração definitiva. O que ela mostrar volta à spec antes do merge.
2. **As duas divergências do mapa com o protótipo** (tabela acima). As duas seguem a regra do GPS e
   não o desenho; se o usuário quiser o desenho, é regra nova, e não escopo desta spec.
3. **A ordem de integração**: #655 (estudo), #656 (spec), e depois esta implementação. A migration
   `editais/0038` cria tabela e não toca linha existente.
4. **Depois do merge**, pelos padrões do projeto e não antes: a nota das Novidades, pela curadoria —
   que só aceita nota de PR já na `main` — e a seção da composição na Visão do Sistema.

## Oportunidades de UI/UX do teste visual (21/12)

Oito oportunidades estão em [oportunidades-de-ux.md](oportunidades-de-ux.md):
- as sete de polimento foram implementadas a pedido do usuário, em 21/12, com teste;
- a que pedia regra nova, a advertência para a Etapa classificatória que nenhum marco enumera, o
  usuário aprovou em 21/12, e virou a FR-10148: nasce na validação, ao lado da Etapa sem Evento, e o
  mapa a recebe no ponto da Etapa como recebe as outras.

O defeito do mesmo teste, os efeitos escondidos na pontuada de modelo, foi corrigido no `d336daae`,
com guardião.

## Achados, como registro e não escopo

- **Sem JavaScript**, quem responde a uma decisão desenhada pendente **e** muda o contexto no mesmo
  envio confirma a resposta no contexto novo (R-005). Com o script, isso não acontece.
- A API do rascunho (`PUT /draft`) não carrega o contexto: a mudança de contexto feita por ela deixa a
  decisão pendente, e só a interface a resolve.
- "Quem participa" nomeia a última Etapa eliminatória anterior. É a configuração dita em palavras, e
  não a regra de participação do motor. O protótipo dizia "não verificado no motor", e a construção
  manteve essa distância.
- No cartão, a caixa "Admite vídeo gravado pelo candidato" aparece fora de alinhamento a 1280 px
  ([captura 1](capturas/01-painel-dos-modelos.jpg), no alto). O defeito é anterior a esta feature.
