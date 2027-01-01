# Anexo técnico

Complementa o [parecer](../estudo-digitalizacao-pelo-celular-2027-01-01.md). Cada número diz se foi **medido**, **simulado**, **calculado** ou **lido** numa fonte.

## 1. Ponto de partida: o estudo anterior se confirma

Repeti a prova do [estudo da foto](../estudo-foto-do-documento-2027-01-01.md) no portal atual, com o mesmo roteiro. Tamanhos idênticos: 5,9 MB viram 0,61 MB, e 11,9 MB viram 1,22 MB. Os tempos foram 150 e 295 ms, contra 100 e 206, com o computador ocupado por outras tarefas.

## 2. Tecnologias comparadas

### Achar a folha

Medido em 110 fotos simuladas com a folha no quadro, no conjunto de ajuste. Acerto é sobreposição acima de 90%.

| | Acertou | Folha inventada em 8 fotos vazias | Download comprimido | Licença | Observação |
|---|---:|---:|---:|---|---|
| **`scanic` 2.0, com modelo** | **108** | 0 | 1,7 MB | MIT (ver a seção 3) | roda também no iPhone, com WebAssembly |
| `scanic` 2.0, clássico | 97 | 1 | 61 KB | MIT | não precisa de modelo |
| `jscanify` 1.4 com OpenCV.js | 77 | 7 | 2,9 MB | MIT e Apache 2.0 | falha em mesa com textura e em mesa clara |
| Scanbot Web SDK 10 | não medido | não medido | não publicado | comercial | preço anual por domínio, sob consulta |
| Dynamsoft Document Scanner 1.5 | não medido | não medido | não publicado | comercial | não achei preço público |

Os comerciais servem de referência do que é possível: oferecem orientação, captura automática, recorte e nota de qualidade, tudo no navegador. Não os executei.

**O `scanic` acerta qual é a folha e erra a borda em alguns milímetros**, porque olha a foto reduzida a 224 pontos. O que escrevi em volta dele (`prototipo/motor.js`) foi o que faltava: refinar a borda na foto maior, procurar a borda de fora no papel timbrado, calcular a proporção verdadeira, clarear e duvidar.

### O que cada navegador oferece

Lido nas tabelas de compatibilidade do MDN em 01/01/2027.

| Recurso | Safari do iPhone | Chrome do Android | Uso aqui |
|---|---|---|---|
| Câmera ao vivo (`getUserMedia`) | 11, só em HTTPS | 53, só em HTTPS | C |
| Foto do sensor (`ImageCapture.takePhoto`) | 18.4 | 60 | C; sem ela, vale o quadro do vídeo |
| `OffscreenCanvas` em segundo plano | 16.4 | 69 | B e C |
| Ler a rotação da câmera (`from-image`) | 16 | 112 | todas; há saída para os mais antigos |
| WebAssembly sob política de conteúdo | 16 | 97 | B e C |

**Abaixo do iOS 16.4**, o protótipo só oferece o PDF. No produto, o passo 1 pode dispensar o `OffscreenCanvas` e alcançar aparelhos mais antigos.

**HEIC, a foto do iPhone:** as fontes concordam que o Safari costuma entregar JPEG ao campo de arquivo, e discordam sobre as exceções. Não testado.

**Exatidão da orientação:** a rotação gravada pela câmera é respeitada (testada com 90° e 180°). Página de cabeça para baixo não é corrigida sozinha, porque exigiria ler o texto: há o botão "Girar", que não perde qualidade.

### Carga

Calculado para 1,7 MB, uma vez por versão: cerca de 9 segundos a 1,6 Mbit/s e 1,5 segundo a 10 Mbit/s. Quem anexa um PDF não baixa nada disso (testado). O vídeo da autodeclaração, que o GPS já tem, serve 15 MB.

## 3. Licenças

- **`scanic`**: MIT, com o texto no pacote. Um autor principal, projeto de julho de 2025, última publicação em dezembro de 2026.
- **`scanic-ml`** (o modelo): declara MIT no `package.json`, sem o arquivo de licença no pacote.
- **Os dados de treino** (`DocCornerDataset`) têm licença "other". A ficha manda consultar a de cada origem, e duas delas, MIDV-500 e MIDV-2019, são descritas como "Research use".

