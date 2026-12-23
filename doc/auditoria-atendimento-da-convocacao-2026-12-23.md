# Auditoria do atendimento à convocação pelo candidato

*De 23/12/2026, sobre a `main` em `bf3e8c20`. Primeira fase: diagnóstico e proposta. Nenhum código de
produção foi alterado. As decisões da seção 9 são suas.*

> **No mesmo dia**, o usuário aprovou o diagnóstico e as três entregas. A especificação é a
> [`214`](../specs/214-atendimento-da-convocacao/spec.md). O R6 foi reproduzido, e é mais grave do que está aqui:
> [modelos e o atendimento](modelos-e-o-atendimento-da-convocacao-2026-12-23.md).

**Protótipos lado a lado com as telas de hoje:**
[comparação](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/index.html).

## 1. Conclusão

**A tela que você viu é uma das duas que existem.** O portal tem duas páginas de convocação:

| | Quando o GPS pede documento | Quando não pede |
|---|---|---|
| O que a página faz | conduz: diz o que falta, tem botão principal, andamento e retorno do envio | informa: dados do ato, *"Siga as instruções do Edital"* e, como único botão, *"Desistir desta vaga"* |
| Quem a desenhou | specs `118`, `121`, `150` e `154` | ficou congelada de propósito nas mesmas specs |

**E a página fraca é a mais comum.** Dos seis modelos de referência do GPS, só um pede documentos a todos
os convocados. Nenhum usa o Requerimento de Matrícula nativo.

**O e-mail existe, mas não nesse caminho.** Depende da forma de convocação que o Edital declara:

- **Mensagem individual:** o e-mail sai na confirmação, com prazo e link direto.
- **Publicação:** ninguém recebe nada, a não ser que a comissão abra outra tela e envie um aviso manual.
  **Os seis modelos do GPS convocam por publicação.** Na simulação, duas pessoas foram convocadas e a
  caixa de saída ficou vazia.

**Recomendo duas entregas pequenas, sem estado novo no banco:** a página que conduz também quando o
atendimento é fora do GPS (Entrega A) e o aviso por e-mail na própria confirmação da publicação
(Entrega B). Uma terceira, a orientação escrita ao convocar (Entrega C), depende de uma decisão sua.

## 2. Como foi verificado

- **Código e specs** lidos: `convocacao`, `portal`, `avisos`, `requerimentos` e as specs `019`, `063`,
  `066`, `115`, `118`, `121`, `125`, `134`, `149`, `154`, `156`, `159`, `167` e `208`.
- **Telas reais**, num navegador, com as fixtures da suíte contra PostgreSQL: convocação por publicação
  (aberta, vencida e aceita), por mensagem, só com requerimento e com documentos, a 1280 e a 375 px.
- **Mensagens** lidas da caixa de saída da simulação.
- **Os seis modelos de referência**, lidos do catálogo.

**Não verifiquei:** entrega por servidor de correio real; um Edital derivado do modelo 2 percorrido na
tela; leitor de tela nos protótipos. O curso aparece como "Perfil" nas capturas: é o nome da fixture.

**Trabalho paralelo.** A `211` (segurança do não atendimento e do aceite) está em implementação noutra
worktree, ainda sem merge. Li a spec e o roadmap dela como estão hoje; podem mudar.

## 3. Diagnóstico funcional

### 3.1 O que é "atender" no GPS

**Não existe um ato chamado "atender".** Existem três coisas:

1. **O que a pessoa faz pelo GPS:** enviar documentos, enviar o Requerimento de Matrícula ou renunciar.
2. **O que ela faz fora do GPS:** comparecer, entregar em papel. O sistema não sabe que aconteceu.
3. **O que a comissão registra:** o desfecho. São sete, e só **aceite** e **regularização** contam a
   pessoa como ocupante (`convocacao/domain/nomes.py:105`).

Nenhum prazo produz desfecho sozinho, e nenhum candidato registra o próprio aceite.

### 3.2 As suas perguntas

