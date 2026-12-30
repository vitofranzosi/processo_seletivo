# Estudo: o serviço de IA do Ifes no GPS

*30/12/2026, sobre a `main` em `b7d62f5b4`. Rodada de diagnóstico e proposta: nada do produto foi alterado.
O LiteLLM do Ifes não foi acessado. O que se afirma sobre o LiteLLM vem da documentação e do código público
da versão 1.116.0, e precisa ser confirmado na instalação do Ifes.*

> **Decidido pelo usuário em 30/12/2026.** Chave cifrada no banco, com chave de cifra **independente** da `DJANGO_SECRET_KEY`, criada
> uma vez pela implantação; LiteLLM como único caminho de produção; suspensão quando o modelo muda; e-mail preservado como canal
> oficial; critérios da `071` como referência. A implementação é a [`252`](../specs/252-servico-de-ia-institucional/spec.md), e onde os
> dois divergem vale a spec.
>
> **Corrigido na implementação:** 32 mil tokens de contexto não bastam para todo Edital. O 91/2026 ocupa 19,6 mil, e o 92/2026, 80,7 mil.
> O GPS usa o maior contexto que o serviço provar, até 128 mil.

Protótipo navegável, com dados fictícios: [prototipo.html](estudo-servico-de-ia-institucional-2026-12-30/prototipo.html).

## 1. A resposta curta

- **Dá para administrar tudo pela interface.** O caminho recomendado não pede edição de arquivo nem reinício,
  desde que o serviço atenda em `https`, num endereço do Ifes.
- **Hoje o LiteLLM não funciona em produção.** O sistema só aceita `ollama` ali, e o adaptador do Ollama fala outra língua.
- **Cadastrar a chave não abre o assistente aos candidatos.** Dos 12 requisitos, um está cumprido, nenhum é cumprido só
  pela integração, e sete dependem de decisão institucional.
- **Em homologação o caminho é curto.** Lá, a página pública já abre pela interface, sem os 12 requisitos. Terminada
  a primeira entrega, você conversa como candidato com o modelo do Ifes.

## 2. O que existe e o que impede

### O que se aproveita

| Peça | Origem | Situação |
|---|---|---|
| Fontes do Edital, montagem da pergunta e conferência da resposta | `070`, `071` | Prontas. Não dependem de qual serviço responde |
| Uma porta única para o modelo, com dois adaptadores | `071` | Pronta. Recebe um terceiro adaptador |
| Página "Assistente do Edital", permissão, motivo, histórico e trilha | `170` | Pronta. É a base da evolução |
| Painel do candidato na página da seleção | `074` | Pronto. Fechado em produção pelo código |
| Matriz de avaliação, com 95 casos | `071` | Pronta. Nunca rodou inteira contra um modelo do Ifes |
| Verificações com situação, validade e "o que fazer" | `222`, `224` | Prontas. O serviço de IA ficou fora delas de propósito |

### O que impede o LiteLLM em produção

| Impedimento | Onde está |
|---|---|
| Produção recusa qualquer serviço que não se chame `ollama` | `backend/config/settings/production.py:261` |
| Não há adaptador para o LiteLLM. O do OpenRouter envia campos próprios do OpenRouter | `duvidas/infrastructure/inferencia/` |
| A configuração é lida do ambiente quando o processo sobe | `backend/config/settings/base.py:532` em diante |
| O contador de tokens exige biblioteca e arquivo que a instalação não leva | `implantacao/sbin/ps-construir:26`, `Dockerfile:43` |
| Os cabeçalhos da resposta são descartados, e é neles que o LiteLLM diz quem respondeu | `inferencia/__init__.py:131` |

### Três achados que mudam o desenho

1. **A chave pode ir parar em outro servidor.** Se o serviço responder com um redirecionamento, o GPS o segue e manda a
   chave junto. Reproduzi com dois servidores locais: o segundo recebeu a chave, no GET e no POST. O cliente do ifes-ads
   já recusa redirecionamento; o da IA, não. Vale também para o OpenRouter de hoje.
