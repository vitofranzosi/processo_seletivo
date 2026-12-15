# Auditoria — o Requerimento de Matrícula na jornada do candidato

**Data**: 15/12/2026 · **Base**: `main` em `29278f4c` · **Natureza**: auditoria funcional e de UI/UX,
sem alteração de código do produto.

**Pedido**: verificar o relato de que, em Editais com Requerimento de Matrícula, o candidato salva
o requerimento e não encontra como continuar a inscrição, e precisa do botão Voltar do navegador.
O relato não tinha sido reproduzido, e a causa não estava presumida.

**Método.** Li a spec `029` e as que a revisaram (`115`, `118`), o código do portal e do domínio, e o
histórico do Git. Percorri as jornadas em navegador de duas formas:

1. **À mão**, no painel do app, sobre um banco de demonstração (`seed_demo`, Edital 01/2026, que
   pede o requerimento *na inscrição*), com a candidata de teste `MARIA` das fixtures.
2. **Por roteiro Playwright** ([`roteiro-de-captura.py`](roteiro-de-captura.py)), sobre as fixtures
   da suíte, contra PostgreSQL, a 375, 768 e 1280 px. O roteiro grava, a cada passo, a captura da
   página inteira e um `diario.json` com endereço, títulos, mensagens, links, botões, altura e
   posição das ações. Ele **não é teste da suíte** e **não afirma nada**: registra. Todas as tabelas
   abaixo vêm desses diários, em [`capturas/`](capturas/).

As maquetes da proposta estão em [`maquetes/`](maquetes/), feitas com o `tokens.css` e o
`portal.css` do próprio portal.

**Encaminhamento (15/12/2026).** O usuário aprovou a auditoria e tomou as três decisões da §10:
atualização em ato único, escrita encerrada com a atividade, e retorno à *Sua inscrição* depois do
envio. Elas viraram a [spec 189](../../specs/189-requerimento-na-jornada/spec.md), implementada; a
evidência TO-BE está em [`depois/`](depois/) e o relatório em
[`validacao.md`](../../specs/189-requerimento-na-jornada/validacao.md).

**Como ler a classificação.** Cada achado diz se foi **reproduzido** (visto no navegador), se é
**risco por análise estática** (lido no código, não exercitado) ou **hipótese** (não confirmada).

---

## 1. Diagnóstico executivo

**O relato procede.** Reproduzido no painel e no roteiro, nas três larguras.

**Em que configuração.** No requerimento *na inscrição* (`AT_ENROLLMENT`, o caso dos Editais 77 e
58). Ali, depois de **Enviar requerimento**, o candidato fica na mesma página, agora no estado
*Enviado*, e não há **nenhum** botão e **nenhum** link de continuidade: a página tem 2.705 px a 1280
px e 2.906 px a 375 px, e os únicos links da área principal são os três "corrigir em…" dos dados
conhecidos. A saída visível é o "Minhas inscrições" do cabeçalho; a outra é o Voltar do navegador,
que pede **três** toques. Se houve uma recusa no caminho, como esquecer o aceite, o primeiro toque
cai na página de erro do navegador para reenvio de formulário (`net::ERR_CACHE_MISS`).

**No requerimento *na convocação* (`AT_CALL`) o problema do envio não acontece.** A `118` acrescentou
"Voltar à convocação" ao estado enviado (FR-3752), e o roteiro chegou à convocação por ele. Mas a
mesma ausência de caminho de volta existe **durante o preenchimento** nos dois momentos, e a
convocação tem um problema próprio, mais grave, no "Conferir e atualizar" (RM-06).

**Causa raiz.** O requerimento foi desenhado como **tela autônoma**, que sempre redireciona para si
mesma e não sabe de onde a pessoa veio:

- os três desfechos de escrita redirecionam para a própria rota —
  [`views.py:4600`](../../backend/processo_seletivo/portal/views.py) (guardar),
  [`views.py:4620`](../../backend/processo_seletivo/portal/views.py) (enviar) e
  [`views.py:4464`](../../backend/processo_seletivo/portal/views.py) (atualizar);
- o template só desenha caminho de volta com convocação vigente —
  [`requerimento.html:109`](../../backend/processo_seletivo/portal/templates/portal/requerimento.html)
  no estado enviado, e nenhum no formulário;
- a página não tem o indicador de etapas que as outras três telas da inscrição têm.

Não é regressão. O redirecionamento para si mesma está desde o commit que criou a feature
(`9e9fdafa`, 17/09). A `118` (`ac9760b4`, 04/11) acrescentou a volta só para a convocação, e a
`177` registrou o Requerimento como "fora da jornada" (A-1) e o deixou para spec própria.

**Impacto para o candidato.** Quem acaba de enviar lê "Requerimento de Matrícula enviado" e um
título **Enviado**, sem nenhuma menção de que a inscrição ainda não foi enviada. A frase seguinte
("Se algo mudar e houver convocação…") fala de um futuro que ainda não existe para quem nem se
inscreveu. O desenho induz a pessoa a achar que terminou.

**Há risco de inscrição incompleta involuntária? Sim, e ele é concreto.** A inscrição fica em
rascunho até o fim do período e depois "não pode mais ser enviada". Há dois atenuantes reais. "Minhas
inscrições" diz "Inscrição não enviada" e oferece "Continuar inscrição", e o cartão da inscrição
reconhece o envio na hora ("✓ Enviado"). Os dois só aparecem a quem voltar por conta própria. Não
medi quantos voltam, porque o piloto não tem esse dado. O risco é de abandono, e não de perda de
dado: nada do que foi preenchido se perde.

**Além do relato**, a auditoria achou dois defeitos de estado que não dependem de navegação:

- **RM-06** — no *Conferir e atualizar*, "Salvar a atualização" cria um sucessor **em rascunho**
  que passa a ser o vigente. Quem tinha enviado volta a ver "Preencher Requerimento de Matrícula"
  na convocação. Se a pessoa não terminar, o dossiê da gestão mostra um rascunho, e, pela análise
  estática, a exportação de matrículas recusa a geração do Edital inteiro (SC-149 da `031`).
