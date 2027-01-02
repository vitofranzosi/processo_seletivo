/* A foto do documento vira PDF no próprio aparelho (284).

   Fotografar é o que a maior parte das pessoas faz, e a tela recusava a foto e ensinava a converter,
   com três aplicativos e uns dez toques por documento. Aqui a pessoa fotografa, confere e anexa. O
   servidor continua a receber só PDF (`009`, FR-045), e a comissão continua a abrir só PDF.

   **A foto não sai do aparelho.** O que sobe é o PDF, e só depois de a pessoa tocar em "Anexar". Ele
   não leva o lugar, a hora nem o modelo do celular, que a foto traz escritos dentro dela.

   **Nenhum endereço `blob:`**: a política de conteúdo do portal os recusa como imagem. A página é
   desenhada em `canvas`.

   **Sem este script nada muda**: o campo continua pedindo PDF, e a recusa da foto continua ensinando o
   caminho. Na inscrição, quem entrega o arquivo é a fila do `anexar.js`, a mesma de quem escolhe um PDF.
   Na convocação e na identificação (287), escolher não é enviar: o PDF fica no campo do documento, e
   segue pelo envio que a tela já tem. */
(function (raiz) {
  "use strict";

  /* 2200 pontos no lado maior: letra de 3 mm continua legível, e a página fica perto de 0,3 MB
     (`doc/estudo-digitalizacao-pelo-celular-2027-01-01/`). Mais que isso dobra o envio e quase não
     muda a leitura. */
  var LADO = 2200;
  var QUALIDADE = 0.8;
  var A4 = [595.28, 841.89];
  var MARGEM = 18;

  /* --- O PDF, sem navegador -------------------------------------------------------------------- */

  function eFoto(arquivo) {
    if (/^image\//.test(arquivo.type || "")) return true;
    return !arquivo.type && /\.(jpe?g|png|heic|heif|webp)$/i.test(arquivo.name || "");
  }

  /* O nome que a comissão vai ler: o do documento, e não "IMG_4032". */
  function nomeDoPdf(documento) {
    var limpo = String(documento || "")
      .replace(/[\u0000-\u001f\\/:*?"<>|]+/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, 80)
      .trim();
    return (limpo || "documento") + ".pdf";
  }

  /* Tira do JPEG os blocos de metadado (APP1 a APP13 e comentário). O `canvas` já deixou para trás os
     da câmera, mas o Safari escreve um dele. Sem bloco nenhum, a promessa vale em qualquer navegador. */
  function semMetadados(jpeg) {
    var fica = [jpeg.subarray(0, 2)];
    var i = 2;
    while (i + 4 <= jpeg.length && jpeg[i] === 0xff && jpeg[i + 1] !== 0xda) {
      var marca = jpeg[i + 1];
      var fim = i + 2 + ((jpeg[i + 2] << 8) | jpeg[i + 3]);
      if (!((marca >= 0xe1 && marca <= 0xed) || marca === 0xfe)) fica.push(jpeg.subarray(i, fim));
      i = fim;
    }
    fica.push(jpeg.subarray(i));
    return juntar(fica);
  }

  function juntar(partes) {
    var total = partes.reduce(function (soma, p) {
      return soma + p.length;
    }, 0);
    var saida = new Uint8Array(total);
    partes.reduce(function (onde, p) {
      saida.set(p, onde);
      return onde + p.length;
    }, 0);
    return saida;
  }

  /* Cada página é um JPEG inteiro numa folha A4. Girar é só dizer ao leitor que gire (`/Rotate`): a
     imagem não é comprimida de novo, e não perde nada. */
  function montar(paginas) {
    var texto = new TextEncoder();
    var partes = [];
    var posicoes = [];
    var tamanho = 0;
    function escrever(p) {
      var bytes = typeof p === "string" ? texto.encode(p) : p;
      partes.push(bytes);
      tamanho += bytes.length;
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
      var lugar = [l, 0, 0, a, (folha[0] - l) / 2, (folha[1] - a) / 2].map(function (v) {
        return v.toFixed(2);
      });
      var desenho = "q " + lugar.join(" ") + " cm /F Do Q";
      objeto(n, [
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + folha.join(" ") + "] /Rotate " + (p.giro || 0) +
          " /Contents " + (n + 1) + " 0 R /Resources << /XObject << /F " + (n + 2) + " 0 R >> >> >>",
      ]);
      objeto(n + 1, ["<< /Length " + desenho.length + " >>\nstream\n" + desenho + "\nendstream"]);
      objeto(n + 2, [
        "<< /Type /XObject /Subtype /Image /Width " + p.largura + " /Height " + p.altura +
          " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length " + p.jpeg.length +
          " >>\nstream\n",
        p.jpeg,
        "\nendstream",
      ]);
    });
    var inicio = tamanho;
    var total = 3 + paginas.length * 3;
    escrever("xref\n0 " + total + "\n0000000000 65535 f \n");
    for (var n = 1; n < total; n += 1) {
      escrever(String(posicoes[n]).padStart(10, "0") + " 00000 n \n");
    }
    escrever("trailer\n<< /Size " + total + " /Root 1 0 R >>\nstartxref\n" + inicio + "\n%%EOF\n");
    return juntar(partes);
  }

  var puras = { eFoto: eFoto, nomeDoPdf: nomeDoPdf, semMetadados: semMetadados, montar: montar };
  if (typeof module !== "undefined" && module.exports) module.exports = puras;
  if (typeof document === "undefined") return;

  /* --- A tela ---------------------------------------------------------------------------------- */

  var painel = document.getElementById("foto-do-documento");
  if (!painel || !painel.showModal || !raiz.createImageBitmap || !raiz.TextEncoder) return;
  var fica = painel.hasAttribute("data-fica-no-campo");
  var fila = fica ? { ficar: function () {}, anexar: deixarNoCampo } : raiz.anexosDaInscricao;
  if (!fila || (fica && !podeDeixarNoCampo())) return;

  var daCamera = document.getElementById("foto-da-camera");
  var doAparelho = document.getElementById("foto-do-aparelho");
  /* Com mouse, "Tirar foto" abriria a janela de arquivos: fica só o campo, que também aceita foto. */
  var temCamera = raiz.matchMedia("(pointer: coarse)").matches;
  var LIMITE = Number(painel.dataset.limite);
  var aberto = null; // {id, nome, entrada, paginas, trocando, preparando}
  var proximas = []; // fotos escolhidas com outra ainda por conferir
  var vez = 0;
  var porEnviar = new Set(); // os PDFs de foto postos num campo, que só existem nesta página
  var enviando = false; // o formulário comum foi enviado, e a resposta ainda não chegou
  var semSair = false; // o toque foi num link que não tira a pessoa da página

  function no(nome) {
    return painel.querySelector("[data-foto-" + nome + "]");
  }

  /* O bloco de documentos volta inteiro do servidor a cada envio, e volta falando só de PDF. */
  function oferecer() {
    document.querySelectorAll("[data-arquivo]").forEach(function (campo) {
      campo.accept = "application/pdf,image/*";
    });
    document.querySelectorAll("[data-com-foto]").forEach(function (alvo) {
      alvo.textContent = alvo.dataset.comFoto;
    });
    document.querySelectorAll("[data-tirar-foto]").forEach(function (botao) {
      botao.hidden = !temCamera;
    });
  }

  function dizer(texto) {
    no("recado").textContent = texto;
  }

  /* Safari de antes de 2022 e Chrome de antes de 2023 recusam a opção, e endireitam a foto sem ela. */
  function abrirImagem(foto) {
    return raiz.createImageBitmap(foto, { imageOrientation: "from-image" }).catch(function (erro) {
      if (erro instanceof TypeError) return raiz.createImageBitmap(foto);
      throw erro;
    });
  }

  function desenhar(tela, imagem, lado, giro) {
    var e = Math.min(1, lado / Math.max(imagem.width, imagem.height));
    var l = Math.round(imagem.width * e);
    var a = Math.round(imagem.height * e);
    var deitada = giro % 180 !== 0;
    tela.width = deitada ? a : l;
    tela.height = deitada ? l : a;
    var pincel = tela.getContext("2d");
    pincel.fillStyle = "#fff"; // PNG transparente sairia preto no JPEG
    pincel.fillRect(0, 0, tela.width, tela.height);
    pincel.imageSmoothingQuality = "high";
    pincel.translate(tela.width / 2, tela.height / 2);
    pincel.rotate((giro * Math.PI) / 180);
    pincel.drawImage(imagem, -l / 2, -a / 2, l, a);
  }

  async function reduzir(foto) {
    var imagem = await abrirImagem(foto);
    var tela = document.createElement("canvas");
    try {
      desenhar(tela, imagem, LADO, 0);
    } finally {
      imagem.close();
    }
    var jpeg = await new Promise(function (pronto, falhou) {
      tela.toBlob(
        function (blob) {
          if (blob) pronto(blob);
          else falhou(new Error("o aparelho não gerou a imagem"));
        },
        "image/jpeg",
        QUALIDADE
      );
    });
    var pagina = {
      jpeg: semMetadados(new Uint8Array(await jpeg.arrayBuffer())),
      largura: tela.width,
      altura: tela.height,
      giro: 0,
    };
    tela.width = tela.height = 0; // devolve a memória já: no celular simples ela é pouca
    return pagina;
  }

  async function pintar(tela, pagina, lado) {
    var imagem = await raiz.createImageBitmap(new Blob([pagina.jpeg], { type: "image/jpeg" }));
    desenhar(tela, imagem, lado, pagina.giro);
    imagem.close();
  }

  function botao(texto, n, acao) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "acao-da-foto";
    b.textContent = texto;
    b.setAttribute("aria-label", texto + ", página " + n);
    b.addEventListener("click", acao);
    return b;
  }

  function itemDaPagina(pagina, i) {
    var li = document.createElement("li");
    var ver = document.createElement("button");
    var tela = document.createElement("canvas");
    ver.type = "button";
    ver.className = "folha-da-foto";
    ver.setAttribute("aria-label", "Ampliar a página " + (i + 1));
    ver.setAttribute("aria-pressed", "false");
    ver.append(tela);
    ver.addEventListener("click", function () {
      var ampliada = li.classList.toggle("ampliada");
      ver.setAttribute("aria-pressed", String(ampliada));
      pintar(tela, pagina, ampliada ? LADO : 1100);
    });
    var acoes = document.createElement("p");
    acoes.className = "acoes-da-foto";
    acoes.append(
      botao("Tirar outra", i + 1, function () {
        aberto.trocando = i;
        pedirFoto();
      }),
      botao("Girar", i + 1, function () {
        pagina.giro = (pagina.giro + 90) % 360;
        pintar(tela, pagina, li.classList.contains("ampliada") ? LADO : 1100);
      })
    );
    if (i) {
      acoes.append(
        botao("Subir", i + 1, function () {
          aberto.paginas.splice(i - 1, 0, aberto.paginas.splice(i, 1)[0]);
          mostrar(i - 1);
        })
      );
    }
    if (aberto.paginas.length > 1) {
      acoes.append(
        botao("Excluir", i + 1, function () {
          aberto.paginas.splice(i, 1);
          mostrar(Math.max(0, i - 1));
        })
      );
    }
    li.append(ver, acoes);
    pintar(tela, pagina, 1100);
    return li;
  }

  /* Redesenha a lista e leva a atenção à página que mudou. */
  function mostrar(foco) {
    var tamanho = aberto.paginas.reduce(function (soma, p) {
      return soma + p.jpeg.length + 1000;
    }, 1000);
    var vazia = !aberto.paginas.length;
    var passou = tamanho > LIMITE;
    var itens = aberto.paginas.map(itemDaPagina);
    no("paginas").replaceChildren.apply(no("paginas"), itens);
    no("pergunta").hidden = vazia;
    no("anexar").hidden = vazia;
    no("anexar").disabled = passou;
    no("mais").textContent = vazia ? "Tentar com outra foto" : "Acrescentar o verso ou outra página";
    dizer(passou ? "O documento passou do limite de tamanho. Exclua uma página." : "");
    if (itens[foco]) {
      itens[foco].scrollIntoView({ block: "nearest" });
      itens[foco].querySelector("button").focus({ preventScroll: true });
    }
  }

  function ocupar(sim) {
    if (aberto) aberto.preparando = sim;
    no("paginas").setAttribute("aria-busy", String(sim));
    painel.querySelectorAll("button:not([data-foto-cancelar])").forEach(function (b) {
      b.disabled = sim;
    });
  }

  function pedirFoto() {
    aberto.entrada.value = "";
    aberto.entrada.click();
  }

  async function receber(foto) {
    var minha = ++vez;
    var deQuem = aberto;
    if (!painel.open) painel.showModal();
    ocupar(true);
    dizer("Preparando a foto…");
    var pagina = null;
    try {
      pagina = await reduzir(foto);
    } catch (_) {
      pagina = null;
    }
    if (minha !== vez || aberto !== deQuem) return; // cancelou, ou já mandou outra
    var onde = aberto.trocando;
    aberto.trocando = null;
    ocupar(false);
    if (!pagina) {
      if (!aberto.paginas.length) mostrar(-1);
      dizer("Este aparelho não conseguiu abrir a foto. Tente outra, ou cancele e escolha um PDF.");
      return;
    }
    if (onde === null) onde = aberto.paginas.push(pagina) - 1;
    else aberto.paginas[onde] = pagina;
    mostrar(onde);
  }

  function comecar(id, entrada) {
    var campo = document.getElementById(id);
    fila.ficar();
    aberto = { id: id, nome: campo.closest("[data-documento]").dataset.documento, entrada: entrada, paginas: [], trocando: null };
    no("nome").textContent = aberto.nome;
    no("paginas").replaceChildren();
    no("pergunta").hidden = true;
    no("anexar").hidden = true;
  }

  function fechar() {
    var campo = aberto && document.getElementById(aberto.id);
    vez += 1;
    aberto = null;
    no("paginas").replaceChildren();
    dizer("");
    ocupar(false);
    if (painel.open) painel.close();
    /* A janela devolve o foco ao botão que a abriu, e ele pode ter saído com a troca da lista. */
    var onde = document.activeElement;
    var item = campo && (campo.closest("li.requisito") || campo);
    if (item && (!onde || onde === document.body || painel.contains(onde))) item.focus({ preventScroll: true });
    var outra = proximas.shift();
    if (outra && document.getElementById(outra.id)) escolhida(outra.id, outra.arquivo);
  }

  function escolhida(id, arquivo) {
    comecar(id, doAparelho);
    receber(arquivo);
  }

  function cancelar() {
    var n = aberto ? aberto.paginas.length : 0;
    if (n && !raiz.confirm(n === 1 ? "Descartar a foto?" : "Descartar as " + n + " páginas?")) return;
    fechar();
  }

  /* --- Os gestos ------------------------------------------------------------------------------- */

  document.body.addEventListener("click", function (evento) {
    var b = evento.target.closest && evento.target.closest("[data-tirar-foto]");
    if (!b) return;
    comecar(b.dataset.tirarFoto, daCamera);
    pedirFoto();
  });
  [daCamera, doAparelho].forEach(function (entrada) {
    entrada.addEventListener("change", function () {
      if (aberto && entrada.files[0]) receber(entrada.files[0]);
    });
  });
  no("mais").addEventListener("click", function () {
    aberto.trocando = null;
    pedirFoto();
  });
  no("cancelar").addEventListener("click", cancelar);
  painel.addEventListener("cancel", function (evento) {
    evento.preventDefault();
    cancelar();
  });
  /* O navegador só deixa impedir o Esc uma vez por toque na página: no seguinte, fecha sozinho. */
  painel.addEventListener("close", function () {
    if (!aberto || painel.open) return;
    if (aberto.paginas.length || aberto.preparando) painel.showModal();
    else fechar();
  });
  no("anexar").addEventListener("click", function () {
    if (!aberto || !aberto.paginas.length) return;
    var pdf = new File([montar(aberto.paginas)], nomeDoPdf(aberto.nome), { type: "application/pdf" });
    var id = aberto.id;
    if (pdf.size > LIMITE) return mostrar(-1);
    if (!fila.anexar(id, pdf)) {
      return dizer("Este documento deixou de ser pedido. Cancele e veja a lista.");
    }
    fechar();
  });
  raiz.addEventListener("beforeunload", function (evento) {
    if (enviando || semSair) return;
    if ((aberto && aberto.paginas.length) || fotoPorEnviar()) evento.preventDefault();
  });
  document.body.addEventListener("htmx:afterSettle", oferecer);
  oferecer();

  /* --- A foto que fica no campo (287) ------------------------------------------------------------ */

  /* Safari de antes de 2021 não deixa a página pôr um arquivo num campo. */
  function podeDeixarNoCampo() {
    try {
      return Boolean(new raiz.DataTransfer().items.add);
    } catch (_) {
      return false;
    }
  }

  function marca(arquivo) {
    return arquivo.name + "|" + arquivo.size;
  }

  /* Como se a pessoa o tivesse escolhido: quem conta, compara e envia não precisa saber da foto. */
  function porNoCampo(campo, arquivo) {
    if (arquivo) {
      var levar = new raiz.DataTransfer();
      levar.items.add(arquivo);
      campo.files = levar.files;
    } else {
      campo.value = "";
    }
    campo.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function deixarNoCampo(id, pdf) {
    var campo = document.getElementById(id);
    if (!campo || campo.disabled) return false;
    porEnviar.add(marca(pdf));
    /* Depois de a janela fechar: com ela aberta, o leitor de tela não ouve o que muda na página. */
    setTimeout(function () {
      porNoCampo(campo, pdf);
    }, 0);
    return true;
  }

  function eDaFoto(campo) {
    return Boolean(campo.files.length) && porEnviar.has(marca(campo.files[0]));
  }

  function fotoPorEnviar() {
    return Array.from(document.querySelectorAll("[data-arquivo]")).some(eDaFoto);
  }

  /* A resposta do envio troca a página, e levaria embora a foto que começasse agora. O campo não é
     desabilitado, porque sairia do envio: o que não abre é o seletor dele. */
  function travar(sim) {
    enviando = sim;
    document.querySelectorAll("[data-tirar-foto]").forEach(function (b) {
      b.disabled = sim;
    });
  }

  if (fica) {
    /* O navegador troca o arquivo do campo antes de avisar: cancelada a foto, volta o que estava
       escolhido quando o seletor abriu. */
    var antes = null;
    ["click", "drop"].forEach(function (gesto) {
      document.addEventListener(
        gesto,
        function (evento) {
          var campo = evento.target;
          if (!campo.matches("[data-arquivo]")) return;
          if (enviando) evento.preventDefault();
          else antes = { campo: campo, arquivo: campo.files[0] };
        },
        true
      );
    });
    /* Na descida, para chegar antes de quem conta o arquivo como escolhido. */
    document.addEventListener(
      "change",
      function (evento) {
        var campo = evento.target;
        var foto = campo.matches("[data-arquivo]") && campo.files[0];
        if (!foto || !eFoto(foto)) return;
        evento.stopImmediatePropagation();
        porNoCampo(campo, antes && antes.campo === campo ? antes.arquivo : null);
        escolhida(campo.id, foto);
      },
      true
    );
    document.addEventListener("change", function (evento) {
      var campo = evento.target;
      var recado = campo.matches("[data-arquivo]") && campo.form.querySelector("[data-falta-enviar]");
      if (recado) recado.textContent = eDaFoto(campo) ? recado.dataset.faltaEnviar : "";
    });
    /* O navegador não avisa que a pessoa interrompeu o envio: depois de um minuto sem resposta, a
       página volta a aceitar foto, e a perguntar antes de sair. */
    var prazo = 0;
    document.addEventListener("submit", function (evento) {
      if (evento.defaultPrevented || !evento.target.querySelector("[data-arquivo]")) return;
      travar(true);
      clearTimeout(prazo);
      prazo = setTimeout(travar, 60000, false);
    });
    /* A volta pelo "voltar" do navegador mostra a página como estava no envio, que já chegou. */
    raiz.addEventListener("pageshow", function () {
      if (enviando) porEnviar.clear();
      clearTimeout(prazo);
      travar(false);
    });
    /* Baixar um arquivo e escrever um e-mail não tiram a pessoa daqui, e o navegador pergunta assim
       mesmo. O atributo `download` calaria a pergunta, e com a sessão expirada guardaria a tela de
       acesso como se fosse o documento. */
    document.addEventListener("click", function (evento) {
      if (!evento.target.closest("a[data-baixar], a[href^='mailto:']")) return;
      semSair = true;
      setTimeout(function () {
        semSair = false;
      }, 1000);
    });
  }

  /* A foto escolhida no campo de arquivo. Responde se ficou com ela. */
  raiz.fotoDoDocumento = {
    /* O envio terminou, e a página vai recarregar: não há mais o que perder (287). */
    enviadas: function () {
      porEnviar.clear();
    },
    receber: function (id, arquivo) {
      if (!eFoto(arquivo)) return false;
      /* Nada foi escolhido ainda para anexar: o nome da foto ali pareceria um arquivo pronto. */
      var nome = document.getElementById(id).form.querySelector("[data-nome-do-arquivo]");
      setTimeout(function () {
        if (nome.textContent !== arquivo.name) return;
        nome.textContent = "Nenhum arquivo escolhido";
        nome.classList.remove("escolhido");
      }, 0);
      if (aberto && (aberto.paginas.length || aberto.preparando)) proximas.push({ id: id, arquivo: arquivo });
      else escolhida(id, arquivo);
      return true;
    },
  };
})(typeof window !== "undefined" ? window : globalThis);
