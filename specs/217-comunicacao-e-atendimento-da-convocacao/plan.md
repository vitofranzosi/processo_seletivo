# Implementation Plan: Comunicação e atendimento da convocação, declarados no Edital

**Branch**: a criar na implementação, a partir da `main` com as Entregas A2, B e C da `214` | **Date**: 2026-12-23 |
**Spec**: [spec.md](spec.md)

**Input**: [spec.md](spec.md) e as decisões de [research.md](research.md).

## Summary

O Edital passa a declarar onde a convocação é publicada e como a pessoa convocada atende. Uma função pura lê essas
declarações da versão que a chamada citou, junta o complemento da comissão e responde a todos: página, e-mail, relação,
conferência, aceite e não atendimento. Onde a entrega é pessoal, o portal mostra a lista e não recebe arquivo. Um gesto
opcional registra o recebimento, sobre a conferência que já existe.

## Technical Context

**Language/Version**: Python 3.12, Django 5; htmx na composição.

**Primary Dependencies**: as do monólito. Nenhuma nova.

**Storage**: PostgreSQL. Entrega 1: migrations em `processos` (lugar), `editais` (atendimento e Evento) e `convocacao` (o tipo da
orientação); `SCHEMA_VERSION` 32. Entrega 2: migration em `convocacao` (coluna e restrições). Nenhuma tabela nova: o total de
`TABELAS_APPEND_ONLY` não muda.

**Testing**: pytest contra PostgreSQL; contrato do conteúdo publicado e da elevação; navegador para as páginas; veraPDF no CI;
varreduras de vocabulário, folha e acessibilidade.

**Project Type**: aplicação web monolítica (`backend/`).

**Performance Goals**: nenhuma consulta nova por pessoa. A versão da raiz já é lida em lote pela leitura da resposta.

**Constraints**: publicado imutável; CSP sem inline; ajuda visível proibida nos cartões do assistente, salvo a consequência da
opção, que é conteúdo do campo; toda classe com regra na folha; `ocupacao` e `classificacao` continuam sem conhecer a convocação.

**Scale/Scope**: um módulo novo de domínio, um comando novo, um degrau, três migrations na primeira entrega e uma na segunda,
seis arquivos de modelo.

## Constitution Check

| Princípio | Como esta feature o atende |
|---|---|
| I. Linguagem ubíqua | *Comunicar*, *atender*, *receber* e *ocupar* têm nomes e lugares distintos. A resposta tem a mesma palavra no Edital, na tela e no código |
| II. Integridade e imutabilidade | Local e período têm uma fonte, o Evento. Chamada feita lê a versão que citou. Acervo se lê *não declarado*. Contradição entre configuração e documento impede publicar, que é o que o princípio manda e hoje falta |
| III. Segurança e dados | Nenhuma permissão nova. O recebimento usa o predicado da conferência. A trilha não leva o texto do motivo |
| IV. Regras explícitas | As regras moram na conferência do Edital e nos comandos. O que o GPS deriva aparece antes do ato, com a origem |
| V. Simplicidade | Uma resposta por Perfil, e não por documento. Recebimento sem tabela nova. Sem estado gravado de atendimento |
| VI. Completude de jornada | E2E-1 e E2E-3 vão da elaboração ao resultado, cada ator no seu canal |

**Resultado**: passa. Um afrouxamento, registrado em *Complexity Tracking*. Reconferido depois do desenho: continua assim.

## Project Structure

### Documentation (this feature)

