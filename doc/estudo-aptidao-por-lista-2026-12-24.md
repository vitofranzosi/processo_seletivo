# Estudo — quem foi aceito numa lista e chamado também por outra some do pacote

**Data**: 24/12/2026 · **Base**: `main` em `2e4eab76` · **Natureza**: investigação, com um teste de reprodução.
Nenhum código de produto e nenhuma spec mudou.

> **Governança.** A regra de quem está apto para formalização é de domínio, e a decisão é do usuário. Este estudo
> reproduz o caso, compara as saídas e recomenda uma. Nada aqui vira escopo por estar escrito.

## O que se pede decidir

**Quem foi aceito numa lista do curso continua apto para formalização enquanto a chamada pela outra lista está em
aberto, ou depois de indeferida?**

A recomendação é **sim** (alternativa B): cada lista responde por si, e um aceite só deixa de valer por um ato que o
alcance. Hoje a resposta é não.

## O que acontece hoje

A mesma pessoa pode ser chamada por duas listas do mesmo curso, a ampla concorrência e a reservada. A FR-3669 da `117`
olha uma chamada só, a mais recente do Edital, sem perguntar de qual lista ela é
(`_chamadas_mais_recentes`, em `backend/processo_seletivo/formalizacao/application/conjunto.py`). O resultado depende da
ordem em que a comissão chamou:

| Aceita na lista chamada… | A outra chamada está… | Ocupa a vaga em que foi aceita? | Vai no pacote? |
|---|---|---|---|
| primeiro | em aberto | sim | **não** |
| primeiro | indeferida | sim | **não** |
| por último | em aberto | sim | sim |
| por último | indeferida | sim | sim |

As quatro linhas dão o mesmo resultado com a ampla chamada antes da reservada e com a reservada antes da ampla. Nos oito
casos, a apuração da lista aceita conta a vaga como ocupada e não está obsoleta. Portanto, a vaga e o pacote se
contradizem: o GPS diz que a vaga é da pessoa e não manda os documentos dela ao setor.

**O caso mais provável não tem decisão nenhuma contra a pessoa.** Ana aceita a vaga da reservada e entra no pacote.
Depois abre uma vaga na ampla, e a comissão chama Ana por ela. Nesse instante Ana some do pacote, sem ter respondido e
sem que ninguém tenha mexido no aceite. A ordem inversa também existe, mas só se as duas chamadas saírem antes do
aceite: depois de aceita na ampla, ela não pode mais ser chamada pela reservada, e o GPS recusa com `fora_da_faixa`.

**Quem perde.** O setor não vê a pessoa nem abre os arquivos dela, porque o acesso usa a mesma regra (FR-3664). O Centro
de controle não a conta entre as aptas. A página do setor não avisa que ela ficou de fora. Com a `219`, ela sai também
da planilha de matrícula, e ali a tela mostra a razão.

A reprodução está em `backend/tests/integration/formalizacao/test_aptidao_em_duas_listas.py`, com 12 casos.

## Por que a regra atual parece engano, e não escolha

- A `117` escreveu "duas chamadas da mesma inscrição: vale a mais recente" pensando na segunda chamada depois da
  primeira. Nem a spec nem o diagnóstico dela mencionam duas listas, e o teste que prende a regra usa duas chamadas da
  mesma lista.
- A `208` decidiu depois, em separado, até onde cada desfecho alcança: só a desistência vale para o curso inteiro
  (FR-11206). O indeferimento numa lista não diz nada sobre a outra. A aptidão ficou de fora dessa regra.

## As alternativas

Cada uma foi medida com um protótipo que troca só a escolha da chamada, fora do repositório.

| | Regra | Aceita, outra em aberto | Aceita, outra indeferida | Testes atuais que mudam |
|---|---|---|---|---|
| **A. Manter** | a chamada mais recente do Edital decide | fora | fora | nenhum |
| **B. Por lista** (recomendada) | em cada lista vale a chamada mais recente; basta uma delas incluir | **vai** | **vai** | nenhum |
| **C. Por lista, só as decididas** | como a B, mas a chamada em aberto nunca conta | **vai** | **vai** | `test_vale_a_chamada_mais_recente` |
| **D. A última decidida do Edital** | ignora as em aberto, sem olhar a lista | **vai** | fora | `test_vale_a_chamada_mais_recente` |

