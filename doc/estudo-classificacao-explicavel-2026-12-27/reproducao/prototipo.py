"""Gera prototipos.html: moldura e folhas reais do GPS, dados do motor real (d_*.json)."""
import json,re,html,sys,pathlib
AQUI=pathlib.Path(__file__).resolve().parent; S=AQUI/"dados"; R=AQUI.parents[2]; ST=R/"backend/processo_seletivo"
J=lambda n: json.load(open(S/f"d_{n}.json")); A=J("154"); A2=J("154c"); X=J("estudo"); C=J("cotas"); Q=J("percurso")
h=html.escape
def pt(v,casas=2): return "—" if v is None else f"{float(v):.{casas}f}".replace(".",",")
def valor(tipo,v):
    if v is None: return "não informado"
    if re.match(r"\d{4}-\d\d-\d\d$",v): return "/".join(reversed(v.split("-")))
    return (pt(v) if tipo=="MAIOR_PONTUACAO_NA_ETAPA" else str(v))
def curto(cr):
    # A frase publicada do critério, sem o "informado na inscrição" que a linha não precisa repetir.
    return re.sub(r",? informad[oa] na inscrição","",cr["texto"]).replace("maior número de","maior")
def crit(M,i): return next(c for c in M["criterios"] if c["id"]==i)
NOTA="a mesma nota"
def frase(M,L,k):
    x=L["linhas"][k]; p=x["par"]
    if p:
        y=L["linhas"][k-1]
        if p["criterio"] is None: return f"Mesma nota de {h(y['nome'])}, e nenhum critério separou: dividem a posição"
        c=crit(M,p["criterio"]); f=f"Mesma nota de {h(y['nome'])}, que tem <strong>{h(curto(c))}</strong>: {valor(c['tipo'],p['frente'])}, contra {valor(c['tipo'],p['este'])}"
        if p["iguais"]: f+="; igual em "+h(", ".join(re.sub("^maior ","",curto(crit(M,q["criterio"]))) for q in p["iguais"]))
        return f
    if x["grupo"]>1:
        n=L["linhas"][k+1]["par"]; c=crit(M,n["criterio"]); q=x["grupo"]-1
        return f"Mesma nota de {'outra pessoa' if q==1 else 'outras '+str(q)+' pessoas'}; à frente por <strong>{h(curto(c))}</strong>: {valor(c['tipo'],x['valores'][c['id']])}"
    return "Pela nota"
def outras(M,L,x):
    o=[]
    for l in M["listas"]:
        if l["id"]==L["id"]: continue
        z=next((y for y in l["linhas"] if y["id"]==x["id"]),None)
        if z: o.append(f"{h(l['nome'])}: {z['pos']}º, {'dentro' if z['dentro'] else 'fora'} da faixa prevista ({l['alvo']+l['suplentes']})")
        elif x["mod"]==l["id"]: o.append(f"{h(l['nome'])}: sem posição")
    return o or ["Concorre só nesta lista."]
def tab_empate(M,L,x):
    g=[y for y in L["linhas"] if y["pts"]==x["pts"]]; ef=[]
    for c in M["criterios"]:
        usado=any(y["par"] and (y["par"]["criterio"]==c["id"] or any(i["criterio"]==c["id"] for i in y["par"]["iguais"])) for y in g)
        ef.append("Separou" if any(y["par"] and y["par"]["criterio"]==c["id"] for y in g[1:]) else ("Não separou" if usado else "Não foi preciso"))
    cab="".join(f"<th scope='col'>{i}º {h(curto(c))}</th>" for i,c in enumerate(M["criterios"],1))
    ls="".join(f"<tr{' class=este' if y['id']==x['id'] else ''}><th scope='row'>{y['pos']}º {h(y['nome'])}</th>"+"".join(f"<td class='{'usado' if e=='Separou' else 'nao-usado'}'>{valor(c['tipo'],y['valores'][c['id']])}</td>" for c,e in zip(M["criterios"],ef))+"</tr>" for y in g)
    return f"<div class='tabela-rolavel'><table class='comparacao'><caption>Quem tem {pt(x['pts'])}, critério a critério</caption><thead><tr><th scope='col'>Pessoa</th>{cab}</tr></thead><tbody>{ls}</tbody><tfoot><tr><th scope='row'>Efeito</th>{''.join(f'<td>{e}</td>' for e in ef)}</tr></tfoot></table></div>"
