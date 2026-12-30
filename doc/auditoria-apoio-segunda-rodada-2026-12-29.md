# Apoio ao atendimento: segunda rodada — 29/12/2026

> **Depois deste relatório (29/12/2026).** Os três erros da seção 2, e outros cinco, foram corrigidos no PR 790. A proposta da seção 6 evoluiu, e virou a spec `247`: veja a [proposta](proposta-situacao-no-apoio-2026-12-29.md). O que segue é o registro da auditoria.

Sobre a `main` em `90a6010d7`. A primeira rodada perguntou se a informação existia. Esta pergunta se um servidor recém-chegado **resolve o problema de quem liga**. Nada no produto foi alterado.

| Anexo | O que traz |
|---|---|
| [Matriz](auditoria-apoio-segunda-rodada-2026-12-29/matriz.md) | As 50 ligações, uma a uma: resultado, gestos, risco e o que faltou |
| [Protótipo](auditoria-apoio-segunda-rodada-2026-12-29/prototipo/index.html) | Doze pessoas, na tela de hoje, na proposta e lado a lado |
| [Ligações](auditoria-apoio-segunda-rodada-2026-12-29/ligacoes/) | As respostas inteiras dos atendentes, e as leituras do protótipo |
| [Capturas](auditoria-apoio-segunda-rodada-2026-12-29/capturas/) e [roteiros](auditoria-apoio-segunda-rodada-2026-12-29/roteiros/) | Telas em 1366 × 768, e como repetir |

## 1. A resposta

**Ainda não. O Apoio resolve bem quem não consegue entrar, e mal quem quer saber em que pé está.**

De 50 ligações, 18 (**36%**) se resolveram por inteiro na tela. Outras 10 se resolveram saindo dela, para procurar a pessoa numa tabela da página pública do Edital.

| Assunto | Ligações | Resolve no Apoio |
|---|---|---|
| Acesso e cadastro | 9 | **7** |
| Inscrição | 11 | 5 |
| Avaliação, classificação e recursos | 11 | **1** |
| Convocação e formalização | 14 | 3 |
| Comunicações, mudanças e terceiros | 5 | 2 |

**A causa é uma só, e tem conserto barato.** O portal já calcula, para cada inscrição, a situação, o porquê, o que fazer e o prazo. A pessoa lê "Aguardando chamada: 5º lugar no resultado definitivo". Quem a atende lê "Não há prazo de recurso aberto". O
Apoio diz o que a pessoa **pode fazer**, e não **onde ela está**. Por isso o atendente vira investigador.

Quatro exemplos, cada um lido na mesma hora, sobre a mesma inscrição:

| O que a pessoa lê no portal | O que o atendente lê no Apoio |
|---|---|
| **Falta um passo seu**: Verificação da autodeclaração, até 05/01. Quem não participa sai da reserva de vagas | Não há prazo de recurso aberto |
| **Renúncia à vaga confirmada** | A convocação já tem resultado registrado: **aceite** |
| **Indeferido na convocação**, com o motivo escrito pela comissão | Resultado registrado: indeferimento. Documentos: enviado, à espera de conferência |
| **3º lugar no preliminar**; recurso admitido, à espera de julgamento | Pode recorrer até 03/01 |

## 2. Três erros da tela de hoje

Não são lacunas. Nestes casos a tela leva a uma resposta errada.

**F-1 — Quem renunciou aparece com a vaga aceita.** A pessoa teve o aceite registrado e depois renunciou pelo portal, com código. O cartão diz só "aceite", e o resumo não fala da renúncia: ela está na linha do tempo, fora da primeira tela. O atendente anotou: "quase
respondi que estava tudo certo". Causa: `possibilidades.py:253` pergunta pelo resultado da convocação antes de perguntar pela renúncia.

![Hoje e a proposta](auditoria-apoio-segunda-rodada-2026-12-29/capturas/cecilia-c16-lado.png)

**F-2 — Com várias inscrições, o resumo pode esconder a convocação.** Ele traz só os dois prazos que vencem antes, sem dizer de qual Edital. Com dois prazos de recurso abertos, a candidata do teste ficou com duas frases idênticas sobre recurso e **nenhuma sobre a convocação**, que
ela ainda precisava atender. Causa: `pessoa.py:101`.

