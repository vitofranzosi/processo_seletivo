# Validação guiada local: CPF coincidente

Este roteiro é o aceite manual da feature `182`. Ele acontece somente no ambiente local, com
dados sintéticos, depois da verificação automatizada e antes de qualquer publicação em produção.

> **Atualizado pela `193` (FR-9572, 16/12/2026).** A preparação da seção 2 não se repete: desde a
> `193` não há regra a marcar nem Eventos de evidência e de revisão a criar — o Cronograma precisa
> só do período de inscrições e da primeira Etapa que gere vantagem, e o comando
> `preparar_validacao_cpf_coincidente` já monta assim. O envio do documento vai até o fim das
> inscrições, a decisão vale na confirmação e não há prazo nem canal de revisão. Os resultados
> registrados abaixo são do aceite da `182`, feito sob a regra antiga, e ficam como foram.

## 1. Ambiente e critério de parada

Serviços usados:

- portal do candidato: <http://localhost:8000/selecoes/>;
- gestão: <http://localhost:8000/gestao/>;
- e-mails locais: <http://localhost:8025>.

Antes da sessão:

```bash
docker compose up --build
docker compose exec app python manage.py migrate --check
docker compose exec app python manage.py provisionar_papeis
```

O provisionamento deve informar `78 de 78` tabelas append-only protegidas. Não seguir se houver
migration pendente, se o primeiro número for zero ou se algum serviço não estiver saudável.

Não usar CPF, nascimento, documento ou e-mail de pessoa real. Os e-mails devem terminar em
`@example.test`; os PDFs devem conter apenas a frase `ARQUIVO SINTÉTICO PARA TESTE LOCAL`.

## 2. Massa de validação

Prepararemos dois Editais locais:

| Edital | Ordem | Perfis | Limite | Documento de identidade |
|---|---|---:|---:|---|
| A | Sorteio | P1, P2 e P3 | 2 | Não exigido de todos |
| B | Avaliação por pontuação | P1 e P2 | sem limite | Exigido de todos e marcado como `Documento oficial com foto e CPF` |

No banco local validado em 30/11/2026, essa massa foi criada pelo comando protegido contra
produção:

```bash
docker compose exec app python manage.py preparar_validacao_cpf_coincidente
```

O Processo `PS-CPF-182-2026` contém o Edital A `82/2026` e o Edital B `83/2026`. Repetir o comando
não duplica a massa: ele apenas apresenta os identificadores dos dois Editais já publicados. A
inscrição fica aberta até 30/11/2026 às 23h59; evidência termina em 01/12, revisão ocorre de 02 a
03/12 e o primeiro ato de vantagem está marcado para 04/12.

Como a execução guiada atravessou a data de encerramento da primeira massa, uma nova rodada local
append-only pode ser criada sem alterar os Editais anteriores:

```bash
docker compose exec app python manage.py preparar_validacao_cpf_coincidente \
  --rodada 2 --dias-inscricoes 7
```

A rodada 2 usa o Processo `PS-CPF-182-2026-R2`, o Edital A `84/2026` e o Edital B `85/2026`.
Criada em 01/12/2026, mantém as inscrições abertas até 08/12/2026. Repetir o comando com a mesma
rodada é idempotente. Os números/ano são distintos porque a unidade não admite reutilizar o
identificador institucional de um Edital, ainda que ele pertença a outro Processo.

Em cada Edital, criar no Cronograma, nesta ordem:

1. período de inscrições;
2. apresentação de evidência de identidade, encerrando depois das inscrições;
3. manifestação e revisão, iniciando depois da evidência;
4. primeiro sorteio ou primeira Etapa que gere vantagem, depois do fim da revisão.

Na etapa **Inscrição**, marcar **Aplicar o tratamento institucional de CPF coincidente**,
selecionar os dois Eventos, informar `comissao@example.test`, orientações sintéticas e 90 dias de
guarda. Na Revisão do Edital, conferir a regra inteira e, então, publicar os dois Editais localmente.

Usaremos um CPF sintético válido diferente para cada conjunto abaixo. Eu fornecerei os valores na
sessão guiada, evitando que sejam confundidos com dados de produção.

