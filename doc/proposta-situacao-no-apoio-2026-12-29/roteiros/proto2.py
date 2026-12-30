"""Protótipo da 247: a página da pessoa no Apoio, com o bloco REAL do portal e o que ajuda a responder.

Nenhum texto é escrito para uma pessoa. O bloco do portal é o HTML do portal; o resto sai de tabelas por situação.
Uso: proto2.py <dados2.json> <pasta de saída> [conta ...]
"""
import datetime as dt, html, json, re, sys
from hom import *
DADOS, SAIDA = json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2])
E_ = html.escape
AGORA = dt.datetime.now(dt.timezone.utc)
ACAO, ANALISE, AGUARDA, NADA, FIM = ("Ação necessária", "n-acao"), ("Em análise", "n-analise"), ("Aguardando próxima etapa", "n-aguarda"), ("Sem pendências", "n-nada"), ("Encerrada", "n-fim")
DIAS_DO_PROXIMO = 3
minus = lambda t: t[:1].lower() + t[1:]
maius = lambda t: t[:1].upper() + t[1:]
texto = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def item(o, ato): return next((i for i in o["itens"] if i["ato"] == ato), None)

def natureza(o):
    """De quem é a vez, pela situação do portal: uma tabela, e nenhuma regra nova."""
    c = o.get("codigo", "")
    if o["status"] == "CANCELADA" or o["efeito"]: return FIM
    if o["status"] == "RASCUNHO": return ACAO if (item(o, "enviar") or {}).get("pode") else FIM
    if c == "CONVOCADO":
        com = next((p[1] for p in o["conv"]["passos"] if p[2] == "agora"), "")
        return ACAO if "você" in com else ANALISE
    if c == "PASSO_PENDENTE": return ACAO
    if c.startswith("PASSO_AGUARDA") or o.get("recursos"): return ANALISE
    if c in ("DESFECHO_ACEITE", "DESFECHO_REGULARIZACAO", "NAO_CLASSIFICADO", "INSCRICAO_NAO_ACEITA"): return NADA
    if c.startswith(("DESFECHO", "RENUNCIA")) or c in ("ELIMINADO", "EDITAL_CANCELADO"): return FIM
    return AGUARDA

def prazo_da_acao(o):
    p = next((i["prazo"] for i in o["itens"] if i["ato"] in ("convocacao", "enviar", "identificacao") and i["pode"] and i["prazo"]), "")
    if p: return dt.datetime.fromisoformat(p)
    m = re.search(r"até (\d\d)/(\d\d)/(\d{4})", o.get("fazer", "")) if o.get("codigo") == "PASSO_PENDENTE" else None
    return dt.datetime(int(m[3]), int(m[2]), int(m[1]), 23, 59, tzinfo=dt.timezone(dt.timedelta(hours=-3))) if m else None

def quando(q): q = q.astimezone(dt.timezone(dt.timedelta(hours=-3))); return q.strftime("%d/%m/%Y às %Hh%M")

ATENCAO = {
 "CONVOCADO": "A vaga ainda depende do resultado da comissão. Não diga que está garantida.",
 "DESFECHO_ACEITE": "Vaga confirmada não é matrícula feita, e o GPS não sabe se a matrícula já foi concluída.",
 "AGUARDANDO_CHAMADA": "A posição não garante vaga. Não diga que a pessoa foi aprovada nem que será chamada.",
 "RENUNCIA_CONFIRMADA": "Se a pessoa disser que não renunciou, encaminhe à comissão no mesmo dia.",
 "DESFECHO_INDEFERIMENTO": "Só o Edital diz se cabe contestar este resultado. Não prometa recurso nem novo envio de documento.",
}
def atencao(o): return ATENCAO.get(o.get("codigo", ""), "")

def encaminhar(o):
    c, a = o.get("codigo", ""), o["canal"]
    quem = f"comissão deste Edital, em <strong>{E_(a)}</strong>"
    if c == "DESFECHO_ACEITE": return f"dúvida de matrícula: o setor que o Edital indica. Se o Edital não resolver, {quem}."
    if c == "DESFECHO_INDEFERIMENTO": return f"para contestar, ou perguntar se ainda há outra lista: {quem}."
    if c == "RENUNCIA_CONFIRMADA": return f"para desfazer ou contestar a renúncia: {quem}."
    if o["status"] == "SUBMETIDA" and natureza(o) in (ACAO, ANALISE): return f"se houver prazo perdido, pedido de exceção ou contestação: {quem}."
    return f"o que esta página não responder: {quem}."