**F-3 — Depois do resultado, a tela continua como se a convocação estivesse aberta.** Na convocação indeferida, os documentos seguem "à espera de conferência", e logo acima há um "Pode recorrer até 03/01", que é da classificação. O atendente quase orientou recurso contra a coisa
errada. A resposta sugerida, nesse caso, nem cita a convocação.

## 3. O que evoluiu desde a primeira rodada

| | Antes (28/12) | Hoje |
|---|---|---|
| Procurar por e-mail, em todos os Editais | Não existia | Dois gestos |
| "Não recebi o código" | Sem resposta depois de um dia | Resolve, com a causa registrada |
| Tentativa recusada e erro do sistema | Sem rastro | Resolve, com o código de referência |
| E-mails enviados | Cinco tipos sem registro | Todos registrados; aceita, recusada, não saiu ou não se sabe |
| Quem perdeu o e-mail | Sem saída | Recuperação de acesso, com duas pessoas |
| Situação na seleção | Só o Gestor, noutra tela | **Igual: continua fora do Apoio** |

As 29 perguntas daquela rodada tiveram 24 resolvidas na conta de quem fez, e 23 na homologação independente. O número de agora é menor por dois motivos. A lista tem mais avaliação e convocação, o que a primeira quase não cobria. E a régua é outra: quem respondeu não conhecia o sistema.

**O que foi previsto e ficou de fora.** A [`236`](../specs/236-apoio-ao-atendimento/spec.md) pediu "o que a pessoa pode fazer agora, pelas mesmas regras do portal", e isso foi entregue. Ela não pediu a situação. A linha do tempo, por decisão, só tem os atos da pessoa. O percurso
na seleção, que explica a posição, é só do Gestor.

**O que as entregas recentes criaram de dúvida nova:** renúncia pelo portal (`208`), vaga confirmada e os passos seguintes (`241`), entrega pessoal com local e horário (`217`) e etapa só de quem está na reserva (`171`). Nenhuma delas chegou por inteiro ao Apoio.

## 4. As dificuldades de quem atendeu

1. **Não há situação.** Posição, recurso em análise, etapa pendente, retificação: ou se deduz pela ausência, ou se busca fora.
2. **Curso e modalidade não aparecem em lugar nenhum.** Três ligações pararam nisso.
3. **Ninguém diz a quem encaminhar.** Em nenhuma das ligações encaminhadas a tela indicou o destino. O e-mail do Edital existe, desde a `238`.
4. **"Aceite", "indeferimento" e "aceita pelo servidor" se confundem.** Nada explica que vaga confirmada não é matrícula feita.
5. **O portal sabe o local e o horário da entrega, e deixa recomeçar uma inscrição cancelada.** O Apoio não diz nem uma coisa nem outra. O acolhimento presencial de uma convocação só aparece dentro do texto do e-mail.
6. **A resposta sugerida quase sempre fala de protocolo e comprovante**, qualquer que seja a pergunta.

O que os dois elogiaram, e que a proposta preserva: o aviso vermelho de quem não recebe e-mail, com o prazo e o telefone; o "O que pode ter acontecido" do endereço sem conta; o aviso de outra conta com o mesmo CPF; a página do código de erro; e a franqueza sobre o que o GPS não sabe.

## 5. A tela

Em 1366 × 768, o cartão da inscrição começa entre 598 e 846 px. **A resposta fica no rodapé da primeira tela ou abaixo dela**; em cima ficam o resumo e o acesso ao portal, que a maioria das ligações não discute.

| Critério | Avaliação |
|---|---|
| Achar a pessoa | Bom: dois gestos. Falha com o e-mail digitado errado por quem liga (só o primeiro nome achou) |
| Homônimos | Bom: e-mail, CPF mascarado e inscrições na lista |
| Hierarquia | Fraca: o que decide a ligação pesa o mesmo que "não pode cancelar a inscrição" |
| Várias inscrições | Fraca: sem ordem nem contagem de onde é preciso agir. Com 12 inscrições, a página tem 8.114 px |
| Repetição | Pedidos de código repetidos ocupam o resumo e a linha do tempo, e escondem o que importa |
| Vocabulário | "Trilha", "período guardado", "identificador, para o setor de correio", "interrompida antes de sair" não foram entendidos |
| Sinais | "–" ao lado de "nada depende dela agora" foi lido como problema |

## 6. A proposta: a situação primeiro

![Marina, seis inscrições](auditoria-apoio-segunda-rodada-2026-12-29/capturas/marina-lado.png)

