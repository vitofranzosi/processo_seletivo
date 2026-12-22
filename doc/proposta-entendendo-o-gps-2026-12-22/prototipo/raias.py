"""Gera os três diagramas de raias do protótipo e os grava em index.html, entre as marcas.

    python3 doc/proposta-entendendo-o-gps-2026-12-22/prototipo/raias.py

Por que um gerador, e não SVG à mão: são trinta caixas e quase quarenta setas, e a coordenada
escrita à mão é a que fica errada quando um passo entra no meio. Aqui o diagrama é uma lista —
raias, passos na ordem, voltas —, e a geometria sai dela. O SVG usa as classes da folha da
Documentação (`cx`, `rt`, `li`), de modo que o tema escuro vem de graça, e não leva `style=""`:
a Documentação é servida sob `style-src 'self'`.

Cada passo cita, no comentário, onde o código confirma quem o pratica. A tabela inteira, com
arquivo e linha, está em ../validacao.md.
"""

import html
import re
from pathlib import Path

AQUI = Path(__file__).parent

ROTULO, COLUNA, RAIA, CAIXA_L, CAIXA_A, FAIXA = 158, 116, 86, 98, 56, 30


def _caixa(coluna, raia):
    x = ROTULO + coluna * COLUNA + (COLUNA - CAIXA_L) / 2
    y = FAIXA + raia * RAIA + (RAIA - CAIXA_A) / 2
    return x, y


def _texto(x, y, linhas, classe, passo=14):
    inicio = y - (len(linhas) - 1) * passo / 2
    return "".join(
        f'<text class="{classe}" x="{x:.0f}" y="{inicio + i * passo:.0f}" text-anchor="middle" '
        f'dominant-baseline="central">{html.escape(linha)}</text>'
        for i, linha in enumerate(linhas)
    )


