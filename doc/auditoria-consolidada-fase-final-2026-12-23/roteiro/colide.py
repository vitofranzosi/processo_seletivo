import re,glob,collections
B="backend/processo_seletivo/"
for grupo,fs in {"portal":glob.glob(B+"portal/static/portal/*.css"),"gestao-comum":sorted(glob.glob(B+"interface/static/interface/gestao/*.css"))}.items():
    d=collections.defaultdict(list)
    for f in fs:
        t=re.sub(r"/\*.*?\*/",lambda m:"\n"*m.group(0).count("\n"),open(f,encoding="utf8").read(),flags=re.S)
        prof=0;i=0;sel="";ln=1;start=1
        # so regras fora de @media
        for m in re.finditer(r"([^{}]+)\{([^{}]*)\}",re.sub(r"@media[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}",lambda m:"\n"*m.group(0).count("\n"),t)):
            l=t.count("\n",0,m.start(2))
            for s in m.group(1).split(","):
                s=s.strip()
                if re.fullmatch(r"\.[\w-]+",s): d[s].append((f.split("/")[-1],l,dict((p.split(":",1)[0].strip(),p.split(":",1)[1].strip()) for p in m.group(2).split(";") if ":" in p)))
    for s,r in d.items():
        for a in range(len(r)):
            for b in range(a+1,len(r)):
                c={k:(r[a][2][k],r[b][2][k]) for k in r[a][2] if k in r[b][2] and r[a][2][k]!=r[b][2][k]}
                novo="display" in r[b][2] and "display" not in r[a][2]
                if c or novo: print(grupo,s,r[a][:2],r[b][:2],c or "display novo: "+r[b][2]["display"])
