# Pesquisa — o Requerimento de Matrícula dentro da jornada

Revisão crítica da proposta técnica da auditoria contra a `main` em `29278f4c`, e as decisões de
desenho desta feature. As três primeiras vieram do usuário; as demais são desta pesquisa.

## Investigação complementar (15/12/2026)

Reproduzida por teste contra PostgreSQL, com as fixtures da `118` e da `029`:

| Pergunta | Resultado |
|---|---|
| Sucessor em rascunho: o dossiê | `para_o_dossie(...)["enviado"] == False` |
| Sucessor em rascunho: a exportação | `declaracoes_de` lista a pessoa em `faltando`; a geração é recusada pela SC-149 da `031` |
| Sucessor em rascunho, prazo vencido | leitura "O prazo terminou", escrita fechada, `enviar` recusa com `prazo_da_convocacao_decorrido`: **a pessoa não sai mais desse estado** |
| *Na inscrição*, período encerrado | `gravar` e `enviar` aceitos; a submissão em seguida recusa com `registration_closed` |
| Duplo clique em *Enviar requerimento* | um POST só (auditoria, D5) |

**Legado.** Cadeias `[ENVIADO, RASCUNHO]` podem existir por dois caminhos: o *Salvar a atualização*
de hoje e uma redação anterior de `autorizacao_para_atualizar`, que criava o sucessor no clique em
*Conferir e atualizar* (o comentário da função registra o defeito e o conserto). Nada no esquema
distingue as duas origens, e nenhuma delas tem aceite no sucessor. O *na inscrição* fora do período
deixou outra forma de legado — requerimento enviado de inscrição nunca enviada —, que não trava
nada: ele só alimenta a cópia para a frente (FR-377 da `029`), que é o uso correto de uma declaração
enviada.

## D-001 — A atualização é um ato único

Decisão do usuário. Ver a §2 da spec.

**Como.** Um comando novo, `enviar_atualizacao`, faz numa transação o que hoje são dois atos: a
autorização (a de `autorizacao_para_atualizar`, inalterada), a conferência da versão, do texto e do
aceite (a mesma de `enviar`, extraída para uma função comum), a comparação "nada mudou", a
completude e a inserção do sucessor **já em `ENVIADO`**. O gatilho da `0002` protege `UPDATE` e
`DELETE` de linha enviada, e não `INSERT`: o sucessor nasce enviado sem tocar em linha protegida. As
restrições de banco existentes bastam — um sucessor por requerimento, sucessor exige convocação,
enviado exige instante e aceite. Nenhuma migration.

**Concorrência.** A tela manda o identificador do enviado que exibiu; o comando recusa se ele não for
mais o vigente. Duas abas que passem juntas pela conferência esbarram na restrição de um sucessor por
requerimento; a violação, tomada num ponto de salvamento, vira a mesma recusa de conflito.

**`atualizar` sai.** Ele é o único criador de sucessor em rascunho (FR-9121); mantê-lo deixaria a
porta que esta feature fecha.

## D-002 — A escrita encerra com a atividade

Decisão do usuário. **Como**: a pergunta do *na inscrição* é a que fecha o rascunho da inscrição,
`recebe_inscricoes` (estado do Edital + período lido do conteúdo vigente), sobre a inscrição em
rascunho. Ela é **injetada** no domínio, como `prazo_decorrido` e `estado_final_do_processo` já são, e
vale só para o requerimento raiz: o sucessor é governado pela convocação que o autoriza. O Processo em
estado final passa a fechar também o *na inscrição* — a decisão que a FR-408 da `029` deixou
pendente, e que o usuário tomou ao pedir "somente leitura" em estado final.

A Retificação que prorroga o período muda o conteúdo vigente, e a mesma pergunta passa a responder
"aberto": não há passo próprio de reabertura. A recusa é a mesma do rascunho da inscrição
(`registration_closed`), na ordem Processo final → inscrição encerrada → prazo da convocação.

## D-003 — Depois de enviar na inscrição, a pessoa volta à inscrição

Decisão do usuário. **Como**: a mensagem não vai para o topo da página, onde a âncora a esconderia
(UX-1143) e onde ficaria a quatro telas de *Revisar inscrição* no celular; ela vai **dentro do cartão
do Requerimento**, e o redirecionamento ancora no cartão, que é seguido pela barra de ação. Mensagem e
próximo passo caem juntos na tela (UX-1142).

