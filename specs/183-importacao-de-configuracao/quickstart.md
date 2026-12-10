# Quickstart — 183 Importação da configuração do Edital por arquivo

Roteiros que provam a feature de ponta a ponta. Para o contrato, ver
[contracts/contrato-do-arquivo.md](contracts/contrato-do-arquivo.md); para o que fica na trilha,
[contracts/detalhe-da-importacao.md](contracts/detalhe-da-importacao.md).

## Pré-requisitos

```bash
cd backend
uv sync --extra dev
```

Um banco próprio, para não disputar o de outras worktrees (`CLAUDE.md`):

```bash
export LC_ALL=en_US.UTF-8 DJANGO_SETTINGS_MODULE=config.settings.development \
       DB_NAME=ps_183 DB_USER=$USER DB_RUNTIME_USER=$USER INTERFACE_SELETOR_IDENTIDADE=true
createdb ps_183 && uv run python manage.py migrate && uv run python manage.py semear_unidades
uv run python manage.py runserver 8183
```

## Roteiro 1 — Importar, completar e publicar (SC-2960, SC-2965)

1. Em `http://localhost:8183/gestao/identificar/demonstracao`, entre como **Gestor** e crie um
   Processo com o Edital 29/2027.
2. Troque para **Elaborador** e abra "Elaborar o Edital". A Identificação mostra "Como começar este
   Edital".
3. "Partir de um arquivo de configuração" → envie
   `backend/tests/importacao/arquivos/e28.json` → "Conferir o arquivo".
4. **Esperado**:
   - a situação "Faltam N decisões";
   - o aviso de identificação divergente (28/2026 × 29/2027);
   - o resumo com 7 Perfis e 280 vagas;
   - nada no banco: a trilha do Edital não mudou.
5. Preencha "Mesma hora para todos os inícios sem resposta" com 08:00 e a dos términos com 18:00,
   escolha o cadastro de reserva, e "Aplicar as decisões e conferir de novo". **Esperado**: a
   situação "Pronto para importar".
6. "Importar para o rascunho". **Esperado**:
   - a Identificação com o aviso de configuração importada e o painel "Da importação" aberto;
   - as etapas Perfis, Cronograma, Etapas, Inscrição e Conteúdo preenchidas;
   - a Classificação pendente.
7. Complete a Classificação (marco por sorteio, corte e forma de convocação, com "aplicar a todos").
8. Submeta, homologue como **Homologador** e publique como **Publicador**, com a autoridade.
   **Esperado**: o Edital publicado e o PDF com as horas decididas no passo 5.

## Roteiro 2 — Recusas (SC-2961)

Para cada arquivo de `backend/processo_seletivo/editais/importacao/recursos/exemplos/invalidos/`,
envie e confira a mensagem descrita em `invalidos/LEIA-ME.md`. O rascunho continua vazio, e o
cartão de três opções continua na Identificação.

## Roteiro 3 — Conferência sem resíduo e confirmação vinculada (SC-2962, FR-8538)

1. Confira um arquivo e, **sem confirmar**, abra a Identificação: o cartão de três opções continua.
2. Confira de novo, edite no navegador o campo oculto `conteudo` (DevTools) e confirme.
   **Esperado**: "O arquivo não é o que foi conferido", e nada gravado.
3. Confira de novo; em outra aba, grave a Identificação; volte e confirme. **Esperado**: "O rascunho
   mudou desde a conferência. Confira de novo."

## Roteiro 4 — Painel durante a elaboração (SC-2966, FR-8550)

1. Depois do roteiro 1, grave a etapa Perfis sem mudar nada. O painel continua com as mesmas
   pendências e origens.
2. Remova um documento na etapa Inscrição. No painel, "Onde está no edital" o mostra como removido.
3. "Marcar como conferida" numa pendência. **Esperado**: "conferida por … em …", e a trilha com um
   `CONFERIR_IMPORTACAO`.

## Roteiro 5 — Telas (SC-2969)

Os roteiros 1 a 4 no navegador, a 1280 px e a 375 px, só por teclado num deles, conferindo:
- a ordem do foco;
- os rótulos das decisões;
- nenhuma rolagem horizontal;
- o console sem violação de CSP.

## Roteiro 6 — Orientação e *skill* (SC-2967, FR-8552, FR-8553)

1. Em "Gestão › Arquivo de configuração", baixe a *skill*. O zip contém:
   - `NUCLEO.md`, `LEIA-ME.md` e `esquema.json`;
   - os exemplos válidos e inválidos e a tabela de ambiguidades;
   - a embalagem `embalagens/skill/SKILL.md`.
2. `cmp` do `esquema.json` do zip com `backend/processo_seletivo/editais/importacao/recursos/esquema.json`:
   idênticos.
3. **Validação operacional** (pessoa da equipe sem conhecimento de JSON): seguindo só a página,
   obter a *skill*, gerar o arquivo de um edital numa ferramenta de IA da própria pessoa e chegar à
   conferência. Registrar onde travou.

## Roteiro 7 — Sessão cronometrada com a equipe (SC-2968)

**Não substitui os testes; mede o valor.** Duas pessoas, dois editais de tamanho parecido da amostra
(por exemplo, o 28/2026 e o 57/2026), datas futuras.

| Rodada | Pessoa A | Pessoa B |
|---|---|---|
| 1 | Edital X composto à mão | Edital X importado |
| 2 | Edital Y importado | Edital Y composto à mão |

Medir, com cronômetro, por pessoa e Edital:
- **à mão**: o tempo de compor as etapas Perfis, Cronograma, Etapas, Inscrição e Conteúdo;
- **importado**:
  - o tempo de gerar o arquivo (a *skill* na ferramenta da pessoa);
  - o tempo de importar, incluindo as decisões;
  - o tempo de conferir cada etapa com o PDF ao lado;
  - o tempo de corrigir;
  - o número de correções e o tipo de cada uma;
- **depois**: a compreensão das mensagens e a confiança no que veio, numa escala de 1 a 5, com
  comentário livre.

A Classificação fica fora da conta nos dois lados. Registre o resultado em
`specs/183-importacao-de-configuracao/evidencias.md`. **Enquanto não for feita, a redução de esforço
continua estimada**, e não medida.