| Conjunto | Identidades de acesso | Inscrições | Decisão a ensaiar |
|---|---|---|---|
| S1 | `s1.primeira@example.test`, `s1.ultima@example.test` | mesmo Perfil | mesma pessoa; a última permanece efetiva |
| S2 | `s2.p1a@example.test`, `s2.p1b@example.test`, `s2.p2@example.test`, `s2.p3@example.test` | P1 duas vezes, P2 e P3 | mesma pessoa; uma por Perfil e, depois, as duas mais recentes pelo limite do Edital A |
| S3 | `s3.a@example.test`, `s3.b@example.test` | P1 | pessoas distintas |
| S4 | `s4.a@example.test`, `s4.b@example.test` | P1 | CPF informado incorretamente |
| S5 | `s5.a@example.test`, `s5.b@example.test` | P1 | possível uso indevido |
| S6 | `s6.a@example.test`, `s6.b@example.test` | P1 | mesma pessoa sem resposta nem novo documento |

## 3. Checkpoint A — acesso e envio

Para cada identidade:

1. informar o e-mail no portal;
2. copiar o código recebido no Mailpit;
3. confirmar que o núcleo pede **nome, CPF e data de nascimento uma única vez**;
4. abrir e enviar a Inscrição;
5. guardar o protocolo exibido.

Aceite:

- o primeiro envio não mostra alerta de coincidência;
- o envio que cria a coincidência também recebe protocolo e não é recusado;
- a data de nascimento continua no mesmo fluxo já existente, sem campo alternativo;
- uma identidade não vê nome, e-mail, protocolo ou documento da outra;
- a coincidência é tratada como pendência institucional, nunca como fraude automática.

## 4. Checkpoint B — documento condicional

No Edital A, que não exige documento de identidade de todos:

1. abrir **Minhas inscrições** com uma identidade de S1;
2. conferir a solicitação de evidência;
3. enviar um PDF sintético;
4. substituir o arquivo por uma segunda versão;
5. acessar com a outra identidade e deixá-la sem arquivo.

No Edital B:

1. enviar na inscrição o documento marcado como `Documento oficial com foto e CPF`;
2. criar a coincidência com outra identidade;
3. confirmar que o arquivo já entregue é reaproveitado e não é pedido novamente.

Aceite:

- apenas PDF dentro do limite é aceito;
- substituir cria nova versão e preserva a anterior na trilha;
- ausência de arquivo não cancela nem bloqueia a Inscrição;
- a comissão consegue abrir o arquivo; candidato alheio não consegue;
- o Edital que já pediu documento adequado não duplica a exigência.

## 5. Checkpoint C — fila, instrução e prazo

Com o Processo ainda sem presidência, entrar como Gestor e abrir **Minhas atividades**. O caso deve
aparecer como trabalho pela Gestão; o link deve abrir a fila. Confirmar também que a publicação do
Edital ocorreu normalmente sem comissão constituída. Depois, constituir a presidência e criar outro
caso: ele deve aparecer nas atividades da presidência, enquanto o Gestor conserva o caminho pelo
Centro do Edital e a capacidade de tratar o caso.

Na gestão, abrir o Edital e entrar na fila **Coincidências de CPF**.

Conferir:

- um caso por CPF e todas as inscrições integrantes;
- prioridade, situação e prazo legíveis sem depender somente de cor;
- busca por protocolo; uma tentativa de busca por CPF não deve ecoar o número na URL nem no HTML;
- CPF completo e nascimento somente no dossiê autorizado;
- comprovante da consulta manual à Receita e evidências privadas disponíveis à comissão.
- Perfil apresentado por código e nome, nunca apenas pelo UUID técnico;
- identidades homônimas distinguidas pelo protocolo em manifestações, comunicações e decisão;
- documento de identificação já entregue na Inscrição visível como reaproveitado, baixando o
  arquivo original para conferência segura e podendo ser marcado entre as evidências consideradas.

Em S1, registrar uma consulta cadastral sintética e uma manifestação. Em S6, não registrar
resposta nem arquivo. Encerrar os prazos locais pelo Cronograma configurado, sem alterar diretamente
o banco.

Aceite: a comissão pode decidir S6 mesmo sem resposta ou documento; a falta desses elementos
aparece como limitação, mas não paralisa o certame e não vira fundamento inventado.

## 6. Checkpoint D — quatro conclusões institucionais

Decidir cada caso pela interface:

- **S1 e S2 — mesma pessoa:** colocar as identidades no mesmo grupo e conferir a prévia dos efeitos;
- **S3 — pessoas distintas:** colocar cada identidade em grupo distinto; todas permanecem efetivas;
- **S4 — CPF incorreto:** registrar essa situação sem reescrever a Inscrição enviada;
- **S5 — possível uso indevido:** registrar o sinal sem declarar fraude, punir ou suspender pessoa;
- **S6 — sem resposta:** decidir com fundamentação institucional e registrar a limitação.

