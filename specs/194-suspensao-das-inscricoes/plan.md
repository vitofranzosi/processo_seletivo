# Implementation Plan: Suspensão e retomada das inscrições

**Branch**: `claude/intelligent-tu-381157` (sobre `e3eda72b`) | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/194-suspensao-das-inscricoes/spec.md`, clarificada em duas
rodadas em 17/12.

## Summary

Dois atos append-only no app `inscricoes`, ao lado da régua do período:

- **`SuspensaoDasInscricoes`**: numerada por Edital, com instante, motivo, autoridade e unidade congeladas
  e documento PDF/A. No máximo uma sem retomada por Edital, garantida pela trava do comando e por um
  gatilho `BEFORE INSERT`.
- **`RetomadaDasInscricoes`**: `OneToOne` com a suspensão, de modo que o banco recusa a segunda retomada,
  e com o término que vale e a Retificação citada.

**O coração da feature é uma linha de assinatura.** `periodo_de_inscricoes(conteudo, agora, *, suspensao)`
passa a exigir a suspensão aberta, sem padrão. Cada um dos ~31 chamadores precisa decidir, e a suíte
acusa quem não decidiu. O estado novo `suspenso` não recebe e não fecha o conjunto. Passado o término com
a suspensão aberta, o estado é `encerrado`, com a menção da suspensão (`QE-2`). O que a spec pede —
nenhuma superfície dizendo "abertas" com o recebimento parado — sai da régua, e não de cada tela.

**O resto é molde conhecido:**

- o comando segue o do comunicado (trava do Processo, que serializa com o `FOR SHARE` do envio);
- o documento segue o da prorrogação da validade;
- o aviso segue o da agenda, com duas origens novas;
- a chave segue a dos Comunicados, desligada em produção até a G-2 da `192` (`QE-4`);
- a capacidade é só do Gestor (`QE-1`).

**Três incrementos, cada um demonstrável:**

- **A — parar e voltar** (US1 e US2 no essencial, US6): modelos, migration, régua e todos os chamadores,
  comando, prévia, documento, as duas telas da gestão, o cartão "Interromper o Edital", a capacidade, a
  chave, a frase do cabeçalho público e "Edital e documentos", o conjunto, o encerramento e o
  cancelamento da titular. Demonstra: suspender, o envio recusado, retomar, o envio aceito.
- **B — dizer a verdade em toda parte** (US3, US5, e os avisos da US1): as demais superfícies públicas e de
  gestão, o Assistente, o rascunho e o Requerimento nos três casos, os avisos e o guardião de vocabulário.
- **C — os casos longos e a ponta da `192`** (US4, US7): a retomada com a Retificação citada e o término
  passado, a suspensão antes da abertura, a orientação do comunicado (e os três testes da `192`), o lote
  PDF/A, o caso de navegador e a auditoria de UI.

As decisões técnicas estão em [research.md](research.md) (`T-001` a `T-021`). O modelo está em
[data-model.md](data-model.md), os atos em [contracts/atos.md](contracts/atos.md), as telas e frases em
[contracts/telas.md](contracts/telas.md), e o roteiro em [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Python 3.13, Django 5.2

**Primary Dependencies**: as do projeto, **nenhuma nova**. O compositor é o do GPS
(`publicacoes/infrastructure/pdf.py`), e o CPF usa a detecção da `192` (`comunicados/domain/texto.py:148`).

**Storage**: PostgreSQL.

- Duas tabelas append-only no app `inscricoes`, com gatilho e privilégio: o `M` vai de **87** (medido em
  17/12) a **89** (T-018).
- Um gatilho `BEFORE INSERT` para a suspensão aberta única (T-002).
- Uma migration em `avisos`: duas origens e uma coluna, com os CHECKs recriados (T-010).

**Testing**: pytest contra PostgreSQL, no banco `ps_194` (`make test-pg DB_NAME=ps_194`).

- **Unidade**: a régua com os quatro passos (T-003), `admite_cancelamento`, a assinatura da prévia, o
  documento e as palavras vedadas.
- **Integração** (transacional): o comando, a serialização com o envio, as duas invariantes no banco, a
  idempotência, os avisos, o encerramento e o conjunto.
- **Interface**: as telas por permissão e chave, o portal e a área do candidato.
- **Guardiões**: vocabulário, exaustividade dos estados (T-005), negativas, PDF/A e configuração de
  produção.
- **Navegador**: a jornada de ponta a ponta, no grupo `navegador`.

**Target Platform**: o monólito: gestão em `/gestao/` e portal público.

**Project Type**: aplicação web, backend com templates.

**Performance Goals**:

- na página pública da seleção e na área do candidato, **uma** consulta a mais (a suspensão aberta);
- nas listas (vitrine, supervisão, visão geral, andamento), **uma** consulta a mais por lista, e nenhuma
  por Edital (T-004);
- o documento composto em menos de 1 s;
- o ato com 5.000 destinatários de aviso em menos de 5 s, por `bulk_create`.

**Constraints**:

- CSP sem inline;
- guardiões de classe com regra, de vocabulário e de acessibilidade;
- data civil na zona institucional;
- documento determinístico;
- a trava nunca em tabela append-only;
- nenhum dado pessoal no aviso.

**Scale/Scope**: poucas suspensões por Edital (o caso real teve uma); até milhares de rascunhos e
inscrições alcançados por ato.

## Constitution Check

| Princípio | Como o plano o atende | Situação |
|---|---|---|
| **I. Linguagem ubíqua** | "Suspensão das inscrições" e "Retomada das inscrições" são atos próprios, distintos de Comunicado, Cancelamento, Encerramento e Retificação. O guardião de vocabulário veda "encerradas", "prorrogado" e "não pode mais ser" com o Edital suspenso (T-017) | ✅ |
| **II. Integridade e imutabilidade** | Nenhuma data muda sem Retificação: a retomada devolve o período publicado ou cita a Retificação (`Q-SUS-3`). O Cronograma continua a fonte única do fim (`QE-2`). Os atos são append-only, os documentos são determinísticos e servidos pelos bytes gravados | ✅ |
| **III. Segurança e auditoria** | Capacidade própria, só do Gestor; 404 fora do escopo, com linha no inventário; trilha com ator, instante, motivo e alcance. LGPD: o motivo é público, com orientação e detecção de CPF; o aviso não leva o motivo; a G-2 vale para o documento, e a funcionalidade espera a G-2 em produção (`QE-4`) | ✅, com a G-2 da `192` em aberto por decisão institucional |
| **IV. Regras explícitas e concorrência** | Estado derivado de atos, sem flag: a máquina do período ganha `suspenso` com transições explícitas (data-model). Recusas no domínio e no banco. Trava do Processo serializada com o envio. Prévia assinada e idempotência. O alcance (quantos avisados, o que acontece com cada grupo) aparece antes da confirmação | ✅ |
| **V. Simplicidade e rastreabilidade** | Sem dependência e sem app novo. A régua continua uma função pura; a obrigatoriedade do parâmetro é o guardião. `rastreabilidade.md` na implementação | ✅ |
| **VI. Jornada demonstrável** | Cada incremento tem cenário de interface no quickstart; o A já é a jornada mínima, de parar e voltar | ✅ |

**Restrições do domínio**:

- "Alterações após Publicação DEVEM ocorrer por Retificação": a retomada não fixa data (FR-9611);
- o cancelamento continua ato próprio e irreversível, e vence a suspensão nas superfícies;
- o documento deriva do que o ato gravou.

**Invariante de spec tocada: a FR-9200 da `190`.** A janela do cancelamento pela titular passa a incluir a
suspensão (`Q-SUS-6`, decidida pelo usuário). A mudança mora numa função nova, `admite_cancelamento`, ao
lado de `recebe_inscricoes`, e as recusas da FR-9202 da `190` não mudam (T-013).

**Teste da `192` que muda: a orientação do comunicado** (FR-9690). Três testes afirmam que o GPS não tem
suspensão e são revistos junto (T-016).

**Re-check depois do desenho: sem violação.** Duas observações, nenhuma correção de FR:

- a FR-9663 diz que os demais atos do Edital não mudam. É verdade para os atos, mas a distribuição e a
  relação do sorteio já recusam por outra regra, a do conjunto (FR-9660), e o plano só muda a redação
  dessa recusa;
- a FR-9654 ("nenhuma superfície lê a retomada como prorrogação") sai de graça: a prorrogação compara
  conteúdos, e a retomada não muda conteúdo. Fica um teste de regressão, e nenhum código.

## Project Structure

```text
specs/194-suspensao-das-inscricoes/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/atos.md, contracts/telas.md
├── checklists/requirements.md
├── rastreabilidade.md          # na implementação
├── auditoria-de-ui.md          # no navegador, depois de implementar
└── tasks.md                    # /speckit-tasks