def linhas(o):
    """O que o portal não junta num lugar só, e quem atende precisa para responder."""
    s, conv, doc, req = [], item(o, "convocacao"), item(o, "documentos"), item(o, "requerimento")
    limpa = lambda t: t.replace(" (treinamento)", "")
    if (e := item(o, "enviar")): s.append(("O que falta" if e["pode"] else "Por que não envia", e["frase"].split("Ainda falta: ")[-1] if "Ainda falta" in e["frase"] else e["frase"]))
    if conv and (m := re.search(r"A comissão devolveu: (.+)\.$", conv["frase"])): s.append(("Devolvido", limpa(m[1]) + ". Precisa " + ("levar de novo." if o["conv"].get("situacao") == "A_LEVAR" else "corrigir e enviar de novo.")))
    if doc:
        for parte in re.sub(r"^Documentos da convocação — |\.$", "", doc["frase"]).split("; "):
            r, _, n = parte.partition(": ")
            if r.startswith("só se for"): s.append(("Pergunte se é o caso", f"{n}: só quem está na condição que o Edital descreve precisa enviar."))
            else: s.append((maius(r.replace(", à espera de conferência", " e em conferência")), limpa(n)))
    if req and req["pode"]: s.insert(0, ("Falta", "Preencher e enviar o Requerimento de Matrícula."))
    elif req and "Já enviou" in req["frase"]: s.append(("Requerimento de Matrícula", "Recebido" + req["frase"].split("Matrícula")[-1]))
    if (m := (o.get("conv") or {}).get("meio")) and natureza(o) in (ACAO, ANALISE):
        s.append((m["titulo"] and "Compromisso presencial" or "Entrega", (m["titulo"] + ". " if m["titulo"] else "") + " ".join(f"{a}: {limpa(b).rstrip('.')}." for a, b in m["linhas"] if a in ("Quando", "Onde"))))
    for a in o.get("agenda", []):
        m = re.search(r"(\d\d)/(\d\d)/(\d{4}) às (\d\d)h(\d\d)", a); passou = bool(m) and dt.datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4]), int(m[5]), tzinfo=dt.timezone(dt.timedelta(hours=-3))) < AGORA
        s.append(("Horário que já passou" if passou else "Horário marcado", a.replace(" (treinamento)", "")))
    if o.get("cartoes") and "conv" not in o: s.append(("Convocação", "Nenhuma até agora."))
    if o.get("recomeca"): s.append(("Pode recomeçar", f"A cancelada não volta, mas a pessoa pode fazer nova inscrição até {o['recomeca']}."))
    for r in o.get("recursos", []): s.append(("Recurso apresentado", maius(r) + "."))
    if (r := item(o, "recorrer")) and r["pode"]: s.append(("Recurso, se quiser", maius(r["recursos"]) + "." + (" Não é contra o resultado da convocação." if o["resultado"] else "")))
    for f in o.get("recursos_fechados", []): s.append(("Recurso encerrado" if "terminou" in f else "Sem recurso", f + "."))
    if natureza(o) in (AGUARDA, ANALISE) and not o.get("conv") and o["proximas"]: s.append(("Próximas datas do Edital", "; ".join(o["proximas"][:2]) + "."))
    if o.get("retificado"): s.append(("O Edital mudou", "Foi atualizado depois da inscrição, e ela continua valendo. O que mudou está em “O que mudou”, na página do Edital."))
    return s

DESISTIR = "Pelo portal, na página da inscrição, com um código enviado ao e-mail. É definitivo: a pessoa deixa de concorrer neste curso, em todas as listas, e perde a vaga já aceita."
def bloco_do_portal(o):
    if o.get("bloco"):
        b = re.sub(r"<a [^>]*>(.*?)</a>", r'<span class="link-do-portal">\1</span>', o["bloco"], flags=re.S); b = re.sub(r' (?:id|aria-labelledby)="[^"]*"', "", b)
        return re.sub(r"<(/?)h2", r"<\1h5", re.sub(r"<(/?)h3", r"<\1h6", b))
    if o["status"] == "RASCUNHO": return '<section class="situacao-da-inscricao"><p class="rotulo-da-situacao provisoria">Inscrição não enviada</p><p>A inscrição ainda não foi enviada. Você poderá enviar depois de anexar o que falta.</p></section>'
    return f'<section class="situacao-da-inscricao"><p class="rotulo-da-situacao registrada">Inscrição cancelada</p><p>Cancelada em {o.get("cancelada") or o["enviada"]}.</p></section>'

