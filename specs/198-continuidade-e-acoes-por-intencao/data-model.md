# Data Model: Operação do Edital publicado (198)

**Nada novo no banco.** Nenhuma tabela, coluna, migration, permissão, papel nem evento de trilha. Esta
spec só lê.

## O que se lê

| O quê | De onde | Para quê |
|---|---|---|
| Andamento do Edital | `andamento.do_edital` (`127`), composto por `centro.compor` (`136`) | o "Em seguida" (A) |
| Providência aberta | `em_aberto.ProvidenciaAberta` (U1): título, onde, quem ("sua", papel, "impedida", "aguarda até …"), URL só se é da pessoa, natureza | cada item do "Em seguida" |
| Bloco do marco | `views._proximo_nesta_lista` (`127`, `139`) | as telas do marco, inclusive as duas que o ganham |
| Retificação em curso | a leitura que o Centro já faz (`103`): situação e o papel do passo seguinte | o "Em seguida" da cadeia da Retificação |
| Conjunto de ações | `acoes.do_edital` (`104`): `Acao` com chave, rótulo, URL, estilo e motivo | o cartão por intenção (B) |
| Permissões de comunicado e de aviso | `comunicados_no_centro.permissoes`, `pode_ver_avisos` (já no contexto do Centro) | a intenção "Informar os candidatos" |
| Quem conduz | `pode_gerir_comissao(ator, edital.processo)` | a linha de quem não pode (`Q-OP-1` A) |

## Estruturas de apresentação (em memória, por requisição)

**Retorno** (A), entregue ao parcial `_em_seguida.html`:

| Campo | Conteúdo |
|---|---|
| `feito` | a frase do que foi gravado |
| `itens` | até três `ProvidenciaAberta`, na ordem do Centro |
| `mais` | quantas providências sobraram |
| `centro` | a URL do Edital |
| `lista` | opcional: rótulo e URL da lista da própria tela |

**Intenção** (B), uma por linha do cartão:

| Campo | Conteúdo |
|---|---|
| `chave` | `corrigir`, `informar`, `inscricoes`, `suspensao`, `encerrar` |
| `rotulo` | o nome da intenção (FR-10016) |
| `no_gps` | o nome do instrumento, em tom menor (FR-10021) |
| `acoes` | as `Acao` da `104` que a pessoa pode praticar, sem motivo |
| `quem_pode` | o papel, só quando não há ação praticável e a pessoa conduz (`Q-OP-1` A) |

**Inventário** (A), só no código de teste: rota → forma (`centro`, `marco`, `bloco`, `serie`, `fora`)
e, para `fora`, o motivo.

## Estados

Nenhuma transição nova. O cartão lê o estado do Edital pela `104` (publicado, encerrado, cancelado) e o
da suspensão (aberta ou não); o "Em seguida" lê o estado real a cada resposta.