Antes de confirmar, alterar uma integrante em outra sessão e tentar usar a prévia antiga. Ela deve
ser recusada como obsoleta. Depois, gerar nova prévia, confirmar e repetir o envio da confirmação.

Aceite:

- uma única decisão nasce da repetição;
- S1 conserva somente a inscrição enviada por último naquele Perfil;
- S2 primeiro conserva a última de P1 e depois somente as duas inscrições mais recentes entre
  P1, P2 e P3;
- a decisão e o fundamento são atos da comissão; o sistema apenas calcula os efeitos objetivos;
- CPF incorreto não é corrigido silenciosamente e possível uso indevido não vira fraude.

## 7. Checkpoint E — gates com e sem sorteio

Antes de decidir um caso pendente, tentar no Edital A:

1. publicar a relação de inscrições recebidas;
2. publicar habilitados;
3. preparar e confirmar o sorteio;
4. classificar, ocupar vaga e convocar.

No Edital B, tentar:

1. distribuir inscrições para avaliação;
2. abrir e concluir avaliação;
3. registrar ocorrência e consolidar resultado;
4. classificar, ocupar vaga e convocar.

Aceite:

- o recorte pendente bloqueia todos os atos de vantagem e leva à fila;
- a relação de **recebidas** continua mostrando todos os envios, inclusive os que depois ficam
  substituídos;
- depois da decisão, todos os fluxos usam exatamente o mesmo conjunto de inscrições efetivas;
- uma nova inscrição com o mesmo CPF torna a composição instável e impede confirmar prévia velha.

## 8. Checkpoint F — comunicação e revisão

Executar:

```bash
docker compose exec app python manage.py despachar_avisos
```

No Mailpit, conferir solicitação, decisão e revisão. O assunto e o corpo devem ser neutros, sem
CPF completo, nascimento, nome de outra identidade ou conclusão de fraude. Simular uma falha de
entrega, restaurar o correio e reenviar pela interface; o histórico deve distinguir tentativa,
falha e entrega.

Conferir também o aviso operacional da abertura: com presidência ativa, ele vai à presidência e à
caixa institucional; sem presidência, aos Gestores vigentes e à caixa. Ele cita somente o Edital e o
caminho por “Minhas atividades”, sem CPF, nome, nascimento, e-mail de candidato, Perfil, protocolo,
documento ou endereço direto do caso. Falha desse aviso não desfaz o protocolo nem segura decisão.

Durante a janela, registrar manifestação e abrir revisão. O caso volta a bloquear os atos de
vantagem até a decisão sucessora. Depois do prazo, a abertura deve ser recusada sem apagar o pedido
nem a decisão anterior.

## 9. Checkpoint G — autorização, privacidade e retenção

Tentar a fila, o dossiê e os PDFs como:

- candidato;
- ator sem capacidade de coincidência;
- membro de outro Processo;
- conferente que não cobre todos os Perfis do caso;
- decisor com escopo integral.

Aceite: negar por padrão, sem revelar pela diferença entre respostas se o caso ou o arquivo existe.
Inspecionar URL, cabeçalhos, logs e trilha: nenhum CPF completo, nascimento, token ou nome de arquivo
fornecido pelo candidato pode aparecer. PDFs privados devem responder sem cache e impedidos de
abrir como contexto ativo do sistema.

A eliminação de bytes será ensaiada apenas depois de encerrar um Processo local e ajustar o
Cronograma por fluxos normais. Primeiro executar o comando em `--dry-run`, depois com o nome exato
do banco local. O arquivo deve desaparecer; hash, metadados, decisão e trilha permanecem. Não usar
esse comando fora do banco local durante a validação.

## 10. Evidências que registraremos juntos

Para cada checkpoint, anotar:

- data e participante;
- Edital e protocolos sintéticos;
- resultado esperado e observado;
- captura sem PII, quando ajudar;
- defeito ou dúvida normativa encontrada;
- decisão `aprovado`, `aprovado com ressalva` ou `reprovado`.

A publicação em produção continua proibida até todos os checkpoints obrigatórios serem aprovados,
a política institucional de retenção e backups ser aceita e a decisão final de liberação ser
registrada.

