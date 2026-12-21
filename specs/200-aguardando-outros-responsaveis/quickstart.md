# Quickstart: O que eu conduzo e está com outra pessoa

Validação pela interface, nos cenários de treinamento. Os testes automatizados cobrem o mesmo
percurso (`backend/tests/integration/treinamento/test_aguardando_outros_nos_cenarios.py`).

## Preparação

```bash
cd backend
make preparar DB_NAME=ps_200
CENARIOS_DE_TREINAMENTO=true uv run python manage.py carregar_cenarios_de_treinamento C04 C08 --banco ps_200
```

O runserver com `INTERFACE_SELETOR_IDENTIDADE=true` e o mesmo `DB_NAME`. Entre na gestão como
`treino.presidencia`, sem papel da unidade.

## C08 — o recurso com quem julga (US1, US2)

1. Abra **Minhas atividades**. No fim da página, "Aguardando outros responsáveis" tem **"Decidir 1
   recurso"**, do Edital do C08, "com quem julga recursos" e "! nenhum vínculo de Julgador de recursos
   registrado na unidade" — o seletor declara o papel na sessão, e não grava vínculo.
2. A linha não tem botão; "Ver no Centro" abre o Centro do Edital com o bloco "Quem faz o quê"
   aberto pelo servidor (`?quem=1`), na frente Resultado e recursos.
3. Entre como `treino.julgamento` com o papel **Julgador**: o recurso está em "Requerem sua ação", e
   a página não tem o grupo.

## C04 (SIM04) — o resultado com quem publica (US1)

1. Como a presidência, no Centro do Edital do C04, emita a ordem das listas.
2. Em Minhas atividades, o grupo tem **"Publicar o resultado"**, com o lugar e "com quem publica
   resultado".
3. Entre como a presidência **com** o papel Publicador: "Publicar o resultado" está só em "Requerem sua
   ação" (US3).

## O que conferir em todos

- Nenhuma ocorrência de "Vencida", "atrasad", "seu prazo", "parado" no grupo (SC-4106).
- A 375 px e a 1024 px, sem rolagem horizontal (UX-2002).

## O custo

| Medida (21/12) | Valor |
|---|---|
| Consultas de uma leitura do resolvedor | **5** no sorteio e na pontuação (teto `TETO_DO_RESOLVEDOR` = 6, o declarado pela `161`) |
| Leituras do resolvedor com 1 e com 30 Editais conduzidos | 1 e 1 (os 29 a mais não têm linha) |
| Com 30 Editais **com** linha, em dois Processos | 5, 4, e 3 em cada um dos outros 28 (a memória da requisição) |
| Consultas da página com 1 e com 10 pessoas no papel | as mesmas |
| O termo da derivação por Edital presidido, sem o resolvedor | 24 no sorteio, 33 na pontuação, 128 na convocação (tetos 24, 33 e 141): os da `196`, sem mudança |
| Leituras do resolvedor por página | uma por Edital conduzido com linha no grupo |
| Quem não conduz | o mesmo de antes (os testes da `196`) |
