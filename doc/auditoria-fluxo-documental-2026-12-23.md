# Auditoria do fluxo documental e da comunicação com candidatos

*Diagnóstico de 23/12/2026, sobre a `main` em `dbc7644f`. Nenhum código de produção foi alterado. As
recomendações da seção 10 esperam a sua validação.*

## 1. Conclusão

O GPS cuida bem de duas pontas do certame: a **inscrição** e a **convocação para a vaga**. Na
convocação há conferência documento a documento, motivo visível ao candidato, reenvio com versões e
histórico que não se apaga.

O que falta está em quatro lugares:

1. **Um risco grave, confirmado na simulação.** Vencido o prazo, um único botão registra "não
   atendimento" para todas as convocações vencidas, inclusive as de quem entregou tudo no prazo e só
   esperava a conferência. Na simulação, foram 97 desfechos num clique: 41 pessoas tinham entregado
   os cinco documentos sem nenhuma pendência. A tela não avisa, e o ato é irreversível.
2. **O aceite não olha o Requerimento de Matrícula.** A pessoa é aceita sem tê-lo enviado, o portal
   fecha o envio, e a exportação para o Registro Acadêmico passa a ser recusada por causa dela.
3. **Nada avisa o candidato antes de o prazo acabar.** Não há lembrete, nem aviso a quem não enviou
   nada, nem comprovante por e-mail da entrega feita na convocação.
4. **Não há visão de conjunto da entrega.** Com 100 convocados, não se filtra nem se exporta quem
   está completo, incompleto ou sem envio.

Fora da inscrição e da convocação, **o Edital não consegue pedir documento**. Não existe "documento
da Etapa de análise". Há, porém, dois mecanismos parecidos já prontos, que servem de base (seção 3.3).

## 2. Como foi verificado

- **Código e specs** lidos nas pastas citadas em cada achado (`backend/processo_seletivo/`).
- **Simulação** num banco descartável, com dois Editais fictícios de 100 pessoas e 5 documentos
  obrigatórios: um pede tudo na inscrição (`SIM41`), o outro na convocação, junto do Requerimento de
  Matrícula (`SIM42`). A carga usou os comandos da aplicação; as telas foram percorridas num navegador,
  como candidato, conferente, presidência, Gestor, avaliador, exportador e setor de formalização.
- **Prazos** simulados adiantando o relógio: durante, 20 horas antes e um dia depois do vencimento.
- **Testes do projeto**: 457 casos das suítes do ciclo documental e dos avisos passaram, sem falha,
  contra PostgreSQL. Eles cobrem inclusive falha e reenvio de e-mail, que não simulei à parte.

**O que não verifiquei:** o envio por um servidor de correio real, a leitura do PDF dentro da página
(o navegador do teste não exibe PDF embutido), o vídeo da Etapa em uso e a reversão de um não
atendimento registrado por engano.

## 3. Como o GPS trata documentos hoje

### 3.1 O ciclo, do início ao fim

```mermaid
flowchart TD
  A["Composição do Edital<br/>Documento exigido: na inscrição ou na convocação"] --> B["Inscrição em preenchimento<br/>arquivos anexados"]
  B -->|"Enviar inscrição, com todos os obrigatórios"| C["Inscrição enviada<br/>e-mail e comprovante"]
  B -->|"prazo acaba"| X["Não enviada<br/>sem aviso prévio"]
  C --> D["Análise na Etapa<br/>um juízo por inscrição"]
  D --> E["Classificação e resultado"]
  E --> F["Convocação<br/>mensagem inicia o prazo"]
  F --> G["Candidato envia documento a documento<br/>e o Requerimento de Matrícula"]
  G --> H{"Conferência<br/>de cada documento"}
  H -->|"Pendente, com motivo"| I["Candidato corrige<br/>até o vencimento"]
  I --> H
  H -->|"Todos conformes"| J["Aceite"]
  F -->|"prazo vence"| K["Comissão registra o desfecho"]
  J --> L["Formalização: pacote de documentos<br/>Matrícula: planilha do requerimento"]
```

### 3.2 Os cinco momentos

