"""Gera os protótipos do próximo passo sobre a folha real do portal. Uso: python3 gerar_prototipos.py

O que vem do Edital sai de `orientacao.py`, lido do modelo de referência. O que a comissão escreveria, ou o que
nenhum modelo tem, está marcado na faixa de cada protótipo. Pessoas e contatos são fictícios.
"""

from html import escape
from pathlib import Path

import orientacao as o

SAIDA = Path(__file__).resolve().parents[1] / "prototipos"
RAIZ = "../../../backend/processo_seletivo"
CONTATO = '<a href="mailto:selecao@exemplo.test">selecao@exemplo.test</a>'
MOLDE = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<link rel="stylesheet" href="{raiz}/shared/static/shared/tokens.css">
<link rel="stylesheet" href="{raiz}/portal/static/portal/portal.css">
<link rel="stylesheet" href="prototipo.css"></head><body>
<div class="faixa-do-prototipo">Protótipo · {titulo}</div>
<header class="topo"><span class="marca"><a href="#">Cefor/<span>Ifes</span> · <span class="nome-por-extenso">Gestão de Processos Seletivos</span><span class="sigla" aria-hidden="true">GPS</span></a></span>
<nav class="acessos" aria-label="Acessos"><span class="quem-esta"><a class="no-topo" href="#">Minhas inscrições</a><button type="button" class="sair">Sair</button></span></nav></header>
<main id="conteudo" tabindex="-1">{corpo}</main></body></html>
"""
CONSEQUENCIA = "Se você não atender no prazo, a comissão poderá registrar o não atendimento desta convocação. "
DESISTIR = 'Se não quiser a vaga, você pode <a href="#desistir">desistir dela</a>.'


def data(d):
    return d.strftime("%d/%m/%Y")


def hora(d):
    return f"{d.hour}h{d.minute:02d}" if d.minute else f"{d.hour}h"


def prazo(quando, linha, rotulo="Prazo desta convocação"):
    return (
        f'<div class="cartao-do-prazo"><p class="rotulo-do-prazo">{rotulo}</p>'
        f'<p class="data-do-prazo">{quando}</p><p class="contagem-do-prazo">{linha}</p></div>'
    )


def bloco(titulo, *, campos=(), frases=(), acao=None, links=(), depois=(), trecho="", marca="", rotulo="Seu próximo passo"):
    """O componente: o que fazer no título; onde, quando e o que levar; a ação; e o que acontece depois."""
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in campos)
    return (
        f'<section class="o-que-fazer proximo-passo {marca}" aria-labelledby="f"><p class="rotulo-do-passo">{rotulo}</p>'
        f'<h2 id="f">{titulo}</h2>'
        + "".join(f"<p>{f}</p>" for f in frases)
        + (f'<dl class="orientacao">{dl}</dl>' if dl else "")
        + (f'<p class="acao-da-chamada"><a class="principal" href="{acao[1]}">{acao[0]}</a></p>' if acao else "")
        + "".join(f'<p class="link-secundario"><a href="#">{x}</a></p>' for x in links)
        + (f'<div class="depois-disso"><h3>O que vem depois</h3>{"".join(f"<p>{f}</p>" for f in depois)}</div>' if depois else "")
        + trecho
        + "</section>"
    )


def trecho(c, chave, titulo, aberto=False):
    texto = "".join(f"<p>{escape(p)}</p>" for p in o.secao(c, chave)["content"].split("\n\n"))
    return (
        f'<details class="trecho-do-edital"{" open" if aberto else ""}><summary>O que o Edital diz em «{titulo}»</summary>'
        f'<blockquote>{texto}</blockquote><p class="ajuda">Trecho do Edital publicado. O que vale é o Edital inteiro.</p></details>'
    )


def passos(*itens):
    """Nome da ação, e não «Sua parte»; o estado diz também com quem está."""
    linhas = "".join(
        f'<li class="{m}"{" aria-current=step" if m == "agora" else ""}><strong>{n}</strong> <span class="estado">{e}</span>'
        + (f'<span class="detalhe-do-passo">{d}</span>' if d else "")
        + "</li>"
        for m, n, e, d in itens
    )
    return f'<section class="passos-da-convocacao" aria-labelledby="onde"><h2 id="onde">Onde você está</h2><ol>{linhas}</ol></section>'


FEITA = ("feito", "Convocação publicada", "Feito", "")
RESULTADO = ("", "Resultado da convocação", "Depois", "Aparece nesta página.")
ANALISE = ("", "Análise pela comissão", "Depois · com a comissão", "")


def pagina(contexto, titulo, meio, trilha, *, extra="", motivo=True, fim=True):
    m = '<p class="motivo-da-chamada">A comissão chamou você para uma das vagas da lista Ampla concorrência, pela sua posição na classificação.</p>' if motivo else ""
    oferta = '<details class="oferta-da-renuncia" id="desistir"><summary>Não vou ocupar esta vaga</summary></details>' if fim else ""
    return f"""<div class="pagina-da-convocacao com-passos"><section class="chamada-da-convocacao" aria-labelledby="t">
