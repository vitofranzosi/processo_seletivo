# Estudo: quanto tempo o candidato realmente usa o GPS para se inscrever

*01/01/2027. Só estudo: nada foi implementado. Os roteiros e a simulação estão na [pasta do estudo](estudo-tempo-de-utilizacao-2027-01-01/).*

> **A recomendação mudou no mesmo dia.** A parte 2, no fim, compara esta estimativa com uma alternativa mais simples: contar quantas inscrições chegaram ao envio em até 2, 3, 5, 10 ou 15 minutos de relógio. **Recomendo a alternativa, e não implementar a estimativa.** A parte 1 fica como registro.

# Parte 1: estimar o tempo de uso

## A resposta

**Dá para estimar, sem acompanhar ninguém e sem registrar passo novo.** O GPS distingue a Maria, que fez tudo em 8 minutos, do João, que levou dois dias e usou o sistema por 12. Mas é estimativa: serve para o conjunto, e não para uma pessoa. Por isso recomendo mostrar **uma faixa**, e não um número só.

## Como se calcula

O GPS já grava a hora de cada passo: clique, e-mail, código, cadastro, abertura do formulário, cada gravação, cada documento e o envio.

1. Medem-se os intervalos entre um passo e o seguinte.
2. Intervalo curto conta como uso. Intervalo longo conta como pausa, e sai.
3. A soma dos curtos é o tempo estimado.

João, por exemplo: 1 + 2 + 2 + 1 + 2 + ~~2 dias~~ + 1 + 1 = 10 minutos. Ele usou 12: os 2 minutos em que releu a página ao voltar ficaram colados à pausa, e saíram com ela.

## Nove candidatos, pelas telas do portal

Roteiros rodados no portal, com o relógio andando. As colunas da direita são a estimativa conforme o intervalo máximo que ainda conta como uso.

| Roteiro | Decorrido | **Uso real** | 10 min | **15 min** | 30 min | **60 min** |
|---|---:|---:|---:|---:|---:|---:|
| Maria, tudo de uma vez | 8 min | **8** | 8 | **8** | 8 | **8** |
| João, volta dois dias depois | 48 h | **12** | 10 | **10** | 10 | **10** |
| Digitaliza um documento e volta à noite | 6 h | **9** | 7 | **7** | 7 | **7** |
| Para três vezes em três dias | 72 h | **10** | 4 | **4** | 4 | **4** |
| Atende o telefone por 10 minutos | 18 min | **8** | 7 | **18** | 18 | **18** |
| Almoça por 25 minutos | 33 min | **8** | 7 | **7** | 33 | **33** |
| Usa leitor de tela, devagar | 45 min | **45** | 34 | **45** | 45 | **45** |
| Preenche 25 minutos sem salvar | 32 min | **32** | 7 | **7** | 32 | **32** |
| Troca do celular para o computador | 58 min | **8** | 7 | **7** | 7 | **58** |

Pausas de horas ou dias saem sempre. Dois erros sobram:

- **O intervalo entre 15 e 60 minutos.** O almoço e o preenchimento demorado são iguais para o GPS.
- **Muitas voltas.** Quem para três vezes perde, em cada uma, os minutos em que releu a página: usou 10, e a conta dá 4 em qualquer limite. Para uma pessoa o erro é grande; na mediana de muitas, pesa pouco se a maioria não para tantas vezes.

## Por que uma faixa

Com um limite só, é preciso escolher o erro. O de 15 minutos diz "7" de quem preencheu por 32, e **esse erro favorece o GPS**: é o pior que um número de apresentação pode ter.

A saída é calcular os dois, com 15 e com 60 minutos, e mostrar a faixa. Simulei 20 mil inscrições em cinco situações, **todas supostas**, para ver onde ela falha:

| Situação suposta | Uso real | Decorrido | 15 min | 60 min | Com 30 pessoas, o uso real passou da faixa por mais de 3 min |
|---|---:|---:|---:|---:|---:|
| Quase todos de uma vez | **16** | 20 | 16 | 17 | 0% |
| Metade interrompe | **16** | 48 | 15 | 17 | 0% |
| Muitas pausas curtas | **16** | 47 | 16 | 36 | 0% |
| Muita gente lenta | **23** | 42 | 22 | 28 | 0% |
| Formulário longo, salvo uma vez | **32** | 40 | 17 | 33 | 5% |

- Faixa estreita quer dizer estimativa boa. Faixa larga é o próprio GPS avisando que não sabe.
- O uso real típico ficou dentro da faixa nas cinco situações.
- **Para apresentação, usa-se sempre o número de cima**, que não favorece o GPS.

*São medianas, em minutos. Nenhum número acima mede candidato de verdade.*

## A margem de erro

