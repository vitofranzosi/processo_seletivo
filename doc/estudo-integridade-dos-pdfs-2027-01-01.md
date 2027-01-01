# Estudo: reconhecer o PDF que não abre, antes do envio

*01/01/2027. Só estudo e protótipo: nada do portal mudou.*

## A resposta

**Dá para reconhecer a maioria dos arquivos inutilizáveis no ato de anexar, sem biblioteca nova, e sem recusar nenhum dos documentos bons que testei.** São duas conferências curtas: uma olha se o arquivo está completo, a outra se ele pede senha para abrir.

Hoje o GPS recebe e deixa enviar um arquivo de 17 bytes, um PDF cortado ao meio e um PDF com senha. Provei os três, do anexar ao enviar.

Montei 465 arquivos e abri cada um nos motores do Chrome, do Firefox, do iPhone e do Linux. Depois comparei o que eles mostram com o que a conferência proposta diria:

| O que os leitores mostram | Arquivos | Recusa | Avisa | Nada diz |
|---|---:|---:|---:|---:|
| Legítimos, inclusive assinados e do celular | 198 | **0** | **0** | 198 |
| Com defeito, e todos mostram inteiro | 91 | **0** | 23 | 68 |
| Só alguns mostram, ou mostram em parte | 39 | 12 | 18 | 9 |
| **Ninguém mostra** | 137 | **107** | **25** | 5 |

Os 12 da terceira linha têm 2 KB de lixo antes do começo. O Chrome não os abre, e o GPS já os recusa hoje.

## O que recomendo

| | Quando | O que acontece |
|---|---|---|
| **Recusar** | não há página, falta o final sem o qual nada abre, ou pede senha | o arquivo não é guardado, e o anterior continua lá |
| **Avisar** | o final está errado, e algum leitor talvez abra | o arquivo é guardado, e a pessoa é chamada a abri-lo |
| **Nada dizer** | o resto | como hoje. Nunca "documento válido": o GPS não sabe se está legível, certo ou autêntico |

O arquivo só é lido. O que se guarda é, byte a byte, o que a pessoa mandou, e a assinatura digital não se perde.

**As mensagens, ao lado do campo, na hora de anexar:**

> **Este arquivo está incompleto e não abre.** O download ou a cópia pode ter sido interrompido. Baixe ou copie o documento de novo, abra-o no seu aparelho e, se ele abrir, envie outra vez.

> **Este arquivo pede senha para abrir, e a comissão não tem a senha.** Peça uma via sem senha a quem emitiu. Ou abra o arquivo, escolha Imprimir e salve como PDF. Se ele tiver assinatura digital, prefira a via sem senha: imprimir apaga a assinatura.

> **Arquivo anexado, mas ele pode estar com defeito.** [Abra o arquivo] e veja se todas as páginas aparecem. Se faltar alguma coisa, envie outro.

O link para abrir já existe na tela. Conferi que o Chrome mostra o PDF com o cabeçalho de proteção que o portal usa.

## O que decidir

1. **Recusar ou só avisar.** Recomendo recusar o que nenhum leitor abre. A alternativa é começar só avisando.
2. **Arquivo com senha de abertura.** Recomendo recusar. O que só proíbe imprimir ou copiar abre normalmente, e passa sem aviso.
3. **O que já está nos rascunhos.** Recomendo conferir de novo na Revisão, com a mesma regra, e nunca mexer em inscrição enviada. Conferir ao mostrar dispensa coluna no banco. Antes, um comando só de leitura contaria quantos rascunhos seriam atingidos.

## As alternativas

| | Bons recusados | Dos 137 que ninguém mostra: recusa / avisa | O que traz |
|---|---:|---:|---|
| **Conferência própria** | 0 | 107 / 25 | nada a instalar; 170 linhas nossas para manter |
| pypdf 7.4 (BSD, Python puro) | **19** | 125 / 12 | 70 alertas de segurança, 64 só em 2026, quase todos de travar ou esgotar a memória; a versão atual não tem nenhum em aberto |
| pikepdf 10.21 (MPL, usa o qpdf) | 0 | 73 / 64 | binário nativo, com Pillow e lxml: 15 MB |
| pypdfium2 5.16 (BSD e Apache, motor do Chrome) | 0 | 121 / 0 | binário nativo, 4 MB |
| poppler (GPL, programa do sistema) | 0 | 119 / 16 | pacote a instalar e atualizar; um processo por arquivo |

"Bons recusados" são os que todos os leitores mostram inteiros. Os 19 do pypdf são, na maioria, arquivos sem a última linha.

Nenhuma está no projeto. O peso maior é o arquivo feito para travar: 4 MB que viram 4 GB ao abrir passaram de 1,5 GB de memória no pikepdf e no pypdfium2, e de 20 segundos no poppler. A conferência própria não descomprime nada: respondeu em 1 ms, e em 12 ms no pior caso com 10 MB. Isso importa porque o GPS tem cinco processos de atendimento, e a conferência roda dentro de um deles.

## O que ela não pega

- **Estrago no meio do arquivo.** Apaguei 10% do miolo de 12 arquivos. Ela nada disse de nenhum, e dez perderam conteúdo. As outras ferramentas deixam passar de seis a nove desses dez.
- **Página em branco, foto ilegível, documento trocado.** Só a pessoa responde isso, abrindo o que enviou.

## Quem mais usa a regra

A mesma função atende seis entradas, entre elas a convocação, o requerimento assinado e o anexo do Edital, e a regra serve a todas. Recurso não recebe arquivo hoje. O mapa, os tempos e os dois acertos de caminho estão no [anexo técnico](estudo-integridade-dos-pdfs-2027-01-01/anexo-tecnico.md).

## O que não foi verificado

- **PDF de aparelho de verdade.** Passaram os dez do protótipo do celular e os que gerei com o motor da Apple, num Mac, e o do Chrome. Não tive arquivos do CamScanner, Adobe Scan, Samsung, WhatsApp nem gov.br.
- **Variedade dos legítimos.** Dos 152 do repositório, só 31 declaram outro produtor (Chrome, Google Docs, LibreOffice, iLovePDF). Zero erro aqui não garante zero no mundo.
- **Assinatura ICP-Brasil ou do gov.br.** As minhas são fictícias.
- **Adobe Reader**, formulário XFA e arquivo protegido por certificado.
- **Servidor Linux sob carga.** As medidas são de um Mac, um arquivo por vez.
- **Os rascunhos guardados em homologação.** Não abri nenhum.

## Como foi provado

Na [pasta do estudo](estudo-integridade-dos-pdfs-2027-01-01/), `roteiros/leve.py` e `roteiros/senha.py` são o protótipo. A conta da senha acertou 600 de 600 arquivos cifrados para a prova. `amostra.py` monta os arquivos, `visualizadores.py` os abre nos quatro motores, `comparar.py` e `custo.py` medem, e `prova_no_gps.py` faz o caminho no GPS de hoje. Os números estão em `resultados.json`, e há três exemplos fictícios em `exemplos/`. Os alertas de segurança vêm da base pública OSV, consultada em 01/01/2027.
