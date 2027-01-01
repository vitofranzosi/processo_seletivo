/* As páginas, já em JPEG, viram um PDF. É o montador do estudo anterior (foto-em-pdf.js), com a folha
   inteira quando a página é A4. Girar é só dizer ao leitor que gire (`/Rotate`): o JPEG não muda. Não escreve data, autor, aparelho nem lugar. */
const A4 = [595.28, 841.89];

/* Tira do JPEG os blocos de metadado (APP1 a APP13 e comentário). O Chrome não põe nenhum; o Safari
   escreve um Exif dele, sem lugar nem hora. Sem bloco nenhum, a promessa vale em qualquer navegador. */
export function semMetadados(jpeg) {
  const fica = [jpeg.subarray(0, 2)];
  let i = 2;
  while (i + 4 <= jpeg.length && jpeg[i] === 0xff && jpeg[i + 1] !== 0xda) {
    const marca = jpeg[i + 1],
      fim = i + 2 + ((jpeg[i + 2] << 8) | jpeg[i + 3]);
    if (!((marca >= 0xe1 && marca <= 0xed) || marca === 0xfe)) fica.push(jpeg.subarray(i, fim));
    i = fim;
  }
  fica.push(jpeg.subarray(i));
  const saida = new Uint8Array(fica.reduce((s, p) => s + p.length, 0));
  fica.reduce((s, p) => (saida.set(p, s), s + p.length), 0);
  return saida;
}

export function montarPdf(paginas) {
  const texto = new TextEncoder(),
    partes = [],
    posicoes = [];
  let tamanho = 0;
  const escrever = (p) => {
    const b = typeof p === "string" ? texto.encode(p) : p;
    partes.push(b);
    tamanho += b.length;
  };
  const objeto = (n, ...corpo) => {
    posicoes[n] = tamanho;
    escrever(`${n} 0 obj\n`);
    corpo.forEach(escrever);
    escrever("\nendobj\n");
  };
  escrever("%PDF-1.4\n");
  escrever(new Uint8Array([0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a]));
  objeto(1, "<< /Type /Catalog /Pages 2 0 R >>");
  objeto(
    2,
    `<< /Type /Pages /Count ${paginas.length} /Kids [${paginas.map((_, i) => `${3 + i * 3} 0 R`).join(" ")}] >>`,
  );
  paginas.forEach((p, i) => {
    const jpeg = semMetadados(p.jpeg);
    const n = 3 + i * 3,
      folha = p.largura > p.altura ? [A4[1], A4[0]] : A4;
    const inteira = Math.abs(p.largura / p.altura / (folha[0] / folha[1]) - 1) < 0.01,
      margem = inteira ? 0 : 18;
    const cabe = Math.min((folha[0] - 2 * margem) / p.largura, (folha[1] - 2 * margem) / p.altura);
    const l = p.largura * cabe,
      a = p.altura * cabe;
    const desenho = `q ${[l, 0, 0, a, (folha[0] - l) / 2, (folha[1] - a) / 2].map((v) => v.toFixed(2)).join(" ")} cm /F Do Q`;
    objeto(
      n,
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${folha[0]} ${folha[1]}] /Rotate ${p.giro || 0} /Contents ${n + 1} 0 R /Resources << /XObject << /F ${n + 2} 0 R >> >> >>`,
    );
    objeto(n + 1, `<< /Length ${desenho.length} >>\nstream\n${desenho}\nendstream`);
    objeto(
      n + 2,
      `<< /Type /XObject /Subtype /Image /Width ${p.largura} /Height ${p.altura} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpeg.length} >>\nstream\n`,
      jpeg,
      "\nendstream",
    );
  });
  const inicio = tamanho,
    total = 3 + paginas.length * 3;
  escrever(`xref\n0 ${total}\n0000000000 65535 f \n`);
  for (let n = 1; n < total; n += 1) escrever(`${String(posicoes[n]).padStart(10, "0")} 00000 n \n`);
  escrever(`trailer\n<< /Size ${total} /Root 1 0 R >>\nstartxref\n${inicio}\n%%EOF\n`);
  return new Blob(partes, { type: "application/pdf" });
}
