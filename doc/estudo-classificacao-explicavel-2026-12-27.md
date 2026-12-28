# Estudo — a classificação que se explica (diagnóstico e proposta)

**Data:** 27/12/2026 · **Base:** `main` em `8e437980` · **Estado:** aprovado pelo usuário em 27/12/2026; o incremento 1
está implementado na spec [`228`](../specs/228-classificacao-que-se-explica/spec.md), com as [evidências](evidencias-classificacao-explicavel-2026-12-27.md),
e os incrementos 2 e 3 estão no [roadmap](roadmap-classificacao-explicavel.md). O texto abaixo é o da proposta, como foi avaliado.

**Protótipos navegáveis:** [prototipos.html](estudo-classificacao-explicavel-2026-12-27/prototipos.html), sete telas, abre no navegador.
Usam a moldura e a folha de estilo do GPS, e as posições, notas e desempates saíram do motor real.

---

## 1. Resumo

**A conferência prévia já existe.** A página "Classificar a lista" calcula a ordem com o mesmo motor da gravação, sem gravar nada. Se
algo muda antes do clique final, o GPS recusa. O que falta não é uma etapa nova: é a página dizer **por quê**.

**Hoje ela não diz.** No Edital de títulos que montei, 38 das 61 pessoas da ampla têm a mesma nota de alguém. A página mostra as
posições e nenhuma razão. A 25ª pessoa entra na faixa e a 26ª fica fora, as duas com 49 pontos, sem uma palavra sobre o motivo.

**A explicação já existe em dois lugares errados:** na simulação da composição, que explica candidatos **fictícios**, e na página do
ato, **depois** de gravado, numa página de 12.747 px com 349 identificadores técnicos.

**É viável e barato.** O motor já registra o caminho de cada desempate. Extrair a explicação do cálculo real não custou nenhuma
consulta a mais. Também funciona para trás: refiz 20 atos já emitidos, em cinco bancos, e os 20 bateram.

**Recomendação:** três incrementos, sem etapa nova, sem migration e sem mudar regra ou publicação.

| # | Incremento | Responde a | Tamanho relativo |
|---|---|---|---|
| 1 | **A lista se explica**, antes e depois de classificada | Por que esta posição? Como chegou à nota? Quem fica fora e por quê? | médio; o de maior valor |
| 2 | **O que mudou** entre a conferência e o clique | O que confiro de novo? | pequeno |
| 3 | **Uma pessoa, do começo ao fim**, e o cruzamento entre listas | Por que fulana não está na lista? Por qual lista ela entra? | médio |

Recomendo aprovar só o 1, usá-lo com a comissão e então decidir os outros. **Ele não precisa vir antes do Edital do TMD**, que é por
sorteio e sem cotas: ali não há nota nem desempate a explicar. Precisa vir antes do primeiro Edital por pontuação.

---

## 2. Como avaliei

| Caso | De onde vem | O que exercita |
|---|---|---|
| **Títulos com cotas** | Modelo do GPS feito do **Edital 154/2025** (Polo Alegre, 25 + 2 + 9 vagas). 62 inscrições fictícias | Barema de cinco critérios, dois desempates, três listas, faixa pelo quadro |
| **Quatro Etapas, duas classificações** | Edital 900/2026, do [estudo de 07/11](estudo-classificacao-demonstrativa-2026-11-07.md) | Pesos, nota mínima, corte que leva à Entrevista, recurso deferido, concorrência simultânea |
| **Sorteio com cotas** | Modelo feito do **Edital 28/2026** (Polo Bom Jesus do Norte) | Três sorteios, uma semente, a mesma pessoa em duas listas |
| Tutores e bolsista | Modelos dos Editais 89/2026 e 47/2025 | Só na reprodução dos atos |

Os Editais e as regras são reais, ou derivados de reais; **as pessoas e as notas são fictícias**. No primeiro caso, eu plantei os
empates nas fronteiras das vagas (25ª da ampla e 9ª da PPI) e deixei uma pessoa sem avaliação, de propósito. A proporção de
notas iguais (38 de 61) vem dessa população fictícia, e não é estatística de Edital real.

Trabalhei em cópias dos bancos. Os originais não foram tocados.