backend/processo_seletivo/
├── inscricoes/
│   ├── models.py                              # SuspensaoDasInscricoes, RetomadaDasInscricoes
│   ├── migrations/0011_suspensao.py           # tabelas, gatilhos append-only e BEFORE INSERT
│   ├── domain/periodo.py                      # SUSPENSO, suspensa_desde, antes_da_abertura,
│   │                                          #   suspensao obrigatório, admite_cancelamento
│   ├── domain/suspensao.py                    # Suspensao (valor), nomes, frases-base
│   ├── application/suspensao.py               # comando, prévia, suspender, retomar, leituras
│   ├── application/{rascunho,submissao,cancelamento}.py   # passam a suspensão à régua
│   └── infrastructure/documento_da_suspensao.py           # os dois PDFs
├── avisos/{domain/nomes.py, models.py, migrations/0006_origem_suspensao.py,
│          application/despacho.py}            # duas origens, coluna, CHECKs, textos
├── avaliacoes/domain/conjunto.py              # EM_CURSO com SUSPENSO, redação
├── processos/application/pendencias_do_edital.py   # PERIODO_SUSPENSO
├── requerimentos/application/{preencher,selectors}.py
├── editais/domain/{fase_do_evento,validation}.py   # suspensão passada (ou None, com o porquê)
├── duvidas/{application/consultar.py, domain/{estruturas,respostas,explicacao,fontes}.py}
├── portal/{views,leitura,ficha,situacao,cancelamento,urls}.py
├── portal/templates/portal/{_periodo,_cartao_da_selecao,_rascunho_fechado,_documentos_do_edital,
│                             _cronograma,selecao,inscricoes}.html
├── interface/{identidade,acoes,atos,centro,centro_do_edital,andamento,visao_geral,supervisao,
│              relatorio_do_edital,agenda,kit_de_divulgacao,urls}.py + interface/suspensao.py
├── interface/templates/interface/{centro_do_edital,suspender_inscricoes,retomar_inscricoes,
│                                  comunicado_rascunho,_linha_do_edital*,visao_geral,_consulta}.html
├── interface/static/interface/telas/suspensao.{css,js}
├── seguranca/papeis.py                        # 89 tabelas
└── config/settings/{base,production}.py       # SUSPENSAO_DAS_INSCRICOES

