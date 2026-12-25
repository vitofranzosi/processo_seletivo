# Decisão — o diagnóstico do ambiente segue pelo SDD, em duas specs

**Data:** 24/12/2026 · **Origem:** o parecer do usuário sobre a
[auditoria de prontidão para produção](auditoria-prontidao-para-producao-2026-12-24.md), recebido no
mesmo dia. Este registro guarda o que foi decidido, o que foi refinado e para onde cada coisa foi.
Ele não decide nada por conta própria: o que a spec propôs além do parecer está na última seção, à
espera de confirmação.

**Ressalva do próprio parecer, que continua valendo:** os testes da auditoria ocorreram em ambiente
controlado, e os protótipos são ilustrativos. Não há comprovação do funcionamento na infraestrutura
real do Ifes.

---

## 1. O que foi aprovado

As seis perguntas da seção 14 da auditoria, na ordem em que ela as fez:

| # | Pergunta da auditoria | Decisão do usuário |
|---|---|---|
| 1 | Quem acessa | O **Administrador institucional**, por permissão específica. Sem papel novo, por ora |
| 2 | Endereços dos serviços na tela | Visíveis **quando pertinente**, com avaliação de sensibilidade e **sem credencial**, inclusive no relatório exportado |
| 3 | Mensagem de teste pela interface | Aprovada, com a emenda da `FR-084` da `010` |
| 4 | Uma spec ou duas | **Duas**: o núcleo técnico e a interface administrativa |
| 5 | Scripts e unidades de infraestrutura | **Versionados no repositório** |
| 6 | Quem assina o ensaio em homologação | Não respondida. Virou critério de GO-LIVE: "definição dos responsáveis pelas evidências" |

E, além delas:

- a área se chama **Diagnóstico do ambiente**;
- a base técnica é **uma só**, compartilhada entre o comando, a interface e o monitoramento;
- o certame inteiro se ensaia **só em homologação**;
- **não há modo de Edital fictício em produção**;
- a interface **só lê** as configurações.

## 2. O que mudou em relação à auditoria

| Ponto | A auditoria propunha | O usuário decidiu |
|---|---|---|
| Lugar da interface no roteiro | P1, depois do núcleo | **Dentro da preparação para a entrada em produção.** O núcleo vem antes por dependência técnica, e não por prioridade |
| Backup na interface | Fora: "a prova do backup é a restauração" | **Visível, em modo somente leitura**, se a infraestrutura entregar a evidência. O GPS não executa backup nem restauração |
| Leitura da tela | Por componente técnico | Uma **visão por capacidade do GPS** no topo, derivada das verificações, e o detalhe técnico preservado abaixo |
| Regra de consolidação | Contagem por situação e um veredito | **Uma falha crítica não se dilui** nas bem-sucedidas, e uma verificação crítica ausente ou vencida impede a prontidão integral |
| Tolerância das rotinas | Uma regra genérica: três intervalos é atenção, dez é falha | **Tolerância individual por rotina.** A regra genérica contradizia o próprio protótipo, que dava falha a uma limpeza diária parada há cinco dias |
| Espaço em disco | Percentual de ocupação | Percentual **e limite absoluto**, de espaço e de inodes, nos volumes relevantes |
| Integridade documental | Amostra dos 200 mais recentes | Com **limite de tempo, de volume e de carga**, em especial nos períodos críticos |

## 3. Os refinamentos, um a um

### 3.1 As oito capacidades

Inscrição de candidatos · Acesso da equipe institucional · Submissão de documentos · Avaliação e
classificação · Geração de publicações · Convocação e notificações · Formalização · Recuperação de
dados.

Duas condições do usuário: a visão **deriva** das verificações, sem duplicar lógica; e ela **não
afirma** que um fluxo funcional foi validado quando só há evidência parcial.

### 3.2 As evidências da infraestrutura

Último backup bem-sucedido · último teste de restauração · validade do certificado HTTPS · última
verificação externa de disponibilidade.

Três condições: a aplicação **não ganha privilégio** de infraestrutura; a tela **distingue** o que a
infraestrutura forneceu do que o GPS verificou; sem evidência confiável, a situação é **"Não
verificado"**.

### 3.3 Os cinco degraus da comunicação

SMTP configurado · conexão e autenticação bem-sucedidas · mensagem aceita pelo servidor ·
recebimento confirmado · autenticação do candidato efetivamente concluída.

O envio de um código, sozinho, não prova que o candidato entrou. O roteiro de implantação mantém o
teste de autenticação pelo portal com uma caixa externa autorizada, sem inscrição nem Edital
fictício. **O alerta de correio fora do ar não pode depender só do próprio correio.**

### 3.4 Os critérios de GO-LIVE

Valem independentemente da ordem em que as specs forem implementadas:

