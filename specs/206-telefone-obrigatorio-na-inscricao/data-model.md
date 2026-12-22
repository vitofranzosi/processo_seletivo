# Modelo de dados: Telefone obrigatório no envio da inscrição

**Nenhuma coluna, nenhuma tabela, nenhuma migration.**

## `Inscricao.telefone` (existente, desde a `009`)

| Aspecto | Antes | Depois |
|---|---|---|
| Tipo | texto, até 30 caracteres, vazio permitido | o mesmo |
| No rascunho | vazio ou válido | vazio ou válido (FR-11002) |
| No envio | qualquer valor | **válido e não vazio**, ou o envio é recusado (FR-11000) |
| Na enviada | imutável | imutável; as de antes continuam como estão (FR-11015) |
| Ao nascer | vazio | o da inscrição mais recente da mesma identidade, ou vazio (FR-11011) |
| Forma guardada | `(27) 99999-0000` ou `(27) 3333-4444` | a mesma (FR-11009) |

## O que é um telefone válido

| Regra | Requisito |
|---|---|
| Dez ou onze dígitos, contado o DDD | FR-11006 |
| DDD entre os códigos de área do Brasil | FR-11006 |
| Com onze dígitos, o primeiro depois do DDD é 9 | FR-11006 |
| Os dígitos depois do DDD não são todos iguais | FR-11007 |
| Fixo é aceito | FR-11010 |
| Número de fora do Brasil não é aceito | FR-11006, *D-005* |
| O brasileiro escrito com `+55` é aceito, e guardado sem o código do país | FR-11006, FR-11009 |

## De onde vem o ponto de partida

1. **Ao criar o rascunho**: a inscrição enviada ou cancelada mais recente da mesma identidade
   (`identity_subject`) que tenha telefone válido. Mais recente pelo instante do envio.
2. **Na tela, com o rascunho sem telefone**: o celular do Requerimento enviado da própria inscrição,
   se for válido pela regra acima; senão, o item 1.

O item 2 não grava nada: o valor vai ao campo, e é a pessoa que o confirma ao seguir.

## `RequerimentoDeMatricula.telefone_celular` (existente, da `029`)

Não muda. Continua nascendo do telefone da inscrição (FR-379 da `029`), que agora o rascunho já traz.

## O que o banco não garante

Que toda enviada tenha telefone. As de antes não têm, e o banco não distingue antes de depois. A
garantia é do comando, e a prova é da suíte (SC-4800).