| Momento | Existe? | Como funciona | Prazo |
|---|---|---|---|
| Na inscrição | Sim | O candidato anexa no rascunho e depois envia a inscrição inteira. Depois do envio, nada muda. | Período de inscrições do Cronograma |
| Em Etapa intermediária | **Não** | A Etapa analisa o que veio na inscrição. Só há exceções pontuais (3.3). | — |
| Depois da convocação | Sim | Lista própria por pessoa. Cada arquivo chega à comissão assim que é enviado. | Vencimento informado no ato de convocar, escolhido de um Evento do Cronograma ou digitado |
| Para a formalização | Sim, sem novo envio | O setor recebe os documentos que a presidência definiu, só das pessoas aceitas. | — |
| Com o Requerimento de Matrícula | Sim | Formulário de dados, sem anexo. Corre junto da convocação, com envio próprio. | O mesmo da convocação |

**Na composição**, cada documento tem o campo "Quando é pedido", com duas opções: *Na inscrição* e
*Na convocação* (`editais/models/documentos.py:75`). Também se define o Perfil, a modalidade, a
condição ("Exigido somente quando"), o modelo fornecido e se um documento da inscrição atende ao da
convocação. **O documento não se liga a Etapa, marco nem Evento do Cronograma.**
[Captura](auditoria-fluxo-documental-2026-12-23/06-composicao-do-documento.png).

### 3.3 O que já existe e se parece com "pedir documento no meio do certame"

- **Evidência de identidade** (specs 182 e 193): pedido individual de um PDF, ligado a um Evento do
  Cronograma, com pedido de complementação e histórico, **sem depender de convocação**
  (`coincidencias/models.py:106`). Só serve à coincidência de CPF.
- **Vídeo da autodeclaração** (spec 166): envio do candidato dentro do período de uma Etapa. Fica atrás
  da chave `VERIFICACAO_POR_VIDEO`, desligada por padrão, e a produção recusa subir com ela.
- **Passo da Etapa** (spec 171): mostra ao candidato, no portal, que uma Etapa espera algo dele.

O recurso aceita só texto, sem anexo.

## 4. Controle de entrega: 100 candidatos × 5 documentos

### 4.1 Anexado, enviado e completo são coisas diferentes?

| | Na inscrição | Na convocação |
|---|---|---|
| Arquivo anexado sem envio formal | Sim: rascunho | Não existe: cada arquivo já é recebido |
| Envio formal | "Enviar inscrição", só com todos os obrigatórios | Não há ato de "concluir a entrega" |
| Entrega incompleta | Só no rascunho | Sim, com contagem por pessoa |

### 4.2 O que a equipe consegue responder

| Pergunta | Na inscrição | Na convocação |
|---|---|---|
| Quem enviou e quem não enviou? | Sim: duas listas, "recebidas" e "em preenchimento" | Em parte: o total aparece, a lista não |
| Quem está completo ou incompleto? | Coluna "3 de 5" por linha | Frase em cada cartão; **sem total de completos** |
| Quais documentos cada um anexou? | Abrindo a pessoa | Abrindo a pessoa |
| Filtrar por situação documental? | **Não** (há nome, protocolo, CPF, Perfil e concorrência) | **Não** (só reordenar) |
| Relatório ou planilha da entrega? | **Não** | **Não** |

Na simulação da convocação, o painel dizia "84 com documento a conferir". Esse número somava 40
pessoas com tudo entregue e sem pendência, 30 com entrega parcial e 14 com o diploma devolvido ou
reenviado. Quem lê não tem como separar. O link do número leva ao **primeiro** cartão desse tipo, e não
a uma lista.

**Escala.** A tela da convocação mostra todos os convocados numa página só. Com 100, ela ficou com
1,3 MB e cerca de 42 mil pixels de altura (umas 46 telas), embora tenha respondido em 0,3 s. O problema
é de uso, e não de desempenho. A lista de inscrições é paginada de 25 em 25.
[Captura](auditoria-fluxo-documental-2026-12-23/07-conducao-com-100-convocados.png).

## 5. Conferência e validação

Existem **dois mecanismos distintos**, e a diferença importa:

| | Análise na Etapa (Mesa) | Conferência na convocação |
|---|---|---|
| Finalidade | Classificar ou eliminar | Formalizar a ocupação da vaga |
| Unidade do juízo | A inscrição inteira: nota, ou deferido e indeferido | Cada documento: conforme, pendente ou não se aplica |
| Motivo por documento | Não; vai em texto livre no parecer | Sim, obrigatório na pendência, e o candidato o lê |
| Pedir correção | **Não** | Sim, até o vencimento |
| Quem faz | Avaliador que recebeu a inscrição | Presidência ou membro alocado à conferência |
| Histórico | Conclusões preservadas; reabrir é da presidência | Versões do arquivo e conferências sucessivas, sem apagar nada |

