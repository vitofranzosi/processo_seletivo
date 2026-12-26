# Data model: A tela do setor da formalização (218)

**Nenhuma tabela, coluna ou migration.** Tudo abaixo é valor em memória, derivado do que já existe.

## A situação de uma pessoa

`situacao.ler(edital, definicao, perfis)` devolve um `Quadro`. Para cada pessoa **apta** no alcance, a primeira condição que vale
decide:

| # | Condição | Situação |
|---|---|---|
| 1 | tem documento disponível que não saiu em pacote que a incluiu | `a_exportar` |
| 2 | esteve em algum pacote | `ja_exportada` |
| 3 | as demais | `sem_documento` |

E, para cada pessoa **incluída em pacote** e que não está apta, no alcance: `deixou_de_ser_apta`.

## `Falta` — por que alguém já exportado voltou

| Campo | De onde vem |
|---|---|
| `documentos` | os nomes dos documentos disponíveis que não saíram |
| `na_definicao` | dos que faltam, os que a definição do último pacote dela não trazia |
| `definida_em` | o instante da primeira versão da definição que traz esses documentos depois do último pacote |

## `Saida` — quem deixou de ser apto

| Campo | De onde vem |
|---|---|
| `inscricao_id`, `protocolo`, `nome`, `perfil_id`, `perfil_nome` | a inscrição e a convocação vigente da chamada mais recente |
| `razao` | renúncia à espera; ou o rótulo do desfecho vigente; ou *nova convocação, ainda sem resultado* |
| `em` | o instante da renúncia, do desfecho ou da convocação |
| `pacote_em`, `pacote_por` | o último registro de exportação que a incluiu |
| `outros_pacotes` | quantos outros a incluíram |

`recente(agora)` é verdadeiro até 60 dias depois de `em` (FR-12242).

## O que as leituras existentes ganham

| Onde | O quê |
|---|---|
| `conjunto.Pessoa` | `convocada_em`: `criado_em` da raiz da chamada mais recente; `perfil_localidade` |
| `definir.Perfil` | `localidade`: `locality` da versão mais recente que traz o Perfil |
| `passagem.Passagem` | `a_exportar_por_perfil`; `disponibilizadas` pela situação 2 |

`conjunto.Pessoa.chamada` continua existindo: a relação do pacote a escreve, e ela é da `220`.
