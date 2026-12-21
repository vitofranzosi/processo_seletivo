# Quickstart: Modelos de etapa e mapa do certame (199)

Como ver a feature funcionando e como verificá-la. Os detalhes estão no [contrato das telas](contracts/telas.md)
e no [modelo de dados](data-model.md).

## Pré-requisitos

- O ambiente do README, com o banco preparado (`make preparar`) e as migrations aplicadas — a `0038`
  de `editais` é desta feature; confira com `manage.py migrate --check` e **leia o `echo $?`**.
- `INTERFACE_SELETOR_IDENTIDADE=true` para abrir `/gestao/`.
- Um Edital em elaboração, com Cronograma, Perfil com Modalidade PP e as duas Etapas do protótipo
  (análise documental e prova de títulos). O `seed_demo` serve, ou o helper `levar_a_publicacao` dos
  testes parado antes de publicar.

## Roteiro de verificação (no navegador, como Elaborador)

1. **Passo Etapas → Acrescentar Etapa.** O painel lista sete opções. Escolha **Prova de desempenho
   didático**: o cartão abre com nome, forma, máxima 100, peso 1 e "Classificatória" marcados como
   sugestão; o aviso pede confirmar "Elimina?" e completar o Evento.
2. Troque o peso para 2, responda **Sim**, informe 70, escolha **Novo Evento neste Cronograma** com
   início em 08/02 e término em 10/02, e grave. Volte ao passo: as respostas continuam; o Cronograma
   tem **um** Evento novo, na posição da data.
3. **Acrescentar Etapa → Heteroidentificação.** O cartão abre "Verificação da autodeclaração", 3
   pareceres, unanimidade, publicações próprias; os dois efeitos sem opção marcada. Grave **sem**
   responder: o rascunho grava.
4. **Revisão.** O mapa mostra, no Perfil, a verificação *a confirmar*; "O que falta para submeter"
   traz os dois efeitos como impedimento; **Submeter** recusa.
5. Responda os efeitos, marque PP, escolha os Eventos das publicações e grave. Mude as Modalidades
   para PcD: os efeitos voltam sem resposta. Recarregue: continuam sem resposta (o contexto mudou);
   responda, recarregue: continuam respondidos.
6. **Revisão** de novo: cada ponto com as três colunas; a verificação "move entre listas"; as
   publicações com a data do Evento, e o resultado do marco "no ato"; o aviso dos prazos de recurso
   no marco.
7. A 375 px (`resize_window`), o mapa empilha as colunas sem rolagem horizontal.

## Testes

```bash
cd backend && make lint check
```

```bash
cd backend && make test-pg DB_NAME=ps_199 PYTEST_ADDOPTS="tests/unit/editais tests/interface/test_modelos_de_etapa.py tests/interface/test_novo_evento_da_etapa.py tests/interface/test_mapa_do_certame.py tests/integration/editais tests/migrations"
```

```bash
cd backend && node --test tests/javascript/modelos-de-etapa.test.js
```

A suíte inteira, uma de cada vez no cluster: `make test-pg DB_NAME=ps_199`.

## O que não se verifica aqui

SC-3903, SC-3904 e SC-3908 se medem na sessão com os elaboradores (`roteiro-validacao-composicao.md`),
que ainda não aconteceu. Nada desta verificação substitui a sessão.
