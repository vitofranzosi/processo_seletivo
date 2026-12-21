# Quickstart: Quem faz o quê

Validação pela interface, nos cenários de treinamento. Os testes automatizados cobrem o mesmo
percurso (`tests/integration/treinamento/test_quem_faz_o_que_nos_cenarios.py`).

## Preparação

```bash
cd backend
make preparar DB_NAME=ps_161
CENARIOS_DE_TREINAMENTO=true uv run python manage.py carregar_cenario_de_treinamento C08 C12 C16 C17 --banco ps_161
```

O runserver com `INTERFACE_SELETOR_IDENTIDADE=true` e o mesmo `DB_NAME`. Entre na gestão como
`treino.presidencia`, com o papel que o guia da equipe indica.

## C12 — a conferência por alocação (US1)

1. Abra o Edital do C12. Abaixo de "O que fazer agora" e do detalhe da fase, o bloco "Quem faz o quê
   neste Edital" está recolhido, e o título conta as frentes com trabalho.
2. Abra-o. Na frente **Convocação**, a linha "Conferir os documentos…" diz "Quem pode: você
   (presidência); treino.avaliacao2 (alocação à conferência)".
3. A base da conferência lista `treino.avaliacao2`, de todos os Perfis.
4. Entre como `treino.avaliacao2` (só avaliação): o Centro abre sem o bloco (US5).

## C08 — o recurso e o papel na unidade (US3)

1. Abra o Edital do C08 como a presidência. Na frente **Resultado e recursos**, a linha "Decidir 1
   recurso" diz **"Sem ninguém"**: nenhum vínculo de Julgador de recursos registrado na unidade — o
   seletor declara o papel na sessão, e não grava vínculo (FR-6907).
2. A espera do resultado definitivo diz a data com a origem, e não "sem ninguém".

## C16 e C17 — a formalização (US1, US2)

1. C16: a frente **Conclusão** nomeia `treino.formalizacao` (designação para a formalização), com os
   Perfis.
2. C17: a frente Conclusão diz "Ninguém designado para receber", e o título conta 1 sem ninguém.

## O que conferir em todos

- Nenhuma ocorrência de "atrasad", "seu prazo", "parado" (SC-2293).
- A 375 px, sem rolagem horizontal (UX-723).