backend/tests/
├── unit/inscricoes/{test_periodo_suspenso,test_admite_cancelamento,test_documento_da_suspensao}.py
├── integration/suspensao/{test_suspender,test_retomar,test_concorrencia,test_append_only,
│                          test_avisos,test_conjunto_e_encerramento}.py
├── interface/{test_suspensao_gestao,test_suspensao_permissoes}.py
├── portal/test_suspensao_publica.py
├── navegador/test_jornada_da_suspensao.py
├── test_vocabulario_da_suspensao.py
├── test_exaustividade_do_periodo.py           # T-005
└── pdfa/exemplares.py; unit/publicacoes/test_conformidade_pdfa.py
```

**Structure Decision**: dentro de `inscricoes` (T-001). Não há guardião de leitores a sustentar — ao
contrário do comunicado, todos **devem** ler a suspensão —, e a régua que ela muda mora ali.

## Leitores da régua

A assinatura obrigatória (T-003) faz este mapa sair da suíte. Ele fica aqui para dimensionar o
incremento A:

| Grupo | Arquivos | Como obtém a suspensão |
|---|---|---|
| Recebimento | `inscricoes/application/rascunho.py:181,460`; `submissao.py:145,218`; `cancelamento.py:115,120`; `requerimentos/application/preencher.py:207` | `suspensao_aberta(edital_id)` sob a trava, na transação |
| Portal | `portal/views.py:160,377,686,1685,1769`; `portal/cancelamento.py:258`; `portal/ficha.py:385` | a da página; a vitrine em lote |
| Gestão | `interface/andamento.py:2142,2201`; `visao_geral.py:444,609`; `supervisao.py:374,460`; `relatorio_do_edital.py:608,679`; `views.py:7784`; `centro.py:560` | a do Edital; as listas em lote |
| Conjunto e sorteio | `avaliacoes/application/distribuicao.py:159`; `divulgacao/application/inscricoes.py:403`; `sorteios/application/previa.py:125,277,506`; `relacao.py:97` | a do Edital, sob a trava onde houver |
| Encerramento | `processos/application/pendencias_do_edital.py:143-159, 286-294` | a do Edital |
| Domínio puro | `editais/domain/fase_do_evento.py:68` (Agenda e portal); `duvidas/domain/*` | recebem de quem os chama |
| Sem ato possível | `editais/domain/validation.py:3306,3724,3769` | `suspensao=None`, escrito, com o porquê |

## Coordenação com outras frentes

- **PR #627 (auditoria da frente B)**: a spec o cita no *Input*. Só documentação, sem arquivo em comum.
  Melhor que entre antes, para o link resolver.
- **PR #625 (`193`)**: faixas de identificadores disjuntas. Arquivos em comum possíveis: o `README.md`
  (uma linha) e, se ela tocar a área do candidato, `portal/views.py`. O conflito seria textual.
- **A `192`**: três testes dela mudam com a FR-9690 (T-016), no incremento C, e a frase de
  `comunicado_rascunho.html:52`.
- **A liberação dos Comunicados**: esta feature **não** toca `doc/liberacao-dos-comunicados-2026-12-16.md`
  (FR-9691). Pela `QE-4`, a L-1 só se cumpre em produção junto com a G-2.
- **Contagens que se medem no rebase, e nunca se copiam daqui**: `M` (87 → 89), os tipos do lote PDF/A
  (11 → 13), as migrations por app (`inscricoes` 10 → 11; `avisos` 5 → 6) e o número de origens de aviso
  (6 → 8).

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples recusada porque |
|---|---|---|
| Gatilho `BEFORE INSERT` que lê outra tabela | A invariante "uma suspensão aberta por Edital" (FR-9602) precisa estar no banco, e depende da tabela da retomada | Conferir só no comando deixaria a invariante fora do banco; uma coluna de estado na suspensão violaria o append-only |
| Mudar a assinatura de uma função usada em ~31 lugares | É a garantia de que nenhuma leitura esquece a suspensão (FR-9622) | Parâmetro opcional: o esquecimento seria silencioso, e o defeito seria exatamente o que a L-1 existe para evitar |
| Comando próprio, e não `comando_de_comissao` | A autorização é por capacidade do Gestor, sem comissão | Parametrizar o `comando_de_comissao` misturaria a base da comissão com a do Gestor |