## D-004 — Sem diálogo de "alterações não salvas"

*Alternativa considerada*: avisar ao sair do formulário com campos alterados. **Recusada.** O portal
não tem esse padrão (nenhum `beforeunload` nas folhas de script dele), e o `confirm()` nativo é
suprimido no painel do app e inconsistente entre navegadores. Criar um padrão novo contrariaria a
UX-1145. O que a pessoa precisa saber cabe numa frase junto das ações: só *Guardar* e *Enviar*
gravam (FR-9114). *Guardar* continua a um clique, e nada se perde do que já foi guardado.

## D-005 — Recusa depois da gravação volta por redirecionamento

Hoje *Enviar* grava e depois envia, em dois atos; a recusa do envio (aceite, campo faltando, Edital
retificado) responde ao `POST` com a página, e a entrada desse `POST` no histórico só se reabre
reenviando o formulário — é o `ERR_CACHE_MISS` da auditoria. Como o preenchimento **já foi gravado**
nesses casos, a página relida do banco mostra exatamente o que a pessoa digitou: a recusa vai para a
sessão e a resposta é um redirecionamento. A recusa que impede a própria gravação (revisão obsoleta,
escrita fechada) continua respondendo ao `POST`, porque ali o que a pessoa digitou não está no banco.

*Alternativa recusada*: guardar o `POST` na sessão para redirecionar sempre. Seria pôr filiação,
documento e endereço numa segunda tabela, sem necessidade.

## D-006 — Legado: concluir com aceite, diagnosticar, e não decidir o resto

**O que esta feature faz** (FR-9122, FR-9123):

1. A página reconhece o sucessor em rascunho de um enviado e o apresenta como *atualização iniciada e
   não enviada*, dizendo que o enviado anterior continua registrado. Com a escrita admitida, a
   pessoa o completa e o envia pelo envio de sempre, que já exige aceite e recusa "nada mudou". A
   promoção acontece só pelo ato dela.
2. Um comando somente leitura, `diagnosticar_atualizacoes_nao_enviadas`, lista essas cadeias por
   Edital, com o estado da convocação autorizadora, sem dado declarado.

**O que fica para decisão (Q-1 da spec)**: a cadeia cuja escrita já fechou. As alternativas, todas
alteram registro ou leitura:

| | Alternativa | Custo | Risco |
|---|---|---|---|
| a | **Ato da gestão** "desconsiderar a atualização não enviada", com motivo e trilha, que retira o rascunho da vigência sem apagá-lo | status novo ou ato append-only, uma migration, uma tela | baixo: ato explícito, auditável, por pessoa autorizada |
| b | Leitura: rascunho sucessor com a escrita fechada deixa de ser vigente | uma regra de leitura em `vigentes` | é a opção B recusada, só que restrita; muda a leitura sem ato |
| c | Nada; a gestão trata fora do sistema, caso a caso | zero | a exportação do Edital fica recusada |

**Recomendação**: rodar o diagnóstico em produção primeiro. Zero cadeias com a escrita fechada →
nada a decidir. Havendo, **a alternativa (a)**: ela não promove nada, não apaga nada, e deixa
registrado quem decidiu e por quê — o padrão da casa para mudar o efeito de um registro.

## D-007 — O destino é uma função, e não um parâmetro

Uma função do portal responde o destino de volta a partir da Inscrição e da convocação vigente
(FR-9101). Ela serve ao link do topo, ao rótulo de *Guardar* e aos redirecionamentos.
*Alternativa recusada*: `?next=`. Seria redirecionamento aberto, e a origem que importa é sempre
deduzível do estado — a pessoa que chega ao Requerimento pela convocação tem convocação vigente; a
que chega pela inscrição em rascunho, não.

O destino não decide o **comportamento** depois de cada ato: enviar *na inscrição* volta à inscrição;
enviar *na convocação* fica no enviado (a `118`); guardar volta ao destino; a recusa fica.

## D-008 — A revisão conta o Requerimento pela tela, e não pelo comando da inscrição

`pendencias_para_enviar` serve também à recusa da submissão, que já tem a recusa própria do
Requerimento (`_conferir_o_requerimento`) — e com mensagem e código próprios. Pôr o Requerimento ali
mudaria o código da recusa e a ordem das conferências da submissão. A revisão compõe as duas
perguntas — documentos e Requerimento —, cada uma do seu dono, e o comando continua como está.