| Pergunta | Resposta |
|---|---|
| Que ações se esperam do convocado? | As que o Edital configurou: documentos "na convocação", Requerimento "na convocação", ambos ou nenhum |
| Como o sistema sabe que ele cumpriu? | Com pedido pelo GPS, a lista de tarefas fica vazia (`portal/obrigacoes.py:814`). Sem pedido, **não sabe** |
| Aparece como pendência no acompanhamento? | Sim: selo *"Convocação aberta"* e prazo em Minhas inscrições, e a situação *"Convocado"* no topo do acompanhamento. Falta dizer o que fazer |
| Há atendimento externo? | Sim, e é comum. O Edital não o declara de forma estruturada; está só no texto |
| Prazo vencido? | O envio fecha e a pessoa continua "Convocado" até a comissão registrar o desfecho |
| Já atendida? | O título muda para *"Acompanhe sua convocação"* e, depois, *"Resultado da sua convocação"* |
| Relação com a ocupação? | A convocação não ocupa vaga; o aceite ocupa, na apuração seguinte |
| Relação com a desistência? | A renúncia (`208`) substitui prazo e pendências na página. Está desligada em produção |

### 3.3 Os seus sete conceitos já existem

**Nenhum pede estado novo no banco.** Todos são derivados do que já se grava.

| Conceito | De onde sai hoje | O candidato lê hoje |
|---|---|---|
| Convocação publicada | comunicação registrada com sucesso (`ComunicacaoEmitida`) | *Você tem uma convocação!* |
| Atendimento em andamento | prazo correndo e tarefa pendente | *Você ainda precisa…*, só com documento |
| Ações concluídas | prazo correndo e nenhuma tarefa | *Acompanhe sua convocação* |
| Aguardando análise | documento recebido e não conferido | *Aguardando conferência*, só com documento |
| Vaga efetivamente ocupada | **o GPS não afirma isso.** O aceite conta na ocupação, e a tela diz que não é matrícula | *Vaga aceita* |
| Prazo encerrado | vencimento decorrido, sem desfecho | *O prazo desta convocação terminou* |
| Desistência | renúncia confirmada; depois, desfecho registrado | a situação da renúncia |

A `211` acrescenta uma leitura útil: *nada exigido pelo sistema*. É exatamente o caso externo. A Entrega A
deve usar a mesma leitura, e não criar outra.

## 4. Cenários existentes

### 4.1 O que cada modelo do GPS pede

| Modelo | Forma | Pedido pelo GPS na convocação | Página que o convocado vê |
|---|---|---|---|
| Bolsista por carta e entrevista | publicação | nada | a que só informa |
| Ingresso por sorteio, sem reserva | publicação | nada | a que só informa |
| Ingresso por títulos, com reserva | publicação | nada | a que só informa |
| Ingresso por sorteio, com reserva | publicação | 1 documento, condicional | a que conduz |
| Cadastro de reserva por títulos | publicação | 1 documento, condicional | a que conduz |
| Chamada pública por sorteio | publicação | 11 documentos | a que conduz, **em conflito com o texto** (R6) |

### 4.2 A matriz

| O que se pede | Aberta | Parte da pessoa feita | Prazo vencido | Resultado |
|---|---|---|---|---|
| **Nada pelo GPS** | ❌ genérica, sem ação | ❌ o sistema não sabe, e não diz isso | ❌ ainda manda *"seguir as instruções"* | 🟡 sem próximo passo |
| **Só Requerimento** | 🟡 tem botão, abaixo da frase genérica | 🟡 o título muda, mas a frase genérica continua | 🟡 | 🟡 |
| **Documentos** | ✅ | ✅ | ✅ | 🟡 sem próximo passo |

✅ conduz · 🟡 em parte · ❌ não conduz

## 5. Diagnóstico visual da página sem documento

![Hoje](auditoria-atendimento-da-convocacao-2026-12-23/capturas/hoje/pub-aberta-convocacao-1280.jpg)

