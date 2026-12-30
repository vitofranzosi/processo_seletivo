# Feature Specification: O serviço de IA institucional, pela interface

**Feature Branch**: `claude/252-servico-de-ia-1a`, `-1b` e `-1c`, um PR cada, empilhados

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, a partir do [estudo](../../doc/estudo-servico-de-ia-institucional-2026-12-30.md) e do
[protótipo](../../doc/estudo-servico-de-ia-institucional-2026-12-30/prototipo.html).

**Input**: o Ifes tem GPUs próprias e serve modelos abertos por um LiteLLM. O usuário quer configurar, testar e operar a integração
inteira pela administração do GPS, sem terminal, sem editar arquivo e sem reiniciar serviço.

> Faixa: FR-15600 a FR-15642, SC-8600 a SC-8606, UX-4500 a UX-4502. Tetos medidos na `main` em `fe241998a`: FR-15532, SC-8503, UX-4401.

## As decisões do usuário (30/12/2026)

1. A chave de API fica cifrada no banco, com chave de cifra independente da `DJANGO_SECRET_KEY`, criada uma vez pela implantação.
2. O LiteLLM é o único caminho de inferência em produção. Os adaptadores do Ollama e do OpenRouter ficam para desenvolvimento e avaliação.
3. Mudança inesperada na instalação ou no modelo suspende o assistente até nova conferência. Indisponibilidade da IA não afeta o resto do GPS.
4. O e-mail continua o canal oficial, e o assistente é auxiliar de consulta. Estudo à parte, sem mudar texto normativo nesta entrega.
5. Os critérios SC-551 a SC-554 da `071` são a referência inicial da avaliação.
6. A experimentação dentro da administração tem o protótipo refinado e apresentado antes de ser implementada.

## Fora do escopo

- a abertura pública em produção e o registro dos doze requisitos;
- a experimentação (decisão 6), que vira entrega própria depois do protótipo;
- rodar a avaliação dos 95 casos;
- cadastro de vários provedores, modelo por função, painel de consumo, troca automática de serviço.

## User Scenarios

### US1 — Configurar o serviço (P1)

O Administrador institucional informa o endereço e a chave, escolhe o modelo entre os que a chave alcança e roda a conferência. Aprovado,
ele passa a usar o modelo, com motivo.

1. **Given** nada configurado, **When** ele informa endereço e chave válidos, **Then** vê os modelos de conversa que a chave alcança.
2. **Given** uma chave recusada, um serviço fora do ar ou um endereço não autorizado, **Then** a página diz qual dos três foi e o que fazer, e a
   chave digitada não volta na página.
3. **Given** a conferência aprovada, **When** ele confirma com motivo, **Then** a próxima pergunta já vai a esse modelo, sem reinício.
4. **Given** uma configuração em uso, **When** ele configura outra e ela reprova ou é abandonada, **Then** a que estava em uso continua.

### US2 — Trocar a chave (P1)

1. **Given** um serviço em uso, **When** ele cadastra outra chave e o serviço a aceita, **Then** ela vale na próxima pergunta, e a anterior é apagada.
2. **Given** a chave nova recusada, **Then** a atual continua valendo.

### US3 — O modelo muda no servidor (P1)

1. **Given** o assistente atendendo, **When** responde uma instalação que a conferência não viu, **Then** a resposta é descartada, o assistente
   fica suspenso, nenhuma pergunta nova chega ao modelo, e a página do administrador diz por quê e oferece conferir de novo.
2. **Given** o assistente suspenso, **Then** as perguntas sugeridas, a página pública e o resto do GPS seguem funcionando.

### US4 — Conversar em homologação (P1)

1. **Given** o serviço configurado pela interface e nenhuma variável `ASSISTENTE_*`, **When** ele habilita um Edital, **Then** um visitante
   conversa na página pública daquele Edital com o modelo do Ifes.

### US5 — O diagnóstico conhece o serviço (P2)

1. **Given** o assistente habilitado e o serviço fora do ar, **When** o diagnóstico roda, **Then** ele diz "atenção", com o que fazer, e o veredito não
   passa a comprometido por isso.

## Functional Requirements

### A conexão

- **FR-15600**: MUST existir uma conexão institucional de IA, num app próprio, que qualquer função possa usar sem recadastrar. O Assistente do
  Edital é o primeiro consumidor. O app MUST NOT importar nenhum consumidor.
- **FR-15601**: O serviço vigente MUST ser lido a cada uso, sem reinício: a última configuração gravada pela interface; na falta dela, e só fora de
  produção, a do ambiente. MUST NOT haver troca automática de um para outro.