| Erro | Tamanho | Para que lado |
|---|---|---|
| O tempo de releitura na volta de uma pausa longa | alguns minutos por pausa | para menos |
| Pausa de até 15 minutos | até 15 minutos cada | para mais |
| Intervalo de 15 a 60 minutos | é a largura da faixa | os dois |
| Uso fora do GPS, como procurar um documento | não se separa | para mais |

**O que nenhuma simulação dá é o erro real.** Para isso bastam seis a oito pessoas de fora, na homologação, com alguém cronometrando. Sem esse teste, eu não usaria o número num pitch.

## O que já existe e o que faltaria

| | Hoje | Faltaria |
|---|---|---|
| A hora de cada passo até abrir o formulário | grava, e apaga 30 dias depois do último movimento | nada |
| A hora de cada gravação, documento e envio | grava na trilha, e não apaga | nada |
| O resultado, quando os passos se apagam | — | dois números por jornada concluída, arredondados |
| A conta e a frase no relatório | — | uma mudança pequena, sem tela nem rotina nova |

**O arredondamento muda junto.** Hoje "cerca de 5 minutos" cobre de 3 a 7. Para poder dizer "até 5 minutos", arredonda-se sempre para cima.

## Privacidade

- **Não há** registro novo do que a pessoa faz: nem mouse, nem teclado, nem página aberta.
- **Há** uma informação nova guardada sobre quem se inscreveu: quanto usou o sistema, arredondada para cima, sem nome. Como as durações de hoje, quem opera o banco poderia compará-la com as datas das inscrições. Entra no [parecer ao encarregado](../specs/266-jornada-de-inscricao/dados-pessoais.md).
- **Uma finalidade a mais:** hoje a trilha só serve para contar retomadas. Somar o tempo entre atos precisa constar do parecer.
- No Edital com menos de cinco inscrições ativas, não aparece (`271`).

## Se decidirmos depois

| Parte | Dá para reconstruir? |
|---|---|
| Do formulário aberto ao envio | **sim, sempre**: a trilha não se apaga |
| Do clique ao formulário aberto | **só até 30 dias** depois do último movimento de cada pessoa. Depois disso, não |

**Corrijo o que eu disse antes:** não é preciso decidir antes de ligar a coleta. A perda começa trinta dias depois das primeiras inscrições. Decidir antes continua melhor por outro motivo: o encarregado avalia tudo de uma vez.

## As alternativas

| | O que é | Avaliação |
|---|---|---|
| A. Só o tempo decorrido | como hoje | João aparece com dois dias |
| B. Um limite só | a soma com 15 ou 30 minutos | simples, e erra sem avisar |
| **C. A faixa** | **a mesma soma, com 15 e com 60** | **avisa quando não sabe, com os mesmos dados** |
| D. Só quem fez de uma vez | a mediana dessas pessoas | exata, mas descarta quem teve dificuldade, e favorece o GPS |
| E. Acompanhar a página aberta | um sinal do navegador a cada minuto | mais precisa, e é o monitoramento que você não quer |
| F. Só cronometrar pessoas | seis a oito, na homologação | mede de verdade, poucas vezes. Completa a C |

## O que recomendo

1. **Aprovar a C**, com limites de 15 e 60 minutos. Antes eu havia sugerido 30; a simulação não sustenta.
2. **Cronometrar seis a oito pessoas** antes de citar o número fora do Ifes.
3. **Não mostrar a faixa** quando ela passar de 10 minutos de largura: a página diz que não dá para estimar.

Na tela, ficaria uma linha a mais:

> **Tempo de uso estimado:** entre 10 e 15 minutos
> *Soma só os intervalos curtos entre um passo e outro. Pausas longas não entram.*

E o que se poderia dizer num pitch, com números de verdade no lugar destes:

> "Metade das inscrições precisou de até 15 minutos de uso do GPS."

Os "90% concluíram" são de **jornadas**, e não de candidatos, e contam quem só clicou por curiosidade.

## O que decidir

Se a faixa entra no GPS. Não é urgente para os PRs atuais, e fica barato enquanto nenhuma jornada tiver se fechado em produção.

---

# Parte 2: contar quantas chegam ao envio em até 5 minutos

## A resposta

**É melhor do que a estimativa, e responde à pergunta certa.** "41% das jornadas concluídas chegaram ao envio em até 5 minutos" é contagem, e não suposição. E a intuição de que muita gente termina antes de 5 minutos tem base: as faixas precisam começar abaixo disso.

**Uma correção é obrigatória antes de ligar a coleta.** O arredondamento de hoje inflaria esse número.

## Há volume abaixo de 5 minutos?

Contei, num navegador de verdade, o que as telas pedem hoje:

| | Documentos | Toques | Teclas | Trabalho mínimo |
|---|---:|---:|---:|---:|
| Primeiro acesso, sem conta | 2 | 24 | 87 | **1 min 31 s**, mais a espera do código |
| Já conectado, cadastro completo | 1 | 10 | 11 | **31 s** |

