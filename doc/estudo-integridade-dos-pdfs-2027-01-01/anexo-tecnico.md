# Anexo técnico: reconhecer o PDF que não abre

*Complemento do [estudo](../estudo-integridade-dos-pdfs-2027-01-01.md). Os números estão em `resultados.json`.*

## Custo e arquivo hostil

O projeto não tem nenhuma das ferramentas comparadas. O qpdf de linha de comando é o motor do pikepdf. A conferência completa dele teve três falhas de memória publicadas em dezembro.

**Com arquivos de até 10 MB:**

| | Própria | pypdf | pikepdf | pypdfium2 | poppler |
|---|---:|---:|---:|---:|---:|
| Fotos de celular | 3 ms | 1 ms | 1 ms | 1 ms | 95 ms |
| Cortado no final | 12 ms | 522 ms | 61 ms | 21 ms | 221 ms |
| 350 mil objetos soltos | 10 ms | **1,6 s** | 0,9 s | 0,4 s | 0,2 s |
| Bomba: 4 MB que viram 4 GB | 1 ms | 41 ms | **estourou** | **estourou** | **mais de 20 s** |

"Estourou" é passar de 1,5 GB em menos de um segundo. O pikepdf tem um teto de memória, desligado por padrão; com ele, responde em 40 ms. A conferência própria não descomprime nada, e a bomba não a atinge. Isso importa: o GPS tem cinco processos de atendimento, e a conferência roda dentro de um deles.

## Onde os leitores discordam

| Arquivo | Quem mostra | Quem não mostra |
|---|---|---|
| 2 KB de lixo antes do começo (12 casos) | Firefox, iPhone, Linux | Chrome |
| Comprimido e sem o 1% final (1 caso) | Linux, em parte | Chrome, Firefox, iPhone |
| Índice no lugar errado (1 de 12 casos) | Chrome, Firefox, Linux | iPhone |
| Gravado como texto (9 de 12 casos) | nenhum: abre, e as páginas vêm em branco, ou não abre | todos |

O último caso mostra por que "a biblioteca abriu" não prova que há o que ver.

## De onde vieram os 465 arquivos

| | Quantos |
|---|---:|
| PDFs do repositório, sem repetição | 152 |
| Do protótipo de digitalização pelo celular | 10 |
| Bases e variações legítimas: assinado, duas assinaturas, linearizado, índice e objetos comprimidos, versão 2.0, só com restrição de uso | 36 |
| Fora do comum: sem a última linha, índice errado ou ausente, lixo antes e depois | 106 |
| Danificados: oito cortes, zeros, quebras de linha trocadas, senha, sem página, cabeçalho falso | 161 |

## Quem mais usa a regra

`shared/arquivos.py::aceitar` atende seis entradas: documento da inscrição; documento da convocação, inclusive o requerimento assinado; prova de identidade e comprovante de consulta, na coincidência de CPF; requerimento da recuperação de acesso; e anexo do Edital. A regra serve às seis, e a recuperação tem textos próprios. **Recurso não recebe arquivo hoje.** O Edital importado tem conferência à parte.

Dois acertos ficam no caminho:

- O GPS recusa como "não é PDF" um arquivo com pouco lixo antes do começo, que os quatro leitores abrem (24 casos).
- A suíte usa "PDF" de 17 bytes. Nas quatro pastas que rodei com a regra ligada, 473 de 1.524 testes caíram, quase todos por esse arquivo falso.

