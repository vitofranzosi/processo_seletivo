# Modelo de dados: Recuperação de acesso (237)

Uma tabela nova e duas colunas. Três migrations, só de acréscimo; a terceira, `apoio/0002`, só nomeia mais um tipo de mensagem.

## `RecuperacaoDeAcesso` (`identidade/0010`)

| Campo | O que é |
|---|---|
| `id` | UUID |
| `conta` | a `CandidateIdentity`, protegida contra exclusão |
| `institution_scope` | a unidade que atendeu |
| `email_canonico`, `email_como_informado` | o e-mail novo |
| `prova` | `PRESENCIAL` ou `REQUERIMENTO_ASSINADO` |
| `recebido_em` | quando a pessoa pediu, informado por quem registra |
| `motivo` | texto obrigatório |
| `arquivo`, `tamanho`, `content_hash` | o requerimento assinado (`identidade/0011`, da `240`); vazios na prova presencial |
| `pedido_por`, `pedido_em` | quem registrou |
| `aprovado_por`, `aprovado_em` | vazios até a aprovação |
| `encerrado_por`, `encerrado_em`, `motivo_do_encerramento` | vazios se não foi encerrada |
| `efetivado_em` | vazio até a titular entrar |

**Restrições no banco**

- uma em aberto por `conta`, e uma por `email_canonico` (em aberto: sem `encerrado_em` e sem `efetivado_em`);
- `aprovado_por` diferente de `pedido_por`;
- `efetivado_em` exige `aprovado_em`, e não convive com `encerrado_em`;
- `encerrado_em` exige motivo.

**Situação**, derivada dos instantes, e não gravada:

```text
à espera ──aprovar──▶ aprovada ──entrar──▶ efetivada
   │                     │
   └──────encerrar───────┴──▶ encerrada
```

A aprovada vence cinco dias depois de `aprovado_em`: deixa de abrir a conta, sem rotina que a mude. Um pedido novo encerra a vencida, da mesma conta ou do mesmo e-mail, com o motivo "Aprovação vencida".

**Não é append-only**, e não entra na contagem das tabelas protegidas. A prova dos atos é a trilha.

## `CandidateIdentity.sessoes_desde` (`identidade/0010`)

Instante, nulo por padrão. Sessão do portal cuja prova de e-mail é anterior a ele não vale, e prova anterior a ele não acrescenta e-mail.

## `TentativaDeEnvio.endereco_usado` (`avisos/0013`)

Texto, vazio por padrão. Preenchido no início da tentativa, quando o endereço confirmado já não é da conta. A tabela continua append-only: o campo nasce com a linha.

## Trilha

| Operação | Autor | Escopo | No detalhe |
|---|---|---|---|
| `RECUPERACAO_PEDIR` | quem registrou | a unidade | prova |
| `RECUPERACAO_APROVAR` | quem aprovou | a unidade | — |
| `RECUPERACAO_ENCERRAR` | quem encerrou | a unidade | — |
| `RECUPERAR_ACESSO` | a titular | vazio, como os outros atos da conta | o identificador da recuperação |

O motivo vai no campo próprio da trilha. Nenhum evento traz e-mail, CPF ou telefone.

## Concorrência

Todo ato trava primeiro a linha da conta e depois as credenciais e a recuperação, na mesma ordem. `remover`, `adicionar` e `tornar_principal` passam a fazê-lo também: hoje travam só as credenciais, e a ordem inversa daria impasse. Na efetivação com conta vazia, trava-se a conta que fica e depois a vazia. A efetivação relê a situação já com a trava. A unicidade do e-mail entre contas continua sendo a do banco.