**O que não se pode afirmar:** que os pesos estão livres para uso institucional, nem que estão proibidos. Saídas, se a resposta for não: o detector clássico (97 de 110, sem modelo), só o ajuste à mão, ou treinar um modelo com fotos próprias.

Nada de terceiros entrou neste repositório. `servir.py` baixa as versões fixas do npm e confere o SHA-512.

## 4. Integração proposta

```
Portal                                         Segundo plano (trabalhador)
"Digitalizar documento" ── foto ─────────────▶ acha, refina, endireita, clareia
conferir, girar, ajustar, juntar páginas ◀──── página em JPEG
monta o PDF ──▶ campo de arquivo de hoje ──▶ fila de envio da 275 ──▶ servidor de hoje
```

- **Ponto de encaixe:** o PDF pronto entra no mesmo campo de arquivo, e dali segue o `anexar.js` da `275`, como se a pessoa o tivesse escolhido. A `275` ainda está em PR. Não toquei nela.
- **Servidor:** continua a conferir extensão, assinatura `%PDF-` e 10 MB (`shared/arquivos.py`, FR-045 e FR-046 da `009`). Os dez PDFs de exemplo passaram por essa função.
- **Carga sob demanda:** o script da digitalização só entra no toque em "Digitalizar".
- **Padrões que já existem:** versão fixa e resumo conferido por teste, como em `portal/deteccao.py`; desligar a câmera ao sair, como em `gravacao.js`. Nada da detecção de rosto foi usado.

### A política de segurança não precisa mudar na página

Testado em Chromium e WebKit (`experimento/politica.py`), com a página sob a política atual do portal:

| Cabeçalho do arquivo do trabalhador | WebAssembly nele |
|---|---|
| com `'wasm-unsafe-eval'` | compila |
| só `script-src 'self'` | recusa |
| **sem cabeçalho, como o servidor web entrega os estáticos hoje** | **compila** |

A página continua a recusar WebAssembly nos três casos. Quem decide é o cabeçalho do próprio arquivo do trabalhador. Por isso a integração **acrescenta** uma política a esse arquivo, mais fechada que a ausência de hoje: `default-src 'none'; script-src 'self' 'wasm-unsafe-eval'`. Com ela, dali não sai pedido nenhum pela rede.

**Cuidado:** se o nginx esquecer o cabeçalho, tudo funciona igual, sem essa proteção e sem erro. A entrega precisa de uma verificação de implantação.

O PDF ou a foto em endereço `blob:` dentro da página seriam recusados pela política. O protótipo desenha tudo em `canvas` e só usa `blob:` no link "Abrir o PDF".

## 5. Como foi medido

Os roteiros estão em [experimento](experimento/LEIAME.md), e os números completos, em [resultados.json](resultados.json).

**Documentos:** 17 páginas fictícias. Dez comuns (identidade frente e verso, diploma, histórico, conta, declaração, três páginas avulsas, certidão com carimbos), quatro difíceis (dois papéis timbrados, cartão escuro, papel colorido) e três reservadas para a medição final (certificado com moldura, crachá, recibo).

**Condições:** boa luz, pouca luz, sombra, reflexo, inclinação, mesa clara, mesa com textura e objetos, folha fora do quadro, desfoque, distância, borda quase invisível e, por minha conta, folha curva.

**Conjuntos:** ajustei o programa em três e medi em dois nunca vistos, com o código congelado: 424 fotos, sendo 374 com a folha no quadro, 34 com ela cortada pela foto e 16 sem documento. Depois da medição, mudei só o aviso de reflexo e a marcação na tela. Conferi que os recortes ficaram idênticos.

**Leitura:** o reconhecimento de texto do macOS, local, contra as palavras verdadeiras de cada página. É um substituto do olho, e não uma pessoa.

### Palavras reconhecidas, por condição

Trinta e quatro fotos em cada linha.

