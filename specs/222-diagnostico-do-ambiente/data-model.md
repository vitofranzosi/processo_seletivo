# Data Model: Diagnóstico do ambiente — o núcleo de verificações

Duas tabelas novas, na app `diagnostico`, e um campo novo numa tabela que já existe. **Nenhuma é
append-only** (D-006): a contagem `N de M` do provisionamento continua em 98.

O catálogo de verificações e as capacidades **não são tabela**: são código (D-003).

## 1. `ExecucaoDoDiagnostico`

Uma passada do diagnóstico (FR-12453).

| Campo | Tipo | Regra |
|---|---|---|
| `id` | UUID | chave |
| `conjunto` | texto | `continua` ou `completa` |
| `origem` | texto | `comando`, `rotina` ou `pessoa` |
| `autor` | referência a pessoa, opcional | Só quando a origem é `pessoa`. Esta feature nunca o preenche: é da interface |
| `iniciada_em` | instante | índice, decrescente |
| `duracao_ms` | inteiro | |
| `ambiente` | texto | `producao` ou `desenvolvimento` |
| `versao` | texto | o commit lido, ou vazio |
| `veredito` | texto | `pronto`, `pronto-com-ressalvas`, `nao-comprovado` ou `comprometido` |
| `capacidades` | estruturado | lista de `{codigo, situacao}`, as oito |
| `resultados` | estruturado | lista de resultados, no formato de `contracts/saidas.md`, §1.3 |

**Restrições.**

- `conjunto`, `origem` e `veredito` só admitem os valores listados (restrição de banco).
- `autor` preenchido exige `origem = pessoa`, e o contrário (restrição de banco).
- Índice em (`conjunto`, `iniciada_em` decrescente): é a única consulta — a última de cada
  conjunto.

**Como é lida.**

- O endereço de monitoramento lê a última `continua` (FR-12461).
- A leitura consolidada — do comando com resultado já gravado e, depois, da página — junta a
  última `continua` e a última `completa`: para cada verificação, vale o resultado mais recente.
  O que venceu vira "não verificado", e o veredito é refeito pela função da consolidação (D-007,
  FR-12455).

**Retenção.** A limpeza apaga as execuções com mais de 90 dias (FR-12454). As duas mais recentes de
cada conjunto nunca são apagadas, qualquer que seja a idade.

**O que nunca entra** em `resultados`: segredo, dado pessoal, conteúdo de arquivo de candidato,
identificador de documento ou de inscrição (FR-12403, FR-12404).

## 2. `ExecucaoDeRotina`

Uma linha por rotina agendada, atualizada no lugar (FR-12434).

| Campo | Tipo | Regra |
|---|---|---|
| `rotina` | texto | chave; um dos códigos abaixo |
| `iniciada_em` | instante | da execução mais recente |
| `concluida_em` | instante | da execução mais recente |
| `desfecho` | texto | `sucesso` ou `falha`, da execução mais recente |
| `resumo` | texto, até 200 | Quantidades e classes de erro. Sem dado pessoal e sem segredo |
| `ultimo_sucesso_em` | instante, opcional | não muda quando a execução falha |
| `registrada_desde` | instante | o primeiro registro da rotina; não muda depois. É a referência da rotina que roda e nunca teve sucesso |

**Os códigos de rotina**, com o comando que grava:

| Código | Comando | Quando "não se aplica" |
|---|---|---|
| `despacho-dos-avisos` | `despachar_avisos` | avisos desligados |
| `eventos-de-conversao` | `enviar_eventos_ao_ifes_ads` | integração desligada |
| `limpeza` | `limpar_registros_expirados`, na app `seguranca` | nunca |
| `base-de-cep` | `carregar_ceps` | nenhuma base carregada |

A verificação contínua não tem linha aqui: o registro dela é a `ExecucaoDoDiagnostico` mais
recente do conjunto `continua`.

**Regras de gravação.**

- Grava-se **ao terminar**, com sucesso, sem trabalho ou com falha (FR-12434). Uma execução que
  não obteve a trava da própria rotina também grava: ela rodou, e o temporizador está vivo.
- `carregar_ceps --se-mudou` com o mesmo arquivo grava sucesso, com o resumo "arquivo sem
  mudança". Hoje essa execução não deixa rastro.
- A gravação é uma instrução só, de inserir ou atualizar, fora da transação do trabalho da rotina.
  Uma exceção nela é registrada em log e engolida (FR-12435).
- Rotina desligada por configuração **não grava**: o comando sai antes.

**Como a situação é derivada** (FR-12437, FR-12438):

| Estado da linha | Situação |
|---|---|
| A rotina está desligada | não se aplica |
| Não há linha | não verificado |
| `ultimo_sucesso_em` dentro da tolerância de atenção, e `desfecho = sucesso` | operacional |
| `ultimo_sucesso_em` dentro da tolerância de atenção, e `desfecho = falha` | atenção |
| `ultimo_sucesso_em` além da tolerância de atenção | atenção |
| `ultimo_sucesso_em` além da tolerância de falha | falha |
| `ultimo_sucesso_em` nulo: vale a idade de `registrada_desde`, pelas mesmas tolerâncias | atenção ou falha |

## 3. `DesafioDeAcesso.envio` (app `identidade`)

O desfecho do envio do código (FR-12429, D-012).

| Campo | Tipo | Valores |
|---|---|---|
| `envio` | texto, até 12, padrão vazio | vazio (ainda não se sabe), `aceito`, `nao-enviado` |

- Gravado depois da chamada ao correio, por quem pediu o envio.
- O pedido recusado por limite, que não gera código, fica com o campo vazio e **não conta** como
  pedido na verificação.
- Apagado com o pedido, pela limpeza.

**A leitura da verificação `entrada-dos-candidatos`**, sobre os pedidos da última hora com a
finalidade de entrar:

| Número | Como se conta |
|---|---|
| pedidos | `envio` diferente de vazio |
| aceitos pelo servidor | `envio = aceito` |
| não enviados | `envio = nao-enviado` |
| entradas concluídas | `envio = aceito` e `consumido_em` preenchido |

## 4. O que não é tabela

| Coisa | Onde mora | Por quê |
|---|---|---|
| Catálogo de verificações | `diagnostico/catalogo.py` | É regra (D-003) |
| Dependência das capacidades | `diagnostico/catalogo.py`, conferida contra o contrato | É regra (D-018) |
| Tolerâncias e limites | `diagnostico/domain/tolerancias.py` | É regra (D-003) |
| Evidências da infraestrutura | arquivos, fora do banco | A aplicação só lê (D-008) |
| Versão implantada | arquivo `REVISION` | A implantação já grava (D-011) |

## 5. Configuração nova

| Variável | Padrão | Uso |
|---|---|---|
| `DIAGNOSTICO_EVIDENCIAS_DIR` | vazio | O local das evidências. Vazio, as quatro são "não verificado" |
| `DIAGNOSTICO_VOLUMES` | vazio | Caminhos a mais para a verificação de espaço, separados por vírgula. A raiz dos documentos e a área temporária entram sempre |
| `VERSAO_ARQUIVO` | `REVISION` ao lado de `backend/` | Onde ler a versão |

Nenhuma das três é exigida na subida de produção: faltando, a verificação correspondente diz o que
falta, que é para isso que ela existe.