| # | O que acontece | Onde |
|---|---|---|
| V1 | Nenhuma ação principal; o único botão é desistir | `portal/templates/portal/convocacao.html:96` |
| V2 | *"O que fazer"* vem depois dos dados do ato e do fundamento | mesma página |
| V3 | Não diz que o atendimento é fora do GPS, nem que o GPS não saberá se ele ocorreu | — |
| V4 | Os dados do ato saem sem estilo; a página com documento já os mostra em grade | `convocacao.html:74` (`dl class="meta"`) |
| V5 | A consequência de não atender só aparece no acompanhamento | decisão sua de 11/11 (`154`, D-007) |
| V6 | Requerimento enviado, e a página ainda manda *"seguir as instruções do Edital"* | captura `B2` |
| V7 | Vencida, fala de *"algo que você enviou"* a quem nunca teve o que enviar | `portal/obrigacoes.py:481` |
| V8 | Já aceita, oferece *"ajuda com os documentos ou com o prazo"* ao lado de desistir | `_oferta_da_renuncia.html:13` |
| V9 | *"Você foi chamado"*, embora o título e o e-mail já evitem o masculino genérico | `portal/desfecho.py:90` |

**Isto não foi descuido.** A `118` e a `121` mantiveram *"a estrutura de hoje"* sem documento, e a `154`
confirmou, porque o sistema não verifica o cumprimento externo. A razão continua certa. A conclusão pode
mudar: não saber se a pessoa cumpriu não impede dizer **o que fazer e que o GPS não saberá**.

## 6. Lacunas de comunicação

### 6.1 Quem recebe o quê

| Situação | Por mensagem individual | Por publicação |
|---|---|---|
| Primeira chamada | ✅ na confirmação | ❌ só por aviso manual |
| Suplentes e chamadas seguintes | ✅ | ❌ só por aviso manual |
| Vaga desocupada ou acrescida | ✅ | ❌ só por aviso manual |
| Convocação corrigida | ✅ diz que substitui a anterior | ❌ manual, e o texto **não diz** que corrige |
| Regularização de indeferido | ✅ | ❌ **mesmo quando o Edital promete e-mail** (R5) |
| Chamada antiga registrada depois (`184`) | nenhum, de propósito | nenhum, de propósito |

### 6.2 O aviso manual não resolve

Existe desde a `066`: *"Avisar os convocados desta publicação"*. Na prática:

- **É fácil esquecer.** Nada na confirmação nem em "Minhas atividades" lembra a comissão.
- **É um por recorte.** Três cursos com quatro listas são doze envios.
- **O assunto não diz convocação:** *"Nova publicação disponível"*.
- **O corpo não diz o prazo** e leva à lista de inscrições, e não à convocação.
- **No GPS, a "publicação oficial" sai como frase, sem link.**

Texto real, da simulação:
[aviso-manual.txt](auditoria-atendimento-da-convocacao-2026-12-23/capturas/hoje/aviso-manual.txt).

### 6.3 O que já está bem resolvido

| Requisito seu | Mensagem individual | Fila de avisos |
|---|---|---|
| Só depois do ato gravado | ✅ | ✅ |
| Sem duplicar no duplo clique | ✅ chave reservada antes do envio | ✅ tentativa gravada antes do envio |
| Rastreável | ✅ | ✅ por pessoa e por tentativa |
| Falha e reenvio | 🟡 reenvio manual | ✅ até três tentativas e reenvio com motivo |
| Não segura a tela | ❌ envia dentro da requisição | ✅ sai pelo despacho, a cada minuto |

A infraestrutura existe. Falta acioná-la na publicação e dar a ela o texto certo.

## 7. A jornada de ponta a ponta

| Etapa | Ruptura |
|---|---|
| Publicação | **R1.** A comissão publica, e nada diz que ninguém foi avisado |
| Notificação | **R2.** Sem e-mail, o convocado depende de consultar a página, com o prazo correndo |
| Acesso | **R3.** O círculo: o e-mail diz *"as instruções estão na sua área"*, e a área diz *"siga as instruções do Edital"* |
| Identificar o que fazer | **R4.** Sem documento, não há ação, local nem horário |
| Atendimento | **R5.** Dois modelos (sorteio, com e sem reserva) dizem que o convocado para regularizar *"receberá um e-mail"* e que o prazo conta dele. O GPS usa a forma do Perfil, que é publicação, e não envia |
| Atendimento | **R6.** O modelo de chamada pública manda *"comparecer pessoalmente"*, e os 11 documentos estão configurados como pedidos na convocação. Isso abre o envio pelo portal. A pessoa pode enviar por aqui e achar que cumpriu. *Conclusão pela leitura do código* |
| Acompanhamento | **R7.** Atendeu fora do GPS e nada muda na tela. Ninguém diz que isso é esperado |
| Desfecho | **R8.** Aceito, lê *"Os próximos passos são os que o Edital indica"*. A `156` já especificou a frase certa, ainda sem código |
| Desfecho | **R9.** O resultado não gera e-mail. Também é da `156` |

