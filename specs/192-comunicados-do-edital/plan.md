# Implementation Plan: Comunicados do Edital

**Branch**: `claude/spec-comunicados-do-edital-9160c3` (sobre `e53f4b49`) | **Date**: 2026-12-16 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/192-comunicados-do-edital/spec.md`

## Summary

Um app novo, `comunicados`, com duas tabelas:

- **`RascunhoDeComunicado`**: mutável, com revisão para a gravação concorrente;
- **`Comunicado`**: append-only nas três camadas, no molde de `ProrrogacaoDaValidade` (`187`), com o
  sem efeito como colunas do próprio ato que o produz.

A situação "sem efeito" é derivada. Os comandos passam por um invólucro próprio,
`comando_de_comunicado`, que:

- abre a transação e trava o Processo;
- autoriza pela capacidade ou pela presidência;
- aplica o guardião de estado do comunicado, que é o único lugar da exceção G-1 (aprovada em 16/12);
- reserva a idempotência.

Ele **não** usa `comando_de_comissao`. Aquele exige a base da comissão e chama a recusa geral de estado
final, que esta feature não pode tocar.

**A composição reusa o molde da família.** Os blocos do texto (parágrafos e itens) e os endereços saem
de uma função de domínio só, lida pelo PDF e pela página. O PDF/A ganha um parâmetro opt-in em
`render_documento` para anotar os links sem navegação (D-004 da spec).

**A página pública lê os comunicados por um seletor só**, que é o ponto onde a restrição da G-2 se
encaixaria. A lista "Edital e documentos" ganha o comunicado, e a página do comunicado é nova.

**Três incrementos, cada um demonstrável:**

- **A — publicar e ler** (US1, US3 em parte, US5, US6): modelos, comando, documento, prévia,
  confirmação, página pública, cartão, página e detalhe na gestão, CPF e grafia, guardiões, PDF/A e
  chave por ambiente.
- **B — tornar sem efeito** (US2), relatório e histórico (o resto da US3).
- **C — depois do encerramento** (US4): o Edital encerrado entra em A, porque está decidido. A
  exceção do Processo encerrado (G-1, aprovada em 16/12) fica numa fase isolada, para que a revisão a
  leia sozinha.

As decisões técnicas estão em [research.md](research.md) (`T-001` a `T-024`). O modelo está em
[data-model.md](data-model.md), os atos em [contracts/atos.md](contracts/atos.md), as telas e os
wireframes revistos em [contracts/telas.md](contracts/telas.md), e o roteiro em
[quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python 3.13, Django 5.2

**Primary Dependencies**: as do projeto, **nenhuma nova**. O compositor é o do GPS
(`publicacoes/infrastructure/pdf.py`), e o CPF usa `cpf_valido` de `inscricoes/domain/pessoais.py`.

**Storage**: PostgreSQL.

- Duas tabelas novas no app `comunicados`. Uma é append-only, com gatilho e privilégio: o `M` vai de
  **86** (medido em 16/12 em `TABELAS_APPEND_ONLY`) a **87**. O valor é medido de novo na implementação
  (T-018).
- Uma chave de unicidade composta e uma FK composta, por SQL na migration, que prendem o alvo do sem
  efeito ao mesmo Edital (T-002).

**Testing**: pytest contra PostgreSQL, no banco `ps_192` (`make test-pg DB_NAME=ps_192`).

- **Unidade**: blocos e endereços do texto, CPF válido, assinatura da prévia, guardião de estado, documento.
- **Integração**: comando, concorrência, idempotência, append-only, sem efeito.
- **Interface**: telas por combinação de permissões, portal e celular.
- **Guardiões**: importações, vocabulário, PDF/A, negativas.
- **Navegador**: a jornada de ponta a ponta, no grupo `navegador`.

**Target Platform**: o monólito: gestão em `/gestao/`, portal público.

**Project Type**: aplicação web, backend com templates.

**Performance Goals**:

- na página pública da seleção, **uma** consulta a mais, constante no número de comunicados (T-009);
- no Centro do Edital, **duas** a mais (a lista curta e a contagem dos rascunhos);
- o documento composto em menos de 1 s para 6.000 caracteres.

**Constraints**:

- CSP sem inline: estilo e script em arquivo;
- guardiões de classe com regra, de vocabulário e de acessibilidade;
- data civil na zona institucional;
- documento determinístico;
- nenhum dado pessoal na trilha;
- nenhuma leitura do comunicado por regra de domínio.

**Scale/Scope**: até dezenas de comunicados por Edital (o máximo real visto foi 4), e poucos rascunhos
ao mesmo tempo.

## Constitution Check

| Princípio | Como o plano o atende | Situação |
|---|---|---|
| **I. Linguagem ubíqua** | "Comunicado" é termo novo, distinto de Aviso, Retificação e ato de execução. A tela diz a diferença com o aviso (UX-1202). O guardião de vocabulário veda "vigente", "revogado" e "retificado" para comunicado (UX-1205) | ✅ |
| **II. Integridade e imutabilidade** | Fora da cadeia normativa, sem segunda fonte de nada: o comunicado não carrega dado estruturado. O publicado é append-only, e a correção é ato novo (D-003). O documento é determinístico, com resumo, e servido pelos bytes gravados | ✅ |
| **III. Segurança e auditoria** | Duas capacidades novas, presidência pelo vínculo, escopo da unidade, 404 fora do escopo com linha no inventário. Trilha sem o texto (FR-9464). CPF detectado (FR-9461). A LGPD foi avaliada: G-2 e L-2 | ✅, com G-2 em aberto por decisão institucional |
| **IV. Regras explícitas e concorrência** | Recusas no domínio, sob a trava do Processo. Número por `max+1` sob trava e constraint. Prévia assinada; rascunho por revisão; idempotência por chave. O alcance (público, irreversível, autoridade) aparece antes da confirmação | ✅ |
| **V. Simplicidade e rastreabilidade** | Sem dependência, sem abstração genérica de publicação, sem editor. Um app com duas tabelas e um seletor. `rastreabilidade.md` na implementação | ✅ |
| **VI. Jornada demonstrável** | A jornada inteira é de interface, e o quickstart a percorre, com o caso de navegador | ✅ |

**Restrições do domínio**:

- o Cronograma não muda e não é lido;
- o cancelamento continua ato próprio;
- o PDF deriva do conteúdo gravado no ato;
- modelos reutilizáveis e importação não carregam comunicado.

**Invariante de spec tocada: a FR-035 da `001`, pela G-1, aprovada pelo usuário em 16/12/2026.** A exceção mora no guardião
de estado do comunicado, e não em `ensure_processo_accepts_changes`. Nenhum outro ato muda (T-004).

**Re-check depois do desenho: sem violação.** Duas observações registradas na spec, e nenhuma correção
de FR:

- a FR-9432 tem os dois desfechos escritos;
- a FR-9470 emenda a FR-133 da `024`.

## Project Structure

```text
specs/192-comunicados-do-edital/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/atos.md, contracts/telas.md
├── checklists/requirements.md
├── rastreabilidade.md          # na implementação
├── auditoria-de-ui.md          # no navegador, depois de implementar (T057)
└── tasks.md