def conta(D_,M,x):
    b=D_["barema"].get(x["id"])
    if b:
        li="".join(f"<tr><th scope='row'>{h(c['nome'])}</th><td>{(str(q)+' meses') if q is not None else '—'}</td><td class='numero'>{pt(p)} <span class='de'>de {pt(c['max'],0)}</span></td></tr>" for c,(q,p) in zip(D_["baremaCriterios"],b))
        return f"<table class='conta'><caption>Como chegou a {pt(x['pts'])}: a ficha da Prova de Títulos</caption><thead><tr><th scope='col'>Critério do barema</th><th scope='col'>Comprovado</th><th scope='col' class='numero'>Pontos</th></tr></thead><tbody>{li}</tbody><tfoot><tr><th scope='row' colspan='2'>Soma</th><td class='numero'>{pt(x['pts'])}</td></tr></tfoot></table>"
    et={e["id"]:e for e in D_["etapas"]}; ps=[(et[i]["name"],float(et[i]["weight"]),float(x["notas"][i])) for i in M["etapas"]]
    li="".join(f"<tr><th scope='row'>{h(n)}</th><td class='numero'>{pt(v)}</td><td class='numero'>{w:.0f}</td><td class='numero'>{pt(v*w)}</td></tr>" for n,w,v in ps); sw=sum(w for _,w,_ in ps); st=sum(v*w for _,w,v in ps)
    return f"<table class='conta'><caption>Como chegou a {pt(x['pts'])}: média ponderada, arredondada uma vez, no fim</caption><thead><tr><th scope='col'>Etapa</th><th scope='col' class='numero'>Nota</th><th scope='col' class='numero'>Peso</th><th scope='col' class='numero'>Nota × peso</th></tr></thead><tbody>{li}</tbody><tfoot><tr><th scope='row' colspan='2'>{pt(st)} ÷ {sw:.0f}</th><td class='numero' colspan='2'>{pt(x['pts'])}</td></tr></tfoot></table>"
def alvo_por_extenso(M,L):
    n=L["alvo"]; s=f", mais {L['suplentes']} suplentes" if L["suplentes"] else ", sem suplentes"
    return (f"{n} classificados, número fixo no Edital" if M["regra"]["targetKind"]=="FIXED" else f"{n} {'vagas' if n>1 else 'vaga'} do quadro nesta lista")+s
def limite(M,L,verbo="iria"): return f"<tr class='limite'><td colspan='5'><span>Até aqui {verbo} a faixa: {alvo_por_extenso(M,L)}</span></td></tr>"
def tabela(D_,M,L,aberto=(),verbo="iria",marcas=True):
    t=[]; mods=D_["mods"]
    for k,x in enumerate(L["linhas"]):
        m=""
        if marcas and L["id"] and x["pela_ampla"]: m=" <span class='selo selo-ampla'>entraria pela ampla</span>"
        det=f"<div class='por-que'>{conta(D_,M,x)}{tab_empate(M,L,x) if x['grupo']>1 else ''}<p class='outras'><strong>Nas outras listas:</strong> {'; '.join(outras(M,L,x))}</p></div>"
        op=" open" if x["pos"] in aberto else ""
        t.append(f"<tr class='{'empatada' if x['par'] or x['grupo']>1 else ''}'><td>{x['pos']}º</td><td>{h(x['nome'])}<span class='prot'>{x['prot']}</span></td><td>{h(mods.get(x['mod'] or '','Ampla concorrência'))}{m}</td><td class='numero'>{pt(x['pts'])}</td><td class='razao'><details{op} name='pq'><summary>{frase(M,L,k)}</summary></details></td></tr>"+f"<tr class='detalhe'{'' if op else ' hidden'}><td colspan='5'>{det}</td></tr>")
        if x["dentro"] and (k+1==len(L["linhas"]) or not L["linhas"][k+1]["dentro"]): t.append(limite(M,L,verbo))
    return f"<div class='tabela-rolavel'><table class='tabela ordem'><thead><tr><th scope='col'>Posição</th><th scope='col'>Participante</th><th scope='col'>Modalidade</th><th scope='col' class='numero'>Pontuação</th><th scope='col'>Por que nesta posição</th></tr></thead><tbody>{''.join(t)}</tbody></table></div>"
def resumo(itens): return "<ul class='resumo'>"+"".join(f"<li><strong>{v}</strong>{r}</li>" for v,r in itens)+"</ul>"
def abas(M,L,base): return "<nav class='recortes' aria-label='Listas'><ul class='abas'>"+"".join(f"<li>{'<span aria-current=true>'+h(l['nome'])+'</span>' if l is L else '<a href=#'+base+str(i)+'>'+h(l['nome'])+'</a>'}</li>" for i,l in enumerate(M["listas"]))+"</ul></nav>"
def regra(D_,M,L):
    n=len(L["linhas"])+len(L["sem"]); des="; ".join(f"{i}º {h(c['texto'])}" for i,c in enumerate(M["criterios"],1))
    quem=f"{n} inscrições do {h(D_['perfil'])}: todas, inclusive as cotistas" if not L["id"] else f"{n} inscrições que se autodeclararam nesta modalidade. Elas também estão na ampla"
    return f"<section class='regra' aria-label='Como a ordem foi formada'><h2>Como esta ordem se forma</h2><dl class='linhas'><div><dt>Quem entra:</dt> <dd>{quem}</dd></div><div><dt>Nota:</dt> <dd>{NOTA_[D_['edital']]}</dd></div><div><dt>Desempate:</dt> <dd>{des}</dd></div><div><dt>Faixa:</dt> <dd>{alvo_por_extenso(M,L)}. É outro ato, emitido depois desta ordem</dd></div></dl></section>"
