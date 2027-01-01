# Cenários de treinamento — guia da equipe de seleção

Este guia é para quem vai **usar** o GPS de homologação para treinar e avaliar as telas. Não é
preciso saber nada de programação.

## O que são os cenários

São **Processos Seletivos fictícios**, já preparados pelo próprio GPS e parados em pontos
diferentes do certame: um com inscrições abertas, outro pronto para sortear, outro com convocados
entregando documentos, e assim por diante. Você não precisa percorrer o certame inteiro para
treinar uma etapa: abre o cenário e faz o exercício.

Tudo nos cenários é inventado: pessoas, CPFs, e-mails, notas e documentos. Os nomes levam a palavra
**Treinamento**, e os documentos dizem *"TREINAMENTO — DADO FICTÍCIO, SEM VALOR LEGAL"*. Nada do
que você fizer neles chega a um candidato de verdade.

## Como reconhecer um cenário

Na lista de Processos Seletivos, aba **Em andamento**, os cenários aparecem assim:

> **SIM-TREINAMENTO-007** — Sorteio pronto para execução (FICTÍCIO)

O número depois de `SIM-TREINAMENTO-` é o número do cenário (C07). O Edital de cada um se chama
`SIM07/2026`. Use a busca da lista com **SIM-TREINAMENTO** para ver só os cenários.

Se um cenário já foi restaurado, a versão nova termina em `-R2`, `-R3`… e a anterior fica na aba
**Cancelados**, com tudo o que foi feito nela.

## Como entrar

1. Abra o GPS e clique em **Área de gestão**.
2. Escolha **Acessar ambiente de demonstração**.
3. Escolha com quem entrar:
   - para os exercícios da **comissão** (classificar, sortear, convocar, conferir documentos),
     escolha no grupo **Comissões** a identidade `treino.presidencia` (presidência),
     `treino.avaliacao1` (avaliação) ou `treino.avaliacao2` (membro alocado à conferência dos
     documentos, no C12);
   - para os demais, escolha em **Responsabilidades da unidade** o papel pedido no exercício
     (Gestor, Elaborador, Homologador, Publicador, Julgador de recursos). Se preferir que a
     auditoria registre o seu nome, use o campo **Nome na auditoria** e marque o papel.

   - para os exercícios do **setor da formalização** (C16, C17 e C26), escreva `treino.formalizacao`
     no campo **Nome na auditoria** e marque o papel **Formalização**. Ela não aparece na lista
     de sugestões, de propósito: é a pessoa fictícia do setor, que o cenário já traz com o papel
     concedido na unidade.

**Para chegar ao lugar do exercício**, todo papel começa em **Minhas atividades**. Em **Requerem sua
ação** estão os atos que dependem de você em todos os Editais da unidade, cada um com o Edital, o
Perfil, o papel pelo qual é seu e o botão que leva direto à tela do ato: não é preciso abrir Edital
por Edital. **Impedidas** diz o que está travado e quem resolve (e **Pedem atenção**, o que o GPS aceitaria e daria errado agora); **Aguardando prazo**, recolhida, diz
o que espera uma data, e de onde a data vem. Para quem conduz o Edital, **Aguardando outros
responsáveis**, recolhida e por último, diz o que está parado na mão de outro papel — com quem, pelo
nome quando há vínculo registrado — e leva ao bloco "Quem faz o quê" do Edital. Quem avalia encontra ali a avaliação pendente; quem foi
alocado à conferência, **Conferir os documentos**; quem publica, **Publicar o resultado**; quem julga
recursos, **Decidir recursos**; quem elabora, homologa ou publica Editais, os atos do Edital e da
Retificação. Na lista de Processos, uma frase aponta para Minhas atividades. Para ver tudo o
que está em aberto num Edital, de todos os papéis, abra o Processo e, nele, o Edital (`SIM07/2026`,
por exemplo): no alto da página, o quadro **O que fazer agora** mostra as providências e marca com
**SUA** as que cabem a você.

Cada exercício diz **quem** faz cada passo. Quando um passo é de outro papel, saia e entre de novo
com o papel indicado: o GPS separa quem elabora, quem homologa e quem publica, e é parte do
treinamento perceber essa separação.

**Exercícios no portal do candidato** (C02, C08, C11, C18, C20, C24 a C26): o candidato entra com um código enviado ao
e-mail. Os candidatos dos cenários têm e-mails que não existem. Para se inscrever, use o seu próprio
e-mail (C02). Para agir como um candidato já inscrito (C08, C11):

1. No portal, peça o código com o e-mail do candidato. Ele segue o padrão
   `<unidade>-<cenário>r<rodada>p<número>@treinamento.exemplo.test` — o candidato 02 do C11, no
   Cefor, na primeira rodada, é `cefor-c11r1p02@treinamento.exemplo.test`. O número é o do nome
   ("Bernardo Treinamento C11-02"), e a rodada é a do Processo (`-R2` é a rodada 2).
2. Abra a caixa de entrada do ambiente, o **mailpit**, na porta 8025 do servidor de homologação. O
   código está na mensagem mais recente para aquele e-mail.
3. Digite o código no portal: você está agindo como o candidato.

## Quem faz o quê nos cenários

Num certame real, o trabalho de um Edital se reparte entre pessoas diferentes, cada uma por uma
razão diferente. Os cenários trazem cada uma dessas frentes com alguém nela, para que se possa ver
quem cobre o quê:

| Frente | Por que a pessoa está nela | Cenário | Identidade |
|---|---|---|---|
| Conduzir o certame | preside a comissão do Processo | C04 a C12, C14 a C26 | `treino.presidencia` |
| Avaliar uma Etapa | membro alocado à Etapa | C05, C18, C19 | `treino.avaliacao1`, `treino.avaliacao2` (C18, C19) |
| Conferir os documentos da convocação | membro **alocado à conferência** — sem presidir | C12 | `treino.avaliacao2` |
| Receber os documentos para formalizar | **designada** para o Edital, sem integrar a comissão | C16 e C26 (designada), C17 (a designar) | `treino.formalizacao` |
| Decidir recursos | papel Julgador de recursos da unidade | C08 (um recurso admitido) | Julgador de recursos |
| Publicar resultado, elaborar, homologar | papel da unidade | C01, C04, C13, C21 a C23 | Publicador, Elaborador, Homologador |

Quem foi alocado à conferência **só confere**: a decisão de cada convocação (o desfecho) continua
com a presidência. A pessoa designada para a formalização não vê nada da comissão: só os documentos
das pessoas aptas do Edital em que foi designada.