<p class="contexto-da-chamada">{contexto}</p><h1 id="t">{titulo}</h1>{m}{meio}</section>{trilha}{extra}
<section class="bloco-da-convocacao sobre-esta-convocacao"><h2>Sobre esta convocação</h2><dl class="campos dados-do-ato-da-convocacao"><div><dt>Chamada</dt><dd>1ª chamada, para vaga inicial</dd></div><div><dt>Atendimento</dt><dd>{CONTATO}</dd></div></dl></section>
{oferta}<p class="volta-da-convocacao"><a href="#">Voltar ao acompanhamento</a></p></div>"""


def levar(d):
    """A lista inteira do Edital, com a instrução publicada; a longa fica recolhida, e não cortada."""

    def item(doc):
        t = (doc.get("instructions") or "").strip()
        if len(t) > 160:
            detalhe = f"<details><summary>Como deve ser o documento</summary><p>{escape(t)}</p></details>"
        else:
            detalhe = f"<span>{escape(t)}</span>" if t else ""
        quando = doc.get("requiredWhen", "")
        cond = f"<span>Condição publicada: {escape(quando)}</span>" if quando else ""
        return f"<li><strong>{escape(doc['name'])}</strong>{cond}{detalhe}</li>"

    return (
        f'<section class="bloco-da-convocacao" id="o-que-levar"><h2>O que levar</h2><p>São os documentos que o Edital pede na convocação, com as instruções dele. '
        f"Não é preciso enviar nada pelo GPS. O Requerimento de matrícula e o Termo de Consentimento são preenchidos lá, na hora.</p><h3>Todas as pessoas</h3><ul class=\"lista-do-que-levar\">{''.join(map(item, d['sempre']))}</ul>"
        f"<h3>Só se for o seu caso</h3><ul class=\"lista-do-que-levar\">{''.join(map(item, d['se_for_o_caso']))}</ul></section>"
    )


T = {}
VOCE = "Você tem uma convocação!"

# 1 — Entrega pessoal: tudo do modelo da chamada pública, mais uma declaração.
cp = o.conteudo("chamada-publica-por-sorteio")
d = o.derivar(cp, *o.DECLARADO["chamada-publica-por-sorteio"])
# A lista como fica na versão nova do modelo (217, contracts/modelos.md): sem os dois formulários do balcão.
d["sempre"] = [x for x in d["sempre"] if x["key"] not in o.DO_BALCAO]
CP = f"{escape(cp['profiles'][0]['name'])} · Edital 90/2027"
fim = f"até {data(d['fim'])}, às {d['fim']:%Hh%M}"
n, k = len(d["sempre"]), len(d["se_for_o_caso"])
QUANDO = f"A partir de {data(d['inicio'])}, às {hora(d['inicio'])}, até o fim do prazo. Confira o horário de atendimento antes de ir"
LEVAR = f'<a href="#o-que-levar">{n} documentos</a>, e mais {k} se for o seu caso'
T["1-entrega-pessoal"] = (
    "1 · entrega pessoal · tudo vem do modelo «chamada pública por sorteio», mais uma escolha na elaboração",
    pagina(CP, VOCE, prazo(fim, "sexta-feira · faltam 5 dias")
        + bloco("Entregar os documentos pessoalmente",
            campos=(("Onde", escape(d["onde"])), ("Quando", QUANDO), ("O que levar", LEVAR)),
            acao=("Ver o que levar", "#o-que-levar"),
            depois=("A comissão confere os documentos e registra o resultado, que aparece nesta página. O GPS não registra a sua entrega, e a confirmação não aparece aqui. Se receber um comprovante, guarde.",),
            trecho=trecho(cp, "matricula", "Como será a matrícula?"))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Entregar os documentos pessoalmente", "Agora · com você", f"Até {data(d['fim'])}."), ANALISE, RESULTADO),
        extra=levar(d)),
)

# 2 — Nada a fazer: três dos seis modelos.
ti = o.conteudo("ingresso-por-titulos-com-reserva")
TI = f"{escape(ti['profiles'][0]['name'])} · Edital 01/2027"
T["2-nada-a-fazer"] = (
    "2 · nada a fazer · modelo «ingresso por títulos», mais uma escolha na elaboração",
    pagina(TI, VOCE,
        bloco("Você não precisa fazer nada", marca="nada-a-fazer",
            frases=("Sua matrícula usa os documentos que você enviou na inscrição. Não é preciso comparecer nem enviar de novo.",),
            depois=(f"A comissão registra o resultado, que aparece nesta página. Se tiver dúvida, fale com {CONTATO}.",),
            trecho=trecho(ti, "matricula", "Como será a matrícula?"))
        + f"<p>{DESISTIR}</p>",
        passos(FEITA, ("feito", "Documentos da inscrição", "Já enviados", ""), ("agora", "Análise pela comissão", "Agora · com a comissão", ""), RESULTADO)),
)

# 3 — Só o Requerimento, pelo GPS: nada a declarar, o GPS já sabe.
P5 = prazo("até 28/12/2026, às 18h00", "segunda-feira · faltam 5 dias")
CT = "Curso Técnico em Informática · Edital 90/2026"
T["3-requerimento"] = (
    "3 · só o Requerimento, pelo GPS · nada a declarar",
    pagina(CT, VOCE, P5
        + bloco("Preencher e enviar o Requerimento de Matrícula", frases=("É a única coisa que esta convocação pede, e você faz aqui no GPS.",),
            acao=("Preencher o Requerimento de Matrícula", "#"),
            depois=("Quando você enviar, esta página dirá que o Requerimento foi recebido. A comissão o analisa e registra o resultado aqui.",))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Preencher e enviar o Requerimento", "Agora · com você", "Até 28/12/2026."), ANALISE, RESULTADO)),
)

# 4 — Documentos pelo GPS, com correção.
T["4-documentos-pelo-gps"] = (
    "4 · documentos pelo GPS, um a corrigir · nada a declarar",
    pagina(CT, VOCE, P5
        + bloco("Corrigir 1 documento e enviar 1 documento", frases=("Você faz tudo aqui no GPS.",), acao=("Ver o que preciso fazer", "#falta"),
            depois=("Quando tudo chegar, esta página dirá que não falta nada seu. A comissão confere e registra o resultado aqui.",))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Corrigir e enviar documentos", "Agora · com você", "A corrigir: 1. A enviar: 1."), ("", "Análise pela comissão", "Em paralelo · com a comissão", "Conferidos: 2."), RESULTADO),
        extra='<section class="bloco-da-convocacao" id="falta"><h2>O que falta</h2><ul class="lista-do-que-levar"><li><strong>Histórico escolar do ensino médio</strong><span>Precisa de correção: falta a página 2.</span><a class="ver-o-arquivo" href="#">Escolher arquivo PDF</a></li><li><strong>Comprovante de residência</strong><span>Falta enviar.</span><a class="ver-o-arquivo" href="#">Escolher arquivo PDF</a></li></ul></section>'),
)

# 5 — Outro sistema: a comissão diz ao convocar. Nenhum modelo pede isto hoje.
T["5-outro-sistema"] = (
    "5 · matrícula em outro sistema · caso hipotético: a comissão escreve ao convocar; nenhum dos seis modelos pede isto",
    pagina(CT, VOCE, P5
        + bloco("Fazer a matrícula em outro sistema",
            campos=(("Onde", '<a href="#">https://matricula.exemplo.test</a>'), ("O que ter em mãos", "CPF e o número do protocolo da sua inscrição"), ("Ao terminar", "Guarde o comprovante: ele não aparece nesta página")),
            acao=("Abrir o sistema de matrícula", "#"),
            depois=("A comissão registra o resultado, que aparece nesta página.",),
            links=("Ver o Edital publicado",))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Fazer a matrícula em outro sistema", "Agora · com você", "Até 28/12/2026."), ANALISE, RESULTADO)),
)

# 6 — O Edital remete ao ato, e a comissão escreve.
bo = o.conteudo("bolsista-por-carta-e-entrevista")
BO = "Bolsista de Iniciação à Extensão · Edital 01/2027"
T["6-a-comissao-escreve"] = (
    "6 · o Edital remete à convocação · modelo «bolsista», com a orientação que a comissão escreveria",
    pagina(BO, VOCE, P5
        + bloco("Enviar a documentação da bolsa por e-mail",
            campos=(("Para onde", CONTATO), ("O que enviar", "Termo de compromisso assinado e dados bancários em nome do bolsista")),
            depois=("A comissão responde ao seu e-mail e registra o resultado, que aparece nesta página. O seu envio não aparece nesta página.",),
            trecho=trecho(bo, "convocacao", "Como será a convocação?"))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Enviar a documentação da bolsa", "Agora · com você", "Até 28/12/2026."), ANALISE, RESULTADO)),
)

# 7 — A parte da pessoa foi feita pelo GPS.
T["7-parte-feita"] = (
    "7 · parte da pessoa feita, à espera da comissão",
    pagina(CT, "Acompanhe sua convocação", P5
        + bloco("Aguardar a análise da comissão", marca="nada-a-fazer",
            frases=("Recebemos o seu Requerimento de Matrícula em 23/12/2026, às 14h02. Não falta nada seu.",),
            links=("Conferir o Requerimento de Matrícula enviado",), depois=("O resultado aparece nesta página.",)),
        passos(FEITA, ("feito", "Preencher o Requerimento de Matrícula", "Feito", "Recebido em 23/12/2026."), ("agora", "Análise pela comissão", "Agora · com a comissão", ""), RESULTADO)),
)

# 8 — Prazo encerrado, entrega pessoal.
T["8-prazo-encerrado"] = (
    "8 · prazo encerrado, entrega pessoal",
    pagina(CP, "O prazo desta convocação terminou",
        bloco("Aguardar o resultado", marca="encerrado", rotulo="E agora?",
            frases=(f"O prazo terminou em {data(d['fim'])}, às {d['fim']:%Hh%M}. O fim do prazo não decide nada sozinho: quem registra o resultado é a comissão, e ele aparece nesta página.",
                f"<strong>Entregou os documentos?</strong> Não precisa fazer mais nada.", f"<strong>Não conseguiu entregar?</strong> Fale com {CONTATO}.")),
        passos(FEITA, ("encerrado", "Entregar os documentos pessoalmente", "Prazo encerrado", "O GPS não registra a entrega."), ("agora", "Análise pela comissão", "Agora · com a comissão", ""), RESULTADO), motivo=False),
)

# 9 — Ninguém disse como atender: o GPS admite.
T["9-sem-informacao"] = (
    "9 · informação insuficiente · modelo «bolsista», sem ninguém ter dito como atender",
    pagina(BO, VOCE, P5
        + bloco("Perguntar à equipe de seleção como atender",
            frases=("Esta convocação não pede nada pelo GPS, e a orientação de como atender não está aqui.", "<strong>Escreva o quanto antes:</strong> o prazo já está correndo.",),
            campos=(("Fale com", CONTATO), ("No e-mail, diga", "Seu nome, o número da inscrição e o Edital")),
            links=("Ver o Edital publicado",), trecho=trecho(bo, "convocacao", "Como será a convocação?", aberto=True))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Perguntar como atender", "Agora · com você", "Quanto antes, melhor."), ANALISE, RESULTADO)),
)

# 13 — Suplente, chamado depois do período do Evento: o local continua, o período não.
T["13-suplente"] = (
    "13 · entrega pessoal, suplente chamado depois do período do Cronograma",
    pagina(CP, VOCE, prazo("até 20/08/2027, às 18h00", "sexta-feira · faltam 4 dias")
        + bloco("Entregar os documentos pessoalmente",
            campos=(("Onde", escape(d["onde"])), ("Quando", "Em dias úteis, das 9h às 17h, até o fim do prazo"), ("O que levar", LEVAR)),
            acao=("Ver o que levar", "#o-que-levar"),
            depois=("A comissão confere os documentos e registra o resultado, que aparece nesta página. O GPS não registra a sua entrega, e a confirmação não aparece aqui. Se receber um comprovante, guarde.",),
            trecho=trecho(cp, "matricula", "Como será a matrícula?"))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Entregar os documentos pessoalmente", "Agora · com você", "Até 20/08/2027."), ANALISE, RESULTADO),
        extra=levar(d)).replace("para uma das vagas da lista Ampla concorrência, pela sua posição na classificação", "porque uma vaga da lista Ampla concorrência ficou livre, e você é a próxima pessoa na classificação"),
)

# 14 e 15 — O recebimento registrado no balcão (opcional).
T["14-recebido"] = (
    "14 · entrega pessoal, com o recebimento registrado",
    pagina(CP, "Acompanhe sua convocação", bloco("Aguardar a análise da comissão", marca="nada-a-fazer",
            frases=("Recebemos os seus documentos. Registrado em 27/07/2027, às 10h12. Não falta nada seu.",), depois=("A comissão registra o resultado, que aparece nesta página. Ele ainda não saiu.",)),
        passos(FEITA, ("feito", "Entregar os documentos pessoalmente", "Feito", "Recebidos em 27/07/2027."), ("agora", "Análise pela comissão", "Agora · com a comissão", ""), RESULTADO)),
)
T["15-falta-levar"] = (
    "15 · entrega pessoal, com um documento faltando",
    pagina(CP, VOCE, prazo(fim, "sexta-feira · faltam 3 dias")
        + bloco("Levar 1 documento que faltou",
            frases=("<strong>Histórico Escolar do Ensino Médio.</strong> A comissão escreveu: “Veio só a cópia. Traga também o original.”", "Os outros documentos já foram recebidos, em 27/07/2027."),
            campos=(("Onde", escape(d["onde"])), ("Quando", "Até o fim do prazo. Confira o horário de atendimento antes de ir")),
            depois=("Quando o documento for recebido, esta página dirá que não falta nada seu.",))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Levar 1 documento que faltou", "Agora · com você", f"Até {data(d['fim'])}."), ANALISE, RESULTADO)),
)

# 16 — Regularização num Edital "nada a fazer": o ato diz o que fazer.
so = o.conteudo("ingresso-por-sorteio-sem-reserva")
T["16-regularizacao"] = (
    "16 · chamada para regularizar, num Edital em que os demais não têm nada a fazer",
    pagina(f"{escape(so['profiles'][0]['name'])} · Edital 02/2027", VOCE, P5
        + bloco("Enviar por e-mail o diploma legível",
            campos=(("Para onde", CONTATO), ("O que enviar", "Diploma de graduação, frente e verso, em PDF. O enviado na inscrição está cortado")),
            depois=("Guarde o e-mail enviado: ele não aparece nesta página. A comissão registra o resultado, que aparece nesta página.",))
        + f'<p class="consequencia">{CONSEQUENCIA}{DESISTIR}</p>',
        passos(FEITA, ("agora", "Enviar por e-mail o diploma legível", "Agora · com você", "Até 28/12/2026."), ANALISE, RESULTADO)).replace("para uma das vagas da lista Ampla concorrência, pela sua posição na classificação", "para regularizar a sua situação na lista Ampla concorrência, porque há vaga"),
)

# 17 — Só documento condicional, pelo GPS.
T["17-se-for-o-seu-caso"] = (
    "17 · só um documento condicional, pelo GPS",
    pagina(CT, VOCE, P5
        + bloco("Enviar 1 documento, se for o seu caso",
            frases=("<strong>Certificado do curso de Formação de Mediadores.</strong> É pedido só a quem não o enviou na inscrição.", "Se não for o seu caso, você não precisa fazer nada."),
            acao=("Ver o documento", "#falta"), depois=("A comissão confere e registra o resultado, que aparece nesta página.",)),
        passos(FEITA, ("agora", "Enviar 1 documento, se for o seu caso", "Agora · com você", "Até 28/12/2026."), ANALISE, RESULTADO),
        extra='<section class="bloco-da-convocacao" id="falta"><h2>Certificado do curso de Formação de Mediadores</h2><p>Escolha um arquivo PDF, de até 10 MB.</p><p><a class="ver-o-arquivo" href="#">Escolher arquivo PDF</a></p></section>'),
)

# 10 — O acompanhamento, com a mesma derivação do 1.
T["10-acompanhamento"] = (
    "10 · acompanhamento, com o mesmo próximo passo do protótipo 1",
    f"""<p class="voltar"><a href="#">Minhas inscrições</a> › Edital 90/2027</p><h1>Acompanhar</h1>
