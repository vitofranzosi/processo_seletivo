# Contrato — o catálogo de verificações e as capacidades

O catálogo em código é conferido contra estas tabelas por teste (D-018). Mudar uma linha aqui é
mudar a regra: a tabela e o código mudam no mesmo commit.

## 1. As verificações

**Colunas.** *Crit.*: C crítica, I importante, F informativa. *Aplic.*: O obrigatória, P opcional, K
condicional ao certame. *Cont.*: pertence à verificação contínua. *Nível*: o mais alto que a
verificação alcança — C configurado, D disponível, T testado. *Vale*: por quanto tempo o resultado
vale. *Resp.*: quem responde — App a equipe do GPS, Infra a infraestrutura, Correio o setor de
correio, Dir a equipe do diretório.

| Código | Nome | Grupo | Crit. | Aplic. | Cont. | Nível | Vale | Resp. | Requisito |
|---|---|---|---|---|---|---|---|---|---|
| `versao` | Versão implantada | Ambiente | I | O | sim | C | 15 min | Infra | FR-12416 |
| `modo-do-ambiente` | Modo do ambiente | Ambiente | F | O | sim | C | 15 min | Infra | FR-12417 |
| `data-e-hora` | Data e hora | Ambiente | I | O | sim | D | 15 min | Infra | FR-12420 |
| `canal-de-atendimento` | Canal de atendimento das unidades | Ambiente | I | O | sim | C | 15 min | App | FR-14054 da `238` |
| `banco` | Leitura e gravação | Banco de dados | C | O | sim | T | 15 min | Infra | FR-12418 |
| `estrutura` | Estrutura do banco | Banco de dados | C | O | sim | C | 15 min | App | FR-12418 |
| `registros-imutaveis` | Proteção dos registros imutáveis | Banco de dados | C | O | sim | T | 15 min | App | FR-12419 |
| `arquivos-gravacao` | Gravar e reler | Documentos e arquivos | C | O | sim | T | 15 min | Infra | FR-12421 |
| `volumes` | Espaço e inodes | Documentos e arquivos | C | O | sim | D | 15 min | Infra | FR-12422 |
| `documentos-integridade` | Documentos guardados, por amostra | Documentos e arquivos | C | O | não | T | 24 h | Infra | FR-12423, FR-12424 |
| `composicao-de-documentos` | Composição de documentos | Documentos e arquivos | C | O | sim | T | 15 min | App | FR-12425 |
| `base-de-cep` | Base de CEP | Documentos e arquivos | I | O | sim | T | 15 min | App | FR-12432 |
| `correio-configuracao` | Correio: configuração | Correio | C | O | sim | C | 15 min | Infra | FR-12426 |
| `correio-conexao` | Correio: conexão e conta | Correio | C | O | sim | D | 15 min | Correio | FR-12427 |
| `entrada-dos-candidatos` | Entrada dos candidatos | Correio | I | O | sim | T | 15 min | Correio | FR-12428 |
| `confirmacao-da-inscricao` | Confirmação da inscrição | Correio | I | O | sim | T | 15 min | Correio | FR-12706 |
| `fila-dos-avisos` | Fila dos avisos | Correio | I | P | sim | D | 15 min | Correio | FR-12431 |
| `diretorio-institucional` | Diretório institucional | Entrada da equipe | C | O | sim | D | 15 min | Dir | FR-12430 |
| `rotina-despacho-dos-avisos` | Despacho dos avisos | Rotinas agendadas | C | P | sim | D | 15 min | Infra | FR-12434, FR-12437 |
| `rotina-verificacao-continua` | Verificação contínua | Rotinas agendadas | C | O | não | D | 24 h | Infra | FR-12436, FR-12437 |
| `rotina-eventos-de-conversao` | Envio dos eventos de conversão | Rotinas agendadas | I | P | sim | D | 15 min | Infra | FR-12437 |
| `rotina-limpeza` | Limpeza | Rotinas agendadas | I | O | sim | D | 15 min | Infra | FR-12437, FR-12439 |
| `fonte-do-sorteio` | Fonte pública do sorteio | Sorteio | I | K | não | D | 24 h | App | FR-12433 |
| `servico-de-ia` | Serviço de IA | Serviço de IA | I | P | sim | D | 15 min | App | FR-15641 da `252` |
| `evidencia-backup` | Último backup bem-sucedido | Infraestrutura | C | O | sim | — | 15 min | Infra | FR-12440, FR-12444 |
| `evidencia-restauracao` | Último teste de restauração | Infraestrutura | C | O | sim | — | 15 min | Infra | FR-12440, FR-12444 |
| `evidencia-certificado` | Validade do certificado | Infraestrutura | C | O | sim | — | 15 min | Infra | FR-12440, FR-12444 |
| `evidencia-verificacao-externa` | Última verificação externa | Infraestrutura | I | O | sim | — | 15 min | Infra | FR-12440, FR-12444 |