| | A | B | C, vídeo de 1080 | C, de 1440 | C, de 2160 |
|---|---:|---:|---:|---:|---:|
| Boa luz | 99,5% | 99,6% | 96,2% | 98,8% | 99,6% |
| Pouca luz | 95,2% | 97,9% | 85,2% | 96,6% | 97,6% |
| Sombra | 98,8% | 99,8% | 97,0% | 98,9% | 99,7% |
| Reflexo | 95,3% | 96,3% | 91,1% | 94,4% | 93,9% |
| Inclinada | 97,6% | 99,4% | 89,7% | 97,8% | 99,4% |
| Mesa clara | 99,6% | 99,8% | 97,4% | 99,0% | 99,7% |
| Mesa com textura | 99,6% | 99,1% | 94,5% | 98,6% | 98,9% |
| Fora do quadro | 96,4% | 96,4% | 94,7% | 96,1% | 96,4% |
| Desfocada | 4,4% | 6,1% | 3,9% | 5,8% | 6,4% |
| De longe | 38,6% | **81,8%** | 7,7% | 43,5% | 78,9% |
| Borda quase invisível | 99,4% | 99,8% | 97,0% | 98,8% | 99,8% |
| Folha curva | 93,7% | 94,5% | 89,9% | 93,8% | 94,6% |

"Fora do quadro" conta só as palavras que um leitor acha, contra todas as da página: o que a foto cortou, ninguém recupera.

A guarda a foto toda em 2200 pontos; B dá os 2200 só à folha. Medi também A com 3000 pontos: 84,6% no total e 42,5% de longe, com o dobro do tamanho. A vantagem da B, portanto, não vem só desse parâmetro.

### O recorte da B, por tipo de documento

Folha no quadro.

| | Fotos | Recortou | Foto inteira, com aviso | Pediu conferência | Perdeu conteúdo sem aviso |
|---|---:|---:|---:|---:|---:|
| Comuns | 220 | 199 | 21 | 31 | 0 |
| Difíceis | 88 | 70 | 18 | 52 | 1 |
| Reservados | 66 | 45 | 21 | 42 | 1 |
| **Total** | **374** | **314** | **60** | **125** | **2** |

- **Folha cortada pela foto:** 34 de 34 ficaram inteiras, com aviso.
- **Foto sem documento:** 0 de 16 tomadas por folha.
- **Recorte certo** (sobreposição acima de 90% e nada perdido): 311 de 314. O terceiro é uma foto desfocada que não perdeu conteúdo.
- **"Conteúdo"** são as palavras impressas, as assinaturas, os carimbos, as fotos e o QR.
- **Um terço pediu conferência** (125 de 374). Nos documentos comuns, 14%.

### Fidelidade

- **Certidão com carimbos:** clarear não mudou a cor do carimbo nem o contraste da marca d'água em seis das sete condições medidas. Na sétima, a pouca luz, a foto ficou inteira. No conjunto de ajuste, também com pouca luz, o clareamento devolveu a cor do carimbo: de 13,7 para 37,6, contra 37,9 com boa luz.
- **QR Code:** lido em 22 de 24 na A, 23 na B sem clarear e 22 na B. Na C, 19 a 22.

### Tempo e memória, num computador

| Foto | A | B | Memória no pico, A e B |
|---|---:|---:|---:|
| 12 megapixels | 0,1 s | 0,2 s | 231 e 296 MB |
| 48 megapixels (ampliada) | 0,2 s | 0,4 s | 421 e 439 MB |
| 12 megapixels, núcleos econômicos | 0,3 s | 0,7 s | 235 e 292 MB |
| 48 megapixels, núcleos econômicos | 0,5 s | 1,2 s | 421 e 457 MB |

Uma execução por linha, num Mac com M5 Pro. **Não se estende a celular.** O que se aproveita é a comparação: a B pede de 4% a 28% mais memória que a A, porque o grosso é abrir a foto.

### A tela

`experimento/jornada.py` percorre 31 verificações em Chromium e em WebKit, o motor do Safari: todas passaram nos dois. Inclui frente e verso, girar, reordenar, recorte à mão pelo dedo e pelo teclado, arquivo estragado, modelo que não chega, câmera negada, cancelar no meio e toque duplo. `gestos_da_camera.py` confere, só no Chromium, que a câmera desliga em seis situações: ao fotografar, cancelar, cancelar antes de ela abrir, teclar Esc, trocar de aplicativo e escolher uma foto.

### Esforço da pessoa

Toques contados no protótipo, para uma página, da escolha até anexar. São contagens, e não medidas com gente.

