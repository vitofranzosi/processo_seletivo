"""Gera os protótipos da convocação sobre a folha real do portal (tokens.css e portal.css).

Uso: python3 gerar_prototipos.py    — escreve em ../prototipos/
Textos e pessoas fictícios. Os trechos de Edital são os do modelo de referência "chamada-publica-por-sorteio".
"""

from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "prototipos"
RAIZ = "../../../backend/processo_seletivo"
CONTATO = '<a href="mailto:selecao@exemplo.test">selecao@exemplo.test</a>'
MOLDE = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<link rel="stylesheet" href="{raiz}/shared/static/shared/tokens.css">
<link rel="stylesheet" href="{raiz}/portal/static/portal/portal.css">
<link rel="stylesheet" href="prototipo.css"></head><body>
<div class="faixa-do-prototipo">Protótipo · {nota}</div>
<header class="topo"><span class="marca"><a href="#">Cefor/<span>Ifes</span> · <span class="nome-por-extenso">Gestão de Processos Seletivos</span><span class="sigla" aria-hidden="true">GPS</span></a></span>
<nav class="acessos" aria-label="Acessos"><span class="quem-esta"><a class="no-topo" href="#">Minhas inscrições</a><span class="nome">Marina Alves</span><button type="button" class="sair">Sair</button></span></nav></header>
<main id="conteudo" tabindex="-1">{corpo}</main></body></html>
"""
CONTEXTO = '<p class="contexto-da-chamada">Curso Técnico em Informática · Edital 90/2026</p>'
MOTIVO = '<p class="motivo-da-chamada">A comissão chamou você para uma das vagas da lista Ampla concorrência, pela sua posição na classificação.</p>'
PRAZO = """<div class="cartao-do-prazo"><p class="rotulo-do-prazo">Prazo desta convocação</p>
<p class="data-do-prazo">até 28/12/2026, às 18h00</p><p class="contagem-do-prazo">segunda-feira · faltam 5 dias</p></div>"""
CONSEQUENCIA = '<p class="consequencia">Se você não atender no prazo, a comissão poderá registrar o não atendimento desta convocação.</p>'
TRECHO = """<details class="trecho-do-edital"{aberto}><summary>O que o Edital diz em «Como será a matrícula?»</summary>
<blockquote><p>Os candidatos convocados para realização da entrega de documentos deverão comparecer pessoalmente ao local indicado no Cronograma, na data indicada no ato da convocação, para apresentação dos documentos de matrícula exigidos na convocação.</p>
<p>A entrega de documentos dos candidatos classificados poderá ser realizada pelo próprio candidato, caso seja maior de idade, ou pelo responsável legal, se menor de idade.</p></blockquote>
<p class="ajuda">Trecho do Edital publicado. O que vale é o Edital inteiro.</p></details>"""


def passos(*itens):
    linhas = "".join(
        f'<li class="{classe}"{" aria-current=step" if classe == "agora" else ""}><strong>{nome}</strong>'
        f'<span class="estado">{estado}</span>{" — " + texto if texto else ""}</li>'
        for classe, nome, estado, texto in itens
    )
    return f'<section class="passos-da-convocacao" aria-labelledby="onde"><h2 id="onde">Onde você está</h2><ol>{linhas}</ol></section>'


def dados(vencimento=False):
    v = '<div><dt>Prazo registrado</dt><dd>28/12/2026, às 18h00, contado da publicação</dd></div>' if vencimento else ""
    return f"""<section class="bloco-da-convocacao sobre-esta-convocacao" aria-labelledby="sobre"><h2 id="sobre">Sobre esta convocação</h2>