1. ensaio completo em homologação com a mesma release;
2. validação da infraestrutura real;
3. teste de restauração de backup;
4. validação das comunicações;
5. validação dos limites de envio e de exportação;
6. ensaio dos scripts de implantação em ambiente adequado;
7. definição dos responsáveis pelas evidências.

## 4. Para onde cada coisa foi

| Assunto | Spec |
|---|---|
| Catálogo de verificações, situações, níveis de evidência, limites | `222` |
| Criticidade, aplicabilidade, veredito e as oito capacidades | `222` — a regra mora no núcleo, para o comando, a página e o monitoramento lerem o mesmo resultado |
| Registro de execução das rotinas, com tolerância individual | `222` |
| Desfecho do envio do código de acesso | `222` |
| Versão implantada | `222` |
| Leitura das evidências da infraestrutura | `222` |
| Comando e saída para o monitoramento | `222` |
| Alerta que não depende do correio | `222` |
| Scripts e unidades versionados, e os critérios de GO-LIVE no manual | `222` |
| Página "Diagnóstico do ambiente" e a permissão | a seguinte, da interface |
| Visão por capacidade no topo da página | a seguinte — mostra o que a `222` calcula |
| Mensagem de teste e a emenda da `FR-084` | a seguinte |
| Relatório exportável | a seguinte |
| Histórico na tela e a trilha de quem pediu | a seguinte |

**Fora das duas**, como achados registrados na auditoria e sem spec: o pré-voo que lista todas as
recusas de uma vez (L-06), a entrega de documento ao titular sem conferência (L-07), a
"Documentação do Sistema" fora do pacote (L-12) e a página de erro 500 (L-09). Proximidade não é
escopo.

## 5. Compatibilidade com as frentes em andamento

Conferido em 24/12/2026, com a `main` em `2e4eab76a`:

