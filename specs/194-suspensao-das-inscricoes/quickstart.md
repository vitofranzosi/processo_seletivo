# Quickstart: Suspensão e retomada das inscrições

O roteiro de validação da jornada de ponta a ponta (Princípio VI). **Tudo pela interface**: nada de shell
para suspender, nada de banco. O preparo do ambiente usa os comandos de sempre. Os atos e as frases estão
em [contracts/atos.md](contracts/atos.md) e [contracts/telas.md](contracts/telas.md).

## Pré-requisitos

- Worktree com `.env` próprio e banco próprio, passados como variável do `make`, e não do ambiente
  (`CLAUDE.md`): `make preparar DB_NAME=ps_194`. A linha da proteção diz `N de 89` (medido na hora), e o
  primeiro número não pode ser zero.
- `uv sync --extra dev`, e `--extra navegador` para o caso de navegador.
- `seed_demo`, para Editais publicados com o período aberto, autoridade habilitada e rascunhos.
- `INTERFACE_SELETOR_IDENTIDADE=true`, para entrar na gestão como `gustavo.gestor`.
- `SUSPENSAO_DAS_INSCRICOES` e `AVISOS_AOS_CANDIDATOS` não precisam de nada fora de produção: vêm ligadas.
- O código de acesso do portal e os avisos saem no terminal: o do `runserver` e o do `despachar_avisos`,
  respectivamente.

## Cenário 1 — suspender com o período aberto (US1, SC-3400, SC-3405)

1. No portal, como uma candidata, abrir um rascunho no Edital de período aberto e gravar um campo. Como
   outra, enviar uma inscrição.
2. Na gestão, como `gustavo.gestor`: Centro do Edital → **Interromper o Edital** → **Suspender as
   inscrições**. Conferir a linha "reversível" e, na página, o alcance (1 rascunho, ao menos 1 inscrição
   enviada) e o que acontece com cada grupo.
3. Motivo e autoridade → **Ver a prévia**. O PDF diz "PRÉVIA", "Suspensão das inscrições nº 1", o
   motivo, e não diz "encerradas", "prorrogado" nem "cancelado". Mudar o motivo: a publicação desabilita
   até nova prévia.
4. **Publicar a suspensão**. Cronometrar do Centro até aqui: menos de 3 minutos.
5. Rodar `manage.py despachar_avisos` e conferir, no terminal **do comando**, os dois textos: o do
   rascunho e o da inscrição enviada, sem o motivo.
6. Sem sessão, a 375 px, na página da seleção: "Inscrições suspensas desde …", a marca "Suspensa", sem
   "Faltam N dias"; o Cronograma com o período "Suspenso desde …" e os Eventos seguintes "a confirmar";
   "Edital e documentos" com a suspensão nº 1 e o PDF.
7. Como a candidata do rascunho: o rascunho em leitura, a frase da suspensão, sem gravar, anexar nem
   enviar; o Requerimento sem "As inscrições terminaram". Tentar abrir um rascunho novo: recusado.
8. Como a da inscrição enviada: a frase da suspensão e a ação de cancelar da `190`.

## Cenário 2 — retomar antes do término (US2)

1. Na gestão: **Retomar as inscrições**. Conferir o término que volta e o alcance (só rascunhos).
2. Prévia, publicar. Cronometrar: menos de 2 minutos.
3. Na página: a frase de hoje, "Faltam N dias" de volta, os dois documentos em "Edital e documentos".
4. Como a candidata: continuar o mesmo rascunho e enviar.
5. Abrir o Kit e o relatório do Edital: nenhum "Prazo prorrogado".
6. Suspender de novo: a suspensão nº 2 nasce, e o histórico na página do Edital mostra o par nº 1 e a nº 2.

## Cenário 3 — o término passa durante a suspensão (US4, `QE-2`)

Num Edital do `seed_demo` com término próximo (ou com `--dias-atras`, quando o comando oferecer):

1. Suspender e deixar o término publicado passar.
2. A página diz "Inscrições suspensas em … e encerradas no término publicado, …, sem retomada."
3. **Retomar**: a página não oferece o formulário, e mostra a frase que manda retificar o término.
4. Elaborar, homologar e publicar uma Retificação que estende o término (três pessoas). A página volta a
   "suspensas", e não a "abertas".
5. Retomar: o documento cita a Retificação, e o recebimento volta até o término novo.

## Cenário 4 — suspender antes da abertura (`QE-3`)

Num Edital publicado com período por abrir: suspender; a página diz "suspensas antes da abertura, prevista
para …"; passada a data de início, nada abre; retomar depois dela, e o recebimento abre na hora.

## Cenário 5 — a comissão e o Gestor durante a suspensão (US6)

1. Como a presidência: distribuir e congelar a relação do sorteio. As duas recusam com a frase da
   suspensão e o que fazer.
2. Como o Gestor: encerrar o Edital é recusado (`PERIODO_SUSPENSO`); cancelar é aceito, e "Retomar" some.

## Cenário 6 — permissões e chave (SC-3407)

1. Como `ana.elaboradora`, `carla.publicadora` e a presidência: nenhuma ação de suspender; a rota responde
   403 dentro do escopo e 404 fora dele.
2. Com `SUSPENSAO_DAS_INSCRICOES=false` e uma suspensão aberta: as ações somem e as rotas da gestão
   respondem 404, mas a página pública continua "suspensas" e o envio continua recusado (FR-9693).

## Cenário 7 — o comunicado aponta para a suspensão (US7)

Abrir a elaboração de comunicado como o Gestor que elabora (link para a suspensão) e como quem só elabora
(texto, sem link).

## Auditoria de UI

Depois da implementação, o mesmo roteiro no navegador do app, a 1280 e a 375 px, com o resultado em
`auditoria-de-ui.md`, como na `192`.

## Testes automatizados

```bash
cd backend && make lint check
```

```bash
cd backend && make test-pg DB_NAME=ps_194 PYTEST_ADDOPTS="tests/unit/inscricoes tests/integration/suspensao tests/interface/test_suspensao_gestao.py tests/portal/test_suspensao_publica.py tests/test_vocabulario_da_suspensao.py tests/test_vocabulario_do_comunicado.py tests/test_citacoes_de_requisito.py"
```

```bash
cd backend && PDFA_EXEMPLARES=$HOME/pdfa-194 uv run python -m pytest tests/pdfa -q
```

A conformidade do veraPDF é conferida no job `pdfa` do CI. A suíte inteira, uma vez no fim e sozinha no
cluster: `make test-pg DB_NAME=ps_194`. A régua do período muda de assinatura (T-003): espere falhas em
bloco em qualquer arquivo que a chame, até o chamador passar a suspensão.

## Dados de demonstração

Nenhuma suspensão no `seed_demo`. A jornada é a demonstração, e uma suspensão semeada esconderia o
"Suspender as inscrições" do cenário 1.