## 8. Proposta

### Entrega A — A página que conduz

**Uma estrutura só**, com ou sem documento: por que → até quando → o que fazer → onde você está → dados
do ato → desistência.

| O que o Edital pede | "O que você precisa fazer" | Ação principal |
|---|---|---|
| Documentos, com ou sem requerimento | *Corrigir 1 documento e enviar 1 documento.* | Ver o que preciso fazer |
| Só o requerimento | *Preencher e enviar o Requerimento de Matrícula.* | Preencher o Requerimento de Matrícula |
| Nada pelo GPS | *Atenda como o Edital indica, fora do GPS.* + o trecho publicado | Ver o Edital publicado |
| Parte da pessoa feita | *Nada a fazer agora.* + o que foi recebido e quando | nenhuma |
| Vencida | *E agora?* + quem decide e com quem falar | nenhuma |

- **"Onde você está"** mostra quatro passos: convocação publicada, sua parte, com a comissão, resultado.
  Sem percentual, que se leria como aprovação. No caso externo, diz que o GPS não recebe confirmação.
- **Nenhum "confirmar interesse".** Nenhum dos seis modelos o exige, e o GPS não tem esse ato.
- **"Enviar documentos" não vira o nome do botão:** a `118` reserva "Enviar" para o que de fato envia.
- **A desistência** fica no fim, recolhida, como link. O que ela diz e faz não muda (`208`).
- **O acompanhamento e a lista** leem a mesma frase e a mesma ação.
- **Reaproveita** a projeção de `portal/obrigacoes.py`, a folha do portal e o desenho da `156` para achar a
  seção do Edital. **Sem migration.**

### Entrega B — O aviso na confirmação da publicação

Ao confirmar *"Convocar e publicar no GPS"*, ou ao registrar a publicação externa, o GPS cria o aviso de
cada convocado. A conferência já mostra antes: *"2 pessoas serão avisadas por e-mail; 0 sem endereço"*.
É o padrão que a agenda da Etapa usa desde a `167`.

| Exigência | Como fica |
|---|---|
| Só após a publicação | o aviso nasce na mesma gravação; sem publicação, não há aviso |
| Não depende da entrega | o prazo corre da publicação; falha de e-mail não muda nada |
| Sem duplicar | um primeiro aviso por convocação; uma mensagem por pessoa por publicação |
| Situação que mudou | antes de cada tentativa, relê: com desfecho, renúncia, correção ou vencimento, não sai |
| Reenvio e histórico | os da `066`, sem tela nova |
| Correção de prazo | texto próprio: qual publicação corrige e qual prazo vale |
| Mensagem individual | **sem** segundo e-mail: ali a mensagem já é o ato |
| Texto | fixo, do sistema, porque leva prazo e link; o aviso manual continua para casos à parte |

**O texto da mensagem individual também muda** quando nada é pedido pelo GPS: sai a promessa de
*"instruções na sua área"* e a frase de que *"a comissão confere o que você enviar"*.

**Exemplo** ([HTML](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/9-email-externo.html) ·
[correção](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/10-email-correcao.html)):