"Testes atuais" são os 752 da formalização, da convocação e da tela da planilha, sem contar os da reprodução. A `219`
ainda não está na `main`, e o teste dela que prende a regra atual (`test_nas_duas_listas_do_curso_vale_a_chamada_mais_recente`)
muda em B, C e D.

Uma quinta saída, perguntar à apuração quem ocupa vaga, foi descartada sem protótipo. O titular ocupa a vaga desde a
apuração, antes de ser chamado, e seria preciso cruzar com o aceite de qualquer modo.

- **A** só se sustenta se a intenção for "enquanto há outra chamada, nada segue". Nem assim cobre o indeferimento, que
  encerra a outra chamada e deixa a pessoa fora para sempre.
- **D** resolve metade: a pessoa volta ao pacote enquanto a outra está em aberto e some quando ela é indeferida.
- **C** acompanha a vaga em todos os casos medidos, inclusive quando a pessoa aceita e é chamada de novo na mesma lista.
  O preço é inverter um caso-limite que a `117` decidiu por escrito.
- **B** corrige o que há entre as listas e preserva o que a `117` decidiu dentro de uma lista.

## A recomendação: B

Um texto possível para a FR-3669, a fechar na spec:

> A pessoa está **apta para formalização** quando, em alguma lista do Perfil e marco, o desfecho vigente da convocação
> vigente da **chamada mais recente daquela lista** é um dos que incluem. Se mais de uma lista incluir, ela aparece uma
> vez, pela mais recente das que incluem. A leitura MUST ser feita na hora.

**O que muda para quem usa:**

- A pessoa aceita fica no pacote até que um ato alcance o aceite dela: a correção do próprio aceite, a inércia ou a
  desistência do curso. A renúncia à espera de registro continua tirando.
- Os documentos passam a ser os da chamada aceita, que são os conferidos para aquele aceite (FR-3670, a emendar junto).
- Se o motivo do indeferimento na segunda lista também derruba o aceite da primeira, como um documento falso, a comissão
  precisa corrigir o aceite. O GPS não deduz isso, e a vaga já funciona assim hoje.
- O setor pode receber a pessoa enquanto a outra chamada está em aberto. Se ela aceitar também pela outra lista, continua
  aparecendo uma vez, com os documentos da mais recente das duas chamadas. A página do setor não mostra a lista nem a
  modalidade.
- A planilha da `219` acompanha sem código próprio, porque usa o mesmo seletor. A razão "a convocação mais recente é
  outra" continua servindo para duas chamadas da mesma lista.

**Um ponto a saber antes de dizer sim.** Com `RENUNCIA_A_VAGA` desligada, que é o padrão de produção, a desistência
registrada numa lista não alcança a outra (FR-11282 da `208`). Na B, quem aceitou uma e desistiu da outra segue no
pacote, e continua ocupando a vaga aceita. Com a chave ligada, a desistência tira das duas, como hoje.

## O que a recomendação não resolve

Dois achados vizinhos, que não dependem desta decisão e não foram corrigidos:

1. **Aceita nas duas listas, a pessoa ocupa duas vagas**, uma na ampla e outra na reservada, e as duas apurações as
   contam. No pacote ela vai uma vez. Que lista prevalece é a pergunta que a `184` deixou pendente de decisão
   institucional (`specs/184-vaga-acrescida-com-modalidades/homologacao.md`, seção 4).
2. **Quem já aceitou pode ser chamado de novo na mesma lista**, se a comissão justificar a precedência. A pessoa some do
   pacote até a nova chamada ser decidida, e a B mantém isso. O conserto natural é recusar essa chamada, e não mudar a
   aptidão.

O portal também mostra uma convocação por inscrição, a mais recente que a pessoa pode ver
(`vigentes_por_inscricao`, em `convocacao/application/selectors.py`). Quem foi aceito numa lista e indeferido na outra
vê o indeferimento, e não a vaga aceita. É a mesma confusão entre listas noutra tela, e pede decisão própria.

## Se a resposta for sim

Especificar pelo fluxo do Spec Kit, depois que a `218`, a `219` e a `220` estiverem na `main`, porque a `218` também mexe
em `conjunto.py`. A mudança fica em `_chamadas_mais_recentes`. Emendam-se a FR-3669, a FR-3670 e o caso-limite da `117`,
com a redação anterior preservada, e mudam o teste da `219` e as asserções de aptidão do teste de reprodução.
