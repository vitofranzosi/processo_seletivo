# Validação — o Requerimento de Matrícula dentro da jornada

**Data** 2026-12-15 · **Branch** `claude/189-requerimento-na-jornada` · **Base** `main` em `29278f4c`

## 1. A definição de pronto

> O candidato consegue realizar toda a jornada sem ambiguidades, sem depender do botão Voltar do
> navegador e sem comprometer o estado de uma obrigação anteriormente cumprida.

| Parte | Como foi demonstrada | Resultado |
|---|---|---|
| Toda a jornada, sem o Voltar | `test_da_vitrine_ao_comprovante_sem_o_voltar`, a 375, 768 e 1280 px: um só endereço digitado (a vitrine), nenhum `go_back`, nenhum atalho de estado; termina no comprovante | 5 de 5 jornadas passam (3 larguras na inscrição, 2 na convocação) |
| Sem ambiguidade | o enviado com a inscrição em rascunho diz "Falta enviar a inscrição"; a revisão diz "Falta enviar: Requerimento de Matrícula"; nenhuma tela diz "Inscrição enviada" antes do comprovante | TJ, NV |
| Obrigação cumprida preservada | atualização enviada, cancelada, abandonada, recusada e concorrente: convocação, dossiê e exportação seguem lendo o enviado | AT, TJ, NV |

## 2. Suíte

Contra PostgreSQL, 4 workers, nesta worktree (`DB_NAME=ps_189`), com os grupos `dev` e `navegador`
e **sem** o grupo `assistente`, em 15/12/2026:

- primeira passada: **22.928 passando, 25 pulados, 1 falha** em 691 s. A falha foi
  `test_toda_pasta_de_specs_aparece_na_tabela_de_incrementos`: faltava a linha da `189` na tabela do
  README. Corrigida, o arquivo passa (8 de 8 com o guardião das citações).
- `ruff check` e `ruff format --check`: verdes. `manage.py check` e
  `makemigrations --check --dry-run`: sem mudança — nenhuma migration nesta feature.

Os 25 pulados **não foram comparados com a `main`** caso a caso (a regra do CLAUDE.md é comparar
listas). Nenhum dos testes desta feature pula: cada arquivo novo, rodado sozinho, termina sem
pulado. A diferença para os números do CLAUDE.md vem da configuração (sem `assistente`, com
`navegador`) e dos pulados sob demanda que chegaram depois da medição dele (piloto e PDF/A).

**Os testes novos falham contra o comportamento anterior** (SC-3156). Restaurados numa cópia de
trabalho temporária o envio que volta para si mesmo e o sucessor em rascunho, **12 casos falham**,
entre eles as 5 jornadas em navegador, 4 de tela e 7 de integração; o código foi restaurado em
seguida e a suíte desta feature voltou ao verde.

**Testes da feature**:

| Arquivo | Casos |
|---|---|
| `tests/integration/requerimentos/test_atualizacao_atomica.py` (novo) | 15 |
| `tests/integration/requerimentos/test_disponibilidade_na_inscricao.py` (novo) | 9 |
| `tests/integration/requerimentos/test_diagnostico_de_atualizacoes.py` (novo) | 3 |
| `tests/interface/test_requerimento_na_jornada.py` (novo) | 18 |
| `tests/navegador/test_jornada_do_requerimento.py` (novo) | 5 |
| `test_sucessao.py`, `test_processo_em_estado_final.py`, `test_portal_sucessao.py`, `test_portal_requerimento.py` (reescritos onde a regra mudou, com a redação anterior anotada) | — |

## 3. Achado → requisito → mudança → teste

| Achado | Requisitos | Mudança | Testes |
|---|---|---|---|
| RM-01 — beco depois do envio | FR-9101, FR-9102, FR-9105, FR-9107 | destino derivado; envio *na inscrição* volta ao cartão | TJ, NV |
| RM-02 — falsa conclusão | FR-9102, FR-9107, FR-9108, UX-1144 | frases do enviado e do cartão | TJ, NV |
| RM-03 — sem contexto nem volta | FR-9103, FR-9105, FR-9106, FR-9111 | etapas, contexto, volta, rótulos de *Guardar* | TJ, NV |
| RM-04 — revisão sem o Requerimento | FR-9109 | pendência na revisão, sem formulário | TJ, NV |
| RM-05 — dependência do Voltar | FR-9104, FR-9102 | recusa pós-gravação por redirecionamento; envio volta à inscrição | TJ, NV |
| RM-06 — atualização desfaz o cumprido | FR-9115 a FR-9123 | `enviar_atualizacao`; `atualizar` retirado; legado; diagnóstico | AT, DG, TJ, NV, SU |
| RM-07 — escrita fora da janela | FR-9124 a FR-9129 | inscrição encerrada e Processo final no domínio | DI, PF, TJ |
| RM-08 — caixa do aceite | FR-9113 | padrão `.papel` | TJ; medida abaixo |
| RM-09 — sucesso com cara de pendência | FR-9112 | `situacao aberto` com ✓ | TJ |
| RM-10 — enviado inalcançável | FR-9110 | link na inscrição enviada | TJ |
| RM-15 — cobertura | FR-9130, FR-9131 | 4 arquivos de teste novos, 2 reescritos | — |

A matriz completa, requisito a requisito, está em [rastreabilidade.md](rastreabilidade.md).

## 4. AS-IS × TO-BE

As capturas AS-IS são as da auditoria (`doc/auditoria-requerimento-na-jornada-2026-12-15/capturas/`);
as TO-BE saem da jornada permanente, com `NAVEGADOR_CAPTURAS`, e estão em
`doc/auditoria-requerimento-na-jornada-2026-12-15/depois/`.

