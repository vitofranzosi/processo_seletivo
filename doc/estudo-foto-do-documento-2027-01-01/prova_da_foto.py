"""A foto vira PDF no navegador, e o portal de hoje a aceita (não é teste da suíte).

Copie para `backend/tests/navegador/test_zz_foto.py` e rode com `FOTO_SAIDA=<pasta>` e
`FOTO_SCRIPT=<caminho de foto-em-pdf.js>`. As fotos são geradas pelo próprio navegador: um documento
fictício, com letra de 3 mm, sombra e ruído de câmera.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

expect = pytest.importorskip("playwright.sync_api").expect

from processo_seletivo.inscricoes.models import DocumentoSubmetido, Inscricao  # noqa: E402
from tests.fixtures.jornada_de_inscricao import Pessoa  # noqa: E402
from tests.fixtures.tela_do_navegador import CELULAR, Tela  # noqa: E402

pytestmark = pytest.mark.django_db(transaction=True)
SAIDA = Path(os.environ.get("FOTO_SAIDA", "."))

FOTOGRAFAR = """async ([largura, altura, girada]) => {
  // Doze megapixels: a folha ocupa quase toda a foto, com fundo de mesa, sombra e ruído.
  const t = document.createElement('canvas'); t.width = largura; t.height = altura;
  const p = t.getContext('2d');
  p.fillStyle = '#6b5a48'; p.fillRect(0, 0, largura, altura);
  p.save(); p.translate(largura / 2, altura / 2); p.rotate(0.02);
  const l = largura * 0.9, a = altura * 0.9; p.translate(-l / 2, -a / 2);
  p.fillStyle = '#f6f4ee'; p.fillRect(0, 0, l, a);
  const mm = l / 210; p.fillStyle = '#1a1a1a';
  p.font = `bold ${7 * mm}px serif`; p.fillText('DIPLOMA FICTÍCIO', 45 * mm, 35 * mm);
  p.font = `${3 * mm}px serif`;
  for (let i = 0; i < 55; i++) p.fillText(`Linha ${i + 1}: texto de exemplo em letra pequena, registro 123456-${i}, folha 7, livro 42.`, 20 * mm, (55 + i * 4) * mm);
  p.restore();
  const s = p.createLinearGradient(0, 0, largura, altura); s.addColorStop(0, 'rgba(0,0,0,0)'); s.addColorStop(1, 'rgba(0,0,0,.35)');
  p.fillStyle = s; p.fillRect(0, 0, largura, altura);
  const d = p.getImageData(0, 0, largura, altura);
  for (let i = 0; i < d.data.length; i += 4) { const r = (Math.random() - .5) * 26; d.data[i] += r; d.data[i+1] += r; d.data[i+2] += r; }
  p.putImageData(d, 0, 0);
  const b = await new Promise(f => t.toBlob(f, 'image/jpeg', 0.95));
  let bytes = new Uint8Array(await b.arrayBuffer());
  if (girada) {
    // A marca da câmera: os pontos deitados e "gire 90 graus" (orientação 6) no EXIF.
    const exif = [0xff,0xe1,0,0x22,0x45,0x78,0x69,0x66,0,0,0x4d,0x4d,0,0x2a,0,0,0,8,0,1,1,0x12,0,3,0,0,0,1,0,6,0,0,0,0,0,0];
    const n = new Uint8Array(bytes.length + exif.length); n.set(bytes.slice(0, 2)); n.set(exif, 2); n.set(bytes.slice(2), 2 + exif.length); bytes = n;
  }
  window.fotos = window.fotos || [];
  window.fotos.push(new File([bytes], `foto-${window.fotos.length + 1}.jpg`, {type: 'image/jpeg'}));
  return bytes.length;
}"""

CONVERTER = """async ([maior, qualidade, indices]) => {
  const fotos = indices.map(i => window.fotos[i]); const antes = performance.now();
  window.pdf = await window.fotosEmPdf(fotos, 'diploma.pdf', maior, qualidade);
  return [Math.round(performance.now() - antes), window.pdf.size];
}"""


@pytest.fixture
def tela(navegador, live_server, settings, request):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    atual = Tela(navegador, live_server, request.node.name)
    yield atual
    atual.fechar()
    assert atual.violacoes == [], "a política de conteúdo do portal recusou algo"


def test_foto(tela, selecao):
    pessoa = Pessoa(selecao).ate_abrir()
    pagina = tela._nova(CELULAR)
    pagina.set_default_timeout(60_000)
    cookie = pessoa.client.cookies["sessionid"].value
    pagina.context.add_cookies([{"name": "sessionid", "value": cookie, "url": tela.servidor.url}])
    pagina.goto(f"{tela.servidor.url}/selecoes/inscricoes/{Inscricao.objects.get().pk}/")
    pagina.evaluate(Path(os.environ["FOTO_SCRIPT"]).read_text())
    medidas = []
    fotos = [(3024, 4032, False), (4032, 3024, True), (3024, 4032, False)]
    tamanhos = [pagina.evaluate(FOTOGRAFAR, list(foto)) for foto in fotos]
    for nome, maior, qualidade, indices in (
        ("uma-foto-1600", 1600, 0.75, [0]),
        ("uma-foto-2200", 2200, 0.8, [0]),
        ("girada-pela-camera", 2200, 0.8, [1]),
        ("frente-e-verso", 2200, 0.8, [0, 2]),
    ):
        tempo, tamanho = pagina.evaluate(CONVERTER, [maior, qualidade, indices])
        campo = pagina.locator("#documentos form[data-envio] input[type=file]").first
        campo.evaluate(
            "c => { const d = new DataTransfer(); d.items.add(window.pdf); c.files = d.files;"
            " c.dispatchEvent(new Event('change', {bubbles: true})); }"
        )
        anexar = pagina.locator("#documentos form[data-envio]").first.get_by_role(
            "button", name="Anexar", include_hidden=True
        )
        antes = DocumentoSubmetido.objects.values_list("content_hash", flat=True).first()
        if anexar.count():
            anexar.evaluate("b => b.form.requestSubmit(b)")
        for _ in range(100):
            guardado = DocumentoSubmetido.objects.first()
            if guardado is not None and guardado.content_hash != antes:
                break
            pagina.wait_for_timeout(100)
        caminho = SAIDA / f"{nome}.pdf"
        with guardado.arquivo.open() as arquivo:
            caminho.write_bytes(arquivo.read())
        info = subprocess.run(["pdfinfo", caminho], capture_output=True, text=True, check=True)
        subprocess.run(["pdftoppm", "-r", "110", "-png", caminho, SAIDA / nome], check=True)
        medidas.append(
            {
                "caso": nome,
                "fotos_mb": round(sum(tamanhos[i] for i in indices) / 1e6, 1),
                "pdf_mb": round(tamanho / 1e6, 2),
                "ms": tempo,
                "aceito_pelo_servidor": guardado.tamanho == tamanho,
                "paginas": int(info.stdout.split("Pages:")[1].split()[0]),
                "avisos": info.stderr.strip(),
            }
        )
    (SAIDA / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1))
