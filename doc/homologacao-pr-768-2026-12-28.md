# Homologação independente do PR #768 — Apoio ao atendimento (specs 235 e 236)

28/12/2026, sobre `460fa5f4d`. Quem avaliou não implementou. Nada do produto foi alterado, e nada foi enviado à branch.

> **Depois deste relatório (29/12/2026).** O PR #768 entrou na `main`. O R-1, da caixa cheia, foi corrigido no #771. O prazo do endereço sem conta, que aqui aparece como 30 dias, passou a 60. O que segue é o registro do dia, sem alteração.

## 0. Segunda rodada: a correção `3360dca76`

28/12/2026, 23h. A sessão que implementou publicou a correção de sete achados. Repeti os roteiros sobre esse código, com o mesmo banco e os mesmos dados. O resto deste relatório descreve `460fa5f4d`.

**Os três impedimentos estão resolvidos. A CI está verde. Recomendo aprovar o merge.**

| Achado | Resultado | Como conferi |
|---|---|---|
| I-1 | **Resolvido** | Portal e Apoio comparados nas 24 convocações do banco: as 16 em aberto dizem o mesmo nos dois, e as 8 com resultado o informam. O documento devolvido aparece no resumo e na resposta, com o motivo ([captura](homologacao-pr-768-2026-12-28/capturas/41-correcao-documento-devolvido-1280.jpg)). A consulta não grava nada |
| I-2 | **Resolvido**, com uma ressalva (R-1) | Correio que recusa, correio fora do ar, limite da rede e código errado: cada um tem a sua explicação e a sua resposta, e nenhum manda olhar o spam ([captura](homologacao-pr-768-2026-12-28/capturas/42-correcao-endereco-barrado-1280.jpg)) |
| I-3 | **Resolvido** | As duas contas de Tadeu levam uma à outra ([captura](homologacao-pr-768-2026-12-28/capturas/43-correcao-outra-conta-375.jpg)). Criei uma segunda conta para quem só tem inscrição na Serra: o Cefor não vê menção nenhuma à primeira |
| M-1 | Resolvido | O endereço recusado aparece na procura, com a causa, e a página diz que o pedido era para acrescentá-lo a uma conta |
| M-2 | Resolvido | "Nadia Quintela", "quintela nadia" e "Nádia Barros" acham Nádia Quintela Barros. Em 40 mil nomes, a comparação sem acento levou 0,15 s |
| M-4 | Resolvido | A linha da mensagem tem a seta ([captura](homologacao-pr-768-2026-12-28/capturas/45-correcao-mensagens-1280.jpg)) |
| B-3 | Resolvido | O código de cancelar na Serra sumiu das mensagens vistas do Cefor |

**Um achado novo, que não impede, e fica para depois do merge:**

**R-1 — A caixa cheia vira "problema no nosso envio".** *Baixa a média.*

- **Passos:** pedir código para um endereço que o servidor recusa com 452, a resposta de caixa cheia. Procurar o endereço.
- **Obtido:** "O código não saiu, por problema no serviço de correio. Não foi erro da pessoa". A resposta sugerida diz "por um problema no nosso envio de e-mails. Peça um novo código" ([captura](homologacao-pr-768-2026-12-28/capturas/44-correcao-caixa-cheia-1280.jpg)).
- **Esperado:** não afirmar de quem é o problema. O registro diz só que o servidor do destinatário adiou o recebimento. Com a caixa cheia, pedir outro código falha de novo.
- **Onde:** `apoio/application/mensagens.py`, `_desfecho`: só a recusa **definitiva** do destinatário conta como recusa do endereço.
- **O que basta:** um texto próprio para a recusa temporária: "o servidor do e-mail informado não recebeu a mensagem agora; pode ser caixa cheia; tente mais tarde ou com outro e-mail".

**O placar das 29 passa a 23 resolvem, 4 em parte (14, 16, 17 e 20) e 2 não (4 e 24)**: as perguntas 1, 5, 18 e 25 agora se resolvem.

**Continuam abertos, e podem ficar para depois:** M-3, M-5, B-1, B-2 e B-4 a B-8. Não os repeti, porque o commit não os menciona.

