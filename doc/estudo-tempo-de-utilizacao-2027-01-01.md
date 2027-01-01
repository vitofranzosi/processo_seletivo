# Estudo: quanto tempo o candidato realmente usa o GPS para se inscrever

*01/01/2027. Só estudo: nada foi implementado. Os roteiros e a simulação estão na [pasta do estudo](estudo-tempo-de-utilizacao-2027-01-01/).*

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
