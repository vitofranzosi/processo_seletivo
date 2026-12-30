"""Gera o protótipo da segunda rodada: a página atual de cada pessoa, a proposta e as duas lado a lado.

Nenhum texto é escrito para uma pessoa: tudo sai de `orientar()`, das mesmas quatro coisas que o portal já calcula
(rótulo, porquê, o que fazer, prazo). É o que prova que a orientação pode ser fixa, sem IA.
Uso: gerar_prototipo.py <dados.json do extrair.py> <pasta de saída>
"""
import html, json, re, sys, urllib.request
from hom import *
DADOS, SAIDA = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
CASOS = [  # (arquivo, procurar, chave nos dados, o que a pessoa diz ao telefone)
 ("alice-c12", "Alice Treinamento C12", "c12r1p01", "Mandei meus documentos ontem e não sei se está tudo certo. Estou com medo de perder minha vaga."),
 ("alice-c11", "Alice Treinamento C11", "c11r1p01", "Fui convocada. Já enviei tudo?"),
 ("cecilia-c16", "Cecília Treinamento C16", "c16r1p03", "Está tudo certo com a minha vaga?"),
 ("bernardo-c12", "Bernardo Treinamento C12", "c12r1p02", "Recebi uma mensagem sobre o resultado da convocação e não entendi. O que aconteceu, e por quê?"),
 ("bernardo-c18", "Bernardo Treinamento C18", "c18r1p02", "O site diz que falta um passo meu. Qual é? Até quando?"),
 ("estela-c09", "Estela Treinamento C09", "c09r1p05", "Em que posição eu fiquei? Fui aprovada?"),
 ("fernando-c08", "Fernando Treinamento C08", "c08r1p06", "Meu recurso foi recebido? Já foi analisado?"),
 ("cecilia-c24", "Cecília Treinamento C24", "c24r1p03", "Recusaram algum documento meu? O que eu levo, e onde?"),
 ("cecilia-c26", "Cecília Treinamento C26", "c26r1p03", "Nunca recebi e-mail de convocação. Fui convocada?"),
 ("alice-c26", "Alice Treinamento C26", "c26r1p01", "Minha vaga está garantida? Minha matrícula já foi efetivada?"),
 ("nadia", "nadia.nova@exemplo.test", "nadia.quintela@exemplo.test", "Deu erro quando fui enviar. Perdi a inscrição?"),
 ("marina", "marina.prado@exemplo.test", "marina", "Tenho várias inscrições. Em qual eu preciso fazer alguma coisa agora?"),
]
E_ = html.escape
SITUACAO_DO_RECURSO = {"aguardando_admissibilidade": "recebido, à espera da primeira análise", "aguardando_julgamento": "admitido, à espera de julgamento"}
RENUNCIA = "É definitivo: deixa de concorrer neste curso, em todas as listas, e a vaga já aceita deixa de ser dela."
PESSOA, COMISSAO, NINGUEM, FIM = ("Com a pessoa", "v-pessoa"), ("Com a comissão", "v-comissao"), ("Nada pendente", "v-ninguem"), ("Encerrado", "v-ninguem")

def minus(t): return t[:1].lower() + t[1:]
def lugar(o):
    m = re.search(r"(.+?): (\d+º lugar[^,]*?) no (resultado \w+)", " ".join(o["porque"])); return m.groups() if m else None

