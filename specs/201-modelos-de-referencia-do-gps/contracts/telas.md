# Contrato das telas — 201

Todas as rotas ficam sob `/gestao/`, com a moldura da gestão, CSP sem inline e CSRF. As rotas da
`188` continuam como estão; as linhas abaixo são as que mudam ou entram.

## Rotas

| Método | Endereço | Nome | Quem | O quê |
|---|---|---|---|---|
| GET | `modelos-de-edital` | `interface:modelos-de-edital` | `edital:elaborar` ou `modelo:curar` | **muda**: duas seções, "Modelos da instituição" e "Modelos do GPS". Parâmetros de sempre: `busca`, `categoria`, `edital` |
| GET | `modelos-de-edital/gps/<slug:chave>` | `interface:modelo-de-referencia` | idem | o detalhe do modelo do GPS. Com `edital=<uuid>`: a aplicabilidade e o campo da âncora. Com `edital` e `ancora=AAAA-MM-DD`: também a conferência das datas calculadas e a ação "Usar este modelo com estas datas" (FR-10454). Nada é gravado |
| POST | `modelos-de-edital/gps/<slug:chave>/aplicar` | `interface:modelo-de-referencia-aplicar` | `edital:elaborar` no escopo do destino | campos `edital`, `ancora` (data, `AAAA-MM-DD`), `revisao`, `chave_idempotencia`, `confirmar_troca` (opcional) |

## Respostas

- **Sem identidade**: a página de identificação, como toda a gestão.
- **Sem permissão**: 403 explicado, a recusa da área.
- **Chave inexistente, retirada, ou versão cujo arquivo não confere** (research T-010): 404,
  indistinguíveis. Cada `raise Http404` nova entra no inventário de negativas da `033`.
- **Destino fora do escopo, sem `edital:elaborar` ou fora da elaboração**: 404, a regra da `188`.
- **Sem `ancora`, ou data inválida**: o detalhe de novo, com a recusa junto do campo, e nada
  gravado.
- **Aplicação bem-sucedida**: 302 para `compor/identificacao?salvo=modelo`, como a `188`.
- **Rascunho não vazio sem confirmação**: a página de confirmação da `188`, com o que será
  descartado; a âncora atravessa a confirmação num oculto.
- **Recusa do domínio**: o detalhe de novo, com a mensagem.
- **Curador**: o detalhe do modelo do GPS não tem ação de curadoria nenhuma (FR-10436).

## A biblioteca

- Seção "Modelos da instituição" primeiro, depois "Modelos do GPS" (D-009 da spec).
- A seção sem modelo diz isso em uma linha; a seção que o filtro esvazia diz que nada dela
  corresponde (FR-10409, FR-10411).
- O cartão do modelo do GPS é o cartão da `188` (UX-1120), com a etiqueta "Modelo do GPS" como
  primeira etiqueta, e a origem em linha discreta: "Adaptado do Edital N/AAAA do Cefor/Ifes ·
  versão N, de DD/MM/AAAA".
- A seção "Fora da biblioteca", do curador, continua só com os modelos da instituição.

## O detalhe do modelo do GPS

Na ordem da `188` (UX-1122), com o que esta feature acrescenta:

1. "Quando usar".
2. Com Edital de destino: a aplicabilidade, o campo "Quando abrem as inscrições?" (o rótulo vem da
   âncora do modelo), a linha de orientação (UX-2103), a frase da verificação (UX-2102) e "Calcular
   as datas". Com a data: a tabela das datas calculadas com as marcas (UX-2108) e "Usar este modelo
   com estas datas", que envia a mesma data.
3. "O que vem" e "O que você revisa", lado a lado; "O que você revisa" inclui "Trechos do edital de
   referência", com o lugar de cada um, e os anexos esperados em "Anexos".
4. "O que não vem".
5. "Leia o modelo inteiro" (FR-10413): o texto de cada seção e o Cronograma em distâncias da âncora,
   recolhidos por padrão.
6. Rodapé: a origem, a versão, a data de lançamento e as limitações conhecidas.

## Composição

- `compor_identificacao.html`: o item "Partir de um modelo da instituição" passa a "Partir de um
  modelo", com a mesma condição, e leva à mesma biblioteca. O detalhe da `188` aberto sem destino
  passa a citar o nome novo.
- `compor_base.html`: quando a origem mais recente é `APLICAR_MODELO_DE_REFERENCIA`, o banner diz
  "Este Edital partiu do modelo do GPS «nome», versão N", o edital de referência, a data da âncora e
  os itens a revisar por categoria, com link para a etapa. Nenhum link para página de gestão.
- O rótulo da trilha: "a partir do modelo do GPS «nome», versão N, com as inscrições em
  DD/MM/AAAA".
