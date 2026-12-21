# Quickstart: conferir o Guia do GPS

Roteiro de validação da implementação da GUIA-1. Os comandos rodam de `backend/`, contra PostgreSQL, com
um banco próprio da worktree (`CLAUDE.md`, *Um banco de teste por worktree*).

## 1. Os guardiões, sem banco

```bash
uv run pytest -q tests/guia/test_catalogo.py tests/guia/test_producao.py
```

Esperado: verde. O catálogo da release está vazio e passa (FR-10718); o demonstrativo passa pela forma,
pelo vocabulário, pela rota, pelo papel, pelo cenário e pela configuração de produção.

## 2. O demonstrativo, no C08

```bash
make test-pg DB_NAME=ps_203 PYTEST_WORKERS=0 PYTEST_ADDOPTS="tests/guia -v"
```

Esperado: o caso verde do demonstrativo — "decidir um recurso e acompanhar a decisão", Julgador de
recursos e Presidência, três telas (R-011) — e **um caso vermelho esperado por reprovação**: rota
trocada, papel inventado, rótulo com uma letra a mais, cenário inexistente, âncora inexistente,
configuração desligada em produção, passo da presidência declarado para o Julgador, e a tela atrás de
configuração desligada em produção sem declaração. Cada um confere a mensagem
`‹id›, passo ‹n›: ‹o que falta›`.

**Medido em 21/12** (serial, máquina livre): os dois casos do demonstrativo, cada um montando o C08,
levam ~11 s juntos — **~5 s por cenário montado**, o custo por tutorial que a primeira leva vai
multiplicar (R-008).

## 3. A desatualização de verdade

Numa cópia descartável da worktree, troque o texto de um dos rótulos que o demonstrativo cita — no
template ou na constante de onde ele sai — e rode o passo 2. Esperado: o caso verde reprova, nomeando o
tutorial, o passo e o rótulo. Desfaça a troca.

**O que este passo prova, e o que não prova.** A presença dos botões detecta que a tela mudou e o
tutorial ficou para trás. **Não** prova que a instrução ensina a tarefa certa, na ordem certa, para a
pessoa certa: isso é a leitura da equipe — quem redigiu lê a transcrição (FR-10742), e outra pessoa da
equipe lê o tom (FR-10743) —, e a pergunta 4 da seção "Operação e ajuda" de toda spec que muda uma tela
citada.

## 4. A página, pela interface

Com o servidor da worktree, o seletor de identidade ligado (`CLAUDE.md`) e o C08 carregado no banco de
demonstração, copie `tests/guia/tutoriais_de_teste.toml` sobre `processo_seletivo/guia/tutoriais.toml`
**sem commitar** — o demonstrativo nunca entra no catálogo da release — e desfaça ao terminar:

1. A barra mostra "Guia do GPS" no grupo Ajuda, antes de "Novidades".
2. "recurso" na busca acha o demonstrativo, e "Recurso" também (maiúscula e acento não contam); o
   filtro de papel oferece só "Julgador de recursos (1)" e "Presidência (1)", os que ele declara; uma
   busca sem resultado diz "Nenhum tutorial encontrado" e oferece "Limpar a busca e o filtro".
3. O tutorial mostra, nesta ordem: quem faz, os passos com a tela, "Pratique no cenário C08 —
   Resultado preliminar e recursos" e, se declarado, "Para entender".
4. A 375 px, sem rolagem horizontal.

Com o catálogo da release (vazio): a barra **não** tem "Guia do GPS", e `/gestao/guia` diz que o Guia
ainda não tem tutoriais neste ambiente.

## 5. A ajuda contextual

Ainda com o demonstrativo: no Centro do Edital do C08, o bloco "Entenda o ato" (ou o que a FR-10732
escolher na tela) traz "Passo a passo no Guia do GPS:" e o título; o link abre o tutorial já aberto. Numa
tela citada sem bloco recolhido, nada muda.

## 6. A suíte e os guardiões da documentação

```bash
make lint check
make test-pg DB_NAME=ps_203
```

E o que todo PR desta spec precisa verde: `tests/test_citacoes_de_requisito.py`,
`tests/test_readme_acompanha_o_codigo.py`, `tests/novidades`.