---

## 3. Como funciona hoje

### 3.1 O caminho

```text
Resultados das Etapas ─► calcular_ordem ─► "Classificar a lista" ─► "Conferir" ─► ato imutável ─► corte ─► ocupação
                         (só lê)           (mostra a ordem)        (contagens)    (posições)      (faixa)  (vagas)
```

| Peça | O que faz | Onde |
|---|---|---|
| Cálculo | Só lê. A página e o comando que grava chamam a mesma função | `classificacao/application/calculo.py:30` |
| Assinatura | Resume quem entrou, os resultados e a ordem. O comando recalcula sob trava e recusa se diferir | `classificacao/application/emissao.py:138` e `:201` |
| Trajetória do desempate | Registra cada critério oferecido, a quem, e se separou. **Só a simulação a usa** | `classificacao/domain/desempate.py:174` |
| Reprodução do ato | Refaz a ordem só com o que o ato congelou. **Nenhuma tela a usa, só testes** | `classificacao/application/reproducao.py:19` |
| Ficha do barema | Guarda a parcela de cada critério | `avaliacoes/models.py:119` |
| Sorteio | Refaz a ordem a partir da relação e da semente | `sorteios/application/verificacao.py:28` |

### 3.2 As suas perguntas, na tela de hoje

| Pergunta | Hoje | Onde está a resposta |
|---|---|---|
| Vejo o resultado antes de efetivar? | **Sim** | "Classificar a lista" |
| O que confiro é o que grava? | **Sim, garantido** | Assinatura |
| Que regras formaram a ordem? | **Não**. Os critérios só aparecem se sobrar empate sem solução | — |
| Por que esta posição? | **Não** antes; mal, depois | Página do ato |
| Como a nota foi calculada? | **Não**. Mostra só a nota final | Resultados e ficha do barema |
| Que desempate foi aplicado? | **Não** antes; de forma ambígua, depois (achado A1) | Página do ato |
| Por que está sem posição? | **Sim** | "Participantes considerados sem posição" |
| Por que nem aparece? | **Não**. Quem saiu numa Etapa anterior não é citado | — |
| Quem entra por outra lista? | **Não**, em nenhuma tela que percorri | — |
| O que mudou desde a minha leitura? | **Só que mudou** | — |

### 3.3 Evidências

**A lista, hoje.** Quatro pessoas com 56 pontos ocupam do 17º ao 20º lugar, e quatro com 49 disputam a 25ª vaga.

![A lista hoje, sem o porquê](estudo-classificacao-explicavel-2026-12-27/capturas/hoje-1-a-lista.png)

**As três listas num gesto só.** Três atos irreversíveis, e a página mostra só contagens.

![A conferência das três listas hoje](estudo-classificacao-explicavel-2026-12-27/capturas/hoje-2-as-tres-listas.png)

**O cálculo mudou.** Com a conferência aberta, consolidei a nota que faltava, de Nilton. Ele entrou em 25º e **Hugo Ferraz saiu da
faixa da ampla; na PcD, ele já estava fora**. O GPS impediu a gravação, corretamente, mas a página não cita nenhum dos dois.

![O aviso de que o cálculo mudou, hoje](estudo-classificacao-explicavel-2026-12-27/capturas/hoje-4-o-calculo-mudou.png)

### 3.4 Achados no que já existe

São independentes da proposta, mas o incremento 1 resolve A1, A2 e A3.

- **A1. A página do ato pode indicar o critério errado.** Ela marca um "Critério que separou" por pessoa, e grava o **último** que
  separou alguém no grupo. Giovana (37ª), Fábio (38º) e João Pedro (39º) têm 41 pontos. Fábio ficou atrás de Giovana pela
  **experiência** (36 contra 46), e a página diz **data de nascimento**, que o separou de João Pedro. A ordem está certa; a leitura
  do motivo, não. Numa resposta a recurso, isso leva a comissão a justificar errado. O dado gravado basta para corrigir a tela.
- **A2. O gesto das três listas não avisa que falta avaliação.** A conferência de uma lista só traz esse alerta em destaque; a das
  três diz apenas "1 sem posição" (`interface/conducao_do_marco.py:593`).