2. **"Só o serviço local" é conferido pelo nome, e não pelo endereço.** Com `ASSISTENTE_SERVICO=ollama`, produção
   aceita qualquer endereço, inclusive externo. Com o LiteLLM, isso deixa de bastar: ele pode repassar a pergunta a uma nuvem.
3. **A conferência do modelo passaria sempre.** O GPS compara o nome do modelo na resposta com o configurado. O LiteLLM
   reescreve esse nome com o que o cliente pediu. Dois servidores diferentes sob o mesmo nome ficariam invisíveis.
   A identificação real está no cabeçalho `x-litellm-model-id`.

## 3. Arquitetura recomendada

### 3.1 Uma conexão institucional, e o assistente como primeiro uso

Um app novo e pequeno, `ia`, guarda a conexão, a chave e a conversa com o serviço. O assistente passa a pedir a ele, e
continua dono das fontes, das instruções, da conferência e da habilitação. Uma função futura usa a mesma conexão sem
recadastrar nada, e tem a própria habilitação.

É só isso que se antecipa. **Não proponho** cadastro de vários provedores, modelo por função, painel de consumo nem
troca automática de serviço. Quando a segunda função existir, ela diz do que precisa.

| Tabela | Para quê | Natureza |
|---|---|---|
| Configuração do serviço | Endereço, modelo, instalações aceitas, limites, autor e motivo | Só acrescenta; a vigente é a última |
| Chave | O valor cifrado, quem cadastrou e quando | O valor é apagado na troca |
| Conferência | Resultado de cada verificação | Excluída depois de 90 dias, como no diagnóstico |

### 3.2 O adaptador: próprio, e não genérico

| Opção | A favor | Contra |
|---|---|---|
| **Próprio para o LiteLLM, no formato da OpenAI (recomendado)** | Pede "sem substituto", lê quem respondeu e distingue os erros | Só serve ao LiteLLM |
| Genérico, compatível com OpenAI | Serve a qualquer serviço | As garantias que importam aqui não fazem parte do padrão da OpenAI. Teria de abrir mão delas |
| Falar direto com o Ollama ou o vLLM | Um intermediário a menos | Contorna o gateway institucional, a chave e os limites dele |

### 3.3 Compatibilidade, ponto a ponto

| Ponto | O que o LiteLLM faz | O que o GPS faz |
|---|---|---|
| Autenticação | `Authorization: Bearer`. Chave inválida dá 401; modelo não liberado, 403 | Traduz cada um numa frase e na ação certa |
| Descoberta de modelos | `GET /v1/models`, com a chave | Lista os que conversam. `/v1/model/info` acrescenta o contexto, se a chave puder consultá-lo |
| Resposta em JSON Schema | Recusa parâmetro que o modelo não aceita, **ou o descarta em silêncio** se `drop_params` estiver ligado | Não confia na declaração: testa com uma pergunta que induz a sair do formato |
| Contagem de tokens | Para modelo desconhecido, estima com um contador que pode não ser o do modelo | Usa o tokenizer do modelo, embarcado na release (ver 3.4) |
| Janela de contexto | Depende do servidor do modelo. Atrás do LiteLLM, um Ollama ainda pode cortar sem avisar | Envia um texto do tamanho de um Edital com uma informação no começo, e confere se foi lida |
| Parâmetros de geração | Repassados | Continuam enviados sempre. Não são editáveis: mudar pede nova avaliação |
| Raciocínio do modelo | O desligamento varia por modelo e servidor, e não achei garantia na documentação do LiteLLM | A conferência mede. Se não desligar, o tempo e a saída acusam |
| Quem respondeu | Cabeçalhos `x-litellm-model-id`, `x-litellm-model-api-base` e `x-litellm-attempted-fallbacks` | Guarda as instalações conferidas e descarta resposta de outra |
| Substituto (fallback) | `"disable_fallbacks": true` no pedido, ou nos metadados da chave | Pede sempre, e recusa resposta que indique substituto |
| Limite de uso e de gasto | 429 nos dois casos, com tipo de erro diferente | Diferencia pelo tipo. Hoje o GPS espera 402 para gasto |
| Cache | `"cache": {"no-cache": true, "no-store": true}` | Pede sempre, para o texto do candidato não ficar no cache |
| Registro das perguntas | Desligado por padrão, mas o administrador pode ligar. `"no-log": true` por pedido, que ele pode ignorar | Pede sempre, e a equipe confirma por escrito |
| Concorrência e tempo | Limites por chave | Mantém o teto de 2 perguntas simultâneas e a espera de 90 s, abaixo dos 120 s do servidor |

