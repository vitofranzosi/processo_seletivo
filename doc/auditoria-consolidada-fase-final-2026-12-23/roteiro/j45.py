from drv import *
JS="""()=>{const v=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>1&&r.height>1&&c.visibility!='hidden'};
const hs=[...document.querySelectorAll('h1,h2,h3,h4,h5')].filter(v).map(h=>+h.tagName[1]);let saltos=0;for(let i=1;i<hs.length;i++)if(hs[i]>hs[i-1]+1)saltos++;
const cs=[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(v);const semrot=cs.filter(c=>!(c.labels&&c.labels.length)&&!c.getAttribute('aria-label')&&!c.getAttribute('aria-labelledby')&&!c.title).length;
const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);const dup=ids.length-new Set(ids).size;
const semNome=[...document.querySelectorAll('a[href],button')].filter(v).filter(e=>!(e.innerText.trim()||e.getAttribute('aria-label')||e.title||e.querySelector('[class*=oculto]'))).length;
const peq=[...document.querySelectorAll('main button,main a.botao,main a.acao')].filter(v).filter(e=>e.getBoundingClientRect().height<24).length;
return {h1:hs.filter(x=>x==1).length,saltos,semrot,dup,semNome,peq,lang:document.documentElement.lang,main:document.querySelectorAll('main').length,vivos:document.querySelectorAll('[role=status],[role=alert],[aria-live]').length}}"""
def y(p,rx):
    for e in p.locator("main a:visible, main button:visible").all():
        if re.search(rx,e.inner_text()): return round(e.bounding_box()["y"]+p.evaluate("scrollY"))
def f(s):
    J=ids(s.v); I=J["C12"]; E=f"{s.b}/gestao/editais/{I['edital']}"; M=f"{E}/marcos/{I['marco']}"
    p=s.gestao("treino.presidencia"); docs=None
    print("entrada",p.evaluate(JS))
    p.goto(E+"/"); print("centro",p.evaluate(JS),"y-acao",y(p,"^Conferir os documentos"))
    p.goto(M+"/convocacao"); print("convocacao",p.evaluate(JS),"y-1a-acao",y(p,"^Conferir os documentos"),"y-indice",y(p,"com documento a conferir")); docs=p.locator("main a[href$='/documentos']").first.get_attribute("href")
    p.goto(M+"/ocupacao"); print("ocupacao",p.evaluate(JS))
    p.goto(s.b+docs); print("docs",p.evaluate(JS),"y-abrir",y(p,"^Abrir"))
    for n,vp in (("c11r1p01","390"),):
        c=s.candidato(f"cefor-{n}@treinamento.exemplo.test",vp); u=[q.get_attribute("href") for q in c.locator("main a").all() if "acompanhamento" in (q.get_attribute("href") or "")][0]; c.goto(s.b+u.replace("acompanhamento","convocacao")); m=s.foto(c,"m07-c11-alice"); print("portal",c.evaluate(JS),"y-cta",y(c,"Ver o que preciso fazer"),"altura",m["altura"]); t=c.locator("main").inner_text(); print([l for l in t.split("\n") if "Autodecl" in l or "modalidade" in l.lower()][:4])
if __name__=="__main__": ambos(f)
