"""Monta `index.html`: as telas de `telas.html` dentro da moldura real da gestão, num arquivo só.

Uso, de qualquer pasta:  python3 montar.py

As folhas de estilo são lidas do produto e embutidas — as sete comuns da gestão, na ordem de
`FOLHAS_DA_GESTAO`, e as das telas que o protótipo imita. Assim o protótipo abre sem servidor, e o
que se vê é o estilo do GPS no dia em que foi montado. O que é só do protótipo tem classe `pt-`.
"""

import base64
from pathlib import Path

AQUI = Path(__file__).resolve().parent
APP = AQUI.parents[2] / "backend" / "processo_seletivo"
ESTATICOS = APP / "interface" / "static" / "interface"

FOLHAS = [
    APP / "shared" / "static" / "shared" / "tokens.css",
    *(
        ESTATICOS / "gestao" / f"{nome}.css"
        for nome in ("base", "moldura", "impressao", "componentes", "formularios", "tabelas", "telas")
    ),
    ESTATICOS / "grupos" / "terminais.css",
    ESTATICOS / "telas" / "andamento.css",
    ESTATICOS / "telas" / "centro.css",
    ESTATICOS / "telas" / "importacao.css",
    ESTATICOS / "telas" / "modelos-de-edital.css",
    ESTATICOS / "telas" / "reprogramacao.css",
]

DO_PROTOTIPO = """
.pt-barra{display:flex;flex-wrap:wrap;align-items:center;gap:.35rem .9rem;
  padding:.45rem 1rem;background:#111827;color:#f9fafb;font:600 .8125rem/1.4 system-ui,sans-serif}
.pt-barra .pt-nome{font-weight:700;letter-spacing:.02em}
.pt-barra a{color:#f9fafb;text-decoration:none;padding:.2rem .55rem;border-radius:999px;border:1px solid #4b5563;font-weight:500}
.pt-barra a:hover,.pt-barra a:focus-visible{background:#374151}
.pt-barra a[aria-current="true"]{background:#f9fafb;color:#111827;border-color:#f9fafb}
.pt-barra .pt-passo{margin-left:auto;font-weight:500;color:#d1d5db}
.pt-ambiente{display:inline-block;padding:.15rem .6rem;border-radius:999px;font:700 .75rem/1.4 system-ui,sans-serif;
  letter-spacing:.04em;text-transform:uppercase}
.pt-ambiente.hml{background:#fef3c7;color:#78350f;border:1px solid #f59e0b}
.pt-ambiente.prd{background:#dcfce7;color:#14532d;border:1px solid #22c55e}
.tela{display:none}
.tela.ativa{display:block}
.pt-nota{margin:2.5rem 0 0;padding:.55rem .9rem;border:1px dashed #9ca3af;border-radius:6px;background:#f9fafb;
  font-size:.875rem;max-width:none}
.pt-nota summary{cursor:pointer;font-weight:600;color:#374151}
.pt-nota p{max-width:none;margin:.5rem 0 0}
.pt-novo,.pt-novo-bloco{outline:2px dashed #b45309;outline-offset:3px}
.pt-novo-bloco{border-radius:4px}
.pt-escolha{margin:1.25rem 0;padding:.6rem 1rem;border:1px dashed #b45309;border-radius:6px;background:#fffbeb}
.pt-escolha p{margin:0 0 .35rem;max-width:none}
.pt-escolha ul{margin:0;padding-left:1.2rem}
.pt-escolha li{margin:.3rem 0}
.pt-pontos{display:grid;gap:.6rem}
.pt-pontos li{max-width:none}
.pt-onde{display:block;color:var(--texto-fraco);font-size:.875rem}
.pt-rodape{display:flex;justify-content:space-between;gap:1rem;margin:1.5rem 0 0;font:500 .8125rem/1.4 system-ui,sans-serif}
.pt-rodape a{color:#374151}
body[data-arquivo="a"] .se-reprogramou,body[data-arquivo="b"] .se-manteve{display:none}
"""

CENARIOS = [
    ("Exportar", ["e1", "e2", "e3"]),
    ("Importar sem incompatibilidades", ["i0", "i1", "i2a", "r2", "r3"]),
    ("Importar com pendências", ["i1", "i2b", "r1", "r2", "r3"]),
    ("Incompatibilidade impeditiva", ["i1", "i2c"]),
    ("Revisão e conclusão", ["r1", "r2", "r3"]),
]

