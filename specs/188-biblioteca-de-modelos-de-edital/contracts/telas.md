# Contrato das telas — 188

Todas as rotas ficam sob `/gestao/`, com a moldura da gestão, CSP sem inline e CSRF.

## Rotas

| Método | Endereço | Nome | Quem | O quê |
|---|---|---|---|---|
| GET | `modelos-de-edital` | `interface:modelos-de-edital` | `edital:elaborar` ou `modelo:curar` | a biblioteca. Parâmetros: `busca`, `categoria`, `edital` (o destino, quando vem da composição) |
| GET | `modelos-de-edital/<uuid>` | `interface:modelo-de-edital` | idem | o detalhe. Com `edital=<uuid>`: a aplicabilidade e a ação de usar |
| POST | `modelos-de-edital/<uuid>/aplicar` | `interface:modelo-de-edital-aplicar` | `edital:elaborar` no escopo do destino | campos `edital`, `chave_idempotencia`, `confirmar_troca` (opcional) |
| GET, POST | `modelos-de-edital/disponibilizar` | `interface:modelo-de-edital-disponibilizar` | `modelo:curar` | GET com `busca` lista as bases; POST com `edital`, `nome`, `finalidade`, `categoria`, `chave_idempotencia` |
| GET, POST | `modelos-de-edital/<uuid>/editar` | `interface:modelo-de-edital-editar` | `modelo:curar` | `nome`, `finalidade`, `categoria`, `revisao` |
| POST | `modelos-de-edital/<uuid>/atualizar-versao` | `interface:modelo-de-edital-atualizar` | `modelo:curar` | `revisao` |
| POST | `modelos-de-edital/<uuid>/descontinuar` | `interface:modelo-de-edital-descontinuar` | `modelo:curar` | `revisao` |
| POST | `modelos-de-edital/<uuid>/reativar` | `interface:modelo-de-edital-reativar` | `modelo:curar` | `revisao` |

## Respostas

- **Sem identidade**: a página de identificação, como toda a gestão.
- **Sem permissão**: 403 explicado, a recusa da área.
- **Modelo inexistente, ou não oferecido a quem não cura**: 404. Inexistente, descontinuado e base
  inelegível são indistinguíveis.
- **Destino fora do escopo, sem `edital:elaborar` ou fora da elaboração**: 404, a regra da tela de
  reaproveitar.
- **Aplicação bem-sucedida**: 302 para `compor/identificacao?salvo=modelo`.
- **Rascunho não vazio sem confirmação**: a página de confirmação, com o que será descartado.
- **Recusa do domínio**: o detalhe de novo, com a mensagem.
- **Curadoria bem-sucedida**: 302 para a biblioteca, ou para o detalhe, com `?salvo=<ato>`.
- **Recusa de curadoria** (nome repetido, revisão obsoleta, versão já atual, Edital inelegível): o
  formulário de novo, com a mensagem e o código 409 ou 412.

## Composição

- `compor_identificacao.html` ganha o item "Partir de um modelo da instituição", que leva a
  `interface:modelos-de-edital?edital=<id>`, sob `pode_partir_de_modelo`. A condição é a do
  reaproveitamento.
- `compor_base.html`: quando a origem mais recente é um modelo, o banner diz o nome do modelo, o
  Edital-base com a Unidade e a data da versão, e os itens a revisar por categoria, com link para
  a etapa. Nunca há link para a gestão do Edital-base.
