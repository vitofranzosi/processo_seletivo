# Quickstart: verificar a 215

Pré-requisitos: PostgreSQL local, `uv sync --extra dev --extra navegador` e o Chromium do Playwright.

## Automático

```bash
cd backend
TEST_DB_ENGINE=postgresql DB_NAME=ps_215 DB_USER=$USER DB_RUNTIME_USER=$USER \
  uv run pytest tests/interface/test_conferencia_da_convocacao_215.py \
  tests/integration/convocacao/test_lugar_da_publicacao.py \
  tests/navegador/test_jornada_da_conferencia_215.py
```

## À mão

Num Edital com um Perfil por publicação e duas vagas:

1. **Primeira convocação.** Abra a conferência de uma pessoa. Espera-se a pergunta de onde publicar, sem marca (US2.1).
   Confirme sem escolher: a recusa fica na página.
2. Marque o GPS, sem item, e confirme: a recusa vai ao campo (US2.2). Informe *item 7.2* e confirme.
3. **Depois do ato.** A resposta diz quem, em qual publicação e até quando, e leva ao aviso (US5).
4. **Segunda convocação**, de outra pessoa: o lugar e o item já vêm ditos. Confirme sem digitar nada (US2.4).
5. **Prazo.** Abra *Alterar* no prazo, ponha daqui a 40 minutos e atualize: aparece o aviso, e o botão continua (US4).
6. **Retificação.** Retifique o Edital e abra outra conferência: a pergunta volta, dizendo que o Edital mudou (US2.6).
7. **Titulares.** Confira o lote: nomes, quem fica de fora, e *"Convocar 2 pessoas e publicar"* (US3).
8. **Mensagem individual.** Num Perfil por mensagem, a página não pergunta o lugar (US1.4).
9. **Correção.** Corrija uma convocação: o lugar vem dito, e há um botão (US6).

**Com a equipe** (SC-5709): cinco pessoas, a tela 1 ou 4 aberta, as cinco perguntas, um minuto.
