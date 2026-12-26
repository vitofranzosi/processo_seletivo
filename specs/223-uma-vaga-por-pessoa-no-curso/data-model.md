# Data Model: Uma vaga por pessoa no curso (223)

Nenhuma tabela, coluna ou migration. A leitura é derivada das convocações e dos desfechos vigentes.

**`NoutraLista`** (em memória): a situação da inscrição por outra lista do mesmo Perfil.

| Campo | O que é |
|---|---|
| `lista` | o rótulo da lista, como a tela o mostra |
| `aceita` | verdadeiro com aceite ou regularização vigente; falso com a convocação em aberto |
| `desde` | o registro do aceite, ou da convocação |

Com mais de uma convocação noutras listas, vale a aceita; entre iguais, a mais recente.