def cartao(o, k, aberto, resposta):
    n, cls = natureza(o); p = prazo_da_acao(o) if cls == "n-acao" else None
    marcas = f'<span class="natureza {cls}">{n}</span>'
    if p: marcas += f'<span class="ate">até {quando(p)}</span>' + (f'<span class="natureza n-perto">Prazo próximo</span>' if (p - AGORA).days < DIAS_DO_PROXIMO else "")
    if (r := item(o, "recorrer")) and r["pode"] and cls not in ("n-fim", "n-nada"): marcas += '<span class="natureza n-recurso">Recurso disponível, se quiser</span>'
    dl = "".join(f"<dt>{E_(a)}</dt><dd>{E_(b)}</dd>" for a, b in linhas(o)) or "<dt>Nada a acrescentar</dt><dd>O portal já diz tudo.</dd>"
    at = f'<p class="atencao"><strong>Atenção:</strong> {E_(atencao(o))}</p>' if atencao(o) else ""
    mais = "".join(f"<li>{E_(x)}</li>" for x in (["Desistir da vaga. " + DESISTIR] if (item(o, "renunciar") or {}).get("pode") else []) + ([item(o, "cancelar")["frase"]] if (item(o, "cancelar") or {}).get("pode") else []))
    dados = "".join(f"<dt>{a}</dt><dd>{E_(b)}</dd>" for a, b in (("Curso ou vaga", o["perfil"]), ("Como concorre", o["modalidade"] or "Sem lista"), ("Protocolo", o["protocolo"] or "Só depois do envio"), ("Enviada em" if o["enviada"] else "Começada em", o["enviada"] or o["comecada"]), ("Documentos na inscrição", "; ".join(x.rstrip(", ") for x in o["documentos"]) or "Nenhum")))
    notas = "; ".join(f"{c['marco']}, {c['natureza'].lower()}, {c['lista']}: {c['posicao']}º lugar" + (f", {c['pontuacao']} pontos" if c["pontuacao"] else "") + (", posição compartilhada" if c["compartilhada"] else "") for c in o.get("cartoes", []) if c["posicao"])
    if notas: dados += f"<dt>Resultado publicado</dt><dd>{E_(notas)}</dd>"
    conf = f'<li>{"A confirmação por e-mail não saiu. O comprovante está no portal." }</li>' if "confirmação não saiu" in resposta or "confirmação não saiu" in resposta else ""
    return f'''<details class="cartao-247"{" open" if aberto else ""}><summary><span class="edital-247">Edital {E_(o["edital"])} · {E_(o["perfil"])}</span><span class="marcas">{marcas}</span></summary>
<div class="dupla"><div><h4>O que a pessoa vê no portal</h4><div class="moldura-do-portal">{bloco_do_portal(o)}</div></div>
<div><h4>Para responder</h4><dl class="responder">{dl}</dl>{at}<p class="encaminhe"><strong>Encaminhe</strong> {encaminhar(o)}</p><p class="caminhos-247"><a href="#">Página do Edital</a>{' <a href="#">Resultado publicado</a>' if o.get("cartoes") else ""}</p></div></div>
<div class="recolhidos"><details><summary>Dados da inscrição</summary><dl class="responder">{dados}</dl></details>{f'<details><summary>O que mais a pessoa pode fazer</summary><ul>{mais}</ul></details>' if mais else ""}{f'<details><summary>Resposta por e-mail</summary><blockquote>{resposta}</blockquote></details>' if resposta else ""}</div></details>'''

IDENTIDADE = '''<details class="quem-fala"><summary><strong>Antes de falar da inscrição:</strong> confirme nome, e-mail cadastrado e CPF. A outra pessoa, mesmo da família, só informação pública. <span class="link-do-portal">O que posso dizer</span></summary>
<table><tr><th>Informação do Edital, datas e resultado publicado</th><td>Pode dizer a qualquer pessoa.</td></tr>
<tr><th>Situação da inscrição, prazos, pendências e documento devolvido</th><td>Peça o nome completo, o e-mail cadastrado e o CPF. Confira com a tela, sem ler em voz alta o que ela mostra. Se algo não bater, não confirme nem que há inscrição.</td></tr>
<tr><th>Lista de cotas ou de deficiência, motivo de indeferimento e o que se decidiu numa verificação</th><td>Não diga por telefone. Oriente a pessoa a entrar no portal, onde ela lê o mesmo texto, ou responda ao e-mail cadastrado.</td></tr>
<tr><th>E-mail perdido, ou troca de cadastro</th><td>Só pela recuperação de acesso.</td></tr>
<tr><th>Mãe, amigo, advogado</th><td>Só informação pública.</td></tr></table>
<p class="nota">Procedimento em proposta, à espera de validação da instituição.</p></details>'''

