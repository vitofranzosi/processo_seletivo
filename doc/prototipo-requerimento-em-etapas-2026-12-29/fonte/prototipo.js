/* O protótipo navegável do Requerimento de Matrícula. Nada é enviado nem gravado: tudo vive na página,
   e recarregar recomeça. As regras de obrigatoriedade são as da 242, e os textos fixos (declaração,
   assinatura, próximo passo), os das telas que existem. */
(function () {
  "use strict";
  var D = window.DADOS;
  var SALARIO = 1621; // valor de exemplo: o GPS não tem o salário mínimo em lugar nenhum
  var CEPS = {
    "29040860": ["Rua Barão de Mauá", "Jucutuquara", "Vitória", "ES"],
    "29100010": ["Avenida Champagnat", "Centro de Vila Velha", "Vila Velha", "ES"],
    "30130010": ["Praça Sete de Setembro", "Centro", "Belo Horizonte", "MG"],
    "29185000": ["", "", "Fundão", "ES"]
  };
  var NACIONALIDADE = [["BRASIL", "Brasileira"], ["EXTERIOR", "Brasileira, nascida no exterior ou naturalizada"], ["ESTRANGEIRA", "Estrangeira"]];
  var SEXO = [["F", "Feminino"], ["M", "Masculino"]];
  var CIVIL = [["S", "Solteiro(a)"], ["C", "Casado(a)"], ["D", "Divorciado(a)"], ["V", "Viúvo(a)"]];
  var COR = ["Branca", "Preta", "Parda", "Amarela", "Indígena", "Prefiro não declarar"].map(function (c) { return [c, c]; });
  var RENDA = ["Até meio salário mínimo", "De meio a 1 salário mínimo", "De 1 a 1,5 salário mínimo", "De 1,5 a 2,5 salários mínimos", "De 2,5 a 3,5 salários mínimos", "Acima de 3,5 salários mínimos", "Prefiro não declarar"].map(function (c) { return [c, c]; });
  var TETOS = [0.5, 1, 1.5, 2.5, 3.5];
  var VINCULO = ["Mãe", "Pai", "Tutor ou tutora", "Guardião ou guardiã"].map(function (c) { return [c, c]; });
  var UFS = D.municipios.map(function (e) { return [e.sigla || e.uf, e.nome]; });
  var PAISES = Object.keys(D.paises).map(function (c) { return [c, D.paises[c]]; });

  // --- Os campos: rótulo, tipo, medida, quando aparece e quando se exige -------------------------
  var brasil = function () { return v("nacionalidade") === "BRASIL" || !v("nacionalidade"); };
  var CAMPOS = {
    nascimento: { r: "Data de nascimento", t: "data", m: "dois", x: 1, e: "Informe a data." },
    nacionalidade: { r: "Nacionalidade", t: "lista", m: "tres", o: NACIONALIDADE, x: 1 },
    pais: { r: "País", t: "lista", m: "dois", o: PAISES, x: 1, se: function () { return v("nacionalidade") === "ESTRANGEIRA"; } },
    uf_natal: { r: "Estado onde nasceu", t: "lista", m: "dois nova-linha", o: UFS, x: 1, se: brasil },
    cidade_natal: { r: "Cidade onde nasceu", t: "cidade", m: "tres", x: brasil, e: "Escolha a cidade." },
    sexo: { r: "Sexo", t: "opcoes", m: "dois", o: SEXO, x: 1 },
    civil: { r: "Estado civil", t: "lista", m: "dois", o: CIVIL, x: 1 },
    cor: { r: "Cor ou raça", t: "lista", m: "dois", o: COR, x: 1 },
    mae: { r: "Nome da mãe", m: "tres" },
    pai: { r: "Nome do pai", m: "tres" },
    rg: { r: "Número do RG", m: "dois" }, rg_orgao: { r: "Órgão emissor", m: "dois" },
    rg_data: { r: "Data de expedição", t: "data", m: "dois" },
    titulo: { r: "Título de eleitor", m: "dois", num: 1 }, zona: { r: "Zona", m: "um metade", num: 1 }, secao: { r: "Seção", m: "um metade", num: 1 },
    resp_nome: { r: "Nome completo", m: "tres", x: 1, e: "Informe o nome." },
    resp_vinculo: { r: "Vínculo com você", t: "lista", m: "dois", o: VINCULO, x: 1 },
    resp_cpf: { r: "CPF", t: "cpf", m: "dois", x: 1, e: "Informe o CPF." },
    resp_telefone: { r: "Telefone", t: "telefone", m: "dois", x: 1, e: "Informe o telefone, com DDD." },
    telefone: { r: "Telefone celular", t: "telefone", m: "dois", x: 1, e: "Informe o telefone, com DDD." },
    cep: { r: "CEP", m: "dois cep", num: 1, x: 1, e: "Informe os oito números do CEP." },
    rua: { r: "Rua ou avenida", m: "tres", x: 1, e: "Informe a rua." },
    numero: { r: "Número", m: "um metade" }, complemento: { r: "Complemento", m: "dois metade" },
    bairro: { r: "Bairro", m: "dois" },
    municipio: { r: "Cidade", m: "dois", x: 1, e: "Informe a cidade." }, uf: { r: "Estado", t: "lista", m: "dois", o: UFS, x: 1 },
    renda: { r: "Quanto a sua família ganha por mês, por pessoa?", t: "lista", m: "tres", o: RENDA, x: 1 },
    atendimento_texto: { r: "De que você precisa?", t: "texto", m: "seis", x: function () { return !!v("atendimento"); }, e: "Conte do que você precisa, ou desmarque a opção acima." }
  };
  var FALTA = "Falta"; // o campo vazio: vai ao lado do rótulo, e não numa frase embaixo
  var PASSOS = {
    pessoais: { nome: "Dados pessoais", campos: ["nascimento", "nacionalidade", "pais", "uf_natal", "cidade_natal", "sexo", "civil", "cor", "mae", "pai", "rg", "rg_orgao", "rg_data", "titulo", "zona", "secao"] },
    responsavel: { nome: "Responsável legal", campos: ["resp_nome", "resp_vinculo", "resp_cpf", "resp_telefone"] },
    contato: { nome: "Contato e endereço", campos: ["telefone", "cep", "rua", "numero", "complemento", "bairro", "municipio", "uf"] },
    renda: { nome: "Renda e atendimento", campos: ["renda", "atendimento_texto"] },
    revisao: { nome: "Conferir e enviar", campos: [] } // e não "Revisão": a inscrição já tem uma
  };

  // --- O estado -------------------------------------------------------------------------------------
  var MARIA = { nome: "Maria da Silva Santos", cpf: "123.456.789-09", email: "maria.santos@exemplo.test" };
  var CHEIO = {
    nascimento: "15/03/1998", nacionalidade: "BRASIL", uf_natal: "ES", cidade_natal: "Vitória", sexo: "F", civil: "S", cor: "Parda",
    mae: "Helena da Silva", telefone: "(27) 99999-0000", cep: "29040-860", rua: "Rua Barão de Mauá", numero: "30", bairro: "Jucutuquara",
    municipio: "Vitória", uf: "ES", renda: RENDA[1][0]
  };
  function parte(nomes) { var s = {}; nomes.forEach(function (n) { if (CHEIO[n]) { s[n] = CHEIO[n]; } }); return s; }
  var CENARIOS = {
    convocacao: { valores: { nascimento: "15/03/1998", telefone: "(27) 99999-0000" } },
    inscricao: { inscricao: true, valores: { nascimento: "15/03/1998", telefone: "(27) 99999-0000" } },
    retomada: { valores: parte(PASSOS.pessoais.campos.concat(["telefone"])), vistos: ["pessoais"], tela: "fora", passo: "contato" },
    atualizacao: { valores: CHEIO, atualizando: true, passo: "revisao", vistos: ["pessoais", "contato", "renda"] },
    menor: { pessoa: { nome: "Caio Prado Nunes", cpf: "529.982.247-25", email: "caio.nunes@exemplo.test" }, curso: "Técnico em Informática para Internet", valores: { nascimento: "10/08/2009", telefone: "(27) 98888-0000" } },
    estrangeiro: { pessoa: { nome: "Sofia Almeida Costa", cpf: "111.444.777-35", email: "sofia.costa@exemplo.test" }, valores: { nascimento: "02/11/1994", telefone: "(27) 97777-0000", nacionalidade: "ESTRANGEIRA", pais: "PT" } }
  };
  var consulta = new URLSearchParams(location.search);
  var E;
  function comecar(cenario) {
    var c = CENARIOS[cenario];
    E = {
      cenario: cenario, c: c, pessoa: c.pessoa || MARIA, curso: c.curso || "Especialização em Tecnologias Educacionais",
      valores: JSON.parse(JSON.stringify(c.valores)), original: JSON.parse(JSON.stringify(c.valores)),
      vistos: (c.vistos || []).slice(), passo: c.passo || "pessoais", tela: c.tela || "formulario",
      salvo: c.vistos && !c.atualizando ? "ontem, às 21h14" : "", erros: {}, editando: "", aceite: false, versao: (E && E.versao) || consulta.get("versao") || "etapas",
      largura: (E && E.largura) || consulta.get("largura") || "padrao"
    };
    document.getElementById("quem-esta").textContent = E.pessoa.nome.replace(/^(\S+).* (\S+)$/, "$1 $2");
    desenhar(true);
  }
  function v(nome) { return E.valores[nome] || ""; }
  function idade() {
    var p = /^(\d\d)\/(\d\d)\/(\d{4})$/.exec(v("nascimento"));
    if (!p) { return null; }
    var hoje = new Date(2026, 11, 29), anos = 2026 - p[3];
    return anos - (hoje < new Date(2026, p[2] - 1, p[1]) ? 1 : 0);
  }
  function menor() { var i = idade(); return i !== null && i < 18; }
  function passos() { return ["pessoais"].concat(menor() ? ["responsavel"] : [], ["contato", "renda", "revisao"]); }
  function cabe(nome) { var c = CAMPOS[nome]; if (/^resp_/.test(nome) && (v("emancipado") || !menor())) { return false; } return !c.se || c.se(); }
  function exigido(nome) { var x = CAMPOS[nome].x; return cabe(nome) && (typeof x === "function" ? x() : !!x); }
  function validar(passo) {
    var erros = {};
    PASSOS[passo].campos.forEach(function (n) {
      var c = CAMPOS[n], valor = v(n).trim();
      if (exigido(n) && !valor) { erros[n] = n === "atendimento_texto" ? c.e : FALTA; }
      if (valor && c.t === "data" && !/^\d\d\/\d\d\/\d{4}$/.test(valor)) { erros[n] = "Escreva dia/mês/ano, como 07/03/1998."; }
      if (valor && c.t === "telefone" && valor.replace(/\D/g, "").length < 10) { erros[n] = "Confira o telefone: DDD e número."; }
      if (n === "cep" && valor && valor.replace(/\D/g, "").length !== 8) { erros[n] = c.e; }
    });
    if (erros.uf_natal) { delete erros.cidade_natal; } // a cidade só se escolhe depois do estado
    if (passo === "contato" && erros.cep) { ["rua", "municipio", "uf"].forEach(function (n) { delete erros[n]; }); }
    return erros;
  }

  // --- As peças ----------------------------------------------------------------------------------------
  function h(t) { return String(t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function opcoes(lista, atual) {
    return '<option value="">Selecione</option>' + lista.map(function (o) {
      return '<option value="' + h(o[0]) + '"' + (o[0] === atual ? " selected" : "") + ">" + h(o[1]) + "</option>";
    }).join("");
  }
  function cidades() {
    var e = D.municipios.filter(function (x) { return (x.sigla || x.uf) === v("uf_natal"); })[0];
    return e ? e.municipios.map(function (m) { var n = m.nome || (Array.isArray(m) ? m[1] : m); return [n, n]; }) : [];
  }
  function campo(nome) {
    var c = CAMPOS[nome], erro = E.erros[nome], valor = v(nome), corpo;
    var rotulo = h(c.r) + (exigido(nome) || nome === "numero" || nome === "atendimento_texto" ? "" : ' <span class="opcional">(opcional)</span>');
    var frase = erro && erro !== FALTA ? '<span class="recusa" id="erro-' + nome + '">' + erro + "</span>" : "";
    if (erro === FALTA) { rotulo += ' <span class="falta" id="erro-' + nome + '">Falta</span>'; }
    var desc = [erro ? "erro-" + nome : "", c.dica ? "dica-" + nome : ""].join(" ").trim();
    var comum = ' id="' + nome + '" name="' + nome + '"' + (erro ? ' aria-invalid="true"' : "") + (desc ? ' aria-describedby="' + desc + '"' : "");
    if (c.t === "opcoes") {
      return '<fieldset class="campo ' + c.m + (erro ? " com-erro" : "") + '" data-campo="' + nome + '"><legend>' + rotulo + '</legend><div class="opcoes">' + c.o.map(function (o, i) {
        return '<label><input type="radio"' + (i ? ' id="' + nome + i + '"' : ' id="' + nome + '"') + ' name="' + nome + '" value="' + o[0] + '"' + (valor === o[0] ? " checked" : "") + ">" + h(o[1]) + "</label>";
      }).join("") + "</div>" + frase + "</fieldset>";
    }
    if (c.t === "cidade" && !brasil()) { corpo = "<input" + comum + ' value="' + h(valor) + '">'; }
    else if (c.t === "cidade") { corpo = "<select" + comum + (v("uf_natal") ? "" : " disabled") + ">" + (v("uf_natal") ? opcoes(cidades(), valor) : '<option value="">Escolha antes o estado</option>') + "</select>"; }
    else if (c.t === "lista") { corpo = "<select" + comum + ">" + opcoes(c.o, valor) + "</select>"; }
    else if (c.t === "texto") { corpo = "<textarea" + comum + ' rows="3">' + h(valor) + "</textarea>"; }
    else {
      corpo = "<input" + comum + ' value="' + h(valor) + '" type="' + (c.t === "telefone" ? "tel" : "text") + '"'
        + (c.t === "data" ? ' inputmode="numeric" maxlength="10" placeholder="dd/mm/aaaa" data-data data-calendario data-minima="1905-01-01" data-maxima="2026-12-28"' : "")
        + (c.t === "telefone" ? " data-telefone" : "") + (c.t === "cpf" ? ' data-cpf inputmode="numeric"' : "") + (c.num ? ' inputmode="numeric"' : "") + ">";
    }
    var medida = nome === "nacionalidade" && cabe("pais") ? "dois" : c.m || "";
    return '<div class="campo ' + medida + (erro ? " com-erro" : "") + '" data-campo="' + nome + '"' + (cabe(nome) ? "" : " hidden") + '><label for="' + nome + '">' + rotulo + "</label>" + corpo
      + frase + (c.dica ? '<span class="dica" id="dica-' + nome + '">' + c.dica + "</span>" : "") + "</div>";
  }
  function linha() { return '<div class="linha">' + Array.prototype.map.call(arguments, campo).join("") + "</div>"; }

  var CORPO = {
    pessoais: function () {
      var docs = ["rg", "rg_orgao", "rg_data", "titulo", "zona", "secao"].some(function (n) { return v(n) || E.erros[n]; });
      return '<p class="ja-se-sabe"><strong>' + h(E.pessoa.nome) + '</strong> <span class="cpf">CPF ' + E.pessoa.cpf + ' · <a href="#" data-nada>Corrigir em Seus dados</a></span></p>'
        + linha("nascimento", "nacionalidade", "pais") + linha("uf_natal", "cidade_natal") + linha("sexo", "civil", "cor") + linha("mae", "pai")
        + '<details class="recolhido"' + (docs ? " open" : "") + '><summary>Informar RG e título de eleitor (opcional)</summary>' + linha("rg", "rg_orgao", "rg_data") + linha("titulo", "zona", "secao") + "</details>";
    },
    responsavel: function () {
      var i = idade();
      return '<p class="explica">Você tem ' + i + " anos. Informe a pessoa adulta que responde por você: ela vai assinar este requerimento depois que você enviar.</p>"
        + '<div class="bloco"' + (v("emancipado") ? " hidden" : "") + ' data-bloco="responsavel">' + linha("resp_nome", "resp_vinculo") + linha("resp_cpf", "resp_telefone") + "</div>"
        + (i >= 16 ? '<label class="marcar"><input type="checkbox" id="emancipado"' + (v("emancipado") ? " checked" : "") + '> Sou uma pessoa emancipada</label><p class="explica">Nesse caso, você responde por si e apresenta a prova da emancipação.</p>' : "");
    },
    contato: function () {
      var aberto = v("cep").replace(/\D/g, "").length === 8;
      return linha("telefone") + '<p class="ja-se-sabe">Os avisos vão para <strong>' + h(E.pessoa.email) + '</strong> · <a href="#" data-nada>Trocar em Sua conta</a></p>'
        + linha("cep") + '<p class="explica" id="aviso-do-cep" role="status">' + (aberto ? "" : "O endereço aparece quando você digitar o CEP.") + "</p>"
        + '<div class="bloco" data-bloco="endereco"' + (aberto ? "" : " hidden") + ">" + linha("rua", "numero", "complemento") + '<p class="explica da-linha">Casa sem número? Escreva s/n.</p>' + linha("bairro", "municipio", "uf") + "</div>";
    },
    renda: function () {
      return linha("renda")
        + '<details class="recolhido" id="calculadora"><summary>Não sabe? Faça a conta aqui</summary><div class="conta"><div class="linha">'
        + '<div class="campo dois"><label for="c-pessoas">Pessoas na casa</label><input id="c-pessoas" inputmode="numeric" maxlength="2"><span class="dica">Conte você, crianças e quem não tem renda.</span></div>'
        + '<div class="campo dois"><label for="c-soma">Renda de todos, somada</label><input id="c-soma" inputmode="numeric" placeholder="R$ 0,00"><span class="dica">Por mês. Não guardamos estes valores.</span></div></div>'
        + '<p class="resultado-da-conta" id="c-resultado" role="status"></p><p id="c-usar" hidden><button type="button" class="secundario" data-usar>Usar esta faixa</button></p></div></details>'
        + '<label class="marcar"><input type="checkbox" id="atendimento"' + (v("atendimento") ? " checked" : "") + '> Preciso de atendimento específico durante o curso</label>'
        + '<p class="explica">Serve para o Ifes se preparar para receber você. Não é a cota para pessoa com deficiência, e não muda a sua classificação.</p>'
        + '<div class="bloco" data-bloco="atendimento"' + (v("atendimento") ? "" : " hidden") + ">" + linha("atendimento_texto") + "</div>";
    },
    revisao: function () { return revisao() + (E.c.atualizando && !mudou() ? "" : declaracao()); }
  };
  function mostrar(nome) {
    var c = CAMPOS[nome], valor = v(nome);
    if (c.o && valor) { c.o.forEach(function (o) { if (o[0] === valor) { valor = o[1]; } }); }
    return valor;
  }
  function resposta(r, valor, nomes) {
    var antes = E.c.atualizando && (nomes || []).some(function (n) { return (E.original[n] || "") !== v(n); });
    if (antes) {
      var agoraVale = E.valores; E.valores = E.original;
      antes = nomes.map(mostrar).filter(function (x) { return x && x !== "1"; }).join(", ") || "não informado"; E.valores = agoraVale;
    }
    return "<div><dt>" + r + "</dt><dd>" + h(valor).replace("@", "@<wbr>") + (antes ? '<span class="mudou">Alterado. Antes: ' + h(antes) + "</span>" : "") + "</dd></div>";
  }
  function revisao() {
    var partes = passos().slice(0, -1).map(function (id) {
      var linhas = [], vazios = [];
      if (id === "pessoais") { linhas.push(resposta("Nome", E.pessoa.nome), resposta("CPF", E.pessoa.cpf)); }
      if (id === "contato") { linhas.push(resposta("E-mail", E.pessoa.email)); }
      if (id === "responsavel" && v("emancipado")) { linhas.push(resposta("Emancipação", "Declarada por você; falta a prova")); }
      PASSOS[id].campos.forEach(function (n) {
        if (!cabe(n) || ["numero", "complemento", "uf_natal", "uf", "pais"].indexOf(n) >= 0) { return; }
        if (n === "atendimento_texto") { linhas.push(resposta("Atendimento específico", v("atendimento") ? v(n) : "Não preciso", [n, "atendimento"])); return; }
        if (!v(n)) { vazios.push({ rg: "RG", titulo: "título de eleitor", mae: "nome da mãe", pai: "nome do pai", cidade_natal: "cidade onde nasceu" }[n]); return; }
        if (n === "rua") { linhas.push(resposta("Endereço", [v("rua"), v("numero") || "sem número", v("complemento")].filter(Boolean).join(", "), ["rua", "numero", "complemento"])); }
        else if (n === "municipio") { linhas.push(resposta("Cidade", v("municipio") + "/" + v("uf"), ["municipio", "uf"])); }
        else if (n === "cidade_natal") { linhas.push(resposta("Nasceu em", v(n) + (brasil() ? "/" + v("uf_natal") : ""), [n, "uf_natal"])); }
        else if (n === "nacionalidade" && v("pais")) { linhas.push(resposta("Nacionalidade", mostrar(n) + ": " + mostrar("pais"), [n, "pais"])); }
        else if (n === "cep") { linhas.push(resposta("CEP", v(n).replace(/\D/g, "").replace(/^(\d{5})/, "$1-"), [n])); }
        else { linhas.push(resposta(n === "renda" ? "Renda por pessoa" : CAMPOS[n].r, mostrar(n), [n])); }
      });
      return '<section class="parte" aria-labelledby="r-' + id + '"><div class="cabeca-da-parte"><h3 id="r-' + id + '">' + PASSOS[id].nome + '</h3><button type="button" class="discreto" data-editar="' + id + '" aria-label="Editar ' + PASSOS[id].nome.toLowerCase() + '">Editar</button></div><dl class="respostas">' + linhas.join("") + "</dl>"
        + (vazios.filter(Boolean).length && id !== "contato" ? '<p class="nao-informados">Não informado: ' + vazios.filter(Boolean).join(", ") + ".</p>" : "") + "</section>";
    });
    // O que a página antiga mostrava em "O que já sabemos", antes de a pessoa começar (FR-380 da 029).
    partes.push('<section class="parte" aria-labelledby="r-inscricao"><div class="cabeca-da-parte"><h3 id="r-inscricao">Sua inscrição</h3></div><dl class="respostas">' + resposta("Concorrência", "Ampla concorrência") + (E.c.inscricao ? "" : resposta("Protocolo", "INS-2026-0601")) + "</dl></section>");
    return partes.join("");
  }
  function declaracao() {
    return '<section class="parte" aria-label="Declaração"><p class="declaracao">Declaro, sob as penas da Lei, que as informações fornecidas são verdadeiras.</p>'
      + '<p class="papel"><input type="checkbox" id="aceite"' + (E.aceite ? " checked" : "") + (E.erros.aceite ? ' aria-invalid="true" aria-describedby="erro-aceite"' : "") + '><label for="aceite">Li e aceito a declaração.</label></p>'
      + (E.erros.aceite ? '<p class="recusa" id="erro-aceite">' + E.erros.aceite + "</p>" : "") + "</section>";
  }

  // --- As telas --------------------------------------------------------------------------------------------
  var INSCRICAO = ["Seus dados e documentos", "Revisão", "Comprovante"];
  function barra(nomes, atual, rotulo, classe) {
    return '<nav class="etapas ' + (classe || "") + '" aria-label="' + rotulo + '"><ol>' + nomes.map(function (n, i) {
      var s = i < atual ? "concluida" : i === atual ? "atual" : "pendente";
      return '<li class="' + s + '"' + (i === atual ? ' aria-current="step"' : "") + '><span class="numero" aria-hidden="true">' + (i < atual ? "✓" : i + 1) + '</span><span class="rotulo">' + n + "</span>" + (i === atual ? '<span class="posicao">Etapa ' + (i + 1) + " de " + nomes.length + "</span>" : "") + "</li>";
    }).join("") + "</ol></nav>";
  }
  function nomesDosPassos() { return passos().map(function (p) { return PASSOS[p].nome; }); }
  function cabeca() {
    var volta = E.c.inscricao ? "Voltar à sua inscrição" : "Voltar à convocação";
    return '<div class="cabeca-do-requerimento"><p class="voltar"><a href="#" data-sair>← ' + volta + "</a></p><h1>" + (E.c.atualizando ? "Atualizar o Requerimento de Matrícula" : "Requerimento de Matrícula") + '</h1><p class="sub">' + E.curso + " · Edital 01/2026</p>"
      + (E.c.atualizando ? '<p class="prazo">Você enviou em 20/12/2026. Mude o que precisar: até você enviar a atualização, vale o que já enviou.</p>' : '<p class="prazo prazo-de-envio">Envie até <strong>' + (E.c.inscricao ? "10/01/2027, às 23h59" : "03/01/2027, às 16h49") + "</strong></p>") + "</div>";
  }
  function progresso() {
    var i = passos().indexOf(E.passo), nomes = nomesDosPassos();
    if (E.editando || E.c.atualizando) { return ""; }
    if (E.c.inscricao) {
      return '<ol class="trilha" aria-label="Partes do Requerimento">' + nomes.map(function (n, k) { return '<li class="' + (k === i ? "atual" : "") + '"' + (k === i ? ' aria-current="step"' : "") + ">" + n + "</li>"; }).join("") + "</ol>"
        + (i < nomes.length - 1 ? '<p class="so-no-celular posicao-no-celular">Depois desta parte: ' + nomes.slice(i + 1).join(", ") + ".</p>" : '<p class="so-no-celular posicao-no-celular">Última parte.</p>');
    }
    return barra(nomes, i, "Etapas do Requerimento", "compacta") + '<p class="so-no-celular posicao-no-celular">Etapa ' + (i + 1) + " de " + nomes.length + "</p>";
  }
  function trilho() {
    if (E.largura !== "coluna" || E.editando || E.c.atualizando) { return ""; }
    var i = passos().indexOf(E.passo);
    return '<section class="passos-da-convocacao" aria-label="Partes do Requerimento"><h2>' + (E.c.inscricao ? "Partes do Requerimento" : "Etapa " + (i + 1) + " de " + passos().length) + "</h2><ol>" + nomesDosPassos().map(function (n, k) {
      return '<li class="' + (k < i ? "feito" : k === i ? "agora" : "") + '"' + (k === i ? ' aria-current="step"' : "") + "><strong>" + n + '</strong> <span class="estado">' + (k < i ? "Salvo" : k === i ? "Agora" : "Depois") + "</span></li>";
    }).join("") + "</ol></section>";
  }
  function salvo() {
    if (E.c.atualizando) { return ""; }
    return E.salvo ? '<p class="salvo feito" role="status">✓ Salvo ' + E.salvo + ".</p>" : '<p class="salvo">Suas respostas são salvas quando você continua.</p>';
  }
  function faltam() {
    var n = Object.keys(E.erros).length;
    return '<p class="faltam" id="faltam" role="alert"' + (n ? "" : " hidden") + ">" + (n === 1 ? "Falta 1 resposta nesta parte." : "Faltam " + n + " respostas nesta parte.") + "</p>";
  }
  function acoes() {
    var i = passos().indexOf(E.passo), ultimo = E.passo === "revisao";
    if (E.editando) { return faltam() + '<div class="acoes-do-passo"><button type="button" class="principal" data-continuar>' + (E.c.atualizando ? "Concluir a mudança" : "Salvar e conferir") + "</button></div>" + (E.c.atualizando ? '<p class="salvo">Só passa a valer quando você enviar a atualização, na próxima tela.</p>' : ""); }
    if (E.c.atualizando) {
      if (!mudou()) { return '<div class="acoes-do-passo"><button type="button" class="secundario" data-sair>Está tudo certo, voltar</button></div><p class="salvo">Para corrigir alguma coisa, use Editar.</p>'; }
      return '<div class="acoes-do-passo"><button type="button" class="principal" data-enviar>Enviar atualização</button><button type="button" class="discreto" data-sair>Desistir da mudança</button></div><p class="salvo">Até você enviar, vale o que enviou em 20/12/2026.</p>';
    }
    return (ultimo ? "" : faltam()) + '<div class="acoes-do-passo">' + (ultimo ? '<button type="button" class="principal" data-enviar>Enviar requerimento</button>' : '<button type="button" class="principal" data-continuar>Continuar</button>')
      + (i > 0 ? '<button type="button" class="discreto" data-voltar>Voltar</button>' : "") + '<button type="button" class="discreto" data-sair>Salvar e sair</button></div>' + salvo();
  }
  function mudou() { return Object.keys(CAMPOS).concat("atendimento").some(function (n) { return (E.original[n] || "") !== v(n); }); }
  function painel(id) {
    var titulo = id === "revisao" ? (E.c.atualizando ? (mudou() ? "Confira a atualização" : "O que você enviou") : "Confira antes de enviar") : PASSOS[id].nome;
    return '<section class="painel passo" data-passo="' + id + '" aria-labelledby="t-' + id + '"><h2 id="t-' + id + '" tabindex="-1">' + titulo + "</h2>" + CORPO[id]() + "</section>";
  }
  function ajuda() { return '<p class="ajuda-no-fim">Precisa de ajuda? <a href="#" data-nada>atendimento@exemplo.test</a></p>'; }
  function caixaDeFaltas() {
    var n = Object.keys(E.erros).length;
    if (!n) { return ""; }
    var partes = passos().slice(0, -1).map(function (p) { return [p, PASSOS[p].campos.filter(function (c) { return E.erros[c]; }).length]; }).filter(function (x) { return x[1]; });
    return '<div class="erro" id="faltas-da-pagina" role="alert" tabindex="-1"><p><strong>O requerimento ainda não foi enviado.</strong> ' + (n === 1 ? "Falta 1 resposta" : "Faltam " + n + " respostas") + ": " + partes.map(function (x) { return '<a href="#t-' + x[0] + '">' + PASSOS[x[0]].nome + "</a> (" + x[1] + ")"; }).join(", ") + (E.erros.aceite ? (partes.length ? " e a declaração" : "a declaração") : "") + ".</p></div>";
  }
  function atualizarAsFaltas() { var c = document.getElementById("faltas-da-pagina"); if (c) { c.outerHTML = caixaDeFaltas(); } }
  var TELAS = {
    formulario: function () {
      var global = E.c.inscricao ? barra(INSCRICAO, 0, "Etapas da inscrição") : "";
      if (E.versao === "unica") {
        return global + cabeca() + caixaDeFaltas()
          + passos().slice(0, -1).map(painel).join("") + '<section class="painel passo"><h2>Declaração</h2>' + declaracao() + "</section>"
          + '<div class="acoes-do-passo"><button type="button" class="principal" data-enviar>' + (E.c.atualizando ? "Enviar atualização" : "Enviar requerimento") + '</button><button type="button" class="discreto" data-sair>' + (E.c.atualizando ? "Cancelar" : "Salvar e sair") + "</button></div>" + (E.salvo || E.c.atualizando ? salvo() : '<p class="salvo">Use Salvar e sair para continuar depois.</p>');
      }
      return global + cabeca() + '<div class="' + (E.largura === "coluna" ? "em-coluna" : "") + '"><div>' + progresso() + painel(E.passo) + acoes() + ajuda() + "</div>" + trilho() + "</div>";
    },
    fora: function () {
      var i = passos().indexOf(E.passo), comecou = E.vistos.length || E.salvo, resta = passos().length - i;
      if (E.c.inscricao) {
        return barra(INSCRICAO, 0, "Etapas da inscrição") + '<h1>Sua inscrição</h1><p class="sub">' + E.curso + ' · Edital 01/2026</p><section class="painel"><h2>Requerimento de Matrícula</h2><p>' + (comecou ? "Você parou em <strong>" + PASSOS[E.passo].nome + "</strong>. O que respondeu antes está salvo." : "Ainda não preenchido.") + ' A inscrição só pode ser enviada depois dele.</p><p><button type="button" class="secundario" data-continuar-de-fora>' + (comecou ? "Continuar o requerimento" : "Preencher o requerimento") + "</button></p></section>";
      }
      return '<div class="paginas-de-volta"><div class="cartao-do-prazo"><p class="rotulo-do-prazo">Prazo desta convocação</p><p class="data-do-prazo">até 03/01/2027, às 16h49</p><p class="contagem-do-prazo">domingo · faltam 5 dias</p></div><section class="o-que-fazer"><p class="rotulo-do-passo">Seu próximo passo</p><h2>' + (E.c.atualizando ? "Nada a fazer agora" : comecou ? "Terminar o Requerimento de Matrícula" : "Preencher o Requerimento de Matrícula") + "</h2><p>"
        + (E.c.atualizando ? "Vale o que você enviou em 20/12/2026." : comecou ? "Você parou em <strong>" + PASSOS[E.passo].nome + "</strong>. O que respondeu antes está salvo, e " + (resta === 1 ? "falta só a revisão" : "faltam " + resta + " etapas") + "." : "São " + passos().length + " etapas curtas, e dá para parar no meio.")
        + '</p><p class="acao-da-chamada"><button type="button" class="principal" data-continuar-de-fora>' + (E.c.atualizando ? "Conferir e atualizar" : comecou ? "Continuar" : "Começar") + "</button></p></section></div>";
    },
    enviado: function () {
      var resp = menor(), corpo;
      if (E.c.inscricao) { corpo = '<section class="o-que-fazer"><p class="rotulo-do-passo">Seu próximo passo</p><h2>Enviar a sua inscrição</h2><p>O requerimento é parte dela, e <strong>a inscrição ainda não foi enviada</strong>.</p><p class="acao-da-chamada"><button type="button" class="principal" data-nada>Revisar e enviar a inscrição</button></p></section>'; }
      else if (resp) {
        corpo = '<section class="o-que-fazer"><p class="rotulo-do-passo">Seu próximo passo</p><h2>' + (v("emancipado") ? "Enviar a prova da emancipação" : "Pedir a assinatura de " + h(v("resp_nome").split(" ")[0] || "quem responde por você")) + "</h2><p>" + (v("emancipado") ? "Pode ser a escritura pública ou a sentença do juiz." : "Baixe o requerimento, peça a assinatura e envie o PDF pela página da convocação, até 03/01/2027, às 16h49.") + '</p><p class="acao-da-chamada"><button type="button" class="principal" data-nada>' + (v("emancipado") ? "Enviar a prova" : "Baixar o requerimento para assinar") + "</button></p></section>";
      } else {
        corpo = '<section class="o-que-fazer nada-a-fazer"><p class="rotulo-do-passo">O que vem agora</p><h2>É a vez da comissão</h2><p>Ela confere o que você enviou e registra o resultado na página da sua convocação. Você não precisa fazer mais nada por enquanto.</p><p class="acao-da-chamada"><button type="button" class="principal" data-nada>Ver minha convocação</button></p></section>';
      }
      return (E.c.inscricao ? barra(INSCRICAO, 0, "Etapas da inscrição") : "") + '<div class="paginas-de-volta"><div class="confirmacao-do-envio" tabindex="-1" id="confirmacao"><p><strong>✓ ' + (E.c.atualizando ? "Atualização enviada." : (resp ? h(E.pessoa.nome.split(" ")[0]) + ", recebemos o seu requerimento. Falta " + (v("emancipado") ? "a prova da emancipação." : "a assinatura.") : "Pronto, " + h(E.pessoa.nome.split(" ")[0]) + ". Seu Requerimento de Matrícula foi enviado.")) + "</strong></p><p>Enviado em 29/12/2026, às 17h52" + (E.c.atualizando ? ". O que você enviou antes continua registrado" : "") + ".</p></div>" + corpo + '<details class="recolhido"><summary>Ver o que enviei</summary>' + revisao().replace(/<button[^>]*data-editar.*?<\/button>/g, "") + "</details>" + (E.c.inscricao ? "" : '<p class="explica">Se algo mudar, você pode atualizar o requerimento enquanto a convocação estiver aberta.</p>') + "</div>" + ajuda();
    }
  };
  function desenhar(topo, foco) {
    var main = document.getElementById("conteudo");
    document.querySelectorAll("dialog.calendario").forEach(function (d) { d.remove(); });
    main.innerHTML = TELAS[E.tela]();
    document.body.classList.toggle("limpo", consulta.has("limpo"));
    ["cenario", "versao", "largura"].forEach(function (n) { document.getElementById("p-" + n).value = E[n]; });
    ["data", "telefone", "cpf"].forEach(function (n) { new Function(D.scripts[n])(); });
    if (topo) {
      // Da segunda etapa em diante a página volta ao começo do progresso, e não ao cabeçalho: o que
      // a pessoa precisa ver é a etapa nova.
      var alvo = E.tela === "formulario" && E.vistos.length && main.querySelector(".etapas.compacta,.trilha,.painel");
      window.scrollTo(0, 0);
      if (alvo && window.innerWidth < 640 && foco) { window.scrollTo(0, alvo.getBoundingClientRect().top + window.scrollY - 12); }
    }
    if (foco) { var f = document.querySelector(foco); if (f) { f.focus({ preventScroll: foco.charAt(1) === "t" }); } }
  }

  // --- O que acontece -------------------------------------------------------------------------------------------
  function agora() { E.salvo = "às 17h" + (32 + E.vistos.length * 3); }
  function primeiroErro() { var n = Object.keys(E.erros)[0]; return n ? "#" + n : ""; }
  function irPara(passo) { E.passo = passo; E.erros = {}; desenhar(true, "#t-" + passo); }
  function continuar() {
    E.erros = validar(E.passo);
    if (Object.keys(E.erros).length) { desenhar(false, primeiroErro()); return; }
    if (E.vistos.indexOf(E.passo) < 0) { E.vistos.push(E.passo); }
    if (!E.c.atualizando) { agora(); }
    if (E.editando) {
      // Editar pode abrir uma parte nova: quem corrige a data e fica menor precisa do responsável.
      E.editando = "";
      var falta = passos().slice(0, -1).filter(function (p) { return Object.keys(validar(p)).length; })[0];
      if (falta) { E.editando = falta; irPara(falta); return; }
      irPara("revisao"); return;
    }
    irPara(passos()[passos().indexOf(E.passo) + 1]);
  }
  function enviar() {
    E.erros = {};
    passos().slice(0, -1).forEach(function (p) { Object.assign(E.erros, validar(p)); });
    if (E.versao !== "unica" && Object.keys(E.erros).length) {
      var p = passos().filter(function (x) { return Object.keys(validar(x)).length; })[0];
      E.editando = p; E.passo = p; E.erros = validar(p); desenhar(true, primeiroErro()); return;
    }
    if (E.c.atualizando && !mudou()) { return; }
    if (!E.aceite) { E.erros.aceite = "Marque a caixa para aceitar a declaração."; }
    if (Object.keys(E.erros).length) { desenhar(false, E.versao === "unica" ? ".erro" : "#aceite"); if (E.versao === "unica") { window.scrollTo(0, 0); } return; }
    E.tela = "enviado"; desenhar(true, "#confirmacao");
  }
  function digitarCep() {
    var n = v("cep").replace(/\D/g, ""), bloco = document.querySelector("[data-bloco=endereco]"), aviso = document.getElementById("aviso-do-cep");
    if (n.length !== 8) { return; }
    var achado = CEPS[n];
    bloco.hidden = false;
    if (achado) { ["rua", "bairro", "municipio", "uf"].forEach(function (c, i) { if (achado[i]) { E.valores[c] = achado[i]; var el = document.getElementById(c); el.value = achado[i]; limpar(c); } }); }
    aviso.textContent = achado ? (achado[0] ? "Endereço encontrado. Falta o número." : "Encontramos a cidade. Escreva a rua.") : "Não encontramos este CEP. Escreva o endereço: isso não impede o envio.";
    document.getElementById(achado && achado[0] ? "numero" : "rua").focus();
  }
  function limpar(nome) {
    if (!E.erros[nome]) { return; }
    delete E.erros[nome];
    var caixa = document.querySelector('[data-campo="' + nome + '"]'), frase = document.getElementById("erro-" + nome);
    if (caixa) { caixa.classList.remove("com-erro"); }
    if (frase) { frase.remove(); }
    atualizarAsFaltas();
    var f = document.getElementById("faltam"), n = Object.keys(E.erros).length;
    if (f) { f.hidden = !n; f.textContent = n === 1 ? "Falta 1 resposta nesta parte." : "Faltam " + n + " respostas nesta parte."; }
  }
  function conta() {
    var pessoas = parseInt(document.getElementById("c-pessoas").value, 10), campoDaSoma = document.getElementById("c-soma");
    var centavos = parseInt(campoDaSoma.value.replace(/\D/g, "") || "0", 10);
    campoDaSoma.value = centavos ? (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }) : "";
    var saida = document.getElementById("c-resultado"), usar = document.getElementById("c-usar");
    if (!pessoas || !centavos) { saida.textContent = ""; usar.hidden = true; return; }
    var cada = centavos / 100 / pessoas, k = 0;
    while (k < TETOS.length && cada > TETOS[k] * SALARIO) { k += 1; }
    saida.textContent = cada.toLocaleString("pt-BR", { style: "currency", currency: "BRL" }) + " por pessoa: " + RENDA[k][0].toLowerCase() + ".";
    usar.hidden = false; usar.dataset.faixa = RENDA[k][0];
  }
  function mudar(ev) {
    var a = ev.target, n = a.name || a.id;
    if (a.id === "c-pessoas" || a.id === "c-soma") { conta(); return; }
    if (a.id === "aceite") { E.aceite = a.checked; delete E.erros.aceite; var f = document.getElementById("erro-aceite"); if (f) { f.remove(); } atualizarAsFaltas(); return; }
    if (a.id === "emancipado" || a.id === "atendimento") {
      E.valores[a.id] = a.checked ? "1" : "";
      var b = document.querySelector("[data-bloco=" + (a.id === "emancipado" ? "responsavel" : "atendimento") + "]");
      b.hidden = a.id === "emancipado" ? a.checked : !a.checked;
      if (a.id === "atendimento" && a.checked) { document.getElementById("atendimento_texto").focus(); }
      return;
    }
    if (!CAMPOS[n]) { return; }
    var eraMenor = menor();
    E.valores[n] = a.value; limpar(n);
    if (n === "cep" && ev.type === "input") { digitarCep(); }
    if (ev.type === "change" && (n === "nacionalidade" || n === "uf_natal")) {
      if (n === "uf_natal" || !brasil()) { E.valores.cidade_natal = ""; }
      if (!brasil()) { E.valores.uf_natal = ""; }
      // No lugar, e sem mexer no cursor: quem escolhe o estado pelo teclado digita o nome dele, e cada
      // letra já é uma mudança. Levar o cursor à cidade partia a palavra ao meio.
      ["pais", "uf_natal"].forEach(function (c) { document.querySelector('[data-campo="' + c + '"]').hidden = !cabe(c); });
      document.querySelector('[data-campo="nacionalidade"]').className = "campo " + (cabe("pais") ? "dois" : "tres");
      if (n === "nacionalidade") { document.getElementById("uf_natal").value = v("uf_natal"); if (!cabe("pais")) { E.valores.pais = ""; document.getElementById("pais").value = ""; } }
      document.querySelector('[data-campo="cidade_natal"]').outerHTML = campo("cidade_natal");
    } else if (n === "nascimento" && menor() !== eraMenor) { desenhar(false, "#nascimento"); }
  }
  var principal = document.getElementById("conteudo");
  principal.addEventListener("input", mudar);
  principal.addEventListener("change", mudar);
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest("a,button");
    if (!a) { return; }
    var d = a.dataset;
    if (a.getAttribute("href") === "#" || d.nada !== undefined) { ev.preventDefault(); }
    if (d.continuar !== undefined) { continuar(); }
    else if (d.voltar !== undefined) { agora(); irPara(passos()[passos().indexOf(E.passo) - 1]); }
    else if (d.sair !== undefined) { ev.preventDefault(); if (!E.c.atualizando) { agora(); } else { E.valores = JSON.parse(JSON.stringify(E.original)); } E.tela = "fora"; desenhar(true); }
    else if (d.continuarDeFora !== undefined) { E.tela = "formulario"; desenhar(true, "#t-" + E.passo); }
    else if (d.editar) { E.editando = d.editar; irPara(d.editar); }
    else if (d.enviar !== undefined) { enviar(); }
    else if (d.usar !== undefined) { E.valores.renda = document.getElementById("c-usar").dataset.faixa; document.getElementById("renda").value = v("renda"); limpar("renda"); document.getElementById("calculadora").open = false; document.getElementById("renda").focus(); }
  });
  principal.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter" && /^(INPUT|SELECT)$/.test(ev.target.tagName) && ev.target.type !== "checkbox") { ev.preventDefault(); }
  });
  document.getElementById("p-cenario").addEventListener("change", function () { comecar(this.value); });
  document.getElementById("p-recomecar").addEventListener("click", function () { comecar(E.cenario); });
  ["versao", "largura"].forEach(function (n) { document.getElementById("p-" + n).addEventListener("change", function () { E[n] = this.value; desenhar(true); }); });
  comecar(CENARIOS[consulta.get("cenario")] ? consulta.get("cenario") : "convocacao");
})();
