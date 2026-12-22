# Decisão: o nome em maiúsculas nas publicações

**Data**: 22/12/2026 · **Quem decidiu**: o usuário, sobre parecer do mesmo dia

Um gestor de processos seletivos relatou que os nomes saíam nos PDFs das listas públicas como cada
pessoa os digitou na inscrição: "Maria da Silva" ao lado de "joão de souza".

## O que foi decidido

1. **O nome sai em letras maiúsculas**, com a acentuação preservada e um espaço só entre as palavras,
   nas publicações das inscrições (`148`), do resultado (`017`), dos convocados (`149`), da agenda da
   Etapa (`167`) e na relação de habilitados do sorteio (`021`).
2. **É padrão do GPS, e não opção do Edital.** Não há configuração.
3. **Nada publicado antes muda** nas quatro primeiras, na página nem no PDF. A relação do sorteio é o
   caso à parte, tratado adiante.

O nome cadastrado e o da inscrição não mudam. A ordem também não: ela já ignorava caixa e acento, e a
da relação do sorteio é por protocolo.

## Como

`nome_na_publicacao`, em `shared/texto.py`, é a única função. Quem a chama é a **composição do
conteúdo** de cada ato, e não a página nem o PDF. O conteúdo é gravado com o resumo no ato de publicar,
e a prévia, a página e o PDF o leem: os três dizem o mesmo, e o ato anterior continua dizendo o que
disse. É o caminho do rótulo "Nome", de 13/11 (`divulgacao/domain/vocabulario_dos_atos.py`).

**A agenda tem um cuidado a mais.** A página dela mostra os horários vigentes de todos os atos, e lê o
nome da inscrição. O conteúdo passou à versão 2, e a página segue a versão da **publicação**: a agenda
de antes continua com a grafia dela, mesmo depois de uma remarcação. O documento da remarcação é ato
novo, e sai em maiúsculas.

## A relação do sorteio

O resumo SHA-256 da relação cobre número, nome e protocolo, **como a página os mostra**, para que
qualquer pessoa o recalcule sem pedir nada à instituição (FR-006 e R-015 da `021`). A relação não
guarda uma cópia do texto: a página, a leitura por máquina, a transmissão e a verificação o recompõem
da inscrição.

Ela ficou de fora na primeira versão desta decisão, porque mudar a grafia faz a relação já publicada
deixar de conferir. No mesmo dia o usuário decidiu incluí-la: **o sistema ainda não está em produção**,
e não há relação oficial publicada. A função passou a valer nos dois lados, o que se mostra e o que o
resumo cobre, sem migration.

**O que isso custa:**

- As relações publicadas antes desta mudança, em bancos de desenvolvimento e demonstração, passam a
  aparecer em maiúsculas e a verificação delas acusa divergência em "A relação publicada". Para
  corrigir, recrie o banco de demonstração ou publique relação nova.
- **Depois da entrada em produção, mudar `nome_na_publicacao` tem esse mesmo efeito sobre relações
  oficiais.** Qualquer mudança de grafia vai precisar distinguir as relações antigas das novas.

`tests/portal/test_nome_nas_publicacoes.py` recalcula o resumo a partir das células da página, e falha
se os dois lados se separarem.

## O que não entra

- **O resultado da Etapa** (`185`), que publica só o protocolo.
- **O comprovante, os e-mails, a área do candidato e as telas de trabalho da gestão**, que não são
  listas públicas. A tela do sorteio é a exceção: ela vai ao ar na transmissão, e mostra a relação como
  o portal a publica.
- **O nome social.** O GPS ainda não o registra (DEC-11 da auditoria de 15/10). Quando registrar, ele
  passa pela mesma função.
