# Estudo — quem foi aceito numa lista e chamado também por outra some do pacote

**Data**: 24/12/2026 · **Base**: `main` em `2e4eab76` · **Natureza**: investigação, com um teste de reprodução.
Nenhum código de produto e nenhuma spec mudou. **Revisto no
mesmo dia**, depois da conferência nas normas que o usuário pediu.

> **Governança.** A regra de quem está apto para formalização é de domínio, e a decisão é do usuário. Este estudo
> reproduz o caso, compara as saídas e recomenda uma. Nada aqui vira escopo por estar escrito.

## Onde está a decisão

O usuário concordou, em 24/12/2026, em corrigir o desaparecimento de quem mantém um aceite válido, com quatro condições:
conferir as normas, distinguir o indeferimento pela causa, separar por tipo de seleção e investigar quem é aceito na
reserva e depois alcançado pela ampla. **A alternativa B, como estava, não atende à segunda**: ela preservava o aceite
diante de qualquer indeferimento. A recomendação passou a ser a **B com o alcance declarado**, descrita adiante.

**Decidido pelo usuário em 24/12/2026:** quem registra o indeferimento de quem tem aceite noutra lista declara se ele vale só
para aquela lista ou para o curso.

| Ponto | Resultado da conferência |
|---|---|
| 1. Duas listas não são duas vagas | **Confirmado no texto.** O GPS descumpre isso no caso sucessivo |
| 2. O indeferimento depende da causa | **Confirmado**, e são três causas, não duas. A mesma causa tem efeito diferente conforme o Edital |
| 3. Cada tipo de seleção tem a sua norma | **Confirmado.** A regra da aptidão não pode deduzir o alcance pelo tipo |
| 4. Aceito na reserva, depois alcançado pela ampla | **Nenhuma norma lida responde.** A pergunta para a instituição está adiante |

O [estudo da concorrência concomitante](estudo-concorrencia-concomitante-2026-11-07.md), de 07/11, já tratava dos pontos 2
e 4 (QC4 e QC7), e a primeira versão deste texto não o citou. Ele deixou a leitura da Resolução CS nº 10/2017 como
condição para decidir; ela está feita aqui.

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

## O que as normas dizem

Aqui, **texto** é o que está escrito, e **leitura** é interpretação nossa. A leitura é técnica e não substitui a
manifestação da Procuradoria.

### 1. Duas listas não são duas vagas

**Texto.** A Resolução CS nº 10/2017 diz que o cotista concorre "concomitantemente" às duas (arts. 1º e 2º, § 1º). Os
aprovados "dentro do número de vagas oferecido para ampla concorrência não serão computados" na reservada (§ 2º dos dois
artigos). O 8.8 do Edital 35/2026 classifica na ampla quem foi sorteado dentro das vagas das duas listas.

**No GPS.** O caso simultâneo está certo. O sucessivo não: aceita na reservada e depois na ampla, a pessoa ocupa as duas.
O registro próprio está em [achado-dupla-ocupacao-2026-12-24.md](achado-dupla-ocupacao-2026-12-24.md).

### 2. O indeferimento tem três causas

| Causa | Texto | Alcança o aceite na outra lista? |
|---|---|---|
| **Autodeclaração não confirmada**, ou ausência na verificação | Edital 35, 8.10: sai da lista de pretos, pardos e indígenas, "permanecendo apenas na lista de ampla concorrência". O 6.9.15 diz o mesmo | **Não** alcança o aceite na ampla |
| **Documentação obrigatória** que não atende ao Edital | Edital 35, 8.6: "a matrícula não será efetivada e a vaga será disponibilizada para o próximo" | **Leitura: sim.** O texto não fala em listas, mas a matrícula é uma, e os documentos do 5.4 são os mesmos |
| **Autodeclaração falsa** | Resolução CS nº 61/2019, art. 16: eliminação do processo seletivo, com contraditório e ampla defesa | **Sim**, depois do procedimento próprio |

**A mesma causa não tem o mesmo efeito em todo Edital.** Por isso o GPS não pode ligar causa a efeito numa tabela:

- **A Orientação Normativa PRPPG nº 01/2019 diz outra coisa.** O art. 8º, § 6º, para a mesma autodeclaração indeferida,
  conclui que a pessoa "não poderá efetivar sua matrícula", sem ressalvar a ampla. O Edital 35 ressalva. A leitura que
  concilia os dois é que a Orientação trata da matrícula na vaga reservada, mas quem confirma isso é a instituição.