```text
specs/217-comunicacao-e-atendimento-da-convocacao/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md · tasks.md
├── cenarios-de-aceite.md · rastreabilidade.md · analise.md
├── contracts/conteudo.md · telas.md · comandos.md · modelos.md · emendas.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── convocacao/domain/forma_de_atender.py              NOVO  1   a forma efetiva, pura (D-006)
├── shared/canonical.py · publicacoes/domain/elevacao.py          1   o degrau 32
├── publicacoes/domain/vocabulario_da_regra.py    1   as respostas e as frases publicadas
├── processos/models.py · editais/models/perfis.py e migrations   1
├── editais/domain/{validation,mutabilidade,aplicacao}.py         1   achados, contrato, aplicar a todos
├── editais/application/{draft,reaproveitamento}.py · editais/api/serializers.py   1
├── publicacoes/application/publish_edital.py     1
├── publicacoes/infrastructure/{pdf,apresentacao}.py · publicacoes/domain/{alteracoes,aplicacao}.py   1
├── interface/{forms,revisao,retificacao,aplicacao,aplicacao_na_retificacao,mapa_do_certame,origens}.py   1
├── interface/templates/interface/{compor_perfis,_perfil}.html    1
├── duvidas/domain/{cobertura,fontes,respostas}.py                1
├── convocacao/application/{convocar,fluxo,lugar,publicar,documentos,desfechar,resposta,comunicar}.py   1
├── convocacao/domain/{o_que_fazer,resposta,desfechos_cabiveis,publicacao}.py      1
├── portal/{atendimento,obrigacoes,situacao,views}.py e templates                  1
├── avisos/application/pendencias.py · formalizacao/application/conjunto.py         1
├── interface/{conducao_da_convocacao,andamento,views}.py e templates da convocação 1 e 2
├── convocacao/application/recebimento.py         NOVO  2   o gesto (D-007)
├── convocacao/models.py e migration · convocacao/domain/documentos.py              2
├── treinamento/ · processos/management/commands/seed_demo.py  1   declarar; 3   os cenários novos
└── editais/referencia/                           3
```

**Structure Decision**: o monólito de hoje. A regra da forma efetiva mora em `convocacao/domain`; o vocabulário publicado, ao lado
do de comunicar; o recebimento, num comando próprio, para `conferir` não ganhar ramo.

## Ordem de entrega

| PR | Conteúdo | Histórias |
|---|---|---|
| 1 | declarar, impedir, publicar, convocar, mostrar e fechar o envio | US1 a US5 e US8 |
| 2 | o recebimento opcional | US6 |
| 3 | modelos, treinamento, demonstração e guias | US7 |

**A sequência inteira**, com a `214`: A2 → B → C → 217/1 → 217/2 → 217/3. A 217/3 pode vir antes da 217/2.

**O PR 1 é grande e não se parte** (D-014). Dentro dele, os commits seguem a ordem das fases, cada um com a suíte da área verde.

## Coordenação

| Frente | O que esta spec faz |
|---|---|
| `214`, Entregas A2, B e C | espera as três. Reusa títulos, tipo da orientação, situação *nada a atender* e versão 2 da relação |
| `213`, lembretes | se entrar antes, o lembrete lê `atendimento.py` e não sai em *Nada a fazer*; se entrar depois, nasce assim |
| Roadmap documental, quadro da entrega | conta só o que se envia; a entrega pessoal tem coluna própria |
| `212` | nada em comum |

## Riscos de implementação

| Risco | O que o contém |
|---|---|
| Fixtures publicam em silêncio, e a suíte cai em bloco | T010 vem antes das regras: construtores declaram, e o acervo usa o modo *em silêncio* |
| O impeditivo novo para a demonstração, os cenários e a verificação dos modelos lançados | T010 e T016, antes da T021. Entre os PRs 1 e 3, quem deriva de um modelo responde as perguntas à mão |
| Um leitor da lista fica para trás | T041 percorre todos com o mesmo Edital |
| Bytes do acervo mudam | T022 compara exemplares antes e depois |
| `compor_perfis` chega ao limite de campos | três campos por Perfil; medir contra o guardião de 13.000 |
| O PR 1 envelhece enquanto se revisa | começar só com a C na `main`; integrar a `main` a cada fase |

## Complexity Tracking

| Violação | Por que é necessária | Alternativa mais simples rejeitada porque |
|---|---|---|
| *Conforme* deixa de exigir arquivo quando há a marca de recebimento pessoal | sem isso, o recebimento não cabe na conferência que o usuário pediu para reaproveitar | tabela própria preservaria a restrição intacta, ao custo de duas fontes de pendência e uma leitura a mais em cada tela |