### 3.4 O tokenizer deixa de ser problema de quem administra

Contar antes de enviar é o que impede que um Edital seja cortado sem ninguém ver, e por isso fica. O que muda é de
onde vem o contador:

- a release passa a levar os tokenizers dos modelos do Ifes. O do Qwen, que já usamos, ocupa 12,8 MB e cai para 2,5 MB
  comprimido;
- na conferência, o GPS experimenta os que tem e fica com o que bate com a contagem do serviço;
- se nenhum bater, o modelo aparece como incompatível, com o recado pronto para a equipe.

**O limite honesto:** um modelo de família nova pede uma atualização do GPS. É a única operação que continua fora da
interface. A alternativa seria pedir ao administrador que envie o arquivo do tokenizer, e isso contraria a simplicidade que você pediu.

### 3.5 "Processamento só no Ifes": o que o GPS prova e o que não prova

O GPS impede que a pergunta saia para um endereço fora do Ifes, pede que não haja substituto, confere o servidor que o
LiteLLM informa e para se a instalação mudar. **Ele não consegue provar o que acontece depois do LiteLLM.** Para isso são
necessárias uma chave restrita a modelos locais e a declaração escrita da equipe, que entra no `RA-3`.

## 4. A chave

| Opção | Avaliação |
|---|---|
| Continuar no ambiente | Exige terminal e reinício a cada troca. É o que se quer deixar |
| Cifrada no banco, com a chave de cifra derivada da `DJANGO_SECRET_KEY` (a recomendação original) | Nada a instalar. O backup do banco leva só o valor cifrado, porque a `DJANGO_SECRET_KEY` fica no cofre. Se ela for trocada, basta cadastrar a chave de novo |
| **Cifrada, com chave de cifra própria em arquivo (a escolhida)** | A implantação a cria sozinha. Trocar um segredo não mexe no outro, e perdê-la só pede recadastrar a chave de API |
| Cofre externo | O melhor em tese. Não há um disponível para o GPS, e seria infraestrutura nova |

**As regras:**

- o formulário recebe a chave, testa e guarda. Nenhuma tela, resposta, log, trilha ou mensagem de erro a mostra, nem em parte;
- **a chave fica presa ao endereço.** Mudar o endereço exige digitá-la de novo. Sem isso, quem tomasse a sessão do
  administrador apontaria a chave guardada para um servidor próprio;
- só se aceita `https`, com certificado válido, em endereço terminado em `ifes.edu.br`. Não há opção de ignorar certificado, e
  redirecionamento é recusado;
- na troca, a nova é testada antes; aceita, a anterior é apagada. Como os backups antigos ainda a têm cifrada, ela também
  precisa ser revogada no LiteLLM;
- permissão própria, `ia:administrar`, no papel Administrador institucional que já existe, e só pela entrada institucional. Como nas
  anteriores, a ampliação do papel pede a sua autorização antes da implantação;
- entra a biblioteca `cryptography`, porque o Python não traz cifra desse tipo.

**O que a cifra não resolve:** quem controlar o servidor do GPS lê a chave na memória. O que limita esse dano é a chave em
si: só os modelos necessários, com limite de uso, aceita só a partir do servidor do GPS e com validade.

### Configuração inicial inevitável

| Quando | O quê |
|---|---|
| Sempre, pela infraestrutura | A rede precisa deixar o servidor do GPS chegar ao LiteLLM |
| Se a homologação ainda usa o seletor de demonstração | Ligar a entrada institucional. A página recusa a sessão de demonstração, e continuará recusando |
| Se o LiteLLM não terminar em `ifes.edu.br` | Declarar o endereço uma vez no ambiente |
| Se o certificado for de autoridade interna | Instalá-la uma vez no servidor |

Daí em diante, endereço, chave, modelo, testes, limites e habilitação ficam na interface.

## 5. A interface