def orientar(o, itens):
    """(título, de quem é a vez, depois, o que dizer, o que não afirmar). Um texto por situação do portal."""
    c, fazer, prazo, l = o.get("codigo"), (o.get("fazer") or "").rstrip("."), o.get("prazo"), None
    devolvido = next((re.search(r"A comissão devolveu: (.+)\.", i) for i in itens if "A comissão devolveu" in i), None)
    if o["status"] == "RASCUNHO":
        falta = next((re.search(r"até (.+?)\. Ainda falta: (.+)\.", i) for i in itens if "Pode enviar" in i), None)
        ate, que = falta.groups() if falta else ("o fim das inscrições", "conferir e enviar")
        o["prazo"] = ate; o["passo"] = f"Anexar {minus(que)}, conferir e enviar a inscrição"
        return ("Inscrição não enviada", PESSOA, "Sem o envio até o prazo, não há inscrição.", f"Sua inscrição foi começada, mas ainda não foi enviada. Falta: {minus(que)}. Entre no portal, em “Minhas inscrições”, complete e envie até {ate}.", "Que a inscrição está feita: anexar documento não é enviar.")
    if c == "CONVOCADO" and fazer.startswith(("Aguardar a análise", "Aguardar o resultado")):
        o["prazo"] = ""
        return ("Convocação aberta: tudo entregue", COMISSAO, "A comissão confere e registra o resultado, que aparece na página da inscrição. Se pedir correção, a pessoa volta a ter o que fazer.", "Recebemos tudo o que foi pedido nesta convocação. Você não precisa fazer nada agora: a comissão está conferindo, e o resultado aparece na página da sua inscrição. Se ela pedir alguma correção, o pedido aparece na mesma página.", "Que a vaga está garantida, nem quando a análise termina. A vaga depende do resultado da comissão.")
    if c == "CONVOCADO":
        linha = next((i for i in itens if i.startswith("Documentos da convocação")), "")
        falta, caso = (re.search(p + r": ([^;.]+)", linha) for p in ("falta enviar", "só se for o caso dela, e não enviado"))
        partes = ([f"enviar {falta[1]}"] if falta else []) + (["preencher e enviar o Requerimento de Matrícula"] if "Requerimento" in fazer else [])
        if devolvido: partes.insert(0, ("levar de novo " if o.get("onde") else "corrigir ") + re.sub(r" \((.+)\)$", r", porque a comissão devolveu com este motivo: “\1”", devolvido.group(1).replace(" (treinamento)", "")))
        fazer = "; ".join(partes) or fazer; o["passo"] = fazer[:1].upper() + fazer[1:] + (f". Só se for o caso da pessoa: {caso[1]}" if caso else "")
        se = f" Só se for o seu caso, envie também: {caso[1]}." if caso else ""; n = len(partes); resumo_ = "falta " + minus(partes[0].split(", porque")[0]) + (f" e mais {n - 1}" if n > 1 else "") if partes else minus(fazer)
        dev = se
        onde = f" O local é: {o['onde']}." if o.get("onde") else " Tudo se faz no portal, na página da inscrição."
        return (f"Convocação aberta: {resumo_}", PESSOA, "Depois a comissão confere e registra o resultado. Sem atender no prazo, a comissão poderá registrar o não atendimento.", f"Há uma convocação para você. O prazo é até {prazo}. Você precisa {minus(fazer)}.{dev}" + (" Como o seu e-mail recusa as nossas mensagens, você não recebe o código para entrar no portal. É preciso recuperar o acesso, e o prazo continua correndo enquanto isso." if o.get("impedida") else onde), "Que a vaga está garantida: atender no prazo é condição, e quem decide é a comissão.")
    if c == "RENUNCIA_CONFIRMADA":
        return ("Renunciou à vaga", COMISSAO, "Falta só a comissão registrar a renúncia. Não depende da pessoa.", "Consta a sua renúncia à vaga, confirmada com o código enviado ao seu e-mail, e o recibo foi enviado. Não falta nada seu: agora é a comissão que registra.", "Que a vaga está aceita: a renúncia veio depois do aceite. Se ela disser que não renunciou, encaminhe à comissão na hora.")
    if c == "DESFECHO_INDEFERIMENTO":
        return ("Convocação indeferida", FIM, "Esta convocação terminou, e a vaga volta à fila. Se cabe contestar este registro, quem diz é o Edital.", "A comissão registrou o indeferimento da sua convocação. O motivo escrito por ela é: “" + o["fundamento"] + "” Se cabe contestar, quem diz é o Edital. Em dúvida, escreva para " + o["canal"] + ".", "Que o prazo de recurso da classificação serve para isto: ele é de outro resultado. Nem que dá para mandar outro documento.")
    if c == "DESFECHO_ACEITE":
        return ("Vaga confirmada na convocação", NINGUEM, "A matrícula é feita fora do GPS, pelo setor responsável, que recebe os dados.", "A comissão confirmou a sua vaga, e não falta enviar nada pelo portal. A matrícula é feita pelo setor responsável, conforme o Edital. O GPS não informa se ela já foi concluída.", "Que a matrícula está efetivada: o GPS não registra isso.")
    if c == "PASSO_PENDENTE":
        etapa = re.search(r"etapa: (.+?)\.?$", o["porque"][0]); etapa = etapa.group(1) if etapa else "etapa"
        m = re.search(r"até (\S+?)\.? ", o["fazer"] + " "); o["prazo"] = m.group(1) if m else ""
        return (f"Falta um passo: {etapa}", PESSOA, o["consequencia"].replace("Se você não participar, deixa", "Quem não participa deixa").replace("e continua", "e continua"), f"Quem concorre pela reserva de vagas passa também por esta etapa: {etapa}. " + o["fazer"].replace("Está acontecendo até", "Ela vai até") + " " + o["consequencia"], "O dia e a hora: eles só valem depois de publicados. Nem que não participar elimina da seleção.")
    if c in ("PASSO_AGUARDA_RESULTADO", "PASSO_AGUARDA_COMISSAO"):
        return ("Aguardando o resultado da etapa", COMISSAO, "O resultado aparece na página da inscrição quando for publicado.", "Você não precisa fazer nada agora. O resultado desta etapa aparece na página da sua inscrição quando for publicado.", "O resultado, nem a data: ele ainda não foi publicado.")
    if c == "AGUARDANDO_CHAMADA":
        lista, pos, _ = lugar(o)
        return (f"Aguardando chamada: {pos}", NINGUEM, "Novas chamadas, se houver, são publicadas conforme o Edital. " + o.get("canal_da_chamada", ""), f"No resultado definitivo, você ficou em {pos} na lista {lista}. Você não precisa fazer nada agora. Se houver nova chamada, ela segue essa ordem. " + o.get("canal_da_chamada", ""), "Que houve aprovação, nem que haverá chamada: a posição não garante vaga.")
    if c == "AGUARDANDO_DEFINITIVO":
        lista, pos, _ = lugar(o); rec = o["recursos"][0] if o["recursos"] else None
        r = f" Seu recurso {rec['p']} foi {SITUACAO_DO_RECURSO.get(rec['s'], rec['s'])}." if rec else ""
        return (f"Resultado preliminar: {pos}" + (" · recurso em análise" if rec else ""), COMISSAO, "Os recursos são julgados, e depois sai o resultado definitivo, que pode mudar a posição.", f"No resultado preliminar, você está em {pos} na lista {lista}.{r} O resultado ainda pode mudar até o definitivo.", "Que a posição é final, nem a data da resposta ao recurso, se o Edital não a disser.")
    return ("Inscrição enviada: aguarda resultado", COMISSAO, "O resultado é publicado conforme o Cronograma do Edital.", f"Sua inscrição está enviada, com o protocolo {o['protocolo']}, e não falta nada seu agora. " + ("O e-mail de confirmação não saiu, e isso não muda a inscrição: baixe o comprovante no portal. " if any("confirmação por e-mail não saiu" in i for i in itens) else "") + "O resultado será publicado conforme o Edital.", "Que a inscrição foi aceita ou aprovada: enviada quer dizer só recebida no prazo.")

