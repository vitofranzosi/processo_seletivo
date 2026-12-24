# Quickstart: O quadro do atendimento à convocação (216)

Roteiro de validação, para depois da implementação. Banco próprio, nunca o de desenvolvimento.

## Preparação

- O cenário dos 100 da `211`: 100 convocados, cinco documentos e o Requerimento, com o relógio um dia depois do vencimento. O
  roteiro de carga está no quickstart da `211`.
- Uma variação com documento de modalidade, um facultativo e um sob condição; e outra com os 11 documentos do modelo "chamada
  pública por sorteio".
- Pessoas: presidência, membro alocado à conferência do Perfil e auditoria.

```bash
cd backend && make test-pg DB_NAME=ps_216 PYTEST_ADDOPTS="tests/unit/convocacao tests/unit/interface tests/interface tests/integration/convocacao"
```

## PR 1 — a pessoa e os caminhos

1. Em "Minhas atividades", acionar cada providência da convocação. A relação mostra o número anunciado; a de uma pessoa abre a
   página dela.
2. Da relação *a conferir*, abrir a terceira pessoa; conferir; seguir para a próxima; voltar. Filtro, ordem e página ficam.
3. Registrar aceite, indeferimento, desistência, atestado e correção na página da pessoa. O resultado aparece nela, e a próxima é
   a certa também na ordem por documentos.
4. Abrir o endereço de uma convocação já corrigida: cai na vigente.
5. Repetir como membro alocado e como auditoria. Nenhum link leva a recusa.

## PR 2 — o quadro

1. Os grupos dizem 84, 15, 0, 1 e 0, e somam 100.
2. Acionar *"15 sem enviar"* no histórico escolar; comparar três pessoas com a página dos documentos delas.
3. Na variação, conferir os sinais de facultativo, sob condição, não exigido, aproveitado e não se aplica.
4. Com 11 documentos, a relação passa a dizer o que falta, e a página não rola de lado.
5. Medir a 1280, 768, 375 e 320 px. Percorrer com teclado, leitor de tela e zoom de 200%.
6. Depois do lote, ler a razão da vaga na convocação, na ocupação e no Centro: a mesma, sem nomes.

## PR 3 — a conferência do lote

1. Abrir com 15 e com 100 pessoas; rolar até o fim; o botão continua à vista a 1440 × 900 e a 1280 × 800.
2. Acrescentar uma frase, atualizar o texto e confirmar. Quinze desfechos, uma apuração seguinte.
3. Repetir a confirmação: o mesmo resultado, sem desfecho novo.
4. Com a conferência aberta, uma pessoa envia um documento: a confirmação é recusada, e a lista nova aparece.
5. Encerrar o Processo e abrir a conferência: recusa, sem botão.
6. Conferir que a sessão não guarda nome nenhum.

## Medidas

As da SC-5902 à SC-5904, SC-5907 e SC-5911, pelo mesmo roteiro da auditoria, registradas em `verificacao.md`. A SC-5909 e a
SC-5910 são com pessoas.
