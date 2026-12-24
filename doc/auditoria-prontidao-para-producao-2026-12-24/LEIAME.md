# Anexos da auditoria de prontidão para produção (24/12/2026)

O relatório é [`../auditoria-prontidao-para-producao-2026-12-24.md`](../auditoria-prontidao-para-producao-2026-12-24.md).
Nada desta pasta é código de produção, e nada dela é importado pelo sistema.

## `prototipo/`

Duas páginas estáticas, para abrir no navegador:

- [`diagnostico-do-ambiente.html`](prototipo/diagnostico-do-ambiente.html) — a página proposta,
  **revista em 24/12/2026 depois do parecer do usuário**: capacidades no topo, veredito que não
  dilui a falha crítica, evidências da infraestrutura e tolerância por rotina, como a spec `222`
  define; **e de novo no mesmo dia, com a spec `224`**: os grupos na ordem da saída do comando, e o
  correio lido pelos cinco degraus da comunicação, em que a mensagem de teste é o terceiro e o
  quarto;
- [`diagnostico-do-ambiente-v1.html`](prototipo/diagnostico-do-ambiente-v1.html) — a primeira
  versão, a que o relatório descreve;
- [`mensagem-de-teste.html`](prototipo/mensagem-de-teste.html) — a confirmação do único teste ativo.

**A moldura é a real.** O HTML da barra lateral e do cabeçalho foi capturado da página de Unidades,
numa sessão de Administrador institucional, na `main` em `2e4eab76a`. O conteúdo usa só classes que a
gestão já tem; o que a tela pediria a mais está em [`diagnostico.css`](prototipo/diagnostico.css).

**`folhas-do-gps/` é uma cópia** das oito folhas comuns da gestão daquele commit, e existe só para o
protótipo abrir sozinho. Ela envelhece: se o design system mudar, copie de novo de
`backend/processo_seletivo/shared/static/shared/tokens.css` e de
`backend/processo_seletivo/interface/static/interface/gestao/`.

**Os dados são ilustrativos.** Os componentes, os limiares e as frases de evidência saem do que a
auditoria encontrou; os números, as datas e os endereços são inventados.

## `poc/`

- [`sondas.py`](poc/sondas.py) — dezessete sondas passivas e de conexão, para medir se cada
  verificação proposta é viável e quanto custa. O cabeçalho diz como rodar e o que ele deixa para
  trás (nada).
- [`recusas_de_producao.py`](poc/recusas_de_producao.py) — conta as rodadas de `manage.py check` até
  as settings de produção carregarem, oferecendo um valor fictício para cada variável recusada.

## `evidencias/`

A saída das duas execuções acima, no banco descartável `ps_diag_1eda42`.

## `capturas/`

Dez capturas do protótipo: `01` a `05` da primeira versão e `06` a `08` da revista, a 1440 px; `09` e `10` dos cinco degraus da spec `224`, a 1440 px e a 375 px.