**O exemplo do comprovante de residência no lugar do diploma:**

- *Na inscrição e na Mesa:* o sistema aceita o arquivo sem alertar o candidato nem a equipe, mesmo
  quando é o mesmo arquivo nos dois campos. O avaliador só pode indeferir a inscrição inteira e explicar no parecer.
  [Captura](auditoria-fluxo-documental-2026-12-23/05-mesa-da-etapa.png).
- *Na convocação:* o portal alerta o candidato quando ele escolhe o mesmo arquivo para dois
  documentos, sem impedir o envio. O conferente registra a pendência com o motivo, o candidato a vê
  no portal e reenvia.
  [Captura](auditoria-fluxo-documental-2026-12-23/13-portal-documento-pendente.png).

Dois cuidados que funcionaram na simulação: o sistema recusa "conforme" de quem não abriu o arquivo, e
recusa o aceite enquanto faltar documento obrigatório conferido.

**Prazo da correção.** É sempre o vencimento da convocação. Para dar mais tempo, a comissão usa
"Corrigir esta convocação", **pessoa por pessoa**. O caminho funciona até depois do vencimento, reabre
o envio e preserva o que já foi entregue.
[Captura](auditoria-fluxo-documental-2026-12-23/19-corrigir-o-prazo-de-uma-pessoa.png).

## 6. Comunicação com o candidato

| Evento | Existe? | Gatilho | Quem recebe | Considera a situação da pessoa? | Repetição | Histórico e falhas |
|---|---|---|---|---|---|---|
| Convocação publicada | **Sim, manual** | A comissão convoca e envia; ou publica a relação, conforme o Edital | Cada convocado | Sim: diz se há documentos e requerimento a enviar | Reenvio só por gesto | Sim, com nova tentativa |
| Abertura do prazo de envio | **Em parte** | Na convocação, é a própria mensagem, que inicia o prazo. Na inscrição, não há aviso | Convocados | Sim | Como acima | Como acima |
| Prazo perto do fim | **Não** | — | — | — | — | — |
| Envio concluído | **Em parte** | Automático **na inscrição**, com comprovante. Na convocação, só confirmação na tela | Quem enviou | Sim | Não repete se já foi aceito | Sim, na inscrição |
| Documento não aceito | **Sim, manual** | Botão "Avisar as pessoas com pendência" | Quem tem documento pendente | Sim: exclui quem já corrigiu, venceu ou teve desfecho | No máximo um por pessoa, por chamada, por dia | Sim, com até 3 tentativas |
| Prazo para correção | **Em parte** | Vai dentro do aviso anterior, que repete o vencimento | O mesmo | Sim | Como acima | Como acima |
| Prazo encerrado | **Não** | O portal passa a dizer que o prazo terminou | — | Sim, no portal | — | — |

Pontos a saber:

- **Registrar a pendência não envia nada.** Na simulação, o e-mail só saiu depois do botão e do
  despacho, que em produção roda a cada minuto. O e-mail nomeia o documento e o prazo; o motivo fica
  no portal.
- **O aviso de pendência não alcança quem não enviou nada.** Com 15 pessoas sem nenhum envio, nenhuma
  entrava na lista do botão.
- **Na véspera do vencimento, nenhum e-mail saiu**, com 97 convocações ainda sem resposta.
- **O registro do desfecho também não gera e-mail.** A `156` já o prevê, e ele ainda não tem código.
- **Relação com o Cronograma:** nenhum aviso é disparado por uma data. O vencimento pode ser escolhido
  de um Evento, e a mensagem o informa.
- **Abertura e leitura não são medidas**: o histórico diz que o servidor de correio aceitou a mensagem.

## 7. Simulação dos sete cenários