def cabeca(t, extra=""):
    folhas = "".join(f'<link rel="stylesheet" href="gps/{n}">' for n in ("tokens.css","base.css","moldura.css","componentes.css","formularios.css","tabelas.css","telas.css","percurso.css","apoio.css"))
    return f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E_(t)}</title>{folhas}{extra}</head>'

def estatica(h):
    """A página real, congelada: folhas locais, sem script, sem formulário que envie, sem endereço de sessão."""
    h = re.sub(r"<script.*?</script>|<input[^>]*csrf[^>]*>", "", h, flags=re.S)
    h = re.sub(r'(href|src)="/static/(?:[^"]*/)?([^"/?]+)(?:\?[^"]*)?"', r'\1="gps/\2"', h)
    h = re.sub(r'href="/gestao/apoio-ao-atendimento/"', 'href="index.html"', h); h = re.sub(r'href="/[^"]*"', 'href="#"', h); h = re.sub(r'action="[^"]*"', 'action="#"', h)
    return h

def eventos_da_pagina(h):
    bloco = h[h.find('id="linha-do-tempo"'):]; saida = []
    for p in re.findall(r'<li class="passo.*?</li>', bloco, re.S):
        t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.search(r"<h3>(.*?)<span", p, re.S).group(1))).strip()
        ps = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<p[^>]*>(.*?)</p>", p, re.S)]
        saida.append((ps[0], html.unescape(t), " ".join(ps[1:]), "p-recusa" in p))
    return saida