## 11. Registro da execução guiada — 26/11/2026

### S1 — mesma pessoa, duas identidades e um Perfil

- Edital sintético: 76/2027.
- A fila foi alcançada por Gestor de contingência, sem exigir comissão previamente constituída.
- Dois documentos de identificação já enviados foram reaproveitados sem cópia e entregues por
  download privado, com verificação de integridade e auditoria.
- Foram registradas uma consulta cadastral sintética e três manifestações; uma prévia antiga foi
  recusada depois da mudança do dossiê, sem criar decisão.
- A prévia vigente conservou seis evidências marcadas e registrou uma única decisão imutável.
- Resultado observado: a inscrição mais recente permaneceu efetiva e a anterior foi substituída
  por envio posterior no mesmo Perfil; o caso ficou `DECIDIDO` durante a janela de revisão.
- Auditoria direta: uma decisão, seis vínculos de evidência, um aviso de decisão e dois
  destinatários, sem alterar ou excluir as inscrições enviadas.
- Os dois avisos de decisão foram aceitos pelo servidor de correio e o conteúdo observado foi
  neutro, orientando cada identidade a consultar apenas o próprio efeito na Área do Candidato.
- O acompanhamento da inscrição mais recente revelou que a decisão ainda não era apresentada na
  tela. O ajuste T093 acrescentou o efeito próprio, a regra aplicada, o instante, o prazo e o canal
  de revisão; testes com duas sessões provam que protocolo, e-mail e fundamentação integral da
  outra identidade não atravessam a fronteira.
- A validação visual da primeira identidade confirmou, tanto em “Minhas inscrições” quanto em
  “Acompanhar”, o efeito “substituída por um envio posterior”, a regra aplicável, o prazo de
  03/12/2026 às 23h59 e o canal institucional, sem qualquer dado identificador da outra identidade.
- A validação visual da identidade do envio mais recente confirmou o efeito “permanece efetiva”
  nas mesmas duas telas, com regra, prazo e canal coerentes e sem dados do envio anterior. O par de
  sessões fecha o teste de isolamento do efeito individual da decisão.
- Uma manifestação tempestiva de revisão atribuída à inscrição substituída levou o caso de
  `DECIDIDO` a `EM_REVISAO`, elevou sua revisão para 7 e o devolveu corretamente a “Para fazer
  agora” da gestão, com o prazo publicado de 03/12/2026.
- Antes da confirmação manual da revisão, foi identificado que a ficha ainda encaminhava o ato ao
  serviço de decisão originária. O ajuste T094 passou a pré-selecionar o pedido tempestivo, chamar
  a decisão revisora sucessora, preservar integralmente a originária e vincular as evidências
  escolhidas. A regressão direcionada fechou com 13 testes PostgreSQL da ficha/revisão e 7 testes
  de autorização/segurança, todos verdes. A confirmação visual registrou a decisão sucessora como
  revisão 8, preservou a trilha e devolveu o caso a `DECIDIDO`.
- Em 30/11/2026, o comando `despachar_avisos` processou o aviso de revisão para os dois
  destinatários, com duas entregas aceitas. O conteúdo observado no Mailpit permaneceu neutro e
  orientou cada identidade a consultar apenas o efeito próprio na Área do Candidato.
- Depois da revisão, “Minhas atividades” retirou o caso das ações imediatas e o manteve em espera.
  O teste visual encontrou a mesma data apresentada como 03/12 e 04/12: o campo estruturado era
  convertido para Brasília pelo template, mas a razão era formatada diretamente em UTC. O ajuste
  T095 passou a formatar a razão na zona institucional, sem alterar o instante persistido; a
  regressão PostgreSQL direcionada fechou com 6 testes verdes. A conferência visual final confirmou
  03/12/2026 tanto no prazo estruturado quanto na explicação da espera.
- A fila e o caminho normal do Edital preservaram o caso `DECIDIDO` durante a revisão. O achado de
  UX que o apresentava como ação imediata do Gestor foi corrigido em T092: caso decidido fica em
  “Em espera” até o fim do prazo e volta a “Para fazer agora” somente se houver revisão pendente.
- Decisão do checkpoint: **aprovado**, depois das correções T085–T090 encontradas durante a
  execução guiada e dos ajustes de prazo e atividade T091–T092.

### S3 — pessoas distintas com o mesmo CPF declarado