**Para ver tudo isso num lugar só**, abra o Edital do cenário com a identidade da presidência: no
Centro de Controle, logo abaixo de "O que fazer agora", o bloco recolhido **"Quem faz o quê neste
Edital"** reúne, fase a fase, o trabalho em aberto e quem tem a base para cada ato, e diz o que está
**sem ninguém**. No C12 ele nomeia `treino.avaliacao2` na Convocação; no C16, `treino.formalizacao`
na Conclusão; no C17, diz que ninguém foi designado para receber. No C08, a linha do recurso diz que
nenhum vínculo de Julgador de recursos está registrado na unidade: o seletor declara o papel na
sessão, e não grava vínculo. Quem só avalia, confere, publica ou julga abre o Centro sem o bloco.

## Minhas atividades nos cenários

Cada grupo de **Minhas atividades** tem pelo menos um cenário que o produz já na carga. Para ver a
página de uma pessoa com mais de um grupo, carregue os cenários juntos: ela reúne os atos de todos os
Editais da unidade.

| Grupo | Quem vê | Cenário | A linha |
|---|---|---|---|
| Requerem sua ação | presidência | C04 a C07, C10, C12, C15 a C20 | o ato de condução da vez — emitir a ordem, congelar, convocar… |
| Requerem sua ação | Publicador | C22 | *Publicar o resultado preliminar de Verificação da autodeclaração*, com a data prevista no Cronograma |
| Requerem sua ação | Julgador de recursos | C08 | *Decidir recursos (1)* |
| Pedem atenção, com quem resolve | presidência | C21 | *Congelar a relação* — resolve **quem elabora Retificações** |
| Aguardando prazo, do próprio ato | Publicador | C23 | *Publicar o resultado definitivo de Verificação da autodeclaração* — **disponível em ‹data›**, fim do prazo de recurso |
| Aguardando prazo, do ato de outro papel | presidência | C08, C23 | o resultado definitivo que espera o recurso — **até ‹data›**, sem papel na linha |
| Aguardando outros responsáveis | presidência | C08; C04 depois de emitir a ordem | *Decidir 1 recurso* — **com quem julga recursos**; *Publicar o resultado* — **com quem publica resultado**. Sem vínculo registrado na unidade, a linha diz isso; e **Ver no Centro** abre o bloco "Quem faz o quê" na frente do ato |

## O que observar em todo exercício

Anote, enquanto faz:

- Foi fácil **encontrar** onde fazer?
- As **palavras** da tela ficaram claras?
- O sistema **explicou** o que ia acontecer antes de você confirmar?
- As **mensagens de erro ou de impedimento** disseram o que fazer?
- O **resultado** foi fácil de entender?
- Ficou claro **qual é o próximo passo** e de quem ele é?

---

## C01 — Elaboração de edital

**Objetivo:** completar um Edital em elaboração e levá-lo à publicação.

**Você começa com:** o Edital `SIM01` em elaboração, com Perfil, vagas, cotas, Cronograma e Etapas
já preenchidos. Faltam os **Documentos Exigidos**.

**Quem faz:** Elaborador → Homologador → Publicador.

**Seu desafio:**

1. Como **Elaborador**, abra o Edital `SIM01` e vá à etapa de Documentos Exigidos.
2. Acrescente pelo menos um documento (por exemplo, "Documento de identificação com foto").
3. Revise o Edital inteiro e envie para homologação.
4. Como **Homologador**, confira e homologue.
5. Como **Publicador**, publique.

**Resultado esperado:** Edital publicado, com o documento oficial em PDF.

**Validade:** 7 dias depois da carga (as inscrições começam nesse dia).

## C02 — Inscrições abertas

**Objetivo:** viver a jornada de quem se inscreve e acompanhar as inscrições na gestão.

**Você começa com:** o Edital `SIM02` publicado, inscrições abertas e 3 inscrições já enviadas.

**Quem faz:** você como candidato (portal) e como Gestor.

**Seu desafio:**

1. Na página pública do Edital, leia o Perfil e as vagas.
2. Inscreva-se com o **seu** e-mail; anexe um PDF qualquer como documento de identificação.
3. Envie a inscrição e guarde o protocolo.
4. Como **Gestor**, encontre a sua inscrição entre as do Edital.

**Resultado esperado:** inscrição enviada, com protocolo e comprovante.

**Validade:** 30 dias.

## C03 — Inscrições encerradas

**Objetivo:** organizar o certame depois do fim das inscrições.

**Você começa com:** o Edital `SIM03` com 8 inscrições (2 na cota) e as inscrições encerradas por
Retificação. Ainda não há comissão.

**Quem faz:** Gestor.

**Seu desafio:**

1. Como **Gestor**, consulte os inscritos e confira quem concorre na cota.
2. Constitua a comissão do Processo: uma presidência e pelo menos um membro.
3. Aloque os membros nas Etapas.

**Resultado esperado:** comissão pronta para distribuir as avaliações.

## C04 — Classificação por notas

**Objetivo:** emitir a ordem classificatória e conferir empates, desempate e listas.

**Você começa com:** o Edital `SIM04`, 10 inscritos (2 na cota), prova e títulos já avaliados. As
notas foram escolhidas para criar situações:

| Candidato | Prova (peso 2) | Títulos (peso 1) | O que observar |
|---|---|---|---|
| 01 e 02 | 9,0 e 8,5 | 8,0 e 9,0 | mesmo total (26); o desempate pela prova põe 01 na frente |
| 03 e 04 | 8,0 | 7,0 | tudo igual: ficam empatados na mesma posição |
| 08 | 5,0 | — | eliminado na prova (mínima 6,0) |
| 09 e 10 | 7,0 e 6,0 | 8,0 e 6,0 | concorrem na cota |

São 4 vagas: 3 na ampla concorrência e 1 na cota.

**Quem faz:** presidência da comissão (`treino.presidencia`) → Publicador.

**Seu desafio:**

1. Como `treino.presidencia`, abra a classificação do marco "Classificação final".
2. Confira a prévia: posições, empate, desempate, quem ficou de fora e por quê.
3. Emita a ordem da ampla concorrência e a da cota. Pelo botão que classifica as duas listas de uma vez, a
   conferência mostra as pessoas de cada lista, com a nota, antes de confirmar.
4. Como **Publicador**, divulgue o resultado preliminar. Antes do botão, leia a lista como o público a verá e
   até quando caberá recurso.

**Resultado esperado:** ordem emitida por lista e resultado preliminar público.

**Repare:** entre os passos 3 e 4, abra **Minhas atividades** como `treino.presidencia`, sem papel da
unidade. *Publicar o resultado* está em **Aguardando outros responsáveis**, **com quem publica
resultado**: emitida a ordem, o próximo ato não é mais seu. Marque o papel **Publicador** e abra de
novo: o mesmo ato passa a **Requerem sua ação**, uma vez só.

## C05 — Avaliação pendente

**Objetivo:** registrar avaliações e fechar uma Etapa.

**Você começa com:** o Edital `SIM05`, 8 inscritos, a prova distribuída para `treino.avaliacao1`:
3 avaliações concluídas e 5 pendentes.

