# Estudo — a carta da convocação

> **Revisto em 27/12/2026, à noite**, depois que o usuário mandou três imagens de cartas da NYU e de Princeton. Mudaram a forma
> recomendada do e-mail (agora uma carta assinada), a recomendação sobre o nome e a da assinatura.

**Data:** 27/12/2026 · **Base:** `main` em `5cd059ce` · **Estado:** aprovado pelo usuário em 27/12/2026: a carta
assinada no e-mail, com o primeiro nome; o painel verde no portal; a assinatura de quem assina a publicação; o lema no rodapé; e nenhuma área de
modelos. Virou a spec [`231`](../specs/231-carta-da-convocacao/spec.md). O texto abaixo é o da proposta, como foi avaliado.

**Protótipos:** [prototipos.html](estudo-carta-da-convocacao-2026-12-27/prototipos.html), abre no navegador: e-mail, portal e gestão, com a versão
de hoje ao lado. Os e-mails saíram do compositor real do GPS (`shared/correio.py`), e o portal usa a folha real.

## 1. Resumo

**Recomendo evoluir o e-mail que já sai e o alto da página da convocação, com texto do próprio GPS, e não criar uma área de modelos agora.**

- **Não falta infraestrutura.** O GPS já tem moldura institucional, fila com proteção contra envio duplicado, releitura antes de cada
  envio, próximo passo, prazo e uma tela de "Modelos de aviso". Falta tom: hoje o e-mail da convocação tem por título o próprio assunto,
  *"Ifes · Convocação no Edital 57/2026: prazo até 19/01"*.
- **Um e-mail novo seria redundante.** Quem é convocado já pode receber o aviso da convocação, o lembrete, o aviso de pendência, o
  comprovante e o aviso do resultado.
- **A celebração depende da espécie da chamada**, que o GPS já grava. Primeira chamada e chamada seguinte celebram. A chamada para
  regularizar e a convocação corrigida continuam sóbrias.
- **O MVP não pede migration, permissão nem pergunta nova no Edital.**

**Dois achados no que existe hoje**, independentes da proposta:

1. **O e-mail da convocação publicada passa da largura do celular.** O endereço da publicação oficial leva um identificador longo que não
   quebra: medi 525 px de largura numa tela de 375.
2. **A comissão convoca sem ver o e-mail que sai.** Na convocação por publicação, a conferência só diz quantas pessoas serão avisadas. A
   prévia do texto existe apenas para o Edital que convoca por mensagem individual, e os seis modelos do GPS convocam por publicação.

## 2. O que já existe

| O que você pediu | Hoje | Onde |
|---|---|---|
| Identidade visual e cabeçalho | Existe, em texto e sem imagem, por decisão | `shared/correio.py`, `templates/correio/` |
| Assinatura | Existe: a unidade do Edital assina | `unidades/application/identificacao.py` |
| Modelos reutilizáveis e variáveis | Existem, por unidade, com 12 variáveis, para os avisos que a comissão escreve | "Modelos de aviso" (`066`) |
| Texto da convocação | É do sistema, em duas mensagens (abaixo) | `avisos/domain/convocacao.py`; `convocacao/mensagem/*` |
| Prazo, documentos e procedimento | Já entram no e-mail e na página, da mesma fonte | `convocacao/domain/forma_de_atender.py`, `o_que_fazer.py` |
| Prévia | Só em texto, e falta na convocação por publicação | conferência da convocação |
| Envio de teste | Só o do correio, no Diagnóstico do ambiente | `224` |
| Página da convocação | Existe: título, prazo, próximo passo, "onde você está" | `portal/convocacao.html` |

**São duas mensagens, e a proposta precisa alcançar as duas.** No Edital que convoca **por publicação**, o ato é a publicação e o e-mail é
um aviso, que sai da fila. No que convoca **por mensagem individual**, o e-mail **é** a convocação, e o prazo corre dele.

### Disparo indevido, duplicado ou antecipado

O que já protege continua igual, porque a proposta não cria envio:

| Risco | Proteção que existe |
|---|---|
| Antecipado | O aviso nasce junto com a publicação, e não antes; quem confirma vê quantas pessoas recebem |
| Duplicado | Um primeiro aviso por convocação, uma mensagem por inscrição em cada publicação; envio de resultado incerto não se repete sozinho |
| Indevido | Antes de cada tentativa o GPS relê: convocação corrigida, com resultado, com renúncia, vencida ou Edital cancelado não recebem |