- **RM-07** — *na inscrição*, o requerimento continua gravável depois do fim do período de
  inscrições, e o cartão continua dizendo "Você não consegue enviar a inscrição sem ele" ao lado de
  "esta inscrição não pode mais ser enviada".

## 2. O que o GPS suporta

| Configuração | Como se declara | Quando abre | Quando fecha a escrita | Correção depois do envio |
|---|---|---|---|---|
| Sem requerimento | `matriculationRequest: null` | nunca; a rota devolve 404 (FR-371) | — | — |
| *Na inscrição* (`AT_ENROLLMENT`) | Edital, na elaboração (FR-368, FR-369) | com o rascunho da inscrição (FR-372) | **não fecha** — ver RM-07 | sucessor, só com chamada em aberto (FR-408, FR-410) |
| *Na convocação* (`AT_CALL`) | idem | convocação vigente sem desfecho (FR-373) | prazo decorrido (FR-374), desfecho (FR-411), Processo final (FR-373) | idem |

**A inscrição exige o requerimento só no primeiro momento.** A recusa é do comando
([`submissao.py:_conferir_o_requerimento`](../../backend/processo_seletivo/inscricoes/application/submissao.py)).
A tela da inscrição a antecipa no cartão
([`_cartao_do_requerimento.html`](../../backend/processo_seletivo/portal/templates/portal/_cartao_do_requerimento.html));
a revisão não (RM-04).

**Os cinco estados de leitura** (FR-405) são derivados, e não coluna:
[`disponibilidade.py`](../../backend/processo_seletivo/requerimentos/domain/disponibilidade.py) →
[`selectors.leitura`](../../backend/processo_seletivo/requerimentos/application/selectors.py) →
[`views._tela_do_requerimento`](../../backend/processo_seletivo/portal/views.py).

**Pontos de entrada do candidato**:

| Onde | Texto | Quando aparece |
|---|---|---|
| Sua inscrição (cartão) | "Preencher o requerimento" / "Conferir o que você enviou" | *na inscrição*, inscrição em rascunho |
| Acompanhamento | "Preencher Requerimento de Matrícula" / "Conferir o Requerimento de Matrícula enviado" | com convocação |
| Convocação | idem, no bloco "O que falta" ou entre as obrigações | com convocação |
| URL direta | `/selecoes/inscricoes/<id>/requerimento` | sempre; 404 sem declaração ou para quem não é titular |

**Nenhuma tela leva ao requerimento enviado *na inscrição* depois de a inscrição ser enviada, se não
houver convocação** (RM-10). A tela da inscrição enviada e o acompanhamento não o citam.

### Regra de negócio, decisão técnica ou defeito

| Comportamento | Natureza | Fonte |
|---|---|---|
| Inscrição recusada sem requerimento *na inscrição* | **regra** | FR-372, FR-394 |
| Enviado não se edita; correção é sucessão | **regra** | D-007, FR-396, FR-408 |
| Sucessor nasce em rascunho e exige novo aceite | **decisão de desenho**, com razão escrita no template | comentário em `requerimento.html` sobre a declaração na conferência |
| "Vigente é o que ninguém sucedeu" | **regra** | FR-376 |
| Redirecionar para a própria página depois de guardar e de enviar | **decisão técnica não justificada em spec** | nenhuma FR fala do destino |
| Volta só para a convocação | **regra parcial**: a FR-406 ganhou o acréscimo da `118` só para a convocação | FR-406, FR-3752 |
| Requerimento *na inscrição* sem fim de escrita | **lacuna de spec**: a FR-372 diz quando abre e não diz quando fecha | FR-372 |
| Nada guardado no navegador | **regra** | FR-042 da `009` |

## 3. Jornadas AS-IS e TO-BE

### 3.1 *Na inscrição* — AS-IS (reproduzido)

```mermaid
flowchart TD
    I[Sua inscrição<br/>cartão: 'Preencher o requerimento'<br/>e 'Revisar inscrição' — dois botões primários] -->|Preencher| R[Requerimento<br/>sem etapas, sem link de volta]
    I -->|Revisar inscrição| V[Revisão<br/>não cita o requerimento<br/>oferece 'Enviar inscrição']
    V -->|Enviar| X[Recusa no topo, sem link<br/>dados do Edital digitados se perdem ao sair]
    X -->|Editar| I
    R -->|Guardar e continuar depois| R2[mesma página<br/>'Guardamos o que você preencheu']
    R2 -->|Enviar sem aceite| R3[mesma página, resposta do POST<br/>'é preciso aceitar a declaração']
    R3 -->|Enviar| E[mesma página, estado 'Enviado'<br/>nenhum botão, nenhum link de volta]
    E -.->|Voltar do navegador ×3<br/>1º toque: ERR_CACHE_MISS se houve recusa| I
    E -.->|cabeçalho 'Minhas inscrições'<br/>→ 'Continuar inscrição'| I
```

### 3.2 *Na inscrição* — TO-BE

```mermaid
flowchart TD
    I[Sua inscrição<br/>cartão com uma ação só por estado] -->|Preencher o requerimento| R[Requerimento<br/>etapa 1 de 3, contexto do Edital<br/>'← Voltar à sua inscrição']
    R -->|Guardar e voltar à inscrição| I2[Sua inscrição<br/>'Requerimento guardado, ainda não enviado']
    R -->|Enviar requerimento| I3[Sua inscrição, no cartão<br/>'Requerimento enviado. Falta revisar e enviar a inscrição.'<br/>ação única: Revisar inscrição]
    I3 --> V[Revisão<br/>lista o requerimento entre o que foi entregue]
    I -->|Revisar inscrição sem requerimento| V2[Revisão<br/>'Falta enviar: Requerimento de Matrícula' + link<br/>sem formulário de envio, como com documentos]
    V --> C[Comprovante]
```

### 3.3 *Na convocação* — AS-IS (reproduzido)