**A página continua sendo uma só.** O menu não ganha item. "Assistente do Edital" passa a abrir com uma frase que diz a
situação e com o próximo passo; abaixo vêm o serviço, quem pode usar, o que falta para os candidatos e o histórico. Se uma
segunda função de IA surgir, o bloco "Serviço de IA" ganha página própria.

- **Configurar são três passos:** conexão, modelo e conferência. O administrador digita duas coisas e escolhe uma.
- **A conferência tem seis itens**, em linguagem comum, um por pedido, para não passar do tempo do servidor: formato, Edital
  inteiro, contagem, mesmo modelo, rede do Ifes e tempo.
- **Aprovado não quer dizer que responde bem.** A tela diz isso. A qualidade é medida pela matriz de casos, com revisão humana.
- **Modelo incompatível vem com solução:** um recado técnico pronto para copiar e mandar à equipe do LiteLLM.
- **Configuração nova só vale depois de aprovada.** Até lá, a que estava em uso continua.
- **Avançadas** ficam recolhidas. São editáveis só a espera e as perguntas simultâneas.

**Diagnóstico do Ambiente.** Entra uma verificação, "Serviço de IA", a cada 15 minutos. Ela pede a lista de modelos, que não
usa a GPU. Só se aplica com o assistente habilitado e é importante, mas não crítica: IA fora do ar é ressalva, e
não compromete inscrições.

## 6. Os 12 requisitos, reavaliados

| | Requisito | Classe | Situação e o que resolve |
|---|---|---|---|
| `RA-1` | Relatório final do piloto | Decisão institucional | **Destravado pela integração**: a avaliação esperava acesso à GPU. Faltam aprovar os critérios, rodar os 95 casos, revisar e fazer a sessão com o setor |
| `RA-2` | Revisão da fonte de consulta com o setor | Decisão institucional | Pendente desde a `070`. Cabe na mesma sessão do `RA-1` |
| `RA-3` | Encarregado de dados | Decisão institucional | Pendente, e cresce: passa a incluir o que o LiteLLM registra |
| `RA-4` | Texto de natureza não oficial | Decisão institucional | Pendente. Hoje o painel diz "As respostas podem conter erros; vale o texto do Edital." |
| `RA-5` | Medição da carga | Infraestrutura externa | Depende dos limites do LiteLLM. O roteiro de medição existe, mas só aceita Ollama |
| `RA-6` | "Exclusivamente pelo e-mail" | Decisão institucional | **Agora impede todo Edital novo**: a `238` pôs a palavra no texto-padrão do contato. Ver a decisão 4 |
| `RA-7` | Fontes revisadas antes de abrir | Decisão institucional, por Edital | Falta também onde registrar |
| `RA-8` | Limite por visitante | Implementação | Parcial: o nginx limita a 60 envios por minuto por endereço, folgado demais para a GPU |
| `RA-9` | Textos definitivos do painel | Implementação | Espera o `RA-4` |
| `RA-10` | Documento ligado à versão vigente | **Já atendido** | Resolvido em 26/12, na `225`. A página ainda o lista como pendente |
| `RA-11` | Canal de dúvidas | Decisão institucional | Quase resolvido pela `238`, em que o Edital declara o contato. Falta a confirmação do setor |
| `RA-12` | Retenção das conversas públicas | Implementação | Espera o prazo do `RA-3` |

**Atendido só pela nova integração: nenhum.** Ela destrava o `RA-1` e o `RA-5`.

**E há três coisas fora da lista:** o registro desses requisitos na interface e a abertura em si não existem, porque o código
fecha a página pública em produção sem exceção (`duvidas/application/habilitacao.py:97`); trocar o modelo depois de aberto
precisa reabrir o `RA-1`, porque a aprovação foi de outro modelo; e o próprio GPS ainda não está em produção.

### O caminho, da chave ao candidato

