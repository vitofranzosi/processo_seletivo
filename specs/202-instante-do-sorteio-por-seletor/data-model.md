# Data Model: O instante do sorteio por data e hora

Nenhuma entidade, tabela, coluna ou migration. O dado é o que já existe: `drawMethod/occurrenceAt` do
método comum do Edital e do método próprio de cada marco, no conteúdo do rascunho.

## O valor e as suas três formas

| Forma | Exemplo | Onde vive |
|---|---|---|
| Gravada | `2026-11-20T20:00:00-03:00` | conteúdo do Edital; inalterada por esta feature |
| No campo | `2026-11-20T20:00` | valor do `datetime-local`, no fuso institucional, ao minuto |
| Oculta | igual à gravada | `‹prefixo›-occurrenceAtGravado` (o prefixo é o do contrato: `edital-draw` ou `marco-‹i›-‹s›-draw`), só para a preservação da D-001 |

## Regras

- Vazio é "não declarado" (FR-10505); o método que espera a extração continua válido com os dois
  campos da extração vazios (FR-3716).
- O gravado continua exigindo legibilidade e fuso, na validação de domínio de sempre (FR-10510).
- Escolha do Evento e digitação: vale a digitação (FR-929), na gravação e na conferência (FR-10507).