O risco que **aumenta** é outro: num e-mail festivo, o erro custa mais. A imprensa registra casos de universidades que felicitaram
quem não tinha sido admitido, como a [Georgia State, com 1.500 candidatos, em 2024](https://www.npr.org/2024/05/16/1251645111/georgia-state-university-acceptance-emails-mistake),
e a [UNC-Chapel Hill, com cerca de 2.700](https://alumni.unc.edu/news/some-2700-applicants-notified-of-carolina-acceptance-in-error).
Por isso a prévia na conferência entra no MVP.

## 3. O tom e as palavras

**As referências.** São três imagens publicadas em rede social: o e-mail e o portal da NYU e o e-mail de Princeton. Servem de referência de
**forma**. Não confirmei que sejam autênticas, e a assinatura da mesma pessoa difere entre as duas da NYU.

| O que elas trazem | Na carta do GPS |
|---|---|
| Saudação pelo nome | Primeiro nome, sem "prezado", que supõe o gênero |
| "Parabéns" logo na abertura | Título da carta |
| Um parágrafo sobre a instituição | Uma frase que vale para estudante, bolsista e professor |
| O próximo passo, com data | Num quadro, e não no meio do texto: aqui a pessoa pode perder a vaga se não vir o prazo |
| Parabéns de novo, na despedida | *"Mais uma vez, parabéns."* |
| Assinatura de uma pessoa, com o cargo | Quem já assina a publicação dos convocados |
| Pouco enfeite: uma faixa com a marca e o texto | Faixa verde com o nome do Ifes, em texto |

**A assinatura já existe no GPS.** Ao convocar, a comissão escolhe a autoridade que assina a publicação, e o nome e o cargo ficam gravados nela.
A carta usa os mesmos: nada a configurar. Na publicação feita fora do GPS, que não tem essa escolha, assina a unidade.

**O que não trazer:** a oferta de admissão e o "você agora faz parte", porque a convocação abre uma etapa e não encerra a seleção; o elogio ao
desempenho, que não vale para sorteio; e a imagem da assinatura à mão, que o leitor de e-mail costuma bloquear e que faria a carta parecer o ato.

| Momento | O que o GPS sabe | O que a comunicação faz |
|---|---|---|
| Classificação | A posição na ordem | Informa. Não celebra |
| **Convocação** | A pessoa foi chamada para uma vaga | **Celebra o chamado** e diz o próximo passo |
| Resultado da convocação | A comissão aceitou, ou não | Informa. A página já diz que não é matrícula, bolsa nem contrato |
| Matrícula, bolsa ou contrato | Nada: acontece fora do GPS | Nunca afirma |

**Não usar:** "aprovado", "matriculado", "contratado", "a vaga é sua", "bem-vindo ao Ifes". Proponho que o teste de vocabulário que já existe passe
a recusá-las na carta.

**Um cuidado com "conquista".** Três dos seis modelos do GPS são por sorteio, e ali não houve disputa por mérito. A carta celebra o momento
(*"Você se inscreveu, acompanhou a seleção e chegou até aqui."*), o que vale para sorteio, títulos ou entrevista.

| Chamada | Título | Abertura |
|---|---|---|
| Primeira | Parabéns! | É com alegria que o Ifes chama você para uma vaga do Edital 57/2026 |
| Seguinte | Chegou a sua vez! | Uma vaga ficou livre no Edital 57/2026, e o Ifes tem a alegria de chamar você para ela |
| Para regularizar | *como hoje* | A pessoa teve resultado indeferido: "parabéns" se leria como aprovação |
| Corrigida | *como hoje* | Precisa dizer o que deixou de valer |

**Estudante, bolsista e professor substituto recebem a mesma carta.** O GPS não registra o tipo da seleção, e não proponho criar esse
campo. O nome da vaga fica numa linha própria, e nenhuma frase fala em curso. "Matrícula" só aparece quando o Edital pede o Requerimento.

**Isto revê uma escolha de 23/12.** O estudo do próximo passo recusou *"Você foi convocado! Parabéns!"* por supor o gênero e soar como
aprovação na chamada para regularizar. As duas razões deixam de valer: a frase é neutra, e a chamada para regularizar fica de fora.

## 4. Alternativas

| | O que é | A favor | Contra |
|---|---|---|---|
| **A. Carta do sistema** | O texto do GPS muda conforme a chamada, no e-mail e no portal, com prévia na conferência | Nada a configurar; vale para todo Edital; sem migration | A unidade não põe a sua voz |
| **B. A + palavra da unidade** | Um parágrafo opcional da unidade dentro da carta, em "Modelos de aviso" | Voz local sem tocar em prazo nem instrução | Texto que serve a um curso pode sair para um professor; pede migration |
| **C. Área de modelos completa** | Cabeçalho, blocos, variáveis, assinatura e escolha por Edital | Liberdade total | Refaz o que existe; permite apagar prazo ou prometer vaga; mais uma decisão por Edital |

**Recomendo A, e B só se as unidades pedirem.** C troca uma garantia por uma liberdade: hoje prazo, local e documentos saem do ato, e por isso
não contradizem o Edital.

**Se B vier, a escolha não deve morar no Edital.** O conteúdo do Edital é norma publicada: mudar uma frase de boas-vindas exigiria Retificação.
O lugar é a unidade, com um texto só, que vale para as próximas convocações.

## 5. Os protótipos

**E-mail.** O protótipo traz duas formas. **Recomendo a carta assinada:** saudação, "Parabéns!", a vaga, uma frase sobre o Ifes, o próximo passo com o
prazo, a ressalva de que ainda não é o resultado, a despedida e quem assina. O painel, da primeira rodada, tem faixa alta e a linha das etapas, e lembra
mais um aviso de sistema. Nenhuma das duas usa imagem, fonte externa ou script, e o assunto não muda.

![E-mail](estudo-carta-da-convocacao-2026-12-27/capturas/email.png)

**Portal.** Aqui recomendo o painel verde: o e-mail é lido como carta, e a página é onde cabe a apresentação especial que você pediu. A carta
assinada também está no protótipo. O alto da página muda, com o caminho da marca do GPS e o primeiro nome. Prazo, próximo passo e "onde você está" continuam na
mesma ordem. A carta só aparece enquanto há convocação aberta: depois que a pessoa atende, vence o prazo ou sai o resultado, volta o título de hoje.

![Portal](estudo-carta-da-convocacao-2026-12-27/capturas/portal.png)

**Gestão.** No MVP, só a prévia do e-mail na conferência. A tela "A palavra da unidade" está no protótipo para avaliar a alternativa B, com prévia
nas duas larguras, envio de teste e alerta para palavra que promete demais.

**O que a carta custa:** ela é mais longa que o e-mail de hoje. Em tela de 375 × 812, o prazo cabe na primeira tela (647 px do topo; no painel, 770), e
o botão fica logo abaixo dela.

## 6. Impactos

**Técnicos**

- **Aviso (por publicação):** o texto continua gravado como saiu, e o HTML é composto dele no envio. Muda o texto e entra um modelo de HTML para
  a carta. O aviso que já estiver na fila sai na forma antiga.
- **Assinatura:** o aviso já recebe a publicação que convoca, com o nome e o cargo. O texto grava os dois, como o resto.
- **Mensagem individual:** mudam os dois arquivos da mensagem inicial. O GPS já grava a versão do modelo em cada envio.
- **Portal:** o cabeçalho da convocação aberta e a folha de estilo. A animação do caminho respeita quem pede menos movimento.
- **Alternativa B:** exigiria gravar em cada mensagem individual o texto da unidade que saiu, porque a versão do modelo deixaria de bastar.

**Operacionais**

- Nenhum passo a mais para convocar, e a comissão passa a ver o e-mail antes.
- Antes de usar, testar em Gmail, Outlook e no celular, em modo claro e escuro. **Não testei em cliente real:** conferi só no Chromium.

**Regras de negócio**

- Prazo, vagas, desfechos, publicação oficial, destinatários e a lista de situações em que o GPS envia mensagem não mudam.
- A spec nova reveria os requisitos de texto da `121` (mensagem individual) e da `214` (aviso e título da página).

## 7. Escopo

**MVP**

1. A carta no e-mail, nas duas mensagens, para primeira chamada e chamada seguinte.
2. O alto da página da convocação, com o primeiro nome, em painel verde.
3. A prévia do e-mail na conferência, também na convocação por publicação.
4. A correção da largura no celular. É pequena e pode sair antes, sozinha.

**Depois, se o uso pedir:** a palavra da unidade (B); um momento próprio quando a comissão registrar o aceite; o destaque em "Minhas inscrições".

**Não recomendo:** carta em PDF, que se passaria por documento oficial; imagem de fundo ou logomarca no e-mail; confete; imagem de
assinatura à mão.

## 8. O que preciso que você decida

| # | Decisão | Minha recomendação |
|---|---|---|
| 1 | A forma: carta assinada no e-mail e painel verde no portal, com "Parabéns" só na primeira chamada e na seguinte | Aprovar |
| 2 | O primeiro nome **no e-mail**. Você decidiu em 05/11 que ele não entra | **Mudei: incluir, só o primeiro nome.** Sem ele não há carta, e os avisos que a comissão escreve já podem levar o nome. O custo é o que você pesou então: é dado pessoal, e vai junto se a mensagem for encaminhada |
| 3 | *"O caminho até a sua vaga."* no rodapé do e-mail | Incluir: fala do caminho, e a ressalva sobre o resultado vem antes |
| 4 | A autoridade que assina a publicação passa a assinar também a carta | Sim, depois de combinar com quem assina |
| 5 | Ficar em A, sem área de modelos | Sim |
| 6 | Corrigir a largura no celular já, fora desta proposta | Sim |