NOTA_={A["edital"]:"Prova de Títulos, soma da ficha do barema (até 100), 2 casas",X["edital"]:"média ponderada das Etapas do marco, 2 casas, meio para cima"}
def emp(L): return sum(x["grupo"]>1 for x in L["linhas"])
def numeros(L): return resumo([(len(L["linhas"]),"Com posição"),(len(L["sem"]),"Sem posição"),(emp(L),"Com a mesma nota de alguém"),(sum(x["residual"] for x in L["linhas"]),"Em empate sem solução"),(sum(x["dentro"] for x in L["linhas"]),"Na faixa prevista")])
def atencao(M,L):
    o=[]
    for z in L["sem"]:
        if not z["cons"]: o.append(f"<li><strong>{h(z['nome'])} ainda não tem resultado</strong> na Prova de Títulos, e fica sem posição. Quando o resultado sair, esta ordem fica obsoleta, e a faixa pode mudar. <a href='#'>Abrir a distribuição da Etapa</a></li>")
    ds=[i for i,x in enumerate(L["linhas"]) if x["dentro"]]
    if ds and ds[-1]+1<len(L["linhas"]):
        a,b=L["linhas"][ds[-1]],L["linhas"][ds[-1]+1]
        if a["pts"]==b["pts"]:
            c=crit(M,b["par"]["criterio"]); g=[y for y in L["linhas"] if y["pts"]==a["pts"]]
            o.append(f"<li><strong>O último lugar da faixa se decide no desempate.</strong> {len(g)} pessoas têm {pt(a['pts'])}; {h(a['nome'])} ({a['pos']}º) fica dentro e {h(b['nome'])} ({b['pos']}º), fora, pelo critério “{h(curto(c))}”: {valor(c['tipo'],b['par']['frente'])} contra {valor(c['tipo'],b['par']['este'])}.</li>")
    if L["id"]:
        t=[x for x in L["linhas"] if x["dentro"] and x["pela_ampla"]]
        if t: o.append(f"<li><strong>{len(t)} das {len(ds)} pessoas da faixa também estão dentro das vagas da ampla</strong> ({h(', '.join(x['nome'] for x in t))}). Se for assim na ocupação, {len(t)} das {L['vagas']} vagas desta lista pedem a faixa seguinte.</li>")
    return f"<section class='aviso olhe'><h2>Antes de classificar, olhe</h2><ul>{''.join(o)}</ul></section>" if o else ""
def sem(L):
    r=""
    if L["sem"]: r+="<section><h2>Sem posição nesta lista</h2><div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Participante</th><th scope='col'>Por quê</th></tr></thead><tbody>"+"".join(f"<tr><td>{h(z['nome'])}<span class='prot'>{z['prot']}</span></td><td>{'Eliminação: ' if z['cons'] else ''}{h(re.sub(r'(,\d\d)00',r'\1',z['motivo']))}</td></tr>" for z in L["sem"])+"</tbody></table></div></section>"
    n=len(L["fora"]); 
    if n: r+=f"<section><h2>Inscrições que não chegaram a esta classificação</h2><div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Participante</th><th scope='col'>Por quê</th></tr></thead><tbody>"+"".join(f"<tr><td>{h(z['nome'])}<span class='prot'>{z['prot']}</span></td><td>{h(re.sub(r'(,\d\d)00',r'\1',z['motivo']))}</td></tr>" for z in L["fora"])+"</tbody></table></div></section>"
    return r
def cab(t,sub,meta=""): return f"<h1>{t}</h1><p class='sub'>{sub}</p>{meta}"
M=A["marcos"][0]; T=[]
def tela(i,titulo,oque,corpo): T.append((i,titulo,oque,corpo))
for i,L in enumerate(M["listas"]):
    tela(f"ordem{i}","1 · A lista, com o porquê" if i==0 else None,"A mesma página de hoje (Classificar a lista). Entram: as regras em quatro linhas, o que olhar antes, a coluna do porquê e a linha da faixa.",
      cab(h(M["nome"]),"Polo Alegre — ordem calculada agora, pela versão vigente do Edital")+abas(M,L,"ordem")+f"<p class='aviso'>Esta lista ainda não foi classificada. O que está abaixo é o cálculo de agora: abrir esta página não grava nada.</p>"+numeros(L)+atencao(M,L)+regra(A,M,L)+f"<section><h2>Ordem calculada — {h(L['nome'])}</h2>"+tabela(A,M,L,aberto={25} if i==0 else ({10} if i==2 else set()))+"</section>"+sem(L)+"<section><h2>Classificar a lista</h2><form class='confirmar' onsubmit='return false'><p><strong>Classificar é irreversível.</strong> O botão abre a conferência do que será gravado, e nada é gravado antes de você confirmar nela.</p><p class='acoes'><a class='botao' href='#confirma'>Conferir antes de classificar</a></p></form></section>")