- **Um título por inscrição, com a situação que o portal já calcula**, e uma etiqueta: *com a pessoa*, *com a comissão* ou *nada pendente*.
- **O que a pessoa faz agora, o prazo e o que vem depois.** Com curso, modalidade, documentos pelo nome e local de entrega.
- **"O que dizer"**: um texto fixo por situação, para ler ao telefone ou copiar. E **"Não afirme"**, que segura a promessa indevida: "que a vaga está garantida", "que a matrícula foi efetivada".
- **A quem encaminhar**: o contato daquele Edital, em todo cartão.
- **Com várias inscrições**, primeiro as que dependem da pessoa, por prazo: "6 inscrições: 2 dependem da pessoa agora".
- **História com os atos da instituição**: publicado, convocada, conferido, resultado registrado. Acessos e tentativas ficam recolhidos.

**Não precisa de IA nem de dado novo.** O protótipo foi gerado por uma função só: cada texto sai das quatro coisas que o portal já calcula. Ler a situação custou de 19 a 73 consultas ao banco por inscrição, o que pede cuidado com quem tem muitas.

É o caso que você imaginou, "mandei meus documentos e estou com medo de perder a vaga", com dados fictícios:

![Alice](auditoria-apoio-segunda-rodada-2026-12-29/capturas/alice-c12.png)

### O teste do protótipo

Dezesseis das ligações, com as mesmas pessoas, foram lidas no protótipo por um agente que não participou dele nem sabia o que mudou. A [primeira leitura](auditoria-apoio-segunda-rodada-2026-12-29/ligacoes/leitura-do-prototipo.md) apontou defeitos, corrigi, e
outro agente, novo, releu dez delas: as que não tinham se resolvido e as que eu mais mudei ([segunda leitura](auditoria-apoio-segunda-rodada-2026-12-29/ligacoes/leitura-do-prototipo-corrigido.md)).

| As mesmas 16 perguntas | Tela de hoje | Proposta |
|---|---|---|
| Resolve | 2 | **10** |
| Resolve só fora do Apoio | 2 | 0 |
| Em parte | 9 | 6 |
| Encaminha ou não consegue | 3 | 0 |

A comparação é indicativa: na tela de hoje a nota é minha, e na proposta é de quem leu. As seis em parte ensinam o que falta:

- **Três não dependem da tela**: "fui aprovada?", a data da resposta ao recurso e se cabe contestar o indeferimento. O GPS não sabe, ou só o Edital diz.
- **Três dependem, e entraram nas recomendações**: qual arquivo está valendo, o compromisso presencial da convocação e o que mudou desde a última vez, que a história responde em parte.

O que a leitura ainda critica, e fica para a revisão dos textos: frases de sistema ("corrigir Diploma de graduação"), o tom do indeferimento, e "Recurso até 03/01" ao lado de "nada pendente".

## 7. Segurança e privacidade

| Ponto | Resultado |
|---|---|
| Quem abre | Só Gestor e Apoio. Os outros nove papéis, e quem não tem papel, recebem 403 |
| Outra unidade | Não se acha por nome, e-mail, CPF nem protocolo, e o endereço direto responde 404 |
| O que o Apoio não alcança | Ficha da inscrição, lista de inscrições, trilha e reenvio: 403 |
| Rastro | Cada página aberta vai à trilha |
| Segredos | Nenhum código, link privilegiado ou CPF completo em tela |

Três riscos, e os três são de uso:

- **Não há orientação para confirmar quem está ao telefone.** O atendente recusou os dados à mãe de um candidato por bom senso, e ficou em dúvida sobre quanto do e-mail podia ditar.
- **A página do código de erro mostra o nome da pessoa.** É necessário, mas quem liga com o código pode não ser ela.
- **A modalidade é dado sensível** (raça ou deficiência), e a proposta passa a mostrá-la. O motivo de uma verificação de autodeclaração ou de laudo **não** deve aparecer: basta o efeito, "continua só na ampla concorrência".

Limites que estão certos e devem ficar: o Apoio não altera nada, não abre documento, não vê nota nem parecer, e não vê outra unidade.

## 8. Recomendações

Tamanho relativo: **P** pequeno, **M** médio.

