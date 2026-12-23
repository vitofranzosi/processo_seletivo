# Auditoria da operação de convocar

*De 23/12/2026, sobre a `main` em `bf3e8c20`. Primeira fase: diagnóstico e proposta. As decisões da seção 9
são suas. Depois dela, no mesmo dia e a seu pedido, os três defeitos da seção 3 foram corrigidos; o resto
do texto descreve a tela de antes.*

**Hoje e proposta, lado a lado:** [comparacao.html](auditoria-operacao-da-convocacao-2026-12-23/comparacao.html)
(arquivo único, abre em qualquer navegador).

## 1. Conclusão

1. **O campo do item do Edital protege um risco real, mas está no lugar errado.** Ele deve sair da
   convocação e virar uma escolha na composição do Edital: *"onde a convocação é publicada"*. O GPS já sabe
   em que seção essa regra sai impressa, e pode citá-la sozinho.
2. **A tela deve ter uma decisão e um botão.** Quem, vaga, motivo e prazo no alto; onde publica e o que a
   pessoa recebe no meio; o que acontece ao confirmar no fim.
3. **O aviso por e-mail entra nesta mesma confirmação.** A
   [auditoria do candidato](#8-comunicação-com-o-candidato), feita hoje noutra sessão, já o propõe. Aqui ele
   só ganha o lugar na tela.
4. **Achei três defeitos que não esperam o redesenho** (seção 3). O mais grave: Enter no campo do item
   convoca e publica.

## 2. Como foi verificado

- **Telas reais**, num navegador, contra PostgreSQL: convocar uma pessoa e os titulares, por publicação e
  por mensagem; publicar no GPS e fora dele; esquecer o item; a tela de aviso; e o portal do candidato.
- **Código e specs** `019`, `050`, `060`, `066`, `120`, `125`, `140`, `149`, `152`, `159`, `167` e `209`.
- **Dezoito Editais** da amostra e os seis modelos do GPS, para saber onde eles mandam publicar.

**Não verifiquei:** leitor de tela; a tela com pessoas da comissão; o Enter em navegadores além do Chromium.

## 3. Três defeitos, corrigidos em 23/12/2026

| # | O que acontece | Prova |
|---|---|---|
| **D1** | **Enter no campo do item convoca e publica.** Com a autoridade escolhida, a tecla aciona o primeiro botão do formulário, que é o vermelho. O ato não se desfaz | digitei "x" e Enter: 1 convocação e 1 publicação oficial ([sonda](auditoria-operacao-da-convocacao-2026-12-23/roteiro/sonda-publicar-no-gps.json)) |
| **D2** | **Esquecer o item expulsa a pessoa da conferência.** Ela volta ao começo da outra tela e perde pessoa, prazo, frase e autoridade. A mensagem manda escolher *«Fora do GPS»*, nome que nenhum botão tem | [captura](auditoria-operacao-da-convocacao-2026-12-23/capturas/hoje/2-sem-o-item-1280.jpg) |
| **D3** | **"Registrar outra publicação" troca a publicação oficial por um texto qualquer.** O botão continua no cartão de quem já foi convocado no GPS. Usado, o candidato deixa de ver a publicação oficial e lê "site do campus", e o início do prazo registrado muda | [sonda](auditoria-operacao-da-convocacao-2026-12-23/roteiro/sonda-registrar-outra.json) |

O vencimento de cada pessoa não muda no D3, porque é uma data fixa. Muda o que o sistema diz sobre de onde
ele corre.

A agenda da Etapa (`167`) tem um botão só e um campo igual. Pela leitura do código, tinha o mesmo D1.

**A correção:**

- **D1.** O Enter não envia nada na conferência, na correção da convocação, na página de publicação e na
  agenda da Etapa. Só o botão pratica o ato.
- **D2.** A recusa do item e a da autoridade ficam na conferência, no campo, com tudo o que foi preenchido. O
  navegador também aponta o item vazio antes de enviar.
- **D3.** O cartão de quem foi convocado pelo GPS não oferece outro registro, e o comando o recusa. Quem foi
  convocado por publicação externa continua podendo registrar outra.

Ficou como estava: Enter no campo *"onde a lista foi publicada"* registra a publicação externa.

## 4. Diagnóstico da tela

![Hoje](auditoria-operacao-da-convocacao-2026-12-23/capturas/hoje/1-conferir-uma-1280.jpg)

| # | Problema | Efeito |
|---|---|---|
| T1 | Dois botões de convocar. O caminho mais comum é vermelho; o alternativo, verde. Os dois são irreversíveis | a cor recomenda o caminho errado |
| T2 | A escolha de onde publicar só existe no botão. A tela explica os dois caminhos ao mesmo tempo | a pessoa lê regras do caminho que não vai usar |
| T3 | O nome de quem será convocado está em corpo comum, numa lista de um item, dentro de uma caixa vermelha de erro | o dado mais importante é o menos visível |
| T4 | *"O prazo corre a partir do registro da publicação"* aparece também para quem publica no GPS, onde corre da publicação | a frase é falsa no caminho principal |
| T5 | A tela anterior diz que a publicação *"você registra depois"*. É texto de antes da `159` | promete um passo que não existe mais |
| T6 | Prazo e fundamento cabem em 160 px, ao lado de meia página vazia. A regra geral de listas de 15/11 desmontou a coluna de 12/11 | altura dobrada sem conteúdo |
| T7 | Nada alerta para prazo curto. Na sua captura, o prazo vence no mesmo dia da apuração | um erro de digitação tira a vaga de alguém |
| T8 | Vocabulário interno: *recorte*, *linha geral do quadro*, *espécie*, *veículo*, *sucedê-la com motivo* | exige conhecer o sistema por dentro |
| T9 | *"Conferir de novo"* sempre à vista, embora só sirva a quem editou a frase opcional | quarto botão sem uso na maioria das vezes |
| T10 | Autoridade sem marca, mesmo quando só há uma | escolha sem alternativa |
| T11 | Depois de confirmar, nada diz que ninguém foi avisado. O próximo passo sugerido é *"publicar o resultado"* | o aviso manual fica esquecido |

**O que já está bom e fica:** a conferência antes do ato, que não grava nada; a assinatura que impede
confirmar um texto diferente do que foi lido; a chave contra o duplo clique; e a ausência de rolagem lateral
no celular.

## 5. O campo do item do Edital

### 5.1 De onde vem

É decisão sua, de 11/11/2026, na `149`. A pergunta foi como o GPS saberia que a página dele é o lugar oficial.
A resposta escolhida: a comissão declara a cada publicação. A `159` repetiu a exigência na conferência
(FR-6809) e proibiu o sistema de supor o lugar (FR-6808).

**A própria `149` deixou a alternativa registrada**, no fim da spec: pôr o lugar no conteúdo do Edital, *"com o
custo de um degrau de schema"*.

### 5.2 Para que serve

O prazo corre da publicação. Se o Edital manda publicar em outro site e a comissão publica só no GPS, o prazo
de todos pode ser contestado. **O risco existe na amostra:**

| O Edital diz que a convocação sai | Exemplos |
|---|---|
| na página do próprio processo seletivo | 57/2026, 46/2026, e o modelo de chamada pública do GPS |
| no site do Cefor | 69/2026 e 76/2026, item 7.2 |
| na página do Cefor **e** na do Ifes | 140/2025, item 10.6; 89/2026, item 12.5; 90/2026, item 11.5 |

O exemplo que a tela sugere, *"item 7.2 do Edital"*, é o do 69/2026, que manda publicar no site do Cefor, e não
no GPS.

### 5.3 O que acontece com o texto

| Pergunta | Resposta |
|---|---|
| Onde fica gravado? | Na publicação (`PublicacaoDeConvocados.declaracao_do_veiculo`) e na trilha |
| Quem lê depois? | **Ninguém, em tela nenhuma.** Não sai na página pública, no PDF nem na lista de publicações da gestão. Só na trilha de auditoria |
| É validado? | **Não.** Basta não ser vazio. O sistema gravou *"Veículo declarado: x."* |
| Quantas vezes é pedido? | Uma por ato: titulares, cada suplente, cada correção, cada publicação pendente, cada agenda |
| Quanto isso soma? | No modelo de sorteio com reserva, 7 cursos com 3 listas dão **até 21 vezes só na primeira chamada** |
| Outras publicações pedem? | Só a agenda da Etapa. O resultado, que abre prazo de recurso, e a relação de inscrições não pedem |

**Há precedente de hoje.** A `209` retirou uma declaração parecida, a de encerramento do prazo recursal: passou
a valer a resposta do Edital, e a pergunta saiu do ato.

### 5.4 O GPS já sabe a resposta?

**Metade.** Ele sabe **onde** está escrito, e não **o que** está escrito:

- O Edital publicado diz *"por publicação"*, sem dizer o lugar. O lugar está só no texto livre. Procurar a
  frase no texto seria adivinhar norma, o que o projeto já recusou na `025`.
- O número da seção é calculado. Rodei a numeração nas sete versões lançadas dos modelos, e todas a devolvem
  (seção 9 ou 10, *"Como será a convocação?"*).

Falta um dado: **onde**.

### 5.5 Recomendação: automatizar

| Alternativa | Trabalho da comissão | Segurança | Avaliação |
|---|---|---|---|
| Manter como está | em todo ato | fraca: aceita qualquer texto | não |
| Só eliminar | nenhum | nenhuma: perde o controle do 69/2026 | não |
| Reaproveitar a última resposta do mesmo Edital | uma vez por Edital | igual à de hoje | **sim, já** |
| O Edital declara, e o ato lê | nenhuma vez | forte: norma publicada, com versão | **sim, destino** |

**Como fica no destino:**

- Na composição, junto de *"Como a convocação é comunicada"*, uma pergunta por Edital: na página desta
  seleção, ou em outro endereço oficial. Sem resposta, o Edital por publicação não publica.
- O documento imprime: *"…será feita por publicação, na página deste processo seletivo."*
- A convocação lê a versão vigente, mostra a origem e **continua gravando a declaração na mesma coluna**, agora
  escrita pelo sistema: seção, título e versão do Edital. A trilha fica melhor que a de hoje.
- Quem muda o lugar é a Retificação. O ato não oferece o caminho que o Edital não admite.

## 6. Proposta

![Proposta](auditoria-operacao-da-convocacao-2026-12-23/capturas/proposta/1-definido-no-edital-1280.jpg)

**A tela responde na ordem em que se pergunta:**

1. **Quem, vaga, por quê, até quando.** Quatro colunas iguais. Cada dado diz se foi calculado ou informado.
2. **Onde será publicada.** Definida no Edital, só aparece. Não definida, duas opções, e os campos são só os da
   escolhida.
3. **O que a pessoa recebe.** E-mail e área do candidato. Os textos inteiros ficam a um clique.
4. **Ao confirmar.** Três consequências em ordem, a marca *Irreversível* e um botão.

| Hoje | Proposta |
|---|---|
| Será convocada, para vaga que vagou | Uma vaga ficou livre. É a próxima pessoa da fila: 7º lugar |
| recorte «Ampla concorrência (linha geral do quadro)» | Ampla concorrência |
| Onde o Edital admite a página pública do GPS como veículo | Onde o Edital manda publicar a convocação? |
| Autoridade signatária da publicação | Quem assina a publicação |
| Convocar Fulano (a publicação será registrada depois) | Convocar Fulano sem publicar |
| Corrigir a convocação é sucedê-la com motivo | Para mudar algo depois, use «Corrigir esta convocação», com motivo |

**Comportamentos que mudam:** Enter nunca convoca; a recusa aparece no campo, sem sair da tela; prazo curto
gera aviso, e não impede; a única autoridade vigente já vem dita.

### O ganho, medido

Mesma pessoa, mesmos dados, a 1280 px. O destino supõe o Edital declarando o lugar e o aviso automático.

| | Hoje | Primeira entrega | Destino |
|---|---:|---:|---:|
| Altura da página | 2.006 px | 1.091 px | 900 px, uma tela |
| Palavras à vista | 447 | 244 | 209 |
| Botões de convocar | 2 | 1 | 1 |
| Decisões na conferência | 3 | 2 na primeira vez, 0 depois | 0 |
| Página no celular | 2.817 px | 2.205 px | 1.917 px |

"0 decisões" vale para a unidade com uma autoridade vigente. Com mais de uma, a escolha continua.

### Os wireframes

Usam a folha de estilos real. Nenhum rola na lateral a 1280, 375 ou 320 px. As opções funcionam sem script.

| Tela | Situação | Entrega |
|---|---|---|
| [1](auditoria-operacao-da-convocacao-2026-12-23/prototipos/1-definido-no-edital.html) | O Edital disse onde | 2 |
| [2](auditoria-operacao-da-convocacao-2026-12-23/prototipos/2-primeira-vez-no-gps.html) | Primeira convocação do Edital | 1 |
| [3](auditoria-operacao-da-convocacao-2026-12-23/prototipos/3-fora-do-gps.html) | Publicação fora do GPS | 1 |
| [4](auditoria-operacao-da-convocacao-2026-12-23/prototipos/4-resposta-reaproveitada.html) | Convocações seguintes | 1 |
| [5](auditoria-operacao-da-convocacao-2026-12-23/prototipos/5-titulares.html) | Titulares num ato só | 1 e 2 |
| [6](auditoria-operacao-da-convocacao-2026-12-23/prototipos/6-falta-o-item.html) | Falta o item | 1 |
| [7](auditoria-operacao-da-convocacao-2026-12-23/prototipos/7-prazo-curto.html) | Prazo curto | 1 |
| [8](auditoria-operacao-da-convocacao-2026-12-23/prototipos/8-depois-de-confirmar.html) | Depois de confirmar | 1 |
| [9](auditoria-operacao-da-convocacao-2026-12-23/prototipos/9-composicao-do-edital.html) | Composição do Edital | 2 |

## 7. O que não muda

| Garantia | Como a tela passa a dizer |
|---|---|
| Ordem de classificação e ocupação | *"É a próxima pessoa da fila: 7º lugar"*, com a origem |
| Ato imutável, com autoria | marca *Irreversível* e *"com o seu nome como autor"* |
| Convocar e publicar juntos, ou nada | um botão só |
| Prazo conta da publicação | *"o prazo começa a contar"*, na segunda consequência |
| Autoridade que assina | sempre à vista |
| Dados pessoais | *"Ver o que fica público"* mostra a linha como sai |
| Correção por sucessão, com motivo | *"use «Corrigir esta convocação»"* |

Exceção à ordem, desistência anterior e regularização continuam com o aviso próprio que têm hoje. Não
desenhei essas variantes; a spec precisa cobri-las.

## 8. Comunicação com o candidato

**A frase *"nenhuma mensagem sai"* é verdadeira só na convocação por publicação**, que é a dos seis modelos.
Ali existe um aviso manual, noutra seção, um por lista. Por mensagem individual, o e-mail já sai na
confirmação, porque ele **é** o ato.

| | Publicação oficial | Aviso por e-mail |
|---|---|---|
| O que é | o ato que convoca | complemento |
| Inicia prazo? | sim | não |
| Se falhar | nada é gravado | nada muda na convocação |
| Quando | na confirmação | logo depois, pela fila |

**Três frentes tocam este ponto, e cada uma fica com uma parte:**

| Frente | O que decide | Situação |
|---|---|---|
| Auditoria do candidato (sessão de hoje, worktree `gps-convocacao-auditoria-fb60f8`) | o e-mail da convocação publicada: texto, envio, reenvio (Entrega B dela); a página do candidato (Entrega A) | segundo aquela sessão, você aprovou lá as entregas A, B e C; vira a spec `214`, com código depois da `211` |
| `213`, lembretes | lembrete, comprovante e prazo prorrogado | especificada, à espera das suas respostas |
| **Esta** | onde o aviso aparece para quem convoca | proposta |

**A fronteira com a `214`**, informada por aquela sessão: ela define o conteúdo do aviso e da orientação ao
convocar, e os dados deles. O desenho da conferência, o início do prazo e o lugar da publicação ficam aqui. Se
a `214` entrar antes, ela acrescenta as linhas à tela de hoje.

Não proponho outra spec de e-mail. Se a Entrega B sair depois, a primeira tela diz *"Nenhum aviso sai sozinho"*
e leva ao aviso manual, em vez de prometer o que não acontece.

A Entrega C dela, a orientação escrita ao convocar, acrescentaria um campo a esta tela. O lugar é o quadro
*"O que a pessoa recebe"*.

## 9. Decisões que dependem de você

1. **O Edital passa a dizer onde a convocação é publicada?** Recomendo sim. Substitui a sua decisão de 11/11,
   de declarar a cada ato.
2. **Como tratar o Edital que manda publicar em dois sites** (140/2025, 89/2026, 90/2026)? Não tenho
   recomendação fechada: falta saber de qual publicação o prazo corre. É pergunta para a equipe de seleção.
3. **Enquanto o Edital não diz, a resposta da primeira convocação vale para as seguintes?** Recomendo sim, à
   vista e com quem a deu, e perguntando de novo depois de uma Retificação.
4. **A única autoridade vigente já vem marcada?** Recomendo sim.
5. **A partir de quanto o prazo é curto?** Sugiro menos de dois dias, a mesma régua do lembrete da `213`. Só
   avisa.
6. *Respondida em 23/12:* "Registrar outra publicação" saiu de quem foi convocado no GPS (D3).

A decisão sobre o envio do e-mail é a primeira da auditoria do candidato, e não se repete aqui.

## 10. Impacto

### 10.1 Specs

| Spec | Requisito | Mudança | Entrega |
|---|---|---|---|
| `159` | FR-6803, FR-6808, D-006 | uma escolha e um botão, em vez de um botão por lugar | 1 |
| `159` | FR-6809 | a declaração pode vir da publicação anterior; depois, do Edital | 1 e 2 |
| `149` | 1ª decisão, FR-5703, D-012 | o lugar é do Edital; a coluna continua, escrita pelo sistema | 2 |
| `149` | FR-5731 | sem registro externo sobre publicação oficial do GPS | 0 |
| `140`, `152` | ordem da conferência, FR-5820, UX-530 | a frase opcional recolhida; o botão continua nomeando a pessoa | 1 |
| `125` | frases do canal | prazo da publicação no GPS separado do registro externo | 1 |
| `050` | FR-870 | redação do fundamento, só dos atos novos | 1 |
| `120` | formulário da correção | mesma escolha e mesma leitura do Edital | 1 e 2 |
| `167` | D-008 | a agenda passa a ler o mesmo dado? Decidir na spec | 2 |
| `201` | modelos do GPS | versão nova dos seis, com o lugar declarado | 2 |

### 10.2 Regras e código

- **Entregas 0 e 1 não têm migration.** Só leitura, tela e o texto das recusas.
- **A entrega 2 sobe o schema do Edital de 31 para 32.** Alcança composição, validação, Retificação, PDF,
  importação e modelos. Só há homologação, então não há acervo de produção a converter; os Editais já
  publicados lá seguem pela pergunta da entrega 1.
- **Guardiões que vão acusar:** a lista de botões das telas de ato, os testes da `159` na tela e a varredura de
  vocabulário.
- **Conflito com a `211`:** ela está alterando `views.py`, `fluxo.py` e `convocacao.html` agora.

## 11. Encaminhamento no SDD

| Ordem | Entrega | Tamanho | Antes de começar |
|---|---|---|---|
| 0 | **Correção dos defeitos D1, D2 e D3**, com teste de regressão | pequena | feita em 23/12 |
| 1 | **Spec: a conferência com uma decisão** | pequena a média, sem migration | decisões 3 a 5; merge da `211` |
| — | Aviso da convocação publicada (Entrega B da outra auditoria) | pequena a média | as decisões dela |
| 2 | **Spec: o Edital diz onde a convocação é publicada** | média, com schema | decisões 1 e 2 |

- **Por que duas specs.** A 1 muda uma tela da comissão e pode ser revertida sozinha. A 2 muda norma publicada.
- **Por que a 1 antes.** Ela já resolve a repetição e desenha o espaço que a 2 preenche.
- **Numeração:** `210` a `214` estão tomadas. A próxima livre é a `215`, a partir de FR-11900, SC-5700 e
  UX-3500. Confira de novo ao criar.
- **Modelos do GPS:** uma versão nova só de cada um, com o lugar da publicação e os textos que a `214` propuser.
- **Fluxo de cada uma:** `/speckit-specify` com este documento, `/speckit-clarify`, plano, tarefas e
  `/speckit-analyze`.

**Critérios de aceite que eu levaria para as specs:**

- Enter em qualquer campo da conferência não grava nada;
- nenhuma recusa apaga o que foi preenchido;
- a tela nunca mostra regra do caminho não escolhido;
- a segunda convocação do mesmo Edital não pergunta de novo onde publicar;
- todo ato publicado no GPS grava a origem da declaração: quem a deu, ou a seção e a versão do Edital;
- cinco de cinco pessoas da comissão dizem, sem ajuda, quem será convocado, até quando e o que acontece ao
  confirmar.

## 12. Como reproduzir

Em [roteiro/](auditoria-operacao-da-convocacao-2026-12-23/roteiro/): `capturar_hoje.py` (telas de hoje e
sondas), `gerar_prototipos.py`, `capturar_prototipos.py` e `gerar_comparacao.py`. As capturas de hoje são as
páginas do sistema com os dados do teste trocados pelos do exemplo; layout e textos são os reais. Todas as
pessoas são fictícias.