**Quem faz:** avaliação (`treino.avaliacao1`) → presidência (`treino.presidencia`).

**Seu desafio:**

1. Como `treino.avaliacao1`, abra as suas avaliações pendentes.
2. Registre as notas das 5 pendentes; dê a alguém uma nota abaixo de 6,0.
3. Como `treino.presidencia`, consolide a prova.

**Resultado esperado:** prova consolidada; quem ficou abaixo de 6,0 aparece eliminado.

## C06 — Sorteio antes do congelamento

**Objetivo:** entender a preparação do sorteio e congelar as relações de participantes.

**Você começa com:** o Edital `SIM06`, de curso técnico, com 10 inscrições para 4 vagas — 3 na
ampla concorrência e 1 na cota PPP — e as inscrições encerradas. Três inscritos declararam a cota.
Eles não anexaram comprovante: a autodeclaração é pedida na convocação, depois do sorteio.

**Quem faz:** presidência (`treino.presidencia`).

**Seu desafio:**

1. Como `treino.presidencia`, abra o Edital `SIM06/2026`; em **O que fazer agora**, siga a
   providência do sorteio até a tela **Sorteio público**.
2. Abra **Regra do sorteio, declarada no Edital**, no fim da tela. No alto, em **Congelar a
   relação**, há duas listas: **Ampla concorrência**, com todos os inscritos, inclusive os cotistas,
   e **Pessoas pretas, pardas e indígenas (PPP)**.
3. Confira os participantes e congele as duas, uma de cada vez. **Congele as duas antes de obter a
   semente**: o sorteio de uma relação congelada depois dos números é recusado.

**Resultado esperado:** duas relações congeladas — 10 participantes na ampla concorrência e 3 na
cota —, cada uma com a sua lista pública.

## C07 — Executando um sorteio

**Objetivo:** realizar e conferir os sorteios da ampla concorrência e da cota.

**Você começa com:** o Edital `SIM07`, inscrições encerradas e as duas relações **já congeladas**:
10 participantes na ampla concorrência e 3 na cota PPP. Falta observar a ocorrência e sortear.

**Quem faz:** presidência (`treino.presidencia`).

**Seu desafio:**

1. Como `treino.presidencia`, abra o Edital `SIM07/2026`. Em **O que fazer agora** aparece
   **SUA — Observar a extração**; siga até a tela **Sorteio público**.
2. Confira o método (a fonte é a **Fonte de demonstração**) e as duas relações congeladas. Repare
   que os três cotistas aparecem nas duas, com um número diferente em cada uma.
3. Clique em **Obter a semente pública … na fonte** — no Cefor, a primeira rodada do C07 usa o
   concurso 807001106; cada rodada e cada unidade têm o seu. A ocorrência é **uma só** para as duas
   listas.
4. Clique em **Realizar o sorteio** na ampla concorrência e, depois, no da cota PPP.
5. Em **As listas**, abra o **Registro para conferência** de cada uma: a semente é a mesma, e os
   manifestos são diferentes. Abra **Verificar no canal público**.

**Resultado esperado:** dois sorteios realizados — a ordem dos 10 participantes da ampla e a dos 3
da cota —, com manifesto e página de verificação cada um. A comprovação da cota fica para a
convocação, como no certame real.

> **A fonte de demonstração e a Caixa.** Aqui a observação vale na hora, e por isso dá para congelar
> e sortear no mesmo dia. Com a Loteria Federal, que publica só a data da extração, a relação
> precisa ser congelada **num dia anterior** ao da extração.

> **Uma providência a mais.** O quadro "O que fazer agora" também lista *Distribuir 10 inscrições
> … — Análise de títulos*: é a Etapa que o marco de sorteio deste modelo enumera. O sorteio não
> depende dela, e o exercício pode ignorá-la. Anote se a presença dela confundiu você.

> **Por que não é preciso esperar a Loteria:** em treinamento, o sorteio usa a **Fonte de
> demonstração**, que responde na hora. O nome dela aparece no Edital e no comprovante do sorteio.
> Num certame real, a fonte é a Loteria Federal, e o sorteio só acontece depois da extração.

## C08 — Resultado preliminar e recursos

**Objetivo:** recorrer de um resultado e julgar o recurso.

**Você começa com:** o Edital `SIM08`, resultado preliminar divulgado e o prazo de recurso de 5
dias aberto. O candidato 08 foi eliminado na prova. E **já há um recurso**: a candidata 03, empatada
com o 04, pediu a revisão da nota de títulos, e o recurso dela já foi **admitido** — está à espera
da decisão.

**Quem faz:** Julgador de recursos; candidato (portal) → Julgador de recursos → presidência.

**Seu desafio:**

1. Como **Julgador de recursos**, abra **Minhas atividades**: em **Requerem sua ação**, *Decidir
   recursos (1)*, Edital SIM08/2026, **como Julgador de recursos**. Abra e decida o recurso da 03.
2. Como candidato 08 (código no mailpit), recorra do resultado com uma fundamentação.
3. Como **Julgador de recursos**, aprecie a admissibilidade do recurso do 08 e decida-o.
4. Como `treino.presidencia`, cumpra a decisão, se algum recurso for deferido.

**Resultado esperado:** recursos julgados; se deferido algum, nova ordem.

**Repare:** enquanto houver recurso sem decisão, o resultado definitivo **espera por ele**, e não só
pelo fim do prazo. Abra o Edital como `treino.presidencia` antes e depois de decidir o recurso da 03
e compare o que o quadro **O que fazer agora** diz sobre o definitivo.

**Validade:** 5 dias (a janela de recurso).

**Minhas atividades no C08: quem instrui e quem decide.** Faça antes do desafio acima, com o recurso
da 03 ainda sem decisão.

- **Quem acessa:** `treino.presidencia`, sem marcar nenhum papel da unidade; depois, o **Julgador de
  recursos**.