**Notas.**

- **As quatro últimas não têm nível**: não são verificação do GPS. A origem delas é "fornecida pela
  infraestrutura" (FR-12441).
- **`rotina-verificacao-continua` fica fora da contínua** porque, dentro dela, estaria sempre em dia.
  Ela importa na verificação completa e, sobretudo, no endereço de monitoramento, que responde "não
  comprovado" quando o resultado vence (FR-12462).
- **`entrada-dos-candidatos` é importante, e não crítica**, de propósito. Numa madrugada sem
  nenhum pedido de código ela fica "não verificado" (FR-12428), e uma verificação crítica nessa
  situação derrubaria o veredito toda noite. O que é crítico é o correio que a sustenta.
- **Quando uma opcional "não se aplica":** `fila-dos-avisos` e `rotina-despacho-dos-avisos`, com os
  avisos desligados; `rotina-eventos-de-conversao`, com a integração desligada. *Até a `245`,
  também a base de CEP e a rotina dela, sem base carregada: hoje a base vem com o sistema, a rotina
  deixou de existir, e base ausente é falha.*
- **`servico-de-ia`** *(acrescentada pela `252`)* pede só a lista de modelos, sem usar a GPU. Sem serviço
  configurado pela interface, ou sem ninguém habilitado, é "não se aplica". Fora do ar, é atenção, e
  nunca falha: nada do certame depende dela.
- **`documentos-integridade` sem nenhum documento registrado** é "não se aplica".
- **`confirmacao-da-inscricao`** *(acrescentada pela `225`)* olha as inscrições das últimas 24 horas
  e a última tentativa de cada uma, com a tabela da entrada dos candidatos. Sem confirmação tentada
  na janela, é "não se aplica": fora do período de inscrição não há o que confirmar.

## 2. O que cada situação quer dizer em cada verificação

Só as que não são óbvias.

| Código | Operacional | Atenção | Falha | Não configurado |
|---|---|---|---|---|
| `versao` | o arquivo existe e traz o commit | — | — | — (ausente é "não verificado") |
| `modo-do-ambiente` | produção, sem depuração e sem recurso de demonstração | algum recurso de demonstração ligado fora de produção | — | — |
| `data-e-hora` | desvio de até 2 s | desvio maior | — | — |
| `canal-de-atendimento` | toda unidade ativa tem canal | alguma unidade ativa sem canal | — | — |
| `registros-imutaveis` | as duas camadas em todas as tabelas | — | alguma tabela sem uma das camadas | — |
| `volumes` | abaixo dos quatro limites de atenção | algum limite de atenção | algum limite de falha | — |
| `documentos-integridade` | toda a amostra conferida, sem divergência | amostra interrompida por um teto, sem divergência | algum ausente ou divergente | — |
| `correio-configuracao` | servidor, porta, remetente e segurança presentes | sem senha, com mecanismo de envio real | — | mecanismo que não entrega |
| `correio-conexao` | conectou, negociou e autenticou | — | qualquer etapa recusada | sem servidor declarado |
| `diretorio-institucional` | todos os endereços aprovados | algum endereço reprovado, e ao menos um aprovado | todos reprovados | sem provedor declarado |
| `fila-dos-avisos` | nenhum pendente além do limite | algum pendente além do limite | — | — |
| `base-de-cep` | a base abre e um CEP conhecido responde | — | a base não pôde ser lida | — |
| `fonte-do-sorteio` | a fonte devolveu o último concurso inteiro | — | a fonte não respondeu | — |
| `servico-de-ia` | respondeu, aceitou a chave e oferece o modelo em uso | suspenso, fora do ar, chave recusada, ou o modelo saiu ou trocou de instalação | — | — |

