# Plano da 271

**Input**: [spec.md](spec.md). Nenhuma tabela, migration, chave, rota ou permissão.

| Parte | Onde |
|---|---|
| A conta sem quem cancelou e não refez | `jornada_de_inscricao/leitura.py`: `chegaram_vigentes`, `so_as_vigentes` e `por_perfil` |
| A escolha entre a seção inteira e a reduzida | `interface/jornada_de_inscricao.py`: `montar`, `_cartoes_do_pequeno` e `_por_vaga` |
| A frase do cancelamento | `interface/relatorio_do_edital.py::_frases`, na página e no PDF |

**Constituição:** o Princípio III é o assunto de [research.md](research.md).