<section class="painel"><h2>Sua situação</h2><p class="situacao-atual"><strong>Convocado</strong></p>
<h3>Seu próximo passo</h3><p><strong>Entregar os documentos pessoalmente</strong>, {fim}.</p>
<p>{escape(d['onde'])}</p><p><a class="principal" href="1-entrega-pessoal.html">Ver como atender</a></p>
<p class="consequencia">{CONSEQUENCIA}</p></section>""",
)

# 11 — O e-mail, com a mesma derivação. Sem nome de documento, como a 214 decidiu.
T["11-email"] = (
    "11 · e-mail da convocação publicada (Entrega B da 214), com o mesmo próximo passo do protótipo 1",
    f"""<div class="painel" style="max-width:40rem"><p><strong>Assunto:</strong> Ifes · Convocação no Edital 90/2027: prazo até {d['fim']:%d/%m}</p><hr>
<p>Você tem uma convocação no Edital 90/2027, para {escape(cp['profiles'][0]['name'])}.</p>
<p><strong>Seu próximo passo: entregar os documentos pessoalmente.</strong></p>
<p>Prazo para atender: até sexta-feira, {data(d['fim'])}, às {d['fim']:%Hh%M}.<br>Quando: a partir de {data(d['inicio'])}, às {hora(d['inicio'])}.<br>Onde: {escape(d['onde'])}</p>
<p>A lista do que levar está na sua convocação: <a href="#">ver a minha convocação</a>.</p>
<p>Como entrar: informe o seu e-mail na tela de acesso e digite o código de seis dígitos que enviaremos numa mensagem separada.</p><hr>
<p>A convocação oficial é a <a href="#">1ª publicação de convocados</a>, de 25/07/2027. Este aviso não a substitui. O prazo é o da convocação, conforme o Edital.</p>
<p>Em caso de dúvida, fale com {CONTATO}.</p></div>""",
)

for nome, (titulo, corpo) in T.items():
    (SAIDA / f"{nome}.html").write_text(MOLDE.format(titulo=titulo, raiz=RAIZ, corpo=corpo))

# 12 — A gestão: a única pergunta nova, no bloco que já existe na etapa Perfis.
FOLHAS = "".join(
    f'<link rel="stylesheet" href="{RAIZ}/interface/static/interface/gestao/{f}.css">'
    for f in ("base", "moldura", "componentes", "formularios", "tabelas", "telas")
)
(SAIDA / "12-elaboracao.html").write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>12 · elaboração</title>
<link rel="stylesheet" href="{RAIZ}/shared/static/shared/tokens.css">{FOLHAS}</head><body>
<main><p>Protótipo · 12 · a pergunta nova na elaboração, junto das que já existem</p><h1>Perfis</h1>
<fieldset class="linha"><legend>Declarado uma vez para todos os Perfis</legend><div class="campos">
<p class="campo"><label for="a">Como a convocação é comunicada</label><select id="a"><option>Por publicação</option></select></p>
<p class="campo"><label for="v">Onde a convocação é publicada</label><select id="v"><option>Na página desta seleção, no GPS</option><option>Em outro endereço oficial</option></select></p>
<p class="campo"><label for="b">Como a pessoa convocada atende</label><select id="b">
<option>Não declarado</option><option>Pelo GPS</option><option selected>Pessoalmente</option>
<option>Por outro canal</option><option>Nada a fazer</option><option>A comissão diz em cada convocação</option></select></p>
<p class="campo"><label for="c">Evento do Cronograma em que se atende</label><select id="c">
<option>Período para entrega de documentos · {d['inicio']:%d/%m} a {data(d['fim'])}</option></select></p></div>
<p><strong>Pessoalmente:</strong> leva os documentos. O portal mostra a lista e não recebe arquivo.</p>
<p><strong>A pessoa convocada lerá:</strong> Entregar os documentos pessoalmente, a partir de {data(d['inicio'])}, às {hora(d['inicio'])}, {fim}. {escape(d['onde'])} O que levar: os {n + k} documentos pedidos na convocação.</p>
</fieldset></main></body></html>""")
# 18 — A gestão: um gesto para registrar o que chegou ao balcão.
itens = "".join(f'<li><label><input type="checkbox" checked> {escape(x["name"])}</label></li>' for x in d["sempre"])
conds = "".join(f'<li><label><input type="checkbox"> {escape(x["name"])}</label></li>' for x in d["se_for_o_caso"])
(SAIDA / "18-registrar-recebimento.html").write_text(f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>18 · registrar recebimento</title>
<link rel="stylesheet" href="{RAIZ}/shared/static/shared/tokens.css">{FOLHAS}</head><body>
<main><p>Protótipo · 18 · o recebimento presencial, opcional, num gesto só</p><h1>Registrar recebimento</h1>
<p>Marina Alves · inscrição 0801 · {CP}</p><p>Desmarque o que faltou. O registro é opcional, e a pessoa verá o que você marcar.</p>
<fieldset class="linha"><legend>Pedidos a todas as pessoas</legend><ul>{itens}</ul></fieldset>
<fieldset class="linha"><legend>Só se for o caso dela</legend><ul>{conds}</ul></fieldset>
<p><button class="acao principal">Registrar recebimento de {n} documentos</button> <a href="#">Cancelar</a></p></main></body></html>""")
print(len(T) + 2, "protótipos")