- Foram enviadas no mesmo Perfil as inscrições `INS-2026-K7Y6HRTT` e `INS-2026-FDQ98RCF`, por
  identidades distintas, com documentos recebidos e sem bloqueio por CPF coincidente.
- A fila manteve S1 como caso decidido em espera e apresentou S3 como novo caso `DETECTADO`, com
  CPF mascarado e navegação normal por “Minhas atividades”.
- A consulta cadastral sintética foi registrada como `Dados divergentes`, com referência
  `TESTE-RECEITA-S3-2026`; sua inclusão invalidou a prévia anterior como esperado.
- As identidades foram colocadas em grupos de pessoa distintos, ambas com situação do CPF
  `Inconclusivo`. A nova prévia calculou as duas inscrições como `Efetiva`, pela razão `Única no
  Perfil`, e a confirmação levou o caso a `DECIDIDO`, revisão 3.
- O teste guiado revelou que o aviso universal de abertura aparecia na ficha como “Solicitação de
  evidência” e usava o assunto “Ação necessária” mesmo quando todos os documentos haviam sido
  reaproveitados. O ajuste T096 preservou o aviso de abertura a todas as identidades, conforme
  FR-8460, mas o apresentou como `Abertura do caso`, com assunto `Acompanhamento da sua inscrição`
  e orientação neutra para consultar **se** há alguma ação. A solicitação documental continua
  sendo criada somente para identidade sem evidência aproveitável, conforme FR-8420.
- A regressão direcionada fechou com 4 testes do reaproveitamento e da ficha e 49 testes da
  comunicação e do domínio de coincidências, todos em PostgreSQL e sem falhas.
- A conferência final nas sessões de `s3.a@example.test` e `s3.b@example.test` mostrou, para cada
  identidade, somente o próprio protocolo e o efeito `Esta inscrição permanece efetiva`, sem dados
  da outra pessoa. O cenário S3 fica **aprovado**.

### S4 — CPF informado incorretamente

- As inscrições `INS-2026-PMZTE6YZ` e `INS-2026-QZYU4PAB` foram enviadas no mesmo Perfil, com
  documentos adequados recebidos e sem bloqueio por CPF coincidente.
- O aviso de abertura criado depois de T096 chegou às duas identidades com o assunto
  `Acompanhamento da sua inscrição` e texto neutro orientando a consultar **se** existe alguma
  ação, sem revelar a outra identidade.
- O comprovante da segunda inscrição mostrou indevidamente “Há uma ação de identificação”.
  A inspeção confirmou que não havia `SolicitacaoDeEvidencia` e que o documento da própria
  Inscrição estava reaproveitado; o template interpretava o resumo `Documento recebido` como se
  fosse pendência. O ajuste T097 passou a mostrar o alerta somente quando `pode_enviar` for
  verdadeiro. A regressão direcionada fechou com 11 testes PostgreSQL sem falhas, e a conferência
  visual posterior confirmou o comprovante sem o alerta, preservando protocolo e documentos.
- A consulta cadastral manual foi registrada como `Dados divergentes`, com referência
  `TESTE-RECEITA-S4-2026`. A decisão atribuiu grupos distintos às duas identidades, confirmou o
  CPF da inscrição `INS-2026-PMZTE6YZ` e marcou o CPF de `INS-2026-QZYU4PAB` como informado
  incorretamente, considerando os dois documentos e a consulta.
- A prévia manteve ambas as inscrições como `Efetiva — Única no Perfil`, sem reescrever os dados
  enviados nem inferir fraude. A confirmação foi gravada como revisão 3, o caso passou a
  `DECIDIDO` e saiu de “Para fazer agora”, permanecendo em “Em espera nos seus Editais” durante a
  janela de revisão.
- O despacho local entregou a `s4.a@example.test` e `s4.b@example.test` o aviso `Decisão sobre sua
  inscrição`. As duas mensagens usaram o mesmo texto neutro, orientaram a consultar somente o
  efeito próprio na Área do Candidato e não revelaram protocolo, nome, e-mail, documento ou
  conclusão da outra identidade.
- A conferência final nas sessões das duas identidades mostrou somente a própria inscrição. Em
  ambas, o acompanhamento apresentou `Esta inscrição permanece efetiva`, regra `Única no Perfil`,
  decisão registrada em 30/11/2026 às 10h13, revisão até 03/12/2026 às 23h59 e canal
  `comissao@example.test`. A conclusão interna de CPF informado incorretamente não cancelou a
  inscrição nem expôs dados da outra pessoa. O cenário S4 fica **aprovado**.