<dl class="campos dados-do-ato-da-convocacao"><div><dt>Chamada</dt><dd>1ª chamada, para vaga inicial</dd></div>
<div><dt>Publicação oficial</dt><dd><a href="#">1ª publicação de convocados</a>, em 23/12/2026, às 11h15</dd></div>{v}
<div><dt>Atendimento</dt><dd>{CONTATO}</dd></div>
<div class="dado-longo"><details class="fundamento-do-ato"><summary>Fundamento da convocação</summary><p>Texto gravado no ato.</p></details></div></dl></section>"""


def desistencia(aceite=False):
    antes = "Você já aceitou esta vaga e ainda pode desistir dela." if aceite else "Você pode desistir dela."
    return f"""<details class="desistencia"><summary>Não vou ocupar esta vaga</summary>
<p>{antes} É uma decisão definitiva: antes de confirmar, você verá o que muda.</p>
<p><a href="#">Desistir desta vaga</a></p></details>"""


VOLTA = '<p class="volta-da-convocacao"><a href="#">Voltar ao acompanhamento</a></p>'


def pagina(titulo, meio, trilha, *, extra="", fim=None, vencimento=False, motivo=True):
    return f"""<div class="pagina-da-convocacao com-passos">
<section class="chamada-da-convocacao" aria-labelledby="t">{CONTEXTO}<h1 id="t">{titulo}</h1>{MOTIVO if motivo else ""}{meio}</section>
{trilha}{extra}{dados(vencimento)}{desistencia() if fim is None else fim}{VOLTA}</div>"""


FEITA = ("feito", "Convocação publicada", "Feito", "em 23/12/2026")
TELAS = {}

# 1 — Atendimento externo, só com o que o GPS já sabe (Entrega A).
TELAS["1-externo"] = (
    "1 · atendimento fora do GPS, só com o que já está publicado (Entrega A)",
    pagina(
        "Você tem uma convocação!",
        PRAZO
        + f"""<section class="o-que-fazer" aria-labelledby="f"><h2 id="f">O que você precisa fazer</h2>
<p><strong>Atenda como o Edital indica, fora do GPS.</strong> Esta convocação não pede documento nem formulário por aqui.</p>
<p class="acao-da-chamada"><a class="principal" href="#">Ver o Edital publicado</a></p>{TRECHO.format(aberto=" open")}</section>
{CONSEQUENCIA}<p class="ressalva">Dúvida sobre como atender? Fale com {CONTATO} antes do fim do prazo.</p>""",
        passos(
            FEITA,
            ("agora", "Sua parte", "Agora", "atender como o Edital indica, até 28/12/2026"),
            ("", "Com a comissão", "Depois", "o GPS não recebe confirmação do que é feito fora dele; a comissão registra o resultado"),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
    ),
)

# 2 — O mesmo, com a orientação escrita no ato de convocar (Entrega C).
TELAS["2-externo-com-orientacao"] = (
    "2 · atendimento fora do GPS, com a orientação escrita ao convocar (Entrega C)",
    pagina(
        "Você tem uma convocação!",
        PRAZO
        + f"""<section class="o-que-fazer" aria-labelledby="f"><h2 id="f">O que você precisa fazer</h2>
<p><strong>Entregue os documentos de matrícula pessoalmente.</strong></p>
<dl class="orientacao"><dt>Quando</dt><dd>De 24 a 28/12/2026, das 9h às 18h</dd>
<dt>Onde</dt><dd>Secretaria Acadêmica, Rua Exemplo, 100, Vitória/ES</dd>
<dt>O que levar</dt><dd>Original e cópia dos documentos listados no Edital</dd></dl>
<p class="acao-da-chamada"><a class="principal" href="#">Ver a lista de documentos no Edital</a></p>{TRECHO.format(aberto="")}</section>
{CONSEQUENCIA}<p class="ressalva">Não pode ir nesses dias? Fale com {CONTATO} antes do fim do prazo.</p>""",
        passos(
            FEITA,
            ("agora", "Sua parte", "Agora", "entregar os documentos na Secretaria, até 28/12/2026"),
            ("", "Com a comissão", "Depois", "ela confere e registra o resultado"),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
    ),
)

# 3 — Requerimento de Matrícula, sem documento.
TELAS["3-requerimento"] = (
    "3 · atendimento pelo GPS: só o Requerimento de Matrícula",
    pagina(
        "Você tem uma convocação!",
        PRAZO
        + f"""<section class="o-que-fazer" aria-labelledby="f"><h2 id="f">O que você precisa fazer</h2>
