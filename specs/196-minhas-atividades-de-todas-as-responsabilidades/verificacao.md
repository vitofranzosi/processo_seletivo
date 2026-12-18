# Verificação: Minhas atividades de todas as responsabilidades (196)

O que se conferiu fora da suíte, e o que não se conferiu.

## Incremento A (PR #639)

- Na página real (cópia do banco da auditoria, `treino.presidencia`, 28 atos em 16 Editais), em 1440,
  1366, 1280, 1024, 390 e 375 px: sem rolagem lateral, sem texto transbordando, arranjos de cinco,
  quatro e empilhado nas larguras certas, coluna da data alinhada, nenhuma violação de CSP.
- O teste de larguras no navegador (`tests/navegador/test_larguras_de_minhas_atividades.py`) pula sem o
  grupo `navegador`; passou na CI do #639.

## Incremento B (PR #640)

- Suíte inteira local, contra PostgreSQL: 24017 passaram, 45 pulados, nenhuma falha (17/12).

## Incremento D — a medição (T051, FR-9848)

- Na cópia do banco da auditoria (`ps_196_visual`), com um Elaborador da unidade: 21 Editais publicados,
  **2181 consultas** para derivar todos (≈104 por Edital), nenhum com saída por Retificação naquele
  momento. A classificação e as alternativas estão no R-012 do [research](research.md). **Decidido
  pelo usuário em 18/12: manter no Centro** — o Elaborador não recebe a saída em Minhas atividades.

## As linhas 9 e 87 (18/12, autorizadas pelo usuário)

- **Custo da linha 9**, em `tests/performance/test_minhas_atividades_em_escala.py`, consultas por Edital
  presidido: sorteio 24, pontuação 33, convocação 128 — os mesmos de antes. A leitura à parte das
  alocações dava 34 na pontuação, acima do teto; a medição e a alternativa adotada estão no R-021.
- **Custo da linha 87**: para quem elabora, uma consulta para a unidade, com 1 e com 6 rascunhos
  (`test_os_rascunhos_da_unidade_custam_uma_consulta_qualquer_que_seja_o_numero`); para a presidência
  sem rascunho, nenhuma (`test_a_presidencia_sem_rascunho_nao_paga_a_leitura`), e os tetos por Edital
  presidido ficam em 24, 33 e 128; nenhuma com a chave desligada. A primeira versão levava o sorteio a 25
  e a pontuação a 34 (R-022).
- **Não percorridas no navegador.** O C03, em que a rastreabilidade situa a linha 9, não foi carregado;
  nenhum cenário traz comunicado em rascunho.

## As linhas 20 a 22 (18/12, decididas pelo usuário)

- **Custo**, consultas por Edital presidido: 24, 33 e 128, os mesmos de antes; a `cadeia` lida à parte
  dava 25 e 34, acima dos tetos (R-023). O Publicador continua com o mesmo termo constante com 1 e com
  30 Editais sem trabalho.
- **Pela página**, em `tests/interface/test_minhas_atividades_inscricoes.py`: a sequência com análise
  (recebidas; recebidas e preliminar; a homologação em "Aguardando prazo"), a homologação direta sem
  análise que some quando publicada, e quem não publica sem a linha.
- **Contra PostgreSQL**, nos diretórios afetados (interface, unit/interface, performance, treinamento,
  divulgação, avaliações, resultados, supervisão, comunicados, Novidades, citações): 8834 passaram, 1
  pulado, nenhuma falha.
- **Não percorridas no navegador**; nenhum cenário de treinamento foi carregado.

## Não conferido

- Zoom de 125% e 150% e a barra lateral recolhida (UX-1507).
- Validação com pessoas (SC-3609): pedida pelo usuário em 18/12, com o roteiro em
  [validacao-com-a-equipe.md](validacao-com-a-equipe.md). **Aberta até o retorno das pessoas**.
- Os cenários da CEN-1 existem em parte: o C21 (linha 41, "Impedidas" com quem resolve), o C22
  (linha 38) e o C23 (linha 39, "Aguardando prazo" do Publicador) entraram em 18/12, com
  `tests/integration/treinamento/test_minhas_atividades_nos_cenarios.py`. O SC-3600 continua parcial,
  com as demais linhas da coluna "Falta (CEN-1)" da [rastreabilidade](rastreabilidade.md).