```mermaid
flowchart TD
    A[Acompanhamento] --> CV[Convocação]
    CV -->|Preencher Requerimento| R[Requerimento<br/>sem link de volta no formulário]
    R -->|Guardar| R
    R -->|Enviar| E[Enviado<br/>'Voltar à convocação' ✓<br/>'Conferir e atualizar']
    E -->|Voltar à convocação| CV2[Convocação: '✓ Requerimento enviado']
    E -->|Conferir e atualizar| U[Confira e atualize<br/>botão 'Salvar a atualização']
    U --> S[Sucessor em RASCUNHO vira o vigente<br/>'Requerimento atualizado. Agora confira e envie.']
    S -.->|a pessoa sai, achando que salvou| CV3[Convocação volta a dizer<br/>'Preencher Requerimento de Matrícula']
```

### 3.4 *Na convocação* — TO-BE

O que muda: "← Voltar à convocação" também no formulário, e o *Conferir e atualizar* sem estado
intermediário — ver §7.4 para as duas opções, que dependem de decisão.

## 4. Matriz de testes

Severidade: **Alta** impede ou desvia a jornada obrigatória; **Média** gera atrito ou estado
enganoso com saída; **Baixa** é acabamento. *Evidência* aponta para a pasta de `capturas/`.

### Cenário A — sem requerimento (controle)

| # | Configuração | Pré-condição | Passos | Esperado | Observado | Resultado | Evidência | Sev. |
|---|---|---|---|---|---|---|---|---|
| A1 | sem declaração | rascunho com documentos | Sua inscrição → Revisar → Enviar | revisão e comprovante em sequência | etapas 1→2→3, "✓ Inscrição enviada", uma ação primária por tela | **passa** | `A-sem-requerimento/01..03` | — |
| A2 | sem declaração | inscrição enviada | GET `/requerimento` | recurso inexistente (FR-371) | 404 "Página não encontrada" | **passa** | `A-sem-requerimento/04` | — |

A2 fixa o padrão de continuidade que o requerimento quebra: cada tela da inscrição tem etapa, uma
ação primária e leva à seguinte.

### Cenário B — *na inscrição*

| # | Pré-condição | Passos | Esperado | Observado | Resultado | Evidência | Sev. |
|---|---|---|---|---|---|---|---|
| B1 | rascunho com documentos | abrir Sua inscrição | o cartão anuncia a exigência (UX-054) | "pede … no ato da inscrição. Você não consegue enviar a inscrição sem ele." — e **dois** botões primários: "Preencher o requerimento" e "Revisar inscrição" | **passa com ressalva** | `B-na-inscricao/01` | Baixa |
| B2 | idem | Revisar inscrição | a revisão diz que falta o requerimento | nenhuma menção; formulário de envio completo | **falha** (RM-04) | `B-na-inscricao/02` | Média |
| B3 | idem | preencher os dados do Edital → Enviar inscrição | recusa com caminho | "Este Edital pede o Requerimento…" no topo, sem link; `reqLinks = 0` | **falha** (RM-04) | `B-na-inscricao/03` | Média |
| B4 | idem | Editar → Preencher o requerimento | contexto da etapa e volta | sem etapas, sem link de volta; só três "corrigir em…" | **falha** (RM-03) | `B-na-inscricao/04` | Média |
| B5 | idem | preencher um campo → Guardar e continuar depois | gravar, e a ação dizer o que acontece | grava ("Guardamos o que você preencheu"), **fica na mesma tela** | **falha** (RM-03) | `B-na-inscricao/05` | Média |
| B6 | idem | completar sem aceite → Enviar | recusa e dados preservados | "é preciso aceitar a declaração de veracidade", dados preservados e gravados | **passa** | `B-na-inscricao/06` | — |
| B7 | idem | aceitar → Enviar requerimento | reconhecer o envio **e** levar à inscrição | "Requerimento de Matrícula enviado", título "Enviado", **nenhum botão ou link de continuidade** | **falha — relato reproduzido** (RM-01, RM-02) | `B-na-inscricao/07` | **Alta** |
| B8 | após B7 | Voltar do navegador | um toque até a inscrição | 1º: `ERR_CACHE_MISS` (reenvio de formulário); 2º: requerimento; 3º: Sua inscrição | **falha** (RM-05) | `B-na-inscricao/voltar.json`, `historico.json` | Média |
| B8′ | jornada sem recusa | Guardar → Enviar → Voltar | idem | 3 toques, dois na mesma página | **falha** (RM-05) | `B-voltar-sem-recusa/` | Média |
| B9 | após B7 | cabeçalho Minhas inscrições → Continuar inscrição | o estado correto | "Inscrição não enviada"; o cartão diz "✓ Enviado. Conferir o que você enviou" | **passa** | `B-na-inscricao/12..13` | — |
| B10 | após B9 | Revisar → Enviar | comprovante | comprovante emitido; ele **não cita** o requerimento | **passa com ressalva** (RM-10) | `B-na-inscricao/14..15` | Baixa |
| B11 | inscrição enviada, sem convocação | abrir o requerimento | leitura e volta | leitura completa, **nenhum link**; acompanhamento e inscrição enviada não levam a ele | **falha** (RM-10) | `B-na-inscricao/16..17` | Baixa |

### Cenário C — *na convocação*

Montado pelos cenários `B` (só o requerimento) e `C1` (documentos e requerimento) da `118`.

| # | Pré-condição | Passos | Esperado | Observado | Resultado | Evidência | Sev. |
|---|---|---|---|---|---|---|---|
| C1 | convocação comunicada | Acompanhamento → Convocação | a pendência é identificável | "Preencher Requerimento de Matrícula" no acompanhamento e na convocação; em C1, "Ver o que falta na convocação" | **passa** | `C-*/01..02` | — |
| C2 | idem | Preencher → Guardar | volta ou caminho | fica na tela; nenhum link de volta | **falha** (RM-03) | `C-*/03..04` | Média |
| C3 | idem | Enviar | reconhecer e voltar ao contexto | "Requerimento de Matrícula enviado." (em C1: "Veja na convocação se ainda falta algum documento."); "Voltar à convocação" ✓ | **passa** | `C-*/05` | — |
| C4 | após C3 | Voltar à convocação | o requerimento cumprido | "✓ Requerimento de Matrícula enviado" / "Conferir…"; em C1 os documentos continuam pedidos | **passa** | `C-*/06..07` | — |
| C5 | após C3 | Conferir e atualizar → mudar o número → Salvar a atualização | a atualização ser enviada, ou a tela dizer que não foi | sucessor **RASCUNHO** vigente (`cadeia = [ENVIADO, RASCUNHO]`); "Requerimento atualizado. Agora confira e envie."; formulário de novo, **sem** link de volta | **falha** (RM-06) | `C-*/08..09` | **Alta** |
| C6 | após C5, a pessoa sai | abrir a convocação e o acompanhamento | o enviado continua cumprido | convocação e acompanhamento voltam a pedir "Preencher Requerimento de Matrícula"; em C1 o acompanhamento perde o "Conferir…" | **falha** (RM-06) | `C-*/10..11` | **Alta** |