- **FR-15602**: Em produção, `ASSISTENTE_SERVICO` declarado MUST impedir a inicialização, nomeando a variável: o serviço se configura pela interface.
- **FR-15603**: Todo pedido ao serviço MUST recusar redirecionamento, em todos os adaptadores. A credencial MUST NOT chegar a outro destino.
- **FR-15604**: O destino MUST ser `https`, com certificado válido, num endereço terminado em `ifes.edu.br` ou num que a implantação autorize em
  `IA_DESTINOS_AUTORIZADOS`. Endereço com credencial, consulta ou fragmento MUST ser recusado. Destino não autorizado MUST NOT receber nada.
- **FR-15605**: `http` só MUST valer fora de produção e para origem autorizada por extenso. MUST NOT haver opção de ignorar certificado.
- **FR-15606**: A resposta MUST ter tamanho máximo de leitura.

### O adaptador do LiteLLM

- **FR-15607**: Todo pedido de conversa MUST pedir que não haja substituto, que a resposta não venha do cache nem vá para ele, e que a pergunta não seja
  registrada.
- **FR-15608**: O adaptador MUST ler dos cabeçalhos a instalação que respondeu, o servidor dela e se houve substituto.
- **FR-15609**: As falhas MUST distinguir chave recusada, modelo não liberado, limite de uso, limite de gasto, tempo, formato não aceito, redirecionamento e
  indisponibilidade. A mensagem MUST NOT repetir o corpo enviado, o recebido, os cabeçalhos nem a chave.
- **FR-15610**: Nenhuma retentativa e nenhuma troca de serviço, como nas FR-1499 e FR-1505 da `071`.

### A chave

- **FR-15611**: A chave de API MUST ser gravada só cifrada. A chave de cifra MUST vir de um arquivo da instalação, fora do banco, do repositório e do
  backup do banco, e MUST NOT ser a `DJANGO_SECRET_KEY`.
- **FR-15612**: A implantação MUST criar esse arquivo sozinha quando ele não existir, e MUST NOT sobrescrevê-lo. Ele aceita mais de uma linha: a primeira
  cifra, todas decifram.
- **FR-15613**: Perdido ou trocado o arquivo, a página MUST dizer que a chave precisa ser cadastrada de novo. Nada mais do GPS MUST falhar por isso.
- **FR-15614**: Uma chave MUST valer só para a origem em que foi cadastrada. Mudar o endereço MUST exigir digitá-la de novo.
- **FR-15615**: A chave MUST NOT aparecer, nem em parte, em página, resposta, log, trilha, histórico, mensagem de erro ou relatório de erro, inclusive
  o da depuração.
- **FR-15616**: Substituída, abandonada ou retirada, a chave MUST ser apagada do banco.

### A configuração

- **FR-15617**: Cada configuração vigente MUST ser um registro append-only, com autor, instante, motivo, endereço, modelo, instalações conferidas e limites. A
  chave MUST NOT ir nele.
- **FR-15618**: Uma configuração MUST só passar a valer com a conferência aprovada e o motivo. Até lá, a que estava em uso continua.
- **FR-15619**: Configurar, conferir e trocar a chave MUST exigir `ia:administrar`, do Administrador institucional, pela entrada institucional. A
  permissão MUST NOT conferir nenhuma outra capacidade.
- **FR-15620**: Todo ato MUST ir à trilha, na mesma transação.
- **FR-15621**: O administrador MUST poder mudar, com motivo, a espera máxima, de 10 a 110 segundos, e as perguntas simultâneas, de 1 a 3. Os parâmetros de geração
  MUST aparecer só para leitura.

### A conferência

- **FR-15622**: A conferência MUST ter seis itens: formato, leitura de um Edital inteiro, contagem do texto, mesmo modelo, processamento no Ifes e tempo.
- **FR-15623**: Ela MUST usar só texto fictício, e MUST rodar em pedidos separados, cada um com no máximo uma conversa com o modelo.
- **FR-15624**: O formato MUST ser provado por comportamento: a resposta obedece ao esquema mesmo quando a pergunta induz a sair dele.
- **FR-15625**: A leitura MUST ser provada com um texto que enche o contexto configurado, com uma informação no começo e outra no fim. A primeira prova
  MUST ser a da capacidade declarada, até 131.072 tokens; sem declaração, ou se ela não passar, os degraus de 131.072, 98.304, 65.536, 49.152 e
  32.768. MUST valer só o que foi lido: texto que não encheu o contexto prova menos. O limite da resposta MUST NOT ser lido como contexto. Abaixo de
  24.576, o modelo é reprovado.
- **FR-15626**: Cada item MUST terminar em aprovado, reprovado ou não comprovado. O que o serviço não informa MUST ficar "não comprovado", e nunca aprovado.
- **FR-15627**: MUST impedir o uso: formato, leitura ou tempo reprovados; substituto; processamento informado fora do Ifes. "Não comprovado" não impede, e a página MUST
  dizê-lo antes da confirmação.
- **FR-15628**: A página MUST dizer o que o GPS não consegue verificar: a revisão dos pesos do modelo, o que acontece depois do LiteLLM e o registro das perguntas nele. MUST
  aceitar o registro de quem na infraestrutura confirmou isso.
