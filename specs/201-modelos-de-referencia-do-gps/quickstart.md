# Quickstart: Modelos de referência do GPS

Roteiro para conferir a feature depois da implementação. Nada aqui publica Edital.

## Pré-requisitos

- PostgreSQL local (no macOS com Homebrew, exporte `LC_ALL`), `uv sync --extra dev`.
- `.env` copiado na worktree; `DB_NAME` próprio da worktree, passado **como variável do `make`**
  (`make test-pg DB_NAME=ps_201`), porque o `include .env` vence o ambiente.

## 1. A suíte

```bash
cd backend && make lint check test-pg DB_NAME=ps_201
```

Enquanto trabalha, só o que a feature toca:

```bash
cd backend && make test-pg DB_NAME=ps_201 PYTEST_ADDOPTS="tests/unit/editais/test_referencia.py tests/integration/editais/test_modelos_de_referencia.py tests/interface/test_modelos_de_referencia.py tests/authorization/test_modelos_de_referencia.py"
```

Esperado: um caso por modelo do catálogo em cada verificação de `test_modelos_de_referencia.py`
(research T-009), e as suítes da `023`, da `183` e da `188` sem alteração de asserção (SC-4207).

## 2. A instalação recém-preparada (SC-4200, SC-4201)

**Enquanto o catálogo da entrega estiver vazio** — até o primeiro modelo real passar pela revisão de
domínio —, a seção "Modelos do GPS" diz "Esta versão do GPS ainda não traz modelos", e os passos 3 a 7
não têm o que abrir. A implementação de 21/12 os percorreu num `ps_201_demo` recém-preparado com o
servidor rodando por um roteiro descartável, fora do repositório, que punha o catálogo do modelo
sintético (`tests/referencia_sintetica.py`) no lugar do da entrega; a submissão (passo 7) ficou com o
teste de interface, que a faz com a Caixa simulada da suíte, para não consultar a Caixa de verdade.

```bash
createdb ps_201_demo
```

```bash
cd backend && make preparar DB_NAME=ps_201_demo
```

Esperado na saída: `Unidades: N semeadas.` e o `N de M` de sempre — o `M` não muda com esta
feature. Nenhum passo para os modelos: eles já estão no código.

Suba o servidor com `INTERFACE_SELETOR_IDENTIDADE=true` sobre `ps_201_demo` e, em `/gestao/`,
entre na demonstração como Gestor para criar um Processo e um Edital do Cefor; depois, como
Elaborador:

1. Composição do Edital → Identificação → **Partir de um modelo**.
2. A biblioteca mostra "Modelos da instituição" com uma linha dizendo que não há nenhum, e "Modelos
   do GPS" com os cinco.
3. Abra um modelo de sorteio. Confira: "Quando usar", a aplicabilidade, o campo "Quando abrem as
   inscrições?", a frase da verificação, "O que você revisa" com os trechos do edital de referência,
   "Leia o modelo inteiro", a origem e as limitações.
4. Informe uma data e peça as datas. Esperado: a tabela de cada Evento com a data calculada e o dia
   da semana, sem nada gravado. Troque a data por uma de daqui a três dias: a publicação do Edital
   aparece marcada "antes de hoje". Volte a uma data distante.
5. Use o modelo com estas datas. Esperado: a etapa Identificação com o banner "Este Edital partiu
   do modelo do GPS…", a versão, a data da âncora e os itens a revisar, com os trechos e os anexos
   esperados.
6. Abra o Cronograma: as datas são as que a tabela mostrou. Mude uma e grave: grava como em
   qualquer Edital.
7. Declare a extração do sorteio na Classificação, acrescente os anexos esperados na etapa Anexos,
   reveja o que o banner aponta e submeta. Esperado: submissão aceita (a submissão consulta a Caixa
   sobre o concurso declarado: pede rede).
8. Confira no banco que não há Edital publicado nem versão consolidada:

```bash
cd backend && uv run python manage.py shell -c "from processo_seletivo.processos.models import Edital; from processo_seletivo.publicacoes.models_retificacao import VersaoConsolidada; print(Edital.objects.filter(status__in=['PUBLICADO','ENCERRADO']).count(), VersaoConsolidada.objects.count())"
```

Esperado: `0 0`.

## 3. A versão aplicada continua explicável (SC-4203, SC-4204)

Na trilha do Edital, a aplicação diz "a partir do modelo do GPS «nome», versão N". O resumo
gravado no evento é o `resumo_do_conteudo` da versão N em `editais/referencia/catalogo.py`, e o
arquivo `editais/referencia/modelos/<chave>/vN.json` continua no repositório. A reconstrução, num
shell, devolve o resumo aplicado do evento:

```bash
cd backend && uv run python manage.py shell -c "from processo_seletivo.auditoria.models import RegistroAuditoria as R; from processo_seletivo.editais.application.modelos_de_referencia import reconstruir; e=R.objects.filter(operation='APLICAR_MODELO_DE_REFERENCIA').latest('occurred_at'); print(reconstruir(e)[1] == e.detalhe['resumo_aplicado'])"
```

Esperado: `True`.

## 4. O guardião (SC-4205, SC-4206)

Numa cópia descartável da worktree, mude um caractere de um `vN.json` lançado e rode
`tests/unit/editais/test_referencia.py`: falha nomeando a chave e a versão. Desfaça.