<p><strong>Preencher e enviar o Requerimento de Matrícula.</strong> É a única coisa que esta convocação pede pelo GPS.</p>
<p class="acao-da-chamada"><a class="principal" href="#">Preencher o Requerimento de Matrícula</a></p></section>
{CONSEQUENCIA}<p class="ressalva">Esta convocação ainda não é a matrícula: a comissão registra o resultado depois.</p>""",
        passos(
            FEITA,
            ("agora", "Sua parte", "Agora", "falta o Requerimento de Matrícula"),
            ("", "Com a comissão", "Depois", ""),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
    ),
)


def documento(nome, texto, selo="", classe="", acao=""):
    s = f'<p class="selos"><span class="selo {selo[1]}">{selo[0]}</span></p>' if selo else ""
    return f'<li class="requisito cartao-do-documento {classe}"><div class="cabeca-do-documento"><h3>{nome}</h3>{s}</div><p>{texto}</p>{acao}</li>'


ESCOLHER = '<p><a class="ver-o-arquivo" href="#">Escolher arquivo PDF</a></p>'
VER = '<p class="acoes-do-documento"><a class="ver-o-arquivo" href="#">Ver o arquivo recebido</a></p>'

# 4 — Documentos, com um a corrigir: a página de hoje, na mesma ordem das outras.
TELAS["4-documentos"] = (
    "4 · atendimento pelo GPS: documentos, com um a corrigir",
    pagina(
        "Você tem uma convocação!",
        PRAZO
        + f"""<section class="o-que-fazer" aria-labelledby="f"><h2 id="f">O que você precisa fazer</h2>
<p><strong>Corrigir 1 documento e enviar 1 documento.</strong></p>
<p class="acao-da-chamada"><a class="principal" href="#falta">Ver o que preciso fazer</a></p></section>{CONSEQUENCIA}
<p class="ressalva">Esta convocação ainda não é a matrícula: a comissão confere o que você enviar e registra o resultado.</p>""",
        passos(
            FEITA,
            ("agora", "Sua parte", "Agora", "1 a corrigir, 1 a enviar"),
            ("", "Com a comissão", "Em paralelo", "2 conferidos, 0 aguardando"),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
        extra='<section class="bloco-da-convocacao bloco-com-envio" id="falta"><h2>O que falta</h2><ul class="requisitos-lista">'
        + documento("Histórico escolar do ensino médio", "Precisa de correção: falta a página 2. Envie um novo arquivo até 28/12/2026, às 18h00.", ("Precisa de correção", "selo-correcao"), "destaque", ESCOLHER)
        + documento("Comprovante de residência", "Falta enviar.", acao=ESCOLHER)
        + '</ul></section><section class="bloco-da-convocacao" id="o-que-voce-ja-apresentou"><h2>O que você já apresentou</h2><ul class="requisitos-lista">'
        + documento("Certidão de nascimento ou casamento", "Conferido: de acordo com o Edital.", ("Conferido", "selo-conferido"), acao=VER)
        + documento("Certificado de conclusão do ensino médio", "Conferido: de acordo com o Edital.", ("Conferido", "selo-conferido"), acao=VER)
        + "</ul></section>",
    ),
)

# 5 — Tudo enviado: a parte da pessoa terminou, a da comissão não.
TELAS["5-atendido"] = (
    "5 · sua parte feita, à espera da comissão",
    pagina(
        "Acompanhe sua convocação",
        PRAZO
        + f"""<section class="o-que-fazer nada-a-fazer" aria-labelledby="f"><h2 id="f">Nada a fazer agora</h2>