L=M["listas"][0]
def confirma(mudou):
    a=L if not mudou else A2["marcos"][0]["listas"][0]; hu="Hugo Ferraz"
    bl=""
    if mudou:
        bl="""<section class='aviso mudou'><h2>O cálculo mudou desde a sua leitura</h2><p>Entre a abertura da página e agora, <strong>1 resultado foi consolidado</strong>. Confira o efeito antes de classificar.</p><div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Quem</th><th scope='col'>Quando você leu</th><th scope='col'>Agora</th><th scope='col'>Por quê</th></tr></thead><tbody>
<tr><td>Nilton Lacerda<span class='prot'>INS-2026-0062</span></td><td>Sem posição</td><td><strong>25º</strong> · 50,00 · entra na faixa</td><td>Resultado da Prova de Títulos consolidado</td></tr>
<tr><td>Hugo Ferraz<span class='prot'>INS-2026-0056</span></td><td>25º · 49,00 · na faixa</td><td><strong>26º</strong> · 49,00 · sai da faixa</td><td>Nilton Lacerda passou à frente, pela nota</td></tr></tbody></table></div><p>Outras 36 pessoas, da 26ª à 61ª posição, descem uma posição. Nenhuma delas muda de lado na faixa. Nas listas PcD e PPI, nada mudou.</p></section>"""
    ult=[x for x in a["linhas"] if x["dentro"]][-1]
    pend="" if mudou else "<section class='aviso'><h2>1 inscrição sem resultado</h2><p><strong>Nilton Lacerda</strong> ainda não tem resultado na Prova de Títulos e fica sem posição. Quando o resultado sair, esta ordem fica obsoleta, e sucedê-la exigirá motivo.</p></section>"
    return cab("Confira antes de classificar a lista","Classificação pela Prova de Títulos — Polo Alegre, Edital 154/2027")+"<p class='ajuda'>Classificar grava um <strong>ato imutável</strong>, com a ordem que o GPS recalcula na hora. Se algo mudar entre esta página e o clique, o GPS recusa e mostra o que mudou.</p>"+bl+pend+f"<section class='consequencias'><h2>O que será gravado</h2><p class='recorte-do-ato'>Lista: <strong>Ampla concorrência</strong></p>"+resumo([(len(a["linhas"]),"Com posição"),(len(a["sem"]),"Sem posição"),(emp(a),"Com a mesma nota de alguém"),(sum(x["residual"] for x in a["linhas"]),"Em empate sem solução")])+f"<dl class='linhas'><div><dt>Último da faixa prevista:</dt> <dd>{h(ult['nome'])}, {ult['pos']}º, {pt(ult['pts'])}. A faixa é outro ato, e não sai agora</dd></div><div><dt>Este ato:</dt> <dd>é o primeiro desta lista</dd></div><div><dt>Decisões de recurso:</dt> <dd>nenhuma citada</dd></div></dl></section><form class='confirmar' onsubmit='return false'><p class='salvar'><a class='botao' href='#ato'>Classificar a lista</a> <a class='acao' href='#ordem0'>Voltar à lista</a></p></form>"
tela("confirma","2 · A conferência","A página de confirmação que já existe. Ganha o último da faixa prevista e nomeia quem falta avaliar.",confirma(False))
tela("mudou","3 · Quando algo muda","O GPS já recusa gravar cálculo que mudou. Falta dizer o que mudou: hoje a tela só avisa que mudou.",confirma(True))
# 4 marco
lin="".join(f"<tr><th scope='row'><a href='#ordem{i}'>{h(l['nome'])}</a></th><td class='numero'>{len(l['linhas'])}</td><td class='numero'>{len(l['sem'])}</td><td class='numero'>{emp(l)}</td><td class='numero'>{sum(x['dentro'] for x in l['linhas'])} de {len(l['linhas'])}</td><td>{'—' if not l['id'] else str(sum(x['dentro'] and x['pela_ampla'] for x in l['linhas']))+' também dentro das vagas da ampla'}</td></tr>" for i,l in enumerate(M["listas"]))
un=len({x["id"] for l in M["listas"] for x in l["linhas"] if x["dentro"]})
tela("marco","4 · As três listas juntas","O gesto “Classificar 3 listas” grava três atos de uma vez, e hoje mostra só contagens. Ganha as mesmas colunas e os mesmos alertas de cada lista.",
 cab("Confira antes de confirmar","Classificar as listas do marco — Classificação pela Prova de Títulos, Polo Alegre, Edital 154/2027")+"<p class='ajuda'>Cada lista recebe um <strong>ato próprio e imutável</strong>. Se uma delas mudar antes da gravação, só ela é recusada.</p>"
 +"<section class='aviso olhe'><h2>Antes de classificar, olhe</h2><ul><li><strong>Ampla:</strong> Nilton Lacerda ainda não tem resultado; e o último lugar da faixa se decide no desempate, pelo tempo de experiência.</li><li><strong>PPI:</strong> o último lugar da faixa se decide no desempate, pela data de nascimento.</li></ul></section>"
 +f"<section class='consequencias'><h2>Serão classificadas (3)</h2><div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Lista</th><th scope='col' class='numero'>Com posição</th><th scope='col' class='numero'>Sem posição</th><th scope='col' class='numero'>Com nota igual</th><th scope='col' class='numero'>Faixa prevista</th><th scope='col'>Quem está em duas faixas</th></tr></thead><tbody>{lin}</tbody></table></div><p><strong>{un} pessoas diferentes</strong> estariam em alguma faixa. As faixas somam {sum(sum(x['dentro'] for x in l['linhas']) for l in M['listas'])} lugares porque quem concorre pela reserva também está na ampla.</p></section><form class='confirmar' onsubmit='return false'><p class='salvar'><a class='botao' href='#ato'>Classificar 3 listas</a> <a class='acao' href='#ordem0'>Voltar ao marco</a></p></form>")
