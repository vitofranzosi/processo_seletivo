# Parecer de prontidão — Comunicados do Edital (spec 192)

*16/12/2026, sobre a `main` em `c10ce4bb`. Nada foi implementado, migrado nem commitado. Fundamento:
[auditoria dos comunicados](auditoria-comunicados-2026-12-16.md) e a seção de decisões de 16/12, que
prevalece.*

## 1. Onde está

| Artefato | Caminho |
|---|---|
| Spec | [`specs/192-comunicados-do-edital/spec.md`](../specs/192-comunicados-do-edital/spec.md) |
| Plano | `plan.md` (com a revisão dos wireframes e a coordenação com outras frentes) |
| Pesquisa técnica | `research.md` (T-001 a T-024, com as medições de 16/12) |
| Modelo de dados | `data-model.md` |
| Contratos | `contracts/atos.md` (comandos, recusas, rotas), `contracts/telas.md` (wireframes finais) |
| Roteiro | `quickstart.md` (seis cenários pela interface) |
| Tarefas | `tasks.md` (57 tarefas, 9 fases) |
| Checklist | `checklists/requirements.md` |

**Numeração.** A pasta é a **192**: o PR #610 ocupa a 191. Faixas: **FR-9400 a 9481, SC-3200 a 3210,
UX-1200 a 1211**, numa centena redonda acima do teto medido na `main` e no PR #610. As decisões da spec
são D-001 a D-010. A linha da 192 entrou na tabela de incrementos do `README.md`.

## 2. Decisões incorporadas

Q-COM-1 a Q-COM-12 entraram como a decisão de 16/12 as fixou, sem reabrir nenhuma. As quatro
**revistas** foram investigadas:

| Questão | Resultado da investigação | Onde |
|---|---|---|
| **Q-COM-5** — Processo encerrado | **Não conflita com a Constituição**, que não fala de Processo encerrado. **Conflita com uma invariante de spec**: a FR-035 da `001`, como foi implementada (`ensure_processo_accepts_changes`), com o precedente da FR-1244 da `066`, que recusa até o aviso sem efeito. Por isso virou a decisão de governança **G-1**, **aprovada pelo usuário em 16/12/2026** ("Aprovar a G-1") | FR-9432, G-1, T-004 |
| **Q-COM-8** — links no PDF | **Proporcional; entra no MVP.** O Edital já gera links PDF/A-2u que passam no veraPDF. A família de atos não tem link só porque `render_documento` não chega ao ramo das anotações. São 25–35 linhas, opt-in. Parágrafos e itens reusam `_paragrafos` e `_item` sem tocar o compositor. Limite: o endereço maior que uma linha fica sem link no PDF, com aviso na prévia e link na página | FR-9421–9423, D-004, T-010 |
| **Q-COM-11** — CPF e documento exposto | Detecção de **CPF válido** com `cpf_valido` (já existe, de domínio), que **recusa** a publicação e se apresenta como complementar. Documento exposto: não há precedente nenhum de restringir publicação (a `017` e a `148` dizem "não há despublicar"). Separei imutabilidade, acervo e disponibilidade pública e desenhei um ato de restrição, **sem implementar**. Virou **G-2** | FR-9460–9465, D-005, G-2, T-019 |
| **Q-COM-7** — suspensão | O desenvolvimento não espera. A liberação em produção espera L-1. Além do registro escrito, uma **chave por ambiente desligada em produção** torna a condição verificável | FR-9480, FR-9481, L-1, D-008 |

## 3. Escopo definitivo

Os 17 itens do MVP de 16/12, mais o que a investigação acrescentou:

- **Elaboração**: rascunho, edição e descarte (preservado e auditado), com vários rascunhos por Edital e
  gravação concorrente por revisão. Título e texto simples, com parágrafos, itens, URLs e e-mails.
- **Documento**: PDF/A composto pelo GPS, com links clicáveis, a frase fixa do caráter informativo e a
  autoridade responsável. A Autoridade Signatária é identificada, e não há assinatura digital.
- **Prévia e confirmação**: prévia em PDF marcada, assinada (o texto, o número e a data); confirmação com
  declaração gravada.
- **Publicação**: numeração "Comunicado nº N" por Edital, sem ano.
- **Correção**: tornar sem efeito, com substituto (na mesma transação) ou sem substituto (texto gerado).
  O anterior fica intacto, e a situação é derivada.
- **Portal**: lista "Edital e documentos", emendando a FR-133 da `024`, e uma **página pública própria**
  por comunicado, legível no celular.
- **Gestão**: o cartão do Centro (três mais recentes e o total), a página dos comunicados, o detalhe, o
  Relatório do Edital (página e PDF) e o Histórico.
- **Autorização**: capacidades `comunicado:elaborar` (Elaborador) e `comunicado:publicar` (Publicador),
  e a presidência pelo vínculo.
