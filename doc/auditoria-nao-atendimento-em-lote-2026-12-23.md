# Auditoria do não atendimento em lote e da conferência do atendimento

*De 23/12/2026, sobre a `main` em `7cdea5b3`, depois do PR 710 (spec `211`). É investigação: ela não mudou código do
GPS. O [protótipo navegável](auditoria-nao-atendimento-em-lote-2026-12-23/prototipo.html) abre no
navegador, sem servidor. As decisões da seção 7 esperam o usuário.*

## 1. Conclusão

A regra da `211` está certa, e a tela não ajuda a aplicá-la. A recomendação é a **alternativa B**:

- **para as 15 que nada enviaram**, uma tabela compacta, numa página de conferência própria;
- **para as 84 que enviaram algo**, a matriz, com uma linha por pessoa e uma coluna por documento;
- **com mais de sete colunas**, a matriz dá lugar sozinha a uma tabela de "o que falta".

A matriz no lote foi testada e perde: são 90 células com a mesma resposta, e a lista fica mais alta que a de hoje.

**O achado mais sério não é visual.** Sem complemento digitado, um clique registra os 15 desfechos
irreversíveis, sem página de conferência. Isso merece correção mesmo que o redesenho espere. *Corrigido no mesmo dia,
por decisão do usuário (FR-11518 da `211`); as medidas e as capturas abaixo são de antes da correção.*

## 2. Como foi verificado

- **Tela real**, no cenário dos 100 convocados da `211`, numa cópia descartável do banco, com o relógio em
  23/01/2027: 84 que enviaram algo, 15 sem envio e 1 não comunicada.
- **O clique do lote** foi dado nessa cópia, pela tela.
- **50 e 100 pessoas no lote** foram medidas repetindo as linhas na própria página do GPS.
- **O protótipo** foi percorrido e medido por script em 1440, 1280, 768 e 375 px, sem erro no console. Usa os
  mesmos dados fictícios. As exigências diferentes por pessoa e as 11 exigidas são simuladas sobre eles; os nomes
  dos 11 documentos são os do modelo "chamada pública por sorteio".

**Não verificado:** leitor de tela, zoom de 200% e uso por pessoas da comissão.

## 3. Diagnóstico

| # | Achado | Evidência | Gravidade |
|---|---|---|---|
| 1 | **O lote é praticado no primeiro clique.** A conferência do texto só aparece com complemento digitado | Na cópia, um clique gravou 15 desfechos. `conferencia_do_texto.exigir` devolve `None` sem texto, e `nao_atendimento_dos_vencidos_view` não pede `sempre`. O ato de convocar tinha o mesmo defeito, corrigido pela `140` | Alta |
| 2 | **Quem registra não vê a lista e o botão juntos** | Do título ao botão: 1.461 px com 15 pessoas, 5.626 px com 100 | Alta |
| 3 | **A linha repete o que é igual para todos** | 345 palavras para 15 pessoas; data de envio, vencimento e "5 documentos e o Requerimento de Matrícula" se repetem 15 vezes | Média |
| 4 | **O protocolo vem antes do nome, sem hierarquia**, e o que difere não se destaca | Quem só começou o Requerimento aparece no meio da mesma frase | Média |
| 5 | **Das 84, a lista não diz o que falta** | "Ver quais" traz nome e contagem; o documento que falta só aparece no cartão, de cerca de 600 px cada. A página tem 65.282 px | Alta |
| 6 | **As consequências estão em três parágrafos**, e o botão irreversível é verde, igual ao de uma ação comum | Template `convocacao.html`, seção `vencidos` | Média |
| 7 | **Depois do lote, o topo da página cresce para 2.900 px** | O indicador das vagas nomeia as 85 pessoas ainda chamadas e diz que estão "com prazo em curso", embora 84 tenham vencido ([captura](auditoria-nao-atendimento-em-lote-2026-12-23/capturas/hoje-depois-do-lote.png)). O texto vem de `ocupacao/domain/destinacao.py` | Média |

O que já está bom e se mantém: a separação entre quem entra e quem fica de fora, com o motivo; o fundamento à vista;
o aviso sobre entregas em papel; a recusa quando o alcance muda entre a tela e o clique.

## 4. A proposta

### 4.1 Quadro do atendimento, na tela da convocação

- **Cinco grupos, e cada pessoa em um só:** decidir uma a uma, sem nenhum envio, prazo em curso, prazo não iniciado
  e decididas. O primeiro aberto é o que exige trabalho da comissão, como a `211` já ordena.
- **Dentro das individuais, o próximo passo:** conferir 81, pronta 1, decidir 2.
- **A coluna responde sozinha.** O cabeçalho diz "15 sem enviar", e o clique filtra essas pessoas.
- **Filtros** por nome, entrega (tudo ou parte), documento e Requerimento, e 25 por página.
- **No celular**, cada pessoa vira um bloco curto, só com o que falta.

### 4.2 Os sinais

O ✓ para "enviado", da sugestão original, foi trocado: em conferência, ✓ se lê como aprovado.