| Cenário | Durante o prazo | Depois do prazo | Resultado |
|---|---|---|---|
| 1. Tudo correto | Inscrição: comprovante na tela e por e-mail. Convocação: conferido e aceito | Ainda é possível conferir e aceitar | Funciona |
| 2. Incompleta | Inscrição: envio impedido, com a lista do que falta. Convocação: "3 a apresentar" | O portal lista o que ficou sem envio | Funciona, sem lembrete |
| 3. Nada enviado | O portal mostra o que falta e os dias restantes | O sistema aponta o não atendimento | Funciona, sem lembrete |
| 4. Documento trocado | Mesa: só parecer geral. Convocação: pendência com motivo | A pendência fica registrada | Completo só na convocação |
| 5. Anexou e não enviou | Só existe na inscrição. O rascunho diz "Todos os 5 documentos obrigatórios foram enviados" | A tela diz que a inscrição "não foi enviada" **e** que os documentos "foram enviados" | **Texto contraditório** |
| 6. Correção | Reenvio cria a versão 2 e volta à conferência. A comissão a vê no painel, sem e-mail | Envio recusado; só corrigindo a convocação | Funciona |
| 7. Convocado com requerimento | Documentos e requerimento na mesma página do portal | Os dois envios se encerram | **Aceite sem requerimento** |

## 8. Lacunas

### 8.1 Críticas

**L1 — O lote de não atendimento ignora os documentos entregues.**
A seleção olha só o vencimento e a existência de desfecho ou renúncia
(`convocacao/domain/alcance.py:67`). Das 97 pessoas atingidas na simulação:

| Situação da entrega | Pessoas |
|---|---|
| Tudo entregue, sem pendência, à espera da comissão | **41** |
| Tudo entregue, com um documento pendente | 11 |
| Entrega parcial | 31 |
| Nada entregue | 14 |

A tela lista nome e datas, sem a situação documental. "Minhas atividades" ainda põe "Registrar o não
atendimento de 97 convocações vencidas" **antes** de "Conferir os documentos de 82". Depois do clique, o
candidato que entregou tudo lê "o prazo terminou sem que ela fosse atendida", ao lado dos cinco
arquivos recebidos, marcados "não foi conferido antes do resultado". O código segue a regra escrita
(FR-878 da `050`): a mudança pede decisão. A mesma regra já foi revista, pela `156` e pela `208`, para
tirar do lote quem pediu para sair, com o argumento de que o lote registraria "um fato diferente do que
aconteceu". O argumento vale aqui.
[Tela do lote](auditoria-fluxo-documental-2026-12-23/17-lote-de-nao-atendimento.png) ·
[O que o candidato vê](auditoria-fluxo-documental-2026-12-23/18-portal-entregou-tudo-e-nao-atendeu.png).

**L2 — Aceite sem Requerimento de Matrícula.**
O aceite confere só os documentos (`convocacao/application/desfechar.py:376`), e a tela da convocação
não mostra a situação do requerimento: diz "Pronta para o desfecho". Aceita a pessoa, o portal informa
que "não é mais possível enviá-lo". A exportação de matrícula recusa a planilha inteira enquanto faltar
o requerimento de alguém da população (`matriculas/application/populacao.py:340`). O
único ato que a tela oferece para ela depois disso é registrar a desistência.
[Captura](auditoria-fluxo-documental-2026-12-23/20-matriculas-recusa-por-requerimento.png).

### 8.2 Funcionais

- **L3** — Sem lembrete antes do vencimento, na inscrição e na convocação.
- **L4** — Sem aviso, nem manual, a quem ainda não enviou ou enviou só parte.
- **L5** — Sem quadro de pessoas por documento, sem filtro por situação e sem planilha da entrega.
- **L6** — Sem comprovante da entrega na convocação, por e-mail ou PDF.
- **L7** — Sem pedido de documento ligado a uma Etapa, com prazo do Cronograma.
- **L8** — Na Mesa, sem marcação de qual documento está errado.
- **L9** — Prorrogação só uma a uma.

### 8.3 De interface e texto

- **L10** — No rascunho, "enviado" é usado para arquivo apenas anexado
  (`portal/templates/portal/_resumo_documentos.html:24`). Quem lê isso
  pode achar que já se inscreveu.
  [Captura](auditoria-fluxo-documental-2026-12-23/03-portal-rascunho-completo-depois-do-prazo.png).
- **L11** — "84 com documento a conferir" mistura entregas completas e parciais.
- **L12** — Os números do painel levam ao primeiro cartão, e não a uma lista filtrada.
- **L13** — Depois do vencimento, o painel continua dizendo "aguardando o candidato" e "aguardando o
  envio", embora o envio esteja fechado. Em "Minhas inscrições", o portal segue com "Convocação aberta".

