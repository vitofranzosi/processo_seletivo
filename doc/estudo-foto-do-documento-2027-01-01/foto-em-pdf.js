/* Protótipo do estudo: fotos viram um PDF no próprio aparelho, sem biblioteca e sem servidor.

   Cada foto é desenhada num canvas — o que endireita a orientação da câmera e reduz o tamanho —, sai
   como JPEG, e o JPEG entra inteiro numa página A4. Nada passa por endereço `blob:`, e a política de
   conteúdo do portal não muda. */
(function () {
  "use strict";
  var A4 = [595.28, 841.89];
  var MARGEM = 18;

  async function reduzir(arquivo, maior, qualidade) {
    var foto = await createImageBitmap(arquivo, { imageOrientation: "from-image" });
    var escala = Math.min(1, maior / Math.max(foto.width, foto.height));
    var tela = document.createElement("canvas");
    tela.width = Math.round(foto.width * escala);
    tela.height = Math.round(foto.height * escala);
    var pincel = tela.getContext("2d");
    pincel.fillStyle = "#fff";
    pincel.fillRect(0, 0, tela.width, tela.height);
    pincel.imageSmoothingQuality = "high";
    pincel.drawImage(foto, 0, 0, tela.width, tela.height);
    foto.close();
    var jpeg = await new Promise(function (pronto) {
      tela.toBlob(pronto, "image/jpeg", qualidade);
    });
    return { largura: tela.width, altura: tela.height, bytes: new Uint8Array(await jpeg.arrayBuffer()) };
  }

  function montar(paginas) {
    var texto = new TextEncoder();
    var partes = [];
    var tamanho = 0;
    var posicoes = [];
    function escrever(p) {
      var b = typeof p === "string" ? texto.encode(p) : p;
      partes.push(b);
      tamanho += b.length;
    }
    function objeto(n, corpo) {
      posicoes[n] = tamanho;
      escrever(n + " 0 obj\n");
      corpo.forEach(escrever);
      escrever("\nendobj\n");
    }
    escrever("%PDF-1.4\n");
    escrever(new Uint8Array([0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a]));
    var filhos = paginas.map(function (_, i) {
      return 3 + i * 3 + " 0 R";
    });
    objeto(1, ["<< /Type /Catalog /Pages 2 0 R >>"]);
    objeto(2, ["<< /Type /Pages /Count " + paginas.length + " /Kids [" + filhos.join(" ") + "] >>"]);
    paginas.forEach(function (p, i) {
      var n = 3 + i * 3;
      var folha = p.largura > p.altura ? [A4[1], A4[0]] : A4;
      var cabe = Math.min((folha[0] - 2 * MARGEM) / p.largura, (folha[1] - 2 * MARGEM) / p.altura);
      var l = p.largura * cabe;
      var a = p.altura * cabe;
      var desenho =
        "q " + [l, 0, 0, a, (folha[0] - l) / 2, (folha[1] - a) / 2].map((v) => v.toFixed(2)).join(" ") + " cm /F Do Q";
      objeto(n, [
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + folha[0] + " " + folha[1] + "] /Contents " + (n + 1) +
          " 0 R /Resources << /XObject << /F " + (n + 2) + " 0 R >> >> >>",
      ]);
      objeto(n + 1, ["<< /Length " + desenho.length + " >>\nstream\n" + desenho + "\nendstream"]);
      objeto(n + 2, [
        "<< /Type /XObject /Subtype /Image /Width " + p.largura + " /Height " + p.altura +
          " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length " + p.bytes.length + " >>\nstream\n",
        p.bytes,
        "\nendstream",
      ]);
    });
    var inicio = tamanho;
    var total = 3 + paginas.length * 3;
    escrever("xref\n0 " + total + "\n0000000000 65535 f \n");
    for (var n = 1; n < total; n += 1) escrever(String(posicoes[n]).padStart(10, "0") + " 00000 n \n");
    escrever("trailer\n<< /Size " + total + " /Root 1 0 R >>\nstartxref\n" + inicio + "\n%%EOF\n");
    return partes;
  }

  window.fotosEmPdf = async function (arquivos, nome, maior, qualidade) {
    var paginas = [];
    for (var i = 0; i < arquivos.length; i += 1) {
      paginas.push(await reduzir(arquivos[i], maior || 2200, qualidade || 0.8));
    }
    return new File(montar(paginas), nome || "documento.pdf", { type: "application/pdf" });
  };
})();