def desenhar(titulo, fases, raias, passos, voltas):
    """`passos`: (raia, texto com | nas quebras, classe); a coluna é a posição na lista."""
    largura = ROTULO + len(passos) * COLUNA
    altura = FAIXA + len(raias) * RAIA
    s = [f'<svg viewBox="0 0 {largura} {altura}" role="img" aria-label="{html.escape(titulo)}">']
    # As raias, com o nome à esquerda.
    for i, (nome, sub) in enumerate(raias):
        y = FAIXA + i * RAIA
        s.append(
            f'<rect class="{"raia-par" if i % 2 == 0 else "raia-impar"}" x="0" y="{y}" '
            f'width="{largura}" height="{RAIA}"/>'
        )
        linhas = sub.split("|") if sub else []
        topo = y + RAIA / 2 - len(linhas) * 6.5
        s.append(
            f'<text class="raia-nome" x="12" y="{topo:.0f}" dominant-baseline="central">'
            f"{html.escape(nome)}</text>"
        )
        for j, linha in enumerate(linhas):
            s.append(
                f'<text class="raia-sub" x="12" y="{topo + 16 + j * 13:.0f}" '
                f'dominant-baseline="central">{html.escape(linha)}</text>'
            )
    s.append(f'<line class="raia-linha" x1="{ROTULO}" y1="{FAIXA}" x2="{ROTULO}" y2="{altura}"/>')
    # A faixa das fases do Centro de Controle, no alto.
    coluna = 0
    for nome, quantas in fases:
        x = ROTULO + coluna * COLUNA
        s.append(
            f'<rect class="cx-a" x="{x + 3}" y="4" width="{quantas * COLUNA - 6}" '
            f'height="{FAIXA - 10}" rx="6"/>'
        )
        s.append(_texto(x + quantas * COLUNA / 2, 4 + (FAIXA - 10) / 2, [nome], "rt rt-t"))
        coluna += quantas
    # As setas vêm antes das caixas: a ponta encosta na borda, e a caixa cobre o resto.
    for i in range(len(passos) - 1):
        ax, ay = _caixa(i, passos[i][0])
        bx, by = _caixa(i + 1, passos[i + 1][0])
        x1, y1, x2, y2 = ax + CAIXA_L, ay + CAIXA_A / 2, bx - 2, by + CAIXA_A / 2
        meio = x1 + (x2 - x1) / 2
        d = (
            f"M{x1:.0f},{y1:.0f} H{x2:.0f}"
            if y1 == y2
            else f"M{x1:.0f},{y1:.0f} H{meio:.0f} V{y2:.0f} H{x2:.0f}"
        )
        s.append(f'<path class="li-f" d="{d}" marker-end="url(#seta-f)"/>')
    for de, para, rotulo in voltas:
        ax, ay = _caixa(de, passos[de][0])
        bx, by = _caixa(para, passos[para][0])
        acx, bcx = ax + CAIXA_L / 2, bx + CAIXA_L / 2
        if passos[de][0] > passos[para][0]:  # o destino está numa raia acima
            via, fim = by + CAIXA_A + 9, by + CAIXA_A + 2
            d = f"M{acx:.0f},{ay:.0f} V{via:.0f} H{bcx:.0f} V{fim:.0f}"
        elif passos[de][0] < passos[para][0]:
            via, fim = by - 9, by - 2
            d = f"M{acx:.0f},{ay + CAIXA_A:.0f} V{via:.0f} H{bcx:.0f} V{fim:.0f}"
        else:  # mesma raia: por cima das caixas
            via, fim = ay - 9, by - 2
            d = f"M{acx:.0f},{ay:.0f} V{via:.0f} H{bcx:.0f} V{fim:.0f}"
        s.append(f'<path class="li-volta" d="{d}" marker-end="url(#seta-volta)"/>')
        meio, larg = (acx + bcx) / 2, len(rotulo) * 5.6 + 10
        # O fundo do rótulo é o da raia em que a linha corre: branco na raia cinza vira remendo.
        fundo = "raia-par" if passos[para][0] % 2 == 0 else "raia-impar"
        s.append(
            f'<rect class="{fundo}" x="{meio - larg / 2:.0f}" y="{via - 8:.0f}" '
            f'width="{larg:.0f}" height="16" rx="3"/>'
        )
        s.append(_texto(meio, via, [rotulo], "rt-volta"))
    for i, (raia, texto, classe) in enumerate(passos):
        x, y = _caixa(i, raia)
        s.append(
            f'<rect class="{classe}" x="{x:.0f}" y="{y:.0f}" width="{CAIXA_L}" '
            f'height="{CAIXA_A}" rx="8"/>'
        )
        s.append(_texto(x + CAIXA_L / 2, y + CAIXA_A / 2, texto.split("|"), "rt"))
        s.append(f'<circle class="passo-n-fundo" cx="{x + 3:.0f}" cy="{y + 3:.0f}" r="9"/>')
        s.append(_texto(x + 3, y + 3, [str(i + 1)], "passo-n"))
    s.append("</svg>")
    return "\n".join(s)


GESTAO, PUBLICA, CANDIDATO, SE_DECLARA = "cx", "cx-z", "cx-v", "cx-opc"