- **A3. A página do ato lista critérios que não foram usados.** Quem não empatou com ninguém também aparece com os valores de todos.
- **A4. O corte da ampla diz "Fora da faixa" para quem segue por outra lista.** No Edital 900, Elisa, Kátia, Iara e Luan aparecem
  assim, e os quatro foram chamados à Entrevista. O estudo de 07/11 já registrava isso (D2). O incremento 3 resolve.

![A página do ato hoje: 38º lugar, com o critério trocado](estudo-classificacao-explicavel-2026-12-27/capturas/hoje-3-o-ato.png)

---

## 4. As lacunas, por consequência

1. **A comissão confirma sem poder justificar.** Vê a ordem, e não a razão. A explicação só aparece depois do ato irreversível.
2. **As decisões apertadas não se destacam.** A última vaga definida por desempate tem o mesmo peso visual do 1º lugar.
3. **O efeito entre listas fica para o fim.** Na PPI, 5 das 9 pessoas da faixa também estão dentro das vagas da ampla. Hoje isso só
   aparece na ocupação, dois atos depois, como "5 a ocupar".
4. **A ausência não se explica.** Marina, eliminada na primeira Etapa, não está em nenhuma lista, e nada diz por quê.
5. **"Mudou" sem dizer o quê** obriga a conferir tudo de novo, ou a confirmar sem conferir.

---

## 5. O que dá para reaproveitar

| Já existe | Uso | O que falta |
|---|---|---|
| Trajetória do desempate | O porquê de cada posição | Chamá-la sobre o cálculo real |
| Tabela "critério a critério" da simulação | Desenho da comparação | Aceitar pessoas reais |
| Cálculo da faixa (`previa.corte_da_ordem`, `:468`) | A linha da faixa prevista | Nada: é pura e pública |
| Rodada de ocupação da simulação | Quem também está nas vagas da ampla | Passar as três ordens reais |
| Reprodução do ato | A explicação depois de classificada | Uma tela que a chame |
| Comparação ato × cálculo (`classificacao/application/selectors.py:497`) | "O que mudou" | Nomes e efeito na faixa |
| Página "Confira antes de classificar" | O lugar da conferência | Nada: evita etapa nova |

**A prova.**

- no Edital de títulos, a ordem refeita com a trajetória é idêntica à do cálculo nas três listas, sem consulta nem gravação a mais;
- nos cinco bancos, os **20 atos por pontuação** foram refeitos com zero divergência, com 2 consultas cada, inclusive três já sucedidos;
- 3.000 pessoas com dois critérios levam 4 ms só na ordenação. O cálculo inteiro da lista de 62 levou 15 ms e 9 consultas.

---

## 6. A proposta

**Princípio: a explicação mora onde a pergunta nasce.** Nenhuma página obrigatória nova, nenhum "li e conferi" a marcar. Quem confia
na ordem continua com os mesmos dois cliques de hoje.

### Tela 1 — A lista, com o porquê (incremento 1)

Três níveis de profundidade:

- **no alto**, cinco números e "Antes de classificar, olhe". Esse bloco só existe quando há o que olhar;
- **na linha**, uma frase: "Pela nota", ou de quem é a mesma nota e o critério que decidiu, com os dois valores;
- **ao abrir a linha**, a conta da nota e a comparação entre os empatados.

![Proposta: o alto da lista](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-1-a-lista.png)

![Proposta: a linha aberta, na fronteira da faixa](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-1-o-porque.png)

A frase compara sempre com a pessoa **imediatamente à frente**, e por isso corrige o A1. A linha tracejada é a faixa **prevista**: o
corte continua sendo outro ato, e a tela diz isso.

### Telas 2 e 4 — A conferência, de uma lista e das três (incremento 1)

As páginas são as de hoje. A de uma lista nomeia quem falta avaliar e o último da faixa prevista. A das três ganha os mesmos alertas
(A2) e uma linha por lista. A coluna "quem está em duas faixas" fica para o incremento 3.

![Proposta: as três listas juntas](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-4-as-tres-listas.png)

### Tela 6 — Depois de classificada (incremento 1)

A mesma explicação, refeita **do que o ato guardou**, e não do cálculo de hoje. Os identificadores vão para "Dados técnicos". Num ato
que sucedeu outro, a página diz o que mudou de um para o outro.

