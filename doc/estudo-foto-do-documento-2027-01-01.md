# Estudo: fotografar o documento em vez de converter para PDF

*01/01/2027. Só estudo e protótipo: nada do portal mudou.*

## A resposta

**Dá para aceitar foto sem mudar a regra "somente PDF".** O próprio celular monta o PDF antes de enviar. O servidor continua a receber só PDF, a comissão continua a ver só PDF, e o Edital continua a dizer a verdade.

Provei no portal de hoje, sem alterar nada nele: uma foto de 12 megapixels virou PDF no navegador, foi anexada pelo caminho normal, e o servidor a aceitou.

| | Fotos | PDF | Tempo para montar |
|---|---:|---:|---:|
| Uma foto | 5,9 MB | **0,6 MB** | 0,1 s |
| Frente e verso | 11,9 MB | **1,2 MB** | 0,2 s |
| Foto com a câmera deitada | 5,8 MB | 0,5 MB | 0,1 s, na posição certa |

*Num computador, com documento fictício gerado para a prova. Num celular simples será mais lento. **Não testei em aparelho de verdade.***

Letra de 3 milímetros continua legível ([recorte](estudo-foto-do-documento-2027-01-01/letra-pequena.png)), e o envio fica dez vezes menor, o que também encurta a espera na conexão lenta.

## O problema hoje

O campo só oferece PDF. Quem fotografa o documento, que é o que a maioria faz, lê que o arquivo é uma imagem e recebe um passo a passo para converter. Contando os toques daquele texto, no iPhone:

| | Toques por documento |
|---|---:|
| Hoje: abrir a foto, compartilhar, imprimir, compartilhar de novo, salvar, voltar ao GPS e escolher o arquivo | cerca de 10, em três aplicativos |
| Com a proposta: escolher, tirar a foto, usar | cerca de 4, sem sair do GPS |

São contagens do roteiro, e não medidas. Com seis documentos, a diferença é de dezenas de toques, e é no meio desse caminho que a pessoa desiste.

## As alternativas

| | O que muda | Avaliação |
|---|---|---|
| A. Deixar como está | nada | a maior barreira que restou no celular |
| **B. O celular monta o PDF** | **um script no portal** | **a regra, o servidor, o banco e a tela da comissão ficam como estão** |
| C. O servidor converte | biblioteca de imagem no servidor, memória, atualizações de segurança | resolve também sem JavaScript, e custa mais para sempre |
| D. Guardar a foto como está | a regra da `009`, a tela da comissão, as conferências | quem avalia passa a lidar com dois formatos e fotos tortas |

## Como seria

1. O botão passa a dizer "Escolher PDF ou tirar foto".
2. Depois da foto, a pessoa vê a página e responde: "Dá para ler tudo, até a letra pequena?". Pode ampliar, tirar outra ou acrescentar o verso.
3. "Usar estas páginas" monta o PDF, que sobe como qualquer outro, na fila da `275`.

PDF continua a ir como está. Num aparelho que não consiga abrir a foto, ou sem JavaScript, a tela de hoje continua, com o passo a passo.

## Os cuidados

- **Foto ilegível** é o risco principal. Hoje ele já existe, porque a pessoa converte sozinha, sem ninguém perguntar se dá para ler. A pergunta antes de usar reduz o risco, e não o elimina.
- **Privacidade melhora.** A foto do celular leva dentro o lugar e a hora em que foi tirada. O PDF montado não leva.
- **Foto de iPhone** (formato HEIC): o Safari costuma entregá-la convertida ao campo de arquivo. Isso eu sei de referência, e não testei.
- **Celular com pouca memória** pode falhar com várias fotos grandes. Por isso uma de cada vez.
- **Documento com assinatura digital** tem de ir no PDF original. Uma frase na tela resolve.

## O que recomendo

**Fazer a B, antes do primeiro Edital em produção**, como entrega própria. Ela não pede mudança na regra, no banco nem na comissão.

**Antes, um teste de dez minutos:** abrir o [protótipo](estudo-foto-do-documento-2027-01-01/prototipo.html) em dois ou três celulares de verdade, um deles simples, e fotografar um papel qualquer. Ele roda inteiro no aparelho e não envia nada.

## O que decidir

1. **Você:** se a entrega entra antes do primeiro Edital.
2. **A instituição:** se algum Edital exige documento "digitalizado" em sentido que a foto não cumpra, como exigem alguns para diploma.

## Como foi provado

Na [pasta do estudo](estudo-foto-do-documento-2027-01-01/): `foto-em-pdf.js` é o conversor do protótipo, com cerca de cem linhas e nenhuma biblioteca; `prova_da_foto.py` o injeta no portal e confere o que o servidor guardou; `medidas.json` traz os números. A política de segurança do portal não precisou mudar.