### Cenário D — retomada, edição e exceções

| # | Pré-condição | Passos | Esperado | Observado | Resultado | Evidência | Sev. |
|---|---|---|---|---|---|---|---|
| D1 | rascunho | guardar com pendências | grava e diz o que falta | grava; "Para enviar, ainda falta informar: …" antes de qualquer tentativa (UX-054) | **passa** | `B-na-inscricao/05` | — |
| D2 | rascunho guardado | sair, voltar pela inscrição | retomar | cartão → requerimento com o que foi guardado (B9 e o caminho manual) | **passa** | painel | — |
| D3 | enviado | Conferir o que você enviou | leitura | leitura completa (UX-057) | **passa** | `B-na-inscricao/16` | — |
| D4 | enviado | atualizar a página (F5) | a mesma leitura | a mesma leitura | **passa** | `D-na-inscricao/02` | — |
| D5 | rascunho | duplo clique em Enviar | um envio só | **um** POST (302) e um GET; cadeia `[ENVIADO]` | **passa** — não reproduzido | `D-na-inscricao/respostas-do-duplo-clique.json` | — |
| D6 | rascunho | a rede cai no Guardar | não perder o digitado | página de erro do navegador; nada gravado; o digitado se perde | **conforme a regra** (FR-042), registrado (RM-12) | `D-sessao-rede-prazo/01..02` | Baixa |
| D7 | rascunho | só o `sessionid` expira → Guardar | convite a entrar de novo | "Recurso não encontrado" (404); nada gravado | **falha transversal** (RM-11) | `D-sessao-rede-prazo/04` | Média |
| D7′ | rascunho | sessão **e** `csrftoken` somem → Guardar | idem | "O formulário não pôde ser enviado", com "Abrir a página do formulário de novo" (`093`) | **passa** | `D-sessao-rede-prazo/03` | — |
| D8 | rascunho, período **encerrado** | abrir a inscrição e o requerimento → Guardar | escrita fechada, como na inscrição | inscrição: "O período de inscrições terminou… não pode mais ser [enviada]" **e** o cartão "Você não consegue enviar a inscrição sem ele" + "Preencher o requerimento"; requerimento: **grava** (`rg_orgao_emissor = SSP-ES`) | **falha** (RM-07) | `D-sessao-rede-prazo/05..07` | Média |
| D9 | sem declaração | URL direta | 404 | 404 | **passa** | `A-sem-requerimento/04` | — |
| D10 | *na convocação*, prazo vencido / desfecho / Processo encerrado | — | escrita fechada | **não percorrido aqui**: coberto por `test_jornada_consolidada_do_convocado.py` (G, I1, I2, N) e pela suíte de integração, verdes nesta medição | coberto pela suíte | §8 | — |

D8 foi lido com o relógio adiantado em 30 dias e a expiração da sessão empurrada junto. Sem isso, o
relógio adiantado derrubava a sessão, e a primeira rodada mostrou "Recurso não encontrado" — medição
descartada e refeita.

### Cenário E — dispositivos

| Largura | Página do requerimento | Ações do formulário (y) | Enviado: ação de continuidade | Rolagem horizontal | Caixa do aceite |
|---|---|---|---|---|---|
| 375 × 812 | 4.073 px (5 telas) | Guardar 3.972, Enviar 4.015 — empilhados no fim | nenhuma; 2.906 px | não | 343 px de largura |
| 768 × 1024 | 2.956 px | lado a lado, 2.890 | nenhuma; 2.705 px | não | 512 px |
| 1280 × 900 | 2.618 px | lado a lado, 2.552 | nenhuma; 2.705 px | não | 512 px |

Evidência: `E-375/`, `E-768/`, `E-1280/`. Não há quebra de layout. O que o celular agrava é a
distância: a mensagem de sucesso fica no topo e o fim da página está a três telas, sem ação. A caixa
do aceite herda `width:100%` e aparece centralizada, longe do rótulo, nas três larguras (RM-08).

## 5. Inventário de achados

| ID | Achado | Classe | Sev. | Estado |
|---|---|---|---|---|
| RM-01 | Depois de enviar o requerimento *na inscrição*, a página não oferece continuidade: beco sem saída | defeito funcional / UI | **Alta** | reproduzido |
| RM-02 | "Enviado" e "Requerimento de Matrícula enviado" sem dizer que a inscrição não foi enviada | risco de abandono | **Alta** | reproduzido (texto); o abandono é risco |
| RM-03 | Formulário sem etapas, sem contexto e sem volta; "Guardar e continuar depois" fica na mesma tela | defeito de UI/UX | Média | reproduzido nos dois momentos |
| RM-04 | Revisão não conhece o requerimento: oferece o envio e recusa só no clique, sem link; os dados do Edital digitados se perdem ao ir preencher | defeito funcional (fere UX-054) | Média | reproduzido |
| RM-05 | Voltar do navegador: três toques; com recusa no caminho, o primeiro cai em `ERR_CACHE_MISS` | inconsistência de navegação | Média | reproduzido |
| RM-06 | Conferir e atualizar → "Salvar a atualização" deixa o sucessor em rascunho como vigente: quem tinha enviado volta a "Preencher"; dossiê mostra rascunho; exportação recusada | inconsistência de estado | **Alta** | reproduzido no portal; dossiê e exportação por análise estática |
| RM-07 | *Na inscrição*, o requerimento é gravável depois do fim do período, e o cartão contradiz a inscrição fechada | defeito funcional / lacuna de spec | Média | reproduzido (gravar); enviar é hipótese |
| RM-08 | Caixa do aceite esticada (343/512 px), longe do rótulo | defeito de UI | Baixa | reproduzido |
| RM-09 | Sucesso com a mesma moldura amarela (`.aviso`) da pendência | defeito de UI/UX | Baixa | reproduzido |
| RM-10 | Inscrição enviada sem convocação: o requerimento enviado não é alcançável por navegação, e o comprovante não o cita | lacuna de navegação | Baixa | reproduzido |
| RM-11 | Sessão expirada no meio do preenchimento responde "Recurso não encontrado", sem convite a entrar | risco de abandono (transversal ao portal) | Média | reproduzido |
| RM-12 | Falha de rede no salvamento perde o digitado | conforme FR-042; registro | Baixa | reproduzido |
| RM-13 | Duplo clique em Enviar | — | — | **não reproduzido**: um POST só |
| RM-14 | Data de nascimento em três lugares: cadastro, fato exigido na revisão e requerimento | oportunidade (fora do escopo) | — | visto no `seed_demo` |
| RM-15 | Cobertura de testes: nenhum teste olha o destino depois de guardar, enviar ou atualizar | lacuna de cobertura | — | ver §8 |