1. A rede libera o acesso, e a equipe entrega endereço e chave.
2. Você configura, confere e faz a pergunta de teste. *(entrega 1)*
3. Você habilita a equipe e um Edital **em homologação**, e conversa como candidato.
4. Os 95 casos rodam com esse modelo, e pessoas revisam. O setor faz uma sessão única. *(entrega 2: `RA-1`, `2`, `5`, `7`, `11`)*
5. O encarregado de dados e a instituição respondem. *(`RA-3`, `4`, `6`)*
6. Entram o limite por visitante, os textos, a retenção e a abertura por Edital. *(entrega 3: `RA-8`, `9`, `12`)*
7. Em produção, você habilita o primeiro Edital. O candidato conversa.

## 7. Plano

| Entrega | O que traz | Depende de | Risco principal |
|---|---|---|---|
| **1a. Transporte seguro** | Adaptador do LiteLLM, leitura dos cabeçalhos, recusa de redirecionamento, tokenizers na release | Nada | O comportamento real do LiteLLM do Ifes divergir da documentação |
| **1b. Configuração pela interface** | App `ia`, chave cifrada, três passos, situação e histórico | 1a; decisões 1 e 2 | Vazamento da chave. O teste que hoje a procura em log, tela e erro passa a cobrir cada caminho novo |
| **1c. Conferência e diagnóstico** | As seis conferências, pergunta de teste, verificação contínua | 1b; decisão 3 | Conferência aprovar modelo que falha no uso |
| **2. Avaliação** | Matriz e carga contra o LiteLLM, relatório | 1c; critérios aprovados; acesso da máquina da equipe ao LiteLLM | O modelo não alcançar os critérios. Um ensaio de outubro já viu o modelo ampliar uma regra de cota |
| **3. Abertura** | `RA-8`, `9`, `12`, registro dos requisitos e habilitação por Edital em produção | 2; `RA-3`, `4` e `6` decididos | Concorrência: com 5 processos e 2 vagas para IA, muitos candidatos leriam "tente de novo" |

A 1b é a maior parte. A entrega 3 só deve ser especificada depois da 2, porque a avaliação pode mudar o que se abre.

### O que muda nas specs

| Spec | Hoje | Passa a valer |
|---|---|---|
| `170`, FR-7500 e FR-7513 | Nada da configuração vai ao banco nem se edita na interface | Endereço, modelo, chave cifrada e dois limites se administram pela interface |
| `170`, FR-7502 | Abrir a página não chama o modelo, e a conexão se verifica por comando | Abrir continua sem chamar. A conferência vira um botão |
| `170`, FR-7505 | Produção aceita só `ollama` | Aceita só o serviço configurado, em endereço autorizado |
| `071`, FR-1503 | O código decide o que é externo pelo nome do serviço | Decide pelo destino autorizado, mais a conferência. A FR-1502 (credencial só no servidor, fora de log e tela) continua inteira |
| `071`, FR-1499 | Compara o nome do modelo | Compara a instalação que respondeu |
| `071`, SC-555 | Critérios medidos no Ollama da L4 | Medidos no serviço institucional, com o modelo que vai atender |
| `222` | Serviço do assistente fora do diagnóstico | Entra como opcional |

**Não mudam:** a conferência de cada resposta contra o Edital, nenhuma retentativa, nenhuma troca de serviço, o motivo e a
trilha, a exclusão dos registros do piloto e o fechamento da página pública em produção.

## 8. Decisões que dependem de você

1. **A chave pode ficar cifrada no banco?** Revê a regra "segredo nunca vai para o banco". *Recomendo sim*, como no item 4.
2. **O LiteLLM passa a ser o único caminho de produção?** O Ollama direto sairia de produção, e o OpenRouter seguiria só no
   desenvolvimento. *Recomendo sim:* dois caminhos pedem duas avaliações.
3. **Se o modelo mudar no servidor sem aviso, o assistente para ou só avisa?** *Recomendo parar* até alguém conferir. O custo
   é uma manutenção do LiteLLM poder interromper o assistente.
4. **O "exclusivamente pelo e-mail" do texto-padrão.** Você o manteve na `238`, ciente do efeito. Agora ele bloqueia a
   abertura. *Recomendo* levar ao setor uma redação que preserve o e-mail como canal de esclarecimento e diga que o
   assistente só ajuda a consultar o Edital.
5. **Quais critérios aprovam as respostas?** A `071` propõe, entre outros, zero erro em datas, prazos, vagas, documentos e recurso.
   Precisam ser aprovados **antes** de rodar a avaliação.