ACESSO = re.compile(r"código|portal|Guardou|Começou|Provou|Removeu um doc")
def historia(o, da_pagina, n):
    """Os marcos: o que a instituição fez (já gravado, hoje fora da tela) e os atos da pessoa que mudam a situação."""
    linhas = []
    for quando, que, extra in o["ev"]:
        if que == "cartao":
            q = re.search(r"— (\S+ \S+)", extra.get("publicacao", ""))
            if q: import datetime as dt; t = dt.datetime.fromisoformat(q.group(1)) - dt.timedelta(hours=3); linhas.append((t.strftime("%Y%m%d%H%M%S%f"), t.strftime("%d/%m/%Y %H:%M"), f"Publicado: {extra['natureza_rotulo'].lower()} de {extra['marco']}", f"{extra['lista']}: {extra['posicao']}º lugar", "inst"))
        elif que == "recurso": continue
        elif que == "recurso-": linhas.append((re.sub(r"\D", "", quando)[:20], quando[8:10]+"/"+quando[5:7]+"/"+quando[:4]+" "+quando[11:16], "Recorreu", f"Protocolo {extra}: {SITUACAO_DO_RECURSO.get(next(r['s'] for r in o['recursos'] if r['p']==extra))}", "pessoa"))
        else: linhas.append((re.sub(r"\D", "", quando)[:20], quando[8:10]+"/"+quando[5:7]+"/"+quando[:4]+" "+quando[11:16], que, extra, "inst"))
    for k, (quando, t, d, ruim) in enumerate(da_pagina):
        if ACESSO.search(t) and not (ruim and "enviar" in t): continue
        if t == "Recorreu" and o.get("recursos"): d = f"Protocolo {o['recursos'][0]['p']}: {SITUACAO_DO_RECURSO.get(o['recursos'][0]['s'], '')}"
        if n > 1 and o["edital"] not in quando: continue
        m = re.match(r"(\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d):(\d\d)", quando)
        linhas.append((m[3]+m[2]+m[1]+m[4]+m[5]+m[6]+f"{999999-k:06d}", f"{m[1]}/{m[2]}/{m[3]} {m[4]}:{m[5]}", t, d, "falhou" if ruim else "pessoa"))
    return sorted(linhas, reverse=True)