- **Os Editais de bolsista divergem entre si.** O 89 (4.11), o 90 (4.11) e o 173 (10.12) mantêm na ampla só quem foi
  indeferido **pelas características fenotípicas**, e calam sobre quem faltou à entrevista ou recusou a filmagem. O 140
  (8.12) mantém qualquer autodeclaração não confirmada. O 35 (8.10) mantém também quem faltou.
- **O 8.10 fala de pretos e pardos.** O Edital 35 não escreve a consequência para indígena nem para pessoa com
  deficiência.
- **O 57/2026 se contradiz**: o 8.10 mantém na ampla quem não compareceu, e o 8.11 o elimina.

**No GPS**, o indeferimento da convocação tem fundamento em texto livre, e nenhum campo diz a causa. A verificação da
autodeclaração feita numa Etapa já tira a pessoa só da reservada (`164`); o problema é o indeferimento registrado na
convocação.

### 3. Por tipo de seleção

| Tipo | Norma | O que muda para este caso | Editais lidos |
|---|---|---|---|
| **Pós-graduação** | Resolução CS nº 10/2017, que cobre lato e stricto sensu; ON 01/2019; Resolução CS nº 61/2019 | concorrência nas duas listas, e as três causas acima | 28, 35 |
| **Aperfeiçoamento** | o Edital cita a Resolução 10/2017 | o mesmo, com a contradição do 57 | 57 |
| **Técnico** | Lei nº 12.711/2012, com a Lei nº 14.723/2023; Portaria Normativa MEC nº 18/2012, art. 14 | a ampla vem **antes**: quem tem nota para ela é classificado nela, e só os demais vão às reservadas | 46 |
| **Graduação** | a mesma lei e a mesma Portaria | o mesmo modelo. Nenhum Edital de graduação foi lido, nem as regras do Sisu | nenhum |
| **Bolsista** (tutor, mediador, designer) | Portaria CAPES nº 309/2024, art. 13, VIII; os Editais aplicam também a Lei nº 15.142/2025, o Decreto nº 12.536/2025 e o Decreto nº 9.508/2018 | a pessoa participa "simultaneamente" da ampla; a chamada segue a tabela de posições. A Portaria manda cada Edital normatizar a vaga reservada não preenchida | 140, 173, 89, 90 |
| **FIC, vagas remanescentes e chamada pública** | sem reserva nos Editais lidos | uma lista só: o caso não existe | 58, 69, 77, 78, 125, 158 |

A Resolução CS nº 61/2019, sobre a verificação da autodeclaração, vale para "processos seletivos discentes". Bolsista não é
discente nesse sentido, e a Lei nº 15.142/2025 confirma a autodeclaração por regra própria: quem não a tem confirmada pode
seguir pela ampla, se tiver nota.

**Consequência.** O GPS não sabe o tipo da seleção, por decisão da `029`, e não deve deduzi-lo. O que vale para todos é
só isto: um aceite vale até que um ato o alcance. **Quais atos o alcançam é o Edital que diz**, e quem registra declara.

### 4. Aceito na reserva e depois alcançado pela ampla

**Nenhuma norma lida responde.** Procurado, sem achar: Resoluções CS nº 10/2017 e nº 61/2019; ON PRPPG nº 01/2019 e nº
07/2020 (esta, revogada); Recomendações da comissão de ações afirmativas da pós; Parecer nº 00283/2017 da Procuradoria,
que só trata de fraude; as páginas dessa comissão; Lei nº 12.711/2012; Portaria MEC nº 18/2012; Lei nº 15.142/2025 e o
decreto dela; Decreto nº 9.508/2018; IN MGI/MIR/MPI nº 261/2025; Portaria CAPES nº 309/2024; e os Editais acima.

| O que está escrito | O que não está |
|---|---|
| Quem está dentro das vagas da ampla não conta na reservada (Res. 10/2017, § 2º) | se "dentro das vagas" inclui a vaga da ampla que abre **depois**, por desistência |
| Sorteado dentro das vagas nas duas listas fica na ampla (Edital 35, 8.8) | o que ocorre quando a segunda lista chega depois do aceite |
| Se o cotista desiste da vaga reservada, ela vai ao próximo cotista (Res. 10/2017, § 3º) | se passar à ampla libera a reservada do mesmo modo |
| Os casos omissos são do Conselho Superior, ouvida a Câmara de Pesquisa e Pós-Graduação (Res. 10/2017, art. 12) | |