**Verificação:** cinco páginas em 375, 1280 e 1920 px, sem rolagem horizontal e sem erro no console. Os testes do Apoio e do portal passaram contra PostgreSQL (592, nenhuma falha).
CI da correção ([52429074645](https://github.com/vitofranzosi/processo_seletivo/actions/runs/52429074645)): **verde**, com 31.191 testes aprovados, 29 pulados, 1 falha esperada e nenhuma falha. O PR não tem conflito com a `main`.

## 1. Recomendação da primeira rodada

**Não aprovar o merge ainda. Faltam três correções pequenas, todas no que a tela diz a quem atende (I-1, I-2 e I-3).**

O registro (`235`) está pronto: não encontrei perda de dado, vazamento entre unidades nem ato de candidato prejudicado, mesmo com o registro quebrado de propósito. O problema está na tela (`236`): em três situações
comuns, o resumo ou a resposta sugerida leva a equipe a responder **o contrário do que o GPS sabe**. Uma tela feita para copiar a resposta precisa acertar nisso antes de chegar à equipe.

| | O que impede | O que basta |
|---|---|---|
| **I-1** | A convocada que já entregou tudo aparece como quem "precisa atender até ‹prazo›", e a resposta sugerida repete isso. O portal diz a ela que aguarde | Usar a leitura de pendências que o portal já faz; e, havendo documento devolvido, dizê-lo no resumo e na resposta |
| **I-2** | A quem nunca recebeu o código, porque o correio recusou, porque caiu ou porque a rede passou do limite, a resposta sugerida manda olhar o spam. No caso do limite, a caixa "O que pode ter acontecido" sai vazia | Um texto por causa registrada, na caixa e na resposta |
| **I-3** | Quem entrou com um segundo e-mail aparece com "não começou nenhuma inscrição", embora o mesmo CPF tenha inscrição na unidade. O `EC-3` da `236` promete mostrar as duas contas, e só uma aparece | Uma frase nessa página: "se ela diz que se inscreveu, procure pelo nome ou pelo CPF". Mostrar a outra conta é decisão do usuário (seção 7) |

Corrigidos os três, basta repetir [`achados.py`](homologacao-pr-768-2026-12-28/roteiros/achados.py), blocos A1 a A3. O resto pode ficar para depois do merge.

**Meu placar das 29 perguntas: 19 se resolvem, 8 em parte, 2 não** (o anterior era 24, 3 e 2). Duas das 19 só o Gestor resolve.

## 2. O que foi executado e o que só foi lido

**Executado**, em banco próprio (`ps_homolog_768`), com o papel de *runtime* do PostgreSQL, `DEBUG` desligado e correio falso em 127.0.0.1:

- os atos de 35 endereços fictícios novos, por HTTP contra o servidor, com cookies e CSRF, e 28 cenários de treinamento em duas unidades (Cefor e uma segunda, "Serra"). Só os volumes de escala entraram por SQL;
- falhas 500 de verdade, tirando privilégio do banco, e não por simulação no código;
- consulta com os 11 papéis e sem papel; retenção; banco fora do ar; escala; 10 telas em 5 larguras num Chromium;
- os testes das áreas tocadas, contra PostgreSQL: **9.949 passaram, 3 foram pulados, nenhuma falha**. `ruff check`, `ruff format --check` e `makemigrations --check` limpos.

**Só lido no código**: a renúncia à vaga e o aviso de renúncia sem efeito; a reconciliação de conta com aviso ao e-mail principal (`74422a3f1`, coberta por teste que passou); a mensagem de convocação individual recusada; a página da equipe com acesso
suspenso e com Edital não publicado; o teto de 100 registros por dia.

**Fora do alcance**: nginx, gunicorn, correio real do Ifes e uso por quem atende.

## 3. Achados

Os passos valem sobre os dados criados pelos roteiros `r01` a `r21`. A saída que comprova cada um está em [`saida-achados.txt`](homologacao-pr-768-2026-12-28/roteiros/saida-achados.txt).

### Impedem o merge

**I-1 — O Apoio diz que falta atender quando a pessoa já entregou tudo.** *Alta.*

- **Passos:** entrar no portal como a convocada 01 do SIM12, que enviou os dois documentos, e abrir a convocação. Depois, procurar por ela no Apoio.
- **Esperado:** o mesmo que o portal: "Aguardar a análise da comissão. Você não tem mais documentos para enviar agora" (`FR-13824`, "pelas mesmas regras do portal").
- **Obtido:** no resumo, "Está convocada, e precisa atender até 27/01/2027 às 21h28". Na resposta sugerida, "Há uma convocação para você, e o prazo para atender vai até 27/01/2027".
- **O inverso também falha:** no convocado 02 do SIM26, que tem documento **devolvido**, nem o resumo nem a resposta falam da devolução. O motivo só aparece na lista da inscrição.
- **Onde:** `apoio/application/possibilidades.py:226-231` olha só o vencimento; `apoio/application/resposta.py:43-48` repete. A leitura certa está em `portal/obrigacoes.py`.

| O que a candidata lê | O que a equipe lê sobre ela |
|---|---|
| ![Portal](homologacao-pr-768-2026-12-28/capturas/30-portal-convocada-que-ja-entregou.jpg) | ![Apoio](homologacao-pr-768-2026-12-28/capturas/31-apoio-convocada-que-ja-entregou.jpg) |

**I-2 — A resposta ao endereço sem conta ignora o que está registrado.** *Alta.*

- **Passos:** pedir código (a) para um endereço que o correio recusa com 550; (b) com o correio fora do ar; (c) depois de 30 pedidos na mesma hora, na mesma rede. Procurar cada endereço.
- **Esperado:** texto "montado só com fatos registrados" (`FR-13850`).
- **Obtido:** o mesmo texto nos três: "o GPS envia um código ao e-mail informado (...) olhe também a pasta de spam". Nenhuma mensagem saiu. Em (c), a caixa "O que pode ter acontecido" aparece **em branco**; é o caso do
  polo, que o próprio código cita como motivo do registro. A causa só está na linha do tempo.
- **Onde:** `apoio/application/resposta.py:81` (`do_endereco()` não recebe nada); `apoio/endereco.html:14-19`, sem ramo para o pedido barrado.

![Caixa vazia](homologacao-pr-768-2026-12-28/capturas/32-endereco-barrado-pela-rede.jpg)

**I-3 — A segunda conta da mesma pessoa não aparece, e a página nega a inscrição.** *Média-alta.*

- **Passos:** Tadeu tem inscrição com um e-mail. Entra com outro e informa o mesmo CPF. Ele escreve do segundo e-mail: "fiz a inscrição e ela sumiu".
- **Esperado:** `EC-3`: "a procura mostra as duas".
- **Obtido:** por nome, 1 conta; por CPF, 1; no banco, 2. Pelo segundo e-mail, a página diz "Tem conta no portal, e não começou nenhuma inscrição". Quem atende responde que ele não se inscreveu.
- **Causa:** a decisão 002 (conta sem inscrição só pelo e-mail inteiro) contradiz o `EC-3` nesse caso. **Onde:** `apoio/application/procura.py:174-203` e `pessoa.py:129`.

### Médios: podem vir depois do merge

| # | Achado | Evidência | Onde |
|---|---|---|---|
| M-1 | **O código para acrescentar um e-mail à conta é invisível.** O correio recusou, está no banco, e a procura diz "nada encontrado: o pedido pode não ter chegado ao GPS, ou ter mais de 30 dias". É falso | A4 | `procura.py:235` só lê a finalidade de entrar; `linha.py:117` só lê os e-mails já provados |
| M-2 | **A procura por nome exige acento e ordem exatos.** "Nadia Quintela" e "Nádia Barros" não acham Nádia Quintela Barros. A página sugere "confira a grafia", sem falar de acento nem do e-mail inteiro | A6 | `procura.py:189-196` |
| M-3 | **As mensagens param em 60 sem aviso, e o resumo conta só essas.** Com 82 mensagens e 7 falhas, diz "5 mensagens não saíram". "Ver todos os registros" para em 500, também sem aviso | A5 | `mensagens.py:26,67`; `pessoa.py:112` |
| M-4 | **Não se vê que a linha da mensagem abre.** O endereço, o motivo e as tentativas ficam escondidos, sem a seta que o GPS mostra nos outros blocos recolhíveis. Em I-2, a página manda procurar o motivo ali | [captura](homologacao-pr-768-2026-12-28/capturas/08-endereco-recusado-1280.jpg) | `telas/apoio.css` (`display:grid` no `summary`) |
| M-5 | **Quem é só da comissão não se acha pelo e-mail**, que é o que a pessoa usa para escrever. Pelo nome, sim, quando o vínculo o traz | A6 | `procura.py:323-333` |

### Baixos

| # | Achado | Onde |
|---|---|---|
| B-1 | Com a tabela de registro travada por 12 s, a resposta à pessoa esperou 11 s; a inscrição foi gravada. Não há limite de espera. Só ocorre em manutenção do banco | `tentativas.py:88`, `envios.py:71` |
| B-2 | Três cliques juntos em "Reenviar a confirmação": uma mensagem só, correto, mas dois leem "não se sabe se a mensagem saiu" | `apoio/views.py:170-179` |
| B-3 | O código para cancelar inscrição **noutra unidade** aparece em "Mensagens" como "Código de acesso". A linha do tempo o esconde, como deve. Não diz qual unidade | `mensagens.py:88` × `linha.py:114` |
| B-4 | Um código que **não saiu**, depois de vencido, ganha "Nenhum código digitado até o prazo" | `linha.py:126` |
| B-5 | Na lista vazia, os marcadores ficam à esquerda e o texto no centro ([captura](homologacao-pr-768-2026-12-28/capturas/03-procura-nada-2560.jpg)); o mesmo na página de código não encontrado | `procura.html:26`, `codigo.html:22` |
| B-6 | O resumo soma tudo: "11 tentativas não se concluíram" junta cinco pedidos de código repetidos com a falha do sistema no envio, que é o que importa | `pessoa.py:99` |
| B-7 | A lista de endereços sem conta não diz o que o correio respondeu, como pede a história 1 da `236`. O dado é calculado e não aparece | `procura.html:63` |
| B-8 | O prazo de 30 dias na tela depende da limpeza diária: a consulta não filtra pela idade. Se a rotina parar, o endereço continua visível (lido no código) | `procura.py:234-249` |

## 4. As 29 perguntas

**D** diagnosticar, **O** orientar, **R** resolver ali mesmo. "—" quer dizer que não cabe à equipe resolver. Formei a coluna "Aqui" antes de abrir o comparativo anterior.

| # | Pergunta | D | O | R | Aqui | Anterior | Por que difere |
|---|---|---|---|---|---|---|---|
| 1 | Não recebo o código | sim | em parte | — | **Em parte** | Resolve | I-2. Para quem tem conta, a orientação é ótima, com aviso no topo e telefone |
| 2 | Tento entrar e não consigo | sim | sim | — | Resolve | Resolve | A resposta sugerida não fala do código errado; a página, sim |
| 3 | Digitei o e-mail errado | sim | sim | — | Resolve | Resolve | |
| 4 | Perdi o acesso ao e-mail | sim | não | não | Não | Não | Outra frente |
| 5 | A inscrição não aparece | em parte | em parte | — | **Em parte** | Resolve | I-3. Escrevendo do mesmo e-mail, resolve |
| 6 | Não recebi o comprovante | sim | sim | Gestor | Resolve | Resolve | |
| 7 | Deu erro na inscrição | sim | sim | — | Resolve | Resolve | |
| 8 | Tentei antes do encerramento | sim | sim | — | Resolve | Resolve | |
| 9 | Não consegui anexar | sim | sim | — | Resolve | Resolve | |
| 10 | O documento não aparece | sim | sim | — | Resolve | Resolve | |
| 11 | Substituí: qual valeu? | sim | sim | — | **Resolve** | Em parte | A pergunta é qual foi recebido, e a hora e o tamanho dizem que é o último |
| 12 | Não vejo minha classificação | Gestor | Gestor | — | Resolve, só o Gestor | Resolve | O papel de apoio recebe 403 no percurso, e a página não diz a quem pedir |
| 13 | Classificação errada | Gestor | Gestor | — | Resolve, só o Gestor | Resolve | Idem |
| 14 | Não consigo recorrer | em parte | em parte | — | **Em parte** | Resolve | Diz "não há prazo de recurso aberto", sem dizer se acabou, quando, ou se não cabia. No cancelamento, diz |
| 15 | Não recebi a convocação | sim | sim | — | Resolve | Resolve | |
| 16 | Não há botão de aceitar | em parte | não | — | **Em parte** | Resolve | Nada na página explica que quem registra o aceite é a comissão |
| 17 | O requerimento não avança | em parte | em parte | — | Em parte | Em parte | |
| 18 | Entreguei e sigo com pendência | sim | não | — | **Em parte** | Resolve | I-1 |
| 19 | Minha tarefa não aparece | sim | sim | — | Resolve | Resolve | Pelo nome; pelo e-mail, não acha (M-5) |
| 20 | Sou gestor e não consigo | em parte | em parte | não | Em parte | Em parte | |
| 21 | Erro inesperado | sim | sim | — | Resolve | Resolve | |
| 22 | Vários relatam o mesmo | sim | sim | — | Resolve | Resolve | 22 de 49 códigos falhando geraram o aviso |
| 23 | E-mail de seleção que não fiz | sim | sim | — | Resolve | Resolve | |
| 24 | Nome ou CPF errado | sim | não | não | Não | Não | Outra frente |
| 25 | Tenho duas contas | em parte | em parte | — | **Em parte** | Resolve | I-3: as duas só aparecem se ambas tiverem inscrição na unidade |
| 26 | Cancelei sem querer | sim | sim | — | Resolve | Resolve | |
| 27 | Não recebi o aviso de cancelamento | sim | sim | — | Resolve | Resolve | |
| 28 | Meu e-mail mudou | sim | sim | — | Resolve | Resolve | Se o e-mail **novo** falhou, não aparece (M-1) |
| 29 | O prazo mudou | sim | sim | — | Resolve | Resolve | Pelo histórico público, que não refiz |

Do que veio no e-mail até a página são mesmo dois gestos. A tela também não esconde o que não sabe: "aceita" nunca é dita como entregue.

### Cenários acrescentados

| Cenário | Resultado |
|---|---|
| Rede de polo que passou de 30 pedidos na hora | Registrado; orientação errada (I-2) |
| Convocada que já entregou tudo | Orientação errada (I-1) |
| Segundo e-mail recusado ao acrescentar | Invisível (M-1) |
| Nome sem acento, ou primeiro e último nome | Não acha (M-2) |
| Pessoa com inscrição em duas unidades | Cada unidade vê só a sua; sobra uma linha em Mensagens (B-3) |
| Falha que atinge três pessoas, uma delas de outra unidade | A página conta as outras duas, sem dizer quem são |
| Falha de quem só tem inscrição na outra unidade | "Uma pessoa sem inscrição nesta unidade", como pede a `FR-13832` |
| Falha numa página da gestão | Tem código, e a consulta diz que pode ter sido alguém da equipe |
| Três reenvios simultâneos | Uma mensagem só; texto dúbio (B-2) |

## 5. UI/UX

**O que está bom.** A ordem da página responde na sequência certa: urgência, resumo, acesso, inscrições, mensagens, linha do tempo. A linguagem é a de quem atende. Nada rola na horizontal, de 375 a 2560 px, e não houve erro
de política de conteúdo. O aviso de "não recebe nossos e-mails", com o telefone, é o melhor da tela ([celular](homologacao-pr-768-2026-12-28/capturas/06-pessoa-impedida-375.jpg), [1920](homologacao-pr-768-2026-12-28/capturas/06-pessoa-impedida-1920.jpg)).
A página de erro está pronta ([captura](homologacao-pr-768-2026-12-28/capturas/13-erro-1440.jpg)).

**O que não escala.** Com 12 inscrições, 82 mensagens e cerca de 550 registros, a página tem 8.477 px, e a linha do tempo, onde estão as tentativas, começa em 6.448 px. No celular são 14.028 px. As 11 inscrições em que não
há nada a fazer pesam tanto quanto a única em aberto. A página da equipe tem o mesmo problema: 69 vínculos numa lista só ([captura](homologacao-pr-768-2026-12-28/capturas/10-equipe-1440.jpg)).

**Protótipo**, sobre a página real e com os componentes do GPS ([`proto.py`](homologacao-pr-768-2026-12-28/roteiros/proto.py)): links para as seções; inscrições sem ação recolhidas; dez mensagens e "ver as 82"; seta em cada mensagem; resumo que destaca o ato principal.

| 1440 px | Antes | Proposta |
|---|---|---|
| Altura da página | 8.477 px | 3.640 px |
| Onde começa a linha do tempo | 6.448 px | 1.610 px |

| Antes | Proposta |
|---|---|
| ![Antes](homologacao-pr-768-2026-12-28/capturas/20-pessoa-escala-antes-1440.jpg) | ![Proposta](homologacao-pr-768-2026-12-28/capturas/20-pessoa-escala-proposta-1440.jpg) |

Para o endereço recusado, a proposta de I-2:

| Antes | Proposta |
|---|---|
| ![Antes](homologacao-pr-768-2026-12-28/capturas/21-endereco-recusado-antes-1440.jpg) | ![Proposta](homologacao-pr-768-2026-12-28/capturas/21-endereco-recusado-proposta-1440.jpg) |

Não recomendo abas nem mais filtros: seria construir antes de alguém pedir.

## 6. Revisão técnica

### O registro pode prejudicar um ato legítimo?

**Não o impede.** Repeti a jornada inteira, do pedido de código ao cancelamento, com o registro quebrado de três jeitos:

| Falha provocada | Inscrição, documento e cancelamento | E-mails | O que a pessoa viu |
|---|---|---|---|
| Sem privilégio de inserir | concluídos | saíram | o mesmo |
| Sem privilégio de atualizar | concluídos | saíram; o resultado fica "indeterminado" | o mesmo |
| Tabelas ausentes | concluídos | saíram | o mesmo |
| Tabela travada por 12 s | concluídos | saiu | espera de 11 s (B-1) |

Numa das rodadas o cancelamento falhou. A causa foi o limite de 30 códigos por rede, esgotado pelos meus próprios pedidos; com a rede zerada, passou.

### Conta sem inscrição: código, spec e dossiê

**Os três agora dizem o mesmo, e o `460fa5f4d` está certo.** Executado nas duas unidades: por parte do e-mail ou pelo nome, não aparece; pelo e-mail inteiro, aparece em qualquer unidade. O endereço que nunca entrou aparece por parte dele. Restam três
detalhes no dossiê:

- a conta sem inscrição também se alcança pelo código de referência de uma falha dela;
- "só tem inscrição em outra unidade: nada" tem uma exceção: o código de referência mostra a hora e a página, sem o nome;
- os pedidos de código dos convidados da central de captação também passam a durar 365 dias, e o dossiê não fala deles.

A procura que lista até 20 pessoas não vai à trilha. O dossiê diz isso no texto, mas não o põe entre os pontos que o encarregado deve confirmar. Convém pôr.

### Demais pontos

| Ponto | Resultado |
|---|---|
| Isolamento entre unidades | Confirmado por nome, e-mail, CPF, protocolo, código e endereço direto, que devolve 404 igual ao inexistente. Exceção: B-3 |
| Permissões | Só Gestor e Apoio abrem as páginas; os outros 9 papéis e quem não tem papel recebem 403. O reenvio é só do Gestor. O Apoio não abre ficha, percurso nem lista de inscrições |
| Mascaramento e telefone | CPF sempre mascarado. Telefone só com impedimento e prazo correndo |
| Auditoria | Cada página aberta aparece na Trilha da unidade, sem o endereço e sem repetir em 15 minutos. O reenvio leva o nome do Gestor |
| Retenção | Correta com 29, 31, 200, 364 e 366 dias; o resumo do código sai na primeira limpeza; a trilha não perde nada. Prazo zero, negativo ou inválido impede a aplicação de subir |
| Código e log | Achado com uma busca, com o banco no ar e fora dele. A página de erro sai em menos de 0,3 s sem banco |
| Privacidade do log | Nenhum e-mail nas linhas da aplicação |
| Desempenho | Com 40 mil inscritos, 200 mil pedidos de código e 400 mil eventos: procura de 10 a 290 ms, pior caso 820 ms; página da pessoa de 27 a 141 ms; limpeza de 73 mil registros em 1,5 s |
| Independência do certame | Nenhum app de domínio lê o registro para decidir. O teste que cobra isso passa |

### CI

**Verde.** Execução [52416483503](https://github.com/vitofranzosi/processo_seletivo/actions/runs/52416483503), sobre `460fa5f4d`: `lint`, `compose`, `pdfa` e as três fatias da suíte passaram, com **31.166 testes aprovados, 29 pulados, 1 falha
esperada (*xfail*, que não vem deste PR) e nenhuma falha**. O PR está aberto e sem conflito com a `main`. Nenhum teste cobre I-1, I-2 nem I-3.

## 7. Depois do merge, e o que é decisão do usuário

**Vale fazer logo:** M-1, M-2 e M-4, que são pequenos e mudam o dia a dia; depois M-3, M-5 e os baixos. O recolhimento das inscrições pode esperar alguém com muitas.

**Três decisões:**

1. **A outra conta do mesmo CPF (I-3).** Mostrá-la resolve as perguntas 5 e 25, e revê a decisão 002: a equipe veria uma conta sem inscrição sem ter digitado o e-mail dela. Recomendo mostrar só quando o CPF coincide com o de alguém da unidade.
2. **As perguntas 12 e 13 para o papel de apoio.** Hoje só o Gestor as responde. Basta a página dizer a quem encaminhar; abrir o percurso ao apoio seria ampliar o papel.
3. **A procura sem trilha**, para o encarregado confirmar.

### As pendências: custo e valor

| Pendência | Valor | Custo | Recomendação |
|---|---|---|---|
| **Instante do rascunho do Requerimento de Matrícula** | Médio. Resolve a pergunta 17: "gravou pela última vez em X, e falta Y" | Baixo: uma coluna com a última gravação e uma frase. O que falta já se calcula | **Fazer**, só o instante. A evolução campo a campo não: guarda mais dado pessoal e não responde a pergunta nenhuma |
| **Recusas na gestão** | Baixo a médio. A pessoa da equipe lê o motivo na hora e tem a quem perguntar | Alto: são 174 pontos nas telas da gestão que tratam a recusa, cada um a seu modo | **Não registrar em tabela.** Se a dúvida se repetir, mostrar o código de referência na página de acesso negado e gravar a recusa só no log |

**Arquivos substituídos, sem guardar todas as versões:**

| Alternativa | O que prova | Custo e risco |
|---|---|---|
| **A. O que já existe**: hora, tamanho e resumo de cada arquivo na trilha | Se a pessoa reenviar o arquivo antigo, o resumo confirma se foi aquele | Nenhum. Falta só mostrar o começo do resumo na linha do tempo |
| B. Recibo ao candidato em cada anexo, com o resumo | O mesmo, na mão dela | Mais uma mensagem ou tela; pouco uso |
| C. Guardar só a versão anterior até o envio, e apagar | Recupera a troca feita por engano | Armazenamento, prazo próprio e mais um documento pessoal guardado |

Recomendo a **A**. A pergunta real é "qual valeu", e ela já tem resposta.

## 8. Como repetir

Os [roteiros](homologacao-pr-768-2026-12-28/roteiros/) usam `ambiente.sh`, com `RAIZ` (a worktree) e `PASTA` (uma pasta temporária). A ordem: preparar o banco, `setup.py`, carregar os cenários de treinamento nas duas unidades, subir `correio.py`
na porta 8768 e o servidor na 8770, e rodar `r01` a `r21`, `serra.py` e `achados.py`. O `r11`, o `r14` e o `r18` tiram privilégios do banco de propósito e os devolvem no fim: **só num banco descartável**.
