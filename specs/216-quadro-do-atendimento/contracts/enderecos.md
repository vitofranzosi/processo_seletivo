# Contrato dos endereços (216)

Base: `editais/<edital>/marcos/<marco>/convocacao`. Toda rota leva `?lista=<lista>` quando não é a ampla.

| Rota | Método | O que faz | Quem |
|---|---|---|---|
| `…/convocacao` | leitura | a tela, com o quadro da consulta | condução, alocação do Perfil, auditoria |
| `…/convocacao/<convocacao>` | leitura | **nova**: a página da pessoa | os mesmos |
| `…/convocacao/vencidos` | leitura | **nova**: a conferência do lote | quem conduz |
| `…/convocacao/vencidos` | envio | confere o texto de novo, ou registra | quem conduz |

As demais rotas de ato, documentos e histórico ficam.

## Parâmetros da relação

`grupo`, `passo` (repetível), `entrega`, `falta`, `pendente`, `requerimento`, `q`, `ordem`, `pagina`. Valores no
[data-model](../data-model.md). A página da pessoa e a dos documentos recebem os mesmos, para saber as vizinhas e a volta.
**Nenhum deles autoriza nada**: a pessoa fora do alcance é recusada com ou sem eles.

## Depois de um ato

| Ato | Praticado em | Volta para |
|---|---|---|
| desfecho, indeferimento, atestado, reenvio, correção, renúncia | página da pessoa | a mesma página, com o resultado, a próxima e a volta à relação |
| correção, que cria convocação nova | página da pessoa | a página da vigente |
| conferência de documento | página dos documentos | como hoje, com a próxima **da relação** |
| convocar uma pessoa, titulares, pendentes, aviso | tela da convocação | como hoje; *"Ver esta convocação"* leva à página da pessoa |
| não atendimento em lote | conferência do lote | tela da convocação, em *decididas* |

O formulário leva a relação em campos; o servidor remonta o endereço. Endereço pronto vindo do pedido MUST NOT ser seguido.

## Recusas

| Situação | Resposta |
|---|---|
| Convocação de outro escopo, Edital, Perfil não alocado, ou inexistente | 404 |
| Convocação sucedida por correção | redireciona à vigente da mesma chamada |
| Convocação de outro marco que não o do endereço | 404 |
| Convocação de outra lista que não a do endereço | abre: a lista é a da convocação, e a do endereço é ignorada |
| Quem lê e não conduz abre a conferência do lote | a recusa de autorização de hoje |
| Conferência do lote sem ninguém no alcance | volta à tela, com a frase do comando |
| Alcance mudou, na confirmação | 409, a conferência com o alcance de agora e a razão |
| Texto mudou, na confirmação | 422, a conferência com o texto novo |
| Processo que não aceita mudança | 409, sem botão |

## Âncoras

Ficam: `numeros`, `titulares`, `pendentes`, `fila`, `regularizar`, `avisar-pendencias`, `chamadas`, `vencidos`,
`vencidas-uma-a-uma`. As três últimas apontam para o quadro. Saem: `chamada-N` e `convocacao-<id>`.