| Momento | AS-IS (auditoria) | TO-BE (implementado) |
|---|---|---|
| Revisão antes do Requerimento | `B-na-inscricao/02-revisao-sem-requerimento.png`: formulário de envio completo, nenhuma menção | `...-1280--02-revisao-com-o-requerimento-pendente.png`: "Falta enviar: Requerimento de Matrícula", com o link, e sem o formulário |
| O formulário | `E-375/02-requerimento.png`: sem etapa, sem volta, sem contexto; aceite esticado | `...-375--03-requerimento-a-preencher.png`: etapa 1 de 3, "← Voltar à sua inscrição", Edital e vaga, aceite ao lado do rótulo, "Guardar e voltar à inscrição" |
| Depois de guardar | `B-na-inscricao/05-depois-de-guardar.png`: a mesma página, no topo | `...-375--04-inscricao-depois-de-guardar.png`: a inscrição, no cartão, "ainda não foi enviado" |
| **Depois de enviar — o relato** | `B-na-inscricao/07-depois-de-enviar.png`: "Enviado", 2.705 px, nenhuma ação | `...-375--inscricao-depois-de-enviar-so-a-tela.png`: a mensagem "Agora revise e envie a sua inscrição" e *Revisar inscrição* **na mesma tela do celular** |
| O Voltar | `B-na-inscricao/voltar.json`: 3 toques, o 1º em `ERR_CACHE_MISS` | não é mais necessário: a jornada termina no comprovante só por cliques |
| Conferir e atualizar | `C-na-convocacao-B/08..11`: "Salvar a atualização" → rascunho → a convocação volta a pedir "Preencher" | `test_na_convocacao...-375--01-conferir-e-atualizar.png` e `--02-depois-de-atualizar.png`: declaração, aceite, *Cancelar*, *Enviar atualização*; a convocação continua com "Conferir o Requerimento de Matrícula enviado" |

As capturas TO-BE saem da suíte, e não de maquete: elas são reproduzíveis com
`NAVEGADOR_CAPTURAS=<pasta>` sobre `tests/navegador/test_jornada_do_requerimento.py`.

## 5. Registros legados (RM-06)

**Por que pode haver legado.** Cadeias `[enviado, rascunho]` nasceram por dois caminhos: o
*Salvar a atualização* de antes da `189` e uma redação mais antiga de `autorizacao_para_atualizar`,
que criava o sucessor no clique (o comentário da função registra o defeito). Nenhum dos dois tem
aceite no sucessor, e o esquema não distingue um do outro.

**O que acontece com eles depois desta feature.** Nada muda no banco. A leitura também não: o
rascunho continua sendo o vigente (a opção B foi recusada), e por isso, enquanto ele existir:

| Leitor | Com a convocação aberta | Com a escrita fechada |
|---|---|---|
| Portal | "Atualização iniciada e não enviada", o enviado anterior a um clique; a pessoa conclui **com o aceite** | idem, sem ação de escrita |
| Convocação e acompanhamento | "Preencher Requerimento de Matrícula" até a pessoa enviar | o Requerimento aparece como não enviado |
| Dossiê | rascunho, dito como rascunho | idem |
| Exportação | a geração é recusada (SC-149 da `031`) até a pessoa enviar | **recusada sem saída pela aplicação** |

**O diagnóstico, somente leitura.** `manage.py diagnosticar_atualizacoes_nao_enviadas [--csv]` lista
as cadeias por Edital, com protocolo, inscrição, datas e se a escrita está aberta ou fechada, e o
motivo. Não mostra dado declarado, e roda numa transação somente leitura do PostgreSQL. **Não foi
executado em produção**: esta sessão não tem acesso a ela, e não deve ter.

**Recomendação (Q-1 da spec, decisão D-006 da pesquisa):** rodar o diagnóstico; com zero cadeias de
escrita fechada, não há o que decidir. Havendo, adotar um **ato da gestão** — "desconsiderar a
atualização não enviada", com motivo e trilha — que retira o rascunho da vigência sem apagá-lo nem
promovê-lo. Esse ato pede uma migration e uma tela, e por isso não entra nesta feature sem a sua
decisão.

## 6. Limitações

- **Firefox e WebKit não foram exercitados.** Só o Chromium está instalado nesta máquina e no CI;
  instalar os outros dois é download que não fiz sem pedir. As jornadas não dependem de nada próprio
  do Chromium: são links, formulários e uma âncora.
- **O diagnóstico de legado não rodou em produção** (sem acesso). O efeito do legado foi reproduzido
  em teste, com a cadeia montada como o código antigo a montava.
- **A prorrogação por Retificação foi provada na pergunta**, e não por uma Retificação publicada: o
  teste mostra que `_inscricao_recebe_envio` lê o período do conteúdo que recebe, e `apurar` lhe
  passa o conteúdo vigente.
- **Os 25 pulados não foram comparados lista a lista com a `main`.**
- **A Visão do Sistema e as Novidades do GPS** entraram no mesmo PR (`#requerimento-na-jornada`
  e a nota `requerimento-dentro-da-inscricao`). A nota tem a data de 15/12: se o merge for noutro
  dia, a data muda junto, porque ela é a do merge.

## 7. Fora do escopo

RM-11 (sessão expirada no portal), RM-12 (falha de rede; FR-042 da `009`), RM-13 (não reproduzido;
a proteção existente fica), RM-14 (data de nascimento em três lugares), E12 (medida do formulário) e
o comprovante da inscrição (documento oficial conferido por resumo).