| # | O que | Onde mexe | Tam. | Risco |
|---|---|---|---|---|
| **P0-1** | Dizer a renúncia no cartão e no resumo, à frente do aceite (F-1) | Leitura do Apoio | P | baixo |
| **P0-2** | No resumo, dizer o Edital de cada prazo e nunca deixar a convocação de fora (F-2) | Leitura do Apoio | P | baixo |
| **P0-3** | Convocação com resultado: tirar "à espera de conferência", e dizer de qual resultado é o recurso (F-3) | Leitura do Apoio | P | baixo |
| **P1-1** | **A situação do portal no cartão** (rótulo, porquê, o que fazer, prazo) | Backend: tirar a leitura de dentro da página do portal, para os dois usarem a mesma. Sem tabela nova | M | médio: toca a página mais lida do portal |
| **P1-2** | Curso, modalidade, os documentos que constam da inscrição, local e horário de entrega, compromisso presencial, horário marcado e "o Edital foi retificado" | Leitura do Apoio | M | baixo; modalidade, ver D-2 |
| **P1-3** | "O que dizer", "Não afirme" e a quem encaminhar, no lugar da resposta sugerida | Interface e textos | M | médio: os textos precisam de revisão do Cefor |
| **P1-4** | Ordenar por quem precisa agir e por prazo, e pôr a situação acima do acesso ao portal | Só interface | P | baixo |
| **P1-5** | Inscrição cancelada: dizer que dá para recomeçar enquanto há prazo | Leitura do Apoio | P | baixo |
| **P1-6** | Uma linha sobre como confirmar quem liga | Só interface, depois da D-1 | P | baixo |
| **P2-1** | História com os atos da instituição | Backend, só leitura do que já está gravado | M | baixo |
| **P2-2** | Juntar pedidos de código repetidos, e recolher acessos e tentativas | Só interface | P | baixo |
| **P2-3** | Dizer quando terminou o prazo de recurso que já fechou | Leitura do Apoio | P | baixo |
| **P2-4** | E-mail sem resultado: sugerir o parecido (*gmial* e *gmail*) | Busca | P | baixo |
| **P3-1** | Trocar as palavras que ninguém entendeu, e tirar identificador e tamanho em bytes da primeira vista | Só interface | P | baixo |

Nenhuma cria tabela, dado pessoal ou permissão nova.

**O que descartei:** responder por IA (as situações são contadas, e o texto fixo cobre); entrar como a pessoa; chamados, com fila e responsável; abas e mais filtros; busca por CPF parcial, que abriria a lista a quem tenta números; dizer se "vai ser chamado" ou quantas vagas restam,
porque é promessa que o GPS não pode fazer; e "novo desde o último acesso", porque entrar no portal não prova o que a pessoa leu.

## 9. Como eu seguiria

1. **Os três P0 já, num PR pequeno.** São erros da tela que está na `main`.
2. **P1-1 a P1-6 numa spec só**, antes da produção. É a mudança que tira o atendente do papel de investigador.
3. **Testar com duas pessoas do Cefor** as mesmas ligações, antes de abrir para candidatos.
4. P2 e P3 depois do uso real.

**Preciso de você em três decisões:**

| # | Decisão | O que eu faria |
|---|---|---|
| **D-1** | Como confirmar quem está ao telefone | E-mail cadastrado e os seis números do CPF que a tela mostra. A pessoa diz, e o atendente confere, sem ler nada em voz alta. A regra é da instituição |
| **D-2** | O Apoio pode ver a modalidade? | Sim: sem ela não se explica a etapa da reserva de vagas. O motivo da verificação continua fora |
| **D-3** | O Apoio pode ler o motivo que a comissão escreveu no indeferimento? | Sim: a pessoa já o lê no portal, e o Apoio já mostra o motivo do documento devolvido |

## 10. Limites

- **Quem atendeu foram agentes de IA**, sem acesso a código nem banco. Mostram onde a tela falha, e não quanto tempo uma pessoa leva. A nota final de cada ligação é minha, e fui eu quem implementou o Apoio: a matriz traz o motivo de cada uma, para conferência.
- Os cenários gravam vários atos no mesmo minuto e têm um curso por Edital. Alguns estados foram montados direto no banco descartável: o prazo vencido e a candidata com seis inscrições.
- Três dificuldades relatadas vieram do cenário, e estão descontadas no fim da [matriz](auditoria-apoio-segunda-rodada-2026-12-29/matriz.md).
- Não repeti a página de alguém da equipe, o leitor de tela nem o correio real.
- Não tentei formular os textos definitivos de "O que dizer": os do protótipo são ponto de partida.
