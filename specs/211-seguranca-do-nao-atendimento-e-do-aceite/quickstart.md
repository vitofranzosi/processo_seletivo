# Quickstart: Segurança do não atendimento e do aceite

Roteiro de validação, para depois da implementação. Banco próprio, nunca o de desenvolvimento.

## 1. A suíte da feature

```bash
cd backend && PYTEST_ADDOPTS="tests/integration/convocacao tests/unit/convocacao tests/unit/interface" make test-pg DB_NAME=ps_211
```

## 2. O cenário dos 100

Reproduzir a carga da auditoria num banco descartável: 100 convocados, cinco documentos e o Requerimento
na convocação; 99 vencidas e uma não comunicada. Conferir:

1. a seção do não atendimento lista 15 e diz que 84 ficam de fora, e o aviso das entregas fora do GPS vem antes do botão;
2. "Minhas atividades" põe a conferência primeiro, e as contagens das vencidas somam 99;
3. o gesto registra 15 desfechos e uma apuração seguinte;
4. as 84 continuam em aberto e ocupando.

## 3. O aceite

Numa pessoa com documentos conformes e requerimento em rascunho: o aceite não está no seletor, a nota diz
por quê, e o endereço do comando recusa. Corrigir a convocação, enviar o requerimento pelo portal, aceitar
e gerar a planilha de matrícula.

## 4. O rascunho

No portal, anexar tudo, ler a tela em 375 px e em 1280 px, adiantar o relógio para depois do fim das
inscrições e ler de novo.

## 5. O inventário

```bash
uv run python manage.py inventariar_desfechos_sem_lastro
```

Rodar em homologação depois da entrega, e **outra vez antes de abrir produção**. Resultado diferente de
zero volta ao usuário: é a Q-1 da spec, e o caminho B da D-007.