```text
Assunto: Ifes · Convocação no Edital 90/2026: prazo até 28/12

Você tem uma convocação no Edital 90/2026
Processo Seletivo 2027/1 · Curso Técnico em Informática

Para atender, siga o que o Edital indica: esta convocação não pede envio pelo GPS.
Na sua área do candidato, você vê o que fazer, o trecho do Edital e o prazo.

Prazo para atender: até segunda-feira, 28/12/2026, às 18h00.

Ver minha convocação: https://…/selecoes/inscricoes/…/convocacao
Como entrar: informe o seu e-mail na tela de acesso e digite o código de seis dígitos
que enviaremos numa mensagem separada.

Publicação oficial: 1ª publicação de convocados, em 23/12/2026, às 11h15.
https://…/selecoes/convocados/…

Este aviso não é a convocação: o prazo corre da publicação oficial, e não do
recebimento deste e-mail.
Em caso de dúvida, fale com selecao@exemplo.test.
```

Não leva nome, CPF, posição nem lista de concorrência, que pode revelar cota.

### Entrega C — A orientação escrita ao convocar *(depende de você)*

O próprio Edital do modelo 2 diz *"na data indicada no ato da convocação"*. Hoje o ato não tem onde
indicá-la. A proposta é um campo opcional ao convocar, com quando, onde e o que levar, conferido antes e
mostrado na página, na relação publicada e no e-mail. Pede migration e só acrescenta.

### Alternativas descartadas

| Alternativa | Por que não |
|---|---|
| Candidato declara *"já atendi"* | obrigação artificial, e daria falsa segurança |
| Estado novo de atendimento no banco | tudo já se deriva; duplicaria a leitura da `211` |
| Trocar os modelos para mensagem individual | muda de onde o prazo corre: é decisão do Edital |
| Campo estruturado no Edital, agora | é esquema de conteúdo publicado; comece pelo ato (C) |

### Os protótipos

| Tela | Cenário | Entrega |
|---|---|---|
| [1](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/1-externo.html) | Externo, com o que já está publicado | A |
| [2](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/2-externo-com-orientacao.html) | Externo, com orientação do ato | C |
| [3](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/3-requerimento.html) | Pelo GPS: só requerimento | A |
| [4](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/4-documentos.html) | Pelo GPS: documentos, um a corrigir | A |
| [5](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/5-atendido.html) | Parte da pessoa feita | A |
| [6](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/6-prazo-encerrado.html) | Prazo expirado | A |
| [7](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/7-resultado.html) | Resultado, com o próximo passo da `156` | A |
| [8](auditoria-atendimento-da-convocacao-2026-12-23/prototipos/8-acompanhamento.html) | Topo do acompanhamento | A |

Usam a folha real do portal. Medidos a 1280, 375 e 320 px, nenhum rola na horizontal. A 375 × 812, a ação
principal aparece na primeira tela em todos, menos no 2, em que o local e o horário vêm antes dela.

## 9. Decisões que dependem de você

1. **O aviso sai junto com a publicação, sem caixa a marcar?** Recomendo sim, com o número de pessoas dito
   antes de confirmar. Você decidiu assim na agenda (`167`) e decidiu o contrário, desmarcado, no desfecho
   (`156`). Aqui o prazo já está correndo, e esquecer custa a vaga.
2. **O e-mail pode dizer o curso?** Recomendo sim. A relação publicada já traz nome e curso. A lista de
   concorrência fica fora.
3. **Reabre as suas decisões de 11/11 sobre a página sem documento?** Você decidiu mantê-la como estava
   (`154`, D-006 e D-007). A Entrega A depende de revê-las.
4. **A Entrega C entra?** Recomendo sim, depois de A e B.
5. **O que fazer com os documentos de entrega presencial (R6)?** Não tenho recomendação fechada. As saídas
   são tirá-los da configuração, com nova versão do modelo, ou ensinar o GPS a dizer *"entrega
   presencial"*. Vale resolver antes de alguém publicar com esse modelo.
6. **A regularização deve seguir o e-mail que o Edital promete (R5)?** A Entrega B passa a avisar, mas o
   prazo continuaria contando da publicação, e o texto diz que conta do e-mail. É divergência normativa.

## 10. Impacto

### 10.1 Specs a revisar