SCRIPT = """
(function () {
  var CENARIOS = %(cenarios)s;
  var AMBIENTES = {
    hml: {rotulo: 'Instalação de homologação', classe: 'hml', unidade: 'Cefor/Ifes'},
    prd: {rotulo: 'Instalação de produção', classe: 'prd', unidade: 'Cefor/Ifes'},
    prd2: {rotulo: 'Instalação de produção', classe: 'prd', unidade: 'Campus Serra/Ifes'}
  };
  var cenario = 0;
  var telas = Array.prototype.slice.call(document.querySelectorAll('.tela'));

  function mostrar(id) {
    var alvo = document.getElementById(id) || telas[0];
    telas.forEach(function (t) { t.classList.toggle('ativa', t === alvo); });
    var amb = AMBIENTES[alvo.dataset.ambiente];
    if (alvo.dataset.ambiente === 'prd' && document.body.dataset.arquivo === 'b') amb = AMBIENTES.prd2;
    var chip = document.querySelector('[data-pt-ambiente]');
    chip.textContent = amb.rotulo; chip.className = 'pt-ambiente ' + amb.classe;
    document.querySelector('[data-pt-unidade]').textContent = amb.unidade;
    var caminho = alvo.dataset.caminho.split(' › ');
    var nav = document.querySelector('.caminho-da-secao');
    nav.innerHTML = '<abbr title="Gestão de Processos Seletivos">GPS</abbr> › ' + caminho.map(function (p, i) {
      return i === caminho.length - 1 ? '<span aria-current="page">' + p + '</span>' : '<a href="#" data-nada>' + p + '</a>';
    }).join(' › ');
    document.title = alvo.dataset.titulo + ' — protótipo do GPS';
    var lista = CENARIOS[cenario][1];
    var pos = lista.indexOf(alvo.id);
    if (pos < 0) {
      CENARIOS.some(function (c, i) { if (c[1].indexOf(alvo.id) >= 0) { cenario = i; return true; } return false; });
      lista = CENARIOS[cenario][1]; pos = lista.indexOf(alvo.id);
    }
    document.querySelectorAll('.pt-barra a[data-cenario]').forEach(function (a) {
      a.setAttribute('aria-current', String(Number(a.dataset.cenario) === cenario));
    });
    document.querySelector('[data-pt-passo]').textContent =
      'tela ' + (pos + 1) + ' de ' + lista.length + ': ' + alvo.dataset.titulo;
    var ant = document.querySelector('[data-pt-anterior]'), prox = document.querySelector('[data-pt-proxima]');
    ant.hidden = pos <= 0; prox.hidden = pos >= lista.length - 1;
    if (!ant.hidden) ant.dataset.ir = lista[pos - 1];
    if (!prox.hidden) prox.dataset.ir = lista[pos + 1];
    if (location.hash !== '#' + alvo.id) history.replaceState(null, '', '#' + alvo.id);
    window.scrollTo(0, 0);
    document.getElementById('conteudo').focus({preventScroll: true});
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest('a,button');
    if (!a) return;
    if (a.hasAttribute('data-nada')) { e.preventDefault(); return; }
    if (a.dataset.cenario !== undefined) {
      e.preventDefault(); cenario = Number(a.dataset.cenario);
      var primeira = CENARIOS[cenario][1][0];
      document.body.dataset.arquivo = cenario === 2 || cenario === 4 ? 'b' : 'a';
      mostrar(primeira); return;
    }
    if (a.dataset.ir) {
      e.preventDefault();
      var destino = a.dataset.ir;
      var atual = document.querySelector('.tela.ativa');
      if (atual.id === 'i2a') document.body.dataset.arquivo = 'a';
      if (atual.id === 'i2b') document.body.dataset.arquivo = 'b';
      if (destino === 'i2b') cenario = 2;
      if (destino === 'i2c') cenario = 3;
      if (destino === 'i2a' && cenario !== 1) cenario = 1;
      if (a.dataset.datas) {
        var marcado = document.querySelector('input[name="' + a.dataset.datas + '"]:checked');
        if (marcado && marcado.value === 'reprogramar') destino = 'r1';
      }
      mostrar(destino);
    }
  });
  window.addEventListener('hashchange', function () { mostrar(location.hash.slice(1)); });
  document.body.dataset.arquivo = 'a';
  mostrar(location.hash.slice(1) || 'e1');
  window.addEventListener('load', function () { setTimeout(function () { window.scrollTo(0, 0); }, 0); });
})();
"""


def _svg(nome):
    dados = (APP / "shared" / "static" / "shared" / "marca" / nome).read_bytes()
    return "data:image/svg+xml;base64," + base64.b64encode(dados).decode()


def main():
    import json

    estilos = "\n".join(f"/* {folha.name} */\n{folha.read_text(encoding='utf-8')}" for folha in FOLHAS)
    moldura = (
        (AQUI / "moldura.html")
        .read_text(encoding="utf-8")
        .replace("{{LOGO}}", _svg("gps.svg"))
        .replace("{{SIMBOLO}}", _svg("gps-simbolo.svg"))
        .replace("{{UNIDADE}}", '<span data-pt-unidade>Cefor/Ifes</span>')
    )
    telas = (AQUI / "telas.html").read_text(encoding="utf-8")
    barra = "".join(
        f'<a href="#{telas_do_cenario[0]}" data-cenario="{indice}">{indice + 1}. {nome}</a>'
        for indice, (nome, telas_do_cenario) in enumerate(CENARIOS)
    )
    script = SCRIPT % {"cenarios": json.dumps(CENARIOS, ensure_ascii=False)}
    pagina = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Protótipo do GPS — exportar e importar Editais</title>
<style>
{estilos}
/* ---- só do protótipo ---- */
{DO_PROTOTIPO}
</style>
</head>
<body>
<div class="pt-barra" role="navigation" aria-label="Cenários do protótipo">
  <span class="pt-nome">Protótipo · exportar e importar Editais</span>
  {barra}
  <span class="pt-passo" data-pt-passo></span>
</div>
<div class="shell">
{moldura}
<div class="area-de-trabalho">
<header class="cabecalho-de-contexto">
  <nav aria-label="Trilha de navegação" class="caminho-da-secao"></nav>
  <span data-pt-ambiente class="pt-ambiente"></span>
</header>
<main id="conteudo" tabindex="-1">
{telas}
<p class="pt-rodape"><a href="#" data-pt-anterior data-ir="">‹ tela anterior do cenário</a>
  <a href="#" data-pt-proxima data-ir="">próxima tela do cenário ›</a></p>
</main>
</div>
</div>
<script>
{script}
</script>
</body>
</html>
"""
    destino = AQUI / "index.html"
    destino.write_text(pagina, encoding="utf-8")
    quantas = telas.count('class="tela"')
    print(f"{destino} — {len(pagina) // 1024} kB, {quantas} telas")


if __name__ == "__main__":
    main()