### Detalhe dos que pedem mais que a linha

**RM-01 e RM-02.** No estado enviado
([`requerimento.html:60–110`](../../backend/processo_seletivo/portal/templates/portal/requerimento.html)),
a única ação condicionada é `{% if convocacao_vigente %}Voltar à convocação`. No momento *na
inscrição* não há convocação enquanto a inscrição está em rascunho, e a página fica sem saída. A
explicação vem de
[`selectors._FRASES[ESTADO_ENVIADO]`](../../backend/processo_seletivo/requerimentos/application/selectors.py):
"Enviado não é alterado. Se algo mudar e houver convocação, esta página oferece a atualização."
Ela é escrita para depois da seleção e é lida por quem nem se inscreveu.

**RM-03.** "Guardar e continuar depois" promete que a pessoa pode sair, e o servidor a devolve ao
mesmo formulário ([`views.py:4599–4600`](../../backend/processo_seletivo/portal/views.py)). O
`requerimento.js` existe justamente porque ENTER acionava esse botão "e a pessoa era levada embora
da tela" — mas não era levada a lugar nenhum: voltava ao topo da mesma página.

**RM-04.** `pendencias_para_enviar`
([`submissao.py:176`](../../backend/processo_seletivo/inscricoes/application/submissao.py)) conta só
documentos, e a revisão decide por ele se mostra o formulário. A UX-054 da `029` diz que o bloqueio
"MUST ser anunciado antes da tentativa", e ele é anunciado só no cartão da etapa anterior. Os dados
exigidos pelo Edital (fatos) não persistem antes do envio. Quem os digita, é recusado e sai para
preencher o requerimento os digita de novo, como no painel.

**RM-05.** Cada POST do requerimento redireciona para a mesma URL. O Chromium registra cada um como
entrada nova (`historico.json`: `link → form_submit → form_submit`). A recusa do aceite responde
200 ao POST, e a entrada dela só se reabre reenviando o formulário. A página não guarda nada no
navegador (`@resposta_privada`), e é por isso que o Voltar reconsulta o servidor e mostra sempre o
estado de agora.

**RM-06.** `atualizar` cria o sucessor em `RASCUNHO`, e a regra (FR-376) diz que vigente é o que
ninguém sucedeu. Tudo o que lê o vigente passa a ver um rascunho:

- **portal** — `obrigacoes.requerimento_enviado` falso; convocação e acompanhamento pedem
  "Preencher" (reproduzido);
- **dossiê** — `selectors.para_o_dossie` devolve o rascunho, "dito como rascunho" (análise
  estática);
- **exportação** — `matriculas/application/populacao.py:283` exige o vigente enviado, e a SC-149 da
  `031` recusa a geração quando há rascunho na população (análise estática);
- **prazo** — vencido o prazo com o sucessor em rascunho, a escrita fecha (FR-374) e o enviado
  anterior não volta a ser o vigente. Quem só quis conferir o endereço termina "não enviado".
  Hipótese plausível pela leitura de `selectors.leitura`; não percorrida.

O botão diz "Salvar a atualização"; a tela seguinte diz "Agora confira e envie". O sucessor em
rascunho é decisão escrita (o aceite "acontece na tela seguinte"). O efeito sobre a convocação e a
exportação não aparece em spec nenhuma.

**RM-07.** No ramo `NA_INSCRICAO` de
[`disponibilidade.apurar`](../../backend/processo_seletivo/requerimentos/domain/disponibilidade.py)
(linha 137), `disponivel=True` sempre. O comando não pergunta se a inscrição ainda recebe envio. O
cartão ([`_cartao_do_requerimento.html:22`](../../backend/processo_seletivo/portal/templates/portal/_cartao_do_requerimento.html))
não lê `fechada`. A FR-372 diz quando abre e não diz quando fecha. Para o momento *na convocação*,
a `115` e a revisão de 04/11 fecharam exatamente isso (FR-373, FR-374).

**RM-08.** O checkbox está dentro de `<div class="campo">`
([`requerimento.html:202–204`](../../backend/processo_seletivo/portal/templates/portal/requerimento.html)),
e `.campo input{width:100%}` ([`portal.css:484`](../../backend/processo_seletivo/portal/static/portal/portal.css))
o estica. A regra de altura da linha 488 já exclui checkbox; a de largura não. A revisão usa
`<p class="papel">` e não tem o defeito.

**RM-11.** `_inscricao_do_titular` → `exigir_titularidade` responde *not found* a quem não tem
sessão, pela FR-071 (indistinguível de inexistente). É o mesmo em todas as telas da inscrição, e
não só aqui. Num formulário de vinte campos, o custo é maior. Registro, sem proposta nesta auditoria.

## 6. Componentes e padrões que já existem

Nada da proposta pede componente novo.

