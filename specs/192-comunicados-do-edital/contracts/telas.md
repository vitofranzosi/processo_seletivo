# Contratos: as telas e os wireframes revistos

Revistos contra o §9 da auditoria, o design system migrado (`172`, `175`) e as telas da `187`. As
mudanças em relação à auditoria estão em [plan.md](../plan.md), em *Revisão dos wireframes*. Os
componentes citados são os da folha comum da gestão (research T-020). **Nenhuma tela mostra suspensão
como ação.**

Convenções:

- `[ Botão ]` é o principal, e `[ Botão ]·` é o secundário;
- `link →` é link;
- `‹…›` é conteúdo variável.

---

## 1. Centro do Edital: o cartão "Documentos publicados"

**Quem tem as duas permissões, com comunicados e um rascunho.**

```text
┌ Documentos publicados ─────────────────────────────────────────┐
│ Publicação original nº 1                         07/04/2026    │
│ Retificação nº 2 · o que mudou →                 21/07/2026    │
│                                                                │
│ Comunicados                                                    │
│ Comunicado nº 3 — Aula inaugural                 24/08/2026    │
│ Comunicado nº 2 — Orientações para o AVA         09/06/2026    │
│ Comunicado nº 1 — Manutenção dos sistemas        27/01/2026    │
│   Sem efeito pelo Comunicado nº 2                              │
│ Todos os comunicados (7) →                                     │
│ 1 rascunho de comunicado · continuar →                         │
│                                                                │
│ [ Novo comunicado ]·                                           │
│ Publicação das convocações →                                   │
└────────────────────────────────────────────────────────────────┘
```

**As variações:**

| Situação | O que muda |
|---|---|
| Só publica | Sem "Novo comunicado". A linha dos rascunhos continua ("1 rascunho aguardando publicação · abrir →") |
| Nenhuma das duas | Só a lista dos publicados e o link. Sem linha de rascunhos e sem botão |
| Nenhum comunicado, pode elaborar | A sublista some; fica "[ Novo comunicado ]·" e "Comunicados do Edital →" |
| Nenhum comunicado, não pode elaborar | Nada da seção "Comunicados" (o cartão é o de hoje) |
| Edital cancelado | Os publicados continuam; sem botão; rascunhos com "descartar" apenas |
| Chave desligada (produção antes de L-1 e L-2) | O cartão é o de hoje |

- **Muitos comunicados**: sempre três, e o total no link (FR-9466).
- **No cartão vizinho, "Ações e consultas do Edital"** (R2, UX-1211): a lista de links que já tem
  "Avisos aos candidatos" ganha "Comunicados do Edital", e os dois passam a dizer o canal, lado a lado:

  ```text
  Avisos aos candidatos — e-mail sobre um resultado ou chamada →
  Comunicados do Edital — informação na página pública →
  ```

  É o lugar em que as duas palavras se encontram, e é nele que a diferença precisa estar escrita.
- **O que não muda**: a linha "Conteúdo imutável. Correções ocorrem por Retificação" não cita o
  comunicado. Quem lê aquela linha quer corrigir, e apontar ali o comunicado convidaria exatamente o uso
  como Retificação informal.
- **Acessibilidade**: "Comunicados" é `h4` dentro do cartão. A marca "Sem efeito" é texto, em linha
  própria, sem cor como único sinal.

## 2. Comunicados do Edital (listagem)

```text
Edital 28/2026 › Comunicados do Edital

Comunicados do Edital
Ficam na página pública do Edital, entre os documentos. Informam; não alteram o Edital.
                                                              [ Novo comunicado ]·

Rascunhos
┌──────────────────────────────────────────────────────────────────────┐
│ Orientações aos remanejados                                          │
│ alterado por ana.elaboradora em 16/12/2026 14:02                     │
│ continuar →   descartar                                              │
├──────────────────────────────────────────────────────────────────────┤
│ (sem título)                                                         │
│ alterado por bruno.presidente em 16/12/2026 13:40                    │
│ continuar →   descartar                                              │
└──────────────────────────────────────────────────────────────────────┘

Publicados
 Nº  Título                         Publicado em  Autoridade responsável  Situação
 3   Aula inaugural                 24/08/2026    Diretora-Geral do Cefor  —          PDF · detalhes →
 2   Orientações para o AVA         09/06/2026    Diretora-Geral do Cefor  —          PDF · detalhes →
 1   Manutenção dos sistemas        27/01/2026    Diretora-Geral do Cefor  Sem efeito (nº 2)  PDF · detalhes →
```

