# Quickstart — Validade do processo seletivo

O roteiro que demonstra a feature pela interface (Princípio VI). Tudo o que é ato acontece em tela;
o shell só prepara o banco e o relógio.

## Preparação

```bash
cd backend
make preparar DB_NAME=ps_187
make test-pg DB_NAME=ps_187 PYTEST_ADDOPTS="tests -k validade"
```

Para a demonstração manual:

- banco próprio e seletor de identidade ligado (`INTERFACE_SELETOR_IDENTIDADE=true`);
- um Edital publicado com resultado definitivo, montado pelo helper dos testes (`levar_a_publicacao`)
  ou pelo cenário de treinamento que já tem resultado.

O relógio da demonstração é o "Demo com relógio fixo" do projeto, para levar a data depois do término.

## Roteiro

1. **Compor** (elaboração): etapa Conteúdo, seção "Prazo de validade". Escolher "Contada da publicação
   da homologação do resultado final", 2 anos, "Uma única vez". Gravar e conferir a prévia ao lado.
   Escrever no complemento "validade de 6 meses" e ver a advertência da Revisão.
2. **Publicar**: o PDF traz a cláusula no início da seção, idêntica à prévia. O portal mostra
   *"Validade: 2 anos a partir da publicação do resultado final"*.
3. **Publicar o resultado definitivo de um recorte**: o Centro passa a "Registre o início da
   validade". Tentar convocar nesse recorte dá a recusa com o caminho. Num recorte sem definitiva, a
   convocação segue.
4. **Registrar o início**: aceitar a sugestão e conferir o término de 2 anos no Centro e no portal.
5. **Prorrogar**: conferir a tela de conferência, confirmar, ver o documento no portal e o término
   novo. Tentar de novo dá `prorrogacao_esgotada`.
6. **Expirar**: com o relógio depois do término, convocar e acrescentar vaga são recusados. A
   convocada anterior envia documento, e a comissão o confere.
7. **Encerrar**: encerrar o Edital com a validade vigente e ver as duas informações na página e no
   portal. Pedir para encerrar o Processo e ver o término na confirmação.

## Resultado esperado

O que os SC-3100 a SC-3108 descrevem. A suíte de `tests -k validade` passa contra PostgreSQL, e a
suíte inteira continua verde.
