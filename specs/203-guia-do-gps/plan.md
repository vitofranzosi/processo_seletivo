# Implementation Plan: Guia do GPS — "como faço", tarefa a tarefa, conferido pela suíte

**Branch**: `claude/203-guia-do-gps` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: a spec de 21/12/2026 (#669), com as quatro respostas do usuário (`Q-GUIA-1` B, `Q-GUIA-2` A,
`Q-GUIA-3` A, `Q-GUIA-4` sem capturas), relida contra a `main` em `56065694`. **Sem implementação nesta
sessão**: o usuário quer ver o plano antes.

## Summary

O Guia entra **com o catálogo vazio**: os tutoriais de produção são o GUIA-2. O que esta entrega põe no
ar é o que precisa existir antes do primeiro tutorial — a forma, os guardiões, a página e a ligação com a
ajuda que as telas já têm — e a **prova de que os guardiões funcionam num percurso real**.

Quatro peças:

1. **O catálogo** (`processo_seletivo/guia/`): `catalogo.py` lê `tutoriais.toml` como as Novidades leem
   as notas — forma, papéis do vocabulário existente (R-003), rótulos marcados entre « » no texto (R-002),
   sem campo de imagem — e diz o que está disponível no ambiente. Sem modelo, sem app, sem migration
   (R-001).
2. **Os guardiões** (`tests/guia/`): a forma e as referências sem banco; a configuração contra a de
   produção, carregada com o ambiente mínimo num subprocesso (R-005); e a **conferência nos cenários** —
   cada tutorial monta o seu cenário, entra como a pessoa de cada papel do passo e procura cada rótulo
   no HTML da tela, com as configurações de funcionalidade **no valor de produção** (R-005, R-007).
3. **A página e a barra** (`interface/guia_do_gps.py`): "Guia do GPS" no grupo Ajuda, só com tutorial
   disponível; busca e filtro por papel em memória, sem script e sem consulta (R-009, R-010).
4. **A ajuda contextual**: a tag `{% passo_a_passo %}`, uma vez por tela, nos blocos recolhidos que já
   existem (R-012).

E o **demonstrativo** (R-011): um tutorial **só da suíte** — decidir um recurso e acompanhar a decisão,
no C08, com o Julgador de recursos e a Presidência em três telas (Minhas atividades, os recursos do
Edital e o Centro) —, com um caso verde e um caso que reprova para cada guardião. Ele nunca entra no
catálogo da release; a suíte confere isso.

### O que os guardiões provam, e o que fica com a equipe

**A presença dos botões detecta a desatualização**: se a tela mudou o rótulo, deixou de abrir para o
papel, ou passou a depender de algo que produção não liga, o PR que mudou a tela não passa sem corrigir o
tutorial. **Que a instrução ensina a tarefa certa** — a ordem, o momento, o que se faz antes e depois —
**quem confere é a equipe**: quem redigiu lê a transcrição (FR-10742), e outra pessoa da equipe lê o
texto pela diretriz (FR-10743). Nenhum guardião desta spec pretende o contrário, e o guia de curadoria
diz isso a quem escreve.

## Technical Context

**Language/Version**: Python 3.12, Django 5.

**Primary Dependencies**: nenhuma nova. TOML pelo `tomllib` da biblioteca padrão.

**Storage**: nenhum. O catálogo é arquivo da release (FR-10700); nada se grava (FR-10726).

**Testing**: pytest. A forma e as referências rodam sem banco; a conferência nos cenários contra
PostgreSQL (`make test-pg DB_NAME=ps_203`), com o C08 e os atalhos de `tests/fixtures/treinamento.py`.

**Target Platform**: a gestão (`/gestao/guia` e as telas com bloco recolhido de ajuda).

**Project Type**: aplicação web renderizada no servidor; nenhum script novo.

**Performance Goals**: a página e a barra não acrescentam consulta (SC-4503; a barra já é presa a zero
em `test_novidades.test_a_barra_conta_sem_consultar_o_banco`, e o Guia entra no mesmo teste). Na suíte,
o custo é um cenário por tutorial (R-008); o do demonstrativo se mede e fica no quickstart.

**Constraints**: CSP sem inline (folha em `telas/guia-do-gps.css`); toda classe citada com regra na
folha; `<details>` sem script; 375, 1.280 e 1.440 px sem rolagem horizontal (UX-2401); a lista de
exceções da renderização "como em produção" explícita e com motivo (R-005).

**Scale/Scope**: catálogo vazio nesta entrega; cinco a oito tutoriais na primeira leva; equipe de duas
ou três pessoas acumulando papéis.

## Constitution Check

*GATE: antes da Fase 0 e de novo depois da Fase 1.* **Passa nas duas.**

| Princípio | Como o plano o atende |
|---|---|
| I. Linguagem ubíqua | O Guia não cria papel, fase nem categoria (`D-004`, `D-007`): os papéis vêm do catálogo de papéis e das bases do resolvedor da `161` (R-003), e o rótulo é o que a tela escreve (FR-10706). |
| II. Integridade normativa | Nada é gravado; nenhum ato do certame é tocado. O demonstrativo monta o C08 no banco da suíte, como os testes dos cenários já fazem. |
| III. Segurança, negar por padrão | Ler um tutorial não dá acesso a nada: "Abrir a tela" só aparece a quem a barra oferece a seção (FR-10724, a regra da FR-7412). A conferência prova o alcance pela autorização real da tela (FR-10712). Nenhum nome de pessoa no texto (FR-10706). |
| IV. Regras explícitas | "Ligado em produção" tem uma definição só — o ambiente mínimo de produção — e uma lista de exceções escrita (R-005). A disponibilidade no ambiente é a mesma função para a página, a busca, o filtro, a barra e a ajuda contextual (data-model). |
| V. Rastreabilidade e simplicidade | Um pacote, um arquivo, uma view, uma tag, um parcial; nenhum modelo nem dependência. O resolvedor de parâmetros de rota resolve só `edital_id` e `processo_id` (R-006) até a primeira leva pedir mais. Cada requisito tem linha em [rastreabilidade.md](rastreabilidade.md). |
| VI. Jornada demonstrável | O demonstrativo é um percurso que a equipe fará (o recurso, leva 2), em dois papéis e três telas; o [quickstart](quickstart.md) o percorre pela suíte e pela interface. |

