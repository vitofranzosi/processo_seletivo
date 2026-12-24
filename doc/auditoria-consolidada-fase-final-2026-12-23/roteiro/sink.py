import asyncio,sys,json,email,email.policy,time
port,out=int(sys.argv[1]),sys.argv[2]
async def h(r,w):
    def s(x): w.write((x+"\r\n").encode())
    s("220 sink"); rc=[]
    while True:
        l=await r.readline()
        if not l: break
        u=l.decode(errors="replace").strip(); c=u.upper()
        if c.startswith("EHLO"): s("250-sink"); s("250 8BITMIME")
        elif c.startswith("RCPT"): rc.append(u.split(":",1)[1].strip().split(">")[0].strip("<")); s("250 ok")
        elif c.startswith("DATA"):
            s("354 go"); await w.drain(); b=b""
            while True:
                x=await r.readline()
                if x in(b".\r\n",b""): break
                b+=x[1:] if x.startswith(b"..") else x
            m=email.message_from_bytes(b,policy=email.policy.default); t=m.get_body(("plain",)); hh=m.get_body(("html",))
            open(out,"a").write(json.dumps(dict(t=time.time(),to=rc,subject=str(m["subject"]),text=t.get_content() if t else "",html=hh.get_content() if hh else ""),ensure_ascii=False)+"\n"); rc=[]; s("250 ok")
        elif c.startswith("QUIT"): s("221 bye"); await w.drain(); break
        else: s("250 ok")
        await w.drain()
    w.close()
async def main():
    async with await asyncio.start_server(h,"127.0.0.1",port,limit=2**26) as sv: await sv.serve_forever()
asyncio.run(main())