### S5 — possível uso indevido

- As inscrições `INS-2026-BRU7BEMU` e `INS-2026-VFZ7D4XW` foram enviadas no Perfil P1 do Edital B
  `83/2026`, com o mesmo CPF sintético e dados pessoais distintos. Ambas receberam protocolo e o
  documento universal `Documento oficial com foto e CPF` foi recebido com conteúdo distinto.
- A coincidência não bloqueou o segundo envio nem foi apresentada como fraude. O novo caso apareceu
  para o Gestor em “Minhas atividades”, na fila do Edital B, com duas identidades e duas inscrições;
  a ficha reaproveitou os dois documentos e manteve o caso em `DETECTADO`. Falta instruir e decidir
  a suspeita sem punição automática antes de aprovar o cenário.
- A consulta sintética foi registrada como `Dados divergentes`, com referência
  `TESTE-RECEITA-S5-2026`. A prévia separou as identidades nos grupos 1 e 2, confirmou a situação
  do CPF da titular e registrou `Possível uso indevido` para a segunda identidade, com fundamento
  expresso de que não há comprovação de autoria, intenção ou fraude.
- Os dois documentos e a consulta foram selecionados como evidência. A prévia manteve as duas
  inscrições como `Efetiva — Única no Perfil`, demonstrando que a suspeita, sozinha, não produz
  punição, suspensão ou cancelamento automático.
- A decisão foi confirmada e o caso passou a `DECIDIDO`, revisão 3. A trilha preservou separadamente
  a abertura e a decisão para cada identidade, sem converter a classificação institucional em
  fraude e sem alterar os efeitos calculados. Falta despachar os avisos e conferir o isolamento no
  portal antes de aprovar integralmente o cenário.

## Correção P1-R03 — compatibilidade da identificação (30/11/2026)

Os resultados anteriores de S3, S4 e S5 que mantiveram duas inscrições efetivas para o mesmo CPF
foram **invalidados como critério de aceite**. Eles permanecem acima somente como registro da rodada
que revelou o defeito. A situação do CPF descrevia a conclusão institucional, mas não retirava a
vantagem da identidade incompatível.

A correção acrescentou uma conclusão explícita de compatibilidade. No máximo um grupo de pessoa
pode ser compatível com o CPF; identidades incompatíveis permanecem enviadas e auditáveis, porém
recebem o efeito `SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL`. Não há exclusão, cancelamento físico,
correção silenciosa de CPF ou declaração automática de fraude.

O reteste deve usar decisão sucessora nos casos já decididos:

- **S3 — pessoas distintas:** grupos distintos; somente o grupo cujos dados forem compatíveis com o
  CPF fica `COMPATIVEL`; o outro fica `INCOMPATIVEL`. Se não houver base para identificar o titular,
  ambos podem ficar incompatíveis e nenhum produz vantagem;
- **S4 — CPF informado incorretamente:** identidade titular `CONFIRMADO` + `COMPATIVEL`; identidade
  que declarou o CPF incorreto `INFORMADO_INCORRETAMENTE` + `INCOMPATIVEL`;
- **S5 — possível uso indevido:** identidade titular `CONFIRMADO` + `COMPATIVEL`; identidade suspeita
  `POSSIVEL_USO_INDEVIDO` + `INCOMPATIVEL`, sem qualificar a ocorrência como fraude.

Em cada cenário, a prévia deve mostrar somente a inscrição compatível como efetiva e a incompatível
como sem efeito. A relação de inscrições recebidas continua completa; avaliação, sorteio,
classificação, resultado e convocação não podem consumir a inscrição incompatível. A Área do
Candidato deve mostrar apenas o efeito próprio e manter o canal e o prazo de revisão.

Estado técnico antes do reteste: migration aplicada somente no ambiente local, provisionamento
`78 de 78`, lint e check verdes e 125 testes PostgreSQL direcionados aprovados. S3, S4 e S5 aguardam
reexecução visual; não houve publicação em produção.

### Reteste S5 após a correção

- Foi registrada uma manifestação de revisão e confirmada a decisão sucessora, preservando a
  decisão original na trilha. O caso voltou a `DECIDIDO` na revisão 5.
- `INS-2026-BRU7BEMU` permaneceu `Efetiva — Única no Perfil`, com grupo 1, CPF confirmado e
  identificação compatível.
