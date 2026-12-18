# Quickstart: verificar Minhas atividades de todas as responsabilidades

O roteiro de quem confere cada incremento pela interface, com os cenários de treinamento (Princípio VI
da Constituição: pelo canal do ator, sem shell para praticar ato). A suíte automática não depende dele
(R-017); ele é a verificação humana do SC-3600 e do SC-3601. A forma esperada da página está no
[wireframe aprovado](wireframes.html) e no [contrato das telas](contracts/telas.md).

## Antes

1. Banco próprio, migrado e preparado (`make preparar`, com `DB_NAME` próprio passado como variável
   do `make`, porque o `.env` da worktree vence o ambiente).
2. Os cenários carregados, com a chave ligada no ambiente **do comando**:

   ```bash
   CENARIOS_DE_TREINAMENTO=true uv run python manage.py carregar_cenarios_de_treinamento --banco <banco>
   ```

3. O servidor com o seletor de identidade (`INTERFACE_SELETOR_IDENTIDADE=true`), em `localhost`.
4. Entre pela "Área de gestão" → "Acessar ambiente de demonstração", com as identidades do guia da
   equipe (`treino.presidencia`, `treino.avaliacao1`, `treino.avaliacao2`, `treino.formalizacao`) ou
   com um papel de "Responsabilidades da unidade".

**Cenários que ainda não existem** — dependência da CEN-1 — estão marcados abaixo. A
[rastreabilidade](rastreabilidade.md) lista, linha a linha da matriz, o que cada um precisa trazer.

## Incremento A — a central sobre as bases de hoje

| # | Quem | Onde | Esperado |
|---|---|---|---|
| A1 | `treino.presidencia` | Minhas atividades | resumo com quatro números; "Requerem sua ação" sem nenhuma linha "Se preciso" contada; a ordem é vencida → prazo → sem prazo; filtro de Edital com contagem |
| A2 | `treino.avaliacao1` (C05) | Minhas atividades | "Avaliar N inscrições" com "até dd/mm · período da Etapa, no Cronograma"; sem resumo se tudo cabe na primeira tela |
| A3 | `treino.avaliacao1`, com o período da Etapa já terminado | Minhas atividades | a mesma linha como **Vencida**, no topo — **CEN-1**: Etapa com período terminado e avaliação pendente |
| A4 | `treino.presidencia` (C12) | Minhas atividades | "Chamar a próxima da fila", se aparecer, está em "Se for preciso", fora do número |
| A5 | qualquer | Minhas atividades, a 1024 px e a 375 px | sem rolagem lateral; quatro colunas a 1024, empilhado a 375; o resumo em grade no celular |

## Incremento B — os papéis da unidade

| # | Quem | Onde | Esperado |
|---|---|---|---|
| B1 | `treino.presidencia` emite a ordem no SIM04 (C04); depois, o **Publicador** | Minhas atividades | "Publicar o resultado · SIM04/2026", "como Publicador", com o link da tela de publicação (SC-3601, primeiro caso) |
| B2 | Publicador, com o resultado pendente em mais de um Edital | Minhas atividades | uma linha por Edital, ou um grupo — **CEN-1**: ordem emitida e resultado não publicado em mais de um Edital |
| B3 | Julgador de recursos (C08) | Minhas atividades | "Decidir recursos (1)"; e a Lista **não** tem mais a faixa |
| B4 | Elaborador → Homologador → Publicador (C01) | Minhas atividades de cada um | "Continuar a elaboração", com quem iniciou; depois do envio, "Homologar o Edital" ao Homologador; depois, "Conferir e publicar o Edital" ao Publicador que não homologou |
| B5 | `treino.presidencia` (C17) | Minhas atividades | "Designar quem recebe os documentos" (SC-3601, segundo caso) |
| B6 | `treino.formalizacao` designada (C16) | Minhas atividades | "Exportar os documentos de 3 pessoas aptas", "designada a você" |
| B7 | Gestor (C03, sem comissão) | Minhas atividades | "Constituir a comissão e designar a presidência" |
| B8 | Gestor, Processo sem presidência ativa com condução pendente | Minhas atividades e o Centro | a condução, "por gestão"; o Centro diz o mesmo (SC-3601, terceiro caso) — **CEN-1**: Processo sem presidência ativa |
| B9 | Gestor, num Processo **com** presidência (C04) | o Centro do SIM04 | a condução em "Com outros papéis", **com** o link; a página do Gestor não a tem |
| B10 | Gestor (C14), depois de encerrar o Edital | Minhas atividades | "Encerrar o Processo" |
| B11 | uma pessoa com presidência e papel de Publicador | Minhas atividades | "Publicar o resultado" uma vez só, com "Presidência" e "Publicadora" (SC-3602) |

## Incremento C — as naturezas novas

| # | Quem | Onde | Esperado |
|---|---|---|---|
| C1 | `treino.presidencia` (C08) | Minhas atividades e o Centro | "Instruir o recurso", com o link da peça |
| C2 | Publicador | Minhas atividades | "Publicar a relação de inscrições recebidas" — **CEN-1**: inscrições encerradas e relação não publicada |
| C3 | `treino.presidencia` (C03, depois de constituir a comissão) | Minhas atividades | "Alocar membros à Etapa" |
| C4 | `treino.presidencia` | Minhas atividades | "Incluir na agenda publicada…" — **CEN-1**: agenda publicada e participante novo |

## Incremento D — retificar como saída

| # | Quem | Onde | Esperado |
|---|---|---|---|
| D1 | `treino.presidencia`, Edital com a extração sem data | Minhas atividades | "Congelar a relação" em **Impedidas**, "resolve quem elabora Retificações" — **CEN-1** |
| D2 | Elaborador, mesmo Edital | Centro de Controle do Edital | a saída por Retificação está no Centro; Minhas atividades dele não a traz (decisão de 18/12) |

## Sempre

- Nenhuma tela da página diz "atrasado" nem "seu prazo" (SC-3605).
- Todo link, seguido com a mesma identidade, abre a tela do ato sem recusa (SC-3604).
- "Nada depende de você agora" só aparece para quem não tem linha em nenhum Centro da unidade (SC-3603).
