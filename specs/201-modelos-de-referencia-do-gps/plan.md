# Implementation Plan: Modelos de referência do GPS

**Branch**: `claude/201-modelos-de-referencia-do-gps` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/201-modelos-de-referencia-do-gps/spec.md`

## Summary

Um catálogo de modelos de Edital **no código**, lido pela biblioteca da `188` ao lado dos modelos
curados, e aplicado pelo mesmo núcleo da cópia. Quatro peças:

1. **O catálogo** (`editais/referencia/`): cada modelo com chave, metadados e versões imutáveis em
   arquivo; um registro de resumos que a suíte confere.
2. **A aplicação**: o núcleo `copiar_versao` se parte em `copiar_conteudo`, sem mudar o
   comportamento; o comando novo eleva o conteúdo, desloca o Cronograma pela data-âncora — as mesmas
   datas que o detalhe mostrou antes — e chama o núcleo. Evento de trilha próprio, com chave, versão,
   os dois resumos, o esquema e a âncora; a aplicação se reconstrói a partir dele (research T-014).
3. **A biblioteca em duas seções**: "Modelos da instituição" e "Modelos do GPS", com o detalhe do
   modelo do GPS, a leitura do conteúdo, a âncora e a aplicabilidade.
4. **A verificação**: um teste por modelo, a cada execução da suíte, que aplica, confere as regras
   vigentes, as ligações e o efeito da Classificação, e diz que prova compatibilidade, e não
   adequação.

**Nenhuma tabela, nenhuma migration, nenhuma regra de validação nova.** O `M` das tabelas
append-only do `make preparar` não muda.

A primeira leva — os modelos 1, 2, 3, 5 e 8 de 16/12 — se gera por roteiro num banco descartável,
sem publicar nada, e cada um entra só depois da conferência das limitações e da revisão de domínio.

## Technical Context

**Language/Version**: Python 3.13, Django (versão do `uv.lock`)

**Primary Dependencies**: Django; nada novo. `zoneinfo` da biblioteca padrão para o deslocamento.

**Storage**: nenhuma mudança de esquema. Os modelos são arquivos do pacote
(`editais/referencia/modelos/<chave>/vN.json`), lidos com `importlib.resources`. A trilha continua em
`RegistroAuditoria`, a idempotência em `IdempotencyRecord`.

**Testing**: pytest + pytest-django contra PostgreSQL (`make test-pg`):
- puros, sem banco: o deslocamento pela âncora, a integridade do catálogo (resumos, anexos, seções,
  revisão de domínio), os itens a revisar com trechos;
- integração, por modelo: aplicação numa base sem Edital publicado, regras vigentes, ligações e
  simulação da Classificação (research T-009);
- interface: o critério central (SC-4200) pelo cliente de teste, as duas seções, CSP e folha;
- autorização: os negativos das rotas novas;
- não regressão: as suítes da `023`, da `183` e da `188` sem alteração de asserção (SC-4207).

**Target Platform**: servidor Linux (produção), macOS (desenvolvimento)

**Project Type**: monólito web Django, telas server-side

**Performance Goals**:
- o catálogo é carregado uma vez por processo; a biblioteca lê os modelos do GPS sem consulta;
- a aplicabilidade custa uma aplicação desfeita, como na `188` (70 ms a ~2 s).

**Constraints**:
- escrita no rascunho só por `replace_draft`, pelo núcleo da cópia;
- nenhum Edital publicado, em ambiente nenhum, para servir de base;
- CSP sem estilo nem script inline;
- o comportamento observável da `023`, da `183` e da `188` não muda.

**Scale/Scope**: cinco modelos na primeira leva; de cinco a dez no horizonte; dezenas de kilobytes
por versão.

## Constitution Check

| Princípio | Como o plano o atende |
|---|---|
| Modelos como origem controlada, com independência e versão (§IV, `constitution.md:283-284`) | versão imutável, prendida por resumo; o derivado recebe identidades novas; o evento guarda chave, versão e resumo; o banner lê só do evento |
| Fonte única (Princípio II) | o modelo de referência não corresponde a Edital publicado nenhum; o que vira norma é o derivado, publicado pelo fluxo de sempre (spec, §Por que) |
| Publicação imutável, nada excluído | nenhuma publicação nova; versões antigas ficam no repositório (FR-10404); retirar é deixar de oferecer |
| Negar por padrão | a biblioteca exige `edital:elaborar` ou `modelo:curar`; a aplicação, `edital:elaborar` no escopo do destino; o curador não ganha ação sobre o modelo do GPS |
| Uma porta para as invariantes | o comando novo chama o mesmo núcleo, que grava só por `replace_draft` |
| Auditoria | evento próprio com chave, versão, resumo, âncora e itens a revisar |
| Testes de regra no domínio | o deslocamento é função pura; a verificação de cada modelo roda contra as regras de domínio vigentes |
| Contratos explícitos | rotas e formulários em [contracts/telas.md](contracts/telas.md); o formato do arquivo em [contracts/arquivo-do-modelo.md](contracts/arquivo-do-modelo.md) |

**Gate: aprovado.** Nenhuma violação que precise de justificativa.

**Revisão depois do desenho**: sem mudança. O ponto de atenção é o conteúdo próprio, que a auditoria
de 15/12 pesou contra a Alternativa B; a spec responde às três objeções, e o desenho as sustenta: sem
segunda fonte, sem editor novo (o texto se revisa na tela Conteúdo de um rascunho descartável,
research T-012) e com a verificação por modelo a cada execução (T-009).

## Project Structure

### Documentation (this feature)

```text
specs/201-modelos-de-referencia-do-gps/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── telas.md
│   └── arquivo-do-modelo.md
├── revisao-de-dominio.md   (o roteiro das perguntas de domínio, por modelo)
├── checklists/requirements.md
├── rastreabilidade.md      (na implementação)
└── tasks.md
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/
│   ├── referencia/                              # (novo)
│   │   ├── __init__.py
│   │   ├── catalogo.py                          # modelos, versões, registro de resumos
│   │   └── modelos/<chave>/v1.json              # um por modelo da primeira leva
│   ├── domain/
│   │   ├── referencia.py                        # deslocar, integridade, trechos (novo, puro)
│   │   └── modelos.py                           # sétima categoria a revisar
│   └── application/
│       ├── reaproveitamento.py                  # `copiar_conteudo` extraído de `copiar_versao`
│       └── modelos_de_referencia.py             # leitura, aplicação, conferência (novo)
├── interface/
│   ├── modelos_de_edital.py                     # biblioteca em duas seções; detalhe e aplicação do GPS
│   ├── urls.py                                  # duas rotas novas
│   ├── views.py                                 # banner e rótulo da trilha da operação nova; ponto de partida renomeado
│   ├── templates/interface/
│   │   ├── modelos_de_edital.html               # duas seções
│   │   ├── modelo_de_referencia.html            # o detalhe (novo)
│   │   ├── compor_identificacao.html            # "Partir de um modelo"
│   │   ├── modelo_de_edital.html                # o texto que cita o ponto de partida
│   │   └── compor_base.html                     # banner do modelo do GPS
│   └── static/interface/telas/modelos-de-edital.css
backend/scripts/gerar_modelo_de_referencia.py     # roteiro de geração, só desenvolvimento (novo)
backend/tests/
├── unit/editais/test_referencia.py
├── integration/editais/test_modelos_de_referencia.py
├── authorization/test_modelos_de_referencia.py
└── interface/test_modelos_de_referencia.py
doc/conferencia-dos-modelos-de-referencia-<data>.md   # a conferência das limitações (T-013)
```

**Structure Decision**: o catálogo mora em `editais`, ao lado do modelo da instituição e do núcleo
da cópia, como os modelos de etapa da `199`. O comando novo fica em módulo próprio para que
`modelos.py` da `188` continue sendo só a origem curada; as telas compartilham o módulo da
biblioteca, porque a biblioteca é uma só.

## Fases

1. **Fundação**: `copiar_conteudo` extraído, com a suíte da `023` e da `188` verde sem mudança; o
   pacote do catálogo vazio, com os guardiões de integridade; o modelo sintético de teste (research
   T-015), que deixa todo o código avançar sem esperar a revisão de domínio.
2. **Domínio**: o deslocamento, a sétima categoria, a integridade do arquivo.
3. **Aplicação e trilha**: comando, conferência, evento, banner, rótulo da trilha.
4. **Telas**: biblioteca em duas seções, detalhe, âncora, ponto de partida renomeado.
5. **Primeira leva**: geração, conferência das limitações, revisão do texto, revisão de domínio pelo
   [roteiro](revisao-de-dominio.md) — um modelo de cada vez, e cada um só entra no catálogo com a
   verificação verde. **Esta fase tem portão humano** (FR-10401, FR-10440), e corre em paralelo às
   fases 2 a 4.
6. **Fechamento**: critério central, matriz de rastreabilidade, `make lint check test-pg`, nota das
   Novidades pela curadoria, `CLAUDE.md` se algo dele mudar.

## Complexity Tracking

Sem violações a justificar.