def cartao(o, itens, aberto, chave, varias):
    tit, (vez, cls), depois, diga, nao = orientar(o, itens)
    passo = o.get("passo") or (o.get("fazer") or "Nada por enquanto").rstrip(".")
    if o.get("codigo") == "CONVOCADO" and cls == "v-comissao": passo = "Nada: aguardar a comissão"
    if o.get("codigo") == "PASSO_PENDENTE": passo = "Participar da etapa. " + o["fazer"]
    porque = "; ".join(p.rstrip(".") for p in o.get("porque", [])) + "." if o.get("porque") else "Foi começada e não foi enviada."
    if o.get("codigo") == "DESFECHO_INDEFERIMENTO": porque = "A comissão registrou o indeferimento em 29/12/2026: “" + o["fundamento"] + "”"
    if o.get("codigo") == "DESFECHO_ACEITE": porque = o["porque"][0]
    docs = next((re.sub(r"^Documentos da convocação — |\.$", "", i) for i in itens if i.startswith("Documentos da convocação")), "")
    if o.get("codigo") == "CONVOCADO" and docs and cls == "v-comissao": passo += f" ({docs})"
    if o.get("onde"): passo += f". Onde: {o['onde']}"
    meta = f"{E_(o['perfil'])} · {E_(o['modalidade'])}" + (f" · protocolo {o['protocolo']}" if o["protocolo"] else "")
    if (o.get("codigo") or "").startswith(("DESFECHO", "RENUNCIA")): itens = [i for i in itens if not i.startswith(("Documentos da convocação", "Foi convocada"))]
    rec = next((m for m in (re.match(r"Pode recorrer (até .+?), de (.+)\.", i) for i in itens) if m), None); do_mesmo = (o.get("codigo") or "") == "AGUARDANDO_DEFINITIVO"
    outro = f"<dt>Recurso</dt><dd>{E_(rec[1][:1].upper() + rec[1][1:])}, de {E_(rec[2])}." + ("" if do_mesmo else " Não é desta convocação.") + "</dd>" if rec else ""
    itens = [i for i in itens if not i.startswith(("Não pode cancelar", "Não há prazo de recurso", "Pode recorrer", "Está convocada"))]
    itens = ["Desistir da vaga: a pessoa renuncia no portal, na página da inscrição, com um código enviado ao e-mail. " + RENUNCIA if i.startswith("Pode renunciar") else i for i in itens] or ["Nada mais neste momento."]
    outras = "".join(f"<li>{E_(i)}</li>" for i in itens)
    dl = f'<dt>O portal diz à pessoa</dt><dd>{E_(porque)}</dd><dt>O que a pessoa faz agora</dt><dd>{E_(passo)}</dd>' + (f"<dt>Prazo</dt><dd><strong>{E_(o['prazo'])}</strong></dd>" if o.get("prazo") else "") + f"<dt>O que vem depois</dt><dd>{E_(depois)}</dd>" + outro
    corpo = f'''<dl class="situacao-lida">{dl}</dl>
<div class="diga"><h4>O que dizer</h4><p id="diga-{chave}">{E_(diga)}</p><p class="nao-afirme"><strong>Não afirme:</strong> {E_(minus(nao))}</p>
<p class="rodape-do-diga"><button type="button" class="acao" data-copiar="diga-{chave}">Copiar o texto</button> <span class="nota-na-linha">Não basta, ou a pessoa contesta? Encaminhe à comissão deste Edital: <strong>{E_(o['canal'])}</strong></span></p></div>
<details class="o-mais"><summary>O que mais a pessoa pode fazer</summary><ul>{outras}</ul></details>'''
    topo = f'<span class="titulo-da-situacao">{E_(tit)}</span> <span class="vez {cls}">{vez}</span>'
    if varias:
        pz = f'<span class="prazo-na-linha">até {E_(o["prazo"])}</span>' if o.get("prazo") and cls == "v-pessoa" else ""
        return cls, o.get("prazo", ""), f'<details class="inscricao-p"{" open" if aberto else ""}><summary><span class="onde-p">Edital {o["edital"]} · {E_(o["perfil"])}</span><span class="linha-p">{topo} {pz}</span></summary><p class="meta-p">{meta}</p>{corpo}</details>'
    return cls, "", f'<article class="inscricao-p unica"><p class="onde-p">Edital {o["edital"]} · {meta}</p><h3>{topo}</h3>{corpo}</article>'