- **FR-15629**: Modelo reprovado MUST vir com um recado técnico pronto para a equipe do serviço, sem a chave.
- **FR-15630**: Aprovado MUST NOT ser apresentado como qualidade das respostas.

### A contagem de tokens

- **FR-15631**: Os tokenizers dos modelos conhecidos MUST vir com o sistema. A conferência MUST reconhecer qual serve, comparando com a contagem do serviço em dois tamanhos de texto: o que ele acrescenta por chamada é fixo, e a diferença de vocabulário cresce com o texto.
- **FR-15632**: Sem tokenizer que sirva, a contagem MUST ser estimada pela proporção medida na conferência, com margem que cubra a variação, e só fora de produção. A
  página MUST dizer "estimada". Em produção, o modelo é reprovado. *Emenda a FR-1479 da `071`, que não admitia estimativa.*

### A suspensão

- **FR-15633**: Resposta de instalação fora das conferidas, com substituto, com nome de modelo que a conferência não viu, ou sem a identificação que ela viu, MUST ser descartada e MUST suspender o serviço.
- **FR-15634**: Suspenso, o serviço MUST NOT receber pergunta. Só uma nova conferência aprovada o retoma.
- **FR-15635**: Chave recusada e indisponibilidade MUST NOT suspender: cada pergunta termina no estado explícito, e o serviço volta sozinho.
- **FR-15636**: Falha ou suspensão da IA MUST NOT impedir nenhuma outra página ou ato do GPS.
- **FR-15637**: A identificação da instalação MUST NOT ser apresentada como prova de que os pesos não mudaram.

### A página

- **FR-15638**: A página "Assistente do Edital" MUST abrir com a situação e o próximo passo, e reunir o serviço, quem pode usar, os requisitos da abertura e o histórico. MUST NOT haver
  item novo no menu.
- **FR-15639**: Abrir a página MUST NOT chamar o serviço.
- **FR-15640**: A lista dos requisitos MUST dizer que o `RA-10` está cumprido.

### O diagnóstico

- **FR-15641**: O Diagnóstico do Ambiente MUST ter a verificação do serviço de IA: importante, opcional, contínua, sem chamar o modelo. Sem frente habilitada ou sem configuração da
  interface, "não se aplica".
- **FR-15642**: Os registros de conferência MUST ser excluídos depois de 90 dias, pela limpeza que já existe.

## Experiência

- **UX-4500**: A configuração são três passos: conexão, modelo e conferência. O administrador digita o endereço e a chave, e escolhe o modelo.
- **UX-4501**: Nenhum texto principal usa nome de variável, código HTTP ou nome de cabeçalho. Eles ficam no recado técnico e nos detalhes recolhidos.
- **UX-4502**: Sem script, a conferência avança por um botão a cada item.

## Success Criteria

- **SC-8600**: Com um serviço simulado e nenhuma `ASSISTENTE_*`, o percurso inteiro passa no navegador: conectar, escolher, conferir, usar, habilitar um Edital e conversar como visitante.
- **SC-8601**: Uma chave plantada aparece zero vezes em página, log, trilha, banco em claro e mensagem de erro, em cada falha e em cada passo.
- **SC-8602**: Num redirecionamento, o segundo destino recebe zero pedidos, nos três adaptadores.
- **SC-8603**: Com outra instalação respondendo, zero respostas dela aparecem, e a pergunta seguinte faz zero chamadas.
- **SC-8604**: Uma configuração reprovada ou abandonada não muda a que está em uso.
- **SC-8605**: A estimativa de tokens, medida nos Editais do corpus, nunca conta menos do que o tokenizer real além da margem declarada.
- **SC-8606**: No LiteLLM do Ifes, o usuário faz o percurso do SC-8600 sem terminal. *Humano.*

## O que muda nas outras specs

| Spec | O que muda |
|---|---|
| `170` | FR-7500, FR-7501, FR-7502, FR-7505 e FR-7513: a configuração se administra pela interface, a conferência vira um botão, e produção não lê o serviço do ambiente |
| `071` | FR-1479, a estimativa fora de produção; FR-1499, a instalação que respondeu no lugar do nome; FR-1503, externo é o destino, e não o nome |
| `073` | a configuração do Ollama no guia passa a ser só do desenvolvimento |
| `222` | a verificação do serviço de IA, que ela tinha deixado de fora |

## Referência da avaliação (decisão 5)

SC-551 a SC-554 da `071` servem como estão. Antes de rodar, três ajustes: o SC-555 diz "no Ollama, na L4", e passa a ser "no serviço institucional, com o modelo e a configuração que vão
atender"; o roteiro de carga só aceita o Ollama; e a nota de uma avaliação vale para o modelo avaliado, de modo que trocá-lo pede outra.