![Proposta: a página do ato](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-6-depois-de-classificada.png)

### Tela 3 — O que mudou (incremento 2)

![Proposta: o que mudou desde a leitura](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-3-o-que-mudou.png)

### Tela 5 — Uma pessoa, do começo ao fim (incremento 3)

Responde a quem pergunta por um nome, que é como o candidato e o recurso perguntam.

![Proposta: o percurso de uma pessoa](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-5-uma-pessoa.png)

![Proposta: quem não está em nenhuma lista](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-5-fora-de-todas.png)

### Tela 7 — No sorteio (incremento 3)

A explicação do sorteio é outra: não há nota nem desempate, e a posição vem de um código. **Só aparece depois de sorteado.** A decisão
D-010 da spec 021 proíbe prévia da ordem com a semente conhecida, porque seria um ensaio do sorteio. A conferência prévia do sorteio é a
da **relação de participantes**, que já existe.

![Proposta: o sorteio explicado](estudo-classificacao-explicavel-2026-12-27/capturas/proposta-7-no-sorteio.png)

### 6.1 Como, por dentro

- **Um módulo de leitura** em `classificacao/application`, que recebe o cálculo, ou a reprodução do ato, e devolve por pessoa: as
  parcelas da nota, o par da frente, o critério, os valores e se está na faixa prevista. Não calcula ordem: chama
  `ordenar_com_trajetoria`.
- **Um só trecho de template** para a lista e para o ato, para que as duas nunca expliquem diferente.
- **As frases saem do critério publicado** no Edital, pela função que já escreve o documento. Nenhum texto livre, nenhuma IA.
- **Trava de coerência:** se a ordem com trajetória diferir da calculada, ou se a reprodução divergir do ato, a página mostra a ordem
  **sem** a explicação e avisa. Melhor explicação nenhuma do que uma falsa.

### 6.2 A garantia de que o conferido é o gravado

Ela já existe e não muda. O teste com Nilton exercitou os dois caminhos: a página seguinte avisou, e a gravação foi recusada.

Para dizer **o que** mudou, o formulário leva um retrato da leitura (pessoa, posição, nota e faixa), **assinado pelo servidor**. Mede
2 KB com 62 pessoas, 19 KB com 500 e 77 KB com 2.000. Serve só para mostrar a diferença: quem decide se grava continua sendo a
assinatura de hoje. Não cria tabela nem guarda rascunho.

---

## 7. Impactos, riscos e casos de borda

| Risco | Tratamento |
|---|---|
| **Página mais carregada** | Uma coluna e um bloco; o resto fica recolhido. O teste é a comissão usar a tela, e ele ainda não foi feito |
| **Faixa prevista lida como resultado** | Diz "iria", e o corte segue sendo ato próprio. Ver a decisão 2 |
| **Dado pessoal** (data de nascimento, modalidade) | Mesma porta de hoje: gestão, presidência e auditoria. A página do ato já mostra a data. Nada vai ao portal nem à publicação |
| **Lentidão** | Incremento 1 não acrescenta consulta para o desempate; as parcelas do barema pedem uma por lista. O cruzamento do incremento 3 pede o cálculo da ampla (mais 9 consultas), e há testes que limitam consultas por página |
| **Testes que leem a tela** | A mudança toca duas páginas muito cobertas. É a maior parte do trabalho |

| Caso | Como a explicação se comporta |
|---|---|
| Empate que nenhum critério separa | "Mesma nota de X, e nenhum critério separou: dividem a posição" |
| Esse empate na fronteira, com corte estrito | O corte será recusado. O alerta diz isso **antes** da ordem |
| Valor de desempate não informado | "Não informado", com a consequência que o Edital publicou |
| O mesmo par em duas listas | Pode mudar: Fábio e João Pedro empatam em experiência nas duas, mas o grupo é outro. A explicação é **por lista** |
| Prioridade por grupo | A primeira razão passa a ser o grupo, antes da nota |
| Classificação só com Etapas de decisão | Não há nota: a explicação começa no desempate |
| Desempate por Etapa que não soma | Mostrada só na comparação, nunca na conta |
| Cotista retirado da reserva | Fora da lista reservada, com o motivo; segue na ampla |
| Cota à espera de verificação | A classificação é recusada, como hoje |
| Lista sem ninguém | Continua como hoje; sem bloco de alertas |
| Ato anterior a esta melhoria | Explicado do mesmo jeito: não depende de dado novo |
| Ato sucedido ou regra retificada | Lê a versão que o ato cita, nunca a vigente |
| Quem **não chegou** a um ato antigo | O ato não guarda essas pessoas. O motivo sai dos registros com data até a do ato. Ver a decisão 3 |