CSS = """
.faixa-do-prototipo{background:var(--azul-fundo);color:var(--azul);padding:.4rem 1rem;font-size:.875rem}
.confirme{color:var(--texto-fraco);font-size:.9375rem;margin:.1rem 0 1rem}
.pagina-p{display:grid;grid-template-columns:minmax(0,1fr) 19rem;gap:1.25rem;align-items:start}
.lado-p section{background:var(--branco);border:1px solid var(--borda);border-radius:6px;padding:.8rem .9rem;margin:0 0 1rem}
.lado-p h2{font-size:1rem;margin:0 0 .4rem}.lado-p p,.lado-p li{font-size:.9375rem;margin:.25rem 0;overflow-wrap:anywhere}.lado-p ul{list-style:none;margin:0;padding:0}
.inscricao-p{background:var(--branco);border:1px solid var(--borda);border-radius:6px;padding:.9rem 1.1rem;margin:0 0 .8rem}
.inscricao-p>summary{cursor:pointer;display:grid;gap:.15rem}.inscricao-p>summary::before{content:none}
.onde-p{margin:0;color:var(--texto-fraco);font-size:.9375rem}.meta-p{color:var(--texto-fraco);font-size:.9375rem;margin:.2rem 0 .4rem}
.inscricao-p h3{margin:.15rem 0 .5rem;font-size:1.25rem}.titulo-da-situacao{font-weight:700;font-size:1.0625rem}.unica .titulo-da-situacao{font-size:1.25rem}
.vez{display:inline-block;padding:.1rem .6rem;border-radius:999px;font-size:.8125rem;font-weight:600;vertical-align:middle;margin-left:.3rem}
.v-pessoa{background:var(--amarelo-fundo);color:var(--amarelo)}.v-comissao{background:var(--azul-fundo);color:var(--azul)}.v-ninguem{background:var(--cinza-fundo);color:var(--texto)}
.prazo-na-linha{white-space:nowrap;font-size:.9375rem;font-weight:600;margin-left:.3rem}
.situacao-lida{display:grid;grid-template-columns:12rem minmax(0,1fr);gap:.3rem .9rem;margin:.3rem 0 .8rem}.situacao-lida dt{color:var(--texto-fraco);font-weight:400;margin:0}.situacao-lida dd{margin:0;overflow-wrap:anywhere}
.diga{background:var(--verde-50);border-left:4px solid var(--verde);border-radius:4px;padding:.7rem .95rem}.diga h4{margin:0 0 .25rem;font-size:.9375rem}.diga p{margin:.25rem 0}.nao-afirme{color:var(--texto)}.rodape-do-diga{display:flex;gap:.8rem;align-items:center;flex-wrap:wrap}
.o-mais{margin:.6rem 0 0}.o-mais summary{cursor:pointer;font-weight:600}.o-mais ul{margin:.4rem 0 0;padding-left:1.1rem}
.titulo-da-lista{margin:0 0 .6rem;font-size:1.125rem}
.historia{list-style:none;margin:0;padding:0;background:var(--branco);border:1px solid var(--borda);border-radius:6px}.historia li{display:grid;grid-template-columns:9rem 7rem minmax(0,1fr);gap:.2rem .8rem;padding:.55rem 1rem;border-top:1px solid var(--borda);margin:0}.historia li:first-child{border-top:0}
.historia time{color:var(--texto-fraco);font-size:.875rem}.quem-h{font-size:.8125rem;font-weight:600}.h-inst{color:var(--azul)}.h-pessoa{color:var(--verde-texto)}.h-falhou{color:var(--vermelho)}.historia .det{color:var(--texto-fraco);font-size:.9375rem;display:block}
.abaixo{margin:1.4rem 0 0}.abaixo>summary{cursor:pointer;font-weight:600;font-size:1.0625rem}
@media (max-width:64rem){.pagina-p{grid-template-columns:minmax(0,1fr)}.situacao-lida{grid-template-columns:minmax(0,1fr)}.situacao-lida dd{margin-bottom:.4rem}.historia li{grid-template-columns:minmax(0,1fr)}}
"""
JS = "<script>document.querySelectorAll('[data-copiar]').forEach(b=>b.onclick=()=>{navigator.clipboard&&navigator.clipboard.writeText(document.getElementById(b.dataset.copiar).textContent);b.textContent='Copiado'})</script>"

