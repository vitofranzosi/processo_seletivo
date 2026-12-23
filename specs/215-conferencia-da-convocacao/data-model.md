# Data model: A conferência da convocação com uma decisão (215)

**Nenhuma tabela, coluna ou migration.** O que esta feature lê e o que grava já existe.

## Lidos

| Registro | Para quê |
|---|---|
| `Convocacao` (`edital`, `perfil_id`, `versao`, `criado_por`, `criado_em`) | a convocação mais recente sob a versão vigente |
| `RegistroDeChamadaExterna` | excluir a chamada externa da `184` |
| `ConvocacaoPublicada` (`efeito`) e `PublicacaoDeConvocados` (`declaracao_do_veiculo`, `publicado_por`, `publicado_em`, `numero`) | o lugar, o item e quem o informou |
| `VersaoConsolidada` vigente | os Perfis por publicação e a comparação de versão |
| `AutoridadeHabilitada` vigente | uma ou várias |

## `LugarDaPublicacao` — valor em memória

| Campo | Conteúdo |
|---|---|
| `lugar` | `GPS` ou `EXTERNO`, as constantes da `159` |
| `item` | a declaração, ou vazio em outro lugar |
| `informado_por`, `informado_em` | do primeiro ato com aquele item sob a versão; em outro lugar, os da convocação lida |
| `numero` | a publicação de onde veio, ou `None` |

`lugar_vigente(edital, versao)` devolve o valor ou `None`. `mudou_depois_da_resposta(edital, versao)` diz se há resposta sob
outra versão (FR-11915). Só a segunda roda quando a primeira não achou: **no máximo três consultas**, sem crescer com as
convocações.

## Gravados, como hoje

- `PublicacaoDeConvocados.declaracao_do_veiculo`: o item, digitado ou reaproveitado.
- A trilha da publicação: ganha *"como na ‹N›ª publicação"* (R-012).
- `Convocacao.fundamento`: o texto novo, só nos atos novos.