- **Estados**: Edital `PUBLICADO` ou `ENCERRADO` com Processo `ATIVO`. Cancelado recusa. Processo
  encerrado aceito só para comunicado (G-1, aprovada).
- **Exclusões**: reaproveitamento, biblioteca (188), importação (183, já recusada pelo esquema) e corpus
  do assistente.

**Fora**: abrangência por Perfil, upload, e-mail, destaque, vínculo a ato, modelos de texto, Kit, área
do candidato, suspensão e toda a frente B, e o ato de restrição da G-2.

## 4. Arquitetura

- **App próprio, `comunicados`**, para que o guardião "ninguém lê o comunicado" fique de uma regra só.
- **Duas tabelas**:
  - `RascunhoDeComunicado`, mutável;
  - `Comunicado`, append-only em três camadas: o `M` vai de **86 a 87**.
- **O sem efeito são colunas do ato que o produz**: FK única para o alvo. Uma **FK composta**, por SQL,
  prende o alvo ao mesmo Edital no banco.
- **O invólucro `comando_de_comunicado`**, e não `comando_de_comissao`: a exceção da G-1 fica isolada
  num guardião próprio, e `ensure_processo_accepts_changes` não muda.
- **A trava é a do Processo**: serializa número, sem efeito, encerramento e cancelamento.
- **Um seletor público único** para a lista, a página e o PDF. É o encaixe de uma futura restrição (G-2).
- **Uma função de domínio para o texto** (blocos e endereços), lida pelo PDF e pela página.

## 5. Wireframes finais

Estão em [`contracts/telas.md`](../specs/192-comunicados-do-edital/contracts/telas.md), dez seções:

- o cartão do Centro, em seis variações de permissão e estado;
- a listagem com rascunhos concorrentes e o estado vazio;
- a elaboração;
- a prévia;
- a confirmação;
- o detalhe;
- tornar sem efeito;
- a lista pública;
- a página pública do comunicado;
- a acessibilidade.

Revistos contra o design system migrado (`172`, `175`) e as telas da `187`, sem componente novo. **O
que mudou em relação ao §9 da auditoria** (tabela completa no `plan.md`):

- **a abrangência e a suspensão saíram** (§9.3, §9.10);
- a confirmação diz "autoridade responsável", e não "assinatura";
- a orientação ganhou a frase de que o GPS não tem suspensão, como fato e sem botão;
- quem tem só uma das permissões vê onde a outra ação acontece, e não um botão morto;
- a marca "Sem efeito" é sempre texto;
- no celular, a coluna é única e os botões empilham.

## 6. Segurança e governança

- Negação por padrão, com 404 fora do escopo e linha no inventário da `033`.
- A trilha registra criação, descarte e publicação, **sem o texto**.
- A página pública não mostra quem publicou, só a autoridade.
- Links só `http`, `https` e `mailto`, com `noopener noreferrer`; autoescape, sem HTML.
- Caractere fora do repertório recusa, em vez de virar `?`.
- **A fronteira do conteúdo não interpreta texto.** Ela se sustenta em três camadas:
  - a orientação com os caminhos formais;
  - a declaração gravada;
  - a transparência no Relatório e no Histórico.
- **A fronteira do efeito é por construção**: um guardião de importações por AST e testes que
  fotografam o estado antes e depois.

## 7. Estratégia de testes

- **Unidade**: texto, CPF (1.000 válidos e 1.000 inválidos, semente fixa), estado, documento e
  assinatura.
- **Integração**: publicar, sem efeito, append-only nas três camadas e FK composta, e o retrato do
  estado.
- **Concorrência**: 100 pares de publicação e 100 de sem efeito.
- **Interface**: as cinco combinações de permissão e a chave desligada.
- **Portal**: orçamento de consultas constante, links e 404 de rascunho.
- **Guardiões**: leitores, vocabulário, negativas e PDF/A.
- **Navegador**: a jornada inteira, mais o celular a 375 px.
- Tudo contra PostgreSQL, no banco `ps_192`.

## 8. PDF/A

O comunicado é um **tipo novo no lote do veraPDF**, com `/Subtype /Link` cobrado em `EXERCITA`, uma
emenda à FR-8150 da `178` e o parâmetro opt-in `com_links` em `render_documento` (sem mudar os bytes dos
outros atos).

**Coordenação com [`achado-pdfa-da-185-e-da-187-fora-do-verapdf.md`](achado-pdfa-da-185-e-da-187-fora-do-verapdf.md)**:
as duas frentes mexem nas mesmas linhas:

- a contagem de `EXEMPLARES` e o nome do teste dos tipos;
- a FR-8150 da `178`;
- as menções em `AGENTS.md`;
- o comentário do job `pdfa`.

