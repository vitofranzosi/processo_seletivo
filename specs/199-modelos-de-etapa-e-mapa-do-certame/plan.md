# Implementation Plan: Modelos de etapa e mapa do certame (199)

**Branch**: `claude/199-modelos-de-etapa-e-mapa-do-certame` (spec, plano e tarefas, PR #656) e
`claude/199-implementacao-modelos-e-mapa` (implementação, sobre a primeira) | **Date**: 2026-12-20 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/199-modelos-de-etapa-e-mapa-do-certame/spec.md`

## Summary

Quatro partes sobre a composição que já existe, com **uma** entidade nova, só de rascunho, e uma
regra nova, só na submissão.

**A — Modelos de etapa e os três estados.** "Acrescentar Etapa" abre um painel com sete opções; o
modelo é um dicionário no formato do cartão, que o fragmento da Etapa já sabe desenhar (R-001). O
cartão de modelo ganha o aviso "Confirme / Complete", as marcas de estado e, na pontuada, a pergunta
"Elimina quem ficar abaixo da nota mínima?". O rascunho guarda, numa linha por Edital fora das
tabelas do conteúdo, qual modelo e o contexto de cada confirmação (R-003); o pendente se deriva
(R-004). A submissão recusa decisão pendente, e "O que falta para submeter" a mostra (R-008).

**B — "Novo Evento" no Evento da Etapa.** A criação das publicações próprias da `185` passa a servir
também ao Evento da execução (R-009).

**C — O mapa do certame na Revisão.** Uma função de leitura monta, por Perfil, os pontos da
sequência do andamento da `127` (a `jornada()` sem selecionado), as três colunas a partir da
configuração, as publicações das seis fontes e os avisos de `_pendencias` postos pelo caminho
(R-010 a R-012).

**D — Ajuda.** As entradas novas do "Como preencher" das Etapas e o bloco novo do Cronograma (R-013).

As decisões de interface das `Q-VAL-1` a `Q-VAL-8` ficam como estão na v3 até a sessão com os
elaboradores; a implementação não as dá por validadas, e a integração definitiva espera a sessão.

## Technical Context

**Language/Version**: Python 3.13, Django (o monólito do repositório); JavaScript sem dependência,
em arquivo estático (CSP)

**Primary Dependencies**: as do projeto; nenhuma nova

**Storage**: PostgreSQL. Uma tabela nova, `editais_contextodosmodelosdeetapa` (data-model), uma
migration (`editais/0038`). Nenhuma append-only; nenhum gatilho; o `M` do `provisionar_papeis` não
muda

**Testing**: pytest contra PostgreSQL (`make test-pg`); `tests/unit/editais/` (domínio dos modelos),
`tests/interface/` (cartão, painel, gravação, Revisão, mapa), `tests/integration/` (submissão),
`tests/javascript/` (node --test do `modelos-de-etapa.js`), as varreduras (citações, README,
acessibilidade, folha estática, vocabulário, migrations por app) e o navegador do painel para as
capturas

**Target Platform**: a interface de gestão, renderizada no servidor; htmx no "Acrescentar Etapa",
como hoje

**Project Type**: aplicação web (monólito Django)

**Performance Goals**: a Revisão com o mapa cabe no orçamento de consultas dela — o mapa lê o
snapshot e a lista de pendências que a tela já monta, mais uma consulta (o contexto dos modelos); o
passo Etapas ganha uma consulta (o contexto)

**Constraints**: CSP sem `unsafe-inline` (estilo e script em arquivo); FR-428 da `030` (nada de ajuda
dentro do cartão); negar por padrão (as permissões de hoje: `edital:elaborar` para compor e gravar o
contexto); nada do contexto no conteúdo publicado; nenhuma regra de passagem nova no mapa

**Scale/Scope**: A — um módulo de domínio (catálogo, contexto, pendentes, achados), um modelo e uma
migration, a leitura e a reexibição do cartão, um script, regras de folha, a recusa na submissão. B —
um ramo na criação de Eventos e o parcial de datas no seletor. C — um módulo de leitura, um parcial,
uma folha. D — texto em dois templates

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Como o plano o cumpre | Situação |
|---|---|---|
| I. Linguagem ubíqua | os nomes dos modelos são os de quem elabora (v3); a Etapa gravada usa o vocabulário de sempre; código em português | passa |
| II. Imutabilidade | o contexto é do rascunho e não entra no conteúdo submetido, homologado ou publicado (R-003); a conferência da publicação não muda | passa |
| III. Negar por padrão | nenhuma permissão nova: o painel e o contexto são de quem compõe; o mapa, de quem vê a Revisão | passa |
| III. LGPD | nenhum dado pessoal: o mapa lê configuração, e nunca inscrição ou candidato | passa |
| IV. Regras explícitas | uma regra nova, escrita e testada: a pendência de confirmação na submissão (FR-10143), autorizada pelo usuário em 20/12 (`Q-COMP-1`); o mapa sem regra de passagem (D-008) | passa |
| V. Rastreabilidade | cada FR/SC com o teste previsto abaixo | passa |
| V. Simplicidade | o modelo reaproveita o fragmento e a reexibição; o pendente se deriva em vez de se gravar; o "Novo Evento" reaproveita a `185`; o mapa reaproveita a sequência do andamento | passa |
| VI. Jornada | quem elabora compõe a Etapa de um modelo, confirma, cria o Evento, revisa o mapa e submete, tudo pela interface; a validação humana fica pendente e o diz | passa |

**Reavaliação depois do desenho (Phase 1):** nenhuma violação. Uma atenção: a regra nova da submissão
é a exceção que o C-12, item 3, nomeou e que o usuário aprovou; ela não alcança a publicação, que
continua conferida só pela `028`.

## Operação e ajuda

A seção que a governança de 17/12 pede (FR-10140):

- **Responsabilidade nova:** nenhuma. **Pendência nova em Minhas atividades:** nenhuma — a
  confirmação é da composição, e quem compõe já tem a linha "Compor o Edital".
- **Fluxo alterado:** "Acrescentar Etapa" pergunta como começar; o cartão de modelo cobra as decisões
  críticas; a submissão recusa decisão pendente; o Evento da Etapa se cria no cartão; a Revisão
  abre com o mapa.
- **Ajuda contextual:** entradas novas no "Como preencher" do passo Etapas e um bloco novo no passo
  Cronograma (FR-10137, FR-10147); nada dentro dos cartões.
- **Tutoriais (onda 5):** o Guia passa a poder descrever "compor uma Etapa a partir de um modelo",
  "confirmar o que elimina" e "ler o mapa do certame antes de submeter". Nenhum é escrito aqui, e
  nenhum antes da validação com os elaboradores.

## Project Structure

### Documentation (this feature)

```text
specs/199-modelos-de-etapa-e-mapa-do-certame/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # R-001 a R-014
├── data-model.md
├── quickstart.md
├── contracts/
│   └── telas.md
├── checklists/
│   └── requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── editais/
│   ├── domain/modelos_de_etapa.py          # novo: catálogo, contexto, pendentes, achados
│   ├── models/modelos_de_etapa.py          # novo: ContextoDosModelosDeEtapa
│   ├── models/__init__.py                  # exporta o modelo
│   ├── application/modelos_de_etapa.py     # novo: ler e regravar o contexto
│   └── migrations/0038_contexto_dos_modelos_de_etapa.py
├── publicacoes/application/publish_edital.py   # submit_edital soma os achados
├── interface/
│   ├── forms.py                     # ler_etapas (modelo, resposta, contexto, Novo Evento); criação do Evento
│   ├── views.py                     # fragmento com modelo; cartões com estado; gravação do contexto; _pendencias; Revisão com o mapa
│   ├── mapa_do_certame.py           # novo: os pontos, as colunas, as publicações, os avisos
│   ├── templates/interface/
│   │   ├── compor_etapas.html       # painel dos modelos; Como preencher
│   │   ├── _etapa.html              # aviso, marcas, Elimina?, efeitos, Novo Evento
│   │   ├── _painel_dos_modelos.html # novo
│   │   ├── _estado_do_modelo.html    # novo
│   │   ├── compor_cronograma.html   # Como preencher
│   │   ├── compor_revisao.html      # inclui o mapa
│   │   └── _mapa_do_certame.html    # novo
│   └── static/interface/
│       ├── modelos-de-etapa.js      # novo: estado vivo do cartão (R-005)
│       ├── gestao/telas.css         # regra do Elimina? ao lado das dependentes da forma
│       ├── telas/compor-etapas.css  # painel, aviso, marcas
│       └── telas/compor-revisao.css # mapa
├── novidades/novidades.toml         # a nota, pela curadoria
backend/tests/
├── unit/editais/test_modelos_de_etapa.py
├── interface/test_modelos_de_etapa.py
├── interface/test_novo_evento_da_etapa.py
├── interface/test_mapa_do_certame.py
├── integration/editais/test_submissao_com_confirmacao_pendente.py
├── migrations/test_migrations.py    # editais sobe para 38, com a justificativa
└── javascript/modelos-de-etapa.test.js
doc/visao-do-sistema (ou o documento que a acompanha)   # a seção da composição
```

## Como a parte A se faz

1. **Domínio** (`editais/domain/modelos_de_etapa.py`): `MODELOS` (a *Tabela dos modelos*), `contexto`,
   `visiveis`, `pendentes`, `achados`. Função pura, testada sem banco.
2. **Persistência**: o modelo e a migration; `application.modelos_de_etapa.regravar(actor, edital,
   etapas, contextos)` exige `edital:elaborar`, Edital em elaboração e Processo aceitando mudança, e
   substitui o JSON; `ler(edital)` devolve o dicionário.
3. **Fragmento**: `fragmento_etapa` aceita `?modelo=`; funde `MODELOS[chave].valores` na Etapa nova
   com `modelo` e marca as decisões de `a_confirmar` como pendentes. Chave desconhecida → 404, como
   rota inexistente.
4. **Leitura** (`ler_etapas`): `modelo`, `eliminaResposta`, os ocultos de contexto e a presença dos
   efeitos; devolve, além das Etapas, os contextos a gravar (R-005). A Etapa sem `modelo` é lida
   exatamente como hoje.
5. **Gravação**: em `_gravar_etapa`, no passo Etapas, depois do `replace_draft` e na mesma transação,
   `regravar` com os contextos lidos.
6. **Reexibição**: `_cartoes_das_etapas` acrescenta a cada Etapa de modelo o estado de cada campo
   (sugerido, a completar, a confirmar), o aviso e o contexto confirmado; depois de uma recusa, o
   estado vem do digitado.
7. **Script** (`modelos-de-etapa.js`): no cartão de modelo, a mudança de forma, alcance, Modalidades
   ou caráter recalcula o contexto; se ele deixar de ser o confirmado, desmarca a decisão e esvazia o
   oculto; a resposta grava o contexto atual no oculto; o aviso tira o item resolvido e põe o que
   aparece; o campo editado perde a marca de sugestão; "Escolher outro modelo" com campo mudado pede o
   segundo clique.
8. **Submissão e Revisão**: `submit_edital` soma os achados; `_pendencias` também, no Edital em
   elaboração.

## Como a parte B se faz

`ler_etapas` lê `etapa-N-scheduleEventId == "novo"` com início e término; a criação de Eventos
(`com_eventos_da_publicacao_propria`) ganha o ramo da execução, que cria o Evento na posição da data
e põe a identidade nova em `scheduleEventId`; a descrição composta acompanha o nome. O template usa o
mesmo bloco de datas do papel da publicação própria.

## Como a parte C se faz

`mapa_do_certame.mapa(edital, snapshot, pendencias, contexto)` devolve os Perfis com os pontos.
Para cada Perfil: `andamento.sequencia_do_perfil` dá a sequência; o ponto de Inscrição abre; cada
Etapa e cada marco viram um ponto com o resumo e as três colunas; a Condução fecha. As publicações
vêm das fontes do R-011; os avisos, da lista de pendências pelo caminho (R-012); as decisões pendentes
da Etapa, do contexto (FR-10144). A Revisão inclui o parcial acima de "O que falta para submeter",
só antes da publicação.

## Como a parte D se faz

Texto nos dois `details.como-preencher` (R-013).

## Testes previstos por requisito

| Requisito | Teste |
|---|---|
| FR-10100, FR-10101 | o painel lista as sete opções na ordem, cada uma com o `hx-get` certo; somente leitura não o mostra |
| FR-10102, SC-3900 | para cada modelo: compor pelo fragmento, confirmar, gravar, e comparar `etapas_persistidas` e o resumo canônico com os da Etapa em branco com os mesmos valores |
| FR-10103, FR-10104 | o fragmento de cada modelo traz cada valor da Tabela; nenhum campo fora dos de `_etapa.html` |
| FR-10105 | o fragmento não grava; trocar de modelo substitui o cartão (o mesmo índice, sem valores do anterior) |
| FR-10106 | "Em branco" devolve o fragmento de hoje, byte a byte, salvo o painel |
| FR-10107 | o modelo de heteroidentificação nasce "Verificação da autodeclaração" e não cai na advertência da FR-7336 da `171` |
| FR-10108, UX-1801 | o aviso lista Confirme e Complete com âncoras para os campos; some sem item |
| FR-10109 | o painel aparece onde o botão aparecia |
| FR-10110 a FR-10112 | as marcas de estado por campo; "Elimina?" no lugar da caixa; "Não" ≠ sem resposta |
| FR-10113, FR-10114, FR-10142, SC-3901 | domínio: todas as transições de forma, alcance, Modalidades e caráter a partir de cada modelo; interface: gravar com o oculto de contexto antigo deixa pendente; recarregar não muda nada |
| FR-10115, FR-10116 | a decisória de modelo nasce eliminatória sem pendência; o efeito escondido não se grava |
| FR-10117, FR-10143, SC-3902 | a gravação com pendência passa; a submissão é recusada com o achado; respondida, passa |
| FR-10118, FR-10119 | o papel sem Evento continua aviso no rascunho; `validate_for_publication` devolve o mesmo com e sem o contexto |
| FR-10141 | o snapshot, o resumo canônico e a `RevisaoEdital` são os mesmos com e sem o contexto; remover a Etapa a tira do JSON |
| FR-10144 | Etapa com efeito pendente: o mapa e o cartão dizem *a confirmar*, nunca "deixa de concorrer pela reserva" |
| FR-10120 a FR-10125, FR-10145, SC-3910 | criar pelo cartão; recusas; posição pela data; remover a Etapa deixa o Evento; renomear acompanha; regravar três vezes e gravar outro passo: um Evento e uma linha no documento |
| FR-10126 a FR-10135, FR-10146, SC-3905 a SC-3907 | os três cenários do protótipo montados por fixture: pontos, colunas, publicações, passagens e avisos; cada frase de "prossegue" vem de um campo; as pendências da Revisão iguais com e sem o mapa; Perfil sem marco; nenhuma consulta a inscrição |
| FR-10136, FR-10137, FR-10147, SC-3909 | o guardião da FR-428; as entradas novas nos dois blocos |
| FR-10148 | enumerada, desempatada, de outro Perfil, não classificatória, restrita, sem marco nenhum e na Retificação: sem aviso; um por Etapa, nunca impeditivo; na Revisão, no ponto da Etapa e em "O que falta" |
| FR-10139 | a seção de validação continua com as `Q-VAL-` abertas no `tasks.md` e no PR |
| FR-10140 | esta seção "Operação e ajuda" |
| UX-1800 a UX-1804 | marca em texto além da cor; foco no "Ir ao campo"; 375 px sem rolagem horizontal; títulos e listas de definição no mapa; classes com regra na folha |
| SC-3903, SC-3904, SC-3908 | a sessão com os elaboradores — **pendente**, não simulada |

## Complexity Tracking

| Acréscimo | Por que é preciso | Alternativa mais simples descartada |
|---|---|---|
| Uma tabela de rascunho | a `Q-COMP-2` decidiu guardar o contexto, e ele precisa sobreviver às gravações dos outros passos sem entrar no conteúdo | colunas na Etapa (levariam a origem ao domínio); a sessão (não cobra a submissão) |
| Uma regra na submissão | a `Q-COMP-1` decidiu impedir a submissão | nenhuma: é a decisão do usuário |
| Um script | a confirmação acompanha a configuração na própria tela (C-17) | só servidor: a pessoa veria o efeito com resposta velha até gravar |

## Perguntas ao usuário

Nenhuma nova. As `Q-VAL-1` a `Q-VAL-8` continuam abertas até a sessão com os elaboradores.
