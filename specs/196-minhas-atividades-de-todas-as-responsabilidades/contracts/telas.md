# Contrato das telas

A referência visual é o [wireframe aprovado](../wireframes.html) (UX-1505). Este contrato fixa o que
os testes verificam: endereços, parâmetros, grupos, a anatomia da linha e os textos que não mudam sem
decisão. Nenhuma rota nova; nenhuma rota some.

## Minhas atividades — `GET /gestao/minhas-etapas`

Mesmo endereço e mesmo nome de rota (`interface:minhas-etapas`) da `160`. Não exige permissão: sem
base nenhuma, é o estado vazio de hoje.

### Parâmetros (todos opcionais, todos por GET)

| Parâmetro | Exemplo | Efeito | Inválido |
|---|---|---|---|
| `edital` | `?edital=<uuid>` | só as linhas daquele Edital, em todos os grupos | mostra tudo, 200 |
| `papel` | `?papel=publicador` | só as linhas daquela base | mostra tudo, 200 |
| `situacao` | `?situacao=aguardando` | só aquele grupo; o resumo continua com os quatro números | mostra tudo, 200 |
| `mostrar` | `?mostrar=requerem` | abre o grupo além de `LINHAS_POR_GRUPO` | ignora |
| `agrupar` | `?agrupar=edital` | agrupa por Edital, com a situação na coluna | o padrão |

Nenhum valor produz 404 nem 403 (o inventário de negativas da `033`). Os parâmetros se combinam.

### Ordem dos blocos

1. Título "Minhas atividades" e a frase de abertura.
2. "N Editais não puderam ser lidos agora", com os links — só quando há (FR-9839).
3. O resumo (FR-9850), quando `Resumo.mostra`.
4. Os filtros: Edital (com mais de um Edital), papel (com mais de uma base), "Filtrar".
5. **Requerem sua ação** · `N em M Editais` — e, logo abaixo, **Se for preciso** · `K`, quando há.
6. **Impedidas** · `N`.
7. **Aguardando prazo** · `N` — recolhido quando o grupo 5 tem linha.
8. (MA-2) **Aguardando outros responsáveis** — não renderizado nesta spec.
9. Recolhidos: "Suas Etapas de avaliação · N", "Comissões que você integra · N", "O que esta página não
   mostra".

### A linha (UX-1506)

| Coluna | Conteúdo | Regras |
|---|---|---|
| Situação | sinal + palavra: `! Vencida`, `● Agora`, `↺ Refazer`, `⊘ Impedida`, `○ Se preciso`, `◷ dd/mm` | nunca só símbolo nem só cor (a UX-715 da `160`) |
| Ação e contexto | o ato (link, salvo em "Aguardando prazo") e o contexto, que começa pelo Edital | o ato é a frase da derivação (FR-9808) |
| Por que é seu | uma pílula por base, atribuídas primeiro | some quando a página tem uma base só (a vai para o título) |
| Quando | a data e a origem: "desde 17/12 · ordem emitida", "período terminou em 15/12 · período da Etapa, no Cronograma" | "Vencida" só nas origens estruturais (FR-9849); nunca "atrasado" |
| Botão | o verbo da tela de destino | primário só em "Requerem sua ação"; "Impedidas" tem botão só quando a pessoa resolve |

A linha de "Impedidas" diz "resolve ‹quem›" na coluna "quando" (UX-1502).

### Arranjos (UX-1507, SC-3613)

Pela largura da lista: cinco colunas acima de ~760 px; quatro (papel sob o contexto) de ~480 a ~760
px; empilhado abaixo de ~480 px, sem a origem da data. Sem rolagem horizontal em 1440, 1366, 1280,
1024, 390 e 375 px.

### Textos que não mudam sem decisão

| Onde | Texto |
|---|---|
| grupo | "Requerem sua ação", "Se for preciso", "Impedidas", "Aguardando prazo" |
| vazio verdadeiro | "Nada depende de você agora." (sem "no que esta página cobre" quando a nota de cobertura não tiver mais pendência de responsável fora, FR-9838) |
| vazio filtrado | "Nenhuma atividade ‹filtro›." com "Mostrar tudo" |
| resumo | "N requerem sua ação", "N vencida(s)", "N impedidas", "N aguardando prazo" |

## Lista de Processos — `GET /gestao/`

A faixa "Ações disponíveis para você" sai (R-014). No lugar, uma frase sob o título: "O que depende de
você está em Minhas atividades.", com o link, **sem número**. A frase "Nenhum ato… aguarda você" deixa
de existir. O custo da Lista não sobe.

## Centro de Controle — `GET /gestao/editais/<id>/` (o detalhe do Edital, rota `interface:detalhe`)

Muda uma coisa, para o Gestor (R-002, Q-MA-1):
- num Processo **com** presidência ativa, o Gestor sem vínculo vê os atos de condução em "Com outros
  papéis — Quem conduz a seleção", **com o link** do ato;
- num Processo **sem** presidência ativa, vê-os como seus, como hoje.

E acrescenta, para toda pessoa, as naturezas novas do R-011 (publicar as inscrições, instruir o
recurso, alocar membros, incluir na agenda publicada) e o "quem resolve" onde faltava.