- `INS-2026-VFZ7D4XW` recebeu `Sem efeito por incompatibilidade de identificação`, com grupo 2,
  possível uso indevido e identificação incompatível. A conclusão não qualificou a ocorrência
  como fraude e não apagou nem alterou a inscrição enviada.
- Na Área do Candidato, cada identidade visualizou somente o próprio protocolo e efeito. A titular
  viu `Esta inscrição permanece efetiva`; a identidade incompatível viu `Esta inscrição está sem
  efeito por incompatibilidade de identificação`, com regra, data, prazo e canal de revisão, sem
  dados da outra pessoa.
- O despacho local foi aceito para as duas destinatárias. `s5.a@example.test` e
  `s5.b@example.test` receberam `Revisão da sua inscrição`, com a mesma redação neutra, orientação
  para consultar somente o efeito próprio e nenhuma informação da identidade relacionada.
- O cenário S5 fica **aprovado** quanto ao cálculo, persistência, isolamento no portal e
  comunicação. O reteste de S4 está registrado a seguir; resta repetir S3 com a compatibilidade
  explícita.

### Reteste S4 após a correção

- Foi registrada manifestação de revisão e confirmada decisão sucessora, preservando a decisão
  anterior na trilha. O caso voltou a `DECIDIDO` na revisão 5.
- `INS-2026-PMZTE6YZ` permaneceu `Efetiva — Única no Perfil`, com grupo 1, CPF confirmado e
  identificação compatível.
- `INS-2026-QZYU4PAB` recebeu `Sem efeito por incompatibilidade de identificação`, com grupo 2,
  CPF informado incorretamente e identificação incompatível. A inscrição enviada, o protocolo e
  os documentos permaneceram íntegros.
- Na Área do Candidato, cada identidade visualizou somente o próprio protocolo e efeito. A titular
  viu `Esta inscrição permanece efetiva`; a identidade incompatível viu `Esta inscrição está sem
  efeito por incompatibilidade de identificação`, sem dados da outra pessoa.
- O banco registra a tentativa de revisão como `ACEITA` pelo servidor de correio para as duas
  destinatárias, com o assunto neutro `Revisão da sua inscrição`. O reinício posterior do ambiente
  limpou a caixa efêmera do Mailpit, sem alterar a trilha persistida do despacho.
- O cenário S4 fica **aprovado** quanto ao cálculo, persistência, isolamento no portal e despacho.
  Resta repetir S3 com a compatibilidade explícita.

### Reteste S3 após a correção

- Foi registrada manifestação de revisão e preparada uma decisão sucessora, preservando a decisão
  anterior na trilha. Durante a primeira prévia, foi identificado que a ordem física da consulta
  podia mudar entre a exibição do formulário e o POST, reassociando os campos indexados a outra
  identidade. A revisão não foi confirmada com essa prévia incorreta.
- A correção passou a ordenar as identidades uma única vez por data de envio, protocolo e
  identificador, tanto na exibição quanto no processamento. Um teste de regressão inverte
  deliberadamente a ordem retornada pela consulta e confirma que grupo, situação, compatibilidade
  e observação continuam ligados ao protocolo correto. Os 12 testes PostgreSQL do arquivo da
  interface passaram.
- Depois da correção, a prévia e a decisão sucessora mantiveram `INS-2026-K7Y6HRTT`, de Eduardo
  Moura da Silva, como `Efetiva — Única no Perfil`, grupo 1, CPF confirmado e identificação
  compatível.
- `INS-2026-FDQ98RCF`, de Catarina dos Santos Moura, recebeu `Sem efeito por incompatibilidade de
  identificação`, grupo 2, situação contestada e identificação incompatível. A inscrição enviada,
  o protocolo, o documento e a manifestação permaneceram íntegros e auditáveis.
- A decisão considerou os dois documentos oficiais, a consulta cadastral e a manifestação. O caso
  voltou a `DECIDIDO` na revisão 5, sem apagar ou alterar a decisão anterior.
- O despacho local realizou duas tentativas para o aviso de revisão e ambas foram aceitas pelo
  servidor de correio. As mensagens mantiveram texto neutro e orientaram cada destinatário a
  consultar somente o próprio efeito na Área do Candidato.
- Nas sessões dos candidatos, cada identidade visualizou somente o próprio protocolo e efeito:
  Eduardo viu a inscrição efetiva e Catarina viu a inscrição sem efeito por incompatibilidade de
  identificação. Não houve exposição dos dados ou da conclusão da outra pessoa.
