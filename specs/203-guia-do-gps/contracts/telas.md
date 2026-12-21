# Contrato: as telas

## A página "Guia do GPS"

- **Rota**: `interface:guia`, em `/gestao/guia`. `GET` só. Toda identidade da gestão; sem identidade,
  a identificação, como as Novidades.
- **Parâmetros**: `q` (busca, texto livre) e `papel` (chave de papel). Inválidos ou ausentes = sem
  filtro. Nunca 404.
- **Barra**: a seção "Guia do GPS", grupo Ajuda, entre "Arquivo de configuração" e "Novidades", ícone
  `i-guia`, só se `disponiveis()` não for vazio (FR-10720, R-010).
- **Formulário** (sem script, UX-2401): campo "Procurar uma tarefa" (`q`), seleção "Papel" com
  "Todos os papéis" e cada papel que algum tutorial disponível declara, com a contagem — "Presidência
  (3)" —, e o botão "Procurar". Com filtro posto, "Limpar".
- **Resultado**: "N tutoriais" (ou "Nenhum tutorial encontrado para ‹q›" com "Limpar a busca e o
  filtro", FR-10721); depois, os tutoriais, cada um um `<details id="tutorial-‹id›">` cujo `<summary>`
  é o título, e o resumo logo abaixo (UX-2400).
- **Dentro do tutorial**, na ordem da FR-10723: "Quem faz" (os nomes dos papéis); "Antes de começar";
  os passos numa `<ol>`, cada um com o texto e "Tela: ‹nome›" — o rótulo da seção da barra quando a
  tela é seção, e então "Abrir a tela" a quem a alcança (FR-10724); as demais não têm a linha "Tela:",
  e o texto do passo diz onde ("no Centro do Edital, em …"); "Depois"; "Pratique no cenário ‹C08› — ‹nome do cenário›";
  "Para entender: ‹link da Documentação›".
- **Endereço de um tutorial**: `/gestao/guia?abrir=‹id›#tutorial-‹id›`. A view põe `open` no
  `<details>` daquele tutorial, e a âncora leva até ele — sem script, e sem depender de o navegador
  abrir `<details>` pela âncora, o que nem todos fazem. `abrir` sem tutorial disponível: a página no
  topo, sem erro (FR-10725). É este o endereço que a ajuda contextual usa, e o que se manda a um colega.
- **Catálogo vazio no ambiente**, pelo endereço: 200, "O Guia ainda não tem tutoriais neste ambiente."
  e o link para a Documentação do Sistema.
- **Folha**: `interface/static/interface/telas/guia-do-gps.css`, pelo bloco `estilo_da_pagina`; nenhum
  estilo nem script no template (CSP).
- **Consultas**: as da moldura, e nenhuma além (SC-4503).

## A linha da ajuda contextual

Dentro de um bloco recolhido que a tela já tem, no fim do conteúdo dele:

```html
<p class="passo-a-passo">Passo a passo no Guia do GPS:
  <a href="/gestao/guia?abrir=‹id›#tutorial-‹id›">‹título›</a>[, <a …>‹título›</a>]</p>
```

Só se houver ao menos um tutorial disponível que cita a rota em algum passo; até três, na ordem do
catálogo (FR-10730). Sem cor, ícone ou selo (UX-2403): a classe só ajusta o espaço, na folha comum da
gestão. Tela sem bloco: nada (FR-10731).
