# Decisão: o nome em maiúsculas nas publicações, menos na relação do sorteio

**Data**: 22/12/2026 · **Quem decidiu**: o usuário, sobre parecer do mesmo dia

Um gestor de processos seletivos relatou que os nomes saíam nos PDFs das listas públicas como cada
pessoa os digitou na inscrição: "Maria da Silva" ao lado de "joão de souza".

## O que foi decidido

1. **O nome sai em letras maiúsculas** em quatro publicações, com a acentuação preservada e um espaço
   só entre as palavras: a das inscrições (`148`), o resultado (`017`), os convocados (`149`) e a
   agenda da Etapa (`167`).
2. **É padrão do GPS, e não opção do Edital.** Não há configuração.
3. **A relação de habilitados do sorteio (`021`) fica como está.** A razão está adiante.
4. **Nada publicado antes muda**, na página nem no PDF.

O nome cadastrado e o da inscrição não mudam. A ordem também não: ela já ignorava caixa e acento.

## Como

`nome_na_publicacao`, em `shared/texto.py`, é a única função. Quem a chama é a **composição do
conteúdo** de cada ato, e não a página nem o PDF. O conteúdo é gravado com o resumo no ato de publicar,
e a prévia, a página e o PDF o leem: os três dizem o mesmo, e o ato anterior continua dizendo o que
disse. É o caminho do rótulo "Nome", de 13/11 (`divulgacao/domain/vocabulario_dos_atos.py`).

**A agenda tem um cuidado a mais.** A página dela mostra os horários vigentes de todos os atos, e lê o
nome da inscrição. O conteúdo passou à versão 2, e a página segue a versão da **publicação**: a agenda
de antes continua com a grafia dela, mesmo depois de uma remarcação. O documento da remarcação é ato
novo, e sai em maiúsculas.

## Por que a relação do sorteio fica de fora

O resumo SHA-256 da relação cobre número, nome e protocolo, **como a página os mostra**, para que
qualquer pessoa o recalcule sem pedir nada à instituição (FR-006 e R-015 da `021`). Esse resumo entra
na chave de cada participante.

- **Em maiúsculas só na página**, a conta de quem confere não fecharia, e a grafia original não se
  recupera a partir das maiúsculas.
- **Em maiúsculas também no resumo**, as relações já publicadas deixariam de conferir. Evitar isso
  pediria uma coluna que dissesse a grafia de cada relação, numa tabela append-only.

O custo não se paga por uma questão de aparência. O resultado que nasce do sorteio é publicação da
`017`, e sai em maiúsculas; a pessoa se reconhece nas duas pelo protocolo.

`tests/portal/test_nome_nas_publicacoes.py` recalcula o resumo a partir das células da página, e falha
se alguém puser a relação em maiúsculas.

## O que não entra

- **O resultado da Etapa** (`185`), que publica só o protocolo.
- **O comprovante, os e-mails, a área do candidato e as telas de trabalho da gestão**, que não são
  listas públicas.
- **O nome social.** O GPS ainda não o registra (DEC-11 da auditoria de 15/10). Quando registrar, ele
  passa pela mesma função.