O mínimo é de quem conhece a tela, não erra e não lê (modelo de teclas de Card, Moran e Newell). Gente de verdade leva algumas vezes isso. Supondo duas vezes e meia, quem já tem cadastro fica perto de 2 minutos, e quem é novo, perto de 5.

Com uma faixa só, "até 5 minutos", os dois grupos se misturariam. Com 2, 3 e 5, aparece o que o cadastro único do GPS poupa. **Quanto é esse volume, só o primeiro Edital dirá.**

## O arredondamento de hoje erra a favor do GPS

A `266` arredonda para o múltiplo de 5 mais próximo. Quem levou 7 minutos e 59 segundos fica guardado como "5". Em 100 mil inscrições simuladas, com tempos **supostos**:

| Até | De verdade | Com o arredondamento de hoje | Com o proposto |
|---|---:|---:|---:|
| 2 min | 13% | não sabe | 13% |
| 3 min | 27% | 27% | 27% |
| **5 min** | **49%** | **69%** | **49%** |
| 10 min | 73% | 76% | 73% |
| 15 min | 77% | 78% | 77% |
| 30 min | 82% | 83% | 82% |
| 1 h | 87% | 87% | 87% |
| 24 h | 95% | 95% | 95% |

Vinte pontos a mais, exatamente no número que iria para a apresentação.

## A menor mudança

Arredondar **sempre para cima**: de minuto em minuto até 5, de 5 em 5 até uma hora, de hora em hora até um dia, e depois em dias. Todas as faixas ficam exatas. É uma função do código, **sem migration, sem campo novo e sem passo novo**.

Precisa estar pronta antes de a primeira jornada se fechar, trinta dias depois do último movimento: fechada, ela só guarda o arredondado. Nada se perdeu até aqui, porque a coleta nunca esteve ligada em produção.

## Como ficaria

![Protótipo no computador, com dados fictícios](estudo-tempo-de-utilizacao-2027-01-01/prototipo-faixas-1280.png)

- A frase responde à pergunta. A tabela a sustenta.
- No celular, ficam a faixa, a contagem e o percentual ([captura](estudo-tempo-de-utilizacao-2027-01-01/prototipo-faixas-375.png)).
- Os três tempos medianos continuam recolhidos, e passam a dizer "até", e não "cerca de".
- O bloco segue as omissões que já existem: nada com menos de cinco inscrições ativas, e grupo de começo com menos de cinco não se detalha.

**Novos e recorrentes: sim, dá para separar.** O GPS já guarda se a pessoa começou no primeiro acesso, com cadastro incompleto ou completo.

## O que o número não diz

- **Só fala de quem concluiu.** Um sistema difícil, em que só os rápidos terminam, teria um número ótimo. Por isso anda sempre ao lado da taxa de conclusão.
- **Começa no clique.** Ler o Edital e separar documentos antes não entram.
- **Inclui as pausas.** Quem parou para almoçar conta como demorado. Este erro é **contra** o GPS, e por isso o número se defende.
- **Um caso erra a favor:** quem clica num aparelho, desiste antes do e-mail e recomeça noutro conta como uma desistência e uma inscrição rápida.

## Privacidade

Nenhum dado novo e nenhum passo novo. Muda a precisão abaixo de 5 minutos: hoje o GPS guardaria "5", e passaria a guardar "2" ou "3". Quem opera o banco teria um pouco mais de facilidade para ligar o registro a uma inscrição em vaga pequena, comparando datas. Para conter isso, o tempo até abrir o formulário continua de 5 em 5. É uma linha a mais no [parecer](../specs/266-jornada-de-inscricao/dados-pessoais.md).

## As duas propostas, lado a lado

| | Estimar o tempo de uso | Contar por faixa |
|---|---|---|
| **Utilidade** | quanto esforço exigiu | quantos terminaram rápido |
| **Confiabilidade** | depende da regra; errou a pessoa que parou três vezes com os dois limites de acordo | contagem exata |
| **Explicar a um gestor** | pede ressalva | uma frase |
| **Privacidade** | mais um dado, e um uso novo da trilha | o mesmo dado, mais preciso abaixo de 5 minutos |
| **Manutenção** | dois limites a calibrar, e um teste com cronômetro | uma função |

## O que recomendo

1. **Implementar as faixas**: 2, 3, 5, 10, 15 e 30 minutos, 1 hora e 24 horas.
2. **Não implementar a estimativa de uso.**
3. **Cronometrar seis a oito pessoas** continua valendo, e não depende de código: mostra onde elas hesitam.

## Uma pista para deixar mais rápido

Medir não deixa nada mais simples. A contagem mostrou onde há toque a economizar: cada documento pede **quatro**, três para escolher o arquivo e mais um em "Anexar". Com seis documentos, são 24. Anexar assim que o arquivo é escolhido tiraria um por documento, e o risco de alguém escolher e esquecer de anexar. É assunto de outra entrega, com teste próprio.