**Leitura.** O sentido do § 2º favorece passar a pessoa à ampla e liberar a reservada, porque é o que preserva a reserva
para quem depende dela. Contra isso pesa que o texto fala do número de vagas "oferecido" e de "aprovados", o que pode
significar só o resultado inicial, e que mudar quem já tem matrícula mexe num ato concluído. As duas leituras são
defensáveis, e o GPS não deve escolher.

**A pergunta para a instituição**, pronta para encaminhar:

> Numa seleção com reserva de vagas, uma pessoa inscrita na reserva foi convocada e aceita numa vaga reservada. Depois, por
> desistência de outra pessoa, a ordem de classificação da ampla concorrência chega a ela.
>
> 1. Ela passa a ocupar a vaga da ampla, e a reservada vai à próxima pessoa da reserva? Ou permanece na reservada, e a vaga
>    da ampla vai à próxima pessoa da ampla?
> 2. A resposta muda se ela só foi convocada e ainda não respondeu, se já aceitou ou se a matrícula já foi homologada?
> 3. Se ela passa à ampla, isso ocorre por ato da Administração ou depende da concordância dela?
> 4. Na pós-graduação, a autodeclaração não confirmada impede a matrícula também pela ampla (ON 01/2019, art. 8º, § 6º)
>    ou só pela reservada (Edital 35/2026, 8.10)?

Para a pós-graduação, a Resolução aponta o Conselho Superior, e a comissão de ações afirmativas da pós assessora. Técnico e
graduação e bolsistas precisam de resposta própria, porque a Resolução 10/2017 não os alcança. É a mesma pergunta da QC7
do estudo de 07/11 e da D-007 da `184`: uma resposta fecha as três.

## As alternativas

Cada uma foi medida com um protótipo que troca só a escolha da chamada, fora do repositório.

| | Regra | Aceita, outra em aberto | Aceita, outra indeferida | Testes atuais que mudam |
|---|---|---|---|---|
| **A. Manter** | a chamada mais recente do Edital decide | fora | fora | nenhum |
| **B. Por lista** | em cada lista vale a chamada mais recente; basta uma delas incluir | **vai** | **vai** | nenhum |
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
- **B** corrige o que há entre as listas e preserva o que a `117` decidiu dentro de uma lista. **Falta-lhe o alcance do
  indeferimento**, e por isso ela não basta sozinha.

## A recomendação revista: B com o alcance declarado

**O item 2 está decidido** (24/12/2026), sobre o item 1, com que o usuário já concordara. Os itens 3 a 5 são proposta, e a
especificação os leva para confirmação.

1. **Um aceite vale até que um ato o alcance.** Em cada lista decide a chamada mais recente daquela lista, e basta uma
   delas incluir. A chamada em aberto noutra lista não alcança o aceite.
2. **O indeferimento declara até onde vai quando a pessoa tem aceite noutra lista.** Quem registra escolhe, com o item do
   Edital, e nada vem marcado:
   - *vale só para esta lista*: o aceite na outra permanece. É o caso do 8.10 do Edital 35;
   - *vale para o curso*: alcança o aceite, que se encerra **no mesmo ato**, com o próprio desfecho e com a ciência de quem
     registra, como a desistência já faz (`208`). É a leitura do 8.6.

   A tela explica as duas com exemplos, e não deduz uma da causa. Sem a escolha, o GPS recusa registrar. Assim,
   nenhum indeferimento preserva nem derruba o aceite sozinho.
3. **A autodeclaração falsa não entra nessa escolha.** Ela elimina do processo seletivo e tem procedimento com
   contraditório; o GPS não deve permitir que um indeferimento de convocação faça as vezes dele.
4. **O tipo de seleção não aparece na regra.** O item do Edital sustenta a escolha.
5. **O indeferimento já gravado, sem alcance declarado, não é adivinhado.** A pessoa fica fora do
   pacote, mas a página do setor passa a dizer que há um aceite a confirmar, e a comissão resolve.

Um texto possível para a FR-3669, a fechar na spec:

> A pessoa está **apta para formalização** quando, em alguma lista do Perfil e marco, o desfecho vigente da convocação
> vigente da **chamada mais recente daquela lista** é um dos que incluem, e nenhum ato registrado noutra lista o alcança.
> Se mais de uma lista incluir, ela aparece uma vez, pela mais recente das que incluem. A leitura MUST ser feita na hora.

**O que muda para quem usa:**