**Releitura depois da Fase 1.** O desenho não acrescenta complexidade além da conferência nos cenários,
que é o que a decisão 5 do usuário pede ("verificação automática"). Três pontos de cuidado: o teste da
moldura que exige toda seção visível (R-010) muda para injetar um tutorial; a carga da configuração de
produção sai de `test_configuracao_producao.py` para uma fixture, sem mudar o que faz (R-005); e o
custo por tutorial na suíte, que só se mede ao implementar (R-008).

## Operação e ajuda

1. **Responsabilidade nova**: redigir (a equipe), transcrever e rodar os guardiões (quem desenvolve),
   ler o tom (outra pessoa da equipe). Quem muda uma tela citada corrige o tutorial no mesmo PR.
2. **Minhas atividades**: nada. Tutorial não é ato do certame; a suíte cobra.
3. **Fluxo existente**: nenhum muda. A barra ganha uma seção só quando houver tutorial; blocos recolhidos
   ganham uma linha só onde houver tutorial que cite a tela — com o catálogo vazio, nada aparece.
4. **Tutorial e ajuda contextual**: é o assunto. Nenhum tutorial de produção nasce aqui.
5. **Procedimento novo**: `doc/curadoria-do-guia.md` (o modelo do rascunho, a transcrição, a leitura do
   tom, a lista da revisão e o que os guardiões não provam). A nota das Novidades sobre o Guia espera o
   primeiro tutorial: anunciar uma página vazia seria anunciar o que não existe para quem lê.

## Project Structure

### Documentation (this feature)

```text
specs/203-guia-do-gps/
├── spec.md
├── plan.md              # este arquivo
├── research.md          # R-001 a R-014 (R-014: o que o analyze apontou)
├── data-model.md        # Tutorial, Passo; nada no banco
├── quickstart.md        # o roteiro de validação
├── contracts/
│   ├── catalogo-do-guia.md   # o arquivo, a leitura e os guardiões
│   └── telas.md              # a página, a barra e a linha da ajuda contextual
├── rastreabilidade.md   # requisito → onde → prova
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
backend/processo_seletivo/
├── guia/                              # novo pacote, sem apps.py (R-001)
│   ├── __init__.py
│   ├── catalogo.py                    # ler, tutoriais, disponiveis, papéis (R-002, R-003)
│   └── tutoriais.toml                 # só o cabeçalho: o catálogo nasce vazio
└── interface/
    ├── guia_do_gps.py                 # a view (R-009)
    ├── navegacao.py                   # + Secao "Guia do GPS" (R-010)
    ├── urls.py                        # + path("guia", …, name="guia")
    ├── templatetags/interface_extras.py   # + passo_a_passo (R-012)
    ├── templates/interface/
    │   ├── base.html                  # + símbolo i-guia no sprite
    │   ├── guia_do_gps.html
    │   ├── _passo_a_passo.html
    │   └── (os 16 templates com bloco recolhido de ajuda: + {% passo_a_passo %}, uma vez)
    └── static/interface/
        ├── gestao/…                   # + .passo-a-passo na folha comum (só espaço)
        └── telas/guia-do-gps.css

backend/tests/
├── fixtures/guia.py                   # usar_o_demonstrativo (R-012)
├── test_configuracao_producao.py      # intocado: o Guia importa o AMBIENTE_MINIMO dele (R-005)
├── interface/conftest.py             # + catalogo_de_teste
├── interface/test_shell_da_gestao.py  # dois testes injetam um tutorial (R-010)
├── interface/test_novidades.py        # a barra sem consulta, com o Guia
└── guia/
    ├── conftest.py                    # catalogo_de_teste (R-012)
    ├── atores.py                      # papel → ator do cenário (R-004)
    ├── producao.py                    # valores de produção, exceções com motivo (R-005)
    ├── conferencia.py                 # os guardiões: referências, produção, nas telas
    ├── tutoriais_de_teste.toml        # o demonstrativo (R-011)
    ├── test_catalogo.py               # forma, limites, vocabulário, referências
    ├── test_producao.py               # configuração declarada x produção
    ├── test_conferencia_nos_cenarios.py   # rótulo, alcance, como em produção
    ├── test_demonstrativo.py          # o verde e uma reprovação por guardião
    ├── test_pagina.py                 # busca, filtro, ordem, vazio, endereço, consultas
    └── test_ajuda_contextual.py       # a linha, a tag uma vez por tela, nenhum bloco novo

doc/curadoria-do-guia.md               # FR-10740
```

**Structure Decision**: o monólito de sempre. O pacote `guia/` guarda só o que é do catálogo; tudo o que
é tela fica em `interface/`, como as Novidades.

## Complexity Tracking

Nenhuma violação da Constituição a justificar.