DIAGRAMAS = {
    "abertura": desenhar(
        "Abertura: do Processo criado ao fim das inscrições, por quem age",
        [("Edital", 5), ("Inscrições", 2)],
        [
            ("Gestor", "papel da unidade"),
            ("Elaborador", "papel da unidade"),
            ("Homologador", "papel da unidade"),
            ("Publicador", "papel da unidade"),
            ("Candidato", "no portal, sem papel"),
        ],
        [
            (0, "Criar o Processo|e o 1º Edital", GESTAO),  # processos/application/commands.py:16
            (1, "Compor o Edital,|em nove passos", GESTAO),  # editais/application/draft.py:236
            (1, "Submeter|para revisão", GESTAO),  # publicacoes/application/publish_edital.py:612
            (2, "Homologar", GESTAO),  # publish_edital.py:701
            (3, "Publicar|o Edital", PUBLICA),  # publish_edital.py:853
            (4, "Inscrever-se|e enviar", CANDIDATO),  # inscricoes/application/submissao.py
            (3, "Publicar as|inscrições", PUBLICA),  # divulgacao/application/inscricoes.py:532
        ],
        [(3, 1, "devolve, com motivo")],  # publish_edital.py:762
    ),
    "selecao": desenhar(
        "Seleção: da comissão ao resultado definitivo, por quem age",
        [("Avaliação", 4), ("Classificação", 1), ("Resultado e recursos", 4)],
        [
            ("Quem conduz a seleção", "presidência da comissão|ou Gestor"),
            ("Avaliadores alocados", "membros da comissão,|Etapa a Etapa"),
            ("Publicador", "papel da unidade"),
            ("Candidato", "no portal"),
            ("Julgador de recursos", "papel da unidade, fora|da cadeia do resultado"),
        ],
        [
            (0, "Formar a|comissão|e alocar", GESTAO),  # comissoes/application/alocacao.py:23
            (0, "Distribuir|as inscrições", GESTAO),  # avaliacoes/application/distribuicao.py:390
            (1, "Avaliar|cada inscrição", GESTAO),  # avaliacoes/domain/autorizacao.py:42
            (0, "Consolidar|a Etapa", GESTAO),  # resultados/application/consolidacao.py:390
            (0, "Classificar|a lista", GESTAO),  # classificacao/application/emissao.py:63
            (
                2,
                "Divulgar|o resultado|preliminar",
                PUBLICA,
            ),  # divulgacao/application/publicar.py:113
            (3, "Interpor|recurso,|no prazo", CANDIDATO),  # recursos/models.py:56
            (4, "Admitir|e decidir|o recurso", GESTAO),  # recursos/application/julgar.py:102
            (
                2,
                "Divulgar|o resultado|definitivo",
                PUBLICA,
            ),  # divulgacao/domain/publicabilidade.py:90
        ],
        [(7, 4, "deferido: nova classificação")],  # conceitos.py, CONCEITOS[RECURSO]
    ),
    "ocupacao": desenhar(
        "Ocupação: das vagas ao encerramento, por quem age",
        [("Vagas", 2), ("Convocação", 4), ("Conclusão", 2)],
        [
            ("Quem conduz a seleção", "presidência da comissão|ou Gestor"),
            ("Candidato", "no portal"),
            ("Quem confere", "quem conduz, ou membro|alocado à conferência"),
            ("Setor que formaliza", "Formalização designada;|Exportador de matrículas"),
            ("Gestor", "papel da unidade"),
        ],
        [
            (
                0,
                "Definir até|onde se chama",
                GESTAO,
            ),  # classificacao/application/emissao_do_corte.py:68
            (0, "Definir quem|ocupa cada|vaga", GESTAO),  # ocupacao/application/emissao.py:56
            (
                0,
                "Convocar e|publicar os|convocados",
                PUBLICA,
            ),  # convocacao/application/convocar.py:98; publicar.py:340
            (1, "Enviar os|documentos", CANDIDATO),  # convocacao/application/documentos.py
            (2, "Conferir os|documentos", GESTAO),  # comissoes/domain/autorizacao.py:100
            (0, "Registrar|o desfecho", GESTAO),  # convocacao/application/desfechar.py:73
            (
                3,
                "Exportar os|documentos|dos aptos",
                SE_DECLARA,
            ),  # formalizacao/domain/autorizacao.py:77
            (4, "Encerrar|o Edital", GESTAO),  # interface/atos.py:124
        ],
        [(4, 3, "pendente: reenviar"), (5, 1, "vaga liberada: a fila anda")],
    ),
}


def main():
    pagina = AQUI / "index.html"
    texto = pagina.read_text()
    for chave, svg in DIAGRAMAS.items():
        marca = re.compile(rf"(<!-- raia:{chave} -->).*?(<!-- /raia:{chave} -->)", re.S)
        texto, trocas = marca.subn(lambda m, svg=svg: f"{m.group(1)}\n{svg}\n{m.group(2)}", texto)
        if trocas != 1:
            raise SystemExit(f"index.html: esperava uma marca 'raia:{chave}', achei {trocas}")
    pagina.write_text(texto)
    print(f"{len(DIAGRAMAS)} diagramas gravados em {pagina.name}")


if __name__ == "__main__":
    main()
