# Plano: Confirmar vagas em lote (251)

Um PR, sem migration, sem tabela, sem papel e sem chave nova.

| Parte | Onde |
|---|---|
| A regra única | `convocacao/domain/atendimento.py`: `o_aceite_em_lote_alcanca` e `impedimento_do_lote`, puras, sobre a linha do recorte |
| O que a regra lê do recorte | `convocacao/application/selectors.py`: `leitura_do_recorte` anota outra lista, excesso de pessoas e vaga destinada |
| O comando e a prévia | `convocacao/application/confirmar_vagas.py`, com o `registrar` de `desfechar.py` |
| O quadro | `interface/quadro_da_convocacao.py`, `_prontas_para_confirmacao.html` |
| A página | `interface/views_confirmar_vagas.py`, `confirmar_vagas.html`, `confirmar-vagas.js` |

**A assinatura é por pessoa.** A do não atendimento em lote é do conjunto (D-004): qualquer chegada ou saída recusa tudo. Aqui a autoridade escolhe, e quem ficou pronto depois não pode derrubar a escolha dela. Cada caixa leva a convocação e o resumo do que a página mostrou; o comando compara os escolhidos, e só eles.

**A opção do prazo é do servidor.** As caixas de quem está no prazo têm outro nome de campo e só valem com a opção. Funciona sem script, e um formulário forjado cai na recusa do comando.

**Constituição.** Ação em lote com alcance explícito antes do ato, autoria preservada e consequência dita: Princípio IV. Nada se apaga; o erro se sucede, um a um.
