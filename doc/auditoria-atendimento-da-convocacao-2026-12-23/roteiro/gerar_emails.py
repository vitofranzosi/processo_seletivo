"""Gera o e-mail proposto pela moldura real das mensagens (inicial.html e estilos.json).

Uso, em backend/: DJANGO_SETTINGS_MODULE=config.settings.test uv run python ../doc/<pasta>/roteiro/gerar_emails.py
Só apresentação: troca frases do modelo de hoje e aplica `correio.estilizar`. Nada é enviado.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, os.getcwd())
import django

django.setup()
from processo_seletivo.shared import correio  # noqa: E402

SAIDA = Path(__file__).resolve().parents[1] / "prototipos"
LINK = "https://gps.exemplo.test/selecoes/inscricoes/…/convocacao"
PUBLICACAO = "https://gps.exemplo.test/selecoes/convocados/…"
BASE = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{assunto}</title></head><body>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#f3f4f2" class="fundo"><tr><td align="center" class="moldura">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" class="cartao">
<tr><td class="faixa" bgcolor="#0b5a2a">&nbsp;</td></tr>
<tr><td class="cabecalho"><p class="marca">Instituto Federal do Espírito Santo</p><p class="unidade">Cefor · Seleções</p></td></tr>
<tr><td class="conteudo"><h1 class="titulo">{titulo}</h1><p class="subtitulo">Processo Seletivo 2027/1 · Curso Técnico em Informática</p>
{abertura}
<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="quadro"><tr><td class="destaque-prazo" bgcolor="#fdf5e5"><p class="rotulo">{rotulo}</p><p class="prazo"><strong>{prazo}</strong></p></td></tr></table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="acao"><tr><td class="botao-celula" bgcolor="#15803d" align="center"><a class="botao" href="#">Ver minha convocação</a></td></tr></table>
<p class="endereco">{link}</p>
<p class="texto">Como entrar: informe o seu e-mail na tela de acesso e digite o código de seis dígitos que enviaremos numa mensagem separada.</p>
<p class="texto">Publicação oficial: <a href="#">1ª publicação de convocados</a>, em 23/12/2026, às 11h15.</p>
<p class="fraco">Este aviso não é a convocação: o prazo corre da publicação oficial, e não do recebimento deste e-mail.</p>
<p class="texto">Em caso de dúvida, fale com selecao@exemplo.test.</p>
<table role="presentation" cellpadding="0" cellspacing="0" border="0" class="seguranca"><tr><td class="seguranca-celula"><p class="rotulo">Para a sua segurança</p><ul class="seguranca-lista"><li class="item">O Ifes não pede senha, pagamento nem documentos por e-mail.</li><li class="item">O código de acesso só chega quando você o pede. Não o repasse a ninguém.</li></ul></td></tr></table>
</td></tr><tr><td class="rodape"><p class="assinatura">Cefor/Ifes — Seleções</p><p class="nota">Esta mensagem é automática; não responda.</p><p class="nota">Você a recebe porque tem uma convocação num processo seletivo em que se inscreveu.</p></td></tr></table></td></tr></table></body></html>"""
EMAILS = {
    "9-email-externo": dict(
        assunto="Ifes · Convocação no Edital 90/2026: prazo até 28/12",
        titulo="Você tem uma convocação no Edital 90/2026",
        abertura='<p class="texto">Para atender, siga o que o Edital indica: esta convocação não pede envio pelo GPS. Na sua área do candidato, você vê o que fazer, o trecho do Edital e o prazo.</p>',
        rotulo="Prazo para atender:",
        prazo="até segunda-feira, 28/12/2026, às 18h00.",
    ),
    "10-email-correcao": dict(
        assunto="Ifes · Convocação corrigida no Edital 90/2026: prazo válido até 30/12",
        titulo="Sua convocação no Edital 90/2026 foi corrigida",
        abertura='<p class="texto">A 2ª publicação de convocados corrige a 1ª, de 23/12/2026, que informava prazo até segunda-feira, 28/12/2026. O prazo que vale é o desta mensagem.</p>',
        rotulo="Prazo válido para atender:",
        prazo="até quarta-feira, 30/12/2026, às 18h00.",
    ),
}
for nome, dados in EMAILS.items():
    html = BASE.format(link=LINK, **dados)
    if "correcao" in nome:
        html = html.replace("1ª publicação de convocados</a>, em 23/12/2026, às 11h15", "2ª publicação de convocados</a>, em 24/12/2026, às 10h00")
    (SAIDA / f"{nome}.html").write_text(correio.estilizar(html))
    print(nome)