# 5 percurso
P=Q["p"]; ME={m["nome"]:m for m in X["marcos"]}
def passo(cls,t,d,sel=""): return f"<li class='passo-p {cls}'><h3>{t}{sel}</h3>{d}</li>"
def selo(c,t): return f" <span class='selo selo-{c}'>{t}</span>"
def percurso(n):
    p=P[n]; o=[]; et={e["name"]:e for e in X["etapas"]}
    feitos={r[1]:r for r in p["res"]}; parou=False
    def etapa(nome):
        nonlocal parou
        r=feitos.get(nome)
        if not r: 
            if not parou: o.append(passo("nao",h(nome),"<p>Não participou.</p>"))
            return
        el=r[3]!="Habilitada"; e=et[nome]
        d=f"Nota {pt(r[2])}" + (f", mínima {pt(e['minimumScore'])}" if e["minimumScore"] else "")+(f", peso {float(e['weight']):.0f}" if e["weight"] else "") if r[2] else h(r[4].replace("a avaliação concluiu ","Resultado: "))
        if r[5]=="RECURSO": d+=f". <strong>Corrigida por recurso</strong> em {r[6]}: era {pt(r[7])}"
        if el and r[2]: d+=". Abaixo da mínima"
        o.append(passo("fim" if el else "ok",h(nome),f"<p>{d}.</p>",selo("fora","Eliminada") if el else selo("dentro","Segue")));  parou=parou or el
    def marco(nome,seg):
        nonlocal parou
        if parou: return
        m=ME[nome]; ls=[]; dentro=False; esta=False
        for l in m["listas"]:
            k=next((k for k,x in enumerate(l["linhas"]) if x["id"]==p["id"]),None)
            if k is None: continue
            x=l["linhas"][k]; esta=True; dentro=dentro or x["dentro"]
            ex=f"<strong>{h(l['nome'])}: {x['pos']}º</strong> com {pt(x['pts'])}. {frase(m,l,k)}. {'Dentro' if x['dentro'] else 'Fora'} da faixa de {l['alvo']+l['suplentes']}"
            if nome=="Classificação final" and x["pela_ampla"]: ex+=(". Ocupa uma das 4 vagas da ampla" if not l["id"] else ". <strong>Já entra pela ampla</strong>, e por isso não conta nesta vaga")
            z=x; mm,ll=m,l; ls.append(f"<li>{ex}.</li>")
        if not esta: o.append(passo("nao",h(nome),"<p>Não chegou a esta classificação.</p>")); return
        o.append(passo("ok" if dentro else "parou",h(nome),f"<ul>{''.join(ls)}</ul><details class='conta-p'><summary>Ver a conta e o desempate</summary><div class='por-que'>{conta(X,mm,z)}{tab_empate(mm,ll if not ll['id'] else m['listas'][0],next(y for y in m['listas'][0]['linhas'] if y['id']==p['id'])) if next(y for y in m['listas'][0]['linhas'] if y['id']==p['id'])['grupo']>1 else ''}</div></details>",selo("dentro",seg) if dentro else selo("neutro","Fora da faixa")))
        if not dentro: parou=True
    etapa("Análise dos requisitos"); 
    for e in ("Análise do currículo","Prova escrita"):
        if not parou: etapa(e)
    marco("Classificação para a entrevista","Vai à Entrevista")
    if not parou: etapa("Entrevista")
    marco("Classificação final","Na faixa de chamada")
    if parou: o.append(passo("nao","Daqui em diante","<p>Não participa das fases seguintes.</p>")) if n not in("Sofia Arruda","Gustavo Lemos") else None
    return "<ol class='percurso'>"+"".join(o)+"</ol>"
def resposta(n):
    """A frase do alto, derivada: o último ponto do percurso, e nada escrito à mão."""
    p=P[n]; el=next((r for r in p["res"] if r[3]!="Habilitada"),None)
    if el: return f"Não está em nenhuma lista: a inscrição foi eliminada na Etapa {el[1]} ({el[4].replace('a avaliação concluiu ','resultado: ')})."
    for m in reversed(X["marcos"]):
        ls=[(l,next(k for k,x in enumerate(l["linhas"]) if x["id"]==p["id"])) for l in m["listas"] if any(x["id"]==p["id"] for x in l["linhas"])]
        if not ls: continue
        f=[f"{l['linhas'][k]['pos']}º na lista {l['nome']}, {'dentro' if l['linhas'][k]['dentro'] else 'fora'} da faixa, que vai até o {l['alvo']+l['suplentes']}º" for l,k in ls]
        s=f"{m['nome']}: "+"; ".join(f)+"."
        l,k=ls[0]
        if l["linhas"][k]["grupo"]>1: s+=" "+re.sub("<[^>]+>","",html.unescape(frase(m,l,k)))+"."
        if len(ls)>1 and m["nome"]=="Classificação final" and ls[1][0]["linhas"][ls[1][1]]["pela_ampla"]: s+=" Entra pela ampla, e a vaga da reserva passa à pessoa seguinte da lista."
        if m is not X["marcos"][-1] and not any(l["linhas"][k]["dentro"] for l,k in ls): s+=" Não foi eliminada: parou nesta classificação."
        return s
