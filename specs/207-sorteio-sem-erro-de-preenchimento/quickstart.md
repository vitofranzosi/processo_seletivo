# Quickstart: verificar a configuração do sorteio

Preparação: banco de demonstração com `seed_demo` e um Edital nascido do modelo "Ingresso em curso por sorteio, sem
reserva de vagas", inscrições de 11/01/2027 a 27/01/2027. Entrar como Elaborador.

1. **As duas datas** (US1). Na Classificação, escolher o Evento "Realização do sorteio das vagas". A linha diz o dia da
   semana, a data e o Evento. Informar 30/01/2027 às 19h sem desfazer a escolha: a linha diz que vale a informada e que o
   Evento não está sendo usado. Salvar e reabrir: a data é a que a linha dizia.
2. **Os estados** (US2). Sem extração, o bloco diz "falta a extração", e a coluna Ordem repete. Com 27/01/2027, "extração
   cedo demais". A coluna Situação não muda por causa disso.
3. **O texto** (US3). Comparar "Como sairá no Edital" com a prévia do documento, com os mesmos valores.
4. **As mensagens** (US4). Provocar as recusas: sem algoritmo; só a Etapa que habilita, num marco; concurso com texto.
5. **Os nomes** (US5). Percorrer composição, Revisão, Retificação, tela do sorteio e "O que mudou".
6. **A janela** (US6). Extração em 28/01/2027: um minuto, com as horas. Em 30/01/2027: até o fim de 29/01.
7. **Forma**. 375 px e 1280 px; teclado; somente leitura, com outro papel; sem script.

Suíte: `cd backend && make lint check test-pg DB_NAME=ps_207`.
