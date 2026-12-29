# Anexo C — Rastreabilidade dos e-mails, tipo a tipo

Leitura do código em `4c2ac6ef2`; as linhas marcadas «(reproduzido)» foram exercidas contra um
servidor de correio de mentira — ver [anexo B](perguntas.md). Caminhos relativos a
`backend/processo_seletivo/`.

A escada que o pedido propõe, e até onde o GPS sobe em cada tipo:

| Degrau | O GPS consegue provar? |
|---|---|
| A mensagem **deveria** ter sido gerada | Sim, pelo ato de negócio |
| Foi **gerada** | Só no regime A (o texto final fica gravado) |
| **Para qual endereço** | No regime A e na convocação individual; nos demais, infere-se |
| Envio **tentado** | Regime A: cada tentativa. Regime B: o último desfecho. Regime C: não |
| **Aceita** pelo servidor de correio | Regimes A e B |
| **Entregue** | **Nunca** |
| **Devolvida** | **Nunca** — nada lê a caixa do remetente |
| **Lida** | **Nunca**, e não deve |

## C.1 Regime A — a fila dos avisos

Treze origens (`avisos/domain/nomes.py:45-59`). Quem envia é `manage.py despachar_avisos`, no timer
de um minuto (`implantacao/systemd/ps-avisos.timer`), 60 por execução.

Modelos, todos append-only e sem rotina que os apague (`avisos/models.py`):

| Modelo | O que guarda |
|---|---|
| `Aviso` (`:92-142`) | Edital, origem, motivo, assunto e corpo **finais**, quem pediu, quando, correlação |
| `DestinatarioDoAviso` (`:326-374`) | inscrição ou membro, convocação, elegibilidade, **endereço congelado** |
| `TentativaDeEnvio` (`:398-405`) | número, início |
| `ResultadoDaTentativa` (`:418-431`) | resultado, instante, `detalhe_tecnico` (classe e código SMTP) |
| `InterrupcaoDoAviso` (`:444-450`) | motivo, quem, quando |

Resultados: aceita, falha temporária (4xx), falha definitiva (5xx), indeterminada (queda ou tempo
esgotado no meio — nunca se repete sozinha). Três tentativas, com espera de 5 e 15 minutos, só para
a temporária; depois de 24 h, "expirado sem envio" (`config/settings/base.py`, bloco `AVISOS_*`).

**O que a tela mostra** — `/gestao/avisos/<id>` (`interface/templates/interface/aviso.html:64-91`):
protocolo, nome, situação, **quantidade** de tentativas e o texto. **O que ela não mostra, e o banco
tem**: o endereço usado, o instante de cada tentativa e o código SMTP da recusa. (reproduzido)

**Conexão que não abre**: nenhuma tentativa é gravada (`avisos/application/despacho.py:503-509`); o
destinatário fica "pendente" até expirar. Correio fora do ar e timer parado têm a mesma aparência no
aviso; a diferença está no Diagnóstico do ambiente.

| Origem | Reenvio pela tela | Onde mais aparece |
|---|---|---|
| Resultado (`066`) | do aviso inteiro: falhas, ou justificado | publicações do marco |
| Chamada (`066`) | idem, só gestão da comissão | convocação do marco |
| Passo (`171`) | idem | — |
| Convocação — carta (`214`, `231`) | **pessoa a pessoa**, na página da convocação | página da pessoa, com frase clara |
| Pendência (`134`) | não; novo pedido no dia seguinte | página da pessoa; **única com o resultado também na trilha** |
| Desfecho (`156`) | **nenhum** | página da pessoa; sem endereço, nada é gravado |
| Lembrete (`213`) | **nenhum** | página da pessoa, inclusive por que não saiu |
| Recebimento (`213`) | **nenhum** | só a lista de avisos do Edital |
| Agenda (`167`) | pessoa a pessoa, só falha ou expirado | tela da agenda |
| Programação de quem avalia (`179`) | idem | tela da agenda |
| Suspensão e retomada (`194`) | do aviso inteiro | lista de avisos |
| Coincidência de CPF (`182`) | na tela do caso, com justificativa; **reusa o endereço antigo** | tela do caso |

Para onde vai: a credencial **principal** da pessoa e, na falta, o e-mail da inscrição
(`identidade/application/endereco.py:16-25`). A ficha da inscrição mostra só o e-mail da inscrição
(`inscricao_detalhe.html:18`): se a pessoa trocou o principal, quem atende lê o endereço antigo.

## C.2 Regime B — síncronas, com algum registro