---

## 8. Recomendação

**Não construir nada** também é opção. Custa zero em código, e a comissão continua com a página do ato. O preço é a explicação só
aparecer depois do ato irreversível, e com o A1 induzindo ao motivo errado. Se nada for aprovado, sugiro corrigir ao menos **A1 e A2**,
que são pequenos.

**Incremento 1 — a lista se explica.** Telas 1, 2, 4 e 6. Resolve A1, A2 e A3. Está pronto quando a comissão, sem ajuda, explicar três
posições de uma lista com empate na última vaga, e a suíte provar que a explicação bate com a ordem em todos os modelos por pontuação.

**Incremento 2 — o que mudou.** Tela 3. Faz sentido logo depois do 1, porque usa a mesma leitura.

**Incremento 3 — uma pessoa e o cruzamento.** Telas 5 e 7, os selos "entraria pela ampla" e o A4. É a parte que mais cresce, e a que
mais depende do que a comissão disser depois do 1.

**O que não recomendo:**

- etapa ou "de acordo" obrigatório: a página de confirmação já é o segundo passo;
- guardar o texto da explicação no banco: ela se refaz do que o ato guarda;
- simular "e se" com notas reais: convida a ajustar o resultado, e a composição já tem simulação com pessoas fictícias;
- relatório em PDF da explicação: repetiria a tela;
- prévia da ordem do sorteio, pela D-010.

### Decisões que são suas

1. **Qual escopo?** Recomendo o incremento 1 e uma conversa com a comissão antes dos outros.
2. **A faixa prevista aparece antes de classificar?** Recomendo que sim, no condicional. Contra: a comissão vê quem entra e quem sai
   antes do ato. A favor: ela já conta as vagas na lista hoje, e o cálculo não tem o que ajustar.
3. **Quem não chegou à lista entra em atos antigos?** Recomendo que sim, dizendo que o motivo foi lido dos registros, e não do ato.
4. **Quem vê o percurso de uma pessoa?** A ficha da inscrição só abre com a permissão do Gestor. Quem só preside não entra nela, e
   preside a classificação. Recomendo abrir o percurso pela lista, com a mesma porta da classificação.

---

## 9. O que este estudo não fez

- Ninguém da comissão usou os protótipos. A clareza da proposta é julgamento meu.
- Não medi listas reais grandes: só a ordenação, com 3.000 pessoas geradas.
- Não exercitei empate sem solução, prioridade por grupo nem corte estrito recusado nestes bancos. Esses casos vêm da leitura do código.
- Nos protótipos, algumas frases de resumo foram escritas à mão a partir dos dados: as das telas 3 e 4, os efeitos da tela 6 e a
  linha "Nota". As posições, as contas e os desempates saem do cálculo.

## 10. Como refazer

Os roteiros estão em [reproducao/](estudo-classificacao-explicavel-2026-12-27/reproducao/). Conferi que, num banco limpo, produzem a
mesma ordem.

| Roteiro | O que faz |
|---|---|
| `montar_154.py` | Monta o Edital de títulos com as 62 inscrições, pelos comandos do GPS, num banco migrado e com as Unidades semeadas |
| `nilton.py` | Consolida a avaliação que faltava |
| `gera.py`, `percurso.py` | Extraem do motor, só com leitura, os dados dos protótipos |
| `prova.py` | Refaz os atos e compara |
| `prototipo.py` | Gera o `prototipos.html` a partir de `dados/` |

Rodam de `backend/`, com `DJANGO_SETTINGS_MODULE=exp_settings`, `PYTHONPATH` na pasta dos roteiros e `DB_NAME` num banco descartável.