PES=["Sofia Arruda","João Benedito","Gustavo Lemos","Marina Couto","Patrícia Nogueira"]
for i,n in enumerate(PES):
    nav="<nav class='recortes' aria-label='Exemplos'><ul class='abas'>"+"".join(f"<li>{'<span aria-current=true>'+h(k)+'</span>' if k==n else '<a href=#pessoa'+str(j)+'>'+h(k)+'</a>'}</li>" for j,k in enumerate(PES))+"</ul></nav>"
    tela(f"pessoa{i}","5 · Uma pessoa, do começo ao fim" if i==0 else None,"Seção nova na ficha da inscrição, que já existe e hoje não diz nada da classificação. Responde “por que fulana não está na lista?”. (Os nomes no alto são só exemplos do protótipo.)",
     nav+cab(h(n),f"Protocolo {P[n]['prot']} · {h(P[n]['mod'])} · Edital 900/2026")+f"<section class='consequencias resposta'><h2>Na classificação</h2><p>{h(resposta(n))}</p></section>"+percurso(n))
# 6 ato
m1=X["marcos"][0]; l1=m1["listas"][0]
dif="".join(f"<tr><td>{h(n)}</td><td>{a}º · {pt(b)}</td><td><strong>{c}º</strong> · {pt(d)}</td><td>{e}</td></tr>" for (n,a,b,c,d),e in zip(Q["dif"],["Prova escrita corrigida por recurso, de 68 para 76. <strong>Entra na faixa de 8</strong>","Uma pessoa passou à frente. Sai da faixa da ampla e <strong>continua indo à Entrevista pela lista PcD</strong>","Uma pessoa passou à frente. Já estava fora da faixa","Uma pessoa passou à frente. Segue à Entrevista pela lista PPI"]))
tela("ato","6 · Depois de classificada","A página do ato. A explicação é refeita a partir do que o ato congelou, e não do cálculo de hoje. Os identificadores vão para “Dados técnicos”.",
 cab("Classificação para a entrevista — Ampla concorrência","Edital 900/2026 · classificada em 13/12/2026 às 09:31 por demo.presidente")+"<p class='imutavel'><strong>Este registro não muda.</strong> A explicação abaixo sai das notas, das regras e dos dados que ele guardou. Refeito agora com eles, o cálculo dá a mesma ordem.</p>"
 +f"<section><h2>O que mudou em relação à classificação anterior</h2><p>Sucede a de 09/12/2026. Motivo: Correção fixada no recurso REC-2026-Y5Q24ANH (Gustavo Lemos): Prova escrita de 68 para 76.</p><div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Quem</th><th scope='col'>Antes</th><th scope='col'>Nesta</th><th scope='col'>Efeito</th></tr></thead><tbody>{dif}</tbody></table></div></section>"
 +f"<section><h2>Posições</h2>"+tabela(X,m1,l1,aberto={7},verbo="foi")+"</section>"+sem(l1)+"<details class='como-preencher'><summary>Dados técnicos deste ato</summary><p>Identificadores do ato, da versão do Edital, dos resultados e dos critérios, como hoje.</p></details>")
# 7 sorteio
ms=C["marcos"][0]; ls=ms["listas"]; 
def tsort(l):
    r=[]
    for k,x in enumerate(l["linhas"]):
        o=[f"{h(z['nome'])}: {y['pos']}º" for z in ls if z is not l for y in z["linhas"] if y["id"]==x["id"]]
        mk=" <span class='selo selo-ampla'>já entra pela ampla</span>" if l["id"] and x["pela_ampla"] else ""
        r.append(f"<tr><td>{x['pos']}º</td><td>{h(x['nome'])}{" <span class='selo selo-dentro'>dentro das vagas</span>" if x["pos"]<=l["vagas"] and not l["id"] else ""}<span class='prot'>{x['prot']}</span></td><td class='numero'>{x['numero']}</td><td><code>{x['chave'][:4]} {x['chave'][4:8]} {x['chave'][8:12]}…</code></td><td>{'; '.join(o) or 'só nesta lista'}{mk}</td></tr>")
    return "<div class='tabela-rolavel'><table class='tabela'><thead><tr><th scope='col'>Posição</th><th scope='col'>Participante</th><th scope='col' class='numero'>Número na relação</th><th scope='col'>Código sorteado</th><th scope='col'>Nas outras listas</th></tr></thead><tbody>"+"".join(r)+"</tbody></table></div>"
p0=ls[0]["linhas"][0]
tela("sorteio","7 · No sorteio","Só depois de sorteado. Antes do ato não há prévia da ordem, e isso não muda: ela seria um ensaio do sorteio.",
 cab("Sorteio eletrônico — Polo Bom Jesus do Norte","Edital 02/2027 · sorteado em 08/02/2027 às 09:00 · do modelo do Edital 28/2026")
 +"<p class='imutavel'><strong>Conferido.</strong> Refeita agora a partir da relação e da semente, a ordem é a mesma nas três listas. <a href='#'>Verificar no canal público</a></p>"
 +"<section class='regra'><h2>Como esta ordem se forma</h2><dl class='linhas'><div><dt>Quem entra:</dt> <dd>as pessoas da relação congelada em 04/02/2027, cada uma com um número. A relação fechou antes de a semente existir</dd></div><div><dt>Semente:</dt> <dd>12345 67890 11223 44556 77889, da extração 5901, uma só para as três listas</dd></div><div><dt>Sorteio:</dt> <dd>o número de cada pessoa, a relação, a lista e a semente viram um código. A ordem é a dos códigos, do menor para o maior</dd></div><div><dt>Nota e desempate:</dt> <dd>não existem no sorteio. Cada lista tem um sorteio próprio, e por isso a mesma pessoa tem posições diferentes</dd></div></dl></section>"
 +f"<section><h2>Ampla concorrência — 2 vagas</h2><p>{h(p0['nome'])} ficou em 1º porque o código do número {p0['numero']} é o menor dos 14.</p>"+tsort(ls[0])+"</section>"
 +f"<section><h2>{h(ls[2]['nome'])} — 2 vagas</h2><p class='aviso'>{h(', '.join(x['nome'] for x in ls[2]['linhas'] if x['pela_ampla']))} já entra pela ampla. A vaga desta lista passa à pessoa seguinte.</p>"+tsort(ls[2])+"</section>")
