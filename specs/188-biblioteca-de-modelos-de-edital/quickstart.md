# Quickstart — 188 Biblioteca institucional de Modelos de Edital

## Antes do deploy

**`modelo:curar` passa a fazer parte do papel Administrador institucional** (FR-9045). Como nas
`110` e `170`, a ampliação não chega em silêncio:

1. confira quem tem o papel hoje, na página "Administração de acessos";
2. confirme com o responsável institucional que essas pessoas podem curar modelos;
3. só então faça o deploy.

A permissão não dá acesso a Processo, Edital nem resultado.

A migration `editais/0037` cria a tabela e o gatilho. Ela não é *append-only*, então o `M` de
`provisionar_papeis` não muda.

## Validação automatizada

```bash
cd backend
PYTEST_ADDOPTS="tests/unit/editais/test_modelos_de_edital.py tests/integration/editais/test_modelos_de_edital.py tests/authorization/test_modelos_de_edital.py tests/interface/test_modelos_de_edital.py -q" make test-pg DB_NAME=ps_188 PYTEST_WORKERS=2
```

Regressão do reaproveitamento e da importação (SC-3128):

```bash
PYTEST_ADDOPTS="tests/integration/editais tests/authorization/test_reaproveitamento.py tests/importacao tests/interface -q" make test-pg DB_NAME=ps_188
```

## Validação manual

1. Publique um Edital com sorteio e cotas no Cefor. Basta o `seed_demo`, ou o helper
   `levar_a_publicacao` num shell.
2. Como Administrador institucional, na entrada institucional, abra **Modelos de Edital →
   Disponibilizar modelo**, procure o Edital, dê nome, finalidade e categoria, e disponibilize.
   - **Esperado**: o cartão com "Sorteio" e "Ações afirmativas", sem você ter escrito isso.
3. Como Elaborador de outra Unidade, crie um Processo e abra a etapa Identificação do Edital vazio:
   **Partir de um modelo da instituição** → o modelo → "Pode ser usado neste Edital" → **Usar este
   modelo**.
   - **Esperado**: a composição preenchida, e o banner com o nome do modelo e os itens a revisar.
4. Tente abrir, como esse Elaborador, a gestão do Edital-base pelo identificador.
   - **Esperado**: 404.
5. Retifique o Edital-base e aplique o modelo noutro Edital vazio.
   - **Esperado**: vem a versão de antes. Depois, como curador, **Atualizar versão**, e a próxima
     aplicação traz a retificada. O primeiro derivado não muda.
6. **Descontinuar**.
   - **Esperado**: o modelo some da biblioteca do Elaborador, e o banner dos derivados continua
     nomeando o modelo.

## Validação humana pendente

- **SC-3130**: a sessão com a equipe. Um elaborador que não conhece o modelo escolhe e aplica o
  adequado em até cinco minutos.
