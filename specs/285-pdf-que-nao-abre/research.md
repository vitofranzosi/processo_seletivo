# Decisões da 285

## D-001 — Conferência própria, e não uma biblioteca

O estudo comparou quatro. A que recusa mais também recusa 19 arquivos bons, e outras duas passam de 1,5 GB de memória com um arquivo de 4 MB feito para isso. A conferência própria não descomprime nada. O preço são cerca de 200 linhas nossas.

## D-002 — Recusar só com certeza

Recusar um documento bom no último dia custa a vaga de alguém. Recusa-se o que nenhum dos quatro leitores do estudo abre. Quando um leitor talvez abra, o arquivo entra, e quem olha é a pessoa.

A revisão independente achou a primeira versão longe disso. Ela procurava a senha no arquivo inteiro, e recusava um PDF comum com outro protegido anexado dentro. Recusava a página escrita com espaços a mais. E uma proteção sem uma das partes derrubava a página com erro. Agora a proteção se procura só no índice do final, e **o que não se soube ler é dúvida**. Conferi com 750 arquivos cifrados por dois programas, sem erro, e com 60 mil estragados ao acaso, sem exceção.

## D-003 — O aviso se calcula ao mostrar, e não se grava

A tela é redesenhada a cada anexo, e um aviso dado só na resposta sumiria quando o documento seguinte subisse. Gravá-lo pediria coluna. O resumo do arquivo, que já se guarda, identifica o conteúdo: cada processo lê o arquivo uma vez e se lembra da resposta. Vale também para o que já estava nos rascunhos.

## D-004 — O envio confere de novo

Sem isso, um rascunho com arquivo de antes da regra viraria inscrição com peça que não abre, que é o que o usuário mandou impedir. O envio já relia cada arquivo para comparar o resumo.

## D-005 — A suíte usa PDF de verdade

Os testes anexavam "PDFs" de 17 bytes. Agora usam `tests/fixtures/arquivo_pdf.py::pdf_de`, e não há desvio da regra para teste.