- **O que deve aparecer** (depois do #649):
  - para a presidência, **nenhuma** linha *Instruir*: o recurso da 03 contesta a publicação, e não há
    parecer atacado a anexar. Em **Aguardando prazo**, o resultado definitivo e "Definir quem avança", que esperam
    o recurso. Na página do Edital, a ação *Recursos a instruir* abre a tela de instrução, que diz que
    não há parecer a instruir e que anexar documento exige a permissão de consultar inscrições;
  - para o Julgador, em **Requerem sua ação**: *Decidir recursos (1)*, **como Julgador de recursos**,
    com o botão que abre o recurso;
  - para a presidência, no fim da página, em **Aguardando outros responsáveis**: *Decidir 1 recurso*,
    Edital SIM08/2026, **com quem julga recursos** e "nenhum vínculo de Julgador de recursos
    registrado na unidade" — o seletor declara o papel na sessão, e não grava vínculo. A linha não
    tem botão: **Ver no Centro** abre o bloco "Quem faz o quê", na frente Resultado e recursos.
- **O que a pessoa precisa compreender:**
  - instruir o recurso — levar ao julgamento o que já está na inscrição, como o parecer atacado — é
    da **condução**; decidir é do **Julgador**, que não integra a comissão. Quem avaliou ou emitiu a
    ordem atacada não pode apreciar o recurso contra ela. São funções separadas, e o cenário as traz
    separadas: a presidência não julga, e o Julgador não preside;
  - **não ter anexo não é pendência**: Minhas atividades só cobra o que o GPS sabe que falta, o
    parecer atacado ainda não anexado. Num recurso contra a publicação não há parecer, e o GPS não
    sabe se a fundamentação pede algum documento. Quem quiser anexar um por iniciativa usa *Recursos
    a instruir*; para isso é preciso a permissão de consultar inscrições, que é do Gestor;
  - **não é para pedir o papel de Julgador para a presidência**: isso desfaria a separação que o
    recurso exige. Anote se a pessoa entendeu por que não há nada a fazer pela linha.

## C09 — Resultado definitivo

**Objetivo:** examinar um resultado definitivo e preparar a convocação.

**Você começa com:** o Edital `SIM09`, 6 inscritos e resultado **definitivo** divulgado. O marco
deste Edital não admite recurso, e por isso o definitivo veio direto.

**Quem faz:** presidência (`treino.presidencia`).

**Seu desafio:**

1. Leia o resultado definitivo como o público lê.
2. Como `treino.presidencia`, abra "Definir quem avança". Leia quantas pessoas avançam e por quê, e
   quem está no limite. Depois, clique em "Definir quem avança", no fim da página.
3. Conclua a Etapa "Análise documental" (habilitar ou não cada um): ela só recebe quem avançou. Depois, apure a ocupação das vagas.

**Resultado esperado:** apuração emitida, pronta para convocar.

## C10 — Convocação

**Objetivo:** convocar candidatos para as vagas.

**Você começa com:** o Edital `SIM10`, 6 candidatos habilitados, quem avança e as vagas
definidos, ninguém convocado.

**Quem faz:** presidência (`treino.presidencia`).

**Seu desafio:**

1. Abra a convocação do marco "Classificação final".
2. Abra "Fila e convocação individual", escolha a primeira pessoa, informe o prazo e clique em "Conferir
   antes de convocar". Leia a conferência — quem, qual vaga, por quê, até quando, o que a pessoa
   recebe e o que acontece ao confirmar — e só então confirme. Se a conferência pedir quem assina a
   publicação, escolha a autoridade. Nada é gravado nem enviado antes da confirmação.
3. Confira, na tela da convocação, que a comunicação saiu no mesmo ato da confirmação.
4. Confira a lista de documentos pedida a ela. A autodeclaração étnico-racial é só da cota: para
   quem concorre na ampla, ela não aparece na lista.

**Resultado esperado:** convocação praticada e comunicada.

## C11 — Entrega documental

**Objetivo:** viver a entrega dos documentos da convocação.

**Você começa com:** o Edital `SIM11`, 3 convocados:

| Convocado | Situação |
|---|---|
| 01 | não entregou nada |
| 02 | entregou o diploma, que voltou como **pendente** ("arquivo ilegível") |
| 03 | entregou tudo; aguarda conferência |

**Quem faz:** candidato (portal) → presidência (`treino.presidencia`).

**Seu desafio:**

1. Como `treino.presidencia`, abra a convocação do Edital `SIM11/2026`. Em **Atendimento à
   convocação**, cada linha diz o que a pessoa enviou; o nome abre a página dela. O 02 mostra o diploma **Pendente** e a residência **A apresentar**.
2. Como candidato 02 (código no mailpit), leia a pendência e envie o diploma de novo.
3. Como `treino.presidencia`, confira os documentos do 03.

**Resultado esperado:** itens entregues e conferidos.

**Validade:** 30 dias (o prazo da convocação).

## C12 — Conferência documental

**Objetivo:** conferir documentos, um a um, e decidir cada convocação.

**Você começa com:** o Edital `SIM12`, 3 convocados com diploma e comprovante de residência
entregues e **nada conferido**. A autodeclaração não aparece: ninguém deste cenário é da cota.
Além da presidência, `treino.avaliacao2` — membro da comissão que **não preside** — está alocado à
conferência dos documentos deste Edital.

**Quem faz:** membro alocado à conferência (`treino.avaliacao2`) → presidência (`treino.presidencia`).

**Seu desafio:**

1. Entre como `treino.avaliacao2` (grupo **Comissões**). Em **Minhas atividades**, *Requerem sua
   ação* diz **Conferir os documentos de 3 convocações**, Edital SIM12/2026, **pela alocação**.
   Siga o link: ele abre a relação das três pessoas.
2. Acione **Conferir** na primeira linha e **abra cada arquivo** — o GPS só aceita "conforme"
   de quem abriu o documento.
3. Marque um item como **conforme** e outro como **pendente**, com o motivo. O desfecho da
   convocação não é seu: quem é alocado só confere, e o GPS recusa o desfecho a quem não preside.
4. Entre como `treino.presidencia` e faça o mesmo nos outros convocados; registre o desfecho de
   quem tiver tudo conforme, na página da pessoa. **Próxima** leva à seguinte da mesma relação.

**Resultado esperado:** conferências registradas — umas pela alocação, outras pela presidência — e
desfecho das convocações.

**Validade:** 30 dias.

## C13 — Retificação

**Objetivo:** retificar um Edital publicado.

**Você começa com:** o Edital `SIM13` publicado, inscrições abertas e 2 inscrições enviadas.

**Quem faz:** Elaborador → Homologador → Publicador.

**Seu desafio:**

1. Como **Elaborador**, crie uma Retificação: por exemplo, prorrogue as inscrições ou acrescente
   uma vaga.
2. Envie para homologação; como **Homologador**, homologue; como **Publicador**, publique.
3. Veja o que mudou na página pública e o que os inscritos passam a ver.

**Resultado esperado:** Retificação publicada e nova versão do Edital.

**Validade:** 30 dias.

## C14 — Encerramento

**Objetivo:** ler as pendências finais e encerrar.

**Você começa com:** o Edital `SIM14` com resultado definitivo divulgado e a convocação não
iniciada.

**Quem faz:** Gestor.

**Seu desafio:**

1. Como **Gestor**, abra o encerramento do Edital.
2. Leia as advertências: o que o GPS diz que ficou por fazer.
3. Decida: encerre o Edital, e depois o Processo.

**Resultado esperado:** Edital e Processo encerrados, com o histórico na trilha.

## C15 — Vagas não preenchidas

**Objetivo:** ver o que acontece quando há menos habilitados que vagas.

**Você começa com:** o Edital `SIM15`, 3 inscritos para 4 vagas; 1 deles inabilitado na análise
documental; ninguém na cota. Quem avança e as vagas já definidos.

**Quem faz:** presidência (`treino.presidencia`).

**Seu desafio:**

1. Abra a ocupação das vagas e leia o que ela diz sobre as vagas que sobram e sobre a cota vazia.
2. Convoque as duas pessoas habilitadas.
3. Tente convocar a terceira e leia a mensagem.

**Resultado esperado:** duas convocações; vagas restantes apontadas como não preenchidas.

## C16 — Exportação à formalização

**Objetivo:** como o setor que formaliza, receber os documentos das pessoas aptas.

**Você começa com:** o Edital `SIM16`, 3 convocados que **aceitaram a vaga** e estão aptos para
formalização. A presidência já definiu o que vai ao setor (o documento de identificação), e a
pessoa fictícia do setor, `treino.formalizacao`, já tem o papel Formalização **e** está designada
para este Edital.

**Quem faz:** o setor (`treino.formalizacao`, com o papel **Formalização** — veja *Como entrar*).

**Seu desafio:**

1. Antes, entre como **Gestor** e abra o Edital `SIM16`, aba **Conclusão**: o quadro da passagem ao
   setor diz *"Quem recebe: 1 pessoa designada"* e quantas pessoas faltam disponibilizar.
2. Saia e entre como `treino.formalizacao`. Abra **Formalização** e, nela, o Edital `SIM16`.
3. **Verifique** o que vai receber, leia a lista e **baixe** o pacote.
4. Volte ao Edital como Gestor e veja o quadro: as pessoas aparecem como disponibilizadas.

**Resultado esperado:** pacote baixado e registrado; o Centro conta as 3 pessoas como
disponibilizadas.

**Atenção:** o pacote traz só o documento de identificação. Para o aceite nascer pronto, este
Edital não pede documento na convocação — os da convocação exigiriam que alguém abrisse cada
arquivo para conferi-lo, e isso é você quem faz, não o gerador (C12).

## C17 — Designação para a formalização

**Objetivo:** designar quem do setor vai receber os documentos do Edital.

**Você começa com:** o Edital `SIM17`, no mesmo ponto do C16 — 3 pessoas aptas e a definição
gravada —, mas `treino.formalizacao` tem só o papel, **sem designação**.

**Quem faz:** a presidência (`treino.presidencia`); depois, o setor (`treino.formalizacao`). Quem
administra os acessos da unidade também designa, pela tela de acessos.

**Seu desafio:**

1. Entre como `treino.formalizacao` (papel **Formalização**) e abra **Formalização**: a tela diz que
   você ainda não foi designado.
2. Como **Gestor**, abra o Edital `SIM17`, aba **Conclusão**: o GPS diz que ninguém está designado
   e a quem pedir.
3. Entre como a presidência (`treino.presidencia`, no grupo **Comissões**). No Edital `SIM17`, aba
   **Conclusão**, siga **Designar quem recebe os documentos**; em **Quem acessa os documentos**,
   escolha *Formalização Treinamento*, deixe os Perfis sem marcar (todos), escreva o motivo e clique
   em **Designar para o Edital SIM17**.
4. Entre de novo como o setor: o Edital `SIM17` aparece. Verifique e exporte, como no C16.

**Resultado esperado:** designação registrada; o Centro deixa de dizer que ninguém recebe, e o
pacote é exportado.

**Atenção:** a pessoa `treino.formalizacao` só aparece para designar nos Editais de treinamento —
nos Editais reais da unidade ela não é oferecida nem contada.

## C18 — Verificação da autodeclaração

**Objetivo:** conduzir uma Etapa que vale só para quem se inscreveu na reserva de vagas — avisar
quem tem o passo, acompanhar os pareceres e ver o que o candidato lê.

**Você começa com:** o Edital `SIM18`, com a Etapa **Verificação da autodeclaração** em curso, só
para a cota PPP, com dois pareceres por inscrição e a regra "confirma só por unanimidade". Quatro
candidatos se inscreveram na cota: o 01 ainda sem avaliador, o 02 sem parecer, o 03 com um parecer
de dois e o 04 com os dois. O 05 está só na ampla. **Ninguém foi avisado.**

**Quem faz:** a presidência (`treino.presidencia`); os avaliadores (`treino.avaliacao1` e
`treino.avaliacao2`); e o candidato, pelo portal.

**Seu desafio:**

1. Entre como a presidência e abra o Edital `SIM18`. No Centro, veja a Etapa: **Avisar 4 inscrições
   sobre Verificação da autodeclaração**, **Distribuir 1 inscrição**, os pareceres que faltam por
   avaliador e **Consolidar 1 inscrição pronta**.
2. Siga **Avisar**. Na prévia, confira que só os quatro da cota estão na lista e que o e-mail diz a
   etapa e o período, sem dizer a lista de ninguém. Confirme. O e-mail só sai quando o administrador
   rodar `manage.py despachar_avisos` — e aparece no terminal desse comando.
3. Entre como `treino.avaliacao2` e abra **Minhas atividades**: a linha diz quantas avaliações são
   suas e **até quando** vai a Etapa.
4. Entre no portal como o candidato 01 (o código de acesso sai no terminal do servidor). O
   acompanhamento diz **Falta um passo seu**, por que, quando, o que acontece se faltar, e leva ao
   Edital. Entre como o 05: nada disso aparece.

**Resultado esperado:** aviso confirmado; o Centro deixa de pedir para avisar; os pareceres
concluídos e a Etapa consolidada pela regra.

**Atenção:** o período vencido sem nada registrado e o resultado visível ao candidato não cabem num
cenário com a Etapa em curso. Para vê-los, a equipe conclui os pareceres, consolida e publica o
resultado do marco.

## C20 — Agendamento da Etapa

**Objetivo:** marcar o dia e o horário de cada pessoa numa Entrevista — configurar a agenda, montá-la
sem planilha, conferir e publicar, avisar as pessoas e remarcar uma delas.

**Você começa com:** o Edital `SIM20`, com a **Prova objetiva** já avaliada e consolidada e todos
acima da nota mínima: as **20 pessoas** seguem para a **Entrevista**. No cronograma, a Entrevista tem
três dias, de segunda a quarta, cerca de um mês depois da carga. **A agenda ainda não existe**: nada
foi configurado.

**Quem faz:** a presidência (`treino.presidencia`); depois, o candidato, pelo portal.

**Seu desafio:**

1. Entre como a presidência e abra **Minhas atividades**. Siga **Distribuir 20 inscrições** da
   Entrevista: é a página da Etapa. No alto, a seção **Agenda** diz *"Esta Etapa ainda não tem
   agenda"* e para que ela serve. Clique em **Configurar a agenda**.
2. Configure assim: **Videoconferência**; duração **20** minutos e intervalo **10**; o primeiro dia do
   período, com as janelas **08:00–12:00** e **13:00–17:00**; uma banca, **Banca 1**, com um endereço
   de sala qualquer (`https://…`); e uma orientação ao candidato. Clique em **Recalcular**.
3. O simulador diz **"Faltam 4 horários para as 20 pessoas."** e oferece três atalhos, cada um com o
   ganho. Escolha **Acrescentar** o dia seguinte: agora **"Cabem todas as 20 pessoas. Sobram 12
   horários."** Clique em **Salvar e montar a agenda**.
4. Na montagem, **Preencher automaticamente**. A prévia diz quantos ficam em cada dia, e nada é
   gravado até você **Aplicar**. Aplique.
5. Ajuste uma pessoa à mão: clique nela na grade, escolha o outro dia e um horário livre, e **Mudar de
   horário**. A tela diz de onde para onde ela passou.
6. **Conferir e publicar.** Leia as quatro linhas de prontidão e o que será público (nome e número de
   inscrição, nunca a sala). Escolha **Na página pública da seleção, no GPS**, escreva o item do
   Edital que admite esse veículo (por exemplo, *item 9.3 do Edital*), escolha a autoridade
   signatária e clique em **Publicar a agenda e avisar as pessoas**.
7. A agenda publicada diz *"20 na fila"*. Os e-mails só saem quando o administrador rodar
   `manage.py despachar_avisos` — e aparecem no terminal desse comando: um por pessoa, com o dia, o
   horário, a sala e as orientações.
8. **Remarque** alguém: na lista da agenda publicada, **Remarcar**, escolha um horário livre, escreva
   o motivo e confirme. Rode o despacho de novo: sai **um** e-mail só, que diz que o horário anterior
   não vale mais.
9. Veja o lado público: na página da seleção (Edital `SIM20`), a seção **Agendas** leva à agenda da
   Entrevista. Procure uma pessoa pelo número de inscrição; a remarcada aparece com *"remarcado em"*,
   e há dois documentos — o da publicação e o da remarcação.
10. Entre no portal como a pessoa remarcada (o e-mail segue o padrão de *Como entrar*:
    `cefor-c20r1p02@treinamento.exemplo.test` é o candidato 02 na primeira rodada). Em **Acompanhar**,
    **Seu horário** mostra o dia novo, a sala, as orientações e o aviso de que o horário mudou.
11. Volte à presidência e **distribua** as 20 pessoas entre `treino.avaliacao1` e `treino.avaliacao2`.
    Na agenda publicada, a seção **Quem avalia** oferece **Avisar quem avalia (2)**: confira quem
    recebe e o texto, confirme e rode o despacho. Saem dois e-mails, sem nome de candidato, cada um
    com o caminho para a programação da pessoa.
12. **Remarque** mais alguém: o botão passa a ser **Avisar as mudanças (1)**, e só quem avalia aquela
    pessoa recebe "Sua programação de entrevistas mudou".

**Resultado esperado:** agenda publicada, com documento e avisos; o horário na página pública e na
área do candidato; a remarcação com o próprio documento e um aviso só; quem avalia, avisado uma vez e
de novo só quando a programação dele muda.

**Atenção:** depois de publicada, a agenda não se edita mais em bloco — cada mudança é um ato de uma
pessoa, com motivo. Incluir quem passou a participar ou cancelar quem deixou de participar pede
alguém que entre ou saia da Entrevista, e neste cenário todos os 20 participam: esses dois atos
ficam fora do exercício.

---

## C19 — Verificação da autodeclaração por vídeo

**Objetivo:** percorrer o vídeo da verificação de ponta a ponta — o candidato grava e envia, a
comissão assiste e dá o parecer, e a presidência encaminha à entrevista ao vivo quem o vídeo não
confirmou.

**Só fora de produção.** O cenário exige a verificação por vídeo ligada no ambiente
(`VERIFICACAO_POR_VIDEO=true`), e produção recusa a chave até o ato do Conselho Superior. Sem ela, a
carga recusa o C19 antes de gravar qualquer coisa. Para gravar, o navegador precisa de câmera e o
endereço precisa ser `localhost` ou HTTPS; quem não quiser aparecer marca **Usar imagem de teste** no
teste da câmera.

**Você começa com:** o Edital `SIM19`, com a mesma Etapa do C18 — só para a cota PPP, dois pareceres,
"confirma só por unanimidade" —, agora **admitindo o vídeo**. Três candidatos na cota, todos
distribuídos aos dois avaliadores: o 01 **ainda vai gravar**; o 02 **já enviou** o vídeo, e ninguém
o abriu; o 03 enviou, os dois avaliadores abriram, e **um parecer não confirma**. O 04 está só na
ampla. **Ninguém foi avisado.** O vídeo do 02 e do 03 é o vídeo de treinamento: barras de cor e a
faixa "TREINAMENTO — VÍDEO FICTÍCIO". Não há rosto a avaliar; o exercício é o caminho.

**Quem faz:** o candidato 01, pelo portal; os avaliadores (`treino.avaliacao1` e
`treino.avaliacao2`); e a presidência (`treino.presidencia`).

**Seu desafio:**

1. Entre no portal como o candidato 01 (o e-mail é `cefor-c19r1p01@treinamento.exemplo.test`, e o
   código de acesso sai no terminal do servidor). Em **Minhas inscrições**, o cartão diz **Falta um
   passo seu**. No acompanhamento, escolha gravar o vídeo, siga o roteiro — documento, perfil
   esquerdo, perfil direito, de frente —, assista, envie e guarde o comprovante.
2. Entre como `treino.avaliacao1` e abra **Minhas atividades**: **Avaliar 2 inscrições** — o 01 e o
   02; o parecer do 03 já está dado. Na Mesa, abra o vídeo do 02 e o do 01 (que você acabou de
   gravar) e dê o parecer — "Confirmo" ou "Não dá para confirmar pelo vídeo". Repita como
   `treino.avaliacao2`.
3. Entre como a presidência e abra o Edital `SIM19`. No Centro: **Encaminhar 1 inscrição à entrevista
   ao vivo** (o 03) e **Avisar 3 inscrições**. Siga **Encaminhar**: o 03 vai à entrevista ao vivo, e
   nenhum Resultado desfavorável sai do vídeo — o vídeo só confirma.
4. Volte ao portal como o candidato 03 (`cefor-c19r1p03@treinamento.exemplo.test`): o acompanhamento
   diz que a comissão quer conversar ao vivo, e que **isso não é reprovação**.

**Resultado esperado:** o vídeo do 01 enviado, com comprovante; os pareceres pelo vídeo completos; o
03 encaminhado à entrevista ao vivo; os confirmados por unanimidade, consolidados pela presidência.

**Atenção:** abrir o vídeo é ato registrado na trilha, uma vez por abertura. Depois que alguém da
comissão abre o vídeo, o candidato não pode mais trocá-lo.

## C21 — Sorteio impedido pela data da extração

**Objetivo:** reconhecer uma providência que **pede atenção**, saber quem a resolve e corrigir o Edital
por Retificação.

**Você começa com:** o Edital `SIM21`, de curso técnico, com 10 inscrições para 4 vagas (3 declararam
a cota PPP). O sorteio usa a **Fonte de demonstração (só a data)**, que se comporta como a Loteria
Federal: publica só a data da extração, e a data vale a partir de 00h00. Uma Retificação encerrou as
inscrições **hoje** e, na mesma peça, antecipou a extração para **hoje às 20h05**. Nenhuma relação
foi congelada. É o caso real do Edital 72/2026: a relação só pode ser congelada depois do fim das
inscrições, e nenhum congelamento possível vem antes da extração. O sorteio está condenado.

**Quem acessa:** a presidência (`treino.presidencia`); o Elaborador, o Homologador e o Publicador.

**O que deve aparecer:**

- para a presidência, em **Minhas atividades → Pedem atenção**: *Congelar a relação*, Edital SIM21/2026,
  **pela presidência**, com *"congelar hoje condenaria o sorteio: a extração declarada é de ‹hoje›, e
  o caminho é retificá-la"* e **resolve quem elabora Retificações**. A linha não tem o botão de ação;
- no Centro de Controle do Edital, a mesma providência marcada com **Atenção**, com **Quem resolve: quem
  elabora Retificações**. Para o Elaborador, ela termina com o link **Retificar**;
- para o Elaborador, **nada** em Minhas atividades sobre este Edital: a saída por Retificação fica no
  Centro de Controle, por decisão de 18/12;
- *Distribuir 10 inscrições … — Análise de títulos* também aparece para a presidência. É a Etapa que o
  marco deste modelo enumera, e o sorteio não depende dela, como no C07.

**O que a pessoa precisa compreender:**

- **não está atrasada nem esquecida**: a presidência não resolve nada pela tela do sorteio, porque o
  defeito está no Edital publicado. Quem resolve é quem elabora Retificações;
- **atenção não é impedimento**: o GPS aceitaria o congelamento, e é por isso que avisa **antes** do congelamento: congelar agora gravaria, para sempre, uma
  relação que o sorteio recusaria;
- a Retificação que antecipou a extração só recebeu advertência. A publicação teria sido recusada,
  mas a Retificação não pode ser: ela é a saída de um Edital que já está condenado.

**Seu desafio:**

1. Como `treino.presidencia`, abra **Minhas atividades** e encontre a linha em **Pedem atenção**. Diga, sem
   abrir o Edital, por que ela está ali e quem resolve.
2. Abra o Edital `SIM21/2026` e leia o mesmo aviso no quadro **O que fazer agora**.
3. Como **Elaborador**, abra o Edital, siga **Retificar** e mude **Quando a ocorrência acontece**
   (o método do sorteio) para um dia **posterior a hoje**, às 20h05. Submeta.
4. Como **Homologador**, homologue; como **Publicador**, publique a Retificação.
5. Como `treino.presidencia`, abra **Minhas atividades** de novo: *Congelar a relação* saiu de
   **Pedem atenção** e está em **Requerem sua ação**. Congele as duas relações (ampla e cota).
6. Em **Aguardando prazo** aparece *Observar a extração*, **até** o dia que a Retificação declarou.

**Resultado esperado:** Retificação publicada; a linha passa de **Pedem atenção** a **Requerem sua ação**;
as duas relações congeladas, e a extração esperando a data.

**Atenção:** observar a extração e sortear só a partir do dia declarado na Retificação. Como a fonte
publica só a data, uma relação congelada no mesmo dia da extração é recusada, exatamente como na
Caixa. O cenário não perde a validade: o aviso continua até alguém retificar.

## C22 — Resultado da verificação a publicar

**Objetivo:** encontrar, como Publicador, a publicação própria do resultado de uma Etapa e publicar o
resultado preliminar.

**Você começa com:** o Edital `SIM22`, com a Etapa **Verificação da autodeclaração** só para a cota
PPP, como a do C18, mas com o resultado **publicado em ato próprio**: o Cronograma tem a convocação,
o resultado preliminar (amanhã), o prazo de recurso (de depois de amanhã ao quarto dia) e o
resultado definitivo (no quinto dia). A agenda da verificação foi publicada, e os quatro inscritos na
cota já têm desfecho: o 01, o 02 e o 03 foram confirmados; o 04 não foi. O 05 está só na ampla.

**Quem acessa:** o **Publicador**; para comparar, a presidência (`treino.presidencia`).

**O que deve aparecer:**

- para o Publicador, em **Minhas atividades → Requerem sua ação**: *Publicar o resultado preliminar
  de Verificação da autodeclaração*, Edital SIM22/2026, **como Publicador**, **até ‹amanhã›**, com a
  origem *data marcada pelo Edital para esta publicação*, e o botão que abre a publicação;
- para a presidência, **nada** sobre essa publicação em **Requerem sua ação**: publicar não é ato
  dela. Ela vê os atos de condução, como *Distribuir 5 inscrições* das outras Etapas do modelo.

**O que a pessoa precisa compreender:**

- algumas Etapas têm **resultado publicado em ato próprio**, antes da classificação, como a
  heteroidentificação de um Edital do Ifes. Quem o publica é o **Publicador**, e não a comissão;
- a data na linha é a que o **Edital** marcou para a publicação: ela vence, e por isso ordena a lista;
- o documento mostra os desfechos por inscrição: *Permanece na reserva* para os confirmados e *Segue
  apenas na ampla concorrência* para o 04.

**Seu desafio:**

1. Como **Publicador**, abra **Minhas atividades** e siga *Publicar o resultado preliminar…*.
2. Confira a prévia: as quatro inscrições convocadas e o desfecho de cada uma. Escolha a autoridade
   signatária e publique.
3. Volte a **Minhas atividades**: a linha saiu de **Requerem sua ação**. Abra **Aguardando prazo**:
   *Publicar o resultado definitivo…* espera o fim do prazo de recurso, com a data. É o estado em que
   o C23 já começa.

**Resultado esperado:** resultado preliminar publicado, com documento e prazo de recurso; a linha do
Publicador em **Aguardando prazo**.

**Atenção:** a agenda aparece publicada no dia da carga, com a verificação marcada para a véspera: o
gerador não volta no tempo, e o exercício é a publicação, não a agenda. **Validade:** 1 dia — depois
de amanhã, a linha diz que a data **venceu**.

## C23 — Resultado da verificação no prazo de recurso

**Objetivo:** ler, como Publicador, uma publicação que ainda não pode ser feita, e saber até quando
ela espera.

**Você começa com:** o Edital `SIM23`, igual ao C22, mas com o **resultado preliminar da Etapa já
publicado**. O prazo de recurso começa depois de amanhã, às 8h, e termina no quarto dia depois da
carga, às 18h. Ninguém recorreu.

**Quem acessa:** o **Publicador**; a presidência (`treino.presidencia`); o candidato, pelo portal.

**O que deve aparecer:**

- para o Publicador, em **Minhas atividades → Aguardando prazo**: *Publicar o resultado definitivo de
  Verificação da autodeclaração*, Edital SIM23/2026, **como Publicador**, **disponível em ‹dia›**, com
  a origem *prazo de recurso aberto pela publicação*. Nada sobre o Edital em **Requerem sua ação**;
- para a presidência, a mesma linha em **Aguardando prazo**, **sem papel** e com **até ‹dia›**, e não
  "disponível em": o ato que espera não é dela, e ela só acompanha;
- no Centro de Controle, para o Publicador, a publicação entre as que **aguardam**, e não entre as
  suas.

**O que a pessoa precisa compreender:**

- **"disponível em"** é a data a partir da qual o ato passa a ser possível, e não um prazo para
  cumprir: até lá, nada depende do Publicador;
- a data vem do **prazo de recurso** que a publicação do preliminar abriu, e não de uma estimativa do
  GPS. Se alguém recorrer, o definitivo espera também o julgamento;
- a presidência vê a espera porque conduz o Edital, mas a linha não diz que o ato é dela.

**Seu desafio:**

1. Como **Publicador**, abra **Minhas atividades**. Diga, sem abrir o Edital, o que espera, desde
   quando pode ser feito e por quê.
2. Como `treino.presidencia`, compare: a mesma linha, sem papel e com "até".
3. Como o candidato 04 (`cefor-c23r1p04@treinamento.exemplo.test`, código no mailpit), leia no portal o
   resultado preliminar da verificação e o prazo de recurso.

**Resultado esperado:** nada a publicar até o fim do prazo; depois dele, *Publicar o resultado
definitivo…* passa a **Requerem sua ação** do Publicador.

**Atenção:** a mesma da agenda do C22. **Validade:** 4 dias — no fim do prazo de recurso, o definitivo
deixa de esperar.

## C24 — Convocação com entrega pessoal

**Objetivo:** ver o que o GPS diz a quem entrega os documentos no balcão, e registrar o que chegou.

**Você começa com:** o Edital `SIM24`, que manda atender **pessoalmente**, na Secretaria Acadêmica, e 3
convocados com diploma e comprovante de residência a entregar:

| Convocado | Situação |
|---|---|
| 01 | nenhum recebimento registrado |
| 02 | tudo recebido |
| 03 | falta o comprovante de residência, com o motivo escrito |

**Quem faz:** candidato (portal) → presidência (`treino.presidencia`).

**Seu desafio:**

1. Como candidato 01 (código no mailpit), leia a convocação. Diga **onde**, **quando** e **o que
   levar**. Repare que não há onde enviar arquivo.
2. Como candidatos 02 e 03, compare: um lê que não falta nada; o outro, o que falta e por quê.
3. Como `treino.presidencia`, abra a convocação do Edital `SIM24/2026` e, na relação, a página
   do 01. Use **Registrar recebimento**: desmarque um documento e escreva o que faltou.
4. Na página do 03, use **Mudar o recebimento**: ele trouxe o que faltava.
5. Registre o aceite do 02.

**Resultado esperado:** a página de cada um muda com o registro, e o aceite passa sem arquivo nenhum.

**Atenção:** o registro é **opcional**. Sem ele, o aceite também passa, e o GPS não cobra ninguém.

**Validade:** 30 dias.

## C25 — Convocação sem nada a fazer

**Objetivo:** ver a convocação de quem só precisa esperar.

**Você começa com:** o Edital `SIM25`, que diz que valem os documentos da inscrição, e 3 convocados.

**Quem faz:** candidato (portal) → presidência (`treino.presidencia`).

**Seu desafio:**

1. Como candidato 01, leia a convocação e confirme: ninguém pede documento, ida nem confirmação.
2. Como `treino.presidencia`, registre o aceite dos três.

**Resultado esperado:** três aceites. O GPS não deixa registrar *não atendimento*: não havia o que atender.

**Validade:** 30 dias.

## C26 — Requerimento de Matrícula, da convocação ao setor

**Objetivo:** acompanhar o Requerimento de Matrícula do começo ao fim — a pessoa convocada preenche, a
presidência confere e aceita, e o setor que formaliza o recebe.

**Você começa com:** o Edital `SIM26`, que pede o Requerimento na convocação e, só a pessoas do sexo
masculino de 18 a 45 anos, o comprovante de quitação militar. A convocação foi **publicada na página da
seleção**, e a comissão disse nela o que mais fazer: participar do acolhimento da turma. São 3 convocados:

| Convocado | Situação |
|---|---|
| 01 | enviou o Requerimento, teve o aceite registrado e já está no quadro do setor |
| 02 | enviou o Requerimento; o comprovante militar foi devolvido, porque faltou o verso |
| 03 | não enviou nada |

**Quem faz:** candidato (portal) → presidência (`treino.presidencia`) → setor (`treino.formalizacao`, com o
papel **Formalização** — veja *Como entrar*).

**Seu desafio:**

1. Como candidata 03 (código no mailpit), leia a convocação. Diga o que ela **envia pelo GPS** e o que faz
   **fora dele**. Preencha e envie o **Requerimento de Matrícula**, com dados inventados.
2. O comprovante militar não é para ela. Repare que a página diz que não é preciso enviar nada: quem
   registra isso é a comissão.
3. Como candidato 02, leia por que o comprovante voltou e envie outro arquivo.
4. Como `treino.presidencia`, abra a convocação do Edital `SIM26/2026` e, na relação, a página da 03. Em
   **Documentos da convocação**, registre que o comprovante **não se aplica**, com o motivo.
5. Volte à página dela e registre o **aceite**: o GPS pede que você confirme que viu o documento
   dispensado e mostra o texto que ela vai ler, antes de gravar.
6. Abra o novo comprovante do 02, confira e registre o aceite dele.
7. Entre como `treino.formalizacao`, abra **Formalização** e o Edital `SIM26`. As três pessoas aparecem em
   **A exportar**, com a coluna **Requerimento de Matrícula**. Verifique e baixe o pacote.

**Resultado esperado:** três aceites, e um pacote com o Requerimento de cada pessoa em PDF.

**Atenção:** antes do passo 1, tente registrar o aceite da 03. O GPS recusa, e diz o que falta. Os dados do
Requerimento são os que a pessoa declarou: nem a comissão nem o setor os conferem no GPS.

**Validade:** 30 dias.

---

## Quando o cenário já foi usado

Os cenários **guardam** o que você fez. Se outra pessoa for repetir o exercício, peça ao
administrador para **restaurar** aquele cenário: ele ganha uma versão nova (`-R2`) no estado
inicial, e a sua fica na aba Cancelados, para consulta.
