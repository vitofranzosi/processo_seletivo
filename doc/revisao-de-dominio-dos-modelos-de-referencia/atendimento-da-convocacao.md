# Revisão de domínio — onde se publica a convocação e como a pessoa a atende

> **Status: proposta pelo agente em 23/12/2026, à espera da aprovação do usuário.** A aprovação é o merge do PR que traz os modelos da
> spec [`217`](../../specs/217-comunicacao-e-atendimento-da-convocacao/spec.md). Sem ele, estas versões não chegam ao catálogo.

As outras respostas de cada modelo são as dos registros de 21 e 22/12/2026, e não foram reabertas. A versão anterior de cada um fica, no
disco e no registro. Os Editais que saíram dela não mudam.

**Por que há versão nova.** O Edital que convoca passou a dizer onde a convocação é publicada e como a pessoa atende. Sem essas duas
respostas ele não publica, e nenhuma versão anterior as tinha.

**O que os seis têm em comum:** a convocação sai **na página do processo seletivo, no GPS**, como os textos já dizem.

| | Modelo | Versão | Como a pessoa atende | Prévia |
|---|---|---|---|---|
| **AT-1** | Chamada pública por sorteio | 2 | Pessoalmente | [PDF](previas/previa-chamada-publica-por-sorteio-v2.pdf) |
| **AT-2** | Ingresso por títulos, com reserva | 2 | Nada a fazer | [PDF](previas/previa-ingresso-por-titulos-com-reserva-v2.pdf) |
| **AT-3** | Ingresso por sorteio, sem reserva | 2 | Nada a fazer | [PDF](previas/previa-ingresso-por-sorteio-sem-reserva-v2.pdf) |
| **AT-4** | Ingresso por sorteio, com reserva | 2 | Nada a fazer | [PDF](previas/previa-ingresso-por-sorteio-com-reserva-v2.pdf) |
| **AT-5** | Cadastro de reserva por títulos | 2 | A comissão diz em cada convocação | [PDF](previas/previa-cadastro-de-reserva-por-titulos-com-reserva-de-vagas-v2.pdf) |
| **AT-6** | Bolsista por carta e entrevista | 3 | A comissão diz em cada convocação | [PDF](previas/previa-bolsista-por-carta-e-entrevista-v3.pdf) |

## O que conferir em cada um

### AT-1 — Chamada pública por sorteio

- **A cláusula:** *"deverão comparecer pessoalmente ao local indicado no Cronograma"*. O Evento apontado é *Período para entrega de
  documentos*, que já traz o endereço da Secretaria Acadêmica.
- **Saem da lista** o Requerimento de matrícula e o Termo de Consentimento. O edital diz que os dois são *"fornecidos no ato da matrícula
  presencial"*: a pessoa não os tem para levar. A seção da matrícula ganha uma frase que diz isso.

### AT-2 — Ingresso por títulos, com reserva

- A matrícula usa os documentos da inscrição. Nada mais mudou.

### AT-3 e AT-4 — Ingresso por sorteio, sem e com reserva

- A matrícula usa os documentos da inscrição, *"não sendo necessário o comparecimento"*.
- **O prazo da regularização muda no texto.** O edital conta 2 dias úteis *"da data do recebimento do e-mail"*, que ninguém sabe qual é.
  A redação proposta conta **da publicação**, e o e-mail reforça sem alterar o prazo.
- **Só no AT-4, sai da convocação** o comprovante do término da graduação. O prazo dele é de 30 dias depois do início do curso, e não o da
  convocação. A seção da inscrição já o exige.

### AT-5 — Cadastro de reserva por títulos

- A Ficha de Cadastramento/Termo de Compromisso é *"disponibilizada no momento da convocação"*: só a comissão sabe por onde.
- **O certificado da formação de mediadores passa a ter lugar na inscrição**, como opcional. Quem o enviou não o recebe como pendência na
  convocação; quem não enviou vê o pedido, sem *"se for o seu caso"*.

### AT-6 — Bolsista por carta e entrevista

- *"O bolsista receberá as orientações para envio de documentação"*: quem convoca passa a ser obrigado a dizê-las.

## Se a resposta for outra

- **AT-1, sem entrega pessoal:** a resposta é *Pelo GPS*, e o texto da matrícula precisa deixar de mandar comparecer.
- **AT-4, com o comprovante na convocação:** a resposta passa a *Pelo GPS*, com o documento condicional.
- **AT-3 e AT-4, com o prazo contado do e-mail:** o GPS não acompanha esse prazo; a data final continua sendo a que a comissão informa.

## Evidência

- As mudanças de cada arquivo estão em [`reescritas/`](reescritas/), com o motivo de cada uma, e foram aplicadas por
  `backend/scripts/versao_seguinte_do_modelo_de_referencia.py`, que preserva todo o resto.
- `tests/integration/editais/test_atendimento_nos_modelos_do_gps.py` confere a resposta, a página de cada modelo e que nada além do dito
  mudou. A verificação de todo modelo — aplicar, submeter e classificar — passou com os seis.
- [ ] **A aprovação do usuário**, no merge.
