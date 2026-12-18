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

## Não conferido

- Zoom de 125% e 150% e a barra lateral recolhida (UX-1507).
- Validação com pessoas (SC-3609): pedida pelo usuário em 18/12, com o roteiro em
  [validacao-com-a-equipe.md](validacao-com-a-equipe.md). **Aberta até o retorno das pessoas**.
- Os cenários da CEN-1 existem em parte: o C21 (linha 41, "Impedidas" com quem resolve), o C22
  (linha 38) e o C23 (linha 39, "Aguardando prazo" do Publicador) entraram em 18/12, com
  `tests/integration/treinamento/test_minhas_atividades_nos_cenarios.py`. O SC-3600 continua parcial,
  com as demais linhas da coluna "Falta (CEN-1)" da [rastreabilidade](rastreabilidade.md).