def vocab(h):
    for a, b in (("Aceita pelo servidor de correio", "Saiu do GPS"), ("Código usado às", "Recebida: código usado às"), (": a mensagem foi recebida", ""), ("Interrompida antes de sair", "Não foi enviada: deixou de ser necessária"), ("Recusada pelo servidor de correio", "Recusada pelo e-mail da pessoa"), ("Identificador, para o setor de correio", "Código da mensagem, para o setor de correio"), ("“Aceita” quer dizer que o servidor de correio recebeu a mensagem. Se ela chegou à caixa da pessoa, o GPS não sabe.", "“Saiu do GPS” não garante que chegou: isso o GPS não sabe.")): h = h.replace(a, b)
    return h

def mensagens(m):
    lis = re.findall(r"<li>\s*<details>.*?</details>\s*</li>(?=\s*(?:<li>|</ul>))", m, re.S); cod = [l for l in lis if "Código de acesso" in l[:900]]; outras = [l for l in lis if l not in cod]
    def rot(l): return texto(re.search(r"<summary>(.*?)</summary>", l, re.S).group(1))
    cab = f'<ul class="mensagens-enviadas">{"".join(outras)}</ul>' if outras else '<p class="vazio">Nenhuma mensagem além de códigos de acesso.</p>'
    grupo = f'<details class="recolhe"><summary>Códigos de acesso: {len(cod)}, o último em {rot(cod[0])[:16]} ({minus(vocab(rot(cod[0])[17:]).replace("Código de acesso ", ""))})</summary><ul class="mensagens-enviadas">{"".join(cod)}</ul></details>' if cod else ""
    return vocab(cab + grupo) + '<p class="nota">“Saiu do GPS” não garante que chegou: isso o GPS não sabe.</p>'

SO_ACESSO = re.compile(r"[Cc]ódigo|Entrou no portal|Confirmou")
def historia(insc, main, n):
    saida, tent = [], []
    for o in insc:
        for q, quem, que, det in o["ev"]: t = dt.datetime.fromisoformat(q).astimezone(dt.timezone(dt.timedelta(hours=-3))); saida.append((t.strftime("%Y%m%d%H%M%S"), t.strftime("%d/%m/%Y %Hh%M"), quem, que, det, o["edital"]))
    h = main[main.find('id="linha-do-tempo"'):]
    for p in re.findall(r'<li class="passo.*?</li>', h, re.S):
        t = texto(re.search(r"<h3>(.*?)<span", p, re.S).group(1)); ps = [texto(x) for x in re.findall(r"<p[^>]*>(.*?)</p>", p, re.S)]; m = re.match(r"(\d\d)/(\d\d)/(\d{4}) (\d\d):(\d\d):(\d\d)", ps[0]); ch = m[3]+m[2]+m[1]+m[4]+m[5]+m[6]
        ed = (re.search(r"Edital (\S+)", ps[0]) or [0, ""])[1]; ruim = "p-recusa" in p
        if SO_ACESSO.search(t): tent.append((ch, ps[0][:16], t, " ".join(ps[1:]), ruim)); continue
        if t == "Recorreu": continue
        saida.append((ch, f"{m[1]}/{m[2]}/{m[3]} {m[4]}h{m[5]}", "falhou" if ruim else "pessoa", t, re.sub(r", [\d,]+ (?:KB|bytes|MB)\.", ".", " ".join(ps[1:])), ed))
    saida.sort(key=lambda x: x[0], reverse=True); quem = {"inst": "Instituição", "pessoa": "A pessoa", "falhou": "Não concluiu"}
    li = "".join(f'<li><time>{x[1]}</time><span class="quem-h h-{x[2]}">{quem[x[2]]}</span><span>{E_(x[3])}{" · Edital " + x[5] if n > 1 and x[5] else ""}{f"<span class=det>{E_(x[4])}</span>" if x[4] else ""}</span></li>' for x in saida)
    grupos = []
    for ch, q, t, det, ruim in tent:
        if grupos and grupos[-1][1] == t and grupos[-1][2] == det: grupos[-1][3] += 1; grupos[-1][4] = q
        else: grupos.append([q, t, det, 1, q])
    ac = "".join(f'<li><time>{q}</time><span>{E_(t)}{f" ({v} vezes, desde {d[-5:]})" if v > 1 else ""}<span class="det">{E_(det)}</span></span></li>' for q, t, det, v, d in grupos)
    return f'<ol class="historia">{li}</ol>', f'<details class="recolhe"><summary>Entradas no portal e pedidos de código ({len(tent)})</summary><ol class="historia curta">{ac}</ol></details>' if tent else ""