| Sinal | Significa |
|---|---|
| × vermelho, tracejado | não enviado |
| ↑ azul | enviado, ainda não conferido |
| ! amarelo, quadrado | conferido e devolvido como pendente |
| ✓ verde, cheio | conferido e conforme |
| … amarelo, tracejado | Requerimento só começado |
| — cinza | não exigido desta pessoa |

Cada um tem forma, cor e palavra. Só na matriz larga da alternativa A a palavra fica para o leitor de tela.

### 4.3 Conferência do lote, em página própria

1. **Resumo:** quem entra, o prazo, o que foi pedido e quem fica de fora.
2. **Lista:** nome, protocolo, "0 de 5" e o Requerimento. O que é igual para todos sobe para o resumo; o que difere
   ganha destaque na linha.
3. **Painel ao lado, que acompanha a rolagem:** o texto que a pessoa vai ler, o complemento opcional, as quatro
   consequências, o aviso das entregas em papel e o botão.

O complemento vem junto do texto, e não depois das consequências, porque é o texto que ele muda. **A lista do lote não
é paginada na conferência:** quem confirma precisa poder ler todos os que o ato alcança.

## 5. Comparativo

| A 1440 × 900 | Hoje | A · matriz em tudo | **B · recomendada** | C · só "o que falta" |
|---|---|---|---|---|
| Cliques até registrar, sem complemento | 1, sem conferência | 2 | **2** | 2 |
| Botão à vista ao abrir | não | sim | **sim** | sim |
| Lista do lote, 15 pessoas | 769 px | 860 px | **528 px** | 528 px |
| Lista do lote, 100 pessoas | 4.934 px | 5.277 px | **3.349 px** | 3.349 px |
| Lista do lote no celular, 15 pessoas | 2.119 px | 3.541 px | **918 px** | 918 px |
| "Quem não enviou o histórico?" | abrir cartões | 1 clique | **1 clique** | 1 filtro |
| 11 documentos | os mesmos cartões | rola de lado | **cabe** | cabe |

**Por que B, e não C:** a matriz mostra o padrão da turma de relance, como um documento que muita gente deixou de
enviar. C lê melhor uma pessoa por vez, e por isso B a adota quando a matriz não cabe. O limite de sete colunas é o que
coube a 1280 px.

**O que B não resolve:** no celular, o botão continua depois da lista. E, com exigências diferentes por pessoa, a tabela
do lote ainda rola alguns pixels de lado a 1280 px; isso se acerta na implementação.

## 6. O que reaproveita, e o que preserva

- **Entrega 2A do [roadmap](roadmap-fluxo-documental-2026-12-23.md)**, já aprovado: contagens, filtros e 25 por página.
  A novidade são a matriz, os cinco grupos e a conferência do lote, que o roadmap não previa.
- **Padrões do GPS:** a tabela de cabeçalho fixo da distribuição, o painel que acompanha a rolagem da agenda da Etapa e
  o bloco "Ao confirmar · Irreversível" da `215` (PR 714, aberto). Nenhum componente exige script no template.
- **Regras intactas:** quem é elegível, os efeitos na vaga, o fundamento, a autoria, a trilha e a recusa por alcance
  mudado. O filtro do quadro nunca estreita o lote.
- **Risco técnico conhecido:** as providências levam a âncoras de cartões que supõem todos na página. Com 25 por página,
  cada uma precisa levar ao grupo certo.

A matriz pode virar padrão reutilizável, mas convém prová-la aqui primeiro e só extrair o componente no segundo uso.

## 7. Decisões do usuário

| # | Pergunta | Recomendação |
|---|---|---|
| 1 | A conferência obrigatória do lote sai antes, como correção à parte? | **Decidido em 23/12: sim, e feito** |
| 2 | Alternativa A, B ou C? | B |
| 3 | O quadro entra como a entrega 2A do roadmap, com spec própria? | Sim, substituindo os wireframes W1 e W2 |
| 4 | A conferência exige marcar "conferi as entregas em papel"? | Não por ora: a `211` decidiu que é aviso, e não trava |
| 5 | Quem entregou em papel pode ser retirado do lote? | Precisa de decisão. Hoje a tela manda conferir o papel, mas não permite tirar a pessoa do lote; e o aceite dela também não cabe sem o arquivo |
| 6 | O topo de 2.900 px depois do lote é corrigido junto? | Sim: dizer quantas são, com link, e não chamar de "em curso" o prazo vencido |

## 8. Arquivos

- [`prototipo.html`](auditoria-nao-atendimento-em-lote-2026-12-23/prototipo.html): a barra escura troca a tela, a
  alternativa, o número de pessoas (15, 50, 100) e as exigências (5 iguais, diferentes por pessoa, 11 documentos). O
  comparativo lado a lado está em "Comparativo".
- `capturas/`: as telas de hoje e as do protótipo.
- `prototipo/`: o modelo, os dados fictícios, as medidas e os roteiros que montam e conferem o arquivo.