| Precisa | Já existe | Onde |
|---|---|---|
| Onde a pessoa está | `_etapas.html` (`etapas_ate`) | inscrição, revisão, comprovante |
| Contexto do Edital | `<p class="sub">Processo · Edital<br><strong>Perfil</strong>` | `inscricao.html` |
| Volta ao contexto | "Voltar à convocação" (FR-3752) | `requerimento.html:109` |
| Pendência que impede o envio | `pendencias` → "Falta enviar: …" sem formulário | `revisao.html:141` |
| Mensagem depois de redirecionar | `_avisar` + `_mensagens` | portal |
| Sucesso | `.situacao.aberto` ("Seus dados estão guardados…") | `inscricao.html` |
| Aceite | `<p class="papel">` com `label for` | `revisao.html:180` |
| Ação principal e ajuda | `.barra-de-acao` + `.ajuda` | `inscricao.html` |

## 7. Proposta

### 7.1 Princípio da solução

**O destino depois de cada ato é derivado do estado, e não fixo nem vindo da URL.** Uma função só,
na view do requerimento, responde "para onde esta pessoa volta" a partir do que o sistema já sabe:

| Estado lido | Destino e rótulo |
|---|---|
| Convocação vigente | convocação — "Voltar à convocação" (o de hoje) |
| *Na inscrição*, inscrição em rascunho | Sua inscrição — "Voltar à sua inscrição" |
| *Na inscrição*, inscrição enviada, sem convocação | Minha inscrição (a conferência) — "Voltar à sua inscrição" |

Ela substitui a bandeira `convocacao_vigente` do template e o `redirect` para si mesma. Não usa
`?next=`: um destino vindo da URL seria redirecionamento aberto, e a origem que importa é sempre
deduzível do estado. Assim um cenário não ganha um redirecionamento que quebra o outro
(princípio 8 do pedido).

### 7.2 Comportamento esperado por contexto

**Na inscrição, inscrição em rascunho**

- Formulário: etapas (`etapas_ate(0)`: o requerimento é parte de "Seus dados e documentos"),
  contexto do Edital, "← Voltar à sua inscrição" no topo.
- **Guardar** → volta à Sua inscrição, ancorada no cartão: "Requerimento guardado. Ele ainda não
  foi enviado." Rótulo: **"Guardar e voltar à inscrição"**.
- **Enviar requerimento** → volta à Sua inscrição, ancorada no cartão: "Requerimento de Matrícula
  enviado. Agora revise e envie a sua inscrição." O cartão mostra ✓, e "Revisar inscrição" fica
  como ação principal única.
- Enviado, aberto pelo "Conferir o que você enviou": título "Requerimento enviado. Falta enviar a
  inscrição." e ação "Continuar a inscrição" (maquete B2).
- Recusa (aceite, revisão obsoleta): continua na mesma tela, como hoje — é onde o erro se corrige.

**Na inscrição, inscrição enviada, sem convocação**: leitura com "Voltar à sua inscrição"; a tela da
inscrição enviada ganha "Conferir o Requerimento de Matrícula enviado" (RM-10).