As rotinas, as evidências, os volumes e a entrada dos candidatos seguem as tabelas da seção
"Tolerâncias e limites" da spec.

## 3. As capacidades

Uma capacidade depende das verificações marcadas. A situação dela sai da regra da FR-12447,
aplicada só a essas verificações (FR-12450).

| Verificação | Inscrição de candidatos | Acesso da equipe institucional | Submissão de documentos | Avaliação e classificação | Geração de publicações | Convocação e notificações | Formalização | Recuperação de dados |
|---|---|---|---|---|---|---|---|---|
| `banco` | ● | ● | ● | ● | ● | ● | ● | |
| `estrutura` | ● | ● | ● | ● | ● | ● | ● | |
| `registros-imutaveis` | | | | ● | ● | ● | | |
| `data-e-hora` | ● | | | | ● | ● | | |
| `arquivos-gravacao` | | | ● | | | | ● | |
| `volumes` | | | ● | | | | ● | |
| `documentos-integridade` | | | ● | ● | | | ● | |
| `composicao-de-documentos` | ● | | | | ● | ● | | |
| `correio-configuracao` | ● | | | | | ● | | |
| `correio-conexao` | ● | | | | | ● | | |
| `entrada-dos-candidatos` | ● | | | | | | | |
| `confirmacao-da-inscricao` | ● | | | | | | | |
| `fila-dos-avisos` | | | | | | ● | | |
| `diretorio-institucional` | | ● | | ● | ● | ● | ● | |
| `rotina-despacho-dos-avisos` | | | | | | ● | | |
| `base-de-cep` | ● | | | | | | | |
| `fonte-do-sorteio` | | | | ● | | | | |
| `evidencia-certificado` | ● | ● | ● | | | | | |
| `evidencia-verificacao-externa` | ● | | | | | | | |
| `evidencia-backup` | | | | | | | | ● |
| `evidencia-restauracao` | | | | | | | | ● |

**Notas.**

- **`composicao-de-documentos` sustenta a Inscrição** porque o comprovante da inscrição é um
  documento composto pelo sistema.
- **`diretorio-institucional` sustenta tudo o que a equipe conduz**: sem entrada na gestão, não há
  avaliação, publicação, convocação nem formalização.
- **Não dependem de capacidade nenhuma**, e pesam só no veredito do ambiente: `versao`,
  `modo-do-ambiente`, `servico-de-ia`, `rotina-limpeza`, `rotina-eventos-de-conversao` e
  `rotina-verificacao-continua`.
- **"Recuperação de dados" depende só de evidência da infraestrutura.** Sem ela, é "não
  comprovada", e é o estado esperado até o primeiro ensaio de restauração.

## 4. O texto de cada verificação

Cada entrada do catálogo traz dois textos, que a saída mostra quando a situação não é operacional
nem "não se aplica" (FR-12457):

- **o que depende disso**: em palavras da operação do GPS, e não do componente. "Nenhum candidato
  recebe o código de acesso", e não "o SMTP está indisponível";
- **o que fazer**: quem procurar e, quando houver, o comando ou a seção do manual.

Nenhum dos dois traz segredo, endereço de pessoa nem dado de candidato (FR-12403, FR-12404).