backend/processo_seletivo/
├── comunicados/                                   # app novo
│   ├── apps.py, models.py, migrations/0001_comunicados.py   # tabelas, gatilho, FK composta
│   ├── domain/texto.py          # blocos, endereços, CPF válido, limites
│   ├── domain/estado.py         # aceita_comunicado (G-1 mora aqui)
│   ├── domain/situacao.py       # sem efeito derivado
│   ├── application/comando.py   # comando_de_comunicado, autorização
│   ├── application/rascunhos.py # criar, gravar, descartar, preparar substituto
│   ├── application/publicar.py  # prévia, assinatura, publicar, tornar sem efeito
│   ├── application/leitura.py   # o seletor público único e as leituras da gestão
│   └── infrastructure/documento.py   # conteúdo canônico e PDF
├── publicacoes/infrastructure/pdf.py          # render_documento(com_links=…)
├── interface/identidade.py                    # duas capacidades, descrições
├── interface/{views,urls}.py + interface/comunicados.py   # telas da gestão
├── interface/templates/interface/{centro_do_edital,comunicados,comunicado_rascunho,
│   comunicado_detalhe,comunicado_sem_efeito}.html     # uma página: texto, prévia e publicar (R1)
├── interface/static/interface/telas/comunicados.{css,js}
├── interface/relatorio_do_edital.py, relatorio_pdf.py, relatorio_trilha.py
├── auditoria/selectors.py                     # união dos agregados do Edital
├── portal/{views,urls}.py + templates/portal/{_documentos_do_edital,selecao,comunicado}.html
├── portal/static/portal/portal.css
├── seguranca/papeis.py                        # 87 tabelas
├── novidades/novidades.toml
└── config/settings/{base,production}.py       # COMUNICADOS_DO_EDITAL