CSS = Path(__file__).with_name("proto2.css").read_text()
def pagina(cru, conta):
    insc = DADOS[conta]["inscricoes"]; main = re.search(r"<main.*?</main>", cru, re.S).group(0); n = len(insc)
    resp = {}
    for a in re.findall(r'<article class="inscricao-no-apoio".*?</article>', main, re.S): resp[re.search(r"Edital ([^ <]+)", a).group(1)] = (re.search(r"<blockquote[^>]*>(.*?)</blockquote>", a, re.S) or [0, ""])[1]
    ordem = {"n-acao": 0, "n-analise": 1, "n-aguarda": 2, "n-nada": 3, "n-fim": 4}
    def chave(o): p = prazo_da_acao(o); return (ordem[natureza(o)[1]], p.timestamp() if p and natureza(o) == ACAO else 9e12)
    insc = sorted(insc, key=chave); ac = sum(natureza(o) == ACAO for o in insc)
    cab = f'<h2 class="quantas">{n} inscrições: {"nenhuma exige ação agora" if not ac else f"{ac} com ação necessária"}</h2>' if n > 1 else "" if n else '<p class="vazio">Tem conta, e não começou nenhuma inscrição nesta unidade.</p>'
    cards = "".join(cartao(o, k, k == 0, resp.get(o["edital"], "")) for k, o in enumerate(insc))
    av = re.search(r'<div class="erro aviso-com-prazo".*?</div>', main, re.S)
    aviso = ""
    if av: tel = re.search(r"<strong>(\(\d+\)[^<]+)</strong>", av.group(0)); aviso = f'<div class="erro aviso-com-prazo" role="alert"><p><strong>O e-mail da pessoa recusa as nossas mensagens, e há prazo correndo.</strong> Sem o e-mail, ela não recebe o código nem entra no portal. {"Telefone: <strong>" + tel[1] + "</strong>." if tel else ""} O caminho é <a href="#">recuperar o acesso</a>: ela apresenta um documento, ou o requerimento assinado, e outra pessoa da equipe aprova. O prazo não para.</p></div>'
    outra = "".join(re.findall(r'<div class="aviso outra-conta".*?</div>', main, re.S))
    ac_sec = re.search(r'<section aria-labelledby="titulo-acesso">(.*?)</section>', main, re.S).group(1); ver = re.search(r'<p class="desfecho[^"]*">(.*?)</p>', ac_sec, re.S)
    acesso = f'<details class="acesso-247"><summary><strong>Entra no portal?</strong> {ver.group(0).replace("<p", "<span").replace("</p>", "</span>")}</summary>{re.sub(r"<h2.*?</h2>|<p class=.desfecho.*?</p>", "", ac_sec, flags=re.S).replace("principal</span>", "principal: os avisos vão para este</span>").replace("Última mensagem aceita pelo servidor em", "Última mensagem saiu do GPS em").replace("nenhum código usado no período guardado", "nenhum código usado de lá para cá")}</details>'
    msgs = re.search(r'<section aria-labelledby="titulo-mensagens">(.*?)</section>', main, re.S).group(1)
    hist, acess = historia(insc, main, n)
    nome = re.search(r"<h1>(.*?)</h1>", main).group(1); cpf = re.search(r'<p class="sub">(.*?)</p>', main, re.S).group(1)
    novo = f'''<main id="conteudo"><h1>{nome}</h1><p class="sub">{cpf} · inscrições na unidade Cefor; as de outra unidade não aparecem aqui</p>{IDENTIDADE}{aviso}{outra}{cab}{cards}{acesso}
<section><h2>História</h2>{hist}{acess}</section><section><h2>Mensagens que o GPS enviou</h2>{mensagens(msgs)}</section></main>'''
    h = cru.replace(main, novo).replace("</head>", f"<style>{CSS}</style></head>")
    h = re.sub(r"<script.*?</script>|<input[^>]*csrf[^>]*>", "", h, flags=re.S); h = re.sub(r'(href|src)="/static/(?:[^"]*/)?([^"/?]+)(?:\?[^"]*)?"', r'\1="gps/\2"', h)
    return h
