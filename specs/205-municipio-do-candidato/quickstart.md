# Quickstart: conferir a 205

## Preparar

Banco próprio da worktree e `seed_demo`, como no [README](../../README.md). Ligue
`INTERFACE_SELETOR_IDENTIDADE=true`. O código de acesso do portal sai no terminal do servidor.

## Percursos

1. **Padrão.** Abra a etapa Inscrição de um Edital novo. A resposta é "Não". Publique: o PDF não menciona o
   assunto, e "Sua inscrição" é igual à de antes (SC-4702).
2. **Coleta.** Num Edital com "Sim", inscreva-se com `ES` e `serra`. A revisão mostra "Serra/ES". Tente "Vila
   Vela": a recusa nomeia o estado e mantém o digitado.
3. **As outras respostas.** "Moro fora do Brasil" e "Prefiro não informar" seguem sem município. Sem resposta, o
   envio é recusado.
4. **Sem script.** Desligue o JavaScript e repita o passo 2.
5. **Uma pergunta só (SC-4701).**
   - inscrição e depois requerimento na convocação: município preenchido;
   - Edital com o Requerimento na inscrição: a pergunta não aparece em "Sua inscrição";
   - requerimento anterior em Vitória e inscrição em Serra: requerimento novo com Serra e rua em branco;
   - segunda inscrição, no mesmo Edital e em outro: resposta preenchida.
6. **Leitura.** Com três Perfis e municípios acima e abaixo de 5, confira o total, o filtro, a soma de cada
   recorte e o PDF.
7. **Cópia.** Reaproveite um Edital com "Sim", um com "Não" e um anterior à feature.
8. **375 px.** Meça a página da inscrição antes e depois: no máximo 400 px a mais (SC-4706).

## Suíte

```bash
cd backend && make lint check
```

```bash
cd backend && make test-pg DB_NAME=ps_205
```

## Fora do GPS, antes do primeiro Edital real com "Sim"

- [ ] O encarregado de dados confirma a finalidade, a base legal (sugerida: LGPD, art. 7º, III e IV) e a regra de
  privacidade da D-006.
- [ ] Teste com ao menos 5 pessoas do público (SC-4707).