- **PRs abertos** (#728 a #731): Novidades, modelos do GPS, um ajuste da convocação no celular e um
  estudo da formalização. Nenhum toca o tema.
- **Outras worktrees** têm as specs `218` a `221`, todas da formalização, ainda sem merge. O número
  `222` é o primeiro livre contando com elas.
- **A `213`** (lembretes da convocação), sem código, vai pendurar uma tarefa no despacho dos avisos.
  O registro de execução da `222` deve chegar antes, para o lembrete nascer vigiado.
- **A `210`** (ifes-ads) já tem alerta próprio e comando de situação. A `222` lê o registro de
  execução dela e não muda o que ela faz.

## 6. O que a spec `222` propôs além do parecer

O parecer pediu critérios; a spec precisou de números.

**Confirmado pelo usuário em 24/12/2026**, depois de ler a spec: as tolerâncias, os limites e os
nomes. A pergunta foi "Confirma as tolerâncias, os limites e os nomes propostos na spec 222?", e a
resposta, "Confirmo". **Continua proposta** a dependência de cada capacidade (a tabela 3 de
`specs/222-diagnostico-do-ambiente/contracts/verificacoes.md`), que não estava na pergunta e pede a
revisão de quem conhece a operação. Os demais itens da lista não foram perguntados um a um, e
seguem como escolha de desenho registrada na pesquisa da spec.

A lista do que a spec fixou:

- as tolerâncias de cada rotina e a validade de cada evidência da infraestrutura;
- os limites absolutos de espaço e de inodes;
- os tetos da amostra de integridade;
- que a amostra **não entre** na verificação contínua, e seja reaproveitada por uma hora;
- o nome das quatro situações do veredito e das quatro das capacidades;
- que o alerta independente do correio seja um **endereço que o monitor externo consulta**, e não um
  segundo canal de envio;
- que o registro das execuções do diagnóstico seja guardado por 90 dias.

## 7. O protótipo revisto

A [página](auditoria-prontidao-para-producao-2026-12-24/prototipo/diagnostico-do-ambiente.html) foi
refeita com os refinamentos, e a primeira versão ficou guardada ao lado. O cenário ilustrado é o do
exemplo do parecer: inscrição em atenção, convocação comprometida e recuperação não comprovada.

![Veredito e capacidades](auditoria-prontidao-para-producao-2026-12-24/capturas/06-revisto-veredito-e-capacidades.jpg)

![Rotinas e correio](auditoria-prontidao-para-producao-2026-12-24/capturas/07-revisto-rotinas-e-correio.jpg)

![Infraestrutura](auditoria-prontidao-para-producao-2026-12-24/capturas/08-revisto-infraestrutura.jpg)

O que mudou na tela:

- **O veredito diz o que pesa.** "Ambiente comprometido", com a verificação crítica em falha e a
  crítica sem evidência nomeadas, e a frase "as 16 verificações operacionais não mudam esse
  resultado". A contagem por situação desceu para uma linha de texto.
- **As oito capacidades vêm antes do detalhe**, com a declaração de que são evidência técnica, e
  não a certificação de um fluxo.
- **A criticidade aparece na linha**, só quando é crítica.
- **Cada rotina mostra a própria tolerância.** A limpeza parada há 31 horas é atenção; vira falha a
  partir de 74.
- **A entrada dos candidatos mostra três números separados:** pedidos, aceitos pelo servidor e
  entradas concluídas.
- **A infraestrutura tem seção própria**, marcada como fornecida, com a coluna de quem responde. O
  teste de restauração sem evidência é "não verificado".
- **Saiu da tela** a frase "no ar desde, depois da última mudança da configuração": a aplicação não
  lê o arquivo de ambiente, e não tem como afirmar isso.

A tela é insumo da spec da interface, e não parte da `222`.

## 8. A spec da interface, e o que ela propôs além do parecer

**A spec da interface é a `224`, e não a `223` em que nasceu.** Foi renumerada em 24/12/2026, antes
do PR, porque a `main` recebeu no mesmo dia outra `223` (a vaga única por pessoa no curso, #733),
com as mesmas faixas de identificadores. O número da pasta e as faixas mudaram (`FR-126xx`,
`SC-62xx`, `UX-39xx`); o texto dos requisitos, não.

A segunda spec é a [`224`](../specs/224-pagina-do-diagnostico-do-ambiente/spec.md), especificada,
planejada, com tarefas e implementada no mesmo dia. Ela lê o que a `222` calcula e acrescenta três
gestos: pedir a verificação completa, enviar a mensagem de teste e informar o recebimento. A `FR-084`
da `010` foi revisada com ela, para a décima terceira situação de mensagem.

**Quatro perguntas, e o usuário confirmou a proposta de cada uma em 24/12/2026**, com os limites
da spec. As saídas estão na seção "Perguntas ao usuário" da spec:

- `Q-PAG-1` — a mensagem de teste pesa no veredito? A proposta é que não, e a resposta contrária
  mexe no catálogo da `222`;
- `Q-PAG-2` — a página entra no Guia do GPS? A proposta é que não, e que ganhe nota nas Novidades;
- `Q-PAG-3` — o ambiente comprometido vira pendência em Minhas atividades? A proposta é que não;
- `Q-PAG-4` — o relatório nomeia quem o gerou? Ficou sem objeto: ver abaixo.

**O relatório em PDF foi cortado pelo usuário em 24/12/2026**, depois de implementado, por receio de
excesso de engenharia. O parecer o tinha aprovado; o anexo do checklist passa a ser só a saída de
`diagnosticar_ambiente --completo`.

**É proposta da spec, e não do parecer:**

- o intervalo de 5 minutos entre verificações pedidas pela página, e o limite de 3 mensagens de
  teste por hora;
- as três respostas do recebimento — caixa de entrada, lixo eletrônico e não chegou —, em vez de
  só a confirmação;
- que o registro da mensagem de teste não guarde o endereço de destino, e seja apagado em 90 dias;
- a ordem dos grupos igual à da saída do comando, e o correio lido pelos cinco degraus, o que
  mudou o protótipo:

![Os cinco degraus](auditoria-prontidao-para-producao-2026-12-24/capturas/09-spec-224-cinco-degraus.jpg)

**O que a `224` pede à `222`**, sem mudar a spec dela: que a consolidação devolva as verificações
que determinam o veredito e cada capacidade, que a execução aceite a origem "pessoa" com autor, e
que o guardião de dependência admita o módulo da página.

## 9. A permissão do Administrador institucional, autorizada em 25/12/2026

A página do diagnóstico amplia um papel que já existe: o Administrador institucional ganha a
permissão `ambiente:diagnosticar`, que abre a página, pede a verificação completa e envia a
mensagem de teste à própria caixa. Ela não abre Processo, Edital, inscrição nem resultado.

A spec da `224` não deixa essa ampliação chegar em silêncio a quem já exerce o papel, e pede a
autorização expressa do usuário antes do deploy. **O usuário a deu em 25/12/2026**, à pergunta
"Autoriza o Administrador institucional a ganhar a permissão `ambiente:diagnosticar`?": "Autorizo".

**O que a autorização não dispensa.** O roteiro D do quickstart da `224` é de cada ambiente
instalado: antes do deploy, a implantação lista quem tem o papel ali e anota os nomes, com a data
desta autorização, no registro de implantação. Os nomes não estão aqui porque dependem do ambiente,
e o GPS ainda não está em produção.

**O que continua sem resposta**, da mesma lista: a dependência das capacidades (a tabela 3 de
`specs/222-diagnostico-do-ambiente/contracts/verificacoes.md`), implementada como proposta.
