# Decisão: um nome para cada ato (U2) — 22/12/2026

**Origem.** Achados B7 e B8 da [auditoria de experiência operacional de 17/12/2026](auditoria-experiencia-operacional-2026-12-17.md)
(seção 3.3), e a U2 da Onda 1 do [plano de evolução](auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md).
O plano deixou a escolha dos nomes com o usuário. **Ele os escolheu em 22/12/2026**, ato a ato.

**Forma.** Correção, sem spec própria, como a U1: muda só texto da interface da gestão, sem requisito
novo, sem funcionalidade nova, sem rota, permissão, código de operação, modelo de dado, documento
publicado ou trilha gravada.

## Parte 1 (B7): um nome por ato

O Centro dizia "Classificar a lista", e Minhas atividades, o título e o botão da tela diziam "Emitir a
ordem". Passa a valer um nome só, em toda a gestão.

| Ato | Nome único | Termo do GPS ("no GPS: …") |
|---|---|---|
| Relação | **Congelar a relação** | — (o nome já é o termo; não se repete) |
| Semente | **Obter a semente pública** | observar a extração |
| Ordem | **Classificar a lista** | emitir a ordem |
| Corte | **Definir até onde se chama** | emitir o corte |
| Apuração | **Definir quem ocupa cada vaga** | apurar a ocupação |

Por que dois deles, nas palavras do usuário:

- **"Congelar a relação"** diz o objetivo, que é tornar a lista imutável antes do sorteio. Substitui
  "Fixar os participantes".
- **"Definir quem ocupa cada vaga"**: "Distribuir as vagas entre as listas" sugeria que a comissão
  reparte as cotas, e isso é o Edital que define. A frase de apoio passou a dizer que o GPS aplica a
  regra do Edital e da lei, e que a comissão confere e confirma, mas não escolhe.

"Situação deste recorte", na tela da classificação, passou a "Situação desta lista".

## Parte 2 (B8): o nome diz o canal e o peso

"Aviso" é o e-mail de cortesia, "comunicado" é o texto na página pública, "publicação" é o documento
oficial.

| Antes | Agora |
|---|---|
| Avisos aos candidatos | **Avisos por e-mail aos candidatos** |
| Comunicados do Edital | **Comunicados na página do Edital** |
| "comunicação" da convocação ("Emitir N comunicações e publicar a relação") | **mensagem de convocação** ("Enviar N mensagens de convocação e publicar a relação") |
| Publicação das convocações | **Publicação da lista de convocados** |
| Publicações das inscrições | igual |
| Resultados divulgados | **Publicação dos resultados** |

## Onde os nomes moram

- Os atos: `backend/processo_seletivo/interface/conceitos.py`, `CONCEITOS` (campo `simples`; o termo,
  em `termo`). A providência mostra `Providencia.nome`, que é o mesmo `ato_simples` do Centro; os
  templates dos atos leem `{% nome_do_ato %}` e `{% termo_do_ato %}`. O lote da condução do marco
  (`conducao_do_marco.py`, `NOMES` e `VERBOS`) usa os mesmos nomes.
- As páginas: `conceitos.CANAIS`, lido por `{% nome_da_pagina %}` e por `acoes.py`.
- A mensagem de convocação: as frases da gestão do canal `MENSAGEM`, em
  `backend/processo_seletivo/convocacao/domain/vocabulario_do_canal.py`, que já eram a fonte única.
- O teste: `backend/tests/interface/test_um_nome_para_cada_ato.py` prende a tabela e recusa os nomes
  antigos nos templates da gestão e nas frases do código da interface.

## O que ficou como estava, de propósito

- **A derivação** (`interface/andamento.py`) continua escrevendo o termo do GPS ("Emitir a ordem
  sucessora"). É com ela que as providências se juntam, e é dela que o Centro tira o "no GPS: …". A
  tela lê o nome.
- **O Centro mantém o seu "no GPS: …"** ao lado de cada providência de jargão (FR-4729 da `136`).
  Além dele, o termo aparece só na tela do próprio ato.
- **Os títulos que nomeiam a tela, e não o ato**: "Corte e progressão", "Ocupação de vagas",
  "Sorteio — …" e o nome do marco na classificação. O ato ganhou o nome dentro da tela (botão,
  conferência, mensagem de sucesso, linha "no GPS").
- **O portal**: "Resultados divulgados", na página pública da seleção, é a seção que lista os
  documentos publicados; as frases do canal que o candidato lê ("Comunicação enviada em") também
  ficaram. Regra da U2: o portal só muda quando é o mesmo rótulo de navegação e não há documento.
- **As recusas do domínio da convocação** ("Não há convocação sem comunicação enviada neste recorte")
  e os relatórios (o consolidado tem gêmeo em PDF) continuam dizendo "comunicação".
- **"Comunicação"** como título do campo que diz a forma da convocação (por publicação ou por
  mensagem), na conferência e no histórico: ali a palavra nomeia o canal, e não a mensagem.
- **Os rótulos da trilha** ("Comunicação de convocação emitida") — trilha gravada.

## Registros (não são escopo desta correção)

- **"Página do Edital" tem dois sentidos na gestão.** Desde a `138`, o Centro de Controle é chamado de
  "página do Edital"; agora "Comunicados na página do Edital" usa a expressão para a página pública.
  O detalhe ao lado do link diz "informação pública, para todos", mas a ambiguidade existe e é do
  usuário decidir se mexe.
- **Os textos dos cenários de treinamento** (`treinamento/catalogo.py`, roteiro em
  `doc/cenarios-de-treinamento/`) ainda falam em "emitir a ordem" e "observar a extração" nas
  instruções à equipe. Não são tela do GPS.
- **A nota das Novidades** vem depois do merge, em outro PR.
