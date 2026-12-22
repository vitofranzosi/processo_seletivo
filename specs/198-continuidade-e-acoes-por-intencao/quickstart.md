# Quickstart: verificar a continuidade e as ações por intenção (198)

Roteiro de quem implementa, para conferir na tela o que os testes prendem. O roteiro com pessoas está
em [validacao-com-a-equipe.md](validacao-com-a-equipe.md).

## Preparar

Um banco próprio para a worktree (`CLAUDE.md`, *Um banco de teste por worktree*), com `seed_demo` e os
cenários, carregados no mesmo dia:

```bash
cd backend
make preparar DB_NAME=ps_198
CENARIOS_DE_TREINAMENTO=true uv run python manage.py carregar_cenarios_de_treinamento --banco ps_198 --cenario C02 --cenario C05 --cenario C13 --cenario C14 --cenario C22
```

O runserver precisa de `INTERFACE_SELETOR_IDENTIDADE=true` (sem ele, `/gestao/` devolve 503).

## Incremento A

| Cenário | Entrar como | Fazer | Conferir |
|---|---|---|---|
| C05 | `treino.presidencia` | abrir a Distribuição da prova pelo Centro | a trilha tem "Edital SIM05/2026" |
| C05 | `treino.presidencia` | consolidar a prova | a frase do consolidado; "Em seguida, neste Edital" com o ato e o papel; "Voltar ao Centro de Controle do Edital" |
| C22 | Publicador | publicar o resultado preliminar da verificação | a resposta é da gestão; "Ver na página pública" abre o documento; "Em seguida" diz que o definitivo aguarda até ‹dia› |
| C13 | Elaborador, Homologador, Publicador | criar, enviar, homologar e publicar uma Retificação | cada resposta nomeia o ato e quem age no passo seguinte; o último leva ao Edital |
| C06 ou C12 | `treino.presidencia` | um ato do marco | o bloco da `139`, sem mudança |

E a suíte:

```bash
make test-pg DB_NAME=ps_198 PYTEST_ADDOPTS="tests/interface/test_continuidade_dos_atos.py tests/interface/test_em_seguida.py tests/integration/treinamento/test_continuidade_nos_cenarios.py"
```

## Incremento B

| Cenário | Entrar como | Conferir |
|---|---|---|
| C13 | Elaborador | "Corrigir o Edital ou mudar uma data" na primeira dobra, com link |
| C13 | `treino.presidencia`, sem papel | a mesma linha em texto, com o papel (`Q-OP-1`) |
| C02 | Gestor | "Ver as inscrições recebidas (3)"; "Suspender as inscrições" |
| C02 | `treino.avaliacao1` | o cartão não aparece |
| C14 | Gestor | "Encerrar ou cancelar o Edital", por último, levando à tela que mostra o que falta |
| qualquer | Gestor, com `SUSPENSAO_DAS_INSCRICOES=false` e `COMUNICADOS_DO_EDITAL=false` | as duas linhas somem; nada desabilitado no lugar |

**O C13 nasce sem comissão** (achado de 21/12): `treino.presidencia` não preside nada nele, e não
vê o cartão. Para a linha da presidência, constitua-a antes, como o caso
`test_c13_a_presidencia_sem_papel_le_quem_pode_sem_link` faz (`adicionar_membro`, pelo Gestor).

A 375 px, o cartão empilha abaixo de "O que fazer agora", sem rolagem horizontal; o console do
navegador não acusa violação de CSP.

## Antes do PR

```bash
cd backend && make lint check test-pg DB_NAME=ps_198
```
