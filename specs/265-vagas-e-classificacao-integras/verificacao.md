# Verificação da 265

Feita em 31/12/2026, contra a `main` em `73be408d3`.

## Os defeitos, gravados

Edital fictício de 120 inscrições, quatro listas e 40 vagas, pela tela, com o mesmo roteiro nos dois códigos.

| Momento | Antes | Depois |
|---|---|---|
| Listas classificadas; definir as vagas em lote | 4 a praticar; 20 vagas reservadas passam à ampla | 1 a praticar, a ampla; 3 impedidas, com a razão |
| Lista PCD com 2 inscrições à espera da prova | gravada sem ninguém | recusada, com a Etapa que falta |
| Empate na última vaga, com as listas já apuradas | o Centro perde "O que fazer agora"; a reservada responde erro interno | o Centro continua, com o empate como impedimento |

## Testes

`tests/integration/ocupacao/test_atos_antes_da_hora.py`: 18 casos. No código anterior, 13 falham, e passam os 5 que guardam os fluxos preservados: a vaga ocupada, o Edital sem Etapa seguinte, a reversão que não é pelo saldo, a lista de eliminados e a classificação parcial.

**Testes que fixavam o comportamento antigo**, e mudaram com a regra:

- `test_espera_pela_verificacao.py`: dois casos em que a vaga cedia com gente à espera da Etapa seguinte.
- `test_reversao.py` e `test_ocupacao.py`: o certame de sorteio cedia a vaga sem corte e com cotista classificado. Passou a ter corte, e o cotista ocupa pela ampla.
- `test_previa_por_recorte_equivale_ao_oficial.py`: esperava a recusa "crua" do empate.

## Registros anteriores

Os bancos desta máquina são todos fictícios. O comando foi conferido sobre os registros gravados na reprodução, e lista os quatro. **A homologação não foi consultada**: não há acesso a ela daqui.