backend/tests/
├── unit/comunicados/{test_texto,test_cpf,test_estado,test_documento,test_assinatura}.py
├── integration/comunicados/{test_publicar,test_sem_efeito,test_concorrencia,test_append_only}.py
├── interface/{test_comunicados_gestao,test_comunicados_permissoes}.py
├── portal/test_comunicados_publicos.py
├── navegador/test_jornada_do_comunicado.py
├── test_dependencia_do_comunicado.py          # o guardião de leitores
├── test_vocabulario_do_comunicado.py
└── pdfa/exemplares.py; unit/publicacoes/test_conformidade_pdfa.py
```

**Structure Decision**: app próprio (T-001). O guardião "ninguém lê o comunicado" fica de uma linha: só
a lista permitida importa `processo_seletivo.comunicados`. O comunicado não é de `divulgacao`, que é a
casa dos resultados e dos atos com efeito, e cujos módulos o guardião teria de separar um a um.

## Revisão dos wireframes do §9 da auditoria

Feita contra o design system migrado (`172`, `175`), as telas recentes da `187` e a `190`. O resultado,
tela a tela, está em [contracts/telas.md](contracts/telas.md). O que mudou em relação ao §9:

| § da auditoria | Mudança | Por quê |
|---|---|---|
| 9.1 cartão | Três mais recentes + "Comunicados do Edital (N)"; o "Novo comunicado" só para quem elabora; sem frase "(só para quem…)" | Muitos comunicados não crescem o cartão (FR-9466); a tela não fala de permissão que a pessoa não tem |
| 9.2 elaboração | O quadro "Antes de escrever" ganha a linha sobre a suspensão, como fato, sem botão; o "[Propor Retificação]" vira link só para quem elabora Retificação; a escolha da autoridade usa o include `_escolha_da_autoridade.html` | Q-COM-7 e "não sugerir ação inexistente"; consistência com a `187` |
| 9.3 abrangência | **Removido** | Fora do MVP (Q-COM-4) |
| 9.2, 9.4 e 9.5 | **Uma página só** (refinamento R1): o texto, a prévia abaixo e o bloco de publicar, no padrão do aviso (`aviso_previa.html`) e das telas de conferir | Três telas seriam o fluxo mais longo da gestão para o ato mais simples; a decisão de 16/12 veda a burocracia |
| 9.2 orientação | Quatro linhas à vista e os caminhos formais recolhidos (R3) | Dez linhas seriam puladas inteiras |
| 9.4 prévia | A prévia lista os endereços que ficam sem link no PDF e os avisos de CPF e de caractere | FR-9422, FR-9454, FR-9462 |
| 9.5 confirmação | "a assinatura de Fulana" → "a autoridade responsável, Fulana de Tal" | Q-COM-3: identificação não é assinatura |
| (novo) Centro | "Comunicados do Edital" ao lado de "Avisos aos candidatos", cada um com o canal (R2) | Os dois termos se encontram ali, e é ali que a diferença precisa estar escrita |
| 9.6 listagem | Situação "Sem efeito (nº 2)" como texto; o estado vazio sem o botão para quem só publica; rascunhos com autor e instante | UX-1205, FR-9467, FR-9413 |
| 9.7 detalhe | A trilha é link para o Histórico filtrado; a declaração aparece entre aspas, com quem declarou | FR-9468 |
| 9.8 sem efeito | O motivo vem primeiro, e cada caminho diz o que publica | UX-1207 |
| 9.9 página pública | Mais a **página do comunicado** (D-007), com a marca antes do texto | FR-9471, FR-9448 |
| 9.10 suspensão | **Fora**: é a frente B, e não aparece em tela nenhuma desta feature | "Não sugerir ação inexistente" |

## Coordenação com outras frentes

- **PDF/A da `185` e da `187`** (`doc/achado-pdfa-da-185-e-da-187-fora-do-verapdf.md`): as duas mexem
  nas mesmas linhas, ou seja, na contagem de `EXEMPLARES`, no teste dos tipos, na FR-8150 da `178`, no
  `AGENTS.md` e no comentário do job `pdfa`. **Recomendação: o achado entra primeiro**, porque é só
  infraestrutura de teste e pequeno, e esta feature rebaseia acrescentando um tipo à contagem que
  encontrar. Se a ordem se inverter, o achado rebaseia. Em qualquer ordem, a contagem é **medida** no
  rebase, e nunca copiada daqui (T-017).
- **PR #610 (`191`)**: nenhum arquivo em comum além do `README.md` (uma linha da tabela). Nenhum
  identificador em comum (faixas disjuntas).
- **Cronograma de Edital cancelado** (`doc/achado-cronograma-de-edital-cancelado.md`): toca
  `portal/templates/portal/_cronograma.html` e talvez `selecao.html`, que esta feature também toca, em
  outro bloco. Conflito textual possível, e trivial.

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples recusada porque |
|---|---|---|
| Invólucro de comando próprio, e não `comando_de_comissao` | A autorização é por capacidade, e não pela comissão. A exceção da G-1 não pode passar pela recusa geral de estado final | Parametrizar `comando_de_comissao` abriria a exceção para todo ato da comissão: o contrário da decisão de 16/12 |
| FK composta por SQL na migration | Prende o alvo do sem efeito ao mesmo Edital no banco (Princípio I: invariante persistente em constraint) | Conferir só no serviço deixaria a invariante fora do banco, e o Django não declara FK composta |
| Parâmetro opt-in em `render_documento` | Links no PDF sem mudar os bytes dos documentos já compostos de outros atos | Ligar para todos mudaria o resumo de documentos regenerados em testes e fixtures |
