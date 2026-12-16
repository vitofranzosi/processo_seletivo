# Quickstart: Comunicados do Edital

O roteiro de validação da jornada de ponta a ponta (Princípio VI). **Tudo pela interface**: nada de
shell para criar comunicado, nada de banco. O preparo do ambiente usa os comandos de sempre.

## Pré-requisitos

- Worktree com `.env` próprio e banco próprio: `DB_NAME=ps_192`, `POSTGRES_DB=ps_192`. Passe-os como
  variável do `make`, e não do ambiente (`AGENTS.md`).
- `uv sync --extra dev`, e `--extra navegador` para o caso de navegador.
- `make preparar DB_NAME=ps_192`: três passos e a semente das Unidades. A linha da proteção diz
  `N de 87` (medido na hora), e o primeiro número não pode ser zero.
- `seed_demo`, para Editais publicados com autoridade habilitada.
- `INTERFACE_SELETOR_IDENTIDADE=true`, para entrar na gestão com o papel exato.
- `COMUNICADOS_DO_EDITAL` não precisa de nada fora de produção: vem ligada.

## Cenário 1 — publicar e ler (US1, SC-3200, SC-3201)

1. Entrar como `carla.publicadora` com os papéis Elaborador e Publicador, ou como a presidência da
   comissão do Edital.
2. Centro do Edital publicado → cartão "Documentos publicados" → **Novo comunicado**.
3. Conferir: a orientação em quatro linhas, com a frase da suspensão e sem botão de suspender, e os
   caminhos formais recolhidos. No Centro, "Comunicados do Edital" ao lado de "Avisos aos candidatos",
   cada um com o canal.
4. Título "Aula inaugural". O texto, com dois parágrafos, dois itens com "•", uma URL curta, uma URL
   maior que a linha e um e-mail. Escolher a autoridade.
5. **Guardar e ver a prévia**. Na mesma página, abaixo do texto:
   - o número é o 1;
   - o PDF tem a marca PRÉVIA;
   - o item aparece como sairá na lista;
   - a URL longa aparece em "Endereços sem link no PDF".
6. Mudar uma palavra do texto: o botão de publicar fica desabilitado até nova prévia. Refazer a prévia,
   marcar a declaração e **Publicar o comunicado**, sem sair da página. Conferir o "Comunicado nº 1
   publicado", com o link.
7. Em outra janela, sem sessão, abrir a página da seleção a 375 px. Conferir:
   - "Edital e documentos" com o Comunicado nº 1 no topo;
   - a página do comunicado, com parágrafos, itens e links clicáveis;
   - o PDF baixado, em que a URL curta e o e-mail são clicáveis.
8. Conferir que o cabeçalho, a frase do período e o Cronograma da página da seleção são os mesmos de
   antes.

**Esperado**: o cronômetro do passo 2 ao 6 abaixo de 5 minutos para quem nunca publicou (SC-3201).

## Cenário 2 — tornar sem efeito com substituto, e sem (US2)

1. No detalhe do nº 1: **Tornar sem efeito** → motivo → "Publicar um comunicado novo no lugar".
2. Conferir que a página pública **ainda** não marca o nº 1.
3. Corrigir o texto, ver a prévia (que diz "torna sem efeito o Comunicado nº 1, de …, porque …") e
   publicar o nº 2.
4. Página pública:
   - o nº 2 no topo;
   - o nº 1 marcado "Sem efeito desde …, veja o Comunicado nº 2";
   - na página do nº 1, a marca antes do texto;
   - o PDF do nº 1 é o mesmo arquivo, com o mesmo resumo do detalhe da gestão (SC-3204).
5. No nº 2: **Tornar sem efeito** → "Só tornar sem efeito" → conferir o texto gerado → publicar o nº 3.
6. Conferir que o nº 3 não oferece "Tornar sem efeito" (FR-9446).

## Cenário 3 — permissões (US3, SC-3210)

Pelo seletor de identidade:

| Quem | O que deve ver |
|---|---|
| Só Elaborador | Botão "Novo comunicado"; no rascunho, sem ação de publicar e com a frase da UX-1203 |
| Só Publicador | Sem "Novo comunicado"; o rascunho em leitura, com a prévia já montada e o bloco de publicar |
| Gestor | Só a lista dos publicados |
| Outra unidade | 404 em todas as rotas da gestão dos comunicados |

## Cenário 4 — estados (US4, SC-3202)

1. Encerrar um Edital (Gestor) com o Processo ativo. Publicar um comunicado nele. Conferir que o Edital
   continua encerrado e o Centro não mudou de ações.
2. Cancelar outro Edital. Conferir que não há "Novo comunicado", que o rascunho deixado só se descarta e
   que os comunicados publicados continuam na página pública.
3. Encerrar o Processo (G-1, aprovada) e publicar. O comunicado é aceito e o detalhe diz "Publicado
   com o Processo encerrado". No mesmo Processo, uma Retificação e um aviso continuam recusados.

## Cenário 5 — CPF e caractere (US5)

1. Colar no texto um CPF válido formatado. Guardar: aviso com o número mascarado. Publicar: recusa.
2. Trocar por um CPF com dígito errado e por um telefone "(27) 99999-0000". Nada é apontado.
3. Pôr "≥" no título. O aviso nomeia o caractere, e a publicação recusa.

## Cenário 6 — o que não vaza (US6)

1. Reaproveitar o Edital com comunicados → o Edital derivado não tem comunicado nem rascunho.
2. Aplicar um modelo da biblioteca feito a partir dele → idem.
3. Importar um arquivo de configuração com a chave `comunicados` → recusado pelo esquema.

## Auditoria de UI

Depois da implementação, o mesmo roteiro é percorrido no navegador do app, a 1280 e a 375 px, e o
resultado vai para `auditoria-de-ui.md` (T057), como na `187`.

## Testes automatizados

```bash
cd backend && make lint check
```

```bash
cd backend && make test-pg DB_NAME=ps_192 PYTEST_ADDOPTS="tests/unit/comunicados tests/integration/comunicados tests/interface/test_comunicados_gestao.py tests/interface/test_comunicados_permissoes.py tests/portal/test_comunicados_publicos.py tests/test_dependencia_do_comunicado.py tests/test_vocabulario_do_comunicado.py tests/test_citacoes_de_requisito.py"
```

```bash
cd backend && PDFA_EXEMPLARES=$HOME/pdfa-192 uv run python -m pytest tests/pdfa -q
```

A conformidade do veraPDF é conferida no job `pdfa` do CI. A suíte inteira, uma vez no fim e sozinha no
cluster: `make test-pg DB_NAME=ps_192`.

## Dados de demonstração

Nenhum comunicado no `seed_demo`. A jornada é a demonstração, e um comunicado semeado esconderia o
"Novo comunicado" do cenário 1.