- A pessoa aceita fica no pacote, com os documentos da chamada aceita (FR-3670, a emendar junto). A renúncia à espera de
  registro continua tirando.
- Ela pode seguir ao setor com a outra chamada em aberto. Se um indeferimento por documentação vier depois, sai do pacote
  e da ocupação ao mesmo tempo, e quem registra é avisado se os dados já saíram do GPS.
- A planilha da `219` acompanha sem código próprio, porque usa o mesmo seletor.
- Os outros desfechos continuam como a `208` os deixou: só a desistência alcança o curso inteiro. Não atendimento, inércia e
  reclassificação seguem nas perguntas QC2, QC3 e QC5 do estudo de 07/11.
- Com `RENUNCIA_A_VAGA` desligada, que é o padrão de produção, nem a desistência alcança a outra lista (FR-11282 da `208`):
  quem aceitou uma e desistiu da outra segue no pacote, como já segue ocupando a vaga.

O protótipo mediu a B, isto é, o item 1. Os itens 2 a 5 são novos e ainda não foram medidos.

## O que fica fora

1. **A dupla ocupação**: problema prioritário, com tratamento próprio, no
   [registro dela](achado-dupla-ocupacao-2026-12-24.md). No pacote, a pessoa vai uma vez.
2. **Quem já aceitou pode ser chamado de novo na mesma lista**, se a comissão justificar a precedência. A pessoa some do
   pacote até a nova chamada ser decidida. O conserto natural é recusar essa chamada, e não mudar a aptidão.
3. **O portal mostra uma convocação por inscrição**, a mais recente que a pessoa pode ver (`vigentes_por_inscricao`, em
   `convocacao/application/selectors.py`). Quem foi aceito numa lista e indeferido na outra vê o indeferimento.

## O próximo passo

O usuário autorizou preparar a especificação **depois que a `218`, a `219` e a `220` estiverem na `main`**. Em 24/12 nenhuma
delas estava. A mudança não espera a resposta da instituição, porque quem registra declara o alcance. A resposta à
pergunta 4 orienta essa escolha na pós-graduação. Emendam-se a FR-3669, a FR-3670 e o caso-limite da `117`, com a redação anterior
preservada, e mudam o teste da `219` e as asserções de aptidão do teste de reprodução.

## Como foi conferido

- **Lidos no texto integral**, extraído do PDF: as Resoluções CS nº 10/2017 e nº 61/2019, as ON nº 01/2019 e nº 07/2020, as
  Recomendações da comissão, a Portaria CAPES nº 309/2024, a IN nº 261/2025 e a Portaria MEC nº 18/2012 com as alterações
  até a de nº 1.127/2024. O Parecer nº 00283/2017 é imagem e foi lido página a página.
- **Lidos no Planalto só nos artigos sobre reserva**: Leis nº 12.711/2012 e nº 15.142/2025, Decretos nº 12.536/2025 e nº
  9.508/2018.
- **Editais**: em PDF, fora do repositório. O link do Edital 35 no Drive não abriu pelo conector; usou-se a cópia local de
  mesmo nome.
- **Não lidos**: as Portarias CAPES nº 83/2026 e nº 124/2026, que alteram a nº 309/2024 e que o Edital 89 cita; a Portaria
  MEC nº 704/2025; o Decreto nº 12.533/2025; alterações posteriores da IN nº 261/2025; e qualquer orientação interna que não
  esteja publicada. A Resolução nº 10/2017 não aparece entre os documentos revogados da página da pós-graduação, mas a
  vigência não foi confirmada com o Conselho Superior.
- **Endereços**: [Resolução CS nº 10/2017](https://posgraduacao.ifes.edu.br/images/stories/Arquivos_PRPPG/CPAA-POS/res_cs10_2017.pdf),
  [Resolução CS nº 61/2019](https://www.ifes.edu.br/images/stories/Res_CS_61_2019_-__Comiss%C3%A3o_Permanente_de_Verifica%C3%A7%C3%A3o_Autodeclara%C3%A7%C3%A3o_CPVA.pdf),
  [ON nº 01/2019](https://posgraduacao.ifes.edu.br/images/stories/Arquivos_PRPPG/CPAA-POS/orientacao_normativa_para_procedimento_heteroidentificacao_cppg_atualizada.pdf),
  [Lei nº 12.711](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12711.htm),
  [Lei nº 15.142](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15142.htm),
  [Decreto nº 12.536](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/decreto/d12536.htm),
  [Decreto nº 9.508](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/decreto/d9508.htm).