**Recomendação: o achado entra primeiro** (10 → 12), e esta feature rebaseia para 13. Em qualquer ordem,
a contagem é **medida no rebase**. Medido hoje: **10 tipos**.

## 9. Dependências e riscos

| Risco | Mitigação |
|---|---|
| Comunicado usado como Retificação informal (15 de 21 casos reais) | Três camadas (§6); Relatório e Histórico |
| Comunicado usado para "suspender" | A chave desligada em produção até L-1; a frase na orientação |
| CPF ou outro dado pessoal publicado | Recusa de CPF válido; orientação; G-2 antes de produção |
| Conflito de contagens com o achado do PDF/A | Ordem recomendada; medir no rebase |
| Falso positivo de CPF (cerca de 1% das sequências de onze dígitos soltas) | A mensagem diz como escrever o número |
| Conflito textual com a correção do Cronograma de Edital cancelado (`selecao.html`) | Blocos diferentes; trivial |

**Dependências de código: nenhuma que falte.** O PR #610 só cruza no `README.md`.

**Observação lateral**, registrada sem escopo na T-004: a investigação viu, sem verificar, que
`formalizacao/application/designar.py` trava o Processo sem conferir o estado final. Se isso permite
designar com o Processo encerrado, é achado da `117`.

## 10. Questões institucionais pendentes (Q-COM-12)

Encaminhadas, e nenhuma bloqueia a implementação:

1. a competência para ser autoridade responsável;
2. a remissão a norma externa (o ROD);
3. se a data prevista do Cronograma vincula;
4. Libras para comunicado;
5. assistente: comunicado fora do corpus, por enquanto.

**Decisões de governança abertas:**

- **G-1**: a exceção do Processo encerrado. **Aprovada pelo usuário em 16/12/2026**, restrita aos
  comunicados; a fase 7b está liberada.
- **G-2** (antes de produção): a restrição da disponibilidade pública, com cinco perguntas à área
  jurídica e ao encarregado de dados, listadas na spec.

**Condições de liberação:**

- **L-1**: um procedimento seguro para uma suspensão real.
- **L-2**: a G-2 decidida, ou o risco aceito por escrito.

## 11. Resultado do Spec Kit

| Passo | Resultado |
|---|---|
| `/speckit-specify` | Spec com 6 histórias, 75 FR, 11 SC e 12 UX (a UX-1211 veio do refinamento); os casos-limite como FR-9450 a 9459; checklist 16/16 |
| `/speckit-clarify` | Nenhuma ambiguidade crítica que valesse pergunta. G-1 e G-2 são de governança, e não de spec. Ajuste: a FR-9431 vale também para a elaboração |
| `/speckit-plan` | O plano, a pesquisa, o modelo, dois contratos, o roteiro; Constitution Check sem violação, e três complexidades justificadas |
| `/speckit-tasks` | 57 tarefas (a T057, da auditoria de UI, veio do refinamento) em 9 fases; a fase 7b, antes bloqueada pela G-1, liberada com a aprovação |
| `/speckit-analyze` | **0 críticos**, 1 alto, 2 médios, 5 baixos. Todos corrigidos nos artefatos, e a cobertura chegou a 100% (97 de 97) |
| Revisão (code review) | 6 achados, todos corrigidos: autorização sem o Gestor (o predicado do aviso o incluía); "Só tornar sem efeito" sem rascunho; ato `desligar_do_alvo` para a FR-9458; FR-9432 com o Edital encerrado como condição; T010 sem a recusa que a T044 inverte; cabeçalho com o commit da auditoria |
| Refinamento de UI/UX | Aplicados R1 (escrever, conferir e publicar numa página só, no padrão do aviso), R2 (comunicado e aviso lado a lado no Centro, cada um com o canal; UX-1211), R3 (orientação em quatro linhas, caminhos recolhidos) e R5 (auditoria de UI no navegador, T057). **R4 recusado pelo usuário** ("Manter sem sinal", 16/12): nenhum sinal do comunicado no topo da página pública; a FR-9472 fica. O risco de a seção "Edital e documentos", a última da página, ser pouco achada no celular fica para avaliar depois do uso real |
| Guardiões | `test_citacoes_de_requisito`, `test_readme_acompanha_o_codigo` e `test_sem_dado_pessoal_da_amostra`: **1679 passaram** |

O achado alto: a nota das Novidades sairia com o merge, anunciando em produção algo desligado. Agora ela
entra com a liberação.

## 12. Conclusão

**A implementação pode começar, inteira**, sem esperar nada: com a G-1 aprovada, a fase 7b (Processo
encerrado) também está liberada.
- **A liberação em produção** espera **L-1** e **L-2**, e a chave desligada garante isso no código.
- A recomendação é que o achado do PDF/A da `185` e da `187` entre antes, para que esta feature
  encontre a contagem certa no rebase.