## 9. O que pedir à equipe do LiteLLM

**A lista reduzida, por momento, está no [roteiro da 252](../specs/252-servico-de-ia-institucional/quickstart.md).** A de baixo é a completa.

> **Assunto: conexão do GPS ao serviço de IA do Ifes**
>
> **Acesso**
> 1. Qual é o endereço em `https`, e o certificado é de autoridade pública ou interna?
> 2. O servidor do GPS consegue chegar a ele? Qual liberação de rede é necessária, em homologação e em produção?
> 3. Qual é a versão do LiteLLM? Avisos de segurança publicados em dezembro de 2026, dois deles críticos, foram corrigidos até a 1.108.33.
>
> **Modelos**
> 4. Para cada modelo de conversa: nome no LiteLLM, modelo original com a revisão, quantização e servidor (vLLM, Ollama ou outro).
> 5. Qual é o contexto **efetivo**? O mínimo do GPS são 32 mil tokens; um Edital grande já ocupou 80 mil. Passando do limite, o serviço devolve erro ou corta o texto?
> 6. O modelo aceita `response_format` com `json_schema`? O `drop_params` está ligado?
> 7. Como se desliga o raciocínio do modelo por pedido?
> 8. Há mais de uma instalação sob o mesmo nome? Como vocês avisam quando um modelo muda?
>
> **Processamento só no Ifes**
> 9. Algum modelo ou substituto (fallback) usa serviço externo? Podem declarar por escrito que os modelos da nossa chave só rodam no Ifes?
> 10. As perguntas e respostas são registradas ou guardadas em cache? Onde, por quanto tempo e quem lê? Podemos mantê-las sem registro?
>
> **Chave** (uma para homologação, outra para produção)
> 11. Restrita aos modelos combinados, com `disable_fallbacks: true` nos metadados e, se possível, aceita só a partir do servidor do GPS.
> 12. Quais limites ela terá por minuto, simultâneos e de gasto? Ela vence? Quem a renova e a revoga?
> 13. Ela pode consultar `/v1/models` e `/v1/model/info`? Os cabeçalhos `x-litellm-*` chegam até nós?
>
> **Operação**
> 14. Quantas perguntas simultâneas de cerca de 20 mil tokens o serviço atende, e que outros sistemas dividem a GPU?
> 15. Podemos combinar um horário para o teste de carga? Quem é o contato em caso de parada?

Não envie a chave por mensagem: ela vai do cofre da equipe direto para a tela.

## 10. O que foi e o que não foi verificado

- **Lido no código do GPS:** specs `070` a `074`, `170`, `222`, `224`, `225` e `238`, o app `duvidas`, as settings e a implantação.
- **Reproduzido:** o envio da chave a outro destino num redirecionamento, com o Python do projeto e servidores locais.
- **Lido na fonte do LiteLLM 1.116.0:** a reescrita do nome do modelo, as rotas abertas a chave comum e os códigos 401, 403 e 429.
- **Não verificado:** nada contra o LiteLLM do Ifes, nem a versão, os modelos ou a configuração dele. Também não sei
  se a homologação já está com a entrada institucional.
- **Protótipo:** usa o HTML e as folhas de estilo da gestão, extraídos da tela real. Percorri a configuração, a troca de modelo, as
  habilitações e a troca da chave, e conferi os 19 estados sem rolagem lateral a 375 px.

## Fontes

- LiteLLM: [fallbacks](https://docs.litellm.ai/docs/proxy/reliability), [cabeçalhos](https://docs.litellm.ai/docs/proxy/response_headers),
  [chaves](https://docs.litellm.ai/docs/proxy/virtual_keys), [limites](https://docs.litellm.ai/docs/proxy/rate_limits),
  [drop_params](https://docs.litellm.ai/docs/completion/drop_params), [contagem](https://docs.litellm.ai/docs/count_tokens),
  [cache](https://docs.litellm.ai/docs/proxy/caching_controls), [registro](https://docs.litellm.ai/docs/proxy/ui_logs)
- [Avisos de segurança do LiteLLM](https://github.com/BerriAI/litellm/security/advisories), consultados em 30/12/2026