### 8.4 Um operador que não configurou o Edital conseguiria trabalhar?

**Para conferir documentos, sim.** "Minhas atividades" leva à fila; a página da pessoa mostra a
instrução publicada, o próximo passo e a próxima pessoa. **Para acompanhar a entrega, não**: faltam o
quadro, o filtro e a separação entre completo e parcial. **Para encerrar o prazo, é perigoso** (L1).

O candidato entende bem a convocação: prazo com contagem de dias, o que falta, o que está em conferência
e o motivo da pendência. O ponto fraco dele é o rascunho da inscrição (L10).

### 8.5 Quem faz o quê

| Papel | Onde atua | O que pode |
|---|---|---|
| Gestor | Inscrições recebidas; convocação | Ler inscrições e documentos; gerir a comissão; conferir e conduzir |
| Presidência da comissão | Convocação; Minhas atividades | Convocar, conferir, avisar, registrar desfecho, definir o que vai ao setor |
| Membro alocado à conferência | Minhas atividades; documentos da convocação | Conferir e avisar pendências; não registra desfecho |
| Avaliador | Mesa da Etapa | Avaliar as inscrições que recebeu |
| Formalização | Documentos para formalização | Baixar o pacote das pessoas aceitas |
| Exportador de matrículas | Exportar para matrícula | Gerar a planilha do Registro Acadêmico |
| Candidato | Portal | Enviar, corrigir e acompanhar; desistir, só com a chave `RENUNCIA_A_VAGA`, desligada em produção |

## 9. Matriz de funcionalidades

| Funcionalidade | Inscrição | Etapa | Convocação |
|---|---|---|---|
| Configurar documentos no Edital | ✅ | ❌ | ✅ |
| Prazo ligado ao Cronograma | ✅ | ❌ | 🟡 informado ao convocar |
| Envio pelo candidato | ✅ | 🟡 só vídeo e evidência de CPF | ✅ |
| Envio formal distinto do anexo | ✅ | ❌ | ❌ |
| Ver entrega por pessoa | ✅ | ✅ | ✅ |
| Filtrar por situação documental | ❌ | ❌ | 🟡 só ordenar |
| Exportar a situação da entrega | ❌ | ❌ | ❌ |
| Conferir documento a documento | ❌ | ❌ | ✅ |
| Motivo por documento | ❌ | 🟡 no parecer | ✅ |
| Pedir correção e receber nova versão | ❌ | ❌ | ✅ |
| Histórico de versões e conferências | — | 🟡 das conclusões | ✅ |
| Comprovante por e-mail | ✅ | ❌ | ❌ |
| Aviso de documento não aceito | ❌ | ❌ | 🟡 por botão |
| Lembrete de prazo | ❌ | ❌ | ❌ |
| Aceite exige documentos conferidos | — | — | ✅ |
| Aceite exige o requerimento | — | — | ❌ |
| Pacote para o setor, com histórico | — | — | ✅ |

✅ implementada · 🟡 parcial · ❌ inexistente · — não se aplica

## 10. Recomendações

Nenhuma pede módulo novo. Todas partem de algo que já existe.

| # | Recomendação | Resolve | Reaproveita |
|---|---|---|---|
| **1** | Tirar do lote de não atendimento quem tem documento à espera da comissão, mostrar a situação da entrega de cada pessoa e pôr a conferência antes do não atendimento em "Minhas atividades" | L1 | A exclusão de quem renunciou, que já existe no mesmo lote, e a leitura documental da convocação |
| **2** | Mostrar a situação do requerimento na convocação e impedir, ou exigir ciência expressa de, um aceite sem ele. Definir a saída para quem já foi aceito | L2 | A trava que hoje exige os documentos conferidos |
| **3** | Trocar "enviados" por "anexados" no rascunho e dizer em destaque que a inscrição ainda não foi enviada | L10 | O texto atual |
| **4** | Lembrete automático antes do vencimento, só a quem tem algo a enviar ou corrigir | L3, L4 | Os avisos: fila, tentativas, histórico, limite diário e a nova checagem antes do envio |
| **5** | Quadro da entrega na convocação: totais de completos, parciais e sem envio, filtro, paginação e planilha | L5, L11, L12, L13 | A leitura documental já calculada por pessoa |
| **6** | Comprovante por e-mail quando a entrega da convocação fica completa | L6 | A confirmação da inscrição |
| **7** | Prorrogar o prazo de várias pessoas num gesto | L9 | "Corrigir esta convocação" |
| **8** | Marcar, na Mesa, quais documentos não atendem e por quê, sem abrir correção | L8 | O vocabulário da conferência da convocação |
| **9** | Pedir documento numa Etapa, com prazo de um Evento do Cronograma | L7 | O campo "Quando é pedido", o pedido de evidência da `182`, o passo da `171` e as versões e conferências da convocação |