| Mensagem | Registro | Antes ou depois do envio | Falha | Reenvio | Quem vê |
|---|---|---|---|---|---|
| **Código de acesso** (seis finalidades) | `DesafioDeAcesso.envio` | Linha antes; `envio` depois. Fica `""` se o processo morrer no meio | Capturada; log com `code`, sem endereço | Só a própria pessoa, com os limites | Ninguém, individualmente. Agregado da última hora no Diagnóstico. **Apagada na madrugada** |
| **Confirmação da inscrição** (`181`) | Trilha, `CONFIRMAR_POR_EMAIL`, tentativa e resultado, **sem endereço nem motivo** | Depois | `logger.exception`, texto livre, com a pilha | **Só a titular**, no comprovante, com 1 minuto de intervalo | A titular. **A gestão não vê.** Agregado de 24 h no Diagnóstico |
| **Convocação individual** (`019`, `121`) | `ComunicacaoEmitida`: destinatário, `enviado_em`, ENVIADA ou FALHA, `detalhe_tecnico` em texto livre; **não guarda o texto** | Reserva antes, grava depois | "Classe: falha na emissão", sem código SMTP; o prazo não começa | Pelas mesmas telas | Página da pessoa e histórico: a data. O endereço, em tela nenhuma |
| **Convite da central** (`233`) | `ConviteParaAcompanhar.enviado_em` — a **última** aceitação | Convite antes | Só log, sem `code`. Reenvio que falha não altera a data anterior: a tela segue dizendo "Enviado em" | Tela "quem acompanha" | Quem gere a comissão |
| **Mensagem de teste** (`224`) | `MensagemDeTeste`: envio, **recusa estruturada** (autenticação, remetente, destinatário, conexão, tempo esgotado, outra) e o recebimento informado à mão | Linha antes | Estruturada | 3 por hora | Administrador institucional. 90 dias |

A mensagem de teste é o único envio do GPS com **motivo de recusa estruturado** — e o único em que
alguém declara se chegou. É o molde para os demais.

## C.3 Regime C — sem registro

| Mensagem | Disparo | O que sobra |
|---|---|---|
| Mudança de credencial | `portal/views.py:2072`, `:2138` | Log, só na falha |
| Aviso de cancelamento da inscrição (`190`) | `portal/cancelamento.py:178` | Log, só na falha; a pessoa não sabe se saiu |
| Recibo da renúncia (`208`) | `portal/renuncia.py:222` | Log, e uma marca na **sessão** da pessoa |
| Renúncia sem efeito (`208`) | `interface/views.py:13865-13872` | Log, e um aviso momentâneo a quem decidiu |
| Abertura de caso de CPF, à equipe (`182`) | `coincidencias/application/notificacoes.py:82-115` | Log, com `code` |

São as mensagens que acompanham atos **irreversíveis** do candidato. O ato fica gravado; a prova de
que ele foi avisado, não.

## C.4 O que mudou desde 13/11 e 24/12

| Achado | Hoje |
|---|---|
| Em 13/11 eram 5 situações de envio em 4 módulos | São 17 em 7 |
| `L-02` (24/12): o pedido de código "não diz se saiu" | **Resolvido em parte** pela `222`: campo `envio`. Segue sem motivo, sem tela individual, e some na madrugada |
| `L-02`: nada verifica o correio | **Resolvido**: sondas, página, mensagem de teste, `ps-verificar` |
| O alerta operacional usa o mesmo SMTP que ele vigia | **Continua** (`implantacao/sbin/ps-alerta:9`) |
| `L-16`: falhas de envio sem código estruturado | **Continua na maior parte.** Têm `code`: código de acesso, CPF à equipe, mensagem de teste. Não têm: confirmação, convocação, credencial, cancelamento, renúncia, convite, despacho |

## C.5 O correio institucional e o limite do que se prova

O GPS entrega a mensagem ao servidor de correio do Ifes e recebe uma resposta. Daí em diante, o que
acontece — fila, entrega ao provedor do candidato, pasta de spam, devolução — é do servidor de
correio, e o GPS não vê. Três coisas, em ordem de custo, encurtam essa distância:

1. **Guardar o `Message-ID` e a resposta do servidor em cada envio.** É o que o setor de correio
   pede para rastrear uma mensagem nos registros dele. Hoje o GPS não guarda nenhum dos dois.
2. **Um endereço de devolução que alguém leia.** Com `Return-Path` próprio, a devolução chega a uma
   caixa; uma rotina que a leia transforma "aceita" em "devolvida" para o endereço certo. Depende do
   correio do Ifes aceitar esse remetente e de quem cuide da caixa.
3. **Confirmação de entrega** (DSN) só existe se o servidor do Ifes a oferecer e o do destinatário
   colaborar; não se deve prometer.

Confirmação de leitura não se busca: exige rastreador na mensagem, e isso é exposição
desnecessária de quem se candidata.