css="".join((ST/f).read_text()+"\n" for f in ["shared/static/shared/tokens.css"]+[f"interface/static/interface/gestao/{n}.css" for n in("base","moldura","impressao","componentes","formularios","tabelas","telas")]+["interface/static/interface/grupos/conducao-do-recorte.css"])
meu="""
/* Só do protótipo: o que entraria em grupos/porque-da-ordem.css */
.faixa-do-prototipo{background:#0f1a14;color:#fff;padding:.6rem 1rem;font-size:.875rem;display:flex;flex-wrap:wrap;gap:.4rem .5rem;align-items:center}
.faixa-do-prototipo b{margin-right:.4rem}.faixa-do-prototipo a{color:#fff;text-decoration:none;padding:.25rem .6rem;border-radius:4px;border:1px solid #ffffff40}.faixa-do-prototipo a[aria-current]{background:#fff;color:#0f1a14;font-weight:600}
.o-que-muda{background:#e8f0fb;border-left:4px solid #1d4f91;padding:.6rem 1rem;margin:0 0 1.25rem;font-size:.9375rem;color:#1d4f91}
.tela[hidden]{display:none}
.linhas{margin:0}.linhas>div{margin:.2rem 0;display:block!important}.linhas dt{display:inline;color:var(--texto-fraco)}.linhas>div>dd{display:inline!important;margin:0!important;padding:0!important}.consequencias>ul.resumo{padding:0;margin:.5rem 0 1rem}.ordem>tbody>tr>td:nth-child(2){min-width:11rem}.ordem>tbody>tr>td:nth-child(3){min-width:10rem}
.olhe h2,.mudou h2,.aviso>h2{margin:0 0 .4rem;font-size:1.0625rem}.olhe ul{margin:0;padding-left:1.2rem}.olhe li{margin:.35rem 0}
.aviso{max-width:none}
.prot{display:block;color:var(--texto-fraco);font-size:.8125rem}
.ordem>tbody>tr>td{vertical-align:top}.ordem .razao{width:44%}
.razao summary{cursor:pointer;list-style-position:outside;margin-left:1rem;color:var(--texto)}.empatada .razao summary{color:var(--verde-texto)}
.detalhe>td{background:var(--fundo);padding:1rem 1.25rem}
.por-que{display:grid;grid-template-columns:minmax(0,4fr) minmax(0,5fr);gap:1rem 1.5rem;align-items:start}
.por-que>*{min-width:0;margin:0}.conta th[scope=row]{width:58%}.por-que .outras{grid-column:1/-1;margin:0}
.conta,.comparacao{width:100%;background:var(--branco);border:1px solid var(--borda);font-size:.875rem;border-collapse:collapse}
:is(.conta,.comparacao) caption{text-align:left;font-weight:600;padding:.1rem 0 .4rem;caption-side:top;color:var(--texto)}
:is(.conta,.comparacao) :is(th,td){padding:.4rem .6rem;text-align:left;text-transform:none;letter-spacing:0;font-size:.875rem;font-weight:400;border-bottom:1px solid var(--borda);color:var(--texto);background:none}
:is(.conta,.comparacao) thead th{color:var(--texto-fraco)} .conta .numero,.tabela th.numero{text-align:right!important;font-variant-numeric:tabular-nums}.conta tfoot :is(th,td){font-weight:700}
.de{color:var(--texto-fraco)}.comparacao td.usado{font-weight:600}.comparacao td.nao-usado{color:var(--texto-fraco)}.comparacao .este :is(th,td){background:var(--verde-claro);font-weight:600}.comparacao tfoot :is(th,td){color:var(--texto-fraco)}
.limite td{padding:0!important;border:0}.limite span{display:block;border-top:2px dashed var(--verde);background:var(--verde-claro);color:var(--verde-texto);font-weight:600;padding:.4rem .75rem;font-size:.875rem}
.selo{display:inline-block;border-radius:12px;padding:.1rem .55rem;font-size:.75rem;font-weight:600;vertical-align:middle}.selo-ampla{background:#e8f0fb;color:#1d4f91}.selo-dentro{background:var(--verde-claro);color:var(--verde-texto)}.selo-fora{background:var(--vermelho-fundo);color:var(--vermelho)}
.percurso{list-style:none;margin:1.25rem 0;padding:0}.passo-p{position:relative;padding:0 0 1.1rem 1.75rem;border-left:2px solid var(--borda);margin-left:.5rem}.passo-p:last-child{border-color:transparent}
.passo-p::before{content:"";position:absolute;left:-.5rem;top:.3rem;width:.85rem;height:.85rem;border-radius:50%;background:var(--branco);border:2px solid var(--verde)}.passo-p.fim::before{background:var(--vermelho);border-color:var(--vermelho)}.selo-neutro{background:var(--cinza-fundo);color:var(--texto)}.passo-p.parou::before{background:var(--texto-fraco);border-color:var(--texto-fraco)}.passo-p.nao::before{border-color:var(--borda)}.passo-p.nao{color:var(--texto-fraco)}
.passo-p h3{margin:0 0 .2rem;font-size:1rem}.passo-p p,.passo-p ul{margin:.1rem 0}.passo-p ul{padding-left:1.1rem}.passo-p li{margin:.2rem 0}.conta-p{margin-top:.4rem}.conta-p summary{cursor:pointer;color:var(--verde-texto);font-size:.875rem}.conta-p .por-que{margin-top:.6rem}
.resposta p{font-size:1.0625rem;margin:0}
main section{margin-top:1.25rem}
@media(max-width:52rem){.por-que{grid-template-columns:minmax(0,1fr)}}
@media(max-width:40rem){:is(.conta,.comparacao) tr{display:table-row!important}:is(.conta,.comparacao) :is(th,td){display:table-cell!important}:is(.conta,.comparacao) thead{display:table-header-group!important}.ordem>thead{display:none}.ordem>tbody>tr:not(.detalhe,.limite){display:grid;grid-template-columns:3rem 1fr auto;border-bottom:1px solid var(--borda)}.ordem>tbody>tr:not(.detalhe,.limite)>td{border:0}.ordem>tbody>tr:not(.detalhe,.limite)>td:nth-child(3){grid-column:2;grid-row:2}.ordem>tbody>tr:not(.detalhe,.limite)>td:nth-child(4){grid-row:1;grid-column:3}.ordem .razao{grid-column:1/-1;width:auto}.detalhe>td{display:block;padding:.75rem}.detalhe[hidden]{display:none}.ordem>tbody>tr.detalhe,.ordem>tbody>tr.limite{display:block}.limite td{display:block}}
"""
casca=open(S/"casca.html").read(); corpo=casca[casca.index("<body>"):casca.index("<main")]
corpo=re.sub(r'<script.*?</script>','',corpo,flags=re.S); corpo=re.sub(r'(href|action)="/[^"]*"',r'\1="#"',corpo)
import base64
def img(m): 
    p=re.sub(r"\?v=.*","",m.group(1)); f=ST/"shared"/p.lstrip("/"); return 'src="data:image/svg+xml;base64,'+base64.b64encode(f.read_bytes()).decode()+'"'