**Ordem sugerida.** As três primeiras são pequenas e evitam dano: eu as faria antes do próximo certame
com convocação. A 4 e a 5 trazem o maior ganho de rotina. A 9 é a maior, e só vale começar se houver
Edital real que peça documento no meio do certame.

## 11. Decisões que dependem de você

1. **Lote de não atendimento:** sai do lote quem entregou **qualquer** documento ou só quem entregou
   **todos**? Recomendo qualquer um: a entrega parcial pede indeferimento fundamentado, e não "não
   atendeu". É também o que a tela já sugere para quem está na situação parcial (spec 152).
2. **Aceite sem requerimento:** impedir ou permitir com ciência registrada? Recomendo impedir quando o
   Edital pede o requerimento na convocação.
3. **Lembrete:** automático ou por botão, e com quantos dias de antecedência? Recomendo automático, uma
   vez, dois dias antes. Hoje o projeto declara lembrete fora do escopo dos e-mails da inscrição
   (`inscricoes/application/mensagem.py:12`), e isso precisaria ser revisto.
4. **Aviso de pendência:** continua por botão? Recomendo que sim. A comissão costuma conferir vários
   documentos da mesma pessoa, e o envio imediato geraria um e-mail por documento.
5. **Documento por Etapa:** algum Edital previsto precisa disso?

## 12. Capturas

Todas em [auditoria-fluxo-documental-2026-12-23/](auditoria-fluxo-documental-2026-12-23/), com pessoas
fictícias.

| Tela | Arquivo |
|---|---|
| Rascunhos vistos pela gestão | [01](auditoria-fluxo-documental-2026-12-23/01-gestao-inscricoes-em-preenchimento.png) |
| Inscrição recebida com o documento trocado | [02](auditoria-fluxo-documental-2026-12-23/02-gestao-inscricao-recebida-documento-trocado.png) |
| Comprovante da inscrição | [04](auditoria-fluxo-documental-2026-12-23/04-portal-comprovante-da-inscricao.png) |
| Minhas atividades do conferente | [08](auditoria-fluxo-documental-2026-12-23/08-minhas-atividades-do-conferente.png) |
| Conferência dos documentos de uma pessoa | [09](auditoria-fluxo-documental-2026-12-23/09-conferencia-dos-documentos.png) |
| Aviso de pendência por botão | [10](auditoria-fluxo-documental-2026-12-23/10-aviso-de-pendencia-por-gesto.png) |
| Histórico de avisos | [11](auditoria-fluxo-documental-2026-12-23/11-historico-de-avisos.png) |
| Portal: entrega parcial | [12](auditoria-fluxo-documental-2026-12-23/12-portal-entrega-parcial.png) |
| Portal: mesmo arquivo em dois campos | [14](auditoria-fluxo-documental-2026-12-23/14-portal-arquivo-repetido.png) |
| Portal depois do prazo | [15](auditoria-fluxo-documental-2026-12-23/15-portal-depois-do-prazo.png) |
| Minhas atividades depois do prazo | [16](auditoria-fluxo-documental-2026-12-23/16-minhas-atividades-depois-do-prazo.png) |
| Documentos no setor de formalização | [21](auditoria-fluxo-documental-2026-12-23/21-formalizacao.png) |

## 13. Estudos anteriores relacionados

- [Conferência, envio e análise documental](conferencia-envio-e-analise-documental.md) (25/09)
- [Matrícula e dossiê documental](auditoria-matricula-e-dossie-documental-2026-11-03.md) (03/11), que
  originou a conferência na convocação e a formalização
- [Notificações aos candidatos](auditoria-notificacoes-aos-candidatos-2026-10-09.md) (09/10)
- [E-mails do sistema](auditoria-dos-emails-2026-11-13.md) (13/11)
- [Convocação para participar de etapas](registro-convocacao-para-etapas-2026-10-09.md) (09/10)