| Spec | Requisito | Mudança | Entrega |
|---|---|---|---|
| `118`, `121` | FR-3743, FR-3868 | a página sem documento deixa de manter a estrutura antiga | A |
| `154` | FR-6201, D-006, D-007 | orientação e advertência na página sem documento | A |
| `063` | FR-1175 | a frase genérica do acompanhamento | A |
| `156` | FR-6410 a FR-6416 | implementar junto: o próximo passo e o contato | A |
| `156` | FR-6442 | a frase do motivo, sem masculino genérico | A |
| `208` | UX-2900, UX-2905 | a posição não muda; o botão vira link recolhido | A |
| `010` | FR-084 | o aviso da convocação publicada, com texto do sistema, na confirmação | B |
| `066` | D-003, D-007, FR-1255 | texto fixo com prazo e link por pessoa | B |
| `149`, `159` | FR-6802, FR-6803 | a conferência diz quantos serão avisados | B |
| `121` | FR-3883 | a mensagem individual quando nada é pedido pelo GPS | B |

**Regras que não mudam:** de onde o prazo corre, quem registra desfecho, a ocupação, a renúncia e a
imutabilidade do que foi publicado.

### 10.2 Frentes em andamento

| Frente | Encontro | Cuidado |
|---|---|---|
| `211` | mesma leitura de "o que foi pedido"; mexe nos gestos de convocar | A e B depois do merge dela |
| Roadmap documental, 3A (lembrete) | usa a mesma fila e aponta para a mesma página | B antes: lembrar quem não foi avisado inverte a ordem |
| Roadmap, 2C e 3E (prorrogação) | a mensagem de prazo novo | o texto de correção da B já serve |
| Roadmap, 2A | corrige *"Convocação aberta"* depois do vencimento | não duplicar em A |
| `156`, aviso do desfecho | o e-mail do resultado (R9) | continua lá |

O roadmap de hoje dá a convocação por avisada. **Falta a ele o caso por publicação**, que é o dos modelos.

## 11. Encaminhamento no SDD

| Ordem | Spec | Tamanho | Antes de começar |
|---|---|---|---|
| 1 | **Atendimento da convocação no portal** (Entrega A) | pequena, sem migration | decisão 3; merge da `211` |
| 2 | **Aviso da convocação publicada** (Entrega B) | pequena a média | decisões 1 e 2; merge da `211` |
| 3 | **Orientação ao convocar** (Entrega C) | pequena, com migration | decisão 4 |
| — | Entrega presencial e regularização | estudo curto | decisões 5 e 6 |

**A antes de B** porque o e-mail leva à página: enviado antes, levaria ao círculo de R3. Se o próximo certame
real convocar por publicação antes disso, inverta: ser avisado vale mais do que a página boa.

- **Duas specs, e não uma:** a A mexe só na leitura do candidato; a B, num ato da comissão e na norma das
  mensagens. Podem ser aprovadas e revertidas em separado.
- **Numeração:** a `210` e a `211` estão tomadas, e a `212` reservada pela `211`. Confira o próximo número
  livre na hora de criar.
- **Fluxo de cada uma:** `/speckit-specify` com este documento como entrada, `/speckit-clarify` para o que
  restar das decisões, depois plano, tarefas e `/speckit-analyze`.

**Critérios de aceite que eu levaria para as specs:**

- em qualquer cenário aberto, a página diz por que, até quando, o que fazer e o que acontece depois;
- nenhuma página de convocação aberta tem a desistência como único botão;
- nenhuma mensagem manda a uma página que devolve ao Edital sem dizer onde;
- publicada a convocação de N pessoas, N avisos nascem; repetir a confirmação não cria outro;
- a falha de todos os e-mails não muda prazo, publicação nem situação de ninguém.

## 12. Como reproduzir

Os roteiros estão em
[roteiro/](auditoria-atendimento-da-convocacao-2026-12-23/roteiro/): `capturar_hoje.py` (telas de hoje),
`gerar_prototipos.py`, `gerar_emails.py` e `capturar_prototipos.py`. Cada um diz como rodar.

**Estudos anteriores:** [experiência da convocação](estudo-experiencia-da-convocacao-2026-11-05/README.md) ·
[comunicação ao convocado](achado-comunicacao-ao-convocado-2026-11-05.md) ·
[notificações aos candidatos](auditoria-notificacoes-aos-candidatos-2026-10-09.md) ·
[convocação para etapas](registro-convocacao-para-etapas-2026-10-09.md).
