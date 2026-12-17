# Quickstart: CPF coincidente em todo Edital, sem configuração

## Testes da entrega

Contra o PostgreSQL do compose, num banco próprio (`DB_NAME=ps_193`):

```bash
docker compose exec app sh -c 'cd /app/backend && TEST_DB_ENGINE=postgresql DB_NAME=ps_193 \
  DB_RUNTIME_USER=$POSTGRES_USER DB_RUNTIME_PASSWORD=$POSTGRES_PASSWORD \
  python -m pytest -n 4 --dist worksteal tests/unit/coincidencias tests/integration/coincidencias \
  tests/contract/test_participacao_efetiva.py tests/interface/coincidencias tests/portal'
```

A suíte inteira fica para o CI.

## Jornada demonstrável

1. Na gestão, crie um Edital e componha a Inscrição: não há seção "CPF coincidente", e o
   Cronograma não pede Evento de evidência nem de revisão. Publique.
2. No portal, inscreva-se com um e-mail e um CPF; com outro e-mail, inscreva-se com o mesmo CPF.
3. Na área do segundo candidato, "Confirme sua identidade" mostra o prazo igual ao fim das
   inscrições. Envie um PDF.
4. Na gestão, "Minhas atividades" mostra "Analisar 1 caso de CPF coincidente". Tente distribuir a
   Etapa: a recusa diz que o período de inscrições não terminou.
5. Encerre o período (ou avance o relógio de demonstração). A área do primeiro candidato diz que o
   prazo de envio terminou, sem botão de envio. A recusa da Etapa passa a falar do caso pendente.
6. Decida o caso. A Etapa passa a ser aceita na hora.
7. Registre um pedido de revisão no caso: a Etapa volta a ser recusada até a decisão sucessora.

## Atualização da homologação

Depois do `--update` do servidor, uma vez:

```bash
docker compose exec app python manage.py abrir_casos_de_cpf_coincidente --banco <banco> --dry-run
docker compose exec app python manage.py abrir_casos_de_cpf_coincidente --banco <banco>
```

O caso já decidido do Edital 101/2026 deixa de travar as Etapas sem comando nenhum (SC-3305).