- **Estado vazio**: "Nenhum comunicado publicado neste Edital. Um comunicado informa os candidatos sobre
  o que não muda o Edital: aula inaugural, início das aulas, acesso ao ambiente virtual,
  indisponibilidade de sistema." Quem só publica não vê o botão; vê a frase da UX-1203.
- **Rascunhos concorrentes**: cada um com autor e instante. Não há trava de edição; a gravação concorrente
  é recusada (FR-9453).
- **Celular**: a tabela vira lista de cartões (rótulo: valor), no padrão `.rolavel-no-estreito` das
  telas de tabela.
- **Situação "—"**: lida como "Publicado" pelo leitor de tela (`aria-label`), sem a palavra visível.

## 3. O comunicado: escrever, conferir e publicar numa página só

**Refinamento R1 (16/12), no padrão do aviso aos candidatos.** O aviso (`066`, `aviso_previa.html`) e
as telas de conferir da agenda e da convocação já fazem assim: o texto, a prévia abaixo, as
consequências e a confirmação numa página. Elaboração, prévia e confirmação em três telas seria o fluxo
mais longo da gestão para o ato mais simples, contra a decisão de 16/12 ("a experiência não deve ser
burocrática"). A prévia continua obrigatória e assinada (FR-9429, FR-9452). O que some são duas
navegações.

```text
Edital 28/2026 › Comunicados do Edital › Rascunho

Novo comunicado
Fica na página pública do Edital, entre os documentos. Não é e-mail: para avisar candidatos de
um resultado ou chamada, use o aviso.

┌ aviso ─────────────────────────────────────────────────────────────────────────────┐
│ Um comunicado informa: não muda prazo, data, vaga, requisito, resultado nem         │
│ situação de candidato. O GPS não tem ato de suspensão: um comunicado não            │
│ interrompe as inscrições. Não escreva nome nem CPF de candidato; o publicado        │
│ não se apaga.                                                                       │
│ ▸ Qual é o caminho de cada alteração                      (recolhido; R3, UX-1201)  │
│     • data, prazo, vaga, requisito ou critério — Retificação →  (link só a quem a elabora)
│     • resultado — publicar o resultado de novo, com o motivo                        │
│     • entrevista ou prova — Agenda da Etapa                                         │
│     • fim do Edital — encerramento ou cancelamento                                  │
└─────────────────────────────────────────────────────────────────────────────────────┘

Título *                                                          até 150 caracteres
[ Aula inaugural                                                                   ]

Texto *                                                          até 6.000 caracteres
┌──────────────────────────────────────────────────────────────────────────────────┐
│ A aula inaugural será no dia 03/09/2026, às 19h, pelo canal do Cefor:            │
│ https://www.youtube.com/@cefor                                                    │
│                                                                                  │
│ • Quem tem matrícula homologada recebe o acesso ao AVA até 02/09.                │
│ • Dúvidas: coordenacao@cefor.ifes.edu.br                                         │
└──────────────────────────────────────────────────────────────────────────────────┘
Linha em branco separa parágrafos. Linha que começa com "•" ou "-" vira item.
Endereços web e de e-mail viram link.

Autoridade responsável *        (include _escolha_da_autoridade.html)
(•) Diretora-Geral do Cefor — Fulana de Tal
( ) Diretor de Ensino — Beltrano
O documento identifica a autoridade responsável. O GPS não assina documentos digitalmente.

[ Guardar e ver a prévia ]·   Descartar                     (só para quem elabora)

── Prévia ─────────────────────────────────────── (aparece depois de guardar) ──
Comunicado nº 3 — Edital nº 28/2026 · abrir a prévia em PDF →
‹o texto, renderizado pelos mesmos blocos da página pública›
Este comunicado tem caráter exclusivamente informativo …
Vitória, ‹data de hoje› · Fulana de Tal, Diretora-Geral do Cefor

Na página pública, em "Edital e documentos":
  Comunicado nº 3 — Aula inaugural                    ‹data de hoje›

Endereços sem link no PDF (longos demais para uma linha; na página são clicáveis):
  • https://…

── Publicar ───────────────────────────────────────────── (só para quem publica) ──
┌ consequencias irreversivel ────────────────────────────────────────────────┐
│ Este ato não pode ser desfeito. O Comunicado nº 3 — Aula inaugural fica na  │
│ página pública do Edital nº 28/2026, com a data de hoje (‹dd/mm/aaaa›) e a  │
│ autoridade responsável, Fulana de Tal, Diretora-Geral do Cefor. Para        │
│ corrigir depois, publique um comunicado que torne este sem efeito.          │
└─────────────────────────────────────────────────────────────────────────────┘
[✓] Declaro que este comunicado apenas informa: não altera prazo, data do
    Cronograma, vaga, requisito, critério, resultado nem situação de candidato. *

[ Publicar o comunicado ]
```

**Como a página se comporta**

- **Um formulário, dois botões**, como o aviso: `acao=previa` grava o rascunho e mostra a prévia;
  `acao=publicar` confere a assinatura da prévia que está na página e publica. Sem prévia gravada, o
  bloco "Publicar" não aparece.
- **Mudou o texto depois da prévia**: o botão de publicar fica desabilitado até "Guardar e ver a
  prévia" de novo. A mudança é percebida por script, com degradação: sem script, o servidor recusa com
  `previa_desatualizada` e mostra a prévia nova.
- **Prévia desatualizada no servidor** (outro comunicado publicado no meio): "Outro comunicado foi
  publicado neste Edital depois da sua prévia, e este passaria a ser o nº 4. Confira a prévia abaixo."
  A prévia nova já vem na página.
- **Avisos** (UX-1210): uma lista `role=alert` no topo, com o foco movido para ela e cada item ligado ao
  campo. Com aviso de CPF ou de caractere, o bloco "Publicar" mostra "A publicação será recusada
  enquanto houver: ‹avisos›", e o botão fica desabilitado.
  - "Texto, linha 4: parece haver um CPF (***.456.789-**). Retire-o ou, se for outro número, escreva-o
    com a pontuação habitual dele."
  - "Título: o caractere ≥ não pode sair no documento. Troque por 'maior ou igual a'."
- **Gravação concorrente**: "Este rascunho foi alterado por ana.elaboradora às 14:02, depois que você o
  abriu. O seu texto está abaixo; copie o que quiser manter e recarregue o rascunho."
- **Sucesso**: volta ao Centro com `p.sucesso` (`role=status`): "Comunicado nº 3 publicado. Ver na
  página pública →".

**As variações por permissão** (UX-1203)

| Quem | O que a página mostra |
|---|---|
| Elabora e publica | Tudo, como acima |
| Só elabora | Os campos, "Guardar e ver a prévia", "Descartar" e a prévia. No lugar do bloco "Publicar": "A publicação é feita por quem tem a permissão de publicar comunicados neste Edital." |
| Só publica | Título, texto e autoridade em leitura, com "Só quem elabora comunicados altera o texto". A prévia vem já montada ao abrir, e o bloco "Publicar" também. A autoridade é escolhível, porque a escolha é de quem publica |

- **Unidade sem autoridade habilitada**: no lugar dos rádios, "A unidade não tem autoridade habilitada
  para publicar. Quem mantém as autoridades da unidade pode cadastrá-la." Sem link para quem não tem
  `autoridade:gerir`. O bloco "Publicar" não aparece.
- **Celular**: uma coluna. A prévia vem depois do formulário, e o bloco "Publicar" por último. Os
  botões empilham, o principal primeiro, sem `nowrap` (UX-1208).
- **A prévia é HTML**, com o link para o PDF com a marca. O painel do app não exibe PDF embutido, e o
  leitor de tela lê o HTML.

## 4. (Reservada)

A prévia era uma tela própria. Desde o R1, é um bloco da §3.

## 5. (Reservada)

A confirmação era uma tela própria. Desde o R1, é um bloco da §3.

## 6. Detalhe

```text
Edital 28/2026 › Comunicados do Edital › Comunicado nº 1

Comunicado nº 1 — Manutenção dos sistemas
Sem efeito desde 09/06/2026, pelo Comunicado nº 2 →
Motivo: "Os sistemas voltaram; a orientação anterior não vale mais."

Publicado em            27/01/2026 10:42
Publicado por           carla.publicadora
Autoridade responsável  Fulana de Tal, Diretora-Geral do Cefor
Documento               PDF → · SHA-256 3f9a…c21 (completo ao passar o foco)
Declaração registrada   "Declaro que este comunicado apenas informa: …" — carla.publicadora, 27/01/2026 10:42
Página pública          ver →

[ Tornar sem efeito ]·      (só enquanto não está sem efeito; para quem elabora ou publica)
Histórico deste ato →
```

- Num comunicado que só tornou outro sem efeito: sem "Tornar sem efeito" e com a linha "Torna sem efeito
  o Comunicado nº 1 →".
- Num comunicado publicado com o Processo encerrado (G-1, FR-9432): a linha "Publicado com o Processo encerrado".

## 7. Tornar sem efeito

```text
Tornar sem efeito o Comunicado nº 1 — Manutenção dos sistemas

Motivo *                                              de 10 a 1.000 caracteres
[ O texto citava a data errada da aula inaugural.                                 ]
O motivo sai no documento do comunicado que torna este sem efeito, e fica público.

Como corrigir
(•) Publicar um comunicado novo no lugar
    Abre um rascunho com o texto do nº 1, para você corrigir. O nº 1 só fica sem efeito
    quando o novo for publicado.                       (só para quem elabora)
( ) Só tornar sem efeito
    Publica um comunicado curto, gerado pelo GPS:
    "Fica sem efeito o Comunicado nº 1, «Manutenção dos sistemas», publicado em
    27/01/2026. Motivo: …"                             (só para quem publica)

[ Continuar ]       Voltar ao comunicado →
```

- **Continuar**: com substituto, cria o rascunho e abre a página da §3. Sem substituto, a mesma página do
  sem efeito mostra, abaixo do motivo, a prévia do texto gerado e o bloco "Publicar" da §3, **sem
  rascunho gravado**. Desistir ali não deixa nada para trás.
- **Só uma das permissões**: só a opção dela, sem rádio, com a frase do que acontece.
- **Rascunho de substituto cujo alvo já ficou sem efeito** (FR-9458): na elaboração, o aviso "O
  Comunicado nº 1 já foi tornado sem efeito pelo Comunicado nº 4." Abaixo dele, o botão "[ Publicar como
  comunicado comum ]·", que desliga do alvo, e "Descartar".
- **Ambas indisponíveis** (Edital cancelado): a ação não aparece.

## 8. Página pública: "Edital e documentos"

```text
Edital e documentos
Comunicado nº 3 — Aula inaugural                                  24/08/2026
Comunicado nº 2 — Orientações para o AVA                          09/06/2026
Comunicado nº 1 — Manutenção dos sistemas                         27/01/2026
   Sem efeito desde 09/06/2026 — veja o Comunicado nº 2
Retificação                                                       21/07/2026
   ▸ O que mudou (2)
Prorrogação da validade nº 1 — até 13/07/2028 (PDF, baixar)       13/07/2027
Edital de abertura                                                07/04/2026
ANEXO I — CRONOGRAMA (PDF, baixar)
```

- É a mesma lista, na mesma ordem. O item do comunicado é link para a **página do comunicado**, e não
  para o PDF.
- A seção aparece também com um único ato normativo, se houver comunicado (FR-9470).
- Não há destaque no cabeçalho (FR-9472).

## 9. Página pública do comunicado

```text
‹Nome da seleção› › Comunicado nº 1

┌ (só se sem efeito) ────────────────────────────────────────────────┐
│ Sem efeito desde 09/06/2026, pelo Comunicado nº 2 →                 │
│ Motivo: "Os sistemas voltaram; a orientação anterior não vale mais."│
└─────────────────────────────────────────────────────────────────────┘

Comunicado nº 1 — Manutenção dos sistemas
Edital nº 28/2026 · publicado em 27/01/2026
Autoridade responsável: Fulana de Tal, Diretora-Geral do Cefor

‹parágrafos›
• ‹itens›
https://… (link sublinhado, endereço visível)

Este comunicado tem caráter exclusivamente informativo e não altera o Edital, o seu
Cronograma nem os atos do processo seletivo.

Baixar o PDF do Comunicado nº 1 (documento original, sem efeito)
← Voltar à seleção
```

- **Celular (375 px)**: o texto na medida do parágrafo do portal. Os endereços quebram com
  `overflow-wrap: anywhere`, sem rolagem horizontal (SC-3209).
- **Links**: só `http`, `https` e `mailto`, com `rel="noopener noreferrer"`. O texto do link é o próprio
  endereço.
- **Edital encerrado ou cancelado**: a página continua (FR-9479). O cabeçalho da seleção diz o estado,
  como hoje.
- **Número inexistente, ou id de rascunho**: 404 (FR-9416).

## 10. Acessibilidade (todas as telas)

- Um `h1` por tela, rótulos ligados aos campos e erros em `role=alert`, com a lista ligada aos campos
  por `aria-describedby`.
- O contador é anunciado em região viva educada, só perto do limite (UX-1204).
- A declaração é `checkbox` com `required` e rótulo completo. O servidor recusa sem ela.
- Nenhuma informação só por cor. Teclado em todos os controles. O `<details>` da orientação é nativo.
- Os guardiões de acessibilidade, de classe com regra e de CSP cobrem as telas novas (SC-3209).
