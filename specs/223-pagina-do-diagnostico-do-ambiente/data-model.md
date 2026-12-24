# Data Model: Diagnóstico do ambiente — a página do Administrador institucional

Uma tabela nova, na app `diagnostico` da `222`, e uma permissão nova. **A tabela não é append-only**
(D-016): a contagem `N de M` do provisionamento não muda com esta feature.

A leitura consolidada, as capacidades, o catálogo e o histórico **não são tabela**: são leitura do
que a `222` grava.

## 1. `MensagemDeTeste`

Uma linha por mensagem de teste pedida (FR-12544, FR-12547).

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `autor` | referência a pessoa | quem pediu. É também o único destinatário (FR-12537) |
| `pedida_em` | instante | índice, decrescente. É a data do envio e o início da validade |
| `referencia` | texto, 8 caracteres | o que a mensagem e a página mostram, para a pessoa reconhecer o teste. Não é segredo |
| `envio` | texto | `aceita` ou `nao-aceita` |
| `recusa` | texto, opcional | a classe da recusa, quando `nao-aceita`: `autenticacao`, `remetente`, `destinatario`, `conexao`, `tempo-esgotado` ou `outra` |
| `recebimento` | texto, padrão vazio | vazio (não informado), `caixa-de-entrada`, `lixo-eletronico` ou `nao-chegou` |
| `recebimento_em` | instante, opcional | quando o recebimento foi informado pela última vez |

**Restrições.**

- `envio`, `recusa` e `recebimento` só admitem os valores listados (restrição de banco).
- `recusa` preenchida exige `envio = nao-aceita`, e o contrário.
- `recebimento` preenchido exige `envio = aceita` e `recebimento_em` preenchido.

**O que a tabela não guarda:** o endereço de destino (FR-12550), o texto da mensagem, a resposta
crua do servidor de correio (D-006).

**Regras de gravação.**

- A linha é gravada **antes** do envio, sob a trava do limite, com `envio = nao-aceita` e a recusa
  `outra`, e atualizada com o desfecho real depois da resposta do servidor (D-008). Um processo que
  morra no meio deixa uma tentativa contada e não aceita, que é o lado seguro.
- O recebimento atualiza a linha no lugar. Cada registro grava um evento na trilha (FR-12548).

**Retenção.** A limpeza da `222` apaga as linhas com `pedida_em` anterior a 90 dias (FR-12560).

## 2. A situação dos degraus três e quatro

Derivada da **mensagem mais recente dentro da validade** de 7 dias (FR-12535, FR-12546). Não é
guardada.

| Estado | Degrau 3 — aceita pelo servidor | Degrau 4 — recebimento confirmado |
|---|---|---|
| O correio do ambiente não entrega mensagem | não configurado | não verificado |
| Nenhuma mensagem nos últimos 7 dias | não verificado, com a data da última | não verificado |
| A mais recente é `nao-aceita` | falha, com a classe da recusa | não verificado |
| A mais recente é `aceita`, sem recebimento | operacional | não verificado: aguarda quem pediu |
| `aceita`, `caixa-de-entrada` | operacional | operacional, nível "confirmado por pessoa" |
| `aceita`, `lixo-eletronico` | operacional | atenção |
| `aceita`, `nao-chegou` | operacional | falha |

**Vale a mais recente, e não a melhor.** Um teste aceito na segunda e um recusado na quarta dão
falha: é o estado de agora.

## 3. O limite e o intervalo

| Regra | Consulta | Valor |
|---|---|---|
| Limite de mensagens de teste (FR-12540) | linhas de `MensagemDeTeste` com `pedida_em` na última hora, de qualquer autor, aceitas ou não | 3 |
| Intervalo entre verificações pedidas (FR-12527) | a `ExecucaoDoDiagnostico` mais recente com `origem = pessoa` | 5 minutos |

As duas contagens são feitas sob trava consultiva de transação (D-008). Os valores são constantes
do código, ao lado das tolerâncias da `222`.

## 4. O que esta feature lê da `222`, sem tabela nova

| O quê | De onde | Uso |
|---|---|---|
| Leitura consolidada | `ExecucaoDoDiagnostico`, a última contínua e a última completa | a página e o relatório |
| O que pesa no veredito e em cada capacidade | a consolidação (D-003) | o veredito e os cartões |
| Textos "o que depende" e "o que fazer", e quem responde | o catálogo | as linhas fora de operacional |
| Origem e autor da execução | `ExecucaoDoDiagnostico.origem` e `.autor`, que esta feature é a primeira a preencher com "pessoa" | a identificação e o histórico |
| Mudanças de veredito da contínua | `ExecucaoDoDiagnostico`, comparando cada contínua com a anterior | o histórico (D-012) |

## 5. Os eventos na trilha de auditoria

Na tabela de auditoria que o sistema já tem, append-only. Escopo institucional, permissão
`ambiente:diagnosticar` (D-013).

| Operação | Agregado | Detalhe |
|---|---|---|
| `ambiente.verificacao_pedida` | a `ExecucaoDoDiagnostico` | o veredito e o conjunto |
| `ambiente.mensagem_de_teste` | a `MensagemDeTeste` | o desfecho do envio e a classe da recusa |
| `ambiente.recebimento_informado` | a `MensagemDeTeste` | a resposta |
| `ambiente.relatorio_gerado` | a emissão do relatório, que só existe como identificador | o resumo criptográfico do arquivo e o veredito |

Nenhum detalhe leva endereço de e-mail, evidência de verificação nem endereço de servidor.

## 6. A permissão

| Permissão | Papel | Escopo | Onde |
|---|---|---|---|
| `ambiente:diagnosticar` | Administrador institucional | institucional | `seguranca/acessos.py`, na lista do papel |

Nenhum papel novo, nenhuma tabela de acesso nova (FR-12500).

## 7. Configuração nova

Nenhuma variável de ambiente. A página não tem chave que a ligue ou desligue: quem a abre é quem tem
a permissão, e a permissão só chega com a autorização expressa (FR-12501).