def proposta(atual, chave):
    dados = DADOS[chave]; main = re.search(r"<main.*?</main>", atual, re.S).group(0); n = len(dados)
    nome = re.search(r"<h1>(.*?)</h1>", main).group(1); cpf = re.search(r'<p class="sub">(.*?)</p>', main, re.S).group(1)
    pag = eventos_da_pagina(main); blocos = {}
    for a in re.findall(r'<article class="inscricao-no-apoio".*?</article>', main, re.S):
        ed = re.search(r"Edital ([^ <]+)", a).group(1); blocos[ed] = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip().lstrip("✓– ") for x in re.findall(r'<li class="(?:nao-)?pode">(.*?)</li>', a, re.S)]
    prontos = []
    for k, o in enumerate(dados):
        o.setdefault("porque", []); o["impedida"] = "aviso-com-prazo" in main; o["fundamento"] = next((e[2] for e in o["ev"] if "registrou o resultado" in e[1]), "")
        prontos.append((o, blocos.get(o["edital"], []), k))
    ordem = {"v-pessoa": 0, "v-comissao": 1, "v-ninguem": 2}
    def chave_de(p):
        cls, pz, _ = cartao(dict(p[0]), p[1], False, p[2], True); m = re.match(r"(\d\d)/(\d\d)/(\d{4})", pz or ""); return (ordem[cls], m[3]+m[2]+m[1] if m else "9")
    prontos.sort(key=chave_de); cartoes = "".join(cartao(o, i, j == 0, k, n > 1)[2] for j, (o, i, k) in enumerate(prontos))
    vezes = [chave_de(p)[0] for p in prontos]; quantas = vezes.count(0)
    cab = f'<h2 class="titulo-da-lista">{n} inscrições: {"nenhuma depende" if not quantas else ("1 depende" if quantas == 1 else str(quantas) + " dependem")} da pessoa agora</h2>' if n > 1 else ""
    aviso = re.search(r'<div class="erro aviso-com-prazo".*?</div>', main, re.S); aviso = aviso.group(0) if aviso else ""
    outra = "".join(re.findall(r'<div class="aviso outra-conta".*?</div>', main, re.S))
    acesso = re.search(r'<section aria-labelledby="titulo-acesso">(.*?)</section>', main, re.S).group(1).replace("Consegue entrar no portal?", "Entra no portal?")
    msgs = re.search(r'<section aria-labelledby="titulo-mensagens">(.*?)</section>', main, re.S).group(1)
    linhas_m = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip() for s in re.findall(r"<summary>(.*?)</summary>", msgs, re.S)]
    linhas_m = [l for l in linhas_m if re.match(r"\d\d/", l)]; tom = lambda f: "d-ruim" if re.search("ecusad|não saiu|Interromp", f) else "d-bom" if "ceita" in f else "d-neutro"
    partes = [re.match(r"(\S+ \S+) (.+?)(?: Edital \S+)? (Aceita .*|Recusada .*|Não saiu.*|Interrompida .*|A mensagem .*|Não se sabe .*|Código usado .*)$", l) for l in linhas_m if "Código de acesso" not in l]
    ult = "".join(f'<li><span class="nota-na-linha">{m[1]}</span><br>{m[2]}<br><span class="desfecho {tom(m[3])}">{m[3]}</span></li>' for m in partes[:3] if m) or "<li>Nenhuma além de códigos de acesso.</li>"
    h = sorted({l for o, _, _ in prontos for l in [(*x, o["edital"]) for x in historia(o, pag, n)]}, reverse=True)
    quem = {"inst": "Instituição", "pessoa": "A pessoa", "falhou": "Não concluiu"}
    hist = "".join(f'<li><time>{x[1]}</time><span class="quem-h h-{x[4]}">{quem[x[4]]}</span><span>{E_(x[2])}{" · Edital " + x[5] if n > 1 else ""}<span class="det">{E_(x[3])}</span></span></li>' for x in h)
    tudo = re.search(r'<section aria-labelledby="titulo-linha".*?>(.*)</section>', main, re.S).group(1)
    novo = f'''<main id="conteudo" class="{re.search(r'<main[^>]*class="([^"]*)"', main).group(1) if re.search(r'<main[^>]*class="([^"]*)"', main) else ''}">
<h1>{nome}</h1><p class="confirme">{cpf.split(" · ")[0]} · Por telefone, confirme antes quem fala: o e-mail cadastrado e os seis números do CPF que aparecem aqui. A consulta fica registrada.</p>
{aviso}{outra}<div class="pagina-p"><div>{cab}{cartoes}
<section class="abaixo-h"><h2>História</h2><ol class="historia">{hist}</ol></section>
<details class="abaixo"><summary>Todas as mensagens que o GPS enviou ({len(linhas_m)})</summary>{msgs.replace("<h2", "<h3 hidden").replace("</h2>", "</h3>")}</details>
<details class="abaixo"><summary>Acessos e tentativas, um a um</summary>{tudo.replace("<h2", "<h3 hidden").replace("</h2>", "</h3>")}</details></div>
<aside class="lado-p"><section>{acesso}</section><section><h2>Últimas mensagens</h2><ul>{ult}</ul></section></aside></div></main>'''
    pagina = atual.replace(main, novo).replace("</head>", f"<style>{CSS}</style></head>").replace("</body>", JS + "</body>")
    return pagina