**Na convocação**: como hoje depois do envio (a `118` decidiu ficar na página com "Voltar à
convocação" e a frase que manda olhar os documentos). Acrescenta "← Voltar à convocação" no
formulário, e "Guardar" volta à convocação.

**Revisão**: `pendencias_para_enviar` passa a contar o requerimento exigido e não enviado, com link
— o mesmo bloco "Falta enviar: …" dos documentos, sem o formulário (maquete B3). Enviado, ele
aparece no resumo da revisão.

**Período encerrado (RM-07)**: escrita fechada para o requerimento de inscrição em rascunho, pela
mesma pergunta que fecha o rascunho (`recebe_inscricoes`). O cartão não oferece "Preencher" com a
inscrição fechada, e a leitura e o rascunho ficam, como na FR-374. **É mudança de regra**: precisa
de decisão e de FR.

### 7.3 Microcopy

| Onde | Hoje | Proposta |
|---|---|---|
| Botão secundário (*na inscrição*) | Guardar e continuar depois | **Guardar e voltar à inscrição** |
| Botão secundário (*na convocação*) | Guardar e continuar depois | **Guardar e voltar à convocação** |
| Mensagem de guardar | Guardamos o que você preencheu. Você pode continuar depois. | **Requerimento guardado. Ele ainda não foi enviado.** |
| Mensagem de envio (*na inscrição*) | Requerimento de Matrícula enviado. | **Requerimento de Matrícula enviado. Agora revise e envie a sua inscrição.** |
| Título do enviado (*na inscrição*, inscrição em rascunho) | Enviado | **Requerimento enviado. Falta enviar a inscrição.** |
| Explicação do enviado, sem convocação | …Se algo mudar e houver convocação, esta página oferece a atualização. | *(rascunho)* **Recebemos em … Sua inscrição ainda não foi enviada.** / *(inscrição enviada)* **Enviado não é alterado.** |
| Aviso no topo do formulário (*na inscrição*) | — | **Este requerimento faz parte da sua inscrição. Depois de enviá-lo, volte à inscrição para revisá-la e enviá-la.** |
| Revisão, falta | — (recusa no clique) | **Falta enviar: Requerimento de Matrícula.** + "Preencher o requerimento" |
| Botão da conferência (RM-06) | Salvar a atualização | depende de §7.4 |

Nenhuma frase usa *deferido*, *indeferido*, *homologado* ou *matrícula efetivada* (UX-058), e
nenhuma diz "convocado" (`test_sem_masculino_generico`).

### 7.4 RM-06 — duas saídas, e a decisão é de governança

| | (a) Atualização num ato só | (b) Vigente é o último enviado |
|---|---|---|
| O que muda | a conferência traz a declaração e o aceite, e "Enviar a atualização" cria o sucessor **já enviado**, numa transação | o sucessor em rascunho não muda a vigência; o vigente é o último **enviado**, e o rascunho é "atualização em preenchimento" |
| Estado intermediário | some | continua, e o portal passa a dizer "o enviado em dd/mm continua valendo" |
| Regras tocadas | o comentário de desenho do template; FR-409, FR-410 (acréscimo) | FR-376 (definição de vigente), `vigentes()`, dossiê, `populacao.py`, SC-149 da `031` |
| Restrições de banco | as de hoje bastam (sucessor exige convocação; enviado exige aceite) | as de hoje bastam; muda a leitura |
| Complexidade | baixa a média | média |
| Recomendação | **esta** — elimina o estado que engana, sem mexer na leitura de ninguém | se a instituição quiser manter o rascunho de correção |

### 7.5 Backend

- `portal/views.py`: a função de destino (§7.1); três `redirect` passam a usá-la; o contexto ganha
  `etapas`, `selecao` e `destino`.
- `inscricoes/application/submissao.py`: `pendencias_para_enviar` inclui o requerimento exigido e
  não enviado, importando de `requerimentos.application.exigencia` — o mesmo import que
  `_conferir_o_requerimento` já faz, sem fechar o ciclo descrito em `disponibilidade.py`.
- `requerimentos/domain/disponibilidade.py` + `application/preencher.py` (RM-07, se aprovada):
  injetar "a inscrição ainda recebe envio" no ramo *na inscrição*, como `prazo_decorrido` já é
  injetado.
- RM-06 (a): `atualizar` recebe aceite, versão e declaração exibidas e conclui com `enviar` na
  mesma transação.
- Nenhuma migration em nenhuma das opções.

### 7.6 Impactos em outros fluxos

- **Convocação (`118`, `121`, `154`)**: a ancoragem da ação da chamada em
  `#requerimento-a-preencher` e as frases da FR-3752 não mudam; só ganham a volta no formulário.
- **Testes de tela da `029`**: `test_guardar_grava_sem_enviar` e `test_enviar_com_aceite_conclui`
  não olham o destino e continuam verdes; os que olham o corpo depois do POST seguem o
  redirecionamento e mudam de tela.
- **Varreduras de vocabulário e de masculino genérico**: o texto novo entra nelas.
- **`test_citacoes_de_requisito`**: FR novas precisam existir na spec antes do código.
- **Exportação (`031`)**: só na opção (b) de RM-06.

### 7.7 Estratégia de regressão

1. **Tela** (`tests/interface/test_portal_requerimento.py`): para cada momento × estado, o
   `Location` depois de guardar, enviar e atualizar, e o link de volta presente no formulário e no
   enviado.
2. **Revisão**: com requerimento exigido e não enviado, "Falta enviar: Requerimento de Matrícula",
   o link, e nenhum formulário; enviado, sem pendência.
3. **Domínio**: RM-07, escrita recusada com o período encerrado, nos dois comandos.
4. **RM-06**: depois da atualização, `obrigacoes.requerimento_enviado` verdadeiro, dossiê
   "enviado", população da exportação sem recusa.
5. **Navegador**: uma jornada *na inscrição* de ponta a ponta, sem `goto` depois de entrar, que só
   chega ao comprovante por cliques — o critério "nunca depender do Voltar", verificado. O
   `roteiro-de-captura.py` desta pasta é o ponto de partida.
6. **CSS**: o guardião de classes da folha (`test_acessibilidade`) cobre a troca de `.campo` por
   `.papel`.

### 7.8 Critérios de aceitação verificáveis

- **CA-1** — *Na inscrição*, inscrição em rascunho: depois de **Enviar requerimento**, a resposta
  redireciona para Sua inscrição, e a página traz "Requerimento de Matrícula enviado" e "Revisar
  inscrição" como única ação principal.
- **CA-2** — Em todo estado em que a pessoa pode escrever, a página do requerimento tem um link de
  volta cujo destino é o da tabela da §7.1.
- **CA-3** — Da vitrine ao comprovante, num Edital *na inscrição*, a jornada se completa só com
  cliques em links e botões da página, sem o Voltar do navegador e sem o cabeçalho.
- **CA-4** — A revisão de uma inscrição com requerimento exigido e não enviado não oferece "Enviar
  inscrição", e diz "Falta enviar: Requerimento de Matrícula" com link para ele.
- **CA-5** — Nenhuma frase do estado enviado, com a inscrição em rascunho, pode ser lida como
  conclusão da inscrição: a página diz "Falta enviar a inscrição".
- **CA-6** — Depois de atualizar um requerimento enviado, a convocação não volta a pedir
  "Preencher Requerimento de Matrícula" (vale para as duas opções de RM-06).
- **CA-7** — (se RM-07 for aprovada) Com o período encerrado, gravar e enviar o requerimento de uma
  inscrição em rascunho são recusados, e o cartão não oferece "Preencher".
- **CA-8** — A caixa do aceite tem a largura do controle, ao lado do rótulo, a 375, 768 e 1280 px.
- **CA-9** — A mensagem de sucesso usa a moldura de sucesso, e não a de pendência.

### 7.9 Complexidade

| Parte | Complexidade |
|---|---|
| Destino derivado, volta, etapas, microcopy (RM-01, 02, 03, 05, 09, 10) | **baixa** — uma view, um template, frases |
| Revisão conhece o requerimento (RM-04) | **baixa** — uma função do domínio da inscrição e o template |
| Caixa do aceite (RM-08) | **trivial** |
| Período encerrado (RM-07) | **baixa** no código, mas **regra nova** |
| RM-06 (a) | **baixa a média**, com regra revista |
| RM-06 (b) | **média**, com leitura revista em três apps |

O RM-05 se resolve sozinho com o redirecionamento para a inscrição: o Voltar deixa de ser
necessário. Não proponho trocar o POST-redirect-GET.

## 8. Testes automatizados

**Resultado.** Os 27 arquivos de teste do requerimento, mais
`test_portal_jornada_consolidada.py` e `test_jornada_consolidada_do_convocado.py` (navegador):
**431 passando, nenhuma falha**, contra PostgreSQL, 4 workers, 42 s. Medido em 15/12/2026,
nesta worktree, com os grupos `dev` e `navegador`.

**Lacunas** — nenhum teste existente cobre:

| Lacuna | Achado |
|---|---|
| destino (`Location`) depois de guardar, enviar e atualizar, em qualquer momento | RM-01, RM-03 |
| link de volta no formulário e no enviado *na inscrição* | RM-01, RM-03 |
| revisão com requerimento exigido e não enviado | RM-04 |
| escrita do requerimento *na inscrição* com o período encerrado | RM-07 |
| estado da convocação, do dossiê e da exportação com sucessor em rascunho (`test_portal_sucessao.py` prova só a cadeia) | RM-06 |
| jornada *na inscrição* em navegador: as jornadas de navegador são todas de convocação | RM-01 a RM-05 |

Os testes de tela da `029` afirmam o que foi **gravado** (`vigente.status`) e nunca para onde a
pessoa foi levada. É por isso que o beco passou por 431 casos verdes.

## 9. Maquetes (TO-BE)

Feitas com as folhas do portal, sem componente novo; renderizadas a 375 e 1280 px, sem rolagem
horizontal ([`maquetes/renderizar.py`](maquetes/renderizar.py)).

| Maquete | 375 px | 1280 px |
|---|---|---|
| B1 — formulário com etapas, contexto, volta e ações renomeadas | [png](maquetes/B1-requerimento-a-preencher-depois-375.png) | [png](maquetes/B1-requerimento-a-preencher-depois-1280.png) |
| B2 — enviado com a inscrição ainda em rascunho | [png](maquetes/B2-requerimento-enviado-depois-375.png) | [png](maquetes/B2-requerimento-enviado-depois-1280.png) |
| B3 — revisão com o requerimento pendente | [png](maquetes/B3-revisao-sem-requerimento-depois-375.png) | [png](maquetes/B3-revisao-sem-requerimento-depois-1280.png) |

AS-IS correspondentes: `capturas/E-375/02-requerimento.png`, `capturas/B-na-inscricao/07-depois-de-enviar.png`,
`capturas/B-na-inscricao/02-revisao-sem-requerimento.png`.

A medida do formulário (cinco campos por linha a 1440 px, achado E12 da
[auditoria do design system](../auditoria-design-system-2026-11-14/02-evidencias.md)) não é desta
auditoria, e as maquetes não a tocam.

## 10. Encaminhamento pelo SDD

**Recomendação: uma spec nova e curta, "o Requerimento dentro da jornada", que revise a `029`; e
RM-06 decidido antes dela.**

Por que não correção pontual:

- **o defeito tem texto de spec do outro lado**: a FR-406 ganhou da `118` a volta *só* para a
  convocação, e a UX-054 manda anunciar o bloqueio — a revisão não o faz. Mudar o comportamento
  sem rever as FRs deixaria a spec descrevendo outra tela, e a rastreabilidade é cobrada por teste;
- **RM-07 e RM-06 são regra**, e governança é do usuário;
- **a `177` já registrou** o requerimento como "fora da jornada" (A-1), para spec própria.

Por que não reabrir a `029`: o repositório revisa specs por incremento novo, com a redação anterior
preservada — foi o que a `115` e a `118` fizeram com esta mesma.

| Spec | Como é tocada |
|---|---|
| `029` | FR-406 (acréscimo para o momento *na inscrição*), UX-054 (a revisão), FR-372 (o fim da escrita, RM-07), e FR-409/FR-410 ou FR-376 (RM-06) |
| `118` | FR-3752 — a volta passa a valer também no formulário |
| `177` | A-1 resolvido em parte (a jornada; a medida do formulário continua com o E12) |
| `009`/`010` | a revisão passa a contar o requerimento entre as pendências |
| `031` | só na opção (b) de RM-06 |

**Decisões que a spec precisa antes do plano:**

1. **RM-06**: (a) atualização num ato só, ou (b) vigente é o último enviado.
2. **RM-07**: o requerimento *na inscrição* fecha com o período? E com o Processo em estado final
   — a decisão pendente registrada em
   [`encaminhamento-requerimento-com-processo-encerrado-2026-11-04.md`](../encaminhamento-requerimento-com-processo-encerrado-2026-11-04.md)?
3. **Destino do envio *na inscrição***: voltar à Sua inscrição (recomendado, CA-1), ou ficar no
   enviado com "Continuar a inscrição" (maquete B2)? As duas resolvem o relato; a primeira dispensa
   uma tela.

**Fica como registro, fora desta spec**: RM-11 (sessão expirada em todo o portal), RM-12 (por
regra), RM-14 (data de nascimento em três lugares) e o E12.

## 11. Limitações

- **O Voltar foi medido no Chromium** (Playwright e o painel do app). Safari e Firefox tratam o
  reenvio de POST de outro jeito; o número de toques pode mudar, e o beco não.
- **A página de erro de reenvio sai em branco na captura headless**; a evidência dela é o
  `net::ERR_CACHE_MISS` do diário. No painel do app, a entrada se recarregou sozinha.
- **O efeito de RM-06 no dossiê, na exportação e no prazo é de leitura de código**, e não foi
  percorrido.
- **Enviar o requerimento fora do período (RM-07)** não foi tentado; gravar foi.
- **Prazo vencido, desfecho e Processo encerrado no momento *na convocação*** não foram percorridos
  aqui: a suíte e as jornadas de navegador da `118` os cobrem e estavam verdes.
- **O abandono é inferido do desenho**, e não medido: não há dado de uso do piloto.

## 12. Como reproduzir

**No painel, com o banco de demonstração** (ver Método, no topo):

```bash
createdb ps_audit_req
```

```bash
cd backend && LC_ALL=C DJANGO_SETTINGS_MODULE=config.settings.development DB_NAME=ps_audit_req DB_USER=$USER DB_RUNTIME_USER=$USER DB_MIGRATION_USER=$USER sh -c 'uv run python manage.py migrate && uv run python manage.py semear_unidades && uv run python manage.py seed_demo'
```

Registre `MARIA` (`registrar(MARIA)` de `tests.fixtures.candidato`), entre com `m@ex.br` no Edital
01/2026, anexe os documentos pelo shell e siga "Preencher o requerimento". O código de acesso sai no
log do servidor.

**O roteiro**: as instruções estão no cabeçalho de [`roteiro-de-captura.py`](roteiro-de-captura.py).
Copie-o para `backend/tests/navegador/` só para rodar, e apague a cópia: ele não pertence à suíte.