- Em `Minhas atividades`, o caso saiu de `Para fazer agora` e permaneceu apenas em `Em espera nos
  seus Editais` até o fim do prazo de revisão. O cenário S3 fica **aprovado** quanto à associação
  estável dos campos, cálculo, persistência, isolamento, comunicação e encaminhamento operacional.

### Validação S2 na rodada 2

- O Edital A `84/2026`, com três Perfis de sorteio e limite publicado de duas inscrições por
  candidato, recebeu quatro inscrições da mesma pessoa: duas no P1 e uma em cada P2 e P3. Os quatro
  envios foram aceitos e formaram um único caso de coincidência, sem bloqueio no envio.
- A decisão colocou as quatro identidades no mesmo grupo, com CPF confirmado e identificação
  compatível. A prévia aplicou as regras na ordem publicada: primeiro conservou o envio mais recente
  no mesmo Perfil e, depois, aplicou o limite total do Edital sobre as vencedoras por Perfil.
- `INS-2026-JTYUEMMK`, o primeiro envio no P1, recebeu `Substituída por envio posterior — Mais
  recente no Perfil`, com referência a `INS-2026-ZEYS5J9Z`.
- `INS-2026-ZEYS5J9Z`, o segundo envio no P1, recebeu `Substituída por envio posterior — Limite do
  Edital`, com referência a `INS-2026-K44AX4Z8`, a segunda inscrição mais recente preservada pelo
  teto.
- `INS-2026-K44AX4Z8`, no P2, e `INS-2026-HPGTZ24V`, no P3, permaneceram `Efetiva — Única no
  Perfil`. A decisão originária foi persistida na revisão 3 do caso.
- A Área do Candidato apresentou somente o protocolo e o efeito próprio em cada uma das quatro
  sessões. Os cartões mantiveram a ação de identificação porque nenhum documento havia sido
  entregue; essa pendência não tornou efetiva uma inscrição substituída e uma entrega posterior deve
  reabrir o caso para revisão.
- O cenário S2 fica **aprovado** quanto à composição das regras por Perfil e por Edital,
  persistência dos efeitos e isolamento entre as identidades. A comunicação e a reabertura por
  evidência permanecem cobertas pelos demais cenários do roteiro.

## Encerramento da validação guiada — 02/12/2026

### S6 — ausência de documento e de resposta

- Duas inscrições no mesmo Perfil, com os mesmos dados declarados e sem documento ou manifestação,
  foram aceitas e permaneceram auditáveis.
- A ausência de resposta não impediu a decisão institucional. A comissão registrou a limitação na
  fundamentação, agrupou as inscrições como pertencentes à mesma pessoa e aplicou a regra publicada
  de prevalência do envio mais recente.
- A inscrição mais recente permaneceu efetiva e a anterior foi substituída por envio posterior.
  A ação de identificação continuou disponível no portal e uma evidência posterior pode reabrir o
  caso para revisão, sem reescrever a decisão anterior.
- O cenário S6 fica **aprovado**.

### Gates e caminhos operacionais

- A fila apareceu em `Minhas atividades` para a presidência e, na ausência de presidência ativa,
  para o Gestor. A página do Edital também ofereceu caminho autorizado para a fila.
- A relação administrativa de recebidas manteve todas as inscrições enviadas e sinalizou o CPF
  repetido. A publicação da relação de recebidas preservou o universo completo, mas sua confirmação
  foi recusada enquanto havia caso institucional pendente.
- Distribuição/avaliação, cálculo da classificação, preparação do sorteio e demais atos que geram
  vantagem foram recusados enquanto havia pendência de coincidência. Depois da decisão, somente a
  participação efetiva foi consumida.
- Download privado de documentos, isolamento por protocolo, conflito de versão da prévia, revisão
  sucessora, avisos neutros e exibição individual do efeito foram conferidos no ambiente local.
- Editais com e sem sorteio foram exercitados. Nenhuma etapa foi publicada em produção.

### Veredito

S1 a S6 e os gates finais ficam **aprovados no ambiente local**. Em 02/12/2026, a suíte dirigida do
quickstart fechou com **104 testes PostgreSQL aprovados**, e `ruff check`, `ruff format --check`,
`manage.py check` e `makemigrations --check --dry-run` ficaram verdes. A validação encerra a T078,
mas não autoriza implantação: produção continua fora do escopo e depende do tratamento do P2-01
registrado em `seguranca.md`.