if __name__ == "__main__":
    a = gestao(["apoio"], "silvia.moraes"); inicio = a.get(APOIO).html
    for arq, termo, chave, fala in CASOS:
        r = procurar(a, termo); cru = a.get([x for x in links(r) if "pessoas/" in x][0]).html
        if arq == CASOS[0][0]:
            for u in set(re.findall(r'(?:href|src)="(/static/[^"]+)"', cru)):
                if not u.split("?")[0].endswith(".js"): (SAIDA / "gps" / u.split("?")[0].split("/")[-1]).write_bytes(urllib.request.urlopen(BASE + u).read())
        atual = estatica(cru); (SAIDA / f"{arq}-atual.html").write_text(atual); (SAIDA / f"{arq}.html").write_text(proposta(atual, chave)); print(arq)
    linhas = "".join(f'<tr><td>“{E_(f)}”</td><td><a href="{a}-atual.html">Hoje</a></td><td><a href="{a}.html">Proposta</a></td><td><a href="{a}-lado.html">Lado a lado</a></td></tr>' for a, _, _, f in CASOS)
    for a, _, _, f in CASOS:
        (SAIDA / f"{a}-lado.html").write_text(cabeca("Lado a lado", "<style>body{margin:0;padding:1rem}.dois{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.quadro{overflow:hidden;height:calc(100vh - 8rem);border:1px solid var(--borda)}iframe{width:1366px;height:calc((100vh - 8rem)/.68);border:0;transform:scale(.68);transform-origin:0 0}</style>") + f'<body><p><a href="index.html">Todos os casos</a> · “{E_(f)}”</p><div class="dois"><div><h2>Hoje</h2><div class="quadro"><iframe src="{a}-atual.html" title="Hoje"></iframe></div></div><div><h2>Proposta</h2><div class="quadro"><iframe src="{a}.html" title="Proposta"></iframe></div></div></div></body></html>')
    (SAIDA / "index.html").write_text(cabeca("Apoio ao atendimento: protótipo da segunda rodada", "<style>body{max-width:70rem;margin:0 auto;padding:1.5rem}</style>") + f'<body><h1>Apoio ao atendimento: a situação primeiro</h1><p>Protótipo da auditoria de 29/12/2026. Dados fictícios. Os mesmos candidatos, na tela de hoje e na proposta. Nada aqui está no GPS.</p><table><thead><tr><th>A pessoa diz</th><th>Hoje</th><th>Proposta</th><th></th></tr></thead><tbody>{linhas}</tbody></table></body></html>')
