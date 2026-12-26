// Gera os documentos FICTÍCIOS dos candidatos do certame (diploma e currículo), para a mesa de
// avaliação abrir um arquivo de verdade. Todos levam a marca "DOCUMENTO FICTÍCIO".
// Uso: node tools/documentos.mjs   →  certame/docs/{diploma,curriculo}-C01.pdf …
import fs from 'node:fs'; import path from 'node:path';
import { ROOT, launch } from './lib.mjs';
const elenco = [...fs.readFileSync(path.join(ROOT, 'certame/elenco.py'), 'utf8').matchAll(/\("(C\d\d)", "([^"]+)"/g)].map(m => ({ cod: m[1], nome: m[2] }));
const CURSOS = ['Licenciatura em Pedagogia', 'Licenciatura em Matemática', 'Bacharelado em Administração', 'Tecnologia em Análise e Desenvolvimento de Sistemas', 'Licenciatura em Letras', 'Bacharelado em Engenharia de Produção'];
const marca = '<div style="position:fixed;inset:0;display:grid;place-items:center;font:800 78px Georgia;color:rgba(160,30,30,.11);transform:rotate(-32deg);letter-spacing:.06em">DOCUMENTO FICTÍCIO</div>';
const diploma = (p, i) => `<html><body style="margin:0;font-family:Georgia,serif;color:#1d2b22">${marca}
<div style="margin:38px;border:6px double #1d5b3a;height:1000px;padding:70px 80px;text-align:center;box-sizing:border-box">
<div style="font:700 15px Helvetica;letter-spacing:.3em;color:#1d5b3a">REPÚBLICA DE EXEMPLO</div>
<div style="font:700 34px Georgia;margin-top:18px">UNIVERSIDADE DE EXEMPLO</div>
<div style="font:14px Helvetica;color:#555;margin-top:6px">modelo para demonstração · sem valor legal</div>
<div style="font:700 64px Georgia;letter-spacing:.2em;margin:70px 0 40px;color:#1d5b3a">DIPLOMA</div>
<p style="font-size:21px;line-height:1.7">O Reitor da Universidade de Exemplo, no uso de suas atribuições, confere a</p>
<p style="font:700 40px Georgia;margin:26px 0">${p.nome}</p>
<p style="font-size:21px;line-height:1.7">o grau correspondente ao curso de<br><b>${CURSOS[i % CURSOS.length]}</b>,<br>concluído em ${12 + i % 9} de dezembro de ${2008 + i % 11}.</p>
<div style="display:flex;justify-content:space-around;margin-top:120px;font:14px Helvetica;color:#444"><div style="border-top:1px solid #444;padding-top:8px;width:230px">Reitoria</div><div style="border-top:1px solid #444;padding-top:8px;width:230px">Registro Acadêmico</div></div>
<div style="font:12px Helvetica;color:#777;margin-top:60px">Registro nº ${String(1000 + i * 37)}/EX · Livro ${1 + i % 4} · Folha ${10 + i}</div></div></body></html>`;
const curriculo = (p, i) => `<html><body style="margin:60px 70px;font-family:Helvetica,Arial,sans-serif;color:#1c1c1c">${marca}
<h1 style="font-size:34px;margin:0">${p.nome}</h1><div style="color:#666;margin:6px 0 26px">Currículo resumido · documento fictício, para demonstração</div>
${[['Formação', [`${CURSOS[i % CURSOS.length]} — Universidade de Exemplo, ${2008 + i % 11}`, `Aperfeiçoamento em Educação Profissional (180 h) — Instituto de Exemplo, ${2016 + i % 6}`]],
  ['Experiência docente', [`Docente na educação profissional técnica — ${3 + i % 9} anos`, `Tutoria em cursos a distância — ${1 + i % 5} anos`]],
  ['Produção e extensão', [`${1 + i % 4} trabalhos apresentados em eventos da área`, `Participação em ${1 + i % 3} projetos de extensão`]],
  ['Cursos de curta duração', ['Metodologias ativas (40 h)', 'Avaliação da aprendizagem (30 h)', 'Ambientes virtuais de aprendizagem (60 h)']]]
  .map(([t, ls]) => `<h2 style="font-size:17px;letter-spacing:.08em;text-transform:uppercase;color:#15803d;border-bottom:2px solid #d9eee0;padding-bottom:6px;margin:30px 0 12px">${t}</h2><ul style="font-size:17px;line-height:1.8;margin:0;padding-left:22px">${ls.map(l => `<li>${l}</li>`).join('')}</ul>`).join('')}
</body></html>`;
const dir = path.join(ROOT, 'certame/docs'); fs.mkdirSync(dir, { recursive: true });
const browser = await launch(); const page = await browser.newPage();
for (const [i, p] of elenco.entries()) for (const [tipo, html] of [['diploma', diploma(p, i)], ['curriculo', curriculo(p, i)]]) {
  await page.setContent(html); await page.pdf({ path: path.join(dir, `${tipo}-${p.cod}.pdf`), format: 'A4', printBackground: true });
}
await browser.close(); console.log('documentos:', elenco.length * 2);