<p>Recebemos o seu Requerimento de Matrícula em 23/12/2026, às 14h02. A comissão ainda vai concluir a análise.</p>
<p><a href="#">Conferir o Requerimento de Matrícula enviado</a></p></section>
<p>Se a comissão precisar de algo antes do fim do prazo, esta página diz o quê.</p>
<p class="ressalva">Esta convocação ainda não é a matrícula.</p>""",
        passos(
            FEITA,
            ("feito", "Sua parte", "Feito", "enviado em 23/12/2026"),
            ("agora", "Com a comissão", "Agora", "a análise ainda não terminou"),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
    ),
)

# 6 — Prazo encerrado, atendimento externo.
TELAS["6-prazo-encerrado"] = (
    "6 · prazo encerrado, sem resultado registrado (atendimento fora do GPS)",
    pagina(
        "O prazo desta convocação terminou",
        f"""<section class="o-que-fazer encerrado" aria-labelledby="f"><h2 id="f">E agora?</h2>
<p>O prazo terminou em 28/12/2026, às 18h00. O fim do prazo não decide nada sozinho: quem registra o resultado é a comissão, e ele vai aparecer nesta página.</p>
<p><strong>Você atendeu como o Edital indica?</strong> Guarde o comprovante. O GPS não recebe essa informação sozinho.</p>
<p><strong>Não conseguiu atender?</strong> Fale com {CONTATO}.</p></section>""",
        passos(
            FEITA,
            ("encerrado", "Sua parte", "Prazo encerrado", "em 28/12/2026, às 18h00"),
            ("agora", "Com a comissão", "Agora", "ela ainda vai registrar o resultado"),
            ("", "Resultado", "Depois", "aparece nesta página"),
        ),
        vencimento=True,
    ),
)

# 7 — Resultado: aceite. O próximo passo é o da 156 (FR-6410 a FR-6413), já especificado.
TELAS["7-resultado"] = (
    "7 · resultado registrado (aceite), com o próximo passo que a 156 já especifica",
    pagina(
        "Resultado da sua convocação: vaga aceita",
        f"""<section class="o-que-fazer nada-a-fazer" aria-labelledby="f"><h2 id="f">O que vem depois</h2>
<p>A comissão registrou o resultado em 29/12/2026. Este registro não é matrícula, bolsa nem contrato.</p>
<p>O Edital explica o que vem depois em <a href="#">«Como será a matrícula?»</a>. Se tiver dúvida, fale com {CONTATO}.</p></section>""",
        passos(
            FEITA,
            ("feito", "Sua parte", "Feito", ""),
            ("feito", "Com a comissão", "Feito", ""),
            ("agora", "Resultado", "Vaga aceita", "registrado em 29/12/2026"),
        ),
        vencimento=True,
        motivo=False,
        fim=desistencia(aceite=True),
    ),
)

# 8 — O topo do acompanhamento, com a mesma projeção.
TELAS["8-acompanhamento"] = (
    "8 · o topo do acompanhamento, com a mesma frase e a mesma ação da convocação",
    """<p class="voltar"><a href="#">Minhas inscrições</a> › Processo Seletivo 2027/1 · Edital 90/2026</p><h1>Acompanhar</h1>
<section class="painel"><h2>Sua situação</h2><p class="situacao-atual"><strong>Convocado</strong></p>
<h3>Por quê</h3><p>Convocação para vaga inicial pela lista Ampla concorrência, 1ª chamada, publicada em 23/12/2026.</p>
<h3>O que fazer</h3><p>Atenda como o Edital indica, fora do GPS. Esta convocação não pede documento nem formulário por aqui.</p>
<p class="prazo-da-convocacao"><strong>Prazo desta convocação:</strong> até 28/12/2026, às 18h00.</p>
<p><a class="principal" href="#">Ver como atender</a></p>"""
    + CONSEQUENCIA
    + "</section>",
)

for nome, (nota, corpo) in TELAS.items():
    (SAIDA / f"{nome}.html").write_text(MOLDE.format(titulo=nota, raiz=RAIZ, nota=nota, corpo=corpo))
    print(nome)
