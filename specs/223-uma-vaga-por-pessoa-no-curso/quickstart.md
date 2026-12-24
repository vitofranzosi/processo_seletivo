# Quickstart: Uma vaga por pessoa no curso (223)

```bash
cd backend
PYTEST_ADDOPTS="tests/integration/convocacao/test_uma_vaga_por_pessoa.py tests/interface/test_uma_vaga_por_pessoa_na_tela.py" make test-pg PYTEST_WORKERS=0
```

À mão, num curso com ampla e reserva:

1. Registre o aceite da titular da reserva, e abra uma vaga na ampla com a desistência de quem a ocupava.
2. Abra a convocação da ampla: a cotista aparece na fila com "com aceite pela lista …", e não está no seletor.
3. Escolha a pessoa seguinte sem marcar a precedência: a recusa nomeia a cotista.
4. Marque "Convocar à frente de quem ainda não foi chamado" e confirme: a convocação é registrada.