| Hoje, convertendo a foto | A e B | C |
|---:|---:|---:|
| cerca de 10, em três aplicativos | 6 | 4, e mais um na primeira vez, para liberar a câmera |

No produto, a lista de páginas pode anexar direto, e cada alternativa perde um toque.

**Fotos a refazer**, pelos avisos da B: as 34 com a folha cortada e 30 das 34 desfocadas. **Conferência do recorte à mão:** 125 de 374.

## 6. Os limites destas medidas

1. **Um só aparelho físico.** O usuário testou num iPhone, com duas páginas de um documento impresso, e aprovou o resultado. Não tenho os tempos nem a alternativa usada. Nenhum Android foi testado, e WebKit no computador não é Safari no iPhone.
2. **Fotos simuladas** não têm dedo, dobra, plástico, papel amassado, distorção de lente nem o foco do celular errando. A realidade será pior.
3. **Ninguém do público usou.** A facilidade de uso é avaliação minha.
4. **Nenhum analista avaliou** os PDFs. O que digo sobre a comissão vem de olhar as páginas e de medir o quanto é documento.
5. **A C é otimista**: o teste de leitura usa a foto reduzida, e não vídeo comprimido.
6. **O número de falhas sem aviso é pequeno**, e por isso incerto: 2 em 374 é compatível com uma taxa verdadeira de até cerca de 2%.

## 7. Revisão independente

Um revisor sem acesso às minhas conclusões apontou quinze problemas. Os dois graves:

- **Papel timbrado cortado sem aviso.** Confirmei nos documentos difíceis: 15 cortes em 44 fotos, 13 deles sem aviso. Depois da correção, 1 em 44 no mesmo conjunto.
- **Letra branca apagada pelo clareamento** em cartão escuro.

Também corrigi: a tela que voltava depois de cancelar, a câmera que podia ficar ligada em aberturas seguidas, as páginas que sumiam da vista depois de um erro, os avisos que escondiam o mais grave, o foco do teclado atrás da câmera, o certificado do servidor de teste e a conferência dos pacotes baixados. Os pontos de método viraram o conjunto final separado, a medida com A em 3000 pontos e a seção 6.

### Depois do primeiro uso

A tela final mostrava a foto original ao lado de cada página, para este estudo. O usuário achou que isso confunde o candidato, e ela saiu. Pela mesma razão, na conferência de cada página a foto com o recorte marcado passou a aparecer só na dúvida. Os cortes sem aviso (2 em 374) ficam, assim, sem essa segunda vista. A comparação fica em [exemplos](exemplos/).

## 8. Riscos

| Risco | Tamanho | O que o segura |
|---|---|---|
| Recorte que perde conteúdo | o mais grave, raro nas medidas | pergunta em toda página; na dúvida, foto inteira ou foto com o recorte marcado |
| Celular simples trava | desconhecido | teste físico; foto menor quando o aparelho declara 2 GB ou menos; o PDF continua como saída |
| Modelo sem uso permitido | em aberto | passo 1 não usa; detector clássico como alternativa |
| Biblioteca abandonada | provável em alguns anos | versão fixa, guardada conosco |
| Pessoa confirma sem olhar | certo em parte dos casos | avisos só quando há dúvida; a comissão pode pedir de novo |

## Fontes

[scanic](https://github.com/marquaye/scanic) · [guia do modelo](https://marquaye.github.io/scanic/guide/ml-detection) · [DocCornerNet](https://github.com/mapo80/DocCornerNet-CoordClass) · [DocCornerDataset](https://huggingface.co/datasets/mapo80/DocCornerDataset) · [jscanify](https://github.com/puffinsoft/jscanify) · [Scanbot, introdução](https://docs.scanbot.io/document-scanner-sdk/web/introduction/) · [Scanbot, preço](https://docs.scanbot.io/faq/pricing-and-licensing-model/) · [Dynamsoft](https://www.dynamsoft.com/mobile-document-scanner/docs/web/introduction/index.html) · [tabelas do MDN](https://github.com/mdn/browser-compat-data) · [HEIC no iPhone](https://dev.to/heicnow/handling-heic-uploads-from-iphones-in-2026-what-breaks-and-how-to-fix-it-58a2)