corpo=re.sub(r'src="(/static/[^"]+)"',img,corpo); corpo=re.sub(r'<input type="hidden" name="csrf[^>]*>','',corpo)
corpo=re.sub(r'(<nav aria-label="Trilha de navegação".*?</nav>)','<nav aria-label="Trilha de navegação" class="caminho-da-secao">GPS › Processos Seletivos › Edital › <span aria-current="page">Classificação</span></nav>',corpo,flags=re.S)
nav="<div class='faixa-do-prototipo' role='navigation' aria-label='Telas do protótipo'><b>PROTÓTIPO — dados fictícios, calculados pelo motor do GPS</b>"+"".join(f"<a href='#{i}' data-grupo='{re.sub(chr(92)+'d+$','',i)}'>{t}</a>" for i,t,_,_ in T if t)+"</div>"
secs="".join(f"<div class='tela conducao' data-tela='{i}' hidden><p class='o-que-muda'><strong>O que muda:</strong> {o}</p>{c}</div>" for i,_,o,c in T)
js="""<script>
const g=i=>i.replace(/\\d+$/,'');
function ir(){const i=location.hash.slice(1); const alvo=document.querySelector(`[data-tela="${i}"]`)?i:(i?null:'ordem0'); if(!alvo)return;
 document.querySelectorAll('.tela').forEach(t=>t.hidden=t.dataset.tela!==alvo); document.querySelectorAll('.faixa-do-prototipo a').forEach(a=>a.toggleAttribute('aria-current',a.dataset.grupo===g(alvo))); scrollTo(0,0)}
addEventListener('hashchange',ir);
document.querySelectorAll('a[href="#"]').forEach(a=>a.addEventListener('click',e=>e.preventDefault()));
document.querySelectorAll('.razao details').forEach(d=>{const s=()=>{d.closest('tr').nextElementSibling.hidden=!d.open};d.removeAttribute('name');d.addEventListener('toggle',s);s()}); ir();
</script>"""
out=f"<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>Protótipo — classificação que se explica</title><style>{css}{meu}</style></head>{corpo.replace('<body>','<body>'+nav,1)}<main id='conteudo' tabindex='-1'>{secs}</main></div></div>{js}</body></html>"
f=R/"doc/estudo-classificacao-explicavel-2026-12-27/prototipos.html"; f.write_text(out); print(f,len(out)//1024,"KB",[t[0] for t in T], "união",un)
